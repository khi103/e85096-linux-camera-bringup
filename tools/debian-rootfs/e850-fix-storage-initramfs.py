#!/usr/bin/env python3
"""Host-only USB setup-only repair for the verified E850 Debian initramfs."""
import gzip
import hashlib
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import zlib

BASE = Path.home() / 'soc-project/linux510-out-base'
SOURCE = BASE / 'debian-integrated-fzq_8b47/boot/initramfs-e850-storage.cpio.gz'
OLD_SHA = '7671d90d4d2526be2cd0f1550ee349c39c9b43aa0977b9523227ff54df38fd5d'
USB_SHA = '8007f8752a8b1f8419d16e70731d2c4a8ba5432f13edd5a64e7b8f2f0bfd9564'
USB = 'bin/stage1-usb'
REL = '5.10.157-debian-g3b6b9ca51034-dirty'


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse(data):
    entries, names, pos = [], set(), 0
    while pos + 110 <= len(data):
        head = data[pos:pos+110]
        need(head[:6] == b'070701', 'Unexpected newc header')
        fields = [int(head[6+8*i:14+8*i], 16) for i in range(13)]
        pos += 110
        ns = fields[11]
        need(ns > 0 and pos+ns <= len(data), 'Invalid member name')
        raw = data[pos:pos+ns]
        need(raw[-1:] == b'\0', 'Unterminated name')
        name = raw[:-1].decode().removeprefix('./')
        pos = (pos+ns+3) & ~3
        size = fields[6]
        need(pos+size <= len(data), 'Truncated member')
        payload = data[pos:pos+size]
        pos = (pos+size+3) & ~3
        need(name not in names, 'Duplicate member: '+name)
        names.add(name)
        entries.append((name, raw, fields, payload))
        if name == 'TRAILER!!!':
            need(size == 0 and not any(data[pos:]), 'Unexpected trailer data')
            return entries
    raise RuntimeError('Missing archive trailer')


def encode(entries):
    out = bytearray()
    for _, raw, fields, payload in entries:
        f = list(fields)
        f[6], f[11] = len(payload), len(raw)
        out += b'070701'+b''.join(f'{v:08x}'.encode() for v in f)+raw
        out += b'\0'*(-len(out) % 4)
        out += payload
        out += b'\0'*(-len(out) % 4)
    out += b'\0'*(-len(out) % 512)
    return bytes(out)


def fix(helper):
    need(len(helper) == 2373 and sha(helper) == USB_SHA,
         'USB helper differs from captured runtime script')
    a = b'BB=/bin/busybox\n'
    b = b'if [ "${1:-}" = "--setup-only" ]; then'
    need(helper.count(a) == helper.count(b) == 1 and
         helper.count(b'set -- /sys/class/udc/*') == 1,
         'Unexpected USB helper structure')
    return helper.replace(a, a+b'REQUESTED_MODE=${1:-}\n', 1).replace(
        b, b'if [ "$REQUESTED_MODE" = "--setup-only" ]; then', 1)


def mock_trial(helper, args, shell):
    """Exercise the real helper control flow with a temporary fake filesystem."""
    with tempfile.TemporaryDirectory(prefix='e850-usb-test-') as d:
        t = Path(d)
        (t/'udc/controller').mkdir(parents=True)
        (t/'udc/controller/state').write_text('not attached\n')
        (t/'cmdline').write_text('e850.vbus=1\n')
        # No real mount, USB access, module load or sleep.
        bb = t/'mock-bb'
        bb.write_text("""#!/bin/sh
case "$1" in
    mount) mkdir -p "$5/usb_gadget"; exit $? ;;
    mkdir) case "$2" in */usb_gadget/e850stage1) mkdir -p "$2/functions" "$2/configs"; exit $? ;; esac ;;
    sleep) exit 77 ;;
    cat) case "$2" in */port_num) echo 0; exit 0 ;; esac ;;
esac
exec "$@"
""")
        bb.chmod(0o755)
        loader = t/'mock-loader'
        loader.write_text('#!/bin/sh\nexit 0\n')
        loader.chmod(0o755)
        text = helper.decode()
        for old, new in [
            ('BB=/bin/busybox', 'BB='+str(bb)),
            ('/sys/class/udc/', str(t/'udc')+'/'),
            ('/sys/kernel/config', str(t/'config')),
            ('/dev/kmsg', str(t/'kmsg')),
            ('/tmp/usb-error.log', str(t/'usb-error.log')),
            ('/proc/cmdline', str(t/'cmdline')),
            ('/bin/stage1-load', str(loader)),
        ]:
            text = text.replace(old, new)
        # Append mock log records rather than replacing them.
        text = text.replace('> '+str(t/'kmsg'), '>> '+str(t/'kmsg'))
        path = t/'helper.sh'
        path.write_text(text)
        r = subprocess.run([*shell, str(path), *args], timeout=10,
                           capture_output=True, text=True)
        log = (t/'kmsg').read_text()
        return r.returncode, log


def regression(old, new, shell):
    ready = 'ACM setup complete; no host wait'
    waiting = 'Waiting for USB host configuration'
    rc, log = mock_trial(old, ['--setup-only'], shell)
    need(rc == 77 and waiting in log and ready not in log,
         'Original bug was not reproduced')
    rc, log = mock_trial(new, ['--setup-only'], shell)
    need(rc == 0 and ready in log and waiting not in log,
         'Fixed setup-only path failed')
    rc, log = mock_trial(new, [], shell)
    need(rc == 77 and waiting in log and ready not in log,
         'Normal recovery path changed')
    print('USB CONTROL FLOW REGRESSION: PASS (mock filesystem)', flush=True)


def patch_archive(raw, shell):
    entries = parse(raw)
    byname = {e[0]: e for e in entries}
    need(USB in byname and 'bin/stage1-storage' in byname and
         'init' in byname and 'bin/busybox' in byname, 'Missing helper')
    need(stat.S_ISREG(byname[USB][2][1]), 'USB helper not a regular file')
    need(b'exec /bin/stage1-storage' in byname['init'][3] and
         b'/bin/stage1-usb --setup-only' in byname['bin/stage1-storage'][3] and
         b'91c587073ba34eff9441f4288b5426e1' in byname['bin/stage1-storage'][3],
         'Storage flow or UUID mismatch')
    kos = [e[0] for e in entries if e[0].endswith('.ko')]
    need(len(kos) == 42 and all(n.startswith('lib/modules/'+REL+'/') for n in kos),
         'Unexpected early module set')
    old = byname[USB][3]
    new = fix(old)
    regression(old, new, shell)
    result = encode([(n, r, f, new if n == USB else d)
                     for n, r, f, d in entries])
    parsed = parse(result)
    need(len(parsed) == len(entries), 'Archive member count changed')
    for before, after in zip(entries, parsed):
        n, r, f, d = before
        if n == USB:
            expected = list(f)
            expected[6] = len(new)
            need(after == (n, r, expected, new), 'Helper verification failed')
        else:
            need(before == after, 'Unexpected change: '+n)
    return result, old, new, byname['bin/busybox'][3]


def main():
    need(SOURCE.is_file() and not SOURCE.is_symlink(), 'Source archive not found')
    original = SOURCE.read_bytes()
    need(len(original) == 2336451 and sha(original) == OLD_SHA and
         zlib.crc32(original) == 0xbb264508, 'Original archive fingerprint mismatch')
    qemu = shutil.which('qemu-aarch64-static')
    need(qemu is not None, 'Previously used qemu-aarch64-static is missing')
    shell = [shutil.which('busybox'), 'sh'] if shutil.which('busybox') else ['/bin/sh']
    raw, old, new, busybox = patch_archive(gzip.decompress(original), shell)
    # Check syntax with the actual ARM64 BusyBox from this archive.
    with tempfile.TemporaryDirectory(prefix='e850-ash-check-') as td:
        bb = Path(td)/'busybox'
        bb.write_bytes(busybox)
        bb.chmod(0o755)
        subprocess.run([qemu, str(bb), 'sh', '-n'], input=new, check=True)
    print('ARM64 BUSYBOX SYNTAX: PASS', flush=True)
    fixed = gzip.compress(raw, compresslevel=9, mtime=0)
    need(len(fixed) <= 0x300000 and gzip.decompress(fixed) == raw,
         'Archive size or compression check failed')
    need(SOURCE.read_bytes() == original, 'Original source changed')
    out = Path(tempfile.mkdtemp(prefix='storage-usbfix-', dir=BASE))
    name = 'initramfs-e850-storage-usbfix.cpio.gz'
    (out/name).write_bytes(fixed)
    (out/'stage1-usb.fixed').write_bytes(new)
    (out/'SHA256SUMS').write_text(f'{sha(fixed)}  {name}\n{sha(new)}  stage1-usb.fixed\n')
    info = (f'SOURCE_SHA256={OLD_SHA}\n'
            f'OLD_HELPER_SHA256={sha(old)}\nNEW_HELPER_SHA256={sha(new)}\n'
            f'INITRAMFS_BYTES={len(fixed)}\nINITRAMFS_SIZE_HEX=0x{len(fixed):x}\n'
            f'INITRAMFS_CRC32={zlib.crc32(fixed):08x}\n'
            f'INITRAMFS_SHA256={sha(fixed)}\n'
            'HOST ONLY; no board access or installation performed\n')
    (out/'ARTIFACTS.txt').write_text(info)
    print(info, end='')
    print('USB_FIX_READY='+str(out))
    print('USB FIX BUILD: PASS (HOST ONLY; NOT BOOT TESTED)')


if __name__ == '__main__':
    main()

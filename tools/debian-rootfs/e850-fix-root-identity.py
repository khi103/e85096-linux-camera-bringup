#!/usr/bin/env python3
"""Host-only second-stage repair; preserve the verified USB-fixed archive."""
import gzip
import hashlib
from pathlib import Path
import runpy
import shlex
import shutil
import stat
import subprocess
import tempfile
import zlib

BASE = Path.home() / 'soc-project/linux510-out-base'
SOURCE = BASE / 'storage-usbfix-d1cnp80_/initramfs-e850-storage-usbfix.cpio.gz'
IMAGE = BASE / 'debian-integrated-fzq_8b47/rootfs-integrated.ext4'
PREVIOUS = Path(__file__).resolve().with_name('e850-fix-storage-initramfs.py')
SOURCE_SHA = 'e057aeb21015cc25c398f1e6d7c13b5d768875abdd43d80fad2b481850e7aa97'
PARSER_SHA = '14c35f348390aa486be907226ea20756f0be6603ec7d66ae56dfd8389f95a6b0'
USB_SHA = 'f6573cf44b64316a733b8c7ef7c37d3efa65d3641a0b3c50dc38ab8a83d56925'
OLD_SHA = 'dd37bcd548334bde2e7306bc6fda2ed395741c941d41451f07d8a82c3aae9d99'
NEW_SHA = 'c97374e782a632f6c5265370fc5c82f99ea895a46f991b2aa734f579b3ed341d'
SB_SHA = '176368448a5cf46e6588d2a4e874bc733621bad6b457fbcc92e5fdf7f7c77367'
UUID = '91c587073ba34eff9441f4288b5426e1'
REL = '5.10.157-debian-g3b6b9ca51034-dirty'
HELPER = 'bin/stage1-storage'


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def regular(path):
    need(path.is_file() and not path.is_symlink() and stat.S_ISREG(path.stat().st_mode),
         'Expected regular file: '+str(path))


def parser():
    regular(PREVIOUS)
    need(sha(PREVIOUS.read_bytes()) == PARSER_SHA, 'Previous verified parser changed')
    return runpy.run_path(str(PREVIOUS))


def fix(helper):
    need(len(helper) == 4729 and sha(helper) == OLD_SHA, 'Unexpected storage helper')
    old = b"tr -d '[:space:]'"
    new = b"tr -d ' \\n'"
    need(helper.count(old) == 2, 'Unexpected parser occurrence count')
    fixed = helper.replace(old, new)
    need(sha(fixed) == NEW_SHA and fixed.replace(new, old) == helper,
         'Unexpected repair result')
    return fixed


def patch_archive(raw, p):
    entries = p['parse'](raw)
    byname = {e[0]: e for e in entries}
    need(all(n in byname for n in (HELPER,'bin/stage1-usb','bin/busybox','init')),
         'Missing archive members')
    need(sha(byname['bin/stage1-usb'][3]) == USB_SHA, 'Verified USB repair lost')
    need(stat.S_ISREG(byname[HELPER][2][1]) and byname[HELPER][2][1] & 0o111,
         'Invalid storage helper mode')
    kos = [n for n in byname if n.endswith('.ko')]
    need(len(kos) == 42 and all(n.startswith('lib/modules/'+REL+'/') for n in kos),
         'Unexpected early module set')
    old = byname[HELPER][3]
    new = fix(old)
    out = p['encode']([(n,r,f,new if n == HELPER else d) for n,r,f,d in entries])
    decoded = p['parse'](out)
    need(len(decoded) == len(entries), 'Member count changed')
    for before, after in zip(entries, decoded):
        n,r,f,d = before
        expected = list(f)
        if n == HELPER:
            expected[6] = len(new)
            need(after == (n,r,expected,new), 'Storage helper mismatch')
        else:
            need(before == after, 'Unintended change: '+n)
    return out, old, new, byname['bin/busybox'][3]


def guard_trial(helper, shell, applet, sample):
    # Execute the actual wc/od/tr/substitution/identity guard from the helper.
    # Only replace the RAM snapshot path; never run the boot or mount code.
    lines = helper.decode().splitlines()
    first = next(i for i,l in enumerate(lines) if 'Short superblock read' in l)
    last = next(i for i,l in enumerate(lines) if 'Unexpected ext4 magic/UUID' in l)
    need(last == first+3, 'Unexpected guard layout')
    guard = '\n'.join(lines[first:last+1]).replace('/tmp/root.sb', '"$1"')
    code = 'BB=$2\nrecover() { echo "$*"; exit 42; }\n'+guard
    code += '\nprintf "IDENTITY_PASS:%s:%s\\n" "$magic" "$uuid"\n'
    r = subprocess.run([*shell,'-c',code,'identity-test',str(sample),str(applet)],
                       capture_output=True,text=True,timeout=30)
    return r.returncode, r.stdout.strip(), r.stderr


def regression(old, new, shell, applet, sample, require_old_failure=True):
    expected = 'IDENTITY_PASS:53ef:'+UUID
    with tempfile.TemporaryDirectory(prefix='e850-identity-test-') as td:
        t = Path(td)
        good = t/'good.sb'; good.write_bytes(sample)
        wrong_magic = bytearray(sample); wrong_magic[1080] ^= 1
        wrong_uuid = bytearray(sample); wrong_uuid[1128] ^= 1
        tests = [('good',sample,0,expected),
                 ('bad-magic',wrong_magic,42,'Unexpected ext4 magic/UUID'),
                 ('bad-uuid',wrong_uuid,42,'Unexpected ext4 magic/UUID'),
                 ('short',sample[:-1],42,'Short superblock read')]
        result = guard_trial(old,shell,applet,good)
        if require_old_failure:
            need(result[:2] == (42,'Unexpected ext4 magic/UUID'),
                 'Original runtime failure not reproduced: '+repr(result))
            print('ORIGINAL IDENTITY GUARD FAILURE: REPRODUCED',flush=True)
        for name,data,rc,msg in tests:
            path=t/(name+'.sb'); path.write_bytes(data)
            result=guard_trial(new,shell,applet,path)
            need(result[:2] == (rc,msg), name+' guard failed: '+repr(result))
            print('IDENTITY GUARD '+name+': PASS',flush=True)


def main():
    p = parser()
    regular(SOURCE); regular(IMAGE)
    original = SOURCE.read_bytes()
    need(len(original)==2336471 and sha(original)==SOURCE_SHA and
         zlib.crc32(original)==0x62d74a5a, 'USB-fixed archive fingerprint mismatch')
    need(IMAGE.stat().st_size==3221225472, 'Wrong host image size')
    with IMAGE.open('rb') as f:
        sample=f.read(4096)
    need(len(sample)==4096 and sha(sample)==SB_SHA and sample[1080:1082]==b'\x53\xef' and
         sample[1128:1144].hex()==UUID, 'Host snapshot fingerprint mismatch')
    raw,old,new,bb_data=patch_archive(gzip.decompress(original),p)
    print('ARCHIVE MEMBER PRESERVATION: PASS',flush=True)
    qemu=shutil.which('qemu-aarch64-static')
    need(qemu is not None, 'qemu-aarch64-static missing')
    with tempfile.TemporaryDirectory(prefix='e850-identity-arm64-') as td:
        t=Path(td); bb=t/'busybox'; bb.write_bytes(bb_data); bb.chmod(0o755)
        shell=[qemu,str(bb),'sh']
        subprocess.run([*shell,'-n'],input=new,check=True,timeout=30)
        print('ARM64 BUSYBOX SYNTAX: PASS',flush=True)
        # Explicit QEMU wrapper avoids relying on guest executable binfmt setup.
        runner=t/'bb-run'
        runner.write_text('#!/bin/sh\nexec '+shlex.quote(qemu)+' '+shlex.quote(str(bb))+' "$@"\n')
        runner.chmod(0o755)
        regression(old,new,shell,runner,sample)
    arc=gzip.compress(raw,compresslevel=9,mtime=0)
    need(len(arc)<=0x300000 and gzip.decompress(arc)==raw,'Compression/buffer check failed')
    need(SOURCE.read_bytes()==original,'Source archive changed')
    with IMAGE.open('rb') as f:
        need(f.read(4096)==sample,'Host image snapshot changed')
    out=Path(tempfile.mkdtemp(prefix='storage-identityfix-',dir=BASE))
    name='initramfs-e850-storage-identityfix.cpio.gz'
    (out/name).write_bytes(arc)
    (out/'stage1-storage.fixed').write_bytes(new)
    (out/'SHA256SUMS').write_text(f'{sha(arc)}  {name}\n{sha(new)}  stage1-storage.fixed\n')
    info=(f'SOURCE_SHA256={SOURCE_SHA}\n'
          f'USB_HELPER_SHA256={USB_SHA}\n'
          f'OLD_STORAGE_SHA256={sha(old)}\nNEW_STORAGE_SHA256={sha(new)}\n'
          f'SNAPSHOT_SHA256={SB_SHA}\nINITRAMFS_BYTES={len(arc)}\n'
          f'INITRAMFS_SIZE_HEX=0x{len(arc):x}\nINITRAMFS_CRC32={zlib.crc32(arc):08x}\n'
          f'INITRAMFS_SHA256={sha(arc)}\nHOST ONLY; no board access or installation performed\n')
    (out/'ARTIFACTS.txt').write_text(info)
    print(info,end='')
    print('IDENTITY_FIX_READY='+str(out))
    print('IDENTITY FIX BUILD: PASS (HOST ONLY; NOT BOOT TESTED)')


if __name__=='__main__':
    main()

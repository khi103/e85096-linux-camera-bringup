#!/usr/bin/env python3
"""Prepare a disabled-by-default storage-root candidate from the verified Stage1 archive.
Host-only: never accesses the board or a physical disk. No installation commands.
"""
import gzip
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import zlib

BUILD = Path.home() / 'soc-project/linux510-out-base'
KVER = '5.10.157-g3b6b9ca51034-dirty'
ROOT_HASH = '90f459bfecec5552be4ac87d973b3cb684daa8ac97d60763eb078f893af6c768'
ROOT_UUID = 'c2461719-55af-4cdc-b9ce-cd26dabad35d'
RECOVERY = {
    'stage0-initramfs/Image-stage0.gz': '940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc',
    'dt-verify/boot-stage1-usb-vbus-nocqe.dtb': '88d3daec06f785264caaea0b11434c4e4cd289ac297577b8e7a7a00ecd43946b',
    'stage1-initramfs/initramfs-stage1.cpio.gz': 'be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94',
}
CONFIG_HASH = 'bdd6b8b5ce10afe37568578bfb167f5ae2443563bbf9741dfec5ff09a6036920'
# This script is installed in the NEW candidate only. MMC access needs an
# explicit future mode and partition; the supplied DTB always selects off.
STORAGE = r'''#!/bin/busybox sh
BB=/bin/busybox
NR=/newroot
export PATH=/bin
exec 3>/dev/kmsg
log() { printf '<6>[stage1-storage] %s\n' "$*" >&3; }
USB_OK=0
hold() {
    log "$*"
    while :; do
        "$BB" sleep 10
        log "Held: $*"
    done
}
recover() {
    log "$*"
    [ "$USB_OK" = 1 ] || hold "No recovery ACM"
    while :; do
        set -- /sys/class/udc/*
        if [ "$#" = 1 ] && [ -c /dev/ttyGS0 ] &&
           [ "$("$BB" cat "$1/state" 2>/dev/null)" = configured ]; then
            "$BB" setsid -c "$BB" sh -i </dev/ttyGS0 >/dev/ttyGS0 2>&1 || :
        fi
        "$BB" sleep 2
    done
}
# USB preparation returns after gadget/VBUS setup, not after host connection.
/bin/stage1-load usb || hold "USB module load failed"
/bin/stage1-usb --setup-only || hold "USB setup failed"
USB_OK=1
MODE=off
DEV=
MODE_COUNT=0
ROOT_COUNT=0
for arg in $("$BB" cat /proc/cmdline); do
    case "$arg" in
        e850.storage=*) MODE=${arg#e850.storage=}; MODE_COUNT=$((MODE_COUNT+1)) ;;
        root=*) DEV=${arg#root=}; ROOT_COUNT=$((ROOT_COUNT+1)) ;;
    esac
done
case "$MODE" in verify|boot) ;; *) recover "Storage disabled; MMC not loaded" ;; esac
[ "$MODE_COUNT" = 1 ] && [ "$ROOT_COUNT" = 1 ] || recover "Ambiguous storage arguments"
case "$DEV" in /dev/mmcblk0p*) N=${DEV#/dev/mmcblk0p} ;; *) recover "Explicit eMMC partition required" ;; esac
case "$N" in ''|*[!0-9]*) recover "Invalid partition number" ;; esac
[ "$N" != 0 ] || recover "Partition zero rejected"
# No storage writes in verify mode: explicit device, UUID check, ro,noload.
# Loading/probing MMC can itself fail or panic; ONLY test with physical access.
/bin/stage1-load mmc || recover "MMC module load failed"
i=0
while [ ! -b "$DEV" ]; do
    i=$((i+1)); [ "$i" -lt 30 ] || recover "Root device not found"
    "$BB" sleep 1
done
[ -f "/sys/class/block/${DEV##*/}/partition" ] || recover "Not a partition"
sectors=$("$BB" cat "/sys/class/block/${DEV##*/}/size") || recover "Cannot read partition size"
case "$sectors" in ''|*[!0-9]*) recover "Invalid partition size" ;; esac
[ "$sectors" -ge 6291456 ] || recover "Partition too small for 3 GiB rootfs"
# BusyBox in the original archive has no blkid. Read ONLY the first 4 KiB
# of the explicitly selected partition; ext4 magic and UUID are in superblock.
"$BB" dd if="$DEV" of=/tmp/root.sb bs=4096 count=1 || recover "Superblock read failed"
[ "$("$BB" wc -c </tmp/root.sb)" -eq 4096 ] || recover "Short superblock read"
magic=$("$BB" od -An -tx1 -j 1080 -N 2 /tmp/root.sb | "$BB" tr -d '[:space:]')
uuid=$("$BB" od -An -tx1 -j 1128 -N 16 /tmp/root.sb | "$BB" tr -d '[:space:]')
[ "$magic" = 53ef ] && [ "$uuid" = c246171955af4cdcb9cecd26dabad35d ] || recover "Unexpected ext4 magic/UUID"
log "Root identity matched: $DEV"
"$BB" mkdir -p "$NR" || recover "Cannot prepare root mount"
"$BB" mount -t ext4 -o ro,noload "$DEV" "$NR" || recover "Read-only root mount failed"
check_root() {
    [ -x "$NR/lib/systemd/systemd" ] &&
    [ "$("$BB" readlink "$NR/sbin/init")" = /lib/systemd/systemd ] &&
    [ -d "$NR/lib/modules/$("$BB" uname -r)" ] &&
    [ -f "$NR/etc/fstab" ] || return 1
    for p in dev proc sys; do
        [ -d "$NR/$p" ] && [ ! -L "$NR/$p" ] || return 1
    done
}
if ! check_root; then
    "$BB" umount "$NR" || hold "Invalid root and unmount failed"
    recover "Root contents do not match expected Debian image"
fi
if [ "$MODE" = verify ]; then
    "$BB" umount "$NR" || hold "Verify unmount failed"
    recover "READ-ONLY ROOT VERIFY PASS; no switch_root"
fi
# boot mode is intentionally different: journal replay/systemd may write.
# Use only after a separately approved installation and recovery review.
"$BB" umount "$NR" || hold "Cannot release validation mount"
"$BB" mount -t ext4 -o ro "$DEV" "$NR" || recover "Root boot mount failed"
check_root || { "$BB" umount "$NR" || hold "Unmount failed"; recover "Root recheck failed"; }
log "Moving mount trees to Debian root"
# Keep kernel log fd open while /dev is moved. Roll back partial moves.
# Moving /sys carries its configfs submount; gadget remains bound.
moved=
for p in dev sys proc; do
    if "$BB" mount -o move "/$p" "$NR/$p"; then
        moved="$p $moved"
    else
        for q in $moved; do
            "$BB" mount -o move "$NR/$q" "/$q" || hold "Mount rollback failed: $q"
        done
        "$BB" umount "$NR" || hold "Root rollback unmount failed"
        recover "Mount handover failed: $p"
    fi
done
log "Handing PID1 to /sbin/init (systemd)"
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
# switch_root must be PID1 and is irreversible once it frees initramfs.
# There is no guaranteed recovery if the new init fails after this point.
exec 3>&-
exec "$BB" switch_root "$NR" /sbin/init
'''


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse(data):
    """Read the single newc archive without extracting files to the host."""
    result = []
    pos = 0
    names = set()
    while pos + 110 <= len(data):
        head = data[pos:pos+110]
        need(head[:6] == b'070701', 'Unsupported archive header')
        f = [int(head[6+8*i:14+8*i], 16) for i in range(13)]
        pos += 110
        ns = f[11]
        need(ns > 0 and pos+ns <= len(data), 'Invalid archive name size')
        raw = data[pos:pos+ns]
        need(raw[-1:] == b'\0', 'Unterminated archive name')
        name = raw[:-1].decode('utf-8').removeprefix('./')
        pos = (pos+ns+3) & ~3
        need(pos+f[6] <= len(data), 'Truncated member')
        content = data[pos:pos+f[6]]
        pos = (pos+f[6]+3) & ~3
        need(name not in names, 'Duplicate member: '+name)
        names.add(name)
        result.append((name, raw, f, content))
        if name == 'TRAILER!!!':
            need(not any(data[pos:]), 'Unexpected trailing archive contents')
            return result
    raise RuntimeError('Missing newc trailer')


def encode(entries):
    out = bytearray()
    for name, raw, fields, content in entries:
        f = list(fields)
        f[6], f[11] = len(content), len(raw)
        out.extend(b'070701'+b''.join(f'{v:08x}'.encode() for v in f))
        out.extend(raw)
        out.extend(b'\0' * (-len(out) % 4))
        out.extend(content)
        out.extend(b'\0' * (-len(out) % 4))
    out.extend(b'\0' * (-len(out) % 512))
    return bytes(out)


def replace_once(data, old, new):
    need(data.count(old) == 1, 'Unexpected script structure: '+repr(old))
    return data.replace(old, new, 1)


def modify(entries):
    lookup = {e[0]: e for e in entries}
    init = lookup['init'][3]
    usb = lookup['bin/stage1-usb'][3]
    need(sha(init) == '4b2e7f17647d39ccd7c3e382b271c21875dd7433145a5b063a15979c9b3e5e4b', 'Unexpected init')
    need(sha(usb) == '3645da75ea71da7daf8a09b2e78f9c783ccff264027982aeb29e56c00de32430', 'Unexpected USB helper')
    init = replace_once(init, b'    base|usb)', b'    base|usb|storage)')
    init = replace_once(init, b'if [ "$MODE" = "usb" ]; then',
        b'if [ "$MODE" = "storage" ]; then\n    exec /bin/stage1-storage\n    hold "Storage helper exec failed"\nfi\n\nif [ "$MODE" = "usb" ]; then')
    usb = replace_once(usb, b'log "Waiting for USB host configuration"',
        b'if [ "${1:-}" = "--setup-only" ]; then\n    [ "$PORT" = 0 ] || fail "Expected ttyGS0"\n    log "ACM setup complete; no host wait"\n    exit 0\nfi\n\nlog "Waiting for USB host configuration"')
    changes = {'init': init, 'bin/stage1-usb': usb}
    need('bin/stage1-storage' not in lookup, 'Storage helper already exists')
    inode = max(e[2][0] for e in entries)+1
    new = ('bin/stage1-storage', b'bin/stage1-storage\0',
           [inode, 0o100755, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0], STORAGE.encode())
    result = [(n,r,f,changes.get(n,d)) for n,r,f,d in entries[:-1]]+[new, entries[-1]]
    for group, count in [('base',34), ('usb',26), ('vbus',25), ('mmc',14)]:
        plan = lookup['etc/stage1/'+group+'.plan'][3]
        need(plan.endswith(b'\n'), 'Plan has no final newline')
        rows = plan.decode().splitlines()
        need(len(rows) == count, 'Plan count mismatch')
        for row in rows:
            name, path = row.split()
            need(path.startswith('/lib/modules/'+KVER+'/'), 'Unexpected plan path')
            need(path[1:] in lookup and stat.S_ISREG(lookup[path[1:]][2][1]), 'Missing plan module: '+path)
    return result


def main():
    need(len(sys.argv) == 2, 'Usage: python3 e850-prepare-storage-boot.py "$OUT"')
    rootdir = Path(sys.argv[1]).resolve(strict=True)
    need(rootdir.parent == BUILD.resolve() and rootdir.name.startswith('debian12-rootfs-'), 'Wrong rootfs directory')
    need((rootdir/'SHA256SUMS').read_text().split() == [ROOT_HASH,'rootfs.ext4'], 'Wrong rootfs manifest')
    need((rootdir/'rootfs.ext4').stat().st_size == 3*1024**3, 'Wrong rootfs size')
    need((rootdir/'kernel.release').read_text().strip() == KVER, 'Wrong kernel release')
    need(sha((BUILD/'.config').read_bytes()) == CONFIG_HASH, 'Kernel config changed since review')
    original = {name:(BUILD/name).read_bytes() for name in RECOVERY}
    for name,data in original.items():
        need(sha(data) == RECOVERY[name], 'Original changed: '+name)
    arc = 'stage1-initramfs/initramfs-stage1.cpio.gz'
    srcdt = 'dt-verify/boot-stage1-usb-vbus-nocqe.dtb'
    entries = parse(gzip.decompress(original[arc]))
    result = modify(entries)
    encoded = encode(result)
    decoded = parse(encoded)
    need(len(decoded) == len(entries)+1, 'Unexpected candidate member count')
    before = {n:(f,d) for n,r,f,d in entries}
    for n,r,f,d in decoded:
        if n not in ('init','bin/stage1-usb','bin/stage1-storage'):
            need(before[n] == (f,d), 'Unexpected member change: '+n)
    archive = gzip.compress(encoded, compresslevel=9, mtime=0)
    need(len(archive) <= 0x300000, 'Candidate exceeds existing initramfs buffer')
    out = Path(tempfile.mkdtemp(prefix='storage-boot-candidate-',dir=BUILD))
    print('CANDIDATE_DIR='+str(out), flush=True)
    for n,r,f,d in decoded:
        if n in ('init','bin/stage1-usb','bin/stage1-storage','bin/stage1-load'):
            p = out/('source/'+n)
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(d)
    # Syntax-check using the actual archived ARM64 BusyBox under QEMU.
    with tempfile.TemporaryDirectory(dir=out) as td:
        bb=Path(td)/'busybox'
        bb.write_bytes(next(d for n,r,f,d in entries if n=='bin/busybox'))
        bb.chmod(0o755)
        for n in ('init','bin/stage1-usb','bin/stage1-storage','bin/stage1-load'):
            subprocess.run(['qemu-aarch64-static',str(bb),'sh','-n',str(out/'source'/n)],check=True)
        sb=Path(td)/'superblock-test'
        data=bytearray(4096);data[1080:1082]=bytes.fromhex('53ef');data[1128:1144]=bytes.fromhex(ROOT_UUID.replace('-',''));sb.write_bytes(data)
        for off,size,expected in [(1080,2,'53ef'),(1128,16,ROOT_UUID.replace('-',''))]:
            x=subprocess.check_output(['qemu-aarch64-static',str(bb),'od','-An','-tx1','-j',str(off),'-N',str(size),str(sb)],text=True)
            need(''.join(x.split())==expected,'BusyBox od identity check failed')
        print('ARM64 BusyBox syntax and superblock fixture: PASS',flush=True)
    candidate=out/'initramfs-storage-candidate.cpio.gz'
    candidate.write_bytes(archive)
    dtb=out/'boot-storage-disabled.dtb'
    dtb.write_bytes(original[srcdt])
    args=subprocess.check_output(['fdtget','-t','s',str(dtb),'/chosen','bootargs'],text=True).strip()
    need(args.split().count('e850.stage1=usb')==1 and not any(a.startswith(('root=','e850.storage=')) for a in args.split()),'Unexpected original bootargs')
    disabled=args.replace('e850.stage1=usb','e850.stage1=storage')+' e850.storage=off'
    subprocess.run(['fdtput','-t','s',str(dtb),'/chosen','bootargs',disabled],check=True)
    need(subprocess.check_output(['fdtget','-t','s',str(dtb),'/chosen','bootargs'],text=True).strip()==disabled,'DTB bootargs mismatch')
    props=subprocess.check_output(['fdtget','-p',str(dtb),'/dwmmc0@12100000'],text=True).splitlines()
    need('support-cmdq' not in props and dtb.stat().st_size<=0x40000,'No-CQE/DTB buffer check failed')
    config=(BUILD/'.config').read_text().splitlines()
    keys=['FHANDLE','FW_LOADER_USER_HELPER','USER_NS','AUTOFS_FS','TMPFS_XATTR','TMPFS_POSIX_ACL','CGROUP_PIDS']
    audit=[next((x for x in config if x.startswith('CONFIG_'+k+'=') or x=='# CONFIG_'+k+' is not set'),'CONFIG_'+k+' absent') for k in keys]
    (out/'SYSTEMD_CONFIG_REVIEW.txt').write_text('systemd v252 compatibility gaps; NOT a runtime failure verdict.\nhttps://github.com/systemd/systemd/blob/v252/README\n'+'\n'.join(audit)+'\n')
    (out/'BOOT_SCOPE.txt').write_text('HOST CANDIDATE ONLY. DTB e850.storage=off: no MMC loading.\nNo selected/approved installation partition; no target test or deployment.\nFuture explicit verify mode is ro,noload; boot mode may write and requires approval.\nRootfs UUID '+ROOT_UUID+'\nSystemd config review and actual boot validation required before deployment.\n')
    lines=[]
    for p in (candidate,dtb):
        data=p.read_bytes();lines.append(f'{p.name}: {len(data)} bytes (0x{len(data):x}), CRC32={zlib.crc32(data)&0xffffffff:08x}, SHA256={sha(data)}')
    (out/'ARTIFACTS.txt').write_text('\n'.join(lines)+'\n')
    for name in RECOVERY:
        need(sha((BUILD/name).read_bytes())==RECOVERY[name],'Original changed during preparation')
    print('\n'.join(lines))
    print('SYSTEMD CONFIG REVIEW:');print('\n'.join(audit))
    print('STORAGE_BOOT_CANDIDATE_READY='+str(out))
    print('PASS (HOST ONLY; STORAGE DISABLED; NOT BOOT TESTED)')


if __name__=='__main__':
    main()

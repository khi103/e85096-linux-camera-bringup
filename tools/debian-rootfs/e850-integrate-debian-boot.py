#!/usr/bin/env python3
"""Integrate the existing Debian image, matching kernel and Stage1 archive on WSL.
Only a new regular image file is mounted in a private host mount namespace.
No board access, flash, target block-device selection or reboot.
"""
import gzip
import hashlib
import importlib.util
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid

BASE = Path.home() / 'soc-project/linux510-out-base'
OLD = '5.10.157-g3b6b9ca51034-dirty'
REL = '5.10.157-debian-g3b6b9ca51034-dirty'
ROOT_HASH = '90f459bfecec5552be4ac87d973b3cb684daa8ac97d60763eb078f893af6c768'
OLD_UUID = 'c2461719-55af-4cdc-b9ce-cd26dabad35d'
HASHES = {
    '.config': '1e18aeb00fb1c34aee2780a833c4e2ac3a37381b695d49b72e593125896e3a59',
    'arch/arm64/boot/Image': '6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc',
    'Module.symvers': 'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6',
    'modules.order': '8eec9c696ecc384f4ca9e4347af4dd3ef439b055c57a7c2cc4656fe081e52098',
}
ARC_HASH = '45ea594fce8cfb87618c51af0fd1c1e8b49f480eabc38583b81eb0da1dcd0e4e'
DT_HASH = '1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16'
PARSER_HASH = '7876906b91f0e911b54ffbac73c58f96f010547041259f9cba3b3e47cb778d3a'


def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def run(*args, **kw):
    return subprocess.run([str(x) for x in args], check=True, **kw)


def output(*args):
    return run(*args, stdout=subprocess.PIPE, text=True).stdout.strip()


def field(p, f):
    return output('modinfo', '-F', f, p)


def archive_module_tree(entries, moddir, work, parser, root_uuid):
    prefix = 'lib/modules/' + OLD
    full = {n: d for n, _, _, d in entries}
    oldkos = sorted(n[len(prefix)+1:] for n in full if n.startswith(prefix+'/') and n.endswith('.ko'))
    need(len(oldkos) == 42, 'Expected the original 42-module boot subset')
    stage = work/'compact-root'
    compact = stage/'lib/modules'/REL
    compact.mkdir(parents=True)
    strip = Path.home()/'soc-project/toolchains/clang-r450784e/bin/llvm-strip'
    for name in oldkos:
        src = moddir/name
        need(src.is_file() and not src.is_symlink(), 'Missing matching module '+name)
        dst = compact/name
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.read_bytes().endswith(b'~Module signature appended~\n') or field(src, 'signer'):
            shutil.copyfile(src, dst)
        else:
            run(strip, '--strip-debug', '-o', dst, src)
        for key in ('name', 'vermagic', 'depends', 'softdep', 'firmware'):
            need(field(src, key) == field(dst, key), 'Strip changed '+key+': '+name)
        need(field(dst, 'vermagic').split()[0] == REL, 'Wrong vermagic '+name)
    for name in ('modules.builtin','modules.builtin.modinfo'):
        if (moddir/name).is_file():
            shutil.copyfile(moddir/name, compact/name)
    order = (moddir/'modules.order').read_text().splitlines()
    (compact/'modules.order').write_text(''.join(n+'\n' for n in order if n in oldkos))
    run('depmod', '-b', stage, REL)
    # Preserve the original plan order and test direct declared dependencies.
    norm = lambda s: s.replace('-', '_')
    builtin = {norm(Path(n).stem) for n in (compact/'modules.builtin').read_text().splitlines()}
    loaded = set()
    edits = {}
    for group, count in [('base',34),('usb',26),('vbus',25),('mmc',14)]:
        name = 'etc/stage1/'+group+'.plan'
        rows = full[name].decode().splitlines()
        need(len(rows) == count, 'Unexpected plan length')
        newrows = []
        for row in rows:
            mod, path = row.split()
            need(path.startswith('/'+prefix+'/'), 'Unexpected plan path')
            relative = path[len(prefix)+2:]
            need(relative in oldkos, 'Plan module missing: '+relative)
            ko = compact/relative
            need(norm(field(ko,'name')) == norm(mod), 'Plan/module name mismatch')
            deps = {norm(x) for x in field(ko,'depends').split(',') if x}
            need(deps <= loaded|builtin, 'Dependency order violation: '+mod+' '+str(deps-loaded-builtin))
            loaded.add(norm(mod))
            newrows.append(mod+' /lib/modules/'+REL+'/'+relative+'\n')
        edits[name] = ''.join(newrows).encode()
    need(len(loaded) == 42, 'Expected 42 unique early modules')
    helper = full['bin/stage1-storage']
    old_id = OLD_UUID.replace('-','').encode()
    need(helper.count(old_id) == 1, 'Unexpected UUID check in storage helper')
    edits['bin/stage1-storage'] = helper.replace(old_id, root_uuid.replace('-','').encode())
    # Reuse original non-module records, including static device nodes.
    result = [(n,r,f,edits.get(n,d)) for n,r,f,d in entries[:-1]
              if n != prefix and not n.startswith(prefix+'/')]
    inode = max(f[0] for _,_,f,_ in entries)+1
    for p in [compact]+sorted(compact.rglob('*')):
        need(not p.is_symlink() and (p.is_dir() or p.is_file()), 'Unexpected compact entry')
        n = 'lib/modules/'+REL+('' if p==compact else '/'+str(p.relative_to(compact)))
        mode = 0o40755 if p.is_dir() else 0o100644
        result.append((n,n.encode()+b'\0',[inode,mode,0,0,1,0,0,0,0,0,0,0,0],b'' if p.is_dir() else p.read_bytes()))
        inode += 1
    result.append(entries[-1])
    encoded = parser.encode(result)
    decoded = parser.parse(encoded)
    check = {n:(f,d) for n,_,f,d in decoded}
    for n,_,f,d in entries:
        if n != prefix and not n.startswith(prefix+'/') and n not in edits:
            need(check[n] == (f,d), 'Unintended archive change: '+n)
    need(sum(n.endswith('.ko') for n in check) == 42 and not any(OLD in n for n in check), 'Wrong archive module set')
    source = work/'initramfs-source'
    for n,_,_,d in decoded:
        if n in ('init','bin/stage1-load','bin/stage1-usb','bin/stage1-storage') or n.endswith('.plan'):
            p = source/n
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(d)
    with tempfile.TemporaryDirectory(dir=work) as td:
        bb = Path(td)/'busybox'
        bb.write_bytes(full['bin/busybox']);bb.chmod(0o755)
        for n in ('init','bin/stage1-load','bin/stage1-usb','bin/stage1-storage'):
            run('qemu-aarch64-static',bb,'sh','-n',source/n)
    arc = gzip.compress(encoded, compresslevel=9, mtime=0)
    need(len(arc) <= 0x300000, 'Initramfs exceeds established buffer')
    return arc


# Only the newly copied regular image is mounted. No /dev/mmc* or disk tools.
MOUNT_HELPER = r'''set -Eeuo pipefail
img=$1; mnt=$2; modules=$3; boot=$4; old=$5; rel=$6; uuid=$7; manifest=$8
[[ -f "$img" && ! -L "$img" && -d "$mnt" && ! -L "$mnt" ]]
! mountpoint -q "$mnt"
mount -t ext4 -o loop,rw,nodev,nosuid,noexec "$img" "$mnt"
trap 'umount "$mnt"' EXIT
src=$(findmnt -n -o SOURCE --mountpoint "$mnt")
[[ "$src" =~ ^/dev/loop[0-9]+$ ]]
[[ $(losetup --list --noheadings --raw --output BACK-FILE "$src") == "$img" ]]
mod=$(realpath -e "$mnt/lib/modules")
[[ "$mod" == "$mnt/"* && -d "$mod/$old" && ! -L "$mod/$old" && ! -e "$mod/$rel" ]]
[[ -d "$mnt/boot" && ! -L "$mnt/boot" && -d "$mnt/etc" && ! -L "$mnt/etc" ]]
[[ $(cat "$mnt/etc/fstab") == 'LABEL=rootfs / ext4 defaults,noatime 0 1' ]]
[[ $(readlink "$mnt/sbin/init") == /lib/systemd/systemd && $(stat -c %a "$mnt/lib/systemd/systemd") == 755 ]]
[[ -f "$mnt/etc/modprobe.d/e850-validation.conf" ]]
rm -rf -- "$mod/$old"
cp -a -- "$modules" "$mod/$rel"
chown -R root:root "$mod/$rel"
[[ $(find "$mod/$rel" -type f -name '*.ko' | wc -l) -eq 144 ]]
(cd "$mod/$rel" && sha256sum --quiet -c "$manifest")
for name in Image e850-storage-disabled.dtb initramfs-e850-storage.cpio.gz; do
    [[ ! -e "$mnt/boot/$name" && ! -L "$mnt/boot/$name" ]]
    install -m 644 "$boot/$name" "$mnt/boot/$name"
    cmp "$boot/$name" "$mnt/boot/$name"
done
printf 'UUID=%s / ext4 defaults,noatime 0 1\n' "$uuid" > "$mnt/etc/fstab"
[[ ! -e "$mod/$old" ]]
sync -f "$mnt"
echo 'Image-copy module and boot file verification: PASS'
'''


def main():
    need(len(sys.argv)==3, 'Usage: python3 e850-integrate-debian-boot.py ROOTFS_DIR KERNEL_DIR')
    root,new = (Path(x).resolve(strict=True) for x in sys.argv[1:])
    need(root == BASE/'debian12-rootfs-lh5OH0' and new == BASE/'systemd-kernel-RgINyh', 'Wrong verified build directories')
    oldimg = root/'rootfs.ext4'
    need(oldimg.is_file() and not oldimg.is_symlink() and oldimg.stat().st_size == 3*1024**3, 'Unexpected source image')
    for tool in ('sudo','unshare','mount','losetup','findmnt','tune2fs','e2fsck','dumpe2fs','modinfo','depmod','qemu-aarch64-static','fdtget'):
        need(shutil.which(tool), 'Missing host tool: '+tool)
    need(shutil.disk_usage(BASE).free >= 8*1024**3, 'Need at least 8 GiB free')
    need(digest(oldimg)==ROOT_HASH, 'Original Debian image fingerprint changed')
    need((new/'kernel.release').read_text().strip()==REL, 'Wrong kernel release')
    for name,h in HASHES.items():
        need(digest(new/name)==h, 'New kernel fingerprint changed: '+name)
    md = new/'module-root/lib/modules'/REL
    paths = sorted(md.rglob('*.ko'))
    need(len(paths)==144 and all(p.is_file() and not p.is_symlink() for p in paths), 'Wrong full module count')
    manifest = new/'module-files.sha256'
    rows = manifest.read_text().splitlines()
    expected = {str(p.relative_to(md)):digest(p) for p in paths}
    recorded = {n.removeprefix('./'):h for h,n in (row.split('  ',1) for row in rows)}
    need(len(rows)==144 and recorded==expected, 'Full module manifest mismatch')
    for p in paths:
        need(field(p,'vermagic').split()[0]==REL, 'Wrong full module vermagic: '+str(p))
    need(all(not p.is_symlink() for p in md.rglob('*')), 'Unexpected staging symlink')
    cand = BASE/'storage-boot-candidate-9gbtsu5f'
    arc = cand/'initramfs-storage-candidate.cpio.gz'; dt = cand/'boot-storage-disabled.dtb'
    need(digest(arc)==ARC_HASH and digest(dt)==DT_HASH, 'Storage candidate changed')
    helper=Path(__file__).resolve().with_name('e850-prepare-storage-boot.py')
    need(digest(helper)==PARSER_HASH,'Previous verified parser script missing or changed')
    spec=importlib.util.spec_from_file_location('e850_previous_parser',helper)
    parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
    work=Path(tempfile.mkdtemp(prefix='debian-integrated-',dir=BASE))
    print('INTEGRATION_DIR='+str(work),flush=True)
    new_uuid=str(uuid.uuid4())
    boot=work/'boot';boot.mkdir()
    image=(new/'arch/arm64/boot/Image').read_bytes()
    need(image[56:60]==b'ARMd' and len(image)<=0x3000000,'Unexpected ARM64 image/header size')
    text_off,image_size=struct.unpack_from('<QQ',image,8)
    need(text_off+max(len(image),image_size)<=0x8000000,'Kernel placement needs review')
    (boot/'Image').write_bytes(image)
    shutil.copyfile(dt,boot/'e850-storage-disabled.dtb')
    args=output('fdtget','-t','s',dt,'/chosen','bootargs').split()
    need(args.count('e850.storage=off')==1 and args.count('e850.stage1=storage')==1 and not any(a.startswith('root=') for a in args),'Unexpected storage DT mode')
    (boot/'initramfs-e850-storage.cpio.gz').write_bytes(archive_module_tree(parser.parse(gzip.decompress(arc.read_bytes())),md,work,parser,new_uuid))
    print('Matching 42-module initramfs: PASS (host checks only)',flush=True)
    dst=work/'rootfs-integrated.ext4'
    run('cp','--reflink=auto','--sparse=always','--',oldimg,dst)
    need(dst.is_file() and not dst.is_symlink() and digest(dst)==ROOT_HASH,'Image copy verification failed')
    # UUID change applies only to the new regular file, never to a device.
    before_features=next(x for x in output('dumpe2fs','-h',oldimg).splitlines() if x.startswith('Filesystem features:'))
    run('tune2fs','-U',new_uuid,dst)
    after_features=next(x for x in output('dumpe2fs','-h',dst).splitlines() if x.startswith('Filesystem features:'))
    need(before_features.split()==after_features.split(),'Filesystem feature change needs U-Boot compatibility review')
    run('e2fsck','-fn',dst)
    mnt=work/'mount';mnt.mkdir()
    run('sudo','unshare','--mount','--propagation','private','--','bash','-s','--',dst,mnt,md,boot,OLD,REL,new_uuid,manifest,input=MOUNT_HELPER,text=True)
    run('e2fsck','-fn',dst)
    need(dst.stat().st_size==oldimg.stat().st_size,'Image size changed')
    with dst.open('rb') as f: f.seek(1128); need(f.read(16)==uuid.UUID(new_uuid).bytes,'Image UUID mismatch')
    need(digest(oldimg)==ROOT_HASH,'Original image unexpectedly changed')
    info=output('dumpe2fs','-h',dst)
    (work/'ext4-superblock.txt').write_text(info+'\n')
    for n in ('kernel.release','config.diff','SHA256SUMS','module-files.sha256'):
        shutil.copyfile(new/n,work/('kernel-'+n))
    shutil.copyfile(new/'.config',work/'kernel-final.config')
    records=[]
    for p in [*sorted(boot.iterdir()),dst]:
        h=digest(p);records.append(f'{h}  {p.relative_to(work)}')
        print(f'{p.name}: {p.stat().st_size} B SHA256={h}',flush=True)
    (work/'SHA256SUMS').write_text('\n'.join(records)+'\n')
    (work/'BOOT_SCOPE.txt').write_text('HOST INTEGRATION ONLY; storage disabled; no installed partition selected.\nKernel release: '+REL+'\nRootfs UUID: '+new_uuid+'\nNo bootcmd/saveenv/flash instructions. HDMI/Wi-Fi remain disabled. Actual board boot not tested.\n')
    print('ROOTFS_UUID='+new_uuid)
    print('INTEGRATED_BOOT_READY='+str(work))
    print('DEBIAN BOOT INTEGRATION: PASS (HOST ONLY; NOT INSTALLED OR BOOT TESTED)')


if __name__=='__main__':
    main()

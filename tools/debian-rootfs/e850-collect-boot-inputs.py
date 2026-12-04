#!/usr/bin/env python3
"""Collect host-side inputs for E850 Debian boot integration. No target access."""
import gzip
import hashlib
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

BUILD = Path.home() / 'soc-project/linux510-out-base'
SRC = Path.home() / 'soc-project/linux510-vendor'
KVER = '5.10.157-g3b6b9ca51034-dirty'
EXPECTED_ROOT = '90f459bfecec5552be4ac87d973b3cb684daa8ac97d60763eb078f893af6c768'
EXPECTED_REF = 'ff875bb8fa31bfece6f6b1e937374761fea31170'
RECOVERY = {
    'stage0-initramfs/Image-stage0.gz': '940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc',
    'dt-verify/boot-stage1-usb-vbus-nocqe.dtb': '88d3daec06f785264caaea0b11434c4e4cd289ac297577b8e7a7a00ecd43946b',
    'stage1-initramfs/initramfs-stage1.cpio.gz': 'be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94',
}
BOOT_FILES = ['init', 'bin/stage1-load', 'bin/stage1-usb'] + [
    'etc/stage1/' + name + '.plan' for name in ('base', 'usb', 'vbus', 'mmc')
]
MANIFESTS = ['kernel.release', 'reference-commit.txt', 'reference-tools.sha256',
             'SHA256SUMS', 'BUILD_SCOPE.txt', 'module-names.txt', 'packages.txt',
             'deps-dpu.txt', 'deps-fimc-is.txt', 'deps-is-cis-ov5647.txt']


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda: f.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def run(args, cwd=None, timeout=30, required=True):
    try:
        p = subprocess.run([str(a) for a in args], cwd=cwd, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           errors='replace', timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        if required:
            raise
        return 'NOT AVAILABLE: ' + str(e) + '\n'
    if p.returncode and required:
        raise RuntimeError(str(args) + ': ' + p.stderr)
    if required:
        return p.stdout
    return p.stdout + p.stderr + '[exit=' + str(p.returncode) + ']\n'


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def copy(src, dst):
    require(src.is_file(), 'Missing file: ' + str(src))
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def archive_members(path):
    # Read a single gzip-compressed newc archive; never extract arbitrary paths.
    data = gzip.decompress(path.read_bytes())
    require(len(data) <= 64 * 1024**2, 'Unexpected recovery archive size')
    pos = 0
    entries = {}
    while pos + 110 <= len(data):
        head = data[pos:pos + 110]
        require(head[:6] in (b'070701', b'070702'), 'Invalid newc header')
        fields = [int(head[6 + 8*i:14 + 8*i], 16) for i in range(13)]
        mode, size, namesize = fields[1], fields[6], fields[11]
        pos += 110
        require(namesize > 0 and pos + namesize <= len(data), 'Invalid newc name')
        rawname = data[pos:pos + namesize]
        require(rawname.endswith(b'\0'), 'Invalid newc name terminator')
        name = rawname[:-1].decode('utf-8', errors='replace')
        if name.startswith('./'):
            name = name[2:]
        pos = (pos + namesize + 3) & ~3
        require(pos + size <= len(data), 'Truncated newc member')
        if name == 'TRAILER!!!':
            return entries
        require(name not in entries, 'Duplicate newc member: ' + name)
        entries[name] = (mode, data[pos:pos + size])
        pos = (pos + size + 3) & ~3
    raise RuntimeError('Missing newc trailer')


def main():
    require(len(sys.argv) == 2, 'Usage: python3 e850-collect-boot-inputs.py "$OUT"')
    out = Path(sys.argv[1]).resolve(strict=True)
    require(out.parent == BUILD.resolve() and out.name.startswith('debian12-rootfs-'),
            'Use the exact successful Debian output directory')
    root = out / 'rootfs.ext4'
    require(root.is_file() and root.stat().st_size == 3 * 1024**3, 'Unexpected rootfs size')
    require((out / 'kernel.release').read_text().strip() == KVER, 'Kernel release mismatch')
    require((out / 'reference-commit.txt').read_text().strip() == EXPECTED_REF, 'Reference commit mismatch')
    require((out / 'SHA256SUMS').read_text().split() == [EXPECTED_ROOT, 'rootfs.ext4'],
            'Rootfs recorded checksum mismatch')
    require((BUILD / '.config').is_file(), 'Missing kernel .config')
    work = Path(tempfile.mkdtemp(prefix='boot-integration-inputs-', dir=BUILD))
    review = work / 'review'
    local = work / 'local-source'
    review.mkdir()
    local.mkdir()
    print('OUTPUT:', work, flush=True)

    # Capture the existing successful build records, not a new 3 GiB image hash.
    for name in MANIFESTS:
        copy(out / name, review / 'debian' / name)
    copy(out / 'build.log', local / 'debian-build.log')
    copy(BUILD / '.config', review / 'kernel' / 'final.config')
    for name in ('modules.order', 'modules.builtin', 'modules.builtin.modinfo'):
        p = BUILD / name
        if p.is_file():
            copy(p, review / 'kernel' / name)
    lines = ['Recorded rootfs SHA256: ' + EXPECTED_ROOT,
             'Rootfs apparent bytes: ' + str(root.stat().st_size),
             'Rootfs allocated bytes: ' + str(root.stat().st_blocks * 512),
             'No new rootfs full checksum calculation; prior build check retained.',
             'Kernel release: ' + KVER, 'Reference commit: ' + EXPECTED_REF, '']
    for name, expected in RECOVERY.items():
        p = BUILD / name
        actual = digest(p)
        require(actual == expected, 'Recovery artifact changed: ' + name)
        lines.append(f'{actual}  {name} ({p.stat().st_size} bytes)')
    print('Existing boot artifact fingerprints: PASS', flush=True)

    # Use the exact recovery archive, not assumptions about current boot-root files.
    members = archive_members(BUILD / 'stage1-initramfs/initramfs-stage1.cpio.gz')
    write(review / 'initramfs' / 'archive-list.txt', '\n'.join(
        f'{mode:o}\t{len(data)}\t{name}' for name, (mode, data) in members.items()) + '\n')
    boot = BUILD / 'stage1-initramfs/boot-root'
    for name in BOOT_FILES:
        require(name in members, 'Missing recovery archive member: ' + name)
        mode, data = members[name]
        require(stat.S_ISREG(mode), 'Unexpected archive member type: ' + name)
        dst = review / 'initramfs' / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        same = (boot / name).is_file() and (boot / name).read_bytes() == data
        lines.append(f'Archive/boot-root {name}: ' + ('MATCH' if same else 'DIFFERENT OR MISSING'))
    if shutil.which('qemu-aarch64-static') and (boot / 'bin/busybox').is_file():
        if 'bin/busybox' in members and (boot / 'bin/busybox').read_bytes() == members['bin/busybox'][1]:
            write(review / 'initramfs' / 'busybox-applets.txt', run(
                ['qemu-aarch64-static', boot / 'bin/busybox', '--list'], required=False))
        else:
            lines.append('BusyBox applet execution skipped: archive/file mismatch')
    write(review / 'initramfs' / 'packaging-tools.txt', '\n'.join(
        str(p.relative_to(BUILD)) for d in (BUILD / 'stage0-initramfs', BUILD / 'stage1-initramfs', BUILD / 'usr')
        if d.is_dir() for p in d.glob('gen_init_cpio') if p.is_file()) + '\n')

    dtb = BUILD / 'dt-verify/boot-stage1-usb-vbus-nocqe.dtb'
    write(review / 'bootargs.txt', run(['fdtget', '-t', 's', dtb, '/chosen', 'bootargs'], required=False))
    write(review / 'debian' / 'ext4-superblock.txt', run(['dumpe2fs', '-h', root], required=False))
    for n, cmd in [('fstab', 'cat /etc/fstab'), ('init', 'stat /sbin/init'),
                   ('systemd', 'stat /lib/systemd/systemd')]:
        write(review / 'debian' / ('debugfs-' + n + '.txt'),
              run(['debugfs', '-R', cmd, root], required=False))

    # Preserve provenance and local modifications without publishing vendor source.
    head = run(['git', '-C', SRC, 'rev-parse', 'HEAD']).strip()
    write(review / 'kernel' / 'source-head.txt', head + '\n')
    write(review / 'kernel' / 'source-status.txt', run(['git', '-C', SRC, 'status', '--short']))
    write(local / 'vendor-tree.diff', run(['git', '-C', SRC, 'diff', '--no-ext-diff', '--no-textconv', '--binary', 'HEAD'], timeout=120))
    write(local / 'untracked-inventory.txt', run(['git', '-C', SRC, 'ls-files', '--others', '--exclude-standard']))
    # Keep selected text source additions locally. Other untracked paths stay in the inventory.
    additions = (local / 'untracked-inventory.txt').read_text().splitlines()
    saved, omitted = [], []
    total = 0
    for name in additions:
        p = SRC / name
        if (not name.startswith(('drivers/', 'arch/arm64/boot/dts/', 'include/')) or
            not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(SRC.resolve()) or
            p.stat().st_size > 4 * 1024**2 or total + p.stat().st_size > 32 * 1024**2 or
            not (p.suffix in ('.c', '.h', '.dts', '.dtsi', '.S') or p.name in ('Kconfig', 'Makefile', 'Kbuild'))):
            omitted.append(name)
            continue
        copy(p, local / 'untracked-source' / name)
        total += p.stat().st_size
        saved.append(name)
    write(local / 'untracked-saved.txt', '\n'.join(saved) + '\n')
    write(local / 'untracked-omitted.txt', '\n'.join(omitted) + '\n')
    for p in BUILD.glob('*.patch'):
        if p.is_file() and not p.is_symlink() and p.stat().st_size <= 8 * 1024**2:
            copy(p, local / 'existing-patches' / p.name)
    lines.append('Local-only vendor diff and untracked inventory preserved; not in review ZIP.')
    lines.append('Selected untracked files copied: ' + str(len(saved)) + '; omitted: ' + str(len(omitted)))

    modules = BUILD / 'stage1-initramfs/root/lib/modules' / KVER
    ko = sorted(modules.rglob('*.ko'))
    require(len(ko) == 144, 'Module staging count changed')
    write(review / 'kernel' / 'module-files.sha256', '\n'.join(
        digest(p) + '  ' + str(p.relative_to(modules)) for p in ko) + '\n')
    for name in ('modules.dep', 'modules.order', 'modules.builtin', 'modules.softdep'):
        if (modules / name).is_file():
            copy(modules / name, review / 'kernel' / ('staging-' + name))
    lines.append('Staged module files: ' + str(len(ko)))
    lines.append('No target access, flash, reboot, mount or rootfs rebuild performed.')
    write(review / 'SUMMARY.txt', '\n'.join(lines) + '\n')
    name = 'e850-boot-review-' + work.name.rsplit('-', 1)[-1] + '.zip'
    zip_path = work / name
    with zipfile.ZipFile(zip_path, 'x', compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(review.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(review))
    public = Path('/mnt/c/Users/Public')
    if public.is_dir():
        dst = public / name
        with zip_path.open('rb') as a, dst.open('xb') as b:
            shutil.copyfileobj(a, b)
        print('REVIEW_ZIP_WINDOWS=C:\\Users\\Public\\' + name)
    print('REVIEW_ZIP=' + str(zip_path))
    print('LOCAL_SOURCE_ONLY=' + str(local))
    print('BOOT INPUT COLLECTION: PASS (HOST ONLY)')


if __name__ == '__main__':
    main()

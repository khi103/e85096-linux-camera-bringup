#!/usr/bin/env python3
"""Host-only CRC32 reference manifest for a later U-Boot readback.
No board access, partition writes, or image modifications.
"""
import hashlib
import json
from pathlib import Path
import tempfile
import zlib

BASE = Path.home() / 'soc-project/linux510-out-base'
INTEGRATED = BASE / 'debian-integrated-fzq_8b47'
FLASH = BASE / 'flash-prep-gS79HJ'
IMAGE = INTEGRATED / 'rootfs-integrated.ext4'
SIZE = 3221225472
SECTOR = 512
CHUNK = 16 * 1024 * 1024
EXPECTED = '2825d9e4000e58d59e9a24736e2284587b90261aabf752ade20f19f84c4d53fb'
BOOT = {
    'Image': (46926148, '6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc'),
    'e850-storage-disabled.dtb': (161412, '1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16'),
    'initramfs-e850-storage.cpio.gz': (2336451, '7671d90d4d2526be2cd0f1550ee349c39c9b43aa0977b9523227ff54df38fd5d'),
}
SPARSE_HASH = 'b8eb781d161f5fd66f31b68d57395f2b697555d5bfcf12b26dbf147caec3f025'


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def fingerprint(p, size, expected, chunk):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size == size,
         'Unexpected input: ' + str(p))
    h = hashlib.sha256()
    rows = []
    offset = 0
    with p.open('rb') as f:
        while data := f.read(chunk):
            h.update(data)
            rows.append((offset, len(data), f'{zlib.crc32(data) & 0xffffffff:08x}'))
            offset += len(data)
    need(offset == size and h.hexdigest() == expected, 'SHA256 mismatch: ' + str(p))
    return rows


def main():
    need((FLASH / 'SHA256SUMS').read_text().split() == [SPARSE_HASH, 'rootfs-integrated.simg'],
         'Unexpected sparse manifest')
    need((FLASH / 'rootfs-integrated.simg').stat().st_size == 1092444344,
         'Unexpected sparse image size')
    rows = fingerprint(IMAGE, SIZE, EXPECTED, CHUNK)
    need(len(rows) == 192 and all(off % SECTOR == n % SECTOR == 0 for off, n, _ in rows),
         'Unexpected readback geometry')
    boot_rows = []
    for name, (size, expected) in BOOT.items():
        result = fingerprint(INTEGRATED / 'boot' / name, size, expected, size)
        need(len(result) == 1, 'Unexpected boot file geometry')
        boot_rows.append({'name': name, 'bytes': size, 'crc32': result[0][2], 'sha256': expected})
    out = Path(tempfile.mkdtemp(prefix='readback-reference-', dir=FLASH))
    with (out / 'rootfs-readback.tsv').open('x') as f:
        f.write('index\trelative_lba_hex\tsector_count_hex\tbyte_count_hex\tcrc32\n')
        for i, (off, n, crc) in enumerate(rows):
            f.write(f'{i}\t0x{off//SECTOR:x}\t0x{n//SECTOR:x}\t0x{n:x}\t{crc}\n')
    (out / 'boot-files.json').write_text(json.dumps(boot_rows, indent=2) + '\n')
    (out / 'SCOPE.txt').write_text(
        'HOST REFERENCE ONLY; no board readback yet. LBA values are relative to\n'
        'the start of the future approved partition. Confirm actual GPT, block\n'
        'size, RAM buffer and recovery before using any readback command.\n'
        'CRC32 detects accidental corruption, not cryptographic authenticity.\n'
        'Source ext4 SHA256: ' + EXPECTED + '\n')
    print('ROOTFS SHA256: PASS; readback chunks:', len(rows))
    for item in boot_rows:
        print(f"{item['name']}: {item['bytes']} bytes CRC32={item['crc32']}")
    print('READBACK_REFERENCE_READY=' + str(out))
    print('HOST ONLY; NOT FLASHED OR READ BACK')


if __name__ == '__main__':
    main()

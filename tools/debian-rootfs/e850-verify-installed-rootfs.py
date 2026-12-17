#!/usr/bin/env python3
"""E850-96 post-flash readback via an exclusive UART connection.
Only read MMC into previously validated RAM and compare CRC32. Never flash,
change persistent environment, mount a filesystem, boot or reset the board.
--image-dir alone checks the local image. Live use requires the U-Boot prompt
and quitting Minicom without reset.
"""
import argparse
import csv
import hashlib
import json
import runpy
import fcntl
import os
from pathlib import Path
import re
import select
import shutil
import subprocess
import sys
import tempfile
import termios
import time
import tty

FLASH = Path.home() / 'soc-project/linux510-out-base/flash-prep-gS79HJ'
REF = FLASH / 'readback-reference-z_0ilo17/rootfs-readback.tsv'
PORT = '/dev/ttyUSB0'
START, END = 0x88b010, 0x747bfaf
RAM, BUFFER = 0x88000000, 0x1400000
COUNT, CHUNK, SECTOR = 192, 0x1000000, 512


def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def reference(path):
    with path.open(newline='') as f:
        reader = csv.DictReader(f, delimiter='\t')
        need(reader.fieldnames == ['index', 'relative_lba_hex', 'sector_count_hex', 'byte_count_hex', 'crc32'], 'Unexpected reference header')
        rows = list(reader)
    need(len(rows) == COUNT, 'Expected 192 reference rows')
    result = []
    for i, row in enumerate(rows):
        rel, sectors, size = (int(row[k], 16) for k in ('relative_lba_hex', 'sector_count_hex', 'byte_count_hex'))
        need(int(row['index']) == i and rel == i * (CHUNK // SECTOR), 'Invalid reference offset')
        need(sectors == CHUNK // SECTOR and size == CHUNK <= BUFFER, 'Invalid reference size')
        need(re.fullmatch('[0-9a-f]{8}', row['crc32']), 'Invalid reference CRC')
        need(START + rel + sectors - 1 <= END, 'Read outside userdata')
        result.append((START + rel, sectors, size, row['crc32']))
    return result


def validate_layout(text):
    need(re.search(r'\bmemory\[0\]\s+\[0x80000000-0xffffffff\]', text, re.I), 'Unexpected DRAM bank0')
    m = re.search(r'reserved\.count\s*=\s*(0x[0-9a-f]+|\d+)', text, re.I)
    ranges = re.findall(r'reserved\[\d+\]\s+\[0x([0-9a-f]+)-0x([0-9a-f]+)\]', text, re.I)
    need(m and int(m[1], 0) == len(ranges) == 7, 'Unexpected LMB reservations')
    for lo, hi in ranges:
        need(RAM + BUFFER - 1 < int(lo, 16) or RAM > int(hi, 16), 'Readback buffer overlaps LMB reservation')


def validate_part(text):
    matches = re.findall(r'^\s*24\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+"userdata"\s*$', text, re.M | re.I)
    need(len(matches) == 1 and tuple(int(x, 16) for x in matches[0]) == (START, END), 'Unexpected userdata extent')
    need('Partition Map for mmc device 0' in text, 'Unexpected MMC device')


def check_read(text, lba, sectors):
    pat = rf'MMC read:\s*dev #\s*0,\s*block #\s*{lba},\s*count\s*{sectors}\s*\.\.\.\s*{sectors}\s+blocks read:\s*OK\b'
    need(re.search(pat, text), f'MMC read failed or unexpected response at LBA 0x{lba:x}')


def parse_crc(text, size):
    matches = re.findall(r'crc32 for\s+([0-9a-f]+)\s*\.\.\.\s*([0-9a-f]+)\s*==>\s*([0-9a-f]{8})\b', text, re.I)
    need(len(matches) == 1, 'Missing or ambiguous CRC32 response')
    lo, hi, crc = matches[0]
    need(int(lo, 16) == RAM and int(hi, 16) == RAM + size - 1, 'Unexpected CRC32 range')
    return crc.lower()


def check_port(port=PORT):
    need(re.fullmatch(r'/dev/ttyUSB[0-9]+', port) and not Path(port).is_symlink(),
         'Specify an FTDI ttyUSB device')
    p = (Path('/sys/class/tty') / Path(port).name / 'device').resolve(strict=True)
    need(any((a/'idVendor').is_file() and (a/'idProduct').is_file()
             and (a/'idVendor').read_text().strip() == '0403'
             and (a/'idProduct').read_text().strip() == '6001' for a in (p, *p.parents)), 'Port is not the expected FTDI adapter')
    need(shutil.which('fuser'), 'fuser required to check UART ownership')
    r = subprocess.run(['fuser', port], capture_output=True, text=True)
    need(r.returncode == 1 and not r.stdout.strip() and not r.stderr.strip(), 'UART busy or ownership check failed; quit Minicom first')


class UART:
    def __init__(self, fd, log):
        self.fd, self.log = fd, log

    def command(self, command, timeout=90):
        data = (command + '\r').encode('ascii')
        need(os.write(self.fd, data) == len(data), 'Incomplete UART write')
        deadline = time.monotonic() + timeout
        buf = bytearray()
        while time.monotonic() < deadline:
            if not select.select([self.fd], [], [], max(0, deadline - time.monotonic()))[0]:
                break
            chunk = os.read(self.fd, 4096)
            need(chunk, 'UART disconnected')
            self.log.write(chunk)
            self.log.flush()
            buf.extend(chunk)
            need(len(buf) < 262144, 'Unexpected UART output length')
            text = buf.decode('ascii', errors='replace').replace('\r', '')
            echoed = re.search(r'(?:^|\n)(?:=> )?' + re.escape(command) + r'\n', text)
            if echoed and re.search(r'\n=> $', text):
                return text
        raise RuntimeError('U-Boot prompt/echo timeout: ' + command + '\n' + buf[-2000:].decode(errors='replace'))


def verify(uart, rows, results, current=False):
    version = uart.command('version')
    if current:
        need(len(re.findall(r'(?m)^U-Boot 2026[.]01(?:-dirty)?(?: |$)', version)) == 1,
             'Expected E850-96 U-Boot 2026.01')
    else:
        need('U-Boot 2026.01-dirty' in version, 'Wrong bootloader')
    validate_layout(uart.command('bdinfo'))
    need('mmc0(part 0) is current device' in uart.command('mmc dev'), 'Not MMC0 user area')
    info = uart.command('mmc info')
    need('mmc@12100000' in info and re.search(r'Rd Block Len:\s*512\b', info), 'Wrong MMC or sector size')
    validate_part(uart.command('mmc part'))
    print('U-Boot / RAM / MMC0 / userdata guards: PASS', flush=True)
    results.write('index\tabsolute_lba_hex\texpected_crc32\tactual_crc32\tstatus\n')
    for i, (lba, sectors, size, expected) in enumerate(rows):
        check_read(uart.command(f'mmc read {RAM:x} {lba:x} {sectors:x}'), lba, sectors)
        actual = parse_crc(uart.command(f'crc32 {RAM:x} {size:x}'), size)
        ok = actual == expected
        results.write(f'{i}\t0x{lba:x}\t{expected}\t{actual}\t{"PASS" if ok else "FAIL"}\n')
        results.flush()
        need(ok, f'CRC mismatch chunk {i}: expected {expected}, actual {actual}; do not reflash or boot')
        if i == 0 or (i + 1) % 8 == 0:
            print(f'READBACK {i+1}/{len(rows)} PASS', flush=True)
    print('ROOTFS READBACK CRC32: 192/192 PASS (3 GiB)', flush=True)
    # U-Boot parses device:partition identifiers in hexadecimal, not decimal.
    listing = uart.command('ext4ls mmc 0:18 /boot')
    if current:
        need(re.search(r'^\s*46926148\s+Image-r3\s*$', listing, re.M), 'Image-r3 missing')
        detail = uart.command('ext4ls mmc 0:18 /boot/e850-r3-tmu-trial')
        for name in ('ov5647.dtb', 'trial-initramfs.cpio.gz'):
            need(re.search(r'^\s*[1-9]\d*\s+' + re.escape(name) + r'\s*$', detail, re.M),
                 'Boot file missing: ' + name)
        print('E850 OV5647 EXT4 DIRECTORY OK')
        return
    print(listing)
    for name in ('Image', 'e850-storage-disabled.dtb', 'initramfs-e850-storage.cpio.gz'):
        need(re.search(r'\b' + re.escape(name) + r'\s*$', listing, re.M), 'Boot file missing: '+name)
    print('U-BOOT EXT4 /boot LISTING: PASS', flush=True)


def image_rows(folder, out):
    image = folder / 'e850-ov5647.ext4'
    need(folder.resolve(strict=True) == folder and folder.is_dir() and
         not folder.stat().st_mode & 0o077, 'Private image directory required')
    sums = folder / 'SHA256SUMS'
    need(sums.resolve(strict=True) == sums and sums.is_file(), 'Missing SHA256SUMS')
    lines = sums.read_text().splitlines()
    for item in ('build.json', 'e850-ov5647.ext4'):
        path = folder / item
        need(path.resolve(strict=True) == path and path.is_file(), 'Invalid image input path')
        found = [line[:64] for line in lines if line[64:] == '  ' + item]
        need(len(found) == 1 and re.fullmatch('[0-9a-f]{64}', found[0]), 'Image SHA256 missing')
        if item == 'build.json':
            need(hashlib.sha256(path.read_bytes()).hexdigest() == found[0], 'Metadata mismatch')
            meta = json.loads(path.read_text())
            need(meta['release'] == '5.10.157-debian-r3-g3b6b9ca51034-dirty' and
                 meta['image_bytes'] == CHUNK*COUNT and meta['module_count'] == 77,
                 'Unexpected image profile')
        else:
            expected = found[0]
    helper = Path(__file__).resolve().with_name('e850-prepare-readback.py')
    need(hashlib.sha256(helper.read_bytes()).hexdigest() ==
         'a091c5251c6885c70fdda0bc26f22a3c5cd987a6114fd2921a866f6b1fb91b4d', 'Fingerprint helper')
    parts = runpy.run_path(str(helper))['fingerprint'](image, COUNT*CHUNK, expected, CHUNK)
    ref = out / 'rootfs-readback.tsv'
    with ref.open('x') as f:
        f.write('index\trelative_lba_hex\tsector_count_hex\tbyte_count_hex\tcrc32\n')
        for i, (offset, size, crc) in enumerate(parts):
            f.write(f'{i}\t{offset//SECTOR:x}\t{size//SECTOR:x}\t{size:x}\t{crc}\n')
    return reference(ref)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--image-dir', type=Path)
    cli.add_argument('--port')
    cli.add_argument('--at-uboot-prompt', action='store_true')
    args = cli.parse_args()
    os.umask(0o077)
    if args.image_dir:
        folder = args.image_dir.expanduser().absolute()
        need(folder.resolve(strict=True) == folder and folder.is_dir() and not folder.stat().st_mode & 0o077,
             'Expected private image folder')
        out = Path(tempfile.mkdtemp(prefix='readback-', dir=folder.parent))
        rows = image_rows(folder, out)
        print('HOST_REFERENCE_OK', len(rows), out, flush=True)
        if not args.at_uboot_prompt:
            need(not args.port, 'Do not specify a port for a host-only check')
            print('UART_NOT_OPENED')
            return
        need(args.port and sys.stdin.isatty(), 'Confirm FTDI port in a local terminal')
        port = args.port
    else:
        need(args.at_uboot_prompt and not args.port, 'Specify --image-dir for an OV5647 release')
        rows = reference(REF)
        out = Path(tempfile.mkdtemp(prefix='installed-readback-', dir=FLASH))
        port = PORT
    check_port(port)
    print('READBACK_LOG_DIR=' + str(out), flush=True)
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    original = termios.tcgetattr(fd)
    try:
        fcntl.ioctl(fd, termios.TIOCEXCL)
        tty.setraw(fd, termios.TCSANOW)
        cfg = termios.tcgetattr(fd)
        cfg[2] = (cfg[2] | termios.CLOCAL | termios.CREAD) & ~(termios.HUPCL | getattr(termios, 'CRTSCTS', 0))
        cfg[4] = cfg[5] = termios.B115200
        termios.tcsetattr(fd, termios.TCSANOW, cfg)
        termios.tcflush(fd, termios.TCIFLUSH)
        with (out/'uart.raw').open('xb') as log, (out/'readback.tsv').open('x') as results:
            verify(UART(fd, log), rows, results, current=args.image_dir is not None)
        print('INSTALLED ROOTFS READBACK: PASS (NOT BOOT TESTED)', flush=True)
    finally:
        try:
            original[2] &= ~termios.HUPCL
            termios.tcsetattr(fd, termios.TCSANOW, original)
            fcntl.ioctl(fd, termios.TIOCNXCL)
        finally:
            os.close(fd)


if __name__ == '__main__':
    try:
        main()
    except (Exception, KeyboardInterrupt) as e:
        print('STOP: ' + str(e), file=sys.stderr)
        print('No automatic retry, reboot, or write. Preserve logs and check UART.', file=sys.stderr)
        sys.exit(1)

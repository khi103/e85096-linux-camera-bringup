#!/usr/bin/env python3
"""Start the verified E850 WLAN driver on a clean saved-profile boot."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time


RELEASE = '5.10.157-debian-r3-g3b6b9ca51034-dirty'
MODULES = {
    'scsc_log_collection': ('kernel/drivers/misc/samsung/scsc', 'a6c7601fad2d590533989b1d45880aee905de5a00de3131a548565629a29a4c2'),
    'scsc_logring': ('kernel/drivers/misc/samsung/scsc', 'f0797d7ac6c0f468eb1040d51d2dbad9d4cf921b0dad9f07028d2ad4d9b73be7'),
    'scsc_platform_mif': ('kernel/drivers/misc/samsung/scsc', '09ed361fb0b4c9aae0d49e2e3ad6c15da64f09b7c67935e6a135f5d6e1be8628'),
    'scsc_mx': ('updates/e850-wifi', '0a77e3c9fc1374c9be53493fbac85049a714cf06fb70c6b3e641e30f4c8bf966'),
    'scsc_wifilogger': ('kernel/drivers/net/wireless/scsc', '55a5e37f7595dd264479345672f0bb83539e6eea4b31ac88fa8df6f90051170d'),
    'scsc_wlan': ('updates/e850-wifi', '04109247d72cbf349e008d25db117adf95e1229e32c9087f72348efcd5dd2ea9'),
}
FIRMWARE = Path('/vendor/etc/wifi')
FIRMWARE_MANIFEST = '3fac29025e983fc376339698b901471e4d99c0073e357e26c48f786cbff68254'
DHCP_SHA = 'fb2d789da04796745b141f426604309b824afdead201b5477927098e002d1897'
FAULT = re.compile(rb'kernel panic|Unable to handle kernel|Internal error: Oops|\bBUG:|\[BUG\]|'
                   rb'WARNING: CPU:|soft lockup|hard lockup|RCU.*stall|acpm_tmu.*IPC error|Unhandled fault|'
                   rb'CFI failure|System MMU fault|E850_CORE STOP|EXT4-fs error|Buffer I/O error|'
                   rb'Unexpected interrupt latency|CSIS_ERR_LOST_FS_VC|DTP detected|firmware panic', re.I)
# The pinned firmware emits these exact APM progress records at KERN_EMERG.
# Host-side replay covers both successful prior startups and the stopped boot.
WLBT_APM_PROGRESS = re.compile(
    rb'wlbt: [0-9A-F]{8} (?:\*{13}DONE apm_ipc_protocol_setup\(void\) \\x0a|'
    rb'\*{13}\\x0a|BUCK10_LDOS Command sequence completed|APM IPC apm_proto_check_valid_ack\(\)|'
    rb'APM IPC -- CMD (?:[89]|1[0-9]|20|2[2-9]|3[0-4]) VALID !)'
)
LATENCY = b'dwmmc_exynos 12100000.dwmmc0: Unexpected interrupt latency'
STORAGE_FAULT = re.compile(
    rb'I/O error|EXT4-fs (?:error|warning)|JBD2:.*(?:error|abort)|'
    rb'(?:mmc0:|mmcblk0:|12100000\.dwmmc0:).*(?:timeout|timed out|crc error|error -\d+)', re.I)


def root_healthy():
    mounts = Path('/proc/mounts').read_text().splitlines()
    return (any(f[:3] == ['/dev/mmcblk0p24', '/', 'ext4'] and 'rw' in f[3].split(',')
                for f in map(str.split, mounts)) and
            read('/sys/fs/ext4/mmcblk0p24/errors_count') == '0')


def pending_irq_record(record):
    body = record.partition(b';')[2]
    return (re.fullmatch(rb'4,\d+,\d+,-;', record[:len(record)-len(body)]) is not None and
            body in (LATENCY + b'\n', LATENCY + b'\n SUBSYSTEM=platform\n DEVICE=+platform:12100000.dwmmc0\n'))


def verify_storage_progress():
    # Re-read the first page of this installed service without the page cache.
    # Never touch a raw block device or write a test file.
    path = Path(__file__)
    require(root_healthy() and path.resolve(strict=True) == path and
            path.stat().st_dev == Path('/').stat().st_dev and path.is_file() and
            path.stat().st_uid == 0 and not path.stat().st_mode & 0o022, 'storage probe path')
    with path.open('rb') as f:
        page = f.read(4096)
    require(len(page) == 4096, 'short storage reference')
    counters = Path('/sys/block/mmcblk0/stat')
    before = int(read(counters).split()[0])
    proc = subprocess.run(['/usr/bin/dd', 'if=' + str(path), 'iflag=direct', 'bs=4096',
                           'count=1', 'status=none'], capture_output=True, timeout=3)
    require(proc.returncode == 0 and proc.stdout == page and not proc.stderr and
            int(read(counters).split()[0]) > before and root_healthy(), 'storage progress unconfirmed')


def early_storage_event(record, prefix, archive):
    # The timer saw a pending IRQ. Only classify history preceding a successful
    # root remount, never a new event during initialization or WLAN activation.
    if not pending_irq_record(record):
        return False
    return (archive.startswith(prefix + record) and
            archive.count(b'Unexpected interrupt latency') == 1 and
            re.search(rb'(?m)^\d+,\d+,\d+,-;EXT4-fs \(mmcblk0p24\): re-mounted\. Opts: ',
                      archive[len(prefix)+len(record):]) is not None and
            not STORAGE_FAULT.search(archive) and root_healthy())


ZONES = {'LITTLE0', 'LITTLE1', 'G3D'}


def classify_kernel_record(level, body, *, wlbt_starting=False):
    if FAULT.search(body):
        return 'FAULT'
    if (wlbt_starting and level == 0 and
            WLBT_APM_PROGRESS.fullmatch(body.removesuffix(b'\n')) is not None):
        return 'VENDOR_PROGRESS'
    if level % 8 <= 2:
        return 'REVIEW'
    return 'NORMAL'


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def read(path):
    return Path(path).read_text().strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_mode(path, mode):
    s = path.lstat()
    return stat.S_ISREG(s.st_mode) and s.st_uid == 0 and stat.S_IMODE(s.st_mode) == mode


def command(args, monitor, timeout=12):
    process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        until = time.monotonic() + timeout
        while True:
            try:
                out, _ = process.communicate(timeout=.25)
                break
            except subprocess.TimeoutExpired:
                monitor.drain()
                require(time.monotonic() < until, 'command timeout ' + args[0])
    except BaseException:
        process.kill()
        try:
            process.communicate(timeout=1)
        except subprocess.TimeoutExpired:
            pass
        raise
    monitor.drain()
    require(process.returncode == 0, 'command failed ' + args[0])
    return out.strip()


class KernelMonitor:
    def __init__(self):
        self.fd = os.open('/dev/kmsg', os.O_RDONLY | os.O_NONBLOCK)
        self.live_latency = None
        self.history = bytearray()
        self.last = -1
        self.wlbt_starting = False
        self.wlbt_progress = 0
        self.review_count = 0
        try:
            os.lseek(self.fd, 0, os.SEEK_SET)
        except BaseException:
            os.close(self.fd)
            raise

    def drain(self):
        until = time.monotonic() + 3
        while time.monotonic() < until:
            try:
                data = os.read(self.fd, 65536)
            except BlockingIOError:
                require(self.last >= 0, 'kernel log empty')
                return
            m = re.match(rb'^([0-9]+),([0-9]+),[0-9]+,[^;\n]+;', data)
            require(m and int(m[2]) == self.last + 1, 'kernel log sequence gap')
            self.last = int(m[2])
            kind = classify_kernel_record(int(m[1]), data[m.end():], wlbt_starting=self.wlbt_starting)
            require(not STORAGE_FAULT.search(data[m.end():]), f'storage fault at seq {self.last}')
            if self.history is not None:
                if kind == 'FAULT' and data[m.end():].startswith(LATENCY):
                    path = Path('/run/e850-platform-startup.kmsg')
                    require(file_mode(path, 0o644) and path.stat().st_size <= 8*1024*1024 and
                            early_storage_event(data, bytes(self.history), path.read_bytes()),
                            f'unresolved storage event at seq {self.last}')
                    print(f'WLAN_KMSG_EARLY_MMC_REVIEW seq={self.last}', file=sys.stderr)
                    kind = 'REVIEW'
                self.history.extend(data)
                require(len(self.history) <= 8*1024*1024, 'startup history limit')
            elif (kind == 'FAULT' and self.wlbt_starting and self.live_latency is None
                  and pending_irq_record(data)):
                self.live_latency = self.last
                print(f'WLAN_MMC_PENDING seq={self.last}', file=sys.stderr)
                kind = 'REVIEW'
            require(kind != 'FAULT', f'kernel fault signature at seq {self.last}')
            if kind == 'REVIEW':
                self.review_count += 1
                if self.review_count <= 8:
                    print(f'WLAN_KMSG_REVIEW seq={self.last} priority={int(m[1]) % 8}', file=sys.stderr)
            if kind == 'VENDOR_PROGRESS':
                self.wlbt_progress += 1
        raise RuntimeError('kernel log drain timeout')

    def close(self):
        os.close(self.fd)


def temperature(phase='manual'):
    seen = set()
    peak = 0
    for zone in Path('/sys/class/thermal').glob('thermal_zone*'):
        name = read(zone / 'type').removesuffix('_THERMAL')
        if name in ZONES:
            value = int(read(zone / 'temp'))
            mode = read(zone / 'mode')
            print(f'WLAN_THERMAL phase={phase} zone={name} milli_c={value} mode={mode}', file=sys.stderr, flush=True)
            require(name not in seen and mode == 'enabled' and
                    5000 <= value < 76000 and value != 10000, 'thermal state ' + name)
            seen.add(name)
            peak = max(peak, value)
    require(seen == ZONES, 'thermal zones missing')
    return peak


def wait_for_phy_margin(monitor):
    # Reserve headroom before turning on the radio. Do not retry PHY activation.
    deadline = time.monotonic() + 30
    stable = 0
    while time.monotonic() < deadline:
        monitor.drain()
        peak = temperature('before_phy')
        stable = stable + 1 if peak < 76000 else 0
        if stable >= 3:
            require(time.monotonic() < deadline, 'WLAN PHY preparation timeout')
            return
        time.sleep(1)
    raise RuntimeError('WLAN PHY margin not reached')


def firmware():
    require(FIRMWARE.resolve(strict=True) == FIRMWARE and
            Path('/lib/etc/wifi').resolve(strict=True) == FIRMWARE, 'firmware location differs')
    entries = {}
    for p in FIRMWARE.rglob('*'):
        s = p.lstat()
        require(s.st_uid == 0 and not s.st_mode & 0o022, 'firmware ownership or mode differs')
        if stat.S_ISREG(s.st_mode):
            require(s.st_size <= 2 * 1024 * 1024 and len(entries) < 10, 'firmware size or count differs')
            entries[str(p.relative_to(FIRMWARE))] = [s.st_size, digest(p)]
        else:
            require(stat.S_ISDIR(s.st_mode), 'firmware path type differs')
    manifest = json.dumps(entries, sort_keys=True, separators=(',', ':')).encode()
    require(hashlib.sha256(manifest).hexdigest() == FIRMWARE_MANIFEST, 'firmware manifest differs')


def live_modules():
    return {row[0] for line in read('/proc/modules').splitlines() if (row := line.split())[4] == 'Live'}


def paths(monitor):
    root = Path('/lib/modules', RELEASE).resolve(strict=True)
    result = {}
    available = live_modules()
    require(not (available & (set(MODULES) | {'scsc_bt'})), 'WLAN or wireless Bluetooth already loaded')
    for name, (directory, expected) in MODULES.items():
        path = root / directory / (name + '.ko')
        selected = command(['/sbin/modinfo', '-n', name], monitor)
        require(Path(selected).resolve(strict=True) == path and path.resolve(strict=True) == path
                and file_mode(path, 0o644) and digest(path) == expected, 'module identity or index ' + name)
        dependencies = command(['/sbin/modinfo', '-F', 'depends', str(path)], monitor).split(',')
        depends = {dependency.replace('-', '_') for dependency in dependencies if dependency}
        require(depends <= available, 'unreviewed or missing dependency ' + name)
        available.add(name)
        result[name] = path
    return result


def start(monitor):
    require(os.geteuid() == 0 and os.uname().release == RELEASE and
            read('/proc/1/comm') == 'systemd' and read('/sys/devices/system/cpu/online') == '0-7' and
            read('/proc/sys/kernel/tainted') == '12288', 'native boot state differs')
    require(file_mode(Path('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf'), 0o600), 'WLAN profile mode differs')
    dhcp = Path('/etc/systemd/network/20-wlan0.network')
    require(file_mode(dhcp, 0o644) and digest(dhcp) == DHCP_SHA, 'IPv4 DHCP configuration differs')
    require(not Path('/sys/class/net/wlan0').exists(), 'wlan0 already exists')
    temperature('before_modules')
    firmware()
    monitor.drain()
    monitor.history = None
    modules = paths(monitor)
    for name, path in modules.items():
        args = ['/sbin/insmod', str(path)]
        if name == 'scsc_mx':
            args.append('disable_recovery_handling=1')
        command(args, monitor)
        require(name in live_modules(), 'module failed to become Live ' + name)
    iface = Path('/sys/class/net/wlan0')
    require(iface.is_dir() and read('/sys/module/scsc_mx/parameters/disable_recovery_handling') == '1',
            'WLAN interface or recovery mode differs')
    wait_for_phy_margin(monitor)
    monitor.wlbt_starting = True
    command(['/usr/sbin/ip', 'link', 'set', 'dev', 'wlan0', 'up'], monitor, 25)
    controls = list(Path('/proc/driver').glob('mxman_ctrl*/mx_panic'))
    require(len(controls) == 1 and file_mode(controls[0], 0o600), 'firmware panic control mode differs')
    reg = command(['/usr/sbin/iw', 'reg', 'get'], monitor)
    require('country 00: DFS-UNSET' in reg and '(2402 - 2472 @ 40), (N/A, 20), (N/A)' in reg,
            'WLAN regulatory policy differs')
    phy = (iface / 'phy80211').resolve(strict=True).name
    require(re.fullmatch(r'phy[0-9]+', phy), 'WLAN PHY identity differs')
    channels = command(['/usr/sbin/iw', 'phy', phy, 'info'], monitor)
    enabled = [row.strip() for row in channels.splitlines() if '2412 MHz' in row]
    require(len(enabled) == 1 and re.fullmatch(r'\* 2412 MHz \[1\] \(20\.0 dBm\)', enabled[0]),
            'Saved profile frequency unavailable')
    temperature('after_phy')
    monitor.drain()
    if monitor.live_latency is not None:
        # Command completion and PHY/regulatory checks above must also pass.
        # Any repeat, storage error or stream gap remains fatal.
        monitor.wlbt_starting = False
        monitor.drain()
        verify_storage_progress()
        time.sleep(.25)
        monitor.drain()
        require(root_healthy(), 'root changed after direct read')
        temperature('after_storage')
        print(f'WLAN_MMC_READBACK_OK seq={monitor.live_latency}', file=sys.stderr)
    monitor.wlbt_starting = False
    print(f'WLAN_KMSG_SUMMARY apm_progress={monitor.wlbt_progress} review={monitor.review_count}')
    print('WLAN_DRIVER_READY channel=1')


def main():
    try:
        monitor = KernelMonitor()
        try:
            start(monitor)
        finally:
            monitor.close()
    except (RuntimeError, OSError, ValueError) as exc:
        reason = str(exc) if type(exc) is RuntimeError else type(exc).__name__
        print('WLAN_BOOT_STOP ' + reason, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

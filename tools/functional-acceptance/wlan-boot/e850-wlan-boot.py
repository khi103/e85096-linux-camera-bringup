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
ZONES = {'LITTLE0', 'LITTLE1', 'G3D'}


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
        self.last = -1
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
            require(int(m[1]) % 8 > 2 and not FAULT.search(data[m.end():]), f'kernel fault at seq {self.last}')
        raise RuntimeError('kernel log drain timeout')

    def close(self):
        os.close(self.fd)


def temperature():
    seen = set()
    for zone in Path('/sys/class/thermal').glob('thermal_zone*'):
        name = read(zone / 'type').removesuffix('_THERMAL')
        if name in ZONES:
            value = int(read(zone / 'temp'))
            require(name not in seen and read(zone / 'mode') == 'enabled' and
                    5000 <= value < 55000 and value != 10000, 'thermal state ' + name)
            seen.add(name)
    require(seen == ZONES, 'thermal zones missing')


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
    temperature()
    firmware()
    monitor.drain()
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
    temperature()
    monitor.drain()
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

#!/usr/bin/env python3
"""Install the verified start path for the next boot, with index rollback."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


RELEASE = '5.10.157-debian-r3-g3b6b9ca51034-dirty'
UNIT = 'e850-wifi.service'
ORIGINAL_UNIT_SHA = '764c3a412469036d13263a964e660d22107f3089abcf2056fdd2192e5433364c'
DESTINATIONS = {
    'e850-wlan-boot.py': '/usr/local/libexec/e850-wlan-boot.py',
    '20-verified-init.conf': '/etc/systemd/system/e850-wifi.service.d/20-verified-init.conf',
}


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def shell(*args, success=(0,), timeout=15):
    result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    need(result.returncode in success, 'command failed ' + args[0])
    return result.stdout.strip()


def write_new(path, content, created=None):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    if created is not None:
        created.append(path)
    with os.fdopen(fd, 'wb') as out:
        os.fchmod(out.fileno(), 0o644)
        out.write(content)
        out.flush()
        os.fsync(out.fileno())
    need(path.read_bytes() == content, 'file readback differs ' + path.name)


def regular(path):
    s = path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o022, 'unsafe input ' + path.name)
    return stat.S_IMODE(s.st_mode)


def idle():
    for path in Path('/proc').iterdir():
        if not path.name.isdigit():
            continue
        try:
            state = (path / 'status').read_text()
            name = re.search(r'(?m)^Name:\s*(.+)$', state)
            status = re.search(r'(?m)^State:\s*(\S+)', state)
            need(name and status and status[1] != 'D' and
                 name[1] not in ('insmod', 'rmmod', 'modprobe', 'depmod', 'apt', 'apt-get', 'dpkg', 'unattended-upgr'),
                 'competing or blocked process')
        except (FileNotFoundError, ProcessLookupError, NotADirectoryError):
            continue


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def resolution(root, candidate, monitor):
    selected = []
    for name in ('scsc_mx', 'scsc_wlan'):
        file = Path(shell('modinfo', '-n', name)).resolve(strict=True)
        new = root / 'updates/e850-wifi' / (name + '.ko')
        need(file == new if candidate else ('kernel' in file.relative_to(root).parts
                                           and 'updates' not in file.relative_to(root).parts), 'index selection differs')
        selected.append(name)
        monitor.drain()
    return selected


def install(stage, boot, payloads):
    ns = {'__name__': 'candidate'}
    exec(compile(payloads['e850-wlan-boot.py'], 'candidate', 'exec'), ns)
    need(os.geteuid() == 0 and os.uname().release == RELEASE and
         Path('/proc/sys/kernel/random/boot_id').read_text().strip() == boot and
         Path('/proc/1/comm').read_text().strip() == 'systemd' and
         Path('/sys/devices/system/cpu/online').read_text().strip() == '0-7' and
         Path('/proc/sys/kernel/tainted').read_text().strip() == '12288', 'native boot differs')
    need(shell('findmnt', '-rn', '-o', 'SOURCE,FSTYPE', '/') == '/dev/mmcblk0p24 ext4' and
         'rw' in shell('findmnt', '-rn', '-o', 'OPTIONS', '/').split(',') and
         shell('findmnt', '-n', '-o', 'FSTYPE', '/run') == 'tmpfs', 'storage guard differs')
    need(not Path('/sys/class/net/wlan0').exists() and not
         (ns['live_modules']() & (set(ns['MODULES']) | {'scsc_bt'})), 'WLAN state changed')
    need(shell('systemctl', 'is-enabled', UNIT, success=(0, 1)) == 'disabled' and
         shell('systemctl', 'is-active', UNIT, success=(0, 3)) == 'inactive', 'original service state differs')
    original = Path('/etc/systemd/system', UNIT)
    regular(original)
    need(ns['digest'](original) == ORIGINAL_UNIT_SHA and
         not shell('systemctl', 'show', '-p', 'DropInPaths', '--value', UNIT), 'original service bytes differ')
    for name in ('NetworkManager.service', 'iwd.service', 'connman.service', 'wpa_supplicant@wlan0.service'):
        need(shell('systemctl', 'is-active', name, success=(0, 3, 4)) in ('inactive', 'unknown'), 'network manager active')
    ns['temperature']()
    ns['firmware']()
    idle()
    profile = Path('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf')
    network = Path('/etc/systemd/network/20-wlan0.network')
    need(ns['file_mode'](profile, 0o600) and ns['file_mode'](network, 0o644) and
         ns['digest'](network) == ns['DHCP_SHA'], 'provisioned network inputs differ')
    paths = {name: Path(p) for name, p in DESTINATIONS.items()}
    need(not any(os.path.lexists(path) for path in paths.values()), 'candidate boot file already exists')
    root = Path('/lib/modules', RELEASE).resolve(strict=True)
    for name, (directory, h) in ns['MODULES'].items():
        p = root / directory / (name + '.ko')
        need(ns['file_mode'](p, 0o644) and ns['digest'](p) == h, 'module source differs ' + name)

    monitor = ns['KernelMonitor']()
    try:
        monitor.drain()
        resolution(root, False, monitor)
        index = {}
        for p in root.glob('modules.*'):
            need(p.stat().st_size <= 16 * 1024 * 1024, 'module index file bound')
            index[p.name] = (p, regular(p))
        need('modules.dep.bin' in index, 'binary dependency index missing')
        backups = Path('/var/backups')
        need(backups.resolve(strict=True) == backups and backups.stat().st_uid == 0 and
             not backups.stat().st_mode & 0o022, 'backup path differs')
        backup = backups / stage.name
        backup.mkdir(mode=0o700)
        for name, (p, mode) in index.items():
            write_new(backup / name, p.read_bytes())
            need(ns['digest'](backup / name) == ns['digest'](p), 'backup readback differs')
        write_new(backup / UNIT, original.read_bytes())
        sync_dir(backup)
        sync_dir(backups)
        created = []
        enable_attempt = False
        depmod_attempt = False
        try:
            for name, path in paths.items():
                path.parent.mkdir(mode=0o755, exist_ok=True)
                parent = path.parent.stat()
                need(path.parent.resolve(strict=True) == path.parent and parent.st_uid == 0 and
                     not parent.st_mode & 0o022, 'candidate directory differs')
                write_new(path, payloads[name], created)
                sync_dir(path.parent)
            shell('systemd-analyze', 'verify', '--man=no', '--generators=no', str(original), timeout=25)
            monitor.drain()
            depmod_attempt = True
            shell('depmod', '-a', RELEASE, timeout=35)
            modules = resolution(root, True, monitor)
            ns['paths'](monitor)
            for name in ('modules.order', 'modules.builtin', 'modules.builtin.modinfo'):
                if name in index:
                    need(ns['digest'](root / name) == ns['digest'](backup / name), 'original ABI map changed')
            sync_dir(root)
            shell('systemctl', 'daemon-reload')
            enable_attempt = True
            shell('systemctl', 'enable', UNIT)
            need(shell('systemctl', 'is-enabled', UNIT) == 'enabled' and
                 shell('systemctl', 'is-active', UNIT, success=(0, 3)) == 'inactive', 'enabled unit state differs')
            monitor.drain()
        except BaseException:
            if enable_attempt:
                shell('systemctl', 'disable', UNIT)
            for p in reversed(created):
                p.unlink()
                sync_dir(p.parent)
            if depmod_attempt:
                for p in root.glob('modules.*'):
                    if p.name not in index:
                        regular(p)
                        p.unlink()
                for name, (p, mode) in index.items():
                    if p.exists() and ns['digest'](p) == ns['digest'](backup / name):
                        continue
                    fd, tmp = tempfile.mkstemp(prefix='.e850-index-', dir=root)
                    with os.fdopen(fd, 'wb') as f:
                        os.fchmod(f.fileno(), mode)
                        f.write((backup / name).read_bytes())
                        f.flush()
                        os.fsync(f.fileno())
                    os.replace(tmp, p)
                sync_dir(root)
            shell('systemctl', 'daemon-reload')
            raise
        print('WLAN_BOOT_ENABLED ' + json.dumps({'backup': backup.name, 'modules': modules,
                                                  'service': 'enabled-inactive', 'started': False}), flush=True)
    finally:
        monitor.close()


def main():
    stage = Path(__file__).resolve().parent
    need(os.geteuid() == 0 and stage.parent == Path('/run') and
         re.fullmatch(r'e850-wlan-boot-apply-[a-f0-9]{12}', stage.name), 'unsafe staging directory')
    need(len(sys.argv) == 2 and re.fullmatch(r'[a-f0-9-]{36}', sys.argv[1]), 'missing boot identity')
    fd = os.open('/run/e850-wlan-boot-install.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'r+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        install(stage, sys.argv[1], PAYLOADS)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
        reason = str(exc) if type(exc) is RuntimeError else type(exc).__name__
        print('WLAN_BOOT_APPLY_STOP ' + reason, flush=True)
        raise SystemExit(1)

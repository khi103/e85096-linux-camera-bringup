#!/usr/bin/env python3
"""Safely power off the verified profile before the operator's single POWER press."""

from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import termios
import types
import zipfile


HELPER = 'e850-wifi-recovery-reboot.py'
HELPER_SHA = '738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'
FRESH = 'e850-wifi-fresh-boot-evidence-20261215-122751-2f8a96c9ff7e.zip'
FRESH_SHA = 'da26e0446fbb0161d20fe0a9b4e837c5ee5ba86923b8b011c8b1520b9bab8238'
INSTALLED = 'e850-wifi-boot-apply-resume-20261215-132425-3908f75552ee.zip'
INSTALLED_SHA = '6529a4015cab632572e4496a660c091a42d12ffb7ed4aa8ac2f375bd6a14a08e'


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError('Poweroff helper source boundary differs')
    return source.replace(old, new)


def digest_checked(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise RuntimeError('Input SHA-256 differs: ' + path.name)
    return raw


def summary(path, digest):
    with zipfile.ZipFile(io.BytesIO(digest_checked(path, digest))) as archive:
        if archive.testzip() is not None or archive.namelist() != ['summary.json']:
            raise RuntimeError('Input archive differs: ' + path.name)
        return json.loads(archive.read('summary.json'))


def context():
    path = Path(__file__).resolve().with_name(HELPER)
    code = digest_checked(path, HELPER_SHA).decode()
    code = replace_once(code, 'systemctl reboot`r', 'systemctl poweroff`r')
    if code.count('ORDERLY_REBOOT_REQUEST_SENT') != 2:
        raise RuntimeError('Orderly request marker differs')
    code = code.replace('ORDERLY_REBOOT_REQUEST_SENT', 'ORDERLY_POWEROFF_REQUEST_SENT')
    code = replace_once(code, "b'Kernel command line:' in capture", "b'reboot: Power down' in capture")
    code = replace_once(code, '$(systemctl is-enabled e850-wifi.service)" = disabled',
                        '$(systemctl is-enabled e850-wifi.service)" = enabled')
    code = replace_once(code, '''        'test -z "$(systemctl show --value -p WantedBy -p RequiredBy -p TriggeredBy e850-wifi.service | tr -d "\\\\n")"',''',
                        '''        'test "$(systemctl show --value -p WantedBy e850-wifi.service)" = multi-user.target && '
        "systemctl show --value -p ExecStart e850-wifi.service | grep -Fq '/usr/local/libexec/e850-wlan-boot.py'",''')
    code = replace_once(code, 'first is not None and first<=23265<=last', 'first==0 and last is not None and last>=1835')
    module = types.ModuleType('e850_wifi_cold_poweroff')
    module.__file__ = str(path)
    exec(compile(code, str(path), 'exec'), module.__dict__)
    _, preflight, port = module.load()
    fresh = summary(port.PUBLIC / FRESH, FRESH_SHA)
    installed = summary(port.PUBLIC / INSTALLED, INSTALLED_SHA)
    if fresh.get('status') != 'FRESH_SAVED_BOOT_PASS' or installed.get('status') != 'WLAN_BOOT_ENABLED':
        raise RuntimeError('Fresh boot or Wi-Fi activation evidence differs')
    if installed.get('service') != 'enabled-inactive' or installed.get('started') is not False:
        raise RuntimeError('WLAN startup ownership differs')
    boot = fresh.get('boot_id', '')
    if boot == port.BOOT or not re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}', boot):
        raise RuntimeError('Fresh boot identity differs')
    port.BOOT = boot
    return module, preflight, port


def main():
    if sys.argv[1:] != ['--approved-poweroff']:
        raise SystemExit('Usage: e850-wifi-cold-power-off.py --approved-poweroff')
    module, preflight, port = context()
    token = secrets.token_hex(6)
    saved_settings = None
    uart = b''
    result = {'status': 'STOP', 'cold_power': 'NOT_RUN'}
    try:
        fd, saved_settings = module.uart()
        rc, out, count, uart = module.invoke(preflight, port, token, fd=fd)
        result['pre_poweroff'] = module.check(preflight, rc, out, count, True)
        result['pre_poweroff']['poweroff_requested'] = result['pre_poweroff'].pop('reboot_request')
        if result['pre_poweroff']['status'] != 'PASS':
            raise RuntimeError('Poweroff precheck or request failed')
        transcript = uart.decode('ascii', errors='replace').replace('\r', '').replace('\x00', '')
        if not all(marker in transcript for marker in ("Remounting '/' read-only", 'All filesystems unmounted.',
                                                       'systemd-shutdown[1]: Powering off.', 'reboot: Power down')):
            raise RuntimeError('Orderly UART poweroff evidence incomplete')
        result['status'] = 'ORDERLY_POWEROFF_OBSERVED'
    except (RuntimeError, OSError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        result['failure'] = str(exc) if type(exc) is RuntimeError else type(exc).__name__
    finally:
        if saved_settings is not None:
            try:
                termios.tcsetattr(fd, termios.TCSANOW, saved_settings)
            finally:
                os.close(fd)
    result['uart_bytes'], result['uart_sha256'] = len(uart), hashlib.sha256(uart).hexdigest()
    name = 'e850-wifi-cold-power-off-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    out = json.dumps(result, indent=2) + '\n'
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', out)
        if uart:
            archive.writestr('uart.log', uart)
    print(out, end='', flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] == 'ORDERLY_POWEROFF_OBSERVED' else 1


if __name__ == '__main__':
    raise SystemExit(main())

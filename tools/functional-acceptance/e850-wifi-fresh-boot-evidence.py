#!/usr/bin/env python3
"""Verify a boot already requested after the UART stopped before a full line."""

import hashlib
import json
from pathlib import Path
import re
import secrets
import sys
import types
import zipfile
from datetime import datetime


HELPER = 'e850-wifi-recovery-reboot.py'
HELPER_SHA = '738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'
REQUEST = 'e850-wifi-recovery-reboot-resume-20261215-122457-980cbf91c666.zip'
REQUEST_SHA = '4a5b7e371486b412bda06b2189dc71620f342e4fc496646e022ec2bab5a45b06'
UUID = r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'


def load():
    path = Path(__file__).resolve().with_name(HELPER)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != HELPER_SHA:
        raise RuntimeError('Recovery helper SHA-256 differs')
    module = types.ModuleType('e850_wifi_recovery_reboot')
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    _, preflight, port = module.load()
    path = port.PUBLIC / REQUEST
    if hashlib.sha256(path.read_bytes()).hexdigest() != REQUEST_SHA:
        raise RuntimeError('Actual reboot request evidence SHA-256 differs')
    with zipfile.ZipFile(path) as archive:
        record = json.loads(archive.read('summary.json'))
        raw = archive.read('uart.log')
        if (archive.testzip() is not None or not record['preboot']['reboot_request']
                or record['failure'] != 'Expected reboot UART evidence missing'
                or b'reboot: Restarting system' not in raw or b'U-Boot 2026.01-dirty' not in raw
                or raw.count(b'LDFW Decryption success') < 5 or raw.endswith((b'\r', b'\n'))):
            raise RuntimeError('Observed reboot evidence boundary differs')

    commands = module.commands

    def first_observation(boot, release, token, post=False):
        if not post:
            raise RuntimeError('This observer cannot send reboot requests')
        lines, marks = commands(boot, release, token, post=True)
        mark = ' ); printf '
        if lines[0].count(mark) != 1:
            raise RuntimeError('Saved profile check command boundary differs')
        lines[0] = lines[0].replace(mark, ' && echo RECOVERY_BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)' + mark)
        if max(len(line.encode('ascii')) for line in lines) > 1000:
            raise RuntimeError('Serial canonical-line length guard')
        return lines, marks

    module.commands = first_observation
    module.KMSG += "print(f'RECOVERY_KMSG={first}:{last}')\n"
    guard = "        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}"
    if preflight.QUERY.count(guard) != 1:
        raise RuntimeError('PowerShell diagnostic guard boundary differs')
    metadata = ("        foreach($line in ($reply -split \"`n\")){\n"
                f"            if($line -cmatch '^RECOVERY_(?:BOOT_ID={UUID}|KMSG=0:[0-9]+)$'){{[Console]::WriteLine($line)}}\n"
                "        }\n")
    preflight.QUERY = preflight.QUERY.replace(guard, metadata + guard)
    return module, preflight, port


def parse(module, preflight, port, rc, stdout, count):
    result = module.check(preflight, rc, stdout, count, False)
    lines = stdout.decode('ascii', errors='replace').splitlines()
    boot = [m[1] for line in lines if (m := re.fullmatch(r'RECOVERY_BOOT_ID=(' + UUID + ')', line))]
    bound = [int(m[1]) for line in lines if (m := re.fullmatch(r'RECOVERY_KMSG=0:([0-9]+)', line))]
    if result['status'] == 'PASS' and len(boot) == 1 and boot[0] != port.BOOT and len(bound) == 1 and bound[0] > 0:
        result.update(status='FRESH_SAVED_BOOT_PASS', boot_id=boot[0], kmsg_first=0, kmsg_last=bound[0])
    else:
        result['status'] = 'STOP'
    result['wifi_activation'] = 'NOT_RUN'
    return result


def main():
    if sys.argv[1:] != ['--run']:
        raise SystemExit('Usage: e850-wifi-fresh-boot-evidence.py --run')
    module, preflight, port = load()
    token = secrets.token_hex(6)
    rc, out, count = module.invoke(preflight, port, token, post=True)
    result = parse(module, preflight, port, rc, out, count)
    name = 'e850-wifi-fresh-boot-evidence-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    summary = json.dumps(result, indent=2) + '\n'
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', summary)
    print(summary, end='', flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] == 'FRESH_SAVED_BOOT_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Install a reviewed WLAN boot path. No Wi-Fi start or reboot is requested."""

import base64
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
import types
import zipfile


ROOT = Path(__file__).resolve().parent
PREFLIGHT = 'e850-wifi-profile-preflight.py'
PREFLIGHT_SHA = '51b28f7cc21e9ef36cd3e5d3ce07d4997ff0b99d02befe9716a6d377757fc192'
REVIEW = 'e850-wifi-activation-review-20261215-123830-7367294f1b52.zip'
REVIEW_SHA = '02cc6e6aa29af315f5249e5d4b04758e4475c728dc35824b30e3b0a549a68a29'
FRESH = 'e850-wifi-fresh-boot-evidence-20261215-122751-2f8a96c9ff7e.zip'
FRESH_SHA = 'da26e0446fbb0161d20fe0a9b4e837c5ee5ba86923b8b011c8b1520b9bab8238'
PAYLOAD_SHA = {
    'e850-wlan-boot.py': 'cb142503bc665c18335f066397b3384eb43bdb9734eef52265cf745c6ae380a7',
    '20-verified-init.conf': '73d6e2fe50d00d5d2f58aa5286bb1f10f1aad28d28e341e5999e05e8631a0f5c',
    'install-wlan-boot.py': '5f8cac4b381c63a51aeedafadd5a18f4c64abe4c54f64036f757b847df95ff8d',
}


def read_sha(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('Input SHA-256 differs ' + path.name)
    return data


def summary(path, digest):
    from io import BytesIO
    with zipfile.ZipFile(BytesIO(read_sha(path, digest))) as archive:
        if archive.testzip() is not None or archive.namelist() != ['summary.json']:
            raise RuntimeError('Input ZIP differs ' + path.name)
        return json.loads(archive.read('summary.json'))


def context():
    preflight = types.ModuleType('e850_wifi_profile_preflight')
    path = ROOT / PREFLIGHT
    preflight.__file__ = str(path)
    exec(compile(read_sha(path, PREFLIGHT_SHA), str(path), 'exec'), preflight.__dict__)
    port = preflight.load('e850-wifi-acm-redraw.py').load_helper()
    result = summary(port.PUBLIC / REVIEW, REVIEW_SHA)
    if (result.get('status'), result.get('powershell_rc'), result.get('activation')) != ('WLAN_ACTIVATION_REVIEW_PASS', 0, 'NOT_RUN'):
        raise RuntimeError('Live WLAN review differs')
    fresh = summary(port.PUBLIC / FRESH, FRESH_SHA)
    boot = fresh.get('boot_id', '')
    if (fresh.get('status') != 'FRESH_SAVED_BOOT_PASS' or boot == port.BOOT or
            not re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', boot)):
        raise RuntimeError('Fresh Debian boot scope differs')
    return preflight, port, boot


def payload():
    folder = ROOT / 'wlan-boot'
    files = {name: read_sha(folder / name, PAYLOAD_SHA[name])
             for name in ('e850-wlan-boot.py', '20-verified-init.conf')}
    compile(files['e850-wlan-boot.py'], 'WLAN boot candidate', 'exec')
    installer = read_sha(folder / 'install-wlan-boot.py', PAYLOAD_SHA['install-wlan-boot.py'])
    source = ('PAYLOADS = ' + repr(files) + '\n').encode() + installer
    compile(source, 'WLAN boot installer', 'exec')
    return source


def powershell(mod, port):
    old = mod.QUERY
    options = r'''        if($i -eq $commands.Count-1){
            foreach($line in ($reply -split "`n")){
                if($line -cmatch '^WLAN_BOOT_(?:ENABLED \{[a-zA-Z0-9_"\[\],: {}-]+\}|APPLY_STOP [a-zA-Z0-9_ ./+-]{1,130})$'){
                    [Console]::WriteLine($line)
                }
            }
        }
'''
    anchor = "        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}"
    if old.count(anchor) != 1:
        raise RuntimeError('Installer result boundary differs')
    wait = r"        $reply=ReadUntil ('(?m)^'+$mark+' [0-9]+\n[\s\S]*'+$prompt) 12000"
    if old.count(wait) != 1:
        raise RuntimeError('Installer timeout boundary differs')
    deadline = "        $deadline=12000\n        if($i -eq $commands.Count-1){$deadline=90000}\n"
    mod.QUERY = old.replace(anchor, options + anchor).replace(wait, deadline + wait.replace('12000', '$deadline'))
    return mod.ps_code(port.TRANSPORT)


def parse(mod, rc, output, count):
    result = mod.parse(rc, output, count)
    rows = output.decode('ascii', errors='replace').splitlines()
    for line in rows:
        if re.fullmatch(r'WLAN_BOOT_APPLY_STOP [a-zA-Z0-9_ ./+-]{1,130}', line):
            result['target_stop'] = line.removeprefix('WLAN_BOOT_APPLY_STOP ')
    matches = [s.removeprefix('WLAN_BOOT_ENABLED ') for s in rows if s.startswith('WLAN_BOOT_ENABLED ')]
    if (rc == 0 and result['steps'] == [(i, 0) for i in range(count)] and
            rows.count('PHASE=COMPLETE') == 1 and len(matches) == 1):
        report = json.loads(matches[0])
        expected = {'backup': report.get('backup'), 'modules': ['scsc_mx', 'scsc_wlan'],
                    'service': 'enabled-inactive', 'started': False}
        if report == expected and re.fullmatch(r'e850-wlan-boot-apply-[a-f0-9]{12}', report['backup'] or ''):
            result.update(status='WLAN_BOOT_ENABLED', **report)
    return result


def main():
    if sys.argv[1:] != ['--approved-apply']:
        raise SystemExit('Usage: e850-wifi-boot-apply.py --approved-apply')
    mod, port, boot = context()
    token = secrets.token_hex(6)
    stage = '/run/e850-wlan-boot-apply-' + token
    wire, marks, digest = mod.plan(payload(), stage, token, boot, port.RELEASE)
    wire[-1] = (f"( python3 -I {stage}/provision.py {boot} ); "
                f"printf '\\n%s %s\\n' {marks[-1]} \"$?\"")
    ps = base64.b64encode(powershell(mod, port).encode('utf-16-le')).decode('ascii')
    args = [port.POWERSHELL, '-NoProfile', '-NonInteractive', '-EncodedCommand', ps]
    if len(subprocess.list2cmdline(args)) > 28000:
        raise RuntimeError('EncodedCommand length guard')
    data = json.dumps({'commands': wire, 'marks': marks}).encode('ascii') + b'\n'
    try:
        proc = subprocess.run(args, input=data, capture_output=True, timeout=210)
        result = parse(mod, proc.returncode, proc.stdout, len(wire))
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        result = {'status': 'STOP', 'phase': 'TRANSPORT_OR_RESULT', 'error': type(exc).__name__}
    result.update(stage=stage, payload_sha256=digest, reboot='NOT_RUN')
    name = 'e850-wifi-boot-apply-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    encoded = json.dumps(result, indent=2) + '\n'
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as z:
        z.writestr('summary.json', encoded)
    print(encoded, end='', flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] == 'WLAN_BOOT_ENABLED' else 1


if __name__ == '__main__':
    raise SystemExit(main())

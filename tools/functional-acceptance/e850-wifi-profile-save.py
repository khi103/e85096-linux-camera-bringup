#!/usr/bin/env python3
"""Save the verified WLAN files with the operator's local, hidden input."""

import base64
from datetime import datetime
import getpass
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import types
import warnings
import zipfile


ROOT = Path(__file__).resolve().parent
HELPER = ROOT / 'e850-wifi-profile-preflight.py'
HELPER_SHA = '51b28f7cc21e9ef36cd3e5d3ce07d4997ff0b99d02befe9716a6d377757fc192'
STAGE_ID = 'e850-wifi-profile-preflight-20261215-112430-2ed009e242b0'
EVIDENCE_SHA = 'd645d96b06739e6d8ad98fd40550e67f23c22f2d7d852e790474729753db60f2'
PAYLOAD_SHA = 'd6df027c337aad1d26547fd79b59c4c76b55fb271f0a98bd718743f803fb7f29'
SAVE = r'''
    $phase='SAVE_READY'
    $done='(?m)^'+$marker+' ([0-9]+)\n[\s\S]*'+$prompt
    $p.Write($command+"`r")
    $reply=ReadUntil ('(?m)^WIFI_SECRET_READY\n|'+$done) 35000
    if($reply -cnotmatch '(?m)^WIFI_SECRET_READY\n' -or $reply -cmatch $done){throw [IO.InvalidDataException]::new()}
    [Console]::WriteLine('PRIVATE_READY')
    $packet=[Console]::ReadLine()
    if($packet -cnotmatch '^[a-zA-Z0-9+/=]{1,1200}$'){throw [IO.InvalidDataException]::new()}
    $phase='SAVE_RESULT'
    $p.Write($packet+"`n")
    $packet=$null
    $reply=ReadUntil $done 60000
    $result=[regex]::Match($reply,'(?m)^WIFI_RESULT (\{[^\n]+\})\n')
    if($reply -cnotmatch ('(?m)^'+$marker+' 0\n') -or !$result.Success){throw [IO.InvalidDataException]::new()}
    $saved=$result.Groups[1].Value | ConvertFrom-Json
    if($saved.status -cne 'PROFILE_AND_MODULES_SAVED' -or $saved.profile_mode -cne '0600' -or
       $saved.modules -ne 2 -or $saved.dhcp_saved -ne $true -or
       $saved.boot_service -cne 'DISABLED_UNCHANGED' -or $saved.module_index -cne 'UNCHANGED' -or
       $saved.reconnect -cne 'NOT_RUN'){throw [IO.InvalidDataException]::new()}
    [Console]::WriteLine('PROFILE_AND_MODULES_SAVED')
'''


def checked(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('입력 SHA-256 불일치: ' + path.name)
    return data


def context():
    module = types.ModuleType('e850_wifi_profile_preflight')
    module.__file__ = str(HELPER)
    exec(compile(checked(HELPER, HELPER_SHA), str(HELPER), 'exec'), module.__dict__)
    transport = module.load('e850-wifi-acm-redraw.py').load_helper()
    archive = transport.PUBLIC / (STAGE_ID + '.zip')
    with zipfile.ZipFile(io.BytesIO(checked(archive, EVIDENCE_SHA))) as z:
        if z.testzip() is not None or z.namelist() != ['summary.json']:
            raise RuntimeError('사전 검사 ZIP 무결성 불일치')
        evidence = json.loads(z.read('summary.json'))
    if evidence != {'status': 'WLAN_PROFILE_PREFLIGHT_PASS', 'powershell_rc': 0,
                    'steps': [[i, 0] for i in range(11)], 'boot_unit_up': 'MATCH',
                    'stage': '/run/' + STAGE_ID, 'payload_sha256': PAYLOAD_SHA,
                    'persistent_write': 'NOT_RUN', 'boot_activation': 'NOT_RUN'}:
        raise RuntimeError('실제 사전 검사 상태 불일치')
    return transport


def powershell(transport, token):
    stage = '/run/' + STAGE_ID
    marker = 'WIFI_SAVE_' + token
    line = (
        f'( test "$(cat /proc/sys/kernel/random/boot_id)" = {transport.BOOT} && '
        f'test "$(uname -r)" = {transport.RELEASE} && '
        'test "$(cat /proc/1/comm)" = systemd && test "$(id -u)" = 0 && '
        'test "$(cat /proc/sys/kernel/tainted)" = 12288 && '
        'test "$(findmnt -n -o FSTYPE /run)" = tmpfs && '
        f'test "$(stat -c %f:%u:%a -- {stage})" = 41c0:0:700 && '
        f'test "$(stat -c %f:%u:%a:%s -- {stage}/provision.py)" = 8180:0:600:6548 && '
        f'test "$(sha256sum {stage}/provision.py | cut -d\' \' -f1)" = {PAYLOAD_SHA} && '
        f'python3 -I {stage}/provision.py --save ); printf "\\n%s %s\\n" {marker} "$?"'
    )
    if len(line.encode('ascii')) > 1000:
        raise RuntimeError('Serial canonical-line length guard')
    start = "    $phase='QUERY'\n"
    end = '}catch{\n    $e=$_.Exception'
    old = transport.TRANSPORT
    if old.count(start) != 1 or old.count(end) != 1:
        raise RuntimeError('PowerShell marker boundary differs')
    ps_line = line.replace("'", "''")
    return f"$command='{ps_line}'\n$marker='{marker}'\n" + old.split(start)[0] + SAVE + end + old.split(end)[1]


def secret_packet():
    if input('본인 Wi-Fi 계정을 보드의 root 전용 비암호화 파일에 저장합니다. 승인하려면 SAVE-YONSEI: ').strip() != 'SAVE-YONSEI':
        return None
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        fields = {key: getpass.getpass('Wi-Fi ' + key + ' (숨김): ') for key in ('identity', 'password')}
    if any(not 1 <= len(value.encode()) <= 128 or any(ord(c) < 32 or ord(c) == 127 for c in value)
           for value in fields.values()):
        raise RuntimeError('계정 입력 형식 오류')
    return base64.b64encode(json.dumps({key: value.encode().hex() for key, value in fields.items()}).encode()) + b'\n'


def parse(rc, output):
    lines = output.decode('ascii', errors='replace').splitlines()
    result = {'status': 'STOP', 'powershell_rc': rc, 'private_ready': lines.count('PRIVATE_READY') == 1}
    for line in lines:
        if re.fullmatch(r'STOP=(DISCOVERY|OPEN|PASSIVE_PROMPT|REDRAW_PROMPT|SAVE_READY|SAVE_RESULT):[A-Za-z]+', line):
            result['phase'] = line.removeprefix('STOP=')
    if rc == 0 and result['private_ready'] and lines.count('PROFILE_AND_MODULES_SAVED') == 1:
        result['status'] = 'PROFILE_AND_MODULES_SAVED'
    return result


def main():
    if sys.argv[1:] != ['--run'] or not sys.stdin.isatty() or os.geteuid() == 0:
        raise SystemExit('일반 WSL 터미널에서 이 스크립트를 --run으로 실행하세요.')
    t = context()
    token = secrets.token_hex(6)
    code = powershell(t, token)
    encoded = base64.b64encode(code.encode('utf-16-le')).decode('ascii')
    cmd = [t.POWERSHELL, '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded]
    if len(subprocess.list2cmdline(cmd)) > 28000:
        raise RuntimeError('EncodedCommand length guard')
    packet = secret_packet()
    if packet is None:
        return 1
    try:
        process = subprocess.run(cmd, input=packet, capture_output=True, timeout=115)
        result = parse(process.returncode, process.stdout)
    except (OSError, subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
        result = {'status': 'STOP', 'phase': 'TRANSPORT_INTERRUPTED', 'error': type(exc).__name__}
    finally:
        del packet
    result['boot_activation'] = 'NOT_RUN'
    result['module_index'] = 'UNCHANGED'
    summary = json.dumps(result, indent=2) + '\n'
    name = 'e850-wifi-profile-save-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    with zipfile.ZipFile(t.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as z:
        z.writestr('summary.json', summary)
    print(summary, end='', flush=True)
    print('RESULT', t.PUBLIC / name)
    return 0 if result['status'] == 'PROFILE_AND_MODULES_SAVED' else 1


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Stage the retained WLAN provisioner in tmpfs and execute its read-only checks."""

import base64
from datetime import datetime
import gzip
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
DIGESTS = {
    'e850-wifi-acm-redraw.py': 'a6e3a60b586cb139da2d71b31c8ca470d520dc8bdee799161ebf65f9b403f348',
    'e850-wifi-provision.py': '95e518361183bcf8871cf76f7efee36d9f1b28d9c55e09478bf714854a39a315',
}
QUERY = r'''
    for($i=0;$i -lt $commands.Count;$i++){
        $phase='COMMAND_'+$i
        $mark=$marks[$i]
        $p.Write($commands[$i]+"`r")
        $reply=ReadUntil ('(?m)^'+$mark+' [0-9]+\n[\s\S]*'+$prompt) 12000
        $rc=[regex]::Match($reply,'(?m)^'+$mark+' ([0-9]+)\n')
        [Console]::WriteLine('STEP='+$i+':'+$rc.Groups[1].Value)
        if($i -eq $commands.Count-1){
            $lines=@($reply -split "`n" | Where-Object {$_ -cmatch '^WIFI_(PREFLIGHT_PASS|STOP [a-zA-Z0-9 ./+_-]{1,180}|BOOT_UNIT_UP_MATCH|BOOT_UNIT_UP_DIFFERS)$'})
            foreach($line in $lines){[Console]::WriteLine($line)}
        }
        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}
    }
    [Console]::WriteLine('PHASE=COMPLETE')
'''


def load(name):
    path = ROOT / name
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
        raise RuntimeError('Input SHA-256 differs: ' + name)
    mod = types.ModuleType(path.stem)
    mod.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), mod.__dict__)
    return mod


def plan(payload, stage, token, boot, release):
    packed = base64.b64encode(gzip.compress(payload, mtime=0)).decode('ascii')
    content_sha = hashlib.sha256(payload).hexdigest()
    commands = [
        f'test "$(cat /proc/sys/kernel/random/boot_id)" = {boot} && '
        f'test "$(uname -r)" = {release} && test "$(cat /proc/1/comm)" = systemd && '
        f'test "$(id -u)" = 0 && test "$(findmnt -n -o FSTYPE /run)" = tmpfs && mkdir -m 0700 {stage}'
    ]
    commands.extend(f"printf %s '{packed[i:i + 600]}' >> {stage}/src.b64"
                    for i in range(0, len(packed), 600))
    commands.extend((
        f'base64 -d {stage}/src.b64 | gzip -d > {stage}/provision.py; '
        f'test "$(sha256sum {stage}/provision.py | cut -d\' \' -f1)" = {content_sha}',
        f'python3 -I {stage}/provision.py --check && '
        "case \"$(systemctl show -p ExecStart --value e850-wifi.service)\" in "
        "*'argv[]=/usr/local/bin/e850-wifi.sh up ;'*) echo WIFI_BOOT_UNIT_UP_MATCH;; "
        "*) echo WIFI_BOOT_UNIT_UP_DIFFERS;; esac",
    ))
    marks = [f'WIFI_CHECK_{token}_{i}' for i in range(len(commands))]
    wire = [f"( umask 077; {cmd} ); printf '\\n%s %s\\n' {mark} \"$?\""
            for cmd, mark in zip(commands, marks, strict=True)]
    if any(len(line.encode('ascii')) > 1000 for line in wire):
        raise RuntimeError('Serial canonical-line length guard')
    return wire, marks, content_sha


def ps_code(transport):
    start = "    $phase='QUERY'\n"
    end = '}catch{\n    $e=$_.Exception'
    if transport.count(start) != 1 or transport.count(end) != 1:
        raise RuntimeError('PowerShell query boundary differs')
    plan_header = "$ErrorActionPreference='Stop'\n$plan=[Console]::ReadLine() | ConvertFrom-Json\n"
    plan_header += '$commands=@($plan.commands)\n$marks=@($plan.marks)\n'
    return plan_header + transport.split(start)[0] + QUERY + end + transport.split(end)[1]


def parse(rc, output, count):
    lines = output.decode('ascii', errors='replace').splitlines()
    result = {'status': 'STOP', 'powershell_rc': rc}
    result['steps'] = [tuple(int(x) for x in m.groups()) for line in lines
                       if (m := re.fullmatch(r'STEP=(\d+):(\d+)', line))]
    for line in lines:
        if re.fullmatch(r'STOP=([A-Z_]+|COMMAND_[0-9]+):[A-Za-z]+', line):
            result['stop'] = line.removeprefix('STOP=')
        if re.fullmatch(r'WIFI_STOP [a-zA-Z0-9 ./+_-]{1,180}', line):
            result['target_stop'] = line.removeprefix('WIFI_STOP ')
    if (rc == 0 and lines.count('PHASE=COMPLETE') == lines.count('WIFI_PREFLIGHT_PASS') == 1
            and result['steps'] == [(i, 0) for i in range(count)]):
        result['status'] = 'WLAN_PROFILE_PREFLIGHT_PASS'
        result['boot_unit_up'] = 'MATCH' if lines.count('WIFI_BOOT_UNIT_UP_MATCH') == 1 else 'HOLD'
    return result


def main():
    if sys.argv[1:] != ['--run']:
        raise SystemExit('Usage: e850-wifi-profile-preflight.py --run')
    helper = load('e850-wifi-acm-redraw.py').load_helper()
    provision = load('e850-wifi-provision.py')
    token = secrets.token_hex(6)
    name = 'e850-wifi-profile-preflight-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token
    stage = '/run/' + name
    payload = provision.TARGET.encode('utf-8')
    compile(payload, 'retained preflight target', 'exec')
    commands, marks, digest = plan(payload, stage, token, helper.BOOT, helper.RELEASE)
    code = ps_code(helper.TRANSPORT)
    encoded = base64.b64encode(code.encode('utf-16-le')).decode('ascii')
    command = [helper.POWERSHELL, '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded]
    if len(subprocess.list2cmdline(command)) > 28000:
        raise RuntimeError('EncodedCommand length guard')
    try:
        data = json.dumps({'commands': commands, 'marks': marks}).encode('ascii') + b'\n'
        proc = subprocess.run(command, input=data, capture_output=True, timeout=130)
        result = parse(proc.returncode, proc.stdout, len(commands))
    except (OSError, subprocess.TimeoutExpired) as exc:
        result = {'status': 'STOP', 'phase': 'WINDOWS_LAUNCH_OR_PROTOCOL', 'error': type(exc).__name__}
    result.update(stage=stage, payload_sha256=digest, persistent_write='NOT_RUN', boot_activation='NOT_RUN')
    summary = json.dumps(result, indent=2) + '\n'
    with zipfile.ZipFile(helper.PUBLIC / (name + '.zip'), 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', summary)
    print(summary, end='', flush=True)
    print('RESULT', helper.PUBLIC / (name + '.zip'))
    return 0 if result['status'] == 'WLAN_PROFILE_PREFLIGHT_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())

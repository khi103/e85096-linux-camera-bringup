#!/usr/bin/env python3
"""Apply the already staged WLAN candidate after the bounded R49 idle check."""

import base64
from datetime import datetime
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
import types
import zipfile


HELPER = 'e850-wifi-boot-apply.py'
HELPER_SHA = '757e2cc9d6ba1e2b9d550202d688321cda866122113fb381d07e86b56a9b7400'
FAILED = 'e850-wifi-boot-apply-20261215-132046-52ddef1af3db.zip'
FAILED_SHA = '1abf0dbc9926156ceb626a18e15275528f77a7382b3289a24a60589232de8b9a'
STAGE = '/run/e850-wlan-boot-apply-52ddef1af3db'
PAYLOAD_SHA = '78c745e0429617419ea6493f7498cbdc80d82fd7e71ebfb5ec1e5475fbe938fc'
IDLE = r'''def idle(monitor, temperature):
    import time
    deadline = time.monotonic() + 10
    reported = False
    while True:
        monitor.drain()
        temperature()
        blocked = []
        for task in Path('/proc').iterdir():
            if not task.name.isdigit():
                continue
            try:
                text = (task / 'status').read_text()
                name = re.search(r'(?m)^Name:\s*(.+)$', text)
                state = re.search(r'(?m)^State:\s*(\S+)', text)
                need(name and state, 'invalid process status')
                need(name[1] not in ('apt','apt-get','dpkg','unattended-upgr','apt.systemd.daily',
                                     'insmod','modprobe','rmmod','depmod'), 'active package or module task ' + name[1])
                if state[1] == 'D':
                    wchan = (task / 'wchan').read_text().strip()
                    identity = re.sub(r'[^A-Za-z0-9_-]', '_', name[1] + '-' + wchan)
                    blocked.append(task.name + '-' + identity[:60])
            except (FileNotFoundError, ProcessLookupError, NotADirectoryError):
                continue
        monitor.drain()
        if not blocked:
            if reported:
                print('WLAN_IDLE_CLEARED', flush=True)
            return
        if not reported:
            print('WLAN_IDLE_BLOCKED ' + blocked[0], flush=True)
            reported = True
        need(time.monotonic() < deadline, 'persistent D state ' + blocked[0])
        time.sleep(.25)
'''
PATCHER = r'''
import hashlib,sys,os,stat
from pathlib import Path
p=Path(__file__).parent/'provision.py'
def need(ok, message):
    if not ok:
        raise RuntimeError(message)
st=p.lstat()
need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o600,'staged source metadata differs')
b=p.read_bytes()
need(hashlib.sha256(b).hexdigest()==SOURCE_SHA,'staged source hash differs')
s=b.decode()
a=s.index('def idle():')
q=s.index('def sync_dir(',a)
need(s.count('    idle()\n')==1 and s.count('        resolution(root, False, monitor)')==1,'idle source boundary differs')
s=(s[:a]+IDLE+'\n'+s[q:]).replace('    idle()\n','').replace('        resolution(root, False, monitor)',
       "        idle(monitor, ns['temperature'])\n        resolution(root, False, monitor)")
sys.argv[0]=str(p)
exec(compile(s,str(p),'exec'),{'__name__':'__main__','__file__':str(p)})
'''


def load():
    path = Path(__file__).resolve().with_name(HELPER)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != HELPER_SHA:
        raise RuntimeError('Boot apply helper SHA-256 differs')
    apply = types.ModuleType('e850_wifi_boot_apply')
    apply.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), apply.__dict__)
    mod, port, boot = apply.context()
    report = apply.summary(port.PUBLIC / FAILED, FAILED_SHA)
    if (report['status'], report['target_stop'], report['stage'], report['payload_sha256']) != (
            'STOP', 'competing or blocked process', STAGE, PAYLOAD_SHA):
        raise RuntimeError('Previous STOP or staging identity differs')
    if report['steps'] != [[i, 0] for i in range(17)] + [[17, 1]]:
        raise RuntimeError('Previous transfer boundary differs')
    return apply, mod, port, boot


def plan(token, boot):
    source = (f'SOURCE_SHA = {PAYLOAD_SHA!r}\nIDLE = {IDLE!r}\n' + PATCHER).encode()
    compile(source, 'WLAN boot resumed target', 'exec')
    digest = hashlib.sha256(source).hexdigest()
    packed = base64.b64encode(gzip.compress(source, mtime=0)).decode('ascii')
    b64 = f'{STAGE}/idle-resume-{token}.b64'
    py = f'{STAGE}/idle-resume-{token}.py'
    commands = [f'test "$(cat /proc/sys/kernel/random/boot_id)" = {boot} && '
                f'test "$(stat -c %f:%u:%a -- {STAGE})" = 41c0:0:700 && '
                f'test "$(sha256sum {STAGE}/provision.py | cut -d\' \' -f1)" = {PAYLOAD_SHA} && '
                f'test ! -e {py} && test ! -L {py} && test ! -e {b64} && test ! -L {b64}']
    commands.extend(f"printf %s '{packed[i:i + 600]}' >> {b64}" for i in range(0, len(packed), 600))
    commands.extend((f'base64 -d {b64} | gzip -d > {py}; '
                     f'test "$(sha256sum {py} | cut -d\' \' -f1)" = {digest}',
                     f'python3 -I {py} {boot}'))
    marks = [f'WIFI_CHECK_{token}_{i}' for i in range(len(commands))]
    wire = [f"( umask 077; {cmd} ); printf '\\n%s %s\\n' {mark} \"$?\""
            for cmd, mark in zip(commands, marks, strict=True)]
    if max(len(line.encode('ascii')) for line in wire) > 1000:
        raise RuntimeError('Serial canonical-line length guard')
    return wire, marks, digest


def powershell(apply, mod, port):
    code = apply.powershell(mod, port)
    anchor = "        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}"
    if code.count(anchor) != 1:
        raise RuntimeError('Idle diagnostic boundary differs')
    extra = ('        foreach($line in ($reply -split "`n")){\n'
             "            if($line -cmatch '^WLAN_IDLE_(?:CLEARED|BLOCKED [0-9]+-[A-Za-z0-9_-]{1,60})$'){[Console]::WriteLine($line)}\n"
             '        }\n')
    return code.replace(anchor, extra + anchor)


def main():
    if sys.argv[1:] != ['--approved-apply']:
        raise SystemExit('Usage: e850-wifi-boot-apply-resume.py --approved-apply')
    apply, mod, port, boot = load()
    token = secrets.token_hex(6)
    wire, marks, digest = plan(token, boot)
    ps = base64.b64encode(powershell(apply, mod, port).encode('utf-16-le')).decode('ascii')
    args = [port.POWERSHELL, '-NoProfile', '-NonInteractive', '-EncodedCommand', ps]
    if len(subprocess.list2cmdline(args)) > 28000:
        raise RuntimeError('EncodedCommand length guard')
    data = json.dumps({'commands': wire, 'marks': marks}).encode('ascii') + b'\n'
    try:
        proc = subprocess.run(args, input=data, capture_output=True, timeout=175)
        result = apply.parse(mod, proc.returncode, proc.stdout, len(wire))
        result['idle'] = [s for s in proc.stdout.decode('ascii', errors='replace').splitlines()
                          if re.fullmatch(r'WLAN_IDLE_(?:CLEARED|BLOCKED [0-9]+-[A-Za-z0-9_-]{1,60})', s)]
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        result = {'status': 'STOP', 'phase': 'TRANSPORT_OR_RESULT', 'error': type(exc).__name__}
    result.update(stage=STAGE, loader_sha256=digest, reboot='NOT_RUN')
    name = 'e850-wifi-boot-apply-resume-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    text = json.dumps(result, indent=2) + '\n'
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', text)
    print(text, end='', flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] == 'WLAN_BOOT_ENABLED' else 1


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Check the actual saved WLAN system's boot prerequisites without changing it."""

import base64
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import sys
import types
import zipfile


HELPER = 'e850-wifi-profile-preflight.py'
HELPER_SHA = '51b28f7cc21e9ef36cd3e5d3ce07d4997ff0b99d02befe9716a6d377757fc192'
SAVED = 'e850-wifi-profile-save-resume-20261215-114216-915ad9a2cf43.zip'
SAVED_SHA = '81f2250406314bb82aa58b4deda62428febfd4385ac18bb45d819bf8facd2b5e'
ENDPOINT = 2423
KMSG = '''import os,re,time
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(fd,0,os.SEEK_SET)
first=last=None
faults=0
end=time.monotonic()+3
while time.monotonic()<end:
    try: b=os.read(fd,65536)
    except BlockingIOError: break
    m=re.match(rb'^(\\d+),(\\d+),\\d+,[^;]+;',b)
    if not m: raise RuntimeError('record')
    severity,n=int(m[1])%8,int(m[2])
    if last is not None and n!=last+1: raise RuntimeError('gap')
    if first is None: first=n
    faults+=severity<=2
    last=n
else: raise RuntimeError('bound')
if first is None: raise RuntimeError('empty')
print('KMSG='+':'.join(map(str,(first,last,faults))))
'''


def load():
    path = Path(__file__).resolve().with_name(HELPER)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != HELPER_SHA:
        raise RuntimeError('Preflight helper SHA-256 differs')
    mod = types.ModuleType('e850_wifi_profile_preflight')
    mod.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), mod.__dict__)
    port = mod.load('e850-wifi-acm-redraw.py').load_helper()
    saved = port.PUBLIC / SAVED
    if hashlib.sha256(saved.read_bytes()).hexdigest() != SAVED_SHA:
        raise RuntimeError('Saved WLAN evidence SHA-256 differs')
    with zipfile.ZipFile(saved) as archive:
        if archive.testzip() is not None or archive.namelist() != ['summary.json']:
            raise RuntimeError('Saved WLAN evidence integrity differs')
        status = json.loads(archive.read('summary.json'))
    if (status.get('status'), status.get('target_rc'), status.get('boot_activation')) != (
            'PROFILE_AND_MODULES_SAVED', 0, 'NOT_RUN'):
        raise RuntimeError('Saved WLAN evidence status differs')
    return mod, port


def commands(boot, release, token):
    calls = [
        f'test "$(cat /proc/sys/kernel/random/boot_id)" = {boot} && '
        f'test "$(uname -r)" = {release} && test "$(cat /proc/1/comm)" = systemd && '
        'test "$(id -u)" = 0 && test "$(findmnt -rn -o SOURCE,FSTYPE /)" = "/dev/mmcblk0p24 ext4" && '
        'echo TAINT=$(cat /proc/sys/kernel/tainted)',
        'p=/etc/wpa_supplicant/wpa_supplicant-wlan0.conf; t=/etc/systemd/network/20-wlan0.network; '
        'test "$(stat -c %f:%u:%a -- "$p")" = 8180:0:600 && '
        'test "$(stat -c %f:%u:%a -- "$t")" = 81a4:0:644 && '
        'for n in scsc_mx scsc_wlan; do p=$(modinfo -n "$n") || exit 2; '
        'case "$p" in */updates/e850-wifi/*) v=UPDATES;; */kernel/*) v=BASE;; *) exit 3;; esac; '
        'echo INDEX="$n:$v"; done',
        'for n in e850-wifi.service systemd-networkd.service wpa_supplicant@wlan0.service; do '
        'a=$(systemctl show -p ActiveState --value "$n") || exit 2; '
        'u=$(systemctl show -p UnitFileState --value "$n") || exit 2; echo UNIT="$n:$a:$u"; done; '
        'if test -e /sys/class/net/wlan0; then echo LINK=$(cat /sys/class/net/wlan0/operstate); '
        'else echo LINK=ABSENT; fi; '
        'if test -r /sys/module/scsc_mx/parameters/disable_recovery_handling; then '
        'echo MXOPT=$(cat /sys/module/scsc_mx/parameters/disable_recovery_handling); else echo MXOPT=ABSENT; fi',
        'o=$(LC_ALL=C timeout 8s depmod -n ' + release + ' 2>&1) || exit 2; '
        'if printf "%s\\n" "$o" | grep -Eq "^depmod: (WARNING|ERROR|FATAL)"; then exit 4; fi; '
        'for n in scsc_mx scsc_wlan; do '
        'r=$(printf "%s\\n" "$o" | grep -Ec "^updates/e850-wifi/$n\\.ko:"); '
        'test "$r" = 1 || exit 3; echo DRYRUN="$n:UPDATES"; done',
    ]
    packed = base64.b64encode(gzip.compress(KMSG.encode(), mtime=0)).decode()
    calls.append('python3 -I -c ' + shlex.quote(f'import base64,gzip;exec(gzip.decompress(base64.b64decode("{packed}")))'))
    marks = [f'WIFI_CHECK_{token}_{i}' for i in range(len(calls))]
    lines = [f"( {call} ); printf '\\n%s %s\\n' {mark} \"$?\""
             for call, mark in zip(calls, marks, strict=True)]
    if max(len(line.encode('ascii')) for line in lines) > 1000 or any('\n' in line for line in lines):
        raise RuntimeError('Serial canonical-line length guard')
    return lines, marks


METADATA = (r'(?:TAINT=[0-9]+|(?:INDEX|DRYRUN)=scsc_(?:mx|wlan):(?:UPDATES|BASE)|'
            r'UNIT=(?:e850-wifi|systemd-networkd|wpa_supplicant@wlan0)\.service:[a-z-]+:[a-z-]+|'
            r'LINK=(?:up|down|dormant|unknown|ABSENT)|MXOPT=(?:[0-3]|ABSENT)|KMSG=[0-9]+:[0-9]+:[0-9]+)')


def powershell(mod, port):
    extra = ('        foreach($line in ($reply -split "`n")){\n'
             f"            if($line -cmatch '^{METADATA}$'){{[Console]::WriteLine($line)}}\n"
             '        }\n')
    guard = "        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}\n"
    if mod.QUERY.count(guard) != 1:
        raise RuntimeError('Transport diagnostic boundary differs')
    mod.QUERY = mod.QUERY.replace(guard, extra + guard)
    return mod.ps_code(port.TRANSPORT)


def parse(mod, rc, output, count):
    result = mod.parse(rc, output, count)
    lines = output.decode('ascii', errors='replace').splitlines()
    fields = [line for line in lines if re.fullmatch(METADATA, line)]
    result['readiness'] = fields
    kmsg = [line.split('=', 1)[1] for line in fields if line.startswith('KMSG=')]
    keys = [field.rsplit(':', 1)[0] if field.startswith(('INDEX=', 'DRYRUN=')) else
            field.split(':', 1)[0] if field.startswith('UNIT=') else field.split('=', 1)[0] for field in fields]
    expected = {'TAINT', 'INDEX=scsc_mx', 'INDEX=scsc_wlan', 'UNIT=e850-wifi.service',
                'UNIT=systemd-networkd.service', 'UNIT=wpa_supplicant@wlan0.service', 'LINK', 'MXOPT',
                'DRYRUN=scsc_mx', 'DRYRUN=scsc_wlan', 'KMSG'}
    if (rc == 0 and lines.count('PHASE=COMPLETE') == 1 and result['steps'] == [(i, 0) for i in range(count)]
            and len(keys) == len(expected) and set(keys) == expected):
        first, last, faults = map(int, kmsg[0].split(':'))
        result.update(status='READINESS_COLLECTED', historical_endpoint=ENDPOINT,
                      endpoint_retained=first <= ENDPOINT <= last, retained_critical_records=faults)
    return result


def main():
    if sys.argv[1:] != ['--run']:
        raise SystemExit('Usage: e850-wifi-boot-readiness.py --run')
    mod, port = load()
    token = secrets.token_hex(6)
    lines, marks = commands(port.BOOT, port.RELEASE, token)
    code = base64.b64encode(powershell(mod, port).encode('utf-16-le')).decode('ascii')
    args = [port.POWERSHELL, '-NoProfile', '-NonInteractive', '-EncodedCommand', code]
    if len(subprocess.list2cmdline(args)) > 28000:
        raise RuntimeError('EncodedCommand length guard')
    data = json.dumps({'commands': lines, 'marks': marks}).encode('ascii') + b'\n'
    try:
        proc = subprocess.run(args, input=data, capture_output=True, timeout=85)
        result = parse(mod, proc.returncode, proc.stdout, len(lines))
    except (OSError, subprocess.TimeoutExpired) as exc:
        result = {'status': 'STOP', 'phase': 'WINDOWS_LAUNCH_OR_PROTOCOL', 'error': type(exc).__name__}
    result['activation'] = 'NOT_RUN'
    summary = json.dumps(result, indent=2) + '\n'
    name = 'e850-wifi-boot-readiness-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', summary)
    print(summary, end='', flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] == 'READINESS_COLLECTED' else 1


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""One approved orderly reboot into the same saved profile, observed on FTDI."""

import base64
from datetime import datetime
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import select
import shlex
import stat
import subprocess
import sys
import termios
import time
import tty
import types
import zipfile


READINESS = 'e850-wifi-boot-readiness.py'
READINESS_SHA = 'c140e1ffc947c26f88170ffdbac9725ae20ea309bf05c2555b5f8ca91cd4963a'
ACTUAL_READINESS = 'e850-wifi-boot-readiness-20261215-115113-3b791d61ac26.zip'
ACTUAL_READINESS_SHA = '90c11e82cf05780c47cc4ccec4961a5bac8276bedf665cdc12279479c52a2f08'
UART = '/dev/ttyUSB0'
ENV = '01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
CMDLINE = '724f90d5a214cbcf6fcaacfe9ce3ec8d200f7805db3c8d9f659a20e3a2438eb6'
IDLE = '''import os,re
from pathlib import Path
for p in Path('/proc').iterdir():
    if not p.name.isdigit(): continue
    try:
        s=(p/'status').read_text()
        state=re.search(r'^State:\\s*(\\S+)',s,re.M)
        name=re.search(r'^Name:\\s*(.+)$',s,re.M)
        if not state or not name or state[1]=='D' or name[1] in ('apt','apt-get','dpkg','unattended-upgr','modprobe','insmod','rmmod'): raise RuntimeError('busy')
        for f in (p/'fd').iterdir():
            try: d=os.readlink(f)
            except FileNotFoundError: continue
            if re.match(r'/dev/(video[0-9]+|media[0-9]+|dma_heap/)',d): raise RuntimeError('camera fd')
    except (FileNotFoundError,ProcessLookupError,NotADirectoryError): continue
'''
HEALTH = '''from pathlib import Path
p=Path('/sys/class/thermal')
seen=set()
for item in p.glob('thermal_zone*'):
    n=(item/'type').read_text().strip().removesuffix('_THERMAL')
    if n not in ('LITTLE0','LITTLE1','G3D'): continue
    t=int((item/'temp').read_text())
    if n in seen or (item/'mode').read_text().strip()!='enabled' or not 5000<=t<55000 or t==10000: raise RuntimeError('thermal')
    seen.add(n)
if len(seen)!=3: raise RuntimeError('thermal identity')
'''
KMSG = '''import os,re,time
f=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(f,0,os.SEEK_SET)
first=last=None
end=time.monotonic()+3
while time.monotonic()<end:
    try: b=os.read(f,65536)
    except BlockingIOError: break
    m=re.match(rb'^(\\d+),(\\d+),\\d+,[^;]+;',b)
    if not m: raise RuntimeError('kmsg record')
    level,i=int(m[1])%8,int(m[2])
    if last is not None and i!=last+1: raise RuntimeError('kmsg gap')
    if first is None: first=i
    last=i
    if level<=2 or re.search(rb'kernel panic|Unable to handle kernel|Oops:|WARNING: CPU:|\\bBUG:|\\[BUG\\]|soft lockup|hard lockup|RCU.*stall|EXT4-fs error|Buffer I/O error|Unexpected interrupt latency|CSIS_ERR_LOST_FS_VC|DTP detected|acpm_tmu.*IPC error',b,re.I): raise RuntimeError('recent kernel fault')
else: raise RuntimeError('kmsg time')
if not (ANCHOR): raise RuntimeError('kmsg bound')
'''


def load():
    path = Path(__file__).resolve().with_name(READINESS)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != READINESS_SHA:
        raise RuntimeError('Boot readiness helper differs')
    module = types.ModuleType('e850_wifi_boot_readiness')
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    preflight, port = module.load()
    path = port.PUBLIC / ACTUAL_READINESS
    if hashlib.sha256(path.read_bytes()).hexdigest() != ACTUAL_READINESS_SHA:
        raise RuntimeError('Actual readiness evidence differs')
    with zipfile.ZipFile(path) as z:
        result = json.loads(z.read('summary.json'))
        if z.testzip() is not None or result['status'] != 'READINESS_COLLECTED' or result['endpoint_retained'] is not False:
            raise RuntimeError('Prior recovery boundary differs')
    return module, preflight, port


def wrap_python(source):
    compressed = base64.b64encode(gzip.compress(source.encode(), mtime=0)).decode()
    return 'python3 -I -c ' + shlex.quote(f'import base64,gzip;exec(gzip.decompress(base64.b64decode("{compressed}")))')


def commands(boot, release, token, post=False):
    identity = '!=' if post else '='
    common = [
        f'test "$(cat /proc/sys/kernel/random/boot_id)" {identity} {boot} && '
        f'test "$(uname -r)" = {release} && test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && '
        'test "$(cat /sys/devices/system/cpu/online)" = 0-7 && '
        'test "$(cat /proc/sys/kernel/tainted)" = 12288 && '
        'test "$(findmnt -rn -o SOURCE,FSTYPE /)" = "/dev/mmcblk0p24 ext4" && '
        'findmnt -rn -o OPTIONS / | grep -Eq "(^|,)rw(,|$)" && '
        'grep -qx configured /sys/class/udc/*/state && '
        'test "$(tr -d "\\n" </proc/cmdline | sha256sum | cut -d\' \' -f1)" = ' + CMDLINE,
        f'test "$(cat /sys/block/mmcblk0boot1/force_ro)" = 1 && '
        f'test "$(head -c 131072 /dev/mmcblk0boot1 | sha256sum | cut -d\' \' -f1)" = {ENV} && '
        'test "$(systemctl is-enabled e850-wifi.service)" = disabled && '
        'test "$(systemctl is-active e850-wifi.service)" = inactive && '
        'test "$(systemctl is-enabled wpa_supplicant@wlan0.service)" = disabled && '
        'test "$(systemctl is-active wpa_supplicant@wlan0.service)" = inactive && '
        'test -z "$(systemctl show --value -p WantedBy -p RequiredBy -p TriggeredBy e850-wifi.service | tr -d "\\n")"',
        wrap_python(HEALTH),
        wrap_python(IDLE),
        wrap_python(KMSG.replace('ANCHOR', 'first==0 and last is not None' if post else
                                 'first is not None and first<=23265<=last')),
    ]
    markers = [f'WIFI_CHECK_{token}_{i}' for i in range(len(common))]
    lines = [f"( {command} ); printf '\\n%s %s\\n' {mark} \"$?\""
             for command, mark in zip(common, markers, strict=True)]
    if max(len(line.encode('ascii')) for line in lines) > 1000:
        raise RuntimeError('Serial canonical-line length guard')
    return lines, markers


def uart():
    path = Path(UART)
    if not stat.S_ISCHR(path.stat().st_mode):
        raise RuntimeError('FTDI character device unavailable')
    info = subprocess.check_output(['udevadm', 'info', '--query=property', '--name=' + UART], text=True).splitlines()
    if not {'ID_VENDOR_ID=0403', 'ID_MODEL_ID=6001', 'ID_USB_DRIVER=ftdi_sio'} <= set(info):
        raise RuntimeError('Unexpected FTDI device')
    busy = subprocess.run(['fuser', UART], capture_output=True)
    if busy.returncode != 1 or busy.stdout or busy.stderr:
        raise RuntimeError('FTDI ownership unavailable')
    fd = os.open(UART, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        fcntl.ioctl(fd, termios.TIOCEXCL)
        attrs = termios.tcgetattr(fd)
        tty.setraw(fd)
        new = termios.tcgetattr(fd)
        new[2] |= termios.CLOCAL | termios.CREAD
        new[2] &= ~(termios.CSTOPB | termios.PARENB | termios.CSIZE | getattr(termios, 'CRTSCTS', 0))
        new[2] |= termios.CS8
        new[4] = new[5] = termios.B115200
        termios.tcsetattr(fd, termios.TCSANOW, new)
    except BaseException:
        os.close(fd)
        raise
    return fd, attrs


def ps_code(preflight, port, post):
    text = preflight.ps_code(port.TRANSPORT)
    anchor = "    [Console]::WriteLine('PHASE=COMPLETE')"
    if text.count(anchor) != 1:
        raise RuntimeError('Reboot send boundary differs')
    if post:
        discovery = '    $devices=@(Get-PnpDevice -PresentOnly -Class Ports)'
        if text.count(discovery) != 1:
            raise RuntimeError('Postboot discovery boundary differs')
        discover_until_ready = r'''    $enumeration=[Diagnostics.Stopwatch]::StartNew()
    do{
        $devices=@(Get-PnpDevice -PresentOnly -Class Ports -ErrorAction SilentlyContinue)
        $present=@($devices | Where-Object {$_.Status -eq 'OK' -and $_.InstanceId -match 'VID_1D6B&PID_0104' -and $_.FriendlyName -match '\(COM12\)$'})
        if($present.Count -eq 1){break}
        Start-Sleep -Milliseconds 750
    }while($enumeration.Elapsed.TotalSeconds -lt 22)
'''
        text = text.replace(discovery, discover_until_ready)
    else:
        text = text.replace(anchor, anchor + "\n    $p.Write(\"sync && systemctl reboot`r\")\n"
                            "    [Console]::WriteLine('ORDERLY_REBOOT_REQUEST_SENT')")
    return text


def invoke(preflight, port, token, post=False, fd=None):
    lines, marks = commands(port.BOOT, port.RELEASE, token, post)
    text = ps_code(preflight, port, post)
    encoded = base64.b64encode(text.encode('utf-16-le')).decode('ascii')
    argv = [port.POWERSHELL, '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded]
    if len(subprocess.list2cmdline(argv)) > 28000:
        raise RuntimeError('EncodedCommand length guard')
    data = json.dumps({'commands': lines, 'marks': marks}).encode('ascii') + b'\n'
    if post:
        proc = subprocess.run(argv, input=data, capture_output=True, timeout=75)
        return proc.returncode, proc.stdout, len(lines)
    capture = bytearray()
    with subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        proc.stdin.write(data)
        proc.stdin.close()
        proc.stdin = None
        deadline = time.monotonic() + 100
        while time.monotonic() < deadline:
            if select.select([fd], [], [], .25)[0]:
                capture.extend(os.read(fd, 16384))
            if len(capture) > 2_000_000:
                raise RuntimeError('UART output bound')
            if proc.poll() is not None and (proc.returncode != 0 or b'Kernel command line:' in capture):
                break
        if proc.poll() is None:
            proc.kill()
        stdout, _ = proc.communicate(timeout=5)
    return proc.returncode, stdout, len(lines), bytes(capture)


def check(preflight, rc, stdout, count, reboot):
    result = preflight.parse(rc, stdout, count)
    lines = stdout.decode('ascii', errors='replace').splitlines()
    ok = (rc == 0 and result['steps'] == [(i, 0) for i in range(count)] and lines.count('PHASE=COMPLETE') == 1)
    if reboot:
        result['reboot_request'] = lines.count('ORDERLY_REBOOT_REQUEST_SENT') == 1
        ok = ok and result['reboot_request']
    result['status'] = 'PASS' if ok else 'STOP'
    return result


def main():
    if sys.argv[1:] != ['--approved-reboot']:
        raise SystemExit('Usage: e850-wifi-recovery-reboot.py --approved-reboot')
    _, preflight, port = load()
    token = secrets.token_hex(6)
    old_mode = None
    capture = b''
    result = {'status': 'STOP', 'wifi_activation': 'NOT_RUN'}
    try:
        fd, old_mode = uart()
        rc, text, count, capture = invoke(preflight, port, token, fd=fd)
        result['preboot'] = check(preflight, rc, text, count, True)
        if result['preboot']['status'] != 'PASS':
            raise RuntimeError('Preboot constraints or reboot request failed')
        rows = re.findall(rb'(?m)^\[ *\d+\.\d+\].*?Kernel command line: ([^\r\n]+)', capture)
        if len(rows) != 1 or hashlib.sha256(rows[0].strip()).hexdigest() != CMDLINE or b'U-Boot 2026.01-dirty' not in capture:
            raise RuntimeError('Expected reboot UART evidence missing')
        result['uart_boot'] = 'SAVED_PROFILE_OBSERVED'
        time.sleep(15)
        rc, text, count = invoke(preflight, port, token, post=True)
        result['postboot'] = check(preflight, rc, text, count, False)
        if result['postboot']['status'] == 'PASS':
            result['status'] = 'FRESH_SAVED_BOOT_PASS'
    except (RuntimeError, OSError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        result['failure'] = str(exc) if type(exc) is RuntimeError else type(exc).__name__
    finally:
        if old_mode is not None:
            try:
                termios.tcsetattr(fd, termios.TCSANOW, old_mode)
            finally:
                os.close(fd)
    result['uart_bytes'] = len(capture)
    result['uart_sha256'] = hashlib.sha256(capture).hexdigest()
    name = 'e850-wifi-recovery-reboot-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    summary = json.dumps(result, indent=2) + '\n'
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', summary)
        if capture:
            archive.writestr('uart.log', capture)
    print(summary, end='', flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] == 'FRESH_SAVED_BOOT_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())

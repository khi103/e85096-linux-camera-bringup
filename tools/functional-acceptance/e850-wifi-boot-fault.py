#!/usr/bin/env python3
"""Collect only the actual WLAN boot stop record and adjacent kernel records."""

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


HELPER = 'e850-wifi-cold-observe.py'
HELPER_SHA = '6e5421ce4d553baf42847ec899ee980373876cef62ca19e47822fd93a856f527'
EVIDENCE = 'e850-wifi-cold-observe-20261215-135556-da849f9fa24d.zip'
EVIDENCE_SHA = 'a9de42c3abd0a7dd415e76b7153bc607552fe72a8ea5f9a5adc821911a1c30ba'
RECORD = r'KREC=([0-9]+):([0-7]):([0-9]+):([A-Za-z0-9+/=]{4,448})'
MODULE = r'KMODULE=scsc_(?:log_collection|logring|platform_mif|mx|wifilogger|wlan) [A-Za-z]+'
TARGET = '''import base64,os,sys,time
n=int(sys.argv[1]); p=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(p,0,0); end=time.monotonic()+3
while time.monotonic()<end:
 try: r=os.read(p,65536)
 except BlockingIOError: break
 h,b=r.split(b';',1); level,i,t=map(int,h.split(b',')[:3])
 if n-4<=i<=n+4:
  print(f'KREC={i}:{level%8}:{t}:'+base64.b64encode(b[:330]).decode())
 if i>=n+4: break
os.close(p)
for l in open('/proc/modules'):
 a=l.split()
 if a[0] in ('scsc_log_collection','scsc_logring','scsc_platform_mif','scsc_mx','scsc_wifilogger','scsc_wlan'):
  print('KMODULE='+a[0]+' '+a[4])
'''


def context():
    path = Path(__file__).resolve().with_name(HELPER)
    code = path.read_bytes()
    if hashlib.sha256(code).hexdigest() != HELPER_SHA:
        raise RuntimeError('Cold observation helper SHA-256 differs')
    cold = types.ModuleType(path.stem)
    cold.__file__ = str(path)
    exec(compile(code, str(path), 'exec'), cold.__dict__)
    helper, preflight, port = cold.load()
    evidence = port.PUBLIC / EVIDENCE
    if hashlib.sha256(evidence.read_bytes()).hexdigest() != EVIDENCE_SHA:
        raise RuntimeError('Actual WLAN stop evidence SHA-256 differs')
    with zipfile.ZipFile(evidence) as archive:
        if archive.testzip() is not None or archive.namelist() != ['summary.json']:
            raise RuntimeError('Actual WLAN stop archive differs')
        result = json.loads(archive.read('summary.json'))
    boot = result.get('boot_sha256', '')
    stops = [m[1] for row in result.get('observations', [])
             if (m := re.fullmatch(r'DRIVER_STOP=kernel fault at seq ([0-9]+)', row))]
    if result['status'] != 'WLAN_NOT_READY' or len(stops) != 1 or not re.fullmatch(r'[0-9a-f]{64}', boot):
        raise RuntimeError('Actual WLAN boot stop contract differs')
    return helper, preflight, port, boot, int(stops[0])


def plan(helper, port, boot, fault, token):
    queries = [
        f'''test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d' ' -f1)" = {boot} && '''
        f'test "$(uname -r)" = {port.RELEASE} && test "$(id -u)" = 0 && '
        'test "$(systemctl show -p ActiveState --value e850-wifi.service)" = failed',
        helper.wrap_python(TARGET) + ' ' + str(fault),
    ]
    marks = [f'WIFI_CHECK_{token}_{i}' for i in range(len(queries))]
    lines = [f"( {query} ); printf '\\n%s %s\\n' {mark} \"$?\"" for query, mark in zip(queries, marks, strict=True)]
    if max(len(line.encode('ascii')) for line in lines) > 1000 or any('\n' in line for line in lines):
        raise RuntimeError('WLAN fault canonical-line length guard')
    return lines, marks


def observe(helper, preflight, port, boot, fault, token):
    lines, marks = plan(helper, port, boot, fault, token)
    guard = "        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}"
    fields = ("        foreach($line in ($reply -split \"\x60n\")){\n"
              f"            if($line -cmatch '^(?:{RECORD}|{MODULE})$'){{[Console]::WriteLine($line)}}\n"
              "        }\n")
    if preflight.QUERY.count(guard) != 1:
        raise RuntimeError('WLAN fault query boundary differs')
    preflight.QUERY = preflight.QUERY.replace(guard, fields + guard)
    helper.commands = lambda *args: (lines, marks)
    return helper.invoke(preflight, port, token, post=True)


def parse(preflight, rc, out, count, fault):
    result = preflight.parse(rc, out, count)
    rows = out.decode('ascii', errors='replace').splitlines()
    records = []
    for row in rows:
        if m := re.fullmatch(RECORD, row):
            records.append({'seq': int(m[1]), 'priority': int(m[2]), 'mono_us': int(m[3]),
                            'text': base64.b64decode(m[4], validate=True).decode('utf-8', errors='replace')})
    seen = [entry['seq'] for entry in records]
    result['status'] = 'FAULT_RECORD_STOP'
    if (rc == 0 and result['steps'] == [(i, 0) for i in range(count)] and rows.count('PHASE=COMPLETE') == 1
            and seen == list(range(fault - 4, fault + 5))):
        result['status'] = 'FAULT_RECORD_COLLECTED'
    result['fault_seq'] = fault
    result['modules'] = [row.removeprefix('KMODULE=') for row in rows if re.fullmatch(MODULE, row)]
    return result, records


def main():
    if sys.argv[1:] != ['--run']:
        raise SystemExit('Usage: e850-wifi-boot-fault.py --run')
    helper, preflight, port, boot, fault = context()
    token = secrets.token_hex(6)
    try:
        rc, out, count = observe(helper, preflight, port, boot, fault, token)
        result, records = parse(preflight, rc, out, count, fault)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        result, records = {'status': 'FAULT_RECORD_STOP', 'failure': type(exc).__name__}, []
    name = 'e850-wifi-boot-fault-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', json.dumps(result, indent=2) + '\n')
        archive.writestr('private-kmsg.json', json.dumps(records, indent=2) + '\n')
    print(json.dumps(result, indent=2), flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] == 'FAULT_RECORD_COLLECTED' else 1


if __name__ == '__main__':
    raise SystemExit(main())

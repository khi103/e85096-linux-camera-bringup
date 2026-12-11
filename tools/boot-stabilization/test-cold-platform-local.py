#!/usr/bin/env python3
"""Local replay; hardware/PowerShell/WSL not exercised."""
import importlib.util,io,json,re,zipfile,hashlib,ast
from pathlib import Path
P=Path('/mnt/data')
def load(n):
    s=importlib.util.spec_from_file_location(n,P/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('e850-cold-platform.py');p=load('e850-promote-platform-default.py');b=load('e850-platform-acceptance.py')
raw=(P/m.PRIOR).read_bytes();z=zipfile.ZipFile(io.BytesIO(raw));plan=json.loads(z.read('environment-plan.json'));u=z.read('uart.log').decode(errors='replace');expected=re.findall(r'Kernel command line: (.*)',u)[-1].strip();inner=zipfile.ZipFile(io.BytesIO(z.read('target-result.zip')));order=tuple(re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)\s*$',inner.read('e850-platform-startup.log').decode())[1:])+('e850_tmu_init_read',)
assert m.prior(raw,p,b,plan['old'],plan['new'],expected,order)==z.read('after-boot1-env.bin')
assert m.boot_evidence(u,expected)
for a,c in [('46926148 bytes read','46926147 bytes read'),('maxcpus=8','maxcpus=1'),('Starting kernel ...','No kernel'),('Hit any key to stop autoboot: 0','Hit any key to stop autoboot: 1'),('[stage1-storage] Handing PID1 to /sbin/init (systemd)','missing')]:
    s=u.replace(a,c);assert s!=u and not m.boot_evidence(s,expected),a
assert not m.boot_evidence(u+'\n=> \n',expected)
assert not m.boot_evidence(u+'\nKernel panic\n',expected)
shutdown="Remounting '/' read-only\nAll filesystems unmounted.\nsystemd-shutdown[1]: Powering off.\nreboot: Power down"
assert m.shutdown_evidence(shutdown)
for line in shutdown.splitlines():assert not m.shutdown_evidence(shutdown.replace(line,''))
code='$p.Write("sync && systemctl reboot`r"); Write-Output \'ORDERLY_REBOOT_REQUEST_SENT\''
q=lambda s:"'"+s.replace("'","''")+"'"
c=m.poweroff_code(code,q);assert re.escape(m.BOOT) in c and 'systemctl poweroff' in c and 'systemctl reboot' not in c
for bad in ('',code+code,code.replace('ORDERLY_REBOOT_REQUEST_SENT','other')):
    try:m.poweroff_code(bad,q)
    except RuntimeError:pass
    else:raise AssertionError('bad PS anchor accepted')
p.BOOT=m.BOOT;p.LAST=m.LAST;p.KMSG_SHA=m.KMSG_SHA
src=p.guard_source(b,expected,{'example':[1,'a'*64]},order,m.BOOT,False);compile(src,'guard','exec');assert ('BOOT='+repr(m.BOOT)).encode() in src and b'LAST=1828\n' in src and m.KMSG_SHA.encode() in src
src2=p.guard_source(b,expected,{'example':[1,'a'*64]},order,'11111111-2222-3333-4444-555555555555',True);compile(src2,'new guard','exec');assert b'AFTER=True' in src2
# Confirm worker does not issue boot input or write serial fd.
t=ast.parse((P/'e850-cold-platform.py').read_text());w=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='worker');calls=[ast.unparse(n.func) for n in ast.walk(w) if isinstance(n,ast.Call)];assert 'a.send' not in calls and 'a.command' not in calls and 'os.write' not in calls
print('ACTUAL_PRIOR_ARCHIVE_PASS; UART replay + 7 negative, shutdown markers + 4 negative, PS transform + 3 negative, old/new guard compile, passive UART call graph PASS; actual WSL/board NOT RUN')

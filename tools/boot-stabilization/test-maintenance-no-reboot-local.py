#!/usr/bin/env python3
"""Run locally with historical actual archives and scripts in /mnt/data; no device I/O."""
import ast, importlib.util, io, json, re, zipfile
from pathlib import Path
p=Path('/mnt/data')
def load(n):
    s=importlib.util.spec_from_file_location(n,p/n);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('e850-maintenance-no-reboot.py');a=load('e850-promote-platform-default.py');base=load('e850-platform-acceptance.py')
raw=(p/m.PRIOR).read_bytes();k=m.prior(raw);assert len(base.records(k))==1829
with zipfile.ZipFile(p/m.PRIOR) as z:
    plan=json.loads(z.read('environment-plan.json'))
    with zipfile.ZipFile(io.BytesIO(z.read('target-result.zip'))) as i:
        order=re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)\s*$',i.read('e850-platform-startup.log').decode())[1:]
with zipfile.ZipFile(p/'e850-autonomous-trial-20261212-014705-9c58b9.zip') as z:mf=json.loads(z.read('deployment-manifest.json'))
a.LAST=m.LAST;a.KMSG_SHA=m.KMSG_SHA
prefix='stack_depot_disable=on kasan.stacktrace=off kvm-arm.mode=protected cgroup_disable=pressure cgroup.memory=nokmem '
s=m.target_code(a,base,prefix+plan['new']['bootargs'],mf,order+['e850_tmu_init_read'],m.BOOT);compile(s,'target','exec');assert b'backup();print' not in s
ns={'need':m.need,'json':json};f=next(n for n in ast.parse(m.RTC).body if isinstance(n,ast.FunctionDef) and n.name=='sync_clock');exec(compile(ast.Module(body=[f],type_ignores=[]),'mock','exec'),ns)
epoch=1797039000
for initial,expected in [((1641064060,1641064060),['date','hwclock']),((epoch,1641064060),['hwclock']),((epoch,epoch),[]),((epoch-4,epoch-4),[])]:
    v=dict(system=initial[0],rtc=initial[1]);calls=[]
    def run(args):
        calls.append(args[0]);v['system' if args[0]=='date' else 'rtc']=epoch if args[0]=='date' else v['system']
    def wait(t):v['system']+=t;v['rtc']+=t
    ns['sync_clock'](epoch,lambda:dict(v),run,wait,lambda:None);assert calls==expected
for bad in ['bad_epoch','stuck_rtc','failed_command','guard_fail']:
    v={'system':epoch,'rtc':1641064060}
    def run(args):
        if bad=='failed_command':raise RuntimeError('mock failed')
        v['rtc']=epoch
    def wait(t):v['system']+=t
    def guard():
        if bad=='guard_fail':raise RuntimeError('mock unsafe state')
    try:ns['sync_clock'](1 if bad=='bad_epoch' else epoch,lambda:dict(v),run,wait,guard)
    except RuntimeError:pass
    else:raise AssertionError(bad)
try:m.prior(raw+b'x')
except RuntimeError:pass
else:raise AssertionError('changed archive')
print('ACTUAL_ARCHIVE_AND_TARGET_COMPILE_PASS; 4 positive/4 negative RTC mocks; altered archive refused; no actual time write')

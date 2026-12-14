#!/usr/bin/env python3
import importlib.util,hashlib,zipfile,json,io,types,tempfile,pathlib,os
P=pathlib.Path('/mnt/data');H=P/'hdmi-prepare'
def load(p):
    s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load(P/'e850-hdmi-offline.py');o=h.old();f=load(H/'e850-functional-preflight.py');p=load(H/'e850-promote-platform-default.py');b=load(H/'e850-platform-acceptance.py')
assert o.sha((P/'e850-hdmi-output.py').read_bytes())==h.OLD_SHA
raw=(P/o.PRIOR).read_bytes();z=zipfile.ZipFile(io.BytesIO(raw));expected=json.loads(z.read('restored-boot.json'))['args'];k=o.previous(raw,expected)
code=h.worker_source(o,f,p,b,expected,{},['fimc_is'],{}, {'boot_files':[]},k);compile(code,'target','exec');s=code.decode()
assert s.count('await_swap(mon)')==2 and s.count('result=display(mon)')==1
assert s.index('backup();need')<s.index('    await_swap(mon)')<s.index('result=display(mon)')<s.index("print('HDMI_FRAMEBUFFER_PHASE_PASS;")
assert o.START_SHA in s and o.ENV_SHA in s and 'BOOT='+repr(o.BOOT) in s
# Actual prior WSL stage runner source and query close verified from the archive.
qz=next((P/'hdmi-offline-inputs').glob('*.zip'));assert h.sha(qz.read_bytes())=='434ac714534a8e8d9be06f88b4ff9ca7dc0d6d77c6442ccf8fdf2d42502d51da'
with zipfile.ZipFile(qz) as zz:inv=json.loads(zz.read('effective-helper-source.json'));assert 'resume-run.py.gz' in inv['stage_runner']['source'] and 'finally{if($p -and $p.IsOpen){$p.Close()}}' in inv['query']['bytecode_disassembly']
class Clock:
    def __init__(self):self.now=0
    def monotonic(self):return self.now
    def sleep(self,n):self.now+=n
class Mon:
    def __init__(self):self.n=0
    def drain(self):self.n+=1
for mode in ('good','bad','missing','fault'):
    with tempfile.TemporaryDirectory() as dd:
        root=pathlib.Path(dd);cl=Clock();mon=Mon();checks=[]
        if mode in ('good','bad','fault'):(root/'arm').write_text(h.ARM+'\n' if mode!='bad' else 'BAD\n')
        def temps():
            if mode=='fault':raise RuntimeError('thermal STOP')
        ns={'STAGE':root,'os':os,'time':cl,'need':h.need,'temps':temps,'state':lambda:checks.append(True)};exec(h.SWAP,ns)
        try:
            ns['await_swap'](mon);assert mode=='good' and cl.now>=45 and checks==[True] and mon.n>=180
        except RuntimeError as e:assert mode!='good' and not checks
        assert (root/'ready').read_text()==h.READY+'\n'
# Positive launch then arm with mocked ACM replies; no arm on failed precondition.
stage,unit=h.names(pathlib.Path('e850-hdmi-offline-20261214-112233-abcdef'));calls=[]
def query(c,t):
    calls.append((c,t));return [h.sha(code)+'  '+stage+'/hdmi-worker.py','HDMI_LAUNCH_RC=0',h.READY,h.ARM][len(calls)-1]+'\n'
h.launch(query,stage,unit,code);h.arm(query,stage)
assert len(calls)==4 and 'systemd-run --unit=' in calls[1][0] and '--no-block' in calls[1][0] and 'hdmi-worker.py' in calls[1][0] and ' ln ' in calls[3][0]
assert all(len(c)<3200 for c,t in calls)
for bad_at in range(4):
    calls=[]
    def bad(c,t):
        v=query(c,t);return 'STOP\n' if len(calls)-1==bad_at else v
    try:h.launch(bad,stage,unit,code);h.arm(bad,stage);raise AssertionError('bad acknowledgement accepted')
    except RuntimeError:assert len(calls)==bad_at+1
suc='ActiveState=active\nSubState=exited\nResult=success\nExecMainCode=1\nExecMainStatus=0\n';assert h.terminal(h.status(suc));assert not h.terminal(h.status(suc.replace('active\n','activating\n').replace('exited','start')))
for x in (suc.replace('ExecMainCode=1\n',''),suc+'Result=success\n'):
    try:h.status(x);raise AssertionError('bad status accepted')
    except RuntimeError:pass
print('Actual original HDMI and OV archive/guard replay PASS; actual WSL transfer/query closure replay PASS; detached source compile; mock arm/window/thermal refusal, launch/arm ack 4 rejects, terminal status 2 rejects PASS; real systemd/ACM/HDMI NOT_RUN')

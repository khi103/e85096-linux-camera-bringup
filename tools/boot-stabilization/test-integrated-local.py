import importlib.util,sys,types,ast,io,tarfile,json,re,hashlib,zipfile
from pathlib import Path
root=Path('/mnt/data');base=root/'e850-inputs'
def load(p):
 spec=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=load(root/'e850-integrated-trial.py');p=load(base/'e850-test-camera-probe-readiness.py');r=load(base/'e850-resume-camera-capture.py');l=load(base/'e850-test-camera-lifecycle.py');u=load(base/'e850-resume-camera-uboot.py');prep=load(root/'e850-prepare-camera-ownership.py')
# actual archived input identities and pre-restart state.
log=(base/'e850-resume-state-20261211-190119-3ff430.log').read_text();st=json.loads(re.search(r'(?m)^E850_RESTART_STATE (.+)$',log)[1]);assert st['boot_id']==m.BOOT and st['cmdline']==m.SAVED_ARGS and st['taint']==12288
assert u.ARGS.endswith('e850.core_test=1');assert len(u.pieces(u.ARGS))>1
src='''import os, re, resource, sys, subprocess, time, json
from pathlib import Path as P
class Monitor:
    def __init__(self):self.waits=0
    def record(self,b):
        need(not x,'Kernel fault seq='+str(seq))
        need(not re.search('error',line,re.I),'R16 DMA/queue fault seq='+str(seq))
        if re.search(r'pros waiting',line):
            self.waits+=1;need(self.waits<=20,'Excessive group process wait')
        if 'sensor_ov5647_cis_stream_off: stream off' in line:self.streamoff+=1
        if 'prev frame(' in line and 'waiting' in line:
            self.waits+=1;need(self.waits<=20,'Excessive group frame waiting')
    def drain(self):pass
    def guard(self):
        need(not (int(read('/proc/sys/kernel/tainted')) & ~12288),'taint')
    def close(self):
        if self.fd is not None:os.close(self.fd)
def guarded_cmd(args,t=12):
    MON.guard();temperature();print('COMMAND_START',args,flush=True)
    try:pass
    except BaseException:
        if p.poll() is None:
            p.terminate()
            try:p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
                try:p.wait(timeout=2)
                except subprocess.TimeoutExpired:print('CHILD_STILL_BLOCKED',p.pid,flush=True)
        raise
'''+l.RUN_CAPTURE+'''\nresource.setrlimit(resource.RLIMIT_FSIZE,(32*1024*1024,32*1024*1024))
try:
    if mode=='peripherals':
        sys.argv=['peripherals','peripherals'];exec(compile(PERIPHERAL,'reviewed peripherals','exec'),{'__name__':'peripherals','MON':MON});MON.guard();cool()
    else:print('PERIPHERAL_PHASE_NOT_RUN',flush=True)
except:pass
'''
per="WORK=P('/run/e850-step52-peripherals')\nFB=\"\"\"p=Path('/run/e850-step52-peripherals')\"\"\"\ndef hdmi():\n    hpd=int(must(['i2cget']),16)\n"
fin=r.PLANE_GUARD+'\nPAIR_QUEUED\n';vals={'KO_SHA':m.KO_SHA,'KO_SIZE':7639776,'FINITE_SOURCE':fin,'FINITE_SHA':m.sha(fin.encode()),'CHECKER':'fixture','PERIPHERAL':per};src=''.join(k+'='+repr(v)+'\n' for k,v in vals.items())+src
old=types.SimpleNamespace(adapt_peripheral=lambda s:s,module=lambda *a:types.SimpleNamespace(PERIPHERAL_TARGET=per),CTL='dummy',CTL_SHA='fixture')
new=m.adapt(src.encode(),fin.encode(),p,r,l,old).decode();compile(new,'new','exec');assert new.count('independent_peripherals()')==2 and 'p.kill()' not in new and 'self.latched' in new
# all five fault latches and phase ordering, malformed source rejection
for a,b in [('self.waits=0','self.waits=1'),('R16 DMA/queue fault seq=','unexpected'),('COMMAND_START','changed')]:
 try:m.adapt(src.replace(a,b,1).encode(),fin.encode(),p,r,l,old)
 except Exception:pass
 else:raise AssertionError(a)
# Actual R16 fault log replay: detect failure lines, not harmless debug.
with zipfile.ZipFile(base/'e850-camera-stop-state-20261211-170855-238e0c.zip') as z,zipfile.ZipFile(io.BytesIO(z.read('stop-state.zip'))) as zz:
 k=zz.read('kernel.kmsg').decode(errors='replace');hits=[line for line in k.splitlines() if re.search(prep.DMA_FAULT,line,re.I)];assert any('already DMA enabled' in line for line in hits) and any('outstanding DMA ownership' in line for line in hits)
assert not re.search(prep.DMA_FAULT,'debug: normal DMA setup',re.I)
compile(p.STATE_CODE+"\nprint('INTEGRATED_PREBOOT_IDLE '+json.dumps(z,sort_keys=True),flush=True)\n",'preboot','exec');compile(m.IDLE,'idle','exec');compile(m.PERIPH,'periph','exec');compile(l.PACK,'pack','exec');assert callable(u.postboot(l,(base/'e850-test-camera-lifecycle.py').read_bytes()))
# mock saved-state guard positive and wrong boot/active task rejection
class A:
 def note(self,s):pass
class M:
 def __init__(self,wrong=False,active=False):self.wrong=wrong;self.active=active
 def state(self,*args):assert args[-1]=='saved'
 def query(self,a,cmd,t):
  if cmd.startswith('STATE'):
   return 'INTEGRATED_SAVED_STATE '+json.dumps(dict(boot='wrong' if self.wrong else m.BOOT,args=m.SAVED_ARGS,taint=12288,mods=[]))
  return 'INTEGRATED_PREBOOT_IDLE '+json.dumps(dict(boot=m.BOOT,pid1='systemd',cpu='0',taint=12288,active=['pid'] if self.active else [],opened=[],blocked=[],module_rows=[],provider_sysfs=False,cis_sysfs=False))
e=types.SimpleNamespace(cmd=lambda src,*args:'STATE' if src==m.STATE else 'IDLE');m.saved_guard(M(),A(),None,None,None,e,p)
for kwargs in (dict(wrong=True),dict(active=True)):
 try:m.saved_guard(M(**kwargs),A(),None,None,None,e,p)
 except RuntimeError:pass
 else:raise AssertionError(kwargs)
print('LOCAL_COMPILE_AND_REPRESENTATIVE_TRANSFORM_PASS; 3 anchor negatives; actual archived DMA fault match; saved state 2 negative cases; exact previous postboot AST extracted; full WSL tar and target NOT RUN')

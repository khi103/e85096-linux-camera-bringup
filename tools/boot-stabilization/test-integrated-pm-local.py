import importlib.util,sys,types,ast,io,tarfile,json,re,hashlib,zipfile
from pathlib import Path
root=Path('/mnt/data');base=root/'e850-inputs'
def load(p):
 spec=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=load(root/'e850-integrated-pm-trial.py');p=load(base/'e850-test-camera-probe-readiness.py');r=load(base/'e850-resume-camera-capture.py');l=load(base/'e850-test-camera-lifecycle.py');u=load(base/'e850-resume-camera-uboot.py');prep=load(root/'e850-prepare-camera-ownership.py')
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
per="WORK=P('/run/e850-step52-peripherals')\nFB=\"\"\"p=Path('/run/e850-step52-peripherals')\"\"\"\ndef hdmi():\n    missing=[n for n in PLAN['required'] if not loaded(n)]\n    hpd=int(must(['i2cget']),16)\n"
fin=r.PLANE_GUARD+'\nPAIR_QUEUED\n';vals={'KO_SHA':m.KO_SHA,'KO_SIZE':7640248,'FINITE_SOURCE':fin,'FINITE_SHA':m.sha(fin.encode()),'CHECKER':'fixture','PERIPHERAL':per};src=''.join(k+'='+repr(v)+'\n' for k,v in vals.items())+src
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
# Actual R18 prior archive, marker and state guard (actual before-fault state plus now required result identity).
m.P=root;previous,check=m.configure_old_guard(p,l,r)
with zipfile.ZipFile(root/m.OLD_ZIP) as zz,zipfile.ZipFile(io.BytesIO(zz.read('target-result.zip'))) as nz:
    t=nz.read('runtime.log').decode();state=json.loads(re.search(r'(?m)^CAMERA_IDLE_STATE_PASS (.+)$',t)[1]);state['previous_result']=[37925,m.OLD_INNER]
m.guard_old_state(state,p)
for key,bad in [('boot','wrong'),('taint',12800),('active',['pid']),('opened',['fd']),('previous_ko',[1,'wrong']),('module_rows',[])]:
    st=dict(state);st[key]=bad
    try:m.guard_old_state(st,p)
    except RuntimeError:pass
    else:raise AssertionError(key)
records=p.records(previous);assert p.old_log_guard(previous,previous,l)==(1615,m.sha(records[-1][1]));assert p.old_log_guard(b''.join(x[1] for x in records[1500:]),previous,l)[0]==1615
fresh=b'6,1616,131190000,-;ordinary debug: status\n';assert p.old_log_guard(previous+fresh,previous,l)[0]==1616
for bad in (previous+fresh.replace(b'1616',b'1617'),previous.replace(b'already clk on',b'changed clk on'),previous+fresh.replace(b'ordinary debug: status',b'is_sensor_runtime_suspend():-22'),previous+fresh.replace(b'ordinary debug: status',b'failed DVFS Manager data init')):
    try:p.old_log_guard(bad,previous,l)
    except RuntimeError:pass
    else:raise AssertionError('bad ring')
# Actual PM regression log, must be detected at QUERYCAP before capture.
assert re.search(r.NEW_FAULT,records[1573][2],re.I) and re.search(r.NEW_FAULT,records[1574][2],re.I) and re.search(r.NEW_FAULT,records[1587][2],re.I)
assert not re.search(r.NEW_FAULT,records[1612][2],re.I)
# Verify dependency data and exact source transform; target runtime itself not run.
log=(root/m.BUILD_LOG).read_bytes();assert m.sha(log)==m.BUILD_LOG_SHA
for n,v in m.PERIPH_MODULES.items():assert json.loads(re.search(rb'PERIPHERAL_DEPENDENCY '+n.encode()+rb' (.+)',log)[1])==v
assert "MON.capture_start=MON.last" in new
assert new.index('independent_peripherals();MON.guard();MON.capture_start=MON.last')<new.index("COMMAND_START")
per2=r.assignments(new,{'PERIPHERAL'})['PERIPHERAL'];compile(per2,'per','exec');assert 'exynos_devfreq' in per2 and 'devfreq property identity differs' in per2
print('LOCAL PASS: exact prior archive/overlap, 6 bad old-state cases, 4 bad ring cases, actual PM anchors, representative target transform and 3 negative anchors, peripheral syntax and dependency identity, postboot AST. Actual WSL tar and board NOT RUN.')

import importlib.util,sys,types,ast,io,tarfile,json,re,hashlib,zipfile
from pathlib import Path
root=Path('/mnt/data');base=root/'e850-inputs'
def load(p):
 spec=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=load(root/'e850-integrated-exposure-trial.py');p=load(base/'e850-test-camera-probe-readiness.py');r=load(base/'e850-resume-camera-capture.py');l=load(base/'e850-test-camera-lifecycle.py');u=load(base/'e850-resume-camera-uboot.py');prep=load(root/'e850-prepare-camera-ownership.py')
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
per='WORK=P(\'/run/e850-step52-peripherals\')\nFB="""p=Path(\'/run/e850-step52-peripherals\')"""\ndef hdmi():\n    missing=[n for n in PLAN[\'required\'] if not loaded(n)]\n    need(must([\'i2cget\',\'-y\',bus,\'0x48\',\'0x00\']).strip()==\'0x12\',\'id\')\n    hpd=int(must([\'i2cget\']),16)\n    note(\'HDMI_PATTERN_READY;\')\n\nneed(sys.argv[1:]==[\'peripherals\'],\'Wrong profile\')\n'
fin=r.PLANE_GUARD+'\nPAIR_QUEUED\n';vals={'KO_SHA':m.KO_SHA,'KO_SIZE':7640472,'FINITE_SOURCE':fin,'FINITE_SHA':m.sha(fin.encode()),'CHECKER':'fixture','PERIPHERAL':per};src=''.join(k+'='+repr(v)+'\n' for k,v in vals.items())+src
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
    t=nz.read('runtime.log').decode();state=json.loads(re.search(r'(?m)^CAMERA_IDLE_STATE_PASS (.+)$',t)[1]);state.update(previous_result=[44169,m.OLD_INNER],previous_ko=m.OLD_MF['fimc-is.ko'],previous_target=m.OLD_MF['camera-run.py'],original_target=m.OLD_ORIGINAL_TARGET,original_result=m.OLD_ORIGINAL_RESULT)
m.guard_old_state(state,p)
for key,bad in [('boot','wrong'),('taint',12800),('active',['pid']),('opened',['fd']),('previous_ko',[1,'wrong']),('module_rows',[])]:
    st=dict(state);st[key]=bad
    try:m.guard_old_state(st,p)
    except RuntimeError:pass
    else:raise AssertionError(key)
records=p.records(previous);assert p.old_log_guard(previous,previous,l)==(1926,m.sha(records[-1][1]));assert p.old_log_guard(b''.join(x[1] for x in records[1500:]),previous,l)[0]==1926
fresh=b'6,1927,131190000,-;ordinary debug: status\n';assert p.old_log_guard(previous+fresh,previous,l)[0]==1927
for bad in (previous+fresh.replace(b'1927',b'1928'),previous.replace(b'invalid exp_gain_count',b'altered exp_gain_count'),previous+fresh.replace(b'ordinary debug: status',b'is_sensor_runtime_suspend():-22'),previous+fresh.replace(b'ordinary debug: status',b'failed DVFS Manager data init')):
    try:p.old_log_guard(bad,previous,l)
    except RuntimeError:pass
    else:raise AssertionError('bad ring')
# Exact old R20 actual fault and cleanup anchors.
assert re.search(m.DMA_FAULT,records[1880][2],re.I)
assert 'is_sensor_runtime_suspend():0' in records[1922][2]
assert 'is_ssxvc0_video_close(0):0' in records[1926][2]
log=(root/m.BUILD_LOG).read_bytes();assert m.sha(log)==m.BUILD_LOG_SHA
prior=(root/'e850-camera-pm-build-20261211-235345-0df857.log').read_bytes()
for n,v in m.PERIPH_MODULES.items():assert json.loads(re.search(rb'PERIPHERAL_DEPENDENCY '+n.encode()+rb' (.+)',prior)[1])==v
m.bind_resume_state(p)
for name in ('STATE_CODE','SNAP_CODE','QUICK_CODE'):
 code=getattr(p,name);compile(code,name,'exec');assert m.OLD_MODULE_STAGE in code and 'resume-run.py' in code and 'original_result' in code
assert "MON.capture_start=MON.last" in new
assert new.index('independent_peripherals();MON.guard();MON.capture_start=MON.last')<new.index("COMMAND_START")
per2=r.assignments(new,{'PERIPHERAL'})['PERIPHERAL'];compile(per2,'per','exec');assert 'exynos_devfreq' in per2 and 'devfreq property identity differs' in per2
assert 'HDMI_I2C_CHARDEV_PASS' in per2 and 'HDMI_HPD_LOW' in per2 and 'HDMI_PATTERN_READY;' not in per2
assert 'CAMERA_EXPOSURE_OWNED_PASS' in new and 'CAMERA_DVFS_SELECTION_UNRESOLVED' in new
print('LOCAL PASS: exact prior archive/overlap, 6 bad old-state cases, 4 bad ring cases, actual R20 fault and cleanup anchors, representative target transform and 3 negative anchors, peripheral syntax and dependency identity, postboot AST. Actual WSL tar and board NOT RUN.')

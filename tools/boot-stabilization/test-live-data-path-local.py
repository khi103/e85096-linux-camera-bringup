#!/usr/bin/env python3
"""Replay private actual logs/sources and mock ABI/ioctl/mmap; no real hardware."""
import importlib.util, pathlib, tempfile, zipfile, json, struct, ctypes, re
ROOT=pathlib.Path(__file__).resolve().parent

def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('data',ROOT/'e850-live-data-path.py');old=load('old',ROOT/'e850-live-device-check.py')
base=load('base',ROOT/'live-helpers/e850-platform-acceptance.py');promote=load('promote',ROOT/'live-helpers/e850-promote-platform-default.py')
assert m.sha((ROOT/'e850-live-device-check.py').read_bytes())==m.PREV_SHA
assert m.sha((ROOT/'live-helpers/e850-promote-platform-default.py').read_bytes())==old.PROMOTE_SHA
prior=old.prior(next((ROOT/'previous-closure').glob('*maintenance*.zip')).read_bytes());latest=(ROOT/m.RESULT).read_bytes();k=m.previous(latest,prior);assert len(base.records(k))==1852
with zipfile.ZipFile(next((ROOT/'previous-closure').glob('*integration*.zip'))) as z:
    cfg=z.read('build/config.txt');core=z.read('source/'+m.DPU+'decon_core.c');dsi=z.read('source/'+m.DPU+'decon_dsi.c')
assert m.sha(cfg)==m.CFG_SHA and m.fb_source(core,dsi,cfg)['read_stub']
rejects=0
for fn in (lambda:m.previous(latest[:-1],prior),lambda:m.previous(latest,prior+b'changed'),lambda:m.fb_source(core+b' ',dsi,cfg),lambda:m.fb_source(core,dsi+b' ',cfg),lambda:m.fb_source(core,dsi,cfg.replace(b'# CONFIG_FB_TEST is not set',b'CONFIG_FB_TEST=y'))):
    try:fn()
    except RuntimeError:rejects+=1
    else:raise AssertionError('negative unexpectedly passed')
with tempfile.TemporaryDirectory() as d:
    src=pathlib.Path(d);p=src/'include/uapi/gpu/arm/b_r38p1';p.mkdir(parents=True)
    (p/'mali_base_kernel.h').write_text('#define BASE_CONTEXT_SYSTEM_MONITOR_SUBMIT_DISABLED 2\n#define BASE_TIMEINFO_TIMESTAMP_FLAG 1\n#define BASE_TIMEINFO_CYCLE_COUNTER_FLAG 2\n#define BASE_TIMEINFO_MONOTONIC_FLAG 4\n')
    (p/'mali_kbase_ioctl.h').write_text('''struct kbase_ioctl_version_check { __u16 major, minor; };
struct kbase_ioctl_set_flags { __u32 create_flags; };
union kbase_ioctl_get_cpu_gpu_timeinfo { struct { __u32 request_flags; } in; struct { __u64 timestamp, cycle_counter, sec, nsec; } out; };
#define KBASE_IOCTL_VERSION_CHECK _IOWR(0x80,0,struct kbase_ioctl_version_check)
#define KBASE_IOCTL_SET_FLAGS _IOW(0x80,1,struct kbase_ioctl_set_flags)
#define KBASE_IOCTL_GET_CPU_GPU_TIMEINFO _IOWR(0x80,32,union kbase_ioctl_get_cpu_gpu_timeinfo)
''')
    a=m.compile_abi(src,'gcc','objcopy');assert a['time_size']==32 and a['timestamp_off']==0 and a['cycle_off']==8
raw=struct.pack('<'+'Q'*len(m.KEYS),*(a[x] for x in m.KEYS));assert m.abi_values(raw)==a
for updates in ({'disabled':0},{'version':a['set_flags']},{'request_size':8},{'cycle_off':a['timestamp_off']},{'mono_flag':a['cycle_flag']},{'nsec_off':256},{'time_size':8}):
    q=dict(a,**updates);b=struct.pack('<'+'Q'*len(m.KEYS),*(q[x] for x in m.KEYS))
    try:m.abi_values(b)
    except RuntimeError:rejects+=1
    else:raise AssertionError('bad ABI accepted '+str(updates))
with zipfile.ZipFile(next(ROOT.glob('e850-boot-core-*.zip'))) as z:plan=json.loads(z.read('installed-service/startup-plan.json'))
with zipfile.ZipFile(next((ROOT/'core-reference').glob('*autonomous-trial*.zip'))) as z:manifest=json.loads(z.read('deployment-manifest.json'))
required=[v['name'] for v in plan['modules']]+['e850_tmu_init_read'];promote.BOOT=old.BOOT;promote.LAST=old.LAST;promote.KMSG_SHA=old.START_SHA
code=m.target(old,promote,base,plan['bootargs'],manifest,required,{'fb':m.fb_source(core,dsi,cfg),'gpu':{'abi':a}})
compile(code,'composed','exec');compile(m.CHILD,'child','exec');assert code.index(b'Last actual device log prefix differs')<code.index(b'p=subprocess.Popen([sys.executable');assert b'LIVE_LAST=1851' in code and b'LIVE_SIZE=149523' in code and b'backup();print' not in code
# Real host ctypes layout and mock ioctl/mmap driver responses. Never open hardware.
ns={};exec(m.CHILD.split('\ntry:\n    mode=')[0],ns);assert ctypes.sizeof(ns['Fix'])==80 and ns['Fix'].line_length.offset==48
class OS:
    O_RDONLY=0;O_RDWR=2;O_CLOEXEC=0x80000
    def open(self,*args):return 42
    def close(self,fd):assert fd==42
ns['os']=OS();ns['devmatch']=lambda *a:None
class IO:
    def ioctl(self,fd,cmd,buf,mut):
        assert fd==42 and mut
        if cmd==0x4600:struct.pack_into('<7I',buf,0,1920,1080,1920,2160,0,0,32)
        elif cmd==0x4602:
            f=ns['Fix']();f.type=0;f.visual=2;f.line_length=7680;f.smem_len=16588800;buf[:]=bytes(f)
        elif cmd==a['version']:struct.pack_into('<HH',buf,0,11,40)
        elif cmd==a['set_flags']:assert struct.unpack('<I',buf)[0]==a['disabled']
        elif cmd==a['timeinfo']:
            assert struct.unpack_from('<I',buf)[0]==7;self.i+=1;struct.pack_into('<4Q',buf,0,self.i*100,self.i*200,100,self.i*1000000)
        else:raise AssertionError('unreviewed ioctl')
        return 0
    i=0
ns['fcntl']=IO()
class Mapping:
    MAP_SHARED=1;PROT_READ=1
    def mmap(self,fd,n,**kw):
        assert n==16588800 and kw=={'flags':1,'prot':1,'offset':0};return self
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def __getitem__(self,s):assert s.start==0 and s.stop==4096;return b'x'*4096
ns['mmap']=Mapping();ns['fb']();ns['gpu'](a)
print('ACTUAL_LOG_SOURCE_REPLAY_PASS; synthetic UAPI C compile and mock mmap/ioctl PASS; rejects='+str(rejects)+'; actual WSL/target NOT_RUN')

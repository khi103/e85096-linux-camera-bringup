#!/usr/bin/env python3
"""Replay actual evidence; exercise native synthetic UAPI fixture and mocked ioctl."""
import importlib.util, json, pathlib, struct, subprocess, tempfile, zipfile
ROOT=pathlib.Path(__file__).resolve().parent
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('gpu_resume',ROOT/'e850-live-gpu-counters.py');data=load('data',ROOT/m.DATA);old=load('old',ROOT/data.PREV)
base=load('base',ROOT/'live-helpers/e850-platform-acceptance.py');promote=load('promote',ROOT/'live-helpers/e850-promote-platform-default.py')
assert m.sha((ROOT/m.DATA).read_bytes())==m.DATA_SHA and m.sha((ROOT/data.PREV).read_bytes())==data.PREV_SHA
assert m.sha((ROOT/'live-helpers/e850-promote-platform-default.py').read_bytes())==old.PROMOTE_SHA
earlier=old.prior(next((ROOT/'previous-closure').glob('*maintenance*.zip')).read_bytes());prior=data.previous((ROOT/data.RESULT).read_bytes(),earlier);latest=(ROOT/m.RESULT).read_bytes();k=m.previous(latest,prior);assert len(base.records(k))==1853
rejects=0
def reject(fn):
    global rejects
    try:fn()
    except RuntimeError:rejects+=1
    else:raise AssertionError('negative passed')
reject(lambda:m.previous(latest[:-1],prior));reject(lambda:m.previous(latest,prior+b'x'))
with tempfile.TemporaryDirectory() as d:
    src=pathlib.Path(d).resolve();p=src/m.UAPI;p.mkdir(parents=True);linux=src/'include/uapi/linux';linux.mkdir()
    (linux/'stddef.h').write_text('#include <linux/compiler_types.h>\n')
    (p/'mali_base_kernel.h').write_text('#include <linux/stddef.h>\n#define BASE_CONTEXT_SYSTEM_MONITOR_SUBMIT_DISABLED 2\n#define BASE_TIMEINFO_TIMESTAMP_FLAG 1\n#define BASE_TIMEINFO_CYCLE_COUNTER_FLAG 2\n#define BASE_TIMEINFO_MONOTONIC_FLAG 4\n')
    (p/'mali_kbase_ioctl.h').write_text('''struct kbase_ioctl_version_check { __u16 major, minor; };
struct kbase_ioctl_set_flags { __u32 create_flags; };
struct kbase_ioctl_get_gpuprops { __u64 buffer; __u32 size; __u32 flags; };
union kbase_ioctl_get_cpu_gpu_timeinfo { struct { __u32 request_flags; } in; struct { __u64 timestamp, cycle_counter, sec, nsec; } out; };
#define KBASE_IOCTL_VERSION_CHECK _IOWR(0x80,0,struct kbase_ioctl_version_check)
#define KBASE_IOCTL_SET_FLAGS _IOW(0x80,1,struct kbase_ioctl_set_flags)
#define KBASE_IOCTL_GET_GPUPROPS _IOW(0x80,3,struct kbase_ioctl_get_gpuprops)
#define KBASE_IOCTL_GET_CPU_GPU_TIMEINFO _IOWR(0x80,32,union kbase_ioctl_get_cpu_gpu_timeinfo)
''')
    try:data.compile_abi(src,'gcc','objcopy')
    except RuntimeError as e:assert 'linux/compiler_types.h' in str(e)
    else:raise AssertionError('old compiler failure not reproduced')
    notes=[];headers={str(f.relative_to(src)):f.read_bytes() for f in p.glob('*.h')}
    a=m.compile_abi(data,src,headers,notes.append,'gcc','objcopy',False);assert a['time_size']==32
    reject(lambda:m.compile_abi(data,src,headers,lambda s:None,'gcc','objcopy',True))
    reject(lambda:m.compile_abi(data,src,dict(headers,**{'include/uapi/linux/stddef.h':b'bad'}),lambda s:None,'gcc','objcopy',False))
    wrong=dict(headers);key=m.UAPI+'/mali_kbase_ioctl.h';wrong[key]=wrong[key].replace(b'_IOW(0x80,3,',b'_IOW(0x80,4,');reject(lambda:m.compile_abi(data,src,wrong,lambda s:None,'gcc','objcopy',False))
    with tempfile.TemporaryDirectory() as dd:
        w=pathlib.Path(dd).resolve();internal=w/'compiler_types.h';internal.write_text('')
        reject(lambda:m.dependencies(('x: '+str(linux/'stddef.h')).encode(),w,src));reject(lambda:m.dependencies(('x: '+str(internal)).encode(),w,src))
    subprocess.run(['git','init','-q',str(src)],check=True);subprocess.run(['git','-C',str(src),'add','.'],check=True);subprocess.run(['git','-C',str(src),'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture'],check=True)
    m.HEAD=subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD']).decode().strip();m.BASE_DIFF=m.sha(b'');assert m.source_headers(src,lambda s:None)==headers
    extra=p/'unexpected.h';extra.write_text('x');reject(lambda:m.source_headers(src,lambda s:None));extra.unlink();f=p/'mali_base_kernel.h';f.write_bytes(f.read_bytes()+b'\n');reject(lambda:m.source_headers(src,lambda s:None))
raw=struct.pack('<'+'Q'*len(data.KEYS),*(a[x] for x in data.KEYS));assert data.abi_values(raw)==a
with zipfile.ZipFile(next(ROOT.glob('e850-boot-core-*.zip'))) as z:plan=json.loads(z.read('installed-service/startup-plan.json'))
with zipfile.ZipFile(next((ROOT/'core-reference').glob('*autonomous-trial*.zip'))) as z:mf=json.loads(z.read('deployment-manifest.json'))
required=[v['name'] for v in plan['modules']]+['e850_tmu_init_read'];promote.BOOT=old.BOOT;promote.LAST=old.LAST;promote.KMSG_SHA=old.START_SHA
code=m.target(data,old,promote,base,plan['bootargs'],mf,required,{'abi':a});compile(code,'composed','exec');compile(data.CHILD,'child','exec')
assert code.index(b'Last actual device log prefix differs')<code.index(b'p=subprocess.Popen([sys.executable');assert b'LIVE_LAST=1852' in code and b'LIVE_SIZE=149564' in code and b'backup();print' not in code
assert b"for mode in ('gpu',):" in code and b"for mode in ('fb','gpu'):" not in code
ns={};exec(data.CHILD.split('\ntry:\n    mode=')[0],ns)
class OS:
    O_RDWR=2;O_CLOEXEC=0x80000
    def open(self,*args):return 42
    def close(self,fd):assert fd==42
ns['os']=OS();ns['devmatch']=lambda *a:None
class IO:
    def __init__(self):self.calls=[];self.i=0
    def ioctl(self,fd,cmd,buf,mut):
        self.calls.append(cmd);assert fd==42 and mut
        if cmd==a['version']:struct.pack_into('<HH',buf,0,11,40)
        elif cmd==a['set_flags']:assert struct.unpack('<I',buf)[0]==a['disabled']
        elif cmd==a['timeinfo']:
            assert struct.unpack_from('<I',buf)[0]==7;self.i+=1;struct.pack_into('<4Q',buf,0,self.i*100,self.i*200,100,self.i*1000000)
        else:raise AssertionError('unreviewed ioctl')
        return 0
ns['fcntl']=IO();ns['gpu'](a);assert ns['fcntl'].calls==[a['version'],a['set_flags'],a['timeinfo'],a['timeinfo']]
print('ACTUAL_1852_LOG_REPLAY_PASS; old raw UAPI failure reproduced; exported native synthetic UAPI compile/dependencies, Git fixture, GPU-only target and mock ioctl PASS; rejects='+str(rejects)+'; actual ARM64/WSL/target NOT_RUN')

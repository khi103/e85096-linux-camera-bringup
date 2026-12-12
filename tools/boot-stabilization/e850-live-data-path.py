#!/usr/bin/env python3
"""Same-boot framebuffer mmap and native GPU counter API, no jobs or module changes."""
import hashlib, io, json, os, re, shutil, struct, subprocess, sys, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PREV='e850-live-device-check.py'
PREV_SHA='f82e77652361a8899154b84e66700d4e075d43393535b9bfdac747dc24c2ea7a'
RESULT='e850-live-device-check-20261212-190646-506196.zip'
RESULT_SHA='ddf2007a0fe7994bf164b27a662d3802ada3b0118bb1912de72b03239065737b'
KMSG_SHA='95d007ddc27c394f61ea70fe04a7a197cbca88537f9e5821ea063cc616e0d360'
SIZE=149523; LAST=1851
BASE=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4'
CFG_SHA='ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777'
CORE_SHA='b5ab95b8a5be4df1824c1f48848ed2f1ce3b1c0b85435465d9de6196e1e2bd1a'
HDR_SHA='1fda4bf57c7fdcf4fc28332d8b44dd1981d0f16022f06d8690a1b8ed9bfba8fa'
DPU='drivers/video/fbdev/exynos/dpu30/'
FB_CORE_SHA='8809c25f5e17360ac8b06ee01b8e2059bedd2dcea038a9cef98adefc19a5552d'
FB_DSI_SHA='0b509a83a77b41562eca16c25f0e79d10a959e655ad7dc5ba817b049c7bdae7f'

def need(v,msg):
    if not v:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,limit=64*1024*1024):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b
def load(p,h):
    raw=checked(p,h);m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m

def previous(raw,old):
    need(sha(raw)==RESULT_SHA,'Prior result ZIP differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and len(z.namelist())==3 and set(z.namelist())=={'device-results.json','kernel.kmsg','session.log'},'Previous ZIP contract')
        k=z.read('kernel.kmsg');r=json.loads(z.read('device-results.json'));s=z.read('session.log').decode()
    need(len(k)==SIZE and sha(k)==KMSG_SHA and k.startswith(old),'Prior kmsg identity/prefix')
    need([int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k)]==list(range(LAST+1)),'Prior kmsg gap')
    need(r['gpu']['status']=='GPU_PROPERTY_IOCTL_PASS' and r['gpu']['bytes']==723 and r['gpu']['gpu_job']=='NOT_RUN' and r['fb']=={'reason':'Framebuffer read length','status':'BLOCKED'} and r['network']['status']=='BLOCKED' and 'LIVE_DEVICE_CHECK_HOST_VERIFIED' in s and 'LIVE_DEVICE_CHECK_COMPLETE;' in s,'Previous result contract')
    return k

def fb_source(core,dsi,cfg):
    need(sha(core)==FB_CORE_SHA and sha(dsi)==FB_DSI_SHA,'DPU source differs from actual archive')
    need(re.search(rb'static ssize_t decon_fb_read\([^{}]+\)\s*\{\s*return 0;\s*\}',core) and re.search(rb'\.fb_mmap\s*=\s*decon_mmap',core) and b'fbi->fix.smem_len = size;' in core and b'ret = dma_buf_mmap(win->dma_buf_data[0].dma_buf, vma, 0);' in dsi and b'# CONFIG_FB_TEST is not set\n' in cfg,'DPU mmap/read contract differs')
    return {'core_sha256':sha(core),'dsi_sha256':sha(dsi),'map':'DMA_BUF_MMAP_OFFSET_ZERO','read_stub':True}

ABI_C=r'''
#include <stddef.h>
#include <linux/types.h>
#include <linux/ioctl.h>
#include "mali_base_kernel.h"
#include "mali_kbase_ioctl.h"
#define SZ(T,F) sizeof(((T *)0)->F)
#define O(T,F) offsetof(T,F)
#define V struct kbase_ioctl_version_check
#define F struct kbase_ioctl_set_flags
#define T union kbase_ioctl_get_cpu_gpu_timeinfo
__attribute__((section(".e850_abi"),used,aligned(8)))
const unsigned long long data[] = {
 KBASE_IOCTL_VERSION_CHECK, sizeof(V), O(V,major), SZ(V,major), O(V,minor), SZ(V,minor),
 KBASE_IOCTL_SET_FLAGS, sizeof(F), O(F,create_flags), SZ(F,create_flags), BASE_CONTEXT_SYSTEM_MONITOR_SUBMIT_DISABLED,
 KBASE_IOCTL_GET_CPU_GPU_TIMEINFO, sizeof(T), O(T,in.request_flags), SZ(T,in.request_flags),
 BASE_TIMEINFO_TIMESTAMP_FLAG, BASE_TIMEINFO_CYCLE_COUNTER_FLAG, BASE_TIMEINFO_MONOTONIC_FLAG,
 O(T,out.timestamp), SZ(T,out.timestamp), O(T,out.cycle_counter), SZ(T,out.cycle_counter),
 O(T,out.sec), SZ(T,out.sec), O(T,out.nsec), SZ(T,out.nsec)
};
'''
KEYS='version version_size major_off major_size minor_off minor_size set_flags flags_size create_off create_size disabled timeinfo time_size request_off request_size timestamp_flag cycle_flag mono_flag timestamp_off timestamp_size cycle_off cycle_size sec_off sec_size nsec_off nsec_size'.split()

def abi_values(raw):
    need(len(raw)==8*len(KEYS),'ABI section length differs');a=dict(zip(KEYS,struct.unpack('<'+'Q'*len(KEYS),raw)))
    for cmd,size,direction in [('version','version_size',3),('set_flags','flags_size',1),('timeinfo','time_size',3)]:
        v=a[cmd];n=a[size];need(0<n<=256 and (v>>30)==direction and ((v>>16)&0x3fff)==n and ((v>>8)&255)==0x80,'Unexpected ioctl encoding '+cmd)
    need(len({a[x] for x in ('version','set_flags','timeinfo')})==3,'Duplicate ioctl')
    need(a['version_size']==4 and (a['major_off'],a['major_size'],a['minor_off'],a['minor_size'])==(0,2,2,2),'Version struct layout')
    need((a['flags_size'],a['create_off'],a['create_size'])==(4,0,4) and 0<a['disabled']<2**32 and a['disabled']&(a['disabled']-1)==0,'Disabled-context flag/layout')
    need(a['request_size']==4 and a['request_off']+4<=a['time_size'],'Timeinfo request layout')
    flags=[a[k] for k in ('timestamp_flag','cycle_flag','mono_flag')];need(len(set(flags))==3 and all(0<x<2**32 and x&(x-1)==0 for x in flags),'Timeinfo flags')
    spans=[]
    for k in ('timestamp','cycle','sec','nsec'):
        off,size=a[k+'_off'],a[k+'_size'];need(size in (4,8) and off%size==0 and off+size<=a['time_size'],'Timeinfo output layout '+k);spans.append(set(range(off,off+size)))
    need(sum(map(len,spans))==len(set.union(*spans)),'Overlapping outputs');return a

def compile_abi(src,compiler='aarch64-linux-gnu-gcc',objcopy='aarch64-linux-gnu-objcopy'):
    root=src/'include/uapi/gpu/arm/b_r38p1'
    with tempfile.TemporaryDirectory(prefix='e850-gpu-time-uapi-') as d:
        w=Path(d);c=w/'abi.c';c.write_text(ABI_C);obj=w/'abi.o';raw=w/'abi.bin'
        for cmd in ([compiler,'-std=gnu11','-O0','-fno-lto','-DMALI_USE_CSF=0','-I'+str(root),'-I'+str(src/'include/uapi'),'-c',str(c),'-o',str(obj)],[objcopy,'--dump-section','.e850_abi='+str(raw),str(obj)]):
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=30);need(p.returncode==0,'GPU UAPI compile/extract blocked: '+p.stderr[-2000:])
        return abi_values(raw.read_bytes())

def gpu_source(src,cfg):
    core=checked(src/'drivers/gpu/arm/b_r38p1/mali_kbase_core_linux.c',CORE_SHA)
    header=checked(src/'include/uapi/gpu/arm/b_r38p1/mali_kbase_ioctl.h',HDR_SHA)
    need(all(x in cfg for x in (b'CONFIG_MALI_BIFROST_R38P1=y\n',b'# CONFIG_MALI_CSF_SUPPORT is not set\n',b'# CONFIG_MALI_NO_MALI is not set\n')),'GPU config differs')
    need(all(x in core for x in (b'version->major = BASE_UK_VERSION_MAJOR;',b'version->minor = BASE_UK_VERSION_MINOR;',b'kbase_file_set_api_version(kfile, version->major, version->minor)',b'kbase_file_create_kctx(kfile, flags->create_flags)',b'BASE_CONTEXT_SYSTEM_MONITOR_SUBMIT_DISABLED',b'case KBASE_IOCTL_GET_CPU_GPU_TIMEINFO:',b'kbase_backend_get_gpu_time(kctx->kbdev,',b'kbase_pm_context_active(kctx->kbdev);',b'kbase_pm_context_idle(kctx->kbdev);')),'GPU counter source contract')
    a=compile_abi(src);return {'abi':a,'core_sha256':sha(core),'header_sha256':sha(header)}

CHILD=r'''
import ctypes,fcntl,hashlib,json,mmap,os,struct,sys,time
from pathlib import Path

def need(v,m):
    if not v:raise RuntimeError(m)
def devmatch(p,sysdev):
    st=os.stat(p);need(Path(p).is_char_device() and Path(sysdev).read_text().strip()==f'{os.major(st.st_rdev)}:{os.minor(st.st_rdev)}','Char device mismatch')
class Fix(ctypes.Structure):
    _fields_=[('id',ctypes.c_char*16),('smem_start',ctypes.c_ulong),('smem_len',ctypes.c_uint32),('type',ctypes.c_uint32),('type_aux',ctypes.c_uint32),('visual',ctypes.c_uint32),('xpanstep',ctypes.c_uint16),('ypanstep',ctypes.c_uint16),('ywrapstep',ctypes.c_uint16),('line_length',ctypes.c_uint32),('mmio_start',ctypes.c_ulong),('mmio_len',ctypes.c_uint32),('accel',ctypes.c_uint32),('capabilities',ctypes.c_uint16),('reserved',ctypes.c_uint16*2)]
def fb():
    devmatch('/dev/fb0','/sys/class/graphics/fb0/dev');need(ctypes.sizeof(Fix)==80 and Fix.line_length.offset==48,'Native fb_fix_screeninfo ABI differs')
    fd=os.open('/dev/fb0',os.O_RDONLY|os.O_CLOEXEC)
    try:
        b=bytearray(160);fcntl.ioctl(fd,0x4600,b,True);x,y,xv,yv,xoff,yoff,bpp=struct.unpack_from('<7I',b)
        f=bytearray(ctypes.sizeof(Fix));fcntl.ioctl(fd,0x4602,f,True);fix=Fix.from_buffer_copy(f)
        need((x,y,bpp)==(1920,1080,32) and x<=xv<=4096 and y<=yv<=4096 and xoff+x<=xv and yoff+y<=yv,'Mode differs')
        need(fix.type==0 and fix.visual==2 and xv*4<=fix.line_length<=16384 and fix.line_length*yv<=fix.smem_len<=32*1024*1024,'Framebuffer allocation/stride differs')
        off=yoff*fix.line_length+xoff*4;need(off+4096<=fix.smem_len,'Visible sample outside allocation')
        # Driver maps dma_buf offset zero; no nonzero mmap offset, no physical address access.
        with mmap.mmap(fd,fix.smem_len,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ,offset=0) as mm:
            raw=mm[off:off+4096];need(len(raw)==4096,'Mapped read length')
        print(json.dumps({'status':'FRAMEBUFFER_MMAP_READ_PASS','mode':[x,y,xv,yv,bpp],'offset':[xoff,yoff],'stride':fix.line_length,'allocation':fix.smem_len,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'all_zero':not any(raw),'physical_hdmi':'NOT_RUN'}),flush=True)
    finally:os.close(fd)
def gpu(a):
    devmatch('/dev/mali0','/sys/class/misc/mali0/dev');fd=os.open('/dev/mali0',os.O_RDWR|os.O_CLOEXEC)
    def put(buf,k,v):
        off=a[k+'_off'];size=a[k+'_size'];buf[off:off+size]=v.to_bytes(size,'little')
    def get(buf,k):
        off=a[k+'_off'];return int.from_bytes(buf[off:off+a[k+'_size']],'little')
    def io(cmd,buf):
        rc=fcntl.ioctl(fd,a[cmd],buf,True);need(rc==0,'GPU ioctl '+cmd+' rc='+str(rc))
    try:
        # Exact reviewed handshake returns kernel version on nonmatching major.
        version=bytearray(a['version_size']);io('version',version);major,minor=get(version,'major'),get(version,'minor');need(0<major<4096 and minor<4096,'Unexpected negotiated version')
        flags=bytearray(a['flags_size']);put(flags,'create',a['disabled']);io('set_flags',flags)
        samples=[]
        for i in range(2):
            data=bytearray(a['time_size']);put(data,'request',a['timestamp_flag']|a['cycle_flag']|a['mono_flag']);io('timeinfo',data)
            s={k:get(data,k) for k in ('timestamp','cycle','sec','nsec')};need(s['nsec']<10**9 and s['sec']>0,'Invalid timeinfo');samples.append(s)
            if i==0:time.sleep(.05)
        t=[s['sec']*10**9+s['nsec'] for s in samples];need(t[1]>t[0],'Nonadvancing monotonic CPU time')
        need(any(s['timestamp'] or s['cycle'] for s in samples),'No hardware counter value returned')
        print(json.dumps({'status':'GPU_TIMEINFO_IOCTL_PASS','version':[major,minor],'samples':samples,'timestamp_advances':samples[1]['timestamp']>samples[0]['timestamp'],'context':'SYSTEM_MONITOR_SUBMIT_DISABLED','gpu_job':'NOT_RUN'}),flush=True)
    finally:os.close(fd)
try:
    mode=sys.argv[1];a=json.loads(sys.argv[2]);need(mode in ('fb','gpu'),'Unknown mode')
    if mode=='fb':fb()
    else:gpu(a['abi'])
except (OSError,RuntimeError,ValueError,OverflowError) as e:
    print(json.dumps({'status':'BLOCKED','reason':str(e)}),flush=True)
'''
TAIL=r'''
rc=1;mon=None;results={}
try:
    need(len(sys.argv)==1,'Unexpected target args');state();mon=Monitor();mon.drain()
    need(mon.last>=LIVE_LAST and hashlib.sha256(log.read_bytes()[:LIVE_SIZE]).hexdigest()==LIVE_SHA,'Last actual device log prefix differs')
    child=STAGE/'data-path.py';compile(CHILD,'data-path child','exec');child.write_text(CHILD)
    for mode in ('fb','gpu'):
        mon.drain();state();mon.drain()
        if not GPU.get(mode):
            results[mode]={'status':'BLOCKED','reason':'Actual source/UAPI contract not established'};continue
        outfile=STAGE/(mode+'.json')
        with outfile.open('xb') as f:
            p=subprocess.Popen([sys.executable,'-I',str(child),mode,json.dumps(GPU[mode])],stdout=f,stderr=subprocess.STDOUT)
            deadline=time.monotonic()+15
            while p.poll() is None:
                mon.drain();temps();need(time.monotonic()<deadline,'Device request timeout; child '+str(p.pid)+' retained; no force kill/retry');time.sleep(.1)
        mon.drain();state();mon.drain();need(p.returncode==0 and outfile.stat().st_size<16384,'Worker failed/oversized '+mode);results[mode]=json.loads(outfile.read_text());print('DATA_PATH_RESULT',mode,json.dumps(results[mode],sort_keys=True),flush=True)
    print('LIVE_DATA_PATH_COMPLETE; no jobs, writes, module or boot changes',flush=True);rc=0
except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True)
finally:
    if mon:mon.close()
    if log.is_file():print('LIVE_KMSG',log.stat().st_size,hashlib.sha256(log.read_bytes()).hexdigest(),flush=True)
    print('LIVE_RESULTS',json.dumps(results,sort_keys=True),flush=True)
sys.exit(rc)
'''

def target(old,promote,base,expected,mf,required,contracts):
    old.LIVE_LAST=LAST;old.LIVE_SIZE=SIZE;old.LIVE_SHA=KMSG_SHA;old.CHILD=CHILD;old.TAIL=TAIL
    code=old.target(promote,base,expected,mf,required,contracts);need(b'LIVE_LAST=1851' in code and b'Last actual device log prefix differs' in code and b'LIVE_DATA_PATH_COMPLETE' in code,'Composed target contract');return code

def session(result,log):
    old=load(P/PREV,PREV_SHA);baseline=old.prior(old.checked(P/old.MAINT,old.MAINT_SHA));prefix=previous(checked(P/RESULT,RESULT_SHA),baseline)
    promote=load(P/old.PROMOTE,old.PROMOTE_SHA);ins,x,mf,new=promote.context();base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    promote.BOOT=old.BOOT;promote.LAST=old.LAST;promote.KMSG_SHA=old.START_SHA
    contracts={};src=(BASE/'vendor-src').resolve(strict=True);cfg=checked(BASE/'build/.config',CFG_SHA)
    for n,fn in [('fb',lambda:fb_source(checked(src/DPU/'decon_core.c',FB_CORE_SHA),checked(src/DPU/'decon_dsi.c',FB_DSI_SHA),cfg)),('gpu',lambda:gpu_source(src,cfg))]:
        try:contracts[n]=fn();a.note('SOURCE_CONTRACT '+n+' '+json.dumps(contracts[n],sort_keys=True))
        except Exception as ex:a.note('SOURCE_CONTRACT_BLOCKED '+n+' '+str(ex))
    need(contracts,'Both source contracts blocked; no device action')
    code=target(old,promote,base,expected,mf,required,contracts)
    m.approve('Confirm live ACM, independent FTDI recovery, cooling and idle display/GPU. Read-only framebuffer mapping and, if UAPI verified, native submit-disabled GPU context/counter query (may power GPU briefly); no job, register write, reboot or module load. If safe recovery unavailable do not approve.','LIVE-DATA-PATH')
    stage='/run/'+result.name;t=ins.run_code(e,q,r15,stage,code,timeout=150)
    rows=re.findall(r'(?m)^LIVE_KMSG (\d+) ([0-9a-f]{64})\s*$',t)
    if len(rows)==1:
        raw=promote.read_file(e,q,stage+'/kernel.kmsg',result/'kernel.kmsg',int(rows[0][0]),rows[0][1]);need(raw.startswith(prefix),'Latest actual prefix differs');base.records(raw)
    matches=re.findall(r'(?m)^LIVE_RESULTS (.+)$',t)
    if len(matches)==1:(result/'device-results.json').write_text(json.dumps(json.loads(matches[0]),indent=2,sort_keys=True)+'\n')
    ins.assert_rc(t,'LIVE_DATA_PATH_COMPLETE;');need(len(rows)==len(matches)==1,'Missing results');a.note('LIVE_DATA_PATH_HOST_VERIFIED')

def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no arguments');result=P/('e850-live-data-path-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve board, no retry';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(result.iterdir()):
            if f.is_file():z.write(f,f.name)
    with zipfile.ZipFile(out) as z:need(z.testzip() is None,'Result CRC failure')
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':sys.exit(main())

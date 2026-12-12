#!/usr/bin/env python3
"""Bounded same-boot device API checks; no reboot, module load or persistent writes."""
import hashlib, io, json, os, re, subprocess, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PROMOTE='e850-promote-platform-default.py'; PROMOTE_SHA='dfa517b63ab6dd92c4ad1bab67f2be1363aba9884572ed700dcc2c3eb1884adc'
MAINT='e850-maintenance-20261212-023014-566090.zip'; MAINT_SHA='1d18e9834b4ad1c8263b892c8c6892ed5c9d9c88f72c0f52b4184cb8894bc758'
LIVE_SHA='15fa2624125f9cff63f2d2ddb75778a587f725dc5f80257d1376b93dcb963dd0'; LIVE_SIZE=149482; LIVE_LAST=1850
BOOT='a14592ab-421e-426a-8aa9-3a5a73070e1f'; LAST=1828; START_SHA='3700c6fb58ee0fd68cf452eec052326be96bd93d1d53908729ab89564f7f4be5'
CORE_SHA='b5ab95b8a5be4df1824c1f48848ed2f1ce3b1c0b85435465d9de6196e1e2bd1a'
BASE=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<64*1024*1024,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b

def prior(raw):
    need(sha(raw)==MAINT_SHA,'Maintenance archive differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'Maintenance CRC');k=z.read('kernel.kmsg');need(len(k)==LIVE_SIZE and sha(k)==LIVE_SHA,'Maintenance log differs');return k

def gpu_contract(src):
    # Exact reviewed implementation has a two-stage GET_GPUPROPS size/copy API
    # before context setup. No context flags, job submission, or register access.
    core=checked(src/'drivers/gpu/arm/b_r38p1/mali_kbase_core_linux.c',CORE_SHA)
    need(b'if (get_props->size == 0)' in core and b'copy_to_user(u64_to_user_ptr(get_props->buffer)' in core,'GPU property implementation differs')
    root=src/'include/uapi/gpu/arm/b_r38p1';need(root.is_dir() and root.resolve()==root,'GPU UAPI directory missing/redirected')
    hdr=root/'mali_kbase_ioctl.h';need(hdr.is_file() and not hdr.is_symlink() and hdr.stat().st_size<512000,'Missing UAPI header')
    raw=hdr.read_bytes();s=re.sub(r'/\*.*?\*/|//[^\n]*',' ',raw.decode(),flags=re.S).replace('\\\n',' ')
    types=re.findall(r'(?m)^\s*#\s*define\s+KBASE_IOCTL_TYPE\s+(0x[0-9a-fA-F]+|\d+)\s*$',s)
    nums=re.findall(r'(?m)^\s*#\s*define\s+KBASE_IOCTL_GET_GPUPROPS\s+_IOW\(\s*KBASE_IOCTL_TYPE\s*,\s*(\d+)\s*,\s*struct\s+kbase_ioctl_get_gpuprops\s*\)\s*$',s)
    structs=re.findall(r'struct\s+kbase_ioctl_get_gpuprops\s*\{([^}]*)\}\s*;',s)
    need(len(types)==len(nums)==len(structs)==1,'UAPI macro/structure not established')
    need(re.fullmatch(r'\s*__u64\s+buffer\s*;\s*__u32\s+size\s*;\s*__u32\s+flags\s*;\s*',structs[0]) is not None,'UAPI property layout differs')
    ty=int(types[0],0);nr=int(nums[0]);need(ty==0x80 and nr==3,'Unexpected ioctl type/number')
    return {'ioctl':(1<<30)|(16<<16)|(ty<<8)|nr,'header_sha256':sha(raw),'core_sha256':sha(core)}

CHILD=r'''
import ctypes, fcntl, hashlib, ipaddress, json, os, re, shutil, struct, subprocess, sys
from pathlib import Path

def need(v,m):
    if not v:raise RuntimeError(m)
def read(p):return Path(p).read_text().strip()
def devmatch(path,sysdev):
    st=os.stat(path);need(Path(path).is_char_device(),'Not a char device');need(read(sysdev)==f'{os.major(st.st_rdev)}:{os.minor(st.st_rdev)}','Char device identity mismatch')
def gpu():
    cmd=int(sys.argv[2]);need(cmd==0x40108003,'Unexpected ioctl')
    devmatch('/dev/mali0','/sys/class/misc/mali0/dev')
    fd=os.open('/dev/mali0',os.O_RDWR|os.O_CLOEXEC)
    try:
        libc=ctypes.CDLL(None,use_errno=True);libc.ioctl.argtypes=[ctypes.c_int,ctypes.c_ulong,ctypes.c_void_p];libc.ioctl.restype=ctypes.c_int
        class Args(ctypes.Structure):_fields_=[('buffer',ctypes.c_uint64),('size',ctypes.c_uint32),('flags',ctypes.c_uint32)]
        need(ctypes.sizeof(Args)==16,'ABI struct size');a=Args(0,0,0);n=libc.ioctl(fd,cmd,ctypes.byref(a));need(0<n<=65536,'GPU size query rc='+str(n)+' errno='+str(ctypes.get_errno()))
        b=ctypes.create_string_buffer(n);a=Args(ctypes.addressof(b),n,0);rc=libc.ioctl(fd,cmd,ctypes.byref(a));need(rc==n,'GPU property copy rc='+str(rc)+' errno='+str(ctypes.get_errno()));raw=b.raw;need(any(raw),'All-zero GPU property buffer');print(json.dumps({'bytes':n,'sha256':hashlib.sha256(raw).hexdigest(),'status':'GPU_PROPERTY_IOCTL_PASS','gpu_job':'NOT_RUN'}),flush=True)
    finally:os.close(fd)
def fb():
    devmatch('/dev/fb0','/sys/class/graphics/fb0/dev');fd=os.open('/dev/fb0',os.O_RDONLY|os.O_CLOEXEC)
    try:
        b=bytearray(160);fcntl.ioctl(fd,0x4600,b,True);x,y,xv,yv,xoff,yoff,bpp=struct.unpack_from('<7I',b);need((x,y,bpp)==(1920,1080,32) and xv>=x and yv>=y and xoff+x<=xv and yoff+y<=yv,'Framebuffer mode differs')
        raw=os.pread(fd,4096,0);need(len(raw)==4096,'Framebuffer read length');print(json.dumps({'status':'FRAMEBUFFER_READ_PASS','mode':[x,y,xv,yv,bpp],'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'physical_hdmi':'NOT_RUN'}),flush=True)
    finally:os.close(fd)
def network():
    if not shutil.which('ip') or not shutil.which('ping'):print(json.dumps({'status':'BLOCKED','reason':'ip/ping absent'}));return
    r=subprocess.run(['ip','-j','-4','route','show','default'],capture_output=True,text=True,timeout=5,check=True);rs=json.loads(r.stdout);pairs={(x.get('dev'),x.get('gateway')) for x in rs if x.get('dev') and x.get('gateway')};
    if len(pairs)!=1:print(json.dumps({'status':'BLOCKED','reason':'No unique existing IPv4 default gateway; no route changes'}));return
    dev,gw=next(iter(pairs));need(re.fullmatch(r'[A-Za-z0-9_.-]{1,15}',dev) is not None and dev!='lo','Unexpected interface');addr=ipaddress.IPv4Address(gw);need(not (addr.is_multicast or addr.is_unspecified or addr.is_loopback),'Invalid gateway');p=Path('/sys/class/net')/dev;need(p.is_dir(),'Interface absent')
    r=subprocess.run(['ping','-n','-I',dev,'-c','1','-W','2',str(addr)],capture_output=True,text=True,timeout=5);print(json.dumps({'status':'EXISTING_GATEWAY_PING_PASS' if r.returncode==0 else 'NO_GATEWAY_REPLY','interface':dev,'gateway':str(addr),'rc':r.returncode,'driver':(p/'device/driver').resolve().name if (p/'device/driver').is_symlink() else None}),flush=True)
try:
    {'gpu':gpu,'fb':fb,'network':network}[sys.argv[1]]()
except (OSError,RuntimeError,subprocess.SubprocessError,ValueError) as e:
    print(json.dumps({'status':'BLOCKED','reason':str(e)}),flush=True)
'''
TAIL=r'''
rc=1;mon=None;results={}
try:
    need(len(sys.argv)==1,'Unexpected target arguments');state();mon=Monitor();mon.drain()
    need(mon.last>=LIVE_LAST and hashlib.sha256(log.read_bytes()[:LIVE_SIZE]).hexdigest()==LIVE_SHA,'Latest actual maintenance prefix differs; no device tests')
    child=STAGE/'device-check.py';child.write_text(CHILD);compile(CHILD,'device worker','exec')
    for mode in ('gpu','fb','network'):
        mon.drain();state();mon.drain()
        if mode=='gpu' and not GPU:
            results[mode]={'status':'BLOCKED','reason':'Actual UAPI source contract not established'};continue
        outfile=STAGE/(mode+'.json')
        with outfile.open('xb') as f:
            p=subprocess.Popen([sys.executable,'-I',str(child),mode,str(GPU.get('ioctl',0))],stdout=f,stderr=subprocess.STDOUT)
            deadline=time.monotonic()+15
            while p.poll() is None:
                mon.drain();temps()
                need(time.monotonic()<deadline,'Device request timeout; child '+str(p.pid)+' left for diagnosis; no force kill/retry')
                time.sleep(.1)
        mon.drain();state();mon.drain();need(p.returncode==0,'Device worker unexpected rc '+str(p.returncode));need(outfile.stat().st_size<16384,'Device output bound');results[mode]=json.loads(outfile.read_text());print('DEVICE_RESULT',mode,json.dumps(results[mode],sort_keys=True),flush=True)
    results['gpu_userspace_tools']={n:bool(shutil.which(n)) for n in ('eglinfo','glmark2-es2','clinfo','vulkaninfo')}
    results['gpu_userspace_libraries']=[str(p) for root in ('/usr/lib/aarch64-linux-gnu','/usr/local/lib','/vendor/lib64') for pat in ('libMali.so*','libEGL.so*','libGLESv2.so*','libOpenCL.so*') for p in P(root).glob(pat)][:40]
    print('LIVE_DEVICE_CHECK_COMPLETE; independent BLOCKED results retained; no module or boot changes',flush=True);rc=0
except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True)
finally:
    if mon:mon.close()
    if log.is_file():print('LIVE_KMSG',log.stat().st_size,hashlib.sha256(log.read_bytes()).hexdigest(),flush=True)
    print('LIVE_RESULTS',json.dumps(results,sort_keys=True),flush=True)
sys.exit(rc)
'''
def target(promote,base,expected,mf,required,gpu):
    s=promote.guard_source(base,expected,mf,required,BOOT,False).decode();a='\nstate()\nif AFTER:';need(s.count(a)==1 and s.endswith("backup();print('DEFAULT_GUARD_PASS',flush=True)\n"),'Guard boundary differs');s=s.split(a,1)[0]+'\n'
    s+='\n'+''.join(k+'='+repr(v)+'\n' for k,v in dict(GPU=gpu,LIVE_LAST=LIVE_LAST,LIVE_SIZE=LIVE_SIZE,LIVE_SHA=LIVE_SHA,CHILD=CHILD).items())+TAIL;compile(s,'live device target','exec');compile(CHILD,'device child','exec');return s.encode()
def session(result,log):
    old=prior(checked(P/MAINT,MAINT_SHA));promote=types.ModuleType('promote');promote.__file__=str(P/PROMOTE);exec(compile(checked(P/PROMOTE,PROMOTE_SHA),promote.__file__,'exec'),promote.__dict__)
    ins,x,mf,new=promote.context();base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    promote.BOOT=BOOT;promote.LAST=LAST;promote.KMSG_SHA=START_SHA
    gpu={}
    try:
        cfg=checked(BASE/'build/.config','ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777');need(b'CONFIG_MALI_BIFROST_R38P1=y\n' in cfg and b'# CONFIG_MALI_CSF_SUPPORT is not set\n' in cfg,'GPU config differs');gpu=gpu_contract((BASE/'vendor-src').resolve(strict=True));a.note('GPU_UAPI '+json.dumps(gpu,sort_keys=True))
    except Exception as ex:a.note('GPU_UAPI_BLOCKED '+str(ex))
    src=target(promote,base,expected,mf,required,gpu);m.approve('Confirm live ACM/FTDI, cooling and no camera/GPU app. Bounded device property, framebuffer read and existing gateway checks only; no reboot/load/role change.','LIVE-DEVICES')
    stage='/run/'+result.name;t=ins.run_code(e,q,r15,stage,src,timeout=150)
    rows=re.findall(r'(?m)^LIVE_KMSG (\d+) ([0-9a-f]{64})\s*$',t)
    if len(rows)==1:
        raw=promote.read_file(e,q,stage+'/kernel.kmsg',result/'kernel.kmsg',int(rows[0][0]),rows[0][1]);need(raw.startswith(old),'Latest log prefix differs');base.records(raw)
    ins.assert_rc(t,'LIVE_DEVICE_CHECK_COMPLETE;');need(len(rows)==1,'No kernel evidence')
    matches=re.findall(r'(?m)^LIVE_RESULTS (.+)$',t);need(len(matches)==1,'Missing device results');(result/'device-results.json').write_text(json.dumps(json.loads(matches[0]),indent=2,sort_keys=True)+'\n');a.note('LIVE_DEVICE_CHECK_HOST_VERIFIED')
def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no arguments');result=P/('e850-live-device-check-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve live board, no retry';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(result.iterdir()):
            if f.is_file():z.write(f,f.name)
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':sys.exit(main())

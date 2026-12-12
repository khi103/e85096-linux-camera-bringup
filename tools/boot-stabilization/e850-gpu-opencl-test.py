#!/usr/bin/env python3
"""Same-boot private Mali acceptance. --check is static ELF only; --run requires
independent hardware recovery and explicit approval before any vendor code runs.
No global installation, driver load, reboot, retry or clock/voltage changes.
"""
import hashlib, io, json, os, re, sys, time, types, zipfile, struct
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PREV='e850-gpu-resolve-drm.py'; PREV_SHA='b0158902d94a39a388229b0d652839ed250a48c89cb2a3250471246660ae15db'
EVID='e850-gpu-resolve-drm-20261212-235345-d65e10.zip'; EVID_ID=[251998,'a179225e0e50906a33ae18ac21fb5fe34579e3f17b33654923561174f5e9106e']
DRM_ID=[133896,'2d9d3c8d24be2cabf6ff8af026928ffc6b1f7782d4b8f19f859f6a0918a40ab3']
KMSG_ID=[150972,'f298d8a36e86a2105cd5a6ada6ccf6801bacad7d8a7b83c55b98348a26480926']
PREFIX='e850-gpu-opencl-'
N=256

def need(v,m):
    if not v:raise RuntimeError(m)
def ident(b):return [len(b),hashlib.sha256(b).hexdigest()]
def actual(raw,old,drm):
    need(ident(raw)==EVID_ID,'Actual DRM result identity differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and set(z.namelist())=={'check-kernel.kmsg','gpu-drm-stage.json','install-kernel.kmsg','session.log','static-drm.json','transfer.log'} and len(z.namelist())==6,'Actual DRM ZIP inventory/CRC')
        static=json.loads(z.read('static-drm.json'));r=json.loads(z.read('gpu-drm-stage.json'));k=z.read('install-kernel.kmsg');t=z.read('session.log').decode(errors='replace');tx=z.read('transfer.log').decode()
        need(k==z.read('check-kernel.kmsg')==old and ident(k)==KMSG_ID and drm.records(k)==list(range(1885)),'Actual kernel log differs')
    need(static['package_identity']==drm.DEB_ID and static['identity']==DRM_ID and static['drm_soname']==[drm.LINK] and len(set(static['matched_drm_imports']))==18 and not static['unresolved_weak_drm_imports'],'DRM static proof differs')
    need(r['destination']==drm.DEST and r['identity']==DRM_ID and r['link']==drm.DRM and r['private_search_path']==drm.DEST+':/opt/e850-gpu-r38p0' and r['gpu_job']==r['symbol_resolution']=='NOT_RUN','DRM stage result differs')
    need(r['global_cache']['glibc']=='glibc 2.36' and r['global_cache']['missing_direct_names']==[drm.LINK],'Native cache evidence differs')
    for marker in ('GPU_DRM_PREFLIGHT_PASS','GPU_DRM_PRIVATE_DEPENDENCY_READY_NOT_EXECUTED','[HOST] GPU_DRM_PRIVATE_DEPENDENCY_HOST_VERIFIED; no GPU job'):need(t.splitlines().count(marker)==1,'Actual phase marker differs '+marker)
    need(t.splitlines().count('AUTONOMOUS_RC=0')==2 and not re.search(r'(?m)^(?:\[HOST\] )?STOP:',t) and 'R2BUNDLE 37775/37775' in tx and 'GPU_DRM_TMPFS_TRANSFER_PASS' in tx,'DRM transfer or RC differs')
    return k,r

# Read ELF metadata only. No ldd, ld.so, dlopen or untrusted executable in --check.
# ELF64 section layouts and GNU version tables; fail closed on unsupported layout.
ELF=r'''
import struct

def elfmeta(path,machine=183):
    path=P(path);need(path.is_file() and 64<=path.stat().st_size<=64*1024*1024,'ELF size/path '+str(path));b=path.read_bytes()
    need(b[:6]==b'\x7fELF\x02\x01' and b[6]==1,'ELF64 LE required '+str(path))
    h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);need(h[1]==3 and h[2]==machine,'Unexpected shared object architecture '+str(path));off,esz,num=h[6],h[11],h[12]
    need(esz==64 and 0<num<=4096 and off+esz*num<=len(b),'Unsupported section table '+str(path))
    sh=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*esz) for i in range(num)]
    def sect(s):
        o,n=s[4:6];need(o+n<=len(b),'Section outside ELF');return b[o:o+n]
    def string(s,i):
        need(0<=i<len(s),'Bad ELF string offset');j=s.find(b'\0',i);need(j>=i and j-i<=1024,'Bad ELF string');return s[i:j].decode('ascii')
    def strings(s):
        need(s[6]<num and sh[s[6]][1]==3,'Bad ELF string section');return sect(sh[s[6]])
    dyn=[s for s in sh if s[1]==6];need(len(dyn)==1,'Dynamic section missing/duplicate');s=dyn[0];raw=sect(s);st=strings(s);need(len(raw)%16==0 and len(raw)<=1024*1024,'Bad dynamic table')
    ds={};terminated=False
    for tag,val in struct.iter_unpack('<qQ',raw):
        if tag==0:terminated=True;break
        if tag in (1,14,15,29):ds.setdefault(tag,[]).append(string(st,val))
    need(terminated and len(ds.get(14,[]))<=1,'Invalid SONAME/dynamic table')
    names=ds.get(1,[])+ds.get(14,[]);need(all(re.fullmatch(r'[A-Za-z0-9_.+\-]+',n) for n in names),'Unsafe dynamic name');need(not ds.get(15) and not ds.get(29),'RPATH/RUNPATH requires review '+str(path))
    req={};defs=set()
    for s in sh:
        if s[1] not in (0x6ffffffe,0x6ffffffd):continue
        raw=sect(s);st=strings(s);pos=0;cnt=0
        while pos<len(raw):
            cnt+=1;need(cnt<=4096,'Version table bound')
            if s[1]==0x6ffffffe:
                need(pos+16<=len(raw),'Truncated verneed');ver,n,fi,aux,nxt=struct.unpack_from('<HHIII',raw,pos);need(ver==1 and 0<n<=4096 and aux>=16,'Invalid verneed');provider=string(st,fi);j=pos+aux
                for i in range(n):
                    need(j+16<=len(raw),'Truncated vernaux');_,flags,_,nm,step=struct.unpack_from('<IHHII',raw,j);name=string(st,nm);req.setdefault(provider,[]).append([name,bool(flags&2)]);need((i==n-1 and step==0) or (i<n-1 and step>=16),'Invalid vernaux chain');j+=step
            else:
                need(pos+20<=len(raw),'Truncated verdef');ver,flags,idx,n,_,aux,nxt=struct.unpack_from('<HHHHIII',raw,pos);need(ver==1 and n>0 and aux>=20 and pos+aux+8<=len(raw),'Invalid verdef');nm,_=struct.unpack_from('<II',raw,pos+aux);defs.add(string(st,nm))
            if not nxt:break
            need(nxt>=16 and pos+nxt<len(raw),'Invalid version table next');pos+=nxt
    return {'needed':ds.get(1,[]),'soname':ds.get(14,[]),'version_needs':req,'version_defs':sorted(defs)}

def closure(roots,lookup,metadata=elfmeta,poll=lambda:None):
    todo=list(roots);by_path={};by_name={}
    while todo:
        poll();path=str(P(todo.pop(0)).resolve(strict=True))
        if path in by_path:continue
        need(len(by_path)<32,'Dependency closure bound');m=metadata(path);by_path[path]=m
        for n in m['needed']:
            p=str(P(lookup(n)).resolve(strict=True));need(n not in by_name or by_name[n]==p,'Ambiguous dependency '+n);by_name[n]=p;todo.append(p)
    verified=[];weak=[]
    for path,m in sorted(by_path.items()):
        for n in m['needed']:
            need(by_name[n] in by_path and n in by_path[by_name[n]]['soname'],'SONAME mismatch '+n)
        for n,versions in m['version_needs'].items():
            need(n in by_name and n in m['needed'],'Version provider not a direct dependency '+n);provider=by_path[by_name[n]];need(n in provider['soname'],'SONAME mismatch '+n)
            for v,w in versions:
                if v not in provider['version_defs']:
                    need(w,'Missing version '+n+' '+v);weak.append([path,n,v])
                else:verified.append([path,n,v])
    return {'scope':'STATIC_NEEDED_AND_VERSION_CLOSURE_ONLY','paths':by_name,'objects':{p:{'needed':m['needed'],'soname':m['soname'],'required_versions':m['version_needs']} for p,m in sorted(by_path.items())},'matched_version_count':len(verified),'weak_missing':weak,'runtime_relocation':'NOT_RUN','gpu_job':'NOT_RUN'}
'''

# One fixed finite integer kernel, no CPU fallback. Worker runs only in --run.
WORKER=r'''
import ctypes as C, hashlib, json, os, re, stat, sys, time
from pathlib import Path
N=256;U=C.c_uint32;I=C.c_int32;L=C.c_uint64;V=C.c_void_p;S=C.c_size_t;PV=C.POINTER(V);PU=C.POINTER(U);PI=C.POINTER(I);PS=C.POINTER(S)
KERNEL=b'__kernel void check(__global const uint *a,__global const uint *b,__global uint *out){size_t i=get_global_id(0); out[i]=(a[i]*1664525u+b[i]) ^ (uint)(i*2246822519u);}'

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def vectors():
    a=[(i*17+91) for i in range(N)];b=[(i*i+12345) for i in range(N)];want=[((x*1664525+y)^(i*2246822519))&0xffffffff for i,(x,y) in enumerate(zip(a,b))];return a,b,want

def identity():
    want={'/opt/e850-gpu-r38p0/libmali.so.0.38.0','/opt/e850-gpu-r38p0/libOpenCL.so.2.1.0','/opt/e850-gpu-r38p0-deps/libdrm.so.2.4.0'};seen=set()
    for line in Path('/proc/self/maps').read_text().splitlines():
        parts=line.split(None,5)
        if len(parts)==6 and parts[5].startswith('/'):
            p=parts[5];name=Path(p).name.lower()
            if name.startswith(('libmali.so','libopencl.so','libdrm.so')):seen.add(p)
    need(seen==want,'Unexpected loaded GPU/DRM libraries '+str(sorted(seen)))
    d=os.stat('/dev/mali0');need(stat.S_ISCHR(d.st_mode) and Path('/sys/class/misc/mali0/dev').read_text().strip()==f'{os.major(d.st_rdev)}:{os.minor(d.st_rdev)}','Mali device identity differs')
    fds=[]
    for p in Path('/proc/self/fd').iterdir():
        try:
            x=os.stat(p)
            if stat.S_ISCHR(x.st_mode) and x.st_rdev==d.st_rdev:fds.append(p.name)
        except FileNotFoundError:continue
    need(fds,'No actual Mali device file descriptor');return sorted(seen)

def run(lib,verify,gate):
    need(C.sizeof(V)==8 and C.sizeof(L)==8 and C.sizeof(U)==4,'Host ABI differs')
    def fn(n,r,args):
        f=getattr(lib,n);f.restype=r;f.argtypes=args;return f
    def ok(rc,where):need(rc==0,where+' rc='+str(rc))
    def handle(f,where,*a):
        err=I(-999);p=f(*a,C.byref(err));ok(err.value,where);need(p,where+' null');return V(p)
    def text(f,obj,key):
        size=S();ok(f(obj,key,0,None,C.byref(size)),'info length');need(1<=size.value<=4096,'Info length bound');b=C.create_string_buffer(size.value);ok(f(obj,key,size.value,b,None),'info bytes');return b.value.decode('ascii','replace')
    platforms=fn('clGetPlatformIDs',I,[U,PV,PU]);devs=fn('clGetDeviceIDs',I,[V,L,U,PV,PU]);info=fn('clGetDeviceInfo',I,[V,U,S,V,PS]);n=U();ok(platforms(0,None,C.byref(n)),'platform count');need(0<n.value<=8,'Unexpected platform count');ps=(V*n.value)();ok(platforms(n.value,ps,None),'platform list');selected=[]
    for p in ps:
        n=U();rc=devs(p,4,0,None,C.byref(n))
        if rc==-1:continue
        ok(rc,'GPU device count');need(0<n.value<=8,'GPU device count bound');ds=(V*n.value)();ok(devs(p,4,n.value,ds,None),'GPU devices')
        for d in ds:
            name=text(info,d,0x102b);vendor=text(info,d,0x102c);kind=L();ok(info(d,0x1000,C.sizeof(kind),C.byref(kind),None),'Device type')
            if re.search(r'\bMali[- ]G52\b',name,re.I) and 'arm' in vendor.lower() and kind.value==4:selected.append((p,d,name,vendor))
    need(len(selected)==1,'No unique ARM Mali-G52 GPU; no CPU fallback');p,d,name,vendor=selected[0];device=(V*1)(d);driver=text(info,d,0x102d);version=text(info,d,0x102f)
    props=(C.c_ssize_t*3)(0x1084,p,0);ctx=handle(fn('clCreateContext',V,[C.POINTER(C.c_ssize_t),U,PV,V,V,PI]),'context',props,1,device,None,None)
    # Real device binding before any job is prepared or submitted.
    maps=verify();queue=handle(fn('clCreateCommandQueue',V,[V,V,L,PI]),'queue',ctx,d,0)
    source=(C.c_char_p*1)(KERNEL);lens=(S*1)(len(KERNEL));program=handle(fn('clCreateProgramWithSource',V,[V,U,C.POINTER(C.c_char_p),PS,PI]),'program',ctx,1,source,lens)
    rc=fn('clBuildProgram',I,[V,U,PV,C.c_char_p,V,V])(program,1,device,b'',None,None)
    if rc:
        build=fn('clGetProgramBuildInfo',I,[V,V,U,S,V,PS]);size=S();build(program,d,0x1183,0,None,C.byref(size));log=''
        if 0<size.value<=8192:
            b=C.create_string_buffer(size.value);build(program,d,0x1183,size.value,b,None);log=b.value.decode(errors='replace')
        raise RuntimeError('clBuildProgram rc='+str(rc)+' '+log)
    kernel=handle(fn('clCreateKernel',V,[V,C.c_char_p,PI]),'kernel',program,b'check')
    aa,bb,want=vectors();a=(U*N)(*aa);b=(U*N)(*bb);out=(U*N)(*([0xdeadbeef]*N));size=C.sizeof(out);buf=fn('clCreateBuffer',V,[V,L,S,V,PI]);ma=handle(buf,'a',ctx,4|32,size,a);mb=handle(buf,'b',ctx,4|32,size,b);mo=handle(buf,'out',ctx,2|32,size,out)
    arg=fn('clSetKernelArg',I,[V,U,S,V]);
    for i,m in enumerate((ma,mb,mo)):ok(arg(kernel,i,C.sizeof(m),C.byref(m)),'setarg')
    verify();gate() # parent must have checked current thermal/log state
    ev=V();g=(S*1)(N);started=time.monotonic_ns();ok(fn('clEnqueueNDRangeKernel',I,[V,V,U,PS,PS,PS,U,PV,PV])(queue,kernel,1,None,g,None,0,None,C.byref(ev)),'dispatch');need(ev.value,'No GPU event')
    ok(fn('clEnqueueReadBuffer',I,[V,V,U,S,S,V,U,PV,PV])(queue,mo,1,0,size,out,0,None,None),'readback');ok(fn('clFinish',I,[V])(queue),'finish');status=I(-99);ok(fn('clGetEventInfo',I,[V,U,S,V,PS])(ev,0x11d3,C.sizeof(status),C.byref(status),None),'event status');need(status.value==0,'GPU event incomplete');elapsed=time.monotonic_ns()-started
    need(list(out)==want,'Incorrect GPU output; no retry');maps=verify()
    for label,h in [('Event',ev),('MemObject',mo),('MemObject',mb),('MemObject',ma),('Kernel',kernel),('Program',program),('CommandQueue',queue),('Context',ctx)]:ok(fn('clRelease'+label,I,[V])(h),'release '+label)
    return {'status':'OPENCL_GPU_VECTOR_PASS','device':name,'vendor':vendor,'device_type':4,'driver':driver,'opencl_version':version,'count':N,'event_status':status.value,'output':list(out),'output_sha256':hashlib.sha256(bytes(out)).hexdigest(),'elapsed_host_ns':elapsed,'private_maps':maps,'cleanup':'PASS','cpu_fallback':False}

def main():
    stage=Path(sys.argv[1]);need(stage==Path(__file__).resolve().parent and stage.parent==Path('/run'),'Worker path differs')
    def gate():
        (stage/'ready-for-job').open('x').close();deadline=time.monotonic()+15
        while not (stage/'submit-approved').is_file():need(time.monotonic()<deadline,'No monitor approval for dispatch');time.sleep(.1)
    try:
        r=run(C.CDLL('/opt/e850-gpu-r38p0/libOpenCL.so.2.1.0',mode=os.RTLD_NOW|os.RTLD_LOCAL),identity,gate);print(json.dumps(r,sort_keys=True),flush=True)
    except Exception as e:
        print(json.dumps({'status':'STOP','reason':str(e)},sort_keys=True),flush=True);return 1
    return 0
if __name__=='__main__':sys.exit(main())
'''

TAIL=r'''
def dependency_check(mon):
    roots=[str(P(DEST)/n) for n in sorted(LIBS)]+[str(P(DEP_DEST)/DEP_FILE)]
    need(not P('/etc/ld.so.preload').exists() or not read('/etc/ld.so.preload'),'Global preload configuration requires review')
    def lookup(n):
        # Private paths have priority, then the actual Debian ARM64 library directories.
        for d in (P(DEP_DEST),P(DEST)):
            p=d/n
            if p.is_file():need(p.resolve(strict=True).parent==d,'Private resolution escapes');return p
        paths={str(p.resolve(strict=True)) for d in ('/lib/aarch64-linux-gnu','/usr/lib/aarch64-linux-gnu','/lib','/usr/lib') for p in [P(d)/n] if p.is_file()}
        need(len(paths)==1,'Missing/ambiguous system dependency '+n);p=P(next(iter(paths)));need(p.parent in (P('/usr/lib/aarch64-linux-gnu'),P('/lib/aarch64-linux-gnu'),P('/usr/lib'),P('/lib')),'Unexpected native dependency path');return p
    return closure(roots,lookup,poll=lambda:(mon.drain(),temps()))
def execute(mon):
    worker=STAGE/'opencl-worker.py';worker.write_text(WORKER);compile(WORKER,'OpenCL worker','exec');outfile=STAGE/'worker.json'
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':str(STAGE),'XDG_CACHE_HOME':str(STAGE),'TMPDIR':str(STAGE),'LD_LIBRARY_PATH':DEP_DEST+':'+DEST}
    with outfile.open('xb') as output:
        p=subprocess.Popen([sys.executable,'-I',str(worker),str(STAGE)],env=env,cwd=STAGE,stdout=output,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+45;approved=False;peak={}
        while p.poll() is None:
            mon.drain();v=temps()
            for n,t in v.items():peak[n]=max(peak.get(n,0),t)
            need(time.monotonic()<deadline,'OpenCL timeout; PID '+str(p.pid)+'; do not kill/reset/retry automatically')
            if (STAGE/'ready-for-job').is_file() and not approved:
                need(not (STAGE/'submit-approved').exists(),'Unexpected submission marker');(STAGE/'submit-approved').open('x').close();approved=True
            time.sleep(.1)
    mon.drain();need(outfile.stat().st_size<=32768,'OpenCL worker output bound');text=outfile.read_text(errors='replace');print('OPENCL_WORKER_RC',p.returncode,flush=True);need(p.returncode==0 and approved,'OpenCL worker stopped; no retry');r=json.loads(text);need(r['status']=='OPENCL_GPU_VECTOR_PASS' and r['cleanup']=='PASS','OpenCL result missing');r['peak_temp_mC']=peak
    # state includes absence of live GPU and camera descriptors after cleanup.
    state();unchanged();private_gpu();verify_dep();mon.drain();return r
rc=1;mon=None;summary={}
try:
    need(sys.argv[1:] in (['--check'],['--run']),'Explicit phase required');state();mon=Monitor();mon.drain();need(mon.last>=DEP_LAST and hashlib.sha256(log.read_bytes()[:PREFIX_ID[0]]).hexdigest()==PREFIX_ID[1],'Latest actual DRM log prefix differs');unchanged();private_gpu();verify_dep();mon.drain()
    summary['static']=dependency_check(mon);(STAGE/'static-closure.json').write_text(json.dumps(summary['static'],sort_keys=True,indent=2));mon.drain();state();print('GPU_STATIC_CLOSURE_PASS',summary['static']['matched_version_count'],flush=True)
    if sys.argv[1]=='--run':summary['job']=execute(mon);print('GPU_OPENCL_PEAK '+json.dumps(summary['job']['peak_temp_mC'],sort_keys=True),flush=True)
    else:summary['job']='NOT_RUN_RECOVERY_REQUIRED'
    mon.drain();state();unchanged();private_gpu();verify_dep();mon.drain();print('GPU_OPENCL_PHASE_COMPLETE',flush=True);rc=0
except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True)
finally:
    if mon:mon.close()
    for name in ('kernel.kmsg','static-closure.json','worker.json'):
        p=STAGE/name
        if p.is_file():print('GPU_EVIDENCE',name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
sys.exit(rc)
'''

def target(drm,prev,promote,base,expected,mf,required,boot,staged,prof,k,want,needed):
    src=drm.target(prev,promote,base,expected,mf,required,boot,staged,prof,k,want,needed,'/run/not-used',DRM_ID).decode();anchor='\nrc=1;mon=None\ntry:';need(src.count(anchor)==1,'DRM target boundary changed');src=src.split(anchor,1)[0]+'\n'+ELF+'\nWORKER='+repr(WORKER)+'\n'+TAIL;compile(src,'GPU acceptance target','exec');compile(WORKER,'GPU worker','exec');return src.encode()

def verify_job(r):
    a=[i*17+91 for i in range(N)];b=[i*i+12345 for i in range(N)];want=[((x*1664525+y)^(i*2246822519))&0xffffffff for i,(x,y) in enumerate(zip(a,b))]
    need(r['status']=='OPENCL_GPU_VECTOR_PASS' and r['device_type']==4 and 'arm' in r['vendor'].lower() and re.search(r'\bMali[- ]G52\b',r['device'],re.I) and r['count']==N and r['event_status']==0 and r['cpu_fallback'] is False and r['cleanup']=='PASS','GPU functional result contract')
    need(r['output']==want and r['output_sha256']==ident(struct.pack('<'+str(N)+'I',*want))[1] and r['elapsed_host_ns']>0,'GPU results do not match CPU reference')
    need(set(r['private_maps'])=={'/opt/e850-gpu-r38p0/libmali.so.0.38.0','/opt/e850-gpu-r38p0/libOpenCL.so.2.1.0','/opt/e850-gpu-r38p0-deps/libdrm.so.2.4.0'},'Private mapping proof differs')
    need(set(r['peak_temp_mC'])=={'LITTLE0','LITTLE1','G3D'} and all(5000<=v<55000 for v in r['peak_temp_mC'].values()),'GPU thermal evidence differs')

def session(result,log,mode):
    # Reuse actual staged assets, not previous installation entrypoints.
    p=P/PREV;need(p.is_file() and not p.is_symlink() and ident(p.read_bytes())[1]==PREV_SHA,'DRM helper identity differs');drm=types.ModuleType('drm');drm.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),drm.__dict__)
    prev=drm.load(P/drm.PREV,drm.PREV_SHA);want,needed,_=prev.actual(drm.checked(P/prev.EVID,prev.EVID_SHA,65536));_,old=drm.previous(drm.checked(P/drm.PRIOR,drm.PRIOR_SHA,1024*1024),prev,want,needed);k,r=actual(drm.checked(P/EVID,EVID_ID[1],1024*1024),old,drm)
    f=prev.load(P/'e850-functional-preflight.py',prev.PRE);z,promote,ins,x,mf,new,env=f.context();t,rt,cold,prep,integration,r15,prof,plan,staged,packet,prior=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(k.startswith(prior),'Current saved boot prefix differs');a.LOG=log
    if mode=='--run':m.approve('Confirm actual independent physical or remote hardware recovery is available now, cooling, exclusive ACM/UART and no camera/GPU applications. One bounded OpenCL dispatch; may hang incompatible GPU driver. Do not approve if recovery unavailable. No reboot, module changes, global install or automatic retry.','RUN-OPENCL')
    a.host_guard();r20.uart_preflight(ctl,a);need(f.native(m,a,d,expected)==cold.BOOT,'Saved boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    src=target(drm,prev,promote,base,expected,mf,required,cold.BOOT,staged,prof,k,want,needed);q=lambda c,timeout=45:m.query(a,c,timeout);stage='/run/'+result.name
    out=ins.run_code(e,q,rr,stage,src,mode,120);rows=re.findall(r'(?m)^GPU_EVIDENCE (kernel\.kmsg|static-closure\.json|worker\.json) (\d+) ([0-9a-f]{64})\s*$',out);need(len({n for n,_,_ in rows})==len(rows),'Duplicate result evidence')
    for n,size,h in rows:
        if int(size)>0:promote.read_file(e,q,stage+'/'+n,result/n,int(size),h)
    need((result/'kernel.kmsg').is_file(),'Missing kernel evidence');got=(result/'kernel.kmsg').read_bytes();need(got.startswith(k),'Latest actual prefix differs');base.records(got);ins.assert_rc(out,'GPU_OPENCL_PHASE_COMPLETE');need(out.splitlines().count('GPU_OPENCL_PHASE_COMPLETE')==1,'Phase marker missing')
    s=json.loads((result/'static-closure.json').read_text());need(s['scope']=='STATIC_NEEDED_AND_VERSION_CLOSURE_ONLY' and s['matched_version_count']>0 and s['runtime_relocation']==s['gpu_job']=='NOT_RUN' and s['paths']['libdrm.so.2']=='/opt/e850-gpu-r38p0-deps/libdrm.so.2.4.0','Static closure proof differs')
    if mode=='--run':
        matches=re.findall(r'(?m)^GPU_OPENCL_PEAK (.+)$',out);need(len(matches)==1 and out.splitlines().count('OPENCL_WORKER_RC 0')==1,'GPU result marker missing');job=json.loads((result/'worker.json').read_text());need('peak_temp_mC' not in job,'Unexpected worker peak evidence');job['peak_temp_mC']=json.loads(matches[0]);verify_job(job);(result/'opencl-result.json').write_text(json.dumps(job,sort_keys=True,indent=2)+'\n');a.note('ACTUAL_OPENCL_GPU_VECTOR_HOST_VERIFIED')
    else:need(not (result/'worker.json').exists(),'Unexpected worker in static mode');a.note('GPU_STATIC_DEPENDENCY_VERSION_HOST_VERIFIED; actual GPU job NOT_RUN')

def main():
    need(os.geteuid()!=0 and sys.argv[1:] in (['--check'],['--run']),'Ordinary WSL user --check or --run');result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log,sys.argv[1])
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve state, no retry/reset';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file():z.write(p,p.name)
    with zipfile.ZipFile(out) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':sys.exit(main())

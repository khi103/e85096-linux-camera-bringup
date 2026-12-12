#!/usr/bin/env python3
"""Resume ONLY the previously blocked GPU timeinfo API. No job or framebuffer action."""
import hashlib, io, json, os, re, shlex, shutil, struct, subprocess, sys, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
DATA='e850-live-data-path.py'
DATA_SHA='1a48899c12d01a95e9d8507ed942eecbf41865d355759e9b7871820c8df9f3f5'
RESULT='e850-live-data-path-20261212-192635-4402cd.zip'
RESULT_SHA='d7bfdc4c659b78923ef1115f22e5dad8ebad3e12a6c1a9058ca4fa92991dd14c'
KMSG_SHA='02a26a69bfaee9bcd869082d82c959ef0aab7da4f98dfbeb274a92e0cbfac7f3'
LAST=1852; SIZE=149564
HEAD='3b6b9ca5103485746684be1921bc01c0c04c8420'
BASE_DIFF='60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10'
UAPI='include/uapi/gpu/arm/b_r38p1'

def need(v,msg):
    if not v:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,cap=64*1024*1024):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=cap,'Missing/unsafe '+str(p))
    b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b
def load(p,h):
    b=checked(p,h);m=types.ModuleType(Path(p).stem);m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m

def previous(raw,old):
    need(sha(raw)==RESULT_SHA,'Previous result identity differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and len(z.namelist())==3 and set(z.namelist())=={'device-results.json','kernel.kmsg','session.log'},'Prior ZIP inventory/CRC')
        r=json.loads(z.read('device-results.json'));k=z.read('kernel.kmsg');s=z.read('session.log').decode()
    need(len(k)==SIZE and sha(k)==KMSG_SHA and k.startswith(old),'Previous kmsg identity/prefix')
    need([int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k)]==list(range(LAST+1)),'Previous log gap')
    need(r['fb']['status']=='FRAMEBUFFER_MMAP_READ_PASS' and r['fb']['bytes']==4096 and r['fb']['physical_hdmi']=='NOT_RUN' and r['gpu']=={'reason':'Actual source/UAPI contract not established','status':'BLOCKED'},'Previous device status differs')
    need('SOURCE_CONTRACT_BLOCKED gpu GPU UAPI compile/extract blocked:' in s and 'fatal error: linux/compiler_types.h: No such file or directory' in s and 'LIVE_DATA_PATH_HOST_VERIFIED' in s,'Prior compile failure not established')
    return k

def run(cmd,note,env=None):
    p=subprocess.run([str(x) for x in cmd],capture_output=True,env=env,timeout=45)
    note('HOST_COMMAND '+shlex.join(str(x) for x in cmd)+' RC='+str(p.returncode))
    if p.stderr:note('HOST_STDERR '+p.stderr.decode(errors='replace')[-12000:])
    need(p.returncode==0,'Host command failed: '+str(cmd[0]));return p.stdout

def source_headers(src,note):
    src=src.resolve(strict=True)
    def git(*args):return run(['git','-C',src,*args],note)
    need(git('rev-parse','HEAD').decode().strip()==HEAD,'Wrong retained vendor HEAD')
    need(sha(git('diff','--no-ext-diff','--no-textconv','--binary','HEAD'))==BASE_DIFF,'Retained source delta changed')
    need(not git('ls-files','--others','--exclude-standard','-z','--',UAPI),'Untracked GPU UAPI')
    names=git('ls-files','-z','--',UAPI).decode().split('\0');need(names[-1]=='','Invalid Git path list')
    names=[n for n in names[:-1] if n.endswith('.h')]
    need(2<=len(names)<=200 and len(names)==len(set(names)),'GPU header inventory')
    data={}
    for n in names:
        need(n.startswith(UAPI+'/') and all(x not in ('','.','..') for x in n.split('/')),'Unsafe GPU header path')
        p=src/n
        need(p.is_file() and p.resolve()==p and p.stat().st_size<=1024*1024,'Unsafe GPU header '+n)
        b=p.read_bytes();need(b'\0' not in b,'Nontext GPU header '+n);data[n]=b
    need(sum(map(len,data.values()))<=8*1024*1024,'GPU header closure exceeds limit')
    need(all(UAPI+'/'+n in data for n in ('mali_base_kernel.h','mali_kbase_ioctl.h')),'Missing GPU root headers')
    note('GPU_HEADER_IDENTITIES '+json.dumps({n:[len(b),sha(b)] for n,b in data.items()},sort_keys=True))
    return data

def compiler_env():
    e=dict(os.environ)
    # Prevent ambient environment from putting raw kernel headers ahead of the
    # compiler's own userspace headers.
    for n in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','GCC_EXEC_PREFIX','COMPILER_PATH','LIBRARY_PATH','DEPENDENCIES_OUTPUT','SUNPRO_DEPENDENCIES'):
        e.pop(n,None)
    return e

def dependencies(raw,work,src):
    # GCC -MD includes system headers. Reject kernel-internal headers and
    # any dependencies resolved inside the original raw source tree.
    s=raw.decode().replace('\\\n',' ')
    need(':' in s,'Missing compiler dependency target')
    paths=shlex.split(s.split(':',1)[1])
    need(paths and len(paths)<=400,'Unexpected dependency list')
    resolved=[Path(n).resolve(strict=True) for n in paths]
    need(not any(p.is_relative_to(src) for p in resolved),'Raw kernel tree leaked into user UAPI compile')
    need(not any(p.name in ('compiler_types.h','compiler.h','compiler_attributes.h') for p in resolved),'Kernel-internal compiler header in UAPI closure')
    for name in ('types.h','ioctl.h'):
        hits=[p for p in resolved if p.as_posix().endswith('/linux/'+name)]
        need(len(hits)==1 and not hits[0].is_relative_to(work),'Expected exported Linux '+name)
    for name in ('mali_base_kernel.h','mali_kbase_ioctl.h'):
        need(work/UAPI/name in resolved,'Expected copied vendor header '+name)
    return [str(p) for p in resolved]

def compile_abi(data,src,headers,note,compiler='aarch64-linux-gnu-gcc',objcopy='aarch64-linux-gnu-objcopy',arm64=True):
    src=src.resolve(strict=True)
    env=compiler_env()
    machine=run([compiler,'-dumpmachine'],note,env).decode().strip()
    if arm64:need(machine.startswith('aarch64') and not machine.startswith('aarch64_be'),'Not a little-endian AArch64 compiler')
    with tempfile.TemporaryDirectory(prefix='e850-gpu-exported-uapi-') as d:
        w=Path(d).resolve();c=w/'abi.c';obj=w/'abi.o';raw=w/'abi.bin';dep=w/'abi.d'
        for n,b in headers.items():
            need(n.startswith(UAPI+'/') and all(x not in ('','.','..') for x in n.split('/')) and n.endswith('.h'),'Unsafe header copy path')
            p=w/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        # Vendor headers in a private overlay, no original -I include/uapi
        # (which pulled in linux/compiler_types.h from the raw kernel tree).
        c.write_text(data.ABI_C+'\n_Static_assert(sizeof(__u64)==8 && sizeof(__u32)==4 && sizeof(__u16)==2, "UAPI integer width");\n_Static_assert(KBASE_IOCTL_GET_GPUPROPS == 1074823171U, "prior property ioctl differs");\n')
        run([compiler,'-std=gnu11','-O0','-fno-lto','-DMALI_USE_CSF=0','-I'+str(w/UAPI),'-I'+str(w/'include/uapi'),'-I'+str(w/'include'),'-MD','-MF',dep,'-c',c,'-o',obj],note,env)
        ds=dependencies(dep.read_bytes(),w,src);note('UAPI_COMPILER_DEPENDENCIES '+json.dumps(ds))
        elf=obj.read_bytes();need(len(elf)>=64 and elf[:7]==b'\x7fELF\x02\x01\x01','Expected ELF64 little-endian object')
        if arm64:need(struct.unpack_from('<H',elf,18)[0]==183,'Expected AArch64 object')
        run([objcopy,'--dump-section','.e850_abi='+str(raw),obj],note,env)
        abi=data.abi_values(raw.read_bytes());note('GPU_EXPORTED_UAPI_ABI_PASS '+json.dumps(abi,sort_keys=True));return abi

def target(data,old,promote,base,expected,mf,required,contract):
    # Reuse the actual previous target child and state/monitor helpers.
    # Only GPU is eligible in this run; no framebuffer or network repeat.
    anchor="for mode in ('fb','gpu'):"
    need(data.TAIL.count(anchor)==1,'Prior data-path mode loop changed')
    tail=data.TAIL.replace(anchor,"for mode in ('gpu',):")
    need(tail.count('LIVE_DATA_PATH_COMPLETE; no jobs, writes, module or boot changes')==1,'Prior result marker changed')
    tail=tail.replace('LIVE_DATA_PATH_COMPLETE; no jobs, writes, module or boot changes','LIVE_GPU_COUNTER_COMPLETE; no jobs, writes, module or boot changes')
    old.LIVE_LAST=LAST;old.LIVE_SIZE=SIZE;old.LIVE_SHA=KMSG_SHA;old.CHILD=data.CHILD;old.TAIL=tail
    code=old.target(promote,base,expected,mf,required,{'gpu':contract})
    need(b'LIVE_LAST=1852' in code and b'LIVE_SIZE=149564' in code and b"for mode in ('gpu',):" in code and anchor.encode() not in code and b'Last actual device log prefix differs' in code,'Composed GPU-only target contract')
    compile(code,'GPU counter target','exec');return code

def session(result,log):
    def note(s):
        print(s,flush=True);log.write((s+'\n').encode());log.flush()
    data=load(P/DATA,DATA_SHA);old=data.load(P/data.PREV,data.PREV_SHA)
    earlier=old.prior(old.checked(P/old.MAINT,old.MAINT_SHA))
    prior=data.previous(data.checked(P/data.RESULT,data.RESULT_SHA),earlier)
    prefix=previous(checked(P/RESULT,RESULT_SHA),prior)
    # Fix host ABI extraction BEFORE any target access; a missing compiler/header
    # cannot cause another unrelated board-side experiment.
    src=(data.BASE/'vendor-src').resolve(strict=True);cfg=data.checked(data.BASE/'build/.config',data.CFG_SHA)
    headers=source_headers(src,note)
    data.compile_abi=lambda tree:compile_abi(data,tree,headers,note)
    contract=data.gpu_source(src,cfg)
    note('GPU_SOURCE_UAPI_PASS '+json.dumps(contract,sort_keys=True))
    promote=data.load(P/old.PROMOTE,old.PROMOTE_SHA);ins,x,mf,new=promote.context()
    base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    promote.BOOT=old.BOOT;promote.LAST=old.LAST;promote.KMSG_SHA=old.START_SHA
    code=target(data,old,promote,base,expected,mf,required,contract)
    m.approve('Confirm live ACM, independent FTDI recovery, cooling and no camera/GPU app. Submit-disabled native GPU context and two counter queries only; GPU may power on briefly. No job, register write, reboot or module load. If safe recovery unavailable do not approve.','GPU-COUNTERS')
    stage='/run/'+result.name;t=ins.run_code(e,q,r15,stage,code,timeout=150)
    rows=re.findall(r'(?m)^LIVE_KMSG (\d+) ([0-9a-f]{64})\s*$',t)
    if len(rows)==1:
        raw=promote.read_file(e,q,stage+'/kernel.kmsg',result/'kernel.kmsg',int(rows[0][0]),rows[0][1]);need(raw.startswith(prefix),'Previous actual prefix differs');base.records(raw)
    matches=re.findall(r'(?m)^LIVE_RESULTS (.+)$',t)
    if len(matches)==1:
        r=json.loads(matches[0]);need(set(r)=={'gpu'},'Unexpected repeated device check')
        (result/'device-results.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    ins.assert_rc(t,'LIVE_GPU_COUNTER_COMPLETE;');need(len(rows)==len(matches)==1,'Missing evidence')
    a.note('LIVE_GPU_COUNTER_HOST_VERIFIED')

def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no arguments')
    result=P/('e850-live-gpu-counters-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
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

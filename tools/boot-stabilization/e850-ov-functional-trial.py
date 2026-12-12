#!/usr/bin/env python3
"""One approved staged OV trial and guarded saved-profile restoration.
Requires independent physical/remote hardware recovery. No saveenv, force reset,
module unloading, candidate promotion, or automatic retry. Reuses exact host
preflight and existing packet; no repeat preparation or staging.
"""
import base64,contextlib,hashlib,io,json,os,re,shutil,subprocess,sys,tarfile,tempfile,time,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PREFIX='e850-ov-trial-'
PREFLIGHT_SHA='3cc48cd0f2dd229abc312dafcf89647ac4e34d9388a742214062181d9a80aac7'
EVIDENCE='e850-functional-preflight-20261212-230635-0a0acc.zip'
EVIDENCE_SHA='434ac714534a8e8d9be06f88b4ff9ca7dc0d6d77c6442ccf8fdf2d42502d51da'
REVIEW_SHA='2f529c1d3886a0dc3b73fad4409cff8925dde20aa8711afd62a8de3376248873'
BOOT_APPROVAL='BOOT-STAGED-OV'
RESTORE_APPROVAL='RESTORE-SAVED-OV'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,limit):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p and 0<p.stat().st_size<=limit,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b
def load():
    p=P/'e850-functional-preflight.py';m=types.ModuleType('preflight');m.__file__=str(p);exec(compile(checked(p,PREFLIGHT_SHA,65536),str(p),'exec'),m.__dict__);return m

def reviewed(raw):
    need(sha(raw)==EVIDENCE_SHA,'Actual WSL evidence differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and len(z.namelist())==4 and set(z.namelist())=={'check.json','effective-helper-source.json','gpu-vendor-abi.json','session.log'},'Actual WSL archive inventory/CRC')
        b=z.read('effective-helper-source.json');need(sha(b)==REVIEW_SHA,'Reviewed helper inventory differs');c=json.loads(z.read('check.json'));s=z.read('session.log').decode();g=json.loads(z.read('gpu-vendor-abi.json'))
    need(c['status']=='ACTUAL_WSL_HELPER_CLOSURE_READY_FOR_REVIEW' and c['board_io']=='NOT_RUN' and c['activation']==c['restore']=='HOLD' and c['manifest_entries']==19,'Actual WSL preflight incomplete')
    need('ACTUAL_WSL_HELPER_CLOSURE_READY_FOR_REVIEW; no board I/O or activation' in s.splitlines() and not any(x.startswith('STOP:') for x in s.splitlines()),'Actual WSL STOP')
    need(g['candidates']['/lib64/egl/libGLES_mali.so']['status']=='ANDROID_ABI_NOT_NATIVE_DEBIAN' and g['actual_gpu_job']=='NOT_RUN','Actual GPU evidence differs')
    return c,json.loads(b)

def normalize_dis(s):
    # CPython disassembly includes process-specific nested code addresses.
    # Retain every opcode, operand, source line and offset; normalize only
    # the address in the explicit code-object representation.
    return re.sub(r'(<code object [^\n]*? at )0x[0-9a-fA-F]+(, file )',r'\g<1>ADDRESS\2',s)

def verify_inventory(old,new):
    need(set(old)==set(new),'Effective helper set differs')
    for k,v in old.items():
        w=new[k]
        if 'same_function_as' in v or 'code_sha256' not in v or v['code_sha256'] is None:
            need(v==w,'Effective helper reference differs '+k);continue
        need(set(v)==set(w),'Helper fields differ '+k)
        # marshal code hashes can depend on reference sharing and interpreter
        # serialization. Compare exact source and normalized disassembly in
        # addition to the source-file SHA checks from the actual host chain.
        for f in ('source','signature','filename','first_line'):
            need(v[f]==w[f],'Effective helper '+f+' differs '+k)
        need(normalize_dis(v['bytecode_disassembly'])==normalize_dis(w['bytecode_disassembly']),'Effective helper bytecode differs '+k)

def context():
    f=load();record,inv=reviewed(checked(P/EVIDENCE,EVIDENCE_SHA,1024*1024));ctx=f.context();z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(record['packet']==f.ident(packet) and record['expected_args']==prof['linux_args'] and len(manifest)==record['manifest_entries'] and record['saved_env_sha256']==sha(env),'Actual WSL profile changed')
    verify_inventory(inv,f.source_inventory(x))
    need(b.wait_reboot.__globals__ is b.__dict__ and a.command.__globals__ is a.__dict__ and a.command.__globals__['read_uart'] is a.read_uart and m.query.__globals__ is m.__dict__,'Effective function globals differ')
    need(rr.__file__==r15.__file__ and sha(Path(rr.__file__).read_bytes())==t.R15_SHA,'Actual R15 transfer binding differs')
    return f,ctx

def note(s):print(s,flush=True)
def confirm(token,explanation):
    note(explanation)
    return input('Type '+token+' only if all conditions are true: ').strip()==token

def validate_dir(result):
    need(result.parent.resolve()==P.resolve() and re.fullmatch(r'e850-ov-trial-[0-9]{8}-[0-9]{6}-[0-9a-f]{6}',result.name) and result.is_dir() and not result.is_symlink() and result.resolve()==result,'Wrong result directory')

def saved_preboot(f,ctx,result):
    z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(f.native(m,a,d,expected)==cold.BOOT,'Current saved boot changed; do not repeat old trial')
    ctl.samples(m,a,d);ctl.faults(m,a,d)
    src=f.saved_guard(promote,base,expected,mf,required,manifest,prof,k,cold.BOOT)
    q=lambda c,t=45:m.query(a,c,t)
    s='/run/'+result.name+'-preboot';out=ins.run_code(e,q,r15,s,src,timeout=120);ins.assert_rc(out,'OV_SAVED_PREBOOT_GUARD_PASS')
    need(out.splitlines().count('OV_SAVED_PREBOOT_GUARD_PASS')==1,'Exact saved preboot marker missing')
    # Transfer only the private recovery backup already generated by the guard.
    rows=re.findall(r'(?m)^ENV_BACKUP (\d+) ([0-9a-f]{64})\s*$',out);need(rows==[('131072',sha(env))],'Actual saved environment marker differs')
    raw=promote.read_file(e,q,s+'/boot1-env.bin',result/'before-boot1-env.bin',131072,sha(env));need(raw==env and promote.env_check(raw,saved,new)==[(0,5),(65536,4)],'Saved slots differ')
    note('OV_ACTUAL_PREBOOT_AND_RECOVERY_GUARD_PASS')

def passive_restore(a,code,cold,expected,fd):
    # Same Windows invocation/parallel receive contract as actual wait_reboot;
    # unlike trial boot, no UART input or autoboot interruption at any time.
    ps=Path('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe');need(ps.is_file(),'PowerShell missing')
    encoded=base64.b64encode(code.encode('utf-16-le')).decode('ascii');need(len(encoded)<24000,'PowerShell length bound')
    p=subprocess.Popen([str(ps),'-NoProfile','-NonInteractive','-EncodedCommand',encoded],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    buf='';ready=False
    try:
        end=time.monotonic()+240
        while time.monotonic()<end:
            buf+=a.read_uart(fd,.25);need(len(buf)<2_000_000,'UART output bound')
            if p.poll() not in (None,0):break
            if cold.boot_evidence(buf,expected):ready=True;break
        raw,_=p.communicate(timeout=8);out=raw.decode(errors='replace');a.note(out+'\nRC='+str(p.returncode));need(p.returncode==0 and 'ORDERLY_REBOOT_REQUEST_SENT' in out,'Orderly restore request not confirmed')
        need(ready,'Saved autoboot not confirmed; no reset/retry')
        buf+=a.read_uart(fd,10);need(cold.boot_evidence(buf,expected),'Saved autoboot handover failed')
        a.note('SAVED_AUTOMATIC_BOOT_UART_PASS; passive receive only')
    finally:
        if p.poll() is None:p.terminate();p.communicate(timeout=5)

def restore_preboot(f,ctx,result,boot):
    z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(r.boot_id(boot)==f.native(m,a,d,prof['linux_args'],cold.BOOT),'Trial boot differs')
    raw=(result/'target-result.zip').read_bytes();need(0<len(raw)<=8*1024*1024,'Result bound')
    files=t.archive(raw,boot,0);overlap=t.verify_success(prep,integration,plan,files,0)
    q=lambda c,t=45:m.query(a,c,t);src=f.restore_guard(r,manifest,prof,boot,result,files['kernel.kmsg'])
    r.phase(e,q,r15,'/run/'+result.name+'-final-restore',src,'OV_RESTORE_FINAL_GUARD_PASS')
    note('OV_FINAL_RESTORE_GUARD_PASS; CSI overlap count='+str(overlap))

def worker(result,mode,boot=None):
    need(os.geteuid()==0,'UART worker requires sudo');validate_dir(result)
    need(mode in ('trial','restore') and (mode=='trial')==(boot is None),'Invalid transition')
    f,ctx=context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    with (result/(mode+'-uart.log')).open('xb') as a.LOG:
        a.host_guard();ctl.uart_guard(a,as_root=True)
        if mode=='trial':
            need(confirm(BOOT_APPROVAL,'Confirm OV5647 connected and illuminated, actual cooling, closed Minicom, AND independent hardware power/reset recovery available throughout this trial. Do not approve if recovery is unavailable.'),'Recovery/trial approval absent; no reboot')
            saved_preboot(f,ctx,result)
            ctl.uart_guard(a,as_root=True)
            with f.serial(a) as fd:f.trial_boot(m,a,b,ctl,d,default,saved,new,resume,integration,prof,plan,expected,cold.BOOT,fd)
            fresh=f.native(m,a,d,prof['linux_args'],cold.BOOT);note('OV_FRESH_NATIVE_BOOT_PASS '+fresh)
            f.jwrite(result/'trial-boot.json',{'boot':fresh,'args':prof['linux_args']})
        else:
            # Root worker rechecks the actual result, state and exact current
            # boot ID, rather than relying on a parent's Python globals.
            need(json.loads((result/'trial-boot.json').read_text())=={'boot':boot,'args':prof['linux_args']},'Trial identity file differs')
            need(confirm(RESTORE_APPROVAL,'Confirm independent recovery still available; authorize only orderly reboot into the unchanged saved profile.'),'Restore/recovery approval absent')
            restore_preboot(f,ctx,result,boot);ctl.uart_guard(a,as_root=True)
            code=f.reboot_code(ctl,m,a,default,saved,prof['linux_args'],boot)
            with f.serial(a) as fd:passive_restore(a,code,cold,expected,fd)
            restored=f.native(m,a,d,expected,boot);need(restored!=cold.BOOT,'Not a new restored boot');f.jwrite(result/'restored-boot.json',{'boot':restored,'args':expected})

def collect_restored(f,ctx,result,boot):
    z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    restored=f.native(m,a,d,expected,boot);need(restored!=cold.BOOT and json.loads((result/'restored-boot.json').read_text())=={'boot':restored,'args':expected},'Restore native identity differs')
    q=lambda c,t=45:m.query(a,c,t);stage='/run/'+result.name+'-collect';src=''.join(n+'='+repr(v)+'\n' for n,v in {'REL':base.REL,'EXPECTED':expected,'OLD_BOOT':boot,'ORDER':list(required[:-1])}.items())+ins.COLLECT;compile(src,'restored service collector','exec')
    out=ins.run_code(e,q,r15,stage,src.encode(),timeout=240);rows=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',out);rc=re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',out);need(len(rows)==len(rc)==1,'Restored service archive marker absent')
    raw=promote.read_file(e,q,stage+'/result.zip',result/'restored-service.zip',int(rows[0][0]),rows[0][1])
    with zipfile.ZipFile(io.BytesIO(raw)) as zz:
        need(zz.testzip() is None and set(zz.namelist())=={'result.json','e850-platform-startup.log','e850-platform-startup.kmsg'} and len(zz.namelist())==3,'Restored service archive invalid');meta=json.loads(zz.read('result.json'));startup=zz.read('e850-platform-startup.kmsg')
    need(meta=={'boot':restored,'rc':0,'service':{'ActiveState':'active','ConditionResult':'yes','ExecMainStatus':'0','Result':'success','SubState':'exited'}} and rc==['0'],'Saved service failed')
    ctl.samples(m,a,d);ctl.faults(m,a,d)
    # The old guard's AFTER branch reads fresh startup records and environment.
    # Additionally confirm every separately staged file and authorization absence.
    s=promote.guard_source(base,expected,mf,required,restored,True).decode()
    s=f.once(s,"backup();print('DEFAULT_GUARD_PASS',flush=True)","for p,v in STAGED.items():need(P(p).resolve(strict=True)==P(p) and ident(p)==v,'Staged identity changed '+p)\nfor p in ABSENT:need(not os.path.lexists(p),'Unexpected authorization/unit '+p)\nbackup();print('DEFAULT_GUARD_PASS',flush=True)")
    # Fresh-startup monitor: anchor to the new actual service records, not old boot.
    s=f.once(s,"backup();print('DEFAULT_GUARD_PASS',flush=True)","mon=Monitor()\ntry:mon.drain();state();mon.drain()\nfinally:mon.close()\nbackup();print('DEFAULT_GUARD_PASS',flush=True)")
    # Promote guard Monitor references LAST/KMSG_SHA; bind to exact newly collected startup.
    records=prep.records(startup);need(records and records[0][0]==0,'Restored startup records invalid')
    s=f.once(s,'LAST='+str(promote.LAST)+'\n','LAST='+str(records[-1][0])+'\n');s=f.once(s,'KMSG_SHA='+repr(promote.KMSG_SHA),'KMSG_SHA='+repr(sha(startup)))
    vals={'STAGED':manifest,'ABSENT':(r.AUTH,'/opt/e850-residual-trial/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service')}
    s=''.join(n+'='+repr(v)+'\n' for n,v in vals.items())+s;compile(s,'restored final guard','exec')
    st='/run/'+result.name+'-restored-guard';out=ins.run_code(e,q,r15,st,s.encode(),timeout=120);ins.assert_rc(out,'DEFAULT_GUARD_PASS');rows=re.findall(r'(?m)^ENV_BACKUP (\d+) ([0-9a-f]{64})\s*$',out);need(rows==[('131072',sha(env))],'Restored saved env marker differs')
    raw=promote.read_file(e,q,st+'/boot1-env.bin',result/'after-boot1-env.bin',131072,sha(env));need(raw==env and promote.env_check(raw,saved,new)==[(0,5),(65536,4)],'Saved environment changed')
    note('OV_TRIAL_SAVED_PROFILE_RESTORE_PASS; no persistent promotion')

def session(result,log):
    f,ctx=context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x;a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    # Recovery must be explicitly confirmed before even authenticating sudo.
    need(confirm('RECOVERY-AVAILABLE','Independent physical access or tested remote hardware power/reset recovery is required. UART/ACM alone is not sufficient. If unavailable press Enter; no board I/O.'),'Independent recovery HOLD')
    a.host_guard();r20.uart_preflight(ctl,a)
    def child(mode,*args):
        r20.uart_preflight(ctl,a);subprocess.run(['sudo','-n','env','HOME='+str(Path.home()),'python3','-I',str(Path(__file__).resolve()),'--uart',mode,str(result),*args],check=True)
    child('trial');boot=f.native(m,a,d,prof['linux_args'],cold.BOOT);need(json.loads((result/'trial-boot.json').read_text())=={'boot':boot,'args':prof['linux_args']},'Trial boot changed')
    def approve(token):return confirm(token, 'Confirm cooling and recovery are still available. '+('Authorize exact staged OV driver initialization and two finite captures.' if token=='RUN-STAGED-OV' else 'Capture passed; authorize removal of trial authorization and prepare orderly saved-profile restoration.'))
    outcome=r.run_capture(t,prep,integration,r15,e,q,promote.read_file,approve,result,packet,prof,plan,manifest,boot,recovery_confirmed=True)
    need(outcome['boot']==boot and outcome['restore_ready'] is True and outcome['reboot_sent'] is False,'Restore readiness absent');f.jwrite(result/'capture-outcome.json',outcome)
    child('restore',boot);collect_restored(f,ctx,result,boot);note('OV_ACTUAL_TRIAL_COMPLETE; CSI overlap count='+str(outcome['csi_overlap'])+'; no promotion')

# ARM's published ODROID-N2+ Linux r38p0 package is a candidate only; the
# E850 kernel is r38p1, and platform/IOCTL compatibility is not established.
GPU_PACKAGE='BXODROIDN2PL-r38p0-01eac0.tar'
GPU_MD5='c74441c877495dfb92d9af786b75d2f0'
def review_gpu_package(p,result):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p and 0<p.stat().st_size<64*1024*1024,'Official Linux candidate file missing/unsafe '+str(p))
    raw=p.read_bytes();need(hashlib.md5(raw).hexdigest()==GPU_MD5,'ARM published package MD5 differs')
    tool=shutil.which('readelf');need(tool,'readelf unavailable; no package installation')
    report={'package':p.name,'bytes':len(raw),'md5':GPU_MD5,'sha256':sha(raw),'platform':'ODROID-N2+; E850 compatibility not established','kernel':'r38p1 vs candidate r38p0','candidates':{},'links':[],'nested_unreviewed':[],'actual_gpu_job':'NOT_RUN','installation':'HOLD'}
    total=0;count=0
    def invoke(tmp,opt):
        v=subprocess.run([tool,opt,str(tmp)],capture_output=True,timeout=20,env={**os.environ,'LC_ALL':'C'});need(v.returncode==0 and len(v.stdout)+len(v.stderr)<1024*1024,'ELF metadata failed/bound');return v.stdout.decode(errors='replace')
    with tempfile.TemporaryDirectory(prefix='e850-linux-mali-') as td:
        def visit(data,prefix='',depth=0):
            nonlocal total,count
            need(depth<=2,'Nested archive depth bound')
            with tarfile.open(fileobj=io.BytesIO(data),mode='r:*') as tar:
                names=set()
                for member in tar:
                    count+=1;need(count<=4096,'Archive entry bound');name=member.name;path=Path(name)
                    need(not path.is_absolute() and '..' not in path.parts and name not in names,'Unsafe/duplicate archive path');names.add(name)
                    label=prefix+name
                    if member.issym() or member.islnk():report['links'].append({'path':label,'target':member.linkname});continue
                    if member.isdir():continue
                    need(member.isfile() and 0<=member.size<=64*1024*1024,'Unsupported archive member '+label)
                    total+=member.size;need(total<=256*1024*1024,'Archive total bound')
                    low=path.name.lower()
                    if low.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.tar.bz2')):
                        if depth==2:report['nested_unreviewed'].append(label);continue
                        b=tar.extractfile(member).read();need(len(b)==member.size,'Short nested archive');visit(b,label+'!',depth+1);continue
                    if low.endswith(('.deb','.zip','.7z')):report['nested_unreviewed'].append(label);continue
                    if not any(s in low for s in ('mali','gles','opencl','egl','vulkan','gbm')):continue
                    stream=tar.extractfile(member);b=stream.read();need(len(b)==member.size,'Short candidate')
                    if b[:4]!=b'\x7fELF':continue
                    tmp=Path(td)/'elf';tmp.write_bytes(b)
                    head=invoke(tmp,'-h');dyn=invoke(tmp,'-d');vers=invoke(tmp,'-V')
                    needed=re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',dyn);soname=re.findall(r'\(SONAME\).*?\[([^\]]+)\]',dyn)
                    native=all(x in head for x in ('ELF64','AArch64','little endian'));android=any(x in {'libc.so','libm.so','libdl.so','liblog.so','libnativewindow.so','libcutils.so','libion_exynos.so'} or x.startswith('android.') for x in needed)
                    report['candidates'][label]={'bytes':len(b),'sha256':sha(b),'arm64':native,'needed':needed,'soname':soname,'glibc_versions':sorted(set(re.findall(r'\bGLIBC_\d+(?:\.\d+)+\b',vers))),'status':'NATIVE_GLIBC_CANDIDATE_ONLY' if native and not android and 'libc.so.6' in needed else 'NOT_ESTABLISHED'}
                    tmp.unlink()
        visit(raw)
    report['status']='ELF_METADATA_ONLY' if report['candidates'] else 'NO_ELF_CANDIDATE_FOUND'
    (result/'gpu-linux-package.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    note('GPU_LINUX_PACKAGE_REVIEW_COMPLETE; no install, execution or board I/O; candidate count='+str(len(report['candidates'])))

def gpu_main():
    need(os.geteuid()!=0,'Ordinary WSL user only');result=P/('e850-gpu-linux-package-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('x',encoding='utf-8',buffering=1) as log,contextlib.redirect_stdout(log):
        try:review_gpu_package(P/GPU_PACKAGE,result)
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e));rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):z.write(p,p.name)
    print((result/'session.log').read_text(),end='');note('UPLOAD ONLY '+str(out));return rc

def main():
    args=sys.argv[1:]
    if args==['--gpu-package']:return gpu_main()
    if len(args) in (3,4) and args[0]=='--uart':worker(Path(args[2]),args[1],args[3] if len(args)==4 else None);return 0
    need(os.geteuid()!=0 and args==['--run'],'Ordinary WSL user --run only when independent recovery is available')
    result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as e:
            s='STOP: '+str(e)+'; preserve state; no automatic retry, reset, unload or restore';note(s);log.write((s+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file() and not p.is_symlink():z.write(p,p.name)
    note('UPLOAD ONLY '+str(out));return rc

if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,file=sys.stderr);sys.exit(1)

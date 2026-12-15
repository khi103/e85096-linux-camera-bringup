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

def collect_restored(f,ctx,result,boot,retained=None):
    z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    restored=f.native(m,a,d,expected,boot);need(restored!=cold.BOOT and json.loads((result/'restored-boot.json').read_text())=={'boot':restored,'args':expected},'Restore native identity differs')
    q=lambda c,t=45:m.query(a,c,t);stage='/run/'+result.name+'-collect';src=''.join(n+'='+repr(v)+'\n' for n,v in {'REL':base.REL,'EXPECTED':expected,'OLD_BOOT':boot,'ORDER':list(required[:-1])}.items())+ins.COLLECT;compile(src,'restored service collector','exec')
    out=ins.run_code(e,q,r15,stage,src.encode(),timeout=240) if retained is None else retained
    rows=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',out);rc=re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',out);need(len(rows)==len(rc)==1,'Restored service archive marker absent')
    local=result/('restored-service.zip' if retained is None else 'restored-service.recovered.zip')
    raw=promote.read_file(e,q,stage+'/result.zip',local,int(rows[0][0]),rows[0][1])
    with zipfile.ZipFile(io.BytesIO(raw)) as zz:
        need(zz.testzip() is None and set(zz.namelist())=={'result.json','e850-platform-startup.log','e850-platform-startup.kmsg'} and len(zz.namelist())==3,'Restored service archive invalid');meta=json.loads(zz.read('result.json'));startup=zz.read('e850-platform-startup.kmsg')
    need(meta=={'boot':restored,'rc':0,'service':{'ActiveState':'active','ConditionResult':'yes','ExecMainStatus':'0','Result':'success','SubState':'exited'}} and rc==['0'],'Saved service failed')
    ctl.samples(m,a,d);ctl.faults(m,a,d)
    # The old guard's AFTER branch reads fresh startup records and environment.
    # Additionally confirm every separately staged file and authorization absence.
    s=promote.guard_source(base,expected,mf,required,restored,True).decode()
    if r.AUTH==CSI_DIR+'/authorized':
        s=csi_monitor(f,s)
    s=f.once(s,"backup();print('DEFAULT_GUARD_PASS',flush=True)","for p,v in STAGED.items():need(P(p).resolve(strict=True)==P(p) and ident(p)==v,'Staged identity changed '+p)\nfor p in ABSENT:need(not os.path.lexists(p),'Unexpected authorization/unit '+p)\nbackup();print('DEFAULT_GUARD_PASS',flush=True)")
    # Fresh-startup monitor: anchor to the new actual service records, not old boot.
    s=f.once(s,"backup();print('DEFAULT_GUARD_PASS',flush=True)","mon=Monitor()\ntry:mon.drain();state();mon.drain()\nfinally:mon.close()\nbackup();print('DEFAULT_GUARD_PASS',flush=True)")
    # Promote guard Monitor references LAST/KMSG_SHA; bind to exact newly collected startup.
    records=prep.records(startup);need(records and records[0][0]==0,'Restored startup records invalid')
    s=f.once(s,'LAST='+str(promote.LAST)+'\n','LAST='+str(records[-1][0])+'\n');s=f.once(s,'KMSG_SHA='+repr(promote.KMSG_SHA),'KMSG_SHA='+repr(sha(startup)))
    vals={'STAGED':manifest,'ABSENT':(r.AUTH,'/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service')}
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

# An isolated replacement pair for the approved CSI timing trial. Keep the
# previously installed trial, normal platform, DT and saved environment intact.
CSI_DIR='/opt/e850-ov-csi-test'
CSI_START=[146661,'3485b2173292deece9469b32075d81236c5d1f36404ce76e6fa6c2b2b3abdae8']
CSI_LAST=1826
CSI_FILES={'fimc-is.ko':(7644760,'b63d116493dd4478601115b9a8577a73d97b0b0d3eca6bf58c73a4d290e1eb8d'),
           'is-cis-ov5647.ko':(32144,'886aada9a43954bac16da17ee0a3ce4f60901f6f9f620cae692b67f5ca7a1340')}

def csi_files(f,plan,manifest):
    import runpy
    root=Path.home()/'.local/share/e850-evidence/ov-csi-chIVUmry'
    stage=Path(__file__).resolve().with_name('e850-stage-ov-trial.py')
    need(sha(stage.read_bytes())=='06bd064f2fbbefc20507695006813fb61b677bf68fe7cc7c06ba63bf128f6266','Changed staging helper')
    s=runpy.run_path(str(stage))
    old,_=s['profile'](*[checked(P/s[n],s[n+'_SHA'],128*1024*1024) for n in ('TAR','RELEASE')])
    need(json.loads(old['startup-plan.json'])==plan,'Prior startup plan differs')
    files={key:old[key] for key in ('startup.py','snapshot.ko')}
    for n,(size,h) in CSI_FILES.items():
        b=checked(root/n,h,size);need(len(b)==size,'Candidate length differs')
        files[n]=b
    updated=json.loads(old['startup-plan.json'])
    for name,path in [('fimc_is','fimc-is.ko'),('is_cis_ov5647','is-cis-ov5647.ko')]:
        v,=[item for item in updated['modules'] if item['name']==name]
        need(v['sha256']==('1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403' if name=='fimc_is' else '19f28b780ebbdb91d8aa64bc82716ab2a1ae3068fc9f8ce1aed2c5ce47238072'),'Previous module differs')
        v.update(path=path,local=True,bytes=CSI_FILES[path][0],sha256=CSI_FILES[path][1])
    files['startup-plan.json']=(json.dumps(updated,sort_keys=True,indent=2)+'\n').encode()
    added={CSI_DIR+'/'+n:f.ident(v) for n,v in files.items()}
    need(len(manifest)==19 and len(added)==5 and not set(added)&set(manifest),'Manifest collision')
    return files,updated,{**manifest,**added}

# Only a gap strictly inside the verified boot prefix can be
# reconstructed. All live bytes on both sides must equal that archive.
CSI_GAP="""            except BrokenPipeError:
                need(self.last is not None and self.last<LAST and not self.seen,'Uncovered log overrun')
                b=os.read(self.fd,65536)
                right=int(b.split(b',',2)[1])
                need(self.last+1<right<=LAST and b==self.old[right][1],'Missing right archive boundary')
                print('KMSG_ARCHIVE_BRIDGE',self.last+1,right-1,flush=True)
                self.last=right-1
"""
CSI_SCAN="""        for _,record in self.old:
            msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')
            need(not(re.search(FAULT,msg,re.I) and not re.search(BENIGN,msg)),'Archived kernel fault '+msg)
"""

def csi_monitor(f,s):
    s=f.once(s,'    def drain(self):',CSI_SCAN+'    def drain(self):')
    anchor='            except BlockingIOError:break\n'
    return f.once(s,anchor,anchor+CSI_GAP)

def csi_guard(f,ctx,boot,manifest,*,prefix=CSI_START,last=CSI_LAST):
    z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,initial,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    s=f.saved_guard(promote,base,expected,mf,required,manifest,prof,k,boot).decode()
    s=f.once(s,'LAST='+str(promote.LAST)+'\n','LAST='+str(last)+'\n')
    s=f.once(s,'KMSG_SHA='+repr(promote.KMSG_SHA),'KMSG_SHA='+repr(prefix[1]))
    s=f.once(s,'PREFIX_ID='+repr(f.ident(k)),'PREFIX_ID='+repr(prefix))
    s=csi_monitor(f,s)
    s=f.once(s,"for p in ('/opt/e850-residual-trial/ov5647/authorized',","for p in ("+repr(CSI_DIR+'/authorized')+",'/opt/e850-residual-trial/ov5647/authorized',")
    compile(s,'saved-csi','exec')
    return s

CSI_STAGE=r"""
import stat
d=P(DEST)
need(not os.path.lexists(d) and d.parent==P('/opt') and d.parent.resolve(strict=True)==d.parent,'Existing trial path')
need(d.parent.stat().st_uid==0 and not d.parent.stat().st_mode&0o022,'Unsafe /opt')
need(shutil.disk_usage(d.parent).free>128*1024*1024,'Insufficient free space')
tmp=P(TMP)
need(tmp.parent==P('/dev/shm') and tmp.resolve(strict=True)==tmp and stat.S_ISREG(tmp.stat().st_mode),'Unexpected transfer path')
need(any(x[1:3]==['/dev/shm','tmpfs'] for x in map(str.split,open('/proc/mounts'))),'Missing tmpfs')
need(tmp.stat().st_size==BLOB_ID[0] and tmp.stat().st_uid>=1000 and not tmp.stat().st_mode&0o077,'Unsafe incoming file')
with os.fdopen(os.open(tmp,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as incoming:
    need(stat.S_ISREG(os.fstat(incoming.fileno()).st_mode),'Not a regular file')
    blob=incoming.read(BLOB_ID[0]+1)
need([len(blob),hashlib.sha256(blob).hexdigest()]==BLOB_ID,'Wrong transfer bytes')
offset=0
parts={}
for n,(size,h) in ITEMS.items():
    need(n in ('startup.py','startup-plan.json','snapshot.ko','fimc-is.ko','is-cis-ov5647.ko'),'Unexpected file')
    b=blob[offset:offset+size]
    need(len(b)==size and hashlib.sha256(b).hexdigest()==h,'Wrong file '+n)
    parts[n]=b;offset+=size
need(offset==len(blob) and len(parts)==5,'Wrong inventory')
d.mkdir(mode=0o700)
for n,b in parts.items():
    with os.fdopen(os.open(d/n,os.O_CREAT|os.O_WRONLY|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as out:
        out.write(b);out.flush();os.fsync(out.fileno())
    need(ident(d/n)==ITEMS[n],'Staged file changed '+n)
fd=os.open(d,os.O_DIRECTORY|os.O_RDONLY)
try:os.fsync(fd)
finally:os.close(fd)
need(set(x.name for x in d.iterdir())==set(parts),'Unexpected extra files')
print('CSI_STAGE_READBACK_PASS',flush=True)
"""

def csi_transfer(blob,tmp):
    import runpy
    helper=Path(__file__).resolve().parents[1]/'desktop/install-remote.py'
    need(sha(helper.read_bytes())=='6c7008f494f3454222cb06a0c2108c5154d8ff0c4994b9c093b79ce447c8374d','Remote helper changed')
    remote=runpy.run_path(str(helper))
    cfg=remote['windows'](type('Win',(),{'POWERSHELL':'powershell.exe'}),r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
    cmd='test "$(id -u)" -ge 1000 && test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs && umask 077 && set -C && cat > '+tmp+' && sha256sum '+tmp
    r=subprocess.run(['ssh.exe','-T','-F',cfg,'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','e850',cmd],input=blob,capture_output=True,timeout=150)
    need(r.returncode==0 and r.stdout.split()==[sha(blob).encode(),tmp.encode()],'Private tmpfs transfer failed')
    return cfg

def csi_stage(f,ctx,result,files,boot):
    z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    blob=b''.join(files.values());tmp='/dev/shm/'+result.name
    vals=dict(TMP=tmp,DEST=CSI_DIR,BLOB_ID=f.ident(blob),ITEMS={n:f.ident(v) for n,v in files.items()})
    src=csi_guard(f,ctx,boot,manifest)+''.join(n+'='+repr(v)+'\n' for n,v in vals.items())+CSI_STAGE
    compile(src,'stage-csi','exec')
    cfg=csi_transfer(blob,tmp)
    q=lambda c,t=45:m.query(a,c,t)
    out=ins.run_code(e,q,r15,'/run/'+result.name+'-stage',src.encode(),timeout=180)
    ins.assert_rc(out,'CSI_STAGE_READBACK_PASS')
    need(out.splitlines().count('CSI_STAGE_READBACK_PASS')==1 and out.splitlines().count('OV_SAVED_PREBOOT_GUARD_PASS')==1,'Missing stage markers')
    subprocess.run(['ssh.exe','-T','-F',cfg,'-o','BatchMode=yes','e850','test "$(sha256sum '+tmp+' | cut -d" " -f1)" = '+sha(blob)+' && unlink '+tmp],check=True,timeout=20)
    note('CSI_PAIR_STAGED_INACTIVE_READBACK_PASS')

def csi_boot_digest():
    raw=checked(P/'e850-wifi-cold-observe-20261215-142130-77f63c3cb86f.zip','a517f57fdff9ef8bc82aa5669e61ed446bfbfc0ab820f5174ff223c00a76a8ca',1024*1024)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'Cold evidence CRC')
        return json.loads(z.read('summary.json'))['boot_sha256']

def csi_stage_main():
    f,ctx=context();z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    files,updated,combined=csi_files(f,plan,manifest)
    result=Path.home()/'.local/share/e850-evidence'/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex())
    result.mkdir(mode=0o700)
    note('PRIVATE '+result.name)
    with (result/'stage.log').open('xb') as log, (result/'steps.log').open('x') as steps, contextlib.redirect_stdout(steps):
        a.LOG=log
        boot=f.native(m,a,d,expected)
        need(sha(boot.encode())==csi_boot_digest(),'Changed active boot')
        ctl.samples(m,a,d);ctl.faults(m,a,d)
        csi_stage(f,ctx,result,files,boot)
    note('CSI_STAGE_CONFIRMED; no activation or reboot')

def deferred_finite(f,raw):
    """One fresh pair at a time. Keep the four mappings until after STREAMOFF."""
    need(sha(raw)=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b','Finite source differs')
    s=raw.decode()
    s=f.once(s,'    for i in range(n):\n        vc.qbuf(i);ldr.qbuf(i);',
        '    ready=[]\n    for i in range(n):\n        queued_ns=time.monotonic_ns()\n        vc.qbuf(i);ldr.qbuf(i);')
    read="b=vc.bufs[idx][0][1][:];f=out/f'frame_{len(frames)}.raw';f.write_bytes(b);m=raw_metrics(b);m.update(name=f.name,buffer=idx,flags=flags,bytesused=used);frames.append(m);print('VC0_DQBUF',idx,hex(flags),used,m['sha256'],flush=True)"
    s=f.once(s,read,"vc_status=(idx,flags,used,time.monotonic_ns())")
    s=f.once(s,"    need(len({f['pixel_sha256'] for f in frames})==n,'Duplicate RAW pixel payloads');rc=0",
        """        ready.append((*vc_status,queued_ns,time.monotonic_ns()))
    need(ldone==vdone==set(range(n)) and [r[0] for r in ready]==list(range(n)),'Incomplete drain')
    rc=0""")
    # No buffer is requeued. On failure skip export and preserve the original
    # close path, including the SIGTERM and kernel-monitor contracts.
    anchor='    for node in (ldr,vc):\n        if node is not None:'
    s=f.once(s,anchor,"""    if rc==0 and not errors:
        try:
            for idx,flags,used,vc_ns,queued_ns,done_ns in ready:
                b=vc.bufs[idx][0][1][:]
                m=raw_metrics(b)
                f=out/f'frame_{idx}.raw'
                with f.open('xb') as fp:need(fp.write(b)==len(b),'Short frame write')
                m.update(name=f.name,buffer=idx,flags=flags,bytesused=used,
                         queued_ns=queued_ns,vc_ns=vc_ns,done_ns=done_ns)
                frames.append(m)
                print('VC0_DQBUF',idx,hex(flags),used,m['sha256'],flush=True)
            need(len({f['pixel_sha256'] for f in frames})==n,'Duplicate RAW pixel payloads')
        except BaseException as e:errors.append('Frame export: '+str(e))
"""+anchor)
    compile(s,'finite deferred export','exec')
    return s.encode()

def csi_bind(f,ctx,boot,*,defer=False):
    z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    prefix,last=CSI_START,CSI_LAST
    if defer:
        prior=Path.home()/'.local/share/e850-evidence/e850-ov-trial-20261215-155945-08f310'
        need(prior.resolve(strict=True)==prior and prior.stat().st_uid==0 and not prior.stat().st_mode&0o077,'Unsafe prior session')
        raw=checked(prior/'restored-service.recovered.zip','fc1d033426889cc97fe388cd32273ea2241b34749dd3e24a41a9bf6a905a2707',38845)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            need(archive.testzip() is None and json.loads(archive.read('result.json'))['boot']==boot,'Not the restored boot')
            start=archive.read('e850-platform-startup.kmsg')
        prefix=f.ident(start)
        last=prep.records(start)[-1][0]
        need(prefix==[147402,'ae7db45aa2327170fdaa89e31c9e4617b290e759e2ee208425c25fc8d416877c'] and last==1833 and checked(prior/'after-boot1-env.bin',sha(env),131072)==env,'Invalid restored prefix or environment')
    else:
        need(sha(boot.encode())==csi_boot_digest(),'Wrong starting boot')
    files,updated,combined=csi_files(f,plan,manifest)
    need(integration.verify_profile(prof,updated,new)==prof['uboot_args'],'CSI boot changed')
    need(sha(b''.join(files.values()))=='7b53e857e6aca53516dacab0669f7676d3817268d573c0a2060f2c66711e43a1','Stage mismatch')
    stage=Path.home()/'.local/share/e850-evidence/e850-ov-trial-20261215-155537-4b7469/stage.log'
    checked(stage,'b73b4a54e243a90949a65af3f43b5a7179c4191122aa44d5ad80620ddb990d45',65536)
    original=checked(P/t.READY/'capture-target.py',t.PAYLOAD_ID[1],65536)
    old=t.literals(original,{'OLD_BOOT','OPTDIR','MANIFEST','FINITE','FINITE_ID','EXTRA_FAULT'})
    need(old['OPTDIR']+'/authorized'==r.AUTH and all(manifest.get(n)==v for n,v in old['MANIFEST'].items()),'Original payload differs')
    s=original.decode()
    updates=dict(OLD_BOOT=boot,OPTDIR=CSI_DIR,MANIFEST=combined)
    if defer:
        need(f.ident(old['FINITE'])==old['FINITE_ID'],'Original finite identity')
        finite=deferred_finite(f,old['FINITE'])
        updates.update(FINITE=finite,FINITE_ID=f.ident(finite))
    for key,value in updates.items():
        s=f.once(s,key+'='+repr(old[key])+'\n',key+'='+repr(value)+'\n')
    payload=s.encode()
    bound=t.literals(payload,set(old))
    need(bound==dict(old,**updates),'Finite capture binding changed')
    need(t.OLD_BOOT==r.OLD_BOOT==cold.BOOT==old['OLD_BOOT'],'Inconsistent historical boot')
    prev=r.AUTH
    r.AUTH=CSI_DIR+'/authorized'
    r.AUTH_SOURCE=f.once(r.AUTH_SOURCE,"for p in ('/opt/e850-residual-trial/dvs/authorized',","for p in ("+repr(prev)+",'/opt/e850-residual-trial/dvs/authorized',")
    t.TRANSFER=f.once(t.TRANSFER,"not os.path.lexists("+repr(prev)+")","not os.path.lexists("+repr(prev)+") and not os.path.lexists("+repr(r.AUTH)+")")
    t.OLD_BOOT=r.OLD_BOOT=cold.BOOT=boot
    prior_id=t.PAYLOAD_ID
    t.PAYLOAD_ID=f.ident(payload)
    transfer=t.packet(payload,prof['linux_args'])
    r.PACKET_ID=f.ident(transfer)
    wire=t.literals(transfer,{'OLD_BOOT','EXPECTED','FILES','IDS'})
    need(wire['OLD_BOOT']==boot and wire['EXPECTED']==updated['bootargs'] and wire['FILES']['capture-target.py']==payload and wire['IDS']['capture-target.py']==t.PAYLOAD_ID,'Transfer mismatch')
    orig=f.restore_guard
    def restore(*args):
        data=orig(*args).decode()
        data=f.once(data,'PAYLOAD_ID='+repr(prior_id)+'\n','PAYLOAD_ID='+repr(t.PAYLOAD_ID)+'\n')
        compile(data,'CSI restore','exec')
        return data.encode()
    f.restore_guard=restore
    common=dict(BOOT=boot,EXPECTED=prof['linux_args'],MANIFEST=combined,ENV_SHA=r.ENV_SHA,AUTH=r.AUTH,AUTH_BYTES=r.AUTH_BYTES)
    for code in (r.source(r.AUTH_SOURCE,**common),r.source(r.RESTORE_SOURCE,**common,ROOT='/run/check',PAYLOAD_ID=t.PAYLOAD_ID,KMSG_ID=f.ident(k)),restore(r,combined,prof,boot,Path('check'),k)):
        compile(code,'bound target','exec')
    updated_ctx=((t,r,cold,prep,integration,r15,prof,updated,combined,transfer,k),promote,ins,x,mf,new,env)
    return updated_ctx,csi_guard(f,ctx,boot,combined,prefix=prefix,last=last).encode()

def csi_cycle(review,*,defer=False):
    need(os.geteuid()==0,'Use approved WSL administrative invocation')
    os.umask(0o077)
    f,ctx=context()
    z,promote,ins,x,mf,new,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    private=Path.home()/'.local/share/e850-evidence'
    result=private/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex())
    result.mkdir(mode=0o700)
    note('PRIVATE '+result.name)
    console=sys.stdout
    def phase(text):print(text,file=console,flush=True)
    with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
        a.LOG=log
        a.host_guard();ctl.uart_guard(a,as_root=True)
        boot=f.native(m,a,d,expected)
        ctx,src=csi_bind(f,ctx,boot,defer=defer)
        z=ctx[0]
        t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
        q=lambda c,t=45:m.query(a,c,t)
        for args in (expected,prof['linux_args']):
            ps=f.reboot_code(ctl,m,a,default,saved,args,boot)
            need(ps.count('ORDERLY_REBOOT_REQUEST_SENT')==1 and ps.count('systemctl reboot'+chr(96)+'r')==1 and len(base64.b64encode(ps.encode('utf-16-le')))<24000,'Reboot guard differs')
        phase('CSI_BIND_PASS '+sha(src)+' '+sha(packet))
        if review:return
        if defer:e.CHUNK=12288
        ctl.samples(m,a,d);ctl.faults(m,a,d)
        stage='/run/'+result.name+'-preboot'
        out=ins.run_code(e,q,r15,stage,src,timeout=150)
        ins.assert_rc(out,'OV_SAVED_PREBOOT_GUARD_PASS')
        need(out.splitlines().count('OV_SAVED_PREBOOT_GUARD_PASS')==1 and re.findall(r'(?m)^ENV_BACKUP (\d+) ([0-9a-f]{64})\s*$',out)==[('131072',sha(env))],'Backup marker changed')
        raw=promote.read_file(e,q,stage+'/boot1-env.bin',result/'before-boot1-env.bin',131072,sha(env))
        need(raw==env and promote.env_check(raw,saved,new)==[(0,5),(65536,4)],'Actual recovery input differs')
        ctl.uart_guard(a,as_root=True)
        phase('SAVED_AND_RECOVERY_VERIFIED; entering approved volatile boot')
        with f.serial(a) as fd:f.trial_boot(m,a,b,ctl,d,default,saved,new,resume,integration,prof,plan,expected,boot,fd)
        fresh=f.native(m,a,d,prof['linux_args'],boot)
        f.jwrite(result/'trial-boot.json',{'boot':fresh,'args':prof['linux_args']})
        phase('FRESH_TRIAL_BOOT_VERIFIED; limited capture')
        allowed=iter(('RUN-STAGED-OV','RESTORE-SAVED-OV'))
        def approved(token):
            ctl.uart_guard(a,as_root=True)
            return next(allowed,None)==token
        outcome=r.run_capture(t,prep,integration,r15,e,q,promote.read_file,approved,result,packet,prof,plan,manifest,fresh,recovery_confirmed=True)
        need(outcome['boot']==fresh and outcome['restore_ready'] is True and outcome['reboot_sent'] is False,'Restore not ready')
        f.jwrite(result/'capture-outcome.json',outcome)
        restore_preboot(f,ctx,result,fresh)
        ctl.uart_guard(a,as_root=True)
        phase('CAPTURE_AND_CLEANUP_VERIFIED; overlap='+str(outcome['csi_overlap'])+'; restoring saved profile')
        code=f.reboot_code(ctl,m,a,default,saved,prof['linux_args'],fresh)
        with f.serial(a) as fd:passive_restore(a,code,cold,expected,fd)
        restored=f.native(m,a,d,expected,fresh)
        need(restored!=boot,'Saved boot not fresh')
        f.jwrite(result/'restored-boot.json',{'boot':restored,'args':expected})
        if defer:e.CHUNK=4096
        collect_restored(f,ctx,result,fresh)
        phase('CSI_TRIAL_SAVED_RESTORE_PASS; no promotion')

def csi_return(review):
    # Resume only the failed download. No boot, authorization or capture here.
    need(os.geteuid()==0,'WSL administrative read of private session required')
    os.umask(0o077)
    result=Path.home()/'.local/share/e850-evidence/e850-ov-trial-20261215-155945-08f310'
    need(result.resolve(strict=True)==result and result.stat().st_uid==0 and not result.stat().st_mode&0o077,'Unsafe private session')
    log=checked(result/'session.log','70f28888e16ff719596c37da59f50a90aa027a16115f086d6e85f5f2b20bc4ad',2000000)
    trial=json.loads(checked(result/'trial-boot.json','00c6f8ca467c5f3bce5ac5ac6cf21f9ede5e15862ee429df2f48fdefba45cdd8',1024))
    restored=json.loads(checked(result/'restored-boot.json','243aeebb1775635c52858caecca9380fe5e4151ab55f118d1e09184e43e9e192',1024))
    outcome=json.loads(checked(result/'capture-outcome.json','2c37ce8f511a1ce2c5653174517dc4e50a66d49438a90ba3c943571e417121ab',1024))
    checked(result/'target-result.zip','737720472b8a2e1aff7e51adcb5830ac19b453699a36589b89ee8517c542dc98',833822)
    ids=set(re.findall(rb'(?m)^([a-f0-9-]{36})\s*$',log))
    fresh=trial['boot']
    need(len(ids)==3 and fresh!=restored['boot'] and {fresh.encode(),restored['boot'].encode()}<=ids and outcome['boot']==fresh and outcome['restore_ready'] is True and outcome['reboot_sent'] is False,'Wrong trial')
    old,=ids-{fresh.encode(),restored['boot'].encode()}
    pos=log.rfind(b'AUTONOMOUS_ARCHIVE ')
    tail=log[pos:].decode('ascii',errors='replace')
    need(pos>0 and tail.splitlines()[0]=='AUTONOMOUS_ARCHIVE 38845 fc1d033426889cc97fe388cd32273ea2241b34749dd3e24a41a9bf6a905a2707' and tail.splitlines().count('AUTONOMOUS_RC=0')==1,'Missing archive')
    f,ctx=context()
    ctx,_=csi_bind(f,ctx,old.decode())
    z,promote,ins,x,mf,new,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(trial['args']==z[6]['linux_args'] and restored['args']==expected and checked(result/'before-boot1-env.bin',sha(env),131072)==env,'Profile mismatch')
    e.CHUNK=4096
    if review:
        compile(csi_monitor(f,promote.guard_source(base,expected,mf,required,restored['boot'],True).decode()),'monitor','exec')
        try:e.chunk(tail,0,24576)
        except RuntimeError as exc:need(str(exc)=='Chunk content differs','Unexpected failure')
        else:raise RuntimeError('Corruption not detected')
        block=env[:e.CHUNK]
        frame='E850_CHUNK 0 4096 '+sha(block)+'\n'+''.join('E850D '+base64.b64encode(block[i:i+48]).decode()+'\n' for i in range(0,len(block),48))+'E850_END 0\n'
        need(e.chunk(frame,0,e.CHUNK)==block,'Small chunk contract')
        note('CSI_RETURN_REVIEW_PASS')
        return
    with (result/'return.log').open('xb') as raw,(result/'return-progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
        a.LOG=raw
        a.host_guard()
        collect_restored(f,ctx,result,fresh,tail)
    note('CSI_TRIAL_SAVED_RESTORE_PASS; retained return archive verified')

def main():
    args=sys.argv[1:]
    if args in (['--review-deferred-capture'],['--approved-deferred-capture']):
        csi_cycle(args==['--review-deferred-capture'],defer=True)
        return 0
    if args in (['--review-csi-return'],['--collect-csi-return']):
        csi_return(args==['--review-csi-return'])
        return 0
    if args in (['--review-csi-cycle'],['--approved-csi-cycle']):
        csi_cycle(args==['--review-csi-cycle'])
        return 0
    if args==['--stage-approved-csi-pair']:
        need(os.geteuid()!=0,'Stage from ordinary WSL user')
        csi_stage_main()
        return 0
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

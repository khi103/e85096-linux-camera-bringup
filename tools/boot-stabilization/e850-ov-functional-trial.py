#!/usr/bin/env python3
"""One approved staged OV trial and guarded saved-profile restoration.
Requires independent physical/remote hardware recovery. No saveenv, force reset,
module unloading, camera promotion, or automatic retry. Reuses exact host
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

def uart_record_boundary(end):
    # R02: a UART read may stop immediately before the closing bracket.
    # Only defer this incomplete record. Final kernel_ok sees the full text.
    def complete(text,mode):
        tail=text.rsplit('\n',1)[-1]
        if re.fullmatch(r'\s*\[\s*\d+\.\d+\]\s*(?:\[[^]\r\n]*\]\s*)?dpm: run \[default\] at \[el1_serror',tail):
            return end(text[:-len(tail)],mode)
        return end(text,mode)
    return complete

def context():
    f=load();record,inv=reviewed(checked(P/EVIDENCE,EVIDENCE_SHA,1024*1024));ctx=f.context();z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(record['packet']==f.ident(packet) and record['expected_args']==prof['linux_args'] and len(manifest)==record['manifest_entries'] and record['saved_env_sha256']==sha(env),'Actual WSL profile changed')
    verify_inventory(inv,f.source_inventory(x))
    m.kernel_end=uart_record_boundary(m.kernel_end)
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

def passive_restore(a,code,cold,expected,fd,*,shutdown=False):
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
            if (cold.shutdown_evidence(buf) if shutdown else cold.boot_evidence(buf,expected)):ready=True;break
        raw,_=p.communicate(timeout=8);out=raw.decode(errors='replace');a.note(out+'\nRC='+str(p.returncode))
        marker='ORDERLY_POWEROFF_REQUEST_SENT' if shutdown else 'ORDERLY_REBOOT_REQUEST_SENT'
        need(p.returncode==0 and marker in out,'Orderly request not confirmed')
        if shutdown:
            need(ready and cold.shutdown_evidence(buf),'Missing clean poweroff evidence; do not disconnect')
            a.note('ORDERLY_POWEROFF_OBSERVED')
            return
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

def restored_records(raw,restored,rc):
    """Accept only full success. Diagnose a pre-monitor STOP separately."""
    with zipfile.ZipFile(io.BytesIO(raw)) as zz:
        names=set(zz.namelist())
        common={'result.json','e850-platform-startup.log'}
        need(zz.testzip() is None and len(names)==len(zz.namelist()) and
             names in (common,common|{'e850-platform-startup.kmsg'}),'Restored service archive invalid')
        meta=json.loads(zz.read('result.json'))
        need(meta.get('boot')==restored,'Restored service boot differs')
        if names==common:
            need(rc==['1'] and meta.get('rc')==1 and meta.get('service',{}).get('ActiveState')=='failed',
                 'Missing startup kernel log without confirmed service failure')
            log=zz.read('e850-platform-startup.log')
            reason=re.fullmatch(rb'STOP: Temperature STOP (LITTLE0|LITTLE1|G3D)(?: mC=(-?\d+))?\s*',log)
            if reason:
                raise RuntimeError('Pre-monitor temperature STOP '+reason[1].decode()+
                                   ' mC='+(reason[2] or b'unrecorded').decode())
            raise RuntimeError('Service failed before kernel archive; inspect private startup log')
        return meta,zz.read('e850-platform-startup.kmsg')

def collect_restored(f,ctx,result,boot,retained=None,*,itmon_return=False,cached_pair=False,review=False,opp=False):
    z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    if cached_pair:
        need(result.name=='e850-itmon-boot-1be8c2af6c' and retained is None and not itmon_return,'pair checkpoint')
        restored=json.loads(checked(result/'restored-boot.json','7144819db5078dba106201d2549ce4f6d38dc0c01739e375fea745de5f4af437',484))['boot']
        log=checked(result/'session.log','6dc956bc0bb21794d611fe649e30cb895deebfc19654eaf714ccec22a056605a',281418)
        need(restored!=boot and b'RuntimeError: temperature before handoff' in log,'wrong retained boot')
        if opp:
            need(review,'never resume an old handoff for OPP')
            checked(result/'itmon.txt','472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48',23)
            need(checked(result/'after-boot1-env.bin',sha(env),131072)==env,'historical environment')
        else:
            need(not any((result/p).exists() for p in ('itmon.txt','after-boot1-env.bin')),'handoff already completed')
    else:
        need(not review,'review requires a cache')
        restored=f.native(m,a,d,expected,boot)
    need(restored!=cold.BOOT and json.loads((result/'restored-boot.json').read_text())=={'boot':restored,'args':expected},'Restore native identity differs')
    q=lambda c,t=45:m.query(a,c,t);stage='/run/'+result.name+'-collect';src=''.join(n+'='+repr(v)+'\n' for n,v in {'REL':base.REL,'EXPECTED':expected,'OLD_BOOT':boot,'ORDER':list(required[:-1])}.items())+ins.COLLECT;compile(src,'restored service collector','exec')
    if cached_pair:
        raw=checked(result/'restored-service.zip','5ebc02c818447bd44ec94b44f44144ed40db5853e00c00005ce28481faa52b79',39384)
        rc=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE 39384 '+sha(raw)+r'\s+AUTONOMOUS_RC=(\d+)\s*$',log.decode(errors='replace'))
    else:
        out=ins.run_code(e,q,r15,stage,src.encode(),timeout=240) if retained is None else retained
        rows=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',out);rc=re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',out);need(len(rows)==len(rc)==1,'Restored service archive marker absent')
        local=result/('restored-service.zip' if retained is None else 'restored-service.recovered.zip')
        raw=promote.read_file(e,q,stage+'/result.zip',local,int(rows[0][0]),rows[0][1])
    meta,startup=restored_records(raw,restored,rc)
    need(meta=={'boot':restored,'rc':0,'service':{'ActiveState':'active','ConditionResult':'yes','ExecMainStatus':'0','Result':'success','SubState':'exited'}} and rc==['0'],'Saved service failed')
    if not review:
        if cached_pair:need(f.native(m,a,d,expected,boot)==restored,'live pair boot changed')
        ctl.samples(m,a,d);ctl.faults(m,a,d)
    # The old guard's AFTER branch reads fresh startup records and environment.
    # Additionally confirm every separately staged file and authorization absence.
    s=promote.guard_source(base,expected,mf,required,restored,True).decode()
    if result.name.startswith(('e850-i2c-boot-','e850-platform-boot-','e850-itmon-')):
        need(b'modalias failure on /acpm_mfd_bus@11A50000/but_zones' not in startup,'I2C error persists')
        post=I2C_POST
        if result.name.startswith(('e850-platform-boot-','e850-itmon-')):
            post=f.once(post,"need(not P('/sys/module/debug_snapshot_debug_kinfo').exists(),'unexpected provider reload')",
                        "need(P('/etc/systemd/system/multi-user.target.wants/e850-debug-kinfo.service').resolve(strict=True)==P('/etc/systemd/system/e850-debug-kinfo.service'),'provider enable link')")
        if result.name.startswith('e850-itmon-'):
            post+='TRIAL='+repr(result.name.startswith('e850-itmon-boot-'))+'\n'+itmon_health(f,itmon_return)+ITMON_POST
        s=f.once(s,"backup();print('DEFAULT_GUARD_PASS',flush=True)",post+"backup();print('DEFAULT_GUARD_PASS',flush=True)")
    if r.AUTH==CSI_DIR+'/authorized':
        s=csi_monitor(f,s)
    s=f.once(s,"backup();print('DEFAULT_GUARD_PASS',flush=True)","for p,v in STAGED.items():need(P(p).resolve(strict=True)==P(p) and ident(p)==v,'Staged identity changed '+p)\nfor p in ABSENT:need(not os.path.lexists(p),'Unexpected authorization/unit '+p)\nbackup();print('DEFAULT_GUARD_PASS',flush=True)")
    # Fresh-startup monitor: anchor to the new actual service records, not old boot.
    watch="mon=Monitor()\ntry:mon.drain();state();mon.drain()\nfinally:mon.close()\n"
    if result.name.startswith('e850-itmon-'):
        watch=watch.replace('state();mon.drain()', 'wait_thermal(mon);mon.drain()')
    if opp:
        need(result.name.startswith('e850-itmon-boot-') and not itmon_return,'OPP binding')
        watch='ENV_SHA='+repr(sha(env))+'\n'+opp_measure(f,base)+f.once(watch,'wait_thermal(mon);mon.drain()',
            "wait_thermal(mon);mon.drain();backup();measure_opp(mon);mon.drain()")
        s=f.once(s,"backup();print('DEFAULT_GUARD_PASS',flush=True)",watch+"print('DEFAULT_GUARD_PASS',flush=True)")
    else:
        s=f.once(s,"backup();print('DEFAULT_GUARD_PASS',flush=True)",watch+"backup();print('DEFAULT_GUARD_PASS',flush=True)")
    if cached_pair or opp:
        need(s.count('AFTER=True\n')==1 and s.split('if AFTER:')[-1].count('mon=Monitor()')==2 and
             s.count('wait_thermal(mon)')==(3 if opp else 2) and 'check_handoff(' not in s,'one handoff monitor')
    # Promote guard Monitor references LAST/KMSG_SHA; bind to exact newly collected startup.
    records=prep.records(startup);need(records and records[0][0]==0,'Restored startup records invalid')
    s=f.once(s,'LAST='+str(promote.LAST)+'\n','LAST='+str(records[-1][0])+'\n');s=f.once(s,'KMSG_SHA='+repr(promote.KMSG_SHA),'KMSG_SHA='+repr(sha(startup)))
    vals={'STAGED':manifest,'ABSENT':(r.AUTH,'/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service')}
    s=''.join(n+'='+repr(v)+'\n' for n,v in vals.items())+s;compile(s,'restored final guard','exec')
    if itmon_return:
        need(result.name.startswith('e850-itmon-boot-') and sha(startup)=='d88bdc514c223618635aaa2849153a4fa833ddf1f057444a5877baf8ec752ff2','trial startup')
        s=f.once(s,"backup();print('DEFAULT_GUARD_PASS',flush=True)",ITMON_DISK+"backup();print('DEFAULT_GUARD_PASS',flush=True)")
        compile(s,'trial return guard','exec')
    if review:
        need(not any(x in s for x in ('systemctl reboot','saveenv','insmod ','poweroff','renameat2')),'readback only')
        note('PAIR_POST_REVIEW '+sha(s.encode())+' '+str(len(s.encode())))
        return
    st='/run/'+result.name+('-handoff-shared' if cached_pair else '-restored-guard')
    out=ins.run_code(e,q,r15,st,s.encode(),timeout=150);ins.assert_rc(out,'DEFAULT_GUARD_PASS');rows=re.findall(r'(?m)^ENV_BACKUP (\d+) ([0-9a-f]{64})\s*$',out);need(rows==[('131072',sha(env))],'Restored saved env marker differs')
    if result.name.startswith('e850-itmon-'):
        row,=re.findall(r'(?m)^ITMON_OBSERVED [01] [01] [0-9]+ [0-9]+\s*$',out)
        note(row.strip())
        (result/'itmon.txt').write_text(row.strip()+'\n')
    raw=promote.read_file(e,q,st+'/boot1-env.bin',result/'after-boot1-env.bin',131072,sha(env));need(raw==env and promote.env_check(raw,saved,new)==[(0,5),(65536,4)],'Saved environment changed')
    if opp:
        need(out.splitlines().count('TABLE_READBACK 237')==1,'table evidence')
        (size,h),=re.findall(r'(?m)^CPU_REPORT (\d+) ([a-f0-9]{64})\s*$',out)
        promote.read_file(e,q,st+'/cpu.json',result/'cpu.json',int(size),h)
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

TMU_TARGET=r'''
import ast,ctypes,hashlib,io,os,re,runpy,subprocess
from pathlib import Path as P
def need(ok,reason):
    if not ok:raise RuntimeError(reason)
def digest(b):return hashlib.sha256(b).hexdigest()
def verify(path,h,mode=0o644):
    s=path.lstat()
    need(path.resolve(strict=True)==path and path.is_file() and
         (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and s.st_size<=8388608,'unsafe '+path.name)
    b=path.read_bytes()
    need(digest(b)==h,'identity '+path.name)
    return b
def bind_hdmi(source,old,new):
    line,=[x for x in source.splitlines() if x.startswith('MANIFEST=')]
    need(ast.literal_eval(line.partition('=')[2])==old,'HDMI baseline')
    out=source.replace(line,'MANIFEST='+repr(new))
    compile(out,'HDMI startup','exec')
    return out.encode()
def ctl(*args):
    return subprocess.check_output(['systemctl',*args],text=True,timeout=100).strip()
def put(p,b):
    with p.open('xb') as f:
        f.write(b);f.flush();os.fchmod(f.fileno(),0o644);os.fsync(f.fileno())
    verify(p,digest(b))
def preflight(ns):
    ns['state'](True);ns['dt_preflight']();ns['files']()
    need(all(ns['live'](n) for n in ns['PLAN']['baseline']),'baseline')
    need(not any((P('/sys/module')/n).exists() for n in order),'partial module start')
    need(not P('/sys/class/net/wlan0').exists(),'WLAN already present')
    need(health['root_healthy'](),'root health')
    cls=ns['Monitor'];mon=cls.__new__(cls)
    mon.raw=io.BytesIO();mon.text=[];mon.last=None
    mon.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
    try:
        os.lseek(mon.fd,0,0);mon.drain();raw=mon.raw.getvalue()
        need(raw.startswith(previous) and not health['STORAGE_FAULT'].search(raw),'kernel evidence')
        need(raw.count(b'Unexpected interrupt latency')==1,'storage event count')
        event,=re.findall(rb'(?m)^4,\d+,\d+,-;dwmmc_exynos 12100000\.dwmmc0: Unexpected interrupt latency\n(?: .*\n)*',raw)
        need(health['early_storage_event'](event,raw[:raw.index(event)],previous),'storage history')
    finally:mon.close()
def execute():
    global previous,health
    need(os.geteuid()==0 and digest(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode())==boot,'boot')
    root=P('/opt/e850-platform');units=P('/etc/systemd/system')
    hd=P('/opt/e850-hdmi-init/startup.py');wl=P('/usr/local/libexec/e850-wlan-boot.py')
    stage=P(__file__).resolve().parent
    need(stage.parent==P('/run') and re.fullmatch('e850-tmu-restore-[0-9a-f]{10}',stage.name),'stage')
    backup=P('/opt')/stage.name
    need(not os.path.lexists(backup) and root.resolve(strict=True)==root and
         set(p.name for p in root.iterdir())==set(old)-{'e850-platform.service'},'deployment')
    need(os.statvfs(root).f_bavail*os.statvfs(root).f_frsize>67108864,'space')
    need(P('/sys/block/mmcblk0boot1/force_ro').read_text().strip()=='1','boot1 RO')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(digest(f.read(131072))==envsha,'boot1 identity')
    gui,=(units/'multi-user.target.wants').glob('e850-desktop@*.service')
    need(gui.is_symlink() and gui.resolve(strict=True)==units/'e850-desktop@.service','desktop instance')
    for unit,state in [('e850-platform','failed'),('e850-hdmi-init','failed'),('e850-wifi','inactive'),
                       ('e850-remote-dns','failed'),('e850-tailscaled','inactive'),('e850-access','inactive'),
                       ('wpa_supplicant@wlan0','inactive'),(gui.name,'inactive')]:
        need(ctl('show','-p','ActiveState','--value',unit)==state,'service state')
    need(not list(P('/run/e850-hdmi-init').iterdir()),'HDMI stage occupied')
    verify(units/'e850-wifi.service','764c3a412469036d13263a964e660d22107f3089abcf2056fdd2192e5433364c')
    verify(units/'e850-wifi.service.d/20-verified-init.conf','73d6e2fe50d00d5d2f58aa5286bb1f10f1aad28d28e341e5999e05e8631a0f5c')
    verify(units/'e850-hdmi-init.service','2cb2dc69c6527c08c1534c3a16da0adc882cc2aa14e208551b0c80f563442ca2')
    verify(wl,'454de00a5ec426ca2b1627f97cc5293ca016df8df95ad0cf53f1f9f5bbbc47eb')
    hdbytes=bind_hdmi(verify(hd,'31cbf7d2259c7705d228da36f6bdeba26b163ab49175419b2c99c0b361d90862').decode(),old,new)
    def check(base,manifest):
        for n,(size,h) in manifest.items():
            b=verify((units if n.endswith('.service') else base)/n,h,0o600 if n=='authorized' else 0o644)
            need(len(b)==size,'length')
    check(root,old)
    logs={'e850-platform-startup.kmsg':'261a3741bf109f38f086530a1c405449f0f1a231ce63c9102adaaef77d9dd3f9',
          'e850-platform-startup.log':'24508ee2486a09b5ff774543a58a7d786216c3cc0074a3aebf478a93655d968a',
          'e850-hdmi-init.log':'4576ead6568d16b255ad4e0d0d04818d01a4e9da8b45a7bdef30c3fbea7c4b6f'}
    previous=verify(P('/run/e850-platform-startup.kmsg'),logs['e850-platform-startup.kmsg'])
    for n,h in logs.items():verify(P('/run')/n,h)
    health={'__name__':'preflight'}
    exec(compile(worker,'WLAN','exec'),health)
    preflight(runpy.run_path(str(root/'startup.py')))
    exchange=ctypes.CDLL(None,use_errno=True).renameat2
    need(os.stat(wl).st_dev==os.stat(root).st_dev==os.stat(hd).st_dev,'cross filesystem')
    backup.mkdir(mode=0o700);alt=backup/'platform';alt.mkdir(mode=0o755);alt.chmod(0o755)
    for n in ('authorized','fimc-is.ko'):os.link(root/n,alt/n)
    for n,b in replacements.items():put(alt/n,b)
    put(backup/'hdmi.py',hdbytes);put(backup/'wifi.py',worker)
    check(alt,new)
    preflight(runpy.run_path(str(alt/'startup.py')))
    for n,h in logs.items():put(backup/n,verify(P('/run')/n,h))
    os.sync()
    for a,b in [(hd,backup/'hdmi.py'),(wl,backup/'wifi.py'),(root,alt)]:
        if exchange(-100,os.fsencode(a),-100,os.fsencode(b),2):raise OSError(ctypes.get_errno(),'exchange '+a.name)
    os.sync();check(root,new);check(alt,old)
    verify(hd,digest(hdbytes));verify(wl,digest(worker))
    print('TMU_FILES_PASS',digest(hdbytes),digest(worker),flush=True)
    for n,h in logs.items():
        verify(P('/run')/n,h);os.rename(P('/run')/n,stage/n)
    ctl('start','e850-platform.service')
    s=P('/run/e850-platform-startup.log').read_text()
    need(re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)$',s)==order and 'AUTONOMOUS_DRIVER_INIT_PASS;' in s and
         ctl('is-active','e850-platform.service')=='active','driver activation')
    need(P('/run/e850-platform-startup.kmsg').read_bytes().startswith(previous),'lost history')
    print('TMU_PLATFORM_PASS',len(order),flush=True)
    ctl('--no-block','start','e850-hdmi-init.service',gui.name,'e850-wifi.service','e850-access.service')
    print('TMU_DEPENDENTS_REQUESTED',flush=True)
if __name__=='__main__':execute()
'''

def tmu_worker():
    import runpy
    fa=Path(__file__).resolve().parents[1]/'functional-acceptance'
    old=runpy.run_path(str(fa/'e850-wifi-boot-fault.py'))['corrected_worker']()
    patch=checked(fa/'wlan-boot/verified-storage-history.patch','43dce53bcf7314d0478d6741767301226ac3404aff8955769808d6701c44846e',8192)
    with tempfile.TemporaryDirectory() as temp:
        src=Path(temp)/'worker.py';src.write_bytes(old)
        out=subprocess.run(['patch','--fuzz=0','--batch','--silent',str(src)],input=patch,check=True,timeout=5)
        return checked(src,'a3776ceab86cf3edc89e1c596de7f086020eeb437269b48f2844c8800bbc4b04',32768)

def tmu_repair(review):
    import gzip
    os.umask(0o077)
    private=Path.home()/'.local/share/e850-evidence'
    root=private/'e850-tmu-cuE5LLae'
    observed=json.loads(checked(private/'e850-tmu-readiness-02e6f4bc41d5.json','a7299b90bc7fd5c3298099ccbfcf508e06ad2c391859832c543eab4e736b422d',8192))
    boot=observed['boot_sha256']
    sums=checked(root/'SHA256SUMS','5c585d5ed6665fe94d8fdad7e299a818b2282f6186e2b120ba1f6c6f3311bef5',2048)
    files={n:checked(root/n,h,8388608) for h,n in (line.split() for line in sums.decode().splitlines())}
    worker=tmu_worker()
    f,ctx=context();z,promote,ins,x,old,_,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need({n:files['baseline/'+n] for n in old}==deploy,'baseline deployment')
    replacements={n:files['candidate/'+n] for n in ('snapshot.ko','startup.py','startup-plan.json')}
    new={**old,**{n:[len(v),sha(v)] for n,v in replacements.items()}}
    params=dict(boot=boot,old=old,new=new,order=[required[-1],*required[:-1]],envsha=sha(env),worker=worker,replacements=replacements)
    src=(''.join(k+'='+repr(v)+'\n' for k,v in params.items())+TMU_TARGET).encode()
    ns={'__name__':'review'};exec(compile(src,'tmu repair','exec'),ns)
    packed=gzip.compress(src,mtime=0)
    need(len(packed)<65536,'R15 bound')
    if review:
        need(ns['bind_hdmi']('MANIFEST='+repr(old),old,new)==('MANIFEST='+repr(new)).encode(),'HDMI')
        for invalid in (new,{},dict(old,extra=[])):
            try:ns['bind_hdmi']('MANIFEST='+repr(invalid),old,new)
            except RuntimeError:continue
            raise RuntimeError('manifest mismatch accepted')
        note('TMU_REVIEW_PASS bytes=%d gzip=%d sha=%s'%(len(src),len(packed),sha(src)))
        return
    need(os.geteuid()==0,'WSL FTDI access')
    result=private/('e850-tmu-restore-'+os.urandom(5).hex());result.mkdir(mode=0o700)
    note('PRIVATE '+result.name)
    with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
        a.LOG=log;a.host_guard();ctl.uart_guard(a,as_root=True)
        need(sha(f.native(m,a,d,expected).encode())==boot,'boot changed')
        ctl.samples(m,a,d);ctl.faults(m,a,d)
        q=lambda c,t=45:m.query(a,c,t)
        out=ins.run_code(e,q,z[5],'/run/'+result.name,src,timeout=180)
        ins.assert_rc(out,'TMU_DEPENDENTS_REQUESTED')
    note('TMU_PLATFORM_PASS; dependent services requested, check actual state')


def hdmi_recovery(f,private,src,combined,hdsha):
    """Bind one specific interrupted initialization to its saved-profile reboot."""
    import runpy
    gen=Path(__file__).resolve().parents[1]/'functional-acceptance/e850-autonomous-hdmi-power.py'
    checked(gen,'0aaa9f29c2563672c371b2c9aa2af2477cd25dbe1bb2696cd734ac0ac2b156c4',131072)
    hd=runpy.run_path(str(gen))
    old=private/'e850-hdmi-evidence-df3c000319'
    candidate=private/'hdmi-ready-7077xxnc'
    log=checked(old/'e850-hdmi-init.log','bf5ac1505ee49d2dbdf82b7525c1eb75900358e30252e9868ac64ef64104e985',516)
    need(b'BRIDGE_IO' not in log and log.endswith(b'STOP: HDMI startup margin changed before bridge access\n'),'different HDMI stop')
    k=checked(old/'kernel.kmsg','90c4caf0eb2644eee6c9e576c2e7574ee419b60bb15155324540ed7ad90d5880',178772)
    source=checked(old/'startup.py',hdsha,25846)
    unit=hd['UNIT_TEXT']
    original=checked(private/'e850-hdmi-evidence-fee76ddf1b/startup.py','11bdf77b4342f9d8c0902d09c2235f0ddb60029a067a73d6b1c20dfefb9c1d37',25045)
    new=hd['with_bridge_ready'](original.decode())
    need(new==checked(candidate/'startup.py','e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8',26185)
         and unit==checked(candidate/'e850-hdmi-init.service','eaab01c5b8ea0c333ad869847a2ab0cf6f1ba948d66de9da51bf2fb7f53f0760',666),'candidate')
    paths=['/opt/e850-hdmi-init/startup.py','/etc/systemd/system/e850-hdmi-init.service']
    before=dict(zip(paths,map(f.ident,(source,unit))))
    after=dict(zip(paths,map(f.ident,(new,unit))))
    combined.update(after)
    data=dict(HD_BEFORE=before,HD_AFTER=after,HD_READY=hd['THERMAL_READY'],
              HD_AUTH=hd['AUTH'],HD_LOG=f.ident(log),HD_K=f.ident(k))
    src=f.once(src,"need(subprocess.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running','system state')",HDMI_FAILED)
    end="    state();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)"
    src=f.once(src,end,"    state();mon.drain()\n    hdmi_exchange(mon)\n"+end)
    return ''.join(n+'='+repr(v)+'\n' for n,v in data.items())+HDMI_EXCHANGE+src

HDMI_FAILED=r"""
def failed_hdmi_only():
    def ctl(*args):
        return subprocess.check_output(['systemctl',*args],timeout=6,text=True).strip()
    system=subprocess.run(['systemctl','is-system-running'],timeout=6,capture_output=True,text=True)
    need(system.returncode==1 and system.stdout.strip()=='degraded','system state')
    name='e850-hdmi-init.service'
    failed=ctl('list-units','--failed','--no-legend','--plain','--no-pager')
    need([s.split()[0] for s in failed.splitlines() if s.strip()]==[name],'unexpected failures')
    need(ctl('show','--value','-p','DropInPaths',name)=='' and
         ctl('show','--value','-p','FragmentPath',name)=='/etc/systemd/system/'+name,'HDMI unit overrides')
    need(ident('/run/e850-hdmi-init.log')==HD_LOG and ident('/run/e850-hdmi-init/kernel.kmsg')==HD_K and
         not os.path.lexists('/run/e850-hdmi-init/result.json'),'HDMI failure changed')
failed_hdmi_only()
"""

HDMI_EXCHANGE=r"""
def hdmi_exchange(mon):
    import ctypes
    startup,unit=map(P,HD_BEFORE)
    auth=startup.parent/'authorized'
    link=unit.parent/'multi-user.target.wants'/unit.name
    saved=P('/opt/e850-hdmi-before-804915f')
    need(auth.resolve(strict=True)==auth and auth.read_bytes()==HD_AUTH and
         link.is_symlink() and link.resolve(strict=True)==unit,'HDMI activation')
    need(not os.path.lexists(saved) and saved.parent.resolve(strict=True)==saved.parent and
         saved.parent.stat().st_uid==0 and not saved.parent.stat().st_mode&0o022,'backup path')
    def verify(p,v):
        st=p.lstat()
        need(p.resolve(strict=True)==p and p.is_file() and st.st_dev==saved.parent.stat().st_dev and
             (st.st_uid,st.st_gid,st.st_nlink,st.st_mode&0o7777)==(0,0,1,0o644) and ident(p)==v,'HDMI file '+p.name)
    for p in (startup,unit):verify(p,HD_BEFORE[str(p)])
    text=startup.read_text()
    start='\n\ndef bridge_ready(mon):'
    end='\nrc=1;mon=None\n'
    need(text.count(start)==text.count(end)==1,'HDMI readiness boundaries')
    text=text[:text.index(start)+1]+HD_READY+text[text.index(end):]
    compile(text,'HDMI candidate','exec')
    exchange=ctypes.CDLL(None,use_errno=True).renameat2
    failed_hdmi_only();mon.drain();need(max(temps().values())<=44000,'HDMI recovery temperature')
    saved.mkdir(mode=0o700)
    dest=saved/startup.name
    with dest.open('xb') as handle:
        handle.write(text.encode());handle.flush();os.fchmod(handle.fileno(),0o644);os.fsync(handle.fileno())
    verify(dest,HD_AFTER[str(startup)])
    os.sync()
    failed_hdmi_only();state();mon.drain();need(max(temps().values())<=44000,'HDMI exchange temperature')
    verify(startup,HD_BEFORE[str(startup)]);verify(unit,HD_BEFORE[str(unit)])
    verify(dest,HD_AFTER[str(startup)])
    need(exchange(-100,os.fsencode(startup),-100,os.fsencode(dest),2)==0,'HDMI exchange')
    os.sync()
    verify(startup,HD_AFTER[str(startup)]);verify(dest,HD_BEFORE[str(startup)])
    verify(unit,HD_AFTER[str(unit)])
    print('HDMI_FILES_UPDATED',flush=True)
"""

I2C_DTB='/boot/e850-r3-tmu-trial/ov5647.dtb'
I2C_BASE=[161412,'e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41']
I2C_POST=r"""
bus=P('/proc/device-tree/acpm_mfd_bus@11A50000')
codec=bus/'aud3004x@07'
meta=codec/'but_zones'
need(not (bus/'but_zones').exists() and meta.is_dir(),'metadata path')
need((meta/'#list-but-cells').read_bytes()==bytes.fromhex('00000003'),'list cells')
ph=(meta/'phandle').read_bytes()
refs=(codec/'but-zones-list').read_bytes()
need(ph==bytes.fromhex('00000160') and len(refs)==64 and all(refs[i:i+4]==ph for i in range(0,64,16)),'button references')
need(P('/proc/device-tree/__symbols__/but_zones').read_bytes()==b'/acpm_mfd_bus@11A50000/aud3004x@07/but_zones\0','symbol')
need(not P('/sys/module/debug_snapshot_debug_kinfo').exists(),'unexpected provider reload')
print('I2C_LIVE_METADATA_PASS',flush=True)
"""

def i2c_edit(send,marker):
    """Operate only on the already verified working FDT, never on its storage."""
    bus='/acpm_mfd_bus@11A50000'
    codec=bus+'/aud3004x@07'
    old=bus+'/but_zones'
    new=codec+'/but_zones'
    def command(line):
        need(len(line.encode('ascii'))<=150,'FDT command length')
        return send(line)
    def ok(line):
        marker(command('if '+line+'; then echo Z_OK; else echo Z_BAD; fi'),'Z_OK','Z_BAD')
    def verify(p):
        for prop,value in [('phandle','0x00000160'),('#list-but-cells','0x00000003')]:
            ok("fdt get value zcheck "+p+" '"+prop+"'")
            ok('test "${zcheck}" = "'+value+'"')
        ok('fdt get value zcheck /__symbols__ but_zones')
        ok('test "${zcheck}" = "'+p+'"')
    verify(old)
    ok('fdt rm '+old)
    ok('fdt mknode '+codec+' but_zones')
    ok("fdt set "+new+" '#list-but-cells' '<0x00000003>'")
    ok("fdt set "+new+" phandle '<0x00000160>'")
    ok('fdt set /__symbols__ but_zones '+new)
    verify(new)
    ok('fdt get value zcheck /chosen bootargs')
    ok('test "${zcheck}" = "${bootargs}"')
    ok('setenv zcheck')

PAIR_DIR='/boot/e850-r3-tmu-trial.next-itmon'
PAIR_CRC={'candidate':('b94ad730','ca7e75b9'),'current':('2f08224f','1eb20199')}
PAIR_HASH={'candidate':'1e33d2332a9a5896cea450b4bbd13323ca8af126bb22356f912ca0927a78b57f',
           'current':'40351bd58eae8ce5d8560406e07842cc29d463f0a05278ae0be05405dcdfc2ac'}
DM_DIR='/boot/e850-dm-test'
DM_ROOT=Path('/tmp/e850-dm-ready-gC1lnxOa/candidate')
PORT_DIR='/boot/e850-ports-test'
PORT_ROOT=Path('/tmp/e850-dm-ports-IL0qxi05/candidate')
PAIR_CRC['ports']=('2572fbf2','aab39030')
PAIR_HASH['ports']='87b84228ebbc9577797dbd0fc6955ee438d7be608c87a5527980e156ad5fc1ce'
PAIR_CRC['prior-ports']=('c4320052','14623381')
PAIR_CRC['dm']=('c4320052','927ddc1f')
PAIR_HASH['dm']='c16b724bf830315e940ebefb74b80261e2c3b72cd452dc0ae2a290693e920b6e'
PAIR_CRC['opp']=('c4320052','14623381')
PAIR_CRC['prior-opp']=PAIR_CRC['candidate']
PAIR_HASH['opp']='62bd2c0a76ef72edb5d8e93594b3b278e29babc4395959dfb59df173bc245150'

def itmon_pair_files(folder,role):
    """The peer directory holds the candidate before exchange, the original after."""
    import zlib
    need(role in PAIR_HASH and folder.resolve(strict=True)==folder,'ITMON pair role/path')
    rows={}
    for p in folder.rglob('*'):
        key=p.relative_to(folder).as_posix()
        need(not p.is_symlink(),'pair symlink')
        if p.is_dir():
            need(key in ('core','dvs'),'unexpected directory')
            continue
        need(p.is_file() and p.stat().st_nlink==1,'pair file type')
        data=p.read_bytes()
        rows[key]=sha(data)
        if key in ('ov5647.dtb','trial-initramfs.cpio.gz'):
            i=int(key!='ov5647.dtb')
            need(len(data)==(161412,2764600)[i] and
                 '%08x'%zlib.crc32(data)==PAIR_CRC[role][i],'pair CRC or length')
    digest=sha(''.join(rows[k]+'  ./'+k+'\n' for k in sorted(rows)).encode())
    need(len(rows)==20 and digest==PAIR_HASH[role],'mixed ITMON directory')
    return rows

def integration_files(f,plan,manifest):
    """Keep the new boot pair and the camera test independent."""
    root=Path('/tmp/e850-itmon-pair-7bnqyoow')
    src=itmon_pair_files(root/'current','current')
    dst=itmon_pair_files(root/'candidate','candidate')
    changed=['ov5647.dtb','trial-initramfs.cpio.gz','boot-identity.json','trial-boot-plan.json']
    need(src.keys()==dst.keys() and sorted(changed)==sorted(k for k in dst if dst[k]!=src[k]),'boot pair changes')
    parts={n:checked(root/'candidate'/n,dst[n],3000000) for n in changed}
    camera,choice,_=csi_files(f,plan,manifest)
    ko=checked(Path('/tmp/e850-ispbound-WUZKSOfA/ov5647-xchoe938/fimc-is.ko'),
               '7086b4b6dbf3ec6d874717e105612beff5ec2b67858865ba7668b8371ae0b893',7648168)
    entry,=[v for v in choice['modules'] if v['name']=='fimc_is']
    need(entry['local'] and entry['path']=='fimc-is.ko' and entry['sha256']==CSI_FILES['fimc-is.ko'][1],'camera plan')
    entry.update(bytes=len(ko),sha256=sha(ko))
    camera['fimc-is.ko']=ko
    camera['startup-plan.json']=(json.dumps(choice,sort_keys=True,indent=2)+'\n').encode()
    camera['ov5647-dvfs.dtb']=checked(Path.home()/'.local/share/e850-evidence/e850-ov-dvfs-0cjrhva4/ov5647-dvfs.dtb',
                                      '0106f1599dd2eae4cc2fb1bc7563bf8431eeff1792b8e1e4f3c75cab9ead9a22',170323)
    need(not set(parts)&set(camera) and len(camera)==6,'camera inventory')
    return parts,camera,src,dst

LAN_CHECK=r"""
usb_path=P('/run/e850-usb-86a73e1ae897/worker.py')
usb_src=usb_path.read_bytes()
need(hashlib.sha256(usb_src).hexdigest()=='68db7d2201541be533be0acd4f128f9dbaa198d06c39899c8c0c0af0a80d60e9','USB worker identity')
usb={'__name__':'preboot_usb'}
exec(compile(usb_src,str(usb_path),'exec'),usb)
def lan_idle():
    mods=[row.split() for row in read('/proc/modules').splitlines()]
    keys=sorted(m[0]+' '+m[4]+'\n' for m in mods if m[0]!='xhci_exynos')
    need(len(mods)==78 and len(keys)==77 and usb['live']('xhci_exynos') and
         hashlib.sha256(''.join(keys).encode()).hexdigest()=='a7f8b8d9cc3721d0f0c21e527270902cb3891d8792306757fe58fd599be835d4','USB module inventory')
    usb['initial']()
    usb['no_usb_mounts']()
    need(read(usb['UDC'])=='configured','ACM role')
    slots=P('/sys/class/mmc_host')
    need((slots/'mmc0/device').resolve(strict=True).name=='12100000.dwmmc0' and
         (slots/'mmc1/device').resolve(strict=True).name=='13500000.dwmmc2' and
         read('/sys/block/mmcblk0/device/type')=='MMC' and not list((slots/'mmc1').glob('mmc1:*')),'mmc routing')
    rails={p.joinpath('of_node').resolve().name:p for p in P('/sys/class/regulator').glob('regulator.*') if (p/'of_node').is_symlink()}
    for rail,expected in [('LDO24',['disabled','3300000','0']),('LDO25',['enabled','3000000','1'])]:
        need([read(rails[rail]/k) for k in ('state','microvolts','num_users')]==expected,rail)
    need(read('/sys/block/mmcblk0boot0/force_ro')=='1','boot0')
    return True

def start_lan_cursor(mon):
    # Keep the raw startup archive and the new stream separate. R125 only.
    history=subprocess.check_output(['journalctl','-b','-k','--no-pager','-o','json'],timeout=6)
    rows=[json.loads(x) for x in history.splitlines()[:4796]]
    fields=[[r['_SOURCE_MONOTONIC_TIMESTAMP'],r['PRIORITY'],r['MESSAGE']] for r in rows]
    need(hashlib.sha256(json.dumps(fields,separators=(',',':')).encode()).hexdigest()=='4a7fc944e73dfd76bbcfcd40f30a2132f28284570dc450b942f53053393a55a1','prior journal')
    for i,(_,_,msg) in enumerate(fields):
        need(not re.search(FAULT,msg,re.I) or re.search(BENIGN,msg),'prior event '+str(i))
    mon.out.close()
    mon.out=(STAGE/'after-4795.kmsg').open('xb')
    usb['position_monitor'](mon,anchor='22f5e780381cb00613bf948742586f1587655d8d21f108c4a798bc7b891d0daa')
    need(mon.last>=4920,'USB restoration history')
"""

def ports_after_exchange(profile,manifest):
    """Rebind only the initramfs after the verified OPP/ports exchange."""
    files=[dict(row) for row in profile['boot_files']]
    need(len(files)==len({r['target_path'] for r in files})==3,'boot inventory')
    name='trial-initramfs.cpio.gz'
    path=str(Path(I2C_DTB).parent/name)
    old=[2764600,'10367fc880f347643dc58dcec1817af975d9a92b20f7eb007c1b2ab153ad22c2']
    new=[2764600,'f58a2acdd16b3ae77880ceb083e8f8eba4bcdd84f11427d087ce6824bb25a855']
    row,=[r for r in files if r['target_path']==path]
    need([row['bytes'],row['sha256']]==old and manifest[PORT_DIR+'/'+name]==old and
         manifest[path]==new,'OPP/ports initramfs pair')
    row['bytes'],row['sha256']=new
    need(all(manifest.get(r['target_path'],[r['bytes'],r['sha256']])==[r['bytes'],r['sha256']]
             for r in files),'boot manifest disagreement')
    return dict(profile,boot_files=files)

LAN_THERMAL_CHECK=r"""
def check_failed():
    expected={'24b25780a70d':'BrokenPipeError: [Errno 32] Broken pipe',
              '3768a1692ab1':'RuntimeError: expired','426038198e05':'RuntimeError: expired',
              '998bbea16f4e':'RuntimeError: expired','be5b98f4562f':'RuntimeError: window_boundary'}
    def ctl(*args):
        return subprocess.check_output(['systemctl',*args],text=True,timeout=6).strip()
    running=subprocess.run(['systemctl','is-system-running'],capture_output=True,text=True,timeout=6)
    failed={l.split()[0] for l in ctl('list-units','--failed','--plain','--no-pager','--no-legend').splitlines()}
    need(running.returncode==1 and running.stdout.strip()=='degraded' and
         failed=={'e850-wifi.service'}|{'e850-usb-'+k+'.service' for k in expected},'unexpected failed unit')
    for k,reason in expected.items():
        d=P('/run/e850-usb-'+k)
        need(read(d/'error').splitlines()[-1]==reason and 'ROLE_WRITE' not in read(str(d)+'.status'),'trial cause '+k)
    need(ident('/run/e850-usb-f364a46ae03d.status')[1]=='f6aa814ab77e36d6d5f744e0b1a7924a6877a2cabd2133ce9075fab0f0aa3a4f','USB restoration')
    logs=subprocess.check_output(['journalctl','-b','-u','e850-wifi','-o','cat','--no-pager'],text=True,timeout=6)
    need([l for l in logs.splitlines() if l.startswith('WLAN_BOOT_STOP')]==['WLAN_BOOT_STOP thermal state LITTLE0'],'wifi cause')
    need(all(ctl('is-active',n)=='active' for n in ('wpa_supplicant@wlan0','e850-access','systemd-networkd')),'access')
    usb['linked']()

def start_lan_cursor(mon):
    mon.out.close()
    mon.out=(STAGE/'after-2346.kmsg').open('xb')
    usb['lan_cursor'](mon)
    need(mon.last>=3098,'installation history')
    print('THERMAL_CURSOR',mon.last,flush=True)
"""

def lan_guard(f,ctx,boot,hdsha,*,thermal=False):
    prefix=[158520,'9714a51b29f5ea2f4123c993515f258700d8cc6686b7ac5cd8180b33f68e20ff']
    expected='f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846'
    manifest=ctx[0][8].copy()
    old='374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14'
    new='ae18863c08ab5258ca82a6e94f43a6fe15aa69054e0137fb4f2d6212427747a0'
    if thermal:
        expected='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
        prefix=[158520,'9fa2c3b03a9c3eb6c285d15a1d6408a2136ddb5093bc2adc231b069d8f3347a7']
        path='/usr/local/libexec/e850-wlan-boot.py'
        need(manifest[path]==[14252,old],'WLAN predecessor')
        manifest[path]=[14450,new]
    need(sha(boot.encode())==expected,'LAN trial boot')
    need(len(manifest)==122 and manifest['/opt/e850-hdmi-init/startup.py']==[26185,hdsha],'ports inventory')
    src=healthy_wlan_boot(f,csi_guard(f,ctx,boot,manifest,prefix=prefix,last=1996))
    src=f.once(src,CSI_GAP,'')
    src=f.once(src,"need(self.seen,'Prior endpoint absent')",
               "need(n>4795 and self.last==n,'cursor');need(int(b.split(b',',1)[0])%8>2 and not usb['FAULT'].search(b.split(b';',1)[1]),'runtime fault '+str(n))")
    src=f.once(src,"need(self.seen and read('/proc/sys/kernel/random/boot_id')",
               "need(self.last is not None and self.last>=4795 and read('/proc/sys/kernel/random/boot_id')")
    health=f.once(ITMON_HEALTH,"len(read('/proc/modules').splitlines())==77","lan_idle()")
    network=Path(__file__).resolve().parents[1]/'functional-acceptance/e850-network-functional.py'
    import runpy
    trial=runpy.run_path(str(network))['USB_TRIAL']
    cursor=trial[trial.index('def position_monitor('):trial.index('def lan_history_window(')]
    need('def ' not in cursor[4:] and 'history_anchor' in cursor,'USB cursor source')
    settle="""    state()
    for _ in range(12):
        mon.drain()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage errors')
        print('LAN_SETTLE',temps(),flush=True)
        need(time.monotonic()<end,'thermal settle timeout')
        time.sleep(.5)
"""
    post=f.once(ITMON_POST,'    end=time.monotonic()+30\n','    end=time.monotonic()+30\n'+settle)
    check=LAN_CHECK
    if thermal:
        check=check[:check.index('def start_lan_cursor(')]
        check=f.once(check,'86a73e1ae897','f364a46ae03d')
        check=f.once(check,'68db7d2201541be533be0acd4f128f9dbaa198d06c39899c8c0c0af0a80d60e9','2709f2ae89eb51251d64aa1e1e6f4949ea671841099cda99deb17e89a6e7ad12')
        check=f.once(check,"['disabled','3300000','0']","['enabled','3300000','1']")
        check+=LAN_THERMAL_CHECK
        cursor=f.once(trial[trial.index('def lan_history_window('):trial.index('def run_trial(')],old,new)
        health=f.once(health,"need(subprocess.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running','system state')","check_failed()")
        src=f.once(src,'n>4795 and self.last==n','n>2346 and self.last==n')
        src=f.once(src,'self.last>=4795','self.last>=2346')
    else:
        src=f.once(src,"need(n>4795 and self.last==n,'cursor')",
                   "need(n>4795 and (n!=4920 or hashlib.sha256(b).hexdigest()=='840f6addbdf48bad61c3687af37bb3f55486e08b960bf397de5542c08766569d'),'cursor')")
    body=check+'\nexec('+repr(cursor)+',usb)\n'+health+'TRIAL=True\n'+post
    body+="need(opt and bound and lines==[1,1],'ITMON binding')\n"
    src=f.once(src,'state();mon=Monitor()\n',body+'state();mon=Monitor()\n')
    src=f.once(src,'    mon.drain();need(ident(log)','    start_lan_cursor(mon);mon.drain();need(ident(log)')
    end="    state();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)"
    src=f.once(src,end,"    idle_for_reboot();wait_thermal(mon);idle_for_reboot();need(max(temps().values())<=44000,'temperature')\n"+end)
    if thermal:
        # Full inventory checks read and hash the installed files. Keep them
        # before the quiet samples, not between every pair of temperature reads.
        src=f.once(src,"        state();mon.drain()\n        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage errors')\n        vals=temps()",
                   "        mon.drain()\n        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage errors')\n        vals=temps()")
        src=f.once(src,"    idle_for_reboot();wait_thermal(mon);idle_for_reboot();need(max(temps().values())<=44000,'temperature')\n"+end,
                   """    idle_for_reboot();state();mon.drain()
    wait_thermal(mon)
    idle_for_reboot();mon.drain()
    need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage errors')
    final=temps()
    print('LAN_FINAL',final,flush=True)
    need(len(final)==3 and all(5000<=v<=44000 and v!=10000 for v in final.values()),'temperature')
    mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)""")
    need(not any(x in src for x in ('systemctl reboot','saveenv','poweroff','insmod ','renameat2','KMSG_ARCHIVE_BRIDGE')),'read-only preflight')
    compile(src,'lan preflight','exec')
    return src.encode()

def lan_supply_edit(send, marker):
    """Apply the reviewed E850-96 Rev 2.0 overlay to the RAM copy only."""
    node = '/acpm_mfd_bus@11A50000/s2mpu12mfd@1f/regulators/LDO24'
    def ok(cmd):
        line = 'if '+cmd+'; then echo Z_OK; else echo Z_BAD; fi'
        need(len(line.encode('ascii')) <= 150, 'regulator command length')
        marker(send(line), 'Z_OK', 'Z_BAD')
    def verify(key, value):
        ok('fdt get value zcheck '+node+' '+key)
        ok('test "${zcheck}" = "'+value+'"')
    ok('fdt get value zcheck /__symbols__ l24_reg')
    ok('test "${zcheck}" = "'+node+'"')
    verify('regulator-name', 'vmmc')
    # U-Boot cmd/fdt.c formats a single cell with "0x%08X".
    verify('regulator-min-microvolt', '0x001B7740')
    verify('regulator-max-microvolt', '0x00337F98')
    ok('fdt set '+node+' regulator-name vdd_lan')
    for prop in ('regulator-min-microvolt','regulator-max-microvolt'):
        ok("fdt set "+node+" "+prop+" '<0x00325aa0>'")
    ok('fdt set '+node+' regulator-always-on')
    verify('regulator-name', 'vdd_lan')
    verify('regulator-min-microvolt', '0x00325AA0')
    verify('regulator-max-microvolt', '0x00325AA0')
    ok('fdt get size zcheck '+node+' regulator-always-on')
    ok('test "${zcheck}" = "0"')
    ok('fdt get value zcheck /chosen bootargs')
    ok('test "${zcheck}" = "${bootargs}"')
    ok('setenv zcheck')


def i2c_loaded(a,fd,resume,prof,plan,saved,*,itmon=False,pair=None,lan_supply=False):
    need(not lan_supply or (pair == 'ports' and not itmon), 'LAN requires active ports CRCs')
    need(pair is None or (not itmon and pair in PAIR_CRC),'ambiguous ITMON load')
    need(saved['e850_fdt']==resume.FDT_ENV and saved['bootargs']==resume.ARGS and
         saved['fdt_high']==saved['initrd_high']=='0x90000000','FDT environment')
    files=((0x80000000,'Image-r3',46926148,'7ab0f2cf'),(0x8c000000,'ov5647.dtb',161412,'65522f5b'),
           (0x8c300000,'trial-initramfs.cpio.gz',2764600,'1eb20199'))
    need(resume.BOOT_FILES==files and 'zcheck' not in saved,'boot inputs')
    if itmon:
        files=files[:1]+tuple((addr,n,size,crc) for addr,(n,(size,_,crc)) in
                              zip((0x8c000000,0x8c300000),ITMON_FILES.items()))
    elif pair is not None:
        files=files[:1]+tuple((addr,n,size,crc) for (addr,n,size,_),crc in
                              zip(files[1:],PAIR_CRC[pair],strict=True))
    for addr,name,n,crc in files:
        path='/boot/'+name if name=='Image-r3' else '/boot/e850-r3-tmu-trial/'+name
        if itmon and name!='Image-r3':path=ITMON_DIR+'/'+name
        if pair is not None and not lan_supply and name!='Image-r3':path=(PORT_DIR if pair in ('ports','prior-ports') else DM_DIR if pair=='dm' else OPP_DIR if pair in ('opp','prior-opp') else PAIR_DIR)+'/'+name
        text=a.command(fd,f'ext4load mmc 0:18 {addr:x} {path}',60)
        need(re.search(r'\b'+str(n)+r' bytes read\b',text),'load size '+name)
        a.check_crc(a.command(fd,f'crc32 {addr:x} {n:x}'),addr,n,crc)
    prof.configure_extended_args(a,fd,resume,saved['bootargs'])
    if not itmon and pair is None:i2c_edit(lambda line:a.command(fd,line),resume.exact_marker)
    if lan_supply:lan_supply_edit(lambda line:a.command(fd,line),resume.exact_marker)
    for i,v in enumerate((0,1,2,3,256,257,258,259)):
        text=a.command(fd,f'fdt print /cpus/cpu@{i:04d} reg').replace('\r','')
        need(re.findall(r'(?m)^reg = <0x00000000 0x([0-9a-fA-F]{8})>\s*$',text)==[f'{v:08x}'],'PSCI map')
    a.verify_header(a.command(fd,'fdt header'))
    if pair is not None:
        a.note('LAN9514_RAM_FDT_READBACK_PASS' if lan_supply else 'ITMON_PEER_CRC_AND_FDT_PASS '+pair)
        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
    if itmon:
        a.note('ITMON_RAM_CRC_AND_FDT_PASS')
        return f'booti 0x80000000 0x8c300000:{files[2][2]:#x} 0x8c000000'
    a.note('I2C_RAM_FDT_READBACK_PASS')
    return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'

def acm_payload(candidate):
    """Validate the trial and sender before requesting an orderly transition."""
    import zlib
    data=checked(candidate,'41d7abe4ef1a0d2b9c9d0de5ea2e8b98da5fd746e87d77fc268cf3fe2e7fcab2',0x2a3bed)
    need(len(data)==0x2a3bed and zlib.crc32(data)==0x217d1497,'ACM RAM image')
    checked(Path('/usr/bin/sb'),'1d1f2165a179d99bb273a4d401ce6cf2eb5beb2dac3046688e7c173b116b2c5d',1024*1024)
    return data

def acm_loady(a,fd,candidate):
    """Only after uart_gate, original image CRCs and volatile FDT readback."""
    import termios
    data=acm_payload(candidate)
    size=len(data)
    attrs=termios.tcgetattr(fd)
    blocking=os.get_blocking(fd)
    need(attrs[4:6]==[termios.B115200]*2 and not attrs[3] & (termios.ICANON|termios.ECHO),'ACM UART mode')
    with tempfile.TemporaryDirectory() as directory:
        image=Path(directory)/'acm-initramfs.cpio.gz'
        with image.open('xb') as f:need(f.write(data)==size,'short trial file')
        a.send(fd,'loady 0x8c300000\r')
        banner=a.read_uart(fd,12,lambda t:'bps...\n' in t)
        need(re.fullmatch(r'(?:=> )?loady 0x8c300000\n## Ready for binary \(ymodem\) download to 0x8C300000 at 115200 bps\.\.\.\nC*',banner),'ACM loady banner')
        # U-Boot repeats the initial C until the sender starts. Never issue
        # a second loady, blind Enter, or booti after a partial transfer.
        try:
            os.set_blocking(fd,True)
            proc=subprocess.run(['/usr/bin/sb','-b','-k','-q',image.name],cwd=directory,
                                stdin=fd,stdout=fd,stderr=subprocess.PIPE,timeout=600,
                                env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
            if proc.stderr:a.note(proc.stderr.decode('ascii','replace'))
            need(proc.returncode==0,'ACM YMODEM sender')
        finally:
            os.set_blocking(fd,blocking)
            termios.tcsetattr(fd,termios.TCSANOW,attrs)
    tail=a.read_uart(fd,30,lambda t:t.endswith('\n=> '))
    receipt=re.fullmatch(r'\n?C*## Total Size *= 0x([0-9A-Fa-f]{8}) = ([0-9]+) Bytes\n## Start Addr *= 0x8C300000\n=> ',tail)
    need(receipt and int(receipt[1],16)==int(receipt[2])==size,'ACM loady receipt')
    a.check_crc(a.command(fd,f'crc32 8c300000 {size:x}'),0x8c300000,size,'217d1497')
    return f'booti 0x80000000 0x8c300000:{size:#x} 0x8c000000'

def acm_uart_order(text):
    markers=('Exynos OTG probe synchronized','OTG peripheral idle before ACM','ACM gadget bound','VBUS on for',
             '__dwc3_gadget_start +++','__dwc3_gadget_start ---')
    need('failed to enable ep0' not in text,'ACM EP0 failure')
    positions=[text.find(s) for s in markers]
    need(min(positions)>=0 and positions==sorted(positions),'ACM startup order')
    # dwc3_otg_start can reach B_IDLE before otg_set_peripheral runs.
    # Require independent registration evidence before the first UDC bind.
    before=text[:positions[0]]
    need(before.count('Binding gadget dwc3-gadget')==1 and
         'Unbinding gadget' not in before,'ACM before peripheral registration')

def acm_window(a,fd):
    """Fresh, flushed UART only. Never request a restart or send blind input."""
    banner='U-Boot 2026.01-dirty ('
    countdown='Hit any key to stop autoboot:  5 '
    def unexpected(s):
        return any(x in s for x in ('Starting kernel ...','Kernel panic','login:','=> ','[HOST]'))
    s=a.read_uart(fd,90,lambda t:countdown in t or unexpected(t))
    need(not unexpected(s) and s.count(banner)==1 and s.endswith(countdown) and
         s.count('Hit any key to stop autoboot')==1 and
         re.search(r'(?m)^U-Boot 2026\.01-dirty \(',s) and
         0<s.index(countdown)-s.index(banner)<4096,'No fresh ACM trial countdown')
    a.send(fd,' ')
    prompt=a.read_uart(fd,6,lambda t:t.endswith('\n=> '))
    need(prompt=='Hit any key to stop autoboot: 0\x1b[K\n=> ','No fresh ACM trial prompt')

def acm_external_start(f,ctx,candidate,result,*,receive_only=True):
    """For a separately authorized and safety-checked external boot only.
    Enter before the external start. No power control or fallback retry.
    """
    z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(receive_only is True or receive_only is False,'ACM mode')
    acm_payload(candidate)
    need(promote.env_check(env,saved,new)==[(0,5),(65536,4)],'ACM saved slots')
    need(new['bootargs']==resume.ARGS and new['e850_fdt']==resume.FDT_ENV and
         'zcheck' not in new and new['e850_initrd']=='ext4load mmc 0:18 8c300000 /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz && test "${filesize}" = 2a2f38','ACM saved profile')
    with (result/'session.log').open('xb') as log:
        a.LOG=log
        a.host_guard()
        ctl.uart_guard(a,as_root=True)
        with f.serial(a) as fd:
            import termios
            cfg=termios.tcgetattr(fd)
            need(cfg[4:6]==[termios.B115200]*2 and not cfg[3] & (termios.ICANON|termios.ECHO)
                 and not os.get_blocking(fd),'ACM UART receive mode')
            # The bound clean_read drops NULs. Inspect the raw private log
            # offsets as well. A short opening fragment is not a prompt.
            begin=log.tell()
            a.read_uart(fd,1)
            opened=log.tell()-begin
            note('FTDI_OPEN_BYTES '+str(opened))
            need(opened==0 or (opened==2 and (result/'session.log').read_bytes()[begin:begin+1]==b'\0'),
                 'Inspect FTDI opening activity')
            quiet=log.tell()
            a.read_uart(fd,3)
            need(log.tell()==quiet,'UART still active before external start')
            if receive_only:
                note('ACM_RECEIVE_ONLY_COMPLETE; no TX, not armed')
                return
            note('ACM_UART_LISTENING_90S')
            acm_window(a,fd)
            acm_ram_trial(m,a,fd,new,resume,integration,plan,candidate)

def acm_ram_trial(m,a,fd,new,resume,integration,plan,candidate):
    """Fresh U-Boot prompt from the guarded caller only.
    No CLI, reset or saveenv. Native, ACM and full kmsg checks remain separate.
    """
    acm_payload(candidate)
    m.uart_gate(a,fd,new)
    original=i2c_loaded(a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
    need(original=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000','ACM original profile')
    cmd=acm_loady(a,fd,candidate)
    need(cmd=='booti 0x80000000 0x8c300000:0x2a3bed 0x8c000000','ACM trial length')
    a.send(fd,cmd+'\r')
    text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
    m.kernel_ok(text)
    acm_uart_order(text)
    a.note('ACM_UART_ORDER_ONLY; native console and full kernel log pending')

def i2c_review(resume):
    lines=[]
    def mock(line):
        lines.append(line)
        return line+'\nZ_OK\n=> '
    i2c_edit(mock,resume.exact_marker)
    need(len(lines)==20 and not any('saveenv' in c or 'mmc' in c for c in lines),'command scope')
    for stop in range(len(lines)):
        seen=[]
        def reject(line):
            seen.append(line)
            return line+('\nZ_BAD\n=> ' if len(seen)==stop+1 else '\nZ_OK\n=> ')
        try:i2c_edit(reject,resume.exact_marker)
        except RuntimeError:need(seen==lines[:stop+1],'unexpected retry')
        else:raise RuntimeError('negative FDT marker accepted')
    note('I2C_MARKERS_PASS '+str(len(lines))+' max='+str(max(map(len,lines))))

def compact_metadata(raw):
    """Remove only an unused string. Keep the saved ext4load byte contract."""
    import struct
    need(len(raw)==161424 and sha(raw)=='0f76502f028cadf41c737f678894895ad123e07070b121c463befca068ca0882','DT input')
    b=bytearray(raw)
    _,total,start,strings,_,_,_,_,ns,nt=struct.unpack_from('>10I',b)
    key=b'support-cmdq\0'
    need(strings+ns==total and b[strings:].count(key)==1,'string block')
    cut=b.index(key,strings)-strings
    need(not cut or b[strings+cut-1]==0,'string boundary')
    i=start
    while i<start+nt:
        token,=struct.unpack_from('>I',b,i)
        i+=4
        if token==1:i=(b.index(0,i)+4)&~3
        elif token==3:
            length,off=struct.unpack_from('>II',b,i)
            need(off<ns and not cut<=off<cut+len(key),'referenced name')
            if off>cut:struct.pack_into('>I',b,i+4,off-len(key))
            i+=8+((length+3)&~3)
        else:need(token in (2,4,9),'structure')
    need(token==9 and i==start+nt,'end token')
    del b[strings+cut:strings+cut+len(key)]
    struct.pack_into('>I',b,32,ns-len(key))
    b.append(0)
    struct.pack_into('>I',b,4,len(b))
    return bytes(b)

PLATFORM_UPDATE=r"""
def install_platform(mon):
    import ctypes,runpy,zlib,shutil
    dt,back,worker,unit,link=map(P,PATHS)
    exchange=ctypes.CDLL(None,use_errno=True).renameat2
    dev=P('/').stat().st_dev
    for d in {dt.parent,worker.parent,unit.parent,link.parent}:
        s=d.stat()
        need(d.resolve(strict=True)==d and s.st_dev==dev and s.st_uid==0 and not s.st_mode&0o022,'unsafe directory')
    need(shutil.disk_usage(dt.parent).free>128*1024*1024,'space')
    need(not any(os.path.lexists(p) for p in (back,worker,unit,link)),'occupied deployment path')
    need(subprocess.check_output(['systemctl','show','--value','-p','LoadState',unit.name],text=True,timeout=6).strip()=='not-found','unit exists')
    for root in ('/etc','/run','/usr/lib','/usr/local/lib'):
        need(not os.path.lexists(P(root)/'systemd/system'/(unit.name+'.d')),'unit overrides')
    def verify(p,v):
        s=p.lstat()
        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and
             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and ident(p)==v,'identity '+p.name)
    verify(dt,BEFORE)
    old=dt.read_bytes()
    data=[]
    for i,c in enumerate(DELTA):
        j=i*8192
        z=zlib.decompressobj(zdict=old[max(0,j-4096):j+12288])
        data.append(z.decompress(base64.b64decode(c),8193))
        need(z.eof and not z.unused_data and len(data[-1])<=8192,'DT delta')
    image=b''.join(data)
    need([len(image),hashlib.sha256(image).hexdigest()]==AFTER,'DT candidate')
    ns={'__name__':'preflight'}
    exec(compile(WORKER,str(worker),'exec'),ns)
    ns['preflight']()
    def gate():
        import time
        end=time.monotonic()+30
        while True:
            state();mon.drain()
            errors=read('/sys/fs/ext4/mmcblk0p24/errors_count')
            need(errors=='0','ext4 errors '+errors)
            sample=temps()
            print('PLATFORM_TEMPERATURE',sample,flush=True)
            need(len(sample)==3 and all(5000<=t<55000 and t!=10000 for t in sample.values()),'thermal protection')
            need(time.monotonic()<end,'thermal headroom timeout')
            if max(sample.values())<=44000:break
            time.sleep(.5)
        need(ident(STAGE/'boot1-env.bin')==ENV_ID,'environment changed')
    gate()
    for p,b,v in [(back,image,AFTER),(worker,WORKER,WID),(unit,UNIT,UID)]:
        with p.open('xb') as handle:
            handle.write(b);handle.flush();os.fchmod(handle.fileno(),0o644);os.fsync(handle.fileno())
        verify(p,v)
    link.symlink_to('../'+unit.name)
    os.sync()
    need(link.is_symlink() and link.resolve(strict=True)==unit,'enable link')
    verify(dt,BEFORE);verify(back,AFTER);verify(worker,WID);verify(unit,UID)
    gate()
    need(exchange(-100,os.fsencode(dt),-100,os.fsencode(back),2)==0,'DT exchange')
    os.sync()
    verify(back,BEFORE);verify(dt,AFTER);verify(worker,WID);verify(unit,UID)
    gate()
    print('PLATFORM_FILES_UPDATED',flush=True)
"""

def platform_install(f,private,src,combined,env,new,boot):
    import runpy,zlib,gzip
    need(new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+I2C_DTB+' && test "${filesize}" = 27684','saved DT loader')
    root=Path(__file__).resolve().parent
    path=root/'e850-residual-stabilization.py'
    checked(path,'f9ee03b653f3d2856dd7ff5e8d3fd90d0d2f6c4f9d36edfc9b2adfc5d5593353',524288)
    m=runpy.run_path(str(path))
    pkg=m['members'](m['checked'](m['P']/m['AUTO'],m['AUTO_SHA']),'AUTONOMOUS_PLATFORM_CANDIDATE_NOT_INSTALLED',29)
    old=pkg[m['DTBS']['ov5647'][0]]
    need(f.ident(old)==I2C_BASE,'base DT')
    trial=(private/'e850-ov-i2c-only-8354f6xn/ov5647-metadata-only.dtb').read_bytes()
    image=compact_metadata(trial)
    need(f.ident(image)==[161412,'6c88894030561c85d9e414daba4aab4d248ff3b022fe34f679fc4729251392d1'] and
         m['parse_fdt'](trial)[1:3]==m['parse_fdt'](image)[1:3],'DT equivalence')
    delta=[]
    for i in range(0,len(image),8192):
        d=old[max(0,i-4096):i+12288]
        z=zlib.compressobj(9,zdict=d)
        b=z.compress(image[i:i+8192])+z.flush()
        need(zlib.decompressobj(zdict=d).decompress(b)==image[i:i+8192],'DT transfer')
        delta.append(base64.b64encode(b).decode())
    worker=checked(root.parent/'platform/e850-debug-kinfo.py','7717b8a93a16684f2c37273c4ec662bca5a509f236cffe074bb55de6e00720d8',8192)
    unit=checked(root.parent/'platform/e850-debug-kinfo.service','5aaea26fc5233f80164c426f51ffcd7ec99cb677e4b53b2f275f4ad8656ecd61',1024)
    compile(worker,'provider','exec')
    paths=[I2C_DTB,I2C_DTB.replace('.dtb','.before-i2c.dtb'),'/usr/local/libexec/e850-debug-kinfo.py',
           '/etc/systemd/system/e850-debug-kinfo.service','/etc/systemd/system/multi-user.target.wants/e850-debug-kinfo.service']
    info=dict(PATHS=paths,BEFORE=I2C_BASE,AFTER=f.ident(image),WORKER=worker,UNIT=unit,
              DELTA=delta,WID=f.ident(worker),UID=f.ident(unit),ENV_ID=f.ident(env))
    combined.update(zip(paths,[info['AFTER'],I2C_BASE,info['WID'],info['UID']]))
    end="    state();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)"
    code='import base64\n'+''.join(n+'='+repr(v)+'\n' for n,v in info.items())+PLATFORM_UPDATE+I2C_POST
    src=f.once(src,'state();mon=Monitor()\n',code+'state();mon=Monitor()\n')
    src=f.once(src,end,'    install_platform(mon)\n'+end)
    need(src.index('    backup()')<src.index('    install_platform(mon)'),'backup order')
    need(len(gzip.compress(src.encode()))<65536,'stage size')
    # Reuse the exact verified transfer from the pre-write failure in this boot.
    earlier=checked(private/'e850-platform-boot-10288fe435/session.log',
                    '110e0c5e15e4640ed2c306958c051d63b7d81d4bf5c4ff7a1bb132c8e17115af',52643)
    fresh=json.loads(checked(private/'e850-tmu-readiness-166e888c4970.json',
                     'af9f8ce7a750b3b53814fce51486d1770faf41e32f5c832d270c5c94d7292b9b',4096))
    digest='689a1a0873cbbc6ac673aea5ceda118dd96ddba454caa9418d803210504efc95'
    need(b'RuntimeError: storage/thermal' in earlier and b'PLATFORM_FILES_UPDATED' not in earlier and
         fresh['boot_sha256']==sha(boot.encode()) and fresh['details'].count('PRESENT=0')==2 and
         {'FILE='+digest,'ENTRY=22:206:207:215:219','EXT4=0','FILE=161412:'+I2C_BASE[1]}<=set(fresh['details']),'pre-write evidence')
    old="        state();mon.drain()\n        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and max(temps().values())<=44000,'storage/thermal')"
    change=PLATFORM_UPDATE.split('    def gate():\n',1)[1].split('\n        need(ident(STAGE/',1)[0]
    need(sha(f.once(src,change,old).encode())==digest,'staged program differs')
    compile(src,'full platform installer','exec')
    header='OLD='+repr(old)+'\nCHANGE='+repr(change)+'\nEXPECTED='+repr(sha(src.encode()))+'\n'
    return header+"""import hashlib
from pathlib import Path
p=Path('/run/e850-platform-boot-10288fe435-preboot/resume-run.py')
data=p.read_bytes()
if p.resolve(strict=True)!=p or hashlib.sha256(data).hexdigest()!='689a1a0873cbbc6ac673aea5ceda118dd96ddba454caa9418d803210504efc95':
    raise RuntimeError('unverified previous program')
updated=data.decode().replace(OLD,CHANGE,1).encode()
if hashlib.sha256(updated).hexdigest()!=EXPECTED:raise RuntimeError('program delta')
exec(compile(updated,__file__,'exec'),{'__file__':__file__,'__name__':'__main__'})
"""


ITMON_DIR='/boot/e850-itmon-test'
ITMON_FILES={
    'itmon-only.dtb':(161455,'d61885fb3639e96bd609e9a96c2a840a1f357c7d4a2fe623287d42b3a02531bf','7e3f0c77'),
    'itmon-trial.cpio.gz':(2767055,'9d1224736d1db9653a41aa57cffa088246ccfcf0b856811bed686d8d7ca212d3','beb317d2')}
ITMON_DTB=[161412,'6c88894030561c85d9e414daba4aab4d248ff3b022fe34f679fc4729251392d1']
JOB_CHECK=r"""
def wait_jobs():
    import time
    end=time.monotonic()+15
    previous=None
    while True:
        rows=subprocess.check_output(['systemctl','list-jobs','--no-legend','--no-pager'],timeout=6).splitlines()
        if not rows:return
        if previous!=rows:
            print('PENDING_JOBS',len(rows),[r[:128] for r in rows[:8]],flush=True)
            previous=rows
        need(time.monotonic()<end,'pending jobs')
        time.sleep(.5)
"""
ITMON_HEALTH=JOB_CHECK+r"""
def idle_for_reboot():
    wait_jobs()
    need(not subprocess.check_output(['who'],text=True,timeout=4).strip() or
         all(len(row.split())>1 and row.split()[1].startswith(('ttyGS','ttyACM')) for row in subprocess.check_output(['who'],text=True,timeout=4).splitlines()),'interactive user')
    busy=set(subprocess.check_output(['ps','-eo','comm='],text=True,timeout=5).split())
    need(not busy.intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt dpkg rsync scp sftp-server'.split()),'active application')
    need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'module state')
    need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')
    need(P('/etc/systemd/system/multi-user.target.wants/e850-debug-kinfo.service').resolve(strict=True)==P('/etc/systemd/system/e850-debug-kinfo.service'),'kinfo unit')
    need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','ext4')
    need(subprocess.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running','system state')
    for cmd in (['systemctl','list-jobs'],['systemd-inhibit','--list']):
        need(not subprocess.check_output(cmd+['--no-legend','--no-pager'],timeout=6).strip(),'pending jobs or inhibitors')
idle_for_reboot()
"""
THERMAL_WAIT=r"""
def wait_thermal(mon):
    import time
    end=time.monotonic()+30
    while True:
        state();mon.drain()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage errors')
        vals=temps()
        need(len(vals)==3 and all(5000<=t<55000 and t!=10000 for t in vals.values()),'thermal protection '+str(vals))
        need(time.monotonic()<end,'thermal headroom timeout '+str(vals))
        if max(vals.values())<=44000:break
        time.sleep(.5)
    print('PAIR_TEMPERATURE',vals,flush=True)

"""
ITMON_POST=THERMAL_WAIT+r"""
node=P('/proc/device-tree/ITMON@0')
opt=(node/'samsung,exynos3830-static-itmon').exists()
dev,=[p for p in P('/sys/bus/platform/devices').iterdir()
       if (p/'of_node').is_symlink() and (p/'of_node').resolve()==node.resolve(strict=True)]
bound=(dev/'driver').is_symlink() and (dev/'driver').resolve(strict=True).name=='exynos-itmon'
irq=read('/proc/interrupts').splitlines()
lines=[sum(bool(re.search(r'\b'+num+r'\s+Level\s+'+name+r'\s*$',s)) for s in irq)
       for num,name in [('494','DATA'),('493','PERI')]]
need(opt==TRIAL,'trial selection')
print('ITMON_OBSERVED',int(opt),int(bound),*lines,flush=True)
if not opt:need(not os.path.lexists(dev/'driver') and lines==[0,0],'original driver state')
"""

ITMON_DISK=r"""
records=split(log.read_bytes())
latency=b'dwmmc_exynos 12100000.dwmmc0: Unexpected interrupt latency'
seen=[]
for seq,raw in records:
    msg=raw.partition(b';')[2].split(b'\n',1)[0]
    if msg==latency:seen.append(seq)
    need(not re.search(rb'I/O error|EXT4-fs (?:error|warning)|JBD2:.*(?:error|abort)|(?:mmc0:|mmcblk0:|12100000\.dwmmc0:).*(?:timeout|timed out|crc error|error -\d+)|Before ITMON',msg,re.I),'storage or bus fault '+str(seq))
need(len(seen)==2 and seen[0]<1865 and seen[1]==1942,'latency history changed')
need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage state')
need(opt and bound and lines==[1,1],'trial binding')
idle_for_reboot()
"""

def itmon_health(f,return_only):
    if not return_only:return ITMON_HEALTH
    # Only the recorded network failure may coexist with orderly return.
    return f.once(ITMON_HEALTH,"    need(subprocess.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running','system state')",
        """    running=subprocess.run(['systemctl','is-system-running'],capture_output=True,text=True,timeout=6)
    failed=subprocess.check_output(['systemctl','list-units','--failed','--plain','--no-pager','--no-legend'],text=True,timeout=6)
    need(running.returncode==1 and running.stdout.strip()=='degraded' and sorted(x.split()[0] for x in failed.splitlines() if x.strip())==['e850-remote-dns.service','e850-wifi.service'],'unexpected failed unit')
    for unit,reason in [('e850-wifi','WLAN_BOOT_STOP kernel fault signature at seq 1942'),('e850-remote-dns','RuntimeError: authenticated DHCP unavailable')]:
        logs=subprocess.check_output(['journalctl','-b','-u',unit,'-o','cat','--no-pager'],text=True,timeout=6)
        need(reason in logs.splitlines(),'network failure changed')""")

def itmon_prepare(f,src,manifest,env,folder):
    import ast,gzip,zlib
    blobs={}
    for name,(size,h,crc) in ITMON_FILES.items():
        data=checked(folder/name,h,size)
        need(len(data)==size and f'{zlib.crc32(data):08x}'==crc,'ITMON file identity')
        blobs[name]=data
    blob=b''.join(blobs.values())
    items={n:f.ident(b) for n,b in blobs.items()}
    tmp='/dev/shm/e850-itmon-'+sha(blob)[:20]
    vals=dict(TMP=tmp,DEST=ITMON_DIR,BLOB_ID=f.ident(blob),ITEMS=items,ENV_ID=f.ident(env))
    stage=CSI_STAGE.replace('/opt','/boot')
    stage=f.once(stage,"('startup.py','startup-plan.json','snapshot.ko','fimc-is.ko','is-cis-ov5647.ko')",repr(tuple(items)))
    stage=f.once(stage,'len(parts)==5','len(parts)==2')
    stage=f.once(stage,'CSI_STAGE_READBACK_PASS','ITMON_STAGE_READBACK_PASS')
    gate=PLATFORM_UPDATE[PLATFORM_UPDATE.index('    def gate():'):PLATFORM_UPDATE.index('    for p,b,v in [(back,')]
    stage=f.once(stage,'d.mkdir(mode=0o700)',"need(d.parent.stat().st_dev==P('/').stat().st_dev,'boot partition')\n"+"d.mkdir(mode=0o700)")
    stage=f.once(stage,'for n,b in parts.items():','for n,b in parts.items():\n    gate()')
    end="    state();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)"
    src=f.once(src,'state();mon=Monitor()\n',ITMON_HEALTH+''.join(k+'='+repr(v)+'\n' for k,v in vals.items())+'state();mon=Monitor()\n')
    body=gate+''.join('    '+line+'\n' for line in stage.splitlines() if line)+"""    fd=os.open(d.parent,os.O_DIRECTORY|os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
    idle_for_reboot()
    gate()
"""
    src=f.once(src,end,body+end)
    need(src.index('    backup()')<src.index('    d.mkdir(') and len(gzip.compress(src.encode()))<65536,'ITMON stage order/size')
    manifest.update({ITMON_DIR+'/'+n:v for n,v in items.items()})
    # The pinned preflight checks the exact booti string. Keep that check
    # independent of the UART callback, changing only the initrd byte count.
    raw=checked(P/'e850-functional-preflight.py',PREFLIGHT_SHA,65536).decode()
    node,=[v for v in ast.parse(raw).body if isinstance(v,ast.FunctionDef) and v.name=='trial_boot']
    trial=f.once(ast.get_source_segment(raw,node),'0x2a2f38','0x2a38cf')
    ns=vars(f).copy()
    exec(compile(trial,'itmon trial_boot','exec'),ns)
    need(ns['trial_boot'].__globals__['reboot_code'] is f.reboot_code,'reboot binding')
    return src,blob,tmp,ns['trial_boot']

PAIR_CAM='/opt/e850-ov-dvfs-test'
PAIR_BLOB=[10836141,'ee7679345e5df787b073897c1c7409679b069659d3ded576e582372988d0a0d9']
PAIR_STAGE=r"""
def pair_inventory(d,hashes,mode,dev):
    def checkdir(p):
        s=p.lstat()
        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and
             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)
    checkdir(d)
    names=set(hashes)
    sub={k.split('/')[0] for k in names if '/' in k}
    for n in sub:checkdir(d/n)
    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)
    for n,h in hashes.items():
        p=d/n
        s=p.lstat()
        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and
             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and
             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)

"""+THERMAL_WAIT+r"""
def pair_guard(mon):
    wait_thermal(mon)
    need(ident(STAGE/'boot1-env.bin')==[131072,ENV_SHA],'environment differs')
    need(not any(row.split()[4].startswith(('/boot/','/opt/e850-ov-dvfs-test/')) for row in read('/proc/self/mountinfo').splitlines()),'nested boot mount')

def pair_write(mon):
    import stat,shutil
    old,d,cam=map(P,(ACTIVE,PEER,CAM))
    dev=P('/').stat().st_dev
    for p in (old.parent,cam.parent):
        s=p.stat()
        need(p.resolve(strict=True)==p and s.st_dev==dev and s.st_uid==0 and not s.st_mode&0o022,'unsafe parent')
    need(not any(os.path.lexists(p) for p in (d,cam)),'peer exists')
    need(shutil.disk_usage(old).free>256*1024*1024,'disk space')
    pair_guard(mon)
    pair_inventory(old,ORIG,0o755,dev)
    tmp=P(TMP)
    need(tmp.parent==P('/dev/shm') and tmp.resolve(strict=True)==tmp and
         any(x[1:3]==['/dev/shm','tmpfs'] for x in map(str.split,open('/proc/mounts'))),'tmpfs')
    with os.fdopen(os.open(tmp,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_uid>=1000 and s.st_nlink==1 and
             s.st_mode&0o7777==0o600 and s.st_size==BLOB_ID[0],'incoming file')
        blob=f.read(BLOB_ID[0]+1)
    need([len(blob),hashlib.sha256(blob).hexdigest()]==BLOB_ID,'incoming checksum')
    offset=0
    incoming={}
    for name,(n,h) in PARTS.items():
        b=blob[offset:offset+n];offset+=n
        need(len(b)==n and hashlib.sha256(b).hexdigest()==h,'incoming part '+name)
        incoming[name]=b
    need(offset==len(blob) and set(incoming)=={k for k in DEST if DEST[k]!=ORIG[k]}|set(CAMHASH),'unexpected changes')
    def syncdir(p):
        fd=os.open(p,os.O_DIRECTORY|os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
    pair_guard(mon)
    for folder,items,mode in ((d,DEST,0o755),(cam,CAMHASH,0o700)):
        folder.mkdir(mode=0o700)
        dirs=sorted({k.split('/')[0] for k in items if '/' in k})
        for k in dirs:(folder/k).mkdir(mode=0o700)
        for k,h in items.items():
            need(not k.startswith('/') and '..' not in k.split('/'),'unsafe path')
            b=incoming[k] if k in incoming else (old/k).read_bytes()
            need(hashlib.sha256(b).hexdigest()==h,'source changed '+k)
            with (folder/k).open('xb') as fp:
                fp.write(b);fp.flush();os.fchmod(fp.fileno(),0o644);os.fsync(fp.fileno())
            mon.drain()
        for k in dirs:
            (folder/k).chmod(mode);syncdir(folder/k)
        folder.chmod(mode);syncdir(folder);syncdir(folder.parent)
        pair_inventory(folder,items,mode,dev)
        pair_guard(mon)
        print('INACTIVE_READBACK',folder.name,len(items),flush=True)
    pair_inventory(old,ORIG,0o755,dev)
    pair_guard(mon)
    print('PAIR_INACTIVE_VERIFIED',flush=True)
"""

PAIR_ACTIVATE=r"""
def pair_activate(mon):
    import ctypes,shutil
    active,peer,cam=map(P,(ACTIVE,PEER,CAM))
    parent=active.parent
    dev=P('/').stat().st_dev
    need(parent==peer.parent and parent.resolve(strict=True)==parent and
         parent.stat().st_dev==dev and parent.stat().st_uid==0 and not parent.stat().st_mode&0o022,'boot parent')
    need(shutil.disk_usage(parent).free>256*1024*1024,'boot space')
    need(not any(row.split()[4]==str(parent) for row in read('/proc/self/mountinfo').splitlines()),'boot mount')
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1','boot1 read protection')
    need(not os.path.lexists(cam/'authorized'),'camera active')
    pair_guard(mon)
    pair_inventory(active,ORIG,0o755,dev)
    pair_inventory(peer,DEST,0o755,dev)
    pair_inventory(cam,CAMHASH,0o700,dev)
    need(len(ORIG)==len(DEST)==20 and len(CAMHASH)==6,'file counts')
    exchange=ctypes.CDLL(None,use_errno=True).renameat2
    exchange.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    fd=os.open(parent,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
    try:
        os.fsync(fd)
        pair_guard(mon)
        idle_for_reboot()
        mon.drain()
        need(exchange(fd,os.fsencode(active.name),fd,os.fsencode(peer.name),2)==0,'exchange errno '+str(ctypes.get_errno()))
        print('ITMON_EXCHANGED',flush=True)
        os.fsync(fd)
    finally:os.close(fd)
    pair_inventory(active,DEST,0o755,dev)
    pair_inventory(peer,ORIG,0o755,dev)
    pair_guard(mon)
    idle_for_reboot()
    print('ITMON_DIRECTORIES_VERIFIED',flush=True)
"""

PAIR_CHECK=r"""
def pair_check(mon):
    dev=P('/').stat().st_dev
    pair_guard(mon)
    pair_inventory(P(ACTIVE),ORIG,0o755,dev)
    pair_inventory(P(PEER),DEST,0o755,dev)
    pair_inventory(P(CAM),CAMHASH,0o700,dev)
    need(not (P('/proc/device-tree/ITMON@0')/'samsung,exynos3830-static-itmon').exists(),'pair already selected')
    need(not os.path.lexists(P(CAM)/'authorized'),'unexpected camera authorization')
    pair_guard(mon)
    idle_for_reboot()
    print('PAIR_TRIAL_INPUTS_VERIFIED',flush=True)
"""

OPP_DIR='/boot/e850-opp-test'
OPP_ROOT=Path('/tmp/e850-opp-dvfs-gfz3teqo/candidate')
OPP_STEM='/exynos_is@14440000/is_dvfs/table0'

def opp_stage(f,src,active,*,dm=False):
    """Reuse the proven writer but create only the third, inactive directory."""
    root,role=(PORT_ROOT,'ports') if dm=='ports' else (DM_ROOT,'dm') if dm else (OPP_ROOT,'opp')
    items=itmon_pair_files(root,role)
    parts={n:checked(root/n,h,9000000) for n,h in sorted(items.items()) if active[n]!=h}
    need(set(parts)|({'ov5647.dtb'} if dm and items['ov5647.dtb']==active['ov5647.dtb'] else set())=={'boot-identity.json','trial-boot-plan.json','ov5647.dtb','trial-initramfs.cpio.gz',
                      'core/sha256.txt','core/exynos_acme.ko'},'new boot inventory')
    blob=b''.join(parts.values())
    tmp='/dev/shm/e850-opp-'+sha(blob)[:20]
    writer='def pair_write(mon):'+PAIR_STAGE.split('def pair_write(mon):')[1]
    writer=f.once(writer,'old,d,cam=map(P,(ACTIVE,PEER,CAM))','old,d=map(P,(ACTIVE,OPP))')
    writer=f.once(writer,'(old.parent,cam.parent)','(old.parent,)')
    writer=f.once(writer,'for p in (d,cam)','for p in (d,)')
    writer=f.once(writer,'|set(CAMHASH)','')
    writer=f.once(writer,'((d,DEST,0o755),(cam,CAMHASH,0o700))','((d,OPPHASH,0o755),)')
    writer=f.once(writer,'k for k in DEST if DEST[k]!=ORIG[k]','k for k in OPPHASH if OPPHASH[k]!=ORIG[k]')
    if dm=='ports':
        retired=itmon_pair_files(Path.home()/'.local/share/e850-evidence/e850-retired-dm-lrzaup_n/candidate','dm')
        inherited={n:h for n,h in retired.items() if n not in parts}
        need(len(inherited)==14 and all(active[n]==items[n]==h for n,h in inherited.items()),'exact reusable inputs')
        writer='RETIRED='+repr(DM_DIR)+'\nDMFILES='+repr(retired)+'\n'+writer
        writer=f.once(writer,'    pair_inventory(old,ORIG,0o755,dev)\n    tmp=P(TMP)',
            "    pair_inventory(old,ORIG,0o755,dev)\n    pair_inventory(P(RETIRED),DMFILES,0o755,dev)\n    tmp=P(TMP)")
        writer=f.once(writer,"            with (folder/k).open('xb') as fp:", """            if k not in incoming:
                orig=P(RETIRED)/k
                need(DMFILES[k]==h and ident(orig)==[len(b),h] and not os.path.lexists(folder/k),'reused input')
                os.rename(orig,folder/k)
                syncdir(orig.parent);syncdir((folder/k).parent)
                mon.drain()
                continue
            with (folder/k).open('xb') as fp:""")
        writer=f.once(writer,"    print('PAIR_INACTIVE_VERIFIED',flush=True)",
            "    pair_inventory(P(RETIRED),{n:DMFILES[n] for n in incoming},0o755,dev,{'dvs'})\n    print('PAIR_INACTIVE_VERIFIED',flush=True)")
        src=f.once(src,'def pair_inventory(d,hashes,mode,dev):','def pair_inventory(d,hashes,mode,dev,empty=frozenset()):')
        src=f.once(src,"    for n in sub:checkdir(d/n)","    sub.update(empty)\n    for n in sub:checkdir(d/n)")
    vals=dict(OPP=PORT_DIR if dm=='ports' else DM_DIR if dm else OPP_DIR,OPPHASH=items,TMP=tmp,BLOB_ID=f.ident(blob),PARTS={n:f.ident(v) for n,v in parts.items()})
    body=''.join(n+'='+repr(v)+'\n' for n,v in vals.items())+writer
    src=f.once(src,'state();mon=Monitor()\n',body+'state();mon=Monitor()\n')
    src=f.once(src,'    pair_check(mon)\n','    pair_check(mon)\n    pair_write(mon)\n    idle_for_reboot()\n')
    need(src.index('    backup()')<src.index('    pair_check(mon)')<src.index('    pair_write(mon)') and
         not any(s in src for s in ('renameat2','saveenv','poweroff','systemctl reboot','insmod ')),'inactive scope')
    compile(src,'inactive OPP','exec')
    return src,blob,tmp,items

def opp_measure(f,base):
    import runpy
    parse=runpy.run_path(str(Path(__file__).with_name('e850-residual-stabilization.py')))['parse_fdt']
    nodes=parse(checked(OPP_ROOT/'ov5647.dtb','b436757413453bf8e76bc87f3434060c2cbb31e3a3fa5024032fa90545ac0d7d',161412))[2]
    props=nodes[OPP_STEM]
    need(len(props)==237,'camera table inventory')
    digest=sha(b''.join(k.encode()+b'\0'+props[k] for k in sorted(props)))
    worker=base.TARGET.split('WORKER="""')[1].split('"""')[0]
    need('sched_setaffinity' in worker and 'monotonic()+8' in worker and 'time.sleep(.065)' in worker,'worker')
    compile(worker,'CPU workload','exec')
    return ('WORKER='+repr(worker)+'\nTABLE_SHA='+repr(digest)+'\n'+
            PAIR_STAGE[PAIR_STAGE.index('def pair_guard(mon):'):PAIR_STAGE.index('def pair_write(mon):')]+CPU_RAIL+OPP_OBSERVE)

OPP_OBSERVE=r"""
def measure_opp(mon):
    path=P('/proc/device-tree/exynos_is@14440000/is_dvfs/table0')
    props={p.name:p.read_bytes() for p in path.iterdir() if p.name!='name'}
    need(len(props)==237 and hashlib.sha256(b''.join(k.encode()+b'\0'+props[k] for k in sorted(props))).hexdigest()==TABLE_SHA,'live camera DVFS table')
    need(opt and bound and lines==[1,1],'ITMON after trial')
    need(read('/sys/module/exynos_acme/initstate')=='live','ACME')
    print('TABLE_READBACK',len(props),flush=True)
    idle_for_reboot()
    observe_cpu(mon)
    idle_for_reboot()
"""

def installed_profile(prof,manifest):
    # The original profile is still required for pre-exchange and recovery.
    name='trial-initramfs.cpio.gz'
    path=str(Path(I2C_DTB).parent/name)
    old=[2764600,'43f55b3e12f592c9528ee30ceca8588ce8d25c5fbe555999f726522475e3bbc9']
    live=[2764600,'ffdfc0a2ec272877f6b208c1ea1d08765da8d53d8cf1588928e46d0938ce1088']
    files=[dict(row) for row in prof['boot_files']]
    need(len(files)==len({row['target_path'] for row in files})==3,'boot file inventory')
    row,=[r for r in files if r['target_path']==path]
    need([row['bytes'],row['sha256']]==old and manifest[path]==live and
         manifest[PAIR_DIR+'/'+name]==old,'installed initramfs pair')
    row['bytes'],row['sha256']=live
    need(all(manifest.get(r['target_path'],[r['bytes'],r['sha256']])==[r['bytes'],r['sha256']]
             for r in files),'conflicting boot identities')
    return dict(prof,boot_files=files)

def opp_checkpoint(private):
    trial=private/'e850-itmon-boot-305950c09b'
    live=trial/'e850-itmon-boot-5e5b9b982d'
    checked(trial/'session.log','e37b1f9acbf5aa63e16b4a1301701eedd9c587d4c82a307c4fedfe6fc71a905f',2000000)
    data=json.loads(checked(trial/'cpu.json','21bca99e90432d1641227c103783318a0cd7724eea27e36e3dbf3e9e82eee228',13614))
    need(len(data['rows'])==157,'trial rows')
    for i,phase in enumerate(('cpu0','cpu4')):
        before,after,_=data['stats'][phase]
        ticks=lambda rec:{int(k):int(t) for k,t in (line.split() for line in rec[i]['ticks'].splitlines())}
        first,last=ticks(before),ticks(after)
        need(len(first)==12 and all(last[k]>first[k] for k in first) and
             after[i]['total']>before[i]['total'] and all(r[i+2] in first and r[i+4] in first
             for r in data['rows'] if r[0]==phase),'trial policy '+phase)
    boot=json.loads(checked(live/'restored-boot.json','e80dd0110f750840ed20ddf0109e2072443f388098863c41407d2250eecb4a2b',484))['boot']
    for folder in (trial,live):
        checked(folder/'itmon.txt','472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48',23)
        checked(folder/'after-boot1-env.bin','01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e',131072)
    status=json.loads(checked(private/'e850-tmu-status-3e6cf9f6ab1c.json','dd14fd6477d19e988d042ff29f58fa82a2effdf9403b7c9a78fdf672d1d5d0fb',16384))
    prefix=[150362,'37222856a7bf74f8725eac4e2769c86aad91076352ef9d2182ef5689cbb94510']
    need(status['boot_sha256']==sha(boot.encode()) and status['status']=='WLAN_DHCP_OBSERVED' and
         status['steps']==[[i,0] for i in range(23)] and
         {'LIVE=77:77','FAILED=0','EXT4=0','LOGHASH='+prefix[1],'LOGSIZE=150362','LAST=1861',
          'HDMIPASS=1','BOOTRO=1','NDEFER=0','BOUND=ITMON@0','IERR=0','GUI=loaded:active:running'}<=set(status['details']),'returned boot')
    return live,boot,status,prefix,1861

def dm_checkpoint(private):
    live=private/'e850-itmon-boot-77cf874798'
    boot=json.loads(checked(live/'restored-boot.json','24880ed17f56d17e7af15bf7600e6f181561849069ed9a5b2799831435c9341c',484))['boot']
    checked(live/'itmon.txt','472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48',23)
    checked(live/'session.log','9af40dd675edda5384680ac6592b79c39199a2250c64d200dfd0ac542c9f3a90',2000000)
    status=json.loads(checked(private/'e850-tmu-status-880bc3c20e6c.json','96c9b501b09b51c15d9758939f575f1d8f59f81fcfb82a5d3df43241fb0af411',16384))
    prefix=[161134,'c94502740913a64acde5e721701c43574ffbf927ab29ff8de44aab354ac9edfc']
    need(status['boot_sha256']==sha(boot.encode()) and status['status']=='WLAN_DHCP_OBSERVED' and
         status['steps']==[[i,0] for i in range(26)] and
         {'LIVE=77:77','FAILED=0','EXT4=0','LOGHASH='+prefix[1],'LOGSIZE=161134','LAST=2020',
          'HDMIPASS=1','BOOTRO=1','NDEFER=0','BOUND=ITMON@0','IERR=0','GUI=loaded:active:running',
          'OBS=acme_errors:1','OBS=table:237:97042fc6fc08eb64a732340a203f45018c3db47abd2b79843068b1cedf1ff3e8'}<=set(status['details']),'DM baseline')
    return live,boot,status,prefix,2020

def ports_checkpoint(private):
    live=private/'e850-itmon-boot-54a9b733af'/'e850-itmon-boot-0327557fce'
    boot=json.loads(checked(live/'restored-boot.json','86b4fd891242e6973c5a4f24a208583fb2650bb34446461a04ca154be8576db5',484))['boot']
    checked(live/'itmon.txt','472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48',23)
    checked(live.parent/'session.log','dff0052c8187a35b000e084d493e9a728d26bf9389a0db614cd248c9467e1ab5',2000000)
    status=json.loads(checked(private/'e850-tmu-status-d4c619e6dcca.json','c16be29c1cf3ea36bc79f65c27962cb2cc42638fbc7830f856248ecbdaa7271d',16384))
    prefix=[161265,'6fb0d154f6b5d1ce2b7ef4d40368cda2e4826546ee15354a308c0ced9ee82345']
    need(status['boot_sha256']==sha(boot.encode()) and status['status']=='CURRENT_WLAN_DHCP_OBSERVED' and
         status['steps']==[[i,0] for i in range(26)] and
         {'LIVE=77:77','FAILED=0','EXT4=0','LOGHASH='+prefix[1],'LOGSIZE=161265','LAST=2021',
          'HDMIPASS=1','BOOTRO=1','NDEFER=0','BOUND=ITMON@0','IERR=0','GUI=loaded:active:running',
          'OBS=acme_errors:1','OBS=table:237:97042fc6fc08eb64a732340a203f45018c3db47abd2b79843068b1cedf1ff3e8'}<=set(status['details']),'ports baseline')
    return live,boot,status,prefix,2021

# Recovery-only. These four records belong to one specific measured boot.
# A future tx timeout may not print WARNING again (WARN_ONCE).
WLAN_RECOVERY_EVENTS={
    2516:'3476e0ad8a1724a851bc2601af32c95435d11c2be6baeda4b8f1bc3fc06bed56',
    2517:'b107d2198f5713cbd93cb06db089760867ad42e9daa855ed8912c0120f80e5ad',
    2563:'76a53ad96875109e76c4777244fbf1e584077e4dd1f1ebffd13699ef826f238b',
    2600:'48d0df4652ede0264a91ea7840662a23b2492cca34c97139cc7267d27355279c',
}

WLAN_RECOVERY_CHECK=r"""
def recovered_wifi():
    dev=P('/sys/class/net/wlan0')
    q={p.parent.name:int(read(p)) for p in (dev/'queues').glob('tx-*/tx_timeout')}
    need(read(dev/'operstate')=='up' and read(dev/'carrier')=='1' and
         (dev/'device/driver').resolve(strict=True).name=='scsc_wlbt' and
         q.get('tx-8')==2 and sum(q.values())==2 and
         read(dev/'statistics/tx_errors')=='0' and int(read(dev/'statistics/tx_bytes'))>33539404,
         'wireless recovery not stable')
    need(float(read('/proc/uptime').split()[0])>1168,'short observation')
def check_history(n,b,msg):
    if n in EVENTS:
        need(n not in OBSERVED and hashlib.sha256(b).hexdigest()==EVENTS[n],'wireless record mismatch')
        OBSERVED.add(n)
        print('WLAN_HISTORICAL_FAULT',n,EVENTS[n],flush=True)
    else:
        need(not re.search(r'NETDEV WATCHDOG|slsi_net_tx_timeout',msg,re.I),'new network fault')
    return n==2517 and n in OBSERVED
OBSERVED=set()
"""

def recovery_preflight(f,s,boot):
    need(sha(boot.encode())=='d526d317dfdb2f1fe93b1a365a777a77dfebd26552426ee245108fe82c7eda70','wrong recovery boot')
    need('pair_check(mon)' in s and not any(v in s for v in ('pair_write','renameat2','insmod ','saveenv','systemctl reboot','poweroff')),'recovery only')
    old="int(read('/proc/sys/kernel/tainted'))==12288"
    need(s.count(old)==2,'taint gates')
    s=s.replace(old,"int(read('/proc/sys/kernel/tainted'))==(12288 | 512)")
    s=f.once(s,'class Monitor:',"EVENTS="+repr(WLAN_RECOVERY_EVENTS)+"\n"+WLAN_RECOVERY_CHECK+"\nclass Monitor:")
    old="need(not(re.search(FAULT,msg,re.I) and not re.search(BENIGN,msg)),'Kernel fault seq='+str(n)+' '+msg)"
    s=f.once(s,old,"known=check_history(n,b,msg);need(known or not(re.search(FAULT,msg,re.I) and not re.search(BENIGN,msg)),'Kernel fault seq='+str(n)+' '+msg)")
    s=f.once(s,"    state();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)",
        "    state();mon.drain();need(OBSERVED==set(EVENTS),'incomplete historical records');recovered_wifi();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)")
    compile(s,'recovery','exec')
    return s

def recovery_faults(ctl,m,a,d):
    out=m.query(a,ctl.FAULT,60)
    lines=d.faults(out)
    need(len(lines)==1 and re.fullmatch(r'\[\s*574\.170861\] WARNING: CPU: 2 PID: 0 at net/sched/sch_generic\.c:468 dev_watchdog\+0x338/0x484\s*',lines[0])
         and not re.search(r'(?m)^\[\s*\d+\.\d+\].*E850_CORE STOP',out),'unreviewed kernel fault')
    print('WLAN_RECOVERY_ONLY',lines[0],flush=True)

def after_wlan_return(private):
    live=private/'e850-itmon-boot-dd753d6ee5'
    boot=json.loads(checked(live/'restored-boot.json','55a3558cefe10a7236b6bf5363e13e35333ac3f394306521f35e06dafd150445',484))['boot']
    checked(live/'itmon.txt','472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48',23)
    checked(live/'session.log','bbacd18b83e90867cbeb691a53f0f952addd7c73852c245d053e30f28fab24b8',2000000)
    status=json.loads(checked(private/'e850-tmu-status-afb395723742.json','ece75de8199bf25687f2fd7138ba99c68d4a43130c5024cd071689c13e4fe45b',16384))
    prefix=[161362,'8afd9022960c46a795c4cba11b3a0e6519256f4df538ff28897dd71a964213c6']
    need(status['boot_sha256']==sha(boot.encode()) and status['status']=='WLAN_DHCP_OBSERVED' and
         status['steps']==[[i,0] for i in range(26)] and
         {'LIVE=77:77','FAILED=0','EXT4=0','LOGHASH='+prefix[1],'LOGSIZE=161362','LAST=2022',
          'HDMIPASS=1','BOOTRO=1','NDEFER=0','BOUND=ITMON@0','IERR=0','GUI=loaded:active:running',
          'OBS=acme_errors:1','OBS=table:237:97042fc6fc08eb64a732340a203f45018c3db47abd2b79843068b1cedf1ff3e8'}<=set(status['details']),'ports baseline')
    return live,boot,status,prefix,2022

def healthy_wlan_boot(f,s):
    """Enforce a clean boot and detect even a second timeout after WARN_ONCE."""
    check="""    link=P('/sys/class/net/wlan0')
    counters=list((link/'queues').glob('tx-*/tx_timeout'))
    need(counters and (link/'queues/tx-8/tx_timeout') in counters and
         all(read(p)=='0' for p in counters) and read(link/'carrier')=='1' and
         read(link/'operstate')=='up' and read(link/'statistics/tx_errors')=='0',
         'wireless link or queue fault')
"""
    return f.once(s,'def state():\n','def state():\n'+check)

def verify_port_startup(trial,digest):
    with zipfile.ZipFile(io.BytesIO(checked(trial/'restored-service.zip',digest,1048576))) as z:
        need(z.testzip() is None,'trial archive CRC')
        raw=z.read('e850-platform-startup.kmsg')
    for marker in (b'Initialize cpufreq policy0',b'Initialize cpufreq policy4',
                   b'E850_CAMERA_SENSOR_READY device_id=1',b'is_sensor_probe(0)',
                   b'OV5647 bound to sensor instance 1'):
        need(raw.count(marker)==1,'trial marker '+marker.decode())
    for marker in (b'cannot find cpufreq domain',b'dm_scaler: failed',b'DM scaler registration failed',
                   b'is_sensor_probe(-',b'WARNING: CPU:',b'slsi_net_tx_timeout',b'NETDEV WATCHDOG',
                   b'Failed to scale frequency',b'EXT4-fs error',b'I/O error'):
        need(marker not in raw,'trial event '+marker.decode())

def ports_return(private):
    live=private/'e850-itmon-boot-ba6f0eadda'/'e850-itmon-boot-46c1f6c22b'
    trial=live.parent
    verify_port_startup(trial,'9761240d6fdd3b0511d6264600ececf2d6cfbc790457e90a96950f4436680606')
    data=json.loads(checked(trial/'cpu.json','55f3161b04381640600d180bead1e754e07b49008e96e96edcf58a3a8dbd30fe',13554))
    need(len(data['rows'])==156,'trial rows')
    for i,phase in enumerate(('cpu0','cpu4')):
        before,after,_=data['stats'][phase]
        ticks=lambda rec:{int(k):int(t) for k,t in (line.split() for line in rec[i]['ticks'].splitlines())}
        first,last=ticks(before),ticks(after)
        need(len(first)==12 and all(last[k]>first[k] for k in first) and
             after[i]['total']>before[i]['total'] and all(r[i+2] in first and r[i+4] in first
             for r in data['rows'] if r[0]==phase),'trial policy '+phase)
    for folder in (trial,live):
        checked(folder/'itmon.txt','472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48',23)
        checked(folder/'after-boot1-env.bin','01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e',131072)
    boot=json.loads(checked(live/'restored-boot.json','cca629a21041d277e2e4d801ad71ac2b2a4484d3e82a89f2c5f2b990438a28f6',484))['boot']
    checked(live.parent/'session.log','d57aa27abbe0bccb8cea3d510f7ee9f885aea836ba662393e85b7b11e34e8f62',2000000)
    status=json.loads(checked(private/'e850-tmu-status-02efa420b7a0.json','1e0daf0523568ed3f9fc017adc1ee102e1003f5b1fda3162545321e9b2ccead0',16384))
    prefix=[161134,'db260314c788cfadc0301ab0f9c7200ab64dab09bd2007eaf30781bdcccb6d73']
    need(status['boot_sha256']==sha(boot.encode()) and status['status']=='WLAN_DHCP_OBSERVED' and
         status['steps']==[[i,0] for i in range(26)] and
         {'LIVE=77:77','FAILED=0','EXT4=0','LOGHASH='+prefix[1],'LOGSIZE=161134','LAST=2020',
          'HDMIPASS=1','BOOTRO=1','NDEFER=0','BOUND=ITMON@0','IERR=0','GUI=loaded:active:running',
          'TAINT=12288','OBS=acme_errors:1','OBS=table:237:97042fc6fc08eb64a732340a203f45018c3db47abd2b79843068b1cedf1ff3e8'}<=set(status['details']),'ports baseline')
    return live,boot,status,prefix,2020

def tmu_boot(review,*,settled=False,hdmi=False,i2c=False,persist=False,itmon=False,return_only=False,wlan=False,pair_stage=False,pair_trial=False,pair_resume=False,pair_install=False,shutdown=False,measure=False,desktop=False,opp=False,opp_install=False,dm=False,recovery=False,ports_install=False):
    need(not ports_install or (opp_install and not dm and not recovery),'ports default path')
    need(not recovery or (dm=='ports' and not opp and not pair_install and pair_trial and wlan and not any((measure,desktop,shutdown,itmon,persist,i2c,hdmi,return_only,pair_resume,pair_stage))),'recovery scope')
    need(not dm or opp or recovery,'DM trial requires OPP checks')
    need(sum((shutdown,measure,bool(desktop),opp))<=1,'distinct transactions')
    current=shutdown or measure or desktop or opp or recovery
    need(not opp_install or (pair_install and pair_trial and not current and not pair_resume),'OPP installation path')
    """Orderly saved-profile boot. Only the explicit I2C mode edits a RAM FDT."""
    need(os.geteuid()==0,'WSL FTDI access')
    os.umask(0o077)
    private=Path.home()/'.local/share/e850-evidence'
    prev=private/'e850-ov-trial-20261215-163650-b07f47'
    raw=checked(prev/'restored-service.zip','860cb8f2a169124097715b018c23165a7aaba1ff37eeefa7cf28280bca575680',27047)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        need(archive.testzip() is None,'Restored archive CRC')
        boot=json.loads(archive.read('result.json'))['boot']
    status=json.loads(checked(private/'e850-tmu-readiness-69bdc7d55c2f.json','254c365b7a0b4661ab2e93604fd324943ecd8dcb152c9ddade4f98efe2e6dfcf',4096))
    need(status['boot_sha256']==sha(boot.encode()) and status['status']=='COLLECTED','Restored boot')
    prefix=[148907,'bdecdebcd83da4a81c9e2e3b4ef14b943459203fb23e85ec546561d410c31269']
    last=1842
    hdsha='7e00d152f12a8b8a882f1666ad12f1a73fc5121889d3801d55889e81d7297104'
    if settled:
        prevboot=private/'e850-tmu-boot-e8a176aad6/restored-boot.json'
        boot=json.loads(checked(prevboot,'20ef68d210ca31543963d9c0c3eae52458c1e37553aba2e31699d40e1b30f909',484))['boot']
        status=json.loads(checked(private/'e850-tmu-status-afda781918ab.json','3bda66f2c8053ced6f57fd574e73eacb5c33792dfe1d736a866bdfc6656b9ec6',8192))
        need(status['boot_sha256']==sha(boot.encode()) and status['status']=='WLAN_DHCP_OBSERVED','Settled boot')
        prefix=[147884,'5995acebd1f6e434344bd3f0b199f31d87465866d12a249d2c7fcf91ef2e9a2c']
        last=1836
        hdsha='11bdf77b4342f9d8c0902d09c2235f0ddb60029a067a73d6b1c20dfefb9c1d37'
        need({'SAMPLES=3','MODULES=22','FAILED=0','HDHASH='+hdsha,'LOGHASH='+prefix[1],
              'LOGSIZE='+str(prefix[0]),'LAST='+str(last)}<=set(status['details']),'Settled service evidence')
    if hdmi:
        need(settled,'settled service required')
        boot=json.loads(checked(private/'e850-tmu-boot-f636860534/restored-boot.json','081f8563ddb9123b6beb5d3b7e2029a0e7f5d128d093574cf493431e6687ab6b',484))['boot']
        status=json.loads(checked(private/'e850-tmu-status-7232237a0c4b.json','aeed774550082d2c4bfc60edd24b2fad3f59f0b9d7bffd0dd08fb2869905123d',8192))
        prefix=[147033,'bd346b37d5ad006184904b0244510c14c2c1be192c267e069105499e5bc508b6']
        last=1830
        hdsha='d632dbfdefb3097cf8c595bfbf3f785fb276eb41281678281f11edce604150f7'
        need(status['boot_sha256']==sha(boot.encode()) and status['status']=='WLAN_DHCP_OBSERVED' and
             {'SAMPLES=3','MODULES=22','FAILED=1','SERVICE=e850-hdmi-init:failed:exit-code','HDMIPASS=0','OPS=0','WRITES=0','RESULT=absent',
              'HDHASH='+hdsha,'LOGHASH='+prefix[1],'LOGSIZE='+str(prefix[0]),'LAST='+str(last)}<=set(status['details']),'HDMI boot evidence')
    if i2c:
        need(settled and not hdmi,'incompatible modes')
        boot=json.loads(checked(private/'e850-tmu-boot-14584e0733/restored-boot.json','9f93811859a53ae29a542e5e35260c5483570b6ef7490d920cceb286609db434',484))['boot']
        status=json.loads(checked(private/'e850-tmu-status-1a0822033f29.json','8509b4552ab6812cc22fb2a19b195a9d8d6cc5f533cf5bac5a393c588bf78302',8192))
        obs=json.loads(checked(private/'e850-tmu-readiness-449c25b17a83.json','d5bad794ba18123b15269fee7d74056f2274eb721d04e1815833b0f3720b7b79',4096))
        prefix=[146666,'9d3e387e210cd069e3eb6d05b6574678c172a8656eb370199ad2129b761ad78b']
        last=1827
        hdsha='e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8'
        need(status['boot_sha256']==obs['boot_sha256']==sha(boot.encode()) and obs['status']=='COLLECTED' and
             {'FILE=161412:'+I2C_BASE[1],'COUNT=77','BOUND=debug-kinfo','ACTIVE=0','GUIAPP=0','EXT4=0'}<=set(obs['details'])
             and {'HDHASH='+hdsha,'FAILED=0','LOGHASH='+prefix[1],'HDMIPASS=1'}<=set(status['details']),'I2C evidence')
    if persist:
        need(settled and not i2c and not hdmi,'platform mode')
        boot=json.loads(checked(private/'e850-i2c-boot-6fd9bb172a/restored-boot.json','2d1a31804ff64559f612737fcbc7cfd8178e9ec3464390518383de795eecd242',484))['boot']
        status=json.loads(checked(private/'e850-tmu-status-e8445c073111.json','68f18e5a65e2eeabb702eeb1cd49e4d02e1d762b058e89c3b00f780dc6bd00b9',8192))
        obs=json.loads(checked(private/'e850-tmu-readiness-73950a81a92c.json','35aa0b01ffc8c40b21c636b22dcd8706d08088942604d7228d1def0d30b448cb',4096))
        prefix=[146561,'7097e16218ce290d17fa2bff39ad03d5416fe9ac0dc97e82576b090936b7a77e']
        last=1826
        hdsha='e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8'
        need(status['boot_sha256']==obs['boot_sha256']==sha(boot.encode()) and obs['status']=='COLLECTED' and
             {'FILE=161412:'+I2C_BASE[1],'COUNT=76','DEFER=debug-kinfo','ACTIVE=0','GUIAPP=0','EXT4=0'}<=set(obs['details'])
             and {'HDHASH='+hdsha,'FAILED=0','LOGHASH='+prefix[1],'HDMIPASS=1','NEW=yes','ORIGIN=no'}<=set(status['details']),'platform evidence')
    if itmon:
        need(settled and not (persist or i2c or hdmi),'exclusive ITMON trial')
        prev=private/'e850-platform-boot-37abc00e55'
        boot=json.loads(checked(prev/'restored-boot.json','5dae3d7090982e910b0d9e0d59a3c83c6bbcc916db849566b5cc5772f02fc17b',484))['boot']
        status=json.loads(checked(private/'e850-tmu-status-4a182ac29e5d.json','cc09b39cff376333ea0f8bc6728114d52a9bacd25b184a6201223b311a46c976',8192))
        obs=json.loads(checked(private/'e850-tmu-readiness-a3f104f8a032.json','fa5ea50158f3aabdb886e29250acca74d928113d4c4da8eff4e2281dd832bb07',4096))
        prefix=[146653,'2f6afc7562eccfcaf2c5bc5a8833cf13ce8b477c6eca4c6f8f4812b952e788ce']
        last=1827
        hdsha='e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8'
        need(status['boot_sha256']==obs['boot_sha256']==sha(boot.encode()) and obs['status']=='COLLECTED' and
             status['status']=='WLAN_DHCP_OBSERVED' and {'FILE=161412:'+ITMON_DTB[1],'COUNT=77','BOUND=Y',
             'PRESENT=0','ACTIVE=0','GUIAPP=0','EXT4=0'}<=set(obs['details']) and {'HDHASH='+hdsha,'FAILED=0',
             'LOGHASH='+prefix[1],'LOGSIZE=146653','LAST=1827','NEW=yes','ORIGIN=no'}<=set(status['details']),'current platform evidence')
    if wlan:
        need(settled and not any((hdmi,i2c,persist,itmon,return_only)),'saved WLAN boot only')
        prev=private/'e850-itmon-boot-26b625d472/e850-itmon-return-f08c318fd6'
        boot=json.loads(checked(prev/'restored-boot.json','3485c123e4173e74db9ce7ec4f33f8d88b2d60e8560bbea862e3d034a3d5ba5c',484))['boot']
        status=json.loads(checked(private/'e850-tmu-status-8849f628ce84.json','aa3787bfea758bb407097fd2555c23281be0145321d3275f121fda59de38b381',16384))
        update=json.loads(checked(private/'e850-wlan-worker-f471352925d2.json','729f0ed1907d72f97eaf9ac0836076343acb4f25bd0e01b9f139b2dbbaf96d75',8192))
        prefix=[146653,'57c9db2ad9aab12524e0bb2d89c5ecd060393251fd3c4a6515f76f15425c7377']
        last=1827
        hdsha='e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8'
        need(status['boot_sha256']==sha(boot.encode()) and status['status']=='CURRENT_WLAN_DHCP_OBSERVED' and
             {'LIVE=77:77','FAILED=0','DIRECT=1','EXT4=0','NEW=yes','HDHASH='+hdsha,'LOGHASH='+prefix[1],
              'LOGSIZE=146653','LAST=1827'}<=set(status['details']) and update['steps']==[[i,0] for i in range(20)]
             and update['repair'][-1]=='WLAN_REPAIR=UPDATED' and update['restart']=='NOT_RUN','WLAN update evidence')
    if pair_stage or pair_trial:
        need(not (pair_stage and pair_trial),'stage and trial are distinct')
        need(wlan,'pair needs updated WLAN')
        prev=private/'e850-platform-boot-4c1dbfce19'
        boot=json.loads(checked(prev/'restored-boot.json','7bac1422506d81266e3148b6c0ba75443a2d8a129f8ce0a637003b0fbe4c51ef',484))['boot']
        status=json.loads(checked(private/'e850-tmu-status-acea5d10c6c1.json','4404fe68e1f0f7d301cfb9d5eb308303aee54c39a9e6f432039122707de06fd5',16384))
        prefix=[146692,'479dfd3c945f29c13b1ec71b2296a151982e5a1188cec16ca1b0eaca9817fdfb']
        need(status['boot_sha256']==sha(boot.encode()) and
             {'LIVE=77:77','FAILED=0','EXT4=0','HDHASH='+hdsha,'LOGHASH='+prefix[1],
              'LOGSIZE=146692','LAST=1827'}<=set(status['details']),'pair evidence')
    if current:
        need(pair_trial and not pair_resume and not pair_install,'current profile')
        live=private/'e850-itmon-boot-b4f5248025'
        boot=json.loads(checked(live/'restored-boot.json','64e80b7a3b7e25845248e664f1ebe676d853ca22c38395a6e76983943c429ec1',484))['boot']
        checked(live/'itmon.txt','472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48',23)
        status=json.loads(checked(private/'e850-tmu-status-47e479bfcf5d.json','b8ee7667b06a6ca7c5e73667653018b74f357bd1048bf89e63dc5bc4f534019b',16384))
        prefix=[150803,'8772c6d7be0404e70ca5884809489982ae59cd6997881c7e51f572ea4393fdaa']
        last=1865
        need(status['boot_sha256']==sha(boot.encode()) and status['status']=='CURRENT_WLAN_DHCP_OBSERVED' and
             {'LIVE=77:77','FAILED=0','EXT4=0','HDHASH='+hdsha,'LOGHASH='+prefix[1],
              'LOGSIZE=150803','LAST=1865','HDMIPASS=1','BOOTRO=1','NDEFER=0','BOUND=ITMON@0','IERR=0','GUI=loaded:active:running'}<=set(status['details']),'default evidence')
    if ports_install:
        live,boot,status,prefix,last=ports_return(private)
        need('HDHASH='+hdsha in status['details'],'HDMI after ports')
    elif dm:
        live,boot,status,prefix,last=(ports_checkpoint(private) if recovery else after_wlan_return(private)) if dm=='ports' else dm_checkpoint(private)
        need('HDHASH='+hdsha in status['details'],'HDMI after OPP')
    elif opp_install:
        live,boot,status,prefix,last=opp_checkpoint(private)
        need('HDHASH='+hdsha in status['details'],'HDMI after return')
    elif pair_install:
        need(pair_trial and not pair_resume,'pair activation mode')
        live=private/'e850-itmon-boot-1be8c2af6c'
        boot=json.loads(checked(live/'restored-boot.json','7144819db5078dba106201d2549ce4f6d38dc0c01739e375fea745de5f4af437',484))['boot']
        checked(live/'itmon.txt','472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48',23)
        status=json.loads(checked(private/'e850-tmu-status-05277113cb7b.json','803cbe7d22e4f2941aefb4eedce7ac3f0e580dbc0f64a3744727dfb13238a6d4',16384))
        prefix=[150803,'70d394392a36acaa376864c1848719bbfc92b8ec5c5a73715a2e55d04b4ee987']
        last=1865
        need(status['boot_sha256']==sha(boot.encode()) and status['status']=='WLAN_DHCP_OBSERVED' and
             {'LIVE=77:77','FAILED=0','EXT4=0','HDHASH='+hdsha,'LOGHASH='+prefix[1],
              'LOGSIZE=150803','LAST=1865','HDMIPASS=1','BOOTRO=1','NDEFER=0','BOUND=ITMON@0','IERR=0','GUI=loaded:active:running'}<=set(status['details']),'live evidence')
    f,ctx=context();z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    root=private/'e850-tmu-cuE5LLae'
    if pair_install or current:
        need(checked(live/'after-boot1-env.bin',sha(env),131072)==env and
             promote.env_check(env,saved,new)==[(0,5),(65536,4)],'live saved slots')
    sums=checked(root/'SHA256SUMS','5c585d5ed6665fe94d8fdad7e299a818b2282f6186e2b120ba1f6c6f3311bef5',2048)
    mf=mf.copy()
    for h,n in (line.split() for line in sums.decode().splitlines()):
        if n.startswith('candidate/'):mf[Path(n).name]=f.ident(checked(root/n,h,32768))
    if settled:
        mf['startup.py']=f.ident(stable_startup((root/'candidate/startup.py').read_bytes()))
        need('START='+mf['startup.py'][1] in status['details'],'Settled startup changed')
    _,_,combined=csi_files(f,plan,manifest)
    combined['/usr/local/libexec/e850-wlan-boot.py']=f.ident(tmu_worker())
    # Check HDMI before reboot. Postboot observation also checks HDMI.
    if i2c or persist or itmon or wlan:
        combined['/opt/e850-hdmi-init/startup.py']=[26185,hdsha]
        combined['/etc/systemd/system/e850-hdmi-init.service']=[666,'eaab01c5b8ea0c333ad869847a2ab0cf6f1ba948d66de9da51bf2fb7f53f0760']
        combined[I2C_DTB]=ITMON_DTB if itmon or wlan else I2C_BASE
    if wlan:
        path='/usr/local/libexec/e850-wlan-boot.py'
        need(combined[path][1]==update['before'] and update['candidate']=='374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14','WLAN identity')
        combined[path+'.before-progress-f471352925d2']=combined[path]
        combined[path]=[14252,update['candidate']]
    if itmon or wlan:
        combined[I2C_DTB.replace('.dtb','.before-i2c.dtb')]=I2C_BASE
        combined['/usr/local/libexec/e850-debug-kinfo.py']=[5206,'7717b8a93a16684f2c37273c4ec662bca5a509f236cffe074bb55de6e00720d8']
        combined['/etc/systemd/system/e850-debug-kinfo.service']=[567,'5aaea26fc5233f80164c426f51ffcd7ec99cb677e4b53b2f275f4ad8656ecd61']
        need(checked(prev/('after-boot1-env.complete.bin' if pair_stage or pair_trial else 'after-boot1-env.bin'),sha(env),131072)==env,'recovery env')
        need(new['bootargs']==resume.ARGS and new['e850_fdt']==resume.FDT_ENV and 'zcheck' not in new,'profile')
    r.AUTH=CSI_DIR+'/authorized'
    if current or opp_install:
        active=Path(I2C_DTB).parent
        for folder,role in ((active,'candidate'),(Path(PAIR_DIR),'current')):
            local=Path('/tmp/e850-itmon-pair-7bnqyoow')/role
            for n,h in itmon_pair_files(local,role).items():combined[str(folder/n)]=[(local/n).stat().st_size,h]
        prof=installed_profile(prof,combined)
        if dm or ports_install:
            if dm=='ports' or ports_install:
                if ports_install:itmon_pair_files_for_install=itmon_pair_files(PORT_ROOT,'ports')
                for n,h in itmon_pair_files(DM_ROOT,'dm').items():
                    if not ports_install or h!=itmon_pair_files_for_install[n]:
                        combined[DM_DIR+'/'+n]=[(DM_ROOT/n).stat().st_size,h]
            init=str(active/'trial-initramfs.cpio.gz')
            for n,h in itmon_pair_files(OPP_ROOT,'opp').items():
                combined[OPP_DIR+'/'+n]=combined[str(active/n)]
                combined[str(active/n)]=[(OPP_ROOT/n).stat().st_size,h]
            row,=[r for r in prof['boot_files'] if r['target_path']==init]
            need(combined[OPP_DIR+'/trial-initramfs.cpio.gz']==[row['bytes'],row['sha256']],'prior ITMON')
            row['bytes'],row['sha256']=combined[init]
            need(all(combined.get(r['target_path'],[r['bytes'],r['sha256']])==[r['bytes'],r['sha256']]
                     for r in prof['boot_files']),'OPP boot profile')
        if ports_install:
            need(checked(live/'after-boot1-env.bin',sha(env),131072)==env,'ports return environment')
            port_items=itmon_pair_files(PORT_ROOT,'ports')
            for n,h in port_items.items():combined[PORT_DIR+'/'+n]=[(PORT_ROOT/n).stat().st_size,h]
        elif opp_install:
            opp_items=itmon_pair_files(OPP_ROOT,'opp')
            for n,h in opp_items.items():combined[OPP_DIR+'/'+n]=[(OPP_ROOT/n).stat().st_size,h]
    ctx=((t,r,cold,prep,integration,r15,prof,plan,combined,packet,k),promote,ins,x,mf,new,env)
    src=csi_guard(f,ctx,boot,combined,prefix=prefix,last=last)
    check=f"""need(ident('/opt/e850-hdmi-init/startup.py')[1]=='{hdsha}','HDMI startup changed')
need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','Storage errors')
need(subprocess.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running','system state')
"""
    # WLAN and pair paths use idle_for_reboot, including the bounded wait,
    # a fresh zero-jobs check and the original inhibitor check.
    if not wlan:
        check+="""
need(not subprocess.check_output(['systemctl','list-jobs','--no-legend','--no-pager'],timeout=6).strip(),'pending jobs')
need(not subprocess.check_output(['systemd-inhibit','--list','--no-legend','--no-pager'],timeout=6).strip(),'check inhibitors')
"""
    src=f.once(src,'state();mon=Monitor()\n',check+'state();mon=Monitor()\n')
    if hdmi:src=hdmi_recovery(f,private,src,combined,hdsha)
    if persist:src=platform_install(f,private,src,combined,env,new,boot)
    if wlan:
        src=f.once(src,'state();mon=Monitor()\n',ITMON_HEALTH+'state();mon=Monitor()\n')
        end="    state();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)"
        thermal="    pair_guard(mon)\n" if pair_stage or pair_trial else "    need(max(temps().values())<=44000,'WLAN boot temperature')\n"
        src=f.once(src,end,"    idle_for_reboot()\n"+thermal+end)
    if itmon:
        src,blob,tmp,trial=itmon_prepare(f,src,combined,env,Path('/tmp/e850-itmon-6QTi1MnY'))
        compile(ITMON_HEALTH+ITMON_POST,'itmon post','exec')
    if pair_stage or pair_trial:
        parts,camera,orig,dest=integration_files(f,plan,manifest)
        payload={**parts,**camera}
        need(f.ident(b''.join(payload.values()))==PAIR_BLOB,'peer identity')
        vals=dict(ACTIVE=str(Path(I2C_DTB).parent),PEER=PAIR_DIR,CAM=PAIR_CAM,ORIG=orig,DEST=dest,
                  CAMHASH={k:sha(v) for k,v in camera.items()},PARTS={k:f.ident(v) for k,v in payload.items()},
                  TMP='/dev/shm/e850-prepare-'+PAIR_BLOB[1][:20],BLOB_ID=PAIR_BLOB)
        body=PAIR_STAGE if pair_stage else PAIR_STAGE.split('def pair_write(mon):')[0]+PAIR_CHECK
        if pair_install:
            if ports_install:
                src=healthy_wlan_boot(f,src)
                vals.update(ORIG=itmon_pair_files(OPP_ROOT,'opp'),DEST=port_items,PEER=PORT_DIR)
            elif opp_install:
                vals.update(ORIG=dest,DEST=opp_items,PEER=OPP_DIR)
            body=PAIR_STAGE.split('def pair_write(mon):')[0]+'TRIAL=True\n'+ITMON_POST.removeprefix(THERMAL_WAIT)
            body+="need(opt and bound and lines==[1,1],'live ITMON binding')\n"+PAIR_ACTIVATE
        if current:
            vals.update(ORIG=itmon_pair_files(OPP_ROOT,'opp') if dm else dest,DEST=orig)
            body=PAIR_STAGE.split('def pair_write(mon):')[0]+'TRIAL=True\n'+ITMON_POST.removeprefix(THERMAL_WAIT)
            body+="need(opt and bound and lines==[1,1],'live ITMON binding')\n"+f.once(PAIR_CHECK,
                "need(not (P('/proc/device-tree/ITMON@0')/'samsung,exynos3830-static-itmon').exists(),'pair already selected')",
                "need(opt and bound and lines==[1,1],'current binding')")
        src=f.once(src,'state();mon=Monitor()\n',''.join(n+'='+repr(v)+'\n' for n,v in vals.items())+body+'state();mon=Monitor()\n')
    if pair_trial:
        operation='    pair_activate(mon)\n' if pair_install else '    pair_check(mon)\n'
        src=f.once(src,end,operation+end)
        need('pair_write' not in src and src.index('    backup()')<src.index(operation),'pair preboot order')
        need(new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+I2C_DTB+' && test "${filesize}" = 27684' and
             new['e850_initrd']=='ext4load mmc 0:18 8c300000 /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz && test "${filesize}" = 2a2f38','default profile changed')
        compile(ITMON_HEALTH+ITMON_POST,'ITMON observation','exec')
        if current:
            need(sha(boot.encode())==status['boot_sha256'] and checked(live/'after-boot1-env.bin',sha(env),131072)==env,'current checkpoint')
            if desktop=='panel':return current_job(review,f,ctx,private,boot,src,'panel',panel_service(),'start_panel')
            if desktop is True:return current_job(review,f,ctx,private,boot,src,'xfce',xfce_install(f),'install_xfce')
            if measure:return cpu_rail(review,f,ctx,private,boot,src)
            if recovery:
                src=recovery_preflight(f,src,boot)
                combined.update({PAIR_CAM+'/'+n:f.ident(b) for n,b in camera.items()})
            elif opp:
                if dm=='ports':src=healthy_wlan_boot(f,src)
                src,blob,tmp,items=opp_stage(f,src,vals['ORIG'],dm=dm)
                expected_blob='ca19ec2506b95002e086c332ba3dd36852b170236e2fb326253c87932896af3e' if dm else 'ae702b805f647c16b3340e85511662f00734af8d5afa9419e1bbb8a0ad904c9a'
                if dm=='ports':expected_blob='49a31891b26e5ce28db11a70b38eeb220927ab73dbfe1cbbbf94265b7f524e7a'
                need(sha(blob)==expected_blob,'OPP payload')
                for n,h in items.items():
                    combined[(PORT_DIR if dm=='ports' else DM_DIR if dm else OPP_DIR)+'/'+n]=[((PORT_ROOT if dm=='ports' else DM_ROOT if dm else OPP_ROOT)/n).stat().st_size,h]
                combined.update({PAIR_CAM+'/'+n:f.ident(b) for n,b in camera.items()})
                need('fdt apply' not in new['e850_fdt'] and promote.env_check(env,saved,new)==[(0,5),(65536,4)],'boot environment')
                if dm=='ports':
                    for n,h in itmon_pair_files(DM_ROOT,'dm').items():
                        if items[n]==h:del combined[DM_DIR+'/'+n]
                    need(sum(k.startswith(DM_DIR+'/') for k in combined)==6,'retired inventory')
                note('OPP_PRE_REVIEW '+sha(src.encode())+' '+str(len(src.encode()))+' '+sha(blob)+' '+str(len(blob)))
                if review:
                    previous=private/'e850-itmon-boot-1be8c2af6c'
                    collect_restored(f,ctx,previous,boot,review=True,cached_pair=True,opp=True)
            else:
                return pair_poweroff(review,f,ctx,private,boot,src)
        else:
            if not opp_install:combined.update({PAIR_DIR+'/'+n:f.ident(b) for n,b in parts.items()})
            combined.update({PAIR_CAM+'/'+n:f.ident(b) for n,b in camera.items()})
        if pair_install:
            # The preboot guard above still contains the original manifest.
            # Postboot readback must instead bind both exchanged directories.
            roles=('ports','opp') if ports_install else ('opp','candidate') if opp_install else ('candidate','current')
            for folder,role,items in ((vals['ACTIVE'],roles[0],vals['DEST']),(vals['PEER'],roles[1],vals['ORIG'])):
                root=PORT_ROOT if role=='ports' else OPP_ROOT if role=='opp' else Path('/tmp/e850-itmon-pair-7bnqyoow')/role
                for n,h in items.items():combined[folder+'/'+n]=[(root/n).stat().st_size,h]
            if ports_install:
                for folder,role,local in ((Path(I2C_DTB).parent,'ports',PORT_ROOT),(Path(PORT_DIR),'opp',OPP_ROOT),
                                          (Path(DM_DIR),'dm',DM_ROOT),(Path(OPP_DIR),'candidate',Path('/tmp/e850-itmon-pair-7bnqyoow/candidate')),
                                          (Path(PAIR_DIR),'current',Path('/tmp/e850-itmon-pair-7bnqyoow/current'))):
                    for n,h in itmon_pair_files(local,role).items():
                        if role=='dm' and h==port_items[n]:
                            need(str(folder/n) not in combined,'retired shared file')
                            continue
                        need(combined[str(folder/n)]==[(local/n).stat().st_size,h],'profile consistency: '+role)
            elif opp_install:
                need(combined[I2C_DTB][1]==opp_items['ov5647.dtb'] and
                     combined[OPP_DIR+'/ov5647.dtb'][1]==dest['ov5647.dtb'] and
                     combined[PAIR_DIR+'/ov5647.dtb'][1]==orig['ov5647.dtb'],'three profiles')
            need(src.count('exchange(fd,')==1 and 'pair_check(' not in src and
                 not any(x in src for x in ('saveenv','insmod ','systemctl reboot','poweroff')),'activation scope')
        if pair_resume:
            result=private/'e850-itmon-boot-1be8c2af6c'
            if review:return collect_restored(f,ctx,result,boot,cached_pair=True,review=True)
            e.CHUNK=4096
            checked(result/'handoff.log','32fffb4222c15081d3a273960997042a2b1bcd7ca6e531596f4acd909dcd22b4',28594)
            with (result/'handoff-shared.log').open('xb') as log,(result/'handoff-shared-progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
                a.LOG=log;a.host_guard()
                collect_restored(f,ctx,result,boot,cached_pair=True)
                need(f.native(m,a,d,expected,boot)==json.loads((result/'restored-boot.json').read_text())['boot'],'handoff boot changed')
            need((result/'itmon.txt').read_text().splitlines()==['ITMON_OBSERVED 1 1 1 1'],'pair binding')
            note('ITMON_PAIR_RUNNING_VOLATILE; saved profile unchanged')
            return
    if pair_stage:
        src=f.once(src,end,'    pair_write(mon)\n'+end)
        need(src.index('    backup()')<src.index('    pair_write(mon)') and
             not any(v in src for v in ('renameat2','systemctl reboot','insmod ','saveenv','poweroff')),'inactive only')
        compile(src,'integrated staging','exec')
        note('PAIR_PROGRAM '+sha(src.encode())+' '+str(len(src)))
        if review:return
        result=private/('e850-pair-stage-'+os.urandom(5).hex())
        result.mkdir(mode=0o700)
        note('PRIVATE '+result.name)
        with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
            a.LOG=log;a.host_guard()
            need(f.native(m,a,d,expected)==boot,'different boot')
            ctl.samples(m,a,d);ctl.faults(m,a,d)
            out=ins.run_code(e,lambda c,t=45:m.query(a,c,t),r15,'/run/'+result.name,src.encode(),timeout=240)
            ins.assert_rc(out,'OV_SAVED_PREBOOT_GUARD_PASS')
            for marker in ('INACTIVE_READBACK '+Path(PAIR_DIR).name+' 20','INACTIVE_READBACK '+Path(PAIR_CAM).name+' 6',
                           'PAIR_INACTIVE_VERIFIED','ENV_BACKUP 131072 '+sha(env)):
                need(out.splitlines().count(marker)==1,'stage result '+marker)
            need(f.native(m,a,d,expected)==boot,'stage boot changed')
        note('PAIR_INACTIVE_VERIFIED 20+6')
        return
    src=src.encode();compile(src,'saved preboot','exec')
    ps=f.reboot_code(ctl,m,a,default,saved,expected,boot)
    need(ps.count('systemctl reboot'+chr(96)+'r')==1 and len(base64.b64encode(ps.encode('utf-16-le')))<24000,'reboot request')
    if return_only:
        need(itmon,'return mode requires ITMON')
        return itmon_resume(review,f,ctx,private,boot)
    if review:
        need(not any(x in ps for x in ['saveenv','poweroff','--force']),'unsafe command')
        if i2c:
            i2c_review(resume)
            need(new['bootargs']==resume.ARGS and new['e850_fdt']==resume.FDT_ENV and 'zcheck' not in new,'profile')
            compile(I2C_POST,'I2C post','exec')
        need(promote.env_check(env,saved,new)==[(0,5),(65536,4)],'saved slots')
        note('TMU_BOOT_REVIEW_PASS '+sha(src)+' '+str(len(src)))
        if ports_install:
            # Reuse the validated post-exchange file inventory for RAM trials.
            after=ports_after_exchange(prof,combined)
            return f,((t,r,cold,prep,integration,r15,after,plan,combined,packet,k),promote,ins,x,mf,new,env),hdsha
        return
    result=private/(('e850-itmon-boot-' if itmon or pair_trial else 'e850-platform-boot-' if persist or wlan else 'e850-i2c-boot-' if i2c else 'e850-tmu-boot-')+os.urandom(5).hex());result.mkdir(mode=0o700)
    note('PRIVATE '+result.name)
    console=sys.stdout
    with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
        a.LOG=log;a.host_guard();ctl.uart_guard(a,as_root=True)
        need(f.native(m,a,d,expected)==boot,'boot changed')
        ctl.samples(m,a,d)
        if recovery:recovery_faults(ctl,m,a,d)
        else:ctl.faults(m,a,d)
        q=lambda c,t=45:m.query(a,c,t)
        if itmon or opp:csi_transfer(blob,tmp)
        stage='/run/'+result.name+'-preboot'
        out=ins.run_code(e,q,r15,stage,src,timeout=150)
        ins.assert_rc(out,'OV_SAVED_PREBOOT_GUARD_PASS')
        if itmon:need(out.splitlines().count('ITMON_STAGE_READBACK_PASS')==1,'ITMON readback')
        if opp:
            need(all(out.splitlines().count(v)==1 for v in ('ITMON_OBSERVED 1 1 1 1','INACTIVE_READBACK e850-ports-test 20' if dm=='ports' else 'INACTIVE_READBACK e850-dm-test 20' if dm else 'INACTIVE_READBACK e850-opp-test 20',
                 'PAIR_INACTIVE_VERIFIED')) and f.native(m,a,d,expected)==boot,'OPP preboot readback')
        if recovery:
            need(re.findall(r'(?m)^WLAN_HISTORICAL_FAULT (\d+) ([a-f0-9]{64})\s*$',out)==
                 [(str(n),h) for n,h in WLAN_RECOVERY_EVENTS.items()],'recovery fault inventory')
        if pair_install:
            need(all(out.splitlines().count(v)==1 for v in ('ITMON_OBSERVED 1 1 1 1','ITMON_EXCHANGED','ITMON_DIRECTORIES_VERIFIED')),'activation readback')
        elif pair_trial:need(out.splitlines().count('PAIR_TRIAL_INPUTS_VERIFIED')==1,'pair preboot')
        if hdmi:need(out.splitlines().count('HDMI_FILES_UPDATED')==1,'HDMI update readback')
        if persist:need(out.splitlines().count('PLATFORM_FILES_UPDATED')==1,'platform readback')
        need(out.splitlines().count('OV_SAVED_PREBOOT_GUARD_PASS')==1 and
             re.findall(r'(?m)^ENV_BACKUP (\d+) ([0-9a-f]{64})\s*$',out)==[('131072',sha(env))],'backup')
        # Read-back identity is bound to the existing private 128 KiB recovery
        # copy. No change to either slot and no upload to the public folder.
        need(checked(prev/('after-boot1-env.complete.bin' if pair_trial else 'after-boot1-env.bin' if itmon or wlan else 'before-boot1-env.bin'),sha(env),131072)==env and
             promote.env_check(env,saved,new)==[(0,5),(65536,4)],'saved slots')
        ctl.uart_guard(a,as_root=True)
        print('SAVED_PROFILE_VERIFIED',file=console,flush=True)
        with f.serial(a) as fd:
            if pair_install or recovery:
                passive_restore(a,ps,cold,expected,fd)
            elif pair_trial:
                adapter=types.SimpleNamespace(configure_loaded=lambda *args:i2c_loaded(*args,pair='ports' if dm=='ports' else 'dm' if dm else 'opp' if opp else 'candidate'))
                f.trial_boot(m,a,b,ctl,d,default,saved,new,resume,adapter,integration,plan,expected,boot,fd)
            elif itmon:
                adapter=types.SimpleNamespace(configure_loaded=lambda *args:i2c_loaded(*args,itmon=True))
                trial(m,a,b,ctl,d,default,saved,new,resume,adapter,integration,plan,expected,boot,fd)
            elif i2c:
                adapter=types.SimpleNamespace(configure_loaded=i2c_loaded)
                f.trial_boot(m,a,b,ctl,d,default,saved,new,resume,adapter,integration,plan,expected,boot,fd)
            else:passive_restore(a,ps,cold,expected,fd)
        fresh=f.native(m,a,d,expected,boot)
        f.jwrite(result/'restored-boot.json',{'boot':fresh,'args':expected})
        print('SAVED_BOOT_NEW_KERNEL',file=console,flush=True)
        e.CHUNK=4096
        collect_restored(f,ctx,result,boot,opp=opp)
        if ports_install:
            verify_port_startup(result,sha((result/'restored-service.zip').read_bytes()))
        if opp:
            need((result/'itmon.txt').read_text().splitlines()==['ITMON_OBSERVED 1 1 1 1'],'trial ITMON')
            cpu=json.loads((result/'cpu.json').read_bytes())
            need(set(cpu['stats'])=={'cpu0','cpu4'} and len(cpu['rows'])>=40,'trial measurement incomplete')
            itmon_restore(f,ctx,result,boot,fresh,opp=True,dm=dm)
            print('PORTS_MEASURED_DEFAULT_RESTORED' if dm=='ports' else 'DM_MEASURED_DEFAULT_RESTORED' if dm else 'OPP_MEASURED_DEFAULT_RESTORED',file=console,flush=True)
            return
        if itmon:itmon_restore(f,ctx,result,boot,fresh)
    if pair_trial:
        need((result/'itmon.txt').read_text().splitlines()==['ITMON_OBSERVED 1 1 1 1'],'ITMON test: check binding and IRQ')
        note('PORTS_DEFAULT_BOOT_AND_ENV_PASS' if ports_install else 'WLAN_DEFAULT_RECOVERY_PASS' if recovery else 'OPP_DEFAULT_BOOT_AND_ENV_PASS' if opp_install else 'ITMON_DEFAULT_BOOT_AND_ENV_PASS' if pair_install else 'ITMON_PAIR_RUNNING_VOLATILE; saved profile unchanged')
        return
    if itmon:
        note((result/'itmon.txt').read_text().strip()+' SAVED_BOOT_RESTORED')
        return
    note('PLATFORM_BOOT_AND_ENV_PASS' if persist or wlan else 'I2C_RAM_BOOT_AND_ENV_PASS' if i2c else 'TMU_BOOT_AND_ENV_PASS')


CPU_RAIL=r"""
def observe_cpu(mon):
    import json,time
    paths=[p for p in P('/sys/class/regulator').glob('regulator.*') if read(p/'name')=='vdd_cpu']
    need(len(paths)==1,'CPU rail identity')
    uv=paths[0]/'microvolts'
    policies=[P('/sys/devices/system/cpu/cpufreq')/('policy'+str(cpu)) for cpu in (0,4)]
    cooling={read(p/'type'):p for p in P('/sys/class/thermal').glob('cooling_device*')}
    names=['thermal-cpufreq-0','thermal-cpufreq-1','thermal-gpufreq-0']
    need(set(names)<=set(cooling),'cooling devices missing')
    def snapshot():
        return [dict(total=int(read(p/'stats/total_trans')),ticks=read(p/'stats/time_in_state')) for p in policies]
    def sample(phase):
        mon.drain()
        t=temps()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')
        v=freq()
        hz=[int(read(p/'cpuinfo_cur_freq')) for p in policies]
        need(all(0<x<=2002000 for x in hz),'cpuinfo bounds')
        u=int(read(uv))
        need(500000<=u<=1200000,'CPU selector out of bounds')
        c=[int(read(cooling[n]/'cur_state')) for n in names]
        need(all(0<=x<=hi for x,hi in zip(c,(11,11,5))),'cooling state')
        mon.drain()
        return [phase,round(time.monotonic()-start,4),v['policy0'][2],v['policy4'][2],*hz,u,t['LITTLE0'],t['LITTLE1'],t['G3D'],*c]
    start=time.monotonic()
    rows=[]
    stats={}
    for cpu in (4,0):
        pair_guard(mon)
        for i in range(8):rows.append(sample('idle'));time.sleep(.15)
        initial=snapshot()
        phase='cpu'+str(cpu)
        child=subprocess.Popen(['/usr/bin/python3','-I','-c',WORKER,str(cpu)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        try:
            limit=time.monotonic()+12
            while child.poll() is None:
                need(time.monotonic()<limit,'workload timeout')
                rows.append(sample(phase))
                time.sleep(.13)
            out=child.communicate(timeout=2)[0].strip()
            need(child.returncode==0 and re.fullmatch(str(cpu)+r' [1-9]\d*',out),'workload exit')
        finally:
            if child.poll() is None:child.kill();child.wait(timeout=2)
        stats[phase]=[initial,snapshot(),int(out.split()[1])]
        for i in range(12):rows.append(sample('rest'));time.sleep(.15)
    pair_guard(mon)
    data=json.dumps(dict(rows=rows,stats=stats,last=mon.last),separators=(',',':')).encode()
    with (STAGE/'cpu.json').open('xb') as stream:stream.write(data)
    print('CPU_REPORT',len(data),hashlib.sha256(data).hexdigest(),flush=True)
"""

XFCE_SERVICE=r"""
def start_panel(mon):
    import pwd
    def check(*args):
        return subprocess.check_output(['systemctl',*args],text=True,timeout=15).strip()
    def inspect_uid(name):
        need(check('is-active',name)=='active','desktop inactive')
        pid=int(check('show','--value','-p','MainPID',name))
        need(pid>1 and P('/proc',str(pid)).stat().st_uid==user.pw_uid,'nonroot session')
        return pid
    user,=[u for u in pwd.getpwall() if 1000<=u.pw_uid<60000]
    need(user.pw_gid>0 and re.fullmatch('[a-z_][a-z0-9_-]{0,31}',user.pw_name),'user')
    old='e850-desktop@'+user.pw_name+'.service'
    name='e850-xfce@'+user.pw_name+'.service'
    script=P('/usr/local/bin/e850-xfce.py')
    unit=P('/etc/systemd/system/e850-xfce@.service')
    link=unit.parent/'multi-user.target.wants'/name
    original=inspect_uid(old)
    need(check('is-enabled',old)=='enabled' and ident(script.with_name('e850-desktop.py'))[1]==OLD_APP and
         ident(unit.with_name('e850-desktop@.service'))[1]==OLD_UNIT,'base identity')
    for path in (script,unit,link):
        s=path.parent.stat()
        need(path.parent.resolve(strict=True)==path.parent and s.st_uid==0 and not s.st_mode&0o022 and not os.path.lexists(path),'existing or unsafe destination')
    need(not subprocess.check_output(['dpkg','--audit'],stderr=subprocess.STDOUT,timeout=15).strip(),'dpkg audit')
    def components():
        procs=subprocess.check_output(['ps','-u',user.pw_name,'-o','comm='],text=True,timeout=4).split()
        return [procs.count(exe) for exe in ('xfdesktop','xfce4-panel')]
    need(components()==[0,0] and check('show','--value','-p','LoadState',name)=='not-found','existing panel')
    pair_guard(mon)
    for p,b in ((script,APP),(unit,UNIT)):
        with p.open('xb') as f:
            f.write(b);os.fchmod(f.fileno(),0o644);f.flush();os.fsync(f.fileno())
        need(p.read_bytes()==b,'readback')
    check('daemon-reload')
    need(check('show','--value','-p','FragmentPath',name)==str(unit) and not check('show','--value','-p','DropInPaths',name),'unit source')
    pair_guard(mon)
    check('start',name)
    for i in range(10):
        time.sleep(1);state();mon.drain()
        need(inspect_uid(old)==original and inspect_uid(name)>1,'session changed')
    need(components()==[1,1],'panel components')
    pair_guard(mon)
    check('enable',name)
    need(link.is_symlink() and link.resolve(strict=True)==unit and check('is-enabled',name)=='enabled' and
         inspect_uid(old)==original and inspect_uid(name)>1 and components()==[1,1],'enable readback')
    for d in (unit.parent,script.parent,link.parent):
        fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    pair_guard(mon)
    print('PANEL_ACTIVE_ENABLED',flush=True)
"""

def panel_service():
    d=Path(__file__).resolve().parents[1]/'desktop'
    spec=dict(APP=checked(d/'e850-xfce.py','3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9',3610),
              UNIT=checked(d/'e850-xfce@.service','19569ed34e59f06da47e605c792ad43da649a0d595e3978c4eef4ab3bdfe854c',602),
              OLD_APP='c778eb336053ccc6dad3c9cbc1b7dde790b75da3921f45565ab6202736d6a50f',
              OLD_UNIT='05ba6fbc3001b19f72b26643d8b79e47e05d167c9f01a0a117cd7a5bc5ab7509')
    compile(spec['APP'],'xfce','exec')
    return ''.join(k+'='+repr(v)+'\n' for k,v in spec.items())+XFCE_SERVICE

XFCE_INPUT=r"""
def guard(mon):
    state();mon.drain()
    need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')
    need(max(temps().values())<55000,'thermal')
    need(shutil.disk_usage('/').free>256*1024*1024,'reserve')
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1','boot1 protection')

def install_xfce(mon):
    import stat
    from urllib.parse import unquote
    guard(mon);no_package_tasks(mon)
    STATUS=ident('/var/lib/dpkg/status')[1]
    need(not subprocess.check_output(['dpkg','--audit'],stderr=subprocess.STDOUT,timeout=20).strip(),'dpkg audit')
    need(shutil.disk_usage('/').free>(256+110)*1024*1024 and shutil.disk_usage('/run').free>96*1024*1024,'space')
    path=P('/dev/shm/e850-desktop-'+BUNDLE[1][:20])
    need(path.resolve(strict=True)==path and subprocess.check_output(['findmnt','-no','FSTYPE','/dev/shm'],text=True,timeout=5).strip()=='tmpfs','incoming mount')
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 1000<=s.st_uid<60000 and not s.st_mode&0o077 and s.st_size==BUNDLE[0],'incoming metadata')
        raw=f.read(BUNDLE[0]+1)
    need([len(raw),hashlib.sha256(raw).hexdigest()]==BUNDLE,'incoming bytes')
    offset=10808
    need(hashlib.sha256(raw[:offset]).hexdigest()==INDEX,'package index')
    folder=STAGE/'debs';folder.mkdir(mode=0o700)
    ADD={};NAMES={};paths=[]
    for n,v,a,src,h,size,k in json.loads(raw[:offset]):
        need(a in ('arm64','all') and re.fullmatch('[a-z0-9+.-]+',n) and n not in NAMES,'package')
        name=n+'.deb';NAMES[n]=v;ADD[name]=[int(size),h]
        data=raw[offset:offset+int(size)];offset+=int(size)
        p=folder/name
        with p.open('xb') as f:f.write(data)
        need(ident(p)==ADD[name],'package content')
        paths.append(str(p))
    need(offset==len(raw) and len(NAMES)==49 and not {'libpam-systemd','dbus-user-session'}&set(NAMES),'package selection')
    del raw,data
"""

def xfce_install(f):
    import ast
    def fragment(script,h,name):
        path=Path(__file__).resolve().parents[1]/'functional-acceptance'/('e850-gui-'+script+'.py')
        tree=ast.parse(checked(path,h,250000))
        node,=[n for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')==name]
        return ast.literal_eval(node.value)
    idle=fragment('idle-resume','6b21da29fced1672c9c293a08890ba2ee56653e2ca2b53310fc4118100291523','IDLE')
    old=fragment('dependency-fix','46e58c601b6ead20a07dc289547d4bf14689f9ccabaca379e47e74da13c96bb6','INSTALL')
    apt=old[old.index("    for n in ('sources.d'"):old.index('    tools={')]
    apt=f.once(apt,'len(got)==2','len(got)==len(NAMES)==49')
    apt=f.once(apt,'exact two','exact 49')
    apt=f.once(apt,'wait_arm(mon)','pair_guard(mon)')
    apt=f.once(apt,'no_package_tasks()','no_package_tasks(mon)')
    index='b72e46559f6baebc7518b9c38db50a8e2ca75321e490a3c8d8816faf1c5a24d1'
    checked(Path(__file__).resolve().parents[1]/'desktop/xfce-packages.json',index,10808)
    bundle=[18166156,'3fc06cf5ebe403d26a1c730091d6c766408d3c1e996ddd07663bf8d78c864f98']
    return ('INDEX='+repr(index)+'\nBUNDLE='+repr(bundle)+'\n'+idle+XFCE_INPUT+apt+
            "    pair_guard(mon);print('XFCE_PACKAGES_VERIFIED',shutil.disk_usage('/').free,flush=True)\n")

def cpu_rail(review,f,ctx,private,boot,src):
    z,promote,ins,x,mf,new,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    worker=base.TARGET.split('WORKER="""')[1].split('"""')[0]
    need('sched_setaffinity' in worker and 'monotonic()+8' in worker and 'time.sleep(.065)' in worker,'verified duty cycle')
    compile(worker,'bounded load','exec')
    return current_job(review,f,ctx,private,boot,src,'cpu-rail','WORKER='+repr(worker)+'\n'+CPU_RAIL,'observe_cpu')

def current_job(review,f,ctx,private,boot,src,job,body,entry):
    z,promote,ins,x,mf,new,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    src=f.once(src,'state();mon=Monitor()\n',body+'state();mon=Monitor()\n')
    src=f.once(src,'    pair_check(mon)\n','    pair_check(mon)\n    '+entry+'(mon)\n')
    need(not any(k in src for k in ('poweroff','reboot`r','saveenv','renameat2','insmod ','pair_write')),'observation only')
    compile(src,job,'exec')
    note(job+' PROGRAM '+sha(src.encode())+' '+str(len(src.encode())))
    if review:return
    result=private/('e850-'+job+'-'+os.urandom(5).hex());result.mkdir(mode=0o700)
    note('PRIVATE '+result.name)
    with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
        a.LOG=log;a.host_guard();ctl.uart_guard(a,as_root=True)
        need(f.native(m,a,d,expected)==boot,'boot changed')
        ctl.samples(m,a,d);ctl.faults(m,a,d)
        stage='/run/'+result.name
        q=lambda c,t=45:m.query(a,c,t)
        out=ins.run_code(e,q,z[5],stage,src.encode(),timeout=480 if job=='xfce' else 180)
        ins.assert_rc(out,'OV_SAVED_PREBOOT_GUARD_PASS')
        need(all(out.splitlines().count(v)==1 for v in ('ITMON_OBSERVED 1 1 1 1','PAIR_TRIAL_INPUTS_VERIFIED','ENV_BACKUP 131072 '+sha(env))),'identity evidence')
        if job=='panel':
            need(out.splitlines().count('PANEL_ACTIVE_ENABLED')==1 and f.native(m,a,d,expected)==boot,'panel state')
            print('PANEL_ACTIVE_ENABLED',file=sys.__stdout__,flush=True)
            return
        if job=='xfce':
            free,=re.findall(r'(?m)^XFCE_PACKAGES_VERIFIED (\d+)\s*$',out)
            need(out.splitlines().count('SUPPLEMENT_APT_RC=0')==1 and f.native(m,a,d,expected)==boot,'installation state')
            print('XFCE_PACKAGES_VERIFIED '+free,file=sys.__stdout__,flush=True)
            return
        (size,h),=re.findall(r'(?m)^CPU_REPORT (\d+) ([a-f0-9]{64})\s*$',out)
        e.CHUNK=4096
        raw=promote.read_file(e,q,stage+'/cpu.json',result/'cpu.json',int(size),h)
        need(f.native(m,a,d,expected)==boot,'boot changed after measurement')
    note('CPU_MEASURED '+sha(raw)+' '+str(len(json.loads(raw)['rows'])))

def pair_poweroff(review,f,ctx,private,boot,src):
    z,promote,ins,x,mf,new,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    cold=z[2]
    compile(src,'current guarded poweroff','exec')
    need(not any(k in src for k in ('renameat2','pair_write','saveenv','poweroff','systemctl reboot','insmod ')),'preflight only')
    ps=f.reboot_code(ctl,m,a,default,saved,expected,boot)
    ps=f.once(ps,'sync && systemctl reboot`r','sync && systemctl poweroff`r')
    ps=f.once(ps,'ORDERLY_REBOOT_REQUEST_SENT','ORDERLY_POWEROFF_REQUEST_SENT')
    need(ps.count('systemctl poweroff`r')==1 and 'systemctl reboot' not in ps and
         len(base64.b64encode(ps.encode('utf-16-le')))<24000,'poweroff transport')
    if review:
        note('POWEROFF_REVIEW '+sha(src.encode())+' '+str(len(src.encode())))
        return
    result=private/('e850-default-poweroff-'+os.urandom(5).hex());result.mkdir(mode=0o700)
    note('PRIVATE '+result.name)
    with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
        a.LOG=log;a.host_guard();ctl.uart_guard(a,as_root=True)
        need(f.native(m,a,d,expected)==boot,'boot changed')
        ctl.samples(m,a,d);ctl.faults(m,a,d)
        out=ins.run_code(e,lambda c,t=45:m.query(a,c,t),z[5],'/run/'+result.name,src.encode(),timeout=180)
        ins.assert_rc(out,'OV_SAVED_PREBOOT_GUARD_PASS')
        need(all(out.splitlines().count(v)==1 for v in ('ITMON_OBSERVED 1 1 1 1','PAIR_TRIAL_INPUTS_VERIFIED',
             'OV_SAVED_PREBOOT_GUARD_PASS','ENV_BACKUP 131072 '+sha(env))),'poweroff readiness')
        ctl.uart_guard(a,as_root=True)
        with f.serial(a) as fd:passive_restore(a,ps,cold,expected,fd,shutdown=True)
    note('ORDERLY_POWEROFF_OBSERVED')

def itmon_result(trial,restored):
    # Evaluate the feature after the guarded return, so missing IRQs cannot
    # strand a healthy board on the temporary profile.
    need(restored.splitlines()==['ITMON_OBSERVED 0 0 0 0'],'ITMON saved profile mismatch')
    need(trial.splitlines()==['ITMON_OBSERVED 1 1 1 1'],'saved profile restored but ITMON trial binding or IRQ count failed')


def itmon_restore(f,ctx,result,boot,fresh,*,opp=False,dm=False):
    z,promote,ins,x,mf,new,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    restored=result/(('e850-itmon-boot-' if opp else 'e850-itmon-return-')+os.urandom(5).hex())
    restored.mkdir(mode=0o700)
    ctl.uart_guard(a,as_root=True)
    need(f.native(m,a,d,expected)==fresh,'trial identity')
    with f.serial(a) as fd:
        passive_restore(a,f.reboot_code(ctl,m,a,default,saved,expected,fresh),z[2],expected,fd)
    current=f.native(m,a,d,expected,fresh)
    need(current!=boot,'old boot identity')
    f.jwrite(restored/'restored-boot.json',{'boot':current,'args':expected})
    collect_restored(f,ctx,restored,fresh)
    if opp:
        need((restored/'itmon.txt').read_text().splitlines()==['ITMON_OBSERVED 1 1 1 1'],'default ITMON')
        q=lambda c,t=45:m.query(a,c,t)
        if dm:
            out=q('test -d /proc/device-tree/exynos_is@14440000/is_dvfs/table0 && echo RETURN_TABLE_PRESENT')
            need(out.splitlines().count('RETURN_TABLE_PRESENT')==1,'return tree')
        else:
            out=q('test ! -e /proc/device-tree/exynos_is@14440000/is_dvfs && echo DEFAULT_TABLE_ABSENT')
            need(out.splitlines().count('DEFAULT_TABLE_ABSENT')==1,'default tree')
    else:
        itmon_result((result/'itmon.txt').read_text(),(restored/'itmon.txt').read_text())
    note('ITMON_BINDING_AND_IRQ_REGISTRATION_PASS')

def itmon_resume(review,f,ctx,private,boot):
    z,promote,ins,x,mf,new,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    result=private/'e850-itmon-boot-26b625d472'
    raw=checked(result/'session.log','ac69f646847a424914c99af006d9b72b96c1a90a49d30e2105f0e2a51a63ed63',97216)
    need(raw.count(b'ORDERLY_REBOOT_REQUEST_SENT')==raw.count(b'ITMON_RAM_CRC_AND_FDT_PASS')==1,'trial count')
    row=raw.decode(errors='replace').splitlines()[-1]
    need(row.endswith('[el1_serror') and not m.kernel_end(row,'boot') and not m.kernel_end(row+']\n','boot'),'DPM split regression')
    for fault in ('Kernel panic','SError','BUG: unable to handle','Internal error: Oops'):
        need(m.kernel_end('[    2.200000] '+fault+'\n'+row,'boot'),'UART fault detection '+fault)
    status=json.loads(checked(private/'e850-tmu-status-faa7d752f97d.json','285f6c58976e261d88f1ef562a3f19b28c4d3469926e600bfb6fc5c7e8ae40ef',16384))
    need({'TRIAL=yes','ITDRV=exynos-itmon','PROBE=1','IRQ=DATA:0','IRQ=PERI:0','EXT4=0','LIVE=77:77'}<=set(status['details']),'trial evidence')
    need(not any(result.glob('e850-itmon-return-*')) and not (result/'restored-boot.json').exists(),'return already begun')
    compile(itmon_health(f,True)+ITMON_POST+ITMON_DISK,'return checks','exec')
    need(promote.env_check(env,saved,new)==[(0,5),(65536,4)],'saved env')
    if review:
        note('ITMON_RETURN_REVIEW_OK')
        return
    with (result/'resume.log').open('xb') as log,(result/'resume-progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
        a.LOG=log;a.host_guard();ctl.uart_guard(a,as_root=True)
        fresh=f.native(m,a,d,expected,boot)
        need(sha(fresh.encode())==status['boot_sha256'],'trial boot changed')
        f.jwrite(result/'restored-boot.json',{'boot':fresh,'args':expected})
        e.CHUNK=4096
        collect_restored(f,ctx,result,boot,itmon_return=True)
        itmon_restore(f,ctx,result,boot,fresh)
    note('ITMON_TRIAL_COLLECTED_SAVED_BOOT_RESTORED')

def stable_startup(source):
    """Wait for the initial measurement window without accepting any failed read."""
    need(sha(source)=='0ee926d12bea97f9be0a2c21870468bced1e305d3ecfb0e1ad60de947e108bd2','startup input')
    s=source.decode()
    old="activate=sys.argv[1:]==['--activate'];state(activate)"
    need(s.count(old)==1 and s.count("'Temperature STOP '+n)")==1,'thermal anchors')
    s=s.replace("'Temperature STOP '+n)","'Temperature STOP '+n+' mC='+str(t))")
    s=s.replace(old,"""activate=sys.argv[1:]==['--activate']
    if activate:
        # No driver is started during the settling period. The kernel thermal
        # controller remains active. Never retry a failed or out-of-range read.
        time.sleep(max(0.0,22.0-time.monotonic()))
        for i in range(3):
            state(True)
            print('E850_THERMAL_READY_SAMPLE',i,round(time.monotonic(),3),temps(),flush=True)
            if i<2:time.sleep(0.3)
    else:
        state(False)""")
    compile(s,'thermal startup','exec')
    return s.encode()

def tmu_settle(review):
    os.umask(0o077)
    private=Path.home()/'.local/share/e850-evidence'
    fail=private/'e850-tmu-boot-e8a176aad6'
    raw=checked(fail/'restored-service.zip','53cd39966a5f87bdab6e18423ad2f1fddae229f29c7f0676b7ef6b179ce2cc9a',442)
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        report=json.loads(zf.read('result.json'))
        need(zf.testzip() is None and report['rc']==1 and report['service']['ActiveState']=='failed' and
             zf.read('e850-platform-startup.log')==b'STOP: Temperature STOP LITTLE1\n','initial failure')
    boot=sha(report['boot'].encode())
    for n,h in [('6b20c2e8036d','de219bc51e9dd8e65abb778422f61df192b7ce17e2f920d41d24fea776118269'),
                ('615a8d135b11','3ba1a42907faf66def32aedda7dc03b3e43cbf2c604e217c2c8adab099bf5e9c')]:
        obs=json.loads(checked(private/('e850-tmu-readiness-'+n+'.json'),h,8192))
        need(obs['boot_sha256']==boot and obs['status']=='COLLECTED','observation')
    f,ctx=context();z,promote,ins,x,mf,_,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    root=private/'e850-tmu-cuE5LLae'
    sums=checked(root/'SHA256SUMS','5c585d5ed6665fe94d8fdad7e299a818b2282f6186e2b120ba1f6c6f3311bef5',2048)
    old=mf.copy()
    for h,n in (line.split() for line in sums.decode().splitlines()):
        if n.startswith('candidate/'):old[Path(n).name]=f.ident(checked(root/n,h,32768))
    startup=stable_startup((root/'candidate/startup.py').read_bytes())
    new={**old,'startup.py':f.ident(startup)}
    params=dict(boot=boot,old=old,new=new,order=[required[-1],*required[:-1]],envsha=sha(env),startup=startup)
    s=TMU_TARGET
    s=f.once(s,"raw.startswith(previous) and not health","not health")
    s=f.once(s,"raw.index(event)],previous","raw.index(event)],raw")
    s=f.once(s,"verify(wl,'454de00a5ec426ca2b1627f97cc5293ca016df8df95ad0cf53f1f9f5bbbc47eb')",
             "worker=verify(wl,'"+sha(tmu_worker())+"')")
    s=f.once(s,'31cbf7d2259c7705d228da36f6bdeba26b163ab49175419b2c99c0b361d90862',
             '7e00d152f12a8b8a882f1666ad12f1a73fc5121889d3801d55889e81d7297104')
    i=s.index('    logs={');j=s.index('    for n,h in logs.items():verify',i)
    s=s[:i]+"""    logs={'e850-platform-startup.log':'067922498e6de477e9d8ba989476feba2f11578012a4344b529ccec9d465b75c',
          'e850-hdmi-init.log':'4576ead6568d16b255ad4e0d0d04818d01a4e9da8b45a7bdef30c3fbea7c4b6f'}
    need(not os.path.lexists('/run/e850-platform-startup.kmsg'),'unexpected prior kmsg')
"""+s[j:]
    i=s.index('    backup.mkdir(');j=s.index("    print('TMU_FILES_PASS",i)
    s=s[:i]+"""    backup.mkdir(mode=0o700)
    put(backup/'startup.py',startup);put(backup/'hdmi.py',hdbytes)
    for n,h in logs.items():put(backup/n,verify(P('/run')/n,h))
    os.sync()
    preflight(runpy.run_path(str(root/'startup.py')))
    for a,b in [(hd,backup/'hdmi.py'),(root/'startup.py',backup/'startup.py')]:
        if exchange(-100,os.fsencode(a),-100,os.fsencode(b),2):raise OSError(ctypes.get_errno(),'exchange '+a.name)
    os.sync();check(root,new);verify(hd,digest(hdbytes))
    verify(backup/'startup.py',old['startup.py'][1])
    verify(backup/'hdmi.py','7e00d152f12a8b8a882f1666ad12f1a73fc5121889d3801d55889e81d7297104')
"""+s[j:]
    s=f.once(s,"need(P('/run/e850-platform-startup.kmsg').read_bytes().startswith(previous),'lost history')",
             "need(s.count('E850_THERMAL_READY_SAMPLE')==3 and P('/run/e850-platform-startup.kmsg').stat().st_size>0,'missing evidence')")
    src=(''.join(k+'='+repr(v)+'\n' for k,v in params.items())+s).encode()
    compile(src,'settle','exec')
    if review:
        need(s.count('ctl(\'start\',')==1 and 'verify(wl,' in s and 'put(backup/\'wifi.py\'' not in s,'service scope')
        note('SETTLE_REVIEW_PASS '+sha(src)+' '+str(new['startup.py']))
        return
    need(os.geteuid()==0,'WSL FTDI access')
    result=private/('e850-tmu-restore-'+os.urandom(5).hex());result.mkdir(mode=0o700)
    note('PRIVATE '+result.name)
    with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
        a.LOG=log;a.host_guard();ctl.uart_guard(a,as_root=True)
        need(sha(f.native(m,a,d,expected).encode())==boot,'boot changed')
        ctl.samples(m,a,d);ctl.faults(m,a,d)
        q=lambda c,t=45:m.query(a,c,t)
        out=ins.run_code(e,q,z[5],'/run/'+result.name,src,timeout=180)
        ins.assert_rc(out,'TMU_DEPENDENTS_REQUESTED')
    note('THERMAL_READY_PLATFORM_PASS; dependent services requested')


KINFO_TRIAL=r"""
def kinfo_binding(module,drivers,deferred):
    return (module=='Live' and drivers==['debug-snapshot-debug-kinfo','debug-kinfo']
            and 'debug-kinfo' not in deferred)

def kinfo_once(mon):
    name='debug_snapshot_debug_kinfo'
    nodes=('dss-debug-kinfo','debug-kinfo')
    dt=P('/proc/device-tree')
    area,=(dt/'reserved-memory').glob('debug_kinfo_reserved@*')
    ph=area.joinpath('phandle').read_bytes()
    need(ph==bytes.fromhex('00000026') and (area/'reg').read_bytes()==bytes.fromhex('00000000fcfff00000001000')
         and (area/'no-map').read_bytes()==b'' and os.sysconf('SC_PAGE_SIZE')==4096,'reservation')
    need(len(re.findall(r'(?mi)^\s*fcfff000-fcffffff : reserved\s*$',read('/proc/iomem')))==1,'iomem reservation')
    devices=P('/sys/bus/platform/devices')
    for n,c in zip(nodes,(b'samsung,debug-snapshot-debug-kinfo',b'google,debug-kinfo')):
        need((dt/n/'memory-region').read_bytes()==ph and (dt/n/'compatible').read_bytes()==c+b'\0','DT consumer')
        dev=devices/n
        need((dev/'of_node').resolve(strict=True)==(dt/n).resolve(strict=True)
             and not os.path.lexists(dev/'driver'),'device changed')
    def modules():
        return {v[0]:v[4] for v in map(str.split,read('/proc/modules').splitlines())}
    def deferred():
        return [l.split()[0] for l in read('/sys/kernel/debug/devices_deferred').splitlines() if l.strip()]
    def health():
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and
             read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
        need(subprocess.check_output(['systemctl','is-system-running'],timeout=6,text=True).strip()=='running','service state')
    path=P(subprocess.check_output(['modinfo','-n',name],timeout=5,text=True).strip())
    expected=P('/lib/modules')/REL/'kernel/drivers/soc/samsung/debug/debug-snapshot-debug-kinfo.ko'
    need(path.resolve(strict=True)==expected.resolve(strict=True) and ident(path)==KINFO_ID
         and path.stat().st_uid==0 and not path.stat().st_mode&0o022,'unexpected provider')
    need(read('/proc/sys/kernel/modules_disabled')=='0' and not (P('/sys/module')/name).exists(),'module state')
    before=modules()
    need(len(before)==76 and set(before.values())=={'Live'} and name not in before and deferred()==['debug-kinfo'],'baseline')
    need(int(re.search(r'(?m)^MemAvailable:\s+(\d+) kB$',read('/proc/meminfo'))[1])>65536,'low free memory')
    health();state();mon.drain()
    print('KINFO_BEFORE',len(before),mon.last,temps(),flush=True)
    need(ident(path)==KINFO_ID,'provider changed')
    P('/run/e850-kinfo-attempted').mkdir(mode=0o700)
    print('KINFO_REQUEST_ONCE',flush=True)
    result=subprocess.run(['insmod',str(path)],timeout=10)
    print('KINFO_LOAD_RC',result.returncode,flush=True)
    mon.drain();temps()
    need(result.returncode==0,'load failed; do not repeat')
    end=time.monotonic()+8
    while True:
        mon.drain();temps()
        after=modules()
        drivers=[(devices/n/'driver').resolve(strict=True).name if (devices/n/'driver').is_symlink() else '-' for n in nodes]
        waiting=deferred()
        if kinfo_binding(after.get(name),drivers,waiting) or time.monotonic()>=end:break
        time.sleep(.25)
    print('KINFO_AFTER',len(after),drivers,waiting,mon.last,temps(),flush=True)
    need(after==dict(before,**{name:'Live'}) and kinfo_binding(after.get(name),drivers,waiting)
         and not waiting and (devices/nodes[0]/'driver/module').resolve(strict=True)==P('/sys/module')/name,'binding incomplete')
    health();state();mon.drain()
    print('KINFO_BOUND_PASS',flush=True)
"""

def kinfo_trial(review):
    """One approved RAM-only provider load on the identified boot. No retry."""
    os.umask(0o077)
    private=Path.home()/'.local/share/e850-evidence'
    boot=json.loads(checked(private/'e850-tmu-boot-14584e0733/restored-boot.json','9f93811859a53ae29a542e5e35260c5483570b6ef7490d920cceb286609db434',484))['boot']
    obs=json.loads(checked(private/'e850-tmu-readiness-f7a39e82d90a.json','21525f0d6377141e120ac6633e095f99ba7dd11eb15ddb09beed9e749770eee8',4096))
    status=json.loads(checked(private/'e850-tmu-status-1a0822033f29.json','8509b4552ab6812cc22fb2a19b195a9d8d6cc5f533cf5bac5a393c588bf78302',8192))
    kid=[265152,'fab917c3a6e9e29d9721b006ecf5f774cdb87c4bb1283c6a594eeeaa1ac7e81a']
    prefix=[146666,'9d3e387e210cd069e3eb6d05b6574678c172a8656eb370199ad2129b761ad78b']
    need(obs['boot_sha256']==status['boot_sha256']==sha(boot.encode()) and obs['status']=='COLLECTED' and
         {'BIND=dss-debug-kinfo:N','BIND=debug-kinfo:N','MODULE=265152:'+kid[1],'MEM=1','THERM=0','EXT4=0'}<=set(obs['details'])
         and {'FAILED=0','LIVE=76:76','DEFER=debug-kinfo','KINFO_MODULE=N','LOGHASH='+prefix[1],'LAST=1827'}<=set(status['details']),'kinfo evidence')
    f,ctx=context();z,promote,ins,x,mf,new,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    root=private/'e850-tmu-cuE5LLae'
    sums=checked(root/'SHA256SUMS','5c585d5ed6665fe94d8fdad7e299a818b2282f6186e2b120ba1f6c6f3311bef5',2048)
    mf=mf.copy()
    for h,n in (line.split() for line in sums.decode().splitlines()):
        if n.startswith('candidate/'):mf[Path(n).name]=f.ident(checked(root/n,h,32768))
    mf['startup.py']=f.ident(stable_startup((root/'candidate/startup.py').read_bytes()))
    need('START='+mf['startup.py'][1] in status['details'],'platform changed')
    src=csi_guard(f,(z,promote,ins,x,mf,new,env),boot,{},prefix=prefix,last=1827)
    src=f.once(src,'state();mon=Monitor()\n','KINFO_ID='+repr(kid)+'\n'+KINFO_TRIAL+'\nstate();mon=Monitor()\n')
    src=f.once(src,"print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)","kinfo_once(mon)").encode()
    compile(src,'kinfo transfer','exec')
    if review:
        ns={};exec(KINFO_TRIAL,ns)
        bound=ns['kinfo_binding'];ok=['debug-snapshot-debug-kinfo','debug-kinfo']
        need(bound('Live',ok,[]) and not any(bound(*v) for v in
             [(None,ok,[]),('Live',ok,['debug-kinfo']),('Live',['-',ok[1]],[]),('Live',[ok[0],'-'],[])]),'binding fixtures')
        need(src.count(b"['insmod',str(path)]")==1 and b'kinfo_once(mon)\nfinally:mon.close()' in src,'call path')
        note('KINFO_REVIEW_PASS '+sha(src)+' '+str(len(src)))
        return
    need(os.geteuid()==0,'FTDI access')
    result=private/('e850-kinfo-'+os.urandom(5).hex());result.mkdir(mode=0o700)
    note('PRIVATE '+result.name)
    with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
        a.LOG=log;a.host_guard();ctl.uart_guard(a,as_root=True)
        need(f.native(m,a,d,expected)==boot,'boot changed')
        ctl.samples(m,a,d);ctl.faults(m,a,d)
        q=lambda c,t=45:m.query(a,c,t)
        out=ins.run_code(e,q,z[5],'/run/'+result.name,src,timeout=90)
        ins.assert_rc(out,'KINFO_BOUND_PASS')
        need(all(out.splitlines().count(s)==1 for s in ('KINFO_REQUEST_ONCE','KINFO_LOAD_RC 0','KINFO_BOUND_PASS')),'markers')
    for line in out.splitlines():
        if line.startswith('KINFO_'):note(line)

def main():
    args=sys.argv[1:]
    if args in (['--review-wlan-return'],['--recover-wlan-default']):
        tmu_boot(args==['--review-wlan-return'],settled=True,wlan=True,pair_trial=True,dm='ports',recovery=True)
        return 0
    if args in (['--review-ports-default'],['--install-ports-default']):
        tmu_boot(args==['--review-ports-default'],settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
        return 0
    if args in (['--review-ports'],['--trial-ports']):
        tmu_boot(args==['--review-ports'],settled=True,wlan=True,pair_trial=True,opp=True,dm='ports')
        return 0
    if args in (['--review-dm'],['--trial-dm']):
        tmu_boot(args==['--review-dm'],settled=True,wlan=True,pair_trial=True,opp=True,dm=True)
        return 0
    if args in (['--review-opp-default'],['--install-opp-default']):
        tmu_boot(args==['--review-opp-default'],settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True)
        return 0
    if args in (['--review-opp'],['--approved-opp-trial']):
        tmu_boot(args==['--review-opp'],settled=True,wlan=True,pair_trial=True,opp=True)
        return 0
    if args in (['--review-panel'],['--enable-panel']):
        tmu_boot(args==['--review-panel'],settled=True,wlan=True,pair_trial=True,desktop='panel')
        return 0
    if args in (['--review-xfce'],['--install-xfce']):
        tmu_boot(args==['--review-xfce'],settled=True,wlan=True,pair_trial=True,desktop=True)
        return 0
    if args in (['--review-cpu-rail'],['--measure-cpu-rail']):
        tmu_boot(args==['--review-cpu-rail'],settled=True,wlan=True,pair_trial=True,measure=True)
        return 0
    if args==['--operator-present-poweroff']:
        raise RuntimeError('POWER deferred by operator until functional acceptance')
    if args==['--review-default-poweroff']:
        tmu_boot(args==['--review-default-poweroff'],settled=True,wlan=True,pair_trial=True,shutdown=True)
        return 0
    if args in (['--review-pair-activation'],['--approved-pair-activation']):
        tmu_boot(args==['--review-pair-activation'],settled=True,wlan=True,pair_trial=True,pair_install=True)
        return 0
    if args in (['--review-pair-post'],['--resume-pair-post']):
        tmu_boot(args==['--review-pair-post'],settled=True,wlan=True,pair_trial=True,pair_resume=True)
        return 0
    if args in (['--review-pair-trial'],['--approved-pair-trial']):
        tmu_boot(args==['--review-pair-trial'],settled=True,wlan=True,pair_trial=True)
        return 0
    if args in (['--review-pair-stage'],['--stage-inactive-pair']):
        tmu_boot(args==['--review-pair-stage'],settled=True,wlan=True,pair_stage=True)
        return 0
    if args in (['--review-wlan-boot'],['--approved-wlan-boot']):
        tmu_boot(args==['--review-wlan-boot'],settled=True,wlan=True)
        return 0
    if args in (['--review-itmon-return'],['--approved-itmon-return']):
        tmu_boot(args==['--review-itmon-return'],settled=True,itmon=True,return_only=True)
        return 0
    if args in (['--review-itmon-boot'],['--approved-itmon-boot']):
        tmu_boot(args==['--review-itmon-boot'],settled=True,itmon=True)
        return 0
    if args in (['--review-platform-install'],['--approved-platform-install']):
        tmu_boot(args==['--review-platform-install'],settled=True,persist=True)
        return 0
    if args in (['--review-i2c-boot'],['--approved-i2c-boot']):
        tmu_boot(args==['--review-i2c-boot'],settled=True,i2c=True)
        return 0
    if args in (['--review-kinfo'],['--approved-kinfo']):
        kinfo_trial(args==['--review-kinfo'])
        return 0
    if args in (['--review-hdmi-recovery'],['--approved-hdmi-recovery']):
        tmu_boot(args==['--review-hdmi-recovery'],settled=True,hdmi=True)
        return 0
    if args in (['--review-settled-boot'],['--approved-settled-boot']):
        tmu_boot(args==['--review-settled-boot'],settled=True)
        return 0
    if args in (['--review-tmu-settle'],['--approved-tmu-settle']):
        tmu_settle(args==['--review-tmu-settle'])
        return 0
    if args in (['--review-tmu-boot'],['--approved-tmu-boot']):
        tmu_boot(args==['--review-tmu-boot'])
        return 0
    if args in (['--review-tmu-repair'],['--approved-tmu-repair']):
        tmu_repair(args==['--review-tmu-repair'])
        return 0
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

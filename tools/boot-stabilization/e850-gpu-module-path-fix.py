#!/usr/bin/env python3
"""Same-boot guarded Mali and GPU cooling registration. No GPU workload or reboot."""
import hashlib,io,json,os,re,stat,subprocess,sys,time,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); PREFIX='e850-gpu-activation-'
BASE='e850-platform-acceptance.py'; BASE_SHA='dbbf4698dc7eefb373d6ff20bf9d70c119a9328c40450b0e6b02f463d300c683'
PRIOR='e850-platform-acceptance-20261212-010659-1c93ae'; ZIP_SHA='77b1102f798d9122b0ee2e71d4ba994dfd9318b7fd5c1b0843e21cf7aef09027'; INNER_SHA='cd4f444d5a9f8d2d9091d6b15b98fba1a41aeb007e6364c31cae0b57329d6a36'; KMSG_SHA='d8cad547a7bd11b3758dbccda63b6981ef4241d9947bf1e5ff3958253e9236c7'; LAST=2064
BOOT='d9f55a0a-2496-456e-ba85-02eea0a3e027'
FAILED='e850-gpu-activation-20261212-011904-f0617c'; FAILED_SHA='2e10754cb1f2edc2a4443ba7ff3060b0f5ade2d7fea7588b69bb605c55a56144'; FAILED_INNER='6d6f0419941e3ac4acec3a183fff3095d6914ee064d648453dfaa027126f3b43'
MODULES={'mali_kbase':{'path':'kernel/drivers/gpu/arm/b_r38p1/mali_kbase.ko','bytes':38909352,'sha256':'0c62939b4d2eb811a72d26610efa10724953f64fc6afb084e335eb9ab5247c4e','depends':['cmupmucal','exynos_pmu','dss','exynos_bts','exynos_pm_qos','freq_qos_tracer'],'softdep':'pre: memory_group_manager\npre: exynos-acme'},'gpu_cooling':{'path':'kernel/drivers/thermal/samsung/gpu_cooling.ko','bytes':445392,'sha256':'605762ecf684e1227bea4d5d5668bf7114a236854e75b4759ee87f1f49f8e0e3','depends':['ect_parser','mali_kbase','exynos_thermal'],'softdep':''}}
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<128*1024*1024,'Missing/invalid '+str(p));b=p.read_bytes();need(sha(b)==h,'Hash differs '+str(p));return b
def load(n,h):
    p=P/n;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+repr(a[:120]));return s.replace(a,b,1)
def previous(base,raw,old):
    need(sha(raw)==ZIP_SHA,'Latest actual ZIP differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and set(z.namelist())=={'boot-input-manifest.json','dependency-source.json','session.log','target-result.zip'},'Latest archive inventory/CRC');b=z.read('target-result.zip');d=json.loads(z.read('dependency-source.json'));manifest=json.loads(z.read('boot-input-manifest.json'))
    need(sha(b)==INNER_SHA,'Latest inner SHA');r=base.verify_result(b,old);need(r['runtime_rc']==0 and r['boot_id']==BOOT and not manifest['missing_inputs'],'Prior workload/package not complete')
    with zipfile.ZipFile(io.BytesIO(b)) as z:k=z.read('kernel.kmsg')
    need(sha(k)==KMSG_SHA and base.records(k)[-1][0]==LAST,'Latest log identity differs')
    src=d['drivers/gpu/arm/b_r38p1/mali_kbase_mem.c'];lines=dict(src['lines']);need(src['sha256']=='b8b845f808f392efd005f859d98249a9e67640b5a26fde88ce83a4c503e46707' and 'kbdev->mgm_dev = &kbase_native_mgm_dev;' in lines[1437] and 'physical-memory-group-manager' in lines[1444] and 'if (!mgm_node)' in lines[1445],'Native MGM fallback source differs')
    return k,d,manifest
def props_from_archive(base,raw):
    need(sha(raw)==base.ARCH_SHA,'STEP48 archive differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'STEP48 CRC');g=json.loads(z.read('module-graph.json'));s=z.read('build/installed-dtb.dts').decode();c=z.read('build/config.txt').decode();cool=z.read('source/drivers/thermal/samsung/gpu_cooling.c').decode()
    for n,v in MODULES.items():need(all(g['modules'][n][k]==x for k,x in v.items()),'Archived GPU module metadata differs '+n)
    need(all(x in c.splitlines() for x in ('CONFIG_MALI_MIDGARD=m','CONFIG_MALI_REAL_HW=y','CONFIG_MALI_EXYNOS_THERMAL=y','CONFIG_GPU_THERMAL=m')) and 'late_initcall(exynos_gpu_cooling_init);' in cool,'GPU config/cooling source differs')
    m=re.search(r'(?m)^\s*mali@11500000 \{\n(.*?)^\s*\};',s,re.S|re.M);need(m is not None and 'physical-memory-group-manager' not in m[1],'External MGM configured')
    props={}
    for line in m[1].splitlines():
        line=line.strip()
        if not line:continue
        mm=re.fullmatch(r'([\w,#-]+) = <([^>]+)>;',line)
        if mm:props[mm[1]]=b''.join(int(n,0).to_bytes(4,'big') for n in mm[2].split()).hex();continue
        mm=re.fullmatch(r'([\w,#-]+) = "(.*)";',line);need(mm is not None,'Unknown GPU DT property '+line)
        # DTC represents the 800000 u32 as a string. Recover known exact bytes.
        if mm[1]=='gpu_default_voltage':need(mm[2]==r'\0\f5','GPU voltage source representation differs');props[mm[1]]=(800000).to_bytes(4,'big').hex()
        else:props[mm[1]]=(mm[2].replace(r'\0','\x00').encode()+b'\0').hex()
    need(props['compatible']=='61726d2c6d616c6900' and props['reg']=='000000001150000000005000' and props['gpu_tmu_control']=='00000001','GPU DT identity differs')
    return props
GPU=r'''
import stat
GPUDEV=P('/sys/bus/platform/devices/11500000.mali')
ROOT=P('/lib/modules')/REL

def loaded(n):return (P('/sys/module')/n).is_dir()
def check_gpu_dt(node):
    need(node.is_dir() and node.name=='mali@11500000','GPU OF identity differs')
    need(not (node/'physical-memory-group-manager').exists(),'External memory manager configured; do not probe')
    need(not (node/'status').exists() or (node/'status').read_bytes() in (b'okay\0',b'ok\0'),'GPU disabled')
    for n,h in GPU_PROPS.items():need((node/n).is_file() and (node/n).read_bytes().hex()==h,'GPU DT differs '+n)
def module_root(path):
    path=P(path);root=path.resolve(strict=True)
    need(root.is_dir() and root.name==REL and root.parent.name=='modules','Unexpected module root '+str(root))
    # /lib may be the standard Debian merged-/usr alias. No other root redirect.
    need(root in (P('/lib/modules')/REL,P('/usr/lib/modules')/REL),'Unexpected resolved module root '+str(root))
    print('GPU_MODULE_ROOT',str(path),'->',str(root),flush=True);return root

def module_identity(root,n,v):
    p=root/v['path'];need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p,'GPU module missing or redirected '+n+' '+str(p))
    size=p.stat().st_size
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    print('GPU_MODULE_IDENTITY',n,str(p),'size',size,'sha256',h,flush=True)
    need(size==v['bytes'] and h==v['sha256'],'GPU module content mismatch '+n+' expected size='+str(v['bytes'])+' sha256='+v['sha256']+' actual size='+str(size)+' sha256='+h)
    return p

def files_and_dependencies():
    global ROOT
    ROOT=module_root(ROOT)
    need(not loaded('mali_kbase') and not loaded('gpu_cooling') and not (GPUDEV/'driver').is_symlink() and not P('/dev/mali0').exists(),'GPU state changed; no retry')
    check_gpu_dt((GPUDEV/'of_node').resolve(strict=True));need(loaded('exynos_acme') and loaded('exynos_thermal'),'GPU power/thermal prerequisites missing')
    for n,v in MODULES.items():
        p=module_identity(ROOT,n,v)
        for dep in v['depends']:
            if dep!='mali_kbase':need(loaded(dep),'Missing GPU hard dependency '+dep)
        for field,expected in [('vermagic',REL+' SMP preempt mod_unload modversions aarch64'),('depends',','.join(v['depends'])),('softdep',v['softdep'])]:
            q=subprocess.run(['modinfo','-F',field,str(p)],capture_output=True,text=True,timeout=8);need(q.returncode==0,'modinfo failed '+n+' '+field)
            got=q.stdout.strip()
            if field=='depends':need(set(got.replace('-','_').split(','))==set(expected.split(',')),'GPU module depends differ '+n)
            elif field=='softdep':need(' '.join(got.split())==' '.join(expected.split()),'GPU module softdep differs '+n)
            else:need(got==expected,'GPU module vermagic differs '+n)
    need(shutil.which('insmod'),'insmod missing')

def activate(n,mon,result):
    mon.drain();temps();v=MODULES[n];need(not loaded(n) and all(loaded(d) for d in v['depends']),'Module dependency/state changed '+n)
    with (STAGE/(n+'.log')).open('xb') as f:
        p=subprocess.Popen(['insmod',str(ROOT/v['path'])],stdout=f,stderr=subprocess.STDOUT);end=time.monotonic()+30
        try:
            while p.poll() is None:
                mon.drain();temps();need(time.monotonic()<end,'GPU insmod timeout '+n);time.sleep(.12)
        except BaseException:
            if p.poll() is None:
                try:p.wait(timeout=4)
                except subprocess.TimeoutExpired:result['blocked_pid']=p.pid
            raise
    result['loads'][n]=p.returncode;need(p.returncode==0 and loaded(n),'GPU module load failed '+n);mon.drain();temps();print('GPU_MODULE_LOAD_PASS',n,flush=True)

def cooling():
    out=[]
    for p in P('/sys/class/thermal').glob('cooling_device*'):
        typ=read(p/'type')
        if re.search(r'gpu|mali',typ,re.I):out.append({'name':p.name,'type':typ,'cur_state':read(p/'cur_state'),'max_state':read(p/'max_state')})
    return out
result={'boot_id':BOOT,'loads':{},'gpu_driver_bound':False,'gpu_cooling_registered':False,'gpu_acceleration':'NOT_TESTED'};mon=None;rc=1
try:
    state();need(ident(P(LATEST_STAGE)/'result.zip')==[43420,LATEST_INNER],'Latest acceptance result differs')
    need(ident(P(FAILED_STAGE)/'result.zip')==[41875,FAILED_INNER],'Prior GPU STOP result differs')
    mon=Monitor();mon.drain();files_and_dependencies();mon.drain();print('GPU_NATIVE_MGM_DT_AND_MODULES_PASS',flush=True)
    need(not cooling(),'Unexpected existing GPU cooling device; preserve state')
    activate('mali_kbase',mon,result)
    need((GPUDEV/'driver/module').resolve(strict=True).name=='mali_kbase' and P('/dev/mali0').exists() and stat.S_ISCHR(P('/dev/mali0').stat().st_mode),'Mali device/binding absent')
    need(b'No memory group manager is configured' in log.read_bytes()[161142:],'Native memory manager runtime evidence absent')
    result['gpu_driver_bound']=True
    # Existing GPU thermal control remains enabled; do not start any GPU job.
    activate('gpu_cooling',mon,result);result['cooling']=cooling();need(any(int(x['max_state'])>0 and 0<=int(x['cur_state'])<=int(x['max_state']) for x in result['cooling']),'GPU cooling registration not confirmed')
    result['gpu_cooling_registered']=True;state();mon.drain();result['temperature_mC']=temps();rc=0;print('GPU_DRIVER_AND_COOLING_REGISTRATION_PASS; acceleration NOT_TESTED',flush=True)
except (Exception,KeyboardInterrupt) as e:result['error']=str(e);print('STOP:',e,flush=True)
finally:
    if mon is not None:
        try:mon.drain()
        except Exception as e:result['final_log_error']=str(e);rc=1
        mon.close()
    result['runtime_rc']=rc;report.write_text(json.dumps(result,sort_keys=True));out=STAGE/'result.zip'
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        z.write(report,'acceptance.json')
        if log.is_file():z.write(log,'kernel.kmsg')
        for n in MODULES:
            p=STAGE/(n+'.log')
            if p.is_file():z.write(p,p.name)
    print('GPU_ARCHIVE',out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
sys.exit(rc)
'''
def target_code(base,expected,required,props):
    s=base.target_code(expected,required).decode();anchor="rows=[];children=[];rc=1;mon=None;result={'boot_id':BOOT,'samples':rows,'workers':[]}";need(s.count(anchor)==1,'Prior target boundary differs');s=s.split(anchor,1)[0]
    s=once(s,"LAST=2053\n",f'LAST={LAST}\n');s=once(s,repr(base.KMSG_SHA),repr(KMSG_SHA));s=once(s,repr(base.FAULT),repr(base.FAULT+r'|GPU fault|GPU.*(?:reset failed|power on failed)|configured memory group manager was not found|Memory group manager is not ready|Fail to (?:initialize gpu_cooling_table|register gpufreq cooling)'));s=once(s,"raw=(OLD/'kernel.kmsg').read_bytes()","raw=(P(LATEST_STAGE)/'kernel.kmsg').read_bytes()")
    # Retain original camera-stage identity in state(), but use latest kmsg prefix.
    s+=f'LATEST_STAGE={"/run/"+PRIOR!r}\nLATEST_INNER={INNER_SHA!r}\nGPU_PROPS={props!r}\nMODULES={MODULES!r}\nFAILED_STAGE={('/run/'+FAILED)!r}\nFAILED_INNER={FAILED_INNER!r}\n'+GPU
    compile(s,'GPU target','exec');return s.encode()
def verify_result(base,raw,old):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and 'acceptance.json' in z.namelist() and set(z.namelist())<={'acceptance.json','kernel.kmsg','mali_kbase.log','gpu_cooling.log'},'GPU result inventory');r=json.loads(z.read('acceptance.json'));need(r['boot_id']==BOOT,'GPU result boot differs')
        if 'kernel.kmsg' in z.namelist():k=z.read('kernel.kmsg');need(k.startswith(old),'GPU prior prefix differs');base.records(k)
        if r['runtime_rc']==0:need('kernel.kmsg' in z.namelist() and r['loads']=={'mali_kbase':0,'gpu_cooling':0} and r['gpu_driver_bound'] and r['gpu_cooling_registered'],'GPU acceptance missing')
    return r
def failed_evidence(base,raw,prior):
    need(sha(raw)==FAILED_SHA,'Prior GPU STOP archive differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and set(z.namelist())=={'session.log','target-result.zip'},'GPU STOP archive inventory');inner=z.read('target-result.zip');session=z.read('session.log')
    need(sha(inner)==FAILED_INNER and len(inner)==41875,'GPU STOP inner differs')
    r=verify_result(base,inner,prior)
    need(r['runtime_rc']==1 and r['error']=='GPU module file differs mali_kbase' and not r['loads'] and not r['gpu_driver_bound'] and not r['gpu_cooling_registered'] and not r.get('final_log_error'),'Prior GPU STOP state differs')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:need(z.read('kernel.kmsg')==prior,'GPU STOP kernel log differs')
    need(b'GPU_RUNTIME_RC=1' in session,'GPU STOP RC missing')

def session(result,log):
    base=load(BASE,BASE_SHA);old=base.prior(checked(P/(base.PRIOR+'.zip'),base.ZIP_SHA));prior,source,manifest=previous(base,checked(P/(PRIOR+'.zip'),ZIP_SHA),old);props=props_from_archive(base,checked(P/base.ARCH,base.ARCH_SHA));failed_evidence(base,checked(P/(FAILED+'.zip'),FAILED_SHA),prior)
    r20=base.load('e850-integrated-exposure-trial.py',base.CTL_SHA);probe,life,resume,original,ctl,e,ko,target,_=r20.inputs();need(sha(target)==base.RUN_SHA,'Prior camera target differs');r15=r20.load('e850-resume-camera-capture.py','303d351cc2c2581a322c5750c28d730335543c4c87a13fe5c7c635d9cd971f49')
    m,_,kit,d,o,s,snapshot,_=ctl.host();a,b,default,x,saved=m.helpers();a.LOG=log;q=lambda c,t=45:m.query(a,c,t);expected=default.PREFIX+m.trial_args(saved,'boot');need(expected==manifest['bootargs_trial'],'Current boot arguments differ')
    a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');need(d.has(q('cat /proc/sys/kernel/random/boot_id'),BOOT),'Boot changed');ctl.samples(m,a,d)
    stage='/run/'+result.name;src=target_code(base,expected,tuple(probe.DEPS)+('fimc_is','is_cis_ov5647')+base.DISPLAY,props);cmd='python3 -I '+stage+'/resume-run.py; r=$?; echo GPU_RUNTIME_RC=$r';need(len(cmd.encode())<3200,'Command bound');compile(r15.APPEND,'append','exec');compile(r15.UNPACK,'unpack','exec')
    m.approve('Confirm cooling, independent FTDI recovery, Minicom closed. Approve only guarded normal Mali and GPU cooling driver registration on this boot; no GPU workload, camera replay, reboot, USB role change or persistent write.','RUN-GPU')
    r15.stage_runner(e,q,stage,src);t=q(cmd,120);rows=re.findall(r'(?m)^GPU_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',t);rc=re.findall(r'(?m)^GPU_RUNTIME_RC=(\d+)\s*$',t);need(len(rows)==len(rc)==1,'Missing GPU result marker');size,h=int(rows[0][0]),rows[0][1];need(0<size<=3*1024*1024,'GPU evidence bound; retained at '+stage)
    path=result/'target-result.zip'
    with path.open('xb') as f:
        for off in range(0,size,e.CHUNK):n=min(e.CHUNK,size-off);f.write(e.chunk(q(e.cmd(e.GET,stage+'/result.zip',off,n),120),off,n))
    raw=path.read_bytes();need(sha(raw)==h,'GPU archive SHA differs');report=verify_result(base,raw,prior);need(report['runtime_rc']==int(rc[0]),'Runtime RC mismatch');a.note('GPU_ACTUAL_RESULT '+json.dumps(report,sort_keys=True));need(report['runtime_rc']==0,'GPU STOP; preserve current state');m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run only');result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as e:
            msg='STOP: '+str(e)+'; no retry/reboot/unload/saveenv';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file() and p.suffix in ('.log','.json','.zip'):z.write(p,p.name)
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);sys.exit(1)

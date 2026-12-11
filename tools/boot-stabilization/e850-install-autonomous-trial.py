#!/usr/bin/env python3
"""Install a new gated service side by side; one approved volatile boot, no saveenv.
No replacement of existing kernel, DTB, initramfs, module tree or saved environment.
"""
import ast,fcntl,hashlib,io,json,os,re,shlex,subprocess,sys,tarfile,termios,time,tty,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); PREFIX='e850-autonomous-trial-'
PKG='e850-autonomous-platform-20261212-013816-9abafe.tar.gz'; PKG_SHA='3df1ce9fa7f96d0acb9d03928bda2a68b5dbdf2749acd4eebef49e479e6bb221'
PREP='e850-prepare-autonomous-platform.py'; PREP_SHA='d9563f56afadb38d9833c68aab762942bd7efaaa27feff3cd8f061c2ba008e93'
BASE='e850-platform-acceptance.py'; BASE_SHA='dbbf4698dc7eefb373d6ff20bf9d70c119a9328c40450b0e6b02f463d300c683'
GPU='e850-gpu-activation-20261212-012702-6f8bae'; GPU_SHA='abef3c169bef83ff8dff5f5ec47b31f21d7ef1122697af7fe271c042cbd7b324'; INNER_SHA='7a5ccc966d554b58cd6c2cc2c7b8e2d01ee9ceb7d5472c1129ac8ad319c07824'
KMSG_SHA='77f8dff937810d6d880cc866419f14ce33fabdcb18439f653186c23c3fe7b206'; LAST=2097
SNAP='/run/e850-tmu-init-VL0K8vmL/snapshot.ko'; SERVICE='e850-platform.service'; DEST='/opt/e850-platform'
AUTH=b'E850-APPROVED-COLD-TRIAL\n'
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<160*1024*1024,'Missing/invalid '+str(p));b=p.read_bytes();need(sha(b)==h,'SHA differs '+str(p));return b
def load(n,h):
    p=P/n;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+repr(a[:90]));return s.replace(a,b,1)
def members(raw,expected=None):
    if expected:need(sha(raw)==expected,'Candidate SHA differs')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        ms=t.getmembers();names=[m.name for m in ms];need(len(ms)==len(set(names)) and len(ms)==29 and all(m.isfile() and 0<=m.size<128*1024*1024 and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts for m in ms),'Candidate inventory differs')
        mf=json.load(t.extractfile('manifest.json'));need(mf['kind']=='AUTONOMOUS_PLATFORM_CANDIDATE_NOT_INSTALLED' and mf['service_runtime']=='NOT_RUN' and set(names)==set(mf['files'])|{'manifest.json'},'Candidate manifest differs')
        files={n:t.extractfile(n).read() for n in mf['files']}
    for n,b in files.items():need([len(b),sha(b)]==mf['files'][n],'Candidate file differs '+n)
    return files,mf

def adapt(prep,files,mf,expected):
    p='deployment/opt/e850-platform/'
    s=files[p+'startup.py'].decode();u=files['deployment/etc/systemd/system/e850-platform.service'].decode();plan=json.loads(files[p+'startup-plan.json'])
    need(s==prep.STARTUP and u==prep.UNIT and mf['activation_order']==prep.ORDER and [v['name'] for v in plan['modules']]==prep.ORDER,'Candidate code/order differs')
    need(plan['bootargs']==expected and expected.split().count('maxcpus=8')==1 and expected.split().count('e850.core_test=1')==1,'Wrong tested boot profile')
    need(sha(files[p+'fimc-is.ko'])==prep.KO_SHA and sha(files[p+'snapshot.ko'])==prep.SNAP_SHA,'Candidate module/snapshot differs')
    # Reuse already tested exact trial cmdline rather than adding an untested selector.
    s=once(s,"args=read('/proc/cmdline');need(args==PLAN['bootargs']+(' e850.platform=1' if activate else '') or (not activate and args==PLAN['bootargs']+' e850.platform=1'),'Boot args differ')", "args=read('/proc/cmdline');need(args==PLAN['bootargs'],'Boot args differ')")
    # Keep raw records even if a fault stops service initialization.
    s=once(s,"self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);", "self.raw=P('/run/e850-platform-startup.kmsg').open('xb');self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);")
    s=once(s,"m=re.match(rb'^\\d+,(\\d+),\\d+,[^;\\n]+;([^\\n]*)',b);", "self.raw.write(b);self.raw.flush();need(self.raw.tell()<8*1024*1024,'Kmsg size bound');m=re.match(rb'^\\d+,(\\d+),\\d+,[^;\\n]+;([^\\n]*)',b);")
    s=once(s,'def close(self):os.close(self.fd)','def close(self):os.close(self.fd);self.raw.close()')
    # No automatic restart or capture. Do not use a finite systemd kill timeout on a stuck kernel probe.
    u=once(u,'ConditionKernelCommandLine=e850.platform=1','ConditionKernelCommandLine=maxcpus=8\nConditionKernelCommandLine=e850.core_test=1')
    u=once(u,'RemainAfterExit=yes','RemainAfterExit=yes\nStandardOutput=append:/run/e850-platform-startup.log\nStandardError=inherit')
    compile(s,'cold startup','exec');return {'startup.py':s.encode(),'startup-plan.json':files[p+'startup-plan.json'],'e850-platform.service':u.encode(),'fimc-is.ko':files[p+'fimc-is.ko'],'snapshot.ko':files[p+'snapshot.ko'],'authorized':AUTH}

def latest(base):
    raw=checked(P/(GPU+'.zip'),GPU_SHA)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:need(z.testzip() is None,'GPU ZIP CRC');inner=z.read('target-result.zip')
    need(sha(inner)==INNER_SHA,'GPU inner differs')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        need(z.testzip() is None,'GPU inner CRC');r=json.loads(z.read('acceptance.json'));k=z.read('kernel.kmsg')
    need(r['boot_id']==base.BOOT and r['runtime_rc']==0 and r['loads']=={'mali_kbase':0,'gpu_cooling':0} and r['gpu_driver_bound'] and r['gpu_cooling_registered'],'GPU success absent')
    need(sha(k)==KMSG_SHA and [n for n,_ in base.records(k)]==list(range(LAST+1)),'GPU sequence differs');return k

def context():
    prep=load(PREP,PREP_SHA);base=load(BASE,BASE_SHA);k=latest(base);files,mf=members(checked(P/PKG,PKG_SHA),PKG_SHA)
    r20=base.load('e850-integrated-exposure-trial.py',base.CTL_SHA);probe,life,resume,old,ctl,e,ko,target,_=r20.inputs();need(sha(ko)==base.KO_SHA and sha(target)==base.RUN_SHA,'Previous accepted artifacts differ')
    r15=r20.load('e850-resume-camera-capture.py','303d351cc2c2581a322c5750c28d730335543c4c87a13fe5c7c635d9cd971f49');m,_,kit,d,o,s,snapshot,_=ctl.host();a,b,default,x,saved=m.helpers();expected=default.PREFIX+m.trial_args(saved,'boot');need(m.trial_args(saved,'boot')==resume.ARGS,'Trial bootargs differ')
    deploy=adapt(prep,files,mf,expected);need(deploy['fimc-is.ko']==ko and deploy['snapshot.ko']==snapshot,'Reused modules differ')
    required=tuple(prep.ORDER)+('e850_tmu_init_read',)
    return base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required

INSTALL=r'''
def gpu_idle():
    need(ident(P(GPU_STAGE)/'result.zip')==[43008,GPU_INNER_SHA],'GPU stage differs')
    need((P('/sys/bus/platform/devices/11500000.mali/driver/module')).resolve(strict=True).name=='mali_kbase' and P('/dev/mali0').is_char_device(),'GPU binding changed')
    for p in P('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            for f in (p/'fd').iterdir():
                try:d=os.readlink(f)
                except FileNotFoundError:continue
                need(not d.startswith('/dev/mali') and d!='/dev/fb0','GPU/display application active '+d)
        except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue

def absent(p):return not p.exists() and not p.is_symlink()
def put(p,b,mode):
    need(absent(p),'Refuse overwrite '+str(p))
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(ident(p)==[len(b),hashlib.sha256(b).hexdigest()],'Installed file differs '+str(p))
def syncdir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def command(args,timeout):
    r=subprocess.run(args,capture_output=True,text=True,timeout=timeout);print('COMMAND',args,'RC',r.returncode,r.stdout,r.stderr,flush=True);need(r.returncode==0,'Command failed '+args[0]);return r.stdout

def run_install(mon):
    state();gpu_idle();mon.drain();dest=P('/opt/e850-platform');unit=P('/etc/systemd/system/e850-platform.service');link=P('/etc/systemd/system/multi-user.target.wants/e850-platform.service')
    for p in (dest,unit,link):need(absent(p),'Existing deployment; no overwrite '+str(p))
    need(all(absent(P(root)/'e850-platform.service') for root in ('/usr/lib/systemd/system','/lib/systemd/system','/run/systemd/system')),'Existing vendor/runtime unit; no overwrite')
    for p in (dest.parent,unit.parent,link.parent):need(p.is_dir() and p.resolve(strict=True)==p and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'Unsafe destination parent '+str(p))
    need(ident(OLD/'fimc-is.ko')==EXPECTED_FILES['fimc-is.ko'] and ident(P(SNAPSHOT))==EXPECTED_FILES['snapshot.ko'],'Reusable target module identities differ')
    data=dict(TEXT_FILES);data['fimc-is.ko']=(OLD/'fimc-is.ko').read_bytes();data['snapshot.ko']=P(SNAPSHOT).read_bytes()
    need({n:[len(b),hashlib.sha256(b).hexdigest()] for n,b in data.items()}==EXPECTED_FILES,'Install manifest differs')
    need(shutil.disk_usage(dest.parent).free>64*1024*1024,'Insufficient root free space')
    # All new files only, authorization last. No modification of /boot or /lib/modules.
    dest.mkdir(mode=0o755);print('DEPLOY_DIRECTORY_CREATED',str(dest),flush=True)
    for n in ('startup.py','startup-plan.json','fimc-is.ko','snapshot.ko'):put(dest/n,data[n],0o644)
    put(unit,data['e850-platform.service'],0o644);syncdir(dest);syncdir(dest.parent);syncdir(unit.parent)
    command(['systemd-analyze','verify',str(unit)],30);mon.drain();state();gpu_idle()
    command(['/usr/bin/python3','-I',str(dest/'startup.py'),'--check'],60);mon.drain()
    # Enabling is not starting. The authorization file is the final new file.
    put(dest/'authorized',data['authorized'],0o600);syncdir(dest)
    command(['systemctl','enable','e850-platform.service'],30)
    need(link.is_symlink() and link.resolve(strict=True)==unit,'Unit enable link differs')
    need(command(['systemctl','show','-p','ActiveState','--value','e850-platform.service'],10).strip()=='inactive','Service unexpectedly active; do not reboot')
    syncdir(link.parent);state();gpu_idle();mon.drain();print('AUTONOMOUS_INSTALL_PASS; enabled but not started',flush=True)

def installed_guard():
    dest=P('/opt/e850-platform');unit=P('/etc/systemd/system/e850-platform.service');link=P('/etc/systemd/system/multi-user.target.wants/e850-platform.service')
    need(dest.is_dir() and dest.resolve(strict=True)==dest and set(p.name for p in dest.iterdir())==set(EXPECTED_FILES)-{'e850-platform.service'},'Installed inventory differs')
    for n,v in EXPECTED_FILES.items():need(ident(unit if n=='e850-platform.service' else dest/n)==v,'Installed identity differs '+n)
    need(link.is_symlink() and link.resolve(strict=True)==unit,'Unit enable link differs')
    need(command(['systemctl','show','-p','ActiveState','--value','e850-platform.service'],10).strip()=='inactive','Unexpected active service')
    print('AUTONOMOUS_INSTALL_IDENTITY_PASS',flush=True)
mon=None;rc=1
try:
    state();gpu_idle();mon=Monitor();mon.drain()
    if sys.argv[1:]==['--install']:run_install(mon)
    elif sys.argv[1:]==['--guard']:installed_guard();state();gpu_idle();mon.drain()
    else:raise RuntimeError('Wrong mode')
    rc=0
except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True)
finally:
    if mon is not None:mon.close()
sys.exit(rc)
'''

def install_code(base,expected,deploy,required):
    s=base.target_code(expected,required).decode();anchor="rows=[];children=[];rc=1;mon=None;result={'boot_id':BOOT,'samples':rows,'workers':[]}"
    need(s.count(anchor)==1,'Prior state source boundary differs');s=s.split(anchor,1)[0]
    s=once(s,'LAST=2053\n',f'LAST={LAST}\n');s=once(s,repr(base.KMSG_SHA),repr(KMSG_SHA));s=once(s,"raw=(OLD/'kernel.kmsg').read_bytes()","raw=(P(GPU_STAGE)/'kernel.kmsg').read_bytes()")
    # The live-state guard forbids competing camera/driver applications, including GPU FDs.
    vals={'GPU_STAGE':'/run/'+GPU,'GPU_INNER_SHA':INNER_SHA,'SNAPSHOT':SNAP,'EXPECTED_FILES':{n:[len(b),sha(b)] for n,b in deploy.items()},'TEXT_FILES':{n:b for n,b in deploy.items() if n not in ('fimc-is.ko','snapshot.ko')}}
    s+='\n'+''.join(n+'='+repr(v)+'\n' for n,v in vals.items())+INSTALL;compile(s,'installer','exec');return s.encode()

# A fresh read-only result collection after the automatic service runs; no driver loads.
COLLECT=r'''
import hashlib,json,os,re,subprocess,sys,time,zipfile
from pathlib import Path as P
STAGE=P(__file__).resolve().parent
def need(v,s):
    if not v:raise RuntimeError(s)
def read(p):return P(p).read_text().strip()
def get():
    p=subprocess.run(['systemctl','show','e850-platform.service','-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus','-p','ConditionResult'],capture_output=True,text=True,timeout=10);need(p.returncode==0,'systemctl show failed');return dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
r={'boot':read('/proc/sys/kernel/random/boot_id'),'rc':1};raw=b''
try:
    need(os.geteuid()==0 and read('/proc/1/comm')=='systemd' and os.uname().release==REL and read('/proc/cmdline')==EXPECTED and r['boot']!=OLD_BOOT,'Wrong new boot')
    end=time.monotonic()+150
    while True:
        r['service']=get();print('SERVICE_STATE',json.dumps(r['service']),flush=True)
        if r['service'].get('ActiveState') in ('active','failed') or (r['service'].get('ActiveState')=='inactive' and r['service'].get('ConditionResult')=='no'):break
        need(time.monotonic()<end,'Service not completed; no retry/kill');time.sleep(2)
    need(r['service'].get('ActiveState')=='active' and r['service'].get('SubState')=='exited' and r['service'].get('Result')=='success' and r['service'].get('ExecMainStatus')=='0' and r['service'].get('ConditionResult')=='yes','Automatic service did not pass')
    p=P('/run/e850-platform-startup.log');need(p.is_file() and p.stat().st_size<1024*1024,'Service log absent/oversize');s=p.read_text(errors='replace');need('AUTONOMOUS_DRIVER_INIT_PASS;' in s,'Automatic initialization marker absent');need(re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)\s*$',s)==['e850_tmu_init_read']+ORDER,'Automatic module order differs')
    need(read('/sys/devices/system/cpu/online')=='0-7' and int(read('/proc/sys/kernel/tainted'))==12288,'CPU/taint differs')
    need(all((P('/sys/module')/n).is_dir() for n in ORDER),'Module missing')
    need(all(P(n).is_char_device() for n in ('/dev/fb0','/dev/mali0','/dev/video102','/dev/video214')),'Device node missing')
    need((P('/sys/bus/i2c/devices/7-0036/driver/module')).resolve(strict=True).name=='is_cis_ov5647','CIS binding missing')
    r['rc']=0
except (Exception,KeyboardInterrupt) as e:r['error']=str(e);print('STOP:',e,flush=True)
finally:
    # Preserve service evidence even if it stopped. No dmesg clear.
    with zipfile.ZipFile(STAGE/'result.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name in ('e850-platform-startup.log','e850-platform-startup.kmsg'):
            p=P('/run')/name
            if p.is_file() and p.stat().st_size<8*1024*1024:z.write(p,name)
        z.writestr('result.json',json.dumps(r,sort_keys=True))
    b=(STAGE/'result.zip').read_bytes();print('AUTONOMOUS_ARCHIVE',len(b),hashlib.sha256(b).hexdigest(),flush=True)
sys.exit(r['rc'])
'''

def run_code(e,q,r15,stage,src,mode='',timeout=120):
    r15.stage_runner(e,q,stage,src);cmd='python3 -I '+stage+'/resume-run.py'+(' '+mode if mode else '')+'; r=$?; echo AUTONOMOUS_RC=$r';need(len(cmd.encode())<3200,'Runtime command bound');return q(cmd,timeout)
def assert_rc(t,marker):
    need(re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',t)==['0'] and marker in t,'Target phase STOP; preserve current state')

def worker(result):
    need(os.geteuid()==0 and result.parent.resolve()==P.resolve() and result.name.startswith(PREFIX) and result.is_dir() and not result.is_symlink(),'Wrong UART worker')
    base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=context()
    with (result/'uart.log').open('xb') as a.LOG:
        a.host_guard();ctl.uart_guard(a,as_root=True);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d)
        q=lambda c,t=45:m.query(a,c,t);src=install_code(base,expected,deploy,required);t=run_code(e,q,r15,'/run/'+result.name+'-guard',src,'--guard');assert_rc(t,'AUTONOMOUS_INSTALL_IDENTITY_PASS')
        fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);prev=termios.tcgetattr(fd)
        try:
            fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
            b.reboot_code=lambda helper:ctl.reboot_code(m,helper,default,saved,'trial-debian');b.wait_reboot(a,fd);m.uart_gate(a,fd,saved);probe.fresh_boot(m,a,fd,saved,resume)
        finally:
            prev[2]&=~termios.HUPCL
            try:termios.tcsetattr(fd,termios.TCSANOW,prev);fcntl.ioctl(fd,termios.TIOCNXCL)
            finally:os.close(fd)
        a.note('VOLATILE_BOOT_RETURNED; service result pending')

def session(result,log):
    base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=context();a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);need(d.has(q('cat /proc/sys/kernel/random/boot_id'),base.BOOT),'Current boot differs')
    need(m.installed(a,kit['full'],sha(json.dumps(kit['delta'],sort_keys=True).encode())),'Installed boot kit differs')
    src=install_code(base,expected,deploy,required);collect=''.join(n+'='+repr(v)+'\n' for n,v in {'REL':base.REL,'EXPECTED':expected,'OLD_BOOT':base.BOOT,'ORDER':list(required[:-1])}.items())+COLLECT;compile(collect,'cold result collector','exec')
    (result/'deployment-manifest.json').write_text(json.dumps({n:[len(b),sha(b)] for n,b in deploy.items()},sort_keys=True,indent=2));a.note('INSTALL_SOURCE_AND_TRIAL_PROFILE_PASS; saved default unchanged')
    m.approve('Approve new /opt/e850-platform and /etc/systemd/system/e850-platform.service files, enable-only, and ONE orderly volatile CPU8 reboot. Confirm cooling, independent FTDI and actual recovery access if reboot fails, Minicom closed, no camera/GPU app. Existing boot files and saved environment unchanged.','INSTALL-AND-TRIAL')
    t=run_code(e,q,r15,'/run/'+result.name+'-install',src,'--install',180);assert_rc(t,'AUTONOMOUS_INSTALL_PASS');r20.uart_preflight(ctl,a);m.child(['sudo','-n','env','HOME='+str(Path.home()),'python3','-I',Path(__file__).resolve(),'--uart',result],log)
    stage='/run/'+result.name+'-collect';t=run_code(e,q,r15,stage,collect.encode(),timeout=240);rows=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',t);rc=re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',t);need(len(rows)==len(rc)==1,'No result archive marker');size,h=int(rows[0][0]),rows[0][1];need(0<size<=3*1024*1024,'Result exceeds transfer bound');p=result/'target-result.zip'
    with p.open('xb') as f:
        for off in range(0,size,e.CHUNK):n=min(e.CHUNK,size-off);f.write(e.chunk(q(e.cmd(e.GET,stage+'/result.zip',off,n),120),off,n))
    raw=p.read_bytes();need(sha(raw)==h,'Target archive SHA differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and 'result.json' in z.namelist(),'Result CRC');r=json.loads(z.read('result.json'));a.note('AUTONOMOUS_ACTUAL_RESULT '+json.dumps(r,sort_keys=True));need(r['rc']==int(rc[0])==0 and r['boot']!=base.BOOT,'Automatic init STOP; do not retry')
        k=z.read('e850-platform-startup.kmsg');seq=base.records(k);need(seq[0][0]==0,'Cold kmsg starts after zero');need(not any(re.search(base.FAULT,x.split(b';',1)[1].decode(errors='replace'),re.I) and not re.search(base.BENIGN,x.split(b';',1)[1].decode(errors='replace')) for _,x in seq),'Cold kernel fault')
    m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d);a.note('AUTONOMOUS_VOLATILE_DRIVER_INIT_PASS; no saved-default promotion, capture or independent POWER proof')

def main():
    if len(sys.argv)==3 and sys.argv[1]=='--uart':worker(Path(sys.argv[2]));return 0
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run only');result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as e:
            msg='STOP: '+str(e)+'; retain evidence, no retry/reset/unload/saveenv';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file():z.write(p,p.name)
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);sys.exit(1)

#!/usr/bin/env python3
"""Stage the already-built OV trial alongside the saved boot. Never reboot or enable it."""
import binascii, hashlib, io, json, os, re, shlex, subprocess, sys, tarfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-live-gpu-counters-20261212-193853-23bebd.zip'
PRIOR_SHA='6302508893ccfef022264b91b0031b276311f39d98cb587c13936edab58afa4c'
KMSG_SHA='02a26a69bfaee9bcd869082d82c959ef0aab7da4f98dfbeb274a92e0cbfac7f3'
SIZE=149564;LAST=1852
RELEASE='e850-release-inputs-20261212-174617-qnmawk55.zip'
RELEASE_SHA='64e9d42c05d612e4b7919615b500646d17bd30deabc92557a896c147e5ec79b4'
TAR='e850-stabilized-trial-20261212-151531-yl7p0y5k.tar.gz'
TAR_SHA='c9546a43dddbe50af6f085bc6511dc187e30a83ad29bf5ebea24960f8f5542f0'
OLD='e850-live-device-check.py';OLD_SHA='f82e77652361a8899154b84e66700d4e075d43393535b9bfdac747dc24c2ea7a'
CAM='e850-test-camera.py';CAM_SHA='c5e1f0f2453ed0bb8618b19a551649396cf4cffbb945157de4ce790af782cab8'
OV='profiles/ov5647/'
UNIT='candidate-unit/e850-residual-trial.service'
BOOTDIR='/boot/e850-residual-trial';OPTDIR='/opt/e850-residual-trial/ov5647'
NAMES={'boot-profile.json','startup-plan.json','startup.py','fimc-is.ko','snapshot.ko','camera.dtb','e850-residual-trial.service'}

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(b):return [len(b),sha(b)]
def checked(p,h,cap=128*1024*1024):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b
def load(p,h):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+repr(a[:100]));return s.replace(a,b,1)
def prior(raw):
    need(sha(raw)==PRIOR_SHA,'GPU result differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and len(z.namelist())==3 and set(z.namelist())=={'device-results.json','kernel.kmsg','session.log'},'GPU evidence inventory/CRC')
        k=z.read('kernel.kmsg');r=json.loads(z.read('device-results.json'))['gpu'];s=z.read('session.log').decode()
    need(ident(k)==[SIZE,KMSG_SHA] and [int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k)]==list(range(LAST+1)),'Prior log differs')
    need(r['status']=='GPU_TIMEINFO_IOCTL_PASS' and r['gpu_job']=='NOT_RUN' and r['context']=='SYSTEM_MONITOR_SUBMIT_DISABLED' and r['version']==[11,35] and r['timestamp_advances'] is True and 'LIVE_GPU_COUNTER_HOST_VERIFIED' in s,'Prior GPU success absent');return k

def profile(raw,record):
    need(sha(raw)==TAR_SHA,'Stabilized tar differs');need(sha(record)==RELEASE_SHA,'Release record differs')
    with zipfile.ZipFile(io.BytesIO(record)) as z:
        need(z.testzip() is None,'Release record CRC');saved=z.read('trial-profiles/manifest.json')
        text={n:z.read('trial-profiles/'+n) for n in (OV+'boot-profile.json',OV+'startup-plan.json',OV+'startup.py',UNIT)}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        ms=t.getmembers();names=[m.name for m in ms]
        need(len(ms)==len(set(names))==16 and all(m.isfile() and 0<m.size<32*1024*1024 and all(p not in ('','.','..') for p in m.name.split('/')) for m in ms) and sum(m.size for m in ms)<40*1024*1024,'Profile tar inventory')
        need(t.extractfile('manifest.json').read()==saved,'Archived profile manifest differs');mf=json.loads(saved);need(mf['kind']=='HOST_ONLY_NOT_FOR_INSTALL' and mf['runtime']=='NOT_RUN' and set(names)==set(mf['files'])|{'manifest.json'},'Profile manifest')
        for n,v in mf['files'].items():need(ident(t.extractfile(n).read())==v,'Member identity '+n)
        need(all(t.extractfile(n).read()==b for n,b in text.items()),'Profile text differs')
        files={n:t.extractfile(OV+n).read() for n in NAMES-{'e850-residual-trial.service'}};files['e850-residual-trial.service']=t.extractfile(UNIT).read()
    b=json.loads(files['boot-profile.json']);p=json.loads(files['startup-plan.json']);need(b['kind']=='VOLATILE_TRIAL_NOT_AUTHORIZED' and b['sensor']=='ov5647' and b['saved_environment']=='unchanged; no saveenv' and b['linux_args']==p['bootargs'],'Trial profile contract')
    need(p['bootargs'].split().count('systemd.mask=e850-platform.service')==1 and p['bootargs'].split().count('e850.residual_trial=ov5647')==1 and p['bootargs'].split().count('maxcpus=8')==1,'Trial selector differs')
    need(len(b['boot_files'])==3 and [v['target_path'] for v in b['boot_files']]==['/boot/Image-r3',BOOTDIR+'/ov5647.dtb','/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz'],'Boot paths differ')
    dt=b['boot_files'][1];need(ident(files['camera.dtb'])==[dt['bytes'],dt['sha256']] and f"{binascii.crc32(files['camera.dtb'])&0xffffffff:08x}"==dt['crc32'],'DTB identity differs')
    provider=[v for v in p['modules'] if v['name']=='fimc_is'];need(len(provider)==1 and provider[0]['path']=='fimc-is.ko' and provider[0]['local'] is True and ident(files['fimc-is.ko'])==[provider[0]['bytes'],provider[0]['sha256']],'Provider plan differs')
    need(len(p['modules'])==21 and any(v['name']=='is_cis_ov5647' for v in p['modules']) and not any(v['name']=='is_cis_s5krc1s' for v in p['modules']) and ident(files['snapshot.ko'])==[16712,p['snapshot_sha']],'OV plan differs')
    compile(files['startup.py'],'retained OV startup','exec');need(b'ConditionPathExists=/opt/e850-residual-trial/ov5647/authorized' in files['e850-residual-trial.service'],'Unit approval guard differs');return files,b

def bundle(path,files):
    need(set(files)==NAMES,'Unexpected staging files');mf={n:ident(b) for n,b in files.items()}
    with tarfile.open(path,'x:gz',format=tarfile.USTAR_FORMAT) as t:
        for n,b in {**files,'manifest.json':json.dumps(mf,sort_keys=True).encode()}.items():
            v=tarfile.TarInfo(n);v.size=len(b);v.mode=0o600;t.addfile(v,io.BytesIO(b))
    with tarfile.open(path,'r:gz') as t:need(len(t.getmembers())==len(mf)+1 and set(t.getnames())==set(mf)|{'manifest.json'} and all(t.extractfile(n).read()==b for n,b in files.items()) and json.load(t.extractfile('manifest.json'))==mf,'Bundle roundtrip')
    return mf

def receiver(cam,h,stage,expected,boot,mf):
    need(set(mf)==NAMES,'Unexpected receiver names')
    dummy={'fimc-is.ko':mf['fimc-is.ko'],'camera-run.py':mf['startup.py']}
    s=cam.receiver(h,stage,expected,boot,dummy)
    s=once(s,'MANIFEST='+repr(dummy)+'\n','MANIFEST='+repr(mf)+'\n')
    s=once(s,'len(names)==3 and set(names)==set(MANIFEST)', 'len(names)==len(MANIFEST)+1 and len(set(names))==len(names) and set(names)==set(MANIFEST)')
    s=once(s,"    need(not any(Path('/sys/module',n).exists() for n in ('fimc_is','is_cis_ov5647','is_cis_s5krc1s')),'Camera already loaded')", "    need(all(Path('/sys/module',n).is_dir() for n in ('fimc_is','is_cis_ov5647')) and not Path('/sys/module/is_cis_s5krc1s').exists(),'Existing OV provider state differs')\n    need(Path('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status').read_text().strip()=='suspended' and Path('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage').read_text().strip()=='0','Existing OV not idle')")
    # Existing receiver writes only the unique tmpfs stage, never opens a camera.
    compile(s,'OV side-by-side receiver','exec');return s

TARGET=r'''
def absents():
    for n in ('/boot','/opt'):
        p=P(n);need(p.is_dir() and p.resolve(strict=True)==p,'Unexpected destination parent '+n)
    for n in (BOOTDIR,str(P(OPTDIR).parent),'/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'):
        need(not os.path.lexists(n),'Trial path exists: '+n)
    for v in PROFILE['boot_files'][::2]:need(P(v['target_path']).resolve(strict=True)==P(v['target_path']) and ident(v['target_path'])==[v['bytes'],v['sha256']],'Shared boot file differs '+v['target_path'])
    need(shutil.disk_usage('/boot').free>32*1024*1024 and shutil.disk_usage('/opt').free>32*1024*1024,'Insufficient destination space')

def verify_staged(root):
    need(root.parent==P('/run') and root.is_dir() and root.resolve(strict=True)==root,'Unsafe transfer stage')
    for n,v in PAYLOAD.items():need(ident(root/n)==v,'Transferred identity differs '+n)

def install(root,mon):
    verify_staged(root);absents();state();mon.drain()
    b=P(BOOTDIR);o=P(OPTDIR);b.mkdir(mode=0o755);o.parent.mkdir(mode=0o755);o.mkdir(mode=0o700)
    placed={}
    for n,v in PAYLOAD.items():
        mon.drain();temps();dest=b/'ov5647.dtb' if n=='camera.dtb' else o/n
        need(dest.parent.resolve(strict=True)==dest.parent and not os.path.lexists(dest),'Unsafe destination '+str(dest))
        with os.fdopen(os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:
            with (root/n).open('rb') as s:shutil.copyfileobj(s,f)
            f.flush();os.fsync(f.fileno())
        need(ident(dest)==v,'Destination readback differs '+str(dest));placed[str(dest)]=v
    for p in (b,o,o.parent,b.parent,o.parent.parent):
        fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:os.fsync(fd)
        finally:os.close(fd)
    need(not os.path.lexists(o/'authorized') and not os.path.lexists('/etc/systemd/system/e850-residual-trial.service') and not os.path.lexists('/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'),'Unexpected activation')
    for v in PROFILE['boot_files']:need(ident(v['target_path'])==[v['bytes'],v['sha256']],'Boot path readback differs')
    state();mon.drain();print('OV_STAGE_READBACK '+json.dumps(placed,sort_keys=True),flush=True)

rc=1;mon=None
try:
    need(sys.argv[1:] in (['--check'],['--install']),'Explicit phase required');state();mon=Monitor();mon.drain();need(mon.last>=LIVE_LAST and hashlib.sha256(log.read_bytes()[:LIVE_SIZE]).hexdigest()==LIVE_SHA,'Last actual GPU kmsg prefix differs')
    if sys.argv[1]=='--check':absents();mon.drain();print('OV_SIDE_BY_SIDE_PREFLIGHT_PASS',flush=True)
    else:install(P(TRANSFER),mon);print('OV_SIDE_BY_SIDE_STAGED_NOT_ACTIVATED',flush=True)
    rc=0
except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True)
finally:
    if mon:mon.close()
    if log.is_file():print('LIVE_KMSG',log.stat().st_size,hashlib.sha256(log.read_bytes()).hexdigest(),flush=True)
sys.exit(rc)
'''

def target(old,promote,base,expected,mf,required,files,prof,transfer):
    s=promote.guard_source(base,expected,mf,required,old.BOOT,False).decode();anchor='\nstate()\nif AFTER:'
    need(s.count(anchor)==1 and s.endswith("backup();print('DEFAULT_GUARD_PASS',flush=True)\n"),'Prior guard boundary differs')
    s=s.split(anchor,1)[0]+'\n'+''.join(k+'='+repr(v)+'\n' for k,v in dict(BOOTDIR=BOOTDIR,OPTDIR=OPTDIR,PROFILE=prof,PAYLOAD={n:ident(b) for n,b in files.items()},TRANSFER=transfer,LIVE_LAST=LAST,LIVE_SIZE=SIZE,LIVE_SHA=KMSG_SHA).items())+TARGET
    compile(s,'guarded side-by-side staging','exec');return s.encode()

def session(result,log):
    prefix=prior(checked(P/PRIOR,PRIOR_SHA));files,prof=profile(checked(P/TAR,TAR_SHA),checked(P/RELEASE,RELEASE_SHA))
    old=load(P/OLD,OLD_SHA);cam=load(P/CAM,CAM_SHA);promote=load(P/old.PROMOTE,old.PROMOTE_SHA);ins,x,mf,new=promote.context()
    base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(prof['linux_args']==expected+' systemd.mask=e850-platform.service e850.residual_trial=ov5647','Trial not derived from actual saved args')
    a.LOG=log;q=lambda c,t=45:m.query(a,c,t);a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    promote.BOOT=old.BOOT;promote.LAST=old.LAST;promote.KMSG_SHA=old.START_SHA
    transfer='/run/'+result.name+'-files';code=target(old,promote,base,expected,mf,required,files,prof,transfer)
    path=P/(result.name+'-payload.tar.gz');manifest=bundle(path,files);h=m.load('e850-r2-install.py');original=(h.TARGET,h.REL,h.OLD)
    try:
        h.TARGET=receiver(cam,h,transfer,expected,old.BOOT,manifest);h.REL=base.REL;h.OLD=base.REL
        template=checked(P/'e850-install-bootfiles.ps1',h.TEMPLATE_SHA).decode('utf-8-sig');ps=h.ps_script(template,path,sum(v[0] for v in manifest.values()))
        ps=once(ps,'R2_INSTALL_PASS: new Image, initramfs and 144 matching modules verified; old boot files retained; no reboot/saveenv','OV_TMPFS_TRANSFER_PASS')
    finally:h.TARGET,h.REL,h.OLD=original
    def phase(mode,marker):
        stage='/run/'+result.name+mode;t=ins.run_code(e,q,r15,stage,code,mode,240)
        rows=re.findall(r'(?m)^LIVE_KMSG (\d+) ([0-9a-f]{64})\s*$',t)
        if len(rows)==1:
            raw=promote.read_file(e,q,stage+'/kernel.kmsg',result/(mode[2:]+'-kernel.kmsg'),int(rows[0][0]),rows[0][1]);need(raw.startswith(prefix),'GPU evidence prefix differs');base.records(raw)
        ins.assert_rc(t,marker);need(len(rows)==1,'Missing phase log');return t
    phase('--check','OV_SIDE_BY_SIDE_PREFLIGHT_PASS')
    m.approve('Approve ONLY staging the verified OV trial in NEW /boot/e850-residual-trial and /opt/e850-residual-trial/ov5647 paths. Confirm independent UART, cooling and idle system. No existing files changed, service enable, authorization, reboot, module load or activation. If safe recovery unavailable, do not approve.','STAGE-OV-TRIAL')
    psfile=result/'transfer.ps1';psfile.write_text(ps,encoding='utf-8-sig');win=subprocess.check_output(['wslpath','-w',str(psfile)],text=True).strip();p=subprocess.run([str(m.PS),'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',win],capture_output=True,timeout=600);raw=p.stdout+p.stderr;(result/'transfer.log').write_bytes(raw);t=raw.decode(errors='replace');a.note(t);need(p.returncode==0 and 'OV_TMPFS_TRANSFER_PASS' in t and 'STOP:' not in t,'Transfer incomplete; no retry')
    t=phase('--install','OV_SIDE_BY_SIDE_STAGED_NOT_ACTIVATED');rows=re.findall(r'(?m)^OV_STAGE_READBACK (.+)$',t);need(len(rows)==1,'Missing destination readback');r=json.loads(rows[0]);want={BOOTDIR+'/ov5647.dtb' if n=='camera.dtb' else OPTDIR+'/'+n:v for n,v in manifest.items()};need(r==want,'Destination identities differ');(result/'staged-manifest.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');a.note('OV_STAGE_HOST_VERIFIED; no reboot or module activation')

def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user, no arguments');result=P/('e850-stage-ov-trial-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve both paths; no retry, deletion, reset or unload';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file() and p.suffix in ('.log','.json','.kmsg'):z.write(p,p.name)
    with zipfile.ZipFile(out) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':sys.exit(main())

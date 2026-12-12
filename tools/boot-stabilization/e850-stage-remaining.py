#!/usr/bin/env python3
"""One bounded same-boot staging batch. DVS profile and inert peripheral candidates.
Never enable, authorize, load modules, install firmware, change USB role or reboot.
Reuse the actual successful OV receiver, monitor and current saved-profile guards.
"""
import binascii, hashlib, io, json, os, re, subprocess, sys, tarfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
STAGE_HELPER_SHA='06bd064f2fbbefc20507695006813fb61b677bf68fe7cc7c06ba63bf128f6266'
STAGE_ZIP='e850-stage-ov-trial-20261212-200227-c6eecf.zip'
STAGE_SHA='fafe8858b8f61f5de82f3a6f2d20506a9b1350f0abf4d787b5e7706357badc0d'
PREFIX_ID=[149784,'310cb19e3266bcfec9b422aa0e4e76f6a5d3a1a78c99f16ac87253fcdcc1ee8e']
LAST=1857
ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
DVS_NAMES={'boot-profile.json','startup-plan.json','startup.py','fimc-is.ko','is-cis-s5krc1s.ko','snapshot.ko','camera.dtb'}
BASE_REL=Path('soc-project/linux510-out-base')
PERIPHERALS={
 'smsc.ko':('r3-ethernet-pair-d6kr7cje/ethernet/smsc.ko',435128,'f7ad43d95a7aaaeb322b0d674facd94b3372beadf6f687046a9849a5d321ac06'),
 'smsc95xx.ko':('r3-ethernet-pair-d6kr7cje/ethernet/smsc95xx.ko',749160,'724cab4730f43c6de02e9b1b1dcec9d06bd3b32b477575e3c078a02a320909d2'),
 'wlbt-firmware-host-only.tar.gz':('r3-wlbt-firmware-3zdk8gm5/wlbt-firmware-host-only.tar.gz',None,'775450bb074237ac2577fee11a8a8143258d465a0b5ca5617e79ba273df56c7c'),
 'wlbt-bluez-lifecycle-host-only.tar.gz':('r3-wlbt-bluez-l00mkaz4/wlbt-bluez-lifecycle-host-only.tar.gz',None,'13e20c5ccd7f8fa9b0f19ae08926b68a5cbd4fc5b27466e22b2678697e6a11d0')}
BOOTDIR='/boot/e850-residual-trial'
OPTDIR='/opt/e850-residual-trial'
HOLD_NOTE=b'INERT CANDIDATES ONLY. No authorization for module/firmware installation, activation or USB role changes. DVS requires physical isolation and sensor swap. Preserve saved OV default.\n'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(b):return [len(b),sha(b)]
def checked(p,h,cap=64*1024*1024):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b
def load(p,h):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h,128*1024),str(p),'exec'),m.__dict__);return m

def prior(raw):
    need(sha(raw)==STAGE_SHA,'OV staging archive differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and len(z.namelist())==5 and len(set(z.namelist()))==5,'OV staging CRC/inventory')
        mf=json.loads(z.read('staged-manifest.json'));k=z.read('install-kernel.kmsg');old=z.read('check-kernel.kmsg');t=z.read('session.log').decode(errors='replace')
    need(ident(k)==PREFIX_ID and k.startswith(old) and [int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k)]==list(range(LAST+1)),'Prior log prefix differs')
    need('OV_STAGE_HOST_VERIFIED' in t and 'OV_SIDE_BY_SIDE_STAGED_NOT_ACTIVATED' in t,'Actual OV staging not verified')
    return mf,k

def profiles(s,raw,record,ovmf):
    # The prior helper validates all 16 archive members, including archived
    # OV text and exact manifest. Reuse it, but do not stage OV a second time.
    ov,oldprof=s.profile(raw,record)
    want={BOOTDIR+'/ov5647.dtb' if n=='camera.dtb' else OPTDIR+'/ov5647/'+n:ident(b) for n,b in ov.items()}
    need(want==ovmf,'Actual staged OV manifest differs')
    prefix='profiles/dvs/'
    with zipfile.ZipFile(io.BytesIO(record)) as z:
        manifest=json.loads(z.read('trial-profiles/manifest.json'))['files']
        texts={n:z.read('trial-profiles/'+prefix+n) for n in ('boot-profile.json','startup-plan.json','startup.py')}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        names={x[len(prefix):] for x in t.getnames() if x.startswith(prefix)};need(names==DVS_NAMES,'DVS profile inventory')
        f={n:t.extractfile(prefix+n).read() for n in names}
    need(all(ident(b)==manifest[prefix+n] for n,b in f.items()) and all(f[n]==b for n,b in texts.items()),'DVS archived identities differ')
    b=json.loads(f['boot-profile.json']);p=json.loads(f['startup-plan.json'])
    need(b['sensor']=='dvs' and b['kind']=='VOLATILE_TRIAL_NOT_AUTHORIZED' and b['saved_environment']=='unchanged; no saveenv' and b['activation']=='manual only after full physical power isolation and sensor swap','DVS activation contract')
    need(b['linux_args']==p['bootargs']==oldprof['linux_args'].removesuffix('ov5647')+'dvs' and b['uboot_args']==oldprof['uboot_args'].removesuffix('ov5647')+'dvs','DVS selector differs')
    need(len(b['boot_files'])==3 and b['boot_files'][::2]==oldprof['boot_files'][::2] and b['boot_files'][1]['target_path']==BOOTDIR+'/dvs.dtb','DVS boot paths differ')
    dt=b['boot_files'][1];need(ident(f['camera.dtb'])==[dt['bytes'],dt['sha256']] and f"{binascii.crc32(f['camera.dtb'])&0xffffffff:08x}"==dt['crc32'],'DVS DT identity differs')
    modules={v['name']:v for v in p['modules']};need(len(modules)==len(p['modules'])==21 and 'is_cis_ov5647' not in modules,'DVS module order differs')
    for name,file in [('fimc_is','fimc-is.ko'),('is_cis_s5krc1s','is-cis-s5krc1s.ko')]:
        v=modules[name];need(v['local'] is True and v['path']==file and ident(f[file])==[v['bytes'],v['sha256']],'DVS module identity '+name)
    need(ident(f['snapshot.ko'])==[16712,p['snapshot_sha']],'DVS snapshot differs')
    compile(f['startup.py'],'retained DVS startup','exec');need(b'E850-APPROVED-RESIDUAL-DVS-TRIAL' in f['startup.py'] and b'RESIDUAL_DVS_PREFLIGHT_PASS' in f['startup.py'],'DVS startup safety anchor differs')
    return f,b

def collect_peripherals(home):
    out={};blocked={}
    for name,(rel,size,h) in PERIPHERALS.items():
        try:
            b=checked(home/BASE_REL/rel,h,24*1024*1024);need(size is None or len(b)==size,'Size differs '+name);out[name]=b
        except (OSError,RuntimeError) as ex:blocked[name]=str(ex)
    # Ethernet is one dependency pair; never stage just one half.
    if ('smsc.ko' in out)!=('smsc95xx.ko' in out):
        for name in ('smsc.ko','smsc95xx.ko'):
            if name in out:out.pop(name);blocked[name]='Ethernet pair incomplete'
    return out,blocked

def destinations(files):
    need(DVS_NAMES<=set(files) and set(files)<=DVS_NAMES|set(PERIPHERALS)|{'NOT-AUTHORIZED.txt'},'Unexpected staging files')
    need(('smsc.ko' in files)==('smsc95xx.ko' in files),'Ethernet pair incomplete')
    return {n:BOOTDIR+'/dvs.dtb' if n=='camera.dtb' else OPTDIR+'/dvs/'+n if n in DVS_NAMES else OPTDIR+'/peripheral-candidates/'+n for n in files}

TARGET=r'''
def envcheck():
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'Boot1 identity/RO differs')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:b=f.read(131072)
    need(len(b)==131072 and hashlib.sha256(b).hexdigest()==ENV_SHA,'Saved environment differs')
def unchanged():
    for n in (BOOTDIR,OPTDIR,'/boot','/opt'):
        p=P(n);need(p.is_dir() and p.resolve(strict=True)==p,'Unsafe destination parent '+n)
    for n,v in OLD_OV.items():need(P(n).resolve(strict=True)==P(n) and ident(n)==v,'Preserved OV identity differs '+n)
    for v in PROFILE['boot_files'][::2]:need(P(v['target_path']).resolve(strict=True)==P(v['target_path']) and ident(v['target_path'])==[v['bytes'],v['sha256']],'Shared boot differs')
    for n in (OPTDIR+'/ov5647/authorized',OPTDIR+'/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'):
        need(not os.path.lexists(n),'Unexpected authorization/service '+n)
    envcheck()
def absent():
    unchanged()
    for n in (OPTDIR+'/dvs',OPTDIR+'/peripheral-candidates',BOOTDIR+'/dvs.dtb'):
        need(not os.path.lexists(n),'Existing destination; do not overwrite '+n)
    need(shutil.disk_usage('/opt').free>sum(v[0] for v in PAYLOAD.values())+64*1024*1024 and shutil.disk_usage('/boot').free>32*1024*1024,'Insufficient disk space')
def syncdir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
def install(mon):
    root=P(TRANSFER);need(root.parent==P('/run') and root.is_dir() and root.resolve(strict=True)==root,'Unsafe tmpfs stage')
    for n,v in PAYLOAD.items():need((root/n).resolve(strict=True)==root/n and ident(root/n)==v,'Transfer identity differs '+n)
    absent();state();mon.drain();P(OPTDIR+'/dvs').mkdir(mode=0o700);P(OPTDIR+'/peripheral-candidates').mkdir(mode=0o700)
    for n,v in PAYLOAD.items():
        mon.drain();temps();dest=P(DEST[n]);need(dest.parent.resolve(strict=True)==dest.parent and not os.path.lexists(dest),'Unsafe destination '+str(dest))
        with os.fdopen(os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:
            with (root/n).open('rb') as src:shutil.copyfileobj(src,f,1024*1024)
            f.flush();os.fsync(f.fileno())
        need(ident(dest)==v,'Destination readback differs '+str(dest));syncdir(dest.parent)
    syncdir(P(OPTDIR));unchanged();state();mon.drain()
    placed={n:ident(n) for n in DEST.values()};need(placed=={DEST[n]:v for n,v in PAYLOAD.items()},'Final destination readback differs')
    print('REMAINING_STAGE_READBACK '+json.dumps(placed,sort_keys=True),flush=True)
rc=1;mon=None
try:
    need(sys.argv[1:] in (['--check'],['--install']),'Explicit phase required');state();mon=Monitor();mon.drain();need(mon.last>=LIVE_LAST and hashlib.sha256(log.read_bytes()[:LIVE_SIZE]).hexdigest()==LIVE_SHA,'Last actual OV staging kmsg prefix differs')
    if sys.argv[1]=='--check':absent();mon.drain();print('REMAINING_STAGE_PREFLIGHT_PASS',flush=True)
    else:install(mon);print('REMAINING_STAGED_NOT_ACTIVATED',flush=True)
    rc=0
except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True)
finally:
    if mon:mon.close()
    if log.is_file():print('LIVE_KMSG',log.stat().st_size,hashlib.sha256(log.read_bytes()).hexdigest(),flush=True)
sys.exit(rc)
'''

def target(s,old,promote,base,expected,mf,required,files,prof,transfer,ovmf):
    src=promote.guard_source(base,expected,mf,required,old.BOOT,False).decode();anchor='\nstate()\nif AFTER:'
    need(src.count(anchor)==1 and src.endswith("backup();print('DEFAULT_GUARD_PASS',flush=True)\n"),'Prior guard boundary differs')
    const=dict(BOOTDIR=BOOTDIR,OPTDIR=OPTDIR,PROFILE=prof,PAYLOAD={n:ident(b) for n,b in files.items()},DEST=destinations(files),OLD_OV=ovmf,TRANSFER=transfer,LIVE_LAST=LAST,LIVE_SIZE=PREFIX_ID[0],LIVE_SHA=PREFIX_ID[1],ENV_SHA=ENV_SHA)
    src=src.split(anchor,1)[0]+'\n'+''.join(k+'='+repr(v)+'\n' for k,v in const.items())+TARGET
    compile(src,'remaining side-by-side stage','exec');return src.encode()

def session(result,log):
    s=load(P/'e850-stage-ov-trial.py',STAGE_HELPER_SHA);ovmf,prefix=prior(checked(P/STAGE_ZIP,STAGE_SHA))
    files,prof=profiles(s,checked(P/s.TAR,s.TAR_SHA),checked(P/s.RELEASE,s.RELEASE_SHA),ovmf)
    optional,blocked=collect_peripherals(Path.home());files.update(optional);files['NOT-AUTHORIZED.txt']=HOLD_NOTE
    need(sum(len(b) for b in files.values())<=32*1024*1024,'Combined raw candidate exceeds bounded transfer; preserve host inputs')
    (result/'candidate-status.json').write_text(json.dumps({'planned':destinations(files),'blocked':blocked,'activation':'HOLD'},sort_keys=True,indent=2)+'\n')
    old=s.load(P/s.OLD,s.OLD_SHA);cam=s.load(P/s.CAM,s.CAM_SHA);promote=s.load(P/old.PROMOTE,old.PROMOTE_SHA);ins,x,mf,new=promote.context()
    base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(prof['linux_args']==expected+' systemd.mask=e850-platform.service e850.residual_trial=dvs','DVS profile not derived from actual saved args')
    a.LOG=log;q=lambda c,t=45:m.query(a,c,t);a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    promote.BOOT=old.BOOT;promote.LAST=old.LAST;promote.KMSG_SHA=old.START_SHA
    transfer='/run/'+result.name+'-files';code=target(s,old,promote,base,expected,mf,required,files,prof,transfer,ovmf)
    path=P/(result.name+'-payload.tar.gz');h=m.load('e850-r2-install.py');original=(h.TARGET,h.REL,h.OLD);names=s.NAMES
    try:
        s.NAMES=set(files);manifest=s.bundle(path,files);need(path.stat().st_size<=16*1024*1024 and len(json.dumps(manifest,sort_keys=True).encode())<4096,'Transport/manifest bound')
        h.TARGET=s.receiver(cam,h,transfer,expected,old.BOOT,manifest);h.REL=base.REL;h.OLD=base.REL
        template=checked(P/'e850-install-bootfiles.ps1',h.TEMPLATE_SHA).decode('utf-8-sig');ps=h.ps_script(template,path,sum(v[0] for v in manifest.values()))
        ps=s.once(ps,'R2_INSTALL_PASS: new Image, initramfs and 144 matching modules verified; old boot files retained; no reboot/saveenv','REMAINING_TMPFS_TRANSFER_PASS')
    finally:h.TARGET,h.REL,h.OLD=original;s.NAMES=names
    a.note('REMAINING_CANDIDATE_IDENTITIES_PASS '+json.dumps(manifest,sort_keys=True));a.note('INDEPENDENT_HOST_BLOCKERS '+json.dumps(blocked,sort_keys=True))
    def phase(mode,marker):
        stage='/run/'+result.name+mode;t=ins.run_code(e,q,r15,stage,code,mode,240)
        rows=re.findall(r'(?m)^LIVE_KMSG (\d+) ([0-9a-f]{64})\s*$',t)
        if len(rows)==1:
            raw=promote.read_file(e,q,stage+'/kernel.kmsg',result/(mode[2:]+'-kernel.kmsg'),int(rows[0][0]),rows[0][1]);need(raw.startswith(prefix),'Previous staging kmsg prefix differs');base.records(raw)
        ins.assert_rc(t,marker);need(len(rows)==1,'Missing phase log');return t
    phase('--check','REMAINING_STAGE_PREFLIGHT_PASS')
    m.approve('Approve ONLY copying the DVS profile and listed INERT peripheral candidates to NEW paths under /boot/e850-residual-trial and /opt/e850-residual-trial. Confirm UART/ACM, cooling, idle system and ability to stop safely. No firmware installation, module load, USB role change, sensor swap, boot selection, saveenv or reboot. Do not approve on I/O error or unsafe state.','STAGE-REMAINING')
    psfile=result/'transfer.ps1';psfile.write_text(ps,encoding='utf-8-sig');win=subprocess.check_output(['wslpath','-w',str(psfile)],text=True).strip();p=subprocess.run([str(m.PS),'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',win],capture_output=True,timeout=900);raw=p.stdout+p.stderr;(result/'transfer.log').write_bytes(raw);t=raw.decode(errors='replace');a.note(t);need(p.returncode==0 and 'REMAINING_TMPFS_TRANSFER_PASS' in t and 'STOP:' not in t,'Transfer incomplete; no retry')
    t=phase('--install','REMAINING_STAGED_NOT_ACTIVATED');rows=re.findall(r'(?m)^REMAINING_STAGE_READBACK (.+)$',t);need(len(rows)==1,'Missing readback');r=json.loads(rows[0]);want={destinations(files)[n]:v for n,v in manifest.items()};need(r==want,'Readback identities differ');(result/'staged-manifest.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');a.note('REMAINING_STAGE_HOST_VERIFIED; activation and boot unchanged')

def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user, no arguments');result=P/('e850-stage-remaining-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve all paths; no retry, deletion, reset or unload';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file() and p.suffix in ('.log','.json','.kmsg'):z.write(p,p.name)
    with zipfile.ZipFile(out) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':sys.exit(main())

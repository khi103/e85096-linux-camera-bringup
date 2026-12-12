#!/usr/bin/env python3
"""Apply the reviewed Linux Mali candidate to a NEW private runtime directory.
No global library replacement, loader invocation, GPU job, module or boot change.
One approved same-boot binary transfer; no retry after partial installation.
"""
import hashlib, io, json, os, re, subprocess, sys, tarfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
EVID='e850-gpu-linux-package-20261212-232710-a9ddc2.zip'
EVID_SHA='3f2f29860500cc00f8e6d9e3ae10e55d28fff13bdd6163eb1f2fe6412e2a5e88'
PACKAGE='BXODROIDN2PL-r38p0-01eac0.tar'
PACKAGE_ID=[13957120,'c41b6aec84a583d660ad84cbaad6080ea7b1ca687c5eec03e7fab874a2705186']
MD5='c74441c877495dfb92d9af786b75d2f0'
PRE='3cc48cd0f2dd229abc312dafcf89647ac4e34d9388a742214062181d9a80aac7'
STAGE='06bd064f2fbbefc20507695006813fb61b677bf68fe7cc7c06ba63bf128f6266'
DEST='/opt/e850-gpu-r38p0'
MEMBER='mali-runtime.tar'
LABEL='./mali.tar.xz!lib/aarch64-linux-gnu/'
FILES={'libEGL.so.1.4.0','libGLESv1_CM.so.1.1.0','libGLESv2.so.2.1.0','libOpenCL.so.2.1.0','libmali.so.0.38.0'}
LINKS={'libEGL.so':'libEGL.so.1','libEGL.so.1':'libEGL.so.1.4.0','libGLESv1_CM.so':'libGLESv1_CM.so.1','libGLESv1_CM.so.1':'libGLESv1_CM.so.1.1.0','libGLESv2.so':'libGLESv2.so.2','libGLESv2.so.2':'libGLESv2.so.2.1.0','libOpenCL.so':'libOpenCL.so.2','libOpenCL.so.2':'libOpenCL.so.2.1.0','libmali.so':'libmali.so.0','libmali.so.0':'libmali.so.0.38.0'}

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def bid(b):return [len(b),sha(b)]
def checked(p,h,cap):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b
def load(p,h):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h,128*1024),str(p),'exec'),m.__dict__);return m

def actual(raw):
    need(sha(raw)==EVID_SHA,'GPU package review archive differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and sorted(z.namelist())==['gpu-linux-package.json','session.log'],'GPU review CRC/inventory');r=json.loads(z.read('gpu-linux-package.json'));log=z.read('session.log').decode()
    need(log.splitlines()==['GPU_LINUX_PACKAGE_REVIEW_COMPLETE; no install, execution or board I/O; candidate count=5'],'GPU review marker differs')
    need([r['bytes'],r['sha256']]==PACKAGE_ID and r['md5']==MD5 and r['package']==PACKAGE and r['status']=='ELF_METADATA_ONLY' and r['installation']=='HOLD' and r['actual_gpu_job']=='NOT_RUN','Package review differs')
    need(set(r['candidates'])=={LABEL+n for n in FILES} and len(r['links'])==len(LINKS) and {v['path']:v['target'] for v in r['links']}=={LABEL+n:v for n,v in LINKS.items()} and not r['nested_unreviewed'],'Reviewed library graph differs')
    rows={n:r['candidates'][LABEL+n] for n in FILES}
    need(all(v['arm64'] is True and v['status']=='NATIVE_GLIBC_CANDIDATE_ONLY' and 'libc.so.6' in v['needed'] for v in rows.values()),'Reviewed ELF classification differs')
    return {n:[v['bytes'],v['sha256']] for n,v in rows.items()},sorted({d for v in rows.values() for d in v['needed']}-set(LINKS)),rows

# Use exactly the same bounded archive reader in host and target. No extractall,
# no external archive paths or executable scripts, no source symlink following.
COMMON=r'''
import io,tarfile

def select_libraries(raw,want,links):
    def members(t):
        seen=set();out={};total=0
        for m in t:
            p=P(m.name);n=str(p)
            need(not p.is_absolute() and '..' not in p.parts and n not in seen and len(seen)<4096,'Unsafe/duplicate tar member '+m.name);seen.add(n)
            need(m.isdir() or m.isfile() or m.issym() or m.islnk(),'Unsupported tar member '+m.name)
            if m.isfile():
                total+=m.size;need(0<=m.size<=64*1024*1024 and total<=256*1024*1024,'Tar size bound')
            out[n]=m
        return out
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as t:
        m=members(t).get('mali.tar.xz');need(m is not None and m.isfile() and 0<m.size<=16*1024*1024,'Expected nested Mali tar absent')
        nested=t.extractfile(m).read();need(len(nested)==m.size,'Short nested tar')
    prefix='lib/aarch64-linux-gnu/';out={}
    with tarfile.open(fileobj=io.BytesIO(nested),mode='r:xz') as t:
        ms=members(t)
        for n,v in want.items():
            m=ms.get(prefix+n);need(m is not None and m.isfile() and m.size==v[0],'Library member differs '+n);b=t.extractfile(m).read();need(len(b)==v[0] and hashlib.sha256(b).hexdigest()==v[1] and b[:4]==b'\x7fELF','Library bytes differ '+n);out[n]=b
        for n,v in links.items():
            m=ms.get(prefix+n);need(m is not None and m.issym() and m.linkname==v,'Reviewed symlink differs '+n)
    return out
'''

def select(raw,want,links):
    ns=dict(P=Path,need=need,hashlib=hashlib);exec(compile(COMMON,'archive reader','exec'),ns);return ns['select_libraries'](raw,want,links)

def receiver(s,cam,h,stage,expected,boot,mf):
    need(set(mf)=={MEMBER},'GPU transfer manifest')
    # Reuse exact successful OV receiver modifications. Supply the old dummy
    # keys only to its generator, then substitute the one REAL manifest.
    dummy={'fimc-is.ko':mf[MEMBER],'startup.py':mf[MEMBER]}
    names=s.NAMES
    try:s.NAMES=set(dummy);src=s.receiver(cam,h,stage,expected,boot,dummy)
    finally:s.NAMES=names
    src=s.once(src,'MANIFEST='+repr(dummy)+'\n','MANIFEST='+repr(mf)+'\n')
    compile(src,'GPU tmpfs receiver','exec');return src

TARGET=r'''
def unchanged():
    for n,v in STAGED.items():need(P(n).resolve(strict=True)==P(n) and ident(n)==v,'Previously staged file changed '+n)
    for f in BOOT_FILES:need(ident(f['target_path'])==[f['bytes'],f['sha256']],'Boot file changed')
    for n in ('/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'):
        need(not os.path.lexists(n),'Unexpected authorization/unit '+n)
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'Saved env device guard')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:b=f.read(131072)
    need(len(b)==131072 and hashlib.sha256(b).hexdigest()==ENV_SHA,'Saved environment changed')
def absent():
    need(P('/opt').is_dir() and P('/opt').resolve(strict=True)==P('/opt') and not os.path.lexists(DEST),'GPU directory exists/unsafe; no overwrite')
    need(shutil.disk_usage('/opt').free>sum(v[0] for v in LIBS.values())+64*1024*1024,'Insufficient disk space')
    m=re.search(r'(?m)^MemAvailable:\s+(\d+) kB$',read('/proc/meminfo'));need(m and int(m[1])>=256*1024,'Insufficient memory for bounded extraction')
def syncdir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
def place(data,mon):
    need(set(data)==set(LIBS),'Unexpected library inventory');absent();d=P(DEST);d.mkdir(mode=0o700)
    for n,b in sorted(data.items()):
        mon.drain();temps();need(re.fullmatch(r'lib[A-Za-z0-9_.]+',n) and ident_bytes(b)==LIBS[n],'Library identity '+n)
        with os.fdopen(os.open(d/n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
        need(ident(d/n)==LIBS[n],'Library readback differs '+n)
    for n,v in sorted(LINKS.items()):
        need(re.fullmatch(r'lib[A-Za-z0-9_.]+',n) and re.fullmatch(r'lib[A-Za-z0-9_.]+',v) and not os.path.lexists(d/n),'Unexpected link');(d/n).symlink_to(v)
    need({p.name for p in d.iterdir()}==set(LIBS)|set(LINKS),'Installed inventory differs')
    for n,v in LINKS.items():need((d/n).is_symlink() and os.readlink(d/n)==v and (d/n).resolve(strict=True).parent==d and (d/n).resolve().name in LIBS,'Link resolution differs '+n)
    syncdir(d);syncdir(d.parent)
def ident_bytes(b):return [len(b),hashlib.sha256(b).hexdigest()]
def deps():
    # Inventory direct library names in cache only. Do not invoke the candidate,
    # ldd, dynamic loader, ldconfig updates, or claim symbol resolution.
    tool=shutil.which('getconf');glibc='UNKNOWN'
    if tool:
        r=subprocess.run([tool,'GNU_LIBC_VERSION'],capture_output=True,text=True,timeout=10);glibc=r.stdout.strip() if r.returncode==0 else 'UNKNOWN'
    exe=shutil.which('ldconfig') or '/sbin/ldconfig'
    if P(exe).is_file():
        p=subprocess.run([exe,'-p'],capture_output=True,text=True,timeout=10)
        if p.returncode==0 and len(p.stdout)<2*1024*1024:
            found={n:sorted(set(re.findall(r'(?m)^\s*'+re.escape(n)+r'\s+\([^\n]+\)\s+=>\s+(\S+)$',p.stdout))) for n in NEEDED};found={n:[x for x in paths if P(x).is_file()] for n,paths in found.items()}
            return {'glibc':glibc,'cache_candidates':found,'missing_direct_names':[n for n,v in found.items() if not v],'symbol_resolution':'NOT_RUN','gpu_job':'NOT_RUN'}
    return {'glibc':glibc,'cache_candidates':{},'missing_direct_names':'UNKNOWN','symbol_resolution':'NOT_RUN','gpu_job':'NOT_RUN'}
rc=1;mon=None
try:
    need(sys.argv[1:] in (['--check'],['--install']),'Explicit phase required');state();mon=Monitor();mon.drain();need(mon.last>=1866 and hashlib.sha256(log.read_bytes()[:PREFIX_ID[0]]).hexdigest()==PREFIX_ID[1],'Latest actual staging prefix differs');unchanged();absent();mon.drain()
    if sys.argv[1]=='--check':print('GPU_PRIVATE_STAGE_PREFLIGHT_PASS',flush=True)
    else:
        p=P(TRANSFER)/MEMBER;need(p.resolve(strict=True)==p and ident(p)==PACKAGE_ID,'Transferred package identity differs');data=select_libraries(p.read_bytes(),LIBS,LINKS);mon.drain();state();unchanged();place(data,mon);del data
        mon.drain();state();unchanged();mon.drain();print('GPU_PRIVATE_READBACK '+json.dumps({'files':{n:ident(P(DEST)/n) for n in LIBS},'links':{n:os.readlink(P(DEST)/n) for n in LINKS}},sort_keys=True),flush=True)
        print('GPU_DIRECT_DEPENDENCIES '+json.dumps(deps(),sort_keys=True),flush=True);state();mon.drain();print('GPU_PRIVATE_RUNTIME_STAGED_NOT_EXECUTED',flush=True)
    rc=0
except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True)
finally:
    if mon:mon.close()
    if log.is_file():print('LIVE_KMSG',log.stat().st_size,hashlib.sha256(log.read_bytes()).hexdigest(),flush=True)
sys.exit(rc)
'''

def target(promote,base,expected,mf,required,boot,staged,prof,k,want,needed,transfer):
    src=promote.guard_source(base,expected,mf,required,boot,False).decode();anchor='\nstate()\nif AFTER:';need(src.count(anchor)==1,'Prior guard boundary differs');src=src.split(anchor,1)[0]+'\n'
    vals=dict(STAGED=staged,BOOT_FILES=prof['boot_files'],PREFIX_ID=bid(k),ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e',DEST=DEST,LIBS=want,LINKS=LINKS,NEEDED=needed,TRANSFER=transfer,MEMBER=MEMBER,PACKAGE_ID=PACKAGE_ID)
    src+=''.join(n+'='+repr(v)+'\n' for n,v in vals.items())+COMMON+TARGET;compile(src,'GPU private staging target','exec');return src.encode()

def session(result,log):
    want,needed,rows=actual(checked(P/EVID,EVID_SHA,65536));raw=checked(P/PACKAGE,PACKAGE_ID[1],16*1024*1024);need(bid(raw)==PACKAGE_ID and hashlib.md5(raw).hexdigest()==MD5,'Exact official package differs');select(raw,want,LINKS)
    f=load(P/'e850-functional-preflight.py',PRE);z,promote,ins,x,mf,new,env=f.context();t,r,cold,prep,integration,r15,prof,plan,staged,packet,k=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    s=load(P/'e850-stage-ov-trial.py',STAGE);cam=s.load(P/s.CAM,s.CAM_SHA)
    transfer='/run/'+result.name+'-files';code=target(promote,base,expected,mf,required,cold.BOOT,staged,prof,k,want,needed,transfer)
    # The previous 16 MiB compressed transfer bound remains unchanged.
    path=P/(result.name+'-payload.tar.gz');names=s.NAMES
    try:s.NAMES={MEMBER};manifest=s.bundle(path,{MEMBER:raw})
    finally:s.NAMES=names
    need(path.stat().st_size<=16*1024*1024,'Compressed transfer exceeds proven bound')
    h=m.load('e850-r2-install.py');original=(h.TARGET,h.REL,h.OLD)
    try:
        h.TARGET=receiver(s,cam,h,transfer,expected,cold.BOOT,manifest);h.REL=base.REL;h.OLD=base.REL
        template=checked(P/'e850-install-bootfiles.ps1',h.TEMPLATE_SHA,256*1024).decode('utf-8-sig');ps=h.ps_script(template,path,len(raw));ps=s.once(ps,'R2_INSTALL_PASS: new Image, initramfs and 144 matching modules verified; old boot files retained; no reboot/saveenv','GPU_TMPFS_TRANSFER_PASS')
    finally:h.TARGET,h.REL,h.OLD=original
    a.LOG=log;q=lambda c,timeout=45:m.query(a,c,timeout);a.host_guard();r20.uart_preflight(ctl,a);need(f.native(m,a,d,expected)==cold.BOOT,'Saved boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    def phase(mode,marker):
        stage='/run/'+result.name+mode;out=ins.run_code(e,q,rr,stage,code,mode,300)
        matches=re.findall(r'(?m)^LIVE_KMSG (\d+) ([0-9a-f]{64})\s*$',out)
        if len(matches)==1:
            got=promote.read_file(e,q,stage+'/kernel.kmsg',result/(mode[2:]+'-kernel.kmsg'),int(matches[0][0]),matches[0][1]);need(got.startswith(k),'Previous log prefix differs');base.records(got)
        ins.assert_rc(out,marker);need(len(matches)==1 and out.splitlines().count(marker)==1,'Missing exact phase/log marker');return out
    phase('--check','GPU_PRIVATE_STAGE_PREFLIGHT_PASS')
    m.approve('Approve ONLY writing five verified GPU libraries and ten private symlinks into NEW '+DEST+' on eMMC. Existing boot/system libraries unchanged. No library execution, ldconfig update, driver load, GPU job or reboot. Confirm cooling, idle board and stable ACM/UART.','STAGE-GPU-RUNTIME')
    psfile=result/'transfer.ps1';psfile.write_text(ps,encoding='utf-8-sig');win=subprocess.check_output(['wslpath','-w',str(psfile)],text=True).strip();p=subprocess.run([str(m.PS),'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',win],capture_output=True,timeout=900);out=p.stdout+p.stderr;(result/'transfer.log').write_bytes(out);text=out.decode(errors='replace');a.note(text);need(p.returncode==0 and 'GPU_TMPFS_TRANSFER_PASS' in text and 'STOP:' not in text,'Transfer incomplete; no retry')
    out=phase('--install','GPU_PRIVATE_RUNTIME_STAGED_NOT_EXECUTED');a1=re.findall(r'(?m)^GPU_PRIVATE_READBACK (.+)$',out);a2=re.findall(r'(?m)^GPU_DIRECT_DEPENDENCIES (.+)$',out);need(len(a1)==len(a2)==1 and json.loads(a1[0])=={'files':want,'links':LINKS},'Private runtime readback differs');(result/'gpu-stage.json').write_text(json.dumps({'destination':DEST,'files':want,'links':LINKS,'dependencies':json.loads(a2[0]),'job':'NOT_RUN'},sort_keys=True,indent=2)+'\n');a.note('GPU_PRIVATE_STAGE_HOST_VERIFIED; no GPU job')

def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user, no arguments');result=P/('e850-stage-gpu-runtime-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve paths; no retry or reset';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file() and p.suffix in ('.log','.json','.kmsg'):z.write(p,p.name)
    with zipfile.ZipFile(out) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':sys.exit(main())

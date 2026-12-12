#!/usr/bin/env python3
"""Supply only the missing native libdrm ELF in a separate private path.
No package installation, candidate library execution, GPU ioctl/job or reboot.
Reuse the actual same-boot staging transfer and safety checks.
"""
import hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, time, types, urllib.request, zipfile, tempfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-stage-gpu-runtime-20261212-233917-2b86f9.zip'
PRIOR_SHA='0f5e34f7960a3e217695cbcc11cabcb13033bbaf268191de6b387db3aab93fcc'
KMSG_SHA='f298d8a36e86a2105cd5a6ada6ccf6801bacad7d8a7b83c55b98348a26480926'
LAST=1884
PREV='e850-stage-gpu-runtime.py'; PREV_SHA='7cf743dfe45f073871547538a68f6d9cbe5e6dd25c09c393b0f1dcc2ecae6913'
DEB='libdrm2_2.4.114-1+b1_arm64.deb'
URL='https://deb.debian.org/debian/pool/main/libd/libdrm/'+DEB
DEB_ID=[36744,'f5f15a46d02cf5d9fa52d4f1c54b8cf80c398711ad771a9938b12399b8d8090c']
DRM='libdrm.so.2.4.0'; LINK='libdrm.so.2'; DEST='/opt/e850-gpu-r38p0-deps'

def need(v,m):
    if not v:raise RuntimeError(m)
def ident(b):return [len(b),hashlib.sha256(b).hexdigest()]
def checked(p,h,cap):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(ident(b)[1]==h,'Identity differs '+str(p));return b
def load(p,h):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h,128*1024),str(p),'exec'),m.__dict__);return m
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+a[:80]);return s.replace(a,b,1)

def records(b):
    rows=[int(x.split(b',',2)[1]) for x in b.splitlines() if re.match(rb'^\d+,\d+,\d+,',x)]
    need(rows and rows==list(range(rows[-1]+1)),'Kernel log sequence gap');return rows

def previous(raw,prev,want,needed):
    need(ident(raw)==[251063,PRIOR_SHA],'Prior actual GPU stage archive differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and sorted(z.namelist())==['check-kernel.kmsg','gpu-stage.json','install-kernel.kmsg','session.log','transfer.log'],'Prior GPU stage ZIP inventory/CRC')
        r=json.loads(z.read('gpu-stage.json'));a=z.read('check-kernel.kmsg');k=z.read('install-kernel.kmsg');t=z.read('session.log').decode(errors='replace');tx=z.read('transfer.log').decode()
    need(r['destination']==prev.DEST and r['files']==want and r['links']==prev.LINKS and r['job']=='NOT_RUN','Actual private runtime identity differs')
    d=r['dependencies'];need(d['glibc']=='glibc 2.36' and d['missing_direct_names']==[LINK] and d['symbol_resolution']==d['gpu_job']=='NOT_RUN' and set(d['cache_candidates'])==set(needed),'Actual dependency evidence differs')
    need(all(bool(v)==(n!=LINK) for n,v in d['cache_candidates'].items()),'Unexpected dependency result')
    need(t.splitlines().count('GPU_PRIVATE_STAGE_PREFLIGHT_PASS')==1 and t.splitlines().count('GPU_PRIVATE_RUNTIME_STAGED_NOT_EXECUTED')==1 and t.splitlines().count('AUTONOMOUS_RC=0')==2 and t.splitlines().count('[HOST] GPU_PRIVATE_STAGE_HOST_VERIFIED; no GPU job')==1 and not re.search(r'(?m)^(?:\[HOST\] )?STOP:',t),'Prior phase markers differ')
    need('R2BUNDLE 13905424/13905424' in tx and 'GPU_TMPFS_TRANSFER_PASS' in tx,'Prior actual transfer incomplete')
    need(ident(k)==[150972,KMSG_SHA] and k.startswith(a) and records(a)[-1]==1866 and records(k)[-1]==LAST,'Actual kernel prefix differs')
    need(all(b';throughput 0(0) MB/sec' in x for x in k[len(a):].splitlines()),'Unexpected new kernel records')
    return r,k

def fetch(result):
    # Exact official checksum, not a best-effort latest-version download.
    p=P/DEB
    if os.path.lexists(p):b=checked(p,DEB_ID[1],65536)
    else:
        with urllib.request.urlopen(URL,timeout=45) as r:
            need(r.geturl().startswith('https://'),'Unexpected non-HTTPS redirect');b=r.read(DEB_ID[0]+1)
        need(ident(b)==DEB_ID,'Official Debian package checksum differs')
        with p.open('xb') as f:f.write(b)
    need(ident(b)==DEB_ID,'Exact Debian package differs');print('DEBIAN_PACKAGE_SHA256_PASS',DEB,flush=True);return b

def unpack(raw):
    # Debian ar container; do not execute package maintainer scripts.
    need(raw[:8]==b'!<arch>\n','Not Debian ar archive');off=8;parts={}
    while off<len(raw):
        h=raw[off:off+60];need(len(h)==60 and h[58:60]==b'`\n','Invalid ar member');n=h[:16].decode('ascii').strip().rstrip('/');s=int(h[48:58]);off+=60
        need(n not in parts and 0<=s<=len(raw)-off,'Invalid/duplicate ar member');parts[n]=raw[off:off+s];off+=s+(s%2)
    need(off==len(raw) and parts.get('debian-binary')==b'2.0\n','Invalid Debian archive')
    dat=[n for n in parts if n in ('data.tar.xz','data.tar.gz','data.tar')];need(len(dat)==1,'Expected single supported data archive')
    prefix='usr/lib/aarch64-linux-gnu/';want={prefix+DRM,prefix+LINK};seen={};total=0;data=None
    with tarfile.open(fileobj=io.BytesIO(parts[dat[0]]),mode='r:*') as z:
        for m in z:
            p=Path(m.name);n=str(p);need(not p.is_absolute() and '..' not in p.parts and n not in seen and len(seen)<256,'Unsafe package path');seen[n]=m
            need(m.isdir() or m.isfile() or m.issym(),'Unsupported package member')
            if m.isfile():total+=m.size;need(0<=m.size<=1024*1024 and total<=4*1024*1024,'Package expansion bound')
            if n==prefix+DRM:
                need(m.isfile() and 0<m.size<=512*1024,'Wrong DRM ELF member');data=z.extractfile(m).read();need(len(data)==m.size,'Short DRM member')
    need(want<=set(seen) and seen[prefix+LINK].issym() and seen[prefix+LINK].linkname==DRM and data is not None,'DRM symlink contract')
    need(data[:6]==b'\x7fELF\x02\x01' and int.from_bytes(data[16:18],'little')==3 and int.from_bytes(data[18:20],'little')==183,'Not AArch64 LE shared object')
    return data

def elf(path):
    tool=shutil.which('readelf') or shutil.which('aarch64-linux-gnu-readelf');need(tool,'No existing readelf; no package installation attempted')
    env=dict(os.environ,LC_ALL='C');env.pop('LD_PRELOAD',None);env.pop('LD_LIBRARY_PATH',None);env.pop('LD_AUDIT',None)
    def run(arg):
        r=subprocess.run([tool,arg,'--wide',str(path)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60,env=env);need(r.returncode==0 and len(r.stdout)<=16*1024*1024,'readelf failed/bounded output');return r.stdout
    dyn=run('--dynamic');sym=run('--dyn-syms');need('Dynamic section' in dyn and 'Symbol table' in sym,'ELF dynamic metadata absent')
    needed=re.findall(r'\(NEEDED\).*?\[(.*?)\]',dyn);soname=re.findall(r'\(SONAME\).*?\[(.*?)\]',dyn);rows=[]
    for l in sym.splitlines():
        m=re.match(r'^\s*\d+:\s+[0-9a-fA-F]+\s+\d+\s+\S+\s+(GLOBAL|WEAK|UNIQUE)\s+(\S+)\s+(\S+)\s+(\S+)',l)
        if m:rows.append(m.groups())
    need(rows,'No dynamic symbols parsed');return needed,soname,rows

def match_drm(mali,drm):
    nd,son,rows=drm;need(son==[LINK] and nd and set(nd)<={'libc.so.6','libpthread.so.0','libdl.so.2','librt.so.1','libm.so.6','libgcc_s.so.1','ld-linux-aarch64.so.1'},'Unexpected DRM SONAME/dependencies')
    need(LINK in mali[0],'Expected Mali direct DRM dependency absent')
    ex={}
    for bind,vis,idx,n in rows:
        if idx!='UND' and vis in ('DEFAULT','PROTECTED'):
            key,sep,v=n.partition('@');ex.setdefault(key,set()).add((v.lstrip('@'),not sep or v.startswith('@')))
    missing=[];matched=[];weak=[]
    for bind,vis,idx,n in mali[2]:
        if idx!='UND' or not n.startswith('drm'):continue
        key,sep,v=n.partition('@');ok=any((ver==v.lstrip('@') if sep else default) for ver,default in ex.get(key,set()))
        if ok:matched.append(n)
        elif bind=='WEAK':weak.append(n)
        else:missing.append(n)
    need(not missing,'Missing strong direct DRM imports '+str(sorted(set(missing))))
    return {'drm_needed':nd,'drm_soname':son,'matched_drm_imports':sorted(set(matched)),'unresolved_weak_drm_imports':sorted(set(weak)),'scope':'STATIC_DIRECT_DRM_NAMES_ONLY; no runtime relocation or GPU job'}

TARGET=r'''
def private_gpu():
    d=P(DEST);need(d.is_dir() and d.resolve(strict=True)==d and {p.name for p in d.iterdir()}==set(LIBS)|set(LINKS),'Private GPU inventory changed')
    for n,v in LIBS.items():need((d/n).resolve(strict=True)==d/n and ident(d/n)==v,'GPU library changed '+n)
    for n,v in LINKS.items():need((d/n).is_symlink() and os.readlink(d/n)==v and (d/n).resolve(strict=True).parent==d and (d/n).resolve().name in LIBS,'GPU link changed '+n)
def dependency_absent():
    d=P(DEP_DEST);need(d.parent.resolve(strict=True)==d.parent and not os.path.lexists(d),'Dependency directory exists/unsafe; no overwrite')
    need(shutil.disk_usage(d.parent).free>DEP_ID[0]+16*1024*1024,'Insufficient space')
def place_dep(data):
    need(ident_bytes(data)==DEP_ID,'DRM payload differs');dependency_absent();d=P(DEP_DEST);d.mkdir(mode=0o700)
    with os.fdopen(os.open(d/DEP_FILE,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    (d/DEP_LINK).symlink_to(DEP_FILE);syncdir(d);syncdir(d.parent);verify_dep()
def verify_dep():
    d=P(DEP_DEST);need(d.resolve(strict=True)==d and {p.name for p in d.iterdir()}=={DEP_FILE,DEP_LINK} and (d/DEP_FILE).resolve(strict=True)==d/DEP_FILE and ident(d/DEP_FILE)==DEP_ID and (d/DEP_LINK).is_symlink() and os.readlink(d/DEP_LINK)==DEP_FILE and (d/DEP_LINK).resolve(strict=True)==d/DEP_FILE,'Dependency readback differs')
rc=1;mon=None
try:
    need(sys.argv[1:] in (['--check'],['--install']),'Explicit phase required');state();mon=Monitor();mon.drain();need(mon.last>=DEP_LAST and hashlib.sha256(log.read_bytes()[:PREFIX_ID[0]]).hexdigest()==PREFIX_ID[1],'Latest actual GPU stage log prefix differs');unchanged();private_gpu();dependency_absent();mon.drain()
    if sys.argv[1]=='--check':print('GPU_DRM_PREFLIGHT_PASS',flush=True)
    else:
        p=P(TRANSFER)/DEP_FILE;need(p.resolve(strict=True)==p and ident(p)==DEP_ID,'Transferred dependency identity differs');data=p.read_bytes();state();unchanged();private_gpu();mon.drain();place_dep(data);state();unchanged();private_gpu();verify_dep();mon.drain()
        found=deps();need(found['glibc']=='glibc 2.36' and isinstance(found['missing_direct_names'],list) and set(found['missing_direct_names'])<={DEP_LINK},'Unexpected additional missing dependency names')
        print('GPU_DRM_READBACK '+json.dumps({'destination':DEP_DEST,'file':DEP_FILE,'identity':ident(P(DEP_DEST)/DEP_FILE),'link':os.readlink(P(DEP_DEST)/DEP_LINK),'private_search_path':DEP_DEST+':'+DEST,'global_cache':found,'symbol_resolution':'NOT_RUN','gpu_job':'NOT_RUN'},sort_keys=True),flush=True);state();mon.drain();print('GPU_DRM_PRIVATE_DEPENDENCY_READY_NOT_EXECUTED',flush=True)
    rc=0
except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True)
finally:
    if mon:mon.close()
    if log.is_file():print('LIVE_KMSG',log.stat().st_size,hashlib.sha256(log.read_bytes()).hexdigest(),flush=True)
sys.exit(rc)
'''

def target(prev,promote,base,expected,mf,required,boot,staged,prof,k,want,needed,transfer,drm):
    src=prev.target(promote,base,expected,mf,required,boot,staged,prof,k,want,needed,transfer).decode();anchor='\nrc=1;mon=None\ntry:';need(src.count(anchor)==1,'Existing target boundary differs');src=src.split(anchor,1)[0]+'\n'
    src+=''.join(n+'='+repr(v)+'\n' for n,v in dict(DEP_DEST=DEST,DEP_FILE=DRM,DEP_LINK=LINK,DEP_ID=drm,DEP_LAST=LAST).items())+TARGET
    compile(src,'private DRM target','exec');return src.encode()

def session(result,log):
    prev=load(P/PREV,PREV_SHA);want,needed,rows=prev.actual(checked(P/prev.EVID,prev.EVID_SHA,65536));r,k=previous(checked(P/PRIOR,PRIOR_SHA,1024*1024),prev,want,needed)
    raw=fetch(result);data=unpack(raw);drm=ident(data)
    package=checked(P/prev.PACKAGE,prev.PACKAGE_ID[1],16*1024*1024);mali=prev.select(package,want,prev.LINKS)['libmali.so.0.38.0'];need(ident(mali)==want['libmali.so.0.38.0'],'Mali bytes differ')
    with tempfile.TemporaryDirectory(prefix='e850-drm-') as td:
        dp=Path(td)/DRM;mp=Path(td)/'libmali.so.0.38.0';dp.write_bytes(data);mp.write_bytes(mali);review=match_drm(elf(mp),elf(dp))
    del package,mali;review.update({'package':DEB,'package_identity':DEB_ID,'file':DRM,'identity':drm});(result/'static-drm.json').write_text(json.dumps(review,sort_keys=True,indent=2)+'\n');print('STATIC_DRM_IMPORT_REVIEW_PASS',json.dumps(review,sort_keys=True),flush=True)
    f=prev.load(P/'e850-functional-preflight.py',prev.PRE);z,promote,ins,x,mf,new,env=f.context();t,r,cold,prep,integration,r15,prof,plan,staged,packet,prior=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    need(k.startswith(prior),'Saved boot prefix differs');s=prev.load(P/'e850-stage-ov-trial.py',prev.STAGE);cam=s.load(P/s.CAM,s.CAM_SHA)
    transfer='/run/'+result.name+'-files';code=target(prev,promote,base,expected,mf,required,cold.BOOT,staged,prof,k,want,needed,transfer,drm)
    path=P/(result.name+'-payload.tar.gz');names=s.NAMES
    try:s.NAMES={DRM};manifest=s.bundle(path,{DRM:data})
    finally:s.NAMES=names
    need(path.stat().st_size<=1024*1024,'DRM transfer exceeds bound');h=m.load('e850-r2-install.py');original=(h.TARGET,h.REL,h.OLD,prev.MEMBER)
    try:
        prev.MEMBER=DRM;h.TARGET=prev.receiver(s,cam,h,transfer,expected,cold.BOOT,manifest);h.REL=base.REL;h.OLD=base.REL
        template=checked(P/'e850-install-bootfiles.ps1',h.TEMPLATE_SHA,256*1024).decode('utf-8-sig');ps=h.ps_script(template,path,len(data));ps=s.once(ps,'R2_INSTALL_PASS: new Image, initramfs and 144 matching modules verified; old boot files retained; no reboot/saveenv','GPU_DRM_TMPFS_TRANSFER_PASS')
    finally:h.TARGET,h.REL,h.OLD,prev.MEMBER=original
    a.LOG=log;q=lambda c,timeout=45:m.query(a,c,timeout);a.host_guard();r20.uart_preflight(ctl,a);need(f.native(m,a,d,expected)==cold.BOOT,'Saved boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    def phase(mode,marker):
        stage='/run/'+result.name+mode;out=ins.run_code(e,q,rr,stage,code,mode,300);matches=re.findall(r'(?m)^LIVE_KMSG (\d+) ([0-9a-f]{64})\s*$',out)
        if len(matches)==1:
            got=promote.read_file(e,q,stage+'/kernel.kmsg',result/(mode[2:]+'-kernel.kmsg'),int(matches[0][0]),matches[0][1]);need(got.startswith(k),'Previous log prefix differs');base.records(got)
        ins.assert_rc(out,marker);need(len(matches)==1 and out.splitlines().count(marker)==1,'Missing exact phase/log marker');return out
    phase('--check','GPU_DRM_PREFLIGHT_PASS')
    m.approve('Approve ONLY adding the verified libdrm ELF and one private symlink in NEW '+DEST+'. Existing GPU/system/boot files unchanged; no global package installation, library invocation or GPU job. Confirm cooling, idle board and stable ACM/UART.','STAGE-GPU-DRM')
    psfile=result/'transfer.ps1';psfile.write_text(ps,encoding='utf-8-sig');win=subprocess.check_output(['wslpath','-w',str(psfile)],text=True).strip();p=subprocess.run([str(m.PS),'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',win],capture_output=True,timeout=300);out=p.stdout+p.stderr;(result/'transfer.log').write_bytes(out);text=out.decode(errors='replace');a.note(text);need(p.returncode==0 and 'GPU_DRM_TMPFS_TRANSFER_PASS' in text and 'STOP:' not in text,'Transfer incomplete; no retry')
    out=phase('--install','GPU_DRM_PRIVATE_DEPENDENCY_READY_NOT_EXECUTED');matches=re.findall(r'(?m)^GPU_DRM_READBACK (.+)$',out);need(len(matches)==1,'DRM readback absent');v=json.loads(matches[0]);need(v['destination']==DEST and v['file']==DRM and v['identity']==drm and v['link']==DRM and v['private_search_path']==DEST+':'+prev.DEST and v['symbol_resolution']==v['gpu_job']=='NOT_RUN','DRM readback differs');(result/'gpu-drm-stage.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');a.note('GPU_DRM_PRIVATE_DEPENDENCY_HOST_VERIFIED; no GPU job')

def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user, no arguments');result=P/('e850-gpu-resolve-drm-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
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

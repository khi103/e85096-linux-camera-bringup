#!/usr/bin/env python3
"""STEP 29-7: integrate and install the built r2 candidate, without reboot/saveenv.
Run as ordinary WSL user. Existing boot files and module release remain intact.
"""
import gzip, hashlib, json, os, re, shutil, stat, subprocess, sys, tarfile, tempfile, time, zlib
from pathlib import Path, PurePosixPath
BASE=Path.home()/'soc-project/linux510-out-base'
PUB=Path('/mnt/c/Users/Public')
NEW=BASE/'cleanup-kernel-ev_rcc3q'
OLD='5.10.157-debian-g3b6b9ca51034-dirty'
REL='5.10.157-debian-r2-g3b6b9ca51034-dirty'
ARC=BASE/'storage-identityfix-ysudvdoi/initramfs-e850-storage-identityfix.cpio.gz'
ARC_SHA='60a7f618f458d86d508a0413ec18a1742220cfa01438d367f9240d2ba42bffcf'
TEMPLATE_SHA='ee48a69510e4c9545c68a62213fa70f182898c9aab3a3dcda98222b021bde26f'
HASHES={'.config':'74c0572ed8ea2441f40ab51af623c1b212bd9372181c536c548bf7dbcbc5df17','arch/arm64/boot/Image':'338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b','Module.symvers':'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6','modules.order':'8eec9c696ecc384f4ca9e4347af4dd3ef439b055c57a7c2cc4656fe081e52098'}
LOG=None

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def note(s):
    print(s,flush=True)
    if LOG: LOG.write(s+'\n');LOG.flush()
def call(*args):
    return subprocess.check_output([str(x) for x in args],text=True).strip()
def field(p,k):return call('modinfo','-F',k,p)
def parse(data):
    out=[];seen=set();i=0
    while i+110<=len(data):
        need(data[i:i+6]==b'070701','Invalid newc header')
        f=[int(data[i+6+8*j:i+14+8*j],16) for j in range(13)];i+=110
        raw=data[i:i+f[11]];need(raw.endswith(b'\0'),'Invalid member name')
        n=raw[:-1].decode().removeprefix('./');i=(i+f[11]+3)&~3
        need(n not in seen and i+f[6]<=len(data),'Duplicate or truncated member')
        seen.add(n);d=data[i:i+f[6]];i=(i+f[6]+3)&~3;out.append((n,raw,f,d))
        if n=='TRAILER!!!':
            need(not d and not any(data[i:]),'Invalid archive trailer');return out
    raise RuntimeError('Missing archive trailer')
def encode(rows):
    out=bytearray()
    for _,r,fields,d in rows:
        f=list(fields);f[6]=len(d);f[11]=len(r)
        out+=b'070701'+b''.join(f'{x:08x}'.encode() for x in f)+r
        out+=b'\0'*(-len(out)%4);out+=d;out+=b'\0'*(-len(out)%4)
    out+=b'\0'*(-len(out)%512);return bytes(out)
def safe_rel(s):
    p=PurePosixPath(s)
    return bool(s) and not p.is_absolute() and '..' not in p.parts and str(p)==s and s!='.'

def prepare(work):
    need((NEW/'kernel.release').read_text().strip()==REL,'Candidate release mismatch')
    for n,h in HASHES.items():need(sha(NEW/n)==h,'Candidate artifact mismatch: '+n)
    need('CONFIG_AUTOFS_FS=y' in (NEW/'.config').read_text().splitlines(),'AUTOFS not built in')
    need(sha(ARC)==ARC_SHA,'Original archive mismatch')
    md=NEW/'module-root/lib/modules'/REL
    need(md.is_dir() and all(not p.is_symlink() for p in md.rglob('*')),'Module tree symlink or missing')
    mods={str(p.relative_to(md)):p for p in md.rglob('*.ko')}
    rows=[l.split('  ',1) for l in (NEW/'module-files.sha256').read_text().splitlines()]
    recorded={n.removeprefix('./'):h for h,n in rows}
    need(len(rows)==len(recorded)==len(mods)==144 and set(recorded)==set(mods),'Full module inventory mismatch')
    for n,p in mods.items():
        need(sha(p)==recorded[n] and field(p,'vermagic').split()[0]==REL,'Module mismatch: '+n)
    note('FULL_MODULE_HASH_AND_VERMAGIC_PASS 144')
    entries=parse(gzip.decompress(ARC.read_bytes()));lookup={n:d for n,_,_,d in entries}
    prefix='lib/modules/'+OLD
    early={n[len(prefix)+1:] for n in lookup if n.startswith(prefix+'/') and n.endswith('.ko')}
    need(len(early)==42 and early<=set(mods),'Wrong early module inventory')
    compact=work/'compact/lib/modules'/REL;compact.mkdir(parents=True)
    strip=Path.home()/'soc-project/toolchains/clang-r450784e/bin/llvm-strip'
    for n in sorted(early):
        src=mods[n];dst=compact/n;dst.parent.mkdir(parents=True,exist_ok=True)
        if src.read_bytes().endswith(b'~Module signature appended~\n') or field(src,'signer'):shutil.copyfile(src,dst)
        else:call(strip,'--strip-debug','-o',dst,src)
        for k in ('name','vermagic','depends','softdep','firmware'):need(field(src,k)==field(dst,k),'Early module metadata changed: '+n+' '+k)
    for n in ('modules.builtin','modules.builtin.modinfo'):
        if (md/n).is_file():shutil.copyfile(md/n,compact/n)
    (compact/'modules.order').write_text(''.join(n+'\n' for n in (md/'modules.order').read_text().splitlines() if n in early))
    call('depmod','-b',work/'compact',REL)
    norm=lambda s:s.replace('-','_')
    builtin={norm(Path(n).stem) for n in (compact/'modules.builtin').read_text().splitlines()}
    loaded=set();edits={}
    for group,count in [('base',34),('usb',26),('vbus',25),('mmc',14)]:
        name='etc/stage1/'+group+'.plan';lines=lookup[name].decode().splitlines();need(len(lines)==count,'Plan length changed')
        new=[]
        for line in lines:
            mod,path=line.split();need(path.startswith('/'+prefix+'/'),'Plan release mismatch');rel=path[len(prefix)+2:]
            need(rel in early and norm(field(compact/rel,'name'))==norm(mod),'Plan module mismatch')
            deps={norm(x) for x in field(compact/rel,'depends').split(',') if x}
            need(deps<=loaded|builtin,'Plan dependency violation: '+mod);loaded.add(norm(mod));new.append(mod+' /lib/modules/'+REL+'/'+rel+'\n')
        edits[name]=''.join(new).encode()
    need(len(loaded)==42,'Wrong unique early module count')
    out=[(n,r,f,edits.get(n,d)) for n,r,f,d in entries[:-1] if n!=prefix and not n.startswith(prefix+'/')]
    inode=max(f[0] for _,_,f,_ in entries)+1
    for p in [compact]+sorted(compact.rglob('*')):
        need(not p.is_symlink() and (p.is_dir() or p.is_file()),'Unexpected compact member')
        n='lib/modules/'+REL+('' if p==compact else '/'+str(p.relative_to(compact)))
        out.append((n,n.encode()+b'\0',[inode,0o40755 if p.is_dir() else 0o100644,0,0,1,0,0,0,0,0,0,0,0],b'' if p.is_dir() else p.read_bytes()));inode+=1
    out.append(entries[-1]);raw=encode(out);check={n:(f,d) for n,_,f,d in parse(raw)}
    for n,_,f,d in entries:
        if n!=prefix and not n.startswith(prefix+'/') and n not in edits:need(check[n]==(f,d),'Unintended archive change: '+n)
    need(sum(n.endswith('.ko') for n in check)==42 and not any(OLD in n for n in check),'Archive module mismatch')
    bb=work/'busybox';bb.write_bytes(lookup['bin/busybox']);bb.chmod(0o755)
    for n in ('init','bin/stage1-load','bin/stage1-usb','bin/stage1-storage'):
        f=work/n.replace('/','-');f.write_bytes(check[n][1]);call('qemu-aarch64-static',bb,'sh','-n',f)
    arc=work/'initramfs-r2.cpio.gz';arc.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));need(arc.stat().st_size<=0x300000,'Initramfs too large')
    image=NEW/'arch/arm64/boot/Image';need(0<image.stat().st_size<=0x08000000,'Image exceeds RAM window')
    for n,p in [('Image-r2',image),('initramfs-r2.cpio.gz',arc)]:note(f'{n} bytes={p.stat().st_size} CRC32={zlib.crc32(p.read_bytes()):08x} SHA256={sha(p)}')
    note('EARLY_MODULE_AND_ARCHIVE_PASS 42; original helpers and DTB retained')
    files={'Image-r2':image,'initramfs-r2.cpio.gz':arc}
    for p in md.rglob('*'):
        if p.is_file():files['modules/'+str(p.relative_to(md))]=p
    need(all(safe_rel(n) for n in files),'Invalid package path')
    manifest={n:[p.stat().st_size,sha(p)] for n,p in files.items()};mp=work/'manifest.json';mp.write_text(json.dumps(manifest,sort_keys=True))
    bundle=PUB/(work.name+'.tar.gz');need(not bundle.exists(),'Bundle already exists')
    with tarfile.open(bundle,'x:gz',compresslevel=3) as t:
        t.add(mp,arcname='manifest.json',recursive=False)
        for n,p in files.items():t.add(p,arcname=n,recursive=False)
    total=sum(v[0] for v in manifest.values());need(bundle.stat().st_size<=512*1024**2 and total<=1024**3,'Candidate bundle too large')
    note(f'BUNDLE_READY {bundle.name} bytes={bundle.stat().st_size} expanded={total} SHA256={sha(bundle)}')
    return bundle,total

TARGET=r'''import os,sys,tty,termios,hashlib,tempfile,select,time,tarfile,json,shutil
from pathlib import Path,PurePosixPath
T='__TAG__';REL='__REL__';OLD='__OLD__';N=__SIZE__;H='__SHA__';TOTAL=__TOTAL__
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def say(s):print('\n'+T+' '+s,flush=True)
def readn(n):
    b=bytearray();end=time.monotonic()+60
    while len(b)<n:
        if not select.select([0],[],[],max(0,end-time.monotonic()))[0]:raise TimeoutError('receive timeout')
        c=os.read(0,n-len(b));need(c,'serial EOF');b.extend(c)
    return bytes(b)
def safe(n):
    p=PurePosixPath(n);return not p.is_absolute() and '..' not in p.parts and str(p)==n and n!='.'
old=termios.tcgetattr(0);stage=None
try:
    tty.setraw(0)
    need(os.geteuid()==0 and Path('/proc/1/comm').read_text().strip()=='systemd' and os.uname().release==OLD,'Wrong running system')
    need(any(x[:3]==['/dev/mmcblk0p24','/','ext4'] and 'rw' in x[3].split(',') for x in map(str.split,open('/proc/mounts'))),'Wrong root mount')
    need(Path('/sys/block/mmcblk0boot1/force_ro').read_text().strip()=='1','Boot1 RO guard')
    boot=Path('/boot');md=Path('/lib/modules').resolve(strict=True)
    need(boot.resolve()==boot and boot.stat().st_dev==md.stat().st_dev==Path('/').stat().st_dev and (md/OLD).is_dir(),'Wrong install filesystem')
    with open('/dev/mmcblk0p24','rb',buffering=0) as f:f.seek(1128);need(f.read(16).hex()=='91c587073ba34eff9441f4288b5426e1','Root UUID mismatch')
    guard={'Image':'6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc','e850-storage-disabled.dtb':'1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16','initramfs-e850-storage-identityfix.cpio.gz':'60a7f618f458d86d508a0413ec18a1742220cfa01438d367f9240d2ba42bffcf'}
    for n,h in guard.items():need(sha(boot/n)==h,'Original boot file changed: '+n)
    dest=[boot/'Image-r2',boot/'initramfs-r2.cpio.gz',md/REL]
    need(not any(os.path.lexists(p) for p in dest),'Candidate destination already exists; stop, no overwrite')
    need(shutil.disk_usage(boot).free>N+TOTAL+64*1024**2,'Insufficient target space')
    stage=Path(tempfile.mkdtemp(prefix='.e850-r2-',dir=boot));pkg=stage/'bundle.tar.gz';say('SEND R2BUNDLE')
    h=hashlib.sha256()
    with pkg.open('xb') as f:
        for i in range(0,N,16384):
            b=readn(min(16384,N-i));f.write(b);h.update(b);say('ACK R2BUNDLE '+str(i+len(b)))
        f.flush();os.fsync(f.fileno())
    need(h.hexdigest()==H and sha(pkg)==H,'Package transfer hash mismatch')
    root=stage/'files';root.mkdir()
    with tarfile.open(pkg,'r:gz') as t:
        members=t.getmembers();names=[m.name for m in members];need(len(names)==len(set(names)) and all(m.isfile() and safe(m.name) for m in members),'Unsafe package members')
        m=t.getmember('manifest.json');need(m.size<1000000,'Manifest too large');manifest=json.load(t.extractfile(m))
        need(set(names)==set(manifest)|{'manifest.json'} and sum(v[0] for v in manifest.values())==TOTAL,'Manifest mismatch')
        need({'Image-r2','initramfs-r2.cpio.gz'}<=set(manifest) and all(n.startswith('modules/') or n in ('Image-r2','initramfs-r2.cpio.gz') for n in manifest),'Wrong package paths')
        need(sum(n.startswith('modules/') and n.endswith('.ko') for n in manifest)==144,'Wrong module count')
        for n,(size,want) in manifest.items():
            m=t.getmember(n);need(m.size==size,'Member size mismatch');p=root/n;p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:shutil.copyfileobj(t.extractfile(m),f);f.flush();os.fsync(f.fileno())
            os.chmod(p,0o644);need(sha(p)==want,'Member hash mismatch: '+n)
    need(not any(os.path.lexists(p) for p in dest),'Destination appeared during transfer')
    os.rename(root/'modules',dest[2]);os.link(root/'Image-r2',dest[0]);os.link(root/'initramfs-r2.cpio.gz',dest[1]);os.sync()
    for n,(_,want) in manifest.items():
        p=md/REL/n[len('modules/'):] if n.startswith('modules/') else boot/n
        need(sha(p)==want,'Installed hash mismatch: '+n)
    for n,h in guard.items():need(sha(boot/n)==h,'Original boot file changed: '+n)
    shutil.rmtree(stage);stage=None;os.sync();say('INSTALLED R2BUNDLE '+H);say('COMPLETE')
except Exception as e:say('ERROR '+str(e).replace('\n',' ')+((' stage='+str(stage)) if stage else ''))
finally:termios.tcsetattr(0,termios.TCSANOW,old)
'''

def ps_script(template,bundle,total):
    target=TARGET
    for k,v in {'__REL__':REL,'__OLD__':OLD,'__SIZE__':str(bundle.stat().st_size),'__SHA__':sha(bundle),'__TOTAL__':str(total)}.items():target=target.replace(k,v)
    compile(target,'target','exec')
    items="$items=@(\n    @{Name='R2BUNDLE';Rel='"+bundle.name+"';Size="+str(bundle.stat().st_size)+";SHA='"+sha(bundle)+"'}\n)\n"
    start=template.index('$items=@(');end=template.index("$target=@'",start)
    template=template[:start]+items+template[end:]
    start=template.index("$target=@'");end=template.index("\n'@",start)+3
    template=template[:start]+"$target=@'\n"+target.rstrip()+"\n'@"+template[end:]
    template=re.sub(r"(?m)^    \$root=.*\n    if\(-not\(Test-Path -LiteralPath \$root\)\).*\n",'    $root=$env:PUBLIC\n',template,count=1)
    need('$root=$env:PUBLIC' in template,'Template root substitution failed')
    template=re.sub(r'(?m)^    if\(\(Read-Host .*\n','',template,count=1)
    need('Read-Host' not in template,'Template approval substitution failed')
    template=template.replace("' INSTALLED '+$name+' '+$sha+'\\r?\\n') 45","' INSTALLED '+$name+' '+$sha+'\\r?\\n') 600")
    template=template.replace('INSTALL_COMPLETE: two files verified; no GPT/env write, firmware execution or reboot','R2_INSTALL_PASS: new Image, initramfs and 144 matching modules verified; old boot files retained; no reboot/saveenv')
    return template

def main():
    global LOG
    need(os.geteuid()!=0,'Run as ordinary WSL user, NOT sudo')
    log=PUB/('e850-r2-install-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with log.open('x',encoding='utf-8') as LOG:
        try:
            note('LOG: '+str(log));template=PUB/'e850-install-bootfiles.ps1';need(sha(template)==TEMPLATE_SHA,'Existing verified transport script missing or changed')
            work=Path(tempfile.mkdtemp(prefix='r2-candidate-',dir=BASE));note('CANDIDATE_DIR='+str(work))
            bundle,total=prepare(work)
            ps=PUB/(work.name+'-transfer.ps1');need(not ps.exists(),'Transfer script exists');ps.write_text(ps_script(template.read_text(),bundle,total))
            need(input('Install NEW r2 files/modules on p24 only, retaining existing boot; no reboot. Type INSTALL-R2: ')=='INSTALL-R2','Not approved')
            p=subprocess.Popen(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',call('wslpath','-w',ps)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
            ok=False
            for line in p.stdout:
                note(line.rstrip());ok|='R2_INSTALL_PASS:' in line
            need(p.wait()==0 and ok,'Install not confirmed; preserve log and existing boot')
            note('STEP29_7_INSTALL_COMPLETE; candidate not boot tested')
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e));return 1
        finally:note('UPLOAD ONLY: '+str(log))
    return 0
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Preserve private reproduction inputs, without rebuilding or accessing the target.
Known student candidate worktrees only. Never publish this archive automatically.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile

PUBLIC = Path('/mnt/c/Users/Public')
HOME = Path.home() / 'soc-project'
OUT = HOME / 'linux510-out-base'
HEAD = '3b6b9ca5103485746684be1921bc01c0c04c8420'
UBOOT_HEAD = '127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3'
REL = '5.10.157-debian-r3-g3b6b9ca51034-dirty'
BASE = 'r3-regdb-6eyv3jp4'
BASE_DIFF = '60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10'
BASE_CONFIG = 'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777'
BASE_SYM = 'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6'
CAM = 'drivers/media/platform/exynos/camera/'
BT = 'drivers/misc/samsung/scsc_bt/'
BT_HASHES = {
 'scsc_bluez.c':'079ab7620380d4f38b6175c8bdeddf8d2b1d9217f37a23f2c95d993a04ee5c19',
 'scsc_bt_module.c':'6b42ccbe3d96fa400c4fbd446d080b0d8ebdf731ee8f0321de2b29b06e10f162',
 'scsc_bt_priv.h':'1dd270c55467b5471b0c697aef84c212f07ca0dc44797cef067bda9382986149',
 'scsc_shm.c':'4950ab1e9fd3e2f31c9131cebca44adcca2ae18a242f2f5169b2691ab9e56ce9',
 'scsc_shm.h':'c7c6fc90d669ba0c0fff7448bbaecd557eefcb6275c8529b3f646645cf85274d',
}
# These are different build consumers, not five alternative full kernel Images.
WORKS = {
 'kernel-base': (BASE, BASE_DIFF, 'build/arch/arm64/boot/Image', '7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'),
 'ov5647': ('r3-residual-ov5647-xchoe938', '8126a5fb8e60537f08053788c96e1a1ddf624abf0f2408347094e2c015ff1a7b', 'candidate/fimc-is.ko', '1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403'),
 'dvs': ('r3-residual-dvs-e3ow9qpc', 'f57630d041d1421fa00c7ecf53c6576714698742279cdb61030300c19e7f0bf7', 'candidate/fimc-is.ko', '8a882f5c661a777cfe97e3ec118815a1a86608089605b1e010c09d9d46713aa4'),
 'ethernet': ('r3-ethernet-pair-d6kr7cje', BASE_DIFF, 'ethernet/smsc95xx.ko', '724cab4730f43c6de02e9b1b1dcec9d06bd3b32b477575e3c078a02a320909d2'),
 'bluetooth': ('r3-wlbt-bluez-l00mkaz4', None, 'vendor-src/'+BT+'scsc_bt.ko', 'dbdae1e49901964560cf26c0e3a6f166a67646aea2c5dd0fb0a81094fb648030'),
}
PROFILE = 'e850-stabilized-trial-20261212-151531-yl7p0y5k.tar.gz'
PROFILE_SHA = 'c9546a43dddbe50af6f085bc6511dc187e30a83ad29bf5ebea24960f8f5542f0'
BT_PACKAGE_SHA = '13e20c5ccd7f8fa9b0f19ae08926b68a5cbd4fc5b27466e22b2678697e6a11d0'
FW_SHA = '775450bb074237ac2577fee11a8a8143258d465a0b5ca5617e79ba273df56c7c'
LATEST = 'e850-wlbt-lifecycle-build-20261212-173410-gh84g69h.zip'
LATEST_SHA = 'f8c8307a13aa2ff6d14e482dd1df3f9fe28d14084e24455c67466839aa98b82e'
MAX_TEXT = 16*1024*1024
MAX_TOTAL = 64*1024*1024
MAX_FILE = 160*1024*1024
GIT_ENV = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', LC_ALL='C')


def need(ok, msg):
    if not ok: raise RuntimeError(msg)


def sha(b): return hashlib.sha256(b).hexdigest()


def rel(n):
    need(n and not n.startswith('/') and '\\' not in n and all(x not in ('','.','..') for x in n.split('/')), 'unsafe path')
    need(not any(ord(c)<32 for c in n), 'control character in path')
    return n


def safe_source_name(n):
    rel(n)
    p = PurePosixPath(n)
    low = n.lower()
    # No keys, credentials, firmware images, certificates, or raw logs.
    need(not any(x in low for x in ('private_key','private-key','credential','password','id_rsa','id_ed25519','.pem','.key','.p12','.pfx','.der','.crt','.cer','.bin','.img','.dtb','.log','.ko','.elf','.zip','.tar','.gz')),
         'restricted source path (manual review required): '+n)
    need(not any(x in ('.git','.ssh') for x in p.parts), 'private path')
    return n


def regular(root, n, cap=MAX_FILE):
    p = root / rel(n)
    need(p.is_file() and not p.is_symlink() and p.resolve()==root.resolve()/n and p.stat().st_size<=cap, 'missing/redirected/oversized '+n)
    return p


def digest(root, n, expected=None):
    p=regular(root,n)
    with p.open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
    need(expected is None or h==expected,'artifact identity differs '+n)
    return [p.stat().st_size,h]


def textbytes(b):
    need(len(b)<=MAX_TEXT and b'\0' not in b, 'non-text or oversized input')
    need(not re.search(rb'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----',b), 'private key content; manual review')
    need(b'GIT binary patch\n' not in b, 'binary patch; manual review')
    return b


def git(tree,*args):
    return subprocess.check_output(['git','-C',str(tree),*args],env=GIT_ENV,timeout=90,stderr=subprocess.PIPE)


def paths(raw):
    need(not raw or raw.endswith(b'\0'),'unterminated git path list')
    ns=raw.decode().split('\0')[:-1]
    need(len(ns)<=4096 and len(ns)==len(set(ns)),'unexpected path count')
    return [rel(n) for n in ns]


def diff(tree):
    return git(tree,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')


def snapshot(tree, head, expected=None, extra_policy=None):
    need(tree.is_dir() and tree.resolve()==tree,'missing or redirected source tree')
    need(Path(os.fsdecode(git(tree,'rev-parse','--show-toplevel')).strip())==tree, 'wrong source root')
    need(git(tree,'rev-parse','HEAD').decode().strip()==head,'wrong source HEAD')
    ns=paths(git(tree,'diff','--name-only','--no-renames','-z','HEAD'))
    for n in ns:safe_source_name(n)
    patch=textbytes(diff(tree))
    need(expected is None or sha(patch)==expected,'tracked source patch identity differs')
    extras={}
    for n in paths(git(tree,'ls-files','--others','--exclude-standard','-z')):
        safe_source_name(n)
        need(extra_policy is not None and extra_policy(n),'unreviewed untracked source '+n)
        p=regular(tree,n,2*1024*1024)
        extras[n]=textbytes(p.read_bytes())
    need(len(extras)<=100 and sum(map(len,extras.values()))<=MAX_TEXT,'untracked source bound')
    need(diff(tree)==patch and paths(git(tree,'ls-files','--others','--exclude-standard','-z'))==list(extras),'source changed during capture')
    need(all(regular(tree,n,2*1024*1024).read_bytes()==v for n,v in extras.items()),'untracked file changed')
    return patch,extras


def cfg(raw):
    out={}
    for l in raw.decode().splitlines():
        if l.startswith('CONFIG_') and '=' in l:k,v=l.split('=',1)
        elif l.startswith('# CONFIG_') and l.endswith(' is not set'):k,v=l[2:-11],'n'
        else:continue
        need(k not in out,'duplicate config');out[k]=v
    return out


def semantic(old,new):
    a,b=cfg(old),cfg(new)
    return {k:[a.get(k,'n'),b.get(k,'n')] for k in sorted(a.keys()|b.keys()) if a.get(k,'n')!=b.get(k,'n')}


def prior_result(root):
    digest(root,LATEST,LATEST_SHA)
    with zipfile.ZipFile(root/LATEST) as z:
        m=json.loads(z.read('manifest.json'))
        need(z.testzip() is None and m['rc']==0 and m['runtime']=='NOT_RUN' and set(z.namelist())==set(m['files'])|{'manifest.json'},'prior evidence manifest')
        need(all([len(z.read(n)),sha(z.read(n))]==v for n,v in m['files'].items()),'prior evidence member identity')
        s=z.read('session.log').decode()
        need('BUILD_RC=0\nBT_BLUEZ_LIFECYCLE_HOST_ABI_PASS ' in s and WORKS['bluetooth'][3] in s and BT_PACKAGE_SHA in s,'prior build pass not established')
        for n,h in BT_HASHES.items():
            if n!='scsc_shm.h':need(sha(z.read('reviewed-source/'+BT+n))==h,'reviewed source identity')


def capture_kernel(label, root, spec, basecfg, basesym):
    name,ph,artifact,ah=spec;w=root/name;tree=w/'vendor-src';build=w/'build'
    recorded=digest(w,artifact,ah)
    if label=='ethernet':digest(w,'ethernet/smsc.ko','f7ad43d95a7aaaeb322b0d674facd94b3372beadf6f687046a9849a5d321ac06')
    if label=='bluetooth':
        digest(w,'wlbt-bluez-lifecycle-host-only.tar.gz',BT_PACKAGE_SHA)
        for n,h in BT_HASHES.items():digest(tree,BT+n,h)
        need(sha(git(tree,'diff','--cached','--no-ext-diff','--no-textconv','--binary','HEAD'))==BASE_DIFF,'BT baseline index differs')
        need(set(paths(git(tree,'diff','--name-only','-z')))=={BT+n for n in BT_HASHES},'BT unstaged scope differs')
    # Same exact source snapshot convention as the successful residual builds.
    policy=(lambda n:n.startswith((CAM,'arch/arm64/boot/dts/','include/dt-bindings/camera/')) and n.endswith(('.c','.h','.dts','.dtsi'))) if label in ('ov5647','dvs') else None
    patch,extras=snapshot(tree,HEAD,ph,policy)
    if label in ('ov5647','dvs'):need(regular(w,'candidate-source.patch',MAX_TEXT).read_bytes()==patch,'saved complete candidate patch differs')
    data={'source.patch':patch}
    data.update({'untracked/'+n:v for n,v in extras.items()})
    for n in ('.config','Module.symvers','include/config/kernel.release'):
        data['build/'+n]=textbytes(regular(build,n,MAX_TEXT).read_bytes())
    need(data['build/include/config/kernel.release'].decode().strip()==REL,'kernel release mismatch')
    delta=semantic(basecfg,data['build/.config'])
    allowed={'kernel-base':{},'ov5647':{},'dvs':{'CONFIG_CAMERA_CIS_S5KRC1S_OBJ':['n','m']},'ethernet':{'CONFIG_SMSC_PHY':['n','m'],'CONFIG_USB_NET_SMSC95XX':['n','m']},'bluetooth':{'CONFIG_SCSC_BT_BLUEZ':['n','m']}}[label]
    # DVS was built using the exact config gate in e850-build-residual-camera.py.
    need(delta==allowed,'unexpected candidate config delta '+label+': '+repr(delta)[:500])
    if label in ('kernel-base','ov5647'):need(data['build/.config']==basecfg,'exact baseline config differs')
    if label in ('kernel-base','ethernet'):need(data['build/Module.symvers']==basesym,'baseline symbol file differs')
    if label=='ethernet':
        for n in ('smsc.c','smsc95xx.c','smsc95xx.h','Makefile','Module.symvers'):
            data['external/'+n]=textbytes(regular(w,'ethernet/'+n,MAX_TEXT).read_bytes())
        for n,src in (('smsc.c','drivers/net/phy/smsc.c'),('smsc95xx.c','drivers/net/usb/smsc95xx.c'),('smsc95xx.h','drivers/net/usb/smsc95xx.h')):
            need(data['external/'+n]==regular(tree,src,MAX_TEXT).read_bytes(),'external source differs '+n)
        need(data['external/Makefile']==b'obj-m := smsc.o smsc95xx.o\n','external Makefile differs')
    if label in ('ov5647','dvs','bluetooth'):
        sub=CAM.rstrip('/') if label in ('ov5647','dvs') else BT.rstrip('/')
        data['provider/Module.symvers']=textbytes(regular(tree,sub+'/Module.symvers',MAX_TEXT).read_bytes())
    meta={'base_commit':HEAD,'worktree':name,'artifact':artifact,'artifact_identity':recorded,'patch_sha256':sha(patch),'untracked_count':len(extras),'config_delta':delta,'status':'PRIVATE_INPUTS_CAPTURED; no new build'}
    return data,meta


def profile(root):
    digest(root,PROFILE,PROFILE_SHA)
    wanted={'candidate-unit/e850-residual-trial.service','manifest.json','NOT-INSTALLED.txt'}|{f'profiles/{k}/{n}' for k in ('ov5647','dvs') for n in ('startup.py','startup-plan.json','boot-profile.json')}
    with tarfile.open(root/PROFILE,'r:gz') as t:
        names=t.getnames();need(len(names)==len(set(names)) and wanted<=set(names),'profile inventory')
        for m in t.getmembers():need(m.isfile() and m.size<=MAX_FILE and rel(m.name)==m.name,'unsafe profile member')
        data={n:textbytes(t.extractfile(n).read()) for n in wanted}
    mf=json.loads(data['manifest.json'])
    for n in wanted-{'manifest.json'}:need(mf['files'][n]==[len(data[n]),sha(data[n])],'profile text identity '+n)
    return data,{'sha256':PROFILE_SHA,'status':'PRIVATE_INPUTS_CAPTURED; saved profile unchanged'}


def uboot(root):
    tree=root/'u-boot'
    def policy(n):return n.endswith(('.c','.h','.S','.dts','.dtsi','.cfg','.config','.lds','.py','.sh')) or PurePosixPath(n).name in ('Makefile','Kconfig') or n.startswith('configs/')
    p,x=snapshot(tree,UBOOT_HEAD,None,policy)
    data={'source.patch':p,**{'untracked/'+n:b for n,b in x.items()}}
    if (tree/'.config').is_file():data['build/.config']=textbytes(regular(tree,'.config',MAX_TEXT).read_bytes())
    return data,{'base_commit':UBOOT_HEAD,'patch_sha256':sha(p),'status':'PRIVATE_INPUTS_CAPTURED; relation to installed U-Boot binary NOT VERIFIED'}


def rootfs(root):
    w=root/'debian12-rootfs-lh5OH0'
    data={n:textbytes(regular(w,n,MAX_TEXT).read_bytes()) for n in ('packages.txt','reference-tools.sha256','reference-commit.txt','kernel.release','BUILD_SCOPE.txt','SHA256SUMS')}
    need(data['reference-commit.txt'].decode().strip()=='ff875bb8fa31bfece6f6b1e937374761fea31170','rootfs reference revision differs')
    return data,{'status':'PRIVATE_INPUTS_CAPTURED; original rootfs package list, NOT actual final installed package inventory'}


def add(files,label,data):
    need(not any(label+'/'+n in files for n in data),'duplicate output member')
    need(sum(map(len,files.values()))+sum(map(len,data.values()))<=MAX_TOTAL,'total archive bound')
    for n,b in data.items():files[label+'/'+rel(n)]=b


def collect():
    prior_result(PUBLIC)
    b=OUT/BASE/'build'
    need(digest(b,'.config',BASE_CONFIG) and digest(b,'Module.symvers',BASE_SYM),'baseline identity')
    basecfg=regular(b,'.config',MAX_TEXT).read_bytes();basesym=regular(b,'Module.symvers',MAX_TEXT).read_bytes()
    jobs={k:(lambda k=k,v=v:capture_kernel(k,OUT,v,basecfg,basesym)) for k,v in WORKS.items()}
    jobs.update({'trial-profiles':lambda:profile(PUBLIC),'uboot':lambda:uboot(HOME),'rootfs':lambda:rootfs(OUT)})
    files={};summary={}
    for label,job in jobs.items():
        try:
            data,meta=job();add(files,label,data);summary[label]=meta
            print('CAPTURED',label,flush=True)
        except Exception as e:
            # Independent host read-only sections may continue. No retries.
            summary[label]={'status':'BLOCKED','reason':str(e)[:500]}
            print('BLOCKED',label,str(e)[:500],flush=True)
    # Firmware identity only. Never copy firmware, binaries or raw backup images into source archive.
    try:summary['firmware']={'identity':digest(OUT/'r3-wlbt-firmware-3zdk8gm5','wlbt-firmware-host-only.tar.gz',FW_SHA),'status':'IDENTITY_ONLY; lawful acquisition/redistribution unresolved'}
    except Exception as e:summary['firmware']={'status':'BLOCKED','reason':str(e)[:500]}
    return files,summary


def write_result(path,files,summary):
    manifest={'kind':'PRIVATE_RELEASE_INPUTS_NOT_FOR_PUBLICATION_OR_INSTALL','runtime':'NOT_RUN','independent_reproduction':'NOT_VALIDATED','sections':summary,'files':{n:[len(b),sha(b)] for n,b in files.items()}}
    payload=dict(files);payload['manifest.json']=(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode()
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for n,b in payload.items():z.writestr(n,b)
    with zipfile.ZipFile(path) as z:need(z.testzip() is None and len(z.namelist())==len(payload) and all(z.read(n)==b for n,b in payload.items()),'ZIP roundtrip differs')


def main():
    need(len(sys.argv)==1 and os.geteuid()!=0,'ordinary WSL only; no arguments')
    folder=Path(tempfile.mkdtemp(prefix=time.strftime('e850-release-inputs-%Y%m%d-%H%M%S-'),dir=PUBLIC))
    result=Path(str(folder)+'.zip')
    try:files,summary=collect()
    except Exception as e:files={};summary={'preflight':{'status':'BLOCKED','reason':str(e)[:500]}}
    blocked=[n for n,x in summary.items() if x['status']=='BLOCKED']
    marker='RELEASE_INPUTS_PARTIAL' if blocked else 'RELEASE_INPUTS_CAPTURED_PRIVATE'
    files['session.log']=(marker+'\n'+json.dumps(summary,indent=2,sort_keys=True)+'\nHOST_ONLY; no build, install, target I/O or public upload\n').encode()
    write_result(result,files,summary);print(marker,flush=True);print('RESULT',result,flush=True)
    return int(bool(blocked))


if __name__=='__main__':sys.exit(main())

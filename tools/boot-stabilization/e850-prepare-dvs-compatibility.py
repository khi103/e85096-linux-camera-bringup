#!/usr/bin/env python3
"""Private host-only DVS/R20 source comparison and Ethernet candidate packaging.
No source modification, module build, board I/O, installation or role change.
"""
import hashlib, io, json, os, re, stat, subprocess, sys, tempfile, time, zipfile
from pathlib import Path

P=Path('/mnt/c/Users/Public')
OUT=Path.home()/'soc-project/linux510-out-base'
CAM='drivers/media/platform/exynos/camera/'
HEAD='3b6b9ca5103485746684be1921bc01c0c04c8420'
LOG='e850-ethernet-pair-build-20261212-025716-0jqyjnei.log'
LOG_SHA='e0cf31aac9f08abb63484b62b6913442271c97e1d7ada4ac4519cdf04a292fd8'
R20=OUT/'r3-camera-lifecycle-g9dbmzzy'
DVS=OUT/'r3-friday-prep-th2zjhwd'
R20_PATCH='fb6ace5c3da98f01785be71454aacdf1c65418e9c341169fe0b6e2a0a9fd47c5'
R20_KO='cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f'
DVS_FILES={
    'dvs-variant/fimc-is.ko':'39381890e63fbc5419efa3b49ed8d328496f2a8c9ab384cd525766a9be11ce33',
    'dvs-variant/is-cis-s5krc1s.ko':'3aac686f0949fcd8b046854bff4a868a5f1e6325a5420df8c29d4013e368338a',
}
ETH={
    'smsc.ko':(435128,'f7ad43d95a7aaaeb322b0d674facd94b3372beadf6f687046a9849a5d321ac06'),
    'smsc95xx.ko':(749160,'724cab4730f43c6de02e9b1b1dcec9d06bd3b32b477575e3c078a02a320909d2'),
}
ETH_DIR=OUT/'r3-ethernet-pair-d6kr7cje/ethernet'
CAP=32*1024*1024
SOURCE_CAP=2*1024*1024

def need(ok,message):
    if not ok: raise RuntimeError(message)

def sha(data):return hashlib.sha256(data).hexdigest()

def read_regular(path,limit):
    p=Path(path)
    need(not p.is_symlink() and p.is_file(),'Missing or unsafe file: '+str(p))
    need(0<=p.stat().st_size<=limit,'File size limit: '+str(p))
    return p.read_bytes()

def checked(path,expected,limit=128*1024*1024):
    raw=read_regular(path,limit)
    need(sha(raw)==expected,'Identity mismatch: '+str(path))
    return raw

def success(raw):
    need(sha(raw)==LOG_SHA,'Ethernet log identity mismatch')
    s=raw.decode().splitlines()
    need(s.count('BUILD_RC=0')==3 and 'CANDIDATE_ONLY_TWO_CONFIG_CHANGES_PASS' in s
         and "SMSC_IMPORT_CRC_PASS 22 depends=''" in s and "SMSC95XX_IMPORT_CRC_PASS 79 depends=''" in s
         and s[-2:]==['SMSC_PHY_AND_SMSC95XX_HOST_BUILD_ABI_PASS; HOST_ONLY_NOT_FOR_INSTALL; no board I/O','RESULT smsc95xx']
         and not any(x.startswith('STOP:') for x in s),'Ethernet build not established')
    for name,(size,digest) in ETH.items():
        mod=name[:-3]
        need(any(l.startswith('MODULE '+mod+' ') and l.endswith('/ethernet/'+name+' '+str(size)+' '+digest) for l in s),'Module record differs: '+name)

def git(tree,*args):
    r=subprocess.run(['git','-C',str(tree),*args],env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),capture_output=True,timeout=180)
    need(r.returncode==0,'git '+args[0]+' RC='+str(r.returncode)+': '+r.stderr.decode(errors='replace')[-1200:])
    need(len(r.stdout)<=CAP,'Git output exceeds limit')
    return r.stdout

def camera_path(name):
    need(name.startswith(CAM) and all(re.fullmatch(r'[A-Za-z0-9_.+-]+',x) and x not in ('.','..') for x in name.split('/')),'Unexpected camera path: '+name)
    need(name.endswith(('.c','.h')) or Path(name).name in ('Kconfig','Makefile'),'Non-source change: '+name)
    return name

def tree_read(tree,name):
    camera_path(name);p=tree/name
    need(p.resolve()==tree.resolve()/name,'Redirected source: '+name)
    return read_regular(p,SOURCE_CAP)

def changed_paths(tree):
    rows=git(tree,'diff','--name-only','-z').decode().split('\0')
    need(rows[-1]=='' and len(rows)>1,'Empty/malformed R20 source delta')
    names=[camera_path(n) for n in rows[:-1]]
    need(len(names)==len(set(names)) and len(names)<=100,'Unexpected changed-source set')
    return names

def compare(base,ov,dvs):
    if dvs is None:return 'MISSING_DVS_SOURCE'
    if dvs==ov:return 'ALREADY_IDENTICAL_TO_OV_R20'
    if dvs==base:return 'SAME_OV_INDEX_BASE_REVIEW_COMMON_FIX'
    return 'DIVERGENT_REVIEW_DVS_SPECIFIC_CHANGES'

def add(files,name,raw):
    need(name not in files and len(raw)<=CAP and sum(map(len,files.values()))+len(raw)<=CAP,'Archive cap/duplicate: '+name)
    files[name]=raw

def collect(ovtree,dvstree,patch):
    need(git(ovtree,'rev-parse','HEAD').decode().strip()==HEAD and git(dvstree,'rev-parse','HEAD').decode().strip()==HEAD,'Unexpected source HEAD')
    need(git(ovtree,'diff','--binary')==patch,'Current R20 source delta differs from accepted patch')
    files={};rows={}
    add(files,'r20-accepted.patch',patch)
    # Only the changed camera sources from the exact accepted R20 patch.
    # No automatic merge: DVS-specific CSI and sensor contracts differ.
    for name in changed_paths(ovtree):
        base=git(ovtree,'show',':'+name)
        need(len(base)<=SOURCE_CAP,'Index source too large')
        ov=tree_read(ovtree,name)
        p=dvstree/name
        need(not p.is_symlink(),'Redirected DVS source: '+name)
        dvs=tree_read(dvstree,name) if p.exists() else None
        rel=name[len(CAM):]
        add(files,'ov-index/'+rel,base);add(files,'ov-r20/'+rel,ov)
        if dvs is not None:add(files,'dvs/'+rel,dvs)
        rows[rel]={'classification':compare(base,ov,dvs),'ov_index':sha(base),'ov_r20':sha(ov),'dvs':None if dvs is None else sha(dvs)}
    # Sensor-specific DVS code and actual build selection for compatibility review.
    for suffix in ('sensor/module_framework/cis/is-cis-s5krc1s.c',
                   'sensor/module_framework/cis/is-cis-s5krc1s.h',
                   'sensor/module_framework/cis/Makefile',
                   'sensor/module_framework/cis/Kconfig','Makefile','Kconfig'):
        path=CAM+suffix
        p=dvstree/path
        if not p.exists():
            rows['DVS_EXTRA:'+suffix]={'classification':'NOT_PRESENT'}
            continue
        raw=tree_read(dvstree,path)
        if 'dvs/'+suffix not in files:add(files,'dvs/'+suffix,raw)
        rows['DVS_EXTRA:'+suffix]={'sha256':sha(raw)}
    need('dvs/sensor/module_framework/cis/is-cis-s5krc1s.c' in files,'DVS CIS source absent')
    need(git(ovtree,'diff','--binary')==patch,'R20 source changed during collection')
    # Recorded source comparison only; not evidence that old DVS binary includes these fixes.
    return files,rows

def archive(path,files,manifest):
    payload=dict(files)
    need('manifest.json' not in payload,'Reserved manifest name')
    manifest=dict(manifest,files={n:[len(b),sha(b)] for n,b in files.items()})
    payload['manifest.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for name,data in payload.items():z.writestr(name,data)
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None and len(z.namelist())==len(payload) and set(z.namelist())==set(payload)
             and all(z.read(n)==b for n,b in payload.items()),'Archive roundtrip failed')

def main():
    if len(sys.argv)!=1:raise SystemExit('Usage: python3 -I e850-prepare-dvs-compatibility.py')
    need(os.geteuid()!=0,'Run as ordinary WSL user')
    work=Path(tempfile.mkdtemp(prefix='e850-dvs-compatibility-'+time.strftime('%Y%m%d-%H%M%S')+'-',dir=P))
    session=work/'session.log'
    with session.open('x',encoding='utf-8',buffering=1) as f:
        def note(x): print(x,flush=True);print(x,file=f,flush=True)
        try:
            success(checked(P/LOG,LOG_SHA,8192))
            eth={}
            for name,(size,digest) in ETH.items():
                raw=checked(ETH_DIR/name,digest)
                need(len(raw)==size,'Ethernet module size mismatch')
                eth[name]=raw
            archive(work/'ethernet-host-only.zip',eth,{'kind':'HOST_ONLY_NOT_FOR_INSTALL','load_order':['smsc.ko','smsc95xx.ko'],'board_runtime':'NOT_RUN'})
            note('ETHERNET_CANDIDATE_PACKAGE_READY_NOT_FOR_INSTALL')
            for name,digest in DVS_FILES.items():checked(DVS/name,digest)
            checked(R20/'raw-exposure-candidate/fimc-is.ko',R20_KO)
            patch=checked(R20/'raw-exposure-candidate/raw-exposure.patch',R20_PATCH,CAP)
            files,rows=collect(R20/'vendor-src',DVS/'dvs-src',patch)
            for name,details in rows.items():note('SOURCE '+name+' '+json.dumps(details,sort_keys=True))
            archive(work/'dvs-source-comparison.zip',files,{'kind':'PRIVATE_SOURCE_COMPARISON_NOT_A_PATCH_TO_APPLY','source_head':HEAD,'r20_patch_sha256':R20_PATCH,'comparison':rows})
            note('DVS_SOURCE_COMPARISON_READY; no source edits or build; no board I/O')
            rc=0
        except Exception as e:
            note('STOP: '+str(e));rc=1
        note('RESULT '+str(work)+'.zip')
    # A single private result ZIP, also on STOP. Keep Ethernet binaries separate
    # in the local work directory rather than retransmitting them to the assistant.
    results={'session.log':read_regular(session,CAP)}
    evidence=work/'dvs-source-comparison.zip'
    if evidence.exists():results[evidence.name]=read_regular(evidence,CAP)
    archive(Path(str(work)+'.zip'),results,{'kind':'PRIVATE_HOST_RESULT','rc':rc})
    return rc

if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Actual evidence replay and synthetic package/symbol/receiver tests only."""
import ast, io, json, os, re, shutil, subprocess, tarfile, tempfile, types, zipfile, hashlib
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;D=HERE/'ov_resume'
def load(p):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);return m
n=load(HERE/'e850-gpu-resolve-drm.py');prev=load(HERE/n.PREV);s=load(D/'e850-stage-ov-trial.py');f=load(HERE/'e850-functional-preflight.py');r=load(HERE/'e850-ov-runtime-controller.py')
want,needed,rows=prev.actual((HERE/prev.EVID).read_bytes());raw=(HERE/n.PRIOR).read_bytes();report,k=n.previous(raw,prev,want,needed);assert len(n.records(k))==1885 and report['dependencies']['missing_direct_names']==[n.LINK]
remaining,prior=r.actual_stage((HERE/f.PRIOR).read_bytes());p=load(D/'e850-prepare-ov-acceptance.py');ov,prof,plan=p.staged((D/p.STAGE_ZIP).read_bytes(),(D/p.RELEASE).read_bytes());staged={**remaining,**ov};assert k.startswith(prior) and len(staged)==19
base=load(D/'e850-platform-acceptance.py');promote=load(D/'e850-promote-platform-default.py');old=load(D/s.OLD)
with zipfile.ZipFile(D/'e850-autonomous-trial-20261212-014705-9c58b9.zip') as z:mf=json.loads(z.read('deployment-manifest.json'))
with zipfile.ZipFile(D/'e850-boot-core-20261212-184609-658blt5q.zip') as z:installed=json.loads(z.read('installed-service/startup-plan.json'))
required=tuple(v['name'] for v in installed['modules'])+('e850_tmu_init_read',);promote.LAST=old.LAST;promote.KMSG_SHA=old.START_SHA
neg=0
def reject(fn):
    global neg
    try:fn()
    except (RuntimeError,ValueError,FileExistsError,KeyError,tarfile.TarError):neg+=1
    else:raise AssertionError('expected rejection')
reject(lambda:n.previous(raw[:-1],prev,want,needed));reject(lambda:n.records(b'6,0,0,-;test\n6,2,1,-;test\n'))
def ar(name,b):
    h=f'{name+"/":<16}{0:<12}{0:<6}{0:<6}{"100644":<8}{len(b):<10}`\n'.encode();assert len(h)==60
    return h+b+(b'\n' if len(b)%2 else b'')
def make(data,link=n.DRM,extra=None):
    p='usr/lib/aarch64-linux-gnu/';b=io.BytesIO()
    with tarfile.open(fileobj=b,mode='w:xz') as t:
        m=tarfile.TarInfo('./'+p+n.DRM);m.size=len(data);t.addfile(m,io.BytesIO(data));m=tarfile.TarInfo('./'+p+n.LINK);m.type=tarfile.SYMTYPE;m.linkname=link;t.addfile(m)
        if extra:
            m=tarfile.TarInfo(extra);m.size=1;t.addfile(m,io.BytesIO(b'x'))
    return b'!<arch>\n'+ar('debian-binary',b'2.0\n')+ar('data.tar.xz',b.getvalue())
elf=b'\x7fELF\x02\x01'+b'\0'*10+b'\x03\0\xb7\0'+b'\0'*60
assert n.unpack(make(elf))==elf
reject(lambda:n.unpack(make(elf,link='/etc/passwd')));reject(lambda:n.unpack(make(elf,extra='../escape')));reject(lambda:n.unpack(make(elf,extra='usr/lib/aarch64-linux-gnu/'+n.DRM)));reject(lambda:n.unpack(make(b'not ELF')))
# Static versioned-symbol matching, strong unresolved versus weak unresolved.
mali=([n.LINK],[],[('GLOBAL','DEFAULT','UND','drmGetVersion'),('GLOBAL','DEFAULT','UND','drmFoo@VER'),('WEAK','DEFAULT','UND','drmWeak')]);drm=(['libc.so.6'],[n.LINK],[('GLOBAL','DEFAULT','12','drmGetVersion'),('GLOBAL','DEFAULT','12','drmFoo@@VER')]);q=n.match_drm(mali,drm);assert len(q['matched_drm_imports'])==2 and q['unresolved_weak_drm_imports']==['drmWeak']
reject(lambda:n.match_drm(mali,(['libc.so.6'],[n.LINK],drm[2][:1])));reject(lambda:n.match_drm(mali,(['libc.so.6'],['other.so'],drm[2])));reject(lambda:n.match_drm(mali,(['libunknown.so'],[n.LINK],drm[2])))
code=n.target(prev,promote,base,installed['bootargs'],mf,required,old.BOOT,staged,prof,k,want,needed,'/run/fixture-files',n.ident(elf));compile(code,'target','exec');assert b'GPU_DRM_PRIVATE_DEPENDENCY_READY_NOT_EXECUTED' in code and b'DEP_LAST=1884' in code
# Reuse previous receiver with the new one-member manifest, not a Mali payload.
def mock_receiver(h,stage,expected,boot,mf):
    return 'MANIFEST='+repr(mf)+'\n'+'''def receiver_fixture():
    need(not any(Path('/sys/module',n).exists() for n in ('fimc_is','is_cis_ov5647','is_cis_s5krc1s')),'Camera already loaded')
    need(len(names)==3 and set(names)==set(MANIFEST)|{'manifest.json'} and all(m.isfile() for m in ms),'Unexpected archive members')
'''
with tempfile.TemporaryDirectory() as td:
    root=Path(td);path=root/'packet.tar.gz'
    with patch.object(s,'NAMES',{n.DRM}):manifest=s.bundle(path,{n.DRM:elf})
    with patch.object(prev,'MEMBER',n.DRM):
        recv=prev.receiver(s,types.SimpleNamespace(receiver=mock_receiver),None,'/run/fixture','args','boot',manifest);assert 'MANIFEST='+repr(manifest)+'\n' in recv and 'Existing OV not idle' in recv and 'len(names)==len(MANIFEST)+1' in recv;compile(recv,'receiver','exec')
        reject(lambda:prev.receiver(s,types.SimpleNamespace(receiver=mock_receiver),None,'/run/fixture','args','boot',{}))
    assert prev.MEMBER=='mali-runtime.tar'
    tree=ast.parse(n.TARGET);defs=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name in ('dependency_absent','place_dep','verify_dep')];dest=root/'new';ns=dict(P=Path,DEP_DEST=str(dest),DEP_FILE=n.DRM,DEP_LINK=n.LINK,DEP_ID=n.ident(elf),need=n.need,os=os,shutil=shutil,ident=lambda p:n.ident(Path(p).read_bytes()),ident_bytes=n.ident,syncdir=lambda p:None)
    exec(compile(ast.Module(body=defs,type_ignores=[]),'place fixture','exec'),ns);ns['place_dep'](elf);assert (dest/n.DRM).read_bytes()==elf and os.readlink(dest/n.LINK)==n.DRM;reject(lambda:ns['place_dep'](elf));assert (dest/n.DRM).read_bytes()==elf
    # Native host readelf parser smoke using already installed ELF; not ARM ABI.
    if shutil.which('readelf'):
        p=Path('/lib/x86_64-linux-gnu/libc.so.6');
        if p.exists(): assert n.elf(p)[2]
print('ACTUAL_GPU_STAGE_AND_19_MANIFEST_REPLAY_PASS; actual seq0..1884; SYNTHETIC_DEB_SYMBOL_RECEIVER_PLACE_PASS; rejects',neg)

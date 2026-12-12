#!/usr/bin/env python3
"""Replay actual GPU report/prior manifests and test only local synthetic data."""
import ast, hashlib, importlib.util, io, json, os, re, shutil, tarfile, tempfile, types, zipfile
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;D=HERE/'ov_resume'
def load(p):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);return m
n=load(HERE/'e850-stage-gpu-runtime.py');s=load(D/'e850-stage-ov-trial.py');f=load(HERE/'e850-functional-preflight.py');r=load(HERE/'e850-ov-runtime-controller.py')
actual=(HERE/n.EVID).read_bytes();want,needed,rows=n.actual(actual);assert len(want)==5 and len(n.LINKS)==10 and 'libdrm.so.2' in needed and 'libmali.so.0' not in needed
remaining,k=r.actual_stage((HERE/f.PRIOR).read_bytes());p=load(D/'e850-prepare-ov-acceptance.py');ov,prof,plan=p.staged((D/p.STAGE_ZIP).read_bytes(),(D/p.RELEASE).read_bytes());staged={**remaining,**ov};assert len(staged)==19
base=load(D/'e850-platform-acceptance.py');promote=load(D/'e850-promote-platform-default.py');old=load(D/s.OLD);assert n.sha(Path(s.__file__).read_bytes())==n.STAGE
with zipfile.ZipFile(D/'e850-autonomous-trial-20261212-014705-9c58b9.zip') as z:mf=json.loads(z.read('deployment-manifest.json'))
with zipfile.ZipFile(D/'e850-boot-core-20261212-184609-658blt5q.zip') as z:installed=json.loads(z.read('installed-service/startup-plan.json'))
required=tuple(v['name'] for v in installed['modules'])+('e850_tmu_init_read',);promote.LAST=old.LAST;promote.KMSG_SHA=old.START_SHA
code=n.target(promote,base,installed['bootargs'],mf,required,old.BOOT,staged,prof,k,want,needed,'/run/fixture-files');compile(code,'target','exec');assert b'GPU_PRIVATE_RUNTIME_STAGED_NOT_EXECUTED' in code and b'open(\'/dev/mmcblk0boot1\',\'rb\'' in code
negative=0
def reject(fn):
    global negative
    try:fn()
    except (RuntimeError,ValueError,FileExistsError,KeyError,tarfile.TarError):negative+=1
    else:raise AssertionError('expected rejection')
reject(lambda:n.actual(actual[:-1]))
synthetic={name:b'\x7fELF'+name.encode() for name in want};ids={name:n.bid(b) for name,b in synthetic.items()}
def package(data,links,extra=None):
    inner=io.BytesIO()
    with tarfile.open(fileobj=inner,mode='w:xz') as t:
        for name,b in data.items():
            m=tarfile.TarInfo('lib/aarch64-linux-gnu/'+name);m.size=len(b);t.addfile(m,io.BytesIO(b))
        for name,v in links.items():
            m=tarfile.TarInfo('lib/aarch64-linux-gnu/'+name);m.type=tarfile.SYMTYPE;m.linkname=v;t.addfile(m)
        if extra:
            m=tarfile.TarInfo(extra);m.size=1;t.addfile(m,io.BytesIO(b'x'))
    outer=io.BytesIO();b=inner.getvalue()
    with tarfile.open(fileobj=outer,mode='w:') as t:
        m=tarfile.TarInfo('./mali.tar.xz');m.size=len(b);t.addfile(m,io.BytesIO(b))
    return outer.getvalue()
raw=package(synthetic,n.LINKS);assert n.select(raw,ids,n.LINKS)==synthetic
reject(lambda:n.select(package({**synthetic,'libmali.so.0.38.0':b'bad'},n.LINKS),ids,n.LINKS));reject(lambda:n.select(package(synthetic,{**n.LINKS,'libmali.so':'../../etc/passwd'}),ids,n.LINKS));reject(lambda:n.select(package(synthetic,n.LINKS,'../escape'),ids,n.LINKS));reject(lambda:n.select(package(synthetic,n.LINKS,'lib/aarch64-linux-gnu/libmali.so.0.38.0'),ids,n.LINKS));reject(lambda:n.select(package(synthetic,{k:v for k,v in n.LINKS.items() if k!='libmali.so'}),ids,n.LINKS))
# Test reuse of the previously successful stage receiver adapter on the exact
# known source anchors, using a mock lower-level receiver (no ACM or PowerShell).
def mock_receiver(h,stage,expected,boot,mf):
    return 'MANIFEST='+repr(mf)+'\n'+'''def receiver_fixture():
    need(not any(Path('/sys/module',n).exists() for n in ('fimc_is','is_cis_ov5647','is_cis_s5krc1s')),'Camera already loaded')
    need(len(names)==3 and set(names)==set(MANIFEST)|{'manifest.json'} and all(m.isfile() for m in ms),'Unexpected archive members')
'''
with tempfile.TemporaryDirectory() as td:
    root=Path(td);path=root/'packet.tar.gz'
    with patch.object(s,'NAMES',{n.MEMBER}):manifest=s.bundle(path,{n.MEMBER:raw})
    recv=n.receiver(s,types.SimpleNamespace(receiver=mock_receiver),None,'/run/fixture','args','boot',manifest);assert 'MANIFEST='+repr(manifest)+'\n' in recv and 'Existing OV not idle' in recv and 'len(names)==len(MANIFEST)+1' in recv and s.NAMES!=set(manifest)
    compile(recv,'receiver','exec')
    reject(lambda:n.receiver(s,types.SimpleNamespace(receiver=mock_receiver),None,'/run/fixture','args','boot',{}))
    # Exercise exact target place() with temporary paths only, no device calls.
    tree=ast.parse(n.TARGET);defs=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name in ('place','syncdir','ident_bytes')]
    dest=root/'new';ns=dict(P=Path,DEST=str(dest),LIBS=ids,LINKS=n.LINKS,need=n.need,re=re,os=os,hashlib=hashlib,ident=lambda p:n.bid(Path(p).read_bytes()),temps=lambda:None,absent=lambda:n.need(not os.path.lexists(dest),'exists'))
    exec(compile(ast.Module(body=defs,type_ignores=[]),'place fixture','exec'),ns);mon=types.SimpleNamespace(drain=lambda:None)
    ns['place'](synthetic,mon);assert all((dest/name).read_bytes()==b for name,b in synthetic.items()) and all(os.readlink(dest/name)==v for name,v in n.LINKS.items())
    reject(lambda:ns['place'](synthetic,mon));assert all((dest/name).read_bytes()==b for name,b in synthetic.items())
print('ACTUAL_GPU_REPORT_AND_19_STAGED_IDENTITIES_PASS; SAVED_GUARD_COMPILE_PASS; SYNTHETIC_TAR_LINKS_RECEIVER_PLACE_PASS; rejects',negative)

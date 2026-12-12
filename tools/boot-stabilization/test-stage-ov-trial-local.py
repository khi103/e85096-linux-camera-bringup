#!/usr/bin/env python3
"""Offline regression: actual result/text/guard inputs, synthetic tar/receiver/write paths."""
import importlib.util,io,json,pathlib,tarfile,tempfile,types,zipfile,binascii,ast,os
from unittest.mock import patch
P=pathlib.Path(__file__).resolve().parent

def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
s=load('stage',P/'e850-stage-ov-trial.py')
raw=(P/s.PRIOR).read_bytes();k=s.prior(raw);assert len(k)==s.SIZE
with zipfile.ZipFile(P/s.RELEASE) as z:
    meta=json.loads(z.read('trial-profiles/manifest.json'));assert meta['kind']=='HOST_ONLY_NOT_FOR_INSTALL'
    b=json.loads(z.read('trial-profiles/'+s.OV+'boot-profile.json'));pl=json.loads(z.read('trial-profiles/'+s.OV+'startup-plan.json'))
    assert b['linux_args']==pl['bootargs'];assert len(pl['modules'])==21
    txt={n[len('trial-profiles/'):]:z.read(n) for n in z.namelist() if n.startswith('trial-profiles/') and n!='trial-profiles/manifest.json'}
    for n,data in txt.items():assert s.ident(data)==meta['files'][n]
    assert meta['files'][s.OV+'fimc-is.ko']==[7640824,'1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403']
    assert meta['files'][s.OV+'camera.dtb']==[161460,'d4f762d8494c1f65bce0f64903f3768622eddfcba08662fa7848ff731adf655c']
# Synthetic tar using the actual text contracts with stand-in binary data.
files={n:txt.get(n,('fixture:'+n).encode()) for n in meta['files']}
b['boot_files'][1].update(bytes=len(files[s.OV+'camera.dtb']),sha256=s.sha(files[s.OV+'camera.dtb']),crc32=f"{binascii.crc32(files[s.OV+'camera.dtb'])&0xffffffff:08x}")
p=next(v for v in pl['modules'] if v['name']=='fimc_is');p.update(bytes=len(files[s.OV+'fimc-is.ko']),sha256=s.sha(files[s.OV+'fimc-is.ko']))
files[s.OV+'snapshot.ko']=b'x'*16712;pl['snapshot_sha']=s.sha(files[s.OV+'snapshot.ko']);files[s.OV+'boot-profile.json']=json.dumps(b).encode();files[s.OV+'startup-plan.json']=json.dumps(pl).encode()
meta['files']={n:s.ident(v) for n,v in files.items()};mf=json.dumps(meta).encode()
def tar(f):
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w:gz') as t:
        for n,v in f.items():m=tarfile.TarInfo(n);m.size=len(v);t.addfile(m,io.BytesIO(v))
    return buf.getvalue()
def record(f):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for n,v in f.items():z.writestr('trial-profiles/'+n,v)
    return buf.getvalue()
pkg=tar({**files,'manifest.json':mf});rec=record({**files,'manifest.json':mf})
with patch.object(s,'TAR_SHA',s.sha(pkg)),patch.object(s,'RELEASE_SHA',s.sha(rec)):
    f,prof=s.profile(pkg,rec);assert set(f)==s.NAMES
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'payload.tar.gz';manifest=s.bundle(p,f);assert set(manifest)==s.NAMES
        try:s.bundle(p,f)
        except FileExistsError:pass
        else:raise AssertionError('overwrite')
    for bad in [pkg[:-2],b'wrong']:
        try:s.profile(bad,rec)
        except RuntimeError:pass
        else:raise AssertionError('bad pkg')
    try:s.profile(pkg,b'wrong')
    except RuntimeError:pass
    else:raise AssertionError('bad record')
# Recompose using actual archived guard source and deployment manifest.
base=load('base',P/'live-helpers/e850-platform-acceptance.py');promote=load('promote',P/'live-helpers/e850-promote-platform-default.py');old=load('old',P/s.OLD)
assert s.sha((P/'live-helpers/e850-platform-acceptance.py').read_bytes())=='dbbf4698dc7eefb373d6ff20bf9d70c119a9328c40450b0e6b02f463d300c683'
assert s.sha((P/'live-helpers/e850-promote-platform-default.py').read_bytes())==old.PROMOTE_SHA
with zipfile.ZipFile(P/'core-reference/e850-autonomous-trial-20261212-014705-9c58b9.zip') as z:deploy=json.loads(z.read('deployment-manifest.json'))
with zipfile.ZipFile(P/'e850-boot-core-20261212-184609-658blt5q.zip') as z:plan=json.loads(z.read('installed-service/startup-plan.json'))
required=tuple(v['name'] for v in plan['modules'])+('e850_tmu_init_read',)
promote.LAST=old.LAST;promote.KMSG_SHA=old.START_SHA
code=s.target(old,promote,base,plan['bootargs'],deploy,required,f,prof,'/run/fixture-files');compile(code,'target','exec');assert b'LIVE_LAST=1852' in code and b'OV_SIDE_BY_SIDE_STAGED_NOT_ACTIVATED' in code
# Exercise adapted receiver using representative exact old-source anchors.
def receiver(h,stage,expected,boot,mf):
    return 'MANIFEST='+repr(mf)+'\n'+'''def fixture():
    need(not any(Path('/sys/module',n).exists() for n in ('fimc_is','is_cis_ov5647','is_cis_s5krc1s')),'Camera already loaded')
    need(len(names)==3 and set(names)==set(MANIFEST)|{'manifest.json'} and all(m.isfile() for m in ms),'Unexpected archive members')
'''
res=s.receiver(types.SimpleNamespace(receiver=receiver),None,'/run/fixture','args','boot',manifest);compile(res,'receiver','exec');assert "len(names)==len(MANIFEST)+1" in res and 'Existing OV not idle' in res and 'Camera already loaded' not in res
for bad in (dict(manifest,authorized=[1,'x']),{k:v for k,v in manifest.items() if k!='snapshot.ko'}):
    try:s.receiver(types.SimpleNamespace(receiver=receiver),None,'/run/fixture','args','boot',bad)
    except RuntimeError:pass
    else:raise AssertionError('unsafe receiver manifest')
try:s.prior(raw[:-10])
except RuntimeError:pass
else:raise AssertionError('wrong prior')
print('ACTUAL_GPU_RESULT_AND_PROFILE_TEXT_PASS; SYNTHETIC_TAR_RECEIVER_AND_ACTUAL_GUARD_COMPILE_PASS; 7 rejection cases; WSL/PS/TARGET NOT RUN')

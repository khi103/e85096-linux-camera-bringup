#!/usr/bin/env python3
"""Actual archive/guard replay; synthetic candidate bytes and transport/write tests."""
import importlib.util,io,json,pathlib,tarfile,tempfile,types,zipfile,binascii,ast,os,re
from unittest.mock import patch
P=pathlib.Path(__file__).resolve().parent; D=P/'ov_resume'
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
n=load('remaining',P/'e850-stage-remaining.py');s=load('stage',D/'e850-stage-ov-trial.py')
assert n.sha((D/'e850-stage-ov-trial.py').read_bytes())==n.STAGE_HELPER_SHA
raw=(D/n.STAGE_ZIP).read_bytes();ovmf,k=n.prior(raw);assert len(k)==n.PREFIX_ID[0]
assert k.startswith(s.prior((D/s.PRIOR).read_bytes()))
with zipfile.ZipFile(D/s.RELEASE) as z:
    original=z.read('trial-profiles/manifest.json');meta=json.loads(original);txt={name[len('trial-profiles/'):]:z.read(name) for name in z.namelist() if name.startswith('trial-profiles/') and name!='trial-profiles/manifest.json'}
    assert all(n.ident(b)==meta['files'][name] for name,b in txt.items())
    assert ovmf=={n.BOOTDIR+'/ov5647.dtb' if name.endswith('/camera.dtb') else n.OPTDIR+'/ov5647/'+name.removeprefix(s.OV) if name.startswith(s.OV) else n.OPTDIR+'/ov5647/e850-residual-trial.service':v for name,v in meta['files'].items() if name.startswith(s.OV) or name==s.UNIT}
    assert meta['files']['profiles/dvs/fimc-is.ko'][1]=='8a882f5c661a777cfe97e3ec118815a1a86608089605b1e010c09d9d46713aa4'
    assert meta['files']['profiles/dvs/is-cis-s5krc1s.ko'][1]=='3aac686f0949fcd8b046854bff4a868a5f1e6325a5420df8c29d4013e368338a'
    assert meta['files']['profiles/dvs/camera.dtb'][1]=='8e0037da7d32b8a08acd5c73551e3113921819e2fea5d19041a4bdee6b8023ac'
# Keep real profile text contracts; substitute synthetic binary members.
files={key:txt.get(key,('fixture:'+key).encode()) for key in meta['files']}
for key in ('ov5647','dvs'):
    pre='profiles/'+key+'/';b=json.loads(files[pre+'boot-profile.json']);pl=json.loads(files[pre+'startup-plan.json']);dt=files[pre+'camera.dtb'];b['boot_files'][1].update(bytes=len(dt),sha256=n.sha(dt),crc32=f'{binascii.crc32(dt)&0xffffffff:08x}')
    for nm,fn in [('fimc_is','fimc-is.ko')]+([('is_cis_s5krc1s','is-cis-s5krc1s.ko')] if key=='dvs' else []):
        v=next(v for v in pl['modules'] if v['name']==nm);v.update(bytes=len(files[pre+fn]),sha256=n.sha(files[pre+fn]))
    files[pre+'snapshot.ko']=b'x'*16712;pl['snapshot_sha']=n.sha(files[pre+'snapshot.ko']);files[pre+'boot-profile.json']=json.dumps(b).encode();files[pre+'startup-plan.json']=json.dumps(pl).encode()
meta['files']={key:n.ident(b) for key,b in files.items()};mf=json.dumps(meta).encode()
def tar(f):
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w:gz') as t:
        for key,v in f.items():m=tarfile.TarInfo(key);m.size=len(v);t.addfile(m,io.BytesIO(v))
    return buf.getvalue()
def record(f):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for key,v in f.items():z.writestr('trial-profiles/'+key,v)
    return buf.getvalue()
pkg=tar({**files,'manifest.json':mf});rec=record({**files,'manifest.json':mf})
old={n.BOOTDIR+'/ov5647.dtb' if key.endswith('/camera.dtb') else n.OPTDIR+'/ov5647/'+key.removeprefix(s.OV) if key.startswith(s.OV) else n.OPTDIR+'/ov5647/e850-residual-trial.service':v for key,v in meta['files'].items() if key.startswith(s.OV) or key==s.UNIT}
negative=0
def reject(fn):
    global negative
    try:fn()
    except (RuntimeError,ValueError,FileExistsError,KeyError):negative+=1
    else:raise AssertionError('expected rejection')
with patch.object(s,'TAR_SHA',s.sha(pkg)),patch.object(s,'RELEASE_SHA',s.sha(rec)):
    f,prof=n.profiles(s,pkg,rec,old);assert set(f)==n.DVS_NAMES
    reject(lambda:n.profiles(s,pkg,rec,{}));reject(lambda:n.profiles(s,pkg[:-1],rec,old));reject(lambda:n.profiles(s,pkg,b'bad',old))
reject(lambda:n.prior(raw[:-1]));reject(lambda:n.destinations(dict(f,authorized=b'bad')));reject(lambda:n.destinations(dict(f,**{'smsc.ko':b'half'})))
with tempfile.TemporaryDirectory() as d:
    home=pathlib.Path(d);per={k:('test/'+k,len(k),n.sha(k.encode())) for k in n.PERIPHERALS}
    for key,(path,size,h) in per.items():p=home/n.BASE_REL/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(key.encode())
    with patch.object(n,'PERIPHERALS',per):
        b,blocked=n.collect_peripherals(home);assert set(b)==set(per) and not blocked
        (home/n.BASE_REL/per['smsc95xx.ko'][0]).write_bytes(b'bad');b,blocked=n.collect_peripherals(home);assert set(blocked)=={'smsc95xx.ko','smsc.ko'} and set(b)==set(per)-set(blocked)
    f.update({key:key.encode() for key in n.PERIPHERALS});f['NOT-AUTHORIZED.txt']=n.HOLD_NOTE
    paths=n.destinations(f);assert paths['camera.dtb']==n.BOOTDIR+'/dvs.dtb' and all(paths[k].startswith(n.OPTDIR+'/peripheral-candidates/') for k in n.PERIPHERALS)
    with patch.object(s,'NAMES',set(f)):
        p=home/'payload.tar.gz';manifest=s.bundle(p,f);reject(lambda:s.bundle(p,f))
        # Exact prior receiver adapter, with source anchors matching the
        # retrieved actual camera receiver. No transport here.
        def receiver(h,stage,expected,boot,mf):
            return 'MANIFEST='+repr(mf)+'\n'+'''def fixture():
    need(not any(Path('/sys/module',n).exists() for n in ('fimc_is','is_cis_ov5647','is_cis_s5krc1s')),'Camera already loaded')
    need(len(names)==3 and set(names)==set(MANIFEST)|{'manifest.json'} and all(m.isfile() for m in ms),'Unexpected archive members')
'''
        code=s.receiver(types.SimpleNamespace(receiver=receiver),None,'/run/fixture','args','boot',manifest);compile(code,'receiver','exec');assert 'Existing OV not idle' in code and 'len(names)==len(MANIFEST)+1' in code
# Actual composed preflight source and installed deployment manifest.
base=load('base',D/'e850-platform-acceptance.py');promote=load('promote',D/'e850-promote-platform-default.py');oldhelper=load('old',D/s.OLD)
assert n.sha((D/'e850-platform-acceptance.py').read_bytes())=='dbbf4698dc7eefb373d6ff20bf9d70c119a9328c40450b0e6b02f463d300c683'
assert n.sha((D/'e850-promote-platform-default.py').read_bytes())==oldhelper.PROMOTE_SHA
with zipfile.ZipFile(D/'e850-autonomous-trial-20261212-014705-9c58b9.zip') as z:deploy=json.loads(z.read('deployment-manifest.json'))
with zipfile.ZipFile(D/'e850-boot-core-20261212-184609-658blt5q.zip') as z:plan=json.loads(z.read('installed-service/startup-plan.json'))
required=tuple(v['name'] for v in plan['modules'])+('e850_tmu_init_read',)
promote.LAST=oldhelper.LAST;promote.KMSG_SHA=oldhelper.START_SHA
code=n.target(s,oldhelper,promote,base,plan['bootargs'],deploy,required,f,prof,'/run/fixture-files',ovmf);compile(code,'target','exec');assert b'LIVE_LAST=1857' in code and b'REMAINING_STAGED_NOT_ACTIVATED' in code and b'open(\'/dev/mmcblk0boot1\',\'rb\'' in code
# Execute only the extracted destination install function against a temporary
# filesystem and a fake monitor. Never execute real target or host commands.
tree=ast.parse(n.TARGET);funcs=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ('syncdir','install')]
with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d);stage=root/'run'/'fixture-files';stage.mkdir(parents=True);boot=root/'boot';opt=root/'opt';boot.mkdir();opt.mkdir();dest={key:str(boot/'dvs.dtb' if key=='camera.dtb' else opt/'dvs'/key if key in n.DVS_NAMES else opt/'peripheral-candidates'/key) for key in f}
    for key,b in f.items():(stage/key).write_bytes(b)
    class FakePath:
        def __new__(cls,*parts):return root/'run' if parts==('/run',) else pathlib.Path(*parts)
    def absent():n.need(not (opt/'dvs').exists() and not (opt/'peripheral-candidates').exists() and not (boot/'dvs.dtb').exists(),'existing')
    import shutil
    ns=dict(P=FakePath,TRANSFER=str(stage),PAYLOAD={key:n.ident(b) for key,b in f.items()},DEST=dest,OPTDIR=str(opt),need=n.need,ident=lambda p:n.ident(pathlib.Path(p).read_bytes()),absent=absent,state=lambda:None,temps=lambda:None,unchanged=lambda:None,os=os,shutil=shutil,json=json)
    exec(compile(ast.Module(body=funcs,type_ignores=[]),'fixture','exec'),ns);mon=types.SimpleNamespace(drain=lambda:None)
    ns['install'](mon);assert all(pathlib.Path(dest[key]).read_bytes()==b for key,b in f.items());reject(lambda:ns['install'](mon));assert all(pathlib.Path(dest[key]).read_bytes()==b for key,b in f.items())
print('ACTUAL_STAGE_PREFIX_AND_ARCHIVED_PROFILE_IDENTITIES_PASS; ACTUAL_GUARD_COMPOSITION_PASS; SYNTHETIC_DVS_AND_PERIPHERAL_TRANSFER_WRITE_PASS; REJECTS',negative)

#!/usr/bin/env python3
"""Actual log, DT and old startup replay; synthetic archives for unavailable binaries."""
import ast,copy,hashlib,importlib.util,io,json,pathlib,tarfile,tempfile,zipfile
root=pathlib.Path(__file__).parent
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=load('trial',root/'e850-prepare-stabilized-trial.py')
d=m.helper('e850-prepare-dvs-profile.py',root);r=m.helper('e850-residual-stabilization.py',root)
p=root/'dvs-profile-inputs/e850-prepare-autonomous-platform.py';assert hashlib.sha256(p.read_bytes()).hexdigest()=='d9563f56afadb38d9833c68aab762942bd7efaaa27feff3cd8f061c2ba008e93';prep=load('old',p)
log=(root/m.LOG).read_bytes();rec=m.record(log);assert set(rec)==set(m.IDENTITIES)
raws={}
with zipfile.ZipFile(root/'e850-residual-stabilization-20261212-142926-yse98dlr.zip') as z:
    assert z.testzip() is None
    for k in m.IDENTITIES:
        raw=z.read(k+'-inactive-ports-candidate.dtb');assert m.identity(raw)==m.IDENTITIES[k]['camera.dtb'];raws[k]=raw
        t=m.camera_properties(r,raw,k);assert t['props']['is_sensor0@14400000/status']=='64697361626c656400' and t['props']['is_sensor2@14420000/status']=='64697361626c656400'
with zipfile.ZipFile(root/'residual-inputs/e850-platform-acceptance-20261212-010659-1c93ae.zip') as z:args_full=json.loads(z.read('boot-input-manifest.json'))['bootargs_trial']
args=d.saved_args((root/'residual-inputs'/d.DEFAULT).read_bytes())
with zipfile.ZipFile(root/'residual-inputs/e850-r3-integration-20261209-134150-bf2663.zip') as z:graph=json.loads(z.read('module-graph.json'))
# Actual graph/old source. Local modules themselves are absent; simulate only
# the two new compact binary byte identities for the packaging test.
plan={'release':d.REL,'bootargs':args_full,'baseline':prep.BASELINE,'builtin':graph['builtin'],'modules':[],'snapshot_sha':prep.SNAP_SHA}
for n in d.ORDER:
    v=graph['modules'][n];x={k:v[k] for k in ('path','bytes','sha256','depends','vermagic','softdep')};x.update(name=n,local=n=='fimc_is')
    if n=='fimc_is':x.update(path='fimc-is.ko',bytes=7640472,sha256=prep.KO_SHA)
    plan['modules'].append(x)
plans={'ov5647':plan,'dvs':copy.deepcopy(plan)};plans['dvs']['bootargs']+=' '+m.MASK
cis=next(v for v in plans['dvs']['modules'] if v['name']=='is_cis_ov5647');cis.update(name='is_cis_s5krc1s',path='is-cis-s5krc1s.ko',bytes=m.CIS[0],sha256=m.CIS[1],local=True)
sources={'ov5647':prep.STARTUP.encode(),'dvs':d.adapt(prep.STARTUP)}
rejects=0
def reject(fn):
    global rejects
    try:fn()
    except (RuntimeError,KeyError,ValueError,FileExistsError):rejects+=1;return
    raise AssertionError('Unexpected acceptance')
reject(lambda:m.record(log+b'x'));reject(lambda:m.camera_properties(r,raws['ov5647'],'dvs'));reject(lambda:m.camera_properties(r,raws['dvs'],'ov5647'))
for k in raws:
    reject(lambda k=k:m.adapt(d,sources[k].replace(b'def rootpath():',b'def wrongroot():'),k))
    code=m.adapt(d,sources[k],k);tree=ast.parse(code);main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main');body=ast.unparse(main)
    assert body.index('state(activate)')<body.index('trial_preflight()')<body.index('paths = files()')<body.index('mon = Monitor()')<body.index('activate_one(')
    assert 'authorized' in body and 'is_symlink' in body and 'not any(' in body
    assert "open('xb')" in code.decode() and 'Kmsg gap/overrun' in code.decode() and 'Temperature STOP' in code.decode()
    if k=='dvs':assert body.index('dvs_crc_guard()')<body.index('Provider readiness timeout') and 'Unexpected DVS CSI override' in code.decode()
    else:assert 'is_cis_ov5647' in body and 'RESIDUAL_OV_DRIVER_INIT_PASS' in body
# Synthetic compact binaries and tar/ZIP with exact manifest schema. Actual
# log and candidate DT bytes stay unchanged; restore constants after fixture.
old_ids=copy.deepcopy(m.IDENTITIES);old_cis=m.CIS;old_zip_sha=m.ZIP_SHA;old_dvs_sha=m.DVS_SHA
try:
    sample={k:b'fixture-'+k.encode() for k in raws};new={}
    for k,ko in sample.items():
        m.IDENTITIES[k]['fimc-is.ko']=m.identity(ko);p,c,u=m.plan_for(d,r,k,plans[k],raws[k],ko,sources[k],args)
        assert p['bootargs'].endswith(' '+m.MASK+' e850.residual_trial='+k) and u.endswith(' e850.residual_trial='+k)
        assert p['trial_camera']==m.camera_properties(r,raws[k],k) and p['modules'][17]['sha256']==m.sha(ko)
        bad=copy.deepcopy(plans[k]);bad['bootargs']+=' x';reject(lambda:m.plan_for(d,r,k,bad,raws[k],ko,sources[k],args))
        bad=copy.deepcopy(plans[k]);bad['modules'][0]['depends']=['absent'];reject(lambda:m.plan_for(d,r,k,bad,raws[k],ko,sources[k],args))
        new[k+'/fimc-is.ko']=ko;new[k+'/camera.dtb']=raws[k]
    new['dvs/is-cis-s5krc1s.ko']=b'fixture-cis';m.CIS=m.identity(new['dvs/is-cis-s5krc1s.ko'])
    with tempfile.TemporaryDirectory() as t:
        path=pathlib.Path(t)/'new.zip';r.archive(path,new,{'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','variants':rec,'saved_profile':'unchanged'});b=path.read_bytes();m.ZIP_SHA=m.sha(b);assert m.latest(b,rec)==new;reject(lambda:m.latest(b+b'!',rec));reject(lambda:m.latest(b,{}))
        dv={k:b'x' for k in ('boot-profile.json','startup-plan.json','startup-dvs.py','fimc-is.ko','snapshot.ko','dvs.dtb')};dv['is-cis-s5krc1s.ko']=new['dvs/is-cis-s5krc1s.ko'];q=pathlib.Path(t)/'dvs.tar.gz';m.write_tar(q,dv);b=q.read_bytes();m.DVS_SHA=m.sha(b);assert m.old_dvs(b)==dv;reject(lambda:m.old_dvs(b+b'!'));reject(lambda:m.write_tar(q,dv));reject(lambda:m.write_tar(pathlib.Path(t)/'bad.tar.gz',{'authorized':b'x'}));reject(lambda:m.write_tar(pathlib.Path(t)/'bad.tar.gz',{'../x':b'x'}))
finally:m.IDENTITIES=old_ids;m.CIS=old_cis;m.ZIP_SHA=old_zip_sha;m.DVS_SHA=old_dvs_sha
assert 'ConditionKernelCommandLine=e850.residual_trial=ov5647' in m.UNIT and 'ConditionPathExists=/opt/e850-residual-trial/ov5647/authorized' in m.UNIT and 'Restart=no' in m.UNIT
print('LOCAL_PASS actual result + both real DTBs + exact previous startup source + actual module graph; synthetic compact/tar/ZIP; '+str(rejects)+' rejection cases; WSL and board not run')

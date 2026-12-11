#!/usr/bin/env python3
"""Actual Ethernet log replay and synthetic git/ZIP regression tests."""
import importlib.util, os, pathlib, subprocess, tempfile, zipfile, json
P=pathlib.Path(__file__).parent
s=importlib.util.spec_from_file_location('compat',P/'e850-prepare-dvs-compatibility.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
raw=(P/m.LOG).read_bytes()
m.success(raw)
def reject(fn):
    try:fn()
    except RuntimeError:return
    raise AssertionError('Expected rejection')
for change in (raw+b'\n',raw.replace(b'BUILD_RC=0',b'BUILD_RC=1',1),raw.replace(b'RESULT smsc95xx',b'STOP: failed')):
    reject(lambda:m.success(change))
for path in ('../bad.c',m.CAM+'../bad.c',m.CAM+'x.bin',m.CAM+'/x.c'):
    reject(lambda:m.camera_path(path))
assert m.compare(b'a',b'b',b'a')=='SAME_OV_INDEX_BASE_REVIEW_COMMON_FIX'
assert m.compare(b'a',b'b',b'b')=='ALREADY_IDENTICAL_TO_OV_R20'
assert m.compare(b'a',b'b',None)=='MISSING_DVS_SOURCE'
assert m.compare(b'a',b'b',b'c')=='DIVERGENT_REVIEW_DVS_SPECIFIC_CHANGES'
def run(tree,*args):
    subprocess.run(['git','-C',str(tree),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
with tempfile.TemporaryDirectory() as d:
    r=pathlib.Path(d);ov=r/'ov';ov.mkdir();run(ov,'init');run(ov,'config','user.email','test@example.invalid');run(ov,'config','user.name','test')
    paths=[m.CAM+'test.c',m.CAM+'sensor/module_framework/cis/is-cis-s5krc1s.c']
    for name in paths:
        p=ov/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'base\n')
    run(ov,'add','.');run(ov,'commit','-m','fixture')
    m.HEAD=m.git(ov,'rev-parse','HEAD').decode().strip()
    dvs=r/'dvs';run(r,'clone',str(ov),str(dvs))
    (ov/paths[0]).write_bytes(b'ov fix\n')
    (dvs/paths[0]).write_bytes(b'dvs variant\n')
    patch=m.git(ov,'diff','--binary')
    files,rows=m.collect(ov,dvs,patch)
    assert rows['test.c']['classification']=='DIVERGENT_REVIEW_DVS_SPECIFIC_CHANGES'
    assert files['ov-index/test.c']==b'base\n' and files['ov-r20/test.c']==b'ov fix\n' and files['dvs/test.c']==b'dvs variant\n'
    assert files['dvs/sensor/module_framework/cis/is-cis-s5krc1s.c']==b'base\n'
    (dvs/paths[0]).write_bytes(b'base\n')
    assert m.collect(ov,dvs,patch)[1]['test.c']['classification']=='SAME_OV_INDEX_BASE_REVIEW_COMMON_FIX'
    (dvs/paths[0]).write_bytes(b'ov fix\n')
    assert m.collect(ov,dvs,patch)[1]['test.c']['classification']=='ALREADY_IDENTICAL_TO_OV_R20'
    (dvs/paths[0]).unlink()
    assert m.collect(ov,dvs,patch)[1]['test.c']['classification']=='MISSING_DVS_SOURCE'
    (dvs/paths[0]).symlink_to(ov/paths[0])
    reject(lambda:m.collect(ov,dvs,patch));(dvs/paths[0]).unlink()
    reject(lambda:m.collect(ov,dvs,patch+b'\n'))
    target=r/'out.zip';m.archive(target,files,{'kind':'fixture'})
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        assert all(z.read(n)==b for n,b in files.items())
        manifest=json.loads(z.read('manifest.json'))
        assert manifest['files']['ov-r20/test.c']==[len(b'ov fix\n'),m.sha(b'ov fix\n')]
    try:m.archive(target,files,{'kind':'fixture'})
    except FileExistsError:pass
    else:raise AssertionError('Expected no overwrite')
    reject(lambda:m.archive(r/'bad.zip',{'manifest.json':b'x'},{}))
    (ov/paths[0]).write_bytes(b'changed\n')
    reject(lambda:m.collect(ov,dvs,patch))
compile((P/'e850-prepare-dvs-compatibility.py').read_text(),'host script','exec')
print('LOCAL_PASS actual success log; synthetic real Git comparison four states, 11 rejection cases plus archive no-overwrite; no WSL, build or target test')

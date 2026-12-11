import ast,copy,hashlib,importlib.util,io,json,tarfile,zipfile
from pathlib import Path
R=Path('/mnt/data');s=importlib.util.spec_from_file_location('candidate',R/'e850-prepare-autonomous-platform.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def get(p):return zipfile.ZipFile(p)
with get(R/(m.GPU+'.zip')) as z:
    assert z.testzip() is None and m.sha((R/(m.GPU+'.zip')).read_bytes())==m.HASHES[m.GPU+'.zip'];a=zipfile.ZipFile(io.BytesIO(z.read('target-result.zip')));assert a.testzip() is None;gpu=json.loads(a.read('acceptance.json'));k=a.read('kernel.kmsg');assert len(k)==164333 and m.sha(k)=='77f8dff937810d6d880cc866419f14ce33fabdcb18439f653186c23c3fe7b206'
    assert list(map(int,__import__('re').findall(rb'(?m)^\d+,(\d+),\d+,',k)))==list(range(2098))
with get(R/(m.CAM+'.zip')) as z:cam=zipfile.ZipFile(io.BytesIO(z.read('target-result.zip'))).read('runtime.log').decode()
with get(R/'e850-inputs'/m.ARCH) as z:graph=json.loads(z.read('module-graph.json'));dts=z.read('source/arch/arm64/boot/dts/exynos/s5e3830-usb.dtsi').decode();assert 'dr_mode = "peripheral";' in dts
with get(R/(m.PRIOR+'.zip')) as z:actual=json.loads(z.read('boot-input-manifest.json'))
assert len(m.plan(graph,cam,gpu))==21 and len(m.GPU_PROPS)==51 and len(m.DEVFREQ_PROPS)==5
for gg,cc,rr in [(graph,cam.replace('HDMI_MODULE_LOADED fb','HDMI_MODULE_LOADED invalid'),gpu),(graph,cam,dict(gpu,runtime_rc=1)),(dict(graph,modules={**graph['modules'],'dpu':dict(graph['modules']['dpu'],depends=['unknown_missing'])}),cam,gpu)]:
    try:m.plan(gg,cc,rr)
    except RuntimeError:pass
    else:raise AssertionError('bad plan accepted')
# Representative packaging fixture only; actual large tar and snapshot reside on user WSL.
files={n:('fixture '+n).encode() for n in actual['files']};mf=copy.deepcopy(actual);mf['files']={n:[len(b),m.sha(b)] for n,b in files.items()}
def tar(data):
    o=io.BytesIO()
    with tarfile.open(fileobj=o,mode='w:gz') as t:
        for n,b in data.items():i=tarfile.TarInfo(n);i.size=len(b);t.addfile(i,io.BytesIO(b))
    return o.getvalue()
raw=tar({**files,'manifest.json':json.dumps(mf).encode()});assert m.inputs(raw,mf)==files
for bad in [tar({**files,'manifest.json':json.dumps(mf).encode(),'extra':b'x'}),tar({**files,'camera/fimc-is.ko':b'bad','manifest.json':json.dumps(mf).encode()})]:
    try:m.inputs(bad,mf)
    except RuntimeError:pass
    else:raise AssertionError('bad input accepted')
snap=b'x'*16712;m.SNAP_SHA=m.sha(snap);out,manifest=m.package(files,mf,graph,cam,gpu,snap);assert manifest['kind'].endswith('NOT_INSTALLED') and not any(n.endswith('/authorized') for n in out);assert 'ConditionKernelCommandLine=e850.platform=1' in m.UNIT and 'Restart=no' in m.UNIT
compile(m.STARTUP,'startup','exec');assert 'NPU_NOT_OBSERVED' in m.STARTUP and 'no role change' in m.STARTUP
assert set(out)==set(manifest['files'])|{'manifest.json'}
with tarfile.open(fileobj=io.BytesIO(tar(out)),mode='r:gz') as t:assert {n:t.extractfile(n).read() for n in t.getnames()}==out
print('ACTUAL_GPU_ARCHIVE_2098_RECORDS_PASS; ACTUAL_ORDER_21_PASS; 3 PLAN_NEGATIVES_PASS; 2 INPUT_NEGATIVES_PASS; SYNTHETIC_PACKAGE_ROUNDTRIP_PASS; STARTUP_COMPILE_PASS; ACTUAL_WSL_AND_SERVICE_NOT_RUN')

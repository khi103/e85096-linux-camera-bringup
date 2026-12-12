#!/usr/bin/env python3
"""Replay exact stored archives and exercise new components without board I/O."""
import gzip,io,json,sys,types,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
D=HERE/'ov_resume'
def load(p):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);return m
n=load(HERE/'e850-ov-transport-plan.py');p=n.load(D/'e850-prepare-ov-acceptance.py',n.PREP_SHA);i=n.load(D/'e850-ov-trial-integration.py',n.INTEGRATION_SHA);r=n.load(D/'e850-resume-camera-capture.py',n.R15_SHA)
i.read_log((D/(n.READY+'.log')).read_bytes())
m,prof,plan=p.staged((D/p.STAGE_ZIP).read_bytes(),(D/p.RELEASE).read_bytes())
raw=(D/'e850-integrated-trial-20261212-004659-ddd6ba.zip').read_bytes();assert n.ident(raw)[1]=='d9644a005fa24dfab51e94df8c4ca9584815fe790afb5f94e0b92b2cab5afe63'
with zipfile.ZipFile(io.BytesIO(raw)) as z:inner=z.read('target-result.zip')
with zipfile.ZipFile(io.BytesIO(inner)) as z:meta=json.loads(z.read('result.json'))
files=n.archive(inner,meta['boot_id'],0);i.verify_cycles([(json.loads(files[f'cycle{x}.json']),files[f'cycle{x}-sample.raw']) for x in range(2)])
# Exact previous capture records have genuine faults despite old raw success.
files['startup.kmsg']=b''.join(b for _,b in p.records(files['kernel.kmsg'])[:100])
def reject(fn,needle):
    try:fn()
    except RuntimeError as e:assert needle in str(e),(needle,str(e));return
    raise AssertionError('Unexpected acceptance '+needle)
reject(lambda:n.verify_success(p,i,plan,files,0),'Archived kernel fault')
reject(lambda:n.archive(inner,n.OLD_BOOT,0),'Result envelope')
reject(lambda:n.archive(inner,meta['boot_id'],1),'Result identity')
reject(lambda:n.verify_success(p,i,plan,files,1),'Runtime STOP')
# Synthetic success is intentionally not actual current board evidence.
synthetic=['E850_QUERY_ONLY_PM_BALANCED','OV5647 chip ID 0x5647','sensor_ov5647_cis_stream_off: stream off','OV5647 chip ID 0x5647','sensor_ov5647_cis_stream_off: stream off']
files['kernel.kmsg']=''.join(f'6,{j},{j},-;{s}\n' for j,s in enumerate(synthetic)).encode();files['startup.kmsg']=files['kernel.kmsg'].splitlines(keepends=True)[0]
markers=['MODULE_LOAD_PASS '+x for x in ['e850_tmu_init_read']+[v['name'] for v in plan['modules']]]+['RESIDUAL_OV_DRIVER_INIT_PASS; capture/display/acceleration/network NOT tested','CAMERA_QUERYCAP_SENSOR_VC0_PASS','RESIDUAL_OV_CYCLE_PASS 0','RESIDUAL_OV_CYCLE_PASS 1','RESIDUAL_OV_TWO_CYCLE_CAPTURE_PASS; CSI timing remains unresolved if overlap nonzero; no promotion','CSI_IRQ_OVERLAP_COUNT 0']+['SENSOR_STREAMOFF_RC0','LEADER_STREAMOFF_RC0','VC0_STREAMOFF_RC0','FINITE_PAIRED_DRAIN_AND_STREAMOFF_PASS']*2
files['runtime.log']=('\n'.join(markers)+'\n').encode();assert n.verify_success(p,i,plan,files,0)==0
bad=dict(files);bad['kernel.kmsg']=files['kernel.kmsg'].replace(b'6,2,2,',b'6,9,2,');reject(lambda:n.verify_success(p,i,plan,bad,0),'Log sequence gap')
bad=dict(files);bad['runtime.log']=files['runtime.log'].replace(b'CSI_IRQ_OVERLAP_COUNT 0',b'CSI_IRQ_OVERLAP_COUNT 1');reject(lambda:n.verify_success(p,i,plan,bad,0),'CSI overlap count')
bad=dict(files);bad['startup.kmsg']=files['startup.kmsg'].replace(b'BALANCED',b'CHANGED');reject(lambda:n.verify_success(p,i,plan,bad,0),'Startup prefix')
bad=dict(files);bad['runtime.log']=files['runtime.log'].replace(b'MODULE_LOAD_PASS fimc_is\n',b'');reject(lambda:n.verify_success(p,i,plan,bad,0),'Startup order')
# Mock stage transport uses actual R15 stage_runner, no real query.
b=n.packet(b'print("synthetic capture")\n',prof['linux_args']);v=n.literals(b,{'FILES','IDS','OLD_BOOT','EXPECTED'});assert v['IDS']=={k:n.ident(x) for k,x in v['FILES'].items()};assert gzip.decompress(gzip.compress(b,mtime=0))==b
calls=[]
# R15 uses .encode() for bound, so exercise a string-like command carrying data.
class Cmd(str):pass
class E:
    def cmd(self,src,*args):
        x=Cmd(repr(args));x.src=src;x.args=args;return x
def q(c,t=45):
    calls.append(c)
    if not isinstance(c,Cmd):return ''
    if c.src==r.APPEND:
        import base64
        _,off,s,h=c.args;data=base64.b64decode(s);assert n.ident(data)[1]==h;return 'RESUME_CHUNK_PASS '+str(off+len(data))+'\n'
    assert c.src==r.UNPACK and c.args[1:]==(len(b),n.ident(b)[1],n.ident(gzip.compress(b,mtime=0))[1]);return 'RESUME_SCRIPT_HASH_PASS '+str(len(b))+' '+n.ident(b)[1]+'\n'
r.stage_runner(E(),q,'/run/e850-transport-mock',b);assert len(calls)>=3
# Unknown ready payload is rejected before reading any device.
reject(lambda:n.verify_ready(p,{},b,m,prof,plan),'Actual prepared payload differs')
# Positive exact-source/manifest check with a synthetic finite helper only.
finite=b'# PAIR_QUEUED CAMERA_BUFFER_PLANES_PASS FINITE_PAIRED_DRAIN_AND_STREAMOFF_PASS SENSOR_STREAMOFF_RC0\n'
payload=p.target(m,prof,finite,n.ident(finite)[1]);actual=n.PAYLOAD_ID;n.PAYLOAD_ID=n.ident(payload)
try:
    ready={'kind':'HOST_ONLY_NOT_FOR_ACTIVATION','runtime':'NOT_RUN','boot_controller':'NOT_IMPLEMENTED','stage_evidence_sha256':n.STAGE_SHA,'staged_files':m,'boot_profile':prof,'module_order':[x['name'] for x in plan['modules']],'finite_id':n.ident(finite),'payload_id':n.PAYLOAD_ID}
    n.verify_ready(p,ready,payload,m,prof,plan)
    reject(lambda:n.verify_ready(p,{**ready,'runtime':'PASS'},payload,m,prof,plan),'Ready manifest differs')
finally:n.PAYLOAD_ID=actual
print('ACTUAL_STAGING_PROFILE_LOG_AND_PRIOR_RAW_REPLAY_PASS; actual old kernel faults rejected')
print('SYNTHETIC_CAPTURE_MARKER_AND_R15_STAGE_RUNNER_MOCK_PASS',len(calls),'calls; 10 rejection tests; no target I/O')

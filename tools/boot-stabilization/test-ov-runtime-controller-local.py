#!/usr/bin/env python3
"""Actual prior stage/capture replay plus synthetic phase sequencing. No board I/O."""
import importlib.util,io,json,sys,tempfile,types,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
D=HERE/'ov_resume'
def load(p):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);return m
c=load(HERE/'e850-ov-runtime-controller.py')
t=load(HERE/'e850-ov-transport-plan.py');p=t.load(D/'e850-prepare-ov-acceptance.py',t.PREP_SHA);i=t.load(D/'e850-ov-trial-integration.py',t.INTEGRATION_SHA)
manifest,k=c.actual_stage((HERE/'e850-stage-remaining-20261212-215347-b9daf5.zip').read_bytes());assert len(manifest)==12 and len(k)==150180
m,prof,plan=p.staged((D/p.STAGE_ZIP).read_bytes(),(D/p.RELEASE).read_bytes());allmf={**manifest,**m}
with zipfile.ZipFile(D/'e850-integrated-trial-20261212-004659-ddd6ba.zip') as z:inner=z.read('target-result.zip')
with zipfile.ZipFile(io.BytesIO(inner)) as z:old=json.loads(z.read('result.json'))
files=t.archive(inner,old['boot_id'],0);i.verify_cycles([(json.loads(files[f'cycle{x}.json']),files[f'cycle{x}-sample.raw']) for x in range(2)])
files['startup.kmsg']=b''.join(b for _,b in p.records(files['kernel.kmsg'])[:100])
def reject(fn,word):
    try:fn()
    except RuntimeError as ex:assert word in str(ex),(word,str(ex));return
    raise AssertionError('Unexpected success '+word)
reject(lambda:t.verify_success(p,i,plan,files,0),'Archived kernel fault')
reject(lambda:c.actual_stage(b'changed'),'archive identity')
# Synthetic success only: real old RAW frames, synthetic new clean markers.
msgs=['E850_QUERY_ONLY_PM_BALANCED','OV5647 chip ID 0x5647','sensor_ov5647_cis_stream_off: stream off','OV5647 chip ID 0x5647','sensor_ov5647_cis_stream_off: stream off']
files['kernel.kmsg']=''.join(f'6,{j},{j},-;{s}\n' for j,s in enumerate(msgs)).encode();files['startup.kmsg']=files['kernel.kmsg'].splitlines(keepends=True)[0]
marks=['MODULE_LOAD_PASS '+x for x in ['e850_tmu_init_read']+[v['name'] for v in plan['modules']]]+['RESIDUAL_OV_DRIVER_INIT_PASS; capture/display/acceleration/network NOT tested','CAMERA_QUERYCAP_SENSOR_VC0_PASS','RESIDUAL_OV_CYCLE_PASS 0','RESIDUAL_OV_CYCLE_PASS 1','RESIDUAL_OV_TWO_CYCLE_CAPTURE_PASS; CSI timing remains unresolved if overlap nonzero; no promotion','CSI_IRQ_OVERLAP_COUNT 0']+['SENSOR_STREAMOFF_RC0','LEADER_STREAMOFF_RC0','VC0_STREAMOFF_RC0','FINITE_PAIRED_DRAIN_AND_STREAMOFF_PASS']*2
files['runtime.log']=('\n'.join(marks)+'\n').encode();boot='12345678-1234-1234-1234-123456789abc'
def pack(rc):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        for n,v in files.items():z.writestr(n,v)
        z.writestr('result.json',json.dumps({'runtime_rc':rc,'boot_id':boot,'records':{n:t.ident(v) for n,v in files.items()}}))
    return b.getvalue()
packet=t.packet(b'print("synthetic capture")\n',prof['linux_args']);c.PACKET_ID=c.ident(packet)
class Mock:
    def __init__(self,denied='',rc=0,fail=''):self.events=[];self.denied=denied;self.rc=rc;self.fail=fail;self.raw=pack(rc)
    def stage_runner(self,e,q,stage,b):self.events.append(('stage',stage));compile(b,'target','exec')
    def approve(self,s):self.events.append(('approve',s));return s!=self.denied
    def q(self,cmd,timeout=45):
        self.events.append(('query',cmd));assert len(cmd.encode())<3200
        if '/capture-target.py --approved' in cmd:
            return f'OV_RUNTIME_RC={self.rc}\nOV_RESULT_ARCHIVE {len(self.raw)} {c.ident(self.raw)[1]}\nOV_PACK_RC=0\n'
        if '-restore/' in cmd:mark='OV_RESTORE_READY_AUTH_REMOVED; no reboot'
        elif '-auth/' in cmd:mark='OV_EXPLICIT_AUTHORIZATION_WRITTEN'
        else:mark='OV_TRANSPORT_READBACK_PASS; no authorization or activation'
        return (mark if self.fail!=mark else 'STOP: mock failure')+'\nOV_PHASE_RC=0\n'
    def read_file(self,e,q,remote,local,size,h):self.events.append(('read',remote));assert c.ident(self.raw)==[size,h];local.write_bytes(self.raw);return self.raw
    def run(self,root,recovery=True,boot_arg=boot,packet_arg=packet):
        result=root/'e850-ov-trial-20261212-220000-abcdef';result.mkdir()
        return c.run_capture(t,p,i,self,None,self.q,self.read_file,self.approve,result,packet_arg,prof,plan,allmf,boot_arg,recovery_confirmed=recovery)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    def run(mock,**kw):
        d=Path(tempfile.mkdtemp(dir=root));return mock.run(d,**kw)
    q=Mock();out=run(q);assert out=={'boot':boot,'csi_overlap':0,'restore_ready':True,'reboot_sent':False};assert [x[1] for x in q.events if x[0]=='approve']==['RUN-STAGED-OV','RESTORE-SAVED-OV']
    q=Mock();reject(lambda:run(q,recovery=False),'recovery HOLD');assert not q.events
    q=Mock();reject(lambda:run(q,boot_arg=c.OLD_BOOT),'Fresh trial');assert not q.events
    q=Mock();reject(lambda:run(q,packet_arg=b'bad'),'packet differs');assert not q.events
    q=Mock(denied='RUN-STAGED-OV');reject(lambda:run(q),'Startup not approved');assert len([x for x in q.events if x[0]=='stage'])==1
    q=Mock(rc=1);reject(lambda:run(q),'Runtime STOP');assert any(x[0]=='read' for x in q.events) and ('approve','RESTORE-SAVED-OV') not in q.events
    q=Mock(denied='RESTORE-SAVED-OV');reject(lambda:run(q),'Restore not approved');assert len([x for x in q.events if x[0]=='stage'])==2
    q=Mock(fail='OV_EXPLICIT_AUTHORIZATION_WRITTEN');reject(lambda:run(q),'Phase failed');assert not any('capture-target.py --approved' in x[1] for x in q.events if x[0]=='query')
print('ACTUAL_STAGE_12_FILE_READBACK_AND_KMSG_REPLAY_PASS; ACTUAL_PRIOR_RAW_PAIR_REPLAY_PASS; old fault rejected')
print('SYNTHETIC_CAPTURE_AUTH_RESULT_RESTORE_ORDER_PASS; 9 rejection cases; no hardware I/O')

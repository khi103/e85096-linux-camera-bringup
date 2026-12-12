#!/usr/bin/env python3
"""Offline assembly of the staged-OV transport and result collector. No board I/O.
Future controller must bind verified recovery, boot, approvals and restore.
"""
import ast, gzip, hashlib, io, json, os, re, sys, tempfile, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
READY='e850-ov-acceptance-_31n2nqw'
STAGE_SHA='fafe8858b8f61f5de82f3a6f2d20506a9b1350f0abf4d787b5e7706357badc0d'
RELEASE_SHA='64e9d42c05d612e4b7919615b500646d17bd30deabc92557a896c147e5ec79b4'
PREP_SHA='7c3516527b66f26ce6044d19a5a801b59b9f7289c19abedd872a301faba54177'
INTEGRATION_SHA='a12a55744182ee3d4b340244be3e6b281a7a55014764cf36a573bf8406a04dad'
R15_SHA='303d351cc2c2581a322c5750c28d730335543c4c87a13fe5c7c635d9cd971f49'
PAYLOAD_ID=[20754,'9cd89836290bf45308c77738b1bbf24520f77efca1e612f514ac0f4bb0899d54']
OLD_BOOT='a14592ab-421e-426a-8aa9-3a5a73070e1f'
ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'

def need(v,m):
    if not v:raise RuntimeError(m)
def ident(b):return [len(b),hashlib.sha256(b).hexdigest()]
def checked(p,limit,identity=None):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p and 0<p.stat().st_size<=limit,'Missing/unsafe '+str(p))
    b=p.read_bytes();need(identity is None or ident(b)==identity,'Identity differs '+str(p));return b
def load(p,h):
    b=checked(p,128*1024);need(ident(b)[1]==h,'Helper hash differs '+p.name)
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m
def literals(b,names):
    out={}
    for n in ast.parse(b).body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in names:
            k=n.targets[0].id;need(k not in out,'Duplicate constant '+k);out[k]=ast.literal_eval(n.value)
    need(set(out)==set(names),'Payload constant inventory');return out

def verify_ready(prep,ready,payload,m,prof,plan):
    need(ident(payload)==PAYLOAD_ID,'Actual prepared payload differs')
    v=literals(payload,{'OLD_BOOT','OPTDIR','EXPECTED','MANIFEST','FINITE','FINITE_ID','EXTRA_FAULT'})
    need(v['OLD_BOOT']==OLD_BOOT and v['OPTDIR']==prep.OPTDIR and v['EXPECTED']==prof['linux_args'] and v['MANIFEST']==m and v['EXTRA_FAULT']==prep.EXTRA_FAULT and v['FINITE_ID']==ident(v['FINITE']),'Payload constant contract')
    need(ready=={'kind':'HOST_ONLY_NOT_FOR_ACTIVATION','runtime':'NOT_RUN','boot_controller':'NOT_IMPLEMENTED','stage_evidence_sha256':STAGE_SHA,'staged_files':m,'boot_profile':prof,'module_order':[x['name'] for x in plan['modules']],'finite_id':v['FINITE_ID'],'payload_id':PAYLOAD_ID},'Ready manifest differs')
    need(prep.target(m,prof,v['FINITE'],v['FINITE_ID'][1])==payload,'Exact payload source reconstruction differs')

PACK=r'''import hashlib,json,os,sys,zipfile
from pathlib import Path as P
def need(v,m):
    if not v:raise RuntimeError(m)
def ident(b):return [len(b),hashlib.sha256(b).hexdigest()]
root=P(__file__).resolve().parent
need(len(sys.argv)==3 and sys.argv[1].isdigit() and 0<=int(sys.argv[1])<=255 and root.parent==P('/run'),'Wrong result collector arguments')
boot=P('/proc/sys/kernel/random/boot_id').read_text().strip();need(boot==sys.argv[2],'Boot changed; no result promotion')
rc=int(sys.argv[1]);records={};out=root/'result.zip'
with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
    def add(p,n,cap):
        if not os.path.lexists(p):return
        need(p.is_file() and p.resolve(strict=True)==p and not p.is_symlink() and 0<p.stat().st_size<=cap,'Evidence path/size '+str(p));b=p.read_bytes();need(sum(v[0] for v in records.values())+len(b)<8*1024*1024-65536,'Evidence exceeds transfer bound; retained locally');records[n]=ident(b);z.writestr(n,b)
    add(root/'runtime.log','runtime.log',2*1024*1024)
    add(root/'kernel.kmsg','kernel.kmsg',8*1024*1024)
    add(P('/run/e850-residual-ov-startup.kmsg'),'startup.kmsg',8*1024*1024)
    for i in range(2):
        d=root/('cycle'+str(i));add(d/'cycle.json',f'cycle{i}.json',65536)
        fs=sorted(d.glob('frame_*.raw'));need(len(fs)<=4,'Unexpected raw count')
        if fs:add(fs[-1],f'cycle{i}-sample.raw',768000)
    z.writestr('result.json',json.dumps({'runtime_rc':rc,'boot_id':boot,'records':records},sort_keys=True))
need(out.stat().st_size<=8*1024*1024,'Result size limit; preserve local evidence')
print('OV_RESULT_ARCHIVE',*ident(out.read_bytes()),flush=True)
'''

TRANSFER=r'''import hashlib,os,sys
from pathlib import Path as P
def need(v,m):
    if not v:raise RuntimeError(m)
def ident(b):return [len(b),hashlib.sha256(b).hexdigest()]
def read(p):return P(p).read_text().strip()
need(len(sys.argv)==2 and sys.argv[1]!=OLD_BOOT and read('/proc/sys/kernel/random/boot_id')==sys.argv[1] and read('/proc/cmdline')==EXPECTED,'Not fresh exact OV trial')
root=P(__file__).resolve().parent;need(os.geteuid()==0 and root.parent==P('/run') and root.resolve(strict=True)==root and any(x[:3]==['tmpfs','/run','tmpfs'] for x in map(str.split,open('/proc/mounts'))),'Not private /run')
need(not os.path.lexists('/opt/e850-residual-trial/ov5647/authorized'),'Unexpected authorization; STOP')
for n,b in FILES.items():
    p=root/n;need(ident(b)==IDS[n] and not os.path.lexists(p),'Unsafe transfer destination '+n)
    with p.open('xb') as f:f.write(b)
    need(ident(p.read_bytes())==IDS[n],'Readback differs '+n)
print('OV_TRANSPORT_READBACK_PASS; no authorization or activation',flush=True)
'''

def packet(payload,expected):
    compile(payload,'exact capture','exec');compile(PACK,'collector','exec')
    files={'capture-target.py':payload,'pack-result.py':PACK.encode()}
    s=''.join(k+'='+repr(v)+'\n' for k,v in dict(OLD_BOOT=OLD_BOOT,EXPECTED=expected,FILES=files,IDS={n:ident(b) for n,b in files.items()}).items())+TRANSFER
    compile(s,'future transport','exec');b=s.encode();need(len(gzip.compress(b,mtime=0))<65536,'R15 transfer bound');return b

def archive(raw,boot,rc):
    need(0<len(raw)<=8*1024*1024 and boot!=OLD_BOOT and type(rc) is int and 0<=rc<=255,'Result envelope contract')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        allowed={'runtime.log','kernel.kmsg','startup.kmsg','cycle0.json','cycle1.json','cycle0-sample.raw','cycle1-sample.raw','result.json'}
        names=z.namelist();need(len(names)==len(set(names)) and set(names)<=allowed and 'result.json' in names and sum(x.file_size for x in z.infolist())<=8*1024*1024,'Result inventory/bound')
        need(z.testzip() is None,'Result CRC');meta=json.loads(z.read('result.json'));need(meta['boot_id']==boot and meta['runtime_rc']==rc and set(names)==set(meta['records'])|{'result.json'},'Result identity')
        files={n:z.read(n) for n in meta['records']};need(all(ident(b)==meta['records'][n] for n,b in files.items()),'Result hash mismatch');return files

def verify_success(prep,integration,plan,files,rc):
    need(rc==0 and set(files)=={'runtime.log','kernel.kmsg','startup.kmsg','cycle0.json','cycle1.json','cycle0-sample.raw','cycle1-sample.raw'},'Runtime STOP/incomplete; preserve evidence')
    t=files['runtime.log'].decode();rows=prep.records(files['kernel.kmsg']);startup=prep.records(files['startup.kmsg']);need(rows[:len(startup)]==startup,'Startup prefix differs')
    pattern=re.compile(plan['fault']+'|'+prep.EXTRA_FAULT,re.I);benign=re.compile(plan['benign']);messages=[b.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace') for _,b in rows]
    need(not any(pattern.search(s) and not benign.search(s) for s in messages),'Archived kernel fault')
    need('STOP:' not in t and 'CHILD_STILL_BLOCKED' not in t and t.splitlines().count('CAMERA_QUERYCAP_SENSOR_VC0_PASS')==1 and all(t.splitlines().count('RESIDUAL_OV_CYCLE_PASS '+str(i))==1 for i in range(2)) and t.splitlines().count('RESIDUAL_OV_TWO_CYCLE_CAPTURE_PASS; CSI timing remains unresolved if overlap nonzero; no promotion')==1,'Capture markers differ')
    need(re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)\s*$',t)==['e850_tmu_init_read']+[v['name'] for v in plan['modules']] and t.splitlines().count('RESIDUAL_OV_DRIVER_INIT_PASS; capture/display/acceleration/network NOT tested')==1,'Startup order differs')
    need(any('E850_QUERY_ONLY_PM_BALANCED' in s for s in messages) and sum('OV5647 chip ID 0x5647' in s for s in messages)>=2 and sum('sensor_ov5647_cis_stream_off: stream off' in s for s in messages)==2,'Chip/PM/streamoff evidence differs')
    for marker in ('SENSOR_STREAMOFF_RC0','LEADER_STREAMOFF_RC0','VC0_STREAMOFF_RC0','FINITE_PAIRED_DRAIN_AND_STREAMOFF_PASS'):need(t.splitlines().count(marker)==2,'Missing cleanup '+marker)
    overlap=sum('start/end overlapped' in s for s in messages);need(re.findall(r'(?m)^CSI_IRQ_OVERLAP_COUNT (\d+)$',t)==[str(overlap)],'CSI overlap count differs')
    integration.verify_cycles([(json.loads(files[f'cycle{i}.json']),files[f'cycle{i}-sample.raw']) for i in range(2)])
    return overlap

def prepare(public,out):
    prep=load(public/'e850-prepare-ov-acceptance.py',PREP_SHA);integ=load(public/'e850-ov-trial-integration.py',INTEGRATION_SHA);r15=load(public/'e850-resume-camera-capture.py',R15_SHA)
    need(callable(r15.stage_runner),'Existing transport helper absent');integ.read_log(checked(public/(READY+'.log'),1024))
    m,prof,plan=prep.staged(checked(public/prep.STAGE_ZIP,2*1024*1024),checked(public/prep.RELEASE,4*1024*1024))
    root=public/READY;need(root.is_dir() and root.resolve(strict=True)==root,'Prepared directory missing/redirected')
    payload=checked(root/'capture-target.py',65536,PAYLOAD_ID);ready=json.loads(checked(root/'ready.json',65536));verify_ready(prep,ready,payload,m,prof,plan)
    print('ACTUAL_PREPARED_PAYLOAD_BYTES_AND_PROFILE_PASS',flush=True)
    b=packet(payload,prof['linux_args']);manifest={'kind':'HOST_ONLY_TRANSPORT_NOT_FOR_ACTIVATION','packet_id':ident(b),'compressed_bytes':len(gzip.compress(b,mtime=0)),'payload_id':PAYLOAD_ID,'expected_args':prof['linux_args'],'saved_env_sha256':ENV_SHA,'r15_sha256':R15_SHA,'activation':'HOLD','restore':'HOLD'}
    for n,v in [('transport-target.py',b),('transport-plan.json',(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode())]:
        with (out/n).open('xb') as f:f.write(v)
    print('OV_TRANSPORT_PACKAGE_READY_NOT_FOR_ACTIVATION',json.dumps(manifest,sort_keys=True),flush=True)

def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user, host only; no arguments');out=Path(tempfile.mkdtemp(prefix='e850-ov-transport-',dir=P));log=out.with_suffix('.log');rc=0
    import contextlib
    with log.open('x',encoding='utf-8',buffering=1) as f,contextlib.redirect_stdout(f):
        try:prepare(P,out)
        except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);rc=1
        print('RESULT',log,flush=True)
    print(log.read_text(),end='');return rc
if __name__=='__main__':sys.exit(main())

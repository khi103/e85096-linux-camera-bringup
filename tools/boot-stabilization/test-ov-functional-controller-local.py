#!/usr/bin/env python3
"""Actual archived evidence replay and mocked controller orchestration, no I/O."""
import copy, io, json, tempfile, types, zipfile
from pathlib import Path
from unittest.mock import patch
D=Path(__file__).resolve().parent; A=D/'ov_resume'
def load(p):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);return m
n=load(D/'e850-ov-functional-trial.py');f=load(D/'e850-functional-preflight.py');cold=f.embedded('cold',f.COLD_SOURCE,f.COLD_SHA);r=f.embedded('runtime',f.RUNTIME_SOURCE,f.RUNTIME_SHA);t=load(D/'e850-ov-transport-plan-single.py');prep=load(A/'e850-prepare-ov-acceptance.py');integration=t.load_integration();promote=load(A/'e850-promote-platform-default.py');base=load(A/'e850-platform-acceptance.py');ins=load(A/'e850-install-autonomous-trial.py')
raw=(D/n.EVIDENCE).read_bytes();record,inv=n.reviewed(raw);n.verify_inventory(inv,copy.deepcopy(inv));assert len(inv)==25 and record['manifest_entries']==19
changed=copy.deepcopy(inv)
for v in changed.values():
    if v.get('bytecode_disassembly'):v['bytecode_disassembly']=__import__('re').sub(r'(<code object [^\n]*? at )0x[0-9a-fA-F]+(, file )',r'\g<1>0x1234\2',v['bytecode_disassembly']);v['code_sha256']='different'
n.verify_inventory(inv,changed)
reject=0
def fails(fn):
    global reject
    try:fn()
    except RuntimeError:reject+=1
    else:raise AssertionError('Expected STOP')
for k,field,val in [('uart_gate','bytecode_disassembly','changed'),('wait_reboot','source','changed'),('query','signature','changed'),('native_map','first_line',0)]:
    c=copy.deepcopy(inv);c[k][field]=val;fails(lambda:n.verify_inventory(inv,c))
fails(lambda:n.reviewed(raw+b'x'))
# Replay actual previous saved-profile UART transcript; no send() exists in this mock.
with zipfile.ZipFile(A/'e850-platform-default-20261212-020352-ba4cf1.zip') as z:
    ep=json.loads(z.read('environment-plan.json'));env=z.read('after-boot1-env.bin');uart=z.read('uart.log').decode(errors='replace');startup=z.read('startup.kmsg')
old,new=ep['old'],ep['new'];expected=record['expected_args'].removesuffix(integration.EXTRA);assert cold.boot_evidence(uart,expected)
class PS:
    returncode=0
    def poll(self):return 0
    def communicate(self,timeout):return b'ORDERLY_REBOOT_REQUEST_SENT',None
class UART:
    def __init__(self,s):self.s=s;self.notes=[]
    def read_uart(self,fd,timeout):v=self.s;self.s='';return v
    def note(self,s):self.notes.append(s)
with patch.object(Path,'is_file',return_value=True),patch.object(n.subprocess,'Popen',return_value=PS()) as pop:
    a=UART(uart);n.passive_restore(a,'guarded test',cold,expected,None);assert 'passive receive only' in a.notes[-1] and pop.call_count==1
    a=UART(uart);bad=PS();bad.returncode=1;bad.poll=lambda:1
    pop.return_value=bad;fails(lambda:n.passive_restore(a,'guarded test',cold,expected,None))
# Actual staged records and manifest, current saved profile, prior actual startup.
m,prof,plan=prep.staged((A/prep.STAGE_ZIP).read_bytes(),(A/prep.RELEASE).read_bytes());rem,k=r.actual_stage((D/f.PRIOR).read_bytes());manifest={**m,**rem};assert len(manifest)==19
with zipfile.ZipFile(A/'e850-autonomous-trial-20261212-014705-9c58b9.zip') as z:mf=json.loads(z.read('deployment-manifest.json'))
required=tuple(v['name'] for v in plan['modules'])+('e850_tmu_init_read',);promote.LAST=cold.LAST;promote.KMSG_SHA=cold.KMSG_SHA
# Mock a new restored boot with the previous actual startup records as fixture.
boot='12345678-1234-1234-1234-123456789abc';restored='22345678-1234-1234-1234-123456789abc'
with zipfile.ZipFile(A/'e850-platform-default-20261212-020352-ba4cf1.zip') as z:inner=z.read('target-result.zip')
with zipfile.ZipFile(io.BytesIO(inner)) as z:
    meta=json.loads(z.read('result.json'));meta['boot']=restored;buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as w:
        for name in ('e850-platform-startup.log','e850-platform-startup.kmsg'):w.writestr(name,z.read(name))
        w.writestr('result.json',json.dumps(meta))
mockinner=buf.getvalue();events=[]
def query(*a):raise AssertionError('Mock must never access board')
a=types.SimpleNamespace();m=types.SimpleNamespace(query=query);ctl=types.SimpleNamespace(samples=lambda *a:None,faults=lambda *a:None)
x=(base,None,None,None,ctl,None,None,m,None,None,a,None,None,old,expected,None,required)
z=(t,r,cold,prep,integration,None,prof,plan,manifest,b'',k);ctx=(z,promote,ins,x,mf,new,env)
def run_code(e,q,r15,stage,src,timeout):
    compile(src,'composed actual source','exec')
    if stage.endswith('-collect'):
        events.append('collect');return 'AUTONOMOUS_ARCHIVE '+str(len(mockinner))+' '+n.sha(mockinner)+'\nAUTONOMOUS_RC=0\n'
    events.append('guard');s=src.decode();assert 'Staged identity changed' in s and 'mon.drain();state();mon.drain()' in s and 'KMSG_SHA='+repr(n.sha(startup)) in s;return 'DEFAULT_GUARD_PASS\nENV_BACKUP 131072 '+n.sha(env)+'\nAUTONOMOUS_RC=0\n'
def read_file(e,q,remote,local,size,h):
    b=env if remote.endswith('boot1-env.bin') else mockinner;assert len(b)==size and n.sha(b)==h;local.write_bytes(b);return b
with tempfile.TemporaryDirectory() as td:
    p=Path(td);(p/'restored-boot.json').write_text(json.dumps({'boot':restored,'args':expected}))
    with patch.object(f,'native',return_value=restored),patch.object(ins,'run_code',side_effect=run_code),patch.object(promote,'read_file',side_effect=read_file):n.collect_restored(f,ctx,p,boot)
    assert events==['collect','guard'] and (p/'after-boot1-env.bin').read_bytes()==env
# Parent orchestration: explicit approval first, no restore after capture failure.
class Dummy:
    def __init__(self):self.host_guard=lambda:events.append('guard');self.LOG=None
r20=types.SimpleNamespace(uart_preflight=lambda *a:events.append('uart_preflight'));a=Dummy();m=types.SimpleNamespace(query=query);x=(base,r20,None,None,ctl,None,None,m,None,None,a,None,None,old,expected,None,required);ctx=(z,promote,ins,x,mf,new,env)
with tempfile.TemporaryDirectory() as td:
    p=Path(td);(p/'trial-boot.json').write_text(json.dumps({'boot':boot,'args':prof['linux_args']}))
    def child(args,check):events.append(args[args.index('--uart')+1])
    def capture(*args,**kw):events.append('capture');raise RuntimeError('synthetic capture fault')
    events.clear()
    with patch.object(n,'context',return_value=(f,ctx)),patch.object(n,'confirm',return_value=False),patch.object(n.subprocess,'run',side_effect=child):fails(lambda:n.session(p,None));assert events==[]
    with patch.object(n,'context',return_value=(f,ctx)),patch.object(n,'confirm',return_value=True),patch.object(f,'native',return_value=boot),patch.object(n.subprocess,'run',side_effect=child),patch.object(r,'run_capture',side_effect=capture):fails(lambda:n.session(p,None));assert 'capture' in events and 'restore' not in events
    events.clear()
    with patch.object(n,'context',return_value=(f,ctx)),patch.object(n,'confirm',return_value=True),patch.object(f,'native',return_value=boot),patch.object(n.subprocess,'run',side_effect=child),patch.object(r,'run_capture',return_value={'boot':boot,'restore_ready':True,'reboot_sent':False,'csi_overlap':2}),patch.object(n,'collect_restored',side_effect=lambda *a:events.append('collect')):n.session(p,None);assert events[-3:]==['uart_preflight','restore','collect']
print('ACTUAL_WSL_CLOSURE_AND_SAVED_PROFILE_REPLAY_PASS; mock parent/restore guard sequence PASS; rejects='+str(reject))
# Official-package reviewer: synthetic archive (NOT actual ARM binary), only
# readelf metadata mocks; archive must never execute or follow a symlink.
import tarfile,hashlib
with tempfile.TemporaryDirectory() as td:
    p=Path(td);pkg=p/'candidate.tar';out=p/'out';out.mkdir()
    with tarfile.open(pkg,'w') as tar:
        b=b'\x7fELFsynthetic';i=tarfile.TarInfo('lib/libmali.so.1');i.size=len(b);tar.addfile(i,io.BytesIO(b));i=tarfile.TarInfo('lib/libEGL.so');i.type=tarfile.SYMTYPE;i.linkname='libmali.so.1';tar.addfile(i)
    md5=hashlib.md5(pkg.read_bytes()).hexdigest()
    def elf(args,**kwargs):
        assert args[0]=='readelf';assert Path(args[-1]).read_bytes()==b'\x7fELFsynthetic'
        x={'-h':'ELF64 AArch64 little endian','-d':'(NEEDED) Shared library: [libc.so.6]\n(SONAME) Library soname: [libmali.so.1]','-V':'GLIBC_2.17'}[args[1]]
        return types.SimpleNamespace(returncode=0,stdout=x.encode(),stderr=b'')
    with patch.object(n,'GPU_MD5',md5),patch.object(n.shutil,'which',return_value='readelf'),patch.object(n.subprocess,'run',side_effect=elf):n.review_gpu_package(pkg,out)
    g=json.loads((out/'gpu-linux-package.json').read_text());assert g['candidates']['lib/libmali.so.1']['status']=='NATIVE_GLIBC_CANDIDATE_ONLY' and len(g['links'])==1 and g['actual_gpu_job']=='NOT_RUN'
    fails(lambda:n.review_gpu_package(pkg,out)) # original official MD5 rejects synthetic
    with tarfile.open(pkg,'w') as tar:
        i=tarfile.TarInfo('../escape');i.size=1;tar.addfile(i,io.BytesIO(b'x'))
    with patch.object(n,'GPU_MD5',hashlib.md5(pkg.read_bytes()).hexdigest()),patch.object(n.shutil,'which',return_value='readelf'):fails(lambda:n.review_gpu_package(pkg,out))
print('SYNTHETIC_LINUX_PACKAGE_ELF_METADATA_ONLY_PASS; total rejects='+str(reject))

#!/usr/bin/env python3
"""Staged OV acceptance execution binding. No standalone hardware entrypoint.
The outer UART controller must establish independent recovery, a fresh exact
trial boot and an exclusive native ACM query before calling run_capture().
No automatic reboot, persistent promotion, retry, or restore after a fault.
"""
import hashlib, io, json, re, shlex, zipfile
from pathlib import Path

STAGE_SHA='87da347153115805a85018892ca3b8f399b2993b77b3889bd41d88198d5536f2'
LAST_ID=[150180,'e92cdf586795560283dbdb88b7279c653b9a60c518e2c32758d64677aa78af12']
PREV_ID=[149784,'310cb19e3266bcfec9b422aa0e4e76f6a5d3a1a78c99f16ac87253fcdcc1ee8e']
PACKET_ID=[25173,'adccaaab24f6e3f843035c25f853c322659824a45efb96267ae20e57f5c9ee35']
OLD_BOOT='a14592ab-421e-426a-8aa9-3a5a73070e1f'
ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
AUTH='/opt/e850-residual-trial/ov5647/authorized'
AUTH_BYTES=b'E850-APPROVED-RESIDUAL-OV-TRIAL\n'

def need(v,msg):
    if not v:raise RuntimeError(msg)
def ident(b):return [len(b),hashlib.sha256(b).hexdigest()]
def exact(t,pat):
    rows=re.findall(pat,t,re.M);need(len(rows)==1,'Missing/duplicate result marker '+pat);return rows[0]
def checked_rc(t,marker):
    need(re.findall(r'^OV_PHASE_RC=(\d+)\s*$',t,re.M)==['0'] and t.splitlines().count(marker)==1 and not any(x.startswith('STOP:') for x in t.splitlines()),'Phase failed: '+marker)
def boot_id(s):
    need(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',s) and s!=OLD_BOOT,'Fresh trial boot ID absent');return s

def actual_stage(raw):
    need(ident(raw)==[249370,STAGE_SHA],'Remaining stage archive identity')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and len(z.namelist())==6 and set(z.namelist())=={'candidate-status.json','check-kernel.kmsg','install-kernel.kmsg','session.log','staged-manifest.json','transfer.log'},'Remaining archive inventory/CRC')
        a,b=z.read('check-kernel.kmsg'),z.read('install-kernel.kmsg');m=json.loads(z.read('staged-manifest.json'));s=z.read('session.log').decode();c=json.loads(z.read('candidate-status.json'));t=z.read('transfer.log').decode()
    need(ident(a)==PREV_ID and ident(b)==LAST_ID and b.startswith(a),'Actual staging kernel prefix')
    for x in (a,b):need([int(n) for n in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',x)]==list(range(1858 if x==a else 1867)),'Actual sequence gap')
    need(len(m)==12 and c['blocked']=={} and c['activation']=='HOLD' and set(c['planned'].values())==set(m),'Staging inventory/status')
    need(json.loads(exact(s,r'^REMAINING_STAGE_READBACK (.+)$'))==m and s.count('AUTONOMOUS_RC=0')==2 and '[HOST] REMAINING_STAGE_HOST_VERIFIED; activation and boot unchanged' in s and 'REMAINING_TMPFS_TRANSFER_PASS' in t and 'STOP:' not in '\n'.join(l for l in s.splitlines() if l.startswith(('STOP:','[HOST] STOP:'))),'Actual staging not successful')
    return m,b

# This source runs only after an outer controller has established a fresh
# boot and explicitly approved the operation. Existing startup.py --check is
# the authoritative native DT/module/thermal guard; do not use an old RAM map.
AUTH_SOURCE=r'''import hashlib,os,subprocess,sys
from pathlib import Path as P
def need(v,m):
    if not v:raise RuntimeError(m)
def read(p):return P(p).read_text().strip()
def ident(p):
    p=P(p);need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p,'Missing/redirected '+str(p));b=p.read_bytes();return [len(b),hashlib.sha256(b).hexdigest()]
need(os.geteuid()==0 and read('/proc/sys/kernel/random/boot_id')==BOOT and read('/proc/cmdline')==EXPECTED and read('/proc/1/comm')=='systemd','Fresh trial identity changed')
need(any(x[:3]==['tmpfs','/run','tmpfs'] for x in map(str.split,open('/proc/mounts'))),'Run not tmpfs')
for p,v in MANIFEST.items():need(ident(p)==v,'Staged identity differs '+p)
need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'Saved env device guard')
with open('/dev/mmcblk0boot1','rb',buffering=0) as f:b=f.read(131072)
need(len(b)==131072 and hashlib.sha256(b).hexdigest()==ENV_SHA,'Saved environment changed')
for p in ('/opt/e850-residual-trial/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'):
    need(not os.path.lexists(p),'Unexpected authorization/unit '+p)
auth=P(AUTH);need(not os.path.lexists(auth),'Authorization already exists; no retry')
# No module load in --check. Exact candidate bytes and its native guards.
r=subprocess.run(['python3','-I',str(auth.parent/'startup.py'),'--check'],timeout=180,capture_output=True,text=True)
print(r.stdout,end='',flush=True);need(r.returncode==0 and 'RESIDUAL_OV_PREFLIGHT_PASS; no module load' in r.stdout.splitlines(),'Native preflight failed')
need(read('/proc/sys/kernel/random/boot_id')==BOOT and read('/proc/cmdline')==EXPECTED,'Trial changed after check')
with os.fdopen(os.open(auth,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(AUTH_BYTES);f.flush();os.fsync(f.fileno())
need(ident(auth)==[len(AUTH_BYTES),hashlib.sha256(AUTH_BYTES).hexdigest()],'Authorization readback differs')
print('OV_EXPLICIT_AUTHORIZATION_WRITTEN',flush=True)
'''
# Restore preparation checks the capture endpoint again using the original
# non-clearing monitor policy and native idle guard. No reboot in this code.
RESTORE_SOURCE=r'''import hashlib,os,re,sys,time,types
from pathlib import Path as P
def need(v,m):
    if not v:raise RuntimeError(m)
def read(p):return P(p).read_text().strip()
def ident(p):
    p=P(p);need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p,'Unsafe path '+str(p));b=p.read_bytes();return [len(b),hashlib.sha256(b).hexdigest()]
need(os.geteuid()==0 and read('/proc/sys/kernel/random/boot_id')==BOOT and read('/proc/cmdline')==EXPECTED,'Trial identity changed')
for p,v in MANIFEST.items():need(ident(p)==v,'Staged identity differs '+p)
root=P(ROOT);need(root.parent==P('/run') and root.resolve(strict=True)==root and ident(root/'capture-target.py')==PAYLOAD_ID and ident(root/'kernel.kmsg')==KMSG_ID,'Capture result identity differs')
c=types.ModuleType('capture');c.__file__=str(root/'capture-target.py');exec(compile((root/'capture-target.py').read_bytes(),c.__file__,'exec'),c.__dict__)
auth=P(AUTH);need(ident(auth)==[len(AUTH_BYTES),hashlib.sha256(AUTH_BYTES).hexdigest()],'Authorization changed');st=auth.stat()
s=types.ModuleType('startup');s.__file__=str(auth.parent/'startup.py');exec(compile((auth.parent/'startup.py').read_bytes(),s.__file__,'exec'),s.__dict__)
c.idle(s);raw=(root/'kernel.kmsg').read_bytes();old=c.split(raw);pattern=re.compile(s.PLAN['fault']+'|'+c.EXTRA_FAULT,re.I)
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
try:
    os.lseek(fd,0,os.SEEK_SET);last=None;overlap=False;end=time.monotonic()+5
    while True:
        need(time.monotonic()<end,'Final log drain timeout')
        try:b=os.read(fd,65536)
        except BlockingIOError:break
        m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;',b);need(m and b.endswith(b'\n'),'Malformed final record');n=int(m[1]);need(last is None or n==last+1,'Final log sequence gap');last=n
        if n<len(old):need(b==old[n],'Final log overlap differs');overlap=overlap or n==len(old)-1
        else:need(overlap,'Capture endpoint absent');msg=b.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace');need(not(pattern.search(msg) and not s.BENIGN.search(msg)),'New kernel fault '+msg)
    need(overlap and last>=len(old)-1,'Final overlap absent')
finally:os.close(fd)
c.idle(s);need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'Saved env device guard')
with open('/dev/mmcblk0boot1','rb',buffering=0) as f:b=f.read(131072)
need(len(b)==131072 and hashlib.sha256(b).hexdigest()==ENV_SHA,'Saved environment changed')
need(ident(auth)==[len(AUTH_BYTES),hashlib.sha256(AUTH_BYTES).hexdigest()] and (auth.stat().st_dev,auth.stat().st_ino)==(st.st_dev,st.st_ino),'Authorization replaced');auth.unlink()
need(not os.path.lexists(auth),'Authorization removal failed')
print('OV_RESTORE_READY_AUTH_REMOVED; no reboot',flush=True)
'''
def source(body,**values):
    b=(''.join(k+'='+repr(v)+'\n' for k,v in values.items())+body).encode();compile(b,'OV controller target','exec');return b

def phase(e,q,r15,stage,b,marker,timeout=240):
    r15.stage_runner(e,q,stage,b)
    t=q('python3 -I '+stage+'/resume-run.py; r=$?; echo OV_PHASE_RC=$r',timeout)
    checked_rc(t,marker);return t

def run_capture(transport,prep,integration,r15,e,q,read_file,approve,result,packet,prof,plan,manifest,boot,*,recovery_confirmed=False):
    """Actual capture path for an outer reviewed controller. A trusted caller
    MUST already own the independent physical recovery and ACM session.
    Return result/restore readiness only; never issue a reboot in this module.
    """
    need(recovery_confirmed is True,'Independent recovery HOLD')
    boot_id(boot);need(ident(packet)==PACKET_ID,'Actual retained transfer packet differs')
    need(re.fullmatch(r'e850-ov-trial-[0-9]{8}-[0-9]{6}-[0-9a-f]{6}',result.name) is not None and result.is_dir() and not result.is_symlink(),'Wrong result directory')
    stage='/run/'+result.name;common=dict(BOOT=boot,EXPECTED=prof['linux_args'],MANIFEST=manifest,ENV_SHA=ENV_SHA,AUTH=AUTH,AUTH_BYTES=AUTH_BYTES)
    # Prior transfer source validates fresh boot ID, exact args, private tmpfs,
    # authorization absence and writes only the two expected runtime files.
    r15.stage_runner(e,q,stage,packet)
    t=q('python3 -I '+stage+'/resume-run.py '+boot+'; r=$?; echo OV_PHASE_RC=$r',120)
    checked_rc(t,'OV_TRANSPORT_READBACK_PASS; no authorization or activation')
    need(approve('RUN-STAGED-OV') is True,'Startup not approved; no authorization')
    phase(e,q,r15,stage+'-auth',source(AUTH_SOURCE,**common),'OV_EXPLICIT_AUTHORIZATION_WRITTEN')
    # Preserve result on nonzero capture RC. No automatic retry or restore.
    cmd='python3 -I '+stage+'/capture-target.py --approved-fresh-trial '+boot+' > '+stage+'/runtime.log 2>&1; r=$?; echo OV_RUNTIME_RC=$r; python3 -I '+stage+'/pack-result.py "$r" '+boot+'; p=$?; echo OV_PACK_RC=$p'
    need(len(cmd.encode())<3200,'Runtime command bound');t=q(cmd,1500)
    rc=int(exact(t,r'^OV_RUNTIME_RC=(\d+)\s*$'));need(re.findall(r'^OV_PACK_RC=(\d+)\s*$',t,re.M)==['0'],'Result pack failed; retained on target')
    size,h=exact(t,r'^OV_RESULT_ARCHIVE (\d+) ([0-9a-f]{64})\s*$');size=int(size);need(0<size<=8*1024*1024,'Result archive bound')
    raw=read_file(e,q,stage+'/result.zip',result/'target-result.zip',size,h);need(ident(raw)==[size,h],'Result transfer identity')
    files=transport.archive(raw,boot,rc);overlap=transport.verify_success(prep,integration,plan,files,rc)
    need(approve('RESTORE-SAVED-OV') is True,'Restore not approved; no reboot')
    b=source(RESTORE_SOURCE,**common,ROOT=stage,PAYLOAD_ID=transport.PAYLOAD_ID,KMSG_ID=ident(files['kernel.kmsg']))
    phase(e,q,r15,stage+'-restore',b,'OV_RESTORE_READY_AUTH_REMOVED; no reboot')
    return {'boot':boot,'csi_overlap':overlap,'restore_ready':True,'reboot_sent':False}

if __name__=='__main__':raise SystemExit('HOLD: controller binding only; independent recovery and reviewed UART orchestration required')

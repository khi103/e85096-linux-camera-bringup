#!/usr/bin/env python3
"""Inert profile/assets storage ONLY. Historical kmsg gap remains a hardware activation HOLD."""
import hashlib,io,json,sys,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OLD='e850-yonsei-save-offline.py'; OLD_SHA='e1fc9fb13f78d76c85ec064892e1666a8352fb469ff245fccefc718c43fba841'
LAST='e850-yonsei-save-offline-20261215-101803-19cebd'; ZIP_SHA='4363df9a5c3464740d4016d4b814fe124fe3276e5669018d1b5ac6e49907d10e'
WORKER='02548ab64d000baef77a40944b3f54c344d9a2f05e02220d7e34f78f1eef1a91'
FAIL={'MainPID':'0','Result':'exit-code','ExecMainCode':'1','ExecMainStatus':'1','ActiveState':'failed','SubState':'failed'}
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+p.name);b=p.read_bytes();need(sha(b)==h,'SHA differs '+p.name);return b
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+a[:65]);return s.replace(a,b,1)
def evidence(root):
    with zipfile.ZipFile(io.BytesIO(checked(root/(LAST+'.zip'),ZIP_SHA))) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'ZIP differs');j=json.loads(z.read('summary.json'))
    t=j['save'];need(j['status']=='STOP' and j['unit']==FAIL and j['worker_sha256']==WORKER and set(j['phase_seconds'])=={'NATIVE_PASS','OFFLINE_SAVE_PREFLIGHT_PASS','WORKER_STAGED'} and all(j['private_absent'].values()),'STOP identity differs')
    need(t['step']=='CHECK_KERNEL_CONTINUITY' and t['failure_reason']=='Prior endpoint absent' and t['profile_present'] is False and t['secret_absent'] is True and t['auto_start']=='NOT_ENABLED','STOP boundary differs');return t
# Separate monitor for an INERT file-copy transaction. Never used for module,
# firmware, RF, service activation, boot, or hardware acceptance.
STORAGE=r'''
class StorageMonitor:
 def __init__(self):
  global _new_offset
  p=prior/'kernel.kmsg';req(digest(p)==SAVE_KMSG,'Accepted kernel snapshot differs');self.old=split(p.read_bytes());self.endpoint=self.old[-1][0]
  self.last=None;self.first=None;self.gap=None;self.total=0;_new_offset=0
  self.out=log.open('xb');self.fd=None
  try:self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);os.lseek(self.fd,0,os.SEEK_SET)
  except BaseException:
   if self.fd is not None:os.close(self.fd)
   self.out.close();raise
 def drain(self):
  end=time.monotonic()+3
  while True:
   req(time.monotonic()<end,'Kmsg drain timeout')
   try:b=os.read(self.fd,65536)
   except BlockingIOError:break
   m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;',b);req(m is not None and b.endswith(b'\n'),'Bad live record');n=int(m[1])
   if self.first is None:self.first=n;self.gap=n>self.endpoint+1 or n==self.endpoint+1
   req(self.last is None or n==self.last+1,'Kmsg gap/duplicate');self.last=n
   if n<=self.endpoint:req(b==self.old[n][1],'Archived/live overlap differs')
   else:
    self.total+=len(b);req(self.total<8*1024*1024,'Kmsg bound');self.out.write(b);self.out.flush()
    msg=b.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace');req(not(re.search(FAULT,msg,re.I) and not re.search(BENIGN,msg)),'Kernel fault')
  req(self.last is not None and self.last>=self.endpoint and read('/proc/sys/kernel/random/boot_id')==BOOT and int(read('/proc/sys/kernel/tainted'))==12288,'Prior endpoint/boot/taint differs')
 def metadata(self):
  return {'scope':'INERT_STORAGE_ONLY','historical_endpoint':self.endpoint,'first_retained':self.first,'last_observed':self.last,'historical_overlap':'MISSING' if self.gap else 'PRESENT','hardware_activation':'HOLD_REVIEW_REQUIRED'}
 def close(self):os.close(self.fd);self.out.close()

def latest_offline_stop():
 p=Path('/run/'+ASSET_LAST);req(p.resolve(strict=True)==p and p.stat().st_uid==0,'Previous save stage differs')
 req(digest(p/'network-worker.py')[1]==ASSET_WORKER,'Previous save worker differs');req(props(p.name+'.service',list(ASSET_FAIL))==ASSET_FAIL,'Previous save worker not terminal')
 req(all(not os.path.lexists(p/n) for n in ('save-ready.json','credentials-ready','secret.json','wpa.conf','wpa-private.log')),'Previous save private/ready marker remains')
 req(json.loads((p/'save-result.json').read_text())==ASSET_RESULT,'Previous save result differs')
'''
def prepare(root):
    result=evidence(root);o=types.ModuleType('offline');o.__file__=str(root/OLD);exec(compile(checked(root/OLD,OLD_SHA),o.__file__,'exec'),o.__dict__)
    resume,base,old,src,target=o.prepare(root);need(sha(base.save_source())==WORKER,'Exact previous worker differs')
    s=base.TARGET
    s=once(s,"r={'status':'STOP','step':'CHECK_PREVIOUS_SAVE'",STORAGE+"\nr={'status':'STOP','step':'CHECK_PREVIOUS_SAVE'")
    s=once(s,"prior_save_stop();r['step']='CHECK_NATIVE_STATE'","prior_save_stop();latest_offline_stop();r['step']='CHECK_NATIVE_STATE'")
    s=once(s,"r['step']='CHECK_KERNEL_CONTINUITY';mon=LatestMonitor();guard(mon);req(log.is_file() and log.stat().st_size>=SAVE_KMSG[0] and hashlib.sha256(log.read_bytes()[:SAVE_KMSG[0]]).hexdigest()==SAVE_KMSG[1],'Kernel log continuity differs')", "r['step']='CHECK_CURRENT_STORAGE_INTERVAL';mon=StorageMonitor();guard(mon);r['storage_monitor']=mon.metadata()")
    s=once(s,"'boot_activation':'NOT_ENABLED',", "'boot_activation':'NOT_ENABLED','hardware_activation_gate':'HOLD_REVIEW_REQUIRED','storage_monitor':mon.metadata(),")
    s=once(s,"r.update(status='PROFILE_SAVED_NOT_ACTIVATED'", "r['storage_monitor']=mon.metadata();r.update(status='PROFILE_SAVED_NOT_ACTIVATED'")
    s='ASSET_LAST='+repr(LAST)+'\nASSET_WORKER='+repr(WORKER)+'\nASSET_FAIL='+repr(FAIL)+'\nASSET_RESULT='+repr(result)+'\n'+s
    base.TARGET=s;base.save_source()
    src=once(src,"out=P/('e850-yonsei-save-offline-'","out=P/('e850-yonsei-save-assets-'")
    compile(src,'storage host','exec');return base,old,src,target

def run(base,old,*args):
    g,q,r,phase,*_=args;stage='/run/'+LAST;t=r.setdefault('storage_preflight',{})
    t['identity']=old.short_meta(q,stage,old.IDENT,WORKER);need(t['identity']=={'worker_matches':True},'Previous save worker differs')
    t['private']=old.short_meta(q,stage,old.MARKERS);need(all(t['private'].values()),'Previous private files remain')
    term="import subprocess\na=subprocess.run(['systemctl','show',p.name+'.service','-p','MainPID','-p','Result','-p','ExecMainCode','-p','ExecMainStatus','-p','ActiveState','-p','SubState'],capture_output=True,text=True,timeout=8);assert a.returncode==0;r=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x)"
    t['unit']=old.short_meta(q,stage,term);need(t['unit']==FAIL,'Previous worker not terminal')
    phase('ASSET_STORAGE_PREFLIGHT_PASS');print('Historical kernel overlap not established. File storage only; hardware activation remains HOLD.',flush=True)
    return base.save(old,*args)

def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL');base,old,src,target=prepare(P);m=types.ModuleType('__main__');m.__file__=str(P/OLD);m.__dict__.update(run_eap=lambda *a:run(base,old,*a),ENTERPRISE_TARGET=target);exec(compile(src,m.__file__,'exec'),m.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; no automatic retry or activation',flush=True);sys.exit(1)

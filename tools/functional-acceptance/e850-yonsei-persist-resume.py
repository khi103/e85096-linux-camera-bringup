#!/usr/bin/env python3
"""Resume the read-only checks and authorized durable Wi-Fi save after pre-READY STOP.
No service/driver/network changes, reboot, reauthentication, credential logging or guard bypass.
"""
import hashlib,io,json,re,sys,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BASE='e850-yonsei-persist.py'; BASE_SHA='b13b02c75c80ba443cece4cb4ab194f0a5945faff5a520098aa1002e26a06878'
LAST='e850-yonsei-persist-20261215-100644-3e588c'; LAST_SHA='8103eadbfe85d32ee3a2641b748b73ac0cf63f821fc3f32132592211f5a71d5c'
WORKER='84eeda6979996908982ab01285e737c03a9ed1b06033217acab18e464d673b18'
FAIL={'MainPID':'0','Result':'exit-code','ExecMainCode':'1','ExecMainStatus':'1','ActiveState':'failed','SubState':'failed'}

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+p.name);b=p.read_bytes();need(sha(b)==h,'SHA256 differs '+p.name);return b
def once(s,a,b):
    need(s.count(a)==1,'Exact source anchor differs');return s.replace(a,b,1)
def evidence(root):
    with zipfile.ZipFile(io.BytesIO(checked(root/(LAST+'.zip'),LAST_SHA))) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'STOP archive differs');j=json.loads(z.read('summary.json'))
    need(j['status']=='STOP' and j['unit']==FAIL and j['worker_sha256']==WORKER and set(j['phase_seconds'])=={'NATIVE_PASS','WORKER_STAGED'} and j['error']=='Save worker did not produce save-ready.json; no retry','Unexpected STOP checkpoint')
    need(j['save']=={'auto_start':'NOT_ENABLED','failure_class':'RuntimeError','failure_line':18,'profile_present':False,'reconnect_test':'NOT_RUN','secret_absent':True,'status':'STOP','step':'CHECK'} and all(j['private_absent'].values()),'Prior save boundary differs')
    return j

EXTRA=r'''
# The already accepted whole kernel snapshot is hash-bound by the prior PASS.
# Inherit the original drain/overlap/sequence/fault/taint checks unchanged.
# Do NOT accept an overrun beyond that exact endpoint or clear the kernel log.
class LatestMonitor(Monitor):
 def __init__(self):
  global LAST,KMSG_SHA
  p=prior/'kernel.kmsg';req(digest(p)==SAVE_KMSG,'Accepted kernel snapshot differs');raw=p.read_bytes();self.old=split(raw);req(len(self.old)>0,'Empty accepted kernel log');LAST=self.old[-1][0];KMSG_SHA=SAVE_KMSG[1]
  req(len(self.old)==LAST+1 and raw.endswith(b'\n'),'Accepted kernel sequence differs')
  self.last=None;self.seen=False;self.total=len(raw);self.out=log.open('xb');self.out.write(raw);self.out.flush();self.fd=None
  try:self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);os.lseek(self.fd,0,os.SEEK_SET)
  except BaseException:
   if self.fd is not None:os.close(self.fd)
   self.out.close();raise

def prior_save_stop():
 p=Path('/run/'+RESUME_STOP);req(p.resolve(strict=True)==p and p.stat().st_uid==0,'Previous save stage differs')
 req(digest(p/'network-worker.py')[1]==RESUME_WORKER,'Previous save worker differs')
 req(props(p.name+'.service',list(RESUME_FAIL))==RESUME_FAIL,'Previous save worker not terminal')
 req(all(not os.path.lexists(p/n) for n in ('save-ready.json','credentials-ready','secret.json','wpa.conf','wpa-private.log')),'Previous save private/ready marker remains')
 req(json.loads((p/'save-result.json').read_text())==RESUME_RESULT,'Previous save result differs')

# Fixed reason codes only. No raw exception message, paths, credential fields,
# BSSID, private logs or configuration contents leave the board.
REASONS=(
 'Previous save stage differs','Previous save worker differs','Previous save worker not terminal','Previous save private/ready marker remains','Previous save result differs',
 'Current system changed','Root differs','Run not tmpfs','EMS differs','Thermal emulation','Unexpected CPUHP','Camera not idle/bound','Module state differs','Competing module/camera application','Open camera/DMA FD',
 'Archived kmsg changed','Old log gap','Bad kmsg','Accepted kernel snapshot differs','Empty accepted kernel log','Accepted kernel sequence differs','Kmsg drain timeout','Bad live record','Kmsg gap/duplicate','Archived/live overlap differs','Prior endpoint absent','Prior endpoint/boot/taint differs','Kmsg bound','Kernel fault','New CSI/storage fault','Kernel log continuity differs',
 'Thermal mode differs','Missing thermal zone','Temperature safety STOP','Temperature STOP','Staged profile changed','Boot file changed','Unexpected residual authorization','Saved startup differs','ACM state changed','Saved environment differs','Boot1 RO changed',
 'WLAN module state changed','Installed module identity differs','Replacement metadata differs','Module bundle size bound','Firmware identity changed','Staged firmware identity differs','Firmware manifest differs','Existing firmware differs','Panic control permissions differ',
 'Accepted worker no longer terminal','Successful WLAN service no longer active','WLAN service owner differs','Unexpected active WLAN arguments','Old private file remains','Current Enterprise association not established','Current EAP settings differ','World policy changed before association','Selected frequency is not enabled under observed policy','Current DHCP address unavailable','Invalid WLAN IP','DHCP service inactive','Unexpected WLAN default route','Command failed',
 'Unsafe persistent directory','Persistent profile already exists','Existing boot service','Insufficient persistent space','Live DHCP configuration differs','CA bundle unavailable','Unexpected secret file','Private input cancelled/timed out','Private receipt differs','Private input metadata differs','Credential schema differs','Private EAP fields differ','Private EAP format differs','Private EAP control character','Current network changed','Write verification failed','Saved module differs','Persistent profile path appeared','Persistent file permissions differ','Private file metadata changed')
def safe_failure(ex):
 import traceback
 msg=str(ex);frames=traceback.extract_tb(ex.__traceback__)
 return {'failure_class':type(ex).__name__,'failure_line':frames[-1].lineno if frames else 0,'failure_frames':[{'source':'save_worker' if f.filename==str(STAGE/'network-worker.py') else 'inherited','function':f.name if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,64}|<module>',f.name) else 'OTHER','line':f.lineno} for f in frames[-8:]],'failure_reason':next((x for x in REASONS if msg.startswith(x)),'UNCLASSIFIED')}
'''

def patch(s):
    # Replace old CHECK entrypoint, move initialization under the diagnostic try.
    s=once(s,"state();mon=Monitor();r={'status':'STOP','step':'CHECK','auto_start':'NOT_ENABLED','reconnect_test':'NOT_RUN'};pending=None\ntry:\n guard(mon);",EXTRA+"\nr={'status':'STOP','step':'CHECK_PREVIOUS_SAVE','auto_start':'NOT_ENABLED','reconnect_test':'NOT_RUN'};pending=None;mon=None\ntry:\n prior_save_stop();r['step']='CHECK_NATIVE_STATE';state();r['step']='CHECK_KERNEL_CONTINUITY';mon=LatestMonitor();guard(mon);")
    for a,b in [
      (' for p,v in STAGED.items():req('," r['step']='CHECK_BOOT_FILES'\n for p,v in STAGED.items():req("),
      (' check_services();req(roles()'," r['step']='CHECK_SERVICES_ENV';check_services();req(roles()"),
      (" req(all(live(n) for n in WLAN_ORDER)"," r['step']='CHECK_WLAN_MODULES'\n req(all(live(n) for n in WLAN_ORDER)"),
      (' files=firmware_package();lib='," r['step']='CHECK_FIRMWARE';files=firmware_package();lib="),
      (" pan=Path('/proc/driver/mxman_ctrl0/mx_panic').lstat()", " r['step']='CHECK_PANIC_METADATA';pan=Path('/proc/driver/mxman_ctrl0/mx_panic').lstat()"),
      (' mods={n:module_path(n) for n in WLAN_ORDER}'," r['step']='CHECK_MODULE_FILES';mods={n:module_path(n) for n in WLAN_ORDER}"),
      (' conn=live_connection();other=nonwlan_net();verify_paths();'," r['step']='CHECK_LIVE_CONNECTION';conn=live_connection();other=nonwlan_net();r['step']='CHECK_PERSISTENT_PATHS';verify_paths();"),
      (" r['failure_class']=type(ex).__name__;import traceback\n r['failure_line']=traceback.extract_tb(ex.__traceback__)[-1].lineno"," r.update(safe_failure(ex))"),
      (' finally:mon.close()', ' finally:\n  if mon is not None:mon.close()')]:
        s=once(s,a,b)
    compile(s,'save resume target','exec');return s

# Early actual same-boot preflight: the previous save must be terminal and
# the prior owned WLAN control socket must still report a completed link.
# All remaining checks repeat in the actual transaction, before credentials.
PREFLIGHT=r'''import subprocess
p0=Path('/run')/sys.argv[3];a=subprocess.run(['wpa_cli','-p',str(p0/'wpa'),'-i','wlan0','status'],capture_output=True,text=True,timeout=8)
d=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x)
r={'query_ok':a.returncode==0,'completed':d.get('wpa_state')=='COMPLETED','yonsei':d.get('ssid')=='Yonsei','freq_ok':d.get('freq')=='2412','eap_ok':d.get('key_mgmt') in ('WPA2/IEEE 802.1X/EAP','WPA2-EAP') and d.get('EAP state')=='SUCCESS' and d.get('suppPortStatus')=='Authorized'}
'''
def preflight(base,old,q,r,phase):
    stage='/run/'+LAST;t=r.setdefault('resume_preflight',{})
    t['identity']=old.short_meta(q,stage,old.IDENT,WORKER);need(t['identity']=={'worker_matches':True},'Previous save worker identity differs')
    t['private']=old.short_meta(q,stage,old.MARKERS);need(all(t['private'].values()),'Previous save private file remains')
    term="import subprocess\na=subprocess.run(['systemctl','show',p.name+'.service','-p','MainPID','-p','Result','-p','ExecMainCode','-p','ExecMainStatus','-p','ActiveState','-p','SubState'],capture_output=True,text=True,timeout=8);assert a.returncode==0;r=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x)"
    t['unit']=old.short_meta(q,stage,term);need(t['unit']==FAIL,'Previous save worker no longer terminal')
    t['live']=old.short_meta(q,stage,PREFLIGHT,base.LAST);need(all(t['live'].values()),'Current accepted Yonsei connection not established; no save or reauthentication')
    phase('SAVE_RESUME_PREFLIGHT_PASS')

def prepare(root):
    j=evidence(root);base=types.ModuleType('persist');base.__file__=str(root/BASE);exec(compile(checked(root/BASE,BASE_SHA),base.__file__,'exec'),base.__dict__)
    old,src,target=base.prepare(root);need(sha(base.save_source())==WORKER,'Exact previous save worker reconstruction differs')
    base.TARGET='RESUME_STOP='+repr(LAST)+'\nRESUME_WORKER='+repr(WORKER)+'\nRESUME_FAIL='+repr(FAIL)+'\nRESUME_RESULT='+repr(j['save'])+'\n'+patch(base.TARGET)
    base.save_source() # compile actual emitted worker
    src=once(src,"out=P/('e850-yonsei-persist-'","out=P/('e850-yonsei-persist-resume-'")
    compile(src,'save resume host','exec');return base,old,src,target

def run(base,old,*args):
    g,q,r,phase,*_=args;preflight(base,old,q,r,phase);return base.save(old,*args)

def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL');base,old,src,target=prepare(P);m=types.ModuleType('__main__');m.__file__=str(P/BASE);m.__dict__.update(run_eap=lambda *a:run(base,old,*a),ENTERPRISE_TARGET=target);exec(compile(src,m.__file__,'exec'),m.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; preserve state, no automatic retry',flush=True);sys.exit(1)

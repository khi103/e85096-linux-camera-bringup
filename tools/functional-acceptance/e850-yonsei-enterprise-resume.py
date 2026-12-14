#!/usr/bin/env python3
"""Guarded one-trial resume: correct WPA2-EAP status ABI; retain all prior guards.
No reboots, CA bypass, credential logging, global supplicant stop, or RF override.
"""
import hashlib,json,sys,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BASE='e850-yonsei-stop-evidence.py'; BASE_SHA='4d7e7462ecc3c4b33f95ccd31fa930af0698d61ea2c320809958271751636c24'
LAST='e850-yonsei-stop-evidence-20261215-012630-cf7be2.zip'; LAST_SHA='8a497a0f931eb98b715e51fed6a63f4650dff94d9f082decc6403142e979c3a8'
PREV='e850-yonsei-enterprise-test.py'; PREV_SHA='07171604c586fcf5829cfef6e487bc469900b07707efbac5760454d01a6ac041'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,d):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+p.name);b=p.read_bytes();need(sha(b)==d,'SHA256 differs '+p.name);return b
def load(p,d):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,d),m.__file__,'exec'),m.__dict__);return m
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs');return s.replace(a,b,1)
def evidence(root,stop):
    import io
    with zipfile.ZipFile(io.BytesIO(checked(root/LAST,LAST_SHA))) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'Unexpected archive');j=json.loads(z.read('summary.json'))
    t=j['target'];need(j['status']=='YONSEI_STOP_EVIDENCE' and t['identity']==t['identity_after']=={'worker_matches':True} and t['unit']==t['unit_after']==stop.FAIL,'Actual checkpoint differs')
    need(t['commands']['events']==['SCAN','COMMAND_RC=0','WPA_LAUNCH','COMMAND_RC=0','WPA_STOP','COMMAND_RC=0'] and not any(t[k]['reasons'] for k in ('holds1','holds2')) and all(t['kernel'+str(i)]['verified'] and not t['kernel'+str(i)]['hits'] for i in range(1,7)) and t['kernel7']['verified'] and not t['kernel_symbols']['symbols'],'Prior guard evidence differs')
    need(t['wpa_unit']=={'MainPID':'0','Result':'success','ExecMainCode':'0','ExecMainStatus':'0','ActiveState':'inactive','SubState':'dead','query_rc':0} and t['wpa_state']['state']=='UNAVAILABLE' and t['network']=={'link':'DISCONNECTED','iw_rc':0,'ip_rc':0,'ipv4_count':0} and all(t['private'].values()) and t['processes']=={'supplicant':1,'networkd':0},'Prior service/cleanup evidence differs')

HELPERS=r'''
def unit_meta(name):
 a=subprocess.run(['systemctl','show',name,'-p','LoadState','-p','ActiveState','-p','MainPID'],capture_output=True,text=True,timeout=8)
 u=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x)
 need(set(u)<=set(('LoadState','ActiveState','MainPID')) and 'LoadState' in u,'Unit metadata differs')
 if u['LoadState']=='not-found':
  need(a.returncode in (0,1) and u.get('ActiveState','inactive')=='inactive' and u.get('MainPID','0')=='0','Unknown absent unit state');return 'ABSENT'
 need(a.returncode==0 and u['LoadState']=='loaded' and set(u)==set(('LoadState','ActiveState','MainPID')),'Unit query failed');return u

def prior_enterprise_stop():
 p=P('/run/e850-yonsei-eap-test-20261215-004054-44065c')
 need(fp(p/'network-worker.py')[1]=='20b304c0a582386a00500c386f5cdfd4ccaf81d14317e0f16fc4d6c77447e6d3','Previous Enterprise worker differs')
 need(fp(p/'kernel.kmsg')==[192245,'f8fcc61a11408b8bfb1af51f7692b92a71d44b74bd50ba45c742ea0fa65d2606'],'Previous kernel snapshot differs')
 args=['systemctl','show',p.name+'.service']+sum((['-p',x] for x in EAP_FAILUNIT),[])
 need(dict(x.split('=',1) for x in short(args).splitlines())==EAP_FAILUNIT,'Prior Enterprise unit not terminal')
 for suffix in ('-wpa','-sshd'):
  u=unit_meta(p.name+suffix+'.service')
  need(u=='ABSENT' or (u['ActiveState']=='inactive' and u['MainPID']=='0'),'Prior child unit active')
 for n in ('secret.json','wpa.conf','wpa-private.log','association.json','dhcp-result.json','remote-ready.json'):
  need(not os.path.lexists(p/n),'Prior private or connection marker remains')
def idle_supplicant():
 # An existing system D-Bus daemon is not itself evidence of a wlan0 owner.
 # Only accept zero processes or one verified global daemon with no interfaces.
 pids=[]
 for q in P('/proc').iterdir():
  if not q.name.isdecimal():continue
  try:
   if (q/'comm').read_text().strip()=='wpa_supplicant':pids.append(q)
  except (FileNotFoundError,ProcessLookupError):continue
 if not pids:return 'NONE'
 need(len(pids)==1,'Unexpected supplicant count')
 q=pids[0];u=dict(x.split('=',1) for x in short(['systemctl','show','wpa_supplicant.service','-p','MainPID','-p','ActiveState']).splitlines())
 need(u=={'MainPID':q.name,'ActiveState':'active'} and q.stat().st_uid==0,'Unidentified existing supplicant; no stop')
 need((q/'exe').resolve(strict=True)==P('/usr/sbin/wpa_supplicant').resolve(strict=True),'Unexpected supplicant executable')
 argv=(q/'cmdline').read_bytes().rstrip(b'\0').split(b'\0')
 need(argv[1:]==[b'-u',b'-s',b'-O',b'/run/wpa_supplicant'],'Unexpected global supplicant arguments')
 need(short(['busctl','--system','get-property','fi.w1.wpa_supplicant1','/fi/w1/wpa_supplicant1','fi.w1.wpa_supplicant1','Interfaces']).strip()=='ao 0','Existing supplicant owns interfaces; no stop')
 return 'GLOBAL_DBUS_IDLE'
def completed_checks(a,best):
 return {'frequency':a.get('freq')==str(best[1]),'bss':a.get('bssid','').lower()==best[2],
 'rsn_eap':a.get('key_mgmt') in ('WPA2/IEEE 802.1X/EAP','WPA2-EAP'),
 'pairwise_ccmp':a.get('pairwise_cipher')=='CCMP','group_ccmp':a.get('group_cipher')=='CCMP',
 'eap_state':a.get('EAP state','SUCCESS')=='SUCCESS','port':a.get('suppPortStatus','Authorized')=='Authorized',
 'ttls':a.get('selectedMethod','21 (EAP-TTLS)')=='21 (EAP-TTLS)',
 'pap':a.get('EAP-TTLSv0 Phase2 method','PAP')=='PAP'}
def safe_wpa_status(a):
 states=('DISCONNECTED','INACTIVE','SCANNING','AUTHENTICATING','ASSOCIATING','ASSOCIATED','4WAY_HANDSHAKE','GROUP_HANDSHAKE','COMPLETED','INTERFACE_DISABLED')
 k=a.get('key_mgmt');return {'state':a.get('wpa_state') if a.get('wpa_state') in states else 'UNAVAILABLE',
 'key_mgmt':k if k in ('WPA2/IEEE 802.1X/EAP','WPA2-EAP','WPA/IEEE 802.1X/EAP','WPA-EAP','WPA2-PSK','NONE') else 'OTHER_OR_ABSENT',
 'eap_success':a.get('EAP state')=='SUCCESS','port_authorized':a.get('suppPortStatus')=='Authorized'}
def safe_auth_events(text):
 return {k:marker in text for k,marker in [('eap_started','CTRL-EVENT-EAP-STARTED'),('ttls','method 21 (TTLS) selected'),('eap_success','CTRL-EVENT-EAP-SUCCESS'),('connected','CTRL-EVENT-CONNECTED'),('cert_error','CTRL-EVENT-EAP-TLS-CERT-ERROR'),('eap_failure','CTRL-EVENT-EAP-FAILURE'),('assoc_reject','CTRL-EVENT-ASSOC-REJECT'),('disabled','CTRL-EVENT-SSID-TEMP-DISABLED')]}
def auth_snapshot(path):
 with path.open('rb') as f:f.seek(max(0,path.stat().st_size-65536));return f.read(65536).decode(errors='replace')
'''

def patch(target):
    t=once(target,'def current_link():',HELPERS+'\ndef current_link():')
    t=once(t,"previous_stop();need(not wlan_ipv4(),'Existing IPv4 on wlan0')","previous_stop();prior_enterprise_stop();r['prior_supplicant']=idle_supplicant();need(not wlan_ipv4(),'Existing IPv4 on wlan0')")
    t=once(t,"r['step']='WAIT_PRIVATE_INPUT';filejson", "r['step']='WAIT_PRIVATE_INPUT';need(idle_supplicant()==r['prior_supplicant'],'Supplicant ownership changed');filejson")
    t=once(t,"s=json.loads(secretfile.read_text());private_remove(secretfile);guard(mon);no_auto_connect();policy(best[1]);", "s=json.loads(secretfile.read_text());private_remove(secretfile);guard(mon);no_auto_connect();need(idle_supplicant()==r['prior_supplicant'],'Supplicant ownership changed');policy(best[1]);")
    t=once(t," cmd(mon,['systemd-run','--unit='+wpaunit", " need(unit_meta(wpaunit+'.service')=='ABSENT','New WPA unit exists');wpa_started=True;r['wpa_launch_intent']=True\n cmd(mon,['systemd-run','--unit='+wpaunit")
    t=once(t,"15,report=False);wpa_started=True", "15,report=False);r['wpa_launch_returned']=True")
    t=once(t,"  with privlog.open('rb') as f:f.seek(max(0,privlog.stat().st_size-65536));failure=eap_failure(f.read(65536).decode(errors='replace'))", "  authtext=auth_snapshot(privlog);r['auth_events']=safe_auth_events(authtext);r['wpa_status']=safe_wpa_status(a);failure=eap_failure(authtext);del authtext")
    t=once(t,"   need(a.get('freq')==str(best[1]) and a.get('bssid','').lower()==best[2] and a.get('key_mgmt') in ('WPA2-EAP','WPA-EAP') and a.get('pairwise_cipher')=='CCMP' and a.get('group_cipher')=='CCMP','Associated security/frequency differs');break", "   r['completed_checks']=completed_checks(a,best);need(all(r['completed_checks'].values()),'Associated security/frequency differs');break")
    t=once(t,"r['failure_class']=type(ex).__name__;r['failure_line']=traceback.extract_tb(ex.__traceback__)[-1].lineno", "r['failure_class']=type(ex).__name__;r['failure_line']=traceback.extract_tb(ex.__traceback__)[-1].lineno\n r['failure_frames']=[{'source':'worker' if Path(f.filename).name=='network-worker.py' and f.filename==str(STAGE/'network-worker.py') else 'inherited','function':f.name if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,64}|<module>',f.name) else 'OTHER','line':f.lineno} for f in traceback.extract_tb(ex.__traceback__)[-8:]]\n msg=str(ex);r['failure_reason']=next((x for x in ('Associated security/frequency differs','Supplicant ownership changed','Unexpected supplicant count','Unidentified existing supplicant','Unexpected global supplicant arguments','Existing supplicant owns interfaces','New WPA unit exists','Previous Enterprise worker differs','Previous kernel snapshot differs','Prior Enterprise unit not terminal','Prior child unit active','Prior private or connection marker remains','Kernel fault','Kmsg gap','Temperature safety STOP','New CSI/storage fault','Command failed','Enterprise association rejected','Enterprise association timeout','Supplicant stopped','DHCP IPv4 not established','Association lost','Unexpected WLAN default route','Non-WLAN network state changed') if msg.startswith(x)),'UNCLASSIFIED')")
    t=once(t,"   if wpa_started:cmd(mon,['systemctl','stop',wpaunit],20,report=False)","   if wpa_started and unit_meta(wpaunit+'.service')!='ABSENT':cmd(mon,['systemctl','stop',wpaunit],20,report=False)")
    # Record the last private event summary before removing the file. No raw event text leaves target.
    t=once(t,"  for name in ('secret.json','wpa.conf','wpa-private.log'):private_remove(STAGE/name)","  qlog=STAGE/'wpa-private.log'\n  if qlog.is_file() and not qlog.is_symlink():r['auth_events']=safe_auth_events(auth_snapshot(qlog))\n  for name in ('secret.json','wpa.conf','wpa-private.log'):private_remove(STAGE/name)")
    compile(t,'resume target','exec');return t

def prepare(root):
    stop=load(root/BASE,BASE_SHA);evidence(root,stop);stop.prepare(root) # replay actual prior worker and STOP, no execution
    old=load(root/PREV,PREV_SHA);src,target=old.prepare(root);target=patch(target)
    src=once(src,"out=P/('e850-yonsei-eap-test-'","out=P/('e850-yonsei-eap-resume-'")
    # Preserve existing authenticated receipt, RF, and full guard/cleanup controller.
    compile(src,'resume host','exec');return old,src,target

def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL');old,src,target=prepare(P);m=types.ModuleType('__main__');m.__file__=str(P/PREV);m.__dict__.update(run_eap=old.run_eap,ENTERPRISE_TARGET=target);exec(compile(src,m.__file__,'exec'),m.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; no automatic retry',flush=True);sys.exit(1)

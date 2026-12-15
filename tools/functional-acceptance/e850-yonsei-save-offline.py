#!/usr/bin/env python3
"""Save the previously accepted Yonsei profile and boot assets without requiring a live association.
No scan, authentication, service activation, network changes, reboot or kernel guard relaxation.
"""
import hashlib,io,json,re,sys,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
RESUME='e850-yonsei-persist-resume.py'
RESUME_SHA='236c911678274daba121fe7c7d988148645dddcd4ad0b6ac671f262f3d98d6ae'
LAST='e850-yonsei-persist-resume-20261215-101252-28140a.zip'
LAST_SHA='4bfdb25199a8da6bbee4eb95e5492e82d37e28a061c2c9e7bdf3025890eebd48'
SAVED='PROFILE_SAVED_NOT_ACTIVATED'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+p.name);b=p.read_bytes();need(sha(b)==h,'SHA256 differs '+p.name);return b
def once(s,a,b):
    need(s.count(a)==1,'Exact source anchor differs');return s.replace(a,b,1)
def evidence(root):
    with zipfile.ZipFile(io.BytesIO(checked(root/LAST,LAST_SHA))) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'Latest ZIP inventory');j=json.loads(z.read('summary.json'))
    t=j['resume_preflight'];need(j['status']=='STOP' and set(j['phase_seconds'])=={'NATIVE_PASS'} and j['error']=='Current accepted Yonsei connection not established; no save or reauthentication','Latest stop boundary differs')
    need(t['identity']=={'worker_matches':True} and all(t['private'].values()) and t['unit']=={'MainPID':'0','Result':'exit-code','ExecMainCode':'1','ExecMainStatus':'1','ActiveState':'failed','SubState':'failed'} and t['live']=={'query_ok':True,'completed':False,'yonsei':False,'freq_ok':False,'eap_ok':False},'Latest observed metadata differs')
    return j

OBSERVE=r'''
def observe_connection():
 # A control query with rc=0 is not proof of association. No raw text leaves the board.
 try:a=read_status(prior/'wpa')
 except (OSError,subprocess.SubprocessError):a={}
 w=a.get('wpa_state')
 return {'state':w if w in ('DISCONNECTED','INACTIVE','SCANNING','AUTHENTICATING','ASSOCIATING','ASSOCIATED','4WAY_HANDSHAKE','GROUP_HANDSHAKE','COMPLETED','INTERFACE_DISABLED') else 'UNAVAILABLE', 'yonsei_authorized':a.get('ssid')=='Yonsei' and w=='COMPLETED' and a.get('key_mgmt') in ('WPA2/IEEE 802.1X/EAP','WPA2-EAP') and a.get('EAP state')=='SUCCESS' and a.get('suppPortStatus')=='Authorized'}

def saved_profile(s):
 # Use the tested security/profile generator, but do not invent or pin an AP
 # identity when the old link is unavailable. Keep the tested frequency.
 b=eap_profile(Path('/run/e850-wifi/wpa'),s,(0,2412,'02:00:00:00:00:00'))
 marker=b'bssid=02:00:00:00:00:00\n';req(b.count(marker)==1,'Profile template differs');b=b.replace(marker,b'',1)
 req(b'\nbssid=' not in b and b'\nca_cert="/etc/ssl/certs/ca-certificates.crt"\n' in b and b'\ndomain_suffix_match="yonsei.ac.kr"\n' in b and b'\nscan_freq=2412\nfreq_list=2412\n' in b,'Profile template differs')
 return b
'''

def patch_target(s):
    i=s.index('def live_connection():');j=s.index('def write_new(',i)
    s=s[:i]+OBSERVE+'\n'+s[j:]
    a=s.index(' # Compare actual runtime DHCP config with the exact tested bytes.');b=s.index(" ca=Path('/etc/ssl/certs/ca-certificates.crt')",a)
    # These are inert files in /opt, not changes to the running network manager.
    # Use the exact tested DHCP templates, independently of runtime lease state.
    s=s[:a]+s[b:]
    s=once(s,"r['step']='CHECK_LIVE_CONNECTION';conn=live_connection();other=nonwlan_net();", "r['step']='OBSERVE_CONNECTION';req(props(prior.name+'.service',list(SAVE_GOOD))==SAVE_GOOD,'Accepted worker no longer terminal');req(all(not os.path.lexists(prior/n) for n in ('secret.json','wpa.conf','wpa-private.log')),'Old private file remains');r['connection_before']=observe_connection();other=nonwlan_net();")
    s=once(s,"'live_association':True,'live_dhcp':True,", "'save_mode':'OFFLINE_PROFILE_ONLY',")
    s=once(s,"profile=eap_profile(Path('/run/e850-wifi/wpa'),s,(0,2412,conn[1]));s.clear()", "profile=saved_profile(s);s.clear()")
    for desc in ('Current network changed','Current network changed during save','Current network changed after save'):
        s=once(s,"req(live_connection()==conn and nonwlan_net()==other,"+repr(desc)+")", "req(nonwlan_net()==other,"+repr(desc)+")")
    s=once(s,"'pinned_current_BSS':True", "'pinned_current_BSS':False,'activation_requires_fresh_bss_review':True")
    s=once(s,"status='PROFILE_SAVED_LIVE_CONNECTION_PRESERVED'", "status='PROFILE_SAVED_NOT_ACTIVATED'")
    s=once(s,"current_association=True,current_dhcp=True,", "connection_after=observe_connection(),")
    s=once(s,"'Private file metadata changed')", "'Private file metadata changed','Profile template differs')") if "'Private file metadata changed')" in s else s
    need('live_connection()' not in s and 'conn[1]' not in s and 'LatestMonitor();guard(mon)' in s,'Effective save guard differs')
    compile(s,'offline save target','exec');return s

def prepare(root):
    evidence(root);resume=types.ModuleType('resume');resume.__file__=str(root/RESUME);exec(compile(checked(root/RESUME,RESUME_SHA),resume.__file__,'exec'),resume.__dict__)
    base,old,src,target=resume.prepare(root)
    base.TARGET=patch_target(base.TARGET);base.save_source()
    # Reuse the exact successful private receipt, guarded staging, terminal and
    # late cleanup flow. Only the save readiness/result contract changes.
    original=checked(root/resume.BASE,resume.BASE_SHA).decode();i=original.index('def save(old,g,q,');j=original.index('\ndef prepare(root):',i);host=original[i:j]
    host=once(host,"ready.get('status')=='READY_TO_SAVE' and ready.get('live_association') and ready.get('live_dhcp'),'Pre-save connection not established'", "ready.get('status')=='READY_TO_SAVE' and ready.get('save_mode')=='OFFLINE_PROFILE_ONLY','Pre-save storage checks not established'")
    host=once(host,"r['save'].get('status')=='PROFILE_SAVED_LIVE_CONNECTION_PRESERVED'", "r['save'].get('status')=='PROFILE_SAVED_NOT_ACTIVATED'")
    host=once(host,'Enter the same portal account that just succeeded.', 'Enter the same portal account accepted in the 01:50 trial.')
    host=once(host,'No reauth, service start/enable, reboot or current connection change.', 'Save is independent of the current connection. No reauth, service start/enable, reboot or network change.')
    exec(compile(host,'offline save host flow','exec'),base.__dict__)
    src=once(src,"out=P/('e850-yonsei-persist-resume-'","out=P/('e850-yonsei-save-offline-'")
    compile(src,'offline save host','exec');return resume,base,old,src,target

def run(resume,base,old,*args):
    g,q,r,phase,*_=args
    # Retain all prior failed worker identity/terminal/private checks. The last
    # query observes the live link; it is not a prerequisite for an inert save.
    stage='/run/'+resume.LAST;t=r.setdefault('save_preflight',{})
    t['identity']=old.short_meta(q,stage,old.IDENT,resume.WORKER);need(t['identity']=={'worker_matches':True},'Previous save worker identity differs')
    t['private']=old.short_meta(q,stage,old.MARKERS);need(all(t['private'].values()),'Previous save private file remains')
    term="import subprocess\na=subprocess.run(['systemctl','show',p.name+'.service','-p','MainPID','-p','Result','-p','ExecMainCode','-p','ExecMainStatus','-p','ActiveState','-p','SubState'],capture_output=True,text=True,timeout=8);assert a.returncode==0;r=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x)"
    t['unit']=old.short_meta(q,stage,term);need(t['unit']==resume.FAIL,'Previous save worker no longer terminal')
    t['live_observation']=old.short_meta(q,stage,resume.PREFLIGHT,base.LAST)
    phase('OFFLINE_SAVE_PREFLIGHT_PASS');return base.save(old,*args)

def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL');resume,base,old,src,target=prepare(P);m=types.ModuleType('__main__');m.__file__=str(P/RESUME);m.__dict__.update(run_eap=lambda *a:run(resume,base,old,*a),ENTERPRISE_TARGET=target);exec(compile(src,m.__file__,'exec'),m.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; preserve state, no automatic retry',flush=True);sys.exit(1)

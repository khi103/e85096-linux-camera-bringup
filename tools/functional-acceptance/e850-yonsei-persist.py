#!/usr/bin/env python3
"""Persist accepted Yonsei Wi-Fi profile and exact WLAN boot inputs, no live reconfiguration.
Existing same-boot ACM path; no scan, reauth, service enable/start, reboot or module reload.
Credentials are entered locally, delivered with the existing no-echo receiver and saved root-only.
"""
import hashlib,json,sys,types,zipfile,time,os,re,shlex,io
from pathlib import Path
P=Path('/mnt/c/Users/Public')
HELPER='e850-yonsei-service-ownership-resume.py'
HELPER_SHA='cab46655b5742d0f99dd011fb09934c0506fabee11ce28f755ad4b8e61aa4d70'
LAST='e850-yonsei-ownership-resume-20261215-015044-c73945'
LAST_SHA='1f9293573b5c60808c9b4fc07850b42102335cf1d7b8aeb1a5680f0f0fbb6f23'
WORKER='5f5419cdab5d52449ea9a0f3d47f676bfd38d9b036374a4f2c150c9a87639c95'
KMSG=[198495,'577eb892b9768f2efdec0a5df22c4b9dac33348b914481c7a35da765c6e4a2ab']
ENV=[131072,'01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e']
GOOD={'MainPID':'0','Result':'success','ExecMainCode':'1','ExecMainStatus':'0','ActiveState':'active','SubState':'exited'}
DEST='/opt/e850-wifi'
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+p.name);b=p.read_bytes();need(sha(b)==h,'SHA256 differs '+p.name);return b
def evidence(root):
    with zipfile.ZipFile(io.BytesIO(checked(root/(LAST+'.zip'),LAST_SHA))) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'Unexpected ZIP');j=json.loads(z.read('summary.json'))
    t=j['target'];r=t['result'];need(j['status']=='EAP_WLAN_DHCP_PASS' and j['unit']==GOOD and j['worker_sha256']==WORKER and t['identity']=={'worker_matches':True} and all(t['private_absent'].values()) and not any(t['trace'].values()),'Actual success/cleanup differs')
    need(t['files']['kernel.kmsg']==KMSG and t['files']['prefix_ok'] is True and t['files']['boot1-env.bin']==ENV,'Actual safety evidence differs')
    need(r['association']=='PASS' and r['auth']=='PASS_TTLS_PAP_CA_DOMAIN' and r['dhcp']=='PASS' and r['status']=='WLAN_DHCP_PASS_TEMPORARY' and all(r['completed_checks'].values()) and r['wpa_status']=={'state':'COMPLETED','key_mgmt':'WPA2/IEEE 802.1X/EAP','eap_success':True,'port_authorized':True} and r['frequency_MHz']==2412,'Actual association not established')
    need(r['ssh']=='HOLD_NO_UNIQUE_PC_OR_LOGIN_ACCOUNT' and r['vnc']=='NOT_RUN','Unexpected remote state');return j

# The actual previous worker contains the reviewed module/firmware/boot/thermal
# guards. Import definitions only (never its association entrypoint). The new
# worker has its own /run directory and must not overwrite prior evidence.
TARGET=r'''
import hashlib,json,os,stat,subprocess,sys,time,re,shutil,ipaddress
from pathlib import Path
prior=Path('/run/'+SAVE_LAST);here=Path(__file__).resolve().parent

def req(v,m):
 if not v:raise RuntimeError(m)
def digest(p):
 req(p.is_file() and not p.is_symlink(),'File type mismatch');b=p.read_bytes();return [len(b),hashlib.sha256(b).hexdigest()]
req(prior.resolve(strict=True)==prior and prior.stat().st_uid==0,'Previous stage identity')
worker=prior/'network-worker.py';req(digest(worker)[1]==SAVE_WORKER,'Previous worker differs');req(digest(prior/'kernel.kmsg')==SAVE_KMSG and digest(prior/'boot1-env.bin')==SAVE_ENV,'Previous evidence differs')
raw=worker.read_text();anchor='\nstate();mon=Monitor()';req(raw.count(anchor)==1,'Previous entry boundary')
exec(compile(raw.split(anchor,1)[0],str(worker),'exec'),globals())
STAGE=here;log=STAGE/'kernel.kmsg';PREFIX_ID=list(SAVE_KMSG);_new_offset=PREFIX_ID[0]

# All commands in this transaction are read-only except new private profile
# staging, side-by-side durable files and the existing private handshake.
def props(unit,fields):
 a=subprocess.run(['systemctl','show',unit]+sum((['-p',x] for x in fields),[]),capture_output=True,text=True,timeout=8)
 req(a.returncode==0,'Unit query failed');u=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x);req(set(u)==set(fields),'Unit metadata mismatch');return u

def live_connection():
 req(props(prior.name+'.service',list(SAVE_GOOD))==SAVE_GOOD,'Accepted worker no longer terminal')
 w=props(prior.name+'-wpa.service',['MainPID','ActiveState']);pid=int(w['MainPID']);req(w['ActiveState']=='active' and pid>0,'Successful WLAN service no longer active')
 p=Path('/proc')/str(pid);req(p.stat().st_uid==0 and (p/'exe').resolve(strict=True)==Path('/usr/sbin/wpa_supplicant').resolve(strict=True),'WLAN service owner differs')
 argv=(p/'cmdline').read_bytes().rstrip(b'\0').split(b'\0');req(argv[1:]==[b'-i',b'wlan0',b'-D',b'nl80211',b'-c',os.fsencode(prior/'wpa.conf'),b'-f',os.fsencode(prior/'wpa-private.log')],'Unexpected active WLAN arguments')
 for n in ('secret.json','wpa.conf','wpa-private.log'):req(not os.path.lexists(prior/n),'Old private file remains')
 a=read_status(prior/'wpa');bss=a.get('bssid','').lower();req(re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}',bss) and a.get('ssid')=='Yonsei' and a.get('wpa_state')=='COMPLETED' and a.get('freq')=='2412' and a.get('key_mgmt') in ('WPA2/IEEE 802.1X/EAP','WPA2-EAP') and a.get('EAP state')=='SUCCESS' and a.get('suppPortStatus')=='Authorized' and a.get('pairwise_cipher')==a.get('group_cipher')=='CCMP','Current Enterprise association not established')
 req(all(completed_checks(a,(0,2412,bss)).values()),'Current EAP settings differ');policy(2412)
 info=wlan_ipv4();ip=[x for x in info if x.get('scope')=='global' and x.get('dynamic')];req(len(ip)==1,'Current DHCP address unavailable');ip=ipaddress.IPv4Interface(ip[0]['local']+'/'+str(ip[0]['prefixlen']));req(not(ip.ip.is_loopback or ip.ip.is_link_local or ip.ip.is_unspecified),'Invalid WLAN IP')
 req(props('systemd-networkd.service',['MainPID','ActiveState'])['ActiveState']=='active','DHCP service inactive')
 req(not any(x.get('dst')=='default' and x.get('dev')=='wlan0' for x in json.loads(short(['ip','-j','-4','route','show','table','main']))),'Unexpected WLAN default route')
 return pid,bss,str(ip)

def write_new(path,b,mode=0o600):
 with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode),'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 st=path.lstat();req(stat.S_ISREG(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==mode and path.read_bytes()==b,'Write verification failed')

def sync_dir(p):
 fd=os.open(p,os.O_DIRECTORY|os.O_RDONLY);os.fsync(fd);os.close(fd)

def verify_paths():
 p=Path(SAVE_DEST);req(p.parent.resolve(strict=True)==p.parent and p.parent.stat().st_uid==0 and not (p.parent.stat().st_mode&0o022),'Unsafe persistent directory')
 req(not os.path.lexists(p) and not os.path.lexists(p.with_name(p.name+'.staging')),'Persistent profile already exists; no overwrite')
 req(not os.path.lexists('/etc/systemd/system/e850-wifi.service') and not os.path.lexists('/etc/systemd/system/multi-user.target.wants/e850-wifi.service'),'Existing boot service; no overwrite')
 req(shutil.disk_usage(p.parent).free>=32*1024*1024,'Insufficient persistent space')
 # Compare actual runtime DHCP config with the exact tested bytes.
 p1=Path('/run/systemd/network/00-00-e850-wlan.network');p2=Path('/run/systemd/network/00-01-e850-other.network')
 for p,b in ((p1,SAVE_DHCP),(p2,SAVE_OTHER)):req(p.is_file() and not p.is_symlink() and p.stat().st_uid==0 and p.read_bytes()==b,'Live DHCP configuration differs')
 ca=Path('/etc/ssl/certs/ca-certificates.crt');req(ca.is_file() and ca.stat().st_uid==0 and not(ca.stat().st_mode&0o022) and ca.stat().st_size>0,'CA bundle unavailable')

state();mon=Monitor();r={'status':'STOP','step':'CHECK','auto_start':'NOT_ENABLED','reconnect_test':'NOT_RUN'};pending=None
try:
 guard(mon);req(log.is_file() and log.stat().st_size>=SAVE_KMSG[0] and hashlib.sha256(log.read_bytes()[:SAVE_KMSG[0]]).hexdigest()==SAVE_KMSG[1],'Kernel log continuity differs')
 for p,v in STAGED.items():req(Path(p).resolve(strict=True)==Path(p) and ident(p)==v,'Staged profile changed')
 for f in BOOT_FILES:req(ident(f['target_path'])==[f['bytes'],f['sha256']],'Boot file changed')
 for p in ('/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'):req(not os.path.lexists(p),'Unexpected residual authorization')
 check_services();req(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM state changed');no_package_tasks(mon);env_after()
 req(all(live(n) for n in WLAN_ORDER) and not live('scsc_bt'),'WLAN module state changed')
 files=firmware_package();lib=Path('/lib').resolve(strict=True);plan=firmware_plan(Path('/vendor/etc/wifi'),lib/'etc/wifi',lib,files);req(not plan[1] and plan[2],'Firmware identity changed')
 pan=Path('/proc/driver/mxman_ctrl0/mx_panic').lstat();req(stat.S_ISREG(pan.st_mode) and pan.st_uid==0 and stat.S_IMODE(pan.st_mode)==0o600,'Panic control permissions differ')
 mods={n:module_path(n) for n in WLAN_ORDER};req(sum(p.stat().st_size for p in mods.values())<24*1024*1024,'Module bundle size bound')
 conn=live_connection();other=nonwlan_net();verify_paths();req(not os.path.lexists(STAGE/'secret.json'),'Unexpected secret file')
 r['step']='READY';filejson('save-ready.json',{'status':'READY_TO_SAVE','live_association':True,'live_dhcp':True,'module_count':len(mods),'firmware_count':len(files)})
 end=time.monotonic()+240
 while not os.path.lexists(STAGE/'credentials-ready'):
  guard(mon);req(not (STAGE/'cancel').exists() and time.monotonic()<end,'Private input cancelled/timed out');time.sleep(.25)
 ack=STAGE/'credentials-ready';req(ack.is_file() and not ack.is_symlink() and ack.stat().st_uid==0 and ack.read_bytes()==b'EAP_INPUT_ONCE\n','Private receipt differs')
 secret=STAGE/'secret.json';st=secret.lstat();req(stat.S_ISREG(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o600,'Private input metadata differs');s=json.loads(secret.read_text());private_remove(secret)
 # Generate exactly the tested TTLS/PAP/CA profile, pinning the currently
 # successful BSS and frequency, but point the control socket to a future /run.
 req(set(s)=={'identity','password'},'Credential schema differs');s.update(user='',pc=[],key='',vnc='')
 profile=eap_profile(Path('/run/e850-wifi/wpa'),s,(0,2412,conn[1]));s.clear()
 guard(mon);state();env_after();req(live_connection()==conn and nonwlan_net()==other,'Current network changed');verify_paths();r['step']='PERSIST'
 dest=Path(SAVE_DEST);pending=dest.with_name(dest.name+'.staging');pending.mkdir(mode=0o700);(pending/'modules').mkdir(mode=0o700)
 # Store only under a new root-owned directory. No original module, firmware,
 # service, boot environment or live network configuration is overwritten.
 inventory={}
 for n,p in mods.items():
  guard(mon);q=pending/'modules'/(n+'.ko');b=p.read_bytes();write_new(q,b);req(digest(q)==ident(p),'Saved module differs');inventory[n]={'file':'modules/'+n+'.ko','identity':digest(q),'metadata':MODS[n]}
 write_new(pending/'wlan.network',SAVE_DHCP);write_new(pending/'other.network',SAVE_OTHER)
 manifest={'schema':1,'scope':'SAVED_PROFILE_AND_REVIEWED_BOOT_INPUTS_NOT_ENABLED','release':os.uname().release,'bootargs':read('/proc/cmdline'),'module_order':list(WLAN_ORDER),'modules':inventory,'firmware':{n:[len(b),hashlib.sha256(b).hexdigest()] for n,b in files.items()},'dhcp_policy':'IPv4_only_no_default_route_no_DNS','profile':{'file':'yonsei.conf','owner':'root','mode':'0600','ssid':'Yonsei','auth':'WPA2-Enterprise TTLS/PAP','ca':'system bundle','domain_suffix':'yonsei.ac.kr','frequency_MHz':2412,'pinned_current_BSS':True},'boot_activation':'NOT_ENABLED','previous_functional_pass':SAVE_LAST,'previous_worker_sha256':SAVE_WORKER}
 write_new(pending/'manifest.json',(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode())
 # Keep the validated current credential config private; never hash or include
 # it in results (a hash of a low-entropy password is not safe evidence).
 write_new(pending/'yonsei.conf',profile);del profile
 sync_dir(pending/'modules');sync_dir(pending);guard(mon);env_after();req(live_connection()==conn and nonwlan_net()==other,'Current network changed during save')
 req(not os.path.lexists(dest),'Persistent profile path appeared');os.rename(pending,dest);pending=None;sync_dir(dest.parent)
 st=(dest/'yonsei.conf').lstat();req(dest.stat().st_uid==0 and stat.S_IMODE(dest.stat().st_mode)==0o700 and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==0,'Persistent file permissions differ')
 guard(mon);state();env_after();req(live_connection()==conn and nonwlan_net()==other,'Current network changed after save')
 r.update(status='PROFILE_SAVED_LIVE_CONNECTION_PRESERVED',step='COMPLETE',profile_saved=True,profile_mode='0600',directory_mode='0700',module_count=len(inventory),firmware_count=len(files),manifest_sha256=digest(dest/'manifest.json')[1],current_association=True,current_dhcp=True,credentials_reentered_not_reauthenticated=True)
except BaseException as ex:
 # No traceback or exception message can contain input credentials.
 r['failure_class']=type(ex).__name__;import traceback
 r['failure_line']=traceback.extract_tb(ex.__traceback__)[-1].lineno
 raise RuntimeError('Persistent save STOP; inspect safe phase/line') from None
finally:
 try:
  private_remove(STAGE/'secret.json')
  # If staging failed, remove only our private config (if present). Never
  # delete a completed persistent profile or any unrelated path. Retain
  # partial nonsecret assets for diagnosis; never activate them.
  if pending is not None:private_remove(pending/'yonsei.conf')
  r['profile_present']=os.path.lexists(Path(SAVE_DEST)/'yonsei.conf');r['secret_absent']=not os.path.lexists(STAGE/'secret.json');filejson('save-result.json',r)
 finally:mon.close()
'''
DHCP=b'[Match]\nName=wlan0\n[Network]\nDHCP=ipv4\nLinkLocalAddressing=no\nIPv6AcceptRA=no\n[DHCPv4]\nUseDNS=no\nUseRoutes=no\nUseNTP=no\nUseHostname=no\nSendHostname=no\n'
OTHER=b'[Match]\nName=*\n[Link]\nUnmanaged=yes\n'
def save_source():
    values={'SAVE_LAST':LAST,'SAVE_WORKER':WORKER,'SAVE_KMSG':KMSG,'SAVE_ENV':ENV,'SAVE_GOOD':GOOD,'SAVE_DEST':DEST,'SAVE_DHCP':DHCP,'SAVE_OTHER':OTHER}
    s=''.join(k+'='+repr(v)+'\n' for k,v in values.items())+TARGET;compile(s,'persistent save worker','exec');return s.encode()

def save(old,g,q,r,phase,fs,a,e,net,ov,off,promote,out):
    stage='/run/'+out.name;unit=out.name+'.service';launched=False
    def status():
        t=q('systemctl show '+unit+' -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus -p MainPID',30);v=dict(re.findall(r'(?m)^(ActiveState|SubState|Result|ExecMainCode|ExecMainStatus|MainPID)=([A-Za-z0-9_-]*)\s*$',t));need(len(v)==6,'Unit metadata absent');return v
    def terminal(v):return v['MainPID']=='0' and (v['ActiveState'],v['SubState']) in {('failed','failed'),('active','exited'),('inactive','dead')}
    def wait(name,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            v=g['read_json'](q,stage+'/'+name,'SAVE_JSON',25)
            if v is not None:return v
            if terminal(status()):break
            time.sleep(1)
        raise RuntimeError('Save worker did not produce '+name+'; no retry')
    # Verify old PASS evidence before approval and transferring the new worker.
    need(ov.confirm('SAVE-YONSEI','Authorize permanent root-only storage of your own Yonsei TTLS/PAP credentials (reversible on disk, no encryption claim) and exact WLAN modules/boot inputs in /opt/e850-wifi. No reauth, service start/enable, reboot or current connection change. Keep DC/ACM/FTDI/cooling/recovery, HDMI unplugged, Minicom closed. Future boot activation is a separate safety gate.'),'Approval absent')
    try:
        src=save_source();r['worker_sha256']=sha(src);g['stage_small'](q,stage,src);phase('WORKER_STAGED')
        text=q('systemd-run --unit='+unit+' --no-block --property=Type=oneshot --property=RemainAfterExit=yes --property=TimeoutStartSec=infinity --property=StandardOutput=append:'+stage+'/worker.log --property=StandardError=inherit /usr/bin/python3 -I '+stage+'/network-worker.py; r=$?; echo NETWORK_LAUNCH_RC=$r',45);need(re.findall(r'(?m)^NETWORK_LAUNCH_RC=(\d+)\s*$',text)==['0'],'Save worker launch failed');launched=True
        ready=wait('save-ready.json',85);need(ready.get('status')=='READY_TO_SAVE' and ready.get('live_association') and ready.get('live_dhcp'),'Pre-save connection not established');r['ready']=ready;phase('SAVE_READY')
        print('Enter the same portal account that just succeeded. Both inputs are hidden; they are stored only on the board.',flush=True)
        data={'identity':old.hidden('Yonsei portal ID (not echoed): '),'password':old.hidden('Yonsei portal password (not echoed): ')}
        try:g['secret_transfer'](a,e,stage,data)
        finally:data.clear()
        phase('PRIVATE_INPUT_RECEIVED');need(not terminal(status()),'Worker stopped after receipt');ack=q('umask 077; (set -C; printf "EAP_INPUT_ONCE\\n" > '+stage+'/credentials-ready) && echo EAP_INPUT_ACK',20);need(ack.splitlines().count('EAP_INPUT_ACK')==1,'Private acknowledgement unknown; no retry');phase('PRIVATE_INPUT_ACK')
        r['save']=wait('save-result.json',85);end=time.monotonic()+25;v=status()
        while not terminal(v) and time.monotonic()<end:time.sleep(1);v=status()
        r['unit']=v;need(v==GOOD and r['save'].get('status')=='PROFILE_SAVED_LIVE_CONNECTION_PRESERVED' and r['save'].get('secret_absent') is True,'Persistent save not confirmed');r['status']='PERSISTENT_PROFILE_SAVED';phase('PERSISTENT_PROFILE_SAVED');return 0
    finally:
        if launched and r.get('status')!='PERSISTENT_PROFILE_SAVED':
            try:
                v=status()
                if not terminal(v):q('umask 077; (set -C; printf "CANCEL\\n" > '+stage+'/cancel)',20)
                end=time.monotonic()+20
                while not terminal(v) and time.monotonic()<end:time.sleep(1);v=status()
                r['unit']=v
                if terminal(v):
                    r['save']=g['read_json'](q,stage+'/save-result.json','SAVE_FINAL',25)
                    # The old receiver can complete just after the worker exits.
                    # Only stat/unlink the new owned private input, never read it.
                    r['private_absent']=old.short_meta(q,stage,old.MARKERS)
                    if not r['private_absent']['secret.json']:
                        need(old.short_meta(q,stage,old.IDENT,r['worker_sha256'])=={'worker_matches':True} and status()==v,'Cannot verify late private cleanup')
                        old.short_meta(q,stage,old.CLEAN_PRIVATE);r['private_absent']=old.short_meta(q,stage,old.MARKERS)
            except Exception:r['cleanup_evidence']='HOLD_UNVERIFIED'

def prepare(root):
    evidence(root);helper=types.ModuleType('owner');helper.__file__=str(root/HELPER);exec(compile(checked(root/HELPER,HELPER_SHA),helper.__file__,'exec'),helper.__dict__);old,src,target=helper.prepare(root)
    ns={'__name__':'fixture','ENTERPRISE_TARGET':target};exec(compile(src,'previous host','exec'),ns);need(sha(ns['target_source'](ns['evidence'](root)))==WORKER,'Previous actual worker mismatch')
    src=helper.once(src,"out=P/('e850-yonsei-ownership-resume-'","out=P/('e850-yonsei-persist-'")
    compile(src,'save host','exec');return old,src,target

def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL');old,src,target=prepare(P);m=types.ModuleType('__main__');m.__file__=str(P/HELPER);m.__dict__.update(run_eap=lambda *a:save(old,*a),ENTERPRISE_TARGET=target);exec(compile(src,m.__file__,'exec'),m.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; preserve state, no automatic retry',flush=True);sys.exit(1)

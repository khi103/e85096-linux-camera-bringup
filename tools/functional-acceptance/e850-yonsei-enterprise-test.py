#!/usr/bin/env python3
"""Same-boot Yonsei TTLS/PAP trial; CA/domain validation, no persistent setup.
Uses the exact prior auto-channel controller, no old PSK execution.
"""
import base64,gzip,hashlib,json,re,shlex,sys,types,zipfile,time,os,getpass,secrets,tempfile,subprocess,shutil,ipaddress,warnings
from pathlib import Path
P=Path('/mnt/c/Users/Public')
AUTO='e850-remote-platform-auto-channel.py'; AUTO_SHA='4d4b7ef9e12501ef8c7f4fcea1c336118c22dfccd2687ee22a38342274c7b8c8'
BASE='e850-remote-platform-test.py'; BASE_SHA='3bde1e45c95876ccf23789f9933b186ca19f17c1025457ff5a1cba73f5e3d24d'
LAST='e850-remote-eap-preflight-20261215-002726-4d34d9.zip'; LAST_SHA='2d26c4c9fcf4897fb564ab95db9c9ace608fd06b302023ca89fed2b3d7f002af'
FAILED='e850-remote-platform-test-20261215-001009-2b8b78'; FAILED_SHA='0a98cd85d49880e7eda2bc60212b448f1dc2a8df5a20fe551c2e27f31c938ff3'; WORKER='96ac33c9919986da2162d8c497444ee25fbbece85636c5186ded0ebc1c511b66'
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'; PREFIX=[185820,'4f5312aba6d4d7fed60a93f0677cd08c78b0ca9931666891cec9c415e66ade91']; ENV=[131072,'01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e']
FAILUNIT={'MainPID':'0','Result':'exit-code','ExecMainCode':'1','ExecMainStatus':'1','ActiveState':'failed','SubState':'failed'}
GOOD={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0','MainPID':'0'}

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,d):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+p.name);b=p.read_bytes();need(sha(b)==d,'SHA256 differs '+p.name);return b
def summary(root,name,d):
    import io
    with zipfile.ZipFile(io.BytesIO(checked(root/name,d))) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'Unexpected ZIP inventory');return json.loads(z.read('summary.json'))
def evidence(root):
    j=summary(root,LAST,LAST_SHA);t=j['target'];need(j['status']=='EAP_PREFLIGHT_EVIDENCE' and t['status']=='READ_ONLY_EVIDENCE' and t['identity']==t['identity_after']=={'boot_matches':True,'worker_matches':True} and t['unit_before']==t['unit_after']==FAILUNIT,'Prior terminal evidence differs')
    need(t['markers1']==dict.fromkeys(('ready','arm','arm.tmp','remote-ready.json'),'ABSENT') and t['markers2']['secret.json']==t['markers2']['wpa.conf']=='ABSENT' and t['worker_log']=={'worker_lines':[143],'exception_classes':['IndexError']} and all(t['network'].values()),'Prior failure/cleanup evidence differs')
    x=summary(root,FAILED+'.zip',FAILED_SHA);need(x['error']=='Worker not ready' and x['worker_sha256']==WORKER and set(x['phase_seconds'])=={'NATIVE_PASS','WORKER_STAGED','PRIVATE_INPUT_RECEIVED'},'Original failure differs')

def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs');return s.replace(a,b,1)

# Source injected into the exact previous guarded target worker.
HELPERS=r'''
def ipv4_info(text):
 rows=json.loads(text);need(isinstance(rows,list) and len(rows)<=1,'IPv4 address rows ambiguous')
 if not rows:return []
 need(isinstance(rows[0],dict) and rows[0].get('ifname')=='wlan0','WLAN address identity differs')
 entries=rows[0].get('addr_info',[]);need(isinstance(entries,list) and all(isinstance(x,dict) for x in entries),'Address JSON differs')
 return [x for x in entries if x.get('family')=='inet']
def wlan_ipv4():
 # Validate the device separately: filtered address output may legitimately be [].
 link=json.loads(short(['ip','-j','link','show','dev','wlan0']));need(isinstance(link,list) and len(link)==1 and isinstance(link[0],dict) and link[0].get('ifname')=='wlan0','WLAN interface identity missing or ambiguous')
 return ipv4_info(short(['ip','-j','-4','addr','show','dev','wlan0']))
def enterprise_candidates(text):
 matches=[];eligible=[];seen=set();bad=0
 for b in re.split(r'(?m)^BSS (?=[0-9a-fA-F:]{17}\b)',text)[1:]:
  names=re.findall(r'(?m)^\s*SSID: ([^\r\n]*)$',b)
  if len(names)!=1 or decode_iw_ssid(names[0])!=b'Yonsei':continue
  fs=re.findall(r'(?m)^\s*freq:\s*(\d+)\s*$',b)
  if len(fs)!=1:bad+=1;continue
  f=int(fs[0])
  if f not in range(2412,2463,5):continue
  matches.append(f);mac=re.match(r'([0-9a-fA-F:]{17})(?:\(|\s|$)',b);ages=re.findall(r'(?m)^\s*last seen:\s*(\d+) ms ago\s*$',b);sig=re.findall(r'(?m)^\s*signal:\s*(-?\d+(?:\.\d+)?) dBm\s*$',b)
  rsn=re.findall(r'(?m)^\s*RSN:\s*\* Version: 1\s*$',b);group=re.findall(r'(?m)^\s*\* Group cipher:\s*(.+)$',b);pair=re.findall(r'(?m)^\s*\* Pairwise ciphers:\s*(.+)$',b);auth=re.findall(r'(?m)^\s*\* Authentication suites:\s*(.+)$',b)
  secondary=re.findall(r'(?m)^\s*\* secondary channel offset:\s*(.+)$',b);ht=bool(re.search(r'(?im)^\s*HT (?:operation|capabilities):',b));wide=bool(re.search(r'(?im)^\s*(?:VHT|EHT) operation:',b))
  width_ok=not wide and (secondary==['no secondary'] or (not ht and not secondary))
  auth_ok=len(auth)==1 and bool(re.search(r'(?:^|\s)IEEE 802\.1X(?:\s|$)',auth[0]))
  security_ok=len(rsn)==1 and group==['CCMP'] and len(pair)==1 and 'CCMP' in pair[0].split() and auth_ok
  if not(mac and re.fullmatch(r'(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}',mac[1]) and len(ages)==1 and int(ages[0])<=60000 and len(sig)==1 and -120<=float(sig[0])<=0 and width_ok and security_ok):bad+=1;continue
  addr=mac[1].lower();need(addr not in seen,'Duplicate eligible BSS; no association');seen.add(addr);eligible.append((float(sig[0]),f,addr))
 # Campus roaming APs may legitimately share an SSID on several channels.
 # Select one strongest compatible BSS and pin it for this finite trial only.
 best=sorted(eligible,key=lambda x:(-x[0],x[1],x[2]))[0] if eligible else None
 report={'matching_bss_count':len(matches),'eligible_bss_count':len(eligible),'blocked_bss_count':bad,'eligible_channels':sorted({(x[1]-2407)//5 for x in eligible}),'selected_frequency_MHz':best[1] if best else None}
 return report,best

def eap_profile(ctrl,s,best):
 need(set(s)=={'identity','password','user','pc','key','vnc'},'Private EAP fields differ')
 for k in ('identity','password'):
  need(isinstance(s[k],str) and re.fullmatch(r'(?:[0-9a-f]{2}){1,128}',s[k]),'Private EAP format differs')
  need(all(ord(c)>=32 and ord(c)!=127 for c in bytes.fromhex(s[k]).decode('utf-8')),'Private EAP control character')
 need(best[1] in range(2412,2463,5) and re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}',best[2]),'Invalid selected BSS')
 f=str(best[1]);return ('ctrl_interface='+str(ctrl)+'\nupdate_config=0\nnetwork={\nssid=596f6e736569\nbssid='+best[2]+'\nkey_mgmt=WPA-EAP\nproto=RSN\npairwise=CCMP\ngroup=CCMP\neap=TTLS\nphase2="auth=PAP"\nca_cert="/etc/ssl/certs/ca-certificates.crt"\ndomain_suffix_match="yonsei.ac.kr"\nanonymous_identity="anonymous"\nidentity='+s['identity']+'\npassword='+s['password']+'\nscan_freq='+f+'\nfreq_list='+f+'\n}\n').encode()

def eap_failure(text):
 for marker,status in [('CTRL-EVENT-EAP-TLS-CERT-ERROR','SERVER_CERTIFICATE_REJECTED'),('CTRL-EVENT-EAP-FAILURE','EAP_REJECTED'),('CTRL-EVENT-SSID-TEMP-DISABLED','SSID_TEMP_DISABLED'),('CTRL-EVENT-ASSOC-REJECT','ASSOCIATION_REJECTED')]:
  if marker in text:return status
 return None

def previous_stop():
 p=P('/run/'+EAP_FAILED);need(fp(p/'network-worker.py')[1]==EAP_OLD_WORKER,'Prior failed worker differs')
 args=['systemctl','show',p.name+'.service']+sum((['-p',x] for x in EAP_FAILUNIT),[])
 need(dict(x.split('=',1) for x in short(args).splitlines())==EAP_FAILUNIT,'Prior worker no longer terminal')
 for n in ('ready','arm','arm.tmp','remote-ready.json','secret.json','wpa.conf'):
  need(not os.path.lexists(p/n),'Unexpected old marker or private file')

def private_remove(path):
 if os.path.lexists(path):
  st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o600,'Private file metadata changed');path.unlink()
'''

# Replace old PSK target entry only after reconstructing and checking its actual bytes.
def target_patch(t):
    t=once(t,'def current_link():',HELPERS+'\ndef current_link():')
    t=once(t," need(not json.loads(short(['ip','-j','-4','addr','show','dev','wlan0']))[0].get('addr_info'),'Existing IP on wlan0')", " r['step']='PRE_READY_IPV4';previous_stop();need(not wlan_ipv4(),'Existing IPv4 on wlan0')\n ca=P('/etc/ssl/certs/ca-certificates.crt');need(ca.is_file() and ca.stat().st_uid==0 and not (ca.stat().st_mode&0o022) and ca.stat().st_size>0,'Trusted CA bundle unavailable')\n need(shutil.which('wpa_supplicant') and shutil.which('wpa_cli'),'EAP userspace missing')\n r['step']='PRE_READY_COMPLETE'")
    a=t.index(" need(secretfile.is_file() and not secretfile.is_symlink()")
    b=t.index(" cmd(mon,['systemd-run','--unit='+wpaunit",a)
    t=t[:a]+''' need(not os.path.lexists(secretfile),'Unexpected credential before discovery');other_net=nonwlan_net()
 r['step']='PASSIVE_DISCOVERY';wait_arm(mon);guard(mon);no_auto_connect();no_package_tasks(mon);need('Not connected.' in current_link() and not wlan_ipv4(),'Association state changed')
 freqs=list(range(2412,2463,5))
 for freq in freqs:policy(freq);guard(mon)
 rc,scan=cmd(mon,['iw','dev','wlan0','scan','freq']+[str(f) for f in freqs]+['passive'],45,report=False)
 r['discovery'],best=enterprise_candidates(scan);del scan;r['discovery']['scan_rc']=rc
 need(best is not None,'No compatible authorized Enterprise BSS; no association')
 guard(mon);no_auto_connect();policy(best[1]);need('Not connected.' in current_link() and not wlan_ipv4() and nonwlan_net()==other_net,'Network changed during discovery');p1,p2=netd_paths()
 r['step']='WAIT_PRIVATE_INPUT';filejson('eap-discovery.json',dict(r['discovery'],status='READY_FOR_TTLS'))
 end=time.monotonic()+240
 while not os.path.lexists(STAGE/'credentials-ready'):
  guard(mon);need(not (STAGE/'pc-done').is_file() and time.monotonic()<end,'Credential input cancelled or timed out');time.sleep(.25)
 ack=STAGE/'credentials-ready';need(ack.is_file() and not ack.is_symlink() and ack.stat().st_uid==0 and ack.read_bytes()==b'EAP_INPUT_ONCE\\n','Private input acknowledgement differs')
 st=secretfile.lstat();need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o600,'Private input metadata differs')
 s=json.loads(secretfile.read_text());private_remove(secretfile);guard(mon);no_auto_connect();policy(best[1]);need('Not connected.' in current_link() and not wlan_ipv4() and nonwlan_net()==other_net,'State changed before EAP')
 ctrl=STAGE/'wpa';ctrl.mkdir(mode=0o700);conf=STAGE/'wpa.conf';privlog=STAGE/'wpa-private.log';exclusive(privlog,b'')
 exclusive(conf,eap_profile(ctrl,s,best));s.pop('password');s.pop('identity');r['step']='EAP_TTLS_PAP';r['auth']='IN_PROGRESS'
'''+t[b:]
    t=once(t,"'/usr/sbin/wpa_supplicant','-i','wlan0','-D','nl80211','-c',str(conf)","'/usr/sbin/wpa_supplicant','-i','wlan0','-D','nl80211','-c',str(conf),'-f',str(privlog)")
    a=t.index(' end=time.monotonic()+35\n while time.monotonic()<end:');b=t.index(' exclusive(p1,',a)
    t=t[:a]+''' end=time.monotonic()+45
 while time.monotonic()<end:
  guard(mon);a=read_status(ctrl)
  with privlog.open('rb') as f:f.seek(max(0,privlog.stat().st_size-65536));failure=eap_failure(f.read(65536).decode(errors='replace'))
  if failure:r['auth']=failure;raise RuntimeError('Enterprise association rejected; no retry')
  if a.get('wpa_state')=='COMPLETED':
   need(a.get('freq')==str(best[1]) and a.get('bssid','').lower()==best[2] and a.get('key_mgmt') in ('WPA2-EAP','WPA-EAP') and a.get('pairwise_cipher')=='CCMP' and a.get('group_cipher')=='CCMP','Associated security/frequency differs');break
  if short(['systemctl','show',wpaunit,'-p','ActiveState','--value']).strip() in ('failed','inactive'):r['auth']='SUPPLICANT_STOP';raise RuntimeError('Supplicant stopped')
  time.sleep(.25)
 else:r['auth']='TIMEOUT';raise RuntimeError('Enterprise association timeout; no retry')
 private_remove(conf);private_remove(privlog);r['auth']='PASS_TTLS_PAP_CA_DOMAIN';r['association']='PASS';r['frequency_MHz']=best[1];r['step']='DHCP';filejson('association.json',r)
'''+t[b:]
    t=once(t,"info=json.loads(short(['ip','-j','-4','addr','show','dev','wlan0']))[0].get('addr_info',[])","info=wlan_ipv4()")
    t=once(t,"dhcp='PASS',status='WLAN_DHCP_PASS'","dhcp='PENDING_VALIDATION',status='STOP'")
    t=once(t," filejson('dhcp-result.json',r)"," r.update(dhcp='PASS',status='WLAN_DHCP_PASS');filejson('dhcp-result.json',r)")
    t=once(t," user=s['user'];peers=", " r['step']='SSH_VNC';user=s['user'];peers=")
    t=once(t,"finally:\n try:\n  if cleanup is not None:cleanup()", "except BaseException as ex:\n import traceback\n r['failure_class']=type(ex).__name__;r['failure_line']=traceback.extract_tb(ex.__traceback__)[-1].lineno\n raise RuntimeError('Enterprise worker STOP; inspect sanitized result') from None\nfinally:\n try:\n  for name in ('secret.json','wpa.conf','wpa-private.log'):private_remove(STAGE/name)\n  if cleanup is not None:cleanup()")
    # Old cleanup checks conf only if it still exists; our private files are already removed.
    t=once(t,"  if secretfile.is_file() and not secretfile.is_symlink():secretfile.unlink()","  private_remove(secretfile)")
    compile(t,'enterprise target','exec');return t

# Short evidence lines, based on the actual nine-query ACM PASS.
def short_meta(q,stage,code,*args):
    header="import json,sys,os,hashlib\nfrom pathlib import Path\np=Path(sys.argv[1]);assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==sys.argv[2]\nassert p.parent==Path('/run') and p.resolve(strict=True)==p and p.stat().st_uid==0\n"
    src=header+code+"\nprint('EAP_RESULT '+json.dumps(r,separators=(',',':')),flush=True)\n";compile(src,'short query','exec')
    packed=base64.b64encode(gzip.compress(src.encode(),mtime=0)).decode();line=shlex.join(['python3','-I','-c',"exec(__import__('gzip').decompress(__import__('base64').b64decode("+repr(packed)+")))",stage,BOOT,*map(str,args)])
    need(len(line.encode())<=1000 and '\n' not in line and '\r' not in line,'Serial line bound');rows=[s[11:] for s in q(line,30).splitlines() if s.startswith('EAP_RESULT ')];need(len(rows)==1,'Evidence response absent');return json.loads(rows[0])
IDENT="f=p/'network-worker.py';assert f.is_file() and not f.is_symlink();r={'worker_matches':hashlib.sha256(f.read_bytes()).hexdigest()==sys.argv[3]}"
MARKERS="r={n:not os.path.lexists(p/n) for n in ('secret.json','wpa.conf','wpa-private.log')}"
CLEAN_PRIVATE="import stat\nr={}\nfor n in ('secret.json','wpa.conf','wpa-private.log'):\n f=p/n\n if os.path.lexists(f):\n  st=f.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o600;f.unlink();r[n]='REMOVED'\n else:r[n]='ABSENT'"
HASHES="r={}\nfor n in ('kernel.kmsg','boot1-env.bin'):\n f=p/n\n if f.is_file() and not f.is_symlink():\n  b=f.read_bytes();r[n]=[len(b),hashlib.sha256(b).hexdigest()]\n  if n=='kernel.kmsg':r['prefix_ok']=len(b)>=int(sys.argv[3]) and hashlib.sha256(b[:int(sys.argv[3])]).hexdigest()==sys.argv[4]"
DELTA="f=p/'kernel.kmsg';assert f.is_file() and not f.is_symlink();b=f.read_bytes();i=int(sys.argv[3]);assert hashlib.sha256(b[:i]).hexdigest()==sys.argv[4];d=b[i:];r={'delta':[len(d),hashlib.sha256(d).hexdigest()]}"
TRACE=r'''import re
f=p/'worker.log';r={'lines':[],'classes':[]}
if f.is_file() and not f.is_symlink():
 with f.open('rb') as g:g.seek(max(0,f.stat().st_size-65536));t=g.read(65536).decode(errors='replace')
 for l in t.splitlines():
  m=re.search(r'File "[^"\r\n]+/network-worker\.py", line (\d+)',l)
  if m:r['lines'].append(int(m[1]))
  m=re.match(r'^(\w{1,48}(?:Error|Exception)):',l)
  if m:r['classes'].append(m[1])
r={k:v[-8:] for k,v in r.items()}
'''

def hidden(prompt):
    need(sys.stdin.isatty(),'Interactive terminal required for private input')
    with warnings.catch_warnings():
        warnings.simplefilter('error',getpass.GetPassWarning);v=getpass.getpass(prompt)
    need(1<=len(v.encode('utf-8'))<=128 and all(ord(c)>=32 and ord(c)!=127 for c in v),'Unsupported account input format');return v.encode('utf-8').hex()

def run_eap(g,q,r,phase,fs,a,e,net,ov,off,promote,out):
    stage='/run/'+out.name;unit=out.name+'.service';launched=False;armed=False;ok=False;keydir=None
    def status():
        t=q('systemctl show '+unit+' -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus -p MainPID',30);v=dict(re.findall(r'(?m)^(ActiveState|SubState|Result|ExecMainCode|ExecMainStatus|MainPID)=([A-Za-z0-9_-]*)\s*$',t));need(len(v)==6,'Unit metadata absent');return v
    def terminal(v):return v['MainPID']=='0' and (v['ActiveState'],v['SubState']) in {('failed','failed'),('active','exited'),('inactive','dead')}
    def wait_json(name,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            data=g['read_json'](q,stage+'/'+name,'EAP_JSON',25)
            if data:return data
            if terminal(status()):break
            time.sleep(2)
        raise RuntimeError('Worker stopped before '+name+'; no retry')
    text=q("getent passwd | awk -F: '$3>=1000 && $3<60000 && $7 ~ /\\/(bash|sh)$/ {print \"LOGIN_USER \" $1}'",30);users=list(dict.fromkeys(re.findall(r'(?m)^LOGIN_USER ([a-z_][a-z0-9_-]{0,31})\s*$',text)));user=users[0] if len(users)==1 else ''
    pc=g['pc_addresses']();need(ov.confirm('CONNECT-YONSEI','Authorize one campus-owned Yonsei WPA2-Enterprise TTLS/PAP test using your own account; CA and yonsei.ac.kr server domain required. One restricted passive 2.4 GHz scan, temporary DHCP without default route/DNS changes, optional peer-restricted SSH/VNC. Keep verified DC/ACM/FTDI/cooling/recovery, HDMI unplugged and Minicom closed; no reboot or RF override.'),'Approval absent')
    try:
        src=g['target_source'](fs);r['worker_sha256']=sha(src);g['stage_small'](q,stage,src);phase('WORKER_STAGED')
        txt=q('systemd-run --unit='+unit+' --no-block --property=Type=oneshot --property=RemainAfterExit=yes --property=TimeoutStartSec=infinity --property=StandardOutput=append:'+stage+'/worker.log --property=StandardError=inherit /usr/bin/python3 -I '+stage+'/network-worker.py; r=$?; echo NETWORK_LAUNCH_RC=$r',45);need(re.findall(r'(?m)^NETWORK_LAUNCH_RC=(\d+)\s*$',txt)==['0'],'Worker launch failed');launched=True
        txt=q(f'for i in $(seq 1 45); do if test -f {stage}/ready; then cat {stage}/ready; break; elif systemctl is-failed --quiet {unit}; then echo PRE_READY_FAILED; break; fi; sleep 1; done',60);need(txt.splitlines().count('NETWORK_READY')==1,'Worker not ready');phase('EAP_READY');net.arm(q,stage);armed=True;phase('ARMED')
        d=wait_json('eap-discovery.json',85);need(d['status']=='READY_FOR_TTLS' and d['eligible_bss_count']>0 and d['selected_frequency_MHz'] in range(2412,2463,5),'Discovery not eligible');r['discovery']=d;phase('AP_DISCOVERY_PASS');print('Yonsei channel:',(d['selected_frequency_MHz']-2407)//5,flush=True)
        if user:
            need(shutil.which('ssh') and shutil.which('ssh-keygen'),'WSL SSH client unavailable');keydir=Path(tempfile.mkdtemp(prefix='.e850-remote-key-',dir=Path.home()));subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(keydir/'id')],check=True,capture_output=True,timeout=15);key=' '.join((keydir/'id.pub').read_text().split()[:2])
        else:key=''
        secret=secrets.token_hex(4);data={'identity':hidden('Yonsei portal ID (not echoed): '),'password':hidden('Yonsei portal password (not echoed): '),'user':user,'pc':pc,'key':key,'vnc':secret}
        try:g['secret_transfer'](a,e,stage,data)
        finally:data.clear()
        phase('PRIVATE_INPUT_RECEIVED');need(not terminal(status()),'Worker stopped after private transfer');ack=q('umask 077; (set -C; printf "EAP_INPUT_ONCE\\n" > '+stage+'/credentials-ready) && echo EAP_INPUT_ACK',20);need(ack.splitlines().count('EAP_INPUT_ACK')==1,'Private input acknowledgement unknown; no retry');phase('PRIVATE_INPUT_ACK');ready=wait_json('remote-ready.json',130);need(ready.get('auth')=='PASS_TTLS_PAP_CA_DOMAIN' and ready.get('dhcp')=='PASS','Enterprise/DHCP not accepted');r['network']=ready;addr=str(ipaddress.IPv4Address(ready['ipv4']));phase('WLAN_DHCP_PASS');print('Board IPv4:',addr,flush=True)
        if shutil.which('ping'):
            ping=subprocess.run(['ping','-c','2','-W','2',addr],capture_output=True,timeout=8);r['pc_ping']='PASS' if ping.returncode==0 else 'NO_REPLY'
        if ready.get('ssh')=='READY_KEY_ONLY':
            need(user==ready['ssh_user'] and ready['peer'] in pc and keydir is not None and re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/=]+',ready['hostkey']),'SSH endpoint identity differs');known=keydir/'known_hosts';known.write_text('['+addr+']:2222 '+ready['hostkey']+'\n');os.chmod(known,0o600)
            ssh=['ssh','-F','/dev/null','-p','2222','-i',str(keydir/'id'),'-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','ConnectTimeout=5','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(known),user+'@'+addr]
            t0=subprocess.run(ssh+['id -u; cat /proc/sys/kernel/random/boot_id'],capture_output=True,text=True,timeout=12);rows=t0.stdout.splitlines();ssh_ok=t0.returncode==0 and len(rows)==2 and rows[0].isdigit() and 1000<=int(rows[0])<60000 and rows[1]==BOOT;r['pc_ssh']='PASS_NONROOT_KEY' if ssh_ok else 'HOLD_AUTH_OR_REACHABILITY';r['key_path']=str(keydir)
            if ssh_ok and ready.get('vnc')=='READY_LOOPBACK' and shutil.which('openssl'):
                try:r['pc_vnc']=g['vnc_auth_test'](ssh,secret)
                except Exception as ex:r['pc_vnc']={'status':'HOLD','exception_class':type(ex).__name__}
            if ssh_ok:print('For temporary SSH: '+shlex.join(ssh),flush=True)
        ok=True
    finally:
        if launched:
            try:
                if armed and not terminal(status()):q('umask 077; (set -C; printf "PC_DONE\\n" > '+stage+'/pc-done)',20)
                end=time.monotonic()+35;v=status()
                while not terminal(v) and time.monotonic()<end:time.sleep(2);v=status()
                r['unit']=v;need(terminal(v),'Worker not terminal; no retry or further target action')
                r['target']={};t=r['target'];t['identity']=short_meta(q,stage,IDENT,r['worker_sha256']);need(t['identity']=={'worker_matches':True},'Worker identity differs');t['private_absent']=short_meta(q,stage,MARKERS)
                if not all(t['private_absent'].values()):
                    need(v==status(),'Unit state changed before private cleanup');t['late_private_cleanup']=short_meta(q,stage,CLEAN_PRIVATE);t['private_absent']=short_meta(q,stage,MARKERS)
                t['trace']=short_meta(q,stage,TRACE);t['files']=short_meta(q,stage,HASHES,*PREFIX)
                t['result']=g['read_json'](q,stage+'/network-result.json','EAP_FINAL',25)
                if t['files'].get('prefix_ok'):
                    z=short_meta(q,stage,DELTA,*PREFIX)['delta'];t['files']['delta.kmsg']=z
                    # Preserve raw kernel evidence on target; only its hash enters the account-authentication archive.
                need(v==GOOD and all(t['private_absent'].values()) and t['files'].get('prefix_ok') and t['files'].get('boot1-env.bin')==ENV and t['result'] and t['result'].get('auth')=='PASS_TTLS_PAP_CA_DOMAIN' and t['result'].get('status')=='WLAN_DHCP_PASS_TEMPORARY','Final EAP/cleanup/safety evidence incomplete')
            except Exception as ex:r['collect_error']=str(ex)[:200];r['status']='HOLD_FINAL_EVIDENCE';ok=False
    need(ok,'Enterprise trial incomplete; see result; no retry');r['status']='EAP_WLAN_DHCP_PASS';return 0

def prepare(root):
    evidence(root);raw=checked(root/AUTO,AUTO_SHA);auto=types.ModuleType('auto');auto.__file__=str(root/AUTO);exec(compile(raw,auto.__file__,'exec'),auto.__dict__)
    source=auto.prepare(root);g=types.ModuleType('original');g.__file__=str(root/BASE);exec(compile(source,g.__file__,'exec'),g.__dict__)
    fs=g.evidence(root);actual=g.target_source(fs);need(sha(actual)==WORKER and "['ip','-j','-4','addr','show','dev','wlan0']))[0]" in actual.decode().splitlines()[142],'Exact prior failure source differs')
    target=target_patch(g.TARGET);target='EAP_FAILED='+repr(FAILED)+'\nEAP_OLD_WORKER='+repr(WORKER)+'\nEAP_FAILUNIT='+repr(FAILUNIT)+'\n'+target
    start=source.index('            text=q("getent passwd');end=source.index('        except (Exception,KeyboardInterrupt) as ex:r[\'error\']',start)
    source=source[:start]+"            rc=run_eap(globals(),q,r,phase,fs,a,e,net,ov,off,promote,out)\n"+source[end:]
    source=once(source,"out=P/('e850-remote-platform-test-'","out=P/('e850-yonsei-eap-test-'")
    # Target global is overwritten before entrypoint; no old main or PSK path executes.
    source=once(source,"if __name__=='__main__':\n    try:sys.exit(main())","TARGET=ENTERPRISE_TARGET\nif __name__=='__main__':\n    try:sys.exit(main())")
    compile(source,'enterprise host','exec');return source,target

def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL');source,target=prepare(P);m=types.ModuleType('__main__');m.__file__=str(P/BASE);m.__dict__.update(run_eap=run_eap,ENTERPRISE_TARGET=target);exec(compile(source,m.__file__,'exec'),m.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; no automatic retry',flush=True);sys.exit(1)

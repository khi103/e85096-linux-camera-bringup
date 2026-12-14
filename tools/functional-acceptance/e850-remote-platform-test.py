#!/usr/bin/env python3
"""Same-boot authorized 2.4 GHz WLAN + DHCP + temporary SSH/VNC acceptance.
No module reload, country override, persistent boot/network writes or camera replay.
"""
import base64, getpass, gzip, hashlib, ipaddress, json, os, re, secrets, shlex, shutil, struct, subprocess, sys, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PREV='e850-platform-runtime-resume.py'; PREV_SHA='f9ff69e16f8977a48e8ee78baf06ab0451332cfa53aa8eddff0e499ccb46b871'
LAST='e850-platform-runtime-resume-20261214-233042-99f5be'; ZIP_SHA='9f0dad06c9836f08f7a53525aef25cc0808a1b5d9d148af80c0fb8f76b958c66'
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'; BASE='/run/e850-reference-wlan-runtime-20261214-224030-b60879-wlan/network-worker.py'; BASE_SHA='f18039f951287927df612a50420e60f87fcec0977698ad39132d871ff34e3d95'
PREFIX=[185820,'4f5312aba6d4d7fed60a93f0677cd08c78b0ca9931666891cec9c415e66ade91']; SRC='65a35120a5478c36cb04ef1285b3f4b867c36ec5a1059e11eb8bba46569a621f'
ENV=[131072,'01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e']; GOOD={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'}
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def evidence(root):
    p=root/(LAST+'.zip');need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==ZIP_SHA,'Actual previous result differs')
    with zipfile.ZipFile(p) as z:
        need(z.testzip() is None,'Previous ZIP CRC');j=json.loads(z.read('summary.json'));t=j['target'];r=t['result'];d=json.loads(z.read('dvfs-result.json'))
        need(j['unit']==GOOD and j['worker_sha256']==SRC and t['prefix_ok'] and t['files']['kernel.kmsg']==PREFIX and t['files']['boot1-env.bin']==ENV and r['firmware_start'] and r['panic_after_status']=='PASS' and r['wlan0']=='UP_NOT_CONNECTED' and d['status']=='BOUNDED_CPU_WORKLOAD_COMPLETE','Prior runtime evidence differs')
        for n in ('dvfs-result.json','delta.kmsg','regulatory.txt','channels.txt'):
            b=z.read(n);need([len(b),sha(b)]==t['files'][n],'Prior result hash '+n)
        reg=z.read('regulatory.txt');ch=z.read('channels.txt')
        need(b'country 00: DFS-UNSET' in reg and b'(2402 - 2472 @ 40), (N/A, 20), (N/A)' in reg,'Prior world policy differs')
        return t['files']

def config_data(ssid,password,channel,user,pc,key,vnc):
    b=ssid.encode('utf-8');need(1<=len(b)<=32 and 8<=len(password.encode('ascii'))<=63 and all(32<=ord(c)<=126 for c in password),'WPA2 SSID/passphrase format')
    need(1<=channel<=11,'Only world-domain 2.4 GHz channels 1-11');freq=2407+5*channel
    return {'ssid':b.hex(),'psk':hashlib.pbkdf2_hmac('sha1',password.encode('ascii'),b,4096,32).hex(),'freq':freq,'user':user,'pc':pc,'key':key,'vnc':vnc}

# Sensitive packet is sent only after a foreground receiver disables tty echo.
# No secret command line, shell history, output, raw log, or result archive.
RECEIVER=r'''import base64,json,os,select,sys,termios,tty,time,re
from pathlib import Path
stage=Path(sys.argv[1]);boot=sys.argv[2]
assert os.geteuid()==0 and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot
assert stage.parent==Path('/run') and stage.is_dir() and not stage.is_symlink()
assert os.isatty(0) and os.ttyname(0)=='/dev/ttyGS0'
old=termios.tcgetattr(0)
try:
 tty.setraw(0);os.write(1,b'\r\nSECRET_READY\r\n');buf=b'';end=time.monotonic()+20
 while b'\n' not in buf:
  assert time.monotonic()<end and len(buf)<4096
  if select.select([0],[],[],.25)[0]:buf+=os.read(0,4096)
 assert buf.count(b'\n')==1 and buf.endswith(b'\n')
 b=base64.b64decode(buf[:-1],validate=True);assert 0<len(b)<2048;json.loads(b)
 with os.fdopen(os.open(stage/'secret.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(b)
finally:termios.tcsetattr(0,termios.TCSANOW,old)
print('SECRET_RECEIVED',flush=True)
'''

def secret_transfer(a,e,stage,data):
    cmd=e.cmd(RECEIVER,stage,BOOT);need(len(cmd.encode())<3500,'Secret receiver command length')
    common=a.PS_COMMON;need('function OpenPort' in common and 'function ReadUntil' in common and 'function Query' in common and 'VID_1D6B&PID_0104' in common,'ACM helper differs')
    quote=lambda s:"'"+s.replace("'","''")+"'"
    ps=common+"\ntry{ OpenPort 20; $s=Query 'cat /proc/sys/kernel/random/boot_id'; if($s -notmatch '(?m)^"+BOOT+"\\s*$'){throw 'Boot changed'}; $p.Write("+quote(cmd)+"+\"`r\"); $s=ReadUntil '(?m)^SECRET_READY\\s*$' 30; if($s -notmatch '(?m)^SECRET_READY\\s*$'){throw 'Secret receiver not ready'}; $payload=[Console]::ReadLine(); if(!$payload){throw 'Input absent'}; $p.Write($payload+\"`n\"); $s=ReadUntil '(?m)^SECRET_RECEIVED\\s*$' 30; if($s -notmatch '(?m)^SECRET_RECEIVED\\s*$'){throw 'Secret receipt not verified'}; Write-Output 'SECRET_OK' }catch{Write-Output 'SECRET_STOP';exit 1}finally{if($p -and $p.IsOpen){$p.Close()}}\n"
    encoded=base64.b64encode(ps.encode('utf-16-le')).decode();need(len(encoded)<28000,'Secret PS command length');exe=shutil.which('powershell.exe');need(exe,'Windows PowerShell unavailable')
    inp=base64.b64encode(json.dumps(data,separators=(',',':')).encode())+b'\n'
    # Deliberately never log stdout, stderr, input, or the exception text.
    try:r=subprocess.run([exe,'-NoLogo','-NoProfile','-NonInteractive','-EncodedCommand',encoded],input=inp,capture_output=True,timeout=120)
    except Exception:raise RuntimeError('Private credential transport failed; do not resend') from None
    need(r.returncode==0 and b'SECRET_OK' in r.stdout,'Private credential receipt not established; no retry')

TARGET=r'''
import hashlib,json,os,re,stat,subprocess,sys,time,ipaddress,pwd,shutil,tempfile,secrets,signal
from pathlib import Path
old=Path(OLD);bp=Path(BASE)
def ck(v,m):
 if not v:raise RuntimeError(m)
def fp(p):
 ck(p.is_file() and not p.is_symlink(),'Unsafe prior file '+str(p));b=p.read_bytes();return [len(b),hashlib.sha256(b).hexdigest()]
ck(fp(bp)[1]==BASE_SHA and fp(old/'network-worker.py')[1]==SRC,'Previous worker identity')
for n in ('kernel.kmsg','network-result.json','dvfs-result.json','regulatory.txt','channels.txt','boot1-env.bin'):
 ck(fp(old/n)==FILES[n],'Previous evidence differs '+n)
ck(json.loads((old/'network-result.json').read_text())['status']=='WLAN_INIT_PASS_POLICY_REVIEW_REQUIRED','Previous init status')
cmdline=['systemctl','show',old.name+'.service','-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainCode','-p','ExecMainStatus'];ck(dict(x.split('=',1) for x in subprocess.check_output(cmdline,text=True,timeout=8).splitlines())==GOOD,'Prior worker not terminal')
raw=bp.read_text();anchor='\nstate();mon=Monitor()';ck(raw.count(anchor)==1,'Source boundary');exec(compile(raw.split(anchor,1)[0],str(bp),'exec'),globals());PREFIX_ID=list(NEW_PREFIX);_new_offset=PREFIX_ID[0]
# Reuse original monitor/native/thermal/module/idle/role guards; no old entrypoint.
def short(args,timeout=8):
 r=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=timeout);need(r.returncode==0,'Command failed '+str(args[0]));return r.stdout

def exclusive(path,data,mode=0o600):
 with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,mode),'wb') as f:f.write(data)
def policy(freq):
 reg=short(['iw','reg','get']);need('country 00: DFS-UNSET' in reg and '(2402 - 2472 @ 40), (N/A, 20), (N/A)' in reg,'World policy changed before association')
 phy=(P('/sys/class/net/wlan0/phy80211')).resolve(strict=True).name;need(re.fullmatch(r'phy[0-9]+',phy),'Invalid phy');ch=short(['iw','phy',phy,'info'])
 rows=[l.strip() for l in ch.splitlines() if re.search(r'\b'+str(freq)+r' MHz\b',l)];need(len(rows)==1 and re.fullmatch(r'\* '+str(freq)+r' MHz \[\d+\] \(20\.0 dBm\)',rows[0]),'Selected frequency is not enabled under observed policy')

def current_link():
 return short(['iw','dev','wlan0','link'])
def nonwlan_net():
 a=json.loads(short(['ip','-j','-4','addr','show']));b=json.loads(short(['ip','-j','-4','route','show','table','main']));return ({x['ifname']:sorted((v['local'],v['prefixlen']) for v in x.get('addr_info',[]) if v.get('family')=='inet') for x in a if x['ifname']!='wlan0'},[x for x in b if x.get('dev')!='wlan0'])
def read_status(ctrl):
 a=subprocess.run(['wpa_cli','-p',str(ctrl),'-i','wlan0','status'],capture_output=True,text=True,timeout=4)
 return dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x)
def netd_paths():
 root=P('/run/systemd/network');root.mkdir(exist_ok=True);need(root.is_dir() and not root.is_symlink(),'Unsafe runtime network directory');first='00-00-e850-wlan.network';other='00-01-e850-other.network'
 for d in (P('/etc/systemd/network'),root,P('/usr/lib/systemd/network')):
  if not d.is_dir():continue
  for x in d.iterdir():
   need(not x.name.endswith('.netdev'),'Existing netdev config requires review')
   need(not (x.name.endswith('.network') and x.name<=other),'Earlier networkd rule requires review')
   need(x.name not in (first+'.d',other+'.d'),'Networkd override exists')
 return root/first,root/other

def ssh_config(user,peer,addr,keypath,port):
 return ('Port '+str(port)+'\nListenAddress '+addr+'\nHostKey /etc/ssh/ssh_host_ed25519_key\nPidFile '+str(STAGE/'sshd.pid')+'\nAuthorizedKeysFile '+str(keypath)+'\nAllowUsers '+user+'@'+peer+'\nPermitRootLogin no\nPasswordAuthentication no\nKbdInteractiveAuthentication no\nAuthenticationMethods publickey\nPermitEmptyPasswords no\nUsePAM yes\nStrictModes yes\nAllowTcpForwarding local\nPermitOpen 127.0.0.1:15990\nGatewayPorts no\nAllowAgentForwarding no\nX11Forwarding no\nPermitTunnel no\nLogLevel ERROR\n')
def gui_start(mon,u,secret):
 # Only a new private temporary desktop, using previously validated executables/options.
 xdir=P('/tmp/.X11-unix');made=False
 if not os.path.lexists(xdir):xdir.mkdir(mode=0o1777);os.chmod(xdir,0o1777);made=True
 st=xdir.lstat();need(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o1777,'X socket dir differs')
 need(not os.path.lexists(xdir/'X90') and not os.path.lexists('/tmp/.X90-lock'),'Display occupied')
 root=P(tempfile.mkdtemp(prefix='e850-remote-gui-',dir='/tmp'));os.chown(root,u.pw_uid,u.pw_gid);os.chmod(root,0o700)
 env={'HOME':str(root),'XDG_RUNTIME_DIR':str(root),'XDG_CONFIG_HOME':str(root/'config'),'XDG_CACHE_HOME':str(root/'cache'),'XDG_DATA_HOME':str(root/'data'),'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C','DISPLAY':':90','XAUTHORITY':str(root/'Xauthority'),'LIBGL_ALWAYS_SOFTWARE':'1'}
 ps=[]
 def own(p,b):exclusive(p,b);os.chown(p,u.pw_uid,u.pw_gid)
 def run(args,data=None):
  r=subprocess.run([str(a) for a in args],input=data,capture_output=True,env=env,user=u.pw_uid,group=u.pw_gid,extra_groups=[],timeout=8);need(r.returncode==0,'GUI auth setup failed');return r.stdout
 def start(args):
  guard(mon);p=subprocess.Popen([str(a) for a in args],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env,user=u.pw_uid,group=u.pw_gid,extra_groups=[],start_new_session=True);ps.append(p);return p
 def clean():
  for p in reversed(ps):
   if p.poll() is None:
    os.killpg(p.pid,signal.SIGTERM)
    try:p.wait(timeout=4)
    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
  need(not os.path.lexists(xdir/'X90') and not os.path.lexists('/tmp/.X90-lock'),'GUI socket/lock remains')
  shutil.rmtree(root)
  if made:xdir.rmdir()
 try:
  own(root/'Xauthority',b'');run(['xauth','-f',root/'Xauthority','add',':90','MIT-MAGIC-COOKIE-1',secrets.token_hex(16)])
  pw=shutil.which('tigervncpasswd') or shutil.which('vncpasswd');need(pw,'VNC password tool missing');enc=run([pw,'-f'],secret.encode()+b'\n');need(len(enc)==8,'VNC password format');own(root/'vncpasswd',enc)
  x=start(['Xtigervnc',':90','-geometry','800x600','-depth','24','-localhost','yes','-rfbport','15990','-SecurityTypes','VncAuth','-PasswordFile',root/'vncpasswd','-nolisten','tcp','-auth',root/'Xauthority'])
  end=time.monotonic()+10
  while time.monotonic()<end:
   guard(mon);need(x.poll() is None,'Xvnc exited');ls=short(['ss','-H','-ltn','sport = :15990']).splitlines()
   if ls:
    need(all(l.split()[3] in ('127.0.0.1:15990','[::1]:15990') for l in ls),'VNC not loopback only')
    if (xdir/'X90').is_socket():break
   time.sleep(.25)
  else:raise RuntimeError('Xvnc not ready')
  wm=start(['openbox','--sm-disable']);term=start(['xterm','-title','E850 remote acceptance','-e','/bin/sleep','120']);pause(mon,1.5);need(wm.poll() is None and term.poll() is None,'GUI process exited');return clean
 except BaseException:clean();raise

state();mon=Monitor();r={'status':'STOP','association':'NOT_RUN','ssh':'NOT_RUN','vnc':'NOT_RUN'};cleanup=None;wpa_started=False;net_started=False;p1=p2=None;wpaunit=STAGE.name+'-wpa';sshunit=STAGE.name+'-sshd';secretfile=STAGE/'secret.json'
try:
 mon.drain();need(ident(log)[0]>=PREFIX_ID[0] and hashlib.sha256(log.read_bytes()[:PREFIX_ID[0]]).hexdigest()==PREFIX_ID[1],'Current log prefix differs')
 for p,v in STAGED.items():need(P(p).resolve(strict=True)==P(p) and ident(p)==v,'Staged profile changed '+p)
 for f in BOOT_FILES:need(ident(f['target_path'])==[f['bytes'],f['sha256']],'Boot file changed')
 for p in ('/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'):need(not os.path.lexists(p),'Unexpected residual authorization')
 backup();need(ident(STAGE/'boot1-env.bin')==ENV,'Environment changed');check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM role changed');no_package_tasks(mon)
 need(all(live(n) for n in WLAN_ORDER) and not live('scsc_bt'),'Wireless module state changed')
 for n in WLAN_ORDER:module_path(n)
 files=firmware_package();lib=P('/lib').resolve(strict=True);plan=firmware_plan(P('/vendor/etc/wifi'),lib/'etc/wifi',lib,files);need(not plan[1] and plan[2],'Firmware identity differs')
 pan=P('/proc/driver/mxman_ctrl0/mx_panic');st=pan.lstat();need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==0,'Panic control metadata differs')
 no_auto_connect();need('Not connected.' in current_link() and int(read('/sys/class/net/wlan0/flags'),16)&1,'Expected up/not-connected wlan0')
 need(not json.loads(short(['ip','-j','-4','addr','show','dev','wlan0']))[0].get('addr_info'),'Existing IP on wlan0')
 need(secretfile.is_file() and not secretfile.is_symlink() and stat.S_IMODE(secretfile.stat().st_mode)==0o600,'Private input absent');s=json.loads(secretfile.read_text());secretfile.unlink()
 need(re.fullmatch(r'(?:[0-9a-f]{2}){1,32}',s['ssid']) and re.fullmatch(r'[0-9a-f]{64}',s['psk']) and s['freq'] in range(2412,2463,5),'Input format differs');policy(s['freq']);p1,p2=netd_paths();other_net=nonwlan_net()
 wait_arm(mon);guard(mon);no_auto_connect();no_package_tasks(mon);policy(s['freq']);need('Not connected.' in current_link(),'Association state changed')
 ctrl=STAGE/'wpa';ctrl.mkdir(mode=0o700);conf=STAGE/'wpa.conf';exclusive(conf,('ctrl_interface='+str(ctrl)+'\nupdate_config=0\nnetwork={\nssid='+s['ssid']+'\npsk='+s['psk']+'\nkey_mgmt=WPA-PSK\nproto=RSN\npairwise=CCMP\ngroup=CCMP\nscan_freq='+str(s['freq'])+'\nfreq_list='+str(s['freq'])+'\n}\n').encode());s.pop('psk');s.pop('ssid')
 cmd(mon,['systemd-run','--unit='+wpaunit,'--no-block','--property=StandardOutput=null','--property=StandardError=null','/usr/sbin/wpa_supplicant','-i','wlan0','-D','nl80211','-c',str(conf)],15,report=False);wpa_started=True
 end=time.monotonic()+35
 while time.monotonic()<end:
  guard(mon);a=read_status(ctrl)
  if a.get('wpa_state')=='COMPLETED':need(a.get('freq')==str(s['freq']),'Associated frequency differs');break
  time.sleep(.5)
 else:raise RuntimeError('WPA2 association not completed; preserve temporary state; no retry')
 r['association']='PASS';r['frequency_MHz']=s['freq'];filejson('association.json',r)
 exclusive(p1,b'[Match]\nName=wlan0\n[Network]\nDHCP=ipv4\nLinkLocalAddressing=no\nIPv6AcceptRA=no\n[DHCPv4]\nUseDNS=no\nUseRoutes=no\nUseNTP=no\nUseHostname=no\nSendHostname=no\n',0o644);exclusive(p2,b'[Match]\nName=*\n[Link]\nUnmanaged=yes\n',0o644)
 cmd(mon,['systemctl','start','systemd-networkd'],20,report=False);net_started=True;end=time.monotonic()+30
 while time.monotonic()<end:
  guard(mon);info=json.loads(short(['ip','-j','-4','addr','show','dev','wlan0']))[0].get('addr_info',[]);a=[x for x in info if x.get('scope')=='global' and x.get('dynamic')]
  if a:need(len(a)==1,'Ambiguous DHCP address');break
  time.sleep(.5)
 else:raise RuntimeError('DHCP IPv4 not established; no retry')
 ip=ipaddress.IPv4Interface(a[0]['local']+'/'+str(a[0]['prefixlen']));r.update(ipv4=str(ip.ip),prefixlen=ip.network.prefixlen,dhcp='PASS',status='WLAN_DHCP_PASS');need(not ip.ip.is_loopback and not ip.ip.is_link_local and not ip.ip.is_unspecified,'Unexpected leased IP');need(read_status(ctrl).get('wpa_state')=='COMPLETED','Association lost');need(nonwlan_net()==other_net,'Non-WLAN network state changed');need(not any(x.get('dst')=='default' and x.get('dev')=='wlan0' for x in json.loads(short(['ip','-j','-4','route','show','table','main']))),'Unexpected WLAN default route')
 filejson('dhcp-result.json',r)
 # Optional key-only access; no root login, no account or password changes.
 user=s['user'];peers=[p for p in s['pc'] if ipaddress.IPv4Address(p) in ip.network and p!=str(ip.ip)]
 try:
  if user and len(set(peers))==1:
   u=pwd.getpwnam(user);need(u.pw_uid>=1000 and u.pw_uid<60000 and u.pw_shell in ('/bin/bash','/bin/sh','/usr/bin/bash','/usr/bin/sh'),'Nonroot login account not established');need(re.fullmatch(r'[a-z_][a-z0-9_-]{0,31}',user) and re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/=]+',s['key']),'Public key format')
   peer=peers[0];keydir=P('/run/'+STAGE.name+'-sshkey');keydir.mkdir(mode=0o755);os.chmod(keydir,0o755);keypath=keydir/'authorized_keys';exclusive(keypath,('restrict,port-forwarding,pty '+s['key']+'\n').encode(),0o644);os.chmod(keypath,0o644)
   hostkey=P('/etc/ssh/ssh_host_ed25519_key');need(hostkey.is_file() and not hostkey.is_symlink() and hostkey.stat().st_uid==0 and stat.S_IMODE(hostkey.stat().st_mode)&0o077==0,'Existing SSH host key unsafe/absent');hostpub=short(['ssh-keygen','-y','-f',str(hostkey)]).strip();need(re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/=]+(?: [^\n]*)?',hostpub),'Host public key format')
   runssh=P('/run/sshd');runssh.mkdir(mode=0o755,exist_ok=True);st=runssh.lstat();need(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)&0o022==0,'SSH runtime directory unsafe');need(not short(['ss','-H','-ltn','sport = :2222']).strip(),'SSH test port already in use');cfg=STAGE/'sshd.conf';exclusive(cfg,ssh_config(user,peer,str(ip.ip),keypath,2222).encode());cmd(mon,['/usr/sbin/sshd','-t','-f',str(cfg)],10,report=False)
   cmd(mon,['systemd-run','--unit='+sshunit,'--no-block','--property=RuntimeMaxSec=1800','--property=StandardOutput=null','--property=StandardError=null','/usr/sbin/sshd','-D','-e','-f',str(cfg)],15,report=False);pause(mon,.8)
   need(short(['systemctl','is-active',sshunit]).strip()=='active','Temporary SSH daemon failed');r.update(ssh='READY_KEY_ONLY',peer=peer,ssh_user=user,ssh_port=2222,hostkey=' '.join(hostpub.split()[:2]))
   try:cleanup=gui_start(mon,u,s['vnc']);r['vnc']='READY_LOOPBACK'
   except Exception as ex:r['vnc']='HOLD';r['vnc_error']=str(ex)[:250]
  else:r.update(ssh='HOLD_NO_UNIQUE_PC_OR_LOGIN_ACCOUNT',vnc='NOT_RUN')
 except Exception as ex:
  guard(mon);state();env_after();r.update(ssh='HOLD_SETUP',ssh_error=str(ex)[:220],vnc='NOT_RUN')
 guard(mon);state();env_after();filejson('remote-ready.json',r);print('REMOTE_READY',flush=True)
 end=time.monotonic()+100
 while not (STAGE/'pc-done').is_file() and time.monotonic()<end:guard(mon);time.sleep(.5)
 guard(mon);r['pc_window_finished']=(STAGE/'pc-done').is_file();r['status']='WLAN_DHCP_PASS_TEMPORARY';filejson('network-result.json',r)
finally:
 try:
  if cleanup is not None:cleanup()
  if r.get('dhcp')!='PASS' and (wpa_started or net_started):
   # Only known, owned temporary userspace services; never proceed on a kernel/thermal fault.
   guard(mon)
   if net_started:cmd(mon,['systemctl','stop','systemd-networkd'],20,report=False)
   for p in (p1,p2):
    if p is not None and p.is_file() and not p.is_symlink():p.unlink()
   if wpa_started:cmd(mon,['systemctl','stop',wpaunit],20,report=False)
   conf=STAGE/'wpa.conf'
   if conf.is_file() and not conf.is_symlink():conf.unlink()
  guard(mon);state();env_after();guard(mon)
 finally:
  if secretfile.is_file() and not secretfile.is_symlink():secretfile.unlink()
  if not (STAGE/'network-result.json').exists():filejson('network-result.json',r)
  mon.close()
'''

def target_source(files):
    values={'OLD':'/run/'+LAST,'BASE':BASE,'BASE_SHA':BASE_SHA,'SRC':SRC,'FILES':files,'GOOD':GOOD,'NEW_PREFIX':PREFIX,'ENV':ENV}
    s=''.join(k+'='+repr(v)+'\n' for k,v in values.items())+TARGET;compile(s,'remote worker','exec');return s.encode()

def stage_small(q,stage,src):
    packed=gzip.compress(src,mtime=0);path=stage+'/worker.gz';need('STAGE_CREATED' in q('umask 077; mkdir '+stage+' && echo STAGE_CREATED',30).splitlines(),'Stage creation failed')
    for off in range(0,len(packed),1300):
        data=packed[off:off+1300];code="import sys,hashlib,base64;from pathlib import Path;p=Path(sys.argv[1]);o=int(sys.argv[2]);b=base64.b64decode(sys.argv[3],validate=True);assert hashlib.sha256(b).hexdigest()==sys.argv[4] and not p.is_symlink();f=p.open('xb' if o==0 else 'ab');assert f.tell()==o;f.write(b);f.close();print('CHUNK_OK '+str(o+len(b)))"
        c='python3 -I -c '+shlex.quote(code)+' '+shlex.join([path,str(off),base64.b64encode(data).decode(),sha(data)]);need(len(c.encode())<3500,'Chunk command length');need('CHUNK_OK '+str(off+len(data)) in q(c,30).splitlines(),'Chunk unverified')
    code="import sys,gzip,hashlib;from pathlib import Path;p=Path(sys.argv[1]);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==sys.argv[2];s=gzip.decompress(b);assert hashlib.sha256(s).hexdigest()==sys.argv[3];compile(s,'worker','exec');(p.parent/'network-worker.py').open('xb').write(s);print('WORKER_OK')"
    c='python3 -I -c '+shlex.quote(code)+' '+shlex.join([path,sha(packed),sha(src)]);need('WORKER_OK' in q(c,30).splitlines(),'Target worker not verified')

def read_json(q,path,mark,wait=45):
    s=q('if test -f '+path+'; then printf "'+mark+' "; python3 -I -c '+shlex.quote('import json,sys;print(json.dumps(json.load(open(sys.argv[1])),separators=(",",":")))')+' '+path+'; else echo ABSENT; fi',wait);rows=[x[len(mark)+1:] for x in s.splitlines() if x.startswith(mark+' ')];need(len(rows)<=1,'Duplicate result');return json.loads(rows[0]) if rows else None

def pc_addresses():
    r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',"Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.AddressState -eq 'Preferred' } | ForEach-Object { $_.IPAddress }"],capture_output=True,text=True,timeout=15);v=set()
    for l in r.stdout.splitlines():
        try:a=ipaddress.IPv4Address(l.strip())
        except ValueError:continue
        if not a.is_loopback and not a.is_link_local:v.add(str(a))
    return sorted(v)

def recv_exact(f,n):
    b=f.read(n);need(len(b)==n,'Short RFB message');return b

def vnc_auth_test(ssh,secret):
    # RFB 3.8 authentication and a raw 32x32 framebuffer update through SSH.
    p=subprocess.Popen(ssh[:-1]+['-W','127.0.0.1:15990',ssh[-1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    import select
    def rd(n):
        b=b'';end=time.monotonic()+12
        while len(b)<n:
            need(time.monotonic()<end,'RFB read timeout');need(select.select([p.stdout],[],[],max(.01,end-time.monotonic()))[0],'RFB timeout');x=os.read(p.stdout.fileno(),n-len(b));need(x,'RFB disconnected');b+=x
        return b
    def wr(b):p.stdin.write(b);p.stdin.flush()
    try:
        need(rd(12)==b'RFB 003.008\n','RFB version differs');wr(b'RFB 003.008\n');n=rd(1)[0];need(0<n<=16 and 2 in rd(n),'VncAuth unavailable');wr(b'\x02');challenge=rd(16)
        k=bytes(int(f'{x:08b}'[::-1],2) for x in secret.encode());r=subprocess.run(['openssl','enc','-des-ecb','-provider','legacy','-provider','default','-K',k.hex(),'-nopad','-nosalt'],input=challenge,capture_output=True,timeout=8);need(r.returncode==0 and len(r.stdout)==16,'Host DES unavailable');wr(r.stdout);need(rd(4)==b'\0'*4,'VNC authentication failed');wr(b'\x01');w,h=struct.unpack('>HH',rd(4));pf=rd(16);n=struct.unpack('>I',rd(4))[0];need(n<=4096 and w==800 and h==600,'RFB display extent');rd(n)
        wr(b'\x00\x00\x00\x00'+struct.pack('>BBBBHHHBBB3x',32,24,0,1,255,255,255,16,8,0));wr(struct.pack('>BBHi',2,0,1,0));wr(struct.pack('>BBHHHH',3,0,0,0,32,32));head=rd(4);need(head[0]==0,'Unexpected framebuffer message');rects=struct.unpack('>H',head[2:])[0];need(1<=rects<=32,'Framebuffer rect count');pixels=b''
        for _ in range(rects):
            x,y,rw,rh,enc=struct.unpack('>HHHHi',rd(12));need(enc==0 and 0<rw<=800 and 0<rh<=600 and x+rw<=800 and y+rh<=600,'Unexpected framebuffer encoding');pixels+=rd(rw*rh*4);need(len(pixels)<=800*600*4,'Frame bound')
        need(pixels,'Empty framebuffer');return {'status':'PASS_AUTH_AND_FRAMEBUFFER','geometry':[w,h],'bytes':len(pixels),'sha256':sha(pixels)}
    finally:
        p.terminate()
        try:p.wait(timeout=3)
        except subprocess.TimeoutExpired:p.kill();p.wait()

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL --run');start=time.monotonic();out=P/('e850-remote-platform-test-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();r={'status':'STOP','phase_seconds':{}};rc=1
    def phase(n):r['phase_seconds'][n]=round(time.monotonic()-start,2);print(n,flush=True)
    with (out/'session.raw.log').open('xb') as log:
        try:
            fs=evidence(P);p=P/PREV;need(sha(p.read_bytes())==PREV_SHA,'Previous host helper differs');old=types.ModuleType('prev');old.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),old.__dict__);h0=old.load(P/old.HELPER,old.HELPER_SHA);dep=h0.load(P/h0.DEP,h0.DEP_SHA);gui=dep.load(P,dep.GUI,dep.GUI_SHA);v=gui.load(P,gui.HELPER,gui.HELPER_SHA);m0=gui.load(P,v.HELPER,v.HELPER_SHA);net=m0.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r0,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z;base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
            a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda c,t=45:m.query(a,c,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed');phase('NATIVE_PASS')
            text=q("getent passwd | awk -F: '$3>=1000 && $3<60000 && $7 ~ /\\/(bash|sh)$/ {print \"LOGIN_USER \" $1}'",30);users=re.findall(r'(?m)^LOGIN_USER ([a-z_][a-z0-9_-]{0,31})\s*$',text);users=list(dict.fromkeys(users));user=users[0] if len(users)==1 else ''
            if user:print('Existing non-root SSH account:',user,flush=True)
            else:print('No unique existing non-root account; WLAN will still be tested, SSH/VNC skipped.',flush=True)
            need(ov.confirm('CONNECT-PLATFORM','Authorize only a visible lab-authorized WPA2-PSK 2.4 GHz AP, channel 1-11, 20 MHz, with PC on same subnet; no country override. Confirm actual AP permission, DC/ACM/FTDI, cooling, recovery, HDMI unplugged and Minicom closed. Temporary networkd, restricted key-only nonroot SSH and loopback VNC only, no permanent setup.'),'Approval absent')
            ssid=input('Authorized WPA2 SSID: ');channel=int(input('AP channel (1-11): '));password=getpass.getpass('WPA2 passphrase (not echoed): ');secret=secrets.token_hex(4);keydir=None;key='';pc=pc_addresses()
            if user:
                need(shutil.which('ssh') and shutil.which('ssh-keygen'),'WSL SSH client unavailable');keydir=Path(tempfile.mkdtemp(prefix='.e850-remote-key-',dir=Path.home()));subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(keydir/'id')],check=True,capture_output=True,timeout=15);key=' '.join((keydir/'id.pub').read_text().split()[:2])
            data=config_data(ssid,password,channel,user,pc,key,secret);del password,ssid;stage='/run/'+out.name;unit=out.name+'.service';src=target_source(fs);stage_small(q,stage,src);phase('WORKER_STAGED');secret_transfer(a,e,stage,data);data.clear();phase('PRIVATE_INPUT_RECEIVED')
            txt=q('systemd-run --unit='+unit+' --no-block --property=Type=oneshot --property=RemainAfterExit=yes --property=TimeoutStartSec=infinity --property=StandardOutput=append:'+stage+'/worker.log --property=StandardError=inherit /usr/bin/python3 -I '+stage+'/network-worker.py; r=$?; echo NETWORK_LAUNCH_RC=$r',45);need(re.findall(r'(?m)^NETWORK_LAUNCH_RC=(\d+)\s*$',txt)==['0'],'Worker launch failed')
            txt=q(f'for i in $(seq 1 45); do if test -f {stage}/ready; then cat {stage}/ready; break; elif systemctl is-failed --quiet {unit}; then echo PRE_READY_FAILED; break; fi; sleep 1; done',60);need(txt.splitlines().count('NETWORK_READY')==1,'Worker not ready');net.arm(q,stage);phase('ARMED')
            try:
                end=time.monotonic()+115;ready=None
                while time.monotonic()<end:
                    ready=read_json(q,stage+'/remote-ready.json','REMOTE_JSON',25)
                    if ready:break
                    st=off.status(q('systemctl show '+unit+' -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30));r['unit']=st
                    if off.terminal(st):break
                    time.sleep(2)
                need(ready is not None,'Remote setup not completed');r['network']=ready;addr=str(ipaddress.IPv4Address(ready['ipv4']));phase('WLAN_DHCP_PASS');print('Board IPv4:',addr,flush=True)
                if shutil.which('ping'):
                    ping=subprocess.run(['ping','-c','2','-W','2',addr],capture_output=True,timeout=8);r['pc_ping']='PASS' if ping.returncode==0 else 'NO_REPLY'
                if ready['ssh']=='READY_KEY_ONLY':
                    need(user==ready['ssh_user'] and ready['peer'] in pc and keydir is not None and re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/=]+',ready['hostkey']),'SSH endpoint identity differs');known=keydir/'known_hosts';known.write_text('['+addr+']:2222 '+ready['hostkey']+'\n');os.chmod(known,0o600)
                    ssh=['ssh','-F','/dev/null','-p','2222','-i',str(keydir/'id'),'-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','ConnectTimeout=5','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(known),user+'@'+addr]
                    t0=subprocess.run(ssh+['id -u; cat /proc/sys/kernel/random/boot_id'],capture_output=True,text=True,timeout=12);rows=t0.stdout.splitlines();ok=t0.returncode==0 and len(rows)==2 and rows[0].isdigit() and 1000<=int(rows[0])<60000 and rows[1]==BOOT;r['pc_ssh']='PASS_NONROOT_KEY' if ok else 'HOLD_AUTH_OR_REACHABILITY';print('PC SSH:',r['pc_ssh'],flush=True)
                    if ok and ready.get('vnc')=='READY_LOOPBACK' and shutil.which('openssl'):
                        # SSH options (including -W) must be before destination.
                        try:r['pc_vnc']=vnc_auth_test(ssh,secret)
                        except Exception as ex:r['pc_vnc']={'status':'HOLD','error':str(ex)[:220]}
                    r['key_path']=str(keydir)
                    if ok:print('For temporary SSH: '+shlex.join(ssh),flush=True)
                r['status']='WLAN_DHCP_PASS';rc=0
            finally:
                try:q('umask 077; (set -C; printf "PC_DONE\\n" > '+stage+'/pc-done)',20)
                except Exception:pass
                try:
                    end=time.monotonic()+30
                    while True:
                        st=off.status(q('systemctl show '+unit+' -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30));r['unit']=st
                        if off.terminal(st) or time.monotonic()>end:break
                        time.sleep(2)
                    collect=h0.COLLECT;txt=q(e.cmd(collect,stage,str(PREFIX[0]),PREFIX[1]),40);rows=[s[len('REFERENCE_RESULT '):] for s in txt.splitlines() if s.startswith('REFERENCE_RESULT ')];need(len(rows)==1,'Compact result absent');r['target']=json.loads(rows[0]);d=r['target']['files'].get('delta.kmsg',[0]);
                    if d[0]>0 and d[0]<=2*1024*1024:promote.read_file(e,q,stage+'/delta.kmsg',out/'delta.kmsg',*d)
                    need(r.get('unit')==GOOD and r['target'].get('prefix_ok') and r['target']['files'].get('boot1-env.bin')==ENV,'Final safety/cleanup acceptance not established')
                except Exception as ex:r['collect_error']=str(ex);r['status']='HOLD_FINAL_EVIDENCE';rc=1
        except (Exception,KeyboardInterrupt) as ex:r['error']=str(ex);print('STOP:',ex,'; preserve state; no retry/reset',flush=True);rc=1
    r['total_seconds']=round(time.monotonic()-start,2);(out/'summary.json').write_text(json.dumps(r,indent=2)+'\n');dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for n in ('summary.json','delta.kmsg'):
            if (out/n).is_file():z.write(out/n,n)
    print('UPLOAD:',dst,'; do not upload private key or credentials',flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

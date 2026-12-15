#!/usr/bin/env python3
"""One-shot WLAN profile/module persistence via USB ACM. No activation or reboot."""
import base64, gzip, getpass, hashlib, json, os, re, secrets, subprocess, sys, warnings, zipfile
from pathlib import Path
from datetime import datetime
TARGET = r'''
import base64, hashlib, json, os, re, stat, subprocess, sys, termios, tty, select, time
from pathlib import Path as P
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'
UNIT='e850-wifi.service'
SRC=P('/run/e850-reference-wlan-runtime-20261214-224030-b60879-rx/debs')
ROOT=P('/lib/modules')/REL
DATA={
'scsc_mx':('kernel/drivers/misc/samsung/scsc/scsc_mx.ko','1f81cdcc97f06487d1a8c2bbe6cc9170abe8de7d5542b024775c7ab84b3f58bf','0a77e3c9fc1374c9be53493fbac85049a714cf06fb70c6b3e641e30f4c8bf966',442072),
'scsc_wlan':('kernel/drivers/net/wireless/scsc/scsc_wlan.ko','044f43ddcc23366a5e96df9b52da8209ecebae2012a9f0ff2885732d3220b9dc','04109247d72cbf349e008d25db117adf95e1229e32c9087f72348efcd5dd2ea9',1913048)}
DEST=ROOT/'updates/e850-wifi'; CONF=P('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf'); NET=P('/etc/systemd/network/20-wlan0.network')
DHCP=b'[Match]\nName=wlan0\n[Network]\nDHCP=ipv4\nLinkLocalAddressing=no\nIPv6AcceptRA=no\n[DHCPv4]\nUseDNS=no\nUseRoutes=no\nUseNTP=no\nUseHostname=no\nSendHostname=no\n'

def need(v,m):
 if not v:raise RuntimeError(m)
def read(p):return P(p).read_text().strip()
def sha(p):
 need(p.is_file() and not p.is_symlink() and p.stat().st_uid==0,'Unsafe input file');return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*a):
 r=subprocess.run(a,capture_output=True,text=True,timeout=12);need(r.returncode==0,'Command failed '+a[0]);return r.stdout.strip()
def safe_dir(p):
 if p.exists():
  s=p.lstat();need(stat.S_ISDIR(s.st_mode) and s.st_uid==0 and not(s.st_mode&0o022),'Unsafe directory '+str(p))
 else:
  safe_dir(p.parent);p.mkdir(mode=0o755)
def paths():
 need(not any(os.path.lexists(x) for x in (DEST,CONF,NET)),'Destination already exists; no overwrite')
 for p in (CONF.parent,NET.parent,DEST.parent):
  q=p
  while not q.exists():q=q.parent
  need(q.resolve(strict=True).stat().st_uid==0 and not(q.resolve(strict=True).stat().st_mode&0o022),'Unsafe destination parent')
def preflight():
 need(os.geteuid()==0 and os.uname().release==REL and read('/proc/sys/kernel/random/boot_id')==BOOT,'Board identity changed')
 need(any(x[:3]==['/dev/mmcblk0p24','/','ext4'] and 'rw' in x[3].split(',') for x in map(str.split,open('/proc/mounts'))),'Persistent root not established')
 u=dict(x.split('=',1) for x in run('systemctl','show',UNIT,'-p','LoadState','-p','ActiveState','-p','UnitFileState','-p','FragmentPath','-p','DropInPaths').splitlines())
 need(u=={'LoadState':'loaded','ActiveState':'inactive','UnitFileState':'disabled','FragmentPath':'/etc/systemd/system/e850-wifi.service','DropInPaths':''},'Existing WLAN service state changed')
 need(sha(P('/usr/local/bin/e850-wifi.sh'))=='aab10047d7af6b87823b764b6b78ed43b51ec60af35e8a395f5b3017d421d392','Existing startup script changed')
 for n,(rel,old,new,size) in DATA.items():
  p=ROOT/rel;q=SRC/(n+'.ko');need(sha(p)==old and sha(q)==new and q.stat().st_size==size,'Module identity differs '+n)
  for k in ('name','vermagic','depends'):need(run('modinfo','-F',k,str(p))==run('modinfo','-F',k,str(q)),'Module metadata differs '+n)
 need(P('/vendor/etc/wifi').is_dir() and P('/lib/etc/wifi').resolve(strict=True)==P('/vendor/etc/wifi'),'Firmware path differs')
 ca=P('/etc/ssl/certs/ca-certificates.crt');need(ca.is_file() and ca.stat().st_uid==0 and not(ca.stat().st_mode&0o022),'CA bundle unavailable')
 paths();need(os.statvfs('/').f_bavail*os.statvfs('/').f_frsize>=32*1024*1024,'Insufficient storage')
def write_new(p,b,mode,created):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode);created.append(p)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode and p.stat().st_uid==0,'File readback failed '+p.name)
def private_input():
 need(os.isatty(0) and os.ttyname(0)=='/dev/ttyGS0','Wrong private terminal');old=termios.tcgetattr(0)
 try:
  tty.setraw(0);os.write(1,b'\r\nWIFI_SECRET_READY\r\n');buf=b'';end=time.monotonic()+30
  while b'\n' not in buf:
   need(time.monotonic()<end and len(buf)<4096,'Private receipt timeout')
   if select.select([0],[],[],.25)[0]:buf+=os.read(0,4096)
  need(buf.count(b'\n')==1 and buf.endswith(b'\n'),'Private receipt format');s=json.loads(base64.b64decode(buf[:-1],validate=True))
 finally:termios.tcsetattr(0,termios.TCSANOW,old)
 need(set(s)=={'identity','password'},'Credential schema')
 for k in s:
  need(isinstance(s[k],str) and re.fullmatch(r'(?:[0-9a-f]{2}){1,128}',s[k]),'Credential format')
  need(all(ord(c)>=32 and ord(c)!=127 for c in bytes.fromhex(s[k]).decode('utf-8')),'Credential control character')
 return s

def profile(s):
 return ('ctrl_interface=/run/wpa_supplicant\nupdate_config=0\nnetwork={\nssid=596f6e736569\nkey_mgmt=WPA-EAP\nproto=RSN\npairwise=CCMP\ngroup=CCMP\neap=TTLS\nphase2="auth=PAP"\nca_cert="/etc/ssl/certs/ca-certificates.crt"\ndomain_suffix_match="yonsei.ac.kr"\nanonymous_identity="anonymous"\nidentity='+s['identity']+'\npassword='+s['password']+'\nscan_freq=2412\nfreq_list=2412\n}\n').encode()
def save():
 preflight();s=private_input();b=profile(s);s.clear();preflight();created=[];made=False
 try:
  safe_dir(DEST.parent);DEST.mkdir(mode=0o755);made=True
  for n,(_,_,h,_) in DATA.items():
   p=DEST/(n+'.ko');write_new(p,(SRC/(n+'.ko')).read_bytes(),0o644,created);need(sha(p)==h,'Copied module differs')
  safe_dir(CONF.parent);safe_dir(NET.parent)
  # No depmod, service enable, daemon reload or network restart. Preserve current kernel selection.
  write_new(NET,DHCP,0o644,created)
  write_new(CONF,b,0o600,created)
  for p in (DEST,CONF.parent,NET.parent):
   fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
 except BaseException:
  # Only unlink files exclusively created by this transaction. Do not touch existing paths.
  for p in reversed(created):
   if p.is_file() and not p.is_symlink():p.unlink()
  if made:DEST.rmdir()
  raise
 finally:del b
 print('WIFI_RESULT '+json.dumps({'status':'PROFILE_AND_MODULES_SAVED','profile_mode':'0600','modules':2,'dhcp_saved':True,'boot_service':'DISABLED_UNCHANGED','module_index':'UNCHANGED','reconnect':'NOT_RUN'}),flush=True)
try:
 if sys.argv[1:]==['--check']:preflight();print('WIFI_PREFLIGHT_PASS',flush=True)
 elif sys.argv[1:]==['--save']:save()
 else:raise RuntimeError('Invalid invocation')
except Exception as e:
 # All exceptions from private parsing/writes may be sensitive. Print only explicitly authored guard labels.
 msg=str(e) if type(e) is RuntimeError else type(e).__name__;print('WIFI_STOP '+msg[:180],flush=True);sys.exit(1)
'''
# Direct, bounded ACM serial transport. Each command line fits canonical input.
PS = r'''
$ErrorActionPreference='Stop'; $d=@(Get-PnpDevice -PresentOnly -Class Ports | Where-Object {$_.InstanceId -match 'VID_1D6B&PID_0104'}); if($d.Count -ne 1 -or $d[0].FriendlyName -notmatch '\((COM\d+)\)'){throw 'ACM port not found'}; $p=[System.IO.Ports.SerialPort]::new($Matches[1],115200);$p.DtrEnable=$true
function Receive($pattern,$seconds){$s='';$end=[DateTime]::UtcNow.AddSeconds($seconds);while([DateTime]::UtcNow -lt $end){$s+=$p.ReadExisting();if($s.Length -gt 30000){throw 'Output bound'};if($s -match $pattern){return $s};Start-Sleep -Milliseconds 80};throw 'Target acknowledgement timeout'}
function Send($cmd,$pattern,$seconds){$p.Write($cmd+"`r");return (Receive $pattern $seconds)}
try{$p.Open();$p.DiscardInBuffer(); $plan=([Console]::ReadLine() | ConvertFrom-Json);foreach($cmd in $plan.commands){$s=Send $cmd '(?m)^WIFI_STEP_OK\r?$|^WIFI_STEP_FAIL\r?$' 12;if($s -notmatch '(?m)^WIFI_STEP_OK\r?$'){throw 'Target staging failed'}};if($plan.mode -eq 'check'){$s=Send $plan.run '(?m)^WIFI_PREFLIGHT_PASS\r?$|^WIFI_STOP [^\r\n]+\r?$' 40; [Console]::WriteLine(($s -split "`n" | Where-Object {$_ -match '^WIFI_(PREFLIGHT_PASS|STOP )'} | Select-Object -Last 1))}else{$s=Send $plan.run '(?m)^WIFI_SECRET_READY\r?$|^WIFI_STOP [^\r\n]+\r?$' 40;if($s -notmatch '(?m)^WIFI_SECRET_READY\r?$'){[Console]::WriteLine(($s -split "`n" | Where-Object {$_ -match '^WIFI_STOP '} | Select-Object -Last 1));exit 1};$v=[Console]::ReadLine();$p.Write($v+"`n");$s=Receive '(?m)^WIFI_RESULT [^\r\n]+\r?$|^WIFI_STOP [^\r\n]+\r?$' 60;[Console]::WriteLine(($s -split "`n" | Where-Object {$_ -match '^WIFI_(RESULT |STOP )'} | Select-Object -Last 1))}}finally{if($p.IsOpen){$p.Close()}}
'''
def invoke(plan,secret=None):
    cmd=['powershell.exe','-NoLogo','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(PS.encode('utf-16-le')).decode()]
    payload=json.dumps(plan).encode()+b'\n'+(secret or b'')
    p=subprocess.run(cmd,input=payload,capture_output=True,timeout=140)
    # Never copy raw serial output or PowerShell exceptions into the archive.
    lines=[x.strip() for x in p.stdout.decode(errors='replace').splitlines() if x.startswith(('WIFI_PREFLIGHT_PASS','WIFI_STOP ','WIFI_RESULT '))]
    if not lines:raise RuntimeError('ACM acknowledgement missing; no retry')
    return lines[-1]
def main():
    assert sys.argv[1:]==['--run']
    if os.geteuid()==0:raise RuntimeError('Run as normal WSL user')
    name='e850-wifi-provision-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3);stage='/run/'+name
    r={'status':'STOP','boot_activation':'NOT_RUN'}
    try:
        packed=base64.b64encode(gzip.compress(TARGET.encode(),mtime=0)).decode();chunks=[packed[i:i+640] for i in range(0,len(packed),640)]
        commands=[f'umask 077; mkdir {stage} && echo WIFI_STEP_OK || echo WIFI_STEP_FAIL']
        commands += [f"printf %s '{c}' >> {stage}/src.b64 && echo WIFI_STEP_OK || echo WIFI_STEP_FAIL" for c in chunks]
        digest=hashlib.sha256(TARGET.encode()).hexdigest()
        commands += [f"base64 -d {stage}/src.b64 | gzip -d > {stage}/provision.py; test \"$(sha256sum {stage}/provision.py | cut -d\' \' -f1)\" = {digest} && echo WIFI_STEP_OK || echo WIFI_STEP_FAIL"]
        if max(map(len,commands))>1000:raise RuntimeError('Serial command bound')
        line=invoke({'commands':commands,'mode':'check','run':f'python3 -I {stage}/provision.py --check'});print(line,flush=True);r['preflight']=line
        if line!='WIFI_PREFLIGHT_PASS':return r
        if input('Save your own Yonsei account permanently (root-only, not encrypted), verified modules and DHCP files. Type SAVE-YONSEI: ').strip()!='SAVE-YONSEI':return r
        with warnings.catch_warnings():
            warnings.simplefilter('error',getpass.GetPassWarning);s={k:getpass.getpass('Yonsei '+k+' (hidden): ').encode().hex() for k in ('identity','password')}
        if not all(re.fullmatch(r'(?:[0-9a-f]{2}){1,128}',v) for v in s.values()):raise RuntimeError('Credential length')
        payload=base64.b64encode(json.dumps(s).encode())+b'\n';s.clear()
        line=invoke({'commands':[],'mode':'save','run':f'python3 -I {stage}/provision.py --save'},payload);del payload;print(line,flush=True)
        if line.startswith('WIFI_RESULT '):r.update(json.loads(line[12:]))
        else:r['error']=line
    except (Exception,KeyboardInterrupt) as e:r['error']=str(e) if isinstance(e,RuntimeError) else type(e).__name__;print('STOP:',r['error'],flush=True)
    finally:
        p=Path('/mnt/c/Users/Public')/(name+'.zip')
        with zipfile.ZipFile(p,'x',zipfile.ZIP_DEFLATED) as z:z.writestr('summary.json',json.dumps(r,indent=2)+'\n')
        print('RESULT:',p,flush=True)
    return r
if __name__=='__main__': main()

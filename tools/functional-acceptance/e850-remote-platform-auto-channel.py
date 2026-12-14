#!/usr/bin/env python3
"""Resume the pre-association interruption with board-side passive channel discovery."""
import hashlib, json, re, sys, types, zipfile
from pathlib import Path

BASE='e850-remote-platform-test.py'
BASE_SHA='3bde1e45c95876ccf23789f9933b186ca19f17c1025457ff5a1cba73f5e3d24d'
STOP='e850-remote-platform-test-20261214-235301-d2283d.zip'
STOP_SHA='db24783420356ba7e898820530c9e2a8b2d21696ebd78ef60d9d44521866e2e8'
P=Path('/mnt/c/Users/Public')
DISCOVERY=r'''
def decode_iw_ssid(value):
 if '\ufffd' in value:return None
 out=bytearray();i=0
 while i<len(value):
  if value[i]=='\\':
   m=re.match(r'\\x([0-9a-fA-F]{2})',value[i:])
   if not m:return None
   out.append(int(m.group(1),16));i+=4
  else:
   out.extend(value[i].encode('utf-8'));i+=1
 return bytes(out)

def discover_result(text,ssid):
 wanted=bytes.fromhex(ssid);matches=[];eligible=[];blocked=0
 for b in re.split(r'(?m)^BSS (?=[0-9a-fA-F:]{17}\b)',text)[1:]:
  names=re.findall(r'(?m)^\s*SSID: ([^\r\n]*)$',b)
  if len(names)!=1 or decode_iw_ssid(names[0])!=wanted:continue
  fs=re.findall(r'(?m)^\s*freq:\s*(\d+)\s*$',b)
  if len(fs)!=1:blocked+=1;continue
  f=int(fs[0])
  if f not in range(2412,2463,5):continue
  matches.append(f)
  ages=re.findall(r'(?m)^\s*last seen:\s*(\d+) ms ago\s*$',b)
  rsn=re.findall(r'(?m)^\s*RSN:\s*\* Version: 1\s*$',b)
  group=re.findall(r'(?m)^\s*\* Group cipher:\s*(.+)$',b)
  pair=re.findall(r'(?m)^\s*\* Pairwise ciphers:\s*(.+)$',b)
  auth=re.findall(r'(?m)^\s*\* Authentication suites:\s*(.+)$',b)
  secondary=re.findall(r'(?m)^\s*\* secondary channel offset:\s*(.+)$',b)
  # An explicit HT20 indication, or legacy 20 MHz without wider PHY indications.
  wide=bool(re.search(r'(?im)^\s*(?:VHT|HE|EHT) (?:operation|capabilities):',b))
  ht=bool(re.search(r'(?im)^\s*HT (?:operation|capabilities):',b))
  width_ok=not wide and (secondary==['no secondary'] or (not ht and not secondary))
  security_ok=(len(rsn)==1 and group==['CCMP'] and len(pair)==1 and 'CCMP' in pair[0].split() and len(auth)==1 and 'PSK' in auth[0].split())
  if len(ages)==1 and int(ages[0])<=60000 and width_ok and security_ok:eligible.append(f)
  else:blocked+=1
 fs=sorted(set(eligible));allfs=sorted(set(matches))
 selected=fs[0] if len(fs)==1 and blocked==0 and fs==allfs else None
 return {'matching_channels':[(f-2407)//5 for f in allfs],'eligible_channels':[(f-2407)//5 for f in fs],'matching_bss_count':len(matches),'blocked_bss_count':blocked,'selected_frequency_MHz':selected}
'''

def need(v,m):
    if not v:raise RuntimeError(m)

def checked(path,digest):
    need(path.is_file() and not path.is_symlink(),'Missing or unsafe input: '+path.name)
    data=path.read_bytes();need(hashlib.sha256(data).hexdigest()==digest,'Input SHA256 differs: '+path.name);return data

def patch(src):
    def one(a,b):
        nonlocal src
        need(src.count(a)==1,'Original source anchor differs');src=src.replace(a,b,1)
    one("need(1<=channel<=11,'Only world-domain 2.4 GHz channels 1-11');freq=2407+5*channel", "need(channel==0,'Auto-channel sentinel required');freq=0")
    one("AP, channel 1-11, 20 MHz, with PC on same subnet; no country override.","AP, with one passive board scan restricted to channels 1-11; associate only on a uniquely verified current channel and compatible 20 MHz WPA2-PSK/CCMP beacon, with PC on same subnet; no country override.")
    one("channel=int(input('AP channel (1-11): '))","channel=0;print('AP channel: automatic board discovery',flush=True)")
    one("def current_link():",DISCOVERY+"\ndef current_link():")
    one("and s['freq'] in range(2412,2463,5),'Input format differs');policy(s['freq']);p1,p2=netd_paths();other_net=nonwlan_net()", "and s['freq']==0,'Input format differs');other_net=nonwlan_net()")
    one("wait_arm(mon);guard(mon);no_auto_connect();no_package_tasks(mon);policy(s['freq']);need('Not connected.' in current_link(),'Association state changed')", """wait_arm(mon);guard(mon);no_auto_connect();no_package_tasks(mon);need('Not connected.' in current_link(),'Association state changed')
 freqs=list(range(2412,2463,5))
 for freq in freqs:policy(freq);guard(mon)
 rc,scan=cmd(mon,['iw','dev','wlan0','scan','freq']+[str(f) for f in freqs]+['passive'],45,report=False)
 r['discovery']=discover_result(scan,s['ssid']);del scan
 r['discovery']['scan_rc']=rc
 need(r['discovery']['selected_frequency_MHz'] is not None,'No unique verified compatible AP channel; no association')
 s['freq']=r['discovery']['selected_frequency_MHz'];guard(mon);no_auto_connect();policy(s['freq']);need('Not connected.' in current_link() and nonwlan_net()==other_net,'Network changed during discovery');p1,p2=netd_paths()""")
    one("src=target_source(fs);stage_small(q,stage,src)","src=target_source(fs);r['worker_sha256']=sha(src);stage_small(q,stage,src)")
    one("end=time.monotonic()+115;ready=None","end=time.monotonic()+190;ready=None")
    compile(src,'patched remote host','exec');return src

def prepare(root):
    original=checked(root/BASE,BASE_SHA).decode('utf-8')
    checked(root/STOP,STOP_SHA)
    with zipfile.ZipFile(root/STOP) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'Interrupted ZIP differs')
        j=json.loads(z.read('summary.json'));need(j['status']=='STOP' and set(j['phase_seconds'])=={'NATIVE_PASS'} and not j['error'],'Not a pre-association interruption')
    return patch(original)

def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL')
    source=prepare(P)
    mod=types.ModuleType('__main__');mod.__file__=str(P/BASE)
    exec(compile(source,mod.__file__,'exec'),mod.__dict__)

if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; no automatic retry',flush=True);sys.exit(1)

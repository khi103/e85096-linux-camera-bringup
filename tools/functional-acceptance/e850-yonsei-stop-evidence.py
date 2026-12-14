#!/usr/bin/env python3
"""Read-only same-boot diagnosis of the completed Yonsei worker STOP.
No credentials, raw logs in archive, scan, service changes or retry.
"""
import base64,gzip,hashlib,json,re,shlex,sys,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BASE='e850-yonsei-enterprise-test.py';BASE_SHA='07171604c586fcf5829cfef6e487bc469900b07707efbac5760454d01a6ac041'
LAST='e850-yonsei-eap-test-20261215-004054-44065c';LAST_SHA='adce6381e7aad4ebffa324dee533930850af9c253b4740a13a25f88466359fb3'
WORKER='20b304c0a582386a00500c386f5cdfd4ccaf81d14317e0f16fc4d6c77447e6d3'
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403';STAGE='/run/'+LAST
FAIL={'MainPID':'0','Result':'exit-code','ExecMainCode':'1','ExecMainStatus':'1','ActiveState':'failed','SubState':'failed'}
KMSG=[192245,'f8fcc61a11408b8bfb1af51f7692b92a71d44b74bd50ba45c742ea0fa65d2606']
PREFIX=[185820,'4f5312aba6d4d7fed60a93f0677cd08c78b0ca9931666891cec9c415e66ade91']
DELTA=[6425,'a99c784e1038d9f5f8c7429bcec4397b1026c1811517c553e01bb931a4e141eb']
HEADER="import json,sys,os,hashlib\nfrom pathlib import Path\np=Path(sys.argv[1]);assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==sys.argv[2]\nassert p.resolve(strict=True)==p and p.stat().st_uid==0\n"
IDENT="f=p/'network-worker.py';assert f.is_file() and not f.is_symlink() and f.stat().st_uid==0;r={'worker_matches':hashlib.sha256(f.read_bytes()).hexdigest()==sys.argv[3]}"
UNIT=r'''import subprocess,re
props='ActiveState SubState Result ExecMainCode ExecMainStatus MainPID'.split()
a=subprocess.run(['systemctl','show',p.name+sys.argv[3]+'.service']+sum((['-p',x] for x in props),[]),capture_output=True,text=True,timeout=8)
r=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x);assert all(k in props and re.fullmatch('[A-Za-z0-9_-]{0,40}',v) for k,v in r.items())
if sys.argv[3]:r['query_rc']=a.returncode
else:assert a.returncode==0 and set(r)==set(props)
'''
# Only static labels, integer return codes and sequence numbers; never echo log lines.
COMMANDS=r'''import re
f=p/'worker.log';assert f.is_file() and not f.is_symlink() and f.stat().st_uid==0 and f.stat().st_size<=262144
r={'events':[]}
for l in f.read_text(errors='replace').splitlines():
 if l.startswith('EXEC '):
  a=l[5:];k='OTHER'
  if '"scan"' in a and '"wlan0"' in a:k='SCAN'
  if '"systemd-run"' in a and '"/usr/sbin/wpa_supplicant"' in a:k='WPA_LAUNCH'
  if '"systemctl"' in a and '"stop"' in a and p.name+'-wpa' in a:k='WPA_STOP'
  r['events'].append(k)
 elif re.fullmatch(r'COMMAND_RC=-?\d{1,3}',l):r['events'].append(l)
 elif l.startswith('HOLD: '):r['events'].append('HOLD')
r['events']=r['events'][-24:]
'''
HOLDS=r'''import re
f=p/'worker.log';assert f.is_file() and not f.is_symlink() and f.stat().st_uid==0 and f.stat().st_size<=262144
r={'reasons':[],'kernel_seq':[]}
for l in f.read_text(errors='replace').splitlines():
 if not l.startswith('HOLD: '):continue
 m=re.match(r'HOLD: Kernel fault seq=(\d+)',l)
 if m:r['kernel_seq'].append(int(m[1]));r['reasons'].append('KERNEL_FAULT');continue
 v=next((x for x in sys.argv[3].split('|') if l[6:].startswith(x)),None);r['reasons'].append(v or 'UNCLASSIFIED_HOLD')
r={k:v[-12:] for k,v in r.items()}
'''
HOLD_GROUPS=(('command deadline exceeded','Kmsg drain timeout','Bad live record','Kmsg gap/duplicate','Archived/live overlap differs','Prior endpoint absent'),('Kmsg bound','Prior endpoint/boot/taint differs','New CSI/storage fault','Thermal mode differs','Missing thermal zone','Temperature safety STOP'))
# All kernel probes bind the complete previous snapshot before classifying its delta.
KERNEL=r'''import re
f=p/'kernel.kmsg';assert f.is_file() and not f.is_symlink() and f.stat().st_size==192245
b=f.read_bytes();assert hashlib.sha256(b).hexdigest()==sys.argv[3]
r={'verified':True,'records':0,'hits':{}}
for l in b[185820:].splitlines():
 m=re.match(rb'\d+,(\d+),\d+,[^;]+;(.*)',l)
 if not m:continue
 r['records']+=1
 for k,pat in json.loads(sys.argv[4]):
  if re.search(pat.encode(),m[2],re.I):
   h=r['hits'].setdefault(k,[0,int(m[1]),0]);h[0]+=1;h[2]=int(m[1])
'''
KERNEL_GROUPS=((('WARNING',r'WARNING: CPU:'),('BUG',r'\bBUG:|\[BUG\]|Oops')), (('FAULT',r'Unhandled fault|SError|CFI failure|System MMU fault|kernel panic'),), (('LOCKUP',r'lockup|RCU.*stall|Unable to handle kernel'),), (('LATENCY',r'Unexpected interrupt latency'),), (('CSI',r'CSIS_ERR_LOST_FS_VC|DTP detected'),), (('STORAGE',r'EXT4-fs error|Buffer I/O error|blk_update_request.*I/O error'),), (('WLAN',r'scsc|slsi|wlan0'),('REGDB',r'regdb|regulatory')))
SYMBOLS=r'''import re
f=p/'kernel.kmsg';assert f.is_file() and not f.is_symlink() and f.stat().st_size==192245
b=f.read_bytes();assert hashlib.sha256(b).hexdigest()==sys.argv[3]
d=b[185820:];r={'symbols':sorted({x.decode() for x in re.findall(rb'\b((?:slsi|scsc|mxman|cfg80211|nl80211|wlan|__warn|warn|exynos|fimc|devfreq|cpufreq|irq)[A-Za-z0-9_]{0,64})\+0x[0-9a-f]+/0x[0-9a-f]+',d)})[:30]}
'''
CURRENT=r'''r={'tainted':int(Path('/proc/sys/kernel/tainted').read_text()),'thermal':{}}
for q in Path('/sys/class/thermal').glob('thermal_zone*'):
 n=(q/'type').read_text().strip().removesuffix('_THERMAL')
 if n in ('LITTLE0','LITTLE1','G3D'):r['thermal'][n]={'mC':int((q/'temp').read_text()),'enabled':(q/'mode').read_text().strip()=='enabled'}
'''
# Separate probes keep the complete canonical serial lines small.
WPA_STATE=r'''import subprocess
c=p/'wpa';a=subprocess.run(['wpa_cli','-p',str(c),'-i','wlan0','status'],capture_output=True,text=True,timeout=8)
v=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x);w=v.get('wpa_state','UNAVAILABLE');r={'rc':a.returncode,'state':w if w in ('DISCONNECTED','INACTIVE','SCANNING','AUTHENTICATING','ASSOCIATING','ASSOCIATED','4WAY_HANDSHAKE','GROUP_HANDSHAKE','COMPLETED','INTERFACE_DISABLED') else 'UNAVAILABLE'}
'''
NETWORK=r'''import subprocess
x=subprocess.run(['iw','dev','wlan0','link'],capture_output=True,text=True,timeout=8);a=subprocess.run(['ip','-j','-4','addr','show','dev','wlan0'],capture_output=True,text=True,timeout=8)
r={'link':('DISCONNECTED' if x.stdout.strip()=='Not connected.' else 'CONNECTED' if x.stdout.startswith('Connected to ') else 'UNKNOWN'),'iw_rc':x.returncode,'ip_rc':a.returncode}
if a.returncode==0:
 v=json.loads(a.stdout);assert isinstance(v,list) and len(v)<=1 and all(y.get('ifname')=='wlan0' for y in v);r['ipv4_count']=sum(z.get('family')=='inet' for y in v for z in y.get('addr_info',[]))
'''
PRIVATE="r={n:not os.path.lexists(p/n) for n in ('secret.json','wpa.conf','wpa-private.log','association.json','dhcp-result.json','remote-ready.json')}"
PROCS=r'''r={'supplicant':0,'networkd':0}
for q in Path('/proc').iterdir():
 if not q.name.isdecimal():continue
 try:s=(q/'comm').read_text().strip()
 except (FileNotFoundError,ProcessLookupError,PermissionError):continue
 if s=='wpa_supplicant':r['supplicant']+=1
 if s=='systemd-network':r['networkd']+=1
'''
def need(v,m):
    if not v:raise RuntimeError(m)
def checked(p,d):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+p.name);b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==d,'SHA256 differs '+p.name);return b
def command(code,*args):
    src=HEADER+code+"\nprint('STOP_META '+json.dumps(r,separators=(',',':')),flush=True)\n";compile(src,'read-only query','exec')
    pack=base64.b64encode(gzip.compress(src.encode(),mtime=0)).decode();loader="exec(__import__('gzip').decompress(__import__('base64').b64decode("+repr(pack)+")))"
    line=shlex.join(['python3','-I','-c',loader,STAGE,BOOT,*map(str,args)]);need(len(line.encode())<=1000 and '\n' not in line and '\r' not in line,'Serial line bound');return line

def collect(q,r,phase):
    t=r.setdefault('target',{})
    def ask(n,code,*args):
        line=command(code,*args);r.setdefault('command_bytes',{})[n]=len(line.encode());rows=[x[10:] for x in q(line,30).splitlines() if x.startswith('STOP_META ')];need(len(rows)==1,'Metadata result absent '+n);v=json.loads(rows[0]);need(isinstance(v,dict),'Metadata format');t[n]=v;return v
    need(ask('identity',IDENT,WORKER)=={'worker_matches':True},'Worker changed')
    need(ask('unit',UNIT,'')==FAIL,'Previous worker state changed')
    ask('commands',COMMANDS)
    for i,group in enumerate(HOLD_GROUPS):ask('holds'+str(i+1),HOLDS.replace("sys.argv[3].split('|')",repr(group)))
    for i,group in enumerate(KERNEL_GROUPS):ask('kernel'+str(i+1),KERNEL.replace('json.loads(sys.argv[4])',repr(group)),KMSG[1])
    ask('kernel_symbols',SYMBOLS,KMSG[1]);ask('current',CURRENT)
    for n,code,args in [('wpa_unit',UNIT,('-wpa',)),('wpa_state',WPA_STATE,()),('network',NETWORK,()),('private',PRIVATE,()),('processes',PROCS,())]:ask(n,code,*args)
    need(ask('unit_after',UNIT,'')==FAIL and ask('identity_after',IDENT,WORKER)=={'worker_matches':True},'Prior worker changed')
    r['status']='YONSEI_STOP_EVIDENCE';phase('STOP_EVIDENCE_COMPLETE')

def prepare(root):
    import io
    with zipfile.ZipFile(io.BytesIO(checked(root/(LAST+'.zip'),LAST_SHA))) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'ZIP inventory');j=json.loads(z.read('summary.json'))
    t=j['target'];need(j['status']=='HOLD_FINAL_EVIDENCE' and j['unit']==FAIL and j['worker_sha256']==WORKER and t['files']['kernel.kmsg']==KMSG and t['files']['delta.kmsg']==DELTA and t['files']['prefix_ok'] and all(t['private_absent'].values()) and t['result']['step']=='EAP_TTLS_PAP' and t['result']['auth']=='IN_PROGRESS' and t['result']['failure_class']=='RuntimeError' and t['result']['failure_line']==18,'Unexpected checkpoint')
    old=types.ModuleType('enterprise');old.__file__=str(root/BASE);exec(compile(checked(root/BASE,BASE_SHA),old.__file__,'exec'),old.__dict__);src,target=old.prepare(root)
    # Reconstruct exact previously executed worker before reading anything on target.
    g={'__name__':'fixture','ENTERPRISE_TARGET':target};exec(compile(src,'original host','exec'),g);w=g['target_source'](g['evidence'](root));need(hashlib.sha256(w).hexdigest()==WORKER,'Actual worker reconstruction differs')
    src=old.once(src,'            rc=run_eap(globals(),q,r,phase,fs,a,e,net,ov,off,promote,out)','            collect(q,r,phase);rc=0')
    src=old.once(src,"out=P/('e850-yonsei-eap-test-'","out=P/('e850-yonsei-stop-evidence-'")
    compile(src,'read-only host','exec');return src,target

def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL');src,target=prepare(P);m=types.ModuleType('__main__');m.__file__=str(P/BASE);m.__dict__.update(collect=collect,ENTERPRISE_TARGET=target);exec(compile(src,m.__file__,'exec'),m.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; no retry or service changes',flush=True);sys.exit(1)

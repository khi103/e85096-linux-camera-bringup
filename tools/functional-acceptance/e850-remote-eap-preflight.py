#!/usr/bin/env python3
"""Read-only same-boot preflight for interrupted PSK trial and Enterprise Wi-Fi.
No credential input, scanning, service start, cleanup, or network change.
"""
import hashlib,json,sys,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BASE='e850-remote-platform-test.py'
BASE_SHA='3bde1e45c95876ccf23789f9933b186ca19f17c1025457ff5a1cba73f5e3d24d'
LAST='e850-remote-platform-test-20261215-001009-2b8b78'
ZIP_SHA='0a98cd85d49880e7eda2bc60212b448f1dc2a8df5a20fe551c2e27f31c938ff3'
WORKER='96ac33c9919986da2162d8c497444ee25fbbece85636c5186ded0ebc1c511b66'
TARGET=r'''import hashlib,json,os,re,stat,subprocess,sys
from pathlib import Path
p=Path(sys.argv[1]); expected=sys.argv[2]; boot=sys.argv[3]
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot,'Boot changed'
assert p.parent==Path('/run') and p.resolve(strict=True)==p and p.is_dir() and p.stat().st_uid==0,'Stage identity'
f=p/'network-worker.py';assert f.is_file() and not f.is_symlink() and f.stat().st_size<262144,'Worker identity'
assert hashlib.sha256(f.read_bytes()).hexdigest()==expected,'Worker SHA256'
props=['ActiveState','SubState','Result','ExecMainCode','ExecMainStatus','MainPID']
a=subprocess.run(['systemctl','show',p.name+'.service']+sum((['-p',x] for x in props),[]),capture_output=True,text=True,timeout=8)
assert a.returncode==0,'Unit status unavailable'
u=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x);assert set(u)==set(props),'Unit fields'
for v in u.values():assert re.fullmatch(r'[A-Za-z0-9_-]*',v),'Unit value'
r={'unit':u,'boot_matches':True,'worker_matches':True,'markers':{},'traceback':[]}
for n in ('ready','arm','arm.tmp','remote-ready.json','network-result.json','secret.json','wpa.conf'):
 q=p/n
 if not os.path.lexists(q):r['markers'][n]='ABSENT';continue
 s=q.lstat();r['markers'][n]={'regular':stat.S_ISREG(s.st_mode),'owner_root':s.st_uid==0,'mode':oct(stat.S_IMODE(s.st_mode))}
# Never read a secret file. Only report source line numbers and exception class, not exception text.
for source,args in [('journal',['journalctl','-u',p.name+'.service','-n','80','--no-pager','-o','cat'])]:
 a=subprocess.run(args,capture_output=True,text=True,timeout=10)
 if a.returncode==0:
  for l in a.stdout.splitlines():
   m=re.search(r'File "[^"\r\n]+/network-worker\.py", line (\d+)',l)
   if m:r['traceback'].append({'source':source,'worker_line':int(m.group(1))})
   m=re.match(r'^(\w+(?:Error|Exception)):',l)
   if m:r['traceback'].append({'source':source,'exception_class':m.group(1)})
q=p/'worker.log'
if q.is_file() and not q.is_symlink():
 with q.open('rb') as g:g.seek(max(0,q.stat().st_size-65536));t=g.read(65536).decode(errors='replace')
 for l in t.splitlines():
  m=re.search(r'File "[^"\r\n]+/network-worker\.py", line (\d+)',l)
  if m:r['traceback'].append({'source':'worker','worker_line':int(m.group(1))})
  m=re.match(r'^(\w+(?:Error|Exception)):',l)
  if m:r['traceback'].append({'source':'worker','exception_class':m.group(1)})
a=subprocess.run(['iw','dev','wlan0','link'],capture_output=True,text=True,timeout=8)
r['wlan_not_connected']=a.returncode==0 and a.stdout.strip()=='Not connected.'
a=subprocess.run(['dpkg-query','-W','-f=${Version} ${db:Status-Status}','wpasupplicant'],capture_output=True,text=True,timeout=8)
r['wpasupplicant_installed']=a.returncode==0 and a.stdout.endswith(' installed')
r['ca_bundle_present']=Path('/etc/ssl/certs/ca-certificates.crt').is_file()
r['status']='READ_ONLY_EVIDENCE';print('EAP_PREFLIGHT '+json.dumps(r,separators=(',',':')),flush=True)
'''
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def checked(p,d):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+p.name)
    b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==d,'SHA256 differs '+p.name);return b

def patch(src):
    a="            text=q(\"getent passwd"
    b="        except (Exception,KeyboardInterrupt) as ex:r['error']"
    need(src.count(a)==1 and src.count(b)==1,'Host source boundaries differ')
    i=src.index(a);j=src.index(b,i)
    action="""            c=e.cmd(TARGET,'/run/'+LAST,WORKER,BOOT);need(len(c.encode())<3500,'Metadata query command too long')
            text=q(c,60);rows=[x[len('EAP_PREFLIGHT '):] for x in text.splitlines() if x.startswith('EAP_PREFLIGHT ')];need(len(rows)==1,'Metadata result absent')
            r['target']=json.loads(rows[0]);need(r['target']['status']=='READ_ONLY_EVIDENCE' and r['target']['boot_matches'] and r['target']['worker_matches'],'Metadata identity differs');r['status']='EAP_PREFLIGHT_EVIDENCE';rc=0
"""
    src=src[:i]+action+src[j:]
    anchor="out=P/('e850-remote-platform-test-'";need(src.count(anchor)==1,'Output anchor differs');src=src.replace(anchor,"out=P/('e850-remote-eap-preflight-'",1)
    # Old helper and exact native path are preserved; old association body is unreachable.
    compile(src,'metadata host','exec');return src

def prepare(root):
    src=checked(root/BASE,BASE_SHA).decode()
    checked(root/(LAST+'.zip'),ZIP_SHA)
    with zipfile.ZipFile(root/(LAST+'.zip')) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'Result archive differs')
        r=json.loads(z.read('summary.json'));need(r['status']=='STOP' and set(r['phase_seconds'])=={'NATIVE_PASS','WORKER_STAGED','PRIVATE_INPUT_RECEIVED'} and r['error']=='Worker not ready' and r['worker_sha256']==WORKER,'Unexpected prior phase')
    return patch(src)
def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL')
    src=prepare(P);mod=types.ModuleType('__main__');mod.__file__=str(P/BASE);mod.__dict__.update(TARGET=TARGET,LAST=LAST,WORKER=WORKER);exec(compile(src,mod.__file__,'exec'),mod.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

#!/usr/bin/env python3
"""Resume read-only EAP metadata checks after the serial line-length STOP.
No credential prompt, target staging, service start, scan, or network change.
"""
import base64,gzip,hashlib,json,re,shlex,sys,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRE='e850-remote-eap-preflight.py'
PRE_SHA='2bced922942d52ea58cd36ee6050eb99a15c49f7ac590e6609fb04ee895422ed'
FAIL='e850-remote-eap-preflight-20261215-001832-146534.zip'
FAIL_SHA='fd732e860e7ebf1ad46800bc242a1753ff2c12aac423d7710a6fdbfd17177216'
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'
STAGE='/run/e850-remote-platform-test-20261215-001009-2b8b78'
WORKER='96ac33c9919986da2162d8c497444ee25fbbece85636c5186ded0ebc1c511b66'
# Each query is independent and read-only. Do not use the old long e.cmd payload.
HEADER="import json,os,sys\nfrom pathlib import Path\np=Path(sys.argv[1]);assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==sys.argv[2],'Boot changed'\n"
IDENT="""import hashlib
assert p.parent==Path('/run') and p.resolve(strict=True)==p and p.is_dir() and p.stat().st_uid==0,'Stage identity'
f=p/'network-worker.py';assert f.is_file() and not f.is_symlink() and f.stat().st_uid==0 and f.stat().st_size<262144,'Worker identity'
assert hashlib.sha256(f.read_bytes()).hexdigest()==sys.argv[3],'Worker hash'
r={'boot_matches':True,'worker_matches':True}
"""
UNIT="""import re,subprocess
props='ActiveState SubState Result ExecMainCode ExecMainStatus MainPID'.split()
a=subprocess.run(['systemctl','show',p.name+'.service']+sum((['-p',x] for x in props),[]),capture_output=True,text=True,timeout=8)
assert a.returncode==0,'Unit status unavailable'
r=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x);assert set(r)==set(props) and all(re.fullmatch('[A-Za-z0-9_-]{0,40}',v) for v in r.values()),'Unit fields'
"""
MARKERS="""import stat
r={}
for n in sys.argv[3:]:
 q=p/n
 if not os.path.lexists(q):r[n]='ABSENT';continue
 s=q.lstat();r[n]={'regular':stat.S_ISREG(s.st_mode),'owner_root':s.st_uid==0,'mode':oct(stat.S_IMODE(s.st_mode))}
"""
TRACE_FILTER=r'''import re
r={'worker_lines':[],'exception_classes':[]}
for l in t.splitlines():
 m=re.search(r'File "[^"\r\n]+/network-worker\.py", line (\d+)',l)
 if m:r['worker_lines'].append(int(m.group(1)))
 m=re.match(r'^(\w{1,48}(?:Error|Exception)):',l)
 if m:r['exception_classes'].append(m.group(1))
r={k:v[-12:] for k,v in r.items()}
'''
JOURNAL="""import subprocess
a=subprocess.run(['journalctl','-u',p.name+'.service','-n','80','--no-pager','-o','cat'],capture_output=True,text=True,errors='replace',timeout=10)
t=a.stdout if a.returncode==0 else ''
"""+TRACE_FILTER+"r['journal_rc']=a.returncode\n"
LOG="""q=p/'worker.log';t=''
if q.is_file() and not q.is_symlink() and q.stat().st_uid==0:
 with q.open('rb') as g:g.seek(max(0,q.stat().st_size-65536));t=g.read(65536).decode(errors='replace')
"""+TRACE_FILTER
NETWORK="""import subprocess
a=subprocess.run(['iw','dev','wlan0','link'],capture_output=True,text=True,timeout=8)
r={'wlan_not_connected':a.returncode==0 and a.stdout.strip()=='Not connected.'}
a=subprocess.run(['dpkg-query','-W','-f=${Version} ${db:Status-Status}','wpasupplicant'],capture_output=True,text=True,timeout=8)
r['wpasupplicant_installed']=a.returncode==0 and a.stdout.endswith(' installed');r['ca_bundle_present']=Path('/etc/ssl/certs/ca-certificates.crt').is_file()
"""
MARKER='EAP_META '
LIMIT=1000

def need(v,m):
    if not v:raise RuntimeError(m)
def checked(path,digest):
    need(path.is_file() and not path.is_symlink(),'Missing/unsafe '+path.name);b=path.read_bytes();need(hashlib.sha256(b).hexdigest()==digest,'SHA256 differs '+path.name);return b

def command(code,*args):
    src=HEADER+code+"\nprint('EAP_META '+json.dumps(r,separators=(',',':')),flush=True)\n"
    compile(src,'read-only target query','exec')
    packed=base64.b64encode(gzip.compress(src.encode(),mtime=0)).decode('ascii')
    loader="exec(__import__('gzip').decompress(__import__('base64').b64decode("+repr(packed)+")))"
    line=shlex.join(['python3','-I','-c',loader,STAGE,BOOT,*args])
    need('\n' not in line and '\r' not in line and len(line.encode())<=LIMIT,'Short serial command bound')
    return line

def collect_short(q,r,phase):
    def ask(name,code,*args):
        c=command(code,*args);r.setdefault('command_bytes',{})[name]=len(c.encode())
        text=q(c,30);rows=[x[len(MARKER):] for x in text.splitlines() if x.startswith(MARKER)]
        need(len(rows)==1,'Missing/ambiguous metadata result: '+name)
        data=json.loads(rows[0]);need(isinstance(data,dict),'Invalid metadata object: '+name)
        r.setdefault('target',{})[name]=data;phase('META_'+name.upper());return data
    identity=ask('identity',IDENT,WORKER);need(identity=={'boot_matches':True,'worker_matches':True},'Identity differs')
    before=ask('unit_before',UNIT);need(before.get('MainPID')=='0' and (before.get('ActiveState'),before.get('SubState')) in {('failed','failed'),('active','exited'),('inactive','dead')},'Prior worker not terminal; no further action')
    for n,args in [('markers1',('ready','arm','arm.tmp','remote-ready.json')),('markers2',('network-result.json','secret.json','wpa.conf'))]:
        data=ask(n,MARKERS,*args);need(set(data)==set(args),'Marker names differ')
    ask('journal',JOURNAL);ask('worker_log',LOG);ask('network',NETWORK)
    after=ask('unit_after',UNIT);need(before==after,'Prior worker state changed')
    need(ask('identity_after',IDENT,WORKER)==identity,'Identity changed')
    r['target']['status']='READ_ONLY_EVIDENCE';r['status']='EAP_PREFLIGHT_EVIDENCE'

def prepare(root):
    prior=checked(root/PRE,PRE_SHA);checked(root/FAIL,FAIL_SHA)
    with zipfile.ZipFile(root/FAIL) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'Failure ZIP inventory')
        j=json.loads(z.read('summary.json'));need(j['status']=='STOP' and set(j['phase_seconds'])=={'NATIVE_PASS'} and j['error']=='Serial canonical-line length guard','Unexpected failure checkpoint')
    old=types.ModuleType('preflight');old.__file__=str(root/PRE);exec(compile(prior,old.__file__,'exec'),old.__dict__)
    src=old.prepare(root);a="            c=e.cmd(TARGET,'/run/'+LAST,WORKER,BOOT)";b="        except (Exception,KeyboardInterrupt) as ex:r['error']"
    need(src.count(a)==src.count(b)==1,'Previous patched source boundary differs')
    i=src.index(a);j=src.index(b,i);src=src[:i]+"            collect_short(q,r,phase);rc=0\n"+src[j:]
    compile(src,'short-query host','exec');return old,src

def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL')
    old,src=prepare(P);mod=types.ModuleType('__main__');mod.__file__=str(P/old.BASE);mod.__dict__.update(collect_short=collect_short);exec(compile(src,mod.__file__,'exec'),mod.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; no automatic retry',flush=True);sys.exit(1)

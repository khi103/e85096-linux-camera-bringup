#!/usr/bin/env python3
"""Same-boot Yonsei trial, with Debian global daemon ownership checked before staging.
Read-only preflight, one approved attempt; never stop an existing system daemon.
"""
import hashlib,json,re,sys,types,zipfile,io,subprocess
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BASE='e850-yonsei-enterprise-resume.py'; BASE_SHA='2a2d076dfc4c27ec02234adca8855ace7e304322031f6c580d35815fd3e66d7e'
LAST='e850-yonsei-eap-resume-20261215-014042-379cf1'; LAST_SHA='8f0ecc5f727cd584c2819f9cb82b384052db57ea2cce06726eb1e6f0a6e52e3f'
WORKER='1e7b9c269e703d3a2f01134f214a9b65cb63d17911b44b0244f476241edcc094'
KMSG=[192245,'f8fcc61a11408b8bfb1af51f7692b92a71d44b74bd50ba45c742ea0fa65d2606']
FAIL={'MainPID':'0','Result':'exit-code','ExecMainCode':'1','ExecMainStatus':'1','ActiveState':'failed','SubState':'failed'}
STAGE='/run/'+LAST

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+p.name);b=p.read_bytes();need(sha(b)==h,'SHA256 differs '+p.name);return b
def load(p,h):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),m.__file__,'exec'),m.__dict__);return m
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs');return s.replace(a,b,1)
def evidence(root):
    with zipfile.ZipFile(io.BytesIO(checked(root/(LAST+'.zip'),LAST_SHA))) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'Unexpected ZIP');j=json.loads(z.read('summary.json'))
    t=j['target'];r=t['result'];need(j['status']=='HOLD_FINAL_EVIDENCE' and j['unit']==FAIL and j['worker_sha256']==WORKER and set(j['phase_seconds'])=={'NATIVE_PASS','WORKER_STAGED'} and j['error']=='Worker not ready','Actual phase differs')
    need(t['identity']=={'worker_matches':True} and all(t['private_absent'].values()) and t['files']['kernel.kmsg']==KMSG and t['files']['prefix_ok'] and r['step']=='PRE_READY_IPV4' and r['association']=='NOT_RUN' and r['failure_reason']=='Unexpected global supplicant arguments','Actual STOP differs')

# These compact helpers are shared by the read-only host preflight and worker.
# getopt accepts reordered, attached and grouped documented global options.
# Never expose argv values; reject unknown/per-interface/key logging options.
ARGS=r'''
def global_args(argv):
 import getopt,re
 try:o,t=getopt.getopt([x.decode('ascii') for x in argv[1:]],'ustqO:')
 except (ValueError,getopt.GetoptError):return 'UNSUPPORTED_OPTIONS'
 if t or ('-u','') not in o:return 'NOT_GLOBAL_DBUS'
 v=[b for a,b in o if a=='-O']
 if not v:return 'GLOBAL_DEFAULT'
 if len(v)!=1:return 'AMBIGUOUS_OVERRIDE'
 if v[0] in ('/run/wpa_supplicant','/var/run/wpa_supplicant'):return 'GLOBAL_PATH'
 if re.fullmatch(r'DIR=/(?:var/)?run/wpa_supplicant(?: GROUP=netdev)?',v[0]):return 'GLOBAL_DIR'
 return 'UNSUPPORTED_OVERRIDE'
'''
PROCS=r'''
def supp_pids():
 out=[]
 for q in Path('/proc').iterdir():
  if not q.name.isdecimal():continue
  try:
   if (q/'comm').read_text().strip()=='wpa_supplicant':out.append(int(q.name))
  except (FileNotFoundError,ProcessLookupError):continue
 return sorted(out)
'''
IDENTITY=r'''
def supp_identity(pid):
 q=Path('/proc')/str(pid)
 return {'root':q.stat().st_uid==0,'exe':(q/'exe').resolve(strict=True)==Path('/usr/sbin/wpa_supplicant').resolve(strict=True),'args':global_args((q/'cmdline').read_bytes().rstrip(b'\0').split(b'\0'))}
'''
UNIT=r'''
def supp_unit():
 import subprocess
 a=subprocess.run(['systemctl','show','wpa_supplicant.service','-p','MainPID','-p','ActiveState'],capture_output=True,text=True,timeout=8)
 if a.returncode:return {'query_ok':False}
 u=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x)
 return {'query_ok':set(u)=={'MainPID','ActiveState'} and u.get('MainPID','').isdecimal(),'active':u.get('ActiveState')=='active','pid':int(u['MainPID']) if u.get('MainPID','').isdecimal() else -1}
'''
DBUS=r'''
def supp_bus():
 import subprocess,re
 b=['busctl','--system'];name='fi.w1.wpa_supplicant1'
 a=subprocess.run(b+['call','org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','GetConnectionUnixProcessID','s',name],capture_output=True,text=True,timeout=8)
 m=re.fullmatch(r'u (\d+)',a.stdout.strip());pid=int(m[1]) if a.returncode==0 and m else -1
 if pid<1:return {'pid':-1,'empty':False}
 a=subprocess.run(b+['get-property',name,'/fi/w1/wpa_supplicant1',name,'Interfaces'],capture_output=True,text=True,timeout=8)
 return {'pid':pid,'empty':a.returncode==0 and a.stdout.strip()=='ao 0'}
'''
VALID=r'''
def global_valid(pid,ident,u,b):
 return ident.get('root') is True and ident.get('exe') is True and ident.get('args') in ('GLOBAL_DEFAULT','GLOBAL_PATH','GLOBAL_DIR') and u=={'query_ok':True,'active':True,'pid':pid} and b=={'pid':pid,'empty':True}
'''
IDLE=ARGS+PROCS+IDENTITY+UNIT+DBUS+VALID+r'''
def idle_supplicant():
 pids=supp_pids()
 if not pids:return 'NONE'
 need(len(pids)==1,'Unexpected supplicant count')
 pid=pids[0];u=supp_unit();ident=supp_identity(pid);b=supp_bus()
 r['global_daemon']={'process_count':1,'identity':ident,'unit_matches':u=={'query_ok':True,'active':True,'pid':pid},'bus_owner_matches':b.get('pid')==pid,'interfaces_empty':b.get('empty') is True}
 need(global_valid(pid,ident,u,b),'Global supplicant ownership or configuration not established')
 need(supp_pids()==pids and supp_unit()==u and supp_identity(pid)==ident and supp_bus()==b,'Supplicant ownership changed')
 return 'GLOBAL_DBUS_IDLE'
'''
PRIOR=r'''
def latest_pre_ready_stop():
 p=Path('/run/'+LATEST_STAGE);need(fp(p/'network-worker.py')[1]==LATEST_WORKER,'Latest worker differs')
 need(fp(p/'kernel.kmsg')==LATEST_KMSG,'Latest kernel snapshot differs')
 a=['systemctl','show',p.name+'.service']+sum((['-p',x] for x in LATEST_FAIL),[])
 need(dict(x.split('=',1) for x in short(a).splitlines())==LATEST_FAIL,'Latest worker not terminal')
 for suffix in ('-wpa','-sshd'):
  u=unit_meta(p.name+suffix+'.service');need(u=='ABSENT' or (u['ActiveState']=='inactive' and u['MainPID']=='0'),'Latest child unit active')
 for n in ('ready','arm','arm.tmp','credentials-ready','secret.json','wpa.conf','wpa-private.log','association.json','dhcp-result.json','remote-ready.json'):
  need(not os.path.lexists(p/n),'Latest private or connection marker remains')
'''

def patch(target):
    i=target.index('def idle_supplicant():');j=target.index('def completed_checks(',i);target=target[:i]+IDLE+'\n'+PRIOR+'\n'+target[j:]
    target=once(target,'previous_stop();prior_enterprise_stop();r[\'prior_supplicant\']=idle_supplicant()', 'previous_stop();prior_enterprise_stop();latest_pre_ready_stop();r[\'prior_supplicant\']=idle_supplicant()')
    target=once(target,"'Unexpected global supplicant arguments','Existing supplicant owns interfaces'", "'Global supplicant ownership or configuration not established','Latest worker differs','Latest kernel snapshot differs','Latest worker not terminal','Latest child unit active','Latest private or connection marker remains','Existing supplicant owns interfaces'")
    target='LATEST_STAGE='+repr(LAST)+'\nLATEST_WORKER='+repr(WORKER)+'\nLATEST_KMSG='+repr(KMSG)+'\nLATEST_FAIL='+repr(FAIL)+'\n'+target
    compile(target,'ownership worker','exec');return target

# Read the actual state before transferring another large worker. Existing
# short_meta checks boot and canonical stage path for every query. No writes.
def preflight(old,q,r,phase):
    t=r.setdefault('ownership_preflight',{})
    def ask(name,code,*args):
        v=old.short_meta(q,STAGE,code,*args);t[name]=v;return v
    need(ask('identity',old.IDENT,WORKER)=={'worker_matches':True},'Latest worker identity differs')
    need(ask('private_absent',old.MARKERS)==dict.fromkeys(('secret.json','wpa.conf','wpa-private.log'),True),'Latest private file remains')
    term="import subprocess\na=subprocess.run(['systemctl','show',p.name+'.service','-p','MainPID','-p','Result','-p','ExecMainCode','-p','ExecMainStatus','-p','ActiveState','-p','SubState'],capture_output=True,text=True,timeout=8);assert a.returncode==0;r=dict(x.split('=',1) for x in a.stdout.splitlines() if '=' in x)"
    need(ask('previous_unit',term)==FAIL,'Latest worker not terminal')
    markers="r={n:not os.path.lexists(p/n) for n in ('ready','arm','arm.tmp','credentials-ready','association.json','dhcp-result.json','remote-ready.json')}"
    need(all(ask('previous_markers',markers).values()),'Latest connection marker remains')
    pids=ask('processes',PROCS+"\nr={'pids':supp_pids()}")['pids']
    need(isinstance(pids,list) and all(type(x) is int and x>0 for x in pids),'Supplicant process metadata differs')
    if not pids:t['status']='NONE';phase('SUPPLICANT_OWNERSHIP_PASS');return
    need(len(pids)==1,'Unexpected supplicant count; no staging')
    pid=pids[0]
    u=ask('unit',UNIT+'\nr=supp_unit()')
    # Split argv and executable checks to keep all complete wire lines <=1000.
    a=ask('arguments',ARGS+"\nq=Path('/proc')/sys.argv[3];r={'args':global_args((q/'cmdline').read_bytes().rstrip(b'\\0').split(b'\\0'))}",pid)
    ident=ask('process_identity',"q=Path('/proc')/sys.argv[3];r={'root':q.stat().st_uid==0,'exe':(q/'exe').resolve(strict=True)==Path('/usr/sbin/wpa_supplicant').resolve(strict=True)}",pid);ident=dict(ident,args=a['args'])
    b=ask('bus',DBUS+'\nr=supp_bus()')
    need(global_valid(pid,ident,u,b),'Global supplicant ownership or configuration not established; no staging')
    need(ask('processes_after',PROCS+"\nr={'pids':supp_pids()}")=={'pids':pids} and ask('unit_after',UNIT+'\nr=supp_unit()')==u,'Supplicant ownership changed; no staging')
    t['status']='GLOBAL_DBUS_IDLE';phase('SUPPLICANT_OWNERSHIP_PASS')

# Reuse the complete previous Enterprise execution path only after preflight.
def prepare(root):
    evidence(root);prev=load(root/BASE,BASE_SHA);old,src,target=prev.prepare(root)
    ns={'__name__':'fixture','ENTERPRISE_TARGET':target};exec(compile(src,'prior host','exec'),ns)
    need(sha(ns['target_source'](ns['evidence'](root)))==WORKER,'Exact prior worker reconstruction differs')
    target=patch(target);src=once(src,"out=P/('e850-yonsei-eap-resume-'","out=P/('e850-yonsei-ownership-resume-'")
    compile(src,'ownership host','exec');return old,src,target

def run(old,*args):
    g,q,r,phase,*_=args;preflight(old,q,r,phase);return old.run_eap(*args)

exec(compile(VALID,'shared acceptance','exec'))
def main():
    need(sys.argv[1:]==['--run'],'Use --run in ordinary WSL');old,src,target=prepare(P);m=types.ModuleType('__main__');m.__file__=str(P/BASE);m.__dict__.update(run_eap=lambda *a:run(old,*a),ENTERPRISE_TARGET=target);exec(compile(src,m.__file__,'exec'),m.__dict__)
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,'; no automatic retry',flush=True);sys.exit(1)

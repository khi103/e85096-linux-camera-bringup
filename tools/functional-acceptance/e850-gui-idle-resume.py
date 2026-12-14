#!/usr/bin/env python3
"""Resume the two staged GUI packages after bounded blocked-task checking."""
import gzip, hashlib, inspect, json, re, sys, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
HELPER='e850-gui-epoch-resume.py'
HELPER_SHA='feb721af77b2e8b4285884a722695613b55d3aacef65a4bbc3ab8005b146b501'
LAST='e850-gui-epoch-resume-20261214-213224-f3d627'
LAST_STAGE='/run/'+LAST+'-gui'
RESULT_SHA='261db966637a350d89ad7052d1548cc3f3bc6a8841b0b3b025b09b3bb0a0129e'
LOG_ID=[1251,'db8d69831444dde0ffa4c8983d731227e64f3b25210bd533a871f9d075e2c440']
PREFIX=[154180,'4e75c7a8fdb99b4b516f545ac15cd37a49e7ceead1f5f00344dcc282cf9c5a46']
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def replace(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+a[:80]);return s.replace(a,b,1)
def checked(p,digest):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==digest,'Identity differs '+p.name);return b
def evidence(root):
    p=root/(LAST+'.zip');checked(p,RESULT_SHA)
    with zipfile.ZipFile(p) as z:
        need(z.testzip() is None and z.namelist()==['summary.json'],'Latest ZIP differs');j=json.loads(z.read('summary.json'))
    t=j['target'];need(j['status']=='STOP' and 'ARMED' not in j['phase_seconds'] and 'apt-install.log' not in t['files'] and 'RuntimeError: Blocked/active package task sugov:0' in t['worker.log'] and t['prefix_ok'] and t['files']['kernel.kmsg']==PREFIX and t['files']['worker.log']==LOG_ID and t['files']['delta.kmsg'][0]==0,'Latest STOP evidence differs')
    return j

# Separate active package tasks from a sampled D state. No D-state exemption:
# require a clean snapshot, with bounded observation and all original guards.
IDLE=r'''def no_package_tasks(mon):
    deadline=time.monotonic()+10
    noted=False
    while True:
        guard(mon);blocked=[]
        for p in P('/proc').iterdir():
            if not p.name.isdigit():continue
            try:
                s=(p/'status').read_text();n=re.search(r'(?m)^Name:\s*(.+)$',s).group(1);st=re.search(r'(?m)^State:\s*(\S+)',s).group(1)
                need(n not in ('apt','apt-get','dpkg','unattended-upgr','apt.systemd.daily'),'Active package task '+n)
                if st=='D':
                    try:w=(p/'wchan').read_text().strip()[:96]
                    except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
                    blocked.append((p.name,n,w))
            except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
        guard(mon)
        if not blocked:
            if noted:print('BLOCKED_TASKS_CLEARED',flush=True)
            return
        if not noted:print('BLOCKED_TASK_OBSERVED '+str(blocked[:8]),flush=True);noted=True
        need(time.monotonic()<deadline,'Persistent D-state task(s) '+str(blocked[:8]))
        time.sleep(.25)
'''
def patch_idle(s):
    a=s.index('\ndef no_package_tasks():');b=s.index('\ndef listeners(',a)
    need(s.count('\ndef no_package_tasks():')==1 and "need(st!='D' and n not in" in s[a:b],'Previous task guard differs')
    s=s[:a]+'\n'+IDLE+s[b:];need(s.count('no_package_tasks()')==2,'Task guard call count differs');s=s.replace('no_package_tasks()','no_package_tasks(mon)');compile(s,'idle worker','exec');return s

PREP=r'''import hashlib,sys,subprocess,os
from pathlib import Path
old,new,boot,oldsha,newsha=sys.argv[1:];need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot,'Boot changed')
p=Path(old);d=p.parent;need(str(d)==LAST_STAGE and p.is_file() and not p.is_symlink() and not d.is_symlink(),'Previous worker absent')
need(not any(os.path.lexists(d/n) for n in ('ready','arm','arm.tmp','apt-plan.log','apt-install.log')),'Previous installation may have started')
st=subprocess.check_output(['systemctl','show',d.name+'.service','-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus'],text=True,timeout=8)
need(dict(x.split('=',1) for x in st.splitlines())=={'ActiveState':'failed','SubState':'failed','Result':'exit-code','ExecMainStatus':'1'},'Previous worker not terminal failed')
for n,v in [('worker.log',LOG_ID),('kernel.kmsg',PREFIX)]:
    f=d/n;need(f.is_file() and not f.is_symlink() and [f.stat().st_size,sha(f.read_bytes())]==v,'Previous evidence differs '+n)
raw=p.read_bytes();need(sha(raw)==oldsha,'Previous source differs');s=patch_idle(raw.decode());b=s.encode();need(sha(b)==newsha,'Patched source differs');d=Path(new);d.mkdir(mode=0o700);(d/'resume-run.py').open('xb').write(b);print('IDLE_PATCH_READY',flush=True)
'''
def idle_patcher():
    return ''.join(k+'='+repr(globals()[k])+'\n' for k in ('IDLE','LAST_STAGE','LOG_ID','PREFIX'))+''.join(inspect.getsource(f)+'\n' for f in (need,sha,patch_idle))+PREP

def host_source(s):
    s=replace(s,"out=P/('e850-gui-epoch-resume-'","out=P/('e850-gui-idle-resume-'")
    s=replace(s,'src=patch(raw).encode()','previous=patch(raw).encode();src=patch_idle(previous.decode()).encode()')
    s=replace(s,"code=patcher();compile(code,'target patcher','exec');cmd=e.cmd(code,FAILED+'/network-worker.py',stage,BOOT,sha(src))","code=idle_patcher();compile(code,'target patcher','exec');cmd=e.cmd(code,LAST_STAGE+'/network-worker.py',stage,BOOT,sha(previous),sha(src))")
    s=replace(s,"need('EPOCH_PATCH_READY' in text.splitlines(),'Patch not verified')","need('IDLE_PATCH_READY' in text.splitlines(),'Patch not verified')")
    compile(s,'idle host','exec');return s

def main():
    evidence(P);p=P/HELPER;s=host_source(checked(p,HELPER_SHA).decode());m=types.ModuleType('idle_host');m.__file__=str(p);m.__dict__.update(patch_idle=patch_idle,idle_patcher=idle_patcher,LAST_STAGE=LAST_STAGE);exec(compile(s,str(p),'exec'),m.__dict__);return m.main()
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

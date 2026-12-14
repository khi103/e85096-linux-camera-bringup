#!/usr/bin/env python3
"""Recover verified GUI transfer, with phase-specific ACM diagnostics.
Keep the old target stage and tar; no blind retry of a nonempty partial or active RX.
"""
import base64, gzip, hashlib, json, os, re, shlex, sys, types, zipfile
from pathlib import Path

P=Path('/mnt/c/Users/Public')
OLD='e850-headless-install-20261214-180724-561b7e'
OLD_STAGE='/run/'+OLD+'-rx'
OLD_ZIP_SHA='04162674fcedb8653e0e9fef246ddfb772e9a40780ff688b1aada4a78e7dc257'
HOST='e850-headless-install.py'
HOST_SHA='d531e4ab3dce3c01a7dcdfd700ffb3ffea10f5000dd0b93773d6f6cb983aab52'
RX_SHA='2f617a921510aac0505d80e7995266b7da4e7c5d316053a48c57b1d1ca818fb5'
BUNDLE=[86466560,'974b06d977f195ff89c1cef9a5520bdb4fce501a93d5046bf0593d6f7fdc082d']
BOOT='79725f8c-3ce3-4883-a7a1-7c0565979e36'

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):
    need(s.count(a)==1,'Exact source anchor differs: '+a[:100]);return s.replace(a,b,1)
def old_bundle(files,folder,path):
    # The original verified tar is retained, not rebuilt or re-downloaded.
    src=P/OLD/'packages.tar';zpath=P/(OLD+'.zip')
    need(zpath.is_file() and not zpath.is_symlink() and sha(zpath.read_bytes())==OLD_ZIP_SHA,'Prior STOP ZIP differs')
    with zipfile.ZipFile(zpath) as z:
        need(z.testzip() is None and json.loads(z.read('bundle.json'))=={'bundle':BUNDLE,'packages':files},'Prior bundle manifest differs')
    need(src.is_file() and not src.is_symlink() and src.stat().st_size==BUNDLE[0],'Original packages.tar missing or size differs')
    with src.open('rb') as f:need(hashlib.file_digest(f,'sha256').hexdigest()==BUNDLE[1],'Original packages.tar hash differs')
    return BUNDLE[:]

PROBE=r'''
import hashlib,json,os,stat
from pathlib import Path
p=Path(OLD_STAGE);w=p/'resume-run.py'
assert p.resolve(strict=True)==p and p.is_dir() and not p.is_symlink()
assert w.is_file() and not w.is_symlink() and w.stat().st_size==70380
assert hashlib.sha256(w.read_bytes()).hexdigest()==RX_SHA
active=[]
for t in Path('/proc').iterdir():
    if not t.name.isdigit() or int(t.name)==os.getpid():continue
    try:
        argv=(t/'cmdline').read_bytes().split(b'\0')
        if str(w).encode() in argv:active.append(int(t.name))
    except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
files={}
for n in ('kernel.kmsg','boot1-env.bin','packages.tar.partial','packages.tar','debs','package-result.json','receiver-error.txt'):
    f=p/n
    if not os.path.lexists(f):continue
    st=f.lstat();assert not stat.S_ISLNK(st.st_mode)
    files[n]={'size':st.st_size,'type':'dir' if stat.S_ISDIR(st.st_mode) else 'file' if stat.S_ISREG(st.st_mode) else 'other'}
print('RX_PRIOR_STATE '+json.dumps({'active':active,'files':files},sort_keys=True),flush=True)
'''

def classify(info):
    need(set(info)=={'active','files'} and isinstance(info['active'],list) and isinstance(info['files'],dict),'Prior receiver report invalid')
    need(not info['active'],'Old receiver still active; no retry or signal')
    f=info['files'];need(all(isinstance(v,dict) and v.get('type') in ('file','dir') and isinstance(v.get('size'),int) and v['size']>=0 for v in f.values()),'Prior stage type differs')
    if 'package-result.json' in f:
        need(f.get('packages.tar')=={'size':BUNDLE[0],'type':'file'} and f.get('debs',{}).get('type')=='dir' and f['package-result.json']['type']=='file' and 'packages.tar.partial' not in f,'Completed stage inventory differs')
        return 'complete'
    need('packages.tar' not in f and 'debs' not in f,'Old unpack incomplete; preserve evidence')
    need('packages.tar.partial' not in f or f['packages.tar.partial']=={'size':0,'type':'file'},'Nonempty old partial; preserve, no blind resend')
    return 'empty'

def recover(q,out):
    code='OLD_STAGE='+repr(OLD_STAGE)+'\nRX_SHA='+repr(RX_SHA)+'\n'+PROBE
    packet=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
    cmd='python3 -I -c '+shlex.quote('import base64,gzip;exec(compile(gzip.decompress(base64.b64decode('+repr(packet)+')),\"rx-probe\",\"exec\"))')
    need('\n' not in cmd and len(cmd.encode())<3500,'Prior receiver query length')
    t=q(cmd,45);(out/'prior-receiver.txt').write_text(t)
    r=re.findall(r'(?m)^RX_PRIOR_STATE (\{.*\})\s*$',t);need(len(r)==1,'Prior receiver state missing')
    info=json.loads(r[0])
    need(set(info)=={'active','files'} and isinstance(info['files'],dict),'Prior receiver report invalid')
    need(not info['active'],'Old receiver still active; no retry or signal')
    if 'kernel.kmsg' in info['files']:
        t=q('tail -c 10000 '+OLD_STAGE+'/kernel.kmsg',45);(out/'prior-kmsg-tail.txt').write_text(t)
    if 'receiver-error.txt' in info['files']:
        t=q('tail -c 4000 '+OLD_STAGE+'/receiver-error.txt',45);(out/'prior-error.txt').write_text(t)
    mode=classify(info)
    print('PREVIOUS_RX_STATE '+mode,flush=True)
    return mode

# Execute the previously transferred exact worker in a fresh /run directory.
# It retains all original state/thermal/log/firmware/package/tty guards.
WRAPPER=r'''
import hashlib,sys,traceback
from pathlib import Path
old=Path(OLD_STAGE)/'resume-run.py';here=Path(__file__).resolve().parent
try:
    data=old.read_bytes();assert len(data)==70380 and hashlib.sha256(data).hexdigest()==RX_SHA
    s=data.decode('utf-8')
    def sub(a,b):
        global s
        assert s.count(a)==1,a
        s=s.replace(a,b,1)
    sub('state();mon=Monitor()\ntry:',"print('RX_PHASE_STATE',flush=True);state();print('RX_PHASE_MONITOR',flush=True);mon=Monitor()\ntry:")
    sub('    state();mon.drain();preview_phase(mon)',"    print('RX_PHASE_PRE_RECEIVE',flush=True);state();mon.drain();preview_phase(mon)")
    sub("    old=termios.tcgetattr(0);pending=bytearray()", "    print('RX_PHASE_TTY_READY',flush=True);old=termios.tcgetattr(0);pending=bytearray()")
    scope={'__file__':__file__,'__name__':'__main__'}
    exec(compile(s,str(old),'exec'),scope)
except BaseException as ex:
    err=traceback.format_exc()
    with (here/'receiver-error.txt').open('x') as f:f.write(err)
    print('RX_WORKER_ERROR '+str(ex),flush=True)
    raise
'''
def worker():
    s='OLD_STAGE='+repr(OLD_STAGE)+'\nRX_SHA='+repr(RX_SHA)+'\n'+WRAPPER
    compile(s,'RX resume wrapper','exec');return s.encode()

def phase_ps(common,ps):
    # Preserve the actual timeout tail in the PowerShell process output.
    needle="    Write-Output $clean\n    throw 'COM12 response timeout; no retry'"
    common=once(common,needle,"    [Console]::WriteLine(('ACM_TIMEOUT_TAIL: '+$clean.Substring([Math]::Max(0,$clean.Length-8192))))\n    throw 'COM12 response timeout; no retry'")
    ps=once(ps,'    OpenPort 20',"    Write-Output 'ACM_PHASE_OPEN'; OpenPort 20; Write-Output 'ACM_PHASE_PROMPT'")
    ps=once(ps,"    $s=Query 'cat /proc/sys/kernel/random/boot_id'","    Write-Output 'ACM_PHASE_BOOT_QUERY'; $s=Query 'cat /proc/sys/kernel/random/boot_id'")
    ps=once(ps,"    $p.Write('python3 -I RX_STAGE/resume-run.py'+\"`r\")","    Write-Output 'ACM_PHASE_RX_START'; $p.Write('python3 -I RX_STAGE/resume-run.py'+\"`r\")")
    ps=once(ps,"    $s=ReadUntil '(?m)^PACKAGE_RX_READY\\s*$' 90","    $s=ReadUntil '(?m)^PACKAGE_RX_READY\\s*$' 90; Write-Output $s; Write-Output 'ACM_PHASE_RX_READY'")
    ps=once(ps,'            $p.Write($line);$offset+=$got',"            if($offset -eq 0){Write-Output 'ACM_PHASE_FIRST_WRITE'}; $p.Write($line);$offset+=$got")
    ps=once(ps,'            if(($offset-$last) -ge 4194304)',"            if($offset -eq $got){Write-Output 'ACM_PHASE_FIRST_ACK'}; if(($offset-$last) -ge 4194304)")
    return common,ps

# Use the original install entrypoint; modify only the failed transfer boundary.
def patch_host(raw):
    need(sha(raw)==HOST_SHA,'Original host controller changed')
    s=raw.decode('utf-8')
    s=once(s,"bid=bundle(folder,files,out/'packages.tar')","bid=old_bundle(files,folder,out/'packages.tar')")
    a=s.index("    need(ov.confirm('STAGE-GUI'");b=s.index("    need(f.native(m,a,d,expected)==BOOT,'Boot changed');r=q('cat '+rx+'/package-result.json'",a)
    replacement='''    mode=recover(q,out)
    if mode=='complete':
        rx=OLD_STAGE
        print('Reusing completed existing staging; no transfer.',flush=True)
    else:
        need(ov.confirm('STAGE-GUI','Prior exact receiver is inactive and no nonempty partial exists. Authorize one corrected /run transfer with phase diagnostics; keep DC/ACM/FTDI/cooling and physical recovery. No boot or role change.'),'Staging approval absent')
        rx='/run/'+out.name+'-rx';src=worker()
        common,ps=phase_ps(a.PS_COMMON,PS)
        win='C:\\\\Users\\\\Public\\\\'+OLD+'\\\\packages.tar'
        code=common+ps.replace('BOOT_ID',BOOT).replace('RX_STAGE',rx).replace('WINDOWS_BUNDLE',win).replace('BUNDLE_SHA',bid[1])
        need(len(base64.b64encode(code.encode('utf-16-le')))<28000,'PowerShell command length')
        r15.stage_runner(e,q,rx,src)
        print('Transferring existing verified GUI archive; keep ACM attached.',flush=True)
        rc,t=a.powershell(code,1800);(out/'transfer-diagnostic.txt').write_text(t)
        need(rc==0 and 'PACKAGE_TRANSFER_VERIFIED' in t.splitlines(),'ACM transfer STOP; see phase diagnostics; preserve partial; no retry')
'''
    s=s[:a]+replacement+s[b:]
    compile(s,'patched host controller','exec');return s

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run')
    p=P/HOST;need(p.is_file() and not p.is_symlink(),'Original controller missing')
    s=patch_host(p.read_bytes())
    m=types.ModuleType('install_resume');m.__file__=str(p)
    m.__dict__.update(old_bundle=old_bundle,recover=recover,worker=worker,phase_ps=phase_ps,OLD_STAGE=OLD_STAGE,OLD=OLD)
    exec(compile(s,str(p),'exec'),m.__dict__)
    return m.main()
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

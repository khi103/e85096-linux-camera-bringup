#!/usr/bin/env python3
"""One approved orderly reboot, then the existing guarded offline GUI installer.
Preserve the exact historical failure; never clear logs or retry the old boot.
"""
import base64, hashlib, io, json, os, re, shlex, sys, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
HOST='e850-headless-install.py'; HOST_SHA='d531e4ab3dce3c01a7dcdfd700ffb3ffea10f5000dd0b93773d6f6cb983aab52'
RESUME='e850-headless-transfer-resume.py'; RESUME_SHA='d8eda3c1ac884973f82a25bb9795d0f15e9ff257ef63c0490e86c085cffef236'
STOPZIP='e850-headless-install-20261214-181941-4f2538.zip'; STOP_SHA='c2035882aa65a3d64a38b0a57722fce527b9717c569e3352a081fc75f7d0dd5f'
OLD_BOOT='79725f8c-3ce3-4883-a7a1-7c0565979e36'
OLD_LOG_SHA='f52e28d6fb832f320b7a5591cf2a8c6b4cb04c6c7ca379cdaa4850e4dd1caa1e'
OLD_CORE_SHA='7bdd969c474f03637f0f55b058bc17a43ed1dffa05a49fc6798f787821e572a8'
EXTRA_FAULT=r'CSIS_ERR_LOST_FS_VC|DTP detected|EXT4-fs error|EXT4-fs.*(?:aborted journal|remounting filesystem read-only)|Buffer I/O error|blk_update_request.*I/O error|Unexpected interrupt latency'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+p.name);return b
def once(s,a,b):
    need(s.count(a)==1,'Source boundary differs '+a[:90]);return s.replace(a,b,1)
def load(root,name,h):
    p=root/name;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m

def history(root,prev):
    with zipfile.ZipFile(io.BytesIO(checked(root/STOPZIP,STOP_SHA))) as z:
        need(z.testzip() is None,'STOP CRC');t=z.read('prior-kmsg-tail.txt');diag=z.read('transfer-diagnostic.txt')
        need(b'RX_WORKER_ERROR Kernel fault seq=2654' in diag and b'PACKAGE_ACK ' not in diag,'Unexpected prior result')
    a=t.index(b'6,2638,');tail=t[a:t.index(b'\n\nE850_AUTO_',a)+1].replace(b'\r',b'')
    k=prev+tail;need(len(k)==210193 and sha(k)==OLD_LOG_SHA,'Historical log reconstruction differs');return k

# This check is ONLY for an orderly reboot from the known failed boot. The
# historical camera fault is retained, not waived for a transfer or install.
PRECHECK=r'''
import hashlib,os,re,subprocess,sys
from pathlib import Path
p=Path(sys.argv[1]);src=p/'resume-run.py';raw=src.read_bytes()
assert len(raw)==70380 and hashlib.sha256(raw).hexdigest()==sys.argv[2]
s=raw.decode();anchor='\nstate();mon=Monitor()';assert s.count(anchor)==1
ns={'__file__':str(src),'__name__':'reboot_precheck'};exec(compile(s.split(anchor,1)[0],str(src),'exec'),ns)
ns['state']();ns['check_services']();ns['env_after']()
assert ns['roles']()['state']=='b_peripheral' and ns['roles']()['id']=='1' and ns['read'](ns['UDC'])=='configured' and not ns['bound']()
assert ns['ident']('/var/lib/dpkg/status')[1]==ns['STATUS_SHA']
a=subprocess.run(['dpkg','--audit'],capture_output=True,timeout=20);assert a.returncode==0 and not a.stdout.strip() and not a.stderr.strip()
for t in Path('/proc').iterdir():
    if not t.name.isdigit():continue
    try:
        a=(t/'status').read_text();name=re.search(r'(?m)^Name:\s*(.+)$',a).group(1);st=re.search(r'(?m)^State:\s*(\S+)',a).group(1)
        assert st!='D','Blocked task '+t.name+' '+name
        assert name not in ('apt','apt-get','dpkg','unattended-upgr'),'Package operation active'
    except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
k=(p/'kernel.kmsg').read_bytes();assert len(k)==210193 and hashlib.sha256(k).hexdigest()==sys.argv[3]
rows=ns['split'](k);assert rows[-1][0]==2654
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);last=None;seen=False
try:
    os.lseek(fd,0,os.SEEK_SET);end=ns['time'].monotonic()+5
    while True:
        assert ns['time'].monotonic()<end,'Kmsg drain timeout'
        try:b=os.read(fd,65536)
        except BlockingIOError:break
        m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;',b);assert m and b.endswith(b'\n');n=int(m[1]);assert last is None or n==last+1;last=n
        if n<=2654:assert b==rows[n][1];seen=seen or n==2654
        else:
            assert seen,'Old endpoint absent';msg=b.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace');assert not (re.search(ns['FAULT'],msg,re.I) and not re.search(ns['BENIGN'],msg)) and not re.search(sys.argv[4],msg,re.I),'New fault '+str(n)+' '+msg
            print('AFTER_KNOWN_STOP '+b.decode(errors='replace').rstrip(),flush=True)
    assert seen,'Old endpoint absent'
finally:os.close(fd)
print('REBOOT_ONLY_PRECHECK_PASS',flush=True)
'''

def rebase(raw,boot,k,core):
    need(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',boot) and boot!=OLD_BOOT,'Not a fresh boot')
    need(len(core)==2 and 0<core[0]<=len(k) and sha(k[:core[0]])==core[1],'Fresh core prefix differs')
    seq=[int(v) for v in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k[:core[0]])];need(seq and seq==list(range(len(seq))),'Fresh core sequence differs')
    raw=once(raw,'BOOT='+repr(OLD_BOOT),'BOOT='+repr(boot));raw=once(raw,'LAST=1826\n','LAST='+str(seq[-1])+'\n');raw=once(raw,'KMSG_SHA='+repr(OLD_CORE_SHA),'KMSG_SHA='+repr(core[1]));compile(raw,'fresh base','exec');return raw

def failfast(common,ps):
    a='        if($clean -match $pattern){return $clean}'
    return once(common,a,"        if($pattern -match 'PACKAGE_RX_READY|PACKAGE_ACK|PACKAGE_RX_DONE' -and $clean -match '(?m)^RX_WORKER_ERROR .+$'){[Console]::WriteLine(('RX_TERMINAL_ERROR: '+$clean.Substring([Math]::Max(0,$clean.Length-8192))));throw 'Receiver exited before required marker'}\n"+a),ps

def instrument(src):
    s=src.decode();a='\nstate();mon=Monitor()';need(s.count(a)==1,'Worker entry boundary');i=s.index(a);s=s[:i]+'\ntry:\n'+''.join('    '+l+'\n' for l in s[i+1:].splitlines())+"except Exception as ex:\n    print('RX_WORKER_ERROR '+str(ex),flush=True)\n    raise\n";compile(s,'fresh RX','exec');return s.encode()

def fresh(out,raw,prev,net,power,b,off,h,ov,f,ctx,ops,a,q,resume):
    z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume_old,ctl,e,rr,m,kit,d,a0,bb,default,saved,expected,deploy,required=x
    need(a is a0,'Host binding differs');need(f.native(m,a,d,expected)==OLD_BOOT,'Current boot differs; no reboot')
    ctl.samples(m,a,d);ctl.faults(m,a,d);need(resume.recover(q,out)=='empty','Old package staging not empty; preserve')
    old=history(P,prev);(out/'previous-camera-fault.kmsg').write_bytes(old)
    cmd=e.cmd(PRECHECK,resume.OLD_STAGE,resume.RX_SHA,OLD_LOG_SHA,EXTRA_FAULT);need(len(cmd.encode())<3500,'Reboot precheck command length');resp=q(cmd,90);(out/'reboot-precheck.txt').write_text(resp);need('REBOOT_ONLY_PRECHECK_PASS' in resp.splitlines(),'Reboot precheck not established')
    need(ov.confirm('REBOOT-GUI','Authorize ONE orderly systemctl reboot into the unchanged saved profile. Confirm physical recovery, DC power, cooling, ACM and FTDI retained, HDMI unplugged and Minicom closed. No forced reset, camera capture or boot modification.'),'Reboot approval absent')
    code=f.reboot_code(ctl,m,a,default,saved,expected,OLD_BOOT);need('ORDERLY_REBOOT_REQUEST_SENT' in code and 'systemctl reboot' in code,'Existing reboot contract differs');rc,s=a.powershell(code,90);need(rc==0 and 'ORDERLY_REBOOT_REQUEST_SENT' in s.splitlines(),'Reboot request not confirmed; do not retry')
    print('Reboot requested. Keep DC/FTDI/ACM connected. Do not press RESET/POWER. Type ACM-READY only when COM12 has reappeared and the normal Linux boot has finished.',flush=True)
    need(input('ACM-READY or STOP: ').strip()=='ACM-READY','Reconnection not confirmed')
    resp=q('cat /proc/sys/kernel/random/boot_id',45);ids=re.findall(r'(?m)^([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\s*$',resp);need(len(ids)==1 and ids[0]!=OLD_BOOT,'Fresh boot not established');boot=ids[0]
    files=power.boot_files(b,h,ctx,ops);prior=net.checked(P/net.POWER,net.POWER_SHA,300000)
    with zipfile.ZipFile(io.BytesIO(prior)) as zz:need(json.loads(zz.read('installed-plan.json'))=={n:power.ident(v) for n,v in files.items()},'Installed HDMI plan differs')
    stage='/run/'+out.name+'-recovery';src=power.post_source(h,promote,ins,base,expected,mf,required,manifest,prof,boot,files);resp=ins.run_code(e,q,r15,stage,src,timeout=240)
    rows=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',resp);rc=re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',resp);need(len(rows)==len(rc)==1,'Recovery archive marker missing');zraw=promote.read_file(e,q,stage+'/result.zip',out/'recovery.zip',int(rows[0][0]),rows[0][1])
    with zipfile.ZipFile(io.BytesIO(zraw)) as zz:
        need(zz.testzip() is None and len(zz.namelist())==len(set(zz.namelist())),'Fresh archive CRC');report=json.loads(zz.read('result.json'));need(report['rc']==int(rc[0])==0 and report['boot']==boot,'Fresh startup guard STOP');k=zz.read('kernel.kmsg');core=report['core_prefix'];base.records(k);need(all(power.ident(k[:v[0]])==v for v in (core,report['bridge_prefix'])) and zz.read('boot1-env.bin')==env,'Fresh prefix/env mismatch');b.verify_bridge(json.loads(zz.read('hdmi-result.json')))
    need(not re.search(EXTRA_FAULT,k.decode(errors='replace'),re.I),'Fresh CSI/storage fault; no transfer');need(f.native(m,a,d,expected)==boot,'Fresh native state differs');ctl.samples(m,a,d);ctl.faults(m,a,d);net.BOOT=boot
    print('FRESH_BOOT_PASS; continuing to package-only staging',flush=True)
    return rebase(raw,boot,k,core),k,boot,[len(k),sha(k)]

def patch_host(s):
    s=once(s,"bid=bundle(folder,files,out/'packages.tar')","bid=resume_module.old_bundle(files,folder,out/'packages.tar')")
    anchor="    a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda cmd,t=45:m.query(a,cmd,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)"
    s=once(s,anchor,"    global BOOT,PREFIX\n    a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda cmd,t=45:m.query(a,cmd,t)\n    raw,prev,BOOT,PREFIX=fresh(out,raw,prev,net,power,b,off,h,ov,f,ctx,ops,a,q,resume_module)")
    s=once(s,"src=build(c,raw,files,bid,rx);r15.stage_runner(e,q,rx,src)","src=instrument(build(c,raw,files,bid,rx));r15.stage_runner(e,q,rx,src)")
    s=once(s,"    code=ps_code(a.PS_COMMON,rx,out/'packages.tar',bid);need(len(base64.b64encode(code.encode('utf-16-le')))<28000,'PowerShell command length')",'''    common,ps=resume_module.phase_ps(a.PS_COMMON,PS);common,ps=failfast(common,ps)
    win='C:\\\\Users\\\\Public\\\\'+resume_module.OLD+'\\\\packages.tar'
    code=common+ps.replace('BOOT_ID',BOOT).replace('RX_STAGE',rx).replace('WINDOWS_BUNDLE',win).replace('BUNDLE_SHA',bid[1]);need(len(base64.b64encode(code.encode('utf-16-le')))<28000,'PowerShell command length')''')
    compile(s,'fresh install host','exec');return s

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');r=load(P,RESUME,RESUME_SHA);p=P/HOST;s=patch_host(checked(p,HOST_SHA).decode())
    m=types.ModuleType('fresh_install');m.__file__=str(p);m.__dict__.update(fresh=fresh,resume_module=r,instrument=instrument,failfast=failfast);exec(compile(s,str(p),'exec'),m.__dict__);return m.main()
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

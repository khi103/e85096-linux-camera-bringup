#!/usr/bin/env python3
"""Stage verified offline GUI packages over the existing USB ACM, then approved local install.
No camera capture, WLAN change, role switch, reboot, service promotion or boot writes.
"""
import ast, base64, gzip, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tarfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BOOT='79725f8c-3ce3-4883-a7a1-7c0565979e36'
PRIOR='e850-headless-prepare-20261214-175305-9e5ec4.zip'
PRIOR_SHA='5dc57ddd3fcec4cc9b7f615aa30ebdca1f174bddbe06066b0d948c164a52230b'
PREFIX=[208991,'49e29f75bf7d5b6b629ff2a90a9340f738aca9c2452a059da8eaa83782d20ee8']
STATUS_SHA='4a5eb5f3cbc32ec47ac378afb9289c0c17b382eb52778f34a326106a839e5a7d'
COLOR='e850-color-live-trial.py'; COLOR_SHA='c9bb94b297acd1eced4db0e5d6651cc384bfe8adb98d1c5dfa9fdc0bf5618bc0'
BLOCK=98304

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):
    with p.open('rb') as f:return [p.stat().st_size,hashlib.file_digest(f,'sha256').hexdigest()]
def checked(p,h,cap):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+p.name);return b
def load_color(root):
    p=root/COLOR;checked(p,COLOR_SHA,65536);s=importlib.util.spec_from_file_location('color',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def inputs(c,root):
    raw,k=c.prior(root);p=root/PRIOR;checked(p,PRIOR_SHA,500000)
    with zipfile.ZipFile(p) as z:
        need(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'Result ZIP CRC/inventory')
        prev=z.read('kernel.kmsg');need([len(prev),sha(prev)]==PREFIX and b'CSIS_ERR_LOST_FS_VC' in prev and b'DTP detected' in prev,'Latest failure evidence differs')
        with zipfile.ZipFile(root/'e850-color-live-trial-20261214-171717-183352.zip') as zz:
            need(prev.startswith(zz.read('kernel.kmsg')),'Latest actual prefix differs')
        need(sha(gzip.decompress(z.read('dpkg-status.gz')))==STATUS_SHA,'Package baseline differs')
        j=json.loads(z.read('packages.json'));need(j['scope']=='HOST_DOWNLOAD_ONLY' and j['install_not_authorized'] is True and len(j['packages'])==133,'Package plan scope')
        need('0 upgraded, 133 newly installed, 0 to remove' in z.read('apt-plan.log').decode() and 'Download complete and in download only mode' in z.read('apt-download.log').decode(),'Prior package plan incomplete')
    files={}
    for d in j['packages']:
        n=d['name'];need(re.fullmatch(r'[A-Za-z0-9_.+%~:-]+\.deb',n) and n not in files and d['arch'] in ('arm64','all') and 0<d['bytes']<=32*1024*1024 and re.fullmatch(r'[0-9a-f]{64}',d['sha256']),'Package record invalid')
        files[n]=[d['bytes'],d['sha256']]
    need(sum(v[0] for v in files.values())==86357324,'Package total differs')
    folder=root/(Path(PRIOR).stem+'-packages')/'archives'
    need(folder.is_dir() and not folder.is_symlink(),'Keep previous packages folder')
    return raw,prev,files,folder

def bundle(folder,files,path):
    need(set(p.name for p in folder.glob('*.deb'))==set(files),'Package inventory differs')
    with tarfile.open(path,'x') as tar:
        for n,v in sorted(files.items()):
            p=folder/n;need(p.is_file() and not p.is_symlink() and ident(p)==v,'Package identity differs '+n)
            info=tarfile.TarInfo(n);info.size=v[0];info.mode=0o600
            with p.open('rb') as f:tar.addfile(info,f)
    return ident(path)

# This receiver only accepts an exact, previously verified package manifest.
# It uses a foreground ACM tty, one acknowledged block at a time, and restores
# the original terminal attributes in finally. No reboot or USB reconfiguration.
TRANSFER=r'''
import base64,select,tarfile,termios,tty

def unpack(path,dest,files):
    dest.mkdir(mode=0o700)
    with tarfile.open(path,'r:') as t:
        entries=t.getmembers();need(len(entries)==len(files) and set(x.name for x in entries)==set(files),'Tar inventory differs')
        for x in entries:
            need(x.isfile() and x.size==files[x.name][0],'Tar member differs '+x.name)
            p=dest/x.name
            with t.extractfile(x) as src,p.open('xb') as dst:shutil.copyfileobj(src,dst)
            need(ident(p)==files[x.name],'Package readback differs '+x.name)

def receive(mon):
    guard(mon);check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM role differs')
    need(ident('/var/lib/dpkg/status')[1]==STATUS_SHA,'dpkg status changed; do not install stale plan')
    need(shutil.disk_usage('/run').free>220*1024*1024,'Insufficient tmpfs for package staging')
    need(os.isatty(0) and os.isatty(1) and os.ttyname(0)=='/dev/ttyGS0' and os.ttyname(1)=='/dev/ttyGS0','Wrong receive tty')
    old=termios.tcgetattr(0);pending=bytearray();partial=STAGE/'packages.tar.partial';target=STAGE/'packages.tar';h=hashlib.sha256();offset=0
    def line():
        end=time.monotonic()+40
        while b'\n' not in pending:
            guard(mon);need(time.monotonic()<end,'Package RX idle timeout; no retry')
            if select.select([0],[],[],.25)[0]:
                b=os.read(0,65536);need(b,'ACM disconnected');pending.extend(b);need(len(pending)<=BLOCK*2,'Packet bound')
        pos=pending.index(10);data=bytes(pending[:pos]);del pending[:pos+1];return data
    try:
        tty.setraw(0,termios.TCSANOW)
        with partial.open('xb') as f:
            print('PACKAGE_RX_READY',flush=True)
            while offset<BUNDLE[0]:
                row=line().split(b' ',3);need(len(row)==4 and row[0]==b'E850_P' and row[1]==str(offset).encode(),'Packet sequence differs')
                data=base64.b64decode(row[3],validate=True);need(len(data)==min(BLOCK,BUNDLE[0]-offset) and hashlib.sha256(data).hexdigest().encode()==row[2],'Packet hash/length differs')
                f.write(data);h.update(data);offset+=len(data);guard(mon);print('PACKAGE_ACK '+str(offset),flush=True)
            need(not pending and h.hexdigest()==BUNDLE[1],'Archive digest differs');f.flush()
        partial.rename(target);need(ident(target)==BUNDLE,'Archive readback differs');unpack(target,STAGE/'debs',PKGS)
        guard(mon);state();env_after();filejson('package-result.json',{'boot':BOOT,'files':len(PKGS),'bundle':BUNDLE,'scope':'STAGED_TMPFS_ONLY'})
    finally:termios.tcsetattr(0,termios.TCSANOW,old)
    print('PACKAGE_RX_DONE '+BUNDLE[1],flush=True)

def preview_phase(mon):receive(mon)
'''

INSTALL=r'''
def apt_plan(text,names):
    need(not re.search(r'(?m)^Remv ',text),'APT removal plan')
    got=re.findall(r'(?m)^Inst ([^\s:]+)(?::arm64)? (.*)$',text)
    need(len(got)==len(names) and set(n for n,_ in got)==set(names) and all(not v.startswith('[') for _,v in got),'APT package plan differs/upgrade')

def preview_phase(mon):
    guard(mon);check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM role differs')
    need(ident('/var/lib/dpkg/status')[1]==STATUS_SHA,'dpkg baseline changed')
    need(shutil.disk_usage('/').free>=600*1024*1024,'Insufficient rootfs free space')
    folder=P(RX)/'debs';need(folder.is_dir() and not folder.is_symlink() and set(p.name for p in folder.iterdir())==set(PKGS),'Staged package inventory differs')
    names={};paths=[]
    for n,v in sorted(PKGS.items()):
        p=folder/n;need(ident(p)==v,'Package changed '+n);paths.append(str(p))
        fields=subprocess.check_output(['dpkg-deb','-f',str(p),'Package','Version','Architecture'],text=True,timeout=10)
        d=dict(x.split(': ',1) for x in fields.splitlines());need(d['Architecture'] in ('arm64','all') and d['Package'] not in names,'Package metadata differs');names[d['Package']]=d['Version']
    need(len(names)==133 and {'tigervnc-standalone-server','openbox','xterm','python3-tk'}<=set(names),'GUI plan closure differs')
    need(not any(re.match(r'(linux-image|linux-headers|u-boot|initramfs|systemd$|udev$|libc6$|openssh-server$|wpasupplicant$)',n) for n in names),'Unexpected boot/network package')
    audit=subprocess.run(['dpkg','--audit'],capture_output=True,text=True,timeout=20);need(audit.returncode==0 and not audit.stdout.strip() and not audit.stderr.strip(),'Existing dpkg problem')
    args=['apt-get','-o','Dir::Etc::sourcelist=/dev/null','-o','Dir::Etc::sourceparts=-','--no-download','--no-remove','--no-install-recommends','install']
    plan=subprocess.run(args[:1]+['-s']+args[1:]+paths,capture_output=True,text=True,timeout=90,env=dict(os.environ,LC_ALL='C'));(STAGE/'apt-plan.log').write_text(plan.stdout+plan.stderr);need(plan.returncode==0,'Offline target APT simulation failed');apt_plan(plan.stdout,names)
    guard(mon);wait_arm(mon);guard(mon);state();need(ident('/var/lib/dpkg/status')[1]==STATUS_SHA,'dpkg changed after approval')
    # No kill/retry of dpkg on timeout/fault; hold and retain logs until it exits.
    error=None;end=time.monotonic()+900
    with (STAGE/'apt-install.log').open('xb') as logf:
        child=subprocess.Popen(args[:1]+['-y']+args[1:]+paths,stdout=logf,stderr=subprocess.STDOUT,env=dict(os.environ,LC_ALL='C',DEBIAN_FRONTEND='noninteractive'))
        while child.poll() is None:
            try:guard(mon)
            except Exception as ex:
                if error is None:error=str(ex);print('HOLD: '+error+'; waiting for package transaction, no signal',flush=True)
            if time.monotonic()>end and error is None:error='Package transaction exceeded deadline';print('HOLD: '+error,flush=True)
            time.sleep(.5)
    need(error is None and child.returncode==0,'APT install STOP '+str(error)+' rc='+str(child.returncode));guard(mon)
    audit=subprocess.run(['dpkg','--audit'],capture_output=True,text=True,timeout=30);need(audit.returncode==0 and not audit.stdout.strip() and not audit.stderr.strip(),'dpkg audit after install')
    for n,v in names.items():
        row=subprocess.check_output(['dpkg-query','-W','-f=${db:Status-Status}\t${Version}',n],text=True,timeout=10);need(row=='installed\t'+v,'Installed version differs '+n)
    checks={}
    for label,args2 in [('vnc',['Xtigervnc','-version']),('openbox',['openbox','--version']),('tk_numpy',['/usr/bin/python3','-I','-c','import tkinter,numpy;print(tkinter.TkVersion,numpy.__version__)'])]:
        p=subprocess.run(args2,capture_output=True,text=True,timeout=15);checks[label]={'rc':p.returncode,'output':(p.stdout+p.stderr)[:4096]};need(p.returncode==0,label+' executable check failed')
    state();env_after();guard(mon);filejson('network-result.json',{'boot':BOOT,'scope':'GUI_PACKAGES_INSTALLED_NOT_DESKTOP_RUNNING','installed':len(names),'checks':checks,'root_free_bytes':shutil.disk_usage('/').free});print('GUI_PACKAGES_INSTALL_COMPLETE',flush=True)
'''

# Guard both workers using the exact previous live target source and prefix.
# The known historical DTP is preserved. New storage or camera-fatal messages stop.
EXTRA=r'''
_base_guard=guard
_new_offset=PREFIX_ID[0]
def guard(mon):
    global _new_offset
    _base_guard(mon)
    with log.open('rb') as f:
        f.seek(_new_offset);tail=f.read();_new_offset=f.tell()
    need(not re.search(rb'CSIS_ERR_LOST_FS_VC|DTP detected|EXT4-fs error|Buffer I/O error|blk_update_request.*I/O error|Unexpected interrupt latency',tail,re.I),'New CSI/storage fault; preserve state')
'''

def build(c,raw,files,bid,rx,install=False):
    a=raw.index('\ndef preview_phase(mon):');b=raw.index('\nstate();mon=Monitor()',a)
    s=raw[:a]+ '\n'+f'PKGS={files!r}\nBUNDLE={bid!r}\nBLOCK={BLOCK}\nRX={rx!r}\nSTATUS_SHA={STATUS_SHA!r}\n'+EXTRA+(INSTALL if install else TRANSFER)+raw[b:]
    s=c.once(s,"PREFIX_ID=[157014, 'f5ba421d74f6a1523353e6359a9c0631610065347aeabf6c8f471446af843832']",'PREFIX_ID='+repr(PREFIX))
    compile(s,'GUI install worker' if install else 'GUI RX worker','exec');return s.encode()

PS=r'''
try{
    OpenPort 20
    $p.WriteTimeout=40000
    $s=Query 'cat /proc/sys/kernel/random/boot_id'
    if($s -notmatch '(?m)^BOOT_ID$'){throw 'Boot changed'}
    $p.Write('python3 -I RX_STAGE/resume-run.py'+"`r")
    $s=ReadUntil '(?m)^PACKAGE_RX_READY\s*$' 90
    if($s -notmatch '(?m)^PACKAGE_RX_READY\s*$'){throw 'Receiver not ready'}
    $f=[IO.File]::OpenRead('WINDOWS_BUNDLE');$h=[Security.Cryptography.SHA256]::Create();$offset=[int64]0;$buf=New-Object byte[] 98304;$last=[int64]0
    try{
        while($offset -lt $f.Length){
            $wanted=[int][Math]::Min($buf.Length,$f.Length-$offset);$got=0
            while($got -lt $wanted){$n=$f.Read($buf,$got,$wanted-$got);if($n -le 0){throw 'Short package read'};$got+=$n}
            $digest=([BitConverter]::ToString($h.ComputeHash($buf,0,$got))).Replace('-','').ToLowerInvariant()
            $line='E850_P '+$offset+' '+$digest+' '+[Convert]::ToBase64String($buf,0,$got)+"`n"
            $p.Write($line);$offset+=$got
            $s=ReadUntil ('(?m)^PACKAGE_ACK '+$offset+'\s*$') 50
            if($s -notmatch ('(?m)^PACKAGE_ACK '+$offset+'\s*$')){throw 'Packet acknowledgement differs'}
            if(($offset-$last) -ge 4194304){Write-Output ('PACKAGE_BYTES '+$offset);$last=$offset}
        }
    }finally{$f.Dispose();$h.Dispose()}
    if($s -notmatch '(?m)^PACKAGE_RX_DONE BUNDLE_SHA\s*$'){$s=ReadUntil '(?m)^PACKAGE_RX_DONE BUNDLE_SHA\s*$' 180}
    if($s -notmatch '(?m)^PACKAGE_RX_DONE BUNDLE_SHA\s*$'){throw 'Archive completion missing'}
    Write-Output 'PACKAGE_TRANSFER_VERIFIED'
}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}
finally{if($p -and $p.IsOpen){$p.Close()}}
'''

def ps_code(common,rx,path,bid):
    need(re.fullmatch(r'/run/e850-headless-install-[0-9]{8}-[0-9]{6}-[0-9a-f]{6}-rx',rx),'Unsafe stage')
    need(path.parent.parent==P and re.fullmatch(r'e850-headless-install-[0-9]{8}-[0-9]{6}-[0-9a-f]{6}',path.parent.name) and path.name=='packages.tar','Unsafe bundle path')
    win='C:\\Users\\Public\\'+path.parent.name+'\\packages.tar'
    need('function OpenPort' in common and 'VID_1D6B&PID_0104' in common,'ACM helper contract differs')
    return common+PS.replace('BOOT_ID',BOOT).replace('RX_STAGE',rx).replace('WINDOWS_BUNDLE',win).replace('BUNDLE_SHA',bid[1])

def session(c,out,log,raw,prev,files,bid):
    p=P/c.PREV;m0=types.ModuleType('previous');m0.__file__=str(p);exec(compile(c.checked(p,c.PREV_SHA,65536),str(p),'exec'),m0.__dict__)
    net=m0.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
    a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda cmd,t=45:m.query(a,cmd,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    need(ov.confirm('STAGE-GUI','Authorize transfer of exact 133 downloaded packages to /run only over existing ACM. Keep DC/FTDI/cooling/physical recovery and ACM. No camera, Wi-Fi, boot or role change.'),'Staging approval absent')
    rx='/run/'+out.name+'-rx';src=build(c,raw,files,bid,rx);r15.stage_runner(e,q,rx,src)
    code=ps_code(a.PS_COMMON,rx,out/'packages.tar',bid);need(len(base64.b64encode(code.encode('utf-16-le')))<28000,'PowerShell command length')
    print('Transferring verified GUI packages; keep USB connected.',flush=True);rc,t=a.powershell(code,1800);need(rc==0 and 'PACKAGE_TRANSFER_VERIFIED' in t.splitlines(),'ACM transfer STOP; preserve partial; no retry')
    need(f.native(m,a,d,expected)==BOOT,'Boot changed');r=q('cat '+rx+'/package-result.json',30);rows=re.findall(r'(?ms)^\{\n.*?^\}',r);need(len(rows)==1 and json.loads(rows[0])=={'boot':BOOT,'files':133,'bundle':bid,'scope':'STAGED_TMPFS_ONLY'},'Staging result missing');(out/'staged.txt').write_text(r)
    if not ov.confirm('INSTALL-GUI','Authorize installing the exact 133 verified Debian GUI packages on p24, ~350 MB. No boot/firmware/network config or VNC exposure. Keep DC/ACM/recovery. Enter to keep only staged files.'):return
    stage='/run/'+out.name+'-install';unit=out.name+'-install.service';dest=out/'install';dest.mkdir();src=build(c,raw,files,bid,rx,True);net.jwrite(dest/'plan.json',{'source':sha(src),'boot':BOOT,'bundle':bid})
    try:
        r15.stage_runner(e,q,stage,src);net.launch(q,stage,unit,src);net.arm(q,stage)
        end=time.monotonic()+1000
        while time.monotonic()<end:
            st=off.status(q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30))
            if off.terminal(st):break
            time.sleep(10)
        rep=net.collect(q,promote,e,off,stage,unit,dest,env,'GUI_PACKAGES_INSTALL_COMPLETE');k=(dest/'kernel.kmsg').read_bytes();need(k.startswith(prev),'Log prefix differs');base.records(k);need(rep['boot']==BOOT and f.native(m,a,d,expected)==BOOT,'Boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d);print(rep,flush=True)
    except (Exception,KeyboardInterrupt):c.failure(q,stage,unit,dest);raise
    finally:
        for n in ('apt-plan.log','apt-install.log'):
            try:
                t=q(f'if test -f {stage}/{n}; then stat -c %s {stage}/{n}; sha256sum {stage}/{n}; else echo ABSENT; fi',30)
                if 'ABSENT' in t.splitlines():continue
                sizes=re.findall(r'(?m)^(\d+)\s*$',t);hs=re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',t);need(len(sizes)==len(hs)==1 and 0<int(sizes[0])<=2*1024*1024,'APT evidence bound');promote.read_file(e,q,stage+'/'+n,dest/n,int(sizes[0]),hs[0])
            except Exception as ex:(dest/(n+'.error')).write_text(str(ex))

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');out=P/('e850-headless-install-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();rc=0
    with (out/'session.log').open('xb') as log:
        try:
            c=load_color(P);raw,prev,files,folder=inputs(c,P);bid=bundle(folder,files,out/'packages.tar');(out/'bundle.json').write_text(json.dumps({'bundle':bid,'packages':files},indent=2)+'\n');session(c,out,log,raw,prev,files,bid)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve state; no retry/reset';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file() and not p.is_symlink() and p.name!='packages.tar':z.write(p,p.relative_to(out).as_posix())
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD: '+str(dst),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

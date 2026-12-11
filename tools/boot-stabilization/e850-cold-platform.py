#!/usr/bin/env python3
"""Verify saved CPU8 platform by an orderly shutdown and physical POWER only.
No U-Boot commands, saveenv, reset, module reload or RTC write.
"""
import fcntl,hashlib,io,json,os,re,subprocess,sys,termios,time,tty,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); PREFIX='e850-cold-platform-'
PROMOTE='e850-promote-platform-default.py'; PROMOTE_SHA='dfa517b63ab6dd92c4ad1bab67f2be1363aba9884572ed700dcc2c3eb1884adc'
PRIOR='e850-platform-default-20261212-020352-ba4cf1.zip'; PRIOR_SHA='0d78fc5520999b0b00077f794f5840c267e1a118cad2bd4380890466aa3e67a3'
INNER_SHA='48a426befd10cfc992063b6b9f75c518a6854bc4fa39af97bb11e1987692a12b'; KMSG_SHA='3700c6fb58ee0fd68cf452eec052326be96bd93d1d53908729ab89564f7f4be5'
ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'; BACKUP_SHA='27d113801b328dd24b11b37b81fe3f8c65ff3df0481b3d8a31ff20b46715a96f'
BOOT='a14592ab-421e-426a-8aa9-3a5a73070e1f'; LAST=1828
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'

def need(v,s):
    if not v:raise RuntimeError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<64*1024*1024,'Missing or unsafe input '+str(p)); b=p.read_bytes();need(sha(b)==h,'SHA differs '+str(p));return b

def prior(raw,promote,base,old,new,expected,required):
    need(sha(raw)==PRIOR_SHA,'Previous result identity differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and set(z.namelist())=={'after-boot1-env.bin','before-boot1-env.bin','before-write-boot1-env.bin','environment-plan.json','session.log','startup.kmsg','target-result.zip','uart.log'},'Prior archive integrity')
        before=z.read('before-boot1-env.bin');after=z.read('after-boot1-env.bin');k=z.read('startup.kmsg');inner=z.read('target-result.zip');plan=json.loads(z.read('environment-plan.json'));s=z.read('session.log').decode();u=z.read('uart.log').decode(errors='replace')
        need(sha(before)==BACKUP_SHA and before==z.read('before-write-boot1-env.bin') and sha(after)==ENV_SHA,'Saved environment evidence differs')
        need(plan=={'old':old,'new':new,'backup_sha256':BACKUP_SHA},'Saved environment plan differs')
        need('CPU8_SAVED_DEFAULT_AUTOMATIC_BOOT_PASS;' in s and 'CPU8_DEFAULT_SAVE_ACK' in u and 'AUTOMATIC_BOOT_UART_PASS;' in u,'Previous saved boot not established')
    need(promote.env_check(before,old)==[(0,3),(65536,4)] and promote.env_check(after,old,new)==[(0,5),(65536,4)],'Prior slots differ')
    need(sha(inner)==INNER_SHA and sha(k)==KMSG_SHA and [n for n,_ in base.records(k)]==list(range(LAST+1)),'Prior startup identity differs')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        need(z.testzip() is None and set(z.namelist())=={'result.json','e850-platform-startup.log','e850-platform-startup.kmsg'},'Prior inner CRC/members')
        r=json.loads(z.read('result.json'));s=z.read('e850-platform-startup.log').decode()
        need(r=={'boot':BOOT,'rc':0,'service':{'ActiveState':'active','ConditionResult':'yes','ExecMainStatus':'0','Result':'success','SubState':'exited'}} and z.read('e850-platform-startup.kmsg')==k,'Prior service result differs')
        need(re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)\s*$',s)==['e850_tmu_init_read']+list(required[:-1]),'Prior automatic module order differs')
    need(boot_evidence(u,expected),'Prior automatic UART evidence differs');return after

def boot_evidence(text,expected):
    i=text.rfind('U-Boot 2026.01-dirty')
    if i<0:return False
    s=text[i:].replace('\r','');s=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',s)
    args=re.findall(r'(?m)^\[\s*\d+\.\d+\].*?Kernel command line: (.*)$',s)
    return bool(re.search(r'^Loading Environment from MMC\.\.\. Reading from (?:redundant )?MMC\(0\)\.\.\. OK\s*$',s,re.M) and s.count('NOTICE:  LDFW Decryption success')>=5 and re.search(r'Hit any key to stop autoboot:\s*0(?:\s|$)',s) and all(re.search(r'^'+str(n)+r' bytes read in ',s,re.M) for n in (46926148,161412,2764600)) and re.search(r'^Starting kernel \.\.\.\s*$',s,re.M) and 'Linux version '+REL+' ' in s and args==[expected] and '[stage1-storage] Root identity matched: /dev/mmcblk0p24' in s and '[stage1-storage] Handing PID1 to /sbin/init (systemd)' in s and 'USB_STATE=CONFIGURED' in s and not re.search(r'^=>\s*|Kernel panic|E850_BOOT_LOAD_FAILED|E850_CORE STOP',s,re.M))

def shutdown_evidence(s):
    return all(x in s for x in ("Remounting '/' read-only",'All filesystems unmounted.','systemd-shutdown[1]: Powering off.','reboot: Power down'))

def poweroff_code(code,quote):
    old='sync && systemctl reboot`r';mark='ORDERLY_REBOOT_REQUEST_SENT';anchor='$p.Write("'+old+'")'
    need(code.count(anchor)==1 and code.count(mark)==1,'Previous PowerShell reboot contract differs')
    check="$id=Query 'cat /proc/sys/kernel/random/boot_id'; Write-Output $id; if($id -notmatch "+quote(r'(?m)^'+re.escape(BOOT)+r'\s*$')+"){throw 'Boot ID changed; no shutdown'}\n"
    code=code.replace(anchor,check+'$p.Write("sync && systemctl poweroff`r")',1).replace(mark,'ORDERLY_POWEROFF_REQUEST_SENT',1)
    need(code.count('systemctl poweroff`r')==1 and old not in code,'Shutdown transform differs');return code

def context():
    p=P/PROMOTE;promote=types.ModuleType('promote');promote.__file__=str(p);exec(compile(checked(p,PROMOTE_SHA),str(p),'exec'),promote.__dict__)
    ins,x,mf,new=promote.context();base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    env=prior(checked(P/PRIOR,PRIOR_SHA),promote,base,saved,new,expected,required)
    # Exact previous guard, now bound to the actual saved-default boot evidence.
    # target_guard's default boot argument was bound on definition: always pass it explicitly.
    promote.BOOT=BOOT;promote.LAST=LAST;promote.KMSG_SHA=KMSG_SHA
    return promote,ins,x,mf,new,env

def preflight(promote,ins,x,mf,new,env,result,suffix):
    base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    raw=promote.target_guard(ins,x,mf,result,suffix,BOOT,False)
    need(raw==env and promote.env_check(raw,saved,new)==[(0,5),(65536,4)],'Saved environment changed; no poweroff');a.note('CURRENT_SAVED_PLATFORM_AND_IDLE_PASS')

def worker(result):
    need(os.geteuid()==0 and result.parent.resolve()==P.resolve() and result.name.startswith(PREFIX) and result.is_dir() and not result.is_symlink(),'Invalid UART worker')
    promote,ins,x,mf,new,env=context();base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    with (result/'uart.log').open('xb') as a.LOG:
        a.host_guard();ctl.uart_guard(a,as_root=True);preflight(promote,ins,x,mf,new,env,result,'before-poweroff')
        code=poweroff_code(ctl.reboot_code(m,a,default,saved,'trial-debian'),m.ps_quote)
        fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);prev=termios.tcgetattr(fd)
        try:
            fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
            rc,t=a.powershell(code,65);need(rc==0 and 'ORDERLY_POWEROFF_REQUEST_SENT' in t,'Shutdown request not confirmed')
            t=a.read_uart(fd,35);need(shutdown_evidence(t),'Shutdown incomplete; do not force power cut')
            if 'SMP: failed to stop secondary CPUs' in t:a.note('SECONDARY_CPU_SHUTDOWN_WARNING; physical OFF confirmation mandatory')
            need(input('Confirm the board is physically OFF. Type OFF only if actually off: ').strip()=='OFF','Off not confirmed; no POWER request')
            a.note('Press POWER briefly ONCE now. Do not hold or repeat. UART receive-only; no boot commands.')
            t=a.read_uart(fd,180,lambda t:boot_evidence(t,expected));need(boot_evidence(t,expected),'Cold boot evidence incomplete; no retry')
            t+=a.read_uart(fd,15);need(boot_evidence(t,expected),'Cold boot failed after handover')
            a.note('COLD_POWER_UART_PASS; no host boot commands')
        finally:
            prev[2]&=~termios.HUPCL
            try:termios.tcsetattr(fd,termios.TCSANOW,prev);fcntl.ioctl(fd,termios.TIOCNXCL)
            finally:os.close(fd)

def session(result,log):
    promote,ins,x,mf,new,env=context();base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x;a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    a.host_guard();r20.uart_preflight(ctl,a);m.approve('Orderly shutdown and one physical POWER press. Confirm physical access, cooling, no camera/GPU app, FTDI recovery, closed Minicom. No U-Boot writes or forced power cut.','COLD-CPU8')
    r20.uart_preflight(ctl,a)
    # Interactive physical-OFF confirmation needs the original terminal stdin.
    subprocess.run(['sudo','-n','env','HOME='+str(Path.home()),'python3','-I',str(Path(__file__).resolve()),'--uart',str(result)],check=True)
    src=''.join(n+'='+repr(v)+'\n' for n,v in {'REL':REL,'EXPECTED':expected,'OLD_BOOT':BOOT,'ORDER':list(required[:-1])}.items())+ins.COLLECT;compile(src,'cold collector','exec')
    stage='/run/'+result.name+'-collect';t=ins.run_code(e,q,r15,stage,src.encode(),timeout=240);rows=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',t);rc=re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',t);need(len(rows)==len(rc)==1,'Cold result marker absent')
    raw=promote.read_file(e,q,stage+'/result.zip',result/'target-result.zip',int(rows[0][0]),rows[0][1])
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'Cold result CRC');r=json.loads(z.read('result.json'));a.note('COLD_AUTONOMOUS_RESULT '+json.dumps(r,sort_keys=True));need(r['rc']==int(rc[0])==0 and r['boot']!=BOOT,'Cold automatic service STOP')
    m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    raw=promote.target_guard(ins,x,mf,result,'after-power',r['boot'],True);need(raw==env and promote.env_check(raw,saved,new)==[(0,5),(65536,4)],'Saved env differs after cold boot')
    q('date -u; cat /sys/class/rtc/rtc0/date /sys/class/rtc/rtc0/time /sys/class/rtc/rtc0/hctosys 2>&1 || true');a.note('CPU8_COLD_POWER_AND_AUTONOMOUS_INIT_PASS; no host boot commands; RTC diagnostic only')

def main():
    if len(sys.argv)==3 and sys.argv[1]=='--uart':worker(Path(sys.argv[2]));return 0
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as e:
            msg='STOP: '+str(e)+'; no reset, forced power cut or retry';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file():z.write(p,p.name)
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);sys.exit(1)

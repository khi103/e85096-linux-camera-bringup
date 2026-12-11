#!/usr/bin/env python3
"""Back up the live saved environment; optionally promote the proven CPU8 profile.
Only U-Boot saveenv, never raw device writes. Explicit physical recovery approval.
"""
import hashlib,io,json,os,re,struct,subprocess,sys,termios,tty,fcntl,time,types,zipfile,zlib
from pathlib import Path
P=Path('/mnt/c/Users/Public'); PREFIX='e850-platform-default-'
INSTALL='e850-install-autonomous-trial.py'; INSTALL_SHA='515684eefcfd2f2f8c7f5b6027a923d0ca54cf127dd4476990d9310e6e1ca5de'
PRIOR='e850-autonomous-trial-20261212-014705-9c58b9.zip'; PRIOR_SHA='e0827ec22227fc1137d1a29ea94f2cd7512d9af6ad091172290baf84eb1439cd'
INNER_SHA='f0ff4e0c0fac8c3849f4bbadb31ee5e902ed7cb10e0d75bb8f5037629e98f003'; KMSG_SHA='db4d1882a00ae4b20d43edf333fdee7617ddf1279b51d9f213215ee6ebdaba34'; LAST=1828
BOOT='7a70b3bd-694f-4a37-9313-f4a5e883174a'; SERVICE='e850-platform.service'

def need(v,s):
    if not v: raise RuntimeError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<64*1024*1024,'Missing/invalid '+str(p));b=p.read_bytes();need(sha(b)==h,'SHA differs '+str(p));return b
def load(n,h):
    p=P/n;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m

def actual(raw,base,required):
    need(sha(raw)==PRIOR_SHA,'Prior outer archive identity')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and set(z.namelist())=={'deployment-manifest.json','session.log','target-result.zip','uart.log'},'Prior archive CRC/members')
        inner=z.read('target-result.zip');manifest=json.loads(z.read('deployment-manifest.json'));s=z.read('session.log').decode(errors='replace')
        need('AUTONOMOUS_VOLATILE_DRIVER_INIT_PASS;' in s and 'AUTONOMOUS_INSTALL_PASS; enabled but not started' in s,'Prior actual installation/boot evidence missing')
    need(sha(inner)==INNER_SHA,'Prior inner archive identity')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        need(z.testzip() is None and set(z.namelist())=={'result.json','e850-platform-startup.log','e850-platform-startup.kmsg'},'Prior inner CRC/members');r=json.loads(z.read('result.json'));k=z.read('e850-platform-startup.kmsg');log=z.read('e850-platform-startup.log').decode()
    need(r=={'boot':BOOT,'rc':0,'service':{'ActiveState':'active','ConditionResult':'yes','ExecMainStatus':'0','Result':'success','SubState':'exited'}},'Prior service result differs')
    need(re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)\s*$',log)==['e850_tmu_init_read']+list(required[:-1]) and 'AUTONOMOUS_DRIVER_INIT_PASS;' in log,'Prior module order differs')
    need(sha(k)==KMSG_SHA and [n for n,_ in base.records(k)]==list(range(LAST+1)),'Prior kmsg identity or range differs');return manifest,k

def slots(raw):
    need(len(raw)==131072,'Redundant environment length differs');out=[]
    for off in (0,65536):
        b=raw[off:off+65536]
        if struct.unpack_from('<I',b)[0]!=(zlib.crc32(b[5:])&0xffffffff):continue
        end=b[5:].find(b'\0\0');need(end>=0,'Environment missing terminator');d={}
        for item in b[5:5+end].split(b'\0'):
            k,sep,v=item.partition(b'=');need(sep and k and k not in d,'Malformed/duplicate environment');d[k]=v
        out.append((off,b[4],d))
    return out

def contains(slot,values):return all(slot[2].get(k.encode())==v.encode() for k,v in values.items())
def env_check(raw,old,new=None):
    ss=slots(raw);need(any(contains(s,old) for s in ss),'No CRC-valid saved fallback slot')
    if new is not None:need(any(contains(s,new) for s in ss) and any(contains(s,old) for s in ss),'Both new and old CRC-valid profiles not present')
    return [(s[0],s[1]) for s in ss]

def bootcmd_parts(cmd):
    a,sep,b=cmd.partition('; then ');need(sep and a and b and "'" not in cmd,'Unexpected bootcmd shape');parts=(a+'; then',b);need(all(len(x.encode('ascii'))<=100 for x in parts),'Bootcmd chunk exceeds bound');return parts

def set_bootcmd(a,fd,cmd,resume):
    keys=['p'+os.urandom(3).hex()+str(i) for i in range(2)]
    for k,v in zip(keys,bootcmd_parts(cmd)):
        resume.exact_marker(a.command(fd,'if test -z "${'+k+'}"; then echo PC_OK; else echo PC_BAD; fi'),'PC_OK','PC_BAD')
        a.command(fd,"setenv "+k+" '"+v+"'");need(a.read_env_value(a.command(fd,'printenv '+k),k)==v,'Bootcmd fragment mismatch')
    a.command(fd,'setenv bootcmd "${'+keys[0]+'} ${'+keys[1]+'}"');need(a.read_env_value(a.command(fd,'printenv bootcmd'),'bootcmd')==cmd,'Bootcmd reconstruction differs')
    for k in keys:a.command(fd,'setenv '+k)

def candidate(saved,resume):
    new=dict(saved);fs={n:(addr,size,crc) for addr,n,size,crc in resume.BOOT_FILES};need(set(fs)=={'Image-r3','ov5647.dtb','trial-initramfs.cpio.gz'},'Unexpected boot file set')
    for key,name in [('e850_dtb','ov5647.dtb'),('e850_initrd','trial-initramfs.cpio.gz')]:
        addr,size,_=fs[name];new[key]=f'ext4load mmc 0:18 {addr:x} /boot/e850-r3-tmu-trial/{name} && test "${{filesize}}" = {size:x}'
    need(saved['bootcmd'].count('0x254114')==1,'Saved bootcmd length anchor differs');new['bootcmd']=saved['bootcmd'].replace('0x254114','0x2a2f38');new['bootargs']=resume.ARGS
    need({k for k in new if saved[k]!=new[k]}=={'e850_dtb','e850_initrd','bootcmd','bootargs'},'Unexpected saved environment delta')
    for k in ('e850_dtb','e850_initrd'):
        need(len(("setenv "+k+" '"+new[k]+"'").encode('ascii'))<=150 and "'" not in new[k],'U-Boot command exceeds safe bound '+k)
    bootcmd_parts(new['bootcmd'])
    return new

# Exact previous state/monitor implementations, adapted to the new automatic boot.
def guard_source(base,expected,manifest,required,boot=BOOT,after=False):
    s=base.target_code(expected,required).decode();anchor='rows=[];children=[];rc=1;mon=None;result=';need(s.count(anchor)==1,'Target source boundary differs');s=s.split(anchor,1)[0]
    # Keep verified native state/temperature/module/idle checks; substitute the
    # installed deployment for obsolete /run files from the previous boot.
    s=s.replace('BOOT='+repr(base.BOOT),'BOOT='+repr(boot),1).replace('LAST=2053\n',f'LAST={LAST}\n',1).replace('KMSG_SHA='+repr(base.KMSG_SHA),'KMSG_SHA='+repr(KMSG_SHA),1)
    old="    need(ident(OLD/'fimc-is.ko')==[7640472,KO_SHA] and ident(OLD/'camera-run.py')==[57513,RUN_SHA] and ident(OLD/'result.zip')==[819072,INNER_SHA],'Previous stage identity differs')"
    need(s.count(old)==1,'Previous stage identity anchor differs');s=s.replace(old,'    installed()')
    old="    raw=(OLD/'kernel.kmsg').read_bytes();" # actual indent inside __init__
    need(s.count("raw=(OLD/'kernel.kmsg').read_bytes()") == 1,'Monitor source differs');s=s.replace("raw=(OLD/'kernel.kmsg').read_bytes()","raw=P('/run/e850-platform-startup.kmsg').read_bytes()",1)
    s+='\nMANIFEST='+repr(manifest)+'\nORDER='+repr(list(required[:-1]))+'\nAFTER='+repr(after)+'\n'
    s+=GUARD;compile(s,'promotion preflight','exec');return s.encode()

GUARD=r'''
def installed():
    dest=P('/opt/e850-platform');unit=P('/etc/systemd/system/e850-platform.service');link=unit.parent/'multi-user.target.wants'/unit.name
    need(dest.is_dir() and dest.resolve(strict=True)==dest and set(p.name for p in dest.iterdir())==set(MANIFEST)-{unit.name},'Installed service inventory differs')
    for n,v in MANIFEST.items():need(ident(unit if n==unit.name else dest/n)==v,'Installed identity differs '+n)
    need(link.is_symlink() and link.resolve(strict=True)==unit,'Enable link differs')
    r=subprocess.run(['systemctl','show',unit.name,'-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus','-p','ConditionResult'],capture_output=True,text=True,timeout=10)
    need(r.returncode==0 and dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainStatus':'0','ConditionResult':'yes'},'Automatic service not successful')
    s=read('/run/e850-platform-startup.log');need(re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)\s*$',s)==['e850_tmu_init_read']+ORDER and 'AUTONOMOUS_DRIVER_INIT_PASS;' in s,'Automatic initialization log differs')
    need(all(P(n).is_char_device() for n in ('/dev/fb0','/dev/mali0','/dev/video102','/dev/video214')),'Expected device absent')
    for p in P('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            for f in (p/'fd').iterdir():
                try:d=os.readlink(f)
                except FileNotFoundError:continue
                need(not d.startswith('/dev/mali') and d!='/dev/fb0','GPU/display application active '+d)
        except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue

def backup():
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','MMC boot1 identity/RO differs')
    need(P('/dev/mmcblk0boot1').is_block_device(),'No boot1 block device')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:raw=f.read(131072)
    need(len(raw)==131072,'Short environment read')
    with (STAGE/'boot1-env.bin').open('xb') as f:f.write(raw)
    print('ENV_BACKUP',len(raw),hashlib.sha256(raw).hexdigest(),flush=True)

state()
if AFTER:
    # New boot has its own service log; use it as a fresh sequence anchor,
    # never compare its timestamps/records to the previous boot.
    k=P('/run/e850-platform-startup.kmsg').read_bytes();rows=split(k)
    need(rows and rows[0][0]==0,'New startup log absent')
    for n,b in rows:
        msg=b.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace');need(not(re.search(FAULT,msg,re.I) and not re.search(BENIGN,msg)),'New startup kernel fault '+str(n))
    # The existing service itself proved contiguous non-clearing records.
    with (STAGE/'startup.kmsg').open('xb') as f:f.write(k)
    print('NEW_STARTUP_KMSG',len(k),hashlib.sha256(k).hexdigest(),flush=True)
else:
    mon=Monitor()
    try:mon.drain();state();mon.drain()
    finally:mon.close()
backup();print('DEFAULT_GUARD_PASS',flush=True)
'''

def context():
    ins=load(INSTALL,INSTALL_SHA);x=ins.context();base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    mf,_=actual(checked(P/PRIOR,PRIOR_SHA),base,required);need(mf=={n:[len(v),sha(v)] for n,v in deploy.items()},'Installed manifest source differs');new=candidate(saved,resume)
    need(expected==default.PREFIX+new['bootargs'],'Service boot profile differs');return ins,x,mf,new

def read_file(e,q,remote,local,size,h):
    need(0<size<=8*1024*1024,'Evidence size bound')
    with local.open('xb') as f:
        for off in range(0,size,e.CHUNK):
            n=min(e.CHUNK,size-off);f.write(e.chunk(q(e.cmd(e.GET,remote,off,n),120),off,n))
    raw=local.read_bytes();need(len(raw)==size and sha(raw)==h,'Transferred evidence mismatch');return raw

def target_guard(ins,x,mf,result,suffix,boot=BOOT,after=False):
    base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    stage='/run/'+result.name+'-'+suffix;q=lambda c,t=45:m.query(a,c,t)
    src=guard_source(base,expected,mf,required,boot,after);t=ins.run_code(e,q,r15,stage,src,timeout=120);ins.assert_rc(t,'DEFAULT_GUARD_PASS')
    rows=re.findall(r'(?m)^ENV_BACKUP (\d+) ([0-9a-f]{64})\s*$',t);need(len(rows)==1 and rows[0][0]=='131072','Backup marker absent');raw=read_file(e,q,stage+'/boot1-env.bin',result/(suffix+'-boot1-env.bin'),131072,rows[0][1])
    if after:
        rows=re.findall(r'(?m)^NEW_STARTUP_KMSG (\d+) ([0-9a-f]{64})\s*$',t);need(len(rows)==1,'New startup kmsg marker absent');read_file(e,q,stage+'/startup.kmsg',result/'startup.kmsg',int(rows[0][0]),rows[0][1])
    return raw

def configure(x,fd,new):
    base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    m.uart_gate(a,fd,saved)
    # Candidate is the exact DTB/initramfs already booted successfully, not a
    # freshly generated artifact. Validate loaded bytes, then raw PSCI properties.
    for addr,name,size,crc in resume.BOOT_FILES:
        need(m.BOOT[name][0]==size and str(m.BOOT[name][1]).lower()==crc,'Boot kit differs '+name)
        path='/boot/Image-r3' if name=='Image-r3' else '/boot/e850-r3-tmu-trial/'+name
        t=a.command(fd,f'ext4load mmc 0:18 {addr:x} {path}',60);need(re.search(r'\b'+str(size)+r' bytes read\b',t),'Load size differs '+name);a.check_crc(a.command(fd,f'crc32 {addr:x} {size:x}'),addr,size,crc)
    resume.configure_args(a,fd,new['bootargs'])
    for i,v in enumerate((0,1,2,3,0x100,0x101,0x102,0x103)):
        t=a.command(fd,f'fdt print /cpus/cpu@{i:04d} reg').replace('\r','');need(re.findall(r'(?m)^reg = <0x00000000 0x([0-9a-fA-F]{8})>\s*$',t)==[f'{v:08x}'],'Stored DTB CPU map differs')
    for k in ('e850_dtb','e850_initrd'):
        cmd="setenv "+k+" '"+new[k]+"'";need(len(cmd.encode('ascii'))<=150,'Command too long');a.command(fd,cmd);need(a.read_env_value(a.command(fd,'printenv '+k),k)==new[k],'Candidate readback differs '+k)
    set_bootcmd(a,fd,new['bootcmd'],resume)
    for k in new:
        if k!='bootargs':need(a.read_env_value(a.command(fd,'printenv '+k),k)==new[k],'Unexpected variable change '+k)
    # Exact bootargs equality already established by the short verified scratch
    # comparisons, before changing only the three non-bootargs variables.
    resume.exact_marker(a.command(fd,'if fdt get value e850_resume_check /chosen bootargs; then echo FC_OK; else echo FC_BAD; fi'),'FC_OK','FC_BAD')
    resume.exact_marker(a.command(fd,'if test "${e850_resume_check}" = "${bootargs}"; then echo FDT_OK; else echo FDT_BAD; fi'),'FDT_OK','FDT_BAD');a.command(fd,'setenv e850_resume_check')
    a.note('DEFAULT_CANDIDATE_CRC_CPU_MAP_AND_ENV_PASS; prior fallback files unchanged')
    t=a.command(fd,'saveenv',60);need(re.search(r'Saving Environment to MMC\.\.\. Writing to (?:redundant )?MMC\(0\)\.\.\. OK',t) and not re.search(r'fail|error|unable',t,re.I),'Saveenv not confirmed; no retry/reset');a.note('CPU8_DEFAULT_SAVE_ACK')
    # U-Boot reset, not a forced Linux reset. No input to autoboot countdown.
    a.send(fd,'reset\r');t=a.read_uart(fd,240,lambda t:m.kernel_end(t,'boot'));m.kernel_ok(t)
    need('Loading Environment from MMC' in t and 'Starting kernel' in t,'Saved automatic boot not observed');a.note('AUTOMATIC_BOOT_UART_PASS; no host booti')

def worker(result):
    need(os.geteuid()==0 and result.parent.resolve()==P.resolve() and result.name.startswith(PREFIX) and result.is_dir() and not result.is_symlink(),'Invalid worker')
    ins,x,mf,new=context();base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    with (result/'uart.log').open('xb') as a.LOG:
        a.host_guard();ctl.uart_guard(a,as_root=True);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
        raw=target_guard(ins,x,mf,result,'before-write');env_check(raw,saved);need(raw==(result/'before-boot1-env.bin').read_bytes(),'Saved environment changed after approval');a.note('CURRENT_ENV_BACKUP_AND_RECHECK_PASS')
        fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);prev=termios.tcgetattr(fd)
        try:
            fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
            b.reboot_code=lambda helper:ctl.reboot_code(m,helper,default,saved,'trial-debian');b.wait_reboot(a,fd);configure(x,fd,new)
        finally:
            prev[2]&=~termios.HUPCL
            try:termios.tcsetattr(fd,termios.TCSANOW,prev);fcntl.ioctl(fd,termios.TIOCNXCL)
            finally:os.close(fd)

def session(result,log,run):
    ins,x,mf,new=context();base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x;a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    need(m.installed(a,kit['full'],sha(json.dumps(kit['delta'],sort_keys=True).encode())),'Installed boot kit differs')
    raw=target_guard(ins,x,mf,result,'before');a.note('ENV_BACKUP_CRC_VALID_SLOTS '+json.dumps(env_check(raw,saved)))
    (result/'environment-plan.json').write_text(json.dumps({'old':saved,'new':new,'backup_sha256':sha(raw)},sort_keys=True,indent=2));a.note('DEFAULT_PLAN_AND_CURRENT_BACKUP_READY; NOT SAVED')
    if not run:return
    m.approve('Persist ONLY four U-Boot environment variables to redundant boot1 environment. Full eMMC recovery NOT established. Confirm actual physical recovery access, cooling, FTDI, Minicom closed, and local backup retained. One orderly Linux reboot to U-Boot, one saveenv, then automatic U-Boot reset boot. No raw writes.','SAVE-CPU8-DEFAULT')
    r20.uart_preflight(ctl,a);m.child(['sudo','-n','env','HOME='+str(Path.home()),'python3','-I',Path(__file__).resolve(),'--uart',result],log)
    # Wait for the new automatic service, using the already proven collector.
    collect=''.join(n+'='+repr(v)+'\n' for n,v in {'REL':base.REL,'EXPECTED':expected,'OLD_BOOT':BOOT,'ORDER':list(required[:-1])}.items())+ins.COLLECT;compile(collect,'cold result collector','exec')
    stage='/run/'+result.name+'-collect';t=ins.run_code(e,q,r15,stage,collect.encode(),timeout=240);rows=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',t);rc=re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',t);need(len(rows)==len(rc)==1,'No result archive marker');raw=read_file(e,q,stage+'/result.zip',result/'target-result.zip',int(rows[0][0]),rows[0][1]);
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'New automatic result CRC');r=json.loads(z.read('result.json'));a.note('AUTONOMOUS_ACTUAL_RESULT '+json.dumps(r,sort_keys=True));need(r['rc']==int(rc[0])==0 and r['boot']!=BOOT,'Automatic init STOP; do not retry')
    # Native state is evaluated against the original *trial* saved dictionary;
    # trial_args yields the proven exact CPU8 cmdline, not a second selector.
    m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    raw=target_guard(ins,x,mf,result,'after',r['boot'],True);a.note('SAVED_ENV_READBACK_SLOTS '+json.dumps(env_check(raw,saved,new)));a.note('CPU8_SAVED_DEFAULT_AUTOMATIC_BOOT_PASS; physical POWER test NOT RUN')

def main():
    if len(sys.argv)==3 and sys.argv[1]=='--uart':worker(Path(sys.argv[2]));return 0
    need(os.geteuid()!=0 and sys.argv[1:] in (['--prepare'],['--run']),'Ordinary WSL user --prepare or --run');result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log,sys.argv[1]=='--run')
        except (Exception,KeyboardInterrupt) as e:
            msg='STOP: '+str(e)+'; no repeat saveenv/reset or forced power cut';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    # Raw environment backup is private operator recovery evidence, not for GitHub.
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file():z.write(p,p.name)
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);sys.exit(1)

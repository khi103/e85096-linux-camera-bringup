#!/usr/bin/env python3
"""STEP38: promote verified r3 only; backup, gated saveenv, reset and POWER."""
import hashlib, importlib.util, inspect, os, re, sys, time, fcntl, termios, tty, shutil, subprocess
from pathlib import Path
P=Path('/mnt/c/Users/Public')
R2='5.10.157-debian-r2-g3b6b9ca51034-dirty'
R3=R2.replace('-r2-','-r3-')
PRIOR='e850-r3-args-test-20261208-162117-c353d9.log'
PRIOR_SHA='705c3535bf84a31c0ce03270cb41b0d3bcabca4bcd198c1948ebbc6c4249c1a3'
PREFIX='stack_depot_disable=on kasan.stacktrace=off kvm-arm.mode=protected cgroup_disable=pressure cgroup.memory=nokmem '

def need(ok,msg):
    if not ok: raise RuntimeError(msg)

def verified(name,h):
    p=P/name;raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==h,'Identity mismatch: '+name);return raw

def load(name,h):
    verified(name,h);s=importlib.util.spec_from_file_location(name.replace('-','_'),P/name)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def once(s,old,new):
    need(s.count(old)==1,'Helper anchor mismatch: '+old[:80]);return s.replace(old,new,1)

def baseline(a):
    v=dict(a.VARS)
    v['e850_kernel']=v['e850_kernel'].replace('/boot/Image ','/boot/Image-r2 ')
    v['e850_initrd']=v['e850_initrd'].replace('/boot/initramfs-e850-storage-identityfix.cpio.gz','/boot/initramfs-r2-early.cpio.gz').replace('23a6ca','2532be')
    v['bootcmd']=v['bootcmd'].replace('0x23a6ca','0x2532be')
    v['bootargs']=' '.join(a.ARGS)
    need(v['bootargs'].split().count('dummy_hcd.num=0')==1,'Wrong old bootargs')
    return v

def desired(a,e):
    v=dict(a.VARS)
    for key,(addr,size,crc,path) in zip(('e850_kernel','e850_dtb','e850_initrd'),e.FILES):
        v[key]=f'ext4load mmc 0:18 {addr:x} {path} && test "${{filesize}}" = {size:x}'
    v['bootcmd']=once(v['bootcmd'],'0x2532be',f'0x{e.SIZE:x}')
    v['bootargs']=' '.join(x for x in v['bootargs'].split() if x!='dummy_hcd.num=0')
    need({k for k in v if v[k]!=a.VARS[k]}=={'e850_kernel','e850_initrd','bootcmd','bootargs'},'Unexpected environment delta')
    return v

def exact_cmdline(t,args):
    cmd=[x for x in t.splitlines() if x.startswith('stack_depot_disable=')]
    return len(cmd)==1 and cmd[0].strip()==PREFIX+args

def backup(d,a):
    s=inspect.getsource(d.backup)
    s=once(s,R2,R3)
    s=once(s,"for k in ('bootcmd','e850_kernel','e850_initrd','e850_fdt')","for k in a.VARS")
    exec(compile(s,'<verified r3 backup>','exec'),d.__dict__);d.backup(a)

def preflight(r,a,new):
    old=r.R2
    try:r.R2=R3;r.preflight(a)
    finally:r.R2=old
    q='cat /proc/cmdline; sha256sum /boot/Image-r2 /boot/initramfs-r2-early.cpio.gz; test -d /lib/modules/'+R2
    ps=a.PS_COMMON+"\ntry{OpenPort 15\n$s=Query '"+q+"'\nWrite-Output $s\n}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}\nfinally{if($p -and $p.IsOpen){$p.Close()}}\n"
    rc,t=a.powershell(ps,80);need(rc==0 and exact_cmdline(t,new['bootargs']),'Live corrected r3 command line mismatch')
    for h,n in [('338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b','Image-r2'),('647a06150171801ac5368a98feafb3aee2bfe6d8f1b365cdb0938cbde4451742','initramfs-r2-early.cpio.gz')]:
        need(re.search(r'(?m)^'+h+r'\s+/boot/'+re.escape(n)+r'\s*$',t),'Fallback file mismatch: '+n)
    a.note('R3_LIVE_AND_R2_FALLBACK_PASS')

def configure(a,e,fd,new):
    a.verify_version(fd);a.check_layout(a.command(fd,'bdinfo'))
    need('mmc0(part 0) is current device' in a.command(fd,'mmc dev'),'Wrong MMC area')
    t=a.command(fd,'mmc info');need('mmc@12100000' in t and 'DP6DAB' in t and re.search(r'Rd Block Len:\s*512\b',t),'Wrong MMC')
    need(re.search(r'^\s*24\s+0x0*88b010\s+0x0*747bfaf\s+"userdata"\s*$',a.command(fd,'mmc part'),re.M|re.I),'Wrong p24')
    for k,v in a.VARS.items():need(a.read_env_value(a.command(fd,'printenv '+k),k)==v,'Saved r2 baseline changed: '+k)
    for k in ('e850_kernel','e850_initrd','bootcmd','bootargs'):a.set_and_verify(fd,k,new[k])
    for key,(addr,size,crc,path) in zip(('e850_kernel','e850_dtb','e850_initrd'),e.FILES):
        t=a.command(fd,'if run '+key+'; then echo E850_LOAD_PASS; else echo E850_LOAD_FAIL; fi',60)
        need(re.search(r'(?m)^E850_LOAD_PASS\s*$',t) and re.search(r'\b'+str(size)+r' bytes read\b',t),'Load guard: '+key)
        a.check_crc(a.command(fd,f'crc32 {addr:x} {size:x}'),addr,size,crc)
    a.ARGS=[new['bootargs']]
    need(re.search(r'(?m)^E850_FDT_PASS\s*$',a.command(fd,'if run e850_fdt; then echo E850_FDT_PASS; else echo E850_FDT_FAIL; fi')),'FDT guard')
    a.verify_header(a.command(fd,'fdt header'));a.verify_fdt_args(a.command(fd,'fdt print /chosen bootargs'))
    a.verify_env(a.command(fd,'printenv bootargs fdt_high initrd_high'))
    for k,v in new.items():need(a.read_env_value(a.command(fd,'printenv '+k),k)==v,'Candidate mismatch: '+k)
    a.note('R3_DEFAULT_REHEARSAL_PASS; only four environment variables changed in RAM')
    need(input('Persist r3 boot1 environment only. Full eMMC recovery NOT established. Type SAVE-R3: ')=='SAVE-R3','Not approved; no saveenv')
    t=a.command(fd,'saveenv',60)
    need(re.search(r'Saving Environment to MMC\.\.\. Writing to (?:redundant )?MMC\(0\)\.\.\. OK',t) and not re.search(r'fail|error|unable',t,re.I),'saveenv not confirmed; no retry/reset')
    a.note('R3_ENV_SAVE_ACK')

def automatic(t,e,r,d,new):
    if not d.automatic(t,e):return False
    s=t[t.rfind('U-Boot 2026.01-dirty'):]
    cmds=re.findall(r'(?m)^\[\s*\d+\.\d+\].*?Kernel command line: (.*)$',s)
    return len(cmds)==1 and cmds[0].strip()==PREFIX+new['bootargs'] and r.clean_evidence(s)

def runtime(e,a,b):
    original=b.runtime
    try:e.runtime(a,b)
    finally:b.runtime=original

def main():
    need(os.geteuid()==0 and not sys.argv[1:],'Run sudo preserving HOME, no arguments')
    r=load('e850-r3-test.py','8610119621d88a068da9ec1d9e3e3feef89643b5408533bc922a20418313f578');e=r.prepare();b,a=e.load()
    d=load('e850-early-default.py','af342b129c02fe7a02ce561acdb57d6b553f2f9786c58e882a43cc6472abae25')
    k=load('e850-r2-default.py','4e7b65045e3cfd4a9f8cfcb221443fc197ab1b5808fe60841d6560622670c49f')
    c=load('e850-r2-cold.py','3f159478eba9bd2be6d58bc3b2a092f3d3d631dbf415a0b4236d037fd0d90104')
    path=P/('e850-r3-default-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        try:
            a.note('LOG: '+str(path));prior=verified(PRIOR,PRIOR_SHA).decode(errors='replace')
            a.VARS=baseline(a);new=desired(a,e)
            need('[HOST] STEP37B_R3_BOOTARGS_PASS;' in prior and '[HOST] STOP:' not in prior and exact_cmdline(prior,new['bootargs']),'Prior trial evidence missing')
            a.host_guard();preflight(r,a,new)
            p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
            need(any((x/'idVendor').is_file() and (x/'idProduct').is_file() and (x/'idVendor').read_text().strip()=='0403' and (x/'idProduct').read_text().strip()=='6001' for x in (p,*p.parents)),'Wrong FTDI UART')
            need(shutil.which('fuser'),'fuser missing');q=subprocess.run(['fuser',a.PORT],capture_output=True,text=True);need(q.returncode==1 and not q.stdout.strip() and not q.stderr.strip(),'UART busy; close Minicom')
            need(input('Back up current r2 environment and reboot. With lab approval and physical recovery access type PREPARE-R3: ')=='PREPARE-R3','Not approved')
            backup(k,a)
            old_code=b.reboot_code;b.reboot_code=lambda helper:once(old_code(helper),r'5\.10\.157-debian-g3b6b9ca51034-dirty$',re.escape(R3)+'$')
            fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);old=termios.tcgetattr(fd)
            try:
                fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
                b.wait_reboot(a,fd);configure(a,e,fd,new)
                a.send(fd,'reset\r');t=a.read_uart(fd,100)
                need(automatic(t,e,r,d,new),'Saved r3 auto boot not confirmed; do not repeat saveenv')
                runtime(e,a,b);a.note('STEP38_R3_DEFAULT_PASS')
                if input('For orderly poweroff and POWER-only boot type COLD-R3 (Enter skips): ')!='COLD-R3':a.note('COLD_TEST_SKIPPED');return 0
                code=once(a.PS_SHUTDOWN,'test -f /EFI/firmware/ldfw.bin && test -f /boot/initramfs-e850-storage-identityfix.cpio.gz','test $(uname -r) = '+R3+' && test -f /boot/Image-r3 && test -f /boot/initramfs-r3.cpio.gz && test -c /dev/rtc0')
                rc,t=a.powershell(code,65);need(rc==0 and 'ORDERLY_POWEROFF_REQUEST_SENT' in t,'Shutdown request not confirmed')
                need(c.shutdown_evidence(a.read_uart(fd,15)),'Shutdown incomplete; no forced cut')
                need(input('Confirm physically OFF. Type OFF only if actually off: ')=='OFF','Off not confirmed')
                a.note('Press POWER once now. UART receive-only; keep cables connected.')
                t=a.read_uart(fd,120);need(automatic(t,e,r,d,new),'Cold r3 boot not confirmed; no retry')
                runtime(e,a,b);a.note('STEP38_COLD_R3_PASS; no host boot commands')
            finally:
                old[2]&=~termios.HUPCL
                try:termios.tcsetattr(fd,termios.TCSANOW,old);fcntl.ioctl(fd,termios.TIOCNXCL)
                finally:os.close(fd)
        except (Exception,KeyboardInterrupt) as ex:a.note('STOP: '+str(ex)+'; no retry or forced power cut');return 1
        finally:a.note('UPLOAD ONLY: '+str(path))
    return 0

if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP: '+str(ex),file=sys.stderr);sys.exit(1)

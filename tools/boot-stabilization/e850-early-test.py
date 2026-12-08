#!/usr/bin/env python3
"""STEP33: one-time boot of installed early-RTC archive. Never saveenv."""
import fcntl, hashlib, importlib.util, os, re, shutil, subprocess, sys, termios, time, tty
from pathlib import Path
P=Path('/mnt/c/Users/Public')
B=Path.home()/'soc-project/linux510-out-base'
REL='5.10.157-debian-r2-g3b6b9ca51034-dirty'
ARC='/boot/initramfs-r2-early.cpio.gz'
SIZE=2437822
SHA='647a06150171801ac5368a98feafb3aee2bfe6d8f1b365cdb0938cbde4451742'
FILES=[(0x80000000,46926148,'c7fbcc92','/boot/Image-r2'),(0x8c000000,161412,'8c6182ea','/boot/e850-storage-disabled.dtb'),(0x8c300000,SIZE,'b69cf007',ARC)]

def need(ok,msg):
    if not ok:raise RuntimeError(msg)

def load():
    p=P/'e850-r2-test.py'
    need(hashlib.sha256(p.read_bytes()).hexdigest()=='7ff2311f36106378f4dbfa3d5d4b0052cc0e32d53286c934f881494da194ebe8','Prior test helper changed')
    s=importlib.util.spec_from_file_location('r2_test',p);b=importlib.util.module_from_spec(s);s.loader.exec_module(b);return b,b.load_helper()

def boot_evidence(t):
    # Actual UART kernel lines only; the RTC marker must precede PID1 handover.
    m=re.search(r'(?m)^\[\s*\d+\.\d+\].*\[stage1-storage\] EARLY RTC RESTORED: (\d+)\s*$',t)
    h=t.find('[stage1-storage] Handing PID1 to /sbin/init (systemd)')
    return bool(m and 1796705153<=int(m[1])<=int(time.time())+120 and h>m.end() and 'Linux version '+REL+' ' in t and '[stage1-storage] Root identity matched: /dev/mmcblk0p24' in t and not re.search(r'EARLY RTC FAIL:|Kernel panic',t))

def preflight(a):
    q='cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r; cat /sys/class/rtc/rtc0/hctosys; sha256sum '+ARC+'; cat /sys/class/rtc/rtc0/since_epoch'
    ps=a.PS_COMMON+"\ntry{OpenPort 15\n$s=Query '"+q+"'\nWrite-Output $s\n}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}\nfinally{if($p -and $p.IsOpen){$p.Close()}}\n"
    rc,t=a.powershell(ps,80)
    need(rc==0 and re.search(r'(?m)^systemd\s*$',t) and re.search(r'(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)',t) and re.search(r'(?m)^'+re.escape(REL)+r'\s*$',t) and re.search(r'(?m)^1\s*$',t) and re.search(r'(?m)^'+SHA+r'\s+'+re.escape(ARC)+r'\s*$',t),'Live RTC/archive preflight failed')
    e=re.findall(r'(?m)^(\d{10})\s*$',t);need(len(e)==1 and abs(int(e[0])-time.time())<=120,'RTC clock differs from host by more than 120 seconds')
    a.note('EARLY_PREFLIGHT_PASS')

def candidate_boot(a,fd):
    a.verify_version(fd);a.check_layout(a.command(fd,'bdinfo'))
    need('mmc0(part 0) is current device' in a.command(fd,'mmc dev'),'Wrong MMC area')
    t=a.command(fd,'mmc info');need('mmc@12100000' in t and 'DP6DAB' in t and re.search(r'Rd Block Len:\s*512\b',t),'Wrong MMC device')
    need(re.search(r'^\s*24\s+0x0*88b010\s+0x0*747bfaf\s+"userdata"\s*$',a.command(fd,'mmc part'),re.M|re.I),'Wrong p24')
    baseline=dict(a.VARS)
    baseline['e850_kernel']=baseline['e850_kernel'].replace('/boot/Image ','/boot/Image-r2 ')
    baseline['e850_initrd']=baseline['e850_initrd'].replace('/boot/initramfs-e850-storage-identityfix.cpio.gz','/boot/initramfs-r2.cpio.gz').replace('23a6ca','23a863')
    baseline['bootcmd']=baseline['bootcmd'].replace('0x23a6ca','0x23a863')
    for k,v in baseline.items():need(a.read_env_value(a.command(fd,'printenv '+k),k)==v,'Saved r2 baseline changed: '+k)
    a.verify_env(a.command(fd,'printenv bootargs fdt_high initrd_high'))
    for addr,size,crc,path in FILES:
        t=a.command(fd,f'ext4load mmc 0:18 {addr:x} {path}',60)
        need(re.search(r'\b'+str(size)+r' bytes read\b',t),'Size mismatch: '+path)
        a.check_crc(a.command(fd,f'crc32 {addr:x} {size:x}'),addr,size,crc)
    need(re.search(r'(?m)^E850_FDT_PASS\s*$',a.command(fd,'if run e850_fdt; then echo E850_FDT_PASS; else echo E850_FDT_FAIL; fi')),'FDT setup failed')
    a.verify_header(a.command(fd,'fdt header'));a.verify_fdt_args(a.command(fd,'fdt print /chosen bootargs'))
    a.note('EARLY_FILES_CRC_PASS; no saveenv')
    a.send(fd,f'booti 0x80000000 0x8c300000:0x{SIZE:x} 0x8c000000\r')
    t=a.read_uart(fd,85)
    need(boot_evidence(t),'RTC before systemd not confirmed; existing r2 default unchanged')
    a.note('EARLY_RTC_UART_PASS')

def runtime(a,b):
    b.runtime(a)
    q='test -L /sys/bus/platform/devices/s2mpu12-rtc/driver && test -c /dev/rtc0 && test "$(readlink -f /sys/class/rtc/rtc0/device)" = "$(readlink -f /sys/bus/platform/devices/s2mpu12-rtc)" && test "$(cat /sys/class/rtc/rtc0/hctosys)" = 1 && echo RTC_BIND_HCTOSYS_PASS && echo RTC_EPOCH=$(cat /sys/class/rtc/rtc0/since_epoch) && echo SYSTEM_EPOCH=$(date -u +%s)'
    ps=a.PS_COMMON+"\ntry{OpenPort 15\n$s=Query '"+q+"'\nWrite-Output $s\n$s=Query 'timedatectl status; dmesg | grep -Ei \"EARLY RTC|Handing PID1|System time before build time|regulatory.db|initial console\"; journalctl -b -u systemd-journald --no-pager -n 20; true'\nWrite-Output $s\n}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}\nfinally{if($p -and $p.IsOpen){$p.Close()}}\n"
    rc,t=a.powershell(ps,100);need(rc==0 and re.search(r'(?m)^RTC_BIND_HCTOSYS_PASS\s*$',t),'RTC runtime binding not confirmed')
    r=re.search(r'(?m)^RTC_EPOCH=(\d+)\s*$',t);s=re.search(r'(?m)^SYSTEM_EPOCH=(\d+)\s*$',t)
    need(r and s and abs(int(r[1])-int(s[1]))<=3 and abs(int(s[1])-time.time())<=120,'RTC/system/host time mismatch')
    a.note('EARLY_RTC_RUNTIME_PASS; journal warnings evaluated separately')

def regdb_diagnostic(a):
    # Read-only: record the signer identity and precise OpenSSL error, not just exit 4.
    w=B/'r2-early-2pe1bf6q';s=w/'regulatory.db.p7s';d=w/'regulatory.db';c=w/'sforshee.pem'
    for p,h in ((s,'c941c08f51c93e46722293b85631604c3740d86c3de0c75f79aef50d2e919179'),(d,'2fb33ca0074db573e05ef7dd50bb45b63c0ff98b7e852e1105ebad536fae8e6b')):
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:a.note('REGDB_DIAGNOSTIC_SKIPPED: file mismatch');return
    for args in (['openssl','cms','-cmsout','-print','-inform','DER','-in',s],['openssl','cms','-verify','-binary','-inform','DER','-in',s,'-content',d,'-certfile',c,'-nointern','-noverify','-out','/dev/null']):
        try:
            p=subprocess.run([str(x) for x in args],capture_output=True,text=True,errors='replace',timeout=15);a.note('REGDB_DIAGNOSTIC rc='+str(p.returncode)+'\n'+('\n'.join(x for x in p.stdout.splitlines() if re.search(r'issuer|serialNumber|subject|algorithm',x,re.I)) if '-cmsout' in args else p.stdout)+'\n'+p.stderr)
        except (OSError,subprocess.SubprocessError) as e:a.note('REGDB_DIAGNOSTIC_SKIPPED: '+str(e))

def main():
    need(os.geteuid()==0,'Run sudo preserving HOME');need(not sys.argv[1:],'No arguments supported')
    b,a=load();path=P/('e850-early-test-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        a.note('LOG: '+str(path))
        try:
            regdb_diagnostic(a);preflight(a)
            p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
            need(any((x/'idVendor').is_file() and (x/'idProduct').is_file() and (x/'idVendor').read_text().strip()=='0403' and (x/'idProduct').read_text().strip()=='6001' for x in (p,*p.parents)),'Wrong FTDI UART')
            need(shutil.which('fuser'),'fuser missing');r=subprocess.run(['fuser',a.PORT],capture_output=True,text=True);need(r.returncode==1 and not r.stdout.strip() and not r.stderr.strip(),'UART busy; close Minicom')
            need(input('One-time early RTC boot, no saveenv. With physical recovery access type TEST-EARLY: ')=='TEST-EARLY','Not approved')
            old_code=b.reboot_code
            b.reboot_code=lambda helper:old_code(helper).replace(r'5\.10\.157-debian-g3b6b9ca51034-dirty$',r'5\.10\.157-debian-r2-g3b6b9ca51034-dirty$')
            fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);old=termios.tcgetattr(fd)
            try:
                fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
                b.wait_reboot(a,fd);candidate_boot(a,fd);runtime(a,b);a.note('STEP33_EARLY_RTC_PASS; saved r2 default unchanged; physical poweroff retention not tested')
            finally:
                old[2]&=~termios.HUPCL
                try:termios.tcsetattr(fd,termios.TCSANOW,old);fcntl.ioctl(fd,termios.TIOCNXCL)
                finally:os.close(fd)
        except (Exception,KeyboardInterrupt) as e:a.note('STOP: '+str(e)+'; no retry or forced power cut');return 1
        finally:a.note('UPLOAD ONLY: '+str(path))
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

#!/usr/bin/env python3
"""STEP29-8: one-time r2 boot, leaving saved bootcmd and original files intact."""
import base64, fcntl, hashlib, importlib.util, os, re, shutil, subprocess, sys, termios, time, tty
from pathlib import Path
PUBLIC=Path('/mnt/c/Users/Public')
OLD='5.10.157-debian-g3b6b9ca51034-dirty'
REL='5.10.157-debian-r2-g3b6b9ca51034-dirty'
HELPER_SHA='1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20'
FILES=[(0x80000000,46926148,'c7fbcc92','/boot/Image-r2'),(0x8c000000,161412,'8c6182ea','/boot/e850-storage-disabled.dtb'),(0x8c300000,2336867,'97f70b02','/boot/initramfs-r2.cpio.gz')]

def need(ok,msg):
    if not ok: raise RuntimeError(msg)

def load_helper():
    p=PUBLIC/'e850-auto-v2.py'
    need(hashlib.sha256(p.read_bytes()).hexdigest()==HELPER_SHA,'Verified UART/ACM helper missing or changed')
    spec=importlib.util.spec_from_file_location('e850_auto',p)
    a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);return a

def reboot_code(a):
    return a.PS_COMMON+r'''
try{
    OpenPort 10
    $s=Query 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r; test -f /boot/Image-r2 && test -f /boot/initramfs-r2.cpio.gz && test -d /lib/modules/5.10.157-debian-r2-g3b6b9ca51034-dirty'
    Write-Output $s
    if($s -notmatch '(?m)^systemd\s*$' -or $s -notmatch '(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)' -or $s -notmatch '(?m)^5\.10\.157-debian-g3b6b9ca51034-dirty$'){throw 'Wrong running system; no reboot'}
    $p.Write("sync && systemctl reboot`r")
    Write-Output 'ORDERLY_REBOOT_REQUEST_SENT'
}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}
finally{if($p -and $p.IsOpen){$p.Close()}}
'''

def wait_reboot(a,fd):
    ps=Path('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe')
    need(ps.is_file(),'PowerShell missing')
    code=base64.b64encode(reboot_code(a).encode('utf-16-le')).decode('ascii')
    # Listen from before the reboot request, so even a quick countdown is seen.
    p=subprocess.Popen([str(ps),'-NoProfile','-NonInteractive','-EncodedCommand',code],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    buf='';sent=False;prompt=False
    try:
        deadline=time.monotonic()+100
        while time.monotonic()<deadline:
            buf+=a.read_uart(fd,0.2)
            need(len(buf)<2_000_000,'Excessive UART output')
            if p.poll() not in (None,0):break
            pos=buf.rfind('U-Boot 2026.01-dirty')
            if pos>=0 and not sent and 'Hit any key to stop autoboot' in buf[pos:]:
                a.send(fd,' ');sent=True
            if pos>=0 and re.search(r'(?:^|\n)=> $',buf[pos:]):prompt=True;break
        raw,_=p.communicate(timeout=8);text=raw.decode(errors='replace');a.note(text+'\nRC='+str(p.returncode))
        need(p.returncode==0 and 'ORDERLY_REBOOT_REQUEST_SENT' in text,'Reboot request not confirmed')
        need(prompt,'U-Boot prompt not confirmed; do not force power off or retry')
        a.note('U-Boot reached after software reboot')
    finally:
        if p.poll() is None:p.terminate();p.communicate(timeout=5)

def candidate_boot(a,fd):
    a.verify_version(fd);a.check_layout(a.command(fd,'bdinfo'))
    need('mmc0(part 0) is current device' in a.command(fd,'mmc dev'),'Wrong MMC area')
    t=a.command(fd,'mmc info');need('mmc@12100000' in t and 'DP6DAB' in t and re.search(r'Rd Block Len:\s*512\b',t),'Wrong MMC device')
    t=a.command(fd,'mmc part');need(re.search(r'^\s*24\s+0x0*88b010\s+0x0*747bfaf\s+"userdata"\s*$',t,re.M|re.I),'Wrong p24 extent')
    for key in ('bootcmd','bootdevpart','e850_kernel','e850_initrd','e850_fdt'):
        need(a.read_env_value(a.command(fd,'printenv '+key),key)==a.VARS[key],'Saved baseline changed: '+key)
    a.verify_env(a.command(fd,'printenv bootargs fdt_high initrd_high'))
    for addr,size,crc,path in FILES:
        t=a.command(fd,f'ext4load mmc 0:18 {addr:x} {path}',60)
        need(re.search(r'\b'+str(size)+r' bytes read\b',t),'Load size mismatch: '+path)
        a.check_crc(a.command(fd,f'crc32 {addr:x} {size:x}'),addr,size,crc)
    t=a.command(fd,'if run e850_fdt; then echo E850_FDT_PASS; else echo E850_FDT_FAIL; fi')
    need(re.search(r'(?m)^E850_FDT_PASS\s*$',t),'FDT setup failed')
    a.verify_header(a.command(fd,'fdt header'));a.verify_fdt_args(a.command(fd,'fdt print /chosen bootargs'))
    a.note('R2_BOOT_FILES_CRC_PASS; one-time boot; NO saveenv')
    a.send(fd,'booti 0x80000000 0x8c300000:0x23a863 0x8c000000\r')
    a.read_uart(fd,80)

def runtime(a):
    ps=a.PS_COMMON+r'''
try{
    OpenPort 30
    $s=Query 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r; cat /etc/os-release; systemctl is-system-running; systemctl --failed --no-pager --plain; grep -w autofs /proc/filesystems; findmnt -t autofs || true; systemctl show proc-sys-fs-binfmt_misc.automount -p ActiveState -p SubState; cat /sys/class/misc/hw_random/rng_current; dmesg | grep -Ei "autofs4|automount.*unsupported|alternate GPT|FMP_SECURITY|SMU_INIT|access control|regulatory.db|initial console|crng init|KASLR" || true; journalctl -b -u systemd-journald --no-pager -n 10; true'
    Write-Output $s
    if($s -notmatch '(?m)^systemd\s*$' -or $s -notmatch '(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)' -or $s -notmatch '(?m)^5\.10\.157-debian-r2-g3b6b9ca51034-dirty$' -or $s -notmatch '(?m)^ID=debian$' -or $s -notmatch '(?m)^running$' -or $s -notmatch '(?m)^0 loaded units listed\.$' -or $s -notmatch '(?m)^nodev\s+autofs\s*$' -or $s -match '(?im)^\s*\[.*(Failed to find module .autofs4.|automount.*unsupported)'){throw 'Candidate runtime gates not all confirmed'}
    Write-Output 'R2_SYSTEMD_AUTOFS_PASS'
}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}
finally{if($p -and $p.IsOpen){$p.Close()}}
'''
    rc,t=a.powershell(ps,110);need(rc==0 and 'R2_SYSTEMD_AUTOFS_PASS' in t,'Runtime not confirmed; do not change saved bootcmd')

def main():
    need(os.geteuid()==0,'Run sudo preserving HOME');need(sys.argv[1:] in ([],['--at-uboot']),'Usage: e850-r2-test.py [--at-uboot]')
    a=load_helper();path=PUBLIC/('e850-r2-test-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        a.note('LOG: '+str(path))
        p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
        need(any((x/'idVendor').is_file() and (x/'idProduct').is_file() and (x/'idVendor').read_text().strip()=='0403' and (x/'idProduct').read_text().strip()=='6001' for x in (p,*p.parents)),'Wrong FTDI UART')
        need(shutil.which('fuser'),'fuser missing');r=subprocess.run(['fuser',a.PORT],capture_output=True,text=True);need(r.returncode==1 and not r.stdout.strip() and not r.stderr.strip(),'UART busy; close Minicom')
        need(input('One-time r2 boot; software reboot, original saved boot retained. With physical recovery access type TEST-R2: ')=='TEST-R2','Not approved')
        fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);old=termios.tcgetattr(fd)
        try:
            fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
            if not sys.argv[1:]:wait_reboot(a,fd)
            candidate_boot(a,fd);runtime(a);a.note('STEP29_8_PASS; saved baseline unchanged')
        except (Exception,KeyboardInterrupt) as e:a.note('STOP: '+str(e));return 1
        finally:
            old[2]&=~termios.HUPCL
            try:termios.tcsetattr(fd,termios.TCSANOW,old);fcntl.ioctl(fd,termios.TIOCNXCL)
            finally:os.close(fd)
            a.note('UPLOAD ONLY: '+str(path))
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

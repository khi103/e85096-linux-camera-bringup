#!/usr/bin/env python3
"""STEP34: promote tested early RTC archive; verify reset and POWER boot."""
import hashlib, importlib.util, os, re, sys, time, fcntl, termios, tty, shutil, subprocess
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-early-test-20261208-140130-17ae1f.log'


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def verified(name,digest):
    p=P/name;raw=p.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==digest,'Identity mismatch: '+name)
    return raw


def load(name,digest):
    verified(name,digest)
    s=importlib.util.spec_from_file_location(name.replace('-','_'),P/name)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m


def baseline(a):
    v=dict(a.VARS)
    v['e850_kernel']=v['e850_kernel'].replace('/boot/Image ','/boot/Image-r2 ')
    v['e850_initrd']=v['e850_initrd'].replace('/boot/initramfs-e850-storage-identityfix.cpio.gz','/boot/initramfs-r2.cpio.gz').replace('23a6ca','23a863')
    v['bootcmd']=v['bootcmd'].replace('0x23a6ca','0x23a863')
    return v


def automatic(t,e):
    i=t.rfind('U-Boot 2026.01-dirty')
    if i<0:return False
    t=t[i:].replace('\r','')
    return bool(re.search(r'^Loading Environment from MMC\.\.\. Reading from (?:redundant )?MMC\(0\)\.\.\. OK\s*$',t,re.M)
        and t.count('NOTICE:  LDFW Decryption success')>=5
        and re.search(r'Hit any key to stop autoboot:\s*0',t)
        and all(re.search(r'^'+str(n)+r' bytes read in ',t,re.M) for _,n,_,_ in e.FILES)
        and re.search(r'^Starting kernel \.\.\.\s*$',t,re.M)
        and 'USB_STATE=CONFIGURED' in t and 'random: crng init done' in t
        and 'Set up automount proc-sys-fs-binfmt_misc.automount' in t
        and not re.search(r'^=>\s*|Kernel panic|E850_BOOT_LOAD_FAILED',t,re.M)
        and e.boot_evidence(t))


def configure(a,e,fd):
    a.verify_version(fd);a.check_layout(a.command(fd,'bdinfo'))
    need('mmc0(part 0) is current device' in a.command(fd,'mmc dev'),'Wrong MMC area')
    t=a.command(fd,'mmc info');need('mmc@12100000' in t and 'DP6DAB' in t and re.search(r'Rd Block Len:\s*512\b',t),'Wrong MMC')
    need(re.search(r'^\s*24\s+0x0*88b010\s+0x0*747bfaf\s+"userdata"\s*$',a.command(fd,'mmc part'),re.M|re.I),'Wrong p24')
    for k,v in a.VARS.items():need(a.read_env_value(a.command(fd,'printenv '+k),k)==v,'Baseline changed: '+k)
    a.verify_env(a.command(fd,'printenv bootargs fdt_high initrd_high'))
    for key,(addr,size,crc,path) in zip(('e850_kernel','e850_dtb','e850_initrd'),e.FILES):
        if key=='e850_initrd':a.set_and_verify(fd,key,f'ext4load mmc 0:18 {addr:x} {path} && test "${{filesize}}" = {size:x}')
        t=a.command(fd,'if run '+key+'; then echo E850_LOAD_PASS; else echo E850_LOAD_FAIL; fi',60)
        need(re.search(r'(?m)^E850_LOAD_PASS\s*$',t) and re.search(r'\b'+str(size)+r' bytes read\b',t),'Load guard: '+key)
        a.check_crc(a.command(fd,f'crc32 {addr:x} {size:x}'),addr,size,crc)
    a.set_and_verify(fd,'bootcmd',a.VARS['bootcmd'].replace('0x23a863',f'0x{e.SIZE:x}'))
    need(re.search(r'(?m)^E850_FDT_PASS\s*$',a.command(fd,'if run e850_fdt; then echo E850_FDT_PASS; else echo E850_FDT_FAIL; fi')),'FDT guard')
    a.verify_header(a.command(fd,'fdt header'));a.verify_fdt_args(a.command(fd,'fdt print /chosen bootargs'))
    a.note('EARLY_DEFAULT_REHEARSAL_PASS; only initrd and bootcmd changed in RAM')
    need(input('Persist tested early RTC default to boot1 environment. Type SAVE-EARLY: ')=='SAVE-EARLY','Not approved; no saveenv')
    t=a.command(fd,'saveenv',60)
    need(re.search(r'Saving Environment to MMC\.\.\. Writing to (?:redundant )?MMC\(0\)\.\.\. OK',t) and not re.search(r'fail|error|unable',t,re.I),'saveenv not confirmed; no retry/reset')
    a.note('EARLY_ENV_SAVE_ACK')


def main():
    need(os.geteuid()==0,'Run sudo preserving HOME');need(not sys.argv[1:],'No arguments supported')
    e=load('e850-early-test.py','9e14078f243740e7f98fb7a6e14cbf8875abe7e2613e4a03991bb8e8d653c37b')
    d=load('e850-r2-default.py','4e7b65045e3cfd4a9f8cfcb221443fc197ab1b5808fe60841d6560622670c49f')
    c=load('e850-r2-cold.py','3f159478eba9bd2be6d58bc3b2a092f3d3d631dbf415a0b4236d037fd0d90104')
    b,a=e.load();path=P/('e850-early-default-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        a.note('LOG: '+str(path))
        try:
            prior=verified(PRIOR,'0b356d98d711a882abe3117ca2f0637c2d7050cac6ab2b37068f8026f2d59e04').decode(errors='replace')
            need('[HOST] STEP33_EARLY_RTC_PASS;' in prior and e.boot_evidence(prior.split('Starting kernel ...',1)[1].split('[HOST] EARLY_RTC_UART_PASS',1)[0]),'Prior trial evidence missing')
            a.host_guard();e.preflight(a)
            a.VARS=baseline(a)
            p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
            need(any((x/'idVendor').is_file() and (x/'idProduct').is_file() and (x/'idVendor').read_text().strip()=='0403' and (x/'idProduct').read_text().strip()=='6001' for x in (p,*p.parents)),'Wrong FTDI UART')
            need(shutil.which('fuser'),'fuser missing');r=subprocess.run(['fuser',a.PORT],capture_output=True,text=True);need(r.returncode==1 and not r.stdout.strip() and not r.stderr.strip(),'UART busy; close Minicom')
            need(input('Backup saved r2 env and reboot for promotion. With physical recovery access type PREPARE-EARLY: ')=='PREPARE-EARLY','Not approved')
            d.backup(a)
            old_code=b.reboot_code
            b.reboot_code=lambda helper:old_code(helper).replace(r'5\.10\.157-debian-g3b6b9ca51034-dirty$',r'5\.10\.157-debian-r2-g3b6b9ca51034-dirty$')
            fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);old=termios.tcgetattr(fd)
            try:
                fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
                b.wait_reboot(a,fd);configure(a,e,fd)
                a.send(fd,'reset\r');t=a.read_uart(fd,100)
                need(automatic(t,e),'Saved early auto boot evidence incomplete; do not repeat saveenv')
                e.runtime(a,b);a.note('STEP34_EARLY_DEFAULT_PASS')
                if input('For physical POWER test type COLD-EARLY (Enter skips): ')!='COLD-EARLY':a.note('COLD_TEST_SKIPPED');return 0
                code=a.PS_SHUTDOWN.replace("test -f /EFI/firmware/ldfw.bin && test -f /boot/initramfs-e850-storage-identityfix.cpio.gz", "test $(uname -r) = "+e.REL+" && test -f "+e.ARC+" && test -c /dev/rtc0")
                rc,t=a.powershell(code,65);need(rc==0 and 'ORDERLY_POWEROFF_REQUEST_SENT' in t,'Shutdown request not confirmed')
                need(c.shutdown_evidence(a.read_uart(fd,15)),'Shutdown markers incomplete; do not force power cut')
                need(input('Confirm physically OFF. Type OFF only if actually off: ')=='OFF','Off not confirmed')
                a.note('Press POWER once now. UART receive-only; keep cables connected.')
                t=a.read_uart(fd,120)
                need(automatic(t,e),'Cold boot/RTC evidence incomplete; no retry')
                e.runtime(a,b);a.note('STEP34_COLD_EARLY_RTC_PASS; no host boot commands')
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

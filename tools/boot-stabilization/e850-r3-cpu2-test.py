#!/usr/bin/env python3
"""STEP41: one-time two-CPU RAM diagnostic; keep persistent r3 unchanged."""
import fcntl, gzip, hashlib, os, re, shutil, subprocess, sys, termios, time, tty, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
B=Path.home()/'soc-project/linux510-out-base'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
PRIOR='e850-r3-cpu-console-plan-20261208-230432-73052a.log'
PRIOR_SHA='b40389b8c1e437241154f2fe8fd12338e98dc7bf0cedc3e676e55a45fb73c698'
IH='7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'
AH='fc7a05a4a105503d537fde6a24389085628723ec4d298d9ec141dd2671407d2d'
FILES=[(0x80000000,46926148,'7ab0f2cf','/boot/Image-r3'),(0x8c000000,161412,'8c6182ea','/boot/e850-storage-disabled.dtb'),(0x8c300000,2441492,'da3e801a','/boot/initramfs-r3.cpio.gz')]


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def checked(p,h):
    raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==h,'Identity mismatch: '+p.name);return raw


def load(name,h):
    p=P/name;raw=checked(p,h)
    m=types.ModuleType(name.replace('-','_'));m.__file__=str(p)
    exec(compile(raw,str(p),'exec'),m.__dict__);return m


def prior_ok(t):
    return all(re.search(r'(?m)^'+re.escape(x)+r'\s*$',t) for x in ('[HOST] R3_BUILD_SOURCE_IDENTITY_PASS; tracked source/config only','CPUHP_NOT_LOADED','[HOST] STEP40_CPU_CONSOLE_EVIDENCE_COMPLETE; no CPU online change or reboot')) and not re.search(r'(?m)^\[HOST\] STOP:',t)


def archive_scripts(raw):
    pos=0;found={}
    while pos+110<=len(raw):
        need(raw[pos:pos+6]==b'070701','Unexpected CPIO format')
        f=[int(raw[pos+6+8*i:pos+14+8*i],16) for i in range(13)]
        start=pos+110;end=start+f[11];data=(end+3)&~3;last=data+f[6]
        need(f[11]>0 and end<=len(raw) and raw[end-1]==0 and last<=len(raw),'Invalid CPIO entry')
        name=raw[start:end-1].decode().removeprefix('./');pos=(last+3)&~3
        if name in ('init','bin/stage1-storage'):
            need(name not in found,'Duplicate script');found[name]=raw[data:last]
        if name=='TRAILER!!!':break
    else:raise RuntimeError('No CPIO trailer')
    need(set(found)=={'init','bin/stage1-storage'},'Missing archive scripts')
    return found


def off_guard(found):
    s=found['bin/stage1-storage'];i=found['init']
    off=b'case "$MODE" in verify|boot) ;; *) recover "Storage disabled; MMC not loaded" ;; esac'
    mmc=b'/bin/stage1-load mmc'
    need(b'exec /bin/stage1-storage' in i and s.count(off)==1 and s.count(mmc)==1 and s.index(off)<s.index(mmc),'Storage-off branch not verified')
    need(b'/bin/stage1-usb --setup-only' in s and b'while :; do' in s and b'"$BB" setsid -c "$BB" sh -i' in s,'Recovery shell path mismatch')
    need(b'switch_root' not in s[:s.index(off)] and b'mount -t ext4' not in s[:s.index(off)],'Unexpected pre-guard storage path')


def trial_args(saved):
    s=saved.split();need(s.count('maxcpus=1')==1 and s.count('e850.storage=boot')==1 and s.count('cpuidle.off=1')==1,'Unexpected saved bootargs')
    return ' '.join({'maxcpus=1':'maxcpus=2','e850.storage=boot':'e850.storage=off'}.get(x,x) for x in s)


def query(a,q,ram=False):
    ps=a.PS_COMMON
    if ram:
        old=r'(?m)^root@e850-96:[^\n]*#\s*$';new=r'(?m)^/ #\s*$'
        need(ps.count(old)==1,'RAM prompt helper changed');ps=ps.replace(old,new)
    ps+="\ntry{OpenPort 30\n$s=Query '"+q.replace("'","''")+"'\nWrite-Output $s\n}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}\nfinally{if($p -and $p.IsOpen){$p.Close()}}\n"
    rc,t=a.powershell(ps,100);need(rc==0,'ACM query failed');return t


def preflight(a,d,saved):
    q='cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r; cat /proc/cmdline; echo ONLINE=$(cat /sys/devices/system/cpu/online); test ! -d /sys/module/e850_cpuhp && sha256sum /boot/Image-r3 /boot/initramfs-r3.cpio.gz'
    t=query(a,q)
    need(re.search(r'(?m)^systemd\s*$',t) and re.search(r'(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)',t) and re.search(r'(?m)^'+re.escape(REL)+r'\s*$',t) and d.exact_cmdline(t,saved) and re.search(r'(?m)^ONLINE=0\s*$',t),'Live r3/CPU0 baseline changed')
    for h,path in ((IH,FILES[0][3]),(AH,FILES[2][3])):need(re.search(r'(?m)^'+h+r'\s+'+re.escape(path)+r'\s*$',t),'Boot file mismatch: '+path)
    a.note('CPU2_LIVE_PREFLIGHT_PASS')


def configure(a,fd,saved,new):
    a.verify_version(fd);a.check_layout(a.command(fd,'bdinfo'))
    need('mmc0(part 0) is current device' in a.command(fd,'mmc dev'),'Wrong MMC area')
    t=a.command(fd,'mmc info');need('mmc@12100000' in t and 'DP6DAB' in t and re.search(r'Rd Block Len:\s*512\b',t),'Wrong MMC')
    need(re.search(r'^\s*24\s+0x0*88b010\s+0x0*747bfaf\s+"userdata"\s*$',a.command(fd,'mmc part'),re.M|re.I),'Wrong p24')
    for k,v in saved.items():need(a.read_env_value(a.command(fd,'printenv '+k),k)==v,'Saved r3 baseline mismatch: '+k)
    for key,(addr,size,crc,path) in zip(('e850_kernel','e850_dtb','e850_initrd'),FILES):
        t=a.command(fd,'if run '+key+'; then echo E850_LOAD_PASS; else echo E850_LOAD_FAIL; fi',60)
        need(re.search(r'(?m)^E850_LOAD_PASS\s*$',t) and re.search(r'\b'+str(size)+r' bytes read\b',t),'Load guard: '+key)
        a.check_crc(a.command(fd,f'crc32 {addr:x} {size:x}'),addr,size,crc)
    a.set_and_verify(fd,'bootargs',new);a.ARGS=[new]
    need(re.search(r'(?m)^E850_FDT_PASS\s*$',a.command(fd,'if run e850_fdt; then echo E850_FDT_PASS; else echo E850_FDT_FAIL; fi')),'FDT guard')
    a.verify_header(a.command(fd,'fdt header'));a.verify_fdt_args(a.command(fd,'fdt print /chosen bootargs'))
    a.verify_env(a.command(fd,'printenv bootargs fdt_high initrd_high'))
    a.note('CPU2_VOLATILE_GUARD_PASS; original CPU reg; maxcpus=2; storage=off; no saveenv')


def uart_ok(t,d,new):
    s=t.replace('\r','')
    cmds=re.findall(r'(?m)^\[\s*\d+\.\d+\].*?Kernel command line: (.*)$',s)
    return (len(cmds)==1 and cmds[0].strip()==d.PREFIX+new and 'Linux version '+REL+' ' in s and
        bool(re.search(r'(?m)^\[\s*\d+\.\d+\].*SMP: Total of 2 processors activated\.',s)) and
        bool(re.search(r'(?m)^\[\s*\d+\.\d+\].*\[stage1\] CPU online: 0-1\s*$',s)) and
        '[stage1-storage] Storage disabled; MMC not loaded' in s and 'USB_STATE=CONFIGURED' in s and
        not re.search(r'(?im)^\[\s*\d+\.\d+\].*(?:Kernel panic|Oops:|failed to boot CPU|CPU\d+.*failed to (?:boot|come online)|CPU\d+.*stuck|Handing PID1 to /sbin/init|\[stage1-loader\] BEGIN mmc)',s))


def runtime(a,d,new):
    q='cat /proc/cmdline; uname -r; cat /proc/1/comm; cat /proc/mounts; echo ONLINE=$(cat /sys/devices/system/cpu/online); grep ^processor /proc/cpuinfo; test ! -e /sys/block/mmcblk0 && test ! -b /dev/mmcblk0 && test ! -d /sys/module/e850_cpuhp && echo RAM_STORAGE_OFF_CPUHP_UNLOADED'
    t=query(a,q,ram=True)
    need(d.exact_cmdline(t,new) and re.search(r'(?m)^'+re.escape(REL)+r'\s*$',t) and re.search(r'(?m)^ONLINE=0-1\s*$',t) and re.findall(r'(?m)^processor\s*:\s*(\d+)\s*$',t)==['0','1'] and re.search(r'(?m)^RAM_STORAGE_OFF_CPUHP_UNLOADED\s*$',t) and not re.search(r'(?m)^/dev/mmc\S+\s',t),'Two-CPU RAM runtime not confirmed')
    a.note('STEP41_CPU2_RAM_PASS; saved single-core r3 unchanged; no Linux eMMC mount or CPU hotplug test')


def main():
    need(os.geteuid()==0 and not sys.argv[1:],'Run sudo preserving HOME; no arguments')
    d=load('e850-r3-default.py','badea3818a4c8762ca775acb97960945d650dc3d203deaed64e4db1b83d12e71')
    b=load('e850-r2-test.py','7ff2311f36106378f4dbfa3d5d4b0052cc0e32d53286c934f881494da194ebe8');a=b.load_helper()
    path=P/('e850-r3-cpu2-test-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        try:
            a.note('LOG: '+str(path));need(prior_ok(checked(P/PRIOR,PRIOR_SHA).decode(errors='replace')),'STEP40 evidence incomplete')
            a.VARS=d.baseline(a);saved=d.desired(a,types.SimpleNamespace(FILES=FILES,SIZE=FILES[2][1]));new=trial_args(saved['bootargs'])
            archive=B/'r3-candidate-bl38hq4e/initramfs-r3.cpio.gz';off_guard(archive_scripts(gzip.decompress(checked(archive,AH))))
            a.note('STORAGE_OFF_ARCHIVE_GUARD_PASS');a.host_guard();preflight(a,d,saved['bootargs'])
            p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
            need(any((x/'idVendor').is_file() and (x/'idProduct').is_file() and (x/'idVendor').read_text().strip()=='0403' and (x/'idProduct').read_text().strip()=='6001' for x in (p,*p.parents)),'Wrong FTDI UART')
            need(shutil.which('fuser'),'fuser missing');q=subprocess.run(['fuser',a.PORT],capture_output=True,text=True);need(q.returncode==1 and not q.stdout.strip() and not q.stderr.strip(),'UART busy; close Minicom')
            need(input('Orderly reboot for RAM-only CPU2 test; possible hang; physical recovery access required. Type TEST-CPU2: ')=='TEST-CPU2','Not approved')
            old_code=b.reboot_code;b.reboot_code=lambda helper:d.once(old_code(helper),r'5\.10\.157-debian-g3b6b9ca51034-dirty$',re.escape(REL)+'$')
            fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);old=termios.tcgetattr(fd)
            try:
                fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
                b.wait_reboot(a,fd);configure(a,fd,saved,new)
                a.send(fd,'booti 0x80000000 0x8c300000:0x254114 0x8c000000\r');t=a.read_uart(fd,70)
                need(uart_ok(t,d,new),'CPU2 UART evidence incomplete or CPU boot failure; no retry')
                runtime(a,d,new)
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

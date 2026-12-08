#!/usr/bin/env python3
"""STEP42: two-CPU PSCI ID remap in RAM only; preserve saved r3."""
import fcntl, gzip, hashlib, os, re, shutil, subprocess, sys, termios, time, tty, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-r3-cpu2-test-20261208-231420-e0fb98.log'
PRIOR_SHA='42de966af2cfeb8ed3d7fbe99e53d82b3c7d76fbb9b67bbc1745a579f6548be4'
ORIG=(0,0x100,0x200,0x300,0x10000,0x10100,0x10200,0x10300)
CAND=(0,1,2,3,0x100,0x101,0x102,0x103)


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def load(name,h):
    p=P/name; raw=p.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==h,'Identity mismatch: '+name)
    m=types.ModuleType(name.replace('-','_'));m.__file__=str(p)
    exec(compile(raw,str(p),'exec'),m.__dict__);return m


def secondary(t):
    return [(int(n),int(v,16)) for n,v in re.findall(r'(?m)^\[\s*\d+\.\d+\].*?CPU(\d+): Booted secondary processor (0x[0-9a-fA-F]+)\b',t)]


def prior_ok(t):
    return (bool(re.search(r'(?m)^\[HOST\] STEP41_CPU2_RAM_PASS;',t)) and
            not re.search(r'(?m)^\[HOST\] STOP:',t) and secondary(t)==[(1,0x10000)] and
            bool(re.search(r'(?m)^ONLINE=0-1\s*$',t)) and
            bool(re.search(r'(?m)^RAM_STORAGE_OFF_CPUHP_UNLOADED\s*$',t)))


def ram_query(x,a,d,new):
    q='cat /proc/cmdline; uname -r; cat /proc/1/comm; cat /proc/mounts; echo ONLINE=$(cat /sys/devices/system/cpu/online); grep ^processor /proc/cpuinfo; test ! -e /sys/block/mmcblk0 && test ! -b /dev/mmcblk0 && test ! -d /sys/module/e850_cpuhp && echo RAM_STORAGE_OFF_CPUHP_UNLOADED'
    t=x.query(a,q,ram=True)
    need(d.exact_cmdline(t,new) and re.search(r'(?m)^'+re.escape(x.REL)+r'\s*$',t) and re.search(r'(?m)^busybox\s*$',t) and re.search(r'(?m)^none / rootfs rw 0 0\s*$',t) and re.search(r'(?m)^ONLINE=0-1\s*$',t) and re.findall(r'(?m)^processor\s*:\s*(\d+)\s*$',t)==['0','1'] and re.search(r'(?m)^RAM_STORAGE_OFF_CPUHP_UNLOADED\s*$',t) and not re.search(r'(?m)^/dev/mmc\S+\s',t),'RAM CPU2/storage guard failed')
    mounts=re.findall(r'(?m)^([^ \n]+) (\/[^ \n]*) ([^ \n]+) [^ \n]+ \d+ \d+\s*$',t)
    need(set(mounts)=={('none','/','rootfs'),('proc','/proc','proc'),('sysfs','/sys','sysfs'),('devtmpfs','/dev','devtmpfs'),('configfs','/sys/kernel/config','configfs')} and len(mounts)==5,'Unexpected RAM mounts; no reboot')
    a.note('CPU2_RAM_LIVE_GUARD_PASS')


def live_reg(x,a,want):
    q='for d in /sys/firmware/devicetree/base/cpus/cpu@*; do echo NODE=${d##*/}; /bin/busybox od -An -tx1 "$d/reg" || break; done'
    t=x.query(a,q,ram=True)
    rows=re.findall(r'(?m)^NODE=cpu@(000[0-7])\s*\n\s*((?:[0-9a-fA-F]{2}[ \t]+){7}[0-9a-fA-F]{2})\s*$',t)
    need(len(rows)==8 and [(int(n),int(v.replace(' ', '').replace('\t',''),16)) for n,v in rows]==list(enumerate(want)),'Live CPU reg mismatch')
    a.note('LIVE_CPU_REG_PASS '+','.join(hex(v) for v in want))


def reboot_code(x,a,d,new):
    ps=d.once(a.PS_COMMON,r'(?m)^root@e850-96:[^\n]*#\s*$',r'(?m)^/ #\s*$')
    q='cat /proc/1/comm; cat /proc/mounts; cat /proc/cmdline; echo ONLINE=$(cat /sys/devices/system/cpu/online); test ! -e /sys/block/mmcblk0 && test ! -b /dev/mmcblk0 && test ! -d /sys/module/e850_cpuhp && echo RAM_STORAGE_OFF_CPUHP_UNLOADED'
    exact=re.escape(d.PREFIX+new)
    return ps+"\ntry{\nOpenPort 15\n$s=Query '"+q+"'\nWrite-Output $s\n"+"if($s -notmatch '(?m)^busybox\\s*$' -or $s -notmatch '(?m)^none / rootfs rw 0 0\\s*$' -or $s -match '(?m)^/dev/mmc\\S+\\s' -or $s -notmatch '(?m)^"+exact+"$' -or $s -notmatch '(?m)^ONLINE=0-1\\s*$' -or $s -notmatch '(?m)^RAM_STORAGE_OFF_CPUHP_UNLOADED\\s*$'){throw 'Wrong RAM state; no reboot'}\n"+r'''$p.Write("/bin/busybox sync && /bin/busybox reboot -f`r")
Write-Output 'ORDERLY_REBOOT_REQUEST_SENT'
}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}
finally{if($p -and $p.IsOpen){$p.Close()}}
'''


def fdt_reg(a,fd,n):
    t=a.command(fd,f'fdt print /cpus/cpu@{n:04d} reg')
    r=re.findall(r'(?m)^\s*reg\s*=\s*<\s*(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s*>\s*;?\s*$',t)
    need(len(r)==1,'CPU reg property not confirmed: '+str(n))
    return (int(r[0][0],16)<<32)|int(r[0][1],16)


def remap(a,fd):
    need(tuple(fdt_reg(a,fd,n) for n in range(8))==ORIG,'Unexpected original CPU mapping; no remap')
    for n,v in enumerate(CAND):
        if v!=ORIG[n]:
            a.command(fd,f"fdt set /cpus/cpu@{n:04d} reg '<0x00000000 0x{v:08x}>'")
            need(fdt_reg(a,fd,n)==v,'CPU reg change not confirmed: '+str(n))
    need(tuple(fdt_reg(a,fd,n) for n in range(8))==CAND,'Final CPU mapping mismatch')
    a.verify_header(a.command(fd,'fdt header'));a.verify_fdt_args(a.command(fd,'fdt print /chosen bootargs'))
    a.note('CPU_REMAP_RAM_PASS; all eight reg properties checked; no saveenv')


def ipi_evidence(x,a):
    q='echo IPI_BEFORE; grep ^IPI /proc/interrupts || true; if /bin/busybox --list | grep -qx taskset; then echo CPU0_PIN; /bin/busybox taskset 1 /bin/busybox grep ^Cpus_allowed_list: /proc/self/status && echo CPU1_PIN && /bin/busybox taskset 2 /bin/busybox grep ^Cpus_allowed_list: /proc/self/status && echo PIN_TASKS_PASS; else echo TASKSET_UNAVAILABLE; fi; echo IPI_AFTER; grep ^IPI /proc/interrupts || true'
    t=x.query(a,q,ram=True)
    if re.search(r'(?m)^TASKSET_UNAVAILABLE\s*$',t):a.note('PIN_TASKS_NOT_TESTED: BusyBox taskset absent')
    else:need(re.search(r'(?m)^PIN_TASKS_PASS\s*$',t) and re.findall(r'(?m)^Cpus_allowed_list:\s*(\d+)\s*$',t)==['0','1'],'Pinned task evidence failed')
    a.note(('IPI_COUNTERS_CAPTURED' if re.search(r'(?m)^\s*IPI\d+:',t) else 'IPI_COUNTERS_NOT_OBSERVED')+'; no IPI growth threshold or stress claim')


def main():
    need(os.geteuid()==0 and not sys.argv[1:],'Run sudo preserving HOME; no arguments')
    x=load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d')
    d=x.load('e850-r3-default.py','badea3818a4c8762ca775acb97960945d650dc3d203deaed64e4db1b83d12e71')
    b=x.load('e850-r2-test.py','7ff2311f36106378f4dbfa3d5d4b0052cc0e32d53286c934f881494da194ebe8');a=b.load_helper()
    path=P/('e850-r3-cpu2-remap-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        try:
            a.note('LOG: '+str(path));need(prior_ok(x.checked(P/PRIOR,PRIOR_SHA).decode(errors='replace')),'STEP41 CPU mapping evidence missing')
            a.VARS=d.baseline(a);saved=d.desired(a,types.SimpleNamespace(FILES=x.FILES,SIZE=x.FILES[2][1]));new=x.trial_args(saved['bootargs'])
            archive=x.B/'r3-candidate-bl38hq4e/initramfs-r3.cpio.gz';x.off_guard(x.archive_scripts(gzip.decompress(x.checked(archive,x.AH))))
            a.host_guard();ram_query(x,a,d,new);live_reg(x,a,ORIG)
            p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
            need(any((v/'idVendor').is_file() and (v/'idProduct').is_file() and (v/'idVendor').read_text().strip()=='0403' and (v/'idProduct').read_text().strip()=='6001' for v in (p,*p.parents)),'Wrong FTDI UART')
            need(shutil.which('fuser'),'fuser missing');q=subprocess.run(['fuser',a.PORT],capture_output=True,text=True);need(q.returncode==1 and not q.stdout.strip() and not q.stderr.strip(),'UART busy; close Minicom')
            need(input('RAM-only reboot and CPU ID remap; possible hang; physical recovery access required. Type TEST-REMAP: ')=='TEST-REMAP','Not approved')
            a.note('RAM direct kernel reboot via BusyBox reboot -f after sync; helper historical reboot marker does not imply systemd shutdown')
            b.reboot_code=lambda helper:reboot_code(x,helper,d,new)
            fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);old=termios.tcgetattr(fd)
            try:
                fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
                b.wait_reboot(a,fd);x.configure(a,fd,saved,new);remap(a,fd)
                a.send(fd,'booti 0x80000000 0x8c300000:0x254114 0x8c000000\r');t=a.read_uart(fd,70)
                need(x.uart_ok(t,d,new) and secondary(t)==[(1,0x100)],'CPU2 remap UART gate failed; no retry')
                ram_query(x,a,d,new);live_reg(x,a,CAND);ipi_evidence(x,a)
                a.note('STEP42_CPU2_REMAP_PASS; CPU1 physical MPIDR 0x100; saved single-core r3 unchanged')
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

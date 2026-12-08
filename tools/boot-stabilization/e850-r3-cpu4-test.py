#!/usr/bin/env python3
"""STEP43: one-time four-CPU RAM trial with verified PSCI ID mapping."""
import fcntl, gzip, hashlib, os, re, shutil, subprocess, sys, termios, time, tty, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-r3-cpu2-remap-20261208-232750-267732.log'
PRIOR_SHA='9c91f3cdde06ac4cf63885147d12076169ac600d77957f95a03f582ad1e411fe'
OLD_MARK='[HOST] STEP42_CPU2_REMAP_PASS; CPU1 physical MPIDR 0x100; saved single-core r3 unchanged'
WANT=[(1,0x100),(2,0x200),(3,0x300)]
MOUNTS={('none','/','rootfs'),('proc','/proc','proc'),('sysfs','/sys','sysfs'),('devtmpfs','/dev','devtmpfs'),('configfs','/sys/kernel/config','configfs')}


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def load(name,h):
    p=P/name;raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==h,'Identity mismatch: '+name)
    m=types.ModuleType(name.replace('-','_'));m.__file__=str(p)
    exec(compile(raw,str(p),'exec'),m.__dict__);return m


def prior_ok(t,y):
    return (OLD_MARK in t.splitlines() and not re.search(r'(?m)^\[HOST\] STOP:',t) and
            y.secondary(t)==[(1,0x100)] and '[HOST] LIVE_CPU_REG_PASS 0x0,0x1,0x2,0x3,0x100,0x101,0x102,0x103' in t.splitlines() and
            'PIN_TASKS_PASS' in t.splitlines())


def four_args(old):
    args=old.split();need(args.count('maxcpus=2')==1 and args.count('e850.storage=off')==1 and args.count('cpuidle.off=1')==1,'Unexpected STEP42 args')
    return ' '.join('maxcpus=4' if v=='maxcpus=2' else v for v in args)


def uart_ok(t,x,y,d,new):
    s=t.replace('\r','');cmds=re.findall(r'(?m)^\[\s*\d+\.\d+\].*?Kernel command line: (.*)$',s)
    return (len(cmds)==1 and cmds[0].strip()==d.PREFIX+new and 'Linux version '+x.REL+' ' in s and
            len(re.findall(r'(?m)^\[\s*\d+\.\d+\].*Booting Linux on physical CPU 0x0+\s',s))==1 and
            sorted(y.secondary(s))==WANT and
            bool(re.search(r'(?m)^\[\s*\d+\.\d+\].*SMP: Total of 4 processors activated\.',s)) and
            bool(re.search(r'(?m)^\[\s*\d+\.\d+\].*\[stage1\] CPU online: 0-3\s*$',s)) and
            '[stage1-storage] Storage disabled; MMC not loaded' in s and 'USB_STATE=CONFIGURED' in s and
            not re.search(r'(?im)^\[\s*\d+\.\d+\].*(?:Kernel panic|Oops:|\bBUG:|failed to boot CPU|CPU\d+.*failed to (?:boot|come online)|CPU\d+.*stuck|soft lockup|hard lockup|rcu.*stall|Handing PID1 to /sbin/init|\[stage1-loader\] BEGIN mmc)',s))


def runtime_ok(t,x,d,new):
    mounts=re.findall(r'(?m)^([^ \n]+) (/[^ \n]*) ([^ \n]+) [^ \n]+ \d+ \d+\s*$',t)
    return (d.exact_cmdline(t,new) and re.search(r'(?m)^'+re.escape(x.REL)+r'\s*$',t) and
            re.search(r'(?m)^busybox\s*$',t) and set(mounts)==MOUNTS and len(mounts)==5 and
            re.search(r'(?m)^ONLINE=0-3\s*$',t) and re.findall(r'(?m)^processor\s*:\s*(\d+)\s*$',t)==['0','1','2','3'] and
            re.search(r'(?m)^RAM_STORAGE_OFF_CPUHP_UNLOADED\s*$',t))


def ipi_rows(t):
    before,sep,after=t.partition('\nIPI_AFTER\n');need(sep and '\nIPI_BEFORE\n' in before,'Missing IPI snapshots')
    def row(s,n):
        r=re.findall(r'(?m)^IPI'+str(n)+r':\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+\S.*$',s)
        need(len(r)==1,'Missing four-column IPI'+str(n));return tuple(map(int,r[0]))
    for n in (0,1):
        a,b=row(before,n),row(after,n);need(all(v>0 and w>=v for v,w in zip(a,b)),'IPI'+str(n)+' counter gate failed')
        yield n,a,b,tuple(w-v for v,w in zip(a,b))


def runtime(x,y,a,d,new):
    q='cat /proc/cmdline; uname -r; cat /proc/1/comm; cat /proc/mounts; echo ONLINE=$(cat /sys/devices/system/cpu/online); grep ^processor /proc/cpuinfo; test ! -e /sys/block/mmcblk0 && test ! -b /dev/mmcblk0 && test ! -d /sys/module/e850_cpuhp && echo RAM_STORAGE_OFF_CPUHP_UNLOADED'
    need(runtime_ok(x.query(a,q,ram=True),x,d,new),'Four-CPU RAM runtime not confirmed')
    y.live_reg(x,a,y.CAND)
    q='echo IPI_BEFORE; grep ^IPI /proc/interrupts; '+ ' && '.join('echo CPU'+str(i)+'_PIN && /bin/busybox taskset '+format(1<<i,'x')+' /bin/busybox grep ^Cpus_allowed_list: /proc/self/status' for i in range(4))+' && echo PIN_TASKS_PASS && echo IPI_AFTER && grep ^IPI /proc/interrupts'
    t=x.query(a,q,ram=True)
    need(re.search(r'(?m)^PIN_TASKS_PASS\s*$',t) and re.findall(r'(?m)^Cpus_allowed_list:\s*(\d+)\s*$',t)==['0','1','2','3'],'Four-core affinity gate failed')
    for n,b,c,delta in ipi_rows(t):a.note(f'IPI{n} before={b} after={c} delta={delta}; snapshot only')
    a.note('STEP43_CPU4_RAM_PASS; saved single-core r3 unchanged; no stress/hotplug test')


def main():
    need(os.geteuid()==0 and not sys.argv[1:],'Run sudo preserving HOME; no arguments')
    y=load('e850-r3-cpu2-remap.py','717a1c869ef44ebdb9dba9575f9a81dfc0b8bf8a9764e09df90015a8cb6a1101')
    x=load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d')
    d=x.load('e850-r3-default.py','badea3818a4c8762ca775acb97960945d650dc3d203deaed64e4db1b83d12e71')
    b=x.load('e850-r2-test.py','7ff2311f36106378f4dbfa3d5d4b0052cc0e32d53286c934f881494da194ebe8');a=b.load_helper()
    path=P/('e850-r3-cpu4-test-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        try:
            a.note('LOG: '+str(path));need(prior_ok(x.checked(P/PRIOR,PRIOR_SHA).decode(errors='replace'),y),'STEP42 evidence missing')
            a.VARS=d.baseline(a);saved=d.desired(a,types.SimpleNamespace(FILES=x.FILES,SIZE=x.FILES[2][1]));oldargs=x.trial_args(saved['bootargs']);new=four_args(oldargs)
            archive=x.B/'r3-candidate-bl38hq4e/initramfs-r3.cpio.gz';x.off_guard(x.archive_scripts(gzip.decompress(x.checked(archive,x.AH))))
            a.host_guard();y.ram_query(x,a,d,oldargs);y.live_reg(x,a,y.CAND)
            p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
            need(any((v/'idVendor').is_file() and (v/'idProduct').is_file() and (v/'idVendor').read_text().strip()=='0403' and (v/'idProduct').read_text().strip()=='6001' for v in (p,*p.parents)),'Wrong FTDI UART')
            need(shutil.which('fuser'),'fuser missing');q=subprocess.run(['fuser',a.PORT],capture_output=True,text=True);need(q.returncode==1 and not q.stdout.strip() and not q.stderr.strip(),'UART busy; close Minicom')
            need(input('RAM-only CPU4 trial; possible hang; lab approval and physical recovery access required. Type TEST-CPU4: ')=='TEST-CPU4','Not approved')
            a.note('RAM sync and BusyBox direct kernel reboot; not systemd shutdown')
            b.reboot_code=lambda helper:y.reboot_code(x,helper,d,oldargs)
            fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);old=termios.tcgetattr(fd)
            try:
                fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
                b.wait_reboot(a,fd)
                note=a.note
                def corrected_note(s):
                    note('CPU4_VOLATILE_GUARD_PASS; original CPU reg before remap; maxcpus=4; storage=off; no saveenv' if s=='CPU2_VOLATILE_GUARD_PASS; original CPU reg; maxcpus=2; storage=off; no saveenv' else s)
                a.note=corrected_note
                try:x.configure(a,fd,saved,new)
                finally:a.note=note
                y.remap(a,fd)
                a.send(fd,'booti 0x80000000 0x8c300000:0x254114 0x8c000000\r');t=a.read_uart(fd,85)
                need(uart_ok(t,x,y,d,new),'CPU4 UART count/physical IDs/storage/USB gate failed; no retry')
                runtime(x,y,a,d,new)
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

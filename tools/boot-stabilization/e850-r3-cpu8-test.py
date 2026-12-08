#!/usr/bin/env python3
"""STEP44: isolated eight-core RAM boot, reusing verified STEP43 helpers."""
import hashlib, re, sys, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-r3-cpu4-test-20261208-234102-b84fee.log'
PRIOR_SHA='f2def8ce474d587dc9a3414e3f48bae41e53d6c304b83018b9b065ca19f59849'
BASE_SHA='fed52e882aa6805a2131ac6450fe2492114b90f049680227db11baf23926a743'
WANT=[(1,0x100),(2,0x200),(3,0x300),(4,0x10000),(5,0x10100),(6,0x10200),(7,0x10300)]
Q='cat /proc/cmdline; uname -r; cat /proc/1/comm; cat /proc/mounts; echo ONLINE=$(cat /sys/devices/system/cpu/online); grep ^processor /proc/cpuinfo; test ! -e /sys/block/mmcblk0 && test ! -b /dev/mmcblk0 && test ! -d /sys/module/e850_cpuhp && echo RAM_STORAGE_OFF_CPUHP_UNLOADED'


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def exact(s,old,new,count=1):
    need(s.count(old)==count,'STEP43 helper anchor changed: '+old[:80])
    return s.replace(old,new)


def prior_ok(t,y):
    return ('[HOST] STEP43_CPU4_RAM_PASS; saved single-core r3 unchanged; no stress/hotplug test' in t.splitlines() and
            not re.search(r'(?m)^\[HOST\] STOP:',t) and sorted(y.secondary(t))==WANT[:3] and
            t.count('[HOST] LIVE_CPU_REG_PASS 0x0,0x1,0x2,0x3,0x100,0x101,0x102,0x103')==2 and
            re.findall(r'(?m)^Cpus_allowed_list:\s*(\d+)\s*$',t)==list('0123') and
            'PIN_TASKS_PASS' in t.splitlines() and 'ONLINE=0-3' in t.splitlines() and
            'RAM_STORAGE_OFF_CPUHP_UNLOADED' in t.splitlines())


def eight_args(old):
    args=old.split()
    need(args.count('maxcpus=4')==1 and args.count('e850.storage=off')==1 and args.count('cpuidle.off=1')==1,'Unexpected STEP43 args')
    return ' '.join('maxcpus=8' if v=='maxcpus=4' else v for v in args)


def ipi_rows(t):
    before,sep,after=t.partition('\nIPI_AFTER\n')
    need(sep and '\nIPI_BEFORE\n' in before,'Missing IPI snapshots')
    def row(s,n):
        r=re.findall(r'(?m)^IPI'+str(n)+r':((?:[ \t]+\d+){8})[ \t]+[^\d\s].*$',s)
        need(len(r)==1,'Missing eight-column IPI'+str(n))
        return tuple(map(int,r[0].split()))
    for n in (0,1):
        a,b=row(before,n),row(after,n)
        need(all(v>0 and w>=v for v,w in zip(a,b)),'IPI'+str(n)+' counter gate failed')
        yield n,a,b,tuple(w-v for v,w in zip(a,b))


def prepare():
    p=P/'e850-r3-cpu4-test.py';raw=p.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==BASE_SHA,'STEP43 helper identity mismatch')
    base=types.ModuleType('cpu4_verified');base.__file__=str(p)
    exec(compile(raw,str(p),'exec'),base.__dict__)
    def ram4_guard(x,a,d,old):
        need(base.runtime_ok(x.query(a,Q,ram=True),x,d,old),'Live four-core RAM baseline changed')
        a.note('CPU4_RAM_LIVE_GUARD_PASS')
    def reboot4(y,x,a,d,old):
        return exact(y.reboot_code(x,a,d,old),r'ONLINE=0-1\s*$',r'ONLINE=0-3\s*$')
    s=raw.decode()
    for old,new,count in (
        ('e850-r3-cpu4-test-\'+time.strftime','e850-r3-cpu8-test-\'+time.strftime',1),
        ("'STEP42 evidence missing'","'STEP43 evidence missing'",1),
        ('oldargs=x.trial_args(saved[\'bootargs\']);new=four_args(oldargs)',"oldargs=four_args(x.trial_args(saved['bootargs']));new=eight_args(oldargs)",1),
        ('y.ram_query(x,a,d,oldargs)','ram4_guard(x,a,d,oldargs)',1),
        ('RAM-only CPU4 trial','RAM-only CPU8 trial',1),
        ('TEST-CPU4','TEST-CPU8',2),
        ('y.reboot_code(x,helper,d,oldargs)','reboot4(y,x,helper,d,oldargs)',1),
        ('CPU4_VOLATILE_GUARD_PASS; original CPU reg before remap; maxcpus=4','CPU8_VOLATILE_GUARD_PASS; original CPU reg before remap; maxcpus=8',1),
        ('a.read_uart(fd,85)','a.read_uart(fd,100)',1),
        ('CPU4 UART count/physical IDs','CPU8 UART count/physical IDs',1),
        ('SMP: Total of 4 processors activated','SMP: Total of 8 processors activated',1),
        ('[stage1\\] CPU online: 0-3','[stage1\\] CPU online: 0-7',1),
        ('ONLINE=0-3\\s*$','ONLINE=0-7\\s*$',1),
        ("['0','1','2','3']","list('01234567')",2),
        ('Four-CPU RAM runtime','Eight-CPU RAM runtime',1),
        ('Four-core affinity gate','Eight-core affinity gate',1),
        ('for i in range(4)','for i in range(8)',1),
        ('STEP43_CPU4_RAM_PASS; saved single-core r3 unchanged; no stress/hotplug test','STEP44_CPU8_RAM_PASS; saved single-core r3 unchanged; no stress/hotplug test',1),
    ):s=exact(s,old,new,count)
    m=types.ModuleType('cpu8_trial');m.__file__=str(p)
    exec(compile(s,'<verified STEP43 adapted to eight cores>','exec'),m.__dict__)
    m.PRIOR=PRIOR;m.PRIOR_SHA=PRIOR_SHA;m.WANT=WANT;m.prior_ok=prior_ok;m.eight_args=eight_args
    m.ram4_guard=ram4_guard;m.reboot4=reboot4;m.ipi_rows=ipi_rows
    return m


if __name__=='__main__':
    try:
        need(not sys.argv[1:],'No arguments supported')
        sys.exit(prepare().main())
    except (Exception,KeyboardInterrupt) as ex:
        print('STOP: '+str(ex)+'; no retry',file=sys.stderr);sys.exit(1)

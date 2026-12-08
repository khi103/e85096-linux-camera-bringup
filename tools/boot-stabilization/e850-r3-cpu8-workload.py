#!/usr/bin/env python3
"""STEP45: thermal readiness and one bounded RAM-only CPU workload."""
import hashlib, os, re, shlex, sys, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-r3-cpu8-test-20261208-235029-19221f.log'
PRIOR_SHA='d17aa102bd1a12b01b6a79c08a189bccb08ed4a847a7daaea24d7f97a3742445'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
REGS=(0,1,2,3,0x100,0x101,0x102,0x103)
MPIDRS=(0,0x100,0x200,0x300,0x10000,0x10100,0x10200,0x10300)
DIGEST='bb9f8df61474d25e71fa00722318cd387396ca1736605e1248821cc0de3d3af8'
MOUNTS={('none','/','rootfs'),('proc','/proc','proc'),('sysfs','/sys','sysfs'),('devtmpfs','/dev','devtmpfs'),('configfs','/sys/kernel/config','configfs')}
Q='cat /proc/cmdline; uname -r; cat /proc/1/comm; cat /proc/mounts; echo ONLINE=$(cat /sys/devices/system/cpu/online); grep ^processor /proc/cpuinfo; test ! -e /sys/block/mmcblk0 && test ! -b /dev/mmcblk0 && test ! -d /sys/module/e850_cpuhp && echo RAM_STORAGE_OFF_CPUHP_UNLOADED'
THERMAL=r'''echo THERMAL_BEGIN; for z in /sys/class/thermal/thermal_zone*; do [ -d "$z" ] || continue; t=$(cat "$z/type" 2>/dev/null) || t=UNREADABLE; v=$(cat "$z/temp" 2>/dev/null) || v=UNREADABLE; printf 'ZONE %s %s %s\n' "$z" "$t" "$v"; done; echo THERMAL_END; for p in /sys/devices/system/cpu/cpufreq/policy*; do [ -d "$p" ] || continue; printf 'POLICY %s\n' "$p"; for f in related_cpus scaling_cur_freq scaling_governor; do printf '%s=' "$f"; cat "$p/$f" 2>/dev/null || echo UNREADABLE; done; done; echo DT_THERMAL_NODES; ls /sys/firmware/devicetree/base/thermal-zones 2>/dev/null || true; echo UPTIME; cat /proc/uptime; echo APPLETS_BEGIN; /bin/busybox --list; echo APPLETS_END'''


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def checked(p,h):
    raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==h,'Identity mismatch: '+p.name);return raw


def load(name,h):
    p=P/name;m=types.ModuleType(name.replace('-','_'));m.__file__=str(p)
    exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m


def prior_args(t):
    lines=t.splitlines();need('[HOST] STEP44_CPU8_RAM_PASS; saved single-core r3 unchanged; no stress/hotplug test' in lines and not re.search(r'(?m)^\[HOST\] STOP:',t),'STEP44 not complete')
    ids=[(int(n),int(v,16)) for n,v in re.findall(r'(?m)^\[\s*\d+\.\d+\].*?CPU(\d+): Booted secondary processor (0x[0-9a-fA-F]+)\b',t)]
    need(sorted(ids)==list(enumerate(MPIDRS))[1:] and 'ONLINE=0-7' in lines and 'PIN_TASKS_PASS' in lines and re.findall(r'(?m)^Cpus_allowed_list:\s*(\d+)\s*$',t)==list('01234567'),'STEP44 CPU evidence incomplete')
    need(t.count('[HOST] LIVE_CPU_REG_PASS 0x0,0x1,0x2,0x3,0x100,0x101,0x102,0x103')==2,'STEP44 DT evidence incomplete')
    a=re.findall(r'(?m)^\[\s*\d+\.\d+\].*?Kernel command line: (.*)$',t)
    need(len(a)==1 and all(a[0].split().count(v)==1 for v in ('maxcpus=8','e850.storage=off','cpuidle.off=1')),'Unexpected prior cmdline')
    return a[0].strip()


def guard(t,args):
    mounts=re.findall(r'(?m)^([^ \n]+) (/[^ \n]*) ([^ \n]+) [^ \n]+ \d+ \d+\s*$',t)
    return (len([x for x in t.splitlines() if x.startswith('stack_depot_disable=')])==1 and args in t.splitlines() and REL in t.splitlines() and 'busybox' in t.splitlines() and len(mounts)==5 and set(mounts)==MOUNTS and 'ONLINE=0-7' in t.splitlines() and re.findall(r'(?m)^processor\s*:\s*(\d+)\s*$',t)==list('01234567') and 'RAM_STORAGE_OFF_CPUHP_UNLOADED' in t.splitlines())


def thermal_ready(t):
    lines=t.splitlines()
    need(lines.count('THERMAL_BEGIN')==lines.count('THERMAL_END')==1,'Missing thermal snapshot boundaries')
    start,end=lines.index('THERMAL_BEGIN'),lines.index('THERMAL_END')
    need(start<end,'Thermal snapshot order')
    rows=[];seen=set();clusters=set()
    for l in lines[start+1:end]:
        m=re.fullmatch(r'ZONE (/sys/class/thermal/thermal_zone\d+) ([A-Za-z0-9_.-]+) (-?\d{1,6}|UNREADABLE)',l)
        if not m:return [],'unparseable sensor response'
        path,typ,v=m.groups()
        if path in seen:return [],'duplicate thermal zone'
        seen.add(path)
        if v=='UNREADABLE' or not 0<int(v)<65000:return [],'missing, invalid or >=65 C thermal reading'
        rows.append(path+'/temp')
        label=re.sub(r'[^a-z0-9]','',typ.lower())
        for c in (0,1):
            if label in (f'cpucl{c}',f'cpucluster{c}',f'cpucl{c}thermal',f'cpucluster{c}thermal',f'cluster{c}thermal'):
                clusters.add(c)
    if clusters!={0,1}:return [],'two identifiable CPU cluster thermal zones not established'
    need(lines.count('APPLETS_BEGIN')==lines.count('APPLETS_END')==1,'Missing applet list')
    a,b=lines.index('APPLETS_BEGIN'),lines.index('APPLETS_END')
    need(end<a<b,'Applet list order')
    if not {'taskset','dd','sha256sum','timeout','sh','cat','grep','dmesg'}<=set(lines[a+1:b]):return [],'required BusyBox applet absent'
    return rows,''


def workload(paths):
    need(paths and all(re.fullmatch(r'/sys/class/thermal/thermal_zone\d+/temp',p) for p in paths),'Invalid thermal paths')
    # Fixed-size work, no unlimited loops or persistent files. Recheck at target before launch.
    worker=r'''i=$1; want=$2; a=$(/bin/busybox grep '^Cpus_allowed_list:' /proc/self/status); set -- $a; [ "$2" = "$i" ] || exit 1; out=$(/bin/busybox dd if=/dev/zero bs=65536 count=64 2>/dev/null | /bin/busybox sha256sum) || exit 1; set -- $out; [ "$1" = "$want" ] || exit 1; printf 'WORKER %s %s\n' "$i" "$1"'''
    code=r'''check_temp(){ lim=$1; shift; for z in "$@"; do v=$(/bin/busybox cat "$z") || return 1; case "$v" in ''|*[!0-9]*) return 1;; esac; [ ${#v} -le 6 ] && [ "$v" -gt 0 ] && [ "$v" -lt "$lim" ] || return 1; printf 'TEMP %s %s\n' "$z" "$v"; done; }; '''
    zone_args=' '.join(paths)
    code+='echo TEMP_BEFORE; if ! check_temp 65000 '+zone_args+'; then echo WORKLOAD_BLOCKED_TEMP; exit 0; fi; '
    code+='pids=""; for i in 0 1 2 3 4 5 6 7; do mask=$(printf "%x" "$((1<<i))"); /bin/busybox timeout -s KILL 5 /bin/busybox taskset "$mask" /bin/busybox sh -c '+shlex.quote(worker)+' worker "$i" '+DIGEST+' & pids="$pids $!"; done; '
    code+='bad=0; for p in $pids; do wait "$p" || bad=1; done; echo TEMP_AFTER; if ! check_temp 70000 '+zone_args+'; then echo WORKLOAD_POST_TEMP_FAIL; exit 0; fi; if [ "$bad" = 0 ]; then echo WORKERS_DONE; else echo WORKER_FAILURE; fi'
    cmd='/bin/busybox sh -c '+shlex.quote(code)
    need(len(cmd.encode())<3500,'Workload command too long; no launch')
    return cmd


def workload_ok(t,paths):
    lines=t.splitlines()
    if not all(lines.count(m)==1 for m in ('TEMP_BEFORE','TEMP_AFTER','WORKERS_DONE')):return False
    a,b,c=(lines.index(m) for m in ('TEMP_BEFORE','TEMP_AFTER','WORKERS_DONE'))
    if not a<b<c:return False
    for section,limit in ((lines[a+1:b],65000),(lines[b+1:c],70000)):
        rows=[re.fullmatch(r'TEMP (\S+) (\d+)',v) for v in section if v.startswith('TEMP ')]
        if not all(rows) or [m[1] for m in rows]!=paths or not all(0<int(m[2])<limit for m in rows):return False
    return (not any(x in lines for x in ('WORKER_FAILURE','WORKLOAD_BLOCKED_TEMP','WORKLOAD_POST_TEMP_FAIL')) and sorted(re.findall(r'(?m)^WORKER ([0-7]) ([a-f0-9]{64})$',t))==[(str(i),DIGEST) for i in range(8)])


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Run ordinary WSL user, no sudo or arguments')
    path=P/('e850-r3-cpu8-workload-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as log:
        def note(s):
            print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path));args=prior_args(checked(P/PRIOR,PRIOR_SHA).decode(errors='replace'))
            x=load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d')
            y=load('e850-r3-cpu2-remap.py','717a1c869ef44ebdb9dba9575f9a81dfc0b8bf8a9764e09df90015a8cb6a1101')
            a=load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            need(guard(x.query(a,Q,ram=True),args),'Live CPU8 RAM guard failed')
            y.live_reg(x,a,REGS);a.note('CPU8_RAM_LIVE_GUARD_PASS')
            t=x.query(a,THERMAL,ram=True);paths,why=thermal_ready(t)
            if not paths:a.note('STEP45_WORKLOAD_NOT_RUN: '+why);a.note('STEP45_THERMAL_EVIDENCE_COMPLETE');return 0
            a.note('THERMAL_READINESS_PASS; conservative experimental thresholds, not rated limits')
            if input('Keep cooling unobstructed, lab approval and physical access required. Type TEST-CPU8-WORK for one fixed 4 MiB hash per CPU (Enter skips): ')!='TEST-CPU8-WORK':a.note('STEP45_WORKLOAD_NOT_RUN: not approved');a.note('STEP45_THERMAL_EVIDENCE_COMPLETE');return 0
            need(guard(x.query(a,Q,ram=True),args),'CPU8 RAM guard changed; no workload')
            t=x.query(a,workload(paths),ram=True);need(workload_ok(t,paths),'Bounded workload or thermal gate failed; no retry')
            need(guard(x.query(a,Q,ram=True),args),'Post-workload RAM guard failed')
            # Scan the current kernel ring buffer without clearing it.
            t=x.query(a,r'''echo DMESG_CHECK_BEGIN; d=$(/bin/busybox dmesg); if [ $? -ne 0 ]; then echo DMESG_READ_FAIL; else printf '%s\n' "$d" | /bin/busybox grep -Ei 'kernel panic|Oops:|(^|[^a-z])BUG:|soft lockup|hard lockup|rcu.*stall|watchdog.*lockup|thermal.*critical'; r=$?; [ "$r" -eq 1 ] || echo DMESG_MATCH_OR_ERROR; fi; echo DMESG_CHECK_END''',ram=True)
            need(re.search(r'(?m)^DMESG_CHECK_BEGIN\s*\nDMESG_CHECK_END\s*$',t),'Kernel fault/thermal messages or incomplete scan; inspect')
            a.note('STEP45_CPU8_BOUNDED_PASS; eight verified hashes; no long stress/hotplug test')
            a.note('STEP45_THERMAL_EVIDENCE_COMPLETE')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; no retry or forced power cut');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

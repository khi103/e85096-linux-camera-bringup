#!/usr/bin/env python3
"""STEP45-B: diagnose missing thermal readings, without probing new hardware."""
import gzip, hashlib, os, re, subprocess, sys, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
W=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4'
O=W/'build'; S=W/'vendor-src'
PRIOR='e850-r3-cpu8-workload-20261209-000411-6626db.log'
SHA='15ad4a5dbb1bed4ae712edcb8045cb1ecd135b863d0634ee24ace75db87beaf8'
LABELS=('LITTLE0','LITTLE1','G3D')
MODS=re.compile(r'thermal|tmu|cpufreq|exynos[-_]acme|freq[-_]qos|cooling|exynos[-_]dm|(?:^|/)ems\.ko',re.I)


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def digest(b): return hashlib.sha256(b).hexdigest()


def checked(p,h):
    b=p.read_bytes();need(digest(b)==h,'Identity mismatch: '+str(p));return b


def load(name,h):
    p=P/name;m=types.ModuleType(name.replace('-','_'));m.__file__=str(p)
    exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m


def prior_args(t,w):
    lines=t.splitlines()
    need('[HOST] CPU8_RAM_LIVE_GUARD_PASS' in lines and '[HOST] STEP45_THERMAL_EVIDENCE_COMPLETE' in lines and '[HOST] STEP45_WORKLOAD_NOT_RUN: missing, invalid or >=65 C thermal reading' in lines and not any(s.startswith('[HOST] STOP:') or 'STEP45_CPU8_BOUNDED_PASS' in s for s in lines),'Unexpected STEP45 result')
    need(re.findall(r'(?m)^ZONE /sys/class/thermal/thermal_zone\d+ (\S+) UNREADABLE$',t)==list(LABELS),'Prior thermal evidence changed')
    g=t.split('[HOST] for d in ',1)[0]
    args=[s for s in g.splitlines() if s.startswith('stack_depot_disable=')]
    need(len(args)==1 and w.guard(g,args[0]),'Prior RAM guard missing')
    return args[0]


def archive_names(raw):
    pos=0;names=[]
    while pos+110<=len(raw):
        need(raw[pos:pos+6] in (b'070701',b'070702'),'Unexpected CPIO format')
        f=[int(raw[pos+6+8*i:pos+14+8*i],16) for i in range(13)]
        start=pos+110;end=start+f[11];last=((end+3)&~3)+f[6]
        need(f[11]>0 and end<=len(raw) and raw[end-1]==0 and last<=len(raw),'Invalid CPIO entry')
        name=raw[start:end-1].decode().removeprefix('./');pos=(last+3)&~3
        if name=='TRAILER!!!':return names
        names.append(name)
    raise RuntimeError('No CPIO trailer')


def local(a,w):
    def git(*args):
        return subprocess.run(['git','-C',str(S),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90).stdout
    need(git('rev-parse','HEAD').decode().strip()=='3b6b9ca5103485746684be1921bc01c0c04c8420','Source HEAD changed')
    delta=checked(W/'combined.diff','60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10')
    need(git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==delta and not git('ls-files','--others','--exclude-standard').strip(),'Tracked source identity changed')
    cfg=checked(O/'.config','ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777').decode()
    a.note('THERMAL_CONFIG\n'+'\n'.join(s for s in cfg.splitlines() if re.search(r'CONFIG_.*(?:THERMAL|TMU|CPU_FREQ|CPUFREQ|EXYNOS_ACME|ACPM|EMS|DEVFREQ)',s)))
    arc=W.parent/'r3-candidate-bl38hq4e/initramfs-r3.cpio.gz'
    names=archive_names(gzip.decompress(checked(arc,'fc7a05a4a105503d537fde6a24389085628723ec4d298d9ec141dd2671407d2d')))
    a.note('ARCHIVE_KO_MATCHES\n'+'\n'.join(s for s in names if s.endswith('.ko') and MODS.search(s)))
    root=O/'module-root/lib/modules'/w.REL
    need(root.is_dir(),'Staged modules not found')
    modules=sorted(p for p in root.rglob('*.ko') if MODS.search(str(p.relative_to(root))))
    for p in modules:a.note('STAGED_KO '+str(p.relative_to(root))+' SHA256 '+digest(p.read_bytes()))
    for n in ('modules.dep','modules.alias','modules.softdep'):
        p=root/n
        if p.is_file():a.note(n+'\n'+'\n'.join(s for s in p.read_text(errors='replace').splitlines() if MODS.search(s))[:18000])
        else:a.note('LOCAL_METADATA_ABSENT '+n)
    patterns=[('drivers/thermal',r'(?i)thermal_zone_of_sensor_register|devm_thermal_zone_of_sensor_register|of_thermal_get_temp|temp_show|tmu_get_temp|exynos_get_temp|acpm_tmu|thermal-sensors'),('drivers/cpufreq',r'(?i)exynos_acme_probe|cpufreq_register_driver|exynos_cpufreq_probe'),('arch/arm64/boot/dts',r'(?i)LITTLE0\s*\{|LITTLE1\s*\{|thermal-sensors\s*=|samsung,exynos[^" ]*tmu')]
    for prefix,pat in patterns:
        files=[S/n for n in git('ls-files','-z','--',prefix).decode().split('\0') if n.endswith(('.c','.h','.dts','.dtsi'))]
        if prefix.endswith('/dts'):files=[p for p in files if re.search(r'3830|850|erd',p.name,re.I)]
        count=0
        for p in files:
            lines=p.read_text(errors='replace').splitlines();indices=set()
            for i,l in enumerate(lines):
                if re.search(pat,l):indices.update(range(max(0,i-4),min(len(lines),i+8)))
            if not indices:continue
            a.note('SOURCE '+str(p.relative_to(S))+' SHA256 '+digest(p.read_bytes())+'\n'+'\n'.join(f'{i+1}: {lines[i]}' for i in sorted(indices)[:100]));count+=1
            if count>=16: a.note('SOURCE_OUTPUT_LIMIT '+prefix);break
    a.note('STEP45B_LOCAL_EVIDENCE_COMPLETE; source/staging only, not driver execution')


def zone_query(i):
    z='/sys/class/thermal/thermal_zone'+str(i)
    return 'echo ZONE_BEGIN_'+str(i)+'; z='+z+'; ls -ld "$z" "$z/device" "$z/of_node" 2>&1; cat "$z/type"; echo MODE; cat "$z/mode" 2>&1; echo TEMP_READ; /bin/busybox timeout -s KILL 5 /bin/busybox cat "$z/temp" 2>&1; r=$?; echo TEMP_RC=$r; echo ZONE_END_'+str(i)


def zone_result(t,i):
    l=t.splitlines();b='ZONE_BEGIN_'+str(i);e='ZONE_END_'+str(i)
    need(l.count(b)==l.count(e)==1 and l.index(b)<l.index(e),'Zone response incomplete')
    section=l[l.index(b)+1:l.index(e)]
    need(LABELS[i] in section,'Zone type changed')
    rc=[int(s[8:]) for s in section if re.fullmatch(r'TEMP_RC=\d+',s)]
    need(len(rc)==1,'Temperature return code missing')
    need(rc[0] not in (124,137,143),'Temperature read timed out; no retry')
    return rc[0]


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    path=P/('e850-r3-thermal-audit-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as log:
        def note(s):
            print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path))
            w=load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3')
            args=prior_args(checked(P/PRIOR,SHA).decode(errors='replace'),w)
            a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            x=w.load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d')
            local(a,w)
            need(w.guard(x.query(a,w.Q,ram=True),args),'Live RAM baseline changed')
            a.note('CPU8_RAM_LIVE_GUARD_PASS')
            for i in range(3):
                t=x.query(a,zone_query(i),ram=True);a.note('ZONE '+LABELS[i]+' TEMP_RC='+str(zone_result(t,i)))
            queries=[('DRIVER_INVENTORY',r'echo MODULES; grep -Ei "thermal|tmu|cpufreq|acme|freq_qos|cooling|exynos_dm|^ems " /proc/modules || true; echo BINDINGS; for p in /sys/bus/platform/devices/*tmu* /sys/bus/platform/devices/*thermal* /sys/bus/platform/devices/*cpufreq* /sys/bus/platform/drivers/*tmu* /sys/bus/platform/drivers/*thermal* /sys/bus/platform/drivers/*cpufreq*; do [ -e "$p" ] || continue; ls -ld "$p" "$p/driver" "$p/of_node" 2>&1; done; echo POLICIES; ls -ld /sys/devices/system/cpu/cpufreq/policy* 2>&1; true'),('THERMAL_DT',r'for d in /sys/firmware/devicetree/base/thermal-zones/LITTLE0 /sys/firmware/devicetree/base/thermal-zones/LITTLE1 /sys/firmware/devicetree/base/thermal-zones/G3D; do echo NODE=$d; for f in thermal-sensors polling-delay polling-delay-passive; do echo PROP=$f; if [ -r "$d/$f" ]; then /bin/busybox od -An -tx1 "$d/$f"; else echo ABSENT; fi; done; done'),('THERMAL_DMESG',r'd=$(/bin/busybox dmesg) && { printf "%s\n" "$d" | grep -Ei "thermal|tmu|cpufreq|acme|cooling|freq_qos|defer" | tail -80; true; }')]
            for label,q in queries:
                a.note('BEGIN '+label);x.query(a,q,ram=True);a.note('END '+label)
            a.note('STEP45B_THERMAL_CAUSE_EVIDENCE_COMPLETE; no driver load or workload')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; no retry or forced power cut');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

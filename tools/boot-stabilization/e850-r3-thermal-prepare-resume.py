#!/usr/bin/env python3
"""Resume STEP45-C after the host archive-count guard, without a board change."""
import hashlib, re, subprocess, sys, types
from pathlib import Path
P = Path('/mnt/c/Users/Public')
BASE = 'e850-r3-thermal-prepare.py'
BASE_SHA = '2958b0cabb3912ca8deb46a785c149855b09d98b03b473f512ab60aae489c837'
FAILED = 'e850-r3-thermal-prepare-20261209-002451-addfac.log'
FAILED_SHA = 'c028106c43ff83cdf73ebc102a737f6f6ddba69362e76516b6fd74fa0ed891ce'
RTC = 'bin/e850-rtc-s2mpu12.ko'
REL = '5.10.157-debian-r3-g3b6b9ca51034-dirty'


def need(ok, msg):
    if not ok: raise RuntimeError(msg)


def verified(p, h):
    raw = p.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == h, 'Identity mismatch: '+p.name)
    return raw


def failure_ok(t):
    lines=t.splitlines()
    return (lines.count('[HOST] TARGETED_SOURCE_CAPTURE_COMPLETE; manual safety review still required')==1
            and [v for v in lines if v.startswith('[HOST] STOP:')]==['[HOST] STOP: Archive module inventory changed; no retry']
            and not any(v.startswith(('[HOST] LIVE_THERMAL_PROVIDER_IDENTITIES_PASS','[HOST] LOCAL_BUNDLE_READY','[HOST] STEP45C_PREPARE_PASS')) for v in lines)
            and bool(re.search(r'(?m)^\[HOST\] SOURCE drivers/thermal/samsung/exynos_tmu_v2\.c SHA256 3771d2c0d7edb5a8a1e048051bf1f1ac67d7436c571aea133794e1afa3b96451;',t)))


def archive_inventory(a, names):
    modules=[n for n in names if n.endswith('.ko')]
    prefix='lib/modules/'+REL+'/'
    early=[n[len(prefix):] for n in modules if n.startswith(prefix)]
    outside=[n for n in modules if not n.startswith(prefix)]
    a.note('ARCHIVE_MODULE_COUNT total='+str(len(modules))+' release_tree='+str(len(early))+' outside='+repr(outside))
    a.note('ARCHIVE_MODULE_PATHS\n'+'\n'.join(modules))
    need(len(modules)==43 and len(set(modules))==43 and len(early)==42 and outside==[RTC], 'Unexpected exact archive inventory')
    need(all(n.startswith('kernel/') or n.startswith('extra/') for n in early), 'Unexpected release module path')
    a.note('ARCHIVE_INVENTORY_PASS 42 release-tree + 1 separate RTC; archive SHA unchanged')
    return set(early)


def resume_source(a, m):
    t=verified(P/FAILED,FAILED_SHA).decode(errors='replace')
    need(failure_ok(t),'Prior STEP45-C checkpoint missing')
    def git(*args):
        return subprocess.run(['git','-C',str(m.S),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90).stdout
    need(git('rev-parse','HEAD').decode().strip()=='3b6b9ca5103485746684be1921bc01c0c04c8420','Source HEAD changed')
    need(git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==m.checked(m.W/'combined.diff','60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10') and not git('ls-files','--others','--exclude-standard').strip(),'Source identity changed')
    m.checked(m.O/'.config','ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777')
    for rel,h in [('drivers/thermal/samsung/exynos_tmu_v2.c','3771d2c0d7edb5a8a1e048051bf1f1ac67d7436c571aea133794e1afa3b96451'),('drivers/thermal/samsung/exynos_acpm_tmu.c','d9901c953cfb54365cc440e78f71e85d94efdd83fdd5e490197af16d6c877ce0')]:
        m.checked(m.S/rel,h)
    a.note('PRIOR_STEP45C_SOURCE_REUSED; no repeated source dump; actual driver activation still NOT RUN')


def once(s, old, new):
    need(s.count(old)==1,'Verified helper anchor mismatch: '+old[:90]);return s.replace(old,new,1)


def prepare():
    raw=verified(P/BASE,BASE_SHA);s=raw.decode()
    s=once(s,"'e850-r3-thermal-prepare-'+time.strftime", "'e850-r3-thermal-prepare-resume-'+time.strftime")
    s=once(s,'            source(a)\n','            resume_source(a)\n')
    s=once(s,"            prefix='lib/modules/'+REL+'/';early={n[len(prefix):] for n in names if n.startswith(prefix) and n.endswith('.ko')};need(len(early)==43,'Archive module inventory changed')",'            early=archive_inventory(a,names)')
    s=once(s,"STEP45C_PREPARE_PASS; no transfer, module load, workload or reboot","STEP45C_RESUME_PREPARE_PASS; no transfer, module load, workload or reboot")
    # Canonicalize provider OF path before comparing platform symlinks; collect additional properties.
    s=once(s,'echo NODE="$d"; for f in compatible status tmu_name;', 'd=$(readlink -f "$d") || exit 1; echo NODE="$d"; for f in compatible status tmu_name cpu_domain;')
    s=once(s,'for f in phandle linux,phandle id sensors cal_id hotplug_enable hotplug_in_threshold hotplug_out_threshold;', 'for f in phandle linux,phandle id sensors cal_id hotplug_enable hotplug_in_threshold hotplug_out_threshold use-pi-thermal;')
    m=types.ModuleType('thermal_prepare_resume');m.__file__=str(P/BASE)
    exec(compile(s,'<verified thermal prepare resume>','exec'),m.__dict__)
    m.archive_inventory=archive_inventory;m.resume_source=lambda a:resume_source(a,m)
    return m


if __name__=='__main__':
    try:
        need(not sys.argv[1:],'No arguments supported');sys.exit(prepare().main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e)+'; no retry',file=sys.stderr);sys.exit(1)

#!/usr/bin/env python3
"""STEP47-C: host-only EMS mask defect review and unapplied patch candidate."""
import difflib, hashlib, os, re, subprocess, sys, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
W=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4'
S=W/'vendor-src'
LOG='e850-r3-freq-qos-test-20261209-101430-62f344.log'
LOG_SHA='b5725750f3651ab99eb6741c2a51293894a073cd12bc7cc33bd421f87ab257cf'
DYNAMIC='kernel/sched/ems/ecs_dynamic.c'
DYNAMIC_SHA='e04bc8ebd43247984f391159d91e24f05f42653f5c73ea4771ee36c95f87f595'
REVIEW_SHA='77e466bc7e5a7c698e7399477534d998eda26994e785632052280454333eea2e'


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def sha(b): return hashlib.sha256(b).hexdigest()


def checked(p,h):
    b=p.read_bytes();need(sha(b)==h,'Identity mismatch: '+p.name);return b


def prior_ok(t):
    lines=t.splitlines(); markers=re.findall(r'(?m)^\[HOST\] E850_RES_[0-9a-f]{10} (\d+)$',t)
    required=['[HOST] STEP47A_QOS_SOURCE_AND_STAGE_IDENTITY_PASS','[HOST] QOS_PRECONDITIONS_PASS','[HOST] QOS_RAM_LOAD_AND_BIND_PASS','[HOST] RC=0','[HOST] STEP47B_QOS_RAM_PASS; no CPUFreq policy, EMS/TMU/ACME load, workload or reboot','ONLINE=0-7','RAM_STORAGE_OFF_CPUHP_UNLOADED']
    dt='[HOST] GOV_NODE /sys/firmware/devicetree/base/ems/'
    dynamic=dt+'ecs_dynamic\n\n[HOST]  00 00 00 01'
    stage=dt+'ecs\n\n[HOST]  00 00 00 00'
    return (len(markers)==70 and set(markers)=={'0'} and all(x in lines for x in required)
            and dynamic in t and stage in t
            and '[HOST] DOMAIN /sys/firmware/devicetree/base/ems/ecs_dynamic/domain0\n\n[HOST] cpus=0-7\n\n[HOST] default-cpus=0-3' in t
            and not any(x.startswith(('[HOST] STOP:', '[HOST] FAILED_PHASE=', '[HOST] ACM_STOP:')) for x in lines))


def git(*args, data=None):
    r=subprocess.run(['git','-C',str(S),*args],input=data,capture_output=True,timeout=90,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'))
    need(r.returncode==0,'git '+args[0]+' failed: '+r.stderr.decode(errors='replace')[:500]);return r.stdout


def candidate(raw):
    # Seed the per-domain mask with the full declared domain; preserve default-cpus
    # as the existing throttle floor. Reject malformed masks instead of hiding errors.
    old='\tif (!of_property_read_string(dn, "default-cpus", &buf))\n\t\tcpulist_parse(buf, &domain->default_cpus);\n\n\tif (!of_property_read_string(dn, "cpus", &buf))\n\t\tcpulist_parse(buf, &domain->cpus);\n'
    new='\tif (of_property_read_string(dn, "default-cpus", &buf) ||\n\t    cpulist_parse(buf, &domain->default_cpus) ||\n\t    of_property_read_string(dn, "cpus", &buf) ||\n\t    cpulist_parse(buf, &domain->cpus) ||\n\t    cpumask_empty(&domain->default_cpus) ||\n\t    !cpumask_subset(&domain->default_cpus, &domain->cpus) ||\n\t    !cpumask_subset(&domain->cpus, cpu_possible_mask)) {\n\t\tkfree(domain);\n\t\treturn -EINVAL;\n\t}\n\tcpumask_copy(&domain->governor_cpus, &domain->cpus);\n'
    t=raw.decode('utf-8');need(t.count(old)==1,'Exact dynamic initialization anchor missing')
    out=t.replace(old,new,1)
    return ''.join(difflib.unified_diff(t.splitlines(True),out.splitlines(True),'a/'+DYNAMIC,'b/'+DYNAMIC)).encode()


def collect(note):
    names=set('core_init et_init mlt_init ntu_init cpufreq_init ego_pre_init freqboost_init ecs_init emstune_init fv_init halo_governor_init lb_init mhdvfs_init ems_init_cpufreq_notifier ems_tick ems_enqueue_task ems_sched_fork_init'.split())
    paths=git('ls-files','--','kernel/sched/ems','include/trace/events','include/linux/ems.h').decode().splitlines()
    found=set();remaining=3000;refs=[]
    for name in paths:
        if Path(name).suffix not in ('.c','.h'): continue
        p=S/name;need(p.is_file() and not p.is_symlink(),'Source path mismatch: '+name)
        b=p.read_bytes();ls=b.decode(errors='replace').splitlines()
        if name!=DYNAMIC:
            for i,x in enumerate(ls):
                if re.search(r'\bstruct dynamic_dom\b|\bdomain->governor_cpus\b|\bamu_(?:core|const|inst|mem)\w*\s*\(|\bSYS_AMEVCNTR\w*',x):refs.append((name,i+1,x.strip()))
        if not name.startswith('kernel/sched/ems/'):continue
        for i,x in enumerate(ls):
            match=re.match(r'^(?:(?:static|inline|__init|void|int|bool|unsigned|long)\s+)*('+ '|'.join(sorted(names))+r')\s*\(',x)
            if not match:continue
            # Require an actual function body, not a prototype.
            sig='\n'.join(ls[i:i+10]);opening=sig.find('{');semi=sig.find(';')
            if opening<0 or (semi>=0 and semi<opening):continue
            end=next((j+1 for j in range(i,len(ls)) if ls[j]=='}'),len(ls))
            take=min(end-i,180,remaining);fn=match.group(1);found.add(fn)
            note('INIT_CONTEXT '+fn+' '+name+' SHA256='+sha(b)+' selected='+str(end-i)+' printed='+str(take))
            for j in range(i,i+take):note(str(j+1)+': '+ls[j])
            remaining-=take
            if take!=end-i:note('INIT_CONTEXT_LIMIT '+fn)
    note('INIT_FUNCTIONS_MISSING '+','.join(sorted(names-found)))
    note('DYNAMIC_AND_AMU_CROSSREF selected='+str(len(refs))+' printed='+str(min(180,len(refs))))
    for name,i,x in refs[:180]:note(name+':'+str(i)+': '+x)
    for name in ('include/soc/samsung/ect_parser.h','drivers/soc/samsung/ect_parser/ect_parser.c'):
        p=S/name
        if not p.is_file():note('ECT_SOURCE_MISSING '+name);continue
        ls=p.read_text(errors='replace').splitlines()
        if name.endswith('.h'):
            for i,x in enumerate(ls):
                if 'SYSFS_NODE_AP_THERMAL' in x:note('ECT_AP_THERMAL_NODE '+str(i+1)+': '+x)
        else:
            for i in range(1737,min(1765,len(ls))):note('ECT_DUMP_CONTEXT '+str(i+1)+': '+ls[i])
    build=W/'build'
    for n in ('.config','Module.symvers','include/config/kernel.release','include/generated/utsrelease.h','include/generated/compile.h'):
        p=build/n
        if not p.is_file():note('BUILD_FILE_MISSING '+n);continue
        b=p.read_bytes();note('BUILD_FILE '+n+' bytes='+str(len(b))+' SHA256='+sha(b))
        if n=='.config':
            for x in b.decode(errors='replace').splitlines():
                if re.search(r'CONFIG_(?:SCHED_EMS|ARM64_AMU|CPU_FREQ|ARM_EXYNOS_ACME|ARM_FREQ_QOS_TRACER|EXYNOS_ACPM_THERMAL|ECT|MODVERSIONS|MODULE_SIG|DEBUG_FS)',x):note(x)
        elif n not in ('Module.symvers',):note(b.decode(errors='replace').strip())


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    tag=time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()
    path=P/('e850-r3-ems-preflight-'+tag+'.log')
    with path.open('x',encoding='utf-8',newline='\n') as log:
        def note(s):print('[HOST] '+s,flush=True);log.write('[HOST] '+s+'\n');log.flush()
        try:
            note('LOG: '+str(path));need(prior_ok(checked(P/LOG,LOG_SHA).decode(errors='replace')),'STEP47-B evidence mismatch')
            note('STEP47B_PRIOR_QOS_PASS; no repeated module load')
            helper=P/'e850-r3-thermal-activation-review.py';v=types.ModuleType('review');v.__file__=str(helper);exec(compile(checked(helper,REVIEW_SHA),str(helper),'exec'),v.__dict__)
            need(git('rev-parse','HEAD').decode().strip()==v.HEAD,'Source HEAD changed')
            diff=checked(W/'combined.diff',v.DIFF_SHA);need(git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff and not git('ls-files','--others','--exclude-standard').strip(),'Source tree changed')
            raw=checked(S/DYNAMIC,DYNAMIC_SHA);note('EMS_SOURCE_IDENTITY_PASS')
            patch=candidate(raw);git('apply','--check','-',data=patch)
            need(sha((S/DYNAMIC).read_bytes())==DYNAMIC_SHA and git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff,'Dry-run changed source')
            dest=P/('e850-r3-ems-mask-candidate-'+tag+'.patch')
            with dest.open('xb') as f:f.write(patch)
            note('EMS_MASK_CANDIDATE_CHECK_PASS bytes='+str(len(patch))+' SHA256='+sha(patch)+'; unapplied; private '+dest.name)
            collect(note)
            need(git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff,'Source changed during collection')
            note('STEP47C_EMS_PREFLIGHT_EVIDENCE_COMPLETE; review required; no build or board access')
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e)+'; no retry');return 1
        finally:note('UPLOAD ONLY: '+str(path)+'; private source excerpts')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

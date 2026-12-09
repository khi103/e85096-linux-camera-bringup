#!/usr/bin/env python3
"""STEP47-D: read-only EMS/AMU prerequisites; no build, mount or driver load."""
import base64, hashlib, os, re, subprocess, sys, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-r3-ems-preflight-20261209-102421-38ce82.log'
PRIOR_SHA='7aa2bdacf862e16eb17adf9a5c3977a962702e94af051f9f23a9bfdfa9ebc312'
PATCH='e850-r3-ems-mask-candidate-20261209-102421-38ce82.patch'
PATCH_SHA='8f3a0b88ab46df020eb6205cb8940cf16eb82e4275dae11ecce33458f10cc0ca'
STAGE='/e850-thermal-stage-resume-20261209-005716-0c960f'


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def sha(b): return hashlib.sha256(b).hexdigest()


def checked(p,h):
    b=p.read_bytes();need(sha(b)==h,'Identity mismatch: '+p.name);return b


def load(n,h):
    p=P/n;b=checked(p,h);m=types.ModuleType(n.replace('-','_'));m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m


def prior_ok(t):
    ls=t.splitlines()
    required=['[HOST] STEP47B_PRIOR_QOS_PASS; no repeated module load','[HOST] EMS_SOURCE_IDENTITY_PASS','[HOST] EMS_MASK_CANDIDATE_CHECK_PASS bytes=854 SHA256='+PATCH_SHA+'; unapplied; private '+PATCH,'[HOST] CONFIG_SCHED_EMS=m','[HOST] CONFIG_ARM64_AMU_EXTN=y','[HOST] INIT_FUNCTIONS_MISSING ','[HOST] STEP47C_EMS_PREFLIGHT_EVIDENCE_COMPLETE; review required; no build or board access']
    return all(x in ls for x in required) and not any(x.startswith('[HOST] STOP:') for x in ls)


def collect(c,v,note):
    need(c.git('rev-parse','HEAD').decode().strip()==v.HEAD,'Source HEAD changed')
    diff=checked(c.W/'combined.diff',v.DIFF_SHA)
    need(c.git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff and not c.git('ls-files','--others','--exclude-standard').strip(),'Source tree changed')
    patch=checked(P/PATCH,PATCH_SHA);need(len(patch)==854 and patch==c.candidate(checked(c.S/c.DYNAMIC,c.DYNAMIC_SHA)),'Candidate changed')
    build=c.W/'build'
    for n,h in [('.config','ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777'),('Module.symvers','cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6'),('include/config/kernel.release','a930537968fdc9287f887c23d1a3183aa98a86319d4e0333e2640b4b315162d3'),('arch/arm64/boot/Image','7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')]:
        checked(build/n,h);note('BASELINE_BUILD_IDENTITY '+n+' '+h)
    note('EMS_BASELINE_AND_CANDIDATE_IDENTITY_PASS')
    for x in (build/'.config').read_text().splitlines():
        if re.search(r'CONFIG_.*(?:MHDVFS|HALO|AMU|SCHED_EMS|ENERGY_MODEL)',x):note(x)
    for n in ('Makefile','Kconfig'):
        p=c.S/'kernel/sched/ems'/n
        if p.is_file():
            b=p.read_bytes();need(len(b)<=32768,'Unexpected EMS build file size');note('EMS_BUILD_SELECTION '+n+' SHA256='+sha(b)+'\n'+b.decode(errors='replace'))
    # Complete AMU consumer files; no dependence on excerpt boundary heuristics.
    for n,h in [('mhdvfs.c','eee13dcefc2d05a71f508762446e4c1ad45661bf760e57b79fd277a14cd53ff2'),('multi_load.c','a72f1ef5875c4ceebe58015595e45317f053ec3754cf0c92f0fb052162bc10c8')]:
        raw=checked(c.S/'kernel/sched/ems'/n,h);ls=raw.decode(errors='replace').splitlines();need(len(ls)<=1500,'Unexpected source length')
        note('FULL_AMU_CONSUMER '+n+' SHA256='+h+' lines='+str(len(ls)))
        for i,x in enumerate(ls,1):note(str(i)+': '+x)
    groups=[('ARM64_AMU',('arch/arm64/kernel/cpufeature.c','arch/arm64/kernel/topology.c','arch/arm64/include/asm/cpufeature.h','arch/arm64/include/asm/topology.h','arch/arm64/include/asm/sysreg.h','arch/arm64/kernel/cpuinfo.c'),r'amu|activity monitors'),('EMS_PREREQUISITES',('kernel/sched/ems/core.c','kernel/sched/ems/main.c','kernel/sched/ems/tune.c','kernel/sched/ems/energy_table.c','kernel/sched/ems/cpufreq.c'),r'\b(?:init_data|emstune_mode_init|emstune_pm_qos_init|tex_init|cpumask_speed_init|ems_cpufreq_policy_notifier|ems_cpufreq_policy_callback|fv_dt_parse|fclamp_init|slack_timer_init)\s*\(|of_(?:find_node_by_path|find_node_by_name|get_child_by_name|property_read_\w+)\s*\(')]
    for group,names,pat in groups:
        remaining=2400
        for n in names:
            p=c.S/n
            if not p.is_file():note('SOURCE_ABSENT '+n);continue
            b=p.read_bytes();ls=b.decode(errors='replace').splitlines();idx=sorted({j for i,x in enumerate(ls) if re.search(pat,x,re.I) for j in range(max(0,i-15),min(len(ls),i+35))})
            take=idx[:min(900,remaining)];remaining-=len(take)
            note(group+' '+n+' SHA256='+sha(b)+' selected='+str(len(idx))+' printed='+str(len(take)))
            for i in take:note(str(i+1)+': '+ls[i])
            if len(take)!=len(idx):note('SOURCE_CONTEXT_LIMIT '+n)
    # Existing build recipe metadata, never execute it or expose key contents.
    for d in (c.W,build):
        for p in sorted(d.glob('build*.sh'))[:12]:
            if not p.is_file() or p.is_symlink():continue
            b=p.read_bytes();note('BUILD_RECIPE '+str(p.relative_to(c.W))+' SHA256='+sha(b))
            for x in b.decode(errors='replace').splitlines():
                if re.search(r'\bmake\b|\b(?:ARCH|LLVM|LLVM_IAS|CROSS_COMPILE|CLANG_TRIPLE|CC|LD|PATH)=',x):note(x[:600])
    need(c.git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff,'Source changed during review')
    note('HOST_AMU_PREREQUISITE_EVIDENCE_COMPLETE')


def commands(q,m,args,meta):
    pre,identity,dt,before,loadcmd,after,post=q.commands(m,args,meta)
    # Only reuse the postflight guard (QoS already loaded), not the load or old absence checks.
    guard=post
    qos=['test "$(readlink -f /sys/bus/platform/devices/freq-qos-tracer/driver)" = /sys/bus/platform/drivers/freq-qos-tracer','grep "^freq_qos_tracer " /proc/modules','( for p in /sys/devices/system/cpu/cpufreq/policy*; do [ ! -e "$p" ] || exit 1; done )']
    files=[]
    for n in m.FIRST[1:]:
        f=STAGE+'/'+Path(n).name;v=meta[n]
        files+=['test -f '+f+' && test ! -L '+f,'test "$(wc -c < '+f+')" -eq '+str(v['bytes']),'h=$(sha256sum '+f+') && printf "%s\\n" "$h" && test "${h%% *}" = '+v['sha256']]
    live=['echo CPU_FEATURES; cat /proc/cpuinfo','echo CPU_IDENTIFICATION_FILES; ls -1 /sys/devices/system/cpu/cpu0/regs/identification 2>&1; true','echo CPU_CACHED_IDS; ( for d in /sys/devices/system/cpu/cpu[0-7]/regs/identification; do [ -d "$d" ] || continue; for n in midr_el1 id_aa64pfr0_el1; do [ -r "$d/$n" ] || continue; echo "$d/$n"; cat "$d/$n" || exit 1; done; done )',
          'echo AMU_KERNEL_LOG; (set -o pipefail; /bin/busybox dmesg | grep -Ei "activity monitors|\\bamu\\b|AMUv|CPU features|cpufeature|undefined instruction|illegal instruction" | tail -n 80); echo AMU_LOG_PIPE_RC=$?',
          'echo EMS_PLATFORM; for d in /sys/bus/platform/devices/*; do [ -r "$d/of_node/compatible" ] || continue; if /bin/busybox tr \'\\000\' \'\\n\' < "$d/of_node/compatible" | grep -qx samsung,ems; then ls -ld "$d" "$d/of_node"; if [ -L "$d/driver" ]; then ls -ld "$d/driver"; else echo EMS_UNBOUND; fi; fi; done',
          'echo EMS_DT_TOP; ls -l /sys/firmware/devicetree/base/ems',
          'echo EMS_UARCH; d=/sys/firmware/devicetree/base/ems; if [ -e "$d/uarch-mlt" ]; then echo UARCH_MLT_PRESENT; /bin/busybox od -An -tx1 "$d/uarch-mlt"; else echo UARCH_MLT_ABSENT; fi',
          'echo EMS_DT_NODE_INVENTORY_LIMIT_220; find /sys/firmware/devicetree/base/ems -type d | head -n 220',
          'echo EMS_CORE_EGO_MASKS; for d in /sys/firmware/devicetree/base/ems/cpu-selection-domain/* /sys/firmware/devicetree/base/ems/ego/*; do [ -d "$d" ] || continue; echo NODE "$d"; ls -1 "$d"; for n in cpus default-cpus; do [ -f "$d/$n" ] || continue; printf "%s=" "$n"; /bin/busybox tr \'\\000\' \'\\n\' < "$d/$n"; done; done',
          'echo EMS_DT_MHDVFS; for d in /sys/firmware/devicetree/base/ems/*mhdvfs*; do [ -d "$d" ] || continue; ls -l "$d"; done; true',
          'echo POWER_DATA_NODES_LIMIT_100; if [ -d /sys/firmware/devicetree/base/power-data ]; then find /sys/firmware/devicetree/base/power-data -type d | head -n 100; else echo POWER_DATA_ABSENT; fi',
          'echo ECT_DEBUGFS_STATUS; ls -ld /sys/kernel/debug /sys/kernel/debug/ect /sys/kernel/debug/ect/ap_thermal 2>&1; true']
    return [('PREFLIGHT',guard+qos),('STAGED_IDENTITY',files),('LIVE_READ_ONLY',live),('POSTFLIGHT',guard+qos)]


def ps_code(q,r,m,args,meta):
    template=r.ps_code(None,m,args,STAGE,'unused',9891,meta);a="    $phase='PROMPT_RECOVERY'\n";z='}catch{\n'
    need(template.count(a)==template.count(z)==1,'Transport template changed')
    ps=template.split(a,1)[0]+"    $phase='PROMPT_CHECK'\n    $p.Write([string][char]13)\n    Write-Output (Receive '(?m)^/ #\\s*$' 20)\n"
    def lit(s):return "'"+s.replace("'","''")+"'"
    groups=commands(q,m,args,meta);need(groups[0][1]==groups[-1][1],'Guard layout changed')
    for label,cmds in groups:
        need(all(len(c)<=600 and '\n' not in c for c in cmds),'Oversized query')
        expr='@('+','.join(lit(c) for c in cmds)+')'
        if label=='PREFLIGHT':ps+='$guards='+expr+'\n';expr='$guards'
        if label=='POSTFLIGHT':expr='$guards'
        ps+='$phase='+lit(label)+'\nforeach($c in '+expr+'){Write-Output (Query $c)}\n'
    return ps+"Write-Output 'EMS_RUNTIME_READ_ONLY_COMPLETE'\n"+z+template.split(z,1)[1]


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    path=P/('e850-r3-ems-runtime-audit-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path));need(prior_ok(checked(P/PRIOR,PRIOR_SHA).decode(errors='replace')),'STEP47-C evidence mismatch')
            c=load('e850-r3-ems-preflight.py','3e3dec5df706c8386bfea5c95011df2a734d710df9cf8fd55974bc7b9d115138')
            v=load('e850-r3-thermal-activation-review.py',c.REVIEW_SHA)
            q=load('e850-r3-freq-qos-test.py','d989b94fc6d82275555914d0eac73cc4eb51f6c4541db126f966534418bb177b')
            t=checked(P/c.LOG,c.LOG_SHA).decode(errors='replace');need(c.prior_ok(t),'STEP47-B evidence mismatch')
            collect(c,v,lambda s:note('[HOST] '+s))
            r=load('e850-r3-thermal-stage-resume.py','5f6ee398602784e2aa6953839c4e69fd671685ae53bfef9d742c986d56faa4c2')
            m=r.load('e850-r3-thermal-stage.py','5a14f961bb4fd20958ef297927e9fccd5e95bd8ef4d8f4de802a04c90652384c')
            w=m.load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3')
            a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            args,meta=m.evidence(checked(P/m.PRIOR,m.PRIOR_SHA).decode(errors='replace'),w);need(w.guard(t,args),'Prior RAM guard mismatch')
            ps=ps_code(q,r,m,args,meta);need(len(base64.b64encode(ps.encode('utf-16-le')))<24000,'PowerShell command too large')
            rc,out=m.transport(a,ps);need(rc==0 and re.search(r'(?m)^EMS_RUNTIME_READ_ONLY_COMPLETE\s*$',out),'Live read-only capture incomplete')
            a.note('STEP47D_EMS_RUNTIME_AUDIT_COMPLETE; evidence only; no build, module load, mount or reboot')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; no retry or forced power cut');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path)+'; private source excerpts')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

#!/usr/bin/env python3
"""STEP47-B: one approved RAM-only freq-qos-tracer activation; no EMS/TMU load."""
import base64, hashlib, os, re, shlex, sys, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
REVIEW='e850-r3-thermal-activation-review-20261209-021704-118be9.log'
REVIEW_SHA='72c6ff45523b844b967779f26beda15ac5f2e06aef4cec8fc517f413a31d7a26'
STAGE_LOG='e850-r3-thermal-octal-resume-20261209-020602-0324c8.log'
STAGE_SHA='c90e2004667dd5b98d1dd0cbb966866e2f8a1c5218883939a920fba0df515ec5'
STAGE='/e850-thermal-stage-resume-20261209-005716-0c960f'
QOS='freq_qos_tracer'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
SOURCE_SHA='3e5ed1c062503dbecfa8c6abd6f761e9459cc52daaea3eb6a9077da31090f814'
MODULE_SHA='3eecebf3d7aa7516666eda9b031823eda7d34e9825fce82baa4399e62d8dca6f'


def need(ok,msg):
    if not ok:raise RuntimeError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def checked(p,h):
    b=p.read_bytes();need(sha(b)==h,'Identity mismatch: '+p.name);return b


def load(n,h):
    p=P/n;b=checked(p,h);m=types.ModuleType(n.replace('-','_'));m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m


def review_ok(t):
    lines=t.splitlines()
    return all(x in lines for x in ('[HOST] STEP46_PRIOR_RAM_STAGE_PASS; no repeated transfer, no board command','[HOST] KNOWN_THERMAL_ECS_SOURCE_HASHES_PASS','[HOST] SOURCE drivers/cpufreq/freq-qos-tracer.c SHA256='+SOURCE_SHA+' selected=392 printed=392 total=392','[HOST] STEP47A_ACTIVATION_SOURCE_EVIDENCE_COMPLETE; manual review required; no board access')) and not any(x.startswith('[HOST] STOP:') for x in lines)


def commands(m,args,meta):
    pre=m.guard_command(args).split(' && ')
    need(len(pre)==23 and pre.count('test ! -d /sys/module/'+QOS)==1,'Prior guard changed')
    need(meta[m.FIRST[0]]['sha256']==MODULE_SHA and meta[m.FIRST[0]]['bytes']==299176,'QoS manifest changed')
    post=[('test -d /sys/module/'+QOS) if c=='test ! -d /sys/module/'+QOS else c for c in pre]
    f=STAGE+'/freq-qos-tracer.ko'
    identity=['test -d '+STAGE+' && test ! -L '+STAGE,'test -f '+f+' && test ! -L '+f,'test "$(wc -c < '+f+')" -eq 299176','sha256sum '+f,'h=$(sha256sum '+f+') && test "${h%% *}" = '+MODULE_SHA]
    # Discover the live compatible platform device, not a guessed name. Shell variable persists.
    discovery="qdev=$(for d in /sys/bus/platform/devices/*; do [ -r \"$d/of_node/compatible\" ] || continue; if /bin/busybox tr '\\000' '\\n' < \"$d/of_node/compatible\" | grep -qx 'samsung,freq-qos-tracer'; then printf '%s\\n' \"$d\"; fi; done) && printf 'QOS_DEVICE=%s\\n' \"$qdev\" && test -d \"$qdev\""
    no_policies='for p in /sys/devices/system/cpu/cpufreq/policy*; do [ ! -e "$p" ] || exit 1; done'
    no_policies='( '+no_policies+' )'
    identity += [discovery,'test ! -L "$qdev/driver"','test ! -e /sys/bus/platform/drivers/freq-qos-tracer',no_policies,'echo QOS_PRECONDITIONS_PASS']
    # New read-only EMS DT evidence. Missing optional nodes are recorded, not invented.
    dt=['echo EMS_DT_NODES; for d in /sys/firmware/devicetree/base/ems /sys/firmware/devicetree/base/ems/ecs /sys/firmware/devicetree/base/ems/ecs_dynamic; do if [ -d "$d" ]; then ls -d "$d"; else echo MISSING "$d"; fi; done',
        "for d in /sys/firmware/devicetree/base/ems/ecs /sys/firmware/devicetree/base/ems/ecs_dynamic; do [ -d \"$d\" ] || continue; echo GOV_NODE \"$d\"; if [ -f \"$d/default-gov\" ]; then /bin/busybox od -An -tx1 \"$d/default-gov\"; echo DEFAULT_GOV_OD_RC=$?; else echo DEFAULT_GOV_ABSENT; fi; done",
        "for d in /sys/firmware/devicetree/base/ems/ecs/* /sys/firmware/devicetree/base/ems/ecs_dynamic/* /sys/firmware/devicetree/base/ems/ecs/*/*; do [ -d \"$d\" ] || continue; echo DOMAIN \"$d\"; for p in cpus default-cpus; do if [ -f \"$d/$p\" ]; then printf '%s=' \"$p\"; /bin/busybox tr '\\000' '\\n' < \"$d/$p\"; fi; done; done"]
    before=['qmark=$( (set -o pipefail; /bin/busybox dmesg | tail -n 1) ) && test -n "$qmark" && printf "DMESG_BASELINE %s\\n" "$qmark"']
    loadcmd='/bin/busybox insmod '+f
    after=['test -d /sys/module/'+QOS,'grep -q "^'+QOS+' " /proc/modules','test "$(readlink -f "$qdev/driver")" = /sys/bus/platform/drivers/freq-qos-tracer','ls -ld "$qdev/driver"','grep "^'+QOS+' " /proc/modules',no_policies]
    delta='qdelta=$( (set -o pipefail; /bin/busybox dmesg | tail -n 160 | awk -v m="$qmark" \'$0==m{f=1;next} f{print} END{if(!f)exit 1}\') ) && printf "QOS_DMESG_BEGIN\\n%s\\nQOS_DMESG_END\\n" "$qdelta"'
    after += [delta,'printf "%s\\n" "$qdelta" | grep -F "Initialized Exynos freq QoS tracing driver"',
              'printf "%s\\n" "$qdelta" | grep -Ei "Kernel panic|Oops:|BUG:|WARNING:|Call trace:|Unable to handle|lockup|RCU stall|Unknown symbol|disagrees about version|probe.*failed|error|timeout"; qrc=$?; test "$qrc" -eq 1']
    return pre,identity,dt,before,[loadcmd],after,post


def ps_code(r,m,args,meta):
    pre,identity,dt,before,loadcmd,after,post=commands(m,args,meta)
    template=r.ps_code(None,m,args,STAGE,'unused',9891,meta)
    a="    $phase='PROMPT_RECOVERY'\n";z='}catch{\n'
    need(template.count(a)==template.count(z)==1,'Transport template changed')
    ps=template.split(a,1)[0]+"    $phase='PROMPT_CHECK'\n    $p.Write([string][char]13)\n    Write-Output (Receive '(?m)^/ #\\s*$' 20)\n"
    def lit(s):return "'"+s.replace("'","''")+"'"
    def group(label,cmds):
        need(all(len(c)<=600 and '\n' not in c for c in cmds),'Oversized command: '+label)
        return "$phase="+lit(label)+"\n$j=0;foreach($c in @("+','.join(lit(c) for c in cmds)+")){ $j++;Write-Output (Query $c) }\n"
    # Approval obtained before opening COM12; all live checks still precede the sole insmod.
    for label,cmds in [('PREFLIGHT',pre),('QOS_IDENTITY',identity),('EMS_DT_READ_ONLY',dt),('BASELINE',before),('LOAD_QOS_ONLY',loadcmd),('QOS_POSTCHECK',after),('POSTFLIGHT',post)]:ps+=group(label,cmds)
    return ps+"Write-Output 'QOS_RAM_LOAD_AND_BIND_PASS'\n"+z+template.split(z,1)[1]


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    path=P/('e850-r3-freq-qos-test-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path))
            v=load('e850-r3-thermal-activation-review.py','77e466bc7e5a7c698e7399477534d998eda26994e785632052280454333eea2e')
            need(review_ok(checked(P/REVIEW,REVIEW_SHA).decode(errors='replace')),'STEP47-A evidence incomplete')
            t=checked(P/STAGE_LOG,STAGE_SHA).decode(errors='replace');need(v.prior_ok(t),'STEP46 evidence incomplete')
            r=load('e850-r3-thermal-stage-resume.py','5f6ee398602784e2aa6953839c4e69fd671685ae53bfef9d742c986d56faa4c2')
            m=r.load('e850-r3-thermal-stage.py','5a14f961bb4fd20958ef297927e9fccd5e95bd8ef4d8f4de802a04c90652384c')
            w=m.load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3')
            a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            args,meta=m.evidence(checked(P/m.PRIOR,m.PRIOR_SHA).decode(errors='replace'),w)
            need(w.guard(t,args),'Prior final live guard mismatch')
            checked(m.S/'drivers/cpufreq/freq-qos-tracer.c',SOURCE_SHA)
            a.note('STEP47A_QOS_SOURCE_AND_STAGE_IDENTITY_PASS')
            for name,digest,lo,hi in [('kernel/sched/ems/main.c','936984ea6893d9f536d7c43360271f08d2fa9e3033adbaa17ff7106d3eae5357',950,979),('drivers/thermal/samsung/exynos_tmu_v2.c','3771d2c0d7edb5a8a1e048051bf1f1ac67d7436c571aea133794e1afa3b96451',2025,2051)]:
                lines=checked(m.S/name,digest).decode(errors='replace').splitlines();need(len(lines)>=hi,'Source range missing')
                a.note('MISSING_PROBE_CONTEXT '+name+'\n'+'\n'.join(str(i+1)+': '+lines[i] for i in range(lo-1,hi)))
            name='drivers/soc/samsung/ect_parser/ect_parser.c'
            lines=checked(m.S/name,'efbc8aa3ba283d97c2169fe8d41367c14db36d7878a0d94c85bd58d16ade8bfc').decode(errors='replace').splitlines()
            hits=[i for i,x in enumerate(lines) if re.search(r'ect_dump_ap_thermal|ect_ap_thermal_get_function|debugfs_create_file|proc_create|device_create|class_create|dump_open',x)]
            idx=sorted({j for i in hits for j in range(max(0,i-8),min(len(lines),i+25)) if j>=1200});need(idx,'ECT export/read context absent')
            a.note('ECT_READ_INTERFACE_CONTEXT selected='+str(len(idx))+' printed='+str(min(500,len(idx)))+'\n'+'\n'.join(str(i+1)+': '+lines[i] for i in idx[:500]))
            ps=ps_code(r,m,args,meta);need(len(base64.b64encode(ps.encode('utf-16-le')))<24000,'PowerShell command too large')
            need(input('Keep cooling/physical recovery access; lab approval for one RAM-only QoS module load (may hang). Type LOAD-QOS: ')=='LOAD-QOS','Not approved')
            rc,out=m.transport(a,ps)
            need(rc==0 and re.search(r'(?m)^QOS_RAM_LOAD_AND_BIND_PASS\s*$',out),'QoS load/bind not confirmed')
            x=w.load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d');need(w.guard(x.query(a,w.Q,ram=True),args),'Final CPU8 RAM guard failed')
            a.note('STEP47B_QOS_RAM_PASS; no CPUFreq policy, EMS/TMU/ACME load, workload or reboot')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; do not retry, unload or force power cut');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

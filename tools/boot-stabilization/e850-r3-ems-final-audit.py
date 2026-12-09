#!/usr/bin/env python3
"""STEP47-G: targeted live DT reference and ECT/late-load source audit, no load."""
import base64, hashlib, os, re, sys, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-r3-ems-candidate-stage-20261209-114325-285169.log'
PRIOR_SHA='b61c2987cca025309be2d18e2f0c9ac9e79837111961a89e45bb1dc697e1ea77'
STAGE='/e850-ems-20261209-114325-285169'
IDS=tuple('%02x'%i for i in range(0x58,0x67))


def need(ok,msg):
    if not ok:raise RuntimeError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def checked(p,h):
    b=p.read_bytes();need(sha(b)==h,'Identity mismatch: '+p.name);return b


def load(n,h):
    p=P/n;b=checked(p,h);m=types.ModuleType(n.replace('-','_'));m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m


def prior_ok(t):
    ls=t.splitlines();rc=re.findall(r'(?m)^\[HOST\] E850_RES_[0-9a-f]{10} (\d+)$',t)
    required=['ECT_DEBUGFS_RO','ECT_AP_THERMAL_UNAVAILABLE','ECT_DEBUGFS_UNMOUNTED','EMS_PAYLOAD_HASH_PASS','EMS_TRANSFER_COMPLETE','DECODER_BINARY_PROBE_PASS','EMS_ARCHIVE_HASH_PASS','EMS_CANDIDATE_HASH_PASS','EMS_RAM_STAGE_COMPLETE','STEP47F_EMS_CANDIDATE_RAM_STAGE_PASS '+STAGE+'/ems-candidate.ko; exact bytes, no module load or reboot; ECT/DT review required']
    chunks=[int(x) for x in re.findall(r'(?m)^\[HOST\] TRANSFER_CHUNKS (\d+)/8304$',t)]
    blocks=[int(x) for x in re.findall(r'(?m)^\[HOST\] DECODE_BLOCKS (\d+)/260$',t)]
    return (len(rc)==186 and set(rc)=={'0'} and ls.count('[HOST] RC=0')==2 and ls.count('[HOST] RAM_STAGE_GUARD_PASS')==5 and all('[HOST] '+x in ls for x in required) and chunks==list(range(256,8304,256))+[8304] and blocks==list(range(32,260,32))+[260] and '[HOST] 571404d886bbd2d708e7e836de89ce95e567a9e00259d2d74faa512dbe201acb  '+STAGE+'/ems-candidate.ko' in ls and not any(x.startswith(('[HOST] STOP:','[HOST] FAILED_PHASE=','[HOST] ACM_STOP:')) for x in ls))


def source_review(s,b,note):
    diff=checked(b.W/'combined.diff',b.DIFF_SHA);b.baseline(diff)
    src=s.WORK/'vendor-src';build=s.WORK/'build'
    need(b.git(src,'rev-parse','HEAD').decode().strip()==b.HEAD and b.git(src,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==(s.WORK/'combined-candidate.diff').read_bytes(),'Candidate source changed')
    checked(src/b.DYNAMIC,s.DYNAMIC_SHA);checked(s.WORK/'candidate.patch',b.PATCH_SHA);checked(build/s.KO,s.KO_SHA)
    for n in ('.config','Module.symvers','include/config/kernel.release'):checked(build/n,b.BASE_HASHES[n])
    groups=[('drivers/soc/samsung/ect_parser/ect_parser.c','efbc8aa3ba283d97c2169fe8d41367c14db36d7878a0d94c85bd58d16ade8bfc',r'ect_address|ect_size|ect_parse_header|ect_dump_header|ect_parse_binary|ect_probe|ect_init|reserved_mem|memremap|ioremap|block_handle\s*=|ect_get_block\s*\(',800),('kernel/sched/ems/core.c','08cb8b1983418dbf50019efdbb9c45ad7ae7d300e5361da1b09c538d8d7d7297',r'\btex_\w+\s*\(|ems_qjump_node|ems_tex_level|ems_rq_nr_prio_tex',700),('kernel/sched/ems/main.c','936984ea6893d9f536d7c43360271f08d2fa9e3033adbaa17ff7106d3eae5357',r'ems_sched_fork_init|ems_dequeue_task|ems_enqueue_task|ems_init_cpufreq_notifier|cpufreq_policy_notifier|qjump_rq_list_init',350),('kernel/sched/ems/energy_table.c','35dabb88637e6b600a48d4e571a734781bc12f7cb8b144502726d4532ddf65ce',r'\bet_max_cap\s*\(|\bet_get_\w+\s*\(|\bet_compute_\w+\s*\(|\binit_\w*table\s*\(|nr_states|!.*spt|!.*table',900)]
    for n,h,pattern,limit in groups:
        lines=checked(src/n,h).decode(errors='replace').splitlines();idx=sorted({j for i,x in enumerate(lines) if re.search(pattern,x) for j in range(max(0,i-8),min(len(lines),i+20))});need(idx,'Missing source anchors '+n)
        take=idx[:limit];note('SOURCE '+n+' SHA256='+h+' selected='+str(len(idx))+' printed='+str(len(take)))
        for i in take:note(str(i+1)+': '+lines[i])
        if len(take)!=len(idx):note('SOURCE_CONTEXT_LIMIT '+n)
    note('HOST_TARGETED_ACTIVATION_EVIDENCE_COMPLETE')


def dt_commands():
    scan='phmap=$( (set -o pipefail; find /sys/firmware/devicetree/base -type f \\( -name phandle -o -name linux,phandle \\) | while IFS= read -r p; do v=$(/bin/busybox od -An -v -tx1 "$p") || exit 1; set -- $v; [ "$#" -eq 4 ] || exit 1; case "$1$2$3$4" in 0000005[89abcdef]|0000006[0-6]) printf "PHANDLE %s %s\\n" "$4" "${p%/*}";; esac; done | /bin/busybox sort -u) ) && printf "%s\\n" "$phmap"'
    cmds=[scan]
    for ident in IDS:
        cmds.append('d=$(printf "%s\\n" "$phmap" | awk \'$2=="'+ident+'"{print $3}\') && test -d "$d" && echo REF_NODE '+ident+' "$d" && ls -1 "$d"')
        cmds.append('( for x in "$d"/ecs_dynamic "$d"/ecs "$d"/ontime "$d"/specific_energy_table; do [ -d "$x" ] || continue; echo REF_CHILD '+ident+' "$x"; ls -1 "$x" || exit 1; for p in "$x"/dynamic-busy-ratio "$x"/capacity-mips-mhzs "$x"/dynamic-power-coeffs; do [ -f "$p" ] || continue; echo REF_PROP "$p"; /bin/busybox od -An -v -tx1 "$p" || exit 1; done; done )')
    cmds+=['echo ECT_BOOT_LOG; (set -o pipefail; /bin/busybox dmesg | grep -Ei "ect|acpm" | grep -Ei "ect.*(probe|version|header|block|address|size|parse|error|fail)|acpm.*(probe|error|fail|timeout)" | tail -n 100); echo ECT_LOG_PIPE_RC=$?', 'echo ECT_DT_NODE_NAMES; find /sys/firmware/devicetree/base -type d -iname "*ect*" | head -n 100', 'echo ECT_RESERVED_MEMORY_NODE_NAMES; if [ -d /sys/firmware/devicetree/base/reserved-memory ]; then ls -1 /sys/firmware/devicetree/base/reserved-memory; else echo RESERVED_MEMORY_ABSENT; fi', 'echo CPU_TOPOLOGY; (for c in /sys/devices/system/cpu/cpu[0-7]; do echo CPU "${c##*/}"; for n in topology/core_siblings_list topology/thread_siblings_list cpu_capacity; do [ -r "$c/$n" ] || continue; printf "%s=" "$n"; cat "$c/$n" || exit 1; done; done)']
    return cmds


def refs_ok(out):
    rows=re.findall(r'(?m)^PHANDLE ([0-9a-f]{2}) (/sys/firmware/devicetree/base/[^\s]+)\s*$',out)
    return len(rows)==len(IDS) and set(i for i,_ in rows)==set(IDS) and len(set(p for _,p in rows))==len(IDS) and all(re.search(r'(?m)^REF_NODE '+i+' '+re.escape(p)+r'\s*$',out) for i,p in rows)


def ps_code(s,q,r,m,args,meta):
    pre,tail=s.ps_builder(r,m,args,meta);g=s.guards(q,m,args,meta)
    cmds=s.file_checks(STAGE+'/'+s.NAME,s.KO_SIZE,s.KO_SHA)
    dt=dt_commands();pair=dt[1:3];templates=[c.replace('58','__ID__') for c in pair]
    need(all(dt[1+2*i:3+2*i]==[c.replace('__ID__',ident) for c in templates] for i,ident in enumerate(IDS)),'Reference query template changed')
    ps=s.setup(pre,g)+s.group('CANDIDATE_IDENTITY',cmds)+s.group('PHANDLE_MAP',dt[:1])
    ps+="$phase='PHANDLE_DETAILS'\nforeach($id in @("+','.join(s.lit(i) for i in IDS)+")){foreach($c in "+s.array(templates)+"){Write-Output (Query ($c.Replace('__ID__',$id)))}}\n"
    ps+=s.group('DT_ECT_READ_ONLY',dt[1+2*len(IDS):])
    return s.compact_stage(ps+s.post(tail,'EMS_FINAL_READ_ONLY_COMPLETE'),STAGE)


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    path=P/('e850-r3-ems-final-audit-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path));need(prior_ok(checked(P/PRIOR,PRIOR_SHA).decode(errors='replace')),'STEP47-F evidence mismatch')
            s=load('e850-r3-ems-candidate-stage.py','41026093d03c9ed9f804ad14de5702b1f2732d3bfa07ec618861cd660dd33147');b=load('e850-r3-ems-candidate-build.py','36afb51cea06cd55dc4b972d974de72b5fd58487aeaeaa5f98204328e9418509');source_review(s,b,lambda x:note('[HOST] '+x))
            q=load('e850-r3-freq-qos-test.py','d989b94fc6d82275555914d0eac73cc4eb51f6c4541db126f966534418bb177b');r=load('e850-r3-thermal-stage-resume.py','5f6ee398602784e2aa6953839c4e69fd671685ae53bfef9d742c986d56faa4c2');m=r.load('e850-r3-thermal-stage.py','5a14f961bb4fd20958ef297927e9fccd5e95bd8ef4d8f4de802a04c90652384c');w=m.load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3');a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            args,meta=m.evidence(checked(P/m.PRIOR,m.PRIOR_SHA).decode(errors='replace'),w);ps=ps_code(s,q,r,m,args,meta);need(len(base64.b64encode(ps.encode('utf-16-le')))<24000,'Transport command too large')
            rc,out=m.transport(a,ps);need(rc==0 and re.search(r'(?m)^EMS_FINAL_READ_ONLY_COMPLETE\s*$',out),'Live audit incomplete')
            need(refs_ok(out),'EMSTune phandle resolution incomplete or ambiguous');a.note('EMSTUNE_15_PHANDLE_REFERENCES_RESOLVED')
            a.note('STEP47G_EMS_FINAL_AUDIT_COMPLETE; evidence only; no transfer, mount, load or reboot')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; preserve existing RAM, no retry or forced power cut');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path)+'; private source excerpts')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

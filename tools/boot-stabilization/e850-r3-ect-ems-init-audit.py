#!/usr/bin/env python3
"""STEP47-H: targeted ECT header and EMS late-init dependency audit; no load."""
import base64, hashlib, os, re, sys, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
LOG='e850-r3-ems-final-audit-20261209-120128-ae3b5d.log'
LOG_SHA='81656a48acd19e9f8579375541c815009f2de0b125f0b19d5197800373fd48f1'
STAGE='/e850-ems-20261209-114325-285169'
KO_SHA='571404d886bbd2d708e7e836de89ce95e567a9e00259d2d74faa512dbe201acb'
ECT='drivers/soc/samsung/ect_parser/ect_parser.c'
EMS='kernel/sched/ems/'


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def checked(p,h):
    raw=p.read_bytes();need(sha(raw)==h,'Identity mismatch: '+p.name);return raw


def load(n,h):
    p=P/n;raw=checked(p,h);m=types.ModuleType(n.replace('-','_'));m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m


def prior_ok(t):
    lines=t.splitlines();rc=re.findall(r'(?m)^\[HOST\] E850_RES_[0-9a-f]{10} (\d+)$',t)
    required=['HOST_TARGETED_ACTIVATION_EVIDENCE_COMPLETE','EMS_FINAL_READ_ONLY_COMPLETE','RC=0','EMSTUNE_15_PHANDLE_REFERENCES_RESOLVED','STEP47G_EMS_FINAL_AUDIT_COMPLETE; evidence only; no transfer, mount, load or reboot',KO_SHA+'  '+STAGE+'/ems-candidate.ko']
    rows=re.findall(r'(?m)^\[HOST\] PHANDLE ([0-9a-f]{2}) (/sys/firmware/devicetree/base/\S+)$',t)
    return (len(rc)==98 and set(rc)=={'0'} and lines.count('[HOST] RAM_STAGE_GUARD_PASS')==2 and all('[HOST] '+v in lines for v in required) and len(rows)==15 and len(set(p for _,p in rows))==15 and set(i for i,_ in rows)=={f'{i:02x}' for i in range(0x58,0x67)} and not any(v.startswith(('[HOST] STOP:','[HOST] FAILED_PHASE=','[HOST] ACM_STOP:')) for v in lines))


def source_review(s,b,note):
    diff=checked(b.W/'combined.diff',b.DIFF_SHA);b.baseline(diff)
    src=s.WORK/'vendor-src';build=s.WORK/'build'
    need(b.git(src,'rev-parse','HEAD').decode().strip()==b.HEAD and b.git(src,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==(s.WORK/'combined-candidate.diff').read_bytes(),'Candidate source changed')
    checked(src/b.DYNAMIC,s.DYNAMIC_SHA);checked(s.WORK/'candidate.patch',b.PATCH_SHA);checked(build/s.KO,s.KO_SHA)
    for n in ('.config','Module.symvers','include/config/kernel.release'):checked(build/n,b.BASE_HASHES[n])
    # Missing ranges in STEP47-G and full adjacent functions, not another generic scan.
    specs=[(ECT,'efbc8aa3ba283d97c2169fe8d41367c14db36d7878a0d94c85bd58d16ade8bfc',[(1414,1460),(2041,2120),(2538,3000)]),(EMS+'core.c','08cb8b1983418dbf50019efdbb9c45ad7ae7d300e5361da1b09c538d8d7d7297',[(1,72),(850,1363)]),(EMS+'main.c','936984ea6893d9f536d7c43360271f08d2fa9e3033adbaa17ff7106d3eae5357',[(290,380),(493,550),(921,979)]),(EMS+'energy_table.c','35dabb88637e6b600a48d4e571a734781bc12f7cb8b144502726d4532ddf65ce',[(90,140),(1273,1500)])]
    for n,h,ranges in specs:
        ls=checked(src/n,h).decode(errors='replace').splitlines();need(len(ls)>=ranges[0][0],'Source range missing: '+n)
        for lo,hi in ranges:
            end=min(hi,len(ls));need(lo<=end,'Source range missing: '+n)
            note('SOURCE_RANGE '+n+' SHA256='+h+' '+str(lo)+'-'+str(end)+' total='+str(len(ls)))
            for i in range(lo-1,end):note(str(i+1)+': '+ls[i])
    # Exact cross-references on tracked files: ECT caller and task initialization ownership.
    pat=r'\b(ect_parse_binary_header|tex_task_init|ems_qjump_node|trace_android_rvh_sched_fork_init|ems_sched_fork_init)\s*\('
    raw=b.git(src,'grep','-n','-E',pat,'--','kernel','drivers','include','init');hits=raw.decode(errors='replace').splitlines()
    need(0<len(hits)<=400,'Cross-reference result outside bounded review')
    note('INIT_CROSSREF_COUNT '+str(len(hits)))
    for x in hits:note(x)
    remaining=1000;byfile={}
    for hit in hits:
        name,lineno,line=hit.split(':',2)
        if re.search(r'ect_parse_binary_header|tex_task_init|trace_android_rvh_sched_fork_init|ems_sched_fork_init',line) or name.endswith('.h'):
            byfile.setdefault(name,set()).add(int(lineno))
    for name,nums in sorted(byfile.items()):
        p=src/name;need(p.is_file() and not p.is_symlink(),'Unexpected source path');raw=p.read_bytes();ls=raw.decode(errors='replace').splitlines()
        idx=sorted({j for i in nums for j in range(max(0,i-13),min(len(ls),i+20))});take=idx[:min(220,remaining)];remaining-=len(take)
        note('CROSSREF_CONTEXT '+name+' SHA256='+sha(raw)+' selected='+str(len(idx))+' printed='+str(len(take)))
        for j in take:note(str(j+1)+': '+ls[j])
        if len(take)!=len(idx):note('SOURCE_CONTEXT_LIMIT '+name)
    need(b.git(src,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==(s.WORK/'combined-candidate.diff').read_bytes(),'Candidate changed during audit')
    note('ECT_EMS_INIT_SOURCE_EVIDENCE_COMPLETE')


def queries():
    dt='/sys/firmware/devicetree/base'
    # No all_dump: seq_file may render all blocks even if a reader limits bytes.
    check="( a=$(/bin/busybox --list) || exit 1; for x in mount umount head od; do printf '%s\\n' \"$a\" | grep -qx \"$x\" || exit 1; done; test -d /sys/kernel/debug )"
    header="( d=/sys/kernel/debug; /bin/busybox mount -t debugfs -o ro,nosuid,nodev,noexec none \"$d\" || exit 1; trap 'r=$?; /bin/busybox umount /sys/kernel/debug || exit 1; echo ECT_DEBUGFS_UNMOUNTED; exit \"$r\"' EXIT; awk '$2==\"/sys/kernel/debug\" && $3==\"debugfs\" && $4~/^ro(,|$)/{ok=1} END{exit !ok}' /proc/mounts || exit 1; echo ECT_DEBUGFS_RO; test -r \"$d/ect/header\" || exit 1; echo ECT_HEADER_BEGIN; /bin/busybox head -c 4096 \"$d/ect/header\" || exit 1; printf '\\nECT_HEADER_END\\n' )"
    props='( for d in '+dt+'/exynos-ect '+dt+'/reserved-memory/ect_binary; do test -d "$d" || exit 1; echo ECT_DT "$d"; ls -1 "$d" || exit 1; for n in compatible reg memory-region phandle linux,phandle status; do [ -f "$d/$n" ] || continue; echo PROP "$n"; /bin/busybox od -An -v -tx1 "$d/$n" || exit 1; done; done )'
    return [check,props,header]


def ps_code(s,q,r,m,args,meta):
    pre,tail=s.ps_builder(r,m,args,meta);g=s.guards(q,m,args,meta)
    cmds=s.file_checks(STAGE+'/'+s.NAME,s.KO_SIZE,s.KO_SHA)
    ps=s.setup(pre,g)+s.group('CANDIDATE_IDENTITY',cmds)+s.group('ECT_HEADER_READ_ONLY',queries())
    return s.compact_stage(ps+s.post(tail,'ECT_EMS_INIT_READ_ONLY_COMPLETE'),STAGE)


def header_result(out):
    matches=re.findall(r'(?ms)^ECT_HEADER_BEGIN\s*\n(.*?)^ECT_HEADER_END\s*$',out)
    need(len(matches)==1,'ECT header boundaries missing or ambiguous')
    t=matches[0];need(0<len(t.encode())<=8192,'ECT header output outside bound')
    if re.search(r'there is no ECT Information',t,re.I):return 'ECT_HEADER_HANDLE_NULL_REPORTED'
    if re.search(r'\[SIGN\]\s*:\s*PARA',t) and re.search(r'\[VERSION\]\s*:\s*000e',t):return 'ECT_HEADER_PARA_000E_REPORTED'
    return 'ECT_HEADER_CONTENT_REVIEW_REQUIRED'


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    path=P/('e850-r3-ect-ems-init-audit-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path));need(prior_ok(checked(P/LOG,LOG_SHA).decode(errors='replace')),'STEP47-G evidence mismatch')
            s=load('e850-r3-ems-candidate-stage.py','41026093d03c9ed9f804ad14de5702b1f2732d3bfa07ec618861cd660dd33147');b=load('e850-r3-ems-candidate-build.py','36afb51cea06cd55dc4b972d974de72b5fd58487aeaeaa5f98204328e9418509');source_review(s,b,lambda x:note('[HOST] '+x))
            q=load('e850-r3-freq-qos-test.py','d989b94fc6d82275555914d0eac73cc4eb51f6c4541db126f966534418bb177b');r=load('e850-r3-thermal-stage-resume.py','5f6ee398602784e2aa6953839c4e69fd671685ae53bfef9d742c986d56faa4c2');m=r.load('e850-r3-thermal-stage.py','5a14f961bb4fd20958ef297927e9fccd5e95bd8ef4d8f4de802a04c90652384c');w=m.load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3');a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            args,meta=m.evidence(checked(P/m.PRIOR,m.PRIOR_SHA).decode(errors='replace'),w);ps=ps_code(s,q,r,m,args,meta);need(len(base64.b64encode(ps.encode('utf-16-le')))<24000,'Transport command too large')
            need(input('Temporary read-only debugfs header query and unmount ONLY; no all_dump, no module load. Type READ-ECT: ')=='READ-ECT','Not approved')
            rc,out=m.transport(a,ps);need(rc==0 and all(re.search(r'(?m)^'+v+r'\s*$',out) for v in ('ECT_DEBUGFS_RO','ECT_DEBUGFS_UNMOUNTED','ECT_EMS_INIT_READ_ONLY_COMPLETE')),'Header audit or mount cleanup not confirmed')
            a.note(header_result(out));a.note('STEP47H_ECT_EMS_INIT_AUDIT_COMPLETE; evidence only; no transfer, build, load or reboot')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; preserve RAM, no retry or forced power cut; inspect mount state if cleanup not confirmed');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path)+'; private source excerpts')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

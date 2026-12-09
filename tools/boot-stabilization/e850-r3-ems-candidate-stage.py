#!/usr/bin/env python3
"""STEP47-F: exact EMS candidate RAM staging and bounded DT/ECT evidence; no load."""
import base64, gzip, hashlib, io, os, re, subprocess, sys, tarfile, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-r3-ems-candidate-build-20261209-104050-16b770.log'
PRIOR_SHA='0f65d30a810770dd5caa333cae06b05c25308b373e7dc46e8f4fd0802483825a'
WORK=Path.home()/'soc-project/linux510-out-base/r3-ems-mask-0hph5lsz'
KO='kernel/sched/ems/ems.ko'
KO_SHA='571404d886bbd2d708e7e836de89ce95e567a9e00259d2d74faa512dbe201acb'
KO_SIZE=12805864
NAME='ems-candidate.ko'
DYNAMIC_SHA='02eda77fa45661fb11e8da431d56d62a17df9955fe0939f06ae6e50bb502e224'
OLD='/e850-thermal-stage-resume-20261209-005716-0c960f'


def need(ok,msg):
    if not ok:raise RuntimeError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def checked(p,h):
    b=p.read_bytes();need(sha(b)==h,'Identity mismatch: '+p.name);return b


def load(n,h):
    p=P/n;b=checked(p,h);m=types.ModuleType(n.replace('-','_'));m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m


def prior_ok(t):
    lines=t.splitlines();required=['[HOST] EMS_CANDIDATE_BUILD_PREFLIGHT_PASS','[HOST] EMS_PATCH_APPLIED_IN_ISOLATED_TREE SHA256='+DYNAMIC_SHA,'[HOST] KERNEL_SYMVERS_MATCH; complete normalized entries','[HOST] MODULE_FIELD_MATCH name=ems','[HOST] MODULE_FIELD_MATCH depends=cmupmucal,ect_parser','[HOST] MODULE_FIELD_MATCH signer=','[HOST] MODULE_FIELD_MATCH sig_id=','[HOST] MODULE_FIELD_MATCH sig_key=','[HOST] MODULE_FIELD_MATCH sig_hashalgo=','[HOST] EMS_IMPORT_VERSIONS_MATCH count=226','[HOST] EMS_AARCH64_ELF_AND_MHDVFS_SYMBOL_CHECK_PASS','[HOST] ORIGINAL_R3_UNCHANGED','[HOST] CANDIDATE_FILE '+KO+' bytes='+str(KO_SIZE)+' SHA256='+KO_SHA,'[HOST] STEP47E_EMS_CANDIDATE_HOST_PASS; module not transferred or loaded; candidate Image not for installation']
    return all(x in lines for x in required) and not any(x.startswith('[HOST] STOP:') for x in lines)


def package(raw):
    need(len(raw)==KO_SIZE and sha(raw)==KO_SHA,'Candidate module identity mismatch')
    f=io.BytesIO()
    with tarfile.open(fileobj=f,mode='w',format=tarfile.USTAR_FORMAT) as t:
        i=tarfile.TarInfo(NAME);i.size=len(raw);i.mode=0o600;t.addfile(i,io.BytesIO(raw))
    packed=gzip.compress(f.getvalue(),compresslevel=9,mtime=0)
    with tarfile.open(fileobj=io.BytesIO(packed),mode='r:gz') as t:
        need(len(t.getmembers())==1 and t.getmembers()[0].isfile() and t.getmembers()[0].name==NAME and t.extractfile(NAME).read()==raw,'Host package roundtrip mismatch')
    return packed


def guards(q,m,args,meta):
    g=q.commands(m,args,meta)[-1]+['test "$(readlink -f /sys/bus/platform/devices/freq-qos-tracer/driver)" = /sys/bus/platform/drivers/freq-qos-tracer','( for p in /sys/devices/system/cpu/cpufreq/policy*; do [ ! -e "$p" ] || exit 1; done )','test -d /sys/bus/platform/devices/ems && test ! -L /sys/bus/platform/devices/ems/driver','test ! -e /sys/firmware/devicetree/base/ems/uarch-mlt','test -d /sys/module/cmupmucal && test -d /sys/module/ect_parser','test "$(readlink -f /sys/bus/platform/devices/ems/of_node)" = /sys/firmware/devicetree/base/ems',"! grep -q ' /sys/kernel/debug ' /proc/mounts"]
    return g


def file_checks(f,size,digest):
    return ['test -f '+f+' && test ! -L '+f,'test "$(wc -c < '+f+')" -eq '+str(size),'h=$(sha256sum '+f+') && printf "%s\\n" "$h" && test "${h%% *}" = '+digest]


def evidence_commands():
    dt='/sys/firmware/devicetree/base'
    # Small, bounded read-only properties: names and byte values (big-endian DT cells).
    power='for d in '+dt+'/power-data/cpu/*; do [ -d "$d" ] || continue; echo POWER_NODE "$d"; for p in cpus capacity-dmips-mhz static-power-coefficient dynamic-power-coefficient ect-coeff-idx ect-param-vt ect-param-a cal-id pd-cpus tz-name; do if [ -f "$d/$p" ]; then echo PROP "$p"; /bin/busybox od -An -v -tx1 "$d/$p" || exit 1; fi; done; done'
    tune='for d in '+dt+'/ems/emstune/mode*; do [ -d "$d" ] || continue; echo TUNE_MODE "$d"; [ ! -f "$d/desc" ] || /bin/busybox tr \'\\000\' \'\\n\' < "$d/desc"; for l in "$d"/level*; do [ -d "$l" ] || continue; echo TUNE_LEVEL "$l"; for p in base set; do if [ -f "$l/$p" ]; then echo PROP "$p"; /bin/busybox od -An -v -tx1 "$l/$p" || exit 1; else echo MISSING "$p"; fi; done; done; done'
    # Both loops in a subshell so an error cannot exit the interactive shell.
    # Read-only debugfs mount only after operator approval, scoped to one query with cleanup trap.
    ect='( d=/sys/kernel/debug; /bin/busybox mount -t debugfs -o ro,nosuid,nodev,noexec none "$d" || exit 1; trap \'r=$?; /bin/busybox umount /sys/kernel/debug || exit 1; echo ECT_DEBUGFS_UNMOUNTED; exit "$r"\' EXIT; awk \'$2=="/sys/kernel/debug" && $3=="debugfs" && $4~/^ro(,|$)/{ok=1} END{exit !ok}\' /proc/mounts || exit 1; echo ECT_DEBUGFS_RO; ls -1 "$d/ect" 2>&1; echo ECT_AP_THERMAL_BEGIN_16000_BYTES_MAX; if [ -r "$d/ect/ap_thermal" ]; then /bin/busybox head -c 16000 "$d/ect/ap_thermal" || exit 1; else echo ECT_AP_THERMAL_UNAVAILABLE; fi; printf "\\nECT_AP_THERMAL_END\\n" )'
    applets="( a=$(/bin/busybox --list) || exit 1; for x in mount umount head od; do printf '%s\\n' \"$a\" | grep -qx \"$x\" || exit 1; done; test -d /sys/kernel/debug )"
    return [applets,'( '+power+' )','( '+tune+' )',ect]


def ps_builder(r,m,args,meta):
    t=r.ps_code(None,m,args,OLD,'unused',9891,meta);a="    $phase='PROMPT_RECOVERY'\n";z='}catch{\n'
    need(t.count(a)==t.count(z)==1,'Transport template changed')
    pre=t.split(a,1)[0]+"    $phase='PROMPT_CHECK'\n    $p.Write([string][char]13)\n    Write-Output (Receive '(?m)^/ #\\s*$' 20)\n"
    tail=z+t.split(z,1)[1]
    return pre,tail


def lit(s):return "'"+s.replace("'","''")+"'"


def array(cmds):
    need(all(len(c)<=600 and '\n' not in c for c in cmds),'Oversized target command')
    return '@('+','.join(lit(c) for c in cmds)+')'


def group(label,cmds):return '$phase='+lit(label)+'\nforeach($c in '+array(cmds)+'){Write-Output (Query $c)}\n'


def setup(pre,g):return pre+'$guards='+array(g)+'\n$phase=\'PREFLIGHT\'\nforeach($c in $guards){Write-Output (Query $c)}\n'


def post(tail,marker):return "$phase='POSTFLIGHT'\nforeach($c in $guards){Write-Output (Query $c)}\nWrite-Output "+lit(marker)+'\n'+tail


def compact_stage(ps,stage):
    anchor='    if($cmd.Length -gt 600)'
    need(ps.count(anchor)==1 and '~E~' not in ps,'Transport compaction anchor changed')
    return ps.replace(stage,'~E~').replace(anchor,"    $cmd=$cmd.Replace('~E~',"+lit(stage)+")\n"+anchor)


def transfer_ps(r,m,q,args,meta,stage,win,encoded):
    pre,tail=ps_builder(r,m,args,meta);g=guards(q,m,args,meta);src=stage+'/payload.b64';count=(len(encoded)+511)//512
    need(count<=9891 and len("printf '%s' '"+'A'*512+"' >> "+src)<=600,'Transfer outside proven bounds')
    ps=setup(pre,g)+group('LIVE_DT_ECT',evidence_commands())
    ps+="$phase='AFTER_ECT_GUARD'\nforeach($c in $guards){Write-Output (Query $c)}\n"
    ps+=group('CREATE',['test ! -e '+stage+' && test ! -L '+stage+' && mkdir -m 700 '+stage,'(set -C && : > '+src+')','echo EMS_STAGE_DIR_CREATED'])
    ps+="$phase='TRANSFER'\n$chunks=[IO.File]::ReadAllLines("+lit(win)+")\nif($chunks.Count -ne "+str(count)+"){throw 'Host chunk count mismatch'}\n"
    ps+=r'''foreach($chunk in $chunks){
        if($chunk.Length -gt 512 -or $chunk.Length -lt 4 -or $chunk.Length%4 -ne 0 -or $chunk -notmatch '^[A-Za-z0-9+/]+={0,2}$'){throw 'Invalid host chunk'}
        $i++
        $null=Query ("printf '%s' '"+$chunk+"' >> __PAYLOAD__")
        if($i%256 -eq 0 -or $i -eq $chunks.Count){Write-Output ('TRANSFER_CHUNKS '+$i+'/'+$chunks.Count)}
    }
'''.replace('__PAYLOAD__',src)
    ps+=group('PAYLOAD_VERIFY',file_checks(src,len(encoded),sha(encoded))+['echo EMS_PAYLOAD_HASH_PASS'])
    return compact_stage(ps+post(tail,'EMS_TRANSFER_COMPLETE'),stage)


def decode_ps(r,m,q,o,args,meta,stage,encoded,packed):
    pre,tail=ps_builder(r,m,args,meta);g=guards(q,m,args,meta);src=stage+'/payload.b64';dst=stage+'/candidate.tar.gz';ko=stage+'/'+NAME
    count=(len(encoded)+o.BS-1)//o.BS
    ps=setup(pre,g)+group('PAYLOAD_VERIFY',file_checks(src,len(encoded),sha(encoded))+['test ! -e '+dst+' && test ! -L '+dst,'test ! -e '+ko+' && test ! -L '+ko])
    probes=[o.definition()]
    for b in (bytes(range(256)),b'\xff\x00\x80\x7f\x01\xfe\x0d\x0a',b'\x00\x01\x7f\x80\xfe\xff'):
        probes.append(o.probe_cmd('printf %s '+base64.b64encode(b).decode(),sha(b),'OCTAL_SAMPLE_'+str(len(b))))
    for i in (0,count-1):
        b=encoded[i*o.BS:(i+1)*o.BS];feed='/bin/busybox dd if='+src+' bs='+str(o.BS)+' skip='+str(i)+' count=1';probes.append(o.probe_cmd(feed,sha(base64.b64decode(b,validate=True)),'OCTAL_PAYLOAD_BLOCK_'+str(i)))
    tiny=base64.b64encode(o.sample_archive()).decode();probes.append('(set -o pipefail && s=$(printf %s '+tiny+' | '+o.FN+' | /bin/busybox tar -tzf -) && test "$s" = probe)');probes.append('echo DECODER_BINARY_PROBE_PASS')
    ps+=group('OCTAL_PROBE',probes)+group('DECODE_CREATE',['(set -C && : > '+dst+')'])
    block='(set -o pipefail && /bin/busybox dd if='+src+' bs='+str(o.BS)+' skip=__I__ count=1 | '+o.FN+' >> '+dst+')';need(len(block)<=600,'Oversized decode block')
    ps+="$phase='DECODE_OCTAL'\nfor($i=0;$i -lt "+str(count)+";$i++){\n$null=Query ("+lit(block)+".Replace('__I__',[string]$i))\nif(($i+1)%32 -eq 0 -or $i+1 -eq "+str(count)+"){Write-Output ('DECODE_BLOCKS '+($i+1)+'/'+"+lit(str(count))+")}\n}\n"
    ps+=group('ARCHIVE_VERIFY',file_checks(dst,len(packed),sha(packed))+['test "$(/bin/busybox tar -tzf '+dst+')" = '+NAME,'echo EMS_ARCHIVE_HASH_PASS'])
    ps+=group('EXTRACT',['test ! -e '+ko+' && test ! -L '+ko,'/bin/busybox tar -xzf '+dst+' -C '+stage]+file_checks(ko,KO_SIZE,KO_SHA)+['echo EMS_CANDIDATE_HASH_PASS'])
    return compact_stage(ps+post(tail,'EMS_RAM_STAGE_COMPLETE'),stage)


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    tag=time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex();path=P/('e850-r3-ems-candidate-stage-'+tag+'.log')
    with path.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path));need(prior_ok(checked(P/PRIOR,PRIOR_SHA).decode(errors='replace')),'STEP47-E evidence mismatch')
            b=load('e850-r3-ems-candidate-build.py','36afb51cea06cd55dc4b972d974de72b5fd58487aeaeaa5f98204328e9418509');need(b.prior_ok(checked(P/b.PRIOR,b.PRIOR_SHA).decode(errors='replace')),'STEP47-D evidence mismatch')
            b.baseline(checked(b.W/'combined.diff',b.DIFF_SHA));src=WORK/'vendor-src';build=WORK/'build'
            need(b.git(src,'rev-parse','HEAD').decode().strip()==b.HEAD and b.git(src,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==(WORK/'combined-candidate.diff').read_bytes(),'Candidate source changed')
            checked(src/b.DYNAMIC,DYNAMIC_SHA);checked(WORK/'candidate.patch',b.PATCH_SHA)
            for n in ('.config','Module.symvers','include/config/kernel.release'):checked(build/n,b.BASE_HASHES[n])
            raw=checked(build/KO,KO_SHA);packed=package(raw);encoded=base64.b64encode(packed);need((len(encoded)+511)//512<=9891,'Compressed payload exceeds proven transfer bound')
            note('[HOST] EMS_EXACT_PAYLOAD_READY archive_bytes='+str(len(packed))+' archive_SHA256='+sha(packed)+' base64_bytes='+str(len(encoded))+' base64_SHA256='+sha(encoded)+' chunks='+str((len(encoded)+511)//512))
            q=load('e850-r3-freq-qos-test.py','d989b94fc6d82275555914d0eac73cc4eb51f6c4541db126f966534418bb177b');o=load('e850-r3-thermal-octal-resume.py','f2e3895abbc84e191c35b9937aa5186d5e68fce5bd71380e2dec913eba75eb2c');r=load('e850-r3-thermal-stage-resume.py','5f6ee398602784e2aa6953839c4e69fd671685ae53bfef9d742c986d56faa4c2');m=r.load('e850-r3-thermal-stage.py','5a14f961bb4fd20958ef297927e9fccd5e95bd8ef4d8f4de802a04c90652384c');w=m.load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3');a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            args,meta=m.evidence(checked(P/m.PRIOR,m.PRIOR_SHA).decode(errors='replace'),w);stage='/e850-ems-'+tag;f=P/('e850-ems-candidate-'+tag+'.b64');win=subprocess.check_output(['wslpath','-w',str(f)],text=True,timeout=15).strip()
            ps1=transfer_ps(r,m,q,args,meta,stage,win,encoded);ps2=decode_ps(r,m,q,o,args,meta,stage,encoded,packed)
            need(all(len(base64.b64encode(ps.encode('utf-16-le')))<24000 for ps in (ps1,ps2)),'Transport command too large')
            need(input('RAM-only EMS candidate staging AND temporary read-only debugfs ECT mount/unmount. No driver load. Keep cooling and recovery access. Type STAGE-EMS: ')=='STAGE-EMS','Not approved')
            with f.open('xb') as fd:fd.write(b'\n'.join(encoded[i:i+512] for i in range(0,len(encoded),512))+b'\n')
            note('[HOST] PRIVATE_PAYLOAD '+f.name+' RAM_STAGE '+stage)
            rc,out=m.transport(a,ps1);need(rc==0 and all(re.search(r'(?m)^'+v+r'\s*$',out) for v in ('ECT_DEBUGFS_RO','ECT_DEBUGFS_UNMOUNTED','EMS_PAYLOAD_HASH_PASS','EMS_TRANSFER_COMPLETE')),'Stage transfer or temporary mount cleanup not confirmed')
            rc,out=m.transport(a,ps2);need(rc==0 and all(re.search(r'(?m)^'+v+r'\s*$',out) for v in ('DECODER_BINARY_PROBE_PASS','EMS_ARCHIVE_HASH_PASS','EMS_CANDIDATE_HASH_PASS','EMS_RAM_STAGE_COMPLETE')) and re.search(r'(?m)^'+KO_SHA+r'\s+'+re.escape(stage+'/'+NAME)+r'\s*$',out),'Stage verification not confirmed')
            note('[HOST] STEP47F_EMS_CANDIDATE_RAM_STAGE_PASS '+stage+'/'+NAME+'; exact bytes, no module load or reboot; ECT/DT review required')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; preserve RAM and logs, no retry or forced power cut; if debugfs cleanup not confirmed inspect before any further action');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path)+'; keep binary and base64 private')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

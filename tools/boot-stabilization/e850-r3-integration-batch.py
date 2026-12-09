#!/usr/bin/env python3
"""Consolidated host evidence + one approved ECT reader functional experiment.
No EMS/TMU/CPUFreq/camera/GPU activation, reboot, or persistent target writes.
"""
import base64, gzip, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
LOG='e850-r3-ect-probe-prepare-20261209-132552-53a387.log'
LOG_SHA='b621d995c79f9da714b3415ae06f2b5377147c2227980e6f18895202dcc80d7f'
KO_SHA='8d9719bfded27cb292d10c3c4bcb4f48ec806f8bd0729b045d271fcfb6cb554a'
KO_SIZE=139336
NAME='e850_ect_inspect.ko'
PATCH='e850-r3-ems-energy-index-candidate-20261209-132552-53a387.patch'
PATCH_SHA='a73a073fbf6183320a64d253823245cb2171f75427c4c4f265bc9505f0892c70'
REF='ff875bb8fa31bfece6f6b1e937374761fea31170'

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def checked(p,h):
    b=p.read_bytes();need(sha(b)==h,'Identity mismatch: '+p.name);return b
def load(n,h):
    p=P/n;raw=checked(p,h);m=types.ModuleType(n.replace('-','_'));m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m

def prior_ok(t):
    ls=t.splitlines()
    required=['EMS_ENERGY_INDEX_PATCH_CHECK_PASS bytes=1019 SHA256='+PATCH_SHA+' private='+PATCH+'; unapplied, not a late-init fix','ECT_READER_BUILD_PREFLIGHT_PASS','ECT_READER_IMPORT_CRC_PASS count=5','ECT_READER_FILE reader/'+NAME+' bytes='+str(KO_SIZE)+' SHA256='+KO_SHA,'ORIGINAL_R3_AND_EMS_CANDIDATE_UNCHANGED','STEP47I_ECT_READER_HOST_PASS; no board access, transfer or load; EMS patch unapplied']
    return all('[HOST] '+v in ls for v in required) and not any(v.startswith('[HOST] STOP:') for v in ls)

def norm(n):return n.replace('-','_')

def closure(graph,builtin,roots):
    seen=set();missing=set();order=[];visiting=set();cycles=set()
    def visit(n):
        n=norm(n)
        if n in builtin or n in seen:return
        if n in visiting:cycles.add(n);return
        if n not in graph:missing.add(n);return
        visiting.add(n)
        for d in graph[n]['depends']:visit(d)
        visiting.remove(n);seen.add(n);order.append(n)
    for n in roots:visit(n)
    return dict(roots=roots,order=order,missing=sorted(missing),cycles=sorted(cycles))

def source_selected(n):
    p=Path(n);base=p.name
    if p.suffix not in ('.c','.h','.dts','.dtsi','.S') and base not in ('Makefile','Kconfig'):return False
    if n.startswith(('kernel/sched/ems/','drivers/cpufreq/','drivers/thermal/samsung/','drivers/soc/samsung/ect_parser/','drivers/soc/samsung/acpm/')):return True
    if n in ('kernel/sched/core.c','kernel/sched/fair.c','kernel/sched/sched.h','kernel/fork.c','include/linux/sched.h','include/linux/cpufreq.h','include/trace/hooks/sched.h','include/soc/samsung/ect_parser.h','drivers/soc/samsung/cal-if/cal-if.c','drivers/base/power/runtime.c'):return True
    if n.startswith('arch/arm64/boot/dts/') and ('s5e3830' in n or 'e850' in n):return True
    if n.startswith('drivers/media/platform/exynos/camera/') and (base in ('Makefile','Kconfig') or re.search(r'ov5647|is-(?:core|device-sensor|groupmgr|video-sensor|video|hw-camif|hw-csi|device-csi|sensor|interface|resource|resourcemgr|dvfs|module-dt|dt|vender)\.(?:c|h)$|s5e3830',base)):return True
    if n.startswith(('drivers/video/fbdev/exynos/','drivers/gpu/','drivers/devfreq/','drivers/phy/samsung/')) and re.search(r'(^Makefile$|^Kconfig$|decon|dsim|lt8912|exynos.*devfreq|s5e3830|phy-exynos-mipi)',base):return True
    if n.startswith('drivers/soc/samsung/') and re.search(r'exynos[-_](?:dm|cpuhp|cpupm|pm_qos)|bts.*3830',base):return True
    return False

def inventory(b,s,z,note):
    src=b.S;out=b.OLD;md=out/'module-root/lib/modules'/b.REL
    need(md.is_dir(),'Original installed module tree missing')
    manifest={}
    for l in (out/'module-files.sha256').read_text().splitlines():
        h,n=l.split('  ',1);n=n.removeprefix('./');need(n not in manifest,'Duplicate manifest entry');manifest[n]=h
    files={str(p.relative_to(md)):p for p in md.rglob('*.ko')}
    need(len(files)==144 and set(files)==set(manifest),'Original module inventory mismatch')
    graph={}
    for idx,(n,p) in enumerate(sorted(files.items()),1):
        if idx%24==0 or idx==len(files):note('MODULE_INVENTORY '+str(idx)+'/'+str(len(files)))
        need(not p.is_symlink() and b.digest(p)==manifest[n],'Module mismatch: '+n)
        info={}
        for k in ('name','vermagic','depends','softdep','firmware','alias'):
            info[k]=b.run('modinfo','-F',k,p,timeout=30).decode(errors='replace').strip()
        key=norm(info['name']);need(key and key not in graph and info['vermagic'].split()[0]==b.REL,'Module name/vermagic mismatch: '+n)
        graph[key]=dict(path=n,bytes=p.stat().st_size,sha256=manifest[n],vermagic=info['vermagic'],depends=[norm(x) for x in info['depends'].split(',') if x],softdep=info['softdep'],firmware=info['firmware'].splitlines(),alias=info['alias'].splitlines())
    builtin={norm(Path(n).stem) for n in (md/'modules.builtin').read_text().splitlines() if n}
    targets={'thermal':['freq_qos_tracer','ems','exynos_thermal'],'dvfs':['exynos_dm','exynos_acme'],'camera':['fimc_is','is_cis_ov5647'],'hdmi':['dpu'],'gpu':['mali_kbase'],'wifi':['scsc_mx','scsc_wlan'],'dvs':['is_cis_s5krc1s']}
    results={k:closure(graph,builtin,v) for k,v in targets.items()}
    z.writestr('module-graph.json',json.dumps(dict(reference=REF,modules=graph,builtin=sorted(builtin),closures=results),indent=2,sort_keys=True))
    for k,v in results.items():note('CLOSURE '+k+' '+json.dumps(v,separators=(',',':')))
    for name in ('modules.dep','modules.softdep','modules.alias','modules.builtin','modules.order'):
        p=md/name
        if p.is_file():z.write(p,'module-metadata/'+name)
    z.write(out/'.config','build/config.txt');z.write(out/'Module.symvers','build/Module.symvers');z.write(out/'modules.order','build/modules.order')
    changed=b.git(src,'diff','--name-only','HEAD').decode().splitlines()
    z.writestr('source-changed-paths.txt','\n'.join(changed)+'\n')
    paths=b.git(src,'ls-files').decode().splitlines()
    picked=sorted({n for n in paths if source_selected(n) or (n in changed and Path(n).suffix in ('.c','.h','.dts','.dtsi','.S'))}, key=lambda n:(0 if n in changed or n.startswith(('kernel/','drivers/cpufreq/','drivers/thermal/samsung/','drivers/soc/samsung/ect_parser/','drivers/soc/samsung/acpm/')) else 1,n))
    total=0;index=[];omitted=[]
    for n in picked:
        p=src/n
        if not p.is_file() or p.is_symlink():omitted.append(n+' missing/symlink');continue
        raw=p.read_bytes()
        # Only selected source/config text, never firmware, binaries, certificates or keys.
        if len(raw)>2*1024**2 or total+len(raw)>32*1024**2:omitted.append(n+' size limit');continue
        if b'\x00' in raw:omitted.append(n+' not text');continue
        z.writestr('source/'+n,raw);total+=len(raw);index.append(dict(path=n,bytes=len(raw),sha256=sha(raw)))
    z.writestr('source-index.json',json.dumps(dict(files=index,omitted=omitted),indent=2))
    note('SOURCE_SNAPSHOT files='+str(len(index))+' bytes='+str(total)+' omitted='+str(len(omitted)))
    # Capture the precise previously installed DTB when available, decompiled only.
    found=[]
    for root in (b.BASE/'debian-integrated-fzq_8b47',b.BASE/'r3-candidate-bl38hq4e',b.BASE/'dt-verify'):
        if root.is_dir():
            for p in root.rglob('e850-storage-disabled.dtb'):
                if p.is_file() and not p.is_symlink() and p.stat().st_size==161412 and b.digest(p)=='1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16':found.append(p)
    if found and shutil.which('dtc'):
        r=subprocess.run(['dtc','-I','dtb','-O','dts',str(found[0])],capture_output=True,timeout=30)
        if r.returncode==0:z.writestr('build/installed-dtb.dts',r.stdout);note('INSTALLED_DTB_DECOMPILED')
        else:note('INSTALLED_DTB_DTC_FAILED')
    else:note('INSTALLED_DTB_NOT_LOCATED_OR_DTC_MISSING')
    note('HOST_INTEGRATION_EVIDENCE_COLLECTED; not functional PASS')


def pack(raw):
    need(len(raw)==KO_SIZE and sha(raw)==KO_SHA,'ECT reader identity mismatch')
    f=io.BytesIO()
    with tarfile.open(fileobj=f,mode='w',format=tarfile.USTAR_FORMAT) as t:
        i=tarfile.TarInfo(NAME);i.size=len(raw);i.mode=0o600;t.addfile(i,io.BytesIO(raw))
    packed=gzip.compress(f.getvalue(),compresslevel=9,mtime=0)
    with tarfile.open(fileobj=io.BytesIO(packed),mode='r:gz') as t:need(t.getnames()==[NAME] and t.extractfile(NAME).read()==raw,'Package roundtrip mismatch')
    return packed


def transfer_ps(s,r,m,q,args,meta,stage,win,encoded):
    pre,tail=s.ps_builder(r,m,args,meta);g=s.guards(q,m,args,meta);src=stage+'/payload.b64';count=(len(encoded)+511)//512
    need(count<=512 and len("printf '%s' '"+'A'*512+"' >> "+src)<=600,'Transfer outside bounded size')
    ps=s.setup(pre,g)+s.group('CREATE',['test ! -d /sys/module/e850_ect_inspect','test ! -e '+stage+' && test ! -L '+stage+' && mkdir -m 700 '+stage,'(set -C && : > '+src+')'])
    ps+="$phase='TRANSFER'\n$chunks=[IO.File]::ReadAllLines("+s.lit(win)+")\nif($chunks.Count -ne "+str(count)+"){throw 'Host chunk count mismatch'}\n"
    ps+=r'''foreach($chunk in $chunks){
        if($chunk.Length -gt 512 -or $chunk.Length -lt 4 -or $chunk.Length%4 -ne 0 -or $chunk -notmatch '^[A-Za-z0-9+/]+={0,2}$'){throw 'Invalid chunk'}
        $i++;$null=Query ("printf '%s' '"+$chunk+"' >> __PAYLOAD__")
        if($i%32 -eq 0 -or $i -eq $chunks.Count){Write-Output ('READER_TRANSFER '+$i+'/'+$chunks.Count)}
    }
'''.replace('__PAYLOAD__',src)
    ps+=s.group('VERIFY',s.file_checks(src,len(encoded),sha(encoded)))
    return s.compact_stage(ps+s.post(tail,'ECT_READER_TRANSFER_COMPLETE'),stage)


def activation_ps(s,r,m,q,args,meta,stage):
    pre,tail=s.ps_builder(r,m,args,meta);g=s.guards(q,m,args,meta);ko=stage+'/'+NAME
    ps=s.setup(pre,g)+s.group('READER_PRECONDITIONS',['test ! -d /sys/module/e850_ect_inspect','test -d /sys/module/ect_parser']+s.file_checks(ko,KO_SIZE,KO_SHA))
    ps+=s.group('BASELINE',['rmark=$( (set -o pipefail; /bin/busybox dmesg | tail -n 1) ) && test -n "$rmark"','/bin/busybox dmesg | grep -F E850_ECT_BEGIN; rr=$?; test "$rr" -eq 1'])
    ps+=s.group('LOAD_READER_ONLY',['/bin/busybox insmod '+ko+'; rrc=$?; echo ECT_READER_INSMOD_RC=$rrc'])
    ps+=s.group('READER_DMESG',['rdelta=$( (set -o pipefail; /bin/busybox dmesg | tail -n 256 | awk -v m="$rmark" \'$0==m{f=1;next} f{print} END{if(!f)exit 1}\') ) && printf "ECT_READER_DELTA_BEGIN\\n%s\\nECT_READER_DELTA_END\\n" "$rdelta"','test "$rrc" -eq 0','test -d /sys/module/e850_ect_inspect','printf "%s\\n" "$rdelta" | grep -F E850_ECT_BEGIN','printf "%s\\n" "$rdelta" | grep -F E850_ECT_END','printf "%s\\n" "$rdelta" | grep -Ei "Kernel panic|Oops:|BUG:|WARNING:|Call trace:|Unable to handle|lockup|RCU stall|Unknown symbol|disagrees about version|E850_ECT_INVALID"; rr=$?; test "$rr" -eq 1'])
    # Inventory target only: no device access or autoload.
    ps+=s.group('LIVE_INVENTORY',['cat /proc/modules','cat /proc/interrupts | head -n 40','echo CAMERA_NODES; ls -ld /sys/bus/i2c/devices/7-0036 /sys/bus/i2c/devices/7-0036/driver /sys/class/video4linux /dev/video* /dev/media* 2>&1; true','echo DISPLAY_GPU_NODES; ls -ld /dev/fb* /dev/dri/* /dev/mali* /sys/class/graphics/* 2>&1; true'])
    return s.compact_stage(ps+s.post(tail,'ECT_READER_LIVE_COMPLETE'),stage)


def parse_reader(out):
    out=out.replace('\r','')
    ds=re.findall(r'(?ms)^ECT_READER_DELTA_BEGIN\n(.*?)^ECT_READER_DELTA_END\s*$',out);need(len(ds)==1,'Missing bounded dmesg delta')
    t=ds[0];need(t.count('E850_ECT_BEGIN')==1 and t.count('E850_ECT_END')==1,'Reader boundaries missing/duplicated')
    need(re.search(r'E850_ECT_BLOCKS dvfs=[01] asv=[01] gen_param=[01] pidtm=[01]',t),'Missing ECT block inventory')
    if 'E850_ECT_AP_THERMAL_ABSENT' in t:return 'ECT_AP_THERMAL_REPORTED_ABSENT'
    m=re.search(r'E850_ECT_FUNCTIONS (\d+)',t);end=re.search(r'E850_ECT_END ranges=(\d+)',t);need(m and end,'Missing range count')
    fs=re.findall(r'E850_ECT_FUNCTION (\d+) name=([^\r\n]+) ranges=(\d+)',t);rs=re.findall(r'E850_ECT_RANGE (\d+) (\d+) lower=(-?\d+) upper=(-?\d+) max_freq=(\d+) sw_trip=(\d+) flag=(\d+)',t)
    need(1<=int(m[1])==len(fs)<=16 and 1<=int(end[1])==len(rs)<=128,'Range/function count mismatch')
    need([int(x[0]) for x in fs]==list(range(len(fs))),'Function sequence mismatch')
    need(all(1<=int(x[2])<=32 for x in fs),'Per-function count outside bound')
    need([(int(x[0]),int(x[1])) for x in rs]==[(i,j) for i,x in enumerate(fs) for j in range(int(x[2]))],'Range sequence mismatch')
    return 'ECT_AP_THERMAL_RANGES_COLLECTED functions='+m[1]+' ranges='+end[1]


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    tag=time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex();stem='e850-r3-integration-'+tag;logpath=P/(stem+'.log');bundle=P/(stem+'.zip');rc=1
    with logpath.open('xb') as log, zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        def note(x):print(x,flush=True);log.write((x+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(logpath));need(prior_ok(checked(P/LOG,LOG_SHA).decode(errors='replace')),'STEP47-I result mismatch')
            b=load('e850-r3-ems-candidate-build.py','36afb51cea06cd55dc4b972d974de72b5fd58487aeaeaa5f98204328e9418509');s=load('e850-r3-ems-candidate-stage.py','41026093d03c9ed9f804ad14de5702b1f2732d3bfa07ec618861cd660dd33147');i=load('e850-r3-ect-probe-prepare.py','71da056e80a2aa68bd5504d641174e90ac87910e505c445e2a666652b41cd316')
            diff=checked(b.W/'combined.diff',b.DIFF_SHA);src=i.candidate_identity(s,b,diff);need(i.index_fix(checked(src/i.ENERGY,i.ENERGY_SHA))==checked(P/PATCH,PATCH_SHA),'Energy patch mismatch')
            work=b.BASE/'r3-ect-reader-g8f1p04k';raw=checked(work/'reader'/NAME,KO_SHA);need(len(raw)==KO_SIZE,'Reader size changed');need((work/'reader/e850_ect_inspect.c').read_text()==i.C,'Reader source changed')
            inventory(b,s,z,lambda x:note('[HOST] '+x));b.baseline(diff)
            q=load('e850-r3-freq-qos-test.py','d989b94fc6d82275555914d0eac73cc4eb51f6c4541db126f966534418bb177b');o=load('e850-r3-thermal-octal-resume.py','f2e3895abbc84e191c35b9937aa5186d5e68fce5bd71380e2dec913eba75eb2c');r=load('e850-r3-thermal-stage-resume.py','5f6ee398602784e2aa6953839c4e69fd671685ae53bfef9d742c986d56faa4c2');m=r.load('e850-r3-thermal-stage.py','5a14f961bb4fd20958ef297927e9fccd5e95bd8ef4d8f4de802a04c90652384c');w=m.load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3');a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            args,meta=m.evidence(checked(P/m.PRIOR,m.PRIOR_SHA).decode(errors='replace'),w);stage='/e850-ect-'+tag;f=P/(stem+'.b64');win=subprocess.check_output(['wslpath','-w',str(f)],text=True,timeout=15).strip();packed=pack(raw);encoded=base64.b64encode(packed)
            s.NAME=NAME;s.KO_SIZE=KO_SIZE;s.KO_SHA=KO_SHA
            decode=s.decode_ps(r,m,q,o,args,meta,stage,encoded,packed).replace('EMS_ARCHIVE_HASH_PASS','ECT_READER_ARCHIVE_HASH_PASS').replace('EMS_CANDIDATE_HASH_PASS','ECT_READER_HASH_PASS').replace('EMS_RAM_STAGE_COMPLETE','ECT_READER_STAGE_COMPLETE')
            scripts=[transfer_ps(s,r,m,q,args,meta,stage,win,encoded),decode,activation_ps(s,r,m,q,args,meta,stage)]
            sizes=[len(base64.b64encode(ps.encode('utf-16-le'))) for ps in scripts];need(max(sizes)<24000,'Transport command too large');note('[HOST] READER_PREPARED archive_bytes='+str(len(packed))+' chunks='+str((len(encoded)+511)//512)+' PS_lengths='+str(sizes))
            need(input('Approve ONLY staging and one load of the bounded ECT metadata reader in existing RAM. Kernel load can fail/hang. No reboot, EMS/TMU/CPUFreq/camera load. Type INSPECT-ECT: ')=='INSPECT-ECT','Not approved')
            with f.open('xb') as fd:fd.write(b'\n'.join(encoded[j:j+512] for j in range(0,len(encoded),512))+b'\n')
            for ps,markers in zip(scripts,[('ECT_READER_TRANSFER_COMPLETE',),('DECODER_BINARY_PROBE_PASS','ECT_READER_ARCHIVE_HASH_PASS','ECT_READER_HASH_PASS','ECT_READER_STAGE_COMPLETE'),('ECT_READER_LIVE_COMPLETE','ECT_READER_INSMOD_RC=0')]):
                code,out=m.transport(a,ps);need(code==0 and all(re.search(r'(?m)^'+re.escape(v)+r'\s*$',out) for v in markers),'Reader gate incomplete; preserve RAM, no retry')
            note('[HOST] '+parse_reader(out));note('[HOST] ECT_READER_RUNTIME_COMPLETE; metadata only, not temperature measurement or thermal protection PASS');rc=0
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; preserve all files and RAM, no automatic retry, unload or forced power cut')
        finally:
            note('[HOST] UPLOAD ONLY ZIP: '+str(bundle)+'; contains private selected vendor source and log; never publish to GitHub')
            z.write(logpath,'run.log')
    return rc

if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

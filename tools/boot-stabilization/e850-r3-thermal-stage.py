#!/usr/bin/env python3
"""STEP46: stage the three verified thermal modules in live RAM; never load."""
import base64, gzip, hashlib, io, json, os, re, select, shlex, subprocess, sys, tarfile, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
B=Path.home()/'soc-project/linux510-out-base'
W=B/'r3-regdb-6eyv3jp4'; S=W/'vendor-src'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
PRIOR='e850-r3-thermal-prepare-resume-20261209-003342-97e7da.log'
PRIOR_SHA='68b927ef7499f5da55bbd6a1746172258f58704e839724a962cad1c5229ec200'
BUNDLE=B/'r3-thermal-candidate-io_tdos1/modules.tar.gz'
BUNDLE_SHA='102f3159bc6ea208e1687d5b888228f62bce3417f554b67814e38277fe9d32a3'
FIRST=['kernel/drivers/cpufreq/freq-qos-tracer.ko','kernel/kernel/sched/ems/ems.ko','kernel/drivers/thermal/samsung/exynos_thermal.ko']
LATER=['kernel/drivers/soc/samsung/dm/exynos-dm.ko','kernel/drivers/cpufreq/exynos-acme.ko']
PROVIDERS=('LITTLE0','LITTLE1','G3D')


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def checked(p,h):
    b=p.read_bytes();need(sha(b)==h,'Identity mismatch: '+p.name);return b


def load(name,h):
    p=P/name;m=types.ModuleType(name.replace('-','_'));m.__file__=str(p)
    exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m


def evidence(t,w):
    lines=t.splitlines()
    need(all(v in lines for v in ('[HOST] ARCHIVE_INVENTORY_PASS 42 release-tree + 1 separate RTC; archive SHA unchanged','[HOST] LIVE_THERMAL_PROVIDER_IDENTITIES_PASS; unbound, no probe','[HOST] STEP45C_RESUME_PREPARE_PASS; no transfer, module load, workload or reboot')) and not any(v.startswith('[HOST] STOP:') for v in lines),'STEP45-C resume not complete')
    g=t.split('[HOST] ( echo PROVIDER_BEGIN;',1)[0];g=g[g.index('[HOST] cat /proc/cmdline;'):]
    args=[v for v in g.splitlines() if v.startswith('stack_depot_disable=')]
    need(len(args)==1 and w.guard(g,args[0]),'Prior eight-core RAM guard missing')
    rows=re.findall(r'(?m)^\[HOST\] CANDIDATE (\S+) (\{[^\n]+\})$',t)
    meta={n:json.loads(v) for n,v in rows}
    need(len(rows)==len(meta)==5 and set(meta)==set(FIRST+LATER),'Prior module manifest incomplete')
    for n,v in meta.items():
        need(v['vermagic'].split()[0]==REL and v['name']==Path(n).stem.replace('-','_'),'Prior module release/name mismatch')
    need('[HOST] THERMAL_PHASE_ORDER '+repr(FIRST) in lines and '[HOST] CPUFREQ_PHASE_ORDER '+repr(LATER) in lines and any('bytes=4097225 SHA256='+BUNDLE_SHA in v for v in lines if v.startswith('[HOST] LOCAL_BUNDLE_READY ')),'Prior package identity/order missing')
    return args[0],meta


def phase_package(raw,meta):
    need(len(raw)==4097225 and sha(raw)==BUNDLE_SHA,'Full bundle identity mismatch')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        members=t.getmembers();need(len(members)==6 and {m.name for m in members}==set(FIRST+LATER)|{'manifest.json'} and all(m.isfile() for m in members),'Full bundle inventory mismatch')
        m=json.load(t.extractfile('manifest.json'))
        need(m['release']==REL and m['thermal_order']==FIRST and m['cpufreq_order']==LATER and m['modules']==meta,'Full bundle manifest mismatch')
        selected={}
        for n,v in meta.items():
            b=t.extractfile(n).read();need(len(b)==v['bytes'] and sha(b)==v['sha256'],'Module bytes mismatch: '+n)
            if n in FIRST:selected[Path(n).name]=b
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as t:
        for n in FIRST:
            name=Path(n).name;b=selected[name];i=tarfile.TarInfo(name);i.size=len(b);i.mode=0o600;t.addfile(i,io.BytesIO(b))
    return gzip.compress(out.getvalue(),compresslevel=3,mtime=0)


def source_review(a):
    def git(*args,allowed=(0,)):
        p=subprocess.run(['git','-C',str(S),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
        need(p.returncode in allowed,'Local git query failed: '+args[0]);return p.stdout
    need(git('rev-parse','HEAD').decode().strip()=='3b6b9ca5103485746684be1921bc01c0c04c8420','Source HEAD changed')
    need(git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==checked(W/'combined.diff','60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10') and not git('ls-files','--others','--exclude-standard').strip(),'Tracked source identity changed')
    pat=r'ecs_request_register|ecs_request\(|ecs_init\(|cpu_(up|down)\(|(add|remove)_cpu\(|device_(online|offline)\(|module_init\(|ems_init\(|cpuhp_setup_state|ect_ap_thermal_get_function'
    files=git('grep','-l','-E',pat,'--','kernel/sched/ems','drivers/soc/samsung/ect_parser','include/linux/ems.h',allowed=(0,1)).decode().splitlines()
    # Include ECT source paths and actual ECS definition, not broad unrelated drivers.
    need(files,'No EMS/ECS source matches');a.note('EMS_ECS_ECT_SOURCE_FILES\n'+'\n'.join(files))
    for n in files[:20]:
        p=S/n;raw=p.read_bytes();lines=raw.decode(errors='replace').splitlines();idx=set()
        for i,l in enumerate(lines):
            if re.search(pat,l):idx.update(range(max(0,i-12),min(len(lines),i+25)))
        a.note('SOURCE '+n+' SHA256 '+sha(raw)+'; context lines='+str(len(idx))+'\n'+'\n'.join(f'{i+1}: {lines[i]}' for i in sorted(idx)[:700]))
        if len(idx)>700:a.note('SOURCE_CONTEXT_TRUNCATED '+n)
    if len(files)>20:a.note('SOURCE_FILE_LIMIT; remaining paths listed above')
    a.note('EMS_ECS_SOURCE_CAPTURE_COMPLETE; manual review before module load')


def guard_command(args):
    q=lambda s:shlex.quote(s)
    tests=['test "$(uname -r)" = '+q(REL),'test "$(cat /proc/1/comm)" = busybox','test "$(cat /proc/cmdline)" = '+q(args),'test "$(cat /sys/devices/system/cpu/online)" = 0-7','test "$(wc -l < /proc/mounts)" -eq 5',"grep -qx 'none / rootfs rw 0 0' /proc/mounts","! grep -q '^/dev/mmc' /proc/mounts",'test ! -e /sys/block/mmcblk0','test ! -b /dev/mmcblk0','test ! -d /sys/module/e850_cpuhp',"awk '$1==\"MemAvailable:\" {ok=($2>=131072)} END {exit !ok}' /proc/meminfo"]
    for name in PROVIDERS:
        d='/sys/bus/platform/devices/10070000.'+name
        tests+=['test -d '+d,'test ! -L '+d+'/driver']
    for n in FIRST+LATER:tests+=['test ! -d /sys/module/'+Path(n).stem.replace('-','_')]
    return ' && '.join(tests+['echo RAM_STAGE_GUARD_PASS'])


def verify_command(stage,meta):
    tests=[]
    for n in FIRST:
        p=stage+'/'+Path(n).name;v=meta[n]
        tests+=['test "$(wc -c < '+p+')" -eq '+str(v['bytes']), 'sha256sum '+p, 'test "$(sha256sum '+p+' | cut -d \' \' -f 1)" = '+v['sha256']]
    return ' && '.join(tests+['echo THERMAL_STAGE_HASHES_PASS'])


def ps_code(a,args,stage,winfile,packed,meta):
    ps=a.PS_COMMON
    old=r'(?m)^root@e850-96:[^\n]*#\s*$';new=r'(?m)^/ #\s*$'
    need(ps.count(old)==1,'RAM prompt helper changed');ps=ps.replace(old,new)
    anchor='$s+=$p.ReadExisting()'
    need(ps.count(anchor)==1,'Serial read helper changed');ps=ps.replace(anchor,anchor+'\n        if($s.Length -gt 65536){throw \'Serial response exceeded bound\'}')
    def lit(s):return "'"+s.replace("'","''")+"'"
    def query(cmd,show=True):return ('Write-Output (Query ' if show else '$null=Query ')+lit(cmd)+(')' if show else '')
    pre=guard_command(args)
    create='test ! -e '+stage+' && mkdir -m 700 '+stage+' && echo STAGE_DIR_CREATED'
    decode='base64 -d '+stage+'/payload.b64 > '+stage+'/thermal.tar.gz && test "$(wc -c < '+stage+'/thermal.tar.gz)" -eq '+str(len(packed))+' && sha256sum '+stage+'/thermal.tar.gz && test "$(sha256sum '+stage+'/thermal.tar.gz | cut -d \' \' -f 1)" = '+sha(packed)+' && echo ARCHIVE_TRANSFER_HASH_PASS'
    extract='tar -xzf '+stage+'/thermal.tar.gz -C '+stage
    ps+='\n$i=0; $phase=\'OPEN\'\ntry{\nOpenPort 15\n$p.WriteTimeout=5000\n$phase=\'PREFLIGHT\'\n'+query(pre)+'\n$phase=\'CREATE\'\n'+query(create)+'\n$phase=\'TRANSFER\'\n'
    ps+='$chunks=[IO.File]::ReadAllLines('+lit(winfile)+')\n'
    ps+="if($chunks.Count -ne "+str((len(base64.b64encode(packed))+2047)//2048)+"){throw 'Host chunk count mismatch'}\n"
    ps+="""$i=0
foreach($chunk in $chunks){
    if($chunk.Length -gt 2048 -or $chunk.Length -lt 4 -or $chunk.Length%4 -ne 0 -or $chunk -notmatch '^[A-Za-z0-9+/]+={0,2}$'){throw 'Invalid host chunk'}
    $i++
    $null=Query ("printf '%s' '"+$chunk+"' >> "+"__STAGE__/payload.b64")
    if($i%128 -eq 0 -or $i -eq $chunks.Count){Write-Output ('TRANSFER_CHUNKS '+$i+'/'+$chunks.Count)}
}
""".replace('__STAGE__',stage)
    ps+="$phase='DECODE'\n"+query(decode)+"\n$phase='EXTRACT'\n"+query(extract,False)+"\n$phase='VERIFY'\n"+query(verify_command(stage,meta))+'\n'+query(pre)+'\n'
    ps+="Write-Output 'RAM_THERMAL_STAGE_COMPLETE'\n}catch{Write-Output ('FAILED_PHASE='+$phase+' CHUNK='+$i);Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}\nfinally{if($p -and $p.IsOpen){$p.Close()}}\n"
    return ps


def transport(a,ps):
    exe=Path('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe');need(exe.is_file(),'PowerShell absent')
    enc=base64.b64encode(ps.encode('utf-16-le')).decode();need(len(enc)<24000,'PowerShell command line too large')
    p=subprocess.Popen([str(exe),'-NoProfile','-NonInteractive','-EncodedCommand',enc],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    end=time.monotonic()+1200;buf=b'';pending=b''
    try:
        while True:
            left=end-time.monotonic();need(left>0,'Host transfer timed out; no retry')
            if not select.select([p.stdout],[],[],min(left,1))[0]:continue
            data=os.read(p.stdout.fileno(),8192)
            if not data:break
            buf+=data;pending+=data;need(len(buf)<=1024**2,'Host output exceeded bound')
            lines=pending.split(b'\n');pending=lines.pop()
            for line in lines:a.note(line.decode(errors='replace').rstrip('\r'))
        if pending:a.note(pending.decode(errors='replace'))
        rc=p.wait(timeout=10);a.note('RC='+str(rc));return rc,buf.decode(errors='replace')
    finally:
        if p.poll() is None:p.kill();p.wait()


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    tag=time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex();path=P/('e850-r3-thermal-stage-'+tag+'.log')
    with path.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path));w=load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3')
            args,meta=evidence(checked(P/PRIOR,PRIOR_SHA).decode(errors='replace'),w)
            a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            x=w.load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d')
            raw=checked(BUNDLE,BUNDLE_SHA);packed=phase_package(raw,meta);a.note('THERMAL_PHASE_PACKAGE_PASS bytes='+str(len(packed))+' SHA256='+sha(packed))
            source_review(a)
            need(w.guard(x.query(a,w.Q,ram=True),args),'Live CPU8 RAM guard failed')
            x.query(a,'echo ACPM_ECT_EVIDENCE; d=$(/bin/busybox dmesg) && { printf "%s\\n" "$d" | grep -Ei "acpm.*probe|ect.*probe|ECT VERSION|AP_THERMAL|acpm.*(error|timeout)" | tail -60; true; }; echo KERNEL_INTERFACES; ls -ld /sys/kernel/*ect* /sys/kernel/*acpm* /sys/bus/platform/devices/*ect* /sys/bus/platform/devices/*acpm* 2>/dev/null; true',ram=True)
            stage='/e850-thermal-stage-'+tag
            need(input('RAM-only transfer of three verified modules, no load. Keep cooling unobstructed and physical access available. Type STAGE-THERMAL: ')=='STAGE-THERMAL','Not approved')
            b64=base64.b64encode(packed).decode();f=P/('e850-thermal-stage-'+tag+'.b64')
            with f.open('x',encoding='ascii',newline='\n') as fd:fd.write('\n'.join(b64[i:i+2048] for i in range(0,len(b64),2048))+'\n')
            a.note('LOCAL_TRANSFER_FILE '+str(f)+'; keep private, do not upload')
            win=subprocess.check_output(['wslpath','-w',str(f)],text=True,timeout=15).strip()
            rc,t=transport(a,ps_code(a,args,stage,win,packed,meta))
            need(rc==0 and all(re.search(r'(?m)^'+m+r'\s*$',t) for m in ('ARCHIVE_TRANSFER_HASH_PASS','THERMAL_STAGE_HASHES_PASS','RAM_THERMAL_STAGE_COMPLETE')),'RAM transfer not confirmed')
            for n in FIRST:need(re.search(r'(?m)^'+meta[n]['sha256']+r'\s+'+re.escape(stage+'/'+Path(n).name)+r'\s*$',t),'Missing target SHA: '+n)
            need(w.guard(x.query(a,w.Q,ram=True),args),'Post-stage CPU8 RAM guard failed')
            a.note('STEP46_THERMAL_RAM_STAGE_PASS '+stage+'; three modules verified, no module load or reboot')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; no retry or forced power cut');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

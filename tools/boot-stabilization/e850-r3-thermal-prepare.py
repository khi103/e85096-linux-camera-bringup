#!/usr/bin/env python3
"""STEP45-C: prepare exact missing thermal/cpufreq modules, no target load."""
import gzip, hashlib, json, os, re, shlex, subprocess, sys, tarfile, tempfile, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
B=Path.home()/'soc-project/linux510-out-base'
W=B/'r3-regdb-6eyv3jp4'; O=W/'build'; S=W/'vendor-src'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
PRIOR='e850-r3-thermal-audit-20261209-001059-f8fbc7.log'
SHA='813b2e9fa73ff153f8621bf6414c2029efe897c2c5f17bd5b8f4304d939452d9'
THERM='kernel/drivers/thermal/samsung/exynos_thermal.ko'
ACME='kernel/drivers/cpufreq/exynos-acme.ko'
EXPECTED={'freq-qos-tracer.ko','ems.ko','exynos_thermal.ko','exynos-dm.ko','exynos-acme.ko'}
LABELS={'LITTLE0':'00000092','LITTLE1':'0000009c','G3D':'000000a6'}


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def sha(b): return hashlib.sha256(b).hexdigest()


def checked(p,h):
    b=p.read_bytes();need(sha(b)==h,'Identity mismatch: '+str(p));return b


def load(name,h):
    p=P/name;m=types.ModuleType(name.replace('-','_'));m.__file__=str(p)
    exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m


def prior(t,w):
    need('[HOST] STEP45B_THERMAL_CAUSE_EVIDENCE_COMPLETE; no driver load or workload' in t.splitlines() and '[HOST] STEP45B_LOCAL_EVIDENCE_COMPLETE; source/staging only, not driver execution' in t.splitlines() and not re.search(r'(?m)^\[HOST\] STOP:',t),'Prior STEP45-B incomplete')
    for i,label in enumerate(LABELS):
        s=t.split('\nZONE_BEGIN_'+str(i)+'\n',1)[1].split('\nZONE_END_'+str(i)+'\n',1)[0]
        need(label in s.splitlines() and 'disabled' in s.splitlines() and 'cat: read error: Invalid argument' in s.splitlines() and 'TEMP_RC=1' in s.splitlines(),'Unexpected zone evidence: '+label)
    s=t.split('[HOST] CPU8_RAM_LIVE_GUARD_PASS',1)[0]
    s=s[s.rfind('[HOST] cat /proc/cmdline;'):]
    args=[v for v in s.splitlines() if v.startswith('stack_depot_disable=')]
    need(len(args)==1 and w.guard(s,args[0]),'Prior live guard missing')
    return args[0]


def graph(text):
    g={}
    for line in text.splitlines():
        n,sep,rest=line.partition(':');need(sep and n not in g,'Invalid/duplicate modules.dep line')
        g[n]=rest.split()
    return g


def order(g,root):
    done=[];visiting=set()
    def visit(n):
        need(n in g and n not in visiting,'Missing or cyclic dependency: '+n)
        if n in done:return
        visiting.add(n)
        for d in g[n]:visit(d)
        visiting.remove(n);done.append(n)
    visit(root);return done


def source(a):
    def git(*args):
        return subprocess.run(['git','-C',str(S),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90).stdout
    need(git('rev-parse','HEAD').decode().strip()=='3b6b9ca5103485746684be1921bc01c0c04c8420','Source HEAD changed')
    need(git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==checked(W/'combined.diff','60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10') and not git('ls-files','--others','--exclude-standard').strip(),'Source identity changed')
    checked(O/'.config','ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777')
    def excerpt(p,pat,context=12,limit=1500):
        raw=p.read_bytes();lines=raw.decode(errors='replace').splitlines();idx=set()
        for i,l in enumerate(lines):
            if re.search(pat,l,re.I):idx.update(range(max(0,i-context),min(len(lines),i+context+1)))
        if not idx:return False
        a.note('SOURCE '+str(p.relative_to(S))+' SHA256 '+sha(raw)+'; matched context lines='+str(len(idx))+'\n'+'\n'.join(f'{i+1}: {lines[i]}' for i in sorted(idx)[:limit]))
        if len(idx)>limit:a.note('SOURCE_CONTEXT_TRUNCATED '+str(p.relative_to(S)))
        return True
    samsung=[S/n for n in git('ls-files','-z','--','drivers/thermal/samsung').decode().split('\0') if n.endswith(('.c','.h'))]
    need(samsung,'Samsung thermal source absent')
    found=False
    for p in samsung:
        found |= excerpt(p,r'hotplug|cpu_up\(|cpu_down\(|cpuhp|acpm_tmu|thermal_zone_of_sensor_register|tmu_get_temp|exynos_get_temp|exynos3830-tmu|(?:tmu|thermal).*probe\(|tmu_control\(|tmu_initialize|tmu_init\(|get_temp\s*=|set_mode\s*=|cpufreq_cooling|thermal_zone_device_enable',12)
    need(found,'No relevant Samsung thermal source matches')
    for rel,pat in [('drivers/thermal/thermal_core.c',r'thermal_zone_get_temp\(|!tz->ops->get_temp'),('drivers/thermal/thermal_sysfs.c',r'temp_show\('),('drivers/thermal/of-thermal.c',r'of_thermal_get_temp|thermal_zone_of_add_sensor|thermal_zone_of_sensor_register|THERMAL_DEVICE_DISABLED|tz->ops->get_temp'),('drivers/cpufreq/exynos-acme.c',r'exynos_cpufreq_probe\(|cpufreq_register_driver\(|cal_dfs_set_rate|cpumask|of_property_read.*(?:cpu|freq)|cpuhp|exynos_cpufreq_target'),('arch/arm64/boot/dts/exynos/s5e3830.dts',r'\b(?:LITTLE0|LITTLE1|G3D)(?:@10070000|\s*\{)|hotplug_enable|hotplug_in_threshold|hotplug_out_threshold|samsung,exynos-acme|samsung,exynos-dvfs-manager')]:
        p=S/rel
        if p.is_file():excerpt(p,pat,10)
        else:a.note('SOURCE_ABSENT '+rel)
    a.note('TARGETED_SOURCE_CAPTURE_COMPLETE; manual safety review still required')


def provider_query(label):
    need(label in LABELS,'Unexpected label')
    return '( echo PROVIDER_BEGIN; d=$(find /sys/firmware/devicetree/base -type d -name '+shlex.quote(label+'@10070000')+'); [ -n "$d" ] && [ -d "$d" ] || { echo PROVIDER_NOT_UNIQUE; exit 1; }; echo NODE="$d"; for f in compatible status tmu_name; do printf "%s=" "$f"; if [ -r "$d/$f" ]; then tr "\\000" "\\n" < "$d/$f"; else echo ABSENT; fi; done; for f in phandle linux,phandle id sensors cal_id hotplug_enable hotplug_in_threshold hotplug_out_threshold; do echo PROP=$f; if [ -r "$d/$f" ]; then /bin/busybox od -An -tx1 "$d/$f"; else echo ABSENT; fi; done; echo PLATFORM_LINKS; for p in /sys/bus/platform/devices/*; do [ -L "$p/of_node" ] || continue; [ "$(readlink -f "$p/of_node")" = "$d" ] || continue; echo PLATFORM="$p"; if [ -L "$p/driver" ]; then readlink "$p/driver"; else echo UNBOUND; fi; done; echo PROVIDER_END )'


def provider_ok(t,label):
    lines=t.splitlines();need(lines.count('PROVIDER_BEGIN')==lines.count('PROVIDER_END')==1,'Provider result incomplete')
    s='\n'.join(lines[lines.index('PROVIDER_BEGIN')+1:lines.index('PROVIDER_END')])
    need('compatible=samsung,exynos3830-tmu' in s.splitlines() and 'tmu_name='+label in s.splitlines(),'Provider identity mismatch: '+label)
    values=re.findall(r'(?m)^PROP=(?:phandle|linux,phandle)\n\s*((?:[0-9a-f]{2}[ \t]+){3}[0-9a-f]{2})\s*$',s)
    need(values and all(''.join(v.split())==LABELS[label] for v in values),'Provider phandle mismatch: '+label)
    need('status=okay' in s.splitlines() or 'status=ABSENT' in s.splitlines(),'Provider status not enabled: '+label)
    links=re.findall(r'(?m)^PLATFORM=(/sys/bus/platform/devices/[^\n]+)\nUNBOUND$',s)
    need(len(links)==1 and len(re.findall(r'(?m)^PLATFORM=',s))==1,'Provider not uniquely present/unbound: '+label)


def package(a,t,early,loaded):
    root=O/'module-root/lib/modules'/REL
    g=graph((root/'modules.dep').read_text())
    for n in (THERM,ACME):
        old=re.findall(r'(?m)^'+re.escape(n)+r':([^\n]*)$',t)
        need(len(old)==1 and old[0].split()==g[n],'Prior dependency metadata mismatch: '+n)
    first=order(g,THERM);second=order(g,ACME)
    norm=lambda n:Path(n).stem.replace('-','_')
    need(set(first)<=set(second),'Unexpected thermal dependency graph')
    missing=[n for n in second if n not in early]
    need({Path(n).name for n in missing}==EXPECTED and len(missing)==len(EXPECTED),'Unexpected missing module closure: '+repr(missing))
    need(all(norm(n) in loaded for n in second if n in early),'A required early module is not live')
    need(not any(norm(n) in loaded for n in missing),'Missing candidate already loaded')
    manifest={n.removeprefix('./'):h for h,n in (line.split('  ',1) for line in (O/'module-files.sha256').read_text().splitlines())}
    need(len(manifest)==144,'Full module manifest changed')
    prev=dict(re.findall(r'(?m)^\[HOST\] STAGED_KO (\S+) SHA256 ([a-f0-9]{64})$',t))
    def field(p,k):return subprocess.check_output(['modinfo','-F',k,str(p)],text=True,timeout=15).strip()
    meta={}
    for n in missing:
        p=root/n;need(not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(root.resolve()),'Unexpected module path')
        raw=checked(p,prev[n]);need(sha(raw)==manifest[n] and field(p,'vermagic').split()[0]==REL and field(p,'name').replace('-','_')==norm(n),'Module identity mismatch: '+n)
        meta[n]={'bytes':len(raw),'sha256':sha(raw),'name':field(p,'name'),'vermagic':field(p,'vermagic'),'depends':field(p,'depends'),'softdep':field(p,'softdep'),'firmware':field(p,'firmware')}
        a.note('CANDIDATE '+n+' '+json.dumps(meta[n],sort_keys=True))
    first_missing=[n for n in first if n in missing];later=[n for n in missing if n not in first_missing]
    need({Path(n).name for n in first_missing}=={'freq-qos-tracer.ko','ems.ko','exynos_thermal.ko'} and first_missing[-1]==THERM and later[-1]==ACME,'Unexpected phase ordering')
    a.note('THERMAL_PHASE_ORDER '+repr(first_missing));a.note('CPUFREQ_PHASE_ORDER '+repr(later))
    a.note('Relevant existing soft dependencies\n'+'\n'.join(s for s in (root/'modules.softdep').read_text().splitlines() if any(norm(n) in s.replace('-','_') for n in missing)))
    work=Path(tempfile.mkdtemp(prefix='r3-thermal-candidate-',dir=B));m=work/'manifest.json'
    m.write_text(json.dumps({'release':REL,'thermal_order':first_missing,'cpufreq_order':later,'already_early':[n for n in second if n in early],'modules':meta},sort_keys=True,indent=2)+'\n')
    pkg=work/'modules.tar.gz'
    with tarfile.open(pkg,'x:gz',compresslevel=3) as f:
        f.add(m,arcname='manifest.json',recursive=False)
        for n in missing:f.add(root/n,arcname=n,recursive=False)
    with tarfile.open(pkg,'r:gz') as f:
        need(set(f.getnames())==set(missing)|{'manifest.json'} and all(v.isfile() for v in f.getmembers()),'Package inventory mismatch')
        for n in missing:need(sha(f.extractfile(n).read())==meta[n]['sha256'],'Package hash mismatch: '+n)
        need(f.extractfile('manifest.json').read()==m.read_bytes(),'Manifest packaging mismatch')
    a.note('LOCAL_BUNDLE_READY '+str(pkg)+' bytes='+str(pkg.stat().st_size)+' SHA256='+sha(pkg.read_bytes())+'; keep local, do not upload modules')
    a.note('STEP45C_PREPARE_PASS; no transfer, module load, workload or reboot')


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    path=P/('e850-r3-thermal-prepare-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path))
            w=load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3')
            z=load('e850-r3-thermal-audit.py','a23d480762caefa1e61b2d1faffbe943c788d2967745446d0a7500a88de2b6b9')
            t=checked(P/PRIOR,SHA).decode(errors='replace');args=prior(t,w)
            a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            x=w.load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d')
            source(a)
            names=z.archive_names(gzip.decompress(checked(B/'r3-candidate-bl38hq4e/initramfs-r3.cpio.gz','fc7a05a4a105503d537fde6a24389085628723ec4d298d9ec141dd2671407d2d')))
            prefix='lib/modules/'+REL+'/';early={n[len(prefix):] for n in names if n.startswith(prefix) and n.endswith('.ko')};need(len(early)==43,'Archive module inventory changed')
            need(w.guard(x.query(a,w.Q,ram=True),args),'Live CPU8 RAM baseline changed')
            for label in LABELS:provider_ok(x.query(a,provider_query(label),ram=True),label)
            a.note('LIVE_THERMAL_PROVIDER_IDENTITIES_PASS; unbound, no probe')
            s=x.query(a,'echo MODULES_BEGIN; cat /proc/modules; echo MODULES_END',ram=True).splitlines()
            need(s.count('MODULES_BEGIN')==s.count('MODULES_END')==1 and s.index('MODULES_BEGIN')<s.index('MODULES_END'),'Incomplete module inventory')
            rows=s[s.index('MODULES_BEGIN')+1:s.index('MODULES_END')];need(rows and all(re.match(r'^\S+ \d+ \d+ ',v) for v in rows),'Module inventory format changed')
            package(a,t,early,{v.split()[0] for v in rows})
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; no retry');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

#!/usr/bin/env python3
"""STEP54: one bounded snapshot of existing TMU initialization.
No reinitialization, thermal-control writes, firmware replacement, reboot or install.
Only a small read-only diagnostic module is built and staged in /run.
"""
import base64, hashlib, json, os, re, shlex, subprocess, sys, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
LOG='e850-step53-tmu-response-20261209-230413-5a645d.log'
LH='f58f8a2941b9f7640218031f2733a33fdfac63287e4f6a1fc7eecfc367172406'
TMU='drivers/thermal/samsung'
HDR={'exynos_tmu.h':'ae4ec0efa68d0c1311a1fcf1780124a9397ffc5ab6245cdb67a044fa1d0a40a1','exynos_tmu_v2.c':'3771d2c0d7edb5a8a1e048051bf1f1ac67d7436c571aea133794e1afa3b96451'}
SOURCE='#include <linux/module.h>\n#include <linux/init.h>\n#include <linux/device.h>\n#include <linux/platform_device.h>\n#include <linux/of.h>\n#include <linux/io.h>\n#include <linux/ioport.h>\n#include <linux/mutex.h>\n#include <linux/thermal.h>\n#include "exynos_tmu.h"\n\n/* Read only the already-bound driver\'s verified resource and cached state.\n * Do not acquire a new MMIO mapping, change TMU control, or invoke IPC.\n * Offsets are from the pinned exynos_tmu_v2.c, not guessed addresses.\n */\nstatic const char * const names[] = {\n    "10070000.LITTLE0", "10070000.LITTLE1", "10070000.G3D"\n};\nstatic const char * const zones[] = { "LITTLE0", "LITTLE1", "G3D" };\n\nstatic int inspect_zone(unsigned int i)\n{\n    struct device *dev;\n    struct platform_device *pdev;\n    struct resource *res;\n    struct exynos_tmu_data *d;\n    u32 id, sensors, ctrl, ctrl1, status, raw0, raw1;\n    int ret = -EINVAL;\n\n    dev = bus_find_device_by_name(&platform_bus_type, NULL, names[i]);\n    if (!dev)\n        return -ENODEV;\n    if (!device_trylock(dev)) {\n        put_device(dev);\n        return -EBUSY;\n    }\n    if (!dev->driver || strcmp(dev->driver->name, "exynos-tmu") ||\n        !dev->of_node ||\n        !of_device_is_compatible(dev->of_node, "samsung,exynos3830-tmu"))\n        goto out;\n    if (of_property_read_u32(dev->of_node, "id", &id) ||\n        of_property_read_u32(dev->of_node, "sensors", &sensors) ||\n        id != i || sensors != (1U << (i + 1)))\n        goto out;\n    pdev = to_platform_device(dev);\n    res = platform_get_resource(pdev, IORESOURCE_MEM, 0);\n    if (!res || res->start != 0x10070000ULL ||\n        resource_size(res) != 0x800)\n        goto out;\n    d = dev_get_drvdata(dev);\n    if (!d || !mutex_trylock(&d->lock)) {\n        ret = -EBUSY;\n        goto out;\n    }\n    if (d->id != i || d->soc != SOC_ARCH_EXYNOS3830 ||\n        d->sensors != sensors || !d->base || !d->pdata ||\n        !d->enabled || atomic_read(&d->in_suspend) ||\n        d->num_of_sensors != 1 || !d->sensor_info ||\n        d->sensor_info[0].sensor_num != i + 1 ||\n        strcmp(d->tmu_name, zones[i]))\n        goto unlock;\n    /* All three zones describe the same controller. Only defined,\n     * non-destructive measurement/control/status reads, never writes.\n     */\n    ctrl = readl(d->base + 0x20);\n    ctrl1 = readl(d->base + 0x24);\n    status = readl(d->base + 0x28);\n    raw0 = readl(d->base + 0x40);\n    raw1 = readl(d->base + 0x44);\n    pr_info("E850_TMU_INIT zone=%s id=%u mask=%x cached_probe=%d hw_probe=%u core=%u trip=%u status=%08x ctrl=%08x ctrl1=%08x raw0=%08x raw1=%08x trim_type=%u trim1=%u trim2=%u cached_temp=%d\\n",\n        zones[i], id, sensors, d->num_probe, (ctrl1 >> 16) & 15,\n        ctrl & 1, (ctrl >> 12) & 1, status, ctrl, ctrl1, raw0, raw1,\n        d->sensor_info[0].cal_type, d->sensor_info[0].temp_error1,\n        d->sensor_info[0].temp_error2, d->temperature);\n    ret = 0;\nunlock:\n    mutex_unlock(&d->lock);\nout:\n    device_unlock(dev);\n    put_device(dev);\n    return ret;\n}\nstatic int __init e850_tmu_init_read(void)\n{\n    unsigned int i;\n    int ret;\n    for (i = 0; i < ARRAY_SIZE(names); i++) {\n        ret = inspect_zone(i);\n        if (ret) {\n            pr_err("E850_TMU_INIT STOP zone=%s ret=%d\\n", zones[i], ret);\n            return ret;\n        }\n    }\n    pr_info("E850_TMU_INIT COMPLETE read-only; no thermal state changed\\n");\n    return 0;\n}\nstatic void __exit e850_tmu_exit_read(void) { }\nmodule_init(e850_tmu_init_read);\nmodule_exit(e850_tmu_exit_read);\nMODULE_LICENSE("GPL");\nMODULE_DESCRIPTION("Bounded E850 existing TMU initialization snapshot");\n'

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing verified file '+str(p));b=p.read_bytes();need(sha(b)==h,'Changed file '+str(p));return b
def load(p,h,archive=False):
    b=checked(p,h)
    if archive:
        with zipfile.ZipFile(p) as z:
            need(z.testzip() is None,'Archive CRC mismatch');b=z.read('__main__.py')
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m

def prior(t):
    for s in ('TMU_LOG_DISABLED','TMU_RAW_RESPONSE_REPORTS_10C','STEP53_TMU_RESPONSE_COMPLETE','provider_ready=Y','tables_ready=Y','scheduler_ready=Y','policy_failed=N'):
        need(s in t,'Missing actual STEP53 evidence: '+s)
    need(not re.search(r'(?m)^\[HOST\] STOP:',t),'STEP53 stopped')
    r=re.search(r'(?m)^\[HOST\] TMU_REPLY_FIELDS (.+)$',t)
    need(r is not None,'Missing response fields');rows=json.loads(r[1])
    need(len(rows)==3 and {v['tzid'] for v in rows}=={0,1,2} and all(v['type']==2 and v['response_ret']==0 and v['temp_C']==10 and v['stat']==1 for v in rows),'Actual TMU fields differ')
    r=re.search(r'(?m)^\[HOST\] TMU_TRANSPORT (.+)$',t);need(r is not None,'Missing transport fields')
    rows=json.loads(r[1]);need(len(rows)==3 and all(v['ret']==0 and v['type']==2 for v in rows),'Actual transport differs')

def classify(t):
    pattern=r'(?m)^\[\s*\d+\.\d+\].*?E850_TMU_INIT zone=(LITTLE0|LITTLE1|G3D) id=(\d+) mask=([0-9a-f]+) cached_probe=(-?\d+) hw_probe=(\d+) core=(\d+) trip=(\d+) status=([0-9a-f]{8}) ctrl=([0-9a-f]{8}) ctrl1=([0-9a-f]{8}) raw0=([0-9a-f]{8}) raw1=([0-9a-f]{8}) trim_type=(\d+) trim1=(\d+) trim2=(\d+) cached_temp=(-?\d+)\s*$'
    rows=re.findall(pattern,t)
    need(len(rows)==3 and [v[0] for v in rows]==['LITTLE0','LITTLE1','G3D'],'Missing/duplicate actual hardware snapshots')
    need('E850_TMU_INIT COMPLETE read-only; no thermal state changed' in t,'Incomplete snapshot')
    for i,v in enumerate(rows):
        need(int(v[1])==i and int(v[2],16)==1<<(i+1),'Sensor identity mismatch')
        need(int(v[4])==((int(v[9],16)>>16)&15) and int(v[5])==(int(v[8],16)&1) and int(v[6])==((int(v[8],16)>>12)&1),'Register field decode mismatch')
    if any(v[5:7]!=('1','1') for v in rows):return 'TMU_CORE_OR_HARDWARE_TRIP_DISABLED; no automatic repair'
    if any(int(v[12]) not in (0,1) or int(v[13])==0 or (int(v[12])==1 and (int(v[14])==0 or int(v[13])==int(v[14]))) for v in rows):
        return 'TMU_TRIM_REVIEW_REQUIRED; no automatic repair'
    if any(int(v[3])!=int(v[4]) for v in rows):return 'TMU_CACHED_HARDWARE_PROBE_COUNT_MISMATCH; no automatic repair'
    if len({v[4] for v in rows})!=1:return 'TMU_SHARED_CONTROLLER_PROBE_COUNT_INCONSISTENT; no automatic repair'
    n=int(rows[0][4])
    if n<3:return 'TMU_NUM_PROBE_BELOW_REFERENCE_3; concrete initialization discrepancy'
    if n!=3:return 'TMU_NUM_PROBE_DIFFERS_FROM_REFERENCE_3; review hardware count semantics'
    return 'TMU_NUM_PROBE_MATCHES_REFERENCE_3; do not patch count blindly'

def build(note):
    v=load(P/'e850-step50-friday-prepare.pyz','a7b50b62c89fffaad0713013f73a9214420fc681a9f132aa4d75b33de7ffff06',True)
    h=load(P/'e850-r3-ems-candidate-build.py','36afb51cea06cd55dc4b972d974de72b5fd58487aeaeaa5f98204328e9418509')
    checked(P/'e850-step49-integrated-build.pyz','dd9f4bfd600f09e74d9cb09bf770db0ee4978fd7fc2354744e67c04c001fcd4d')
    with zipfile.ZipFile(P/'e850-step49-integrated-build.pyz') as z:manifest=json.loads(z.read('manifest.json'))
    v.candidate_check(h,manifest)
    for n,x in HDR.items():checked(v.SRC/TMU/n,x)
    env=dict(os.environ,PATH=str(h.LLVM)+':'+os.environ['PATH'])
    for k in ('KCONFIG_CONFIG','KBUILD_OUTPUT','KBUILD_SRC','KBUILD_EXTMOD','KBUILD_EXTRA_SYMBOLS','KBUILD_KCONFIG','KBUILD_MODPOST_WARN','KBUILD_MODPOST_NOFINAL','KBUILD_NOCMDDEP','MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','KBUILD_SIGN_PIN','KBUILD_BUILD_VERSION','KBUILD_BUILD_TIMESTAMP','KBUILD_BUILD_USER','KBUILD_BUILD_HOST'):
        env.pop(k,None)
    work=Path(tempfile.mkdtemp(prefix='r3-tmu-init-',dir=v.BASE));note('WORK='+str(work))
    (work/'e850_tmu_init_read.c').write_text(SOURCE)
    (work/'Makefile').write_text('obj-m := e850_tmu_init_read.o\nccflags-y += -I'+str(v.SRC/TMU)+'\n')
    v.build(['make','-C',str(v.SRC),'O='+str(v.OUT),*h.FLAGS,'M='+str(work),'-j2','modules'],env,work/'build.log',note,600)
    orig=work/'e850_tmu_init_read.ko';compact=work/'snapshot.ko'
    exports=v.exports((v.OUT/'Module.symvers').read_bytes())
    count=v.module_info(h,orig,'e850_tmu_init_read',exports,env)
    need(not v.run(['modinfo','-F','signer',orig],env).strip() and not orig.read_bytes().endswith(b'~Module signature appended~\n'),'Unexpected signed helper; do not strip')
    v.run([h.LLVM/'llvm-strip','--strip-debug','-o',compact,orig],env)
    need(v.module_info(h,compact,'e850_tmu_init_read',exports,env)==count and h.versions(v.run(['modprobe','--dump-modversions',orig],env))==h.versions(v.run(['modprobe','--dump-modversions',compact],env)),'Compact ABI changed')
    need(not v.run(['modinfo','-F','depends',compact],env).strip(),'Unexpected helper module dependencies')
    v.candidate_check(h,manifest)
    data=compact.read_bytes();need(0<len(data)<=65536,'Unexpected helper size')
    note('TMU_SNAPSHOT_MODULE_HOST_PASS imports='+str(count)+' bytes='+str(len(data))+' SHA256='+sha(data))
    return data

def stage(a,m,q,data):
    prep=q('test "$(findmnt -n -o FSTYPE /run)" = tmpfs && test ! -d /sys/module/e850_tmu_init_read && mktemp -d /run/e850-tmu-init-XXXXXXXX')
    match=re.findall(r'(?m)^/run/e850-tmu-init-[A-Za-z0-9]{8}\s*$',prep);need(len(match)==1,'Temporary RAM directory not confirmed');dest=match[0].strip()
    payload=P/('e850-step54-tmu-payload-'+os.urandom(6).hex()+'.b64')
    enc=base64.b64encode(data).decode()
    chunks=[enc[i:i+512] for i in range(0,len(enc),512)]
    with payload.open('x') as f:f.write('\n'.join(chunks)+'\n')
    ps=m.common(a,30)+r"""
try {
    OpenPort 40
    $count=0
    foreach($line in [IO.File]::ReadLines(__PAYLOAD__)) {
        if($line -notmatch '^[A-Za-z0-9+/=]{1,512}$'){throw 'Invalid local payload chunk'}
        $cmd="printf '%s' '"+$line+"' >> __DEST__/payload.b64"
        $null=Query $cmd
        $count++
    }
    if($count -ne __COUNT__){throw 'Chunk count differs'}
    Write-Output ('TMU_STAGE_CHUNKS_PASS '+$count)
}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}
finally{if($p -and $p.IsOpen){$p.Close()}}
"""
    ps=ps.replace('__PAYLOAD__',m.ps_quote('C:\\Users\\Public\\'+payload.name)).replace('__DEST__',dest).replace('__COUNT__',str(len(chunks)))
    need(len(base64.b64encode(ps.encode('utf-16-le')))<24000,'PowerShell length limit')
    rc,t=a.powershell(ps,max(180,12*len(chunks)))
    need(rc==0 and 'TMU_STAGE_CHUNKS_PASS '+str(len(chunks)) in t,'RAM transfer failed')
    target=dest+'/snapshot.ko'
    q('base64 -d '+dest+'/payload.b64 > '+target+' && test "$(stat -c %s '+target+')" = '+str(len(data))+' && printf "%s  %s\\n" '+sha(data)+' '+target+' | sha256sum -c -')
    a.note('TMU_SNAPSHOT_RAM_HASH_PASS '+target)
    return target

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Use ordinary WSL user and --run')
    prior(checked(P/LOG,LH).decode())
    d=load(P/'e850-step52-debian-resume.py','80c1a21047f69327026f7eeab8bab510742ea76b7c84a2ecf956005573b39a5d')
    m=load(P/d.PREV,d.PREV_SHA)
    s=load(P/'e850-step53-tmu-response.py','11da6ce9b5c44772339602ce8a9ade373b946662155ae7e5c429a9b1da96ca37')
    a,_,default,_,saved=m.helpers();expected=default.PREFIX+m.trial_args(saved,'boot').replace('e850.friday_core=1','e850.core_test=1')
    path=P/('e850-step54-tmu-init-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        q=lambda cmd,timeout=45:m.query(a,cmd,timeout)
        def gate():
            d.verify_state(q(m.STATE),expected);need(not d.faults(q(s.FAULT)),'Live kernel fault; stop')
        try:
            a.note('STEP54: small external diagnostic only; no full build, reboot or thermal-control change')
            data=build(a.note)
            m.approve('Confirm cooling, physical access and recovery. Authorize one read-only diagnostic kernel module using the existing bound TMU mapping; a bad hardware read may hang. Close other COM12 clients.','READ-TMU-INIT')
            gate()
            q('test "$(cat /sys/kernel/debug/exynos-thermal/emul_call)" = 0 && test -z "$(dmesg | grep -F \'E850_TMU_INIT\')" && printf "%s  %s\\n" 07ea2bd18a0c25dd4d7690b935e585315797a7a431dd29701cc7a80e83872ba5 /boot/e850-r3-trial/core/exynos_thermal.ko | sha256sum -c -')
            for n in ('LITTLE0','LITTLE1','G3D'):
                t=q('readlink -f /sys/bus/platform/devices/10070000.'+n+'/driver; cat /sys/bus/platform/devices/10070000.'+n+'/resource')
                need(re.search(r'(?m)^/sys/bus/platform/drivers/exynos-tmu\s*$',t) and re.search(r'(?im)^0x0*10070000\s+0x0*100707ff\s+',t),'Bound TMU resource differs: '+n)
            target=stage(a,m,q,data)
            gate()
            t=q('insmod '+target+'; r=$?; echo TMU_HELPER_INSMOD_RC=$r; dmesg | grep -F E850_TMU_INIT | tail -n 12; test "$r" = 0',60)
            need(d.has(t,'TMU_HELPER_INSMOD_RC=0') and not d.faults(t),'Helper load or hardware fault')
            a.note(classify(t))
            gate()
            a.note('STEP54_TMU_INIT_SNAPSHOT_COMPLETE; thermal validity still requires resolution; no sensor, trip, clock or firmware writes')
            return 0
        except (Exception,KeyboardInterrupt) as e:
            a.note('STOP: '+str(e)+'; no retry, unload or forced reset');return 1
        finally:a.note('UPLOAD ONLY '+str(path))

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

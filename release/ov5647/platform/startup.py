#!/usr/bin/env python3
import hashlib,json,os,re,stat,subprocess,sys,time
from pathlib import Path as P
HERE=P(__file__).resolve().parent
PLAN=json.loads((HERE/'startup-plan.json').read_text())
REL=PLAN['release'];DT=P('/sys/firmware/devicetree/base');MOD=P('/sys/module')
BOOT=P('/proc/sys/kernel/random/boot_id').read_text().strip()
FAULT=re.compile(PLAN['fault'],re.I);BENIGN=re.compile(PLAN['benign'])
def need(v,s):
    if not v:raise RuntimeError(s)
def read(p):return P(p).read_text().strip()
def live(n):return (MOD/n).is_dir() or n in PLAN['builtin']
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def identity(p,size,h):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p,'Missing/redirected file '+str(p));need(p.stat().st_size==size and digest(p)==h,'File identity mismatch '+str(p))
def state(activate):
    need(os.geteuid()==0 and read('/proc/1/comm')=='systemd' and os.uname().release==REL,'Wrong root/PID/release')
    need(read('/proc/sys/kernel/random/boot_id')==BOOT and read('/sys/devices/system/cpu/online')=='0-7' and int(read('/proc/sys/kernel/tainted'))==12288,'Wrong boot/CPU/taint')
    args=read('/proc/cmdline');need(args==PLAN['bootargs'],'Boot args differ')
    need(any(f[:3]==['/dev/mmcblk0p24','/','ext4'] and 'rw' in f[3].split(',') for f in map(str.split,open('/proc/mounts'))),'Root mount differs')
    need(not (MOD/'e850_cpuhp').exists(),'CPUHP unexpectedly active')
    for n,v in [('provider_ready','Y'),('tables_ready','Y'),('scheduler_ready','Y'),('policy_failed','N')]:need(read(MOD/'ems/parameters'/n)==v,'EMS '+n)
    need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','Thermal emulation')
    regs=sorted(int.from_bytes((p/'reg').read_bytes(),'big') for p in (DT/'cpus').glob('cpu@*'));need(regs==[0,1,2,3,256,257,258,259],'PSCI map differs')
    for n in ('LITTLE0','LITTLE1','G3D'):
        p=P('/sys/bus/platform/devices/10070000.'+n);need((p/'of_node').resolve(strict=True)==DT/(n+'@10070000') and (p/'of_node/reg').read_bytes().hex()=='000000001007000000000800' and (p/'driver/module').resolve(strict=True).name=='exynos_thermal','TMU device differs '+n)
    temps()
def temps():
    out={}
    for p in P('/sys/class/thermal').glob('thermal_zone*'):
        n=read(p/'type').removesuffix('_THERMAL')
        if n in ('LITTLE0','LITTLE1','G3D'):
            need(n not in out and read(p/'mode')=='enabled','Thermal mode differs '+n);t=int(read(p/'temp'));need(5000<=t<76000 and t!=10000,'Temperature STOP '+n+' mC='+str(t));out[n]=t
    need(set(out)=={'LITTLE0','LITTLE1','G3D'},'Missing thermal zone');return out
class Monitor:
    def __init__(self):
        self.raw=P('/run/e850-platform-startup.kmsg').open('xb');self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);os.lseek(self.fd,0,os.SEEK_SET);self.last=None;self.text=[]
    def drain(self):
        end=time.monotonic()+5
        while True:
            need(time.monotonic()<end,'Kmsg drain timeout')
            try:b=os.read(self.fd,65536)
            except BlockingIOError:break
            self.raw.write(b);self.raw.flush();need(self.raw.tell()<8*1024*1024,'Kmsg size bound');m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',b);need(m is not None and b.endswith(b'\n'),'Kmsg malformed');n=int(m[1]);need(n==(0 if self.last is None else self.last+1),'Kmsg gap/overrun');self.last=n
            msg=m[2].decode(errors='replace');need(not(FAULT.search(msg) and not BENIGN.search(msg)),'Kernel fault '+str(n)+' '+msg);self.text.append(msg);need(len(self.text)<20000,'Kmsg limit')
        need(self.last is not None and read('/proc/sys/kernel/random/boot_id')==BOOT and int(read('/proc/sys/kernel/tainted'))==12288,'Boot/taint/log changed');temps()
    def close(self):os.close(self.fd);self.raw.close()
def dt_preflight():
    gpu=(P('/sys/bus/platform/devices/11500000.mali/of_node')).resolve(strict=True)
    need(gpu.name=='mali@11500000' and not (gpu/'physical-memory-group-manager').exists(),'GPU node/MGM differs')
    def enabled(p):return not (p/'status').exists() or (p/'status').read_bytes() in (b'okay\0',b'ok\0')
    need(enabled(gpu),'GPU disabled')
    for n,h in PLAN['gpu_props'].items():need((gpu/n).is_file() and (gpu/n).read_bytes().hex()==h,'GPU DT differs '+n)
    root=DT/'exynos_devfreq';need(enabled(root) and (root/'compatible').read_bytes()==b'samsung,exynos-devfreq-root\0','Devfreq root differs')
    for n,props in PLAN['devfreq_props'].items():
        node=root/n;need(node.is_dir() and enabled(node),'Devfreq node differs '+n)
        for k,v in props.items():need((node/k).is_file() and (node/k).read_bytes().hex()==v,'Devfreq DT differs '+n+'/'+k)
    need(all((DT/n).is_dir() for n in ('decon_f@0x13060000','dsim@0x13070000','lt8912b_1080p60')),'Display DT nodes absent')
    need((DT/'usb@13600000/dwc3/dr_mode').read_bytes()==b'peripheral\0','Unexpected USB profile; no role change')
def rootpath():
    p=(P('/lib/modules')/REL).resolve(strict=True);need(p in (P('/lib/modules')/REL,P('/usr/lib/modules')/REL),'Unexpected module root');return p
def files():
    root=rootpath();paths={}
    for v in PLAN['modules']:
        n=v['name'];p=(HERE if v['local'] else root)/v['path'];identity(p,v['bytes'],v['sha256'])
        for field,want in [('vermagic',v['vermagic']),('depends',','.join(v['depends'])),('softdep',v['softdep'])]:
            r=subprocess.run(['modinfo','-F',field,str(p)],capture_output=True,text=True,timeout=8);need(r.returncode==0,'modinfo failed '+n+' '+field);got=r.stdout.strip()
            if field=='depends':need(set(got.replace('-','_').split(','))==set(want.split(',')),'Dependency mismatch '+n)
            else:need(' '.join(got.split())==' '.join(want.split()),'Module metadata mismatch '+n+' '+field)
        paths[n]=p
    identity(HERE/'snapshot.ko',17224,PLAN['snapshot_sha']);return paths
def activate_one(path,n,mon):
    mon.drain();need(not (MOD/n).exists(),'Unexpected already-loaded module '+n)
    p=subprocess.Popen(['insmod',str(path)]);end=time.monotonic()+45
    while p.poll() is None:
        mon.drain();need(time.monotonic()<end,'insmod timeout '+n+'; no retry or unload');time.sleep(.1)
    need(p.returncode==0 and (MOD/n).is_dir(),'Module load failed '+n);mon.drain();print('MODULE_LOAD_PASS',n,flush=True)
def npu_status():
    devices=[]
    for p in P('/sys/bus/usb/devices').glob('*'):
        if (p/'idVendor').is_file() and (p/'idProduct').is_file():devices.append([p.name,read(p/'idVendor'),read(p/'idProduct')])
    print('USB_ENUMERATION',json.dumps(devices),flush=True)
    print('NPU_ENUMERATED; inference NOT_TESTED' if any(x[1:]==['300c','5801'] for x in devices) else 'NPU_NOT_OBSERVED; host profile/physical population not established',flush=True)
def main():
    need(sys.argv[1:] in (['--check'],['--activate']),'Use --check or --activate');activate=sys.argv[1:]==['--activate']
    if activate:
        # No driver is started during the settling period. The kernel thermal
        # controller remains active. Never retry a failed or out-of-range read.
        time.sleep(max(0.0,22.0-time.monotonic()))
        for i in range(3):
            state(True)
            print('E850_THERMAL_READY_SAMPLE',i,round(time.monotonic(),3),temps(),flush=True)
            if i<2:time.sleep(0.3)
    else:
        state(False)
    dt_preflight();paths=files();need(all(live(n) for n in PLAN['baseline']),'Baseline prerequisite missing')
    # A cold boot must not pick up the original installed FIMC-IS through autoload.
    if activate:need((HERE/'authorized').is_file() and read(HERE/'authorized')=='E850-APPROVED-COLD-TRIAL','Explicit deployment authorization absent');need(not any((MOD/v['name']).exists() for v in PLAN['modules']) and not (MOD/'e850_tmu_init_read').exists(),'Unexpected module already loaded; no replay')
    if not activate:print('AUTONOMOUS_PREFLIGHT_PASS; no module load',flush=True);npu_status();return
    mon=Monitor()
    try:
        mon.drain();snapshot_start=len(mon.text);activate_one(HERE/'snapshot.ko','e850_tmu_init_read',mon)
        need(all(any(re.search(r'E850_TMU_INIT zone='+n+r' .*cached_probe=3 hw_probe=3 core=1 trip=1 ',s) for s in mon.text[snapshot_start:]) for n in ('LITTLE0','LITTLE1','G3D')) and any('E850_TMU_INIT COMPLETE read-only' in s for s in mon.text[snapshot_start:]),'TMU snapshot not established')
        for v in PLAN['modules']:
            need(all(live(n) for n in v['depends']),'Inactive dependency '+v['name']);activate_one(paths[v['name']],v['name'],mon)
            if v['name']=='fimc_is':
                end=time.monotonic()+20
                while not (any(s.endswith('E850_CAMERA_CORE_READY') for s in mon.text) and any(s.endswith('E850_CAMERA_SENSOR_READY device_id=1') for s in mon.text)):
                    mon.drain();need(time.monotonic()<end,'Provider readiness timeout; no CIS probe');time.sleep(.1)
            if v['name']=='exynos_devfreq':
                need(len(list(P('/sys/class/devfreq').glob('*')))==5,'Devfreq domain registration differs')
            if v['name']=='mali_kbase':
                need((P('/sys/bus/platform/devices/11500000.mali/driver/module')).resolve(strict=True).name=='mali_kbase' and P('/dev/mali0').is_char_device(),'GPU binding absent')
                need(any('No memory group manager is configured' in s for s in mon.text),'GPU native MGM marker absent')
        need((P('/sys/bus/platform/devices/14410000.is_sensor1/driver/module')).resolve(strict=True).name=='fimc_is' and (P('/sys/bus/i2c/devices/7-0036/driver/module')).resolve(strict=True).name=='is_cis_ov5647','Camera binding differs')
        need(P('/dev/fb0').is_char_device() and P('/dev/mali0').is_char_device(),'Display/GPU node absent')
        need(any('E850_CAMERA_CORE_READY' in s for s in mon.text) and any('E850_CAMERA_SENSOR_READY device_id=1' in s for s in mon.text),'Camera readiness markers absent')
        need(any('No memory group manager is configured' in s for s in mon.text),'GPU native MGM marker absent')
        need(any(read(p/'type')=='thermal-gpufreq-0' and int(read(p/'max_state'))>0 for p in P('/sys/class/thermal').glob('cooling_device*')),'GPU cooling absent')
        state(True);mon.drain();npu_status();print('AUTONOMOUS_DRIVER_INIT_PASS; capture/display/acceleration/network NOT tested by this service',flush=True)
    finally:mon.close()
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);sys.exit(1)

#!/usr/bin/env python3
"""Prepare a separate, non-installed autonomous OV5647 platform candidate.
Uses retained exact inputs; no target I/O, reboot, build, role switch or saveenv.
"""
import hashlib, io, json, os, re, sys, tarfile, time, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PRIOR='e850-platform-acceptance-20261212-010659-1c93ae'
GPU='e850-gpu-activation-20261212-012702-6f8bae'
CAM='e850-integrated-trial-20261212-004659-ddd6ba'
ARCH='e850-r3-integration-20261209-134150-bf2663.zip'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
HASHES={PRIOR+'.zip':'77b1102f798d9122b0ee2e71d4ba994dfd9318b7fd5c1b0843e21cf7aef09027',GPU+'.zip':'abef3c169bef83ff8dff5f5ec47b31f21d7ef1122697af7fe271c042cbd7b324',CAM+'.zip':'d9644a005fa24dfab51e94df8c4ca9584815fe790afb5f94e0b92b2cab5afe63',ARCH:'104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9'}
ORDER='phy_exynos_mipi samsung_iommu_group samsung_iommu samsung_dma_heap camerapp votf dma_buf_container exynos_btsops3830 exynos_bts exynos_devfreq exynos_pd_dbg fb cfbimgblt cfbcopyarea cfbfillrect dpu i2c_dev fimc_is is_cis_ov5647 mali_kbase gpu_cooling'.split()
BASELINE='clk_exynos cmupmucal dss dwc3_exynos_usb ect_parser exynos_acpm exynos_cpupm exynos_dm exynos_el3_mon exynos_itmon exynos_pd exynos_pm_qos exynos_pmu ifconn_notifier phy_exynos_usbdrd_super pinctrl_samsung_core s2m_pdic_module shm_ipc snd_soc_samsung_abox snd_soc_samsung_abox_gic exynos_thermal exynos_acme freq_qos_tracer ems'.split()
SNAP_SHA='bc525d6da8fbafac7247755c8f7287c67d127f9d6db67741acfbd4945e63f020'
GPU_PROPS={'compatible': '61726d2c6d616c6900', 'reg': '000000001150000000005000', 'interrupts': '000000000000007e00000004000000000000007f00000004000000000000007d00000004', 'interrupt-names': '4a4f42004d4d550047505500', 'g3d_cmu_cal_id': '0b040004', 'power-domains': '00000032', 'g3d_genpd_name': '70642d67336400', '#cooling-cells': '00000002', 'governor': '696e74657261637469766500', 'interactive_info': '0005c0a80000004b00000000', 'gpu_dvfs_table_size': '0000000600000007', 'gpu_dvfs_table': '000f46280000005f000000640000000100177bb8001e8c5000000000000d32e8000000500000005a0000000100177bb8001e8c5000000000000b8150000000500000005a000000010014a140001637800000000000091ff0000000460000005a00000001000f78f0001011480000000000069b680000003c0000005000000001000ce4c8000c4c70000000000005c0a8000000000000004600000001000a50a00009eb1000000000', 'gpu_sustainable_info': '0000000000000000000000000000000000000000', 'gpu_pmqos_cpu_cluster_num': '00000002', 'gpu_pmu_status_reg_offset': '00001d04', 'gpu_pmu_status_local_pwr_mask': '00000001', 'gpu_max_clock': '000f4628', 'gpu_max_clock_limit': '000f4628', 'gpu_min_clock': '0005c0a8', 'gpu_dvfs_start_clock': '0005c0a8', 'gpu_dvfs_bl_config_clock': '0005c0a8', 'gpu_default_voltage': '000c3500', 'gpu_cold_minimum_vol': '00000000', 'gpu_voltage_offset_margin': '0000927c', 'gpu_tmu_control': '00000001', 'gpu_temp_throttling_level_num': '00000006', 'gpu_temp_throttling': '00091ff000069b680005c0a800026160000186a0000186a0', 'gpu_power_coeff': '00000271', 'gpu_dvfs_time_interval': '00000005', 'gpu_default_wakeup_lock': '00000001', 'gpu_dynamic_abb': '00000000', 'gpu_early_clk_gating': '00000000', 'gpu_dvs': '00000000', 'gpu_inter_frame_pm': '00000000', 'gpu_perf_gathering': '00000000', 'gpu_runtime_pm_delay_time': '00000032', 'gpu_dvfs_polling_time': '0000001e', 'gpu_pmqos_int_disable': '00000001', 'gpu_pmqos_mif_max_clock': '001ff3b0', 'gpu_pmqos_mif_max_clock_base': '0009eb10', 'gpu_cl_dvfs_start_base': '0005c0a8', 'gpu_debug_level': '00000003', 'gpu_trace_level': '00000008', 'gpu_mo_min_clock': '0005c0a8', 'gpu_boost_gpu_min_lock': '00000000', 'gpu_boost_egl_min_lock': '001c9080', 'gpu_vk_boost_max_lock': '0004f588', 'gpu_vk_boost_mif_min_lock': '000f78f0', 'gpu_bts_support': '00000001', 'gpu_power_off_clock': '0005c0a8', 'phandle': '000000a8'}
DEVFREQ_PROPS={'devfreq_mif@17000010': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700001000000000', 'devfreq_type': '00000000', 'devfreq_domain_name': '4d494600', 'pm_qos_class': '0000000c', 'pm_qos_class_max': '0000000d', 'dm-index': '00000002', 'freq_info': '00177bb800066c8800066c8800066c8800177bb800066c88', 'boot_info': '0000002800177bb8', 'governor': '00000000', 'dfs_id': '0b040000', 'use_acpm': '7472756500', 'acpm-ipc-channel': '00000001', 'update_fvp': '7472756500', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500'}, 'devfreq_int@17000020': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700002000000000', 'devfreq_type': '00000001', 'devfreq_domain_name': '494e5400', 'pm_qos_class': '00000008', 'pm_qos_class_max': '0000000a', 'dm-index': '00000003', 'freq_info': '000a2d780000c3500000c3500000c350000a2d78000a2d78', 'boot_info': '00000028000a2d78', 'governor': '00000000', 'dfs_id': '0b040001', 'use_acpm': '7472756500', 'acpm-ipc-channel': '00000001', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500'}, 'devfreq_disp@17000030': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700003000000000', 'devfreq_type': '00000002', 'devfreq_domain_name': '4449535000', 'pm_qos_class': '0000000e', 'pm_qos_class_max': '0000000f', 'dm-index': '00000005', 'freq_info': '00061a800000c3500000c3500000c35000061a8000061a80', 'boot_info': '0000002800061a80', 'governor': '00000000', 'dfs_id': '0b040007', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500'}, 'devfreq_cam@17000040': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700004000000000', 'devfreq_type': '00000003', 'devfreq_domain_name': '43414d00', 'pm_qos_class': '00000010', 'pm_qos_class_max': '00000012', 'dm-index': '00000004', 'freq_info': '000a87500009eb100000fde80009eb10000a87500009eb10', 'boot_info': '000000280009eb10', 'governor': '00000000', 'dfs_id': '0b040006', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500'}, 'devfreq_aud@17000050': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700005000000000', 'devfreq_type': '00000004', 'devfreq_domain_name': '41554400', 'pm_qos_class': '00000011', 'pm_qos_class_max': '00000013', 'dm-index': '00000006', 'freq_info': '000fc3280003f3b80003f3b80003f3b8000fc3280003f3b8', 'boot_info': '000000280003f3b8', 'governor': '00000000', 'dfs_id': '0b040005', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500', 'pd_name': '70642d61756400', 'power-domains': '0000002f'}}
KO_SHA='cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f'

def need(v,msg):
    if not v:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<128*1024*1024,'Invalid file '+str(p));b=p.read_bytes();need(sha(b)==h,'SHA mismatch '+str(p));return b
def archive(name):
    z=zipfile.ZipFile(io.BytesIO(checked(P/name,HASHES[name])));need(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'ZIP CRC/duplicate '+name);return z
def inputs(raw,manifest):
    need(manifest['kind']=='HOST_INPUTS_NOT_INSTALLABLE' and not manifest['missing_inputs'] and manifest['release']==REL and len(manifest['files'])==22,'Unexpected input manifest')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        ms=t.getmembers();want=set(manifest['files'])|{'manifest.json'}
        need(len(ms)==len(want) and set(m.name for m in ms)==want and all(m.isfile() and 0<=m.size<128*1024*1024 for m in ms),'Unexpected tar inventory')
        need(json.load(t.extractfile('manifest.json'))==manifest,'Embedded manifest differs')
        files={n:t.extractfile(n).read() for n in manifest['files']}
    for n,b in files.items():need([len(b),sha(b)]==manifest['files'][n],'Input identity '+n)
    return files

def plan(graph,camlog,gpuresult):
    mods=graph['modules'];built=set(graph['builtin']);seen=set(BASELINE)|built
    need(gpuresult['runtime_rc']==0 and gpuresult['loads']=={'mali_kbase':0,'gpu_cooling':0} and gpuresult['gpu_driver_bound'] and gpuresult['gpu_cooling_registered'],'GPU runtime evidence incomplete')
    # Verify the actual successful camera/display order from its runtime log.
    events=[]
    for line in camlog.splitlines():
        m=re.search(r"^COMMAND_START \['insmod', '([^']+)'\]$",line)
        if m:events.append(Path(m[1]).name.replace('.ko','').replace('-','_'))
        m=re.search(r'^HDMI_MODULE_LOADED (\w+)$',line)
        if m:events.append(m[1])
    need(events==ORDER[:-2],'Actual module order differs: '+str(events))
    result=[]
    for n in ORDER:
        v=dict(mods[n]);need(set(v['depends'])<=seen,'Unresolved hard dependency '+n+': '+str(set(v['depends'])-seen));seen.add(n)
        if n=='fimc_is':v.update(path='fimc-is.ko',bytes=7640472,sha256=KO_SHA,local=True)
        result.append(dict(name=n,**{k:v[k] for k in ('path','bytes','sha256','depends','vermagic','softdep')},local=v.get('local',False)))
    return result

# This service is a NEW cold-start candidate, NOT a previously executed test.
# The --check path is read-only; activation requires a separate boot flag and
# an explicit deployment authorization file. No auto-retry, capture or USB role change.
STARTUP=r'''#!/usr/bin/env python3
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
    args=read('/proc/cmdline');need(args==PLAN['bootargs']+(' e850.platform=1' if activate else '') or (not activate and args==PLAN['bootargs']+' e850.platform=1'),'Boot args differ')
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
            need(n not in out and read(p/'mode')=='enabled','Thermal mode differs '+n);t=int(read(p/'temp'));need(5000<=t<55000 and t!=10000,'Temperature STOP '+n);out[n]=t
    need(set(out)=={'LITTLE0','LITTLE1','G3D'},'Missing thermal zone');return out
class Monitor:
    def __init__(self):
        self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);os.lseek(self.fd,0,os.SEEK_SET);self.last=None;self.text=[]
    def drain(self):
        end=time.monotonic()+5
        while True:
            need(time.monotonic()<end,'Kmsg drain timeout')
            try:b=os.read(self.fd,65536)
            except BlockingIOError:break
            m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',b);need(m is not None and b.endswith(b'\n'),'Kmsg malformed');n=int(m[1]);need(n==(0 if self.last is None else self.last+1),'Kmsg gap/overrun');self.last=n
            msg=m[2].decode(errors='replace');need(not(FAULT.search(msg) and not BENIGN.search(msg)),'Kernel fault '+str(n)+' '+msg);self.text.append(msg);need(len(self.text)<20000,'Kmsg limit')
        need(self.last is not None and read('/proc/sys/kernel/random/boot_id')==BOOT and int(read('/proc/sys/kernel/tainted'))==12288,'Boot/taint/log changed');temps()
    def close(self):os.close(self.fd)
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
    identity(HERE/'snapshot.ko',16712,PLAN['snapshot_sha']);return paths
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
    need(sys.argv[1:] in (['--check'],['--activate']),'Use --check or --activate');activate=sys.argv[1:]==['--activate'];state(activate)
    dt_preflight();paths=files();need(all(live(n) for n in PLAN['baseline']),'Baseline prerequisite missing')
    # A cold boot must not pick up the original installed FIMC-IS through autoload.
    if activate:need((HERE/'authorized').is_file() and read(HERE/'authorized')=='E850-APPROVED-COLD-TRIAL','Explicit deployment authorization absent');need(not any((MOD/v['name']).exists() for v in PLAN['modules']) and not (MOD/'e850_tmu_init_read').exists(),'Unexpected module already loaded; no replay')
    if not activate:print('AUTONOMOUS_PREFLIGHT_PASS; no module load',flush=True);npu_status();return
    mon=Monitor()
    try:
        mon.drain();activate_one(HERE/'snapshot.ko','e850_tmu_init_read',mon)
        need(all(any(re.search(r'E850_TMU_INIT zone='+n+r' .*cached_probe=3 hw_probe=3 core=1 trip=1 ',s) for s in mon.text) for n in ('LITTLE0','LITTLE1','G3D')) and any('E850_TMU_INIT COMPLETE read-only' in s for s in mon.text),'TMU snapshot not established')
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
'''
UNIT='''[Unit]\nDescription=E850-96 reviewed platform initialization (candidate)\nAfter=local-fs.target systemd-udevd.service\nConditionKernelCommandLine=e850.platform=1\nConditionPathExists=/opt/e850-platform/authorized\n\n[Service]\nType=oneshot\nExecStart=/usr/bin/python3 -I /opt/e850-platform/startup.py --activate\nRemainAfterExit=yes\nRestart=no\nTimeoutStartSec=infinity\n\n[Install]\nWantedBy=multi-user.target\n'''

def package(files,manifest,graph,camlog,gpu,snapshot):
    seq=plan(graph,camlog,gpu);need(len(snapshot)==16712 and sha(snapshot)==SNAP_SHA,'Snapshot helper identity')
    # Boot arguments preserve the actually verified core init selector. The added
    # service flag is NOT yet approved or tested on the real initramfs.
    config={'release':REL,'bootargs':manifest['bootargs_trial'],'baseline':BASELINE,'builtin':graph['builtin'],'modules':seq,'snapshot_sha':SNAP_SHA,'gpu_props':GPU_PROPS,'devfreq_props':DEVFREQ_PROPS,'fault':r'Kernel panic|Unable to handle kernel|Internal error: Oops|\bBUG:|\[BUG\]|WARNING: CPU:|soft lockup|hard lockup|RCU.*stall|acpm_tmu.*IPC error|Unhandled fault|SError|CFI failure|System MMU fault|E850_CORE STOP|already DMA enabled|invalid exp_gain_count|outstanding DMA ownership|driver bug.*active buffer|is_sensor_runtime_(?:suspend|resume)\(\):-[0-9]+|already clk on|is_group_stop.*(?:fail|timeout)|is_queue_stop_streaming.*fail|GPU fault|GPU.*(?:reset failed|power on failed)','benign':r'\bdpm: run \[default\] at \[el1_serror\]\s*$'}
    compile(STARTUP,'autonomous startup candidate','exec')
    out=dict(files);out['deployment/opt/e850-platform/startup.py']=STARTUP.encode();out['deployment/opt/e850-platform/startup-plan.json']=json.dumps(config,sort_keys=True,indent=2).encode();out['deployment/opt/e850-platform/fimc-is.ko']=files['camera/fimc-is.ko'];out['deployment/opt/e850-platform/snapshot.ko']=snapshot;out['deployment/etc/systemd/system/e850-platform.service']=UNIT.encode()
    out['deployment/NOT-INSTALLED.txt']=('CANDIDATE ONLY. Do not copy or enable the service yet. Existing boot-kit paths remain unchanged. Proposed kernel args add e850.platform=1 only on a separately approved volatile trial. The real initramfs acceptance of this selector, actual DT preflight and service autoload ordering, GPU OPP warning, independent UART recovery, actual HDMI programming/visible output, USB Host/Ethernet/NPU, WLBT firmware, GPU userspace acceleration, DVS and persistent boot are not verified. No authorization file included. Never switch USB role while relying on ACM. NPU USB enumeration 300c:5801 is conditional and does not prove inference.\n').encode()
    mf={'kind':'AUTONOMOUS_PLATFORM_CANDIDATE_NOT_INSTALLED','files':{n:[len(b),sha(b)] for n,b in out.items()},'activation_order':ORDER,'usb_host':'BLOCKED_PENDING_SEPARATE_RECOVERY_AND_ROLE_TRIAL','service_runtime':'NOT_RUN'};out['manifest.json']=json.dumps(mf,sort_keys=True,indent=2).encode();return out,mf

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--prepare'],'Ordinary WSL user --prepare only');tag=time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex();log=P/('e850-autonomous-prepare-'+tag+'.log')
    def note(s):print(s,flush=True);f.write(s+'\n');f.flush()
    with log.open('x') as f:
        try:
            with archive(PRIOR+'.zip') as a:manifest=json.loads(a.read('boot-input-manifest.json'))
            with archive(GPU+'.zip') as a,zipfile.ZipFile(io.BytesIO(a.read('target-result.zip'))) as g:need(g.testzip() is None,'GPU inner CRC');gpu=json.loads(g.read('acceptance.json'))
            with archive(CAM+'.zip') as a,zipfile.ZipFile(io.BytesIO(a.read('target-result.zip'))) as c:need(c.testzip() is None,'Camera inner CRC');camlog=c.read('runtime.log').decode()
            with archive(ARCH) as a:graph=json.loads(a.read('module-graph.json'))
            src=P/(PRIOR+'-boot-inputs.tar.gz');need(src.is_file() and not src.is_symlink() and src.stat().st_size<160*1024*1024,'Retained input package missing/oversize');files=inputs(src.read_bytes(),manifest)
            snapshot=checked(Path.home()/'soc-project/linux510-out-base/r3-tmu-init-h00p_hcg/snapshot.ko',SNAP_SHA);out,mf=package(files,manifest,graph,camlog,gpu,snapshot);note('ACTUAL_INPUTS_AND_MODULE_ORDER_PASS')
            dst=P/('e850-autonomous-platform-'+tag+'.tar.gz')
            with tarfile.open(dst,'x:gz',format=tarfile.USTAR_FORMAT) as t:
                for n,b in out.items():i=tarfile.TarInfo(n);i.size=len(b);i.mode=0o600;t.addfile(i,io.BytesIO(b))
            with tarfile.open(dst,'r:gz') as t:need(len(t.getmembers())==len(out) and set(t.getnames())==set(out) and all(t.extractfile(n).read()==b for n,b in out.items()),'Candidate roundtrip')
            note('AUTONOMOUS_CANDIDATE_READY_NOT_INSTALLED '+str(dst)+' SHA256='+sha(dst.read_bytes()));note('HOST_ONLY_COMPLETE; no target I/O, build, installation, reboot or role switch');return 0
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e)+'; preserve all inputs');return 1
        finally:note('UPLOAD ONLY '+str(log))
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);sys.exit(1)

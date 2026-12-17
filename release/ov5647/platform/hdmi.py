BOOT=None
LAST=None
KMSG_SHA=None
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
EXPECTED='stack_depot_disable=on kasan.stacktrace=off kvm-arm.mode=protected cgroup_disable=pressure cgroup.memory=nokmem maxcpus=8 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage e850.vbus=1 e850.storage=boot root=/dev/mmcblk0p24 e850.core_test=1'
REQUIRED=('phy_exynos_mipi', 'samsung_iommu_group', 'samsung_iommu', 'samsung_dma_heap', 'camerapp', 'votf', 'dma_buf_container', 'exynos_btsops3830', 'exynos_bts', 'exynos_devfreq', 'exynos_pd_dbg', 'fb', 'cfbimgblt', 'cfbcopyarea', 'cfbfillrect', 'dpu', 'i2c_dev', 'fimc_is', 'is_cis_ov5647', 'mali_kbase', 'gpu_cooling', 'e850_tmu_init_read')
FAULT='kernel panic|Unable to handle kernel|Internal error: Oops|\\bBUG:|\\[BUG\\]|WARNING: CPU:|soft lockup|hard lockup|RCU.*stall|acpm_tmu.*IPC error|Unhandled fault|SError|CFI failure|divide by zero|System MMU fault|E850_CORE STOP|already DMA enabled|invalid exp_gain_count|outstanding DMA ownership|driver bug.*active buffer|is_sensor_runtime_(?:suspend|resume)\\(\\):-[0-9]+|already clk on|is_group_stop.*(?:fail|timeout)|is_queue_stop_streaming.*fail|queued buffer is not empty'
BENIGN='\\bdpm: run \\[default\\] at \\[el1_serror\\]\\s*$'

import hashlib, json, os, re, subprocess, sys, time, zipfile, shutil
from pathlib import Path as P
STAGE=P('/run/e850-hdmi-init'); log=STAGE/'kernel.kmsg';report=STAGE/'acceptance.json'
def need(v,m):
    if not v:raise RuntimeError(m)
def read(p):return P(p).read_text().strip()
def ident(p):
    p=P(p);need(p.is_file() and not p.is_symlink(),'Missing prior stage file '+str(p));return [p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest()]
def temps():
    out={}
    for p in P('/sys/class/thermal').glob('thermal_zone*'):
        n=read(p/'type').removesuffix('_THERMAL')
        if n in ('LITTLE0','LITTLE1','G3D'):
            need(n not in out and read(p/'mode')=='enabled','Thermal mode differs');v=int(read(p/'temp'));need(5000<=v<76000 and v!=10000,'Temperature safety STOP '+n+' '+str(v));out[n]=v
    need(set(out)=={'LITTLE0','LITTLE1','G3D'},'Missing thermal zone');return out
def freq():
    out={}
    for name,cpus in [('policy0','0 1 2 3'),('policy4','4 5 6 7')]:
        p=P('/sys/devices/system/cpu/cpufreq')/name;need(read(p/'related_cpus')==cpus and read(p/'scaling_governor')=='schedutil','CPUFreq policy differs '+name)
        lo,hi,cur=[int(read(p/x)) for x in ('scaling_min_freq','scaling_max_freq','scaling_cur_freq')];need(0<lo<=cur<=hi,'CPUFreq value outside configured range');out[name]=[lo,hi,cur]
    return out
def state():
    need(os.geteuid()==0 and read('/proc/1/comm')=='systemd' and os.uname().release==REL and read('/proc/sys/kernel/random/boot_id')==BOOT and read('/proc/cmdline')==EXPECTED and read('/sys/devices/system/cpu/online')=='0-7' and int(read('/proc/sys/kernel/tainted'))==12288,'Current system changed')
    need(any(x[:3]==['/dev/mmcblk0p24','/','ext4'] and 'rw' in x[3].split(',') for x in map(str.split,open('/proc/mounts'))),'Root differs')
    need(any(x[:3]==['tmpfs','/run','tmpfs'] for x in map(str.split,open('/proc/mounts'))),'Run not tmpfs')
    for n,v in [('provider_ready','Y'),('tables_ready','Y'),('scheduler_ready','Y'),('policy_failed','N')]:need(read('/sys/module/ems/parameters/'+n)==v,'EMS differs '+n)
    need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','Thermal emulation')
    need(not P('/sys/module/e850_cpuhp').exists(),'Unexpected CPUHP')
    dev=P('/sys/bus/platform/devices/14410000.is_sensor1');cis=P('/sys/bus/i2c/devices/7-0036')
    need((dev/'driver/module').resolve(strict=True).name=='fimc_is' and (cis/'driver/module').resolve(strict=True).name=='is_cis_ov5647' and read(dev/'power/runtime_status')=='suspended' and read(dev/'power/runtime_usage')=='0','Camera not idle/bound')
    installed()
    live={l.split()[0]:l.split()[4] for l in read('/proc/modules').splitlines()};need(all(live.get(n)=='Live' for n in REQUIRED),'Module state differs')
    for p in P('/proc').iterdir():
        if not p.name.isdigit() or int(p.name)==os.getpid():continue
        try:
            comm=read(p/'comm');argv=(p/'cmdline').read_bytes().split(b'\0')
            need(comm not in ('insmod','modprobe','rmmod') and not any(a.endswith((b'/camera-run.py',b'/finite.py',b'/resume-run.py',b'/ov5647-cap.py')) for a in argv),'Competing module/camera application')
            for f in (p/'fd').iterdir():
                try:d=os.readlink(f)
                except FileNotFoundError:continue
                need(not re.match(r'/dev/(video\d+|media\d+|dma_heap/)',d),'Open camera/DMA FD '+d)
        except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
    temps()
def split(raw):
    ms=list(re.finditer(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',raw));need(ms and ms[0].start()==0,'Bad kmsg');r=[(int(m[1]),raw[m.start():ms[i+1].start() if i+1<len(ms) else len(raw)]) for i,m in enumerate(ms)];need(all(s==i for i,(s,b) in enumerate(r)),'Old log gap');return r
class Monitor:
    def __init__(self):
        raw=P('/run/e850-platform-startup.kmsg').read_bytes();need(hashlib.sha256(raw).hexdigest()==KMSG_SHA,'Archived kmsg changed');self.old=split(raw);need(len(self.old)==LAST+1,'Archive range differs');self.last=None;self.seen=False;self.total=len(raw);self.out=log.open('xb');self.out.write(raw);self.out.flush();self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);os.lseek(self.fd,0,os.SEEK_SET)
    def drain(self):
        end=time.monotonic()+3
        while True:
            need(time.monotonic()<end,'Kmsg drain timeout')
            try:b=os.read(self.fd,65536)
            except BlockingIOError:break
            m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;',b);need(m is not None and b.endswith(b'\n'),'Bad live record');n=int(m[1]);need(self.last is None or n==self.last+1,'Kmsg gap/duplicate');self.last=n
            if n<=LAST:
                need(b==self.old[n][1],'Archived/live overlap differs');self.seen=self.seen or n==LAST
            else:
                need(self.seen,'Prior endpoint absent');self.total+=len(b);need(self.total<8*1024*1024,'Kmsg bound');self.out.write(b);self.out.flush();msg=b.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace');need(not(re.search(FAULT,msg,re.I) and not re.search(BENIGN,msg)),'Kernel fault seq='+str(n)+' '+msg)
        need(self.seen and read('/proc/sys/kernel/random/boot_id')==BOOT and int(read('/proc/sys/kernel/tainted'))==12288,'Prior endpoint/boot/taint differs')
    def close(self):os.close(self.fd);self.out.close()
# No sysfs writes; short duty-cycled load, affinity set only for child.
WORKER="""import os,sys,time,hashlib
cpu=int(sys.argv[1]);os.sched_setaffinity(0,{cpu});assert os.sched_getaffinity(0)=={cpu};end=time.monotonic()+8;n=0
while time.monotonic()<end:
 t=time.monotonic()+.035
 while time.monotonic()<t:hashlib.sha256(b'x'*4096).digest();n+=1
 time.sleep(.065)
print(cpu,n,flush=True)
"""
def sample(phase,rows,mon):
    mon.drain();rows.append({'phase':phase,'temp_mC':temps(),'policy_kHz':freq()});print('CPU_SAMPLE',json.dumps(rows[-1],sort_keys=True),flush=True)
def details():
    data={'devfreq':{},'thermal_trips':{},'tools':{},'firmware_names':[],'mali_nodes':[],'usb_devices':[],'net_interfaces':[],'rtc':{},'module_files':{}}
    for p in P('/sys/class/devfreq').glob('*'):
        data['devfreq'][p.name]={n:read(p/n) for n in ('cur_freq','min_freq','max_freq','governor','available_frequencies') if (p/n).is_file()}
    for p in P('/sys/class/thermal').glob('thermal_zone*'):
        data['thermal_trips'][read(p/'type')]={x.name:read(x) for x in p.glob('trip_point_*') if x.name.endswith(('_temp','_type'))}
    for n in ('iw','ip','bluetoothctl','clinfo','eglinfo','modinfo','modprobe'):data['tools'][n]=bool(shutil.which(n))
    for p in P('/sys/bus/platform/devices').glob('*'):
        if 'mali' in p.name or '11500000' in p.name:data['mali_nodes'].append([p.name,(p/'driver').resolve().name if (p/'driver').is_symlink() else None])
    for p in P('/sys/bus/usb/devices').glob('*'):
        if (p/'idVendor').is_file() and (p/'idProduct').is_file():data['usb_devices'].append([p.name,read(p/'idVendor'),read(p/'idProduct')])
    data['net_interfaces']=[p.name for p in P('/sys/class/net').glob('*')]
    for p in P('/sys/class/rtc').glob('rtc*'):
        data['rtc'][p.name]={n:read(p/n) for n in ('name','date','time','hctosys') if (p/n).is_file()}
    # Identify specific missing GPU/USB/WLBT prerequisites; no firmware reads/copy.
    for n in ('mali_kbase','memory_group_manager','smsc95xx','xhci_exynos','scsc_platform_mif','scsc_mx','scsc_wlan','scsc_bt','exynos_acme'):
        a=subprocess.run(['modinfo','-n',n],capture_output=True,text=True,timeout=5) if data['tools']['modinfo'] else None
        data['module_files'][n]={'loaded':P('/sys/module',n).exists(),'modinfo':a.stdout.strip() if a and a.returncode==0 else None}
    for root in (P('/lib/firmware'),P('/vendor/firmware'),P('/vendor/etc/wifi')):
        if root.is_dir():
            for p in root.rglob('*'):
                if p.is_file() and re.search(r'mx140|mx250|scsc|slsi|wlbt|mali',p.name,re.I):
                    data['firmware_names'].append(str(p));need(len(data['firmware_names'])<=200,'Firmware inventory bound')
    return data

MANIFEST={'startup.py': [10478, 'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f'], 'snapshot.ko': [17224, 'bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a'], 'startup-plan.json': [28155, 'e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a'], 'fimc-is.ko': [7659424, '32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa'], 'is-cis-ov5647.ko': [39448, '25a25ef339a19d0ed9eabf6327ea60b94d01c3352bc26762639bda60a8708040'], 'e850-platform.service': [497, '33eb1f67db35f422be0df60c2a44f5ec41c818dbe5b8e432a9bc70604280df86'], 'authorized': [25, 'eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632']}
ORDER=['phy_exynos_mipi', 'samsung_iommu_group', 'samsung_iommu', 'samsung_dma_heap', 'camerapp', 'votf', 'dma_buf_container', 'exynos_btsops3830', 'exynos_bts', 'exynos_devfreq', 'exynos_pd_dbg', 'fb', 'cfbimgblt', 'cfbcopyarea', 'cfbfillrect', 'dpu', 'i2c_dev', 'fimc_is', 'is_cis_ov5647', 'mali_kbase', 'gpu_cooling']
AFTER=False

def installed():
    dest=P('/opt/e850-platform');unit=P('/etc/systemd/system/e850-platform.service');link=unit.parent/'multi-user.target.wants'/unit.name
    need(dest.is_dir() and dest.resolve(strict=True)==dest and set(p.name for p in dest.iterdir())==set(MANIFEST)-{unit.name},'Installed service inventory differs')
    need(dest.stat().st_uid==0 and dest.stat().st_mode&0o777==0o700,'Platform directory owner or mode')
    for n,expected in MANIFEST.items():
        path=unit if n==unit.name else dest/n
        need(path.resolve(strict=True)==path and not path.is_symlink() and
             path.stat().st_uid==0 and not path.stat().st_mode&0o022 and
             ident(path)==expected,'Installed platform identity '+n)
    need(subprocess.check_output(['systemctl','show',unit.name,'-p','ExecStart','--value'],
                                 text=True,timeout=8).count(str(dest/'startup.py'))==1,'Active service command')
    need(link.is_symlink() and link.resolve(strict=True)==unit,'Enable link differs')
    r=subprocess.run(['systemctl','show',unit.name,'-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus','-p','ConditionResult'],capture_output=True,text=True,timeout=10)
    need(r.returncode==0 and dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainStatus':'0','ConditionResult':'yes'},'Automatic service not successful')
    s=read('/run/e850-platform-startup.log');need(re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)\s*$',s)==['e850_tmu_init_read']+ORDER and 'AUTONOMOUS_DRIVER_INIT_PASS;' in s,'Automatic initialization log differs')
    need(all(P(n).is_char_device() for n in ('/dev/fb0','/dev/mali0','/dev/video102','/dev/video214')),'Expected device absent')
    for p in P('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            for f in (p/'fd').iterdir():
                try:d=os.readlink(f)
                except FileNotFoundError:continue
                need(not d.startswith('/dev/mali') and d!='/dev/fb0','GPU/display application active '+d)
        except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue

ENV_FILE=P('/etc/e850/boot1-env.sha256')

def check_env():
    need(ENV_FILE.resolve(strict=True)==ENV_FILE and ENV_FILE.is_file()
         and ENV_FILE.stat().st_uid==0 and not ENV_FILE.stat().st_mode&0o077,
         'Missing or unsafe saved environment reference')
    ENV_SHA=read(ENV_FILE)
    need(re.fullmatch(r'[0-9a-f]{64}',ENV_SHA),'Invalid saved environment digest')
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1','Boot1 RO differs')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(hashlib.sha256(f.read(131072)).hexdigest()==ENV_SHA,'Saved env differs')

import ctypes,fcntl,mmap,struct
class Fix(ctypes.Structure):
    _fields_=[('id',ctypes.c_char*16),('smem_start',ctypes.c_ulong),('smem_len',ctypes.c_uint32),('type',ctypes.c_uint32),('type_aux',ctypes.c_uint32),('visual',ctypes.c_uint32),('xpanstep',ctypes.c_uint16),('ypanstep',ctypes.c_uint16),('ywrapstep',ctypes.c_uint16),('line_length',ctypes.c_uint32),('mmio_start',ctypes.c_ulong),('mmio_len',ctypes.c_uint32),('accel',ctypes.c_uint32),('capabilities',ctypes.c_uint16),('reserved',ctypes.c_uint16*2)]
def geometry(v,f):
    need(len(v)==160 and len(f)==80 and ctypes.sizeof(Fix)==80 and Fix.line_length.offset==48,'Native fb ABI differs')
    x,y,xv,yv,xo,yo,bpp,gray=struct.unpack_from('<8I',v);fix=Fix.from_buffer_copy(f)
    need((x,y,xv,bpp,gray)==(1920,1080,1920,32,0) and xo==0 and 1080<=yv<=2160 and yo+y<=yv,'FB visible mode differs')
    need(fix.type==0 and fix.visual==2 and fix.line_length==7680 and fix.smem_len==16588800 and fix.line_length*yv<=fix.smem_len,'FB allocation/stride differs')
    r,g,b,a=[struct.unpack_from('<3I',v,32+i*12) for i in range(4)]
    need(sorted([r[0],g[0],b[0]])==[0,8,16] and all(c[1:]==(8,0) for c in (r,g,b)) and (a[1]==0 or a==(24,8,0)),'Unsupported FB color layout')
    off=yo*fix.line_length;n=y*fix.line_length;need(off+n<=fix.smem_len,'Visible span outside mapping')
    alpha=0xff<<24 if a[1] else 0
    px=[struct.pack('<I',alpha|(255<<c[0])) for c in (r,g,b)]
    pattern=(b''.join(p*640 for p in px))*1080
    return off,n,fix.smem_len,pattern,{'mode':[x,y,xv,yv,bpp],'offset':[xo,yo],'stride':fix.line_length,'allocation':fix.smem_len,'bitfields':[r,g,b,a]}
def query_fb(fd):
    v=bytearray(160);f=bytearray(80);fcntl.ioctl(fd,0x4600,v,True);fcntl.ioctl(fd,0x4602,f,True);return v,f

BRIDGE_OPS=[('write', 72, 8, 255), ('write', 72, 9, 255), ('write', 72, 10, 255), ('write', 72, 11, 124), ('write', 72, 12, 255), ('write', 72, 66, 4), ('write', 72, 49, 177), ('write', 72, 50, 177), ('write', 72, 51, 14), ('write', 72, 55, 0), ('write', 72, 56, 34), ('write', 72, 96, 130), ('write', 72, 57, 69), ('write', 72, 58, 0), ('write', 72, 59, 0), ('write', 72, 68, 49), ('write', 72, 85, 68), ('write', 72, 87, 1), ('write', 72, 90, 2), ('write', 72, 62, 214), ('write', 72, 63, 212), ('write', 72, 65, 60), ('write', 72, 178, 0), ('write', 73, 19, 0), ('write', 73, 18, 4), ('write', 73, 20, 0), ('write', 73, 21, 0), ('write', 73, 26, 3), ('write', 73, 27, 3), ('write', 73, 16, 1), ('write', 73, 17, 10), ('write', 73, 24, 44), ('write', 73, 25, 5), ('write', 73, 28, 128), ('write', 73, 29, 7), ('write', 73, 47, 12), ('write', 73, 52, 152), ('write', 73, 53, 8), ('write', 73, 54, 101), ('write', 73, 55, 4), ('write', 73, 56, 36), ('write', 73, 57, 0), ('write', 73, 58, 4), ('write', 73, 59, 0), ('write', 73, 60, 148), ('write', 73, 61, 0), ('write', 73, 62, 88), ('write', 73, 63, 0), ('or', 72, 171, 3), ('or', 72, 178, 1), ('write', 73, 78, 255), ('write', 73, 79, 86), ('write', 73, 80, 105), ('write', 73, 81, 128), ('write', 73, 31, 94), ('write', 73, 32, 1), ('write', 73, 33, 44), ('write', 73, 34, 1), ('write', 73, 35, 250), ('write', 73, 36, 0), ('write', 73, 37, 200), ('write', 73, 38, 0), ('write', 73, 39, 94), ('write', 73, 40, 1), ('write', 73, 41, 44), ('write', 73, 42, 1), ('write', 73, 43, 250), ('write', 73, 44, 0), ('write', 73, 45, 200), ('write', 73, 46, 0), ('write', 73, 66, 100), ('write', 73, 67, 0), ('write', 73, 68, 4), ('write', 73, 69, 0), ('write', 73, 70, 89), ('write', 73, 71, 0), ('write', 73, 72, 242), ('write', 73, 73, 6), ('write', 73, 74, 0), ('write', 73, 75, 114), ('write', 73, 76, 69), ('write', 73, 77, 0), ('write', 73, 82, 8), ('write', 73, 83, 0), ('write', 73, 84, 178), ('write', 73, 85, 0), ('write', 73, 86, 228), ('write', 73, 87, 13), ('write', 73, 88, 0), ('write', 73, 89, 228), ('write', 73, 90, 138), ('write', 73, 91, 0), ('write', 73, 92, 52), ('write', 73, 30, 79), ('write', 73, 81, 0), ('write', 72, 3, 127), ('sleep', 20), ('write', 72, 3, 255), ('write', 72, 68, 48), ('write', 72, 81, 5), ('write', 72, 80, 36), ('write', 72, 81, 45), ('write', 72, 82, 4), ('write', 72, 105, 14), ('write', 72, 105, 142), ('write', 72, 106, 0), ('write', 72, 108, 184), ('write', 72, 107, 81), ('write', 72, 4, 251), ('write', 72, 4, 255), ('write', 72, 127, 0), ('write', 72, 168, 19), ('write', 72, 2, 247), ('write', 72, 2, 255), ('write', 72, 3, 207), ('write', 72, 3, 255)]
BRIDGE_REF_SHA='01ce150263b80b6b4f4dfb66ddf32b5c7f1f37e3a39e3b86cb0337577acbecd7'

# Exact reference operations were parsed from the SHA-pinned private source on
# the host. No forced I2C, arbitrary shell, bus scan, DT/clock/GPIO changes.
def bridge_preflight(mon):
    mon.drain();temps()
    dt=P('/sys/firmware/devicetree/base').resolve(strict=True);node=dt/'lt8912b_1080p60'
    def cells(p):
        b=p.read_bytes();need(len(b)%4==0,'Malformed DT cells '+str(p));return struct.unpack('>'+str(len(b)//4)+'I',b)
    for n,v in {'resolution':(1920,1080),'timing,refresh':(60,),'timing,h-porch':(148,88,44),'timing,v-porch':(36,4,5),'data_lane':(4,),'mode':(0,),'eotp_disabled':(1,),'dsc_en':(0,)}.items():need(cells(node/n)==v,'HDMI DT differs '+n)
    need(cells(dt/'panel_0'/'ddi_id')==(255,) and cells(dt/'panel_0'/'lcd_info')==cells(node/'phandle'),'Panel selector differs')
    need(cells(dt/'decon_f@0x13060000'/'psr_mode')==(0,),'Not DECON video mode')
    for n in ('13060000.decon_f','13070000.dsim'):need((P('/sys/bus/platform/devices')/n/'driver').is_symlink(),'Display binding absent '+n)
    adapters=[p for p in P('/sys/bus/i2c/devices').glob('i2c-*') if (p/'of_node').is_symlink() and (p/'of_node').resolve()==dt/'i2c@13840000']
    need(len(adapters)==1 and re.fullmatch(r'i2c-\d+',adapters[0].name),'Unique HDMI I2C adapter absent');bus=adapters[0].name[4:];dev=P('/dev/i2c-'+bus);st=dev.stat()
    need(dev.is_char_device() and read('/sys/class/i2c-dev/i2c-'+bus+'/dev')==str(os.major(st.st_rdev))+':'+str(os.minor(st.st_rdev)),'I2C chardev identity differs')
    for a in ('0048','0049'):need(not os.path.lexists('/sys/bus/i2c/devices/'+bus+'-'+a),'I2C client already registered; no force access')
    tools=[shutil.which(n) for n in ('i2cget','i2cset')];need(all(tools),'I2C tools missing')
    # Refuse another userspace owner before bridge access. Existing service idle
    # guard covers camera/GPU/display. Recheck after the cable swap.
    for p in P('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            for f in (p/'fd').iterdir():
                try:d=os.readlink(f)
                except FileNotFoundError:continue
                need(d!=str(dev),'HDMI I2C adapter already open')
        except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
    fd=os.open('/dev/fb0',os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
    try:geometry(*query_fb(fd))
    finally:os.close(fd)
    mon.drain();temps();return bus,tools

def bridge_transfer(bus,tools,ops,guard):
    deadline=time.monotonic()+35;count=0;writes=0
    def access(kind,addr,reg,val=None):
        nonlocal count,writes
        guard();need(time.monotonic()<deadline,'Bridge time bound exceeded; no retry')
        need(addr in (0x48,0x49) and 0<=reg<=255 and (val is None or 0<=val<=255),'Invalid bridge access')
        args=[tools[0 if kind=='read' else 1],'-y',bus,hex(addr),hex(reg)]
        if kind=='write':args.append(hex(val))
        args.append('b')
        p=subprocess.run(args,capture_output=True,text=True,timeout=3);count+=1
        print('BRIDGE_IO',count,kind,hex(addr),hex(reg),val,'RC',p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
        need(p.returncode==0,'Bridge transaction failed; partial volatile configuration possible; no retry')
        guard()
        if kind=='read':
            need(re.fullmatch(r'0x[0-9a-fA-F]{2}',p.stdout.strip()),'Unexpected I2C read response');return int(p.stdout.strip(),16)
        writes+=1
    chip=[access('read',0x48,0),access('read',0x48,1)];need(chip==[0x12,0xb2],'LT8912B chip ID differs; no writes')
    before=bool(access('read',0x48,0xc1)&0x80)
    for op in ops:
        if op[0]=='sleep':need(op==('sleep',20),'Unexpected delay');time.sleep(.02);guard();continue
        kind,addr,reg,val=op;need(kind in ('write','or'),'Invalid bridge operation')
        if kind=='or':val|=access('read',addr,reg)
        access('write',addr,reg,val)
    need(writes==115,'Write count differs')
    # Only read back the two RMW mode bits which the reference explicitly reads.
    sync=access('read',0x48,0xab);mode=access('read',0x48,0xb2)
    need(sync&3==3 and mode&1==1,'Bridge mode bit readback differs')
    after=bool(access('read',0x48,0xc1)&0x80);guard()
    return {'chip_id':chip,'writes':writes,'transactions':count,'hpd_before':before,'hpd_after':after,'sync_bits':sync&3,'hdmi_mode_bit':mode&1,'reference_sha256':BRIDGE_REF_SHA,'volatile_programming':'PASS'}

def program_bridge(mon):
    bus,tools=bridge_preflight(mon)
    def guard():mon.drain();temps()
    r=bridge_transfer(bus,tools,BRIDGE_OPS,guard);r['bus']=int(bus)
    print('BRIDGE_RESULT '+json.dumps(r,sort_keys=True),flush=True);return r

def inventory():
    # New boot, before ACM reconnect. Read-only enumeration; no RF or USB role
    # changes, no packet generation or firmware loads. Not a functional PASS.
    def opt(p):
        try:return read(p)
        except OSError:return None
    usb=[]
    for p in sorted(P('/sys/bus/usb/devices').glob('*')):
        if (p/'idVendor').is_file() and (p/'idProduct').is_file():
            usb.append({'node':p.name,**{n:opt(p/n) for n in ('idVendor','idProduct','bDeviceClass','speed','product')}})
    nets=[{'name':p.name,'operstate':opt(p/'operstate'),'carrier':opt(p/'carrier')} for p in sorted(P('/sys/class/net').glob('*'))]
    udcs=[{'name':p.name,'state':opt(p/'state')} for p in sorted(P('/sys/class/udc').glob('*'))]
    bt=[p.name for p in sorted(P('/sys/class/bluetooth').glob('hci*'))]
    rtc={n:opt(P('/sys/class/rtc/rtc0')/n) for n in ('name','since_epoch','hctosys','date','time')}
    return {'usb':usb,'network':nets,'udc':udcs,'bluetooth':bt,'rtc':rtc,'npu_candidate_300c_5801':any(x['idVendor']=='300c' and x['idProduct']=='5801' for x in usb),'scope':'enumeration_only'}

def fresh_anchor():
    global LAST,KMSG_SHA
    k=P('/run/e850-platform-startup.kmsg').read_bytes();rows=split(k);need(rows and rows[0][0]==0,'Fresh core log missing')
    for n,b in rows:
        msg=b.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace');need(not(re.search(FAULT,msg,re.I) and not re.search(BENIGN,msg)),'Fresh startup fault seq '+str(n))
    LAST=rows[-1][0];KMSG_SHA=hashlib.sha256(k).hexdigest();return k
AUTH=b'E850-HDMI-AUTONOMOUS-APPROVED\n'

def bridge_ready(mon):
    # Check readiness only before the first access. Never retry a transaction.
    deadline=time.monotonic()+30
    stable=0
    checked_at=None
    while time.monotonic()<deadline:
        mon.drain()
        sample=temps()  # existing mode, coverage, 10 C and 5..54 C guards
        stable=stable+1 if max(sample.values())<76000 else 0
        print('HDMI_TEMPERATURE',round(time.monotonic(),3),sample,stable,flush=True)
        if stable>=5:
            if checked_at is None or time.monotonic()-checked_at>6:
                state()
                checked_at=time.monotonic()
            check_env()
            mon.drain()
            final=temps()
            now=time.monotonic()
            print('HDMI_BEFORE_IO',round(now,3),final,flush=True)
            need(now<deadline,'HDMI preparation timeout')
            if max(final.values())<76000 and now-checked_at<=6:
                return
            # No I2C access yet. A warm but valid sample breaks the streak.
            stable=0
        time.sleep(1)
    raise RuntimeError('HDMI temperature did not settle before first access')

rc=1;mon=None
try:
    need(not sys.argv[1:] and STAGE.is_dir() and STAGE.resolve(strict=True)==STAGE,'Wrong startup invocation')
    need(P('/opt/e850-hdmi-init/authorized').is_file() and not P('/opt/e850-hdmi-init/authorized').is_symlink() and P('/opt/e850-hdmi-init/authorized').read_bytes()==AUTH,'Missing authorization')
    BOOT=read('/proc/sys/kernel/random/boot_id');need(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',BOOT),'Bad boot id')
    state();check_env();fresh_anchor();mon=Monitor();mon.drain()
    # One initialization on this new boot, after the existing core service.
    inv=inventory();bridge_ready(mon);r=program_bridge(mon);state();check_env();mon.drain()
    with (STAGE/'result.json').open('x') as f:json.dump({'boot':BOOT,'bridge':r,'pre_bridge_inventory':inv,'temperatures':temps(),'scope':'bridge_programmed_not_physical_observation'},f,sort_keys=True);f.write('\n')
    print('AUTONOMOUS_HDMI_INIT_PASS; physical monitor observation separate',flush=True);rc=0
except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True)
finally:
    if mon:mon.close()
sys.exit(rc)

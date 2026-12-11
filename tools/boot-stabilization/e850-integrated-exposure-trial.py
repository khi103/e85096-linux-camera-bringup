#!/usr/bin/env python3
"""One volatile CPU8 trial from the verified R20 pre-fix faulted CPU8 boot. No build/install/saveenv."""
import ast, fcntl, hashlib, io, json, os, re, shlex, subprocess, sys, tarfile, termios, time, tty, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); PREFIX='e850-integrated-trial-'
BOOT='6499ebed-5209-4318-83a4-b551e1cb0035'
PREP='e850-camera-exposure-prepared-20261212-003337-f1acf7.tar.gz'
PREP_SHA='fc7d683c5ea1aef14dbb589dd9613a2cad7c386d16226da17564d5e941a79337'
RUNTIME_SHA='37a49e63d6aac88f00218f9076af7b2aba1920ed3272518c66220eed5f30cf87'
FINITE_SHA='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
KO_SHA='cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f'

def need(v,s):
    if not v:raise RuntimeError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<64*1024*1024,'Missing/invalid input '+str(p));b=p.read_bytes();need(sha(b)==h,'SHA mismatch '+str(p));return b
def load(n,h):
    p=P/n;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+repr(a[:100]));return s.replace(a,b,1)

def package(raw):
    need(sha(raw)==PREP_SHA,'Prepared tar differs')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as z:
        names={'fimc-is.ko','camera-run.py.candidate','finite.py.candidate','manifest.json'};ms=z.getmembers()
        need(len(ms)==4 and {m.name for m in ms}==names and all(m.isfile() and m.size<16*1024*1024 for m in ms),'Prepared inventory differs')
        data={n:z.extractfile(n).read() for n in names};mf=json.loads(data.pop('manifest.json'))
    need(mf['kind']=='HOST_ONLY_NOT_FOR_INSTALL' and mf['files']=={k:[len(b),sha(b)] for k,b in data.items()},'Prepared manifest differs')
    ko=data['fimc-is.ko'];src=data['camera-run.py.candidate'];fin=data['finite.py.candidate']
    need(len(ko)==7640472 and sha(ko)==KO_SHA and sha(src)==RUNTIME_SHA and sha(fin)==FINITE_SHA,'Prepared component differs')
    return ko,src,fin

IDLE=r'''
def actual_idle():
    st=observed_state(str(STAGE));rows=st['module_rows'];mods={r[0]:r for r in rows}
    need(st['boot']==MON.boot and st['pid1']=='systemd' and st['cpu']=='0-7' and not st['taint'] & ~12288,'Idle state changed')
    need(not st['active'] and not st['opened'] and not st['blocked'],'Active camera/module tasks or device FD')
    need(len(rows)==len(mods) and set(mods)==set(REQUIRED_MODULES) and all(len(r)==5 and r[4]=='Live' for r in rows),'Camera module set changed')
    dev=P('/sys/bus/platform/devices/14410000.is_sensor1');cis=P('/sys/bus/i2c/devices/7-0036')
    need((dev/'driver/module').resolve(strict=True).name=='fimc_is' and (cis/'driver/module').resolve(strict=True).name=='is_cis_ov5647','Sensor binding differs')
    need(read(dev/'power/runtime_status')=='suspended' and read(dev/'power/runtime_usage')=='0','Sensor not runtime-suspended/usage0')
    print('CAMERA_IDLE_STATE_PASS',json.dumps(st,sort_keys=True),flush=True)
def verify_quiesced_after(before):
    MON.guard();actual_idle();MON.guard()
    with MON.lock:raw=MON.path.read_bytes()
    lines=[m[2].decode(errors='replace') for m in re.finditer(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',raw) if int(m[1])>before]
    need(all(any(k in x for x in lines) for k in ('is_sensor_runtime_suspend():0','rsctype: 1, rsccount: device[0], core[0]','is_ssx_video_close(0):0','is_ssxvc0_video_close(0):0')),'Missing post-cycle suspend/close/drain evidence')
    need(sum('E850_RAW_CIS_EXPOSURE_OWNED; framework AE not supported' in x for x in lines)==1,'R20 sensor-owned exposure marker absent or duplicated')
    need(not any('queued buffer is not empty' in x for x in lines),'Queue not empty after capture')
    print('CAMERA_EXPOSURE_OWNED_PASS',flush=True)
    if any('dvfs table is NOT selected' in x for x in lines):print('CAMERA_DVFS_SELECTION_UNRESOLVED',flush=True)
    if any('start/end overlapped' in x for x in lines):print('CAMERA_CSI_IRQ_OVERLAP_OBSERVED',flush=True)
    print('CAMERA_POST_CYCLE_IDLE_PASS',flush=True)
'''
PERIPH=r'''
PERIPHERAL_DONE=False
def independent_peripherals():
    global PERIPHERAL_DONE
    need(not PERIPHERAL_DONE,'Duplicate peripheral phase')
    MON.guard();cool();args=sys.argv[:]
    try:
        sys.argv=['peripherals','peripherals']
        exec(compile(PERIPHERAL,'reviewed peripheral checks','exec'),{'__name__':'peripherals','MON':MON,'STAGE':STAGE,'guarded_cmd':guarded_cmd,'temperature':temperature,'digest':digest,'REL':REL,'I2C_PATH':I2C_PATH,'I2C_SHA':I2C_SHA})
    finally:sys.argv=args
    MON.guard();cool();PERIPHERAL_DONE=True
    print('INDEPENDENT_PERIPHERALS_COMPLETE',flush=True)
'''


def peripheral_prepare(per):
    spec={n:{'path':v['path'],'bytes':v['bytes'],'sha256':v['sha256'],'depends':v['depends']} for n,v in PERIPH_MODULES.items()}
    anchor="    missing=[n for n in PLAN['required'] if not loaded(n)]"
    block="""    extra=__EXTRA__
    # Only reviewed modules; no modprobe softdep cascade and no manual frequency writes.
    unrelated=[n for n in PLAN['required'] if n not in extra and not loaded(n)]
    if unrelated:block('HDMI','inactive dependencies: '+','.join(unrelated));return
    prerequisites=set(extra['exynos_devfreq']['depends'])|{'exynos_thermal','exynos_acme'}
    absent=[n for n in sorted(prerequisites) if not loaded(n)]
    if absent:block('HDMI','devfreq prerequisites absent: '+','.join(absent));return
    root=P('/sys/firmware/devicetree/base/exynos_devfreq')
    domains={'devfreq_mif@17000010':('MIF',0),'devfreq_int@17000020':('INT',1),'devfreq_disp@17000030':('DISP',2),'devfreq_cam@17000040':('CAM',3),'devfreq_aud@17000050':('AUD',4)}
    def enabled(p):return not (p/'status').exists() or (p/'status').read_bytes() in (b'okay\\x00',b'ok\\x00')
    if not root.is_dir() or not enabled(root) or (root/'compatible').read_bytes()!=b'samsung,exynos-devfreq-root\\x00':block('HDMI','devfreq root DT not established');return
    for name,(domain,idx) in domains.items():
        node=root/name
        if not node.is_dir() or not enabled(node) or (node/'devfreq_domain_name').read_bytes()!=domain.encode()+b'\\x00' or (node/'devfreq_type').read_bytes()!=idx.to_bytes(4,'big'):block('HDMI','devfreq domain DT differs '+name);return
    expected_props={'devfreq_mif@17000010': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700001000000000', 'devfreq_type': '00000000', 'devfreq_domain_name': '4d494600', 'pm_qos_class': '0000000c', 'pm_qos_class_max': '0000000d', 'dm-index': '00000002', 'freq_info': '00177bb800066c8800066c8800066c8800177bb800066c88', 'boot_info': '0000002800177bb8', 'governor': '00000000', 'dfs_id': '0b040000', 'use_acpm': '7472756500', 'acpm-ipc-channel': '00000001', 'update_fvp': '7472756500', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500'}, 'devfreq_int@17000020': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700002000000000', 'devfreq_type': '00000001', 'devfreq_domain_name': '494e5400', 'pm_qos_class': '00000008', 'pm_qos_class_max': '0000000a', 'dm-index': '00000003', 'freq_info': '000a2d780000c3500000c3500000c350000a2d78000a2d78', 'boot_info': '00000028000a2d78', 'governor': '00000000', 'dfs_id': '0b040001', 'use_acpm': '7472756500', 'acpm-ipc-channel': '00000001', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500'}, 'devfreq_disp@17000030': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700003000000000', 'devfreq_type': '00000002', 'devfreq_domain_name': '4449535000', 'pm_qos_class': '0000000e', 'pm_qos_class_max': '0000000f', 'dm-index': '00000005', 'freq_info': '00061a800000c3500000c3500000c35000061a8000061a80', 'boot_info': '0000002800061a80', 'governor': '00000000', 'dfs_id': '0b040007', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500'}, 'devfreq_cam@17000040': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700004000000000', 'devfreq_type': '00000003', 'devfreq_domain_name': '43414d00', 'pm_qos_class': '00000010', 'pm_qos_class_max': '00000012', 'dm-index': '00000004', 'freq_info': '000a87500009eb100000fde80009eb10000a87500009eb10', 'boot_info': '000000280009eb10', 'governor': '00000000', 'dfs_id': '0b040006', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500'}, 'devfreq_aud@17000050': {'compatible': '73616d73756e672c6578796e6f732d6465766672657100', 'reg': '000000001700005000000000', 'devfreq_type': '00000004', 'devfreq_domain_name': '41554400', 'pm_qos_class': '00000011', 'pm_qos_class_max': '00000013', 'dm-index': '00000006', 'freq_info': '000fc3280003f3b80003f3b80003f3b8000fc3280003f3b8', 'boot_info': '000000280003f3b8', 'governor': '00000000', 'dfs_id': '0b040005', 'use_delay_time': '66616c736500', 'bts_update': '66616c736500', 'pd_name': '70642d61756400', 'power-domains': '0000002f'}}
    for name,props in expected_props.items():
        if any(not (root/name/k).is_file() or (root/name/k).read_bytes().hex()!=v for k,v in props.items()):block('HDMI','devfreq property identity differs '+name);return
    for n,entry in extra.items():identity(ROOT/entry['path'],entry)
    for n in ('exynos_devfreq','exynos_pd_dbg'):
        if not loaded(n):
            guard();need(guarded_cmd(['insmod',str(ROOT/extra[n]['path'])],45)==0 and loaded(n),'Peripheral module load failed '+n);guard();note('HDMI_DEPENDENCY_LOADED '+n)
    entries=list(P('/sys/class/devfreq').glob('*'));note('DEVFREQ_CLASS_ENTRIES '+json.dumps([v.name for v in entries]))
    if len(entries)<len(domains):block('HDMI','not all five expected devfreq class devices registered');return
""".replace('__EXTRA__',repr(spec))
    return once(per,anchor,block+anchor)

BRIDGE_FUNCTION="    def bridge():\n        import shutil,stat,fcntl,struct\n        buses=[p for p in P('/sys/bus/i2c/devices').glob('i2c-*') if (p/'of_node').is_symlink() and (p/'of_node').resolve().name=='i2c@13840000']\n        if len(buses)!=1:return blocked('I2C1 DT adapter not unique')\n        bus=buses[0].name.removeprefix('i2c-');need(bus.isdigit(),'Invalid adapter name')\n        for addr in ('0048','0049'):\n            if (P('/sys/bus/i2c/devices')/(bus+'-'+addr)/'driver').is_symlink():return blocked('bridge address kernel-owned; no forced access')\n        # Only the exact prebuilt, dependency-free I2C character driver.\n        if not shutil.which('i2cget'):return blocked('i2cget unavailable')\n        module=P('/lib/modules')/REL/I2C_PATH\n        if not P('/sys/module/i2c_dev').exists():\n            if not module.is_file() or module.is_symlink() or module.stat().st_size!=372864 or digest(module)!=I2C_SHA:return blocked('i2c-dev module missing or identity differs')\n            need(guarded_cmd(['insmod',str(module)],30)==0,'i2c-dev load failed; preserve state')\n        MON.guard();need(P('/sys/module/i2c_dev').is_dir(),'i2c_dev not registered')\n        node=P('/dev/i2c-'+bus);cls=P('/sys/class/i2c-dev/i2c-'+bus)\n        for _ in range(10):\n            if node.is_char_device() and (cls/'dev').is_file():break\n            time.sleep(.2)\n        if not node.is_char_device() or not (cls/'dev').is_file():return blocked('i2c-dev loaded but character node unavailable')\n        st=node.stat();need(stat.S_ISCHR(st.st_mode) and read(cls/'dev')==str(os.major(st.st_rdev))+':'+str(os.minor(st.st_rdev)) and os.major(st.st_rdev)==89 and os.minor(st.st_rdev)==int(bus),'I2C char device identity differs')\n        need((cls/'device').resolve(strict=True)==buses[0].resolve(strict=True),'I2C char device/adapter association differs')\n        print('HDMI_I2C_CHARDEV_PASS',bus,flush=True)\n        # Read-only framebuffer ioctl, no mode set, mmap write or console change.\n        try:\n            fd=os.open('/dev/fb0',os.O_RDONLY|os.O_NONBLOCK)\n            try:\n                v=bytearray(160);fcntl.ioctl(fd,0x4600,v,True);x,y,xv,yv,xo,yo,bpp=struct.unpack_from('7I',v)\n            finally:os.close(fd)\n            print('FRAMEBUFFER_MODE_OBSERVED',x,y,xv,yv,bpp,flush=True)\n            if (x,y,xv,bpp)==(1920,1080,1920,32) and yv>=y:print('HDMI_FRAMEBUFFER_MODE_PASS; display sink not verified',flush=True)\n        except OSError as exc:print('HDMI_FRAMEBUFFER_IOCTL_BLOCKED',exc,flush=True)\n        MON.guard()\n        for addr in ('0048','0049'):\n            if (P('/sys/bus/i2c/devices')/(bus+'-'+addr)/'driver').is_symlink():return blocked('bridge acquired by kernel driver')\n        def get(reg):\n            MON.guard();temperature();cmd=['i2cget','-y',bus,'0x48',reg]\n            try:r=subprocess.run(cmd,capture_output=True,text=True,timeout=10)\n            except subprocess.TimeoutExpired:\n                raise RuntimeError('I2C access timed out; no subsequent probe')\n            print('HDMI_I2C_READ',reg,'RC',r.returncode,r.stdout.strip(),r.stderr.strip(),flush=True);MON.guard();temperature()\n            if r.returncode!=0 or not re.fullmatch(r'0x[0-9a-fA-F]{2}',r.stdout.strip()):return None\n            return int(r.stdout.strip(),16)\n        a,b=get('0x00'),get('0x01')\n        if (a,b)!=(0x12,0xb2):return blocked('LT8912B ID not verified; no bridge programming')\n        print('HDMI_DPU_FB_BRIDGE_ID_PASS; physical output not established',flush=True)\n        hpd=get('0xc1')\n        print('HDMI_HPD_UNKNOWN' if hpd is None else 'HDMI_HPD_HIGH; visible output NOT_TESTED' if hpd&0x80 else 'HDMI_HPD_LOW; monitor/cable not connected',flush=True)"

def headless_bridge(per):
    start="    need(must(['i2cget','-y',bus,'0x48','0x00'])"
    need(per.count(start)==1,'HDMI bridge call anchor differs')
    a=per.index(start);b=per.index("\nneed(sys.argv[1:]==['peripherals']",a)
    need('HDMI_PATTERN_READY;' in per[a:b] and 'hpd=int(must(' in per[a:b],'Prior HDMI tail differs')
    bridge=BRIDGE_FUNCTION
    out=per[:a]+"    def blocked(reason):block('HDMI',reason)\n"+bridge+"\n    bridge()\n"+per[b:]
    compile(out,'reviewed HDMI/i2c-dev phase','exec');return out

def adapt(src,fin,probe,r15,life,old):
    s=src.decode();vals=r15.assignments(s,{'KO_SHA','KO_SIZE','FINITE_SOURCE','FINITE_SHA','CHECKER','PERIPHERAL'})
    need(vals['KO_SHA']==KO_SHA and vals['KO_SIZE']==7640472 and vals['FINITE_SOURCE'].encode()==fin and vals['FINITE_SHA']==sha(fin),'Candidate identity differs')
    need('PAIR_QUEUED' in vals['FINITE_SOURCE'] and r15.PLANE_GUARD in vals['FINITE_SOURCE'],'Paired/two-plane contract differs')
    # Preserve reviewed dependency loads. Run independent HDMI/network before FIMC-IS provider probe.
    anchor="    MON.guard();temperature();print('COMMAND_START',args,flush=True)"
    s=once(s,anchor,"    if args==['insmod',str(NEW_MODULE)]:\n        independent_peripherals();MON.guard();MON.capture_start=MON.last\n"+anchor)
    per=vals['PERIPHERAL'];need(per==old.adapt_peripheral(old.module(P/old.CTL,old.CTL_SHA).PERIPHERAL_TARGET),'Peripheral source differs')
    per=once(per,"WORK=P('/run/e850-step52-peripherals')","WORK=STAGE/'peripherals';WORK.mkdir()")
    # The transient framebuffer script uses its own file directory, not a fixed historical path.
    per=once(per,"p=Path('/run/e850-step52-peripherals')","p=Path(__file__).resolve().parent")
    per=peripheral_prepare(per)
    per=headless_bridge(per)
    compile(per,'peripheral stage','exec');s=once(s,'PERIPHERAL='+repr(vals['PERIPHERAL']),'PERIPHERAL='+repr(per))
    # Reject PM faults from provider registration, including automatic udev and QUERYCAP.
    anchor="        if 'sensor_ov5647_cis_stream_off: stream off' in line:self.streamoff+=1"
    s=once(s,'self.waits=0','self.waits=0; self.capture_start=None')
    s=once(s,anchor,"        if re.search("+repr(DEVFREQ_FAULT)+",line,re.I):self.latch(False,'Peripheral devfreq fault seq='+str(seq)+' '+line)\n"+anchor)
    s=once(s,anchor,"        if self.capture_start is not None and seq>self.capture_start:need(not re.search("+repr(r15.NEW_FAULT+'|'+DEVFREQ_FAULT)+",line,re.I),'R16 sensor PM/clock/queue fault seq='+str(seq)+' '+line)\n"+anchor)
    # Keep draining actual fault records while the finite process attempts cleanup.
    # Sequence loss/malformed record still raises; only detected fault policy latches.
    s=once(s,'self.capture_start=None','self.capture_start=None; self.latched=None')
    x=s.index('    def record(self,b):');y=s.index('    def drain(self):',x)
    block=s[x:y];lines=block.splitlines(keepends=True);changed=0
    for i,line in enumerate(lines):
        if any(k in line for k in ('Kernel fault seq=','R16 DMA/queue fault seq=','R16 sensor PM/clock/queue fault seq=','Excessive group process wait','Excessive group frame waiting')):
            need('need(' in line,'Fault anchor differs');lines[i]=line.replace('need(','self.latch(',1);changed+=1
    need(changed==5,'Fault policy anchors differ')
    s=s[:x]+"    def latch(self,ok,reason):\n        if not ok and self.latched is None:self.latched=reason;print('KMSG_FAULT_LATCHED',reason,flush=True)\n"+''.join(lines)+s[y:]
    s=once(s,"        need(not (int(read('/proc/sys/kernel/tainted'))", "        need(self.latched is None,'Kernel fault latched: '+str(self.latched))\n        need(not (int(read('/proc/sys/kernel/tainted'))")
    s=once(s,"        if self.fd is not None:os.close(self.fd)","        if self.fd is not None:\n            if not self.error:\n                try:self.drain()\n                except Exception as e:print('KMSG_FINAL_DRAIN_ERROR',e,flush=True)\n            os.close(self.fd)")
    a="        if p.poll() is None:\n            p.terminate()\n            try:p.wait(timeout=2)\n            except subprocess.TimeoutExpired:\n                p.kill()\n                try:p.wait(timeout=2)\n                except subprocess.TimeoutExpired:print('CHILD_STILL_BLOCKED',p.pid,flush=True)"
    b="        if p.poll() is None:\n            if args[:3]==['python3','-I',str(STAGE/'finite.py')]:p.terminate()\n            try:p.wait(timeout=12)\n            except subprocess.TimeoutExpired:print('CHILD_STILL_BLOCKED',p.pid,flush=True)"
    s=once(s,a,b)

    s=once(s,'out.mkdir();MON.guard();before=MON.streamoff;cool()', 'out.mkdir();MON.guard();actual_idle();MON.guard();before=MON.streamoff;before_seq=MON.last;cool()\n        if MON.capture_start is None:MON.capture_start=before_seq')
    s=once(s,"        print('CYCLE_LIFECYCLE_PASS',i,'CIS_OFF_COUNT',MON.streamoff,flush=True)","        verify_quiesced_after(before_seq)\n        print('CYCLE_LIFECYCLE_PASS',i,'CIS_OFF_COUNT',MON.streamoff,flush=True)")
    a="    if mode=='peripherals':\n        sys.argv=['peripherals','peripherals'];exec(compile(PERIPHERAL,'reviewed peripherals','exec'),{'__name__':'peripherals','MON':MON});MON.guard();cool()\n    else:print('PERIPHERAL_PHASE_NOT_RUN',flush=True)"
    s=once(s,a,"    need(PERIPHERAL_DONE,'Independent peripheral phase missing')")
    boundary='resource.setrlimit(resource.RLIMIT_FSIZE,(32*1024*1024,32*1024*1024))'
    s=once(s,boundary,'REQUIRED_MODULES='+repr(tuple(sorted(set(probe.DEPS)|{'fimc_is','is_cis_ov5647'})))+'\n'+r15.state_function(probe)+IDLE+PERIPH+'\nI2C_PATH='+repr(I2C_PATH)+'\nI2C_SHA='+repr(I2C_SHA)+'\n'+boundary)
    compile(s,'integrated target','exec');return s.encode()

def inputs():
    probe=load('e850-test-camera-probe-readiness.py','9fcc6e53e09e3947e10ea36ef1821056dcd2b78d1c0586b294cfdcf968ed463e');life=load('e850-test-camera-lifecycle.py',probe.LIFE_SHA);resume=load('e850-resume-camera-uboot.py',probe.RESUME_SHA);r15=load('e850-resume-camera-capture.py','303d351cc2c2581a322c5750c28d730335543c4c87a13fe5c7c635d9cd971f49');old=life.module(P/life.BASE,life.BASE_SHA);ctl=old.module(P/old.CTL,old.CTL_SHA);e=old.module(P/old.HELP,old.HELP_SHA)
    build_guard();ko,src,fin=package(checked(P/PREP,PREP_SHA));target=adapt(src,fin,probe,r15,life,old)
    life.BOOT=BOOT;after=resume.postboot(life,checked(P/resume.LIFE,resume.LIFE_SHA));verify=life.verify_result
    def verify_new(old,raw,rc,boot):
        verify(old,raw,rc,boot)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            t=z.read('runtime.log').decode(errors='replace');k=z.read('kernel.kmsg');ready=probe.readiness_records(k)
            need(ready is not None and t.splitlines().count('CAMERA_CORE_SENSOR_READY_PASS '+str(ready[0])+' '+str(ready[1]))==1,'R16 readiness evidence absent')
            need(not any(re.search(r15.NEW_FAULT+'|'+DEVFREQ_FAULT,msg,re.I) for _,_,msg in probe.records(k)),'R18 PM/devfreq fault in actual result')
            need(any('E850_QUERY_ONLY_PM_BALANCED' in msg for _,_,msg in probe.records(k)),'R18 QUERYCAP-only PM balance marker absent')
            need(sum(EXPOSURE_MARKER in msg for _,_,msg in probe.records(k))==2 and t.splitlines().count('CAMERA_EXPOSURE_OWNED_PASS')==2,'R20 exposure evidence absent')
            need(t.splitlines().count('CAMERA_POST_CYCLE_IDLE_PASS')==2 and t.splitlines().count('INDEPENDENT_PERIPHERALS_COMPLETE')==1,'Integrated phase evidence absent')
    life.verify_result=verify_new
    bind_resume_state(probe)
    return probe,life,resume,old,ctl,e,ko,target,after

# Last actual result is from a resume runner, not the original module stage.
OLD_STAGE='/run/e850-display-camera-resume-20261212-001723-08082a'
OLD_MODULE_STAGE='/run/e850-integrated-trial-20261212-000453-0cf267'
OLD_ZIP='e850-display-camera-resume-20261212-001723-08082a.zip'
OLD_SHA='9e31db8e0556031797a1b083626f854adeaf6564819f67696b9c8be0b5794ca0'
OLD_INNER='689eb6cf7ba3e699b2d727edc46d5b82222e25c414cfcacaa294b8fddec7a2e3'
OLD_KMSG='63bae49b689f5fb7f5e67ae5756dda26c0a0173496725b433946eac8d76b25ce'
OLD_LAST=1926
OLD_MF={'fimc-is.ko':[7640248,'d623419cdcc715d44a840b6e507bd8c9dd18a44ca46787b9690ba2e3f1ef518e'],'camera-run.py':[61900,'9836559bdbef256bd36b48026b2b4256930816392e5f6667b8c4b35263ae4f9f']}
OLD_ORIGINAL_TARGET=[54182,'dd87c62853d0ff3283c38a0f4e858dbb5e2a953e3fb1d6fda78b801d2463a03f']
OLD_ORIGINAL_RESULT=[36476,'60de20e76b7f09bc35bdf308b874c3ec8bb344f02600abfc207c6ba8a38527fe']
I2C_SHA='c4212671808b1ee8f86551397fe50eab4d3ae7264d9dadab84dae21defec5fe2'
I2C_PATH='kernel/drivers/i2c/i2c-dev.ko'
DISPLAY=('exynos_devfreq','exynos_pd_dbg','fb','cfbimgblt','cfbcopyarea','cfbfillrect','dpu','i2c_dev')
EXPOSURE_MARKER='E850_RAW_CIS_EXPOSURE_OWNED; framework AE not supported'
BUILD_LOG='e850-camera-exposure-build-20261212-003252-69393b.log'
BUILD_LOG_SHA='36fcc9c4d000130c0f156e0bb0e6135ee83a735b86fa22f32024a3b0007482cc'
DMA_FAULT=r'invalid exp_gain_count|already DMA enabled|RAW force stop has outstanding DMA ownership|is_group_stop.*(?:fail|timeout)|(?:csi|sensor).*tag.*(?:fail|error|-22)|is_queue_stop_streaming.*fail|driver bug.*active buffer|__vb2_queue_cancel.*WARN'
DEVFREQ_FAULT=r'(?:exynos[-_ ]devfreq|devfreq|DVFS Manager).*(?:failed to parse|failed initailize|failed to initialize|not found valid OPP|failed.*(?:data init|constraint table|freq|scaler|device added)|probe.*failed)|failed DVFS Manager data init|not found valid OPP table for sync|failed initailize freq_table|failed registration constraint table'
PERIPH_MODULES={'exynos_devfreq': {'alias': ['platform:exynos-devfreq', 'of:N*T*Csamsung,exynos-devfreq', 'of:N*T*Csamsung,exynos-devfreqC*'], 'bytes': 838592, 'depends': ['exynos_pm_qos', 'snd_soc_samsung_abox', 'cmupmucal', 'exynos_pd', 'dss', 'exynos_acpm', 'ect_parser', 'exynos_dm'], 'firmware': [], 'path': 'kernel/drivers/devfreq/exynos/exynos_devfreq.ko', 'sha256': '0afafe8ed2fb900f357f4461a3ae0ea3025c4f462da4f3ec91eeabb2db85bff0', 'softdep': 'pre: exynos_dm exynos_thermal  post: exynos-acme mali_kbase', 'vermagic': '5.10.157-debian-r3-g3b6b9ca51034-dirty SMP preempt mod_unload modversions aarch64'}, 'exynos_pd_dbg': {'alias': [], 'bytes': 303696, 'depends': [], 'firmware': [], 'path': 'kernel/drivers/soc/samsung/exynos-pd-dbg.ko', 'sha256': '6e7064b50f8ee6bd53bf12fa03b3f2001ef31177cf79b5c3692a8469083daacb', 'softdep': '', 'vermagic': '5.10.157-debian-r3-g3b6b9ca51034-dirty SMP preempt mod_unload modversions aarch64'}}

def build_guard():
    t=checked(P/BUILD_LOG,BUILD_LOG_SHA).decode();rows=re.findall(r'(?m)^\[HOST\] CAMERA_RAW_EXPOSURE_HOST_BUILD_PASS (.+)$',t)
    need(len(rows)==1 and 'BUILD_RC0 ' in t and 'HOST_ONLY_COMPLETE;' in t and 'STOP:' not in t,'R20 host log incomplete');r=json.loads(rows[0]);w=Path.home()/'soc-project/linux510-out-base/r3-camera-lifecycle-g9dbmzzy/raw-exposure-candidate'
    need(json.loads((w/'ready.json').read_text())==r and r['module']==str(w/'fimc-is.ko') and r['module_sha256']==KO_SHA and r['module_size']==7640472 and r['payload']==str(P/PREP) and r['payload_sha256']==PREP_SHA and r['objects']==112 and r['exports']==52 and r['imports']==309,'R20 ready differs')
    need(len(checked(w/'fimc-is.ko',KO_SHA))==7640472,'New compact module differs')
    prior=checked(P/'e850-camera-pm-build-20261211-235345-0df857.log','b36493cf81cdea157f692c131878e9a21000aac15ea01867aafd117279c03985').decode()
    for n,v in PERIPH_MODULES.items():
        hit=re.findall(r'(?m)^\[HOST\] PERIPHERAL_DEPENDENCY '+n+r' (.+)$',prior);need(len(hit)==1 and json.loads(hit[0])==v,'Peripheral dependency evidence differs '+n)

def bind_resume_state(probe):
    original=probe.STATE_CODE
    state=once(original,"b'/ov5647-cap.py'))","b'/ov5647-cap.py',b'/resume-run.py'))")
    state=once(state,"ident(stage/'fimc-is.ko')","ident(P("+repr(OLD_MODULE_STAGE)+")/'fimc-is.ko')")
    state=once(state,"'previous_target':ident(stage/'camera-run.py')","'previous_target':ident(stage/'resume-run.py'),'original_target':ident(P("+repr(OLD_MODULE_STAGE)+")/'camera-run.py'),'original_result':ident(P("+repr(OLD_MODULE_STAGE)+")/'result.zip')")
    for name in ('SNAP_CODE','QUICK_CODE'):
        src=getattr(probe,name);need(src.startswith(original),'Inherited preboot state prefix differs');setattr(probe,name,state+src[len(original):]);compile(getattr(probe,name),name,'exec')
    probe.STATE_CODE=state;compile(state,'preboot state','exec')

def prior_records(probe):
    with zipfile.ZipFile(io.BytesIO(checked(P/OLD_ZIP,OLD_SHA))) as z:
        need(z.testzip() is None,'Previous archive CRC');inner=z.read('target-result.zip');need(sha(inner)==OLD_INNER,'Prior result hash')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        need(z.testzip() is None,'Previous result CRC');k=z.read('kernel.kmsg');need(sha(k)==OLD_KMSG,'Prior kmsg differs');meta=json.loads(z.read('result.json'));need(meta['boot_id']==BOOT and meta['runtime_rc']==1 and set(z.namelist())==set(meta['records'])|{'result.json'},'Prior state differs')
        for n,v in meta['records'].items():b=z.read(n);need([len(b),sha(b)]==v,'Prior evidence identity '+n)
    rows=probe.records(k);need(rows[0][0]==0 and rows[-1][0]==OLD_LAST and 'invalid exp_gain_count(0)' in rows[1880][2] and 'is_sensor_runtime_suspend():0' in rows[1922][2] and 'is_ssxvc0_video_close(0):0' in rows[1926][2],'Prior R20 fault/close anchors differ');return k

def guard_old_state(st,probe):
    need(st['boot']==BOOT and st['pid1']=='systemd' and st['cpu']=='0-7' and st['taint']==12288,'Previous CPU8 boot changed or tainted')
    need(not st['active'] and not st['opened'] and not st['blocked'],'Active camera/module process or device FD; no reboot')
    need(st['previous_result']==[44169,OLD_INNER] and st['previous_ko']==OLD_MF['fimc-is.ko'] and st['previous_target']==OLD_MF['camera-run.py'] and st['original_target']==OLD_ORIGINAL_TARGET and st['original_result']==OLD_ORIGINAL_RESULT,'Prior stage identity differs')
    rows=st['module_rows'];m={r[0]:r for r in rows};need(len(rows)==len(m) and set(m)==set(probe.DEPS)|{'fimc_is','is_cis_ov5647'} and all(len(r)==5 and r[4]=='Live' for r in rows) and st['provider_sysfs'] and st['cis_sysfs'],'Previous module state differs')

def configure_old_guard(probe,life,r15):
    prior=prior_records(probe);probe.PREV_STAGE=OLD_STAGE
    final=probe.final_records
    # Keep original implementation callable: no recursive rebinding.
    def check_new(rows,last):
        final(rows,last,life)
        for seq,msg in rows:need(not re.search(r15.NEW_FAULT+'|'+DMA_FAULT+'|'+DEVFREQ_FAULT,msg,re.I),'New fault before reboot seq='+str(seq)+' '+msg)
    def old_log(raw,previous,_life):
        old=probe.records(previous);new=probe.records(raw);start=new[0][0];need(0<=start<=OLD_LAST and new[-1][0]>=OLD_LAST,'Prior STOP no longer retained')
        upto=OLD_LAST-start+1;need(new[:upto]==old[start:],'Prior exact kernel record overlap differs');check_new([[n,msg] for n,_,msg in new[upto:]],OLD_LAST);return new[-1][0],sha(new[-1][1])
    probe.guard_state=lambda st,mf:guard_old_state(st,probe)
    probe.old_log_guard=old_log
    return prior,check_new

def old_guard(m,a,d,default,saved,e,probe):
    m.state(a,default,saved,'trial-debian');q=lambda c,t=45:m.query(a,c,t)
    idle=probe.STATE_CODE+"\nprint('INTEGRATED_PREBOOT_IDLE '+json.dumps(z,sort_keys=True),flush=True)\n";cmd=e.cmd(idle,OLD_STAGE);need(len(cmd.encode())<3200,'Preboot query too long');t=q(cmd,45);rows=re.findall(r'(?m)^INTEGRATED_PREBOOT_IDLE (.+)$',t);need(len(rows)==1,'Preboot idle marker absent');guard_old_state(json.loads(rows[0]),probe)
    q('test "$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)" = suspended && test "$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage)" = 0');a.note('OLD_CPU8_PROFILE_IDENTITY_AND_IDLE_PASS')

def worker(result):
    need(os.geteuid()==0 and result.parent.resolve()==P.resolve() and result.name.startswith(PREFIX) and result.is_dir() and not result.is_symlink(),'Invalid UART worker')
    probe,life,resume,old,ctl,e,ko,target,after=inputs();m,_,kit,d,o,s,snapshot,_=ctl.host();a,b,default,x,saved=m.helpers();a.host_guard();ctl.uart_guard(a,as_root=True)
    with (result/'integrated-uart.log').open('xb') as a.LOG:
        old_guard(m,a,d,default,saved,e,probe);ctl.samples(m,a,d)
        r15=load('e850-resume-camera-capture.py','303d351cc2c2581a322c5750c28d730335543c4c87a13fe5c7c635d9cd971f49');previous,check_new=configure_old_guard(probe,life,r15);q=lambda c,t=45:m.query(a,c,t)
        st,(last,tail_sha)=probe.collect(e,q,result,OLD_MF,previous,life);a.note('OLD_FAILED_BOOT_RECOVERY_GUARD_PASS last_seq='+str(last))
        t=q(e.cmd(probe.QUICK_CODE,OLD_STAGE,last,tail_sha),45);rows=re.findall(r'(?m)^PREBOOT_STATE (.+)$',t);fresh=re.findall(r'(?m)^PREBOOT_NEW_RECORDS (.+)$',t);need(len(rows)==len(fresh)==1,'Final preboot state missing');guard_old_state(json.loads(rows[0]),probe);check_new(json.loads(fresh[0]),last)
        q('test "$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)" = suspended && test "$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage)" = 0')
        fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);prev=termios.tcgetattr(fd)
        try:
            fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
            b.reboot_code=lambda helper:ctl.reboot_code(m,helper,default,saved,'trial-debian');b.wait_reboot(a,fd)
            m.uart_gate(a,fd,saved);probe.fresh_boot(m,a,fd,saved,resume)
        finally:
            prev[2]&=~termios.HUPCL
            try:termios.tcsetattr(fd,termios.TCSANOW,prev);fcntl.ioctl(fd,termios.TIOCNXCL)
            finally:os.close(fd)
        m.state(a,default,saved,'trial-debian');a.note('UART_INTEGRATED_CPU8_PASS')

def uart_preflight(ctl,a):
    # Authenticate before the inherited guard runs sudo -n test/fuser.
    need(os.geteuid()!=0,'UART preflight requires ordinary WSL user')
    need(Path(a.PORT).is_char_device(),'UART character device absent: '+str(a.PORT))
    auth=subprocess.run(['sudo','-v'])
    need(auth.returncode==0,'sudo authentication failed rc='+str(auth.returncode))
    for args,label in ((['sudo','-n','true'],'sudo authentication'),(['sudo','-n','test','-c',str(a.PORT)],'privileged UART character-device check')):
        r=subprocess.run(args,capture_output=True,text=True)
        a.note(label+' rc='+str(r.returncode)+' '+(r.stderr.strip() or r.stdout.strip()))
        need(r.returncode==0,label+' failed; see diagnostic above')
    ctl.uart_guard(a)
    a.note('UART_IDENTITY_AND_ACCESS_PASS')

def session(result,log):
    probe,life,resume,old,ctl,e,ko,target,after=inputs();m,_,kit,d,o,s,snapshot,_=ctl.host();a,b,default,x,saved=m.helpers();a.LOG=log;q=lambda c,t=45:m.query(a,c,t);expected=default.PREFIX+m.trial_args(saved,'boot');need(m.trial_args(saved,'boot')==resume.ARGS,'Boot args differ')
    a.host_guard();uart_preflight(ctl,a);old_guard(m,a,d,default,saved,e,probe);ctl.samples(m,a,d)
    need(m.installed(a,kit['full'],sha(json.dumps(kit['delta'],sort_keys=True).encode())),'Installed thermal kit differs')
    bundle=P/(result.name+'-payload.tar.gz');mf=old.make_bundle(bundle,{'fimc-is.ko':ko,'camera-run.py':target});stage='/run/'+result.name
    pre=m.load('e850-r2-install.py');orig=(pre.TARGET,pre.REL,pre.OLD)
    try:
        pre.TARGET=old.receiver(pre,stage,expected,'00000000-0000-0000-0000-000000000000',mf);pre.REL=old.REL;pre.OLD=old.REL
        template=checked(P/'e850-install-bootfiles.ps1',pre.TEMPLATE_SHA).decode('utf-8-sig');ps=pre.ps_script(template,bundle,sum(v[0] for v in mf.values()));need(ps.count('R2_INSTALL_PASS: new Image, initramfs and 144 matching modules verified; old boot files retained; no reboot/saveenv')==1,'Receiver marker differs')
        cmd='python3 -I '+stage+'/camera-run.py '+shlex.quote(expected)+' '+'0'*36+' peripherals > '+stage+'/runtime.log 2>&1; r=$?; echo CAMERA_RUNTIME_RC=$r; '+e.cmd(life.PACK,stage)+' "$r"';need(len(cmd.encode())<3200,'Runtime command too long');compile(life.PACK,'packer','exec')
    finally:pre.TARGET,pre.REL,pre.OLD=orig
    need(len(e.cmd(probe.SNAP_CODE,OLD_STAGE,'/run/'+result.name+'-preboot.zip').encode())<3500 and len(e.cmd(probe.QUICK_CODE,OLD_STAGE,OLD_LAST,'0'*64).encode())<3500,'Preboot transport command too long')
    a.note('INTEGRATED_PREBOOT_PACKAGE_PASS '+sha(bundle.read_bytes())+' '+json.dumps(mf))
    m.approve('Approve one orderly volatile CPU8 reboot, hash-verified devfreq/pd_dbg, DPU/fb/i2c-dev and non-force read-only bridge checks, bounded existing network checks and temporary R20 OV5647 probe/two finite capture cycles. Confirm cooling, OV5647 connected and bright recognizable scene, independent FTDI recovery available, Minicom closed. No cable/USB role change, saveenv, persistent install or force reset.','RUN-INTEGRATED')
    uart_preflight(ctl,a);m.child(['sudo','-n','env','HOME='+str(Path.home()),'python3','-I',Path(__file__).resolve(),'--uart',result],log)
    after(old,result,log,e,ctl,m,kit,d,o,s,snapshot,a,default,saved,q,expected,bundle,mf,stage,True)

def main():
    args=sys.argv[1:]
    if len(args)==2 and args[0]=='--uart':worker(Path(args[1]));return 0
    need(os.geteuid()!=0 and args==['--run'],'Ordinary WSL user --run only');result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve state, no retry/reset/unload/saveenv';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.suffix in ('.log','.zip') and p.is_file():z.write(p,p.name)
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);sys.exit(1)

#!/usr/bin/env python3
"""Resume R18 on the actual DPU-ready boot. No reboot, build, or module retransmission."""
import ast, hashlib, io, json, os, re, shlex, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PREFIX='e850-display-camera-resume-'
PRIOR='e850-integrated-trial-20261212-000453-0cf267'
BOOT='6499ebed-5209-4318-83a4-b551e1cb0035'
STAGE='/run/'+PRIOR
ZIP_SHA='03263d1ea44cd99a5e18c4389757ccb639e1be42fd74f0ac01e1a719c4df81f1'
INNER_SHA='60de20e76b7f09bc35bdf308b874c3ec8bb344f02600abfc207c6ba8a38527fe'
KMSG_SHA='d2256e2c6685a34adf5113ac75c6c8e20bc81510fe08f25d7dae80ed9778cf86'
RUN_SHA='dd87c62853d0ff3283c38a0f4e858dbb5e2a953e3fb1d6fda78b801d2463a03f'
KO_SHA='d623419cdcc715d44a840b6e507bd8c9dd18a44ca46787b9690ba2e3f1ef518e'
PM_SHA='0d6e43c5bd25437ea6c25f609396751006ff91fc9da5a0f3bf84977a83f5bfaf'
I2C_SHA='c4212671808b1ee8f86551397fe50eab4d3ae7264d9dadab84dae21defec5fe2'
I2C_PATH='kernel/drivers/i2c/i2c-dev.ko'
DISPLAY=('exynos_devfreq','exynos_pd_dbg','fb','cfbimgblt','cfbcopyarea','cfbfillrect','dpu')
DOMAINS=('17000010.devfreq_mif','17000020.devfreq_int','17000030.devfreq_disp','17000040.devfreq_cam','17000050.devfreq_aud')
def need(v,s):
    if not v:raise RuntimeError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<64*1024*1024,'Missing/invalid '+str(p));b=p.read_bytes();need(sha(b)==h,'Hash differs '+str(p));return b
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+repr(a[:100]));return s.replace(a,b,1)
def load(p,h):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m

def prior(raw,probe):
    need(sha(raw)==ZIP_SHA,'Prior archive identity')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'Prior ZIP CRC');inner=z.read('target-result.zip');need(sha(inner)==INNER_SHA,'Prior result identity')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        need(z.testzip() is None,'Prior inner CRC');r=json.loads(z.read('result.json'));need(r['boot_id']==BOOT and r['runtime_rc']==1 and set(r['records'])=={'runtime.log','kernel.kmsg'},'Prior result metadata differs')
        for n,v in r['records'].items():b=z.read(n);need([len(b),sha(b)]==v,'Prior record hash '+n)
        k=z.read('kernel.kmsg');t=z.read('runtime.log').decode()
    need(sha(k)==KMSG_SHA and len(k)==127793,'Prior log identity');rows=probe.records(k)
    need(rows[0][0]==0 and rows[-1][0]==1609 and probe.readiness_records(k) is None,'Prior log range/readiness differs')
    need(all('HDMI_DEPENDENCY_LOADED '+n in t.splitlines() for n in DISPLAY[:2]) and all('HDMI_MODULE_LOADED '+n in t.splitlines() for n in DISPLAY[2:]),'Prior display module evidence differs')
    need("STOP: Command failed: i2cget rc=1 Error: Could not open file `/dev/i2c-1' or `/dev/i2c/1': No such file or directory" in t.splitlines(),'Prior missing-device STOP differs')
    need('OV5647 chip ID 0x5647' not in k.decode() and 'CYCLE_LIFECYCLE_PASS' not in t,'Unexpected prior camera operation');return k

# Target helpers are appended ahead of the original entrypoint. The original
# MON record/guard, provider and finite capture paths remain intact.
RESUME_LOG=r'''
def split_records(raw):
    ms=list(re.finditer(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',raw));need(ms and ms[0].start()==0,'Malformed archived kmsg')
    rows=[(int(m[1]),raw[m.start():ms[i+1].start() if i+1<len(ms) else len(raw)]) for i,m in enumerate(ms)]
    need(all(seq==i for i,(seq,_) in enumerate(rows)),'Archived kmsg discontinuity');return rows

def replay_overlap(mon,raw):
    # Seed the original monitor with exact archived seq0..1609. Require the
    # actual non-cleared ring to overlap through the last archived record.
    rows=split_records(raw);need(len(rows)==1610 and hashlib.sha256(raw).hexdigest()==PREVIOUS_KMSG,'Archived kmsg identity differs')
    for _,b in rows:mon.record(b)
    seen=False;previous=None;end=time.monotonic()+10
    while True:
        need(time.monotonic()<end,'Live log overlap timed out')
        try:b=os.read(mon.fd,65536)
        except BlockingIOError:break
        head,sep,_=b.partition(b';');parts=head.split(b',');need(sep and len(parts)>=4 and parts[1].isdigit(),'Malformed live kmsg')
        seq=int(parts[1]);need(previous is None or seq==previous+1,'Live kmsg gap/duplicate');previous=seq
        if seq<=1609:
            need(rows[seq][1]==b,'Archived/live kmsg overlap differs seq='+str(seq))
            if seq==1609:seen=True
        else:
            need(seen,'Old STOP endpoint not retained in live ring');mon.record(b)
    need(seen,'Old STOP endpoint absent; no unsafe continuation')
    print('SAME_BOOT_KMSG_OVERLAP_PASS',mon.last,flush=True)

def resume_state():
    need(STAGE.parent==P('/run') and read('/proc/sys/kernel/random/boot_id')==SAME_BOOT,'Board boot changed')
    checked(PREVIOUS_STAGE/'result.zip',PREVIOUS_INNER)
    checked(PREVIOUS_STAGE/'camera-run.py',PREVIOUS_RUN)
    checked(PREVIOUS_STAGE/'kernel.kmsg',PREVIOUS_KMSG)
    st=observed_state(str(PREVIOUS_STAGE));rows=st['module_rows'];mods={r[0]:r for r in rows}
    need(st['boot']==SAME_BOOT and st['pid1']=='systemd' and st['cpu']=='0-7' and st['taint']==12288,'Previous boot state differs')
    need(st['previous_result']==[36476,PREVIOUS_INNER] and st['previous_target']==[54182,PREVIOUS_RUN] and st['previous_ko']==[7640248,KO_SHA],'Previous stage identities differ')
    need(not st['active'] and not st['opened'] and not st['blocked'] and not st['provider_sysfs'] and not st['cis_sysfs'],'Unexpected camera task or provider already present')
    need(len(rows)==len(mods) and set(mods)==set(REQUIRED_MODULES)-{'fimc_is','is_cis_ov5647'} and all(r[4]=='Live' for r in rows),'Previously loaded camera dependencies differ')
    live={x.split()[0]:x.split()[4] for x in read('/proc/modules').splitlines()}
    need(all(live.get(n)=='Live' for n in DISPLAY),'Previously loaded display dependencies differ')
    need(set(x.name for x in P('/sys/class/devfreq').iterdir())==set(DOMAINS),'Devfreq domains differ')
    need(P('/dev/fb0').is_char_device() and P('/sys/bus/platform/devices/13060000.decon_f/driver').is_symlink() and P('/sys/bus/platform/devices/13070000.dsim/driver').is_symlink(),'Display no longer registered')
    print('SAME_BOOT_DEPENDENCIES_AND_IDLE_PASS',json.dumps(st,sort_keys=True),flush=True)
'''
HDMI=r'''
def independent_peripherals():
    global PERIPHERAL_DONE
    need(not PERIPHERAL_DONE,'Duplicate peripheral phase')
    MON.guard();cool();resume_state();MON.guard()
    # Already completed DPU/dependency activation and network inventory are
    # retained. Only the previously missing userspace I2C access is attempted.
    def blocked(reason):print('HDMI_BRIDGE_BLOCKED',reason,flush=True)
    def bridge():
        import shutil,stat,fcntl,struct
        buses=[p for p in P('/sys/bus/i2c/devices').glob('i2c-*') if (p/'of_node').is_symlink() and (p/'of_node').resolve().name=='i2c@13840000']
        if len(buses)!=1:return blocked('I2C1 DT adapter not unique')
        bus=buses[0].name.removeprefix('i2c-');need(bus.isdigit(),'Invalid adapter name')
        for addr in ('0048','0049'):
            if (P('/sys/bus/i2c/devices')/(bus+'-'+addr)/'driver').is_symlink():return blocked('bridge address kernel-owned; no forced access')
        # Only the exact prebuilt, dependency-free I2C character driver.
        if not shutil.which('i2cget'):return blocked('i2cget unavailable')
        module=P('/lib/modules')/REL/I2C_PATH
        if not P('/sys/module/i2c_dev').exists():
            if not module.is_file() or module.is_symlink() or module.stat().st_size!=372864 or digest(module)!=I2C_SHA:return blocked('i2c-dev module missing or identity differs')
            need(guarded_cmd(['insmod',str(module)],30)==0,'i2c-dev load failed; preserve state')
        MON.guard();need(P('/sys/module/i2c_dev').is_dir(),'i2c_dev not registered')
        node=P('/dev/i2c-'+bus);cls=P('/sys/class/i2c-dev/i2c-'+bus)
        for _ in range(10):
            if node.is_char_device() and (cls/'dev').is_file():break
            time.sleep(.2)
        if not node.is_char_device() or not (cls/'dev').is_file():return blocked('i2c-dev loaded but character node unavailable')
        st=node.stat();need(stat.S_ISCHR(st.st_mode) and read(cls/'dev')==str(os.major(st.st_rdev))+':'+str(os.minor(st.st_rdev)) and os.major(st.st_rdev)==89 and os.minor(st.st_rdev)==int(bus),'I2C char device identity differs')
        need((cls/'device').resolve(strict=True)==buses[0].resolve(strict=True),'I2C char device/adapter association differs')
        print('HDMI_I2C_CHARDEV_PASS',bus,flush=True)
        # Read-only framebuffer ioctl, no mode set, mmap write or console change.
        try:
            fd=os.open('/dev/fb0',os.O_RDONLY|os.O_NONBLOCK)
            try:
                v=bytearray(160);fcntl.ioctl(fd,0x4600,v,True);x,y,xv,yv,xo,yo,bpp=struct.unpack_from('7I',v)
            finally:os.close(fd)
            print('FRAMEBUFFER_MODE_OBSERVED',x,y,xv,yv,bpp,flush=True)
            if (x,y,xv,bpp)==(1920,1080,1920,32) and yv>=y:print('HDMI_FRAMEBUFFER_MODE_PASS; display sink not verified',flush=True)
        except OSError as exc:print('HDMI_FRAMEBUFFER_IOCTL_BLOCKED',exc,flush=True)
        MON.guard()
        for addr in ('0048','0049'):
            if (P('/sys/bus/i2c/devices')/(bus+'-'+addr)/'driver').is_symlink():return blocked('bridge acquired by kernel driver')
        def get(reg):
            MON.guard();temperature();cmd=['i2cget','-y',bus,'0x48',reg]
            try:r=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            except subprocess.TimeoutExpired:
                raise RuntimeError('I2C access timed out; no subsequent probe')
            print('HDMI_I2C_READ',reg,'RC',r.returncode,r.stdout.strip(),r.stderr.strip(),flush=True);MON.guard();temperature()
            if r.returncode!=0 or not re.fullmatch(r'0x[0-9a-fA-F]{2}',r.stdout.strip()):return None
            return int(r.stdout.strip(),16)
        a,b=get('0x00'),get('0x01')
        if (a,b)!=(0x12,0xb2):return blocked('LT8912B ID not verified; no bridge programming')
        print('HDMI_DPU_FB_BRIDGE_ID_PASS; physical output not established',flush=True)
        hpd=get('0xc1')
        print('HDMI_HPD_UNKNOWN' if hpd is None else 'HDMI_HPD_HIGH; visible output NOT_TESTED' if hpd&0x80 else 'HDMI_HPD_LOW; monitor/cable not connected',flush=True)
    bridge();MON.guard();cool();PERIPHERAL_DONE=True
    print('INDEPENDENT_PERIPHERALS_COMPLETE',flush=True)
'''

def adapt(raw,exact=True):
    if exact:need(len(raw)==54182 and sha(raw)==RUN_SHA,'Exact previous target differs')
    s=raw.decode();s=once(s,"NEW_MODULE=STAGE/'fimc-is.ko'","NEW_MODULE=P("+repr(STAGE)+")/'fimc-is.ko'")
    # Existing monitor starts with empty file and opens non-clearing /dev/kmsg.
    s=once(s,"os.lseek(self.fd,0,os.SEEK_SET);self.drain()","os.lseek(self.fd,0,os.SEEK_SET);replay_overlap(self,(PREVIOUS_STAGE/'kernel.kmsg').read_bytes())")
    a=s.index('def independent_peripherals():');b=s.index('resource.setrlimit(resource.RLIMIT_FSIZE',a)
    need(s[a:b].count('INDEPENDENT_PERIPHERALS_COMPLETE')==1 and not s[a:b].splitlines()[-1].strip(),'Peripheral entrypoint differs')
    const={'PREVIOUS_STAGE':STAGE,'PREVIOUS_INNER':INNER_SHA,'PREVIOUS_RUN':RUN_SHA,'PREVIOUS_KMSG':KMSG_SHA,'SAME_BOOT':BOOT,'I2C_SHA':I2C_SHA,'I2C_PATH':I2C_PATH,'DISPLAY':DISPLAY,'DOMAINS':DOMAINS}
    s=s[:a]+''.join(k+'='+repr(v)+'\n' for k,v in const.items())+'PREVIOUS_STAGE=P(PREVIOUS_STAGE)\n'+RESUME_LOG+HDMI+'\n'+s[b:]
    s=once(s,"MON.start();cool();print('KMSG_CONTINUOUS_MONITOR_STARTED',MON.last,flush=True)","MON.start();MON.guard();resume_state();MON.guard();cool();print('KMSG_CONTINUOUS_MONITOR_STARTED',MON.last,flush=True)")
    compile(s,'same-boot R18 target','exec');return s.encode()

def session(result,log):
    pm=load(P/'e850-integrated-pm-trial.py',PM_SHA);probe,life,resume,old,ctl,e,ko,target,after=pm.inputs()
    prior(checked(P/(PRIOR+'.zip'),ZIP_SHA),probe);target=adapt(target)
    r15=pm.load('e850-resume-camera-capture.py','303d351cc2c2581a322c5750c28d730335543c4c87a13fe5c7c635d9cd971f49')
    m,_,kit,d,o,s,snapshot,_=ctl.host();a,b,default,x,saved=m.helpers();a.LOG=log;q=lambda c,t=45:m.query(a,c,t);expected=default.PREFIX+m.trial_args(saved,'boot')
    a.host_guard();pm.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');need(d.has(q('cat /proc/sys/kernel/random/boot_id'),BOOT),'Boot changed; no resume');ctl.samples(m,a,d)
    stage='/run/'+result.name
    cmd='python3 -I '+stage+'/resume-run.py '+shlex.quote(expected)+' '+BOOT+' peripherals > '+stage+'/runtime.log 2>&1; r=$?; echo CAMERA_RUNTIME_RC=$r; grep -E "^(STOP:|HDMI_|FRAMEBUFFER_|CYCLE_LIFECYCLE_PASS|TWO_FINITE_LIFECYCLE_CYCLES_PASS|KMSG_SEQUENCE_PASS)" '+stage+'/runtime.log || true; '+e.cmd(life.PACK,stage)+' "$r"'
    need(len(cmd.encode())<3500,'Runtime command too long');compile(life.PACK,'packer','exec');compile(r15.APPEND,'append','exec');compile(r15.UNPACK,'unpack','exec')
    m.approve('Confirm OV5647 connected, bright scene, adequate cooling and independent FTDI recovery; no competing application, Minicom closed. Approve same-boot hash-verified i2c-dev load, non-force bridge ID/HPD reads and R18 camera probe/capture. No reboot, DPU reload, bridge programming, persistent install or USB role change.','RUN-RESUME')
    r15.stage_runner(e,q,stage,target);a.note('SAME_BOOT_SCRIPT_TRANSFER_PASS '+sha(target))
    t=q(cmd,900);rc=re.findall(r'(?m)^CAMERA_RUNTIME_RC=(\d+)\s*$',t);zid=re.findall(r'(?m)^E850_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',t);need(len(rc)==len(zid)==1,'Missing target result identity')
    size,hv=int(zid[0][0]),zid[0][1];need(0<size<=life.MAX_RESULT,'Evidence exceeds bound; retained at '+stage);path=result/'target-result.zip'
    with path.open('xb') as f:
        for off in range(0,size,e.CHUNK):n=min(e.CHUNK,size-off);f.write(e.chunk(q(e.cmd(e.GET,stage+'/result.zip',off,n),120),off,n))
    raw=path.read_bytes();need(sha(raw)==hv,'Result archive SHA mismatch');life.verify_result(old,raw,int(rc[0]),BOOT)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(sha(z.read('kernel.kmsg')[:127793])==KMSG_SHA,'Archived prefix changed');t=z.read('runtime.log').decode();need('SAME_BOOT_KMSG_OVERLAP_PASS' in t and t.count('SAME_BOOT_DEPENDENCIES_AND_IDLE_PASS')==2,'Resume guard evidence missing')
    m.state(a,default,saved,'trial-debian');need(d.has(q('cat /proc/sys/kernel/random/boot_id'),BOOT),'Boot changed after evidence');ctl.samples(m,a,d);ctl.faults(m,a,d)
    a.note('SAME_BOOT_CAMERA_FUNCTIONAL_EVIDENCE_COMPLETE; physical HDMI and scene review pending')

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run only');result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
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

#!/usr/bin/env python3
"""Prepare a future staged-OV startup/capture payload. HOST ONLY; no target I/O.
The volatile boot/transport/restore controller is separate and not implemented here.
Never run the generated target while independent recovery is unavailable.
"""
import ast, hashlib, io, json, os, re, sys, tempfile, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
STAGE_ZIP='e850-stage-ov-trial-20261212-200227-c6eecf.zip'
STAGE_SHA='fafe8858b8f61f5de82f3a6f2d20506a9b1350f0abf4d787b5e7706357badc0d'
RELEASE='e850-release-inputs-20261212-174617-qnmawk55.zip'
RELEASE_SHA='64e9d42c05d612e4b7919615b500646d17bd30deabc92557a896c147e5ec79b4'
OLD='e850-integrated-exposure-trial.py'
OLD_SHA='c560c2b79d193feb524eb824554ecca20c0d9d4b5ee5207fcc20b8d2f02baee9'
OLD_BOOT='a14592ab-421e-426a-8aa9-3a5a73070e1f'
OPTDIR='/opt/e850-residual-trial/ov5647'
DTB='/boot/e850-residual-trial/ov5647.dtb'
KMSG_SHA='310cb19e3266bcfec9b422aa0e4e76f6a5d3a1a78c99f16ac87253fcdcc1ee8e'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(b):return [len(b),sha(b)]
def checked(p,h,cap=64*1024*1024):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b

def records(raw):
    ms=list(re.finditer(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',raw));need(ms and ms[0].start()==0 and raw.endswith(b'\n'),'Malformed log')
    out=[(int(m[1]),raw[m.start():ms[i+1].start() if i+1<len(ms) else len(raw)]) for i,m in enumerate(ms)]
    need([n for n,_ in out]==list(range(len(out))),'Log sequence gap');return out

def staged(raw,release):
    need(sha(raw)==STAGE_SHA and sha(release)==RELEASE_SHA,'Input archive identity differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and len(z.namelist())==5 and set(z.namelist())=={'check-kernel.kmsg','install-kernel.kmsg','session.log','staged-manifest.json','transfer.log'},'Staging inventory/CRC')
        m=json.loads(z.read('staged-manifest.json'));s=z.read('session.log').decode();k=z.read('install-kernel.kmsg');old=z.read('check-kernel.kmsg')
    need('OV_STAGE_HOST_VERIFIED' in s and 'OV_SIDE_BY_SIDE_STAGED_NOT_ACTIVATED' in s and 'STOP:' not in s,'Staging success absent')
    need(sha(k)==KMSG_SHA and len(records(k))==1858 and k.startswith(old),'Staging kernel prefix differs')
    with zipfile.ZipFile(io.BytesIO(release)) as z:
        need(z.testzip() is None,'Release ZIP CRC');pref='trial-profiles/';a=json.loads(z.read(pref+'manifest.json'));base='profiles/ov5647/'
        files={n:z.read(pref+base+n) for n in ('startup.py','startup-plan.json','boot-profile.json')};unit=z.read(pref+'candidate-unit/e850-residual-trial.service')
    expected={OPTDIR+'/'+n:a['files'][base+n] for n in ('startup.py','startup-plan.json','boot-profile.json','fimc-is.ko','snapshot.ko')}
    expected[OPTDIR+'/e850-residual-trial.service']=a['files']['candidate-unit/e850-residual-trial.service'];expected[DTB]=a['files'][base+'camera.dtb']
    need(m==expected and all(ident(b)==m[OPTDIR+'/'+n] for n,b in files.items()) and ident(unit)==m[OPTDIR+'/e850-residual-trial.service'],'Staged/text identity differs')
    prof=json.loads(files['boot-profile.json']);plan=json.loads(files['startup-plan.json']);need(prof['kind']=='VOLATILE_TRIAL_NOT_AUTHORIZED' and prof['sensor']=='ov5647' and prof['linux_args']==plan['bootargs'] and plan['release']==REL,'Wrong trial profile')
    args=prof['linux_args'].split();need(args.count('systemd.mask=e850-platform.service')==args.count('e850.residual_trial=ov5647')==args.count('maxcpus=8')==1,'Wrong selectors')
    need(len(plan['modules'])==21 and len({v['name'] for v in plan['modules']})==21,'Module plan differs')
    mods={v['name']:v for v in plan['modules']};need('is_cis_ov5647' in mods and 'is_cis_s5krc1s' not in mods and mods['fimc_is']['local'] is True and mods['fimc_is']['path']=='fimc-is.ko' and [mods['fimc_is']['bytes'],mods['fimc_is']['sha256']]==m[OPTDIR+'/fimc-is.ko'],'Wrong provider')
    need([v['target_path'] for v in prof['boot_files']]==['/boot/Image-r3',DTB,'/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz'] and [prof['boot_files'][1]['bytes'],prof['boot_files'][1]['sha256']]==m[DTB],'Boot file contract')
    compile(files['startup.py'],'actual staged startup','exec');return m,prof,plan

TARGET=r"""
import hashlib,json,os,re,stat,subprocess,sys,time,types,zipfile
from pathlib import Path as P

def need(v,s):
    if not v:raise RuntimeError(s)
def ident(b):return [len(b),hashlib.sha256(b).hexdigest()]
def read(p):return P(p).read_text().strip()
def identity(p,v):
    p=P(p);need(p.is_file() and p.resolve(strict=True)==p and not p.is_symlink() and p.stat().st_size==v[0] and ident(p.read_bytes())==v,'Identity differs '+str(p))
def split(raw):
    ms=list(re.finditer(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',raw));need(ms and ms[0].start()==0 and raw.endswith(b'\n'),'Malformed startup log');out=[raw[m.start():ms[i+1].start() if i+1<len(ms) else len(raw)] for i,m in enumerate(ms)];need([int(m[1]) for m in ms]==list(range(len(ms))),'Startup log gap');return out

def idle(s):
    s.state(False);s.trial_preflight();need(all(s.live(v['name']) for v in s.PLAN['modules']) and s.live('e850_tmu_init_read'),'Module state differs')
    rows={l.split()[0]:l.split()[4] for l in read('/proc/modules').splitlines()};need(all(rows.get(v['name'])=='Live' for v in s.PLAN['modules']),'Module not Live')
    dev=P('/sys/bus/platform/devices/14410000.is_sensor1');cis=P('/sys/bus/i2c/devices/7-0036')
    need((dev/'driver/module').resolve(strict=True).name=='fimc_is' and (cis/'driver/module').resolve(strict=True).name=='is_cis_ov5647' and read(dev/'power/runtime_status')=='suspended' and read(dev/'power/runtime_usage')=='0','Camera not idle/bound')
    for p in P('/proc').iterdir():
        if not p.name.isdigit() or int(p.name)==os.getpid():continue
        try:
            need(read(p/'comm') not in ('insmod','modprobe','rmmod'),'Competing module process')
            for f in (p/'fd').iterdir():
                try:d=os.readlink(f)
                except FileNotFoundError:continue
                need(not re.match(r'/dev/(video\d+|media\d+|dma_heap/|mali\d+|fb\d+)',d),'Competing device FD '+d)
        except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue

class Monitor:
    def __init__(self,s,stage):
        self.s=s;self.old=split(P('/run/e850-residual-ov-startup.kmsg').read_bytes());self.last=len(self.old)-1;self.live=None;self.overlap=False;self.fault=None;self.messages=[];self.raw=(stage/'kernel.kmsg').open('xb');self.raw.write(b''.join(self.old));self.raw.flush();self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);os.lseek(self.fd,0,os.SEEK_SET)
        self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT,re.I)
        for b in self.old:self.inspect(b)
    def inspect(self,b):
        msg=b.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace');self.messages.append(msg)
        if self.pattern.search(msg) and not self.s.BENIGN.search(msg) and self.fault is None:self.fault=msg;print('KMSG_FAULT_LATCHED',msg,flush=True)
    def drain(self):
        end=time.monotonic()+4
        while True:
            need(time.monotonic()<end,'Kmsg drain timeout')
            try:b=os.read(self.fd,65536)
            except BlockingIOError:break
            m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;',b);need(m and b.endswith(b'\n'),'Malformed live log');n=int(m[1]);need(self.live is None or n==self.live+1,'Kmsg sequence gap');self.live=n
            if n<len(self.old):need(b==self.old[n],'Startup overlap differs');self.overlap=self.overlap or n==len(self.old)-1
            else:
                need(self.overlap and n==self.last+1,'Startup endpoint absent or gap');self.raw.write(b);self.raw.flush();need(self.raw.tell()<8*1024*1024,'Log bound');self.last=n;self.inspect(b)
        need(self.overlap and read('/proc/sys/kernel/random/boot_id')==self.s.BOOT and int(read('/proc/sys/kernel/tainted'))==12288,'Boot/taint/log changed');self.s.temps()
    def guard(self):self.drain();need(self.fault is None,'Kernel fault latched '+str(self.fault))
    def close(self):os.close(self.fd);self.raw.close()

QUERY='''import os,sys,fcntl,struct\nfor name in sys.argv[1:]:\n fd=os.open(name,os.O_RDONLY|os.O_NONBLOCK)\n try:\n  b=bytearray(104);fcntl.ioctl(fd,0x80685600,b,True)\n  caps,dev=struct.unpack_from('<II',b,84)\n  if not dev or (dev&0x80000000) or not (caps&0x80000000) or (caps&dev)!=dev:raise RuntimeError('QUERYCAP contract '+name)\n  print('QUERYCAP',name,'capabilities='+hex(caps),'device_caps='+hex(dev),flush=True)\n finally:os.close(fd)\n'''

def command(args,mon,timeout,finite=False):
    mon.guard();p=subprocess.Popen(args);end=time.monotonic()+timeout
    try:
        while p.poll() is None:
            mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid));time.sleep(.1)
        mon.guard();need(p.returncode==0,'Child RC '+str(p.returncode))
    except BaseException:
        # Only the proven finite app has SIGTERM cleanup. Never SIGKILL or
        # terminate a kernel-probe child; retain PID and STOP on a hang.
        if p.poll() is None and finite:p.terminate()
        if p.poll() is None:
            deadline=time.monotonic()+12
            while p.poll() is None and time.monotonic()<deadline:
                try:mon.drain()
                except Exception:break
                time.sleep(.1)
            if p.poll() is None:print('CHILD_STILL_BLOCKED',p.pid,flush=True)
        raise

def main():
    # This payload is NOT the boot controller. A future reviewed host controller
    # must establish actual independent recovery and approval before using it.
    need(len(sys.argv)==3 and sys.argv[1]=='--approved-fresh-trial','Future explicit fresh trial only')
    boot=read('/proc/sys/kernel/random/boot_id');need(boot==sys.argv[2] and boot!=OLD_BOOT and read('/proc/cmdline')==EXPECTED,'Not fresh volatile OV trial')
    stage=P(__file__).resolve().parent;need(stage.parent==P('/run') and stage.resolve(strict=True)==stage and any(x[:3]==['tmpfs','/run','tmpfs'] for x in map(str.split,open('/proc/mounts'))),'Not private /run stage')
    for n,v in MANIFEST.items():identity(n,v)
    root=P(OPTDIR);need(read(root/'authorized')=='E850-APPROVED-RESIDUAL-OV-TRIAL' and not (root/'authorized').is_symlink(),'Explicit future startup approval absent')
    s=types.ModuleType('verified_startup');s.__file__=str(root/'startup.py');exec(compile((root/'startup.py').read_bytes(),s.__file__,'exec'),s.__dict__)
    need(s.BOOT==boot and s.PLAN['bootargs']==EXPECTED,'Startup binding differs')
    finite=stage/'finite.py';need(ident(FINITE)==FINITE_ID,'Finite source differs')
    with finite.open('xb') as f:f.write(FINITE)
    # Reuse the exact staged startup; it checks absence, DT, module identity,
    # dependencies, temperature, approval, and records all insmod results.
    sys.argv=[s.__file__,'--activate'];s.main();idle(s)
    mon=Monitor(s,stage)
    try:
        mon.guard();command(['udevadm','settle','--timeout=20'],mon,25);command(['python3','-I','-c',QUERY,'/dev/video102','/dev/video214'],mon,20);idle(s);mon.guard();print('CAMERA_QUERYCAP_SENSOR_VC0_PASS',flush=True)
        for i in range(2):
            idle(s);mon.guard();before=len(mon.messages);out=stage/('cycle'+str(i));out.mkdir();command(['python3','-I',str(finite),str(out)],mon,45,True);idle(s);mon.guard();lines=mon.messages[before:];meta=json.loads(read(out/'cycle.json'))
            need(meta['rc']==0 and not meta['errors'] and meta['leader_indices']==meta['vc_indices']==list(range(4)) and len(meta['frames'])==4 and len({f['pixel_sha256'] for f in meta['frames']})==4,'Cycle metadata differs')
            need(sum('E850_RAW_CIS_EXPOSURE_OWNED; framework AE not supported' in x for x in lines)==1 and sum('sensor_ov5647_cis_stream_off: stream off' in x for x in lines)==1 and any('OV5647 chip ID 0x5647' in x for x in lines),'Chip/exposure/stream-off evidence differs')
            need(all(any(k in x for x in lines) for k in ('is_sensor_runtime_suspend():0','rsctype: 1, rsccount: device[0], core[0]','is_ssx_video_close(0):0','is_ssxvc0_video_close(0):0')),'Cleanup evidence missing')
            print('RESIDUAL_OV_CYCLE_PASS',i,flush=True)
        mon.guard();need(any('E850_QUERY_ONLY_PM_BALANCED' in x for x in mon.messages),'Query-only PM balance evidence absent')
        overlap=sum('start/end overlapped' in x for x in mon.messages);print('CSI_IRQ_OVERLAP_COUNT',overlap,flush=True);print('RESIDUAL_OV_TWO_CYCLE_CAPTURE_PASS; CSI timing remains unresolved if overlap nonzero; no promotion',flush=True)
    finally:mon.close()
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);sys.exit(1)
"""
# Match observed old errors and the proven prior capture monitor; IRQ overlap
# is counted, not silently allowed as evidence of timing resolution.
EXTRA_FAULT=r'is_sensor_g_module.*(?:NULL|fail)|is_sensor_[im]clk_(?:on|off).*?(?:already clk on|fail)|is_sensor_gpio_off.*fail|v4l2_csi_call\(s_power\) is fail|sensor stream off is failed|is_sensor_stop:.*ischain is NULL|csis_flush_vc_buf_done.*(?:fail|ldr_framemgr)|RAW VC0 leader (?:ownership mismatch|index out of range)|RAW force stop requires|v4l2_csi_call\(s_stream\) is fail|(?:csi|sensor).*tag.*(?:fail|error|-22)|queued buffer is not empty|dvfs table is NOT selected|is_ssxvc0_video_poll:.*is_video_poll is fail|is_i2c_pin_config: Failed'

def target(m,prof,finite,finite_sha):
    need(sha(finite)==finite_sha and 0<len(finite)<65536,'Retained finite helper identity differs');compile(finite,'finite capture','exec')
    need(all(x in finite for x in (b'PAIR_QUEUED',b'CAMERA_BUFFER_PLANES_PASS',b'FINITE_PAIRED_DRAIN_AND_STREAMOFF_PASS',b'SENSOR_STREAMOFF_RC0')),'Finite helper contract differs')
    s=''.join(k+'='+repr(v)+'\n' for k,v in dict(OLD_BOOT=OLD_BOOT,OPTDIR=OPTDIR,EXPECTED=prof['linux_args'],MANIFEST=m,FINITE=finite,FINITE_ID=ident(finite),EXTRA_FAULT=EXTRA_FAULT).items())+TARGET
    compile(s,'future OV startup/capture payload','exec');return s.encode()

def prepare(p,out,note):
    m,prof,plan=staged(checked(p/STAGE_ZIP,STAGE_SHA),checked(p/RELEASE,RELEASE_SHA));note('ACTUAL_STAGING_RECORD_AND_PROFILE_PASS')
    old=types.ModuleType('verified_r20');old.__file__=str(p/OLD);exec(compile(checked(p/OLD,OLD_SHA),old.__file__,'exec'),old.__dict__)
    # package() only verifies/reads a local retained tar. Do not call inputs(),
    # session(), worker(), or any board/serial helper from the old controller.
    _,_,finite=old.package(checked(p/old.PREP,old.PREP_SHA));payload=target(m,prof,finite,old.FINITE_SHA)
    ready={'kind':'HOST_ONLY_NOT_FOR_ACTIVATION','runtime':'NOT_RUN','boot_controller':'NOT_IMPLEMENTED','stage_evidence_sha256':STAGE_SHA,'staged_files':m,'boot_profile':prof,'module_order':[v['name'] for v in plan['modules']],'finite_id':ident(finite),'payload_id':ident(payload)}
    for n,b in [('capture-target.py',payload),('ready.json',(json.dumps(ready,indent=2,sort_keys=True)+'\n').encode())]:
        with (out/n).open('xb') as f:f.write(b)
    note('OV_STARTUP_CAPTURE_PAYLOAD_PREPARED_NOT_FOR_ACTIVATION '+str(out));note('PAYLOAD '+json.dumps(ready['payload_id']));note('HOST_ONLY_COMPLETE; no target I/O; boot/transport/restore controller still required')

def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no arguments')
    out=Path(tempfile.mkdtemp(prefix='e850-ov-acceptance-',dir=P));log=P/(out.name+'.log');rc=0
    with log.open('x',encoding='utf-8',buffering=1) as f:
        def note(s):print(s,flush=True);print(s,file=f,flush=True)
        try:prepare(P,out,note)
        except Exception as exc:note('STOP: '+str(exc));rc=1
        note('RESULT '+str(log))
    return rc
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Same-boot bounded CPU/DVFS acceptance and autonomous-boot input preparation.
No camera replay, role switch, kernel build, module load, reboot or persistent target write.
"""
import ast, hashlib, io, json, os, re, shlex, subprocess, sys, tarfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); PREFIX='e850-platform-acceptance-'
PRIOR='e850-integrated-trial-20261212-004659-ddd6ba'; STAGE='/run/'+PRIOR
BOOT='d9f55a0a-2496-456e-ba85-02eea0a3e027'; LAST=2053
ZIP_SHA='d9644a005fa24dfab51e94df8c4ca9584815fe790afb5f94e0b92b2cab5afe63'
INNER_SHA='b24b2a56edf81b0ee856e02d7d26a639742c0dfc3d8c83936e78f25c3b6daa41'
KMSG_SHA='d9d89ded55bdf6d6a1daf828d0a807195ca757d307ec1730829c7bc911c30967'
RUN_SHA='6552c9ce4770731efe25a3f9c88ab28984b5fdcbd7be7be221f544b8f5b555fc'
KO_SHA='cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f'
CTL_SHA='c560c2b79d193feb524eb824554ecca20c0d9d4b5ee5207fcc20b8d2f02baee9'
ARCH='e850-r3-integration-20261209-134150-bf2663.zip'; ARCH_SHA='104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9'
DISPLAY=('exynos_devfreq','exynos_pd_dbg','fb','cfbimgblt','cfbcopyarea','cfbfillrect','dpu','i2c_dev')
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<128*1024*1024,'Missing/invalid '+str(p));b=p.read_bytes();need(sha(b)==h,'Hash differs '+str(p));return b
def load(n,h):
    p=P/n;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m
def records(raw):
    ms=list(re.finditer(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',raw));need(ms and ms[0].start()==0,'Malformed kmsg');r=[(int(m[1]),raw[m.start():ms[i+1].start() if i+1<len(ms) else len(raw)]) for i,m in enumerate(ms)];need(all(y[0]==x[0]+1 for x,y in zip(r,r[1:])),'Kmsg gap/duplicate');return r
def prior(raw):
    need(sha(raw)==ZIP_SHA,'Actual R20 ZIP differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'Outer CRC');b=z.read('target-result.zip')
    need(sha(b)==INNER_SHA,'Inner SHA')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        r=json.loads(z.read('result.json'));need(z.testzip() is None and r['runtime_rc']==0 and r['boot_id']==BOOT and set(z.namelist())==set(r['records'])|{'result.json'},'Prior result differs')
        for n,v in r['records'].items():b=z.read(n);need([len(b),sha(b)]==v,'Prior member '+n)
        k=z.read('kernel.kmsg');t=z.read('runtime.log').decode();need(sha(k)==KMSG_SHA and records(k)[-1][0]==LAST,'Prior kernel log differs')
        need(t.count('CAMERA_EXPOSURE_OWNED_PASS')==2 and 'TWO_FINITE_LIFECYCLE_CYCLES_PASS' in t and 'KMSG_SEQUENCE_PASS records=2054 last=2053' in t,'Prior camera pass missing')
        for i in range(2):
            c=json.loads(z.read(f'cycle{i}.json'));b=z.read(f'cycle{i}-sample.raw');need(c['rc']==0 and not c['errors'] and len(c['frames'])==4 and c['leader_indices']==c['vc_indices']==list(range(4)) and sha(b)==c['frames'][-1]['sha256'],'Prior frame evidence differs')
    return k
FAULT=r'kernel panic|Unable to handle kernel|Internal error: Oops|\bBUG:|\[BUG\]|WARNING: CPU:|soft lockup|hard lockup|RCU.*stall|acpm_tmu.*IPC error|Unhandled fault|SError|CFI failure|divide by zero|System MMU fault|E850_CORE STOP|already DMA enabled|invalid exp_gain_count|outstanding DMA ownership|driver bug.*active buffer|is_sensor_runtime_(?:suspend|resume)\(\):-[0-9]+|already clk on|is_group_stop.*(?:fail|timeout)|is_queue_stop_streaming.*fail|queued buffer is not empty'
BENIGN=r'\bdpm: run \[default\] at \[el1_serror\]\s*$'
# Reuse the exact successful STATE_CODE (normal stage, no reboot), adding only
# a new bounded test. Kernel monitor reads non-clearing records and replays the
# archived prefix from the retained target stage, validating actual overlap.
TARGET=r'''
import hashlib, json, os, re, subprocess, sys, time, zipfile, shutil
from pathlib import Path as P
STAGE=P(__file__).resolve().parent; OLD=P(OLD_STAGE); log=STAGE/'kernel.kmsg';report=STAGE/'acceptance.json'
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
            need(n not in out and read(p/'mode')=='enabled','Thermal mode differs');v=int(read(p/'temp'));need(5000<=v<55000 and v!=10000,'Temperature safety STOP '+n+' '+str(v));out[n]=v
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
    need(ident(OLD/'fimc-is.ko')==[7640472,KO_SHA] and ident(OLD/'camera-run.py')==[57513,RUN_SHA] and ident(OLD/'result.zip')==[819072,INNER_SHA],'Previous stage identity differs')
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
        raw=(OLD/'kernel.kmsg').read_bytes();need(hashlib.sha256(raw).hexdigest()==KMSG_SHA,'Archived kmsg changed');self.old=split(raw);need(len(self.old)==LAST+1,'Archive range differs');self.last=None;self.seen=False;self.total=len(raw);self.out=log.open('xb');self.out.write(raw);self.out.flush();self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);os.lseek(self.fd,0,os.SEEK_SET)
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
rows=[];children=[];rc=1;mon=None;result={'boot_id':BOOT,'samples':rows,'workers':[]}
try:
    state();mon=Monitor();mon.drain();print('SAME_BOOT_IDLE_AND_LOG_PASS',mon.last,flush=True)
    for _ in range(3):sample('idle',rows,mon);time.sleep(.3)
    for cpu in range(8):children.append(subprocess.Popen(['/usr/bin/python3','-I','-c',WORKER,str(cpu)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True))
    start=time.monotonic()
    while any(p.poll() is None for p in children):
        need(time.monotonic()-start<12,'CPU workload timeout');sample('load',rows,mon);time.sleep(.25)
    for cpu,p in enumerate(children):
        s,e=p.communicate(timeout=1);m=re.fullmatch(r'(\d+) (\d+)\s*',s);need(p.returncode==0 and m and int(m[1])==cpu and int(m[2])>0,'CPU worker failed '+str(cpu)+' '+e);result['workers'].append([cpu,int(m[2])])
    for _ in range(4):sample('recovery',rows,mon);time.sleep(.5)
    result['frequency_values_kHz']={n:sorted({r['policy_kHz'][n][2] for r in rows}) for n in ('policy0','policy4')};print('CPU8_BOUNDED_WORKLOAD_PASS',result['workers'],flush=True);print('CPUFREQ_SOFTWARE_OBSERVED',result['frequency_values_kHz'],flush=True)
    state();mon.drain();result['peripheral_blocker_inputs']=details();mon.drain();state();rc=0
except (Exception,KeyboardInterrupt) as e:result['error']=str(e);print('STOP:',e,flush=True)
finally:
    for p in children:
        if p.poll() is None:p.terminate()
    for p in children:
        try:p.communicate(timeout=2)
        except subprocess.TimeoutExpired:result['error']='CPU worker did not exit';rc=1
    if mon is not None:
        try:mon.drain()
        except Exception as e:result['final_log_error']=str(e);rc=1
        mon.close()
    result['runtime_rc']=rc;report.write_text(json.dumps(result,sort_keys=True));out=STAGE/'result.zip'
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        z.write(report,'acceptance.json')
        if log.is_file():z.write(log,'kernel.kmsg')
    print('PLATFORM_ARCHIVE',out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
sys.exit(rc)
'''
def target_code(expected,required):
    const=dict(OLD_STAGE=STAGE,BOOT=BOOT,LAST=LAST,KMSG_SHA=KMSG_SHA,KO_SHA=KO_SHA,RUN_SHA=RUN_SHA,INNER_SHA=INNER_SHA,REL=REL,EXPECTED=expected,REQUIRED=tuple(required),FAULT=FAULT,BENIGN=BENIGN)
    s=''.join(n+'='+repr(v)+'\n' for n,v in const.items())+TARGET;compile(s,'acceptance target','exec');return s.encode()
def verify_result(raw,old):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and set(z.namelist())<= {'acceptance.json','kernel.kmsg'} and 'acceptance.json' in z.namelist(),'Result CRC/inventory');r=json.loads(z.read('acceptance.json'));need(r['boot_id']==BOOT,'Result boot differs')
        if 'kernel.kmsg' in z.namelist():
            k=z.read('kernel.kmsg');need(k.startswith(old),'Archived prefix differs');records(k)
        if r['runtime_rc']==0:need('kernel.kmsg' in z.namelist() and [x[0] for x in r['workers']]==list(range(8)) and all(x[1]>0 for x in r['workers']),'Worker evidence differs')
    return r
# Host-only: collect actual deployment inputs; no boot/service installation.
def host_inputs(result,ctl,kit,ko,target,expected):
    # ctl.host() already validated the kit and exact file hashes. Keep paths
    # relative, and do not turn historical test scripts into automatic services.
    w=ctl.B/ctl.WORK/'files';files={}
    for n,(size,h) in kit['full'].items():
        p=Path(n);need(not p.is_absolute() and '..' not in p.parts,'Unsafe kit path');b=checked(w/p,h);need(len(b)==size,'Kit size differs '+n);files['boot-kit/'+n]=b
    files['camera/fimc-is.ko']=ko;files['validation/camera-run.py']=target
    # The existing trial kit may not contain Image-r3. Check only known
    # retained output locations; do not infer a kernel from another build.
    image_sha='7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'
    candidates=[ctl.B/'r3-candidate-bl38hq4e'/n for n in ('Image-r3','Image')]+[ctl.B/'r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image']
    for image in candidates:
        if image.is_file() and not image.is_symlink() and image.stat().st_size==46926148:
            b=image.read_bytes()
            if sha(b)==image_sha:files['boot/Image-r3']=b;break
    missing=[] if 'boot/Image-r3' in files else ['exact verified Image-r3 not found in known host paths']
    manifest={'kind':'HOST_INPUTS_NOT_INSTALLABLE','release':REL,'source_boot':BOOT,'bootargs_trial':expected,'boot_profile':'Existing verified trial, no saveenv','missing_inputs':missing,'files':{n:[len(b),sha(b)] for n,b in files.items()}}
    files['manifest.json']=json.dumps(manifest,sort_keys=True,indent=2).encode();out=P/(result.name+'-boot-inputs.tar.gz')
    with tarfile.open(out,'x:gz') as t:
        for n,b in files.items():i=tarfile.TarInfo(n);i.size=len(b);i.mode=0o600;t.addfile(i,io.BytesIO(b))
    with tarfile.open(out,'r:gz') as t:need(set(t.getnames())==set(files) and all(t.extractfile(n).read()==b for n,b in files.items()),'Boot inputs roundtrip')
    (result/'boot-input-manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2));print('AUTONOMOUS_BOOT_INPUTS_READY_NOT_INSTALLABLE',out,sha(out.read_bytes()),flush=True)
def source_blockers(result):
    root=Path.home()/'soc-project/linux510-vendor';need(root.is_dir(),'Vendor tree absent');rev=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],capture_output=True,text=True,check=True,timeout=10).stdout.strip();need(rev=='3b6b9ca5103485746684be1921bc01c0c04c8420','Vendor base revision differs')
    # Narrow read-only source closure for the two named dependency decisions.
    hits={};spec=[('drivers/gpu/arm/b_r38p1',r'memory_group_manager|memory-group-manager|physical-memory-group|MODULE_SOFTDEP'),('drivers/misc/samsung/scsc',r'request_firmware\(|firmware_(?:name|path)|mx140\.bin|mx250\.bin|samsung,scsc_wifibt')]
    for rel,pat in spec:
        base=root/rel
        for p in sorted(base.rglob('*')):
            if p.suffix not in ('.c','.h') or not p.is_file() or p.is_symlink() or p.stat().st_size>2*1024*1024:continue
            s=p.read_text(errors='replace').splitlines();ix=[i for i,x in enumerate(s) if re.search(pat,x,re.I)]
            if ix:
                lines=sorted({j for i in ix for j in range(max(0,i-15),min(len(s),i+16))});hits[str(p.relative_to(root))]={'sha256':sha(p.read_bytes()),'lines':[[j+1,s[j]] for j in lines]};need(len(hits)<=80,'Source closure bound')
    (result/'dependency-source.json').write_text(json.dumps(hits,indent=2));print('NAMED_DEPENDENCY_SOURCE_COLLECTED',len(hits),flush=True)
def session(result,log):
    previous=prior(checked(P/(PRIOR+'.zip'),ZIP_SHA));r20=load('e850-integrated-exposure-trial.py',CTL_SHA);probe,life,resume,old,ctl,e,ko,target,_=r20.inputs();need(len(target)==57513 and sha(target)==RUN_SHA,'Exact accepted target differs');r15=r20.load('e850-resume-camera-capture.py','303d351cc2c2581a322c5750c28d730335543c4c87a13fe5c7c635d9cd971f49')
    m,_,kit,d,o,s,snapshot,_=ctl.host();a,b,default,x,saved=m.helpers();a.LOG=log;q=lambda c,t=45:m.query(a,c,t);expected=default.PREFIX+m.trial_args(saved,'boot')
    # Independent host prep is not dependent on successful workload. Preserve originals.
    host_inputs(result,ctl,kit,ko,target,expected);source_blockers(result)
    a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');need(d.has(q('cat /proc/sys/kernel/random/boot_id'),BOOT),'Boot changed; preserve state');ctl.samples(m,a,d)
    stage='/run/'+result.name;src=target_code(expected,tuple(probe.DEPS)+('fimc_is','is_cis_ov5647')+DISPLAY)
    cmd='python3 -I '+stage+'/resume-run.py; r=$?; echo PLATFORM_RUNTIME_RC=$r';need(len(cmd.encode())<3200,'Command bound');compile(r15.APPEND,'append','exec');compile(r15.UNPACK,'unpack','exec')
    m.approve('Confirm cooling and independent FTDI recovery, Minicom closed. Approve 8-second bounded CPU workload and read-only thermal/DVFS/dependency checks on the same boot. No camera repeat, module load, reboot, role change or persistent target write.','RUN-PLATFORM')
    r15.stage_runner(e,q,stage,src);t=q(cmd,90);rows=re.findall(r'(?m)^PLATFORM_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',t);rc=re.findall(r'(?m)^PLATFORM_RUNTIME_RC=(\d+)\s*$',t);need(len(rows)==len(rc)==1,'Missing result marker');size,h=int(rows[0][0]),rows[0][1];need(0<size<=3*1024*1024,'Evidence bound; retained at '+stage)
    path=result/'target-result.zip'
    with path.open('xb') as f:
        for off in range(0,size,e.CHUNK):n=min(e.CHUNK,size-off);f.write(e.chunk(q(e.cmd(e.GET,stage+'/result.zip',off,n),120),off,n))
    raw=path.read_bytes();need(sha(raw)==h,'Archive SHA differs');report=verify_result(raw,previous);need(report['runtime_rc']==int(rc[0]),'Runtime RC mismatch');a.note('PLATFORM_ACTUAL_RESULT '+json.dumps(report,sort_keys=True));need(report['runtime_rc']==0,'Target workload STOP; preserve state')
    m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d);a.note('BOUNDED_PLATFORM_ACCEPTANCE_COMPLETE; no independent boot or GPU/network functional claim')
def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run only');result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; no retry/reboot/unload/saveenv';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file() and p.suffix in ('.log','.json','.zip'):z.write(p,p.name)
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True);sys.exit(1)

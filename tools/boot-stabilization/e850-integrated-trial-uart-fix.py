#!/usr/bin/env python3
"""One volatile CPU8 trial from the verified saved Debian boot. No build/install/saveenv."""
import ast, fcntl, hashlib, io, json, os, re, shlex, subprocess, sys, tarfile, termios, time, tty, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); PREFIX='e850-integrated-trial-'
BOOT='93af5d50-3f85-4079-8c98-8d923b47cd60'
PREP='e850-camera-ownership-prepared-20261211-232123-73c206.tar.gz'
PREP_SHA='1caeb2b34109c03a87bcd1fd32a86452e20da828dbcb8309048c371e530e4134'
RUNTIME_SHA='c66e79a0168a1eb877aa52accab879745a5e5f7f56c148ee790285c0b8865275'
FINITE_SHA='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
KO_SHA='403c2bab898d3d68cc3b6d4f9665b0c20f12228a6a19d5d6130d1f15e3d85c8f'
SAVED_ARGS='stack_depot_disable=on kasan.stacktrace=off kvm-arm.mode=protected cgroup_disable=pressure cgroup.memory=nokmem maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage e850.vbus=1 e850.storage=boot root=/dev/mmcblk0p24'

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
    need(len(ko)==7639776 and sha(ko)==KO_SHA and sha(src)==RUNTIME_SHA and sha(fin)==FINITE_SHA,'Prepared component differs')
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
        exec(compile(PERIPHERAL,'reviewed peripheral checks','exec'),{'__name__':'peripherals','MON':MON,'STAGE':STAGE})
    finally:sys.argv=args
    MON.guard();cool();PERIPHERAL_DONE=True
    print('INDEPENDENT_PERIPHERALS_COMPLETE',flush=True)
'''

def adapt(src,fin,probe,r15,life,old):
    s=src.decode();vals=r15.assignments(s,{'KO_SHA','KO_SIZE','FINITE_SOURCE','FINITE_SHA','CHECKER','PERIPHERAL'})
    need(vals['KO_SHA']==KO_SHA and vals['KO_SIZE']==7639776 and vals['FINITE_SOURCE'].encode()==fin and vals['FINITE_SHA']==sha(fin),'Candidate identity differs')
    need('PAIR_QUEUED' in vals['FINITE_SOURCE'] and r15.PLANE_GUARD in vals['FINITE_SOURCE'],'Paired/two-plane contract differs')
    # Preserve reviewed dependency loads. Run independent HDMI/network before FIMC-IS provider probe.
    anchor="    MON.guard();temperature();print('COMMAND_START',args,flush=True)"
    s=once(s,anchor,"    if args==['insmod',str(NEW_MODULE)]:independent_peripherals()\n"+anchor)
    per=vals['PERIPHERAL'];need(per==old.adapt_peripheral(old.module(P/old.CTL,old.CTL_SHA).PERIPHERAL_TARGET),'Peripheral source differs')
    per=once(per,"WORK=P('/run/e850-step52-peripherals')","WORK=STAGE/'peripherals';WORK.mkdir()")
    # The transient framebuffer script uses its own file directory, not a fixed historical path.
    per=once(per,"p=Path('/run/e850-step52-peripherals')","p=Path(__file__).resolve().parent")
    per=once(per,"    hpd=int(must(","    note('HDMI_DPU_FB_BRIDGE_ID_PASS; physical output not established')\n    hpd=int(must(")
    compile(per,'peripheral stage','exec');s=once(s,'PERIPHERAL='+repr(vals['PERIPHERAL']),'PERIPHERAL='+repr(per))
    # New PM faults during capture/cleanup are errors; pre-stream observations remain recorded.
    anchor="        if 'sensor_ov5647_cis_stream_off: stream off' in line:self.streamoff+=1"
    s=once(s,'self.waits=0','self.waits=0; self.capture_start=None')
    s=once(s,anchor,"        if self.capture_start is not None and seq>self.capture_start:need(not re.search("+repr(r15.NEW_FAULT)+",line,re.I),'R16 sensor PM/clock/queue fault seq='+str(seq)+' '+line)\n"+anchor)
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
    s=once(s,boundary,'REQUIRED_MODULES='+repr(tuple(sorted(set(probe.DEPS)|{'fimc_is','is_cis_ov5647'})))+'\n'+r15.state_function(probe)+IDLE+PERIPH+'\n'+boundary)
    compile(s,'integrated target','exec');return s.encode()

def inputs():
    probe=load('e850-test-camera-probe-readiness.py','9fcc6e53e09e3947e10ea36ef1821056dcd2b78d1c0586b294cfdcf968ed463e');life=load('e850-test-camera-lifecycle.py',probe.LIFE_SHA);resume=load('e850-resume-camera-uboot.py',probe.RESUME_SHA);r15=load('e850-resume-camera-capture.py','303d351cc2c2581a322c5750c28d730335543c4c87a13fe5c7c635d9cd971f49');old=life.module(P/life.BASE,life.BASE_SHA);ctl=old.module(P/old.CTL,old.CTL_SHA);e=old.module(P/old.HELP,old.HELP_SHA)
    ko,src,fin=package(checked(P/PREP,PREP_SHA));target=adapt(src,fin,probe,r15,life,old)
    life.BOOT=BOOT;after=resume.postboot(life,checked(P/resume.LIFE,resume.LIFE_SHA));verify=life.verify_result
    def verify_new(old,raw,rc,boot):
        verify(old,raw,rc,boot)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            t=z.read('runtime.log').decode(errors='replace');k=z.read('kernel.kmsg');ready=probe.readiness_records(k)
            need(ready is not None and t.splitlines().count('CAMERA_CORE_SENSOR_READY_PASS '+str(ready[0])+' '+str(ready[1]))==1,'R16 readiness evidence absent')
            need(t.splitlines().count('CAMERA_POST_CYCLE_IDLE_PASS')==2 and t.splitlines().count('INDEPENDENT_PERIPHERALS_COMPLETE')==1,'Integrated phase evidence absent')
    life.verify_result=verify_new
    return probe,life,resume,old,ctl,e,ko,target,after

# Actual saved-profile checks repeated only immediately before the one new trial.
STATE=r'''import json,os
from pathlib import Path as P
def read(p):return P(p).read_text().strip()
mods=[x.split()[0] for x in read('/proc/modules').splitlines()]
print('INTEGRATED_SAVED_STATE '+json.dumps({'boot':read('/proc/sys/kernel/random/boot_id'),'args':read('/proc/cmdline'),'taint':int(read('/proc/sys/kernel/tainted')),'mods':mods},sort_keys=True),flush=True)
'''
def saved_guard(m,a,d,default,saved,e,probe):
    m.state(a,default,saved,'saved');q=lambda c,t=45:m.query(a,c,t)
    t=q(e.cmd(STATE),45);rows=re.findall(r'(?m)^INTEGRATED_SAVED_STATE (.+)$',t);need(len(rows)==1,'Saved state marker absent');st=json.loads(rows[0]);need(st['boot']==BOOT and st['args']==SAVED_ARGS and st['taint']==12288 and not(set(st['mods'])&(set(probe.DEPS)|{'fimc_is','is_cis_ov5647','is_cis_s5krc1s','ems','e850_cpuhp','exynos_thermal','e850_tmu_init_read'})),'Saved boot changed; preserve state')
    idle=probe.STATE_CODE+"\nprint('INTEGRATED_PREBOOT_IDLE '+json.dumps(z,sort_keys=True),flush=True)\n";cmd=e.cmd(idle,'/run/e850-integrated-preboot-unused');need(len(cmd.encode())<3200,'Preboot query too long');t=q(cmd,45);rows=re.findall(r'(?m)^INTEGRATED_PREBOOT_IDLE (.+)$',t);need(len(rows)==1,'Preboot idle marker absent');v=json.loads(rows[0]);need(v['boot']==BOOT and v['pid1']=='systemd' and v['cpu']=='0' and v['taint']==12288 and not v['active'] and not v['opened'] and not v['blocked'] and not v['module_rows'] and not v['provider_sysfs'] and not v['cis_sysfs'],'Preboot not idle; preserve state');a.note('SAVED_PROFILE_IDENTITY_AND_IDLE_PASS')

def worker(result):
    need(os.geteuid()==0 and result.parent.resolve()==P.resolve() and result.name.startswith(PREFIX) and result.is_dir() and not result.is_symlink(),'Invalid UART worker')
    probe,life,resume,old,ctl,e,ko,target,after=inputs();m,_,kit,d,o,s,snapshot,_=ctl.host();a,b,default,x,saved=m.helpers();a.host_guard();ctl.uart_guard(a,as_root=True)
    with (result/'integrated-uart.log').open('xb') as a.LOG:
        saved_guard(m,a,d,default,saved,e,probe);ctl.faults(m,a,d)
        fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);prev=termios.tcgetattr(fd)
        try:
            fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
            b.reboot_code=lambda helper:ctl.reboot_code(m,helper,default,saved,'saved');b.wait_reboot(a,fd)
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
    a.host_guard();uart_preflight(ctl,a);saved_guard(m,a,d,default,saved,e,probe);ctl.faults(m,a,d)
    need(m.installed(a,kit['full'],sha(json.dumps(kit['delta'],sort_keys=True).encode())),'Installed thermal kit differs')
    bundle=P/(result.name+'-payload.tar.gz');mf=old.make_bundle(bundle,{'fimc-is.ko':ko,'camera-run.py':target});stage='/run/'+result.name
    pre=m.load('e850-r2-install.py');orig=(pre.TARGET,pre.REL,pre.OLD)
    try:
        pre.TARGET=old.receiver(pre,stage,expected,'00000000-0000-0000-0000-000000000000',mf);pre.REL=old.REL;pre.OLD=old.REL
        template=checked(P/'e850-install-bootfiles.ps1',pre.TEMPLATE_SHA).decode('utf-8-sig');ps=pre.ps_script(template,bundle,sum(v[0] for v in mf.values()));need(ps.count('R2_INSTALL_PASS: new Image, initramfs and 144 matching modules verified; old boot files retained; no reboot/saveenv')==1,'Receiver marker differs')
        cmd='python3 -I '+stage+'/camera-run.py '+shlex.quote(expected)+' '+'0'*36+' peripherals > '+stage+'/runtime.log 2>&1; r=$?; echo CAMERA_RUNTIME_RC=$r; '+e.cmd(life.PACK,stage)+' "$r"';need(len(cmd.encode())<3200,'Runtime command too long');compile(life.PACK,'packer','exec')
    finally:pre.TARGET,pre.REL,pre.OLD=orig
    a.note('INTEGRATED_PREBOOT_PACKAGE_PASS '+sha(bundle.read_bytes())+' '+json.dumps(mf))
    m.approve('Approve one orderly volatile CPU8 reboot, verified DPU/fb and non-force bridge checks, bounded existing network checks and temporary R16 OV5647 probe/two finite capture cycles. Confirm cooling, OV5647 connected and bright recognizable scene, independent FTDI recovery available, Minicom closed. No cable/USB role change, saveenv, persistent install or force reset.','RUN-INTEGRATED')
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

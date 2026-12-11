#!/usr/bin/env python3
"""Collect targeted offline inputs; optionally correct the live saved-platform RTC.
No reboot, module probe/unload, USB role change, boot environment or source write.
"""
import hashlib, io, json, os, re, subprocess, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); PREFIX='e850-maintenance-'
PROMOTE='e850-promote-platform-default.py'; PROMOTE_SHA='dfa517b63ab6dd92c4ad1bab67f2be1363aba9884572ed700dcc2c3eb1884adc'
BOOT='a14592ab-421e-426a-8aa9-3a5a73070e1f'; LAST=1828; KMSG_SHA='3700c6fb58ee0fd68cf452eec052326be96bd93d1d53908729ab89564f7f4be5'
PRIOR='e850-platform-default-20261212-020352-ba4cf1.zip'; PRIOR_SHA='0d78fc5520999b0b00077f794f5840c267e1a118cad2bd4380890466aa3e67a3'
SOURCE_REV='3b6b9ca5103485746684be1921bc01c0c04c8420'
# Narrow source closure for the observed RTC retention and CPU-stop warning,
# and the next USB host recovery/role decision. No source edits.
PATHS=('drivers/rtc/rtc-s2mpu12.c','drivers/mfd/s2mpu12-core.c',
       'include/linux/mfd/samsung/s2mpu12.h','arch/arm64/kernel/smp.c',
       'arch/arm64/kernel/process.c','drivers/firmware/psci/psci.c',
       'drivers/usb/dwc3/core.c','drivers/usb/dwc3/drd.c',
       'drivers/usb/dwc3/host.c','drivers/usb/dwc3/dwc3-exynos.c',
       'drivers/usb/dwc3/dwc3-exynos-otg.c','arch/arm64/boot/dts/exynos/s5e3830-usb.dtsi',
       'drivers/usb/host/xhci-plat.c','drivers/usb/net/smsc95xx.c')
def need(v,s):
    if not v:raise RuntimeError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<64*1024*1024,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'SHA differs '+str(p));return b
def note(s):print(s,flush=True)
def prior(raw):
    need(sha(raw)==PRIOR_SHA,'Prior saved-default evidence identity differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'Prior ZIP CRC');u=z.read('uart.log').decode(errors='replace');k=z.read('startup.kmsg')
        need('EARLY RTC FAIL: invalid time or hctosys' in u and '2022-01-01' in u and 'SMP: failed to stop secondary CPUs' in u,'Expected actual warnings absent')
        need(sha(k)==KMSG_SHA,'Prior startup kmsg differs');return k

def source_closure(result,log):
    prior(checked(P/PRIOR,PRIOR_SHA));root=Path.home()/'soc-project/linux510-vendor';need(root.is_dir() and not root.is_symlink(),'Missing vendor source')
    def git(*args):
        r=subprocess.run(['git','-C',str(root),*args],capture_output=True,timeout=30);need(r.returncode==0,'git failed '+str(args)+' '+r.stderr.decode(errors='replace')[-300:]);return r.stdout
    need(git('rev-parse','HEAD').decode().strip()==SOURCE_REV,'Vendor source HEAD differs; no assumption of identity')
    # Record actual paths, including alternate driver filenames in the tracked tree.
    tracked=git('ls-files','-z').decode().split('\0');wanted=set(PATHS)
    wanted.update(n for n in tracked if (n.startswith(('drivers/usb/dwc3/','drivers/mfd/','include/linux/mfd/')) and re.search(r'(exynos.*(otg|role)|s2mpu12)',n,re.I) and n.endswith(('.c','.h'))))
    manifest={};missing=[]
    with zipfile.ZipFile(result/'source-closure.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n in sorted(wanted):
            p=root/n
            if not p.is_file():missing.append(n);continue
            need(p.resolve()==root.resolve()/n and p.stat().st_size<=2*1024*1024,'Unsafe source '+n)
            b=p.read_bytes();manifest[n]=[len(b),sha(b)];z.writestr('source/'+n,b)
        config=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/.config'
        if config.is_file() and not config.is_symlink():
            b=config.read_bytes();need(len(b)<1024*1024,'Config too large');z.writestr('config.txt',b);manifest['config.txt']=[len(b),sha(b)]
        else:missing.append('r3 build/.config')
        z.writestr('selected-source-diff.patch',git('diff','HEAD','--',*sorted(wanted)))
        z.writestr('manifest.json',json.dumps({'head':SOURCE_REV,'files':manifest,'missing':missing},sort_keys=True,indent=2))
    with zipfile.ZipFile(result/'source-closure.zip') as z:
        need(z.testzip() is None,'Source closure CRC')
        for n,v in manifest.items():
            b=z.read(n if n=='config.txt' else 'source/'+n);need([len(b),sha(b)]==v,'Source roundtrip '+n)
    msg='HOST_SOURCE_CLOSURE_READY '+json.dumps({'files':len(manifest),'missing':missing},sort_keys=True);note(msg);log.write((msg+'\n').encode());log.flush()
    need(all(n in manifest for n in ('drivers/rtc/rtc-s2mpu12.c','arch/arm64/kernel/smp.c','arch/arm64/boot/dts/exynos/s5e3830-usb.dtsi')),'Required source missing')

RTC=r'''
def command(args,timeout=10):
    p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    print('RTC_COMMAND',args,'RC',p.returncode,p.stdout,p.stderr,flush=True)
    need(p.returncode==0,'RTC command failed: '+str(args[0]));return p.stdout

def rtc_read():
    r=P('/sys/class/rtc/rtc0');dev=P('/sys/bus/platform/devices/s2mpu12-rtc')
    need(P('/dev/rtc0').is_char_device() and (r/'device').resolve(strict=True)==dev.resolve(strict=True) and (dev/'driver').is_symlink(),'RTC identity differs')
    need(read(dev/'modalias')=='platform:s2mpu12-rtc','RTC modalias differs')
    value=int(read(r/'since_epoch'));need(946684800<=value<4102444800,'RTC value outside supported range')
    return {'rtc':value,'system':int(time.time()),'hctosys':read(r/'hctosys'),'name':read(r/'name')}

def sync_clock(epoch,observe,execute,wait,guard):
    need(1700000000<=epoch<4102444800,'Host UTC outside supported range')
    guard();a=observe();print('RTC_BEFORE',json.dumps(a,sort_keys=True),flush=True)
    if abs(a['system']-epoch)>5:
        execute(['date','-u','-s','@'+str(epoch)])
    guard();b=observe()
    if abs(b['rtc']-b['system'])>3:
        execute(['hwclock','--systohc','--utc','--noadjfile','--rtc','/dev/rtc0'])
    guard();c=observe();wait(2);d=observe();guard()
    print('RTC_AFTER',json.dumps(d,sort_keys=True),flush=True)
    need(1<=d['rtc']-c['rtc']<=5 and abs(d['rtc']-d['system'])<=3 and -5<=d['system']-epoch<=45,'RTC tick or UTC readback mismatch; no retry')
    return d

rc=1;mon=None
try:
    need(len(sys.argv)==2 and sys.argv[1].isdigit(),'Expected one host UTC epoch')
    state();mon=Monitor()
    def guard():mon.drain();state();mon.drain()
    guard();command(['hwclock','--show','--utc','--noadjfile','--rtc','/dev/rtc0'])
    sync_clock(int(sys.argv[1]),rtc_read,command,time.sleep,guard)
    guard();print('RTC_LIVE_SYNC_PASS; retention across POWER NOT TESTED',flush=True);rc=0
except (Exception,KeyboardInterrupt) as e:print('STOP:',e,flush=True)
finally:
    if mon:mon.close()
    if log.is_file():print('RTC_KMSG',log.stat().st_size,hashlib.sha256(log.read_bytes()).hexdigest(),flush=True)
sys.exit(rc)
'''
def target_code(promote,base,expected,mf,required,boot):
    s=promote.guard_source(base,expected,mf,required,boot,False).decode()
    anchor='\nstate()\nif AFTER:';need(s.count(anchor)==1 and s.endswith("backup();print('DEFAULT_GUARD_PASS',flush=True)\n"),'Prior guard source boundary differs')
    s=s.split(anchor,1)[0]+'\n'+RTC;compile(s,'RTC target','exec');return s.encode()

def live(result,log):
    promote=types.ModuleType('promote');promote.__file__=str(P/PROMOTE);exec(compile(checked(P/PROMOTE,PROMOTE_SHA),promote.__file__,'exec'),promote.__dict__)
    prior(checked(P/PRIOR,PRIOR_SHA));ins,x,mf,new=promote.context();base,r20,probe,resume,ctl,e,r15,m,kit,d,a,b,default,saved,expected,deploy,required=x
    a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    a.host_guard();r20.uart_preflight(ctl,a);m.state(a,default,saved,'trial-debian');ctl.samples(m,a,d);ctl.faults(m,a,d)
    promote.BOOT=BOOT;promote.LAST=LAST;promote.KMSG_SHA=KMSG_SHA
    src=target_code(promote,base,expected,mf,required,BOOT)
    m.approve('Set live Linux UTC and RTC only if out of sync. Confirm PC clock is correct, no camera/GPU app, cooling and FTDI recovery available. No reboot, module probe, boot changes or USB role switch.','SYNC-RTC')
    stage='/run/'+result.name;r15.stage_runner(e,q,stage,src)
    ps=Path('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe')
    p=subprocess.run([str(ps),'-NoProfile','-NonInteractive','-Command','[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()'],capture_output=True,text=True,timeout=15)
    need(p.returncode==0 and re.fullmatch(r'\d+\s*',p.stdout),'Windows UTC query failed');epoch=int(p.stdout.strip());need(abs(time.time()-epoch)<=5 and 1700000000<=epoch<4102444800,'Windows/WSL clock disagreement')
    cmd='python3 -I '+stage+'/resume-run.py '+str(epoch)+'; r=$?; echo AUTONOMOUS_RC=$r';need(len(cmd.encode())<3200,'Command length')
    t=q(cmd,120);rows=re.findall(r'(?m)^RTC_KMSG (\d+) ([0-9a-f]{64})\s*$',t)
    if len(rows)==1:
        raw=promote.read_file(e,q,stage+'/kernel.kmsg',result/'kernel.kmsg',int(rows[0][0]),rows[0][1]);need(raw.startswith(prior(checked(P/PRIOR,PRIOR_SHA))),'RTC log prefix differs');base.records(raw)
    ins.assert_rc(t,'RTC_LIVE_SYNC_PASS; retention across POWER NOT TESTED');need(len(rows)==1,'Missing kernel evidence')
    after=re.findall(r'(?m)^RTC_AFTER (.+)$',t);need(len(after)==1,'RTC readback marker missing');v=json.loads(after[0]);need(abs(v['rtc']-v['system'])<=3 and -5<=v['system']-epoch<=45,'Host RTC check failed')
    a.note('RTC_LIVE_READBACK_PASS; no reboot or boot change')

def main():
    need(os.geteuid()!=0 and sys.argv[1:] in (['--prepare'],['--run']),'Ordinary WSL --prepare or --run')
    result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:
            try:source_closure(result,log)
            except Exception as ex:
                if sys.argv[1:] != ['--run']:raise
                msg='OFFLINE_SOURCE_BLOCKED '+str(ex);note(msg);log.write((msg+'\n').encode())
            if sys.argv[1:] == ['--run']:live(result,log)
            else:
                msg='HOST_ONLY_COMPLETE; no board I/O';note(msg);log.write((msg+'\n').encode())
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve boot, no retry';note(msg);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(result.iterdir()):
            if f.is_file():z.write(f,f.name)
    note('UPLOAD ONLY '+str(out));return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e));sys.exit(1)

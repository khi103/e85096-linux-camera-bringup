#!/usr/bin/env python3
"""Same-boot headless camera throughput trial + isolated Debian arm64 package download.
No target package install, network change, persistent service, USB role, or reboot.
"""
import ast, gzip, hashlib, importlib.util, json, os, re, shlex, shutil, subprocess, sys, time, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PREV='e850-color-live-trial.py'; PREV_SHA='c9bb94b297acd1eced4db0e5d6651cc384bfe8adb98d1c5dfa9fdc0bf5618bc0'
RESULT='e850-color-live-trial-20261214-171717-183352.zip'; RESULT_SHA='169b53228657452aa2862592f2ab6123c9a151a34d965c8ddc36c873549f15ca'
PREFIX=[203613,'cf701df4206ca2783eb476df025374acf9c85418ad34267e0309a7087df521bd']
BOOT='79725f8c-3ce3-4883-a7a1-7c0565979e36'
PACKAGES=['tigervnc-standalone-server','openbox','xterm','xauth','python3-tk','python3-numpy','openssh-server']
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):
    need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==PREV_SHA,'Previous color controller identity differs')
    s=importlib.util.spec_from_file_location('color',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def prior(c,root):
    raw,k=c.prior(root);p=root/RESULT;need(sha(p.read_bytes())==RESULT_SHA,'Actual color archive differs')
    with zipfile.ZipFile(p) as z:
        need(z.testzip() is None,'Color archive CRC');r=json.loads(z.read('network-result.json'));now=z.read('kernel.kmsg');need(r['boot']==BOOT and r['scope']=='FINITE_COLOR_ONLY_REQUEUE_HOLD' and len(r['capture']['frames'])==4 and r['console_restored'] is True,'Prior scope differs');need([len(now),sha(now)]==PREFIX and now.startswith(k),'Color prefix differs')
    return raw,now
# Keep proven single-pair ownership and cleanup. Replace slow per-frame
# Python processing/readback with vectorized validation and independently owned copy.
LOOP=r'''    start=time.monotonic()
    for seq in range(MAX_FRAMES):
        CHECK()
        if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or not CAN_REQUEUE()):break
        i=seq%n
        meta=ldr.bufs[i][-1][1]
        meta[SHOT_MAGIC_OFFSET:SHOT_MAGIC_OFFSET+4]=struct.pack('<I',SHOT_MAGIC)
        node_entry(meta,NODE_GROUP,VID_SS1,640,480);node_entry(meta,NODE_GROUP+NODE_SIZE,VID_SS1VC0,640,480)
        vc.bufs[i][0][1][:4096]=b'\x5a'*4096
        vc.qbuf(i);ldr.qbuf(i)
        if not started:
            started=True;fcntl.ioctl(ldr.fd,VIDIOC_S_CTRL,struct.pack('Ii',CID_IS_S_STREAM,1));print('SENSOR_STREAMON_RC0',flush=True)
        end=time.monotonic()+8;flags_v=used_v=None
        while seq not in vdone or seq not in ldone:
            CHECK();need(time.monotonic()<end,'Pair drain timed out; no retry')
            r,w,_=select.select([vc.fd] if seq not in vdone else [],[ldr.fd] if seq not in ldone else [],[],.1)
            if ldr.fd in w:
                try:idx,flags,used=ldr.dqbuf()
                except BlockingIOError:pass
                else:need(idx==i and not flags&0x40,'Invalid/error leader completion');ldone.add(seq)
            if vc.fd in r:
                try:idx,flags,used=vc.dqbuf()
                except BlockingIOError:pass
                else:need(idx==i and not flags&0x40,'Invalid/error VC0 completion');vdone.add(seq);flags_v,used_v=flags,used
            if not r and not w:time.sleep(.001)
        b=vc.bufs[i][0][1][:];need(type(b) is bytes and len(b)==768000,'Owned RAW copy extent')
        m=FAST_METRICS(b);m.update(sequence=seq,buffer=i,flags=flags_v,bytesused=used_v,t=time.monotonic()-start)
        frames.append(m);PUBLISH(b,seq);CHECK()
    need(len(frames)>=n and len({f['pixel_sha256'] for f in frames[:n]})==n,'First four fresh frames not established');rc=0
'''
TARGET=r'''
def fast_metrics(raw):
    import numpy as np
    need(len(raw)==768000 and raw[:4096]!=b'\x5a'*4096,'RAW extent/marker')
    a=np.frombuffer(raw,dtype='<u2',count=307200);lo=int(a.min());hi=int(a.max())
    need(0<=lo<hi<=1023 and not np.frombuffer(raw,dtype='u1',offset=614400).any(),'RAW invalid')
    return {'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'pixel_sha256':hashlib.sha256(raw[:614400]).hexdigest(),'min':lo,'max':hi,'mean':float(a.mean())}
def rgb(raw):
    import numpy as np
    need(len(raw)==768000,'RAW extent')
    a=np.frombuffer(raw,dtype='<u2',count=307200).reshape(480,640);b=a[::2,::2];g=(a[::2,1::2]+a[1::2,::2])>>1;r=a[1::2,1::2]
    means=np.maximum([float(x.mean())-16 for x in (r,g,b)],1.);top=max(float(np.percentile(g,99.5))-16,8.);v=np.maximum(np.arange(1024,dtype=np.float32)-16,0.)
    luts=[(np.clip(v*float(means.mean())/m/top,0,1)**(1/2.2)*255).astype('u1') for m in means]
    return np.stack([lut[ch] for lut,ch in zip(luts,(r,g,b))],axis=-1).tobytes()
def preview_phase(mon):
    import gzip,queue,threading,signal
    check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM role differs')
    # Host package dependency input, not installed or activated here.
    status=P('/var/lib/dpkg/status').read_bytes();need(0<len(status)<8*1024*1024,'dpkg status bounds');(STAGE/'dpkg-status.gz').write_bytes(gzip.compress(status,mtime=0))
    key=P('/usr/share/keyrings/debian-archive-keyring.gpg')
    if key.is_file() and not key.is_symlink() and 0<key.stat().st_size<1024*1024:(STAGE/'debian-archive-keyring.gpg').write_bytes(key.read_bytes())
    filejson('resources.json',{'root_free_bytes':shutil.disk_usage('/').free,'meminfo':read('/proc/meminfo'),'architecture':subprocess.check_output(['dpkg','--print-architecture'],text=True).strip()})
    # Validate numpy before ARM. Preserve package evidence on missing numpy.
    import numpy as np
    need(np.dtype('<u2').itemsize==2 and sys.byteorder=='little','NumPy ABI')
    level=P('/proc/sys/kernel/printk');ignore=P('/sys/module/printk/parameters/ignore_loglevel');old=read(level).split();need(len(old)==4 and all(x.isdigit() for x in old) and read(ignore)=='N' and int(old[2])<=5 and int(old[0])>=5,'Unexpected console policy')
    wait_arm(mon);guard(mon);state();startoff=log.stat().st_size;offset=startoff;warnings=[];last=0.;new=[str(min(5,int(old[0])))]+old[1:]
    out=STAGE/'frames';out.mkdir();work=queue.Queue(maxsize=1);stop=threading.Event();errors=[];rendered=[];dropped=0;last_rgb=None
    def consume():
        nonlocal last_rgb
        try:
            while not stop.is_set() or not work.empty():
                try:raw,seq=work.get(timeout=.05)
                except queue.Empty:continue
                data=rgb(raw);need(len(data)==320*240*3,'RGB size');last_rgb=data;rendered.append({'sequence':seq,'sha256':hashlib.sha256(data).hexdigest()})
        except BaseException as ex:errors.append(str(ex))
    def publish(raw,seq):
        nonlocal dropped
        need(not errors,'Render thread failed')
        try:work.put_nowait((raw,seq))
        except queue.Full:
            try:work.get_nowait();dropped+=1
            except queue.Empty:pass
            work.put_nowait((raw,seq))
    def check():
        nonlocal offset,last
        mon.drain()
        now=time.monotonic()
        if now-last>=.2:
            temps();r=roles();need(r['id']=='1' and r['state']=='b_peripheral' and read(UDC)=='configured' and not bound(),'ACM role changed');last=now
        with log.open('rb') as f:f.seek(offset);tail=f.read();offset=f.tell()
        need(not re.search(rb'SysMMU.*(?:PAGE FAULT|fault)|DMA.*(?:page fault|ownership)|CSIS.*(?:overflow|CRC error|ECC error)',tail,re.I),'New CSI/DMA fault')
        warnings.extend(x.decode(errors='replace') for x in tail.splitlines() if re.search(rb'start/end overlapped|shot mismatch|frame count is bigger|interrupt lost|no Shot|CSIS.*(?:overflow|CRC|ECC)',x,re.I))
        need(not errors,'Render thread failed')
    thread=threading.Thread(target=consume,daemon=True);old_signal=signal.getsignal(signal.SIGTERM);thread.start()
    try:
        if new!=old:level.write_text(' '.join(new)+'\n')
        need(read(level).split()==new,'Console policy change failed')
        scope={'CAP_DIR':out,'MAX_FRAMES':60,'LIVE_SECONDS':12,'CHECK':check,'CAN_REQUEUE':lambda:not warnings,'FAST_METRICS':fast_metrics,'PUBLISH':publish}
        try:exec(compile(CAPTURE,'headless capture','exec'),scope)
        except SystemExit as ex:need(ex.code==0,'Capture STOP; see cycle.json')
    finally:
        stop.set();thread.join(timeout=5);signal.signal(signal.SIGTERM,old_signal)
        if read(level).split()!=old:level.write_text(' '.join(old)+'\n')
        need(read(level).split()==old and read(ignore)=='N','Console restore differs')
    need(not thread.is_alive() and not errors and rendered and last_rgb is not None,'Render incomplete')
    result=json.loads((out/'cycle.json').read_text());frames=result['frames'];need(result['rc']==0 and not result['errors'] and result['leader_indices']==result['vc_indices']==list(range(len(frames))) and len(frames)>=4,'Pair cleanup/result differs');check();state();env_after()
    (STAGE/'sample.ppm').write_bytes(b'P6\n320 240\n255\n'+last_rgb)
    kind='BOUNDED_HEADLESS_REQUEUE_PASS' if len(frames)>4 and not warnings else 'HEADLESS_REQUEUE_HOLD'
    filejson('network-result.json',{'boot':BOOT,'scope':kind,'capture':result,'rendered':rendered,'display_dropped':dropped,'warnings':warnings,'console_restored':True,'gui':'NOT_RUN','network':'NOT_CHANGED'})
    print('HEADLESS_TRIAL_COMPLETE',flush=True)
'''
def build(c,raw):
    cap=c.capture_source(raw);a=cap.index('    start=time.monotonic()\n    for seq');b=cap.index('except BaseException as e:',a);cap=cap[:a]+LOOP+cap[b:];compile(cap,'capture','exec')
    a=raw.index('\ndef preview_phase(mon):');b=raw.index('\nstate();mon=Monitor()',a);s=raw[:a]+'\nCAPTURE='+repr(cap)+'\n'+TARGET+raw[b:];s=c.once(s,"PREFIX_ID=[157014, 'f5ba421d74f6a1523353e6359a9c0631610065347aeabf6c8f471446af843832']",'PREFIX_ID='+repr(PREFIX));compile(s,'target','exec');return s.encode()
def packages(out,root):
    # Use apt's signature verification and a private state/cache/status tree. No host installs.
    status=out/'dpkg-status.gz';key=out/'debian-archive-keyring.gpg';need(status.is_file() and key.is_file(),'Target package status or archive keyring unavailable')
    need(shutil.which('apt-get') and shutil.which('dpkg-deb'),'WSL apt tools missing')
    for name in ('lists/partial','archives/partial','empty','trusted.d'): (root/name).mkdir(parents=True,exist_ok=True)
    data=gzip.decompress(status.read_bytes());need(0<len(data)<8*1024*1024 and b'Architecture: arm64' in data,'Target package database differs');(root/'status').write_bytes(data)
    shutil.copyfile(key,root/'keyring.gpg');(root/'sources.list').write_text(f'deb [arch=arm64 signed-by={root}/keyring.gpg] https://deb.debian.org/debian bookworm main\ndeb [arch=arm64 signed-by={root}/keyring.gpg] https://deb.debian.org/debian bookworm-updates main\ndeb [arch=arm64 signed-by={root}/keyring.gpg] https://security.debian.org/debian-security bookworm-security main\n')
    # Prevent host apt configuration and dpkg status from leaking into resolution.
    import pwd
    need(re.fullmatch(r'[A-Za-z0-9_./-]+',str(root)) is not None,'Unsafe apt path');conf=root/'apt.conf';conf.write_text(f'Dir::Etc::main "/dev/null"; Dir::Etc::Parts "{root}/empty"; Dir::Etc::sourcelist "{root}/sources.list"; Dir::Etc::sourceparts "{root}/empty"; Dir::Etc::trusted "{root}/keyring.gpg"; Dir::Etc::trustedparts "{root}/trusted.d"; Dir::State "{root}"; Dir::State::status "{root}/status"; Dir::State::lists "{root}/lists"; Dir::Cache "{root}"; Dir::Cache::archives "{root}/archives"; Dir::Log "{root}"; APT::Architecture "arm64"; APT::Architectures {{"arm64";}}; APT::Sandbox::User "{pwd.getpwuid(os.getuid()).pw_name}"; Acquire::Languages "none"; Acquire::Retries "0"; Acquire::https::Timeout "20"; Acquire::Check-Valid-Until "true"; Acquire::AllowInsecureRepositories "false"; APT::Get::AllowUnauthenticated "false";')
    env=dict(os.environ,APT_CONFIG=str(conf),LC_ALL='C')
    def run(args,name,timeout):
        with (out/name).open('wb') as log:
            x=subprocess.run(['apt-get']+args,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
        need(x.returncode==0,'APT '+name+' failed; no install')
    run(['update'],'apt-update.log',180);run(['-s','--no-install-recommends','install']+PACKAGES,'apt-plan.log',60)
    plan=(out/'apt-plan.log').read_text();need(not re.search(r'(?m)^Remv ',plan),'APT removal plan rejected');run(['-y','--download-only','--no-install-recommends','install']+PACKAGES,'apt-download.log',600)
    result=[]
    for p in sorted((root/'archives').glob('*.deb')):
        arch=subprocess.check_output(['dpkg-deb','-f',str(p),'Architecture'],text=True).strip();need(arch in ('arm64','all'),'Wrong package architecture');result.append({'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'arch':arch})
    (out/'packages.json').write_text(json.dumps({'directory':str(root/'archives'),'packages':result,'requested':PACKAGES,'scope':'HOST_DOWNLOAD_ONLY','install_not_authorized':True},indent=2)+'\n');print('HEADLESS_PACKAGES_HOST_READY',len(result),flush=True)
def session(c,out,log,src,k):
    p=P/c.PREV;prev=__import__('types').ModuleType('previous');prev.__file__=str(p);exec(compile(c.checked(p,c.PREV_SHA,65536),str(p),'exec'),prev.__dict__)
    net=prev.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
    a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda cmd,t=45:m.query(a,cmd,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    need(ov.confirm('HEADLESS','Authorize bounded headless capture (ACM remains connected), temporary console INFO routing with warnings preserved, and read-only package input for host download. DC/cooling/FTDI/physical recovery required. No target install or network change.'),'Approval absent')
    stage='/run/'+out.name;unit=out.name+'.service';net.jwrite(out/'plan.json',{'source':sha(src),'boot':BOOT})
    try:
        r15.stage_runner(e,q,stage,src);net.launch(q,stage,unit,src);net.arm(q,stage)
        end=time.monotonic()+120
        while time.monotonic()<end:
            st=off.status(q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30))
            if off.terminal(st):break
            time.sleep(3)
        rep=net.collect(q,promote,e,off,stage,unit,out,env,'HEADLESS_TRIAL_COMPLETE');newk=(out/'kernel.kmsg').read_bytes();need(newk.startswith(k),'Log prefix differs');base.records(newk);need(rep['boot']==BOOT and rep['console_restored'] and f.native(m,a,d,expected)==BOOT,'Result differs');ctl.samples(m,a,d);ctl.faults(m,a,d);print(rep['scope'],len(rep['capture']['frames']),flush=True)
    except (Exception,KeyboardInterrupt):c.failure(q,stage,unit,out);raise
    finally:
        # Collect these independent small files even when launch/ready failed. Never arm/retry.
        for name in ('resources.json','dpkg-status.gz','debian-archive-keyring.gpg','sample.ppm'):
            try:
                t=q(f'if test -f {stage}/{name}; then stat -c %s {stage}/{name}; sha256sum {stage}/{name}; else echo ABSENT; fi',30)
                if 'ABSENT' in t.splitlines():continue
                sizes=re.findall(r'(?m)^(\d+)\s*$',t);hs=re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',t);need(len(sizes)==len(hs)==1 and 0<int(sizes[0])<=1024*1024,'Input bounds '+name);promote.read_file(e,q,stage+'/'+name,out/name,int(sizes[0]),hs[0])
            except Exception as ex:(out/(name+'.error')).write_text(str(ex))
def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');out=P/('e850-headless-prepare-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();rc=0
    with (out/'session.log').open('xb') as log:
        try:c=load(P/PREV);raw,k=prior(c,P);src=build(c,raw);session(c,out,log,src,k)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve target; no retry/reset';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    if (out/'dpkg-status.gz').is_file() and (out/'debian-archive-keyring.gpg').is_file():
        try:packages(out,out.with_name(out.name+'-packages'))
        except (Exception,KeyboardInterrupt) as ex:(out/'package-stop.txt').write_text(str(ex));print('HOST PACKAGE STOP:',ex,flush=True);rc=1
    dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()):
            if p.is_file() and not p.is_symlink():z.write(p,p.name)
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD: '+str(dst),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

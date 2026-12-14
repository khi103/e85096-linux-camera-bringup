#!/usr/bin/env python3
"""Bounded direct color HDMI trial; no boot/service promotion or USB role change."""
import ast, base64, gzip, hashlib, json, os, re, shlex, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BOOT='79725f8c-3ce3-4883-a7a1-7c0565979e36'
PREV='e850-recovered-preview-wlan.py'
PREV_SHA='7df7755fb1e054ef26dfe974f04ae29942562054c563b792d7d22ee04d3aa153'
OLD='e850-recovered-preview-wlan-20261214-145412-d3bb5c'
OLD_SHA='b250d6ee13303f51a92881ff974d2ed1ab939e98dc68a292c00e02f9022ce60d'
SOURCE_SHA='9bbd91c6d797ba4b105a4f36da01b7ae28f71be3e7510ea87cc3d8286947fe61'
FINITE_SHA='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
WLAN='e850-wlan-firmware-resume-20261214-152148-a85a15.zip'
WLAN_SHA='649bc99ce16290dc2ca26f1467ae7c51a77dabc69811514866f0ce0bfcf34306'
PREFIX=[196220,'7f2a869efc450f07918bf4ae7676687134894424d1c5d99d1fe2b26028615b46']
DELAY=45; HOLD=12; MAX_FRAMES=120; LIVE_SECONDS=25

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,cap):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+p.name);return b
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs: '+a[:80]);return s.replace(a,b,1)
def prior(root):
    checked(root/(OLD+'.zip'),OLD_SHA,400000);checked(root/WLAN,WLAN_SHA,400000)
    with zipfile.ZipFile(root/(OLD+'.zip')) as z:
        need(z.testzip() is None,'Preview ZIP CRC');j=json.loads(z.read('preview/network-result.json'));need(j['boot']==BOOT and j['capture']['rc']==0 and len(j['preview_frame_hashes'])==4,'Preview result differs');k0=z.read('preview/kernel.kmsg');log=z.read('session.log').decode();plan=json.loads(z.read('preview/plan.json'))
    with zipfile.ZipFile(root/WLAN) as z:
        need(z.testzip() is None,'WLAN ZIP CRC');j=json.loads(z.read('wifi/network-result.json'));k=z.read('wifi/kernel.kmsg');need(j['boot']==BOOT and j['scan_data']=='PASS' and [len(k),sha(k)]==PREFIX and k.startswith(k0),'Prior WLAN/prefix differs')
    stage='/run/'+OLD+'-preview/resume-run.py.gz';packed=bytearray()
    for line in log.splitlines():
        if not line.startswith('[HOST] python3 -I -c') or stage not in line:continue
        args=shlex.split(line[7:]);
        if len(args)<8 or args[4]!=stage:continue
        # exact transfer helper prints the chunk PASS; final unpack is separate.
        if args[5]=='54829':
            need(args[6]==SOURCE_SHA and args[7].rstrip(';')==sha(packed),'Prior unpack hash differs');continue
        need(args[5].isdigit(),'Prior transfer offset invalid')
        off=int(args[5]);b=base64.b64decode(args[6],validate=True);need(off==len(packed) and 0<len(b)<=1024 and sha(b)==args[7].rstrip(';'),'Prior transfer mismatch');packed.extend(b)
    raw=gzip.decompress(packed);need(len(raw)==54829 and sha(raw)==SOURCE_SHA==plan['source'],'Actual preview worker differs');return raw.decode(),k

# One pair in flight. Reuse the exact previously executed Node/ABI/cleanup;
# rewrite metadata before requeue and drain both buffers before rendering.
LOOP=r'''    start=time.monotonic()
    for seq in range(MAX_FRAMES):
        CHECK()
        if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or not CAN_REQUEUE()):break
        i=seq%n
        meta=ldr.bufs[i][-1][1]
        meta[SHOT_MAGIC_OFFSET:SHOT_MAGIC_OFFSET+4]=struct.pack('<I',SHOT_MAGIC)
        node_entry(meta,NODE_GROUP,VID_SS1,640,480);node_entry(meta,NODE_GROUP+NODE_SIZE,VID_SS1VC0,640,480)
        vc.bufs[i][0][1][:4096]=b'\x5a'*4096
        vc.qbuf(i);ldr.qbuf(i);print('PAIR_QUEUED',seq,i,flush=True)
        if not started:
            started=True;fcntl.ioctl(ldr.fd,VIDIOC_S_CTRL,struct.pack('Ii',CID_IS_S_STREAM,1));print('SENSOR_STREAMON_RC0',flush=True)
        end=time.monotonic()+8;flags_v=used_v=None
        while seq not in vdone or seq not in ldone:
            CHECK();need(time.monotonic()<end,'Pair drain timed out; no retry')
            r,w,_=select.select([vc.fd] if seq not in vdone else [],[ldr.fd] if seq not in ldone else [],[],0.1)
            if ldr.fd in w:
                try:idx,flags,used=ldr.dqbuf()
                except BlockingIOError:pass
                else:
                    need(idx==i and not flags&0x40,'Invalid/error leader completion');ldone.add(seq)
            if vc.fd in r:
                try:idx,flags,used=vc.dqbuf()
                except BlockingIOError:pass
                else:
                    need(idx==i and not flags&0x40,'Invalid/error VC0 completion');vdone.add(seq);flags_v,used_v=flags,used
            if not r and not w:time.sleep(.01)
        b=vc.bufs[i][0][1][:];m=raw_metrics(b);m.update(sequence=seq,buffer=i,flags=flags_v,bytesused=used_v)
        CHECK();m['fb_sha256']=RENDER(b);frames.append(m);print('COLOR_FRAME',seq,m['pixel_sha256'],m['fb_sha256'],flush=True)
        CHECK()
    need(len(frames)>=n and len({f['pixel_sha256'] for f in frames[:n]})==n,'First four fresh frames not established');rc=0
'''
def capture_source(s):
    a=ast.parse(s);v=[n.value.value for n in a.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FINITE' for t in n.targets)]
    need(len(v)==1 and len(v[0])==9819 and sha(v[0])==FINITE_SHA,'Finite app identity differs');c=v[0].decode()
    c=once(c,'out=Path(sys.argv[1]);n=4','out=CAP_DIR;n=4')
    start='    for i in range(n):\n        vc.qbuf(i);ldr.qbuf(i);';end="    need(len({f['pixel_sha256'] for f in frames})==n,'Duplicate RAW pixel payloads');rc=0\n"
    need(c.count(start)==c.count(end)==1,'Capture loop boundary');i=c.index(start);j=c.index(end,i)+len(end);c=c[:i]+LOOP+c[j:]
    compile(c,'bounded color capture','exec');return c

TARGET=r'''
def color_frame(raw,meta,luts):
    import array
    need(sys.byteorder=='little' and len(raw)==768000,'Color RAW extent')
    a=array.array('H');a.frombytes(raw[:614400]);need(max(a)<=1023,'Invalid RAW10')
    red=[];green=[];blue=[]
    for y in range(0,480,2):
        u=y*640;v=u+640
        blue.extend(a[u:u+640:2]);red.extend(a[v+1:v+640:2]);green.extend((a[u+x+1]+a[v+x])>>1 for x in range(0,640,2))
    if luts is None:
        # Reference BGGR half-resolution, black16, gray-world, 99.5% green, gamma2.2.
        means=[max(sum(c)/len(c)-16,1.) for c in (red,green,blue)];top=max(sorted(green)[int(.995*(len(green)-1))]-16,8.);common=sum(means)/3
        shifts=[c[0] for c in meta['bitfields'][:3]];luts=[[int((min(1.,max(0.,(v-16)*common/m/top))**(1/2.2))*255)<<shift for v in range(1024)] for m,shift in zip(means,shifts)]
    r,g,b=luts;alpha=0xff000000 if meta['bitfields'][3][1] else 0;pad=b'\0'*(320*4);black=b'\0'*(1920*4);rows=[]
    for i in range(0,len(red),320):
        row=pad+b''.join(struct.pack('<I',alpha|r[red[j]]|g[green[j]]|b[blue[j]])*4 for j in range(i,i+320))+pad;rows.append(row*4)
    return black*60+b''.join(rows)+black*60,luts

def preview_phase(mon):
    import signal
    check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'Initial ACM role differs')
    def role_guard():
        guard(mon);r=roles();need(r['id']=='1' and r['state'] in ('b_peripheral','b_idle') and not bound(),'USB Device role not retained')
    # Scope of this test is color, bounded paired requeue and actual HDMI.
    # No role writes. Console warning/error levels remain visible; all records are captured.
    level=P('/proc/sys/kernel/printk');ignore=P('/sys/module/printk/parameters/ignore_loglevel');old=read(level).split();need(len(old)==4 and all(x.isdigit() for x in old) and read(ignore)=='N' and int(old[2])<=5 and int(old[0])>=5,'Unexpected console policy')
    wait_arm(mon);print('COLOR_SWAP_WINDOW_START',flush=True);end=time.monotonic()+DELAY
    while time.monotonic()<end:role_guard();time.sleep(.25)
    state();role_guard();need(read(level).split()==old and read(ignore)=='N','Console policy changed')
    startoff=log.stat().st_size;new=[str(min(5,int(old[0])))]+old[1:];dev=P('/dev/fb0');st=dev.stat();need(dev.is_char_device() and read('/sys/class/graphics/fb0/dev')==str(os.major(st.st_rdev))+':'+str(os.minor(st.st_rdev)),'Framebuffer identity differs')
    out=STAGE/'frames';out.mkdir();fd=None;restored=None;hashes=[];r=None;warning=[];before=time.monotonic()
    def requeue():
        with log.open('rb') as f:f.seek(startoff);tail=f.read()
        rows=[x.decode(errors='replace') for x in tail.splitlines() if re.search(rb'start/end overlapped|shot mismatch|frame count is bigger|interrupt lost|no Shot|CSIS.*(?:overflow|CRC|ECC)',x,re.I)]
        warning[:]=rows;return not rows
    def check():
        role_guard()
        with log.open('rb') as f:f.seek(startoff);tail=f.read()
        need(not re.search(rb'SysMMU.*(?:PAGE FAULT|fault)|DMA.*(?:page fault|ownership)|CSIS.*(?:overflow|CRC error|ECC error)',tail,re.I),'New CSI/DMA fault')
    prior_sig=signal.getsignal(signal.SIGTERM)
    try:
        if new!=old:level.write_text(' '.join(new)+'\n')
        need(read(level).split()==new,'Console routing failed')
        fd=os.open(dev,os.O_RDWR|os.O_CLOEXEC|os.O_NONBLOCK);v,f=query_fb(fd);off,n,size,_,meta=geometry(v,f);luts=None
        with mmap.mmap(fd,size,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE,offset=0) as mm:
            original=mm[off:off+n];need(len(original)==n,'Short framebuffer')
            try:
                def render(raw):
                    nonlocal luts
                    frame,luts=color_frame(raw,meta,None if len(hashes)%30==0 else luts);need(len(frame)==n,'Color frame size');mm[off:off+n]=frame;snap=mm[off:off+n];need(snap==frame,'Color readback differs');h=hashlib.sha256(snap).hexdigest();hashes.append(h);return h
                scope={'CAP_DIR':out,'MAX_FRAMES':MAX_FRAMES,'LIVE_SECONDS':LIVE_SECONDS,'CHECK':check,'CAN_REQUEUE':requeue,'RENDER':render}
                try:exec(compile(CAPTURE,'color capture','exec'),scope)
                except SystemExit as e:need(e.code==0,'Color capture STOP; see cycle.json')
                r=json.loads((out/'cycle.json').read_text());need(r['rc']==0 and not r['errors'] and r['leader_indices']==r['vc_indices']==list(range(len(hashes))) and len(hashes)>=4,'Capture cleanup/result differs')
                check();requeue();end=time.monotonic()+HOLD
                while time.monotonic()<end:role_guard();time.sleep(.25)
            finally:
                mm[off:off+n]=original;restored=mm[off:off+n];need(restored==original,'Immediate framebuffer restore differs')
            need(query_fb(fd)==(v,f),'Framebuffer mode changed')
    finally:
        try:
            if fd is not None:os.close(fd)
        finally:
            signal.signal(signal.SIGTERM,prior_sig)
            if read(level).split()!=old:level.write_text(' '.join(old)+'\n')
            need(read(level).split()==old and read(ignore)=='N','Console routing restore differs')
    state();env_after();check();requeue()
    scope='BOUNDED_REQUEUE_PASS' if len(hashes)>4 and not warning else 'FINITE_COLOR_ONLY_REQUEUE_HOLD'
    filejson('network-result.json',{'boot':BOOT,'capture':r,'framebuffer_hashes':hashes,'restore_sha256':hashlib.sha256(restored).hexdigest(),'console_before':old,'console_during':new,'console_restored':True,'scope':scope,'elapsed_s':time.monotonic()-before,'requeue_warnings':warning,'physical_hdmi':'OPERATOR_REQUIRED'})
    print('COLOR_SCOPE '+scope,flush=True);print('COLOR_TRIAL_COMPLETE',flush=True)
'''
def build(raw):
    c=capture_source(raw);a=raw.index('\ndef preview_phase(mon):');b=raw.index('\nstate();mon=Monitor()',a);need(a<b,'Target boundary')
    raw=raw[:a]+'\n'+f'CAPTURE={c!r}\nDELAY={DELAY}\nHOLD={HOLD}\nMAX_FRAMES={MAX_FRAMES}\nLIVE_SECONDS={LIVE_SECONDS}\n'+TARGET+raw[b:]
    raw=once(raw,"PREFIX_ID=[157014, 'f5ba421d74f6a1523353e6359a9c0631610065347aeabf6c8f471446af843832']",'PREFIX_ID='+repr(PREFIX))
    compile(raw,'color worker','exec');return raw.encode()

def failure(q,stage,unit,out):
    for name,cmd in {'status':f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus','worker':f'tail -c 12000 {stage}/worker.log','cycle':f'tail -c 12000 {stage}/frames/cycle.json','journal':f'journalctl -b -u {unit} --no-pager -n 30 -o short-monotonic'}.items():
        try:(out/('failure-'+name+'.txt')).write_text(q(cmd,45))
        except Exception as e:(out/('failure-'+name+'.txt')).write_text('EVIDENCE_UNAVAILABLE '+str(e))

def session(out,log,src,k):
    p=P/PREV;prev=types.ModuleType('previous');prev.__file__=str(p);exec(compile(checked(p,PREV_SHA,65536),str(p),'exec'),prev.__dict__)
    net=prev.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
    a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda c,t=45:m.query(a,c,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    need(ov.confirm('COLOR-HDMI','Confirm independent DC power, cooling, physical recovery and FTDI, Minicom closed; ACM attached, HDMI unplugged. Authorize bounded camera/color test, USB cable swap in unchanged Device role and temporary UART info routing (warnings/errors retained). No boot/role/firmware change.'),'Approval absent')
    stage='/run/'+out.name;unit=out.name+'.service';net.jwrite(out/'plan.json',{'boot':BOOT,'source':sha(src),'swap_seconds':DELAY,'live_seconds':LIVE_SECONDS,'hold_seconds':HOLD})
    try:r15.stage_runner(e,q,stage,src);net.launch(q,stage,unit,src)
    except (Exception,KeyboardInterrupt):failure(q,stage,unit,out);raise
    try:net.arm(q,stage)
    except (Exception,KeyboardInterrupt):
        print('ARM unknown. Keep ACM attached, no cable swap/retry/reset.',flush=True);failure(q,stage,unit,out);raise
    print('NOW remove micro USB ACM, connect HDMI; keep DC/FTDI. Move a colored object in camera view. Worker starts after 45 seconds. Wait at least 110 seconds before reconnecting; no USB role change.',flush=True)
    time.sleep(110)
    obs=input('Observation: LIVE-COLOR / COLOR-STILL / LOGIN / BLACK / NO-SIGNAL / OTHER: ').strip().upper();need(obs in ('LIVE-COLOR','COLOR-STILL','LOGIN','BLACK','NO-SIGNAL','OTHER'),'Observation missing; preserve state')
    net.jwrite(out/'operator.json',{'observation':obs})
    print('Remove HDMI and reconnect original micro USB ACM only if board remains safely powered and no fault is observed. No reset.',flush=True)
    need(input('Type ACM-READY after COM12 enumerates, or STOP: ').strip()=='ACM-READY','ACM not confirmed')
    try:
        need(f.native(m,a,d,expected)==BOOT,'Boot changed');rep=net.collect(q,promote,e,off,stage,unit,out,env,'COLOR_TRIAL_COMPLETE')
    except Exception:
        failure(q,stage,unit,out);raise
    need((out/'kernel.kmsg').read_bytes().startswith(k),'Log prefix differs');base.records((out/'kernel.kmsg').read_bytes());need(rep['boot']==BOOT and rep['scope'] in ('BOUNDED_REQUEUE_PASS','FINITE_COLOR_ONLY_REQUEUE_HOLD') and rep['console_restored'] is True and f.native(m,a,d,expected)==BOOT,'Result/boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    net.note('COLOR_RESULT '+rep['scope']+' frames='+str(len(rep['framebuffer_hashes']))+' physical_observation='+obs)

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');out=P/('e850-color-live-trial-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();rc=0
    with (out/'session.log').open('xb') as log:
        try:raw,k=prior(P);src=build(raw);session(out,log,src,k)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve state; no retry/reset';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file() and not p.is_symlink():z.write(p,p.relative_to(out).as_posix())
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD: '+str(dst),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

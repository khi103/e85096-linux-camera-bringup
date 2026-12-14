#!/usr/bin/env python3
"""Fresh-boot recovery, bounded camera-to-framebuffer preview and WLAN scan.
Reuse the exact prior controller and finite capture. No USB role change, reboot,
Bluetooth activation, persistent boot service change or continuous requeue.
"""
import hashlib, io, json, os, re, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
NET_SHA='54ea526d56d608b80f6387f2b6431755155b892aa373134ac36fc08959e52883'
FINITE_SHA='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
OLD='fbfe06e8-c234-43cc-a10b-9bd4b3795326'
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def load_net():
    p=P/'e850-network-functional.py';need(p.is_file() and not p.is_symlink(),'Previous network controller missing');b=p.read_bytes();need(sha(b)==NET_SHA,'Previous network controller changed');m=types.ModuleType('network');m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m

def preview_source(net,h,f,promote,base,expected,mf,required,manifest,prof,k,core,mods,wlan):
    s=net.source(f,promote,base,expected,mf,required,manifest,prof,k,core,mods,wlan,'wifi').decode()
    need(sha(FINITE)==FINITE_SHA,'Exact finite program changed')
    code='\nFINITE='+repr(FINITE)+'\n'+h.DISPLAY.split('\ndef pattern_io(',1)[0]+'\n'+PREVIEW
    s=f.once(s,'\nstate();mon=Monitor()',code+'\nstate();mon=Monitor()')
    s=f.once(s,'    state();mon.drain();wifi_phase(mon)','    state();mon.drain();preview_phase(mon)')
    compile(s,'preview target','exec');return s.encode()
PREVIEW=r'''
def preview_phase(mon):
    import array
    check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM role changed')
    # No changes to the original V4L2 app, buffers, ioctls or requeue policy.
    need(hashlib.sha256(FINITE).hexdigest()==''' + repr(FINITE_SHA) + r''','Finite source identity');p=STAGE/'finite.py';out=STAGE/'frames';out.mkdir()
    with p.open('xb') as f:f.write(FINITE)
    wait_arm(mon);guard(mon);state();cmd(mon,['/usr/bin/python3','-I',p,out],45);state();guard(mon)
    r=json.loads((out/'cycle.json').read_text());need(r['rc']==0 and not r['errors'] and r['leader_indices']==r['vc_indices']==list(range(4)) and len(r['frames'])==4,'Capture result differs')
    need(len(set(x['pixel_sha256'] for x in r['frames']))==4,'Duplicate pixels')
    images=[]
    for i,m in enumerate(r['frames']):
        need(m['name']==f'frame_{i}.raw','Frame path differs');b=(out/m['name']).read_bytes();need(len(b)==768000 and hashlib.sha256(b).hexdigest()==m['sha256'] and hashlib.sha256(b[:614400]).hexdigest()==m['pixel_sha256'] and not any(b[614400:]),'RAW identity/format differs')
        a=array.array('H');a.frombytes(b[:614400]);need(sys.byteorder=='little' and max(a)<=1023,'RAW10 invalid');images.append(bytes(v>>2 for v in a))
    # New display-only path: centered 2x grayscale preview, after safe drain.
    # Not a continuous stream, debayered color, or physical HDMI observation.
    dev=P('/dev/fb0');st=dev.stat();need(dev.is_char_device() and read('/sys/class/graphics/fb0/dev')==str(os.major(st.st_rdev))+':'+str(os.minor(st.st_rdev)),'Framebuffer identity differs')
    fd=os.open(dev,os.O_RDWR|os.O_CLOEXEC|os.O_NONBLOCK);hashes=[]
    try:
        v,f=query_fb(fd);off,n,size,_,meta=geometry(v,f);alpha=255 if meta['bitfields'][3][1] else 0
        lut=[bytes([i,i,i,alpha])*2 for i in range(256)];pad=b'\0'*(320*4);black=b'\0'*(1920*4)
        with mmap.mmap(fd,size,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE,offset=0) as mm:
            original=mm[off:off+n];need(len(original)==n,'Short framebuffer');guard(mon)
            try:
                for img in images:
                    rows=[pad+b''.join(lut[x] for x in img[i:i+640])+pad for i in range(0,len(img),640)]
                    frame=black*60+b''.join(x+x for x in rows)+black*60;need(len(frame)==n,'Frame extent');guard(mon);mm[off:off+n]=frame
                    snap=mm[off:off+n];need(snap==frame,'Preview readback differs');hashes.append(hashlib.sha256(snap).hexdigest());pause(mon,.3)
            finally:
                mm[off:off+n]=original;restored=mm[off:off+n];need(restored==original,'Immediate framebuffer restore differs')
            need(query_fb(fd)==(v,f),'Framebuffer geometry changed')
    finally:os.close(fd)
    state();env_after();guard(mon);filejson('network-result.json',{'boot':BOOT,'capture':r,'preview_frame_hashes':hashes,'restore_sha256':hashlib.sha256(restored).hexdigest(),'scope':'four fresh frames, grayscale framebuffer memory readback, not continuous or physical HDMI/desktop'});print('CAMERA_FRAMEBUFFER_PREVIEW_COMPLETE',flush=True)
'''
def session(result,log):
    net=load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA)
    prior=net.checked(P/net.POWER,net.POWER_SHA,300000)
    _,_,mods,wlan=net.inputs(net.checked(P/net.READYZIP,net.READY_SHA,10000),prior,net.checked(P/net.GRAPH,net.GRAPH_SHA,4*1024*1024))
    ready=net.load(net.READY_HELPER,net.READY_HELPER_SHA);ready.inputs(net.checked(P/net.SOURCE,net.SOURCE_SHA,600000),prior)
    b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
    a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda c,t=45:m.query(a,c,t)
    boot=f.native(m,a,d,expected,oldboot=OLD);ctl.samples(m,a,d);ctl.faults(m,a,d)
    files=power.boot_files(b,h,ctx,ops)
    with zipfile.ZipFile(io.BytesIO(prior)) as zz:need(json.loads(zz.read('installed-plan.json'))=={n:power.ident(v) for n,v in files.items()},'Installed HDMI plan differs')
    stage='/run/'+result.name+'-recovery';src=power.post_source(h,promote,ins,base,expected,mf,required,manifest,prof,boot,files);resp=ins.run_code(e,q,r15,stage,src,timeout=240)
    rows=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',resp);rc=re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',resp);need(len(rows)==len(rc)==1,'Recovery evidence missing');raw=promote.read_file(e,q,stage+'/result.zip',result/'recovery.zip',int(rows[0][0]),rows[0][1])
    with zipfile.ZipFile(io.BytesIO(raw)) as zz:
        need(zz.testzip() is None and len(zz.namelist())==len(set(zz.namelist())),'Recovery CRC');report=json.loads(zz.read('result.json'));need(report['rc']==int(rc[0])==0 and report['boot']==boot,'Recovery guard STOP');k=zz.read('kernel.kmsg');core=report['core_prefix'];base.records(k);need(all(power.ident(k[:v[0]])==v for v in (core,report['bridge_prefix'])) and zz.read('boot1-env.bin')==env,'Fresh log/env mismatch');b.verify_bridge(json.loads(zz.read('hdmi-result.json')))
    # A real reset occurred; retain journal replay evidence and reject storage errors.
    msg=k.decode(errors='replace');need(not re.search(r'EXT4-fs error|EXT4-fs.*(?:aborted journal|remounting filesystem read-only)|Buffer I/O error|blk_update_request.*I/O error',msg,re.I),'Storage error after reset')
    need(f.native(m,a,d,expected)==boot,'Recovery native state changed');net.BOOT=boot;net.note('RECOVERY_PASS; keep USB ACM attached; no role change')
    for mode,approval,marker in [('preview','PREVIEW','CAMERA_FRAMEBUFFER_PREVIEW_COMPLETE'),('wifi','WIFI-SCAN','WLAN_SCAN_PHASE_COMPLETE')]:
        desc=('One finite 4-frame capture and temporary grayscale framebuffer readback, restore existing pixels; HDMI remains unplugged. No continuous streaming or desktop.' if mode=='preview' else 'Install exact board firmware in new paths, reviewed WLAN modules and one passive AP scan. No credentials, BT, boot service or role change.')
        if not ov.confirm(approval,desc+' Keep ACM, DC, cooling and recovery. Enter to skip.'):
            net.jwrite(result/(mode+'-status.json'),{'status':'SKIPPED'});continue
        stage='/run/'+result.name+'-'+mode;unit=result.name+'-'+mode+'.service';dest=result/mode;dest.mkdir();src=(preview_source(net,h,f,promote,base,expected,mf,required,manifest,prof,k,core,mods,wlan) if mode=='preview' else net.source(f,promote,base,expected,mf,required,manifest,prof,k,core,mods,wlan,'wifi'));net.jwrite(dest/'plan.json',{'source':sha(src),'boot':boot});r15.stage_runner(e,q,stage,src);net.launch(q,stage,unit,src);net.arm(q,stage)
        end=time.monotonic()+210
        while time.monotonic()<end:
            tt=q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30)
            if off.terminal(off.status(tt)):break
            time.sleep(5)
        rep=net.collect(q,promote,e,off,stage,unit,dest,env,marker);k2=(dest/'kernel.kmsg').read_bytes();need(k2.startswith(k),'Log prefix differs');base.records(k2);need(rep.get('boot')==boot and f.native(m,a,d,expected)==boot,'Boot differs');ctl.samples(m,a,d);ctl.faults(m,a,d);k=k2;net.note(mode.upper()+' '+json.dumps(rep,sort_keys=True))
def main():
    net=load_net();need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');result=P/('e850-recovered-preview-wlan-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; keep ACM, no retry/reset';net.note(msg);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.rglob('*')):
            if p.is_file() and not p.is_symlink():z.write(p,p.relative_to(result).as_posix())
    with zipfile.ZipFile(out) as z:need(z.testzip() is None,'Result CRC')
    net.note('UPLOAD: '+str(out));return rc

FINITE=b'import ctypes, fcntl, mmap, os, select, signal, struct, sys, time, json\nfrom pathlib import Path\nheap=os.open(\'/dev/dma_heap/system-uncached\',os.O_RDWR)\nVIDIOC_S_FMT = 0xc0d05605\n\nVIDIOC_REQBUFS = 0xc0145608\n\nVIDIOC_QUERYBUF = 0xc0585609\n\nVIDIOC_QBUF = 0xc058560f\n\nVIDIOC_DQBUF = 0xc0585611\n\nVIDIOC_STREAMON = 0x40045612\n\nVIDIOC_STREAMOFF = 0x40045613\n\nVIDIOC_S_INPUT = 0xc0045627\n\nVIDIOC_S_CTRL = 0xc008561c\n\nCID_IS_S_STREAM = 0x009a0000 | 0x1000 | 14\n\nCID_IS_S_SENSOR_SIZE = 0x009a0000 | 0x1000 | 69\n\nTYPE_CAPTURE, TYPE_OUTPUT = 9, 10\n\nMEMORY_DMABUF = 4\n\nPIX_FMT_SBGGR10 = 0x30314742\n\nINPUT = (1 << 16) | (2 << 8) | 1\n\nVID_SS1, VID_SS1VC0 = 2, 114\n\nSHOT_MAGIC = 0x92345678\n\nSHOT_MAGIC_OFFSET = 0xb38 + 0xbc98\n\nNODE_GROUP = 0x58\n\nNODE_SIZE = 0x30\n\nDMA_HEAP_IOCTL_ALLOC = 0xc0184800\n\ndef log(msg):\n    up = open(\'/proc/uptime\').read().split()[0]     # same clock as dmesg, roughly\n    print(\'[%8s] %s\' % (up, msg), flush=True)\n\ndef heap_alloc(size, h=heap):\n    d = bytearray(24)\n    struct.pack_into(\'QII\', d, 0, (size + 4095) & ~4095, 0, os.O_RDWR | os.O_CLOEXEC)\n    fcntl.ioctl(h, DMA_HEAP_IOCTL_ALLOC, d)\n    return struct.unpack_from(\'I\', d, 8)[0]\n\nclass Node:\n    def __init__(self, path, btype, name):\n        self.fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)\n        self.type, self.name, self.bufs = btype, name, []\n\n    def s_input(self, value):\n        fcntl.ioctl(self.fd, VIDIOC_S_INPUT, struct.pack(\'I\', value))\n\n    def s_fmt(self, w, h):\n        # struct v4l2_format: type, union @8 = v4l2_pix_format_mplane (w h pixfmt field colorspace ...)\n        fmt = bytearray(208)\n        struct.pack_into(\'I\', fmt, 0, self.type)\n        struct.pack_into(\'5I\', fmt, 8, w, h, PIX_FMT, 1, 0)\n        fcntl.ioctl(self.fd, VIDIOC_S_FMT, fmt)\n\n    def buffer(self, index, planes, n):\n        # struct v4l2_buffer (arm64): index type bytesused flags field | timestamp @24 | timecode @40 |\n        # sequence @56 memory @60 | m.planes @64 | length @72 | ... 88 bytes\n        b = bytearray(88)\n        struct.pack_into(\'2I\', b, 0, index, self.type)\n        struct.pack_into(\'I\', b, 60, MEMORY_DMABUF)\n        struct.pack_into(\'Q\', b, 64, ctypes.addressof(ctypes.c_char.from_buffer(planes)))\n        struct.pack_into(\'I\', b, 72, n)\n        return b\n\n    def reqbufs(self, count, h=heap):\n        req = bytearray(20)\n        struct.pack_into(\'3I\', req, 0, count, self.type, MEMORY_DMABUF)\n        fcntl.ioctl(self.fd, VIDIOC_REQBUFS, req)\n        n = struct.unpack_from(\'I\', req, 0)[0]\n        probe = bytearray(64 * 8)               # struct v4l2_plane is 64 bytes\n        qb = self.buffer(0, probe, 8)\n        fcntl.ioctl(self.fd, VIDIOC_QUERYBUF, qb)\n        self.nplanes = struct.unpack_from(\'I\', qb, 72)[0]\n        self.lengths = [struct.unpack_from(\'I\', probe, p * 64 + 4)[0] for p in range(self.nplanes)]\n        for i in range(n):\n            planes = []\n            for length in self.lengths:\n                # 2x headroom: the CSIS WDMA wrote ~1 KiB past a 640x480 RAW10 plane\n                # ("SysMMU WRITE PAGE FAULT" just after the buffer); the IOMMU maps the whole dma-buf\n                size = length * 2\n                dfd = heap_alloc(size, h)\n                planes.append((dfd, mmap.mmap(dfd, size, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE)))\n            self.bufs.append(planes)\n        log(\'%s: %d buffers, %d plane(s) %s\' % (self.name, n, self.nplanes, self.lengths))\n\n    def qbuf(self, i):\n        pl = bytearray(64 * self.nplanes)       # must stay alive during the ioctl (holds its address)\n        for p, (dfd, _) in enumerate(self.bufs[i]):\n            struct.pack_into(\'IIi\', pl, p * 64, self.lengths[p], self.lengths[p], dfd)  # bytesused length m.fd\n        fcntl.ioctl(self.fd, VIDIOC_QBUF, self.buffer(i, pl, self.nplanes))\n\n    def dqbuf(self):\n        pl = bytearray(64 * self.nplanes)\n        b = self.buffer(0, pl, self.nplanes)\n        fcntl.ioctl(self.fd, VIDIOC_DQBUF, b)\n        return struct.unpack_from(\'I\', b, 0)[0], struct.unpack_from(\'I\', b, 12)[0], struct.unpack_from(\'I\', pl, 0)[0]\n\n    def stream(self, on):\n        fcntl.ioctl(self.fd, VIDIOC_STREAMON if on else VIDIOC_STREAMOFF, struct.pack(\'I\', self.type))\n\ndef node_entry(meta, off, vid, w, h):\n    struct.pack_into(\'2I4I4I2I\', meta, off, vid, 1, 0, 0, w, h, 0, 0, w, h, PIX_FMT, PIX_BITS)\n\nimport array, hashlib, sys\n\ndef raw_metrics(b):\n    if len(b)!=768000:raise RuntimeError(\'Unexpected full DMA allocation\')\n    pixel=b[:614400];tail=b[614400:];a=array.array(\'H\');a.frombytes(pixel)\n    if sys.byteorder!=\'little\':a.byteswap()\n    lo=min(a);hi=max(a)\n    if hi>1023 or hi==lo or any(tail) or b[:4096]==b\'\\x5a\'*4096:raise RuntimeError(\'RAW payload/marker/headroom invalid\')\n    return {\'size\':len(b),\'sha256\':hashlib.sha256(b).hexdigest(),\'pixel_sha256\':hashlib.sha256(pixel).hexdigest(),\'min\':lo,\'max\':hi,\'mean\':sum(a)/len(a)}\n\nPIX_FMT=PIX_FMT_SBGGR10;PIX_BITS=10\nout=Path(sys.argv[1]);n=4\nneed=lambda v,s: None if v else (_ for _ in ()).throw(RuntimeError(s))\nldr=vc=None;active=[];started=False;frames=[];ldone=set();vdone=set();errors=[];rc=1\n# A monitor-triggered SIGTERM should attempt the same bounded userspace cleanup,\n# not silently abandon stream state. Parent retains its existing hard timeout.\ndef interrupted(sig,frame):raise RuntimeError(\'Capture interrupted by monitor/host\')\nsignal.signal(signal.SIGTERM,interrupted)\ntry:\n    ldr=Node(\'/dev/video102\',TYPE_OUTPUT,\'ss1 (leader)\');ldr.s_input(INPUT)\n    fcntl.ioctl(ldr.fd,VIDIOC_S_CTRL,struct.pack(\'Ii\',CID_IS_S_SENSOR_SIZE,(640<<16)|480));ldr.s_fmt(640,480)\n    vc=Node(\'/dev/video214\',TYPE_CAPTURE,\'ss1vc0\');vc.s_input(0);vc.s_fmt(640,480)\n    ldr.reqbufs(n);vc.reqbufs(n)\n    seen_fds=set()\n    for node in (ldr,vc):\n        need(node.nplanes==2 and node.lengths==[384000,51200] and len(node.bufs)==n,\'Unexpected requested image/metadata plane contract \'+node.name)\n        for planes in node.bufs:\n            need(len(planes)==2,\'Unexpected mapped plane count \'+node.name)\n            for (fd,mp),length in zip(planes,node.lengths):\n                need(isinstance(fd,int) and fd>=0 and fd not in seen_fds and len(mp)==2*length,\'Invalid DMA buffer ownership/allocation \'+node.name)\n                seen_fds.add(fd)\n    need(0<=SHOT_MAGIC_OFFSET and SHOT_MAGIC_OFFSET+4<=ldr.lengths[1] and NODE_GROUP+2*NODE_SIZE<=ldr.lengths[1],\'Leader metadata layout exceeds advertised plane\')\n    print(\'CAMERA_BUFFER_PLANES_PASS leader=[384000,51200] vc0=[384000,51200] buffers=4 each\',flush=True)\n    for i in range(n):\n        meta=ldr.bufs[i][-1][1];need(len(meta)>=SHOT_MAGIC_OFFSET+4,\'Leader metadata too short\')\n        meta[SHOT_MAGIC_OFFSET:SHOT_MAGIC_OFFSET+4]=struct.pack(\'<I\',SHOT_MAGIC)\n        node_entry(meta,NODE_GROUP,VID_SS1,640,480);node_entry(meta,NODE_GROUP+NODE_SIZE,VID_SS1VC0,640,480)\n        vc.bufs[i][0][1][:4096]=b\'\\x5a\'*4096\n    vc.stream(True);active.append(vc);print(\'VC0_STREAMON_RC0\',flush=True)\n    ldr.stream(True);active.append(ldr);print(\'LEADER_STREAMON_RC0\',flush=True)\n    for i in range(n):\n        vc.qbuf(i);ldr.qbuf(i);print(\'PAIR_QUEUED\',i,flush=True)\n        if not started:\n            started=True;fcntl.ioctl(ldr.fd,VIDIOC_S_CTRL,struct.pack(\'Ii\',CID_IS_S_STREAM,1));print(\'SENSOR_STREAMON_RC0\',flush=True)\n        end=time.monotonic()+8\n        while i not in vdone or i not in ldone:\n            need(time.monotonic()<end,\'Pair drain timed out; no requeue/retry\')\n            r,w,_=select.select([vc.fd] if i not in vdone else [],[ldr.fd] if i not in ldone else [],[],0.1)\n            if ldr.fd in w:\n                try:idx,flags,used=ldr.dqbuf()\n                except BlockingIOError:pass\n                else:\n                    print(\'LEADER_DQBUF\',idx,hex(flags),used,flush=True)\n                    need(idx==i and idx not in ldone and not flags&0x40,\'Invalid/error leader completion\');ldone.add(idx)\n            if vc.fd in r:\n                try:idx,flags,used=vc.dqbuf()\n                except BlockingIOError:pass\n                else:\n                    print(\'VC0_DQBUF_STATUS\',idx,hex(flags),used,flush=True)\n                    need(idx==i and idx not in vdone and not flags&0x40,\'Invalid/error VC0 completion\');vdone.add(idx)\n                    b=vc.bufs[idx][0][1][:];f=out/f\'frame_{len(frames)}.raw\';f.write_bytes(b);m=raw_metrics(b);m.update(name=f.name,buffer=idx,flags=flags,bytesused=used);frames.append(m);print(\'VC0_DQBUF\',idx,hex(flags),used,m[\'sha256\'],flush=True)\n            if not r and not w:time.sleep(0.01)\n    need(len({f[\'pixel_sha256\'] for f in frames})==n,\'Duplicate RAW pixel payloads\');rc=0\nexcept BaseException as e:\n    errors.append(str(e));print(\'CAPTURE_ERROR\',e,flush=True)\nfinally:\n    if started:\n        try:fcntl.ioctl(ldr.fd,VIDIOC_S_CTRL,struct.pack(\'Ii\',CID_IS_S_STREAM,0));print(\'SENSOR_STREAMOFF_RC0\',flush=True)\n        except BaseException as e:errors.append(\'Sensor stream-off: \'+str(e))\n    for node,label in ((ldr,\'LEADER\'),(vc,\'VC0\')):\n        if node in active:\n            try:node.stream(False);print(label+\'_STREAMOFF_RC0\',flush=True)\n            except BaseException as e:errors.append(label+\' STREAMOFF: \'+str(e))\n    for node in (ldr,vc):\n        if node is not None:\n            try:os.close(node.fd)\n            except BaseException as e:errors.append(\'Node close: \'+str(e))\n            for planes in node.bufs:\n                for fd,mp in planes:\n                    try:mp.close();os.close(fd)\n                    except BaseException as e:errors.append(\'DMABUF close: \'+str(e))\n    os.close(heap)\n    if errors:rc=1\n    (out/\'cycle.json\').write_text(json.dumps({\'rc\':rc,\'frames\':frames,\'leader_indices\':sorted(ldone),\'vc_indices\':sorted(vdone),\'errors\':errors},sort_keys=True))\n    for e in errors:print(\'CAPTURE_ERROR\',e,flush=True)\nif rc==0:print(\'FINITE_PAIRED_DRAIN_AND_STREAMOFF_PASS\',flush=True)\nsys.exit(rc)\n'
if __name__=="__main__":
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print("STOP:",ex,flush=True);sys.exit(1)

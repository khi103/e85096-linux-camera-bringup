#!/usr/bin/env python3
"""Bounded HDMI visible-pattern acceptance on the verified restored Debian boot.
Temporary framebuffer memory only; no mode setting, pan, module/boot/env writes.
"""
import hashlib,io,json,os,re,sys,time,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OV='e850-ov-functional-trial.py'; OV_SHA='a2b8ea0022de142d841266585a31d259f86d2a2c2cea7ec5c0d781b0c342d314'
LIVE='e850-live-data-path.py'; LIVE_SHA='1a48899c12d01a95e9d8507ed942eecbf41865d355759e9b7871820c8df9f3f5'
PRIOR='e850-ov-trial-20261214-102652-23fe7c.zip'; PRIOR_SHA='ba3e4186c837a7d09b56dc5594cb0d46179c53a380ad44efba5a0cc2205f1e84'
START_SHA='51decd80af407dcc2aaccd77cad67d22659ed4c45d1ae728dbd4f46c0d79e025'
ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
BOOT='0f17b843-7f51-4f84-aedb-c75ae26c0988'; LAST=1826

def need(v,msg):
    if not v:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,cap):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Hash differs '+str(p));return b
def load(p,h):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h,65536),str(p),'exec'),m.__dict__);return m

def previous(raw,expected):
    need(sha(raw)==PRIOR_SHA,'Prior OV archive identity differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names={'after-boot1-env.bin','before-boot1-env.bin','capture-outcome.json','restore-uart.log','restored-boot.json','restored-service.zip','session.log','target-result.zip','trial-boot.json','trial-uart.log'}
        need(len(z.namelist())==len(names) and set(z.namelist())==names and z.testzip() is None,'OV archive inventory/CRC')
        env=z.read('after-boot1-env.bin');need(len(env)==131072 and sha(env)==ENV_SHA and env==z.read('before-boot1-env.bin'),'Prior saved environment differs')
        need(json.loads(z.read('restored-boot.json'))=={'boot':BOOT,'args':expected},'Restored boot differs')
        need(json.loads(z.read('capture-outcome.json'))['restore_ready'] is True,'Previous restore not authorized')
        s=z.read('session.log').decode(errors='replace');need('DEFAULT_GUARD_PASS' in s.splitlines() and not any(x.startswith('STOP:') for x in s.splitlines()),'Previous saved guard STOP')
        with zipfile.ZipFile(io.BytesIO(z.read('restored-service.zip'))) as t:
            need(t.testzip() is None and len(t.namelist())==3 and set(t.namelist())=={'e850-platform-startup.kmsg','e850-platform-startup.log','result.json'},'Restored service archive invalid')
            need(json.loads(t.read('result.json'))=={'boot':BOOT,'rc':0,'service':{'ActiveState':'active','ConditionResult':'yes','ExecMainStatus':'0','Result':'success','SubState':'exited'}},'Previous saved service failed')
            k=t.read('e850-platform-startup.kmsg')
    need(len(k)==146651 and sha(k)==START_SHA and [int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k)]==list(range(LAST+1)),'Restored startup prefix differs')
    return k

DISPLAY=r'''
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
def pattern_io(mm,off,n,pattern,guard,hold=20):
    original=mm[off:off+n];need(len(original)==n and len(pattern)==n,'Short mapping/pattern')
    guard()
    try:
        mm[off:off+n]=pattern;need(mm[off:off+n]==pattern,'Framebuffer pattern readback differs')
        print('HDMI_RGB_PATTERN_ACTIVE; observe red, green, blue vertical bars',flush=True)
        end=time.monotonic()+hold
        while time.monotonic()<end:guard();time.sleep(.25)
    finally:
        mm[off:off+n]=original;need(mm[off:off+n]==original,'Original framebuffer restoration failed')
    return {'original_sha256':hashlib.sha256(original).hexdigest(),'pattern_sha256':hashlib.sha256(pattern).hexdigest(),'restored_sha256':hashlib.sha256(mm[off:off+n]).hexdigest(),'memory_readback':'PASS','hold_seconds':hold}
def display(mon):
    dev=P('/dev/fb0');st=dev.stat();need(dev.is_char_device() and read('/sys/class/graphics/fb0/dev')==str(os.major(st.st_rdev))+':'+str(os.minor(st.st_rdev)),'Framebuffer identity differs')
    for n in ('13060000.decon_f','13070000.dsim'):need((P('/sys/bus/platform/devices')/n/'driver').is_symlink(),'Display platform binding absent '+n)
    def guard():mon.drain();temps()
    guard();fd=os.open(dev,os.O_RDWR|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        v,f=query_fb(fd);off,n,size,pattern,meta=geometry(v,f)
        # Existing driver maps the DMA buffer at offset zero. Never access physical/MMIO addresses.
        with mmap.mmap(fd,size,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ|mmap.PROT_WRITE,offset=0) as mm:
            meta.update(pattern_io(mm,off,n,pattern,guard))
        v2,f2=query_fb(fd);need(v==v2 and f==f2,'Framebuffer geometry changed during test')
    finally:os.close(fd)
    guard();return meta
'''

def target(f,promote,base,expected,mf,required,manifest,prof,k):
    promote.LAST=LAST;promote.KMSG_SHA=START_SHA
    src=f.saved_guard(promote,base,expected,mf,required,manifest,prof,k,BOOT).decode()
    anchor='\nstate();mon=Monitor()';src=f.once(src,anchor,'\n'+DISPLAY+anchor)
    old="    state();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)"
    new="""    state();mon.drain()
    result=display(mon)
    state();mon.drain()
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1','Boot1 RO changed')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as ef: need(hashlib.sha256(ef.read(131072)).hexdigest()==ENV_SHA,'Saved environment differs')
    print('HDMI_RESULT '+json.dumps(result,sort_keys=True),flush=True)
    print('HDMI_FRAMEBUFFER_PHASE_PASS; operator observation required',flush=True)"""
    src=f.once(src,old,new);compile(src,'HDMI target','exec');return src.encode()

def session(result,log):
    ov=load(P/OV,OV_SHA);live=load(P/LIVE,LIVE_SHA);f,ctx=ov.context();z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    k=previous(checked(P/PRIOR,PRIOR_SHA,4*1024*1024),expected)
    source=(live.BASE/'vendor-src').resolve(strict=True);contract=live.fb_source(live.checked(source/live.DPU/'decon_core.c',live.FB_CORE_SHA),live.checked(source/live.DPU/'decon_dsi.c',live.FB_DSI_SHA),live.checked(live.BASE/'build/.config',live.CFG_SHA))
    code=target(f,promote,base,expected,mf,required,manifest,prof,k);a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    need(ov.confirm('HDMI-TEST','HDMI monitor connected and input selected, cooling, exclusive UART/ACM, independent hardware recovery available. Authorize one 20-second temporary framebuffer RGB pattern, automatic memory restore; no mode change or reboot. Look at the monitor throughout.'),'HDMI approval absent')
    a.host_guard();r20.uart_preflight(ctl,a);need(f.native(m,a,d,expected)==BOOT,'Restored boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    stage='/run/'+result.name;print('Watch the HDMI monitor for red/green/blue bars.',flush=True)
    out=ins.run_code(e,q,r15,stage,code,timeout=150)
    # Archive the exact target response even if the test fails; no retry.
    (result/'target-response.txt').write_text(out,encoding='utf-8');ins.assert_rc(out,'HDMI_FRAMEBUFFER_PHASE_PASS;')
    rows=re.findall(r'(?m)^HDMI_RESULT (.+)$',out);need(len(rows)==1,'Missing target result');rj=json.loads(rows[0]);need(rj['memory_readback']=='PASS' and rj['original_sha256']==rj['restored_sha256'],'Frame restoration proof missing')
    rj['source_contract']=contract
    obs=input('Monitor observation: RGB (all three bars), BLACK, NO-SIGNAL, OTHER, NOT-SEEN: ').strip().upper()
    if obs not in ('RGB','BLACK','NO-SIGNAL','OTHER','NOT-SEEN'):obs='NOT-SEEN'
    rj['operator_observation']=obs;rj['physical_hdmi']='PASS' if obs=='RGB' else 'NOT_ESTABLISHED';(result/'hdmi-result.json').write_text(json.dumps(rj,indent=2,sort_keys=True)+'\n')
    # Use existing bounded readback of the newly collected continuous kernel log.
    meta=q('stat -c %s '+stage+'/kernel.kmsg; sha256sum '+stage+'/kernel.kmsg',30)
    sizes=re.findall(r'(?m)^(\d+)\s*$',meta);hashes=re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',meta);need(len(sizes)==len(hashes)==1,'Kernel log metadata missing')
    raw=promote.read_file(e,q,stage+'/kernel.kmsg',result/'kernel.kmsg',int(sizes[0]),hashes[0]);need(raw.startswith(k),'Restored startup log prefix changed');base.records(raw)
    print('HDMI_HOST_VERIFIED; physical '+rj['physical_hdmi'],flush=True)

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run only')
    result=P/('e850-hdmi-output-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve state, no retry/reboot';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as zz:
        for p in sorted(result.iterdir()):
            if p.is_file() and not p.is_symlink():zz.write(p,p.name)
    print('UPLOAD ONLY '+str(out),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,file=sys.stderr);sys.exit(1)

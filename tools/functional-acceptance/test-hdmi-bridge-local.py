#!/usr/bin/env python3
"""Local-only regression replay; no real I2C, WSL, serial or framebuffer writes."""
import collections,contextlib,importlib.util,io,json,os,pathlib,re,struct,subprocess,tempfile,types,zipfile
P=pathlib.Path('/mnt/data');H=P/'hdmi-prepare'
def load(p):
    s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load(P/'e850-hdmi-bridge.py');raw=(P/m.REF).read_bytes();ops=m.parse_reference(raw);off=(P/m.OFF).read_bytes();a=m.adapted(off,ops);o=a.old();f=load(H/'e850-functional-preflight.py');p=load(H/'e850-promote-platform-default.py');base=load(H/'e850-platform-acceptance.py')
# Independently replay only the pinned reference operation block in a local
# shell with entirely fake w/r/regs/sleep, never its real sysfs/I2C commands.
s=raw.decode();seq=s.split('# lt8912_write_init_config:',1)[1].split('\n',1)[1].split('hpd=$(( $(r $MAIN 0xc1) & 0x80 ))',1)[0]
stub='''set -e
MAIN=0x48; DSI=0x49
w() { printf 'W %s %s %s\\n' "$1" "$2" "$3"; }
r() { printf '0x00\\n'; }
regs() { page=$1; shift; while [ $# -ge 2 ]; do w "$page" "$1" "$2"; shift 2; done; }
sleep() { printf 'S %s\\n' "$1"; }
'''
ref=[]
for line in subprocess.check_output(['/bin/sh','-c',stub+seq],text=True,timeout=5).splitlines():
    t=line.split();ref.append(('sleep',20) if t[0]=='S' else ('write',*(int(v,0) for v in t[1:])))
assert ref==[('write',*x[1:]) if x[0]=='or' else x for x in ops] and len(ref)==116
z=zipfile.ZipFile(P/o.PRIOR);expected=json.loads(z.read('restored-boot.json'))['args'];k0=o.previous((P/o.PRIOR).read_bytes(),expected);k=m.latest(k0,(P/m.PRIOR).read_bytes());code=a.worker_source(o,f,p,base,expected,{},['fimc_is'],{}, {'boot_files':[]},k);compile(code,'target','exec');s=code.decode();assert s.index('backup();need')<s.index('    bridge_preflight(mon)')<s.index('    await_swap(mon)')<s.index('    bridge=program_bridge(mon)')<s.index('    result=display(mon)')<s.index("result[\"bridge\"]=bridge")
assert m.KMSG_SHA in s and o.START_SHA in s and m.REF_SHA in s and a.WAIT==150
class Clock:
    def __init__(self):self.t=0
    def monotonic(self):return self.t
    def sleep(self,v):self.t+=v
class Mock:
    def __init__(self,mode):self.mode=mode;self.calls=[];self.reg={(72,0):18,(72,1):178,(72,0xc1):128,(72,0xab):0x40,(72,0xb2):0x20};self.clock=Clock()
    def run(self,args,**kw):
        assert '-f' not in args and args[1:3]==['-y','1'] and args[-1]=='b' and kw['timeout']==3
        r=args[0]=='get';addr,reg=map(lambda x:int(x,16),args[3:5]);self.calls.append(args);self.clock.t+=.01
        if self.mode=='badid' and r and reg==1:return types.SimpleNamespace(returncode=0,stdout='0x00\n',stderr='')
        if self.mode=='badread' and len(self.calls)==3:return types.SimpleNamespace(returncode=0,stdout='oops\n',stderr='')
        if self.mode=='io' and len(self.calls)==10:return types.SimpleNamespace(returncode=1,stdout='',stderr='EIO')
        if self.mode=='mode' and r and len(self.calls)>119 and reg==0xab:return types.SimpleNamespace(returncode=0,stdout='0x00\n',stderr='')
        if self.mode=='slow':self.clock.t+=5
        if not r:self.reg[addr,reg]=int(args[5],16)
        v=self.reg.get((addr,reg),0)
        return types.SimpleNamespace(returncode=0,stdout=f'0x{v:02x}\n' if r else '',stderr='')
for mode in ('good','badid','badread','io','mode','slow','thermal'):
    q=Mock(mode);ns={'subprocess':q,'time':q.clock,'need':m.need,'re':re,'BRIDGE_REF_SHA':m.REF_SHA};exec(m.BRIDGE,ns)
    def guard():
        if mode=='thermal' and len(q.calls)>=8:raise RuntimeError('temperature STOP')
    try:
        with contextlib.redirect_stdout(io.StringIO()):r=ns['bridge_transfer']('1',['get','set'],ops,guard)
        assert mode=='good';assert r['writes']==115 and r['transactions']==123 and r['hpd_after'] and m.verify_bridge({'bridge':r})==r
        actual=[('write',int(x[3],16),int(x[4],16),int(x[5],16)) for x in q.calls if x[0]=='set'];assert len(actual)==115
        # The actual RMW writes preserve the bits read, rather than clobbering.
        assert actual[sum(x[0]=='write' for x in ops[:ops.index(('or',72,171,3))])]==('write',72,171,0x43)
    except RuntimeError:
        assert mode!='good'
        if mode in ('badid','badread'):assert not any(x[0]=='set' for x in q.calls)
        if mode=='io':assert len(q.calls)==10
for name,fun in [('reference',lambda:m.parse_reference(raw+b'\n')),('archive',lambda:m.latest(k0,(P/m.PRIOR).read_bytes()+b'x')),('controller',lambda:m.adapted(off+b'\n',ops)),('proof',lambda:m.verify_bridge({'bridge':{'writes':115}}))]:
    try:fun();raise AssertionError(name+' accepted')
    except RuntimeError:pass
# Real installed-DT evidence: same timing, no bridge children on the bus.
zz=zipfile.ZipFile(next((P/'hdmi-diag-input').glob('*integration*')));dt=zz.read('build/installed-dtb.dts').decode();node=dt.split('lt8912b_1080p60 {',1)[1].split('};',1)[0];assert all(x in node for x in ('resolution = <0x780 0x438>','timing,h-porch = <0x94 0x58 0x2c>','timing,v-porch = <0x24 0x04 0x05>','data_lane = <0x04>','timing,refresh = <0x3c>'));assert '{' not in dt.split('i2c@13840000 {',1)[1].split('};',1)[0]
# Mock sysfs paths, real harmless /dev/null chardev identity, no I2C access.
with tempfile.TemporaryDirectory() as td:
    root=pathlib.Path(td)
    def path(s):return root/s.lstrip('/')
    def write(s,v):x=path(s);x.parent.mkdir(parents=True,exist_ok=True);x.write_bytes(v)
    def link(s,t):x=path(s);x.parent.mkdir(parents=True,exist_ok=True);x.symlink_to(t)
    def cells(s,*v):write(s,struct.pack('>'+str(len(v))+'I',*v))
    dt='/sys/firmware/devicetree/base';n=dt+'/lt8912b_1080p60/'
    for key,v in {'resolution':(1920,1080),'timing,refresh':(60,),'timing,h-porch':(148,88,44),'timing,v-porch':(36,4,5),'data_lane':(4,),'mode':(0,),'eotp_disabled':(1,),'dsc_en':(0,),'phandle':(367,)}.items():cells(n+key,*v)
    cells(dt+'/panel_0/ddi_id',255);cells(dt+'/panel_0/lcd_info',367);cells(dt+'/decon_f@0x13060000/psr_mode',0);path(dt+'/i2c@13840000').mkdir()
    link('/sys/bus/i2c/devices/i2c-1/of_node',path(dt+'/i2c@13840000'));link('/dev/i2c-1','/dev/null');link('/dev/fb0','/dev/null');write('/sys/class/i2c-dev/i2c-1/dev',b'1:3\n');path('/proc').mkdir()
    for n in ('13060000.decon_f','13070000.dsim'):link('/sys/bus/platform/devices/'+n+'/driver','/dev/null')
    src=m.BRIDGE.replace("'/sys/","'"+td+"/sys/").replace("'/dev/","'"+td+"/dev/").replace("'/proc'","'"+td+"/proc'")
    ns={'P':pathlib.Path,'struct':struct,'os':os,'read':lambda p:pathlib.Path(p).read_text().strip(),'need':m.need,'re':re,'temps':lambda:None,'shutil':types.SimpleNamespace(which=lambda n:'/fake/'+n),'geometry':lambda *v:None,'query_fb':lambda fd:(None,None)};exec(src,ns);mon=types.SimpleNamespace(drain=lambda:None)
    assert ns['bridge_preflight'](mon)==('1',['/fake/i2cget','/fake/i2cset'])
    def reject():
        try:ns['bridge_preflight'](mon);raise AssertionError('invalid preflight accepted')
        except (RuntimeError,FileNotFoundError):pass
    cells(dt+'/lt8912b_1080p60/data_lane',2);reject();cells(dt+'/lt8912b_1080p60/data_lane',4)
    link('/sys/bus/i2c/devices/i2c-2/of_node',path(dt+'/i2c@13840000'));reject();path('/sys/bus/i2c/devices/i2c-2/of_node').unlink()
    path('/sys/bus/i2c/devices/1-0048').mkdir();reject();path('/sys/bus/i2c/devices/1-0048').rmdir()
    write('/sys/class/i2c-dev/i2c-1/dev',b'1:5\n');reject();write('/sys/class/i2c-dev/i2c-1/dev',b'1:3\n')
    link('/proc/42/fd/1',path('/dev/i2c-1'));reject()
print('PASS: exact reference shell-stub sequence (115 writes + delay), actual OV/HDMI prefix and DT replay, compiled effective detached worker, 6 transfer failures, 4 source/proof rejects, 5 preflight negatives. No actual WSL/ACM/I2C/HDMI.')

#!/usr/bin/env python3
"""Local-only replay of actual evidence and simulated V4L2 ownership.
Does not access hardware, WSL, serial transport or rootfs."""
import array, ast, base64, gzip, hashlib, importlib.util, json, os, re, shlex, struct, sys, tempfile, types
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data')
def load(p,name):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load(Path(__file__).with_name('e850-color-live-trial.py'),'color_trial');raw,k=m.prior(root);src=m.build(raw);cap=m.capture_source(raw)
deferred=sys.argv[2:]==['--deferred']
if deferred:
    ctl=load(Path(__file__).resolve().parents[1]/'boot-stabilization/e850-ov-functional-trial.py','ov_trial')
    orig=next(n.value.value for n in ast.parse(raw).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FINITE')
    helper=ctl.load()
    cap=ctl.deferred_finite(helper,orig).decode()
    try:ctl.deferred_finite(helper,orig+b' ');raise AssertionError('changed source accepted')
    except RuntimeError:pass
assert m.sha(raw.encode())==m.SOURCE_SHA and len(k)==196220
compile(src,'target worker','exec');compile(cap,'capture','exec')
print('ACTUAL_PREVIEW_WLAN_ARCHIVE_REPLAY_AND_COMPILE_PASS',len(src),m.sha(src))
# Exercise exact color function and validate placement and channel offsets.
ns={'sys':sys,'struct':struct,'need':m.need};node=next(n for n in ast.parse(m.TARGET).body if isinstance(n,ast.FunctionDef) and n.name=='color_frame');exec(compile(ast.Module(body=[node],type_ignores=[]),'renderer','exec'),ns)
# Equal overall channel distributions, but separate colored regions.
px=array.array('H')
for y in range(480):
    for x in range(640):
        # Red left, blue right, equal green; no full saturation in both colors.
        px.append((800 if x<320 else 100) if y%2 and x%2 else (100 if x<320 else 800) if not y%2 and not x%2 else 400)
b=px.tobytes()+bytes(153600);meta={'bitfields':[(16,8,0),(8,8,0),(0,8,0),(24,8,0)]};frame,lut=ns['color_frame'](b,meta,None)
assert len(frame)==1920*1080*4 and frame[:1920*4]==bytes(1920*4)
def at(x,y):return struct.unpack_from('<I',frame,4*(1920*y+x))[0]
a,c=at(400,80),at(1500,80);assert (a>>16&255)>(a&255) and (c&255)>(c>>16&255) and (a>>24)==255 and at(319,80)==0
frame2,_=ns['color_frame'](b,meta,lut);assert frame2==frame
try:ns['color_frame'](b[:-1],meta,None);raise AssertionError('short accepted')
except RuntimeError:pass
print('BAYER_RGB_BITFIELD_GEOMETRY_AND_REUSE_PASS')

# Run the generated capture program with a mock device, not the real kernel.
# Replace only hardware Node and OS calls. Check every queued pair has two returns
# before rendering/reuse; inject incorrect index, error flag, marker and STOP.
def cycle(max_frames,allow,problem=None):
    pending={};returns=[];queued=[];stream=[];closed=[];renders=[];next_fd=10;seq=0
    class Node:
        def __init__(self,path,btype,name):
            nonlocal next_fd
            self.fd=next_fd;next_fd+=1;self.type=btype;self.name=name;self.bufs=[]
        def s_input(self,*args):pass
        def s_fmt(self,*args):pass
        def reqbufs(self,n):
            nonlocal next_fd
            self.nplanes=2;self.lengths=[384000,51200]
            for _ in range(n):
                pair=[]
                for length in self.lengths:
                    pair.append((next_fd,Memory(length*2)));next_fd+=1
                self.bufs.append(pair)
        def stream(self,on):
            stream.append((self.name,on))
            if problem=='streamoff' and not on and self.type==10:raise OSError('mock stop failed')
        def qbuf(self,i):
            assert self.fd not in pending
            if deferred and self.type==9:assert not pending and len(returns)==2*i
            if self.type==10:
                meta=self.bufs[i][-1][1];assert struct.unpack_from('<I',meta,0xc7d0)[0]==0x92345678
            else:assert self.bufs[i][0][1][:4096]==b'\x5a'*4096
            pending[self.fd]=i;queued.append((self.type,i))
        def dqbuf(self):
            nonlocal seq
            i=pending.pop(self.fd);returns.append((self.type,i))
            if self.type==9:
                seq+=1
                if problem!='marker':
                    delta=0 if problem=='duplicate' else seq
                    a=array.array('H',[100+delta,200+delta])*153600
                    self.bufs[i][0][1][:614400]=a.tobytes()
                    if problem=='tail':self.bufs[i][0][1][-1]=1
            return ((i+1)%4 if problem=='index' else i,0x40 if problem=='flag' else 0x4000,0)
    class Memory(bytearray):
        def __getitem__(self,key):
            if deferred and key==slice(None):
                assert not pending and len(stream)==4 and len(returns)==8
            return super().__getitem__(key)
        def close(self):closed.append('map')
    def render(b):
        assert not pending and len(returns)==2*(len(renders)+1);renders.append(m.sha(b));return m.sha(b'color'+b[:32])
    def check():
        if problem=='monitor' and len(renders)>=1:raise RuntimeError('injected monitor STOP')
    tree=ast.parse(cap);n=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Node');lines=cap.splitlines(keepends=True);c=''.join(lines[:n.lineno-1])+ 'Node=MockNode\n'+''.join(lines[n.end_lineno:]);c=c.replace("heap=os.open('/dev/dma_heap/system-uncached',os.O_RDWR)","heap=99",1)
    import fcntl,select,signal
    def poll(r,w,x,t):
        if problem=='interrupt':signal.raise_signal(signal.SIGTERM)
        if problem=='timeout':return [],[],[]
        if problem=='vc-first' and r:return r,[],[]
        if problem=='leader-first' and w:return [],w,[]
        return r,w,[]
    old=signal.getsignal(signal.SIGTERM)
    if problem=='timeout':
        assert c.count('time.monotonic()<end')==1
        c=c.replace('time.monotonic()<end','time.monotonic()+9<end')
    with tempfile.TemporaryDirectory() as td:
        scope={'CAP_DIR':Path(td),'MAX_FRAMES':max_frames,'LIVE_SECONDS':100,'CHECK':check,'CAN_REQUEUE':lambda:allow,'RENDER':render,'MockNode':Node}
        try:
            if problem=='exists':(Path(td)/'frame_0.raw').write_bytes(b'prior')
            with patch.object(fcntl,'ioctl',lambda *a:0),patch.object(select,'select',poll),patch.object(os,'close',lambda fd:closed.append(fd)),patch.object(sys,'argv',['finite.py',td]),redirect_stdout(StringIO()):
                try:exec(compile(c,'mock capture','exec'),scope)
                except SystemExit as ex:rc=ex.code
            result=json.loads((Path(td)/'cycle.json').read_text());assert result['rc']==rc
            if deferred:
                if problem=='exists':assert (Path(td)/'frame_0.raw').read_bytes()==b'prior'
                if problem in ('streamoff','interrupt','index','flag','timeout'):assert not list(Path(td).glob('*.raw'))
                if problem=='timeout':assert any('Pair drain timed out' in e for e in result['errors'])
                for f in result['frames']:
                    assert f['queued_ns']<=f['vc_ns']<=f['done_ns']
                    assert m.sha((Path(td)/f['name']).read_bytes())==f['sha256']
        finally:signal.signal(signal.SIGTERM,old)
    assert stream==[('ss1vc0',True),('ss1 (leader)',True),('ss1 (leader)',False),('ss1vc0',False)] and closed.count('map')==16
    if deferred:
        if problem in (None,'vc-first','leader-first'):
            assert rc==0 and len(result['frames'])==4 and result['leader_indices']==result['vc_indices']==list(range(4))
            assert len(queued)==8 and not pending
        else:assert rc==1 and result['errors']
    elif problem:assert rc==1 and len(renders)<=1
    else:
        expected=max_frames if allow else 4
        assert rc==0 and len(renders)==expected and result['leader_indices']==result['vc_indices']==list(range(expected)) and len(queued)==2*expected
        assert [i for _,i in queued[::2]]==[i%4 for i in range(expected)]
if deferred:
    for problem in (None,'vc-first','leader-first','index','flag','marker','tail','duplicate','interrupt','streamoff','exists','timeout'):cycle(4,False,problem)
    print('DEFERRED_SINGLE_PAIR_MOCK_PASS 12 cases',m.sha(cap.encode()))
    sys.exit(0)
for args in [(8,True,None),(8,False,None),(8,True,'index'),(8,True,'flag'),(8,True,'marker'),(8,True,'monitor')]:cycle(*args)
print('ACTUAL_GENERATED_LOOP_SIMULATED_PAIR_REQUEUE_STOP_AND_CLEANUP_PASS 6 cases')
# Reuse actual prior stage_runner with a synthetic query/command adapter. No hardware.
r=load(root/'color-prior-scripts/e850-resume-camera-capture.py','r15');packed=bytearray();calls=[]
class Adapter:
    def cmd(self,code,*args):
        payload=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
        return shlex.join(['python3','-I','-c',f"import base64,gzip;exec(compile(gzip.decompress(base64.b64decode('{payload}')),'stage','exec'))",*map(str,args)])
def q(cmd,timeout=45):
    calls.append(cmd)
    if cmd.startswith('test '):return ''
    a=shlex.split(cmd);code=gzip.decompress(base64.b64decode(re.search(r"b64decode\('([^']+)'\)",a[3])[1])).decode()
    if code==r.APPEND:
        off=int(a[5]);b=base64.b64decode(a[6],validate=True);assert off==len(packed) and m.sha(b)==a[7];packed.extend(b);return 'RESUME_CHUNK_PASS '+str(len(packed))
    assert code==r.UNPACK and m.sha(packed)==a[7] and gzip.decompress(packed)==src and a[6]==m.sha(src)
    return 'RESUME_SCRIPT_HASH_PASS '+a[5]+' '+a[6]
r.stage_runner(Adapter(),q,'/run/e850-color-live-trial-20261214-000000-000000',src)
assert all(len(c.encode())<3500 for c in calls)
print('EXACT_R15_STAGE_RUNNER_MOCK_TRANSFER_PASS',len(calls),'calls',len(packed),'packed')

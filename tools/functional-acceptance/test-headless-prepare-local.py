#!/usr/bin/env python3
"""Local tests; no hardware or real apt download."""
import array,ast,base64,gzip,hashlib,importlib.util,json,os,re,shlex,struct,sys,tempfile,types
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data')
def load(p,name):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load(root/'e850-headless-prepare.py','headless');c=m.load(root/m.PREV);raw,k=m.prior(c,root);src=m.build(c,raw)
cap=next(n.value.value for n in ast.parse(src).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CAPTURE' for t in n.targets))
compile(src,'target','exec');compile(cap,'capture','exec');print('ACTUAL_ARCHIVE_REPLAY',len(src),m.sha(src))
import numpy as np
scope_rgb={'need':m.need,'hashlib':hashlib};nodes=[n for n in ast.parse(m.TARGET).body if isinstance(n,ast.FunctionDef) and n.name in ('fast_metrics','rgb')];exec(compile(ast.Module(body=nodes,type_ignores=[]),'rgb','exec'),scope_rgb)
a=np.zeros((480,640),dtype='<u2');a[::2,::2]=100;a[1::2,1::2]=800;a[::2,1::2]=400;a[1::2,::2]=400;b=a.tobytes()+bytes(153600);assert len(scope_rgb['rgb'](b))==230400 and scope_rgb['fast_metrics'](b)['max']==800
try:scope_rgb['fast_metrics'](b[:-1]+b'\1');raise AssertionError('tail')
except RuntimeError:pass
print('RGB_AND_RAW_NEGATIVE_PASS')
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
        def stream(self,on):stream.append((self.name,on))
        def qbuf(self,i):
            assert self.fd not in pending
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
                    a=array.array('H',[100+seq,200+seq])*153600
                    self.bufs[i][0][1][:614400]=a.tobytes()
            return ((i+1)%4 if problem=='index' else i,0x40 if problem=='flag' else 0,0)
    class Memory(bytearray):
        def __getitem__(self,key):
            v=super().__getitem__(key);return bytes(v) if isinstance(key,slice) else v
        def close(self):closed.append('map')
    def render(b,seq):
        assert not pending and len(returns)==2*(len(renders)+1);renders.append(m.sha(b))
    def check():
        if problem=='monitor' and len(renders)>=1:raise RuntimeError('injected monitor STOP')
    tree=ast.parse(cap);n=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Node');lines=cap.splitlines(keepends=True);c=''.join(lines[:n.lineno-1])+ 'Node=MockNode\n'+''.join(lines[n.end_lineno:]);c=c.replace("heap=os.open('/dev/dma_heap/system-uncached',os.O_RDWR)","heap=99",1)
    import fcntl,select,signal
    old=signal.getsignal(signal.SIGTERM)
    with tempfile.TemporaryDirectory() as td:
        scope={'CAP_DIR':Path(td),'MAX_FRAMES':max_frames,'LIVE_SECONDS':100,'CHECK':check,'CAN_REQUEUE':lambda:allow,'PUBLISH':render,'FAST_METRICS':scope_rgb['fast_metrics'],'MockNode':Node}
        try:
            with patch.object(fcntl,'ioctl',lambda *a:0),patch.object(select,'select',lambda r,w,x,t:(r,w,[])),patch.object(os,'close',lambda fd:closed.append(fd)),redirect_stdout(StringIO()):
                try:exec(compile(c,'mock capture','exec'),scope)
                except SystemExit as ex:rc=ex.code
            result=json.loads((Path(td)/'cycle.json').read_text());assert result['rc']==rc
        finally:signal.signal(signal.SIGTERM,old)
    assert stream==[('ss1vc0',True),('ss1 (leader)',True),('ss1 (leader)',False),('ss1vc0',False)] and closed.count('map')==16
    if problem:assert rc==1 and len(renders)<=1
    else:
        expected=max_frames if allow else 4
        assert rc==0 and len(renders)==expected and result['leader_indices']==result['vc_indices']==list(range(expected)) and len(queued)==2*expected
        assert [i for _,i in queued[::2]]==[i%4 for i in range(expected)]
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
# Isolated apt configuration and download-only / removal rejection. No network.
import subprocess
for removal in (False,True):
    with tempfile.TemporaryDirectory() as td:
        loc=Path(td);out=loc/'result';out.mkdir();(out/'dpkg-status.gz').write_bytes(gzip.compress(b'Package: mock\nArchitecture: arm64\n'));(out/'debian-archive-keyring.gpg').write_bytes(b'mockkey');calls=[]
        def apt_run(args,**kw):
            calls.append(args);assert args[0]=='apt-get' and 'APT_CONFIG' in kw['env'];assert 'APT::Architecture "arm64"' in Path(kw['env']['APT_CONFIG']).read_text()
            if '-s' in args:kw['stdout'].write(b'Remv systemd\n' if removal else b'Inst mock (1 bookworm [arm64])\n')
            if '--download-only' in args:(loc/'isolated'/'archives'/'mock.deb').write_bytes(b'mock')
            return subprocess.CompletedProcess(args,0)
        with patch.object(m.subprocess,'run',apt_run),patch.object(m.subprocess,'check_output',lambda *a,**k:'arm64\n'):
            try:m.packages(out,loc/'isolated');assert not removal
            except RuntimeError as ex:assert removal and 'removal' in str(ex)
        assert len(calls)==(2 if removal else 3)
        if not removal:assert '--download-only' in calls[-1] and json.loads((out/'packages.json').read_text())['install_not_authorized']
print('ISOLATED_APT_DOWNLOAD_ONLY_AND_REMOVAL_REJECT_MOCK_PASS')

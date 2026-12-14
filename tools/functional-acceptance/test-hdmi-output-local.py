#!/usr/bin/env python3
import importlib.util,hashlib,zipfile,json,io,ctypes,struct,tempfile,mmap,pathlib
P=pathlib.Path('/mnt/data');H=P/'hdmi-prepare'
def load(p):
    s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load(P/'e850-hdmi-output.py');f=load(H/'e850-functional-preflight.py');p=load(H/'e850-promote-platform-default.py');b=load(H/'e850-platform-acceptance.py')
raw=(P/h.PRIOR).read_bytes();z=zipfile.ZipFile(io.BytesIO(raw));expected=json.loads(z.read('restored-boot.json'))['args'];k=h.previous(raw,expected)
assert len(k)==146651
code=h.target(f,p,b,expected,{},['fimc_is'],{}, {'boot_files':[]},k);compile(code,'target','exec')
s=code.decode();assert s.count('result=display(mon)')==1 and 'LAST=1826\n' in s and h.START_SHA in s and 'BOOT='+repr(h.BOOT) in s and 'PREFIX_ID='+repr([len(k),h.START_SHA]) in s;assert s.index('backup();need')<s.index('result=display(mon)')<s.index('print(\'HDMI_FRAMEBUFFER_PHASE_PASS;')
ns={'need':h.need,'hashlib':hashlib,'time':__import__('time')};exec(h.DISPLAY,ns);F=ns['Fix'];geo=ns['geometry'];io_fn=ns['pattern_io'];v=bytearray(160);struct.pack_into('<8I',v,0,1920,1080,1920,2160,0,0,32,0)
for i,bf in enumerate([(16,8,0),(8,8,0),(0,8,0),(24,8,0)]):struct.pack_into('<3I',v,32+12*i,*bf)
fix=F();fix.smem_len=16588800;fix.line_length=7680;fix.type=0;fix.visual=2;fv=bytes(fix);off,n,size,pattern,meta=geo(v,fv);assert (off,n,size)==(0,8294400,16588800);assert pattern[:4]==b'\x00\x00\xff\xff' and pattern[640*4:641*4]==b'\x00\xff\x00\xff' and pattern[1280*4:1281*4]==b'\xff\x00\x00\xff'
with tempfile.TemporaryFile() as ff:
    ff.truncate(size)
    with mmap.mmap(ff.fileno(),size) as mm:
        mm[:n]=b'A'*n;mm[n:]=b'B'*(size-n);seen=[]
        def guard():seen.append(mm[:4])
        r=io_fn(mm,off,n,pattern,guard,hold=.02);assert r['original_sha256']==r['restored_sha256'] and mm[:n]==b'A'*n and mm[n:]==b'B'*(size-n) and pattern[:4] in seen
        def stop():
            if mm[:4]==pattern[:4]:raise RuntimeError('mock safety STOP')
        try:io_fn(mm,off,n,pattern,stop,hold=.02);raise AssertionError('accepted STOP')
        except RuntimeError as e:assert str(e)=='mock safety STOP'
        assert mm[:n]==b'A'*n and mm[n:]==b'B'*(size-n)
        def refused():raise RuntimeError('pre-write refused')
        try:io_fn(mm,off,n,pattern,refused);raise AssertionError('accepted refusal')
        except RuntimeError:pass
        assert mm[:n]==b'A'*n
# geometry failure and nonzero visible offset
for field,val in [(0,1280),(4,1),(5,1081),(6,24),(7,1)]:
    q=bytearray(v);struct.pack_into('<I',q,field*4,val)
    try:geo(q,fv);raise AssertionError('bad geometry accepted')
    except RuntimeError:pass
fix.smem_len-=1
try:geo(v,bytes(fix));raise AssertionError('short allocation accepted')
except RuntimeError:pass
q=bytearray(v);struct.pack_into('<I',q,5*4,1080);assert geo(q,fv)[0]==n
try:h.previous(raw+b'x',expected);raise AssertionError('bad prior accepted')
except RuntimeError:pass
print('ACTUAL OV archive/prefix/env replay PASS; exact generated guard compile PASS; mmap temporary-file RGB/restore/STOP fixture PASS; 7 negative cases plus refusal; actual WSL/target/display NOT_RUN')

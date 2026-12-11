import ast, importlib.util, io, json, os, re, hashlib, time, types, zipfile, pathlib, stat, struct, contextlib, shutil, fcntl, subprocess
from unittest.mock import patch
from pathlib import Path
root=Path('/mnt/data');base=root/'e850-inputs'
def load(p):
    spec=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=load(root/'e850-resume-display-camera.py');p=load(base/'e850-test-camera-probe-readiness.py')
raw=(root/(m.PRIOR+'.zip')).read_bytes();k=m.prior(raw,p);rows=p.records(k)
# Actual archived kmsg with realistic wrapped ring and exact replay.
class Mon:
    fd=3
    last=None
    def record(self,b):
        seq=int(b.split(b',',2)[1]);assert seq==(0 if self.last is None else self.last+1);self.last=seq
new=b'6,1610,132000000,-;normal debug: status\n'
def replay(items,expected=None):
    queue=iter(items)
    def read(fd,n):
        try:return next(queue)
        except StopIteration:raise BlockingIOError
    env={'re':re,'need':m.need,'hashlib':hashlib,'time':time,'os':types.SimpleNamespace(read=read),'PREVIOUS_KMSG':m.KMSG_SHA}
    exec(m.RESUME_LOG,env);mon=Mon()
    try:env['replay_overlap'](mon,k)
    except RuntimeError:
        if expected is not None:raise
    else:assert expected is not None and mon.last==expected
for start in (0,1500,1609):replay([r[1] for r in rows[start:]]+[new],1610)
for items in ([new],[rows[1608][1],new],[rows[-1][1].replace(b'pm_stay_awake',b'pm_changed')],[rows[-1][1],new.replace(b'1610',b'1611')]):replay(items)
# Source-anchor/syntax fixture; original full target is on actual WSL host.
s="""NEW_MODULE=STAGE/'fimc-is.ko'
class Monitor:
    def start(self):
        os.lseek(self.fd,0,os.SEEK_SET);self.drain()
PERIPHERAL_DONE=False
def independent_peripherals():
    print('INDEPENDENT_PERIPHERALS_COMPLETE')

resource.setrlimit(resource.RLIMIT_FSIZE,(32*1024*1024,32*1024*1024))
MON.start();cool();print('KMSG_CONTINUOUS_MONITOR_STARTED',MON.last,flush=True)
"""
newsrc=m.adapt(s.encode(),exact=False);compile(newsrc,'resume','exec');assert b'replay_overlap(self' in newsrc and b'resume_state()' in newsrc and newsrc.count(b'def independent_peripherals():')==1
for old,new_ in [('NEW_MODULE=','DIFFERENT='),('self.drain()','self.other()'),('MON.start();cool();','MON.start();')]:
    try:m.adapt(s.replace(old,new_,1).encode(),exact=False)
    except (RuntimeError,ValueError):pass
    else:raise AssertionError(old)
# I2C identity and real graph are exact archived data, not assumed.
with zipfile.ZipFile(base/'e850-r3-integration-20261209-134150-bf2663.zip') as z:
    g=json.loads(z.read('module-graph.json'));d=g['modules']['i2c_dev'];assert d['bytes']==372864 and d['sha256']==m.I2C_SHA and d['path']==m.I2C_PATH and not d['depends'] and not d['softdep'];assert 'CONFIG_I2C_CHARDEV=m' in z.read('build/config.txt').decode().splitlines()
# Exercise actual new peripheral function with synthetic sysfs and command contracts.
class FakePath:
    def __init__(self,s):self.s=str(s)
    def __truediv__(self,x):return FakePath(self.s.rstrip('/')+'/'+str(x))
    def __str__(self):return self.s
    @property
    def name(self):return self.s.rsplit('/',1)[-1]
    def glob(self,pattern):return [FakePath('/sys/bus/i2c/devices/i2c-1')]
    def resolve(self,strict=False):
        if self.s.endswith('/of_node'):return FakePath('/dt/i2c@13840000')
        if self.s.endswith('/device'):return FakePath('/sys/bus/i2c/devices/i2c-1')
        return self
    def __eq__(self,o):return isinstance(o,FakePath) and self.s==o.s
    def is_symlink(self):return self.s.endswith('/of_node') or (scenario=='owned' and self.s.endswith('1-0048/driver'))
    def is_file(self):return scenario!='missing' or not self.s.endswith('.ko')
    def exists(self):return state['loaded'] if self.s=='/sys/module/i2c_dev' else True
    def is_dir(self):return self.exists()
    def is_char_device(self):return scenario!='no-node'
    def stat(self):return types.SimpleNamespace(st_mode=stat.S_IFCHR,st_rdev=os.makedev(89,1),st_size=372864)

def run(scenario_):
    global scenario,state
    scenario=scenario_;state={'loaded':False};calls=[]
    def guard():pass
    def cmd(args,t):
        calls.append(args);state['loaded']=True;return 0
    def read(p):return '89:1'
    def ioctl(fd,no,v,mut):struct.pack_into('7I',v,0,1920,1080,1920,2160,0,0,32)
    def i2c(args,**kw):
        calls.append(args);v={'0x00':'0x12','0x01':'0xb2','0xc1':'0x00'}[args[-1]];return types.SimpleNamespace(returncode=int(scenario=='no-ack'),stdout=v+'\n',stderr='')
    env={'P':FakePath,'MON':types.SimpleNamespace(guard=guard),'cool':guard,'temperature':guard,'resume_state':guard,'need':m.need,'PERIPHERAL_DONE':False,'REL':'test','I2C_PATH':m.I2C_PATH,'I2C_SHA':m.I2C_SHA,'digest':lambda p:m.I2C_SHA,'guarded_cmd':cmd,'read':read,'os':types.SimpleNamespace(open=lambda *a:3,close=lambda fd:None,O_RDONLY=os.O_RDONLY,O_NONBLOCK=os.O_NONBLOCK,major=os.major,minor=os.minor),'time':types.SimpleNamespace(sleep=lambda _:None),'subprocess':types.SimpleNamespace(run=i2c,TimeoutExpired=subprocess.TimeoutExpired),'re':re}
    with patch.object(shutil,'which',return_value='/bin/i2cget'),patch.object(fcntl,'ioctl',ioctl),contextlib.redirect_stdout(io.StringIO()) as out:
        exec(m.HDMI,env);env['independent_peripherals']()
    text=out.getvalue();assert env['PERIPHERAL_DONE'] and 'INDEPENDENT_PERIPHERALS_COMPLETE' in text
    if scenario=='ok':assert 'HDMI_DPU_FB_BRIDGE_ID_PASS' in text and 'HDMI_HPD_LOW' in text and len(calls)==4
    else:assert 'HDMI_BRIDGE_BLOCKED' in text and 'HDMI_DPU_FB_BRIDGE_ID_PASS' not in text
    if scenario in ('owned','missing'):assert not calls
    if scenario=='no-node':assert len(calls)==1
    assert all('-f' not in c for c in calls)
for name in ('ok','owned','missing','no-node','no-ack'):run(name)
print('PASS actual prior ZIP, module graph, 3 overlap positives, 4 negatives, 3 transform negatives, 5 synthetic I2C cases; actual WSL target NOT RUN')

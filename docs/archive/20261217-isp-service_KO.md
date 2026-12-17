
# OV5647 RAW·ISP 아이콘과 로컬 촬영 서비스의 통합

[960쌍 및 화면 판독 실측](20261217-isp-live_KO.md)을 이은 실험 기록이다. 과거 부팅 이력과 시험 제어기는 실제 기동 서비스에 포함하지 않는다. 실습 설치는 검증된 프로필의 절차를 사용한다. 아래 명령은 사전 조건을 고정한 당시의 실험에 한정한다.

### 고정 행렬과 이득 출처 확인

WSL Ubuntu · SHA256 `881ecb7a9e4cc553f84cfb1f89a0e3bfddceccdfa17bfbd4b180515284b39552`

```bash
python3 -IB - <<'PY'
import hashlib,runpy
from pathlib import Path as P
m=runpy.run_path('tools/desktop/e850_ov5647_color.py')
c=m['reference_color'](P('/tmp/e850-color-bVjudNUM/ov5647.json'),4700)
print(hashlib.sha256(bytes(c)).hexdigest(),tuple(c.gains))
c.gains[0]=1.06
c.gains[3]=1.15
m['_check_controls'](1,c)
print(list(c.matrix))
print(hashlib.sha256(bytes(c)).hexdigest(),tuple(c.gains))
PY
```

### 프로그램·아이콘·systemd 문법과 파일 해시

WSL Ubuntu · SHA256 `8ad957c0d578e1fc11063ee53b5e2299330e0a413f6481924c1a82417430bc15`

```bash
set -eu
git diff --check
python3 -IB - <<'PY'
import hashlib,ast,runpy
from pathlib import Path as P
p=P('tools/desktop')
for n in ['e850-isp.py','e850-preview.py','e850-camera.py','e850_ov5647_color.py','e850_isp_stream.py','install-icon.py','OV5647-ISP.desktop','e850-isp@.service','e850-isp-icon@.service','../functional-acceptance/e850-ov-raw-pair.py']:
 a=(p/n).read_bytes()
 if n.endswith('.py'):compile(a,n,'exec')
 print(P(n).name,len(a),hashlib.sha256(a).hexdigest())
m=runpy.run_path(str(p/'e850-isp.py'))
assert m['ENGINE'][1]==hashlib.sha256(P('/tmp/e850-isp-stream-3o1irhf_/arm64-real.so').read_bytes()).hexdigest()
assert len(bytes(m['color_request']()))==52
for n in ('e850-isp@.service','e850-isp-icon@.service'):
 b=(p/n).read_text()
 assert 'Restart=always' not in b and ('ExecCondition=' in b)
assert 'Exec=/usr/bin/python3 -I /opt/e850-isp/e850-preview.py --isp\n' in (p/'OV5647-ISP.desktop').read_text()
assert not any(x in (p/'e850-isp.py').read_text() for x in ['/dev/tty','COM12','/dev/shm/','/mnt/c','e850-isp-archive','/home/'])
print('SOURCE_BOUND')
PY
systemd-analyze verify --man=no --recursive-errors=no tools/desktop/e850-isp@.service tools/desktop/e850-isp-icon@.service tools/desktop/e850-xfce@.service tools/desktop/e850-camera@.service
```

### 실제 자식 프로세스와 모의 드라이버의 종료·오류 회귀

WSL Ubuntu · SHA256 `c8b2bbc122e5a241667e9c3d914dddecaa595d42ed775d54188e7de79b4f0cd8`

```bash
set -eu
ulimit -c 0
python3 -IB - <<'PY'
from pathlib import Path as P
import ctypes as c,os,importlib.util,hashlib,time,struct,tempfile,stat,functools
from contextlib import ExitStack
from unittest.mock import patch
p=P('tools/desktop')
d=P('/tmp/e850-isp-preview-1y2j7lso')
os.umask(0o077)
def module(name):
 s=importlib.util.spec_from_file_location(name,p/(name+'.py'))
 x=importlib.util.module_from_spec(s);s.loader.exec_module(x)
 return x
m=module('e850_ov5647_color');cam=module('e850-camera')
src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
def verify(f,h):assert hashlib.sha256(f.read_bytes()).hexdigest()==h
verify(d/'host-mock.so','fad661963cc5b44d14f624b82bba6cbed0031ecc2e98ceb3ddb7343475879eef')
verify(d/'host-nv12.so','e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae')
root=P(tempfile.mkdtemp(dir=d))
(root/'e850-nv12.so').symlink_to(d/'host-nv12.so')
render=module('e850-preview').convert_frame(root,False)

import subprocess,sys,json,types
assert hashlib.sha256((d/'mock.c').read_bytes()).hexdigest()=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
q0=P('/tmp/e850-isp-stream-oe6imey_/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='c9b7cf3d818969b39d82cbe6ac723cccb13f6de41ac9a716379734703ab534fb'
lib=c.CDLL(str(q0))
lib.bind_plane.argtypes=[c.c_int,c.c_void_p]
lib.bind_plane.restype=lib.reset_mock.restype=None
cam.CAMERA_LOCK=root/'lock';cam.thermal=lambda:44300
read=P.read_text;lstat=P.lstat;fstat=os.fstat;open0=os.open;allocate=m._allocate_plane
assert [n for n,_ in m._NODES]==[lib.order(i) for i in range(7)]
prod=module('e850-isp')
m=prod.co;cam=prod.cam;allocate=m._allocate_plane;cam.CAMERA_LOCK=root/'lock'
qbind=m._bind_preview
cam.PRINTK=root/'printk'
cam.PRINTK.write_text('8 4 1 7')
def fakeval(q):
 if q==cam.PRINTK:return q.read_text()
 if str(q).endswith('ignore_loglevel'):return 'N'
 return '650000'
cam.value=fakeval
from contextlib import contextmanager
@contextmanager
def console():
 cam.PRINTK.write_text('5 4 1 7')
 try:yield
 finally:cam.PRINTK.write_text('8 4 1 7')
cam.console=console
param=root/'param';param.write_text('/lib/firmware'+chr(10))
prod.PARAM=param;prod.FW=root/'fw';prod.read=fakeval
def setpath(v):
 assert str(v) in ['/lib/firmware',str(root/'fw')]
 param.write_text(str(v)+chr(10))
prod.set_path=setpath
prod.inputs=lambda:kind!='gate'
prod.place=lambda:None
prod.check_file=lambda *a:None
prod.csi_state=lambda *a:None
for kind in ['normal','close','gap','heat','gate','bad_m0p_index','other_image','bad_31p','fmtbad']:
 m._bind_preview=qbind
 q=root/kind;q.mkdir()
 color=m.reference_color(src,3000 if kind=='warm' else 6500 if kind=='cool' else 4700)

 if kind=='color':color.gains[0]=0.9

 devs={'video'+str(x):x for x,k in m._NODES}|{'system-uncached':99}
 names={'video'+str(x):'exynos-is-'+k for x,k in m._NODES}
 st=lambda r:type('Stat',(),{'st_mode':stat.S_IFCHR,'st_rdev':r})
 def readtext(obj,*a,**kw):
  node=obj.parent.name
  if obj.name=='name' and node in names:
   return 'other' if kind=='name' and node=='video160' else names[node]
  if obj.name=='dev' and node in devs:
   n=devs[node]
   if kind=='identity' and n==130:n=9
   if kind=='alias' and n==160:n=102
   return '0:'+str(n)
  if str(obj).startswith('/proc/self/fdinfo/'):
   fd=int(obj.name);n=fstat(fd).st_size
   return f'size:\t{n}\nexp_name:\t'+('system' if kind=='export' else 'system-uncached')
  return read(obj,*a,**kw)
 def lst(obj,*a,**kw):
  if obj.name not in devs:return lstat(obj,*a,**kw)
  n=devs[obj.name]
  if kind=='symlink' and n==170:return type('L',(),{'st_mode':stat.S_IFLNK})
  return st(102 if kind=='alias' and n==160 else n)
 opened=[];closed=[];planes=[];idles=[]
 def fakeopen(path,flags,*a,**kw):
  if str(path).startswith('/dev/'):
   n=devs[path.name];assert flags&os.O_NOFOLLOW and flags&os.O_CLOEXEC and flags&os.O_RDWR
   if n==99 and kind=='heap':raise PermissionError('heap')
   if n!=99:
    assert flags&os.O_NONBLOCK
    if kind=='partial' and n==130:raise OSError('partial open')
   opened.append(n)
   if kind=='heat' and n==102:cam.thermal=lambda:76000;mon.next_check=0
   if kind=='gap' and n==160:os.write(wr,b'3,4,100,-;test\n')
   return n
  return open0(path,flags,*a,**kw)
 close0=os.close
 def fakeclose(fd):
  if fd in opened:closed.append(fd);return
  if fd in planes:
   assert closed==list(reversed(opened[1:]))
   planes.remove(fd)
  close0(fd)
 def fakealloc(heap,op,data):
  n,zero,flags,extra=struct.unpack('<QIIQ',data)
  assert heap==99 and op==0xc0184800 and not zero and not extra and flags==os.O_CLOEXEC|os.O_RDWR
  if kind=='duplicate' and len(planes)==3:fd=os.dup(planes[1])
  else:
   fd=os.memfd_create('mock',os.MFD_CLOEXEC)
   os.ftruncate(fd,n-4096 if kind=='len' else n)
  planes.append(fd)
  return struct.pack('<QIIQ',n,fd,0 if kind=='flags' else flags,0)
 def record(*a):
  pair=allocate(*a);lib.bind_plane(*pair);return pair
 def idle():
  assert closed==opened[::-1]
  idles.append(1)
  if len(idles)==2 and kind=='idle':raise RuntimeError('late busy')
  if len(idles)==2 and kind=='last':os.write(wr,b'3,2,100,-;CSIS CRC error\n')
 cam.idle=idle;cam.thermal=lambda:44300
 lib.reset_mock({**{"bad_ss1":130,"bad_31p":131,"p31_leader":132,"m0p_leader":133,"bad_m0p_index":134,"bad_i0s":135,"other_image":136,"i0s_error":137,"dmareuse":140},'interruption':120,'hup':121,'badfd':122,'bad_m0p':123,'wrong_event':124,'qerr31':125,'qerrisp':126,'empty':127,'contradict':128,'qfail':129,**{"duplicate_frame":103,"stale_meta":104,"reuse":105,"aux_start":106,"aux_end":107,"output_start":25,"output_end":32,"stop":26,"stopqueue":27,"q_m0p":111,"q_p31":112,"q_ss1":113,"q_i0s":114},'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)

 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  class Simulated(prod.Monitor):
   def event(self,msg):self.inspect(('4,%d,100,-;%s\n'%(self.last+1,msg)).encode(),False)
   def returned(self,n,f):
    if n==2:self.event(self.BOTH)
    self.event('[@][0][M0P][F%d] DONE(%d)'%(f,(n-1)%4))
    super().returned(n,f)
   def finish_scaler(self,v):
    while self.done < v['request']:self.event('[@][0][M0P][F%d] DONE(%d)'%(self.frame+3,self.done%4))
    self.event('[@][HW:MCS0]fs(%d), cl(%d), fe(%d), dma(%d)'%(self.frame,self.frame-1,self.frame,self.frame))
    return super().finish_scaler(v)
  cam.NOTES=Simulated.MODULES.copy()
  cam.compatible=lambda:True
  mon=Simulated(rd);mon.last=9226
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  import socket,signal,select
  stack.enter_context(patch.object(c,'CDLL',return_value=lib))
  srv,remote=socket.socketpair()
  with srv,remote:
   pid=os.fork()
   if not pid:
    srv.close()
    remote.settimeout(9)
    try:
     target={'normal':4,'close':1}.get(kind,0)
     for i in range(target):
      rest=460800
      while rest:
       b=remote.recv(rest);assert b;rest-=len(b)
     if not target:
      assert select.select([remote],[],[],5)[0]
     remote.close()
    except Exception:os._exit(9)
    os._exit(0)
   remote.close()
   try:prod.run_child(srv,mon,{})
   except RuntimeError as e:
    assert kind not in ('normal','close') and 'ISP child failed' in str(e)
   else:assert kind in ('normal','close') and mon.last>9229
  _,rc=os.waitpid(pid,0)
  assert not rc
 assert sorted(os.listdir('/proc/self/fd'))==before
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7',kind
 print('PRODUCER_CASE',kind,flush=True)
print('FORKED_PRODUCER_OK')
PY
```

### 시험 부팅의 설치 충돌과 저장 공간 확인

WSL Ubuntu · SHA256 `d7b7954bf3512e6945f6ccae9c2e5550ba137c7183be45ddd5ad2e763a9e8c42`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","echo OBS=HOST:$(systemctl is-system-running):$(df -k --output=avail /boot|tail -1|tr -d ' '):$(df -k --output=avail /run|tail -1|tr -d ' '):$(df -k --output=avail /dev/shm|tail -1|tr -d ' ');for n in e850-platform e850-camera@e850 e850-isp@e850 e850-wifi e850-xfce@e850;do echo OBS=SERVICE:$n:$(systemctl show $n -p ActiveState --value);done","for x in /opt/e850-isp /opt/e850-camera /etc/systemd/system/e850-isp@.service /etc/systemd/system/e850-isp-icon@.service /run/e850-isp /run/e850-camera /run/e850-isp/preview.sock /run/e850-camera/preview.sock /run/e850-ov5647.lock;do if test -e \"$x\" || test -L \"$x\";then echo OBS=EXISTS:$x:$(stat -c %a:%u:%g \"$x\");else echo OBS=FREE:$x;fi;done","for p in /opt/e850-camera/*.py /opt/e850-camera/OV5647.desktop;do test -f \"$p\" && echo OBS=APP:$(basename \"$p\"):$(stat -c %s:%a:%u:%g \"$p\"):$(sha256sum \"$p\"|cut -d' ' -f1);done","echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path); for q in /sys/kernel/irq/[0-9]*;do if test -e \"$q/hwirq\" && test \"$(cat \"$q\"/hwirq)\" = 174;then echo OBS=HWI:$(basename \"$q\"):$(cat \"$q/chip_name\");fi;done;command -v systemd-analyze >/dev/null && echo OBS=UNIT_VERIFY; for k in /run/e850-desktop-e850/workspace/Desktop/OV5647*.desktop;do if test -f \"$k\";then echo OBS=ICON:$(basename \"$k\"):$(stat -c %a:%u:%g \"$k\");fi;done;echo OBS=READY"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 16:37 KST 결과

9bec904에서 검증한 창을 사용하는 RAW·ISP 로컬 서비스 후보를 작성했다. 다음은 별도 시험 부팅의 설치 경로와 실제 기동 전제 확인이다. 기본 부팅은 변경하지 않았다. 서비스 e850-isp.py 17381 B 90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83. 한 사용자용 두 소켓에서 같은 센서를 순차 사용하고, 첫 요청 시 두 수신 소켓을 닫아 중복 실행을 막는다. 일반 화면에서 로컬 요청이 들어올 때만 모듈 쌍을 검사하고 센서를 연다. 원격 GUI와 서비스는 분리된다. ISP 프로세스는 ARM64 02c0d934…와 4슬롯을 사용하고 최신 NV12를 표시용으로 초당 약 20장으로 제한한다. 원래 고속 수신은 계속한다. 전용 작업 종료 시 DMA 추적 fd와 kmsg 읽기 위치를 분리 관리한다. 이전 실험 파일명, 시리얼 연결 및 ZIP 의존성 없음. WSL systemd-analyze verify, 실제 fork·소켓 및 모의 C 드라이버의 정상/조기닫기, 로그 누락, 발열, 입력 확인, M0P 인덱스, 다른 영상, 31P, 포맷 오류 등 9경로 통과. 실제 카메라 서비스 및 온도 실측은 남아 있다. COM12 충돌 확인 5단계 최장 805.

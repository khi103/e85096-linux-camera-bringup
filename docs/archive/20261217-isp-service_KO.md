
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

### 사전 검증·권한·충돌·변조와 이력의 모의 검사

WSL Ubuntu · SHA256 `b92b1a5f6e2270793e19d36b4dda50f805375c3544d390d73e89e497ea487d99`

```bash
python3 -IB - <<'PY'
import json,types,os,hashlib,re,tempfile
from pathlib import Path as P
from unittest.mock import patch
from contextlib import ExitStack
d=P.home()/'.local/share/e850-evidence'

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b'class Watch(cam.Monitor):',b'class Watch(ScalerEvents,cam.Monitor):')\ncode+=b'\\n'+\"class ScalerEvents:\\n    \\\"\\\"\\\"Mixin for the verified four-slot SS1 stream with one I0S job at a time.\\n\\n    The MCS ISR handles both status bits in one call. Do not authorize a\\n    second submission on the warning alone. Match the resulting DONE to\\n    e850_run_preview's checked DQ before publishing that frame.\\n    \\\"\\\"\\\"\\n    MODULES = {\\n        'fimc_is': '16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5',\\n        'is_cis_ov5647': '0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c',\\n    }\\n    BOTH = '[@][0][HW:MCS0][WRN]107:start/end overlapped!! (0x3)'\\n    DONE = re.compile(r'\\\\[@\\\\]\\\\[0\\\\]\\\\[M0P\\\\]\\\\[F([0-9]+)\\\\] DONE\\\\(([0-3])\\\\)')\\n    OFF = re.compile(r'\\\\[@\\\\]\\\\[HW:MCS0\\\\]fs\\\\((\\\\d+)\\\\), cl\\\\((\\\\d+)\\\\), fe\\\\((\\\\d+)\\\\), dma\\\\((\\\\d+)\\\\)')\\n    tracking = False\\n\\n    def begin_scaler(self, camera, depth):\\n        if (self.tracking or depth != 4 or self.last is None\\n                or camera.NOTES != self.MODULES or not camera.compatible()):\\n            raise RuntimeError('unverified MCSC stream')\\n        self.done = self.presented = self.frame = self.combined = 0\\n        self.pending = self.totals = None\\n        self.draining = False\\n        self.tracking = True\\n\\n    def inspect(self, record, collect):\\n        if not self.tracking:\\n            return super().inspect(record, collect)\\n        prev = self.last\\n        try:\\n            super().inspect(record, collect)\\n        except RuntimeError as exc:\\n            # The parent has already validated record framing and continuity.\\n            if (collect or self.last != prev + 1\\n                    or str(exc) != f'kernel {self.last} {self.BOTH}'\\n                    or record.split(b';', 1)[1] != self.BOTH.encode() + b'\\\\n'\\n                    or self.pending is not None or self.totals is not None\\n                    or self.done != self.presented or self.draining):\\n                raise\\n            self.pending = (self.last, time.monotonic())\\n            print('MCS_PENDING', self.last, self.done + 1, flush=True)\\n            return\\n        msg = record.split(b';', 1)[1].split(b'\\\\n', 1)[0].decode(errors='replace')\\n        match = self.DONE.fullmatch(msg)\\n        if match:\\n            frame, index = map(int, match.groups())\\n            if (self.totals is not None or index != self.done % 4 or frame <= self.frame\\n                    or (not self.draining and self.done != self.presented)):\\n                raise RuntimeError('M0P completion sequence')\\n            self.frame = frame\\n            self.done += 1\\n        elif self.OFF.fullmatch(msg):\\n            if self.totals is not None or self.pending is not None:\\n                raise RuntimeError('unexpected MCSC stop')\\n            self.totals = tuple(map(int, self.OFF.fullmatch(msg).groups()))\\n\\n    def drain(self, *args, **kwargs):\\n        super().drain(*args, **kwargs)\\n        if self.tracking and self.pending and time.monotonic() - self.pending[1] > 1:\\n            raise RuntimeError('MCSC completion timeout')\\n\\n    def returned(self, request, frame):\\n        if (not self.tracking or self.draining or self.totals is not None\\n                or request != self.presented + 1 or (self.done, self.frame) != (request, frame)):\\n            raise RuntimeError('M0P DONE and DQ differ')\\n        self.presented = request\\n        if self.pending is not None:\\n            print('MCS_MATCHED', self.pending[0], request, frame, flush=True)\\n            self.combined += 1\\n            self.pending = None\\n\\n    def finish_scaler(self, result):\\n        if (not self.tracking or self.pending is not None or not self.frame\\n                or self.totals != (self.frame, self.frame - 1, self.frame, self.frame)\\n                or (self.done, self.frame) != (result['request'], result['frame'])\\n                or not 0 <= self.done - self.presented <= (3 if self.draining else 0)):\\n            raise RuntimeError('incomplete MCSC stream')\\n        self.tracking = False\\n        return self.combined\\n\".encode()\ncode=once(code,b\"   if getattr(self,'armed',False):\",b\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\n   if getattr(self,'armed',False):\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n def add42(rows,b):\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\n  c=split(b,5985,8274)\n  need(rows[5985:]==c[:1304],'overlap 42')\n  rows=rows[:5985]+c\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\n  return rows\n prev=P('/run/e850-isp-archive-42')\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\n rows=add42(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\n def add43(rows,b):\n  need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')\n  c=split(b,8274,9226)\n  need(rows[8274:]==c[:1],'overlap 43')\n  rows=rows[:8274]+c\n  need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')\n  return rows\n prev=P('/run/e850-isp-archive-43')\n integrity(prev,'9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f')\n rows=add43(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='e9b512220b8e1057eddfce018a42de909774eae64b7648ceddc539e11f8f4bfe','prefix_43')\n def add44(rows,b):\n  need(sha(b)=='7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff','archive 44')\n  c=split(b,9226,12255)\n  need(rows[9226:]==c[:1],'overlap 44')\n  rows=rows[:9226]+c\n  need(sha(b''.join(rows[9284:12256]))=='cafde9cccc90ec566c678e4ef99606be1fcd49c410f80823fcc83d6590ac613e','stream 44')\n  return rows\n prev=P('/run/e850-isp-archive-44')\n integrity(prev,'7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff')\n rows=add44(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='fb819176d552fe35fee795021d51197755035fbf27dc0e8e6ce82ae57e4e7aee','prefix_44')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857,9059,9103,9123,9124,9155],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.bridge=[rows[-1]]\n mon.drain(False,rows)\n need(mon.last>=12255,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/health.json','2b5650cb524e035b490079cf52648b7aeb9a0a7285dc0e28def06a0ba8b440db')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/gated/health.json','649e1d75bb0924356b133100d131532553dbb87a5e7a422af8816ba080ff8174')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/gated/session.json','13f70c25122881b1f8ba6d45d5c9ea18d53fc407c1a0de5e848cca07f6ea261c')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\ntable={\"e850-isp.py\":[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nprogram=P('/opt/e850-isp')\ninbox=P('/dev/shm/e850-app-e8cf86d889a06239')\ndef unpack(blob):\n need(len(blob)==232431 and sha(blob)=='e8cf86d889a062390d080dcd7032d637b6fa93dd21a0346b28340679c2f349e6','payload')\n data={}\n for k,(n,h) in table.items():\n  need(re.fullmatch('[a-zA-Z0-9@_.-]+',k) and k not in ('.','..') and k not in data,'name')\n  data[k],blob=blob[:n],blob[n:]\n  need(sha(data[k])==h,'input_'+k)\n  if k.endswith('.py'):compile(data[k],k,'exec')\n need(not blob,'trailing')\n return data\ndef source():\n directory(inbox,1000)\n return unpack(checked(inbox/'payload',(232431,'e8cf86d889a062390d080dcd7032d637b6fa93dd21a0346b28340679c2f349e6'),1000))\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\ndef install(data,firmware):\n check=program.parent\n st=check.lstat()\n need(check.resolve(strict=True)==check and st.st_uid==0 and not st.st_mode&0o022,'parent')\n need(not os.path.lexists(program),'conflict')\n program.mkdir(0o700)\n d=program/'firmware'\n d.mkdir(0o700)\n for k,b in firmware.items():finish_file(d/k,b,0o600)\n syncdir(d)\n for k,b in data.items():\n  finish_file(program/k,b,0o644 if k in ['OV5647-ISP.desktop','e850-preview.py','e850-nv12.so','install-icon.py'] or k.endswith('.service') else 0o600)\n program.chmod(0o755)\n syncdir(program)\n syncdir(check)\ndef real_app():\n for k,(n,h) in table.items():\n  p=program/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_nlink==1,'readback_'+k)\n import importlib.util\n spec=importlib.util.spec_from_file_location('broker',program/'e850-isp.py')\n prod=importlib.util.module_from_spec(spec)\n spec.loader.exec_module(prod)\n return prod\ndef software(prod):\n prod.cam.idle()\n prod.inputs()\n prod.color_request()\n prod.cam.thermal()\n need(prod.cam.NOTES==meta,'activation')\n lib=c.CDLL(str(program/'isp.so'))\n need(lib.e850_preview_depth()==4,'depth')\n for k in ['e850_new_preview_ring','e850_run_preview','e850_configure','e850_free_preview']:getattr(lib,k)\n mapping=prod.routes()\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt_route')\n prod.idle_routes(mapping)\n r=sp.run(['/usr/bin/python3','-IB',str(program/'e850-isp.py'),'--compatible'],capture_output=True,timeout=6)\n need(r.returncode==0 and not r.stdout and not r.stderr,'condition')\n say('SERVICE_CHECK',len(mapping),prod.cam.thermal())\n for k in ['e850-isp@.service','e850-isp-icon@.service']:need(not os.path.lexists(P('/etc/systemd/system')/k),'active_unit')\n r=sp.run(['systemd-analyze','verify','--man=no',str(program/'e850-isp@.service'),str(program/'e850-isp-icon@.service')],capture_output=True,timeout=10)\n say('UNITS',r.returncode,len(r.stdout),len(r.stderr))\n if r.stderr or r.stdout:\n  with (program/'unit-check.log').open('xb') as f:f.write(r.stdout+r.stderr)\n need(r.returncode==0,'units')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n stage_changes()\n cam,ops,co,lib,col,render=setup()\n with ExitStack() as stack:\n  need(stack.enter_context(cam.camera_owner()),'busy')\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='app-'))\n  mon=attach(cam,stack,ops,work)\n  data=source()\n  firmware={k:checked(fw/k,pin) for k,pin in {**libs,'setfile_ov5647.bin':pins['setfile_ov5647.bin']}.items()}\n  need(shutil.disk_usage(program.parent).free>256*1024**2+sum(map(len,data.values()))+sum(map(len,firmware.values()))+2*1024**2,'reserve')\n  healthy(cam);mon.drain(False)\n  install(data,firmware)\n  mon.drain(False)\n  say('STAGED',len(data),len(firmware),mon.last)\n  software(real_app())\n  mon.drain(False);healthy(cam)\n  say('INACTIVE',mon.last,mon.peak)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n  raise SystemExit(1)\n else:say('COLLECTED')",g)
outer=g
g=g['_g']
assert g['dest']('isp.so')==g['candidate']/'isp.so' and g['dest']('color.py')==g['candidate']/'color.py'
assert g['dest']('camera.py')==g['base']/'camera.py'
cam=g['types'].ModuleType('camera')
p=P('tools/desktop/e850-camera.py')
cam.__file__=str(p)
assert g['sha'](p.read_bytes())==g['pins']['camera.py'][1]
exec(compile(p.read_bytes(),str(p),'exec'),vars(cam))
cam.thermal=lambda:52000
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
ops={'FAULT':re.compile(plan['fault'],re.I),'BENIGN':re.compile(plan['benign'])}
start=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
assert g['sha'](start)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'
prev=(d/'e850-isp-observation-4hcsm008/tail.kmsg').read_bytes()
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
msgs=[b'good',b'OV5647 preview CSI drained FS=FE=5',b'OV5647 preview standby select failed (-5)',b'OV5647 preview drain failed (-110)',b'CSIS CRC error',b'itmon timeout',b'gap',b'no-overlap']+[split(prev)[n-2719].split(b';',1)[1].strip() for n in (3114,3126,3130,3145)]
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
msgs+=[split(hist)[n-1325].split(b';',1)[1].strip() for n in (2953,2955,2973,2976,3202,3220)]
hist2=(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes()
msgs+=[split(hist2)[n-1774].split(b';',1)[1].strip() for n in (3593,3596,3597,3645)]
hist3=(d/'e850-isp-history-6nt9hmrz/prefix.kmsg').read_bytes()
msgs+=[split(hist3)[n-2118].split(b';',1)[1].strip() for n in (3954,3993,4011)]
hist4=(d/'e850-isp-history-ujf4jzn3/prefix.kmsg').read_bytes()
msgs+=[split(hist4)[n-2420].split(b';',1)[1].strip() for n in [4279,4324]]
hist5=(d/'e850-isp-history-16on7j5_/prefix.kmsg').read_bytes()
msgs+=[split(hist5)[n-2787].split(b';',1)[1].strip() for n in []]
hist6=(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes()
msgs+=[split(hist6)[n-3407].split(b';',1)[1].strip() for n in [5329,5330,5331]]
hist7=(d/'e850-isp-history-sl068txw/prefix.kmsg').read_bytes()
msgs+=[split(hist7)[n-3825].split(b';',1)[1].strip() for n in [5765,5766,5767]]
hist8=(d/'e850-isp-history-10bqu56g/prefix.kmsg').read_bytes()
msgs+=[split(hist8)[n-4260].split(b';',1)[1].strip() for n in []]
hist9=(d/'e850-isp-history-au_nlt_i/prefix.kmsg').read_bytes()
msgs+=[split(hist9)[n-5046].split(b';',1)[1].strip() for n in []]
hist10=(d/'e850-isp-history-7wot6n00/prefix.kmsg').read_bytes()
msgs+=[split(hist10)[n-5985].split(b';',1)[1].strip() for n in []]
hist11=(d/'e850-isp-history-uf6np8t0/prefix.kmsg').read_bytes()
msgs+=[split(hist11)[n-8274].split(b';',1)[1].strip() for n in [9059,9103,9123]]
hist12=(d/'e850-isp-history-a6za4cpz/prefix.kmsg').read_bytes()
msgs+=[split(hist12)[n-9226].split(b';',1)[1].strip() for n in []]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4',b'corrupt5',b'corrupt6',b'corrupt7',b'corrupt8',b'corrupt9',b'corrupt10',b'corrupt11',b'corrupt12']
msgs=msgs[:8]+msgs[-1:]+[msgs[-15]]
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist12)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'12257' if msg==b'gap' else b'12256')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   if str(path)=='/run/e850-isp-archive-34':return hist2+(b'!' if msg==b'corrupt2' else b'')
   if str(path)=='/run/e850-isp-archive-35':return hist3+(b'!' if msg==b'corrupt3' else b'')
   if str(path)=='/run/e850-isp-archive-36':return hist4+(b'!' if msg==b'corrupt4' else b'')
   if str(path)=='/run/e850-isp-archive-37':return hist5+(b'!' if msg==b'corrupt5' else b'')
   if str(path)=='/run/e850-isp-archive-38':return hist6+(b'!' if msg==b'corrupt6' else b'')
   if str(path)=='/run/e850-isp-archive-39':return hist7+(b'!' if msg==b'corrupt7' else b'')
   if str(path)=='/run/e850-isp-archive-40':return hist8+(b'!' if msg==b'corrupt8' else b'')
   if str(path)=='/run/e850-isp-archive-41':return hist9+(b'!' if msg==b'corrupt9' else b'')
   if str(path)=='/run/e850-isp-archive-42':return hist10+(b'!' if msg==b'corrupt10' else b'')
   if str(path)=='/run/e850-isp-archive-43':return hist11+(b'!' if msg==b'corrupt11' else b'')
   if str(path)=='/run/e850-isp-archive-44':return hist12+(b'!' if msg==b'corrupt12' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==12256
   except RuntimeError as e:assert i>=2;print(i,str(e)[:28])
   else:assert i<2

from pathlib import Path as P
import hashlib,os
table={"e850-isp.py":[17381,"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83"],"e850-preview.py":[17038,"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8"],"e850-camera.py":[19487,"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728"],"e850_ov5647_color.py":[23032,"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37"],"e850_isp_stream.py":[7810,"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e"],"install-icon.py":[2024,"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa"],"OV5647-ISP.desktop":[260,"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3"],"e850-isp@.service":[466,"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff"],"e850-isp-icon@.service":[574,"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe"],"e850-ov-raw-pair.py":[2767,"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4"],"isp.so":[72448,"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4"],"e850-nv12.so":[69144,"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda"]}
def get(name,nh):
 default=P("tools/desktop")/name
 path={'e850-ov-raw-pair.py':P('tools/functional-acceptance/e850-ov-raw-pair.py'),'isp.so':P('/tmp/e850-isp-stream-3o1irhf_/arm64-real.so'),'e850-nv12.so':P('/tmp/e850-isp-preview-1y2j7lso/arm64-nv12.so')}.get(name,default)
 b=path.read_bytes()
 assert len(b)==nh[0] and hashlib.sha256(b).hexdigest()==nh[1],name
 if name.endswith('.py'):compile(b,name,'exec')
 return b
data=b''.join(get(k,n) for k,n in table.items())
digest=hashlib.sha256(data).hexdigest()
print('BUNDLE',len(data),digest)
with tempfile.TemporaryDirectory() as dst:
 root=P(dst)
 outer['program']=root/'e850-isp'
 outer['inbox']=root/'inbox'
 outer['inbox'].mkdir(0o700)
 q=outer['inbox']/'payload';q.write_bytes(data)
 real=outer['source']()
 assert len(real)==12 and real['e850-isp.py']==P('tools/desktop/e850-isp.py').read_bytes()
 for bad in [data+b'!',data[1:],data[:-1]+bytes([data[-1]^7])]:
  try:outer['unpack'](bad)
  except RuntimeError:pass
  else:raise AssertionError('bad accepted')
 f={'is_lib.bin':b'lib','is_rta.bin':b'rta','setfile_ov5647.bin':b'profile'}
 stat0=P.lstat
 def owner(q):
  st=stat0(q)
  return types.SimpleNamespace(st_uid=0,st_mode=st.st_mode) if q==root else st
 with patch.object(P,'lstat',owner):
  outer['install'](real,f)
  try:outer['install'](real,f)
  except RuntimeError as e:assert str(e)=='conflict'
  else:raise AssertionError('replaced')
 assert all((root/'e850-isp'/k).read_bytes()==v for k,v in real.items())
 assert all((root/'e850-isp/firmware'/k).read_bytes()==v for k,v in f.items())
 assert (root/'e850-isp/isp.so').stat().st_mode&0o777==0o600
 assert (root/'e850-isp/e850-preview.py').stat().st_mode&0o777==0o644
 print('INSTALL_OK',len(real),len(f))
PY
```

### 검증한 프로그램만 SSH로 임시 전송

WSL Ubuntu · SHA256 `35c25d15f6bfbfb09b3d6587895248673b8d593c2dac49156ac99a2057213071`

```bash
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
from pathlib import Path as P
import hashlib,os
table={"e850-isp.py":[17381,"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83"],"e850-preview.py":[17038,"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8"],"e850-camera.py":[19487,"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728"],"e850_ov5647_color.py":[23032,"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37"],"e850_isp_stream.py":[7810,"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e"],"install-icon.py":[2024,"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa"],"OV5647-ISP.desktop":[260,"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3"],"e850-isp@.service":[466,"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff"],"e850-isp-icon@.service":[574,"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe"],"e850-ov-raw-pair.py":[2767,"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4"],"isp.so":[72448,"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4"],"e850-nv12.so":[69144,"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda"]}
def get(name,nh):
 default=P("tools/desktop")/name
 path={'e850-ov-raw-pair.py':P('tools/functional-acceptance/e850-ov-raw-pair.py'),'isp.so':P('/tmp/e850-isp-stream-3o1irhf_/arm64-real.so'),'e850-nv12.so':P('/tmp/e850-isp-preview-1y2j7lso/arm64-nv12.so')}.get(name,default)
 b=path.read_bytes()
 assert len(b)==nh[0] and hashlib.sha256(b).hexdigest()==nh[1],name
 if name.endswith('.py'):compile(b,name,'exec')
 return b
data=b''.join(get(k,n) for k,n in table.items())
digest=hashlib.sha256(data).hexdigest()
print('BUNDLE',len(data),digest)
import shlex
assert digest=='e8cf86d889a062390d080dcd7032d637b6fa93dd21a0346b28340679c2f349e6'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d; test "$(stat -f -c %T /dev/shm)" = tmpfs; umask 077; mkdir /dev/shm/e850-app-'+digest[:16]+'; cd /dev/shm/e850-app-'+digest[:16]+'; set -C; cat > payload; test "$(stat -c %u.%a.%h.%s payload)" = 1000.600.1.'+str(len(data))+'; sha256sum payload'
s.run(['sh','-n','-c',cmd],check=True)
if os.sys.argv[1]=='read':
 assert ssh(cmd,data)==(digest+'  payload\n').encode()
 print('TX_VERIFIED')
else:assert os.sys.argv[1]=='dry'
PY
```

### 센서 개방 없이 별도 디렉터리 배치 및 모듈과 서비스 대조

WSL Ubuntu · SHA256 `e70b89787b89d738f6bb31e50a0c2d8e54f8ec234c5d481a8d4ef00269eb7ec0`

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
from pathlib import Path as P
pr="import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b'class Watch(cam.Monitor):',b'class Watch(ScalerEvents,cam.Monitor):')\ncode+=b'\\n'+\"class ScalerEvents:\\n    \\\"\\\"\\\"Mixin for the verified four-slot SS1 stream with one I0S job at a time.\\n\\n    The MCS ISR handles both status bits in one call. Do not authorize a\\n    second submission on the warning alone. Match the resulting DONE to\\n    e850_run_preview's checked DQ before publishing that frame.\\n    \\\"\\\"\\\"\\n    MODULES = {\\n        'fimc_is': '16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5',\\n        'is_cis_ov5647': '0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c',\\n    }\\n    BOTH = '[@][0][HW:MCS0][WRN]107:start/end overlapped!! (0x3)'\\n    DONE = re.compile(r'\\\\[@\\\\]\\\\[0\\\\]\\\\[M0P\\\\]\\\\[F([0-9]+)\\\\] DONE\\\\(([0-3])\\\\)')\\n    OFF = re.compile(r'\\\\[@\\\\]\\\\[HW:MCS0\\\\]fs\\\\((\\\\d+)\\\\), cl\\\\((\\\\d+)\\\\), fe\\\\((\\\\d+)\\\\), dma\\\\((\\\\d+)\\\\)')\\n    tracking = False\\n\\n    def begin_scaler(self, camera, depth):\\n        if (self.tracking or depth != 4 or self.last is None\\n                or camera.NOTES != self.MODULES or not camera.compatible()):\\n            raise RuntimeError('unverified MCSC stream')\\n        self.done = self.presented = self.frame = self.combined = 0\\n        self.pending = self.totals = None\\n        self.draining = False\\n        self.tracking = True\\n\\n    def inspect(self, record, collect):\\n        if not self.tracking:\\n            return super().inspect(record, collect)\\n        prev = self.last\\n        try:\\n            super().inspect(record, collect)\\n        except RuntimeError as exc:\\n            # The parent has already validated record framing and continuity.\\n            if (collect or self.last != prev + 1\\n                    or str(exc) != f'kernel {self.last} {self.BOTH}'\\n                    or record.split(b';', 1)[1] != self.BOTH.encode() + b'\\\\n'\\n                    or self.pending is not None or self.totals is not None\\n                    or self.done != self.presented or self.draining):\\n                raise\\n            self.pending = (self.last, time.monotonic())\\n            print('MCS_PENDING', self.last, self.done + 1, flush=True)\\n            return\\n        msg = record.split(b';', 1)[1].split(b'\\\\n', 1)[0].decode(errors='replace')\\n        match = self.DONE.fullmatch(msg)\\n        if match:\\n            frame, index = map(int, match.groups())\\n            if (self.totals is not None or index != self.done % 4 or frame <= self.frame\\n                    or (not self.draining and self.done != self.presented)):\\n                raise RuntimeError('M0P completion sequence')\\n            self.frame = frame\\n            self.done += 1\\n        elif self.OFF.fullmatch(msg):\\n            if self.totals is not None or self.pending is not None:\\n                raise RuntimeError('unexpected MCSC stop')\\n            self.totals = tuple(map(int, self.OFF.fullmatch(msg).groups()))\\n\\n    def drain(self, *args, **kwargs):\\n        super().drain(*args, **kwargs)\\n        if self.tracking and self.pending and time.monotonic() - self.pending[1] > 1:\\n            raise RuntimeError('MCSC completion timeout')\\n\\n    def returned(self, request, frame):\\n        if (not self.tracking or self.draining or self.totals is not None\\n                or request != self.presented + 1 or (self.done, self.frame) != (request, frame)):\\n            raise RuntimeError('M0P DONE and DQ differ')\\n        self.presented = request\\n        if self.pending is not None:\\n            print('MCS_MATCHED', self.pending[0], request, frame, flush=True)\\n            self.combined += 1\\n            self.pending = None\\n\\n    def finish_scaler(self, result):\\n        if (not self.tracking or self.pending is not None or not self.frame\\n                or self.totals != (self.frame, self.frame - 1, self.frame, self.frame)\\n                or (self.done, self.frame) != (result['request'], result['frame'])\\n                or not 0 <= self.done - self.presented <= (3 if self.draining else 0)):\\n            raise RuntimeError('incomplete MCSC stream')\\n        self.tracking = False\\n        return self.combined\\n\".encode()\ncode=once(code,b\"   if getattr(self,'armed',False):\",b\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\n   if getattr(self,'armed',False):\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n def add42(rows,b):\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\n  c=split(b,5985,8274)\n  need(rows[5985:]==c[:1304],'overlap 42')\n  rows=rows[:5985]+c\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\n  return rows\n prev=P('/run/e850-isp-archive-42')\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\n rows=add42(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\n def add43(rows,b):\n  need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')\n  c=split(b,8274,9226)\n  need(rows[8274:]==c[:1],'overlap 43')\n  rows=rows[:8274]+c\n  need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')\n  return rows\n prev=P('/run/e850-isp-archive-43')\n integrity(prev,'9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f')\n rows=add43(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='e9b512220b8e1057eddfce018a42de909774eae64b7648ceddc539e11f8f4bfe','prefix_43')\n def add44(rows,b):\n  need(sha(b)=='7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff','archive 44')\n  c=split(b,9226,12255)\n  need(rows[9226:]==c[:1],'overlap 44')\n  rows=rows[:9226]+c\n  need(sha(b''.join(rows[9284:12256]))=='cafde9cccc90ec566c678e4ef99606be1fcd49c410f80823fcc83d6590ac613e','stream 44')\n  return rows\n prev=P('/run/e850-isp-archive-44')\n integrity(prev,'7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff')\n rows=add44(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='fb819176d552fe35fee795021d51197755035fbf27dc0e8e6ce82ae57e4e7aee','prefix_44')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857,9059,9103,9123,9124,9155],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.bridge=[rows[-1]]\n mon.drain(False,rows)\n need(mon.last>=12255,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/health.json','2b5650cb524e035b490079cf52648b7aeb9a0a7285dc0e28def06a0ba8b440db')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/gated/health.json','649e1d75bb0924356b133100d131532553dbb87a5e7a422af8816ba080ff8174')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/gated/session.json','13f70c25122881b1f8ba6d45d5c9ea18d53fc407c1a0de5e848cca07f6ea261c')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\ntable={\"e850-isp.py\":[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nprogram=P('/opt/e850-isp')\ninbox=P('/dev/shm/e850-app-e8cf86d889a06239')\ndef unpack(blob):\n need(len(blob)==232431 and sha(blob)=='e8cf86d889a062390d080dcd7032d637b6fa93dd21a0346b28340679c2f349e6','payload')\n data={}\n for k,(n,h) in table.items():\n  need(re.fullmatch('[a-zA-Z0-9@_.-]+',k) and k not in ('.','..') and k not in data,'name')\n  data[k],blob=blob[:n],blob[n:]\n  need(sha(data[k])==h,'input_'+k)\n  if k.endswith('.py'):compile(data[k],k,'exec')\n need(not blob,'trailing')\n return data\ndef source():\n directory(inbox,1000)\n return unpack(checked(inbox/'payload',(232431,'e8cf86d889a062390d080dcd7032d637b6fa93dd21a0346b28340679c2f349e6'),1000))\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\ndef install(data,firmware):\n check=program.parent\n st=check.lstat()\n need(check.resolve(strict=True)==check and st.st_uid==0 and not st.st_mode&0o022,'parent')\n need(not os.path.lexists(program),'conflict')\n program.mkdir(0o700)\n d=program/'firmware'\n d.mkdir(0o700)\n for k,b in firmware.items():finish_file(d/k,b,0o600)\n syncdir(d)\n for k,b in data.items():\n  finish_file(program/k,b,0o644 if k in ['OV5647-ISP.desktop','e850-preview.py','e850-nv12.so','install-icon.py'] or k.endswith('.service') else 0o600)\n program.chmod(0o755)\n syncdir(program)\n syncdir(check)\ndef real_app():\n for k,(n,h) in table.items():\n  p=program/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_nlink==1,'readback_'+k)\n import importlib.util\n spec=importlib.util.spec_from_file_location('broker',program/'e850-isp.py')\n prod=importlib.util.module_from_spec(spec)\n spec.loader.exec_module(prod)\n return prod\ndef software(prod):\n prod.cam.idle()\n prod.inputs()\n prod.color_request()\n prod.cam.thermal()\n need(prod.cam.NOTES==meta,'activation')\n lib=c.CDLL(str(program/'isp.so'))\n need(lib.e850_preview_depth()==4,'depth')\n for k in ['e850_new_preview_ring','e850_run_preview','e850_configure','e850_free_preview']:getattr(lib,k)\n mapping=prod.routes()\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt_route')\n prod.idle_routes(mapping)\n r=sp.run(['/usr/bin/python3','-IB',str(program/'e850-isp.py'),'--compatible'],capture_output=True,timeout=6)\n need(r.returncode==0 and not r.stdout and not r.stderr,'condition')\n say('SERVICE_CHECK',len(mapping),prod.cam.thermal())\n for k in ['e850-isp@.service','e850-isp-icon@.service']:need(not os.path.lexists(P('/etc/systemd/system')/k),'active_unit')\n r=sp.run(['systemd-analyze','verify','--man=no',str(program/'e850-isp@.service'),str(program/'e850-isp-icon@.service')],capture_output=True,timeout=10)\n say('UNITS',r.returncode,len(r.stdout),len(r.stderr))\n if r.stderr or r.stdout:\n  with (program/'unit-check.log').open('xb') as f:f.write(r.stdout+r.stderr)\n need(r.returncode==0,'units')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n stage_changes()\n cam,ops,co,lib,col,render=setup()\n with ExitStack() as stack:\n  need(stack.enter_context(cam.camera_owner()),'busy')\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='app-'))\n  mon=attach(cam,stack,ops,work)\n  data=source()\n  firmware={k:checked(fw/k,pin) for k,pin in {**libs,'setfile_ov5647.bin':pins['setfile_ov5647.bin']}.items()}\n  need(shutil.disk_usage(program.parent).free>256*1024**2+sum(map(len,data.values()))+sum(map(len,firmware.values()))+2*1024**2,'reserve')\n  healthy(cam);mon.drain(False)\n  install(data,firmware)\n  mon.drain(False)\n  say('STAGED',len(data),len(firmware),mon.last)\n  software(real_app())\n  mon.drain(False);healthy(cam)\n  say('INACTIVE',mon.last,mon.peak)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n  raise SystemExit(1)\n else:say('COLLECTED')"
compile(pr,'entry','exec')
import gzip,base64
raw=pr.encode()
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-ready-'+token+'/check.py'
job='e850-isp-ready-'+token
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')
extra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)
extra.append("journalctl -b -u "+job+" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show "+job+" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
print('UNIT',token)
extra.insert(0,"test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)")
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

### 16:40 KST 결과

866c07a에서 별도 설치 경로에 충돌이 없음을 확인했다. 실물 비활성 배치를 위해 원본을 보존하고 사용자 전송과 root 검사를 분리했다. 현물 running, 가용 /boot 281708 KiB, /run 720744 KiB, /dev/shm 1836148 KiB. /opt/e850-isp와 두 신규 서비스, 두 소켓이 없다. 기존 RAW 프로그램 287b3bef… 및 표시기 181e37c1… 보존. HWI 174는 GIC-0의 Linux IRQ 139 하나다. e850-platform-obs-33d17187a225.json ee73f4fc3375e3dd28b7f66f6f319b0e3452dc5a615b5fde8c8d568045bae62d. 소프트웨어 12개만 232431 B e8cf86d889a062390d080dcd7032d637b6fa93dd21a0346b28340679c2f349e6. 세 펌웨어는 보드의 기존 비공개 검증본, 새 디렉터리 0700 파일 0600으로 분리한다. WSL에서 수신 원문 일치, 변조 3종·중복 배치 거부, 공개 범위, 12256의 새로운 오류·로그 공백·과거 원문 변조와 정상 경로 확인. 대상을 여는 명령 없이 모듈·DT·IRQ·공유 라이브러리·systemd를 확인하는 제어기 99d0a80fab5bf38b2acdc79311ef8182cbec41b4854ba134626aa9085ebe6aa1. 35단계 최장 912. 영구 활성화와 기동은 포함하지 않았다.

### 실제 설치 경로의 서비스와 두 로컬 소켓의 열기·닫기 모의

WSL Ubuntu · SHA256 `3d638becb1c9651273f2995d477068945a038823cbf162242936b5660fb7accd`

```bash
python3 -IB - <<'PY'
import json,types,os,hashlib,re,tempfile
from pathlib import Path as P
from unittest.mock import patch
from contextlib import ExitStack
d=P.home()/'.local/share/e850-evidence'

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b'class Watch(cam.Monitor):',b'class Watch(ScalerEvents,cam.Monitor):')\ncode+=b'\\n'+\"class ScalerEvents:\\n    \\\"\\\"\\\"Mixin for the verified four-slot SS1 stream with one I0S job at a time.\\n\\n    The MCS ISR handles both status bits in one call. Do not authorize a\\n    second submission on the warning alone. Match the resulting DONE to\\n    e850_run_preview's checked DQ before publishing that frame.\\n    \\\"\\\"\\\"\\n    MODULES = {\\n        'fimc_is': '16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5',\\n        'is_cis_ov5647': '0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c',\\n    }\\n    BOTH = '[@][0][HW:MCS0][WRN]107:start/end overlapped!! (0x3)'\\n    DONE = re.compile(r'\\\\[@\\\\]\\\\[0\\\\]\\\\[M0P\\\\]\\\\[F([0-9]+)\\\\] DONE\\\\(([0-3])\\\\)')\\n    OFF = re.compile(r'\\\\[@\\\\]\\\\[HW:MCS0\\\\]fs\\\\((\\\\d+)\\\\), cl\\\\((\\\\d+)\\\\), fe\\\\((\\\\d+)\\\\), dma\\\\((\\\\d+)\\\\)')\\n    tracking = False\\n\\n    def begin_scaler(self, camera, depth):\\n        if (self.tracking or depth != 4 or self.last is None\\n                or camera.NOTES != self.MODULES or not camera.compatible()):\\n            raise RuntimeError('unverified MCSC stream')\\n        self.done = self.presented = self.frame = self.combined = 0\\n        self.pending = self.totals = None\\n        self.draining = False\\n        self.tracking = True\\n\\n    def inspect(self, record, collect):\\n        if not self.tracking:\\n            return super().inspect(record, collect)\\n        prev = self.last\\n        try:\\n            super().inspect(record, collect)\\n        except RuntimeError as exc:\\n            # The parent has already validated record framing and continuity.\\n            if (collect or self.last != prev + 1\\n                    or str(exc) != f'kernel {self.last} {self.BOTH}'\\n                    or record.split(b';', 1)[1] != self.BOTH.encode() + b'\\\\n'\\n                    or self.pending is not None or self.totals is not None\\n                    or self.done != self.presented or self.draining):\\n                raise\\n            self.pending = (self.last, time.monotonic())\\n            print('MCS_PENDING', self.last, self.done + 1, flush=True)\\n            return\\n        msg = record.split(b';', 1)[1].split(b'\\\\n', 1)[0].decode(errors='replace')\\n        match = self.DONE.fullmatch(msg)\\n        if match:\\n            frame, index = map(int, match.groups())\\n            if (self.totals is not None or index != self.done % 4 or frame <= self.frame\\n                    or (not self.draining and self.done != self.presented)):\\n                raise RuntimeError('M0P completion sequence')\\n            self.frame = frame\\n            self.done += 1\\n        elif self.OFF.fullmatch(msg):\\n            if self.totals is not None or self.pending is not None:\\n                raise RuntimeError('unexpected MCSC stop')\\n            self.totals = tuple(map(int, self.OFF.fullmatch(msg).groups()))\\n\\n    def drain(self, *args, **kwargs):\\n        super().drain(*args, **kwargs)\\n        if self.tracking and self.pending and time.monotonic() - self.pending[1] > 1:\\n            raise RuntimeError('MCSC completion timeout')\\n\\n    def returned(self, request, frame):\\n        if (not self.tracking or self.draining or self.totals is not None\\n                or request != self.presented + 1 or (self.done, self.frame) != (request, frame)):\\n            raise RuntimeError('M0P DONE and DQ differ')\\n        self.presented = request\\n        if self.pending is not None:\\n            print('MCS_MATCHED', self.pending[0], request, frame, flush=True)\\n            self.combined += 1\\n            self.pending = None\\n\\n    def finish_scaler(self, result):\\n        if (not self.tracking or self.pending is not None or not self.frame\\n                or self.totals != (self.frame, self.frame - 1, self.frame, self.frame)\\n                or (self.done, self.frame) != (result['request'], result['frame'])\\n                or not 0 <= self.done - self.presented <= (3 if self.draining else 0)):\\n            raise RuntimeError('incomplete MCSC stream')\\n        self.tracking = False\\n        return self.combined\\n\".encode()\ncode=once(code,b\"   if getattr(self,'armed',False):\",b\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\n   if getattr(self,'armed',False):\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n def add42(rows,b):\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\n  c=split(b,5985,8274)\n  need(rows[5985:]==c[:1304],'overlap 42')\n  rows=rows[:5985]+c\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\n  return rows\n prev=P('/run/e850-isp-archive-42')\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\n rows=add42(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\n def add43(rows,b):\n  need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')\n  c=split(b,8274,9226)\n  need(rows[8274:]==c[:1],'overlap 43')\n  rows=rows[:8274]+c\n  need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')\n  return rows\n prev=P('/run/e850-isp-archive-43')\n integrity(prev,'9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f')\n rows=add43(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='e9b512220b8e1057eddfce018a42de909774eae64b7648ceddc539e11f8f4bfe','prefix_43')\n def add44(rows,b):\n  need(sha(b)=='7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff','archive 44')\n  c=split(b,9226,12255)\n  need(rows[9226:]==c[:1],'overlap 44')\n  rows=rows[:9226]+c\n  need(sha(b''.join(rows[9284:12256]))=='cafde9cccc90ec566c678e4ef99606be1fcd49c410f80823fcc83d6590ac613e','stream 44')\n  return rows\n prev=P('/run/e850-isp-archive-44')\n integrity(prev,'7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff')\n rows=add44(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='fb819176d552fe35fee795021d51197755035fbf27dc0e8e6ce82ae57e4e7aee','prefix_44')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857,9059,9103,9123,9124,9155],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.bridge=[rows[-1]]\n mon.drain(False,rows)\n need(mon.last>=12255,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/health.json','2b5650cb524e035b490079cf52648b7aeb9a0a7285dc0e28def06a0ba8b440db')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/gated/health.json','649e1d75bb0924356b133100d131532553dbb87a5e7a422af8816ba080ff8174')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/gated/session.json','13f70c25122881b1f8ba6d45d5c9ea18d53fc407c1a0de5e848cca07f6ea261c')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\ntable={\"e850-isp.py\":[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nprogram=P('/opt/e850-isp')\ndef real_app():\n for k,(n,h) in table.items():\n  p=program/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_nlink==1,'readback_'+k)\n import importlib.util\n spec=importlib.util.spec_from_file_location('broker',program/'e850-isp.py')\n prod=importlib.util.module_from_spec(spec)\n spec.loader.exec_module(prod)\n return prod\ndef combine(meta,initial,log,ring):\n number=lambda r:int(r.split(b',',2)[1])\n def check(rows,first):\n  for i,row in enumerate(rows,first):\n   need(row.endswith(b'\\n') and number(row)==i and b';' in row,'journal_sequence')\n need(meta and ring and number(meta[-1])==initial,'log_bound')\n first=number(meta[0])\n check(meta,first)\n data=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',log)[1:]\n need(b''.join(data)==log,'bad_log')\n check(data,initial+1)\n start=number(ring[0])\n check(ring,start)\n end=initial+len(data)\n need(start<=end<=number(ring[-1]),'no_live_overlap')\n rows=meta+data\n at=max(start,first)\n need(rows[at-first:]==ring[at-start:end-start+1],'tail_mismatch')\n rows.extend(ring[end-start+1:])\n return b''.join(rows),b''.join(rows[initial-first:]),ring[end-start+1:]\ndef tail(work,initial,mon):\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  ring=[]\n  for _ in range(18000):\n   try:ring.append(os.read(fd,65536))\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if ring:raise\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n whole,last,new=combine(mon.bridge,initial,(work/'camera.kmsg').read_bytes(),ring)\n need(len(whole)<8388608 and whole.endswith(last),'size')\n with (work/'tail.kmsg').open('xb') as f:need(f.write(last)==len(last),'short_tail')\n with P('/run/e850-isp-archive-46').open('xb') as f:need(f.write(whole)==len(whole),'short_archive')\n mon.armed=False\n mon.bridge=None\n for row in new:mon.inspect(row,False)\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\nclientcode=\"from pathlib import Path as P\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\ndef ready():\\n start=time.monotonic()\\n while True:\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\n  if all(p.exists() for p in paths):\\n   for p in paths:\\n    st=p.lstat()\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\n   return\\n  assert time.monotonic()-start<6\\n  time.sleep(.05)\\ndef launch(app,name,h,flag,code,limit):\\n ready()\\n p=P('/opt/e850-'+app)\\n b=(p/name).read_bytes()\\n assert hashlib.sha256(b).hexdigest()==h\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\n args=shlex.split(line)\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\n assert job.returncode==0\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\nmissed={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ninit=tk.Tk.__init__\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw)\\\\n self.after(36000,self.quit)\\\\ntk.Tk.__init__=safe\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n==1:\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n  window.after(30000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\n if n in (4,24,64):\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\n  window.winfo_pointerxy()\\\\n  b=pixels(panel)\\\\n  samples[n]=b\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\nsys.argv=sys.argv[2:]\\\\ntry:\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\n except SystemExit as e:assert e.code==0\\\\nfinally:\\\\n for n,b in missed.items():\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\nassert len(frames)>=180 and 29_000_000_000<=frames[-1]-frames[0]<36_000_000_000\\\\nassert len(samples)==len(set(samples.values()))==3\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\",42)\\nready()\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\"from pathlib import Path as P\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\nsys.argv=sys.argv[2:]\\\\ntimes=[]\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\ndef notice(self,*a,**kw):\\\\n result=show(self,*a,**kw)\\\\n if kw.get('image'):\\\\n  times.append(time.monotonic_ns())\\\\n  if len(times)==1:\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n   w=self.master\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\n return result\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\nexcept SystemExit as e:assert e.code==0\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\",14)\\nready()\\nprint('CLIENT_RETURNED',flush=True)\"\ndef client(nonce):\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\ndef trial(prod,ops,work,nonce,stack):\n import pwd\n mon=attach(prod.cam,stack,ops,work)\n initial=mon.last\n pid=os.getpid()\n log=stack.enter_context((work/'camera.kmsg').open('ab',buffering=0))\n class Live(prod.Monitor):\n  armed=True\n  def inspect(self,record,collect):\n   if self.armed:need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n   need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n  def drain(self,*a,**kw):\n   super().drain(*a,**kw)\n   if os.getpid()==pid:\n    if proc.poll() is not None:prod.cam.stop()\n    need(time.monotonic()-start<63,'client_overrun')\n live=Live(mon.fd)\n live.last=initial\n live.bridge=mon.bridge\n account=pwd.getpwnam('e850')\n need(account.pw_uid==account.pw_gid==1000,'user')\n for k in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(k,prod.cam.stop)\n need(not prod.cam.STOP and not os.path.lexists('/run/e850-camera/latest'),'entry')\n start=time.monotonic()\n proc=client(nonce)\n try:\n  prod.serve(account,live)\n finally:\n  try:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)\n    out,_=proc.communicate(timeout=3)\n   with (work/'client.txt').open('xb') as f:f.write(out[:32768])\n   for line in out.splitlines():\n    if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',line):\n     say(*line.decode().split())\n   say('CLIENT',proc.returncode)\n  finally:\n   with (work/'health.json').open('x') as f:\n    json.dump(dict(first=initial,last=live.last,peak=live.peak,dvfs=read(prod.cam.CORE/'debug/en_dvfs'),cam=read(prod.cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (prod.cam.CORE,prod.cam.CIS)],use=[read(p/'power/runtime_usage') for p in (prod.cam.CORE,prod.cam.CIS)],storage=read('/sys/fs/ext4/mmcblk0p24/errors_count'),tainted=read('/proc/sys/kernel/tainted')),f)\n   with (work/'session.json').open('x') as f:\n    json.dump(dict(client=proc.returncode,broker=table['e850-isp.py'][1],trial=nonce),f)\n   tail(work,initial,live)\n need(proc.returncode==0 and b'CLIENT_RETURNED' in out,'viewer_exit')\n need(b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'display')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n stage_changes()\n cam,ops,co,lib,col,render=setup()\n prod=real_app()\n prod.cam.idle();prod.inputs()\n mapping=prod.routes()\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt_route')\n prod.idle_routes(mapping)\n need(sha(clientcode.encode())=='dab1f5a3d4f17d340f711172c323bf5bef9084256bbaed4dec82d7fef1e1daf8','client_sha')\n for p in [prod.ISP_HOME,prod.cam.HOME]:need(not os.path.lexists(p/'preview.sock'),'occupied')\n work=candidate/'switch'\n work.mkdir(0o700)\n try:\n  with ExitStack() as stack:trial(prod,ops,work,nonce,stack)\n except BaseException:\n  with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n  raise\n finally:\n  try:\n   healthy(cam)\n   prod.idle_routes(mapping)\n   need(prod.PARAM.read_bytes()==prod.DEFAULT and read(cam.PRINTK).split()==['8','4','1','7'],'restore')\n   for p in [prod.ISP_HOME,prod.cam.HOME]:need(not os.path.lexists(p/'preview.sock'),'socket_left')\n   say('IRQ_RESTORED',4)\n  finally:export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n  raise SystemExit(1)\n else:say('COLLECTED')",g)
outer=g
g=g['_g']
assert g['dest']('isp.so')==g['candidate']/'isp.so' and g['dest']('color.py')==g['candidate']/'color.py'
assert g['dest']('camera.py')==g['base']/'camera.py'
cam=g['types'].ModuleType('camera')
p=P('tools/desktop/e850-camera.py')
cam.__file__=str(p)
assert g['sha'](p.read_bytes())==g['pins']['camera.py'][1]
exec(compile(p.read_bytes(),str(p),'exec'),vars(cam))
cam.thermal=lambda:52000
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
ops={'FAULT':re.compile(plan['fault'],re.I),'BENIGN':re.compile(plan['benign'])}
start=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
assert g['sha'](start)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'
prev=(d/'e850-isp-observation-4hcsm008/tail.kmsg').read_bytes()
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
msgs=[b'good',b'OV5647 preview CSI drained FS=FE=5',b'OV5647 preview standby select failed (-5)',b'OV5647 preview drain failed (-110)',b'CSIS CRC error',b'itmon timeout',b'gap',b'no-overlap']+[split(prev)[n-2719].split(b';',1)[1].strip() for n in (3114,3126,3130,3145)]
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
msgs+=[split(hist)[n-1325].split(b';',1)[1].strip() for n in (2953,2955,2973,2976,3202,3220)]
hist2=(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes()
msgs+=[split(hist2)[n-1774].split(b';',1)[1].strip() for n in (3593,3596,3597,3645)]
hist3=(d/'e850-isp-history-6nt9hmrz/prefix.kmsg').read_bytes()
msgs+=[split(hist3)[n-2118].split(b';',1)[1].strip() for n in (3954,3993,4011)]
hist4=(d/'e850-isp-history-ujf4jzn3/prefix.kmsg').read_bytes()
msgs+=[split(hist4)[n-2420].split(b';',1)[1].strip() for n in [4279,4324]]
hist5=(d/'e850-isp-history-16on7j5_/prefix.kmsg').read_bytes()
msgs+=[split(hist5)[n-2787].split(b';',1)[1].strip() for n in []]
hist6=(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes()
msgs+=[split(hist6)[n-3407].split(b';',1)[1].strip() for n in [5329,5330,5331]]
hist7=(d/'e850-isp-history-sl068txw/prefix.kmsg').read_bytes()
msgs+=[split(hist7)[n-3825].split(b';',1)[1].strip() for n in [5765,5766,5767]]
hist8=(d/'e850-isp-history-10bqu56g/prefix.kmsg').read_bytes()
msgs+=[split(hist8)[n-4260].split(b';',1)[1].strip() for n in []]
hist9=(d/'e850-isp-history-au_nlt_i/prefix.kmsg').read_bytes()
msgs+=[split(hist9)[n-5046].split(b';',1)[1].strip() for n in []]
hist10=(d/'e850-isp-history-7wot6n00/prefix.kmsg').read_bytes()
msgs+=[split(hist10)[n-5985].split(b';',1)[1].strip() for n in []]
hist11=(d/'e850-isp-history-uf6np8t0/prefix.kmsg').read_bytes()
msgs+=[split(hist11)[n-8274].split(b';',1)[1].strip() for n in [9059,9103,9123]]
hist12=(d/'e850-isp-history-a6za4cpz/prefix.kmsg').read_bytes()
msgs+=[split(hist12)[n-9226].split(b';',1)[1].strip() for n in []]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4',b'corrupt5',b'corrupt6',b'corrupt7',b'corrupt8',b'corrupt9',b'corrupt10',b'corrupt11',b'corrupt12']
msgs=msgs[:2]+[msgs[4],msgs[6],msgs[-1]]
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist12)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'12257' if msg==b'gap' else b'12256')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   if str(path)=='/run/e850-isp-archive-34':return hist2+(b'!' if msg==b'corrupt2' else b'')
   if str(path)=='/run/e850-isp-archive-35':return hist3+(b'!' if msg==b'corrupt3' else b'')
   if str(path)=='/run/e850-isp-archive-36':return hist4+(b'!' if msg==b'corrupt4' else b'')
   if str(path)=='/run/e850-isp-archive-37':return hist5+(b'!' if msg==b'corrupt5' else b'')
   if str(path)=='/run/e850-isp-archive-38':return hist6+(b'!' if msg==b'corrupt6' else b'')
   if str(path)=='/run/e850-isp-archive-39':return hist7+(b'!' if msg==b'corrupt7' else b'')
   if str(path)=='/run/e850-isp-archive-40':return hist8+(b'!' if msg==b'corrupt8' else b'')
   if str(path)=='/run/e850-isp-archive-41':return hist9+(b'!' if msg==b'corrupt9' else b'')
   if str(path)=='/run/e850-isp-archive-42':return hist10+(b'!' if msg==b'corrupt10' else b'')
   if str(path)=='/run/e850-isp-archive-43':return hist11+(b'!' if msg==b'corrupt11' else b'')
   if str(path)=='/run/e850-isp-archive-44':return hist12+(b'!' if msg==b'corrupt12' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==12256
   except RuntimeError as e:assert i>=2;print(i,str(e)[:28])
   else:assert i<2

import ast
cl=outer['clientcode']
assert hashlib.sha256(cl.encode()).hexdigest()=='dab1f5a3d4f17d340f711172c323bf5bef9084256bbaed4dec82d7fef1e1daf8'
calls=[n for n in ast.parse(cl).body if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and getattr(n.value.func,'id',None)=='launch']
assert len(calls)==2
for n in calls:
 app,name,h,fl,script,t=map(ast.literal_eval,n.value.args)
 assert h==hashlib.sha256((P('tools/desktop')/name).read_bytes()).hexdigest()
 compile(script,app,'exec')
 assert 'WM_DELETE_WINDOW' in script and 'os.path.lexists' in script
 assert 'runpy.run_path(str(source)' in script and fl in (P('tools/desktop')/name).read_text()
 assert t in (42,14)
import sys,types,socket,threading,time,pwd
assert os.getuid()==1000
with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
 folder=P(folder)
 dst=folder/'app'
 dst.mkdir()
 for k,(size,h) in outer['table'].items():
  src=P('tools/desktop')/k
  if k=='e850-ov-raw-pair.py':src=P('tools/functional-acceptance')/k
  if k=='isp.so':src=P('/tmp/e850-isp-stream-3o1irhf_/arm64-real.so')
  if k=='e850-nv12.so':src=P('/tmp/e850-isp-preview-1y2j7lso/arm64-nv12.so')
  assert src.stat().st_size==size and hashlib.sha256(src.read_bytes()).hexdigest()==h
  (dst/k).write_bytes(src.read_bytes())
 outer['program']=dst
 with patch.dict(outer,{'integrity':lambda p,h:None}):prod=outer['real_app']()
 prod.ISP_HOME=folder/'isp';prod.cam.HOME=folder/'raw'
 paths=[d/'preview.sock' for d in (prod.ISP_HOME,prod.cam.HOME)]
 prod.cam.thermal=lambda:45000
 seen=[]
 class M:
  last=1
  def drain(self,a):
   assert not a and time.monotonic()-start<5
 def serve(*args):
  assert not any(p.exists() for p in paths)
  seen.append(len(args))
  if len(seen)==2:prod.cam.stop()
  args[0].sendall(b'D')
 prod.isp_session=prod.cam.session=serve
 def consumer():
  for loc,hello in [(0,b'X'),(0,prod.wire.HELLO),(1,b'')]:
   while not all(p.exists() and (p.stat().st_mode&0o777)==0o660 for p in paths):
    time.sleep(.003)
    assert time.monotonic()-start<5
   with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as viewer:
    viewer.settimeout(1)
    viewer.connect(str(paths[loc]))
    if hello:viewer.sendall(hello)
    if hello==b'X':
     assert not viewer.recv(1)
    else:
     if not loc:assert viewer.recv(1)==b'R'
     assert viewer.recv(1)==b'D'
     assert not viewer.recv(1)
  seen.append('end')
 orig=P.lstat
 def fake(p):
  st=orig(p)
  if p==prod.ISP_HOME:return types.SimpleNamespace(st_gid=1000,st_uid=0,st_mode=st.st_mode)
  return st
 start=time.monotonic()
 with patch.object(os,'geteuid',return_value=0),patch.object(os,'chown'),patch.object(P,'lstat',fake):
  th=threading.Thread(target=consumer,daemon=True);th.start()
  prod.serve(types.SimpleNamespace(pw_uid=1000,pw_gid=1000),M())
  th.join(2)
 assert not th.is_alive() and seen==[2,4,'end'] and not any(p.exists() for p in paths)
 print('REAL_BROKER_HANDSHAKE_OK',seen)
PY
```

### FTDI 수신 감시 및 일반 계정의 ISP·RAW 창 순차 시험

WSL Ubuntu · SHA256 `bc3a4fb28a6f8fc0a2538780e686b4cd5fe348a94bb7c1d2568da5e1ad706c6d`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+155\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"]}\\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\\ncandidate=base/'stream-39bb57f2b9da48bb'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b'class Watch(cam.Monitor):',b'class Watch(ScalerEvents,cam.Monitor):')\\ncode+=b'\\\\n'+\\\"class ScalerEvents:\\\\n    \\\\\\\"\\\\\\\"\\\\\\\"Mixin for the verified four-slot SS1 stream with one I0S job at a time.\\\\n\\\\n    The MCS ISR handles both status bits in one call. Do not authorize a\\\\n    second submission on the warning alone. Match the resulting DONE to\\\\n    e850_run_preview's checked DQ before publishing that frame.\\\\n    \\\\\\\"\\\\\\\"\\\\\\\"\\\\n    MODULES = {\\\\n        'fimc_is': '16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5',\\\\n        'is_cis_ov5647': '0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c',\\\\n    }\\\\n    BOTH = '[@][0][HW:MCS0][WRN]107:start/end overlapped!! (0x3)'\\\\n    DONE = re.compile(r'\\\\\\\\[@\\\\\\\\]\\\\\\\\[0\\\\\\\\]\\\\\\\\[M0P\\\\\\\\]\\\\\\\\[F([0-9]+)\\\\\\\\] DONE\\\\\\\\(([0-3])\\\\\\\\)')\\\\n    OFF = re.compile(r'\\\\\\\\[@\\\\\\\\]\\\\\\\\[HW:MCS0\\\\\\\\]fs\\\\\\\\((\\\\\\\\d+)\\\\\\\\), cl\\\\\\\\((\\\\\\\\d+)\\\\\\\\), fe\\\\\\\\((\\\\\\\\d+)\\\\\\\\), dma\\\\\\\\((\\\\\\\\d+)\\\\\\\\)')\\\\n    tracking = False\\\\n\\\\n    def begin_scaler(self, camera, depth):\\\\n        if (self.tracking or depth != 4 or self.last is None\\\\n                or camera.NOTES != self.MODULES or not camera.compatible()):\\\\n            raise RuntimeError('unverified MCSC stream')\\\\n        self.done = self.presented = self.frame = self.combined = 0\\\\n        self.pending = self.totals = None\\\\n        self.draining = False\\\\n        self.tracking = True\\\\n\\\\n    def inspect(self, record, collect):\\\\n        if not self.tracking:\\\\n            return super().inspect(record, collect)\\\\n        prev = self.last\\\\n        try:\\\\n            super().inspect(record, collect)\\\\n        except RuntimeError as exc:\\\\n            # The parent has already validated record framing and continuity.\\\\n            if (collect or self.last != prev + 1\\\\n                    or str(exc) != f'kernel {self.last} {self.BOTH}'\\\\n                    or record.split(b';', 1)[1] != self.BOTH.encode() + b'\\\\\\\\n'\\\\n                    or self.pending is not None or self.totals is not None\\\\n                    or self.done != self.presented or self.draining):\\\\n                raise\\\\n            self.pending = (self.last, time.monotonic())\\\\n            print('MCS_PENDING', self.last, self.done + 1, flush=True)\\\\n            return\\\\n        msg = record.split(b';', 1)[1].split(b'\\\\\\\\n', 1)[0].decode(errors='replace')\\\\n        match = self.DONE.fullmatch(msg)\\\\n        if match:\\\\n            frame, index = map(int, match.groups())\\\\n            if (self.totals is not None or index != self.done % 4 or frame <= self.frame\\\\n                    or (not self.draining and self.done != self.presented)):\\\\n                raise RuntimeError('M0P completion sequence')\\\\n            self.frame = frame\\\\n            self.done += 1\\\\n        elif self.OFF.fullmatch(msg):\\\\n            if self.totals is not None or self.pending is not None:\\\\n                raise RuntimeError('unexpected MCSC stop')\\\\n            self.totals = tuple(map(int, self.OFF.fullmatch(msg).groups()))\\\\n\\\\n    def drain(self, *args, **kwargs):\\\\n        super().drain(*args, **kwargs)\\\\n        if self.tracking and self.pending and time.monotonic() - self.pending[1] > 1:\\\\n            raise RuntimeError('MCSC completion timeout')\\\\n\\\\n    def returned(self, request, frame):\\\\n        if (not self.tracking or self.draining or self.totals is not None\\\\n                or request != self.presented + 1 or (self.done, self.frame) != (request, frame)):\\\\n            raise RuntimeError('M0P DONE and DQ differ')\\\\n        self.presented = request\\\\n        if self.pending is not None:\\\\n            print('MCS_MATCHED', self.pending[0], request, frame, flush=True)\\\\n            self.combined += 1\\\\n            self.pending = None\\\\n\\\\n    def finish_scaler(self, result):\\\\n        if (not self.tracking or self.pending is not None or not self.frame\\\\n                or self.totals != (self.frame, self.frame - 1, self.frame, self.frame)\\\\n                or (self.done, self.frame) != (result['request'], result['frame'])\\\\n                or not 0 <= self.done - self.presented <= (3 if self.draining else 0)):\\\\n            raise RuntimeError('incomplete MCSC stream')\\\\n        self.tracking = False\\\\n        return self.combined\\\\n\\\".encode()\\ncode=once(code,b\\\"   if getattr(self,'armed',False):\\\",b\\\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\\\n   if getattr(self,'armed',False):\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n def add36(rows,b):\\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\\n  c=split(b,2420,4401)\\n  need(rows[2420:]==c[:1651],'overlap 36')\\n  rows=rows[:2420]+c\\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\\n  return rows\\n prev=P('/run/e850-isp-archive-36')\\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\\n rows=add36(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\\n def add37(rows,b):\\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\\n  c=split(b,2787,4793)\\n  need(rows[2787:]==c[:1615],'overlap 37')\\n  rows=rows[:2787]+c\\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\\n  return rows\\n prev=P('/run/e850-isp-archive-37')\\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\\n rows=add37(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\\n def add38(rows,b):\\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\\n  c=split(b,3407,5461)\\n  need(rows[3407:]==c[:1387],'overlap 38')\\n  rows=rows[:3407]+c\\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\\n  return rows\\n prev=P('/run/e850-isp-archive-38')\\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\\n rows=add38(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\\n def add39(rows,b):\\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\\n  c=split(b,3825,5911)\\n  need(rows[3825:]==c[:1637],'overlap 39')\\n  rows=rows[:3825]+c\\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\\n  return rows\\n prev=P('/run/e850-isp-archive-39')\\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\\n rows=add39(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\\n def add40(rows,b):\\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\\n  c=split(b,4260,6378)\\n  need(rows[4260:]==c[:1652],'overlap 40')\\n  rows=rows[:4260]+c\\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\\n  return rows\\n prev=P('/run/e850-isp-archive-40')\\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\\n rows=add40(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\\n def add41(rows,b):\\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\\n  c=split(b,5046,7288)\\n  need(rows[5046:]==c[:1333],'overlap 41')\\n  rows=rows[:5046]+c\\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\\n  return rows\\n prev=P('/run/e850-isp-archive-41')\\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\\n rows=add41(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\\n def add42(rows,b):\\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\\n  c=split(b,5985,8274)\\n  need(rows[5985:]==c[:1304],'overlap 42')\\n  rows=rows[:5985]+c\\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\\n  return rows\\n prev=P('/run/e850-isp-archive-42')\\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\\n rows=add42(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\\n def add43(rows,b):\\n  need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')\\n  c=split(b,8274,9226)\\n  need(rows[8274:]==c[:1],'overlap 43')\\n  rows=rows[:8274]+c\\n  need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')\\n  return rows\\n prev=P('/run/e850-isp-archive-43')\\n integrity(prev,'9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f')\\n rows=add43(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='e9b512220b8e1057eddfce018a42de909774eae64b7648ceddc539e11f8f4bfe','prefix_43')\\n def add44(rows,b):\\n  need(sha(b)=='7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff','archive 44')\\n  c=split(b,9226,12255)\\n  need(rows[9226:]==c[:1],'overlap 44')\\n  rows=rows[:9226]+c\\n  need(sha(b''.join(rows[9284:12256]))=='cafde9cccc90ec566c678e4ef99606be1fcd49c410f80823fcc83d6590ac613e','stream 44')\\n  return rows\\n prev=P('/run/e850-isp-archive-44')\\n integrity(prev,'7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff')\\n rows=add44(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='fb819176d552fe35fee795021d51197755035fbf27dc0e8e6ce82ae57e4e7aee','prefix_44')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857,9059,9103,9123,9124,9155],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.bridge=[rows[-1]]\\n mon.drain(False,rows)\\n need(mon.last>=12255,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/health.json','2b5650cb524e035b490079cf52648b7aeb9a0a7285dc0e28def06a0ba8b440db')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/gated/health.json','649e1d75bb0924356b133100d131532553dbb87a5e7a422af8816ba080ff8174')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/gated/session.json','13f70c25122881b1f8ba6d45d5c9ea18d53fc407c1a0de5e848cca07f6ea261c')\\n directory(base,0)\\n directory(candidate,0)\\n for key,pin in updates.items():checked(dest(key),pin)\\n current()\\ntable={\\\"e850-isp.py\\\":[17381,\\\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\\\"],\\\"e850-preview.py\\\":[17038,\\\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\\\"],\\\"e850-camera.py\\\":[19487,\\\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\\\"],\\\"e850_ov5647_color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"],\\\"e850_isp_stream.py\\\":[7810,\\\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\\\"],\\\"install-icon.py\\\":[2024,\\\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\\\"],\\\"OV5647-ISP.desktop\\\":[260,\\\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\\\"],\\\"e850-isp@.service\\\":[466,\\\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\\\"],\\\"e850-isp-icon@.service\\\":[574,\\\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\\\"],\\\"e850-ov-raw-pair.py\\\":[2767,\\\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\\\"],\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"e850-nv12.so\\\":[69144,\\\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\\\"]}\\nprogram=P('/opt/e850-isp')\\ndef real_app():\\n for k,(n,h) in table.items():\\n  p=program/k\\n  integrity(p,h)\\n  need(p.stat().st_size==n and p.stat().st_nlink==1,'readback_'+k)\\n import importlib.util\\n spec=importlib.util.spec_from_file_location('broker',program/'e850-isp.py')\\n prod=importlib.util.module_from_spec(spec)\\n spec.loader.exec_module(prod)\\n return prod\\ndef combine(meta,initial,log,ring):\\n number=lambda r:int(r.split(b',',2)[1])\\n def check(rows,first):\\n  for i,row in enumerate(rows,first):\\n   need(row.endswith(b'\\\\n') and number(row)==i and b';' in row,'journal_sequence')\\n need(meta and ring and number(meta[-1])==initial,'log_bound')\\n first=number(meta[0])\\n check(meta,first)\\n data=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',log)[1:]\\n need(b''.join(data)==log,'bad_log')\\n check(data,initial+1)\\n start=number(ring[0])\\n check(ring,start)\\n end=initial+len(data)\\n need(start<=end<=number(ring[-1]),'no_live_overlap')\\n rows=meta+data\\n at=max(start,first)\\n need(rows[at-first:]==ring[at-start:end-start+1],'tail_mismatch')\\n rows.extend(ring[end-start+1:])\\n return b''.join(rows),b''.join(rows[initial-first:]),ring[end-start+1:]\\ndef tail(work,initial,mon):\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  ring=[]\\n  for _ in range(18000):\\n   try:ring.append(os.read(fd,65536))\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if ring:raise\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n whole,last,new=combine(mon.bridge,initial,(work/'camera.kmsg').read_bytes(),ring)\\n need(len(whole)<8388608 and whole.endswith(last),'size')\\n with (work/'tail.kmsg').open('xb') as f:need(f.write(last)==len(last),'short_tail')\\n with P('/run/e850-isp-archive-46').open('xb') as f:need(f.write(whole)==len(whole),'short_archive')\\n mon.armed=False\\n mon.bridge=None\\n for row in new:mon.inspect(row,False)\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\nclientcode=\\\"from pathlib import Path as P\\\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\\\ndef ready():\\\\n start=time.monotonic()\\\\n while True:\\\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\\\n  if all(p.exists() for p in paths):\\\\n   for p in paths:\\\\n    st=p.lstat()\\\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\\\n   return\\\\n  assert time.monotonic()-start<6\\\\n  time.sleep(.05)\\\\ndef launch(app,name,h,flag,code,limit):\\\\n ready()\\\\n p=P('/opt/e850-'+app)\\\\n b=(p/name).read_bytes()\\\\n assert hashlib.sha256(b).hexdigest()==h\\\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\\\n args=shlex.split(line)\\\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\\\n assert job.returncode==0\\\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\\\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\\\\\nfrom pathlib import Path as P\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\ndst.mkdir(0o700)\\\\\\\\nlib=c.CDLL('libX11.so.6')\\\\\\\\nptr=c.c_void_p\\\\\\\\ndef fn(name,restype,*args):\\\\\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\\\\\nclass XImage(c.Structure):\\\\\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\\\\\ndef pixels(panel):\\\\\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\\\\\n d=op(None)\\\\\\\\n assert d\\\\\\\\n try:\\\\\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\\\\\n  assert p\\\\\\\\n  try:\\\\\\\\n   x=XImage.from_address(p)\\\\\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\\\\\n   rgb=bytearray(640*480*3)\\\\\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\\\\\n   return b'P6\\\\\\\\\\\\\\\\n640 480\\\\\\\\\\\\\\\\n255\\\\\\\\\\\\\\\\n'+bytes(rgb)\\\\\\\\n  finally:dispose(p)\\\\\\\\n finally:close(d)\\\\\\\\nframes=[]\\\\\\\\nsamples={}\\\\\\\\nmissed={}\\\\\\\\noriginal=tk.Tk.update_idletasks\\\\\\\\nphoto=tk.PhotoImage.__init__\\\\\\\\ndef newphoto(self,*a,**kw):\\\\\\\\n photo(self,*a,**kw)\\\\\\\\n self.proof=kw.get('data')\\\\\\\\ninit=tk.Tk.__init__\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw)\\\\\\\\n self.after(36000,self.quit)\\\\\\\\ntk.Tk.__init__=safe\\\\\\\\ndef update(window):\\\\\\\\n original(window)\\\\\\\\n assert window.title()=='OV5647 ISP'\\\\\\\\n panel,=window.winfo_children()\\\\\\\\n frames.append(time.monotonic_ns())\\\\\\\\n n=len(frames)\\\\\\\\n if n==1:\\\\\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n  window.after(30000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\\\\\n if n in (4,24,64):\\\\\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\\\\\n  window.winfo_pointerxy()\\\\\\\\n  b=pixels(panel)\\\\\\\\n  samples[n]=b\\\\\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\\\\\ntk.PhotoImage.__init__=newphoto\\\\\\\\ntk.Tk.update_idletasks=update\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntry:\\\\\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\\\\\n except SystemExit as e:assert e.code==0\\\\\\\\nfinally:\\\\\\\\n for n,b in missed.items():\\\\\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\\\\\n for n,b in samples.items():\\\\\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\\\\\nassert len(frames)>=180 and 29_000_000_000<=frames[-1]-frames[0]<36_000_000_000\\\\\\\\nassert len(samples)==len(set(samples.values()))==3\\\\\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\\\\\",42)\\\\nready()\\\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\\\\\"from pathlib import Path as P\\\\\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntimes=[]\\\\\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\\\\\ndef notice(self,*a,**kw):\\\\\\\\n result=show(self,*a,**kw)\\\\\\\\n if kw.get('image'):\\\\\\\\n  times.append(time.monotonic_ns())\\\\\\\\n  if len(times)==1:\\\\\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n   w=self.master\\\\\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\\\\\n return result\\\\\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\\\\\nexcept SystemExit as e:assert e.code==0\\\\\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\\\\\",14)\\\\nready()\\\\nprint('CLIENT_RETURNED',flush=True)\\\"\\ndef client(nonce):\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\\ndef trial(prod,ops,work,nonce,stack):\\n import pwd\\n mon=attach(prod.cam,stack,ops,work)\\n initial=mon.last\\n pid=os.getpid()\\n log=stack.enter_context((work/'camera.kmsg').open('ab',buffering=0))\\n class Live(prod.Monitor):\\n  armed=True\\n  def inspect(self,record,collect):\\n   if self.armed:need(log.write(record)==len(record),'log')\\n   super().inspect(record,collect)\\n   msg=record.split(b';',1)[1].split(b'\\\\n',1)[0].decode(errors='replace')\\n   need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\\n  def drain(self,*a,**kw):\\n   super().drain(*a,**kw)\\n   if os.getpid()==pid:\\n    if proc.poll() is not None:prod.cam.stop()\\n    need(time.monotonic()-start<63,'client_overrun')\\n live=Live(mon.fd)\\n live.last=initial\\n live.bridge=mon.bridge\\n account=pwd.getpwnam('e850')\\n need(account.pw_uid==account.pw_gid==1000,'user')\\n for k in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(k,prod.cam.stop)\\n need(not prod.cam.STOP and not os.path.lexists('/run/e850-camera/latest'),'entry')\\n start=time.monotonic()\\n proc=client(nonce)\\n try:\\n  prod.serve(account,live)\\n finally:\\n  try:\\n   try:out,_=proc.communicate(timeout=3)\\n   except sp.TimeoutExpired:\\n    if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)\\n    out,_=proc.communicate(timeout=3)\\n   with (work/'client.txt').open('xb') as f:f.write(out[:32768])\\n   for line in out.splitlines():\\n    if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',line):\\n     say(*line.decode().split())\\n   say('CLIENT',proc.returncode)\\n  finally:\\n   with (work/'health.json').open('x') as f:\\n    json.dump(dict(first=initial,last=live.last,peak=live.peak,dvfs=read(prod.cam.CORE/'debug/en_dvfs'),cam=read(prod.cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (prod.cam.CORE,prod.cam.CIS)],use=[read(p/'power/runtime_usage') for p in (prod.cam.CORE,prod.cam.CIS)],storage=read('/sys/fs/ext4/mmcblk0p24/errors_count'),tainted=read('/proc/sys/kernel/tainted')),f)\\n   with (work/'session.json').open('x') as f:\\n    json.dump(dict(client=proc.returncode,broker=table['e850-isp.py'][1],trial=nonce),f)\\n   tail(work,initial,live)\\n need(proc.returncode==0 and b'CLIENT_RETURNED' in out,'viewer_exit')\\n need(b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'display')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n stage_changes()\\n cam,ops,co,lib,col,render=setup()\\n prod=real_app()\\n prod.cam.idle();prod.inputs()\\n mapping=prod.routes()\\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt_route')\\n prod.idle_routes(mapping)\\n need(sha(clientcode.encode())=='dab1f5a3d4f17d340f711172c323bf5bef9084256bbaed4dec82d7fef1e1daf8','client_sha')\\n for p in [prod.ISP_HOME,prod.cam.HOME]:need(not os.path.lexists(p/'preview.sock'),'occupied')\\n work=candidate/'switch'\\n work.mkdir(0o700)\\n try:\\n  with ExitStack() as stack:trial(prod,ops,work,nonce,stack)\\n except BaseException:\\n  with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n  raise\\n finally:\\n  try:\\n   healthy(cam)\\n   prod.idle_routes(mapping)\\n   need(prod.PARAM.read_bytes()==prod.DEFAULT and read(cam.PRINTK).split()==['8','4','1','7'],'restore')\\n   for p in [prod.ISP_HOME,prod.cam.HOME]:need(not os.path.lexists(p/'preview.sock'),'socket_left')\\n   say('IRQ_RESTORED',4)\\n  finally:export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n  raise SystemExit(1)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=70 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*20)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^CAMERA_READY|^RELEASED|^LIVE|^CAM_REQUEST|^CAM_RELEASE|^TMU|^GUARD'|tail -32|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' once {boot} {token}' in job and job.count('systemd-run')==1
assert 'exec' not in job.split('extra.append(f')[-1].split('extra.extend')[0]
sp.run(['bash','-n'],input=job,text=True,check=True)
if sys.argv[1]=='dry':
 print('RX_BINDING_OK',len(body),len(job));sys.exit()
assert sys.argv[1]=='live'
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body);proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 match=re.fullmatch(r'RX_READY (e850-isp-ftdi-[-_a-z0-9]+[.]log)',line.strip())
 if match:
  assert not sent and proc.poll() is None
  path=P.home()/'.local/share/e850-evidence'/match[1]
  assert path.is_file() and path.stat().st_uid==os.getuid() and path.resolve()==path
  sent=True
  result=sp.run(['bash','-c',job],timeout=140)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 16:45 KST 결과

7a90072의 /opt/e850-isp 별도 배치와 모듈·IRQ·DT·단위 확인 완료. 보드의 실제 서비스와 일반 계정 창의 ISP → RAW 순차 시험을 진행한다. 기본 부팅은 그대로다. 232431 B SSH TX_VERIFIED, e850-platform-obs-6b64ea7e9f5e.json f02b4523be976f97d08e01d8f39e641009ab21e2c84474214396a36bc99f7398. 소프트웨어 12, 펌웨어 3, seq 12343, 조건 검사·ARM64 심벌·4슬롯과 IRQ 4개 확인, systemd-analyze verify 0/0/0, 50°C, FW /lib/firmware, 카메라 suspended, 가용 272916 KiB. WSL에서 Unix 소켓 두 개로 인증 오류, ISP·RAW 순차 응답, 동시 열기 차단과 반환을 검증했다. root 대체역과 모의 장치를 썼다. 기존 원문 0~12255로부터 새 상태를 검사한 후에만 서비스로 커서를 넘긴다. 실제 .desktop의 Exec과 설치된 코드를 대조하고 시험용으로 화면 표본과 정상 닫기 이벤트를 관측한다. GUI 클릭·상시 활성화는 별도다. 목표 ISP 30초, RAW 3초, 두 앱 사이와 종료 후 새 접속 대기 확인. 제어기 2f6de5d42712b4f086b6bfdc288add160fd83f512c05ff10dca414a0b1785990 전송 58단계 최장 912, RX 전용 155초 및 서버 70초. 76°C 중단 그대로다.

### 개인 결과 회수 46

WSL Ubuntu · SHA256 `0b353e634e1cd9dc99267991b64dfb28478340af11060b5ff49189793c15f96d`

```bash
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout

import re,tarfile,io
token,extent,expected='bb480778893c',460800,'f3c00e69ed837fcf2536edf612cddddbf247d804aa0f4638589efa0f1ac7bb2f'
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[a-f0-9]{12}',token) and re.fullmatch('[a-f0-9]{64}',expected)
path='/dev/shm/e850-private-'+token+'/capture.tar'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-observation-'))
(p/'capture.tar').write_bytes(data)
assert (p/'capture.tar').read_bytes()==data
print('EVIDENCE',p.name,len(data),expected)
allowed={'client.txt','timing.json','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)<=allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
```

### 커널과 종료 기록 판독 46

WSL Ubuntu · SHA256 `e5178e2ed858766d825f95ccd8983af1bf9917664f4cd7c48310734f4603d92e`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-k45r0glt'
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
t=(d/'tail.kmsg').read_bytes()
a=(d/'camera.kmsg').read_bytes()
tail=rows(t)
assert b''.join(tail)==t and b''.join(tail[1:]).startswith(a)
first=int(tail[0].split(b',')[1])
print('KMSG',first,first+len(tail)-1,len(tail),'trailing',len(tail)-len(rows(a))-1)
base=None
for n,r in enumerate(tail,first):
 seq,tm=map(int,r.split(b',')[1:3])
 assert n==seq
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace').replace('[@][0]','')
 if 'stream on' in m:base=tm
 if re.search(r'OV5647 preview|stream (?:on|off)|Stream (?:On|Off)|(?:3XP|M0P)\]\[F\d+\] DONE|fs\(\d+\), cl|error|fail|CorruptedIntr|RgbGamma|warning|timeout|invalid |NDONE|\[BUG\]|\[ERR\]|sensor mode|apply_setfile|([A-Z]+:-E)|IOMMU.*fault|\[OV5647\]',m,re.I):
  print(seq,(tm-base)//100 if base else 0,re.sub(r'0x[0-9a-fA-F]{6,}','addr',m)[:117])
if (d/'exception.txt').exists():print('STOP',(d/'exception.txt').read_text().splitlines()[-1][:162])
PY
```

### 상태 대조와 원문 보존 46

WSL Ubuntu · SHA256 `d0a7e4a521cf6367d7e6c5038ca1d72f3416be7c71f0c44c823e8ff65a935666`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'import hashlib,stat,pathlib as p;f=p.Path(\"/run/e850-isp-archive-46\");t=f.lstat();assert stat.S_ISREG(t.st_mode) and t.st_uid==0 and t.st_mode&63==0 and 0<t.st_size<8388608;b=f.read_bytes();import re;n=re.findall(rb\"(?m)^\\d+,(\\d+),\\d+,[^;\\n]+;\",b);assert int(n[0])==12255 and list(map(int,n))==list(range(12255,12255+len(n)));print(\"OBS=RANGE:%s:%s:%s:%s\"%(n[0].decode(),n[-1].decode(),len(b),hashlib.sha256(b).hexdigest()))'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)","p=/proc/irq/139;echo OBS=CSI:$(cat /sys/kernel/irq/139/hwirq):$(wc -c </sys/kernel/irq/139/actions):$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\")"]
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

### 후속 이력 회수 46

WSL Ubuntu · SHA256 `94283ec7502a3b84efc2010759ee89dccbf0887b0d667d6aad1b878bc31fac55`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-46\",\"rb\").read(); assert len(r)==243284 and hashlib.sha256(r).hexdigest()==\"68628cd7e4dc2e2203ccb8a769ecbbde5d410808fceaa4f5dda68fc6b017d46d\";f=open(\"/dev/shm/e850-history-68628cd7e4dc\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-68628cd7e4dc')
assert len(r)==243284 and hashlib.sha256(r).hexdigest()=='68628cd7e4dc2e2203ccb8a769ecbbde5d410808fceaa4f5dda68fc6b017d46d'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 46

WSL Ubuntu · SHA256 `9d5d68299903cac65eb27d8b010c7c9c0fe8d6d245da6b66d40bfd26c63f7c9b`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,hashlib,re,runpy,json
d=P.home()/'.local/share/e850-evidence'
def sha(v):return hashlib.sha256(v).hexdigest()
def need(x,why='check'):
 if not x:raise RuntimeError(why)
def split(raw,n,end):
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
 need(b''.join(a)==raw and len(a)==end+1-n,'rows')
 for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\n'),'continuity')
 return a
def join(pre,history):
 need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')
 need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')
 a,b=split(pre,0,2020),split(history,1325,3314)
 need(a[1325:]==b[:696],'overlap')
 rows=a[:1325]+b
 need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')
 need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')
 return rows
pre=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
rows=join(pre,hist)
def add(rows,b):
 need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')
 c=split(b,1774,3737)
 need(rows[1774:]==c[:1541],'overlap 34')
 rows=rows[:1774]+c
 need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')
 return rows
rows=add(rows,(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes())
def add35(rows,b):
 need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')
 c=split(b,2118,4070)
 need(rows[2118:]==c[:1620],'overlap 35')
 rows=rows[:2118]+c
 need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')
 return rows
rows=add35(rows,(d/'e850-isp-history-6nt9hmrz/prefix.kmsg').read_bytes())
def add36(rows,b):
 need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')
 c=split(b,2420,4401)
 need(rows[2420:]==c[:1651],'overlap 36')
 rows=rows[:2420]+c
 need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')
 return rows
rows=add36(rows,(d/'e850-isp-history-ujf4jzn3/prefix.kmsg').read_bytes())
def add37(rows,b):
 need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')
 c=split(b,2787,4793)
 need(rows[2787:]==c[:1615],'overlap 37')
 rows=rows[:2787]+c
 need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')
 return rows
rows=add37(rows,(d/'e850-isp-history-16on7j5_/prefix.kmsg').read_bytes())
def add38(rows,b):
 need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')
 c=split(b,3407,5461)
 need(rows[3407:]==c[:1387],'overlap 38')
 rows=rows[:3407]+c
 need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')
 return rows
rows=add38(rows,(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes())
def add39(rows,b):
 need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')
 c=split(b,3825,5911)
 need(rows[3825:]==c[:1637],'overlap 39')
 rows=rows[:3825]+c
 need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')
 return rows
rows=add39(rows,(d/'e850-isp-history-sl068txw/prefix.kmsg').read_bytes())
def add40(rows,b):
 need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')
 c=split(b,4260,6378)
 need(rows[4260:]==c[:1652],'overlap 40')
 rows=rows[:4260]+c
 need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')
 return rows
rows=add40(rows,(d/'e850-isp-history-10bqu56g/prefix.kmsg').read_bytes())
def add41(rows,b):
 need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')
 c=split(b,5046,7288)
 need(rows[5046:]==c[:1333],'overlap 41')
 rows=rows[:5046]+c
 need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')
 return rows
rows=add41(rows,(d/'e850-isp-history-au_nlt_i/prefix.kmsg').read_bytes())
def add42(rows,b):
 need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')
 c=split(b,5985,8274)
 need(rows[5985:]==c[:1304],'overlap 42')
 rows=rows[:5985]+c
 need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')
 return rows
rows=add42(rows,(d/'e850-isp-history-7wot6n00/prefix.kmsg').read_bytes())
def add43(rows,b):
 need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')
 c=split(b,8274,9226)
 need(rows[8274:]==c[:1],'overlap 43')
 rows=rows[:8274]+c
 need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')
 return rows
rows=add43(rows,(d/'e850-isp-history-uf6np8t0/prefix.kmsg').read_bytes())
def add44(rows,b):
 need(sha(b)=='7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff','archive 44')
 c=split(b,9226,12255)
 need(rows[9226:]==c[:1],'overlap 44')
 rows=rows[:9226]+c
 need(sha(b''.join(rows[9284:12256]))=='cafde9cccc90ec566c678e4ef99606be1fcd49c410f80823fcc83d6590ac613e','stream 44')
 return rows
rows=add44(rows,(d/'e850-isp-history-a6za4cpz/prefix.kmsg').read_bytes())
def add46(rows,b):
 need(sha(b)=='68628cd7e4dc2e2203ccb8a769ecbbde5d410808fceaa4f5dda68fc6b017d46d','archive 46')
 c=split(b,12255,16788)
 need(rows[12255:]==c[:1],'overlap 46')
 rows=rows[:12255]+c
 need(sha(b''.join(rows[12378:16789]))=='5c8fd41ff30e345c7c4feae39932b6830a137101e8fa3718aeb6726cb5108a7f','stream 46')
 return rows
rows=add46(rows,(d/'e850-isp-history-anywk7j_/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=12255:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### X11 각 표본 및 두 앱의 시각 보존

WSL Ubuntu · SHA256 `f9e3cfb6259a51341cf3645b740edca9a72857cb20f725e7b2d66100f8a5dc26`

```bash
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
import io,tarfile,stat,statistics
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d; cd /dev/shm/e850-x11-bb480778893c; test "$(stat -c %a.%u .)" = 700.1000; set -- display.json; if test -f raw.json;then set -- "$@" raw.json;fi; for i in 4 24 64; do for ext in ppm expected; do if test -f "$i.$ext"; then set -- "$@" "$i.$ext";fi;done;done; for f in "$@"; do test -f "$f" && ! test -L "$f" && test "$(stat -c %u.%h "$f")" = 1000.1 && test "$(stat -c %s "$f")" -le 921615;done; tar --format=ustar -cf - "$@"'
s.run(['sh','-n','-c',cmd],check=True)
a=ssh(cmd)
assert 0<len(a)<6000000
root=P.home()/'.local/share/e850-evidence/e850-isp-observation-k45r0glt'
assert root.is_dir() and not root.stat().st_mode&0o077
d=root/'xfce'
d.mkdir(0o700)
def sha(b):return hashlib.sha256(b).hexdigest()
with tarfile.open(fileobj=io.BytesIO(a),mode='r:') as tar:
 for f in tar:
  assert f.isfile() and f.name in ('4.ppm','24.ppm','64.ppm','4.expected','24.expected','64.expected','display.json','raw.json')
  b=tar.extractfile(f).read()
  assert len(b)==f.size
  if f.name.endswith(('.ppm','.expected')):assert len(b)==921615 and b.startswith(b'P6\n640 480\n255\n')
  with (d/f.name).open('xb') as z:z.write(b)
  assert sha((d/f.name).read_bytes())==sha(b)
  print(f.name,len(b),sha(b))
ts=json.loads((d/'display.json').read_bytes())
capture=json.loads((root/'timing.json').read_bytes()) if (root/'timing.json').exists() else None
assert all(type(t)is int and (not i or ts[i-1]<t) for i,t in enumerate(ts))
if len(ts)>=2:
 if capture is not None:assert capture[3][2]<=ts[0]
 else:print('NO_FRAME_TIMESTAMP')
 dt=[(b-a)/1e6 for a,b in zip(ts,ts[1:])]
 print('DISPLAY',len(ts),'RATE',round(1000/statistics.mean(dt),3),'MAX_MS',round(max(dt),2),'MEDIAN_MS',round(statistics.median(dt),2))
if (d/'raw.json').exists():
 t=json.loads((d/'raw.json').read_bytes())
 assert all(type(x) is int and (not i or t[i-1]<x) for i,x in enumerate(t))
 if len(t)>=2:print('RAW_WINDOW',len(t),round((len(t)-1)*1.e9/(t[-1]-t[0]),3))
PY
```

### 기본 경로와 시험 initramfs 내용 및 크기 비교

WSL Ubuntu · SHA256 `4165272dd330a1b6a99896cf921b4e619dfbffb21f139d17c8479a5f18ff82cd`

```bash
python3 -IB - <<'PY'
import zlib,hashlib,gzip,json
from pathlib import Path as P
d=P.home()/'.local/share/e850-evidence'
for name in ['e850-early-ov-edrqir5b','e850-isp-package-5asrm8e3']:
 blob=(d/name/'trial-initramfs.cpio.gz').read_bytes()
 z=zlib.decompressobj(31);a=z.decompress(blob);assert z.eof and not z.unused_data.strip(b'\0')
 print(name,len(blob),hex(len(blob)),len(a),hashlib.sha256(a).hexdigest(),len(z.unused_data),len(gzip.compress(a,9,mtime=0)),blob[:10].hex())
 print(a[:6],a[110:138])
print(json.loads((d/'e850-isp-package-5asrm8e3/manifest.json').read_bytes())['base_sha256'])
PY
```

### 초기 사용자 공간의 모듈 선택 순서

WSL Ubuntu · SHA256 `e1301e03fc63d346ac2ce5ba122e36c6e2d4ddcb9272c366270b1304ff831a18`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,gzip,hashlib,runpy,zlib,subprocess as sp,tempfile
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence'
sha=lambda b:hashlib.sha256(b).hexdigest()
old=(d/'e850-early-ov-edrqir5b/trial-initramfs.cpio.gz').read_bytes()
new=(d/'e850-isp-package-5asrm8e3/trial-initramfs.cpio.gz').read_bytes()
assert sha(old)=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643' and len(old)==0x2a2f38
assert sha(new)=='f2083f3a413952312f7e8dad4bf7c9a4c866c2253456c846609b1f5890fa0dff' and len(new)==2769579
raw=gzip.decompress(new)
assert sha(raw)=='4aa13ff23444f5f6df541c3e7f6c119cd27885a07b719e318046c20ee975df56'
codec=runpy.run_path('tools/debian-rootfs/e850-fix-storage-initramfs.py')
a=codec['parse'](gzip.decompress(old))
b=codec['parse'](raw)
assert len(a)==len(b)==131 and [x[0] for x in a]==[x[0] for x in b]
assert [x[0] for x,y in zip(a,b) if x!=y]==['bin/stage1-storage']
files={x[0]:x[3] for x in b}
assert files['e850-r3-core/core.sh']==P('initramfs/ov5647/e850-r3-core/core.sh').read_bytes()
helper=files['bin/stage1-storage']
import re;s=helper.decode()
print('\n'.join(row[:138] for row in s[s.index('isp_match()'):].splitlines() if re.search(r'cmdline|^if |root=|^isp_|^ov_|^elif|bind|^case |trigger|^.*grep.*e850',row)))
PY
```

### eMMC와 로그의 점유·단위·경로 확인

WSL Ubuntu · SHA256 `0055893a9a743f527957fc0c2e08b3c1116f51a16cbb3cc0b714c8bff68543b7`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for x in / /boot /opt /var/log/journal /run;do if test -d \"$x\";then echo OBS=FS:$x:$(stat -c %d \"$x\"):$(df -k --output=avail \"$x\"|tail -1|tr -d ' '):$(findmnt -no FSTYPE -T \"$x\");fi;done;echo OBS=KMSG:$(journalctl --disk-usage|tr -cd a-zA-Z0-9.);echo OBS=SYSTEM:$(systemctl is-system-running)","for p in /var/log/journal /var/cache/apt/archives /var/lib/apt/lists /var/log /opt/e850-isp/firmware /opt/e850-isp-fw-85a9df0 /opt/e850-isp-32dcebb7-dc79716a /opt/e850-isp-32dcebb7-c46d27f2 /boot/e850-r3-tmu-trial;do if test -d \"$p\";then echo OBS=ALLOC:$p:$(du -ks \"$p\"|cut -f1);fi;done; echo OBS=CAM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage)","for p in /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz /boot/e850-r3-tmu-trial/ov5647.dtb /opt/e850-isp-32dcebb7-dc79716a/trial-initramfs.cpio.gz;do test -f \"$p\" && echo OBS=PATH:$p:$(stat -c %a:%u:%h:%s \"$p\"):$(sha256sum \"$p\"|cut -c1-64);done;echo OBS=ACTIVE:$(systemctl show e850-platform -p ActiveState --value)","systemd-analyze cat-config systemd/journald.conf|grep -E '^(Storage|SystemMaxUse|RuntimeMaxUse|SystemKeepFree|Compress|MaxRetentionSec|SystemMaxFileSize)='|sed 's/^/OBS=CONF:/' ;for n in e850-isp-ready-bb480778893c e850-isp@e850 e850-camera@e850 e850-camera-icon@e850;do echo OBS=UNIT:$n:$(systemctl show \"$n\" -p ActiveState --value);done"]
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

### 16:50 KST 결과

a44334c 실물 서비스에서 ISP 30초 1886요청·Xfce 601회·X11 세 장 일치 → RAW 62개·60회 표시 → 재대기 성공. 다음은 기본 부팅용 크기와 eMMC 여유 확인, 서비스 및 두 아이콘 영구 적용이다. ISP는 F1889까지 처리, 작업 전체 30.703812초, NV12 603개 전송, X11 표시 601회/29.984613초(20.010회/s, 최대 간격 73.89 ms). X11 4/24/64 실제 표본 3개 모두 전 픽셀 일치. 3AA·CSI 1890/1890, ISP·MCS 1889/1889, CAM 690000, 최고 68°C. 닫은 뒤 동일 서비스에서 RAW CAM 650000→670000→650000, 최고 61°C, 수신 62, 60회/3.028170초. 진입·전환·종료 후 각 READY, 촬영 중 두 소켓 미노출, 서비스 정상 종료·마스크 4개와 콘솔·FW 원복, suspended/0, ext4 오류 0, running. 실행 당시 .desktop 대상에 시험용 창 후크를 연결했으며 수동 아이콘 더블클릭과 자동 서비스 시작은 미검증이다. 여유 272916→264724 KiB 원인 확인 필요. 후보 f2083f3a 2769579 B, 기존 b6609ba6 2764600 B. 기존 U-Boot 파일 크기 조건을 보존한다. e850-platform-obs-bb480778893c.json 6cbbfbf32677d83de747013f704fbb3b47f38790e509f7562f4aac899e7f630b, e850-isp-ftdi-i8dv6ej_.log 14024 f15fa7ab95603e2115e002cc872019b91aaff25a22dd6b4811aeda80fb0599a4, e850-isp-observation-k45r0glt/capture.tar 460800 f3c00e69ed837fcf2536edf612cddddbf247d804aa0f4638589efa0f1ac7bb2f, e850-platform-obs-813eb66dc896.json 5f624120c73ee99f15eeeeb832ed91a10a2da8bbb7a18d49caa7f15545b50acc, e850-platform-obs-cb88ac09e46b.json 6d7186fe5fa896744110aa491641630da2ba515d602e7904414b7730dfabc30d, e850-isp-history-anywk7j_/prefix.kmsg 12255 16788 243284 68628cd7e4dc2e2203ccb8a769ecbbde5d410808fceaa4f5dda68fc6b017d46d, 결합 SHA256 355afbda8f838d564e67e84e60d466ea5815fc53b12065850282ca5af0139ffc. Xfce 개인 증거 display.json 9015 ef20faa5b5f35c506374741199467c999e55fa07575e433f73ff4c50a95ffa13, raw.json 900 0f519706404452a1c00b592f642f5aede45cb1358f29fc406cebc681d76e0428, 4.ppm 921615 8112bd6c4184fe83606f2338f6597a931c6a822d879c7b5dd772d9cba72ad001, 24.ppm 921615 9b28d3dc9f8de649fa6b46d76969f2add17cfcbd3a3d9218b6a00f5449bf017c, 64.ppm 921615 a7771bc53560cf017df0b99623877cf375f2fb29c6e4f43952f9d254dfc6287d, NO_FRAME_TIMESTAMP, DISPLAY 601 RATE 20.01 MAX_MS 73.89 MEDIAN_MS 49.1, RAW_WINDOW 60 19.484.

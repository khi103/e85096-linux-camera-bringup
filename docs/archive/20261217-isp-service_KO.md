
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

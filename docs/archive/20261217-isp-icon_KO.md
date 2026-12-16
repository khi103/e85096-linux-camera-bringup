
# Xfce에서 OV5647 소프트웨어 프리뷰와 ISP 시험 분리

2026-12-17 08:50 KST · 98764bd 이후. **촬영 전 준비 실패, ISP 프레임 0장**. 실제 Xfce 표시와 카메라 출력을 별도 판정한다. [자동 수집 시험](20261217-isp-observation_KO.md)의 합성 NV12도 실영상으로 쓰지 않는다.

## 실제 적용 범위

- 기존 OV5647 Camera는 설치 경로 /opt/e850-camera/e850-preview.py의 --camera로 동작한다. RAW 소켓, NumPy/LUT 경로 및 부팅 시 생성되는 아이콘 2c664f24…는 변경하지 않았다. 기존 촬영을 반복하지 않았다.
- [OV5647 ISP](../../tools/desktop/OV5647-ISP.desktop)는 시험용으로 현재 로그인 사용자 전용 /run/e850-desktop-계정/isp 복사본을 [설치기](../../tools/desktop/install-icon.py)의 --isp로 연결했다. 현재 데스크톱의 Desktop/OV5647-ISP.desktop은 070d6925…다. 일반 계정이 실행하며 재부팅이나 세션 디렉터리 재생성 시 사라질 수 있다. 새 부팅 서비스 등록과 상시 설치는 하지 않았다.
- [화면 프로그램](../../tools/desktop/e850-preview.py)의 --isp는 일반 펌웨어 경로, 커널 추가 경로와 setfile 전용 경로, 루트 소유의 전용 소켓을 확인한다. 파일의 존재는 적합성 판정이 아니다. 클라이언트에 펌웨어 적재·센서 제어 권한이 없다. 상태 창은 사용자가 다시 확인을 눌러야 재시도하며 RAW 경로로 전환하지 않는다. 시스템의 한글 글꼴을 확인할 수 없어 화면 문구는 영문이다.
- 장래 입력 규약은 /run/e850-isp/preview.sock의 루트 소유 생산자에 OV5647 NV12 FULL 640 480과 줄바꿈을 보내고 R 응답 뒤 프레임당 460800 B를 전달받는 것이다. 전용 생산자와 실제 ISP 제어 연결은 미구현이다. 현재 전용 소켓이 없으며 다른 소켓으로 연결하지 않는다. ISP에서 생성한 NV12를 Xfce의 RGB로 표시할 때만 기존 e850-nv12.c를 쓴다. 생산자는 실제 요청 전 센서 단독 점유, 모드·펌웨어·보정 적합성, 커널·76°C 감시, 회수·복구를 책임져야 한다. GUI 클라이언트만으로 이를 보장하지 못한다.

## 실제 관찰

일반 SSH에서 DT의 setfile_name이 setfile_ov5647.bin임을 확인했다. 일반·추가 경로 다섯 곳에서 is_lib.bin 및 is_rta.bin이 없고, /data/vendor/camera까지 포함한 여섯 곳에서 setfile_ov5647.bin이 없었다. 이는 보드에서 현재 조회한 경로에 대한 결과다. [삼성 erd850 원본](20261215-isp-source_KO.md) b15a82a9…의 Git 객체에는 두 라이브러리 5581712 B, 2496320 B가 있다. [출력부 972 B](20261216-isp-resume_KO.md)는 MCSC용이다. 전면 OV5647과 해당 렌즈의 3AA·ISP 초기 보정과 시나리오가 없어 배포용 완성 setfile을 만들지 못했다. [실제 로더](20261216-isp-ready_KO.md)는 전원과 주파수 요청 뒤 파일을 읽는다. 단순한 파일 누락 확인을 위해 강제로 기동하지 않았다.

WSL 대역에서 연결 경로 1건, 파일 3종 누락과 서비스 부재·소유권·접속 상대·응답 거부 7건을 확인했다. 실제 보드 Xfce에서는 .desktop의 Exec와 파일 해시를 확인하고 동일한 Python -I 환경의 runpy로 --isp를 실행했다. 창 캡처와 자동 종료에만 Tk 이벤트 루프를 감쌌다. 아이콘 더블클릭을 직접 관찰한 시험은 아니다. 하드웨어 요청은 준비 확인에서 중단되었다. 센서와 ISP 절전 유지, 실행 전 44°C, 후 48°C, 기존 RAW 아이콘 해시와 대기 소켓 유지.

실제 창의 출력은 `ISP_UNAVAILABLE Missing Missing Missing Offline`이었다. X11에서 해당 창의 픽셀만 읽어 WSL ~/.local/share/e850-evidence/e850-isp-status-wq0w_v3b.png 15012 B SHA256 `9c1655a8e9bc3b6d8cf65994b22c135beb6c7b0bc88af9af1d79143c39103082`로 비공개 보존하고 육안으로 문구와 버튼을 확인했다. Library 미연결. 창의 표시 근거로만 사용한다.

## 실행 이력

아래 경로와 해시는 이 세션에만 해당한다. 다시 설치하거나 처음부터 구축하는 절차가 아니다. WSL Ubuntu에서 기존 Windows SSH 인증과 일반 계정을 썼다. 설치와 캡처는 send를 dry로 바꿔 먼저 검사했다. 새 PC에 이 경로·계정이나 부팅 식별값을 고정하지 않는다.

| 파일 | SHA256 |
|---|---|
| OV5647-ISP.desktop 원본 | c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3 |
| install-icon.py | de0d2f62add7f90605ec8bc394f4925dd8369358b762473a02e62fa8f7c4c3bf |
| e850-preview.py 시험본 | ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072 |
| 변환기 ARM64 | 9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda |

### 실기기 설치 상태와 입력 경로

WSL Ubuntu · SHA256 `30b2785e67589afabfc15af0191ac119ec6ee281aee039182f184bf2120a9861`

```bash
python3 -I - send <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:
  import re
  print('SSH_STOP',r.returncode,len(r.stderr),re.findall(rb'line (\d+),',r.stderr),re.findall(rb'([A-Za-z]+Error):',r.stderr))
  raise RuntimeError('target stop')
 return r.stdout
import sys,shlex
target=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()=='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,subprocess as sp,shutil
uid=os.getuid()
runtime=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
desk=runtime/'workspace/Desktop'
for p in [runtime,desk]:
 assert p.resolve(strict=True)==p and p.stat().st_uid==uid
base=P('/opt/e850-camera')
def inspect(f):
 try:st=f.lstat()
 except FileNotFoundError:return None
 except PermissionError:return 'denied'
 return [oct(stat.S_IMODE(st.st_mode)),st.st_uid==uid,st.st_uid==0,st.st_size,hashlib.sha256(f.read_bytes()).hexdigest()[:12] if stat.S_ISREG(st.st_mode) and st.st_size<=200000 else '']
fw=P('/lib/firmware')
places=[fw/'updates'/os.uname().release,fw/'updates',fw/os.uname().release,fw]
extra=P('/sys/module/firmware_class/parameters/path').read_text().strip()
if extra:places.append(P(extra))
cam=P('/sys/bus/platform/devices')
sensor=P('/proc/device-tree/is_sensor_ov5647@36')
assert (sensor/'setfile_name').read_bytes()==b'setfile_ov5647.bin\0'
info=dict(gui=(runtime/'Xauthority').is_file(),files={str(i):inspect(f) for i,f in enumerate([desk/'OV5647.desktop',desk/'OV5647-ISP.desktop',base/'OV5647.desktop',base/'install-icon.py',base/'e850-preview.py',base/'e850-camera.py',base/'e850-nv12.so',P('/run/e850-camera/preview.sock'),P('/run/e850-isp/preview.sock'),P('/opt/e850-isp'),runtime/'isp'])},hw=[(cam/n/'power/runtime_status').read_text().strip() for n in ('14430000.exynos_is','14410000.is_sensor1')],fonts=bool(shutil.which('fc-list') and sp.check_output(['fc-list',':lang=ko'])),utilities=[bool(shutil.which(k)) for k in ('xfdesktop','xwininfo','xwd','import','gio','desktop-file-validate','xprop')],temp=thermal())
info['fw']={k:[inspect(p/k) for p in places+([P('/data/vendor/camera')] if k.startswith('setfile') else [])] for k in ['setfile_ov5647.bin','is_lib.bin','is_rta.bin']}
info['space']=os.statvfs('/opt').f_bavail*os.statvfs('/opt').f_frsize>50*1024**2
info['home_is_run']=P.home()==runtime/'workspace'
info['fs']=sp.check_output(['findmnt','-no','FSTYPE','-T','/opt']).decode().strip()
print(json.dumps(info))'''
compile(target,'preflight','exec')
result=ssh('python3 -I -c '+shlex.quote(target))
print(json.loads(result))
PY
```

### 별도 실행 경로 검사와 교차 빌드

WSL Ubuntu · SHA256 `cb68e694ad7112a49fe97bda9745e7aae42a82e4f8182d0c2b726436b1cea4b9`

```bash
set -euo pipefail
umask 077
d=$(mktemp -d /tmp/e850-isp-icon-XXXXXXXX)
echo "$d"
cd tools/desktop
aarch64-linux-gnu-gcc -O2 -Wall -Wextra -Werror -shared -fPIC -Wl,-z,relro,-z,now,-z,defs e850-nv12.c -o "$d/e850-nv12.so"
sha256sum "$d/e850-nv12.so"
python3 -I - <<'PY'
from pathlib import Path as P
import runpy,os,sys,struct,socket,stat,types
from unittest.mock import patch
for f in ('e850-preview.py','install-icon.py'):compile(P(f).read_bytes(),f,'exec')
m=runpy.run_path('e850-preview.py')
g=m['isp'].__globals__
class Blocked(Exception):pass
class Client:
 def __enter__(self):return self
 def __exit__(self,*args):self.closed=True
 def settimeout(self,t):assert t==3
 def connect(self,p):assert p=='/run/e850-isp/preview.sock'
 def getsockopt(self,*a):return struct.pack('3i',100,uid,0)
 def sendall(self,b):assert b==b'OV5647 NV12 FULL 640 480\n';self.sent=True
 def recv(self,n):return reply
 def setblocking(self,b):assert b
 def fileno(self):return 123
def inspect(p):
 path=str(p)
 if path==missing:raise FileNotFoundError
 if path.endswith('.bin') and p.parent!=P('/lib/firmware'):raise FileNotFoundError
 return types.SimpleNamespace(st_mode=(stat.S_IFREG|0o644 if path.endswith('.bin') else stat.S_IFSOCK|0o660 if path.endswith('.sock') else stat.S_IFDIR|0o750),st_uid=owner,st_size=12)
class Window:
 def __init__(self):raise Blocked
def menu(fd,fn,title):assert fd==123 and title=='OV5647 ISP';events.append(title)
g['view']=menu
g['convert_frame']=lambda path,narrow:None
g['follow']=lambda *a,**k:(_ for _ in ()).throw(AssertionError())
sys.modules['tkinter']=types.SimpleNamespace(Tk=Window)
for i in range(8):
 missing=['','/lib/firmware/is_lib.bin','/lib/firmware/is_rta.bin','/lib/firmware/setfile_ov5647.bin','/run/e850-isp/preview.sock','','',''][i]
 owner=int(i==5)
 uid=int(i==6)
 reply=b'B' if i==7 else b'R'
 events=[]
 client=Client()
 with patch.object(P,'read_text',return_value=''),patch.object(P,'lstat',inspect),patch.object(P,'stat',inspect),patch.object(socket,'socket',return_value=client) as make:
  try:m['isp']()
  except Blocked:assert i
  else:assert not i
  assert make.call_count==int(i in (0,6,7))
  assert bool(events)==(i==0)
  assert hasattr(client,'sent')==(i in (0,7))
  assert hasattr(client,'closed')==(i in (0,6,7))
print('ICON_OK handoff=1 refused=7')
PY
```

### 현재 Xfce에만 복사

WSL Ubuntu · SHA256 `7ccdc3292ba82447730f4d359e280842105c1e4d930436908259297121c226c6`

```bash
python3 -I - send <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:
  import re
  print('SSH_STOP',r.returncode,len(r.stderr),re.findall(rb'line (\d+),',r.stderr),re.findall(rb'([A-Za-z]+Error):',r.stderr))
  raise RuntimeError('target stop')
 return r.stdout
import sys,shlex
import base64
d=P('tools/desktop')
files={f:(d/f).read_bytes() for f in ('OV5647-ISP.desktop','e850-preview.py','install-icon.py')}
files['e850-nv12.so']=P('/tmp/e850-isp-icon-17az8KdM/e850-nv12.so').read_bytes()
assert hashlib.sha256(files['e850-nv12.so']).hexdigest()=='9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda'
packet=json.dumps({k:base64.b64encode(v).decode() for k,v in files.items()}).encode()
target=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()=='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import base64,subprocess as sp,pwd
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
dest=rt/'isp'
home=rt/'workspace'
desk=home/'Desktop'
for f in (rt,home,desk):
 assert f.resolve(strict=True)==f and f.stat().st_uid==uid and not f.stat().st_mode&0o022
assert stat.S_IMODE(rt.stat().st_mode)==0o700 and (rt/'Xauthority').is_file()
assert os.statvfs(rt).f_bavail*os.statvfs(rt).f_frsize>8388608
old=desk/'OV5647.desktop'
icon=desk/'OV5647-ISP.desktop'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(old)=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
assert not os.path.lexists(dest) and not os.path.lexists(icon)
assert (P('/proc/device-tree/is_sensor_ov5647@36/setfile_name').read_bytes()==b'setfile_ov5647.bin\0')
def idle():
 assert P('/run/e850-camera/preview.sock').is_socket()
 assert not os.path.lexists('/run/e850-isp/preview.sock')
 for k in ['14430000.exynos_is','14410000.is_sensor1']:
  assert (P('/sys/bus/platform/devices')/k/'power/runtime_status').read_text().strip()=='suspended'
idle()
packet=sys.stdin.buffer.read(150000)
assert hashlib.sha256(packet).hexdigest()=='DIGEST'
files={k:base64.b64decode(v,validate=True) for k,v in json.loads(packet).items()}
assert set(files)=={'e850-preview.py','e850-nv12.so','OV5647-ISP.desktop','install-icon.py'}
for f,b in files.items():
 if f.endswith('.py'):compile(b,f,'exec')
with tempfile.TemporaryDirectory(dir=rt) as tmp:
 for f,b in files.items():
  path=P(tmp)/f
  with path.open('xb') as fh:assert fh.write(b)==len(b)
  assert path.read_bytes()==b
 sp.run(['desktop-file-validate',P(tmp)/'OV5647-ISP.desktop'],check=True,capture_output=True)
 c.CDLL(str(P(tmp)/'e850-nv12.so')).e850_nv12_rgb
 dest.mkdir(mode=0o700)
 for f in files:os.rename(P(tmp)/f,dest/f)
env=dict(PATH='/usr/bin:/bin',HOME=str(home),LANG='C.UTF-8',XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'))
cmd=['/usr/bin/python3','-I',dest/'install-icon.py','--isp']
sp.run(cmd,env=env,timeout=5,capture_output=True,check=True)
assert icon.read_bytes()==files[icon.name].replace(b'/opt/e850-isp/',os.fsencode(dest)+b'/')
assert stat.S_IMODE(icon.stat().st_mode)==0o700
sp.run(['desktop-file-validate',icon],check=True,capture_output=True)
assert sha(old)=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
idle()
print(json.dumps(dict(icon=sha(icon),files=len(files),temp=[start,thermal()],old='unchanged',isp='suspended')))'''.replace('DIGEST',hashlib.sha256(packet).hexdigest())
compile(target,'desktop-install','exec')
if sys.argv[1]=='send':
 out=ssh('python3 -I -c '+shlex.quote(target),packet)
 print(json.loads(out))
else:print('DRY_OK',len(packet),len(target))
PY
```

### 실제 아이콘 명령 실행과 창 수집

WSL Ubuntu · SHA256 `7d9bf75c18c97dd1d5ecd560f385bb502a13f265e5392914e509abee825988e8`

```bash
python3 -I - send <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:
  import re
  print('SSH_STOP',r.returncode,len(r.stderr),re.findall(rb'line (\d+),',r.stderr),re.findall(rb'([A-Za-z]+Error):',r.stderr))
  raise RuntimeError('target stop')
 return r.stdout
import sys,shlex
target=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()=='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
icon=desk/'OV5647-ISP.desktop'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(icon)=='070d6925d9476cf3331487b6b4205d41619b03da9547b24b7deff81486e2e812'
argv=shlex.split(next(v[5:] for v in icon.read_text().splitlines() if v.startswith('Exec=')))
assert argv==['/usr/bin/python3','-I',str(rt/'isp/e850-preview.py'),'--isp']
assert sha(P(argv[2]))=='ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072'
def idle():
 assert P('/run/e850-camera/preview.sock').is_socket()
 assert not os.path.lexists('/run/e850-isp/preview.sock')
 assert sha(desk/'OV5647.desktop')=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
 for k in ['14430000.exynos_is','14410000.is_sensor1']:
  assert (P('/sys/bus/platform/devices')/k/'power/runtime_status').read_text().strip()=='suspended'
idle()
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import tkinter as tk
lib=c.CDLL('libX11.so.6')
ptr=c.c_void_p
def fn(name,restype,*args):
 f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f
op=fn('XOpenDisplay',ptr,c.c_char_p)
grab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)
pixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)
dispose=fn('XDestroyImage',c.c_int,ptr)
close=fn('XCloseDisplay',c.c_int,ptr)
def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
def snapshot(window):
 w,h=window.winfo_width(),window.winfo_height()
 assert window.winfo_viewable() and window.title()=='OV5647 ISP'
 assert 200<=w<=1000 and 130<=h<=650 and window.winfo_depth()==24
 d=op(None)
 assert d
 try:
  img=grab(d,window.winfo_id(),0,0,w,h,0xffffff,2)
  assert img
  try:
   raw=b''.join(b'\0'+b''.join((pixel(img,x,y)&0xffffff).to_bytes(3,'big') for x in range(w)) for y in range(h))
  finally:dispose(img)
 finally:close(d)
 assert len(set(raw))>12
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
original=tk.Tk.mainloop
screen=[];errors=[]
def invoke(window,*args):
 def read():
  try:
   buttons=[item for item in window.winfo_children() if isinstance(item,tk.Button) and item.cget('text')=='Close']
   assert len(buttons)==1
   screen.append(snapshot(window))
   buttons[0].invoke()
  except Exception as exc:errors.append(type(exc).__name__);window.quit()
 window.after(1100,read)
 window.after(5500,window.quit)
 return original(window,*args)
tk.Tk.mainloop=invoke
sys.argv=argv[2:]
output=io.StringIO()
try:
 with contextlib.redirect_stdout(output):runpy.run_path(argv[2],run_name='__main__')
except SystemExit as exc:assert exc.code==0
assert output.getvalue().strip()=='ISP_UNAVAILABLE Missing Missing Missing Offline'
idle()
print(json.dumps(dict(status=output.getvalue().strip(),error=errors,before=start,after=thermal(),png=base64.b64encode(screen[0]).decode() if screen else '')))'''
compile(target,'desktop-capture','exec')
if sys.argv[1]=='send':
 r=json.loads(ssh('timeout 14 python3 -I -c '+shlex.quote(target)))
 import base64
 img=base64.b64decode(r.pop('png'),validate=True)
 print(r)
 assert img.startswith(b'\x89PNG') and not r['error']
 for folder in [P.home()/'.local/share/e850-evidence',P('/tmp')]:
  fd,path=tempfile.mkstemp(dir=folder,prefix='e850-isp-status-',suffix='.png')
  with os.fdopen(fd,'wb') as f:f.write(img)
  assert P(path).read_bytes()==img
  print(P(path).name,len(img),hashlib.sha256(img).hexdigest())
else:print('DRY_OK',len(target))
PY
```

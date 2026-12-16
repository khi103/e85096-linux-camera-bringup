# OV5647 영상 처리 시작 전 장치와 파일 확인

3481f92, 2026-12-16 KST. [입력 출처](20261215-isp-source_KO.md), [3AA·ISP 데이터 비교](20261216-isp-input_KO.md), [이전 MCSC 후보](20261216-isp-mcsc-frame_KO.md). 현재 보드의 복구 부팅은 저장된 카메라 모듈을 사용한다. 아래 명령은 특정 부팅에서만 유효하다. 신규 보드에서는 [SSH 전송 3](20261216-isp-tuning_KO.md)의 인증 설정·부팅 해시와 장치 이름을 실제 기기에 맞춘다.

15:59 SSH_RC=0, COMPLETE=yes. e850-isp-ready-kp6dj040.txt 750 B SHA256 24ce20c7f06c15367a6de1987bea41fa09b351e554eb375e41d20c22b87ce5f6. WSL 비공개, Library 미연결. 전면 센서 219/219 일치, video110, 130, 131, 132, 136, 170의 부모 일치, exynos-is suspended, en_dvfs=1. 네 기본 및 사용자 지정 펌웨어 경로에서 is_lib.bin, is_rta.bin과 setfile_ov5647.bin 모두 absent. 마지막 파일은 /data/vendor/camera에서도 absent. 경로에 대한 stat 결과로서 커널 내장 여부를 판정하지 않는다. COM12, configured high-speed, WLAN 반송파, PC 뷰어와 터널 각 1개.

DT table0의 CAM/INT/MIF/HPG 순서로 ext_front 690000/667000/1539000/0, front_preview 670000/534000/676000/0, front_capture 670000/534000/845000/0. 설정값이며 프레임 중 클럭은 미측정이다.

is-video.c의 V4L2_CID_IS_END_OF_STREAM → is_ischain_open_wrap(true) → is_ischain_open → is_resource_get → is_ischain_power → BTS → is_load_bin 경로에서 라이브러리 오류는 참조 수 증가 전 p_err로 빠져 잠금만 해제한다. 후보 is-resourcemgr.o의 llvm-nm 미정의 심벌에서 is_load_bin 참조를 확인했다. 실제 장애를 유발해 보지 않았다. 단순 파일 열기는 3aa·isp 리더 및 mcsp 하위 장치에서 open_wrap(false)를 사용한다. QUERYCAP은 장치 정보를 읽고 종료하며 그룹을 닫는다. EOS 전에 닫을 때 close on opening과 this chain has not been opened가 나올 수 있다. 다른 단계의 오류는 별도로 판독한다.

### 복구 부팅의 실제 연결과 요청 경로

WSL Ubuntu · SHA256 `e934cd308db1d65695d97b54a0c872c1d9e3f169e257cd03d5240432f5072dd6`

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
echo LOG=udc_$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo LOG=speed_$(cat /sys/class/udc/13600000.dwc3/current_speed)
echo LOG=usb_service_$(systemctl is-active serial-getty@ttyGS0.service || true)
python3 -I - <<'END' 2>&1
from pathlib import Path as P
import subprocess as s,os,re
def report(key,val):print("LOG="+key+"_"+str(val))
import time
dt=P('/sys/firmware/devicetree/base')
sensor=dt/'is_sensor_ov5647@36'
cam=dt/'exynos_is@14440000'
def u(p):return int.from_bytes(p.read_bytes(),'big')
assert (sensor/'setfile_name').read_bytes()==b'setfile_ov5647.bin\0'
report('id_sensor_front',str(u(sensor/'sensor_id'))+','+str(u(cam/'vender/front_sensor_id')))
dev=P('/sys/bus/platform/devices/14430000.exynos_is')
assert (dev/'of_node').resolve()==cam
report('core', (dev/'driver').resolve().name)
for n in [110,130,131,132,136,170]:
 v=P('/sys/class/video4linux/video'+str(n))
 report('video'+str(n),v.joinpath('name').read_text().strip().replace(' ','_')+','+str(int(v.joinpath('device').resolve()==dev.resolve())))
for x in ['power/runtime_status','debug/en_dvfs']:
 if os.access(dev/x,os.R_OK):report(x.split('/')[-1],(dev/x).read_text().strip())
f=P('/lib/firmware')
paths=[f/'updates'/os.uname().release,f/'updates',f/os.uname().release,f]
custom=P('/sys/module/firmware_class/parameters/path').read_text().strip()
if custom:paths.append(P(custom))
report('fw_custom',int(bool(custom)))
for n in ['is_lib.bin','is_rta.bin','setfile_ov5647.bin']:
 def state(p):
  try:
   q=p.stat()
   return 'found'+str(q.st_size)
  except FileNotFoundError:return 'absent'
  except PermissionError:return 'denied'
 report(n,','.join(state(p/n) for p in paths+([P('/data/vendor/camera')] if n.startswith('setfile') else [])))
for p in ['ext_front','front_preview','front_capture','max']:
 q=cam/'is_dvfs/table0'
 report(p,','.join(str(u(q/(p+'_'+t))) if (q/(p+'_'+t)).is_file() else 'na' for t in ('cam','int','mif','hpg')))
END
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
"LOG=com12_"+[int]([System.IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
"LOG=pc_viewer_"+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"LOG=pc_link_"+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
compile(target.split("<<'END' 2>&1\n")[1].split('\nEND')[0],'tty','exec')
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
if sys.argv[2]=='live':
 u=Path('/sys/class/tty/ttyUSB0/device').resolve()
 usb=next((t for t in u.parents if (t/'idVendor').exists()),None)
 assert usb and (usb/'idVendor').read_text().strip()=='0403' and (usb/'idProduct').read_text().strip()=='6001' and Path('/dev/ttyUSB0').is_char_device()
 print('FTDI_0403_6001_WSL_ttyUSB0')
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[1:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-isp-ready-',suffix='.txt',delete=False) as f:
  f.write(p.stdout)
  print(Path(f.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

### V4L2 장치별 기능 조회

WSL Ubuntu · SHA256 `5a6f7b7bfa3cd1d2be96598b04ee4c948ab4d6cf35661a474312d3586d07aa25`

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
echo LOG=udc_$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo LOG=speed_$(cat /sys/class/udc/13600000.dwc3/current_speed)
echo LOG=usb_service_$(systemctl is-active serial-getty@ttyGS0.service || true)
python3 -I - <<'END' 2>&1
from pathlib import Path as P
import subprocess as s,os,re
def report(key,val):print("LOG="+key+"_"+str(val))
import time
dt=P('/sys/firmware/devicetree/base')
sensor=dt/'is_sensor_ov5647@36'
cam=dt/'exynos_is@14440000'
def u(p):return int.from_bytes(p.read_bytes(),'big')
assert (sensor/'setfile_name').read_bytes()==b'setfile_ov5647.bin\0'
report('id_sensor_front',str(u(sensor/'sensor_id'))+','+str(u(cam/'vender/front_sensor_id')))
dev=P('/sys/bus/platform/devices/14430000.exynos_is')
assert (dev/'of_node').resolve()==cam
report('core', (dev/'driver').resolve().name)
import fcntl,struct,stat
def health(stage):
 st=(dev/'power/runtime_status').read_text().strip()
 temp=sorted(int(x.read_text()) for x in P('/sys/class/thermal').glob('thermal_zone*/temp'))
 taint=int(P('/proc/sys/kernel/tainted').read_text())
 report(stage,','.join(map(str,[st,taint,*temp])))
 assert st=='suspended' and taint==12288 and len(temp)==3 and min(temp)>=5000 and 10000 not in temp and max(temp)<55000
 assert {(x/'type').read_text().strip() for x in P('/sys/class/thermal').glob('thermal_zone*')}=={'LITTLE0','LITTLE1','G3D'}
 assert all((x/'mode').read_text().strip()=='enabled' for x in P('/sys/class/thermal').glob('thermal_zone*'))
 assert P('/sys/class/net/wlan0/carrier').read_text().strip()=='1'
 assert P('/sys/class/udc/13600000.dwc3/state').read_text().strip()=='configured'
 assert not s.check_output(['systemctl','list-units','--failed','--no-legend']).strip()
assert u(sensor/'sensor_id')==u(cam/'vender/front_sensor_id')==219
health('before')
nodes=[]
for n,name,mask in [(130,'i0s',0x4002002),(110,'30s',0x4002002),(170,'m0p',0x4001001)]:
 v=P('/sys/class/video4linux/video'+str(n))
 p=P('/dev')/v.name
 a=p.stat()
 assert v.joinpath('device').resolve()==dev.resolve() and stat.S_ISCHR(a.st_mode)
 assert v.joinpath('name').read_text().strip()=='exynos-is-'+name
 assert v.joinpath('dev').read_text().strip()==str(os.major(a.st_rdev))+':'+str(os.minor(a.st_rdev))
 report(v.name,'read'+str(int(os.access(p,os.R_OK)))+','+oct(stat.S_IMODE(a.st_mode)))
 nodes.append((p,name,mask))
if all(os.access(p,os.R_OK) for p,_,_ in nodes):
 for p,name,mask in nodes:
  fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
  try:
   buf=bytearray(104)
   assert fcntl.ioctl(fd,0x80685600,buf)==0
   driver,card,bus,ver,caps,dc=struct.unpack_from('=16s32s32sIII',buf)
   report(name,hex(ver)+','+hex(caps)+','+hex(dc))
   assert driver.rstrip(b'\x00')==('exynos-is-'+name).encode() and dc==mask and caps==mask|0x80000000
  finally:os.close(fd)
  health('closed'+name)
else:report('query','no_access')
END
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
"LOG=com12_"+[int]([System.IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
"LOG=pc_viewer_"+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"LOG=pc_link_"+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
compile(target.split("<<'END' 2>&1\n")[1].split('\nEND')[0],'tty','exec')
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
if sys.argv[2]=='live':
 u=Path('/sys/class/tty/ttyUSB0/device').resolve()
 usb=next((t for t in u.parents if (t/'idVendor').exists()),None)
 assert usb and (usb/'idVendor').read_text().strip()=='0403' and (usb/'idProduct').read_text().strip()=='6001' and Path('/dev/ttyUSB0').is_char_device()
 print('FTDI_0403_6001_WSL_ttyUSB0')
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[1:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-isp-caps-',suffix='.txt',delete=False) as f:
  f.write(p.stdout)
  print(Path(f.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

실행 1은 SSH_RC=1. COM12·뷰어·터널 유지, suspended, taint 12288, 40/42/45°C. 세 노드는 0660, 일반 사용자 읽기 가능. video130에서 ioctl이 0을 반환했고 i0s_0x50a9d,0x84202002,0x4202002를 출력했다. 다음 복합 단언은 예상 비트 오류 때문에 실패한다. 장치 문자열은 별도로 확인되지 않았다. finally에서 닫도록 구성했으나 종료 후 상태는 다음 실행에서 확인한다. Windows 필터에서 UnexpectedLine 3건, 첫 원본 파일 저장 전 중단. 동일 video130은 반복하지 않는다.

### 기능 비트 회귀 검사

WSL Ubuntu · SHA256 `ac7606dbf2c81bbb385543488f50293ef203f27ca9659d9a688339302ad00703`

```bash
python3 -I - <<'PY'
def valid(caps,dc,base):
 mask=base|0x00200000
 return dc==mask and caps==mask|0x80000000
for caps,dc,base in [(0x84202002,0x4202002,0x4002002),(0x84201001,0x4201001,0x4001001)]:
 assert valid(caps,dc,base) and dc!=base
 for b in [1<<i for i in range(32)]:
  assert not valid(caps^b,dc,base) and not valid(caps,dc^b,base)
print('2 positive, 128 negative')
PY
```

### 나머지 두 장치와 종료 후 상태

WSL Ubuntu · SHA256 `133c196ade2f73a292481febdcbc640d85591a1580829484808465182bab63cd`

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
echo LOG=udc_$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo LOG=speed_$(cat /sys/class/udc/13600000.dwc3/current_speed)
echo LOG=usb_service_$(systemctl is-active serial-getty@ttyGS0.service || true)
python3 -I - <<'END' 2>&1
from pathlib import Path as P
import subprocess as s,os,re
def report(key,val):print("LOG="+key+"_"+str(val))
import time
dt=P('/sys/firmware/devicetree/base')
sensor=dt/'is_sensor_ov5647@36'
cam=dt/'exynos_is@14440000'
def u(p):return int.from_bytes(p.read_bytes(),'big')
assert (sensor/'setfile_name').read_bytes()==b'setfile_ov5647.bin\0'
report('id_sensor_front',str(u(sensor/'sensor_id'))+','+str(u(cam/'vender/front_sensor_id')))
dev=P('/sys/bus/platform/devices/14430000.exynos_is')
assert (dev/'of_node').resolve()==cam
report('core', (dev/'driver').resolve().name)
import fcntl,struct,stat
def health(stage):
 st=(dev/'power/runtime_status').read_text().strip()
 temp=sorted(int(x.read_text()) for x in P('/sys/class/thermal').glob('thermal_zone*/temp'))
 taint=int(P('/proc/sys/kernel/tainted').read_text())
 report(stage,','.join(map(str,[st,taint,*temp])))
 assert st=='suspended' and taint==12288 and len(temp)==3 and min(temp)>=5000 and 10000 not in temp and max(temp)<55000
 assert {(x/'type').read_text().strip() for x in P('/sys/class/thermal').glob('thermal_zone*')}=={'LITTLE0','LITTLE1','G3D'}
 assert all((x/'mode').read_text().strip()=='enabled' for x in P('/sys/class/thermal').glob('thermal_zone*'))
 assert P('/sys/class/net/wlan0/carrier').read_text().strip()=='1'
 assert P('/sys/class/udc/13600000.dwc3/state').read_text().strip()=='configured'
 assert not s.check_output(['systemctl','list-units','--failed','--no-legend']).strip()
assert u(sensor/'sensor_id')==u(cam/'vender/front_sensor_id')==219
health('before')
nodes=[]
for n,name,mask in [(110,'30s',0x4002002),(170,'m0p',0x4001001)]:
 v=P('/sys/class/video4linux/video'+str(n))
 p=P('/dev')/v.name
 a=p.stat()
 assert v.joinpath('device').resolve()==dev.resolve() and stat.S_ISCHR(a.st_mode)
 assert v.joinpath('name').read_text().strip()=='exynos-is-'+name
 assert v.joinpath('dev').read_text().strip()==str(os.major(a.st_rdev))+':'+str(os.minor(a.st_rdev))
 report(v.name,'read'+str(int(os.access(p,os.R_OK)))+','+oct(stat.S_IMODE(a.st_mode)))
 nodes.append((p,name,mask))
if all(os.access(p,os.R_OK) for p,_,_ in nodes):
 for p,name,mask in nodes:
  mask |= 0x00200000
  fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
  try:
   buf=bytearray(104)
   assert fcntl.ioctl(fd,0x80685600,buf)==0
   driver,card,bus,ver,caps,dc=struct.unpack_from('=16s32s32sIII',buf)
   report(name,hex(ver)+','+hex(caps)+','+hex(dc))
   report(name+'match',int(driver.rstrip(b'\x00')==('exynos-is-'+name).encode()))
   assert driver.rstrip(b'\x00')==('exynos-is-'+name).encode() and dc==mask and caps==mask|0x80000000
  finally:os.close(fd)
  health('closed'+name)
else:report('query','no_access')
END
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
"LOG=com12_"+[int]([System.IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
"LOG=pc_viewer_"+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"LOG=pc_link_"+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
compile(target.split("<<'END' 2>&1\n")[1].split('\nEND')[0],'tty','exec')
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
if sys.argv[2]=='live':
 u=Path('/sys/class/tty/ttyUSB0/device').resolve()
 usb=next((t for t in u.parents if (t/'idVendor').exists()),None)
 assert usb and (usb/'idVendor').read_text().strip()=='0403' and (usb/'idProduct').read_text().strip()=='6001' and Path('/dev/ttyUSB0').is_char_device()
 print('FTDI_0403_6001_WSL_ttyUSB0')
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[1:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-isp-caps-',suffix='.txt',delete=False) as f:
  f.write(p.stdout)
  print(Path(f.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

실행 2는 SSH_RC=0, COMPLETE=yes. e850-isp-caps-jj9ae424.txt 488 B SHA256 4f0ec5fbcbe9d3245cf09d82bfc934a3f2e7b840c00a2a1327c447b4c505fe20. WSL 비공개. video110 0x84202002/0x04202002, video170 0x84201001/0x04201001. 전자는 V4L2 OUTPUT, 후자는 CAPTURE다. 두 장치 이름 일치, 전후 suspended·taint 12288, 종료 시 40/42/43°C. COM12와 뷰어·터널 유지. 프레임·센서 동기·DVFS·화질 미판정.

[학생 수정](../../tools/boot-stabilization/isp-before-power.patch) 767320c572c7d603e69499bf5bdb9632a7eca0560b87c34861bef688a9f3a5b2. MCSC 수정 후 is-device-ischain.c에 적용한다. OV5647 전면 단일 프로필에서 EOS 처리 전에 전용 setfile 외부 구조와 DDK·RTA의 입력 길이를 확인한다. PABLO의 기존 request_binary와 release_binary를 사용한다. 읽기 비용이 추가되며 검사 이후 파일 변경과 실제 실행 오류는 여전히 가능하다. 적재 시 검사와 각 단계 오류 검출은 유지한다. ABI·계수·보정 적합성을 입증하지 않는다. 원본 모듈과 부팅 파일은 보존한다.

### 증분 빌드 첫 시도와 R153 중단

WSL Ubuntu · SHA256 `c377d5536ada87d475733352c5557f914fdb106c6991e184ee642ad03e016dff`

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-before-power.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-isp-power-XXXXXXXX)
echo "$work"
echo "767320c572c7d603e69499bf5bdb9632a7eca0560b87c34861bef688a9f3a5b2  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-mcsc-frame-exH9IM6d/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "f7c1bdb31c34b3566301dadbab4ff3242938bf25b410c59592453ee6d6fb6077  $old/is-device-ischain.c" | sha256sum -c -
 cp -a "/tmp/e850-mcsc-frame-exH9IM6d/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/is-device-ischain.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-device-ischain.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-device-ischain.o' "$root/build.log"
 if grep -E 'warning:|error:' "$root/build.log";then exit 1;fi
 cmp "$base/build/.config" "$root/build/.config"
 cmp "$base/build/Module.symvers" "$root/build/Module.symvers"
 cmp "$base/build/include/config/kernel.release" "$root/build/include/config/kernel.release"
 llvm-strip --strip-debug -o "$root/fimc-is.ko" "$new/fimc-is.ko"
 for ko in "$new/fimc-is.ko" "$root/fimc-is.ko"; do
  for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
   test "$(modinfo -F "$field" "$old/fimc-is.ko")" = "$(modinfo -F "$field" "$ko")"
  done
  modprobe --dump-modversions "$old/fimc-is.ko" | sort > "$root/previous.crc"
  modprobe --dump-modversions "$ko" | sort > "$root/next.crc"
  cmp "$root/previous.crc" "$root/next.crc"
  test "$(wc -l < "$root/next.crc")" = 309
 done
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$old/Module.symvers" | sort > "$root/old.export"
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$new/Module.symvers" | sort > "$root/new.export"
 cmp "$root/old.export" "$root/new.export"
 test "$(wc -l < "$root/new.export")" = 52
 sha256sum "$root/build.log" "$new/fimc-is.ko" "$root/fimc-is.ko"
 strings "$root/fimc-is.ko" | grep -F 'ISP input %s unavailable before power' > "$root/power-guard.txt"
 test -s "$root/power-guard.txt"
 echo "$profile ABI PASS"
done
```

### 같은 사본에서 소스 일치 확인 후 빌드와 경고 판정 중단

WSL Ubuntu · SHA256 `a810bfd09ecfdfd4a33f50403d577f7b63c65ef9fe0c5edf406141119ea5adf6`

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-before-power.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=/tmp/e850-isp-power-ZdNdhXcT
echo "$work"
echo "767320c572c7d603e69499bf5bdb9632a7eca0560b87c34861bef688a9f3a5b2  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-mcsc-frame-exH9IM6d/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root/build.log"
 src="$new/is-device-ischain.c"
 valid_source() { echo "$1  $src" | sha256sum --check --status; }
 before=f7c1bdb31c34b3566301dadbab4ff3242938bf25b410c59592453ee6d6fb6077
 after=31d515808b6999d72b9772c3988d9395eb4faeaeb42acb4d5e424f71badbdd53
 if valid_source "$before"; then exit 1; fi
 valid_source "$after"
 (cd "$root"; git apply --reverse --unidiff-zero --check "$patchfile")
 test "$(grep -Fc 'ret = e850_ov5647_isp_inputs(device);' "$src")" = 1
 test "$(grep -Fc 'static int e850_ov5647_isp_inputs(' "$src")" = 1
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-device-ischain.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-device-ischain.o' "$root/build.log"
 if grep -E 'warning:|error:' "$root/build.log";then exit 1;fi
 cmp "$base/build/.config" "$root/build/.config"
 cmp "$base/build/Module.symvers" "$root/build/Module.symvers"
 cmp "$base/build/include/config/kernel.release" "$root/build/include/config/kernel.release"
 llvm-strip --strip-debug -o "$root/fimc-is.ko" "$new/fimc-is.ko"
 for ko in "$new/fimc-is.ko" "$root/fimc-is.ko"; do
  for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
   test "$(modinfo -F "$field" "$old/fimc-is.ko")" = "$(modinfo -F "$field" "$ko")"
  done
  modprobe --dump-modversions "$old/fimc-is.ko" | sort > "$root/previous.crc"
  modprobe --dump-modversions "$ko" | sort > "$root/next.crc"
  cmp "$root/previous.crc" "$root/next.crc"
  test "$(wc -l < "$root/next.crc")" = 309
 done
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$old/Module.symvers" | sort > "$root/old.export"
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$new/Module.symvers" | sort > "$root/new.export"
 cmp "$root/old.export" "$root/new.export"
 test "$(wc -l < "$root/new.export")" = 52
 sha256sum "$root/build.log" "$new/fimc-is.ko" "$root/fimc-is.ko"
 strings "$root/fimc-is.ko" | grep -F 'ISP input %s unavailable before power' > "$root/power-guard.txt"
 test -s "$root/power-guard.txt"
 echo "$profile ABI PASS"
done
```

### R114 진단 대조와 ABI 후처리

WSL Ubuntu · SHA256 `a3e0dc45dcb0b9fc6a990204e563181a070b9d5c2cd2b42cd65aa565e9e23c9c`

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-before-power.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=/tmp/e850-isp-power-ZdNdhXcT
echo "$work"
echo "767320c572c7d603e69499bf5bdb9632a7eca0560b87c34861bef688a9f3a5b2  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-mcsc-frame-exH9IM6d/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test -s "$root/build.log"
 test -s "$new/fimc-is.ko"
 echo "40e21c2132915d44d97847f1041f4a32cab1acdca6b9a6440ffcbfe50ad0e894  /tmp/e850-isplayout-hex3GETR/$profile/build.log"|sha256sum -c -
 python3 -I - "$old" "$new" "$root" "$profile" <<'PY'
from pathlib import Path
import re,sys
old,new,root=map(Path,sys.argv[1:4])
def records(base,log):
 results=[]
 for s in log.read_text().splitlines():
  if not ('warning:' in s or 'error:' in s):continue
  m=re.fullmatch(r'(.+):(\d+):(\d+): (warning: .+)',s)
  if not m or not Path(m[1]).is_relative_to(base):
   if base==new: raise ValueError(s)
   continue
  p=Path(m[1]);line=p.read_text().splitlines()[int(m[2])-1]
  results.append((str(p.relative_to(base)),m[3],line,m[4]))
 return results
prior=Path('/tmp/e850-isplayout-hex3GETR')/sys.argv[4]
src=prior/'drivers/media/platform/exynos/camera'
assert (old/'is-device-ischain.c').read_bytes()==(src/'is-device-ischain.c').read_bytes()
prev=records(src,prior/'build.log')
assert len([row for row in prev if row[0]=='is-device-ischain.c'])==5
now=records(new,root/'build.log')
assert len(now)==5
for row in now:
 assert row in prev and row[0]=='is-device-ischain.c' and '-Wunused-function' in row[3],row
 prev.remove(row)
print('previously reviewed compiler diagnostics',len(now))
PY
 cmp "$base/build/.config" "$root/build/.config"
 cmp "$base/build/Module.symvers" "$root/build/Module.symvers"
 cmp "$base/build/include/config/kernel.release" "$root/build/include/config/kernel.release"
 llvm-strip --strip-debug -o "$root/fimc-is.ko" "$new/fimc-is.ko"
 for ko in "$new/fimc-is.ko" "$root/fimc-is.ko"; do
  for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
   test "$(modinfo -F "$field" "$old/fimc-is.ko")" = "$(modinfo -F "$field" "$ko")"
  done
  modprobe --dump-modversions "$old/fimc-is.ko" | sort > "$root/previous.crc"
  modprobe --dump-modversions "$ko" | sort > "$root/next.crc"
  cmp "$root/previous.crc" "$root/next.crc"
  test "$(wc -l < "$root/next.crc")" = 309
 done
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$old/Module.symvers" | sort > "$root/old.export"
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$new/Module.symvers" | sort > "$root/new.export"
 cmp "$root/old.export" "$root/new.export"
 test "$(wc -l < "$root/new.export")" = 52
 sha256sum "$root/build.log" "$new/fimc-is.ko" "$root/fimc-is.ko"
 strings "$root/fimc-is.ko" | grep -F 'ISP input %s unavailable before power' > "$root/power-guard.txt"
 test -s "$root/power-guard.txt"
 echo "$profile ABI PASS"
done
```

### 호스트 회귀 R154의 최초 시도

WSL Ubuntu · SHA256 `92051256a48e5567c6383406d6d241cc47c39e02aeff76502be38a44a42e4d46`

```bash
python3 -I - <<'PY'
from pathlib import Path
import subprocess as sp,tempfile,hashlib
cam=Path('/tmp/e850-isp-power-ZdNdhXcT/ov5647-xchoe938/drivers/media/platform/exynos/camera')
src=(cam/'is-device-ischain.c').read_text()
assert hashlib.sha256(src.encode()).hexdigest()=='31d515808b6999d72b9772c3988d9395eb4faeaeb42acb4d5e424f71badbdd53'
hdr=(cam/'hardware/is-hw-control.h').read_text()
def part(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
body=part(src,'static int is_ischain_open(struct','int is_ischain_open_wrap(')
assert body.index('ret = e850_ov5647_isp_inputs(device);\n\tif (ret)\n\t\treturn ret;')<body.index('is_devicemgr_open(')<body.index('is_resource_get(')
code=r'''
#include <errno.h>
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
typedef uint32_t u32;
#define IS_ENABLED(x) 1
#define USE_ONE_BINARY
#define USE_RTA_BINARY
#define USE_CDH_BINARY
#define IS_SETFILE_SDCARD_PATH "/data/vendor/camera/"
#define IS_ISP_LIB_SDCARD_PATH NULL
#define IS_ISP_LIB "is_lib.bin"
#define IS_RTA_LIB "is_rta.bin"
#define SETFILE_SIZE 0x382000
#define CDH_SIZE 0x20000
#define VRA_LIB_SIZE 0xc0000
#define DDK_LIB_SIZE 0x540000
#define CAMERA_BINARY_DDK_DATA_OFFSET (VRA_LIB_SIZE+0x340000)
#define CAMERA_BINARY_RTA_DATA_OFFSET 0x200000
#define RTA_LIB_SIZE 0x400000
#define SENSOR_NAME_OV5647 219
#define ARRAY_SIZE(x) (sizeof(x)/sizeof((x)[0]))
#define merr(...) ((void)0)
struct is_binary {void *data; size_t size;};
struct is_vender_specific {int front_sensor_id,rear_sensor_id,rear2_sensor_id,rear3_sensor_id,rear4_sensor_id,front2_sensor_id;};
struct is_core {struct {void *private_data;} vender;};
struct platform {int dev;struct is_core *core;};
struct is_device_ischain {struct platform *pdev;};
#define platform_get_drvdata(x) ((x)->core)
#define setup_binary_loader(...) ((void)0)
static u32 buf[12]={0x12345679,8,0,0,1,1,44,0,1,0,4,0};
static size_t len[]={sizeof(buf),5581712,2496320};
static int req,fre,fail=-1,missing=-1,total;
static int request_binary(struct is_binary *b,const char *path,const char *name,int *dev){
 const char *names[]={"setfile_ov5647.bin","is_lib.bin","is_rta.bin"};
 int i=req++;assert(i<3 && dev && !strcmp(name,names[i]));
 assert(i ? !path : path && !strcmp(path,IS_SETFILE_SDCARD_PATH));
 if(fail==i)return -ENOENT;
 b->data=missing==i?NULL:buf;b->size=len[i];return 0;
}
static void release_binary(struct is_binary *b){assert(req==++fre);b->data=NULL;}
'''
code+='\n'.join(x for x in hdr.splitlines() if x.startswith(('#define SET_FILE_MAGIC_NUMBER','#define IS_MAX_SCENARIO','#define IS_MAX_SETFILE')))+'\n'
code+=part(hdr,'struct __setfile_header_ver_2 {','struct setfile_table_entry {')
code+=part(src,'static int e850_setfile_layout','static int is_ischain_loadsetf')
code+=part(src,'static int e850_ov5647_isp_inputs','static int is_ischain_open(struct')
code+=r'''
static struct is_vender_specific priv={.front_sensor_id=219};
static struct is_core core={.vender={&priv}};
static struct platform p={0,&core};
static struct is_device_ischain dev={&p};
static void check(int rc,int reads,int releases){
 req=fre=0;assert(e850_ov5647_isp_inputs(&dev)==rc);
 assert(req==reads && fre==releases);total++;
}
int main(void){
 size_t min[]={1,0x420001,0x200001},max[]={0x382000,0x620000,0x400000};
 check(0,3,3);
 for(int i=0;i<3;i++){
  size_t save=len[i];
  fail=i;check(-ENOENT,i+1,i);fail=-1;
  missing=i;check(-EINVAL,i+1,i+1);missing=-1;
  len[i]=min[i]-1;check(-EINVAL,i+1,i+1);
  len[i]=max[i]+1;check(-EFBIG,i+1,i+1);
  if(i){len[i]=min[i];check(0,3,3);len[i]=max[i];check(0,3,3);}
  len[i]=save;
 }
 buf[10]=5;check(-EINVAL,1,1);buf[10]=4;
 buf[0]=0;check(-EINVAL,1,1);
 priv.rear_sensor_id=1;check(0,0,0);
 priv.rear_sensor_id=0;priv.front_sensor_id=0;check(0,0,0);
 core.vender.private_data=NULL;check(-ENODEV,0,0);
 p.core=NULL;check(-ENODEV,0,0);
 printf("host cases %d\n",total);return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/check'
 sp.run(['cc','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-x','c','-','-o',exe],input=code.encode(),check=True)
 sp.run([exe],check=True)
PY
```

### 구조체 추출 범위를 수정한 호스트 시험

WSL Ubuntu · SHA256 `982e72dd4ab5b3126004c966d07178addf8c79148380687051949049fa582bec`

```bash
python3 -I - <<'PY'
from pathlib import Path
import subprocess as sp,tempfile,hashlib
cam=Path('/tmp/e850-isp-power-ZdNdhXcT/ov5647-xchoe938/drivers/media/platform/exynos/camera')
src=(cam/'is-device-ischain.c').read_text()
assert hashlib.sha256(src.encode()).hexdigest()=='31d515808b6999d72b9772c3988d9395eb4faeaeb42acb4d5e424f71badbdd53'
hdr=(cam/'hardware/is-hw-control.h').read_text()
def part(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
body=part(src,'static int is_ischain_open(struct','int is_ischain_open_wrap(')
assert body.index('ret = e850_ov5647_isp_inputs(device);\n\tif (ret)\n\t\treturn ret;')<body.index('is_devicemgr_open(')<body.index('is_resource_get(')
code=r'''
#include <errno.h>
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
typedef uint32_t u32;
#define IS_ENABLED(x) 1
#define USE_ONE_BINARY
#define USE_RTA_BINARY
#define USE_CDH_BINARY
#define IS_SETFILE_SDCARD_PATH "/data/vendor/camera/"
#define IS_ISP_LIB_SDCARD_PATH NULL
#define IS_ISP_LIB "is_lib.bin"
#define IS_RTA_LIB "is_rta.bin"
#define SETFILE_SIZE 0x382000
#define CDH_SIZE 0x20000
#define VRA_LIB_SIZE 0xc0000
#define DDK_LIB_SIZE 0x540000
#define CAMERA_BINARY_DDK_DATA_OFFSET (VRA_LIB_SIZE+0x340000)
#define CAMERA_BINARY_RTA_DATA_OFFSET 0x200000
#define RTA_LIB_SIZE 0x400000
#define SENSOR_NAME_OV5647 219
#define ARRAY_SIZE(x) (sizeof(x)/sizeof((x)[0]))
#define merr(...) ((void)0)
struct is_binary {void *data; size_t size;};
struct is_vender_specific {int front_sensor_id,rear_sensor_id,rear2_sensor_id,rear3_sensor_id,rear4_sensor_id,front2_sensor_id;};
struct is_core {struct {void *private_data;} vender;};
struct platform {int dev;struct is_core *core;};
struct is_device_ischain {struct platform *pdev;};
#define platform_get_drvdata(x) ((x)->core)
#define setup_binary_loader(...) ((void)0)
static u32 buf[12]={0x12345679,8,0,0,1,1,44,0,1,0,4,0};
static size_t len[]={sizeof(buf),5581712,2496320};
static int req,fre,fail=-1,missing=-1,total;
static int request_binary(struct is_binary *b,const char *path,const char *name,int *dev){
 const char *names[]={"setfile_ov5647.bin","is_lib.bin","is_rta.bin"};
 int i=req++;assert(i<3 && dev && !strcmp(name,names[i]));
 assert(i ? !path : path && !strcmp(path,IS_SETFILE_SDCARD_PATH));
 if(fail==i)return -ENOENT;
 b->data=missing==i?NULL:buf;b->size=len[i];return 0;
}
static void release_binary(struct is_binary *b){assert(req==++fre);b->data=NULL;}
'''
code+='\n'.join(x for x in hdr.splitlines() if x.startswith(('#define SET_FILE_MAGIC_NUMBER','#define IS_MAX_SCENARIO','#define IS_MAX_SETFILE')))+'\n'
code+=part(hdr,'struct __setfile_header_ver_2 {','/* processed setfile header */')
code+=part(src,'static int e850_setfile_layout','static int is_ischain_loadsetf')
code+=part(src,'static int e850_ov5647_isp_inputs','static int is_ischain_open(struct')
code+=r'''
static struct is_vender_specific priv={.front_sensor_id=219};
static struct is_core core={.vender={&priv}};
static struct platform p={0,&core};
static struct is_device_ischain dev={&p};
static void check(int rc,int reads,int releases){
 req=fre=0;assert(e850_ov5647_isp_inputs(&dev)==rc);
 assert(req==reads && fre==releases);total++;
}
int main(void){
 size_t min[]={1,0x420001,0x200001},max[]={0x382000,0x620000,0x400000};
 check(0,3,3);
 for(int i=0;i<3;i++){
  size_t save=len[i];
  fail=i;check(-ENOENT,i+1,i);fail=-1;
  missing=i;check(-EINVAL,i+1,i+1);missing=-1;
  len[i]=min[i]-1;check(-EINVAL,i+1,i+1);
  len[i]=max[i]+1;check(-EFBIG,i+1,i+1);
  if(i){len[i]=min[i];check(0,3,3);len[i]=max[i];check(0,3,3);}
  len[i]=save;
 }
 buf[10]=5;check(-EINVAL,1,1);buf[10]=4;
 buf[0]=0;check(-EINVAL,1,1);
 priv.rear_sensor_id=1;check(0,0,0);
 priv.rear_sensor_id=0;priv.front_sensor_id=0;check(0,0,0);
 core.vender.private_data=NULL;check(-ENODEV,0,0);
 p.core=NULL;check(-ENODEV,0,0);
 printf("host cases %d\n",total);return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/check'
 sp.run(['cc','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-x','c','-','-o',exe],input=code.encode(),check=True)
 sp.run([exe],check=True)
PY
```

### 기존 비활성 조합에 적용한 보존 절차

WSL Ubuntu · SHA256 `6cdeb4ec14ad1140f55e4ef95c70450906fc946283ef1bf06fb4d9d9dc70a208`

```bash
python3 -I - save <<'PY'
from pathlib import Path as P
import hashlib,json,os,tempfile,subprocess,sys,zlib
os.umask(0o077)
root=P.home()/'.local/share/e850-evidence'
base=root/'e850-verified-profiles-p3eagea8/ports'
a=P('/tmp/e850-isp-power-ZdNdhXcT/ov5647-xchoe938')
m=root/'e850-inactive-mode1-seu8hbg6'
sym=P('/tmp/e850-isp-power-ZdNdhXcT/ov5647-xchoe938/build/Module.symvers')
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(f,h):
 assert f.is_file() and not f.is_symlink()
 b=f.read_bytes()
 if sha(b)!=h:raise ValueError(f.name)
 return b
def run(*args):return subprocess.check_output(args,text=True).strip()
g=json.loads(checked(base/'module-graph.json','2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb'))
boot=json.loads(checked(base/'boot-identity.json','66de3da03660edaf7132d0a7798dd48400c699a3038f7bf840ad8601cbb1bb84'))
old=checked(base/'ov5647.dtb',boot['ov5647.dtb']['sha256'])
checked(base/'trial-initramfs.cpio.gz',boot['trial-initramfs.cpio.gz']['sha256'])
dt=m/'ov5647-30fps-mode1.dtb'
new=checked(dt,'e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb')
assert run('fdtget','-ts',dt,'/is_sensor_ov5647@36','setfile_name')=='setfile_ov5647.bin'
assert run('fdtget','-tu',dt,'/exynos_is@14440000/vender','front_sensor_id')=='219'
assert run('fdtget','-tu',dt,'/is_sensor_ov5647@36','sensor_id')=='219'
assert len(new)==len(old) and [(u,v) for u,v in zip(old,new) if u!=v]==[(46,30)]
assert run('fdtget','-tu',dt,'/is_sensor_ov5647@36/modes/mode1','common').split()[:3]==['1296','972','30']
table='/exynos_is@14440000/is_dvfs/table0'
assert len(run('fdtget','-p',dt,table).splitlines())==237
assert [int(run('fdtget','-tu',dt,table,'front_preview_'+n)) for n in ('cam','int','mif')]==[670000,534000,676000]
drivers=[('fimc_is',a/'fimc-is.ko','7f5273e84220691404bf26975dcdd892c6f64fe451314a59f2bbdb5c342ec4b0'),('is_cis_ov5647',m/'is-cis-ov5647.ko','737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e')]
v='5.10.157-debian-r3-g3b6b9ca51034-dirty SMP preempt mod_unload modversions aarch64'
data={'ov5647.dtb':new}
for n,f,h in drivers:
 data[f.name]=checked(f,h)
 assert run('modinfo','-F','vermagic',f)==v and run('modinfo','-F','name',f).replace('-','_')==n
 assert run('modinfo','-F','depends',f).replace('-','_').split(',')==g['modules'][n]['depends']
def versions(flag,f):
 rows=run('modprobe',flag,f).splitlines()
 r={n:int(c,16) for c,n in map(str.split,rows)}
 assert len(r)==len(rows)
 return r
exp=versions('--show-exports',drivers[0][1])
imp=versions('--dump-modversions',drivers[1][1])
assert len(exp)==52 and len(imp)==18
common=exp.keys()&imp.keys()
assert common=={'is_dev','sensor_cis_set_registers','is_sensor_read8','is_sensor_write8','find_peri_by_cis_id'}
kernel=checked(sym,'8dcb0e4391f0e3afcbcd30f25523fc4cdcdfe9dddee97f33b1dc3e766221efb3')
k={n:int(c,16) for c,n,*_ in map(str.split,kernel.decode().splitlines())}
def match(exports):return all((exports if n in common else k).get(n)==c for n,c in imp.items())
assert match(exp)
for n in common:
 bad=exp.copy();bad[n]^=1
 assert not match(bad)
 del bad[n]
 assert not match(bad)
report={'status':'INACTIVE_NO_ISP_FIRMWARE_NO_INSTALL','base':boot,'previous':{n:g['modules'][n] for n,f,h in drivers},'new':{n:{'bytes':len(b),'crc32':'%08x'%zlib.crc32(b),'sha256':sha(b)} for n,b in data.items()},'cis_from_fimc_is':sorted(common),'cis_from_kernel':sorted(imp.keys()-common)}
print('CIS imports',len(common),len(imp)-len(common),'negative',2*len(common),'DT CRC32',report['new']['ov5647.dtb']['crc32'])
if sys.argv[1]=='save':
 d=P(tempfile.mkdtemp(prefix='e850-inactive-ov-power-',dir=root))
 data['manifest.json']=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
 for n,b in data.items():
  with (d/n).open('xb') as f:f.write(b)
  assert checked(d/n,sha(b))==b
 print(d.name,sha(data['manifest.json']))
PY
```

## 결과와 판정 한계

- 첫 빌드 명령은 삽입만 있는 패치의 적용 여부 검사에서 종료됐다. R153대로 이미 한 번 수정된 사본에서 재개했다. 원본 f7c1bdb3…와 수정 후 31d51580…를 혼용하지 않는다. 두 번째 명령에서 make는 성공했으나 경고를 일괄 실패로 처리한 후처리가 중단됐다. R114의 직전 동일 소스 대조를 재사용했다. LME·YPP의 미사용 함수 다섯 건이 전부 같았다. 검사 코드만 재개했다. /tmp 경로는 이번 실행의 기록이다.
- Clang 14.0.7로 is-device-ischain.o를 재컴파일했다. 빌드 로그 43828ee5444c2b3030e40f574caf0bf5383f943c2cb6abf20f32196915fbf053, 모듈 원본 949d25090c95919326336c4b0dbac357923f899763d952b55921c8fb0dbbc5a5, 디버그 제거본 7f5273e84220691404bf26975dcdd892c6f64fe451314a59f2bbdb5c342ec4b0. 입력 심벌 309개, 내보낸 심벌 52개 및 설정·버전 일치. 후보 .config에서 CONFIG_EXTRA_FIRMWARE는 빈 문자열이며 FW_LOADER_COMPRESS가 꺼져 있다.
- 호스트 시험의 최초 추출은 불필요한 구조체의 ulong 때문에 컴파일 오류가 났다. 수정본의 샌드박스 실행은 LeakSanitizer 환경 오류가 발생했다. 동일 수정본을 일반 WSL로 옮겨 23건 통과. 장치 및 파일은 대역이다. 합성 표의 바이트 경계, 누락, NULL, DDK·RTA 길이 경계, 해제 횟수, 대상 프로필 구분을 확인했다. 실제 전원 호출 이전 순서는 소스 검사다. 파일을 교체하면 검사 이후에도 실패할 수 있고, 이 패치로 모든 실패 시 자원 회수가 보장되지는 않는다.
- 저장 명령의 save를 check로 바꿔 먼저 대조한 뒤 저장했다. CIS 의존 심벌 18개, 변조·누락 10건, DT 센서·전면 ID 219 및 전용 이름 확인. WSL 개인 보관 e850-inactive-ov-power-7accbnld/manifest.json SHA256 b811784b40c1731a17cefcc93509d6ba0e471271a991b5a8815ba5bc34c035ec. 새 fimc-is.ko, 기존 737f4e00… CIS, e925b82c… DT. DVS를 변경하지 않았다. 이 묶음에는 튜닝과 실행 라이브러리가 없다. eMMC·RAM 부팅 경로 변경 없음.

공개 자료를 setfile_ov5647.bin, ISV8 PF01, E850-96 3AA 튜닝 생성 도구로 추가 조회했다. [WinLink 하드웨어 설명서 8쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=8)은 내장 ISP 사양을 설명한다. 확인한 결과에서 해당 모듈에 맞는 튜닝 데이터나 생성 규격은 발견하지 못했다. 미공개 자료나 공급처 보유 여부는 미확인이다.

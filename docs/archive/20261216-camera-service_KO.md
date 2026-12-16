# Xfce 아이콘으로 실행하는 OV5647 카메라

[첫 프레임 수정본](20261216-vga-start_KO.md)만 허용한다. 전용 기동 서비스가 열리는 것은 센서가 작동한다는 뜻이 아니다. Linux V4L2 멀티플레인 ABI와 Samsung SS1·VC0의 실제 metadata 배치를 따라 새로 구현했다. [포크의 구현](20261216-live-desktop_KO.md)은 개발 비교용이다. DMA 반환 두 개와 드라이버 순번을 함께 확인한다. NumPy/LUT 변환과 Tk 화면 갱신은 별도로 실행한다. 인증된 로컬 사용자 한 명만 연결된다. 단일 RAM 슬롯을 갱신하고 창이 닫히면 지운다. 아래는 개발 중 실행한 코드다.

### ioctl 및 중단 분기 대역 시험

WSL Ubuntu · SHA256 `3c846f5ff1013674a9a9c25a6b965cb74b5f5c4a766ad36f33fc187fc5a1e7e9`

```bash
set -eu
systemd-analyze verify tools/desktop/e850-camera{,-icon}@.service /tmp/e850-ov-once-n8x3l4ep/e850-platform.service tools/desktop/e850-{xfce,desktop}@.service
python3 -I - <<'PY'
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
import ctypes,os,socket,mmap,struct,runpy,tempfile,types
r=Path('tools/desktop')
for f in ['e850-camera.py','e850-preview.py','install-icon.py']:compile((r/f).read_bytes(),f,'exec')
cam=runpy.run_path(str(r/'e850-camera.py'))
fn=cam['capture_session']
g=fn.__globals__
rule=runpy.run_path('tools/functional-acceptance/e850-ov-raw-pair.py')['raw_pair']
ev=Path.home()/'.local/share/e850-evidence'
for name in ['2laz4o0n','ut1rcslb']:
 b=(ev/('e850-xfce-live-'+name)/'after.kmsg').read_text()
 assert any(cam['FAULT'].search(s) and 'CSIS1' in s for s in b.splitlines())
for case in ['pass','leader','vc','wrong','badflag','tail','off','queue','lost','marker','close']:
 with ExitStack() as scope:
  f=scope.enter_context(tempfile.TemporaryFile());f.truncate(614416)
  slot=scope.enter_context(mmap.mmap(f.fileno(),0))
  a,b=map(scope.enter_context,socket.socketpair())
  events=[];fdmap={};counter=[0];pending=[True,True]
  class Mon:
   last=0;peak=45000;configured=True;batch=[]
   def drain(self):pass
  def op(path,flags):
   if str(path).startswith('/dev/'):
    fd=os.memfd_create('mock')
    fdmap[fd]=str(path)
    return fd
   raise AssertionError
  def ioctl(fd,op,arg):
   leader=fdmap[fd].endswith('102')
   if op==0xc0184800:
    d=os.memfd_create('plane');os.ftruncate(d,struct.unpack_from('<Q',arg)[0]);struct.pack_into('<I',arg,8,d)
   elif op in (0xc0585609,0xc058560f,0xc0585611):
    idx,kind,mem,ptr,n=struct.unpack_from('<II52xIQI',arg)
    assert mem==4 and kind==(10 if leader else 9)
    pl=(ctypes.c_ubyte*(64*n)).from_address(ptr)
    if op==0xc0585609:
     struct.pack_into('<I',arg,72,2);struct.pack_into('<4xI60xI',pl,0,384000,51200)
    elif op==0xc058560f:
     assert idx==counter[0]%4 and n==2
     image=struct.unpack_from('<I',pl,8)[0]
     meta=struct.unpack_from('<I',pl,72)[0]
     if leader:
      assert os.pread(meta,4,0xc7d0)==bytes.fromhex('78563492')
      assert os.pread(meta,4,0x88)==bytes([114,0,0,0])
      if case=='queue':raise OSError
     elif case!='marker':
      os.pwrite(image,bytes(4096),0)
      if case=='tail':os.pwrite(image,b'!',614401)
     pending[leader]=True
    else:
     assert pending[leader]
     pending[leader]=False
     num=counter[0]
     struct.pack_into('<I8xI',arg,0,(num%4)+(case=='wrong'),64 if case=='badflag' else 0)
     if not any(pending):
      i=2+num*3
      if num:Mon.batch.append(f'[@][0][G:SS1][WRN]shot mismatch({i} != {2 if num==1 else i-2})')
      Mon.batch+= [f'[@][0][CSI1][VC0][F{i}] DMA on [0/1/0]',f'[@][0][CSI1][VC0][F{i+1}] DMA off [0/0/0]']
      if case=='lost':Mon.batch.append('CSIS1 Lost start interrupt')
      counter[0]+=1
      assert counter[0]<=6
   elif op==0x40045613:
    events.append('leader' if leader else 'vc')
    if case=='off' and leader:raise OSError
   elif op==0xc008561c:
    key,val=struct.unpack('<II',arg)
    if key==0x9a100e:events.append(val)
   else:assert op in (0xc0045627,0xc0d05605,0xc0145608,0x40045612)
  def poll(r,w,e,t):
   if r==[a]:return ([a] if counter[0]==(1 if case=='close' else 6) else [],[],[])
   if case=='leader' and w:r=[]
   if case=='vc' and r:w=[]
   return r,w,[]
  before=set(os.listdir('/proc/self/fd'))
  with patch.object(os,'open',op),patch.object(g['fcntl'],'ioctl',ioctl),patch.object(g['select'],'select',poll):
   try:result=fn(a,Mon(),rule,f,slot)
   except (OSError,RuntimeError):assert case not in ('pass','vc','leader','close')
   else:assert case in ('pass','vc','leader','close') and result[0]==counter[0]==struct.unpack_from('<Q',slot)[0]
  assert before==set(os.listdir('/proc/self/fd'))
  assert events==([] if case=='queue' else [1,0])+['leader','vc']
  print('OK',case)
PY
```

### 사용자 RAM 전송

WSL Ubuntu · SHA256 `cd40534aa386b9237373df2b90fc0da2d937f79758b3814aa7ab43f6d916bafb`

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
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
from pathlib import Path as P
import hashlib,json,sys
paths=list(map(P,["tools/desktop/e850-camera.py","tools/desktop/e850-preview.py","tools/desktop/e850-camera@.service","tools/desktop/e850-camera-icon@.service","tools/desktop/install-icon.py","tools/desktop/OV5647.desktop","tools/functional-acceptance/e850-ov-raw-pair.py"]))
def sha(b):return hashlib.sha256(b).hexdigest()
items={p.name:[len(p.read_bytes()),sha(p.read_bytes())] for p in paths}
blob=b''.join(p.read_bytes() for p in paths)
print(len(blob),sha(blob))
assert sha(blob)=='143df4661cdabb3cfa6fc5d35e1bd2748df26352c32fc074c95e31333f2d6ce0'
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d; test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; mkdir -m 700 /dev/shm/e850-preview-64650622; cd /dev/shm/e850-preview-64650622; cat > camera; test "$(sha256sum camera|cut -c1-64)" = '+sha(blob)+'; echo READY'
s.run(['sh','-n','-c',cmd],check=True)
print(ssh(cmd,blob))
PY
```

### 서비스 파일 설치와 카메라 대기

WSL Ubuntu · SHA256 `e9f400481af71cb55b4c11ed227eb465da351659a479c9055ad8b19e4504b22f`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='11b61fd348fc'
boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
import hashlib,json,sys
paths=list(map(P,["tools/desktop/e850-camera.py","tools/desktop/e850-preview.py","tools/desktop/e850-camera@.service","tools/desktop/e850-camera-icon@.service","tools/desktop/install-icon.py","tools/desktop/OV5647.desktop","tools/functional-acceptance/e850-ov-raw-pair.py"]))
def sha(b):return hashlib.sha256(b).hexdigest()
items={p.name:[len(p.read_bytes()),sha(p.read_bytes())] for p in paths}
blob=b''.join(p.read_bytes() for p in paths)
print(len(blob),sha(blob))
assert sha(blob)=='143df4661cdabb3cfa6fc5d35e1bd2748df26352c32fc074c95e31333f2d6ce0'

stage=f'items={items!r}\nlength={len(blob)}\ndigest={sha(blob)!r}\nboot={boot!r}\n'+r'''
from pathlib import Path as P
import hashlib,runpy,stat,os,subprocess as s,time
def need(x,msg):
 if not x:raise RuntimeError(msg)
def check(args):
 return s.check_output(args,timeout=24,text=True).strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def sync(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
os.umask(0o077)
need(sha(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode())==boot and check(['systemctl','is-system-running'])=='running','board')
need(sha(P('/usr/local/bin/e850-xfce.py').read_bytes())=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9','Xfce')
need(check(['systemctl','is-active','e850-xfce@e850'])=='active' and P('/sys/class/net/wlan0/carrier').read_text().strip()=='1','desktop')
base=P('/opt/e850-camera')
units=P('/etc/systemd/system')
need(not os.path.lexists(base),'exists')
for p in [units,base.parent]:
 need(p.resolve(strict=True)==p and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner')
for name in items:
 if name.endswith('.service'):need(not os.path.lexists(units/name),'unit exists')
p=P('/dev/shm/e850-preview-64650622/camera')
need(p.resolve(strict=True)==p and p.parent.stat().st_mode&0o777==0o700 and p.parent.stat().st_uid==1000,'path')
with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
 st=os.fstat(f.fileno())
 need(stat.S_ISREG(st.st_mode) and st.st_size==length and st.st_uid==1000 and st.st_nlink==1,'file')
 b=f.read(length+1)
need(sha(b)==digest,'digest')
data={}
for name,(n,h) in items.items():
 data[name],b=b[:n],b[n:]
 need(sha(data[name])==h,'item')
 if name.endswith('.py'):compile(data[name],name,'exec')
need(not b,'end')
g={'__name__':'check'}
exec(data['e850-camera.py'],g)
g['idle']()
print('PREPARED_IDLE',flush=True)
base.mkdir()
for name,content in data.items():
 p=(units if name.endswith('.service') else base)/name
 with p.open('xb') as f:
  f.write(content);f.flush();os.fchmod(f.fileno(),0o644);os.fsync(f.fileno())
 need(sha(p.read_bytes())==items[name][1],'readback')
base.chmod(0o755)
for p in [base,base.parent,units]:sync(p)
check(['systemctl','daemon-reload'])
check(['systemctl','start','e850-camera@e850.service'])
sock=P('/run/e850-camera/preview.sock')
for _ in range(40):
 if sock.is_socket():break
 time.sleep(.1)
need(sock.is_socket() and sock.stat().st_mode&0o777==0o660 and sock.stat().st_uid==0,'socket')
g['idle']()
print('CAMERA_READY_NO_CAPTURE',flush=True)
'''
import base64,gzip
raw=stage.encode();compile(raw,"installer","exec")
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
src='/run/e850-vga-'+token+'/install.py'
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-vga-{token} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I {src}")
print('target',token,hashlib.sha256(raw).hexdigest())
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

### 센서 대기와 실행 결과

WSL Ubuntu · SHA256 `84215c69e4f40671772ec12aef9fd1ef2c1937a4307206ca4baf47d2e439f06d`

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
boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-vga-11b61fd348fc -u e850-camera@e850 -o cat --no-pager|grep -E '^PREPARED_IDLE|^CAMERA_READY|Error:|^READY|^Traceback|^ +File'|tail -7|cut -c1-125|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=STATUS:$(systemctl is-active e850-camera@e850||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)"]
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

### RAM 시험 아이콘 보존과 운영 아이콘 배치

WSL Ubuntu · SHA256 `5506e26109cc8b70c4a68356c9c56fa03a66b0b3e28d4ba98a31eaa0221404c0`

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
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
from pathlib import Path
import shlex
cmd="set -eu\ntest \"$(id -u)\" = 1000\ntest \"$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)\" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d\ncd /run/e850-desktop-e850\ntest \"$(stat -c %u:%a .)\" = 1000:700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active --quiet e850-xfce@e850\nsystemctl is-active --quiet e850-camera@e850\ntest -S /run/e850-camera/preview.sock\ntest ! -e /run/e850-camera/latest\n"

old="""[Desktop Entry]
Type=Application
Name=OV5647 Camera
Comment=Live color preview
Icon=camera-photo
Exec=/run/e850-desktop-e850/ov-f893246eaf5b/preview
Terminal=false
StartupNotify=false
"""
cmd+=r'''
icon="$HOME/Desktop/OV5647.desktop"
test ! -L "$icon"
test -f "$icon" && test "$(sha256sum "$icon"|cut -c1-64)" = OLDHASH || exit 5
test ! -e ov-f893246eaf5b/retired.desktop
mv -n "$icon" ov-f893246eaf5b/retired.desktop
/usr/bin/python3 -I /opt/e850-camera/install-icon.py
test -x "$icon" && cmp /opt/e850-camera/OV5647.desktop "$icon"
echo ICON_READY
'''.replace('OLDHASH',hashlib.sha256(old.encode()).hexdigest())
s.run(['sh','-n','-c',cmd],check=True)
print(ssh(cmd))
PY
```

### 창 준비 확인과 호스트 종료 오류

WSL Ubuntu · SHA256 `a1e39d678f155679f2d38e1a08bfd32fd16750be8a95298e8158eb2f28587767`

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
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
from pathlib import Path
import shlex
cmd="set -eu\ntest \"$(id -u)\" = 1000\ntest \"$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)\" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d\ncd /run/e850-desktop-e850\ntest \"$(stat -c %u:%a .)\" = 1000:700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active --quiet e850-xfce@e850\nsystemctl is-active --quiet e850-camera@e850\ntest -S /run/e850-camera/preview.sock\ntest ! -e /run/e850-camera/latest\n"

import runpy
source=r'''import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;P=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,P(L),P(I),P(L),P(L),P(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,P(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and s.startswith(b'OV5647  |  LIVE #'):matches.append((w,s))
 return matches
class Event(c.Structure):
 _fields_=[('type',I),('serial',L),('sent',I),('display',D),('window',L),('key',L),('fmt',I),('words',c.c_long*5),('padding',c.c_long*14)]
def close(w):
 msg=Event()
 msg.type=33;msg.window=w;msg.display=display;msg.fmt=32
 msg.key=atom(display,b'WM_PROTOCOLS',0)
 msg.words[0]=atom(display,b'WM_DELETE_WINDOW',0)
 assert msg.words[0] in prop(w,b'WM_PROTOCOLS')
 assert api('XSendEvent',I,D,L,I,c.c_long,P(Event))(display,w,0,0,c.byref(msg))
 api('XFlush',I,D)(display)
def ready():
 return Path('/run/e850-camera/preview.sock').is_socket() and not Path('/run/e850-camera/latest').exists() and Path('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status').read_text().strip()=='suspended'
def launch_icon(icon):
 import ctypes as c,sys,os
 g=c.CDLL('libgio-2.0.so.0')
 new=g.g_desktop_app_info_new_from_filename
 new.argtypes=[c.c_char_p];new.restype=c.c_void_p
 app=new(os.fsencode(icon))
 launch=g.g_app_info_launch
 launch.argtypes=[c.c_void_p]*4;launch.restype=c.c_int
 assert app and launch(app,None,None,None)
assert c.sizeof(Event)>=192 and windows() and ready()
print('X_READY',len(windows()),flush=True)
if sys.argv[1]=='probe':sys.exit()
icon=Path.home()/'Desktop/OV5647.desktop'
assert icon.read_bytes()==Path('/opt/e850-camera/OV5647.desktop').read_bytes()
assert not live(windows())
for i in range(2):
 assert ready()
 before=windows()
 launch_icon(icon)
 opened=None
 try:
  for _ in range(60):
   v=live(windows()-before)
   if v:
    (opened,first),=v
    break
   time.sleep(.15)
  assert opened,'no live window'
  time.sleep(6)
  again=live({opened} & windows())
  assert len(again)==1 and again[0][1]!=first,'no refresh'
  print('REFRESH',i,first,again[0][1],flush=True)
 finally:
  if opened and live({opened} & windows()):close(opened)
 for _ in range(60):
  time.sleep(.1)
  if ready() and opened not in windows():break
 else:raise RuntimeError('not released')
 print('CLOSE_OK',i,flush=True)
 time.sleep(1)
'''
compile(source,'client','exec')
job=cmd+"exec python3 -I - probe"
s.run(['sh','-n','-c',job],check=True)
r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',job],input=source.encode(),capture_output=True,timeout=55)
print(r.returncode,r.stdout[-750:],r.stderr[-260:])
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-close-',delete=False) as f:
 f.write(r.stdout+b'\n'+r.stderr)
 print(P(f.name).name,hashlib.sha256(r.stdout+b'\n'+r.stderr).hexdigest())
sys.exit(r.returncode)
PY
```

### GIO 요청과 WM_DELETE_WINDOW 순차 시험

WSL Ubuntu · SHA256 `9f6c594150d5286c8c81f392daa8fa492e68a9596b4bfe943bb0ae3e1ae26d88`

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
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
from pathlib import Path
import shlex
cmd="set -eu\ntest \"$(id -u)\" = 1000\ntest \"$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)\" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d\ncd /run/e850-desktop-e850\ntest \"$(stat -c %u:%a .)\" = 1000:700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active --quiet e850-xfce@e850\nsystemctl is-active --quiet e850-camera@e850\ntest -S /run/e850-camera/preview.sock\ntest ! -e /run/e850-camera/latest\n"

import runpy,sys
source=r'''import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;P=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,P(L),P(I),P(L),P(L),P(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,P(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and s.startswith(b'OV5647  |  LIVE #'):matches.append((w,s))
 return matches
class Event(c.Structure):
 _fields_=[('type',I),('serial',L),('sent',I),('display',D),('window',L),('key',L),('fmt',I),('words',c.c_long*5),('padding',c.c_long*14)]
def close(w):
 msg=Event()
 msg.type=33;msg.window=w;msg.display=display;msg.fmt=32
 msg.key=atom(display,b'WM_PROTOCOLS',0)
 msg.words[0]=atom(display,b'WM_DELETE_WINDOW',0)
 assert msg.words[0] in prop(w,b'WM_PROTOCOLS')
 assert api('XSendEvent',I,D,L,I,c.c_long,P(Event))(display,w,0,0,c.byref(msg))
 api('XFlush',I,D)(display)
def ready():
 return Path('/run/e850-camera/preview.sock').is_socket() and not Path('/run/e850-camera/latest').exists() and Path('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status').read_text().strip()=='suspended'
def launch_icon(icon):
 import ctypes as c,sys,os
 g=c.CDLL('libgio-2.0.so.0')
 new=g.g_desktop_app_info_new_from_filename
 new.argtypes=[c.c_char_p];new.restype=c.c_void_p
 app=new(os.fsencode(icon))
 launch=g.g_app_info_launch
 launch.argtypes=[c.c_void_p]*4;launch.restype=c.c_int
 assert app and launch(app,None,None,None)
assert c.sizeof(Event)>=192 and windows() and ready()
print('X_READY',len(windows()),flush=True)
if sys.argv[1]=='probe':sys.exit()
icon=Path.home()/'Desktop/OV5647.desktop'
assert icon.read_bytes()==Path('/opt/e850-camera/OV5647.desktop').read_bytes()
assert not live(windows())
for i in range(2):
 assert ready()
 before=windows()
 launch_icon(icon)
 opened=None
 try:
  for _ in range(60):
   v=live(windows()-before)
   if v:
    (opened,first),=v
    break
   time.sleep(.15)
  assert opened,'no live window'
  time.sleep(6)
  again=live({opened} & windows())
  assert len(again)==1 and again[0][1]!=first,'no refresh'
  print('REFRESH',i,first,again[0][1],flush=True)
 finally:
  if opened and live({opened} & windows()):close(opened)
 for _ in range(60):
  time.sleep(.1)
  if ready() and opened not in windows():break
 else:raise RuntimeError('not released')
 print('CLOSE_OK',i,flush=True)
 time.sleep(1)
'''
compile(source,'client','exec')
job=cmd+"exec python3 -I - run"
s.run(['sh','-n','-c',job],check=True)
r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',job],input=source.encode(),capture_output=True,timeout=55)
print(r.returncode,r.stdout[-750:],r.stderr[-260:])
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-close-',delete=False) as f:
 f.write(r.stdout+b'\n'+r.stderr)
 print(P(f.name).name,hashlib.sha256(r.stdout+b'\n'+r.stderr).hexdigest())
sys.exit(r.returncode)
PY
```

### 서비스 정리와 재대기 확인

WSL Ubuntu · SHA256 `27d571c609f6ae0d8a56dfe89e6dcd44965ae79be075b30bba52f3020d4d7598`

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
boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-camera@e850 -o cat --no-pager|grep -E '^READY|^LIVE|^RELEASED|Error:|^Traceback|^ +File'|tail -14|cut -c1-125|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=STATUS:$(systemctl is-active e850-camera@e850||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status):$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage)","echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=KLEVEL:$(cat /proc/sys/kernel/printk|xargs|tr \" \" .);echo OBS=ROOT:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);test -S /run/e850-camera/preview.sock && test ! -e /run/e850-camera/latest && echo OBS=REARMED || echo OBS=NOT_READY"]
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

### 첫 배치의 수신기 원본

SHA256 `64650622434a075e048ba8406a92d97887949b0ca572c41725f8e4af34955e77`

```python
"""E850 SS1/VC0 Bayer producer. One authenticated local Xfce viewer at a time."""
from contextlib import ExitStack, contextmanager
import ctypes
import fcntl
import hashlib
import mmap
import os
from pathlib import Path
import pwd
import re
import runpy
import select
import signal
import socket
import struct
import sys
import time

HOME = Path('/run/e850-camera')
CIS = Path('/sys/bus/platform/devices/14410000.is_sensor1')
CORE = Path('/sys/bus/platform/devices/14430000.exynos_is')
PRINTK = Path('/proc/sys/kernel/printk')
NOTES = {
    'fimc_is': 'a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2',
    'is_cis_ov5647': '140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037',
}
RAW = 640 * 480 * 2
LENGTHS = (384000, 51200)
MAGIC = 0xb38 + 0xbc98
STOP = False
FAULT = re.compile(
    r'kernel panic|Unable to handle kernel|Internal error: Oops|\bBUG:|\[BUG\]|WARNING: CPU:|'
    r'(soft|hard) lockup|RCU.*stall|acpm_tmu.*IPC error|Unhandled fault|SError|CFI failure|'
    r'divide by zero|System MMU fault|SysMMU.*fault|E850_CORE STOP|DMA.*(enabled already|page fault|ownership)|'
    r'already DMA enabled|invalid exp_gain_count|driver bug.*active buffer|already clk on|'
    r'is_sensor_runtime_(suspend|resume)\(\):-\d|is_group_stop.*(fail|timeout)|'
    r'is_queue_stop_streaming.*fail|queued buffer is not empty|dvfs table is NOT selected|'
    r'is_sensor_g_module.*(NULL|fail)|is_sensor_[im]clk_(on|off).*fail|is_sensor_gpio_off.*fail|'
    r'v4l2_csi_call.*is fail|sensor stream off is failed|is_sensor_stop:.*ischain is NULL|'
    r'csis_flush_vc_buf_done.*(fail|ldr_framemgr)|RAW VC0 leader.*(mismatch|out of range)|'
    r'RAW force stop requires|(csi|sensor).*tag.*(fail|error|-22)|is_video_poll is fail|'
    r'is_i2c_pin_config: Failed|EXT4-fs error|I/O error|DTP detected|GPU.*(fault|reset failed|power on failed)|'
    r'overlapped|interrupt lost|no Shot|CSIS.*(overflow|CRC|ECC|lost|error)|NDONE|DMA.*delayed|'
    r'ownership mismatch|late shot|Lost (start|end)|frame was done with error', re.I)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def value(path):
    return Path(path).read_text().strip()


def thermal():
    sensors = {}
    for zone in Path('/sys/class/thermal').glob('thermal_zone*'):
        name = value(zone / 'type').removesuffix('_THERMAL')
        temp = int(value(zone / 'temp'))
        require(name not in sensors and value(zone / 'mode') == 'enabled'
                and 5000 <= temp < 76000 and temp != 10000, f'TMU {name} {temp}')
        sensors[name] = temp
    require(sensors.keys() == {'LITTLE0', 'LITTLE1', 'G3D'}, 'TMU zones')
    require(value('/sys/kernel/debug/exynos-thermal/emul_call') == '0', 'TMU emulation')
    require(value('/sys/fs/ext4/mmcblk0p24/errors_count') == '0', 'storage')
    require(value(CORE / 'debug/en_dvfs') == '1', 'camera DVFS disabled')
    return max(sensors.values())


def idle():
    thermal()
    for name, digest in NOTES.items():
        note = Path('/sys/module') / name / 'notes/.note.gnu.build-id'
        require(hashlib.sha256(note.read_bytes()).hexdigest() == digest, 'unverified ' + name)
    require((CIS / 'driver/module').resolve(strict=True).name == 'fimc_is' and
            Path('/sys/bus/i2c/devices/7-0036/driver/module').resolve(strict=True).name
            == 'is_cis_ov5647', 'sensor binding')
    require(value('/sys/devices/system/cpu/online') == '0-7' and
            value('/proc/sys/kernel/tainted') == '12288', 'platform state')
    for key, state in [('scheduler_ready', 'Y'), ('policy_failed', 'N'),
                       ('tables_ready', 'Y'), ('provider_ready', 'Y')]:
        require(value('/sys/module/ems/parameters/' + key) == state, 'EMS ' + key)
    for dev in (CIS, CORE):
        require(value(dev / 'power/runtime_status') == 'suspended', 'camera busy')
    require(value(CIS / 'power/runtime_usage') == '0', 'sensor usage')
    for proc in Path('/proc').glob('[0-9]*'):
        if int(proc.name) == os.getpid():
            continue
        try:
            require(value(proc / 'comm') not in ('insmod', 'rmmod', 'modprobe'), 'module operation')
            for fd in (proc / 'fd').iterdir():
                try:
                    target = os.readlink(fd)
                except FileNotFoundError:
                    continue
                require(not re.match(r'/dev/(video\d+|media\d+|dma_heap/|mali\d+|fb\d+)', target),
                        'device busy')
        except (FileNotFoundError, ProcessLookupError):
            continue


@contextmanager
def console():
    saved = value(PRINTK).split()
    require(saved == ['8', '4', '1', '7'] and
            value('/sys/module/printk/parameters/ignore_loglevel') == 'N', 'console state')
    try:
        PRINTK.write_text('5\n')
        require(value(PRINTK).split() == ['5', *saved[1:]], 'console level')
        yield
    finally:
        PRINTK.write_text(saved[0] + '\n')
        require(value(PRINTK).split() == saved, 'console restore')


class Monitor:
    def __init__(self, fd):
        self.fd = fd
        self.last = None
        self.peak = thermal()
        self.next_check = 0
        self.batch = []
        self.configured = False

    def drain(self, collect=True):
        if time.monotonic() >= self.next_check:
            self.peak = max(self.peak, thermal())
            self.next_check = time.monotonic() + .05
        for _ in range(8192):
            try:
                record = os.read(self.fd, 65536)
            except BlockingIOError:
                return
            header, msg = record.split(b';', 1)
            seq = int(header.split(b',')[1])
            require(record.endswith(b'\n') and (self.last is None or seq == self.last + 1), 'kmsg gap')
            self.last = seq
            msg = msg.split(b'\n', 1)[0].decode(errors='replace')
            if FAULT.search(msg) and not re.search(r'\bdpm: run \[default\] at \[el1_serror\]\s*$', msg):
                raise RuntimeError(f'kernel {seq} {msg[:110]}')
            if collect:
                self.batch.append(msg)
                require(len(self.batch) < 2048, 'pair record bound')
                if msg == '[@][0][G:SS1]bufs: 04, init : 1, asyn: 0, skip: 1, sync : 1':
                    self.configured = True
        raise RuntimeError('kmsg overrun')


def descriptor(stack, path, flags):
    fd = os.open(path, flags | os.O_CLOEXEC)
    stack.callback(os.close, fd)
    return fd


class Queue:
    """Linux arm64 V4L2 multi-planar ABI, Exynos SS1 metadata in plane 1."""

    def __init__(self, stack, number):
        self.fd = descriptor(stack, '/dev/video' + str(number), os.O_NONBLOCK | os.O_RDWR)
        self.kind = 10 if number == 102 else 9
        self.buffers = []
        fcntl.ioctl(self.fd, 0xc0045627, struct.pack('<I', 0x10201 if number == 102 else 0))
        if number == 102:
            self.control(69, (640 << 16) | 480)
        fmt = bytearray(208)
        struct.pack_into('<I4x5I', fmt, 0, self.kind, 640, 480, 0x30314742, 1, 0)
        fcntl.ioctl(self.fd, 0xc0d05605, fmt)

    def control(self, index, data):
        fcntl.ioctl(self.fd, 0xc008561c, struct.pack('<II', 0x009a1000 + index, data))

    def submit(self, op, index, planes):
        desc = bytearray(88)
        address = ctypes.addressof(ctypes.c_char.from_buffer(planes))
        struct.pack_into('<II52xIQI', desc, 0, index, self.kind, 4, address, len(planes) // 64)
        fcntl.ioctl(self.fd, op, desc)
        return struct.unpack_from('<I8xI56xI', desc)

    def allocate(self, stack, heap):
        request = bytearray(struct.pack('<III8x', 4, self.kind, 4))
        fcntl.ioctl(self.fd, 0xc0145608, request)
        require(struct.unpack_from('<I', request)[0] == 4, 'buffer count')
        probe = bytearray(512)
        _, _, count = self.submit(0xc0585609, 0, probe)
        require(count == 2 and struct.unpack_from('<4xI60xI', probe) == LENGTHS, 'plane ABI')
        for _ in range(4):
            pair = []
            for size in LENGTHS:
                alloc = bytearray(struct.pack('<QIIQ', (2 * size + 4095) & ~4095,
                                              0, os.O_CLOEXEC | os.O_RDWR, 0))
                fcntl.ioctl(heap, 0xc0184800, alloc)
                fd = struct.unpack_from('<I', alloc, 8)[0]
                stack.callback(os.close, fd)
                pair.append((fd, stack.enter_context(mmap.mmap(fd, 2 * size))))
            self.buffers.append(pair)

    def enqueue(self, index):
        planes = bytearray(128)
        for i, (fd, _) in enumerate(self.buffers[index]):
            struct.pack_into('<IIi', planes, 64 * i, LENGTHS[i], LENGTHS[i], fd)
        self.submit(0xc058560f, index, planes)

    def returned(self, index):
        try:
            actual, flags, _ = self.submit(0xc0585611, 0, bytearray(128))
        except BlockingIOError:
            return False
        require(actual == index and not flags & 0x40, 'invalid completion')
        return True

    def stream(self, enabled):
        fcntl.ioctl(self.fd, 0x40045612 if enabled else 0x40045613, struct.pack('<I', self.kind))


def prepare(leader, capture, index):
    meta = leader.buffers[index][1][1]
    packet = capture.buffers[index][1][1]
    meta[:] = bytes(len(meta))
    packet[:] = bytes(len(packet))
    struct.pack_into('<I', meta, MAGIC, 0x92345678)
    for offset, node in ((0x58, 2), (0x88, 114)):
        struct.pack_into('<12I', meta, offset, node, 1, 0, 0, 640, 480,
                         0, 0, 640, 480, 0x30314742, 10)
    capture.buffers[index][0][1][:4096] = b'\x5a' * 4096
    capture.enqueue(index)
    leader.enqueue(index)


def complete(mon, leader, capture, index):
    until = time.monotonic() + 8
    reads, writes = [capture.fd], [leader.fd]
    while reads or writes:
        mon.drain()
        require(time.monotonic() < until, 'DQBUF timeout')
        r, w, _ = select.select(reads, writes, [], .05)
        if w and leader.returned(index):
            writes.clear()
        if r and capture.returned(index):
            reads.clear()
    raw = capture.buffers[index][0][1][:]
    require(len(raw) == 768000 and raw[:4096] != b'\x5a' * 4096
            and raw[RAW:] == bytes(153600), 'DMA extent or marker')
    return raw


def publish(f, slot, number, image):
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    try:
        slot[16:] = image[:RAW]
        struct.pack_into('<QQ', slot, 0, number, time.monotonic_ns())
        return True
    finally:
        fcntl.flock(f, fcntl.LOCK_UN)


def capture_session(client, mon, validate, f, slot):
    previous, expected, count, sent = 0, 1, 0, 0
    # Unwind in this order even if a stream-off ioctl raises: sensor,
    # leader, VC0, both nodes, then the mappings and heap.
    with ExitStack() as buffers, ExitStack() as devices:
        heap = descriptor(buffers, '/dev/dma_heap/system-uncached', os.O_RDWR)
        leader = Queue(devices, 102)
        capture = Queue(devices, 214)
        for node in (leader, capture):
            node.allocate(buffers, heap)
        for node in (capture, leader):
            node.stream(True)
            devices.callback(node.stream, False)
        begin = time.monotonic()
        while not STOP:
            if select.select([client], [], [], 0)[0]:
                break
            mon.drain()
            require(not any(re.search(r'mismatch|bigger than| DMA (on|off) ', x)
                            for x in mon.batch), 'unexpected pair transition')
            index = count % 4
            prepare(leader, capture, index)
            if count == 0:
                devices.callback(leader.control, 14, 0)
                leader.control(14, 1)
            raw = complete(mon, leader, capture, index)
            until = time.monotonic() + .3
            while True:
                mon.drain()
                require(mon.configured, 'SS1 configuration')
                pair = validate(mon.batch, previous, expected)
                if pair:
                    break
                require(time.monotonic() < until, 'missing DMA completion')
                time.sleep(.002)
            previous, expected = pair
            mon.batch.clear()
            count += 1
            sent += publish(f, slot, count, raw)
            if count == 1 or count % 300 == 0:
                print('LIVE', count, sent, previous, mon.peak, flush=True)
        elapsed = time.monotonic() - begin
    mon.drain()
    require(not any(' DMA on ' in line for line in mon.batch), 'late DMA')
    return count, sent, round(elapsed, 3), mon.peak, mon.last


def session(client, account, validate):
    idle()
    with ExitStack() as stack:
        mon = Monitor(descriptor(stack, '/dev/kmsg', os.O_RDONLY | os.O_NONBLOCK))
        mon.drain(False)
        path = HOME / 'latest'
        f = path.open('x+b')
        stack.callback(path.unlink)
        stack.enter_context(f)
        f.truncate(16 + RAW)
        slot = stack.enter_context(mmap.mmap(f.fileno(), 0))
        os.fchown(f.fileno(), 0, account.pw_gid)
        os.fchmod(f.fileno(), 0o640)
        try:
            client.sendall(b'R')
        except (BrokenPipeError, ConnectionResetError):
            return
        if STOP or select.select([client], [], [], 0)[0]:
            return
        with console():
            result = capture_session(client, mon, validate, f, slot)
        idle()
        mon.drain(False)
        print('RELEASED', *result, flush=True)


def stop(*_):
    global STOP
    STOP = True


def serve(user):
    account = pwd.getpwnam(user)
    require(1000 <= account.pw_uid < 60000 and account.pw_gid != 0, 'desktop user')
    require(HOME.resolve(strict=True) == HOME and HOME.stat().st_uid == 0
            and HOME.stat().st_mode & 0o777 == 0o710, 'runtime directory')
    os.chown(HOME, 0, account.pw_gid)
    os.umask(0o077)
    validate = runpy.run_path(str(Path(__file__).with_name('e850-ov-raw-pair.py')))['raw_pair']
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    sock = HOME / 'preview.sock'
    while not STOP:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            listener.bind(str(sock))
            os.chown(sock, 0, account.pw_gid)
            os.chmod(sock, 0o660)
            listener.listen(1)
            print('READY', flush=True)
            while not select.select([listener], [], [], .5)[0]:
                if STOP:
                    return
            client, _ = listener.accept()
            sock.unlink()
        with client:
            _, uid, _ = struct.unpack('3i', client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            if uid == account.pw_uid and not STOP:
                session(client, account, validate)


if __name__ == '__main__':
    require(os.geteuid() == 0 and len(sys.argv) == 2, 'service account')
    serve(sys.argv[1])
```

### 장치 반환과 남은 창

WSL Ubuntu · SHA256 `784988972c585a803ef262842935b48a6199da04b54774ef482157a686cc2c4a`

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
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
from pathlib import Path
import shlex
cmd="set -eu\ntest \"$(id -u)\" = 1000\ntest \"$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)\" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d\ncd /run/e850-desktop-e850\ntest \"$(stat -c %u:%a .)\" = 1000:700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active --quiet e850-xfce@e850\n"

import runpy,sys
source=r'''import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;P=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,P(L),P(I),P(L),P(L),P(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,P(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and s.startswith(b'OV5647  |  LIVE #'):matches.append((w,s))
 return matches
class Event(c.Structure):
 _fields_=[('type',I),('serial',L),('sent',I),('display',D),('window',L),('key',L),('fmt',I),('words',c.c_long*5),('padding',c.c_long*14)]
def close(w):
 msg=Event()
 msg.type=33;msg.window=w;msg.display=display;msg.fmt=32
 msg.key=atom(display,b'WM_PROTOCOLS',0)
 msg.words[0]=atom(display,b'WM_DELETE_WINDOW',0)
 assert msg.words[0] in prop(w,b'WM_PROTOCOLS')
 assert api('XSendEvent',I,D,L,I,c.c_long,P(Event))(display,w,0,0,c.byref(msg))
 api('XFlush',I,D)(display)
def ready():
 return Path('/run/e850-camera/preview.sock').is_socket() and not Path('/run/e850-camera/latest').exists() and Path('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status').read_text().strip()=='suspended'
def launch_icon(icon):
 import ctypes as c,sys,os
 g=c.CDLL('libgio-2.0.so.0')
 new=g.g_desktop_app_info_new_from_filename
 new.argtypes=[c.c_char_p];new.restype=c.c_void_p
 app=new(os.fsencode(icon))
 launch=g.g_app_info_launch
 launch.argtypes=[c.c_void_p]*4;launch.restype=c.c_int
 assert app and launch(app,None,None,None)
for w in windows():
 t=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
 if t and b'OV5647' in bytes(t):print(t[:82])
print('READY',ready())
print('X_READY',len(windows()),flush=True)
if sys.argv[1]=='probe':sys.exit()
icon=Path.home()/'Desktop/OV5647.desktop'
assert icon.read_bytes()==Path('/opt/e850-camera/OV5647.desktop').read_bytes()
assert not live(windows())
for i in range(2):
 assert ready()
 before=windows()
 launch_icon(icon)
 opened=None
 try:
  for _ in range(60):
   v=live(windows()-before)
   if v:
    (opened,first),=v
    break
   time.sleep(.15)
  assert opened,'no live window'
  time.sleep(6)
  again=live({opened} & windows())
  assert len(again)==1 and again[0][1]!=first,'no refresh'
  print('REFRESH',i,first,again[0][1],flush=True)
 finally:
  if opened and live({opened} & windows()):close(opened)
 for _ in range(60):
  time.sleep(.1)
  if ready() and opened not in windows():break
 else:raise RuntimeError('not released')
 print('CLOSE_OK',i,flush=True)
 time.sleep(1)
'''
compile(source,'client','exec')
job=cmd+"exec python3 -I - probe"
s.run(['sh','-n','-c',job],check=True)
r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',job],input=source.encode(),capture_output=True,timeout=55)
print(r.returncode,r.stdout[-750:],r.stderr[-260:])
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-close-',delete=False) as f:
 f.write(r.stdout+b'\n'+r.stderr)
 print(P(f.name).name,hashlib.sha256(r.stdout+b'\n'+r.stderr).hexdigest())
sys.exit(r.returncode)
PY
```

### 보드 로그 보존

WSL Ubuntu · SHA256 `c2a29ed8e763808982fadc665952d1988f250b6e53e69cc3e8c7449615af800e`

```bash
python3 -I - pair live <<'PY'
import runpy,sys,hashlib,subprocess,os,tempfile,re
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/desktop/install-remote.py')
assert hashlib.sha256(Path('tools/desktop/install-remote.py').read_bytes()).hexdigest()=='6c7008f494f3454222cb06a0c2108c5154d8ff0c4994b9c093b79ce447c8374d'
cmd=r'''set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d
f=/run/e850-platform-startup.kmsg
test -f "$f" && test ! -L "$f" && test "$(stat -c %s "$f")" -lt 524288
sha256sum "$f" | cut -c1-64
cat "$f"
printf '\n!RING_START\n'
timeout 9 python3 -I - <<'EOS'
import os,sys,time,errno
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
out=[]
try:
 for i in range(16000):
  try:b=os.read(fd,65536)
  except BlockingIOError:break
  except BrokenPipeError:
   out.append(b'!EPIPE\n')
   continue
  if not b:break
  out.append(b)
 else:raise RuntimeError('limit')
finally:os.close(fd)
v=b''.join(out)
assert 0<len(v)<2097152
sys.stdout.buffer.write(v)
EOS
'''
subprocess.run(['sh','-n'],input=cmd,text=True,check=True)
compile(cmd.split("<<'EOS'\n")[1].split('\nEOS')[0],'board','exec')
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
def number(line):return int(line.split(b',',2)[1])
if sys.argv[2]=='dry':print('SSH',len(cmd));sys.exit()
cfg=m['windows'](type('Win',(),{'POWERSHELL':'powershell.exe'}),r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=22)
assert r.returncode==0 and not r.stderr and r.stdout.count(b'\n!RING_START\n')==1
raw,b=r.stdout.split(b'\n!RING_START\n')
assert raw.split(b'\n',1)[0]==b'47c35950969a0f64dbdc33ee18fa99770b35184a702dd43ca4b0e38a5a427d61'

with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-idle-ring-',delete=False) as f:
 f.write(b);print(Path(f.name).name,hashlib.sha256(b).hexdigest())
print('GAPS',b.count(b'!EPIPE\n'))
for part in b.split(b'!EPIPE\n'):
 if part:
  rows=split(part);print(number(rows[0]),number(rows[-1]),len(rows))
  assert all(number(y)==number(x)+1 for x,y in zip(rows,rows[1:]))
PY
```

### 시작 로그 겹침과 새 결함 주입

WSL Ubuntu · SHA256 `3d3b9f1045b844b60c0f7d785a9c1ca482e3869a4483185732532df70f5a344e`

```bash
python3 -I - <<'PY'
import runpy,re,hashlib,os
from pathlib import Path
from unittest.mock import patch
g=runpy.run_path('tools/desktop/e850-camera.py')
C=g['Monitor']
d=Path.home()/'.local/share/e850-evidence'
ring=(d/'e850-idle-ring-l7_li9ew').read_bytes()
assert hashlib.sha256(ring).hexdigest()=='cfcb9aee9bb80586d60ef8c997e30c0a06691d3204aa0f02e1ddcaa4a5c61cfb'
def split(data):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',data)[1:]
a,b=ring.split(b'!EPIPE\n')
assert a==split((d/'e850-vga-start-z2s_6jqh').read_bytes())[812]
rows=split(b)
archive={812:a,**dict(enumerate(rows[:4589-2462+1],2462))}
for why in ['ok','live','altered','short','gap','sensor']:
 events=[a,BrokenPipeError()]+rows
 if why=='live':events.append(BrokenPipeError())
 if why=='altered':events[3]+=b'changed'
 if why=='short':events=events[:4]
 if why=='gap':events.pop(-4)
 if why=='sensor':events.append(b'3,4633,3,-;CSIS1 Lost start interrupt\n')
 events=iter(events)
 def read(*_):
  r=next(events,BlockingIOError())
  if isinstance(r,Exception):raise r
  return r
 with patch.dict(C.__init__.__globals__,thermal=lambda:42000),patch.object(os,'read',read):
  m=C(1);m.last=4589
  try:m.drain(False,[archive.get(i) for i in range(4590)])
  except (RuntimeError,BrokenPipeError):assert why!='ok'
  else:assert why=='ok' and m.last==4632
  print('OVERLAP_OK',why)
PY
```

### 개선 서비스 전송

WSL Ubuntu · SHA256 `d246b38481373194007ee3326ce314990ae074b308d7291e3a30c05816e9952c`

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
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
from pathlib import Path as P
import hashlib,json,sys
paths=[P('tools/desktop/e850-camera.py')]
def sha(b):return hashlib.sha256(b).hexdigest()
items={p.name:[len(p.read_bytes()),sha(p.read_bytes())] for p in paths}
blob=b''.join(p.read_bytes() for p in paths)
print(len(blob),sha(blob))
assert sha(blob)=='c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae'
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d; test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; mkdir -m 700 /dev/shm/e850-preview-c4ca9b9c; cd /dev/shm/e850-preview-c4ca9b9c; cat > camera; test "$(sha256sum camera|cut -c1-64)" = '+sha(blob)+'; echo READY'
s.run(['sh','-n','-c',cmd],check=True)
print(ssh(cmd,blob))
PY
```

### 현재 로그와 일치할 때만 교체

WSL Ubuntu · SHA256 `e8a7f50a453154417aee9e7181976259fd1ccbbdb021ce382aa34fc5866792e2`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='636310f56fd6'
boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '

P=Path
stage=f'boot={boot!r}\n'+r'''
from pathlib import Path as P
import os,subprocess as s,time,hashlib,stat
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
 if not x:raise RuntimeError(msg)
def checked(p,h):
 need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_size<524288,'path')
 b=p.read_bytes()
 need(sha(b)==h,'digest '+p.name)
 return b
def put(p,b,mode):
 with p.open('xb') as f:
  f.write(b);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())
 need(checked(p,sha(b))==b,'new file')
def run(*args):return s.check_output(args,timeout=12,text=True).strip()
unit='e850-camera@e850'
need(sha(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode())==boot,'boot')
fail=run('systemctl','list-units','--plain','--no-legend','--failed','--no-pager').splitlines()
need([x.split()[0] for x in fail]==[unit+'.service'],'unexpected failure')
need('BrokenPipeError' in run('journalctl','-b','-u',unit,'-o','cat','--no-pager'),'cause')
p=P('/opt/e850-camera/e850-camera.py')
old=checked(p,'64650622434a075e048ba8406a92d97887949b0ca572c41725f8e4af34955e77')
q=P('/dev/shm/e850-preview-c4ca9b9c/camera')
need(q.parent.stat().st_uid==1000 and q.parent.stat().st_mode&0o777==0o700,'inbox')
with os.fdopen(os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
 need(stat.S_ISREG(os.fstat(f.fileno()).st_mode),'type')
 new=f.read(65536)
need(sha(new)=='c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae','upgrade')
g={'__name__':'check'}
exec(compile(new,'new','exec'),g)
g['idle']()
a=checked(P('/run/e850-ov-display-f893246eaf5b/kernel.kmsg'),'46c1613811368eaa6a56e4ea14448ca25fda6f42b1d1df6cf5c3f0934129ccbf')
need(a.startswith(P('/run/e850-platform-startup.kmsg').read_bytes()),'startup')
put(P('/run/e850-camera-startup.kmsg'),a,0o600)
with g['ExitStack']() as stack:
 mon=g['Monitor'](g['descriptor'](stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))
 mon.attach()
 need(mon.last>=4632,'truncated')
 print('HISTORY_OK',mon.last,flush=True)
g['idle']()
put(p.with_name('.before-c4ca9b9c'),old,0o600)
t=p.with_name('.camera-c4ca9b9c')
put(t,new,0o644)
os.replace(t,p)
fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
os.fsync(fd);os.close(fd)
run('systemctl','start',unit)
for _ in range(50):
 if P('/run/e850-camera/preview.sock').is_socket():break
 time.sleep(.1)
need(P('/run/e850-camera/preview.sock').is_socket(),'socket')
g['idle']()
print('READY_NO_CAPTURE',flush=True)
'''
import base64,gzip
raw=stage.encode();compile(raw,"installer","exec")
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
src='/run/e850-vga-'+token+'/install.py'
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-vga-{token} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I {src}")
print('target',token,hashlib.sha256(raw).hexdigest())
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

### 시작 로그 연결 후 대기 판정

WSL Ubuntu · SHA256 `f6599841a190119aa8f91ad026a383b8ab1f3b42def1b8f37e797dcb3f6bf037`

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
boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-vga-636310f56fd6 -u e850-camera@e850 -o cat --no-pager|grep -E '^HISTORY_OK|^KMSG_RECHECK|^READY_NO_CAPTURE|Error:|^READY|^Traceback|^ +File'|tail -7|cut -c1-125|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=STATUS:$(systemctl is-active e850-camera@e850||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)"]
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

### 운영 창 로그를 분리해 표시와 재실행 판정

WSL Ubuntu · SHA256 `446e9e2a764c5827fa8dc67808ad1abc7f91be79787306f0fffded8f9bec1c35`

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
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
from pathlib import Path
import shlex
cmd="set -eu\ntest \"$(id -u)\" = 1000\ntest \"$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)\" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d\ncd /run/e850-desktop-e850\ntest \"$(stat -c %u:%a .)\" = 1000:700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active --quiet e850-xfce@e850\nsystemctl is-active --quiet e850-camera@e850\ntest -S /run/e850-camera/preview.sock\ntest ! -e /run/e850-camera/latest\n"

import runpy,sys
source=r'''import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;P=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,P(L),P(I),P(L),P(L),P(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,P(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and s.startswith(b'OV5647  |  LIVE #'):matches.append((w,s))
 return matches
class Event(c.Structure):
 _fields_=[('type',I),('serial',L),('sent',I),('display',D),('window',L),('key',L),('fmt',I),('words',c.c_long*5),('padding',c.c_long*14)]
def close(w):
 msg=Event()
 msg.type=33;msg.window=w;msg.display=display;msg.fmt=32
 msg.key=atom(display,b'WM_PROTOCOLS',0)
 msg.words[0]=atom(display,b'WM_DELETE_WINDOW',0)
 assert msg.words[0] in prop(w,b'WM_PROTOCOLS')
 assert api('XSendEvent',I,D,L,I,c.c_long,P(Event))(display,w,0,0,c.byref(msg))
 api('XFlush',I,D)(display)
def ready():
 return Path('/run/e850-camera/preview.sock').is_socket() and not Path('/run/e850-camera/latest').exists() and Path('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status').read_text().strip()=='suspended'
def launch_icon(icon):
 import ctypes as c,sys,os
 g=c.CDLL('libgio-2.0.so.0')
 new=g.g_desktop_app_info_new_from_filename
 new.argtypes=[c.c_char_p];new.restype=c.c_void_p
 app=new(os.fsencode(icon))
 launch=g.g_app_info_launch
 launch.argtypes=[c.c_void_p]*4;launch.restype=c.c_int
 with open('camera-session-'+str(i)+'.log','xb') as log:
  keep=[os.dup(j) for j in [1,2]]
  try:
   for j in [1,2]:os.dup2(log.fileno(),j)
   assert app and launch(app,None,None,None)
  finally:
   for j,saved in enumerate(keep,1):
    os.dup2(saved,j)
    os.close(saved)
assert c.sizeof(Event)>=192 and windows() and ready()
print('X_READY',len(windows()),flush=True)
if sys.argv[1]=='probe':sys.exit()
icon=Path.home()/'Desktop/OV5647.desktop'
assert icon.read_bytes()==Path('/opt/e850-camera/OV5647.desktop').read_bytes()
for w in windows():
 if (prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME'))==b'OV5647  |  Camera unavailable':
  close(w)
time.sleep(.3)
assert not live(windows())
for i in range(2):
 assert ready()
 before=windows()
 launch_icon(icon)
 opened=None
 try:
  for _ in range(60):
   v=live(windows()-before)
   if v:
    (opened,first),=v
    break
   time.sleep(.15)
  assert opened,'no live window'
  time.sleep(7)
  again=live({opened} & windows())
  assert len(again)==1 and again[0][1]!=first,'no refresh'
  print('REFRESH',i,first,again[0][1],flush=True)
 finally:
  if opened and live({opened} & windows()):close(opened)
 for _ in range(60):
  time.sleep(.1)
  if ready() and opened not in windows():break
 else:raise RuntimeError('not released')
 data=Path('camera-session-'+str(i)+'.log').read_bytes().splitlines()
 print('CLOSE_OK',i,[s[:65] for s in data if s.startswith((b'SHOW ',b'CLOSED '))][-2:],flush=True)
 time.sleep(1)
'''
compile(source,'client','exec')
job=cmd+"umask 077; exec python3 -I - run"
s.run(['sh','-n','-c',job],check=True)
r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',job],input=source.encode(),capture_output=True,timeout=55)
print(r.returncode,r.stdout[-750:],r.stderr[-260:])
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-close-',delete=False) as f:
 f.write(r.stdout+b'\n'+r.stderr)
 print(P(f.name).name,hashlib.sha256(r.stdout+b'\n'+r.stderr).hexdigest())
sys.exit(r.returncode)
PY
```

### 검증된 드라이버에서만 서비스와 아이콘 자동 준비

WSL Ubuntu · SHA256 `4d24371c6ede6039d4fdf67dc4dbe88404372cb861a31c48e5d5fd06ebab2400`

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
boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["d=/opt/e850-camera; u=/etc/systemd/system; test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)\" = suspended && test -S /run/e850-camera/preview.sock && test ! -e /run/e850-camera/latest && systemctl is-active --quiet e850-camera@e850 && test \"$(journalctl -b -u e850-camera@e850 -o cat --no-pager|grep -c \"^RELEASED \")\" = 2 || exit 20;echo OBS=STATUS:IDLE","test \"$(sha256sum /etc/systemd/system/e850-camera@.service|cut -c1-64)\" = 99f06b4cabd404b2ece35f52524f149d8d93532e104173fa68ab49b74132c4d6 && test \"$(sha256sum /etc/systemd/system/e850-camera-icon@.service|cut -c1-64)\" = 89aac9cec992917c3d72b2708cd9919d3620fd3b06b6f36648a9d2f0fc50ccc0 || exit 22;echo OBS=UNITS:OK","systemctl enable e850-camera@e850.service e850-camera-icon@e850.service && systemctl start e850-camera-icon@e850.service && systemctl is-enabled --quiet e850-camera@e850.service && systemctl is-enabled --quiet e850-camera-icon@e850.service && systemctl is-active --quiet e850-camera-icon@e850.service && test -S /run/e850-camera/preview.sock && test ! -e /run/e850-camera/latest && echo OBS=ICON:ENABLED"]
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

## 재현과 운영 범위

최종 코드에서는 e850-camera.py의 SHA256이 `c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae`다. 설치 이력 첫 파일은 64650622…이다. 그 파일을 재구성할 때만 이 문서의 첫 배치 소스를 사용한다. 일반 설치에서는 수정된 최종 코드를 바로 사용한다. e850-preview.py는 181e37c1…, e850-ov-raw-pair.py는 66842467…이다. 모듈 build-id note와 완전한 플랫폼 시작 로그가 필요하다. 현재 부팅에 한해 남겨 둔 추가 시작 기록은 tmpfs에 있고, 재부팅하면 사라진다.

화면은 소프트웨어 BGGR10 → 2×2 셀당 RGB 한 점 → 채널별 보정과 LUT → 320×240 PPM → 2배 확대 → Tk/Xfce → SSH 터널을 통한 TigerVNC 순서다. ISP 영상이나 PC에서 실측한 네트워크 FPS와 구분한다. GIO와 X11 종료 실측은 7.296초와 7.286초다. 25초 시험 결과는 앞선 유한 진단용 앱의 기록이다. 매 프레임 저장이나 해시는 사용하지 않는다. 한 슬롯에서 화면이 늦으면 가장 최근 영상만 변환한다. 중단 시 보드 카메라 로그와 현재 센서·저장·온도를 확인한다. 오류를 무시하거나 자동으로 촬영을 재시도하지 않는다.

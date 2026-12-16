# RAW 프리뷰의 CAM 주파수 정책

[이전 촬영 88개 표본과 SS1 분기](20261216-isp-remaining_KO.md)를 재사용한다. 기본 프로필에서 NORMAL 시나리오는 외부 센서 전용 QoS 요청에 들어가지 않는다. 단일 전면 프리뷰에 쓰이는 ischain/is-v8_20_0/is-hw-dvfs.c 1368행은 position FRONT와 streaming_cnt 1을 확인한다. 이는 ISP 없는 RAW 경로에서 같은 시나리오가 이미 실행됐다는 뜻은 아니다. 소스 SHA256 aa0040d66e856ee87bd33eccf921acded2f5720ca688f06547a1f37c6edcb8b9.

drivers/soc/samsung/pm_qos/exynos_pm_qos.c SHA256 8bfde7f256c02400476e4294be8505bb7f53b784b4f080f59b81ee754bca35bd. 1142–1164, 1210–1310행의 misc 인터페이스는 열 때 별도 요청을 만들고 4바이트 부호 있는 정수를 읽고 쓰며 마지막 close에서 해당 요청을 제거한다. drivers/devfreq/exynos/exynos-devfreq.c SHA256 069cc5c9e31b6d056616b6673f700701d12665ca3c98940f84d8671f7d8734ca. 183행 cur_freq는 previous_freq, 505–562행의 CAL 읽기는 실패 시 old_freq로 대체될 수 있다. 하드웨어 클럭의 독립 계측과 구분한다. 최초 관찰은 장치 파일의 메타데이터와 기존 주파수, DT 요청값만 읽고 misc 장치를 열지 않는다.

### 현재 부팅의 CAM 정책과 misc 장치 정보

WSL Ubuntu · SHA256 `4a1d28517801ef8afebbfbf0723d520452b218ddea5c76be55f1a4a25c0b5a5f`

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
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","test \"$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)\" = suspended || exit 37; for k in cam_throughput cam_throughput_max;do if test -c /dev/$k; then echo OBS=DEV:$k:$(stat -c%t.%T.%u.%a /dev/$k):$(cat /sys/class/misc/$k/dev); else echo OBS=NO:$k;fi;done;echo OBS=MODULE:$(wc -l </proc/modules);echo OBS=FAULT:$(systemctl --failed --no-legend|wc -l);echo OBS=FREE:$(df -Pk /boot|awk 'END{print $4}')","d=/sys/class/devfreq/17000040.devfreq_cam; for k in governor available_frequencies min_freq max_freq cur_freq target_freq;do echo OBS=CAM:$k:$(cat \"$d/$k\"|xargs|tr \" \" .);done;for f in \"$d\"/*/exynos_devfreq_get_freq \"$d\"/time_in_state /sys/kernel/exynos_pm_qos/cam_throughput;do if test -f \"$f\";then echo OBS=HAS:$f;fi;done","p=/proc/device-tree/exynos_is@14440000/is_dvfs/table0; for k in cam int mif;do echo OBS=F:$k:$(od -An -tx1 \"$p/front_preview_$k\"|tr -d ' ');done;echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .)"]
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

### 센서·DMA·카메라 요청 생명주기 모의 검증

WSL Ubuntu · SHA256 `9e88bff400d2a81482773bbed8812baefe1d47c8e7f58cb5c916f3fa73c78bcc`

```bash
set -eu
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
import stat
def read(p):
 s=str(p)
 if s.endswith('/runtime_status'):return 'suspended' if case=='suspended' else 'active'
 if s.endswith('available_frequencies'):return '690000 680000 670000 660000 650000'
 if s.endswith('governor'):return 'interactive'
 if s.endswith('/dev'):return '10:114'
 if s.endswith('/cur_freq'):return '650000'
 raise AssertionError(s)
def write(fd,b):
 assert fdmap[fd]=='/dev/cam_throughput' and b==struct.pack('=i',670000)
 events.append('request')
 return 3 if case=='short' else 4
def thermal():
 if case=='hot':raise RuntimeError('thermal')
 return 44000
g.update(thermal=thermal,value=read)
for case in ['hot','suspended','wrongdev','short','maximum','pass','leader','vc','wrong','badflag','tail','off','queue','lost','marker','close']:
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
  actual_close=os.close
  def close(fd):
   if fdmap.get(fd)=='/dev/cam_throughput':events.append('release')
   actual_close(fd)
  meta=types.SimpleNamespace(st_mode=stat.S_IFCHR|0o600,st_rdev=os.makedev(10,112 if case=='wrongdev' else 114),st_uid=0)
  with patch.object(Path,'read_bytes',lambda p: struct.pack('>I',690000 if case=='maximum' else 670000)),patch.object(os,'close',close),patch.object(os,'fstat',lambda fd:meta),patch.object(os,'write',write),patch.object(os,'open',op),patch.object(g['fcntl'],'ioctl',ioctl),patch.object(g['select'],'select',poll):
   try:result=fn(a,Mon(),rule,f,slot)
   except (OSError,RuntimeError):assert case not in ('pass','vc','leader','close')
   else:assert case in ('pass','vc','leader','close') and result[0]==counter[0]==struct.unpack_from('<Q',slot)[0]
  assert before==set(os.listdir('/proc/self/fd'))
  if case in ['hot','suspended','maximum']:assert events==[]
  elif case=='wrongdev':assert events==['release']
  elif case=='short':assert events==['request','release']
  else:assert events==['request']+([] if case=='queue' else [1,0])+['leader','vc','release']
  print('OK',case)
for s in ['failed set frequency to CAL','power domain CAM is offed','failed get freq']:assert cam['FAULT'].search('17000040.devfreq_cam: '+s)
PY
```

### 앱 소스 한 개를 임시 메모리로 전송

WSL Ubuntu · SHA256 `03bd47022301ed40458080c06d393ebc1f74e2d6b1d8f2b2d68e6c47922cd13e`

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
assert sha(blob)=='287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9'
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819; test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; mkdir -m 700 /dev/shm/e850-preview-287b3bef; cd /dev/shm/e850-preview-287b3bef; cat > camera; test "$(sha256sum camera|cut -c1-64)" = '+sha(blob)+'; echo READY'
s.run(['sh','-n','-c',cmd],check=True)
if sys.argv[-1]=='send':print(ssh(cmd,blob))
PY
```

### 기존 버전과 기동 로그가 일치할 때만 설치

WSL Ubuntu · SHA256 `3654fdb5bf84075baead2da9a731998d9c1894520907c712cba70d1cb56dab36`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='b64c470aa5e2'
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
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
need(not fail and run('systemctl','is-system-running')=='running','failed unit')
need(P('/run/e850-camera/preview.sock').is_socket() and not P('/run/e850-camera/latest').exists(),'viewer')
need(run('systemctl','is-active',unit)=='active' and run('systemctl','is-enabled',unit)=='enabled','service')
need(os.statvfs('/opt').f_bavail*os.statvfs('/opt').f_frsize>256*1024**2+131072,'free')
p=P('/opt/e850-camera/e850-camera.py')
old=checked(p,'c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae')
q=P('/dev/shm/e850-preview-287b3bef/camera')
need(q.parent.stat().st_uid==1000 and q.parent.stat().st_mode&0o777==0o700,'inbox')
with os.fdopen(os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
 need(stat.S_ISREG(os.fstat(f.fileno()).st_mode),'type')
 new=f.read(65536)
need(sha(new)=='287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9','upgrade')
g={'__name__':'check'}
exec(compile(new,'new','exec'),g)
g['idle']()
a=checked(P('/run/e850-platform-startup.kmsg'),'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be')
need(not P('/run/e850-camera-startup.kmsg').exists(),'second log')
need(p.stat().st_nlink==1 and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'source')
with g['ExitStack']() as stack:
 mon=g['Monitor'](g['descriptor'](stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))
 mon.attach()
 need(mon.last>=1993,'truncated')
 print('HISTORY_OK',mon.last,flush=True)
g['idle']()
put(p.with_name('.before-287b3bef'),old,0o600)
t=p.with_name('.camera-287b3bef')
put(t,new,0o644)
need(P('/run/e850-camera/preview.sock').is_socket() and not P('/run/e850-camera/latest').exists(),'now busy')
g['idle']()
os.replace(t,p)
fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
os.fsync(fd);os.close(fd)
run('systemctl','restart',unit,'e850-camera-icon@e850')
for _ in range(50):
 if P('/run/e850-camera/preview.sock').is_socket():break
 time.sleep(.1)
need(P('/run/e850-camera/preview.sock').is_socket(),'socket')
g['idle']()
need(run('systemctl','is-active','e850-camera-icon@e850')=='active' and run('systemctl','is-active',unit)=='active' and checked(p,sha(new))==new,'installed')
print('READY_NO_CAPTURE',flush=True)
'''
import base64,gzip
raw=stage.encode();compile(raw,"installer","exec")
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
src='/run/e850-vga-'+token+'/install.py'
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",'umask 077; mkdir -m 700 '+str(P(src).parent)]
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

### 설치 상태와 주파수 로그 조회

WSL Ubuntu · SHA256 `ac0eabf5a2918957ac08d3350edfacd5cb72373c650711ceda9d90593789e170`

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
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","journalctl -b -u e850-vga-b64c470aa5e2 -u e850-camera@e850 -o cat --no-pager|grep -E '^HISTORY_OK|^KMSG_RECHECK|^READY_NO_CAPTURE|Error:|^READY|^Traceback|^ +File|^CAM_|^LIVE |^RELEASED'|tail -11|cut -c1-125|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/'","echo OBS=STATUS:$(systemctl is-active e850-camera@e850||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .);echo OBS=CUR:$(cat /sys/class/devfreq/17000040.devfreq_cam/cur_freq);echo OBS=FILE:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=ERR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier)"]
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

### 변경한 앱을 Xfce 아이콘으로 한 번 열고 CAM 요청과 해제 확인

WSL Ubuntu · SHA256 `a88d51ba79cd2fff5e3db11ce300a72045cc23980815f00f533da3d25e1e12c0`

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
cmd="set -eu\ntest \"$(id -u)\" = 1000\ntest \"$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)\" = 31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819\ncd /run/e850-desktop-e850\ntest \"$(stat -c %u:%a .)\" = 1000:700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active --quiet e850-xfce@e850\nsystemctl is-active --quiet e850-camera@e850\ntest -S /run/e850-camera/preview.sock\ntest ! -e /run/e850-camera/latest\n"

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
 with open('camera-qos-287b3bef-'+str(i)+'.log','xb') as log:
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
assert not live(windows())
print('BEFORE',Path('/sys/class/devfreq/17000040.devfreq_cam/cur_freq').read_text().strip(),flush=True)
for i in range(1):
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
  rates=[]
  for _ in range(35):
   r=int(Path('/sys/class/devfreq/17000040.devfreq_cam/cur_freq').read_text())
   rates.append(r)
   time.sleep(.2)
  print('SAMPLES',rates,flush=True)
  again=live({opened} & windows())
  assert len(again)==1 and again[0][1]!=first,'no refresh'
  print('REFRESH',i,first,again[0][1],flush=True)
 finally:
  if opened and live({opened} & windows()):close(opened)
 for _ in range(60):
  time.sleep(.1)
  if ready() and opened not in windows():break
 else:raise RuntimeError('not released')
 data=Path('camera-qos-287b3bef-'+str(i)+'.log').read_bytes().splitlines()
 print('CLOSE_OK',i,[s[:65] for s in data if s.startswith((b'SHOW ',b'CLOSED '))][-2:],flush=True)
 time.sleep(1)
 print('AFTER',Path('/sys/class/devfreq/17000040.devfreq_cam/cur_freq').read_text().strip(),flush=True)
'''
compile(source,'client','exec')
job=cmd+"umask 077; exec python3 -I - run"
s.run(['sh','-n','-c',job],check=True)
r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',job],input=source.encode(),capture_output=True,timeout=55)
print(r.returncode,r.stdout[-750:],r.stderr[-260:])
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-cam-qos-',delete=False) as f:
 f.write(r.stdout+b'\n'+r.stderr)
 print(P(f.name).name,hashlib.sha256(r.stdout+b'\n'+r.stderr).hexdigest())
sys.exit(r.returncode)
PY
```

### 현재 Windows 대기 세션 번호와 로그인 바로가기 확인

WSL Ubuntu · SHA256 `2cad558e143c2868902ae5a02e0539c74ebf8c8513a90c24ff2c22e0b426bf41`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$ws=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
foreach($w in $ws){
 $p=Get-CimInstance Win32_Process -Filter ("ProcessId="+$w.Id)
 $parent=Get-CimInstance Win32_Process -Filter ("ProcessId="+$p.ParentProcessId)
 $auto=($parent.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect")
 $manual=($parent.CommandLine -match "Open-E850\.ps1")
 $links=@(Get-NetTCPConnection -OwningProcess $w.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
 "VNC auto=$auto manual=$manual connected=$links responsive="+$w.Responding
}
$d=Join-Path $env:LOCALAPPDATA E850Remote
$autoPath=Join-Path $d "Open-E850-Auto.ps1"
$startup=Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"
if(!(Test-Path $startup)){throw "Missing shortcut"}
$lnk=(New-Object -ComObject WScript.Shell).CreateShortcut($startup)
"Match="+($lnk.TargetPath -eq (Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe") -and $lnk.Arguments -ceq ("-NoLogo -NoProfile -NonInteractive -File "+[char]34+$autoPath+[char]34+" -AutoConnect"))
"SHA="+(Get-FileHash $autoPath).Hash
"VPN="+(Get-Service Tailscale).Status
$file=Get-ChildItem -LiteralPath $d -Filter "connection-*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1
$stream=[IO.File]::Open($file.FullName,"Open","Read","ReadWrite")
try{$r=[IO.StreamReader]::new($stream);$r.ReadToEnd().Split([char]10)|ForEach-Object{if($_ -match "(session=\d+ desktop=(True|False)|viewer=(closed|disconnected)|stopLine=\d+)"){$Matches[1]}}}finally{$stream.Dispose()}
'
```

### 독립 기동 전 현재 서비스의 직접 직렬 장치 의존성 조회

WSL Ubuntu · SHA256 `fc8af970af7704efc83258dcef799b5e4cfa6d9f643ed013e1bf849c91a1e58f`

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
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","for u in e850-platform e850-wifi e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850; do echo OBS=$u:$(systemctl is-active \"$u\"):$(systemctl show \"$u\" -p Requires -p Requisite -p BindsTo -p After |grep -Eic 'ttyGS|ttyUSB|ttySAC|usb.gadget|udc');done","for p in /usr/local/libexec/e850-wlan-boot.py /opt/e850-ov-4796ad7d/platform/startup.py /opt/e850-camera/e850-camera.py;do test -f \"$p\" || exit 37; echo OBS=$p:$(sha256sum \"$p\"|cut -c1-64):$(grep -iEc 'ttyGS|ttyUSB|ttySAC|class/udc|USB_STATE|ACM gadget' \"$p\");done;echo OBS=CAM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)"]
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

### Windows PowerShell 5.1 본문 구문 검사와 세션 수명 대역

WSL Ubuntu · SHA256 `e3eea1f70a1b5281a9a8005f87e6d17aed650b208c1817c889618b077cb23915`

```bash
set -eu
src=$(wslpath -w "$PWD/tools/desktop/Open-E850.ps1")
powershell.exe -NoProfile -NonInteractive -Command "\$source='$src';"'$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$viewer=Join-Path $d vncviewer.exe
$sha="146c1d5af6a101b16e98e47aeb8843997663ae6f21024cca9160c7e58bea3b5f"
if((Get-FileHash $source).Hash -ne $sha){throw "new launcher"}
$t=$null;$err=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$t,[ref]$err)
if($err.Count){throw "parse"}
foreach($fn in $tree.FindAll({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 if($fn.Name -in "Wait-E850DesktopStart","Assert-E850PrivateFolder","Get-E850Peer","Get-E850Listener","Test-E850SshReady"){. ([ScriptBlock]::Create($fn.Extent.Text))}
}
Assert-E850PrivateFolder
function Get-E850Listener {return $script:cases[$script:i][0]}
function Test-E850SshReady {return $script:cases[$script:i][1]}
function Start-Sleep {param($Seconds) $script:i++; if($script:i -ge $script:cases.Count){throw "unexpected wait"}}
foreach($case in "fresh","existing","closed","offline"){
 $script:i=0
 if($case -eq "fresh"){$script:cases=@(@(0,1),@(0,1));$n=0}
 else{$script:cases=@(@([int]($case -eq "existing"),1),@(0,1),@(0,0),@(0,0),@(0,0),@(0,1));$n=5}
 if($case -eq "offline"){$script:cases=@(@(0,0),@(0,1));$n=1}
 Wait-E850DesktopStart -AfterClose:($case -eq "closed")
 if($script:i -ne $n){throw $case}
}
"CHECK_4_OK"
$loop=$tree.FindAll({param($n) $n -is [Management.Automation.Language.ForStatementAst] -and $n.Extent.Text.StartsWith("for (`$session=0;")},$true)
if($loop.Count -ne 1){throw "loop count"}
$block=[ScriptBlock]::Create($loop[0].Extent.Text)
function Wait-E850Peer {}
function Wait-E850DesktopStart {param([switch]$AfterClose) if($AfterClose){$script:closed++}}
function Write-E850State {param([string]$event)}
function Invoke-E850View {
 $script:seen+=[string]$session
 $i=$script:seen.Length-1
 if($i -ge $script:events.Length){throw "overflow"}
 if($script:events[$i] -eq "E"){throw "auth failure"}
 $script:stableDesktop=$script:events[$i] -eq "S"
 return $script:events[$i] -ne "C"
}
foreach($trial in @("FFF:012","SFFSFFF:0012012","FCFFF:01012","FE:01","MFSS:012")){
 $AutoConnect=!$trial.StartsWith("M")
 $script:events=$trial.Split(":")[0].TrimStart("M")
 $script:seen="";$script:closed=0
 try{& $block; if($trial.Contains("E")){throw "missed auth"}}
 catch{if($_.Exception.Message -ne "auth failure" -or !$trial.Contains("E")){throw}}
 if($script:seen -ne $trial.Split(":")[1] -or $script:closed -ne [int]$trial.Contains("C")){throw $trial}
}
"LOOP_5_OK"
$branch=$tree.FindAll({param($n) $n -is [Management.Automation.Language.IfStatementAst] -and $n.Extent.Text.StartsWith("if (`$AutoConnect -and `$established -and !`$script:stableDesktop")},$true)
if($branch.Count -ne 1){throw "branch count"}
$check=[ScriptBlock]::Create($branch[0].Extent.Text)
function Test-E850Desktop {return $script:valid}
foreach($case in "early","unstable","missing","gone","valid"){
 $AutoConnect=$true;$established=$case -ne "missing"
 $script:stableDesktop=$false;$script:valid=$case -ne "unstable"
 $tunnel=[pscustomobject]@{HasExited=($case -eq "gone")}
 $sinceReady=[Diagnostics.Stopwatch]::StartNew()
 if($case -ne "early"){
  $sinceReady=[pscustomobject]@{Elapsed=[timespan]::FromSeconds(60)}
  $sinceReady|Add-Member -MemberType ScriptMethod -Name Restart -Value {$this.Elapsed=[timespan]::Zero}
 }
 & $check
 if($script:stableDesktop -ne ($case -eq "valid")){throw $case}
 if($case -eq "unstable" -and $sinceReady.Elapsed.TotalSeconds -ne 0){throw "restart"}
}
"STABLE_5_OK"
'
```

### 자동 실행 파일 원본 보존과 교체

WSL Ubuntu · SHA256 `8c449159c19e505c6bc7da90cb05038f93241cb4e3c94fd8e6bf58be1b968cb0`

```bash
set -eu
src=$(wslpath -w "$PWD/tools/desktop/Open-E850.ps1")
powershell.exe -NoProfile -NonInteractive -Command "\$source='$src';"'$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$viewer=Join-Path $d vncviewer.exe
$sha="146c1d5af6a101b16e98e47aeb8843997663ae6f21024cca9160c7e58bea3b5f"
if((Get-FileHash $source).Hash -ne $sha){throw "new launcher"}
$t=$null;$err=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$t,[ref]$err)
if($err.Count){throw "parse"}
foreach($fn in $tree.FindAll({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 if($fn.Name -in "Wait-E850DesktopStart","Assert-E850PrivateFolder","Get-E850Peer","Get-E850Listener","Test-E850SshReady"){. ([ScriptBlock]::Create($fn.Extent.Text))}
}
Assert-E850PrivateFolder
$dst=Join-Path $d "Open-E850-Auto.ps1"
$old="bb2c6f031577b73ab107de6023c7913ba9e093a3852408da915ea4e100d79bac"
$tmp=Join-Path $d ".launcher-146c1d5a.tmp"
$bak=Join-Path $d ".before-146c1d5a.ps1"
if((Get-FileHash $dst).Hash -ne $old -or (Test-Path $tmp) -or (Test-Path $bak) -or ((Get-Item $dst).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "state"}
$link=Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"
if(!(Test-Path $link)){throw "link"}
$shortcut=(New-Object -ComObject WScript.Shell).CreateShortcut($link)
if($shortcut.Arguments -cne ("-NoLogo -NoProfile -NonInteractive -File "+[char]34+$dst+[char]34+" -AutoConnect")){throw "arguments"}
[IO.File]::Copy($source,$tmp,$false)
if((Get-FileHash $tmp).Hash -ne $sha -or (Get-FileHash $dst).Hash -ne $old){throw "copy"}
[IO.File]::Replace($tmp,$dst,$bak)
if((Get-FileHash $dst).Hash -ne $sha -or (Get-FileHash $bak).Hash -ne $old){throw "installed"}
"INSTALL_OK"
'
```

## 실측과 복구 기준

보드의 e850-camera.py는 287b3bef…이고 이전 c4ca9b9c…는 같은 디렉터리의 .before-287b3bef에 남겨 두었다. 전면 단일 프리뷰의 CAM만 요청한다. 기존 보호·전원 관리 및 INT/MIF 정책을 유지한다. 노드를 열고 큐를 준비한 뒤 요청하고 센서와 스트림 정지 후 노드를 닫기 전에 해제한다. 예외가 나면 ExitStack도 같은 파일 기술자를 닫는다. 실패 시 재촬영하지 말고 서비스 로그·PM·TMU·cur_freq·수신 종료를 확인한다. 원복은 새 연결이 없고 센서 및 전원이 대기 중일 때 두 파일 해시를 대조한 뒤 백업 내용의 별도 사본으로 원자 교체하고 서비스와 아이콘의 준비 상태를 검사한다.

실제 기본 기동 31208d08…에서 대기 650000, 프리뷰 35개 표본 모두 670000, 종료 후 650000 kHz다. 수신 137장, 버퍼 게시 134장, 변환 133장, 표시 132회다. 단일 최신 프레임을 공유하므로 각 단계의 수는 달라질 수 있다. 7.255초 유한 시험이며 장기 안정성이나 실측 전압 자료가 아니다. 화면의 색은 소프트웨어 변환 결과다.

Windows 실행 파일은 %LOCALAPPDATA% 아래 E850Remote/Open-E850-Auto.ps1이다. 교체 전 파일은 .before-146c1d5a.ps1로 보존했다. 현재 열린 프로그램의 메모리에는 교체 전 코드가 남는다. 이 창이 열린 채로 시작 프로그램을 중복 실행하지 않는다. 다음 현장 시험에서 정상 종료를 확인하고 기존 자동 프로그램이 3회 제한으로 종료됐으면 잠금·터널·뷰어 부재를 확인한 뒤 갱신한 대기를 한 번만 시작한다. 새 로그인에서 시작 프로그램 바로가기가 자동으로 최신 파일을 실행하는지도 별도로 확인한다. 수동 실행용 Open-E850.ps1의 PC 설치본은 바꾸지 않았다.

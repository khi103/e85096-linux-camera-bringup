# E850 공통 실험 중단값 변경

2026-12-16 사용자 지정. 프리뷰를 포함한 전체 동작에서 각 온도가 76000 m°C 미만일 때만 진행한다. 86°C는 적용하지 않았다. TMU·커널 trip·DVFS·냉각 장치 설정은 쓰지 않는다. 76°C는 실험의 중단값이다. 센서 오류, 에뮬레이션, CSI 오류 및 저장장치·전원 이상은 별도로 처리한다. [Linux thermal sysfs](https://docs.kernel.org/6.9/driver-api/thermal/sysfs-api.html)의 active와 hot은 역할이 다르다. 실제 측정에서 LITTLE0·LITTLE1·G3D 순으로 43/43/42°C, 모두 enabled와 step_wise, active 20/76/81/86/91/96/101°C, hot 115°C, 연결된 cdev 8개씩이었다. 두 CPU 정책은 schedutil이었다. 단계별 실효 성능과 허용 최대 온도를 이 값만으로 판단하지 않는다.

아래 실험은 변경 전 01995d6의 소스와 실제 기동 사본이 입력이다. 원래 44°C 대기 및 55°C 중단은 실험용 값이었다. 검색 작업의 임시 51°C 조건도 이후 사용하지 않는다. 기존 복구본과 예전 실험은 그대로 보존한다.

### 현재 trip과 GUI 환경

WSL Ubuntu · SHA256 `db3878cdfa82b98cb442861f5531850039c527dc88e708debff4fde057e4eaa6`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
scan=cmd.split('u=$(id -un)')[0]+r'''
for d in /sys/class/thermal/thermal_zone*;do
 cd "$d";echo "$(cat type) $(cat temp) $(cat mode) $(cat policy)"
 for t in trip_point_*_temp;do test -e "$t" || continue;echo "$t $(cat "$t") $(cat "${t%_temp}_type") $(cat "${t%_temp}_hyst")";done
 ls -d cdev[0-9] 2>/dev/null|wc -l
done
for d in /sys/devices/system/cpu/cpufreq/policy*;do echo "$(cat "$d/scaling_governor") $(cat "$d/scaling_cur_freq")";done
cat /sys/fs/ext4/mmcblk0p24/errors_count
python3 -I -c "import numpy,tkinter; print(numpy.__version__,tkinter.TkVersion)"
df -h /run /dev/shm
'''
subprocess.run(['sh','-n'],input=scan,text=True,check=True)
r=subprocess.run(ssh(scan),capture_output=True,timeout=20)
print(r.returncode,r.stdout.decode()[:1600],r.stderr[:95])
PY
```

### 설치 대상과 실행 파일 조회

WSL Ubuntu · SHA256 `3bd4ca3467e8e1f2dd858abc46dccf791de432296120197b5228beea5c0648f3`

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
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["for u in e850-platform e850-wifi e850-hdmi-init e850-xfce@e850;do systemctl show \"$u\" -p ExecStart --value|grep -oE '/(opt|usr/local|run)/[-A-Za-z0-9_/\\.]+\\.py'|sed 's/^/OBS=UNIT:/'; done;echo OBS=PRINT:$(cat /sys/module/printk/parameters/ignore_loglevel):$(cat /proc/sys/kernel/printk|xargs|tr ' ' .)","find /opt /usr/local /run/e850-isp-service-30854ca3aada -xdev -type f -name '*.py' -size -600k -exec grep -El '(5[15]|44)_?000([^0-9]|$)' {} +|head -25|while read f; do echo OBS=P:$f:$(sha256sum \"$f\"|cut -c1-64);done"]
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

### 기존 원본으로 변경 전후 파일 재구성

WSL Ubuntu · SHA256 `3eb4cca40baa1d5f58da353874e74564210d885dca549ca21328ca81003d434d`

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,runpy,subprocess,tempfile
sha=lambda b:hashlib.sha256(b).hexdigest()
w=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')['tmu_worker']()
def patch(b,p):
 with tempfile.TemporaryDirectory() as d:
  f=Path(d)/'x'
  f.write_bytes(b)
  subprocess.run(['patch','--batch','--fuzz=0','--silent',str(f)],input=Path(p).read_bytes(),check=True)
  return f.read_bytes()
for f in ['verified-storage-progress','thermal-evidence','phy-margin']:
 w=patch(w,'tools/functional-acceptance/wlan-boot/'+f+'.patch')
base=Path.home()/'.local/share/e850-evidence/e850-isp-current-73jfogef'
p=(base/'startup.py').read_bytes()
h=(base/'hdmi.py').read_bytes()
v=patch(h,'tools/boot-stabilization/isp-hdmi-profile.patch')
k=Path('tools/platform/e850-debug-kinfo.py').read_bytes()
def change(b):
 return b.replace(b'<55000',b'<76000').replace(b'< 55000',b'< 76000').replace(b'<=44000',b'<76000').replace(b'<= 44000',b'< 76000').replace(sha(p).encode(),sha(p.replace(b'<55000',b'<76000')).encode())
d=Path(tempfile.mkdtemp(prefix='e850-temp-'))
print(d)
for name,b in zip('phvwk',[p,h,v,w,k]):
 z=change(b)
 compile(z,name,'exec')
 (d/name).write_bytes(b)
 (d/(name+'2')).write_bytes(z)
 print(name,len(b),sha(b),len(z),sha(z))
PY
```

### 경계 모의 시험

WSL Ubuntu · SHA256 `0b3536f794185f35a6f066ed362ebfaeff9b5ccb2b5bdf0538380f5282b8863f`

```bash
python3 -I - <<'PY'
from pathlib import Path
import ast,io,contextlib
d=Path('/tmp/e850-temp-dnr86irx')
class Zone:
 def __init__(self,n):self.n=n
 def __truediv__(self,k):return self.n,k
 def glob(self,x):return zones
def require(ok,msg):
 if not ok:raise RuntimeError(msg)
for a in 'phvw':
 fn='temperature' if a=='w' else 'temps'
 for suffix,limit in [('',55000),('2',76000)]:
  code=(d/(a+suffix)).read_text()
  tree=ast.parse(code)
  node=next(x for x in tree.body if getattr(x,'name',None)==fn)
  names={'G3D','LITTLE0','LITTLE1'}
  g={'P':Zone,'Path':Zone,'read':lambda p:{'type':p[0],'mode':mode,'temp':str(temp)}[p[1]],'ZONES':names,'need':require,'require':require,'sys':__import__('sys')}
  exec(compile(ast.Module(body=[node],type_ignores=[]),a,'exec'),g)
  for temp,mode,count in [(t,'enabled',3) for t in (4999,10000,44001,51000,54999,55000,58000,75999,76000,86000)]+[(42000,'disabled',3),(42000,'enabled',2)]:
   zones=[Zone(n) for n in sorted(names)[:count]]
   ok=mode=='enabled' and count==3 and 5000<=temp<limit and temp!=10000
   with contextlib.redirect_stderr(io.StringIO()):
    try:g[fn]()
    except RuntimeError:assert not ok
    else:assert ok
 print(a,'24 cases')
PY
```

### 6개 파일 원본 확인과 백업 및 교체

WSL Ubuntu · SHA256 `0e9bc9144de93f72a1575d45d431b818f1a2fac322657a5354cb7939273c8df3`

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
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import base64,gzip,shlex,runpy,tempfile
d=Path('/tmp/e850-temp-dnr86irx')
ids={name:[hashlib.sha256((d/f).read_bytes()).hexdigest() for f in (name,name+'2')] for name in 'phvwk'}
paths=[('/opt/e850-platform/startup.py','p'),('/opt/e850-isp-4225e64c/startup.py','p'),('/opt/e850-hdmi-init/startup.py','h'),('/run/e850-isp-service-30854ca3aada/hdmi.py','v'),('/usr/local/libexec/e850-wlan-boot.py','w'),('/usr/local/libexec/e850-debug-kinfo.py','k')]
code=f'paths={paths!r}\nids={ids!r}\nboot={boot!r}\ntoken={token!r}\n'+r'''
import os,sys,stat,shutil,hashlib,re,runpy
from pathlib import Path as P
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def read(p):return P(p).read_text().strip()
def change(b):
 a,z=ids['p']
 return b.replace(b'<55000',b'<76000').replace(b'< 55000',b'< 76000').replace(b'<=44000',b'<76000').replace(b'<= 44000',b'< 76000').replace(a.encode(),z.encode())
def sync(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
def put(p,b,mode):
 with p.open('xb') as f:
  need(f.write(b)==len(b),'short write')
  os.fchmod(f.fileno(),mode);f.flush();os.fsync(f.fileno())
 need(sha(p.read_bytes())==sha(b),'readback')
def guard():
 need(os.getuid()==0 and sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'boot')
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 need(read('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status')=='suspended','camera')
 need(shutil.disk_usage('/opt').free>128*1024**2,'free')
def stage():
 os.umask(0o077)
 backup=P('/opt/e850-thermal-before-'+token)
 data=[]
 for i,(name,k) in enumerate(paths):
  p=P(name);st=p.lstat()
  need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022 and stat.S_ISREG(st.st_mode),'owner '+k)
  b=p.read_bytes();z=change(b)
  need([sha(b),sha(z)]==ids[k],'identity '+k)
  compile(z,name,'exec')
  data.append((p,k,stat.S_IMODE(st.st_mode),b,z))
 guard()
 hd={}
 exec(data[3][3].split(b'rc=1;mon=None\ntry:')[0],hd)
 hd['BOOT']=read('/proc/sys/kernel/random/boot_id')
 hd['state']();hd['check_env']()
 for name in ['/etc/systemd/system','/usr/local/libexec','/usr/local/bin']:
  for p in P(name).rglob('*'):
   if p.is_symlink() or not p.is_file() or p.stat().st_size>1000000 or p.suffix not in ('.py','.conf','.service','.sh',''):continue
   if any(str(p)==n for n,_ in paths):continue
   if any(a.encode() in p.read_bytes() for a,_ in ids.values()):raise RuntimeError('binding '+p.name)
 backup.mkdir(mode=0o700)
 for i,(p,k,mode,b,z) in enumerate(data):put(backup/str(i),b,mode)
 sync(backup);sync(backup.parent)
 changed=[]
 try:
  for i,(p,k,mode,b,z) in enumerate(data):
   guard()
   need(p.read_bytes()==b,'concurrent')
   tmp=p.with_name('.limit-'+token)
   put(tmp,z,mode)
   os.replace(tmp,p);changed.append(i);sync(p.parent)
   need(p.read_bytes()==z,'installed')
  for i in [0,1]:
   ops=runpy.run_path(str(data[i][0]))
   ops['state'](False)
   print('OBS=TMU:'+str(max(ops['temps']().values())))
  hd={}
  exec(data[3][0].read_bytes().split(b'rc=1;mon=None\ntry:')[0],hd)
  hd['BOOT']=read('/proc/sys/kernel/random/boot_id')
  hd['state']();hd['check_env']()
  w=runpy.run_path(str(data[4][0]))
  w['temperature']()
  guard()
 except BaseException:
  for i in reversed(changed):
   p,k,mode,b,z=data[i]
   need(p.read_bytes()==z and (backup/str(i)).read_bytes()==b,'rollback differs')
   tmp=p.with_name('.restore-'+token)
   put(tmp,b,mode);os.replace(tmp,p);sync(p.parent)
  print('OBS=ROLLED_BACK');raise
 print('OBS=LIMIT76:6')
if __name__=='__main__':
 try:stage()
 except Exception as e:
  print('OBS=STOP:'+type(e).__name__+':'+re.sub('[^a-zA-Z0-9_.:/-]','_',str(e)[:80]));sys.exit(1)
'''
compile(code,'stage','exec')
# Keep the administrator payload independent of the incoming user directory.
stage='/run/e850-therm-'+token
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
extra=[f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && python3 -I {stage}/apply')
print('ROOT_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
g={'__name__':'dry'}
exec(code,g)
for a in ids:
 assert g['change']((d/a).read_bytes())==(d/(a+'2')).read_bytes()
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

## 보드 반영

17:58 KST. 변경 전 e850-platform-obs-a393c56e130b.json 20c8f2aabdc62ee4a9616da4caeb9cf7626a10753eab76878fcae65d38c8bf41, 변경 후 e850-platform-obs-9254b6d71b3a.json 3a4d2c6c68758fb29427e44806d55195766bef9f2e64f101fe748482978f40ae. 관리자 코드 113099be780df93a318d06e43f7354b15c335a59e0cda64e7d0891c22a7507ef. WSL 비공개, Library 미연결. 세 센서를 읽는 4개 판정 함수 변경 전후 96건 모의 시험. 실제 9/9 명령 RC 0, LIMIT76:6, 기본·시험 기동의 온도 최고 47/48°C. 원본은 /opt/e850-thermal-before-9254b6d71b3a/0~5에 paths 순서대로 보존했다. 복구 시 같은 부팅과 해당 파일 해시를 확인하고 서로 참조하는 구성 파일을 한 세트로 복원한다. /run의 시험 HDMI는 같은 시험 부팅에서만 유효하다.

[공통 변경 함수](../../tools/platform/e850-thermal-policy.py) 7b1cc45b8b7ea04f1d7ecc69cbfb7620fb435f2bc5b1319bbad34e1c14277efb의 migrate(name, data)는 기존 서비스 최종 조립 후에만 적용한다. 기본·시험 플랫폼은 같은 바이트다. 나머지는 HDMI 기본·시험, Wi-Fi, debug-kinfo다. 입력 5종에 대한 출력 일치, 이미 변경한 입력, 변조 거부를 각각 확인했다. 기존 아카이브 해시를 바꾸지 않는다. 과거 실험 전용 프로그램은 새 기준으로 수정하지 않고 재실행 대상에서 제외한다. 시스템 서비스를 다시 시작하거나 재부팅하지 않았다. 실제 다음 부팅, 76°C까지 의도적으로 가열하는 시험은 수행하지 않았다.

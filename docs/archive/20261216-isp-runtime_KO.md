# OV5647 하드웨어 ISP의 DDK와 RTA 배치

기준 01995d6. [공식 원본의 취득·버전·라이선스](20261215-isp-source_KO.md)와 [3AA 입력](20261216-isp-input_KO.md), [전원 요청 전 검사](20261216-isp-ready_KO.md)를 연결한다. 아래는 기존 부팅에 한정한 실행 이력이다. 저장 부팅 구성에는 전원 요청 전 검사가 없어 세 번째 입력이 준비되기 전에는 공용 펌웨어 경로를 사용하지 않는다. /opt/e850-isp-fw-85a9df0은 관리자가 보관하는 별도 디렉터리다. 모듈은 여기서 파일을 자동으로 읽지 않는다. 설치 중 오류가 나면 기존 경로를 덮어쓰거나 부분 구성을 사용하지 않는다. 복구 시 이 경로를 선택하지 않는다.

WSL 호스트의 공식 Git 객체 두 개를 확인하고 전용 SSH로 Debian의 /dev/shm에 전달한다. 이전 [분리 배치](20261216-isp-stage_KO.md)의 파일 읽기·쓰기 함수를 이용하고 COM12로 승인된 관리자 세션에서만 두 파일의 크기와 SHA256을 다시 확인한다. 원본 스크립트는 GitHub에 기록하되 펌웨어·개인 자료는 기록하지 않는다. dry 분기는 PowerShell 장치 확인을 제외하고 세 번째 줄부터 pair live를 pair dry로 바꾼다. 대상 Linux 관리 코드 SHA256은 실행별 임시 경로에 따라 달라진다.

### 공식 두 입력의 분리 설치

WSL Ubuntu · SHA256 `66d1ba2225b2ef5e6977522d88b4b861c795839cb2cd9aec8d43ae6bcb57f85b`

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
version='b15a82a94da414496f2ff2d283e368f9d4c008bd'
repo='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
fw={'is_lib.bin':(5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'),
    'is_rta.bin':(2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137')}
src={k:subprocess.check_output(['git','-C',repo,'show',version+':firmware/camera/'+k],timeout=15) for k in fw}
for k,v in src.items():assert (len(v),hashlib.sha256(v).hexdigest())==fw[k] and b'85a9df0' in v[-572:-528]
tmp='/dev/shm/e850-isp-'+token
dst='/opt/e850-isp-fw-85a9df0'
doc=Path('docs/archive/20261216-isp-stage_KO.md').read_text().split('### 입력 대기와 실제 원본 링크 수 반영')[1]
head=doc.split("blob=r'''")[1].split("dst=P(")[0]
write='def write('+doc.split('def write(')[1].split('def main():')[0]
code=head+write+f'tmp=P({tmp!r})\ndst=P({dst!r})\nfiles={fw!r}\n'+r'''
def take():
 need(tmp.resolve(strict=True)==tmp and tmp.stat().st_uid==1000 and tmp.stat().st_mode&0o777==0o700,'source')
 fd=os.open(tmp,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
 try:
  os.fchdir(fd)
  return {k:checked(P(k),h,n) for k,(n,h) in files.items()}
 finally:os.close(fd)
def install(inputs):
 need(not os.path.lexists(dst),'destination')
 dst.mkdir(mode=0o700)
 for k,v in inputs.items():write(k,v)
 syncdir(dst);syncdir(dst.parent)
 need(set(p.name for p in dst.iterdir())==set(files),'unexpected file')
 for k,(n,h) in files.items():
  f=dst/k
  owned(f)
  need(stat.S_IMODE(f.stat().st_mode)==0o600,'mode')
  print('OBS=READBACK:'+k+':'+sha(checked(f,h,n)))
def gate():
 base=P('/opt/e850-isp-4225e64c')
 for p in (base.parent,base,base/'startup.py',base/'startup-plan.json'):owned(p)
 checked(base/'startup.py','f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee',10478)
 checked(base/'startup-plan.json','02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b',28155)
 ops=runpy.run_path(str(base/'startup.py'))
 ops['state'](False)
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(shutil.disk_usage(dst.parent).free>128*1024**2 and dst.parent.stat().st_dev==P('/').stat().st_dev,'space')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 for dev in ('14430000.exynos_is','14410000.is_sensor1'):
  need(read('/sys/bus/platform/devices/'+dev+'/power/runtime_status')=='suspended','camera')
 need(not read('/sys/module/firmware_class/parameters/path'),'custom path')
 for u in ('e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
  need(s.call(['systemctl','is-active','-q',u])==0,'service')
 print('OBS=MAX_MC:'+str(max(ops['temps']().values())))
if __name__=='__main__':
 try:
  gate();inputs=take();gate();install(inputs);gate();print('OBS=ISP_FW_HELD')
 except Exception as e:
  print('OBS=HALT:'+type(e).__name__+':'+str(e)[:44].replace(' ','_'));sys.exit(1)
'''
compile(code,'stage','exec')
# Keep the administrator payload independent of the incoming user directory.
stage='/run/e850-isp-pair-'+token
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
extra=[f'test ! -e {dst} && test ! -L {dst} && mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && python3 -I {stage}/apply')
cmd='set -eu; test "$(id -u)" = 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -c1-64)" = '+boot+'; '+r'''
test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs
test "$(df -Pk /dev/shm|awk 'END{print $4}')" -gt 65536
test "$(cat /sys/class/net/wlan0/carrier)" = 1
test "$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status)" = suspended
umask 077
mkdir -m 700 '''+tmp+'''
cd '''+tmp+'''
set -C
head -c 5581712 >is_lib.bin
cat >is_rta.bin
sha256sum is_lib.bin is_rta.bin
'''
subprocess.run(['sh','-n'],input=cmd,text=True,check=True)
payload=b''.join(src.values())
expected=''.join(h+'  '+k+'\n' for k,(n,h) in fw.items()).encode()
print('ROOT_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
if sys.argv[2]=='dry':
 with tempfile.TemporaryDirectory() as d:
  c='set -eu; umask 077; set -C\n'+cmd.split('set -C\n')[1]
  assert subprocess.check_output(['sh','-c',c],input=payload,cwd=d)==expected
  g={'__name__':'test'}
  exec(code,g)
  for k,(n,h) in fw.items():
   f=Path(d)/k
   assert g['checked'](f,h,n)==src[k]
   for x,y in [(n-1,h),(n,'0'*64)]:
    try:g['checked'](f,y,x)
    except RuntimeError:continue
    raise AssertionError
  print('pipe+2 positives+4 negatives')
else:
 m2=runpy.run_path('tools/desktop/install-remote.py')
 cfg=m2['windows'](type('Win',(),{'POWERSHELL':'powershell.exe'}),r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
 r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],input=payload,capture_output=True,timeout=130)
 print('SSH',r.returncode,r.stdout[:185],len(r.stderr),flush=True)
 assert not r.returncode and not r.stderr and r.stdout==expected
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

### 전송한 입력을 재사용해 설치 재개

WSL Ubuntu · SHA256 `175b56eb5ea8a72a84d006184697f229de0ba55a680e48cf2a2258c10caadf8c`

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
version='b15a82a94da414496f2ff2d283e368f9d4c008bd'
repo='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
fw={'is_lib.bin':(5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'),
    'is_rta.bin':(2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137')}
src={k:subprocess.check_output(['git','-C',repo,'show',version+':firmware/camera/'+k],timeout=15) for k in fw}
for k,v in src.items():assert (len(v),hashlib.sha256(v).hexdigest())==fw[k] and b'85a9df0' in v[-572:-528]
tmp='/dev/shm/e850-isp-e918b2ed2451'
dst='/opt/e850-isp-fw-85a9df0'
doc=Path('docs/archive/20261216-isp-stage_KO.md').read_text().split('### 입력 대기와 실제 원본 링크 수 반영')[1]
head=doc.split("blob=r'''")[1].split("dst=P(")[0]
write='def write('+doc.split('def write(')[1].split('def main():')[0]
code=head+write+f'tmp=P({tmp!r})\ndst=P({dst!r})\nfiles={fw!r}\n'+r'''
def take():
 need(tmp.resolve(strict=True)==tmp and tmp.stat().st_uid==1000 and tmp.stat().st_mode&0o777==0o700,'source')
 fd=os.open(tmp,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
 try:
  os.fchdir(fd)
  return {k:checked(P(k),h,n) for k,(n,h) in files.items()}
 finally:os.close(fd)
def install(inputs):
 need(not os.path.lexists(dst),'destination')
 dst.mkdir(mode=0o700)
 for k,v in inputs.items():write(k,v)
 syncdir(dst);syncdir(dst.parent)
 need(set(p.name for p in dst.iterdir())==set(files),'unexpected file')
 for k,(n,h) in files.items():
  f=dst/k
  owned(f)
  need(stat.S_IMODE(f.stat().st_mode)==0o600,'mode')
  print('OBS=READBACK:'+k+':'+sha(checked(f,h,n)))
def gate():
 base=P('/opt/e850-isp-4225e64c')
 for p in (base.parent,base,base/'startup.py',base/'startup-plan.json'):owned(p)
 checked(base/'startup.py','f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee',10478)
 checked(base/'startup-plan.json','02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b',28155)
 ops=runpy.run_path(str(base/'startup.py'))
 ops['state'](False)
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(shutil.disk_usage(dst.parent).free>128*1024**2 and dst.parent.stat().st_dev==P('/').stat().st_dev,'space')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 for dev in ('14430000.exynos_is','14410000.is_sensor1'):
  need(read('/sys/bus/platform/devices/'+dev+'/power/runtime_status')=='suspended','camera')
 need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware' and dst.parent.resolve()!=P('/lib/firmware').resolve(),'firmware path')
 for u in ('e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
  need(s.call(['systemctl','is-active','-q',u])==0,'service')
 print('OBS=MAX_MC:'+str(max(ops['temps']().values())))
if __name__=='__main__':
 try:
  gate();inputs=take();gate();install(inputs);gate();print('OBS=ISP_FW_HELD')
 except Exception as e:
  print('OBS=HALT:'+type(e).__name__+':'+str(e)[:44].replace(' ','_'));sys.exit(1)
'''
compile(code,'stage','exec')
# Keep the administrator payload independent of the incoming user directory.
stage='/run/e850-isp-pair-'+token
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
extra=[f'test ! -e {dst} && test ! -L {dst} && mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && python3 -I {stage}/apply')
print('ROOT_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
if sys.argv[2]=='dry':
 g={'__name__':'test'}
 exec(code,g)
 plan=json.loads((Path.home()/'.local/share/e850-evidence/e850-isp-current-73jfogef/startup-plan.json').read_text())
 assert 'firmware_class.path=/lib/firmware' in plan['bootargs'].split()
 log=json.loads((Path.home()/'.local/share/e850-evidence/e850-platform-obs-e918b2ed2451.json').read_text())
 assert 'HALT:RuntimeError:custom_path' in log['details']
 expr=next(x.strip() for x in code.splitlines() if "need(read('/sys/module/firmware_class" in x)
 for path,ok in [('/lib/firmware',True),('',False),('/opt',False),('/lib/firmwareX',False),(str(g['dst']),False)]:
  g['read']=lambda p:path
  try:exec(expr,g)
  except RuntimeError:assert not ok
  else:assert ok
 print('firmware path +1 -4')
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

## 학생 보드 설치 결과

17:42 KST. 동일 부팅에서 SSH로 전송한 /dev/shm/e850-isp-e918b2ed2451의 두 파일을 재사용했다. 관리자 코드 SHA256 794b079a67e5f11888c85353b12f05a2447ae1857fb3dd8bd85c307e5e5cc85c, ACM 7개 명령 모두 RC 0. root:root 0700 디렉터리와 0600 파일 두 개를 새로 만들고 각 파일과 디렉터리를 fsync한 뒤 길이·해시를 대조했다. 세 시점의 최고 온도는 각각 45°C였다. ext4 오류 0, USB configured와 WLAN 반송파, 원격 서비스, 카메라 코어·센서 suspended가 유지됐다. /lib/firmware, 부팅 구성, 전원 상태 불변.

```text
READBACK:is_lib.bin:86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968
READBACK:is_rta.bin:7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137
ISP_FW_HELD
```

WSL 개인 보관소에 관리자 응답 e850-platform-obs-0caacb5c76f4.json을 보존했다. SHA256 b9b236fe3438c444ddc7ba884a2c5f1b859781fc0821d6fa81148989fa9d91c3. Library 미연결. 실제 커널 로드·튜닝 적용·출력·카메라 DVFS는 미검증이다.

### 공식 라이브러리의 관련 진단 문자열 개수

WSL Ubuntu · SHA256 `fa47e0fcfaff298a6071d71a78394beaf9978d71169033c71451539c13a8a59a`

```bash
set -eu
cd /tmp/e850-reference-3vsi871c/device_samsung_erd850
for f in is_lib is_rta; do
 git show b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/$f.bin |strings -n 5 |awk '/OV5647|ov5647/{n++} /Setfile Read : NOT COMPLETE/{a++} /LSI master AWB calibration data are read from setfile/{b++} /Load LSC data from setfile/{c++} /invalid sensor ID/{d++} END {print n+0,a+0,b+0,c+0,d+0}'
done
```

### 3AA 버전 조회 수정본 증분 빌드

WSL Ubuntu · SHA256 `d6f5480bd427365ca788918671c0f22d90cfc5a4a510fa7d9ad196228e078524`

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-version-ready.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-isp-version-XXXXXXXX)
echo "$work"
echo "ad492d1fc78e91f0141dd3737ad8e5cd1b523338ee64c17e52372b79fb60087a  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-isp-front-i16d0uQH/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "31d515808b6999d72b9772c3988d9395eb4faeaeb42acb4d5e424f71badbdd53  $old/is-device-ischain.c" | sha256sum -c -
 echo "cdd3cfac0a720fda4b147f18b2fc2b8029762024b7869505c702bcb78dbc7b02  $old/is-video-3aa.c" |sha256sum -c -
 cp -a "/tmp/e850-isp-front-i16d0uQH/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/is-device-ischain.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 echo "c384929099540d24a8f3257dee95e026701e4110de6cf27f5630f63f017696e1  $new/is-device-ischain.c"|sha256sum -c -
 echo "d1b4dd638701b655dbf19f00415b05691d106a7a100b6bc2f29e0048fed21921  $new/is-video-3aa.c"|sha256sum -c -
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-device-ischain.o|is-video-3aa.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-device-ischain.o' "$root/build.log"
 grep -Fq '/is-video-3aa.o' "$root/build.log"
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
 strings "$root/fimc-is.ko" | grep -F 'invalid OV5647 front profile' > "$root/ov-dt.txt"
 test -s "$root/ov-dt.txt"
 echo "$profile ABI PASS"
done
```

### 기존 경고 비교와 의존성 차이 발견

WSL Ubuntu · SHA256 `1aa96123d8832be16393611b47c71a55906b778f9f7e16d878c75a43d02f4ded`

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-version-ready.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=/tmp/e850-isp-version-PrazGepB
echo "$work"
echo "ad492d1fc78e91f0141dd3737ad8e5cd1b523338ee64c17e52372b79fb60087a  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-isp-front-i16d0uQH/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test -s "$new/fimc-is.ko"
 echo "43828ee5444c2b3030e40f574caf0bf5383f943c2cb6abf20f32196915fbf053  /tmp/e850-isp-power-ZdNdhXcT/$profile/build.log"|sha256sum -c -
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
prior=Path('/tmp/e850-isp-power-ZdNdhXcT')/sys.argv[4]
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
 strings "$root/fimc-is.ko" | grep -F 'invalid OV5647 front profile' > "$root/ov-dt.txt"
 test -s "$root/ov-dt.txt"
 echo "$profile ABI PASS"
done
```

### 추가된 커널 심벌과 나머지 ABI 비교

WSL Ubuntu · SHA256 `ad21576ccbe57afa6262a2e1f8e2f16fedf7a44f14d915dab1352c4613c56d45`

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-version-ready.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=/tmp/e850-isp-version-PrazGepB
echo "$work"
echo "ad492d1fc78e91f0141dd3737ad8e5cd1b523338ee64c17e52372b79fb60087a  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-isp-front-i16d0uQH/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test -s "$root/fimc-is.ko"
 awk '$2=="strscpy" && $1=="0xdd64e639" && $3=="vmlinux" && $4=="EXPORT_SYMBOL" {print $1 "\t" $2}' "$root/build/Module.symvers" > "$root/add.crc"
 test "$(wc -l < "$root/add.crc")" = 1
 for ko in "$new/fimc-is.ko" "$root/fimc-is.ko"; do
  for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
   test "$(modinfo -F "$field" "$old/fimc-is.ko")" = "$(modinfo -F "$field" "$ko")"
  done
  modprobe --dump-modversions "$old/fimc-is.ko" | sort > "$root/previous.crc"
  modprobe --dump-modversions "$ko" | sort > "$root/next.crc"
  sort "$root/previous.crc" "$root/add.crc" > "$root/expected.crc"
  cmp "$root/expected.crc" "$root/next.crc"
  test "$(wc -l < "$root/next.crc")" = 310
 done
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$old/Module.symvers" | sort > "$root/old.export"
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$new/Module.symvers" | sort > "$root/new.export"
 cmp "$root/old.export" "$root/new.export"
 test "$(wc -l < "$root/new.export")" = 52
 sha256sum "$root/build.log" "$new/fimc-is.ko" "$root/fimc-is.ko"
 strings "$root/fimc-is.ko" | grep -F 'ISP input %s unavailable before power' > "$root/power-guard.txt"
 test -s "$root/power-guard.txt"
 strings "$root/fimc-is.ko" | grep -F 'invalid OV5647 front profile' > "$root/ov-dt.txt"
 test -s "$root/ov-dt.txt"
 echo "$profile ABI PASS"
done
```

### 3AA 버전 함수의 호스트 시험

WSL Ubuntu · SHA256 `c6d2f6310b49947e5b2faba58fdc26790f780fb1bffa671513a64199fb7ec5ee`

```bash
python3 -I - <<'PY'
from pathlib import Path
import tempfile,subprocess,re
p=Path('/tmp/e850-isp-version-PrazGepB/ov5647-xchoe938/drivers/media/platform/exynos/camera')
src=(p/'is-device-ischain.c').read_text()
body=src[src.index('int is_ischain_g_ddk_setfile_version('):src.index('int is_ischain_g_capability(')]
video=(p/'is-video-3aa.c').read_text()
assert re.search(r'case V4L2_CID_IS_G_SETFILE_VERSION:\s*ret = is_ischain_g_ddk_setfile_version\(device, ext_ctrl->ptr\);\s*if \(ret\)\s*goto p_err;',video)
hdr=(p/'vendor/default/v8_20_0/is-metadata-vendor.h').read_text()
struct=hdr[hdr.index('struct ddk_setfile_ver\n'):].split('};',1)[0]+'};'
code=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
struct sensor { unsigned position; };
struct is_device_ischain { unsigned state; struct sensor *sensor; };
#define IS_ISCHAIN_OPEN 0
#define IS_ISCHAIN_INIT 1
#define test_bit(b,p) ((*(p)>>(b))&1)
#define IS_ERR_OR_NULL(p) (!(p))
#define IS_BIN_LIBRARY 0
#define IS_BIN_SETFILE 1
#define IS_BIN_LIB_HINT_DDK 0
#define merr(...)
#define SETFILE_VERSION_INFO_HEADER1 0xF85A20B4
#define SETFILE_VERSION_INFO_HEADER2 0xCA539ADF
static int fail,reads;
static const char *ddk="DDK",*ver="SET";
static const char *get_binary_version(int type,unsigned hint){
 reads++; return type==0?ddk:(hint==1?ver:NULL);
}
#define vzalloc(n) (fail==1?NULL:calloc(1,n))
#define vfree free
#define strscpy(d,s,n) snprintf(d,n,"%s",s)
#define copy_to_user(d,s,n) (fail==2?1:!memcpy(d,s,n))
'''+struct+'\n'+body+r'''
int main(void){
 struct sensor sensor={1};
 struct is_device_ischain dev={0,NULL};
 struct ddk_setfile_ver out={0};
 #define GET() is_ischain_g_ddk_setfile_version(&dev,&out)
 assert(sizeof out==264);
 assert(is_ischain_g_ddk_setfile_version(NULL,&out)==-EINVAL);
 assert(is_ischain_g_ddk_setfile_version(&dev,NULL)==-EINVAL);
 for(int i=0;i<4;i++){dev.state=i;assert(GET()==-EAGAIN);}
 dev.sensor=&sensor;
 for(int i=0;i<3;i++){dev.state=i;assert(GET()==-EAGAIN);}
 assert(!reads);
 dev.state=3;
 sensor.position=99;assert(GET()==-ENODATA);sensor.position=1;
 ddk=NULL;assert(GET()==-ENODATA);
 ddk="";assert(GET()==-ENODATA);ddk="DDK";
 ver="";assert(GET()==-ENODATA);ver="SET";
 fail=1;assert(GET()==-ENOMEM);
 fail=2;assert(GET()==-EFAULT);
 assert(!out.header1);
 fail=0;assert(!GET());
 assert(out.header1==SETFILE_VERSION_INFO_HEADER1 && out.header2==SETFILE_VERSION_INFO_HEADER2);
 assert(!strcmp(out.ddk_version,"DDK")&&!strcmp(out.setfile_version,"SET"));
 puts("ISP version: 15 negative, 1 ready, 264 bytes");
}
'''
with tempfile.TemporaryDirectory() as tmp:
 f=Path(tmp)/'ver'
 subprocess.run(['cc','-x','c','-Wall','-Werror','-fsanitize=address,undefined','-no-pie','-o',str(f),'-'],input=code,text=True,check=True)
 subprocess.run([f],check=True)
PY
```

### 비공개 모듈 보존

WSL Ubuntu · SHA256 `b1fa40b2f7a5ba79ab6807802118d61810a123d3c98b7140b7f657e59cc0e52b`

```bash
set -eu
umask 077
base=/tmp/e850-isp-version-PrazGepB/ov5647-xchoe938
dst=$(mktemp -d "$HOME/.local/share/e850-evidence/e850-isp-version-XXXXXXXX")
echo "${dst##*/}"
for f in build.log fimc-is.ko next.crc new.export; do
 cp "$base/$f" "$dst/$f"
 cmp "$base/$f" "$dst/$f"
done
(cd "$dst";sha256sum build.log fimc-is.ko next.crc new.export > SHA256SUMS;sha256sum SHA256SUMS)
```

## 3AA의 ISP 버전 조회 수정

[학생 패치](../../tools/boot-stabilization/isp-version-ready.patch) SHA256 ad492d1fc78e91f0141dd3737ad8e5cd1b523338ee64c17e52372b79fb60087a. 기존 Samsung 소스와 라이선스는 유지한다. 공식 바이너리 내 OV5647 표기, setfile 읽기 불완전, AWB, LSC, 잘못된 센서 ID에 해당하는 문자열 수는 DDK 0/1/3/2/0, RTA 0/0/0/0/1이다. 문자열로 특정 보정의 필수 여부나 실제 호출을 확정하지 않는다.

- is-video-3aa.c의 VIDIOC_S_EXT_CTRLS → V4L2_CTRL_CLASS_CAMERA → V4L2_CID_IS_G_SETFILE_VERSION → is_ischain_g_ddk_setfile_version 경로다. G_EXT_CTRLS는 구현 없이 0을 반환한다. is_ischain_init은 is_itf_setfile 성공 후 IS_ISCHAIN_INIT을 설정한다. 기존 함수는 센서와 버전 버퍼를 확인하지 않았다. 조회 전에 OPEN과 INIT·센서 결합을 확인하고, 버전이 비었으면 ENODATA, 사용자 버퍼 복사 오류는 EFAULT로 반환한다. 후속 컨트롤 성공으로 오류를 덮지 않는다. 반환한 두 문자열도 기대 버전과 대조해야 한다. 버전만으로 영상이 처리됐다고 판단하지 않는다.
- 이전 명령의 경고 일괄 판정으로 빌드 후 중단됐다. 재빌드 없이 R114에 따라 실제 같은 소스를 컴파일한 이전 로그 43828ee5…와 선언·열·진단 기준 LME·YPP 미사용 함수 5개 일치. 기존 CRC 309개 대비 추가된 strscpy 0xdd64e639는 현재 vmlinux의 Module.symvers와 일치하고 다른 변화는 없다. 내보낸 심벌 52개 동일. 빌드 로그 4448135dea9ccb9bf4c4d6de5140a79630f33e1230b1131e8064a2a0def10153, 디버그 포함 cc3d428ff2f3d569b4186fe34c95a9460d5f21c428c8d783379179dc294beba3, 배치 후보 88a96ccd6a3dcdc7888d702e4821c6a7829c37f6d484fea9fb8d134fde07b4bd.
- 최초 샌드박스에서 LeakSanitizer ptrace 제약, WSL 보존 경로 읽기 전용. 일반 WSL에서 동일 ASan·UBSan·누수 검사로 실제 추출 함수와 264 B 구조체에 대역 커널 함수를 연결해 오류 15건과 정상 1건 통과. e850-isp-version-twcQPTQ3/SHA256SUMS 해시 9bfbd34f94ce2d9689ee7a1a3d2b69d5c72d78ce0f28be99f638b6590a82c72c. 보드의 실행 모듈은 4225e64c… 그대로다.

### 현재 eMMC의 파일시스템과 파티션 유형

WSL Ubuntu · SHA256 `dd9d03310e9c784080bab17088d46e64d5180da07ebf75c1b89f3d5c1d530d60`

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
lsblk -rno NAME,SIZE,PARTLABEL,FSTYPE /dev/mmcblk0
findmnt -rn -t ext4,f2fs,erofs,squashfs,vfat -o SOURCE,TARGET,FSTYPE
test -x /usr/sbin/debugfs && echo DEBUGFS
test -x /usr/bin/unzip && echo UNZIP
echo DONE
'''
subprocess.run(['sh','-n'],input=scan,text=True,check=True)
r=subprocess.run(ssh(scan),capture_output=True,timeout=18)
assert r.returncode==0 and not r.stderr and r.stdout.endswith(b'DONE\n')
print(r.stdout.decode())
PY
```

### 현재 보드에서 setfile 이름과 Android 영역 후보 읽기

WSL Ubuntu · SHA256 `c7854d88a95173bcd041ba94733cd50eee1d9f55f240a8a329d0509b50fc810b`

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
dst='/opt/e850-isp-fw-85a9df0'
doc=Path('docs/archive/20261216-isp-stage_KO.md').read_text().split('### 입력 대기와 실제 원본 링크 수 반영')[1]
head=doc.split("blob=r'''")[1].split("dst=P(")[0]
lp=Path('tools/boot-stabilization/e850-prepare-wlbt-firmware.py').read_text()
assert hashlib.sha256(lp.encode()).hexdigest()=='52b07b7fd094edf5672257c4fdbcfc46457f1125026fd5af3e2e069d3fe55620'
parse=lp[lp.index('def read_at'):lp.index('def gpt(')]+lp[lp.index('def geometry('):lp.index('def copy_vendor(')]
obte=Path('docs/archive/20261216-isp-obte_KO.md').read_text()
candidate=obte[obte.index('def candidates(data):'):obte.index('pos=struct.pack(')]
code=head+parse+candidate+"dst=P('/opt/e850-isp-fw-85a9df0')\n"+r'''
import re,struct,zipfile,collections
def gate():
 base=P('/opt/e850-isp-4225e64c')
 for p in (base.parent,base,base/'startup.py',base/'startup-plan.json'):owned(p)
 checked(base/'startup.py','f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee',10478)
 checked(base/'startup-plan.json','02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b',28155)
 ops=runpy.run_path(str(base/'startup.py'))
 ops['state'](False)
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(shutil.disk_usage(dst.parent).free>128*1024**2 and dst.parent.stat().st_dev==P('/').stat().st_dev,'space')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 for dev in ('14430000.exynos_is','14410000.is_sensor1'):
  need(read('/sys/bus/platform/devices/'+dev+'/power/runtime_status')=='suspended','camera')
 need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware' and dst.parent.resolve()!=P('/lib/firmware').resolve(),'firmware path')
 for u in ('e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
  need(s.call(['systemctl','is-active','-q',u])==0,'service')
 return ops['temps']

name=re.compile(rb'setfile[_-][a-z0-9_.-]{1,56}\.bin',re.I)
def run():
 os.nice(12)
 temps=gate()
 start=time.monotonic()
 peak=0
 def watch():
  nonlocal peak
  peak=max(peak,max(temps().values()))
  need(time.monotonic()-start<210,'time')
  need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','ext4')
  if peak>=51000:raise RuntimeError('thermal margin')
  time.sleep(.025)
 watch()
 rootdev=P('/').stat().st_dev
 count=zips=unread=other=0
 def fail(e):raise e
 def hit(n,where):
  if 'setfile' not in n.lower():return
  if re.fullmatch(r'[-a-zA-Z0-9_.]{1,120}',n):print(where,n,flush=True)
  else:print(where,'unlisted')
 for d,dirs,files in os.walk('/',onerror=fail,followlinks=False):
  dirs[:]=[p for p in dirs if (P(d)/p).lstat().st_dev==rootdev and not (P(d)/p).is_symlink()]
  for f in files:
   count+=1
   if count%5000==0:watch()
   hit(f,'ROOT')
   if f.lower().endswith(('.tar','.tar.gz','.tgz','.7z','.xz','.tar.zst','.gz','.deb','.zst','.img','.cpio')):other+=1
   if not f.lower().endswith(('.zip','.jar','.apk')):continue
   p=P(d)/f
   st=p.lstat()
   if not stat.S_ISREG(st.st_mode) or st.st_size>128*1024**2:unread+=1;continue
   try:
    with zipfile.ZipFile(p) as z:
     zips+=1
     for n in z.namelist():hit(n.rsplit('/',1)[-1],'ZIP')
   except zipfile.BadZipFile:unread+=1
 print('ROOT_TOTAL',count,zips,unread,other,flush=True)
 for ix,part in [(12,'super'),(15,'boot'),(17,'recovery'),(16,'persist'),(13,'cache')]:
  dev='mmcblk0p'+str(ix)
  sysdir=P('/sys/class/block')/dev
  need('PARTNAME='+part in read(sysdir/'uevent').splitlines(),'partition')
  length=int(read(sysdir/'size'))*512
  need(0<length<=4*1024**3,'length')
  names=set();headers=set();ov=set();prev=b'';offset=0
  with open('/dev/'+dev,'rb',buffering=0) as f:
   if ix==12:
    ranges,h=vendor_ranges(f,0,length,length)
    print('LP',ranges,h,flush=True)
    need(len(ranges)==1,'vendor ranges')
    a,n=ranges[0];end=a+n
    vendor=hashlib.sha256()
   while offset<length:
    watch()
    chunk=read_at(f,offset,min(4*1024**2,length-offset),length)
    if ix==12 and a<offset+len(chunk) and offset<end:
     vendor.update(chunk[max(0,a-offset):min(len(chunk),end-offset)])
    buf=prev+chunk
    low=buf.lower()
    if b'setfile' in low:names.update(name.findall(low))
    if b'5647' in low:ov.update(offset-len(prev)+m.start() for m in re.finditer(rb'ov[-_ ]?5647',low))
    for magic in (b'\x78\x56\x34\x12',b'\x79\x56\x34\x12'):
     i=buf.find(magic)
     while i>=0:
      row=next(candidates(buf[i:i+65536]),None)
      if row and not row[0]:headers.add((offset-len(prev)+i,*row[1:]))
      i=buf.find(magic,i+4)
    prev=buf[-65536:];offset+=len(chunk)
  print('AREA',part,offset,sorted(s.decode() for s in names)[:30],len(ov),len(headers),sorted(headers)[:6],flush=True)
  if ix==12:print('VENDOR',vendor.hexdigest(),flush=True)
 gate()
 print('DONE',peak,round(time.monotonic()-start,2))
if __name__=='__main__':
 target=P(__file__).parent
 with (target/'out').open('x') as f:
  os.chown(target/'out',0,1000);os.chmod(target/'out',0o640)
  os.chown(target,0,1000);os.chmod(target,0o710)
  sys.stdout=f
  try:run()
  except Exception as e:print('STOP',type(e).__name__,str(e)[:55]);raise
'''
compile(code,'stage','exec')
# Keep the administrator payload independent of the incoming user directory.
stage='/run/e850-isp-find-'+token
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
extra=[f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --unit=e850-isp-find-{token} --property=RuntimeMaxSec=235 /usr/bin/python3 -I {stage}/apply')
print('ROOT_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
g={'__name__':'dry'}
exec(code,g)
import struct
probe=struct.pack('<IIII',0x12345678,1,3,40)+bytes(24)
assert len(list(g['candidates'](probe)))==1 and not list(g['candidates'](probe[:-1]))
for n in (b'setfile_ov5647.bin',b'SETFILE_4EC.BIN'):
 assert g['name'].fullmatch(n)
assert not g['name'].fullmatch(b'ov5647.txt')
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

### 1차 검색 결과 수집

WSL Ubuntu · SHA256 `fd65ea030dc28f5ea3b371630adbc7ec06cf2f487bb8a2b72c4d8b75f164aa16`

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
f=/run/e850-isp-find-d9e4fff6bda7/out
for i in $(seq 1 90);do
 if test -r "$f" && grep -qE '^(DONE |STOP )' "$f";then break;fi
 sleep 1
done
cat "$f"
'''
subprocess.run(['sh','-n'],input=scan,text=True,check=True)
r=subprocess.run(ssh(scan),capture_output=True,timeout=106)
assert r.returncode==0 and not r.stderr
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-isp-names-',suffix='.txt',delete=False) as f:
 f.write(r.stdout)
 print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest())
for row in r.stdout.decode().splitlines():
 if row.startswith(('ROOT ','ZIP ')) and not re.fullmatch(r'(ROOT|ZIP) [a-zA-Z0-9_.-]{1,95}\.bin',row,re.I):continue
 print(row[:460])
PY
```

### 온도와 저장 상태

WSL Ubuntu · SHA256 `562a023d04eaecab74dad75aae8ef597be1949c92eeaf7610beb55acc7e6cd9a`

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
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/class/block/mmcblk0p12/start /sys/class/block/mmcblk0p12/size
cat /sys/fs/ext4/mmcblk0p24/errors_count
for u in e850-xfce@e850 wpa_supplicant@wlan0 e850-access;do systemctl is-active "$u";done
find /run /dev/shm -xdev -iname '*setfile*' -readable -printf '%f\n' 2>/dev/null || :
'''
subprocess.run(['sh','-n'],input=scan,text=True,check=True)
r=subprocess.run(ssh(scan),capture_output=True,timeout=15)
print(r.returncode,r.stdout[:210])
PY
```

### vendor 범위 먼저 읽기와 나머지 영역의 부하 조절

WSL Ubuntu · SHA256 `64c0d5b3aeb6146e6d1de27b8948a5c1e4a99532b9e97bab1ab31e44b2f2a5db`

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
dst='/opt/e850-isp-fw-85a9df0'
doc=Path('docs/archive/20261216-isp-stage_KO.md').read_text().split('### 입력 대기와 실제 원본 링크 수 반영')[1]
head=doc.split("blob=r'''")[1].split("dst=P(")[0]
lp=Path('tools/boot-stabilization/e850-prepare-wlbt-firmware.py').read_text()
assert hashlib.sha256(lp.encode()).hexdigest()=='52b07b7fd094edf5672257c4fdbcfc46457f1125026fd5af3e2e069d3fe55620'
parse=lp[lp.index('def read_at'):lp.index('def gpt(')]+lp[lp.index('def geometry('):lp.index('def copy_vendor(')]
obte=Path('docs/archive/20261216-isp-obte_KO.md').read_text()
candidate=obte[obte.index('def candidates(data):'):obte.index('pos=struct.pack(')]
code=head+parse+candidate+"dst=P('/opt/e850-isp-fw-85a9df0')\n"+r'''
import re,struct,zipfile,collections
def gate():
 base=P('/opt/e850-isp-4225e64c')
 for p in (base.parent,base,base/'startup.py',base/'startup-plan.json'):owned(p)
 checked(base/'startup.py','f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee',10478)
 checked(base/'startup-plan.json','02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b',28155)
 ops=runpy.run_path(str(base/'startup.py'))
 ops['state'](False)
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(shutil.disk_usage(dst.parent).free>128*1024**2 and dst.parent.stat().st_dev==P('/').stat().st_dev,'space')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 for dev in ('14430000.exynos_is','14410000.is_sensor1'):
  need(read('/sys/bus/platform/devices/'+dev+'/power/runtime_status')=='suspended','camera')
 need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware' and dst.parent.resolve()!=P('/lib/firmware').resolve(),'firmware path')
 for u in ('e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
  need(s.call(['systemctl','is-active','-q',u])==0,'service')
 return ops['temps']

name=re.compile(rb'setfile[_-][a-z0-9_.-]{1,56}\.bin',re.I)
def run():
 os.nice(12)
 temps=gate()
 start=time.monotonic()
 peak=0
 def watch():
  nonlocal peak
  peak=max(peak,max(temps().values()))
  need(time.monotonic()-start<400,'time')
  need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','ext4')
  if peak>=51000:raise RuntimeError('thermal margin')
  if max(temps().values())>=47000:
   delay=time.monotonic()+30
   while True:
    time.sleep(1)
    t=max(temps().values());peak=max(peak,t)
    need(t<51000 and time.monotonic()<delay,'temperature')
    if t<=45000:break
  time.sleep(.08)
 watch()
 need(read('/sys/class/block/mmcblk0p12/start')=='258960','base')
 for ix,part in [(12,'super'),(15,'boot'),(17,'recovery'),(16,'persist'),(13,'cache')]:
  dev='mmcblk0p'+str(ix)
  sysdir=P('/sys/class/block')/dev
  need('PARTNAME='+part in read(sysdir/'uevent').splitlines(),'partition')
  length=int(read(sysdir/'size'))*512
  need(0<length<=4*1024**3,'length')
  names=set();headers=set();ov=set()
  with open('/dev/'+dev,'rb',buffering=0) as f:
   intervals=[(0,length)]
   if ix==12:
    ranges,h=vendor_ranges(f,0,length,length)
    need(h=='a3fc715e2cec6396af53d0771930f55e2df52186ffdd941f5685e0dd1284cd3f' and ranges==[(1573912576,314572800)],'metadata')
    a,n=ranges[0]
    digest=hashlib.sha256()
    for i in range(a,a+n,4194304):
     watch()
     digest.update(read_at(f,i,min(4194304,a+n-i),length))
    print('VENDOR',digest.hexdigest(),peak,flush=True)
    if digest.hexdigest()=='083e38d1eb4d6907951af5314d3362b80d5cfc9e70077d0ec5e55711dc7155e1':
     intervals=[(0,a),(a+n,length)]
   for begin,end in intervals:
    prev=b''
    for offset in range(begin,end,4194304):
     watch()
     buf=prev+read_at(f,offset,min(4194304,end-offset),length)
     if b'setfile' in buf or b'SETFILE' in buf or b'Setfile' in buf:names.update(name.findall(buf))
     if b'5647' in buf:ov.update(offset-len(prev)+m.start() for m in re.finditer(rb'ov[-_ ]?5647',buf,re.I))
     for magic in (b'\x78\x56\x34\x12',b'\x79\x56\x34\x12'):
      i=buf.find(magic)
      while i>=0:
       row=next(candidates(buf[i:i+65536]),None)
       if row and not row[0]:headers.add((offset-len(prev)+i,*row[1:]))
       i=buf.find(magic,i+4)
     prev=buf[-65536:]
     if (offset-begin)%268435456==0:print('AT',part,offset,peak,flush=True)
  print('AREA',part,length,sorted(s.decode() for s in names)[:30],len(ov),len(headers),sorted(headers)[:6],flush=True)
 gate()
 print('DONE',peak,round(time.monotonic()-start,2))
if __name__=='__main__':
 target=P(__file__).parent
 with (target/'out').open('x') as f:
  os.chown(target/'out',0,1000);os.chmod(target/'out',0o640)
  os.chown(target,0,1000);os.chmod(target,0o710)
  sys.stdout=f
  try:run()
  except Exception as e:print('STOP',type(e).__name__,str(e)[:55]);raise
'''
compile(code,'stage','exec')
# Keep the administrator payload independent of the incoming user directory.
stage='/run/e850-isp-find-'+token
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
extra=[f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --unit=e850-isp-find-{token} --property=RuntimeMaxSec=425 /usr/bin/python3 -I {stage}/apply')
print('ROOT_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
g={'__name__':'dry'}
exec(code,g)
import struct
probe=struct.pack('<IIII',0x12345678,1,3,40)+bytes(24)
assert len(list(g['candidates'](probe)))==1 and not list(g['candidates'](probe[:-1]))
for n in (b'setfile_ov5647.bin',b'SETFILE_4EC.BIN'):
 assert g['name'].fullmatch(n)
assert not g['name'].fullmatch(b'ov5647.txt')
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

### vendor 해시와 나머지 판독 범위

WSL Ubuntu · SHA256 `34a01e3db7b7e1ad04e1c717b9f1c7f724f63a4fde6cf83a7562d52b4a3f1f3b`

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
f=/run/e850-isp-find-c7b42f7b00ba/out
for i in $(seq 1 12);do
 if test -r "$f" && grep -qE '^(DONE |STOP )' "$f";then break;fi
 sleep 1
done
cat "$f"
'''
subprocess.run(['sh','-n'],input=scan,text=True,check=True)
r=subprocess.run(ssh(scan),capture_output=True,timeout=106)
assert r.returncode==0 and not r.stderr
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-isp-names-',suffix='.txt',delete=False) as f:
 f.write(r.stdout)
 print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest())
for row in r.stdout.decode().splitlines():
 if row.startswith(('ROOT ','ZIP ')) and not re.fullmatch(r'(ROOT|ZIP) [a-zA-Z0-9_.-]{1,95}\.bin',row,re.I):continue
 if not row.startswith('AT ') or row==r.stdout.decode().splitlines()[-1]:print(row[:460])
PY
```

### 사용자가 지정한 포크 이력

WSL Ubuntu · SHA256 `cf7d4e11b5d37e4d58fec161f96b2cb4b557abb391e46b07f3340e64b24ed00b`

```bash
set -eu
d=/tmp/e850-reference-3vsi871c/fork
test "$(git -C "$d" rev-parse HEAD)" = e514a95b4df96ef0d8406793fbfa10442339886a
git -C "$d" fetch --unshallow origin main
git -C "$d" rev-list --count HEAD
git -C "$d" rev-parse --is-shallow-repository
git -C "$d" rev-list --objects HEAD|grep -Ei '/[^/]*(setfile|isp[_-].*bin)|[.](bin|pptx|pdf|zip)$'|cut -c42- |sort -u|head -24
git -C "$d" ls-tree -r HEAD|wc -l
git -C "$d" rev-list --objects --missing=print HEAD|grep -c '^?' || :
```

## 현재 보드와 포크의 범위

p24의 파일 이름 27456개에서 setfile 일치 0건. ZIP·JAR·APK 0개, 그 외 압축·이미지 계열 3552개 내부는 미확인. super 시작 258960 × 512와 상대 위치 1573912576의 합은 1706500096이다. 실제 vendor 범위 314572800 B의 SHA256은 083e38d1eb4d6907951af5314d3362b80d5cfc9e70077d0ec5e55711dc7155e1이다. [기존 백업의 3L6·4EC 분석](20261216-isp-obte_KO.md)과 동일한 내용이다. 두 번째 읽기의 관리자 코드 893fc7cf14e52a6e94aa489867101f017a5f2a104191d9810be1ada6e36eee46, e850-platform-obs-c7b42f7b00ba.json aa28e57da40cbdbb337e1caa671bc16b33b261341740045d0da53d7b5b0a35bb. 이후 super 나머지와 boot, recovery, persist, cache 전체를 확인하지 못했다. 이때 사용했던 51°C 여유 기준은 [새 정책](20261216-thermal-policy_KO.md)으로 대체했다. 포크 main e514a95의 이력 138개를 확인했다. OV5647 헤더 생성기와 S5KRC1S 텍스트는 ISP 바이너리와 구분한다.

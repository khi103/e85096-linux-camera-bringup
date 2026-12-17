# OV5647 ISP 실물 시험 준비와 기존 구동 경로 보존

### WSL Ubuntu에서 Windows PowerShell과 COM12로 복구 파일 대조

WSL Ubuntu · SHA256 `3f9aae30192cd00725f29cabaf5e44cdbc06dc2716f8e245856c74951cc77b10`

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
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for x in e850-platform.service e850-camera@e850.service e850-hdmi-init.service;do echo OBS=UNIT:$x:$(systemctl is-active $x):$(systemctl show -p FragmentPath --value $x);done;echo OBS=EXEC:$(grep ^ExecStart= /etc/systemd/system/e850-platform.service|tr ' ' '_'); echo OBS=SYSTEM:$(systemctl is-system-running); echo OBS=SPACE:$(df -k --output=avail /opt|tail -1|tr -d ' '); for name in fimc_is is_cis_ov5647;do echo OBS=LOADED:$name:$(sha256sum /sys/module/$name/notes/.note.gnu.build-id|cut -c1-64);done","for d in /opt/e850-ov-4796ad7d /opt/e850-isp-4225e64c /opt/e850-isp-fw-85a9df0;do echo OBS=DIR:$d:$(stat -c %a.%u.%g \"$d\" 2>/dev/null||echo absent);for p in \"$d\"/*;do if test -f \"$p\";then echo OBS=FILE:$p:$(stat -c %s.%a.%h \"$p\"):$(sha256sum \"$p\"|cut -c1-64);fi;done;done","for p in /boot/e850-r3-tmu-trial/* /boot/e850-ov-ready-30f86673/* /etc/systemd/system/e850-platform.service /opt/e850-camera/e850-camera.py;do if test -f \"$p\";then echo OBS=REC:$p:$(sha256sum \"$p\"|cut -c1-64);fi;done;for p in is_lib.bin is_rta.bin setfile_ov5647.bin;do echo OBS=PATH:$p:$(find /lib/firmware/ /vendor/firmware/ /vendor/etc/camera/ /data/ -name \"$p\" 2>/dev/null|wc -l);done;echo OBS=FWPATH:$(wc -c </sys/module/firmware_class/parameters/path)"]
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

### 13:42 KST 결과

실물 6e17c2ff…에서 COM12 관리자 및 현재 부팅 커널과 서비스 확인. 실험할 두 모듈은 WSL에 있다. 현재 initramfs 안의 한 부팅용 바인드 방식을 별도 사본에서 재사용한다. COM12 4/4 RC0. e850-platform-obs-a1a135a3ab4e.json a104a672c8a3febac1ac11daadb74bd61c00d0719f7d3f61bec6c6f494df88e8은 WSL 비공개 보존, Library 미연결. 45/43/42°C, ext4 오류 0, 274304 KiB 가용, systemd running, 플랫폼·HDMI 준비·카메라 active. 적재된 note의 SHA256은 a853f7f2…와 140593b7…, 플랫폼 서비스 6978d498…, RAW 287b3bef…. 기본 DTB 30f86673…와 initramfs b6609ba6…, 별도 사본 ca0efc62…와 f58a2acd… 보존. /opt/e850-isp-fw-85a9df0의 root 전용 is_lib.bin 86a640aa… 및 is_rta.bin 78777730… 일치. 검색한 네 디렉터리에서 세 이름 0건이며 사용자 지정 검색 경로 길이는 14바이트다. 모든 검색 위치에서 부재를 증명한 것은 아니다. 펌웨어 활성화·재부팅·장치 열기 없음.

## 한 번만 선택하는 모듈 패키지

[부팅용 패키지 생성기](../../tools/boot-stabilization/e850-isp-boot-package.py) 420d1e1896a0071e417cd02b56a5d04bdb102af27c975af3878f735c507cb756은 기존 e850-fix-storage-initramfs의 parse와 encode를 호출한다. 입력은 현재 부팅의 initramfs, 기존 플랫폼 프로필의 hdmi.py·서비스·계획, 검토한 두 모듈, 출력 상위 디렉터리 순이다. 후보에서만 서비스와 hdmi.py를 함께 bind한다. 입력 불일치나 첫 마운트 실패, 두 번째 마운트 실패 후 정상 롤백이면 기존 4796ad7d 선택으로 돌아간다. 롤백 자체가 실패하면 두 프로필 모두 PID 1을 종료하거나 혼합 설정으로 넘어가지 않고 기존 hold에서 대기한다. 이 경우 원격으로 복구됐다고 가정하지 않는다. 시험용 패키지를 일반 설치본으로 사용하지 않는다.

초판 생성기의 역방향 차이는 아래와 같다. packNow는 위 링크의 파일이다. 초판 패키지는 사용하지 않는다.

packNow → packPrev · SHA256 `f65c19a1652c025cdc8fa4a8e6110517253f809e2dfb60990be68ce55edb6e60`

```diff
--- packNow
+++ packPrev
@@ -54,9 +54,5 @@
             trial = once(trial, original[key][1], changed[key][1])
-    # A failed rollback leaves a mixed profile. PID 1 must never exit or switch_root then.
-    rollback = '{ log "OV trial rollback failed"; exit 1; }'
-    need('hold() {' in head and 'while :; do' in head, 'missing boot hold')
+    # No change to the existing dual bind and rollback, or the original boot selection.
     need(trial.count('mount -o bind') == 2 and trial.count('umount "$dest"') == 1
          and trial.count('exit 1') == 1, 'bind rollback')
-    trial = once(trial, rollback, 'hold "ISP trial rollback failed"')
-    body = once(body, rollback, 'hold "OV trial rollback failed"')
     trial = once(trial, '    "$BB" cmp "$dir/authorized"',
```

### WSL 패키지 조립 (초판과 수정 후 동일 명령)

WSL Ubuntu · SHA256 `b7acc6840a27ccd0c0af8c4605ab0e5a8e358fdf5718fa656d7a472272181500`

```bash
set -eu
umask 077
E="$HOME/.local/share/e850-evidence"
python3 -I -B tools/boot-stabilization/e850-isp-boot-package.py \
  "$E/e850-early-ov-edrqir5b/trial-initramfs.cpio.gz" "$E/e850-vga-txg9pzwh" \
  "$E/e850-inactive-sirc-dFKm71of/fimc-is.ko" \
  "$E/e850-inactive-cis-limits-h6hs7w07/is-cis-ov5647.ko" /tmp
```

### 수정 후 선택, 손상, 바인드 및 롤백 분기 (packtest2)

WSL Ubuntu · SHA256 `3f5636a003d5bea5a5225623e16388394a7f55504779a36c86461a89fa8e0791`

```bash
set -eu
umask 077
python3 -I -B - <<'PY'
from pathlib import Path as P
import runpy, tempfile, hashlib, gzip, os, subprocess as sp, json, stat, zlib
m=runpy.run_path('tools/boot-stabilization/e850-isp-boot-package.py')
p=P('/tmp/e850-isp-package-d00kfg0q')
manifest=json.loads(m['read_file'](p/'manifest.json','3a642dbab2a68b1bec78c859dc94100a51327cd70c7405ce7315834269721a5b'))
saved=manifest['source']
target=manifest['target']
E=P.home()/'.local/share/e850-evidence'
orig=E/'e850-vga-txg9pzwh'
payload={k:m['read_file'](p/k,h) for k,(n,h) in manifest['payload'].items()}
assert all(len(b)==manifest['payload'][k][0] for k,b in payload.items())
packed=payload.pop('trial-initramfs.cpio.gz')
assert '%08x'%zlib.crc32(packed)==manifest['boot_crc32']
files={n:b for n,_,_,b in m['cpio']['parse'](gzip.decompress(packed))}
assert files['e850-r3-core/core.sh']==P('initramfs/ov5647/e850-r3-core/core.sh').read_bytes()
helper=files['bin/stage1-storage'].decode()
selected='isp_match()'+helper.split('isp_match()',1)[1].split('log "Handing PID1',1)[0]
assert 'switch_root' not in selected and selected.count('mount -o bind')==4
prior=(orig/'startup-plan.json').read_bytes()
new=json.loads(payload['startup-plan.json'])
for name,(k,h) in m['MODULES'].items():
 a,=[x for x in new['modules'] if x['name']==name]
 b,=[x for x in json.loads(prior)['modules'] if x['name']==name]
 assert a['sha256']==h and {x for x in a if a[x]!=b[x]}=={'bytes','sha256'}
 a.update(b)
assert m['encode'](new)==prior
with tempfile.TemporaryDirectory() as d:
 root=P(d)
 bb=root/'busybox';bb.write_bytes(files['bin/busybox']);bb.chmod(0o700)
 sp.run(['qemu-aarch64-static',bb,'sh','-n'],input=helper.encode(),check=True)
 def emit(name,b):
  path=root/name.lstrip('/')
  path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
  path.write_bytes(b)
 emit('/etc/systemd/system/e850-platform.service',(E/'e850-isp-current-73jfogef/unit.txt').read_bytes().split(b'\n',1)[1])
 emit('/opt/e850-hdmi-init/startup.py',P('/tmp/e850-temp-dnr86irx/h2').read_bytes())
 auth=b'E850-APPROVED-COLD-TRIAL\n'
 emit('/opt/e850-platform/authorized',auth)
 for f in (saved,target):
  dest=f+'/platform/'
  emit(dest+'authorized',auth)
  emit(dest+'snapshot.ko',P('/tmp/e850-tmu-cuE5LLae/snapshot.ko').read_bytes())
  emit(dest+'startup.py',P('/tmp/e850-temp-dnr86irx/p2').read_bytes())
  for name,v in payload.items():
   if f==saved:
    old=E/'e850-inactive-ov-front-akh5f5vz' if name=='fimc-is.ko' else orig
    v=(old/name).read_bytes()
   emit(f+'/'+name if name=='hdmi.py' else dest+name,v)
 assert selected.count('hold "')==2 and 'exit 1' not in selected
 assert 'while :; do' in helper.split('hold() {',1)[1].split('recover()',1)[0]
 stub=r'''
set -eu
NR="$1"
BB=bb
mode="$2"
log() { echo "$*"; }
hold() { echo "HOLD $*";exit 78; }
bb() {
 case "$1" in
 stat)
  [ -d "$4" ] && [ "$(stat -c %a "$4")" = 700 ] || return 1
  echo 0:0:700 ;;
 mount)
  [ "$2" = -o ] && [ "$3" = bind ] || exit 17
  echo "bind $4"
  case "$4" in
   */e850-isp-*/platform/e850-platform.service) [ "$mode" != bind1 ] ;;
   */e850-isp-*/hdmi.py) [ "$mode" != bind2 ] && [ "$mode" != rollback ] ;;
   */e850-ov-*/hdmi.py) [ "$mode" != savedrollback ] ;;
  esac ;;
 umount)
  echo "undo $2"
  [ "$mode" != rollback ] && [ "$mode" != savedrollback ] ;;
 cut|sha256sum|cmp|readlink)
  if [ "$mode" = arm ];then qemu-aarch64-static "$NR/busybox" "$@";else command "$@";fi ;;
 *) echo unexpected "$1" >&2;exit 41 ;;
 esac
}
'''
 def trial(mode,want,binds,undos,rc=0):
  r=sp.run(['sh','-s','--',root,mode],input=stub+selected,text=True,capture_output=True,timeout=24)
  assert r.returncode==rc and r.stdout.count('bind ')==binds and r.stdout.count('undo ')==undos and want in r.stdout,(mode,r)
  print(mode,'ok',r.stdout.splitlines()[-1])
 ok='ISP modules selected'
 fallback='trial unit selected 4796ad7d'
 trial('arm',ok,2,0)
 trial('bind1',fallback,3,0)
 trial('bind2',fallback,4,1)
 trial('rollback','HOLD ISP trial rollback failed',2,1,78)
 cand=root/target[1:]/'platform'
 for name in manifest['platform']:
  f=cand/name;data=f.read_bytes();f.write_bytes(data+b'!')
  trial(name,fallback,2,0)
  f.write_bytes(data)
 link=cand/'startup.py';link.unlink();link.symlink_to(root/saved[1:]/'platform/startup.py')
 trial('symlink',fallback,2,0)
 trial('savedrollback','HOLD OV trial rollback failed',2,1,78)
 try:m['read_file'](link,manifest['platform']['startup.py'][1])
 except RuntimeError:pass
 else:raise AssertionError('followed a symlink')
 p0=root/'opt/e850-hdmi-init/startup.py';p0.write_bytes(b'unknown')
 trial('baseline','saved unit retained',0,0)
 print('complete',len(files),len(packed))
PY
```

### 개인 보존 및 재검사

WSL Ubuntu · SHA256 `dbf253b54b45a9e1a9be478f8dee139a9b81f0b677d7145ae2e3a12bdf6d657f`

```bash
set -eu
umask 077
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,os,json,tempfile
src=P('/tmp/e850-isp-package-d00kfg0q')
b=(src/'manifest.json').read_bytes()
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(b)=='3a642dbab2a68b1bec78c859dc94100a51327cd70c7405ce7315834269721a5b'
m=json.loads(b)['payload']
m['manifest.json']=[len(b),sha(b)]
assert set(m)=={p.name for p in src.iterdir()}
dst=P(tempfile.mkdtemp(prefix='e850-inactive-isp-pair-',dir=P.home()/'.local/share/e850-evidence'))
for name,(n,h) in m.items():
 p=src/name
 assert p.resolve()==p and p.stat().st_size==n and sha(p.read_bytes())==h
 with (dst/name).open('xb') as f:
  f.write(p.read_bytes());f.flush();os.fsync(f.fileno())
 assert sha((dst/name).read_bytes())==h
d=os.open(dst,os.O_DIRECTORY|os.O_RDONLY)
os.fsync(d);os.close(d)
print(dst.name,len(m))
PY
```

packtest2 → packtest · SHA256 `757d70483fda5c52cf4f57533aa1443abf0384ce7520872192bbca7ca3f71338`

```diff
--- packtest2
+++ packtest
@@ -6,4 +6,4 @@
 m=runpy.run_path('tools/boot-stabilization/e850-isp-boot-package.py')
-p=P('/tmp/e850-isp-package-d00kfg0q')
-manifest=json.loads(m['read_file'](p/'manifest.json','3a642dbab2a68b1bec78c859dc94100a51327cd70c7405ce7315834269721a5b'))
+p=P('/tmp/e850-isp-package-m4jruap_')
+manifest=json.loads(m['read_file'](p/'manifest.json','83e94e678b5c15663ac9644f5ae0fb901488f833a2131d989557a87ae0f3b1f7'))
 saved=manifest['source']
@@ -51,4 +51,2 @@
    emit(f+'/'+name if name=='hdmi.py' else dest+name,v)
- assert selected.count('hold "')==2 and 'exit 1' not in selected
- assert 'while :; do' in helper.split('hold() {',1)[1].split('recover()',1)[0]
  stub=r'''
@@ -59,3 +57,2 @@
 log() { echo "$*"; }
-hold() { echo "HOLD $*";exit 78; }
 bb() {
@@ -71,3 +68,2 @@
    */e850-isp-*/hdmi.py) [ "$mode" != bind2 ] && [ "$mode" != rollback ] ;;
-   */e850-ov-*/hdmi.py) [ "$mode" != savedrollback ] ;;
   esac ;;
@@ -75,3 +71,3 @@
   echo "undo $2"
-  [ "$mode" != rollback ] && [ "$mode" != savedrollback ] ;;
+  [ "$mode" != rollback ] ;;
  cut|sha256sum|cmp|readlink)
@@ -91,3 +87,3 @@
  trial('bind2',fallback,4,1)
- trial('rollback','HOLD ISP trial rollback failed',2,1,78)
+ trial('rollback','rollback failed',2,1,1)
  cand=root/target[1:]/'platform'
@@ -99,3 +95,2 @@
  trial('symlink',fallback,2,0)
- trial('savedrollback','HOLD OV trial rollback failed',2,1,78)
  try:m['read_file'](link,manifest['platform']['startup.py'][1])
```

### 13:47 KST 결과

한 번만 선택하는 ISP 모듈 패키지 3a642dba…를 준비했다. 다음은 보드의 기존 프로필과 대조 및 별도 비활성 배치다. 실제 ISP 미기동. b4fcab0 이후 WSL의 e850-inactive-isp-pair-rpkjujfz에 7개 저장·재검사. 시험용 initramfs 8f58b2a1113622321269ccfe73fb9fc181473ca2da73c8e2faa016d1f2c6041d, 2769564 B, CRC32 2e34bb99. 131개 레코드 중 bin/stage1-storage 한 곳과 플랫폼 계획 중 두 모듈의 길이·해시만 변경했다. 후보 서비스 5f83d801…, hdmi.py 2268d74b…, 계획 1da8c06b…. 초판 f65c19a1…의 13조건 중 롤백 자체가 실패하면 PID 1 종료 경로가 드러났다. R202 수정 후 ARM64 BusyBox 문법 및 확인 명령과 WSL 대역 소유권·마운트 14조건을 검사했다. 실제 부팅에는 아직 사용하지 않았다. 새 모듈에서는 기존 RAW 서비스의 ExecCondition이 일치하지 않으므로 보드의 기본 구성으로 돌아가야 기존 RAW 기능을 다시 사용할 수 있다.

### COM12의 실제 바인드와 시스템 파일 식별

WSL Ubuntu · SHA256 `cd95b7a14472c05ee379c2a1a4b4c22ffcd656ab3d7a0c998b51ec5ca1994be9`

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
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","d=/opt/e850-ov-4796ad7d/platform; for p in \"$d\"/*;do echo OBS=CUR:$(basename \"$p\"):$(stat -c %s.%a.%u.%g.%h \"$p\"):$(sha256sum \"$p\"|cut -c1-64);done;for f in /opt/e850-hdmi-init/startup.py /etc/systemd/system/e850-platform.service;do echo OBS=BIND:$(basename \"$f\"):$(findmnt -n -o TARGET --target \"$f\"):$(stat -c %s.%a.%u.%g.%h \"$f\"):$(sha256sum \"$f\"|cut -c1-64);done","for p in /opt/e850-camera/e850-camera.py /etc/systemd/system/e850-camera@.service /usr/local/libexec/e850-wlan-boot.py /opt/e850-platform/authorized;do echo OBS=SIZE:$p:$(stat -c %s.%a.%u.%g.%h \"$p\"):$(sha256sum \"$p\"|cut -c1-64);done; echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=IDLE:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=RAM:$(df -k --output=avail /dev/shm|tail -1|tr -d ' ');test ! -e /opt/e850-isp-32dcebb7-c46d27f2 && test ! -e /dev/shm/e850-isp-3a642dbab2a68b"]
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

### 현재 부팅에 한정한 일반 계정 SSH 전송 (send 대신 dry로 사전 검사)

WSL Ubuntu · SHA256 `213ca7dd34cade53afc99dcb8f20c3a89b80f961aeb26a97bd5fe098003d9951`

```bash
set -eu
python3 -I - send <<'PY'
from pathlib import Path as P
import hashlib,json,os,runpy,sys,tempfile,subprocess
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
d=P.home()/'.local/share/e850-evidence'
pkg=d/'e850-inactive-isp-pair-rpkjujfz'
manifest=(pkg/'manifest.json').read_bytes()
assert sha(manifest)=='3a642dbab2a68b1bec78c859dc94100a51327cd70c7405ce7315834269721a5b'
profile=json.loads(manifest)
ram='/dev/shm/e850-isp-3a642dbab2a68b'
dst=profile['target'];cur=profile['source']+'/platform'
assert dst=='/opt/e850-isp-32dcebb7-c46d27f2' and cur=='/opt/e850-ov-4796ad7d/platform'
report=(d/'e850-platform-obs-73e133875af8.json').read_bytes()
assert sha(report)=='9742deee9dae78134ae05b0029e13e7ddca67bb99cf5d969993f068076037840'
observed=json.loads(report)['details']
previous={key:[int(mode.split('.')[0]),h] for row in observed if row.startswith('CUR:') for _,key,mode,h in [row.split(':')]}
assert len(previous)==7 and all(previous[k]==profile['platform'][k] for k in ['startup.py','snapshot.ko','authorized'])
assert previous['e850-platform.service'][1]=='6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb'
assert 'FW:/lib/firmware' in observed
parts=profile['payload']
blob=b''
for key,(n,h) in parts.items():
 p=pkg/key
 assert p.resolve()==p and p.name==key and p.stat().st_size==n and sha(p.read_bytes())==h
 blob+=p.read_bytes()
assert len(parts)==6
import shlex
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(findmnt -n -o FSTYPE --target /dev/shm)" = tmpfs; test "$(df -k --output=avail /dev/shm|tail -1)" -gt 32768; '
cmd+='set -- /sys/class/thermal/thermal_zone[0-9]*;test "$#" = 3; for f in "$@";do test "$(cat "$f/mode")" = enabled; t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 11;done; '
cmd+='mkdir -m700 '+ram+'; cd '+ram+'; '
for key,(n,h) in parts.items():
 assert shlex.quote(key)==key
 cmd+=f'head -c {n} > {key}; test "$(sha256sum {key}|cut -c1-64)" = {h}; '
cmd+='for f in "$@";do t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 12;done; echo ISP_RAM_CHECKED'
subprocess.run(['sh','-n','-c',cmd],check=True)
print('input',len(blob),sha(blob),len(cmd))
if sys.argv[1]=='dry':sys.exit()
assert sys.argv[1]=='send'
import subprocess as s
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout

actual=ssh(cmd,blob)
assert actual.strip()==b'ISP_RAM_CHECKED'
print(actual.decode().strip())
PY
```

### 13:49 KST 결과

기동 프로필 7개와 서비스·HDMI의 실제 바인드가 일치했다. 설치 전 일반 계정 SSH로 비활성 입력을 RAM에 전송한다. COM12 3/3 RC0 e850-platform-obs-73e133875af8.json 9742deee9dae78134ae05b0029e13e7ddca67bb99cf5d969993f068076037840. 44/44/43°C, /dev/shm 1873060 KiB, FW 경로 /lib/firmware. 기존 카메라 서비스 99f06b4c…와 호스트 파일 일치. WSL에서 입력 6개 10520818 B의 길이·SHA256, 부팅 식별자, 셸 구문과 대상 경로를 확인했다. Boot 서비스와 펌웨어는 실행하지 않는다.

### 설치기의 입력 변조·배치·실패 후 선택 차단 검사

WSL Ubuntu · SHA256 `a52fb1957919ee16e9c0e5a93d3a5b21fa1c1ea04685099969ffc4780e8d85d3`

```bash
set -eu
python3 -I -B - <<'PY'
from pathlib import Path as P
import hashlib,json,os,runpy,sys,tempfile,subprocess
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
d=P.home()/'.local/share/e850-evidence'
pkg=d/'e850-inactive-isp-pair-rpkjujfz'
manifest=(pkg/'manifest.json').read_bytes()
assert sha(manifest)=='3a642dbab2a68b1bec78c859dc94100a51327cd70c7405ce7315834269721a5b'
profile=json.loads(manifest)
ram='/dev/shm/e850-isp-3a642dbab2a68b'
dst=profile['target'];cur=profile['source']+'/platform'
assert dst=='/opt/e850-isp-32dcebb7-c46d27f2' and cur=='/opt/e850-ov-4796ad7d/platform'
report=(d/'e850-platform-obs-73e133875af8.json').read_bytes()
assert sha(report)=='9742deee9dae78134ae05b0029e13e7ddca67bb99cf5d969993f068076037840'
observed=json.loads(report)['details']
previous={key:[int(mode.split('.')[0]),h] for row in observed if row.startswith('CUR:') for _,key,mode,h in [row.split(':')]}
assert len(previous)==7 and all(previous[k]==profile['platform'][k] for k in ['startup.py','snapshot.ko','authorized'])
assert previous['e850-platform.service'][1]=='6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb'
assert 'FW:/lib/firmware' in observed
parts=profile['payload']
blob=b''
for key,(n,h) in parts.items():
 p=pkg/key
 assert p.resolve()==p and p.name==key and p.stat().st_size==n and sha(p.read_bytes())==h
 blob+=p.read_bytes()
assert len(parts)==6
assert sha(blob)=='9dc80562061e95d7f31379a421fb5f4137c267696beed31c0057b4b31255802e'
files={'platform/'+k:v for k,v in profile['platform'].items() if k!='authorized'}
files.update({k:parts[k] for k in ['hdmi.py','trial-initramfs.cpio.gz']})
sources={k:(cur if P(k).name in ['startup.py','snapshot.ko'] else ram)+'/'+P(k).name for k in files}
stage=P('tools/boot-stabilization/e850-isp-stage.py').read_text()
assert sha(stage.encode())=='48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'
stage=stage[:stage.index('orig=P(')]+f'orig=P({cur!r})\ndst=P({dst!r})\ntmp=P({ram!r})\nfiles={files!r}\nsources={sources!r}\nprevious={previous!r}\n'+stage[stage.index('def verify():'):]
def change(a,b):
 global stage
 assert stage.count(a)==1,a
 stage=stage.replace(a,b)
change('a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a',boot)
change("st.st_nlink==(2 if p==orig/'fimc-is.ko' else 1)","st.st_nlink==1")
a=stage.index(" checked(orig/'startup.py'")
b=stage.index(" ops=runpy.run_path",a)
stage=stage[:a]+r'''
 need(sha(read('/proc/sys/kernel/random/boot_id').encode())=='@BOOT@','boot changed')
 need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','fw search')
 need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status')=='suspended','sensor')
 need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')
 need(set(p.name for p in orig.iterdir())==set(previous),'original inventory')
 for key,(n,h) in previous.items():
  owned(orig/key);checked(orig/key,h,n)
 need((orig/'e850-platform.service').samefile('/etc/systemd/system/e850-platform.service'),'unit')
 need((orig.parent/'hdmi.py').samefile('/opt/e850-hdmi-init/startup.py'),'HDMI')
 checked(orig.parent/'hdmi.py','5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7',27508)
 checked(P('/opt/e850-camera/e850-camera.py'),'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',18384)
 checked(P('/usr/local/libexec/e850-wlan-boot.py'),'07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074',15072)
 root=P('/boot/e850-r3-tmu-trial')
 need(sha((root/'trial-initramfs.cpio.gz').read_bytes())=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643','boot image')
 need(sha((root/'ov5647.dtb').read_bytes())=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af','dtb')
 for name in ('e850-platform','e850-hdmi-init','e850-camera@e850'):
  need(s.check_output(['systemctl','is-active',name],text=True,timeout=6).strip()=='active',name)
'''.replace('@BOOT@',boot)+stage[b:]
change('checked(tmp/k,h,n)','checked(P(sources[k]),h,n)')
change(' dst.mkdir(mode=0o700)'," dst.mkdir(mode=0o700)\n (dst/'platform').mkdir(mode=0o700)")
change('for key,b in inputs.items():write(key,b)',"for key,b in inputs.items():\n  ops['temps']();write(key,b)")
change("syncdir(dst);syncdir(dst.parent)","syncdir(dst/'platform');syncdir(dst);syncdir(dst.parent)")
for k in ['startup.py','fimc-is.ko','is-cis-ov5647.ko']:
 change("dst/'"+k+"'","dst/'platform/"+k+"'")
change("write('authorized',auth);syncdir(dst)","write('platform/authorized',auth);syncdir(dst/'platform')")
change("set(p.name for p in dst.iterdir())==set(files)|{'authorized'}","{str(p.relative_to(dst)) for p in dst.rglob('*')}==set(files)|{'platform','platform/authorized'}")
compile(stage,'stage','exec')
assert not any(t in stage for t in ['--activate','rmmod','insmod','modprobe','reboot','poweroff','saveenv','55000'])
assert stage.index('ops=verify()')<stage.index('dst.mkdir(')<stage.index('new=runpy.run_path')<stage.index("write('platform/authorized'")
print('ROOT_STAGE',len(stage),sha(stage.encode()))
from types import SimpleNamespace as NS
real=dict(paths=[])
assert sha(stage.encode())=='1a40497745fdc2194af3767f557784c16d717ab5381a11277fd965223a6f984f'
for case in ['ok','hash','link','partial','selection','occupied','thermal']:
 with tempfile.TemporaryDirectory() as dtmp:
  f=P(dtmp)
  env={'__name__':'fixture'}
  exec(stage,env)
  source=f/'ram';source.mkdir(mode=0o700)
  orig=f/'existing';orig.mkdir(mode=0o700)
  env.update(tmp=source,orig=orig,dst=f/'separate')
  new=env['dst']
  if case=='occupied':new.mkdir()
  byname={'startup.py':P('/tmp/e850-temp-dnr86irx/p2'),'snapshot.ko':P('/tmp/e850-tmu-cuE5LLae/snapshot.ko')}
  for name,(n,h) in files.items():
   k=P(name).name
   local=(orig if k in byname else source)/k
   content=byname.get(k,pkg/k).read_bytes()
   assert len(content)==n and sha(content)==h
   if case=='link' and k=='fimc-is.ko':local.symlink_to(pkg/k)
   else:local.write_bytes(content+(b'x' if case=='hash' and k=='hdmi.py' else b''))
   env['sources'][name]=str(local)
  auth=b'E850-APPROVED-COLD-TRIAL\n'
  (orig/'authorized').write_bytes(auth)
  def check_owner(p):
   assert p.resolve()==p and p.stat().st_uid==os.getuid() and not (p.stat().st_mode&0o022)
  def sample():
   if case=='thermal':raise RuntimeError('temperature')
   return {}
  def load(path):
   assert P(path)==new/'platform/startup.py' and sha(P(path).read_bytes())==previous['startup.py'][1]
   def state(activate):assert activate is False
   def paths():
    if case=='partial':raise RuntimeError('preflight')
    q=json.loads((new/'platform/startup-plan.json').read_text())
    v={row['name']:new/'platform'/row['path'] for row in q['modules']}
    assert len(v)==21
    if case=='selection':v['fimc_is']=orig/'fimc-is.ko'
    return v
   return dict(state=state,dt_preflight=lambda:None,files=paths,live=lambda n:True,PLAN={'baseline':['ems']})
  env.update(owned=check_owner,verify=lambda:dict(temps=sample),runpy=NS(run_path=load),time=NS(sleep=lambda t:None))
  try:env['main']()
  except (OSError,RuntimeError) as exc:
   assert case!='ok' and not (new/'platform/authorized').exists()
   print(case,type(exc).__name__,str(exc)[:25])
  else:
   assert case=='ok' and (new/'platform/authorized').read_bytes()==auth
   assert {str(p.relative_to(new)) for p in new.rglob('*')}==set(files)|{'platform','platform/authorized'}
  assert (orig/'authorized').read_bytes()==auth
PY
```

### 실제 기동 파일을 그대로 둔 COM12 별도 배치와 읽기 대조

WSL Ubuntu · SHA256 `6807680893c76d370c9aa0e5580b5294792db655c8834b29a1ea2c8a2b2e9fdd`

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
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
import hashlib,json,os,runpy,sys,tempfile,subprocess
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
d=P.home()/'.local/share/e850-evidence'
pkg=d/'e850-inactive-isp-pair-rpkjujfz'
manifest=(pkg/'manifest.json').read_bytes()
assert sha(manifest)=='3a642dbab2a68b1bec78c859dc94100a51327cd70c7405ce7315834269721a5b'
profile=json.loads(manifest)
ram='/dev/shm/e850-isp-3a642dbab2a68b'
dst=profile['target'];cur=profile['source']+'/platform'
assert dst=='/opt/e850-isp-32dcebb7-c46d27f2' and cur=='/opt/e850-ov-4796ad7d/platform'
report=(d/'e850-platform-obs-73e133875af8.json').read_bytes()
assert sha(report)=='9742deee9dae78134ae05b0029e13e7ddca67bb99cf5d969993f068076037840'
observed=json.loads(report)['details']
previous={key:[int(mode.split('.')[0]),h] for row in observed if row.startswith('CUR:') for _,key,mode,h in [row.split(':')]}
assert len(previous)==7 and all(previous[k]==profile['platform'][k] for k in ['startup.py','snapshot.ko','authorized'])
assert previous['e850-platform.service'][1]=='6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb'
assert 'FW:/lib/firmware' in observed
parts=profile['payload']
blob=b''
for key,(n,h) in parts.items():
 p=pkg/key
 assert p.resolve()==p and p.name==key and p.stat().st_size==n and sha(p.read_bytes())==h
 blob+=p.read_bytes()
assert len(parts)==6
assert sha(blob)=='9dc80562061e95d7f31379a421fb5f4137c267696beed31c0057b4b31255802e'
files={'platform/'+k:v for k,v in profile['platform'].items() if k!='authorized'}
files.update({k:parts[k] for k in ['hdmi.py','trial-initramfs.cpio.gz']})
sources={k:(cur if P(k).name in ['startup.py','snapshot.ko'] else ram)+'/'+P(k).name for k in files}
stage=P('tools/boot-stabilization/e850-isp-stage.py').read_text()
assert sha(stage.encode())=='48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'
stage=stage[:stage.index('orig=P(')]+f'orig=P({cur!r})\ndst=P({dst!r})\ntmp=P({ram!r})\nfiles={files!r}\nsources={sources!r}\nprevious={previous!r}\n'+stage[stage.index('def verify():'):]
def change(a,b):
 global stage
 assert stage.count(a)==1,a
 stage=stage.replace(a,b)
change('a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a',boot)
change("st.st_nlink==(2 if p==orig/'fimc-is.ko' else 1)","st.st_nlink==1")
a=stage.index(" checked(orig/'startup.py'")
b=stage.index(" ops=runpy.run_path",a)
stage=stage[:a]+r'''
 need(sha(read('/proc/sys/kernel/random/boot_id').encode())=='@BOOT@','boot changed')
 need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','fw search')
 need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status')=='suspended','sensor')
 need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')
 need(set(p.name for p in orig.iterdir())==set(previous),'original inventory')
 for key,(n,h) in previous.items():
  owned(orig/key);checked(orig/key,h,n)
 need((orig/'e850-platform.service').samefile('/etc/systemd/system/e850-platform.service'),'unit')
 need((orig.parent/'hdmi.py').samefile('/opt/e850-hdmi-init/startup.py'),'HDMI')
 checked(orig.parent/'hdmi.py','5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7',27508)
 checked(P('/opt/e850-camera/e850-camera.py'),'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',18384)
 checked(P('/usr/local/libexec/e850-wlan-boot.py'),'07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074',15072)
 root=P('/boot/e850-r3-tmu-trial')
 need(sha((root/'trial-initramfs.cpio.gz').read_bytes())=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643','boot image')
 need(sha((root/'ov5647.dtb').read_bytes())=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af','dtb')
 for name in ('e850-platform','e850-hdmi-init','e850-camera@e850'):
  need(s.check_output(['systemctl','is-active',name],text=True,timeout=6).strip()=='active',name)
'''.replace('@BOOT@',boot)+stage[b:]
change('checked(tmp/k,h,n)','checked(P(sources[k]),h,n)')
change(' dst.mkdir(mode=0o700)'," dst.mkdir(mode=0o700)\n (dst/'platform').mkdir(mode=0o700)")
change('for key,b in inputs.items():write(key,b)',"for key,b in inputs.items():\n  ops['temps']();write(key,b)")
change("syncdir(dst);syncdir(dst.parent)","syncdir(dst/'platform');syncdir(dst);syncdir(dst.parent)")
for k in ['startup.py','fimc-is.ko','is-cis-ov5647.ko']:
 change("dst/'"+k+"'","dst/'platform/"+k+"'")
change("write('authorized',auth);syncdir(dst)","write('platform/authorized',auth);syncdir(dst/'platform')")
change("set(p.name for p in dst.iterdir())==set(files)|{'authorized'}","{str(p.relative_to(dst)) for p in dst.rglob('*')}==set(files)|{'platform','platform/authorized'}")
compile(stage,'stage','exec')
assert not any(t in stage for t in ['--activate','rmmod','insmod','modprobe','reboot','poweroff','saveenv','55000'])
assert stage.index('ops=verify()')<stage.index('dst.mkdir(')<stage.index('new=runpy.run_path')<stage.index("write('platform/authorized'")
print('ROOT_STAGE',len(stage),sha(stage.encode()))
import gzip,base64
raw=stage.encode()
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-pair-'+token+'/stage.py'
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {sha(raw)} && systemd-run --unit=e850-isp-stage-{token} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src}')
print('UNIT',token)
job='e850-isp-stage-'+token
assert sha(raw)=='1a40497745fdc2194af3767f557784c16d717ab5381a11277fd965223a6f984f'
extra.extend(['for i in 1 2 3 4 5;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*3)
extra.append("journalctl -b -u "+job+" -o cat --no-pager|grep -E '^ISP_ROOT|^STAGE_STOP|Error|^TMU'|tail -6|cut -c1-120|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show "+job+" -p ExecMainStatus --value);if test -f "+dst+"/platform/authorized; then echo OBS=AUTH:$(sha256sum "+dst+"/platform/authorized|cut -c1-64);fi")
extra.append('for p in '+dst+'/* '+dst+'/platform/*;do if test -f "$p";then echo OBS=INST:$(basename "$p"):$(sha256sum "$p"|cut -c1-64);fi;done;echo OBS=OS:$(systemctl is-system-running);echo OBS=EXT4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LOAD:$(sha256sum /sys/module/fimc_is/notes/.note.gnu.build-id|cut -c1-64)')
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
expect={P(k).name:h for k,(n,h) in files.items()}
expect['authorized']=previous['authorized'][1]
actual={k:h for row in res['details'] if row.startswith('INST:') for _,k,h in [row.split(':')]}
assert expect==actual
assert set(['JOB:ISP_ROOT_STAGE_PASS_21_NO_LOAD','EXT4:0','OS:running','AUTH:'+previous['authorized'][1],'LOAD:a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2']).issubset(res['details'])
print("HELD_NO_ACTIVATION",len(actual))
PY
```

### 13:51 KST 결과

일반 계정 SSH로 /dev/shm의 입력 6개 전송·읽기 대조 완료. 기존 배치기의 새 프로필 경로와 선택 차단 7조건 확인 후 /opt 별도 경로를 준비한다. fbbe2bd 이후 10520818 B 9dc80562061e95d7f31379a421fb5f4137c267696beed31c0057b4b31255802e. 보드 ISP_RAM_CHECKED. e850-isp-stage.py 48c1199d…에서 파생된 7109 B 1a40497745fdc2194af3767f557784c16d717ab5381a11277fd965223a6f984f는 프로필 7개·현행 서비스·기동 파일·TMU·저장 상태를 검증하고 후보만 작성한다. startup.py의 state(False)·dt_preflight·files 21개 선확인 뒤에만 후보 authorized 작성. WSL 실제 파일과 모의 소유권·시스템·커널 의존성 조건에서 정상, 변조, 심볼릭 링크, 중단, 잘못된 모듈 경로, 기존 경로, 온도 실패 총 7건을 확인했다. COM12 dry 16줄 최대 910 B. 이 시점까지 실물 쓰기는 RAM만 완료했다.

### 13:52 KST 결과

실물 6e17c2ff…에서 /opt/e850-isp-32dcebb7-c46d27f2의 비활성 파일 9개와 플랫폼 모듈 21개 검사 통과. 다음은 UART 1회 선택과 부팅 전 점검이다. 현재 부팅은 기존 RAW다. 873a5df 이후 COM12 16/16 RC0, e850-platform-obs-3f17cc10b54c.json 97f2fcf6fa7eff2e471180ab8791d1bbc6bfbe4452de12866140ad71535e5b87. TMU 최대 49°C, ISP_ROOT_STAGE_PASS_21_NO_LOAD, HELD_NO_ACTIVATION 9. 기존 플랫폼의 startup.py·snapshot.ko·authorized는 검증 후 사본을 사용했다. 서비스, HDMI, 두 카메라 모듈과 계획, 시험용 initramfs를 포함해 전부 읽기 대조했다. systemd running, ext4 오류 0, 실제 fimc_is note SHA256 a853f7f2… 불변. 펌웨어·setfile 활성화와 부팅 변경, 장치 열기, ISP 촬영 미실시. 원본은 비공개 WSL, Library 미연결.

### FTDI 시험본 로드 명령과 과거 로그 대조 (replay10b)

WSL Ubuntu · SHA256 `9ec73224442d0e454d6aaf534ef5087da2298aee74e60de2a3453ebad7b9d25b`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'DRY'
from pathlib import Path
import hashlib,re,sys
from pathlib import Path
import sys,runpy,inspect,re,hashlib
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import types
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
g=ns['acm_external_start'].__globals__.copy()
assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','f004e89e')}
lan=inspect.getsource(ns['lan_supply_edit'])
start=lan.index("    verify('regulator-name', 'vmmc')")
end=lan.index("    verify('regulator-name', 'vdd_lan')")
lan=lan[:start]+lan[end:]
assert 'fdt set' not in lan and 'regulator-always-on' in lan
exec(lan,g)
import zlib,json
private=Path.home()/'.local/share/e850-evidence'
package=private/'e850-inactive-isp-pair-rpkjujfz'
candidate=package/'trial-initramfs.cpio.gz'
firm=private/'e850-early-pair-ct54k0_e/candidate/ov5647.dtb'
image=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
def checked_payload(candidate):
 data=candidate.read_bytes()
 assert candidate.resolve()==candidate and len(data)==2769564
 assert hashlib.sha256(data).hexdigest()=='8f58b2a1113622321269ccfe73fb9fc181473ca2da73c8e2faa016d1f2c6041d' and zlib.crc32(data)==0x2e34bb99
 return data
checked_payload(candidate)
assert len(image.read_bytes())==46926148 and zlib.crc32(image.read_bytes())==0x7ab0f2cf
assert hashlib.sha256(firm.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af' and zlib.crc32(firm.read_bytes())==0xa9438ca7
mani=(package/'manifest.json').read_bytes()
assert hashlib.sha256(mani).hexdigest()=='3a642dbab2a68b1bec78c859dc94100a51327cd70c7405ce7315834269721a5b'
alt=json.loads(mani)['target']+'/'
assert alt=='/opt/e850-isp-32dcebb7-c46d27f2/'
def replace_one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
loader=inspect.getsource(ns['i2c_loaded'])
loader=replace_one(loader,'    for addr,name,n,crc in files:',"""    need(pair=='ports' and lan_supply and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'a9438ca7'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'f004e89e')), 'scoped boot inputs')
    files=files[:2]+((0x8c300000,'trial-initramfs.cpio.gz',2769564,'2e34bb99'),)
    for addr,name,n,crc in files:""")
loader=replace_one(loader,"        text=a.command(fd,f'ext4load", """        if name=='trial-initramfs.cpio.gz':path='"""+alt+"""'+name
        text=a.command(fd,f'ext4load""")
loader=replace_one(loader,"        a.note('LAN9514_RAM_FDT_READBACK_PASS' if lan_supply else 'ITMON_PEER_CRC_AND_FDT_PASS '+pair)\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","        a.note('ISP_MODULES_BOOT_CRC_AND_FDT_PASS')\n        return 'booti 0x80000000 0x8c300000:0x2a429c 0x8c000000'")
exec(loader,g)
assert g['i2c_loaded'].__globals__['lan_supply_edit'] is g['lan_supply_edit']
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
trial=(Path.home()/'.local/share/e850-evidence/e850-fit-boot-oquzep4j/session.log').read_bytes()
assert hashlib.sha256(trial).hexdigest()=='973b5119c84d3f73adab1a81ae2e9a79dca48715231f1d490bfa12a8dd9794a4'
text=trial.decode(errors='replace').replace('\r','')
parts=text.split('[HOST] U-Boot: ')[1:]
first=next(i for i,v in enumerate(parts) if v.startswith('ext4load mmc 0:18 80000000 '))
last=max(i for i,v in enumerate(parts[first:],first) if v.startswith('fdt header\n'))
records=parts[first:last+1]
old='/boot/e850-ov-ready-30f86673/'
active='/boot/e850-r3-tmu-trial/'
assert sum(s.startswith('ext4load') and old in s for s in records)==2
# Remap only the explicit trial file, its count, its CRC range and the active DTB path.
def mapped(s):
 assert 'saveenv' not in s.split('\n')[0]
 if s.startswith('ext4load mmc 0:18 8c300000 '):
  return s.replace(old,alt).replace('2764600 bytes read','2769564 bytes read')
 if s.startswith('crc32 8c300000 '):
  return s.replace('2a2f38','2a429c').replace('8c5a2f37','8c5a429b').replace('f004e89e','2e34bb99')
 return s
assert sum(r.count('f004e89e') for r in records)==1
records=[mapped(s) for s in records]
assert 'f004e89e' not in ''.join(records) and sum(r.count('2e34bb99') for r in records)==1
assert max(len(s.split('\n')[0]) for s in records)<1024
key=re.match(r"setenv r([0-9a-f]{4})0 '",records[6])[1]
from unittest.mock import patch
def replay(rows):
 pending=list(rows)
 def read(fd,line,*args,**kw):
  assert fd is None and 'saveenv' not in line and 'fdt set' not in line
  actual,reply=pending.pop(0).split('\n',1)
  assert actual.replace(old,active)==line,(len(pending),actual.split()[0],line.split()[0])
  assert '\n=> ' in reply
  return reply.replace(old,active).split('\n=> ',1)[0]+'\n=> '
 sim=types.SimpleNamespace(read_env_value=a.read_env_value,command=read,check_crc=a.check_crc,verify_header=a.verify_header,note=lambda _:None)
 with patch.object(integration,'os',types.SimpleNamespace(urandom=lambda n:bytes.fromhex(key) if n==2 else None)):
  out=g['i2c_loaded'](sim,None,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert not pending and out=='booti 0x80000000 0x8c300000:0x2a429c 0x8c000000'
replay(records)
print('RAM_REPLAY',len(records),flush=True)
for crc in ('7ab0f2cf','a9438ca7','2e34bb99'):
 assert sum(s.count(crc) for s in records)==1
 try:replay([s.replace(crc,'8a763079') for s in records])
 except RuntimeError as ex:assert 'CRC/range mismatch' in str(ex)
 else:raise AssertionError('CRC mismatch')
for a1,b1 in [('2769564 bytes read','2764600 bytes read'),('8c5a429b','8c5a2f37'),(alt,'/boot/bad-input/')]:
 failrows=[s.replace(a1,b1) for s in records]
 assert failrows!=records
 try:replay(failrows)
 except (RuntimeError,AssertionError):pass
 else:raise AssertionError('incorrect boot source, size or range')
print('REJECT 6/6')
DRY
```

### COM12에서 종료 전 조건과 부팅 로그 시작점 읽기

WSL Ubuntu · SHA256 `dfcb75031818bf77bc049dc81504e5a643a494751aad9010b8e0de22c0267805`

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
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for p in /run/e850-platform-startup.kmsg /run/e850-pair-3f17cc10b54c/stage.py /usr/local/libexec/e850-power.py /opt/e850-camera/e850-power.py;do if test -f \"$p\";then echo OBS=ANCHOR:$p:$(stat -c %s.%a.%u.%g.%h \"$p\"):$(sha256sum \"$p\"|cut -c1-64);fi;done;echo OBS=LAST:$(tail -c2000 /run/e850-platform-startup.kmsg|grep -E '^[0-9]+,[0-9]+,[0-9]+,'|tail -1|cut -d, -f2);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=AUTH_FILES:$(test -f /run/e850-camera-startup.kmsg && echo 2||echo 1)","echo OBS=WHO:$(who|awk '{print $2}'|tr -c 'a-zA-Z0-9/.' '_');echo OBS=SESS:$(loginctl list-sessions --no-legend --no-pager|wc -l);echo OBS=JOBS:$(systemctl list-jobs --no-legend --no-pager|wc -l);echo OBS=INHIBIT:$(systemd-inhibit --list --no-legend --no-pager|wc -l);echo OBS=CAM:$(test -e /run/e850-camera/latest && echo ACTIVE ||echo IDLE);echo OBS=BUSY:$(ps -eo comm=|grep -Ec '^(apt|dpkg|dd|rsync|scp|make|vi|vim|nano|mousepad|gedit|emacs|code|firefox|chromium|libreoffice|minicom|screen|sftp-server)$'||true);echo OBS=DEFER:$(wc -l </sys/kernel/debug/devices_deferred)","for u in e850-platform e850-wifi e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850 e850-poweroff.socket;do echo OBS=UNIT:$u:$(systemctl is-active \"$u\");done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=BOOTENV:$(head -c131072 /dev/mmcblk0boot1|sha256sum|cut -c1-64);echo OBS=BOOTRO:$(cat /sys/block/mmcblk0boot1/force_ro);echo OBS=KINFO:$(test -L /sys/bus/platform/devices/debug-kinfo/driver && echo present||echo absent)"]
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

replay10b → replay10 · SHA256 `3d55596355b13424ac06c9c56ea35b68da802026b9e55eeac4b72d5445101959`

```diff
--- replay10b
+++ replay10
@@ -70,7 +70,5 @@
  if s.startswith('crc32 8c300000 '):
-  return s.replace('2a2f38','2a429c').replace('8c5a2f37','8c5a429b').replace('f004e89e','2e34bb99')
+  return s.replace('2a2f38','2a429c').replace('8c5a2f37','8c5a429b').replace('2e34bb99','2e34bb99')
  return s
-assert sum(r.count('f004e89e') for r in records)==1
 records=[mapped(s) for s in records]
-assert 'f004e89e' not in ''.join(records) and sum(r.count('2e34bb99') for r in records)==1
 assert max(len(s.split('\n')[0]) for s in records)<1024
@@ -92,3 +90,3 @@
 print('RAM_REPLAY',len(records),flush=True)
-for crc in ('7ab0f2cf','a9438ca7','2e34bb99'):
+for crc in ('7ab0f2cf','a9438ca7','f004e89e'):
  assert sum(s.count(crc) for s in records)==1
```

### 13:56 KST 결과

UART 명령 65개 기록 재생과 잘못된 입력 6개 거부 통과. 다음은 실제 사용 중인 세션과 기동 로그의 연속성을 대조한다. 아직 재부팅하지 않았다. 6e7be5d 이후 WSL FTDI 0403:6001이 Attached, /dev/ttyUSB0 확인. COM12와 독립이다. 재생 대역에서 CRC 치환 오류가 났으며 R203으로 구분했다. 저장 환경 01b99e84…, Image-r3 CRC 7ab0f2cf와 DTB a9438ca7 유지. 시험 initramfs는 /opt/e850-isp-32dcebb7-c46d27f2/trial-initramfs.cpio.gz, 0x8c300000~0x8c5a429b, 2769564 B, CRC 2e34bb99. 저장 환경을 수정하지 않는 명령을 재생했다. 원본 973b5119…의 저장 파일 응답만 대역으로 치환했다. 실물 UART 송신은 없었다. COM12 읽기 전용 dry 4줄 최대 927 B.

### 실제 감시기와 부팅 기록을 사용한 오류·연속성 검사

WSL Ubuntu · SHA256 `928bcd016e335d835cf5b47ac0a2c100edcd08e25939eaeb86aedb4c81992012`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,re
def digest(b):return hashlib.sha256(b).hexdigest()
src=P('tools/boot-stabilization/e850-isp-trial-reboot.py')
assert digest(src.read_bytes())=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
pr=src.read_text()
def change(a,b):
 global pr
 assert pr.count(a)==1,a
 pr=pr.replace(a,b)
def apart(a,b,part):
 global pr
 assert pr.count(a)==pr.count(b)==1
 i=pr.index(a);j=pr.index(b,i)
 pr=pr[:i]+part+pr[j:]
apart('def session_check(', 'def main(limit):','')
apart(' need(os.isatty(0)', ' for name,n,h in [',r""" need(os.getppid()==1 and os.geteuid()==0,'systemd')
 need(len(sys.argv)==4 and sys.argv[1] in ('check','restart') and sys.argv[2]=='@BOOT@','args')
 need(sha(read('/proc/sys/kernel/random/boot_id').encode())==sys.argv[2],'stale')
 import runpy,shutil
 path=P('/run/e850-pair-3f17cc10b54c/stage.py')
 need(path.resolve(strict=True)==path and path.stat().st_uid==0 and path.stat().st_mode&0o777==0o600,'stage source')
 code=path.read_bytes()
 need(sha(code)=='1a40497745fdc2194af3767f557784c16d717ab5381a11277fd965223a6f984f','stage content')
 g={'__name__':'preboot'}
 exec(compile(code,'verified_stage','exec'),g)
 ops=g['verify']()
 dst=g['dst']
 g['owned'](dst);g['owned'](dst/'platform')
 need({str(p.relative_to(dst)) for p in dst.rglob('*')}==set(g['files'])|{'platform','platform/authorized'},'profile inventory')
 for k,(n,h) in g['files'].items():
  g['owned'](dst/k);g['checked'](dst/k,h,n)
 g['owned'](dst/'platform/authorized')
 g['checked'](dst/'platform/authorized',g['previous']['authorized'][1],25)
 need((dst/'platform/authorized').read_bytes()==(g['orig']/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\n','auth')
 need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')
 camera=P('/opt/e850-camera/e850-camera.py')
 g['owned'](camera)
 data=g['checked'](camera,'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',18384)
 g={'__name__':'monitor','__file__':str(camera)}
 exec(compile(data,str(camera),'exec'),g)
 g['idle']()
 report('STAGE_AUTHENTICATED')
""".replace('@BOOT@','6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'))
change('e850-r3-tmu-trial/ov5647.dtb','e850-ov-ready-30f86673/ov5647.dtb')
change('e850-r3-tmu-trial/trial-initramfs.cpio.gz','e850-ov-ready-30f86673/trial-initramfs.cpio.gz')
change("report(session_check(sys.argv[4],os.ttyname(0),sudo_terminals(),cmd('who')))",r"""need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other session')
  need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')
  g['idle']()
  need(not os.path.lexists('/run/e850-camera/latest'),'active capture')
  need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','links')
  for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-camera@e850','e850-camera-icon@e850','e850-poweroff.socket']:
   need(cmd('systemctl','is-active',unit)=='active','unit '+unit)""")
apart(" need(sha(prefix)==", " for _ in range(3):",r""" need(sha(prefix)=='ce2f6275d8345a28e8afa3136f928b83e66eeeead0731442359f28bd699883a9','startup')
 need(not P('/run/e850-camera-startup.kmsg').exists(),'secondary prefix')
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 os.lseek(fd,0,0)
 class Watch(g['Monitor']):
  def inspect(self,record,collect):
   super().inspect(record,collect)
   if self.last>2026:
    txt=record.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace')
    need(not (ops['FAULT'].search(txt) and not ops['BENIGN'].search(txt)),'kernel '+str(self.last))
    need(not re.search(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory',txt,re.I),'fault '+str(self.last))
 mon=Watch(fd)
 mon.attach()
 need(mon.last>=2026,'short kmsg')
 def drain():mon.drain(False)
 drain()
""")
change(" report('ORDERLY_REBOOT_REQUEST '+str(last))",""" idle()
 drain()
 need(time.monotonic()<limit,'deadline')
 if sys.argv[1]=='check':
  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return
 report('ORDERLY_REBOOT_REQUEST '+str(mon.last))""")
pr=pr.split("if __name__=='__main__':")[0]+"""if __name__=='__main__':
 try:main(float(sys.argv[3]))
 except Exception as exc:
  why=str(exc) if type(exc)==RuntimeError and re.fullmatch('[a-zA-Z0-9_.: -]+',str(exc)) else type(exc).__name__
  report('TRIAL_STOP '+why[:100])
  raise
"""
change("syslog.openlog('e850-isp-trial')","syslog.openlog('e850-isp-pair')")
assert pr.count("s.run(['systemctl','reboot']")==1 and pr.index("if sys.argv[1]=='check'")<pr.index("s.run(['systemctl','reboot']")
assert not any(x in pr for x in ("'systemctl','poweroff'",'--activate','saveenv','rmmod','insmod'))
compile(pr,'pair-boot','exec')
print('TARGET',len(pr),digest(pr.encode()))
import json,os,types,subprocess as sp
from unittest.mock import patch
d=P.home()/'.local/share/e850-evidence'
raw=(d/'e850-current-kmsg-w4fv9gun').read_bytes()
assert len(re.findall(rb'(?m)^\d+,\d+,\d+,[^;\n]+;',raw))==1999
raw+=b''.join(f'6,{n},33,-;fixture-change\n'.encode() for n in range(1999,2027))
cam={'__name__':'test'}
data=sp.check_output(['git','show','14f5cc0:tools/desktop/e850-camera.py'])
assert digest(data)=='287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9'
exec(compile(data,'camera','exec'),cam)
cam['thermal']=lambda:44000
plan=json.loads((d/'e850-vga-txg9pzwh/startup-plan.json').read_text())
ns={'__name__':'test'}
exec(pr,ns)
ns.update(g=cam,ops={'FAULT':re.compile(plan['fault'],re.I),'BENIGN':re.compile(plan['benign'])})
exec("def trial():\n fd=1\n"+pr[pr.index(' class Watch'):pr.index(" for _ in range(3):")]+" return mon.last",ns)
for msg in (b'wlbt: slsi_rx_debug: WF_FW_INFO',b'itmon timeout',b'Kernel panic',b'Internal error: Oops:',b'EXT4-fs error',b'CSIS overlapped',b'gap',b'no_overlap'):
 rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
 it=iter((rows[-3:] if msg!=b'no_overlap' else [])+[b'6,'+(b'2028' if msg==b'gap' else b'2027')+b',34,-;'+msg+b'\n'])
 def read(*_):
  b=next(it,None)
  if b is None:raise BlockingIOError()
  return b
 with patch.object(P,'exists',return_value=False),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(raw))),patch.object(P,'read_bytes',return_value=raw),patch.object(os,'read',read):
  try:assert ns['trial']()==2027
  except RuntimeError as e:print(str(e)[:48]);assert not msg.startswith(b'wlbt')
  else:assert msg.startswith(b'wlbt')
print('cold log tests 8')
PY
```

### COM12에서 check 분기만 실행

WSL Ubuntu · SHA256 `f7a4c36d6a856814c9eae5523ecc00fb4f3dc981448d543b626da91a70203237`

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
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
import hashlib,re
def digest(b):return hashlib.sha256(b).hexdigest()
src=P('tools/boot-stabilization/e850-isp-trial-reboot.py')
assert digest(src.read_bytes())=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
pr=src.read_text()
def change(a,b):
 global pr
 assert pr.count(a)==1,a
 pr=pr.replace(a,b)
def apart(a,b,part):
 global pr
 assert pr.count(a)==pr.count(b)==1
 i=pr.index(a);j=pr.index(b,i)
 pr=pr[:i]+part+pr[j:]
apart('def session_check(', 'def main(limit):','')
apart(' need(os.isatty(0)', ' for name,n,h in [',r""" need(os.getppid()==1 and os.geteuid()==0,'systemd')
 need(len(sys.argv)==4 and sys.argv[1] in ('check','restart') and sys.argv[2]=='@BOOT@','args')
 need(sha(read('/proc/sys/kernel/random/boot_id').encode())==sys.argv[2],'stale')
 import runpy,shutil
 path=P('/run/e850-pair-3f17cc10b54c/stage.py')
 need(path.resolve(strict=True)==path and path.stat().st_uid==0 and path.stat().st_mode&0o777==0o600,'stage source')
 code=path.read_bytes()
 need(sha(code)=='1a40497745fdc2194af3767f557784c16d717ab5381a11277fd965223a6f984f','stage content')
 g={'__name__':'preboot'}
 exec(compile(code,'verified_stage','exec'),g)
 ops=g['verify']()
 dst=g['dst']
 g['owned'](dst);g['owned'](dst/'platform')
 need({str(p.relative_to(dst)) for p in dst.rglob('*')}==set(g['files'])|{'platform','platform/authorized'},'profile inventory')
 for k,(n,h) in g['files'].items():
  g['owned'](dst/k);g['checked'](dst/k,h,n)
 g['owned'](dst/'platform/authorized')
 g['checked'](dst/'platform/authorized',g['previous']['authorized'][1],25)
 need((dst/'platform/authorized').read_bytes()==(g['orig']/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\n','auth')
 need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')
 camera=P('/opt/e850-camera/e850-camera.py')
 g['owned'](camera)
 data=g['checked'](camera,'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',18384)
 g={'__name__':'monitor','__file__':str(camera)}
 exec(compile(data,str(camera),'exec'),g)
 g['idle']()
 report('STAGE_AUTHENTICATED')
""".replace('@BOOT@','6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'))
change('e850-r3-tmu-trial/ov5647.dtb','e850-ov-ready-30f86673/ov5647.dtb')
change('e850-r3-tmu-trial/trial-initramfs.cpio.gz','e850-ov-ready-30f86673/trial-initramfs.cpio.gz')
change("report(session_check(sys.argv[4],os.ttyname(0),sudo_terminals(),cmd('who')))",r"""need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other session')
  need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')
  g['idle']()
  need(not os.path.lexists('/run/e850-camera/latest'),'active capture')
  need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','links')
  for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-camera@e850','e850-camera-icon@e850','e850-poweroff.socket']:
   need(cmd('systemctl','is-active',unit)=='active','unit '+unit)""")
apart(" need(sha(prefix)==", " for _ in range(3):",r""" need(sha(prefix)=='ce2f6275d8345a28e8afa3136f928b83e66eeeead0731442359f28bd699883a9','startup')
 need(not P('/run/e850-camera-startup.kmsg').exists(),'secondary prefix')
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 os.lseek(fd,0,0)
 class Watch(g['Monitor']):
  def inspect(self,record,collect):
   super().inspect(record,collect)
   if self.last>2026:
    txt=record.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace')
    need(not (ops['FAULT'].search(txt) and not ops['BENIGN'].search(txt)),'kernel '+str(self.last))
    need(not re.search(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory',txt,re.I),'fault '+str(self.last))
 mon=Watch(fd)
 mon.attach()
 need(mon.last>=2026,'short kmsg')
 def drain():mon.drain(False)
 drain()
""")
change(" report('ORDERLY_REBOOT_REQUEST '+str(last))",""" idle()
 drain()
 need(time.monotonic()<limit,'deadline')
 if sys.argv[1]=='check':
  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return
 report('ORDERLY_REBOOT_REQUEST '+str(mon.last))""")
pr=pr.split("if __name__=='__main__':")[0]+"""if __name__=='__main__':
 try:main(float(sys.argv[3]))
 except Exception as exc:
  why=str(exc) if type(exc)==RuntimeError and re.fullmatch('[a-zA-Z0-9_.: -]+',str(exc)) else type(exc).__name__
  report('TRIAL_STOP '+why[:100])
  raise
"""
change("syslog.openlog('e850-isp-trial')","syslog.openlog('e850-isp-pair')")
assert pr.count("s.run(['systemctl','reboot']")==1 and pr.index("if sys.argv[1]=='check'")<pr.index("s.run(['systemctl','reboot']")
assert not any(x in pr for x in ("'systemctl','poweroff'",'--activate','saveenv','rmmod','insmod'))
compile(pr,'pair-boot','exec')
print('TARGET',len(pr),digest(pr.encode()))
import gzip,base64
raw=pr.encode()
assert digest(raw)=='ad30fa1e0bf4ca37b45a5c00640b831065cdb78ce5fb36d57396655691d6f5d5'
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-check-'+token+'/check.py'
job='e850-isp-check-'+token
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {digest(raw)} && systemd-run --unit={job} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} check {boot} $(($(cut -d. -f1 /proc/uptime)+100))')
extra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*4)
extra.append("journalctl -b -u "+job+" -o cat --no-pager|grep -E '^STAGE_|^TRIAL_STOP|^Temperature|^PREBOOT_CHECK|^RuntimeError|^AssertionError'|tail -10|cut -c1-108|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show "+job+" -p ExecMainStatus --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
print('CHECK_ONLY',token)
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
assert any(t.startswith('JOB:PREBOOT_CHECK_OK_') for t in res['details'])
PY
```

### 13:59 KST 결과

6e17c2ff…에서 종료 차단 작업과 다른 로그인 0, 환경 및 77개 모듈을 확인했다. 다음 명령은 재부팅 없는 check 분기다. 82dddd6 이후 COM12 4/4 RC0. e850-platform-obs-6ef1a86c47e7.json 394ba882874cd4385077f9eecbcb4054cd9639a11ca80e0d98d02916477309a3. 45/45/43°C, 7개 서비스 active, ttyGS0 외 로그인 0, 작업·억제·지연 장치 0, 카메라 유휴, 환경 01b99e84… 유지. 시작 기록 160702 B ce2f6275…, 마지막 순번 2026. e850-isp-trial-reboot와 보드의 카메라 감시기 287b3bef…를 사용한다. 14f5cc0의 코드와 이전 1999개 기록에 28개 대역을 붙여 정상·결함·누락 8조건 통과. check 전용 dry 16줄 최대 911 B, 보드 검사 코드 ad30fa1e0bf4ca37b45a5c00640b831065cdb78ce5fb36d57396655691d6f5d5.

### 6e17c2ff…에서만 가능한 FTDI 수신 준비와 COM12 정상 재시작 및 시험 모듈 선택

WSL Ubuntu · SHA256 `777da2c3a9f74019adeeea621b6c3d9817adac39fe4ffc6960b1b07fdcd7d408`

```bash
set -eu
umask 077
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import hashlib,re,sys
from pathlib import Path
import sys,runpy,inspect,re,hashlib
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import types
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
g=ns['acm_external_start'].__globals__.copy()
assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','f004e89e')}
lan=inspect.getsource(ns['lan_supply_edit'])
start=lan.index("    verify('regulator-name', 'vmmc')")
end=lan.index("    verify('regulator-name', 'vdd_lan')")
lan=lan[:start]+lan[end:]
assert 'fdt set' not in lan and 'regulator-always-on' in lan
exec(lan,g)
import zlib,json
private=Path.home()/'.local/share/e850-evidence'
package=private/'e850-inactive-isp-pair-rpkjujfz'
candidate=package/'trial-initramfs.cpio.gz'
firm=private/'e850-early-pair-ct54k0_e/candidate/ov5647.dtb'
image=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
def checked_payload(candidate):
 data=candidate.read_bytes()
 assert candidate.resolve()==candidate and len(data)==2769564
 assert hashlib.sha256(data).hexdigest()=='8f58b2a1113622321269ccfe73fb9fc181473ca2da73c8e2faa016d1f2c6041d' and zlib.crc32(data)==0x2e34bb99
 return data
checked_payload(candidate)
assert len(image.read_bytes())==46926148 and zlib.crc32(image.read_bytes())==0x7ab0f2cf
assert hashlib.sha256(firm.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af' and zlib.crc32(firm.read_bytes())==0xa9438ca7
mani=(package/'manifest.json').read_bytes()
assert hashlib.sha256(mani).hexdigest()=='3a642dbab2a68b1bec78c859dc94100a51327cd70c7405ce7315834269721a5b'
alt=json.loads(mani)['target']+'/'
assert alt=='/opt/e850-isp-32dcebb7-c46d27f2/'
def replace_one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
loader=inspect.getsource(ns['i2c_loaded'])
loader=replace_one(loader,'    for addr,name,n,crc in files:',"""    need(pair=='ports' and lan_supply and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'a9438ca7'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'f004e89e')), 'scoped boot inputs')
    files=files[:2]+((0x8c300000,'trial-initramfs.cpio.gz',2769564,'2e34bb99'),)
    for addr,name,n,crc in files:""")
loader=replace_one(loader,"        text=a.command(fd,f'ext4load", """        if name=='trial-initramfs.cpio.gz':path='"""+alt+"""'+name
        text=a.command(fd,f'ext4load""")
loader=replace_one(loader,"        a.note('LAN9514_RAM_FDT_READBACK_PASS' if lan_supply else 'ITMON_PEER_CRC_AND_FDT_PASS '+pair)\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","        a.note('ISP_MODULES_BOOT_CRC_AND_FDT_PASS')\n        return 'booti 0x80000000 0x8c300000:0x2a429c 0x8c000000'")
exec(loader,g)
assert g['i2c_loaded'].__globals__['lan_supply_edit'] is g['lan_supply_edit']
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
import tempfile,contextlib,os,zipfile,subprocess as sp,time
from unittest.mock import patch
entry=ns['acm_external_start']
base_image=private/'e850-early-ov-edrqir5b/trial-initramfs.cpio.gz'
assert hashlib.sha256(base_image.read_bytes()).hexdigest()=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
assert zlib.crc32(base_image.read_bytes())==0x8a763079
g['acm_payload']=checked_payload
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-once-'))
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def observed(data):
 if known_frames(data):return True
 if not data.endswith(b'\r\n'):return False
 history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
 assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'
 for line in data.splitlines(keepends=True):
  x=re.fullmatch(rb'\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] (wlbt: slsi_rx_debug: WF_FW_INFO: \|cpu PHY\|id 0x203C\|arg 0x00000003\|count 1\|timestamp) +\d+\|\r\n',line)
  if not x or history.count(b';'+x[1])<2:return False
 return bool(data)
sample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()
assert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'
frame=sample.split(b'recovery\n',1)[1]
assert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\r\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])
g['quiet_check']=quiet_check
exec(f.once(inspect.getsource(entry),"need(log.tell()==quiet,'UART still active before external start')","quiet_check(log,quiet,result,a,fd)"),g)
entry=g['acm_external_start']
wait_start=g['acm_window']
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
assert entry.__globals__['acm_payload'] is checked_payload and g['i2c_loaded'].__globals__ is g
assert 'saveenv' not in loader and 'fdt set' not in lan
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756; test -d /boot/e850-ov-ready-30f86673; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+64
 signal('FTDI_READY '+str(limit))
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['i2c_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a429c 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)'''
compile(body,'controller','exec')
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nextra=[f'test \"$(sha256sum /run/e850-check-2ef7128b060a/check.py|cut -c1-64)\" = ad30fa1e0bf4ca37b45a5c00640b831065cdb78ce5fb36d57396655691d6f5d5 && systemd-run --unit=e850-isp-once-6e17c2ff --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I -B /run/e850-check-2ef7128b060a/check.py restart {boot} {limit}']\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
  job=job.replace('extra=[f', 'limit='+str(limit)+'\nextra=[f')
  assert proc.poll() is None and 0<limit<10**8
  result=sp.run(['bash','-c',job],timeout=45)
  print('CONTROL',result.returncode,flush=True)
sys.exit(proc.wait())
OUTER
```

### 14:01 KST 결과

실물 check에서 PREBOOT_CHECK_OK 2817. 기존 기본 부팅을 저장한 채 독립 FTDI 수신을 먼저 확보해 한 번만 시험 모듈을 선택한다. 아직 전환 전이다. c698fd2 이후 COM12 16/16 RC0 e850-platform-obs-2ef7128b060a.json 3fcdd0a2cfced213f86fa0442f9b19b791b3dbb2c054a4be0dba65106fbfa8ab. 원본과 후보, U-Boot 환경, 커널 기록, 세션·작업 및 동기화 후 I/O 정지 조건 통과. 독립 표본 최고 51°C, Monitor 최고 50°C, 가용 263972 KiB. 기존 acm_external_start의 FTDI 단독 수신 확인 후 최신 부팅 ID·가용 시간 한정으로 재검사한다. 64초 내에 정상 재부팅을 요청하고 fresh countdown 90초 안에서만 1회 UART 입력한다. 기존 사본과 현재 기본 이미지 SHA256·CRC 확인, UART 제어와 셸 컴파일 및 COM12 1줄 최대 731 B dry 통과. 예외 시 강제 RESET·자동 재시도·저장 환경 변경을 하지 않는다. ISP 펌웨어 등록과 촬영은 이 단계에 포함하지 않는다.

### WSL 비공개 FTDI 기록에서 부팅 표시와 실제 CRC 추출

WSL Ubuntu · SHA256 `2fdddb23b134d5bd5cfa558e19279767f1703a38dd694cd7ad4644507a03cd4d`

```bash
set -eu
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,re
folder=P.home()/'.local/share/e850-evidence/e850-isp-once-mw393nur'
for n in ('session.log','progress.log'):
 p=folder/n
 b=p.read_bytes()
 print(n,len(b),hashlib.sha256(b).hexdigest())
 if n!='session.log':continue
 s=b.decode(errors='replace').replace('\r','')
 for what in ('Restarting system','U-Boot 2026','Hit any key to stop autoboot:','Starting kernel','Kernel panic','EXT4-fs error','OV5647 ISP modules selected for this boot','OV5647 trial unit selected','OV5647 trial selection failed','Exynos OTG probe synchronized','ACM gadget bound','login:'):
  print(what,s.count(what))
 for row in re.findall(r'(?m)^CRC32 for [0-9a-fA-F]+ \.\.\. [0-9a-fA-F]+ ==> [0-9a-fA-F]+',s):print(row)
 print('COMMANDS',len(re.findall('U-Boot: ',s)))
PY
```

### 두 예상 모듈의 build-id note SHA256

WSL Ubuntu · SHA256 `7006188dda0be498e174d576d2a82944efe82c281af1f96cd8a514001bc78d86`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
from elftools.elf.elffile import ELFFile
import hashlib
q=P.home()/'.local/share/e850-evidence/e850-inactive-isp-pair-rpkjujfz'
for p in sorted(q.glob('*.ko')):
 with p.open('rb') as f: b=ELFFile(f).get_section_by_name('.note.gnu.build-id').data()
 print(p.name,len(b),hashlib.sha256(b).hexdigest())
PY
```

### 다른 부팅에서 COM12 부팅·모듈·서비스 확인

WSL Ubuntu · SHA256 `35708d6c9319540be9c38fcdd7b27e54c05005d149db162cc531d67a3e8abf27`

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
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64);echo OBS=UP:$(cut -d. -f1 /proc/uptime)","for u in e850-platform e850-hdmi-init e850-wifi e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850 e850-poweroff.socket;do echo OBS=UNIT:$u:$(systemctl is-active \"$u\");done;echo OBS=OS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=JOB:$(systemctl list-jobs --no-legend --no-pager|wc -l);echo OBS=DEFER:$(wc -l </sys/kernel/debug/devices_deferred);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)","for n in fimc_is is_cis_ov5647;do p=/sys/module/$n/notes/.note.gnu.build-id; if test -f \"$p\"; then echo OBS=NOTE:$n:$(sha256sum \"$p\"|cut -c1-64);fi;done;for p in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py /run/e850-platform-startup.kmsg;do if test -f \"$p\";then echo OBS=FILE:$p:$(sha256sum \"$p\"|cut -c1-64);fi;done;echo OBS=ENV:$(head -c131072 /dev/mmcblk0boot1|sha256sum|cut -c1-64)","for p in 14410000.is_sensor1 14430000.exynos_is;do d=/sys/bus/platform/devices/$p;echo OBS=CAM:$p:$(cat $d/power/runtime_status):$(cat $d/power/runtime_usage);done;echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=CAMERA:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=HEAP:$(stat -c %a.%u.%g /dev/dma_heap/system-uncached);echo OBS=START:$(wc -c </run/e850-platform-startup.kmsg);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)","echo OBS=IP:$(cat /sys/class/net/wlan0/carrier);echo OBS=RTC:$(timedatectl show --value -p NTPSynchronized);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=ERR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=HISTORY:$(grep -c ^MODULE_LOAD_PASS /run/e850-platform-startup.log || true);echo OBS=SELECT:$(dmesg|grep -c 'OV5647 ISP modules selected' ||true);echo OBS=REJECT:$(dmesg|grep -c 'ISP input' ||true);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')"]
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

### 유선 PC의 Windows 뷰어와 SSH 재접속 후 기동 자료 보존

WSL Ubuntu · SHA256 `20823fd35899962118b6bf0e6a6853dfa4458752591323f070b9b3cb13a00fbf`

```bash
set -eu
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop";"viewer="+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue).Count;"tunnel="+@(Get-NetTCPConnection -State Established -LocalAddress 127.0.0.1 -LocalPort 15990 -ErrorAction SilentlyContinue).Count'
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

import re
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
cmd='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';test "$(id -u)" = 1000; test "$(systemctl is-active e850-xfce@e850)" = active;cat /run/e850-platform-startup.kmsg'
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert hashlib.sha256(data).hexdigest()=='335b62085992eb85d7e3f30b6ce36366ed71297795dcb8b9287bb34b8fb3d61e'
seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',data)]
assert seq==list(range(len(seq)))
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-pair-start-',delete=False) as f:
 f.write(data)
 print(P(f.name).name,len(data),seq[-1],hashlib.sha256(data).hexdigest())
assert P(f.name).read_bytes()==data
PY
```

### 시험 부팅에서 저장 공간과 실제 영상 노드 확인 준비

WSL Ubuntu · SHA256 `baef9384431a89dc77ccf97a833446722b71f2a8611fcb0945db963ca34bed0a`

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
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for p in /var/cache/apt/archives /var/lib/apt/lists /var/log/journal /var/log /opt/e850-isp-32dcebb7-c46d27f2 /var/cache/man /var/cache/fontconfig /tmp;do if test -d \"$p\";then echo OBS=SIZE:$p:$(du -skx \"$p\" 2>/dev/null|awk '{print $1}');fi;done;echo OBS=FREE:$(df -k --output=avail /|tail -1|tr -d ' ');echo OBS=ROOT:$(findmnt -n -o SOURCE -T /);echo OBS=LOG:$(journalctl --disk-usage|tr -c 'A-Za-z0-9.' _)","for n in 102 214 120 122 130 170 160;do p=/sys/class/video4linux/video$n; test -e \"$p\" && echo OBS=NODE:$n:$(cat $p/name):$(cat $p/dev)||echo OBS=MISSING:$n;done; for p in /data/vendor/camera /lib/firmware /lib/firmware/updates;do test ! -d \"$p\" || echo OBS=FW_DIR:$p:$(stat -c %a.%u.%g \"$p\");done; echo OBS=CAMERA_IDLE:$(systemctl show -p ConditionResult --value e850-camera@e850);echo OBS=FILES:$(df -k --output=avail /run|tail -1|tr -d ' ')"]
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

### 14:04 KST 결과

실제 시험 부팅 c58a9e26…에 fimc-is 32dcebb7…와 CIS c46d27f2… 적재. Wi-Fi·SSH·Xfce와 PC 뷰어 복귀. 기존 RAW는 이 부팅에서만 비활성이다. 다음은 저장 여유와 ISP 실험 진입 조건이다. e850-isp-once-mw393nur의 session.log 150654 B a6c53282a6e15ec094daf0b98f9a6b0d290a78ba329b65e5b667e149376258a0, progress.log 4372 B 9efd1e772afa7649e9bbac186eed3897c5a2e358e3b56c194ae933791fac0898. 실제 주소별 CRC 7ab0f2cf·a9438ca7·2e34bb99, 선택 문구 1, 기존 구성 선택 및 패닉 0. COM12 5/5 RC0 e850-platform-obs-48da4a38afd9.json 8eff57a1ac200bfd76272a87dee9a71d80d38d02836ca51ae13851b993f2a8ca, 부팅 48초 시점 48/48/47°C. 적재 note 16896cd5…·bcb8736a…, 서비스 5f83d801…, HDMI 2268d74b…, 환경 01b99e84…, 77개, 대기 0, 오류 0, 두 장치 suspended·usage 0, DVFS 1. SSH에서 e850-isp-pair-start-zyonxp_q 159808 B 335b62085992eb85d7e3f30b6ce36366ed71297795dcb8b9287bb34b8fb3d61e 순번 0~2018 보존, Windows 뷰어·루프백 터널 각각 1. 시험 부팅에서 /boot 가용 254000 KiB로 기존 256 MiB 전환 조건에 못 미쳐 해당 원인을 확인한다. COM12 조회 dry 3줄 최대 805 B. 펌웨어 적재·촬영 미실시.

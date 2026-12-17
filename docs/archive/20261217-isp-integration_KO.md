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

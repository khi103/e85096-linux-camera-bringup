# I²C 메타데이터와 debug-kinfo의 일반 부팅 적용

2026-12-15 KST. [일회성 시험](20261215-i2c-ram_KO.md)과 [영구 적용 제어기](../../tools/boot-stabilization/e850-ov-functional-trial.py)를 구분한다. 3af2358의 초기 설치는 첫 쓰기 전에 중단했다. 0936ac9는 같은 부팅의 이전 전송본을 검증하고 새 코드와 대조해 재개했다. 이 재개 분기는 신규 보드용 설치기가 아니다. 보드별 납품물은 원본 커널·기본 DT·모듈·서비스의 정합성을 확인한 뒤 만들어야 한다.

## 변경 원리와 파일 배치

1. [DTS 패치](../../tools/boot-stabilization/erd3830-codec-button-metadata.patch)의 목적은 버튼 목록의 메타데이터를 codec 아래에 배치하는 것이다. 버스 직속 자식으로 두면 Linux I²C 코어가 주소 없는 장치를 열거하려 한다. 카메라 포트나 센서 주소는 바꾸지 않는다.
2. 이번 보드에서는 저장된 U-Boot가 파일 크기까지 비교한다. 기존 부팅 프로필의 DTB를 입력으로 삼아 [메타데이터만 이동](20261215-i2c-ram_KO.md)한 파일을 만들었다. 제어기 함수 `compact_metadata`에서 문자열 표에서만 쓰이지 않는 이름을 제거한다. 모든 속성 이름 참조와 값, 메모리 예약, 심벌 경로를 대조한다. 신규 빌드에는 이 고정 크기를 강제하지 않는다. 해당 U-Boot에서 `printenv e850_kernel e850_dtb e850_initrd e850_fdt bootcmd`로 설치 대상의 실제 경로와 길이 조건을 먼저 확인한다.
3. 보드의 기존 ext4에 `/boot/e850-r3-tmu-trial/ov5647.dtb`를 유지하고, 같은 디렉터리의 `ov5647.before-i2c.dtb`를 원본 보존 위치로 쓴다. 임시 위치에서 새 DTB를 검증하고 systemd 파일을 신규 생성한 뒤 동기화한다. 마지막으로 두 DTB 이름만 renameat2의 RENAME_EXCHANGE로 교환한다. 중간 중단 시 단계마다 두 파일의 역할이 다르므로 이름만으로 원본을 판단하지 않는다. 전체 서비스 파일과 DTB가 한 트랜잭션인 것은 아니다.
4. [기동 코드](../../tools/platform/e850-debug-kinfo.py)는 /usr/local/libexec/e850-debug-kinfo.py에, [unit](../../tools/platform/e850-debug-kinfo.service)은 /etc/systemd/system/e850-debug-kinfo.service에 둔다. 두 파일 모두 root 소유 0644다. multi-user.target.wants의 상대 링크가 unit을 가리킨다. 이전 DT 또는 잔여 시험 프로필에서는 조건에 의해 자동 요청하지 않는다. 장치 고유 주소, 사용자 계정, ACM 접속, 비공개 실험 로그에 대한 런타임 의존성은 없다. 플랫폼 버전과 DT 예약 영역 검사는 해당 릴리스와 함께 갱신한다.
5. systemd가 플랫폼 서비스 성공 및 Wi-Fi와 HDMI 초기화 작업 종료 후 실행한다. AP 인증 완료를 요구하지 않는다. 시작 코드와 계획의 해시를 검증하고 기존 CPU·EMS·TMU 상태 확인 및 커널 로그 감시를 재사용한다. 삼성 공급자와 Google 소비자가 동일한 no-map 4 KiB 영역을 참조하는지, 실제 예약 상태와 모듈 원본이 맞는지 확인한다. 부팅당 한 번만 적재하고 두 드라이버 결합 및 지연 해소를 판정한다. 예약 RAM의 내용은 추출하지 않는다.

## 운영 확인과 중단 시 처리

보드 Linux 셸에서 다음 명령을 사용한다. 출력은 원본을 비공개로 보관하고 공개할 때는 기기 식별자를 제거한다.

```sh
systemctl show e850-debug-kinfo.service -p ActiveState -p Result -p ExecMainStatus -p ConditionResult
journalctl -b -u e850-debug-kinfo.service -o cat --no-pager
readlink -f /sys/bus/platform/devices/dss-debug-kinfo/driver
readlink -f /sys/bus/platform/devices/debug-kinfo/driver
cat /sys/kernel/debug/devices_deferred
ls /proc/device-tree/acpm_mfd_bus@11A50000/aud3004x@07/but_zones
sha256sum /boot/e850-r3-tmu-trial/ov5647*.dtb
```

기대 결과는 active, success, 0, yes와 KINFO_REQUEST_ONCE 및 KINFO_BOUND_PASS 각 한 번이다. 드라이버 이름은 순서대로 debug-snapshot-debug-kinfo와 debug-kinfo이며 지연 목록에서 해당 장치가 사라져야 한다. 두 DTB의 해시는 [실험 기록](../EXPERIMENT_LOG.md)의 입력과 출력에 대응한다. 구형 DT에서 unit이 조건에 의해 건너뛰어진 경우 Result만 보면 오판할 수 있다.

모듈 적재 후 실패하면 재적재나 강제 언로드를 하지 않는다. 현재 부팅에서 서비스 로그와 결합·온도·파일을 먼저 확인한다. 부팅 자체가 실패하면 기존 FTDI 복구 경로에서 멈추고 승인 후 원본을 별도로 확인한다. 이 보드에서 이전 DT의 경로는 /boot/e850-r3-tmu-trial/ov5647.before-i2c.dtb, 길이 0x27684, CRC32 65522f5b다. 해시가 확인된 원래 DT와 기존 커널·initramfs를 이용하는 일회성 복구를 우선한다. 원본과 신규 파일을 다시 맞바꾸거나 환경을 저장하는 동작은 자동화하지 않는다.

## WSL Ubuntu와 Windows의 실험 코드

개인 증거 경로는 실제 작업 이력에만 해당한다. WSL Ubuntu에서 이전 비교 파일과 같은 입력을 사용한 검사 및 Linux 셸용 COM12 관찰 코드를 보존한다. 관찰은 기존 Python 전송 도구가 Windows PowerShell을 호출한다. 인자는 해당 부팅 ID 문자열의 SHA-256과 dry 또는 live다. session.log 및 원본 이미지는 공개하지 않는다.

### libfdt와 정렬 출력 대조

```python
import ctypes as c, runpy, os, tempfile, subprocess, hashlib
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')
base=Path.home()/'soc-project/u-boot'
lib=base/'scripts/dtc/libfdt'
assert subprocess.check_output(['git','-C',base,'rev-parse','HEAD']).strip()==b'127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3'
assert not subprocess.check_output(['git','-C',base,'status','--porcelain','--','scripts/dtc/libfdt','cmd/fdt.c','boot/fdt_support.c'])
pkg=m['members'](m['checked'](m['P']/m['AUTO'],m['AUTO_SHA']),'AUTONOMOUS_PLATFORM_CANDIDATE_NOT_INSTALLED',29)
name,n,h,sid=m['DTBS']['ov5647']
raw=pkg[name]
assert len(raw)==n and m['sha'](raw)==h
target=Path.home()/'.local/share/e850-evidence/e850-ov-i2c-only-8354f6xn/ov5647-metadata-only.dtb'
expected=m['checked'](target,'0f76502f028cadf41c737f678894895ad123e07070b121c463befca068ca0882')
sha=m['sha'];need=m['need']
compact_metadata=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')['compact_metadata']

import zlib
packed=compact_metadata(expected)
print(len(packed),sha(packed),hex(zlib.crc32(packed)))
assert m['parse_fdt'](expected)[1:3]==m['parse_fdt'](packed)[1:3]
def canon(b):return subprocess.check_output(['dtc','-q','-q','-q','-s','-I','dtb','-O','dts'],input=b)
assert canon(expected)==canon(packed)
print('DTC',sha(canon(packed)))
raw=packed
parse=m['parse_fdt']
header,mem,old,_=parse(raw)
assert not any(x==0x8c000000 for x,y in mem)
size=(header[3]+header[8]+5*16+4096+4095)&~4095
assert len(raw)<size<0x300000
with tempfile.TemporaryDirectory() as tmp:
 so=Path(tmp)/'libtest.so'
 subprocess.run(['cc','-shared','-fPIC','-O2','-I',lib,*sorted(lib.glob('*.c')),'-o',so],check=True)
 api=c.CDLL(str(so))
 buf=c.create_string_buffer(raw,size)
 buf[4:8]=size.to_bytes(4,'big')
 def offset(path):
  x=api.fdt_path_offset(buf,path)
  assert x>=0
  return x
 parent=b'/acpm_mfd_bus@11A50000'
 codec=parent+b'/aud3004x@07'
 original=parent+b'/but_zones'
 moved=codec+b'/but_zones'

 assert api.fdt_check_header(buf)==0 and api.fdt_path_offset(buf,original)==-1 and offset(moved)>0
 assert api.fdt_setprop(buf,offset(b'/chosen'),b'bootargs',b'x'*1023+b'\0',1024)==0
 print('UBOOT_FDT_OK',len(old),size,offset(moved))
```

### R87 회귀 시험

```python
import runpy,types,io,contextlib,unittest.mock as mock,time
c=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
s=c['PLATFORM_UPDATE'];code="def gate():\n"+s.split("    def gate():\n")[1].split("\n        need(ident(STAGE/")[0]
def test(samples,ext,reason,tick=.3):
 clock=iter(i*tick for i in range(500));v=iter(samples)
 n=dict(need=c['need'],mon=types.SimpleNamespace(drain=lambda:None),state=lambda:None,read=lambda p:ext,temps=lambda:{'a':next(v),'b':39000,'c':39000})
 exec(code,n)
 with mock.patch.object(time,'monotonic',side_effect=lambda:next(clock)),mock.patch.object(time,'sleep'),contextlib.redirect_stdout(io.StringIO()):
  try:n['gate']()
  except RuntimeError as e:assert str(e)==reason
  else:assert reason is None
 print(reason or 'ready')
test([45000,44000],'0',None)
test([55000],'0','thermal protection')
test([10000],'0','thermal protection')
test([45000]*30,'0','thermal headroom timeout',5)
test([],'1','ext4 errors 1')
```

### 쓰기 전 중단 뒤 확인

```python
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot=sys.argv[1]
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
lines,marks=m['commands'](helper,port,token)
lines,marks=lines[:1],marks[:1]
extra=[r"""r=$(systemd-inhibit --list --no-legend --no-pager 2>/dev/null); echo INHIBITRC=$?;echo LENGTH=${#r}; echo CURRENT=$(systemctl is-system-running); echo HDMI=$(stat -c%s /opt/e850-hdmi-init/startup.py); echo ACTIVE=$(who|awk '$2!~/ttyGS|ttyACM/{n++}END{print n+0}'); echo GUIAPP=$(ps -eo comm= |grep -Ec '^(mousepad|nano|vi|vim|emacs|gedit|code|firefox|chromium|libreoffice|make|apt|dpkg|rsync|scp|sftp-server)$'); echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo JOBS=$(systemctl list-jobs --no-legend --no-pager|wc -l); echo EARLIEST=$(python3 -I -c 'import os; f=os.open("/dev/kmsg",os.O_RDONLY|os.O_NONBLOCK);os.lseek(f,0,0);print(os.read(f,65536).split(b",")[1].decode())')"""]
extra.append(r"""for f in /boot/e850-r3-tmu-trial/ov5647.dtb /boot/Image-r3 /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz;do echo FILE=$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);done; echo BOUND=$(test -L /sys/bus/platform/devices/debug-kinfo/driver && echo Y || echo N);for z in /sys/class/thermal/thermal_zone*;do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode");done; echo COUNT=$(wc -l </proc/modules)""")
extra.append(r"""for f in /boot /boot/e850-r3-tmu-trial /boot/e850-r3-tmu-trial/ov5647.dtb /etc/systemd/system /usr/local/libexec;do echo FILE=$(basename "$f"):$(stat -c %a:%u:%g:%h:%d "$f");done; echo FREE=$(df -B1 --output=avail /boot|tail -1|tr -d ' ');echo PRESENT=$(ls -d /etc/systemd/system/*kinfo* /usr/local/libexec/*kinfo* /boot/e850-r3-tmu-trial/*before* 2>/dev/null|wc -l);echo TOOLS=$(command -v fdtput || echo missing);echo ROLE=$(stat -c %a /sys/kernel/debug/devices_deferred);echo KT=$(uname -r);echo DEFER=$(awk '{print $1}' /sys/kernel/debug/devices_deferred |paste -sd: -)""")
extra.append(r"""f=/run/e850-platform-boot-10288fe435-preboot/resume-run.py; echo FILE=$(sha256sum "$f"|cut -d" " -f1);echo ENTRY=$(grep -nE '(^    gate\(\)|^    for p,b,v|^def temps)' "$f"|cut -d: -f1|paste -sd: -);echo PRESENT=$(ls -d /etc/systemd/system/multi-user.target.wants/*kinfo* /run/e850-kinfo-attempted 2>/dev/null|wc -l); for i in 1 2 3; do for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode");done;sleep .25;done""")
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:FREE|PRESENT|TOOLS|ROLE|KT|INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels)
res=preflight.parse(rc,stdout,count)
got=re.findall(rb'(?m)^ID=([0-9a-f-]{36})\s*$',stdout)
assert len(got)==1
res={'steps':res['steps'],'boot_sha256':hashlib.sha256(got[0]).hexdigest(),'status':'COLLECTED' if rc==0 and stdout.count(b'PHASE=COMPLETE')==1 else 'INCOMPLETE'}
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-readiness-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],res['details'])
```

### 부팅 후 COM12 관찰

```python
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot=sys.argv[1]
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=[
"""echo FAILED=$(systemctl list-units --failed --no-legend --plain --no-pager |wc -l); for u in e850-platform e850-hdmi-init wpa_supplicant@wlan0 e850-wifi e850-remote-dns e850-tailscaled e850-access; do echo SERVICE=$u:$(systemctl show --value -p ActiveState $u.service):$(systemctl show --value -p Result $u.service); done; systemctl list-units --all 'e850-desktop@*.service' --no-legend --plain --no-pager|awk '{print "GUI="$2":"$3":"$4}'; awk '{n++;if($5!="Live") b++} END {print "LIVE="(n-b)":"n}' /proc/modules; echo TAINT=$(cat /proc/sys/kernel/tainted)""",
"""for n in dss-debug-kinfo debug-kinfo ITMON.0 ITMON@0; do d=/sys/bus/platform/devices/$n; if test -d "$d"; then if test -L "$d/driver"; then echo BOUND=$n; else echo UNBOUND=$n; fi; fi; done; if test -r /sys/kernel/debug/devices_deferred; then awk '{print "DEFER="$1}' /sys/kernel/debug/devices_deferred; fi; find /lib/modules/$(uname -r) -name '*kinfo*.ko*' -printf 'KINFO=%f\\n'; echo KINFO_MODULE=$(test -d /sys/module/debug_snapshot_debug_kinfo && echo Y || echo N); echo ITMON_MODULE=$(test -d /sys/module/exynos_itmon && echo Y || echo N)""",
"""journalctl -k -b -o cat --no-pager |grep -Eio 'Invalid Keep data of ITMON|modalias failure on .*/but_zones|probe of ITMON[^ ]* failed with error -[0-9]+|Unexpected interrupt latency|I/O error|EXT4-fs error|DTP detected|[[:space:]]BUG:|Oops:|kernel panic|thermal shutdown|deferred probe pending|Failed to register cpuidle|regulatory.db is malformed|firmware: failed to load [A-Za-z0-9._/-]+' |sort |uniq -c |awk '{$1=$1;gsub(/ /,"_");print "EVENT="$0}'; echo JOURNAL=$(journalctl -k -b -o cat --no-pager|wc -l)"""]
extra.append("""echo SAMPLES=$(grep -c '^E850_THERMAL_READY_SAMPLE' /run/e850-platform-startup.log);echo HDHASH=$(sha256sum /opt/e850-hdmi-init/startup.py|cut -d" " -f1); echo START=$(sha256sum /opt/e850-platform/startup.py|cut -d" " -f1); echo LOGHASH=$(sha256sum /run/e850-platform-startup.kmsg|cut -d" " -f1);echo LOGSIZE=$(stat -c %s /run/e850-platform-startup.kmsg);echo LAST=$(grep -aE '^[0-9]+,[0-9]+,' /run/e850-platform-startup.kmsg|tail -1|cut -d, -f2)""")
extra.append("""echo MODULES=$(grep -c '^MODULE_LOAD_PASS ' /run/e850-platform-startup.log); echo HDMIPASS=$(grep -c '^AUTONOMOUS_HDMI_INIT_PASS' /run/e850-hdmi-init.log); echo TMU=$(journalctl -b -k --no-pager -o cat|grep -c '^E850_TMU_INIT COMPLETE'); echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); echo WARN=$(journalctl -b -u e850-wifi --no-pager -o cat |grep -c '^WLAN_KMSG_EARLY_MMC_REVIEW'); for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode"); done; echo BOOTRO=$(cat /sys/block/mmcblk0boot1/force_ro)""")
extra.append(r"""f=/run/e850-hdmi-init.log;echo READY=$(grep -c '^HDMI_TEMPERATURE ' "$f");echo GOOD=$(grep -c '^BRIDGE_IO .* RC 0' "$f");echo OPS=$(grep -c '^BRIDGE_IO ' "$f");echo WRITES=$(grep -c '^BRIDGE_IO [0-9]* write ' "$f");echo UNIT=$(sha256sum /etc/systemd/system/e850-hdmi-init.service|cut -d" " -f1);tail -n 2 "$f"|sed -E 's/[^a-zA-Z0-9.=-]/_/g;s/^/ENDLOG=/'|cut -c1-127""")
extra.append(r"""if test -f /run/e850-hdmi-init/result.json;then python3 -I -c 'import json; d=json.load(open("/run/e850-hdmi-init/result.json"));assert d["boot"]==open("/proc/sys/kernel/random/boot_id").read().strip(); b=d["bridge"]; print("RESULT=%s:%s:%s:%s:%s:%s:%s:%s"%(b["volatile_programming"],b["writes"],b["transactions"],b["sync_bits"],b["hdmi_mode_bit"],b["hpd_after"],*b["chip_id"]))';else echo RESULT=absent;fi""")
extra.append(r"""for u in e850-platform e850-hdmi-init e850-wifi;do echo TIME=$u:$(systemctl show --value -p ExecMainStartTimestampMonotonic $u.service):$(systemctl show --value -p ExecMainExitTimestampMonotonic $u.service);done;for f in /opt/e850-hdmi-before-804915f/*;do echo OLD=$(sha256sum "$f"|cut -d" " -f1);done; echo HASH=$(sha256sum /run/e850-hdmi-init.log|cut -d" " -f1)""")
extra.append(r"""f=/run/e850-hdmi-init.log; grep '^HDMI_BEFORE_IO ' "$f"|sed -E 's/[^a-zA-Z0-9.=-]/_/g;s/^/CHECK=/'|cut -c1-126; for f in /run/e850-hdmi-init.log /run/e850-hdmi-init/kernel.kmsg /run/e850-hdmi-init/result.json;do if test -f "$f"; then echo EVID=$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);fi;done;echo EMUL=$(cat /sys/kernel/debug/exynos-thermal/emul_call)""")
extra.append(r"""b=/proc/device-tree/acpm_mfd_bus@11A50000;c=$b/aud3004x@07;n=$c/but_zones;echo ORIGIN=$(test -e "$b/but_zones" && echo yes || echo no);echo NEW=$(test -d "$n" && echo yes || echo no);for x in "$n/phandle" "$n/#list-but-cells" "$c/but-zones-list";do echo DATA=$(od -An -v -tx1 "$x"|tr -d ' \n');done;echo SYMBOL=$(tr -d '\0' </proc/device-tree/__symbols__/but_zones);echo BUS=$(test -d /sys/bus/i2c/devices/i2c-8 && echo yes || echo no);echo OV=$(readlink -f /sys/bus/i2c/devices/7-0036/driver/module|xargs basename);echo LINK8=$(find /sys/bus/i2c/devices -name '8-*' |wc -l)""")
extra.append(r"""for u in wpa_supplicant@wlan0 e850-remote-dns e850-tailscaled e850-access e850-wifi;do journalctl --no-pager -b -u "$u.service" -o cat |grep -Eio 'EAP-FAILURE|AUTH-REJECT|DISCONNECTED|SSID-TEMP-DISABLED|NETWORK-NOT-FOUND|EAP-SUCCESS|authenticated DHCP unavailable|no such host|connection refused|timed out|network is unreachable|i/o timeout|failure|WLAN_BOOT_STOP|deauth|TLS: Certificate verification failed|no route to host|cert expired'|sort|uniq -c|awk -v u="$u" '{$1=$1;gsub(/ /,"_");print "NETWORK_EVENT="u":"$0}';done; echo FAILS=$(systemctl list-units --failed --plain --no-legend |awk '{print $1}'|paste -sd: -)""")
extra.append(r"""u=e850-debug-kinfo;for a in ActiveState SubState Result ConditionResult ExecMainStatus UnitFileState;do echo KSTATE=$a:$(systemctl show --value -p "$a" "$u.service");done;echo ONCE=$(journalctl -b -u "$u" --no-pager -o cat | grep -c '^KINFO_REQUEST_ONCE');echo KBOUND=$(journalctl -b -u "$u" --no-pager -o cat |grep -c '^KINFO_BOUND_PASS debug-snapshot-debug-kinfo debug-kinfo'); for d in dss-debug-kinfo debug-kinfo; do echo DRIVER=$d:$(readlink -e /sys/bus/platform/devices/$d/driver |xargs basename);done""")
extra.append(r"""for f in /usr/local/libexec/e850-debug-kinfo.py /etc/systemd/system/e850-debug-kinfo.service /boot/e850-r3-tmu-trial/ov5647.dtb /boot/e850-r3-tmu-trial/ov5647.before-i2c.dtb;do echo DISK=$(basename "$f"):$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);done;echo NDEFER=$(wc -l </sys/kernel/debug/devices_deferred);echo UP=$(cut -d. -f1 /proc/uptime)""")
lines,marks=m['commands'](helper,port,token)
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:CHECK|EVID|EMUL|NETWORK_EVENT|FAILS|KSTATE|ONCE|KBOUND|DRIVER|DISK|NDEFER|UP|ORIGIN|NEW|DATA|SYMBOL|BUS|OV|LINK8|READY|GOOD|OPS|WRITES|UNIT|ENDLOG|RESULT|TIME|OLD|HASH|SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels,optional_index=3)
res=m['parse'](preflight,rc,stdout,count)
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-status-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],res.get('observations'),res['details'])
```

### 기존 RAW 실험의 경고와 DMA 순서 대조

```python
import hashlib, zipfile, io, re
from pathlib import Path
d=Path.home()/'.local/share/e850-evidence/e850-ov-trial-20261215-163650-b07f47'
raw=(d/'target-result.zip').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='575b0283a7a5e92599d22544b93f52e0cfcb9ce31eba66cfea69c0465a13bfc2'
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 assert z.testzip() is None
 k=z.read('kernel.kmsg')
 for l in k.splitlines():
  if re.search(rb'shot mismatch|DMA on|DMA ON|dma on|DMA off|DMA OFF|dma off|FSTART|FEND|fcount.*mismatch|rewinding is fail',l):
   print(re.sub(rb'(?i)[0-9a-f]{12,}',b'[redacted]',l)[:170].decode(errors='replace'))
```

### Windows Public 실험 압축파일에서 추가 입력 검색

```python
from pathlib import Path
import io, zipfile, re, hashlib, collections
stats=collections.Counter()
budget=512<<20
def scan(z,depth):
 global budget
 stats['root' if not depth else 'nested']+=1
 for f in z.infolist():
  name=f.filename.rsplit('/',1)[-1].lower()
  if re.fullmatch(r'(?:setfile.*5647.*|is_lib|is_rta|(?:exynos3830|s5e3830).*itmon.*|itmon.*)\.bin',name):
   print('candidate',name,f.file_size,depth)
   stats['hits']+=1
  if name.endswith(('.img','.ext4','.tar','.tgz','.tar.gz','.7z','.xz')):stats['other']+=1
  if not name.endswith('.zip'):continue
  if depth>=3 or f.file_size>min(budget,64<<20) or f.flag_bits&1:
   stats['skip']+=1
   continue
  budget-=f.file_size
  with zipfile.ZipFile(io.BytesIO(z.read(f))) as inner:scan(inner,depth+1)
for p in sorted(Path('/mnt/c/Users/Public').glob('e850*.zip')):
 if p.is_symlink() or not p.is_file():continue
 try:
  with zipfile.ZipFile(p) as z:scan(z,0)
 except (OSError,RuntimeError,zipfile.BadZipFile):stats['error']+=1
print(stats,'bytes', (512<<20)-budget)
```

### Windows PowerShell 전용 SSH·뷰어 확인

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$c=Get-Content "$d\ssh_config"
$hname=@($c | Where-Object {$_ -match "^\s*HostName\s+([0-9.]+)\s*$"} | ForEach-Object { $_.Trim().Split(" ")[-1] })
if($hname.Count -ne 1 -or $hname[0] -notmatch "^100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.\d+\.\d+$"){throw "configuration"}
$t="$env:ProgramFiles\Tailscale\tailscale.exe"
$j=(& $t status --json|Out-String|ConvertFrom-Json)
"TS="+$j.BackendState+" SELF="+$j.Self.Online
$matchesPeer=@($j.Peer.psobject.Properties.Value|Where-Object {$_.TailscaleIPs -contains $hname[0]})
if($matchesPeer.Count -ne 1){throw "peer"}
$p=$matchesPeer[0]
"Online="+$p.Online+" Active="+$p.Active+" RelayPresent="+[bool]$p.Relay+" DirectPresent="+[bool]$p.CurAddr
$ErrorActionPreference="Continue"
$reply=& $t ping --timeout=4s --c=3 --until-direct=false $hname[0] 2>&1
"PING_RC="+$LASTEXITCODE
if($LASTEXITCODE -ne 0){exit 4}
foreach($line in $reply){if($line -match " in ([0-9.ms]+)$"){"Delay="+$Matches[1]+" Relay="+[bool]($line -match "DERP")}elseif($line -match "no reply|timed out|timeout"){"TIMEOUT"}else{"OTHER"}}

$ErrorActionPreference="Continue"
$d=Join-Path $env:LOCALAPPDATA E850Remote
if(!(Test-Path "$d\ssh_config")){throw "No config"}
$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}

$state=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850 "systemctl show e850-hdmi-init.service e850-debug-kinfo.service -p ActiveState -p Result -p ExecMainStatus; test -d /proc/device-tree/acpm_mfd_bus@11A50000/aud3004x@07/but_zones && test ! -e /proc/device-tree/acpm_mfd_bus@11A50000/but_zones && echo E850_NEW_PATH"
$state | Where-Object {$_ -match "^(E850_NEW_PATH|ActiveState=[a-z]+|Result=[a-z-]+|ExecMainStatus=[0-9]+)$"}
"Launcher="+(Get-FileHash "$d\Open-E850.ps1").Hash
"Listeners="+@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue).Count
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "ea76cd1a434dbfdd9dea81b8326fde85945bfe217b7adb8f1854ffe52671f448"){throw "launcher"}
$lnk=Join-Path ([Environment]::GetFolderPath("Desktop")) "E850 Linux.lnk"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if($s.TargetPath -ne "$PSHOME\powershell.exe" -or $s.Arguments -ne ("-NoProfile -NonInteractive -WindowStyle Hidden -File "+[char]34+$path+[char]34)){throw "shortcut"}
$v=@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){
if($v.Count -eq 1 -and (Get-NetTCPConnection -OwningProcess $v[0].Id -RemoteAddress 127.0.0.1 -RemotePort 15990 -State Established -ErrorAction SilentlyContinue)){"AlreadyConnected=True";exit 0}
throw "listener"}
if($v.Count -eq 1){
$p=$v[0]
if($p.MainWindowTitle -ne "TigerVNC" -or $p.StartTime -gt (Get-Date).AddMinutes(-10) -or (Get-NetTCPConnection -OwningProcess $p.Id -State Established -ErrorAction SilentlyContinue) -or (Get-FileHash $p.Path).Hash -ne "58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9" -or (Get-CimInstance Win32_Process -Filter ("ProcessID="+$p.Id)).CommandLine -notmatch "127\.0\.0\.1::15990"){throw "not orphaned viewer"}
if(!$p.CloseMainWindow() -or !$p.WaitForExit(4000)){throw "viewer still open"}
}elseif($v.Count -gt 1){throw "viewer count"}
Start-Process -FilePath $lnk
Start-Sleep 10
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
```

### WSL Ubuntu에서 전용 보드 화면의 입력과 색 변화 확인

```python
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
tk="""import tkinter as t
w=t.Tk()
w.overrideredirect(True)
w.geometry('320x100+240+250')
w.attributes('-topmost',True)
def yes(e):
 b.config(bg='#157d55',text='E850-96   /   Remote input OK')
 w.update()
 print('E850_CLICK_OK',flush=True)
 w.after(6000,w.destroy)
b=t.Label(w,text='E850-96   /   Input check',fg='white',bg='#164b88',font=('DejaVu Sans',14))
b.pack(fill='both',expand=True)
b.bind('<Button-1>',yes)
w.after(63000,w.destroy)
w.after(600,lambda:print('E850_MAPPED',flush=True))
w.mainloop()
"""
compile(tk,'click','exec')
cmd='cd /run/e850-desktop-$(id -un) && DISPLAY=:90 XAUTHORITY=$PWD/Xauthority HOME=$PWD timeout 69 python3 -I -c \x27import base64;exec(base64.b64decode("'+base64.b64encode(tk.encode()).decode()+'"))\x27'
ps=r"""
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$v=@(Get-Process vncviewer|Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if($v.Count -ne 1){throw "unique viewer required"}
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class E850Window {
 public delegate bool EnumWin(IntPtr h,IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumWindows(EnumWin cb, IntPtr l);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h, out System.Drawing.Rectangle r);
 public static IntPtr Find(uint p) {
 IntPtr found=IntPtr.Zero; int count=0;
 EnumWindows(delegate(IntPtr h,IntPtr l){
 uint id; GetWindowThreadProcessId(h,out id);
 if(id==p && IsWindowVisible(h)) {
 System.Drawing.Rectangle r; GetClientRect(h,out r);
 Console.WriteLine("{0}x{1} minimized={2}",r.Width,r.Height,IsIconic(h));
 if(r.Width==800 && r.Height==600 && !IsIconic(h)){found=h;count++;}
 }
 return true;},IntPtr.Zero);
 if(count!=1) return IntPtr.Zero;return found;
 }
}
"@ -ReferencedAssemblies System.Drawing
$h=[E850Window]::Find($v[0].Id)
if(!$h.ToInt64()){throw "No unique visible E850 view"}
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class E850Test {
[DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hwnd,out System.Drawing.Rectangle r);
[DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd,IntPtr dc,int opt);
[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr hwnd,int msg, int keys,int pos);
}
"@ -ReferencedAssemblies System.Drawing
$size=New-Object System.Drawing.Rectangle
if(![E850Test]::GetClientRect($h,[ref]$size) -or $size.Width -ne 800 -or $size.Height -ne 600){throw "client area"}
function Read-E850Image {
 $b=New-Object System.Drawing.Bitmap(800,600)
 $g=[System.Drawing.Graphics]::FromImage($b); $dc=$g.GetHdc()
 try{$ok=[E850Test]::PrintWindow($h,$dc,3)}finally{$g.ReleaseHdc($dc);$g.Dispose()}
 if(!$ok){throw "capture"}; return $b
}
function Test-E850Pattern($r,$green,$blue,$limit) {
 for($i=0;$i -lt $limit;$i++){
  $b=Read-E850Image
  $ok=$true
  foreach($x in 266,534){foreach($y in 267,333){
   $p=$b.GetPixel($x,$y)
   if([math]::Abs($p.R-$r)+[math]::Abs($p.G-$green)+[math]::Abs($p.B-$blue) -gt 25){$ok=$false}
  }}
  if($ok){"frame="+$i|Write-Host;return $b}
  if($i -in 0,12,23,50,100){Write-Host "sample=$i" $p.R $p.G $p.B}
  $b.Dispose()
  Start-Sleep -Milliseconds 175
 }
 throw "test pattern absent"
}
$b=Test-E850Pattern 22 75 136 42
$b.Dispose()
if([E850Window]::Find($v[0].Id) -ne $h){throw "viewer changed"}
$pos=300*65536+400
$null=[E850Test]::PostMessage($h,512,0,$pos)
Start-Sleep -Milliseconds 100
$null=[E850Test]::PostMessage($h,513,1,$pos)
Start-Sleep -Milliseconds 120
$null=[E850Test]::PostMessage($h,514,0,$pos)
Start-Sleep -Milliseconds 750
$b=Test-E850Pattern 21 125 85 132
if($b.GetPixel(266,267).G -gt 100){
 $name="e850-remote-input-"+(Get-Date -Format "yyyyMMdd-HHmmss")+".png"
 $b.Save("$d\$name",[System.Drawing.Imaging.ImageFormat]::Png)
 $name
 (Get-FileHash "$d\$name").Hash
}else{"NO_COLOR_CHANGE"}
$b.Dispose()
"""
if sys.argv[1]=='dry':
 subprocess.run(['bash','-n','-c',cmd],check=True)
 print('dry',len(cmd),len(ps));sys.exit()
p=subprocess.Popen(['ssh.exe','-T','-F',cfg,'e850',cmd],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
first=p.stdout.readline().strip()
if first==b'E850_MAPPED':
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,timeout=60)
 print('PS',r.returncode,r.stdout.decode('ascii',errors='ignore').strip(),b'test pattern absent' in r.stderr, b'client area' in r.stderr,b'unique viewer required' in r.stderr,b'No unique visible' in r.stderr)
out,err=p.communicate(timeout=72)
print('ssh',p.returncode,'mapped',first==b'E850_MAPPED','click',b'E850_CLICK_OK' in out,'display_error',b'display' in err,'stderr',len(err))
```

### WSL Ubuntu에서 부팅 증거 대조

```python
from pathlib import Path
import re,hashlib,json,zipfile,io
d=Path.home()/'.local/share/e850-evidence/e850-platform-boot-37abc00e55'
import hashlib
from collections import Counter
buf=(d/'session.log').read_bytes()
markers=[b'PLATFORM_FILES_UPDATED',b'OV_SAVED_PREBOOT_GUARD_PASS',b'ORDERLY_REBOOT_REQUEST_SENT',b'SAVED_AUTOMATIC_BOOT_UART_PASS',b'DEFAULT_GUARD_PASS',b'AUTONOMOUS_RC=0']
print([(x.decode(),buf.count(x)) for x in markers])
print('checks',sum(x in buf and b'grep' in x for x in buf.splitlines() if b'Kernel panic' in x or b'E850_CORE STOP' in x))
with zipfile.ZipFile(d/'restored-service.zip') as z:
 assert z.testzip() is None
 k=z.read('e850-platform-startup.kmsg')
 seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k)]
 assert seq==list(range(len(seq)))
 print('prefix',len(k),len(seq),hashlib.sha256(k).hexdigest())
 for key in (b'modalias failure on /acpm_mfd_bus@11A50000/but_zones',b'E850_TMU_INIT COMPLETE',b'E850_TMU_INIT STOP',b'Kernel panic',b'E850_CORE STOP',b'Unexpected interrupt latency',b'EXT4-fs error',b'Buffer I/O error',b'E850_CAMERA_SENSOR_READY device_id=1'):
  print(key.decode(),k.count(key))
for p in sorted(d.iterdir()):
 print(p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
```

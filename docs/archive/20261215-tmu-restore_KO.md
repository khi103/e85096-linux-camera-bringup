# 동일 부팅의 온도 진단 실패와 무선 기동 의존성

2026-12-15 KST. 직전 [온도 진단 수정](20261215-tmu-debug_KO.md) 후보와 기본 서비스의 복구 조건을 확인했다. 완료된 촬영은 반복하지 않았다. 아래 자료는 특정 보드의 복구 이력이다. 새 보드에서 실행하지 않는다.

## 원인과 변경

- 초기 모듈 48개만 Live이고 LITTLE0 검사 후 LITTLE1에서 -16이 반환됐다. 온도는 36/36/34°C, emul_call=0, taint=12288. 기존 HDMI 스크립트가 아직 없는 sensor1/driver를 확인하다가 중단했다. HDMI 브리지 동작 전이며 /run/e850-hdmi-init는 비어 있다. 내장 MANIFEST에 서비스의 6개 파일 길이와 SHA-256이 포함돼 있어 TMU 변경과 동시에 갱신해야 한다.
- 실제 e850-wifi는 아직 실행되지 않았다. 기존 코드로는 이 부팅의 seq1220에서 중단할 수 있다. 벤더 drivers/mmc/host/dw_mmc.c 4311–4325에서 타이머가 CMD_DONE 또는 CMD_ERROR 인터럽트 대기를 확인하면 경고 후 돌아간다. 경고 하나로 정상이나 저장 실패를 확정할 수 없다. 같은 부팅에서 seq1248에 root 재마운트, ext4 errors_count=0, 부팅 영역 읽기 전용과 저장 환경 일치를 확인했다.
- [추가 패치](../../tools/functional-acceptance/wlan-boot/verified-storage-history.patch)는 기존 APM 보정 직후에 적용한다. 최초 drain의 정확히 일치하는 단일 과거 기록만 검토 대상으로 분류한다. 플랫폼 기록과 처음부터 해당 레코드까지 일치하고 후속 root 재마운트 및 현재 rw와 ext4 무오류를 요구한다. REVIEW로 남기며 원문을 보존한다. 새 지연, 다른 컨트롤러, 연속성 손실, 저장소 오류나 안전 장애는 계속 중단한다.
- [기존 시험 제어기](../../tools/boot-stabilization/e850-ov-functional-trial.py)의 복구 분기는 이전 활성화 기록과 다른 부팅을 거부한다. WSL Ubuntu에서 `python3 -I tools/boot-stabilization/e850-ov-functional-trial.py --review-tmu-repair`로 준비를 검사한다. 별도 승인 전 --approved-tmu-repair는 실행하지 않는다. 이 분기는 COM12와 FTDI 확인, 부팅·온도·기존 파일·모듈·커널 원문 검사 후 /opt/e850-tmu-restore-<난수> 아래에 초기 로그와 이전 platform, hdmi.py, wifi.py를 보존한다. 각 renameat2 교환은 개별 원자 연산이다. 도중에 중단되면 새 실행이나 재부팅 전에 현재 파일과 백업의 해시 및 실제 적재 상태부터 대조한다. 자동 재시도와 언로드는 없다. 플랫폼 성공 후 종속 서비스 시작 요청은 연결 합격과 구별한다.
- 즉시 구동 서비스에는 시험 제어기를 설치하지 않는다. HDMI의 현재 서비스 확인과 향후 별도 시험 제어기의 과거 고정 해시 검사는 별개이므로 다음 시험 전에 배포본의 신원을 다시 맞춰야 한다.

## WSL Ubuntu 관측과 과거 로그 재생

아래 처음 세 블록은 저장소 루트에서 Python -I 표준 입력으로 실행한 COM12 읽기 항목이다. sys.argv[1]은 비공개 현재 부팅 해시, sys.argv[2]는 dry 또는 live이다. 세 번째는 첫 HDMI 조회에서 출력하지 않은 ext4 오류 카운터를 확인한다. 마지막 블록의 d는 비공개 e850-ov-trial-20261215-163650-b07f47 경로다. 저장 파일과 건강 상태를 모의하고 실제 커널 기록을 재생했다. 실제 기동은 포함하지 않는다.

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
extra=[
"""cd /opt/e850-platform || exit 24; for x in startup.py startup-plan.json authorized fimc-is.ko snapshot.ko /etc/systemd/system/e850-platform.service /run/e850-platform-startup.log /run/e850-platform-startup.kmsg; do echo FILE=${x##*/}:$(sha256sum "$x" |cut -d" " -f1); done; systemctl list-units --failed --plain --no-legend --no-pager|awk '{print "FAILUNIT="$1}'; echo EARLIEST=$(python3 -I -c 'import os; f=os.open("/dev/kmsg",os.O_RDONLY|os.O_NONBLOCK);os.lseek(f,0,0);print(os.read(f,65536).split(b",")[1].decode())'); echo DEVS=$(find /dev -maxdepth 1 -name 'video*' |wc -l)""",
"""journalctl -b -k -o cat --no-pager |grep -E '^E850_TMU_INIT|Unexpected interrupt latency|EXT4-fs error|I/O error|[[:space:]]BUG:' |sed -E 's/[^[:alnum:]=.-]/_/g;s/^/KERNEL=/'|cut -c1-108; test "$(systemctl show --value -p ActiveState e850-platform.service)" = failed && echo STATE=failed; for n in /sys/bus/platform/devices/10070000.*; do echo TDRIVER=${n##*/}:$(basename "$(readlink -f "$n/driver")"); done; for c in /sys/class/thermal/cooling_device*; do echo COOL=$(cat "$c/type"):$(cat "$c/max_state"); done; echo GFX=$(find /sys/class/devfreq/ -mindepth 1 -maxdepth 1|wc -l)"""]
extra.extend([
"""for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat $z/type):$(cat $z/temp):$(cat $z/mode); done; echo EMUL=$(cat /sys/kernel/debug/exynos-thermal/emul_call); echo TAINT=$(cat /proc/sys/kernel/tainted); awk '{n++;if($5!="Live")b++} END {print "LIVE="(n-b)":"n}' /proc/modules; stat -c 'MODE=%n:%u:%g:%a' /opt /opt/e850-platform /opt/e850-platform/* /run/e850-platform-startup.*; echo RECOVERY=$(find /opt -maxdepth 1 -name 'e850-platform.tmu-*'|wc -l); echo FREE=$(df -k --output=avail /opt|tail -1|tr -d ' ')""",
"""for u in e850-wifi e850-hdmi-init e850-platform e850-remote-dns e850-tailscaled e850-access wpa_supplicant@wlan0; do echo SERVICE=$u:$(systemctl show --value -p ActiveState $u.service):$(systemctl show --value -p Result $u.service); done; systemctl list-units --all 'e850-desktop@*.service' --no-legend --plain --no-pager|awk '{print "GUI="$2":"$3":"$4}'; python3 -I -c 'import ctypes;print("LIBC="+str(hasattr(ctypes.CDLL(None),"renameat2")))'; echo ENV=$(test "$(cat /sys/block/mmcblk0boot1/force_ro)" = 1 && head -c 131072 /dev/mmcblk0boot1 |sha256sum|cut -d" " -f1)"""])
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:MODE|LIBC|ENV|RECOVERY|FREE|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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
extra=[
"""for x in /usr/local/libexec/e850-wlan-boot.py /etc/systemd/system/e850-wifi.service /opt/e850-hdmi-init/startup.py /etc/systemd/system/e850-hdmi-init.service /run/e850-hdmi-init.log;do echo FILE=${x##*/}:$(sha256sum "$x"|cut -d" " -f1);done; echo RUNDIR=$(ls -A /run/e850-hdmi-init|wc -l); echo LATENCY=$(grep -c 'Unexpected interrupt latency' /usr/local/libexec/e850-wlan-boot.py); echo HDMILAT=$(grep -c 'Unexpected interrupt latency' /opt/e850-hdmi-init/startup.py); echo EMMC=$(cat /sys/block/mmcblk0/stat|awk '{print $9}'); echo HDMISTATE=$(tail -1 /run/e850-hdmi-init.log|tr -cs 'a-zA-Z0-9' '_')""",
"""journalctl -b -k -o cat --no-pager |grep -Ei 'mmcblk0|dwmmc|end_request|I/O error|timeout|EXT4-fs error|\[BUG\]|WARNING: CPU:|SERROR|kernel panic' | sed -E 's/[0-9a-fA-F]{8,}/HEX/g;s/[^[:alnum:]=.-]/_/g;s/^/STORAGE=/'|cut -c1-114 |tail -22; echo CORE=$(systemctl show -p NeedDaemonReload --value e850-platform.service); echo WIFIUNIT=$(systemctl show -p NeedDaemonReload --value e850-wifi.service); echo REAL=$(systemctl list-unit-files 'e850-desktop@*.service' --no-legend --no-pager |grep -c enabled); echo AVAIL=$(systemctl is-active systemd-networkd.service)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:RUNDIR|LATENCY|HDMILAT|HDMISTATE|EMMC|CORE|WIFIUNIT|REAL|AVAIL|STORAGE|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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
extra=[r"""cd /opt/e850-hdmi-init || exit 24; grep -c '^MANIFEST=' startup.py|sed 's/^/COUNT=/'; for f in startup.py /usr/local/libexec/e850-wlan-boot.py /sys/fs/ext4/mmcblk0p24/errors_count; do stat -c 'MODE=%n:%u:%g:%a' "$f"; done; echo ERRORS=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); echo GUI=$(find /etc/systemd/system/multi-user.target.wants -name 'e850-desktop@*.service'|wc -l); grep -E '^(Requires|Wants|After|Before|ExecStartPost)=' /etc/systemd/system/e850-wifi.service|tr ' ' _|sed 's/^/ENTRY=/'"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

```python
import runpy,types,contextlib,os
from unittest.mock import patch
trial=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
worker=trial['tmu_worker']()
raw=(d/'restored-service.zip').read_bytes()
assert trial['sha'](raw)=='860cb8f2a169124097715b018c23165a7aaba1ff37eeefa7cf28280bca575680'
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 assert z.testzip() is None
 b=z.read('e850-platform-startup.kmsg')
assert trial['sha'](b)=='261a3741bf109f38f086530a1c405449f0f1a231ce63c9102adaaef77d9dd3f9'
rows=re.findall(rb'(?m)^\d+,\d+,\d+,[^;\n]+;.*\n(?: .*\n)*',b)
assert b==b''.join(rows)
w={'__name__':'test'}
exec(worker,w)
i=next(i for i,r in enumerate(rows) if w['LATENCY'] in r)
assert i==1220
def replay(rs,archive=b,healthy=True,later=False):
 mon=w['KernelMonitor'].__new__(w['KernelMonitor'])
 vars(mon).update(last=-1,history=None if later else bytearray(),fd=4567,wlbt_starting=False,wlbt_progress=0,review_count=0)
 w.update(root_healthy=lambda:healthy,file_mode=lambda p,m:True)
 with patch.object(os,'read',side_effect=rs+[BlockingIOError()]),patch.object(Path,'stat',return_value=types.SimpleNamespace(st_size=len(archive))),patch.object(Path,'read_bytes',return_value=archive),contextlib.redirect_stderr(io.StringIO()) as out:
  try:mon.drain()
  except RuntimeError as e:return str(e)
 return ('OK',mon.last,'EARLY_MMC_REVIEW' in out.getvalue())
print(len(rows),replay(rows))
assert replay(rows)==('OK',len(rows)-1,True)
def changed(a,z):return rows[:i]+[rows[i].replace(a,z)]+rows[i+1:]
cases=[replay(rows,archive=a) for a in [b'',b[1:],b+rows[i],b.replace(b're-mounted',b'no-remount')]]
cases += [replay(rows,healthy=False),replay(rows,later=True),replay(rows[1:]),replay(changed(b'dwmmc0',b'dwmmc2')),replay(changed(b'4,1220',b'3,1220'))]
for fault in (b'Unexpected interrupt latency',b'EXT4-fs error',b'Buffer I/O error',b'mmc0: error -110',b'JBD2: abort',b'Kernel panic',b'WARNING: CPU:',b'acpm_tmu IPC error',b'dwmmc_exynos 12100000.dwmmc0: CTO timeout'):
 cases.append(replay(rows+[b'4,%d,17000000,-;'%len(rows)+fault+b'\n']))
assert all(type(x)==str for x in cases)
assert replay(rows[:i])==('OK',i-1,False)
print('REPLAY_PASS 2 positive',len(cases),'negative')
```

## 실제 적용 및 원격 세션 확인

f86f626 적용. WSL Ubuntu에서 독립 FTDI 접근을 위해 기존 WSL 루트 실행 경로로 --approved-tmu-repair를 한 번 실행했다. 다음은 Windows PowerShell 입력을 포함한 확인 코드다. 계정·주소·부팅 ID·키는 저장하지 않는다. 이전 [원격 입력 시험](20261215-host-evidence_KO.md)을 재사용했다. 이전 버전의 원격 창 연결 시도에서 수신 및 화면 변화 확인에 실패했다. 네트워크 복구 이전의 재시도에서는 SSH 자체가 연결되지 않았다.

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --approved-tmu-repair
```

### 동일 부팅의 기동 결과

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
extra.append("""echo MODULES=$(grep -c '^MODULE_LOAD_PASS ' /run/e850-platform-startup.log); echo HDMIPASS=$(grep -c '^AUTONOMOUS_HDMI_INIT_PASS' /run/e850-hdmi-init.log); echo TMU=$(journalctl -b -k --no-pager -o cat|grep -c '^E850_TMU_INIT COMPLETE'); echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); echo WARN=$(journalctl -b -u e850-wifi --no-pager -o cat |grep -c '^WLAN_KMSG_EARLY_MMC_REVIEW'); for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode"); done; echo BOOTRO=$(cat /sys/block/mmcblk0boot1/force_ro)""")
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
labels=r'(?:TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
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

### 전용 SSH 및 실행기 확인

```powershell
$ErrorActionPreference="Continue"
$d=Join-Path $env:LOCALAPPDATA E850Remote
if(!(Test-Path "$d\ssh_config")){throw "No config"}
$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}

"Launcher="+(Get-FileHash "$d\Open-E850.ps1").Hash
"Listeners="+@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue).Count
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "46d84acc4d8af8cd3cc32aa844b3397a64133962266a34562a1119a9344410c5"){throw "launcher"}
$lnk=Join-Path ([Environment]::GetFolderPath("Desktop")) "E850 Linux.lnk"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if($s.TargetPath -ne "$PSHOME\powershell.exe" -or $s.Arguments -ne ("-NoProfile -NonInteractive -WindowStyle Hidden -File "+[char]34+$path+[char]34)){throw "shortcut"}
$v=@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){throw "listener"}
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

## 18시 정상 재부팅 검증

WSL Ubuntu에서 4fd490b 기준 `wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --approved-settled-boot`를 한 번 실행했다. 이전 복구 직후의 저장 프로필과 설치 파일에 고정한 이력용 명령이다. 이미 실행한 진입점을 새 보드에 사용하지 않는다. 자동 시작 성공은 플랫폼 서비스의 세 차례 정상 온도, 신규 TMU 완료, 모듈 순서와 서비스 종료 상태를 함께 확인한다. 아래 두 블록은 WSL root의 비공개 결과 폴더 e850-tmu-boot-498c58648c를 d로 설정하고 pathlib.Path, re, hashlib, json, zipfile, io를 가져온 뒤 실행한 판독 본문이다. 원문은 외부로 보내지 않는다. session.log에는 검사 명령이 들어 있어 단순 문자열 검색으로 kernel panic 여부를 판단할 수 없다. 실제 결과는 startup.kmsg와 구분한다.

```python
print([(p.name,p.stat().st_size) for p in d.iterdir()])
lines=(d/'session.log').read_bytes().decode(errors='replace').splitlines()
print([l[:115] for l in lines if re.match(r'^(?:OV_|KMSG_ARCHIVE|RESUME_SCRIPT|AUTONOMOUS_RC|RuntimeError|FileNotFoundError|Traceback|STOP:|ACM_STOP:|ORDERLY_REBOOT|SAVED_AUTOMATIC_BOOT|ERR:)',l)][-6:])
if (d/'restored-boot.json').exists():
 boot=json.loads((d/'restored-boot.json').read_text())['boot']
 print("DIGEST",hashlib.sha256(boot.encode()).hexdigest())
if (d/'restored-service.zip').exists() and zipfile.is_zipfile(d/'restored-service.zip'):
 with zipfile.ZipFile(d/'restored-service.zip') as z:
  assert z.testzip() is None
  result=json.loads(z.read('result.json'));assert result['boot']==boot
  print(result['rc'],result.get('service'))
  s=z.read('e850-platform-startup.log').decode().splitlines()
  print([v[:128] for v in s if v.startswith(('E850_THERMAL_READY_SAMPLE','STOP:', 'AUTONOMOUS_DRIVER_INIT_PASS'))])
  print('loads',sum(v.startswith('MODULE_LOAD_PASS') for v in s))

buf='\n'.join(lines);start=buf.find('Restarting system')
assert start>0
print('fault records',len(re.findall(r'(?m)^.*(?:Kernel panic|E850_CORE STOP).*$',buf[start:])), 'diagnostic search', len([s for s in lines if ('Kernel panic' in s or 'E850_CORE STOP' in s) and 'grep' in s]))
print('UART marker',buf.count('SAVED_AUTOMATIC_BOOT_UART_PASS'))

```

```python
import hashlib
from collections import Counter
buf=(d/'session.log').read_bytes()
markers=[b'OV_SAVED_PREBOOT_GUARD_PASS',b'ORDERLY_REBOOT_REQUEST_SENT',b'SAVED_AUTOMATIC_BOOT_UART_PASS',b'DEFAULT_GUARD_PASS',b'AUTONOMOUS_RC=0']
print([(x.decode(),buf.count(x)) for x in markers])
print('checks',sum(x in buf and b'grep' in x for x in buf.splitlines() if b'Kernel panic' in x or b'E850_CORE STOP' in x))
with zipfile.ZipFile(d/'restored-service.zip') as z:
 assert z.testzip() is None
 k=z.read('e850-platform-startup.kmsg')
 seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k)]
 assert seq==list(range(len(seq)))
 print('prefix',len(k),len(seq),hashlib.sha256(k).hexdigest())
 for key in (b'E850_TMU_INIT COMPLETE',b'E850_TMU_INIT STOP',b'Kernel panic',b'E850_CORE STOP',b'Unexpected interrupt latency',b'EXT4-fs error',b'Buffer I/O error',b'E850_CAMERA_SENSOR_READY device_id=1'):
  print(key.decode(),k.count(key))
for p in sorted(d.iterdir()):
 print(p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest() if p.name.endswith(('zip','json')) else '')
```

Windows PowerShell에서 현재 등록된 단일 보드와 전용 뷰어를 확인한다. 이미 연결된 경우 바로가기를 중복으로 열지 않는다. 이후 이 문서의 11초 유지 버전으로 보드 클릭 수신과 Windows 화면 변화를 확인했다. COM12에서는 앞서 14개 항목을 검사한 동일 본문을 이번 부팅 해시에 맞춰 사용한다.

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
$reply=& $t ping --timeout=4s --c=3 --until-direct=false $hname[0] 2>&1
foreach($line in $reply){if($line -match " in ([0-9.ms]+)$"){"Delay="+$Matches[1]+" Relay="+[bool]($line -match "DERP")}elseif($line -match "timed out|timeout"){"TIMEOUT"}else{"OTHER"}}

$ErrorActionPreference="Continue"
$d=Join-Path $env:LOCALAPPDATA E850Remote
if(!(Test-Path "$d\ssh_config")){throw "No config"}
$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}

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

## 무선 절전과 원격 전송 지연 비교 조건

WSL의 공급자 소스에서 cfg80211_ops.c의 slsi_set_power_mgmt 및 mlme.c의 slsi_mlme_powermgt_unlocked 경로를 확인했다. 무선 주파수와 송신 출력을 유지하고 연결된 station의 절전 요청만 60초 동안 변경한다. 기존 모드가 on일 때만 사용하며 보드의 transient 타이머가 먼저 준비돼야 한다. 아래 세 본문은 격리 모의, COM12 한시 설정, 원복 확인 순서다. 신규 보드 설치 절차가 아니다.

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
extra=[r"""set -eu; test "$(cat /proc/sys/kernel/tainted)" = 12288; test "$(cat /sys/kernel/debug/exynos-thermal/emul_call)" = 0; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; systemctl is-active --quiet e850-wifi; test "$(cat /sys/class/net/wlan0/operstate)" = up; test "$(iw dev wlan0 get power_save)" = "Power save: on"; n=0; for z in /sys/class/thermal/thermal_zone*; do test "$(cat $z/mode)" = enabled; t=$(cat $z/temp); test $t -ge 5000 && test $t -lt 50000 && test $t != 10000 || exit 8; n=$((n+1)); done; test "$n" = 3; echo QUALIFIED=1""",r"""set -eu; test "$(cat /sys/class/net/wlan0/operstate)" = up; test "$(iw dev wlan0 get power_save)" = "Power save: on"; systemd-run --quiet --unit=e850-wlan-ps-return --on-active=60s --timer-property=AccuracySec=1s /usr/sbin/iw dev wlan0 set power_save on; systemctl is-active --quiet e850-wlan-ps-return.timer; echo RESTORE=armed; iw dev wlan0 set power_save off; iw dev wlan0 get power_save|awk '{print "PS="$3}'; echo NET=$(cat /sys/class/net/wlan0/operstate)"""]
for scenario in ['good','hot','ten','link','timer','arm','taint','mode','off']:
 fake=r"""
cat(){ case "$1" in
 */tainted) if test "$caseid" = taint;then echo 12289;else echo 12288;fi;;
 */mode) if test "$caseid" = mode;then echo disabled;else echo enabled;fi;;
 */temp) if test "$caseid" = ten;then echo 10000;elif test "$caseid" = hot;then echo 50000;else echo 39000;fi;;
 */operstate) if test "$caseid" = link;then echo down;else echo up;fi;;
 *) echo 0;; esac; }
iw(){ case "$*" in *"get power_save") if test "$caseid" = off;then echo "Power save: off";else echo "Power save: on";fi;; *"set power_save off") echo MUTATION;; *) exit 4;; esac; }
systemd-run(){ test "$caseid" != arm; }
systemctl(){ if [[ "$*" == *".timer" ]];then test "$caseid" != timer;else return 0;fi; }
"""
 for s in extra:
  s=s.replace('/sys/class/thermal/thermal_zone*','zone0 zone1 zone2')
  r=subprocess.run(['bash','-c','caseid='+scenario+'\n'+fake+'\n'+s],capture_output=True)
  if r.returncode:break
 assert (b'MUTATION' in r.stdout)==(scenario=='good'),scenario
print('PS_GUARD_1_PLUS_8')
```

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
extra=[r"""set -eu; test "$(cat /proc/sys/kernel/tainted)" = 12288; test "$(cat /sys/kernel/debug/exynos-thermal/emul_call)" = 0; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; systemctl is-active --quiet e850-wifi; test "$(cat /sys/class/net/wlan0/operstate)" = up; test "$(iw dev wlan0 get power_save)" = "Power save: on"; n=0; for z in /sys/class/thermal/thermal_zone*; do test "$(cat $z/mode)" = enabled; t=$(cat $z/temp); test $t -ge 5000 && test $t -lt 50000 && test $t != 10000 || exit 8; n=$((n+1)); done; test "$n" = 3; echo QUALIFIED=1""",r"""set -eu; test "$(cat /sys/class/net/wlan0/operstate)" = up; test "$(iw dev wlan0 get power_save)" = "Power save: on"; systemd-run --quiet --unit=e850-wlan-ps-return --on-active=60s --timer-property=AccuracySec=1s /usr/sbin/iw dev wlan0 set power_save on; systemctl is-active --quiet e850-wlan-ps-return.timer; echo RESTORE=armed; iw dev wlan0 set power_save off; iw dev wlan0 get power_save|awk '{print "PS="$3}'; echo NET=$(cat /sys/class/net/wlan0/operstate)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:QUALIFIED|RESTORE|PS|NET|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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
extra=[r"""echo TIMER=$(systemctl show --value -p ActiveState e850-wlan-ps-return.timer); echo OUTCOME=$(systemctl show --value -p Result e850-wlan-ps-return.service); for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat $z/type):$(cat $z/temp):$(cat $z/mode);done; echo TAINT=$(cat /proc/sys/kernel/tainted); echo STATE=$(cat /sys/class/net/wlan0/operstate); echo FAILED=$(systemctl list-units --failed --no-legend --plain --no-pager|wc -l)""",r"""for i in 1 2; do ss -ntio state established|awk '/:(2222|15990)[[:space:]]/{print "QUEUE="$1":"$2;getline;for(k=1;k<=NF;k++)if($k~/^(rtt:|rto:|bytes_sent:|bytes_retrans:|bytes_acked:|retrans:|pmtu:|mss:|lastack:|lastsnd:|lastrcv:)/) print "SOCK="$k}';iw dev wlan0 link |awk '/signal:/{print "SIGNAL="$2}'; iw dev wlan0 get power_save|awk '{print "PS="$3}'; sleep 1; done; for n in rx_errors tx_errors rx_dropped tx_dropped; do echo NET=$n:$(cat /sys/class/net/wlan0/statistics/$n);done""",r"""journalctl -b -u e850-tailscaled -u e850-access -u wpa_supplicant@wlan0 --no-pager -o cat|grep -Eio 'CTRL-EVENT-[A-Z-]+|Authentication failed|timed out|link change|magicsock: derp-[0-9]+ connected|Connection reset|no route to host|connection closed|handshake failed|accepted publickey|session opened|session closed|failed to connect|dial tcp|i/o timeout|client not responding|broken pipe|timeout, client not responding'|sort|uniq -c|awk '{$1=$1;gsub(/ /,"_");print "EVENT="$0}';journalctl -b -k -o cat --no-pager|grep -Eio 'scsc.*panic|firmware panic|thermal shutdown|Unexpected interrupt latency|timed out|TX queue timeout|[[:space:]]BUG:|WARNING: CPU:' |wc -l|sed s/^/REVIEW=/"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:TIMER|OUTCOME|QUEUE|SOCK|SIGNAL|PS|NET|REVIEW|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

## 동일 부팅 복구와 터널 단절 재확인

앞선 부팅의 초기 중단이 기록된 경우를 보존하고 재생했다. 아래 WSL Python 본문은 순서대로 실제 재생, 복구 결과, TCP·무선 관측이다. d는 WSL 비공개 e850-tmu-boot-e8a176aad6 경로다. 앞선 Windows 실행 코드에서 실행기 해시를 ea76cd1a434dbfdd9dea81b8326fde85945bfe217b7adb8f1854ffe52671f448로 갱신했다. 클릭 시험의 두 번째 관측은 초록 화면 유지 시간을 2300에서 11000 ms로 늘려 전송 지연을 구분한다.

```python
import runpy
m=runpy.run_path("tools/boot-stabilization/e850-ov-functional-trial.py")
test=m['restored_records']
bad=(d/'restored-service.zip').read_bytes()
good=(d.parent/'e850-ov-trial-20261215-155945-08f310/restored-service.recovered.zip').read_bytes()
assert m['sha'](bad)=='53cd39966a5f87bdab6e18423ad2f1fddae229f29c7f0676b7ef6b179ce2cc9a'
assert m['sha'](good)=='fc1d033426889cc97fe388cd32273ea2241b34749dd3e24a41a9bf6a905a2707'
def boot(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:return json.loads(z.read('result.json'))['boot']
assert test(good,boot(good),['0'])[0]['rc']==0
for b,want,rc,msg in [(bad,boot(bad),'1','Pre-monitor temperature STOP LITTLE1 mC=unrecorded'),(bad,boot(bad),'0','Missing startup'),(bad,boot(good),'1','Restored service boot differs'),(good,boot(bad),'0','Restored service boot differs')]:
 try:test(b,want,[rc])
 except RuntimeError as e:assert str(e).startswith(msg)
 else:raise AssertionError('accepted')
print('R83_ARCHIVE_PASS 1+4')
```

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
labels=r'(?:SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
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
extra=[r"""for i in 1 2; do ss -ntio state established|awk '/:(2222|15990)[[:space:]]/{print "QUEUE="$1":"$2;getline;for(k=1;k<=NF;k++)if($k~/^(rtt:|rto:|bytes_sent:|bytes_retrans:|bytes_acked:|retrans:|pmtu:|mss:|lastack:|lastsnd:|lastrcv:)/) print "SOCK="$k}';iw dev wlan0 link |awk '/signal:/{print "SIGNAL="$2}'; iw dev wlan0 get power_save|awk '{print "PS="$3}'; sleep 1; done; for n in rx_errors tx_errors rx_dropped tx_dropped; do echo NET=$n:$(cat /sys/class/net/wlan0/statistics/$n);done""",r"""journalctl -b -u e850-tailscaled -u e850-access -u wpa_supplicant@wlan0 --no-pager -o cat|grep -Eio 'CTRL-EVENT-[A-Z-]+|Authentication failed|timed out|link change|magicsock: derp-[0-9]+ connected|Connection reset|no route to host|connection closed|handshake failed|accepted publickey|session opened|session closed|failed to connect|dial tcp|i/o timeout|client not responding|broken pipe|timeout, client not responding'|sort|uniq -c|awk '{$1=$1;gsub(/ /,"_");print "EVENT="$0}';journalctl -b -k -o cat --no-pager|grep -Eio 'scsc.*panic|firmware panic|thermal shutdown|Unexpected interrupt latency|timed out|TX queue timeout|[[:space:]]BUG:|WARNING: CPU:' |wc -l|sed s/^/REVIEW=/"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:QUEUE|SOCK|SIGNAL|PS|NET|REVIEW|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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
$reply=& $t ping --timeout=4s --c=3 --until-direct=false $hname[0] 2>&1
foreach($line in $reply){if($line -match " in ([0-9.ms]+)$"){"Delay="+$Matches[1]+" Relay="+[bool]($line -match "DERP")}elseif($line -match "timed out|timeout"){"TIMEOUT"}else{"OTHER"}}

$ErrorActionPreference="Continue"
$d=Join-Path $env:LOCALAPPDATA E850Remote
if(!(Test-Path "$d\ssh_config")){throw "No config"}
$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}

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
if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){throw "listener"}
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
$reply=& $t ping --timeout=4s --c=3 --until-direct=false $hname[0] 2>&1
foreach($line in $reply){if($line -match " in ([0-9.ms]+)$"){"Delay="+$Matches[1]+" Relay="+[bool]($line -match "DERP")}elseif($line -match "timed out|timeout"){"TIMEOUT"}else{"OTHER"}}

$ErrorActionPreference="Continue"
$d=Join-Path $env:LOCALAPPDATA E850Remote
if(!(Test-Path "$d\ssh_config")){throw "No config"}
$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
foreach($test in "timed out","Connection refused","Connection closed","no route","denied","verification failed","reset","not resolve"){if($r -match $test){"SSH="+$test}}

"Launcher="+(Get-FileHash "$d\Open-E850.ps1").Hash
"Listeners="+@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue).Count
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)

$v=@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if($v.Count -eq 1){
$p=$v[0]
"Age="+[int]((Get-Date)-$p.StartTime).TotalSeconds
"OnlyTiger="+($p.MainWindowTitle -eq "TigerVNC")
"Target="+((Get-CimInstance Win32_Process -Filter ("ProcessID="+$p.Id)).CommandLine -match "127\.0\.0\.1::15990")
"ActiveSockets="+@(Get-NetTCPConnection -OwningProcess $p.Id -State Established -ErrorAction SilentlyContinue).Count
}
if($v.Count -eq 1){"Responding="+$v[0].Responding}
$remote=& ssh.exe -T -F "$d\ssh_config" e850 "cd /run/e850-desktop-`$(id -un) && DISPLAY=:90 XAUTHORITY=`$PWD/Xauthority xdpyinfo 2>/dev/null |grep dimensions; ss -ntio state established 2>/dev/null" 2>&1
foreach($line in $remote){if($line -match "dimensions: +([0-9]+x[0-9]+)"){"Remote="+$Matches[1]}elseif($line -match "^\d+ \d+$"){"Queues="+$line}elseif($line -match "rtt:([0-9./]+)"){"RTT="+$Matches[1]}}

```

```diff
- w.after(2300,w.destroy)
+ w.after(11000,w.destroy)
-w.after(23000,w.destroy)
+w.after(34000,w.destroy)
-cmd='cd /run/e850-desktop-$(id -un) && DISPLAY=:90 XAUTHORITY=$PWD/Xauthority HOME=$PWD timeout 28 python3 -I -c \x27import base64;exec(base64.b64decode("'+base64.b64encode(tk.encode()).decode()+'"))\x27'
+cmd='cd /run/e850-desktop-$(id -un) && DISPLAY=:90 XAUTHORITY=$PWD/Xauthority HOME=$PWD timeout 40 python3 -I -c \x27import base64;exec(base64.b64decode("'+base64.b64encode(tk.encode()).decode()+'"))\x27'
- for($i=0;$i -lt 24;$i++){
+ for($i=0;$i -lt 50;$i++){
- r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,timeout=20)
+ r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,timeout=30)
-out,err=p.communicate(timeout=33)
+out,err=p.communicate(timeout=44)
```

## 부팅 초기 온도 판정 및 I²C 소스

615b720에서 한 차례 정상 재부팅했다. systemd의 e850-platform 실행은 14.392207초에 시작해 Temperature STOP LITTLE1로 중단했다. 7.4초 단계에서 온도 영역 등록 중 -22가 확인됐으나 직전의 -16과 다른 경로이며 최초 온도는 출력하지 않았다. 118초 시점에는 3회 모두 37–38°C, enabled, emul_call=0이었다. 과거 READ_TEMP의 10°C 사례를 이번 수치로 가정하지 않는다. 안정화 시간은 가설이다. 활성화 시작을 22초 이후로 옮기고 세 번의 연속 정상 판독과 각 단계의 기존 검사를 모두 요구한다. 원래 기준을 통과하지 못하면 1회라도 즉시 중단한다. 이전 실패의 원본이 없는 경우 강제로 성공 판정을 만들지 않는다.

WSL Ubuntu에서 동일 제어기의 --review-tmu-settle을 확인했다. --approved-tmu-settle은 이번 부팅에 한정한 복구 경로다. 이전 두 시작 파일과 로그를 백업한 뒤 startup.py와 HDMI 검증 목록만 교환한다. 최초 단계에서 중단하여 kmsg가 생성되지 않은 경우에도 /dev/kmsg seq0부터 전부 검사한다. 펌웨어, 커널, DT, 사용자 계정은 바꾸지 않는다.

아래는 실제 사용한 Python 본문이다. 순서대로 COM12 최초 실패, 후속 온도, 준비 시간 모의, WSL I²C 패치와 두 오버레이 빌드다. 공통 erd3830-pmic.dtsi 입력 해시를 검사하고 메타데이터를 codec 아래로 옮긴다. 기존 파일은 삼성 GPL-2.0 원문을 유지한다. 교수님 저장소를 입력으로 사용하지 않는다. 원본 식별용 r3 커밋은 3b6b9ca5103485746684be1921bc01c0c04c8420이다. 생성된 DTBO는 개인 개발 트리의 호스트 비교용이며 설치할 병합 DTB와 구분한다.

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
extra=[r"""for f in /run/e850-platform-startup.log /run/e850-platform-startup.kmsg /run/e850-hdmi-init.log; do if test -f "$f";then echo SZ=$(stat -c %s "$f");echo HASH=$(sha256sum "$f"|cut -d" " -f1);fi;done; tail -4 /run/e850-platform-startup.log |sed -E 's/[^A-Za-z0-9_.:-]/_/g;s/^/LOG=/'|cut -c1-128;systemctl show e850-platform.service -p ActiveState -p Result -p ExecMainStatus -p ConditionResult|sed 's/=/:/;s/^/SERVICE=/'; echo TAINT=$(cat /proc/sys/kernel/tainted); echo EARLIEST=$(python3 -I -c 'import os; f=os.open("/dev/kmsg",os.O_RDONLY|os.O_NONBLOCK);os.lseek(f,0,0);print(os.read(f,65536).split(b",")[1].decode())')""",r"""for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat $z/type):$(cat $z/temp):$(cat $z/mode); done; echo EMUL=$(cat /sys/kernel/debug/exynos-thermal/emul_call); echo CPU=$(cat /sys/devices/system/cpu/online); echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); awk '{n++;if($5!="Live")b++} END {print "LIVE="(n-b)":"n}' /proc/modules; systemctl list-units --failed --plain --no-legend --no-pager|awk '{print "FAILUNIT="$1}';journalctl -b -k --no-pager -o cat|grep -E '^E850_TMU_INIT|Unexpected interrupt latency|EXT4-fs error|I/O error|[[:space:]]BUG:|WARNING: CPU:|E850_CORE STOP'|sed -E 's/[^A-Za-z0-9_.:-]/_/g;s/^/KERNEL=/'|cut -c1-115"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:CPU|SZ|HASH|EXT4|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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
extra=[r"""journalctl -b -k --no-pager -o short-monotonic|grep -Ei 'therm|tmu|10070000|critical temp|overheat|acpm.*(error|timeout)|I/O error|latency'|tail -20|sed -E 's/[^a-zA-Z0-9.=-]/_/g;s/^/KERNEL=/'|cut -c1-122; for u in e850-platform e850-wifi e850-hdmi-init e850-tailscaled e850-access e850-remote-dns;do echo SERVICE=$u:$(systemctl show -p ActiveState --value $u.service):$(systemctl show -p ExecMainStartTimestampMonotonic --value $u.service);done; echo UPTIME=$(cut -d. -f1 /proc/uptime)""",r"""for k in 1 2 3; do for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat $z/type):$(cat $z/temp):$(cat $z/mode); done; sleep 0.3; done; echo ACTIVE=$(find /run/e850-hdmi-init -mindepth 1 |wc -l);echo ENV=$(test "$(cat /sys/block/mmcblk0boot1/force_ro)" = 1 && head -c 131072 /dev/mmcblk0boot1 |sha256sum|cut -d" " -f1);echo LOG=$(stat -c %a /run/e850-platform-startup.log)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:UPTIME|ACTIVE|ENV|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

```python
import runpy,types
from pathlib import Path
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
s=m['stable_startup']((Path.home()/'.local/share/e850-evidence/e850-tmu-cuE5LLae/candidate/startup.py').read_bytes()).decode()
scope={'P':Path}
exec(s[s.index('def need('):s.index('def read(')]+s[s.index('def temps('):s.index('class Monitor:')]+s[s.index('def main('):s.index('    dt_preflight();paths=files()')],scope)
zones=[Path(x) for x in ['LITTLE0','LITTLE1','G3D']]
class Mock:
 def glob(self,s):return zones
for v in [38000,5000,54999,10000,0,-22000,4999,55000,80000,'disabled','broken']:
 calls=[];sleeps=[];logs=[]
 def read(p):
  if p.name=='type':return str(p.parent)
  if p.name=='mode':return 'disabled' if v=='disabled' and len(calls)==2 and str(p.parent)=='LITTLE1' else 'enabled'
  return v if len(calls)==2 and str(p.parent)=='LITTLE1' else 37000
 def state(a):
  calls.append(a)
  scope['temps']()
 scope.update(read=read,P=lambda s:Mock(),state=state,sys=types.SimpleNamespace(argv=['test','--activate']),time=types.SimpleNamespace(monotonic=lambda:14.392207,sleep=sleeps.append),print=lambda *a,**k:logs.append(a))
 try:scope['main']()
 except (RuntimeError,ValueError) as e:
  assert v not in [38000,5000,54999] and len(calls)==2 and len(logs)==1
  if isinstance(v,int):assert 'mC='+str(v) in str(e)
 else:assert v in [38000,5000,54999] and calls==[True]*3 and len(logs)==3 and abs(sleeps[0]-7.607793)<0.0001 and sleeps[1:]==[.3,.3]
print('3 PASS 8 STOP')
```

```python
import tempfile,hashlib,subprocess,runpy,shutil,difflib
from pathlib import Path
root=Path(tempfile.mkdtemp(prefix='e850-erd-'))
print(root,flush=True)
out=Path.home()/'soc-project/linux510-out-base'
p=Path('tools/boot-stabilization/erd3830-codec-button-metadata.patch').resolve()
path=Path('arch/arm64/boot/dts/exynos/board/erd')
name='erd3830-pmic.dtsi'
f=path/name
m=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')
h=lambda b:hashlib.sha256(b).hexdigest()
for tag in ['OV','DVS']:
 src=m[tag];work=root/tag
 s=(src/f).read_bytes()
 assert h(s)=='07ae51e62ae1ddf96dad50727c2d0a7f28462676b72e9b22fd7e929f7b131391'
 shutil.copytree(src/path,work/path)
 dest=work/f
 fields='\tbut_zones: but_zones {\n\t\t#list-but-cells = <3>;\n\t};\n\n'
 tail='\t\tbtn-release-value = <1404>;\n'
 old=s.decode()
 assert old.count(fields)==old.count(tail)==1
 new=old.replace(fields,'').replace(tail,tail+'\n'+''.join('\t'+line+'\n' for line in fields.rstrip().splitlines()))
 patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+str(f),'b/'+str(f),n=0)).encode()
 if not p.exists():p.write_bytes(patch)
 assert patch==p.read_bytes()
 trees=[]
 for label in ['old','new']:
  if label=='new':
   apply=['git','apply','--unidiff-zero','--whitespace=error']
   subprocess.run(apply+[p],cwd=work,check=True)
   assert dest.read_text()==new
   assert subprocess.run(apply+['--check',p],cwd=work,capture_output=True).returncode!=0
  file=work/path/'s5e3830-erd3830.dts'
  cpp=['cpp','-nostdinc','-undef','-D__DTS__','-x','assembler-with-cpp','-I',src/'include','-I',src/'scripts/dtc/include-prefixes','-I',src/path,'-I',src/'arch/arm64/boot/dts',file]
  pre=subprocess.check_output(cpp)
  assert str(dest).encode() in pre
  r=subprocess.run(['dtc','-@','-I','dts','-O','dtb'],input=pre,capture_output=True)
  (work/(label+'.log')).write_bytes(r.stderr)
  if r.returncode:print(r.stderr[:450]);r.check_returncode()
  b=r.stdout;(work/(label+'.dtbo')).write_bytes(b)
  trees.append(m['parse_fdt'](b)[2]);print(tag,label,len(b),h(b),len(r.stderr.splitlines()))
 a,b=trees
 before=a['/__symbols__']['but_zones'][:-1].decode();after=b['/__symbols__']['but_zones'][:-1].decode()
 assert after==before.replace('/but_zones','/aud3004x@07/but_zones')
 a[after]=a.pop(before);a['/__symbols__']['but_zones']=b['/__symbols__']['but_zones']
 print('DIFF',[(n,k) for n,x in a.items() for k,v in x.items() if b.get(n,{}).get(k)!=v][:12])
 assert a==b
print('DTS_OK',h(p.read_bytes()),h(dest.read_bytes()))
```

## 저장 프로필 자동 기동 전 확인

WSL Ubuntu에서 `wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --review-tmu-boot`로 검토했다. 같은 실행 경로에서 --approved-tmu-boot는 위 복구 직후의 부팅에만 사용한다. 준비한 19개 파일과 CSI 5개, 실설치 Wi-Fi와 HDMI, 온도 서비스 6개 항목, 복구 파일·저장 부팅 환경·현재 장치 유휴 상태를 확인한다. 보드의 systemctl reboot 한 번 외 U-Boot 입력은 없다. 직후의 새 부팅 ID 및 서비스 원본과 boot1 앞 128 KiB를 검증한다. 이전 복구 디렉터리와 이번 로그는 비공개 보존한다. 아래는 부팅 경계와 차단 요인을 확인한 읽기 전용 명령이다.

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
extra=[r"""cd /run || exit 1; for f in e850-platform-startup.kmsg e850-hdmi-init/kernel.kmsg; do echo SIZE=$(stat -c %s "$f"); echo END=$(grep -aE '^[0-9]+,[0-9]+,' "$f"|tail -1|cut -d, -f2); echo HASH=$(sha256sum "$f"|cut -d" " -f1);done; echo EARLIEST=$(python3 -I -c 'import os; f=os.open("/dev/kmsg",os.O_RDONLY|os.O_NONBLOCK);os.lseek(f,0,0);print(os.read(f,65536).split(b",")[1].decode())');echo BLOCK=$(systemd-inhibit --list --no-pager --no-legend 2>/dev/null|grep -c block); echo JOBS=$(systemctl list-jobs --no-legend --no-pager|wc -l)""",r"""for x in /opt/e850-hdmi-init/startup.py /usr/local/libexec/e850-wlan-boot.py /opt/e850-platform/startup.py /opt/e850-platform/snapshot.ko /opt/e850-platform/startup-plan.json;do echo FILE=${x##*/}:$(sha256sum "$x"|cut -d" " -f1);done; echo FAILUNIT=$(systemctl list-units --failed --plain --no-legend --no-pager|wc -l);echo TEMP=$(cat /sys/class/thermal/thermal_zone*/temp|sort -nr|head -1); echo RO=$(cat /sys/block/mmcblk0boot1/force_ro);echo TAINT=$(cat /proc/sys/kernel/tainted);echo SESSION=$(who|wc -l)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:SIZE|END|HASH|BLOCK|JOBS|RO|SESSION|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

ITMON의 표를 확인하기 위해 WSL에 보존한 부팅 입력에서 형식 단서를 아래처럼 찾았다. 원본은 배포하지 않는다.

```bash
cd ~/soc-project
sed -n '27,36p' linux510-vendor/arch/arm64/boot/dts/exynos/s5e3830-rmem.dtsi
sed -n '115,133p' linux510-vendor/arch/arm64/boot/dts/exynos/s5e3830-debug.dtsi
grep -A14 -E '^struct itmon_(keepdata|nodegroup|rpathinfo|masterinfo) ' linux510-vendor/drivers/soc/samsung/debug/exynos-itmon-local.h
python3 -I - <<'PY'
import pathlib,hashlib,re
for f in [*pathlib.Path('e850-96-dltool/images').glob('*.bin'),pathlib.Path('u-boot-original.bin')]:
 if not f.is_file() or f.stat().st_size>64000000:continue
 b=f.read_bytes();idx=[m.start() for m in re.finditer(bytes.fromhex('efbeefbe'),b)]
 if idx or b'itmon' in b.lower() or f.name=='lk.bin':print(f.name,len(b),hashlib.sha256(b).hexdigest(),len(idx),idx[:4],len(re.findall(b'itmon',b,re.I)))
PY
```

### 표시 지연 시 화면 4점과 수신을 확인하는 입력 시험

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
 w.after(2300,w.destroy)
b=t.Label(w,text='E850-96   /   Input check',fg='white',bg='#164b88',font=('DejaVu Sans',14))
b.pack(fill='both',expand=True)
b.bind('<Button-1>',yes)
w.after(23000,w.destroy)
w.after(600,lambda:print('E850_MAPPED',flush=True))
w.mainloop()
"""
compile(tk,'click','exec')
cmd='cd /run/e850-desktop-$(id -un) && DISPLAY=:90 XAUTHORITY=$PWD/Xauthority HOME=$PWD timeout 28 python3 -I -c \x27import base64;exec(base64.b64decode("'+base64.b64encode(tk.encode()).decode()+'"))\x27'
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
function Test-E850Pattern($r,$green,$blue) {
 for($i=0;$i -lt 24;$i++){
  $b=Read-E850Image
  $ok=$true
  foreach($x in 266,534){foreach($y in 267,333){
   $p=$b.GetPixel($x,$y)
   if([math]::Abs($p.R-$r)+[math]::Abs($p.G-$green)+[math]::Abs($p.B-$blue) -gt 25){$ok=$false}
  }}
  if($ok){"frame="+$i|Write-Host;return $b}
  if($i -in 0,12,23){Write-Host "sample=$i" $p.R $p.G $p.B}
  $b.Dispose()
  Start-Sleep -Milliseconds 175
 }
 throw "test pattern absent"
}
$b=Test-E850Pattern 22 75 136
$b.Dispose()
if([E850Window]::Find($v[0].Id) -ne $h){throw "viewer changed"}
$pos=300*65536+400
$null=[E850Test]::PostMessage($h,512,0,$pos)
Start-Sleep -Milliseconds 100
$null=[E850Test]::PostMessage($h,513,1,$pos)
Start-Sleep -Milliseconds 120
$null=[E850Test]::PostMessage($h,514,0,$pos)
Start-Sleep -Milliseconds 750
$b=Test-E850Pattern 21 125 85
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
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,timeout=20)
 print('PS',r.returncode,r.stdout.decode('ascii',errors='ignore').strip(),b'test pattern absent' in r.stderr, b'client area' in r.stderr)
out,err=p.communicate(timeout=33)
print('ssh',p.returncode,'mapped',first==b'E850_MAPPED','click',b'E850_CLICK_OK' in out,'display_error',b'display' in err,'stderr',len(err))
```

### 네트워크 단절 시 보드 상태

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
extra=[r"""for u in e850-wifi e850-remote-dns e850-tailscaled e850-access wpa_supplicant@wlan0; do echo SERVICE=$u:$(systemctl show --value -p ActiveState $u.service):$(systemctl show --value -p Result $u.service);done; echo NET=$(cat /sys/class/net/wlan0/operstate); echo VPN=$(cat /sys/class/net/tailscale0/operstate); wpa_cli -i wlan0 status|grep '^wpa_state='|sed s/wpa_state/STATE/; echo IP=$(ip -4 -o addr show dev wlan0 scope global|wc -l)""",r"""journalctl -b -u e850-access -u e850-tailscaled -u wpa_supplicant@wlan0 --since '6 min ago' --no-pager -o cat|grep -Eio 'CTRL-EVENT-[A-Z-]+|Authentication failed|timed out|link change|magicsock: derp-[0-9]+ connected|Connection reset|no route to host|connection closed|handshake failed|accepted publickey|session opened|session closed|no active users|failed to connect|dial tcp|i/o timeout'|sort|uniq -c|awk '{$1=$1;gsub(/ /,"_");print "EVENT="$0}'; echo TAINT=$(cat /proc/sys/kernel/tainted); echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:IP|NET|VPN|EXT4|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

### 등록한 보드 한 대의 VPN 경로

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
$reply=& $t ping --timeout=4s --c=3 --until-direct=false $hname[0] 2>&1
foreach($line in $reply){if($line -match " in ([0-9.ms]+)$"){"Delay="+$Matches[1]+" Relay="+[bool]($line -match "DERP")}elseif($line -match "timed out|timeout"){"TIMEOUT"}else{"OTHER"}}

```

### 끊어진 창과 SSH 재확인

```powershell
$ErrorActionPreference="Continue"
$d=Join-Path $env:LOCALAPPDATA E850Remote
if(!(Test-Path "$d\ssh_config")){throw "No config"}
$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
foreach($test in "timed out","Connection refused","Connection closed","no route","denied","verification failed","reset","not resolve"){if($r -match $test){"SSH="+$test}}

"Launcher="+(Get-FileHash "$d\Open-E850.ps1").Hash
"Listeners="+@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue).Count
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)

$v=@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if($v.Count -eq 1){
$p=$v[0]
"Age="+[int]((Get-Date)-$p.StartTime).TotalSeconds
"OnlyTiger="+($p.MainWindowTitle -eq "TigerVNC")
"Target="+((Get-CimInstance Win32_Process -Filter ("ProcessID="+$p.Id)).CommandLine -match "127\.0\.0\.1::15990")
"ActiveSockets="+@(Get-NetTCPConnection -OwningProcess $p.Id -State Established -ErrorAction SilentlyContinue).Count
}
```

### 직전 두 촬영의 회수 시간과 센서 이벤트 비교

```python
with zipfile.ZipFile(d/'target-result.zip') as z:
 b=z.read('kernel.kmsg')
 print([(i,[((r['vc_ns']-r['queued_ns'])//1000,(r['done_ns']-r['vc_ns'])//1000, (r['queued_ns']-fr[j-1]['done_ns'])//1000 if j else 0) for fr in [json.loads(z.read('cycle%d.json'%i))['frames']] for j,r in enumerate(fr)]) for i in [0,1]])
 print('\n'.join(x.partition(';')[2][:100] for x in b.decode(errors='replace').splitlines() if re.match(r'^\d+,(?:231[3-9]|232[0-9]|233[01]),',x)))
```

## Windows 전용 실행기 복구

원격 창이 살아 있어도 SSH 터널이 사라지면 입력 시험을 진행할 수 없다. 동일한 자격증명 설정과 localhost 바인딩을 유지한다. 다음 PowerShell 본문의 __B64__는 저장소 tools/desktop/Open-E850.ps1 원본 바이트의 Base64다. 두 번째 블록은 교체 전용이다. 마지막 블록은 이번 세션에서 직접 시작한 창만 생성 시각과 경로·해시·대상·소켓을 확인해 연결 종료 대화상자를 닫고 기존 바로가기를 연다. 일반 설치에서는 사용하지 않는다.

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "ea76cd1a434dbfdd9dea81b8326fde85945bfe217b7adb8f1854ffe52671f448"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "46d84acc4d8af8cd3cc32aa844b3397a64133962266a34562a1119a9344410c5" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

"PARSE_ACL_PASS"
$start=$s.IndexOf("function Wait-E850Peer")
$end=$s.IndexOf("function Invoke-E850View")
. ([scriptblock]::Create($s.Substring($start,$end-$start)))
Wait-E850Peer
"PEER_PASS"
$start=$s.IndexOf('        while (!$window.WaitForExit')
$end=$s.IndexOf('    } finally {',$start)
$mock=[scriptblock]::Create($s.Substring($start,$end-$start))
function Get-E850Listener {return $listener}
function Get-NetTCPConnection {return $socket}
$viewer="own"
foreach($case in "close","lost","wrong","socket","listener","refuse","live"){
 $script:ticks=0;$script:closed=0;$listener=$case -eq "listener";$socket=$case -eq "socket"
 $tunnel=[pscustomobject]@{HasExited=$case -ne "live"}
 $window=[pscustomobject]@{Path="own";MainWindowTitle="TigerVNC";Id=1}
 if($case -eq "wrong"){$window.Path="foreign"}
 $window|Add-Member ScriptMethod WaitForExit {param($ms); $script:ticks++;return ($case -eq "close" -or $ms -eq 4000 -or $script:ticks -gt 3)}
 $window|Add-Member ScriptMethod Refresh {}
 $window|Add-Member ScriptMethod CloseMainWindow {$script:closed++;return ($case -ne "refuse")}
 try{$out=& $mock}catch{if($_.Exception.Message -notmatch "viewer"){throw};$out="STOP"}
 if($case -eq "lost"){if($out -ne $true -or $script:closed -ne 1){throw "lost test"}}
 elseif($case -in "close","live"){if($out -ne $false -or $script:closed){throw "live test"}}
 elseif($out -ne "STOP" -or ($case -ne "refuse" -and $script:closed)){throw "test"}
}
"MOCK_PASS_7"
```

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "ea76cd1a434dbfdd9dea81b8326fde85945bfe217b7adb8f1854ffe52671f448"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "46d84acc4d8af8cd3cc32aa844b3397a64133962266a34562a1119a9344410c5" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){throw "listener present"}
$bak=$f+".before-46d84acc"
$tmp=$f+".next-ea76cd1a"
if((Test-Path $bak) -or (Test-Path $tmp)){throw "check prior backup"}
$stream=[IO.File]::Open($tmp,"CreateNew","Write","None")
try{$stream.Write($raw,0,$raw.Length);$stream.Flush($true)}finally{$stream.Dispose()}
if((Get-FileHash $tmp).Hash -ne $hash){throw "temp hash"}
[IO.File]::Replace($tmp,$f,$bak,$false)
if((Get-FileHash $f).Hash -ne $hash -or (Get-FileHash $bak).Hash -ne "46d84acc4d8af8cd3cc32aa844b3397a64133962266a34562a1119a9344410c5"){throw "final hash"}
"LAUNCHER_INSTALLED_AND_BACKED_UP"

```

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "ea76cd1a434dbfdd9dea81b8326fde85945bfe217b7adb8f1854ffe52671f448"){throw "launcher"}
$lnk=Join-Path ([Environment]::GetFolderPath("Desktop")) "E850 Linux.lnk"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if($s.TargetPath -ne "$PSHOME\powershell.exe" -or $s.Arguments -ne ("-NoProfile -NonInteractive -WindowStyle Hidden -File "+[char]34+$path+[char]34)){throw "shortcut"}
$v=@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){throw "listener"}
if($v.Count -eq 1){
$p=$v[0]
if($p.MainWindowTitle -ne "TigerVNC" -or ($p.StartTime -gt (Get-Date).AddMinutes(-10) -and ($p.StartTime -lt (Get-Date -Year 2026 -Month 12 -Day 15 -Hour 17 -Minute 21 -Second 30) -or $p.StartTime -gt (Get-Date -Year 2026 -Month 12 -Day 15 -Hour 17 -Minute 22 -Second 5))) -or (Get-NetTCPConnection -OwningProcess $p.Id -State Established -ErrorAction SilentlyContinue) -or (Get-FileHash $p.Path).Hash -ne "58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9" -or (Get-CimInstance Win32_Process -Filter ("ProcessID="+$p.Id)).CommandLine -notmatch "127\.0\.0\.1::15990"){throw "not orphaned viewer"}
if(!$p.CloseMainWindow() -or !$p.WaitForExit(4000)){throw "viewer still open"}
}elseif($v.Count -gt 1){throw "viewer count"}
Start-Process -FilePath $lnk
Start-Sleep 10
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
```

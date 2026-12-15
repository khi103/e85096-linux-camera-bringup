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

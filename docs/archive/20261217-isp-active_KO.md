
# OV5647 ISP 시험 부팅에서 영상 경로 연결

[직전 시험 부팅과 검증](20261217-isp-integration_KO.md)에서 이어진 일회성 실측 기록이다. 부팅 해시·고정 경로·버전은 해당 시점 증거다. 다른 보드에 그대로 실행하지 않는다. 민감한 원문은 비공개 WSL 증거 폴더에 둔다.

### 현재 부팅의 저장 여유와 영상 노드 확인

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

### 14:08 KST 결과

시험 부팅 c58a9e26…에서 일곱 노드 등록 확인. eMMC 가용 254020 KiB로 다음 재부팅 기준 미달. 다음은 복구본과 로그를 보존한 공간 확보 및 RAM에서 ISP 진입 준비다. a403e1c 뒤 COM12 root 3/3. 온도 46/45/44°C, p24 오류 0, /run 747212 KiB. exynos-is- 접두사 아래 102 ss1, 214 ssdevice_idvc0, 120 31s, 122 31p, 130 i0s, 170 m0p, 160 m0s 순으로 확인했다. 기존 앱 ConditionResult=no. 영구 저널 173004 KiB, 패키지 캐시 12 KiB. e850-platform-obs-11ae3d175500.json SHA256 a6b21806735ebd5bafb7049722377aad3ec201d95ae1b141d75a3932803f18a7. 실제 센서 개방 전이며 노드 등록만 확인했다.

guard12 → guard13 · SHA256 `4e0a0b8681409d982bededcace1c09a51f4af7eacfdd71ad134c91da68f76c73`

```diff
--- guard12
+++ guard13
@@ -12,3 +12,3 @@
 guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
-extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for p in /var/cache/apt/archives /var/lib/apt/lists /var/log/journal /var/log /opt/e850-isp-32dcebb7-c46d27f2 /var/cache/man /var/cache/fontconfig /tmp;do if test -d \"$p\";then echo OBS=SIZE:$p:$(du -skx \"$p\" 2>/dev/null|awk '{print $1}');fi;done;echo OBS=FREE:$(df -k --output=avail /|tail -1|tr -d ' ');echo OBS=ROOT:$(findmnt -n -o SOURCE -T /);echo OBS=LOG:$(journalctl --disk-usage|tr -c 'A-Za-z0-9.' _)","for n in 102 214 120 122 130 170 160;do p=/sys/class/video4linux/video$n; test -e \"$p\" && echo OBS=NODE:$n:$(cat $p/name):$(cat $p/dev)||echo OBS=MISSING:$n;done; for p in /data/vendor/camera /lib/firmware /lib/firmware/updates;do test ! -d \"$p\" || echo OBS=FW_DIR:$p:$(stat -c %a.%u.%g \"$p\");done; echo OBS=CAMERA_IDLE:$(systemctl show -p ConditionResult --value e850-camera@e850);echo OBS=FILES:$(df -k --output=avail /run|tail -1|tr -d ' ')"]
+extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","echo OBS=FW:$(stat -c %a.%u.%g /sys/module/firmware_class/parameters/path):$(cat /sys/module/firmware_class/parameters/path);echo OBS=SHM:$(df -k --output=avail /dev/shm|tail -1|tr -d ' ');set -- /var/log/journal/*/system@*.journal; if test -f \"$1\";then echo OBS=OLD:$#:$(stat -c %b \"$@\"|awk '{a+=$1}END{print a}'):$(journalctl --file=\"$1\" --header|awk '/State:/{print $2;exit}');fi;echo OBS=FALLOC:$(command -v fallocate);echo OBS=SPARE:$(stat -fc %f.%a.%s /boot)","for p in /var/cache/* /var/backups /usr/lib/debug /usr/share/doc /opt/e850-* /usr/share/locale /boot/*;do if test -d \"$p\";then a=$(du -skx \"$p\"|awk '{print $1}');if test \"$a\" -gt 2000;then echo OBS=SIZE:\"$p\":$a;fi;fi;done; echo OBS=JOURNAL:$(find /var/log/journal -name '*.journal*' -type f|wc -l)","python3 -IB -c 'import glob,os; js=sorted(glob.glob(\"/var/log/journal/*/system@*.journal\"),key=os.path.getmtime);print(\"OBS=BYTES:\"+str(sum(os.stat(j).st_size for j in js)));print(\"OBS=ZERO4K:\"+str(sum(b.count(bytes(4096)) for j in js[:6] for b in [open(j,\"rb\").read()])));print(\"OBS=BLOCKS:\"+str(sum(os.stat(j).st_blocks for j in js[:6])))'"]
 lines=[];marks=[]
```

### 14:09 KST 결과

펌웨어 기본 경로 /lib/firmware, sysfs 0644 root, /dev/shm 1873060 KiB를 확인했다. 보존 대상과 비활성 저널의 여유를 분리한다. 6744ef1 뒤 e850-platform-obs-cf407c55f42c.json 933ec9bdaa43b705bfc9ae4557d3b37b4774e445ed2bfd54033035603c17b055. COM12 네 요청 통과, 47/45/45°C. 루트의 일반 가용 블록은 4096 B × 63505개다. 영구 저널 29개 중 system@*.journal 7개 합계 50759696 B. 오래된 여섯 개의 연속 4 KiB 0 패턴 1130개는 실제 회수량이 아니다. 현재 원격 접속이 사용하는 /opt/e850-remote 및 /boot, /opt 복구 자료는 보존한다.

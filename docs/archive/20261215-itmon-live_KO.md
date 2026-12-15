# ITMON 실기기 결합 및 부팅 판정

WSL Ubuntu, 728e32c. [시험 설계](20261215-itmon-dvfs_KO.md)와 [제어기](../../tools/boot-stabilization/e850-ov-functional-trial.py) 참조. 실제 실행 이력만 보존하며 신규 보드에 이 경로를 그대로 사용하지 않는다. 전송·시험 단계 재실행 금지.

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --approved-itmon-boot
```

저장 프로필을 유지하고 시험 DTB와 CPIO만 따로 읽었다. CRC와 FDT 확인 후 시작했고, UART 중단 이후 같은 보드의 COM12에서 새 boot ID와 커널·CPU·루트·명령행을 확인했다. ITMON은 정적 데이터 22+22개, DATA IRQ 79, PERI IRQ 80으로 등록됐다. 보드마다 Linux IRQ 번호가 달라질 수 있다. 인터럽트의 장치명과 하드웨어 번호도 함께 확인한다. 실제 결함을 주입하지 않았다.

- 기준 사용자 환경의 로컬 비공개 폴더 e850-itmon-boot-26b625d472에 UART 로그를 보존했다. el1_serror 정책 등록의 끝 괄호 앞에서 분할된 레코드가 조기 중단 원인이다. 실제 kmsg seq354와 1145를 대조했다. decerr_job과 slverr_job 다섯 건은 정책 설정이다. IRQ와 Before ITMON, 자체 오류 처리, 저장소 상태는 별도 검증했다.
- dw_mmc.c 4320–4324행은 명령 완료 또는 명령 오류가 대기 중인지 확인한다. 이때 출력되는 지연 메시지만으로 명령 성공을 확정할 수 없다. WLAN 시작 중 seq1942의 지연으로 서비스가 중단되고 DHCP가 없어 DNS도 실패했다. 루트 마운트, 부팅 파일, 연속 로그, 실제 저장소 오류와 실패 unit을 확인하고 정상 복귀한다. 서비스는 재시작하거나 실패 이력을 지우지 않는다.
- COM12 측정 코드의 인자는 로컬 boot ID의 SHA256과 dry/live다. 첫 코드는 이전 부팅과 달라야 하고 이후는 확인한 새 부팅과 같아야 한다. 실제 펌웨어와 식별값은 공개하지 않는다.

### 시험 부팅 식별 및 서비스

```python
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot=sys.argv[1]
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' || exit 23; '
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
extra.append(r"""echo TRIAL=$(test -e /proc/device-tree/ITMON@0/samsung,exynos3830-static-itmon && echo yes || echo no);for d in /sys/bus/platform/devices/*ITMON*;do if test -L "$d/driver"; then echo ITDRV=$(basename "$(readlink -f "$d/driver")");fi;done;awk '/(DATA|PERI)$/ && / (493|494) /{print "IRQ=" $NF ":" $2+$3+$4+$5+$6+$7+$8+$9}' /proc/interrupts;echo PROBE=$(journalctl -b -k -o cat --no-pager|grep -c 'success to probe Exynos ITMON driver');echo FAULTS=$(journalctl -b -k -o cat --no-pager|grep -Eic 'Before ITMON|ITMON.*(timeout|fault)|[[:space:]]SError:|Kernel panic|BUG: unable');echo KLOG=$(stat -c %s /run/e850-platform-startup.kmsg)""")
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
labels=r'(?:ITDRV|TRIAL|IRQ|PROBE|FAULTS|KLOG|CHECK|EVID|EMUL|NETWORK_EVENT|FAILS|KSTATE|ONCE|KBOUND|DRIVER|DISK|NDEFER|UP|ORIGIN|NEW|DATA|SYMBOL|BUS|OV|LINK8|READY|GOOD|OPS|WRITES|UNIT|ENDLOG|RESULT|TIME|OLD|HASH|SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels,optional_index=3)
res=m['parse'](preflight,rc,stdout,count)
assert res.get('boot_sha256')!=boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-status-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'], 'new_boot_hash',res['boot_sha256'],[q for q in res['details'] if q.startswith(('ITDRV=','IRQ=','PROBE=','TRIAL=','FAULTS=','KLOG=','TEMP=','KBOUND=','FAILED=','LAST=','LOGHASH=','KSTATE=','EXT4=','COUNT=','DRIVER=','DEFER=','KERNEL='))])
```

### 드라이버·실패 원인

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
extra=[r"""journalctl -b -k -o cat --no-pager |grep -Ei 'Before ITMON|ITMON.*(timeout|fault)|[[:space:]]SError:|Kernel panic|BUG: unable|exynos-itmon.*(static|success|enabled)'|grep -Eiv 'command line|MAC addr|serial|uuid'|sed -E 's/[^a-zA-Z0-9@.:=-]/_/g;s/^/DIAG=/' |cut -c1-128""",r"""journalctl -b -u e850-wifi -o cat --no-pager|grep -Ei 'fail|STOP|error|warning|exception|fault|timeout|thermal|ready|exit|guard'|grep -Eiv 'passw|user|ssid|addr|mac:|identit|secret|cred|key=' |sed -E 's/[^a-zA-Z0-9@.:=-]/_/g;s/^/REASON=/' |cut -c1-128|tail -14;echo FIRST=$(python3 -I -c 'import os; f=os.open("/dev/kmsg",os.O_RDONLY|os.O_NONBLOCK);os.lseek(f,0,0);print(os.read(f,65536).split(b",")[1].decode())'); echo FAILUNIT=$(systemctl list-units --failed --no-legend --plain --no-pager|awk "{print \$1}"|paste -sd: -)""",r"""for f in /boot/e850-itmon-test/*;do echo FILE=$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);done;echo ACTIVE=$(who |awk '$2!~/ttyGS|ttyACM/{n++}END{print n+0}');echo JOBS=$(systemctl list-jobs --no-legend --no-pager|wc -l); echo STATE=$(systemctl is-system-running);echo FEAT=$(cat /sys/kernel/debug/devices_deferred|wc -l); echo LOGHASH=$(sha256sum /run/e850-platform-startup.kmsg|cut -d" " -f1);echo KMSG=$(journalctl -b -k --no-pager -o cat|grep -c 'DPM\\|dpm: run .*el1_serror')"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:DIAG|REASON|FIRST|FEAT|KMSG|LOGHASH|FREQ|QOS|CLASH|IRQ|PATHS|NODES|KERR|THERM|FREE|PRESENT|TOOLS|ROLE|KT|INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

### 해당 커널 레코드 확인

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
extra=[r"""python3 -I -c 'import os,re;f=os.open("/dev/kmsg",os.O_RDONLY|os.O_NONBLOCK);os.lseek(f,0,0);exec("for i in range(4000):\n try:b=os.read(f,65536)\n except BlockingIOError:break\n n=int(b.split(b\",\",2)[1]);v=b.split(b\";\",1)[1].splitlines()[0].decode(errors=\"replace\")\n if n>1946:break\n if (1938<=n<=1946 or re.search(r\"el1_serror|CORE_BASIC_RUNTIME_PASS\",v)) and not re.search(r\"ssid|identity|user|password|uuid|serial|cred|addr|([0-9a-f]{2}:){4}\",v,re.I):print(\"LINE=\"+str(n)+\":\"+re.sub(r\"[^a-zA-Z0-9@.:=-]\",\"_\",v)[:117])")'""",
r"""echo JOBS=$(systemctl list-jobs --no-legend --no-pager|wc -l);echo STATE=$(systemctl is-system-running);systemctl list-units --failed --no-legend --plain --no-pager|awk '{print "FAILUNIT="$1}';for n in scsc_mx scsc_wlan mx140 itmon exynos_itmon; do test ! -d /sys/module/$n || echo MOD=$n;done; echo FILE=$(sha256sum /usr/local/libexec/e850-wlan-boot.py |cut -d" " -f1);echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo LIVE=$(wc -l </proc/modules);for z in /sys/class/thermal/thermal_zone*;do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode");done;echo WLAN=$(test -d /sys/class/net/wlan0 && echo PRESENT || echo ABSENT)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:LINE|WLAN|DIAG|REASON|FIRST|FEAT|KMSG|LOGHASH|FREQ|QOS|CLASH|IRQ|PATHS|NODES|KERR|THERM|FREE|PRESENT|TOOLS|ROLE|KT|INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

### 저장소와 복귀 입력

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
extra=[r"""echo STATUS=$(systemctl is-system-running);systemctl list-units --failed --plain --no-pager --no-legend|awk '{print "FAILUNIT="$1}'; echo DNS=$(journalctl -u e850-remote-dns -b -o cat --no-pager|grep -iE 'fail|error|timeout|not ready|no dns|WLAN' |grep -viE 'ip|addr|user|password|name.server'|tail -5|sed -E 's/[^a-zA-Z0-9_=-]/_/g'|cut -c1-95|paste -sd: -|cut -c1-115);echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo ROOT=$(findmnt -rn -o SOURCE,FSTYPE,OPTIONS /|cut -c1-63|tr ' ,' '::');echo PWR=$(cat /sys/class/net/wlan0/flags);echo JOBS=$(systemctl list-jobs --no-legend --no-pager|wc -l)""",
r"""journalctl -b -k -o cat --no-pager |grep -Ei 'I/O error|EXT4-fs (error|warning)|JBD2:.*(error|abort)|(mmc0:|mmcblk0:|12100000\.dwmmc0:).*(timeout|timed out|crc error|error -[0-9]+|latency)|Before ITMON|WLAN.*(fail|error)|SError:|Kernel panic|BUG: unable' |grep -ivE 'key|user|ident|cred|addr|ssid|serial'|sed -E 's/[^a-zA-Z0-9_.:-]/_/g;s/^/MATCH=/'|cut -c1-118|tail -16; echo RO=$(cat /sys/block/mmcblk0boot1/force_ro);echo STATS=$(awk '{print $1":"$3":"$5":"$7":"$9}' /sys/block/mmcblk0/stat);if test -r /sys/kernel/debug/mmc0/err_stats;then cat /sys/kernel/debug/mmc0/err_stats|sed -E 's/[^a-zA-Z0-9_.:-]/_/g;s/^/ERR=/'|head -12;fi""",
r"""for f in /boot/Image-r3 /boot/e850-r3-tmu-trial/ov5647.dtb /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz /boot/e850-r3-tmu-trial/ov5647.before-i2c.dtb;do echo FILE=$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);done;echo IRQ=$(awk '/ (493|494) .* (DATA|PERI)$/{print $NF":"$2+$3+$4+$5+$6+$7+$8+$9}' /proc/interrupts|paste -sd: -);echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo TAINT=$(cat /proc/sys/kernel/tainted);echo COUNT=$(journalctl -b -k -o cat --no-pager|grep -Fc "Unexpected interrupt latency");echo DEFER=$(wc -l </sys/kernel/debug/devices_deferred)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:STATUS|ROOT|PWR|DNS|RO|STATS|ERR|MATCH|DIAG|REASON|FIRST|FEAT|KMSG|LOGHASH|FREQ|QOS|CLASH|IRQ|PATHS|NODES|KERR|THERM|FREE|PRESENT|TOOLS|ROLE|KT|INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

# USB Host 신호 경로와 Linux 역할 확인

f61bb67 기준. [WinLink 회로도 2쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-schematics.pdf#page=2)에서 SW1 1~3은 XOM0~2이고 4는 미연결이다. [매뉴얼 9~11쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=9)의 SW1 HOST_SEL·XEINT4 설명은 이 회로도와 맞지 않는다. SW1은 조작하지 않는다. 새 보드에서는 먼저 회로도 판본과 기판 표시를 맞춘다.

[회로도 7쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-schematics.pdf#page=7)의 J1 VBUS → Q2 → USB_MODE_SEL → U6 TS3USB221A를 따른다. High VBUS이면 S=0, 1D는 J1이다. Low VBUS이면 S=1, 2D는 USBDP0_D·USBDM0_D를 거쳐 [U16 LAN9514](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-schematics.pdf#page=15)로 간다. D14와 R68·R69를 거치는 VBUS_DET_2는 XEINT0(AA1, GPA0[0])으로 이어진다. 회로상 예상과 실제 입력은 구분한다. 전압을 직접 재거나 GPIO를 출력으로 전환하지 않는다.

- 회로도 SHA256 241f5da96edc35fd3c453eb3bc5ee003472ca18230e3232f27e094a29719b20f, 매뉴얼 7413bc0b126c71dfc8e15cdc657e697c4a508e66c55a88fcc09d1295db514776.
- 활성 DT ca0efc62…의 11850000.pinctrl, gpa0-0의 attn-input·attn-irq 정의, usb@13600000/dwc3의 peripheral과 is_not_vbus_pad=1을 대조했다. 기존 e850-vbus는 부팅 때 dwc3_exynos_vbus_event(true)를 1회 전달한다. Samsung 5.10의 dwc3-exynos.c에서 dwc3_exynos_host_init은 xHCI 플랫폼 장치를 미리 할당한다. dwc3-exynos-otg.c의 dwc3_otg_start_host는 gadget을 비활성화하고 플랫폼 장치를 등록한다. DT를 host로 덮거나 xHCI만 적재하는 방식은 사용하지 않는다.
- 기존 pinctrl-samsung.c의 samsung_pin_dbg_show가 제공하는 CON·DAT를 읽는다. debugfs가 열리지 않으면 미확인으로 둔다. modprobe -n --show-depends는 의존성만 출력한다. USB 역할 쓰기나 모듈 변경은 없다.

## WSL Ubuntu와 Windows PowerShell을 거친 대상 Linux 관찰

기존 동일 부팅 전용 시험 기록이다. 다른 보드나 부팅에서 이전 식별 검사를 재사용하지 않는다. dry는 대상 호출 전까지만 검사한다.

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=[r"""set -eu; p=/sys/kernel/debug/pinctrl/11850000.pinctrl; if test -r "$p/pins";then grep -m1 -F '(gpa0-0)' "$p/pins"|tr -cd 'a-zA-Z0-9() ._:\n-'|tr ' ()' '___'|sed 's/^/OBS=PIN:/' ;else echo OBS=PIN:unavailable;fi; if test -r "$p/pinmux-pins";then grep -m1 -F '(gpa0-0)' "$p/pinmux-pins"|tr -cd 'a-zA-Z0-9() ._:\n-'|tr ' ()' '___'|sed 's/^/OBS=MUX:/' ;else echo OBS=MUX:unavailable;fi;echo OBS=DONE0""",
r"""set -eu; p=/sys/bus/platform/devices/13600000.usb; for n in state id b_sess;do echo OBS=$n:$(cat "$p/$n" || echo unreadable);done; for n in xhci_exynos dwc3_exynos_usb e850_vbus; do if test -d /sys/module/$n;then echo OBS=$n:live;else echo OBS=$n:absent;fi;done; modprobe -n --show-depends xhci_exynos |awk '{print "OBS=dep:"$NF}'; for n in /sys/class/thermal/thermal_zone*/temp;do if test -r "$n";then echo OBS=temp:$(cat "$n");fi;done; echo OBS=DONE1""",
r"""set -eu; for n in xhci_exynos dwc3_exynos_usb e850_vbus fimc_is is_cis_ov5647;do if f=$(modinfo -F filename "$n" 2>/dev/null) && test -f "$f";then echo OBS=$n:$(sha256sum "$f"|cut -d' ' -f1);else echo OBS=$n:unindexed;fi;done; for f in /sys/kernel/debug/pinctrl/*1185*; do test ! -d "$f" || echo OBS=ctrl:$(basename "$f");done; echo OBS=DONE2"""]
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
assert len(marks)==3 and len(set(marks))==3 and 'modprobe -n --show-depends' in lines[1]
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

## 감지 핀 경로 보정

첫 관찰의 실제 디렉터리는 11850000.pinctrl-samsung-pinctrl이었다. 한 디렉터리 및 한 핀만 허용한다. 위 호출의 extra와 개수 검사만 다음처럼 교체한다.

```python
extra=[r"""set -eu; set -- /sys/kernel/debug/pinctrl/11850000.pinctrl*; test "$#" -eq 1 && test -d "$1" || exit 30; for n in pins pinmux-pins;do a=$(grep -F '(gpa0-0)' "$1/$n") || exit 31; test "$(printf '%s\n' "$a"|wc -l)" = 1 || exit 32; printf 'OBS=%s:%s\n' "$n" "$(printf '%s' "$a"|tr ' ()' '___')";done;echo OBS=DONE0""",
r"""set -eu; for n in dwc3_exynos_usb phy_exynos_usbdrd_super exynos_cpupm fimc_is is_cis_ov5647;do f=/sys/module/$n; if test -d "$f";then echo OBS=$n:$(cat "$f/initstate"):$(cat "$f/refcnt");else echo OBS=$n:absent;fi; done; for n in /sys/module/{fimc_is,is_cis_ov5647}/srcversion;do if test -r "$n";then echo OBS=src:$(cat "$n");fi;done;for f in /sys/class/udc/*/state;do echo OBS=udc:$(cat "$f");done; echo OBS=DONE1"""]
assert len(marks)==2 and len(set(marks))==2 and 'test "$#" -eq 1' in lines[0]
```

## 연결 상태 실측과 J1 관찰 준비

보드에서 pin 0 (gpa0-0), CON 0, DAT 0, PUD 1, DRV 0, MUX·GPIO UNCLAIMED였다. 이 값 하나만으로 분리 시 High를 보장할 수 없다. UDC configured와 b_peripheral, id=1, b_sess=1이다. xhci_exynos 직접 의존성 dwc3_exynos_usb, phy_exynos_usbdrd_super, exynos_cpupm은 모두 live였다. FTDI 0403:6001은 WSL의 ttyUSB0, ACM은 Windows에 각각 존재했다.

아래 실행은 직전 부팅에서만 쓴다. 첫 명령은 SSH 관찰 가능 여부를 확인한다. 둘째는 같은 조건에서만 실행하는 일시적 관찰로 /run에 순번·UDC·역할·핀만 기록한다. 720회 또는 780초가 상한이다. 서비스 설치, 역할 전환, 핀 설정 변경은 없다.

```bash
python3 -I - live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4])+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured
systemctl is-active --quiet e850-access.service

echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE)=[a-z0-9_:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
print('length',len(' '.join(args)),flush=True)
if sys.argv[1]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 print('rc',p.returncode,'stderr',len(p.stderr),'out',p.stdout[:100])
 assert not p.returncode and not p.stderr and p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes']
PY
```

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu; t=e850-route-"+token+"; test ! -e /run/$t; systemd-run --quiet --collect --unit=$t -p RuntimeMaxSec=780 -p StandardOutput=file:/run/$t /bin/sh -c "+__import__('shlex').quote("""set -eu
set -- /sys/kernel/debug/pinctrl/11850000.pinctrl*
test "$#" = 1 && test -d "$1" || exit 30
p=/sys/bus/platform/devices/13600000.usb
for i in $(seq 1 720);do
 a=$(grep -F "(gpa0-0)" "$1/pins")
 test "$(printf "%s\\n" "$a"|wc -l)" = 1 || exit 31
 u=$(cat /sys/class/udc/13600000.dwc3/state)
 r=$(cat "$p/state")
 printf "%s|%s|%s|%s\\n" "$i" "$u" "$r" "$a"
 sleep 1
done""".replace('\n',';').replace('do;','do '))+"; sleep 2;test -s /run/$t;systemctl is-active -q $t;echo OBS=WATCH:$t"]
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
assert len(marks)==1 and len(lines[0].splitlines())==1
cmd=__import__('shlex').split(extra[0].split(' /bin/sh -c ')[1].split('; sleep 2;test')[0])
assert len(cmd)==1
subprocess.run(['sh','-n','-c',cmd[0]],check=True)
assert not any(word in cmd[0] for word in ('insmod','modprobe','>','sudo','tee'))
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':
 import tempfile
 with tempfile.TemporaryDirectory() as d:
  z=Path(d)/"11850000.pinctrl-samsung-pinctrl";z.mkdir();(z/'pins').write_text('pin 0 (gpa0-0) 0:gpa0 CON(0x0) DAT(0x0) PUD(0x1) DRV(0x0)\n')
  (z/'state').write_text('b_peripheral');(z/'udc').write_text('configured')
  f=cmd[0].replace('/sys/kernel/debug/pinctrl',d).replace('/sys/class/udc/13600000.dwc3/state',str(z/'udc')).replace('/sys/bus/platform/devices/13600000.usb',str(z)).replace('1 720','1 1').replace('sleep 1','true')
  def trial():return subprocess.run(['sh','-c',f],capture_output=True)
  r=trial();assert r.returncode==0 and r.stdout.startswith(b'1|configured|b_peripheral|pin')
  (z/'pins').write_text('');assert trial().returncode!=0
  (z/'pins').write_text('(gpa0-0)\n(gpa0-0)\n');assert trial().returncode==31
 print('fixture ok');sys.exit()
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

## 분리 및 재연결 실측

J1 케이블의 PC 쪽만 분리한 뒤 재연결했다. 요청한 시간은 10초였고 실제 default 표본은 20개였다. sleep 1과 조회 시간을 포함하므로 정확한 물리 분리 시간 측정값이 아니다. 첫 132개 연속 표본에서 1번 configured, 43번 default, 63번 configured로 바뀌었다. b_peripheral 및 CON=0 DAT=0 PUD=1 DRV=0은 그대로였다. 이후 COM12 복귀, WLAN carrier 1, 온도 41/41/40°C, 실패 서비스 0개였다.

Samsung drivers/usb/dwc3/gadget.c의 dwc3_gadget_disconnect_interrupt는 USB_STATE_NOTATTACHED를 설정한다. dwc3_gadget_reset_interrupt → dwc3_reset_gadget → drivers/usb/gadget/udc/core.c의 usb_gadget_udc_reset은 USB_STATE_DEFAULT를 설정한다. 기존 45초 후 not attached만 보는 시험은 이번 조건에서 분리를 입증하지 못한다. 12월 14일 시험의 유실된 기록까지 같은 원인이라고 단정하지 않는다. include/dt-bindings/pinctrl/samsung.h에서 PUD=1은 풀다운이다. 외부 회로와 실제 레벨을 분리할 근거가 없어 풀 설정을 바꾸지 않았다. default나 DAT=0만으로 전환하지 않는다.

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=[r"""set -eu; f=/run/e850-route-848c9d69a178;test -s "$f"; awk -F '[|]' 'NF!=4||$1!=NR||$4!~/\(gpa0-0\)/||$4!~/DAT\(0x[01]\)/{exit 45}{a=$2 ":" $3 ":" $4;gsub(/[ ()]/,"_",a);if(a!=b){print "OBS=change:"NR":"a;b=a}}END{print "OBS=total:"NR}' "$f"; echo OBS=udc:$(cat /sys/class/udc/13600000.dwc3/state);echo OBS=role:$(cat /sys/bus/platform/devices/13600000.usb/state);echo OBS=DONE0""",
r"""set -eu;for f in /sys/class/thermal/thermal_zone*/temp;do echo OBS=temp:$(cat "$f");done;echo OBS=wifi:$(cat /sys/class/net/wlan0/carrier); echo OBS=fail:$(systemctl --failed --no-legend |wc -l);echo OBS=DONE1"""]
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
assert len(marks)==2 and len(set(marks))==2 and 'e850-route-848c9d69a178' in lines[0]
sample='1|configured|b_peripheral|pin 0 (gpa0-0) 0:gpa0 CON(0x0) DAT(0x0) PUD(0x1) DRV(0x0)\n'
sample+=sample.replace('1|configured','2|not attached').replace('DAT(0x0)','DAT(0x1)')
cmd=extra[0][extra[0].index('awk '):].split(' "$f";')[0]
def replay(s):return subprocess.run(['sh','-c',cmd],text=True,input=s,capture_output=True)
r=replay(sample)
assert r.returncode==0 and len(r.stdout.splitlines())==3 and all(re.fullmatch(labels,v) for v in r.stdout.splitlines())
assert replay(sample.replace('2|','3|')).returncode==45 and replay(sample.replace('DAT','CON')).returncode==45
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

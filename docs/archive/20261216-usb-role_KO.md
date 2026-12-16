# 현재 부팅에서 NPU가 보이지 않는 이유

5c35e8f 기준, 2026-12-16 10:36 KST. [공식 회로도 15–16쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-schematics.pdf#page=15)의 U16 LAN9514 USB 경로는 USBDP5_D와 USBDM5_D를 통해 U18 SPR5801S1로 이어진다. 이더넷 케이블 유무로 NPU 실장을 판정할 수 없다.

대상 Linux에서 /sys/bus/usb/devices의 루트 허브 및 전체 장치 수가 각각 0개다. UDC configured는 보드가 USB 주변장치로 구성된 상태를 뜻한다. ROLE=none은 읽을 수 있는 역할 파일에서 별도 값을 얻지 못했거나 파일 값이 none인 경우다. 장치 모드는 UDC 상태로 판정했다. Host 버스가 없는 상태라 NPU 개별 인식 실패, 미실장 또는 고장 여부는 미확정이다. USB Host 통합 시험 때 루트 허브 → LAN9514 → 하위 장치를 순서대로 확인한다. 이번에는 케이블·역할·전원·모듈 변경이나 펌웨어 적재를 하지 않았다.

```text
parser PASS 2070
shape True stderr_bytes 0 rc 0
SSH_RC=0
USB=0:0
IDS=none
UDC=configured
ROLE=none
COMPLETE=yes
```

## WSL Ubuntu 실행 이력

기존 [Windows PowerShell 전송 3](20261216-isp-tuning_KO.md)을 통해 일반 계정 SSH로 조회했다. 모의 입력의 USB ID는 실제 보드의 관찰값이 아니다. 같은 부팅 전용 기록이다.

```bash
python3 -I - live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4])+r'''
base=/sys/bus/usb/devices
test -d "$base" && test -r "$base" || exit 4
roots=0; devs=0; ids=none; udc=none; role=none
for d in "$base"/*;do
 test -e "$d" || continue
 case "$d" in */usb[0-9]*) roots=$((roots+1));; *:*) continue;; esac
 test -r "$d/idVendor" && test -r "$d/idProduct" || exit 5
 v=$(cat "$d/idVendor");p=$(cat "$d/idProduct")
 if test "$ids" = none; then ids="$v:$p"; else ids="$ids,$v:$p"; fi
 devs=$((devs+1))
done
for f in /sys/class/udc/*/state;do
 test -r "$f" || continue
 udc=$(cat "$f")
done
for f in /sys/class/usb_role/*/role;do
 test -r "$f" || continue
 role=$(cat "$f")
done
echo USB=$roots:$devs
echo IDS=$ids
echo UDC=$udc
echo ROLE=$role
echo COMPLETE=yes
'''
assert target.startswith('set -eu\ntest "$(id -u)"') and '/proc/sys/kernel/random/boot_id' in target
subprocess.run(['sh','-n'],input=target,text=True,check=True)
def valid(out,rc):
 lines=out.splitlines()
 if rc or len(lines)!=6 or lines[0]!='SSH_RC=0' or lines[-1]!='COMPLETE=yes':return False
 if not all(re.fullmatch(p,v) for p,v in zip((r'USB=\d+:\d+',r'IDS=(none|[0-9a-f]{4}:[0-9a-f]{4}(?:,[0-9a-f]{4}:[0-9a-f]{4})*)',r'UDC=[a-z_-]+',r'ROLE=[a-z_-]+'),lines[1:5])):return False
 roots,n=map(int,lines[1][4:].split(':'))
 return roots<=n and n==(0 if lines[2]=='IDS=none' else lines[2].count(',')+1)
mock='SSH_RC=0\nUSB=0:0\nIDS=none\nUDC=configured\nROLE=none\nCOMPLETE=yes\n'
assert valid(mock,0) and valid(mock.replace('0:0','1:2').replace('IDS=none','IDS=1d6b:0002,300c:5801'),0)
assert not any(valid(x,0) for x in (mock.replace('0:0','1:1'),mock.replace('UDC=','UDC_'),mock.replace('SSH_RC=0','SSH_RC=-1'),mock.replace('ROLE','UnexpectedLine'),mock[:-6])) and not valid(mock,3)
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
print('parser PASS',len(' '.join(args)),flush=True)
if sys.argv[1]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii','replace')
 print('shape',valid(out,p.returncode),'stderr_bytes',len(p.stderr),'rc',p.returncode)
 if not valid(out,p.returncode) or p.stderr:sys.exit('incomplete SSH observation')
 print(out.strip())
PY
```

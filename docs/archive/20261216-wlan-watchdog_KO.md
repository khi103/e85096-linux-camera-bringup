# 무선 송신 정체와 기존 기본 구성 복구

8539e50의 e850-itmon-boot-099e69b5ca에서 사전 검사 중단. 파일 작성·시험 부팅 전이다. 앞선 대용량 SSH 전송 단절의 시점에는 실제 송신 시간 초과가 있었다. 채널 간섭·펌웨어·크레디트 중 어떤 원인이었는지는 확정할 수 없다. 전송량과 장애의 시간적 연관만 확인했다.

- r3 net/sched/sch_generic.c의 dev_watchdog은 전송 정지와 기한을 확인하고 trans_timeout을 누적한다. 468행 WARN_ONCE와 드라이버 콜백의 횟수는 다를 수 있다. drivers/net/wireless/scsc/netif.h의 큐 계산은 7 + 4 × queueset + ac다. 8번은 첫 세트의 1번 클래스다. netif.c의 한도는 5 × HZ, slsi_net_tx_timeout은 빈도를 제한해 로그와 통계를 출력한다. 큐 복구를 수행하지 않는다.
- 부팅 574초와 580초에 txq 8에서 두 번 발생했다. 누적 2건과 WARN 1건, taint 12288→12800. 새 기동 후보의 오류로 분류하지 않는다. ACM에서 1168초에 여전히 tx_timeout 합계 2, carrier 1, tx_errors 0. 기존 SSH로 131072 B 읽기 전후 카운터 2 유지, SHA256 ceb40d5b85a77e0b0a381e0b4bad83e107ae967a31fecb61951b9e6e38c605aa. 장시간 대용량 전송 안정성은 미검증이다. [원격 복귀](../REPORT_EVIDENCE_KO.md)를 함께 참조한다.
- 현재 부팅만 복구 대상으로 지정했다. 동일한 4개 원문 레코드와 순번·해시, 현 부팅과 누적 횟수, 실제 전송 재개, 열 보호·스토리지·서비스·복구·유휴 상태를 동시에 확인한다. 이 경로는 승인된 기본 구성으로의 정상 재부팅만 수행한다. 시험 파일 작성과 교환, 드라이버 적재를 허용하지 않는다. 다른 경고나 누락·추가 시간 초과·링크 불량은 중단한다. 새 부팅에는 이전 경고나 taint를 허용하지 않는다. 로그와 기존 검사 기준을 유지한다.

### ACM에서 장애 확인

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d526d317dfdb2f1fe93b1a365a777a77dfebd26552426ee245108fe82c7eda70'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu;echo OBS=state:$(systemctl is-system-running);echo OBS=taint:$(cat /proc/sys/kernel/tainted);echo OBS=uptime:$(cut -d. -f1 /proc/uptime);echo OBS=free:$(df -B1 /|awk 'NR==2{print $4}');echo OBS=storage:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=temp:$(cat /sys/class/thermal/thermal_zone*/temp|sort -rn|head -1);echo OBS=iface:$(cat /sys/class/net/wlan0/operstate);echo OBS=drv:$(basename \"$(readlink -f /sys/class/net/wlan0/device/driver)\"); for f in tx_packets tx_errors tx_dropped rx_packets rx_errors;do echo OBS=$f:$(cat /sys/class/net/wlan0/statistics/$f);done;test ! -e /boot/e850-ports-test","set -eu;journalctl -b -k --no-pager -o short-monotonic|grep -Ei 'NETDEV WATCHDOG|WARNING: CPU:|Call trace:|dev_watchdog|transmit queue|transmit timed out|tx timeout|tx_timeout|tx timeout|firmware trap|I/O error|Oops:|Kernel panic|mmc[0-9]:.*timeout'|tail -16|sed -E 's/^[^]]+\\] [^ ]+ kernel: //;s/[^a-zA-Z0-9_.:=+-]/_/g;s/^/OBS=/'|cut -c1-173","set -eu;journalctl -b -k --no-pager -o short-monotonic|awk '$2+0>=560 && $2+0<640'|sed -E 's/^[^]]+\\] [^ ]+ kernel: //;s/[[:xdigit:]]{2}(:[[:xdigit:]]{2}){5}/hidden/g' |grep -Ei 'wlan|scsc|slsi|queue|netdev|timeout|hip4|tx_|traffic'|grep -Eiv 'ssid|addr|mac |interface.*ip|uid|link.*ip'|tail -15|sed -E 's/[^a-zA-Z0-9_.:=+-]/_/g;s/^/OBS=/'|cut -c1-130"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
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

### 누적 횟수와 시간 대조

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d526d317dfdb2f1fe93b1a365a777a77dfebd26552426ee245108fe82c7eda70'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu; q=/sys/class/net/wlan0/queues/tx-8;for k in tx_timeout tx_maxrate traffic_class;do if test -f \"$q/$k\";then echo OBS=$k:$(cat \"$q/$k\");fi;done;echo OBS=taint:$(cat /proc/sys/kernel/tainted);echo OBS=state:$(cat /sys/class/net/wlan0/operstate);echo OBS=driver:$(basename \"$(readlink -f /sys/class/net/wlan0/device/driver)\");echo OBS=bytes:$(cat /sys/class/net/wlan0/statistics/tx_bytes);echo OBS=up:$(cut -d. -f1 /proc/uptime);echo OBS=free:$(df -B1 /|awk 'NR==2{print $4}');ls /sys/class/net/wlan0/queues/tx-8|sed 's/^/OBS=property:/'","journalctl -b -k -o short-monotonic --no-pager|awk '/slsi_net_tx_timeout|NETDEV WATCHDOG|WARNING: CPU:|slsi_netif_show_stats:.*tx_bytes/ {gsub(/.*kernel: /,\"&\");print}'|sed -E 's/^\\[ *([0-9]+)\\.[0-9]+\\] [^ ]+ kernel: /\\1:/;s/[^a-zA-Z0-9_.:=+-]/_/g;s/^/OBS=/'|cut -c1-130|tail -16;echo OBS=tmp:$(stat -c %s /dev/shm/e850-opp-49a31891b26e5ce28db1);test ! -e /boot/e850-ports-test"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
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

### 원본 레코드 확인

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d526d317dfdb2f1fe93b1a365a777a77dfebd26552426ee245108fe82c7eda70'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["python3 -I -c 'import os,hashlib,re\nfd=os.open(\"/dev/kmsg\",os.O_RDONLY|os.O_NONBLOCK)\nh=hashlib.sha256();i=-1; gaps=0\nwhile True:\n try:b=os.read(fd,65536)\n except BlockingIOError:break\n except BrokenPipeError:gaps+=1;continue\n n=int(b.split(b\",\")[1])\n if i!=-1 and n!=i+1:print(\"OBS=gap\",i,n,sep=\":\")\n if i==-1:print(\"OBS=first\",n,sep=\":\")\n i=n;h.update(b)\n if any(x in b for x in [b\"WARNING: CPU:\",b\"NETDEV WATCHDOG\",b\"slsi_net_tx_timeout\"]):print(\"OBS=event\",n,hashlib.sha256(b).hexdigest(),sep=\":\")\nprint(\"OBS=last\",i,gaps,h.hexdigest(),sep=\":\")'","echo OBS=carrier:$(cat /sys/class/net/wlan0/carrier);awk '{s+=$1}END{print \"OBS=timeouts:\"s}' /sys/class/net/wlan0/queues/tx-*/tx_timeout;echo OBS=tx8:$(cat /sys/class/net/wlan0/queues/tx-8/tx_timeout);echo OBS=err:$(cat /sys/class/net/wlan0/statistics/tx_errors);echo OBS=state:$(systemctl is-system-running)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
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

### 한정 SSH 읽기

```bash
python3 -I - live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')

cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d526d317dfdb2f1fe93b1a365a777a77dfebd26552426ee245108fe82c7eda70\ntest \"$(cat /sys/class/net/wlan0/queues/tx-8/tx_timeout)\" = 2\ntest \"$(cat /sys/class/net/wlan0/operstate)\" = up\ncd /var/lib/dpkg\nsha256sum status\nhead -c 131072 status|sha256sum\nhead -c 131072 status\ntest \"$(cat /sys/class/net/wlan0/queues/tx-8/tx_timeout)\" = 2"
subprocess.run(['bash','-n','-c',cmd],check=True)
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=32)
print('ssh',r.returncode,len(r.stdout),len(r.stderr))
assert r.returncode==0 and not r.stderr
a,b,p=r.stdout.split(b'\n',2)
assert len(p)==131072 and hashlib.sha256(p).hexdigest()==b.split()[0].decode()
print('readback',len(p),hashlib.sha256(p).hexdigest())
if r.returncode:sys.exit(1)
PY
```

### 과거 실패 로그 및 반례

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
import inspect,sys,runpy
ns=runpy.run_path(sys.argv[1])
f,ctx=ns['context']()
z,promote,ins,x,mf,new,env=ctx
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import types,hashlib,re
from pathlib import Path
private=Path.home()/'.local/share/e850-evidence'
raw=(private/'e850-itmon-boot-099e69b5ca/session.log').read_text(errors='replace')
fn=ns['recovery_faults']
def query(t):
 fn(ctl,types.SimpleNamespace(query=lambda *args:t),None,d)
query(raw)
def reject(fn):
 try:fn()
 except (RuntimeError,AssertionError):return
 raise ValueError('unsafe result')
for v in [raw.replace('574.170861','574.170862'),raw+raw,raw+'\n[  101.000000] E850_CORE STOP\n',raw+'\n[  601.001122] WARNING: CPU: 1\n','']:reject(lambda:query(v))
def need(v,msg):
 if not v:raise RuntimeError(msg)
EVENTS={n:hashlib.sha256(str(n).encode()).hexdigest() for n in ns['WLAN_RECOVERY_EVENTS']}
exec(ns['WLAN_RECOVERY_CHECK'])
reject(lambda:check_history(2517,b'bad',''))
for n in EVENTS:assert check_history(n,str(n).encode(),'')==(n==2517)
reject(lambda:check_history(2517,b'2517',''))
reject(lambda:check_history(2717,b'','slsi_net_tx_timeout'))
reject(lambda:check_history(2718,b'','NETDEV WATCHDOG'))
assert not check_history(2719,b'','WARNING: CPU:')
print('RECOVERY_MOCK_PASS')
sys.argv=['controller','--review-wlan-return']
ns['main']()
PY
```

### 이 보드 기본 구성 복귀 경로

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --recover-wlan-default
```

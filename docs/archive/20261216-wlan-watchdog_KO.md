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

## 정상 부팅 후 PC의 SSH 준비 확인

기존 50ff3c08…는 02:50:00 SSH 단절 후 02:50:02에 창을 정리했으며, 02:50:37에 lookup=timeout을 기록하고 종료했다. 연결 재시도 단계에서 VPN 응답과 보드의 SSH 기동 완료를 구분해야 한다. 이 기록으로 VPN의 실제 경로나 시간 초과의 원인까지 확정하지 않는다. [PC 실행기](../../tools/desktop/Open-E850.ps1)는 기존 등록 정보의 HostName 하나와 포트 2222 항목 하나만 허용한다. 정상 세션이 끊긴 경우 대기 중 등록 대상의 OpenSSH 식별 줄을 제한 시간 안에 읽는다. 실제 인증은 기존 고정 호스트 키와 전용 키로 한 번 진행한다. 인증 실패, 사용자의 정상 종료, 3회 세션 상한을 유지한다.

WSL에서 원본 PowerShell 바이트의 SHA256을 검증하고 Base64로 변환해 __B64__를 치환했다. PC 주소와 실제 비밀 값은 저장하지 않는다. 아래는 기존 디렉터리와 이전 실행기가 있는 PC에서만 사용한 이력이다.

### Windows PowerShell 준비 및 조회 대역과 실제 등록 대상 확인

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "50ff3c08a21295c058ffeb300711fbc749feae76f3d1c1231d8d1df261268812" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

"PARSE_ACL_PASS"
function Write-E850State([string]$event) { $script:event=$event }
$x=$s.IndexOf('        $lookup = [Diagnostics.Process]::new()')
$y=$s.IndexOf('        $bytes = [Convert]',$x)
$test=$s.Substring($x,$y-$x)
$ssh="$env:WINDIR\System32\WindowsPowerShell\v1.0\powershell.exe"
foreach($mode in 'valid','malformed','failed','delayed'){
 $argsLine=switch($mode){
 'valid'{'-NoProfile -NonInteractive -Command "Write-Output AAAAAAAAAAA="'}
 'malformed'{'-NoProfile -NonInteractive -Command "Write-Output bad"'}
 'failed'{'-NoProfile -NonInteractive -Command "exit 9"'}
 'delayed'{'-NoProfile -NonInteractive -Command "Start-Sleep 6"'}
 }
 $body=$test -replace '(?m)^ +\$opts.Arguments = .*$',('            $opts.Arguments = ' + [char]39 + $argsLine + [char]39)
 if($body.Contains('base64 -w0')){throw 'test isolation'}
 if($mode -eq 'delayed'){$body=$body.Replace('WaitForExit(25000)','WaitForExit(250)')}
 $script:event='';$ok=$false
 try{. ([scriptblock]::Create($body));$ok=$true}catch{if($_.Exception.Message -notmatch 'Check Tailscale|did not answer'){throw}}
 if($ok -ne ($mode -eq 'valid')){throw $mode}
 if($mode -eq 'delayed' -and $script:event -ne 'lookup=timeout'){throw $mode}
 if($mode -eq 'failed' -and $script:event -ne 'lookupExit=9'){throw $mode}
}
"LOOKUP_MOCK_PASS_4"
$start=$s.IndexOf("function Write-E850State")
$end=$s.IndexOf("function Invoke-E850View")
. ([scriptblock]::Create($s.Substring($start,$end-$start)))
$part=$s.Substring($s.IndexOf("function Test-E850SshReady"),$s.IndexOf("function Wait-E850Peer")-$s.IndexOf("function Test-E850SshReady"))
$part=$part.Replace('$socket = [Net.Sockets.TcpClient]::new()','$socket=$stub')
$stub=[pscustomobject]@{}
$stub |Add-Member ScriptMethod ConnectAsync {param($a,$p) if($p -ne 2222){throw "port"};return [Threading.Tasks.Task]::FromResult($true)}
$stub |Add-Member ScriptMethod GetStream {return $streamMock}
$stub |Add-Member ScriptMethod Dispose {$script:disposed++}
$streamMock=[pscustomobject]@{ReadTimeout=0}
$streamMock |Add-Member ScriptMethod ReadByte {if($script:i -ge $seq.Length){return -1};$v=[int]$seq[$script:i];$script:i++;return $v}
$script:disposed=0
& {
 . ([scriptblock]::Create($part))
 foreach($seq in "SSH-2.0-OpenSSH_9.2p1 Debian`r`n","SSH-2.0-OpenSSH_9.2p1","HTTP/1.0`r`n","",("a"*270)){
  $script:i=0
  $r=Test-E850SshReady "mock"
  if($r -ne ($seq -match "Debian")){throw "bad service readiness"}
 }
}
if($script:disposed -ne 5){throw 'socket leak'}
"READY_MOCK_PASS_5"
Wait-E850Peer
"ACTUAL_VPN_SSH_READY"

$start=$s.IndexOf('        while (!$window.WaitForExit')
$end=$s.IndexOf('    } finally {',$start)
$mock=[scriptblock]::Create($s.Substring($start,$end-$start))
function Get-E850Listener {return $listener}
function Get-NetTCPConnection {return $socket}
$viewer="own";$established=$true
foreach($case in "close","lost","wrong","socket","listener","refuse","live"){
 $script:ticks=0;$script:closed=0;$listener=$case -eq "listener";$socket=$case -eq "socket"
 $tunnel=[pscustomobject]@{HasExited=$case -ne "live";ExitCode=255;ExitTime=[datetime]"2026-12-01"}
 $window=[pscustomobject]@{Path="own";MainWindowTitle="TigerVNC";Id=1;ExitTime=[datetime]"2026-11-30"}
 if($case -eq "wrong"){$window.Path="foreign"}
 $window|Add-Member ScriptMethod WaitForExit {param($ms); $script:ticks++;return ($case -eq "close" -or $ms -eq 4000 -or $script:ticks -gt 3)}
 $window|Add-Member ScriptMethod Refresh {}
 $window|Add-Member ScriptMethod CloseMainWindow {$script:closed++;return ($case -ne "refuse")}
 try{$out=& $mock}catch{if($_.Exception.Message -notmatch "viewer"){throw};$out="STOP"}
 if($case -eq "lost"){if($out -ne $true -or $script:closed -ne 1){throw "lost test"}}
 elseif($case -in "close","live"){if($out -ne $false -or $script:closed){throw "live test"}}
 elseif($out -ne "STOP" -or ($case -ne "refuse" -and $script:closed)){throw "test"}
}

$listener=$false
foreach($case in "ordered","simultaneous","manual","startup","replaced","alive","status","interval"){
 $established=$case -ne "startup"
 $listener=$case -eq "replaced"
 $tunnel=[pscustomobject]@{HasExited=$case -ne "alive";ExitCode=255;ExitTime=[datetime]"2026-12-01"}
 if($case -eq "status"){$tunnel.ExitCode=0}
 $window=[pscustomobject]@{ExitTime=$tunnel.ExitTime.AddMilliseconds(20)}
 if($case -eq "simultaneous"){$window.ExitTime=$tunnel.ExitTime}
 if($case -eq "manual"){$window.ExitTime=$tunnel.ExitTime.AddMilliseconds(-20)}
 $window|Add-Member ScriptMethod WaitForExit {param($ms); return ($case -ne "interval" -or $ms -eq 1500)}
 $out=& $mock
 if($out -ne ($case -in "ordered","interval")){throw "order test $case"}
}
"MOCK_PASS_15"
if(Test-E850ViewerFrame 0){throw "invalid PID"}
function Test-E850ViewerFrame($idNumber){return ($case -eq "secondary" -and $idNumber -eq 1 -and $script:ticks -eq 2)}
foreach($case in "delayed","secondary","late","orderly","never","other","negative","absent","unknown","unverified"){
 $script:closed=0;$script:ticks=0;$viewer="own";$established=$false;$listener=$false;$socket=$false
 $tunnel=[pscustomobject]@{HasExited=$false;ExitCode=255;ExitTime=[datetime]"2026-12-01"}
 if($case -eq "orderly"){$tunnel.ExitCode=0}
 if($case -in "negative","unverified"){$tunnel.ExitCode=-1}
 if($case -eq "absent"){$tunnel.ExitCode=$null}
 if($case -eq "unknown"){$tunnel.ExitCode=-2}
 if($case -eq "other"){$tunnel.ExitCode=1}
 $window=[pscustomobject]@{Path="own";MainWindowTitle="loading";Id=1;HasExited=$false}
 $window|Add-Member ScriptMethod WaitForExit {param($ms)
   if($ms -eq 500 -and $case -eq "delayed"){$this.MainWindowTitle="TigerVNC"};if($ms -eq 4000){return $true}
   if($ms -eq 1000){
    $script:ticks++
    if($script:ticks -eq 2 -and $case -notin "never","secondary","unverified"){$this.MainWindowTitle="Test - TigerVNC"}
    if($script:ticks -eq 3){if($case -ne "delayed"){$this.MainWindowTitle="TigerVNC"};$tunnel.HasExited=$true}
    if($script:ticks -gt 4){throw "loop"}
   }
   return $false
 }
 $window|Add-Member ScriptMethod Refresh {}
 $window|Add-Member ScriptMethod CloseMainWindow {$script:closed++;return $true}
 function Get-NetTCPConnection {if($script:ticks -eq 2 -and ($window.MainWindowTitle -eq "Test - TigerVNC" -or $case -eq "secondary")){return 1}}
 try{$out=& $mock}catch{if($_.Exception.Message -notmatch "viewer"){throw};$out="STOP"}
 if($case -in 'delayed','secondary','late','orderly','negative'){if($out -ne $true -or $script:closed -ne 1){throw "bad $case"}}
 elseif($out -ne 'STOP' -or $script:closed){throw "unsafe $case"}
}
"MOCK_PASS_25"
```

### Windows PowerShell 보관과 적용

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "50ff3c08a21295c058ffeb300711fbc749feae76f3d1c1231d8d1df261268812" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){"ACTIVE_LISTENER_KEEP";exit 0}
if(@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count){"ACTIVE_VIEWER_KEEP";exit 0}
$bak=$f+".before-50ff3c08"
$tmp=$f+".next-0198dab5"
if((Test-Path $bak) -or (Test-Path $tmp)){throw "check prior backup"}
$stream=[IO.File]::Open($tmp,"CreateNew","Write","None")
try{$stream.Write($raw,0,$raw.Length);$stream.Flush($true)}finally{$stream.Dispose()}
if((Get-FileHash $tmp).Hash -ne $hash){throw "temp hash"}
[IO.File]::Replace($tmp,$f,$bak,$false)
if((Get-FileHash $f).Hash -ne $hash -or (Get-FileHash $bak).Hash -ne "50ff3c08a21295c058ffeb300711fbc749feae76f3d1c1231d8d1df261268812"){throw "final hash"}
"BACKUP_OK_LAUNCHER_OK"

$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){ throw "launcher"}

$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && test `$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -d' ' -f1) = a53455cbc092ea6b215b238ea9f18408b79d83e60b80a5b49aa4aafba815bb7f && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){throw "launcher"}
$lnk=Join-Path ([Environment]::GetFolderPath("Desktop")) "E850 Linux.lnk"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if($s.TargetPath -ne "$PSHOME\powershell.exe" -or $s.Arguments -ne ("-NoProfile -NonInteractive -WindowStyle Hidden -File "+[char]34+$path+[char]34)){throw "shortcut"}
if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){"ExistingListener";exit 0}
if(@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count){"ExistingViewer";exit 0}
if(@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"|Where-Object {$_.ProcessId -ne $PID -and $_.CommandLine -match ' -File .*Open-E850.ps1"?$'}).Count){throw "existing supervisor"}
Start-Process -FilePath $lnk
Start-Sleep 10
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
```

## 복귀 실측과 다음 시험의 조건

6ac284d. e850-itmon-boot-dd753d6ee5 WLAN_DEFAULT_RECOVERY_PASS. session.log bbacd18b83e90867cbeb691a53f0f952addd7c73852c245d053e30f28fab24b8, restored-service.zip 41322 B 4a0279111e671413820968a70ad80a8e2902083337c68b0a203e23d234ee9eb3. 환경 131072 B 일치. e850-tmu-status-afb395723742.json ece75de8199bf25687f2fd7138ba99c68d4a43130c5024cd071689c13e4fe45b, 26개 관측 성공. DHCP 37.164418초, 모듈 77/77, 서비스 실패 0, 지연 0, HDMI 123/123, IERR 0, 초기 MMC 지연 1회. taint 12288. CPU 초기 실패가 남은 일반 부팅이다. Windows 새 실행기 0198dab5… 백업 및 적용. 전용 뷰어와 SSH 루프백 연결, 정상 응답을 확인했다. 이전 /dev/shm은 재부팅으로 사라져 재전송이 필요하다.

### 다음 기동 전 큐 카운터 모의시험

```python
import runpy,tempfile,types
from pathlib import Path as P
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
def once(s,a,b):
 assert s.count(a)==1
 return s.replace(a,b)
s=m['healthy_wlan_boot'](types.SimpleNamespace(once=once),'def state():\n    return "checked"\n')
assert s.count("tx_timeout")==2
def need(v,msg):
 if not v:raise RuntimeError(msg)
def read(p):return p.read_text().strip()
with tempfile.TemporaryDirectory() as root:
 d=P(root)
 exec(s.replace('/sys/class/net/wlan0',root))
 def check(valid):
  try:assert state()=='checked'
  except (OSError,RuntimeError):assert not valid
  else:assert valid
 check(False)
 for n,value in [('carrier','1'),('operstate','up'),('statistics/tx_errors','0'),('queues/tx-8/tx_timeout','0'),('queues/tx-0/tx_timeout','0')]:
  p=d/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value)
 check(True)
 for p in list(d.rglob('*')):
  if not p.is_file():continue
  value=p.read_text();p.write_text('99');check(False);p.write_text(value)
print('CARRIER_AND_TX_COUNTERS_PASS')
```

## 22500b0 일반 부팅 원격 복귀 후 실측

### WSL Ubuntu 무선 큐·인증 상태 대조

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
extra=["set -eu;cd /sys/class/net/wlan0;echo OBS=state:$(systemctl is-system-running);echo OBS=link:$(cat operstate):$(cat carrier):$(cat statistics/tx_errors):$(cat statistics/rx_errors);echo OBS=sum:$(awk '{s+=$1} END{print NR \":\" s}' queues/tx-*/tx_timeout);echo OBS=storage:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=taint:$(cat /proc/sys/kernel/tainted);echo OBS=uptime:$(cut -d. -f1 /proc/uptime);echo OBS=errors:$(journalctl -k -b -o cat --no-pager |grep -Eic 'NETDEV WATCHDOG|slsi_net_tx_timeout|WARNING: CPU:|EXT4-fs error|Buffer I/O error|Kernel panic|Oops:|DTP detected|CSIS_ERR_LOST|firmware panic')","set -eu;for u in e850-wifi wpa_supplicant@wlan0 e850-tailscaled e850-access;do echo OBS=$u:$(systemctl show -p ActiveState --value \"$u\"):$(systemctl show -p NRestarts --value \"$u\");done; journalctl -b -u wpa_supplicant@wlan0 -o cat --no-pager | grep -oE 'CTRL-EVENT-(DISCONNECTED|CONNECTED|EAP-SUCCESS|EAP-FAILURE|ASSOC-REJECT|SSID-TEMP-DISABLED)'|sort|uniq -c|awk '{print \"OBS=\" $2 \":\" $1}'","set -eu; journalctl -b -k -o short-monotonic --no-pager |awk '$2+0>33'|grep -Eio 'slsi_net_tx_timeout|NETDEV WATCHDOG|deauthenticat|disassoc|link down|link up|failed to read out thermal zone|is_resource_open is fail|Unexpected interrupt latency|firmware error|firmware trap|firmware panic|I/O error|EXT4-fs error' |tr ' ' _ |sort|uniq -c|awk '{print \"OBS=\" $2 \":\" $1}';echo OBS=journal_complete"]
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

### 민감한 식별자와 시간 구간 분리 모의시험

```bash
set -euo pipefail
set -eu;printf '%s\n' '[  206.445] host secret Connection reset secret' '[  18.2] secret fatal:' |sed -En 's/^\[ *([0-9]+)\.[0-9]+\].*/\1 &/p' |awk '$1>=45&&$1<=265' |sed -En 's/^([0-9]+) .*(Accepted publickey|Disconnected from|Connection closed|Connection reset|Broken pipe|Timeout, client not responding|Received disconnect|fatal:|error:|Connection timed out|server listening|Corrupted MAC|message authentication code incorrect|ssh_dispatch_run_fatal).*$/OBS=SSH:\1:\2/ip'|tr ' ' _|tail -18;echo OBS=DONE0
set -eu;printf '%s\n' '[  206.445] host secret i/o timeout secret' '[  18.2] secret fatal:' |sed -En 's/^\[ *([0-9]+)\.[0-9]+\].*/\1 &/p' |awk '$1>=45&&$1<=265' |sed -En 's/^([0-9]+) .*(derphttp.Client.Connect|derphttp.Client.Recv|derphttp.Client.Send|rebind|read error|reconnected|no route to host|i\/o timeout|linkchange|closing connection|unexpected state|context deadline exceeded|network is unreachable|derp connection|TLS handshake timeout|network map update).*$/OBS=VPN:\1:\2/ip'|tr ' ' _|tail -18;echo OBS=DONE1
set -eu;printf '%s\n' '[  206.445] host secret NETDEV WATCHDOG secret' '[  18.2] secret fatal:' |sed -En 's/^\[ *([0-9]+)\.[0-9]+\].*/\1 &/p' |awk '$1>=45&&$1<=265' |sed -En 's/^([0-9]+) .*(TCP: out of memory|oom-kill|NETDEV WATCHDOG|slsi_net_tx_timeout|thermal.*critical|oom_reaper|tcp.*reset|TCP: request_sock|Out of memory: Killed process).*$/OBS=KERN:\1:\2/ip'|tr ' ' _|tail -18;echo OBS=DONE2
```

### 해당 부팅의 연결 계층별 대조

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
extra=["set -eu;journalctl -b -u e850-access --no-pager -o short-monotonic |sed -En 's/^\\[ *([0-9]+)\\.[0-9]+\\].*/\\1 &/p' |awk '$1>=45&&$1<=265' |sed -En 's/^([0-9]+) .*(Accepted publickey|Disconnected from|Connection closed|Connection reset|Broken pipe|Timeout, client not responding|Received disconnect|fatal:|error:|Connection timed out|server listening|Corrupted MAC|message authentication code incorrect|ssh_dispatch_run_fatal).*$/OBS=SSH:\\1:\\2/ip'|tr ' ' _|tail -18;echo OBS=DONE0","set -eu;journalctl -b -u e850-tailscaled --no-pager -o short-monotonic |sed -En 's/^\\[ *([0-9]+)\\.[0-9]+\\].*/\\1 &/p' |awk '$1>=45&&$1<=265' |sed -En 's/^([0-9]+) .*(derphttp.Client.Connect|derphttp.Client.Recv|derphttp.Client.Send|rebind|read error|reconnected|no route to host|i\\/o timeout|linkchange|closing connection|unexpected state|context deadline exceeded|network is unreachable|derp connection|TLS handshake timeout|network map update).*$/OBS=VPN:\\1:\\2/ip'|tr ' ' _|tail -18;echo OBS=DONE1","set -eu;journalctl -b -k --no-pager -o short-monotonic |sed -En 's/^\\[ *([0-9]+)\\.[0-9]+\\].*/\\1 &/p' |awk '$1>=45&&$1<=265' |sed -En 's/^([0-9]+) .*(TCP: out of memory|oom-kill|NETDEV WATCHDOG|slsi_net_tx_timeout|thermal.*critical|oom_reaper|tcp.*reset|TCP: request_sock|Out of memory: Killed process).*$/OBS=KERN:\\1:\\2/ip'|tr ' ' _|tail -18;echo OBS=DONE2"]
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

### 03:12:37 단절 후 대조 결과

WSL Ubuntu e850-platform-obs-9f87e80a67c2.json은 무선 연결·EAP 성공이 각 1회, 기록된 재인증과 서비스 재시작 0회, 큐 71개 누적 시간 초과 0을 나타낸다. e850-platform-obs-f1ea7cbde387.json에서는 부팅 45–265초 중 지정한 패턴으로 SSH 197초 Connection closed 1회만 확인했다. 연결의 주체나 종료 원인을 단정할 수 없다. 03:17 Windows에서 뷰어 1개와 터널 소유, 창 응답 및 동일 세션 유지를 확인했다. 이 구간에 종전 txq 8 장애가 재발했다는 증거는 없다. 장시간·대용량 조건의 근본 원인은 별도로 남긴다.

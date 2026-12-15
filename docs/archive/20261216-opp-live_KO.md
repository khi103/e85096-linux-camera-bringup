# CPU 전환·카메라 표 일회 시험과 Windows 재접속

## 실제 결과

e86429b에서 기존 [통합 시험](20261216-opp-dvfs_KO.md) 제어기를 사용했다. 입력은 후보 DTB b4367574…, initramfs 10367fc8…, ACME 54794262…다. WSL Ubuntu 관리 환경의 실행 이력이다. 동일 보드에 재실행하면 안 된다.

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --approved-opp-trial
```

- 새 폴더에 20개 확인. UART의 ITMON_PEER_CRC_AND_FDT_PASS opp 및 Debian의 ITMON_OBSERVED 1 1 1 1, TABLE_READBACK 237, DEFAULT_GUARD_PASS 확인. 237개는 시나리오 수가 아니며 table0의 전체 속성 수다. 카메라 실행 중 DVFS 요청과 ISP 처리 여부는 별도로 확인한다.
- e850-itmon-boot-305950c09b/restored-service.zip 41380 B 059b7103c3091a54841e5d4bd9df43a46a1bbf3a7fd0243560c36e75a31a069c, cpu.json 13614 B 21bca99e90432d1641227c103783318a0cd7724eea27e36e3dbf3e9e82eee228. 개인 WSL 원본을 사용했다. Library 도구는 이 세션에 없다.

| 부하와 해당 정책 | 변경 전 전환 | 변경 후 전환 | 변경 후 546 / 2002 MHz 체류 증가 | 표 밖의 관측 |
|---|---:|---:|---:|---:|
| CPU4, policy4 | 0 | 168 | 239 / 15 | 0 |
| CPU0, policy0 | 140 | 354 | 113 / 120 | 0 |

기존 8초간 35 ms 계산, 65 ms 휴식의 같은 부하에서 각각 전체 12개 동작점의 체류 시간이 증가했다. 157개 행의 vdd_cpu 설정 범위는 637500–1125000 µV, LITTLE0·LITTLE1·G3D 최고 온도는 각각 42·41·38°C, 냉각 단계는 0이었다. 전압 설정 변화와 정책별 전환을 확인했다. cpuinfo와 scaling 두 정책의 순차 판독이 일치한 행은 146개다. 물리 측정이나 온도 제한 유발 시험은 하지 않았다. [변경 전 계측 정의](20261216-cpu-rail_KO.md)를 유지했다.

## Windows 자동 재연결

실제 SSH 프로세스 종료값 -1이 처음 로그 요약의 양수 전용 패턴에서 누락됐다. 원본 connection-35f70761… 기록을 다시 읽었다. 기존 코드 146행이 이 값을 거부했다. bd1271f의 [실행기](../../tools/desktop/Open-E850.ps1)는 기존 데스크톱 연결이 증명되고 전용 연결 해제 창만 남아 있을 때 -1도 처리한다. 수동 종료와 불명확한 상태에서는 다시 열지 않는다.

첫 복구는 기존 전용 팝업 확인 후 백업과 실행기 교체로 진행했다. 이후 같은 Windows 실행기의 connection-3850f801… 기록에서 한국 시간 01:59:44 session=0 desktop=True, 02:00:27 sshExit=-1 desktop=True, 02:00:30 dialog=confirmed poll=0 및 viewer=disconnected, 02:01:38 session=1 desktop=True가 확인됐다. 70.736초 만에 다시 연결됐다. PC에서 새 연결을 실행하지 않았다. SSH로 systemd running과 77개 모듈, Wi-Fi·HDMI·데스크톱·패널의 활성 상태를 확인하고 [실제 원격 입력](../REPORT_EVIDENCE_KO.md)을 측정했다. DC 전원 차단 및 독립 POWER는 시험하지 않았다.

## 실행 코드

아래 Windows PowerShell의 __B64__ 자리는 bd1271f의 Open-E850.ps1 원본 전체를 줄바꿈 없이 Base64로 넣은 부분이다. 이전 실험 원본의 개별 세션에 한정된 코드다. 새 보드 초기 설치에 사용하지 않는다.

### 시험 전 SSH 상태

```bash
python3 -I - live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')

cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = a4c3627165704646fd5bae15648a21044e2d2096ec0d9b245bb0904de21b1cd8\nexport LC_ALL=C\nsystemctl is-system-running\np=/run/e850-desktop-$(id -un)\ntest ! -e /boot/e850-opp-test\ntest ! -e /dev/shm/e850-opp-ae702b805f647c16b334\ntest -d \"$p/workspace\"\ncd \"$p/workspace\"\nfind . -mindepth 1 -maxdepth 1 ! -name .config ! -name .cache ! -name .local ! -name Desktop ! -name .dbus -print |wc -l\nfind Desktop -mindepth 1 -print|wc -l\ncat /sys/class/thermal/thermal_zone*/temp\nps -u \"$(id -un)\" -o comm= |sort |uniq -c |head -40\ndf -B1 --output=avail / |tail -1\nsystemctl is-active \"e850-desktop@$(id -un).service\" \"e850-xfce@$(id -un).service\"\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=35)
print('SSH',r.returncode,len(r.stderr),r.stdout.decode()[:520])
if r.returncode:sys.exit(1)
PY
```

### WSL의 CPU 결과 계산, d는 위 비공개 결과 폴더

```python
from collections import Counter
p=d/'cpu.json'
if p.exists():
 b=p.read_bytes()
 print('cpu.json',len(b),hashlib.sha256(b).hexdigest())
 if len(b)==13614:
  assert hashlib.sha256(b).hexdigest()=='21bca99e90432d1641227c103783318a0cd7724eea27e36e3dbf3e9e82eee228'
  a=json.loads(b)
  rows=a['rows']
  print('rows',len(rows),'temps',[(min(col),max(col)) for col in list(zip(*rows))[6:]],'kmsg last',a['last'])
  for phase,(initial,after,n) in a['stats'].items():
   print(phase,n)
   rr=[r for r in rows if r[0]==phase]
   for i,(x,y) in enumerate(zip(initial,after)):
    t=lambda w:{int(k):int(v) for k,v in (l.split() for l in w['ticks'].splitlines())}
    print('policy',i*4,'trans',y['total']-x['total'],{k:b-t(x)[k] for k,b in t(y).items() if b!=t(x)[k]},'unlisted',sum(r[2+i] not in t(x) or r[4+i] not in t(x) for r in rr))
   print(Counter((r[2],r[3],r[6]) for r in rr).most_common(7))
  print('agree',sum(r[2:4]==r[4:6] for r in rows))
print('other',[(p.name,p.stat().st_size) for p in d.iterdir() if p.name!='cpu.json'])
```

### 이전 자료의 내부 ZIP 확인

```python
import io,zipfile,stat,hashlib,re,os,json,tempfile
from pathlib import Path
from collections import Counter
P=Path('/mnt/c/Users/Public')
c=Counter()
hits=[]
rx=re.compile(r'(?i)(?:setfile[^/]*5647[^/]*|is_(?:lib|rta))\.bin$')
def check(z,level):
 c['top' if not level else 'inner']+=1
 for info in z.infolist():
  n=info.filename.replace('\\','/').rsplit('/',1)[-1]
  if not n:continue
  if rx.fullmatch(n):
   hits.append([level,n,info.file_size,info.CRC])
  if not n.lower().endswith(('.zip','.tar.gz','.tgz','.7z','.img','.tar','.tar.xz')):continue
  if not n.lower().endswith('.zip'):c['other']+=1;continue
  if level>=3 or info.file_size>64*1024**2 or info.file_size>300*max(1,info.compress_size) or c['read']+info.file_size>512*1024**2 or info.flag_bits&1:
   c['excluded']+=1;continue
  c['read']+=info.file_size
  with zipfile.ZipFile(io.BytesIO(z.read(info))) as child:check(child,level+1)
for p in sorted(P.glob('e850*.zip')):
 if p.is_symlink() or not stat.S_ISREG(p.lstat().st_mode):continue
 try:
  with zipfile.ZipFile(p) as z:check(z,0)
 except (OSError,zipfile.BadZipFile,ValueError,RuntimeError):c['errors']+=1
os.umask(0o077)
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-camera-index-',suffix='.json',delete=False) as f:
 raw=json.dumps([dict(c),hits],sort_keys=True).encode()
 f.write(raw);print(Path(f.name).name,hashlib.sha256(raw).hexdigest(),dict(c),'hits',len(hits))
```

### 종료 코드 원본 대조

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "80e5db0a228ac8d05caa812505e7ba611901be9c2dbbbc2ca2d0169bd78abdee"){ throw "launcher"}

$w=@(Get-Process vncviewer -ErrorAction SilentlyContinue| Where-Object {$_.Path -eq "$d\vncviewer.exe"})
"Count="+$w.Count
if($w.Count -eq 1){
"AppTitleMatch="+[bool]($w[0].MainWindowTitle -match ".+ - TigerVNC$")+" Blank="+[string]::IsNullOrWhiteSpace($w[0].MainWindowTitle)+" Popup="+[bool]($w[0].MainWindowTitle -eq 'TigerVNC')
"Frame="+[bool]($w[0].MainWindowHandle -ne 0)+" Responsive="+$w[0].Responding
}
Get-NetTCPConnection -LocalPort 15990 -ErrorAction SilentlyContinue |ForEach-Object {"Tunnel="+$_.State+" Loopback="+[bool]($_.LocalAddress -eq "127.0.0.1")}
Get-NetTCPConnection -RemotePort 15990 -ErrorAction SilentlyContinue |ForEach-Object {"Viewer="+$_.State+" Loopback="+[bool]($_.RemoteAddress -eq "127.0.0.1")+" Owner="+[bool]($_.OwningProcess -in $w.Id)}
"Supervisor="+@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"|Where-Object {$_.CommandLine -match ' -File .*Open-E850.ps1"?$'}).Count
$s=[IO.File]::ReadAllText("$d\Open-E850.ps1")
$start=$s.IndexOf("function Test-E850ViewerFrame")
$end=$s.IndexOf("function Invoke-E850View")
. ([scriptblock]::Create($s.Substring($start,$end-$start)))
if($w.Count -eq 1){
"Unique="+(Test-E850ViewerFrame $w[0].Id)+" Desktop="+(Test-E850Desktop $w[0])
}
$last=Get-ChildItem -Path $d -Filter "connection-*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1
if(!$last -or ($last.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "missing state log"}
$last.Name
Get-Content -LiteralPath $last.FullName|Where-Object {$_ -match "^[0-9T:.Z-]+ (start|session=\d+ desktop=(True|False)|desktop=ready|dialog=[\w -]+(?: poll=\d+)?|viewer=closed|sshExit=-?\d* desktop=(True|False)|stopLine=\d+)$"}|Select-Object -Last 12
"ExitEntries="+@(Get-Content -LiteralPath $last.FullName|Where-Object {$_ -match " sshExit="}).Count
"nullExit="+@(Get-Content -LiteralPath $last.FullName|Where-Object {$_ -match " sshExit= desktop=True$"}).Count
"SSHCodeProbe"
$p=Start-Process -FilePath "$env:WINDIR\System32\OpenSSH\ssh.exe" -WindowStyle Hidden -PassThru -ArgumentList @("-V")
if(!$p.WaitForExit(5000)){throw "version timeout"}
"HasExited="+$p.HasExited+" ExitCode=["+$p.ExitCode+"]"
$q=Start-Process -FilePath "$env:WINDIR\System32\OpenSSH\ssh.exe" -WindowStyle Hidden -PassThru -ArgumentList @("-V")
$null=$q.Handle
if(!$q.WaitForExit(5000)){throw "version timeout"}
"handle HasExited="+$q.HasExited+" ExitCode=["+$q.ExitCode+"]"
```

### 실행기 분기 시험

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "80e5db0a228ac8d05caa812505e7ba611901be9c2dbbbc2ca2d0169bd78abdee" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

"PARSE_ACL_PASS"
$start=$s.IndexOf("function Write-E850State")
$end=$s.IndexOf("function Invoke-E850View")
. ([scriptblock]::Create($s.Substring($start,$end-$start)))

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

### 이전 팝업 정리와 실행기 교체

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "80e5db0a228ac8d05caa812505e7ba611901be9c2dbbbc2ca2d0169bd78abdee"){ throw "launcher"}

$ErrorActionPreference="Continue"
$d=Join-Path $env:LOCALAPPDATA E850Remote
if(!(Test-Path "$d\ssh_config")){throw "No config"}
$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "80e5db0a228ac8d05caa812505e7ba611901be9c2dbbbc2ca2d0169bd78abdee"){throw "launcher"}
$lnk=Join-Path ([Environment]::GetFolderPath("Desktop")) "E850 Linux.lnk"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if($s.TargetPath -ne "$PSHOME\powershell.exe" -or $s.Arguments -ne ("-NoProfile -NonInteractive -WindowStyle Hidden -File "+[char]34+$path+[char]34)){throw "shortcut"}
$v=@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){
if($v.Count -eq 1 -and (Get-NetTCPConnection -OwningProcess $v[0].Id -RemoteAddress 127.0.0.1 -RemotePort 15990 -State Established -ErrorAction SilentlyContinue)){"AlreadyConnected=True";exit 0}
throw "listener"}
if($v.Count -ne 1){throw "disconnected viewer missing"}
$last=Join-Path $d "connection-35f70761b754400ead6a2de4eb443f65.log"
$prior=Get-Content -LiteralPath $last
if($prior[-1] -notmatch " stopLine=146$" -or $prior[-2] -notmatch " sshExit=-1 desktop=True$"){throw "not the observed loss"}
if($v[0].MainWindowTitle -ne "TigerVNC" -or !$v[0].Responding -or (Get-NetTCPConnection -OwningProcess $v[0].Id -State Established -ErrorAction SilentlyContinue)){throw "active or unowned viewer"}
if(!$v[0].CloseMainWindow() -or !$v[0].WaitForExit(4000)){throw "viewer still open"}
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "80e5db0a228ac8d05caa812505e7ba611901be9c2dbbbc2ca2d0169bd78abdee" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){"ACTIVE_LISTENER_KEEP";exit 0}
if(@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count){"ACTIVE_VIEWER_KEEP";exit 0}
$bak=$f+".before-80e5db0a"
$tmp=$f+".next-28a80162"
if((Test-Path $bak) -or (Test-Path $tmp)){throw "check prior backup"}
$stream=[IO.File]::Open($tmp,"CreateNew","Write","None")
try{$stream.Write($raw,0,$raw.Length);$stream.Flush($true)}finally{$stream.Dispose()}
if((Get-FileHash $tmp).Hash -ne $hash){throw "temp hash"}
[IO.File]::Replace($tmp,$f,$bak,$false)
if((Get-FileHash $f).Hash -ne $hash -or (Get-FileHash $bak).Hash -ne "80e5db0a228ac8d05caa812505e7ba611901be9c2dbbbc2ca2d0169bd78abdee"){throw "final hash"}
"BACKUP_OK_LAUNCHER_OK"

Start-Process -FilePath $lnk
Start-Sleep 10
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
```

### 재연결 상태 확인

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89"){ throw "launcher"}

$w=@(Get-Process vncviewer -ErrorAction SilentlyContinue| Where-Object {$_.Path -eq "$d\vncviewer.exe"})
"Count="+$w.Count
if($w.Count -eq 1){
"AppTitleMatch="+[bool]($w[0].MainWindowTitle -match ".+ - TigerVNC$")+" Blank="+[string]::IsNullOrWhiteSpace($w[0].MainWindowTitle)+" Popup="+[bool]($w[0].MainWindowTitle -eq 'TigerVNC')
"Frame="+[bool]($w[0].MainWindowHandle -ne 0)+" Responsive="+$w[0].Responding
}
Get-NetTCPConnection -LocalPort 15990 -ErrorAction SilentlyContinue |ForEach-Object {"Tunnel="+$_.State+" Loopback="+[bool]($_.LocalAddress -eq "127.0.0.1")}
Get-NetTCPConnection -RemotePort 15990 -ErrorAction SilentlyContinue |ForEach-Object {"Viewer="+$_.State+" Loopback="+[bool]($_.RemoteAddress -eq "127.0.0.1")+" Owner="+[bool]($_.OwningProcess -in $w.Id)}
"Supervisor="+@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"|Where-Object {$_.CommandLine -match ' -File .*Open-E850.ps1"?$'}).Count
$s=[IO.File]::ReadAllText("$d\Open-E850.ps1")
$start=$s.IndexOf("function Test-E850ViewerFrame")
$end=$s.IndexOf("function Invoke-E850View")
. ([scriptblock]::Create($s.Substring($start,$end-$start)))
if($w.Count -eq 1){
"Unique="+(Test-E850ViewerFrame $w[0].Id)+" Desktop="+(Test-E850Desktop $w[0])
}
$last=Get-ChildItem -Path $d -Filter "connection-*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1
if(!$last -or ($last.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "missing state log"}
$last.Name
Get-Content -LiteralPath $last.FullName|Where-Object {$_ -match "^[0-9T:.Z-]+ (start|session=\d+ desktop=(True|False)|desktop=ready|dialog=[\w -]+(?: poll=\d+)?|viewer=(?:closed|disconnected)|sshExit=-?\d+ desktop=(True|False)|stopLine=\d+)$"}|Select-Object -Last 10
```

### 보드 측 실제 화면

```bash
python3 -I - live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = 3abda2e0940f3d1bc57a75713e95c56017d33dca7f6a35e2e88bf97c0ee03f3c\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
def shot():
 poll=cmd.split('for app in')[0]+"""for app in xfdesktop xfce4-panel; do test "$(pgrep -xu "$(id -u)" "$app"|wc -l)" = 1;done
exec python3 -I -
"""
 r=subprocess.run(ssh(poll),input=capture.encode(),capture_output=True,timeout=16)
 print('SHOT',r.returncode,len(r.stdout),len(r.stderr))
 if r.returncode==0 and r.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
  d=Path.home()/'.local/share/e850-evidence'
  with tempfile.NamedTemporaryFile(dir=d,prefix='e850-xfce-',suffix='.png',delete=False) as f:
   f.write(r.stdout);print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest(),flush=True)
 else:raise RuntimeError('desktop image absent')
if sys.argv[1]=='dry':
 print(len(cmd),len(src),len(capture));sys.exit()
base=cmd.split('for app in')[0]
r=subprocess.run(ssh(base+"""systemctl is-enabled "e850-xfce@$u.service"
systemctl is-system-running
for unit in e850-platform e850-hdmi-init e850-wifi;do systemctl is-active "$unit";done
cat /sys/class/thermal/thermal_zone*/temp
printf "modules "; wc -l </proc/modules
test ! -e /proc/device-tree/exynos_is@14440000/is_dvfs
systemctl is-active "e850-xfce@$u.service"
for p in xfdesktop xfce4-panel thunar;do pgrep -ixu "$(id -u)" "$p" |wc -l;done
"""),capture_output=True,timeout=16)
print(r.returncode,r.stdout.decode()[:90])
if r.returncode==0:shot()
PY
```

### PC에서 입력 검증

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
 w.after(11000,w.destroy)
b=t.Label(w,text='E850-96   /   Input check',fg='white',bg='#164b88',font=('DejaVu Sans',14))
b.pack(fill='both',expand=True)
b.bind('<Button-1>',yes)
w.after(34000,w.destroy)
w.after(600,lambda:print('E850_MAPPED',flush=True))
w.mainloop()
"""
compile(tk,'click','exec')
cmd='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = 3abda2e0940f3d1bc57a75713e95c56017d33dca7f6a35e2e88bf97c0ee03f3c && cd /run/e850-desktop-$(id -un) && DISPLAY=:90 XAUTHORITY=$PWD/Xauthority HOME=$PWD timeout 40 python3 -I -c \x27import base64;exec(base64.b64decode("'+base64.b64encode(tk.encode()).decode()+'"))\x27'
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
 for($i=0;$i -lt 50;$i++){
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
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,timeout=30)
 print('PS',r.returncode,r.stdout.decode('ascii',errors='ignore').strip(),b'test pattern absent' in r.stderr, b'client area' in r.stderr)
out,err=p.communicate(timeout=44)
print('ssh',p.returncode,'mapped',first==b'E850_MAPPED','click',b'E850_CLICK_OK' in out,'display_error',b'display' in err,'stderr',len(err))
```

## 일반 부팅 적용 준비

복귀 구성에서 정책 4 통계 문제가 남으므로 실측한 동일 조합을 기본 경로에 적용한다. 기존 저장 환경과 원본 .next-itmon을 그대로 유지한다. 20개 원본과 20개 통합본은 같은 ext4 안에서 renameat2(RENAME_EXCHANGE) 한 번으로 교환한다. 성공 시 /boot/e850-r3-tmu-trial은 통합본, /boot/e850-opp-test는 직전 ITMON, /boot/e850-r3-tmu-trial.next-itmon은 최초 원본이다. 반대 방향이거나 세 경로 중 하나라도 예상과 다르면 교환 금지다. 불완전할 때 기존 명령을 다시 실행하지 않는다. 전원 단절 내성은 검증하지 않았다.

### 현재 복귀 부팅 확인

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='3abda2e0940f3d1bc57a75713e95c56017d33dca7f6a35e2e88bf97c0ee03f3c'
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
extra.append(r"""for p in /usr/local/libexec/e850-wlan-boot.py /usr/local/libexec/e850-wlan-boot.py.before-progress-f471352925d2;do echo WFILE=$(stat -c %s "$p"):$(sha256sum "$p"|cut -d" " -f1);done;journalctl -b -u e850-wifi --no-pager -o cat|grep -E '^WLAN_(DRIVER_READY|KMSG_SUMMARY|MMC_|BOOT_STOP|KMSG_EARLY_MMC)'|sed -E 's/[^a-zA-Z0-9=_.:-]/_/g;s/^/WLOG=/'|cut -c1-119;echo WW=$(journalctl -b -k --no-pager -o cat|grep -c 'Unexpected interrupt latency');echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); echo IERR=$(journalctl -b -k --no-pager -o cat|grep -Eic 'I/O error|EXT4-fs (error|warning)|JBD2:.*(error|abort)')""")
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
labels=r'(?:WFILE|WLOG|WW|IERR|DIRECT|CHECK|EVID|EMUL|NETWORK_EVENT|FAILS|KSTATE|ONCE|KBOUND|DRIVER|DISK|NDEFER|UP|ORIGIN|NEW|DATA|SYMBOL|BUS|OV|LINK8|READY|GOOD|OPS|WRITES|UNIT|ENDLOG|RESULT|TIME|OLD|HASH|SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels,optional_index=3)
res=m['parse'](preflight,rc,stdout,count)
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-status-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],[s for s in res['details'] if s.startswith(('TIME=','FAILED=','WFILE=','WLOG=','WW=','IERR=','KSTATE=','LIVE=','TEMP=','EXT4=','SERVICE=','UNBOUND=','LAST=','LOGHASH=','TAINT=','HDMIPASS=','NEW=','ORIGIN=','WARN=','NDEFER=','EVENT=','BOUND=','LOGSIZE=','GUI=','BOOTRO=','GOOD=','OPS='))])
PY
```

### 실제 3개 폴더 사본과 모의 입력

```python
from pathlib import Path as P
import tempfile,runpy,os,hashlib,shutil,contextlib
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
need=m['need']
code=m['PAIR_STAGE'].split('def pair_write(mon):')[0]+m['PAIR_ACTIVATE']
assert code.count('exchange(fd,')==1
# Map only ownership, device and free space in the temporary host fixture.
code=code.replace("(0,0,mode)","(os.getuid(),os.getgid(),mode)").replace("(0,0,1,0o644)","(os.getuid(),os.getgid(),1,0o644)").replace('parent.stat().st_uid==0','parent.stat().st_uid==os.getuid()').replace("dev=P('/').stat().st_dev","dev=parent.stat().st_dev")
exec(code)
class Watch:
 def drain(self):pass
def idle_for_reboot():
 if case=='busy':raise RuntimeError
def state():pass
def read(p):
 if p.endswith('force_ro'):return '1'
 if p.endswith('errors_count'):return '0'
 return '0 0 0:0 / / rw'
def temps():return dict(G3D=39000,LITTLE0=43000,LITTLE1=41000)
def ident(p):return [131072,ENV_SHA]
STAGE=P('/tmp')
ENV_SHA='test'
def make(d,count,tag,mode):
 d.mkdir(mode=mode)
 (d/'core').mkdir(mode=mode)
 out={}
 for i in range(count):
  k=('core/' if i%2 else '')+str(i)
  b=(tag+str(i)).encode()
  (d/k).write_bytes(b);(d/k).chmod(0o644)
  out[k]=hashlib.sha256(b).hexdigest()
 return out
with tempfile.TemporaryDirectory() as tmp:
 root=P(tmp)
 ACTIVE,PEER,CAM,BACK=[root/k for k in ['active','peer','cam','archive']]
 orig=P('/tmp/e850-itmon-pair-7bnqyoow')
 for d,src in [(ACTIVE,orig/'candidate'),(PEER,m['OPP_ROOT']),(BACK,orig/'current')]:
  shutil.copytree(src,d)
  for p in [d,*d.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)
 CAMHASH=make(CAM,6,'c',0o700)
 ORIG=m['itmon_pair_files'](ACTIVE,'candidate')
 DEST=m['itmon_pair_files'](PEER,'opp')
 bak=m['itmon_pair_files'](BACK,'current')
 case='busy'
 try:pair_activate(Watch())
 except RuntimeError:pass
 else:raise AssertionError
 assert m['itmon_pair_files'](ACTIVE,'candidate')==ORIG
 case='ok'
 pair_activate(Watch())
 try:pair_activate(Watch())
 except RuntimeError:pass
 else:raise AssertionError
 assert m['itmon_pair_files'](ACTIVE,'opp')==DEST
 assert m['itmon_pair_files'](PEER,'candidate')==ORIG
 assert m['itmon_pair_files'](BACK,'current')==bak
 print('THREE_PROFILE_PASS + BUSY AND REPEAT REJECTED')
```

### WSL 복구 경로 재생과 적용 전 검토

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import sys,runpy,inspect,re
ns=runpy.run_path(sys.argv[1])
f,ctx=ns['context']()
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
root=Path('/tmp/e850-itmon-pair-7bnqyoow')
folders={k:ns['itmon_pair_files'](root/k,k) for k in ('candidate','current')}
assert {k for k in folders['current'] if folders['current'][k]!=folders['candidate'][k]}=={'ov5647.dtb','trial-initramfs.cpio.gz','boot-identity.json','trial-boot-plan.json'}
def reject(call):
 try:call()
 except (RuntimeError,ValueError):return
 raise AssertionError('accepted mismatch')
for k in folders:
 reject(lambda:ns['itmon_pair_files'](root/k,'current' if k=='candidate' else 'candidate'))
p=Path.home()/'.local/share/e850-evidence/e850-itmon-boot-26b625d472/session.log'
raw=ns['checked'](p,'ac69f646847a424914c99af006d9b72b96c1a90a49d30e2105f0e2a51a63ed63',97216).decode(errors='replace').replace('\r','')
text=raw[raw.index('[HOST] U-Boot: ext4load'):raw.index('[HOST] ITMON_RAM_CRC_AND_FDT_PASS')]
entries=[s.split('\n',1) for s in text.split('[HOST] U-Boot: ')[1:]]
assert len(entries)>40
print(integration.configure_extended_args.__code__.co_names)
class Mock:
 read_env_value=staticmethod(a.read_env_value)
 check_crc=staticmethod(a.check_crc)
 verify_header=staticmethod(a.verify_header)
 note=staticmethod(lambda *args:None)
 def __init__(self,role,bad):
  self.role=role;self.index=0;self.bad=bad
 def command(self,fd,cmd,*args,**kwargs):
  i=self.index;self.index+=1
  old,resp=entries[i]
  if self.role and i in (2,3,4,5):
   j=int(i>=4)
   addr=(0x8c000000,0x8c300000)[j]
   n=(161412,2764600)[j]
   if i%2:
    assert cmd=='crc32 %x %x'%(addr,n)
    crc={'prior-opp':('b94ad730','ca7e75b9'),'candidate':('b94ad730','ca7e75b9'),'current':('2f08224f','1eb20199')}[self.role][j]
    if i==self.bad:crc='65522f5b' if not j else '00000000'
    return 'CRC32 for %x ... %x ==> %s\n'%(addr,addr+n-1,crc)
   assert cmd=='ext4load mmc 0:18 %x /boot/e850-opp-test/%s'%(addr,('ov5647.dtb','trial-initramfs.cpio.gz')[j])
   return '%d bytes read in 10 ms\n'%(n-(i==self.bad))
  if cmd!=old:
   m1=re.search(r'setenv (r[0-9a-f]{4})0 ',cmd) if i==6 else None
   if m1:self.token=m1.group(1)
   if hasattr(self,'token'):
    old=old.replace('r08da',self.token);resp=resp.replace('r08da',self.token)
  if cmd!=old:raise ValueError('command mismatch '+str(i)+' '+cmd[:16])
  return resp.split('[HOST]')[0] if i!=self.bad else ''
def run(role,bad=None):
 obj=Mock(role,bad)
 cmd=ns['i2c_loaded'](obj,None,resume,integration,plan,new,itmon=role is None,pair=role)
 assert obj.index==len(entries) and cmd=='booti 0x80000000 0x8c300000:'+('0x2a2f38' if role else '0x2a38cf')+' 0x8c000000'

for role in ['prior-opp']:
 run(role)
 for bad in (0,1,2,3,4,5,len(entries)-2,len(entries)-1):
  reject(lambda:run(role,bad))
reject(lambda:ns['i2c_loaded'](None,None,resume,integration,plan,new,itmon=True,pair='current'))
print('PAIR_HOST_PASS',len(entries),'PRIOR OPP REPLAY / 8 LOAD NEGATIVES + 3 MIXED')

sys.argv=['controller','--review-opp-default']
ns['main']()
PY
```

## 일반 부팅으로 적용

c92b93b에서 실행했다. WSL Ubuntu 관리 환경의 한 번만 사용한 이력이다. 기존 시험과 복귀 증거, 이 보드의 3개 폴더가 필요한 재개 도구다. 새 보드에 사용하는 설치 명령으로 인용하지 않는다.

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --install-opp-default
```

- e850-itmon-boot-77cf874798. ITMON_EXCHANGED와 ITMON_DIRECTORIES_VERIFIED, 이전·이후 ITMON_OBSERVED 1 1 1 1 확인. /boot/e850-r3-tmu-trial은 이제 ACME 보정과 카메라 표 및 ITMON을 포함한다. /boot/e850-opp-test에는 직전 ITMON, /boot/e850-r3-tmu-trial.next-itmon에는 ITMON 이전 원본이 있다. 각 20개 입력이다. 이름만 보고 이전 시험을 다시 시작하면 안 된다.
- restored-boot.json 484 B 24880ed17f56d17e7af15bf7600e6f181561849069ed9a5b2799831435c9341c. restored-service.zip 41335 B 35d580bd9b59433ab8ac3a379e996cbd4f4941084dc2204e2cb590e96a84efd0. ZIP CRC 무결성 확인. e850-platform-startup.kmsg 161134 B c94502740913a64acde5e721701c43574ffbf927ab29ff8de44aab354ac9edfc. seq1087에서 domain0 부팅 QoS, 1088에서 dm_scaler 정책 참조 실패, 1089에서 policy4 초기화 시작. 해당 부팅 순서를 별도 조사한다.
- Windows의 동일한 connection-3850f801… 세션에서 02:10:05.146 KST 터널 종료, 02:10:07.427 단절 창 정리, 02:11:15.959 session=2 desktop=True. 70.813초 후 전용 뷰어 1개, 창 응답과 소유권, 로컬 루프백 터널과 데스크톱 확인. 원격 입력은 직전 실측을 재사용했다. 실제 DC 단독 시동은 보류한다.
- OPP_DEFAULT_BOOT_AND_ENV_PASS. after-boot1-env.bin 131072 B 01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e. session.log 9af40dd675edda5384680ac6592b79c39199a2250c64d200dfd0ac542c9f3a90. 저장 환경의 두 슬롯 유지.

### 보드 적용 후 WSL Ubuntu 읽기 전용 점검 입력

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='8be0ebf3c287e9850d0ad96d616b9c3d1fb11084256be1490ed820d68fcf6288'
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
extra.append(r"""for p in /usr/local/libexec/e850-wlan-boot.py /usr/local/libexec/e850-wlan-boot.py.before-progress-f471352925d2;do echo WFILE=$(stat -c %s "$p"):$(sha256sum "$p"|cut -d" " -f1);done;journalctl -b -u e850-wifi --no-pager -o cat|grep -E '^WLAN_(DRIVER_READY|KMSG_SUMMARY|MMC_|BOOT_STOP|KMSG_EARLY_MMC)'|sed -E 's/[^a-zA-Z0-9=_.:-]/_/g;s/^/WLOG=/'|cut -c1-119;echo WW=$(journalctl -b -k --no-pager -o cat|grep -c 'Unexpected interrupt latency');echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); echo IERR=$(journalctl -b -k --no-pager -o cat|grep -Eic 'I/O error|EXT4-fs (error|warning)|JBD2:.*(error|abort)')""")
extra.extend(["set -eu; for f in /boot/e850-r3-tmu-trial/core/exynos_acme.ko /boot/e850-r3-tmu-trial/ov5647.dtb /boot/e850-opp-test/ov5647.dtb /boot/e850-r3-tmu-trial.next-itmon/ov5647.dtb /opt/e850-ov-dvfs-test/fimc-is.ko;do if test -f \"$f\";then echo OBS=$f:$(sha256sum \"$f\"|cut -d\" \" -f1);else echo OBS=absent:$f;fi;done;for q in 0 4;do p=/sys/devices/system/cpu/cpufreq/policy$q;echo OBS=policy$q:$(cat $p/scaling_driver):$(cat $p/scaling_governor):$(cat $p/stats/total_trans):$(wc -l <$p/stats/time_in_state);done","set -eu; echo OBS=module:$(modinfo -n fimc_is 2>/dev/null || echo none); for d in /lib/firmware /vendor/firmware /system/vendor/firmware /data/vendor/camera /vendor/etc/camera /system/etc/firmware /mnt/vendor/firmware;do if test -d \"$d\";then echo OBS=dir:$d;find \"$d/\" -xdev \\( -iname '*ov5647*.bin' -o -iname is_lib.bin -o -iname is_rta.bin -o -iname 'setfile*.bin' \\) -type f -exec sha256sum {} +|awk '{print \"OBS=\"$2\":\"$1}';else echo OBS=absent:$d;fi;done;if test -r /sys/module/firmware_class/parameters/path; then echo OBS=custom:$(wc -c </sys/module/firmware_class/parameters/path);fi;echo OBS=sensor:$(tr -d '\\000' </proc/device-tree/is_sensor_ov5647@36/setfile_name)","set -eu; cd /proc/device-tree/exynos_is@14440000/is_dvfs/table0; python3 -I -c 'import hashlib,pathlib;t={p.name:p.read_bytes() for p in pathlib.Path(\".\").iterdir() if p.name!=\"name\"};print(\"OBS=table\",len(t),hashlib.sha256(b\"\".join(k.encode()+bytes(1)+t[k] for k in sorted(t))).hexdigest(),sep=\":\")';echo OBS=system:$(systemctl is-system-running);for p in xfce4-panel xfdesktop Xtigervnc;do echo OBS=$p:$(pgrep -ixc \"$p\");done;echo OBS=acme_errors:$(journalctl -b -k -o cat --no-pager|grep -c 'failed get cpufreq policy')"])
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
labels=r'(?:OBS|WFILE|WLOG|WW|IERR|DIRECT|CHECK|EVID|EMUL|NETWORK_EVENT|FAILS|KSTATE|ONCE|KBOUND|DRIVER|DISK|NDEFER|UP|ORIGIN|NEW|DATA|SYMBOL|BUS|OV|LINK8|READY|GOOD|OPS|WRITES|UNIT|ENDLOG|RESULT|TIME|OLD|HASH|SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels,optional_index=3)
res=m['parse'](preflight,rc,stdout,count)
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-status-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],[s for s in res['details'] if s.startswith(('OBS=','TIME=','FAILED=','WFILE=','WLOG=','WW=','IERR=','KSTATE=','LIVE=','TEMP=','EXT4=','SERVICE=','UNBOUND=','LAST=','LOGHASH=','TAINT=','HDMIPASS=','NEW=','ORIGIN=','WARN=','NDEFER=','EVENT=','BOUND=','LOGSIZE=','GUI=','BOOTRO=','GOOD=','OPS='))])
PY
```

### WSL Ubuntu 표 해시 산출

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,runpy
tree=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')['parse_fdt'](Path('/tmp/e850-opp-dvfs-gfz3teqo/candidate/ov5647.dtb').read_bytes())[2]
t=tree['/exynos_is@14440000/is_dvfs/table0']
print(len(t),hashlib.sha256(b''.join(k.encode()+b'\0'+t[k] for k in sorted(t))).hexdigest())
for k,v in tree.items():
 if 'setfile_name' in v:print(k,v['setfile_name'])
PY
```

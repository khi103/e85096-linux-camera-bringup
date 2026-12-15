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

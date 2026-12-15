# 재포장 ITMON 일회 부팅과 원격 접속

WSL Ubuntu에서 512a677의 기본 경로와 별도 후보를 대조했다. 같은 PID의 창이 여러 개 있을 수 있어 제목 없는 창을 선택한 경우에도 실제 800×600 클라이언트와 제목, PID, 루프백 연결을 확인한다. 아래 PowerShell의 __B64__는 [실행기](../../tools/desktop/Open-E850.ps1)의 해당 체크포인트 원본 바이트를 Base64로 바꾼 문자열이다. 실제 결과는 실험 기록에서 구별한다.

### WSL Ubuntu 일회 부팅

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --approved-pair-trial
```

### Windows 제목 관찰

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "b8fa35f78557aaefcc1d09306b7b37811a7ae02f424f3dceeeb79697c2818f1f"){ throw "launcher"}
$watch=[Diagnostics.Stopwatch]::StartNew()
$prev=""
$seen=$false
$lost=$false
$stable=0
$f=Join-Path $d ("e850-session-"+(Get-Date -Format "yyyyMMdd-HHmmss")+".txt")
$log=[IO.StreamWriter]::new([IO.File]::Open($f,"CreateNew","Write","Read"))
try{
while($watch.Elapsed.TotalSeconds -lt 235){
 $w=@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"})
 $l=@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue)
 $ready=$w.Count -eq 1 -and $l.Count -eq 1 -and $l[0].LocalAddress -eq "127.0.0.1" -and $w[0].MainWindowTitle -match ".+ - TigerVNC$" -and
    @(Get-NetTCPConnection -OwningProcess $w[0].Id -RemoteAddress 127.0.0.1 -RemotePort 15990 -State Established -ErrorAction SilentlyContinue).Count -eq 1
 $label="viewer="+$w.Count+" listener="+$l.Count+" ready="+$ready
 if($label -ne $prev){$line="t="+[int]$watch.Elapsed.TotalSeconds+" "+$label;$line;$log.WriteLine($line);$log.Flush();$prev=$label}
 if($ready){$seen=$true;if($lost){$stable++}}else{$stable=0;if($seen){$lost=$true}}
 if($stable -ge 3){break}
 Start-Sleep -Seconds 2
}
}finally{$log.Dispose()}
"Tracking="+$seen+" Lost="+$lost+" Returned="+($stable -ge 3)
[IO.Path]::GetFileName($f)
(Get-FileHash $f).Hash
```

### 연결 교차 확인

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "b8fa35f78557aaefcc1d09306b7b37811a7ae02f424f3dceeeb79697c2818f1f"){ throw "launcher"}

$w=@(Get-Process vncviewer -ErrorAction SilentlyContinue| Where-Object {$_.Path -eq "$d\vncviewer.exe"})
"Count="+$w.Count
if($w.Count -eq 1){
"AppTitleMatch="+[bool]($w[0].MainWindowTitle -match ".+ - TigerVNC$")+" Blank="+[string]::IsNullOrWhiteSpace($w[0].MainWindowTitle)+" Popup="+[bool]($w[0].MainWindowTitle -eq 'TigerVNC')
"Frame="+[bool]($w[0].MainWindowHandle -ne 0)+" Responsive="+$w[0].Responding
}
Get-NetTCPConnection -LocalPort 15990 -ErrorAction SilentlyContinue |ForEach-Object {"Tunnel="+$_.State+" Loopback="+[bool]($_.LocalAddress -eq "127.0.0.1")}
Get-NetTCPConnection -RemotePort 15990 -ErrorAction SilentlyContinue |ForEach-Object {"Viewer="+$_.State+" Loopback="+[bool]($_.RemoteAddress -eq "127.0.0.1")+" Owner="+[bool]($_.OwningProcess -in $w.Id)}
"Supervisor="+@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"|Where-Object {$_.CommandLine -match ' -File .*Open-E850.ps1"?$'}).Count
```

### 연결 관찰

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "b8fa35f78557aaefcc1d09306b7b37811a7ae02f424f3dceeeb79697c2818f1f"){ throw "launcher"}
$watch=[Diagnostics.Stopwatch]::StartNew()
$prev=""
$seen=$false
$lost=$false
$stable=0
$f=Join-Path $d ("e850-session-"+(Get-Date -Format "yyyyMMdd-HHmmss")+".txt")
$log=[IO.StreamWriter]::new([IO.File]::Open($f,"CreateNew","Write","Read"))
try{
while($watch.Elapsed.TotalSeconds -lt 280){
 $w=@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"})
 $l=@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue)
 $ready=$w.Count -eq 1 -and $l.Count -eq 1 -and $l[0].LocalAddress -eq "127.0.0.1" -and $w[0].MainWindowHandle -ne 0 -and $w[0].Responding -and
    @(Get-NetTCPConnection -OwningProcess $w[0].Id -RemoteAddress 127.0.0.1 -RemotePort 15990 -State Established -ErrorAction SilentlyContinue).Count -eq 1
 $label="viewer="+$w.Count+" listener="+$l.Count+" ready="+$ready
 if($label -ne $prev){$line="t="+[int]$watch.Elapsed.TotalSeconds+" "+$label;$line;$log.WriteLine($line);$log.Flush();$prev=$label}
 if($ready){$seen=$true;if($lost){$stable++}}else{$stable=0;if($seen){$lost=$true}}
 if($stable -ge 3){break}
 Start-Sleep -Seconds 2
}
}finally{$log.Dispose()}
"Tracking="+$seen+" Lost="+$lost+" Returned="+($stable -ge 3)
[IO.Path]::GetFileName($f)
(Get-FileHash $f).Hash
```

### 모의 시험

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "149dbea85dd0ef23678c70d79e4c3982c258e02f20c48f459c621322419073f4"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "b8fa35f78557aaefcc1d09306b7b37811a7ae02f424f3dceeeb79697c2818f1f" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

"PARSE_ACL_PASS"
$start=$s.IndexOf("function Test-E850TransportLoss")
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
foreach($case in "secondary","late","orderly","never","other"){
 $script:closed=0;$script:ticks=0;$viewer="own";$established=$false;$listener=$false;$socket=$false
 $tunnel=[pscustomobject]@{HasExited=$false;ExitCode=255;ExitTime=[datetime]"2026-12-01"}
 if($case -eq "orderly"){$tunnel.ExitCode=0}
 if($case -eq "other"){$tunnel.ExitCode=1}
 $window=[pscustomobject]@{Path="own";MainWindowTitle="loading";Id=1;HasExited=$false}
 $window|Add-Member ScriptMethod WaitForExit {param($ms)
   if($ms -eq 4000){return $true}
   if($ms -eq 1000){
    $script:ticks++
    if($script:ticks -eq 2 -and $case -notin "never","secondary"){$this.MainWindowTitle="Test - TigerVNC"}
    if($script:ticks -eq 3){$this.MainWindowTitle="TigerVNC";$tunnel.HasExited=$true}
    if($script:ticks -gt 4){throw "loop"}
   }
   return $false
 }
 $window|Add-Member ScriptMethod Refresh {}
 $window|Add-Member ScriptMethod CloseMainWindow {$script:closed++;return $true}
 function Get-NetTCPConnection {if($window.MainWindowTitle -eq "Test - TigerVNC" -or ($case -eq "secondary" -and $script:ticks -eq 2)){return 1}}
 try{$out=& $mock}catch{if($_.Exception.Message -notmatch "viewer"){throw};$out="STOP"}
 if($case -in 'secondary','late','orderly'){if($out -ne $true -or $script:closed -ne 1){throw "bad $case"}}
 elseif($out -ne 'STOP' -or $script:closed){throw "unsafe $case"}
}
"MOCK_PASS_20"
```

### 기존 연결 보호 및 교체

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
$ErrorActionPreference="Continue"
$reply=& $t ping --timeout=4s --c=3 --until-direct=false $hname[0] 2>&1
"PING_RC="+$LASTEXITCODE
if($LASTEXITCODE -ne 0){exit 4}
foreach($line in $reply){if($line -match " in ([0-9.ms]+)$"){"Delay="+$Matches[1]+" Relay="+[bool]($line -match "DERP")}elseif($line -match "no reply|timed out|timeout"){"TIMEOUT"}else{"OTHER"}}

$ErrorActionPreference="Continue"
$d=Join-Path $env:LOCALAPPDATA E850Remote
if(!(Test-Path "$d\ssh_config")){throw "No config"}
$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}

$state=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850 "systemctl show e850-hdmi-init.service e850-debug-kinfo.service -p ActiveState -p Result -p ExecMainStatus; test -d /proc/device-tree/acpm_mfd_bus@11A50000/aud3004x@07/but_zones && test ! -e /proc/device-tree/acpm_mfd_bus@11A50000/but_zones && echo E850_NEW_PATH"
$state | Where-Object {$_ -match "^(E850_NEW_PATH|ActiveState=[a-z]+|Result=[a-z-]+|ExecMainStatus=[0-9]+)$"}
"Launcher="+(Get-FileHash "$d\Open-E850.ps1").Hash
"Listeners="+@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue).Count
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "b8fa35f78557aaefcc1d09306b7b37811a7ae02f424f3dceeeb79697c2818f1f"){throw "launcher"}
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
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "149dbea85dd0ef23678c70d79e4c3982c258e02f20c48f459c621322419073f4"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "b8fa35f78557aaefcc1d09306b7b37811a7ae02f424f3dceeeb79697c2818f1f" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){"ACTIVE_LISTENER_KEEP";exit 0}
if(@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count){"ACTIVE_VIEWER_KEEP";exit 0}
$bak=$f+".before-b8fa35f7"
$tmp=$f+".next-149dbea8"
if((Test-Path $bak) -or (Test-Path $tmp)){throw "check prior backup"}
$stream=[IO.File]::Open($tmp,"CreateNew","Write","None")
try{$stream.Write($raw,0,$raw.Length);$stream.Flush($true)}finally{$stream.Dispose()}
if((Get-FileHash $tmp).Hash -ne $hash){throw "temp hash"}
[IO.File]::Replace($tmp,$f,$bak,$false)
if((Get-FileHash $f).Hash -ne $hash -or (Get-FileHash $bak).Hash -ne "b8fa35f78557aaefcc1d09306b7b37811a7ae02f424f3dceeeb79697c2818f1f"){throw "final hash"}
"BACKUP_OK_LAUNCHER_OK"

Start-Process -FilePath $lnk
Start-Sleep 10
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
```

## 동일 부팅에서 후속 검사만 재개

### Windows 실제 창 선택

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "149dbea85dd0ef23678c70d79e4c3982c258e02f20c48f459c621322419073f4"){ throw "launcher"}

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
if($w.Count -ne 1){throw "viewer count"}
"Unique="+(Test-E850ViewerFrame $w[0].Id)+" Desktop="+(Test-E850Desktop $w[0])
```

### WSL Ubuntu 동일 부팅 후속 경로 모의 시험

```python
from pathlib import Path as P
import runpy,hashlib,os,time
from unittest.mock import patch
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
need=m['need']
exec(m['PAIR_STAGE'])
assert m['THERMAL_WAIT'] in m['ITMON_POST']
exec("def check_handoff():"+m['ITMON_POST'].split("def check_handoff():")[1].split("\ncheck_handoff()")[0])

clock=[0]
def read(path):
 if path.endswith('errors_count'):return err
 return '0 0 0:0 / / rw'
def state():pass
class Watch:
 def drain(self):pass
 def close(self):closed.append(1)
Monitor=Watch
STAGE=P('/tmp')
ENV_SHA='a'
def ident(p):return [131072,ENV_SHA]
def temps():
 v=next(seq)
 return {'G3D':39000,'LITTLE0':v,'LITTLE1':42000}
def tick(delay):clock[0]+=delay
with patch.object(time,'monotonic',lambda:clock[0]),patch.object(time,'sleep',tick):
 for inputs,err,ok in [([45000,44000],'0',True),([38000],'0',True),([45000]*62,'0',False),([55000],'0',False),([10000],'0',False),([4000],'0',False),([38000],'1',False)]:
  seq=iter(inputs)
  try:pair_guard(Watch())
  except RuntimeError:assert not ok
  else:assert ok
  seq=iter(inputs);closed=[]
  try:check_handoff()
  except RuntimeError:assert not ok
  else:assert ok
  assert closed==[1]
print('THERMAL_BOTH_PASS 14')
```

### WSL Ubuntu 보존 자료 확인과 실행

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --review-pair-post
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --resume-pair-post
```

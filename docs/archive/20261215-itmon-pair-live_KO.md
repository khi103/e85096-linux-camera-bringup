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

## R102 실제 조합 검사와 같은 부팅 상태 확인

### 후속 검사 최종 소스의 감시 구간 재생

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
import sys,runpy,builtins,time,os,hashlib
from pathlib import Path
from unittest.mock import patch
m=runpy.run_path(sys.argv[1])
entry=m['main']
sys.argv=['test','--review-pair-post']
cap=[]
def capture(src,name,mode,*args,**kwargs):
 if name=='restored final guard':cap.append(src)
 return original(src,name,mode,*args,**kwargs)
original=builtins.compile
with patch.object(builtins,'compile',capture):assert entry()==0
s,=cap
assert s.count('AFTER=True\n')==1
tail=s[s.index('mon=Monitor()\ntry:mon.drain();wait_thermal'):s.index('backup();print(\'DEFAULT_GUARD_PASS')]
print('TAIL',tail.strip().replace('\n',' '))
need=m['need']
exec(s[s.index('def wait_thermal('):s.index("node=P('/proc/device-tree/ITMON@0')")])
def state():pass
def read(path):return err
def temps():return dict(G3D=39000,LITTLE0=next(seq),LITTLE1=41000)
class Monitor:
 def __init__(self):
  if events:raise FileExistsError
  events.append('opened')
 def drain(self):
  if fault:raise RuntimeError
 def close(self):events.append('closed')
def tick(delay):clock[0]+=delay
with patch.object(time,'monotonic',lambda:clock[0]),patch.object(time,'sleep',tick):
 for vals,err,fault,ok in [([43000],'0',0,1),([45000,44000],'0',0,1),([45000]*62,'0',0,0),([55000],'0',0,0),([10000],'0',0,0),([43000],'1',0,0),([43000],'0',1,0)]:
  seq=iter(vals);events=[];clock=[0]
  try:exec(tail)
  except RuntimeError:assert not ok
  else:assert ok
  assert events==['opened','closed']
print('SHARED_MONITOR_PASS 7')
PY
```

### 동일 부팅 및 변경된 의존성 확인

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='fc730fb81dabb6266b45441e814f5c0a03c69e32b5f9a13fab96f234e5f166c8'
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

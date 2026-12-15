# Windows 뷰어 자동 복귀 수정

Windows PowerShell 5.1.26100.10248. 기존 세션은 경로가 일치하는 뷰어·리스너·연결 각 1개였다. 실제 소켓 소유와 제목 접미사를 확인했다. 사용자 종료와 통신 종료를 모두 정상 종료로 처리하는 분기가 있었다. 종전 사라진 창의 구체적인 종료 순서까지 확인된 것은 아니다.

[실행기](../../tools/desktop/Open-E850.ps1)에서 연결을 확인한 전용 창이 종료됐을 때 SSH가 먼저 255로 끝났고 리스너가 사라진 경우만 자동 복귀한다. 창 종료가 먼저거나 동시인 경우, 인증 전 오류, 다른 리스너가 있는 경우에는 다시 열지 않는다. 연결 종료 대화상자가 남은 경우에도 실제 연결 이력과 소켓·경로·제목을 확인한다. 종전 DHCP 116.669초 관측에 따라 VPN 대기 시간은 150초로 두고 총 세션은 3회로 유지한다. 전용 창의 실제 입력과 재접속은 별도 검증한다.

아래 __B64__는 해당 버전의 실행기 원본 바이트를 Base64로 인코딩한 값이다. 모의시험은 Windows의 실제 세션에 입력하지 않는다.

### 기존 상태

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
"Launcher="+(Get-FileHash "$d\Open-E850.ps1").Hash
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"Listeners="+@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue).Count
"Connected="+@(Get-NetTCPConnection -RemotePort 15990 -RemoteAddress 127.0.0.1 -State Established -ErrorAction SilentlyContinue).Count
"PortEntries="+@(Get-Content "$d\ssh_config" | Where-Object {$_ -match "^\s*Port\s+\d+\s*$"}).Count
"PowerShell="+$PSVersionTable.PSVersion.ToString()
```

### 세션 구분

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$window=@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if ($window.Count -ne 1){ throw "window count" }
$window=$window[0]
"TitleValid="+($window.MainWindowTitle -match ".+ - TigerVNC$")
"TitleSuffix="+($window.MainWindowTitle -match ".+TigerVNC.+")
"TitleExact="+($window.MainWindowTitle -eq "TigerVNC")
"TitleSet="+($window.MainWindowTitle.Length -gt 0)
"SessionOwned="+(@(Get-NetTCPConnection -OwningProcess $window.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count -eq 1)
"VPNPort="+(@(Get-Content "$d\ssh_config" | Where-Object {$_ -match "^\s*Port\s+2222\s*$"}).Count -eq 1)
```

### 모의 분기

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "df8fc17333e61f9c405c98f59c46b2231d8ea30f769012a840b8ac05edf3c066"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "ea76cd1a434dbfdd9dea81b8326fde85945bfe217b7adb8f1854ffe52671f448" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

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
```

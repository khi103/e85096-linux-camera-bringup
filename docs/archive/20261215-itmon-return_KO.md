# ITMON 복귀와 WLAN 기동 중 저장소 확인

WSL Ubuntu 관리 환경에서 c9c1e6a의 `wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --approved-itmon-return`으로 새 시험을 반복하지 않고 복귀했다. [실기기 시험](20261215-itmon-live_KO.md)의 비공개 폴더 아래 e850-itmon-return-f08c318fd6에 정상 부팅 자료가 있다. 시험 시 1 1 1 1, 복귀 시 0 0 0 0과 양쪽 128 KiB 환경 바이트 일치가 확인됐다. 정적 표의 영구 적용은 하지 않았다.

## Wi-Fi

[기존 기동 코드](../../tools/functional-acceptance/wlan-boot/e850-wlan-boot.py)에 verified-wlbt-apm-progress.patch, verified-storage-history.patch 적용 후 [이번 변경](../../tools/functional-acceptance/wlan-boot/verified-storage-progress.patch)을 적용한다. 입력 a3776cea…4b04는 학생 보드에서 확인한 기동 프로그램이다. 현재 부팅의 Linux 서비스에서 무선 모듈을 재적재하거나 네트워크를 재시작하지 않는다.

- 5.10 dw_mmc.c의 dw_mci_cto_timer가 대기 중인 인터럽트를 보고 경고하는 경로다. 명령 오류와 완료 양쪽 가능성이 있다. 원인 자체가 해소됐다고 판단하지 않는다.
- WLBT 활성화 중 정확한 장치·레코드 형식의 최초 1회만 확인 대상으로 보류한다. ip link 명령 성공, PHY·규제·온도·로그 연속성, 루트 마운트와 ext4 무결성, 실행 파일 첫 4096 B의 캐시 우회 읽기와 원문 일치, mmcblk0 읽기 완료 카운터 증가를 요구한다. 실제 오류나 증거 부족, 지연 반복은 중단한다. 배포 시 /usr/bin/dd의 iflag=direct 지원이 필요하다.
- 설치 후 다음 자연 부팅에서 보드 Linux 셸 `journalctl -b -u e850-wifi --no-pager`로 WLAN_DRIVER_READY, 해당 경고 발생 시 WLAN_MMC_PENDING 및 WLAN_MMC_READBACK_OK의 일치, 이후 EAP·연결·DHCP와 실제 원격 입력을 확인한다. 이력 자료에 의존하는 아래 교체 코드는 신규 실습 환경용 설치기가 아니다.

## 실행 기록

PowerShell의 __B64__는 728e32c의 Open-E850.ps1 바이트다. 기존 PC 실행기 백업을 유지했다. 실제 보드의 Wi-Fi와 SSH가 준비된 뒤 전용 뷰어에만 시험 창을 열어 입력했다. 실제 단절 후 자동 복귀는 별도 실증이 필요하다. COM12 코드 인자는 비공개 복귀 boot ID의 SHA256과 dry 또는 live다. CPIO와 펌웨어·인증 자료 및 원본 화면은 공개하지 않는다. 모의시험의 seq1942 본문은 관측값을 사용하고 헤더 시간과 장치 부가 필드는 합성했다.

### PC 설치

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

if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){"ACTIVE_LISTENER_KEEP";exit 0}
if(@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count){"ACTIVE_VIEWER_KEEP";exit 0}
$bak=$f+".before-ea76cd1a"
$tmp=$f+".next-df8fc173"
if((Test-Path $bak) -or (Test-Path $tmp)){throw "check prior backup"}
$stream=[IO.File]::Open($tmp,"CreateNew","Write","None")
try{$stream.Write($raw,0,$raw.Length);$stream.Flush($true)}finally{$stream.Dispose()}
if((Get-FileHash $tmp).Hash -ne $hash){throw "temp hash"}
[IO.File]::Replace($tmp,$f,$bak,$false)
if((Get-FileHash $f).Hash -ne $hash -or (Get-FileHash $bak).Hash -ne "ea76cd1a434dbfdd9dea81b8326fde85945bfe217b7adb8f1854ffe52671f448"){throw "final hash"}
"BACKUP_OK_LAUNCHER_OK"
```

### VPN과 바로가기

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
if((Get-FileHash $path).Hash -ne "df8fc17333e61f9c405c98f59c46b2231d8ea30f769012a840b8ac05edf3c066"){throw "launcher"}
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
Start-Process -FilePath $lnk
Start-Sleep 10
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
```

### 입력과 후속 화면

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
cmd='cd /run/e850-desktop-$(id -un) && DISPLAY=:90 XAUTHORITY=$PWD/Xauthority HOME=$PWD timeout 40 python3 -I -c \x27import base64;exec(base64.b64decode("'+base64.b64encode(tk.encode()).decode()+'"))\x27'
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

### COM12 및 읽기 검사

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
extra.append(r"""python3 -I -c 'import subprocess,os,pathlib,hashlib; p=pathlib.Path("/usr/local/libexec/e850-wlan-boot.py");assert hashlib.sha256(p.read_bytes()).hexdigest()=="a3776ceab86cf3edc89e1c596de7f086020eeb437269b48f2844c8800bbc4b04"; assert p.is_file() and p.resolve()==p and p.stat().st_dev==os.stat("/").st_dev; a=int(open("/sys/block/mmcblk0/stat").read().split()[0]); r=subprocess.run(["/usr/bin/dd","if="+str(p),"iflag=direct","bs=4096","count=1","status=none"],capture_output=True,timeout=3); b=int(open("/sys/block/mmcblk0/stat").read().split()[0]);print("DIRECT="+str(int(not r.returncode and not r.stderr and r.stdout==p.read_bytes()[:4096] and b>a)))';echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count)""")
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
labels=r'(?:DIRECT|CHECK|EVID|EMUL|NETWORK_EVENT|FAILS|KSTATE|ONCE|KBOUND|DRIVER|DISK|NDEFER|UP|ORIGIN|NEW|DATA|SYMBOL|BUS|OV|LINK8|READY|GOOD|OPS|WRITES|UNIT|ENDLOG|RESULT|TIME|OLD|HASH|SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels,optional_index=3)
res=m['parse'](preflight,rc,stdout,count)
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-status-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],[s for s in res['details'] if s.startswith(('TIME=','FAILED=','DIRECT=','KSTATE=','LIVE=','TEMP=','EXT4=','SERVICE=','UNBOUND=','LAST=','LOGHASH=','TAINT=','HDMIPASS=','NEW=','ORIGIN=','WARN=','NDEFER='))])
```

### 패치 대조 및 경계 모의시험

```python
import runpy,hashlib,tempfile,subprocess,types,os,re
from pathlib import Path
from unittest.mock import patch
a=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')['tmu_worker']()
path=Path('tools/functional-acceptance/wlan-boot/verified-storage-progress.patch')
with tempfile.TemporaryDirectory() as loc:
 p=Path(loc)/'e850-wlan-boot.py';p.write_bytes(a)
 subprocess.run(['patch','--batch','--fuzz=0',str(p)],input=path.read_bytes(),check=True)
 b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14'
def load(src):
 ns={'__name__':'test','__file__':'/usr/local/libexec/e850-wlan-boot.py'}
 exec(compile(src,'test','exec'),ns)
 return ns
old=load(a)
new=load(b)
event=b'4,1942,30555000,-;'+new['LATENCY']+b'\n SUBSYSTEM=platform\n DEVICE=+platform:12100000.dwmmc0\n'
def check(ns,logs,allow,active=True):
 m=ns['KernelMonitor'].__new__(ns['KernelMonitor'])
 m.last=1941;m.fd=0;m.wlbt_starting=active;m.history=None;m.review_count=m.wlbt_progress=0;m.live_latency=None
 try:
  with patch.object(os,'read',side_effect=logs+[BlockingIOError()]):m.drain()
 except RuntimeError:
  assert not allow
 else:
  assert allow and m.live_latency==1942
check(old,[event],False)
check(new,[event],True)
check(new,[event.split(b'\n')[0]+b'\n'],True)
check(new,[event],False,False)
for extra in [b'Buffer I/O error',b'EXT4-fs error',b'JBD2: journal abort',b'mmc0: timeout',b'WARNING: CPU:',b'firmware panic',new['LATENCY']]:
 check(new,[event,b'4,1943,30565000,-;'+extra+b'\n'],False)
for bad in (event.replace(b'1942',b'1943'),event.replace(b'4,1942',b'3,1942'),event.replace(b'latency',b'latency extra'),event.replace(b'12100000',b'12200000')):check(new,[bad],False)
class F:
 def __init__(self,name):self.name=name
 def resolve(self,strict):return self
 def is_file(self):return True
 def stat(self):return types.SimpleNamespace(st_dev=2,st_uid=0,st_mode=0o755)
 def open(self,*a):
  import io
  return io.BytesIO(b)
import unittest.mock as mock
for test in ('ok','root','readback','counter','io','short','stderr'):
 ns=load(b);ns['Path']=F
 ns['root_healthy']=lambda:test!='root'
 ns['read']=mock.Mock(side_effect=['30','30' if test=='counter' else '31'])
 r=types.SimpleNamespace(returncode=int(test=='io'),stderr=b'x' if test=='stderr' else b'',stdout=b'X'*4096 if test=='readback' else b[:4095 if test=='short' else 4096])
 with patch.object(subprocess,'run',return_value=r):
  try:ns['verify_storage_progress']()
  except RuntimeError:assert test!='ok'
  else:assert test=='ok'
print('MOCK 22 OK')
with tempfile.TemporaryDirectory() as loc:
 p=Path(loc)/'live';p.write_bytes(b)
 q=subprocess.run(['/usr/bin/dd','if='+str(p),'iflag=direct','bs=4096','count=1','status=none'],capture_output=True,timeout=3)
 assert not q.returncode and not q.stderr and q.stdout==b[:4096]
print('WSL direct read OK')
```

### WSL 기동 프로그램 교체 본문

```python
import runpy,hashlib,json,re,tempfile,subprocess,secrets,sys,os
from pathlib import Path
os.umask(0o077)
d=Path.home()/'.local/share/e850-evidence'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(f,h):
 b=(d/f).read_bytes()
 assert sha(b)==h
 return json.loads(b)
obs=get('e850-tmu-status-8849f628ce84.json','aa3787bfea758bb407097fd2555c23281be0145321d3275f121fda59de38b381')
assert {'LIVE=77:77','FAILED=0','DIRECT=1','EXT4=0','LAST=1827','SERVICE=e850-wifi:active:success'}<=set(obs['details'])
previous=get('e850-tmu-readiness-a5ae5125b8a9.json','5889abab2fd7dac8d7911f9f9ff2c376c228d01e6fa599164833e3243a094572')
assert 'LINE=1942:dwmmc_exynos_12100000.dwmmc0:_Unexpected_interrupt_latency' in previous['details']
boot=obs['boot_sha256']
assert previous['boot_sha256']!=boot and re.fullmatch('[a-f0-9]{64}',boot)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-boot-fault.py')
helper,preflight,port=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')['load']()
old=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')['tmu_worker']()
delta=Path('tools/functional-acceptance/wlan-boot/verified-storage-progress.patch').read_bytes()
assert sha(old)=='a3776ceab86cf3edc89e1c596de7f086020eeb437269b48f2844c8800bbc4b04' and sha(delta)=='1ab3fbf2d98dfa9baf473b468e9b5408644be25a1475eb1cc0a166a00be00a3e'
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder)/'worker.py';p.write_bytes(old)
 subprocess.run(['patch','--batch','--fuzz=0','--silent',str(p)],input=delta,check=True)
 updated=p.read_bytes()
assert sha(updated)=='374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14'
compile(updated,'worker','exec')
s=m['REPAIR_TARGET']
def once(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
once("=='failed','WLAN unit state'","=='active','WLAN unit state'")
once('before-apm-','before-progress-')
once(" m,begin=current_kernel(ns)", """ need(ns['root_healthy']() and out('systemctl','is-system-running')=='running','health')
 need(digest(Path('/run/e850-platform-startup.kmsg').read_bytes())=='57c9db2ad9aab12524e0bb2d89c5ecd060393251fd3c4a6515f76f15425c7377','startup changed')
 need(os.statvfs(p.parent).f_bavail*os.statvfs(p.parent).f_frsize>128*1024*1024,'storage space')
 m,begin=current_kernel(ns,1827)""")
once(" m.close()\n iface=", " m.drain()\n iface=")
once(" replace_worker(p,old,candidate,token)", """ need(state=='UP' and link.startswith('Connected to '),'WLAN connection changed')
 need(out('systemctl','is-active','wpa_supplicant@wlan0.service')=='active','supplicant')
 ns['temperature']()
 m.drain()
 need(ns['root_healthy']() and all(int(out('cat',str(z)))<=44000 for z in Path('/sys/class/thermal').glob('thermal_zone*/temp')),'pre-write conditions')
 replace_worker(p,old,candidate,token)
 m.drain()
 m.close()
 need(ns['root_healthy']() and digest(p.read_bytes())==NEW and digest(p.with_name(p.name+'.before-progress-'+token).read_bytes())==OLD,'storage after update')""")
assert 'systemctl reboot' not in s and 'insmod' not in s
g=m['repair_plan'].__globals__
g.update(ORIGINAL_SHA=sha(old),CORRECTED_SHA=sha(updated),REPAIR_TARGET=s)
token=secrets.token_hex(6)
lines,marks=m['repair_plan'](boot,token,updated)
for line in lines:subprocess.run(['bash','-n','-c',line],check=True)
print('PLAN',len(lines),max(map(len,lines)),sha(s.encode()))
if sys.argv[1:] == ['dry']:sys.exit()
assert sys.argv[1:]==['apply']
rc,out,count=m['invoke'](helper,preflight,port,lines,marks,m['REPAIR_FIELDS'],token)
result=preflight.parse(rc,out,count)
result['repair']=[row for row in out.decode('ascii',errors='replace').splitlines() if re.fullmatch(m['REPAIR_FIELDS'],row)]
result.update(restart='NOT_RUN',before=sha(old),candidate=sha(updated))
dest=d/('e850-wlan-worker-'+token+'.json')
with dest.open('x') as f:json.dump(result,f,sort_keys=True)
print(dest.name,sha(dest.read_bytes()),rc,result['steps'],result['repair'])
assert rc==0 and result['repair'].count('WLAN_REPAIR=UPDATED')==1 and result['steps']==[(i,0) for i in range(count)]
```

### 교체 모의시험 추가 부분

```python
ns={'__name__':'mock'}
exec(compile(s,'repair','exec'),ns)
from unittest.mock import patch
for fail in [False,True]:
 with tempfile.TemporaryDirectory() as folder:
  p=Path(folder)/'worker.py';p.write_bytes(old)
  if fail:
   with patch.dict(ns,{'sync_directory':lambda d:(_ for _ in ()).throw(OSError())}):
    try:ns['replace_worker'](p,old,updated,token)
    except OSError:pass
    else:raise RuntimeError('failure skipped')
   assert p.read_bytes()==old
  else:
   ns['replace_worker'](p,old,updated,token)
   assert p.read_bytes()==updated and p.with_name(p.name+'.before-progress-'+token).read_bytes()==old
print('atomic backup and failure mock ok')
```

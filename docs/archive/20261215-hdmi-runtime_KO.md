# 9887937 HDMI와 원격 조작 실측 원문

2026-12-15 KST. [수정 근거와 준비 시험](20261215-hdmi-temperature_KO.md) 및 [실측 해시](../EXPERIMENT_LOG.md)를 함께 본다. 신규 보드 설치 명령에 포함하지 않는다. 아래 코드에서 COM12 관찰은 WSL Ubuntu의 python3 -I - 에 비공개 부팅 ID의 SHA-256과 dry 또는 live를 전달했다. 실제 원본 회수는 기존 보드에서만 WSL root 계정으로 수행했다. Windows 전용 뷰어 입력 확인은 WSL의 python3 -I - live에서 사용자 권한으로 수행했다. 전용 연결 관찰은 Windows PowerShell 5.1을 사용했다. 원본 주소와 자격증명을 출력하지 않는다.

## 재부팅 결과와 검증 범위

전용 서비스는 부팅 33.303초에 시작해 43.807초에 종료했다. 36.989초에 45°C가 관측되어 준비 횟수가 0으로 돌아갔다. 이후 연속 5회, 최종 42.233초에 G3D 40°C, LITTLE0 44°C, LITTLE1 42°C로 확인했다. 이때까지 LT8912B 전송은 없었다. 123회 전송과 115회 쓰기가 모두 성공했다. 5회 직후의 최종 표본만 이탈하는 경우는 호스트 모의 시험에서 관찰했다. 이번 부팅의 HPD는 전후 모두 false였다. 이 결과를 실물 모니터나 카메라 출력의 증거로 사용하지 않는다.

## 다음 문제의 경계

WSL의 r3-regdb-6eyv3jp4 빌드에서 debug_kinfo.o는 LLVM 비트코드다. readelf는 ELF만 해석하며 llvm-dis 표준출력 방식은 복수 모듈에 실패했다. 동일 툴체인 clang-r450784e의 llvm-dis를 임시 디렉터리로 출력해 3872비트 및 memset 484 B를 확인했다. 삼성 모듈의 ELF DWARF에서는 72 B다. 두 장치가 예약 영역을 공유한다. 삼성 공급자가 후반부에 기록하고 rmem->priv를 설정하면 내장 Google 드라이버가 지연된 probe에서 앞부분에 기록한다. 두 영역이 겹치지 않는다는 사실과 실기기 적재 성공을 구별한다. 승인 전에는 모듈 적재와 메모리 접근을 하지 않는다. SIG는 당시 관찰 코드에서 modules_disabled 값이다.

### 804915f 중단 원인 추가 확인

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
lines,marks=m['commands'](helper,port,token)
lines,marks=lines[:1],marks[:1]
extra=[r"""r=$(systemd-inhibit --list --no-legend --no-pager 2>/dev/null); echo INHIBITRC=$?;echo LENGTH=${#r}; echo CURRENT=$(systemctl is-system-running); echo HDMI=$(stat -c%s /opt/e850-hdmi-init/startup.py); echo ACTIVE=$(who|awk '$2!~/ttyGS|ttyACM/{n++}END{print n+0}'); echo GUIAPP=$(ps -eo comm= |grep -Ec '^(mousepad|nano|vi|vim|emacs|gedit|code|firefox|chromium|libreoffice|make|apt|dpkg|rsync|scp|sftp-server)$'); echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo JOBS=$(systemctl list-jobs --no-legend --no-pager|wc -l); echo EARLIEST=$(python3 -I -c 'import os; f=os.open("/dev/kmsg",os.O_RDONLY|os.O_NONBLOCK);os.lseek(f,0,0);print(os.read(f,65536).split(b",")[1].decode())')"""]
extra.append(r"""for f in /run/e850-hdmi-init.log /run/e850-hdmi-init/kernel.kmsg;do echo FILE=$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);done;sed -E 's/[^a-zA-Z0-9.=-]/_/g;s/^/LOG=/' /run/e850-hdmi-init.log|cut -c1-127|tail -10; for z in /sys/class/thermal/thermal_zone*;do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode");done;echo EMUL=$(cat /sys/block/mmcblk0boot1/force_ro)""")
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels)
res=preflight.parse(rc,stdout,count)
got=re.findall(rb'(?m)^ID=([0-9a-f-]{36})\s*$',stdout)
assert len(got)==1
res={'steps':res['steps'],'boot_sha256':hashlib.sha256(got[0]).hexdigest(),'status':'COLLECTED' if rc==0 and stdout.count(b'PHASE=COMPLETE')==1 else 'INCOMPLETE'}
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-readiness-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],res['details'])
```

### 9887937 서비스·모드·환경 확인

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
labels=r'(?:CHECK|EVID|EMUL|READY|GOOD|OPS|WRITES|UNIT|ENDLOG|RESULT|TIME|OLD|HASH|SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels,optional_index=3)
res=m['parse'](preflight,rc,stdout,count)
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-status-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],res.get('observations'),res['details'])
```

### 원본 보존과 전송 1–123 대조

```python
import runpy,os,contextlib,hashlib,json,re,io,zipfile
from pathlib import Path
os.umask(0o077)
t=runpy.run_path("tools/boot-stabilization/e850-ov-functional-trial.py")
private=Path.home()/'.local/share/e850-evidence'
d=private/'e850-tmu-boot-14584e0733'
boot=json.loads(t['checked'](d/'restored-boot.json','9f93811859a53ae29a542e5e35260c5483570b6ef7490d920cceb286609db434',484))['boot']
with zipfile.ZipFile(io.BytesIO(t['checked'](d/'restored-service.zip','6629c28387c1fd13152a2593f4189782b946d9ae2dcfe85f70ed2057f0559fbc',65536))) as z:
 assert z.testzip() is None
 core=z.read('e850-platform-startup.kmsg')
f,ctx=t['context']()
z,promote,ins,x,mf,new,env=ctx
base,r20,probe,resume,ctl,e,rr,m,kit,dummy,a,b,default,saved,expected,deploy,required=x
out=private/('e850-hdmi-evidence-'+os.urandom(5).hex())
out.mkdir(mode=0o700);print(out.name,flush=True)
e.CHUNK=4096
with (out/'log').open('xb') as log,contextlib.redirect_stdout(logfile:=io.StringIO()):
 a.LOG=log
 a.host_guard()
 assert f.native(m,a,dummy,expected)==boot
 q=lambda c,t=45:m.query(a,c,t)
 files={'/run/e850-hdmi-init.log':'cb80bc73e5ff1911118d427595d881b91fd16a447fda78179d09ddb130215f7a','/run/e850-hdmi-init/result.json':'fde022fc85edb2953c29ada76002804b4a37fe9154b485628d41df87949c21b8','/run/e850-hdmi-init/kernel.kmsg':None}
 for path,h in files.items():
  c='test -f '+path+' && test ! -L '+path+' && echo EVIDENCE $(stat -c %s '+path+') $(sha256sum '+path+'|cut -d" " -f1)'
  (size,digest),=re.findall(r'(?m)^EVIDENCE (\d+) ([0-9a-f]{64})\s*$',q(c))
  if h:
   assert h==digest and int(size)<=26000
   blob=promote.read_file(e,q,path,out/Path(path).name,int(size),h)
  else:
   assert int(size)==182916 and len(core)==146666
   pos=len(core)
   blob=core
   for i in range(pos,int(size),e.CHUNK):
    n=min(e.CHUNK,int(size)-i)
    blob+=e.chunk(q(e.cmd(e.GET,path,i,n),90),i,n)
   assert t['sha'](blob)==digest=='3837c550e64473a5bda4d4539b63a251f661b2e5a36c084d0d9a6600b365f2b4'
   with (out/'kernel.kmsg').open('xb') as p:p.write(blob)
s=(out/'e850-hdmi-init.log').read_text()
rows=re.findall(r'(?m)^BRIDGE_IO (\d+) (read|write) .*? RC (\d+)',s)
assert [int(x[0]) for x in rows]==list(range(1,124)) and all(x[2]=='0' for x in rows)
assert sum(x[1]=='write' for x in rows)==115 and s.count('AUTONOMOUS_HDMI_INIT_PASS')==1
b=json.loads((out/'result.json').read_text())
assert b['boot']==boot
bridge=b['bridge']
assert bridge['reference_sha256']=='01ce150263b80b6b4f4dfb66ddf32b5c7f1f37e3a39e3b86cb0337577acbecd7'
assert [bridge[k] for k in ('writes','transactions','sync_bits','hdmi_mode_bit','chip_id','volatile_programming')]==[115,123,3,1,[18,178],'PASS']
print('HPD',bridge['hpd_before'],bridge['hpd_after'],'temps',b['temperatures'])
print('ops',len(rows),'writes',sum(x[1]=='write' for x in rows),'last',s.splitlines()[-1])
extra=(out/'kernel.kmsg').read_bytes()[len(core):]
print('activity',[(key,len(re.findall(key.encode(),extra,re.I))) for key in ['scsc','wlbt','thermal','tmu','I/O error','panic','BUG:','WARNING: CPU:']])
for p in sorted(out.iterdir()):print(p.name,p.stat().st_size,t['sha'](p.read_bytes()))
```

### Windows PowerShell 전용 연결 확인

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
foreach($line in $reply){if($line -match " in ([0-9.ms]+)$"){"Delay="+$Matches[1]+" Relay="+[bool]($line -match "DERP")}elseif($line -match "no reply|timed out|timeout"){"TIMEOUT"}else{"OTHER"}}

$ErrorActionPreference="Continue"
$d=Join-Path $env:LOCALAPPDATA E850Remote
if(!(Test-Path "$d\ssh_config")){throw "No config"}
$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}

"Launcher="+(Get-FileHash "$d\Open-E850.ps1").Hash
"Listeners="+@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue).Count
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "ea76cd1a434dbfdd9dea81b8326fde85945bfe217b7adb8f1854ffe52671f448"){throw "launcher"}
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

### WSL Ubuntu에서 전용 뷰어 클릭 확인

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

### WSL Ubuntu 비공개 DT 산출물 보존

```python
from pathlib import Path
import hashlib,os
os.umask(0o077)
src=Path('/tmp/e850-ov-merge-5_zcf4z3')
d=Path.home()/'.local/share/e850-evidence'/src.name
d.mkdir(mode=0o700)
for p in sorted([*src.glob('*.dtb'),Path('/tmp/e850-erd-s7n275t0/OV/new.dtbo')]):
 assert p.is_file() and p.resolve()==p
 data=p.read_bytes()
 with (d/p.name).open('xb') as f:f.write(data)
 assert data==(d/p.name).read_bytes()
 print(p.name,len(data),hashlib.sha256(data).hexdigest())
```

### WSL Ubuntu 예약 영역 두 구조체의 크기

```bash
set -eu
root="$HOME/soc-project/linux510-out-base/r3-regdb-6eyv3jp4"
cd "$root"
temp=$(mktemp -d /tmp/e850-kinfo-ir-XXXXXXXX)
"$HOME/soc-project/toolchains/clang-r450784e/bin/llvm-dis" build/drivers/staging/android/debug_kinfo.o -o "$temp/debug.ll"
grep -hE 'DICompositeType.*name: "kernel_all_info"|llvm.memset.*i64 484' "$temp"/* |head -4
readelf --debug-dump=info build/drivers/soc/samsung/debug/debug-snapshot-debug-kinfo.ko |grep -A2 ': vendor_kernel_all_info$'
sha256sum build/drivers/staging/android/debug_kinfo.o build/drivers/soc/samsung/debug/debug-snapshot-debug-kinfo.ko
ls -l "$temp"
```

### COM12 공급자와 예약 영역 읽기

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
lines,marks=m['commands'](helper,port,token)
lines,marks=lines[:1],marks[:1]
extra=[r"""for a in dss-debug-kinfo debug-kinfo;do x=/proc/device-tree/$a;echo LINK=$a:$(od -An -tx1 "$x/memory-region"|tr -d ' \n'):$(tr -d '\0' <"$x/compatible");done; for d in /proc/device-tree/reserved-memory/debug_kinfo_reserved@*;do echo RANGE=$(od -An -tx1 "$d/reg"|tr -d ' \n'):$(od -An -tx1 "$d/phandle"|tr -d ' \n'):$(test -e "$d/no-map" && echo Y || echo N);done; echo PSIZE=$(getconf PAGESIZE);echo SIG=$(cat /proc/sys/kernel/modules_disabled);echo TAINT=$(cat /proc/sys/kernel/tainted)""",r"""f=$(modinfo -n debug_snapshot_debug_kinfo);if test -f "$f";then echo MODULE=$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);fi;for n in dss-debug-kinfo debug-kinfo;do d=/sys/bus/platform/devices/$n; echo BIND=$n:$(test -L "$d/driver" && echo Y || echo N);done; printf "MEM=";grep -ic 'fcfff000-fcffffff : reserved' /proc/iomem; echo THERM=$(cat /sys/kernel/debug/exynos-thermal/emul_call);echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:LINK|RANGE|PSIZE|SIG|MODULE|BIND|MEM|THERM|INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.,:=/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels)
res=preflight.parse(rc,stdout,count)
got=re.findall(rb'(?m)^ID=([0-9a-f-]{36})\s*$',stdout)
assert len(got)==1
res={'steps':res['steps'],'boot_sha256':hashlib.sha256(got[0]).hexdigest(),'status':'COLLECTED' if rc==0 and stdout.count(b'PHASE=COMPLETE')==1 else 'INCOMPLETE'}
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-readiness-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],res['details'])
```

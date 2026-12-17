# OV5647 독립 DC 기동과 유선 PC 자동 접속 시험

2026-12-17 KST, 90fd2f0 이후 실험 이력이다. 사용자가 현장에 복귀해 ISP 적용보다 먼저 UART와 USB 없이 DC에서 기동하는 시험을 요청했다. Windows 기존 로그인과 유선 Tailscale 연결을 유지한다. ISP와 DVS는 이번 시험에 넣지 않는다.

- 최초 조회에서 COM12, FTDI 1-12, WSL ttyUSB0을 확인했다. 일반 샌드박스에서 포트가 보이지 않아 실제 WSL로 확인했다. sudo 캐시는 없으며 기존 Windows WSL 실행기를 사용한다. 보드 31208d08… 가동 52454초, 0-7, TMU G3D 40·LITTLE0 43·LITTLE1 41°C enabled, p24 오류 0, 여유 271675392 B, 유휴 카메라·코어 suspended, systemd running 및 실패 0. Windows 자동 프로그램 1개, 터널에 연결된 뷰어 1개 응답, 시작 바로가기와 5bbf2897… 일치, VPN Running. 현재 프로세스는 이전에 기동한 버전이므로 다음 대기를 확인한다.
- [기존 초기 검사 후보](20261216-ov-reserve_KO.md)의 b6609ba6…를 선택했다. 온도 3곳을 동일 기준으로 확인하고 기존 USB PHY와 ISP를 그대로 보존한다. 41a7ed22…와 구분한다. 세 경로를 각각 확인한다. 일회 시험은 별도 경로만 RAM에 읽고 저장 환경을 수정하지 않는다.

### Windows·WSL 포트 상태

WSL Ubuntu · SHA256 `dd05c82260a5ae8af9e013c35a3f221cd51291c475fbcf53fc9f6a4df4e36949`

```bash
ls -l /dev/ttyUSB*; powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"; [System.IO.Ports.SerialPort]::GetPortNames(); Get-PnpDevice -PresentOnly | Where-Object {$_.InstanceId -like "USB\VID_0403&PID_6001*" -or $_.FriendlyName -like "*(COM12)*"} | Select-Object Status,Class,FriendlyName; Get-Service Tailscale | Select-Object Status; Get-Process vncviewer,tvnviewer -ErrorAction SilentlyContinue |Select-Object ProcessName,Responding; usbipd list |Select-String "0403:6001|USB Serial Device|COM12"|ForEach-Object {$_.Line}'
```

### 일반 계정 SSH와 현재 자동 접속

WSL Ubuntu · SHA256 `6319d3d180fb0ad9755220ee6071f62dd2db483fcb58145c2f0cc851b1306ce9`

```bash
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
code=r'''from pathlib import Path as P
import os,hashlib,subprocess as sp,shutil
v=lambda x:P(x).read_text().strip()
print('boot', hashlib.sha256(v('/proc/sys/kernel/random/boot_id').encode()).hexdigest()[:12], 'up',int(float(v('/proc/uptime').split()[0])), 'cpu',v('/sys/devices/system/cpu/online'), 'taint',v('/proc/sys/kernel/tainted'))
print('zones',[(v(t/'type'),v(t/'mode'),v(t/'temp')) for t in P('/sys/class/thermal').glob('thermal_zone*')])
print('p24',v('/sys/fs/ext4/mmcblk0p24/errors_count'),'free',shutil.disk_usage('/boot').free)
print('storage',[(a.name,a.exists()) for a in P('/boot').glob('e850-*') if a.is_dir()])
print('preview',P('/run/e850-camera/preview.sock').is_socket(),P('/run/e850-camera/latest').exists())
print('session types',sp.check_output(['loginctl','list-sessions','--no-legend'],text=True).count(chr(10)))
print('devices',[(d.name,v(d/'power/runtime_status')) for d in [P('/sys/bus/platform/devices/14410000.is_sensor1'),P('/sys/bus/platform/devices/14430000.exynos_is')]])
print('active',sp.run(['systemctl','is-system-running'],capture_output=True,text=True).stdout.strip())
print('processes',[(n,len(z)) for n in ('apt','dpkg','scp','rsync','sftp-server','gcc','sshd','bash','vim','nano','sudo','dd','systemd-inhibit') if (z:=list(filter(lambda s:n==s,sp.check_output(['ps','-eo','comm='],text=True).splitlines())))])
print('failed',sp.check_output(['systemctl','--failed','--no-legend','--no-pager','--plain'],text=True).count(chr(10)))
'''
print(ssh('python3 -I -',code.encode()).decode())
PY
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$ws=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
foreach($w in $ws){
 $p=Get-CimInstance Win32_Process -Filter ("ProcessId="+$w.Id)
 $parent=Get-CimInstance Win32_Process -Filter ("ProcessId="+$p.ParentProcessId)
 $auto=($parent.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect")
 $manual=($parent.CommandLine -match "Open-E850\.ps1")
 $links=@(Get-NetTCPConnection -OwningProcess $w.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
 "VNC auto=$auto manual=$manual connected=$links responsive="+$w.Responding
}
$d=Join-Path $env:LOCALAPPDATA E850Remote
$autoPath=Join-Path $d "Open-E850-Auto.ps1"
$startup=Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"
if(!(Test-Path $startup)){throw "Missing shortcut"}
$lnk=(New-Object -ComObject WScript.Shell).CreateShortcut($startup)
"Match="+($lnk.TargetPath -eq (Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe") -and $lnk.Arguments -ceq ("-NoLogo -NoProfile -NonInteractive -File "+[char]34+$autoPath+[char]34+" -AutoConnect"))
"SHA="+(Get-FileHash $autoPath).Hash
"VPN="+(Get-Service Tailscale).Status
$k="HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder"
if(Test-Path $k){
 $v=(Get-Item $k).GetValue("E850 Remote.lnk")
 if($null -eq $v){"Override=absent"}else{"OverrideByte="+[int]$v[0]}
}else{"OverrideKey=absent"}
"PowerShell="+$PSVersionTable.PSVersion.Major
"Policy="+(Get-ExecutionPolicy)
"AutoPrograms="+@(Get-CimInstance Win32_Process -Filter ("Name="+[char]39+"powershell.exe"+[char]39)|Where-Object{$_.CommandLine -match "(?i)-File\s+`"[^`"]+\\Open-E850-Auto\.ps1`"\s+-AutoConnect\s*$"}).Count
'

ls -l /dev/ttyUSB0; id -Gn |tr ' ' '\n'|grep -x dialout; test -e /sys/class/tty/ttyUSB0 && readlink -f /sys/class/tty/ttyUSB0; sudo -n true && echo WSL_ADMIN_READY
```

### 기존 정상 전환 코드의 check 분기

WSL Ubuntu · SHA256 `18fd06f9188177e8a2cbc3ee7f259ae96031a2724d696d616d7359cf606ae594`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
import ast,hashlib,subprocess as sp,runpy,json,re,sys,os,zipfile,base64,gzip
sha=lambda b:hashlib.sha256(b).hexdigest()
def archived(doc,title,h):
 t=P('docs/archive/20261216-'+doc+'_KO.md').read_text().split('### '+title+'\n')[1]
 b=t.split(chr(96)*3+'bash\n',1)[1].split('\n'+chr(96)*3+'\n',1)[0]+'\n'
 assert sha(b.encode())==h
 return b
off=archived('early-ov','실행하지 않는 종료 경로 컴파일과 과거 수신 기록 대조','eedfcfc82b48b8386a5c11af7a980c05e85107d5d5279eea70d3215bc8ac33c7')
c={}
exec(off.split("<<'DRY'\n")[1].split("source=P('tools/boot-stabilization/e850-cold-platform")[0],c)
pr=c['pr'];once=c['once']
assert sha(pr.encode())=='b92009f2d8b1cd245f64518e66e0039a9fe46d3d238a06370339b0ce29a718c8'
dir=P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e'
t=(dir/'target.json').read_bytes()
assert sha(t)=='63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9'
thermal=json.loads(t)
assert len(thermal)==20 and all(sha((dir/'candidate'/k).read_bytes())==v for k,v in thermal.items())
assert {k for k in thermal if thermal[k]!=c['ctx']['dest'][k]}=={'core/core.sh','trial-initramfs.cpio.gz','boot-identity.json','trial-boot-plan.json'}
pr=once(pr,"sys.argv[1]=='onsite-off' and sys.argv[2]","sys.argv[1] in ('check','early') and sys.argv[2]")
pr=pr.replace("sys.argv[1]=='onsite-off' else","sys.argv[1] in ('check','early') else")
pr=once(pr," need(sys.argv[1]=='onsite-off','not normal')",f""" pair_inventory(P('/boot/e850-early-b6609ba6'),{thermal!r},0o755,dev)
 guard()
 idle()
 drain()
 if sys.argv[1]=='check':
  print('EARLY_GUARDS_OK',mon.last,mon.peak,flush=True)
  return
 need(sys.argv[1]=='early','not early')""")
pr=once(pr,"s.run(['systemctl','poweroff']","s.run(['systemctl','reboot']")
pr=once(pr,'ORDERLY_POWEROFF_REQUEST','EARLY_REBOOT_REQUEST')
assert "poweroff" not in pr and pr.count("'reboot'")==1
compile(pr,'trial','exec')
print('GUARD',sha(pr.encode()),flush=True)

code=pr
assert sha(code.encode())=='94a5332ae4217bd1a2990657be89aa0659a35d0d1dff343d403471b40d11fd04'
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
stage='/run/e850-predc-'+token
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --unit=e850-predc-{token} --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply check 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
print('CHECK_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
extra.append(f'for i in $(seq 1 65);do systemctl is-active --quiet e850-predc-{token} || break; sleep .25;done; tail -n 10 {stage}/log|sed -E "s/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/" ;echo OBS=END:$(systemctl show -p Result --value e850-predc-{token} || true)')
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['wifi_parser_status']=res.pop('status',None)
res['transport_only']=rc==0 and res['steps']==[(i,0) for i in range(count)]
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY

```

### 시작 기록과 커널 순환 버퍼 경계

WSL Ubuntu · SHA256 `5e9d7e63fc36a17b458daadc559f0ddbd52e5b548156a50ee085818bec567e57`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","python3 -I -c 'import os,re,pathlib as p;d=p.Path(\"/run/e850-platform-startup.kmsg\").read_bytes();f=os.open(\"/dev/kmsg\",os.O_RDONLY|os.O_NONBLOCK);r=os.read(f,65536);print(\"OBS=SEQ:\",re.findall(rb\"(?m)^\\d+,(\\d+),\",d)[-1].decode(),r.split(b\",\")[1].decode(),r in d,sep=\":\")'|tr ' ' _","echo OBS=LOG:$(journalctl -b -k --no-pager -o cat |wc -l);echo OBS=files:$(ls -1 /run/e850*km* | sed 's,^.*/,,'|xargs|tr ' ' .);echo OBS=monitor:$(systemctl show e850-camera@e850 -p MainPID -p NRestarts -p ActiveState | xargs|tr ' ' .);echo OBS=raw:$(ls /run/e850-*/|grep -E \"kmsg|\\.log$\"|head -15|xargs|tr ' ' .)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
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

### 저널 시간과 원본 순번 비교

WSL Ubuntu · SHA256 `0eb314592701d7d7a8eb05603c6af19bb71d07ca49b324490a2bfafcf47102d5`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","python3 -I -c 'import pathlib as p,re;print(\"OBS=RAW:\"+\":\".join(str((a.name,a.stat().st_size,*[i.decode() for i in (r[0],r[-1])])).replace(\" \",\"\") for a in p.Path(\"/run\").glob(\"e850-*/*.kmsg\") if (r:=re.findall(rb\"(?m)^\\d+,(\\d+),\",a.read_bytes()))))' |tr -cd '[:alnum:]._:=,\\n-'","journalctl -b -k -o json --no-pager | python3 -I -c 'import sys,json,collections;d=list(map(json.loads,sys.stdin));print(\"OBS=COUNT:\"+str(len(d))+\":FAC:\"+str(collections.Counter(i.get(\"SYSLOG_FACILITY\") for i in d)))' |tr -cd '[:alnum:]._:=,\\n-'","python3 -I -c 'import sys,json,os,pathlib as p,subprocess as s;f=os.open(\"/dev/kmsg\",os.O_RDONLY|os.O_NONBLOCK);a=os.read(f,65536).split(b\",\",3);d=[json.loads(i) for i in s.check_output([\"journalctl\",\"-b\",\"-k\",\"-o\",\"json\",\"--no-pager\"]).splitlines()];t=[int(i.get(\"_SOURCE_MONOTONIC_TIMESTAMP\",0)) for i in d];print(\"OBS=J:\"+str((a[1],a[2],sum(j<int(a[2]) for j in t),t.count(int(a[2])),t.count(0),t[0],t[-1])))' |tr -cd '[:alnum:]._:=,\\n-'","echo OBS=CAM:$(systemctl show e850-camera@e850 -p MainPID -p NRestarts -p ActiveState -p ActiveEnterTimestampMonotonic -p Restart|xargs|tr ' ' .);echo OBS=LOST:$(journalctl -b --no-pager -o cat -u systemd-journald.service |grep -Eic 'missed|drop|lost|suppressed')"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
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

### 양쪽 원본 대조와 유실·중복·오류 모의 시험

WSL Ubuntu · SHA256 `2d22fd6b5065db854caa93226456c417e1047fc21eb2442b38baee2001fffdb5`

```bash
python3 -I - <<'PY'
import re
def need(v,r):
 if not v:raise RuntimeError(r)
def bridge(prefix,records,j,boot,screen):
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',prefix)[1:]
 need(len(a)==1994 and b''.join(a)==prefix and len(records)>=64,'history bounds')
 n=int(records[0].split(b',')[1])
 need(len(a)<n<65536 and n+64<=len(j),'range')
 def text(i):
  r=j[i]
  need(r['_BOOT_ID']==boot and r['_TRANSPORT']=='kernel','journal boot')
  b=r['MESSAGE']
  return b if type(b)==str else bytes(b).decode(errors='replace')
 def anchor(rows,offset):
  hits=0
  for k,x in enumerate(rows,offset):
   hdr,msg=x.split(b';',1)
   level,num,t=map(int,hdr.split(b',')[:3])
   r=j[k]
   need(num==k and int(r['_SOURCE_MONOTONIC_TIMESTAMP'])==t and level==int(r['SYSLOG_FACILITY'])*8+int(r['PRIORITY']),'anchor '+str(k))
   if level<8:
    need(msg.split(b'\n',1)[0].decode(errors='replace').strip()==text(k).strip(),'anchor text '+str(k))
    hits+=1
  need(hits>=8,'no kernel anchor')
 anchor(a[-64:],len(a)-64)
 anchor(records[:64],n)
 times=[int(j[i]['_SOURCE_MONOTONIC_TIMESTAMP']) for i in range(len(a)-1,n+1)]
 need(all(0<x<=y for x,y in zip(times,times[1:])),'journal time')
 need(len({j[i]['__CURSOR'] for i in range(len(a)-1,n+1)})==len(times),'duplicate journal')
 for i in range(len(a),n):screen(i,text(i))
 return a,n

def row(i):return ('5,%d,%d,-;OK\n'%(i,i+1)).encode()
a=b''.join(map(row,range(1994)));b=list(map(row,range(6106,6170)))
j=[dict(_BOOT_ID='boot',_TRANSPORT='kernel',_SOURCE_MONOTONIC_TIMESTAMP=i+1,SYSLOG_FACILITY=0,PRIORITY=5,MESSAGE='OK',__CURSOR=str(i)) for i in range(6170)]
def screen(i,t):need('ITMON timeout' not in t,'fault')
assert bridge(a,b,j,'boot',screen)[1]==6106
for i,k,v in [(2000,'MESSAGE','ITMON timeout'),(2100,'_BOOT_ID','bad'),(6000,'__CURSOR','5000'),(6106,'MESSAGE','no'),(1993,'PRIORITY',4),(2200,'_SOURCE_MONOTONIC_TIMESTAMP',4),(2001,'_TRANSPORT','bad')]:
 x=j.copy();x[i]=dict(x[i],**{k:v})
 try:bridge(a,b,x,'boot',screen)
 except RuntimeError:pass
 else:raise AssertionError(k)
for x in [j[:2400]+j[2401:],j[:3060]+[j[3059]]+j[3060:],j[:6106]]:
 try:bridge(a,b,x,'boot',screen)
 except RuntimeError:pass
 else:raise AssertionError('gap')
print('JOURNAL TEST 1+10')
PY
```

### 상주 감시와 같은 부팅 저널을 함께 확인하는 사전 점검

WSL Ubuntu · SHA256 `7b0fa1a1135e44f50f1d1540b84374937fe0cb43023fed5962dd3115e4e8dd92`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
import ast,hashlib,subprocess as sp,runpy,json,re,sys,os,zipfile,base64,gzip
sha=lambda b:hashlib.sha256(b).hexdigest()
def archived(doc,title,h):
 t=P('docs/archive/20261216-'+doc+'_KO.md').read_text().split('### '+title+'\n')[1]
 b=t.split(chr(96)*3+'bash\n',1)[1].split('\n'+chr(96)*3+'\n',1)[0]+'\n'
 assert sha(b.encode())==h
 return b
off=archived('early-ov','실행하지 않는 종료 경로 컴파일과 과거 수신 기록 대조','eedfcfc82b48b8386a5c11af7a980c05e85107d5d5279eea70d3215bc8ac33c7')
c={}
exec(off.split("<<'DRY'\n")[1].split("source=P('tools/boot-stabilization/e850-cold-platform")[0],c)
pr=c['pr'];once=c['once']
assert sha(pr.encode())=='b92009f2d8b1cd245f64518e66e0039a9fe46d3d238a06370339b0ce29a718c8'
dir=P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e'
t=(dir/'target.json').read_bytes()
assert sha(t)=='63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9'
thermal=json.loads(t)
assert len(thermal)==20 and all(sha((dir/'candidate'/k).read_bytes())==v for k,v in thermal.items())
assert {k for k in thermal if thermal[k]!=c['ctx']['dest'][k]}=={'core/core.sh','trial-initramfs.cpio.gz','boot-identity.json','trial-boot-plan.json'}
pr=once(pr,"sys.argv[1]=='onsite-off' and sys.argv[2]","sys.argv[1] in ('check','early') and sys.argv[2]")
pr=pr.replace("sys.argv[1]=='onsite-off' else","sys.argv[1] in ('check','early') else")
pr=once(pr," need(sys.argv[1]=='onsite-off','not normal')",f""" pair_inventory(P('/boot/e850-early-b6609ba6'),{thermal!r},0o755,dev)
 guard()
 idle()
 drain()
 if sys.argv[1]=='check':
  print('EARLY_GUARDS_OK',mon.last,mon.peak,flush=True)
  return
 need(sys.argv[1]=='early','not early')""")
pr=once(pr,"s.run(['systemctl','poweroff']","s.run(['systemctl','reboot']")
pr=once(pr,'ORDERLY_POWEROFF_REQUEST','EARLY_REBOOT_REQUEST')
assert "poweroff" not in pr and pr.count("'reboot'")==1
compile(pr,'trial','exec')
print('GUARD',sha(pr.encode()),flush=True)

pr=once(pr,'def main(limit):',"def bridge(prefix,records,j,boot,screen):\n a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',prefix)[1:]\n need(len(a)==1994 and b''.join(a)==prefix and len(records)>=64,'history bounds')\n n=int(records[0].split(b',')[1])\n need(len(a)<n<65536 and n+64<=len(j),'range')\n def text(i):\n  r=j[i]\n  need(r['_BOOT_ID']==boot and r['_TRANSPORT']=='kernel','journal boot')\n  b=r['MESSAGE']\n  return b if type(b)==str else bytes(b).decode(errors='replace')\n def anchor(rows,offset):\n  hits=0\n  for k,x in enumerate(rows,offset):\n   hdr,msg=x.split(b';',1)\n   level,num,t=map(int,hdr.split(b',')[:3])\n   r=j[k]\n   need(num==k and int(r['_SOURCE_MONOTONIC_TIMESTAMP'])==t and level==int(r['SYSLOG_FACILITY'])*8+int(r['PRIORITY']),'anchor '+str(k))\n   if level<8:\n    need(msg.split(b'\\n',1)[0].decode(errors='replace').strip()==text(k).strip(),'anchor text '+str(k))\n    hits+=1\n  need(hits>=8,'no kernel anchor')\n anchor(a[-64:],len(a)-64)\n anchor(records[:64],n)\n times=[int(j[i]['_SOURCE_MONOTONIC_TIMESTAMP']) for i in range(len(a)-1,n+1)]\n need(all(0<x<=y for x,y in zip(times,times[1:])),'journal time')\n need(len({j[i]['__CURSOR'] for i in range(len(a)-1,n+1)})==len(times),'duplicate journal')\n for i in range(len(a),n):screen(i,text(i))\n return a,n\n"+'def main(limit):')
pr=once(pr," mon.attach()"," def screen(i,txt):\n  need(not g['FAULT'].search(txt) or re.search(r'\\bdpm: run \\[default\\] at \\[el1_serror\\]\\s*$',txt),'camera kernel '+str(i))\n  need(not (ops['FAULT'].search(txt) and not ops['BENIGN'].search(txt)),'kernel '+str(i))\n  need(not re.search(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory',txt,re.I),'fault '+str(i))\n def resident():\n  for k,v in [('MainPID','1689'),('NRestarts','0'),('ActiveState','active'),('ActiveEnterTimestampMonotonic','449427765'),('Restart','no')]:\n   need(cmd('systemctl','show','e850-camera@e850','-p',k,'--value')==v,'resident '+k)\n  need(any(os.readlink(p)=='/dev/kmsg' for p in P('/proc/1689/fd').iterdir()),'monitor fd')\n resident()\n records=[os.read(fd,65536) for _ in range(64)]\n import json\n jr=s.check_output(['journalctl','-b','-k','-o','json','--no-pager'],timeout=15)\n need(len(jr)<32*1024*1024 and not re.search(r'(?i)missed|drop|lost|suppressed',cmd('journalctl','-b','--no-pager','-o','cat','-u','systemd-journald.service')),'journal integrity')\n j=list(map(json.loads,jr.splitlines()))\n a,n=bridge(prefix,records,j,read('/proc/sys/kernel/random/boot_id').replace('-',''),screen)\n for row in a:mon.inspect(row,False)\n need(mon.last==1993,'startup seq')\n mon.last=n-1\n for row in records:mon.inspect(row,False)\n mon.drain(False)\n resident()\n print('JOURNAL_VERIFIED',1994,n-1,mon.last,sha(jr),flush=True)")
pr=once(pr,"need(sys.argv[1]=='early','not early')","resident();guard();need(sys.argv[1]=='early','not early')")
compile(pr,'history','exec')

code=pr
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
stage='/run/e850-predc-'+token
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --unit=e850-predc-{token} --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply check 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
print('CHECK_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
extra.append(f'for i in $(seq 1 65);do systemctl is-active --quiet e850-predc-{token} || break; sleep .25;done; tail -n 10 {stage}/log|sed -E "s/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/" ;echo OBS=END:$(systemctl show -p Result --value e850-predc-{token} || true)')
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['wifi_parser_status']=res.pop('status',None)
res['transport_only']=rc==0 and res['steps']==[(i,0) for i in range(count)]
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY

```

정상 재부팅 요청 전 94a5332a…의 초기 기록 끝 1993과 현재 시작 6090이 겹치지 않아 `uncovered history`에서 중지했다. 하드웨어 결함 판정은 없다. 같은 부팅에서 저널 7232건, 순번 6106의 시간 앞에 정확히 6106건, journald 누락 경고 0, 상주 카메라 서비스 가동·재시작 0. 원본 시작·끝과 저널을 대조하는 제한된 종료 검사 1c6d369c…를 준비했다. WSL 대역 정상 1 및 실패 10건, ACM 23줄 최대 915 B. 실물 해당 검사와 부팅은 아직 미실시다.

비공개 WSL e850-platform-obs- 기록. 703e65528125.json 398c2f061035cce5af7f6dd70c461e0ab6ef5ea03a2d36195ae2809032c5710f, 18a50db4b40b.json a3444944b44244aae056f5a157e72f0087632eed5b60a94b3709e87de65aaa48, 40036890587c.json 021e37e7f04ca711818d08261653e8f012462445a183f6ba78915d1660a8c5ba. Library 접근 수단이 없어 원본은 로컬에 보존했다.

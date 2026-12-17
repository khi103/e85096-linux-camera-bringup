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

### 확인된 임시 검사 두 건의 로그 보존 및 전환 직전 점검

WSL Ubuntu · SHA256 `1aac29b3d8e4e3b3ebaac131aaa79286c2d751f15a74d97ac4bd47481702ba94`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","v=$(systemctl --failed --plain --no-legend --no-pager|awk '{print $1}' |sort|xargs);echo OBS=FAILED:$(echo \"$v\"|tr \" \" ,);test \"$v\" = \"e850-predc-703e65528125.service e850-predc-c7772f3b940b.service\" || exit 39;for i in $v; do test \"$(systemctl show -p Result --value \"$i\")\" = exit-code && test -s \"/run/${i%.service}/log\" || exit 40;done;systemctl reset-failed $v;systemctl is-system-running --quiet;echo OBS=RETAINED","test \"$(sha256sum /run/e850-predc-c7772f3b940b/apply | cut -c1-64)\" = 1c6d369c480bc95a6e560b2de48477fbe795a88243ab97992fed58a9916ae1df && systemd-run -q --collect --unit=e850-predc-c7772f3b940b-read --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:/run/e850-predc-c7772f3b940b/readlog --property=StandardError=inherit /usr/bin/python3 -I /run/e850-predc-c7772f3b940b/apply check 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))","for i in $(seq 1 65);do systemctl is-active --quiet e850-predc-c7772f3b940b-read || break; sleep .25;done;tail -n 12 /run/e850-predc-c7772f3b940b/readlog|sed -E \"s/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/\""]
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

### FTDI 분기와 기존 CRC 실패 3건 대조

WSL Ubuntu · SHA256 `069cf88c3f3957fc85ff272e77e93a3189c930fd3828b7720147f22dc53f9622`

```bash
python3 -I - <<'DRY'
from pathlib import Path
import ast,subprocess as sp,runpy,zlib,inspect,hashlib,types
p=Path('docs/archive/20261216-ov-fit-trial_KO.md')
wrapper="from pathlib import Path\nimport subprocess as sp,sys,re,time\nbody=r'''from pathlib import Path\nimport sys,runpy,inspect,re,hashlib\nns=runpy.run_path(sys.argv[1])\nf,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)\nz,promote,ins,x,mf,new,env=ctx\nt,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z\nbase,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x\nimport tempfile,types,contextlib,os\nfrom unittest.mock import patch\nprivate=Path.home()/'.local/share/e850-evidence'\ncandidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'\nentry=ns['acm_external_start']\ngate=ns['acm_window']\nimport zipfile,zlib\nassert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'\nbackup=private/'e850-pre-recovery-ai2ce9e8.zip'\nns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)\nwith zipfile.ZipFile(backup) as zf:\n assert zf.testzip() is None\n for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:\n  data=zf.read(n)\n  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)\nprint('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)\nassert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test \"${filesize}\" = 27684'\nassert 'saveenv' not in new['bootcmd']\nimport subprocess as sp,time\ndef scoped(source):\n def once(old,new):\n  nonlocal source\n  assert source.count(old)==1,old\n  source=source.replace(old,new)\n once('def i2c_loaded(', 'def front_loaded(')\n once('    for addr,name,n,crc in files:',\"\"\"    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')\n    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'a9438ca7'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'8a763079'))\n    for addr,name,n,crc in files:\"\"\")\n once(\"else '/boot/e850-r3-tmu-trial/'+name\",\"else '/boot/e850-early-b6609ba6/'+name\")\n return source\n\ng=ns['i2c_loaded'].__globals__.copy()\nlan=inspect.getsource(ns['lan_supply_edit'])\nstart=lan.index(\"    verify('regulator-name', 'vmmc')\")\nend=lan.index(\"    verify('regulator-name', 'vdd_lan')\")\nlan=lan[:start]+lan[end:]\nassert 'fdt set' not in lan and 'regulator-always-on' in lan\nexec(lan,g)\nexec(scoped(inspect.getsource(ns['i2c_loaded'])),g)\nexec(f.once(inspect.getsource(ns['acm_window']),'a.read_uart(fd,90,','a.read_uart(fd,195,'),g)\nassert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\nst=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()\nassert ns['sha'](st.read_bytes())=='4fb16b368f80785eb1cf6ad0081a220fc13034f4e55d89c369c10375d6d8f58f'\nassert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'\nwin=sp.check_output(['wslpath','-w',st],text=True).strip()\nassert \"'\" not in win and '\"' not in win\nps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\\n\\n')[1].split('\\n')[1:7]\nassert '0198dab5' in ps[-1]\ncfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()\nassert cfg.endswith(r'\\E850Remote\\ssh_config') and '\\n' not in cfg\nresult=Path(tempfile.mkdtemp(dir=private,prefix='e850-fit-boot-'))\ndef known_frames(data):\n lines=data.splitlines(keepends=True)\n if len(lines)!=4 or not all(x.endswith(b'\\r\\n') for x in lines):return False\n expr=rb'^\\[ *\\d+\\.\\d+\\] \\[\\d+: +kworker/u16:\\d+: +\\d+\\] wlbt: (.*)\\r\\n$'\n parts=[re.fullmatch(expr,v) for v in lines]\n return all(parts) and [m[1] for m in parts]==[\n b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',\n b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',\n b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',\n b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']\ndef observed(data):\n if known_frames(data):return True\n if not data.endswith(b'\\r\\n'):return False\n history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()\n assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'\n for line in data.splitlines(keepends=True):\n  x=re.fullmatch(rb'\\[ *\\d+\\.\\d+\\] \\[\\d+: +kworker/u16:\\d+: +\\d+\\] (wlbt: slsi_rx_debug: WF_FW_INFO: \\|cpu PHY\\|id 0x203C\\|arg 0x00000003\\|count 1\\|timestamp) +\\d+\\|\\r\\n',line)\n  if not x or history.count(b';'+x[1])<2:return False\n return bool(data)\nsample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()\nassert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'\nframe=sample.split(b'recovery\\n',1)[1]\nassert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\\r\\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])\ndef quiet_check(log,offset,result,a,fd):\n if log.tell()!=offset:\n  log.flush()\n  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'\n  offset=log.tell()\n  a.read_uart(fd,3)\n  assert log.tell()==offset,'No quiet interval'\nrecord=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()\nassert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'\nraw=record.split(b'recovery\\n',1)[1]\nassert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])\ng['quiet_check']=quiet_check\nexec(f.once(inspect.getsource(entry),\"need(log.tell()==quiet,'UART still active before external start')\",\"quiet_check(log,quiet,result,a,fd)\"),g)\nentry=g['acm_external_start']\nwait_start=g['acm_window']\nconsole=sys.stdout\ndef signal(msg):print(msg,file=console,flush=True)\nsignal('PRIVATE '+result.name)\ndef trigger(a,fd):\n check='set -eu; test \"$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)\" = 31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819; test -d /boot/e850-early-b6609ba6; cut -d. -f1 /proc/uptime'\n out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()\n assert len(out)==1\n limit=int(out[0])+100\n signal('FTDI_READY '+str(limit))\n wait_start(a,fd)\n signal('FRESH_PROMPT')\ndef boot(m,a,fd,new,resume,integration,plan,candidate):\n m.uart_gate(a,fd,new)\n cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)\n assert cmd=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'\n signal('THREE_CRC_FDT_OK')\n a.send(fd,cmd+'\\r')\n text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))\n m.kernel_ok(text)\n ns['acm_uart_order'](text)\n signal('KERNEL_ACM_ORDER_OK')\nwith (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):\n assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger\n entry(f,ctx,candidate,result,receive_only=False)\nprint('RECONNECT_PENDING',flush=True)'''\ncompile(body,'controller','exec')\nst=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()\nwin=sp.check_output(['wslpath','-w',st],text=True).strip()\nassert \"'\" not in win and '\"' not in win\ncmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]\nproc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)\nproc.stdin.write(body)\nproc.stdin.close()\nsent=False\nfor line in proc.stdout:\n print(line.strip(),flush=True)\n m=re.fullmatch(r'FTDI_READY (\\d+)',line.strip())\n if m:\n  assert not sent and proc.poll()==None\n  sent=True\n  limit=int(m[1])\n  job=\"set -e\\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \\\"VID_1D6B&PID_0104\\\" -and $_.FriendlyName -match \\\"\\\\(COM12\\\\)\\\" -and $_.Status -eq \\\"OK\\\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \\\"COM12\\\"){ \\\"ACM_NOT_READY\\\";exit 4 };\\\"ACM_READY\\\"'\\npython3 -I - pair live <<'PY'\\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\\nfrom pathlib import Path\\nos.umask(0o077)\\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\\nhelper,preflight,port=m['load']()\\ntoken=secrets.token_hex(6)\\nboot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'\\nassert re.fullmatch('[0-9a-f]{64}',boot)\\nguard='set -eu; test \\\"$(id -u)\\\" = 0 && test \\\"$(cat /proc/1/comm)\\\" = systemd && test \\\"$(tr -d \\\"\\\\\\\\n\\\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\\\" \\\" -f1)\\\" = '+boot+' && test \\\"$(cat /sys/class/udc/13600000.dwc3/state)\\\" = configured || exit 23; '\\nextra=[f'test \\\"$(sha256sum /run/e850-predc-c7772f3b940b/apply|cut -c1-64)\\\" = 1c6d369c480bc95a6e560b2de48477fbe795a88243ab97992fed58a9916ae1df && systemd-run --unit=e850-early-c7772f3b940b --property=RuntimeMaxSec=130 --property=SendSIGKILL=no /usr/bin/python3 -I /run/e850-predc-c7772f3b940b/apply early 30f86673 {limit}']\\nlines=[];marks=[]\\nfor s in extra:\\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\\n marks.append(mark)\\n lines.append(\\\"( \\\"+guard+s+\\\" ); printf '\\\\\\\\n%s %s\\\\\\\\n' \\\"+mark+' \\\"$?\\\"')\\nfor line in lines:\\n assert len(line.encode())<=1000\\n subprocess.run(['bash','-n','-c',line],check=True)\\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\\\nx','bad=0'])\\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\\nif sys.argv[2]=='dry':sys.exit()\\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\\nres=preflight.parse(rc,stdout,count)\\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\\nres['rc']=rc\\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\\nprint(rc,res['steps'],*res['details'],sep='\\\\n')\\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\\nPY\"\n  job=job.replace('extra=[f', 'limit='+str(limit)+'\\nextra=[f')\n  assert proc.poll() is None and 0<limit<10**8\n  result=sp.run(['bash','-c',job],timeout=45)\n  print('CONTROL',result.returncode,flush=True)\nsys.exit(proc.wait())"
compile(wrapper,'wrapper','exec')
def at(n):
 return ast.literal_eval(next(x.value for x in ast.walk(ast.parse(wrapper)) if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==n))
body=at('body');job=at('job')
compile(body,'child','exec')
ns=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
exec(body[body.index('def scoped('):body.index("exec(f.once(inspect.getsource(ns['acm_window']")])
orig=inspect.getsource(ns['i2c_loaded'])
for text in [orig+orig,orig.replace('def i2c_loaded','def test')]:
 try:scoped(text)
 except AssertionError:pass
 else:raise AssertionError('mismatch')
assert g['front_loaded'].__globals__ is g and 'fdt set' not in lan
root=Path.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e/candidate'
files=((0x80000000,'Image-r3',46926148,'7ab0f2cf'),(0x8c000000,'ov5647.dtb',161412,'65522f5b'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'1eb20199'))
resume=types.SimpleNamespace(FDT_ENV='fdt',ARGS='test',BOOT_FILES=files,exact_marker=lambda v,a,b:check(v==a))
def check(v):assert v
prof=types.SimpleNamespace(configure_extended_args=lambda *x:None)
saved=dict(e850_fdt='fdt',bootargs='test',fdt_high='0x90000000',initrd_high='0x90000000')
class UART:
 def __init__(self,bad):
  self.bad=bad;self.cmd=[];self.count=0
 def command(self,fd,line,*a):
  self.cmd.append(line)
  assert all(s not in line for s in ['saveenv','fdt set','mmc write','reset','booti '])
  if line.startswith('ext4load'):
   n=files[self.count][1]
   assert line.split()[-1]==('/boot/'+n if self.count==0 else '/boot/e850-early-b6609ba6/'+n)
   return str(files[self.count][2])+' bytes read'
  if line.startswith('fdt print'):return 'reg = <0x00000000 0x'+format((0,1,2,3,256,257,258,259)[int(line.split('@')[1][:4])],'08x')+'>'
  return 'Z_OK'
 def check_crc(self,msg,addr,n,crc):
  assert (addr,n)==(files[self.count][0],files[self.count][2])
  expected=zlib.crc32((root/files[self.count][1]).read_bytes()) if self.count else 0x7ab0f2cf
  assert expected^(self.bad==self.count)==int(crc,16),'CRC'
  self.count+=1
 def verify_header(self,*x):pass
 def note(self,*x):pass
for bad in [0,1,2,None]:
 a=UART(bad)
 try:result=g['front_loaded'](a,None,resume,prof,None,saved,pair='ports',lan_supply=True)
 except AssertionError as e:assert bad is not None and str(e)=='CRC'
 else:
  assert bad is None and a.count==3 and result=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
  assert len([s for s in a.cmd if 'vdd_lan' in s])==1
  print('UART replay',len(a.cmd))
job=job.replace('extra=[f','limit=99999999\nextra=[f')
assert job.count('early 30f86673')==1 and body.count("signal('FTDI_READY ")==1
cmd='\n'.join(x for x in job.splitlines() if not x.startswith('powershell.exe')).replace('pair live','pair dry')
assert 'pair dry' in cmd and 'pair live' not in cmd
sp.run(['bash','-c',cmd],check=True)
DRY

```

### FTDI 준비 후 일회 초기 열 검사 후보 기동 요청

WSL Ubuntu · SHA256 `0c4bb0b3430bc223a6a6d120c669def85240b88ad4da1cd9bfa9d456c84f244c`

```bash
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
import subprocess as sp,time
def scoped(source):
 def once(old,new):
  nonlocal source
  assert source.count(old)==1,old
  source=source.replace(old,new)
 once('def i2c_loaded(', 'def front_loaded(')
 once('    for addr,name,n,crc in files:',"""    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'a9438ca7'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'8a763079'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/boot/e850-early-b6609ba6/'+name")
 return source

g=ns['i2c_loaded'].__globals__.copy()
lan=inspect.getsource(ns['lan_supply_edit'])
start=lan.index("    verify('regulator-name', 'vmmc')")
end=lan.index("    verify('regulator-name', 'vdd_lan')")
lan=lan[:start]+lan[end:]
assert 'fdt set' not in lan and 'regulator-always-on' in lan
exec(lan,g)
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
exec(f.once(inspect.getsource(ns['acm_window']),'a.read_uart(fd,90,','a.read_uart(fd,195,'),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert ns['sha'](st.read_bytes())=='4fb16b368f80785eb1cf6ad0081a220fc13034f4e55d89c369c10375d6d8f58f'
assert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-fit-boot-'))
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def observed(data):
 if known_frames(data):return True
 if not data.endswith(b'\r\n'):return False
 history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
 assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'
 for line in data.splitlines(keepends=True):
  x=re.fullmatch(rb'\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] (wlbt: slsi_rx_debug: WF_FW_INFO: \|cpu PHY\|id 0x203C\|arg 0x00000003\|count 1\|timestamp) +\d+\|\r\n',line)
  if not x or history.count(b';'+x[1])<2:return False
 return bool(data)
sample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()
assert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'
frame=sample.split(b'recovery\n',1)[1]
assert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\r\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])
g['quiet_check']=quiet_check
exec(f.once(inspect.getsource(entry),"need(log.tell()==quiet,'UART still active before external start')","quiet_check(log,quiet,result,a,fd)"),g)
entry=g['acm_external_start']
wait_start=g['acm_window']
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819; test -d /boot/e850-early-b6609ba6; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+100
 signal('FTDI_READY '+str(limit))
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)'''
compile(body,'controller','exec')
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nextra=[f'test \"$(sha256sum /run/e850-predc-c7772f3b940b/apply|cut -c1-64)\" = 1c6d369c480bc95a6e560b2de48477fbe795a88243ab97992fed58a9916ae1df && systemd-run --unit=e850-early-c7772f3b940b --property=RuntimeMaxSec=130 --property=SendSIGKILL=no /usr/bin/python3 -I /run/e850-predc-c7772f3b940b/apply early 30f86673 {limit}']\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
  job=job.replace('extra=[f', 'limit='+str(limit)+'\nextra=[f')
  assert proc.poll() is None and 0<limit<10**8
  result=sp.run(['bash','-c',job],timeout=45)
  print('CONTROL',result.returncode,flush=True)
sys.exit(proc.wait())
OUTER

```

**10:38 KST** 31208d08…에서 1c6d369c…의 EARLY_GUARDS_OK를 확인했다. 다음은 연결 상태에서 b6609ba6…를 RAM에 읽는 일회 부팅이다. 이 시점에 케이블 분리 금지. 두 임시 진단 실패만 확인해 상태를 정리하고 로그 보존. 저널 1994~6116 양단 각 64건 대조, 커널 원본 7250까지, 최고 50°C, 저장 환경과 3경로 확인. e850-platform-obs-fdf12f0ae5f8.json a784994caa88ee52ef608da614700538209f9bdae280fa9d4b06237fdca2e092. WSL에서 실제 기동 코드의 28개 UART 명령과 CRC 오류 세 가지, COM12 665 B 한 줄의 dry 분기 통과. 저장 환경과 기본 부팅 파일은 변경하지 않는다.

**10:39 KST** 기본 부팅본을 보존한 채 b6609ba6…를 RAM에 읽었다. FTDI에서 U-Boot 세 파일 CRC 및 커널 ACM 순서 통과. SSH와 초기 온도 원본을 대조한다. WSL e850-fit-boot-78j8nhvg, e850-platform-obs-6cf595e2100c.json 2be539eef73276a2910d32144f9333ac4afa0a6735fd6c6ab30d425592d9ffb2. 구버전 자동 실행 프로세스 0. PowerShell 상태 확인의 마지막 따옴표 위치를 고친 뒤 bash -n 확인. 기존 Windows 시작 바로가기와 잠금을 확인한 뒤 등록된 새 버전을 시작한다.

**10:44 KST** 1798db48… 초기 3센서 9회 38~41°C, 코어와 Xfce·카메라 유휴 서비스 기동. 무선 탐색이 2412 MHz로 고정돼 관측된 2432 MHz 강한 AP를 선택하지 못했다. 124.810초에 개인 DNS가 먼저 종료해 SSH와 뷰어는 대기 중이다. 정상 종료와 분리 보류. FTDI session.log 150672 B 63e900b0c9f91fb7d40ffbd24703fd27a8fce2d58e81bb8235ee00712e16a560. 기존 프로필의 일치 신호 2412 −86, 2432 −57, 199·209·220초 DISCONNECTED. iw 확인 결과 2412~2462 MHz 11개가 20 dBm 가능. 등록 프로필 1개와 미접속 조건에서 기존 보안·인증을 유지해 RAM에서만 주파수 두 항목을 바꾼다. WSL 구문 및 ACM 4줄 최대 824 B. 5 GHz와 no IR 채널은 추가하지 않는다.

**10:45 KST** 1798db48… RAM에서 1~11채널 설정을 읽어 확인했다. 서비스 복구는 WPA2-EAP·CCMP와 해당 DHCP 임대가 확인된 경우에만 진행한다. d95348198621.json a77a8e8cae12c51ba4193ba882242212eda7d3e9072ac57d41cff4d16b6add6d. 344초 시점 SCANNING. 기존 프로필 파일 변경 없음.

### 구버전 종료 후 등록한 Windows 시작 바로가기 기동

WSL Ubuntu · SHA256 `7bdea2ca843ef5d34e884d5c5c4b8dbafe7a4181f16a30ab19adef7cd38d2b5d`

```bash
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
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1|ForEach-Object{Get-Content -LiteralPath $_.FullName -Tail 5|Where-Object{$_ -match "session=|desktop=|dialog=|viewer=|stopLine=|^start"}}
if($lnk.TargetPath -ne (Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe") -or $lnk.Arguments -cne ("-NoLogo -NoProfile -NonInteractive -File "+[char]34+$autoPath+[char]34+" -AutoConnect")){throw "shortcut"}
if((Get-FileHash $autoPath).Hash -ne "5BBF2897A9E4420625FFACDE8D850C9E5FD141ED175BE22AF3CDF8849AC26D10"){throw "auto digest"}
if($ws.Count -or (Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue)){throw "desktop present"}
$lock=[IO.File]::Open((Join-Path $d "auto.lock"),"Open","ReadWrite","None")
$lock.Dispose()
Start-Process -FilePath $startup
"ShortcutStarted"
'
```

### 새 부팅의 SSH와 온도 점검

WSL Ubuntu · SHA256 `4ea60b69ed7ff92ea078f194cd8ce7aee822fe598216ba40a3a53a344bd2b4f6`

```bash
python3 -I - read <<'PY'
import sys
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-retrieve-err-',delete=False) as f:
   f.write(r.stderr);print(P(f.name).name)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
import re
boot=ssh('head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64').decode().strip()
assert re.fullmatch('[0-9a-f]{64}',boot) and boot!='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
print('BOOT',boot,flush=True)
import gzip
data=gzip.decompress(ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';gzip -1c /run/e850-platform-startup.kmsg'))
import re
print('HASH',hashlib.sha256(data).hexdigest())
seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',data)]
assert 0<len(data)<8388608 and seq==list(range(len(seq)))
print('SSH_NEW',seq[-1],len(data))
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-early-start-',delete=False) as f:
 f.write(data)
 print(P(f.name).name)
a=re.findall(rb'E850_CORE TEMP ([A-Z0-9_]+) (\d+)',data)
print('TEMP',[(k.decode(),int(t)) for k,t in a],data.count(b'E850_CORE CORE_BASIC_RUNTIME_PASS'))
print(ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';cut -d. -f1 /proc/uptime; cat /sys/devices/system/cpu/online /sys/class/thermal/thermal_zone*/temp /sys/fs/ext4/mmcblk0p24/errors_count /sys/class/net/wlan0/carrier /sys/module/ems/parameters/scheduler_ready;wc -l </proc/modules;systemctl is-system-running || :;systemctl is-active e850-platform e850-access e850-wifi e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850 || :; if test -S /run/e850-camera/preview.sock && ! test -e /run/e850-camera/latest;then echo IDLE;fi').decode())
assert len(a)==9 and all(5000<=int(t)<76000 and int(t)!=10000 for k,t in a)
assert all({k.replace(b'_THERMAL',b'') for k,t in a[i:i+3]}=={b'G3D',b'LITTLE0',b'LITTLE1'} for i in (0,3,6))
assert data.count(b'E850_CORE CORE_BASIC_RUNTIME_PASS')==1 and b'E850_CORE STOP' not in data
PY
```

### 보존한 FTDI 원문에서 온도와 CRC 비교

WSL Ubuntu · SHA256 `48b9165cd268dc41564181f020891006529c3f9f0fb519e70bb5500e19290ad5`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path as P
import re,hashlib
p=P.home()/'.local/share/e850-evidence/e850-fit-boot-78j8nhvg/session.log'
d=p.read_bytes()
print('FTDI',len(d),hashlib.sha256(d).hexdigest())
print('TEMP',re.findall(rb'E850_CORE TEMP ([A-Z0-9_]+) (\d+)',d))
for s in ('Power down','Restarting system','Starting kernel','U-Boot 2026','E850_CORE CORE_BASIC_RUNTIME_PASS','E850_CORE STOP','Kernel panic','e850-early-b6609ba6','8a763079','a9438ca7','booti 0x80000000'):
 print(s,d.count(s.encode()))
PY
```

### 자동 연결기와 뷰어 관측

WSL Ubuntu · SHA256 `3510772233101613c5fe042775729ed3b2f375a17e3a8e76dfdb5a2bc53f609b`

```bash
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
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1|ForEach-Object{Get-Content -LiteralPath $_.FullName -Tail 5|Where-Object{$_ -match "session=|desktop=|dialog=|viewer=|stopLine=|^start"}}
'
```

### 이전 기본 자동 기동과 새 커널·서비스 비교

WSL Ubuntu · SHA256 `c9644afaa17a7bc89758a56b521345e47f66d47ba0179dcaa3d79a4ac7cbc185`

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
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=STORAGE:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FAULT:$(dmesg|grep -Eic 'I/O error|EXT4-fs error|mmc.*timeout|Kernel panic|\\bBUG:|Oops:|Unable to handle|soft lockup|Out of memory');echo OBS=STATUS:$(systemctl is-system-running);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64); echo OBS=START:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64); echo OBS=FAIL:$(systemctl --failed --no-legend|wc -l);echo OBS=MODULES:$(wc -l </proc/modules);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=REPLAY:$(dmesg|grep -ci 'recovery complete');echo OBS=LAN:$(tr -d '\\0' </proc/device-tree/acpm_mfd_bus@11A50000/s2mpu12mfd@1f/regulators/LDO24/regulator-name)","for f in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py; do echo OBS=LIVE:$(findmnt -M \"$f\" -nro FSROOT);done;for u in e850-platform e850-wifi e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850;do echo OBS=UNIT:$u:$(systemctl is-enabled $u):$(systemctl is-active $u);done","echo OBS=ROOT:$(findmnt -nro SOURCE,FSTYPE /|tr \" \" .);echo OBS=CAM:$(cat /sys/class/devfreq/17000040.devfreq_cam/cur_freq);echo OBS=CPU:$(cat /sys/devices/system/cpu/online);echo OBS=MODE:$(cat /sys/class/thermal/thermal_zone*/mode|xargs|tr \" \" .);echo OBS=FRESH:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FREE:$(df -Pk /boot |awk 'END{print $4}');echo OBS=JOURNALS:$(journalctl --list-boots --no-pager|wc -l)","test \"$(cat /sys/block/mmcblk0boot1/force_ro)\" = 1 || exit 39;echo OBS=ENV:$(head -c131072 /dev/mmcblk0boot1|sha256sum|cut -c1-64);for f in /boot/e850-r3-tmu-trial/{ov5647.dtb,trial-initramfs.cpio.gz} /boot/e850-ov-ready-30f86673/{ov5647.dtb,trial-initramfs.cpio.gz};do echo OBS=FILE:$f:$(sha256sum \"$f\"|cut -c1-64);done"]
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

### 부팅 시 Wi-Fi 의존 서비스 점검

WSL Ubuntu · SHA256 `25d818df92ca63ba60b9b6b301bf4dff7a2c095547043846d757cbf77cf0bd42`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier); echo OBS=SYS:$(systemctl is-system-running); echo OBS=FAIL:$(systemctl --failed --plain --no-legend |awk '{print $1}' |xargs|tr ' ' .);echo OBS=WAIT:$(systemctl list-jobs --no-legend|awk '{print $2}' |head -5|xargs|tr ' ' .);echo OBS=SSH:$(systemctl is-active e850-access)","journalctl -b --no-pager -o cat -u e850-wifi.service -u e850-access.service -u wpa_supplicant.service|grep -Eio 'CTRL-EVENT-[A-Z0-9_-]+|WIFI_[A-Z0-9_]+|EAP-[A-Z_-]+|DHCP[A-Z]+|timed out|reason=[0-9]+|authenticated|FAILURE|COMPLETED|wpa_state=[A-Z_]+' | tail -n 25|sed -E 's/ /_/g;s/^/OBS=NET:/' ;echo OBS=TIME:$(systemctl show e850-access -p ActiveEnterTimestampMonotonic --value)"]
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

### 개인정보를 제외한 연결 진행 상태

WSL Ubuntu · SHA256 `5f5257bf7a60730937fdfd2d7081fc6a1ef77f0728cfd76db45000eaebb179e8`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier); for u in e850-wifi e850-remote-dns e850-access;do echo OBS=RUN:$u:$(systemctl show \"$u\" -p ActiveState -p SubState -p NRestarts -p MainPID -p Result -p FragmentPath|xargs|tr ' ' .);done;echo OBS=SUP:$(pgrep -xc wpa_supplicant)","journalctl -b --no-pager -o cat|grep -Eio 'CTRL-EVENT-[A-Z0-9_-]+|EAP-[A-Z_-]+|WIFI_[A-Z0-9_]+|wpa_state=[A-Z_]+|reason=[0-9]+|DHCP(DISCOVER|REQUEST|ACK|OFFER)|e850-remote-dns.service: [a-zA-Z ]+'|sort|uniq -c|tail -25|sed -E 's/^ +//;s/ /_/g;s/^/OBS=NET:/'","echo OBS=PATH:$(which wpa_cli||:); if command -v wpa_cli >/dev/null;then wpa_cli -i wlan0 status |grep -E '^(wpa_state=|suppPortStatus=|EAP state=|selectedMethod=|key_mgmt=|[a-z_]*_status=)' |sed -E 's/ /_/g;s/^/OBS=S:/' ;fi;echo OBS=STAT:$(ls /run|grep -E 'e850|wpa'|xargs|tr ' ' .)","echo OBS=PROC:$(ps -eo comm=|grep -E 'dhcp|wpa|wifi|wlan|tailscale'|xargs|tr ' ' .);echo OBS=COUNTS:$(dmesg|grep -Eio 'slsi_connect_result|slsi_rx_connected_ind|slsi_scan_complete|slsi_rx_connect_ind|slsi_scan_timeout|slsi_disconnect|authentication|connect failed|assoc rejected'|sort|uniq -c|xargs|tr ' ' .); echo OBS=LAST:$(cut -d. -f1 /proc/uptime)"]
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

### 저장 프로필의 채널과 캐시의 일치 AP 비교

WSL Ubuntu · SHA256 `b3c0b85a8e8d15bf1952165371cd512bb8e84b2e9b0b506f012d52f410c4aa73`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","python3 -I -c 'import subprocess as s;w=lambda *a:s.check_output([\"wpa_cli\",\"-i\",\"wlan0\",*a],text=True).splitlines()[1:];n=w(\"list_networks\");d=w(\"scan_results\");print(\"OBS=PROFILE:\"+str(len(n))+\":\"+str(len(d)));print(\"OBS=BSS:\"+\",\".join(str((v.split(\"\\t\")[1],v.split(\"\\t\")[2])) for v in d if len(v.split(\"\\t\"))==5 and n and v.split(\"\\t\")[4]==n[0].split(\"\\t\")[1])[:245]);print(\"OBS=FLAGS:\"+str([v.split(\"\\t\")[-1] for v in n]))' |tr -cd '[:alnum:]._:=,\\n-'","wpa_cli -i wlan0 status|grep '^wpa_state'|sed 's/^/OBS=/';for k in scan_freq freq_list disabled scan_ssid key_mgmt mode;do echo OBS=$k:$(wpa_cli -i wlan0 get_network 0 \"$k\"|tr ' ' _|cut -c1-150);done;echo OBS=SUP:$(systemctl --plain list-units '*wpa*' --no-legend|awk '{print $1}'|xargs|tr ' ' .);echo OBS=FILES:$(ls /opt/e850-wifi/|xargs|tr ' ' .)","echo OBS=DRIVER:$(iw dev wlan0 info |grep -E 'type|channel'|xargs|tr -cd '[:alnum:]' );echo OBS=RG:$(iw reg get |grep '^country'|cut -d: -f1|xargs|tr ' ' .);echo OBS=NETCOUNT:$(wpa_cli -i wlan0 scan_results|awk 'NR>1 {print $2}'|sort|uniq -c|xargs|tr ' ' .|cut -c1-220);echo OBS=CLOCK:$(date -u +%Y-%m-%d);echo OBS=LEASE:$(ls /run/systemd/netif/leases|wc -l)","echo OBS=AP:$(systemctl cat e850-wifi.service|grep '^ExecStart='|cut -d' ' -f1 | xargs|tr ' ' .);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);for p in $(pgrep -x wpa_supplicant);do echo OBS=unit:$(cat /proc/$p/cgroup|cut -d/ -f3|head -1);done;echo OBS=FILES:$(ls /etc/systemd/system/*e850*wifi*|xargs|tr ' ' .);echo OBS=DNS:$(test -e /run/e850-remote-dns/resolv.conf && echo exists||echo none)"]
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

### 채널 허용 범위와 DNS 시간 초과 확인

WSL Ubuntu · SHA256 `4a150899490f2e9bc077d250f79e613978247fb650347fb643370036191a5d1a`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);wpa_cli -i wlan0 status|grep -E '^(freq|wpa_state|pairwise_cipher|key_mgmt)=' |sed -E 's/ /_/g;s/^/OBS=/';echo OBS=CH:$(iw phy|grep -E '24[0-9][0-9] MHz \\['|sed -E 's/[^a-zA-Z0-9.]+/_/g'|xargs|tr ' ' .|cut -c1-309);echo OBS=AGE:$(cut -d. -f1 /proc/uptime)","for f in /usr/local/bin/e850-wifi*.py /etc/systemd/system/e850-wifi.service.d/*.conf /opt/e850-remote/e850-dhcp-dns.py /etc/systemd/system/e850-{access,remote-dns,tailscaled}.service;do test -f \"$f\" || continue;echo OBS=FILE:$f:$(sha256sum \"$f\"|cut -c1-64);done;echo OBS=DHCP:$(ls /run/systemd/netif/leases|wc -l);echo OBS=F:$(systemctl --failed --plain --no-legend|awk '{print $1}' | xargs|tr ' ' .)","journalctl -b -u wpa_supplicant@wlan0 -u systemd-networkd -u e850-remote-dns -o short-monotonic --no-pager |sed -nE 's/^\\[ *([0-9.]+)\\].*(CTRL-EVENT-EAP-SUCCESS|CTRL-EVENT-CONNECTED|CTRL-EVENT-ASSOC-REJECT|CTRL-EVENT-EAP-FAILURE|DHCPv4 address|authenticated DHCP unavailable|CTRL-EVENT-DISCONNECTED).*/OBS=TIME:\\1:\\2/p'|tr ' ' _|tail -15","echo OBS=CFG:$(systemctl cat e850-wifi.service|grep '^ExecStart='|tail -1|cut -d' ' -f1-3|tr ' ' .);echo OBS=PKG:$(ls /usr/local/libexec/*wifi*|xargs|tr ' ' .);echo OBS=USERS:$(id -u); echo OBS=DIR:$(df -Pk /|awk 'END{print $4}');echo OBS=WL:$(ls /etc/wpa_supplicant/|grep -E '^wpa_supplicant(-wlan0)?\\.conf$'|xargs|tr ' ' .)"]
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

### 무선 연결 중인 기존 설정 보호

WSL Ubuntu · SHA256 `ee07e31ebc5b7a0c011d3874ce6ce8bdd59ab4674208a0b9273196fae9dd82ce`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","w(){ wpa_cli -i wlan0 \"$@\"; };echo OBS=BEFORE:$(w status|sed -n 's/^wpa_state=//p');test \"$(w get_network 0 key_mgmt)\" = WPA-EAP && test \"$(w get_network 0 scan_freq)\" = 2412 && test \"$(w get_network 0 freq_list)\" = 2412 && test \"$(w list_networks|wc -l)\" -eq 2 && test \"$(w get_network 0 disabled)\" = 0 || exit 36;test \"$(iw phy|grep -Ec '^\\s*\\* 24(1[27]|2[27]|3[27]|4[27]|5[27]|62) MHz \\[[0-9]+\\] \\(20\\.0 dBm\\)$')\" -eq 11 || exit 37;echo OBS=PLAN_OK","w(){ wpa_cli -i wlan0 \"$@\"; }; f=\"2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462\"; if w status|grep -Eq '^wpa_state=(SCANNING|DISCONNECTED|INACTIVE)$'; then test \"$(w set_network 0 freq_list \"$f\")\" = OK || exit 41; if test \"$(w set_network 0 scan_freq \"$f\")\" != OK;then w set_network 0 freq_list 2412 >/dev/null;exit 42;fi;echo OBS=CHANGES:RAM;else echo OBS=BUSY_PRESERVE;fi; for k in freq_list scan_freq;do echo OBS=$k:$(w get_network 0 \"$k\"|xargs|tr ' ' .);done","wpa_cli -i wlan0 status|grep -E '^(freq|wpa_state|key_mgmt|pairwise_cipher)='|sed 's/^/OBS=/';echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=LEASE:$(ls /run/systemd/netif/leases |wc -l);echo OBS=PROFILEMODE:$(stat -c %a /etc/wpa_supplicant/wpa_supplicant-wlan0.conf)"]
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

### 연결 진행 단계를 기다린 후 스캔 범위 적용

WSL Ubuntu · SHA256 `7cd5f3bb3cb82f533a1e66516daf23da33d62eba1e7d53bd7847c6a6af7eb040`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","w(){ wpa_cli -i wlan0 \"$@\"; };echo OBS=BEFORE:$(w status|sed -n 's/^wpa_state=//p');test \"$(w get_network 0 key_mgmt)\" = WPA-EAP && test \"$(w get_network 0 scan_freq)\" = 2412 && test \"$(w get_network 0 freq_list)\" = 2412 && test \"$(w list_networks|wc -l)\" -eq 2 && test \"$(w get_network 0 disabled)\" = 0 || exit 36;test \"$(iw phy|grep -Ec '^\\s*\\* 24(1[27]|2[27]|3[27]|4[27]|5[27]|62) MHz \\[[0-9]+\\] \\(20\\.0 dBm\\)$')\" -eq 11 || exit 37;echo OBS=PLAN_OK","w(){ wpa_cli -i wlan0 \"$@\"; }; f=\"2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462\"; for i in $(seq 1 32);do w status|grep -Eq \"^wpa_state=(ASSOCIATING|AUTHENTICATING)$\"||break;sleep .25;done;if w status|grep -Eq '^wpa_state=(SCANNING|DISCONNECTED|INACTIVE)$'; then test \"$(w set_network 0 freq_list \"$f\")\" = OK || exit 41; if test \"$(w set_network 0 scan_freq \"$f\")\" != OK;then w set_network 0 freq_list 2412 >/dev/null;exit 42;fi;echo OBS=CHANGES:RAM;else echo OBS=BUSY_PRESERVE;fi; for k in freq_list scan_freq;do echo OBS=$k:$(w get_network 0 \"$k\"|xargs|tr ' ' .);done","wpa_cli -i wlan0 status|grep -E '^(freq|wpa_state|key_mgmt|pairwise_cipher)='|sed 's/^/OBS=/';echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=LEASE:$(ls /run/systemd/netif/leases |wc -l);echo OBS=PROFILEMODE:$(stat -c %a /etc/wpa_supplicant/wpa_supplicant-wlan0.conf)"]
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

ACM 원본은 WSL 전용 e850-platform-obs- 이름으로 보존했다. 순서대로 88ebd62f5ff8.json 34e4f01f23fd51aa8f72e023d0614eb53c8ed0b49d9df289b3d9becae20ed5bf, fd81a01d0121.json 26e612719ae8bf66b655eac0789a78d8e579c81851fdbfc843bf1bbe96f9a880, 6dbeb90c497d.json dd15a9f37283e13329b78924b7f73bbdd7efa329a01ae41655ac022a042ba011, b3c7b566eeb7.json bf6161edd2705f5f3ec22d8c7d156dd29180dd3bf32766d9889704c208ef4592, 7b49c00090c5.json 6ec7bc4834e43d1ec746d83a2d88832007bd4c47e45a1950589cc78572b0a023. SSH 최초 조회가 시간 초과되어 e850-retrieve-err-drf8z585에 보관했다. 타이밍과 Wi-Fi 상태는 COM12로 관측했다. 이전 뷰어의 마지막 세션 종료 시각과 다음 자동 연결 프로세스 1개를 구분했다.

**10:49 KST** RAM에서 채널을 넓힌 뒤 349.979초 EAP, 350.001초 연결, 355.067초 DHCP. 2432 MHz −58 dBm. 이미 실패한 DNS부터 원격 종속 서비스를 현장 복구했다. Windows 시작 프로그램에서 자동 Xfce 1개 응답 및 SSH, 3센서·8 CPU와 부팅 원본 0~2021 일치. 아직 독립 POWER 통과가 아니다. 새 DNS f2e4a555…의 networkd 252 wlan0:routable --ipv4 실제 준비 확인. 권한이 없는 일반 SSH 파일 조회와 root 소유권을 구분했다. WSL 가상 프로필 1+6, 디렉터리 교환·복귀와 가드 거부, systemd-analyze verify 통과. 26개 전송 줄 최대 915 B. 실물 사전 검사 e854a295… 예정.

**10:49 KST** 실물 DEPLOY_READY 2908, 최고 49°C. 전원 조작 전에 e854a295…의 switch 분기에서 이번에 검증한 3센서 부팅본·무선 주파수·네트워크 준비 대기를 적용한다. e850-platform-obs-c266b6630317.json 701663a670a597275e69adf0ab45dddb10564c3858ac82b275aec6d9fa881424. 기존 커널 원본과 2021번까지 대조한 뒤 2908번까지 연속 판정. DNS 및 프로필 이전 파일은 보드 root만 접근할 수 있는 보존 디렉터리로 복사한다. 교환 후 기본 경로가 b6609ba6…이며 별도 경로가 bf3c887b…인지 확인한다. 기존 환경변수와 DTB는 유지한다.

**10:50 KST** 1798db48… 적용 완료. switch에서 NETWORK_CONFIG_OK 2회와 DC_DEFAULT_OK 2909, 최고 50°C, p24 오류 0, running, carrier 1. 기본 initramfs b6609ba6…와 보존본 bf3c887b…, DNS f2e4a555… 대조. UART에서 정상 종료가 확인되기 전 DC·USB 분리 금지. e850-platform-obs-314152b137a1.json 43a90e8ffa928e5b1d6df35a1b7f34a21bd61e9773083adf67f19011e50fd8d3. root 전용 /var/backups/e850-remote-1798db48/에 기존 네트워크 두 파일 보존. 자격증명은 외부 전송하지 않는다. 복구 시 기존 U-Boot의 정상 항목과 동일한 방식으로 /boot/e850-early-b6609ba6/에서 bf3c887b… 복구본을 일회 읽어 검증하고 전환 전후 해시가 맞을 때만 역교환한다. 종료 관측 코드는 기존 수신 전용 분기와 새 부팅 ID를 대조했다. c76bc4ea… UART 송신 0, COM12 최대 728 B dry. 정상 종료 요청은 이 시점에서 미실시다.

### 새로 성립한 인증과 DHCP에서만 접근 서비스 복구

WSL Ubuntu · SHA256 `ca4779265699ac8bd4176a1c0c85c388b7cfdf2b7b8abd658e7ecc69bb706822`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","a=$(wpa_cli -i wlan0 status);echo \"$a\"|grep -E '^(freq|wpa_state|key_mgmt|pairwise_cipher)='|sed 's/^/OBS=/';echo OBS=LEASE:$(ls /run/systemd/netif/leases |wc -l);echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=QUALITY:$(wpa_cli -i wlan0 signal_poll|grep -E '^(RSSI|FREQUENCY|LINKSPEED)='|xargs|tr ' ' .);echo OBS=BOOTSHA:$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -c1-64)","a=$(wpa_cli -i wlan0 status);k=$(cat /sys/class/net/wlan0/ifindex);if echo \"$a\"|grep -qx 'wpa_state=COMPLETED' && echo \"$a\"|grep -qx 'pairwise_cipher=CCMP' && echo \"$a\"|grep -Eq '^key_mgmt=(WPA2/IEEE 802\\.1X/EAP|WPA2-EAP)$' && test -f \"/run/systemd/netif/leases/$k\" && systemctl is-failed --quiet e850-remote-dns && ! systemctl is-active --quiet e850-access;then systemctl --no-block start e850-access.service; echo OBS=AUTH_ACCESS_REQUEST;else echo OBS=NO_START;fi","journalctl -b -u wpa_supplicant@wlan0 -u systemd-networkd -o short-monotonic --no-pager |sed -nE 's/^\\[ *([0-9.]+)\\].*(CTRL-EVENT-EAP-SUCCESS|CTRL-EVENT-CONNECTED|CTRL-EVENT-ASSOC-REJECT|CTRL-EVENT-EAP-FAILURE|DHCPv4 address|CTRL-EVENT-DISCONNECTED).*/OBS=TIME:\\1:\\2/p'|tr ' ' _|tail -10;echo OBS=SZ:$(df -Pk /boot|awk 'END{print $4}');echo OBS=STATUS:$(systemctl is-active e850-remote-dns e850-tailscaled e850-access |xargs|tr ' ' .)"]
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

### networkd 지원 및 배포 경로 점검

WSL Ubuntu · SHA256 `7d6527d37b87b7b76c4afc21cdaec61efe6dde825ee6c67c0da674566414cc66`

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
print(ssh('''set -eu
test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a
systemctl --version | head -1
w=/lib/systemd/systemd-networkd-wait-online
test -x "$w"
"$w" --help|grep -E 'ipv4|interface=|timeout='
sha256sum "$w"
stat -c "%a %u %g %h" /usr/local/libexec/e850-wlan-boot.py /opt/e850-remote/e850-dhcp-dns.py /etc/systemd/system/e850-remote-dns.service /etc/wpa_supplicant /etc/systemd/system
systemctl show e850-remote-dns.service -p DropInPaths -p ActiveState -p SubState
systemctl show e850-wifi -p ActiveState -p SubState
test ! -e /etc/systemd/system/e850-remote-dns.service.d || echo PRESENT
timeout 6 "$w" --interface=wlan0:routable --ipv4 --timeout=4 -q && echo READY || echo WAIT_FAILED
cat /sys/class/net/wlan0/operstate /sys/class/net/wlan0/carrier
systemctl is-enabled e850-access e850-tailscaled
df -Pk / |tail -1|awk '{print $4}'
''').decode())
PY
```

### 일반 계정의 접근 권한과 준비 명령 분리

WSL Ubuntu · SHA256 `85776591c12150153c84475ed920292f1d620e24a64e1dc445aa8c7f8b616435`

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
 if r.stderr:print('diagnostic',len(r.stderr),[x for x in ('Permission denied','No such file','unrecognized option','Unknown operation','Failed') if x in r.stderr.decode(errors='replace')])
 return r.stdout
print(ssh('''set -eu
test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a
systemctl --version | head -1
w=/lib/systemd/systemd-networkd-wait-online
test -x "$w"
"$w" --help|grep -E 'ipv4|interface=|timeout='
sha256sum "$w"
stat -c "%a %u %g %h" /usr/local/libexec/e850-wlan-boot.py /opt/e850-remote/e850-dhcp-dns.py /etc/systemd/system/e850-remote-dns.service /etc/wpa_supplicant /etc/systemd/system || :
systemctl show e850-remote-dns.service -p DropInPaths -p ActiveState -p SubState || :
systemctl show e850-wifi -p ActiveState -p SubState
test ! -e /etc/systemd/system/e850-remote-dns.service.d || echo PRESENT
timeout 6 "$w" --interface=wlan0:routable --ipv4 --timeout=4 -q && echo READY || echo WAIT_FAILED
cat /sys/class/net/wlan0/operstate /sys/class/net/wlan0/carrier
systemctl is-enabled e850-access e850-tailscaled
df -Pk / |tail -1|awk '{print $4}'
''').decode())
PY
```

### 개인 프로필의 메타데이터와 networkd 대조

WSL Ubuntu · SHA256 `d6c15c9968fcc8b1956ee7c0b5897ccda40060212b115e91a943ee49bed2a40d`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","python3 -I -c 'from pathlib import Path as P;import os;p=P(\"/etc/wpa_supplicant/wpa_supplicant-wlan0.conf\");b=p.read_bytes().splitlines();print(\"OBS=PROFILE:\",p.stat().st_uid,p.stat().st_mode&511,p.stat().st_nlink,len(os.listxattr(p)),int(p.resolve()==p),sum(x==b\"scan_freq=2412\" for x in b),sum(x==b\"freq_list=2412\" for x in b),sum(x==b\"network={\" for x in b),sep=\":\");print(\"OBS=RING:\"+os.read(os.open(\"/dev/kmsg\",os.O_RDONLY|os.O_NONBLOCK),65536).split(b\",\")[1].decode())'","for q in /etc/wpa_supplicant /etc/systemd/system /var/backups /etc/systemd/system/e850-remote-dns.service /usr/local/libexec/e850-wlan-boot.py;do echo OBS=ATTR:$q:$(stat -c %u.%g.%a.%h \"$q\");done;echo OBS=STATUS:$(systemctl is-system-running);echo OBS=DISK:$(df -Pk /|awk 'END{print $4}');echo OBS=SENSOR:$(test -e /run/e850-camera/latest && echo busy || echo idle);echo OBS=TLS:$(systemctl is-active e850-access)","timeout 6 /lib/systemd/systemd-networkd-wait-online --interface=wlan0:routable --ipv4 --timeout=0 -q && echo OBS=NETWORKD_OK;echo OBS=FAIL:$(systemctl --failed --no-legend |wc -l);echo OBS=UNIT:$(systemctl show e850-camera@e850 -p MainPID -p ActiveEnterTimestampMonotonic -p NRestarts |xargs|tr ' ' .);echo OBS=U:$(cut -d. -f1 /proc/uptime);echo OBS=MEM:$(awk '/MemAvailable/ {print $2}' /proc/meminfo)"]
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

### 가상 프로필과 이전 구성 복귀 및 systemd 문법 확인

WSL Ubuntu · SHA256 `f0e4790c2f86be610173d021ed9ef8610bbbc9dcd4b95af0cbede2f491de9786`

```bash
set -eu
python3 -I - <<'PY'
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
dns=P('tools/desktop/e850-remote-dns.service').read_bytes()
assert sha(dns)=='f2e4a5558385d5f3cd4751312f479bc10281b486d03ccd914622f36c5bf559b5'
pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','1a94f3feecb9351a8e557abf8fa6022bc370ce271dc1c92d3efa77af61897056')
pr=once(pr,'self.last>1993','self.last>2021')
pr=once(pr,"sys.argv[1]=='onsite-off' and sys.argv[2]","sys.argv[1] in ('check','switch','off') and sys.argv[2]")
pr=pr.replace("sys.argv[1]=='onsite-off' else","sys.argv[1] in ('check','switch','off') else")
pr=once(pr,"'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')","(THERMAL if sys.argv[1]=='off' else DEST)['trial-initramfs.cpio.gz'])")
pr=once(pr,'  pair_inventory(peer,DEST,0o755,dev)',"""  pair_inventory(peer,THERMAL if switched else DEST,0o755,dev)
  guard()
  pair_inventory(early,DEST if switched else THERMAL,0o755,dev)""")
pr=once(pr," both()\n guard()\n idle()\n drain()\n need(sys.argv[1]=='onsite-off','not normal')",""" stage=sys.argv[1]
 early=P('/boot/e850-early-b6609ba6')
 switched=stage=='off'
 both()
 network(stage,guard)
 idle()
 guard()
 if stage=='check':
  print('DEPLOY_READY',mon.last,mon.peak,flush=True)
  return
 if stage=='switch':
  both()
  do_switch(parent,peer,early,guard,idle,drain)
  switched=True
  both()
  network('off',guard)
  print('DC_DEFAULT_OK',mon.last,mon.peak,flush=True)
  return
 need(stage=='off','not normal')
 both()
 guard()
 idle()
 drain()""")
add="THERMAL="+repr(thermal)+"\nDNS="+repr(dns)+"\nFREQ='2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462'\n"+"def wifi_ready():\n s.run(['/lib/systemd/systemd-networkd-wait-online','--interface=wlan0:routable','--ipv4','--timeout=4','-q'],check=True,timeout=7)\n w=lambda *a:cmd('/usr/sbin/wpa_cli','-i','wlan0',*a)\n a=w('status').splitlines()\n need('wpa_state=COMPLETED' in a and 'pairwise_cipher=CCMP' in a and any(k in a for k in ('key_mgmt=WPA2/IEEE 802.1X/EAP','key_mgmt=WPA2-EAP')),'security')\n for k in ('scan_freq','freq_list'):need(w('get_network','0',k).split()==FREQ.split(),'RAM profile')\n need(read('/sys/class/net/wlan0/carrier')=='1' and cmd('systemctl','is-active','e850-remote-dns')=='active','wlan')\n need(not cmd('systemctl','show','e850-remote-dns','--value','-p','DropInPaths'),'DNS overrides')\n need(sha(P('/lib/systemd/systemd-networkd-wait-online').read_bytes())=='75f35c99b7a7e4156089d7084c290563d4534b3376feea8a82ea19b7e7525f97','networkd')\n need(sha(P('/opt/e850-remote/e850-dhcp-dns.py').read_bytes())=='60cebf0efdfb0e3e6f2abd069a5737b27bf83473982e1221f9f1440e08b687be','resolver')\n need(sha(P('/usr/local/libexec/e850-wlan-boot.py').read_bytes())=='07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074','driver guard')\n need(os.access('/usr/bin/timeout',os.X_OK),'timeout')\ndef profile(data):\n a=data.splitlines(keepends=True)\n need(a.count(b'network={\\n')==1 and a.count(b'key_mgmt=WPA-EAP\\n')==1 and a.count(b'pairwise=CCMP\\n')==1 and a.count(b'eap=TTLS\\n')==1 and a.count(b'update_config=0\\n')==1,'profile format')\n for key in (b'scan_freq=',b'freq_list='):\n  mask=[i for i,v in enumerate(a) if v.lstrip().startswith(key)]\n  need(len(mask)==1 and a[mask[0]]==key+b'2412\\n','frequency baseline')\n  a[mask[0]]=key+FREQ.encode()+b'\\n'\n return b''.join(a)\ndef local_file(p,mode):\n q=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISREG(q.st_mode) and (q.st_uid,q.st_gid,q.st_nlink,q.st_mode&0o7777)==(0,0,1,mode) and not os.listxattr(p) and 0<q.st_size<16384,'file type '+p.name)\n return p.read_bytes()\ndef synced(p):\n fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_DIRECTORY)\n try:os.fsync(fd)\n finally:os.close(fd)\ndef create(p,b,mode):\n fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)\n with os.fdopen(fd,'wb') as f:\n  os.fchmod(fd,mode);f.write(b);f.flush();os.fsync(fd)\n synced(p.parent)\n need(local_file(p,mode)==b,'readback')\ndef network(stage,guard):\n wifi_ready()\n cfg=P('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf')\n unit=P('/etc/systemd/system/e850-remote-dns.service')\n back=P('/var/backups/e850-remote-1798db48')\n for d in (cfg.parent,unit.parent,back.parent):\n  q=d.lstat()\n  need(d.is_dir() and d.resolve(strict=True)==d and (q.st_uid,q.st_gid,q.st_mode&0o7777)==(0,0,0o755),'parent')\n after=stage=='off'\n if after:\n  need(back.is_dir() and back.resolve(strict=True)==back and back.stat().st_uid==0 and back.stat().st_mode&0o7777==0o700,'backup')\n else:need(not os.path.lexists(back),'backup exists')\n src=local_file(back/cfg.name if after else cfg,0o600)\n old=local_file(back/unit.name if after else unit,0o644)\n need(sha(old)=='a177f9ec242660979e2d9b467f51264bb2fc7e041a7b975541109006b49fc506','DNS baseline')\n values=[(unit,old,DNS,0o644),(cfg,src,profile(src),0o600)]\n guard()\n if stage=='check':return\n if stage=='switch':\n  back.mkdir(mode=0o700);back.chmod(0o700);synced(back.parent)\n  for p,b,new,mode in values:create(back/p.name,b,mode)\n  for p,b,new,mode in values:\n   guard()\n   tmp=p.with_name('.'+p.name+'.e850-1798db48')\n   create(tmp,new,mode)\n   need(local_file(p,mode)==b,'concurrent change')\n   os.replace(tmp,p);synced(p.parent)\n  s.run(['systemctl','daemon-reload'],check=True,timeout=15)\n for p,b,new,mode in values:\n  need(local_file(p,mode)==new and local_file(back/p.name,mode)==b,'network readback')\n need('wlan0:routable' in cmd('systemctl','show','e850-remote-dns','--value','-p','ExecStartPre') and cmd('systemctl','show','e850-remote-dns','--value','-p','TimeoutStartUSec')=='infinity','networkd binding')\n wifi_ready();guard()\n print('NETWORK_CONFIG_OK',flush=True)\n"
add+="\ndef do_switch(parent,active,peer,guard,idle,drain):\n import ctypes\n"+c['ctx']['switch']+"\n"
pr=once(pr,'def main(limit):',add+'def main(limit):')
assert pr.count("s.run(['systemctl','poweroff']")==pr.count('need(exchange(')==1 and 'onsite-off' not in pr
compile(pr,'deploy','exec')

import tempfile,types
scope={'__name__':'check'}
exec(pr,scope)
synthetic=b'update_config=0\nnetwork={\nkey_mgmt=WPA-EAP\npairwise=CCMP\neap=TTLS\nscan_freq=2412\nfreq_list=2412\n}\n'
out=scope['profile'](synthetic)
assert out.replace(b'2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462',b'2412')==synthetic
for data in (out,synthetic*2,synthetic.replace(b'TTLS',b'x'),synthetic+b'freq_list=2412\n',synthetic.replace(b'2412',b'5300'),synthetic.replace(b'update_config=0',b'update_config=1')):
 try:scope['profile'](data)
 except RuntimeError:pass
 else:raise AssertionError('invalid input')
with tempfile.TemporaryDirectory() as t:
 d=P(t);a=d/'old';b=d/'new';a.mkdir();b.mkdir()
 (a/'a').write_text('first');(b/'b').write_text('second')
 def fail():raise RuntimeError('guard')
 def ok():pass
 try:scope['do_switch'](d,a,b,fail,ok,ok)
 except RuntimeError:pass
 else:raise AssertionError('no failure')
 assert (a/'a').is_file()
 for v in (b,a):
  scope['do_switch'](d,a,b,ok,ok,ok)
  assert (v/'a').is_file()
 unit=(d/'e850-wifi.service');unit.write_text('[Service]\nType=oneshot\nExecStart=/bin/true\n')
 (d/'e850-remote-dns.service').write_bytes(dns)
 sp.run(['systemd-analyze','verify',str(unit),str(d/'e850-remote-dns.service')],check=True)
x=P('tools/desktop/install-remote.py').read_text()
assert sha(dns) in x
compile(x,'install','exec')
print('NETWORK 1+6 EXCHANGE 2+1 SYSTEMD_OK',sha(pr.encode()))
PY
```

### 다음 기본 기동본과 원격 설정 사전 검사

WSL Ubuntu · SHA256 `a836502c68844ab37bce2e16d633c44f9ff71fe8640de57727e69e8517ab611e`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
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
dns=P('tools/desktop/e850-remote-dns.service').read_bytes()
assert sha(dns)=='f2e4a5558385d5f3cd4751312f479bc10281b486d03ccd914622f36c5bf559b5'
pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','1a94f3feecb9351a8e557abf8fa6022bc370ce271dc1c92d3efa77af61897056')
pr=once(pr,'self.last>1993','self.last>2021')
pr=once(pr,"sys.argv[1]=='onsite-off' and sys.argv[2]","sys.argv[1] in ('check','switch','off') and sys.argv[2]")
pr=pr.replace("sys.argv[1]=='onsite-off' else","sys.argv[1] in ('check','switch','off') else")
pr=once(pr,"'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')","(THERMAL if sys.argv[1]=='off' else DEST)['trial-initramfs.cpio.gz'])")
pr=once(pr,'  pair_inventory(peer,DEST,0o755,dev)',"""  pair_inventory(peer,THERMAL if switched else DEST,0o755,dev)
  guard()
  pair_inventory(early,DEST if switched else THERMAL,0o755,dev)""")
pr=once(pr," both()\n guard()\n idle()\n drain()\n need(sys.argv[1]=='onsite-off','not normal')",""" stage=sys.argv[1]
 early=P('/boot/e850-early-b6609ba6')
 switched=stage=='off'
 both()
 network(stage,guard)
 idle()
 guard()
 if stage=='check':
  print('DEPLOY_READY',mon.last,mon.peak,flush=True)
  return
 if stage=='switch':
  both()
  do_switch(parent,peer,early,guard,idle,drain)
  switched=True
  both()
  network('off',guard)
  print('DC_DEFAULT_OK',mon.last,mon.peak,flush=True)
  return
 need(stage=='off','not normal')
 both()
 guard()
 idle()
 drain()""")
add="THERMAL="+repr(thermal)+"\nDNS="+repr(dns)+"\nFREQ='2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462'\n"+"def wifi_ready():\n s.run(['/lib/systemd/systemd-networkd-wait-online','--interface=wlan0:routable','--ipv4','--timeout=4','-q'],check=True,timeout=7)\n w=lambda *a:cmd('/usr/sbin/wpa_cli','-i','wlan0',*a)\n a=w('status').splitlines()\n need('wpa_state=COMPLETED' in a and 'pairwise_cipher=CCMP' in a and any(k in a for k in ('key_mgmt=WPA2/IEEE 802.1X/EAP','key_mgmt=WPA2-EAP')),'security')\n for k in ('scan_freq','freq_list'):need(w('get_network','0',k).split()==FREQ.split(),'RAM profile')\n need(read('/sys/class/net/wlan0/carrier')=='1' and cmd('systemctl','is-active','e850-remote-dns')=='active','wlan')\n need(not cmd('systemctl','show','e850-remote-dns','--value','-p','DropInPaths'),'DNS overrides')\n need(sha(P('/lib/systemd/systemd-networkd-wait-online').read_bytes())=='75f35c99b7a7e4156089d7084c290563d4534b3376feea8a82ea19b7e7525f97','networkd')\n need(sha(P('/opt/e850-remote/e850-dhcp-dns.py').read_bytes())=='60cebf0efdfb0e3e6f2abd069a5737b27bf83473982e1221f9f1440e08b687be','resolver')\n need(sha(P('/usr/local/libexec/e850-wlan-boot.py').read_bytes())=='07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074','driver guard')\n need(os.access('/usr/bin/timeout',os.X_OK),'timeout')\ndef profile(data):\n a=data.splitlines(keepends=True)\n need(a.count(b'network={\\n')==1 and a.count(b'key_mgmt=WPA-EAP\\n')==1 and a.count(b'pairwise=CCMP\\n')==1 and a.count(b'eap=TTLS\\n')==1 and a.count(b'update_config=0\\n')==1,'profile format')\n for key in (b'scan_freq=',b'freq_list='):\n  mask=[i for i,v in enumerate(a) if v.lstrip().startswith(key)]\n  need(len(mask)==1 and a[mask[0]]==key+b'2412\\n','frequency baseline')\n  a[mask[0]]=key+FREQ.encode()+b'\\n'\n return b''.join(a)\ndef local_file(p,mode):\n q=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISREG(q.st_mode) and (q.st_uid,q.st_gid,q.st_nlink,q.st_mode&0o7777)==(0,0,1,mode) and not os.listxattr(p) and 0<q.st_size<16384,'file type '+p.name)\n return p.read_bytes()\ndef synced(p):\n fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_DIRECTORY)\n try:os.fsync(fd)\n finally:os.close(fd)\ndef create(p,b,mode):\n fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)\n with os.fdopen(fd,'wb') as f:\n  os.fchmod(fd,mode);f.write(b);f.flush();os.fsync(fd)\n synced(p.parent)\n need(local_file(p,mode)==b,'readback')\ndef network(stage,guard):\n wifi_ready()\n cfg=P('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf')\n unit=P('/etc/systemd/system/e850-remote-dns.service')\n back=P('/var/backups/e850-remote-1798db48')\n for d in (cfg.parent,unit.parent,back.parent):\n  q=d.lstat()\n  need(d.is_dir() and d.resolve(strict=True)==d and (q.st_uid,q.st_gid,q.st_mode&0o7777)==(0,0,0o755),'parent')\n after=stage=='off'\n if after:\n  need(back.is_dir() and back.resolve(strict=True)==back and back.stat().st_uid==0 and back.stat().st_mode&0o7777==0o700,'backup')\n else:need(not os.path.lexists(back),'backup exists')\n src=local_file(back/cfg.name if after else cfg,0o600)\n old=local_file(back/unit.name if after else unit,0o644)\n need(sha(old)=='a177f9ec242660979e2d9b467f51264bb2fc7e041a7b975541109006b49fc506','DNS baseline')\n values=[(unit,old,DNS,0o644),(cfg,src,profile(src),0o600)]\n guard()\n if stage=='check':return\n if stage=='switch':\n  back.mkdir(mode=0o700);back.chmod(0o700);synced(back.parent)\n  for p,b,new,mode in values:create(back/p.name,b,mode)\n  for p,b,new,mode in values:\n   guard()\n   tmp=p.with_name('.'+p.name+'.e850-1798db48')\n   create(tmp,new,mode)\n   need(local_file(p,mode)==b,'concurrent change')\n   os.replace(tmp,p);synced(p.parent)\n  s.run(['systemctl','daemon-reload'],check=True,timeout=15)\n for p,b,new,mode in values:\n  need(local_file(p,mode)==new and local_file(back/p.name,mode)==b,'network readback')\n need('wlan0:routable' in cmd('systemctl','show','e850-remote-dns','--value','-p','ExecStartPre') and cmd('systemctl','show','e850-remote-dns','--value','-p','TimeoutStartUSec')=='infinity','networkd binding')\n wifi_ready();guard()\n print('NETWORK_CONFIG_OK',flush=True)\n"
add+="\ndef do_switch(parent,active,peer,guard,idle,drain):\n import ctypes\n"+c['ctx']['switch']+"\n"
pr=once(pr,'def main(limit):',add+'def main(limit):')
assert pr.count("s.run(['systemctl','poweroff']")==pr.count('need(exchange(')==1 and 'onsite-off' not in pr
compile(pr,'deploy','exec')

code=pr
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
stage='/run/e850-dcenv-'+token
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --collect --unit=e850-dcenv-{token} --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply check 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
print('CHECK_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
extra.append(f'for i in $(seq 1 82);do systemctl is-active --quiet e850-dcenv-{token} || break; sleep .25;done; tail -n 10 {stage}/log|sed -E "s/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/" ;echo OBS=END:$(systemctl show -p Result --value e850-dcenv-{token} || true)')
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

### 기본 기동본과 원격 설정 전환 및 대조

WSL Ubuntu · SHA256 `ab731e8d2c86c46296676e5e6d94d6220d0785c59f75627d51cf5d5b2414e50e`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","test \"$(sha256sum /run/e850-dcenv-c266b6630317/apply|cut -c1-64)\" = e854a295d1ed4b1bcf119c7f697b05b5d0eff8148e4840a943c60c438950c3ec && grep -q \"^DEPLOY_READY \" /run/e850-dcenv-c266b6630317/log && test ! -e /run/e850-dcenv-c266b6630317/switchlog && systemd-run -q --collect --unit=e850-switch-c266b6630317 --property=RuntimeMaxSec=150 --property=SendSIGKILL=no --property=StandardOutput=append:/run/e850-dcenv-c266b6630317/switchlog --property=StandardError=inherit /usr/bin/python3 -I /run/e850-dcenv-c266b6630317/apply switch 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))","for i in $(seq 1 47);do systemctl is-active --quiet e850-switch-c266b6630317 || break;sleep .25;done;tail -n 12 /run/e850-dcenv-c266b6630317/switchlog|sed -E \"s/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/\"","echo OBS=ROOT:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=DNS:$(sha256sum /etc/systemd/system/e850-remote-dns.service |cut -c1-64);for n in e850-early-b6609ba6 e850-r3-tmu-trial;do echo OBS=PAIR:$n:$(sha256sum /boot/$n/trial-initramfs.cpio.gz |cut -c1-64);done;echo OBS=STATUS:$(systemctl is-system-running);echo OBS=CARRIER:$(cat /sys/class/net/wlan0/carrier)"]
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

### 기존 UART 종료 검사의 대상 연결 확인

WSL Ubuntu · SHA256 `bdc4109ad294b2509af83ccb05102c0641db6da70b064db7373cc575a6538d7f`

```bash
python3 -I - <<'DRY'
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
dns=P('tools/desktop/e850-remote-dns.service').read_bytes()
assert sha(dns)=='f2e4a5558385d5f3cd4751312f479bc10281b486d03ccd914622f36c5bf559b5'
pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','1a94f3feecb9351a8e557abf8fa6022bc370ce271dc1c92d3efa77af61897056')
pr=once(pr,'self.last>1993','self.last>2021')
pr=once(pr,"sys.argv[1]=='onsite-off' and sys.argv[2]","sys.argv[1] in ('check','switch','off') and sys.argv[2]")
pr=pr.replace("sys.argv[1]=='onsite-off' else","sys.argv[1] in ('check','switch','off') else")
pr=once(pr,"'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')","(THERMAL if sys.argv[1]=='off' else DEST)['trial-initramfs.cpio.gz'])")
pr=once(pr,'  pair_inventory(peer,DEST,0o755,dev)',"""  pair_inventory(peer,THERMAL if switched else DEST,0o755,dev)
  guard()
  pair_inventory(early,DEST if switched else THERMAL,0o755,dev)""")
pr=once(pr," both()\n guard()\n idle()\n drain()\n need(sys.argv[1]=='onsite-off','not normal')",""" stage=sys.argv[1]
 early=P('/boot/e850-early-b6609ba6')
 switched=stage=='off'
 both()
 network(stage,guard)
 idle()
 guard()
 if stage=='check':
  print('DEPLOY_READY',mon.last,mon.peak,flush=True)
  return
 if stage=='switch':
  both()
  do_switch(parent,peer,early,guard,idle,drain)
  switched=True
  both()
  network('off',guard)
  print('DC_DEFAULT_OK',mon.last,mon.peak,flush=True)
  return
 need(stage=='off','not normal')
 both()
 guard()
 idle()
 drain()""")
add="THERMAL="+repr(thermal)+"\nDNS="+repr(dns)+"\nFREQ='2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462'\n"+"def wifi_ready():\n s.run(['/lib/systemd/systemd-networkd-wait-online','--interface=wlan0:routable','--ipv4','--timeout=4','-q'],check=True,timeout=7)\n w=lambda *a:cmd('/usr/sbin/wpa_cli','-i','wlan0',*a)\n a=w('status').splitlines()\n need('wpa_state=COMPLETED' in a and 'pairwise_cipher=CCMP' in a and any(k in a for k in ('key_mgmt=WPA2/IEEE 802.1X/EAP','key_mgmt=WPA2-EAP')),'security')\n for k in ('scan_freq','freq_list'):need(w('get_network','0',k).split()==FREQ.split(),'RAM profile')\n need(read('/sys/class/net/wlan0/carrier')=='1' and cmd('systemctl','is-active','e850-remote-dns')=='active','wlan')\n need(not cmd('systemctl','show','e850-remote-dns','--value','-p','DropInPaths'),'DNS overrides')\n need(sha(P('/lib/systemd/systemd-networkd-wait-online').read_bytes())=='75f35c99b7a7e4156089d7084c290563d4534b3376feea8a82ea19b7e7525f97','networkd')\n need(sha(P('/opt/e850-remote/e850-dhcp-dns.py').read_bytes())=='60cebf0efdfb0e3e6f2abd069a5737b27bf83473982e1221f9f1440e08b687be','resolver')\n need(sha(P('/usr/local/libexec/e850-wlan-boot.py').read_bytes())=='07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074','driver guard')\n need(os.access('/usr/bin/timeout',os.X_OK),'timeout')\ndef profile(data):\n a=data.splitlines(keepends=True)\n need(a.count(b'network={\\n')==1 and a.count(b'key_mgmt=WPA-EAP\\n')==1 and a.count(b'pairwise=CCMP\\n')==1 and a.count(b'eap=TTLS\\n')==1 and a.count(b'update_config=0\\n')==1,'profile format')\n for key in (b'scan_freq=',b'freq_list='):\n  mask=[i for i,v in enumerate(a) if v.lstrip().startswith(key)]\n  need(len(mask)==1 and a[mask[0]]==key+b'2412\\n','frequency baseline')\n  a[mask[0]]=key+FREQ.encode()+b'\\n'\n return b''.join(a)\ndef local_file(p,mode):\n q=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISREG(q.st_mode) and (q.st_uid,q.st_gid,q.st_nlink,q.st_mode&0o7777)==(0,0,1,mode) and not os.listxattr(p) and 0<q.st_size<16384,'file type '+p.name)\n return p.read_bytes()\ndef synced(p):\n fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_DIRECTORY)\n try:os.fsync(fd)\n finally:os.close(fd)\ndef create(p,b,mode):\n fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)\n with os.fdopen(fd,'wb') as f:\n  os.fchmod(fd,mode);f.write(b);f.flush();os.fsync(fd)\n synced(p.parent)\n need(local_file(p,mode)==b,'readback')\ndef network(stage,guard):\n wifi_ready()\n cfg=P('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf')\n unit=P('/etc/systemd/system/e850-remote-dns.service')\n back=P('/var/backups/e850-remote-1798db48')\n for d in (cfg.parent,unit.parent,back.parent):\n  q=d.lstat()\n  need(d.is_dir() and d.resolve(strict=True)==d and (q.st_uid,q.st_gid,q.st_mode&0o7777)==(0,0,0o755),'parent')\n after=stage=='off'\n if after:\n  need(back.is_dir() and back.resolve(strict=True)==back and back.stat().st_uid==0 and back.stat().st_mode&0o7777==0o700,'backup')\n else:need(not os.path.lexists(back),'backup exists')\n src=local_file(back/cfg.name if after else cfg,0o600)\n old=local_file(back/unit.name if after else unit,0o644)\n need(sha(old)=='a177f9ec242660979e2d9b467f51264bb2fc7e041a7b975541109006b49fc506','DNS baseline')\n values=[(unit,old,DNS,0o644),(cfg,src,profile(src),0o600)]\n guard()\n if stage=='check':return\n if stage=='switch':\n  back.mkdir(mode=0o700);back.chmod(0o700);synced(back.parent)\n  for p,b,new,mode in values:create(back/p.name,b,mode)\n  for p,b,new,mode in values:\n   guard()\n   tmp=p.with_name('.'+p.name+'.e850-1798db48')\n   create(tmp,new,mode)\n   need(local_file(p,mode)==b,'concurrent change')\n   os.replace(tmp,p);synced(p.parent)\n  s.run(['systemctl','daemon-reload'],check=True,timeout=15)\n for p,b,new,mode in values:\n  need(local_file(p,mode)==new and local_file(back/p.name,mode)==b,'network readback')\n need('wlan0:routable' in cmd('systemctl','show','e850-remote-dns','--value','-p','ExecStartPre') and cmd('systemctl','show','e850-remote-dns','--value','-p','TimeoutStartUSec')=='infinity','networkd binding')\n wifi_ready();guard()\n print('NETWORK_CONFIG_OK',flush=True)\n"
add+="\ndef do_switch(parent,active,peer,guard,idle,drain):\n import ctypes\n"+c['ctx']['switch']+"\n"
pr=once(pr,'def main(limit):',add+'def main(limit):')
assert pr.count("s.run(['systemctl','poweroff']")==pr.count('need(exchange(')==1 and 'onsite-off' not in pr
compile(pr,'deploy','exec')

wrapper="from pathlib import Path\nimport subprocess as sp,sys,re,time\nbody=r'''from pathlib import Path\nimport sys,runpy,inspect,re,hashlib\nns=runpy.run_path(sys.argv[1])\nf,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)\nz,promote,ins,x,mf,new,env=ctx\nt,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z\nbase,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x\nimport tempfile,types,contextlib,os\nfrom unittest.mock import patch\nprivate=Path.home()/'.local/share/e850-evidence'\ncandidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'\nentry=ns['acm_external_start']\ngate=ns['acm_window']\nimport zipfile,zlib\nassert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'\nbackup=private/'e850-pre-recovery-ai2ce9e8.zip'\nns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)\nwith zipfile.ZipFile(backup) as zf:\n assert zf.testzip() is None\n for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:\n  data=zf.read(n)\n  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)\nprint('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)\nassert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test \"${filesize}\" = 27684'\nassert 'saveenv' not in new['bootcmd']\nimport subprocess as sp,time\ng=ns['acm_external_start'].__globals__.copy()\nassert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\nst=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()\nassert ns['sha'](st.read_bytes())=='4fb16b368f80785eb1cf6ad0081a220fc13034f4e55d89c369c10375d6d8f58f'\nassert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'\nwin=sp.check_output(['wslpath','-w',st],text=True).strip()\nassert \"'\" not in win and '\"' not in win\nps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\\n\\n')[1].split('\\n')[1:7]\nassert '0198dab5' in ps[-1]\ncfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()\nassert cfg.endswith(r'\\E850Remote\\ssh_config') and '\\n' not in cfg\nresult=Path(tempfile.mkdtemp(dir=private,prefix='e850-ov-poweroff-'))\ndef known_frames(data):\n lines=data.splitlines(keepends=True)\n if len(lines)!=4 or not all(x.endswith(b'\\r\\n') for x in lines):return False\n expr=rb'^\\[ *\\d+\\.\\d+\\] \\[\\d+: +kworker/u16:\\d+: +\\d+\\] wlbt: (.*)\\r\\n$'\n parts=[re.fullmatch(expr,v) for v in lines]\n return all(parts) and [m[1] for m in parts]==[\n b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',\n b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',\n b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',\n b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']\ndef observed(data):\n if known_frames(data):return True\n if not data.endswith(b'\\r\\n'):return False\n history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()\n assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'\n for line in data.splitlines(keepends=True):\n  x=re.fullmatch(rb'\\[ *\\d+\\.\\d+\\] \\[\\d+: +kworker/u16:\\d+: +\\d+\\] (wlbt: slsi_rx_debug: WF_FW_INFO: \\|cpu PHY\\|id 0x203C\\|arg 0x00000003\\|count 1\\|timestamp) +\\d+\\|\\r\\n',line)\n  if not x or history.count(b';'+x[1])<2:return False\n return bool(data)\nsample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()\nassert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'\nframe=sample.split(b'recovery\\n',1)[1]\nassert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\\r\\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])\ndef quiet_check(log,offset,result,a,fd):\n if log.tell()!=offset:\n  log.flush()\n  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'\n  offset=log.tell()\n  a.read_uart(fd,3)\n  assert log.tell()==offset,'No quiet interval'\nrecord=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()\nassert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'\nraw=record.split(b'recovery\\n',1)[1]\nassert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])\ng['quiet_check']=quiet_check\nexec(f.once(inspect.getsource(entry),\"need(log.tell()==quiet,'UART still active before external start')\",\"quiet_check(log,quiet,result,a,fd)\"),g)\nentry=g['acm_external_start']\nwait_start=gate\nconsole=sys.stdout\ndef signal(msg):print(msg,file=console,flush=True)\nsignal('PRIVATE '+result.name)\ndef trigger(a,fd):\n check='set -eu; test \"$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)\" = 1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a; test -d /boot/e850-ov-ready-30f86673; cut -d. -f1 /proc/uptime'\n out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()\n assert len(out)==1\n limit=int(out[0])+100\n signal('FTDI_READY '+str(limit))\ndef boot(m,a,fd,new,resume,integration,plan,candidate):\n text=a.read_uart(fd,240,lambda v:cold.shutdown_evidence(v) or 'Kernel panic' in v)\n assert cold.shutdown_evidence(text) and 'Kernel panic' not in text and 'U-Boot 2026' not in text\n signal('ORDERLY_POWEROFF_OBSERVED')\nwith (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):\n assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger\n entry(f,ctx,candidate,result,receive_only=False)\nprint('OFF_EVIDENCE_PENDING',flush=True)'''\ncompile(body,'controller','exec')\nst=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()\nwin=sp.check_output(['wslpath','-w',st],text=True).strip()\nassert \"'\" not in win and '\"' not in win\ncmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]\nproc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)\nproc.stdin.write(body)\nproc.stdin.close()\nsent=False\nfor line in proc.stdout:\n print(line.strip(),flush=True)\n m=re.fullmatch(r'FTDI_READY (\\d+)',line.strip())\n if m:\n  assert not sent and proc.poll()==None\n  sent=True\n  limit=int(m[1])\n  job=\"set -e\\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \\\"VID_1D6B&PID_0104\\\" -and $_.FriendlyName -match \\\"\\\\(COM12\\\\)\\\" -and $_.Status -eq \\\"OK\\\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \\\"COM12\\\"){ \\\"ACM_NOT_READY\\\";exit 4 };\\\"ACM_READY\\\"'\\npython3 -I - pair live <<'PY'\\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\\nfrom pathlib import Path\\nos.umask(0o077)\\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\\nhelper,preflight,port=m['load']()\\ntoken=secrets.token_hex(6)\\nboot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'\\nassert re.fullmatch('[0-9a-f]{64}',boot)\\nguard='set -eu; test \\\"$(id -u)\\\" = 0 && test \\\"$(cat /proc/1/comm)\\\" = systemd && test \\\"$(tr -d \\\"\\\\\\\\n\\\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\\\" \\\" -f1)\\\" = '+boot+' && test \\\"$(cat /sys/class/udc/13600000.dwc3/state)\\\" = configured || exit 23; '\\nextra=[f'test \\\"$(sha256sum /run/e850-dcenv-c266b6630317/apply|cut -c1-64)\\\" = e854a295d1ed4b1bcf119c7f697b05b5d0eff8148e4840a943c60c438950c3ec && grep -q ^DC_DEFAULT_OK /run/e850-dcenv-c266b6630317/switchlog && systemd-run --unit=e850-dcoff-c266b6630317 --property=RuntimeMaxSec=130 --property=SendSIGKILL=no /usr/bin/python3 -I /run/e850-dcenv-c266b6630317/apply off 30f86673 {limit}']\\nlines=[];marks=[]\\nfor s in extra:\\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\\n marks.append(mark)\\n lines.append(\\\"( \\\"+guard+s+\\\" ); printf '\\\\\\\\n%s %s\\\\\\\\n' \\\"+mark+' \\\"$?\\\"')\\nfor line in lines:\\n assert len(line.encode())<=1000\\n subprocess.run(['bash','-n','-c',line],check=True)\\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\\\nx','bad=0'])\\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\\nif sys.argv[2]=='dry':sys.exit()\\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\\nres=preflight.parse(rc,stdout,count)\\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\\nres['rc']=rc\\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\\nprint(rc,res['steps'],*res['details'],sep='\\\\n')\\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\\nPY\"\n  job=job.replace('extra=[f', 'limit='+str(limit)+'\\nextra=[f')\n  assert proc.poll() is None and 0<limit<10**8\n  result=sp.run(['bash','-c',job],timeout=45)\n  print('CONTROL',result.returncode,flush=True)\nsys.exit(proc.wait())"
compile(wrapper,'wrapper','exec')
def at(n):
 return ast.literal_eval(next(x.value for x in ast.walk(ast.parse(wrapper)) if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==n))
body=at('body');job=at('job')
assert body==c['rx'].replace('31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a') and 'a.send(' not in body and 'a.command(' not in body
assert job.count(' off 30f86673')==1 and sha(pr.encode()) in job and '/run/e850-dcenv-c266b6630317/apply' in job and 'DC_DEFAULT_OK' in job and '1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a' in job
assert len([x for x in job.splitlines() if x.startswith('extra=[')])==1
compile(body,'poweroff','exec')
job=job.replace('extra=[f','limit=99999999\nextra=[f')
cmd='\n'.join(x for x in job.splitlines() if not x.startswith('powershell.exe')).replace('pair live','pair dry')
assert 'pair dry' in cmd and 'pair live' not in cmd
sp.run(['bash','-c',cmd],check=True)
print('RX_SHUTDOWN_ONLY',sha(body.encode()))
DRY
```

### 이번 부팅에서만 허용한 정상 종료와 UART 수신

WSL Ubuntu · SHA256 `87b4c0ec96e7202bd85215c5f45c5fb277d30a20871f701ae55db4d9ef490b7f`

```bash
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
import subprocess as sp,time
g=ns['acm_external_start'].__globals__.copy()
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert ns['sha'](st.read_bytes())=='4fb16b368f80785eb1cf6ad0081a220fc13034f4e55d89c369c10375d6d8f58f'
assert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-ov-poweroff-'))
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def observed(data):
 if known_frames(data):return True
 if not data.endswith(b'\r\n'):return False
 history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
 assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'
 for line in data.splitlines(keepends=True):
  x=re.fullmatch(rb'\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] (wlbt: slsi_rx_debug: WF_FW_INFO: \|cpu PHY\|id 0x203C\|arg 0x00000003\|count 1\|timestamp) +\d+\|\r\n',line)
  if not x or history.count(b';'+x[1])<2:return False
 return bool(data)
sample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()
assert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'
frame=sample.split(b'recovery\n',1)[1]
assert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\r\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])
g['quiet_check']=quiet_check
exec(f.once(inspect.getsource(entry),"need(log.tell()==quiet,'UART still active before external start')","quiet_check(log,quiet,result,a,fd)"),g)
entry=g['acm_external_start']
wait_start=gate
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a; test -d /boot/e850-ov-ready-30f86673; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+100
 signal('FTDI_READY '+str(limit))
def boot(m,a,fd,new,resume,integration,plan,candidate):
 text=a.read_uart(fd,240,lambda v:cold.shutdown_evidence(v) or 'Kernel panic' in v)
 assert cold.shutdown_evidence(text) and 'Kernel panic' not in text and 'U-Boot 2026' not in text
 signal('ORDERLY_POWEROFF_OBSERVED')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('OFF_EVIDENCE_PENDING',flush=True)'''
compile(body,'controller','exec')
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nextra=[f'test \"$(sha256sum /run/e850-dcenv-c266b6630317/apply|cut -c1-64)\" = e854a295d1ed4b1bcf119c7f697b05b5d0eff8148e4840a943c60c438950c3ec && grep -q ^DC_DEFAULT_OK /run/e850-dcenv-c266b6630317/switchlog && systemd-run --unit=e850-dcoff-c266b6630317 --property=RuntimeMaxSec=130 --property=SendSIGKILL=no /usr/bin/python3 -I /run/e850-dcenv-c266b6630317/apply off 30f86673 {limit}']\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
  job=job.replace('extra=[f', 'limit='+str(limit)+'\nextra=[f')
  assert proc.poll() is None and 0<limit<10**8
  result=sp.run(['bash','-c',job],timeout=45)
  print('CONTROL',result.returncode,flush=True)
sys.exit(proc.wait())
OUTER

```

**10:52 KST** 10:51 KST FTDI가 파일시스템 읽기 전용 전환·전체 해제·Powering off·Power down을 수신했다. 정상 종료 완료. PC 대기 확인 후 사용자만 케이블을 분리하고 독립 기동한다. e850-ov-poweroff-xjirhwhf/session.log, e850-platform-obs-a048a2847f04.json 2be539eef73276a2910d32144f9333ac4afa0a6735fd6c6ab30d425592d9ffb2. 종료 요청의 COM12 전송 성공과 실제 UART 종료 관측을 구분했다. 기본 부팅본 b6609ba6…와 DNS f2e4a555…를 적용했다. 설치 코드 30daed3038c93c1a04eb1ee4572aa57d77556885ee95a21f840703cef86e9545.

### 종료 원본과 Windows 재대기 확인

WSL Ubuntu · SHA256 `5e694397ffb0a7c9434e5e18bc8967a744c05115c6f0892adcbad77949d8d065`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path as P
import re,hashlib
p=P.home()/'.local/share/e850-evidence/e850-ov-poweroff-xjirhwhf/session.log'
d=p.read_bytes()
print('FTDI',len(d),hashlib.sha256(d).hexdigest())
keys=[b"Remounting '/' read-only",b'All filesystems unmounted.',b'systemd-shutdown[1]: Powering off.',b'reboot: Power down']
idx=[d.index(k) for k in keys]
assert idx==sorted(idx) and all(k not in d for k in [b'Kernel panic',b'U-Boot 2026',b'EXT4-fs error',b'I/O error',b'BUG:',b'Oops:'])
print('ORDERLY',idx)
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
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1|ForEach-Object{Get-Content -LiteralPath $_.FullName -Tail 5|Where-Object{$_ -match "session=|desktop=|dialog=|viewer=|stopLine=|^start"}}
'
```

정상 종료 원본 6102 B 0b42419e2fc0b6d9bdadeadbb0a95b0deed2129cd908624c02371e218ef76485. 순서대로 2121, 2315, 3313, 5890 B. 자동 실행기 1개, 뷰어 연결 해제 및 VPN Running. 10:52:23 KST 현장 조작 안내. EAP 결과 f02ccb579acc.json 653f8f3fd1866533c305733555e652f3f5ace7e599dc2f0dfccc876ed6172380, SSH 원본 e850-early-start-8tnf10z6 160161 B 1a94f3feecb9351a8e557abf8fa6022bc370ce271dc1c92d3efa77af61897056, 준비 검사 d3f7dda7830f.json 5ddb4fe0d94ac670307f642150d9b021ed5f5dfb070e87086dd3f9c50bca01ab. 서버에 저장한 프로필과 로컬 원본은 커밋하지 않았다.

### Windows 유선망과 연결 해제 여부

WSL Ubuntu · SHA256 `2f6963b49afe80972777881414158f9895d4281b8508195def45ee1835e41c9b`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$devs=Get-PnpDevice -PresentOnly -ErrorAction Stop
"FTDI_present="+@($devs|Where-Object{$_.InstanceId -match "VID_0403&PID_6001"}).Count
"ACM_present="+@($devs|Where-Object{$_.InstanceId -match "VID_1D6B&PID_0104"}).Count
"FTDI_attached="+@(usbipd list|Where-Object{$_ -match "0403:6001"}).Count
"EthernetUp="+@(Get-NetAdapter -Physical|Where-Object{$_.Status -eq "Up" -and $_.MediaType -eq "802.3"}).Count
"VNC_count="+@(Get-Process vncviewer -ErrorAction SilentlyContinue).Count
"VPN="+(Get-Service Tailscale).Status
'
```

### 등록된 보드의 VPN·접속기 상태

WSL Ubuntu · SHA256 `caed534f630b21a49086753337c9a9207fe13c9a9583f558a388aa073d333a54`

```bash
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
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1|ForEach-Object{Get-Content -LiteralPath $_.FullName -Tail 5|Where-Object{$_ -match "session=|desktop=|dialog=|viewer=|stopLine=|^start"}}

$cfg=Join-Path $d "ssh_config"
function Get-E850Peer {
    # Only the previously enrolled board. Never retry failed authentication.
    $peer = @(Get-Content -LiteralPath $cfg | ForEach-Object {
        if ($_ -match "^\s*HostName\s+(100\.(?:6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.\d+\.\d+)\s*$") { $Matches[1] }
    })
    $ports = @(Get-Content -LiteralPath $cfg | Where-Object { $_ -match "^\s*Port\s+" })
    if ($ports.Count -ne 1 -or $ports[0] -notmatch "^\s*Port\s+2222\s*$") { throw "Check enrolled port" }
    if ($peer.Count -ne 1 -or !([ipaddress]::Parse($peer[0]).ToString() -eq $peer[0])) {
        throw "Check the enrolled peer"
    }
    return $peer[0]
}

$peer=Get-E850Peer
$client=Join-Path $env:ProgramFiles "Tailscale\tailscale.exe"
$status=(& $client status --json | ConvertFrom-Json)
$row=@($status.Peer.psobject.Properties.Value|Where-Object{$_.TailscaleIPs -contains $peer})
"PeerCount="+$row.Count
if($row.Count -eq 1){
 "Online="+$row[0].Online
 "Active="+$row[0].Active
 "Recent="+($row[0].LastHandshake -and ([datetime]$row[0].LastHandshake).ToUniversalTime() -gt [datetime]"2026-12-17T01:52:23Z")
}
"LocalListener="+@(Get-NetTCPConnection -State Listen -LocalPort 15990 -ErrorAction SilentlyContinue).Count
'
```

### LED와 전원 버튼 문서 대조

WSL Ubuntu · SHA256 `6dcde0127d6f9247c98f744c155e5fde57647b5ec6311e5739d602762a367837`

```bash
python3 -I - <<'PY'
import sys,hashlib,re,io,subprocess
from pathlib import Path
base=Path('/tmp/e850-isp-inputs-Ed9byUP6')
w=base/'pypdf-6.7.5-py3-none-any.whl'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(w.read_bytes())=='07ba7f1d6e6d9aa2a17f5452e320a84718d4ce863367f7ede2fd72280349ab13'
sys.path.insert(0,str(w))
from pypdf import PdfReader
root=Path('/mnt/c/Users/Public/E850-Lecture')
for fname in ['E850-96 Hardware User Manual.pdf','E850-96 Software User Guide.pdf','E850-96 Schematics.pdf']:
 b=(root/fname).read_bytes()
 print(fname,sha(b))
 for i,p in enumerate(PdfReader(io.BytesIO(b)).pages,1):
  if fname.endswith('Schematics.pdf') and i not in (7,):continue
  text=p.extract_text().splitlines()
  for k,a in enumerate(text):
   if re.search(r'(?i)\b(?:leds?|led\d+|pwr_?led|power\s*(?:button|key|switch)|second[s]?|heartbeat|SW4|SW2)\b',a):print(i,' '.join(text[k:k+2])[:124])
PY
```

### 첫 PC 관측에서 공유 중인 파일 경로 해시 실패

WSL Ubuntu · SHA256 `201525d01bf92a6edf6fe09163fc2cc7f11848225d19165d8486b52f9f113d47`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$log=Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1
if(!($log -and (Select-String -LiteralPath $log.FullName -SimpleMatch "2026-12-17T01:51:40.3270634Z viewer=disconnected" -Quiet))){throw "Unexpected log"}
$clock=[Diagnostics.Stopwatch]::StartNew()
while($clock.Elapsed.TotalSeconds -lt 255){
 $tail=Get-Content -LiteralPath $log.FullName -Tail 1
 if($tail -match "session=\d+ desktop=True|desktop=stable|stopLine|failed"){break}
 Start-Sleep -Seconds 3
}
"EndUTC="+[DateTime]::UtcNow.ToString("o")
"Elapsed="+[int]$clock.Elapsed.TotalSeconds
"LogSHA="+(Get-FileHash $log.FullName).Hash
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
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1|ForEach-Object{Get-Content -LiteralPath $_.FullName -Tail 5|Where-Object{$_ -match "session=|desktop=|dialog=|viewer=|stopLine=|^start"}}
'
```

### 열린 로그의 읽기 전용 사본과 뷰어 관측

WSL Ubuntu · SHA256 `a758dcc23789c24f0d9dbc8c4418a369ac897a8bd0693d8ded65f6b8d73d397c`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$log=Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1
if(!($log -and (Select-String -LiteralPath $log.FullName -SimpleMatch "2026-12-17T01:51:40.3270634Z viewer=disconnected" -Quiet))){throw "Unexpected log"}
$clock=[Diagnostics.Stopwatch]::StartNew()
while($clock.Elapsed.TotalSeconds -lt 228){
 $tail=Get-Content -LiteralPath $log.FullName -Tail 1
 if($tail -match "session=\d+ desktop=True|desktop=stable|stopLine|failed"){break}
 Start-Sleep -Seconds 3
}
"EndUTC="+[DateTime]::UtcNow.ToString("o")
"Elapsed="+[int]$clock.Elapsed.TotalSeconds
$stream=[IO.File]::Open($log.FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
try{
 $mem=New-Object IO.MemoryStream
 $stream.CopyTo($mem)
 $mem.Position=0
 "PrefixBytes="+$mem.Length
 "PrefixSHA="+(Get-FileHash -InputStream $mem).Hash
}finally{$stream.Dispose();$mem.Dispose()}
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
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1|ForEach-Object{Get-Content -LiteralPath $_.FullName -Tail 5|Where-Object{$_ -match "session=|desktop=|dialog=|viewer=|stopLine=|^start"}}
'

```

### 점등 확인 뒤 자동 대기 현황

WSL Ubuntu · SHA256 `10fa17b2ee29bc023e50dc495b02a007602311a3fb5cdb5d3bce1031220368fb`

```bash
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
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1|ForEach-Object{Get-Content -LiteralPath $_.FullName -Tail 5|Where-Object{$_ -match "session=|desktop=|dialog=|viewer=|stopLine=|^start"}}

$cfg=Join-Path $d "ssh_config"
function Get-E850Peer {
    # Only the previously enrolled board. Never retry failed authentication.
    $peer = @(Get-Content -LiteralPath $cfg | ForEach-Object {
        if ($_ -match "^\s*HostName\s+(100\.(?:6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.\d+\.\d+)\s*$") { $Matches[1] }
    })
    $ports = @(Get-Content -LiteralPath $cfg | Where-Object { $_ -match "^\s*Port\s+" })
    if ($ports.Count -ne 1 -or $ports[0] -notmatch "^\s*Port\s+2222\s*$") { throw "Check enrolled port" }
    if ($peer.Count -ne 1 -or !([ipaddress]::Parse($peer[0]).ToString() -eq $peer[0])) {
        throw "Check the enrolled peer"
    }
    return $peer[0]
}

$peer=Get-E850Peer
$client=Join-Path $env:ProgramFiles "Tailscale\tailscale.exe"
$status=(& $client status --json | ConvertFrom-Json)
$row=@($status.Peer.psobject.Properties.Value|Where-Object{$_.TailscaleIPs -contains $peer})
"PeerCount="+$row.Count
if($row.Count -eq 1){
 "Online="+$row[0].Online
 "Active="+$row[0].Active
 "Recent="+($row[0].LastHandshake -and ([datetime]$row[0].LastHandshake).ToUniversalTime() -gt [datetime]"2026-12-17T01:59:02Z")
}
"ReadySinceBoot="+[DateTime]::UtcNow.ToString("o")
"LocalListener="+@(Get-NetTCPConnection -State Listen -LocalPort 15990 -ErrorAction SilentlyContinue).Count
'
```

**11:01 KST** USB·FTDI 미감지와 PC 유선망 1개, Tailscale 가동을 확인했다. 첫 짧은 누름은 LED 무반응으로 사용자가 보고했다. 이어서 POWER를 한 번 더 누른 뒤 10:59:36 KST 점등을 보고했다. 자동 접속은 별도 관측 중이다. 총 두 번 조작한 이력을 보존한다. 첫 구간에는 보드 오프라인이었다. 점등 시각은 사용자 보고 상한이다. 시작 시각이나 첫 입력이 실패한 원인을 단정하지 않는다. 매뉴얼별 스위치 번호와 권장 시간이 달라 물리 POWER 표시를 기준으로 안내했다. Windows 로그는 공유 읽기 스냅샷으로 보존한다. PC 관측에 사용한 동일 입력을 정상·실패 양쪽에서 구분한다.

### 등록 보드 한 대의 VPN 응답 확인

WSL Ubuntu · SHA256 `11d418222967da5e4538430f9c6050c50a568e3efc11a818aa3d7873aff5b3f6`

```bash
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
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1|ForEach-Object{Get-Content -LiteralPath $_.FullName -Tail 5|Where-Object{$_ -match "session=|desktop=|dialog=|viewer=|stopLine=|^start"}}

$cfg=Join-Path $d "ssh_config"
function Get-E850Peer {
    # Only the previously enrolled board. Never retry failed authentication.
    $peer = @(Get-Content -LiteralPath $cfg | ForEach-Object {
        if ($_ -match "^\s*HostName\s+(100\.(?:6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.\d+\.\d+)\s*$") { $Matches[1] }
    })
    $ports = @(Get-Content -LiteralPath $cfg | Where-Object { $_ -match "^\s*Port\s+" })
    if ($ports.Count -ne 1 -or $ports[0] -notmatch "^\s*Port\s+2222\s*$") { throw "Check enrolled port" }
    if ($peer.Count -ne 1 -or !([ipaddress]::Parse($peer[0]).ToString() -eq $peer[0])) {
        throw "Check the enrolled peer"
    }
    return $peer[0]
}

$peer=Get-E850Peer
$client=Join-Path $env:ProgramFiles "Tailscale\tailscale.exe"
$status=(& $client status --json | ConvertFrom-Json)
$row=@($status.Peer.psobject.Properties.Value|Where-Object{$_.TailscaleIPs -contains $peer})
"PeerCount="+$row.Count
if($row.Count -eq 1){
 "Online="+$row[0].Online
 "Active="+$row[0].Active
 "Recent="+($row[0].LastHandshake -and ([datetime]$row[0].LastHandshake).ToUniversalTime() -gt [datetime]"2026-12-17T01:59:02Z")
}
"ReadySinceBoot="+[DateTime]::UtcNow.ToString("o")
"LocalListener="+@(Get-NetTCPConnection -State Listen -LocalPort 15990 -ErrorAction SilentlyContinue).Count

$answer=& $client ping --timeout=5s --c=1 --until-direct=false $peer 2>$null
"EnrolledPong="+($LASTEXITCODE -eq 0 -and $answer -match "^pong from ")
'
```

### 최초 관측 종료 뒤 PC 장치 상태와 창 구분

WSL Ubuntu · SHA256 `1df21cd7728e3ca088616dbf3e9adbcc2e253e54e290e4b44cc87d2ed853c385`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$t=[Diagnostics.Stopwatch]::StartNew()
do {
 $found=[IO.Ports.SerialPort]::GetPortNames() -contains "COM12"
 $viewer=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue).Count
 if($found -or $viewer){break}
 Start-Sleep -Seconds 2
}while($t.Elapsed.TotalSeconds -lt 120)
"COM12="+$found
"VNC="+$viewer
$entries=Get-PnpDevice -PresentOnly
"ACM="+@($entries|Where-Object{$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"}).Count
"FailedDesc="+@($entries|Where-Object{$_.InstanceId -match "USB\\VID_0000&PID_0002"}).Count
"Date="+[DateTime]::UtcNow.ToString("o")
'
```

### 최초 USB 구성 전후의 부팅·무선·원격 서비스 구분

WSL Ubuntu · SHA256 `7c614f8ec94e7161dfabd0e71208e6c0b7ac926feb00f6fa14f14cc106f12b12`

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
boot='1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=STORAGE:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FAULT:$(dmesg|grep -Eic 'I/O error|EXT4-fs error|mmc.*timeout|Kernel panic|\\bBUG:|Oops:|Unable to handle|soft lockup|Out of memory');echo OBS=STATUS:$(systemctl is-system-running);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64); echo OBS=START:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64); echo OBS=FAIL:$(systemctl --failed --no-legend|wc -l);echo OBS=MODULES:$(wc -l </proc/modules);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=REPLAY:$(dmesg|grep -ci 'recovery complete');echo OBS=LAN:$(tr -d '\\0' </proc/device-tree/acpm_mfd_bus@11A50000/s2mpu12mfd@1f/regulators/LDO24/regulator-name)","for f in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py; do echo OBS=LIVE:$(findmnt -M \"$f\" -nro FSROOT);done;for u in e850-platform e850-wifi e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850;do echo OBS=UNIT:$u:$(systemctl is-enabled $u):$(systemctl is-active $u);done","echo OBS=FAILS:$(systemctl --failed --no-legend --plain --no-pager|awk '{print $1}'|xargs|tr ' ' .);echo OBS=JOBS:$(systemctl list-jobs --no-legend --no-pager|awk '{print $2}'|head -8|xargs|tr ' ' .);for u in wpa_supplicant@wlan0 e850-remote-dns e850-tailscaled e850-access;do echo OBS=STATE:$u:$(systemctl show \"$u\" -p ActiveState -p SubState -p ActiveEnterTimestampMonotonic -p NRestarts -p Result|xargs|tr ' ' .);done","wpa_cli -i wlan0 status 2>/dev/null |grep -E '^(freq|wpa_state|pairwise_cipher)='|sed 's/^/OBS=/'; echo OBS=LEASE:$(ls /run/systemd/netif/leases|wc -l);echo OBS=IRQ:$(dmesg|grep -Ec 'Kernel panic|Oops:|BUG:|watchdog.*lockup|firmware panic|EXT4-fs error');echo OBS=FREQ:$(wpa_cli -i wlan0 get_network 0 freq_list 2>/dev/null|xargs|tr ' ' .);echo OBS=TEST:$(cat /sys/class/net/wlan0/operstate 2>/dev/null||echo absent)","journalctl -b -o short-monotonic --no-pager |sed -nE 's/^\\[ *([0-9.]+)\\].*(CTRL-EVENT-EAP-SUCCESS|CTRL-EVENT-CONNECTED|CTRL-EVENT-EAP-FAILURE|DHCPv4 address|USB_STATE=CONFIGURED|USB_STATE=CONNECTED|WLAN_DRIVER_READY|WLAN_BOOT_STOP|e850-remote-dns.service: Failed|e850-wifi.service: Failed|e850-platform.service: Failed|CTRL-EVENT-DISCONNECTED).*/OBS=TIME:\\1:\\2/p'|tr ' ' _|tail -16; echo OBS=COUNT:$(journalctl -b -k --no-pager -o cat|wc -l)"]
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

**11:03 KST** 점등 보고 뒤 3분 이상 VPN 응답 및 새 PC 뷰어가 확인되지 않았다. 전원·UART·HDMI를 그대로 두고 창이 없을 때 J1만 복구용으로 연결하도록 11:02:52 KST 안내했다. USB 연결 이전의 같은 부팅 기록부터 확인한다. 첫 짧은 POWER 누름에는 LED가 켜지지 않았다. 두 번째에 점등을 확인했으며 최초 한 번 기동과 구분한다. 등록 보드 VPN no reply, PC 자동 대기 1개와 유선망 유지. 11:03:24 KST PC 로그 스냅샷 738110d2089e14bd556624686ffe92bffbbf0cfe171dc55c96fb1cfaee97263b. 이 단계만으로 Linux·WLAN 실패를 단정할 수 없다. 7줄 819 B의 읽기 전용 ACM 관측을 기존 진입점에서 dry 검증했다. 등록 보드의 전원·설정 변경 명령과 인증 재시도는 없다.

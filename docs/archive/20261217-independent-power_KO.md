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

**11:05 KST** b9131a0a…에서 USB를 꽂기 273초 전에 WLAN 드라이버와 supplicant가 기동했다. DC 차단 뒤 Linux UTC 2026-04-27, 호스트 UTC 2026-12-17. 인증서 유효 기간 시작 전 오류가 네 번 기록됐다. J1만 연결해 같은 부팅에서 Windows·WSL 시각 일치 후 Linux 시스템 시각을 바로잡는다. bd7c713d326e.json 9e49ef068c93c9740ad9a4e01f7d41dc6828c3daba5167c045e18d9eb79a2552, 62944ddf6012.json 28ea3c8ec9d5dac15b9db792bf49fd6e801842df217d58c8c095af2e85150297. 35.137초 WLAN, 첫 인증 실패 37.758초, 308.462초 USB 구성. 77개 모듈, 36~39°C, p24 오류 0. 주파수 범위와 DNS start-pre 유지, 무선 미인증으로 IP 미할당. 인증서 검증·자격증명 및 RTC 하드웨어 설정은 바꾸지 않는다.

**11:08 KST** 동일 부팅에서 412초에 Linux UTC를 정상화했다. S2MPU12 RTC는 2022년 1월 1일로 초기화되고 Linux가 빌드 날짜로 올린 상태였다. 403초의 마지막 인증서 시간 오류 이후 임시 대기 상태다. 58b2a2fb2f4c.json 37b3a17ef5afbea349691ac6dd12dc60a190fbc8741b4d2915e466702fddfa8b, 8c229d6bc4ad.json 49489e301d2d5fae32aee585792aff8ae419a9ec6336565648c42d8e7ce00b11, 80d6c0758b4e.json e91cc5ad08c709d29297fef3815ddb3a0104e079037c4e0016fd10c9ed575dba. RTC hctosys=1. systemd-timesyncd 미설치, hwclock.service masked. 다음은 인증서 검사를 바꾸지 않고 보정한 시각에서 기존 등록 네트워크 한 개만 선택한다.

**11:12 KST** 시각 복귀 후 인증서 오류는 사라졌다. 이어서 임시 차단과 인증 응답 시간 초과를 확인했다. 미접속·시간 정상·인증 오류 재발 없음이 일치할 때 wlan0의 기존 supplicant 인스턴스만 한 번 초기화한다. 603초 기존 프로필 1개 선택 f2f9ead38453.json c481e5979cff0bd65090e3d722713122280ec53ace587f98aa51b245fb318018, 640초 9286c1af63fd.json 88fd685a7c1c7f9847b16c0438835b0b46039b6b25feb97e180e8c309d83af89, 682초 ASSOCIATED 3202f3ddb399.json 5866af38e3c132df64dc297c5a77e49946c495045680eda789987d4e6e5e1901, 765초 SCANNING 9a3562c344d4.json 0634c58d7895a59fa40958844f92cdd4271cf61299be94f4675ad030e3159e9b. 호스트에서 Debian fake-hwclock 0.12+nmu1 6336 B, 서명·해시·postinst·부팅 및 종료 서비스 경로 확인.

**11:16 KST** b9131a0a…에서 UTC 보정 후 기존 supplicant를 미연결 상태에서 한 번 다시 시작했다. 819.776초 supplicant, 826.902초 DNS, 827.358초 VPN, 832.102초 SSH, 11:13:25 KST PC 자동 Xfce 창 1개. SSH와 SFTP 225 B 아이콘 원본 대조 통과. 시각 복구에 USB를 사용했으므로 독립 PASS는 아니다. 7691ac917d08.json 0a62cfc58184c282ced8076f4ca2feff57f529ef3ebc00f30ddbc84f9a9ce4c4, e850-cold-start-6n8ii4xw 163613 B 71c3284257f762a324275a2b10f0444b3b5d0498ea138fc252640d1147bb5e80, e850-dc-state-teb9g7i3.json c017df8e0e224edf44436ad6d4d3016a01fea245faf68b13ef4c7db2c67a2791. WSL에서 기존 Debian 패키지의 보존·복원과 더 최신인 시각을 유지하는 분기 확인. 예전 비활성 .journal~ 파일의 0 블록만 sparse로 바꾸는 경우 2112→64 블록, 바이트와 다른 파일 그대로, 위험 가드 거부. 보드에서는 설치 전 공간 확보 후 256 MiB 기준 유지. COM12 dry 42줄 915 B.

**11:20 KST** 보드에 공식 fake-hwclock 0.12+nmu1 설치, active·enabled 및 02:16:59 UTC 저장 확인. 정상 종료 뒤 DC 재시험 전 대기 중이다. 현물 구조상 FTDI를 다시 연결하려면 DC·USB를 먼저 분리해야 하므로 UART 재연결 취소. J1에서 종료 직전의 읽기 전용 상태를 확인한다. COM12 마지막 응답 전에 로컬 제한이 끝났다. 같은 실행의 로그를 읽어 CLOCK_FINISH 3403, 최고 45°C, 297533440 B 여유, p24 오류 0을 확인했다. 이전 비활성 파일 8개 원문 모두 일치. 원본 37da00006d98.json 1e884fcb4f577479504920d8758e0ce71afacd82686f075538122c6e35e9fc49, 0baa7df87d10.json c9bf94a1ebad4bb6d70bdf01ac8a0aeb49a2db501b4abcea6a39fb5c392942ee, 09681700caa3.json d2d05413898ba864ad856afaac2781ef049c4e31bd6eb6757e7d93204531b6dc. 실제 EAP 821.834초, DHCP 826.652초. 종료 직전 상태 출력의 WSL 대역 1+6, ACM 준비 23줄 최대 916 B. 검증 분기는 종료 요청을 보내지 않는다.

**11:22 KST** b9131a0a…에서 OFF_READY 3430, 최고 44°C. 사용자 현장 회신에 따라 UART 재연결 없이 기존 J1만 유지한다. 정상 종료를 요청할 때만 현재 부팅에 한정한 읽기 전용 종료 관측을 사용한다. 6e42c76a6f43.json 829550dfd88be4bada8f9373b5c161b0bf92fa9a919d10ce67564258c04180b2. 823fe096…의 종료 요청과 수신부는 2줄 최대 788 B, 실제 PowerShell Parser로 무송신 확인. 종료 훅은 systemd가 파일시스템 해제를 시도한 후 실행한다. 루트 ro·모든 ext4 쓰기 없음·시각 갱신과 오류 0을 명시 확인한다. 이 관측은 UART의 커널 Power down과 구분하고 PC 장치 소실과 사용자 동작 LED 확인 전에는 분리하지 않는다. [Debian 매뉴얼](https://manpages.debian.org/bookworm/systemd/systemd-shutdown.8.en.html) 및 [v252 실제 호출 순서](https://github.com/systemd/systemd/blob/v252/src/shutdown/shutdown.c#L482-L517).

### USB 연결 이전의 인증서 오류와 시스템 UTC

WSL Ubuntu · SHA256 `b7a548d05b4703374bb9e32e84f998a73a2957624dba65d2ed9478b02fbc856f`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=CLOCK:$(date -u +%Y-%m-%dT%H:%M:%S);echo OBS=UP:$(cut -d. -f1 /proc/uptime);for t in /sys/class/rtc/rtc*;do test -f \"$t/date\" || continue;echo OBS=RTC:$(cat \"$t/name\")_$(cat \"$t/date\")_$(cat \"$t/time\");done;echo OBS=TIMESYNC:$(timedatectl show -p NTPSynchronized -p NTP |xargs|tr ' ' .);echo OBS=TODAY:$(stat -c %Y /etc/wpa_supplicant/wpa_supplicant-wlan0.conf);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)","journalctl -b -u wpa_supplicant@wlan0 -o cat --no-pager |grep -Eio 'CTRL-EVENT-[A-Z0-9_-]+|reason=[A-Za-z0-9_-]+|certificate (is )?(not yet valid|[a-z-]+)|TLS: [A-Za-z -]+|tlsv1 alert [a-z ]+|EAP-TTLS: [A-Za-z -]+|unknown CA|self.signed|domain suffix mismatch|EAP-MSCHAPV2|EAP-FAILURE|timed out|authentication failed|SSL_connect failed|unsupported certificate|auth_failures=[0-9]+|duration=[0-9]+'|sort|uniq -c|tail -34|sed -E 's/^ +//;s/ /_/g;s/^/OBS=EAP:/'","journalctl -b -u wpa_supplicant@wlan0 -o short-monotonic --no-pager|grep -Eo '^\\[ *[0-9.]+\\].*' |sed -nE 's/^\\[ *([0-9.]+)\\].*(CTRL-EVENT-EAP-TLS-CERT-ERROR|CTRL-EVENT-EAP-SUCCESS|CTRL-EVENT-EAP-FAILURE|CTRL-EVENT-SSID-TEMP-DISABLED|freq=[0-9]+|CTRL-EVENT-EAP-STARTED).*/OBS=AT:\\1:\\2/p'|tail -20;echo OBS=JOBS:$(systemctl is-active e850-remote-dns);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier)","wpa_cli -i wlan0 status|grep -E '^(freq|wpa_state|pairwise_cipher)='|sed 's/^/OBS=/';echo OBS=OS:$(date +%s);echo OBS=TIM:$(systemctl show systemd-timesyncd -p ActiveState -p SubState |xargs|tr ' ' .); echo OBS=FIX:$(stat -c %Y /var/lib/systemd/timesync/clock 2>/dev/null||echo absent);echo OBS=JTIME:$(journalctl -b -o short-unix --no-pager -n 1|cut -d. -f1)"]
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

### 같은 부팅에서 시각 오류 조건부 보정

WSL Ubuntu · SHA256 `5bbd60f123df9210d6185358cc4b582699e1dda2985e9813a0555122cf879b5d`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","x=$(date +%s);echo OBS=OLD:$x;test \"$x\" -ge 1777319300 && test \"$x\" -lt 1777330000 && test \"$(stat -c %Y /etc/wpa_supplicant/wpa_supplicant-wlan0.conf)\" = 1797472193 && test \"$(cat /sys/class/net/wlan0/carrier)\" = 0 && test \"$(timedatectl show -p NTP --value)\" = no && journalctl -b -u wpa_supplicant@wlan0 --no-pager -o cat|grep -Fq \"certificate is not yet valid\" || exit 38;date -u -s @__UTC__ +%s >/dev/null;echo OBS=FIXED:$(date -u +%s)","echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=RTC:$(ls /sys/class/rtc|wc -l);echo OBS=FILES:$(ls /usr/sbin/*hwclock* /etc/*hwclock* /lib/systemd/system/*timesync* /usr/lib/systemd/system/*clock* /usr/lib/systemd/systemd-timesyncd 2>/dev/null|xargs|tr ' ' .);echo OBS=FLAG:$(systemctl is-enabled systemd-timesyncd || true);echo OBS=STATE:$(wpa_cli -i wlan0 status|sed -n 's/^wpa_state=//p')"]
import time
if sys.argv[2]!='dry':
 utc=int(subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()'],timeout=5))
 assert abs(utc-time.time())<4 and 1797472193<utc<1797558593
else:utc=1797473130
extra=[v.replace('__UTC__',str(utc)) for v in extra]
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

### 실제 RTC 초기값과 드라이버·서비스 상태

WSL Ubuntu · SHA256 `9f00c86705b7d01bee51f9cf5c1a12efbe2114c4753c3c5ffda6e32f359da97b`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=UTC:$(date -u +%Y-%m-%dT%H:%M:%S);echo OBS=RTL:$(ls /sys/class/rtc/rtc0/|xargs|tr ' ' .);echo OBS=RTC:$(hwclock --show --utc --noadjfile 2>/dev/null |head -c19 |tr ' ' T);echo OBS=C:$(ls /dev/rtc* |xargs|tr ' ' .);echo OBS=CLOCK:$(systemctl list-unit-files --no-legend|awk '$1~/hwclock|rtc|timesync|clock-epoch|fake-clock|ntp/{print $1}'|xargs|tr ' ' .)","echo OBS=NETWORK:$(wpa_cli -i wlan0 status|grep -E '^(freq|pairwise_cipher|wpa_state)='|xargs|tr ' ' .);echo OBS=NS:$(systemctl is-active e850-wifi e850-remote-dns e850-access|xargs|tr ' ' .);echo OBS=AGE:$(stat -c %Y /usr/lib/clock-epoch 2>/dev/null || echo missing);echo OBS=ST:$(systemctl is-system-running);echo OBS=LS:$(command -v ntpdate || command -v chronyd||true);echo OBS=AV:$(df -Pk / |awk 'END{print $4}')","journalctl -b -u wpa_supplicant@wlan0 -u systemd-networkd -o short-monotonic --no-pager |sed -nE 's/^\\[ *([0-9.]+)\\].*(CTRL-EVENT-EAP-SUCCESS|CTRL-EVENT-CONNECTED|CTRL-EVENT-EAP-FAILURE|DHCPv4 address|CTRL-EVENT-DISCONNECTED|CTRL-EVENT-EAP-TLS-CERT-ERROR|CTRL-EVENT-SSID-TEMP-DISABLED).*/OBS=TIME:\\1:\\2/p'|tr ' ' _|tail -11; echo OBS=SKIP:$(wpa_cli -i wlan0 list_networks|tail -1|cut -f4|tr -cd 'A-Z_')","echo OBS=BOOT:$(dmesg|grep -Eio 'setting system clock to [0-9T :-]+|rtc[-_]s2mpu12|rtc0: [a-zA-Z ]+' |head -7 |xargs|tr ' ' _);echo OBS=CHRON:$(journalctl -b -o cat --no-pager |grep -Eio 'system clock time unset|clock.*build time|system time before build time|time restored from.*timestamp|clock reset' |head -5 |cut -c1-48|tr -cd '[:alpha:] ' |tr ' ' _);echo OBS=STOP:$(systemctl show -p DropInPaths --value wpa_supplicant@wlan0);echo OBS=FLOW:$(systemctl is-enabled wpa_supplicant@wlan0||:)"]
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

### 초기 시각 설정과 대기 상태 대조

WSL Ubuntu · SHA256 `7920113aa886a6c6bb4000075aff30e23e4f4d33e3ded220054cf5bc760ea3fa`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=NET:$(wpa_cli -i wlan0 status|grep -E '^(freq|wpa_state|pairwise_cipher)=' |xargs|tr ' ' .);echo OBS=RTC:$(cat /sys/class/rtc/rtc0/{name,hctosys,since_epoch}|xargs|tr ' ' .);echo OBS=UTC:$(date +%s);echo OBS=DNS:$(systemctl is-active e850-remote-dns e850-tailscaled e850-access|xargs|tr ' ' .);echo OBS=ST:$(systemctl is-system-running)","journalctl -b -u wpa_supplicant@wlan0 -u systemd-networkd -o short-monotonic --no-pager|sed -nE 's/^\\[ *([0-9.]+)\\].*(CTRL-EVENT-EAP-SUCCESS|CTRL-EVENT-CONNECTED|CTRL-EVENT-EAP-FAILURE|DHCPv4 address|CTRL-EVENT-DISCONNECTED|CTRL-EVENT-EAP-TLS-CERT-ERROR|duration=[0-9]+|reason=AUTH_FAILED|CTRL-EVENT-SSID-REENABLED).*/OBS=TIME:\\1:\\2/p' |tr ' ' _|tail -12;echo OBS=F:$(systemctl --failed --no-legend|wc -l)","echo OBS=DF:$(df -Pk / |tail -1|xargs|tr ' ' .);echo OBS=J:$(journalctl --disk-usage |xargs|tr ' ' .);for d in /var/log/journal /var/cache/apt/archives /var/log /var/tmp /root/.cache /var/lib/apt/lists /var/log/wtmp /var/log/lastlog;do echo OBS=SZ:$d:$(du -sk \"$d\" 2>/dev/null|cut -f1);done;echo OBS=RING:$(head -c1 /dev/null;python3 -I -c 'import os;print(os.read(os.open(\"/dev/kmsg\",os.O_RDONLY|os.O_NONBLOCK),65536).split(b\",\")[1].decode())')","echo OBS=EPOCH:$(grep -aoh '/usr/lib/clock-epoch' /lib/systemd/systemd /lib/aarch64-linux-gnu/systemd/libsystemd-shared-*.so 2>/dev/null|head -1);echo OBS=HW:$(systemctl show hwclock.service -p LoadState -p FragmentPath|xargs|tr ' ' .);echo OBS=BIN:$(command -v date;command -v touch;command -v install;command -v systemd-analyze)|tr ' ' . ;echo OBS=NETMETA:$(systemctl show e850-wifi.service -p After --value|tr ' ' .|cut -c1-237);echo OBS=TIME:$(systemctl is-active time-set.target)"]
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

### 현재 등록한 네트워크만 다시 선택

WSL Ubuntu · SHA256 `a106b2a296b234908f25f1cf57a0bebacb0cc7060d229e6e358ca553a04b7fba`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","w(){ wpa_cli -i wlan0 \"$@\"; }; a=$(w status);echo OBS=BEFORE:$(echo \"$a\"|grep ^wpa_state=);test \"$(date +%s)\" -ge 1797473165 && test \"$(date +%s)\" -lt 1797475500 && test \"$(w list_networks|wc -l)\" -eq 2 && test \"$(w get_network 0 key_mgmt)\" = WPA-EAP && test \"$(w get_network 0 disabled)\" = 0 || exit 36; if echo \"$a\"|grep -Eq '^wpa_state=(SCANNING|DISCONNECTED|INACTIVE)$' && test \"$(cat /sys/class/net/wlan0/carrier)\" = 0;then test \"$(w select_network 0)\" = OK;echo OBS=ONE_SELECTED;else echo OBS=KEEP;fi","echo OBS=FREE:$(df -Pk /boot|awk 'END{print $4}');echo OBS=SIZE:$(du -sk /var/log/journal|cut -f1);echo OBS=ROOT:$(stat -c %a,%u,%g /var/backups);echo OBS=RUNTIME:$(systemctl is-active e850-wifi e850-remote-dns e850-access|xargs|tr ' ' .);echo OBS=AGE:$(cut -d. -f1 /proc/uptime);echo OBS=UP:$(cat /sys/class/net/wlan0/carrier);echo OBS=USER:$(id -u e850)","python3 -I -c 'import pathlib as p;d=sorted((x.stat().st_mtime,int(x.stat().st_size/1024),x.stat().st_blocks//2,x.stat().st_nlink) for x in p.Path(\"/var/log/journal\").glob(\"*/system@*.journal\"));print(\"OBS=ARCHIVE:\"+str(len(d))+\":\"+str([(a[1],a[2],a[3]) for a in d[:7]]))'|tr -cd '[:alnum:]._:=,\\n-';echo OBS=OLD:$(find /var/log/journal -type f -name \"*.journal~\"|wc -l);echo OBS=VAR:$(ls /var/backups|grep -E '^e850'|wc -l)"]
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

### 인증 진행 상태와 비활성 기록 용량

WSL Ubuntu · SHA256 `86f7205b2507e779c01042793a26636080902bdb8849c83a7101d5ccea23f3f6`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=NET:$(wpa_cli -i wlan0 status|grep -E '^(freq|wpa_state|pairwise_cipher)=' |xargs|tr ' ' .);echo OBS=DNS:$(systemctl is-active e850-remote-dns e850-tailscaled e850-access|xargs|tr ' ' .);echo OBS=ST:$(systemctl is-system-running);echo OBS=FREE:$(df -Pk / |awk 'END{print $4}');echo OBS=USER:$(id -Gn e850|xargs|tr ' ' .);echo OBS=MODE:$(ls -ld /var/log/journal/*/|awk '{print $1}')","journalctl -b -u wpa_supplicant@wlan0 -u systemd-networkd -o short-monotonic --no-pager |sed -nE 's/^\\[ *([0-9.]+)\\].*(CTRL-EVENT-EAP-SUCCESS|CTRL-EVENT-CONNECTED|CTRL-EVENT-ASSOC-REJECT|CTRL-EVENT-EAP-FAILURE|DHCPv4 address|CTRL-EVENT-DISCONNECTED|CTRL-EVENT-EAP-TLS-CERT-ERROR|duration=[0-9]+|CTRL-EVENT-SSID-REENABLED|reason=[A-Z_]+).*/OBS=TIME:\\1:\\2/p' |tr ' ' _|tail -12;echo OBS=BAND:$(wpa_cli -i wlan0 signal_poll |grep -E '^(RSSI|FREQUENCY)='|xargs|tr ' ' .)","python3 -I -c 'import pathlib as p;d=sorted([(x.stat().st_blocks//2,x.stat().st_size//1024,x.stat().st_nlink,int(x.stat().st_mtime)) for x in p.Path(\"/var/log/journal\").glob(\"*/*.journal~\")],reverse=True);print(\"OBS=RAW:\"+str(d[:6]))'|tr -cd '[:alnum:]._:=,\\n-';echo OBS=SIZE:$(du -sk /var/lib/systemd /usr/share/doc /var/tmp /boot /var/log|cut -f1|xargs|tr ' ' .);echo OBS=ARCH:$(command -v xz);echo OBS=CLK:$(cat /sys/class/rtc/rtc0/since_epoch)"]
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

### 일치 신호와 연결 시간 초과 구분

WSL Ubuntu · SHA256 `04d46d4294c678f73b89b5cf9edbd3b52e6c471597214e2bf765d7a39bb67cc5`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","python3 -I -c 'import subprocess as s;w=lambda *a:s.check_output([\"wpa_cli\",\"-i\",\"wlan0\",*a],text=True).splitlines()[1:];n=w(\"list_networks\");d=w(\"scan_results\");print(\"OBS=PROFILE:\"+str(len(n))+\":\"+str(len(d)));print(\"OBS=BSS:\"+\",\".join(str((v.split(\"\\t\")[1],v.split(\"\\t\")[2])) for v in d if len(v.split(\"\\t\"))==5 and n and v.split(\"\\t\")[4]==n[0].split(\"\\t\")[1])[:245]);print(\"OBS=FLAGS:\"+str([v.split(\"\\t\")[-1] for v in n]))' |tr -cd '[:alnum:]._:=,\\n-'","journalctl -b -u wpa_supplicant@wlan0 --no-pager -o short-monotonic|awk '$2+0>410'|grep -Eio 'CTRL-EVENT-[A-Z_-]+|EAP[: ]+[a-zA-Z-]+|authenticat(ing|ed|ion)|Trying to associate|reason=[A-Z0-9_]+|[0-9]{4} MHz|freq=[0-9]+|Association request|timed out|SME: Trying|WPA: [a-zA-Z -]+|status_code=[0-9]+|locally_generated=[01]|duration=[0-9]+|Authentication with'|tail -32|sed -E 's/ /_/g;s/^/OBS=RF:/'","echo OBS=NOW:$(date +%s);echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=WPA:$(wpa_cli -i wlan0 status|grep -E '^(freq|wpa_state)='|xargs|tr ' ' .);echo OBS=FCALL:$(command -v fallocate || :);echo OBS=JT:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=HEAD:$(cat /sys/class/net/wlan0/carrier);echo OBS=DR:$(dmesg|tail -180|grep -Eio 'slsi_[A-Za-z0-9_]+(connect|auth|assoc|timeout|disconnect|roam)[a-z_]*|reason( code)?[=: ]+[0-9]+|status( code)?[=: ]+[0-9]+' |sort|uniq -c|xargs|tr ' ' . |cut -c1-205)","python3 -I -c 'from pathlib import Path as P;d=sorted(P(\"/var/log/journal\").glob(\"*/*.journal~\"),key=lambda p:p.stat().st_blocks,reverse=True);print(\"OBS=ZERO:\"+\":\".join(str((s.stat().st_size//4096,sum(b==bytes(4096) for b in iter(lambda f=f:f.read(4096),b\"\")))) for s in d[:5] for f in [s.open(\"rb\")]))'|tr -cd '[:alnum:]._:=,\\n-'"]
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

### 서명 색인과 공식 Debian 패키지 대조

WSL Ubuntu · SHA256 `15a6c050b7730f546865249837cbbaec0f9e7387c09db4be5769a989d8d61d3c`

```bash
set -euo pipefail
umask 077
old=/tmp/e850-deb-vJzPiV
dir=$(mktemp -d /tmp/e850-debian-clock-XXXXXXXX)
echo "$dir"
cd "$dir"
echo "77737fa4b34f2693e982cc9ee35736816c35a7778fc2d326cc1bbf5b301fe1aa  $old/InRelease"|sha256sum -c -
echo "0ae76038c1b1c9dd42647f0d71733523a7633b371d2f2ce9b7ea39b1a95e53ce  $old/keys/usr/share/keyrings/debian-archive-keyring.gpg" | sha256sum -c -
gpgv --status-fd=1 --keyring "$old/keys/usr/share/keyrings/debian-archive-keyring.gpg" "$old/InRelease" >status 2>verify.log || test $? -eq 2
python3 -I -c 'from pathlib import Path as P;d=[x.split() for x in P("status").read_text().splitlines()]; assert {a[-1] for a in d if a[1]=="VALIDSIG"}=={"B8B80B5B623EAB6AD8775C45B7C5D7D6350947F8","4D64FEC119C2029067D6E791F8D2585B8783D481"} and [a[2] for a in d if a[1] in ("NO_PUBKEY","BADSIG","EXPKEYSIG","REVKEYSIG")]==["78DBA3BC47EF2265"] and [a[-1] for a in d if a[1]=="ERRSIG"]==["B8E5F13176D2A7A75220028078DBA3BC47EF2265"]'
awk 'length($1)==64 && $3=="main/binary-arm64/Packages.xz" {print $1"  /tmp/e850-deb-vJzPiV/Packages.xz"}' "$old/InRelease" |sha256sum -c -
xz -dc "$old/Packages.xz"|awk 'BEGIN{RS=""} /^Package: fake-hwclock\n/{print}' > meta
grep -E '^(Version|Filename|Size|SHA256):' meta
test "$(awk '/^SHA256:/{print $2}' meta)" = 9fb739482b77a4ca17b913d3d9dae8145599bd0a8a2f055fb868d264da1a2fdb
curl -fLsS --max-time 20 --proto '=https' 'https://deb.debian.org/debian/pool/main/f/fake-hwclock/fake-hwclock_0.12+nmu1_all.deb' -o clock.deb
echo '9fb739482b77a4ca17b913d3d9dae8145599bd0a8a2f055fb868d264da1a2fdb  clock.deb'|sha256sum -c -
dpkg-deb -R clock.deb root
find root -type f|sort
sha256sum root/sbin/fake-hwclock root/lib/systemd/system/fake-hwclock.service
```

### WPA 상태 전이와 패키지 상태 확인

WSL Ubuntu · SHA256 `dc8a80802f93ca8b5b967277dbc10128fd06dd7c35695f21a50a629fe636bdc6`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=NET:$(wpa_cli -i wlan0 status|grep -E '^(freq|wpa_state|pairwise_cipher)=' |xargs|tr ' ' .);echo OBS=DNS:$(systemctl is-active e850-remote-dns e850-tailscaled e850-access|xargs|tr ' ' .);echo OBS=ST:$(systemctl is-system-running);echo OBS=FREE:$(df -Pk / |awk 'END{print $4}');echo OBS=USER:$(id -Gn e850|xargs|tr ' ' .);echo OBS=MODE:$(ls -ld /var/log/journal/*/|awk '{print $1}')","journalctl -b -u wpa_supplicant@wlan0 -u systemd-networkd -o short-monotonic --no-pager |sed -nE 's/^\\[ *([0-9.]+)\\].*(CTRL-EVENT-EAP-SUCCESS|CTRL-EVENT-CONNECTED|CTRL-EVENT-ASSOC-REJECT|CTRL-EVENT-EAP-FAILURE|DHCPv4 address|CTRL-EVENT-DISCONNECTED|CTRL-EVENT-EAP-TLS-CERT-ERROR|duration=[0-9]+|CTRL-EVENT-SSID-REENABLED|reason=[A-Z_]+).*/OBS=TIME:\\1:\\2/p' |tr ' ' _|tail -12;echo OBS=BAND:$(wpa_cli -i wlan0 signal_poll |grep -E '^(RSSI|FREQUENCY)='|xargs|tr ' ' .)","journalctl -b -u wpa_supplicant@wlan0 --no-pager -o short-monotonic |awk '$2+0>600'|grep -Eio 'CTRL-EVENT-[A-Z_-]+|EAP: [a-zA-Z-]+|EAP-TTLS: [A-Za-z -]+|unknown CA|TLS: [A-Za-z -]+|reason=[A-Z0-9_]+|freq=[0-9]+|Authentication with|timed out|certificate (is )?(not yet valid|[a-z-]+)|auth_failures=[0-9]+|duration=[0-9]+|status_code=[0-9]+'|tail -35 |sed -E 's/ /_/g;s/^/OBS=EAP:/'","echo OBS=DEP:$(dpkg-query -W -f='${Status}' fake-hwclock 2>/dev/null |xargs|tr ' ' .);echo OBS=PKG:$(dpkg --audit|wc -l);echo OBS=CLOCK:$(date +%s);echo OBS=DM:$(dmesg|tail -50|grep -Eio 'slsi_[A-Za-z0-9_]+(connect|auth|assoc|timeout|disconnect|roam)[a-z_]*|reason( code)?[=: ]+[0-9]+|status( code)?[=: ]+[0-9]+' |sort|uniq -c|xargs|tr ' ' . |cut -c1-170)"]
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

### 등록한 인터페이스에서 한 차례 supplicant 재초기화

WSL Ubuntu · SHA256 `a702c261995864ac4030ba495c84c5faf0976bbdfe156f168740bb3b5720b56d`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=BEFORE:$(wpa_cli -i wlan0 status|grep ^wpa_state=);echo OBS=RECENT:$(journalctl -b -u wpa_supplicant@wlan0 -o short-monotonic --no-pager|awk '$2+0>412 && /CTRL-EVENT-EAP-TLS-CERT-ERROR|CTRL-EVENT-EAP-FAILURE/ {n++}END{print n+0}');echo OBS=UTC:$(date +%s);echo OBS=RING:$(python3 -I -c 'import os;print(os.read(os.open(\"/dev/kmsg\",os.O_RDONLY|os.O_NONBLOCK),65536).split(b\",\")[1].decode())');echo OBS=EX:$(ls /etc/fake-hwclock* 2>/dev/null|wc -l)","u=wpa_supplicant@wlan0; r=$(journalctl -b -u \"$u\" -o short-monotonic --no-pager|awk '$2+0>412&&/CTRL-EVENT-EAP-TLS-CERT-ERROR|CTRL-EVENT-EAP-FAILURE/{n++}END{print n+0}'); if test \"$r\" = 0 && test \"$(cat /sys/class/net/wlan0/carrier)\" = 0 && test \"$(date +%s)\" -ge 1797473165 && wpa_cli -i wlan0 status|grep -Eq '^wpa_state=(SCANNING|DISCONNECTED)$';then systemctl restart \"$u\";echo OBS=NEW_SUP;else echo OBS=KEEP;fi;echo OBS=STATE:$(systemctl is-active \"$u\")","echo OBS=CHECK:$(command -v dpkg-deb);echo OBS=V:$(fallocate --help|grep -c -- --dig-holes);echo OBS=LW:$(test -d /var/lib/dpkg/updates && ls /var/lib/dpkg/updates |wc -l);echo OBS=MM:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=TYPE:$(findmnt -nro SOURCE,FSTYPE /|tr ' ' .);echo OBS=TMP:$(findmnt -nro FSTYPE /run);echo OBS=CLOCK:$(stat -c %Y /etc/wpa_supplicant/wpa_supplicant-wlan0.conf)"]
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

### 접속 복구 후 Windows 자동 창

WSL Ubuntu · SHA256 `d34d04dc08d9c00dcdfb33acc0336a15d72b166eab355c94d3bd6bb9b3006200`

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

### 동일 부팅의 SSH·SFTP·원격 서비스 확인

WSL Ubuntu · SHA256 `321b8778035d64c58cb069d46879291879de5d51c91cc702b628ca49630883b1`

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
assert re.fullmatch('[0-9a-f]{64}',boot) and boot not in ('31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a')
assert boot=='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
print('BOOT',boot,flush=True)
import gzip
data=gzip.decompress(ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';gzip -1c /run/e850-platform-startup.kmsg'))
import re
print('HASH',hashlib.sha256(data).hexdigest())
seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',data)]
assert 0<len(data)<8388608 and seq==list(range(len(seq)))
print('SSH_NEW',seq[-1],len(data))
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-cold-start-',delete=False) as f:
 f.write(data)
 print(P(f.name).name)
a=re.findall(rb'E850_CORE TEMP ([A-Z0-9_]+) (\d+)',data)
print('TEMP',[(k.decode(),int(t)) for k,t in a],data.count(b'E850_CORE CORE_BASIC_RUNTIME_PASS'))
print(ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';cut -d. -f1 /proc/uptime; cat /sys/devices/system/cpu/online /sys/class/thermal/thermal_zone*/temp /sys/fs/ext4/mmcblk0p24/errors_count /sys/class/net/wlan0/carrier /sys/module/ems/parameters/scheduler_ready;wc -l </proc/modules;systemctl is-system-running || :;systemctl is-active e850-platform e850-access e850-wifi e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850 || :; if test -S /run/e850-camera/preview.sock && ! test -e /run/e850-camera/latest;then echo IDLE;fi').decode())
assert len(a)==9 and all(5000<=int(t)<76000 and int(t)!=10000 for k,t in a)
assert all({k.replace(b'_THERMAL',b'') for k,t in a[i:i+3]}=={b'G3D',b'LITTLE0',b'LITTLE1'} for i in (0,3,6))
assert data.count(b'E850_CORE CORE_BASIC_RUNTIME_PASS')==1 and b'E850_CORE STOP' not in data
code=r'''import json,subprocess as s,os,pwd,hashlib,sys
from pathlib import Path as p
v=lambda q:p(q).read_text().strip()
boot=hashlib.sha256(v('/proc/sys/kernel/random/boot_id').encode()).hexdigest()
assert boot==sys.argv[1] and os.getuid()==1000
def run(*a):
 return s.check_output(a,text=True,timeout=6).strip()
state={}
for unit in ['e850-platform','e850-wifi','wpa_supplicant@wlan0','e850-remote-dns','e850-tailscaled','e850-access','e850-desktop@e850','e850-xfce@e850','e850-camera@e850','e850-camera-icon@e850']:
 row=dict(x.split('=',1) for x in run('systemctl','show',unit,'-p','ActiveState','-p','NRestarts','-p','ActiveEnterTimestampMonotonic').splitlines())
 state[unit]=[row['ActiveState'],int(row['NRestarts']),round(float(row['ActiveEnterTimestampMonotonic'])/1e6,3)]
d={'boot':boot,'units':state,'uptime':int(float(v('/proc/uptime').split()[0])),'sys':run('systemctl','is-system-running'),'net':v('/sys/class/net/wlan0/carrier'),'cpu':v('/sys/devices/system/cpu/online'),'root':run('findmnt','-rn','-o','SOURCE,FSTYPE','/'),'storage':int(v('/sys/fs/ext4/mmcblk0p24/errors_count')),'cam_freq':int(v('/sys/class/devfreq/17000040.devfreq_cam/cur_freq')),'runtime':[v('/sys/bus/platform/devices/'+dev+'/power/runtime_status') for dev in ('14410000.is_sensor1','14430000.exynos_is')]}
for path in ('/sys/class/udc/13600000.dwc3/state','/sys/class/drm/card0-HDMI-A-1/status'):
 try:d[p(path).parent.name]=v(path)
 except OSError:d[p(path).parent.name]='unavailable'
d['idle']=p('/run/e850-camera/preview.sock').is_socket() and not p('/run/e850-camera/latest').exists()
d['icon']=hashlib.sha256(p('/run/e850-desktop-e850/workspace/Desktop/OV5647.desktop').read_bytes()).hexdigest()
d['dns']=hashlib.sha256(p('/etc/systemd/system/e850-remote-dns.service').read_bytes()).hexdigest()
d['netdev']=sorted(i for i in os.listdir('/sys/class/net') if i in ('wlan0','tailscale0','eth0','usb0') and v('/sys/class/net/'+i+'/operstate') in ('up','unknown'))
print(json.dumps(d))
'''
compile(code,'state','exec')
z=json.loads(ssh('python3 -I - '+boot,code.encode()))
print(json.dumps(z))
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-state-',suffix='.json',delete=False) as f:
 d=json.dumps(z,sort_keys=True,indent=2).encode();f.write(d);print(P(f.name).name,hashlib.sha256(d).hexdigest())
assert z['dns']=='f2e4a5558385d5f3cd4751312f479bc10281b486d03ccd914622f36c5bf559b5' and z['icon']=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
assert z['sys']=='running' and z['net']=='1' and z['cpu']=='0-7' and z['storage']==0 and z['root']=='/dev/mmcblk0p24 ext4'
assert all(u[0]=='active' and u[1]==0 and u[2]>0 for u in z['units'].values())
PY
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
import secrets
pin='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
dest='e850-dc-icon-'+secrets.token_hex(8)+'.desktop.txt'
winpath=cfg.rsplit('\\',1)[0]+'\\'+dest
path=P(s.check_output(['wslpath','-u',winpath],text=True).strip())
assert not path.exists() and not path.is_symlink()
get='get /run/e850-desktop-e850/workspace/Desktop/OV5647.desktop "'+winpath.replace('\\','/')+'"\n'
r=s.run(['sftp.exe','-q','-b','-','-F',cfg,'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850'],input=get.encode(),capture_output=True,timeout=18)
if r.returncode:print('SFTP_ERROR',r.returncode,[x for x in ['Permission denied','No such file','not found','Failure','closed','error','couldn'] if x in r.stderr.decode(errors='replace')]);raise SystemExit(1)
b=path.read_bytes()
assert hashlib.sha256(b).hexdigest()==pin and b==P('tools/desktop/OV5647.desktop').read_bytes()
print('SFTP_ICON_OK',dest,len(b),pin)
PY
```

### 원본 시각 도구와 빈 블록 회수 대역 시험

WSL Ubuntu · SHA256 `5ef5170fce220459fdf7a4a4e2b861d4ccf7a12f8e6095aa30428de8f9391589`

```bash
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

pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','71c3284257f762a324275a2b10f0444b3b5d0498ea138fc252640d1147bb5e80')
pr=once(pr,'self.last>1993','self.last>2068')
pr=once(pr,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356\')', "b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\')")

import time
deb=P('/tmp/e850-debian-clock-3aI4mbxq/clock.deb').read_bytes()
assert sha(deb)=='9fb739482b77a4ca17b913d3d9dae8145599bd0a8a2f055fb868d264da1a2fdb'
pr=pr.replace('onsite-off','clock')
pr=pr[:pr.index(' parent=active.parent')]+""" def safe():
  drain()
  need(int(time.monotonic())<limit and g['thermal']()<76000 and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','guard')
 free=lambda:shutil.disk_usage('/boot').free
 need(cmd('findmnt','-nro','SOURCE,FSTYPE','/var/log/journal','-T')=='/dev/mmcblk0p24 ext4','journal volume')
 packzeros(P('/var/log/journal'),safe,free,282*1024**2)
 os.sync()
 def reserved():
  safe()
  need(free()>256*1024**2,'reserve')
 reserved()
 idle()
 install_clock(reserved)
 os.sync();reserved();idle()
 print('CLOCK_FINISH',mon.last,mon.peak,free(),flush=True)
"""+pr[pr.index("if __name__=='__main__':"):]
pr=once(pr,"'SOURCE,FSTYPE','/var/log/journal','-T'","'SOURCE,FSTYPE','-T','/var/log/journal'")
pr=once(pr,"shutil.disk_usage('/boot').free>256*1024**2 and read(","read(")
pr=once(pr,'def main(limit):',"import base64\nDEB=base64.b64decode("+repr(base64.b64encode(deb))+")\nHOST="+str(int(time.time()))+"\n"+"def packzeros(d,guard,free,goal):\n # Only closed journal fragments. Preserve every byte, ACL and inode.\n paths=sorted(d.glob('*/*.journal~'),key=lambda p:p.lstat().st_blocks,reverse=True)\n for p in paths:\n  if free()>goal:break\n  guard()\n  st=p.lstat()\n  need(stat.S_ISREG(st.st_mode) and p.resolve(strict=True)==p and st.st_nlink==1 and st.st_uid==0 and st.st_size<=32*1024**2,'archive')\n  opened=False\n  for q in P('/proc').glob('[0-9]*/fd/*'):\n   try:opened |= os.readlink(q)==str(p)\n   except (FileNotFoundError,ProcessLookupError):pass\n  if opened:continue\n  with p.open('rb') as f:\n   b=f.read()\n   if b.count(bytes(4096))<64:continue\n   before=sha(b)\n   need(len(b)==st.st_size and p.stat().st_ino==st.st_ino,'archive change')\n   s.run(['/usr/bin/fallocate','--dig-holes',str(p)],check=True,timeout=16)\n   os.fsync(f.fileno());f.seek(0)\n   after=p.stat()\n   need(f.read()==b and (st.st_size,st.st_mode,st.st_uid,st.st_gid,st.st_ino)==(after.st_size,after.st_mode,after.st_uid,after.st_gid,after.st_ino),'mismatch')\n   os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))\n   print('SAME_BYTES',before,st.st_blocks-after.st_blocks,flush=True)\n   guard()\ndef install_clock(guard):\n root=P(__file__).parent\n need(root.parent==P('/run') and root.stat().st_uid==0 and root.stat().st_mode&0o777==0o700,'staging')\n pkg=root/'fake-hwclock.deb'\n need(sha(DEB)=='9fb739482b77a4ca17b913d3d9dae8145599bd0a8a2f055fb868d264da1a2fdb' and len(DEB)==6336,'pkg')\n need(not any(os.path.lexists(x) for x in ('/sbin/fake-hwclock','/etc/fake-hwclock.data','/etc/default/fake-hwclock','/lib/systemd/system/fake-hwclock.service','/etc/systemd/system/fake-hwclock.service')),'not clean')\n need(not cmd('dpkg','--audit') and not set(cmd('ps','-eo','comm=').split()).intersection(['apt-get','apt','dpkg','unattended-upgr']),'dpkg')\n guard()\n with pkg.open('xb') as f:f.write(DEB)\n need(cmd('dpkg-deb','-f',str(pkg),'Package')=='fake-hwclock' and cmd('dpkg-deb','-f',str(pkg),'Version')=='0.12+nmu1','metadata')\n need(abs(time.time()-HOST)<180 and time.time()>=P('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf').stat().st_mtime,'system UTC')\n need(cmd('systemctl','is-active','e850-access')=='active' and 'wpa_state=COMPLETED' in cmd('wpa_cli','-i','wlan0','status').splitlines(),'time unverified')\n log=root/'dpkg.log'\n with log.open('xb') as f:\n  s.run(['dpkg','--install',str(pkg)],env=dict(os.environ,DEBIAN_FRONTEND='noninteractive'),check=True,timeout=45,stdout=f,stderr=s.STDOUT)\n guard()\n need(sha(P('/sbin/fake-hwclock').read_bytes())=='ad11fd33353586c445c50f2f33c4401d6e32944636feb932d619e61bf82f9c6c','clock tool')\n need(sha(P('/lib/systemd/system/fake-hwclock.service').read_bytes())=='3b43de77852012a09e72bc3a5dc9bba50eeebea3ceaee1c1fc6884a5e0e1ee39','clock unit')\n s.run(['systemctl','daemon-reload'],check=True,timeout=16)\n need(not cmd('systemctl','show','fake-hwclock','-p','DropInPaths','--value'),'override')\n need(not re.search(r'(?m)^\\s*FORCE=force',read('/etc/default/fake-hwclock')),'force mode')\n need(abs(time.time()-int(cmd('date','-u','-d',read('/etc/fake-hwclock.data'),'+%s')))<60,'saved time')\n s.run(['systemctl','enable','--now','fake-hwclock.service'],check=True,timeout=18)\n need(cmd('systemctl','is-enabled','fake-hwclock')=='enabled' and cmd('systemctl','is-active','fake-hwclock')=='active','clock state')\n need('sysinit.target' in cmd('systemctl','show','fake-hwclock','-p','Before','--value').split() and 'sysinit.target' in cmd('systemctl','show','e850-wifi','-p','After','--value').split(),'ordering')\n guard()\n need(not cmd('dpkg','--audit'),'package finish')\n print('CLOCK_ACTIVE',sha(log.read_bytes()),read('/etc/fake-hwclock.data'),flush=True)\n"+'def main(limit):')
assert 'poweroff' not in pr and "'reboot'" not in pr
compile(pr,'clock','exec')

import tempfile
g={'__name__':'verify'}
exec(pr,g)
with tempfile.TemporaryDirectory() as tmp:
 d=P(tmp);z=d/'s';z.mkdir();p=z/'system-a.journal~'
 b=bytes(512*1024)+os.urandom(32768)+bytes(512*1024)
 p.write_bytes(b);other=z/'system.journal';other.write_bytes(b)
 a=p.stat().st_blocks
 def yes():pass
 def no():raise RuntimeError('stop')
 try:g['packzeros'](d,no,lambda:0,1)
 except RuntimeError as e:assert str(e)=='stop'
 else:raise AssertionError
 assert p.stat().st_blocks==a
 fix=g['packzeros']
 if os.getuid()!=0:
  import inspect
  safe=pr[pr.index('def packzeros'):pr.index('def install_clock')]
  exec(once(safe,'st.st_uid==0','st.st_uid==os.getuid()'),g)
  fix=g['packzeros']
 fix(d,yes,lambda:0,1)
 assert p.stat().st_blocks<a and other.stat().st_blocks==a and p.read_bytes()==other.read_bytes()==b
 print('ZERO DECREASE',a,p.stat().st_blocks)
 test=d/'date';test.write_text('#!/bin/sh\ncase "$*" in *"-s "*) echo REQUEST ;; *"-d "*) exec /usr/bin/date "$@";; *"+%s"*) echo "$SIM";; *) echo "2026-12-17 02:00:00";;esac\n');test.chmod(0o700)
 f=d/'clock';env={'PATH':tmp+':/usr/bin:/bin','FILE':str(f),'SIM':'1797473000'}
 cmd=['/bin/sh','/tmp/e850-debian-clock-3aI4mbxq/root/sbin/fake-hwclock']
 sp.run(cmd+['save'],env=env,check=True)
 assert f.read_text().strip()=='2026-12-17 02:00:00'
 for now,restore in [('1777319700',True),('1797475000',False)]:
  v=sp.check_output(cmd+['load'],env=dict(env,SIM=now),text=True)
  assert ('REQUEST' in v)==restore
 print('CLOCK SAVE OLD NEW OK')
PY
```

### Debian 시각 보존 기능과 서비스 순서 설치

WSL Ubuntu · SHA256 `535426fe5b424237b77e27bccbb61af63a928b333127d6b7dd879604112ea859`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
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

pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','71c3284257f762a324275a2b10f0444b3b5d0498ea138fc252640d1147bb5e80')
pr=once(pr,'self.last>1993','self.last>2068')
pr=once(pr,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356\')', "b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\')")

import time
deb=P('/tmp/e850-debian-clock-3aI4mbxq/clock.deb').read_bytes()
assert sha(deb)=='9fb739482b77a4ca17b913d3d9dae8145599bd0a8a2f055fb868d264da1a2fdb'
pr=pr.replace('onsite-off','clock')
pr=pr[:pr.index(' parent=active.parent')]+""" def safe():
  drain()
  need(int(time.monotonic())<limit and g['thermal']()<76000 and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','guard')
 free=lambda:shutil.disk_usage('/boot').free
 need(cmd('findmnt','-nro','SOURCE,FSTYPE','/var/log/journal','-T')=='/dev/mmcblk0p24 ext4','journal volume')
 packzeros(P('/var/log/journal'),safe,free,282*1024**2)
 os.sync()
 def reserved():
  safe()
  need(free()>256*1024**2,'reserve')
 reserved()
 idle()
 install_clock(reserved)
 os.sync();reserved();idle()
 print('CLOCK_FINISH',mon.last,mon.peak,free(),flush=True)
"""+pr[pr.index("if __name__=='__main__':"):]
pr=once(pr,"'SOURCE,FSTYPE','/var/log/journal','-T'","'SOURCE,FSTYPE','-T','/var/log/journal'")
pr=once(pr,"shutil.disk_usage('/boot').free>256*1024**2 and read(","read(")
pr=once(pr,'def main(limit):',"import base64\nDEB=base64.b64decode("+repr(base64.b64encode(deb))+")\nHOST="+str(int(time.time()))+"\n"+"def packzeros(d,guard,free,goal):\n # Only closed journal fragments. Preserve every byte, ACL and inode.\n paths=sorted(d.glob('*/*.journal~'),key=lambda p:p.lstat().st_blocks,reverse=True)\n for p in paths:\n  if free()>goal:break\n  guard()\n  st=p.lstat()\n  need(stat.S_ISREG(st.st_mode) and p.resolve(strict=True)==p and st.st_nlink==1 and st.st_uid==0 and st.st_size<=32*1024**2,'archive')\n  opened=False\n  for q in P('/proc').glob('[0-9]*/fd/*'):\n   try:opened |= os.readlink(q)==str(p)\n   except (FileNotFoundError,ProcessLookupError):pass\n  if opened:continue\n  with p.open('rb') as f:\n   b=f.read()\n   if b.count(bytes(4096))<64:continue\n   before=sha(b)\n   need(len(b)==st.st_size and p.stat().st_ino==st.st_ino,'archive change')\n   s.run(['/usr/bin/fallocate','--dig-holes',str(p)],check=True,timeout=16)\n   os.fsync(f.fileno());f.seek(0)\n   after=p.stat()\n   need(f.read()==b and (st.st_size,st.st_mode,st.st_uid,st.st_gid,st.st_ino)==(after.st_size,after.st_mode,after.st_uid,after.st_gid,after.st_ino),'mismatch')\n   os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))\n   print('SAME_BYTES',before,st.st_blocks-after.st_blocks,flush=True)\n   guard()\ndef install_clock(guard):\n root=P(__file__).parent\n need(root.parent==P('/run') and root.stat().st_uid==0 and root.stat().st_mode&0o777==0o700,'staging')\n pkg=root/'fake-hwclock.deb'\n need(sha(DEB)=='9fb739482b77a4ca17b913d3d9dae8145599bd0a8a2f055fb868d264da1a2fdb' and len(DEB)==6336,'pkg')\n need(not any(os.path.lexists(x) for x in ('/sbin/fake-hwclock','/etc/fake-hwclock.data','/etc/default/fake-hwclock','/lib/systemd/system/fake-hwclock.service','/etc/systemd/system/fake-hwclock.service')),'not clean')\n need(not cmd('dpkg','--audit') and not set(cmd('ps','-eo','comm=').split()).intersection(['apt-get','apt','dpkg','unattended-upgr']),'dpkg')\n guard()\n with pkg.open('xb') as f:f.write(DEB)\n need(cmd('dpkg-deb','-f',str(pkg),'Package')=='fake-hwclock' and cmd('dpkg-deb','-f',str(pkg),'Version')=='0.12+nmu1','metadata')\n need(abs(time.time()-HOST)<180 and time.time()>=P('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf').stat().st_mtime,'system UTC')\n need(cmd('systemctl','is-active','e850-access')=='active' and 'wpa_state=COMPLETED' in cmd('wpa_cli','-i','wlan0','status').splitlines(),'time unverified')\n log=root/'dpkg.log'\n with log.open('xb') as f:\n  s.run(['dpkg','--install',str(pkg)],env=dict(os.environ,DEBIAN_FRONTEND='noninteractive'),check=True,timeout=45,stdout=f,stderr=s.STDOUT)\n guard()\n need(sha(P('/sbin/fake-hwclock').read_bytes())=='ad11fd33353586c445c50f2f33c4401d6e32944636feb932d619e61bf82f9c6c','clock tool')\n need(sha(P('/lib/systemd/system/fake-hwclock.service').read_bytes())=='3b43de77852012a09e72bc3a5dc9bba50eeebea3ceaee1c1fc6884a5e0e1ee39','clock unit')\n s.run(['systemctl','daemon-reload'],check=True,timeout=16)\n need(not cmd('systemctl','show','fake-hwclock','-p','DropInPaths','--value'),'override')\n need(not re.search(r'(?m)^\\s*FORCE=force',read('/etc/default/fake-hwclock')),'force mode')\n need(abs(time.time()-int(cmd('date','-u','-d',read('/etc/fake-hwclock.data'),'+%s')))<60,'saved time')\n s.run(['systemctl','enable','--now','fake-hwclock.service'],check=True,timeout=18)\n need(cmd('systemctl','is-enabled','fake-hwclock')=='enabled' and cmd('systemctl','is-active','fake-hwclock')=='active','clock state')\n need('sysinit.target' in cmd('systemctl','show','fake-hwclock','-p','Before','--value').split() and 'sysinit.target' in cmd('systemctl','show','e850-wifi','-p','After','--value').split(),'ordering')\n guard()\n need(not cmd('dpkg','--audit'),'package finish')\n print('CLOCK_ACTIVE',sha(log.read_bytes()),read('/etc/fake-hwclock.data'),flush=True)\n"+'def main(limit):')
assert 'poweroff' not in pr and "'reboot'" not in pr
compile(pr,'clock','exec')

code=pr
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
stage='/run/e850-clock-'+token
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --collect --unit=e850-clock-{token} --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply clock 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
print('CHECK_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
extra.append(f'for i in $(seq 1 54);do systemctl is-active --quiet e850-clock-{token} || break; sleep .25;done; tail -n 16 {stage}/log|sed -E "s/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/" ;echo OBS=END:$(systemctl show -p Result --value e850-clock-{token} || true)')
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

### 종료된 설치 유닛과 실제 활성 상태 판정

WSL Ubuntu · SHA256 `e74d1736862ba7b595fc0921afe4b70b1533de76fc9e1bdfc6ca1b1e71d9965c`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","dir=/run/e850-clock-37da00006d98; echo OBS=LIVE:$(systemctl is-active e850-clock-37da00006d98);echo OBS=SHA:$(sha256sum \"$dir\"/apply|cut -c1-64);tail -n 19 \"$dir\"/log |sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/';echo OBS=DF:$(df -Pk /|awk 'END{print $4}');echo OBS=TIME:$(date +%s)","echo OBS=STATE:$(systemctl is-active fake-hwclock.service);echo OBS=ENABLE:$(systemctl is-enabled fake-hwclock.service||:);echo OBS=FILE:$(stat -c %Y /etc/fake-hwclock.data 2>/dev/null||echo unknown);echo OBS=PKG:$(dpkg-query -W -f='${Version}' fake-hwclock 2>/dev/null || echo absent);echo OBS=STATUS:$(systemctl is-system-running);echo OBS=ERROR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=TIME:$(date +%s)"]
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

### USB 콘솔과 systemd 종료 수신 경로

WSL Ubuntu · SHA256 `8b9c7b3fbccbbceaa52a6c13b549be33fb3b58960f560d2e6d9b4fe17d96517c`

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
 if r.returncode or r.stderr:print('CHECK',r.returncode,len(r.stderr))
 return r.stdout
code="""set -eu
test $(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64) = b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f
systemctl list-units --all --no-pager --no-legend |grep -E 'ttyGS|gadget|usb.*service|acm|e850.*(core|console)'|awk '{print $1,$3,$4}' |head -15
ls -ld /lib/systemd/system-shutdown /dev/ttyGS0 /dev/console /lib/systemd/systemd-shutdown
ls -la /lib/systemd/system-shutdown |head -8
findmnt -nro SOURCE,FSTYPE,OPTIONS /|cut -c1-100
cat /sys/class/udc/13600000.dwc3/state /proc/consoles
cat /sys/fs/ext4/mmcblk0p24/errors_count
df -Pk / |tail -1|awk '{print $4}'
systemctl is-active fake-hwclock e850-camera@e850 e850-access || :
stat -c '%s %a %u' /etc/fake-hwclock.data || :
"""
print(ssh(code+"\n",None).decode())
PY
```

### 저장장치와 종료 관측의 현물 전제 조건

WSL Ubuntu · SHA256 `56a507da1e6f0530b56904e8db62b6fe470255fd22a9277a55c6c894ea17b8a9`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=ROOT:$(awk '$2==\"/\" {print $1\".\"$3\".\"$4}' /proc/mounts|tr '-' _);echo OBS=BOOTDEV:$(cat /sys/class/block/mmcblk0p24/dev);echo OBS=TTY:$(stat -c %t.%T.%u /dev/ttyGS0);echo OBS=RO:$(awk '$3==\"ext4\"{n++}END{print n}' /proc/mounts);echo OBS=SECS:$(date +%s);echo OBS=FS:$(df -Pk /|awk 'END{print $4}');echo OBS=D:$(readlink -f /lib/systemd/system-shutdown);echo OBS=SD:$(sha256sum /lib/systemd/systemd-shutdown|cut -c1-64);echo OBS=SH:$(ls /lib/systemd/system-shutdown |wc -l)","echo OBS=STATE:$(systemctl is-system-running);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .);echo OBS=SSID:$(wpa_cli -i wlan0 status|grep -E '^(freq|wpa_state|pairwise_cipher)='|xargs|tr ' ' .);echo OBS=RING:$(python3 -I -c 'import os;print(os.read(os.open(\"/dev/kmsg\",os.O_RDONLY|os.O_NONBLOCK),65536).split(b\",\")[1].decode())');echo OBS=WHEN:$(cat /sys/class/rtc/rtc0/since_epoch);echo OBS=K:$(cat /sys/block/mmcblk0boot1/force_ro);echo OBS=CAM:$(test -e /run/e850-camera/latest && echo busy||echo idle)","journalctl -b -u wpa_supplicant@wlan0 -u systemd-networkd --no-pager -o short-monotonic |sed -nE 's/^\\[ *([0-9.]+)\\].*(CTRL-EVENT-EAP-SUCCESS|CTRL-EVENT-CONNECTED|DHCPv4 address).*/OBS=AT:\\1:\\2/p'|tr ' ' _|tail -4;echo OBS=RE:$(test -r /proc/self/mountinfo && test -c /dev/ttyGS0 && test -x /usr/bin/timeout && test -x /usr/bin/awk && echo ok);echo OBS=CONSOLE:$(stty -F /dev/ttyGS0 speed);echo OBS=CLOCK:$(systemctl is-active fake-hwclock);echo OBS=SYS:$(readlink /proc/1/exe)"]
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

### 종료 출력의 정상·오류·다른 부팅 대역

WSL Ubuntu · SHA256 `429d3f55df74beca24236a893e40cca932de9ab2f1172fac06cafe45f037619c`

```bash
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

pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','71c3284257f762a324275a2b10f0444b3b5d0498ea138fc252640d1147bb5e80')
pr=once(pr,'self.last>1993','self.last>2068')
pr=once(pr,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356\')', "b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\')")
dir=P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e'
t=(dir/'target.json').read_bytes()
assert sha(t)=='63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9'
thermal=json.loads(t)
assert len(thermal)==20 and all(sha((dir/'candidate'/k).read_bytes())==v for k,v in thermal.items())
assert {k for k in thermal if thermal[k]!=c['ctx']['dest'][k]}=={'core/core.sh','trial-initramfs.cpio.gz','boot-identity.json','trial-boot-plan.json'}

import time
assert sha((P.home()/'.local/share/e850-evidence/e850-cold-start-6n8ii4xw').read_bytes())=='71c3284257f762a324275a2b10f0444b3b5d0498ea138fc252640d1147bb5e80'
hook="#!/bin/sh\n# Read-only status for this one requested poweroff, no power control.\nset -eu\n[ \"$1\" = poweroff ] || exit 0\n[ \"$(head -c36 /proc/sys/kernel/random/boot_id | sha256sum | cut -c1-64)\" = b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f ] || exit 0\n[ -c /dev/ttyGS0 ] || exit 0\nflag=HOLD\nsaved=$(date -u -d \"$(cat /etc/fake-hwclock.data)\" +%s) || saved=0\nnow=$(date -u +%s)\nif awk '$3==\"ext4\" {if ($4!~/^ro(,|$)/) bad=1; if ($2==\"/\" && $1==\"/dev/mmcblk0p24\") root=1} END{exit !(root && !bad)}' /proc/mounts &&\n   [ \"$saved\" -ge MIN_EPOCH ] && [ \"$saved\" -le \"$now\" ] && [ \"$((now-saved))\" -le 120 ] &&\n   [ \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 ]; then\n   flag=ROOT_RO_CLOCK_SAVED\nfi\n/usr/bin/timeout 3 /bin/sh -c 'printf \"\\nE850_%s_b9131a0a_%s\\n\" \"$1\" \"$2\" > /dev/ttyGS0' sh \"$flag\" \"$saved\"\nsleep 1\n".replace('MIN_EPOCH',str(int(time.time())-20))
sp.run(['sh','-n'],input=hook.encode(),check=True)
pr=once(pr,"sys.argv[1]=='onsite-off' and sys.argv[2]","sys.argv[1] in ('verify','off') and sys.argv[2]")
pr=pr.replace("sys.argv[1]=='onsite-off' else","sys.argv[1] in ('verify','off') else")
pr=once(pr,"  pair_inventory(peer,DEST,0o755,dev)",f"""  pair_inventory(peer,{thermal!r},0o755,dev)
  guard()
  pair_inventory(P('/boot/e850-early-b6609ba6'),DEST,0o755,dev)""")
pr=once(pr," need(sys.argv[1]=='onsite-off','not normal')",r""" need(sha(P('/lib/systemd/systemd-shutdown').read_bytes())=='ad0ba4aeb1a5bf97ed5eff1b04cde7a129c987cdfed0cf10817d8b5b45fc6181','shutdown code')
 need(cmd('systemctl','is-enabled','fake-hwclock')=='enabled' and cmd('systemctl','is-active','fake-hwclock')=='active','clock not enabled')
 need(sha(P('/lib/systemd/system/fake-hwclock.service').read_bytes())=='3b43de77852012a09e72bc3a5dc9bba50eeebea3ceaee1c1fc6884a5e0e1ee39','clock unit')
 need(sha(P('/sbin/fake-hwclock').read_bytes())=='ad11fd33353586c445c50f2f33c4401d6e32944636feb932d619e61bf82f9c6c','clock executable')
 need(0<=time.time()-int(cmd('date','-u','-d',read('/etc/fake-hwclock.data'),'+%s'))<=3600,'clock stale')
 need('wpa_state=COMPLETED' in cmd('wpa_cli','-i','wlan0','status').splitlines() and sha(P('/etc/systemd/system/e850-remote-dns.service').read_bytes())=='f2e4a5558385d5f3cd4751312f479bc10281b486d03ccd914622f36c5bf559b5','wlan')
 hdir=P('/usr/lib/systemd/system-shutdown')
 need(hdir.resolve(strict=True)==hdir and hdir.samefile('/lib/systemd/system-shutdown') and hdir.stat().st_uid==0 and not hdir.stat().st_mode&0o022 and not list(hdir.iterdir()),'shutdown dir')
 need(P('/dev/ttyGS0').is_char_device() and read('/sys/class/udc/13600000.dwc3/state')=='configured','acm')
 need(cmd('findmnt','-nro','SOURCE,FSTYPE','/')=='/dev/mmcblk0p24 ext4','root')
 guard()
 idle()
 if sys.argv[1]=='verify':
  print('OFF_READY',mon.last,mon.peak,flush=True)
  return
 need(sys.argv[1]=='off','not normal')
 h=hdir/'e850-acm-readback-b9131a0a'
 with h.open('xb') as f:
  f.write(HOOK);f.flush();os.fchmod(f.fileno(),0o700);os.fsync(f.fileno())
 fd=os.open(hdir,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
 identity(h,len(HOOK),sha(HOOK))
 need(h.stat().st_mode&0o7777==0o700,'hook mode')
 s.run(['/bin/sh','-n',str(h)],check=True,timeout=3)
 s.run(['/bin/sh',str(h),'check'],check=True,timeout=3)
 both()
 guard()
 idle()
 drain()""")
pr="HOOK="+repr(hook.encode())+"\n"+pr
assert pr.count("s.run(['systemctl','poweroff']")==1 and 'onsite-off' not in pr and 'reboot' not in pr
compile(pr,'shutdown','exec')

import tempfile
def check(root='ro,noatime',lag=3,count=0,mode='poweroff',extra='',identity=True):
 with tempfile.TemporaryDirectory() as t:
  p=P(t); (p/'id').write_text('test')
  x=once(hook,'/proc/sys/kernel/random/boot_id',str(p/'id')).replace('b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f',sha(b'test' if identity else b'no'))
  x=x.replace('[ -c /dev/ttyGS0 ]','[ -d '+t+' ]').replace('/dev/ttyGS0',str(p/'log')).replace('/proc/mounts',str(p/'mounts')).replace('/etc/fake-hwclock.data',str(p/'time')).replace('/sys/fs/ext4/mmcblk0p24/errors_count',str(p/'errors')).replace('sleep 1','true')
  (p/'mounts').write_text('/dev/mmcblk0p24 / ext4 '+root+' 0 0\n'+extra)
  (p/'time').write_text('@'+str(int(time.time())-lag))
  (p/'errors').write_text(str(count))
  sp.run(['sh','-s','--',mode],input=x.encode(),check=True)
  return (p/'log').read_text() if (p/'log').exists() else ''
assert re.fullmatch(r'\nE850_ROOT_RO_CLOCK_SAVED_b9131a0a_[0-9]{10}\n',check())
assert 'E850_HOLD_' in check('rw,noatime') and 'E850_HOLD_' in check(lag=300) and 'E850_HOLD_' in check(count=1)
assert not check(mode='reboot') and not check(identity=False)
assert 'E850_HOLD_' in check(extra='/dev/mmcblk0p24 /etc/x ext4 rw 0 0\n')
print('READBACK 1+6')
PY
```

### 실제 종료 직전 조건 및 원본 검증

WSL Ubuntu · SHA256 `840097f39653cceece4c5e89cb35facb46d92ad21f8d393c81bce7c0d9b72ce8`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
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

pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','71c3284257f762a324275a2b10f0444b3b5d0498ea138fc252640d1147bb5e80')
pr=once(pr,'self.last>1993','self.last>2068')
pr=once(pr,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356\')', "b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\')")
dir=P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e'
t=(dir/'target.json').read_bytes()
assert sha(t)=='63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9'
thermal=json.loads(t)
assert len(thermal)==20 and all(sha((dir/'candidate'/k).read_bytes())==v for k,v in thermal.items())
assert {k for k in thermal if thermal[k]!=c['ctx']['dest'][k]}=={'core/core.sh','trial-initramfs.cpio.gz','boot-identity.json','trial-boot-plan.json'}

import time
assert sha((P.home()/'.local/share/e850-evidence/e850-cold-start-6n8ii4xw').read_bytes())=='71c3284257f762a324275a2b10f0444b3b5d0498ea138fc252640d1147bb5e80'
hook="#!/bin/sh\n# Read-only status for this one requested poweroff, no power control.\nset -eu\n[ \"$1\" = poweroff ] || exit 0\n[ \"$(head -c36 /proc/sys/kernel/random/boot_id | sha256sum | cut -c1-64)\" = b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f ] || exit 0\n[ -c /dev/ttyGS0 ] || exit 0\nflag=HOLD\nsaved=$(date -u -d \"$(cat /etc/fake-hwclock.data)\" +%s) || saved=0\nnow=$(date -u +%s)\nif awk '$3==\"ext4\" {if ($4!~/^ro(,|$)/) bad=1; if ($2==\"/\" && $1==\"/dev/mmcblk0p24\") root=1} END{exit !(root && !bad)}' /proc/mounts &&\n   [ \"$saved\" -ge MIN_EPOCH ] && [ \"$saved\" -le \"$now\" ] && [ \"$((now-saved))\" -le 120 ] &&\n   [ \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 ]; then\n   flag=ROOT_RO_CLOCK_SAVED\nfi\n/usr/bin/timeout 3 /bin/sh -c 'printf \"\\nE850_%s_b9131a0a_%s\\n\" \"$1\" \"$2\" > /dev/ttyGS0' sh \"$flag\" \"$saved\"\nsleep 1\n".replace('MIN_EPOCH',str(int(time.time())-20))
sp.run(['sh','-n'],input=hook.encode(),check=True)
pr=once(pr,"sys.argv[1]=='onsite-off' and sys.argv[2]","sys.argv[1] in ('verify','off') and sys.argv[2]")
pr=pr.replace("sys.argv[1]=='onsite-off' else","sys.argv[1] in ('verify','off') else")
pr=once(pr,"  pair_inventory(peer,DEST,0o755,dev)",f"""  pair_inventory(peer,{thermal!r},0o755,dev)
  guard()
  pair_inventory(P('/boot/e850-early-b6609ba6'),DEST,0o755,dev)""")
pr=once(pr," need(sys.argv[1]=='onsite-off','not normal')",r""" need(sha(P('/lib/systemd/systemd-shutdown').read_bytes())=='ad0ba4aeb1a5bf97ed5eff1b04cde7a129c987cdfed0cf10817d8b5b45fc6181','shutdown code')
 need(cmd('systemctl','is-enabled','fake-hwclock')=='enabled' and cmd('systemctl','is-active','fake-hwclock')=='active','clock not enabled')
 need(sha(P('/lib/systemd/system/fake-hwclock.service').read_bytes())=='3b43de77852012a09e72bc3a5dc9bba50eeebea3ceaee1c1fc6884a5e0e1ee39','clock unit')
 need(sha(P('/sbin/fake-hwclock').read_bytes())=='ad11fd33353586c445c50f2f33c4401d6e32944636feb932d619e61bf82f9c6c','clock executable')
 need(0<=time.time()-int(cmd('date','-u','-d',read('/etc/fake-hwclock.data'),'+%s'))<=3600,'clock stale')
 need('wpa_state=COMPLETED' in cmd('wpa_cli','-i','wlan0','status').splitlines() and sha(P('/etc/systemd/system/e850-remote-dns.service').read_bytes())=='f2e4a5558385d5f3cd4751312f479bc10281b486d03ccd914622f36c5bf559b5','wlan')
 hdir=P('/usr/lib/systemd/system-shutdown')
 need(hdir.resolve(strict=True)==hdir and hdir.samefile('/lib/systemd/system-shutdown') and hdir.stat().st_uid==0 and not hdir.stat().st_mode&0o022 and not list(hdir.iterdir()),'shutdown dir')
 need(P('/dev/ttyGS0').is_char_device() and read('/sys/class/udc/13600000.dwc3/state')=='configured','acm')
 need(cmd('findmnt','-nro','SOURCE,FSTYPE','/')=='/dev/mmcblk0p24 ext4','root')
 guard()
 idle()
 if sys.argv[1]=='verify':
  print('OFF_READY',mon.last,mon.peak,flush=True)
  return
 need(sys.argv[1]=='off','not normal')
 h=hdir/'e850-acm-readback-b9131a0a'
 with h.open('xb') as f:
  f.write(HOOK);f.flush();os.fchmod(f.fileno(),0o700);os.fsync(f.fileno())
 fd=os.open(hdir,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
 identity(h,len(HOOK),sha(HOOK))
 need(h.stat().st_mode&0o7777==0o700,'hook mode')
 s.run(['/bin/sh','-n',str(h)],check=True,timeout=3)
 s.run(['/bin/sh',str(h),'check'],check=True,timeout=3)
 both()
 guard()
 idle()
 drain()""")
pr="HOOK="+repr(hook.encode())+"\n"+pr
assert pr.count("s.run(['systemctl','poweroff']")==1 and 'onsite-off' not in pr and 'reboot' not in pr
compile(pr,'shutdown','exec')

code=pr
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
stage='/run/e850-acmoff-'+token
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --collect --unit=e850-acmoff-{token} --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply verify 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
print('CHECK_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
extra.append(f'for i in $(seq 1 34);do systemctl is-active --quiet e850-acmoff-{token} || break; sleep .25;done; tail -n 10 {stage}/log|sed -E "s/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/" ;echo OBS=END:$(systemctl show -p Result --value e850-acmoff-{token} || true)')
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

### 기존 COM12 세션에서 정상 종료 요청과 마지막 읽기 전용 상태 수신

WSL Ubuntu · SHA256 `62171374225c79d7376a0aa6871c4045eb2b0c1afd7557280df6fa82813e7e47`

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
boot='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-acmoff-6e42c76a6f43;test \"$(sha256sum \"$d/apply\"|cut -c1-64)\" = 823fe09694a2d911b09a5dab3894a5bb2d3d078145e9741a178bd0db3e8099f9 && grep -q '^OFF_READY ' \"$d/log\" && systemd-run -q --unit=e850-shutdown-6e42c76a6f43 --property=RuntimeMaxSec=120 --property=SendSIGKILL=no --property=StandardOutput=append:$d/late --property=StandardError=inherit /usr/bin/python3 -I \"$d/apply\" off 30f86673 $(($(cut -d. -f1 /proc/uptime)+90))"]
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
import base64
name="    [Console]::WriteLine('PHASE=COMPLETE')"
assert preflight.QUERY.count(name)==1
late=r"""    $phase='OFF_READ'
    $proof=ReadUntil '(?m)^E850_(?:ROOT_RO_CLOCK_SAVED|HOLD)_b9131a0a_[0-9]+\n' 48000
    $event=[regex]::Match($proof,'(?m)^E850_(ROOT_RO_CLOCK_SAVED|HOLD)_b9131a0a_([0-9]+)\n')
    if(!$event.Success){throw [IO.InvalidDataException]::new()}
    [Console]::WriteLine('OBS=LAST:'+$event.Groups[1].Value+':'+$event.Groups[2].Value)
    if($event.Groups[1].Value -cne 'ROOT_RO_CLOCK_SAVED'){throw [IO.InvalidDataException]::new()}
"""
preflight.QUERY=preflight.QUERY.replace(name,late+name)
def validate():
 from unittest.mock import patch
 def check(argv,**kw):
  script=base64.b64decode(argv[-1]).decode('utf-16le')
  assert 'OFF_READ' in script and 'ROOT_RO_CLOCK_SAVED' in script and 'E850_' not in lines[-1]
  assert json.loads(kw['input'])==dict(commands=lines,marks=marks)
  if sys.argv[2]=='syntax':
   parser='$ErrorActionPreference="Stop";$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseInput([Console]::In.ReadToEnd(),[ref]$t,[ref]$e);if($e.Count){exit 2};"PS_OK"'
   s=real(['powershell.exe','-NoProfile','-NonInteractive','-Command',parser],input=script.encode('ascii'),capture_output=True,timeout=12)
   assert s.returncode==0 and s.stdout.strip()==b'PS_OK'
  return subprocess.CompletedProcess(argv,0,b'',b'')
 real=subprocess.run
 with patch.object(subprocess,'run',check):m['exchange'](helper,preflight,port,token,lines,marks,labels)
 print('NO_TX_TRANSPORT_OK',sys.argv[2])
validate()
if sys.argv[2]!='live':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],res.get('stop'),sep='\n')
if rc or not any(re.fullmatch(r'LAST:ROOT_RO_CLOCK_SAVED:[0-9]{10}',v) for v in res['details']) or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY

```

**11:23 KST** b9131a0a… 정상 종료 시 J1에서 `ROOT_RO_CLOCK_SAVED`를 수신하고 Windows에서 COM12 소실 및 뷰어 종료를 확인했다. DC와 OV5647만 남긴 새 부팅에서 PC 자동 표시를 관측한다. 추가 POWER 입력, UART 재장착, 수동 접속은 하지 않는다. 11:22:26 KST 기준 시각 하한 1797474146. e850-platform-obs-fd84e956f1ab.json  SHA256 f51ffa7ee6aa49bca944eb002e088190810fa4434727983b6d71ce048238ab74. PC 11:22:34.337 KST viewer=disconnected, 자동 대기 1개, 유선 1개, Tailscale Running, FTDI·ACM 각 0. 종료 훅은 b9131a0a…의 poweroff에만 유효하며 다른 부팅에서는 즉시 종료한다. 커널 최종 출력은 UART 미연결로 관측하지 않았다. 실물 LED와 DC 분리는 사용자 관측으로 구분한다.

### 정상 종료 뒤 Windows 장치와 자동 접속 대기 상태

WSL Ubuntu · SHA256 `8c5303a9de0ad857846bd983071e15455d33a0774a2243caa85aff3f4809393c`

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

### 종료 시각 이후의 자동 뷰어 표시 관찰

WSL Ubuntu · SHA256 `f0926aa347cb0ed19cdc7cb48eb5737b8e45faa7822ce65d15b997bf1307cdd9`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$log=Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1
if(!($log -and (Select-String -LiteralPath $log.FullName -SimpleMatch "2026-12-17T02:22:34.3374466Z viewer=disconnected" -Quiet))){throw "Unexpected log"}
$clock=[Diagnostics.Stopwatch]::StartNew()
while($clock.Elapsed.TotalSeconds -lt 300){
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

### 시각 보정 패키지 설치 전 공간 회수

활성 기록과 분리된 기존 저널 사본 8개에 `fallocate --dig-holes`를 적용했다. 각 파일 전체의 전후 SHA256이 일치했다. 마지막 수는 실행에서 기록한 할당량이다. 루트 여유 공간은 245288 KiB에서 290560 KiB로 늘었다. 소스 별도 삭제 없음.

```text
J:SAME_BYTES_ac102e978dd938e0deb603d7fd1fcd5ef2d7db2cfe41e343cef0e9e5de2bb321_14376
J:SAME_BYTES_fa1e519b3b8f99025f72c5a62be02bd828d2ab9b7612ad2ae946b539bc199993_9136
J:SAME_BYTES_bc0f5d34bf671204987f0d9aa32f190184daddab5deec142c64da09a7bc7e6f7_13064
J:SAME_BYTES_5c8255daa4ad47bb03b263153ae943398480d695452220f04d361cab53063f1b_2224
J:SAME_BYTES_7d44a821fe4537fd63fd4a87fd79335e8a702d609e2626c403c4b3943d0babfb_13072
J:SAME_BYTES_9f8619d18a6ac1fc8070af723c64eef77c9b0011755a18a86caaba6fc54cd5b6_13056
J:SAME_BYTES_4c6bb2d555e722df6535db8f52101ffdc5edf3bcb1ff0b630882a7e8682095ad_12552
J:SAME_BYTES_83a66c2dcd63602572dafa10c7f936f6377d96623979ca13f454c194af6435bf_13208
```

**11:27 KST** 사용자가 DC만 다시 연결하고 POWER 한 번으로 동작등이 켜졌다고 확인했다. Windows 자동 대기가 새 세션을 여는지 관측 중이다. PC에서 수동 접속을 하지 않고 새 부팅 ID와 시각 하한, 인증 서비스, 자동 뷰어, 아이콘 대기 상태를 대조한다. 이번 부팅 관측 코드는 기존 SSH·SFTP 판독에서 이전 부팅 제외와 시각 자료를 추가했다.

### 새 부팅의 초기 보호·시각·서비스·SFTP 대조

WSL Ubuntu · SHA256 `2b9f87eaaded0ba6a889c45450d961bf60985bad01196e781d825936274c1f5f`

```bash
set -eu
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$devs=Get-PnpDevice -PresentOnly -ErrorAction Stop
"FTDI_present="+@($devs|Where-Object{$_.InstanceId -match "VID_0403&PID_6001"}).Count
"ACM_present="+@($devs|Where-Object{$_.InstanceId -match "VID_1D6B&PID_0104"}).Count
"FTDI_attached="+@(usbipd list|Where-Object{$_ -match "0403:6001"}).Count
"EthernetUp="+@(Get-NetAdapter -Physical|Where-Object{$_.Status -eq "Up" -and $_.MediaType -eq "802.3"}).Count
"VNC_count="+@(Get-Process vncviewer -ErrorAction SilentlyContinue).Count
"VPN="+(Get-Service Tailscale).Status
'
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
assert re.fullmatch('[0-9a-f]{64}',boot) and boot not in ('31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a')
assert boot!='b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f'
print('BOOT',boot,flush=True)
import gzip
data=gzip.decompress(ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';gzip -1c /run/e850-platform-startup.kmsg'))
import re
print('HASH',hashlib.sha256(data).hexdigest(), 'USB_CONFIG',data.count(b'USB_STATE=CONFIGURED'))
seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',data)]
assert 0<len(data)<8388608 and seq==list(range(len(seq)))
print('SSH_NEW',seq[-1],len(data))
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-cold-start-',delete=False) as f:
 f.write(data)
 print(P(f.name).name)
a=re.findall(rb'E850_CORE TEMP ([A-Z0-9_]+) (\d+)',data)
print('TEMP',[(k.decode(),int(t)) for k,t in a],data.count(b'E850_CORE CORE_BASIC_RUNTIME_PASS'))
print(ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';cut -d. -f1 /proc/uptime; cat /sys/devices/system/cpu/online /sys/class/thermal/thermal_zone*/temp /sys/fs/ext4/mmcblk0p24/errors_count /sys/class/net/wlan0/carrier /sys/module/ems/parameters/scheduler_ready;wc -l </proc/modules;systemctl is-system-running || :;systemctl is-active e850-platform e850-access e850-wifi e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850 || :; if test -S /run/e850-camera/preview.sock && ! test -e /run/e850-camera/latest;then echo IDLE;fi').decode())
assert len(a)==9 and all(5000<=int(t)<76000 and int(t)!=10000 for k,t in a)
assert all({k.replace(b'_THERMAL',b'') for k,t in a[i:i+3]}=={b'G3D',b'LITTLE0',b'LITTLE1'} for i in (0,3,6))
assert data.count(b'E850_CORE CORE_BASIC_RUNTIME_PASS')==1 and b'E850_CORE STOP' not in data
code=r'''import json,subprocess as s,os,pwd,hashlib,sys
from pathlib import Path as p
v=lambda q:p(q).read_text().strip()
boot=hashlib.sha256(v('/proc/sys/kernel/random/boot_id').encode()).hexdigest()
assert boot==sys.argv[1] and os.getuid()==1000
def run(*a):
 return s.check_output(a,text=True,timeout=6).strip()
state={}
for unit in ['fake-hwclock','e850-platform','e850-wifi','wpa_supplicant@wlan0','e850-remote-dns','e850-tailscaled','e850-access','e850-desktop@e850','e850-xfce@e850','e850-camera@e850','e850-camera-icon@e850']:
 row=dict(x.split('=',1) for x in run('systemctl','show',unit,'-p','ActiveState','-p','NRestarts','-p','ActiveEnterTimestampMonotonic').splitlines())
 state[unit]=[row['ActiveState'],int(row['NRestarts']),round(float(row['ActiveEnterTimestampMonotonic'])/1e6,3)]
d={'boot':boot,'units':state,'uptime':int(float(v('/proc/uptime').split()[0])),'sys':run('systemctl','is-system-running'),'net':v('/sys/class/net/wlan0/carrier'),'cpu':v('/sys/devices/system/cpu/online'),'root':run('findmnt','-rn','-o','SOURCE,FSTYPE','/'),'storage':int(v('/sys/fs/ext4/mmcblk0p24/errors_count')),'cam_freq':int(v('/sys/class/devfreq/17000040.devfreq_cam/cur_freq')),'runtime':[v('/sys/bus/platform/devices/'+dev+'/power/runtime_status') for dev in ('14410000.is_sensor1','14430000.exynos_is')]}
for path in ('/sys/class/udc/13600000.dwc3/state','/sys/class/drm/card0-HDMI-A-1/status'):
 try:d[p(path).parent.name]=v(path)
 except OSError:d[p(path).parent.name]='unavailable'
d['idle']=p('/run/e850-camera/preview.sock').is_socket() and not p('/run/e850-camera/latest').exists()
d['icon']=hashlib.sha256(p('/run/e850-desktop-e850/workspace/Desktop/OV5647.desktop').read_bytes()).hexdigest()
d['dns']=hashlib.sha256(p('/etc/systemd/system/e850-remote-dns.service').read_bytes()).hexdigest()
d['netdev']=sorted(i for i in os.listdir('/sys/class/net') if i in ('wlan0','tailscale0','eth0','usb0') and v('/sys/class/net/'+i+'/operstate') in ('up','unknown'))
import time
d['epoch']=int(time.time())
d['rtc']=int(v('/sys/class/rtc/rtc0/since_epoch')) if os.access('/sys/class/rtc/rtc0/since_epoch',os.R_OK) else None
d['floor']=int(p('/etc/fake-hwclock.data').stat().st_mtime)
print(json.dumps(d))
'''
compile(code,'state','exec')
z=json.loads(ssh('python3 -I - '+boot,code.encode()))
print(json.dumps(z))
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-state-',suffix='.json',delete=False) as f:
 d=json.dumps(z,sort_keys=True,indent=2).encode();f.write(d);print(P(f.name).name,hashlib.sha256(d).hexdigest())
assert z['dns']=='f2e4a5558385d5f3cd4751312f479bc10281b486d03ccd914622f36c5bf559b5' and z['icon']=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
assert z['sys']=='running' and z['net']=='1' and z['cpu']=='0-7' and z['storage']==0 and z['root']=='/dev/mmcblk0p24 ext4'
assert all(u[0]=='active' and u[1]==0 and u[2]>0 for u in z['units'].values())
PY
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
import secrets
pin='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
dest='e850-dc-icon-'+secrets.token_hex(8)+'.desktop.txt'
winpath=cfg.rsplit('\\',1)[0]+'\\'+dest
path=P(s.check_output(['wslpath','-u',winpath],text=True).strip())
assert not path.exists() and not path.is_symlink()
get='get /run/e850-desktop-e850/workspace/Desktop/OV5647.desktop "'+winpath.replace('\\','/')+'"\n'
r=s.run(['sftp.exe','-q','-b','-','-F',cfg,'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850'],input=get.encode(),capture_output=True,timeout=18)
if r.returncode:print('SFTP_ERROR',r.returncode,[x for x in ['Permission denied','No such file','not found','Failure','closed','error','couldn'] if x in r.stderr.decode(errors='replace')]);raise SystemExit(1)
b=path.read_bytes()
assert hashlib.sha256(b).hexdigest()==pin and b==P('tools/desktop/OV5647.desktop').read_bytes()
print('SFTP_ICON_OK',dest,len(b),pin)
PY
```

**11:28 KST** **실기기 독립 POWER → Wi-Fi → 유선 Windows 자동 Xfce와 SSH·SFTP 통과.** 76283b10…에서 RTC가 2022년이어도 fake-hwclock 13.116초 → Xfce 32.715초 → supplicant 35.026초 → DNS 37.966초 → Tailscale 38.237초 → 접근 서비스 42.779초. 촬영은 대기 중이다. 다음은 사용자가 아이콘으로 시작한 창만 관측한다. 11:27:41.979 KST session=0 desktop=True. Windows 자동 실행 부모 1, 수동 0, loopback 터널 1, 응답 정상. PC 로그 앞 601 B a45edfd7249e468e41ef4d5ee25b3edfb70b5c6302a0acd7562f46e96c2178b4. FTDI·ACM 0. 새 부팅 USB not attached, 초기 USB 구성 기록 0, wlan0·tailscale0. 시각 하한 1797474146, 관측 UTC 1797474210, RTC 1641038465. 초기 3영역 9표본 30~33°C, 0~2069 연속, e850-cold-start-0gzbq5b0 163678 B 3f93cb486f9e298d080061b1c011a96eaec844fba230e60591691ae62c9c4b29. e850-dc-state-bpxzor4y.json 229e75da6c9e9fef353f7efbcb6e5fc61f759f5765591524285ceb41ec682df8. running, CPU 0-7, EMS Y, 77개, ext4 오류 0, 서비스 11개 active·재시작 0, 촬영 socket만 존재. 센서와 IS suspended, CAM 650000. SFTP e850-dc-icon-0eb26034074405e6.desktop.txt 225 B 2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8. PC 재로그인 시험은 별도. X11 전용 창 캡처 대역 제목·PNG 양성/음성 각 2건, 실창과 수동 종료 검증 대기.

**11:29 KST** 실제 Xfce에서 OV5647 창이 열렸다. 수동 실행 전에는 카메라 대기, 실행 후 RAW 게시 10→125, 19.33 fps, Xfce 창 제목 #1→#120 및 19.6 fps, CAM 650000→670000 kHz를 확인했다. PC에서 체감한 동영상과 창 종료 뒤 복귀는 별도로 대조한다. WSL 비공개 e850-dc-visible-kxbys9ze(0700). RAW10 17~1023, 첫 영상의 R과 B가 다른 픽셀 270308개, 2장 간 RGB 바이트 851484개 차이. 24표본 최고 43°C, 캡처 완료 시점 51°C. 이 속도는 공유 버퍼와 보드 앱 수치다. 윈도우 PC 렌더링 속도와 센서 전체 노출 수는 산정하지 않았다. 아래 SHA256은 각각 640×480 Xfce 카메라 창, RAW와 수치다. 종료 확인 경로 Python 외부·내부 구문과 셸 검사 통과.

```text
xfce-first.png 227038 94e7a22d7afebf76506d40a6844ec87383e75823c9c73b353f5e76553c7ea834
xfce-final.png 226184 1a13b8cdfde62f513f9e030358f9dcec5c51b0656366ad3adb8314ebd59880de
preview-640x480.bggr10le 614400 d408bfd422ffc628d5e4a0d7d8a0f5e351af6de5ed4b85f996cbf4c4e10b85d7
RAW10 17 1023
```

### 수동 실행한 Xfce 카메라 창 2장과 RAW·수치 관측

WSL Ubuntu · SHA256 `b8d66f6576b98366fd2097aa04ec14398f68e6664cac70c2e89fb0a33b8aecf6`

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
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=285)
 if r.returncode or r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-cold-obs-err-',delete=False) as f:f.write(r.stderr);print(P(f.name).name)
  raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
import base64,zlib,struct,array,time
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and s.startswith(b'OV5647  |  LIVE #'):matches.append((w,s))
 return matches
lib=c.CDLL('libX11.so.6')
ptr=c.c_void_p
def fn(name,restype,*args):
 f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f
op=fn('XOpenDisplay',ptr,c.c_char_p)
grab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)
pixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)
dispose=fn('XDestroyImage',c.c_int,ptr)
close=fn('XCloseDisplay',c.c_int,ptr)
def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
def snapshot(window):
 rootid=L();xx=I();yy=I();ww=U();hh=U();border=U();depth=U()
 geom=fn('XGetGeometry',I,D,L,PTR(L),PTR(I),PTR(I),PTR(U),PTR(U),PTR(U),PTR(U))
 assert geom(display,window,*[c.byref(x) for x in (rootid,xx,yy,ww,hh,border,depth)])
 w,h=ww.value,hh.value
 assert (w,h,depth.value)==(640,480,24)
 assert live({window})
 d=op(None)
 assert d
 try:
  img=grab(d,window,0,0,w,h,0xffffff,2)
  assert img
  try:
   raw=b''.join(b'\0'+b''.join((pixel(img,x,y)&0xffffff).to_bytes(3,'big') for x in range(w)) for y in range(h))
  finally:dispose(img)
 finally:close(d)
 assert len(set(raw))>12
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')

assert hashlib.sha256((desk/'OV5647.desktop').read_bytes()).hexdigest()=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
latest=P('/run/e850-camera/latest')
def slot(full):
 with latest.open('rb') as f:
  q=os.fstat(f.fileno())
  assert q.st_uid==0 and stat.S_IMODE(q.st_mode)==0o640 and stat.S_ISREG(q.st_mode) and q.st_size==614416
  fcntl.flock(f,fcntl.LOCK_SH)
  seq,stamp=struct.unpack('<QQ',f.read(16))
  raw=f.read() if full else b''
  fcntl.flock(f,fcntl.LOCK_UN)
 assert seq>0 and 0<=time.monotonic_ns()-stamp<=1500000000
 return [seq,stamp],raw
def info(win):
 t=live({win} & windows())
 assert len(t)==1
 m=re.fullmatch(rb'OV5647  \|  LIVE #(\d+)  \|  (\d+\.\d+) fps  \|  RAW10 software color',t[0][1])
 assert m
 return [int(m[1]),float(m[2])]
def cam():
 return int(P('/sys/class/devfreq/17000040.devfreq_cam/cur_freq').read_text())
before=cam()
for i in range(600):
 if i%5==0:thermal()
 current=live(windows())
 if current and latest.exists():break
 time.sleep(.4)
else:raise RuntimeError('no active preview')
assert len(current)==1
win=current[0][0]
q=[]
for k in range(24):
 entry,_=slot(False)
 q.append([*info(win),*entry,cam(),thermal()])
 time.sleep(.25)
first=snapshot(win)
r,raw=slot(True)
time.sleep(.5)
final=snapshot(win)
meta=dict(before=before,first_temp=start,final_temp=thermal(),rows=q,raw_slot=r)
for k,pic in (('first',first),('final',final),('raw',raw)):
 meta[k]=base64.b64encode(pic).decode()
print(json.dumps(meta))
'''
compile(code,'observe','exec')
result=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-visible-'))
print('EVIDENCE',result.name,flush=True)
meta=json.loads(ssh('python3 -I - 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb',code.encode()))
def save(name,b):
 with (result/name).open('xb') as f:f.write(b)
 print(name,len(b),hashlib.sha256(b).hexdigest())
def unpack(b):
 assert b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',b[16:24])==(640,480)
 data=zlib.decompress(b[41:41+int.from_bytes(b[33:37],'big')])
 assert len(data)==480*1921 and not any(data[::1921])
 return b''.join(data[i+1:i+1921] for i in range(0,len(data),1921))
imgs=[]
for key in ('first','final','raw'):
 b=base64.b64decode(meta.pop(key),validate=True)
 if key=='raw':
  save('preview-640x480.bggr10le',b)
  a=array.array('H',b)
  assert len(a)==640*480 and min(a)<max(a)<=1023
  print('RAW10',min(a),max(a))
 else:
  save('xfce-'+key+'.png',b)
  imgs.append(unpack(b))
q=meta['rows']
meta['rate_raw']=(q[-1][2]-q[0][2])*1e9/(q[-1][3]-q[0][3])
meta['changed_bytes']=sum(a!=b for a,b in zip(*imgs))
meta['chroma_bytes']=sum(a!=b for a,b in zip(imgs[0][0::3],imgs[0][2::3]))
save('metrics.json',json.dumps(meta,indent=2).encode())
print('TITLE',q[0][:2],q[-1][:2],'RAW',q[0][2],q[-1][2],round(meta['rate_raw'],2),'CAM',sorted(set(v[-2] for v in q)),'MAX',max(v[-1] for v in q),'DIFF',meta['changed_bytes'],'CHROMA',meta['chroma_bytes'])
assert len(q)==24 and q[-1][0]>q[0][0] and q[-1][1]>0 and all(u[2]<v[2] and u[3]<v[3] for u,v in zip(q,q[1:]))
assert meta['changed_bytes'] and meta['chroma_bytes'] and max(v[-1] for v in q)<76000
PY
```

### 사용자가 카메라 창을 닫은 뒤 복귀 관측

WSL Ubuntu · SHA256 `d0518e67e08a4376c0ecf903208d67d87c3a77caf0dbd1fc531d9b4fad48cecb`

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
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and s.startswith(b'OV5647  |  LIVE #'):matches.append((w,s))
 return matches
def v(path):return P(path).read_text().strip()
def devices():return [v('/sys/bus/platform/devices/'+i+'/power/runtime_status') for i in ('14410000.is_sensor1','14430000.exynos_is')]
def read():
 return {'active':len(live(windows())),'latest':P('/run/e850-camera/latest').exists(),'ready':P('/run/e850-camera/preview.sock').is_socket(),'freq':int(v('/sys/class/devfreq/17000040.devfreq_cam/cur_freq')),'devices':devices(),'max':thermal()}
def released(x):
 return x['active']==0 and not x['latest'] and x['ready'] and x['freq']==650000 and x['devices']==['suspended','suspended']
def run(*a):
 return sp.check_output(a,text=True,timeout=6).strip()
samples=[]
for i in range(150):
 t=read()
 samples.append(t)
 if released(t) and len(samples)>1 and released(samples[-2]):break
 time.sleep(.5)
units=['e850-camera@e850','e850-camera-icon@e850','e850-xfce@e850','e850-access','e850-wifi','e850-tailscaled']
d={'samples':samples,'boot':sys.argv[1],'uptime':v('/proc/uptime').split()[0],'restarts':run('systemctl','show','-p','NRestarts','--value',*units).split(),'active':run('systemctl','is-active',*units).split(),'failed':len(run('systemctl','--failed','--no-legend','--no-pager','--plain').splitlines()),'storage':int(v('/sys/fs/ext4/mmcblk0p24/errors_count')),'usb':v('/sys/class/udc/13600000.dwc3/state'),'net':v('/sys/class/net/wlan0/carrier')}
print(json.dumps(d))
'''
compile(code,'post','exec')
d=json.loads(ssh('python3 -I - 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb',code.encode()))
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-released-',suffix='.json',delete=False) as f:
 b=json.dumps(d,sort_keys=True,indent=2).encode()
 f.write(b)
 print(P(f.name).name,len(b),hashlib.sha256(b).hexdigest())
q=d.pop('samples')
print(d,len(q),q[-1],max(x['max'] for x in q))
assert len(q)>1 and all(x['active']==0 and not x['latest'] and x['ready'] and x['freq']==650000 and x['devices']==['suspended','suspended'] for x in q[-2:])
assert d['failed']==d['storage']==0 and d['active']==['active']*6 and d['restarts']==['0']*6 and d['net']=='1' and d['usb']=='not attached'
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

**11:31 KST** **독립 POWER·PC 자동 표시·OV5647 실행과 종료 통과.** 76283b10… 부팅 219.72초에 센서·IS 모두 suspended, CAM 650000 kHz, 게시 파일 해제, 창 0, socket 대기. 사용자 요청으로 보드를 옮겨 촬영하기 전 시차와 원격 정상 종료 수단을 확인한다. e850-dc-released-sop2gncj.json 739 B 83efa89ff1494acbf6e560445f46f6bbd7821f9617a4168e50081eec0b845537, ext4 오류와 실패 단위 0, 6개 재시작 0, 온도 40→38°C. Windows 11:28:43 desktop=stable, 자동 부모·응답과 터널 유지. 사용자는 보드를 옮겨야 해 사진을 찍지 못했고 시각 차이를 보고했다. 자동 종료나 로그인 종료를 가정하지 않고 logind 권한을 읽는다.

### 원격 세션에서 시차·시간대·종료 권한 대조

WSL Ubuntu · SHA256 `76a664c695f295c3953dc890709347a589121142c3ea0e9698539d7199bfcdd2`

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
import time
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import time,subprocess as s,shutil,grp
def run(*a):
 if not shutil.which(a[0]):return 'missing'
 k=s.run(list(a),capture_output=True,text=True,timeout=8)
 if k.returncode:return 'rc_'+str(k.returncode)
 return k.stdout.strip()
d={'zones':start,'system':run('systemctl','is-system-running'),'tz':run('date','+%Z %z'),'timedatectl':run('timedatectl','show','-p','Timezone','-p','LocalRTC','-p','CanNTP','-p','NTP','-p','NTPSynchronized'),'states':run('systemctl','show','--value','-p','LoadState','systemd-timesyncd.service','chrony.service','ntpsec.service','polkit.service','systemd-logind.service'),'canpower':run('busctl','call','org.freedesktop.login1','/org/freedesktop/login1','org.freedesktop.login1.Manager','CanPowerOff'),'sudo':run('sudo','-n','/usr/bin/true'),'sudogroup':any(grp.getgrgid(x).gr_name=='sudo' for x in os.getgroups()),'timebin':[x for x in ['hwclock','timedatectl','systemctl','xfce4-session-logout','pkexec','sudo','ntpd','chronyd','sntp'] if shutil.which(x)],'latest':P('/run/e850-camera/latest').exists(),'rtc':P('/sys/class/rtc/rtc0/since_epoch').read_text().strip(),'offset':time.timezone,'space':shutil.disk_usage('/').free,'sessions':len(run('loginctl','list-sessions','--no-legend').splitlines()),'uptime':P('/proc/uptime').read_text().split()[0],'writer':[v for v in run('ps','-eo','comm=').splitlines() if v in ('apt','dpkg','scp','rsync','sftp-server','gcc','vim','nano','sudo','dd','systemd-inhibit','mousepad','geany','emacs')]}
d['now']=time.time()
print(json.dumps(d))'''
compile(code,'state','exec')
win=int(s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()']).strip())
a=time.time()
d=json.loads(ssh('python3 -I - 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb',code.encode()))
b=time.time()
d.update(clock_win=win,begin=a,end=b,lag=[round(a-d['now'],2),round(b-d['now'],2)])
print(d)
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-time-',suffix='.json',delete=False) as f:
 w=json.dumps(d,indent=2).encode()
 f.write(w)
 print(P(f.name).name,len(w),hashlib.sha256(w).hexdigest())
PY
```

**11:32 KST** 사용자 요청으로 사진 촬영 위치까지 이동하기 전 Xfce에 명시적 보드 종료 기능을 추가한다. 독립 기동 실측을 완료한 뒤 사용자가 J1만 다시 연결했다. DC·UART 조작은 없다. UTC의 시간대 차이와 별도로 PC 대비 약 267초 늦음. NTP 공급자와 polkit 및 xfce4-session-logout이 없고 logind CanPowerOff와 비대화식 sudo는 rc 1이다. 기존 SSH 관리자는 암호 입력 경로를 유지한다. e850-dc-time-d0x8j_ze.json 646 B 45243863fb640abb7daf5b2220e435d25a31620a7d9a7de59e607758a27f7c52. 최고 40°C, 파일 저장 프로그램 미검출. 접속 복구 및 사용자의 명시적 조작 없는 종료 금지.

### Debian Bookworm ARM64의 시각 동기화 패키지 서명·해시 대조

WSL Ubuntu · SHA256 `b4329f0e691a4811c0075330fb178efd386c62f9d5dbfe71ea42f9e2382925ed`

```bash
set -euo pipefail
umask 077
old=/tmp/e850-deb-vJzPiV
dir=$(mktemp -d /tmp/e850-debian-ntp-XXXXXXXX)
echo "$dir"
cd "$dir"
echo "77737fa4b34f2693e982cc9ee35736816c35a7778fc2d326cc1bbf5b301fe1aa  $old/InRelease"|sha256sum -c -
echo "0ae76038c1b1c9dd42647f0d71733523a7633b371d2f2ce9b7ea39b1a95e53ce  $old/keys/usr/share/keyrings/debian-archive-keyring.gpg" | sha256sum -c -
gpgv --status-fd=1 --keyring "$old/keys/usr/share/keyrings/debian-archive-keyring.gpg" "$old/InRelease" >status 2>verify.log || test $? -eq 2
python3 -I -c 'from pathlib import Path as P;d=[x.split() for x in P("status").read_text().splitlines()]; assert {a[-1] for a in d if a[1]=="VALIDSIG"}=={"B8B80B5B623EAB6AD8775C45B7C5D7D6350947F8","4D64FEC119C2029067D6E791F8D2585B8783D481"} and [a[2] for a in d if a[1] in ("NO_PUBKEY","BADSIG","EXPKEYSIG","REVKEYSIG")]==["78DBA3BC47EF2265"] and [a[-1] for a in d if a[1]=="ERRSIG"]==["B8E5F13176D2A7A75220028078DBA3BC47EF2265"]'
awk 'length($1)==64 && $3=="main/binary-arm64/Packages.xz" {print $1"  /tmp/e850-deb-vJzPiV/Packages.xz"}' "$old/InRelease" |sha256sum -c -
xz -dc "$old/Packages.xz"|awk 'BEGIN{RS=""} /^Package: systemd-timesyncd\n/{print}' > meta
grep -E '^(Version|Filename|Size|SHA256):' meta
test "$(awk '/^SHA256:/{print $2}' meta)" = 700be69248209d27e58ee0736f1460bc8acb10c1e717efc985ebd23dd5fd7714
curl -fLsS --max-time 20 --proto '=https' 'https://deb.debian.org/debian/pool/main/s/systemd/systemd-timesyncd_252.39-1~deb12u2_arm64.deb' -o clock.deb
echo '700be69248209d27e58ee0736f1460bc8acb10c1e717efc985ebd23dd5fd7714  clock.deb'|sha256sum -c -
dpkg-deb -R clock.deb root
find root -type f|sort
sha256sum root/lib/systemd/systemd-timesyncd root/lib/systemd/system/systemd-timesyncd.service
```

### J1 연결 후 동일 부팅과 패키지·시각·종료 조건

WSL Ubuntu · SHA256 `65d680556b90e8aa5f46db8bae9f2ca3e76e68120079345922f5b30b2d6adc82`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=UTC:$(date +%s);echo OBS=ZONE:$(readlink /etc/localtime);echo OBS=CLOCK:$(cat /etc/timezone);echo OBS=KST:$(sha256sum /usr/share/zoneinfo/Asia/Seoul|cut -c1-64);echo OBS=SYS:$(dpkg-query -W -f='${Version}' systemd libsystemd-shared|tr -d '~'|tr -cd '0-9.abdeu+-');echo OBS=DISK:$(df -B1 --output=avail /|tail -1|xargs);echo OBS=PKG:$(dpkg --audit|wc -l)","echo OBS=CAM:$(systemctl is-active e850-camera@e850 e850-camera-icon@e850 e850-xfce@e850 e850-access fake-hwclock|xargs|tr ' ' .);echo OBS=FL:$(systemctl --failed --no-legend|wc -l);echo OBS=CU:$(getent passwd 1000|cut -d: -f3);echo OBS=TASKS:$(loginctl list-sessions --no-legend|wc -l);echo OBS=CLK:$(cat /sys/class/rtc/rtc0/since_epoch);echo OBS=INHIBIT:$(systemd-inhibit --list --no-legend --no-pager |wc -l);echo OBS=NET:$(cat /sys/class/net/wlan0/carrier)","echo OBS=HOOK:$(sha256sum /usr/lib/systemd/system-shutdown/e850-acm-readback-b9131a0a|cut -c1-64);echo OBS=HK:$(ls /usr/lib/systemd/system-shutdown|wc -l);echo OBS=CAP:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=UNIT:$(sha256sum /etc/systemd/system/e850-camera@.service|cut -c1-64);echo OBS=TK:$(python3 -I -c 'import tkinter;print(tkinter.TkVersion)');echo OBS=EV:$(ls -d /run/e850-* |wc -l);echo OBS=FONTS:$(fc-list :lang=ko|wc -l)","echo OBS=SYSTEMD:$(systemd --version|head -1|tr -cd '0-9a-zA-Z.-');echo OBS=PKGS:$(dpkg-query -W -f='\\n${Package}.${Version}' systemd libsystemd-shared |tr '~\\n' '_.');echo OBS=CH:$(stat -c %a /run/e850-camera);echo OBS=USER:$(id -u e850);echo OBS=STEPS:$(systemctl is-system-running);echo OBS=HOME:$(df -B1 --output=avail /run|tail -1|xargs);echo OBS=TS:$(getent passwd systemd-timesync|wc -l)"]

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

**11:33 KST** COM12 UID 0, 76283b10… 동일 부팅. 기존 앱과 보호는 유지하고 시간대·네트워크 시각·보드 종료 아이콘을 준비한다. e850-platform-obs-4ba1590994ad.json e1d4f009e20d9109c8c9b3b672d48d7ee619046460ff08f4c7b8b186acce6b19. systemd 및 libsystemd-shared 252.39-1~deb12u2, Tk 8.6, 한글 글꼴 없음. 상태 running, 저장 오류 0, 활성 서비스 5개, 저지 작업 0. Bookworm 서명과 arm64 Packages.xz에서 systemd-timesyncd 62172 B 700be69248209d27e58ee0736f1460bc8acb10c1e717efc985ebd23dd5fd7714와 일치. 이전 종료 관측 파일 689b9a1b… 하나 확인. 데스크톱 NoNewPrivileges 유지, 사용자의 명시적 확인 뒤 전용 소켓에서 고정 동작 하나만 허용하는 구조를 채택했다.

### 보드에서 단일 정상 NTP 질의와 PC UTC 대조

WSL Ubuntu · SHA256 `3f6606912a9c601e3663e987a76a6b15b1934213b5a1654c302240480c8cb00d`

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
import socket,time
ips=sorted(set(x[4][0] for x in socket.getaddrinfo('time.google.com',123,socket.AF_INET,socket.SOCK_DGRAM)))
print(ips)
assert 0<len(ips)<=4 and set(ips).issubset({'216.239.35.0','216.239.35.4','216.239.35.8','216.239.35.12'})
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import socket,struct,time,secrets
print('BASE',start, P('/etc/resolv.conf').exists(), os.access('/etc/resolv.conf',os.R_OK))
for host in sys.argv[2:]:
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
  s.settimeout(2)
  s.connect((host,123))
  token=secrets.token_bytes(8)
  start=time.monotonic()
  s.send(bytes([35])+bytes(39)+token)
  try:ans=s.recv(512)
  except OSError as err:print(type(err).__name__);continue
  assert len(ans)>=48 and ans[24:32]==token and ans[0]&7==4 and ans[0]>>6<3 and 1<=ans[1]<=15
  print('TIME_OK',host,ans[1],round(time.monotonic()-start,4),int.from_bytes(ans[40:44],'big')-2208988800)
  break
'''
compile(code,'gettime','exec')
print(ssh('python3 -I - 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb '+' '.join(ips),code.encode()).decode())
print('HOST',int(time.time()))
PY
```

### 관리자 전달 파일의 형식·해시·경로 대역 검사

WSL Ubuntu · SHA256 `89073a49fb05e33a0a8926954e6843305d32af7a5b98219d10b581d894f599a3`

```bash
python3 -I - <<'PY'
import os,stat,hashlib,sys,subprocess as s,tempfile
from pathlib import Path as P
c="\"import stat,sys,os,hashlib;p=sys.argv[1];f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK);t=os.fstat(f);assert t.st_uid==1000 and stat.S_ISREG(t.st_mode) and t.st_nlink==1 and t.st_size<256000;b=os.fdopen(f,'rb').read();assert hashlib.sha256(b).hexdigest()==sys.argv[2];open(sys.argv[3],'xb').write(b);os.unlink(p)\""
import ast
c=ast.literal_eval(c).replace("==1000","=="+str(os.getuid()))
with tempfile.TemporaryDirectory() as d:
 a=P(d)/'a';b=P(d)/'b';h=hashlib.sha256(b'one').hexdigest()
 def run(ok):
  r=s.run([sys.executable,'-I','-c',c,str(a),h,str(b)],capture_output=True,timeout=3)
  assert (r.returncode==0)==ok
  assert b.exists()==ok
 a.write_bytes(b'two');run(False)
 a.write_bytes(b'one');p=P(d)/'p';a.rename(p);a.symlink_to(p);run(False);a.unlink();a.hardlink_to(p);run(False);p.unlink()
 a.write_bytes(bytes(260000));run(False);a.write_bytes(b'one');run(True);assert b.read_bytes()==b'one' and not a.exists()
 print('bound transfer 1+4 OK')
PY
```

### 실습 보드 시각 동기화 설치와 한국 시간대 설정

이 WSL 명령은 원본 SHA256 `2474503b50695f3208d6b42b66941c03fe9e9efa41e65123333705cc8a5b5544`의 빈 줄 한 곳에서 공백 한 칸만 정리했다. 원문 복원 시 `cmd="import sys,os,hashlib;from pathlib` 직전 빈 줄에 ASCII 공백 한 칸을 넣는다. 보드의 적용 본문에는 차이가 없다.

WSL Ubuntu · SHA256 `405e312125ca8d461d465de11ac3c42d88faccefb2fa47a1e36405abb1c53f1c`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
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

pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','3f93cb486f9e298d080061b1c011a96eaec844fba230e60591691ae62c9c4b29')
pr=once(pr,'self.last>1993','self.last>2069')
pr=once(pr,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356\')', "b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\')")

import time
pr=pr.replace('onsite-off','ntp')
pr=pr[:pr.index(' parent=active.parent')]+""" def safe():
  drain()
  need(int(time.monotonic())<limit and g['thermal']()<76000 and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','guard')
 free=lambda:shutil.disk_usage('/boot').free
 need(cmd('findmnt','-nro','SOURCE,FSTYPE','/var/log/journal','-T')=='/dev/mmcblk0p24 ext4','journal volume')

 os.sync()
 def reserved():
  safe()
  need(free()>256*1024**2,'reserve')
 reserved()
 idle()
 deploy(reserved)
 os.sync();reserved();idle()
 print('NTP_FINISH',mon.last,mon.peak,free(),flush=True)
"""+pr[pr.index("if __name__=='__main__':"):]
pr=once(pr,"'SOURCE,FSTYPE','/var/log/journal','-T'","'SOURCE,FSTYPE','-T','/var/log/journal'")

b=P('/tmp/e850-debian-ntp-YAuVmqrm/clock.deb').read_bytes()
assert sha(b)=='700be69248209d27e58ee0736f1460bc8acb10c1e717efc985ebd23dd5fd7714'
if sys.argv[2]!='dry':
 host=int(sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()'],timeout=6))
 assert abs(host-time.time())<4
else:host=1797474956
source="import base64\nDEB=base64.b64decode("+repr(base64.b64encode(b))+")\nHOST="+str(host)+"\n"
pr=once(pr,'def main(limit):',source+"def deploy(guard):\n root=P(__file__).parent\n need(root.parent==P('/run') and root.stat().st_uid==0 and root.stat().st_mode&0o777==0o700,'staging')\n pkg=root/'timesync.deb'\n need(sha(DEB)=='700be69248209d27e58ee0736f1460bc8acb10c1e717efc985ebd23dd5fd7714' and len(DEB)==62172,'pkg')\n u='systemd-timesyncd'\n check='252.39-1~deb12u2'\n need(all(cmd('dpkg-query','-W','-f=${Version}',x)==check for x in ('libsystemd-shared','systemd')),'version')\n need(not any(os.path.lexists(x) for x in ('/lib/systemd/systemd-timesyncd','/etc/systemd/timesyncd.conf','/lib/systemd/system/systemd-timesyncd.service','/etc/systemd/system/systemd-timesyncd.service','/etc/systemd/timesyncd.conf.d')),'not clean')\n need(not cmd('dpkg','--audit') and not set(cmd('ps','-eo','comm=').split()).intersection(['apt-get','apt','dpkg','unattended-upgr']),'dpkg')\n need(os.readlink('/etc/localtime')=='/usr/share/zoneinfo/Etc/UTC' and read('/etc/timezone')=='Etc/UTC','zone')\n need(sha(P('/usr/share/zoneinfo/Asia/Seoul').read_bytes())=='2c8f4bb15dd77090b497e2a841ff3323ecbbae4f9dbb9edead2f8dd8fb5d8bb4','tzdata')\n need(0<HOST-time.time()<400 and cmd('systemctl','is-active','fake-hwclock')=='active','clock delta')\n need('wpa_state=COMPLETED' in cmd('wpa_cli','-i','wlan0','status').splitlines(),'net')\n with pkg.open('xb') as f:f.write(DEB)\n need(cmd('dpkg-deb','-f',str(pkg),'Package')==u and cmd('dpkg-deb','-f',str(pkg),'Version')==check,'metadata')\n guard()\n s.run(['dpkg','--no-act','--install',str(pkg)],check=True,timeout=15,stdout=s.DEVNULL)\n # This rootfs keeps the DHCP resolver private to Tailscale.\n d=P('/etc/systemd/timesyncd.conf.d')\n d.mkdir(mode=0o755)\n with (d/'60-e850.conf').open('x') as f:\n  f.write('[Time]\\nNTP=216.239.35.0 216.239.35.4 216.239.35.8 216.239.35.12\\nFallbackNTP=\\n')\n  os.fchmod(f.fileno(),0o644)\n os.chmod(d,0o755)\n guard()\n log=root/'dpkg.log'\n with log.open('xb') as f:\n  s.run(['dpkg','--install',str(pkg)],env=dict(os.environ,DEBIAN_FRONTEND='noninteractive'),check=True,timeout=45,stdout=f,stderr=s.STDOUT)\n guard()\n need(sha(P('/lib/systemd/systemd-timesyncd').read_bytes())=='2aa831ae71fd9fc5d0aad09c5d25364c806a2527653897b4f96802934b13df39','exe')\n need(sha(P('/lib/systemd/system/systemd-timesyncd.service').read_bytes())=='0e2cc5ea697a01cf8eef93cbadaaa029d23fb9759af459315ee0b3a349214303','unit')\n need(cmd('systemctl','is-enabled',u)=='enabled' and cmd('systemctl','is-active',u)=='active','state')\n s.run(['timedatectl','set-timezone','Asia/Seoul'],check=True,timeout=10)\n need(cmd('date','+%z')=='+0900','offset')\n for _ in range(28):\n  guard()\n  if cmd('timedatectl','show','-p','NTPSynchronized','--value')=='yes':break\n  time.sleep(1)\n else:raise RuntimeError('not synchronized')\n need(0<time.time()-HOST<145 and not cmd('dpkg','--audit'),'time after')\n s.run(['fake-hwclock','save'],check=True,timeout=5)\n need(abs(time.time()-int(cmd('date','-u','-d',read('/etc/fake-hwclock.data'),'+%s')))<5,'floor')\n print('SYNC',cmd('date','+%s'),cmd('date','+%Z'),read('/etc/fake-hwclock.data'),sha(log.read_bytes()),flush=True)\n"+'def main(limit):')
compile(pr,'deploy','exec')
assert "s.run(['systemctl','poweroff']" not in pr
if sys.argv[2]=='dry':print('NO_TX',len(pr),sha(pr.encode()))
code=pr.encode()
stage='/run/e850-ntp-'+token
upload='/dev/shm/e850-ntp-'+token
digest=sha(code)
print('CHECK_SHA',digest,'TOKEN',token,flush=True)
if sys.argv[2]!='dry':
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

 cmd="import sys,os,hashlib;from pathlib import Path as P;assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()=='"+boot+"' and os.getuid()==1000;os.umask(0o077);b=sys.stdin.buffer.read();f=open('"+upload+"','xb');f.write(b);f.close();print(hashlib.sha256(b).hexdigest())"
 assert ssh('python3 -I -c "' +cmd+'"',code).strip().decode()==digest
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
copy="import stat,sys,os,hashlib;p=sys.argv[1];f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK);t=os.fstat(f);assert t.st_uid==1000 and stat.S_ISREG(t.st_mode) and t.st_nlink==1 and t.st_size<256000;b=os.fdopen(f,'rb').read();assert hashlib.sha256(b).hexdigest()==sys.argv[2];open(sys.argv[3],'xb').write(b);os.unlink(p)"
extra.append(f'umask 077;python3 -I -c "{copy}" {upload} {digest} {stage}/apply')
extra.append(f'test "$(sha256sum {stage}/apply|cut -c1-64)" = {digest} && systemd-run -q --unit=e850-ntp-{token} --property=RuntimeMaxSec=160 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply ntp 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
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

**11:37 KST** 표준 시각 질의에 보드가 응답을 받았다. 관리자 설치 전 전달 대역과 실제 패키지, 시각 비교를 확인했다. [Google Public NTP](https://developers.google.com/time/faq) time.google.com의 조회 당시 주소 집합 중 216.239.35.0에서 stratum 1, 왕복 0.0642초, 1797474955와 PC 1797474956. 현재 DNS는 VPN 전용이므로 [Debian timesyncd.conf](https://manpages.debian.org/bookworm/systemd-timesyncd/timesyncd.conf.5.en.html)의 명시적 NTP 목록을 사용하며, 신규 환경에서는 해당 시점의 주소를 재확인한다. 전송 대상 SHA256 일치 1건, 변조·링크 2종·대용량 4건 거부. 기존 컨트롤러의 보호를 유지해 무송신 4줄 최대 826 B, 내부 경로 컴파일. 시각 서비스 설치에 정상 종료 호출은 없다.

### NTP 설치 결과 및 실효 시간대

WSL Ubuntu · SHA256 `e4e4d87b327fa128f90cacc8c6378d913722724362acbb1d35126dd65f6d4e8a`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-ntp-ef4760e25121; test \"$(sha256sum \"$d\"/apply|cut -c1-64)\" = f260cd44bfd6f03c6ef02c183f0915d268751bd7e18825f888767bf8c62cac2f || exit 41;echo OBS=STATE:$(systemctl is-active e850-ntp-ef4760e25121 || :);tail -n 17 \"$d\"/log |sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/' ;echo OBS=RV:$(systemctl show e850-ntp-ef4760e25121 --value -p Result || :);echo OBS=DF:$(df -B1 --output=avail /|tail -1|xargs)","echo OBS=TS:$(timedatectl show -p Timezone -p NTP -p NTPSynchronized|xargs|tr ' ' .);echo OBS=TIME:$(date +%s.%Z);echo OBS=RUNNING:$(systemctl is-system-running);echo OBS=ERR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=NTP:$(systemctl is-active systemd-timesyncd.service);echo OBS=NRE:$(systemctl show --value -p NRestarts systemd-timesyncd.service);echo OBS=FL:$(systemctl --failed --no-legend|wc -l);echo OBS=ZONE:$(cat /etc/timezone);echo OBS=FREE:$(df -Pk /|awk 'END{print $4}')"]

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

### 종료 동작 대역과 소켓·보호, 초기 유닛 검사

WSL Ubuntu · SHA256 `3701859a2fce5e35462429b31a6903eeaed01230de47ca6dc0c6cbbc6c81648b`

```bash
set -eu
cd tools/desktop
python3 -I - <<'PY'
from pathlib import Path as P
import ast,os,runpy,threading,socket,pwd,sys,unittest.mock as m
env=runpy.run_path('e850-power.py')
for p in ['e850-power.py','install-icon.py']:
 compile(P(p).read_text(),p,'exec')
assert P('PowerOff.desktop').read_text().count('Exec=/usr/bin/python3 -I /opt/e850-power/e850-power.py\n')==1
assert not any(x in P('e850-power.py').read_text() for x in ['--force','reboot','sudo','shell=True'])
fn=env['serve']
owner=pwd.getpwuid(os.getuid())
def trial(kind,reasons):
 with m.patch('os.sync'):
  a,b=socket.socketpair()
  out=[]
  def invoke():
   try:fn(a)
   except Exception as e:out.append(e)
   finally:a.close()
  with m.patch('pwd.getpwnam',return_value=owner if kind!='foreign' else m.Mock(pw_uid=910000)),m.patch('subprocess.run') as power,m.patch.dict(fn.__globals__,reason=m.Mock(side_effect=reasons)):
   if kind!='foreign':
    if kind=='bad':b.sendall(b'OFF\n')
    elif kind in ('tamper','drop'):b.sendall(b'CHECK\n')
   t=threading.Thread(target=invoke);t.start()
   with b:
    b.settimeout(1)
    if kind=='tamper':
     assert env['line'](b).startswith(b'READY ')
     b.sendall(b'OFF 01\n')
    elif kind=='drop':assert env['line'](b).startswith(b'READY ')
    elif kind not in ('bad','foreign'):
     msg=env['request'](b,lambda:kind!='cancel')
     assert msg==('busy' if kind in ('busy','changed') else '')
   t.join(2)
   assert not out and not t.is_alive(),out
   if kind=='ok':power.assert_called_once_with(['/usr/bin/systemctl','--no-block','poweroff'],timeout=10,check=True)
   else:power.assert_not_called()
for k in ('ok','cancel','bad','foreign','tamper','drop','busy','changed'):
 trial(k,['busy'] if k=='busy' else ['','busy' if k=='changed' else ''])
print('socketpair real AF_UNIX; mocked power command 1+7')
def gate(temp='43000',camera=False,err='0',inhibit='',editor='',other=''):
 zones=[P('/sys/class/thermal')/x for x in ['LITTLE0','LITTLE1','G3D']]
 def get(p):
  if p.name=='type':return p.parent.name
  return dict(temp=temp,mode='enabled',runtime_status='suspended',emul_call='0',errors_count=err)[p.name]
 def run(cmd,*x):return {'ps':editor,'loginctl':other,'systemd-inhibit':inhibit}[P(cmd).name]
 with m.patch.object(P,'glob',return_value=zones),m.patch.object(P,'read_text',get),m.patch('os.path.lexists',return_value=camera),m.patch.dict(fn.__globals__,output=run):
  return env['reason']()
assert gate()==gate('75999')==''
for cond in [dict(temp='76000'),dict(temp='10000'),dict(temp='4999'),dict(camera=True),dict(err='1'),dict(editor='rsync'),dict(inhibit='app shutdown:sleep task block'),dict(other='someone')]:
 assert gate(**cond)
print('gates 2+8')
PY
systemd-analyze verify e850-poweroff.socket e850-poweroff@.service e850-power-icon@.service
sha256sum PowerOff.desktop install-icon.py e850-power.py e850-power-icon@.service e850-poweroff.socket e850-poweroff@.service
```

### 일반 계정의 플랫폼 유닛 조회 권한 확인

WSL Ubuntu · SHA256 `fd4cfb70acb5023a047824a8a1279fc997f5df7c22eb61f255cfb9030e6b6d3f`

```bash
set -e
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
import re,shutil
root=P('tools/desktop')
with tempfile.TemporaryDirectory() as d:
 dest=P(d)
 for name in ['e850-xfce@.service','e850-desktop@.service','e850-poweroff.socket','e850-poweroff@.service','e850-power-icon@.service']:
  (dest/name).write_bytes((root/name).read_bytes())
 data=ssh('systemctl cat e850-platform.service')
 print('platform',len(data),hashlib.sha256(data).hexdigest(),[v.split('=')[0] for v in data.decode().splitlines() if v.startswith(('Requires=','Wants=','After='))])
 assert b'[Unit]' in data and b'[Service]' in data
 (dest/'e850-platform.service').write_bytes(data)
 verify=s.run(['systemd-analyze','verify','e850-poweroff.socket','e850-poweroff@.service','e850-power-icon@e850.service'],cwd=d,capture_output=True,timeout=9)
 print('VERIFY',verify.returncode,verify.stderr.decode()[:240])
 print(ssh('printf "TZ=";date +%s.%Z;systemd-inhibit --list --no-legend --no-pager|wc -l;loginctl list-sessions --no-legend --no-pager|wc -l;stat -c %F,%s,%a /etc/timezone;cat /etc/timezone;timedatectl show -p NTPSynchronized').decode())
 assert verify.returncode==0
PY
cd tools/desktop
sha256sum PowerOff.desktop install-icon.py e850-power.py e850-power-icon@.service e850-poweroff.socket e850-poweroff@.service
```

### 저장소 플랫폼 유닛을 포함한 WSL 의존성 검사

WSL Ubuntu · SHA256 `d941026b36b4023e16ca9b50532fa520695cb9da2945abf52dc4a0c9ea39cf4b`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import ast,tempfile,subprocess as s,shutil
t=ast.parse(P('tools/boot-stabilization/e850-prepare-autonomous-platform.py').read_text())
v=next(a for a in t.body if isinstance(a,ast.Assign) and a.targets[0].id=='UNIT')
with tempfile.TemporaryDirectory() as d:
 p=P(d)
 for name in ['e850-xfce@.service','e850-desktop@.service','e850-poweroff.socket','e850-poweroff@.service','e850-power-icon@.service']:
  shutil.copyfile(P('tools/desktop')/name,p/name)
 (p/'e850-platform.service').write_text(ast.literal_eval(v.value))
 s.run(['systemd-analyze','verify','e850-poweroff.socket','e850-poweroff@.service','e850-power-icon@e850.service'],cwd=p,check=True)
 print('UNIT_CLOSURE_OK repository platform unit')
PY
```

### Xfce 폴더 실행 오류와 helper 의존성 대조

WSL Ubuntu · SHA256 `f2bf0999f18afb4c69743f897afbbb93033f10521e4e684baf031ebfae352905`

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
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import subprocess as s,shutil
def run(*v):
 return s.run(v,text=True,capture_output=True,timeout=8)
for prog in ('thunar','Thunar','exo-open','xdg-mime','gio','xfce4-mime-helper','xfce4-mime-settings'):
 print(prog,shutil.which(prog))
for pkg in ['thunar','thunar-data','libthunarx-3-0','exo-utils','libexo-2-0','xfce4-settings','xfdesktop4','shared-mime-info','desktop-file-utils','xdg-utils']:
 r=run('dpkg-query','-W','-f=$'+chr(123)+'Status} '+chr(36)+chr(123)+'Version}',pkg)
 print(pkg,r.returncode,r.stdout[:75])
for f in ('/usr/share/applications/thunar.desktop','/usr/share/xfce4/helpers/Thunar.desktop','/usr/share/xfce4/helpers/thunar.desktop','/etc/xdg/xfce4/helpers.rc',str(home/'.config/xfce4/helpers.rc'),str(home/'.config/mimeapps.list'),'/usr/share/applications/mimeinfo.cache'):
 q=P(f)
 print(q.name,q.exists(),[x for x in q.read_text().splitlines() if x.startswith(('FileManager=','inode/directory=','X-XFCE-Category='))][:3] if q.is_file() else '')
for args in (('gio','mime','inode/directory'),('xfce4-mime-helper','--query','FileManager'),('ldd','/usr/bin/thunar')):
 if shutil.which(args[0]):
  r=run(*args)
  print(args,r.returncode,[i for i in r.stdout.splitlines() if 'not found' in i][:6] if args[0]=='ldd' else r.stdout[:165],r.stderr[:160])
r=run('systemctl','cat','e850-platform.service')
print('unit',r.returncode,[key for key in ['Permission denied','No files','not found','Operation not permitted','Access denied','No such file'] if key in r.stderr])
print('time',run('date','+%s.%Z').stdout,run('stat','-c','%F,%s,%a','/etc/timezone').stdout,run('timedatectl','show','-p','NTPSynchronized').stdout)
print('BUS',os.access(str(rt/'bus'),os.R_OK))
'''
compile(code,'xfce','exec')
print(ssh('python3 -I - 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb',code.encode()).decode())
PY
```

### 실제 설치 목록 기준 누락 패키지 선별

WSL Ubuntu · SHA256 `a96546da7cbeac25ed07f49ee70d9dd043ccb551e4a5b36077fba2efbc386d1c`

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
import lzma,re,concurrent.futures
idx=P('/tmp/e850-deb-vJzPiV/Packages.xz')
ir=idx.with_name('InRelease')
assert hashlib.sha256(ir.read_bytes()).hexdigest()=='77737fa4b34f2693e982cc9ee35736816c35a7778fc2d326cc1bbf5b301fe1aa'
assert hashlib.sha256(idx.read_bytes()).hexdigest() in [a.split()[0] for a in ir.read_text().splitlines() if a.endswith('main/binary-arm64/Packages.xz')]
db={}
for row in lzma.open(idx,'rt').read().split('\n\n'):
 if not row.startswith('Package: '):continue
 info=dict(v.split(': ',1) for v in row.splitlines() if v.startswith(('Package: ','Depends: ','Version: ','Filename: ','Architecture: ','Size: ','SHA256: ','Pre-Depends: ')))
 db[info['Package']]=info
code="test \"$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)\" = 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb && dpkg-query -W -f='"+chr(36)+"{Package} "+chr(36)+"{db:Status-Abbrev} "+chr(36)+"{Version}\\n'"
installed={v[0]:v[-1] for v in (z.split() for z in ssh(code).decode().splitlines()) if len(v)>2 and v[1]=='ii'}
need=[]
def dep(name):
 if name in installed or name in need:return
 assert re.fullmatch(r'[a-z0-9+.-]+',name)
 row=db[name]
 need.append(name)
 for a in ('Pre-Depends','Depends'):
  for g in row.get(a,'').split(','):
   if g.strip():
    group=[w.strip().split()[0].split(':')[0] for w in g.split('|')]
    if all(i not in installed for i in group):dep(group[0])
dep('xfce4-settings')
assert 0<len(need)<=14 and sum(int(db[n]['Size']) for n in need)<5000000
print('NEED',need)
d=P(tempfile.mkdtemp(prefix='e850-file-manager-'))
print(d,flush=True)
def fetch(name):
 v=db[name]
 p=d/(name+'.deb')
 assert re.fullmatch(r'pool/main/[a-z0-9.+~/_-]+\.deb',v['Filename'])
 s.run(['curl','-fsSL','--proto','=https','--max-time','30','https://deb.debian.org/debian/'+v['Filename'],'-o',p],check=True,timeout=35)
 assert v['SHA256']==hashlib.sha256(p.read_bytes()).hexdigest() and p.stat().st_size==int(v['Size'])
 assert s.check_output(['dpkg-deb','-f',p,'Package'],text=True).strip()==name
 return [v[k] for k in ('Package','Version','Architecture','Filename','SHA256')]+[int(v['Size'])]
with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(fetch,need))
(d/'packages.json').write_text(json.dumps(rows,indent=2))
for n in need:
 s.run(['dpkg-deb','-x',d/(n+'.deb'),d/'root'],check=True)
 s.run(['dpkg-deb','-e',d/(n+'.deb'),d/'ctl'/n],check=True)
 print(n,db[n]['Version'],db[n]['Size'])
print([p.name for p in (d/'root').rglob('*') if re.search('thunar|mime-helper|helpers.rc',p.name,re.I)])
PY
```

### 누락된 제어 디렉터리 생성 후 같은 패키지에서 명세 작성

WSL Ubuntu · SHA256 `f99c17e0c969fd5135dfd17edd2bfa0013debd5a5839e16e6742feb98c12a427`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import json,subprocess as s,hashlib
d=P('/tmp/e850-file-manager-t7etr4vs')
(d/'ctl').mkdir(mode=0o700,exist_ok=True)
rows=json.loads((d/'packages.json').read_text())
total=0
for row in rows:
 n=row[0]
 p=d/(n+'.deb')
 assert hashlib.sha256(p.read_bytes()).hexdigest()==row[4]
 if not (d/'ctl'/n).is_dir():
  if n!='xfce4-settings':s.run(['dpkg-deb','-x',p,d/'root'],check=True)
  s.run(['dpkg-deb','-e',p,d/'ctl'/n],check=True)
 kb=int(s.check_output(['dpkg-deb','-f',p,'Installed-Size']))
 total+=kb
 print(n,row[1],row[5],kb)
 row[5]=str(row[5]);row.append(str(kb))
print(total,[p.name for p in (d/'root').rglob('*') if 'thunar' in p.name.lower() or 'mime-helper' in p.name or p.name=='helpers.rc'])
assert total<12000
txt=json.dumps(rows,indent=2)+'\n'
print(hashlib.sha256(txt.encode()).hexdigest())
with P('tools/desktop/xfce-file-manager-packages.json').open('x') as f:f.write(txt)
PY
```

### 크기를 제한한 파일 전달의 양성·음성 검사

WSL Ubuntu · SHA256 `ee2d1c0f2171ec9d892da5f84d48c1ac242d8be200103ecf7f4bfd849ba9e683`

```bash
python3 -I - <<'PY'
import os,stat,hashlib,sys,subprocess as s,tempfile
from pathlib import Path as P
c="\"import stat,sys,os,hashlib;p=sys.argv[1];f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK);t=os.fstat(f);assert t.st_uid==1000 and stat.S_ISREG(t.st_mode) and t.st_nlink==1 and t.st_size<2000000;b=os.fdopen(f,'rb').read();assert hashlib.sha256(b).hexdigest()==sys.argv[2];open(sys.argv[3],'xb').write(b);os.unlink(p)\""
import ast
c=ast.literal_eval(c).replace("==1000","=="+str(os.getuid()))
with tempfile.TemporaryDirectory() as d:
 a=P(d)/'a';b=P(d)/'b';h=hashlib.sha256(b'one').hexdigest()
 def run(ok):
  r=s.run([sys.executable,'-I','-c',c,str(a),h,str(b)],capture_output=True,timeout=3)
  assert (r.returncode==0)==ok
  assert b.exists()==ok
 a.write_bytes(b'two');run(False)
 a.write_bytes(b'one');p=P(d)/'p';a.rename(p);a.symlink_to(p);run(False);a.unlink();a.hardlink_to(p);run(False);p.unlink()
 a.write_bytes(bytes(2000100));run(False);a.write_bytes(b'one');run(True);assert b.read_bytes()==b'one' and not a.exists()
 print('bound transfer 1+4 OK')
PY
```

### Xfce 폴더 열기와 안전 종료 기능 설치

WSL Ubuntu · SHA256 `3d24e51dcc5c13ef40ac04b362df170ff5fbcdddca5e8f36fe56838368ec94bb`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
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

pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','3f93cb486f9e298d080061b1c011a96eaec844fba230e60591691ae62c9c4b29')
pr=once(pr,'self.last>1993','self.last>2069')
pr=once(pr,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356\')', "b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\')")

import time
pr=pr.replace('onsite-off','desktop')
pr=pr[:pr.index(' parent=active.parent')]+""" def safe():
  drain()
  need(int(time.monotonic())<limit and g['thermal']()<76000 and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','guard')
 free=lambda:shutil.disk_usage('/boot').free
 need(cmd('findmnt','-nro','SOURCE,FSTYPE','/var/log/journal','-T')=='/dev/mmcblk0p24 ext4','journal volume')

 os.sync()
 def reserved():
  safe()
  need(free()>256*1024**2,'reserve')
 reserved()
 idle()
 deploy(reserved)
 os.sync();reserved();idle()
 print('DESKTOP_FINISH',mon.last,mon.peak,free(),flush=True)
"""+pr[pr.index("if __name__=='__main__':"):]
pr=once(pr,"'SOURCE,FSTYPE','/var/log/journal','-T'","'SOURCE,FSTYPE','-T','/var/log/journal'")

files=["PowerOff.desktop","install-icon.py","e850-power.py","e850-power-icon@.service","e850-poweroff.socket","e850-poweroff@.service"]
base=P('tools/desktop')
assets={n:(base/n).read_bytes() for n in files}
for n in files:
 if n.endswith('.py'):compile(assets[n],n,'exec')
fm=(base/'xfce-file-manager-packages.json').read_bytes()
assert sha(fm)=='899083291ceefbb5d3b78b82713471c27eb8590da34f7c72ba251d8dce9c761c'
for n,v,arch,path,h,sz,kb in json.loads(fm):
 assert re.fullmatch('[a-z0-9.-]+',n)
 f=P('/tmp/e850-file-manager-t7etr4vs')/(n+'.deb')
 data=f.read_bytes()
 assert sha(data)==h and len(data)==int(sz)
 assert sp.check_output(['dpkg-deb','-f',f,'Version'],text=True).strip()==v
 assets[n+'.deb']=data
hook="#!/bin/sh\n# Read-only status for this one requested poweroff, no power control.\nset -eu\n[ \"$1\" = poweroff ] || exit 0\n[ \"$(head -c36 /proc/sys/kernel/random/boot_id | sha256sum | cut -c1-64)\" = 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb ] || exit 0\n[ -c /dev/ttyGS0 ] || exit 0\nflag=HOLD\nsaved=$(date -u -d \"$(cat /etc/fake-hwclock.data)\" +%s) || saved=0\nnow=$(date -u +%s)\nif awk '$3==\"ext4\" {if ($4!~/^ro(,|$)/) bad=1; if ($2==\"/\" && $1==\"/dev/mmcblk0p24\") root=1} END{exit !(root && !bad)}' /proc/mounts &&\n   [ \"$saved\" -ge 1797475080 ] && [ \"$saved\" -le \"$now\" ] && [ \"$((now-saved))\" -le 120 ] &&\n   [ \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 ]; then\n   flag=ROOT_RO_CLOCK_SAVED\nfi\n/usr/bin/timeout 3 /bin/sh -c 'printf \"\\nE850_%s_76283b10_%s\\n\" \"$1\" \"$2\" > /dev/ttyGS0' sh \"$flag\" \"$saved\"\nsleep 1\n".encode()
sp.run(['/bin/sh','-n'],input=hook,check=True)
assets['readback']=hook
source='import base64\nFILES='+repr({k:base64.b64encode(v) for k,v in assets.items()})+'\nFILES={k:base64.b64decode(v) for k,v in FILES.items()}\n'
print('payload',sum(map(len,assets.values())),sha(hook))
pr=once(pr,'def main(limit):',source+"def deploy(guard):\n root=P(__file__).parent\n need(root.parent==P('/run') and root.stat().st_uid==0 and root.stat().st_mode&0o777==0o700,'stage')\n folder=P('/opt/e850-power')\n units=P('/etc/systemd/system')\n desk=P('/run/e850-desktop-e850/workspace/Desktop')\n entries=['e850-power-icon@.service','e850-poweroff.socket','e850-poweroff@.service']\n files=['PowerOff.desktop','e850-power.py','install-icon.py']\n backup=P('/var/backups/e850-power-76283b10')\n hd=P('/usr/lib/systemd/system-shutdown')\n old=hd/'e850-acm-readback-b9131a0a'\n new=hd/'e850-acm-readback-76283b10'\n tz=P('/etc/timezone')\n def rootdir(p):\n  info=p.stat()\n  need(p.resolve(strict=True)==p and p.is_dir() and info.st_uid==0 and not info.st_mode&0o022,'unsafe folder')\n def write(p,b,mode):\n  with p.open('xb') as f:\n   f.write(b);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())\n  need(p.read_bytes()==b and p.stat().st_uid==0 and p.stat().st_mode&0o7777==mode,'write')\n for p in (hd,units,folder.parent,backup.parent,root):rootdir(p)\n need(list(hd.iterdir())==[old] and old.is_file() and old.stat().st_uid==0 and not old.is_symlink() and sha(old.read_bytes())=='689b9a1b1da0db78e590e0ea3e3ed532a53d907c3bb30274744684a2c412473a','previous hook')\n need(not any(os.path.lexists(q) for q in [backup,folder,desk/'PowerOff.desktop',new,*[units/i for i in entries]]),'conflict')\n need(tz.is_file() and not tz.is_symlink() and tz.stat().st_uid==0 and tz.read_bytes()==b'Etc/UTC\\n','timezone')\n need(os.readlink('/etc/localtime')=='/usr/share/zoneinfo/Asia/Seoul' and cmd('date','+%z')=='+0900','tz state')\n need(cmd('timedatectl','show','-p','NTPSynchronized','--value')=='yes','time')\n need(cmd('id','-u','e850')=='1000' and not cmd('dpkg','--audit') and cmd('systemctl','is-enabled','fake-hwclock')=='enabled','prerequisites')\n need(sha(P('/lib/systemd/systemd-shutdown').read_bytes())=='ad0ba4aeb1a5bf97ed5eff1b04cde7a129c987cdfed0cf10817d8b5b45fc6181','shutdown')\n need(shutil.disk_usage('/').free>256*1024**2+11534336,'free')\n guard()\n pkgs=[]\n for key,data in FILES.items():\n  if key.endswith('.deb'):\n   p=root/key;write(p,data,0o600)\n   need(cmd('dpkg-deb','-f',str(p),'Package')==key[:-4],'package')\n   pkgs.append(str(p))\n  elif key in entries:write(root/key,data,0o644)\n need(len(pkgs)==6,'packages')\n def checked(argv,name,timeout=25):\n  log=root/name\n  with log.open('xb') as f:\n   ret=s.run(argv,env=dict(os.environ,DEBIAN_FRONTEND='noninteractive'),timeout=timeout,stdout=f,stderr=s.STDOUT)\n  print(name,ret.returncode,sha(log.read_bytes()),flush=True)\n  need(ret.returncode==0,name)\n checked(['systemd-analyze','verify','--man=no',*[str(root/i) for i in entries]],'units.log')\n checked(['dpkg','--no-act','--install',*pkgs],'simulate.log')\n guard()\n checked(['dpkg','--install',*pkgs],'dpkg.log',60)\n guard()\n need(not cmd('dpkg','--audit') and 'FileManager=thunar' in read('/etc/xdg/xfce4/helpers.rc').splitlines() and P('/usr/bin/xfce4-mime-helper').is_file() and P('/usr/share/xfce4/helpers/thunar.desktop').is_file(),'helper')\n print('FILE_MANAGER_INSTALLED',flush=True)\n backup.mkdir(mode=0o700)\n write(backup/'timezone',tz.read_bytes(),0o644)\n write(backup/old.name,old.read_bytes(),0o600)\n tmp=tz.with_name('.timezone-e850-76283b10')\n write(tmp,b'Asia/Seoul\\n',0o644)\n os.replace(tmp,tz)\n folder.mkdir(mode=0o755)\n os.chmod(folder,0o755)\n for item in files:write(folder/item,FILES[item],0o644)\n for item in entries:write(units/item,FILES[item],0o644)\n guard()\n write(new,FILES['readback'],0o700)\n s.run(['/bin/sh','-n',new],check=True,timeout=4)\n s.run(['/bin/sh',new,'check'],check=True,timeout=4)\n need(old.read_bytes()==(backup/old.name).read_bytes(),'old hook changed')\n old.unlink()\n os.sync()\n guard()\n checked(['systemctl','daemon-reload'],'reload.log')\n checked(['systemctl','enable','--now','e850-poweroff.socket','e850-power-icon@e850.service'],'activate.log')\n need(cmd('systemctl','is-active','e850-poweroff.socket')=='active' and cmd('systemctl','is-active','e850-power-icon@e850.service')=='active','activation')\n sock=P('/run/e850-poweroff.sock')\n need(sock.is_socket() and sock.stat().st_uid==1000 and sock.stat().st_mode&0o777==0o600,'socket')\n need(cmd('runuser','-u','e850','--','sha256sum',str(desk/'PowerOff.desktop')).split()[0]==sha(FILES['PowerOff.desktop']),'launcher')\n guard()\n print('ACTIVE',cmd('date','+%s.%Z'),read('/etc/timezone'),sha(new.read_bytes()),flush=True)\n"+'def main(limit):')
compile(pr,'deploy','exec')
assert "s.run(['systemctl','poweroff']" not in pr
if sys.argv[2]=='dry':print('NO_TX',len(pr),sha(pr.encode()))
code=pr.encode()
stage='/run/e850-desktop-'+token
upload='/dev/shm/e850-desktop-'+token
digest=sha(code)
print('CHECK_SHA',digest,'TOKEN',token,flush=True)
if sys.argv[2]!='dry':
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

 cmd="import sys,os,hashlib;from pathlib import Path as P;assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()=='"+boot+"' and os.getuid()==1000;os.umask(0o077);b=sys.stdin.buffer.read();f=open('"+upload+"','xb');f.write(b);f.close();print(hashlib.sha256(b).hexdigest())"
 assert ssh('python3 -I -c "' +cmd+'"',code).strip().decode()==digest
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
copy="import stat,sys,os,hashlib;p=sys.argv[1];f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK);t=os.fstat(f);assert t.st_uid==1000 and stat.S_ISREG(t.st_mode) and t.st_nlink==1 and t.st_size<2000000;b=os.fdopen(f,'rb').read();assert hashlib.sha256(b).hexdigest()==sys.argv[2];open(sys.argv[3],'xb').write(b);os.unlink(p)"
extra.append(f'umask 077;python3 -I -c "{copy}" {upload} {digest} {stage}/apply')
extra.append(f'test "$(sha256sum {stage}/apply|cut -c1-64)" = {digest} && systemd-run -q --unit=e850-desktop-{token} --property=RuntimeMaxSec=160 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply desktop 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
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

**11:43 KST** 보드 NTP 동기화와 한국 시간 확인. 사용자가 보고한 Home·File System 오류는 설치된 Thunar까지 연결하는 FileManager helper 누락이다. GUI 종료와 폴더 실행 수정을 함께 적용한다. e850-platform-obs-ef4760e25121.json 9917e5650256b63313e88455818b4705c7de02bf9a9901b4afa0c395c49d308e, 1a376a1a2cae.json b668c1fc540c50a97e1967e12dee9cb300bad449d3221793de2e54f718c2b2ca. NTP_FINISH 3745, 45°C, 288813056 B 여유, active 재시작 0, 동기화 yes, 11:38:00 KST. 구형 /etc/timezone은 별도 UTC. Thunar 4.18.4-1·MIME·ldd 정상, xfce4-mime-helper·helpers.rc·thunar.desktop helper 없음. 공식 6개 설치 6517 KiB. 제어 디렉터리 미생성을 수정해 원본 재사용. 호스트 소켓 송신 제한 후 실제 WSL socketpair에서 종료 모의 1+7, 보호 2+8. WSL 단독 유닛 확인은 플랫폼 정의 누락, SSH 비관리자의 정의 조회 권한 없음. 저장소 플랫폼 유닛을 포함해 검증했다. 배치 1469528 B 무송신 4줄 최대 835 B, 전송 1+4 통과. 실제 설치는 보드에서 의존성·dpkg 모의 설치 확인 뒤 수행하며 종료는 호출하지 않는다.

### 최초 설치 전 중단 결과 확인

WSL Ubuntu · SHA256 `ecd39e37edf26aafcf1aed83c521a81ee47af656f28183c29960acf97a4be0ef`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-desktop-ec779b372731; test \"$(sha256sum \"$d\"/apply|cut -c1-64)\" = aeb3e0af8d72587e96bac21748ee05d2656de989bf7040bed357f56f3bf5820f || exit 41;echo OBS=STATE:$(systemctl is-active e850-desktop-ec779b372731 || :);tail -n 17 \"$d\"/log |sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/' ;echo OBS=RV:$(systemctl show e850-desktop-ec779b372731 --value -p Result || :);echo OBS=DF:$(df -B1 --output=avail /|tail -1|xargs)","echo OBS=UI:$(systemctl is-active e850-poweroff.socket e850-power-icon@e850 e850-access e850-xfce@e850|xargs|tr ' ' .);echo OBS=NTP:$(timedatectl show -p NTPSynchronized --value);echo OBS=TZ:$(cat /etc/timezone);echo OBS=FM:$(test -x /usr/bin/xfce4-mime-helper && echo yes || echo no);echo OBS=FAILED:$(systemctl --failed --no-legend|wc -l);echo OBS=SYS:$(systemctl is-system-running);echo OBS=LOGIN:$(loginctl list-sessions --no-legend|wc -l);echo OBS=SYNC:$(date +%s.%Z)","d=/run/e850-desktop-ec779b372731;for f in units.log simulate.log dpkg.log activate.log;do if test -e \"$d/$f\";then echo OBS=FILE:$f;grep -iE 'error|failed|unknown|not found|invalid|warning' \"$d/$f\"|head -4|sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=PKG:/' ;fi;done;echo OBS=HO:$(ls /usr/lib/systemd/system-shutdown|xargs|tr ' ' .)"]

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

### 동일한 시간대 상대 링크와 시각 검증

WSL Ubuntu · SHA256 `613c45310c34bd2f7cc0a058b32a377a36128133702abb4af803ffb29509545c`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-desktop-ec779b372731; unit=e850-desktop-ec779b372731;test \"$(sha256sum \"$d/apply\"|cut -c1-64)\" = aeb3e0af8d72587e96bac21748ee05d2656de989bf7040bed357f56f3bf5820f && test \"$(tail -1 \"$d/log\")\" = 'RuntimeError: tz state' && test \"$(systemctl show \"$unit\" -p Result --value)\" = exit-code && test \"$(systemctl --failed --no-legend|wc -l)\" = 1 || exit 22;echo OBS=LOG:$(sha256sum \"$d/log\"|cut -c1-64);echo OBS=READ:$(readlink /etc/localtime);echo OBS=TARGET:$(readlink -e /etc/localtime);echo OBS=OFFSET:$(date +%z);echo OBS=G:$(ls \"$d\"|wc -l)","test \"$(readlink -e /etc/localtime)\" = /usr/share/zoneinfo/Asia/Seoul && test \"$(date +%z)\" = +0900 && test \"$(sha256sum /etc/localtime|cut -c1-64)\" = 2c8f4bb15dd77090b497e2a841ff3323ecbbae4f9dbb9edead2f8dd8fb5d8bb4 && test ! -e /opt/e850-power && test ! -e /usr/bin/xfce4-mime-helper && test \"$(sha256sum /run/e850-desktop-ec779b372731/apply|cut -c1-64)\" = aeb3e0af8d72587e96bac21748ee05d2656de989bf7040bed357f56f3bf5820f && systemctl reset-failed e850-desktop-ec779b372731 || exit 41;echo OBS=STATE:$(systemctl is-system-running)"]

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

### 기존 RAM 패키지를 재사용해 링크 판정만 수정

WSL Ubuntu · SHA256 `527ceb1195f47f0796a69875341cc55dad27f0b5dc77b353f7c37a103a24ba6c`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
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

pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','3f93cb486f9e298d080061b1c011a96eaec844fba230e60591691ae62c9c4b29')
pr=once(pr,'self.last>1993','self.last>2069')
pr=once(pr,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356\')', "b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\')")

import time
pr=pr.replace('onsite-off','desktop')
pr=pr[:pr.index(' parent=active.parent')]+""" def safe():
  drain()
  need(int(time.monotonic())<limit and g['thermal']()<76000 and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','guard')
 free=lambda:shutil.disk_usage('/boot').free
 need(cmd('findmnt','-nro','SOURCE,FSTYPE','/var/log/journal','-T')=='/dev/mmcblk0p24 ext4','journal volume')

 os.sync()
 def reserved():
  safe()
  need(free()>256*1024**2,'reserve')
 reserved()
 idle()
 deploy(reserved)
 os.sync();reserved();idle()
 print('DESKTOP_FINISH',mon.last,mon.peak,free(),flush=True)
"""+pr[pr.index("if __name__=='__main__':"):]
pr=once(pr,"'SOURCE,FSTYPE','/var/log/journal','-T'","'SOURCE,FSTYPE','-T','/var/log/journal'")

files=["PowerOff.desktop","install-icon.py","e850-power.py","e850-power-icon@.service","e850-poweroff.socket","e850-poweroff@.service"]
base=P('tools/desktop')
assets={n:(base/n).read_bytes() for n in files}
for n in files:
 if n.endswith('.py'):compile(assets[n],n,'exec')
fm=(base/'xfce-file-manager-packages.json').read_bytes()
assert sha(fm)=='899083291ceefbb5d3b78b82713471c27eb8590da34f7c72ba251d8dce9c761c'
for n,v,arch,path,h,sz,kb in json.loads(fm):
 assert re.fullmatch('[a-z0-9.-]+',n)
 f=P('/tmp/e850-file-manager-t7etr4vs')/(n+'.deb')
 data=f.read_bytes()
 assert sha(data)==h and len(data)==int(sz)
 assert sp.check_output(['dpkg-deb','-f',f,'Version'],text=True).strip()==v
 assets[n+'.deb']=data
hook="#!/bin/sh\n# Read-only status for this one requested poweroff, no power control.\nset -eu\n[ \"$1\" = poweroff ] || exit 0\n[ \"$(head -c36 /proc/sys/kernel/random/boot_id | sha256sum | cut -c1-64)\" = 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb ] || exit 0\n[ -c /dev/ttyGS0 ] || exit 0\nflag=HOLD\nsaved=$(date -u -d \"$(cat /etc/fake-hwclock.data)\" +%s) || saved=0\nnow=$(date -u +%s)\nif awk '$3==\"ext4\" {if ($4!~/^ro(,|$)/) bad=1; if ($2==\"/\" && $1==\"/dev/mmcblk0p24\") root=1} END{exit !(root && !bad)}' /proc/mounts &&\n   [ \"$saved\" -ge 1797475080 ] && [ \"$saved\" -le \"$now\" ] && [ \"$((now-saved))\" -le 120 ] &&\n   [ \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 ]; then\n   flag=ROOT_RO_CLOCK_SAVED\nfi\n/usr/bin/timeout 3 /bin/sh -c 'printf \"\\nE850_%s_76283b10_%s\\n\" \"$1\" \"$2\" > /dev/ttyGS0' sh \"$flag\" \"$saved\"\nsleep 1\n".encode()
sp.run(['/bin/sh','-n'],input=hook,check=True)
assets['readback']=hook
source='import base64\nFILES='+repr({k:base64.b64encode(v) for k,v in assets.items()})+'\nFILES={k:base64.b64decode(v) for k,v in FILES.items()}\n'
print('payload',sum(map(len,assets.values())),sha(hook))
pr=once(pr,'def main(limit):',source+"def deploy(guard):\n root=P(__file__).parent\n need(root.parent==P('/run') and root.stat().st_uid==0 and root.stat().st_mode&0o777==0o700,'stage')\n folder=P('/opt/e850-power')\n units=P('/etc/systemd/system')\n desk=P('/run/e850-desktop-e850/workspace/Desktop')\n entries=['e850-power-icon@.service','e850-poweroff.socket','e850-poweroff@.service']\n files=['PowerOff.desktop','e850-power.py','install-icon.py']\n backup=P('/var/backups/e850-power-76283b10')\n hd=P('/usr/lib/systemd/system-shutdown')\n old=hd/'e850-acm-readback-b9131a0a'\n new=hd/'e850-acm-readback-76283b10'\n tz=P('/etc/timezone')\n def rootdir(p):\n  info=p.stat()\n  need(p.resolve(strict=True)==p and p.is_dir() and info.st_uid==0 and not info.st_mode&0o022,'unsafe folder')\n def write(p,b,mode):\n  with p.open('xb') as f:\n   f.write(b);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())\n  need(p.read_bytes()==b and p.stat().st_uid==0 and p.stat().st_mode&0o7777==mode,'write')\n for p in (hd,units,folder.parent,backup.parent,root):rootdir(p)\n need(list(hd.iterdir())==[old] and old.is_file() and old.stat().st_uid==0 and not old.is_symlink() and sha(old.read_bytes())=='689b9a1b1da0db78e590e0ea3e3ed532a53d907c3bb30274744684a2c412473a','previous hook')\n need(not any(os.path.lexists(q) for q in [backup,folder,desk/'PowerOff.desktop',new,*[units/i for i in entries]]),'conflict')\n need(tz.is_file() and not tz.is_symlink() and tz.stat().st_uid==0 and tz.read_bytes()==b'Etc/UTC\\n','timezone')\n need(P('/etc/localtime').resolve(strict=True)==P('/usr/share/zoneinfo/Asia/Seoul') and sha(P('/etc/localtime').read_bytes())=='2c8f4bb15dd77090b497e2a841ff3323ecbbae4f9dbb9edead2f8dd8fb5d8bb4' and cmd('date','+%z')=='+0900','tz state')\n need(cmd('timedatectl','show','-p','NTPSynchronized','--value')=='yes','time')\n need(cmd('id','-u','e850')=='1000' and not cmd('dpkg','--audit') and cmd('systemctl','is-enabled','fake-hwclock')=='enabled','prerequisites')\n need(sha(P('/lib/systemd/systemd-shutdown').read_bytes())=='ad0ba4aeb1a5bf97ed5eff1b04cde7a129c987cdfed0cf10817d8b5b45fc6181','shutdown')\n need(shutil.disk_usage('/').free>256*1024**2+11534336,'free')\n guard()\n pkgs=[]\n for key,data in FILES.items():\n  if key.endswith('.deb'):\n   p=root/key;write(p,data,0o600)\n   need(cmd('dpkg-deb','-f',str(p),'Package')==key[:-4],'package')\n   pkgs.append(str(p))\n  elif key in entries:write(root/key,data,0o644)\n need(len(pkgs)==6,'packages')\n def checked(argv,name,timeout=25):\n  log=root/name\n  with log.open('xb') as f:\n   ret=s.run(argv,env=dict(os.environ,DEBIAN_FRONTEND='noninteractive'),timeout=timeout,stdout=f,stderr=s.STDOUT)\n  print(name,ret.returncode,sha(log.read_bytes()),flush=True)\n  need(ret.returncode==0,name)\n checked(['systemd-analyze','verify','--man=no',*[str(root/i) for i in entries]],'units.log')\n checked(['dpkg','--no-act','--install',*pkgs],'simulate.log')\n guard()\n checked(['dpkg','--install',*pkgs],'dpkg.log',60)\n guard()\n need(not cmd('dpkg','--audit') and 'FileManager=thunar' in read('/etc/xdg/xfce4/helpers.rc').splitlines() and P('/usr/bin/xfce4-mime-helper').is_file() and P('/usr/share/xfce4/helpers/thunar.desktop').is_file(),'helper')\n print('FILE_MANAGER_INSTALLED',flush=True)\n backup.mkdir(mode=0o700)\n write(backup/'timezone',tz.read_bytes(),0o644)\n write(backup/old.name,old.read_bytes(),0o600)\n tmp=tz.with_name('.timezone-e850-76283b10')\n write(tmp,b'Asia/Seoul\\n',0o644)\n os.replace(tmp,tz)\n folder.mkdir(mode=0o755)\n os.chmod(folder,0o755)\n for item in files:write(folder/item,FILES[item],0o644)\n for item in entries:write(units/item,FILES[item],0o644)\n guard()\n write(new,FILES['readback'],0o700)\n s.run(['/bin/sh','-n',new],check=True,timeout=4)\n s.run(['/bin/sh',new,'check'],check=True,timeout=4)\n need(old.read_bytes()==(backup/old.name).read_bytes(),'old hook changed')\n old.unlink()\n os.sync()\n guard()\n checked(['systemctl','daemon-reload'],'reload.log')\n checked(['systemctl','enable','--now','e850-poweroff.socket','e850-power-icon@e850.service'],'activate.log')\n need(cmd('systemctl','is-active','e850-poweroff.socket')=='active' and cmd('systemctl','is-active','e850-power-icon@e850.service')=='active','activation')\n sock=P('/run/e850-poweroff.sock')\n need(sock.is_socket() and sock.stat().st_uid==1000 and sock.stat().st_mode&0o777==0o600,'socket')\n need(cmd('runuser','-u','e850','--','sha256sum',str(desk/'PowerOff.desktop')).split()[0]==sha(FILES['PowerOff.desktop']),'launcher')\n guard()\n print('ACTIVE',cmd('date','+%s.%Z'),read('/etc/timezone'),sha(new.read_bytes()),flush=True)\n"+'def main(limit):')
compile(pr,'deploy','exec')
assert "s.run(['systemctl','poweroff']" not in pr
if sys.argv[2]=='dry':print('NO_TX',len(pr),sha(pr.encode()))
code=pr.encode()
stage='/run/e850-desktop-'+token
upload='/dev/shm/e850-desktop-'+token
digest=sha(code)
print('CHECK_SHA',digest,'TOKEN',token,flush=True)
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
old='/run/e850-desktop-ec779b372731/apply'
copy="import sys,hashlib;from pathlib import Path as P;p=P(sys.argv[1]);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='aeb3e0af8d72587e96bac21748ee05d2656de989bf7040bed357f56f3bf5820f';x=b.replace(bytes.fromhex(sys.argv[2]),bytes.fromhex(sys.argv[3]));assert hashlib.sha256(x).hexdigest()==sys.argv[4];open(sys.argv[5],'xb').write(x)"
a="os.readlink('/etc/localtime')=='/usr/share/zoneinfo/Asia/Seoul'".encode().hex()
b="P('/etc/localtime').resolve(strict=True)==P('/usr/share/zoneinfo/Asia/Seoul') and sha(P('/etc/localtime').read_bytes())=='2c8f4bb15dd77090b497e2a841ff3323ecbbae4f9dbb9edead2f8dd8fb5d8bb4'".encode().hex()
extra.extend([f"printf %s {a} > {stage}/a; printf %s {b} > {stage}/b",f'umask 077;python3 -I -c "{copy}" {old} $(cat {stage}/a) $(cat {stage}/b) {digest} {stage}/apply'])
extra.append(f'test "$(sha256sum {stage}/apply|cut -c1-64)" = {digest} && systemd-run -q --unit=e850-desktop-{token} --property=RuntimeMaxSec=160 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply desktop 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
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

**11:45 KST** 시각대 파일의 상대 링크를 절대 문자열과 비교한 설치 검사 오류를 수정했다. 설치 전에 막혀 패키지는 미변경이며 이미 전달한 RAM 입력을 그대로 재사용한다. ec779b372731.json 9917e5650256b63313e88455818b4705c7de02bf9a9901b4afa0c395c49d308e, e11d674b5dac.json fb0010083d19e05f7dd6d696ff9ad3b3ef1162a64170d553d97f94f8525c4c16, 224a9c2324e7.json 842f0875532c6b50cba79233756fadf1ef4c0dfde0cf9a2b9d7320a789959ac6. 최초 검사 로그 5752fde22e30bac7d78eda655755b57926f1559447d4de2be346c0984b404974. 실물 ../usr/share/zoneinfo/Asia/Seoul, 최종 대상·배포본 해시·+0900 일치. 해당 검사 유닛만 reset-failed 후 running.

### 상대 시각 경로 수정 후 전역 바인딩 누락 확인

WSL Ubuntu · SHA256 `c0fc64e2aa3fc99596c6e6cb2ac64cf702828a29f8c2d4e5a0c0d22a490c781b`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-desktop-31af6f23c544; test \"$(sha256sum \"$d\"/apply|cut -c1-64)\" = 2c4d55baeae2e6f6a98f1c33957c37642059583615b6322f0d2d159d7cf174e9 || exit 41;echo OBS=STATE:$(systemctl is-active e850-desktop-31af6f23c544 || :);tail -n 17 \"$d\"/log |sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/' ;echo OBS=RV:$(systemctl show e850-desktop-31af6f23c544 --value -p Result || :);echo OBS=DF:$(df -B1 --output=avail /|tail -1|xargs)","echo OBS=UI:$(systemctl is-active e850-poweroff.socket e850-power-icon@e850 e850-access e850-xfce@e850|xargs|tr ' ' .);echo OBS=NTP:$(timedatectl show -p NTPSynchronized --value);echo OBS=TZ:$(cat /etc/timezone);echo OBS=FM:$(test -x /usr/bin/xfce4-mime-helper && echo yes || echo no);echo OBS=FAILED:$(systemctl --failed --no-legend|wc -l);echo OBS=SYS:$(systemctl is-system-running);echo OBS=LOGIN:$(loginctl list-sessions --no-legend|wc -l);echo OBS=SYNC:$(date +%s.%Z)","d=/run/e850-desktop-31af6f23c544;for f in units.log simulate.log dpkg.log activate.log;do if test -e \"$d/$f\";then echo OBS=FILE:$f;grep -iE 'error|failed|unknown|not found|invalid|warning' \"$d/$f\"|head -4|sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=PKG:/' ;fi;done;echo OBS=HO:$(ls /usr/lib/systemd/system-shutdown|xargs|tr ' ' .)"]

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

### 실행 파일의 중첩 바인딩 대조 뒤 같은 RAM 입력 사용

WSL Ubuntu · SHA256 `f0be9ab8dbf6b91516b9939cc4aab85b25ee06a7c1d012f365864c73a4ee64aa`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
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

pr=once(pr,'31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb')
pr=once(pr,'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be','3f93cb486f9e298d080061b1c011a96eaec844fba230e60591691ae62c9c4b29')
pr=once(pr,'self.last>1993','self.last>2069')
pr=once(pr,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356\')', "b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\')")

import time
pr=pr.replace('onsite-off','desktop')
pr=pr[:pr.index(' parent=active.parent')]+""" def safe():
  drain()
  need(int(time.monotonic())<limit and g['thermal']()<76000 and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','guard')
 free=lambda:shutil.disk_usage('/boot').free
 need(cmd('findmnt','-nro','SOURCE,FSTYPE','/var/log/journal','-T')=='/dev/mmcblk0p24 ext4','journal volume')

 os.sync()
 def reserved():
  safe()
  need(free()>256*1024**2,'reserve')
 reserved()
 idle()
 deploy(reserved)
 os.sync();reserved();idle()
 print('DESKTOP_FINISH',mon.last,mon.peak,free(),flush=True)
"""+pr[pr.index("if __name__=='__main__':"):]
pr=once(pr,"'SOURCE,FSTYPE','/var/log/journal','-T'","'SOURCE,FSTYPE','-T','/var/log/journal'")

files=["PowerOff.desktop","install-icon.py","e850-power.py","e850-power-icon@.service","e850-poweroff.socket","e850-poweroff@.service"]
base=P('tools/desktop')
assets={n:(base/n).read_bytes() for n in files}
for n in files:
 if n.endswith('.py'):compile(assets[n],n,'exec')
fm=(base/'xfce-file-manager-packages.json').read_bytes()
assert sha(fm)=='899083291ceefbb5d3b78b82713471c27eb8590da34f7c72ba251d8dce9c761c'
for n,v,arch,path,h,sz,kb in json.loads(fm):
 assert re.fullmatch('[a-z0-9.-]+',n)
 f=P('/tmp/e850-file-manager-t7etr4vs')/(n+'.deb')
 data=f.read_bytes()
 assert sha(data)==h and len(data)==int(sz)
 assert sp.check_output(['dpkg-deb','-f',f,'Version'],text=True).strip()==v
 assets[n+'.deb']=data
hook="#!/bin/sh\n# Read-only status for this one requested poweroff, no power control.\nset -eu\n[ \"$1\" = poweroff ] || exit 0\n[ \"$(head -c36 /proc/sys/kernel/random/boot_id | sha256sum | cut -c1-64)\" = 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb ] || exit 0\n[ -c /dev/ttyGS0 ] || exit 0\nflag=HOLD\nsaved=$(date -u -d \"$(cat /etc/fake-hwclock.data)\" +%s) || saved=0\nnow=$(date -u +%s)\nif awk '$3==\"ext4\" {if ($4!~/^ro(,|$)/) bad=1; if ($2==\"/\" && $1==\"/dev/mmcblk0p24\") root=1} END{exit !(root && !bad)}' /proc/mounts &&\n   [ \"$saved\" -ge 1797475080 ] && [ \"$saved\" -le \"$now\" ] && [ \"$((now-saved))\" -le 120 ] &&\n   [ \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 ]; then\n   flag=ROOT_RO_CLOCK_SAVED\nfi\n/usr/bin/timeout 3 /bin/sh -c 'printf \"\\nE850_%s_76283b10_%s\\n\" \"$1\" \"$2\" > /dev/ttyGS0' sh \"$flag\" \"$saved\"\nsleep 1\n".encode()
sp.run(['/bin/sh','-n'],input=hook,check=True)
assets['readback']=hook
source='import base64\nFILES='+repr({k:base64.b64encode(v) for k,v in assets.items()})+'\nFILES={k:base64.b64decode(v) for k,v in FILES.items()}\n'
print('payload',sum(map(len,assets.values())),sha(hook))
pr=once(pr,'def main(limit):',source+"def deploy(guard):\n import shutil\n root=P(__file__).parent\n need(root.parent==P('/run') and root.stat().st_uid==0 and root.stat().st_mode&0o777==0o700,'stage')\n folder=P('/opt/e850-power')\n units=P('/etc/systemd/system')\n desk=P('/run/e850-desktop-e850/workspace/Desktop')\n entries=['e850-power-icon@.service','e850-poweroff.socket','e850-poweroff@.service']\n files=['PowerOff.desktop','e850-power.py','install-icon.py']\n backup=P('/var/backups/e850-power-76283b10')\n hd=P('/usr/lib/systemd/system-shutdown')\n old=hd/'e850-acm-readback-b9131a0a'\n new=hd/'e850-acm-readback-76283b10'\n tz=P('/etc/timezone')\n def rootdir(p):\n  info=p.stat()\n  need(p.resolve(strict=True)==p and p.is_dir() and info.st_uid==0 and not info.st_mode&0o022,'unsafe folder')\n def write(p,b,mode):\n  with p.open('xb') as f:\n   f.write(b);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())\n  need(p.read_bytes()==b and p.stat().st_uid==0 and p.stat().st_mode&0o7777==mode,'write')\n for p in (hd,units,folder.parent,backup.parent,root):rootdir(p)\n need(list(hd.iterdir())==[old] and old.is_file() and old.stat().st_uid==0 and not old.is_symlink() and sha(old.read_bytes())=='689b9a1b1da0db78e590e0ea3e3ed532a53d907c3bb30274744684a2c412473a','previous hook')\n need(not any(os.path.lexists(q) for q in [backup,folder,desk/'PowerOff.desktop',new,*[units/i for i in entries]]),'conflict')\n need(tz.is_file() and not tz.is_symlink() and tz.stat().st_uid==0 and tz.read_bytes()==b'Etc/UTC\\n','timezone')\n need(P('/etc/localtime').resolve(strict=True)==P('/usr/share/zoneinfo/Asia/Seoul') and sha(P('/etc/localtime').read_bytes())=='2c8f4bb15dd77090b497e2a841ff3323ecbbae4f9dbb9edead2f8dd8fb5d8bb4' and cmd('date','+%z')=='+0900','tz state')\n need(cmd('timedatectl','show','-p','NTPSynchronized','--value')=='yes','time')\n need(cmd('id','-u','e850')=='1000' and not cmd('dpkg','--audit') and cmd('systemctl','is-enabled','fake-hwclock')=='enabled','prerequisites')\n need(sha(P('/lib/systemd/systemd-shutdown').read_bytes())=='ad0ba4aeb1a5bf97ed5eff1b04cde7a129c987cdfed0cf10817d8b5b45fc6181','shutdown')\n need(shutil.disk_usage('/').free>256*1024**2+11534336,'free')\n guard()\n pkgs=[]\n for key,data in FILES.items():\n  if key.endswith('.deb'):\n   p=root/key;write(p,data,0o600)\n   need(cmd('dpkg-deb','-f',str(p),'Package')==key[:-4],'package')\n   pkgs.append(str(p))\n  elif key in entries:write(root/key,data,0o644)\n need(len(pkgs)==6,'packages')\n def checked(argv,name,timeout=25):\n  log=root/name\n  with log.open('xb') as f:\n   ret=s.run(argv,env=dict(os.environ,DEBIAN_FRONTEND='noninteractive'),timeout=timeout,stdout=f,stderr=s.STDOUT)\n  print(name,ret.returncode,sha(log.read_bytes()),flush=True)\n  need(ret.returncode==0,name)\n checked(['systemd-analyze','verify','--man=no',*[str(root/i) for i in entries]],'units.log')\n checked(['dpkg','--no-act','--install',*pkgs],'simulate.log')\n guard()\n checked(['dpkg','--install',*pkgs],'dpkg.log',60)\n guard()\n need(not cmd('dpkg','--audit') and 'FileManager=thunar' in read('/etc/xdg/xfce4/helpers.rc').splitlines() and P('/usr/bin/xfce4-mime-helper').is_file() and P('/usr/share/xfce4/helpers/thunar.desktop').is_file(),'helper')\n print('FILE_MANAGER_INSTALLED',flush=True)\n backup.mkdir(mode=0o700)\n write(backup/'timezone',tz.read_bytes(),0o644)\n write(backup/old.name,old.read_bytes(),0o600)\n tmp=tz.with_name('.timezone-e850-76283b10')\n write(tmp,b'Asia/Seoul\\n',0o644)\n os.replace(tmp,tz)\n folder.mkdir(mode=0o755)\n os.chmod(folder,0o755)\n for item in files:write(folder/item,FILES[item],0o644)\n for item in entries:write(units/item,FILES[item],0o644)\n guard()\n write(new,FILES['readback'],0o700)\n s.run(['/bin/sh','-n',new],check=True,timeout=4)\n s.run(['/bin/sh',new,'check'],check=True,timeout=4)\n need(old.read_bytes()==(backup/old.name).read_bytes(),'old hook changed')\n old.unlink()\n os.sync()\n guard()\n checked(['systemctl','daemon-reload'],'reload.log')\n checked(['systemctl','enable','--now','e850-poweroff.socket','e850-power-icon@e850.service'],'activate.log')\n need(cmd('systemctl','is-active','e850-poweroff.socket')=='active' and cmd('systemctl','is-active','e850-power-icon@e850.service')=='active','activation')\n sock=P('/run/e850-poweroff.sock')\n need(sock.is_socket() and sock.stat().st_uid==1000 and sock.stat().st_mode&0o777==0o600,'socket')\n need(cmd('runuser','-u','e850','--','sha256sum',str(desk/'PowerOff.desktop')).split()[0]==sha(FILES['PowerOff.desktop']),'launcher')\n guard()\n print('ACTIVE',cmd('date','+%s.%Z'),read('/etc/timezone'),sha(new.read_bytes()),flush=True)\n"+'def main(limit):')
compile(pr,'deploy','exec')
assert "s.run(['systemctl','poweroff']" not in pr
if sys.argv[2]=='dry':print('NO_TX',len(pr),sha(pr.encode()))
import types,dis,builtins
def bindings(script):
 ns={'__name__':'e850_review','__file__':'/run/test/apply'}
 exec(compile(script,'effective','exec'),ns)
 def unresolved(c):
  return {i.argval for i in dis.get_instructions(c) if i.opname=='LOAD_GLOBAL' and i.argval not in ns and not hasattr(builtins,i.argval)}.union(*(unresolved(t) for t in c.co_consts if isinstance(t,types.CodeType)))
 return set().union(*(unresolved(v.__code__) for v in ns.values() if isinstance(v,types.FunctionType)))
oldcode=pr.replace('def deploy(guard):\n import shutil\n','def deploy(guard):\n')
assert sha(oldcode.encode())=='2c4d55baeae2e6f6a98f1c33957c37642059583615b6322f0d2d159d7cf174e9'
print(bindings(oldcode),bindings(pr));assert bindings(oldcode)=={'shutil'} and bindings(pr)==set()
print('OLD_MISSING_SHUTIL NEW_BOUND')
code=pr.encode()
stage='/run/e850-desktop-'+token
upload='/dev/shm/e850-desktop-'+token
digest=sha(code)
print('CHECK_SHA',digest,'TOKEN',token,flush=True)
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
old='/run/e850-desktop-31af6f23c544/apply'
copy="import sys,hashlib;from pathlib import Path as P;p=P(sys.argv[1]);b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='2c4d55baeae2e6f6a98f1c33957c37642059583615b6322f0d2d159d7cf174e9';x=b.replace(bytes.fromhex(sys.argv[2]),bytes.fromhex(sys.argv[3]));assert hashlib.sha256(x).hexdigest()==sys.argv[4];open(sys.argv[5],'xb').write(x)"
a="def deploy(guard):\n".encode().hex()
b="def deploy(guard):\n import shutil\n".encode().hex()
extra.append('x=e850-desktop-31af6f23c544; d=/run/$x;test "$(sha256sum $d/apply|cut -c1-64)" = 2c4d55baeae2e6f6a98f1c33957c37642059583615b6322f0d2d159d7cf174e9 && grep -Eq "^STOP NameError name .shutil. is not defined$" "$d/log" && test "$(systemctl --failed --no-legend|wc -l)" = 1 && test ! -e /opt/e850-power && test ! -e /usr/bin/xfce4-mime-helper || exit 23;echo OBS=PREV:$(sha256sum $d/log|cut -c1-64);systemctl reset-failed $x')
extra.extend([f"printf %s {a} > {stage}/a; printf %s {b} > {stage}/b",f'umask 077;python3 -I -c "{copy}" {old} $(cat {stage}/a) $(cat {stage}/b) {digest} {stage}/apply'])
extra.append(f'test "$(sha256sum {stage}/apply|cut -c1-64)" = {digest} && systemd-run -q --unit=e850-desktop-{token} --property=RuntimeMaxSec=160 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply desktop 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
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

**11:47 KST** 설치 직전 별도 함수의 shutil 이름 누락을 수정했다. 실제 패키지 설치 전이며 기존 RAM 전달본을 그대로 활용한다. 31af6f23c544.json 28985d4341b9b6dd4ad56061ea9dbb571a408aa46263f7da6975d77b62196f37, d0635a46de5c.json 0893e11145a30f7a1aaba4f55f3e1cd0358432bbc6a1962c1bf930d7451a9065. 실패 원문과 같은 2c4d55ba…의 누락 전역 1개, 수정본 0개. WSL에서 전체 전달 코드의 전역과 중첩 코드 대조, 무송신 6줄 최대 934 B.

### 실패분과 구분한 설치 결과 및 읽기 전용 최종 로그

WSL Ubuntu · SHA256 `6de0b6221cf5a336d10f31abba4f7395d2ded321a2319cbd636d9c2989dcbc80`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-desktop-a6ed921f8632; test \"$(sha256sum \"$d\"/apply|cut -c1-64)\" = cbdb2d5dde3126f0a9c6b51fd312ea4632c7fc7db3262446036616961c3e841a || exit 41;echo OBS=STATE:$(systemctl is-active e850-desktop-a6ed921f8632 || :);for n in $(seq 1 10);do systemctl is-active --quiet e850-desktop-a6ed921f8632 || break; sleep .6;done;tail -n 17 \"$d\"/log |sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/' ;echo OBS=RV:$(systemctl show e850-desktop-a6ed921f8632 --value -p Result || :);echo OBS=DF:$(df -B1 --output=avail /|tail -1|xargs)","echo OBS=UI:$(systemctl is-active e850-poweroff.socket e850-power-icon@e850 e850-access e850-xfce@e850|xargs|tr ' ' .);echo OBS=NTP:$(timedatectl show -p NTPSynchronized --value);echo OBS=TZ:$(cat /etc/timezone);echo OBS=FM:$(test -x /usr/bin/xfce4-mime-helper && echo yes || echo no);echo OBS=FAILED:$(systemctl --failed --no-legend|wc -l);echo OBS=SYS:$(systemctl is-system-running);echo OBS=LOGIN:$(loginctl list-sessions --no-legend|wc -l);echo OBS=SYNC:$(date +%s.%Z)","d=/run/e850-desktop-a6ed921f8632;for f in units.log simulate.log dpkg.log activate.log;do if test -e \"$d/$f\";then echo OBS=FILE:$f;grep -iE 'error|failed|unknown|not found|invalid|warning' \"$d/$f\"|head -4|sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=PKG:/' ;fi;done;echo OBS=HO:$(ls /usr/lib/systemd/system-shutdown|xargs|tr ' ' .)"]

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

### 종료 확인 후 연결만 닫고 실제 종료 없이 상태 검증

WSL Ubuntu · SHA256 `637a91c1935664bd3a2fb09fc017bdca652f9b9b0633fbd6e36c24d9ecf1a378`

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
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))

def xfceenv():
 pids=sp.check_output(['/usr/bin/pgrep','-u',str(uid),'-x','xfdesktop'],text=True).split()
 assert len(pids)==1
 env=dict(v.split(b'=',1) for v in P('/proc/'+pids[0]+'/environ').read_bytes().split(b'\0') if b'=' in v)
 assert env[b'DISPLAY']==b':90' and env[b'HOME']==os.fsencode(home)
 value=env[b'DBUS_SESSION_BUS_ADDRESS'].decode()
 assert value.startswith('unix:')
 os.environ['DBUS_SESSION_BUS_ADDRESS']=value
 os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
 os.chdir(home)
def run(*args):
 r=sp.run(args,capture_output=True,text=True,timeout=7)
 if r.returncode:raise RuntimeError((P(args[0]).name,r.returncode,[k for k in ['fallback','FileManager','not found','failed','display','Application','usage'] if k in r.stderr]))
 return r.stdout.strip()
xfceenv()

import socket
for n in ['PowerOff.desktop','OV5647.desktop']:
 p=desk/n
 print(n,oct(p.stat().st_mode&0o777),hashlib.sha256(p.read_bytes()).hexdigest())
print('CLOCK',run('date','+%Z.%s'),run('timedatectl','show','-p','NTPSynchronized','--value'))
print('POWER',run('systemctl','is-enabled','e850-poweroff.socket','e850-power-icon@e850.service'))
with socket.socket(socket.AF_UNIX) as s:
 s.settimeout(9)
 s.connect('/run/e850-poweroff.sock')
 s.sendall(b'CHECK\n')
 v=s.recv(90)
 print('CHECK_CANCEL',bool(re.fullmatch(b'READY [0-9a-f]{32}\n',v)),v[:75] if v.startswith(b'HOLD ') else len(v))
print('PANEL',len(windows()),thermal())
print('FILE_MANAGER',run('/usr/bin/xfce4-mime-helper','--query','FileManager'))
'''
compile(code,'target','exec')
print(ssh('python3 -I - 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb',code.encode()).decode())
PY
```

### Xfce에서 Home과 루트 파일 관리자 창을 각각 열고 해당 창만 닫기

WSL Ubuntu · SHA256 `e3e17dd5a1aa0cff5966f290ce40a0f01fe88a9cc7278a7e23166f98a2a24e7e`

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
 if r.returncode or r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-fm-result-',delete=False) as f:
   f.write(r.stdout+r.stderr);print(P(f.name).name,hashlib.sha256(r.stdout+r.stderr).hexdigest())
  print(r.stdout.decode(errors='replace')[:260])
  raise RuntimeError((r.returncode,len(r.stderr),r.stderr.decode(errors='replace').splitlines()[-2:]))
 return r.stdout
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))

def xfceenv():
 pids=sp.check_output(['/usr/bin/pgrep','-u',str(uid),'-x','xfdesktop'],text=True).split()
 assert len(pids)==1
 env=dict(v.split(b'=',1) for v in P('/proc/'+pids[0]+'/environ').read_bytes().split(b'\0') if b'=' in v)
 assert env[b'DISPLAY']==b':90' and env[b'HOME']==os.fsencode(home)
 value=env[b'DBUS_SESSION_BUS_ADDRESS'].decode()
 assert value.startswith('unix:')
 os.environ['DBUS_SESSION_BUS_ADDRESS']=value
 os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
 os.chdir(home)
def run(*args):
 r=sp.run(args,capture_output=True,text=True,timeout=7)
 if r.returncode:raise RuntimeError((P(args[0]).name,r.returncode,[k for k in ['fallback','FileManager','not found','failed','display','Application','usage'] if k in r.stderr]))
 return r.stdout.strip()
xfceenv()

def is_thunar(w):
 return b'thunar' in (prop(w,b'WM_CLASS') or b'').lower()
def paths():
 return {w for w in windows() if is_thunar(w)}
print('helpers',run('/usr/bin/xfce4-mime-helper','--query','FileManager'))
print('windows before',len(paths()))
if paths():raise RuntimeError('existing browser')
for kind,path in [('HOME',home),('ROOT',P('/'))]:
 heat=thermal()
 prev=windows()
 rc=sp.run(['/usr/bin/exo-open','--launch','FileManager',path.as_uri()],stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=8).returncode
 for _ in range(40):
  t=paths()-prev
  if t:break
  time.sleep(.15)
 assert len(t)==1 and rc==0,(kind,len(t),rc)
 win=next(iter(t))
 time.sleep(.7)
 title=prop(win,b'_NET_WM_NAME') or prop(win,b'WM_NAME')
 assert title and title.endswith(b'Thunar')
 allowed=[b'Home',b'workspace',b'File System',b'File system',b'/',b'root']
 names=[n.decode() for n in allowed if title.startswith(n)]
 print(kind,'verified',rc,names,len(title),hashlib.sha256(title).hexdigest(),heat)
 assert names and win not in prev and paths()=={win} and title==prop(win,b'_NET_WM_NAME')
 # Address only the newly opened, unchanged Thunar window.
 send=api('XSendEvent',I,D,L,I,L,PTR(L))
 ev=(L*24)()
 ev[0]=33;ev[3]=display;ev[4]=win;ev[5]=atom(display,b'WM_PROTOCOLS',0);ev[6]=32;ev[7]=atom(display,b'WM_DELETE_WINDOW',0)
 assert send(display,win,0,0,ev)
 api('XSync',I,D,I)(display,0)
 for _ in range(30):
  if win not in windows():break
  time.sleep(.1)
 assert win not in windows()
print('CLOSED',len(paths()),thermal())
'''
compile(code,'target','exec')
print(ssh('python3 -I - 76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb',code.encode()).decode())
PY
```

### 종료 시각 관측 PowerShell 파서 무송신 검사

WSL Ubuntu · SHA256 `6ded3abb22ac338e11d85a5861df0f812f8ef8022e1b8261eb4623ba2e225e1f`

```bash
python3 -I - pair syntax <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","test \"$(sha256sum /usr/lib/systemd/system-shutdown/e850-acm-readback-76283b10 |cut -c1-64)\" = cdb1d5630f6b205fea18b63f520ffb7f7be6cde44a1c0d254c4d6f99de6917ba && test \"$(systemctl is-active e850-poweroff.socket)\" = active && test \"$(systemctl is-active fake-hwclock.service)\" = active && test \"$(systemctl is-system-running)\" = running && test ! -e /run/e850-camera/latest || exit 30;echo OBS=ARMED:$(date +%s)"]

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
import base64
name="    [Console]::WriteLine('PHASE=COMPLETE')"
assert preflight.QUERY.count(name)==1
late=r"""    $phase='OFF_READ'
    $proof=ReadUntil '(?m)^E850_(?:ROOT_RO_CLOCK_SAVED|HOLD)_76283b10_[0-9]+\n' 90000
    $event=[regex]::Match($proof,'(?m)^E850_(ROOT_RO_CLOCK_SAVED|HOLD)_76283b10_([0-9]+)\n')
    if(!$event.Success){throw [IO.InvalidDataException]::new()}
    [Console]::WriteLine('OBS=LAST:'+$event.Groups[1].Value+':'+$event.Groups[2].Value)
    if($event.Groups[1].Value -cne 'ROOT_RO_CLOCK_SAVED'){throw [IO.InvalidDataException]::new()}
"""
preflight.QUERY=preflight.QUERY.replace(name,late+name)
def validate():
 from unittest.mock import patch
 def check(argv,**kw):
  script=base64.b64decode(argv[-1]).decode('utf-16le')
  assert 'OFF_READ' in script and 'ROOT_RO_CLOCK_SAVED' in script and 'E850_' not in lines[-1]
  assert json.loads(kw['input'])==dict(commands=lines,marks=marks)
  if sys.argv[2]=='syntax':
   parser='$ErrorActionPreference="Stop";$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseInput([Console]::In.ReadToEnd(),[ref]$t,[ref]$e);if($e.Count){exit 2};"PS_OK"'
   s=real(['powershell.exe','-NoProfile','-NonInteractive','-Command',parser],input=script.encode('ascii'),capture_output=True,timeout=12)
   assert s.returncode==0 and s.stdout.strip()==b'PS_OK'
  return subprocess.CompletedProcess(argv,0,b'',b'')
 real=subprocess.run
 with patch.object(subprocess,'run',check):m['exchange'](helper,preflight,port,token,lines,marks,labels)
 print('NO_TX_TRANSPORT_OK',sys.argv[2])
validate()
if sys.argv[2]!='live':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],res.get('stop'),sep='\n')
if rc or not any(re.fullmatch(r'LAST:ROOT_RO_CLOCK_SAVED:[0-9]{10}',v) for v in res['details']) or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY

```

**11:48 KST** 기본 파일 관리자가 thunar로 연결됐다. Power Off 아이콘 0700, 선택 계정 전용 소켓 0600, 확인 후 취소 응답과 자동 활성화 통과. 사용자 종료 전 실제 폴더 창을 점검한다. a6ed921f8632.json 5aa1c624d83efd759f2474cc22f696d5266a0755610013d2dbe9d33d52787e18, e871b6645d00.json ba5531c03e688b94764d92c3e1cd8f084c00a2179d0e1207a0768a599652b74f, 이전 실패 로그 db4c7870f0d9abc1dbeef87951277fac941228286cd7e8b50cbfa0348ce1b585. 실제 systemd 의존성, dpkg 무기록 검사, 설치, reload, 활성화 각 rc 0. DESKTOP_FINISH 3808, 46°C, 280903680 B 여유. KST와 /etc/timezone 모두 Asia/Seoul, NTP yes, running, failed 0. /var/backups/e850-power-76283b10에 이전 시각 설정과 종료 관측본 보존. 현재 종료 관측은 이번 부팅에 한정한다. CHECK 이후 취소, FileManager thunar, 카메라 아이콘 해시 유지.

**11:48 KST** Xfce 기본 FileManager를 통해 Home과 File System이 각각 실제 Thunar 창으로 열리고 두 시험 창만 닫혔다. J1에서는 이번 부팅의 종료 관측만 준비한다. 종료는 보드 이동을 위한 GUI 확인 동작으로만 요청한다. 11:48 KST 기존 창 0개. Home workspace rc 0, 창 제목 SHA256 8d5e3d2d58883e4851d3af4fba39c8525e5171dffe0d3e320ac93ebe9907ed2a. File System rc 0, 2ce3e3d8db0c078b5e6dcb0c011bb37329df7a92d4a35b4bf7d1aab26466ecdd. 종료 뒤 0, 42→41°C. 종료 관측 PowerShell 파서와 무송신 경로 2줄 최대 763 B. GUI에서는 실제 파일을 저장한 다음 Power Off로 확인한다. 원격 창 소실만으로 DC 차단을 허용하지 않는다.

### GUI 사용자 종료 때 마지막 저장과 루트 상태를 J1에서 수신

WSL Ubuntu · SHA256 `627ea93859437dea0b6d8011adbfd576f105312889bca0edd5e5deff429374a4`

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
boot='76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","test \"$(sha256sum /usr/lib/systemd/system-shutdown/e850-acm-readback-76283b10 |cut -c1-64)\" = cdb1d5630f6b205fea18b63f520ffb7f7be6cde44a1c0d254c4d6f99de6917ba && test \"$(systemctl is-active e850-poweroff.socket)\" = active && test \"$(systemctl is-active fake-hwclock.service)\" = active && test \"$(systemctl is-system-running)\" = running && test ! -e /run/e850-camera/latest || exit 30;echo OBS=ARMED:$(date +%s)"]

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
import base64
name="    [Console]::WriteLine('PHASE=COMPLETE')"
assert preflight.QUERY.count(name)==1
late=r"""    $phase='OFF_READ'
    $proof=ReadUntil '(?m)^E850_(?:ROOT_RO_CLOCK_SAVED|HOLD)_76283b10_[0-9]+\n' 90000
    $event=[regex]::Match($proof,'(?m)^E850_(ROOT_RO_CLOCK_SAVED|HOLD)_76283b10_([0-9]+)\n')
    if(!$event.Success){throw [IO.InvalidDataException]::new()}
    [Console]::WriteLine('OBS=LAST:'+$event.Groups[1].Value+':'+$event.Groups[2].Value)
    if($event.Groups[1].Value -cne 'ROOT_RO_CLOCK_SAVED'){throw [IO.InvalidDataException]::new()}
"""
preflight.QUERY=preflight.QUERY.replace(name,late+name)
def validate():
 from unittest.mock import patch
 def check(argv,**kw):
  script=base64.b64decode(argv[-1]).decode('utf-16le')
  assert 'OFF_READ' in script and 'ROOT_RO_CLOCK_SAVED' in script and 'E850_' not in lines[-1]
  assert json.loads(kw['input'])==dict(commands=lines,marks=marks)
  if sys.argv[2]=='syntax':
   parser='$ErrorActionPreference="Stop";$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseInput([Console]::In.ReadToEnd(),[ref]$t,[ref]$e);if($e.Count){exit 2};"PS_OK"'
   s=real(['powershell.exe','-NoProfile','-NonInteractive','-Command',parser],input=script.encode('ascii'),capture_output=True,timeout=12)
   assert s.returncode==0 and s.stdout.strip()==b'PS_OK'
  return subprocess.CompletedProcess(argv,0,b'',b'')
 real=subprocess.run
 with patch.object(subprocess,'run',check):m['exchange'](helper,preflight,port,token,lines,marks,labels)
 print('NO_TX_TRANSPORT_OK',sys.argv[2])
validate()
if sys.argv[2]!='live':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],res.get('stop'),sep='\n')
if rc or not any(re.fullmatch(r'LAST:ROOT_RO_CLOCK_SAVED:[0-9]{10}',v) for v in res['details']) or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY

```

**11:49 KST** **사용자가 Xfce Power Off를 눌러 정상 종료한 실기기 검증 통과.** J1으로 루트 읽기 전용과 시각 저장을 확인했고 사용자가 동작등 소등을 확인했다. 보드 이동 후 DC만으로 자동 재연결과 새 NTP·아이콘의 영구 적용을 확인한다. 76283b10…에서 11:49:08 KST 수신 준비. 사용자 확인 버튼 뒤 11:49:23 KST LAST:ROOT_RO_CLOCK_SAVED:1797475763. e850-platform-obs-4701487a3866.json SHA256 9afbb96297515c3ca159be61a338a2aea39b23eb2e987b6c7b8f5b4c0406dbac. 11:49:24.691 KST viewer=disconnected. COM12·FTDI 0, 자동 대기 1. 모니터는 수신만 담당하며 종료를 지시하지 않았다. 일반 운용에는 J1이 필요하지 않다. LED는 사용자 관찰이고 UART 커널의 최종 문장과 전기적인 0 V는 계측하지 않았다.

### 이동 후 부팅에서 새 서비스·KST·NTP 및 두 영구 아이콘 확인

WSL Ubuntu · SHA256 `dfc22f573f82a84f1018f882388abeb75ded232fc94f1b220d70067d5d5ff4b9`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$devs=Get-PnpDevice -PresentOnly -ErrorAction Stop
"FTDI_present="+@($devs|Where-Object{$_.InstanceId -match "VID_0403&PID_6001"}).Count
"ACM_present="+@($devs|Where-Object{$_.InstanceId -match "VID_1D6B&PID_0104"}).Count
"FTDI_attached="+@(usbipd list|Where-Object{$_ -match "0403:6001"}).Count
"EthernetUp="+@(Get-NetAdapter -Physical|Where-Object{$_.Status -eq "Up" -and $_.MediaType -eq "802.3"}).Count
"VNC_count="+@(Get-Process vncviewer -ErrorAction SilentlyContinue).Count
"VPN="+(Get-Service Tailscale).Status
'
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
assert re.fullmatch('[0-9a-f]{64}',boot) and boot not in ('31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a')
assert boot not in ('b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f','76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb')
print('BOOT',boot,flush=True)
code=r'''import json,subprocess as s,os,pwd,hashlib,sys
from pathlib import Path as p
v=lambda q:p(q).read_text().strip()
boot=hashlib.sha256(v('/proc/sys/kernel/random/boot_id').encode()).hexdigest()
assert boot==sys.argv[1] and os.getuid()==1000
def run(*a):
 return s.check_output(a,text=True,timeout=6).strip()
state={}
for unit in ['fake-hwclock','systemd-timesyncd','e850-poweroff.socket','e850-power-icon@e850','e850-platform','e850-wifi','wpa_supplicant@wlan0','e850-remote-dns','e850-tailscaled','e850-access','e850-desktop@e850','e850-xfce@e850','e850-camera@e850','e850-camera-icon@e850']:
 row=dict(x.split('=',1) for x in run('systemctl','show',unit,'-p','ActiveState','-p','NRestarts','-p','ActiveEnterTimestampMonotonic').splitlines())
 state[unit]=[row['ActiveState'],int(row.get('NRestarts','0')),round(float(row['ActiveEnterTimestampMonotonic'])/1e6,3)]
d={'boot':boot,'units':state,'uptime':int(float(v('/proc/uptime').split()[0])),'sys':run('systemctl','is-system-running'),'net':v('/sys/class/net/wlan0/carrier'),'cpu':v('/sys/devices/system/cpu/online'),'root':run('findmnt','-rn','-o','SOURCE,FSTYPE','/'),'storage':int(v('/sys/fs/ext4/mmcblk0p24/errors_count')),'cam_freq':int(v('/sys/class/devfreq/17000040.devfreq_cam/cur_freq')),'runtime':[v('/sys/bus/platform/devices/'+dev+'/power/runtime_status') for dev in ('14410000.is_sensor1','14430000.exynos_is')]}
for path in ('/sys/class/udc/13600000.dwc3/state','/sys/class/drm/card0-HDMI-A-1/status'):
 try:d[p(path).parent.name]=v(path)
 except OSError:d[p(path).parent.name]='unavailable'
d['idle']=p('/run/e850-camera/preview.sock').is_socket() and not p('/run/e850-camera/latest').exists()
d['icon']=hashlib.sha256(p('/run/e850-desktop-e850/workspace/Desktop/OV5647.desktop').read_bytes()).hexdigest()
d['dns']=hashlib.sha256(p('/etc/systemd/system/e850-remote-dns.service').read_bytes()).hexdigest()
d['netdev']=sorted(i for i in os.listdir('/sys/class/net') if i in ('wlan0','tailscale0','eth0','usb0') and v('/sys/class/net/'+i+'/operstate') in ('up','unknown'))
import time
d['floor']=int(p('/etc/fake-hwclock.data').stat().st_mtime)
d['rtc']=v('/sys/class/rtc/rtc0/since_epoch')
d['tz']=run('date','+%Z%z')
d['timezone']=v('/etc/timezone')
d['power']=hashlib.sha256(p('/run/e850-desktop-e850/workspace/Desktop/PowerOff.desktop').read_bytes()).hexdigest()
d['power_socket']=p('/run/e850-poweroff.sock').is_socket()
d['helper']=p('/usr/bin/xfce4-mime-helper').is_file() and 'FileManager=thunar' in v('/etc/xdg/xfce4/helpers.rc').splitlines()
d['tmu']={v(z/'type'):[int(v(z/'temp')),v(z/'mode')] for z in p('/sys/class/thermal').glob('thermal_zone*')}
d['clock']=run('timedatectl','show','-p','NTPSynchronized','--value')
d['boot_sync']=p('/run/systemd/timesync/synchronized').exists()
d['failed']=len(run('systemctl','--failed','--no-pager','--no-legend','--plain').splitlines())
d['time']=time.time()
print(json.dumps(d))
'''
compile(code,'effective','exec')
import time
begin=time.time()
z=json.loads(ssh('python3 -I - '+boot,code.encode()))
end=time.time()
w=int(s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()']).strip())
z.update(host_window=[begin,end],estimated_lag=[round(begin-z['time'],3),round(end-z['time'],3)],pc_time=w)
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-clock-',suffix='.json',delete=False) as f:
 b=json.dumps(z,sort_keys=True,indent=2).encode()
 f.write(b)
 print(P(f.name).name,len(b),hashlib.sha256(b).hexdigest())
print(z)
assert z['sys']=='running' and z['net']=='1' and z['cpu']=='0-7' and z['storage']==0 and z['root']=='/dev/mmcblk0p24 ext4'
assert all(u[0]=='active' and u[1]==0 and u[2]>0 for u in z['units'].values())
assert z['13600000.dwc3']=='not attached' and len(z['tmu'])==3 and all(5000<=v[0]<76000 and v[0]!=10000 and v[1]=='enabled' for v in z['tmu'].values())
assert z['failed']==0 and z['timezone']=='Asia/Seoul' and z['tz']=='KST+0900'
assert z['helper'] and z['power_socket'] and z['power']=='278fcdba27a949d9ea6f3ba2e8da6feba973b99f0032502eaea1bce78cb678d8'
assert z['icon']=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
assert z['clock']=='yes' and z['boot_sync'] and abs(end-w/1000)<4 and begin-1<z['time']<end+1
PY
```

### 보드 이동과 전원 차단 이후 유선 Windows 자동 접속

WSL Ubuntu · SHA256 `cf78b0b7cf294a3a648edad3962becb6a91d3cff17a13587a792650d754f1182`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$log=Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1
if(!($log -and (Select-String -LiteralPath $log.FullName -SimpleMatch "2026-12-17T02:49:24.6912557Z viewer=disconnected" -Quiet))){throw "Unexpected log"}
$clock=[Diagnostics.Stopwatch]::StartNew()
while($clock.Elapsed.TotalSeconds -lt 630){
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

**11:53 KST** **이동 후에도 POWER 한 번, Windows 뷰어 자동 접속 성공.** 11:53:17.149 KST session=0 desktop=True, 자동 부모 및 터널 연결 1개, 수동 실행 0, COM12 없음. 새 서비스와 시각의 실제 기동을 확인한다. 사용자가 DC 외 통신선을 분리하고 POWER 한 번으로 동작등이 켜졌다고 확인했다. E850 Remote의 Windows 기록 857 B 90195fe094030fe1cadd1d36733479f4c8507c673c1d3c5abaf4ef36bd440c6d, Windows 프로그램 5bbf2897…, 응답 정상. 대기 시간은 이동과 촬영 준비를 포함하므로 부팅 속도로 해석하지 않는다.

### 실제 상태와 미기동 유닛을 분리한 기동 후 관측

WSL Ubuntu · SHA256 `2112038557792a74920ed3e8db3682dc605f804e74630b237616e8df379fbb0c`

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
boot='a8de9c23464db1ee8f9ddd506e4641257f359cfc07ece8bffda7cc00a6095072'
assert re.fullmatch('[0-9a-f]{64}',boot) and boot not in ('31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a')
assert boot not in ('b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f','76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb')
print('BOOT',boot,flush=True)
code=r'''import json,subprocess as s,os,pwd,hashlib,sys
from pathlib import Path as p
v=lambda q:p(q).read_text().strip()
boot=hashlib.sha256(v('/proc/sys/kernel/random/boot_id').encode()).hexdigest()
assert boot==sys.argv[1] and os.getuid()==1000
def run(*a):
 return s.check_output(a,text=True,timeout=6).strip()
state={}
for unit in ['fake-hwclock','systemd-timesyncd','e850-poweroff.socket','e850-power-icon@e850','e850-platform','e850-wifi','wpa_supplicant@wlan0','e850-remote-dns','e850-tailscaled','e850-access','e850-desktop@e850','e850-xfce@e850','e850-camera@e850','e850-camera-icon@e850']:
 row=dict(x.split('=',1) for x in run('systemctl','show',unit,'-p','ActiveState','-p','NRestarts','-p','ActiveEnterTimestampMonotonic').splitlines())
 state[unit]=[row['ActiveState'],int(row.get('NRestarts','0')),round(float(row['ActiveEnterTimestampMonotonic'])/1e6,3)]
d={'boot':boot,'units':state,'uptime':int(float(v('/proc/uptime').split()[0])),'sys':s.run(['systemctl','is-system-running'],text=True,capture_output=True,timeout=7).stdout.strip(),'net':v('/sys/class/net/wlan0/carrier'),'cpu':v('/sys/devices/system/cpu/online'),'root':run('findmnt','-rn','-o','SOURCE,FSTYPE','/'),'storage':int(v('/sys/fs/ext4/mmcblk0p24/errors_count')),'cam_freq':int(v('/sys/class/devfreq/17000040.devfreq_cam/cur_freq')),'runtime':[v('/sys/bus/platform/devices/'+dev+'/power/runtime_status') for dev in ('14410000.is_sensor1','14430000.exynos_is')]}
for path in ('/sys/class/udc/13600000.dwc3/state','/sys/class/drm/card0-HDMI-A-1/status'):
 try:d[p(path).parent.name]=v(path)
 except OSError:d[p(path).parent.name]='unavailable'
d['idle']=p('/run/e850-camera/preview.sock').is_socket() and not p('/run/e850-camera/latest').exists()
d['icon']=hashlib.sha256(p('/run/e850-desktop-e850/workspace/Desktop/OV5647.desktop').read_bytes()).hexdigest()
d['dns']=hashlib.sha256(p('/etc/systemd/system/e850-remote-dns.service').read_bytes()).hexdigest()
d['netdev']=sorted(i for i in os.listdir('/sys/class/net') if i in ('wlan0','tailscale0','eth0','usb0') and v('/sys/class/net/'+i+'/operstate') in ('up','unknown'))
import time
d['floor']=int(p('/etc/fake-hwclock.data').stat().st_mtime)
d['rtc']=v('/sys/class/rtc/rtc0/since_epoch')
d['tz']=run('date','+%Z%z')
d['timezone']=v('/etc/timezone')
d['power']=hashlib.sha256(p('/run/e850-desktop-e850/workspace/Desktop/PowerOff.desktop').read_bytes()).hexdigest() if p('/run/e850-desktop-e850/workspace/Desktop/PowerOff.desktop').is_file() else 'missing'
d['power_socket']=p('/run/e850-poweroff.sock').is_socket()
d['helper']=p('/usr/bin/xfce4-mime-helper').is_file() and 'FileManager=thunar' in v('/etc/xdg/xfce4/helpers.rc').splitlines()
d['tmu']={v(z/'type'):[int(v(z/'temp')),v(z/'mode')] for z in p('/sys/class/thermal').glob('thermal_zone*')}
d['clock']=run('timedatectl','show','-p','NTPSynchronized','--value')
d['boot_sync']=p('/run/systemd/timesync/synchronized').exists()
d['failed']=len(run('systemctl','--failed','--no-pager','--no-legend','--plain').splitlines())
d['issues']=[q.split()[0] for q in run('systemctl','--failed','--no-pager','--no-legend','--plain').splitlines() if q.split() and q.split()[0].startswith(('e850-','systemd-','wpa','fake-'))]
d['jobs']=[q.split()[1] for q in run('systemctl','list-jobs','--no-legend','--no-pager').splitlines() if len(q.split())>=2 and q.split()[1].startswith(('e850-','systemd-','wpa','fake-'))][:8]
d['time']=time.time()
print(json.dumps(d))
'''
compile(code,'effective','exec')
import time
begin=time.time()
z=json.loads(ssh('python3 -I - '+boot,code.encode()))
end=time.time()
w=int(s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()']).strip())
z.update(host_window=[begin,end],estimated_lag=[round(begin-z['time'],3),round(end-z['time'],3)],pc_time=w)
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-clock-',suffix='.json',delete=False) as f:
 b=json.dumps(z,sort_keys=True,indent=2).encode()
 f.write(b)
 print(P(f.name).name,len(b),hashlib.sha256(b).hexdigest())
print(z)
assert z['sys']=='running' and z['net']=='1' and z['cpu']=='0-7' and z['storage']==0 and z['root']=='/dev/mmcblk0p24 ext4'
assert all(u[0]=='active' and u[1]==0 and u[2]>0 for u in z['units'].values())
assert z['13600000.dwc3']=='not attached' and len(z['tmu'])==3 and all(5000<=v[0]<76000 and v[0]!=10000 and v[1]=='enabled' for v in z['tmu'].values())
assert z['failed']==0 and z['timezone']=='Asia/Seoul' and z['tz']=='KST+0900'
assert z['helper'] and z['power_socket'] and z['power']=='278fcdba27a949d9ea6f3ba2e8da6feba973b99f0032502eaea1bce78cb678d8'
assert z['icon']=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
assert z['clock']=='yes' and z['boot_sync'] and abs(end-w/1000)<4 and begin-1<z['time']<end+1
PY
```

### 이전과 달라진 종료 아이콘과 작업 폴더의 순서 대조

WSL Ubuntu · SHA256 `187347db92082e98bb4f378bd8d86f0f0f389eec75d2ab85434ce200be5834bc`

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
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))

def xfceenv():
 pids=sp.check_output(['/usr/bin/pgrep','-u',str(uid),'-x','xfdesktop'],text=True).split()
 assert len(pids)==1
 env=dict(v.split(b'=',1) for v in P('/proc/'+pids[0]+'/environ').read_bytes().split(b'\0') if b'=' in v)
 assert env[b'DISPLAY']==b':90' and env[b'HOME']==os.fsencode(home)
 value=env[b'DBUS_SESSION_BUS_ADDRESS'].decode()
 assert value.startswith('unix:')
 os.environ['DBUS_SESSION_BUS_ADDRESS']=value
 os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
 os.chdir(home)
def run(*args):
 r=sp.run(args,capture_output=True,text=True,timeout=7)
 if r.returncode:raise RuntimeError((P(args[0]).name,r.returncode,[k for k in ['fallback','FileManager','not found','failed','display','Application','usage'] if k in r.stderr]))
 return r.stdout.strip()
xfceenv()

unit='e850-power-icon@e850.service'
for un in (unit,'e850-xfce@e850','e850-camera-icon@e850'):
 r=run('systemctl','show',un,'-p','ActiveState','-p','Result','-p','ExecMainStatus','-p','ExecMainStartTimestampMonotonic','-p','ExecMainExitTimestampMonotonic','-p','NRestarts','-p','Type')
 print(un,r.replace('\n',','))
for p in (home.parent,home,desk,desk/'OV5647.desktop',P('/opt/e850-power/install-icon.py'),P('/etc/systemd/system/e850-power-icon@.service')):
 print(p.name,oct(p.lstat().st_mode&0o777),p.lstat().st_uid,int(p.lstat().st_ctime))
r=sp.run(['journalctl','-b','--no-pager','-o','cat','-u',unit],capture_output=True,text=True,timeout=7)
t=r.stdout
print('JOURNAL',r.returncode,len(t),[q for q in ('FileNotFoundError','Permission denied','workspace','Desktop','RuntimeError','invalid desktop','File exists','No entries','install-icon.py') if q in t],len(r.stderr))
for marker in ('Failed to set up mount namespacing','No such file or directory','did not run','failed with result','Exec format error','status=1/FAILURE'):
 if marker in t: print('EVENT',marker)
print('CURRENT_ICON',os.path.lexists(desk/'PowerOff.desktop'))
print('USERDESK',os.path.isdir(desk),os.access(desk,os.W_OK))
print('HELPER',run('/usr/bin/xfce4-mime-helper','--query','FileManager'))
print('CLOCK',run('date','+%Z.%s'),run('timedatectl','show','-p','NTPSynchronized','--value'))
print('TEMP',thermal())'''
compile(code,'target','exec')
print(ssh('python3 -I - a8de9c23464db1ee8f9ddd506e4641257f359cfc07ece8bffda7cc00a6095072',code.encode()).decode())
PY
```

**11:55 KST** 새 부팅 a8de9c23…에서 NTP·KST·Wi-Fi·자동 PC 접속 및 파일 관리자·카메라 아이콘을 확인했다. 종료 소켓은 active, 종료 아이콘만 workspace 생성 전 실행되어 실패했다. 일반 계정으로 현재 아이콘을 되살리고 다음 부팅의 선행 조건을 고친다. e850-dc-clock-72swixlo.json 2193 B 01e98989a254251f4aeed49a06526884c07b69547160526a69ae9afcc401d2ae. RTC·시스템·PC 일치, 1797476076.681초는 호스트 구간 [1797476075.095, 1797476076.831] 안이다. fake-hwclock 14.122초, NTP 서비스 15.080초, SSH 42.402초, 동기화 표시 yes, USB 분리, 37~39°C, ext4 오류 0. 최초 조회에서 is-system-running rc 1을 예외로 처리하여 개별 상태가 출력되지 않았다. e850-retrieve-err-0rs0kou4 537 B 1c948afb299b74e5e41272b45958fd9e106f8e03857b58acddcc6d70d592b113. 원본 유지, 재시작 없이 세부 상태부터 저장했다. Xfce Type=simple 32.706초, 종료 아이콘 32.715~32.921초 FileNotFoundError(workspace), 카메라 아이콘 32.838~33.044초 성공. 해당 계정의 Xfce 작업 폴더가 생성된 뒤 같은 설치 경로만 호출한다.

### 첫 적용 아이콘 설치기

수정 전 보드 Power Off 용도. SHA256 `5a3c0dd007297ba037285c07ce78e1df25f97a2c02e5e8d8bb1670d826d8bfbe`다. 11:53 기동 시 작업 폴더 생성 전 실행됐다. 신규 설치에는 현재 소스를 사용한다.

```python
"""Populate only the logged-in user's ephemeral E850 desktop."""
from pathlib import Path
import os
import pwd
import stat
import sys
import re

uid = os.geteuid()
home = Path('/run/e850-desktop-' + pwd.getpwuid(uid).pw_name) / 'workspace'
for folder in (home.parent, home):
    if uid < 1000 or folder.resolve(strict=True) != folder or folder.stat().st_uid != uid:
        raise RuntimeError('invalid desktop')
desktop = home / 'Desktop'
desktop.mkdir(mode=0o700, exist_ok=True)
if desktop.resolve(strict=True) != desktop or desktop.stat().st_uid != uid:
    raise RuntimeError('invalid desktop folder')
isp = sys.argv[1:] == ['--isp']
power = sys.argv[1:] == ['--poweroff']
if sys.argv[1:] and not (isp or power):
    raise ValueError('unknown launcher')
icon = desktop / ('PowerOff.desktop' if power else 'OV5647-ISP.desktop' if isp else 'OV5647.desktop')
data = Path(__file__).with_name(icon.name).read_bytes()
if isp:
    base = Path(__file__).resolve().parent
    if base not in (Path('/opt/e850-isp'), home.parent / 'isp'):
        raise RuntimeError('invalid ISP application path')
    if not re.fullmatch(r'/[A-Za-z0-9_./-]+', str(base)):
        raise RuntimeError('unsafe launcher path')
    data = data.replace(b'/opt/e850-isp/', os.fsencode(base) + b'/')
try:
    with icon.open('xb') as f:
        f.write(data)
        f.flush()
        os.fchmod(f.fileno(), 0o700)
except FileExistsError:
    if icon.is_symlink() or not stat.S_ISREG(icon.lstat().st_mode) or icon.read_bytes() != data:
        raise RuntimeError('existing launcher preserved')
```

### 같은 세션에서 일반 계정으로 바탕화면 종료 아이콘만 복구

WSL Ubuntu · SHA256 `b5a1e6318d3cbfe31edf769eaa3e9840ccce58a2096d977d25120f453244667b`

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
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))

def xfceenv():
 pids=sp.check_output(['/usr/bin/pgrep','-u',str(uid),'-x','xfdesktop'],text=True).split()
 assert len(pids)==1
 env=dict(v.split(b'=',1) for v in P('/proc/'+pids[0]+'/environ').read_bytes().split(b'\0') if b'=' in v)
 assert env[b'DISPLAY']==b':90' and env[b'HOME']==os.fsencode(home)
 value=env[b'DBUS_SESSION_BUS_ADDRESS'].decode()
 assert value.startswith('unix:')
 os.environ['DBUS_SESSION_BUS_ADDRESS']=value
 os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
 os.chdir(home)
def run(*args):
 r=sp.run(args,capture_output=True,text=True,timeout=7)
 if r.returncode:raise RuntimeError((P(args[0]).name,r.returncode,[k for k in ['fallback','FileManager','not found','failed','display','Application','usage'] if k in r.stderr]))
 return r.stdout.strip()
xfceenv()

import socket
base=P('/opt/e850-power')
installer=base/'install-icon.py'
dest=desk/'PowerOff.desktop'
icon=base/dest.name
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(installer)=='5a3c0dd007297ba037285c07ce78e1df25f97a2c02e5e8d8bb1670d826d8bfbe'
assert sha(icon)=='278fcdba27a949d9ea6f3ba2e8da6feba973b99f0032502eaea1bce78cb678d8'
assert not os.path.lexists(dest) and home.resolve(True)==home and home.stat().st_uid==uid
assert run('systemctl','show','-p','ActiveState','--value','e850-power-icon@e850')=='failed'
j=run('journalctl','-b','-u','e850-power-icon@e850','--no-pager','-o','cat')
assert 'FileNotFoundError' in j and str(home) in j
print('BEFORE',len(j),hashlib.sha256(j.encode()).hexdigest())
run('/usr/bin/python3','-I',str(installer),'--poweroff')
assert sha(dest)==sha(icon) and stat.S_IMODE(dest.stat().st_mode)==0o700
print('RECOVERED',sha(dest),thermal())
with socket.socket(socket.AF_UNIX) as s:
 s.settimeout(8)
 s.connect('/run/e850-poweroff.sock')
 s.sendall(b'CHECK\n')
 v=s.recv(90)
 print('CHECK_CANCEL',bool(re.fullmatch(b'READY [0-9a-f]{32}\n',v)),v[:75] if v.startswith(b'HOLD ') else len(v))
for p in (P('/opt/e850-camera/install-icon.py'),P('/usr/local/bin/e850-xfce.py'),P('/etc/systemd/system/e850-camera-icon@.service')):
 if os.access(p,os.R_OK):
  print(p.name,sha(p),stat.S_IMODE(p.stat().st_mode))
print('SUDO',run('id','-u'),P('/usr/bin/sudo').is_file())'''
compile(code,'target','exec')
print(ssh('python3 -I - a8de9c23464db1ee8f9ddd506e4641257f359cfc07ece8bffda7cc00a6095072',code.encode()).decode())
PY
```

### workspace 누락 재현, 병행 시작과 기존 파일 보존

WSL Ubuntu · SHA256 `58006bf49617614e1a68a9b5be1e299c36c39c86e9449724eaf54f56577d1e14`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import tempfile,os,pwd,sys,shutil,subprocess as s,hashlib
r=P('tools/desktop')
uid=os.geteuid()
assert 1000<=uid<60000
old=P('docs/archive/20261217-independent-power_KO.md').read_text().split('### 첫 적용 아이콘 설치기\n',1)[1].split('```python\n')[1].split('```')[0]
assert hashlib.sha256(old.encode()).hexdigest()=='5a3c0dd007297ba037285c07ce78e1df25f97a2c02e5e8d8bb1670d826d8bfbe'
src=(r/'install-icon.py').read_text()
assert hashlib.sha256(src.encode()).hexdigest()=='18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa'
with tempfile.TemporaryDirectory() as path:
 root=P(path).resolve()
 rt=root/('e850-desktop-'+pwd.getpwuid(uid).pw_name)
 rt.mkdir(mode=0o700)
 base=rt/'isp';base.mkdir()
 for f in ('PowerOff.desktop','OV5647.desktop','OV5647-ISP.desktop'):shutil.copy(r/f,base/f)
 for name,code in [('bad',old),('ok',src)]:
  assert code.count('/run/e850-desktop-')==1
  (base/name).write_text(code.replace('/run/e850-desktop-',str(root)+'/e850-desktop-'))
 argv=[sys.executable,'-I',str(base/'ok')]
 a=s.run([*argv[:-1],base/'bad','--poweroff'],capture_output=True)
 assert a.returncode and b'FileNotFoundError' in a.stderr and b'workspace' in a.stderr
 w=rt/'workspace';desk=w/'Desktop'
 for order in [([],['--poweroff']),(['--poweroff'],[])]:
  for opts in order:s.run(argv+opts,check=True)
  for opts in order:s.run(argv+opts,check=True)
  for n in ('OV5647.desktop','PowerOff.desktop'):
   assert (desk/n).read_bytes()==(base/n).read_bytes() and (desk/n).stat().st_mode&0o777==0o700
  shutil.rmtree(w)
 jobs=[s.Popen(argv+args) for args in ([],['--poweroff'],['--isp'])]
 assert [j.wait(timeout=4) for j in jobs]==[0,0,0]
 def rejected():
  assert s.run(argv+['--poweroff'],capture_output=True).returncode!=0
 f=desk/'PowerOff.desktop';f.write_bytes(b'personal');rejected();assert f.read_bytes()==b'personal'
 f.unlink();f.symlink_to(base/'PowerOff.desktop');rejected();f.unlink()
 desk.chmod(0o755);rejected()
 shutil.rmtree(w);w.symlink_to(base);rejected();assert not (base/'Desktop').exists()
 w.unlink();rt.chmod(0o755);rejected();assert not w.exists()
 print('WORKSPACE_RACE_REPLAY; orders 2, concurrent 3, preserve 5')
PY
```

### 실제 PowerShell 파서와 관리자 전달 본문 무송신 검사

WSL Ubuntu · SHA256 `bcd138ce772ddad82c907c30a363bf780a84a56cfbf3a998787d1b99a4032acd`

```bash
python3 -I - dry <<'PY'
import ast,subprocess as sp,hashlib,base64,zlib,sys,re,shlex
from pathlib import Path as P
content=P('tools/desktop/install-icon.py').read_bytes()
assert hashlib.sha256(content).hexdigest()=='18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa'
code="import os,sys,stat,hashlib,time,shutil,subprocess as sp,base64\nfrom pathlib import Path as P\ndef ok(x,step):\n if not x:raise RuntimeError(step)\ndef val(path):return P(path).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=12).strip()\nsha=lambda b:hashlib.sha256(b).hexdigest()\ndef hw():\n z={}\n for d in P('/sys/class/thermal').glob('thermal_zone*'):\n  n=val(d/'type').removesuffix('_THERMAL')\n  t=int(val(d/'temp'))\n  ok(n not in z and val(d/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n  z[n]=t\n ok(set(z)=={'LITTLE0','LITTLE1','G3D'} and val('/sys/kernel/debug/exynos-thermal/emul_call')=='0','sensors')\n ok(val('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and cmd('findmnt','-nro','SOURCE,FSTYPE','/')=='/dev/mmcblk0p24 ext4','storage')\n ok(shutil.disk_usage('/').free>256*1024**2,'free')\n return max(z.values())\ndef main():\n ok(os.getuid()==0 and os.isatty(0) and os.environ.get('SUDO_UID')=='1000','admin')\n ok(sha(val('/proc/sys/kernel/random/boot_id').encode())=='a8de9c23464db1ee8f9ddd506e4641257f359cfc07ece8bffda7cc00a6095072','boot')\n start=hw()\n service='e850-power-icon@e850.service'\n ok(cmd('systemctl','show',service,'-p','ActiveState','--value')=='failed','changed')\n ok('FileNotFoundError' in cmd('journalctl','-b','-u',service,'--no-pager','-o','cat'),'diagnosis')\n ok(cmd('systemctl','is-active','e850-xfce@e850')=='active' and cmd('systemctl','is-active','e850-access')=='active','connection')\n data=base64.b64decode('SOURCE_B64',validate=True)\n ok(sha(data)=='18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa','incoming')\n compile(data,'install-icon.py','exec')\n prev={'e850-power':'5a3c0dd007297ba037285c07ce78e1df25f97a2c02e5e8d8bb1670d826d8bfbe','e850-camera':'26d2fd722800366c24d3c607fbd8674e309e0567d8bc6d1c795023c7262a0f82'}\n paths={name:P('/opt')/name/'install-icon.py' for name in prev}\n def safe(p):\n  st=p.lstat()\n  ok(p.resolve(strict=True)==p and st.st_uid==0 and not st.st_mode&0o022,'path')\n for name,p in paths.items():\n  safe(p.parent);safe(p)\n  ok(p.is_file() and p.stat().st_nlink==1 and sha(p.read_bytes())==prev[name],'original')\n bak=P('/var/backups/e850-icons-a8de9c23')\n safe(bak.parent)\n hook=P('/usr/lib/systemd/system-shutdown/e850-acm-readback-76283b10')\n safe(hook);safe(hook.parent)\n ok(sha(hook.read_bytes())=='cdb1d5630f6b205fea18b63f520ffb7f7be6cde44a1c0d254c4d6f99de6917ba','hook')\n ok(not os.path.lexists(bak) and not any(os.path.lexists(p.with_suffix('.new')) for p in paths.values()),'staging')\n bak.mkdir(mode=0o700)\n for name,p in paths.items():\n  os.link(p,bak/name,follow_symlinks=False)\n  with p.with_suffix('.new').open('xb') as f:\n   f.write(data);f.flush();os.fchmod(f.fileno(),0o644);os.fsync(f.fileno())\n os.sync()\n hw()\n installed=[]\n try:\n  for name,p in paths.items():\n   ok(sha(p.read_bytes())==prev[name] and sha(p.with_suffix('.new').read_bytes())==sha(data),'changed')\n   os.replace(p.with_suffix('.new'),p)\n   installed.append(name)\n  sp.run(['systemctl','start',service],check=True,timeout=18)\n  ok(cmd('systemctl','is-active',service)=='active','power icon')\n  ok(all(sha(p.read_bytes())==sha(data) for p in paths.values()),'readback')\n except Exception:\n  for name in reversed(installed):\n   if sha(paths[name].read_bytes())==sha(data) and sha((bak/name).read_bytes())==prev[name]:\n    os.replace(bak/name,paths[name])\n  os.sync()\n  raise\n os.replace(hook,bak/hook.name)\n os.sync()\n print('ICONS_APPLIED',sha(data),start,hw(),cmd('systemctl','is-system-running'),flush=True)\nif __name__=='__main__':main()".replace('SOURCE_B64',base64.b64encode(content).decode())
compile(code,'board','exec')
ctx={'__name__':'dry'}
exec(code,ctx)
assert not any(k in code for k in ('systemctl poweroff','shutdown -','reboot','sudoers','systemctl restart','saveenv'))
b=code.encode()
digest=hashlib.sha256(b).hexdigest()
arg=base64.b64encode(zlib.compress(b,9)).decode()
src=P('tools/desktop/Open-E850.ps1').read_text()
a=src.index("    $check = ");b=src.index("    & $ssh",a)
prefix=''.join(re.findall(r"'([^']*)'",src[a:b])).split('uid=$(sudo')[0]
assert prefix.endswith('exit 44; }; ') and 'test -t 0' in prefix
runtime='import sys,hashlib,base64,zlib;s=zlib.decompress(base64.b64decode(sys.argv[1]));assert hashlib.sha256(s).hexdigest()==sys.argv[2];exec(s)'
remote=prefix+'test $(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64) = a8de9c23464db1ee8f9ddd506e4641257f359cfc07ece8bffda7cc00a6095072 || exit 49; exec sudo -k /usr/bin/python3 -I -c '+shlex.quote(runtime)+' '+arg+' '+digest
assert '"' not in remote
assert shlex.split(remote.split('exec sudo -k ')[1])[-3:]==[runtime,arg,digest]
sp.run(['sh','-n','-c',remote],check=True)
assert len(remote)<7800 and remote.count('sudo -k ')==1
prefixps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in prefixps[-1]
# No password capture. The user enters it directly into the SSH console.
inner='\n'.join(prefixps)+r'''
$host.UI.RawUI.WindowTitle="E850 - SSH - Restore desktop icons"
$cfg = Join-Path $d "ssh_config"
$ssh = Join-Path $env:WINDIR "System32\OpenSSH\ssh.exe"
$check=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String("REMOTE"))
Write-Host "E850  |  Desktop icon startup fix"
Write-Host "Enter the BOARD sudo password at the prompt. Password input is hidden."
& $ssh -tt -F $cfg -o BatchMode=yes -o StrictHostKeyChecking=yes -o PreferredAuthentications=publickey -o ClearAllForwardings=yes e850 $check
$result=$LASTEXITCODE
if($result -eq 0){Write-Host "Saved and checked. No restart."}else{Write-Host "Stopped with code $result. No automatic retry."}
Start-Sleep -Seconds 4
exit $result
'''
inner=inner.replace('REMOTE',base64.b64encode(remote.encode()).decode())
# Windows PowerShell 5.1 passes native arguments via a command line. Use a
# quote-free Python bootstrap so embedded quote removal cannot alter it.
ps=r'''
$ErrorActionPreference="Stop"
$inner=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd().Trim()))
$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseInput($inner,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($inner))
if($encoded.Length -gt 31000){throw "length"}
if("RUNMODE" -eq "dry"){
 $check=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String(([regex]::Match($inner,'FromBase64String\("([A-Za-z0-9+/=]+)"\)').Groups[1].Value)))
 $bytes=([Text.Encoding]::UTF8.GetBytes($check))
 [Console]::WriteLine([Convert]::ToBase64String($bytes))
 exit 0
}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-EncodedCommand",$encoded)
"SSH_WINDOW_READY"
if(!$x.WaitForExit(215000)){throw "still open"}
"SSH_EXIT="+$x.ExitCode
exit $x.ExitCode
'''.replace('RUNMODE',sys.argv[1])
assert sys.argv[1] in ('dry','live')
print('ID',digest,len(remote),len(inner),flush=True)
o=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],input=base64.b64encode(inner.encode()),capture_output=True,timeout=230)
if sys.argv[1]=='dry':
 assert o.returncode==0,(o.returncode,len(o.stderr))
 assert base64.b64decode(o.stdout)==remote.encode()
 print('PowerShell 5.1 parser and payload checked')
else:
 print(o.returncode,[l for l in o.stdout.decode(errors='replace').splitlines() if l.startswith('SSH_')],len(o.stderr))
 if o.returncode:raise SystemExit(1)
PY
```

**11:58 KST** 현재 화면에 Power Off를 복원했고 종료 없는 소켓 응답 확인도 통과했다. 두 아이콘 설치기가 신뢰한 runtime 하위에 workspace를 직접 준비하도록 수정했다. 사용자가 선택한 Windows SSH 개인 인증으로 영구 적용한다. 설치기 이전 버전 5a3c0dd0…, 이전 카메라 설치기 30698c8의 26d2fd72…와 실물 일치. 오류 기록 589 B 3868e8b58a821910583688cd5d76ecbd5821da97f809b092f486de7383cb59ad. 기존 오류 재현, 반대 순서 2·동시 3·거부 5건 WSL 통과. 수정한 설치기 18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa. 기존 SSH 관리자 명령의 TTY·그룹·계정·키 검증을 재사용했다. PowerShell 구문과 전송 본문 무송신 확인, 실물 적용 본문 c64f6b93afb03df5a705676288166ef938d46319d6b2c3a2c797916a99200376. 사용자 인증 정보는 PC SSH 창에서만 입력한다.

### 보드의 두 설치기 백업·교체·실패 유닛 복구 및 일회 종료 관측물 회수

WSL Ubuntu · SHA256 `5a94dac8dc5b979383e973fe3f14f6792d3e30292781b683a7e174c31a88a41e`

```bash
python3 -I - live <<'PY'
import ast,subprocess as sp,hashlib,base64,zlib,sys,re,shlex
from pathlib import Path as P
content=P('tools/desktop/install-icon.py').read_bytes()
assert hashlib.sha256(content).hexdigest()=='18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa'
code="import os,sys,stat,hashlib,time,shutil,subprocess as sp,base64\nfrom pathlib import Path as P\ndef ok(x,step):\n if not x:raise RuntimeError(step)\ndef val(path):return P(path).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=12).strip()\nsha=lambda b:hashlib.sha256(b).hexdigest()\ndef hw():\n z={}\n for d in P('/sys/class/thermal').glob('thermal_zone*'):\n  n=val(d/'type').removesuffix('_THERMAL')\n  t=int(val(d/'temp'))\n  ok(n not in z and val(d/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n  z[n]=t\n ok(set(z)=={'LITTLE0','LITTLE1','G3D'} and val('/sys/kernel/debug/exynos-thermal/emul_call')=='0','sensors')\n ok(val('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and cmd('findmnt','-nro','SOURCE,FSTYPE','/')=='/dev/mmcblk0p24 ext4','storage')\n ok(shutil.disk_usage('/').free>256*1024**2,'free')\n return max(z.values())\ndef main():\n ok(os.getuid()==0 and os.isatty(0) and os.environ.get('SUDO_UID')=='1000','admin')\n ok(sha(val('/proc/sys/kernel/random/boot_id').encode())=='a8de9c23464db1ee8f9ddd506e4641257f359cfc07ece8bffda7cc00a6095072','boot')\n start=hw()\n service='e850-power-icon@e850.service'\n ok(cmd('systemctl','show',service,'-p','ActiveState','--value')=='failed','changed')\n ok('FileNotFoundError' in cmd('journalctl','-b','-u',service,'--no-pager','-o','cat'),'diagnosis')\n ok(cmd('systemctl','is-active','e850-xfce@e850')=='active' and cmd('systemctl','is-active','e850-access')=='active','connection')\n data=base64.b64decode('SOURCE_B64',validate=True)\n ok(sha(data)=='18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa','incoming')\n compile(data,'install-icon.py','exec')\n prev={'e850-power':'5a3c0dd007297ba037285c07ce78e1df25f97a2c02e5e8d8bb1670d826d8bfbe','e850-camera':'26d2fd722800366c24d3c607fbd8674e309e0567d8bc6d1c795023c7262a0f82'}\n paths={name:P('/opt')/name/'install-icon.py' for name in prev}\n def safe(p):\n  st=p.lstat()\n  ok(p.resolve(strict=True)==p and st.st_uid==0 and not st.st_mode&0o022,'path')\n for name,p in paths.items():\n  safe(p.parent);safe(p)\n  ok(p.is_file() and p.stat().st_nlink==1 and sha(p.read_bytes())==prev[name],'original')\n bak=P('/var/backups/e850-icons-a8de9c23')\n safe(bak.parent)\n hook=P('/usr/lib/systemd/system-shutdown/e850-acm-readback-76283b10')\n safe(hook);safe(hook.parent)\n ok(sha(hook.read_bytes())=='cdb1d5630f6b205fea18b63f520ffb7f7be6cde44a1c0d254c4d6f99de6917ba','hook')\n ok(not os.path.lexists(bak) and not any(os.path.lexists(p.with_suffix('.new')) for p in paths.values()),'staging')\n bak.mkdir(mode=0o700)\n for name,p in paths.items():\n  os.link(p,bak/name,follow_symlinks=False)\n  with p.with_suffix('.new').open('xb') as f:\n   f.write(data);f.flush();os.fchmod(f.fileno(),0o644);os.fsync(f.fileno())\n os.sync()\n hw()\n installed=[]\n try:\n  for name,p in paths.items():\n   ok(sha(p.read_bytes())==prev[name] and sha(p.with_suffix('.new').read_bytes())==sha(data),'changed')\n   os.replace(p.with_suffix('.new'),p)\n   installed.append(name)\n  sp.run(['systemctl','start',service],check=True,timeout=18)\n  ok(cmd('systemctl','is-active',service)=='active','power icon')\n  ok(all(sha(p.read_bytes())==sha(data) for p in paths.values()),'readback')\n except Exception:\n  for name in reversed(installed):\n   if sha(paths[name].read_bytes())==sha(data) and sha((bak/name).read_bytes())==prev[name]:\n    os.replace(bak/name,paths[name])\n  os.sync()\n  raise\n os.replace(hook,bak/hook.name)\n os.sync()\n print('ICONS_APPLIED',sha(data),start,hw(),cmd('systemctl','is-system-running'),flush=True)\nif __name__=='__main__':main()".replace('SOURCE_B64',base64.b64encode(content).decode())
compile(code,'board','exec')
ctx={'__name__':'dry'}
exec(code,ctx)
assert not any(k in code for k in ('systemctl poweroff','shutdown -','reboot','sudoers','systemctl restart','saveenv'))
b=code.encode()
digest=hashlib.sha256(b).hexdigest()
arg=base64.b64encode(zlib.compress(b,9)).decode()
src=P('tools/desktop/Open-E850.ps1').read_text()
a=src.index("    $check = ");b=src.index("    & $ssh",a)
prefix=''.join(re.findall(r"'([^']*)'",src[a:b])).split('uid=$(sudo')[0]
assert prefix.endswith('exit 44; }; ') and 'test -t 0' in prefix
runtime='import sys,hashlib,base64,zlib;s=zlib.decompress(base64.b64decode(sys.argv[1]));assert hashlib.sha256(s).hexdigest()==sys.argv[2];exec(s)'
remote=prefix+'test $(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64) = a8de9c23464db1ee8f9ddd506e4641257f359cfc07ece8bffda7cc00a6095072 || exit 49; exec sudo -k /usr/bin/python3 -I -c '+shlex.quote(runtime)+' '+arg+' '+digest
assert '"' not in remote
assert shlex.split(remote.split('exec sudo -k ')[1])[-3:]==[runtime,arg,digest]
sp.run(['sh','-n','-c',remote],check=True)
assert len(remote)<7800 and remote.count('sudo -k ')==1
prefixps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in prefixps[-1]
# No password capture. The user enters it directly into the SSH console.
inner='\n'.join(prefixps)+r'''
$host.UI.RawUI.WindowTitle="E850 - SSH - Restore desktop icons"
$cfg = Join-Path $d "ssh_config"
$ssh = Join-Path $env:WINDIR "System32\OpenSSH\ssh.exe"
$check=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String("REMOTE"))
Write-Host "E850  |  Desktop icon startup fix"
Write-Host "Enter the BOARD sudo password at the prompt. Password input is hidden."
& $ssh -tt -F $cfg -o BatchMode=yes -o StrictHostKeyChecking=yes -o PreferredAuthentications=publickey -o ClearAllForwardings=yes e850 $check
$result=$LASTEXITCODE
if($result -eq 0){Write-Host "Saved and checked. No restart."}else{Write-Host "Stopped with code $result. No automatic retry."}
Start-Sleep -Seconds 4
exit $result
'''
inner=inner.replace('REMOTE',base64.b64encode(remote.encode()).decode())
# Windows PowerShell 5.1 passes native arguments via a command line. Use a
# quote-free Python bootstrap so embedded quote removal cannot alter it.
ps=r'''
$ErrorActionPreference="Stop"
$inner=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd().Trim()))
$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseInput($inner,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($inner))
if($encoded.Length -gt 31000){throw "length"}
if("RUNMODE" -eq "dry"){
 $check=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String(([regex]::Match($inner,'FromBase64String\("([A-Za-z0-9+/=]+)"\)').Groups[1].Value)))
 $bytes=([Text.Encoding]::UTF8.GetBytes($check))
 [Console]::WriteLine([Convert]::ToBase64String($bytes))
 exit 0
}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-EncodedCommand",$encoded)
"SSH_WINDOW_READY"
if(!$x.WaitForExit(215000)){throw "still open"}
"SSH_EXIT="+$x.ExitCode
exit $x.ExitCode
'''.replace('RUNMODE',sys.argv[1])
assert sys.argv[1] in ('dry','live')
print('ID',digest,len(remote),len(inner),flush=True)
o=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],input=base64.b64encode(inner.encode()),capture_output=True,timeout=230)
if sys.argv[1]=='dry':
 assert o.returncode==0,(o.returncode,len(o.stderr))
 assert base64.b64decode(o.stdout)==remote.encode()
 print('PowerShell 5.1 parser and payload checked')
else:
 print(o.returncode,[l for l in o.stdout.decode(errors='replace').splitlines() if l.startswith('SSH_')],len(o.stderr))
 if o.returncode:raise SystemExit(1)
PY
```

### 실제 보드의 비공개 임시 폴더에서 초기 부재와 병행 생성 대조

WSL Ubuntu · SHA256 `edf91314a4d910ede339e11ac9dfe4be1db7a6de78e865b1a2aef25101e71e3d`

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
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))

def xfceenv():
 pids=sp.check_output(['/usr/bin/pgrep','-u',str(uid),'-x','xfdesktop'],text=True).split()
 assert len(pids)==1
 env=dict(v.split(b'=',1) for v in P('/proc/'+pids[0]+'/environ').read_bytes().split(b'\0') if b'=' in v)
 assert env[b'DISPLAY']==b':90' and env[b'HOME']==os.fsencode(home)
 value=env[b'DBUS_SESSION_BUS_ADDRESS'].decode()
 assert value.startswith('unix:')
 os.environ['DBUS_SESSION_BUS_ADDRESS']=value
 os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
 os.chdir(home)
def run(*args):
 r=sp.run(args,capture_output=True,text=True,timeout=7)
 if r.returncode:raise RuntimeError((P(args[0]).name,r.returncode,[k for k in ['fallback','FileManager','not found','failed','display','Application','usage'] if k in r.stderr]))
 return r.stdout.strip()
xfceenv()

import shutil
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
td=run('systemctl','show','-p','ActiveState','-p','Result','-p','NRestarts','-p','ExecMainStatus','e850-power-icon@e850.service')
print('STATE',td.replace('\n',','),flush=True)
print('CLOCK',run('timedatectl','show','-p','NTPSynchronized','--value'),run('date','+%s.%Z'))
dirs=[P('/opt/e850-power'),P('/opt/e850-camera')]
files=[p/'install-icon.py' for p in dirs]
sig=[sha(p) for p in files]
print('VERSION',sig,flush=True)
assert sig==['18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa']*2
assert 'ActiveState=active' in td and 'Result=success' in td and 'ExecMainStatus=0' in td
names=['PowerOff.desktop','OV5647.desktop']
with tempfile.TemporaryDirectory(dir=rt) as d:
 root=P(d)
 new=root/rt.name
 new.mkdir(mode=0o700)
 jobs=[]
 for i in (0,1):
  b=root/dirs[i].name
  b.mkdir()
  shutil.copyfile(dirs[i]/names[i],b/names[i])
  src=files[i].read_text()
  assert src.count('/run/e850-desktop-')==1
  (b/'install-icon.py').write_text(src.replace('/run/e850-desktop-',str(root)+'/e850-desktop-'))
  jobs.append(['/usr/bin/python3','-I',str(b/'install-icon.py')]+(['--poweroff'] if i==0 else []))
 assert not (new/'workspace').exists()
 for cmd in jobs:run(*cmd)
 def check():
  for i,k in enumerate(names):
   f=new/'workspace'/'Desktop'/k
   assert sha(f)==sha(desk/k)==sha(dirs[i]/k)
   assert stat.S_IMODE(f.stat().st_mode)==0o700 and f.stat().st_uid==uid
 check()
 shutil.rmtree(new/'workspace')
 procs=[sp.Popen(cmd,stdout=sp.DEVNULL,stderr=sp.DEVNULL) for cmd in jobs]
 assert [proc.wait(timeout=6) for proc in procs]==[0,0]
 check()
 print('TARGET_ISOLATED_EARLY_AND_CONCURRENT_OK')
print('CURRENT',run('systemctl','is-system-running'),len(run('systemctl','--failed','--no-legend','--no-pager','--plain').splitlines()),thermal(),run('systemctl','show','-p','ActiveEnterTimestampMonotonic','--value','e850-xfce@e850.service'))
'''
compile(code,'target','exec')
out=ssh('python3 -I - a8de9c23464db1ee8f9ddd506e4641257f359cfc07ece8bffda7cc00a6095072',code.encode())
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-ui-result-',delete=False) as f:
 f.write(out)
 print(P(f.name).name,len(out),hashlib.sha256(out).hexdigest())
print(out.decode())
PY
```

**11:59 KST** 사용자 PC SSH 창이 정상 종료됐다. 보드 관리자 명령 rc 0. 실제 적용 파일과 현재 바탕화면을 비교하고 별도 빈 폴더로 최초 생성 순서를 확인한다. SSH_WINDOW_READY, SSH_EXIT=0. 인증 입력을 출력하거나 저장하지 않았다. 이전 두 설치기와 종료 실험 전용 훅은 /var/backups/e850-icons-a8de9c23로 보존하도록 적용했다. Xfce와 카메라 서비스 재시작이나 보드 전원 조작은 없다.

**12:01 KST** **독립 POWER → 유선 PC 자동 Xfce → 수동 OV5647 컬러 실시간 영상 및 GUI 정상 종료 실측 통과.** 사용자가 보드를 옮긴 뒤에도 움직이는 컬러 영상과 사진 촬영을 확인했다. 현재 a8de9c23…, USB·UART 없이 DC와 센서로 운용 중이다. 두 아이콘 설치기 영구 적용 후 running, 실패 0, 41°C, NTP yes. 현행 GUI와 RAW를 보존하며 미검증 하드웨어 ISP 준비를 이어간다. 두 설치기 모두 18ba3c3d…로 확인, 종료 아이콘 서비스 active·status 0, Xfce 시작 시각 32.706809초 유지. 실제 보드에서 빈 임시 작업 폴더에 같은 소스와 경로만 분리해 종료 아이콘 선행 및 동시 생성을 확인했다. e850-ui-result-qtd778c5 312 B 6d202999f957b7080d1ba1c33279110d834d1be8a156a6f4df54918c0703f1a6. 변경 뒤 새 부팅에서 종료 아이콘 재생성, Windows 신규 로그인, 사용자 사진 파일의 이름·해시는 미확인이다. 사진이나 기존 통과 기록을 위해 전원 시험을 반복하지 않는다. 기존 두 설치기와 실험용 종료 훅은 백업에 보존했다.

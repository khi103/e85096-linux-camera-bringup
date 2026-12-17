# OV5647 ISP 실물 시험 준비와 기존 구동 경로 보존

### WSL Ubuntu에서 Windows PowerShell과 COM12로 복구 파일 대조

WSL Ubuntu · SHA256 `3f9aae30192cd00725f29cabaf5e44cdbc06dc2716f8e245856c74951cc77b10`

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
boot='6e17c2ff2d76c9b6f25a52fd1a43eeb8be0b5846141ccf7f7ed8e0e512706756'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for x in e850-platform.service e850-camera@e850.service e850-hdmi-init.service;do echo OBS=UNIT:$x:$(systemctl is-active $x):$(systemctl show -p FragmentPath --value $x);done;echo OBS=EXEC:$(grep ^ExecStart= /etc/systemd/system/e850-platform.service|tr ' ' '_'); echo OBS=SYSTEM:$(systemctl is-system-running); echo OBS=SPACE:$(df -k --output=avail /opt|tail -1|tr -d ' '); for name in fimc_is is_cis_ov5647;do echo OBS=LOADED:$name:$(sha256sum /sys/module/$name/notes/.note.gnu.build-id|cut -c1-64);done","for d in /opt/e850-ov-4796ad7d /opt/e850-isp-4225e64c /opt/e850-isp-fw-85a9df0;do echo OBS=DIR:$d:$(stat -c %a.%u.%g \"$d\" 2>/dev/null||echo absent);for p in \"$d\"/*;do if test -f \"$p\";then echo OBS=FILE:$p:$(stat -c %s.%a.%h \"$p\"):$(sha256sum \"$p\"|cut -c1-64);fi;done;done","for p in /boot/e850-r3-tmu-trial/* /boot/e850-ov-ready-30f86673/* /etc/systemd/system/e850-platform.service /opt/e850-camera/e850-camera.py;do if test -f \"$p\";then echo OBS=REC:$p:$(sha256sum \"$p\"|cut -c1-64);fi;done;for p in is_lib.bin is_rta.bin setfile_ov5647.bin;do echo OBS=PATH:$p:$(find /lib/firmware/ /vendor/firmware/ /vendor/etc/camera/ /data/ -name \"$p\" 2>/dev/null|wc -l);done;echo OBS=FWPATH:$(wc -c </sys/module/firmware_class/parameters/path)"]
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

### 13:42 KST 결과

실물 6e17c2ff…에서 COM12 관리자 및 현재 부팅 커널과 서비스 확인. 실험할 두 모듈은 WSL에 있다. 현재 initramfs 안의 한 부팅용 바인드 방식을 별도 사본에서 재사용한다. COM12 4/4 RC0. e850-platform-obs-a1a135a3ab4e.json a104a672c8a3febac1ac11daadb74bd61c00d0719f7d3f61bec6c6f494df88e8은 WSL 비공개 보존, Library 미연결. 45/43/42°C, ext4 오류 0, 274304 KiB 가용, systemd running, 플랫폼·HDMI 준비·카메라 active. 적재된 note의 SHA256은 a853f7f2…와 140593b7…, 플랫폼 서비스 6978d498…, RAW 287b3bef…. 기본 DTB 30f86673…와 initramfs b6609ba6…, 별도 사본 ca0efc62…와 f58a2acd… 보존. /opt/e850-isp-fw-85a9df0의 root 전용 is_lib.bin 86a640aa… 및 is_rta.bin 78777730… 일치. 검색한 네 디렉터리에서 세 이름 0건이며 사용자 지정 검색 경로 길이는 14바이트다. 모든 검색 위치에서 부재를 증명한 것은 아니다. 펌웨어 활성화·재부팅·장치 열기 없음.

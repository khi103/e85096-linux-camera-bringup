# 남은 Android 영역과 카메라 DVFS

[기존 vendor 실측](20261216-isp-runtime_KO.md)의 314572800 B 구간은 다시 읽지 않는다. p12의 중복 범위와 기존 p24 이름 목록을 제외한다. 남은 영역의 평문 이름과 V2/V3 표 후보를 찾아 개수만 확인한다. 전체 파티션을 복제하거나 마운트하지 않는다. 압축·암호화된 내부 자료나 다른 형식에 대한 부재 증명으로 쓸 수 없다.

### 원래 범위 검사 재개

WSL Ubuntu · SHA256 `ddbae432f442b9a47a5eb71b174e00e145b792c6ad663715a29ab84ef4265f07`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='9e29bdec21cd'
boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import base64,gzip,shlex,runpy,tempfile
dst='/opt/e850-isp-fw-85a9df0'
doc=Path('docs/archive/20261216-isp-stage_KO.md').read_text().split('### 입력 대기와 실제 원본 링크 수 반영')[1]
head=doc.split("blob=r'''")[1].split("dst=P(")[0]
lp=Path('tools/boot-stabilization/e850-prepare-wlbt-firmware.py').read_text()
assert hashlib.sha256(lp.encode()).hexdigest()=='52b07b7fd094edf5672257c4fdbcfc46457f1125026fd5af3e2e069d3fe55620'
parse=lp[lp.index('def read_at'):lp.index('def gpt(')]+lp[lp.index('def geometry('):lp.index('def copy_vendor(')]
obte=Path('docs/archive/20261216-isp-obte_KO.md').read_text()
candidate=obte[obte.index('def candidates(data):'):obte.index('pos=struct.pack(')]
code=head+parse+candidate+"dst=P('/opt/e850-isp-fw-85a9df0')\n"+r'''
import re,struct,zipfile,collections
def gate():
 base=P('/opt/e850-ov-4796ad7d/platform')
 for p in (base.parent,base,base/'startup.py',base/'startup-plan.json'):owned(p)
 checked(base/'startup.py','c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f',10478)
 checked(base/'startup-plan.json','ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c',28155)
 ops=runpy.run_path(str(base/'startup.py'))
 ops['state'](False)
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(shutil.disk_usage(dst.parent).free>128*1024**2 and dst.parent.stat().st_dev==P('/').stat().st_dev,'space')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 for dev in ('14430000.exynos_is','14410000.is_sensor1'):
  need(read('/sys/bus/platform/devices/'+dev+'/power/runtime_status')=='suspended','camera')
 need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware' and dst.parent.resolve()!=P('/lib/firmware').resolve(),'firmware path')
 for u in ('e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
  need(s.call(['systemctl','is-active','-q',u])==0,'service')
 return ops['temps']

name=re.compile(rb'setfile[_-][a-z0-9_.-]{1,56}\.bin',re.I)
def run():
 os.nice(12)
 temps=gate()
 start=time.monotonic()
 peak=0
 def watch():
  nonlocal peak
  peak=max(peak,max(temps().values()))
  need(time.monotonic()-start<400,'time')
  need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','ext4')
  need(peak<76000 and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','temperature')
  need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status')=='suspended' and not P('/run/e850-camera/latest').exists(),'camera requested')
  time.sleep(.05)

 watch()
 need(read('/sys/class/block/mmcblk0p12/start')=='258960','base')
 for ix,part in [(12,'super'),(15,'boot'),(17,'recovery'),(16,'persist'),(13,'cache')]:
  dev='mmcblk0p'+str(ix)
  sysdir=P('/sys/class/block')/dev
  need('PARTNAME='+part in read(sysdir/'uevent').splitlines(),'partition')
  length=int(read(sysdir/'size'))*512
  need(0<length<=4*1024**3,'length')
  names=set();headers=set();ov=set()
  with open('/dev/'+dev,'rb',buffering=0) as f:
   intervals=[(0,length)]
   if ix==12:
    ranges,h=vendor_ranges(f,0,length,length)
    need(h=='a3fc715e2cec6396af53d0771930f55e2df52186ffdd941f5685e0dd1284cd3f' and ranges==[(1573912576,314572800)],'metadata')
    a,n=ranges[0]
    print('EXCLUDED_VENDOR',a,n,flush=True)
    intervals=[(0,a),(a+n,length)]
   for begin,end in intervals:
    prev=b''
    for offset in range(begin,end,4194304):
     watch()
     buf=prev+read_at(f,offset,min(4194304,end-offset),length)
     if b'setfile' in buf.lower():names.update(name.findall(buf))
     if b'5647' in buf:ov.update(offset-len(prev)+m.start() for m in re.finditer(rb'ov[-_ ]?5647',buf,re.I))
     for magic in (b'\x78\x56\x34\x12',b'\x79\x56\x34\x12'):
      i=buf.find(magic)
      while i>=0:
       row=next(candidates(buf[i:i+65536]),None)
       if row and not row[0]:headers.add((offset-len(prev)+i,*row[1:]))
       i=buf.find(magic,i+4)
     prev=buf[-65536:]
     if (offset-begin)%268435456==0:print('AT',part,offset,peak,flush=True)
  print('AREA',part,length,len(names),sum(b'5647' in x for x in names),len(ov),len(headers),sorted(headers)[:6],flush=True)
 gate()
 print('DONE',peak,round(time.monotonic()-start,2))
if __name__=='__main__':
 target=P(__file__).parent
 with (target/'out').open('x') as f:
  os.chown(target/'out',0,1000);os.chmod(target/'out',0o640)
  os.chown(target,0,1000);os.chmod(target,0o710)
  sys.stdout=f
  try:run()
  except Exception as e:print('STOP',type(e).__name__,str(e)[:55]);raise
'''
compile(code,'stage','exec')
# Keep the administrator payload independent of the incoming user directory.
stage='/run/e850-isp-find-'+token
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
extra=[f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --unit=e850-isp-find-{token} --property=RuntimeMaxSec=425 /usr/bin/python3 -I {stage}/apply')
print('ROOT_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
g={'__name__':'dry'}
exec(code,g)
import struct
probe=struct.pack('<IIII',0x12345678,1,3,40)+bytes(24)
assert len(list(g['candidates'](probe)))==1 and not list(g['candidates'](probe[:-1]))
for n in (b'setfile_ov5647.bin',b'SETFILE_4EC.BIN'):
 assert g['name'].fullmatch(n)
assert not g['name'].fullmatch(b'ov5647.txt')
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

### 후보 집계 결과 보존

WSL Ubuntu · SHA256 `17ca1eeeaccaf0bdd5ef38abdc5da4c89b45675e2ff437401a107cfe857462a2`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
scan=cmd.split('u=$(id -un)')[0]+r'''
f=/run/e850-isp-find-9e29bdec21cd/out
for i in $(seq 1 410);do
 if test -r "$f" && grep -qE '^(DONE |STOP )' "$f";then break;fi
 sleep 1
done
cat "$f"
'''
subprocess.run(['sh','-n'],input=scan,text=True,check=True)
r=subprocess.run(ssh(scan),capture_output=True,timeout=430)
assert r.returncode==0 and not r.stderr
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-isp-names-',suffix='.txt',delete=False) as f:
 f.write(r.stdout)
 print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest())
for row in r.stdout.decode().splitlines():
 if row.startswith(('ROOT ','ZIP ')) and not re.fullmatch(r'(ROOT|ZIP) [a-zA-Z0-9_.-]{1,95}\.bin',row,re.I):continue
 if not row.startswith('AT ') or row==r.stdout.decode().splitlines()[-1]:print(row[:460])
PY
```

### 기동한 DT와 센서 DVFS 경로 대조

WSL Ubuntu · SHA256 `c70446c57174c45ec1ccdfbb4c831281a15d212519ceae2649c8d43a0769cc2a`

```bash
set -eu
d="$HOME/.local/share/e850-evidence"
f="$d/e850-inactive-ov-front-akh5f5vz/ov5647.dtb"
echo "e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb  $f" |sha256sum -c -
node=/exynos_is@14440000/is_dvfs/table0
for n in default ext_front front_preview front_preview_high_speed_fps max; do
 printf '%s CAM INT MIF ' "$n"
 for k in cam int mif;do fdtget -tu "$f" "$node" "${n}_$k"; done|xargs
done
p=/tmp/e850-isp-front-i16d0uQH/ov5647-xchoe938/drivers/media/platform/exynos/camera
sha256sum "$p"/{is-device-sensor_v2.c,is-video-sensor.c,is-dvfs.c,ischain/is-v8_20_0/is-hw-dvfs.c}
rg -n 'SENSOR_SCENARIO_MASK|SENSOR_SCN_MASK|SENSOR_SCN_SHIFT|SENSOR_SCENARIO_SHIFT' "$p"/{is-video.h,is-device-sensor.h}
rg -n 'scenario == SENSOR_SCENARIO_NORMAL|is_dvfs_sel_external|e850_raw_sensor_only\(device\)|IS_SENSOR_STAND_ALONE' "$p/is-device-sensor_v2.c"|tail -22
rg -n 'qos|dvfs|external scenario|RAW sensor-only' "$d/e850-idle-ring-l7_li9ew"|head -16|cut -c1-125 || true
```

### SSH에서 기동 상태와 진행 위치 확인

WSL Ubuntu · SHA256 `bb4ba16f3233173d60f63007507334b66272493f2e20e0430f1d2e18d428a872`

```bash
python3 -I - send <<'PY'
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
from pathlib import Path
import shlex

import re
cmd=r'''set -eu
test "$(id -u)" = 1000
test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d
cd /run/e850-desktop-e850/workspace/Desktop
cmp OV5647.desktop /opt/e850-camera/OV5647.desktop
test -x OV5647.desktop
echo LAUNCHER_OK
for unit in e850-platform e850-wifi wpa_supplicant@wlan0 e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850;do
 echo "$unit $(systemctl is-active "$unit") $(systemctl show "$unit" -p ActiveEnterTimestampMonotonic --value)"
done
if test -r /run/e850-isp-find-9e29bdec21cd/out;then grep -E '^AT |^DONE |^STOP ' /run/e850-isp-find-9e29bdec21cd/out | tail -1;fi
echo SLOT "$(test -e /run/e850-camera/latest && echo LIVE || echo ABSENT)"
echo STORAGE "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)"
echo CAM "$(cat /sys/class/devfreq/17000040.devfreq_cam/cur_freq)"
echo TEMP "$(cat /sys/class/thermal/thermal_zone*/temp|xargs)"
for dir in /sys/devices/system/cpu/cpufreq/policy*;do echo CPU "$(cat "$dir/scaling_governor") $(cat "$dir/scaling_cur_freq")";done
'''
s.run(['sh','-n','-c',cmd],check=True)
out=ssh(cmd)
assert out.startswith(b'LAUNCHER_OK\n') and re.fullmatch(rb'[-A-Za-z0-9_@. \n]+',out)
print(out.decode())
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-desktop-ready-',delete=False) as f:
 f.write(out);print(P(f.name).name,hashlib.sha256(out).hexdigest())
PY
```

### ACM 경유 상태 확인

WSL Ubuntu · SHA256 `72a65cd85f0d319e7d66dfe75e9fab4eb448b4ebe9a4288bd50a021e89f28a19`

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
boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=SYS:$(systemctl is-system-running||true);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=ROOT:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=MEM:$(awk \"/^MemAvailable:/{print \\$2}\" /proc/meminfo)","for u in e850-wifi e850-access wpa_supplicant@wlan0 e850-camera@e850 e850-xfce@e850 e850-isp-find-9e29bdec21cd;do echo OBS=UNIT:$u:$(systemctl is-active \"$u\"||true);done;tail -3 /run/e850-isp-find-9e29bdec21cd/out|tr -c \"a-zA-Z0-9_./:\\n\" \"_\"|sed \"s/^/OBS=FIND:/\"","journalctl -k -b -o cat --no-pager -n 130 |grep -Ei \"hang|timeout|locked|error|wlbt|stall|failed|panic|disconnect|oom|itmon|I/O\" |tail -8|cut -c1-80|sed -E \"s/([A-Fa-f0-9]{2}:){2,}[A-Fa-f0-9]{2}/MAC/g;s/[0-9a-fA-F]{9,}/ID/g\"|tr -c \"a-zA-Z0-9_.:/\\n\" \"_\"|sed \"s/^/OBS=K:/\""]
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

### FTDI 독립 수신과 복구본 대조

WSL Ubuntu · SHA256 `ef0c94d9b6f426445543bb952205da224612ad5da5a39f2b5ebe64b914121159`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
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
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-vga-receive-'))
print('PRIVATE',result.name,flush=True)
def forbid(*args,**kw):raise RuntimeError("TX prohibited")
import termios
with patch.object(a,'send',forbid),patch.object(a,'command',forbid),(result/'session.log').open('xb') as log:
 a.LOG=log
 a.host_guard()
 ctl.uart_guard(a,as_root=True)
 with f.serial(a) as fd:
  cfg=termios.tcgetattr(fd)
  assert cfg[4:6]==[termios.B115200]*2 and not cfg[3] & (termios.ICANON|termios.ECHO)
  a.read_uart(fd,12)
b=(result/'session.log').read_bytes()
print('RX',len(b),ns['sha'](b))
for k in [b'Kernel panic',b'I/O error',b'BUG:',b'CSIS',b'itmon',b'wlbt',b'lockup',b'watchdog',b'mmc',b'Call trace:',b'WARN',b'rcu',b'login:']:
 print(k,b.lower().count(k.lower()))
PY
```

### 호스트 표시와 실제 수신 구별

WSL Ubuntu · SHA256 `977571adf068c004fcf6cfe7d045e1f9333925531d7c1e9d02b9e9855a4f5e07`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib,re
b=(Path.home()/'.local/share/e850-evidence/e850-vga-receive-qnqzfpuk/session.log').read_bytes()
assert hashlib.sha256(b).hexdigest()=='c833f6c2cdc0dbee9fa3ef0092be284d648c98a62b0ac76adc20b04677b63fa8'
print(re.sub(rb'[0-9a-fA-F]{9,}',b'ID',b))
PY
```

### 원격 창과 접속 로그 확인

WSL Ubuntu · SHA256 `5875f81c9239b9fee0ae23ac750a545cb2a970be49f3a307162588d96d3cfb9f`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop";"viewer="+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue).Count;"tunnel="+@(Get-NetTCPConnection -State Established -LocalAddress 127.0.0.1 -LocalPort 15990 -ErrorAction SilentlyContinue).Count'
powershell.exe -NoProfile -NonInteractive -Command '$d=Join-Path $env:LOCALAPPDATA E850Remote;"autowait="+@(Get-CimInstance Win32_Process |Where-Object {$_.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect"}).Count; Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 2|ForEach-Object {Get-Content $_.FullName -Tail 4|ForEach-Object {$_ -replace "[0-9a-f:.]{7,}","-"}}'
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$ws=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
foreach($w in $ws){
 $p=Get-CimInstance Win32_Process -Filter ("ProcessId="+$w.Id)
 $parent=Get-CimInstance Win32_Process -Filter ("ProcessId="+$p.ParentProcessId)
 $auto=($parent.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect")
 $manual=($parent.CommandLine -match "Open-E850\.ps1")
 $links=@(Get-NetTCPConnection -OwningProcess $w.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
 "VNC auto=$auto manual=$manual connected=$links responsive="+$w.Responding
}'
powershell.exe -NoProfile -NonInteractive -Command '"Serial="+([System.IO.Ports.SerialPort]::GetPortNames() -contains "COM12"); $p=Join-Path $env:LOCALAPPDATA E850Remote\ssh_config; $target=($(Get-Content $p |Where-Object {$_ -match "^\s*HostName\s+"}|Select-Object -First 1) -split "\s+")[-1]; $ts=(& tailscale.exe status --json|ConvertFrom-Json); "Backend="+$ts.BackendState; $ts.Peer.psobject.Properties.Value|Where-Object {$_.TailscaleIPs -contains $target}|ForEach-Object {"online="+$_.Online+" last="+$_.LastSeen+" data="+$_.LastWrite}'
```

### Windows 전용 VPN 실행 경로 적용

WSL Ubuntu · SHA256 `e5367fc71a8b200ad351e74e528c541a90de96bcaaf066420ceb668eeb1f2fa5`

```bash
powershell.exe -NoProfile -NonInteractive -Command '"COM12="+([System.IO.Ports.SerialPort]::GetPortNames() -contains "COM12"); $p=Join-Path $env:LOCALAPPDATA E850Remote\ssh_config; $target=($(Get-Content $p |Where-Object {$_ -match "^\s*HostName\s+"}|Select-Object -First 1) -split "\s+")[-1]; $ts=(& "$env:ProgramFiles\Tailscale\tailscale.exe" status --json|ConvertFrom-Json); "Backend="+$ts.BackendState; $ts.Peer.psobject.Properties.Value|Where-Object {$_.TailscaleIPs -contains $target}|ForEach-Object {"online="+$_.Online+" last="+$_.LastSeen+" data="+$_.LastWrite}'
powershell.exe -NoProfile -NonInteractive -Command 'Get-Process -Name powershell -ErrorAction SilentlyContinue |Where-Object {$_.StartTime -gt (Get-Date).AddMinutes(-12)} | Select-Object StartTime,CPU,Responding'
```

### 등록된 호스트의 SSH 오류 분류

WSL Ubuntu · SHA256 `f03862b20259bbf0fd05915722236952f975fd88c242b80d40e491076ee016df`

```bash
python3 -I - send <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=18)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
b=ssh("head -c36 /proc/sys/kernel/random/boot_id|sha256sum; cat /sys/class/thermal/thermal_zone*/temp;cat /sys/fs/ext4/mmcblk0p24/errors_count")
print('same',b.startswith(b'45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'),[int(x) for x in b.splitlines()[1:] if x.isdigit()])
PY
```

### 대상 VPN과 실행기 잠금 확인

WSL Ubuntu · SHA256 `796f58dd23e635567e8c2064a70f4a85f7f4f8237185b28bccd85ab069fd1893`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$src=Get-Content -Raw (Join-Path $d Open-E850-Auto.ps1)
$peer=@(Get-Content -LiteralPath $cfg|ForEach-Object {if ($_ -match "^\s*HostName\s+(100\.(?:6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.\d+\.\d+)\s*$") {$Matches[1]}})
if($peer.Count -ne 1 -or !([ipaddress]::Parse($peer[0]).ToString() -eq $peer[0])){throw "peer"}
$client=Join-Path $env:ProgramFiles "Tailscale\tailscale.exe"
$reply=& $client ping --timeout=4s --c=1 --until-direct=false $peer[0]
"PONG="+[bool]($LASTEXITCODE -eq 0 -and $reply -match "^pong from ")
$j=& $client status --json |ConvertFrom-Json
$j.Peer.psobject.Properties.Value|Where-Object {$_.TailscaleIPs -contains $peer[0]}|Select-Object Online,Active,LastHandshake,LastSeen,RxBytes,TxBytes
try{$f=[IO.File]::Open((Join-Path $d "auto.lock"),"Open","Read","None");$f.Dispose();"AutoLock=free"}catch [IO.IOException]{"AutoLock=held"}
Get-CimInstance Win32_Process |Where-Object {$_.Name -eq "powershell.exe"} |Where-Object {$_.ProcessId -ne $PID}|ForEach-Object {"PS start="+$_.CreationDate+" auto="+($_.CommandLine -match "Open-E850-Auto")+" encoded="+($_.CommandLine -match "-EncodedCommand")}
'
```

### Windows 장치 연결 시각 조회

WSL Ubuntu · SHA256 `dd5a779b5c13e86c799b66e1518b52465230515ca5b5aab7250a977f31c98d10`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$a=@(Get-PnpDevice -Class Ports -PresentOnly|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)$"})
"Detected="+$a.Count
foreach($x in $a){ "Status="+$x.Status; Get-PnpDeviceProperty -InstanceId $x.InstanceId -KeyName DEVPKEY_Device_LastArrivalDate,DEVPKEY_Device_LastRemovalDate,DEVPKEY_Device_ProblemCode |Select-Object KeyName,Data }
"Viewer="+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue).Count
"Putty="+@(Get-Process -Name putty -ErrorAction SilentlyContinue).Count
'
```

### 기존 자동 연결 대기 복구

WSL Ubuntu · SHA256 `9fbe69400023750181ce4c5dd9e42c4976ef5d60a2aa5b37e67bfdfd0d9a5e6d`

```bash
set -eu
src=$(wslpath -w "$PWD/tools/desktop/Open-E850.ps1")
powershell.exe -NoProfile -NonInteractive -Command "\$source='$src';"'$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$viewer=Join-Path $d vncviewer.exe
$sha="bb2c6f031577b73ab107de6023c7913ba9e093a3852408da915ea4e100d79bac"
if((Get-FileHash $source).Hash -ne $sha){throw "new launcher"}
$t=$null;$err=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$t,[ref]$err)
if($err.Count){throw "parse"}
foreach($fn in $tree.FindAll({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 if($fn.Name -in "Wait-E850DesktopStart","Assert-E850PrivateFolder","Get-E850Peer","Get-E850Listener","Test-E850SshReady"){. ([ScriptBlock]::Create($fn.Extent.Text))}
}
Assert-E850PrivateFolder
$address=Get-E850Peer
"Existing="+@(Get-E850Listener).Count
"Ready="+(Test-E850SshReady $address)
"Policy="+(Get-ExecutionPolicy)
"VPN="+(Get-Service Tailscale).Status
"Startup="+(Test-Path (Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"))
"ExistingLauncher="+(Get-FileHash "$d\Open-E850.ps1").Hash
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "0198DAB5AB1F524EFDA0CB994B1CED2FC4D2A644EAEB874269762595AC4426AF"){throw "changed launcher"}
if((Get-FileHash $viewer).Hash -ne "58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9"){throw "viewer"}
$target=Join-Path $d "Open-E850-Auto.ps1"
$link=Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"
$exe=Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe"
if((Get-FileHash $target).Hash -ne $sha){throw "installed file"}
$launchArgs="-NoLogo -NoProfile -NonInteractive -File " + [char]34 + $target + [char]34 + " -AutoConnect"
$ws=New-Object -ComObject WScript.Shell
$actual=$ws.CreateShortcut($link)
if($actual.TargetPath -ne $exe -or $actual.Arguments -cne $launchArgs){throw "startup shortcut"}
if(Get-E850Listener){throw "already listening"}
$probe=[IO.File]::Open((Join-Path $d "auto.lock"),"Open","Read","None")
$probe.Dispose()
$job=Start-Process -FilePath $exe -ArgumentList $launchArgs -WindowStyle Minimized -WorkingDirectory $d -PassThru
if($job.WaitForExit(4000)){throw "Watcher exited"}
try {
 $probe=[IO.File]::Open((Join-Path $d "auto.lock"),"Open","Read","ReadWrite")
 $probe.Dispose()
 throw "No watcher lock"
} catch [IO.IOException] {
 if(!(Test-Path "$d\auto.lock") -or ($_.Exception.HResult -band 0xffff) -ne 32){throw}
}
"STARTUP_READY active="+@((Get-E850Listener)).Count
'
```

### 명령 전송 전 COM12 연결 단계 구분

WSL Ubuntu · SHA256 `2d6e62dc8826bcc898531537a9d60887e65e45fb80178af3fd02e10ee2545bbc`

```bash
python3 -I - <<'PY'
import subprocess as s,runpy,base64
from pathlib import Path
d=runpy.run_path("tools/functional-acceptance/e850-wifi-acm-redraw.py")
a=d['load_helper']()
source=a.TRANSPORT
start=source.index("$ErrorActionPreference")
end=source.index("    $phase='QUERY'")
part=source[start:end]
assert part.count('$p.Write(')==1 and '$p.Write([string][char]12)' in part
assert "ReadUntil $prompt 5000" in part
for p in ['OPEN','PASSIVE_PROMPT','REDRAW_PROMPT']:
 marker="$phase='"+p+"'"
 assert part.count(marker)==1
 part=part.replace(marker,marker+'; [Console]::WriteLine($phase)')
part+="""
    [Console]::WriteLine("ROOT_READY")
} catch {
    [Console]::WriteLine("STOP="+$phase+":"+$_.Exception.GetBaseException().GetType().Name)
    exit 2
} finally {
    [Console]::WriteLine("DISPOSE")
    if($p){$p.Dispose()}
}
"""
argv=[a.POWERSHELL,'-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(part.encode('utf-16-le')).decode()]
assert len(s.list2cmdline(argv))<28000
try:
 r=s.run(argv,capture_output=True,timeout=32)
 print(r.returncode,r.stdout,len(r.stderr))
except s.TimeoutExpired as e:print('TIMEOUT',e.stdout)
PY
```

### 시험 부팅의 LED 트리거 대조

WSL Ubuntu · SHA256 `383a15909345be8aa2bc58a00fc9f8862d1356014b0aa406cddd800aaa98585c`

```bash
d="$HOME/.local/share/e850-evidence"
dt="$d/e850-inactive-ov-front-akh5f5vz/ov5647.dtb"
echo "e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb  $dt"|sha256sum -c - &&
dtc -q -q -q -I dtb -O dts "$dt"|grep -E -i -A6 'ramoops|pstore|heartbeat|gpio-leds'
rg -i 'ramoops|pstore|console .+enabled|suspend entry|watchdog|thermal.*trip' "$d/e850-idle-ring-l7_li9ew"|cut -c1-135|head -26
```

### 호스트 재생 첫 시도

WSL Ubuntu · SHA256 `0167674aa870f0d4ad8c295228823da7ac35cee3cf1b5d5d424b23286ecddb77`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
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
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2769042,'987667cd'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-ov-4796ad7d/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a4092 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-vga-recovery-'))
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
wait_start=gate
def trigger(a,fd):
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a4092 0x8c000000'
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
compile(body,'recovery','exec')
import ast
assert body.count('0x2a4092')==2 and '0x2a3f7e' not in body
source=Path('tools/boot-stabilization/e850-ov-functional-trial.py').read_text()
s=source[source.index('def i2c_loaded('):source.index('def acm_payload(')]
scope={}
exec(body[body.index('def scoped('):body.index("g=ns['i2c_loaded']")],scope)
standalone=scope['scoped'](s)
compile(standalone,'loader','exec')
assert '2769042' in standalone and '987667cd' in standalone and '/opt/e850-ov-4796ad7d/' in standalone
assert 'saveenv' not in standalone
for txt in [s+s,s.replace('0x2a2f38','0x5')]:
 try:scope['scoped'](txt)
 except AssertionError:pass
 else:raise AssertionError
import zlib
d=Path.home()/'.local/share/e850-evidence'
for p,n,crc in [('e850-inactive-ov-front-akh5f5vz/ov5647.dtb',161412,'3f1fc887'),('e850-vga-txg9pzwh/initramfs.cpio.gz',2769042,'987667cd')]:
 b=(d/p).read_bytes()
 assert len(b)==n and zlib.crc32(b)==int(crc,16)
print('UART controller sizes and rejection OK')

import runpy,types,hashlib,sys
ns=runpy.run_path(sys.argv[1])
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
assert not any(x in body for x in ['saveenv ','systemctl','sudo ','ssh.exe','acm_loady(','reboot','reset '])
f=d/'e850-vga-boot-mp6rjib0/session.log'
data=f.read_bytes()
print('previous',len(data),hashlib.sha256(data).hexdigest())
prior=data.decode('latin1').replace('\r','').replace('\x00','')
start=prior.index('U-Boot 2026.01-dirty (')
signal='Hit any key to stop autoboot:  5 '
end=prior.index(signal,start)+len(signal)
s=prior[start:end]
assert 'Hit any key to stop autoboot: 0\x1b[K\n=> ' in prior[end:]
def replay(t,reply='Hit any key to stop autoboot: 0\x1b[K\n=> '):
 seq=iter([t,reply]);tx=[]
 a=types.SimpleNamespace(read_uart=lambda *args:next(seq),send=lambda fd,c:tx.append(c))
 try:ns['acm_window'](a,None)
 except RuntimeError:return False,tx
 return True,tx
assert replay(s)==(True,[' '])
for t in [s+s,s[:-1],'Kernel panic\n'+s,'=> '+s,'login:'+s,'Starting kernel ...'+s,'']:
 assert replay(t)==(False,[])
assert replay(s,'bad')==(False,[' '])
print('VALIDATED receive, 7 rejects, wrong prompt blocked, no real TX')
PY
```

### 신규 부팅 배너와 크기·CRC 회귀

WSL Ubuntu · SHA256 `e8b3be85972ce27963999a73b7e76a29994977d43d04051fea3ceb5cee253b2f`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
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
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2769042,'987667cd'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-ov-4796ad7d/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a4092 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-vga-recovery-'))
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
wait_start=gate
def trigger(a,fd):
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a4092 0x8c000000'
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
compile(body,'recovery','exec')
import ast
from pathlib import Path
assert body.count('0x2a4092')==2 and '0x2a3f7e' not in body
source=Path('tools/boot-stabilization/e850-ov-functional-trial.py').read_text()
s=source[source.index('def i2c_loaded('):source.index('def acm_payload(')]
scope={}
exec(body[body.index('def scoped('):body.index("g=ns['i2c_loaded']")],scope)
standalone=scope['scoped'](s)
compile(standalone,'loader','exec')
assert '2769042' in standalone and '987667cd' in standalone and '/opt/e850-ov-4796ad7d/' in standalone
assert 'saveenv' not in standalone
for txt in [s+s,s.replace('0x2a2f38','0x5')]:
 try:scope['scoped'](txt)
 except AssertionError:pass
 else:raise AssertionError
import zlib
d=Path.home()/'.local/share/e850-evidence'
for p,n,crc in [('e850-inactive-ov-front-akh5f5vz/ov5647.dtb',161412,'3f1fc887'),('e850-vga-txg9pzwh/initramfs.cpio.gz',2769042,'987667cd')]:
 b=(d/p).read_bytes()
 assert len(b)==n and zlib.crc32(b)==int(crc,16)
print('UART controller sizes and rejection OK')

import runpy,types,hashlib,sys
ns=runpy.run_path(sys.argv[1])
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
assert not any(x in body for x in ['saveenv ','systemctl','sudo ','ssh.exe','acm_loady(','reboot','reset '])
f=d/'e850-vga-boot-mp6rjib0/session.log'
data=f.read_bytes()
print('previous',len(data),hashlib.sha256(data).hexdigest())
prior=data.decode('latin1').replace('\r','').replace('\x00','')
start=prior.index('U-Boot 2026.01-dirty (')
signal='Hit any key to stop autoboot:  5 '
end=prior.index(signal,start)+len(signal)
s=prior[start:end]
assert 'Hit any key to stop autoboot: 0\x1b[K\n=> ' in prior[end:]
def replay(t,reply='Hit any key to stop autoboot: 0\x1b[K\n=> '):
 seq=iter([t,reply]);tx=[]
 a=types.SimpleNamespace(read_uart=lambda *args:next(seq),send=lambda fd,c:tx.append(c))
 try:ns['acm_window'](a,None)
 except RuntimeError:return False,tx
 return True,tx
assert replay(s)==(True,[' '])
for t in [s+s,s[:-1],'Kernel panic\n'+s,'=> '+s,'login:'+s,'Starting kernel ...'+s,'']:
 assert replay(t)==(False,[])
assert replay(s,'bad')==(False,[' '])
print('VALIDATED receive, 7 rejects, wrong prompt blocked, no real TX')
PY
```

### 현장 RESET 전용 수신과 검증된 4796ad7d 임시 기동

WSL Ubuntu · SHA256 `9e22bd931e41a74acb2427a24f2f767e4540909176446c8e31190cbee370629e`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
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
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2769042,'987667cd'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-ov-4796ad7d/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a4092 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-vga-recovery-'))
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
wait_start=gate
def trigger(a,fd):
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a4092 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)
PY
```

### 송신 금지 상태에서 부팅 신호만 보존

WSL Ubuntu · SHA256 `9110c46a912c23978bb81282a60ccb136b61fafc8e6778db71076af4e12bbecc`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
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
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-vga-passive-'))
print('PRIVATE',result.name,flush=True)
def forbid(*args,**kw):raise RuntimeError("TX prohibited")
import termios
with patch.object(a,'send',forbid),patch.object(a,'command',forbid),(result/'session.log').open('xb') as log:
 a.LOG=log
 a.host_guard()
 ctl.uart_guard(a,as_root=True)
 with f.serial(a) as fd:
  cfg=termios.tcgetattr(fd)
  assert cfg[4:6]==[termios.B115200]*2 and not cfg[3] & (termios.ICANON|termios.ECHO)
  print('RX_ONLY_READY',flush=True)
  a.read_uart(fd,210,lambda t:'login:' in t or 'Kernel panic' in t)
b=(result/'session.log').read_bytes()
print('RX',len(b),ns['sha'](b))
for k in [b'Kernel panic',b'I/O error',b'BUG:',b'CSIS',b'itmon',b'wlbt',b'lockup',b'watchdog',b'mmc',b'Call trace:',b'WARN',b'rcu',b'login:']:
 print(k,b.lower().count(k.lower()))
PY
```

## 판정 근거와 복구 범위

18시 51분에 이미 확인한 vendor를 제외하고 읽기 전용으로 처리했다. 보드에서 읽은 범위나 후보 개수는 응답을 받지 못해 미상이다. 이 결과를 근거로 호환 파일이 없다고 결론 내리지 않는다. 출력은 /run에만 두므로 재기동하면 없어질 수 있다. 같은 읽기를 다시 실행하지 않는다. 시간상 검색 도중 통신이 끊겼으나 eMMC 오류나 열 차단을 입증하는 로그는 아직 없다.

[보드 매뉴얼 11–12쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=12)과 DT e925b82c의 user_led1은 GPIO 기반 heartbeat다. 정지해도 전원 차단으로 단정할 수 없다. Windows의 COM12 등록과 실제 열기, VPN의 Online과 최근 handshake·실제 왕복을 구분한다. [현장 복구와 손실 위험](20261216-reset-prep_KO.md)을 참고한다. 기존 정상 종료 대신 강제 RESET을 사용하면 [ext4 저널](https://www.kernel.org/doc/html/latest/filesystems/ext4/journal.html)로 모든 파일 데이터를 복구할 수 있다고 보장하지 못한다. UART 부팅 명령의 첫 요청은 거절됐고 수신 전용 경로는 명령을 보내지 않는다. 무인 재시도나 POWER 시험 절차가 아니다.

같은 DT의 last_kmsg는 1이다. Linux 5.10.157의 drivers/soc/samsung/debug/debug-snapshot.c 885–904행에서 보존한 커널 링을 /proc/last_kmsg로 제공한다. 다음 부팅에서 읽을 수 있는지, 직전 부팅인지 먼저 확인한다. 보존이 보장되지는 않는다. 원문과 식별자는 비공개 보관한다.

## CAM 주파수의 의미

SS1 입력 0x10201은 is-video-sensor.c의 시나리오 마스크에서 NORMAL이다. is-device-sensor_v2.c 2728행은 이때 IS_SENSOR_STAND_ALONE을 해제한다. 2778행 및 4037–4052행의 외부 센서용 QoS·시나리오 선택과 4363행의 해제는 별도 조건이다. 현재 e850_raw_sensor_only는 ischain 미연결을 검사한다. 두 조건은 동일하지 않다. 시험 DT table0의 CAM/INT/MIF 값은 default·ext_front·front_preview_high_speed_fps·max 각각 690000/667000/1539000, front_preview 670000/534000/676000이다. 25초 시험에서 CAM은 88개 표본 모두 650000이었다. CPU DVFS와 구분하며 CAM 전환은 미통과다. 강제 최댓값이나 다른 센서의 행을 적용하지 않는다.

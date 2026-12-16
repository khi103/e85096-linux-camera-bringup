# OV5647 기본 부팅 후보의 크기와 구성 확인

기준 2cebe47. 아래는 WSL에서만 준비한 후보와 복구 입력이다. 보드 설치·재부팅·영구 전환을 실행하지 않았다. 원본 U-Boot 환경을 변경하지 않고 경로와 길이 조건을 유지하는 방법이다. 새 실습자는 자신의 검증된 부팅 환경과 소스에서 해당 입력을 생성해야 한다. 아래 역사적 식별자와 디렉터리를 가져다 쓰지 않는다.

[부팅한 VGA 수정본](20261216-vga-start_KO.md)은 initramfs 2,769,042 B를 사용한다. 기존 환경은 2,764,600 B를 로드했는지 검사하고 booti에도 같은 길이를 쓴다. 길이가 다르면 부팅을 시작할 수 없다. 압축 해제 결과를 변경하지 않고 pigz 2.8로 다시 압축했다. Linux r3의 lib/decompress_inflate.c 170–183행은 gzip 끝 위치를 넘기고 init/initramfs.c 464–485행은 0 바이트를 건너뛴다. 따라서 압축 뒤의 남는 영역만 0으로 채우고 1 B의 잘림·0 이외의 꼬리·과대 길이를 거부한다.

[기존 DT 오버레이](20261216-lan9514_KO.md)로 생성해 둔 mode1.dtb를 재사용했다. 이전에 UART로 적용한 Rev 2.0 LDO24의 4개 속성만 반영됐는지 모든 노드와 예약 영역을 대조한다. 이전 단계의 장치 직접 제어를 반복하지 않았다. 실물 회로가 다른 보드에는 적용하지 않는다.

### 기존 CPIO 재압축과 바이트 일치 확인

WSL Ubuntu · SHA256 `4c8db62ff0c21e6a56f487087e24b4f728b38bba804f0b84fc22ec04f0098903`

```bash
set -eu
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,os,subprocess as s,tempfile,zlib,gzip,zipfile,struct,json,runpy
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence'
sha=lambda b:hashlib.sha256(b).hexdigest()
src=d/'e850-vga-txg9pzwh'
z=d/'e850-pre-recovery-ai2ce9e8.zip'
assert sha(z.read_bytes())=='085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1'
with zipfile.ZipFile(z) as f:
 old=f.read('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz')
 olddt=f.read('boot/e850-r3-tmu-trial/ov5647.dtb')
assert len(old)==0x2a2f38 and zlib.crc32(old)==0xaab39030
assert len(olddt)==0x27684 and zlib.crc32(olddt)==0x2572fbf2
r=(src/'initramfs.cpio.gz').read_bytes()
assert sha(r)=='5b69e5dd146f52c405d327b10035fcc0680a59db64156d6980f8835e3036e628'
dt=(d/'e850-inactive-ov-front-akh5f5vz/ov5647.dtb').read_bytes()
assert sha(dt)=='e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb'
raw=gzip.decompress(r)
assert b'OV5647 trial unit selected 4796ad7d' in raw
assert b'/opt/e850-ov-4796ad7d' in raw
tool='/usr/bin/pigz'
print('pigz',sha(P(tool).read_bytes()),'cpio',len(raw),sha(raw),flush=True)
out=s.run([tool,'-n','-11','-I','1','-p','2','-c'],input=raw,capture_output=True,check=True,timeout=180,env={'PATH':'/usr/bin:/bin'})
assert not out.stderr and gzip.decompress(out.stdout)==raw
fit=out.stdout
print('new',len(fit),'space',len(old)-len(fit),flush=True)
assert 0<len(fit)<=len(old)
fixed=fit.ljust(len(old),b'\0')
assert gzip.decompress(fixed)==raw and s.check_output(['gzip','-dc'],input=fixed)==raw
assert len(fixed)==len(old)
folder=P(tempfile.mkdtemp(prefix='e850-ov-boot-fit-',dir='/tmp'))
print('HOST_ONLY',folder,flush=True)
(folder/'trial-initramfs.cpio.gz').write_bytes(fixed)
print(len(fixed),sha(fixed),hex(zlib.crc32(fixed)))
PY
```

### 기존 검증기에서 Device Tree 및 아카이브 구조 확인

WSL Ubuntu · SHA256 `a4638891a49cfe00886608a0d7ce8efa741355d59069cba6dd93d40cd1dfc56f`

```bash
set -eu
python3 -I - <<'PY'
from pathlib import Path as P
import gzip,runpy,struct,hashlib,subprocess as s,zlib,json,os,copy
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence'
f=P('/tmp/e850-ov-boot-fit-kbzl77ww')
assert f.is_dir() and not f.is_symlink() and f.stat().st_uid==os.getuid() and f.stat().st_mode&0o777==0o700
parse=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')['parse_fdt']
archive=runpy.run_path('tools/debian-rootfs/e850-fix-storage-initramfs.py')['parse']
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
 assert p.is_file() and not p.is_symlink()
 b=p.read_bytes()
 assert sha(b)==h
 return b
dt=checked(d/'e850-inactive-ov-front-akh5f5vz/ov5647.dtb','e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb')
edit=checked(d/'e850-inactive-lan9514-tlm3dd1x/mode1.dtb','580035fc9f0e548b04e438541419c2b4d93d087d8c91ca1d6f3e598b062cdf34')
assert len(dt)==0x27684 and len(edit)==161285
u32=lambda n:struct.pack('>I',n)
merged=edit[:4]+u32(len(dt))+edit[8:]+bytes(len(dt)-len(edit))
h,r,nodes,_=parse(dt)
path='/acpm_mfd_bus@11A50000/s2mpu12mfd@1f/regulators/LDO24'
assert nodes['/__symbols__']['l24_reg']==path.encode()+b'\0'
assert nodes[path]['regulator-name']==b'vmmc\0' and 'regulator-always-on' not in nodes[path]
assert nodes[path]['regulator-min-microvolt']==u32(1800000) and nodes[path]['regulator-max-microvolt']==u32(3375000)
assert not [(n,k) for n,v in nodes.items() for k,b in v.items() if k.endswith('-supply') and b==nodes[path]['phandle']]
nodes[path].update({'regulator-name':b'vdd_lan\0','regulator-min-microvolt':u32(3300000),'regulator-max-microvolt':u32(3300000),'regulator-always-on':b''})
def accept_dt(b):
 h2,r2,now,_=parse(b)
 return h2[1]==len(b)==len(dt) and h[5:8]==h2[5:8] and r2==r and now==nodes
assert accept_dt(merged) and not accept_dt(dt) and not accept_dt(edit)
assert not accept_dt(merged.replace(b'vdd_lan\0',b'vdd_bad\0',1))
before=checked(d/'e850-vga-txg9pzwh/initramfs.cpio.gz','5b69e5dd146f52c405d327b10035fcc0680a59db64156d6980f8835e3036e628')
fixed=checked(f/'trial-initramfs.cpio.gz','bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')
def same(a):
 if len(a)!=0x2a2f38:return False
 v=zlib.decompressobj(31)
 un=v.decompress(a)
 return v.eof and not any(v.unused_data) and len(v.unused_data)==167964 and un==gzip.decompress(before)
assert same(fixed) and not same(fixed[:-1]) and not same(fixed[:-1]+b'1') and not same(before)
e=archive(gzip.decompress(fixed))
assert len(e)==131 and e==archive(gzip.decompress(before))
stage=next(x[3] for x in e if x[0]=='bin/stage1-storage')
s.run(['/bin/sh','-n'],input=stage,check=True)
for pattern in [b'/opt/e850-ov-4796ad7d',b'4796ad7d3fabf2a1',b'4225e64c21ab6ecb',b'OV5647 trial unit selected 4796ad7d']:assert pattern in stage
out=f/'ov5647.dtb'
with out.open('xb') as v:v.write(merged)
assert s.check_output(['fdtget','-t','s',out,path,'regulator-name']).strip()==b'vdd_lan'
assert s.check_output(['fdtget','-t','u',out,path,'regulator-min-microvolt']).strip()==b'3300000'
for p in [out,f/'trial-initramfs.cpio.gz']:
 b=p.read_bytes()
 print('HOST',p.name,len(b),sha(b),'%08x'%zlib.crc32(b))
print('CPIO',len(e),'nodes',len(nodes),'negative 6')
PY
```

### 복구 사본에서 U-Boot 환경 조건 및 UART 원본 SHA256 대조

WSL Ubuntu · SHA256 `94402a6af53d03838db97b87ed742834be2668c995bcc1acb5232b4a0cb72bc5`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from zipfile import ZipFile
from pathlib import Path
import hashlib
p=Path.home()/'.local/share/e850-evidence/e850-recovery-reference-m8ahp9a6.zip'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='3011bd0116c37fa0fffde36d5e7afcef02f40d22d8ccbd5f3ff9e7898dbd1538'
with ZipFile(p) as z:
 assert z.testzip() is None
 env,=[d for d in map(z.read,z.namelist()) if len(d)==131072 and hashlib.sha256(d).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e']
 for line in env[5:65536].split(b'\0'):
  if line.startswith((b'e850_initrd=',b'e850_dtb=',b'e850_fdt=',b'bootcmd=',b'e850_kernel=')):print(line.decode())
p=p.parent/'e850-vga-recovery-l31pi7fk/session.log'
print('RECOVERY',p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
PY
```

### WSL 비공개 디렉터리에 후보 두 파일만 보존

WSL Ubuntu · SHA256 `050936583580572fffa9f80c47f980a92e9500832fd22afa3261560219eb6394`

```bash
set -eu
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,os,tempfile,json,gzip,zlib
os.umask(0o077)
src=P('/tmp/e850-ov-boot-fit-kbzl77ww')
base=P.home()/'.local/share/e850-evidence'
assert base.resolve()==base and src.resolve()==src
assert src.stat().st_uid==base.stat().st_uid==os.getuid() and src.stat().st_mode&0o777==0o700
expected={'ov5647.dtb':(161412,'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',0xa9438ca7),'trial-initramfs.cpio.gz':(2764600,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356',0xf004e89e)}
assert {p.name for p in src.iterdir()}==set(expected)
def outputs(p):
 assert not p.is_symlink() and p.is_file()
 b=p.read_bytes()
 return len(b),hashlib.sha256(b).hexdigest(),zlib.crc32(b)
for n,contract in expected.items():assert outputs(src/n)==contract
folder=P(tempfile.mkdtemp(dir=base,prefix='e850-inactive-ov-boot-'))
for n in expected:
 with (folder/n).open('xb') as v:
  v.write((src/n).read_bytes());v.flush();os.fsync(v.fileno())
 assert outputs(folder/n)==expected[n]
fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY)
try:os.fsync(fd)
finally:os.close(fd)
print('WSL_ONLY',folder.name)
PY
```

### 현재 영구 부팅 파일과 임시 서비스 바인드 확인

WSL Ubuntu · SHA256 `da9b3795e4f9da743243b86083f966f4ed81b71f5221ccf02f37921064cf57bd`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=STORAGE:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FAULT:$(dmesg|grep -Eic 'I/O error|EXT4-fs error|mmc.*timeout|Kernel panic|\\bBUG:|Oops:|Unable to handle|soft lockup|Out of memory');echo OBS=STATUS:$(systemctl is-system-running);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","for f in /boot/e850-r3-tmu-trial/{ov5647.dtb,trial-initramfs.cpio.gz} /opt/e850-ov-4796ad7d/{ov5647.dtb,initramfs.cpio.gz};do test -f \"$f\" && test ! -L \"$f\" || exit 51;echo OBS=FILE:$f:$(stat -c %s \"$f\"):$(sha256sum \"$f\"|cut -c1-64);done","for f in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py; do echo OBS=LIVE:$(findmnt -M \"$f\" -nro FSROOT);done;for u in e850-platform e850-wifi e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850;do echo OBS=UNIT:$u:$(systemctl is-enabled $u):$(systemctl is-active $u);done","echo OBS=ROOT:$(findmnt -nro SOURCE,FSTYPE /|tr \" \" .);echo OBS=CAM:$(cat /sys/class/devfreq/17000040.devfreq_cam/cur_freq);echo OBS=CPU:$(cat /sys/devices/system/cpu/online);echo OBS=MODE:$(cat /sys/class/thermal/thermal_zone*/mode|xargs|tr \" \" .);echo OBS=FRESH:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FREE:$(df -Pk /boot |awk 'END{print $4}');echo OBS=JOURNALS:$(journalctl --list-boots --no-pager|wc -l)"]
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

### 부팅 후보 설치 전 파일시스템 여유와 이전 부팅 journal 확인

WSL Ubuntu · SHA256 `277da60a13d058658d45079a9fd357ee77a07e6eb1db986ace29a5f77d67c30f`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=DISK:$(df -Pk /boot|tail -1|awk '{print $2\".\"$3\".\"$4}');echo OBS=BLOCK:$(cat /sys/class/block/mmcblk0p24/size);echo OBS=JOURNAL:$(journalctl --disk-usage|tr -cd \"0-9.MGKT\");echo OBS=FREE_I:$(df -Pi /boot |awk 'END{print $4}');for f in /var/cache/apt/archives /var/cache/apt /var/lib/apt/lists /var/log /opt /boot /tmp;do if test -d \"$f\";then echo OBS=PATH:$f:$(du -skx \"$f\"|cut -f1);fi;done","for f in /opt/e850* /boot/e850*;do if test -d \"$f\";then n=$(du -skx \"$f\"|cut -f1);if test \"$n\" -gt 4000;then echo OBS=SIZE:$(basename \"$f\"):$n;fi;fi;done;echo OBS=CACHE:$(find /var/cache/apt/archives -maxdepth 1 -name \"*.deb\" -type f -printf \"%s\\n\"|awk '{a+=$1}END{print NR\".\"a}')","echo OBS=PREV:$(journalctl -b -1 --no-pager -n1 -o short-monotonic|sed -nE 's/^\\[ *([0-9.]+)\\].*/\\1/p');echo OBS=JOB:$(journalctl -b -1 --no-pager -u e850-isp-find-9e29bdec21cd -o cat|wc -l);echo OBS=NOSPACE:$(journalctl -b -1 --no-pager -g 'No space left on device|ENOSPC|Out of memory|EXT4-fs error|I/O error' -o cat|wc -l);echo OBS=DONE:$(cat /sys/fs/ext4/mmcblk0p24/errors_count)"]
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

### 패키지 캐시와 보존할 설치 데이터 구분

WSL Ubuntu · SHA256 `d060882b19a8bc15a17cb73dffedf74cbb72a7d9ce27255b7bb51945abbf305b`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","for p in /var/cache/apt /var/lib/apt/lists;do echo OBS=LOC:$p;find \"$p\" -maxdepth 1 -type f -size +64k -printf '%s:%u:%m:%f\\n'|sed -E 's/(_[^: ]*)?_dists_/_dists_/;s/(:[0-9]{3}:)[^:]+_dists_/\\1dists_/;s/^/OBS=/'|head -18;done;for p in /var/cache/* /var/lib/systemd/coredump /var/backups;do if test -d \"$p\";then echo OBS=VAR:$(basename \"$p\"):$(du -skx \"$p\"|cut -f1);fi;done","echo OBS=BOOTN:$(journalctl -b -1 --no-pager -n 1 -o short-monotonic|cut -c1-15|tr -cd '0-9.');echo OBS=MEM:$(awk '/^(MemAvailable|Dirty|Writeback|SwapFree):/{print $2}' /proc/meminfo|xargs|tr \" \" .);echo OBS=FREE:$(df -Pk /run /dev/shm|awk 'NR>1{print $4}'|xargs|tr \" \" .);for f in /var/lib/apt/lists/lock /var/lib/dpkg/lock /var/lib/dpkg/lock-frontend;do test -f \"$f\"||continue; if command -v fuser >/dev/null && fuser -s \"$f\";then echo OBS=locked;fi;done;echo OBS=SYS:$(systemctl is-system-running)"]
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

### 기존 rootfs와 서명 목록의 SHA256 비교

WSL Ubuntu · SHA256 `6db917602b3d41f679b076de73ff44efc46792ca16cf52ea7750ad904dd0e87c`

```bash
set -eu
python3 -I - <<'PY'
from pathlib import Path as P
import tempfile,subprocess as s,hashlib,os,lzma
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-apt-index-',dir='/tmp'))
print(d)
src=P.home()/'soc-project/linux510-out-base/debian12-rootfs-lh5OH0/rootfs.ext4'
s.run(['debugfs','-R','rdump /var/lib/apt/lists '+str(d),src],check=True)
for p in sorted((d/'lists').glob('deb*')):
 print(p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
data=next((d/'lists').glob('*_Packages')).read_bytes()
orig=P('/tmp/e850-deb-vJzPiV/Packages.xz')
if orig.exists():print('match original',lzma.decompress(orig.read_bytes())==data,orig.stat().st_size,hashlib.sha256(orig.read_bytes()).hexdigest())
print('host',s.check_output(['apt-cache','--version'],text=True).splitlines()[0])
PY
```

### WSL에서 원본과 압축 목록 및 빈 목록 비교

WSL Ubuntu · SHA256 `41423c5ff20ebeb294c1d01d2c5ab92911a58b9e9169d176935095a153d7163d`

```bash
set -eu
python3 -I - <<'PY'
from pathlib import Path as P
import tempfile,subprocess as s,hashlib,os,shutil,lzma
os.umask(0o077)
r=P('/tmp/e850-apt-index-g5dt3wco/lists')
x=P('/tmp/e850-deb-vJzPiV/Packages.xz')
ref=next(r.glob('*_Packages'))
assert hashlib.sha256(x.read_bytes()).hexdigest()=='2ddb1737692e8c45c53e8d57c0ce4cd21c78c5703b830c3226b1423566a06c00'
assert hashlib.sha256(ref.read_bytes()).hexdigest()=='c7c883a61f348283050d3a754e7c8119117c4019bf65da804c78fdae315866f1'
assert ref.read_bytes()==lzma.decompress(x.read_bytes())
assert b'c7c883a61f348283050d3a754e7c8119117c4019bf65da804c78fdae315866f1' in next(r.glob('*_InRelease')).read_bytes()
with tempfile.TemporaryDirectory() as td:
 d=P(td)
 (d/'sources.list').write_text('deb [arch=arm64] https://deb.debian.org/debian bookworm main\n')
 (d/'status').touch()
 lists=d/'lists'
 lists.mkdir()
 for p in r.glob('deb*'):
  if p!=ref:shutil.copyfile(p,lists/p.name)
 def run():
  c=['apt-cache']
  for kv in ['APT::Architecture=arm64','APT::Architectures::=arm64','Dir::Etc::sourcelist='+str(d/'sources.list'),'Dir::Etc::sourceparts=-','Dir::State::lists='+str(lists),'Dir::State::status='+str(d/'status'),'Dir::Cache::pkgcache=','Dir::Cache::srcpkgcache=']:
   c.extend(['-o',kv])
  data=s.run(c+['dumpavail'],check=True,capture_output=True)
  assert not data.stderr, data.stderr[:180]
  return data.stdout
 assert not run()
 shutil.copyfile(ref,lists/ref.name)
 before=run()
 assert before.count(b'Package: ')>50000
 (lists/ref.name).unlink()
 shutil.copyfile(x,lists/(ref.name+'.xz'))
 assert before==run()
 print('APT_HOST_OK',len(before),before.count(b'\nPackage: ')+1,hashlib.sha256(before).hexdigest())
PY
```

### 보드 RAM에서 동일 목록과 기존 목록의 APT 해석 대조

WSL Ubuntu · SHA256 `6eb491ced6f135256624b2a01a9b85b901a23f707760a3b368a23467ce26514b`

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
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=65)
 if r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-retrieve-err-',delete=False) as f:
   f.write(r.stderr);print(P(f.name).name)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
import re
new='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
pkg=P('/tmp/e850-deb-vJzPiV/Packages.xz')
blob=pkg.read_bytes()
expected='2ddb1737692e8c45c53e8d57c0ce4cd21c78c5703b830c3226b1423566a06c00'
assert len(blob)==8689464 and hashlib.sha256(blob).hexdigest()==expected
q=r'''set -eu
test "$(id -u)" = 1000
test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = BOOT
test "$(systemctl is-system-running)" = running
test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0
test "$(findmnt -nro FSTYPE /dev/shm)" = tmpfs
test "$(df -Pk /dev/shm|awk 'END{print $4}')" -gt 150000
set -- /sys/class/thermal/thermal_zone[0-9]*
test "$#" -eq 3
for z;do test "$(cat "$z/mode")" = enabled;v=$(cat "$z/temp");test "$v" -ge 5000 && test "$v" -lt 76000 && test "$v" -ne 10000 || exit 9;done
echo CHECK
cd /var/lib/apt/lists
f=deb.debian.org_debian_dists_bookworm_main_binary-arm64_Packages
test ! -e "$f.xz"
test -f "$f"
test "$(sha256sum "$f"|cut -c1-64)" = c7c883a61f348283050d3a754e7c8119117c4019bf65da804c78fdae315866f1
test -x /usr/lib/apt/apt-helper
test "$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)" = suspended
umask 077
d=$(mktemp -d /dev/shm/e850-index-XXXXXXXX)
echo "$d"
cat >"$d/$f.xz"
test "$(sha256sum "$d/$f.xz"|cut -c1-64)" = EXPECTED
/usr/lib/apt/apt-helper cat-file "$d/$f.xz"|cmp "$f" -
for i in *_InRelease *_Release *_Release.gpg;do test -f "$i";cp "$i" "$d/$i";done
for dir in /var/lib/apt/lists "$d";do
 apt-cache -o Dir::Cache::pkgcache= -o Dir::Cache::srcpkgcache= -o Dir::State::lists="$dir" dumpavail |sha256sum|cut -c1-64
done
apt-cache --version|head -1
'''.replace('BOOT',new).replace('EXPECTED',expected)
s.run(['sh','-n','-c',q],check=True)
res=ssh(q,blob)
lines=res.decode().splitlines()
assert lines[0]=='CHECK' and re.fullmatch('/dev/shm/e850-index-[A-Za-z0-9]{8}',lines[1])
print(lines[1],lines[2:4],lines[4][:32])
assert len(lines)==5 and lines[2]==lines[3] and lines[2]!=hashlib.sha256(b'').hexdigest()
PY
```

### WSL 임시 디렉터리 교체·복구 대역

WSL Ubuntu · SHA256 `ac060c07ff583f7ce3fcc9e9d5baddbfb3379d9c22cc8ab15acfb8be63c66a63`

```bash
python3 -I - <<'PY'
from pathlib import Path
import subprocess as sp,os,tempfile,shutil,hashlib,lzma,types
from unittest.mock import patch
code=r'''from pathlib import Path as P
import os,sys,stat,subprocess as s,hashlib,fcntl,shutil,lzma,tempfile,time
os.umask(0o077)
def digest(b):return hashlib.sha256(b).hexdigest()
def need(b,msg):
 if not b:raise RuntimeError(msg)
def file(p,n):
 st=p.lstat()
 need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022 and st.st_nlink==1 and st.st_size==n and p.resolve()==p,'file '+p.name)
 return st
def ready():
 need(os.getuid()==0 and P('/proc/1/comm').read_text().strip()=='systemd','init')
 need(digest(P('/proc/sys/kernel/random/boot_id').read_bytes().strip())=='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a','boot')
 need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0','storage')
 zones=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))
 need(len(zones)==3 and P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0','TMU')
 for z in zones:
  v=int((z/'temp').read_text())
  need((z/'mode').read_text().strip()=='enabled' and 5000<=v<76000 and v!=10000,'temperature')
 need(P('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status').read_text().strip()=='suspended','camera')
 need(s.check_output(['systemctl','is-system-running'],timeout=4).strip()==b'running','system')
def syncdir(path):
 fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
def create(p,b,mode):
 with p.open('xb') as v:
  v.write(b);v.flush();os.fchmod(v.fileno(),mode);os.fsync(v.fileno())
 need(digest(p.read_bytes())==digest(b),'copy')
def run():
 ready()
 root=P('/var/lib/apt/lists')
 filename='deb.debian.org_debian_dists_bookworm_main_binary-arm64_Packages'
 plain=root/filename
 xz=root/(filename+'.xz')
 source=P('/dev/shm/e850-index-kzpcDhbn')/xz.name
 caches=[(P('/var/cache/apt')/n,k) for n,k in [('srcpkgcache.bin',35628097),('pkgcache.bin',35648882)]]
 cfg=P('/etc/apt/apt.conf.d/99e850-ram-cache')
 policy=b'Dir::Cache::pkgcache "";\nDir::Cache::srcpkgcache "";\n'
 for p in [root,caches[0][0].parent,cfg.parent]:
  st=p.stat()
  need(p.resolve()==p and st.st_uid==0 and not st.st_mode&0o022 and st.st_dev==P('/').stat().st_dev,'parent')
 for p in [xz,cfg]:need(not os.path.lexists(p),'exists')
 locks=[]
 for lock in [root/'lock',P('/var/lib/dpkg/lock-frontend'),P('/var/lib/dpkg/lock'),P('/var/cache/apt/archives/lock')]:
  if not os.path.lexists(lock):
   need(lock.parent.resolve()==lock.parent and lock.parent.stat().st_uid==0 and not lock.parent.stat().st_mode&0o022,'lock folder')
   fd=os.open(lock,os.O_RDWR|os.O_NOFOLLOW|os.O_CREAT|os.O_EXCL,0o640)
  else:
   fd=os.open(lock,os.O_RDWR|os.O_NOFOLLOW)
  locks.append(fd)
  fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 need(shutil.disk_usage('/run').free>230*1024**2 and shutil.disk_usage(root).free>140*1024**2,'space')
 for p,n in caches:file(p,n)
 file(plain,49434864)
 original='c7c883a61f348283050d3a754e7c8119117c4019bf65da804c78fdae315866f1'
 need(digest(plain.read_bytes())==original,'index')
 fd=os.open(source,os.O_NOFOLLOW|os.O_RDONLY|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(f.fileno())
  need(st.st_uid==1000 and stat.S_ISREG(st.st_mode) and st.st_size==8689464,'input')
  data=f.read(8689465)
 need(digest(data)=='2ddb1737692e8c45c53e8d57c0ce4cd21c78c5703b830c3226b1423566a06c00' and digest(lzma.decompress(data))==original,'compressed')
 backup=P(tempfile.mkdtemp(dir='/run',prefix='e850-apt-saved-'))
 print('SAVED',backup.name,flush=True)
 for p,n in caches:
  ready()
  create(backup/p.name,p.read_bytes(),0o600)
  print('CACHE',p.name,digest((backup/p.name).read_bytes()),flush=True)
 tmp=P(tempfile.mkdtemp(dir='/var/lib/apt',prefix='.e850-index-'))
 ready()
 create(tmp/xz.name,data,0o644)
 create(tmp/cfg.name,policy,0o644)
 old=tmp/plain.name
 try:
  os.link(tmp/xz.name,xz);syncdir(root)
  os.link(tmp/cfg.name,cfg);syncdir(cfg.parent)
  os.rename(plain,old);syncdir(tmp);syncdir(root)
  r=s.run(['apt-config','dump'],capture_output=True,timeout=8,check=True)
  need(not r.stderr and all(l in r.stdout.splitlines() for l in policy.splitlines()),'policy')
  r=s.run(['apt-cache','dumpavail'],capture_output=True,timeout=40,check=True)
  need(not r.stderr and digest(r.stdout)=='dabc6c20cc2352f63e504702cb063a8bd526deed51f4ecb966f405999ad400e5','apt result')
  ready()
  for p,n in caches:
   file(p,n)
   need(digest(p.read_bytes())==digest((backup/p.name).read_bytes()),'cache changed')
  need(digest(lzma.decompress(xz.read_bytes()))==digest(old.read_bytes())==original,'index verify')
 except BaseException:
  if old.exists() and not os.path.lexists(plain):os.rename(old,plain)
  for p in (xz,cfg):
   if p.exists() and p.samefile(tmp/p.name):p.unlink()
  syncdir(root);syncdir(cfg.parent)
  raise
 print('APT_MATCH',len(r.stdout),flush=True)
 for p,n in caches:
  p.unlink()
 syncdir(caches[0][0].parent)
 old.unlink()
 for p in (xz,cfg):(tmp/p.name).unlink()
 tmp.rmdir()
 syncdir(root.parent)
 ready()
 print('INDEX_READY',shutil.disk_usage(root).free,flush=True)
if __name__=='__main__':run()'''
u=os.getuid()
assert u!=0
local=code.replace('st.st_uid==0','st.st_uid==os.getuid()').replace('st.st_uid==1000','st.st_uid==os.getuid()').replace('stat().st_uid==0','stat().st_uid==os.getuid()').replace('dir=\'/run\'','dir=P(\'/run\')').replace('dir=\'/var/lib/apt\'','dir=P(\'/var/lib/apt\')')
local=local.replace("35628097","27").replace("35648882","29")
expected=hashlib.sha256(b'match').hexdigest()
local=local.replace('dabc6c20cc2352f63e504702cb063a8bd526deed51f4ecb966f405999ad400e5',expected)
for mode in ('good','mismatch','damaged','existing','unsafe'):
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  def P(v):
   v=Path(v)
   return v if v.is_relative_to(d) else d/str(v).lstrip('/')
  g={'__name__':'mock'}
  exec(local,g)
  g['P']=P
  def guard():
   if mode=='unsafe':raise RuntimeError('temperature')
  g['ready']=guard
  for sub in ('/etc/apt/apt.conf.d','/var/lib/apt/lists','/dev/shm/e850-index-kzpcDhbn','/var/cache/apt/archives','/var/lib/dpkg','/run'):P(sub).mkdir(parents=True)
  raw=next(Path('/tmp/e850-apt-index-g5dt3wco/lists').glob('*_Packages'))
  dest=P('/var/lib/apt/lists')/raw.name
  xz=dest.with_name(dest.name+'.xz')
  cfg=P('/etc/apt/apt.conf.d/99e850-ram-cache')
  cache=P('/var/cache/apt/pkgcache.bin')
  cache.write_bytes(bytes(29));cache.with_name('srcpkgcache.bin').write_bytes(bytes(27))
  shutil.copyfile(raw,dest)
  stage=P('/dev/shm/e850-index-kzpcDhbn')/xz.name
  shutil.copyfile('/tmp/e850-deb-vJzPiV/Packages.xz',stage)
  if mode=='damaged':stage.write_bytes(b'')
  if mode=='existing':cfg.write_bytes(b'other')
  def fake(cmd,**kw):
   return sp.CompletedProcess(cmd,0,cfg.read_bytes() if cmd[0]=='apt-config' else (b'match' if mode=='good' else b'fail'),b'')
  with patch.object(sp,'run',fake):
   try:g['run']()
   except RuntimeError as e:print(mode,e);assert mode!='good'
   else:assert mode=='good'
  if mode=='good':
   assert not dest.exists() and xz.exists() and lzma.decompress(xz.read_bytes())==raw.read_bytes() and not cache.exists() and cfg.exists()
  else:
   assert dest.read_bytes()==raw.read_bytes() and not xz.exists() and cache.read_bytes()==bytes(29)
   assert not cfg.exists() or mode=='existing' and cfg.read_bytes()==b'other'
print('WSL mock 5 OK')
PY
```

### 압축 목록과 디스크 캐시 설정의 보드 적용 경로

WSL Ubuntu · SHA256 `4e05e44517b90f46465b0bddeba750f4aa7a279660c5ccc802f981e769b715f0`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import base64,gzip
code=r'''from pathlib import Path as P
import os,sys,stat,subprocess as s,hashlib,fcntl,shutil,lzma,tempfile,time
os.umask(0o077)
def digest(b):return hashlib.sha256(b).hexdigest()
def need(b,msg):
 if not b:raise RuntimeError(msg)
def file(p,n):
 st=p.lstat()
 need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022 and st.st_nlink==1 and st.st_size==n and p.resolve()==p,'file '+p.name)
 return st
def ready():
 need(os.getuid()==0 and P('/proc/1/comm').read_text().strip()=='systemd','init')
 need(digest(P('/proc/sys/kernel/random/boot_id').read_bytes().strip())=='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a','boot')
 need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0','storage')
 zones=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))
 need(len(zones)==3 and P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0','TMU')
 for z in zones:
  v=int((z/'temp').read_text())
  need((z/'mode').read_text().strip()=='enabled' and 5000<=v<76000 and v!=10000,'temperature')
 need(P('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status').read_text().strip()=='suspended','camera')
 need(s.check_output(['systemctl','is-system-running'],timeout=4).strip()==b'running','system')
def syncdir(path):
 fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
def create(p,b,mode):
 with p.open('xb') as v:
  v.write(b);v.flush();os.fchmod(v.fileno(),mode);os.fsync(v.fileno())
 need(digest(p.read_bytes())==digest(b),'copy')
def run():
 ready()
 root=P('/var/lib/apt/lists')
 filename='deb.debian.org_debian_dists_bookworm_main_binary-arm64_Packages'
 plain=root/filename
 xz=root/(filename+'.xz')
 source=P('/dev/shm/e850-index-kzpcDhbn')/xz.name
 caches=[(P('/var/cache/apt')/n,k) for n,k in [('srcpkgcache.bin',35628097),('pkgcache.bin',35648882)]]
 cfg=P('/etc/apt/apt.conf.d/99e850-ram-cache')
 policy=b'Dir::Cache::pkgcache "";\nDir::Cache::srcpkgcache "";\n'
 for p in [root,caches[0][0].parent,cfg.parent]:
  st=p.stat()
  need(p.resolve()==p and st.st_uid==0 and not st.st_mode&0o022 and st.st_dev==P('/').stat().st_dev,'parent')
 for p in [xz,cfg]:need(not os.path.lexists(p),'exists')
 locks=[]
 for lock in [root/'lock',P('/var/lib/dpkg/lock-frontend'),P('/var/lib/dpkg/lock'),P('/var/cache/apt/archives/lock')]:
  if not os.path.lexists(lock):
   need(lock.parent.resolve()==lock.parent and lock.parent.stat().st_uid==0 and not lock.parent.stat().st_mode&0o022,'lock folder')
   fd=os.open(lock,os.O_RDWR|os.O_NOFOLLOW|os.O_CREAT|os.O_EXCL,0o640)
  else:
   fd=os.open(lock,os.O_RDWR|os.O_NOFOLLOW)
  locks.append(fd)
  fcntl.lockf(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 need(shutil.disk_usage('/run').free>230*1024**2 and shutil.disk_usage(root).free>140*1024**2,'space')
 for p,n in caches:file(p,n)
 file(plain,49434864)
 original='c7c883a61f348283050d3a754e7c8119117c4019bf65da804c78fdae315866f1'
 need(digest(plain.read_bytes())==original,'index')
 fd=os.open(source,os.O_NOFOLLOW|os.O_RDONLY|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(f.fileno())
  need(st.st_uid==1000 and stat.S_ISREG(st.st_mode) and st.st_size==8689464,'input')
  data=f.read(8689465)
 need(digest(data)=='2ddb1737692e8c45c53e8d57c0ce4cd21c78c5703b830c3226b1423566a06c00' and digest(lzma.decompress(data))==original,'compressed')
 backup=P(tempfile.mkdtemp(dir='/run',prefix='e850-apt-saved-'))
 print('SAVED',backup.name,flush=True)
 for p,n in caches:
  ready()
  create(backup/p.name,p.read_bytes(),0o600)
  print('CACHE',p.name,digest((backup/p.name).read_bytes()),flush=True)
 tmp=P(tempfile.mkdtemp(dir='/var/lib/apt',prefix='.e850-index-'))
 ready()
 create(tmp/xz.name,data,0o644)
 create(tmp/cfg.name,policy,0o644)
 old=tmp/plain.name
 try:
  os.link(tmp/xz.name,xz);syncdir(root)
  os.link(tmp/cfg.name,cfg);syncdir(cfg.parent)
  os.rename(plain,old);syncdir(tmp);syncdir(root)
  r=s.run(['apt-config','dump'],capture_output=True,timeout=8,check=True)
  need(not r.stderr and all(l in r.stdout.splitlines() for l in policy.splitlines()),'policy')
  r=s.run(['apt-cache','dumpavail'],capture_output=True,timeout=40,check=True)
  need(not r.stderr and digest(r.stdout)=='dabc6c20cc2352f63e504702cb063a8bd526deed51f4ecb966f405999ad400e5','apt result')
  ready()
  for p,n in caches:
   file(p,n)
   need(digest(p.read_bytes())==digest((backup/p.name).read_bytes()),'cache changed')
  need(digest(lzma.decompress(xz.read_bytes()))==digest(old.read_bytes())==original,'index verify')
 except BaseException:
  if old.exists() and not os.path.lexists(plain):os.rename(old,plain)
  for p in (xz,cfg):
   if p.exists() and p.samefile(tmp/p.name):p.unlink()
  syncdir(root);syncdir(cfg.parent)
  raise
 print('APT_MATCH',len(r.stdout),flush=True)
 for p,n in caches:
  p.unlink()
 syncdir(caches[0][0].parent)
 old.unlink()
 for p in (xz,cfg):(tmp/p.name).unlink()
 tmp.rmdir()
 syncdir(root.parent)
 ready()
 print('INDEX_READY',shutil.disk_usage(root).free,flush=True)
if __name__=='__main__':run()'''
compile(code,'index','exec')
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
stage='/run/e850-apt-'+token
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --unit=e850-apt-{token} --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply')
print('INDEX_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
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

### 적용 후 파일시스템·커널·APT 결과 대조

WSL Ubuntu · SHA256 `f7d73f19d23ccb889f4cc2c0b6e57cb3fe4b5b563763e6279928071257e5b9b7`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-apt-181f5a345930; echo OBS=UNIT:$(systemctl show e850-apt-181f5a345930 -p Result --value);test -f \"$d/log\";grep -E '^(SAVED|CACHE|INDEX_READY|APT_MATCH|RuntimeError:|FileNotFoundError:|PermissionError:|CalledProcessError:|BlockingIOError:|OSError:|ImportError:|ModuleNotFoundError:|ValueError:)' \"$d/log\"|cut -c1-121|tr -c 'a-zA-Z0-9_.,:/+\\n' _|sed 's/^/OBS=RUN:/'","echo OBS=FREE:$(df -Pk /boot|awk 'END{print $4}');echo OBS=SYS:$(systemctl is-system-running||true);echo OBS=STATUS:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=KERNEL:$(dmesg|grep -Eic 'I/O error|EXT4-fs error|mmc.*timeout|Kernel panic|\\bBUG:|Oops:|Unable to handle|soft lockup|Out of memory');echo OBS=AGE:$(cut -d. -f1 /proc/uptime);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)"]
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

### 압축 크기가 맞는 후보를 SSH로 보드 RAM에만 전송

WSL Ubuntu · SHA256 `95a237666973bf4884d39d67299c37212f265d450ae2c9fc8f5ab39cbc7d3c6d`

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
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=65)
 if r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-retrieve-err-',delete=False) as f:
   f.write(r.stderr);print(P(f.name).name)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
import re
new='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
d=P.home()/'.local/share/e850-evidence/e850-inactive-ov-boot-d0pw7qqo'
inputs=[('ov5647.dtb',161412,'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af'),('trial-initramfs.cpio.gz',2764600,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')]
assert {p.name for p in d.iterdir()}=={p[0] for p in inputs}
blob=b''
for name,n,h in inputs:
 f=d/name
 assert f.resolve()==f and f.stat().st_uid==os.getuid() and f.stat().st_size==n
 b=f.read_bytes()
 assert hashlib.sha256(b).hexdigest()==h
 blob+=b
h=hashlib.sha256(blob).hexdigest()
print('BLOB',len(blob),h)
q=r'''set -eu
test "$(id -u)" = 1000
test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = BOOT
test "$(systemctl is-system-running)" = running
test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0
test "$(findmnt -nro FSTYPE /dev/shm)" = tmpfs
test "$(df -Pk /dev/shm|awk 'END{print $4}')" -gt 150000
test "$(df -Pk /boot|awk 'END{print $4}')" -gt 266240
set -- /sys/class/thermal/thermal_zone[0-9]*
test "$#" -eq 3
for z;do test "$(cat "$z/mode")" = enabled;v=$(cat "$z/temp");test "$v" -ge 5000 && test "$v" -lt 76000 && test "$v" -ne 10000 || exit 9;done
test "$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)" = suspended
umask 077
set -C
f=/dev/shm/e850-ov-pair-30f86673
test ! -e "$f" && test ! -L "$f" || exit 12
cat >"$f"
test "$(sha256sum "$f"|cut -c1-64)" = EXPECTED
echo RAM_PAIR_READY'''.replace('BOOT',new).replace('EXPECTED',h)
s.run(['sh','-n','-c',q],check=True)
if sys.argv[-1]=='read':assert ssh(q,blob)==b'RAM_PAIR_READY\n';print('RAM_PAIR_READY')
PY
```

### 기존 pair_write와 pair_inventory의 비활성 디렉터리 대역

WSL Ubuntu · SHA256 `56ef3f4d1160fb5417246ce4afc0d1a00c0f49e8894bea471e5fac4ed20d3da7`

```bash
python3 -I - <<'PY'
from pathlib import Path
import json,hashlib,runpy,tempfile,os,types,zipfile,shutil
from unittest.mock import patch
import base64,gzip
source=Path('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(source.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
pair=runpy.run_path(str(source))['PAIR_STAGE']
inv=pair[pair.index('def pair_inventory'):pair.index('    for n,h in hashes.items():')]
inv+=pair[pair.index('    for n,h in hashes.items():'):pair.index(",'peer identity '+n)")+len(",'peer identity '+n)")]
writer=pair[pair.index('def pair_write(mon):'):]
def change(a,b):
 global writer
 assert writer.count(a)==1,a
 writer=writer.replace(a,b)
change("old,d,cam=map(P,(ACTIVE,PEER,CAM))","old,d=map(P,(ACTIVE,PEER))")
change('for p in (old.parent,cam.parent):','for p in (old.parent,):')
change('not any(os.path.lexists(p) for p in (d,cam))','not os.path.lexists(d)')
change('for folder,items,mode in ((d,DEST,0o755),(cam,CAMHASH,0o700)):','for folder,items,mode in ((d,DEST,0o755),):')
assert writer.count('pair_inventory(old,ORIG,0o755,dev)')==2
writer=writer.replace('pair_inventory(old,ORIG,0o755,dev)','original()')
change('mon.drain()','mon.drain(False)')
change("free>256*1024*1024","free>260*1024*1024")
change("    print('PAIR_INACTIVE_VERIFIED',flush=True)","    print('PAIR_INACTIVE_VERIFIED',mon.last,mon.peak,shutil.disk_usage(d).free,flush=True)")
code=r'''from pathlib import Path as P
import runpy,hashlib,os,sys,stat,subprocess,shutil
def need(b,msg):
 if not b:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
ACTIVE='/boot/e850-r3-tmu-trial'
PEER='/boot/e850-ov-ready-30f86673'
TMP='/dev/shm/e850-ov-pair-30f86673'
BLOB_ID=[2926012,'b64c957258d401faa117d20f7d8e70b0aa8adb613f24a8579a418562cfe8b5e1']
CAMHASH={}
PARTS={'ov5647.dtb':(161412,'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af'),'trial-initramfs.cpio.gz':(2764600,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')}
DEST={n:v[1] for n,v in PARTS.items()}
ORIG={'ov5647.dtb':'ca0efc62d1850f6a51edc82bdaa49778d5615fc28c793c778acf0fe0794d6feb','trial-initramfs.cpio.gz':'f58a2acdd16b3ae77880ceb083e8f8eba4bcdd84f11427d087ce6824bb25a855'}
def original():
 for k,h in ORIG.items():
  p=P(ACTIVE)/k
  need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and p.stat().st_nlink==1 and p.stat().st_size==PARTS[k][0] and sha(p.read_bytes())==h,'original')
def pair_guard(mon):
 need(sha(P('/proc/sys/kernel/random/boot_id').read_bytes().strip())=='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a','boot')
 need(not any(row.split()[4].startswith('/boot') for row in P('/proc/self/mountinfo').read_text().splitlines()),'nested')
 need(P('/sys/block/mmcblk0boot1/force_ro').read_text().strip()=='1','env protected')
 need(shutil.disk_usage('/boot').free>256*1024**2,'reserve')
 need(subprocess.check_output(['systemctl','is-system-running'],timeout=4).strip()==b'running','system')
 need(P('/sys/class/net/wlan0/carrier').read_text().strip()=='1' and P('/sys/class/udc/13600000.dwc3/state').read_text().strip()=='configured','links')
 ops['idle']()
 mon.drain(False)
'''+'\n'+inv+'\n'+writer+"""
if __name__=='__main__':
 cam=P('/opt/e850-camera/e850-camera.py')
 need(cam.resolve(strict=True)==cam and cam.stat().st_uid==0 and not cam.stat().st_mode&0o022,'camera source')
 data=cam.read_bytes()
 need(sha(data)=='c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae','release')
 ops={'__name__':'profile'}
 exec(compile(data,str(cam),'exec'),ops)
 ops['idle']()
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 try:
  os.lseek(fd,0,0)
  mon=ops['Monitor'](fd)
  mon.attach()
  print('LOG_OK',mon.last,flush=True)
  pair_write(mon)
 finally:os.close(fd)
"""
assert not any(x in code for x in ['renameat2','saveenv','systemctl reboot','rmdir','unlink(','insmod ','setenv '])
assert code.count('pair_inventory(folder,items,mode,dev)')==1 and code.count("folder.mkdir(")==1

d=Path.home()/'.local/share/e850-evidence'
assert hashlib.sha256(code.encode()).hexdigest()=='e76049e3ff87dc47b36c09141b831cc874c92049bc234993650a058cc95bdd6d'
cam=runpy.run_path('tools/desktop/e850-camera.py')
assert hashlib.sha256(Path('tools/desktop/e850-camera.py').read_bytes()).hexdigest()=='c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae'
for case in ['ok','input','orig','short','exists','busy','reserve']:
 with tempfile.TemporaryDirectory() as t:
  root=Path(t)
  active=root/'active';active.mkdir()
  ready=root/'ready'
  src=root/'blob'
  with zipfile.ZipFile(d/'e850-pre-recovery-ai2ce9e8.zip') as z:
   for n in ['ov5647.dtb','trial-initramfs.cpio.gz']:
    (active/n).write_bytes(z.read('boot/e850-r3-tmu-trial/'+n))
  if case=='orig':(active/'ov5647.dtb').write_bytes(b'changed')
  if case=='exists':ready.mkdir()
  blob=b''.join((d/'e850-inactive-ov-boot-d0pw7qqo'/n).read_bytes() for n in ('ov5647.dtb','trial-initramfs.cpio.gz'))
  if case=='input':blob=b'!'+blob[1:]
  if case=='short':blob=blob[:-1]
  src.write_bytes(blob);src.chmod(0o600)
  g={'__name__':'mock'}
  test=code.replace("tmp.parent==P('/dev/shm')","tmp.parent==P(TMP).parent").replace("any(x[1:3]==['/dev/shm','tmpfs'] for x in map(str.split,open('/proc/mounts')))","True").replace('P(\'/\').stat().st_dev','P(ACTIVE).stat().st_dev').replace('st_uid==0','st_uid==os.getuid()').replace('s.st_uid>=1000','s.st_uid==os.getuid()').replace('==(0,0,','==(os.getuid(),os.getgid(),')
  exec(test,g)
  def guard(m):
   if case=='busy':raise RuntimeError('busy')
  g.update(ACTIVE=str(active),PEER=str(ready),TMP=str(src),pair_guard=guard)
  m=types.SimpleNamespace(drain=lambda *a:None,last=2,peak=40000)
  with patch.object(shutil,'disk_usage',lambda path:types.SimpleNamespace(free=(259 if case=='reserve' else 300)*1024**2)):
   try:g['pair_write'](m)
   except RuntimeError as e:print(case,e);assert case!='ok' and (not ready.exists() or case=='exists')
   else:assert case=='ok'
print('7 mock cases OK')
PY
```

### 현재 부팅 파일을 읽기만 하는 비활성 후보 배치

WSL Ubuntu · SHA256 `bd71fa4f52cd34eef5080431728ed9526195e3ff14ad16d4938b914377a09dbe`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import base64,gzip
source=Path('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(source.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
pair=runpy.run_path(str(source))['PAIR_STAGE']
inv=pair[pair.index('def pair_inventory'):pair.index('    for n,h in hashes.items():')]
inv+=pair[pair.index('    for n,h in hashes.items():'):pair.index(",'peer identity '+n)")+len(",'peer identity '+n)")]
writer=pair[pair.index('def pair_write(mon):'):]
def change(a,b):
 global writer
 assert writer.count(a)==1,a
 writer=writer.replace(a,b)
change("old,d,cam=map(P,(ACTIVE,PEER,CAM))","old,d=map(P,(ACTIVE,PEER))")
change('for p in (old.parent,cam.parent):','for p in (old.parent,):')
change('not any(os.path.lexists(p) for p in (d,cam))','not os.path.lexists(d)')
change('for folder,items,mode in ((d,DEST,0o755),(cam,CAMHASH,0o700)):','for folder,items,mode in ((d,DEST,0o755),):')
assert writer.count('pair_inventory(old,ORIG,0o755,dev)')==2
writer=writer.replace('pair_inventory(old,ORIG,0o755,dev)','original()')
change('mon.drain()','mon.drain(False)')
change("free>256*1024*1024","free>260*1024*1024")
change("    print('PAIR_INACTIVE_VERIFIED',flush=True)","    print('PAIR_INACTIVE_VERIFIED',mon.last,mon.peak,shutil.disk_usage(d).free,flush=True)")
code=r'''from pathlib import Path as P
import runpy,hashlib,os,sys,stat,subprocess,shutil
def need(b,msg):
 if not b:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
ACTIVE='/boot/e850-r3-tmu-trial'
PEER='/boot/e850-ov-ready-30f86673'
TMP='/dev/shm/e850-ov-pair-30f86673'
BLOB_ID=[2926012,'b64c957258d401faa117d20f7d8e70b0aa8adb613f24a8579a418562cfe8b5e1']
CAMHASH={}
PARTS={'ov5647.dtb':(161412,'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af'),'trial-initramfs.cpio.gz':(2764600,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')}
DEST={n:v[1] for n,v in PARTS.items()}
ORIG={'ov5647.dtb':'ca0efc62d1850f6a51edc82bdaa49778d5615fc28c793c778acf0fe0794d6feb','trial-initramfs.cpio.gz':'f58a2acdd16b3ae77880ceb083e8f8eba4bcdd84f11427d087ce6824bb25a855'}
def original():
 for k,h in ORIG.items():
  p=P(ACTIVE)/k
  need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and p.stat().st_nlink==1 and p.stat().st_size==PARTS[k][0] and sha(p.read_bytes())==h,'original')
def pair_guard(mon):
 need(sha(P('/proc/sys/kernel/random/boot_id').read_bytes().strip())=='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a','boot')
 need(not any(row.split()[4].startswith('/boot') for row in P('/proc/self/mountinfo').read_text().splitlines()),'nested')
 need(P('/sys/block/mmcblk0boot1/force_ro').read_text().strip()=='1','env protected')
 need(shutil.disk_usage('/boot').free>256*1024**2,'reserve')
 need(subprocess.check_output(['systemctl','is-system-running'],timeout=4).strip()==b'running','system')
 need(P('/sys/class/net/wlan0/carrier').read_text().strip()=='1' and P('/sys/class/udc/13600000.dwc3/state').read_text().strip()=='configured','links')
 ops['idle']()
 mon.drain(False)
'''+'\n'+inv+'\n'+writer+"""
if __name__=='__main__':
 cam=P('/opt/e850-camera/e850-camera.py')
 need(cam.resolve(strict=True)==cam and cam.stat().st_uid==0 and not cam.stat().st_mode&0o022,'camera source')
 data=cam.read_bytes()
 need(sha(data)=='c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae','release')
 ops={'__name__':'profile'}
 exec(compile(data,str(cam),'exec'),ops)
 ops['idle']()
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 try:
  os.lseek(fd,0,0)
  mon=ops['Monitor'](fd)
  mon.attach()
  print('LOG_OK',mon.last,flush=True)
  pair_write(mon)
 finally:os.close(fd)
"""
assert not any(x in code for x in ['renameat2','saveenv','systemctl reboot','rmdir','unlink(','insmod ','setenv '])
assert code.count('pair_inventory(folder,items,mode,dev)')==1 and code.count("folder.mkdir(")==1
compile(code,'index','exec')
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
stage='/run/e850-fit-'+token
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --unit=e850-fit-{token} --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply')
print('FIT_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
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

### 비활성 경로 검증의 실제 종료값과 현 상태 확인

WSL Ubuntu · SHA256 `b2d1401c51519f70ff943762cbaa2aea28066e03d0e8aa80c45c872777563cfe`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-fit-3d9e70a572a9; test -f \"$d/log\";tail -5 \"$d/log\"|cut -c1-111|tr -c 'a-zA-Z0-9_.,:/+\\n' _|sed 's/^/OBS=RUN:/'","echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .);echo OBS=SYS:$(systemctl is-system-running||true);echo OBS=FREE:$(df -Pk /boot|awk 'END{print $4}');echo OBS=STOR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=AGE:$(cut -d. -f1 /proc/uptime);echo OBS=CAM:$(systemctl is-active e850-camera@e850||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)"]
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

## Debian 루트 공간과 복원 방법

eMMC 파티션 p24의 크기는 113184672 섹터다. 이번 보드의 ext4 파일시스템은 df 기준 3021608 KiB였다. 파티션 크기와 파일시스템 크기는 다르다. 기존 파일시스템이나 GPT를 확대하지 않았다. 기존 pair_write 및 pair_activate의 256 MiB 검사를 유지했다.

[기존 설치 이미지](20261216-space_KO.md)의 InRelease에 들어 있는 arm64 패키지 목록 해시 c7c883a6…를 기존 평문 및 공식 Packages.xz를 해제한 결과와 대조했다. 대상 apt 2.6.1의 dumpavail은 변경 전·RAM·변경 후 모두 49432240 B dabc6c20cc2352f63e504702cb063a8bd526deed51f4ecb966f405999ad400e5였다. WSL과 보드는 APT 버전이 달라 각자 변경 전후를 비교했다. 설치 패키지 및 서명·출처 파일, 실험 로그와 저널, 복구본은 유지했다.

패키지 메타데이터는 /var/lib/apt/lists의 같은 이름에 .xz를 덧붙여 두었다. /etc/apt/apt.conf.d/99e850-ram-cache에서 Dir::Cache::pkgcache와 Dir::Cache::srcpkgcache를 빈 문자열로 지정했다. 바이너리 인덱스를 영구 저장하지 않아 목록을 읽을 때 CPU와 RAM을 더 쓸 수 있다. 자동 생성 가능한 캐시만 /run/e850-apt-saved-b4k77jbd에 사본을 남겼다. 이 사본은 다음 부팅 시 소멸한다. 유일한 패키지 본문이나 사용자 자료가 아니다.

| 기존 임시 캐시 | SHA256 |
| --- | --- |
| srcpkgcache.bin | 5099349fe6a6f669c670563ee8a69397a346d2bb92f8d8948fd3a26e4edc6522 |
| pkgcache.bin | 6526840266667c9ccf2544cb5dd795ec444d727774ff158fed25fce341e15394 |

검사에서 내용이 다르면 원본을 즉시 복귀시키는 경로를 대역에서 확인했다. 강제 중단 시에는 APT 작업 유무와 잠금, 두 목록의 SHA256과 /var/lib/apt/.e850-index-*의 원본 존재를 먼저 확인한다. 압축 목록의 내용이 같으면 설치 DB를 복구할 필요가 없다. 디스크 캐시로 되돌리려면 공간 여유를 먼저 확보하고 이 설정 파일만 설정 경로 밖으로 백업한 다음 apt-cache gencaches로 다시 만든다. 패키지 인덱스가 갱신된 경우 과거 사본을 덮어쓰지 않는다.

## 보드에 실제 저장한 두 파일

복구 부팅 fa6b8241…에서 3d9e70a572a9 실행 후 f6918b77e736으로 읽기 대조했다. 서비스의 기존 Monitor가 시작 기록 1998과 순환한 구간을 연결해 순번 2502까지 검사했다. KMSG_RECHECK_ARCHIVE 뒤 LOG_OK, INACTIVE_READBACK 2, PAIR_INACTIVE_VERIFIED 2502 50000 279367680을 확인했다. 설치 중 최고 표본 50°C. 이후 온도 43/42/41°C, 커널 가동 1414초, eMMC ext4 오류 0, Wi-Fi와 자동 뷰어 연결 1개 유지.

| /boot/e850-ov-ready-30f86673/ | 길이 B | CRC32 | SHA256 |
| --- | ---: | --- | --- |
| ov5647.dtb | 161412 | a9438ca7 | 30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af |
| trial-initramfs.cpio.gz | 2764600 | f004e89e | bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356 |

**별도 경로에는 두 파일만 있다.** 기존 /boot/e850-r3-tmu-trial의 나머지 파일들을 생략한 채로 디렉터리 전체를 교환하면 안 된다. 이전 20개 구성의 설치 명령을 그대로 사용하지 않는다. 기존 경로에서 필요한 의존성과 이전 버전의 전체 복구 방법을 대조한 뒤 새 구성을 선택한다. 부팅 시 이 DT에는 이미 vdd_lan 설정이 있으므로 기존 RAM 변경 명령은 반복하지 않는다.

### 기동 전 대화형 세션·작업과 기존 의존 파일 확인

WSL Ubuntu · SHA256 `cdc72bd78206cf42cba36fb69cde9062986964cc41c73b78ed2f9d1c9b10f9a2`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=TTY:$(who|awk '{if($2==\"ttyGS0\")n++;else other++}END{print n+0\".\"other+0}');echo OBS=JOBS:$(systemctl list-jobs --no-legend --no-pager|wc -l);echo OBS=BLOCK:$(systemd-inhibit --list --no-legend --no-pager|wc -l);echo OBS=BUSY:$(ps -eo comm=|grep -Ecx 'mousepad|nano|vi|vim|emacs|gedit|code|firefox|chromium|libreoffice|make|apt|apt-get|dpkg|rsync|scp|sftp-server|dd|mkfs.ext4|fsck|e850-preview');echo OBS=DEV:$(cat /sys/kernel/debug/devices_deferred|wc -l);echo OBS=MEM:$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)","d=/boot/e850-r3-tmu-trial;echo OBS=ORIG:$(find \"$d\" -type f|wc -l);echo OBS=SUPPORT:$(cd \"$d\" && find . -type f ! -name ov5647.dtb ! -name trial-initramfs.cpio.gz -printf \"%P:%s\\n\" | LC_ALL=C sort |sha256sum|cut -c1-64); echo OBS=ENVRO:$(cat /sys/block/mmcblk0boot1/force_ro);echo OBS=MOD:$(wc -l </proc/modules);echo OBS=APPS:$(systemctl is-active e850-xfce@e850):$(systemctl is-active e850-access);echo OBS=BOOT:$(cut -d. -f1 /proc/uptime);echo OBS=THERM:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)"]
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

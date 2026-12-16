# OV5647 초기 온도 검사 적용에 필요한 저장 공간

기준 f6d624e. 보드 31208d08…에서 256 MiB 보호 기준을 제외하면 2195456 B 남는다. 실제 부팅 파일과 복구 경로는 변경하지 않는다. 실험 기록의 기존 파일명은 새 보드에 필요한 입력과 구분한다.

### 현재 부팅의 파일 크기와 할당량 조회

WSL Ubuntu · SHA256 `35d5c5088eafa7c52254d60a356d5fc630334f51ec8098cedf63d99c3bd8e941`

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
import os,hashlib,shutil,stat
def guard():
 assert os.getuid()==1000 and hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode()).hexdigest()=='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
 assert P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0'
 temps={p.joinpath('type').read_text().strip():int((p/'temp').read_text()) for p in P('/sys/class/thermal').glob('thermal_zone[0-9]*') if (p/'mode').read_text().strip()=='enabled'}
 assert len(temps)==3 and all(5000<=x<76000 and x!=10000 for x in temps.values())
 print('T',temps)
guard()
print('free',shutil.disk_usage('/boot').free,shutil.disk_usage('/dev/shm').free)
for name in ['/boot/e850-dm-test','/boot/e850-r3-tmu-trial','/opt/e850-isp-fw-85a9df0','/opt/e850-isp-4225e64c','/opt/e850-ov-csi-test','/opt/e850-ov-4796ad7d']:
 p=P(name)
 print(name,os.access(p,os.R_OK|os.X_OK))
 if os.access(p,os.R_OK|os.X_OK) and p.resolve()==p:
  for f in list(p.glob('*'))+list(p.glob('*/*')):
   st=f.lstat()
   if stat.S_ISREG(st.st_mode) and st.st_size>40000:
    print(str(f.relative_to(p)),st.st_size,st.st_blocks*512,st.st_nlink)
guard()
'''
compile(code,'debian','exec')
data=ssh('timeout 12 python3 -I -B -',code.encode())
p=P.home()/'.local/share/e850-evidence'
with tempfile.NamedTemporaryFile(prefix='e850-reserve-',dir=p,delete=False) as f:f.write(data)
print(P(f.name).name,hashlib.sha256(data).hexdigest(),data.decode())
PY
```

### COM12로 확인한 시험용 폴더와 서비스 참조 수

WSL Ubuntu · SHA256 `467f59ad03963ec3654d1a732642dbb7b1c938a5d2eb98c3404e7331c5ddf7a8`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","test \"$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)\" = suspended || exit 37;for i in /opt/e850-isp-fw-85a9df0 /opt/e850-isp-4225e64c /opt/e850-ov-csi-test /opt/e850-residual-trial /opt/e850-ov-4796ad7d;do test -d \"$i\" && test ! -L \"$i\" || continue; echo OBS=dir:${i##*/}:$(du -skx \"$i\"|cut -f1);find \"$i\" -xdev -maxdepth 3 -type f -size +512k -printf 'OBS=big:%P:%s:%n\\n';done","for p in e850-isp-fw-85a9df0 e850-isp-4225e64c e850-ov-csi-test e850-residual-trial e850-ov-4796ad7d;do echo OBS=units:$p:$(grep -lF \"$p\" /etc/systemd/system/e850*.service /usr/local/sbin/e850* 2>/dev/null|wc -l);done;echo OBS=free:$(df -Pk /boot|awk 'END{print $4}');echo OBS=temp:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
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

### 기존 원본 대조와 WSL 비공개 후보 조립

WSL Ubuntu · SHA256 `3b96b1f03e7c1a797b0912b795f3b0ef76cfb23282efe559d90020e2630b26b1`

```bash
python3 -I - <<'PY'
import os,tempfile,json,hashlib,runpy,lzma,zlib
from pathlib import Path as P
os.umask(0o077)
root=P.home()/'.local/share/e850-evidence'
def sha(x):return hashlib.sha256(x).hexdigest()
def get(p,h):
 assert p.resolve(strict=True)==p and p.is_file()
 b=p.read_bytes()
 assert sha(b)==h
 return b
fit=root/'e850-fit-peer-420kvjuj'
active=json.loads(get(fit/'target.json','a1414b6137a591c2fe7a4e1eafdc8fd2a6c8ba9d1e5faf745c0b53c3e752e1e5'))
ov=root/'e850-inactive-ov-boot-d0pw7qqo'
dm=root/'e850-retired-dm-lrzaup_n/candidate'
early=root/'e850-early-ov-edrqir5b'
name='trial-initramfs.cpio.gz'
original=get(ov/name,active[name])
candidate=get(early/name,'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643')
cpio=runpy.run_path('tools/boot-stabilization/e850-preserve-boot-core.py')['cpio_entries']
before=cpio(original)[1]
after=cpio(candidate)[1]
assert set(before)==set(after) and [k for k in before if before[k]!=after[k]]==['e850-r3-core/core.sh']
assert after['e850-r3-core/core.sh']==P('initramfs/ov5647/e850-r3-core/core.sh').read_bytes()
assert len(active)==20 and len(original)==len(candidate)==2764600
items={}
for n,h in active.items():
 if n in ('core/exynos_acme.ko','core/sha256.txt'):data=before['e850-r3-core/modules/'+P(n).name]
 elif n in ('ov5647.dtb',name):data=get(ov/n,h)
 elif n in ('trial-boot-plan.json','boot-identity.json') or n.endswith('.xz'):data=get(fit/P(n).name,h)
 else:data=get(dm/n,h)
 assert sha(data)==h
 items[n]=data
for n in ('boot-identity.json','trial-boot-plan.json'):
 old=items[n]
 for a,b in [(active[name],sha(candidate)),('f004e89e','8a763079')]:
  assert old.count(a.encode())==1
  old=old.replace(a.encode(),b.encode())
 items[n]=old
items[name]=candidate
items['core/core.sh']=after['e850-r3-core/core.sh']
identity=json.loads(items['boot-identity.json'])
plan=json.loads(items['trial-boot-plan.json'])
assert len(plan['load'])==3 and plan['boot_command']=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
for row in plan['load']:
 n=P(row['path']).name
 b=items[n] if n!='Image-r3' else (P.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image').read_bytes()
 for k,v in [('sha256',sha(b)),('bytes',len(b)),('crc32','%08x'%zlib.crc32(b))]:
  assert identity[n][k]==row[k]==v
for n in ('fimc-is.ko','is-cis-s5krc1s.ko'):
 assert lzma.decompress(items['dvs/'+n+'.xz'],memlimit=33554432)==(dm/'dvs'/n).read_bytes()
dest={n:sha(b) for n,b in items.items()}
assert set(k for k in active if active[k]!=dest[k])=={name,'core/core.sh','boot-identity.json','trial-boot-plan.json'}
def alloc(b):return (len(b)+4095)//4096*4096
budget=sum(map(alloc,items.values()))+65536
print('BUDGET',budget)
out=P(tempfile.mkdtemp(prefix='e850-early-pair-',dir=root))
print(out.name)
for n,b in items.items():
 p=out/'candidate'/n
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:assert f.write(b)==len(b)
 assert get(p,dest[n])==b
for n,obj in [('target.json',dest),('original.json',active)]:
 b=json.dumps(obj,sort_keys=True,indent=2).encode()
 (out/n).write_bytes(b)
 print(n,sha(b))
free=270630912-256*1024**2
for alias,folder,h in [('isp','e850-inactive-ov-front-akh5f5vz','4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b'),('csi','ov-csi-chIVUmry','b63d116493dd4478601115b9a8577a73d97b0b0d3eca6bf58c73a4d290e1eb8d')]:
 b=get(root/folder/'fimc-is.ko',h)
 x=lzma.compress(b,preset=6)
 assert lzma.decompress(x,memlimit=33554432)==b
 (out/(alias+'.ko.xz')).write_bytes(x)
 print(alias,len(x),sha(x),'initial_margin',free-alloc(x)-65536)
 free+=alloc(b)-alloc(x)
print('FINAL_PROJECTED_MARGIN',free-budget)
PY
```

현재 /opt/e850-ov-4796ad7d/platform/fimc-is.ko와 별도 시험 폴더 /opt/e850-isp-4225e64c/fimc-is.ko는 7658024 B다. 실제 동작 경로는 [initramfs와 systemd의 연결](20261216-vga-start_KO.md)을 따른다. 후자의 보관 폴더와 /opt/e850-ov-csi-test는 첫 검색에서 서비스 참조가 없었다. 문자열 검색만으로 변경을 결정하지 않는다.

WSL e850-early-pair-ct54k0_e의 candidate에 20개 조립. 기존 기본 구성 명세 5fcf23eec7e404c0f8af9d137248e8f4a473acf4bfe04afd531d83c9360153e7은 기존 a1414b61…와 JSON 내용이 같고 직렬화가 다르다. 새 명세 63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9에서 바뀐 항목은 trial-initramfs.cpio.gz b6609ba6…, core/core.sh dffcbba5…, boot-identity.json a2088f3d…, trial-boot-plan.json d87e8f6b…이다. 보호 공간 외 추가 11689984 B가 필요하다. XZ 두 개는 WSL 원본과 해제 후 일치를 확인했다. 첫 샌드박스 작업은 비공개 경로 생성 시 EROFS로 끝나 같은 명령을 쓰기 가능한 WSL에서 실행했다.

### 현재 활성 파일과 시험 파일 구분

WSL Ubuntu · SHA256 `097318298ac06b61373784c72f9a48b0eaca5c9b41e1d6c334c170ba01b7beb4`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","for d in /opt/e850-isp-4225e64c /opt/e850-ov-csi-test /opt/e850-ov-4796ad7d/platform;do f=\"$d/fimc-is.ko\"; test ! -L \"$f\" && test -f \"$f\" || exit 44;echo OBS=K:${d##*/}:$(stat -c%a:%u:%g \"$d\"):$(stat -c%a:%u:%g:%h:%i:%s \"$f\"):$(sha256sum \"$f\"|cut -c1-64);if test -e \"$d/authorized\";then echo OBS=A:${d##*/};fi;done","for f in /opt/e850-ov-4796ad7d/platform/startup.py /opt/e850-ov-4796ad7d/platform/startup-plan.json /opt/e850-hdmi-init/startup.py /etc/systemd/system/e850-platform.service /opt/e850-camera/e850-camera.py;do test -f \"$f\" || exit 45;echo OBS=check:$(basename \"$f\"):$(sha256sum \"$f\"|cut -c1-64):$(grep -cE 'e850-isp-4225e64c|e850-ov-csi-test' \"$f\" || true);done;echo OBS=st:$(systemctl is-system-running):$(df -Pk /boot|awk 'END{print $4}');echo OBS=temp:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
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

### 선택한 두 개의 과거 OV 시험 모듈과 XZ의 원본 일치

WSL Ubuntu · SHA256 `500baeb534db7181d580038fdf50e02b19d20bbde3c6c1ad14b361d85700e466`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,lzma,io,tarfile
sha=lambda b:hashlib.sha256(b).hexdigest()
data=P('/mnt/c/Users/Public/e850-stabilized-trial-20261212-151531-yl7p0y5k.tar.gz').read_bytes()
assert sha(data)=='c9546a43dddbe50af6f085bc6511dc187e30a83ad29bf5ebea24960f8f5542f0'
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t:
 n='profiles/ov5647/fimc-is.ko'
 assert t.getnames().count(n)==1 and t.getmember(n).isfile()
 ov=t.extractfile(n).read()
assert len(ov)==7640824 and sha(ov)=='1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403'
root=P.home()/'.local/share/e850-evidence'
csi=(root/'ov-csi-chIVUmry/fimc-is.ko').read_bytes()
assert len(csi)==7644760 and sha(csi)=='b63d116493dd4478601115b9a8577a73d97b0b0d3eca6bf58c73a4d290e1eb8d'
buf=b''
for b in (csi,ov):
 x=lzma.compress(b,preset=6)
 assert lzma.decompress(x,memlimit=33554432)==b
 print(sha(b),len(x),sha(x))
 buf+=x
print(len(buf),sha(buf))
PY
```

### 압축 두 파일의 SSH 임시 메모리 전송

WSL Ubuntu · SHA256 `405d366ee35ff74c75ea4d35749c16b3ed3d322af65c37f31e9b207df4886d69`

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
from pathlib import Path as P
import hashlib,lzma,io,tarfile
sha=lambda b:hashlib.sha256(b).hexdigest()
data=P('/mnt/c/Users/Public/e850-stabilized-trial-20261212-151531-yl7p0y5k.tar.gz').read_bytes()
assert sha(data)=='c9546a43dddbe50af6f085bc6511dc187e30a83ad29bf5ebea24960f8f5542f0'
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t:
 n='profiles/ov5647/fimc-is.ko'
 assert t.getnames().count(n)==1 and t.getmember(n).isfile()
 ov=t.extractfile(n).read()
assert len(ov)==7640824 and sha(ov)=='1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403'
root=P.home()/'.local/share/e850-evidence'
csi=(root/'ov-csi-chIVUmry/fimc-is.ko').read_bytes()
assert len(csi)==7644760 and sha(csi)=='b63d116493dd4478601115b9a8577a73d97b0b0d3eca6bf58c73a4d290e1eb8d'
buf=b''
for b in (csi,ov):
 x=lzma.compress(b,preset=6)
 assert lzma.decompress(x,memlimit=33554432)==b
 print(sha(b),len(x),sha(x))
 buf+=x
print(len(buf),sha(buf))
assert len(buf)==2599200 and sha(buf)=='801ae4c402a5e9bb05f2b57f3cf54a19e321585038ef6dca4dd66beec8faa8be'
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819; test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; mkdir -m 700 /dev/shm/e850-ov-801ae4c4; cd /dev/shm/e850-ov-801ae4c4; set -C; cat > modules; test "$(sha256sum modules|cut -c1-64)" = '+sha(buf)+'; echo RAM_ONLY'
s.run(['sh','-n','-c',cmd],check=True)
print(ssh(cmd,buf))
PY
```

### OV 과거 시험 모듈 두 개의 보존 처리

WSL Ubuntu · SHA256 `1aac97a6c79783664aafbf3a224bd1ee23be51552fcc526e5fe8e8e2579bb847`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='b08db70d4af6'
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '

P=Path
stage=f'boot={boot!r}\n'+r'''
from pathlib import Path as P
import os,subprocess as s,time,hashlib,stat
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
 if not x:raise RuntimeError(msg)
def checked(p,h):
 need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_size<8500000,'path')
 b=p.read_bytes()
 need(sha(b)==h,'digest '+p.name)
 return b
def put(p,b,mode):
 with p.open('xb') as f:
  f.write(b);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())
 need(checked(p,sha(b))==b,'new file')
def run(*args):return s.check_output(args,timeout=12,text=True).strip()
unit='e850-camera@e850'
need(sha(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode())==boot,'boot')
fail=run('systemctl','list-units','--plain','--no-legend','--failed','--no-pager').splitlines()
need(not fail and run('systemctl','is-system-running')=='running','failed unit')
need(P('/run/e850-camera/preview.sock').is_socket() and not P('/run/e850-camera/latest').exists(),'viewer')
need(run('systemctl','is-active',unit)=='active' and run('systemctl','is-enabled',unit)=='enabled','service')
need(os.statvfs('/opt').f_bavail*os.statvfs('/opt').f_frsize>256*1024**2+131072,'free')
p=P('/opt/e850-camera/e850-camera.py')
g={'__name__':'check'}
exec(compile(checked(p,'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9'),str(p),'exec'),g)
g['idle']()
checked(P('/run/e850-platform-startup.kmsg'),'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be')
need(not P('/run/e850-camera-startup.kmsg').exists(),'second log')
import lzma,shutil
def free():return shutil.disk_usage('/boot').free-256*1024**2
def syncdir(d):
 fd=os.open(d,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
def guard():
 mon.drain(False)
 g['idle']()
 need(not os.path.lexists('/run/e850-camera/latest') and P('/run/e850-camera/preview.sock').is_socket(),'preview')
 need(P('/sys/block/mmcblk0boot1/force_ro').read_text().strip()=='1' and P('/sys/class/net/wlan0/carrier').read_text().strip()=='1','storage or link')
 need(free()>65536,'reserve')
def incoming(q,h,n):
 need(q.parent.resolve(strict=True)==q.parent and run('findmnt','-n','-o','FSTYPE','/dev/shm')=='tmpfs','ram')
 need(q.parent.stat().st_uid==1000 and q.parent.stat().st_mode&0o7777==0o700,'inbox')
 with os.fdopen(os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
  st=os.fstat(f.fileno())
  need(stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_mode&0o7777==0o600 and st.st_nlink==1 and st.st_size==n,'input')
  b=f.read(n+1)
 need(len(b)==n and sha(b)==h,'transfer')
 return b
with g['ExitStack']() as stack:
 mon=g['Monitor'](g['descriptor'](stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))
 mon.attach()
 need(mon.last>=1993,'truncated')
 print('HISTORY_OK',mon.last,flush=True)
 guard()
 for u in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-camera-icon@e850']:
  need(run('systemctl','is-active',u)=='active','unit '+u)
 active=P('/opt/e850-ov-4796ad7d/platform')
 for a,h in [('startup.py','c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f'),('startup-plan.json','ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c'),('/opt/e850-hdmi-init/startup.py','5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7'),('/etc/systemd/system/e850-platform.service','6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb')]:
  v=checked(active/a,h)
  need(b'e850-ov-csi-test' not in v and b'e850-residual-trial/ov5647' not in v,'reference')
 checked(active/'fimc-is.ko','4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b')
 guard()
 blob=incoming(P('/dev/shm/e850-ov-801ae4c4/modules'),'801ae4c402a5e9bb05f2b57f3cf54a19e321585038ef6dca4dd66beec8faa8be',2599200)
 def absent(f):need(not os.path.lexists(f),'existing '+P(f).name)
 for f in ('/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'):absent(f)
 def unpack(x):
  dec=lzma.LZMADecompressor(memlimit=33554432)
  b=dec.decompress(x,max_length=7644761)
  need(dec.eof and not dec.unused_data,'xz')
  return b
 def source(d,h):
  guard()
  absent(d/'authorized')
  f=d/'fimc-is.ko'
  for x,m in [(d,0o700),(f,0o600)]:
   st=x.lstat()
   need(st.st_dev==P('/').stat().st_dev and (st.st_uid,st.st_gid,st.st_mode&0o7777)==(0,0,m) and not os.listxattr(x),'owner')
  need(d.resolve(strict=True)==d and f.stat().st_nlink==1,'folder')
  need(not any(r.split()[4].startswith(str(d)) for r in P('/proc/self/mountinfo').read_text().splitlines()),'mounted')
  for a in P('/proc').glob('[0-9]*/fd/*'):
   try:need(not os.readlink(a).startswith(str(d)+'/'),'file busy')
   except (FileNotFoundError,ProcessLookupError):pass
  return checked(f,h)
 specs=[(P('/opt/e850-ov-csi-test'),'b63d116493dd4478601115b9a8577a73d97b0b0d3eca6bf58c73a4d290e1eb8d',blob[:1298668]),(P('/opt/e850-residual-trial/ov5647'),'1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403',blob[1298668:])]
 for d,h,x in specs:
  absent(d/'fimc-is.ko.xz')
  need(unpack(x)==source(d,h),'original')
 for d,h,x in specs:
  guard()
  f=d/'fimc-is.ko'
  z=d/'fimc-is.ko.xz'
  need(free()>len(x)+65536,'archive space')
  absent(z)
  put(z,x,0o600)
  syncdir(d)
  need(unpack(checked(z,sha(x)))==source(d,h),'compare')
  guard()
  f.unlink()
  syncdir(d)
  absent(f)
  need(sha(unpack(checked(z,sha(x))))==h,'readback')
  print('XZ_OK',d.name,sha(x),free(),flush=True)
 guard()
 print('OV_ARCHIVED',mon.last,mon.peak,free(),flush=True)
'''
import base64,gzip
raw=stage.encode();compile(raw,"installer","exec")
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
src='/run/e850-ov-space-'+token+'/install.py'
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",'umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-ov-space-{token} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I {src}")
print('target',token,hashlib.sha256(raw).hexdigest())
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

### 임시 폴더의 과거 모듈 보존 시험

WSL Ubuntu · SHA256 `d267d16ae1c7d1fc7e59177a6dd17e9bf0b0501d85d2a95c45d6082074306221`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,tempfile,os,textwrap,tarfile,lzma,shutil
doc=P('docs/archive/20261216-ov-reserve_KO.md').read_text()
cmd=doc.split('### OV 과거 시험 모듈 두 개의 보존 처리\n')[1].split('```bash\n')[1].split('\n```')[0]
stage="boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'\n"+cmd.split("stage=f'boot={boot!r}\\n'+r'''")[1].split("\n'''")[0]+"\n"
assert hashlib.sha256(stage.encode()).hexdigest()=='1a89c65ccb49cb8d2e788f5dbf02f7dadb9b9135ceb3f5e78e777dd3ff9e65a0'
helpers=stage[stage.index('def sha('):stage.index("unit='e850-camera")]+stage[stage.index('def syncdir'):stage.index('def guard():')]
test=textwrap.dedent(stage[stage.index(' def absent('):stage.index(" print('OV_ARCHIVED'")])
test=test.replace("P('/opt/e850-ov-csi-test')","root/'a'").replace("P('/opt/e850-residual-trial/ov5647')","root/'b'").replace("(0,0,m)","(os.getuid(),os.getgid(),m)").replace("P('/').stat()","root.stat()").replace("P('/proc').glob","root.glob")
assert "P('/opt" not in test and "root/'a'" in test and "root/'b'" in test
d=P.home()/'.local/share/e850-evidence'
one=(d/'ov-csi-chIVUmry/fimc-is.ko').read_bytes()
with tarfile.open('/mnt/c/Users/Public/e850-stabilized-trial-20261212-151531-yl7p0y5k.tar.gz') as t:two=t.extractfile('profiles/ov5647/fimc-is.ko').read()
data=(d/'e850-early-pair-ct54k0_e/csi.ko.xz').read_bytes()+lzma.compress(two,preset=6)
assert hashlib.sha256(data).hexdigest()=='801ae4c402a5e9bb05f2b57f3cf54a19e321585038ef6dca4dd66beec8faa8be'
for case in ('auth','mismatch','exists','xz','space','ok'):
 with tempfile.TemporaryDirectory() as temp:
  root=P(temp)
  for k,b in [('a',one),('b',two)]:
   (root/k).mkdir(mode=0o700)
   p=root/k/'fimc-is.ko';p.write_bytes(b);p.chmod(0o600)
  if case=='auth':(root/'b/authorized').touch()
  if case=='mismatch':p.write_bytes(b'changed')
  if case=='exists':(root/'a/fimc-is.ko.xz').touch()
  env=dict(globals(),guard=lambda:None,free=lambda:1 if case=='space' else 2000000,blob=data[:-1] if case=='xz' else data)
  try:exec(helpers+test,env)
  except RuntimeError as e:assert str(e)==dict(auth='existing authorized',mismatch='digest fimc-is.ko',exists='existing fimc-is.ko.xz',xz='xz',space='archive space')[case]
  else:assert case=='ok'
  for k,b in [('a',one),('b',two)]:
   if case=='ok':assert lzma.decompress((root/k/'fimc-is.ko.xz').read_bytes())==b and not (root/k/'fimc-is.ko').exists()
   else:assert (root/k/'fimc-is.ko').exists()
print('6 CASES OK')
PY
```

### 보드 저장 처리 결과와 원본 해시 확인

WSL Ubuntu · SHA256 `c2c2d6e44f166b4439b98386933d039b6bd46e9c44c8a9f3d6b0be9e140ed778`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","u=e850-ov-space-b08db70d4af6;journalctl -b -u \"$u.service\" --no-pager -o cat -n 14|sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/';echo OBS=state:$(systemctl is-system-running || true):$(df -Pk /boot|awk 'END{print $4}');echo OBS=temp:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .)","for d in /opt/e850-ov-csi-test /opt/e850-residual-trial/ov5647;do for n in fimc-is.ko fimc-is.ko.xz;do if test -f \"$d/$n\";then echo OBS=stored:${d##*/}:$n:$(stat -c%a:%u:%g:%h:%s \"$d/$n\"):$(sha256sum \"$d/$n\"|cut -c1-64);fi;done;done;echo OBS=current:$(sha256sum /opt/e850-ov-4796ad7d/platform/fimc-is.ko|cut -c1-64)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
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

### 실제 저장 결과와 복원

b08db70d4af6에서 KMSG_RECHECK_ARCHIVE 1993 후 HISTORY_OK 3193, OV_ARCHIVED 3193 50000 14872576, Deactivated successfully. ce1245c7060b로 별도 읽기 확인. 시스템 running, 42/41/41°C, 활성 /opt/e850-ov-4796ad7d/platform/fimc-is.ko 4225e64c… 유지. /opt/e850-isp-4225e64c는 authorized가 남아 변경하지 않았다. 두 개의 사용하지 않는 OV 실험 폴더에서만 원본 대조와 압축 파일 fsync, 폴더 fsync, 압축 해제·바이트 대조를 마친 뒤 비압축 사본을 정리했다. 부팅과 복구 원본은 유지했다.

| 과거 시험 경로 | 원본 SHA256 | 현재 fimc-is.ko.xz SHA256 |
|---|---|---|
| /opt/e850-ov-csi-test | b63d116493dd4478601115b9a8577a73d97b0b0d3eca6bf58c73a4d290e1eb8d | 89b6c9d9b70ca4a65168251ecc74290add69d2aaa5ebf60370bd86540288daa7 |
| /opt/e850-residual-trial/ov5647 | 1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403 | 5de10b2ab2e74e60df958f93cc70070a8708a446f7c00a080f597509a4c1e6a5 |

신규 설치에는 이 두 과거 시험 폴더가 필요 없다. 보존한 과거 코드가 원본 이름을 참조하면 바로 실행하지 않는다. 먼저 보드와 독립된 작업 공간에서 XZ 해시 대조, xz -t와 xz -dc로 무결성 검사와 해제, 원본 해시 대조를 한다. 실물 복원 시 현재 참조 및 사용 여부, authorized 부재, 256 MiB와 복원 파일·여유 64 KiB를 넘는 공간을 확인한다. 지정한 옛 디렉터리의 원본 이름이 없을 때만 root:root 0600으로 배타 생성, 동기화·재확인한다. 공간이 부족하면 보드에 복원하지 않는다. 중간에 중단돼 두 형식이 모두 있으면 먼저 각 해시를 확인한다. 자동 재시도하지 않는다.

### 현재 구성과 다른 네 파일만 RAM 전송

WSL Ubuntu · SHA256 `e4c19b1b79e979b3f5793534a9eaf922fe4ec68f59a29e9dfd6c284b79abdd09`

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
from pathlib import Path as P
import hashlib,json
root=P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e'
sha=lambda b:hashlib.sha256(b).hexdigest()
def spec(n,h):
 b=(root/n).read_bytes()
 assert sha(b)==h
 return json.loads(b)
orig=spec('original.json','5fcf23eec7e404c0f8af9d137248e8f4a473acf4bfe04afd531d83c9360153e7')
dest=spec('target.json','63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9')
assert len(orig)==len(dest)==20 and set(orig)==set(dest)
parts={}
blob=b''
for n in sorted(dest):
 b=(root/'candidate'/n).read_bytes()
 assert sha(b)==dest[n]
 if orig[n]!=dest[n]:
  parts[n]=len(b)
  blob+=b
assert set(parts)=={'trial-initramfs.cpio.gz','core/core.sh','boot-identity.json','trial-boot-plan.json'}
print('DELTA',len(blob),sha(blob))
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819; test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; mkdir -m 700 /dev/shm/e850-early-b6609ba6; cd /dev/shm/e850-early-b6609ba6; set -C; cat > delta; test "$(sha256sum delta|cut -c1-64)" = '+sha(blob)+'; echo RAM_ONLY'
s.run(['sh','-n','-c',cmd],check=True)
print(ssh(cmd,blob))
PY
```

### 보드 독립 디렉터리에 후보 조립

WSL Ubuntu · SHA256 `75abd69dad017016bdddc636a6c5d19cd371d8d2df7a61ab7dabf2f032aeb01c`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='f3a2fc477bb1'
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '

P=Path
from pathlib import Path as P
import hashlib,json
root=P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e'
sha=lambda b:hashlib.sha256(b).hexdigest()
def spec(n,h):
 b=(root/n).read_bytes()
 assert sha(b)==h
 return json.loads(b)
orig=spec('original.json','5fcf23eec7e404c0f8af9d137248e8f4a473acf4bfe04afd531d83c9360153e7')
dest=spec('target.json','63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9')
assert len(orig)==len(dest)==20 and set(orig)==set(dest)
parts={}
blob=b''
for n in sorted(dest):
 b=(root/'candidate'/n).read_bytes()
 assert sha(b)==dest[n]
 if orig[n]!=dest[n]:
  parts[n]=len(b)
  blob+=b
assert set(parts)=={'trial-initramfs.cpio.gz','core/core.sh','boot-identity.json','trial-boot-plan.json'}
print('DELTA',len(blob),sha(blob))
loader=P('tools/boot-stabilization/e850-ov-functional-trial.py')
assert sha(loader.read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
inv=runpy.run_path(str(loader))['PAIR_STAGE'].split('def wait_thermal(')[0]
assert 'def pair_inventory' in inv and 'def pair_guard' not in inv
stage='ORIG='+repr(orig)+'\nDEST='+repr(dest)+'\nPARTS='+repr(parts)+'\n'+inv+f'boot={boot!r}\n'+r'''
from pathlib import Path as P
import os,subprocess as s,time,hashlib,stat
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
 if not x:raise RuntimeError(msg)
def checked(p,h):
 need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_size<8500000,'path')
 b=p.read_bytes()
 need(sha(b)==h,'digest '+p.name)
 return b
def put(p,b,mode):
 with p.open('xb') as f:
  f.write(b);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())
 need(checked(p,sha(b))==b,'new file')
def run(*args):return s.check_output(args,timeout=12,text=True).strip()
unit='e850-camera@e850'
need(sha(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode())==boot,'boot')
fail=run('systemctl','list-units','--plain','--no-legend','--failed','--no-pager').splitlines()
need(not fail and run('systemctl','is-system-running')=='running','failed unit')
need(P('/run/e850-camera/preview.sock').is_socket() and not P('/run/e850-camera/latest').exists(),'viewer')
need(run('systemctl','is-active',unit)=='active' and run('systemctl','is-enabled',unit)=='enabled','service')
need(os.statvfs('/opt').f_bavail*os.statvfs('/opt').f_frsize>256*1024**2+131072,'free')
p=P('/opt/e850-camera/e850-camera.py')
g={'__name__':'check'}
exec(compile(checked(p,'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9'),str(p),'exec'),g)
g['idle']()
checked(P('/run/e850-platform-startup.kmsg'),'c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be')
need(not P('/run/e850-camera-startup.kmsg').exists(),'second log')
import lzma,shutil
def free():return shutil.disk_usage('/boot').free-256*1024**2
def syncdir(d):
 fd=os.open(d,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
def guard():
 mon.drain(False)
 g['idle']()
 need(not os.path.lexists('/run/e850-camera/latest') and P('/run/e850-camera/preview.sock').is_socket(),'preview')
 need(P('/sys/block/mmcblk0boot1/force_ro').read_text().strip()=='1' and P('/sys/class/net/wlan0/carrier').read_text().strip()=='1','storage or link')
 need(free()>65536,'reserve')
def incoming(q,h,n):
 need(q.parent.resolve(strict=True)==q.parent and run('findmnt','-n','-o','FSTYPE','/dev/shm')=='tmpfs','ram')
 need(q.parent.stat().st_uid==1000 and q.parent.stat().st_mode&0o7777==0o700,'inbox')
 with os.fdopen(os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
  st=os.fstat(f.fileno())
  need(stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_mode&0o7777==0o600 and st.st_nlink==1 and st.st_size==n,'input')
  b=f.read(n+1)
 need(len(b)==n and sha(b)==h,'transfer')
 return b
with g['ExitStack']() as stack:
 mon=g['Monitor'](g['descriptor'](stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))
 mon.attach()
 need(mon.last>=1993,'truncated')
 print('HISTORY_OK',mon.last,flush=True)
 guard()
 for u in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-camera-icon@e850']:
  need(run('systemctl','is-active',u)=='active','unit '+u)
 active=P('/opt/e850-ov-4796ad7d/platform')
 for a,h in [('startup.py','c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f'),('startup-plan.json','ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c'),('/opt/e850-hdmi-init/startup.py','5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7'),('/etc/systemd/system/e850-platform.service','6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb')]:
  v=checked(active/a,h)
  need(b'e850-ov-csi-test' not in v and b'e850-residual-trial/ov5647' not in v,'reference')
 checked(active/'fimc-is.ko','4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b')
 guard()
 import json,zlib
 def platform_guard():
  guard()
  with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','environment')
 platform_guard()
 parent=P('/boot')
 base=parent/'e850-r3-tmu-trial'
 peer=parent/'e850-early-b6609ba6'
 dev=P('/').stat().st_dev
 need(parent.resolve(strict=True)==parent and parent.stat().st_dev==dev and parent.stat().st_uid==0 and not parent.stat().st_mode&0o022,'boot parent')
 need(not any(r.split()[4]=='/boot' or r.split()[4].startswith('/boot/') for r in P('/proc/self/mountinfo').read_text().splitlines()),'boot mount')
 need(not os.path.lexists(peer),'existing')
 buf=incoming(P('/dev/shm/e850-early-b6609ba6/delta'),'30ab5a0be868dc784cfc8b4a4a47ada2da6aa36df87e7db57a0ef5c88666d2e2',2771287)
 pair_inventory(base,ORIG,0o755,dev)
 platform_guard()
 items={}
 for n in sorted(DEST):
  if n in PARTS:
   items[n],buf=buf[:PARTS[n]],buf[PARTS[n]:]
  else:items[n]=(base/n).read_bytes()
  need(sha(items[n])==DEST[n],'item '+n)
 need(not buf and len(items)==20,'inventory')
 ident=json.loads(items['boot-identity.json'])
 plan=json.loads(items['trial-boot-plan.json'])
 need(plan['boot_command']=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000','boot command')
 for n in ('ov5647.dtb','trial-initramfs.cpio.gz'):
  b=items[n]
  need(ident[n]==dict(bytes=len(b),sha256=sha(b),crc32='%08x'%zlib.crc32(b)),'identity')
 need(ident['trial-initramfs.cpio.gz']['crc32']=='8a763079','trial crc')
 budget=sum((len(b)+4095)//4096*4096 for b in items.values())+65536
 platform_guard()
 need(budget==11689984 and free()>budget,'headroom')
 for d in (peer,peer/'core',peer/'dvs'):
  d.mkdir(mode=0o755);d.chmod(0o755)
 for n,b in items.items():
  guard()
  need(free()>len(b)+65536,'remaining')
  put(peer/n,b,0o644)
 for d in (peer/'core',peer/'dvs',peer,parent):syncdir(d)
 platform_guard()
 pair_inventory(peer,DEST,0o755,dev)
 platform_guard()
 pair_inventory(base,ORIG,0o755,dev)
 platform_guard()
 print('INACTIVE_20_OK',mon.last,mon.peak,free(),flush=True)
'''
import base64,gzip
raw=stage.encode();compile(raw,"installer","exec")
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
src='/run/e850-ov-space-'+token+'/install.py'
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",'umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-ov-space-{token} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I {src}")
print('target',token,hashlib.sha256(raw).hexdigest())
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

### 20개 후보의 임시 디렉터리 조립 시험

WSL Ubuntu · SHA256 `badf7e7f520dc0e4a71a54bc33d722977f19883a7177825c4409c5d96c82f06a`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import zlib,hashlib,runpy,os,tempfile,shutil,stat,textwrap,json
doc=P('docs/archive/20261216-ov-reserve_KO.md').read_text()
cmd=doc.split("### 보드 독립 디렉터리에 후보 조립\n")[1].split("```bash\n")[1].split("\n```")[0]
assert hashlib.sha256((cmd+'\n').encode()).hexdigest()=='75abd69dad017016bdddc636a6c5d19cd371d8d2df7a61ab7dabf2f032aeb01c'
code=cmd.split('P=Path\n',1)[1].split('import base64,gzip')[0]
boot=cmd.split("boot='",1)[1].split("'",1)[0]
exec(code)
assert sha(stage.encode())=='cf02da748592ddd0068cd8615fccfbc1e7893927d5dc1238f2249033e8c1e8b4'
assert 'os.replace(' not in stage and 'unlink(' not in stage and 'reboot' not in stage
inv=inv.replace('(0,0,mode)','(os.getuid(),os.getgid(),mode)').replace('(0,0,1,0o644)','(os.getuid(),os.getgid(),1,0o644)')
helpers=stage[stage.index('def sha('):stage.index('def run(')]+stage[stage.index('def syncdir'):stage.index('def guard():')]
test=textwrap.dedent(stage[stage.index(' need(not os.path.lexists(peer)'):])
test=test.replace("incoming(P('/dev/shm/e850-early-b6609ba6/delta')","incoming(None")
assert '/dev/' not in test and '/boot/' not in test
for case in ['low','existing','old','new','ok']:
 with tempfile.TemporaryDirectory() as tmp:
  parent=P(tmp);base=parent/'base';peer=parent/'peer';dev=parent.stat().st_dev
  shutil.copytree(root/'candidate',base)
  for n in parts:
   if n.endswith('.json'):p=root.parent/'e850-fit-peer-420kvjuj'/n
   elif n.endswith('.sh'):p=root.parent/'e850-retired-dm-lrzaup_n/candidate'/n
   else:p=root.parent/'e850-inactive-ov-boot-d0pw7qqo'/n
   (base/n).write_bytes(p.read_bytes())
  for p in [base]+list(base.rglob('*')):p.chmod(0o755 if p.is_dir() else 0o644)
  if case=='old':(base/'core/core.sh').write_bytes(b'x')
  if case=='existing':peer.mkdir()
  env=dict(globals(),ORIG=orig,DEST=dest,PARTS=parts,platform_guard=lambda:None,guard=lambda:None,free=lambda:11689984 if case=='low' else 14872576,incoming=lambda *args:b'X'+blob[1:] if case=='new' else blob)
  try:exec(inv+helpers+test.split("print('INACTIVE_20_OK'")[0],env)
  except RuntimeError as ex:
   assert str(ex)==dict(low='headroom',old='peer identity core/core.sh',new='item boot-identity.json',existing='existing')[case],str(ex)
   assert not peer.exists() or not list(peer.iterdir())
  else:
   assert case=='ok'
   assert all((peer/n).read_bytes()==(root/'candidate'/n).read_bytes() for n in dest)
print('PAIR 5 CASES OK')
PY
```

### 세 디렉터리와 활성 서비스 확인

WSL Ubuntu · SHA256 `4bec076157ffd54f967b09fbfb735d71c882a2a437dded2bf519437634ff72e0`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","u=e850-ov-space-f3a2fc477bb1;journalctl -b -u \"$u.service\" --no-pager -o cat -n 14|sed -E 's/[^a-zA-Z0-9_.:+@=,-]+/_/g;s/^/OBS=J:/';echo OBS=state:$(systemctl is-system-running || true):$(df -Pk /boot|awk 'END{print $4}');echo OBS=temp:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .)","for d in /boot/e850-r3-tmu-trial /boot/e850-early-b6609ba6 /boot/e850-ov-ready-30f86673;do echo OBS=n:${d##*/}:$(find \"$d\" -type f|wc -l);for n in trial-initramfs.cpio.gz core/core.sh;do if test -f \"$d/$n\";then echo OBS=f:${d##*/}:$n:$(sha256sum \"$d/$n\"|cut -c1-64);fi;done;done;echo OBS=services:$(systemctl is-active e850-platform e850-wifi e850-xfce@e850 e850-camera@e850|xargs|tr ' ' .)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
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

### 후보의 별도 경로를 사용한 FTDI 명령 재생

WSL Ubuntu · SHA256 `276ae5e03a6c9c2de1a751bfc88cd4b794e2fca3b72ae8cd3a7f4d59183a569f`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'DRY'
from pathlib import Path
import hashlib,re,sys
trial=(Path.home()/'.local/share/e850-evidence/e850-fit-boot-oquzep4j/session.log').read_bytes()
assert hashlib.sha256(trial).hexdigest()=='973b5119c84d3f73adab1a81ae2e9a79dca48715231f1d490bfa12a8dd9794a4'
text=trial.decode(errors='replace').replace('\r','')
from pathlib import Path
import sys,runpy,inspect,re,hashlib
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import types
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
g=ns['acm_external_start'].__globals__.copy()
assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','8a763079')}
lan=inspect.getsource(ns['lan_supply_edit'])
start=lan.index("    verify('regulator-name', 'vmmc')")
end=lan.index("    verify('regulator-name', 'vdd_lan')")
lan=lan[:start]+lan[end:]
assert 'fdt set' not in lan and 'regulator-always-on' in lan
exec(lan,g)
src=inspect.getsource(ns['i2c_loaded'])
assert src.count("else '/boot/e850-r3-tmu-trial/'+name")==1
src=src.replace("else '/boot/e850-r3-tmu-trial/'+name","else '/boot/e850-early-b6609ba6/'+name")
exec(src,g)
import zlib
folder=Path.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e/candidate'
for n,h,c in [('ov5647.dtb','30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af','a9438ca7'),('trial-initramfs.cpio.gz','b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643','8a763079')]:
 data=(folder/n).read_bytes()
 assert hashlib.sha256(data).hexdigest()==h and zlib.crc32(data)==int(c,16)
parts=text.split('[HOST] U-Boot: ')[1:]
first=next(i for i,v in enumerate(parts) if v.startswith('ext4load mmc 0:18 80000000 '))
last=max(i for i,v in enumerate(parts[first:],first) if v.startswith('fdt header\n'))
records=parts[first:last+1]
old='/boot/e850-ov-ready-30f86673/'
active='/boot/e850-early-b6609ba6/'
assert sum(s.startswith('ext4load') and old in s for s in records)==2
key=re.match(r"setenv r([0-9a-f]{4})0 '",records[6])[1]
from unittest.mock import patch
def replay(rows):
 pending=list(rows)
 def read(fd,line,*args,**kw):
  assert fd is None and 'saveenv' not in line and 'fdt set' not in line
  actual,reply=pending.pop(0).split('\n',1)
  assert actual.replace(old,active)==line,(len(pending),actual.split()[0],line.split()[0])
  assert '\n=> ' in reply
  return reply.replace(old,active).split('\n=> ',1)[0]+'\n=> '
 sim=types.SimpleNamespace(read_env_value=a.read_env_value,command=read,check_crc=a.check_crc,verify_header=a.verify_header,note=lambda _:None)
 with patch.object(integration,'os',types.SimpleNamespace(urandom=lambda n:bytes.fromhex(key) if n==2 else None)):
  out=g['i2c_loaded'](sim,None,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert not pending and out=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
try:replay(records)
except RuntimeError as ex:assert 'CRC/range mismatch at 0x8c300000' in str(ex)
else:raise AssertionError('accepted same-size default')
records=[r.replace('f004e89e','8a763079') for r in records]
replay(records)
print('RAM_REPLAY',len(records),flush=True)
for crc in ('7ab0f2cf','a9438ca7','8a763079'):
 assert sum(s.count(crc) for s in records)==1
 try:replay([s.replace(crc,'00000000') for s in records])
 except RuntimeError as ex:assert 'CRC/range mismatch' in str(ex)
 else:raise AssertionError('CRC mismatch')
print('REJECT 3/3')
DRY
```

## 적용 상태와 현장 시험 경계

보드에서 INACTIVE_20_OK 3251 50000 3244032와 Deactivated successfully 확인. kmsg 3251까지 검사한 상태에서 최고 50°C, 보호분 외 3244032 B다. 기본과 후보는 20개 전체의 SHA256과 파일 속성을 비교했다. 이전 복구본은 파일 수와 initramfs, core.sh 해시만 이번에 확인했다.

| 경로 | 역할 | initramfs SHA256 앞 8자리 |
| --- | --- | --- |
| /boot/e850-r3-tmu-trial | 기본 경로 유지 | bf3c887b |
| /boot/e850-early-b6609ba6 | 초기 온도 검사 후보. 비활성 | b6609ba6 |
| /boot/e850-ov-ready-30f86673 | 직전 복구본 | f58a2acd |

현재는 후보 폴더가 있어 YMODEM을 거치지 않고 일회 기동을 준비할 수 있다. 65개 명령 재생은 과거 로그의 경로와 initramfs CRC를 후보 값으로 바꾼 대역이다. 원래 같은 길이의 기본 파일 응답과 파일별 CRC 변조 3건을 거부했다. 새 경로에서 ext4load를 실제 수행한 결과는 아니다.

현장 복구가 가능해지면 먼저 FTDI 수신과 COM12, 현재 부팅 ID, 저장 환경과 복구 파일, 냉각·세 센서·저장소 상태와 사용 중인 작업을 확인한다. 정상 재부팅 후 새 카운트다운과 프롬프트에서만 기존 시험 제어기로 커널 7ab0f2cf와 별도 폴더의 DTB a9438ca7, initramfs 8a763079를 RAM에 읽는 순서다. CRC나 FDT가 다르면 부팅하지 않는다. 저장 환경을 수정하지 않는다. 초기 세 온도 표본이 세 번 유효한지, Debian 인계·원격 접속과 기동 로그가 정상인지 확인한다. 실패 시 자동 재시도와 기본 경로 교환을 하지 않는다. 독립 POWER는 실측·기본 적용 이후다.

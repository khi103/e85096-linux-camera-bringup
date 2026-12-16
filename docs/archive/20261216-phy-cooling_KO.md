# Exynos3830 USB PHY 자원과 CPU 냉각 경로

기준 774636e. 실기기 31208d08…의 초기 로그 e850-default-start-4vzfrxob(c453ae67…)와 실제 DTB 30f86673…, 커널의 대응 소스 3b6b9ca5103485746684be1921bc01c0c04c8420을 대조했다. [이전 수집 기록](20261216-early-ov_KO.md)과 구분한다.

## USB PHY

설치 DTB의 루트 compatible에 samsung,exynos3830이 있고 /phy@135d0000에는 phy_version 0x301, has_combo_phy 0, interrupts 두 항목(0 88 4, 0 86 4, 16진수)이 있다. DWC3 maximum-speed는 high-speed다. s5e3830-usb.dtsi도 USB2 원격 깨우기와 연결만 지정한다. 기존 phy-exynos-usbdrd.c는 세 번째 IRQ 조회값 -6으로 상태 설정과 등록을 시도해 -22를 냈다. 등록 실패 후에도 PIPE3 경로에서 그 번호를 사용할 수 있었다. TCXO 속성이 없으면 마스크가 0이라 레지스터 쓰기는 없지만 초기화하지 않은 오프셋을 복사했다.

[학생 수정](../../tools/boot-stabilization/exynos3830-usb2-resources.patch)은 검사한 Exynos3830 자원 형태에서만 두 필수 IRQ를 사용한다. PIPE3 요청은 IRQ가 없으면 명시적으로 거부한다. 다른 구성에서는 세 번째 자원 오류를 전파한다. TCXO 쌍이 이 구성에 모두 없으면 두 값이 0이고 불완전한 쌍이나 32 이상 비트는 오류다. 다른 SoC에 이 패치를 일괄 적용하지 않는다. 트리거·USB 역할·PHY 레지스터·보호 온도 변경 없음. 빌드 디렉터리를 분리한다.


### WSL 별도 모듈 빌드 및 비교

WSL Ubuntu · SHA256 `cfaad12a9b3151b8466fff93727590616c44c43ac0bd3568c3c53b7480163467`

```bash
set -euo pipefail
umask 077
root=$PWD
top=$HOME/soc-project/linux510-out-base/r3-regdb-6eyv3jp4
src=$top/vendor-src
o=$top/build
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
test "$(git -C "$src" rev-parse HEAD)" = 3b6b9ca5103485746684be1921bc01c0c04c8420
p=$root/tools/boot-stabilization/exynos3830-usb2-resources.patch
echo "4e6c5b81ef98c6aa83f721bb485a7042f86197b34342f28c3b19e27fa0ac611d  $src/drivers/phy/samsung/phy-exynos-usbdrd.c
ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777  $o/.config
cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6  $o/Module.symvers
1e0b53d7715fa625366d38869438b4a53e30b700696f0815dc01b40b03dc2df6  $p" | sha256sum -c -
work=$(mktemp -d /tmp/e850-phy-XXXXXXXX)
echo "$work"
out=$work/build
new=$work/drivers/phy/samsung
mkdir -p "$new" "$out/arch/arm64"
cp -a "$o"/{.config,Module.symvers,include,scripts,Makefile} "$out/"
cp -a "$o/arch/arm64/include" "$out/arch/arm64/"
cp -a "$src"/drivers/phy/samsung/. "$new/"
printf '%s\n' 'obj-m += phy-exynos-usbdrd-super.o' 'phy-exynos-usbdrd-super-y := phy-exynos-usbdrd.o phy-exynos-usb3p1.o' > "$new/Makefile"
(cd "$work";git apply --unidiff-zero --check "$p";git apply --unidiff-zero "$p")
name=phy-exynos-usbdrd-super.ko
llvm-strip --strip-debug -o "$work/orig.ko" "$o/drivers/phy/samsung/$name"
echo "d6e0989396cf04d24a22e3b69a2e0d1c7d934146d8c544411a291cc4c5d12d62  $work/orig.ko" |sha256sum -c -
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$work/build.log" 2>&1 || { tail -18 "$work/build.log"|cut -c1-195;exit 1; }
grep -Ei 'WARN|error' "$work/build.log" || true
llvm-strip --strip-debug -o "$work/$name" "$new/$name"
for k in depends vermagic name alias license;do diff <(modinfo -F "$k" "$work/orig.ko"|sort) <(modinfo -F "$k" "$work/$name"|sort); done
for k in orig.ko "$name";do modprobe --dump-modversions "$work/$k"|sort > "$work/$k.versions";modprobe --show-exports "$work/$k" |sort > "$work/$k.exports";done
cmp "$work/orig.ko.exports" "$work/$name.exports"
wc -l "$work/"*.{versions,exports}
comm -13 "$work/orig.ko.versions" "$work/$name.versions"
sha256sum "$work/$name" "$new/phy-exynos-usbdrd.c"
wc -c "$work/$name"
```

### 실제 부팅 4418초의 상태

WSL Ubuntu · SHA256 `77528d3228506ba7e3f67465f51eb051040b4f23f90105db0144ebeaf5755fd3`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","test \"$(cat /sys/class/net/wlan0/carrier)\" = 1 && test \"$(cat /sys/block/mmcblk0boot1/force_ro)\" = 1 || exit 39;echo OBS=S:$(cut -d. -f1 /proc/uptime):$(systemctl is-system-running):$(cat /proc/sys/kernel/tainted):$(df -Pk /boot|awk 'END{print $4}');echo OBS=T:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=usb:$(cat /sys/class/udc/13600000.dwc3/current_speed):$(cat /sys/class/udc/13600000.dwc3/maximum_speed);echo OBS=sensor:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)","d=/sys/class/net/wlan0;echo OBS=W:$(cat $d/queues/tx-*/tx_timeout|awk '{s+=$1} END{print NR \":\" s}'):$(cat $d/queues/tx-8/tx_timeout);for f in tx_bytes tx_errors tx_dropped rx_bytes rx_errors;do echo OBS=$f:$(cat \"$d/statistics/$f\");done;echo OBS=carrier:$(cat \"$d/carrier_changes\");echo OBS=log:$(dmesg|grep -Ec 'NETDEV WATCHDOG|Internal error:|Unable to handle kernel|I/O error|Kernel panic|Bad page|rcu.*stall' || true);echo OBS=wifi:$(systemctl is-active e850-wifi e850-xfce@e850 e850-camera@e850|xargs|tr \" \" .)","for n in /sys/class/thermal/thermal_zone*;do echo OBS=z:$(cat \"$n/type\"):$(cat \"$n/policy\"):$(find \"$n\" -maxdepth 1 -name 'cdev[0-9]*' -type l|wc -l);done; for i in /sys/class/thermal/cooling_device*;do echo OBS=cd:$(cat \"$i/type\"|tr ' ' _):$(cat \"$i/cur_state\"):$(cat \"$i/max_state\");done;echo OBS=IRQ:$(grep -Ec 'phydrd-wakeup|usb2-phydrd-conn' /proc/interrupts);echo OBS=fault:$(systemctl --failed --no-legend|wc -l)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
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

### 메모리 기반 32 MiB 송신

WSL Ubuntu · SHA256 `f460079d72fa60bc94ddd82d2a18541e4b813ec6ea8c32f8e7a5c65324856440`

```bash
python3 -I - paced <<'PY'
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
import time,sys
test=r'''import sys,os,hashlib,time
from pathlib import Path as P
net=P('/sys/class/net/wlan0')
def read(f):return P(f).read_text().strip()
def guard():
 assert int(read('/sys/fs/ext4/mmcblk0p24/errors_count'))==0 and read('/proc/sys/kernel/tainted')=='12288'
 assert read(net/'carrier')=='1' and read(net/'operstate')=='up'
 assert read(net/'carrier_changes')=='1' and read(net/'statistics/tx_errors')=='0'
 assert read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status')=='suspended'
 assert not (P('/run/e850-camera/latest')).exists()
 z={read(t/'type').removesuffix('_THERMAL'):int(read(t/'temp')) for t in P('/sys/class/thermal').glob('thermal_zone*') if read(t/'mode')=='enabled'}
 assert set(z)=={'LITTLE0','LITTLE1','G3D'} and all(5000<=x<76000 and x!=10000 for x in z.values())
 q=[int(read(x)) for x in (net/'queues').glob('tx-*/tx_timeout')]
 assert len(q)==71 and sum(q)==0
 return max(z.values())
assert os.getuid()==1000 and hashlib.sha256(read('/proc/sys/kernel/random/boot_id').encode()).hexdigest()=='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
peak=guard()
drops=read(net/'statistics/tx_dropped')
start=time.monotonic()
for i in range(512):
 if i%8==0:
  peak=max(peak,guard())
  assert time.monotonic()-start<85
 t=time.monotonic()
 data=hashlib.shake_256(b'E850-WLAN'+i.to_bytes(4,'little')).digest(65536)
 assert sys.stdout.buffer.write(data)==65536
 sys.stdout.buffer.flush()
 time.sleep(max(0,0.0625-(time.monotonic()-t)))
peak=max(peak,guard())
print('OK',peak,round(time.monotonic()-start,3),drops,read(net/'statistics/tx_dropped'))
'''
compile(test,'paced','exec')
def expected():
 h=hashlib.sha256()
 for i in range(512):h.update(hashlib.shake_256(b'E850-WLAN'+i.to_bytes(4,'little')).digest(65536))
 return h.hexdigest()
n=32*1024**2
want=expected()
print('EXPECTED',n,want,flush=True)
t=time.monotonic()
res=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','Compression=no','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','-o','ConnectTimeout=8','e850','timeout 95 python3 -I -B -'],input=test.encode(),capture_output=True,timeout=108)
body,tail=res.stdout[:n],res.stdout[n:]
rec=dict(rc=res.returncode,elapsed=round(time.monotonic()-t,3),size=len(body),digest=hashlib.sha256(body).hexdigest(),stderr_bytes=len(res.stderr),sender=tail.decode('ascii','replace')[:72])
with tempfile.NamedTemporaryFile(prefix='e850-wlan-paced-',dir=P.home()/'.local/share/e850-evidence',delete=False) as f:f.write(json.dumps(rec,sort_keys=True).encode())
print(P(f.name).name,hashlib.sha256(P(f.name).read_bytes()).hexdigest(),rec)
if res.stderr:print('DIAGNOSTIC',res.stderr.decode('ascii','replace').splitlines()[-1][:129])
assert res.returncode==0 and not res.stderr and len(body)==n and rec['digest']==want and tail.startswith(b'OK ')
PY
```

### 냉각 장치 연결의 실제 심벌 링크 확인

WSL Ubuntu · SHA256 `8786a149dc53aa884ebfdfb65b3a7c08ee9efd83f373123261e83857e964a5b5`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","for t in /sys/class/thermal/thermal_zone*;do n=0;for c in \"$t\"/cdev[0-9]*;do if test -L \"$c\";then n=$((n+1));fi;done;echo OBS=z:$(cat \"$t/type\"):$(cat \"$t/policy\"):$n:$(readlink -f \"$t\");done;echo OBS=ref:$(cat /sys/class/net/wlan0/statistics/tx_dropped):$(cat /sys/class/net/wlan0/queues/tx-8/tx_timeout);echo OBS=temps:$(cat /sys/class/thermal/thermal_zone*/temp | xargs |tr ' ' .)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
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

### WSL 임시 부팅 파일과 ABI 전수 대조

WSL Ubuntu · SHA256 `e11a883bd83578d1400ac881ac90df6eb57faf509f82c115f4ea1d598e7530de`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,runpy,gzip,zlib,os,subprocess as sp,tempfile,json
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
d=P.home()/'.local/share/e850-evidence'
work=P('/tmp/e850-phy-BKSfRp65')
name='phy-exynos-usbdrd-super.ko'
prev=d/'e850-early-pair-ct54k0_e'
base=prev/'candidate'
old=(base/'trial-initramfs.cpio.gz').read_bytes()
assert sha(old)=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
r=runpy.run_path('tools/debian-rootfs/e850-fix-storage-initramfs.py')
before=r['parse'](gzip.decompress(old))
keys=[n for n,*_ in before if n.endswith('/'+name)]
key,=keys
f={x[0]:x[3] for x in before}
new=(work/name).read_bytes()
assert sha(new)=='9a4e5f1f00e0c971e207ac4f564563436b0529a789511ccd5f1f89a48bd1f758'
assert f[key]==(work/'orig.ko').read_bytes()
assert b'phy_exynos_usbdrd_super' in f['etc/stage1/base.plan']
assert f['bin/stage1-load']==P('initramfs/recovery-stage1/bin/stage1-load').read_bytes()
assert sha(f['e850-r3-core/core.sh'])=='dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c'
assert all(sha(f[key]).encode() not in b for b in f.values())
sym=(P.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/Module.symvers').read_text().splitlines()
known={(v.split()[0],v.split()[1]) for v in sym}
for m in (name,'orig.ko'):
 ver=[tuple(x.split()) for x in (work/(m+'.versions')).read_text().splitlines()]
 assert all(x in known for x in ver)
 print('ABI',m,len(ver))
raw=r['encode']([(n,t,s,new if n==key else b) for n,t,s,b in before])
after=r['parse'](raw)
assert len(before)==len(after)==131
for a,b in zip(before,after):
 if a[0]!=key:assert a==b
 else:
  meta=a[2].copy();meta[6]=len(new)
  assert b[:2]==a[:2] and b[2]==meta and b[3]==new
c=sp.run(['/usr/bin/pigz','-n','-11','-I','1','-p','2','-c'],input=raw,capture_output=True,check=True,timeout=180,env={'PATH':'/usr/bin:/bin'})
print('compressed',len(c.stdout))
assert not c.stderr and 0<len(c.stdout)<=len(old)==0x2a2f38
result=c.stdout.ljust(len(old),b'\0')
assert gzip.decompress(result)==raw==sp.check_output(['gzip','-dc'],input=result)
dest=P(tempfile.mkdtemp(prefix='e850-phy-ov-',dir=d))
idx=(prev/'target.json').read_bytes()
assert sha(idx)=='63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9'
mapping=json.loads(idx)
for n,h in list(mapping.items()):
 b=(base/n).read_bytes()
 assert sha(b)==h
 if n=='trial-initramfs.cpio.gz':b=result
 if n in ('boot-identity.json','trial-boot-plan.json'):
  for a,v in [(sha(old),sha(result)),('8a763079','%08x'%zlib.crc32(result))]:
   assert b.count(a.encode())==1
   b=b.replace(a.encode(),v.encode())
  json.loads(b)
 mapping[n]=sha(b)
 p=dest/'candidate'/n;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as w:assert w.write(b)==len(b)
 assert p.read_bytes()==b
print(dest.name,len(mapping),sha(result),'%08x'%zlib.crc32(result))
for n,b in [('original.json',idx),('target.json',json.dumps(mapping,sort_keys=True,indent=2).encode()),(name,new)]:
 with (dest/n).open('xb') as w:assert w.write(b)==len(b)
 print(n,sha((dest/n).read_bytes()))
PY
```

### 열 영역별 목표 장치와 임계점 대조

WSL Ubuntu · SHA256 `e0bfcd61c12a4fb35c0dd9298b966be9ad261fbb6aa197218eafcb3390d8a108`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","f=/sys/kernel/debug/ect/general_parameter; if test -r \"$f\";then timeout 6 awk '/NUM OF TABLE/{print \"OBS=count:\"$NF} /TABLE NAME/{i++;if(tolower($NF)~/pwr|coeff|dtm|volt.temp|asv|power|leak/)print \"OBS=table:\"$NF}END{print \"OBS=read:\"i; if(i==0)exit 2}' \"$f\";else echo OBS=NO_GEN_NODE;fi;echo OBS=temp:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .)","for z in /sys/class/thermal/thermal_zone*;do for c in \"$z\"/cdev[0-9]*;do test -L \"$c\" || continue;echo OBS=bind:$(cat \"$z/type\"):$(cat \"$c/type\"):$(cat \"${c}_trip_point\");done;done;echo OBS=e:$(cat /sys/fs/ext4/mmcblk0p24/errors_count):$(cat /proc/sys/kernel/tainted)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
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

### HDMI 시험 R38 패치와 기존 디스플레이 시험 대역

WSL Ubuntu · SHA256 `3d55d22591f571358a72480302e2219e82debcc8851a429cdddb004dce1dc4fa`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import shutil,tempfile,subprocess as sp,hashlib,zipfile,re,json,time,contextlib,io
D=P('tools/functional-acceptance')
U=P('/mnt/c/Users/Public')
patch=(D/'hdmi-framebuffer-snapshot.patch').resolve()
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(patch.read_bytes())=='76272378b4345bee9275f9e899a7d8196cc7a421692480491ad3eb6a16816049'
raw=(U/'e850-hdmi-bridge-20261214-114913-97f9fd.zip').read_bytes()
assert sha(raw)=='b376213d0cf50e24fa80289448b7573ee79028bf5ebe21132d2971ba83020c05'
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 assert z.testzip() is None
 log=z.read('worker.log')
 r=json.loads(re.search(rb'HDMI_RESULT (\{[^\n]+\})',log)[1])
 assert r['original_sha256']!=r['restored_sha256'] and r['memory_readback']=='PASS' and not r['bridge']['hpd_after']
 assert b'Framebuffer restore proof missing' in z.read('session.log')
with tempfile.TemporaryDirectory() as temp:
 root=P(temp);folder=root/D;folder.mkdir(parents=True)
 for n in ('bridge','offline','output'):
  f=D/('e850-hdmi-'+n+'.py');shutil.copyfile(f,folder/f.name)
 for flags in (['--check'],[]):
  sp.run(['git','apply','--unidiff-zero',*flags,str(patch)],cwd=root,check=True)
 test=(D/'test-hdmi-bridge-local.py').read_text()
 test=test.replace("P=pathlib.Path('/mnt/data');H=P/'hdmi-prepare'",f"P=pathlib.Path({str(U)!r});H=P;Q=pathlib.Path({str(folder)!r})").replace("load(P/'e850-hdmi-bridge.py')","load(Q/'e850-hdmi-bridge.py')").replace("off=(P/m.OFF)","off=(Q/m.OFF)")
 archive=U/'e850-r3-integration-20261209-134150-bf2663.zip'
 with zipfile.ZipFile(archive) as z:assert sha(z.read('build/installed-dtb.dts'))=='0048d07872043bbda7d7adf5de59c0466e7d19c3cf6a918d2628c3f224814f6d'
 test=test.replace("next((P/'hdmi-diag-input').glob('*integration*'))",repr(str(archive)))
 env={}
 exec(compile(test,'test-hdmi-bridge-local','exec'),env)
 assert env['o'].DISPLAY==env['load'](folder/'e850-hdmi-output.py').DISPLAY
 assert env['s'].count('restored=bytes(mm[off:off+n])')==1
 old=env['load'](D/'e850-hdmi-output.py').DISPLAY
 class Screen:
  def __init__(self,fail):self.reads=0;self.data=b'ABCD';self.fail=fail
  def __setitem__(self,k,b):self.data=b
  def __getitem__(self,k):
   self.reads+=1
   if self.reads==self.fail:self.data=b'ERR!'
   return self.data
 def pattern(src,num):
  ns=dict(time=time,hashlib=hashlib,need=env['m'].need)
  exec(src,ns)
  mm=Screen(num)
  with contextlib.redirect_stdout(io.StringIO()):
   out=ns['pattern_io'](mm,0,4,b'RGB!',lambda:None,hold=0)
  return out['original_sha256']==out['restored_sha256'],mm.reads
 assert pattern(old,4)==(False,4)
 for i in [0,4]:assert pattern(env['o'].DISPLAY,i)==(True,3)
 for i in [2,3]:
  try:pattern(env['o'].DISPLAY,i)
  except RuntimeError as e:assert ('pattern readback' if i==2 else 'restoration failed') in str(e)
  else:raise AssertionError(i)
 print('R38 OK',sha(env['code']))
PY
```

### ECT 판독 분기와 일반 매개변수 표 수 대조

WSL Ubuntu · SHA256 `6d773285c58f00fb0775a14e6236262a595c1452cfb553fe26839a65edcb9ae4`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","cd /sys/kernel/debug/ect; test -r header && test -r all_dump || exit 48; awk '/TOTAL SIZE/{s=$NF} /NUM OF HEADER/{n=$NF} /VERSION/{v=$NF} END{print \"OBS=ect:\"v\":\"s\":\"n; if(v!=\"000e\" || s<16 || s>307200 || n<1 || n>32) exit 49}' header","cd /sys/kernel/debug/ect; timeout 8 awk '/^\\[ECT\\]/{on=($0~/General-Parameter Information/);if(on)g++}on&&/NUM OF TABLE/{n=$NF}on&&/TABLE NAME/{i++;if(tolower($NF)~/pwr|coeff|dtm|volt.temp|asv|power|leak/) print \"OBS=table:\"$NF} END{print \"OBS=gen:\"g\":\"n\":\"i; if(g!=1||n!=i||n<1) exit 50}' all_dump;echo OBS=temps:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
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

### USB 자원 분기의 실제 C 함수와 대역 IRQ·DT

WSL Ubuntu · SHA256 `23baf0a39b527144dcb84c467b287c395a4d69f282248e09bb251fc09fe7096f`

```bash
python3 -I - <<'PY'
import subprocess as sp,hashlib,tempfile
from pathlib import Path as P
p=P('/tmp/e850-phy-BKSfRp65/drivers/phy/samsung/phy-exynos-usbdrd.c')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='1bc928897ae59c51389aca1b0d0aada70bb1f9c42abd9195d57c0b72929c408e'
s=p.read_text()
def chunk(start,end):
 i=s.index(start);return s[i:s.index(end,i)]
helpers=chunk('static bool exynos3830_usb2_resources(', 'static int exynos_usbdrd_phy_probe(')
irqs=chunk('phy_drd->irq_wakeup = platform_get_irq(pdev, 0);','res = platform_get_resource(pdev, IORESOURCE_MEM, 0);')
pipe=chunk('static int exynos_usbdrd_pipe3_vendor_set(', 'static int exynos_usbdrd_utmi_vendor_set(')
dt=P.home()/'.local/share/e850-evidence/e850-phy-ov-5bsi87eb/candidate/ov5647.dtb'
assert hashlib.sha256(dt.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af'
for name,v in [('interrupts','0 88 4 0 86 4'),('has_combo_phy','0'),('phy_version','301')]:
 assert sp.check_output(['fdtget','-tx',dt,'/phy@135d0000',name],text=True).strip()==v
assert b'pmu_offset_tcxobuf' not in dt.read_bytes() and b'pmu_mask_tcxobuf' not in dt.read_bytes()
code=r'''
#include <stdbool.h>
#include <stdint.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
typedef uint32_t u32;
struct device_node {int other,combo,count,ext,off,mask; u32 version,reg,bit;} dt;
struct exynos_usbdrd_phy {int irq_wakeup,irq_conn,usb3_irq_wakeup;};
struct device {struct device_node *of_node;} device={&dt};
static int vals[3]={1,2,-ENXIO},calls,requests,fail;
#define BIT(i) (1u<<(i))
#define of_machine_is_compatible(x) (!dt.other && !strcmp(x,"samsung,exynos3830"))
static int of_property_count_u32_elems(struct device_node *n,const char *k){
 if(!strcmp(k,"interrupts"))return n->count;
 if(!strcmp(k,"pmu_offset_tcxobuf"))return n->off;
 if(!strcmp(k,"pmu_mask_tcxobuf"))return n->mask;
 return -EINVAL;
}
static int of_property_read_bool(struct device_node *n,const char *k){
 return !strcmp(k,"interrupts-extended")?n->ext:of_property_count_u32_elems(n,k)>0;
}
static int of_property_read_u32(struct device_node *n,const char *k,u32 *v){
 if(!strcmp(k,"phy_version"))*v=n->version;
 else if(!strcmp(k,"has_combo_phy"))*v=n->combo;
 else if(!strcmp(k,"pmu_mask_tcxobuf"))*v=n->bit;
 else if(!strcmp(k,"pmu_offset_tcxobuf"))*v=n->reg;
 else return -EINVAL;
 return 0;
}
#define dev_err(...) ((void)0)
#define dev_info(...) ((void)0)
#define platform_get_irq(d,i) (calls++,vals[i])
#define irq_set_status_flags(i,...) assert((i)>0)
#define devm_request_irq(dev,i,...) (requests++, (i)==fail?-EBUSY:0)
#define irq_set_irq_wake(i,...) assert((i)>0)
#define enable_irq(i) assert((i)>0)
#define disable_irq_nosync(i) assert((i)>0)
#define phy_exynos_usb3p1_u3_rewa_enable(...) ((void)0)
#define phy_exynos_usb3p1_u3_rewa_disable(...) ((void)0)
''' +helpers+pipe+'''
int probe(struct exynos_usbdrd_phy *phy_drd){
 struct device *dev=&device;int ret;
 calls=requests=0;
 '''+irqs+'''
 return 0;
}
int main(void){
 struct exynos_usbdrd_phy d={0};
 u32 offset=123,mask=456;
 dt.version=0x301;dt.count=6;
 assert(probe(&d)==0 && calls==2 && requests==2);
 assert(exynos_usbdrd_pipe3_vendor_set(&d,1,0)==-EOPNOTSUPP);
 assert(exynos_usbdrd_pipe3_vendor_set(&d,0,1)==-EOPNOTSUPP);
 assert(!exynos_usbdrd_tcxobuf(&dt,&offset,&mask)&&offset==0&&mask==0);
 dt.mask=1;assert(exynos_usbdrd_tcxobuf(&dt,&offset,&mask)==-EINVAL);
 dt.mask=0;dt.off=1;assert(exynos_usbdrd_tcxobuf(&dt,&offset,&mask)==-EINVAL);
 dt.mask=2;assert(exynos_usbdrd_tcxobuf(&dt,&offset,&mask)==-EINVAL);
 dt.mask=1;dt.bit=32;assert(exynos_usbdrd_tcxobuf(&dt,&offset,&mask)==-EINVAL);
 dt.bit=31;dt.reg=1;assert(exynos_usbdrd_tcxobuf(&dt,&offset,&mask)==-EINVAL);
 dt.reg=4;assert(!exynos_usbdrd_tcxobuf(&dt,&offset,&mask)&&offset==4&&mask==0x80000000u);
 dt.combo=1;assert(probe(&d)==-ENXIO);dt.combo=0;
 dt.ext=1;assert(probe(&d)==-ENXIO);dt.ext=0;
 dt.other=1;assert(probe(&d)==-ENXIO);dt.other=0;
 dt.version=0x302;assert(probe(&d)==-ENXIO);dt.version=0x301;
 dt.count=9;
 for(int i=0;i<3;i++){
  vals[i]=-517;assert(probe(&d)==-517 && requests==i);
  vals[i]=i+1;fail=vals[i];assert(probe(&d)==-EBUSY && requests==i+1);fail=0;
 }
 assert(!probe(&d)&&requests==3);
 assert(!exynos_usbdrd_pipe3_vendor_set(&d,1,0));
 assert(!exynos_usbdrd_pipe3_vendor_set(&d,0,1));
}
'''
with tempfile.TemporaryDirectory() as d:
 bin=P(d)/'fixture'
 sp.run(['cc','-Wall','-Werror','-O2','-fsanitize=undefined','-fno-sanitize-recover=all','-x','c','-','-o',bin],input=code.encode(),check=True)
 sp.run([bin],check=True)
 print('PHY stub OK',hashlib.sha256(code.encode()).hexdigest())
PY
```

## 실측 결과와 수정 범위

- USB. 현재 기본본은 4418초에 high-speed로 연결됐고 필수 IRQ 2개가 등록됐다. 새 모듈은 별도 빌드와 WSL 대역만 통과했다. 추가 심벌 of_find_property, of_property_count_elems_of_size, of_machine_is_compatible은 해당 커널이 제공한다. 기존의 67개를 포함한 70개 CRC와 외부에 제공하는 12개 심벌을 대조했다. 두 IRQ, 없는 PIPE3, 지원되는 세 IRQ, 각 IRQ의 지연 및 실패, 다른 SoC와 조합, TCXO 쌍 불완전·초과 비트·정렬 및 유효 입력을 C 대역으로 실행했다. WSL e850-phy-ov-5bsi87eb의 20개 구성은 76°C 후보를 기반으로 하며 initramfs 안의 바이너리 1개만 변경했다. 두 명세에서 SHA256과 CRC32를 갱신했다. 기본 구성과 이미 보드에 있는 온도 후보는 변경하지 않았다.
- 네트워크. 32 MiB는 과거 [송신 정체](20261216-wlan-watchdog_KO.md)가 난 28391424 B보다 크다. 대용량 저장소 검색을 피하고 64 KiB 단위로 생성해 최대 1 MiB/s로 제한했다. 해시 일치, 보드 34.215초·PC 전체 37.159초, 최고 43°C, 71개 큐 시간 초과 0·드롭 1→1. 8번 큐를 멈추는 유량 제어가 당시 어떤 조건이었는지는 과거 기록만으로 알 수 없다. 큐 강제 재개나 시간 초과 상향은 적용하지 않았다.
- 열 관리. exynos_ect_probe가 먼저 ect_dump_init을 호출하고 이후 cal-if가 ect_parse_binary_header를 실행한다. debugfs의 개별 파일은 생성 시점의 block_handle에 의존한다. general_parameter 노드가 없어도 기존 all_dump의 파싱된 GEN 절에서 개수를 확인할 수 있다. 헤더 000e, 15584 B, 블록 7개, GEN 9개 중 이름에 pwr·coeff·dtm·volt.temp·asv·power·leak가 있는 표 0개다. DTM_PWR_Coeff가 없고 CPU 노드의 대체 계수도 없다. [기존 소스 분석](20261216-dm-ready_KO.md)과 실제 등록을 연결했다. CPU 두 영역은 thermal-cpufreq-0과 -1, GPU는 thermal-gpufreq-0에 각각 0~7번이 연결됐다. 각 장치 최대 상태 11·11·5, 정책 step_wise다. ECT의 첫 CPU 제한 76°C는 온도별 상한 표의 값이다. 실험 중단 76°C와 제어 주체가 다르다. 온도 급상승이나 임계점 강제 시험은 하지 않았다. 임의 계수를 입력하면 LITTLE0·1의 정적 전력표 생성에 실패할 수 있어 주파수 기반 냉각과 오류 감지를 유지한다.
- HDMI. [Linux v6.12 LT8912B 소스](https://github.com/torvalds/linux/blob/v6.12/drivers/gpu/drm/bridge/lontium-lt8912b.c#L374-L390)의 C1 bit7 판정과 동일하다. 과거 연결 시 00→3c는 모두 bit7이 0이었다. 실물 화면 출력은 확인됐으나 HPD가 낮았던 원인은 미확정이다. [R38 패치](../../tools/functional-acceptance/hdmi-framebuffer-snapshot.patch)는 복원 직후 비교하는 한 번의 읽기를 해시에도 사용한다. 과거 고정 파일은 보존하고 별도 복사본에만 패치를 적용하여 내장 코드와 최종 작업 코드까지 확인했다. 기존 전원 제어기에서 참조하는 원본에 덮어쓰지 않는다. 실제 화면과 콘솔을 다시 시험하지 않았다.

# VGA 첫 프레임 시작 순서와 독립 시험본

[실측 이전 기록](20261216-live-desktop_KO.md) 3f6166b, 저작권과 원본은 기존 [CIS 구성](20261216-ov5647-mode1_KO.md)과 동일하다. 개발 참고 포크의 11.10 절은 첫 오류 이후 같은 부팅에서 후속 프레임이 없을 수 있다고 기록했다. 두 오류의 원인이 같다고 단정하지 않는다. 실제 학생 보드는 mode worker 완료를 기다리고 MIPI 출력을 막았지만 VGA 표 마지막에서 센서 내부 스트림이 먼저 시작했다. [패치](../../tools/boot-stabilization/ov5647-vga-start.patch)는 VGA에만 대기를 유지하고 수신기 준비 후 standby 상태를 읽어 확인한다. VC0·VTS·링크 설정 후 0x0100을 마지막에 쓴다. 종료 시 링크를 닫은 뒤 대기로 돌린다. 시간 지연 추가나 오류 검출 해제는 없다. 아래 경로는 개발 이력 전용이며 최종 설치 명령이 아니다.

### VGA 수정분

WSL Ubuntu · SHA256 `4a649b6ca06c94325635374ceedce0685a9e63d70027491fc9d14c6f4c4778c3`

```bash
python3 -I - <<'PY'
from pathlib import Path
from difflib import unified_diff
import hashlib
src=Path('/tmp/e850-ovrate-TZqYsEL9')
p='drivers/media/platform/exynos/camera/sensor/module_framework/cis/is-cis-ov5647'
out=Path('tools/boot-stabilization/ov5647-vga-start.patch')
patch=''
for name,digest in [(p+'-setA.h','39a62303ceb44ff8ded1577838f309ebe105743b58d356510357ccc8240e1229'),(p+'.c','fcd55e0598bd34f0b796d0731d0361f4ed003c4f0ff30bbc85bcf52fc76cf6c8')]:
 raw=(src/name).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==digest
 s=t=raw.decode()
 if name.endswith('.h'):
  assert t.count('0x0100, 0x01, 0x1,')==4
  t=t.replace('0x0100, 0x01, 0x1,','OV5647_REG_SW_STANDBY, 0x00, 0x1, /* start after CSIS arm */',1)
 else:
  a=t.index('\t/*\n\t * The mode table leaves')
  b=t.index('\tret = ov5647_write(cis, OV5647_REG_MIPI_CTRL00',a)
  t=t[:a]+'\t/* VGA is still in standby. Keep the link parked for all modes. */\n'+t[b:]
  a=t.index('static int sensor_ov5647_cis_stream_on(')
  b=t.index('\t/* Continuous MIPI',a)
  t=t[:a]+t[a:b].replace('\tint ret = 0;', '''\tint ret = 0;
\tbool vga;
\tu8 state;''')+'''\tFIMC_BUG(!cis->cis_data);
\tvga = cis->cis_data->cur_width == 640 && cis->cis_data->cur_height == 480;
\tif (vga) {
\t\tret = ov5647_read(cis, OV5647_REG_SW_STANDBY, &state);
\t\tif (ret)
\t\t\treturn ret;
\t\tif (state & 1)
\t\t\treturn -EIO;
\t}

'''+t[b:]
  a=t.index('\tif (ret < 0)',t.index('\t/* Continuous MIPI'))
  t=t[:a]+'''\t/* Start the first full frame only after VC0, VTS and the link are ready. */
\tif (!ret && vga)
\t\tret = ov5647_write(cis, OV5647_REG_SW_STANDBY, 0x01);
'''+t[a:]
  a=t.index('\tif (ret < 0)',t.index('static int sensor_ov5647_cis_stream_off('))
  t=t[:a]+'''\tif (!ret && cis->cis_data->cur_width == 640 && cis->cis_data->cur_height == 480)
\t\tret = ov5647_write(cis, OV5647_REG_SW_STANDBY, 0x00);
'''+t[a:]
 patch+=''.join(unified_diff(s.splitlines(True),t.splitlines(True),'a/'+name,'b/'+name,n=0))
with out.open('x') as f:f.write(patch)
print(hashlib.sha256(out.read_bytes()).hexdigest())
PY
```

### 기존 CIS의 증분 빌드와 심볼 대조

WSL Ubuntu · SHA256 `161a2cbe9e7230d992340b84928d1fb790554e3ec952e6f56caee94e289e5e3a`

```bash
set -euo pipefail
umask 077
patch="$PWD/tools/boot-stabilization/ov5647-vga-start.patch"
echo "591ece96f371afd953f7cf2d3f23070c5a5d9cf64556e2e0e21cbe501aed4fc1  $patch" |sha256sum -c -
src=/tmp/e850-ovrate-TZqYsEL9
base="$HOME/soc-project/linux510-out-base/r3-residual-ov5647-xchoe938"
cam=drivers/media/platform/exynos/camera
cis=sensor/module_framework/cis
module=arch/arm64/boot/dts/exynos/board/erd/camera/module_ov5647.dtsi
root=$(mktemp -d /tmp/e850-firstframe-XXXXXXXX)
echo "$root"
m="$root/$cam"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
cd "$root"
mkdir -p "$m/$cis" "$(dirname "$module")" csi-candidate
cp -a "$src/build" .
cp -a "$src/$cam/$cis/." "$m/$cis/"
cp /tmp/e850-isp-front-i16d0uQH/ov5647-xchoe938/"$cam/Module.symvers" "$m/"
cp "$base/vendor-src/$module" "$module"
test -z "$(find "$m" -type l -print -quit)"
find "$m/$cis" -type f -name '*.cmd' -exec sed -i "s|$src/$cam/|$m/|g" {} +
echo "737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e  $src/csi-candidate/is-cis-ov5647.ko"|sha256sum -c -
git apply --unidiff-zero --check "$patch"
git apply --unidiff-zero "$patch"
if git apply --unidiff-zero --check "$patch" 2>/dev/null;then exit 1;fi
cd "$root"
make_opts=(-C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ -j2)
old="$HOME/soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/$cam/$cis"
incl=()
for suffix in '' /include /interface /hardware /hardware/api /vendor /sensor/csi /sensor/module_framework /vendor/mcd/preprocessor /ischain/is-v8_20_0 /vendor/default /vendor/default/v8_20_0 -pp; do
 if test ! -d "$base/vendor-src/$cam$suffix"; then echo "Original include absent: $suffix"; fi
 incl+=("-I$base/vendor-src/$cam$suffix")
done
head -1 "$old/.is-cis-ov5647.o.cmd" | tr ' ' '\n' | grep "^-I.*/$cam" |head -13 |sed "s|^-I.*/$cam|-I$base/vendor-src/$cam|" > csi-candidate/old-includes
printf '%s\n' "${incl[@]}" |cmp - csi-candidate/old-includes
make "${make_opts[@]}" M="$m/$cis" KBUILD_EXTRA_SYMBOLS="$m/Module.symvers" "subdir-ccflags-y=${incl[*]}" is-cis-ov5647.ko > csi-candidate/sensor-fixed.log 2>&1 || { tail -18 csi-candidate/sensor-fixed.log |cut -c1-190; exit 1; }
tail -9 csi-candidate/sensor-fixed.log
modprobe --dump-modversions "$old/is-cis-ov5647.ko" |sort > csi-candidate/old-cis.crc
modprobe --dump-modversions "$m/$cis/is-cis-ov5647.ko" |sort > csi-candidate/new-cis.crc
diff -u csi-candidate/{old,new}-cis.crc
grep -q 'CC .*is-cis-ov5647.o' csi-candidate/sensor-fixed.log
if grep -E 'warning:|error:' csi-candidate/sensor-fixed.log;then exit 1;fi
cmp "$base/build/.config" build/.config
cmp "$base/build/Module.symvers" build/Module.symvers
llvm-strip --strip-debug -o csi-candidate/is-cis-ov5647.ko "$m/$cis/is-cis-ov5647.ko"
for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
 test "$(modinfo -F "$field" "$old/is-cis-ov5647.ko")" = "$(modinfo -F "$field" csi-candidate/is-cis-ov5647.ko)"
done
modprobe --dump-modversions csi-candidate/is-cis-ov5647.ko|sort|cmp - csi-candidate/old-cis.crc

test "$(wc -l < csi-candidate/new-cis.crc)" -eq 18
modprobe --dump-modversions "$src/csi-candidate/is-cis-ov5647.ko"|sort|cmp - csi-candidate/new-cis.crc
sha256sum csi-candidate/is-cis-ov5647.ko "$m/$cis"/is-cis-ov5647{.c,-setA.h}
stat -c %s csi-candidate/is-cis-ov5647.ko
aarch64-linux-gnu-objcopy -O binary -j .note.gnu.build-id csi-candidate/is-cis-ov5647.ko /dev/stdout |sha256sum
```

### 실제 함수의 I2C 대역 시험

WSL Ubuntu · SHA256 `2f5166f172cb15ef60336cc88477f800bde4e3da0cf1087f1a87d7d86a28caec`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,tempfile,subprocess
p=P('/tmp/e850-firstframe-2jGTFJ1A/drivers/media/platform/exynos/camera/sensor/module_framework/cis')
src=(p/'is-cis-ov5647.c').read_text()
h=(p/'is-cis-ov5647.h').read_text()
hdr=(p/'is-cis-ov5647-setA.h').read_text().split('sensor_ov5647_setfile_A_640x480[] = {')[1]
assert '0x0100, 0x01' not in hdr.split('};')[0] and hdr.count('0x0100, 0x01')==3
assert hdr.split('};')[0].count('OV5647_REG_SW_STANDBY, 0x00')==1
stream=src[src.index('static int sensor_ov5647_cis_stream_on('):]
stream=stream[:stream.index('\n}',stream.index('static int sensor_ov5647_cis_stream_off('))+2]
code=r'''#include <assert.h>
#include <stdbool.h>
#include <errno.h>
typedef unsigned char u8;
struct data { int cur_width,cur_height,stream_on; };
struct is_cis { struct data *cis_data; };
struct v4l2_subdev { struct is_cis *cis; };
#define to_cis(d) ((d)->cis)
#define FIMC_BUG(x) assert(!(x))
#define probe_info(...)
#define sensor_ov5647_cis_log_status(d) ((void)0)
static int r[10],v[10],n,fail,active;
static int ov5647_write(struct is_cis *c,int reg,u8 val) {
 assert(n<10);r[n]=reg;v[n]=val;return ++n==fail?-EREMOTEIO:0;
}
static int ov5647_read(struct is_cis *c,int reg,u8 *val) {
 assert(reg==0x100);*val=active;return ++n==fail?-EREMOTEIO:0;
}
'''+h[h.index('#define OV5647_CHIP_ID'):h.index('/* Default')]+stream+r'''
int main(void){
 struct data d={640,480,0};struct is_cis c={&d};struct v4l2_subdev s={&c};
 for(fail=1;fail<=5;fail++){n=0;assert(sensor_ov5647_cis_stream_on(&s)==-EREMOTEIO && n==fail && !d.stream_on);}
 n=fail=0;active=1;assert(sensor_ov5647_cis_stream_on(&s)==-EIO && n==1 && !d.stream_on);
 active=n=0;assert(!sensor_ov5647_cis_stream_on(&s) && n==5 && d.stream_on);
 assert(r[1]==0x4800 && v[1]==4 && r[2]==0x4202 && !v[2] && r[3]==0x300d && !v[3] && r[4]==0x100 && v[4]==1);
 for(fail=1;fail<=4;fail++){n=0;assert(sensor_ov5647_cis_stream_off(&s)==-EREMOTEIO && n==fail && d.stream_on);}
 n=fail=0;assert(!sensor_ov5647_cis_stream_off(&s) && n==4 && !d.stream_on && r[3]==0x100 && !v[3]);
 d.cur_width=1296;d.cur_height=972;n=0;assert(!sensor_ov5647_cis_stream_on(&s) && n==3);
 n=0;assert(!sensor_ov5647_cis_stream_off(&s) && n==3);
}
'''
with tempfile.TemporaryDirectory() as t:
 f=P(t)/'test'
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-','-o',f],input=code.encode(),check=True)
 subprocess.run([f],check=True)
print('ORDER_OK modes=2 faults=10')
PY
```

### 기동본 식별과 대기 확인

WSL Ubuntu · SHA256 `56888df4899c95b7509814d8a92cb044ede1a8b899a332c4e0bb96ac49e0d7ab`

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
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["for f in /opt/e850-isp-4225e64c/* /etc/systemd/system/e850-platform.service;do echo OBS=FILE:$(basename \"$f\"):$(stat -c %s \"$f\"):$(sha256sum \"$f\"|cut -c1-64);done","echo OBS=STATE:$(systemctl is-system-running || true);systemctl list-units --failed --no-legend --no-pager|sed -En \"s/.* (e850-[A-Za-z0-9@.-]+) .*/OBS=FAILED:\\1/p\";echo OBS=IDLE:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status):$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .)","echo OBS=ROOT:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=WHO:$(who|wc -l);echo OBS=NET:$(cat /sys/class/net/wlan0/carrier);echo OBS=JOBS:$(systemctl list-jobs --no-legend --no-pager|wc -l);echo OBS=MOD:$(wc -l </proc/modules);echo OBS=EMUL:$(cat /sys/kernel/debug/exynos-thermal/emul_call);echo OBS=INHIBIT:$(systemd-inhibit --list --no-legend --no-pager|wc -l)"]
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

### R170 수정 후 시험용 플랫폼과 HDMI의 임시 선택

WSL Ubuntu · SHA256 `11ca5c6f280b802c47fc0d79bb545d472b060574f89e76ca34860a8a5c6f92a5`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import runpy,gzip,hashlib,zlib,tempfile,subprocess as sp,os
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def check(p,h):
 b=p.read_bytes();assert sha(b)==h
 return b
d=P.home()/'.local/share/e850-evidence'
a=check(d/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz','41d7abe4ef1a0d2b9c9d0de5ea2e8b98da5fd746e87d77fc268cf3fe2e7fcab2')
unit=check(d/'e850-isp-current-73jfogef/unit.txt','b8c44dc524ae15502e3fb5ff8ecc1be69168e59c84c830c21c6bf6a6f9514294').split(b'\n',1)[1]
assert sha(unit)=='ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2'
assert unit.count(b'/opt/e850-platform/startup.py')==1
trial=unit.replace(b'/opt/e850-platform/startup.py',b'/opt/e850-ov-4796ad7d/platform/startup.py')
import json,ast
active=d/'e850-isp-current-73jfogef'
cand=d/'e850-inactive-ov-front-akh5f5vz'
plan=json.loads(check(active/'startup-plan.json','422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16'))
temp=P('/tmp/e850-temp-dnr86irx')
hd=check(temp/'v2','cc3f343017416348b1e5269202f3b96228692c8f0e9cb1989d47bc16d035b03d').decode()
previous=ast.literal_eval(hd.split('    expected=',1)[1].splitlines()[0])
assert 'is-cis-ov5647.ko' in previous
pkg=dict(previous)
def update(key,b):pkg[key]=[len(b),sha(b)]
update('e850-platform.service',trial)
cis=check(P('/tmp/e850-firstframe-2jGTFJ1A/csi-candidate/is-cis-ov5647.ko'),'4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde')
for n,k in [('fimc_is','fimc-is.ko'),('is_cis_ov5647','is-cis-ov5647.ko')]:
 item,=[x for x in plan['modules'] if x['name']==n]
 item.update(path=k,local=True,bytes=pkg[k][0],sha256=pkg[k][1])
def encodeplan():return (json.dumps(plan,sort_keys=True,indent=2)+'\n').encode()
assert sha(encodeplan())==previous['startup-plan.json'][1]
item.update(bytes=len(cis),sha256=sha(cis))
update(k,cis)
update('startup-plan.json',encodeplan())
del pkg['ov5647.dtb'],pkg['initramfs.cpio.gz']
assert len(pkg)==7
hd=hd.replace('e850-isp-4225e64c','e850-ov-4796ad7d/platform').replace(repr(previous),repr(pkg))
assert '    expected='+repr(pkg) in hd and '55000' not in hd
compile(hd,'hdmi','exec')
base=P('tools/debian-rootfs/e850-fix-storage-initramfs.py')
check(base,'14c35f348390aa486be907226ea20756f0be6603ec7d66ae56dfd8389f95a6b0')
m=runpy.run_path(str(base))
rows=m['parse'](gzip.decompress(a))
members={n:b for n,r,f,b in rows}
name='bin/stage1-storage'
old=members[name]
anchor=b'log "Handing PID1 to /sbin/init (systemd)"'
assert old.count(anchor)==1 and old.index(b'mount -o move')<old.index(anchor)
block=r'''# Single-boot OV trial. The ordinary initramfs never selects this unit.
isp_match() {
    [ -f "$1" ] && [ ! -L "$1" ] &&
    [ "$("$BB" readlink -f "$1")" = "$1" ] &&
    [ "$("$BB" sha256sum "$1" | "$BB" cut -d ' ' -f1)" = "$2" ]
}
isp_unit() {
    root="$NR/opt/e850-ov-4796ad7d"
    [ "$("$BB" stat -c '%u:%g:%a' "$root")" = 0:0:700 ] || return 1
    dir="$root/platform"
    hdmi="$NR/opt/e850-hdmi-init/startup.py"
    isp_match "$hdmi" 5076b72bdf1780bfb0bc6fc22e236fd5b70f66ecc5f77637ebf4db2ce992fe3e || return 1
    isp_match "$root/hdmi.py" @HD@ || return 1
    dest="$NR/etc/systemd/system/e850-platform.service"
    [ "$("$BB" stat -c '%u:%g:%a' "$dir")" = 0:0:700 ] || return 1
    isp_match "$dest" ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2 || return 1
    isp_match "$dir/e850-platform.service" @UNIT@ || return 1
    isp_match "$dir/startup.py" f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee || return 1
    isp_match "$dir/startup-plan.json" 02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b || return 1
    isp_match "$dir/fimc-is.ko" 4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b || return 1
    isp_match "$dir/is-cis-ov5647.ko" 737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e || return 1
    isp_match "$dir/snapshot.ko" bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a || return 1
    "$BB" cmp "$dir/authorized" "$NR/opt/e850-platform/authorized" || return 1
    "$BB" mount -o bind "$dir/e850-platform.service" "$dest" || return 1
    if ! "$BB" mount -o bind "$root/hdmi.py" "$hdmi"; then
        "$BB" umount "$dest" || { log "OV trial rollback failed"; exit 1; }
        return 1
    fi
}
if isp_unit; then
    log "OV5647 trial unit selected 4796ad7d"
else
    log "OV5647 trial selection failed, saved unit retained"
fi
'''.replace('@UNIT@',sha(trial))
for key in ['startup-plan.json','is-cis-ov5647.ko']:
 assert block.count(previous[key][1])==1
 block=block.replace(previous[key][1],pkg[key][1])
block=block.replace('f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee',pkg['startup.py'][1]).replace('@HD@',sha(hd.encode()))
assert all(v[1] in block for k,v in pkg.items() if k!='authorized')
new=old.replace(anchor,block.encode()+anchor)
with tempfile.TemporaryDirectory() as tmp:
 t=P(tmp);bb=t/'busybox';bb.write_bytes(members['bin/busybox']);bb.chmod(0o700)
 shell=['qemu-aarch64-static',str(bb),'sh']
 sp.run(shell+['-n'],input=new,check=True)
 ls=sp.check_output(shell[:2]+['--list']).splitlines()
 assert all(n in ls for n in b'cut mount umount readlink stat cmp sha256sum'.split())
 assert b'/bin/stage1-usb --setup-only' in new
 test=t/'unit';test.write_bytes(trial)
 script=block.split('isp_unit()')[0]+r'''
isp_match "$1" "$2" || exit 1
if isp_match "$1" bad; then exit 2; fi
if isp_match "$3" "$2"; then exit 3; fi
'''
 link=t/'link';link.symlink_to(test)
 # The emulated shell cannot exec another arm64 process without binfmt.
 shim='BB=bb\nbb() { qemu-aarch64-static "'+str(bb)+'" "$@"; }\n'
 sp.run(['sh','-c',shim+script,'sh',test,sha(trial),link],check=True)
raw=m['encode']([(n,r,f,new if n==name else b) for n,r,f,b in rows])
fixed=gzip.compress(raw,compresslevel=9,mtime=0)
assert len(fixed)<=0x300000
after=m['parse'](gzip.decompress(fixed))
for (n,r,f,b),v in zip(rows,after,strict=True):
 if n==name:
  f=f.copy();f[6]=len(new);b=new
 assert (n,r,f,b)==v,n
assert fixed!=a and [n for (n,r,f,b),v in zip(rows,after,strict=True) if b!=v[3]]==['bin/stage1-storage']
assert dict((n,b) for n,r,f,b in after)['bin/stage1-storage'].count(block.encode())==1
print('CPIO',len(rows),len(fixed),hex(len(fixed)),sha(fixed),'%08x'%zlib.crc32(fixed))
print('UNIT',len(trial),sha(trial))
out=P(tempfile.mkdtemp(dir=d,prefix='e850-vga-'))
(out/'manifest.json').write_text(json.dumps(pkg,sort_keys=True))
print(pkg['startup-plan.json'],sha(hd.encode()))
for key,data in [('e850-platform.service',trial),('initramfs.cpio.gz',fixed),('hdmi.py',hd.encode()),('startup-plan.json',encodeplan()),('is-cis-ov5647.ko',cis)]:
 with (out/key).open('xb') as f:f.write(data)
 assert (out/key).read_bytes()==data
print(out)
PY
```

### 변경 파일만 SSH로 RAM 전송

WSL Ubuntu · SHA256 `6df31f0e612bd005064ca7072fbd62f7603cd990bb760ff9bbd4f7c86f922eaf`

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
import json,sys,hashlib
from pathlib import Path as P
def sha(b):return hashlib.sha256(b).hexdigest()
d=P.home()/'.local/share/e850-evidence/e850-vga-txg9pzwh'
raw=(d/'manifest.json').read_bytes()
assert sha(raw)=='ed7ab4a274f087c752a63b3a2e19f9f2d06bdf371d6ad99edd4e89c972703bdc'
pkg=json.loads(raw)
files={'platform/'+k:v for k,v in pkg.items() if k!='authorized'}
files.update({'hdmi.py':[27508,'5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7'],'initramfs.cpio.gz':[2769042,'5b69e5dd146f52c405d327b10035fcc0680a59db64156d6980f8835e3036e628'],'ov5647.dtb':[161412,'e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb']})
ram='/dev/shm/e850-vga-txg9pzwh'
cur='/opt/e850-isp-4225e64c'
dst='/opt/e850-ov-4796ad7d'
sources={k:(cur if (k.startswith('platform/') and P(k).name in ['startup.py','snapshot.ko','fimc-is.ko']) or k=='ov5647.dtb' else ram)+'/'+P(k).name for k in files}

boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; mkdir -m 700 '+ram+'; cd '+ram+'; '
blob=b''
for k,(n,h) in files.items():
 if sources[k].startswith(ram+'/'):
  b=(d/P(k).name).read_bytes()
  assert sha(b)==h and len(b)==n
  blob+=b
  cmd+=f'head -c {n} > {P(k).name}; test "$(sha256sum {P(k).name}|cut -c1-64)" = {h}; '
cmd+='echo STAGED_RAM'
s.run(['sh','-n','-c',cmd],check=True)
print(len(blob),sha(blob))
if sys.argv[1]=='send':print(ssh(cmd,blob))
PY
```

### 새 오류와 기동 상태 모의 시험

WSL Ubuntu · SHA256 `c1f062c938eb4c89027a4196cfd5f698b84fc5c393387a3eec4f698b650b3a03`

```bash
python3 -I - pair dry <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='a1fc239ef777'
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import json,sys,hashlib
from pathlib import Path as P
def sha(b):return hashlib.sha256(b).hexdigest()
d=P.home()/'.local/share/e850-evidence/e850-vga-txg9pzwh'
raw=(d/'manifest.json').read_bytes()
assert sha(raw)=='ed7ab4a274f087c752a63b3a2e19f9f2d06bdf371d6ad99edd4e89c972703bdc'
pkg=json.loads(raw)
files={'platform/'+k:v for k,v in pkg.items() if k!='authorized'}
files.update({'hdmi.py':[27508,'5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7'],'initramfs.cpio.gz':[2769042,'5b69e5dd146f52c405d327b10035fcc0680a59db64156d6980f8835e3036e628'],'ov5647.dtb':[161412,'e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb']})
ram='/dev/shm/e850-vga-txg9pzwh'
cur='/opt/e850-isp-4225e64c'
dst='/opt/e850-ov-4796ad7d'
sources={k:(cur if (k.startswith('platform/') and P(k).name in ['startup.py','snapshot.ko','fimc-is.ko']) or k=='ov5647.dtb' else ram)+'/'+P(k).name for k in files}

stage=P('tools/boot-stabilization/e850-isp-stage.py').read_text()
assert sha(stage.encode())=='48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'
stage=stage[:stage.index('dst=P(')]+'dst=P('+repr(dst)+')\ntmp=P('+repr(ram)+')\nfiles='+repr(files)+'\nsources='+repr(sources)+'\n'+r'''
def health():
 allowed={'e850-'+n+'.service' for n in ['wifi','isp-find-c7b42f7b00ba','isp-find-d9e4fff6bda7','ov-display-2e3c214fe18f','ov-display-3224a9ec4166','ov-display-84a2d12bdbb7','ov-display-dc2ac3627b4d']}
 fail=s.check_output(['systemctl','list-units','--failed','--plain','--no-legend','--no-pager'],text=True,timeout=6)
 need({x.split()[0] for x in fail.splitlines()}==allowed,'failed units')
 for u in ['e850-platform','e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850']:
  need(s.check_output(['systemctl','is-active',u],text=True,timeout=6).strip()=='active',u)
 need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status')=='suspended' and read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor')
 need(read('/sys/class/net/wlan0/carrier')=='1','network')
 return True
'''+stage[stage.index('def verify():'):]
def change(a,b):
 global stage
 assert stage.count(a)==1,a
 stage=stage.replace(a,b)
change('a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a',boot)
change("s.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running'","health()")
change("files['startup.py']","files['platform/startup.py']")
change("'ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2',511","'fa3586f4a672d01caef7f191de43b81841cf11f78591bf6fbe5113373076a4bf',515")
change(" ops=runpy.run_path", """ checked(P('/opt/e850-hdmi-init/startup.py'),'5076b72bdf1780bfb0bc6fc22e236fd5b70f66ecc5f77637ebf4db2ce992fe3e',P('/opt/e850-hdmi-init/startup.py').stat().st_size)
 need(sha(P('/usr/local/libexec/e850-wlan-boot.py').read_bytes())=='07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074','wlan')
 ops=runpy.run_path""")
change('checked(tmp/k,h,n)','checked(P(sources[k]),h,n)')
change(' dst.mkdir(mode=0o700)'," dst.mkdir(mode=0o700)\n (dst/'platform').mkdir(mode=0o700)")
change("syncdir(dst);syncdir(dst.parent)","syncdir(dst/'platform');syncdir(dst);syncdir(dst.parent)")
for k in ['startup.py','fimc-is.ko','is-cis-ov5647.ko']:
 change("dst/'"+k+"'","dst/'platform/"+k+"'")
change("write('authorized',auth);syncdir(dst)","write('platform/authorized',auth);syncdir(dst/'platform')")
change("set(p.name for p in dst.iterdir())==set(files)|{'authorized'}","{str(p.relative_to(dst)) for p in dst.rglob('*')}==set(files)|{'platform','platform/authorized'}")
compile(stage,'stage','exec')


from unittest.mock import patch
import types,ast
src=stage[stage.index('def health'):stage.index('def verify')]
failed=next(n for n in ast.walk(ast.parse(src)) if isinstance(n,ast.List) and len(n.elts)==7 and n.elts[0].value=="wifi")
known='\n'.join('e850-'+x.value+'.service failed' for x in failed.elts)
for i in range(4):
 def call(args,**kw):
  if args[1]=='list-units':return known+('\nunknown.service failed' if i==1 else '')
  return 'failed' if i==2 else 'active'
 g=dict(s=types.SimpleNamespace(check_output=call),read=lambda p:'suspended' if p.endswith('status') else '0' if p.endswith('usage') or i==3 else '1',need=lambda a,b: a or (_ for _ in ()).throw(ValueError(b)))
 exec(src,g)
 try:g['health']()
 except ValueError:assert i
 else:assert not i
for t in ['files[\'platform/startup.py\']','new=runpy.run_path(str(dst/\'platform/startup.py\'))',"write('platform/authorized',auth)",'checked(P(sources[k]),h,n)']:assert t in stage
for b in [[],['is-cis-ov5647.ko'],['bin/stage1-storage','bin/other']]:assert b!=['bin/stage1-storage']
print('health positive, 3 negative and CPIO mismatch fixtures')
PY
```

### ACM 별도 설치

WSL Ubuntu · SHA256 `4f9891895894e82f84881747c7cdcf9662868268002cff1929378a60d581ee00`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='a1fc239ef777'
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import json,sys,hashlib
from pathlib import Path as P
def sha(b):return hashlib.sha256(b).hexdigest()
d=P.home()/'.local/share/e850-evidence/e850-vga-txg9pzwh'
raw=(d/'manifest.json').read_bytes()
assert sha(raw)=='ed7ab4a274f087c752a63b3a2e19f9f2d06bdf371d6ad99edd4e89c972703bdc'
pkg=json.loads(raw)
files={'platform/'+k:v for k,v in pkg.items() if k!='authorized'}
files.update({'hdmi.py':[27508,'5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7'],'initramfs.cpio.gz':[2769042,'5b69e5dd146f52c405d327b10035fcc0680a59db64156d6980f8835e3036e628'],'ov5647.dtb':[161412,'e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb']})
ram='/dev/shm/e850-vga-txg9pzwh'
cur='/opt/e850-isp-4225e64c'
dst='/opt/e850-ov-4796ad7d'
sources={k:(cur if (k.startswith('platform/') and P(k).name in ['startup.py','snapshot.ko','fimc-is.ko']) or k=='ov5647.dtb' else ram)+'/'+P(k).name for k in files}

stage=P('tools/boot-stabilization/e850-isp-stage.py').read_text()
assert sha(stage.encode())=='48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'
stage=stage[:stage.index('dst=P(')]+'dst=P('+repr(dst)+')\ntmp=P('+repr(ram)+')\nfiles='+repr(files)+'\nsources='+repr(sources)+'\n'+r'''
def health():
 allowed={'e850-'+n+'.service' for n in ['wifi','isp-find-c7b42f7b00ba','isp-find-d9e4fff6bda7','ov-display-2e3c214fe18f','ov-display-3224a9ec4166','ov-display-84a2d12bdbb7','ov-display-dc2ac3627b4d']}
 fail=s.check_output(['systemctl','list-units','--failed','--plain','--no-legend','--no-pager'],text=True,timeout=6)
 need({x.split()[0] for x in fail.splitlines()}==allowed,'failed units')
 for u in ['e850-platform','e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850']:
  need(s.check_output(['systemctl','is-active',u],text=True,timeout=6).strip()=='active',u)
 need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status')=='suspended' and read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor')
 need(read('/sys/class/net/wlan0/carrier')=='1','network')
 return True
'''+stage[stage.index('def verify():'):]
def change(a,b):
 global stage
 assert stage.count(a)==1,a
 stage=stage.replace(a,b)
change('a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a',boot)
change("s.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running'","health()")
change("files['startup.py']","files['platform/startup.py']")
change("'ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2',511","'fa3586f4a672d01caef7f191de43b81841cf11f78591bf6fbe5113373076a4bf',515")
change(" ops=runpy.run_path", """ checked(P('/opt/e850-hdmi-init/startup.py'),'5076b72bdf1780bfb0bc6fc22e236fd5b70f66ecc5f77637ebf4db2ce992fe3e',P('/opt/e850-hdmi-init/startup.py').stat().st_size)
 need(sha(P('/usr/local/libexec/e850-wlan-boot.py').read_bytes())=='07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074','wlan')
 ops=runpy.run_path""")
change('checked(tmp/k,h,n)','checked(P(sources[k]),h,n)')
change(' dst.mkdir(mode=0o700)'," dst.mkdir(mode=0o700)\n (dst/'platform').mkdir(mode=0o700)")
change("syncdir(dst);syncdir(dst.parent)","syncdir(dst/'platform');syncdir(dst);syncdir(dst.parent)")
for k in ['startup.py','fimc-is.ko','is-cis-ov5647.ko']:
 change("dst/'"+k+"'","dst/'platform/"+k+"'")
change("write('authorized',auth);syncdir(dst)","write('platform/authorized',auth);syncdir(dst/'platform')")
change("set(p.name for p in dst.iterdir())==set(files)|{'authorized'}","{str(p.relative_to(dst)) for p in dst.rglob('*')}==set(files)|{'platform','platform/authorized'}")
compile(stage,'stage','exec')

import base64,gzip
raw=stage.encode()
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
src='/run/e850-vga-'+token+'/install.py'
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {sha(raw)} && systemd-run --unit=e850-vga-{token} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I {src}")
print('target',token,sha(raw))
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

### 설치 결과 확인

WSL Ubuntu · SHA256 `79cd43f919384da1fb825af2f74c1566201279870d2aeaee7f0e245e246a43a7`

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
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-vga-a1fc239ef777 -o cat --no-pager|grep -E '^ISP_ROOT|^STAGE_STOP|Error|^TMU'|tail -6|cut -c1-120|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show e850-vga-a1fc239ef777 -p ExecMainStatus --value);if test -f /opt/e850-ov-4796ad7d/platform/authorized;then echo OBS=STAGED;fi"]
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

### 실제 부팅 기록의 정상과 오류 재생

WSL Ubuntu · SHA256 `c6c256806ebc0f0acd08fa4c8b999c5affa6b938d861d097a200a1e66ca7d3b2`

```bash
python3 -I - pair dry <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='f0ac081949fb'
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '

from pathlib import Path as P
import hashlib,sys
pr=P('tools/boot-stabilization/e850-isp-trial-reboot.py').read_text()
assert hashlib.sha256(pr.encode()).hexdigest()=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
def change(a,b):
 global pr
 assert pr.count(a)==1,a
 pr=pr.replace(a,b)
change("need(os.isatty(0) and os.isatty(1),'tty')","need(os.getppid()==1 and os.geteuid()==0,'systemd')")
change('/dev/shm/e850-isp-064c312a5d5fbae2ca/stage.py','/run/e850-vga-a1fc239ef777/install.py')
change('48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424','e25b3e7cbb7f62ff06336538e445fbfb3e04ecb4fb49c8c0e2239a8e3eb89c66')
change("g['owned'](dst)", """g['owned'](dst)
 g['owned'](dst/'platform')
 g['owned'](dst/'platform/authorized')
 need({str(p.relative_to(dst)) for p in dst.rglob('*')}==set(g['files'])|{'platform','platform/authorized'},'inventory')
 need(sha(P('/usr/local/libexec/e850-debug-kinfo.py').read_bytes())=='dd4b6981ad2fc19fd14c7b38cdf63b495aea1c13e7e6fb229970d48112518646','kinfo id')""")
change("dst/'authorized'","dst/'platform/authorized'")
change("report(session_check(sys.argv[4],os.ttyname(0),sudo_terminals(),cmd('who')))","""need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other session')
  need(g['health'](),'dependency')
  for p in P('/proc').iterdir():
   if not p.name.isdigit():continue
   try:
    for fd in (p/'fd').iterdir():
     try:name=os.readlink(fd)
     except FileNotFoundError:continue
     need(not re.match(r'/dev/(video[0-9]+|media[0-9]+|dma_heap/)',name),'camera open')
   except (FileNotFoundError,ProcessLookupError):continue""")
change("cmd('systemctl','is-system-running')=='running'","cmd('systemctl','is-system-running').strip()=='running'" if False else "g['health']()")
change("g['health']() and read('/sys/class/udc","read('/sys/class/udc")
change('bf211e4108c5d2af10faf1ead4a1d442a4ea97a4fcf3b2f13cfc67153f6b9850','5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3')
change(" fd=os.open('/dev/kmsg'", """ history=P('/run/e850-ov-display-dc2ac3627b4d/kernel.kmsg').read_bytes()
 need(len(history)==347004 and sha(history)=='1d5c85a0be5627625c113944120cf2da345fc7b145709968667ee45158cc661a' and history.startswith(prefix),'history')
 fd=os.open('/dev/kmsg'""")
pr=pr.replace('2688','4085')
change('5e0299b48287db07ad4a22f48b5773f30ff03f84dae14de2530ab30eb3ed275e','f8a05fc49cbae5b90463e4f3d4d311537f12a6701809f37a20a739b7b33724a0')
change("   last=seq",r"""   if seq>4085:
    need(not re.search(r'ext4-fs error|I/O error|itmon.*(?:error|timeout)|sysmmu.*fault|CSIS.*(?:overlapped|Lost|error)|NDONE|DTP detected|DMA.*ownership|power supply.*fail',txt,re.I),'new fault '+str(seq))
   last=seq""")
change(" report('ORDERLY_REBOOT_REQUEST '", """ if sys.argv[1]=='check':
  report('PREBOOT_CHECK_OK '+str(last));return
 need(sys.argv[1]=='restart' and sys.argv[2]=='4796ad7d','mode')
 report('ORDERLY_REBOOT_REQUEST '""")
compile(pr,'boot','exec')
from pathlib import Path
import runpy,re,hashlib
d=Path.home()/'.local/share/e850-evidence'
a=(d/'e850-ov-gui-w461butj/kernel.kmsg').read_bytes()
b=(d/'e850-xfce-live-hbancr8m/after.kmsg').read_bytes()
def entries(b):
 return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
rows=entries(a)
for log in [b,(d/'e850-xfce-live-2laz4o0n/after.kmsg').read_bytes(),(d/'e850-xfce-live-ut1rcslb/after.kmsg').read_bytes()]:
 for x in [v for part in log.split(b'!EPIPE\n') for v in entries(part)]:
  n=int(x.split(b',',2)[1])
  if n<len(rows):assert rows[n]==x
  else:assert n==len(rows);rows.append(x)

import types
hist=b''.join(rows)[:347004]
assert hashlib.sha256(hist).hexdigest()=='1d5c85a0be5627625c113944120cf2da345fc7b145709968667ee45158cc661a'
assert pr.count('systemctl\',\'reboot')==1
assert pr.index("sys.argv[1]=='check'")<pr.index("sys.argv[1]=='restart'")<pr.index("s.run(['systemctl','reboot']")
src=pr[pr.index(' def drain():'):pr.index('\n drain()')]
scope={'__name__':'check'}
exec(pr[:pr.index("if __name__")],scope)
exec('def fixture():\n last=None\n fd=1\n'+src+'\n drain()\n return last',scope)
plan=json.loads((d/'e850-vga-txg9pzwh/startup-plan.json').read_text())
scope['ops']={k:re.compile(plan[k.lower()],re.I) for k in ['FAULT','BENIGN']}
for expected,case in [(True,rows[3800:]),(False,rows[4086:]),(False,rows[4083:4084]+rows[4085:]),(False,rows[4085:]+[b'3,4086,1234,-;CSIS Lost start interrupt\n']),(False,rows[4085:]+[b'3,4086,1234,-;I/O error\n'])]:
 it=iter(case)
 def rd(*a):
  r=next(it,None)
  if r is None:raise BlockingIOError()
  return r
 scope['os']=types.SimpleNamespace(read=rd)
 try:assert scope['fixture']()==4085
 except RuntimeError as e:print(str(e));assert not expected
 else:assert expected
print('DRAIN OK')
PY
```

### 기동 전 검사 전용 실행

WSL Ubuntu · SHA256 `d3d0e1899266865d4d4bfab0e9631c77d19cd4378c0088b622e98c821e0e2725`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='f0ac081949fb'
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '

from pathlib import Path as P
import hashlib,sys
pr=P('tools/boot-stabilization/e850-isp-trial-reboot.py').read_text()
assert hashlib.sha256(pr.encode()).hexdigest()=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
def change(a,b):
 global pr
 assert pr.count(a)==1,a
 pr=pr.replace(a,b)
change("need(os.isatty(0) and os.isatty(1),'tty')","need(os.getppid()==1 and os.geteuid()==0,'systemd')")
change('/dev/shm/e850-isp-064c312a5d5fbae2ca/stage.py','/run/e850-vga-a1fc239ef777/install.py')
change('48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424','e25b3e7cbb7f62ff06336538e445fbfb3e04ecb4fb49c8c0e2239a8e3eb89c66')
change("g['owned'](dst)", """g['owned'](dst)
 g['owned'](dst/'platform')
 g['owned'](dst/'platform/authorized')
 need({str(p.relative_to(dst)) for p in dst.rglob('*')}==set(g['files'])|{'platform','platform/authorized'},'inventory')
 need(sha(P('/usr/local/libexec/e850-debug-kinfo.py').read_bytes())=='dd4b6981ad2fc19fd14c7b38cdf63b495aea1c13e7e6fb229970d48112518646','kinfo id')""")
change("dst/'authorized'","dst/'platform/authorized'")
change("report(session_check(sys.argv[4],os.ttyname(0),sudo_terminals(),cmd('who')))","""need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other session')
  need(g['health'](),'dependency')
  for p in P('/proc').iterdir():
   if not p.name.isdigit():continue
   try:
    for fd in (p/'fd').iterdir():
     try:name=os.readlink(fd)
     except FileNotFoundError:continue
     need(not re.match(r'/dev/(video[0-9]+|media[0-9]+|dma_heap/)',name),'camera open')
   except (FileNotFoundError,ProcessLookupError):continue""")
change("cmd('systemctl','is-system-running')=='running'","cmd('systemctl','is-system-running').strip()=='running'" if False else "g['health']()")
change("g['health']() and read('/sys/class/udc","read('/sys/class/udc")
change('bf211e4108c5d2af10faf1ead4a1d442a4ea97a4fcf3b2f13cfc67153f6b9850','5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3')
change(" fd=os.open('/dev/kmsg'", """ history=P('/run/e850-ov-display-dc2ac3627b4d/kernel.kmsg').read_bytes()
 need(len(history)==347004 and sha(history)=='1d5c85a0be5627625c113944120cf2da345fc7b145709968667ee45158cc661a' and history.startswith(prefix),'history')
 fd=os.open('/dev/kmsg'""")
pr=pr.replace('2688','4085')
change('5e0299b48287db07ad4a22f48b5773f30ff03f84dae14de2530ab30eb3ed275e','f8a05fc49cbae5b90463e4f3d4d311537f12a6701809f37a20a739b7b33724a0')
change("   last=seq",r"""   if seq>4085:
    need(not re.search(r'ext4-fs error|I/O error|itmon.*(?:error|timeout)|sysmmu.*fault|CSIS.*(?:overlapped|Lost|error)|NDONE|DTP detected|DMA.*ownership|power supply.*fail',txt,re.I),'new fault '+str(seq))
   last=seq""")
change(" report('ORDERLY_REBOOT_REQUEST '", """ if sys.argv[1]=='check':
  report('PREBOOT_CHECK_OK '+str(last));return
 need(sys.argv[1]=='restart' and sys.argv[2]=='4796ad7d','mode')
 report('ORDERLY_REBOOT_REQUEST '""")
compile(pr,'boot','exec')
import base64,gzip
raw=pr.encode()
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
src='/run/e850-vga-'+token+'/install.py'
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"limit=$(( $(cut -d. -f1 /proc/uptime) + 110 )); umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-vga-{token} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I {src} check 4796ad7d $limit")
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

### 기동 전 검사 결과

WSL Ubuntu · SHA256 `94dda2c774d20be92b3dda9290001844e0434ded85776286d15c6ba498922f24`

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
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-vga-f0ac081949fb -o cat --no-pager|grep -E '^PREBOOT|^TRIAL_STOP|^STOP|^Temperature|Error'|tail -6|cut -c1-120|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show e850-vga-f0ac081949fb -p ExecMainStatus --value);if test -f /opt/e850-ov-4796ad7d/platform/authorized;then echo OBS=STAGED;fi"]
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

### 명령 경로와 크기·CRC 검사

WSL Ubuntu · SHA256 `67b533e5e93303fc473c74b13cc3230b7ccb5da9d9e985c502401d3225f4aa34`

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
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2769042,'987667cd'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-ov-4796ad7d/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a4092 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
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
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-vga-boot-'))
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
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b; test -d /opt/e850-ov-4796ad7d; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+100
 signal('FTDI_READY '+str(limit))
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
compile(body,'controller','exec')
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win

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
OUTER
python3 -I - pair dry <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
limit=99999999
extra=[f'test "$(sha256sum /run/e850-vga-f0ac081949fb/install.py|cut -c1-64)" = ad0b66d6e4623e08254a5fde326d2e9853c837c535d55418fabd86f4cb092b5e && systemd-run --unit=e850-vga-trial-4796ad7d --property=RuntimeMaxSec=130 --property=SendSIGKILL=no /usr/bin/python3 -I /run/e850-vga-f0ac081949fb/install.py restart 4796ad7d {limit}']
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

### 정상 재시작과 FTDI 현재 부팅 한정 선택

WSL Ubuntu · SHA256 `2334d9d25a854edc20a9c585e0e6dd470b416b3b8ea564f007a47a0b88c9445b`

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
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2769042,'987667cd'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-ov-4796ad7d/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a4092 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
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
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-vga-boot-'))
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
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b; test -d /opt/e850-ov-4796ad7d; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+100
 signal('FTDI_READY '+str(limit))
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
  job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nextra=[f'test \"$(sha256sum /run/e850-vga-f0ac081949fb/install.py|cut -c1-64)\" = ad0b66d6e4623e08254a5fde326d2e9853c837c535d55418fabd86f4cb092b5e && systemd-run --unit=e850-vga-trial-4796ad7d --property=RuntimeMaxSec=130 --property=SendSIGKILL=no /usr/bin/python3 -I /run/e850-vga-f0ac081949fb/install.py restart 4796ad7d {limit}']\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
  job=job.replace('extra=[f', 'limit='+str(limit)+'\nextra=[f')
  assert proc.poll() is None and 0<limit<10**8
  result=sp.run(['bash','-c',job],timeout=45)
  print('CONTROL',result.returncode,flush=True)
sys.exit(proc.wait())
OUTER
```

### 신규 부팅의 활성 구성 조회

WSL Ubuntu · SHA256 `1a9e26872b992bda61f8f650d982dd909e46399bcabe1fd72a6ef14f58b8a0ac`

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
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64);echo OBS=STATE:$(systemctl is-system-running || true);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=ERR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=MOD:$(wc -l </proc/modules);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)","for n in fimc_is is_cis_ov5647;do echo OBS=BUILD:$n:$(sha256sum /sys/module/$n/notes/.note.gnu.build-id|cut -c1-64);done;for f in /run/e850-platform-startup.kmsg /opt/e850-hdmi-init/startup.py;do echo OBS=DATA:$(stat -c %s \"$f\"):$(sha256sum \"$f\"|cut -c1-64);done","for u in e850-platform e850-hdmi-init e850-wifi e850-access wpa_supplicant@wlan0 e850-xfce@e850;do echo OBS=UNIT:$u:$(systemctl is-active \"$u\" || true);done;echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=PRINT:$(cat /proc/sys/kernel/printk|xargs|tr \" \" .)"]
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

### PC 뷰어와 루프백 터널 관측

WSL Ubuntu · SHA256 `698049d335b8595a7fb893819b5ffe5b4b63395ff3b0acf2d1809aa50820b701`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop";"viewer="+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue).Count;"tunnel="+@(Get-NetTCPConnection -State Established -LocalAddress 127.0.0.1 -LocalPort 15990 -ErrorAction SilentlyContinue).Count'
```

### 새 SSH 경로와 자동 복귀 확인

WSL Ubuntu · SHA256 `4c3cc5456d6bf7ef9d87b4b82f5c42b889a69fb793551792a94333c56793f4f8`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop";"viewer="+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue).Count;"tunnel="+@(Get-NetTCPConnection -State Established -LocalAddress 127.0.0.1 -LocalPort 15990 -ErrorAction SilentlyContinue).Count'
powershell.exe -NoProfile -NonInteractive -Command '$d=Join-Path $env:LOCALAPPDATA E850Remote;"autowait="+@(Get-CimInstance Win32_Process |Where-Object {$_.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect"}).Count; Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 2|ForEach-Object {Get-Content $_.FullName -Tail 4|ForEach-Object {$_ -replace "[0-9a-f:.]{7,}","-"}}'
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

boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
data=ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';cat /run/e850-platform-startup.kmsg')
import re
assert hashlib.sha256(data).hexdigest()=='47c35950969a0f64dbdc33ee18fa99770b35184a702dd43ca4b0e38a5a427d61'
seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',data)]
assert seq==list(range(len(seq)))
print('SSH_NEW',seq[-1])
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-vga-start-',delete=False) as f:
 f.write(data)
 print(P(f.name).name)
PY
```

### 새 부팅에만 적용하는 첫 프레임 시험

WSL Ubuntu · SHA256 `a0523ca3191f2fcc209e810c5611bf9d166d42be954b64edd950992dd4f0989c`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='f893246eaf5b'
boot='45cd40f342595ee14262a8300a4aca2a04556d2bc0b3654034908aed9b4b716d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import ast,hashlib
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-ov-acceptance-_31n2nqw/capture-target.py')
src=p.read_bytes()
print(len(src),hashlib.sha256(src).hexdigest())
fin=next(n.value.value for n in ast.parse(src).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FINITE')
assert hashlib.sha256(fin).hexdigest()=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
assert hashlib.sha256(src).hexdigest()=='9cd89836290bf45308c77738b1bbf24520f77efca1e612f514ac0f4bb0899d54'
import types,base64,gzip
core=Path('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(core.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ov=runpy.run_path(str(core))
def once(a,b,c):
 assert a.count(b)==1
 return a.replace(b,c)
child=ov['deferred_finite'](types.SimpleNamespace(once=once),fin)
source=src.decode()
body=source[source.index('EXTRA_FAULT='):source.index('def main():')]
body=once(body,"s.state(False);s.trial_preflight();","s.state(False);s.dt_preflight();")
body=once(body,'/run/e850-residual-ov-startup.kmsg','/run/e850-platform-startup.kmsg')
body=once(body,"self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT,re.I)",r"""self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT+r'|SysMMU.*(?:PAGE FAULT|fault)|DMA.*(?:page fault|ownership)|CSIS.*(?:overflow|CRC error|ECC error)|EXT4-fs error|I/O error|Lost (?:start|end)|DTP detected',re.I)""")
body=once(body,'self.s.temps()',"""self.s.temps()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/class/udc/13600000.dwc3/state')=='configured' and read('/sys/class/net/wlan0/carrier')=='1','Storage/ACM/WLAN')""")
body=once(body,"            except BlockingIOError:break","""            except BrokenPipeError:
                need(not self.overlap and self.last==len(self.old)-1,'Lost live kernel records')
                self.live=None
                print('ARCHIVE_RESYNC_BEFORE_ENDPOINT',flush=True)
                continue
            except BlockingIOError:break""")
body+='BOOT_SHA='+repr(boot)+'\nFINITE='+repr(child)+'\n'
body+=r'''
stage=P(__file__).resolve().parent
def main():
    import pwd
    os.umask(0o077)
    need(os.geteuid()==0 and ident(read('/proc/sys/kernel/random/boot_id').encode())[1]==BOOT_SHA,'Boot changed')
    need(stage.parent==P('/run') and stage.stat().st_uid==0 and stage.stat().st_mode&0o777==0o700,'Stage')
    user=pwd.getpwuid(1000)
    need(user.pw_name=='e850' and user.pw_gid==1000,'Desktop user')
    hd=P('/opt/e850-hdmi-init/startup.py')
    identity(hd,[27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'])
    guard={}
    exec(hd.read_bytes().split(b'rc=1;mon=None\ntry:')[0],guard)
    guard['BOOT']=read('/proc/sys/kernel/random/boot_id')
    guard['state']();guard['check_env']()
    root=P('/opt/e850-ov-4796ad7d/platform')
    s=types.ModuleType('verified_startup');s.__file__=str(root/'startup.py');exec(compile((root/'startup.py').read_bytes(),s.__file__,'exec'),s.__dict__)
    need(s.BOOT==guard['BOOT'] and s.PLAN['bootargs']==read('/proc/cmdline'),'Startup')
    identity('/sys/module/is_cis_ov5647/notes/.note.gnu.build-id',[36,'140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037'])
    s.files();idle(s)
    need(ident(P('/run/e850-platform-startup.kmsg').read_bytes())==[157654,'47c35950969a0f64dbdc33ee18fa99770b35184a702dd43ca4b0e38a5a427d61'],'prefix')
    for u in ('e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
        need(subprocess.check_output(['systemctl','is-active',u],text=True).strip()=='active','service '+u)
    mon=Monitor(s,stage)
    try:
        mon.guard()
        need(mon.last>=2444,'log truncated')
        command(['python3','-I','-c',QUERY,'/dev/video102','/dev/video214'],mon,20)
        idle(s);mon.guard()
        need(any('E850_QUERY_ONLY_PM_BALANCED' in x for x in mon.messages),'Query PM')
        before=len(mon.messages)
        print('OV_GUI_QUERY_OK',flush=True)
        limit=time.monotonic()+30;cool=0
        while time.monotonic()<limit:
            mon.guard();t=max(s.temps().values());cool=cool+1 if t<=44000 else 0
            if cool>=5:break
            time.sleep(1)
        need(cool>=5 and max(s.temps().values())<=44000,'temperature margin')
        out=stage/'cycle';out.mkdir()
        finite=stage/'finite.py'
        with finite.open('xb') as fp:fp.write(FINITE)
        identity(finite,ident(FINITE))
        command(['python3','-I',str(finite),str(out)],mon,45,True)
        idle(s);mon.guard();lines=mon.messages[before:];meta=json.loads(read(out/'cycle.json'))
'''
body+='\n'.join(l[4:] for l in source.splitlines()[98:101])+'\n'
body+=r'''
        overlap=sum('start/end overlapped' in x for x in lines)
        mismatch=sum('shot mismatch' in x.lower() for x in lines)
        print('OV_GUI_CAPTURE',len(meta['frames']),overlap,mismatch,mon.last,flush=True)
        need(overlap==0,'CSI overlap')
        for i,f in enumerate(meta['frames']):
            item=out/f'frame_{i}.raw'
            identity(item,[768000,f['sha256']])
            os.chown(item,0,user.pw_gid);os.chmod(item,0o640)
        for p in (out,stage):
            os.chown(p,0,user.pw_gid);os.chmod(p,0o710)
        print('OV_GUI_READY',flush=True)
    finally:mon.close()
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('OV_GUI_STOP',type(e).__name__,str(e)[:120],flush=True)
        sys.exit(1)
'''
compile(body,'worker','exec')
raw=body.encode()
print('wrapper',len(raw),hashlib.sha256(raw).hexdigest(),'finite',len(child),hashlib.sha256(child).hexdigest())
import re
colour=Path('tools/functional-acceptance/e850-color-live-trial.py')
assert hashlib.sha256(colour.read_bytes()).hexdigest()=='c9bb94b297acd1eced4db0e5d6651cc384bfe8adb98d1c5dfa9fdc0bf5618bc0'
cv=runpy.run_path(str(colour))
app=cv['capture_source'](source)
rule=Path('tools/functional-acceptance/e850-ov-raw-pair.py').read_text()
add=r'''
import re
import mmap
MAX_FRAMES=600
LIVE_SECONDS=25
CAP_DIR=Path(sys.argv[1])
slotfile=(CAP_DIR/'latest').open('x+b')
slotfile.truncate(614416)
slot=mmap.mmap(slotfile.fileno(),614416)
os.fchown(slotfile.fileno(),0,1000);os.fchmod(slotfile.fileno(),0o640)
for d in (CAP_DIR,CAP_DIR.parent):
    os.chown(d,0,1000);os.chmod(d,0o710)
def raw_metrics(b):
    need(len(b)==768000 and b[:4096]!=b'\x5a'*4096 and b[614400:]==tail,'DMA marker or tail')
    return {}
tail=bytes(153600)
kfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(kfd,0,2)
last=None
batch=[]
previous=0
expected=1
configured=False
def CHECK():
    global last,configured
    for _ in range(2048):
        try:rec=os.read(kfd,65536)
        except BlockingIOError:break
        note=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',rec)
        need(note and rec.endswith(b'\n') and (last is None or int(note[1])==last+1),'live log gap')
        last=int(note[1])
        line=note[2].decode(errors='replace')
        if line=='[@][0][G:SS1]bufs: 04, init : 1, asyn: 0, skip: 1, sync : 1':configured=True
        need(not any(v in line for v in ('interrupt lost','no Shot','overlapped','is_video_poll is fail','dvfs table is NOT selected','[ERR] NDONE','I/O error','Kernel panic')),'capture log fault')
        batch.append(line)
    else:raise RuntimeError('log bound')
    need(len(batch)<2048,'pair record bound')
def CAN_REQUEUE():
    need(previous and not any(re.search(r'mismatch|bigger than| DMA (on|off) ',x) for x in batch),'extra DMA or counter transition')
    return True
def publish(raw,seq,m):
    global previous,expected
    need(configured,'unexpected topology')

    end=time.monotonic()+0.3
    while True:
        CHECK()
        pair=raw_pair(batch,previous,expected)
        if pair is not None:break
        need(time.monotonic()<end,'unconfirmed DMA off')
        time.sleep(.002)
    previous,expected=pair
    m.update(dma=previous,checks=len(batch),stamp=time.monotonic_ns())
    batch.clear()
    try:fcntl.flock(slotfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        m['skip']=True
        return
    try:
        slot[16:]=raw[:614400]
        struct.pack_into('<QQ',slot,0,seq+1,m['stamp'])
    finally:fcntl.flock(slotfile,fcntl.LOCK_UN)
'''
app=once(app,'out=CAP_DIR;n=4',rule+'\n'+add+'\nout=CAP_DIR;n=4')
app=once(app,"        meta=ldr.bufs[i][-1][1]\n", """        need(seq==len(ldone)==len(vdone)==len(frames),'outstanding ownership')
        meta=ldr.bufs[i][-1][1]
        meta[:]=bytes(len(meta))
        vc.bufs[i][-1][1][:]=bytes(len(vc.bufs[i][-1][1]))
""")
app=once(app,"        CHECK();m['fb_sha256']=RENDER(b);frames.append(m);print('COLOR_FRAME',seq,m['pixel_sha256'],m['fb_sha256'],flush=True)","        CHECK();publish(b,seq,m);frames.append(m)")
app=once(app,'    os.close(heap)','    os.close(kfd);os.close(heap)')
app=once(app,"need(len(frames)>=n and len({f['pixel_sha256'] for f in frames[:n]})==n,'First four fresh frames not established')","need(len(frames)>=n,'insufficient pairs')")
app=app[:app.index('import array, hashlib, sys')]+app[app.index('PIX_FMT=PIX_FMT_SBGGR10;'):]
app=once(app,";print('PAIR_QUEUED',seq,i,flush=True)","")
app=once(app,'os.close(kfd);os.close(heap)','slot.close();slotfile.close();os.close(kfd);os.close(heap)')
app=once(app,"if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or not CAN_REQUEUE()):break","if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or (CAP_DIR.parent/'stop').exists() or not CAN_REQUEUE()):break")
app=once(app,"def interrupted(sig,frame):raise RuntimeError('Capture interrupted by monitor/host')","""cleaning=False
def interrupted(sig,frame):
    if not cleaning:raise RuntimeError('Capture interrupted by monitor/host')""")
app=once(app,'finally:\n    if started:', 'finally:\n    cleaning=True\n    if started:')
compile(app,'live','exec')
body=once(body,'FINITE='+repr(child),'FINITE='+repr(app.encode()))
body=once(body,"meta['vc_indices']==list(range(4)) and len(meta['frames'])==4 and len({f['pixel_sha256'] for f in meta['frames']})==4","meta['vc_indices']==list(range(len(meta['frames']))) and 4<=len(meta['frames'])<=600")
body=once(body,"mon.last>=2444","mon.last>=1955")
body=body[:body.index("        for i,f in enumerate(meta['frames']):")]+"""        need(all(v['sequence']==i and v['buffer']==i%4 for i,v in enumerate(meta['frames'])),'queue generation')
        header=json.dumps([{k:v[k] for k in ('sequence','dma','stamp','flags','bytesused')} for v in meta['frames']]).encode()
        with (out/'timing.json').open('xb') as f:f.write(header)
        os.chown(out/'timing.json',0,1000);os.chmod(out/'timing.json',0o640)
        print('OV_GUI_LIVE_DRAIN_OK',flush=True)
"""+body[body.index('    finally:mon.close()'):]
body=body.replace('<=44000','<76000').replace("27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'","27508,'5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7'")
body=once(body,"mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid));time.sleep(.1)", """mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid))
            if finite and select.select([control],[],[],0)[0] and not (stage/'stop').exists():
                (stage/'stop').touch(exist_ok=False)
            time.sleep(.05)""")
body=once(body,"def main():\n    import pwd","""import socket,struct,select
def main():
    global control
    import pwd""")
body=once(body,"    mon=Monitor(s,stage)", """    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
        target=stage/'preview.sock'
        server.bind(str(target))
        os.chown(target,0,1000);os.chmod(target,0o660)
        server.listen(1);server.settimeout(85)
        os.chown(stage,0,1000);os.chmod(stage,0o710)
        print('OV_GUI_ICON_READY',flush=True)
        control,_=server.accept()
        need(struct.unpack('3i',control.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]==1000,'peer')
    mon=Monitor(s,stage)""")
body=body[:body.index("        command(['python3','-I','-c',QUERY")]+"""        idle(s);mon.guard()
        before=len(mon.messages)
        need(not select.select([control],[],[],0)[0],'viewer closed')
        print('OV_GUI_STREAM_REQUEST',flush=True)
"""+body[body.index("        out=stage/'cycle'"):]
body=once(body,"        need(overlap==0,'CSI overlap')","""        need(overlap==0,'CSI overlap')
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,"class Monitor:","peaks=[]\nclass Monitor:")
body=once(body,";self.s.temps()",";peaks.append(max(self.s.temps().values()))")
body=once(body,'peaks=[]',"""peaks=[]
freqs=[]
paths=sorted(P('/sys/class/devfreq').glob('*/cur_freq'))
def clocks(phase):
    vals=[]
    for p in paths:
        try:vals.append(int(read(p)))
        except (OSError,ValueError):vals.append(None)
    freqs.append([phase,time.monotonic_ns(),max(peaks[-1:]),vals])""")
body=once(body,"            time.sleep(.05)","""            if finite and time.monotonic_ns()-freqs[-1][1]>250000000:clocks('live')
            time.sleep(.05)""")
body=once(body,"        print('OV_GUI_STREAM_REQUEST',flush=True)","        clocks('idle');print('OV_GUI_STREAM_REQUEST',flush=True)")
body=once(body,"        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)","""        clocks('suspended')
        with (out/'clocks.json').open('x') as fp:json.dump(dict(names=[p.parent.name for p in paths],samples=freqs),fp)
        os.chown(out/'clocks.json',0,1000);os.chmod(out/'clocks.json',0o640)
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,"        command(['python3','-I',str(finite),str(out)],mon,45,True)","""        knob=P('/proc/sys/kernel/printk')
        saved=read(knob).split()
        need(saved==['8','4','1','7'] and read('/sys/module/printk/parameters/ignore_loglevel')=='N','console state')
        need('exynos4210' in read('/proc/consoles'),'early console')
        try:
            knob.write_text('5\\n')
            need(read(knob).split()==['5',*saved[1:]],'console level')
            command(['python3','-I',str(finite),str(out)],mon,45,True)
        finally:
            knob.write_text(saved[0]+'\\n')
            need(read(knob).split()==saved,'console restore')
            print('OV_GUI_CONSOLE_RESTORED',flush=True)""")
assert '44000' not in body and '55000' not in body and 'raw_metrics' in app and 'sha256' not in app
compile(body,'combined','exec')
raw=body.encode()
print('live child',len(app),hashlib.sha256(app.encode()).hexdigest())
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
stage='/run/e850-ov-display-'+token
src=stage+'/display.py'
extra=[f'test "$(findmnt -n -o FSTYPE /run)" = tmpfs && mkdir -m 0700 {stage}']
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-ov-display-{token} --property=RuntimeMaxSec=155 --property=SendSIGKILL=no /usr/bin/python3 -I {src}")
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

### 새 세션의 Xfce 수동 아이콘 경로 실행

WSL Ubuntu · SHA256 `9c59f0f37db242f674dd5a42c60210e97da76dd48632777cdb0fe340f4bcc352`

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
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
u=$PWD/ov-f893246eaf5b
d=/run/e850-ov-display-f893246eaf5b
mkdir -m 700 "$u"
cd "$u"
umask 077
base64 -d > e850-preview.py <<'APP'
''' + base64.b64encode(src).decode()+r'''
APP
test "$(sha256sum e850-preview.py|cut -c1-64)" = e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814
umask 077
set -C
for i in $(seq 1 35);do if test -S "$d/preview.sock";then break;fi;sleep .3;done
test -S "$d/preview.sock" || { echo NO_SOCKET; exit 2; }
test "$(stat -c %u:%g:%a "$d/preview.sock")" = 0:1000:660
cat >preview <<'RUN'
#!/bin/sh
set -eu
cd /run/e850-desktop-e850/ov-f893246eaf5b
export OPENBLAS_NUM_THREADS=1
exec /usr/bin/python3 -I e850-preview.py --raw-latest /run/e850-ov-display-f893246eaf5b/cycle/latest </dev/null >>view.log 2>&1
RUN
chmod 700 preview
icon="$HOME/Desktop/OV5647.desktop"
test ! -e "$icon" && test ! -L "$icon" || exit 4
cat >"$icon" <<'DESK'
[Desktop Entry]
Type=Application
Name=OV5647 Camera
Comment=Live color preview
Icon=camera-photo
Exec=/run/e850-desktop-e850/ov-f893246eaf5b/preview
Terminal=false
StartupNotify=false
DESK
chmod 700 "$icon"
setsid -f python3 -I - "$icon" >launch.log 2>&1 <<'GO'
import ctypes as c,sys,os
g=c.CDLL('libgio-2.0.so.0')
new=g.g_desktop_app_info_new_from_filename
new.argtypes=[c.c_char_p];new.restype=c.c_void_p
app=new(os.fsencode(sys.argv[1]))
launch=g.g_app_info_launch
launch.argtypes=[c.c_void_p]*4;launch.restype=c.c_int
assert app and launch(app,None,None,None)
GO
for i in $(seq 1 50);do
 if grep -q '^WATCH_READY' view.log 2>/dev/null;then echo WATCH_READY;exit 0;fi
 sleep .15
done
tail -4 launch.log view.log
exit 3
'''
subprocess.run(['sh','-n'],input=setup,text=True,check=True)
compile(setup.split("<<'GO'\n")[1].split('\nGO')[0],'desktop','exec')
if sys.argv[2]=='dry':print('DESKTOP_DRY_OK');sys.exit()
r=subprocess.run(ssh(setup),capture_output=True,timeout=28)
print('DESKTOP',r.returncode,r.stdout[:300],r.stderr[:170],flush=True)
if r.returncode:sys.exit(1)
d=Path(tempfile.mkdtemp(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-xfce-live-'))
print(d.name,flush=True)
job=cmd.split('for t in')[0]+r'''
for i in $(seq 1 38);do
 if grep -q '^SHOW ' ov-f893246eaf5b/view.log;then exec python3 -I -;fi
 sleep .2
done
exit 2
'''
r=subprocess.run(ssh(job),input=capture.encode(),capture_output=True,timeout=26)
if r.returncode==0 and r.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
 (d/'screen.png').write_bytes(r.stdout)
 print('SCREEN',len(r.stdout),hashlib.sha256(r.stdout).hexdigest(),flush=True)
else:print('NO_SCREEN',r.returncode,flush=True)
PY
```

### 촬영 종료와 전원 반환

WSL Ubuntu · SHA256 `c0348556bc0e392abac6d6632a9b0085267374b8584751f6c59fa7c3b1a1f66a`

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
extra=["journalctl -b -u e850-ov-display-f893246eaf5b -o cat --no-pager|grep -E '^OV_GUI|^CAPTURE_ERROR|^FINITE_|^CAMERA_BUFFER|^.*STREAMOFF|^Traceback|Error:|^KMSG_FAULT'|tail -14|cut -c1-125|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=STATUS:$(systemctl is-active e850-ov-display-f893246eaf5b||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)","d=/run/e850-ov-display-f893246eaf5b;for f in \"$d\"/cycle/latest \"$d\"/cycle/*.json \"$d\"/kernel.kmsg;do if test -f \"$f\";then echo OBS=DATA:$(basename \"$f\"):$(stat -c %s \"$f\"):$(sha256sum \"$f\"|cut -c1-64);fi;done;echo OBS=UDC:$(cat /sys/class/udc/13600000.dwc3/state);echo OBS=PRINT:$(cat /proc/sys/kernel/printk|xargs|tr ' ' .);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier)"]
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

### 표시 시각과 DVFS 표본

WSL Ubuntu · SHA256 `ecfef79dc25ff559081c3cbd6f420ba24f503dcf927552db5b47d84e960f2c9d`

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
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
cd ov-f893246eaf5b
for i in $(seq 1 24);do
 if grep -qE '^HOLD|DISPLAY_ERROR|Traceback' view.log;then break;fi
 sleep .4
done
cat view.log
echo '!SUMMARY'
if test -r /run/e850-ov-display-f893246eaf5b/cycle/timing.json;then cat /run/e850-ov-display-f893246eaf5b/cycle/timing.json;fi
'''
import json
r=subprocess.run(ssh(setup),capture_output=True,timeout=22)
print('LOG',r.returncode,len(r.stdout),r.stderr[:105])
assert not r.returncode
a,b=r.stdout.split(b'!SUMMARY\n')
print(a[:150],a[-140:])
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-live-summary-',delete=False) as f:
 f.write(r.stdout)
 print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest())
if b:
 rows=json.loads(b)
 print(len(rows),rows[0],rows[-1],(len(rows)-1)*1e9/(rows[-1]['stamp']-rows[0]['stamp']))
 q=[list(map(int,l.split()[1:])) for l in a.splitlines() if l.startswith(b'SHOW ')]
 u=subprocess.run(ssh(cmd.split('u=$(id -un)')[0]+'cat /run/e850-ov-display-f893246eaf5b/cycle/clocks.json'),capture_output=True,timeout=12,check=True)
 f=Path(f.name+'.freq')
 f.write_bytes(u.stdout)
 clocks=json.loads(u.stdout);samples=clocks['samples']
 print(f.name,hashlib.sha256(u.stdout).hexdigest(),len(samples))
 for i,name in enumerate(clocks['names']):
  print(name,samples[0][3][i],set(x[3][i] for x in samples[1:-1]),samples[-1][3][i])
 if len(q)>=2:
  print('display', (q[-1][2]-1)*1e9/(q[-1][3]-q[0][3]))
PY
```

### Windows 실행 주체 확인

WSL Ubuntu · SHA256 `8202c1316779e3291946656e0cc0658a316e1237c6bef092596b7f62216b76d9`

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
}'
```

### DMA 간격과 화면 갱신 시각 검산

WSL Ubuntu · SHA256 `4111b4a219a9b7c710b967604bf757231cc5416809cfea71d1d33e8358a1d898`

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,json,statistics
p=Path.home()/'.local/share/e850-evidence/e850-live-summary-nbz2nkvu'
data=p.read_bytes()
assert hashlib.sha256(data).hexdigest()=='4ce2813807b82726f524a73dce36b709b2695e8e2ef361d1390e333debf9f00d'
a,b=data.split(b'!SUMMARY\n')
r=json.loads(b)
assert len(r)==521 and all(t['sequence']==i and not (t['flags']&64) for i,t in enumerate(r))
gap=[(b['stamp']-a['stamp'])/1e6 for a,b in zip(r,r[1:])]
slots=[b['dma']-a['dma'] for a,b in zip(r,r[1:])]
print(min(gap),statistics.median(gap),max(gap),{i:slots.count(i) for i in set(slots)})
q=[list(map(int,l.split()[1:])) for l in a.splitlines() if l.startswith(b'SHOW ')]
assert all(y[3]>x[3] and y[0]>x[0] for x,y in zip(q,q[1:]))
print('show',q[0],q[-1],a.splitlines()[-1])
PY
```

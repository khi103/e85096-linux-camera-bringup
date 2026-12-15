# 카메라 DVFS 인덱스 수정과 ITMON 시험 준비

2026-12-15 KST. 기준 b0a1a31. 아래는 기존 WSL Ubuntu의 실행 이력이다. 학생 보드에 새 파일을 설치하지 않았다.

## 카메라 경계 검사

[ISP 로더](20261215-isp-setfile_KO.md)와 OV5647의 [CSI 순서](20261215-ov-csi_KO.md)를 포함한 작업본에 [우리 변경](../../tools/boot-stabilization/camera-dvfs-index.patch)을 추가했다. Samsung 5.10 원본의 저작권과 GPL-2.0 고지를 유지하고 새 헤더도 GPL-2.0-only로 둔다. 교수님 저장소에서 이번 수정 코드를 가져오지 않았다. 아래 빌드에서는 앞선 출력물을 재활용했다. 기존 소스 경로를 신규 실습자의 필수 입력으로 사용하지 않는다.

- is-dvfs.c의 정적 선택 실패는 DEFAULT와 인덱스 -1, 외부 선택 실패는 MAX와 -1을 함께 반환할 수 있다. 외부 제어기가 없는 경우도 있다. 시나리오 ID가 0 이상이어도 배열 인덱스가 유효하다는 뜻은 아니다.
- 정적·동적·복원·외부·듀얼 선택의 이름 출력 다섯 곳에서 배열 접근 전에 인덱스와 목록을 검사한다. 선택 ID와 기존 경고는 유지한다. is_get_qos는 IS_SN_END 이상의 ID를 -EINVAL로 거부한다. 정상 범위의 MAX는 허용한다.
- is-device-sensor_v2.c에서 NORMAL과 STANDBY는 IS_SENSOR_STAND_ALONE을 해제한다. 외부 모드에서는 2778행에서 QoS 참조를 얻고 4036행에서 외부 시나리오를 선택하며 4363행에서 참조를 반납한다. OV5647의 센서 단독 토폴로지와 이 플래그는 서로 다르다. is-device-ischain.c의 ISP용 QoS 수명과도 구분한다. 단순히 플래그를 변경하면 전원·시작·종료 동작이 달라진다. 강제 변경하지 않았다.
- is-device-csi_v4.c의 프레임 시작 처리에서 대기자가 있을 때만 smp_trigger를 깨운다. is-groupmgr.c는 첫 장 이후 동기화하는 구조이며 skip_shots=1을 더한다. is-device-sensor_v2.c는 FEND와 DMA가 모두 완료되어야 다음 작업에 자원을 반환한다. [기존 측정](../EXPERIMENT_LOG.md)의 전달 공백과 부합하지만 이번 인덱스 결함이 촬영 경고의 원인이라는 증거는 없다. 단일 DMA 소유 규칙과 오류 검출을 유지한다.
- 다음 기능 판정에는 호환 ISP 입력, 실제 표와 시나리오 선택, CAM·INT·MIF 요청 및 해제, 프레임 번호와 DMA·영상 시간, 종료와 원격 화면을 함께 확인해야 한다. 두 구성의 ABI와 C 모의시험만 통과했다.

## ITMON

[기존 제어기](../../tools/boot-stabilization/e850-ov-functional-trial.py)에서 이전 부팅과 새 시험의 파일 크기 및 CRC를 분리했다. [입력과 설계](20261215-itmon-dvfs_KO.md)를 참조한다. 새 코드는 승인 후에만 사용하는 실험용이다. 일반 부팅 파일, 저장 환경, 기존 서비스 및 카메라 모듈을 교체하지 않는다. WSL 실환경 검토는 자동 승인 검토에서 차단되었다. 모의시험은 장치·실제 전송·UART 수신·보호 상태·서비스 수집 검증을 대체하지 않는다. ITMON_OBSERVED의 값은 순서대로 시험 DT 선택, 실제 드라이버 결합, DATA와 PERI의 등록 건수다. 기대값은 시험에서 1 1 1 1, 복귀에서 0 0 0 0이다. 이 값으로 실제 오류 검출 동작을 단정하지 않는다.

실행 이력의 COM12 수집 코드 첫 인자는 비공개 부팅 식별값의 SHA256이다. ITMON 모의시험에서는 검토할 함수만 추출하고 임의 사용자 입력, 실제 포트 및 부팅 제어기를 실행하지 않았다.

### COM12 상태 수집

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
extra.append(r"""for f in /boot/e850-r3-tmu-trial/ov5647.dtb /boot/Image-r3 /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz;do echo FILE=$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);done; echo BOUND=$(test -L /sys/bus/platform/devices/debug-kinfo/driver && echo Y || echo N);for z in /sys/class/thermal/thermal_zone*;do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode");done; echo COUNT=$(wc -l </proc/modules)""")
extra.append(r"""for f in /boot /boot/e850-r3-tmu-trial /boot/e850-r3-tmu-trial/ov5647.dtb /etc/systemd/system /usr/local/libexec;do echo FILE=$(basename "$f"):$(stat -c %a:%u:%g:%h:%d "$f");done; echo FREE=$(df -B1 --output=avail /boot|tail -1|tr -d ' ');echo PRESENT=$(ls -d /boot/e850-itmon-test 2>/dev/null|wc -l);echo TOOLS=$(command -v fdtput || echo missing);echo ROLE=$(stat -c %a /sys/kernel/debug/devices_deferred);echo KT=$(uname -r);echo DEFER=$(awk '{print $1}' /sys/kernel/debug/devices_deferred |paste -sd: -)""")
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:FREE|PRESENT|TOOLS|ROLE|KT|INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

### ITMON 오프라인 분기 대조

```python
import ast,types,hashlib,re
from pathlib import Path
NS=types.SimpleNamespace
def select(path,defs,vals,scope):
 tree=ast.parse(path.read_text())
 nodes=[v for v in tree.body if (isinstance(v,ast.FunctionDef) and v.name in defs) or
        (isinstance(v,ast.Assign) and isinstance(v.targets[0],ast.Name) and v.targets[0].id in vals)]
 assert len(nodes)==len(defs)+len(vals)
 exec(compile(ast.Module(nodes,[]),'offline','exec'),scope)
ns=dict(Path=Path,re=re,hashlib=hashlib)
select(Path('tools/boot-stabilization/e850-ov-functional-trial.py'),
 ['itmon_prepare','i2c_loaded','need','checked','sha'],
 ['ITMON_FILES','ITMON_DIR','ITMON_HEALTH','ITMON_POST','CSI_STAGE','PLATFORM_UPDATE','P','PREFLIGHT_SHA'],ns)
p=ns['P']/'e850-functional-preflight.py'
assert ns['sha'](p.read_bytes())==ns['PREFLIGHT_SHA']
f=NS(need=ns['need'],hashlib=hashlib,reboot_code=lambda *a:'mock')
select(p,['once','ident'],['SAVED_GUARD'],vars(f))
mf={}
src,blob,tmp,trial=ns['itmon_prepare'](f,f.SAVED_GUARD,mf,b'a'*131072,Path('/tmp/e850-itmon-6QTi1MnY'))
assert len(mf)==2 and len(blob)==2928510
assert src.index('backup()')<src.index('    gate()\n')<src.index('d.mkdir(')
compile(src,'stage','exec')
compile(ns['ITMON_HEALTH']+ns['ITMON_POST'],'post','exec')
assert '0x2a38cf' in str(trial.__code__.co_consts)
files=((0x80000000,'Image-r3',46926148,'7ab0f2cf'),(0x8c000000,'ov5647.dtb',161412,'65522f5b'),
       (0x8c300000,'trial-initramfs.cpio.gz',2764600,'1eb20199'))
resume=NS(BOOT_FILES=files,FDT_ENV='fdt',ARGS='args')
saved=dict(e850_fdt='fdt',bootargs='args',fdt_high='0x90000000',initrd_high='0x90000000')
checks={0x80000000:('Image-r3',46926148,'7ab0f2cf'),0x8c000000:('e850-itmon-test/itmon-only.dtb',161455,'7e3f0c77'),
        0x8c300000:('e850-itmon-test/itmon-trial.cpio.gz',2767055,'beb317d2')}
for stop in [None,*range(6)]:
 calls=[]
 def command(fd,line,*args):
  calls.append(line)
  if len(calls)==(stop+1 if stop is not None else -1):return 'invalid'
  if line.startswith('ext4load'):
   _,device,part,addr,path=line.split()
   name,n,crc=checks[int(addr,16)]
   assert (device,part,path)==('mmc','0:18','/boot/'+name)
   return f'{n} bytes read'
  if line.startswith('crc32'):
   _,addr,size=line.split()
   name,n,crc=checks[int(addr,16)]
   assert n==int(size,16)
   return crc
  if line.startswith('fdt print /cpus/'):
   i=int(line.split('@')[1].split()[0])
   return f'reg = <0x00000000 0x{(i//4)*256+i%4:08x}>'
  assert line=='fdt header'
  return 'header'
 a=NS(command=command,check_crc=lambda s,addr,n,v:ns['need'](s==v==checks[addr][2],'crc'),
      verify_header=lambda s:ns['need'](s=='header','header'),note=lambda s:None)
 try:boot=ns['i2c_loaded'](a,None,resume,NS(configure_extended_args=lambda *a:None),None,saved,itmon=True)
 except RuntimeError:
  assert stop is not None and len(calls)==stop+1
 else:
  assert stop is None and boot=='booti 0x80000000 0x8c300000:0x2a38cf 0x8c000000'
print('OFFLINE_ONLY stage/post compiled, files=2, load/CRC negative=6, booti=0x2a38cf')
```

### 카메라 최초 증분 빌드와 과도한 경고 판정으로 중단된 명령

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/camera-dvfs-index.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
work=$(mktemp -d /tmp/e850-dvguard-XXXXXXXX)
echo "$work"
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-isp-chIVUmry/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 mkdir -p "$new"
 sha256sum "$old"/is-{device-ischain,device-sensor_v2,groupmgr,dvfs}.c
 cp -a "/tmp/e850-isp-chIVUmry/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/is-device-ischain.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-device-ischain.o|is-groupmgr.o|is-dvfs.o|is-device-sensor_v2.o|warning:|error:' "$root/build.log"|cut -c1-160
 if grep -Eq 'warning:|error:' "$root/build.log";then exit 2;fi
 cmp "$base/build/.config" "$root/build/.config"
 cmp "$base/build/Module.symvers" "$root/build/Module.symvers"
 cmp "$base/build/include/config/kernel.release" "$root/build/include/config/kernel.release"
 llvm-strip --strip-debug -o "$root/fimc-is.ko" "$new/fimc-is.ko"
 for ko in "$new/fimc-is.ko" "$root/fimc-is.ko"; do
  for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
   test "$(modinfo -F "$field" "$old/fimc-is.ko")" = "$(modinfo -F "$field" "$ko")"
  done
  modprobe --dump-modversions "$old/fimc-is.ko" | sort > "$root/previous.crc"
  modprobe --dump-modversions "$ko" | sort > "$root/next.crc"
  cmp "$root/previous.crc" "$root/next.crc"
  test "$(wc -l < "$root/next.crc")" = 309
 done
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$old/Module.symvers" | sort > "$root/old.export"
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$new/Module.symvers" | sort > "$root/new.export"
 cmp "$root/old.export" "$root/new.export"
 test "$(wc -l < "$root/new.export")" = 52
 sha256sum "$root/build.log" "$new/fimc-is.ko" "$root/fimc-is.ko"
 echo "$profile ABI PASS"
done
```

### 기존 경고 대조 후 OV5647 ABI 확인과 DVS 빌드

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/camera-dvfs-index.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
work=/tmp/e850-dvguard-MtyOCdu8
echo "$work"
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-isp-chIVUmry/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 if test "$profile" = dvs-e3ow9qpc; then
 test ! -e "$root"
 mkdir -p "$new"
 sha256sum "$old"/is-{device-ischain,device-sensor_v2,groupmgr,dvfs}.c
 cp -a "/tmp/e850-isp-chIVUmry/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/is-device-ischain.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 fi
 grep -E 'is-device-ischain.o|is-groupmgr.o|is-dvfs.o|is-device-sensor_v2.o|warning:|error:' "$root/build.log"|cut -c1-160
 python3 -I - "$old" "$new" "$root" "$profile" <<'PY'
from pathlib import Path
import re,sys
old,new,root=map(Path,sys.argv[1:4])
def records(base,log):
 results=[]
 for s in log.read_text().splitlines():
  if not ('warning:' in s or 'error:' in s):continue
  m=re.fullmatch(r'(.+):(\d+):(\d+): (warning: .+)',s)
  if not m or not Path(m[1]).is_relative_to(base):
   if base==new: raise ValueError(s)
   continue
  p=Path(m[1]);line=p.read_text().splitlines()[int(m[2])-1]
  results.append((str(p.relative_to(base)),m[3],line,m[4]))
 return results
prev=records(old,Path('/tmp/e850-isp-chIVUmry')/sys.argv[4]/'build.log')
now=records(new,root/'build.log')
for row in now:
 assert row in prev and row[0]=='is-device-ischain.c' and '-Wunused-function' in row[3],row
 prev.remove(row)
print('previously reviewed compiler diagnostics',len(now))
PY
 cmp "$base/build/.config" "$root/build/.config"
 cmp "$base/build/Module.symvers" "$root/build/Module.symvers"
 cmp "$base/build/include/config/kernel.release" "$root/build/include/config/kernel.release"
 llvm-strip --strip-debug -o "$root/fimc-is.ko" "$new/fimc-is.ko"
 for ko in "$new/fimc-is.ko" "$root/fimc-is.ko"; do
  for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
   test "$(modinfo -F "$field" "$old/fimc-is.ko")" = "$(modinfo -F "$field" "$ko")"
  done
  modprobe --dump-modversions "$old/fimc-is.ko" | sort > "$root/previous.crc"
  modprobe --dump-modversions "$ko" | sort > "$root/next.crc"
  cmp "$root/previous.crc" "$root/next.crc"
  test "$(wc -l < "$root/next.crc")" = 309
 done
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$old/Module.symvers" | sort > "$root/old.export"
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$new/Module.symvers" | sort > "$root/new.export"
 cmp "$root/old.export" "$root/new.export"
 test "$(wc -l < "$root/new.export")" = 52
 sha256sum "$root/build.log" "$new/fimc-is.ko" "$root/fimc-is.ko"
 echo "$profile ABI PASS"
done
```

### 기존 진단 일치와 변형 거부

```python
from pathlib import Path
import re
from collections import Counter
def diagnostics(cam,log):
 out=[]
 for s in log.splitlines():
  if not ('warning:' in s or 'error:' in s):continue
  m=re.fullmatch(r'(.+):(\d+):(\d+): (warning: .+)',s)
  if not m or not Path(m[1]).is_relative_to(cam):raise ValueError('unmapped')
  p=Path(m[1]);line=p.read_text().splitlines()[int(m[2])-1]
  out.append((str(p.relative_to(cam)),m[3],line,m[4]))
 return Counter(out)
for folder in Path('/tmp/e850-dvguard-MtyOCdu8').iterdir():
 cam=Path('drivers/media/platform/exynos/camera')
 old=Path('/tmp/e850-isp-chIVUmry')/folder.name
 base='\n'.join(s for s in (old/'build.log').read_text().splitlines() if '/is-device-ischain.c:' in s)
 ref=diagnostics(old/cam,base)
 def matches(log):
  try:return diagnostics(folder/cam,log)==ref
  except ValueError:return False
 raw=(folder/'build.log').read_text()
 line=next(s for s in raw.splitlines() if 'warning:' in s)
 assert len(ref)==5 and matches(raw)
 for bad in (raw+line+'\n',raw.replace('warning:','error:',1),raw.replace('unused function','array index',1),raw.replace('is-device-ischain.c:156','is-device-ischain.c:157',1)):
  assert not matches(bad)
 print(folder.name,'old diagnostic match 5, changed rejected 4')
```

### 추출한 C 함수와 가상 구조체를 사용한 경계 시험

```python
import subprocess,tempfile
from pathlib import Path
for root in Path('/tmp/e850-dvguard-MtyOCdu8').iterdir():
 c=root/'drivers/media/platform/exynos/camera'
 src=(c/'is-dvfs.c').read_text()
 fn=src[src.index('int is_get_qos('):src.index('\nint is_set_dvfs(')]
 h=(c/'is-dvfs-name.h').read_text().replace('#include "is-dvfs.h"','')
 files=[(c/x).read_text() for x in ['is-device-ischain.c','is-groupmgr.c','is-dvfs.c','is-device-sensor_v2.c']]
 assert all('#include "is-dvfs.h"\n#include "is-dvfs-name.h"' in s and '->cur_scenario_idx].scenario_nm' not in s for s in files)
 assert sum(s.count('e850_dvfs_name(') for s in files)==5
 program=r"""
#include <assert.h>
#include <string.h>
#include <errno.h>
#include <limits.h>
#define READ_ONCE(x) (x)
#define err(...) ((void)0)
typedef unsigned int u32;
enum { IS_DVFS_TABLE_IDX_MAX=1,IS_SN_END=3,IS_DVFS_END=2 };
struct is_dvfs_scenario {char *scenario_nm;};
struct is_dvfs_scenario_ctrl {int cur_scenario_idx,scenario_cnt;struct is_dvfs_scenario *scenarios;};
struct exynos_platform_is {u32 dvfs_data[1][3][2];};
struct is_core {struct {struct {u32 dvfs_table_idx;} dvfs_ctrl;} resourcemgr;struct exynos_platform_is *pdata;};
"""+h+fn+r"""
int main(void){
 struct is_dvfs_scenario arr[]={{"preview"},{0}};
 struct is_dvfs_scenario_ctrl ctrl={0,2,arr};
 assert(!strcmp(e850_dvfs_name(NULL),"no scenario list"));
 assert(!strcmp(e850_dvfs_name(&ctrl),"preview"));
 ctrl.cur_scenario_idx=1;assert(!strcmp(e850_dvfs_name(&ctrl),"unnamed scenario"));
 ctrl.cur_scenario_idx=-1;assert(!strcmp(e850_dvfs_name(&ctrl),"fallback"));
 int indices[]={INT_MIN,-2,2,INT_MAX};
 for(int i=0;i<4;i++){ctrl.cur_scenario_idx=indices[i];assert(!strcmp(e850_dvfs_name(&ctrl),"invalid scenario index"));}
 ctrl.scenarios=NULL;assert(!strcmp(e850_dvfs_name(&ctrl),"no scenario list"));
 struct exynos_platform_is p={0};struct is_core core={.pdata=&p};
 p.dvfs_data[0][2][1]=670000;
 assert(is_get_qos(&core,1,2)==670000);
 assert(is_get_qos(&core,1,3)==-EINVAL);
 assert(is_get_qos(&core,1,UINT_MAX)==-EINVAL);
 assert(is_get_qos(&core,2,0)==-EINVAL);
 core.pdata=NULL;assert(is_get_qos(&core,0,0)==-EINVAL);
 return 0;
}
"""
 with tempfile.TemporaryDirectory() as d:
  dst=Path(d)/'bounds'
  subprocess.run(['gcc','-x','c','-std=gnu11','-Wall','-Werror','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-o',dst,'-'],input=program.encode(),check=True)
  subprocess.run([dst],check=True)
 print(root.name,'HOST MOCK 14/14')
```

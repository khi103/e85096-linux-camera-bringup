# CPUFreq와 TMU 동시 측정

부팅 구성을 유지한다. 기존 [수행기](../../tools/boot-stabilization/e850-platform-acceptance.py)의 자식 프로세스만 CPU4, CPU0에 차례로 고정해 각각 8초간 35 ms 계산과 65 ms 대기를 반복한다. 대기·부하·회복 중 정책별 scaling_cur_freq와 cpuinfo_cur_freq, vdd_cpu 설정 전압, LITTLE0·LITTLE1·G3D 온도 및 냉각 장치 상태를 순서대로 읽는다. stats에는 부하 직전과 종료 직후 두 정책의 총 전환과 time_in_state를 보존한다. 비동기 읽기이므로 한 행이 동일 시점의 하드웨어 측정값이라는 가정은 하지 않는다.

r3의 arch/arm64/boot/dts/exynos/board/erd/erd3830-pmic.dtsi에서 vdd_cpu는 BUCK1이다. drivers/regulator/s2mpu12 계열의 s2m_get_voltage_sel_regmap은 선택 레지스터를 읽는다. 실제 단자 전압은 외부 계측으로만 별도 확인한다. drivers/cpufreq/exynos-acme.c의 get_freq는 조건에 따라 domain->old를 반환할 수 있다. 두 정책의 주파수, 체류 시간과 전압 설정값을 별도로 판정한다. 기존 온도 한계와 44°C 준비 조건을 유지하며 열 제한을 유발하거나 설정을 변경하지 않는다.

이 보드의 WSL Ubuntu 재개 이력이다. 개인 자료나 학생 보드 식별자를 새 보드에 복사하지 않는다.

### 네 가지 상태 확인

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='a4c3627165704646fd5bae15648a21044e2d2096ec0d9b245bb0904de21b1cd8'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -e; for p in /sys/devices/system/cpu/cpufreq/policy*;do cd \"$p\";echo OBS=$(basename \"$p\"):$(cat scaling_driver):$(cat scaling_governor):$(cat scaling_min_freq):$(cat scaling_max_freq):$(cat cpuinfo_cur_freq):$(cat scaling_cur_freq):$(cat stats/total_trans);echo OBS=$(cat stats/time_in_state|tr ' ' : |paste -sd,);done;echo OBS=CPU:$(cat /sys/devices/system/cpu/online):$(systemctl is-system-running)","for d in /sys/class/thermal/thermal_zone*;do cd \"$d\";echo OBS=$(cat type):$(cat mode):$(cat temp):$(cat policy):$(cat trip_point_*_temp|paste -sd,):$(ls -d cdev[0-9]* |grep -Ec '^cdev[0-9]+$');done;for d in /sys/class/thermal/cooling_device*;do cd \"$d\";echo OBS=$(cat type):$(cat cur_state):$(cat max_state):$(test -r stats/total_trans && cat stats/total_trans || echo NA);done;echo OBS=FS:$(cat /sys/fs/ext4/mmcblk0p24/errors_count)","for d in /sys/class/regulator/regulator.*;do test -e \"$d/name\"||continue; n=$(cat \"$d/name\");case \"$n\" in *cpu*|*CPU*|*LIT*|*buck*|*BUCK*|*CL[01]*)echo OBS=rail:$n:$(test -r \"$d/microvolts\" && echo available || echo unavailable);;esac;done; echo OBS=rails:$(ls /sys/class/regulator|wc -l);for f in /sys/kernel/debug/{opp,regulator,clk,acpm,ect} /sys/class/hwmon/*;do test -e \"$f\"&&echo OBS=$f;done;true","for n in xterm openbox xfdesktop xfce4-panel thunar pcmanfm xdg-open xrandr dbus-run-session python3;do echo OBS=$n:$(command -v $n||echo N);done;echo OBS=SPACE:$(df -B1 --output=avail /|tail -1|tr -d ' ');echo OBS=SCRIPT:$(sha256sum /usr/local/bin/e850-desktop.py|cut -d' ' -f1);echo OBS=APP:$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -d' ' -f1);for n in setfile_ov5647.bin is_lib.bin is_rta.bin;do find /lib/firmware /vendor/firmware -name \"$n\" -printf 'OBS=%f:%s\\n' 2>/dev/null;done;true"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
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

### 기존 자료와 모의시험

```python
import re
import runpy,sys,hashlib,tempfile,types,subprocess,time,json,zipfile
from pathlib import Path as P
from unittest.mock import patch
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
need=m['need']
with patch.object(sys,'argv',['guard','--operator-present-poweroff']):
 try:m['main']()
 except RuntimeError as err:assert 'deferred' in str(err)
 else:raise AssertionError
f=P('/mnt/c/Users/Public/e850-platform-runtime-resume-20261214-233042-99f5be.zip')
assert m['sha'](f.read_bytes())=='9f0dad06c9836f08f7a53525aef25cc0808a1b5d9d148af80c0fb8f76b958c66'
with zipfile.ZipFile(f) as z:
 assert not z.testzip()
 v=json.loads(z.read('dvfs-result.json'))['cpu']
assert v['policy4']['samples']>0
exec(m['CPU_RAIL'])
class Watch:
 last=1865
 def drain(self):pass
class Child:
 def __init__(self,cmd,**kw):self.cpu=cmd[-1];self.calls=0;self.returncode=None
 def poll(self):
  self.calls+=1
  if self.calls>3:self.returncode=0
  return self.returncode
 def communicate(self,timeout):return self.cpu+' 34',None
 def kill(self):self.returncode=1
 def wait(self,timeout):return self.returncode
def read(p):
 p=str(p)
 if p.endswith('/name'):return 'vdd_cpu'
 if p.endswith('/type'):return ('thermal-cpufreq-0','thermal-cpufreq-1','thermal-gpufreq-0')[int(p[-6])]
 if p.endswith('/microvolts'):return str(u)
 if p.endswith('/cpuinfo_cur_freq'):return '546000'
 if p.endswith('/errors_count'):return err
 return '0'
def freq():return {'policy0':[546000,2002000,546000],'policy4':[546000,2002000,546000]}
def temps():return dict(LITTLE0=39000,LITTLE1=37000,G3D=37000)
def pair_guard(mon):mon.drain()
def glob(self,s):return [P('rail')] if s.startswith('regulator') else [P(str(i)) for i in range(3)]
WORKER='mock'
with patch.object(P,'glob',glob),patch.object(time,'sleep',lambda x:None),patch.object(subprocess,'Popen',Child):
 for u,err,ok in ((750000,'0',True),(499999,'0',False),(1200001,'0',False),(850000,'1',False)):
  with tempfile.TemporaryDirectory() as tmp:
   STAGE=P(tmp)
   try:observe_cpu(Watch())
   except RuntimeError:assert not ok
   else:assert ok and len(json.loads((STAGE/'cpu.json').read_bytes())['rows'])==46
print('RAIL_FIXTURES 4 POWER_HELD PRIOR_CRC_PASS')
```

### 현재 부팅 전용 검토 및 실행

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --review-cpu-rail
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --measure-cpu-rail
```

## R105 부팅 파일 목록 충돌 재현

13f7e15의 현재 부팅 경로는 STAGED에 활성본, BOOT_FILES에 교환 전 원본을 사용했다. e850-cpu-rail-d87b3126a8의 Boot file differs는 활성본 검사 이후 부하 전에 발생했다. 새 WSL 작업은 내부 목록을 조정하고 기존 부팅 제어기와 원본 파일은 보존한다.

### 생성 코드 비교

```python
import runpy,sys,ast,hashlib
from pathlib import Path as P
m=runpy.run_path(sys.argv[1])
orig=m["cpu_rail"]
def examine(review,f,ctx,private,boot,src):
 d={k:ast.literal_eval(v) for l in src.splitlines() for k,_,v in [l.partition('=')] if k in ('STAGED','BOOT_FILES','ORIG','DEST','ACTIVE','PEER')}
 print(list(d),len(d['BOOT_FILES']))
 for x in d['BOOT_FILES']:
  p=x['target_path']; i=d['STAGED'].get(p)
  print(p,x['sha256'][:8],i and i[1][:8],x['bytes'],i and i[0])
 for n,l in enumerate(src.splitlines(),1):
  if l.startswith('import ') or l.startswith('def freq') or l.startswith('def temps'):print(n,l[:140])
 assert all(d['STAGED'].get(x['target_path'],[x['bytes'],x['sha256']])==[x['bytes'],x['sha256']] for x in d['BOOT_FILES'])
 assert all(d['ORIG'][s]==d['STAGED'][d['ACTIVE']+'/'+s][1] and d['DEST'][s]==d['STAGED'][d['PEER']+'/'+s][1] for s in d['ORIG'])
 orig(review,f,ctx,private,boot,src)
m['main'].__globals__['cpu_rail']=examine
sys.argv=['m','--review-cpu-rail']
m['main']()
```

### 정상과 반례

```python
import runpy,copy,hashlib
from pathlib import Path as P
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
f=m['installed_profile']
def get(k):
 b=P('/tmp/e850-itmon-pair-7bnqyoow',k,'trial-initramfs.cpio.gz').read_bytes()
 return [len(b),hashlib.sha256(b).hexdigest()]
old,live=map(get,['current','candidate'])
a='/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz'
b=m['PAIR_DIR']+'/trial-initramfs.cpio.gz'
p={'boot_files':[dict(target_path=q,bytes=old[0],sha256=old[1]) for q in (a,'image','dtb')]}
manifest={a:live,b:old,'dtb':old}
prior=copy.deepcopy(p)
assert f(p,manifest)['boot_files'][0]['sha256']==live[1] and p==prior
for fault in ({a:old},{b:live},{'dtb':live},{a:[1,live[1]]}):
 try:f(p,manifest|fault)
 except RuntimeError:pass
 else:raise AssertionError
print("INSTALLED_PAIR 5")
```

## CPU 부하 결과

2158826 실행. cpu.json은 개인 보관한다. 표본 156개 중 두 주파수 인터페이스가 동시에 일치한 행은 111개다. 정책 0이 2002000 kHz, 정책 4가 546000 kHz일 때 1125000 µV 81행, 둘 다 546000 kHz일 때 637500 µV 15행. 비동기 전환 중 예외가 있다. CPU4 부하 중 해당 정책의 cpuinfo_cur_freq는 546000 kHz 44행과 표에 없는 값 15행이다. cpufreq_stats.c의 cpufreq_stats_record_transition은 정확한 표 색인이 없으면 갱신하지 않는다. 실제 발진 주파수를 증명하지 않는다.

## ACME 주파수 표 선택 수정 후보

벤더 커널 3b6b9ca5103485746684be1921bc01c0c04c8420의 drivers/cpufreq/exynos-acme.c는 .target 드라이버다. 이 파일에는 기존 로컬 변경이 없었다. r3 산출물의 디버그 심벌을 제외한 결과가 현재 적용본 8325908c…와 바이트 단위로 일치한다. schedutil은 cpufreq_driver_resolve_freq를 호출한다. .target_index와 .resolve_freq가 모두 없으면 범위 내 중간값이 그대로 반환된다. ACME의 도메인 캐시와 통계는 다를 수 있다. 이 경로로 15개 관측값 누락을 설명할 수 있으나 실제 클럭에 어떤 값이 전달됐는지는 미확정이다.

[학생 수정](../../tools/boot-stabilization/exynos-acme-resolve.patch)은 governor 요청에 정책 범위의 지원 주파수 중 요청 이상 최솟값, 없으면 범위 내 최고값을 사용한다. 열 한계나 전압을 강제하지 않는다. 소스 원본과 기존 빌드 출력에 쓰지 않는다. 처음 작성한 패치의 마지막 문맥이 부족해 git apply 검사에서 거부됐고 원본으로부터 diff를 다시 생성했다. WSL 재현 시 아래 빌드 뒤 실제 출력 경로로 모의 시험 폴더를 대체한다. 적용 전에는 두 정책의 통계 누락과 카메라 요구를 함께 검토하고 기존 부팅 및 복구본을 보존한다.

### 별도 모듈 빌드

```bash
set -euo pipefail
root=$PWD
base=$HOME/soc-project/linux510-out-base/r3-regdb-6eyv3jp4
src=$base/vendor-src
o=$base/build
p=$root/tools/boot-stabilization/exynos-acme-resolve.patch
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
umask 077
work=$(mktemp -d /tmp/e850-acme-XXXXXXXX)
echo "$work"
test "$(git -C "$src" rev-parse HEAD)" = 3b6b9ca5103485746684be1921bc01c0c04c8420
echo "7273ba4436de8c5da8176253f0e2fb55c1eb3c7cfb1b9c4f3879dca0fa4d0abc  $src/drivers/cpufreq/exynos-acme.c
ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777  $o/.config
cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6  $o/Module.symvers" | sha256sum -c -
old=/tmp/e850-itmon-pair-7bnqyoow/candidate/core/exynos_acme.ko
llvm-strip --strip-debug -o - "$o/drivers/cpufreq/exynos-acme.ko" |cmp - "$old"
new=$work/drivers/cpufreq
out=$work/build
mkdir -p "$new" "$out/arch/arm64"
cp -a "$o"/{.config,Module.symvers,include,scripts,Makefile} "$out/"
cp -a "$o/arch/arm64/include" "$out/arch/arm64/"
cp "$src"/drivers/cpufreq/exynos-acme.{c,h} "$new/"
printf '%s\n' 'obj-m += exynos-acme.o' >"$new/Makefile"
(cd "$work";git apply --unidiff-zero --check "$p";git apply --unidiff-zero "$p";test "$(grep -c 'static unsigned int exynos_cpufreq_resolve_freq(' "$new/exynos-acme.c")" = 1)
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$work/build.log" 2>&1 || { tail -15 "$work/build.log"|cut -c1-190;exit 1; }
grep -Ei 'WARN|error' "$work/build.log" || true
ko=$work/exynos_acme.ko
llvm-strip --strip-debug -o "$ko" "$new/exynos-acme.ko"
for name in vermagic depends name;do test "$(modinfo -F "$name" "$ko")" = "$(modinfo -F "$name" "$old")";done
modprobe --dump-modversions "$old"|sort > "$work/old.abi"
modprobe --dump-modversions "$ko"|sort > "$work/new.abi"
diff -u "$work/old.abi" "$work/new.abi"|head -20
wc -l "$work/new.abi"
sha256sum "$p" "$ko" "$new/exynos-acme.c"
llvm-nm "$ko" |grep exynos_cpufreq_resolve_freq
```

### 실제 함수 경계 확인

```bash
set -eu
cd /tmp/e850-acme-cyAiBUTv
python3 -I - <<'PY'
from pathlib import Path
s=Path('drivers/cpufreq/exynos-acme.c').read_text()
a=s.index('static unsigned int exynos_cpufreq_resolve_freq(')
b=s.index('\n}',a)+2
assert '.resolve_freq\t= exynos_cpufreq_resolve_freq,' in s
Path('test.c').write_text("""
#include <assert.h>
#include <stdio.h>
#define READ_ONCE(x) (x)
#define unlikely(x) (x)
struct cpufreq_frequency_table { unsigned frequency; };
struct cpufreq_policy {unsigned min, max; struct cpufreq_frequency_table *freq_table; int cached_resolved_idx;};
#define cpufreq_for_each_valid_entry_idx(p,t,i) for (i=0,p=t;i<12;i++,p++) if(p->frequency)
""" + s[a:b] + """
int main(void) {
 unsigned f[]={546000,650000,806000,949000,1053000,1157000,1300000,1456000,1586000,1742000,1846000,2002000};
 unsigned obs[]={794250,1813334,933549,1449201,1251250,1011752,1050854,789362,821132,664726,676945,623181,608518,579191,564528};
 struct cpufreq_frequency_table t[12];
 unsigned count=0;
 for(int dir=0;dir<2;dir++){
  for(int i=0;i<12;i++) t[i].frequency=f[dir?11-i:i];
  for(int lo=0;lo<12;lo++) for(int hi=lo;hi<12;hi++){
   struct cpufreq_policy p={f[lo],f[hi],t,-1};
   for(int j=0;j<51;j++){
    unsigned req=j<15?obs[j]:f[(j-15)/3]+((j-15)%3)-1;
    int exp=lo;while(exp<hi && f[exp]<req)exp++;
    assert(exynos_cpufreq_resolve_freq(&p,req)==f[exp]);
    assert(t[p.cached_resolved_idx].frequency==f[exp]);count++;
   }
  }
 }
 struct cpufreq_policy p={546000,2002000,t,-1};
 for(int i=0;i<12;i++)t[i].frequency=0;
 assert(exynos_cpufreq_resolve_freq(&p,800000)==0 && p.cached_resolved_idx==-1);
 printf("PASS %u + empty\\n",count);
}
""")
PY
cc -Wall -Werror -O2 test.c -o test
./test
```

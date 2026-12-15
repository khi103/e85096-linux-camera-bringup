# 12월 15일 OV5647 촬영과 기본 서비스 복귀 실패

기준 `028df33`. 기존 WSL Ubuntu에서 수행한 호스트 작업과 읽기 전용 관찰이다. 신규 설치에는 사용하지 않는다. 모듈, 개인 로그, 벤더 소스 원본은 비공개로 보존했다.

## 센서 측정

비공개 결과 폴더를 pathlib.Path 객체 d로 지정하고 hashlib, io, zipfile, json을 import한 뒤 판독했다. kernel.kmsg의 DMA 간격과 사용자 공간의 쌍 반환 이후 다음 제출 직전까지의 시간은 서로 다른 기준이다. 이 두 지표만으로 지속 영상 FPS를 추정하지 않는다.

```python
p=d/'target-result.zip'
print('length',p.stat().st_size)
if p.stat().st_size==846135:
 b=p.read_bytes()
 assert hashlib.sha256(b).hexdigest()=='575b0283a7a5e92599d22544b93f52e0cfcb9ce31eba66cfea69c0465a13bfc2'
 z=zipfile.ZipFile(io.BytesIO(b));assert z.testzip() is None
 lines=z.read('kernel.kmsg').decode(errors='replace').splitlines()
 print([(x,sum(x.lower() in l.lower() for l in lines)) for x in ('start/end overlapped','Lost start interrupt','Lost end interrupt','DTP detected','CSIS_ERR','dvfs table is NOT selected','is_video_poll is fail','shot mismatch','Unexpected interrupt latency')])
 print([(row.split(',')[1:3],row.split('VC0]')[-1][:29]) for row in lines if 'VC0]' in row and 'DMA on' in row])
 print([l.split(';')[-1][:90] for l in lines if 'shot mismatch' in l])
 for i in (0,1):
  t=json.loads(z.read(f'cycle{i}.json'));a=z.read(f'cycle{i}-sample.raw')
  fs=t['frames']
  print(i,t['rc'],len(fs),len(set(f['pixel_sha256'] for f in fs)),len(a),hashlib.sha256(a).hexdigest())
  print('pair ms',[round((f['done_ns']-f['queued_ns'])/1e6,3) for f in fs],'gap ms',[round((n['queued_ns']-f['done_ns'])/1e6,3) for n,f in zip(fs[1:],fs)])
 print([l[:74] for l in lines if 'start/end overlapped' in l][:4])
```

## 기본 플랫폼 서비스와 온도 보호 확인

startup.py는 기존 exynos-tmu의 온도 영역 3개와 하드웨어 차단 설정을 확인한 후 다음 21개 모듈을 초기화한다. 여기서 중단되면 Wi-Fi·Tailscale·GUI가 시작되지 않을 수 있다. 기존 코드의 -16은 device_trylock 실패, 드라이버 데이터 부재, mutex_trylock 실패를 구분하지 않았다. 이번 [학생 수정](../../tools/platform/e850_tmu_init_read.c)은 장치 참조와 잠금을 모두 반환한 후 명확한 잠금 경합에 한해 2~3 ms씩 최대 7회 기다린다. 매번 동일한 검사를 수행한다. 데이터 부재, 상태 불일치 및 지속 경합은 실패로 유지한다. 모듈 삽입과 부팅 자체는 자동 재시도하지 않는다. 새 서비스 후보는 이번 삽입 이후의 새 온도 증거만 검사한다.

WSL Ubuntu 저장소 루트에서 같은 셸로 실행한다. 기존 r3·Clang r450784e 환경을 쓰는 호스트 후보 단계다. 아래 시험에서 모의 함수는 실제 보드의 레지스터나 온도에 접근하지 않는다.

```bash
set -euo pipefail
base="$HOME/soc-project/linux510-out-base/r3-integrated-step49-p0kdic1g"
old="$HOME/soc-project/linux510-out-base/r3-tmu-init-h00p_hcg/snapshot.ko"
root=$(mktemp -d /tmp/e850-tmu-XXXXXXXX)
echo "$root"
echo "bc525d6da8fbafac7247755c8f7287c67d127f9d6db67741acfbd4945e63f020  $old" |sha256sum -c -
echo "ae4ec0efa68d0c1311a1fcf1780124a9397ffc5ab6245cdb67a044fa1d0a40a1  $base/vendor-src/drivers/thermal/samsung/exynos_tmu.h" |sha256sum -c -
cp -a "$base/build" "$root/build"
mkdir "$root/module"
cp tools/platform/{Makefile,e850_tmu_init_read.c} "$root/module/"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$root/module" -j2 modules > "$root/build.log" 2>&1 || { tail -20 "$root/build.log" |cut -c1-200; exit 1; }
for f in .config Module.symvers include/config/kernel.release; do cmp "$root/build/$f" "$base/build/$f"; done
ko="$root/module/e850_tmu_init_read.ko"
test -z "$(modinfo -F signer "$ko")"
llvm-strip --strip-debug -o "$root/snapshot.ko" "$ko"
for f in vermagic name depends; do test "$(modinfo -F "$f" "$old")" = "$(modinfo -F "$f" "$root/snapshot.ko")"; done
modprobe --dump-modversions "$root/snapshot.ko" |sort > "$root/new.crc"
modprobe --dump-modversions "$old" |sort > "$root/old.crc"
awk 'NR==FNR { c[$2]=$1; next } !($2 in c) || c[$2]!=$1 {print "mismatch",$2; bad++} END{print FNR, "imports",bad+0,"mismatches";exit (bad || !FNR)}' "$root/build/Module.symvers" "$root/new.crc"
comm -3 "$root/old.crc" "$root/new.crc"
wc -c "$root/snapshot.ko"
sha256sum "$root/snapshot.ko" "$ko" tools/platform/*
python3 -I - "$root" <<'PY'
import os,sys,hashlib,runpy,json
from pathlib import Path
os.umask(0o077)
root=Path(sys.argv[1])
h=lambda b:hashlib.sha256(b).hexdigest()
a=runpy.run_path('tools/boot-stabilization/e850-install-autonomous-trial.py')
prep=a['load'](a['PREP'],a['PREP_SHA'])
f,m=a['members'](a['checked'](a['P']/a['PKG'],a['PKG_SHA']),a['PKG_SHA'])
old=a['adapt'](prep,f,m,json.loads(f['deployment/opt/e850-platform/startup-plan.json'])['bootargs'])
observed={'startup.py':'e21e6c6e6f0863f6e57c6a6090b41a63f5dcda60cce735f27d8d4d78bd8cc6ce','startup-plan.json':'f5e1b863827250d8ce905e83c1e49b26bf3aff189711492e86c76e749b78a952','snapshot.ko':'bc525d6da8fbafac7247755c8f7287c67d127f9d6db67741acfbd4945e63f020','authorized':'eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632','fimc-is.ko':'cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f','e850-platform.service':'ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2'}
assert {n:h(b) for n,b in old.items()}==observed
ko=(root/'snapshot.ko').read_bytes()
assert len(ko)==17224 and h(ko)=='bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a'
plan=a['once'](old['startup-plan.json'].decode(),observed['snapshot.ko'],h(ko)).encode()
assert json.loads(plan)==dict(json.loads(old['startup-plan.json']),snapshot_sha=h(ko))
src=a['once'](old['startup.py'].decode(),"identity(HERE/'snapshot.ko',16712,PLAN['snapshot_sha'])","identity(HERE/'snapshot.ko',17224,PLAN['snapshot_sha'])")
src=a['once'](src,"mon.drain();activate_one(HERE/'snapshot.ko','e850_tmu_init_read',mon)","mon.drain();snapshot_start=len(mon.text);activate_one(HERE/'snapshot.ko','e850_tmu_init_read',mon)")
i=src.index("        need(all(any(re.search(r'E850_TMU_INIT")
j=src.index('\n',i)
oldcheck=src[i:j]
assert oldcheck.count('in mon.text')==2
src=a['once'](src,oldcheck,oldcheck.replace('in mon.text','in mon.text[snapshot_start:]'))
compile(src,'startup.py','exec')
new={'startup.py':src.encode(),'startup-plan.json':plan,'snapshot.ko':ko}
for name,items in [('baseline',old),('candidate',new)]:
 d=root/name
 d.mkdir(mode=0o700)
 for n,b in items.items():
  with (d/n).open('xb') as out:out.write(b)
  assert h((d/n).read_bytes())==h(b)
  if name=='candidate':print(n,len(b),h(b))
print('HOST_SERVICE_BIND_PASS')
PY
python3 -I - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
s=Path('tools/platform/e850_tmu_init_read.c').read_text()
assert 'if (!d) {\n        ret = -ENODEV;' in s
assert s.count('readl(')==5 and 'writel(' not in s
gate=s[s.index('static int inspect_ready_zone'):s.index('static int __init')]
mock=r"""
#include <errno.h>
#include <assert.h>
#include <stdio.h>
enum lock_stage { LOCK_NONE, LOCK_DEVICE, LOCK_TMU };
static const char *zones[] = {"LITTLE0", "LITTLE1", "G3D"};
static unsigned attempts, sleeps, collisions, stage;
static int terminal;
static void usleep_range(int a,int b) {
 assert(a==2000 && b==3000 && attempts==sleeps+1 && attempts<8);
 sleeps++;
}
static int inspect_zone(unsigned int i, enum lock_stage *busy) {
 assert(i==1);
 *busy=LOCK_NONE;
 if (++attempts<=collisions) { *busy=stage;return -EBUSY; }
 return terminal;
}
#define pr_info(...) ((void)printf(__VA_ARGS__))
"""
tests=r"""
int main(void) {
 const int cases[][6]={
 {0,0,0,0,1,0},{1,1,0,0,2,1},{2,7,0,0,8,7},{2,8,0,-EBUSY,8,7},
 {0,0,-EBUSY,-EBUSY,1,0},{0,0,-ENODEV,-ENODEV,1,0},
 {1,2,-EINVAL,-EINVAL,3,2},{2,1,-EIO,-EIO,2,1}};
 for(unsigned i=0;i<8;i++){
  const int *t=cases[i];stage=t[0];collisions=t[1];terminal=t[2];
  attempts=sleeps=0;
  assert(inspect_ready_zone(1)==t[3]);
  assert(attempts==t[4] && sleeps==t[5]);
 }
 puts("HOST_TMU_LOCK_CASES_PASS 8");
}
"""
with TemporaryDirectory() as d:
 exe=Path(d)/'test'
 subprocess.run(['cc','-std=c11','-Werror','-x','c','-o',str(exe),'-'],input=(mock+gate+tests).encode(),check=True)
 print(subprocess.check_output([exe],text=True).splitlines()[-1])
PY
python3 -I - "$root" <<'PY'
import sys,json,re
from pathlib import Path
p=Path(sys.argv[1])
s=(p/'candidate/startup.py').read_text()
line=next(x.strip() for x in s.splitlines() if "need(all(any(re.search(r'E850_TMU_INIT" in x)
assert line.count('in mon.text[snapshot_start:]')==2
plan=json.loads((p/'candidate/startup-plan.json').read_bytes())
bad="E850_TMU_INIT STOP zone=LITTLE1 ret=-16"
print('PLAN_MATCH',bool(re.search(plan['fault'],bad,re.I)),bool(re.search(plan['benign'],bad)))
def need(ok,reason):
 if not ok:raise RuntimeError(reason)
lines=['E850_TMU_INIT zone='+z+' id=1 cached_probe=3 hw_probe=3 core=1 trip=1 status=0' for z in ('LITTLE0','LITTLE1','G3D')]+['E850_TMU_INIT COMPLETE read-only; no thermal state changed']
for after,expected in [(lines,True),([bad],False),(lines[1:],False),(lines[:-1],False),([x.replace('trip=1','trip=0') for x in lines],False),(['E850_TMU_INIT busy zone=LITTLE1 lock=tmu attempt=1']+lines,True)]:
 mon=type('M',(),{'text':lines+[bad]+after})
 snapshot_start=len(lines)+1
 try:exec(line);ok=True
 except RuntimeError:ok=False
 assert ok==expected
print('FRESH_SNAPSHOT_CHECK_PASS 6')
PY
```

## ITMON과 debug-kinfo

삼성 ITMON 원본의 keepdata magic 실패는 예약 메모리에 기대한 표가 없음을 뜻한다. probe가 -EFAULT를 -ENOMEM으로 바꾸는 문제와 매핑 해제 및 메모리 할당 실패 처리를 수정했다. 올바른 원본 표와 부팅 단계의 전달 경로가 필요하다. 임의로 채우거나 재적재하지 않는다.

s5e3830-debug.dtsi에서 dss-debug-kinfo와 debug-kinfo는 같은 예약 영역을 참조한다. Google의 내장 debug_kinfo_probe가 기다리는 rmem->priv를 삼성 공급자 모듈이 설정한다. 이번 부팅에서는 공급자가 적재되지 않았다. 두 구조체의 크기, 정렬 및 페이지 배열 할당을 확인하고 실패를 정상으로 보고하지 않도록 수정했다. 진단 메모리에 기록하는 모듈이므로 승인 전 실기기 적재는 하지 않는다. 기존 저작권과 GPL 고지는 원본에 유지한다.

아래는 [학생 패치](../../tools/boot-stabilization/exynos-debug-probe-errors.patch)로 빌드 입력을 재현하는 명령이다. 문맥 없는 패치이므로 입력 해시 검사 후에만 적용한다. 별도 복사본에 재적용해 빌드한 C 파일과 바이트 비교했다.

```bash
set -euo pipefail
base=$HOME/soc-project/linux510-out-base/r3-residual-ov5647-xchoe938
d=drivers/soc/samsung/debug
src=$base/vendor-src
root=$(mktemp -d /tmp/e850-debug-XXXXXXXX)
echo "$root"
mkdir -p "$root/$d" "$root/drivers/staging/android"
cp -a "$base/build" "$root/build"
cp "$src/$d"/{exynos-itmon.c,exynos-itmon-local.h,debug-snapshot-debug-kinfo.c} "$root/$d/"
cp "$src/drivers/staging/android/debug_kinfo.h" "$root/drivers/staging/android/"
grep -E '^obj-\$\(CONFIG_(EXYNOS_ITMON|DEBUG_SNAPSHOT_DEBUG_KINFO)\)' "$src/$d/Makefile" >"$root/$d/Makefile"
test "$(wc -l < "$root/$d/Makefile")" -eq 2
(cd "$root"
echo "54558a2edbbd5273d0b9ed5477d8dcbe962e64cf80c44acd18ee57721fb0ba1e  $d/exynos-itmon.c" | sha256sum -c -
echo "f7ecd7ddad6bb0a70930204ed8671038fa3c66fe9d6276414de214045b1d1c95  $d/debug-snapshot-debug-kinfo.c" | sha256sum -c -
test -e build/Module.symvers
cat "$d/Makefile"
sha256sum build/.config build/Module.symvers)
git -C "$root" apply --unidiff-zero --check "$PWD/tools/boot-stabilization/exynos-debug-probe-errors.patch"
git -C "$root" apply --unidiff-zero "$PWD/tools/boot-stabilization/exynos-debug-probe-errors.patch"
set -euo pipefail
base=$HOME/soc-project/linux510-out-base/r3-residual-ov5647-xchoe938
d=drivers/soc/samsung/debug
src=$base/vendor-src
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
make -C "$src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$root/$d" -j2 modules > "$root/build.log" 2>&1 || { tail -20 "$root/build.log" |cut -c1-200; exit 1; }
tail -18 "$root/build.log" |cut -c1-180
for f in .config Module.symvers include/config/kernel.release; do cmp "$root/build/$f" "$base/build/$f"; done
for m in exynos-itmon debug-snapshot-debug-kinfo; do
 llvm-strip --strip-debug -o "$root/$m.ko" "$root/$d/$m.ko"
 sha256sum "$root/$m.ko"
 modinfo -F vermagic "$root/$m.ko"
 modinfo -F depends "$root/$m.ko"
 modprobe --dump-modversions "$root/$m.ko" >"$root/$m.crc"
 awk 'NR==FNR { c[$2]=$1; next } !($2 in c) || c[$2]!=$1 {print "mismatch",$2; bad++} END{print FNR, "imports",bad+0,"mismatches";exit (bad || !FNR)}' "$root/build/Module.symvers" "$root/$m.crc"
done
```

## COM12 관측 이력

사용한 Python 표준입력 본문이다. 보드에서 직접 실행하지 않는다. WSL python3 -I - 뒤의 인자는 현재 boot ID의 SHA-256과 dry 또는 live였다. 첫 본문은 JSON 저장 이후 마지막 출력에서 observations 키 오류가 있었고 BUG: 단순 검색에 debug:도 포함했다. 원본 보존용이며 그대로 재실행하지 않는다. [교정 내역](../SCRIPT_ENGINEERING_KO.md)을 따른다. 두 번째 본문은 파일 해시와 장치 상태를 확인했다.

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
extra=[
"""echo FAILED=$(systemctl list-units --failed --no-legend --plain --no-pager |wc -l); for u in e850-wifi e850-remote-dns e850-tailscaled e850-access; do echo SERVICE=$u:$(systemctl show --value -p ActiveState $u.service):$(systemctl show --value -p Result $u.service); done; systemctl list-units --all 'e850-desktop@*.service' --no-legend --plain --no-pager|awk '{print "GUI="$2":"$3":"$4}'; awk '{n++;if($5!="Live") b++} END {print "LIVE="(n-b)":"n}' /proc/modules; echo TAINT=$(cat /proc/sys/kernel/tainted)""",
"""for n in dss-debug-kinfo debug-kinfo ITMON.0 ITMON@0; do d=/sys/bus/platform/devices/$n; if test -d "$d"; then if test -L "$d/driver"; then echo BOUND=$n; else echo UNBOUND=$n; fi; fi; done; if test -r /sys/kernel/debug/devices_deferred; then awk '{print "DEFER="$1}' /sys/kernel/debug/devices_deferred; fi; find /lib/modules/$(uname -r) -name '*kinfo*.ko*' -printf 'KINFO=%f\\n'; echo KINFO_MODULE=$(test -d /sys/module/debug_snapshot_debug_kinfo && echo Y || echo N); echo ITMON_MODULE=$(test -d /sys/module/exynos_itmon && echo Y || echo N)""",
"""journalctl -k -b -o cat --no-pager |grep -Eio 'Invalid Keep data of ITMON|modalias failure on .*/but_zones|probe of ITMON[^ ]* failed with error -[0-9]+|Unexpected interrupt latency|I/O error|EXT4-fs error|DTP detected|BUG:|Oops:|kernel panic|thermal shutdown|deferred probe pending|Failed to register cpuidle|regulatory.db is malformed|firmware: failed to load [A-Za-z0-9._/-]+' |sort |uniq -c |awk '{$1=$1;gsub(/ /,"_");print "EVENT="$0}'; echo JOURNAL=$(journalctl -k -b -o cat --no-pager|wc -l)"""]
lines,marks=m['commands'](helper,port,token)
lines,marks=lines[:1],marks[:1]
extra.insert(0,"""for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat $z/type):$(cat $z/temp):$(cat $z/mode); done; echo EMUL=$(cat /sys/kernel/debug/exynos-thermal/emul_call); lsmod | awk 'NR>1{print "MOD="$1}'; journalctl -b -k -o cat --no-pager | grep '^E850_TMU_INIT'|awk '{print "INIT="$2":"$3":"$4}'; echo DAEMON=$(systemctl show --value -p ActiveState e850-platform.service); echo SNAP=$(sha256sum /opt/e850-platform/snapshot.ko|cut -d" " -f1); echo LOG=$(wc -c </run/e850-platform-startup.kmsg)""")
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels)
res=preflight.parse(rc,stdout,count)
got=re.findall(rb'(?m)^ID=([0-9a-f-]{36})\s*$',stdout)
assert len(got)==1
res={'steps':res['steps'],'boot_sha256':hashlib.sha256(got[0]).hexdigest(),'status':'COLLECTED' if rc==0 and stdout.count(b'PHASE=COMPLETE')==1 else 'INCOMPLETE'}
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-ov-deferred-return-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],res['observations'],res['details'])
```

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
extra=[
"""cd /opt/e850-platform || exit 24; for x in startup.py startup-plan.json authorized fimc-is.ko snapshot.ko /etc/systemd/system/e850-platform.service /run/e850-platform-startup.log /run/e850-platform-startup.kmsg; do echo FILE=${x##*/}:$(sha256sum "$x" |cut -d" " -f1); done; systemctl list-units --failed --plain --no-legend --no-pager|awk '{print "FAILUNIT="$1}'; echo EARLIEST=$(python3 -I -c 'import os; f=os.open("/dev/kmsg",os.O_RDONLY|os.O_NONBLOCK);os.lseek(f,0,0);print(os.read(f,65536).split(b",")[1].decode())'); echo DEVS=$(find /dev -maxdepth 1 -name 'video*' |wc -l)""",
"""journalctl -b -k -o cat --no-pager |grep -E '^E850_TMU_INIT|Unexpected interrupt latency|EXT4-fs error|I/O error|[[:space:]]BUG:' |sed -E 's/[^[:alnum:]=.-]/_/g;s/^/KERNEL=/'|cut -c1-108; test "$(systemctl show --value -p ActiveState e850-platform.service)" = failed && echo STATE=failed; for n in /sys/bus/platform/devices/10070000.*; do echo TDRIVER=${n##*/}:$(basename "$(readlink -f "$n/driver")"); done; for c in /sys/class/thermal/cooling_device*; do echo COOL=$(cat "$c/type"):$(cat "$c/max_state"); done; echo GFX=$(find /sys/class/devfreq/ -mindepth 1 -maxdepth 1|wc -l)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

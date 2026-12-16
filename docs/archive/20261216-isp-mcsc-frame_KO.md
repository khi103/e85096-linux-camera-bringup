# Exynos 850 ISP 출력의 튜닝 선택과 프레임 오류 전파

기준 5421799. [기존 3AA 입력](20261216-isp-input_KO.md)과 [MCSC 튜닝 적재](20261216-isp-tuning_KO.md)에 이어 실제 OV5647 후보의 출력 코드를 확인했다. 기존 보드의 정상 부팅, 기존 RAW 실측, 저장된 카메라 모듈은 그대로다.

## 벤더 경로와 수정 근거

- PABLO v8.20.0의 is-config.h 103행은 DISABLE_SETFILE을 주석 처리한다. is-device-ischain.c의 is_itf_setfile과 is-interface-wrap.c 50·266·340·667행에서 이 옵션을 정의하면 적재·적용·삭제를 건너뛴다. is_hardware_grp_shot 호출은 계속 남는다. 이 분기에서 대체 튜닝을 생성하는 코드는 확인되지 않았다. 옵션을 변경하지 않았다.
- 이전 후보의 is-hw-mcscaler-v3.c 250행은 cur_setfile을 NULL로 초기화한다. 1162행은 센서 위치와 인스턴스에 해당하는 선택을 저장한다. 1643·1833행의 크기 변경 계수와 2324행의 색 범위 제한값은 이 포인터를 사용한다. 2326행은 두 원소 배열에 yuv_range를 사용한다. 일부 색 범위에 기본값이 있어도 전체 경로를 보장하지 않는다.
- 900행 is_hw_mcsc_update_register는 일곱 함수의 결과를 같은 변수에 덮어썼다. 796행과 3068행은 is_hw_mcsc_update_param 결과를 버렸다. 상위 is-hw-control.c 960행에서 shot 오류를 처리하려면 하위에서 실패를 반환해야 한다. 이는 소스에서 확인한 결함이다. 기존 RAW 순번 오류의 원인으로 확정하지 않는다.
- [학생 패치](../../tools/boot-stabilization/isp-mcsc-frame.patch)는 스트림·출력 범위, HW_TUNESET, 현재 선택, 활성 DMA 출력의 색 범위를 먼저 확인한다. 첫 오류를 유지하고 shot의 잠금을 해제한 뒤 RDMA 전에 반환한다. 복구 경로는 보관된 매개변수와 reset 및 update의 반환값을 확인한다. 다른 센서 값을 넣거나 적재 검사를 우회하지 않는다.
- 공식 [Android 13 erd850](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850/-/tree/b15a82a94da414496f2ff2d283e368f9d4c008bd/firmware/camera)의 [라이브러리 두 개](20261215-isp-source_KO.md)를 로컬에서 해시 대조했다. is_lib.bin의 AWB·LSC·튜닝 관련 진단 문자열과 공개 interface/is-interface-ddk.h의 생성·적용·삭제 인터페이스로 OV5647 초기 데이터를 만드는 방법은 확인되지 않았다. 문자열은 실행 결과나 호환성 증명이 아니다. 공개 검색에서 이전 Exynos5 예시는 발견했지만 이 보드의 지원 규격은 확보하지 못했다. [파일 구조와 내부 데이터](20261216-isp-pack_KO.md), [공급처 확인 항목](20261216-isp-tuning_KO.md)을 구분한다.

## 검증 범위

실제 두 함수 본문을 추출하되 주변 레지스터·입출력 함수는 호스트 대역을 사용했다. 잘못된 인스턴스·위치·선택·경계 등 7건, 비활성 출력 2건 및 두 색 범위에서 성공과 10개 오류 위치 각각을 확인했다. 이후 잠금 해제와 복구 분기의 오류 반환은 소스 검사다. 실측은 호환 OV5647 자료와 관리자 경로를 확보하고 후보를 별도로 시험할 때 진행한다. 다음 절의 /tmp 경로는 실험 당시의 독립 작업 공간이다.

### WSL Ubuntu 증분 빌드

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-mcsc-frame.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-mcsc-frame-XXXXXXXX)
echo "$work"
echo "d670dbc006558eb2cdabe986749da5e768d04cf33a6c5a9c90e5e41762757b53  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-ispinput-VD3jy0Nj/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "0856840d209792425e5f8e95b5a1b9251e651f059802ed358c06cf33ec0bb148  $old/hardware/is-hw-mcscaler-v3.c" | sha256sum -c -
 cp -a "/tmp/e850-ispinput-VD3jy0Nj/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/hardware/is-hw-mcscaler-v3.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-hw-mcscaler-v3.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-hw-mcscaler-v3.o' "$root/build.log"
 if grep -E 'warning:|error:' "$root/build.log";then exit 1;fi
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

### WSL Ubuntu 실제 수정 함수의 호스트 시험

```bash
python3 -I - <<'PY'
from pathlib import Path
import tempfile,subprocess,hashlib
f='drivers/media/platform/exynos/camera/hardware/is-hw-mcscaler-v3.c'
old=Path('/tmp/e850-ispinput-VD3jy0Nj/ov5647-xchoe938')/f
assert hashlib.sha256(old.read_bytes()).hexdigest()=='0856840d209792425e5f8e95b5a1b9251e651f059802ed358c06cf33ec0bb148'
patch=Path('tools/boot-stabilization/isp-mcsc-frame.patch').resolve()
assert hashlib.sha256(patch.read_bytes()).hexdigest()=='d670dbc006558eb2cdabe986749da5e768d04cf33a6c5a9c90e5e41762757b53'
stub=r'''
#include <stdint.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
typedef uint32_t u32;
#define ARRAY_SIZE(x) (sizeof(x)/sizeof(*(x)))
#define IS_STREAM_COUNT 2
#define SENSOR_POSITION_MAX 2
#define MCSC_OUTPUT0 0
#define DMA_OUTPUT_COMMAND_DISABLE 0
#define DMA_OUTPUT_COMMAND_ENABLE 1
#define FIMC_BUG(x) assert(!(x))
#define HW_TUNESET 0
#define test_bit(i,p) ((*(p)>>(i))&1)
#define mserr_hw(...)
#define msdbg_hw(...)
struct is_hw_mcsc_cap {u32 max_output;};
struct is_hardware {u32 sensor_position[2];};
struct is_hw_ip {void *priv_info;struct is_hardware *hardware;u32 state;};
struct hw_mcsc_setfile {u32 sc_bchs[2];};
struct is_hw_mcsc {struct hw_mcsc_setfile *cur_setfile[2][2];u32 instance,prev_hwfc_output_ids,out_en;};
struct output {u32 dma_cmd,yuv_range,plane,hwfc;};
struct mcs_param {int input;struct output output[2];};
static struct is_hw_mcsc_cap cap0={1};
#define GET_MCSC_HW_CAP(h) (&cap0)
static int step,fail;
static int stage(void){++step;return step==fail?-step:0;}
#define is_hw_mcsc_otf_input(...) stage()
#define is_hw_mcsc_dma_input(...) stage()
#define is_hw_mcsc_update_djag_register(...)
#define hw_mcsc_check_size(...)
#define is_hw_mcsc_poly_phase(...) stage()
#define is_hw_mcsc_post_chain(...) stage()
#define is_hw_mcsc_flip(...) stage()
#define is_hw_mcsc_otf_output(...) stage()
#define is_hw_mcsc_dma_output(...) stage()
#define is_hw_mcsc_output_yuvrange(...) stage()
#define is_hw_mcsc_hwfc_output(...) stage()
#define is_scaler_set_wdma_pri(...)
#define is_hw_mcsc_hwfc_mode(...) stage()
#define is_hw_mcsc_size_dump(...)
'''
cases=r'''
int main(void){
 struct is_hardware hardware={{1,0}};
 struct hw_mcsc_setfile sf={0};
 struct is_hw_mcsc m={.out_en=1};
 struct is_hw_ip ip={&m,&hardware,1};
 struct mcs_param p={.output={{1,0,0,0}}};
 #define RUN(i) is_hw_mcsc_update_param(&ip,&p,i)
 #define HOLD(i) do {step=0;assert(RUN(i)==-EINVAL && !step);}while(0)
 HOLD(0);
 m.cur_setfile[1][0]=&sf;
 HOLD(1);HOLD(2);
 ip.state=0;HOLD(0);ip.state=1;
 cap0.max_output=3;HOLD(0);cap0.max_output=1;
 hardware.sensor_position[0]=2;HOLD(0);hardware.sensor_position[0]=1;
 p.output[0].yuv_range=2;HOLD(0);
 m.out_en=0;step=0;assert(RUN(0)==0);m.out_en=1;
 p.output[0].dma_cmd=0;step=0;assert(RUN(0)==0);p.output[0].dma_cmd=1;
 for(int y=0;y<2;y++){
  p.output[0].yuv_range=y;
  for(fail=0;fail<=10;fail++){
   step=0;
   assert(RUN(0)==-fail && step==(fail?fail:10));
  }
 }
 puts("MCSC host 7 invalid + 2 inactive + 22 output cases OK");
}
'''
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/f;p.parent.mkdir(parents=True);p.write_bytes(old.read_bytes())
 subprocess.run(['git','apply','--unidiff-zero',str(patch)],cwd=t,check=True)
 s=p.read_text()
 assert s.index('spin_unlock_irqrestore',s.index('ret = is_hw_mcsc_update_param'))<s.index('if (ret)',s.index('ret = is_hw_mcsc_update_param'))<s.index('ret = is_hw_mcsc_rdma_cfg',s.index('ret = is_hw_mcsc_update_param'))
 assert 'ret = is_hw_mcsc_update_param(hw_ip, &param->mcs, instance);\n\tif (ret)\n\t\treturn ret;' in s
 body=s[s.index('int is_hw_mcsc_update_register('):s.index('int is_hw_mcsc_reset(')]
 subprocess.run(['gcc','-fsanitize=undefined,bounds','-fno-sanitize-recover=all','-x','c','-o',t+'/cases','-'],input=(stub+body+cases).encode(),check=True)
 subprocess.run([t+'/cases'],check=True)
 print(hashlib.sha256(p.read_bytes()).hexdigest())
PY
```

### WSL Ubuntu OV5647 조합 대조와 비활성 보존

```bash
python3 -I - save <<'PY'
from pathlib import Path as P
import hashlib,json,os,tempfile,subprocess,sys,zlib
os.umask(0o077)
root=P.home()/'.local/share/e850-evidence'
base=root/'e850-verified-profiles-p3eagea8/ports'
a=P('/tmp/e850-mcsc-frame-exH9IM6d/ov5647-xchoe938')
m=root/'e850-inactive-mode1-seu8hbg6'
sym=P('/tmp/e850-mcsc-frame-exH9IM6d/ov5647-xchoe938/build/Module.symvers')
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(f,h):
 assert f.is_file() and not f.is_symlink()
 b=f.read_bytes()
 if sha(b)!=h:raise ValueError(f.name)
 return b
def run(*args):return subprocess.check_output(args,text=True).strip()
g=json.loads(checked(base/'module-graph.json','2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb'))
boot=json.loads(checked(base/'boot-identity.json','66de3da03660edaf7132d0a7798dd48400c699a3038f7bf840ad8601cbb1bb84'))
old=checked(base/'ov5647.dtb',boot['ov5647.dtb']['sha256'])
checked(base/'trial-initramfs.cpio.gz',boot['trial-initramfs.cpio.gz']['sha256'])
dt=m/'ov5647-30fps-mode1.dtb'
new=checked(dt,'e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb')
assert len(new)==len(old) and [(u,v) for u,v in zip(old,new) if u!=v]==[(46,30)]
assert run('fdtget','-tu',dt,'/is_sensor_ov5647@36/modes/mode1','common').split()[:3]==['1296','972','30']
table='/exynos_is@14440000/is_dvfs/table0'
assert len(run('fdtget','-p',dt,table).splitlines())==237
assert [int(run('fdtget','-tu',dt,table,'front_preview_'+n)) for n in ('cam','int','mif')]==[670000,534000,676000]
drivers=[('fimc_is',a/'fimc-is.ko','63389c392128deaef729da1cfba1b2ea4b7c0ec53bd01bb64ff9e35bbe4ba844'),('is_cis_ov5647',m/'is-cis-ov5647.ko','737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e')]
v='5.10.157-debian-r3-g3b6b9ca51034-dirty SMP preempt mod_unload modversions aarch64'
data={'ov5647.dtb':new}
for n,f,h in drivers:
 data[f.name]=checked(f,h)
 assert run('modinfo','-F','vermagic',f)==v and run('modinfo','-F','name',f).replace('-','_')==n
 assert run('modinfo','-F','depends',f).replace('-','_').split(',')==g['modules'][n]['depends']
def versions(flag,f):
 rows=run('modprobe',flag,f).splitlines()
 r={n:int(c,16) for c,n in map(str.split,rows)}
 assert len(r)==len(rows)
 return r
exp=versions('--show-exports',drivers[0][1])
imp=versions('--dump-modversions',drivers[1][1])
assert len(exp)==52 and len(imp)==18
common=exp.keys()&imp.keys()
assert common=={'is_dev','sensor_cis_set_registers','is_sensor_read8','is_sensor_write8','find_peri_by_cis_id'}
kernel=checked(sym,'8dcb0e4391f0e3afcbcd30f25523fc4cdcdfe9dddee97f33b1dc3e766221efb3')
k={n:int(c,16) for c,n,*_ in map(str.split,kernel.decode().splitlines())}
def match(exports):return all((exports if n in common else k).get(n)==c for n,c in imp.items())
assert match(exp)
for n in common:
 bad=exp.copy();bad[n]^=1
 assert not match(bad)
 del bad[n]
 assert not match(bad)
report={'status':'INACTIVE_NO_ISP_FIRMWARE_NO_INSTALL','base':boot,'previous':{n:g['modules'][n] for n,f,h in drivers},'new':{n:{'bytes':len(b),'crc32':'%08x'%zlib.crc32(b),'sha256':sha(b)} for n,b in data.items()},'cis_from_fimc_is':sorted(common),'cis_from_kernel':sorted(imp.keys()-common)}
print('CIS imports',len(common),len(imp)-len(common),'negative',2*len(common),'DT CRC32',report['new']['ov5647.dtb']['crc32'])
if sys.argv[1]=='save':
 d=P(tempfile.mkdtemp(prefix='e850-inactive-ov-mcsc-',dir=root))
 data['manifest.json']=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
 for n,b in data.items():
  with (d/n).open('xb') as f:f.write(b)
  assert checked(d/n,sha(b))==b
 print(d.name,sha(data['manifest.json']))
PY
```

## 산출물과 결과

WSL Ubuntu /tmp/e850-mcsc-frame-exH9IM6d. 각 프로필에서 CC 대상은 is-hw-mcscaler-v3.o였고 LTO와 모듈 링크 후 ABI 대조를 통과했다. 변경 전 소스 0856840d209792425e5f8e95b5a1b9251e651f059802ed358c06cf33ec0bb148, 변경 후 8fb12891a9d9183860d8c31dfd7acaffb5997a57a6cfc89d3462ceb28177cb7c.

- ov5647-xchoe938 build.log SHA256 6b4d9a9ecc3ec0a2a77684bbf3d37cbab6212b85408e9cf31ed46aa5629afae7, 디버그 포함 fimc-is.ko 1b937d158d7f34bd90d65a6ea8598cb2a45c21cee1802d1f8b696b0ddccdd538, 디버그 제거본 63389c392128deaef729da1cfba1b2ea4b7c0ec53bd01bb64ff9e35bbe4ba844.
- dvs-e3ow9qpc build.log SHA256 9d800e3733975135366ae631ebfe4a1841c7fd0aaba98a209584b27b25180f48, 디버그 포함 fimc-is.ko 0dffe72578a9006b3ca9bbced9721caaa10244792c5748637c11f3ee1635f65f, 디버그 제거본 284f77c9ce9e6cf9f9e606a7bc219adc8259d04844ae34fb70002563e128e949.
- WSL 개인 보관 e850-inactive-ov-mcsc-abew807d, manifest.json afbfeb25c690b3442dfe27cd25879d723e9dc4c90578ec541237f7e73f46d718. 기존 비활성 후보를 보존했다. 새 조합은 미설치다.

실행 블록의 SHA256은 위에서부터 1e237cef4a8fc786ad15bb064a11ead5fe67a3e63a89c10867af2c96ea1c5cb7, 17b9b68409939a53946fc680d5802f9f9a9adf68d90f2ed3932b56196537692c, b2b24826b9b7987990d6d57cbfeb3ff3156035b748b5547bb6b0cc273abc23cf다. LF 한 개로 끝나는 본문 기준이다.

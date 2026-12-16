# OV5647 하드웨어 ISP 입력과 공식 튜닝 블록 비교

2026-12-16 KST, f5d09de 기준. [공식 입력과 취득 방법](20261215-isp-source_KO.md), [이전 비활성 후보](20261216-isp-tuning_KO.md), [외부 파일 형식](20261216-isp-pack_KO.md). 공개하는 내용은 비교 통계, 학생 수정과 시험 방법이다. 펌웨어와 계수 원문을 재배포하지 않는다.

## 기존 튜닝을 변환할 수 있는가

공식 erd850 b15a82a9의 4H5YC와 5E9를 비교했다. GM1SP는 5E9와 파일 전체가 같아 독립 표본이 두 개다. 아래 위치는 각 블록의 시작을 0으로 센다.

| 비교 영역 | 크기(B) | 다른 바이트 수 | 해석 가능한 범위 |
|---|---:|---:|---|
| V3 헤더 / 개수와 위치 표 | 28 / 52 | 0 / 0 | 두 입력의 형식과 위치가 같다. |
| 시나리오 선택표 | 840 | 8 | 3AA/ISP의 인덱스 4, 6, 7, 8, 12, 27, 37, 43에서 선택이 달랐다. MCSC와 VRA 선택은 같았다. |
| 3AA/ISP 항목 0 | 327440 | 26898 | 14754개의 불연속 구간에 분포한다. |
| 3AA/ISP 항목 1 | 327440 | 24099 | 13925개의 불연속 구간에 분포한다. |
| MCSC | 972 | 2 | 28과 32. sc_base[1]의 y_offset과 y_gain이다. |
| VRA 항목 0 / 1 | 60 / 60 | 9 / 9 | 선택이 같아도 내용이 달랐다. |
| 꼬리 | 64 | 44 | 의미가 확인되지 않은 부분을 임의로 다시 만들지 않는다. |

- 두 3AA/ISP 항목에서 센서 간 차이가 동시에 나타나는 위치는 23229개다. 네 블록의 동일 위치 바이트가 모두 같은 경우는 299642개다. 위치가 같다는 통계에는 패딩 등도 포함될 수 있다. 같은 센서 파일 안에서도 항목 0과 1 사이에 4H5YC는 5720바이트, 5E9는 3924바이트가 다르다. 두 표본으로 센서 특성, 렌즈 보정, 촬영 시나리오, 저장 형식의 영향을 분리할 수 없다.
- WSL Ubuntu에서 직전 비활성 후보의 디버그 정보가 있는 fimc-is.ko에 `pahole -C hw_mcsc_setfile fimc-is.ko`와 `pahole -C scaler_setfile_contents fimc-is.ko`를 사용했다. sc_base의 시작 4, 원소 크기 24, 두 필드의 상대 위치 0과 4를 확인했다. hardware/is-hw-mcscaler-v3.h의 인덱스 1은 YUV 제한 범위다. is-hw-mcscaler-v3.c의 활성 분기에서 출력 범위에 따라 이 값을 사용한다. 이 두 필드만 바꿔서는 센서용 3AA/ISP 내부 데이터를 만들 수 없다.
- [공식 파일과 보드 설정](../EXPERIMENT_LOG.md)의 3종은 OV5647용 지원 모델로 확인되지 않았다. V3의 DDK 호출과 별개로 실제 계수 정의·단위·허용 범위·보정 입력·도구의 호환 근거가 필요하다. 외부 형식만 같은 파일을 만들어 보드로 전송하지 않았다. [Raspberry Pi용 자료](https://github.com/raspberrypi/libcamera/blob/670581c2f85fed5b4596bc19275748a7b8316579/src/ipa/rpi/vc4/data/ov5647.json)의 값을 대입할 위치도 입증되지 않았다.

## 3AA 입력의 학생 수정

원본 Samsung GPL-2.0 소스의 저작권 표시를 유지한다. 교수님 참고 경로는 ISP를 우회한다. 현재 학생 CIS는 sensor/module_framework/cis/is-cis-ov5647.c에서 BGGR을 선언한다. 4H5YC·5E9·GM1SP의 CIS는 GRBG다. [패치](../../tools/boot-stabilization/isp-3aa-input.patch) SHA256 2374b079b03f9c859ca5d37c0c21aa965641fd6ebac7d87c687e700a4eef905a.

1. is-device-sensor_v2.c는 선택 모듈과 같은 sensor_id를 저장한다. is-groupmgr.c에서 그룹 초기화 시 cfg를 호출하고 is_ischain_3aa_tag도 필요할 때 cfg를 호출한다. 기존 is_ischain_3aa_cfg는 센서 종류와 관계없이 직접 전송(OTF) 입력에 GRBG를 기록했다. OV5647(219)의 OTF 활성 입력만 크롭 이전 CIS 선언에 맞춘다. DMA 형식과 OTF 출력은 변경하지 않는다. 센서 인터페이스의 get_bayer_order도 별도로 존재한다. 실제 DDK 내부에서 두 값의 우선순위나 센서 반전 후 물리적 색 위상은 아직 확인되지 않았다.
2. ENABLE_3AA_DMA_CROP이 정의되지 않은 v8.20.0 경로에서 dma_crop_height가 in_width로 설정됐다. 가령 640×480은 640×640으로 기록됐다. 전체 높이 in_height를 쓰도록 수정했다. 활성 OTF 경로는 DMA 입력이 꺼지므로 이 오류를 앞선 RAW 프레임 번호 차이의 원인으로 단정하지 않는다.
3. hardware/is-hw-3aa.c의 is_hw_3aa_update_param은 OTF와 DMA 입력을 복사해 is_lib_isp_shot에 전달하는 구조다. 두 프로필에서 실제 .cmd의 Clang 인자로 전처리한 결과, 수정한 조건과 MCSC 밝기 필드 참조를 확인했다.

## 시험과 한계

두 프로필에서 해당 함수 소스가 같음을 대조했다. 각 버전의 실제 함수를 호스트에서 추출하고 센서·큐·매개변수 및 커널 호출은 대역으로 교체했다. 모드 4종 × 센서 ID 3개 × OTF/DMA 2경로 × 초기/프레임 2단계다. 219와 42 및 기타 대조 ID 100은 분기 확인용이다. stripe 분할·실제 DDK는 시험하지 않았다. 원본 48건에서 기존 동작 확인 후 DVS 준비 전 파일 누락이 있어 [R120](../SCRIPT_ENGINEERING_KO.md) 적용 뒤 수정본 48건을 확인했다. 기존 빌드 설정·릴리스·심벌 CRC 309개와 내보낸 심벌 52개가 유지됐다.

개인 WSL e850-inactive-3aa-v6gcmjce에 두 모듈과 로그를 복사하고 해시를 재확인했다. 기존 부팅 구성, 별도 모드 1 후보와 구분한다. ISP 동작, 실제 색과 속도, shot mismatch, 카메라 DVFS를 검증하려면 적합한 초기 세트파일을 확보한 뒤 같은 모드에서 입력·출력 순번, 색 표적과 원격 창, 전후 QoS·온도·정리를 함께 확인한다.

```text
0d40dafc356852ed289f2f63212fd0d0b9eee2cf9671a23b219069521745f158  /tmp/e850-ispinput-VD3jy0Nj/ov5647-xchoe938/build.log
72d59ed1ac4b5b0e64683ad465ffdb8c90fb2657bb275feed9ac2b8fdb4cf211  /tmp/e850-ispinput-VD3jy0Nj/ov5647-xchoe938/drivers/media/platform/exynos/camera/fimc-is.ko
fbe1f8d79ae845ef4787d7506a7f1116807d9a80137f45aee03c5268720d217c  /tmp/e850-ispinput-VD3jy0Nj/ov5647-xchoe938/fimc-is.ko
e0922824e75f48b62f8caf7b08fb4c0dba28d04d10d4ee99c9c9f58c1ce1a870  /tmp/e850-ispinput-VD3jy0Nj/dvs-e3ow9qpc/build.log
cf79f7197b3dae5786ea1864ffe2422682671c05ea9e1717cf98120aa22d6df2  /tmp/e850-ispinput-VD3jy0Nj/dvs-e3ow9qpc/drivers/media/platform/exynos/camera/fimc-is.ko
a35aaf0df8df6e279ddc88efeed45ded8ddbc77d5bdf65e5cd83f6c8c89fce55  /tmp/e850-ispinput-VD3jy0Nj/dvs-e3ow9qpc/fimc-is.ko
```

## 별도 실기기 관찰

[기존 Wi-Fi 송신 정체](20261216-wlan-watchdog_KO.md)가 현재 부팅에서도 누적되는지 일반 계정으로 읽었다. 동일 부팅 26466초에 carrier 1, TX 큐 71개 시간 초과 합계 0, tx_errors 0, tx_dropped 3, 송신 16420505 B, carrier_changes 1, taint 12288, 실패 서비스 0개였다. 이전 16397초 관찰에서도 시간 초과는 0이었다. 드롭 원인·시점은 미상이다. 카운터만으로 대용량 안정성이나 이전 SSH 단절 원인을 판정하지 않는다. 네트워크 설정 변경·재인증·대용량 부하를 수행하지 않았다.

## WSL Ubuntu 실행 이력

아래는 호스트 재개용으로 공개 가능한 실험 코드다. 첫 두 비교의 공통 부분은 한 번만 수록했다. 함수 시험의 첫 실행은 원본과 수정본 순서였고 원본 대조 후 중단됐다. 보존 코드는 완료 확인 후 남은 수정본을 시험한 버전이다. SSH 부분은 이전 [전송 기록](20261216-isp-tuning_KO.md)의 ACL·실행기 해시·부팅 확인 절차를 가져와 Windows PowerShell에서 대상 Linux 셸로 전달한다. 설치 서비스에 포함하지 않는다.

### 공식 블록과 선택표 비교

```python
from pathlib import Path
from collections import Counter
from hashlib import sha256
import struct,subprocess
def compare(a,b):
 if len(a)!=len(b):raise ValueError
 different=[x!=y for x,y in zip(a,b)]
 return sum(different),sum(z and (i==0 or not different[i-1]) for i,z in enumerate(different)),sum(any(different[i:i+4]) for i in range(0,len(a),4))
assert compare(b'123456',b'123456')==(0,0,0)
assert compare(b'123456',b'223488')==(3,2,2)
try:compare(b'12',b'123')
except ValueError:pass
else:raise AssertionError
def split(b):
 head=struct.unpack_from('<II4s4sIII',b)
 if head!=(0x12345679,0x608,b'ISV8',b'PF01',70,3,920):raise ValueError
 counts=struct.unpack_from('<3I',b,868)
 if counts!=(2,1,2):raise ValueError
 maps=[struct.unpack_from('<70I',b,28+i*280) for i in range(3)]
 assert all(max(x)<c for x,c in zip(maps,counts))
 parts=[]
 end=920
 for off,n in struct.iter_unpack('<II',b[880:920]):
  assert 920+off==end and n>0
  parts.append(b[end:end+n])
  end+=n
 assert len(b)==end+64 and list(map(len,parts))==[327440,327440,972,60,60]
 return [b[:28],b[28:868],b[868:920],*parts,b[end:]],maps
def read(model,digest):
 p='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
 ref='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'
 b=subprocess.check_output(['git','-C',p,'show',ref+'setfile_'+model+'.bin'])
 assert sha256(b).hexdigest()==digest
 return split(b)
a,ma=read('4h5yc','9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26')
b,mb=read('5e9','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')
assert (b,mb)==read('gm1sp','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')
for tag,x,y in zip(('header','maps','table','ISP0','ISP1','MCSC','VRA0','VRA1','tail'),a,b):
 print(tag,len(x),compare(x,y))
for j,(x,y) in enumerate(zip(ma,mb)):print('map',j,Counter(x),Counter(y),'diff',sum(i!=k for i,k in zip(x,y)))
for tag,v in [('front',a),('back',b)]:print(tag,'0/1',compare(v[3],v[4]),compare(v[6],v[7]))
print('isp changed in both',sum(x!=y and p!=q for x,y,p,q in zip(a[3],b[3],a[4],b[4])))
print('isp unique blocks',len(set([a[3],a[4],b[3],b[4]])))
print('MCSC offsets', [i for i,(x,y) in enumerate(zip(a[5],b[5])) if x!=y])
print('VRA offsets', [i for i,(x,y) in enumerate(zip(a[6],b[6])) if x!=y])
print('map deltas',[i for i in range(70) if ma[0][i]!=mb[0][i]])
print('isp class',Counter((x==y,p==q,x==p,y==q) for x,y,p,q in zip(a[3],b[3],a[4],b[4])))
```

### 증분 빌드와 ABI 비교

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-3aa-input.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-ispinput-XXXXXXXX)
echo "$work"
echo "2374b079b03f9c859ca5d37c0c21aa965641fd6ebac7d87c687e700a4eef905a  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-ispcals-QTUwxQWm/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "a811b37c2b264e0f76087626a2cd564de2b5b6ea8b28013b3ac2782cf5a5e249  $old/ischain/is-v8_20_0/is-subdev-3aa.c" | sha256sum -c -
 cp -a "/tmp/e850-ispcals-QTUwxQWm/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/ischain/is-v8_20_0/is-subdev-3aa.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-subdev-3aa.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-subdev-3aa.o' "$root/build.log"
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

### 실제 설정 함수와 대역 입력, 완료 후 후보 보존

```python
from pathlib import Path
import subprocess,tempfile
orig=Path('/tmp/e850-ispcals-QTUwxQWm')
new=Path('/tmp/e850-ispinput-VD3jy0Nj')
cam='drivers/media/platform/exynos/camera/ischain/is-v8_20_0'
stub=r'''
#include <stdint.h>
#include <assert.h>
#include <errno.h>
#include <stdio.h>
typedef uint32_t u32;
#define IS_GROUP_OTF_INPUT 0
#define IS_GROUP_OTF_OUTPUT 1
#define IS_GROUP_START 2
#define IS_ISCHAIN_REPROCESSING 3
#define IS_ENABLED(x) 0
#define FIMC_BUG(x) assert(!(x))
#define merr(...)
#define test_bit(i,p) ((*(p)>>(i))&1)
#define GET_HEAD_GROUP_IN_DEVICE(x,g) (g)
#define GET_SUBDEV_QUEUE(x) ((x)->queue)
#define is_sensor_g_bns_width(s) ((s)->w)
#define is_sensor_g_bns_height(s) ((s)->h)
#define is_ischain_3aa_stripe_cfg(...) (assert(0),0)
#define LOWBIT_OF(x) 0
#define HIGHBIT_OF(x) 0
#define USE_3AA_CROP_AFTER_BDS
#define SENSOR_NAME_OV5647 219
enum {DMA_INPUT_FORMAT_BAYER=0,DMA_INPUT_BIT_WIDTH_16BIT=16,
 CONTROL_COMMAND_START=1,CONTROL_BYPASS_DISABLE=0,CONTROL_COMMAND_STOP=0,
 OTF_INPUT_SENSOR_PATH=0,OTF_INPUT_COMMAND_ENABLE=1,OTF_INPUT_COMMAND_DISABLE=0,
 OTF_INPUT_FORMAT_BAYER=0,OTF_INPUT_BIT_WIDTH_10BIT=10,OTF_INPUT_ORDER_BAYER_GR_BG=0,
 OTF_INPUT_ORDER_BAYER_BG_GR=2,DMA_INPUT_COMMAND_ENABLE=1,DMA_INPUT_COMMAND_DISABLE=0,
 DMA_INPUT_ORDER_GR_BG=9,OTF_OUTPUT_COMMAND_ENABLE=1,OTF_OUTPUT_COMMAND_DISABLE=0,
 OTF_OUTPUT_FORMAT_BAYER=0,OTF_INPUT_BIT_WIDTH_12BIT=12,OTF_OUTPUT_ORDER_BAYER_GR_BG=0,
 STRIPE_MARGIN_WIDTH=0};
struct is_crop {u32 x,y,w,h;};
struct is_group {u32 state;};
struct fmt {u32 hw_format,hw_bitwidth;};
struct is_queue {struct {struct fmt *format;} framecfg;};
struct is_device_sensor {u32 sensor_id,w,h;};
struct is_device_ischain {struct is_device_sensor *sensor; struct is_group group_3aa;u32 state;};
struct is_subdev {struct {u32 width,height;struct is_crop crop;} input; struct is_queue *queue;};
struct is_frame {struct {u32 region_num,region_id;} stripe_info;};
static struct param_control {u32 cmd,bypass;} ctl;
static struct param_otf_input {u32 source,cmd,width,height,format,bitwidth,order,bayer_crop_offset_x,bayer_crop_offset_y,bayer_crop_width,bayer_crop_height;} otf;
static struct param_dma_input {u32 cmd,format,bitwidth,msb,order,plane,width,height,dma_crop_offset,dma_crop_width,dma_crop_height,bayer_crop_offset_x,bayer_crop_offset_y,bayer_crop_width,bayer_crop_height;} dma;
static struct param_otf_output {u32 cmd,width,height,crop_enable,crop_offset_x,crop_offset_y,crop_width,crop_height,format,bitwidth,order;} out;
static struct param_stripe_input {u32 index,total_count,left_margin,right_margin,full_width,full_height;} stripe;
#define PARAM_3AA_CONTROL ctl
#define PARAM_3AA_OTF_INPUT otf
#define PARAM_3AA_VDMA1_INPUT dma
#define PARAM_3AA_OTF_OUTPUT out
#define PARAM_3AA_STRIPE_INPUT stripe
#define is_itf_g_param(d,f,x) (&(x))
'''
test=r'''
int main(void) {
 struct fmt fmt={0,16};
 struct is_queue q={{&fmt}};
 u32 modes[][2]={{640,480},{1296,972},{1920,1080},{2592,1944}};
 u32 ids[]={219,42,100};
 int n=0;
 for (int i=0;i<4;i++) for(int j=0;j<3;j++) for(int direct=0;direct<2;direct++) for(int tag=0;tag<2;tag++){
  u32 w=modes[i][0],h=modes[i][1],l=0,r=0,count=0;
  struct is_device_sensor sensor={ids[j],w,h};
  struct is_device_ischain dev={&sensor,{direct},0};
  struct is_subdev sub={{w,h,{0}},&q};
  struct is_frame frame={0};
  struct is_crop in={2,4,w-4,h-8},output={0,0,w/2,h/2};
  assert(!is_ischain_3aa_cfg(&sub,&dev,tag?&frame:NULL,&in,&output,&l,&r,&count));
  assert(count==5-tag && otf.cmd==direct && dma.cmd==!direct);
  assert(otf.order==(!PRE && j==0 && direct ? 2:0));
  assert(dma.order==9 && out.order==0 && otf.bitwidth==10);
  assert(otf.width==w && otf.height==h && otf.bayer_crop_height==in.h && otf.bayer_crop_offset_y==4);
  assert(dma.dma_crop_width==w && dma.dma_crop_height==(PRE?w:h));
  assert(dma.bayer_crop_height==in.h && out.height==output.h);
  n++;
 }
 printf("prior=%d matched=%d\n",PRE,n);
}
'''
import os,shutil,hashlib
files=[["ov5647-xchoe938/build.log","0d40dafc356852ed289f2f63212fd0d0b9eee2cf9671a23b219069521745f158"],["ov5647-xchoe938/fimc-is.ko","fbe1f8d79ae845ef4787d7506a7f1116807d9a80137f45aee03c5268720d217c"],["dvs-e3ow9qpc/build.log","e0922824e75f48b62f8caf7b08fb4c0dba28d04d10d4ee99c9c9f58c1ce1a870"],["dvs-e3ow9qpc/fimc-is.ko","a35aaf0df8df6e279ddc88efeed45ded8ddbc77d5bdf65e5cd83f6c8c89fce55"]]
def ready(root):
 return all((root/name).is_file() and hashlib.sha256((root/name).read_bytes()).hexdigest()==digest for name,digest in files)
assert not ready(new/'not-prepared') and ready(new)
with tempfile.TemporaryDirectory() as d:
 for root in (new,):
  def source(p):return (root/p/cam/'is-subdev-3aa.c').read_text()
  s=source('ov5647-xchoe938')
  assert s==source('dvs-e3ow9qpc')
  body=s[s.index('static int is_ischain_3aa_cfg('):s.index('static int is_ischain_3aa_tag(')]
  cmd=['cc','-x','c','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-DPRE='+str(int(root==orig)),'-o',d+'/test','-']
  subprocess.run(cmd,input=(stub+body+test).encode(),check=True)
  subprocess.run([d+'/test'],check=True)
os.umask(0o077)
p=Path.home()/'.local/share/e850-evidence'
assert p.resolve(strict=True)==p and p.stat().st_uid==os.getuid() and p.stat().st_mode&0o077==0
out=Path(tempfile.mkdtemp(prefix='e850-inactive-3aa-',dir=p))
for name,digest in files:
 target=out/name
 target.parent.mkdir(exist_ok=True)
 assert (new/name).resolve(strict=True)==new/name
 shutil.copyfile(new/name,target)
 print(name,target.stat().st_size)
assert ready(out)
print(out.name)
```

### 실제 컴파일 명령에 사용한 전처리 분기 확인

```python
from pathlib import Path
import shlex,subprocess,re
clang=Path.home()/'soc-project/toolchains/clang-r450784e/bin/clang'
for profile in ('ov5647-xchoe938','dvs-e3ow9qpc'):
 root=Path('/tmp/e850-ispinput-VD3jy0Nj')/profile
 cam=root/'drivers/media/platform/exynos/camera'
 for name in ('ischain/is-v8_20_0/is-subdev-3aa.c','hardware/is-hw-mcscaler-v3.c'):
  src=cam/name
  line=(src.parent/('.'+src.stem+'.o.cmd')).read_text().splitlines()[0]
  args=shlex.split(line.split(' := ',1)[1])
  assert args[0]=='clang' and args[-4:-2]==['-c','-o'] and args[-1]==str(src)
  args=[a for a in args[1:-4] if not a.startswith('-Wp,-MMD,')]
  assert not any(a in ('-o','-MF','-MJ','-MD','-MMD') for a in args)
  r=subprocess.run([str(clang),*args,'-E','-P',str(src)],cwd=root/'build',capture_output=True,text=True)
  if r.returncode:print(r.stderr[:440]);r.check_returncode()
  out=r.stdout
  if name.endswith('3aa.c'):
   f=out[out.index('static int is_ischain_3aa_cfg('):out.index('static int is_ischain_3aa_tag(')]
   assert 'sensor->sensor_id == 219' in f and 'otf_input->order = OTF_INPUT_ORDER_BAYER_BG_GR;' in f
   assert 'dma_input->dma_crop_height = in_height;' in f and 'dma_input->dma_crop_height = in_width;' not in f
   print(profile,'3AA BGGR + full height')
  else:
   assert 'setfile->sc_base[yuv].y_offset' in out and 'setfile->sc_base[yuv].y_gain' in out
   print(profile,'MCSC luma fields active')
```

### 일반 계정으로 같은 부팅의 송신 상태 조회

```bash
python3 -I - live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4])+r'''
net=/sys/class/net/wlan0
now=$(cut -d. -f1 /proc/uptime)
queues=$(awk '{s+=$1} END{if(NR<1)exit 2; print NR ":" s}' "$net"/queues/tx-*/tx_timeout)
link=$(cat "$net/carrier")
err=$(cat "$net/statistics/tx_errors")
drops=$(cat "$net/statistics/tx_dropped")
tx=$(cat "$net/statistics/tx_bytes")
changes=$(cat "$net/carrier_changes")
failed=$(systemctl --failed --plain --no-legend --no-pager)
echo UP=$now
echo WLAN=$link:$queues:$err:$drops:$tx:$changes
echo SYS=$(cat /proc/sys/kernel/tainted):$(printf '%s\n' "$failed"|awk 'NF{n++} END{print n+0}')
echo COMPLETE=yes
'''
assert target.startswith('set -eu\ntest "$(id -u)"') and '/proc/sys/kernel/random/boot_id' in target
subprocess.run(['sh','-n'],input=target,text=True,check=True)
def valid(out,rc):
 lines=out.splitlines()
 return rc==0 and len(lines)==5 and lines[0]=='SSH_RC=0' and lines[-1]=='COMPLETE=yes' and all(re.fullmatch(pattern,v) for pattern,v in zip((r'UP=\d+',r'WLAN=[01](?::\d+){6}',r'SYS=\d+:\d+'),lines[1:4]))
mock='SSH_RC=0\nUP=1168\nWLAN=1:71:2:0:0:123:1\nSYS=12800:0\nCOMPLETE=yes\n'
assert valid(mock,0) and valid(mock.replace('71:2','71:0'),0)
assert not any(valid(x,0) for x in (mock.replace('71:2','71'),mock.replace('UP=','UP_'),mock.replace('SSH_RC=0','SSH_RC=-1'),mock.replace('WLAN','UnexpectedLine'),mock[:-6])) and not valid(mock,3)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(UP|WLAN|SYS)=[0-9:]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
print('parser PASS',len(' '.join(args)),flush=True)
if sys.argv[1]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii','replace')
 print('shape',valid(out,p.returncode),'stderr_bytes',len(p.stderr),'rc',p.returncode)
 if not valid(out,p.returncode) or p.stderr:sys.exit('incomplete SSH observation')
 print(out.strip())
PY
```

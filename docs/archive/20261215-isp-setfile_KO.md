# ISP 튜닝 파일 처리 수정 실험

2026-12-15 WSL Ubuntu. [학생 수정 패치](../../tools/boot-stabilization/isp-setfile-load-guard.patch)는 r3의 카메라 공통 소스 `drivers/media/platform/exynos/camera/is-device-ischain.c`에 적용한다. 원본 저작권과 GPL-2.0 고지는 유지한다. 시작 입력은 기존 [두 카메라 후보 빌드](../../tools/boot-stabilization/e850-build-residual-camera.py)의 비공개 작업본이다. 아래 경로·해시는 이때의 재개 기록이며 신규 보드 설치에 쓰지 않는다.

## 변경 근거와 한계

- 기존 `is_ischain_loadsetf`는 `request_binary` 실패 후에도 복사와 버전 처리 단계로 진입했다. 원본은 이때 크기를 0으로 초기화한다. 기존 CSI 실패와 인과관계가 입증되지 않았다.
- 로딩 실패 시 반환값을 보존한다. 로딩 성공 후에도 데이터 포인터 또는 길이가 비었으면 `-EINVAL`, 할당 상한 `SETFILE_SIZE`를 넘으면 `-EFBIG`로 반환하고 취득한 자원을 해제한다. `is_itf_setfile`에서 버퍼 주소가 0이면 `-EINVAL`을 반환한다. 정상 경로의 ISP 처리와 센서 제어는 유지한다.
- 크기 상한은 `is-resourcemgr.c`의 할당 크기와 동일하다. PABLO v8.20.0의 `IS_SETFILE_SIZE`는 `0x382000`이다. 이 검사로 파일 안의 섹션 형식, 센서별 튜닝, 바이너리 서명 또는 DDK 호환성을 보장하지 않는다.
- r3의 `is-binary.c`와 `interface/is-interface-library.c`에 대해 저장된 컴파일 인자로 전처리한 결과 `USE_BINARY_PADDING_DATA_ADDED`, `IS_SIGNATURE_LEN=528`, `USE_ONE_BINARY`, `USE_CDH_BINARY`가 유효했다. 이 구성은 `USE_KERNEL_VFS_READ_WRITE`가 정의되지 않아 직접 파일 읽기 분기가 오류를 반환하며 device가 주어지면 커널 `request_firmware`로 넘어간다. 단순히 경로 문자열이 바이너리에 있다는 사실로 적재 여부를 판단하지 않는다.
- 기존 백업의 DDK·RTA 두 파일은 끝에서 44바이트에 버전 문자열이 있다. 이번 빌드의 `bin_ver_info`는 끝에서 572바이트 위치의 44바이트를 읽는다. 그 위치에는 두 파일 모두 예상 버전 문자열이 없었다. 파일 크기만으로 호환성을 판정할 수 없다. 버전 표기 위치 차이만으로 서명 유무나 실행 불가를 확정하지도 않는다. 권리자가 제공하는 호환 DDK·RTA와 OV5647 전용 튜닝 입력이 필요하다.
- DVS도 같은 모듈 제공자를 빌드하므로 양쪽의 ABI를 확인한다. DVS에 OV5647의 ISP 처리 방식을 적용한다는 의미는 아니다.

## WSL Ubuntu 빌드 이력

저장소 루트에서 실행했다. 원본 작업 트리와 기존 부팅 파일은 그대로 두었다. 기존 커널 빌드와 헤더를 재사용해 카메라 모듈 범위만 빌드했다. 아래 명령은 기존 개인 작업 폴더를 사용하는 과거 기록이다. 보드 전송·설치 명령은 없다.

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-setfile-load-guard.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
work=$(mktemp -d /tmp/e850-isp-XXXXXXXX)
echo "$work"
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="$base/vendor-src/$cam"
 root="$work/$profile"
 new="$root/$cam"
 mkdir -p "$new"
 cmp "$old/fimc-is.ko" "$base/candidate/fimc-is.full.ko"
 echo "e0d3e90b5943e3fe6937818d76e379e2832566c00db2e1db5e73438a18274871  $old/is-device-ischain.c" | sha256sum -c -
 cp -a "$base/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/is-device-ischain.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --check "$patchfile"; git apply "$patchfile"; if git apply --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-device-ischain.o|warning:|error:' "$root/build.log"|head -8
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
 sha256sum "$new/is-device-ischain.c" "$new/fimc-is.ko" "$root/fimc-is.ko"
 echo "$profile ABI PASS"
done
```

## 호스트 분기 시험

수정된 두 함수 본문을 그대로 추출하고 외부 하드웨어·펌웨어 호출만 대체했다. 입력 크기 642388은 가상 데이터의 길이로만 사용했다. 실제 타 센서 파일을 주입하지 않았다. 시험 결과는 `HOST MOCK 8/8`이었다. 발췌 경로는 위 실행의 출력 폴더다.

```python
from pathlib import Path
import subprocess,tempfile
work=Path('/tmp/e850-isp-chIVUmry')
cam=Path('drivers/media/platform/exynos/camera/is-device-ischain.c')
source=(work/'ov5647-xchoe938'/cam).read_text()
def body(name):
 start=source.index('static int '+name+'(')
 return source[start:source.index('\n}',start)+2]
mock=r'''
#include <assert.h>
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
typedef unsigned long ulong;
#define SETFILE_SIZE (0x00382000)
#define FIMC_BUG(x) assert(!(x))
#define IS_ERR_OR_NULL(x) (!(x))
#define mdbgd_ischain(...)
#define merr(...)
#define minfo(...)
#define setup_binary_loader(...)
#define is_ischain_cache_flush(...)
#define mutex_lock(...) (++locked)
#define mutex_unlock(...) (--locked)
#define carve_binary_version(...) (++versions)
struct is_binary { void *data; size_t size; };
struct is_device_sensor { int position; };
struct is_module_enum { char *setfile_name; };
struct is_vender { int i; };
struct is_interface { int i; };
struct mem { ulong kvaddr; };
struct is_device_ischain { struct is_device_sensor *sensor; struct mem *minfo; struct is_interface *interface; };
static struct is_module_enum module0;
static int copies, releases, versions, applies, locked, requests, err, null_data;
static size_t length;
static ulong addr;
#define is_sensor_g_module(s,m) (*(m)=&module0,0)
#define is_itf_setaddr_wrap(i,d,a) (*(a)=addr,0)
#define is_itf_setfile_wrap(...) (++applies,0)
#define release_binary(...) (++releases)
#define request_binary(b,...) (requests++, (b)->size=length, (b)->data=null_data?NULL:&module0,err)
#define memcpy(dest,src,count) do { assert((ulong)(dest)==addr && (src) && (count)==length); ++copies; } while (0)
'''
cases=r'''
int main(void) {
 struct is_device_sensor sen={0}; struct mem mem={0}; struct is_interface itf={0};
 struct is_device_ischain dev={&sen,&mem,&itf}; struct is_vender v={0};
 struct sample {ulong addr; int err; size_t size; int null_data; int expected;} tests[]={
 {0,0,1,0,-EINVAL},{1,-ENOENT,0,1,-ENOENT},{1,-EIO,0,1,-EIO},
 {1,0,0,0,-EINVAL},{1,0,1,1,-EINVAL},{1,0,SETFILE_SIZE+1,0,-EFBIG},
 {1,0,642388,0,0},{1,0,SETFILE_SIZE,0,0}};
 for(unsigned n=0;n<sizeof tests/sizeof tests[0];n++){
  struct sample s=tests[n]; addr=s.addr; err=s.err; length=s.size; null_data=s.null_data;
  requests=copies=versions=releases=applies=locked=0;
  assert(is_itf_setfile(&dev,&v)==s.expected);
  assert(!locked && requests==!!addr && releases==(addr&&!err));
  assert(copies==!s.expected && versions==copies && applies==copies);
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'cases'
 subprocess.run(['cc','-std=c11','-Werror','-x','c','-o',str(exe),'-'],input=(mock+body('is_ischain_loadsetf')+'\n'+body('is_itf_setfile')+cases).encode(),check=True)
 subprocess.run([exe],check=True)
 print('HOST MOCK 8/8')
```

# 카메라 라이브러리 입력과 메모리 목록 검사

fa0c839에서 [공식 공급 파일](20261215-isp-source_KO.md)의 길이를 확인한 뒤 [DVFS 경계 수정](20261215-dvfs-index_KO.md)을 포함한 두 프로필에 [추가 패치](../../tools/boot-stabilization/camera-isp-input-bounds.patch)를 적용했다. Samsung 원본의 저작권과 라이선스를 유지한다. 교수님 저장소의 센서 헤더와 별개인 학생 변경이다.

- is-interface-library.c는 DDK의 128 KiB CDH를 건너뛴 뒤 사용할 범위를 먼저 확인해야 한다. 헤더보다 짧은 입력을 제외하고, DDK·RTA 코드와 데이터 경계, 크기 상한, 일부 데이터 재적재 시 복사 범위를 검사한다. 바이너리 소유권은 원래 받은 포인터로 유지하고 해제 후 동적 힙 할당 오류가 나도 재해제하지 않는다. 메모리 속성 변경 오류 경로는 자원을 해제하고 반환한다. PABLO v8.20.0과 현재 설정의 입력 길이 검사이며 유효한 명령·서명·튜닝 호환성 검사는 아니다.
- is-resourcemgr.c의 pablo_alloc_n_map은 scatterlist 항목 번호를 전체 페이지 수와 비교했다. 한 항목에 여러 페이지가 있을 수 있다. 실제 페이지 누계와 남은 공간을 비교하고 주소가 없거나 정렬되지 않거나 총 페이지 수가 다르면 매핑 전에 반환한다. 현재 OV DT의 exynos_is@14440000에는 memory-region이 없어 프로브 시 이 할당 경로를 검토했다. 매핑 영역 크기나 실행 권한은 바꾸지 않았다. 실제 기존 로그에서 비정상 목록이나 짧은 바이너리가 관측됐다는 뜻은 아니다.
- 최초 빌드에서 기존 선언 위치의 Clang C99 경고를 확인했다. 두 크기 계산을 각각 const 초기화로 옮겼다. 수정 전 패치 SHA256 a9bc36ac83b24a77144b6b812eab8bfc7bce984f8fa46a7544b3c3edaaa3579c는 마지막 패치에서 2515·2523·2525행의 세 변경 구간만 제외한 것이다. 최종 빌드는 입력 해시 검증 후 별도 경로에서 두 변경 대상만 증분 컴파일했다.
- WSL Ubuntu 모의시험은 수정된 함수 본문을 두 소스에서 대조하고 합성 버퍼와 호출 대역으로 검사했다. 코드나 펌웨어를 보드에 설치·실행하지 않았다. ASan·UBSan을 켜고 공식 파일 크기, 헤더 부족, 잘못된 요청, 해제 횟수, 목록 부족과 초과 등을 확인했다. 가상 메모리 및 DMA 자체와 현재 구성에 없는 동적 힙·보안 펌웨어 경로는 검증 범위 밖이다. 정상 전압이나 프레임 속도를 입증하지 않는다.

기존 빌드 트리 재사용 이력이다. 모의시험의 경로는 빌드에서 출력된 임시 디렉터리다.

### WSL Ubuntu 증분 빌드

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/camera-isp-input-bounds.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-ispbound-XXXXXXXX)
echo "$work"
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-dvguard-MtyOCdu8/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "410098fb32e192f17d86e61b581181c960b466966d7ca9beba8ceb8c7320d6db  $old/is-resourcemgr.c" | sha256sum -c -
 echo "afc2f10a4653696e5f1e02504bf44772f3cff50e2837a0e9a1c6f7a24cb2939f  $old/interface/is-interface-library.c" | sha256sum -c -
 cp -a "/tmp/e850-dvguard-MtyOCdu8/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/is-device-ischain.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-resourcemgr.o|is-interface-library.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-resourcemgr.o' "$root/build.log"
 grep -Fq '/is-interface-library.o' "$root/build.log"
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
prev=records(old,Path('/tmp/e850-dvguard-MtyOCdu8')/sys.argv[4]/'build.log')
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

### 수정한 세 함수의 경계 검사

```bash
python3 -I - /tmp/e850-ispbound-WUZKSOfA <<'PY'
import subprocess,sys,tempfile
from pathlib import Path
base=Path(sys.argv[1])
sources=[p/'drivers/media/platform/exynos/camera' for p in sorted(base.iterdir())]
assert len(sources)==2
def source(f):
 a,b=[(s/f).read_text() for s in sources]
 assert a==b
 return a
lib=source('interface/is-interface-library.c')
mem=source('is-resourcemgr.c')
code=r"""
#include <stdio.h>
#include <assert.h>
#include <stdint.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#define IS_ENABLED(x) (x)
#define CONFIG_DISABLE_CAMERA_MEM_ATTR 1
#define __nocfi
#define MODULE
#define USE_ONE_BINARY
#define USE_RTA_BINARY
#define USE_CDH_BINARY
#define BINARY_LOAD_ALL 0
#define BINARY_LOAD_DATA 1
#define CDH_SIZE 131072U
#define VRA_LIB_SIZE 786432U
#define DDK_LIB_SIZE 5505024U
#define RTA_LIB_SIZE 4194304U
#define CAMERA_BINARY_DDK_DATA_OFFSET (VRA_LIB_SIZE+0x340000U)
#define CAMERA_BINARY_RTA_DATA_OFFSET 0x200000U
#define CAMERA_BINARY_VRA_DATA_OFFSET 0x080000U
#define CAMERA_BINARY_VRA_DATA_SIZE 0x040000U
typedef unsigned long ulong;
typedef void *os_system_func_t;
typedef void (*start_up_func_t)(void **);
typedef void (*rta_start_up_func_t)(void *,void **);
struct is_binary { void *data; size_t size; };
struct device {int dummy;};
struct plat {struct device dev;} pp;
struct {struct plat *pdev;int log_ptr;} gPtr_lib_support={&pp,0};
static int started, released, copied, failed, missing;
static size_t nbytes;
static unsigned char raw[8<<20];
static void fake_ddk(void **p){started++;}
static void fake_rta(void *p,void **q){started++;}
#define DDK_LIB_ADDR ((ulong)fake_ddk)
#define RTA_LIB_ADDR ((ulong)fake_rta)
#define VRA_LIB_ADDR 0
#define LIB_START 0
#define setup_binary_loader(...)
#define request_binary(b,...) ((b)->data=missing?NULL:raw,(b)->size=nbytes,failed)
#define err_lib(...)
#define info_lib(...)
#define carve_binary_version(...)
#define set_os_system_funcs(...)
#define set_os_system_funcs_for_rta(...)
static void release_binary(struct is_binary *b){
 assert(b->data==(missing?NULL:raw) && b->size==nbytes && ++released==1);
}
static void record(const unsigned char *p,size_t n){
 assert(p>=raw && p<=raw+nbytes && n && n<=nbytes-(size_t)(p-raw)); copied++;
}
#define memcpy(dest,src,len) record((src),(len))
""" + lib[lib.index('int __nocfi is_load_ddk_bin('):lib.index('int __nocfi is_load_vra_bin(')] + lib[lib.index('int __nocfi is_load_rta_bin('):lib.index('int is_load_bin(void)')] + r"""
#undef memcpy
struct page {int n;};
struct vm_struct {size_t size;void *addr;};
struct is_mem {int x;};
struct scatterlist {unsigned int offset,length;struct page *p;};
struct sgt {struct scatterlist *sgl; int orig_nents;};
struct is_priv_buf {struct sgt *sgt;};
typedef int pgprot_t;
static struct is_priv_buf buf;
static int mapped,freed;
#define PAGE_SIZE 4096
#define PAGE_ALIGN(n) (((n)+4095)&~4095U)
#define IS_ALIGNED(n,x) (!((n)%x))
#define CALL_PTR_MEMOP(...) (&buf)
#define CALL_VOID_BUFOP(...) (++freed)
#define IS_ERR_OR_NULL(p) (!(p))
#define for_each_sg(list,sg,count,i) for((i)=0,(sg)=(list);(i)<(count);(i)++,(sg)++)
#define sg_page(sg) ((sg)->p)
#define probe_info(...)
#define probe_err(...)
#define vmalloc malloc
#define vfree free
#define KERNEL_VERSION(a,b,c) 510
#define LINUX_VERSION_CODE 510
#define get_vm_area_size(vm) ((vm)->size-PAGE_SIZE)
static int map_kernel_range(ulong a,size_t n,int prot,struct page **p){
 for(int i=0;i<4;i++)assert(p[i] && p[i]->n==i);
 mapped++;return 0;
}
""" +mem[mem.index('static int pablo_alloc_n_map('):mem.index('static int is_resourcemgr_alloc_mem(')]+r"""
static int cases;
static void check(int ddk,int type,size_t n,int null,int err,int want){
 started=released=copied=0; missing=null;failed=err;nbytes=n;
 int rc=ddk?is_load_ddk_bin(type):is_load_rta_bin(type);
 assert(rc==want && released==!err);
 assert(started==!want && copied==(want?0:(ddk && type==1?2:1)));
 cases++;
}
static void sgtest(unsigned a,unsigned b,int off,int ok){
 struct page pv[]={{0},{1},{2},{3}};
 struct scatterlist s[]={{off,a,pv},{0,b,pv+2}};
 struct sgt t={s,2};
 struct vm_struct v={4*4096,NULL};
 buf.sgt=&t;mapped=freed=0;
 assert(pablo_alloc_n_map(NULL,&v,0)==(ok?0:-EINVAL));
 assert(mapped==ok && freed==!ok);
 cases++;
}
int main(void){
 for(int d=0;d<2;d++){
  size_t size=d?5581712:2496320;
  size_t min=d?CAMERA_BINARY_DDK_DATA_OFFSET+CDH_SIZE:CAMERA_BINARY_RTA_DATA_OFFSET;
  size_t max=d?VRA_LIB_SIZE+DDK_LIB_SIZE+CDH_SIZE:RTA_LIB_SIZE;
  check(d,0,size,0,0,0);
  check(d,1,size,0,0,0);
  check(d,2,size,0,0,-EINVAL);
  check(d,0,size,1,0,-EINVAL);
  check(d,0,0,0,-ENOENT,-ENOENT);
  check(d,0,min,0,0,-EINVAL);
  check(d,0,min+1,0,0,0);
  check(d,0,max,0,0,0);
  check(d,0,max+1,0,0,-EINVAL);
 }
 check(1,0,CDH_SIZE-1,0,0,-EINVAL);
 check(1,1,CAMERA_BINARY_DDK_DATA_OFFSET+CDH_SIZE*2,0,0,-EINVAL);
 sgtest(8192,8192,0,1);sgtest(8192,12288,0,0);sgtest(8192,4096,0,0);
 sgtest(8192,8192,1,0);sgtest(8192,0,0,0);sgtest(8192,8191,0,0);
 printf("MOCK_PASS %d\n",cases);
}
"""
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'t'
 subprocess.run(['gcc','-x','c','-','-o',p,'-fsanitize=undefined,address','-fno-sanitize-recover=all','-no-pie','-O1'],input=code,text=True,check=True)
 subprocess.run([p],check=True)
PY
```

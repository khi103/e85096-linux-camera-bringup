# ISP 처리 블록별 튜닝 표와 파일 위치

[공식 파일 출처](20261215-isp-source_KO.md)의 Android 13 erd850 b15a82a94da414496f2ff2d283e368f9d4c008bd와 [호스트 직전 후보](20261215-isp-bounds_KO.md)를 사용했다. [학생 변경](../../tools/boot-stabilization/isp-setfile-layout.patch) SHA256 875c1569629fdd51b85c3105c5e34a15a50f565a6447e60dbc2111b55921ae7f. Samsung 원본의 저작권과 라이선스를 유지한다. 교수님 센서 레지스터 설정과 ISP 튜닝은 구분한다. 펌웨어 바이트를 공개하거나 실행하지 않았다.

## 입력과 실제 경로

- 4H5YC·5E9·GM1SP 파일 3개는 각각 656956 B, V3 ISV8 PF01, 설계 비트 0x608, 시나리오 70개다. 28 B 헤더, 840 B 인덱스, 12 B 개수 표, 40 B 항목 표를 거쳐 920 B에서 데이터가 시작된다. 3AA/ISP, MCSC, VRA의 항목 수는 2·1·2개다. 앞의 두 항목은 각각 327440 B이며 전면과 후면 모델 사이에 26898 B, 24099 B가 다르다. 후면 모델 두 개의 해시가 같아도 OV5647 적용 근거는 없다.
- is_ischain_open → is_resource_get → is_ischain_power → is_load_bin 순서로 전원·QoS를 요청한 뒤 DDK와 RTA를 읽는다. is_load_bin 실패 시 해당 함수는 로드 비트를 지우고 잠금을 풀지만 이 분기에서 앞선 전원 요청을 직접 돌리지 않는다. 라이브러리 누락을 확인하려고 장치를 열지 않는다. 실기기에서 잔류 전원 문제가 발생했다는 의미도 아니다.
- 이후 is_ischain_init → is_itf_setfile → is_itf_setaddr_wrap에서 pb_setfile의 커널 주소를 받아 is_ischain_loadsetf가 펌웨어를 요청한다. is_itf_setfile_wrap → is_hardware_load_setfile에서 각 처리 블록에 전달한다. is_dvfs_sel_table은 이어지는 시작 단계다. 별도 NORMAL RAW 경로는 STAND_ALONE을 지우므로 외부 센서용 선택기를 실행하지 않는다. 외부 센서 시나리오로 강제하거나 상한을 고정하지 않는다.
- 처리 슬롯이 없을 때 원본은 항목 포인터를 항상 하나만 전진시켰다. 두 항목이 있는 첫 블록을 건너뛰면 다음 블록이 앞 블록의 두 번째 항목을 참조할 수 있다. 수정본은 32비트 개수 표를 매번 읽고 건너뛴 블록도 같은 개수로 이동한다. 복사 전에 헤더 길이·시나리오 표·블록별 개수·항목 표 및 데이터 범위를 검사한다. V2는 원본의 슬롯 선택기가 지원하는 3–6개 블록, V3는 32비트 설계 비트 수 이내에서 검사한다. 이 검사는 센서 호환성, 서명, 유효한 튜닝 및 실제 처리 결과를 보증하지 않는다.

## WSL Ubuntu 실험 기록

실기기 적용 전이다. 테스트는 대상 함수 본문을 추출하되 실제 IP와 메모리 매핑, 영상 처리는 대역으로 교체했다. ASan·UBSan에서 3개 공식 파일과 합성 V2를 각각 16개 조합으로 확인했다. 실데이터의 표 앞쪽 잘림과 마지막 항목 길이 부족, 합성 V2 잘림을 거부했다. 샌드박스의 최초 LeakSanitizer는 ptrace 때문에 실패했다. 일반 WSL에서 같은 명령으로 누수 검사를 유지해 성공했다. 첫 증분 빌드는 OV 컴파일 후 경고 비교에서 중단됐다. [R114](../SCRIPT_ENGINEERING_KO.md)에 따라 실제 컴파일 기준을 바로잡았다. 아래는 개발용 재개 이력이다.

두 구성에서 Clang r450784e, 기존 설정·커널 릴리스·심벌, 가져온 심벌 309개와 내보낸 심벌 52개를 대조했다. SHA256은 다음과 같다.

```text
40e21c2132915d44d97847f1041f4a32cab1acdca6b9a6440ffcbfe50ad0e894  /tmp/e850-isplayout-hex3GETR/ov5647-xchoe938/build.log
cb58a7f0c5aafbd86245c060eb59459b74618f3f106ec061d1cef65eebe33a7f  /tmp/e850-isplayout-hex3GETR/ov5647-xchoe938/drivers/media/platform/exynos/camera/fimc-is.ko
4c93d2a8222f42256e8097eb12d84b15a6147a5a4807f2a324da9a394e7b74f4  /tmp/e850-isplayout-hex3GETR/ov5647-xchoe938/fimc-is.ko
4b5386c01c3a17ad36ba6295925df4dc5598a0cafe7b296b817b5cc8ea4037db  /tmp/e850-isplayout-hex3GETR/dvs-e3ow9qpc/build.log
c680df5ad0cee4e7be6303f614bd43715f2fd19936cdbd4861f84725c342cdf4  /tmp/e850-isplayout-hex3GETR/dvs-e3ow9qpc/drivers/media/platform/exynos/camera/fimc-is.ko
c05cb1328d0f45e79b0e4f12920670fadf3ce65d0cd89f95dab0ebee224a3a02  /tmp/e850-isplayout-hex3GETR/dvs-e3ow9qpc/fimc-is.ko
```

### 여러 센서의 처리 데이터 구분

```python
import subprocess,struct,hashlib
path='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
ref='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'
for model,expected in [('4h5yc','9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26'),('5e9','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a'),('gm1sp','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')]:
 b=subprocess.check_output(['git','-C',path,'show',ref+'setfile_'+model+'.bin'])
 assert hashlib.sha256(b).hexdigest()==expected
 m,bits,v,rev,n,ips,data=struct.unpack_from('<II4s4sIII',b)
 print(model,hex(m),hex(bits),v,rev,n,ips,data)
 assert m==0x12345679 and n<=128 and ips<=32
 a=28+n*ips*4
 counts=struct.unpack_from('<%dI'%ips,b,a)
 t=a+4*ips
 entries=[struct.unpack_from('<II',b,t+8*i) for i in range(sum(counts))]
 print('counts',counts,'table end',t+len(entries)*8,'end',max(data+o+s for o,s in entries),'size',len(b))
 assert t+len(entries)*8<=data and all(o+s<=len(b)-data for o,s in entries)
 print('sizes',[s for _,s in entries][:20])
 if model=='4h5yc': front=b
 else:
  print('diff metadata, sections, trailer',[sum(x!=y for x,y in zip(b[a:a+l],front[a:a+l])) for a,l in [(0,data),*((data+o,s) for o,s in entries),(len(b)-64,64)]])
  print('same mode',b[data:data+327440]==b[data+327440:data+654880])
```

### 최초 증분 빌드와 비교 중단

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-setfile-layout.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-isplayout-XXXXXXXX)
echo "$work"
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-ispbound-WUZKSOfA/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "251da6ea78612dda76cd3398c92e5ae2efefd8487fba1cf8decf8b6981dbb3d0  $old/is-device-ischain.c" | sha256sum -c -
 echo "8ce385fb97601ec83441e97f4bb6fbba9dfc0718fc399d6bfb19321b93ee15d9  $old/hardware/is-hw-control.c" | sha256sum -c -
 cp -a "/tmp/e850-ispbound-WUZKSOfA/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/is-device-ischain.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-device-ischain.o|is-hw-control.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-device-ischain.o' "$root/build.log"
 grep -Fq '/is-hw-control.o' "$root/build.log"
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
prev=records(old,Path('/tmp/e850-ispbound-WUZKSOfA')/sys.argv[4]/'build.log')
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

### 기존 출력 재사용과 나머지 빌드

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-setfile-layout.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=/tmp/e850-isplayout-hex3GETR
echo "$work"
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-ispbound-WUZKSOfA/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 if [ "$profile" = ov5647-xchoe938 ]; then
  test -s "$root/build.log" && test -f "$new/fimc-is.ko" || exit 1
  (cd "$root"; git apply --unidiff-zero --reverse --check "$patchfile")
 else
 test ! -e "$root"
 mkdir -p "$new"
  echo "251da6ea78612dda76cd3398c92e5ae2efefd8487fba1cf8decf8b6981dbb3d0  $old/is-device-ischain.c" | sha256sum -c -
 echo "8ce385fb97601ec83441e97f4bb6fbba9dfc0718fc399d6bfb19321b93ee15d9  $old/hardware/is-hw-control.c" | sha256sum -c -
 cp -a "/tmp/e850-ispbound-WUZKSOfA/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/is-device-ischain.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 fi
 grep -E 'is-device-ischain.o|is-hw-control.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-device-ischain.o' "$root/build.log"
 grep -Fq '/is-hw-control.o' "$root/build.log"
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
prior=Path('/tmp/e850-dvguard-MtyOCdu8')/sys.argv[4]
src=prior/'drivers/media/platform/exynos/camera'
assert (old/'is-device-ischain.c').read_bytes()==(src/'is-device-ischain.c').read_bytes()
prev=records(src,prior/'build.log')
assert len([row for row in prev if row[0]=='is-device-ischain.c'])==5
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

### 실제 표 해석과 대역 처리

```bash
python3 -I - <<'PY'
from pathlib import Path
import tempfile,subprocess
root=Path('/tmp/e850-isplayout-hex3GETR/ov5647-xchoe938/drivers/media/platform/exynos/camera')
source=(root/'is-device-ischain.c').read_text()
hw=(root/'hardware/is-hw-control.c').read_text()
header=(root/'hardware/is-hw-control.h').read_text()
def section(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
assert source.index('ret = e850_setfile_layout(&bin)')<source.index('memcpy((void *)address, bin.data, bin.size)')
code=r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <assert.h>
typedef uint32_t u32;
typedef unsigned long ulong;
struct is_binary {void *data;size_t size;};
#define SETFILE_V2 2
#define SETFILE_V3 3
#define HW_SLOT_MAX 1
#define DIV_ROUND_UP(a,b) 1
#define merr_hw(...)
#define mserr_hw(...)
#define msdbg_hw(...)
#define err_hw(...)
#define info_hw(...)
#define dbg_hw(...)
#define CALL_HW_OPS(...) 0
#define find_first_bit(p,n) ((p)[0]?0:1)
#define clear_bit(i,p) (*(p)=0)
#define test_bit(i,p) (*(p))
struct is_hw_ip {int id;};
struct is_hardware {struct is_hw_ip hw_ip[1];unsigned long hw_map[1];};
static int cursor,calls,mask;
#define get_setfile_hw_slots(p,h) (*(p)=((mask>>cursor++)&1))
#define get_setfile_hw_slots_no_hint(p,i,n) get_setfile_hw_slots(p,i)
'''
code+='\n'.join(x for x in header.splitlines() if x.startswith(('#define SET_FILE_MAGIC_NUMBER','#define IS_MAX_SCENARIO','#define IS_MAX_SETFILE')))+'\n'
code+=section(header,'struct __setfile_header_ver_2 {','struct setfile_table_entry {')
code+=section(source,'static int e850_setfile_layout','static int is_ischain_loadsetf')
code+=section(hw,'static int parse_setfile_header','static int parse_setfile_info')
code+=r'''
static int parse_setfile_info(struct is_hw_ip *o,struct is_setfile_header h,u32 instance,u32 ip,struct __setfile_table_entry *entry) {
 u32 *counts=(u32*)h.num_setfile_base;
 struct __setfile_table_entry *ref=(void*)h.setfile_table_base;
 for (int i=0;i<ip;i++) ref+=counts[i];
 assert(entry==ref);calls++;return 0;
}
'''
code+=section(hw,'int is_hardware_load_setfile(','int is_hardware_apply_setfile(')
code+=r'''
int main(void) {
 struct is_hardware mock={0};
 unsigned char *data=calloc(1,0x382000);
 size_t size=fread(data,1,0x382000,stdin);
 struct is_binary b={data,size};
 assert(size && !e850_setfile_layout(&b));
 for (int m=0;m<8;m++) for(int enabled=0;enabled<2;enabled++){
  mask=m;cursor=calls=0;mock.hw_map[0]=enabled;
  assert(!is_hardware_load_setfile(&mock,(ulong)data,0,1));
  assert(calls==enabled*__builtin_popcount(m) && cursor==3);
 }
 for (int i=0;i<920 && (size==656956 || i<64);i++) {
  b.size=i;assert(e850_setfile_layout(&b)==-EINVAL);
 }
 b.size=size-65;
 if(size==656956)assert(e850_setfile_layout(&b)==-EINVAL);
 printf("layout %zu, 16 slot/map cases PASS\n",size);
 free(data);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['cc','-x','c','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-o',exe,'-'],input=code.encode(),check=True)
 import subprocess,struct,hashlib
 path='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
 ref='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'
 for model,expected in [('4h5yc','9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26'),('5e9','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a'),('gm1sp','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')]:
  b=subprocess.check_output(['git','-C',path,'show',ref+'setfile_'+model+'.bin'])
  assert hashlib.sha256(b).hexdigest()==expected
  m,bits,v,rev,n,ips,data=struct.unpack_from('<II4s4sIII',b)
  print(model,hex(m),hex(bits),v,rev,n,ips,data)
  assert m==0x12345679 and n<=128 and ips<=32
  a=28+n*ips*4
  counts=struct.unpack_from('<%dI'%ips,b,a)
  t=a+4*ips
  entries=[struct.unpack_from('<II',b,t+8*i) for i in range(sum(counts))]
  print('counts',counts,'table end',t+len(entries)*8,'end',max(data+o+s for o,s in entries),'size',len(b))
  assert t+len(entries)*8<=data and all(o+s<=len(b)-data for o,s in entries)
  print('sizes',[s for _,s in entries][:20])
  subprocess.run([exe],input=b,check=True)
 v2=struct.pack('<17I',0x12345678,1,3,64,0,0,0,0,2,1,0,1,1,1,2,2,123)
 subprocess.run([exe],input=v2,check=True)
PY
```

# OV5647 단일 전면 카메라의 Device Tree 처리

6706b7f의 [전원 요청 전 검사](20261216-isp-ready_KO.md) 다음에 [학생 패치](../../tools/boot-stabilization/isp-front-profile.patch) 1781630c827f54a6a70a2017f57e906075bedc43e5a769d461fec5387e75727f를 적용한다. Samsung PABLO 원본 저작권·라이선스는 유지한다. 교수님 참고 코드나 외부 바이너리를 추가하지 않았다.

[부팅 로그](20261216-reset-prep_KO.md) 1673·1674는 chain_config 읽기 실패와 값 0이다. 1677–1684는 기본 vendor/default/is-vender.c에서 rear, rear2, front2, rear3, rear4, OIS, 조리개를 차례로 읽은 오류와 마지막 반환값이다. 전면 ID 219는 정상이다. 기존 코드는 속성마다 ret을 덮어썼고 is-dt.c는 오류를 기록한 후 계속했다. 현재 DT의 samsung,sensor-module은 하나이며 이름은 OV5647, 위치는 1, vender에는 front_sensor_id 하나뿐이다. CONFIG_CAMERA_VENDER_DEFAULT=y, CONFIG_CAMERA_CIS_OV5647_OBJ=m, 보안 카메라·OIS·조리개 옵션은 꺼져 있다.

실제 해당 구성에서만 전면 ID와 센서 ID, 위치, setfile_name을 확인하고 누락된 다른 센서에는 SENSOR_NAME_NOTHING(0)을 쓴다. 명시된 chain_config는 기존 읽기와 진단을 유지한다. 해당 단일 구성에서만 미기재 시 기존 관측값 0을 명시적으로 선택한다. 인식된 전면 프로필의 필수 값 불일치는 is_parse_dt에서 오류를 전파한다. 다른 이름·다중 모듈·추가 속성은 기존 처리로 넘긴다. 노드 참조는 반환한다. 센서에 전원을 넣거나 다른 모듈을 활성화하지 않는다.

시험에는 기존 부팅용 DT ca0efc62… 및 모드 수정 DT e925b82c…를 재사용했다. 임시 사본에서만 fdtput으로 변경했다. 실제 수정 함수와 libfdt를 연결하되 Linux OF 함수는 호스트 대역이다. 원래 모듈과 DT를 별도 보존했다. 보드에서 로그가 바뀌었는지, 실제 하드웨어 영상이 나오는지는 미확인이다.

### 증분 빌드와 ABI 대조

WSL Ubuntu · SHA256 `ba55e4281ed29d0698f57407b85b35bdfa5780110c3f11dd04d326d38609c903`

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-front-profile.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-isp-front-XXXXXXXX)
echo "$work"
echo "1781630c827f54a6a70a2017f57e906075bedc43e5a769d461fec5387e75727f  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-isp-power-ZdNdhXcT/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "31d515808b6999d72b9772c3988d9395eb4faeaeb42acb4d5e424f71badbdd53  $old/is-device-ischain.c" | sha256sum -c -
 echo "38853024665948eab11e2e9389629db69f36e38bc7be9c18315d261a8bf4ae56  $old/is-dt.c"|sha256sum -c -
 echo "a265e572657b1023b88879b23253a20304f4f753f9a31950a7531103a4cfc28b  $old/vendor/default/is-vender.c"|sha256sum -c -
 cp -a "/tmp/e850-isp-power-ZdNdhXcT/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/is-device-ischain.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 echo "1072819478ec1f08ddf0fed007b15e85cf9c0667f6dca53ada949141c7fc4204  $new/is-dt.c"|sha256sum -c -
 echo "08273c3f25bc2e1760403607b0eaca7bbc607d6f1fcf373ba368bde9751d4296  $new/vendor/default/is-vender.c"|sha256sum -c -
 echo "52ed6c09af837fd256c5fe53230ca6ae4499524c431f76e86aab84916d02506f  $new/vendor/default/e850-front-profile.h"|sha256sum -c -
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-dt.o|is-vender.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-dt.o' "$root/build.log"
 grep -Fq '/vendor/default/is-vender.o' "$root/build.log"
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
 strings "$root/fimc-is.ko" | grep -F 'ISP input %s unavailable before power' > "$root/power-guard.txt"
 test -s "$root/power-guard.txt"
 strings "$root/fimc-is.ko" | grep -F 'invalid OV5647 front profile' > "$root/ov-dt.txt"
 test -s "$root/ov-dt.txt"
 echo "$profile ABI PASS"
done
```

### 원본과 변형 DT 사본의 함수 시험

WSL Ubuntu · SHA256 `614cbe677346b164e75f6da2007ea42cae0c738a519c43e66916a72bd54526b1`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as sp,tempfile,hashlib
root=P.home()/'.local/share/e850-evidence'
cam=P('/tmp/e850-isp-front-i16d0uQH/ov5647-xchoe938/drivers/media/platform/exynos/camera')
src=(cam/'vendor/default/is-vender.c').read_text()
assert hashlib.sha256(src.encode()).hexdigest()=='08273c3f25bc2e1760403607b0eaca7bbc607d6f1fcf373ba368bde9751d4296'
header=P.home()/'soc-project/linux510-out-base/r3-residual-ov5647-xchoe938/vendor-src/scripts/dtc/libfdt'
code=r'''
#include <stdio.h>
#include <assert.h>
#include <errno.h>
#include <string.h>
#include <libfdt.h>
typedef uint32_t u32;
#define SENSOR_NAME_OV5647 219
#define SENSOR_NAME_NOTHING 0
#define SENSOR_POSITION_FRONT 1
#define ARRAY_SIZE(x) (sizeof(x)/sizeof((x)[0]))
static u32 front_sensor_id,front2_sensor_id,rear_sensor_id,rear2_sensor_id,rear3_sensor_id,rear4_sensor_id;
struct device_node{int off,refs;};
static struct device_node nodes[2],vnd;
static unsigned char data[256*1024] __attribute__((aligned(8)));
static struct device_node *of_node_get(struct device_node *p){p->refs++;return p;}
static void of_node_put(struct device_node *p){if(p)assert(--p->refs>=0);}
static struct device_node *of_find_compatible_node(struct device_node *p,void *type,const char *name){
 assert(!type);
 int i=p?1:0, off=fdt_node_offset_by_compatible(data,p?p->off:-1,name);
 of_node_put(p);
 if(off<0)return NULL;
 nodes[i].off=off;return of_node_get(&nodes[i]);
}
static const void *of_find_property(struct device_node *p,const char *n,int *len){return fdt_getprop(data,p->off,n,len);}
static int of_property_read_string(struct device_node *p,const char *n,const char **out){
 int len;*out=of_find_property(p,n,&len);return !*out||len<=0||(*out)[len-1]!=0?-EINVAL:0;
}
static int of_property_count_u32_elems(struct device_node *p,const char *n){
 int len;return of_find_property(p,n,&len)&&len%4==0?len/4:-EINVAL;
}
static int of_property_read_u32(struct device_node *p,const char *n,u32 *out){
 int len;const fdt32_t *v=of_find_property(p,n,&len);if(!v||len<4)return -EINVAL;*out=fdt32_to_cpu(*v);return 0;
}
'''
code+=src[src.index('int e850_front_profile('):src.index('#endif',src.index('int e850_front_profile('))]
code+=r'''
int main(int argc,char **argv){
 assert(argc==3);
 FILE *f=fopen(argv[1],"rb");assert(f);
 size_t n=fread(data,1,sizeof data,f);fclose(f);
 assert(fdt_check_header(data)==0&&n==fdt_totalsize(data));
 vnd.off=fdt_path_offset(data,"/exynos_is@14440000/vender");
 front_sensor_id=777;
 int want=atoi(argv[2]);
 assert(e850_front_profile(vnd.off<0?NULL:&vnd)==want);
 assert(!nodes[0].refs&&!nodes[1].refs);
 assert(front_sensor_id==(want==1?219:777));
 return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
 f=P(d)/'test.dtb';exe=P(d)/'front'
 sp.run(['cc','-I'+str(header),'-std=gnu11','-Wall','-Wextra','-Werror','-include','stdlib.h','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-x','c','-','-l:libfdt.so.1','-o',exe],input=code.encode(),check=True)
 s='/is_sensor_ov5647@36';v='/exynos_is@14440000/vender'
 cases=[(1,[]),(-22,['-d',v,'front_sensor_id']),(-22,['-r',v]),(-22,['-tu',v,'front_sensor_id','218']),(-22,['-tu',v,'front_sensor_id','219','219']),(-22,['-tu',s,'sensor_id','0']),(-22,['-tu',s,'position','0']),(-22,['-ts',s,'setfile_name','wrong.bin']),(-22,['-d',s,'setfile_name']),(0,['-ts',s,'sensor_name','other']),(0,['-ts',s,'status','disabled']),(0,['-p','-ts','/extra','compatible','samsung,sensor-module'])]
 cases += [(0,['-tu',v,k,'1']) for k in ('rear_sensor_id','rear2_sensor_id','rear3_sensor_id','rear4_sensor_id','front2_sensor_id','secure_sensor_id','ois_sensor_index','aperture_sensor_index')]
 for fn,h in [('e850-verified-profiles-p3eagea8/ports/ov5647.dtb','ca0efc62d1850f6a51edc82bdaa49778d5615fc28c793c778acf0fe0794d6feb'),('e850-inactive-ov-power-7accbnld/ov5647.dtb','e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb')]:
  data=(root/fn).read_bytes()
  assert hashlib.sha256(data).hexdigest()==h
  for want,args in cases:
   f.write_bytes(data)
   if args:sp.run(['fdtput',*args[:1],*(args[1:2] if args[0]=='-p' else []),f,*args[2 if args[0]=='-p' else 1:]],check=True)
   sp.run([exe,f,str(want)],check=True)
  print(h[:8],len(cases),'host cases')
PY
```

### 모듈 의존성과 비활성 보존

WSL Ubuntu · SHA256 `dfbf88f01fab66bfd4dfa1029b379ab761654c8e5892e6d52e6ce59ba84961ed`

```bash
python3 -I - save <<'PY'
from pathlib import Path as P
import hashlib,json,os,tempfile,subprocess,sys,zlib
os.umask(0o077)
root=P.home()/'.local/share/e850-evidence'
base=root/'e850-verified-profiles-p3eagea8/ports'
a=P('/tmp/e850-isp-front-i16d0uQH/ov5647-xchoe938')
m=root/'e850-inactive-mode1-seu8hbg6'
sym=P('/tmp/e850-isp-front-i16d0uQH/ov5647-xchoe938/build/Module.symvers')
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
assert run('fdtget','-ts',dt,'/is_sensor_ov5647@36','setfile_name')=='setfile_ov5647.bin'
assert run('fdtget','-tu',dt,'/exynos_is@14440000/vender','front_sensor_id')=='219'
assert run('fdtget','-tu',dt,'/is_sensor_ov5647@36','sensor_id')=='219'
assert len(new)==len(old) and [(u,v) for u,v in zip(old,new) if u!=v]==[(46,30)]
assert run('fdtget','-tu',dt,'/is_sensor_ov5647@36/modes/mode1','common').split()[:3]==['1296','972','30']
table='/exynos_is@14440000/is_dvfs/table0'
assert len(run('fdtget','-p',dt,table).splitlines())==237
assert [int(run('fdtget','-tu',dt,table,'front_preview_'+n)) for n in ('cam','int','mif')]==[670000,534000,676000]
drivers=[('fimc_is',a/'fimc-is.ko','4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b'),('is_cis_ov5647',m/'is-cis-ov5647.ko','737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e')]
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
 d=P(tempfile.mkdtemp(prefix='e850-inactive-ov-front-',dir=root))
 data['manifest.json']=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
 for n,b in data.items():
  with (d/n).open('xb') as f:f.write(b)
  assert checked(d/n,sha(b))==b
 print(d.name,sha(data['manifest.json']))
PY
```

## 결과

- Clang r450784e. 빌드 로그 4a0381cc7b72a6014d852bb351ba4d95c3061d5c4fe76cb50d7fda2b4f1be85e, 원본 모듈 9f68c387d34773325bcf97dbd5f9b8c7c67924fe2fa15765f62580609d04ea85, 디버그 제거본 4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b. 두 오브젝트 재컴파일, 경고·오류 0, 309/52 심벌 일치. 전원 전 검사와 단일 전면 프로필의 진단 문자열을 모두 확인했다.
- 최초 호스트 실행은 위 코드의 -fsanitize=address,undefined를 -fsanitize=undefined로, save를 check로 지정했다. 일반 WSL에서는 위 그대로 set -e 조건에서 함수 검사 후 저장했다. 두 실행 모두 DT별 20건 통과. 각 입력에 대해 정상 1, 필수 항목 오류 8, 기존 처리 11 및 모의 노드 참조 반환 확인. CIS 의존성 5+13, 변조·누락 10건 확인. is_parse_dt 전체와 실제 커널의 OF 호출은 보드 검증이 필요하다.
- WSL 개인 보관 e850-inactive-ov-front-akh5f5vz/manifest.json b47a6a346347e9b8822be6badb621cdc934b117d78cb15299261a1d0d4f8bbec. CIS·DT 보존, 보드 설치·부팅·펌웨어 복사 없음. 실제 적용 후에는 새 부팅에서 전면 식별과 기본 체인 선택, DVFS 표, 장치 결합, 오류 여부를 확인한다. 입력 자료가 없으면 영상 처리 시작을 보류한다. 기존 7f5273e8… 사본은 비교에 사용한다.

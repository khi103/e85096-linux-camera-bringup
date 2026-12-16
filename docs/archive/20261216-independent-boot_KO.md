# 초기 USB·RTC의 출처와 일회 기동 준비

기준 bf8e6ae. 보드와 Windows 연결 상태를 바꾸지 않고 진행했다. 여기 있는 실험 명령은 당시 경로와 해시를 사용한다. 신규 빌드는 [초기 USB 모듈](../../modules/e850-vbus/README_KO.md)을 따른다.

## 결과

- 초기 세 파일 조합 모두 stage1-storage f6bbcfd28b…와 stage1-usb bcba37afa6…가 같다. USB 복구 모듈은 세 이미지에서 11616 B, SHA256 f4efd2c722164d990de94dc62fdaf600a1426ba3849f353af0712a85a5e39829다. WSL에 보존된 빌드 소스와 개발 참고 구현의 C 파일은 바이트 일치한다. [출처와 라이선스](../../modules/e850-vbus/README_KO.md)를 분리했다. 아래 최초 확보 기록은 출처 감사 전용이며 이후에는 저장소 사본만 사용한다.
- 별도 빌드 IdpkSGhL의 7개 참조 심벌 CRC와 모듈 정보 일치. 결과 dded8cc8…의 불일치는 ELF .note.gnu.build-id의 0부터 세어 6352~6371 바이트에만 있었다. 디버그 경로가 달라졌음을 비공개 원본의 문자열로 확인했다. 07gGD13p에서 기존 배치처럼 임시 build/ext-e850-vbus를 쓰고 디버그 경로를 매핑하니 build ID까지 전체 일치했다. 원본 파일에서 값을 복사해 넣지 않았다. 기존 r3 출력 트리를 사용한 증거이며 신규 개발 PC의 커널 전체 재현은 남아 있다.
- RTC는 vendor-src 3b6b9ca5103485746684be1921bc01c0c04c8420의 drivers/rtc/rtc-s2mpu12.c, SHA256 a18742284d6292e04b3f97f849c6b6398ccbdd40b215d524a59fbe59c5fac21c와 빌드 트리의 drivers/rtc/rtc-s2mpu12.ko에 대응한다. 초기 저장 경로에서 bin/e850-rtc-s2mpu12.ko로 이름을 바꾼다. VBUS와 같은 strip을 추정한 첫 비교는 실패했다. 기존 빌드의 **strip 전** 37bf4a4e…와 세 이미지 모두 일치한다. [기존 설치 코드](../../tools/boot-stabilization/e850-r3-install.py)도 참조한다.
- 65개 명령의 기존 기본 부팅 응답을 대역에 넣고 실제 sb, rb를 PTY로 연결했다. 표준 사용자에게 기존 session.log 읽기 권한이 없어 기존 root WSL 경로로만 과거 로그를 읽었다. 저장 환경 01b99e84…, 커널 7ab0f2cf, DTB a9438ca7, 기본 f004e89e 검증 후 별도 후보 41a7ed22…의 2764600 B CRC f78f9e8d를 검증했다. 기본 3종의 CRC 오류와 대체 전송 9종, 기동 5종 반례를 거부했다. 대역 본문 563a273ce9af7392ac0163890ba5cad22cf1affb94792380a791262b33881f0b. 실물의 FTDI 수신·재부팅·기본 경로 교환·독립 전원 동작은 미실시다. 대역에서 쓴 고정 난수·가상 프롬프트·기동 표식은 실물 판정에 쓸 수 없다.

## 직전 패닉의 범위

[최초 예외와 시간 순서](20261216-isp-remaining_KO.md)의 원본에서 SEQ 29와 30 표식 사이 마지막 커널 시작과 현재 부팅의 초기 메모리 영역 8개가 같다. SEQ 30 표식은 그 기동의 2.436초에 나타난다. free_pages_and_swap_cache의 당시 레지스터와 include/asm-generic/tlb.h 및 mm/mmu_gather.c의 배열 배치를 맞추면 4 KiB 페이지에서 헤더 16 B 뒤 포인터 510개가 들어간다. 당시 총 302개 중 272개가 남은 시점이며 0부터 셀 때 30번 슬롯에서 NULL을 읽은 정황이다. 단순히 배열 끝에 도달한 상태로 설명되지 않는다. 선형 매핑의 시작 주소를 하위 DRAM 시작으로 가정할 때 슬롯 추정 위치는 기록된 예약 영역 25개에 없다. 실제 페이지 테이블 덤프 없이 물리 주소를 확정할 수 없다.

dw_mmc의 FMP 설정에서 64비트 기술자는 128 B이며 데이터 주소의 상·하위 비트를 나눠 기록한다. 4 KiB 단위 분할과 최대 요청 크기 계산을 확인했다. 이 소스만으로 실제 전송 중 잘못된 주소나 메모리 손상 주체를 판단할 수 없다. 기존 패닉의 최초 원인은 미확정이다. 대용량 저장소 재탐색과 같은 장애 재현을 하지 않았다.

### 기존 파일과 GPL 원문 보존 이력

WSL Ubuntu · SHA256 `5a522e9936e491d892de40d056962c1dc0272b06fefb62d01a88157120a63eb1`

```bash
set -eu
d=modules/e850-vbus
test ! -e "$d"
mkdir -p "$d"
git -C "$HOME/soc-project/e85096-dvs-bringup" show 01f6e44726e4d68a9e678f54e5ab0df8a7c41adc:modules/e850-vbus/e850-vbus.c > "$d/e850-vbus.c"
echo "2dd6ad7d167fb0e2725723698bb891545e70e0c69f45b8b8943d70f7bb203d9c  $d/e850-vbus.c
8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643  /usr/share/common-licenses/GPL-2" |sha256sum -c -
cp /usr/share/common-licenses/GPL-2 "$d/COPYING"
printf '%s\n' '# SPDX-License-Identifier: GPL-2.0' 'obj-m := e850-vbus.o' 'ccflags-y += -I$(srctree)/drivers/usb/dwc3' > "$d/Kbuild"
```

### 독립 사본을 이용한 첫 비교와 build ID 차이

WSL Ubuntu · SHA256 `8fb40594ed7293292cedd9aad9d848d7db94640fc6a651b6efec7c1abb6fb66d`

```bash
set -euo pipefail
umask 077
top=$HOME/soc-project/linux510-out-base/r3-regdb-6eyv3jp4
src=$top/vendor-src
o=$top/build
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
test "$(git -C "$src" rev-parse HEAD)" = 3b6b9ca5103485746684be1921bc01c0c04c8420
echo "ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777  $o/.config
cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6  $o/Module.symvers
2dd6ad7d167fb0e2725723698bb891545e70e0c69f45b8b8943d70f7bb203d9c  modules/e850-vbus/e850-vbus.c" | sha256sum -c -
work=$(mktemp -d /tmp/e850-vbus-XXXXXXXX)
echo "$work"
out=$work/build
new=$work/ext-e850-vbus
mkdir -p "$new" "$out/arch/arm64"
cp -a "$o"/{.config,Module.symvers,include,scripts,Makefile} "$out/"
cp -a "$o/arch/arm64/include" "$out/arch/arm64/"
cp modules/e850-vbus/{Kbuild,e850-vbus.c} "$new/"
name=e850-vbus.ko
llvm-strip --strip-debug -o "$work/orig.ko" "$o/ext-e850-vbus/$name"
echo "f4efd2c722164d990de94dc62fdaf600a1426ba3849f353af0712a85a5e39829  $work/orig.ko" |sha256sum -c -
for f in e850-inactive-ov-boot-d0pw7qqo e850-early-pair-ct54k0_e/candidate e850-phy-ov-5bsi87eb/candidate; do
 zcat "$HOME/.local/share/e850-evidence/$f/trial-initramfs.cpio.gz"|cpio -i --to-stdout '*e850-vbus.ko' 2>/dev/null|cmp - "$work/orig.ko"
done
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$work/build.log" 2>&1 || { tail -18 "$work/build.log"|cut -c1-170;exit 1; }
grep -Ei 'WARN|error' "$work/build.log" || true
llvm-strip --strip-debug -o "$work/$name" "$new/$name"
for k in depends vermagic name alias license;do diff <(modinfo -F "$k" "$work/orig.ko"|sort) <(modinfo -F "$k" "$work/$name"|sort); done
diff <(modprobe --dump-modversions "$work/orig.ko"|sort) <(modprobe --dump-modversions "$work/$name"|sort)
modprobe --dump-modversions "$work/$name"|wc -l
sha256sum "$work/$name"
cmp "$work/$name" "$work/orig.ko"
```

### 디버그 경로 대응 후 11616 B 전체 일치

WSL Ubuntu · SHA256 `c0a74433affd8986bfb1cd6f86a55d476ca4be8ef041bc3b777c67172e8da969`

```bash
set -euo pipefail
umask 077
top=$HOME/soc-project/linux510-out-base/r3-regdb-6eyv3jp4
src=$top/vendor-src
o=$top/build
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
test "$(git -C "$src" rev-parse HEAD)" = 3b6b9ca5103485746684be1921bc01c0c04c8420
echo "ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777  $o/.config
cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6  $o/Module.symvers
2dd6ad7d167fb0e2725723698bb891545e70e0c69f45b8b8943d70f7bb203d9c  modules/e850-vbus/e850-vbus.c" | sha256sum -c -
work=$(mktemp -d /tmp/e850-vbus-XXXXXXXX)
echo "$work"
out=$work/build
new=$out/ext-e850-vbus
mkdir -p "$new" "$out/arch/arm64"
cp -a "$o"/{.config,Module.symvers,include,scripts,Makefile} "$out/"
cp -a "$o/arch/arm64/include" "$out/arch/arm64/"
cp modules/e850-vbus/{Kbuild,e850-vbus.c} "$new/"
name=e850-vbus.ko
llvm-strip --strip-debug -o "$work/orig.ko" "$o/ext-e850-vbus/$name"
echo "f4efd2c722164d990de94dc62fdaf600a1426ba3849f353af0712a85a5e39829  $work/orig.ko" |sha256sum -c -
for f in e850-inactive-ov-boot-d0pw7qqo e850-early-pair-ct54k0_e/candidate e850-phy-ov-5bsi87eb/candidate; do
 zcat "$HOME/.local/share/e850-evidence/$f/trial-initramfs.cpio.gz"|cpio -i --to-stdout '*e850-vbus.ko' 2>/dev/null|cmp - "$work/orig.ko"
done
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS="-D__ANDROID_COMMON_KERNEL__ -fdebug-prefix-map=$out=$o" M="$new" -j2 modules > "$work/build.log" 2>&1 || { tail -18 "$work/build.log"|cut -c1-170;exit 1; }
grep -Ei 'WARN|error' "$work/build.log" || true
llvm-strip --strip-debug -o "$work/$name" "$new/$name"
for k in depends vermagic name alias license;do diff <(modinfo -F "$k" "$work/orig.ko"|sort) <(modinfo -F "$k" "$work/$name"|sort); done
diff <(modprobe --dump-modversions "$work/orig.ko"|sort) <(modprobe --dump-modversions "$work/$name"|sort)
modprobe --dump-modversions "$work/$name"|wc -l
sha256sum "$work/$name"
python3 -I - "$work" <<'PY'
from pathlib import Path
import subprocess as s,sys,hashlib,struct
d=Path(sys.argv[1])
orig,copy=[(d/n).read_bytes() for n in ('orig.ko','e850-vbus.ko')]
assert len(orig)==len(copy)
header=struct.pack('<III4s',4,20,3,b'GNU\0')
assert orig.count(header)==copy.count(header)==1
i=orig.index(header)+len(header)
assert orig[:i]==copy[:i] and orig[i+20:]==copy[i+20:]
print('IDENTICAL',orig==copy,'build-id offset',i,'size',len(orig),'diff',sum(a!=b for a,b in zip(orig,copy)))
for n in ('orig.ko','e850-vbus.ko'):
 print(s.check_output(['readelf','-SW',d/n],text=True).split('.note.gnu.build-id')[1].splitlines()[0])
PY
```

### 세 초기 이미지의 RTC와 USB 준비 순서

WSL Ubuntu · SHA256 `789472a5273a94a2282fea1a6608516f4720cd03737cadebf706d6065058fb7c`

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,subprocess as s,gzip
base=Path.home()/'.local/share/e850-evidence'
o=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build'
strip=Path.home()/'soc-project/toolchains/clang-r450784e/bin/llvm-strip'
sha=lambda b:hashlib.sha256(b).hexdigest()
path=o/'drivers/rtc/rtc-s2mpu12.ko'
rtc=path.read_bytes()
assert sha(rtc)=='37bf4a4e8a76e9a45f7a6cdf98c20ea0e0c535546faa6b2213086ca10d8e9e72'
assert sha(s.check_output([strip,'--strip-debug','-o','-',path]))=='d13bb31759bffc39cea058a6bed0edf59a0e1ba560fd964e6df613d37975dd1e'
print('RTC',sha(rtc))
seen=set()
for name,pin in [('e850-inactive-ov-boot-d0pw7qqo','bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356'),('e850-early-pair-ct54k0_e/candidate','b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'),('e850-phy-ov-5bsi87eb/candidate','41a7ed228c80adcc7263918d0b5ce82e15f63e8337f7b0478023c8549e946bde')]:
 raw=(base/name/'trial-initramfs.cpio.gz').read_bytes()
 assert sha(raw)==pin
 def read(path):
  r=s.run(['cpio','-i','--to-stdout',path],input=gzip.decompress(raw),capture_output=True,check=True)
  assert r.stdout
  return r.stdout
 assert read('bin/e850-rtc-s2mpu12.ko')==rtc
 st=read('bin/stage1-storage')
 usb=read('bin/stage1-usb')
 seen.add((sha(st),sha(usb)))
 assert st.index(b'/bin/stage1-usb --setup-only') < st.index(b'switch_root "$NR"')
 seq=[b'cat "$OTG/driver_override"',b'Exynos OTG probe synchronized',b'OTG peripheral idle before ACM',b'put "$G/UDC"',b'/bin/stage1-load vbus',b'if [ "$REQUESTED_MODE" = "--setup-only" ]',b'ACM setup complete; no host wait',b'exit 0',b'Waiting for USB host configuration']
 assert [usb.index(m) for m in seq]==sorted(usb.index(m) for m in seq)
 print(pin[:8],sha(st)[:10],sha(usb)[:10])
print('distinct pairs',len(seen))
PY
```

### U-Boot 실측 응답과 YMODEM 전송 결합 대역

WSL Ubuntu · SHA256 `7abfb9e9c6b59da1bbe437040300e03fc3e9cf6c5824d521ad7c823b37765a35`

```bash
timeout 100 wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'OUTER'
from pathlib import Path
import inspect,hashlib,zlib,runpy
sha=lambda b:hashlib.sha256(b).hexdigest()
doc=Path('docs/archive/20261216-acm-ep0_KO.md').read_bytes()
assert sha(doc)=='73cd29836f5234d13cd5963f1c6acfd2d963e241cc582bc9f2e30a073b2601ae'
fixture=doc.decode().split('a1942457cfa38e0eb6904ebc67ceb055e5d0d669d86d5b698e39bb717586a22d',1)[1].split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
D=Path('tools/boot-stabilization')
controller=D/'e850-ov-functional-trial.py'
assert sha(controller.read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
assert sha((D/'e850-auto.py').read_bytes())=='d662d4e6d0924c2567f3f4e650dc8d049ea17b1d18fc77ce11b02b2aaffb160c'
def original():
 from pathlib import Path
 import hashlib,re,sys
 trial=(Path.home()/'.local/share/e850-evidence/e850-fit-boot-oquzep4j/session.log').read_bytes()
 assert hashlib.sha256(trial).hexdigest()=='973b5119c84d3f73adab1a81ae2e9a79dca48715231f1d490bfa12a8dd9794a4'
 text=trial.decode(errors='replace').replace('\r','')
 from pathlib import Path
 import sys,runpy,inspect,re,hashlib
 assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
 ns=runpy.run_path(sys.argv[1])
 f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
 z,promote,ins,x,mf,new,env=ctx
 t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
 base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
 import types
 assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
 g=ns['acm_external_start'].__globals__.copy()
 assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
 g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','f004e89e')}
 lan=inspect.getsource(ns['lan_supply_edit'])
 start=lan.index("    verify('regulator-name', 'vmmc')")
 end=lan.index("    verify('regulator-name', 'vdd_lan')")
 lan=lan[:start]+lan[end:]
 assert 'fdt set' not in lan and 'regulator-always-on' in lan
 exec(lan,g)
 exec(inspect.getsource(ns['i2c_loaded']),g)
 parts=text.split('[HOST] U-Boot: ')[1:]
 first=next(i for i,v in enumerate(parts) if v.startswith('ext4load mmc 0:18 80000000 '))
 last=max(i for i,v in enumerate(parts[first:],first) if v.startswith('fdt header\n'))
 records=parts[first:last+1]
 old='/boot/e850-ov-ready-30f86673/'
 active='/boot/e850-r3-tmu-trial/'
 assert sum(s.startswith('ext4load') and old in s for s in records)==2
 key=re.match(r"setenv r([0-9a-f]{4})0 '",records[6])[1]
 from unittest.mock import patch
 def replay(rows=records):
  pending=list(rows)
  def read(fd,line,*args,**kw):
   assert fd is None and 'saveenv' not in line and 'fdt set' not in line
   actual,reply=pending.pop(0).split('\n',1)
   assert actual.replace(old,active)==line,(len(pending),actual.split()[0],line.split()[0])
   assert '\n=> ' in reply
   return reply.replace(old,active).split('\n=> ',1)[0]+'\n=> '
  sim=types.SimpleNamespace(read_env_value=a.read_env_value,command=read,check_crc=a.check_crc,verify_header=a.verify_header,note=lambda _:None)
  with patch.object(integration,'os',types.SimpleNamespace(urandom=lambda n:bytes.fromhex(key) if n==2 else None)):
   out=g['i2c_loaded'](sim,None,resume,integration,plan,new,pair='ports',lan_supply=True)
  assert not pending and out=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
  return out
 for crc in ('7ab0f2cf','a9438ca7','f004e89e'):
  assert sum(s.count(crc) for s in records)==1
  try:replay([s.replace(crc,'f78f9e8d') for s in records])
  except RuntimeError as ex:assert 'CRC/range mismatch' in str(ex)
  else:raise AssertionError('CRC mismatch')
 print('ACTIVE NEGATIVE 3/3',len(records),flush=True)
 return replay
check_before_load=original()
ns=runpy.run_path(str(controller))
g=ns['acm_external_start'].__globals__.copy()
prev='41d7abe4ef1a0d2b9c9d0de5ea2e8b98da5fd746e87d77fc268cf3fe2e7fcab2'
new='41a7ed228c80adcc7263918d0b5ce82e15f63e8337f7b0478023c8549e946bde'
def adapt(s):
 return s.replace(prev,new).replace('2a3bed','2a2f38').replace('217d1497','f78f9e8d')
base=Path.home()/'.local/share/e850-evidence'
orig=base/'e850-inactive-ov-boot-d0pw7qqo'
for p,h,crc in [(orig/'trial-initramfs.cpio.gz','bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356','f004e89e'),(orig/'ov5647.dtb','30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af','a9438ca7'),(Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1','7ab0f2cf')]:
 data=ns['checked'](p,h,46926148)
 assert zlib.crc32(data)==int(crc,16)
assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','f004e89e')}
for name in ('i2c_loaded','acm_payload','acm_loady','acm_ram_trial','acm_external_start'):
 exec(adapt(inspect.getsource(ns[name])),g)
 assert g[name].__globals__ is g
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
assert len(data)==46926148
try:g['acm_payload'](orig/'trial-initramfs.cpio.gz')
except RuntimeError as e:assert 'Identity differs' in str(e)
else:raise AssertionError('old same-length payload')
try:g['acm_payload'](base/'e850-early-pair-ct54k0_e/candidate/trial-initramfs.cpio.gz')
except RuntimeError as e:assert 'Identity differs' in str(e)
else:raise AssertionError('thermal-only image')
fixture=adapt(fixture).replace('2767853','2764600').replace('8c5a3bec','8c5a2f37')
def once(old,new):
 global fixture
 assert fixture.count(old)==1,old
 fixture=fixture.replace(old,new)
once('e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz','e850-phy-ov-5bsi87eb/candidate/trial-initramfs.cpio.gz')
once("p.name.encode()","b'acm-initramfs.cpio.gz'")
once("ns=runpy.run_path(str(D/'e850-ov-functional-trial.py'))","ns=g")
once("end.replace('2764600','2764600')","end.replace('2764600','2767853')")
once("end.replace('002a2f38','002a2f38')","end.replace('002a2f38','002a3bed')")
once("fake(crc='eaf927fb')","fake(crc='8a763079')")
once(" events.append('loaded')"," assert check_before_load()==old\n events.append('loaded')")
assert 'pty.openpty()' in fixture and 'acm_external_start' not in fixture
print('SAME_SIZE_REJECTED',sha(fixture.encode()),flush=True)
exec(compile(fixture,'R143-OV-PTY','exec'),dict(g=g,check_before_load=check_before_load))
OUTER
```

### 저장된 패닉과 드라이버의 주소 처리 비교

WSL Ubuntu · SHA256 `d31cd7ed17988a9b4d12f9e1db198d1edba8ab3a04fc362ea68d1918fd72316f`

```bash
python3 -I - <<'PY'
from pathlib import Path
import re,hashlib
home=Path.home()
d=home/'.local/share/e850-evidence'
k=home/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/vendor-src'
def data(name,h):
 b=(d/name).read_bytes()
 assert hashlib.sha256(b).hexdigest()==h
 return b.replace(b'\0',b'').decode(errors='replace')
before,panic=data('e850-last-kmsg-thx3354c','48900ca35abfe559fd2ffa66d532cc07c4c9ce66eaa4c5834f54874903d69572').split('Kernel Booting SEQ #30')
pre=before.split('Kernel Booting SEQ #29')[-1]
assert pre.count('Booting Linux on physical CPU')==1
head=pre.split('Booting Linux on physical CPU')[1]
current=data('e850-default-start-4vzfrxob','c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be')
cfg=(k/'../build/.config').read_bytes()
assert hashlib.sha256(cfg).hexdigest()=='ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777'
for opt in ['ARM64_VA_BITS=39','ARM64_4K_PAGES=y','SPARSEMEM_VMEMMAP=y','MMC_DW_EXYNOS_FMP=y']:
 assert ('CONFIG_'+opt+'\n') in cfg.decode()
assert 'batch->pages[batch->nr++] = page;' in (k/'mm/mmu_gather.c').read_text()
assert 'struct mmu_gather_batch' in (k/'include/asm-generic/tlb.h').read_text()
assert 'free_pages_and_swap_cache+0x50/0x138' in panic
regs={int(a):int(b,16) for a,b in re.findall(r'\bx(19|20|21|22|23):\s+([0-9a-f]{16})',panic)}
n,base,ptr,left,slot=[regs[i] for i in range(19,24)]
idx=(slot-base)//8
assert not ptr and base%4096==16 and idx==n-left and slot==base+8*idx
print('nr,remaining,index,capacity',n,left,idx,(4096-16)//8)
assert 0<=idx<n<=(4096-16)//8
def getranges(raw,patt):
 return {(int(a,16),int(b,16)) for a,b in re.findall(patt,raw)}
def mapping(raw):
 nodes=getranges(raw,r'node\s+0: \[mem (0x\w+)-(0x\w+)\]')
 reserved=getranges(raw,r'OF: reserved mem: (0x[0-9a-f]+)\.\.(0x[0-9a-f]+)')
 assert nodes and reserved
 pa=(slot & ((1<<39)-1))+min(x for x,y in nodes)
 assert min(x for x,y in nodes)==0x80000000 and any(x<=pa<=y for x,y in nodes)
 print('node ranges/reserved',len(nodes),len(reserved),'hypothetical slot in reserved',any(x<=pa<=y for x,y in reserved))
 return nodes,pa
n1,p1=mapping(head)
n2,p2=mapping(current)
print('same ranges',n1==n2,'same slot estimate',p1==p2)
assert 'IDMAC supports 64-bit address mode' in panic
mmc=(k/'drivers/mmc/host/dw_mmc.c').read_text()
for key in ['u64 mem_addr = sg_dma_address','desc->des4 = mem_addr & 0xffffffff','desc->des5 = mem_addr >> 32','mem_addr += desc_len','mmc->max_seg_size = 0x1000','mmc->max_req_size = mmc->max_seg_size * host->ring_size']:
 assert key in mmc
h=(k/'drivers/mmc/host/dw_mmc.h').read_text().split('struct idmac_desc_64addr {')[1].split('};')[0]
assert re.findall(r'u32 des(\d+);',h)==list(map(str,range(32)))
print('IDMAC64 FMP descriptor bytes',32*4)
PY
```

### 초기 모듈 가이드 본문 그대로 실행

WSL Ubuntu · SHA256 `3cb4751537a55df97d34b3ab3037e4cafafe223f29d10bb4cfc240a725297a0c`

```bash
set -euo pipefail
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
export KERNEL_SRC="$HOME/soc-project/linux510-out-base/r3-regdb-6eyv3jp4/vendor-src"
export KERNEL_OUT=/tmp/e850-vbus-07gGD13p/build
test -s "$KERNEL_OUT/Module.symvers"
python3 -I - <<'PY'
from pathlib import Path
import subprocess as s,re,hashlib,os
readme=Path('modules/e850-vbus/README_KO.md').read_text()
code,=re.findall(r'^```bash\n(.*?)^```$',readme,re.S|re.M)
print(hashlib.sha256(code.encode()).hexdigest(),flush=True)
s.run(['bash','-n'],input=code.encode(),check=True)
r=s.run(['bash'],input=code.encode(),capture_output=True,check=True)
p=Path(r.stdout.decode().strip().splitlines()[-1].split()[-1])
ref=Path(os.environ['KERNEL_OUT']).parent/'orig.ko'
a,b=ref.read_bytes(),p.read_bytes()
assert len(a)==len(b)==11616 and a[:6352]==b[:6352] and a[6372:]==b[6372:]
sym={name:int(crc,16) for crc,name,*_ in (line.split() for line in (Path(os.environ['KERNEL_OUT'])/'Module.symvers').read_text().splitlines())}
items=[line.split() for line in s.check_output(['modprobe','--dump-modversions',p],text=True).splitlines()]
assert len(items)==7 and all(sym[name]==int(crc,16) for crc,name in items)
print('independent build',p.parent.name,hashlib.sha256(b).hexdigest(),len(items),s.check_output(['modinfo','-F','depends',p],text=True).strip())
PY
```

실습자용 블록 b3745d16ed9c7dacd3380fe3b1db913238d2bc403580377d060ffc2779f283ef. 강의자료나 개발 참고 저장소를 사용하지 않았다. 기존 r3 소스·생성 헤더 트리에 연결한 일반 임시 경로에서 13b496e1be2946ac5ef19c3853d82c91112bca34427632c3fb6d1dcec246bfd5, build ID 20 B 구간을 제외한 전체 바이트와 Module.symvers CRC 7/7 일치, modinfo depends는 dwc3-exynos-usb다. 보드에 이 파일을 배치하지 않았다.

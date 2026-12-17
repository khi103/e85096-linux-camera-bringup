
# OV5647 하드웨어 ISP 수직 블랭킹 조정과 부팅 실측

30 fps 후보의 준비·실험 기록이다. 앞선 60 fps 명목 모드의 커널 원문 비교는 [기본 부팅 후보 시험](20261217-isp-default_KO.md)에 있다. 과거 장비의 세션 식별자에 묶인 명령을 다른 보드에서 바로 실행하지 않는다.

### ISP 경로에만 VTS 1050을 적용하는 CIS 증분 빌드

WSL Ubuntu · SHA256 `70cc8c930de6cb6668c951cdd371e0579f15f01c2025134eb9603295ca9ed4b9`

```bash
set -euo pipefail
umask 077
patch="$PWD/tools/boot-stabilization/ov5647-isp-vblank.patch"
echo "260b3f239190db2238c4c59f1c6192f4fd8db0bb3de04252b72bf4d7aa7ddf4b  $patch" |sha256sum -c -
src=/tmp/e850-isp-eof-1yRnHwXx
base="$HOME/soc-project/linux510-out-base/r3-residual-ov5647-xchoe938"
cam=drivers/media/platform/exynos/camera
cis=sensor/module_framework/cis
module=arch/arm64/boot/dts/exynos/board/erd/camera/module_ov5647.dtsi
root=$(mktemp -d /tmp/e850-isp-period-XXXXXXXX)
echo "$root"
m="$root/$cam"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
cd "$root"
mkdir -p "$m/$cis" "$(dirname "$module")" csi-candidate
cp -a "$src/build" .
cp -a "$src/$cam/$cis/." "$m/$cis/"
main=/tmp/e850-ov-sirc-KKg6QD4p/ov5647-xchoe938
echo "bc9178fce88acabf3764f112c3bd42e198827aa4b1e3c7855e5fcad10ae825f0  $main/$cam/Module.symvers" |sha256sum -c -
for h in is-device-csi.h is-device-sensor.h include/is-common-config.h;do cmp "$base/vendor-src/$cam/$h" "$main/$cam/$h";done
cp "$main/$cam/Module.symvers" "$m/"
cp "/tmp/e850-ovrate-TZqYsEL9/$module" "$module"
test -z "$(find "$m" -type l -print -quit)"
find "$m/$cis" -type f -name '*.cmd' -exec sed -i "s|$src/$cam/|$m/|g" {} +
echo "dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da  $src/csi-candidate/is-cis-ov5647.ko"|sha256sum -c -
echo "ff5b76b1da97458dce822f4e57a6929bd8aa0a5803f8339ea59c32abe047fddd  $m/$cis/is-cis-ov5647.c" |sha256sum -c -
echo "1b70beaf5f6e54696ce923d20584d5d586e6b5e8ea5dfd6f8e79d9e1f1d5a932  $m/$cis/is-cis-ov5647-setA.h" |sha256sum -c -
git apply --unidiff-zero --check "$patch"
git apply --unidiff-zero "$patch"
if git apply --unidiff-zero --check "$patch" 2>/dev/null;then exit 1;fi
cd "$root"
echo "1c6db12400edb060274c058e2427e317dc42fd1c19e12d6b228f6637fb7ed216  $m/$cis/is-cis-ov5647.c" |sha256sum -c -
make_opts=(-C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ -j2)
old="$HOME/soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/$cam/$cis"
incl=()
for suffix in '' /include /interface /hardware /hardware/api /vendor /sensor/csi /sensor/module_framework /vendor/mcd/preprocessor /ischain/is-v8_20_0 /vendor/default /vendor/default/v8_20_0 -pp; do
 if test ! -d "$base/vendor-src/$cam$suffix"; then echo "Original include absent: $suffix"; fi
 incl+=("-I$base/vendor-src/$cam$suffix")
done
head -1 "$old/.is-cis-ov5647.o.cmd" | tr ' ' '\n' | grep "^-I.*/$cam" |head -13 |sed "s|^-I.*/$cam|-I$base/vendor-src/$cam|" > csi-candidate/old-includes
printf '%s\n' "${incl[@]}" |cmp - csi-candidate/old-includes
make "${make_opts[@]}" M="$m/$cis" KBUILD_EXTRA_SYMBOLS="$m/Module.symvers" "subdir-ccflags-y=${incl[*]}" is-cis-ov5647.ko > csi-candidate/sensor-fixed.log 2>&1 || { tail -18 csi-candidate/sensor-fixed.log |cut -c1-190; exit 1; }
tail -9 csi-candidate/sensor-fixed.log
modprobe --dump-modversions "$old/is-cis-ov5647.ko" |sort > csi-candidate/old-cis.crc
modprobe --dump-modversions "$m/$cis/is-cis-ov5647.ko" |sort > csi-candidate/new-cis.crc
awk '$2=="usleep_range" && $1=="0x12a38747" && $3=="vmlinux"{print $1 "\t" $2}' build/Module.symvers > csi-candidate/added.crc
test "$(wc -l < csi-candidate/added.crc)" = 1
cat csi-candidate/{old-cis,added}.crc|sort > csi-candidate/expected.crc
diff -u csi-candidate/{expected,new-cis}.crc
grep -q 'CC .*is-cis-ov5647.o' csi-candidate/sensor-fixed.log
if grep -E 'warning:|error:' csi-candidate/sensor-fixed.log;then exit 1;fi
cmp "$base/build/.config" build/.config
cmp "$base/build/Module.symvers" build/Module.symvers
llvm-strip --strip-debug -o csi-candidate/is-cis-ov5647.ko "$m/$cis/is-cis-ov5647.ko"
for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
 test "$(modinfo -F "$field" "$old/is-cis-ov5647.ko")" = "$(modinfo -F "$field" csi-candidate/is-cis-ov5647.ko)"
done
modprobe --dump-modversions csi-candidate/is-cis-ov5647.ko|sort|cmp - csi-candidate/expected.crc

test "$(wc -l < csi-candidate/new-cis.crc)" -eq 19
modprobe --dump-modversions "$src/csi-candidate/is-cis-ov5647.ko"|sort|cmp - csi-candidate/expected.crc
sha256sum csi-candidate/is-cis-ov5647.ko "$m/$cis"/is-cis-ov5647{.c,-setA.h}
stat -c %s csi-candidate/is-cis-ov5647.ko
aarch64-linux-gnu-objcopy -O binary -j .note.gnu.build-id csi-candidate/is-cis-ov5647.ko /dev/stdout |sha256sum
```

### 기존 ARM64 기계어 시험기용 링크

WSL Ubuntu · SHA256 `aec8d0c6db5e5cf71a626391fe1c4e7ee2fd6c0100e94220d4acbc2a6b777188`

```bash
set -eu
umask 077
cd /tmp/e850-isp-period-P3sqhbP3/drivers/media/platform/exynos/camera/sensor/module_framework/cis
echo '04ddde00e5d5f9c02ba58458fdf37a2bda544bf7cbb48f45f307f6b644287d6f  is-cis-ov5647.ko'|sha256sum -c -
ld="$HOME/soc-project/toolchains/clang-r450784e/bin/ld.lld"
tmp=$(mktemp -d /tmp/e850-drain-test-XXXXXXXX)
echo "$tmp"
"$ld" -m aarch64elf -static --no-relax --entry=__cfi_check --unresolved-symbols=ignore-all -Ttext=0x6000000 --defsym=memset=0x6800004 --defsym=is_sensor_read8=0x6800008 --defsym=is_sensor_write8=0x680000c --defsym=usleep_range=0x6800010 --defsym=printk=0x6800014 --defsym=__stack_chk_fail=0x6800018 -o "$tmp/eof.elf" is-cis-ov5647.ko
sha256sum "$tmp/eof.elf"
for k in is_device_sensor is_device_csi is_cis v4l2_subdev;do echo "$k";pahole -C "$k" is-cis-ov5647.ko 2>/dev/null |grep -E '(\\*|[[:space:]])(ischain|sensor_id|state|vblank_count|fcount|vvalid|subdev_csi|dev_priv|host_priv|cis_data|client);'|head -11;done
```

### ARM64 스트림과 시간·버스·정지 오류 24가지

WSL Ubuntu · SHA256 `690147d53306d2593e90934562df8d124d17b7562916f188b6e6ed3158fc7b5d`

```bash
python3 -IB - <<'PY'
import hashlib,struct
from pathlib import Path as P
import ctypes,os,sys
from elftools.elf.elffile import ELFFile
ul=P('/tmp/e850-arm64-qpjVZUTq/root/usr/lib')
so=ul/'x86_64-linux-gnu/libunicorn.so.2'
assert hashlib.sha256(so.read_bytes()).hexdigest()=='ac5c3a09e0f47ccffaf5b7bccd681b1d73e9a8e0453dee122e119174dacc1309'
u_lib=ctypes.CDLL(str(so))
sys.path.insert(0,str(ul/'python3/dist-packages'))
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_PROT_READ,UC_PROT_WRITE,UC_PROT_EXEC,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE,UC_HOOK_MEM_INVALID,UC_HOOK_CODE,UC_HOOK_BLOCK,UcError
from unicorn.arm64_const import UC_ARM64_REG_PC as PC,UC_ARM64_REG_SP as SP,UC_ARM64_REG_X0 as X0,UC_ARM64_REG_X18 as X18,UC_ARM64_REG_X30 as LR
from unicorn.arm64_const import UC_ARM64_REG_SP_EL0 as TASK
m=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
def load_elf(elf,start_base,digest):
 assert hashlib.sha256(elf.read_bytes()).hexdigest()==digest
 with elf.open('rb') as f:
  ef=ELFFile(f)
  sym={s.name:s['st_value'] for s in ef.get_section_by_name('.symtab').iter_symbols() if s.name and s['st_value']}
  for seg in ef.iter_segments():
   if seg['p_type']!='PT_LOAD' or seg['p_vaddr']<start_base:continue
   a=seg['p_vaddr'];start=a&~4095;end=(a+seg['p_memsz']+4095)&~4095;flags=seg['p_flags']
   assert flags in (4,5,6) and start_base<=start<end<start_base+0x800000
   m.mem_map(start,end-start,UC_PROT_READ|(UC_PROT_WRITE if flags&2 else 0)|(UC_PROT_EXEC if flags&1 else 0))
   m.mem_write(a,seg.data())
 return sym
syc=load_elf(P('/tmp/e850-drain-test-97eNAFFn/eof.elf'),0x6000000,'7caa2a045b2f00c33afc8e4877bd908456a0fd3839617eeaf5794303947c6ce9')
V=0x7000000;S=V+0x200000;OUT=0x6800c00
m.mem_map(0x6800000,4096,UC_PROT_READ|UC_PROT_EXEC)
m.mem_map(V,S-V,UC_PROT_READ|UC_PROT_WRITE)
m.reg_write(TASK,V+0x180000)
sd,cis,data,sensor,csi_sd,csi,client=[V+0x10000*i for i in range(1,8)]
def put(a,n,fmt='Q'):m.mem_write(a,struct.pack('<'+fmt,n))
def u32(a):return struct.unpack('<I',m.mem_read(a,4))[0]
def mark(n,e,valid):
 put(csi+552,n,'I');put(csi+10324,e,'I');put(csi+10328,valid,'I')
def hook(m,a,n,user):
 x,y,z=[m.reg_read(X0+i) for i in range(3)]
 rc=0
 if a in (0x6800008,0x680000c):
  assert x==client
  reg=y&65535
  if a==0x6800008:
   if (kind=='bus' and reg==0x3021) or (kind=='vts_read' and reg==0x380f):rc=-5
   else:put(z,regs.get(reg,0),'B')
  else:
   val=z&255
   trace.append((reg,val))
   if (kind=='write_error' and reg==0x3021) or (kind=='vts_high' and reg==0x380e) or (kind=='vts_low' and reg==0x380f):rc=-5
   elif kind=='vts_stuck' and reg==0x380f:pass
   elif kind=='stuck_reg' and reg==0x3021:pass
   elif kind=='stuck_stream' and reg==0x100 and val==0:pass
   else:regs[reg]=val
 elif a==0x6800010:
  sleeps.append(x)
  assert x in (8334,33336) and x<=y<=x+1000
  if kind=='late' and len(sleeps)==2:mark(4,3,1)
  elif kind=='active_forever':mark(3,2,1)
  elif kind=='zero':mark(0,0,0)
  elif kind=='mismatch':mark(3,2,0)
  else:mark(4,4,0)
  trace.append(('wait',x))
 elif a==0x6800014:pass
 else:raise AssertionError(hex(a))
 m.reg_write(X0,rc&0xffffffff)
 m.reg_write(PC,m.reg_read(LR))
m.hook_add(UC_HOOK_CODE,hook,begin=0x6800000,end=0x6800018)
def call(name):
 m.reg_write(SP,S-4096);m.reg_write(X18,S-0x50000)
 m.reg_write(LR,OUT);m.reg_write(X0,sd)
 m.emu_start(syc['sensor_ov5647_cis_stream_'+name],OUT,timeout=200000,count=20000)
 assert m.reg_read(PC)==OUT,hex(m.reg_read(PC))
 return ctypes.c_int(m.reg_read(X0)).value
put(sd+232,cis);put(sd+240,sensor);put(cis+24,client);put(cis+32,data)
put(data+100,640,'I');put(data+104,480,'I')
for kind in ('ok','late','raw','standalone','wrong_chip','bus','write_error','stuck_reg','active_forever','zero','mismatch','stuck_stream','no_csi','vblank','preserve','reserved','wrong_hts','changed_rate','vts_high','vts_low','vts_stuck','vts_read','wrong_vts','bad_period'):
 regs={0x380c:7,0x380d:59 if kind=='wrong_hts' else 60,0x380e:1,0x380f:248,0x300a:0x56,0x300b:0 if kind=='wrong_chip' else 0x47,0x100:0,0x3021:{'vblank':3,'preserve':0x37,'reserved':255}.get(kind,0x23)}
 put(data,501 if kind=='wrong_vts' else 504,'I');put(data+8,1852,'I');put(data+24,55000000 if kind=='changed_rate' else 58333000,'I')
 put(data+188,0,'I');put(data+28,16001,'I');put(sensor+8,219,'I')
 put(sensor+1944,0 if kind=='raw' else V)
 put(sensor+5720,256 if kind=='standalone' else 0)
 put(sensor+5800,0 if kind=='no_csi' else csi_sd);put(csi_sd+232,csi)
 mark(3,2,1)
 trace=[];sleeps=[]
 rc=call('on')
 if kind in ('wrong_chip','bus','write_error','stuck_reg','reserved','no_csi','wrong_hts','changed_rate','vts_high','vts_low','vts_stuck','vts_read','wrong_vts'):
  assert rc<0 and not u32(data+188) and not any(r in [0x4800,0x100] for r,v in trace),(kind,rc,trace)
  print(kind,rc);continue
 assert not rc and u32(data+188)==1 and trace[-1]==(0x100,1),(rc,trace)
 if kind not in ('raw','standalone'):
  assert (regs[0x380e],regs[0x380f])==(4,26) and trace.index((0x380f,26))<trace.index((0x4800,4)),trace
  assert [u32(data+n) for n in (0,4,8,24,28,36,40,252)]==[1050,33,1852,58333000,33336,4,1046,30]
  assert regs[0x3021]==(0x17 if kind=='preserve' else 3)
 else:
  assert regs[0x3021]==0x23 and not any(r in (0x380e,0x380f) for r,v in trace)
  assert u32(data)==504 and u32(data+28)==16001
 if kind=='bad_period':put(data+28,16001,'I')
 trace=[]
 rc=call('off')
 if kind in ('raw','standalone'):
  assert trace==[(0x4800,0x25),(0x4202,15),(0x300d,1),(0x100,0)]
 else:
  assert trace[0]==(0x100,0) and trace[-3:]==[(0x4800,0x25),(0x4202,15),(0x300d,1)]
  if kind in ('active_forever','zero','mismatch'):
   assert rc==-110 and len(sleeps)==12
  elif kind=='stuck_stream':assert rc==-5
  elif kind=='bad_period':assert rc==-34 and not sleeps
  else:assert rc==0 and len(sleeps)==(4 if kind=='late' else 2)
 assert (rc==0)==(u32(data+188)==0)
 print(kind,rc,len(sleeps))
PY
```

### 기존 한 슬롯 모의 장치의 30 fps 제어값 검사 빌드

WSL Ubuntu · SHA256 `06b73eb1e30a76f2a781bc2d45e6d69fcaadecaacdeee0db1233585387e4dc9c`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,tempfile,subprocess as sp,hashlib
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-stream-'))
print('OUT',d,flush=True)
h=P('/tmp/e850-ov-abi-cBTys0Tg')
src=P('tools/desktop')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(src/'e850-isp-session.c')=='a91f1e31a0732c9e9c7ec926f85ba6fc31e6554ef88b694b93164b017f469e67'
assert digest(src/'e850-isp-frame.c')=='52058aa0f9c6ee49d104c122ddcee2b3bc715906522e54df466c1f81768b725a'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='34607363ac872d07865503e3502d3698fe24f8d098d30198d00b0fbb43f0b453'
base=P('/tmp/e850-isp-stream-3o1irhf_/mock.c')
assert digest(base)=='f1cdbee8e87e5c5c8633370cf4630b22b119742ee58a8451ebb6eed7203347f5'
s=base.read_text()
assert s.count('frameDuration==16666666')==1
s=s.replace('frameDuration==16666666','frameDuration==33333333 && s->shot.ctl.aa.aeTargetFpsRange[0]==30 && s->shot.ctl.aa.aeTargetFpsRange[1]==30')
(d/'mock.c').write_text(s)
print('source',digest(d/'mock.c'))
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 out=d/(arch+'-mock.so')
 sp.run(flags+['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl,--wrap=poll',d/'mock.c',src/'e850-isp-session.c','-o',out],check=True)
 print(out.name,out.stat().st_size,digest(out))
PY
```

### 네 슬롯의 실제 샷 메타데이터 검증 빌드

WSL Ubuntu · SHA256 `52e8da7789f6f8a75a30ebab8392dc337a96225743cf454ac6873d504044b01a`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,tempfile,subprocess as sp,hashlib
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-stream-'))
print('OUT',d,flush=True)
h=P('/tmp/e850-ov-abi-cBTys0Tg')
src=P('tools/desktop')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(src/'e850-isp-session.c')=='a91f1e31a0732c9e9c7ec926f85ba6fc31e6554ef88b694b93164b017f469e67'
assert digest(src/'e850-isp-frame.c')=='52058aa0f9c6ee49d104c122ddcee2b3bc715906522e54df466c1f81768b725a'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='34607363ac872d07865503e3502d3698fe24f8d098d30198d00b0fbb43f0b453'
base=P('/tmp/e850-isp-stream-oe6imey_/mock.c')
assert digest(base)=='fe1bcdeead9b6a7baf9d00cdd6d20c2414150246377c3a6ba04a9f0ab005020f'
s=base.read_text()
assert s.count('frameDuration==16666666')==1
s=s.replace('frameDuration==16666666','frameDuration==33333333 && s->shot.ctl.aa.aeTargetFpsRange[0]==30 && s->shot.ctl.aa.aeTargetFpsRange[1]==30')
anchor='assert(!e850_validate_31s(planes24[base+1],E850_META,submitted+1));'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
    Shot *shot=planes24[base+1];
    assert(shot->shot.ctl.sensor.frameDuration==33333333);
    assert(shot->shot.ctl.aa.aeTargetFpsRange[0]==30 && shot->shot.ctl.aa.aeTargetFpsRange[1]==30);''')
(d/'mock.c').write_text(s)
print('source',digest(d/'mock.c'))
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 out=d/(arch+'-mock.so')
 sp.run(flags+['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl,--wrap=poll',d/'mock.c',src/'e850-isp-session.c','-o',out],check=True)
 print(out.name,out.stat().st_size,digest(out))
PY
```

### 동일 소스의 호스트 및 ARM64 실사용 라이브러리

WSL Ubuntu · SHA256 `d31d60ca64b991f121cfc854616ba23fe8d3dbcbc560457b03fcd21586afa53a`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,tempfile,subprocess as sp,hashlib
os.umask(0o077)
d=P('/tmp/e850-isp-stream-r3xoaodf')
print('OUT',d,flush=True)
h=P('/tmp/e850-ov-abi-cBTys0Tg')
src=P('tools/desktop')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(src/'e850-isp-session.c')=='a91f1e31a0732c9e9c7ec926f85ba6fc31e6554ef88b694b93164b017f469e67'
assert digest(src/'e850-isp-frame.c')=='52058aa0f9c6ee49d104c122ddcee2b3bc715906522e54df466c1f81768b725a'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='34607363ac872d07865503e3502d3698fe24f8d098d30198d00b0fbb43f0b453'
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 out=d/(arch+'-real.so')
 assert not out.exists()
 sp.run(flags+[src/'e850-isp-frame.c',src/'e850-isp-session.c','-o',out],check=True)
 print(out.name,out.stat().st_size,digest(out))
PY
```

### 실제 자식 프로세스와 모의 소켓의 종료 및 오류

WSL Ubuntu · SHA256 `d8572b5496954f7f496d5e06eb8de9cd66647fa58a51aa71c3bcabb02001adb1`

```bash
set -eu
ulimit -c 0
python3 -IB - <<'PY'
from pathlib import Path as P
import ctypes as c,os,importlib.util,hashlib,time,struct,tempfile,stat,functools
from contextlib import ExitStack
from unittest.mock import patch
p=P('tools/desktop')
d=P('/tmp/e850-isp-preview-1y2j7lso')
os.umask(0o077)
def module(name):
 s=importlib.util.spec_from_file_location(name,p/(name+'.py'))
 x=importlib.util.module_from_spec(s);s.loader.exec_module(x)
 return x
m=module('e850_ov5647_color');cam=module('e850-camera')
src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
def verify(f,h):assert hashlib.sha256(f.read_bytes()).hexdigest()==h
verify(d/'host-mock.so','fad661963cc5b44d14f624b82bba6cbed0031ecc2e98ceb3ddb7343475879eef')
verify(d/'host-nv12.so','e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae')
root=P(tempfile.mkdtemp(dir=d))
(root/'e850-nv12.so').symlink_to(d/'host-nv12.so')
render=module('e850-preview').convert_frame(root,False)

import subprocess,sys,json,types
assert hashlib.sha256((d/'mock.c').read_bytes()).hexdigest()=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
q0=P('/tmp/e850-isp-stream-arhapqpu/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='7ab593618fde6b7bcc5cac71bcf98be12518ca790087c12a35c56e2833026217'
lib=c.CDLL(str(q0))
lib.bind_plane.argtypes=[c.c_int,c.c_void_p]
lib.bind_plane.restype=lib.reset_mock.restype=None
cam.CAMERA_LOCK=root/'lock';cam.thermal=lambda:44300
read=P.read_text;lstat=P.lstat;fstat=os.fstat;open0=os.open;allocate=m._allocate_plane
assert [n for n,_ in m._NODES]==[lib.order(i) for i in range(7)]
prod=module('e850-isp')
m=prod.co;cam=prod.cam;allocate=m._allocate_plane;cam.CAMERA_LOCK=root/'lock'
qbind=m._bind_preview
cam.PRINTK=root/'printk'
cam.PRINTK.write_text('8 4 1 7')
def fakeval(q):
 if q==cam.PRINTK:return q.read_text()
 if str(q).endswith('ignore_loglevel'):return 'N'
 return '650000'
cam.value=fakeval
from contextlib import contextmanager
@contextmanager
def console():
 cam.PRINTK.write_text('5 4 1 7')
 try:yield
 finally:cam.PRINTK.write_text('8 4 1 7')
cam.console=console
param=root/'param';param.write_text('/lib/firmware'+chr(10))
prod.PARAM=param;prod.FW=root/'fw';prod.read=fakeval
def setpath(v):
 assert str(v) in ['/lib/firmware',str(root/'fw')]
 param.write_text(str(v)+chr(10))
prod.set_path=setpath
prod.inputs=lambda:kind!='gate'
prod.place=lambda:None
prod.check_file=lambda *a:None
prod.csi_state=lambda *a:None
for kind in ['normal','close','gap','heat','gate','bad_m0p_index','other_image','bad_31p','fmtbad']:
 m._bind_preview=qbind
 q=root/kind;q.mkdir()
 color=m.reference_color(src,3000 if kind=='warm' else 6500 if kind=='cool' else 4700)

 if kind=='color':color.gains[0]=0.9

 devs={'video'+str(x):x for x,k in m._NODES}|{'system-uncached':99}
 names={'video'+str(x):'exynos-is-'+k for x,k in m._NODES}
 st=lambda r:type('Stat',(),{'st_mode':stat.S_IFCHR,'st_rdev':r})
 def readtext(obj,*a,**kw):
  node=obj.parent.name
  if obj.name=='name' and node in names:
   return 'other' if kind=='name' and node=='video160' else names[node]
  if obj.name=='dev' and node in devs:
   n=devs[node]
   if kind=='identity' and n==130:n=9
   if kind=='alias' and n==160:n=102
   return '0:'+str(n)
  if str(obj).startswith('/proc/self/fdinfo/'):
   fd=int(obj.name);n=fstat(fd).st_size
   return f'size:\t{n}\nexp_name:\t'+('system' if kind=='export' else 'system-uncached')
  return read(obj,*a,**kw)
 def lst(obj,*a,**kw):
  if obj.name not in devs:return lstat(obj,*a,**kw)
  n=devs[obj.name]
  if kind=='symlink' and n==170:return type('L',(),{'st_mode':stat.S_IFLNK})
  return st(102 if kind=='alias' and n==160 else n)
 opened=[];closed=[];planes=[];idles=[]
 def fakeopen(path,flags,*a,**kw):
  if str(path).startswith('/dev/'):
   n=devs[path.name];assert flags&os.O_NOFOLLOW and flags&os.O_CLOEXEC and flags&os.O_RDWR
   if n==99 and kind=='heap':raise PermissionError('heap')
   if n!=99:
    assert flags&os.O_NONBLOCK
    if kind=='partial' and n==130:raise OSError('partial open')
   opened.append(n)
   if kind=='heat' and n==102:cam.thermal=lambda:76000;mon.next_check=0
   if kind=='gap' and n==160:os.write(wr,b'3,4,100,-;test\n')
   return n
  return open0(path,flags,*a,**kw)
 close0=os.close
 def fakeclose(fd):
  if fd in opened:closed.append(fd);return
  if fd in planes:
   assert closed==list(reversed(opened[1:]))
   planes.remove(fd)
  close0(fd)
 def fakealloc(heap,op,data):
  n,zero,flags,extra=struct.unpack('<QIIQ',data)
  assert heap==99 and op==0xc0184800 and not zero and not extra and flags==os.O_CLOEXEC|os.O_RDWR
  if kind=='duplicate' and len(planes)==3:fd=os.dup(planes[1])
  else:
   fd=os.memfd_create('mock',os.MFD_CLOEXEC)
   os.ftruncate(fd,n-4096 if kind=='len' else n)
  planes.append(fd)
  return struct.pack('<QIIQ',n,fd,0 if kind=='flags' else flags,0)
 def record(*a):
  pair=allocate(*a);lib.bind_plane(*pair);return pair
 def idle():
  assert closed==opened[::-1]
  idles.append(1)
  if len(idles)==2 and kind=='idle':raise RuntimeError('late busy')
  if len(idles)==2 and kind=='last':os.write(wr,b'3,2,100,-;CSIS CRC error\n')
 cam.idle=idle;cam.thermal=lambda:44300
 lib.reset_mock({**{"bad_ss1":130,"bad_31p":131,"p31_leader":132,"m0p_leader":133,"bad_m0p_index":134,"bad_i0s":135,"other_image":136,"i0s_error":137,"dmareuse":140},'interruption':120,'hup':121,'badfd':122,'bad_m0p':123,'wrong_event':124,'qerr31':125,'qerrisp':126,'empty':127,'contradict':128,'qfail':129,**{"duplicate_frame":103,"stale_meta":104,"reuse":105,"aux_start":106,"aux_end":107,"output_start":25,"output_end":32,"stop":26,"stopqueue":27,"q_m0p":111,"q_p31":112,"q_ss1":113,"q_i0s":114},'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)

 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  class Simulated(prod.Monitor):
   def event(self,msg):self.inspect(('4,%d,100,-;%s\n'%(self.last+1,msg)).encode(),False)
   def returned(self,n,f):
    if n==2:self.event(self.BOTH)
    self.event('[@][0][M0P][F%d] DONE(%d)'%(f,(n-1)%4))
    super().returned(n,f)
   def finish_scaler(self,v):
    while self.done < v['request']:self.event('[@][0][M0P][F%d] DONE(%d)'%(self.frame+3,self.done%4))
    self.event('[@][HW:MCS0]fs(%d), cl(%d), fe(%d), dma(%d)'%(self.frame,self.frame-1,self.frame,self.frame))
    return super().finish_scaler(v)
  cam.NOTES=Simulated.MODULES.copy()
  cam.compatible=lambda:True
  mon=Simulated(rd);mon.last=9226
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  import socket,signal,select
  stack.enter_context(patch.object(c,'CDLL',return_value=lib))
  srv,remote=socket.socketpair()
  with srv,remote:
   pid=os.fork()
   if not pid:
    srv.close()
    remote.settimeout(9)
    try:
     target={'normal':4,'close':1}.get(kind,0)
     for i in range(target):
      rest=460800
      while rest:
       b=remote.recv(rest);assert b;rest-=len(b)
     if not target:
      assert select.select([remote],[],[],5)[0]
     remote.close()
    except Exception:os._exit(9)
    os._exit(0)
   remote.close()
   try:prod.run_child(srv,mon,{})
   except RuntimeError as e:
    assert kind not in ('normal','close') and 'ISP child failed' in str(e)
   else:assert kind in ('normal','close') and mon.last>9229
  _,rc=os.waitpid(pid,0)
  assert not rc
 assert sorted(os.listdir('/proc/self/fd'))==before
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7',kind
 print('PRODUCER_CASE',kind,flush=True)
print('FORKED_PRODUCER_OK')
PY
```

### 네 슬롯 ABI와 소유권 회귀

WSL Ubuntu · SHA256 `a54072a410ab006318e07d729f5d53b22739c98823e1288e64d041c1e2919415`

```bash
set -eu
ulimit -c 0
python3 -IB - <<'PY'
from pathlib import Path as P
import ctypes as c,os,importlib.util,hashlib,time,struct,tempfile,stat,functools
from contextlib import ExitStack
from unittest.mock import patch
p=P('tools/desktop')
d=P('/tmp/e850-isp-preview-1y2j7lso')
os.umask(0o077)
def module(name):
 s=importlib.util.spec_from_file_location(name,p/(name+'.py'))
 x=importlib.util.module_from_spec(s);s.loader.exec_module(x)
 return x
m=module('e850_ov5647_color');cam=module('e850-camera')
src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
def verify(f,h):assert hashlib.sha256(f.read_bytes()).hexdigest()==h
verify(d/'host-mock.so','fad661963cc5b44d14f624b82bba6cbed0031ecc2e98ceb3ddb7343475879eef')
verify(d/'host-nv12.so','e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae')
root=P(tempfile.mkdtemp(dir=d))
(root/'e850-nv12.so').symlink_to(d/'host-nv12.so')
render=module('e850-preview').convert_frame(root,False)

import subprocess,sys,json,types
assert hashlib.sha256((d/'mock.c').read_bytes()).hexdigest()=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
q0=P('/tmp/e850-isp-stream-arhapqpu/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='7ab593618fde6b7bcc5cac71bcf98be12518ca790087c12a35c56e2833026217'
lib=c.CDLL(str(q0))
lib.bind_plane.argtypes=[c.c_int,c.c_void_p]
lib.bind_plane.restype=lib.reset_mock.restype=None
cam.CAMERA_LOCK=root/'lock';cam.thermal=lambda:44300
read=P.read_text;lstat=P.lstat;fstat=os.fstat;open0=os.open;allocate=m._allocate_plane
assert [n for n,_ in m._NODES]==[lib.order(i) for i in range(7)]

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=5911,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=5911,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,96):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  b=pixels(panel)\\n  assert panel.image.proof==b\\n  samples[n]=b\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'queue'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
qbind=m._bind_preview
cam.PRINTK=root/'printk'
cam.PRINTK.write_text('8 4 1 7')
def fakeval(q):
 if q==cam.PRINTK:return q.read_text()
 if str(q).endswith('ignore_loglevel'):return 'N'
 return '650000'
cam.value=fakeval
from contextlib import contextmanager
@contextmanager
def console():
 cam.PRINTK.write_text('5 4 1 7')
 try:yield
 finally:cam.PRINTK.write_text('8 4 1 7')
cam.console=console
param=root/'param';param.write_text('/lib/firmware'+chr(10))
origin=m.guarded_observation
def acquire(*a,**kw):
 assert kw['source']=='camera'
 return origin(*a,source='synthetic')
m.guarded_observation=acquire
def setpath(v):
 assert v in ['/lib/firmware',str(root/'fw')]
 param.write_text(v+chr(10))
g.update(csi_state=lambda active:None,tail=lambda *a:None,healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for n in (0,1,2,3,5):
 with patch.object(lib,'e850_preview_depth',return_value=n):
  try:
   with m._bind_preview(lib,lambda:None,1,m.reference_color(src,4700),(m._Pair*12)()):raise AssertionError
  except ValueError as e:assert 'ABI' in str(e)
print('ABI_OK',5)
for index,kind in enumerate(["normal","close","heat","gap","qerrisp","gate","q_m0p","q_p31","q_ss1","q_i0s","duplicate_frame","stale_meta","stop","stopqueue","duplicate","bad_ss1","bad_31p","p31_leader","m0p_leader","bad_m0p_index","bad_i0s","other_image","i0s_error","dmareuse"]):
 m._bind_preview=qbind
 q=root/kind;q.mkdir()
 color=m.reference_color(src,3000 if kind=='warm' else 6500 if kind=='cool' else 4700)

 if kind=='color':color.gains[0]=0.9

 devs={'video'+str(x):x for x,k in m._NODES}|{'system-uncached':99}
 names={'video'+str(x):'exynos-is-'+k for x,k in m._NODES}
 st=lambda r:type('Stat',(),{'st_mode':stat.S_IFCHR,'st_rdev':r})
 def readtext(obj,*a,**kw):
  node=obj.parent.name
  if obj.name=='name' and node in names:
   return 'other' if kind=='name' and node=='video160' else names[node]
  if obj.name=='dev' and node in devs:
   n=devs[node]
   if kind=='identity' and n==130:n=9
   if kind=='alias' and n==160:n=102
   return '0:'+str(n)
  if str(obj).startswith('/proc/self/fdinfo/'):
   fd=int(obj.name);n=fstat(fd).st_size
   return f'size:\t{n}\nexp_name:\t'+('system' if kind=='export' else 'system-uncached')
  return read(obj,*a,**kw)
 def lst(obj,*a,**kw):
  if obj.name not in devs:return lstat(obj,*a,**kw)
  n=devs[obj.name]
  if kind=='symlink' and n==170:return type('L',(),{'st_mode':stat.S_IFLNK})
  return st(102 if kind=='alias' and n==160 else n)
 opened=[];closed=[];planes=[];idles=[]
 def fakeopen(path,flags,*a,**kw):
  if str(path).startswith('/dev/'):
   n=devs[path.name];assert flags&os.O_NOFOLLOW and flags&os.O_CLOEXEC and flags&os.O_RDWR
   if n==99 and kind=='heap':raise PermissionError('heap')
   if n!=99:
    assert flags&os.O_NONBLOCK
    if kind=='partial' and n==130:raise OSError('partial open')
   opened.append(n)
   if kind=='heat' and n==102:cam.thermal=lambda:76000;mon.next_check=0
   if kind=='gap' and n==160:os.write(wr,b'3,4,100,-;test\n')
   return n
  return open0(path,flags,*a,**kw)
 close0=os.close
 def fakeclose(fd):
  if fd in opened:closed.append(fd);return
  if fd in planes:
   assert closed==list(reversed(opened[1:]))
   planes.remove(fd)
  close0(fd)
 def fakealloc(heap,op,data):
  n,zero,flags,extra=struct.unpack('<QIIQ',data)
  assert heap==99 and op==0xc0184800 and not zero and not extra and flags==os.O_CLOEXEC|os.O_RDWR
  if kind=='duplicate' and len(planes)==3:fd=os.dup(planes[1])
  else:
   fd=os.memfd_create('mock',os.MFD_CLOEXEC)
   os.ftruncate(fd,n-4096 if kind=='len' else n)
  planes.append(fd)
  return struct.pack('<QIIQ',n,fd,0 if kind=='flags' else flags,0)
 def record(*a):
  pair=allocate(*a);lib.bind_plane(*pair);return pair
 def idle():
  assert closed==opened[::-1]
  idles.append(1)
  if len(idles)==2 and kind=='idle':raise RuntimeError('late busy')
  if len(idles)==2 and kind=='last':os.write(wr,b'3,2,100,-;CSIS CRC error\n')
 cam.idle=idle;cam.thermal=lambda:44300
 lib.reset_mock({**{"bad_ss1":130,"bad_31p":131,"p31_leader":132,"m0p_leader":133,"bad_m0p_index":134,"bad_i0s":135,"other_image":136,"i0s_error":137,"dmareuse":140},'interruption':120,'hup':121,'badfd':122,'bad_m0p':123,'wrong_event':124,'qerr31':125,'qerrisp':126,'empty':127,'contradict':128,'qfail':129,**{"duplicate_frame":103,"stale_meta":104,"reuse":105,"aux_start":106,"aux_end":107,"output_start":25,"output_end":32,"stop":26,"stopqueue":27,"q_m0p":111,"q_p31":112,"q_ss1":113,"q_i0s":114},'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)

 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=5911
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   import socket,threading
   wire=module('e850_isp_stream')
   received=[]
   def reader():
    data=bytearray()
    while part:=client.recv(8192):
     data.extend(part)
     if len(data)>=wire.SIZE:
      received.append((data[0],len(data[:wire.SIZE])))
      del data[:wire.SIZE]
    assert not data
   srv,client=socket.socketpair()
   with srv,client:
    thread=threading.Thread(target=reader)
    thread.start()
    try:
     with wire.Output(srv) as sink:
      if kind=='close':sink.offer=lambda nv:False
      g['attempt']((cam,{},m,lib,color,render),q,sink)
    finally:
     srv.shutdown(socket.SHUT_WR)
     thread.join(2)
     assert not thread.is_alive()
   assert len(received)==sink.sent and 0<sink.sent<=93 and received[-1]==(95,wire.SIZE)
   assert sorted(set(received))==received and received[0][0]>=3
   print('SENT',sink.sent)
  except (OSError,RuntimeError,ValueError) as e:
   if kind=='close':assert lib.frames()==7 and lib.checked() and lib.state()==1
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(96)]
   assert lib.waited()>=384 and lib.deferred()==192 and lib.checked()==1 and lib.frames()==96 and lib.state()==1
   for r in [4,96]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(96-1)
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],kind
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7'
 if kind=='normal':assert lib.format_ready()==107
 if kind in ('fmtbad','fmtfail'):
  r=json.loads((q/'session.json').read_text())
  assert r['node']==0 and r['op']&255==5 and r['started']==r['allocated']==0 and lib.commands()==5
  assert lib.format_ready()==(101 if kind=='fmtbad' else 1)
 if kind=='gate':assert not opened
 if kind in ["duplicate_frame","stale_meta","reuse","aux_start","aux_end","output_start","output_end","stop","stopqueue","q_m0p","q_p31","q_ss1","q_i0s"] and kind not in ('stopqueue','stop','aux_end','output_end'):
  assert lib.frames()<=3,kind
 if kind in ["bad_ss1","bad_31p","p31_leader","m0p_leader","bad_m0p_index","bad_i0s","other_image","i0s_error","dmareuse"]:assert lib.frames()<=2 and lib.state()==1
 if kind=='frame':assert json.loads((q/'session.json').read_text())['ended']==1
print('PAIR_OK',index+1,root)
PY
```

### 초기 시작 파일·모듈 조립

WSL Ubuntu · SHA256 `87d91daaffc02956faaa936edd7a5208994ad08952797d872b0c631454370741`

```bash
set -eu
umask 077
E="$HOME/.local/share/e850-evidence"
python3 -I -B tools/boot-stabilization/e850-isp-boot-package.py \
  "$E/e850-early-ov-edrqir5b/trial-initramfs.cpio.gz" "$E/e850-vga-txg9pzwh" \
  "$E/e850-inactive-isp-pair-rpkjujfz/fimc-is.ko" \
  "/tmp/e850-isp-period-P3sqhbP3/csi-candidate/is-cis-ov5647.ko" "$E"
```

### 선택·보존·바인드 실패와 원복 검사

WSL Ubuntu · SHA256 `e088b8443eafabcf236264a572054d0f6c59706a47bc28f7441aa90cdf7fe57c`

```bash
set -eu
umask 077
python3 -I -B - <<'PY'
from pathlib import Path as P
import runpy, tempfile, hashlib, gzip, os, subprocess as sp, json, stat, zlib
m=runpy.run_path('tools/boot-stabilization/e850-isp-boot-package.py')
p=P('/home/hyunginkim/.local/share/e850-evidence/e850-isp-package-a7tbgkbh')
manifest=json.loads(m['read_file'](p/'manifest.json','a1e86ee1a9f88d2cbc21e77927fa1288892ac9a4255a7ff50e69ca8aeb55d927'))
saved=manifest['source']
target=manifest['target']
E=P.home()/'.local/share/e850-evidence'
orig=E/'e850-vga-txg9pzwh'
payload={k:m['read_file'](p/k,h) for k,(n,h) in manifest['payload'].items()}
assert all(len(b)==manifest['payload'][k][0] for k,b in payload.items())
packed=payload.pop('trial-initramfs.cpio.gz')
assert '%08x'%zlib.crc32(packed)==manifest['boot_crc32']
files={n:b for n,_,_,b in m['cpio']['parse'](gzip.decompress(packed))}
assert files['e850-r3-core/core.sh']==P('initramfs/ov5647/e850-r3-core/core.sh').read_bytes()
helper=files['bin/stage1-storage'].decode()
selected='isp_match()'+helper.split('isp_match()',1)[1].split('log "Handing PID1',1)[0]
assert 'switch_root' not in selected and selected.count('mount -o bind')==4
prior=(orig/'startup-plan.json').read_bytes()
new=json.loads(payload['startup-plan.json'])
for name,(k,h) in m['MODULES'].items():
 a,=[x for x in new['modules'] if x['name']==name]
 b,=[x for x in json.loads(prior)['modules'] if x['name']==name]
 assert a['sha256']==h and {x for x in a if a[x]!=b[x]}=={'bytes','sha256'}
 a.update(b)
assert m['encode'](new)==prior
with tempfile.TemporaryDirectory() as d:
 root=P(d)
 bb=root/'busybox';bb.write_bytes(files['bin/busybox']);bb.chmod(0o700)
 sp.run(['qemu-aarch64-static',bb,'sh','-n'],input=helper.encode(),check=True)
 def emit(name,b):
  path=root/name.lstrip('/')
  path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
  path.write_bytes(b)
 emit('/etc/systemd/system/e850-platform.service',(E/'e850-isp-current-73jfogef/unit.txt').read_bytes().split(b'\n',1)[1])
 emit('/opt/e850-hdmi-init/startup.py',P('/tmp/e850-temp-dnr86irx/h2').read_bytes())
 auth=b'E850-APPROVED-COLD-TRIAL\n'
 emit('/opt/e850-platform/authorized',auth)
 for f in (saved,target):
  dest=f+'/platform/'
  emit(dest+'authorized',auth)
  emit(dest+'snapshot.ko',P('/tmp/e850-tmu-cuE5LLae/snapshot.ko').read_bytes())
  emit(dest+'startup.py',P('/tmp/e850-temp-dnr86irx/p2').read_bytes())
  for name,v in payload.items():
   if f==saved:
    old=E/'e850-inactive-ov-front-akh5f5vz' if name=='fimc-is.ko' else orig
    v=(old/name).read_bytes()
   emit(f+'/'+name if name=='hdmi.py' else dest+name,v)
 assert selected.count('hold "')==2 and 'exit 1' not in selected
 assert 'while :; do' in helper.split('hold() {',1)[1].split('recover()',1)[0]
 stub=r'''
set -eu
NR="$1"
BB=bb
mode="$2"
log() { echo "$*"; }
hold() { echo "HOLD $*";exit 78; }
bb() {
 case "$1" in
 stat)
  [ -d "$4" ] && [ "$(stat -c %a "$4")" = 700 ] || return 1
  echo 0:0:700 ;;
 mount)
  [ "$2" = -o ] && [ "$3" = bind ] || exit 17
  echo "bind $4"
  case "$4" in
   */e850-isp-*/platform/e850-platform.service) [ "$mode" != bind1 ] ;;
   */e850-isp-*/hdmi.py) [ "$mode" != bind2 ] && [ "$mode" != rollback ] ;;
   */e850-ov-*/hdmi.py) [ "$mode" != savedrollback ] ;;
  esac ;;
 umount)
  echo "undo $2"
  [ "$mode" != rollback ] && [ "$mode" != savedrollback ] ;;
 cut|sha256sum|cmp|readlink)
  if [ "$mode" = arm ];then qemu-aarch64-static "$NR/busybox" "$@";else command "$@";fi ;;
 *) echo unexpected "$1" >&2;exit 41 ;;
 esac
}
'''
 def trial(mode,want,binds,undos,rc=0):
  r=sp.run(['sh','-s','--',root,mode],input=stub+selected,text=True,capture_output=True,timeout=24)
  assert r.returncode==rc and r.stdout.count('bind ')==binds and r.stdout.count('undo ')==undos and want in r.stdout,(mode,r)
  print(mode,'ok',r.stdout.splitlines()[-1])
 ok='ISP modules selected'
 fallback='trial unit selected 4796ad7d'
 trial('arm',ok,2,0)
 trial('bind1',fallback,3,0)
 trial('bind2',fallback,4,1)
 trial('rollback','HOLD ISP trial rollback failed',2,1,78)
 cand=root/target[1:]/'platform'
 for name in manifest['platform']:
  f=cand/name;data=f.read_bytes();f.write_bytes(data+b'!')
  trial(name,fallback,2,0)
  f.write_bytes(data)
 link=cand/'startup.py';link.unlink();link.symlink_to(root/saved[1:]/'platform/startup.py')
 trial('symlink',fallback,2,0)
 trial('savedrollback','HOLD OV trial rollback failed',2,1,78)
 try:m['read_file'](link,manifest['platform']['startup.py'][1])
 except RuntimeError:pass
 else:raise AssertionError('followed a symlink')
 p0=root/'opt/e850-hdmi-init/startup.py';p0.write_bytes(b'unknown')
 trial('baseline','saved unit retained',0,0)
 print('complete',len(files),len(packed))
PY
```

### 검증한 EMS를 포함해 저장 부팅 크기에 맞추기

WSL Ubuntu · SHA256 `4e64482e4efb68f6c107cc0908dac7eec2d0040ae603aa92bd37154a983e3eb1`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,hashlib,runpy,json,tempfile,gzip,subprocess as sp,zlib,shutil
os.umask(0o077)
from pathlib import Path as P
import gzip,hashlib,json,zlib
sha=lambda b:hashlib.sha256(b).hexdigest()
root=P.home()/'.local/share/e850-evidence'
old=root/'e850-early-pair-ct54k0_e'
orig=(old/'target.json').read_bytes()
assert sha(orig)=='63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9'
bootmap=json.loads(orig)
assert len(bootmap)==20 and all(sha((old/'candidate'/name).read_bytes())==h for name,h in bootmap.items())
name='trial-initramfs.cpio.gz'
oldsha='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
assert bootmap[name]==oldsha
image=P.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
meta=json.loads((old/'candidate'/'boot-identity.json').read_bytes())
for k in ('Image-r3','ov5647.dtb',name):
 b=(image if k=='Image-r3' else (old/'candidate'/k)).read_bytes()
 assert (len(b),sha(b),'%08x'%zlib.crc32(b))==(meta[k]['bytes'],meta[k]['sha256'],meta[k]['crc32'])
assert meta[name]['crc32']=='8a763079' and meta['ov5647.dtb']['crc32']=='a9438ca7' and meta['Image-r3']['crc32']=='7ab0f2cf'
print('BACKUP_OK',len(bootmap),flush=True)
candidate=root/'e850-isp-package-a7tbgkbh'/name
assert sha(candidate.read_bytes())=='13cfa551d20fa821ba2ea43b166791716173b81c4a983b399dee46538ee621ee'
codec=runpy.run_path('tools/debian-rootfs/e850-fix-storage-initramfs.py')
decode=codec['parse']
entries=decode(gzip.decompress(candidate.read_bytes()))
old_dir=old/'candidate'
path='e850-r3-core/modules/'
oldmod=(old_dir/'core/ems.ko').read_bytes()
oldtxt=(old_dir/'core/sha256.txt').read_bytes()
newmod=P('/tmp/e850-ems-panic-ikafnu_0/ems.ko').read_bytes()
assert len(newmod)==1058344 and sha(newmod)=='15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae'
assert len(oldmod)==1058280 and sha(oldmod)=='5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5'
assert oldtxt.count((sha(oldmod)+'  ems.ko').encode())==1
newtxt=oldtxt.replace(sha(oldmod).encode(),sha(newmod).encode())
table={e[0]:e[3] for e in entries}
assert table[path+'ems.ko']==oldmod and table[path+'sha256.txt']==oldtxt
updates={path+'ems.ko':newmod,path+'sha256.txt':newtxt}
records=[(n,r,h,updates.get(n,b)) for n,r,h,b in entries]
raw=codec['encode'](records)
dec=decode(raw)
assert len(entries)==len(records)==len(dec)==131
assert [e[0] for e,k in zip(entries,dec) if e!=k]==list(updates)
for e,k in zip(records,dec):
 assert e[:2]==k[:2] and e[3]==k[3] and e[2][:6]+e[2][7:]==k[2][:6]+k[2][7:]
for row in newtxt.decode().splitlines():
 h,n=row.split()
 assert sha(dict((e[0],e[3]) for e in dec)[path+n])==h
assert len(newtxt.splitlines())==5
sp.run(['sh','-n'],input=table['bin/stage1-storage'],check=True)
print('INPUT',len(raw),sha(raw),sha(newtxt),flush=True)
assert 'pigz 2.8' in sp.check_output(['pigz','-V'],text=True)
c=sp.run(['/usr/bin/pigz','-n','-11','-I','1','-p','2','-c'],input=raw,capture_output=True,check=True,timeout=300,env={'PATH':'/usr/bin:/bin'})
assert not c.stderr and 0<len(c.stdout)<=0x2a2f38
data=c.stdout.ljust(0x2a2f38,b'\0')
assert gzip.decompress(data)==raw==sp.check_output(['gzip','-dc'],input=data)
crc='%08x'%zlib.crc32(data)
changes={name:data,'core/ems.ko':newmod,'core/sha256.txt':newtxt}
for doc in ('boot-identity.json','trial-boot-plan.json'):
 b=(old_dir/doc).read_bytes()
 assert b.count(oldsha.encode())==b.count(b'8a763079')==1
 changes[doc]=b.replace(oldsha.encode(),sha(data).encode()).replace(b'8a763079',crc.encode())
 j=json.loads(changes[doc])
 row=j[name] if name in j else j['load'][-1]
 assert (row['bytes'],row['sha256'],row['crc32'])==(len(data),sha(data),crc)
after={**bootmap,**{k:sha(v) for k,v in changes.items()}}
assert sum(bootmap[k]!=v for k,v in after.items())==5
out=P(tempfile.mkdtemp(prefix='e850-isp-vblank-',dir=root))
shutil.copytree(old_dir,out/'candidate')
for n,b in changes.items():
 p=out/'candidate'/n
 assert p.lstat().st_nlink==1 and p.resolve()==p
 p.write_bytes(b)
assert all(sha((out/'candidate'/n).read_bytes())==h for n,h in after.items())
assert all(sha((old_dir/n).read_bytes())==h for n,h in bootmap.items())
manifest=json.dumps(after,sort_keys=True,separators=(',',':')).encode()
with (out/'target.json').open('xb') as f:
 assert f.write(manifest)==len(manifest)
 f.flush();os.fsync(f.fileno())
print('FIT',out.name,len(c.stdout),len(data),sha(data),crc,sha(manifest))
print(json.dumps({k:[len(v),sha(v)] for k,v in changes.items()}))
PY
```

### 기존 실패 원문과 후속 재부팅 전용 판정 범위

WSL Ubuntu · SHA256 `3144d41038ddf9d85522a7c08b13ef98705ac3766ef6673e26e1d3a253c4769f`

```bash
python3 -IB - <<'PY'
import re,hashlib,os
from pathlib import Path as P
p=P.home()/'.local/share/e850-evidence/e850-isp-observation-n3v3qoov'
def split(path):
 b=(p/path).read_bytes()
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
 assert b==b''.join(a)
 return a
def seq(b):return int(b.split(b',',2)[1])
def time(b):return int(b.split(b',',3)[2])
def msg(b):
 t=b.split(b';',1)[1].split(b'\n')[0].decode('utf8','replace')
 return re.sub('0x[0-9a-fA-F]{6,}|[0-9a-fA-F]{11,}','addr',t)[:132]
a=split('continuity.kmsg');b=split('after.kmsg')
assert all(i==seq(x) for i,x in enumerate(a))
print('PRE',len(a),seq(a[-1]),'RING',len(b),seq(b[0]),seq(b[-1]),'GAPS',[(seq(x),seq(y)) for x,y in zip(b,b[1:]) if seq(y)!=seq(x)+1][:16])
d={seq(x):x for x in a}
assert all(x==d[seq(x)] for x in b if seq(x) in d)
over=sum(seq(x) in d for x in b)
d.update({seq(x):x for x in b})
print('MATCH',over,'MISSING',max(d)+1-len(d))
import json,importlib.util
def module(f):
 spec=importlib.util.spec_from_file_location('prod',f)
 obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj
svc=module('tools/desktop/e850-isp.py')
mon=svc.Monitor.__new__(svc.Monitor);mon.last=None
v=[]
for i in range(len(d)):
 try:mon.inspect(d[i],False)
 except RuntimeError as ex:
  assert mon.last==i and 3057<=i<=3189
  v.append(i)
print('FAIL',v,hashlib.sha256(b''.join(d[i] for i in range(len(d)))).hexdigest())
print('TAIL',[(i,msg(d[i])[:92]) for i in range(3086,3239) if 'CSI' in msg(d[i]) or any(s in msg(d[i]).lower() for s in ('fail','error','panic','fault','timeout','stop incomplete'))][:9])
for i in range(1,len(d)):
 assert seq(d[i])==i
assert len(d)==3239 and over==1919
PY
```

### 부팅 후보와 카메라 수정 12개 파일을 전용 임시 경로에 송신

WSL Ubuntu · SHA256 `b2a2f7d79e0b0c590850b2746086987f26e9ac4114b28df1b31bdc69fc8dee9d`

```bash
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
from pathlib import Path as P
import json,hashlib,os
e=P.home()/'.local/share/e850-evidence'
d=e/'e850-isp-vblank-kh48ijec'
p=e/'e850-isp-package-a7tbgkbh'
def h(b):return hashlib.sha256(b).hexdigest()
def read(path,expected):
 b=path.read_bytes()
 assert len(b)==expected[0] and h(b)==expected[1] and path.resolve()==path.absolute()
 return b
assert h((d/'target.json').read_bytes())=='f89bcbf8a128ff4ad15c69aa152356c474216758a7085059c12ec2c320525f6b'
target=json.loads((d/'target.json').read_bytes())
old=json.loads((e/'e850-early-pair-ct54k0_e/target.json').read_bytes())
assert len(target)==len(old)==20
changes={}
for k,v in target.items():
 b=(d/'candidate'/k).read_bytes()
 assert h(b)==v
 if old[k]!=v:changes[k]=[len(b),v]
assert len(changes)==5
assert h((p/'manifest.json').read_bytes())=='a1e86ee1a9f88d2cbc21e77927fa1288892ac9a4255a7ff50e69ca8aeb55d927'
profile=json.loads((p/'manifest.json').read_bytes())
payload={k:v for k,v in profile['payload'].items() if k not in ('trial-initramfs.cpio.gz','fimc-is.ko')}
parts={k:read(p/k,v) for k,v in payload.items()}
program={'isp.so':P('/tmp/e850-isp-stream-r3xoaodf')/'arm64-real.so','e850_isp_stream.py':P('tools/desktop/e850_isp_stream.py'),'e850-isp.py':P('tools/desktop/e850-isp.py')}
app={k:[f.stat().st_size,h(f.read_bytes())] for k,f in program.items()}
assert app['isp.so']==[72448,'3c7b0e4f1a14b22d290448084166c3ad618612f64b02541ad97ae1d2e54b25ac']
data=b''.join(read(d/'candidate'/k,v) for k,v in changes.items())+b''.join(parts.values())+b''.join(read(program[k],v) for k,v in app.items())
assert sum(map(len, [changes,parts,app]))==12
print('PAYLOAD',len(data),h(data))
digest=h(data)
assert len(data)==4020600 and digest=='2a845d388609d4b3064c8c4377dfa7c20526089b9ffee37e4c5fdf0ad55fae4c'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d; test "$(stat -f -c %T /dev/shm)" = tmpfs; test "$(df -k --output=avail /dev/shm|tail -1)" -gt 65536; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; set -- /sys/class/thermal/thermal_zone[0-9]*; test "$#" = 3;for z;do t=$(cat "$z/temp");test "$t" -ge 5000;test "$t" -ne 10000;test "$t" -lt 76000;test "$(cat "$z/mode")" = enabled;done; umask 077; mkdir /dev/shm/e850-boot-'+digest[:16]+'; cd /dev/shm/e850-boot-'+digest[:16]+'; set -C; cat > payload; test "$(stat -c %u.%a.%h.%s payload)" = 1000.600.1.'+str(len(data))+'; sha256sum payload'
s.run(['sh','-n','-c',cmd],check=True)
if os.sys.argv[1]=='read':
 assert ssh(cmd,data)==(digest+'  payload\n').encode()
 print('TX_VERIFIED')
else:assert os.sys.argv[1]=='dry'
PY
```

### 18:10 KST 결과

85beeb6 이후 ISP 전용 VTS 1050과 요청 30 fps를 맞췄다. 새 CIS 25a25ef3, isp.so 3c7b0e4f, initramfs 1517cafd를 별도 조립했다. 다음은 원본을 유지한 새 부팅과 실측이다. 패치 ov5647-isp-vblank.patch 260b3f239190db2238c4c59f1c6192f4fd8db0bb3de04252b72bf4d7aa7ddf4b. VGA에서 58,333,000 / 1852 / 1050 ≈ 29.997 Hz. CSI와 칩을 확인한 대기 중에만 HTS를 대조하고 VTS를 기록해 재확인한다. 다이렉트 RAW의 504행과 PLL·링크는 유지한다. CIS 39448 B, CRC 심벌 19개 동일, 2개 과거 헤더 탐색 경로는 여전히 부재, 빌드 진단 오류·경고 없음. ARM64 모의 24건, 호스트 ABI 거부 5건·소유권 24건, 자식 9개 분기 통과. 로컬 소켓과 증거 폴더는 WSL 격리 밖에서 시험했다. 상대 경로 비교는 절대화해 전송 원본을 대조했다. 부팅 패키지 e850-isp-package-a7tbgkbh의 선택·원복·보류 모의와 CPIO 131개 대조 성공. e850-isp-vblank-kh48ijec, CRC 8a2a4539, 2764600 B SHA256 1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053, 20개 목록 SHA256 f89bcbf8a128ff4ad15c69aa152356c474216758a7085059c12ec2c320525f6b. 실측 판정 전이다. 최종 구성 증거는 USB·UART가 있을 때 수신한 전체 부팅 기록과 같은 구성에서 DC만 사용한 별도 회차의 실제 아이콘 클릭·PC 화면·저널을 구분한다.

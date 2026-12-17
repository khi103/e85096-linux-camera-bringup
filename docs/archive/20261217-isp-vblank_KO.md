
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

### 실제 입력과 3239개 기록·상태 전이 검증

WSL Ubuntu · SHA256 `b689d304274eeecca53b26bee85dcffb9861969936534a0d3f3675b5b7c70b20`

```bash
python3 -IB - <<'PY'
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
after=target
inputs={**changes,**payload,**app}
from unittest.mock import patch,Mock
import sys,stat,runpy,shutil,tempfile,types,time,json,hashlib,subprocess as sp
code="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-vblank-1517cafd')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-2a845d388609d4b3')\nexpected='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\noriginal_start='b1be712091e7a6ff8237f91dda5ed87c7408bab057375ea88f71f818dc2d3a7c'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"boot-identity.json\":[613,\"c2aba11eeede7b6020d4a51d2b36fdba7d5a667dbdb5eae24dee566a41ec6c6d\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"trial-boot-plan.json\":[1039,\"9dd18fb75617265de890c78028be997122499fc43c28baa80282dce358a26573\"],\"trial-initramfs.cpio.gz\":[2764600,\"1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[19690,\"973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[38448,\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\",\"/opt/e850-hdmi-init/startup.py\":\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n stopped()\n\ndef join_records(prod,fd):\n d=P('/run/e850-check-c1f16b289509')\n def records(name,n,h):\n  buf=pin(d/name,[n,h])\n  items=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',buf)[1:]\n  need(b''.join(items)==buf,'record structure')\n  return items\n prefix=records('continuity.kmsg',239272,'5ef4a8af8768bc3b511af3efcf0e8c830b1cb3ae2237be522b2a269d29cd4cbf')\n ring=records('after.kmsg',172703,'a36eb49e291789afee2c05fc9111ecb5e317642ce3e5d9a04bda7211da63314a')\n seq=lambda x:int(x.split(b',',2)[1])\n need(len(prefix)==3060 and len(ring)==2098 and all(i==seq(x) for i,x in enumerate(prefix)),'stop position')\n need(all(x==prefix[seq(x)] for x in ring[:1919]),'overlap')\n rows=prefix+ring[1919:]\n need(len(rows)==3239 and sha(b''.join(rows))=='5345bf58a40ae898f6c49e0235133a52d332d2afc319ac1d3e925d8805db5e70','saved evidence')\n events=[]\n mon=prod.Monitor(fd)\n for i,x in enumerate(rows):\n  try:mon.inspect(x,False)\n  except RuntimeError as exc:\n   need(mon.last==i and str(exc).startswith(('kernel '+str(i)+' ','camera fault '+str(i)+' ')),'unknown historical fault')\n   events.append(i)\n need(events==[3059,3060,3061,3064,3065,3066,3067,3069,3071,3077,3078,3079,3081,3106,3126,3127,3156],'3AA event set')\n mon.drain(False,rows)\n report('ARCHIVED_FAILURES 17 '+str(mon.last))\n return mon\ndef stopped():\n failed={row.split()[0] for row in cmd('systemctl','list-units','--state=failed','--all','--no-legend','--plain','--no-pager').splitlines()}\n need(failed=={instances[0]},'failed unit set')\n state=cmd('systemctl','show',instances[0],'--property=ActiveState,Result,ExecMainStatus,NRestarts,MainPID')\n need(set(state.splitlines())=={'ActiveState=failed','Result=exit-code','ExecMainStatus=1','NRestarts=0','MainPID=0'},'broker status')\n need(cmd('systemctl','show',instances[1],'-p','ActiveState','--value') in ('active','inactive'),'icon')\n logs=s.check_output(['journalctl','-b','-u',instances[0],'-o','cat','--no-pager'],timeout=6)\n need(all(x in logs for x in (b'camera fault 3059 ',b'preview request=183 frame=183 capture=-5 stop=0',b'ISP child failed',b'CSI_ROUTED 139 4')) and logs.count(b'CAMERA_READY ')==2,'broker history')\n need(not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('camera','isp')),'socket')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_usage')=='0' and read('/proc/sys/kernel/printk').split()==['8','4','1','7'],'not restored')\n\nnewroot=P('/opt/e850-isp-32dcebb7-25a25ef3')\nnewplatform={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[39448,\"25a25ef339a19d0ed9eabf6327ea60b94d01c3352bc26762639bda60a8708040\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\npack={\"e850-platform.service\":[533,\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\"],\"hdmi.py\":[27518,\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\"],\"is-cis-ov5647.ko\":[39448,\"25a25ef339a19d0ed9eabf6327ea60b94d01c3352bc26762639bda60a8708040\"],\"startup-plan.json\":[28155,\"e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a\"]}\nupdate={\"isp.so\":[72448,\"3c7b0e4f1a14b22d290448084166c3ad618612f64b02541ad97ae1d2e54b25ac\"],\"e850_isp_stream.py\":[7810,\"257f801585d5a02cfa1182b78b8cd5ed806b6822375cd73b5cb19185ec8ce9bb\"],\"e850-isp.py\":[19690,\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\"]}\ndef source(blob):\n need(len(blob)==4020600 and sha(blob)=='2a845d388609d4b3064c8c4377dfa7c20526089b9ffee37e4c5fdf0ad55fae4c','bundle')\n data={}\n for k,(n,h) in {**changes,**pack,**update}.items():\n  data[k],blob=blob[:n],blob[n:]\n  need(sha(data[k])==h,'input '+k)\n need(not blob,'extra')\n for k in ('e850-isp.py','e850_isp_stream.py','hdmi.py'):compile(data[k],k,'exec')\n return data\ndef inputs():\n t=inbox.lstat()\n need(inbox.resolve(strict=True)==inbox and stat.S_ISDIR(t.st_mode) and t.st_uid==1000 and stat.S_IMODE(t.st_mode)==0o700,'input dir')\n p=inbox/'payload';t=p.lstat()\n need(t.st_uid==1000 and stat.S_IMODE(t.st_mode)==0o600,'delivery')\n return source(checked(p,'2a845d388609d4b3064c8c4377dfa7c20526089b9ffee37e4c5fdf0ad55fae4c',4020600))\ndef stage_boot(data,check):\n dev=active.parent.stat().st_dev\n inventory(active,hashes,dev)\n need(not os.path.lexists(peer),'existing peer')\n need(shutil.disk_usage(active.parent).free>272*1024**2,'boot copy reserve')\n with tempfile.TemporaryDirectory(prefix='.e850-stage-',dir=active.parent) as temp:\n  d=P(temp)/'candidate';d.mkdir()\n  for sub in ('core','dvs'):(d/sub).mkdir()\n  for k,h in target.items():\n   b=data[k] if k in changes else (active/k).read_bytes()\n   need(sha(b)==h,'source '+k)\n   finish_file(d/k,b,0o644)\n   check()\n  for p in (d/'core',d/'dvs',d):p.chmod(0o755);syncdir(p)\n  inventory(d,target,dev)\n  check()\n  need(not os.path.lexists(peer),'peer race')\n  os.rename(d,peer)\n  syncdir(peer.parent)\n inventory(peer,target,dev)\n inventory(active,hashes,dev)\ndef staged_platform():\n d=newroot/'platform'\n layout(d,newplatform)\n pin(newroot/'hdmi.py',pack['hdmi.py'])\n need({p.name for p in d.iterdir()}==set(newplatform),'platform inventory')\n nextops=runpy.run_path(str(d/'startup.py'))\n nextops['state'](False);nextops['dt_preflight']()\n paths=nextops['files']()\n need(len(paths)==21 and paths['fimc_is']==d/'fimc-is.ko' and paths['is_cis_ov5647']==d/'is-cis-ov5647.ko','selection')\n need(all(nextops['live'](n) for n in nextops['PLAN']['baseline']),'baseline')\ndef appstage(k):return approot/('.vblank-'+k)\ndef oldfile(k):return approot/(k+'.orig-'+app[k][1][:8])\ndef stage_candidate(data,check):\n need(not os.path.lexists(newroot) and not os.path.lexists(peer),'previous directory')\n need(all(not os.path.lexists(q) for k in update for q in (appstage(k),oldfile(k))),'previous app')\n owned(newroot.parent)\n stage_boot(data,check)\n d=newroot/'platform'\n newroot.mkdir(mode=0o700)\n d.mkdir(mode=0o700)\n for k,v in newplatform.items():\n  if k=='authorized':continue\n  b=data[k] if k in data else pin(trial/k,v)\n  need([len(b),sha(b)]==v,'source file '+k)\n  finish_file(d/k,b,0o600)\n  check()\n finish_file(newroot/'hdmi.py',data['hdmi.py'],0o600)\n syncdir(d);syncdir(newroot);syncdir(newroot.parent)\n auth=pin(trial/'authorized',newplatform['authorized'])\n need(auth==b'E850-APPROVED-COLD-TRIAL\\n','authorization')\n finish_file(d/'authorized',auth,0o600)\n syncdir(d)\n staged_platform()\n check()\n for k in update:\n  finish_file(oldfile(k),pin(approot/k,app[k]),0o600)\n  finish_file(appstage(k),data[k],0o600)\n syncdir(approot)\ndef stage_check():\n for k,v in update.items():\n  need(pin(oldfile(k),app[k])==pin(approot/k,app[k]),'app recovery')\n  pin(appstage(k),v)\n staged_platform()\ndef enter_app(check):\n stage_check()\n for k,v in update.items():\n  check()\n  os.replace(appstage(k),approot/k)\n  syncdir(approot)\n  pin(approot/k,v)\n layout(approot,{**app,**update})\n prod=module(approot/'e850-isp.py')\n need(prod.cam.NOTES=={\"fimc_is\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"is_cis_ov5647\":\"55b852f77a83aaa42b4bc05e88a614954f3e69c30aa5b8d384855449eaaa958f\"} and list(prod.ENGINE)==update['isp.so'] and not prod.cam.compatible(),'wrong version binding')\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1] in ('check','restart') and sys.argv[2]==expected,'args')\n first=sys.argv[1]=='check'\n diskroot()\n owned(approot)\n checkunits()\n live(after)\n ops=load_platform(True)\n appbase(True)\n prod=module(approot/'e850-isp.py')\n cam=prod.cam\n stable(cam,True)\n prod.inputs()\n prod.idle_routes(prod.routes())\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n dev=P('/').stat().st_dev\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='f89bcbf8a128ff4ad15c69aa152356c474216758a7085059c12ec2c320525f6b','target')\n inventory(active,hashes,dev)\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n mon=join_records(prod,fd)\n def check():safe();mon.drain(False)\n def idle():stable(cam,True);prod.idle_routes(prod.routes())\n def drain():mon.drain(False)\n check()\n if first:\n  data=inputs()\n  check()\n  stage_candidate(data,check)\n  report('STAGE_VBLANK '+str(mon.last))\n stage_check()\n checkunits();live(after);appbase(True)\n for dest,rows in ((active,hashes),(peer,target)):inventory(dest,rows,dev)\n diskroot()\n for _ in range(3):\n  print('Temperature',ops['temps'](),flush=True);time.sleep(1)\n idle();ops['state'](False);drain()\n os.sync()\n def io():\n  x=read('/sys/class/block/mmcblk0/stat').split();return (int(x[6]),int(x[8]))\n for _ in range(8):\n  x=io();time.sleep(.6)\n  if x==io() and not x[1]:break\n else:raise RuntimeError('write activity')\n drain();ops['state'](False)\n need(time.monotonic()<limit and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','deadline')\n idle();check()\n need(time.monotonic()<limit,'deadline')\n if sys.argv[1]=='check':\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return\n enter_app(check)\n os.sync()\n idle();check();ops['state'](False)\n need(time.monotonic()<limit,'last deadline')\n report('ORDERLY_REBOOT_REQUEST '+str(mon.last))\n s.run(['systemctl','reboot'],check=True,timeout=10)\nif __name__=='__main__':\n try:\n  checked_boot(float(sys.argv[3]))\n  print('RESULT_OK',flush=True)\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
assert hashlib.sha256(code.encode()).hexdigest()=='93f053c8048d89b62cd661820f858870a49f7239ff64892b61de08ce4314c2d0'
g={'__name__':'test'}
exec(compile(code,'boot','exec'),g)
assert g['target']==after and g['expected']=='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
tmp=g['source'](data)
assert set(tmp)==set(inputs) and len(tmp)==12
def reject(fn):
 try:fn()
 except (AssertionError,RuntimeError,ValueError,OSError):return
 raise AssertionError('negative case')
for bad in [data[:-1],data+b'!',data[:120]+bytes([data[120]^1])+data[121:]]:reject(lambda:g['source'](bad))
with tempfile.TemporaryDirectory() as td:
 root=P(td);active=root/'orig';peer=root/'test'
 shutil.copytree(P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e/candidate',active)
 for p in [active,*active.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)
 ls=P.lstat
 def fake(self):
  a=ls(self)
  if self==root or root in self.parents:
   return types.SimpleNamespace(st_mode=a.st_mode,st_nlink=a.st_nlink,st_uid=0,st_gid=0,st_dev=a.st_dev,st_size=a.st_size)
  return a
 def nope():raise RuntimeError('thermal')
 with patch.object(P,'lstat',fake),patch.dict(g,active=active,peer=peer):
  reject(lambda:g['stage_boot'](tmp,nope))
  assert not peer.exists()
  reject(lambda:g['stage_boot']({**tmp,'core/ems.ko':b'bad'},lambda:None))
  assert not peer.exists()
  g['stage_boot'](tmp,lambda:None)
  assert {k:h((peer/k).read_bytes()) for k in after}==after
  reject(lambda:g['stage_boot'](tmp,lambda:None))
  link=peer/'bad'
  link.symlink_to(active)
  reject(lambda:g['inventory'](peer,after,root.stat().st_dev))
  link.unlink()
  assert all(h((active/n).read_bytes())==v for n,v in g['hashes'].items())
 print('PASS_INPUT_AND_STAGE 20 5 7')
path=P.home()/'.local/share/e850-evidence/e850-isp-observation-n3v3qoov'
prod=g['module'](P('tools/desktop/e850-isp.py').resolve())
tail=(path/'after.kmsg').read_bytes()
from collections import deque
import re
allrows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',tail)[1:]
def replay(ring):
 def read(*x):
  if not ring:raise BlockingIOError()
  row=ring.popleft()
  if row is None:raise BrokenPipeError()
  return row
 with patch.dict(g,report=print,pin=lambda p,v:g['checked'](path/p.name,v[1],v[0])),patch.object(prod.cam,'thermal',return_value=40000),patch.object(os,'read',side_effect=read):
  return g['join_records'](prod,123)
seq=deque([allrows[0],None,allrows[1],None,*allrows[2:]])
assert replay(seq.copy()).last==3238
for z in (deque([allrows[-1]+b'x']),deque([allrows[-1],b'3,3240,0,-;bad\n']),deque([allrows[-1],b'3,3239,0,-;Kernel panic\n']),deque([allrows[-1],None])):reject(lambda:replay(z))
print('REPLAY_OK 3239, refused mismatched overlap, gap, new fault, EPIPE')
class Cam:
 class Monitor:
  last=2020;peak=45000
  def __init__(self,fd):assert fd==38
  def attach(self):pass
  def drain(self,*a):pass
 cam=types.SimpleNamespace(compatible=lambda:False)
def exercise(action,err=None):
 events=[]
 def fn(n,v=None):
  def record(*args,**kw):
   events.append(n)
   if n==err:raise RuntimeError(n)
   return v
  return record
 def shell(*args):
  if args[0]=='systemctl' and args[1]=='show':return 'inactive'
  raise AssertionError
 state={'state':fn('state'),'temps':fn('temps',[45000]*3)}
 params={n:fn(n) for n in ['live','diskroot','inventory','appbase','ident','owned','stable','safe','no_units','stage_boot','checkunits','deploy']}
 params.update(module=lambda *x:types.SimpleNamespace(cam=Cam,inputs=fn('inputs'),routes=fn('routes'),idle_routes=fn('irq')),join_records=fn('history',Cam.Monitor(38)),stage_check=fn('sc'),stage_candidate=fn('deploy'),enter_app=fn('switch'),load_platform=fn('platform',state),cmd=shell,inputs=fn('blob',tmp),s=types.SimpleNamespace(run=fn('restart')),report=fn('report'),read=lambda name:'0 0 0 0 0 0 0 0 0' if name.endswith('/stat') else '0')
 with patch.dict(g,params),patch.object(sys,'argv',['check.py',action,g['expected'],'200']),patch.object(os,'getppid',return_value=1),patch.object(os,'geteuid',return_value=0),patch.object(os,'uname',return_value=types.SimpleNamespace(machine='aarch64')),patch.object(os,'open',return_value=38),patch.object(os,'sync'),patch.object(time,'sleep'),patch.object(time,'monotonic',return_value=500 if err=='deadline' else 10):
  if err or action=='wrong':
   reject(lambda:g['checked_boot'](200))
   assert 'restart' not in events
  else:
   g['checked_boot'](200)
   assert events.count('restart')==int(action=='restart') and events.count('deploy')==int(action=='check') and events.count('switch')==int(action=='restart')
for k in ['check','restart','wrong']:exercise(k)
for k in ['platform','safe','inventory','stable','state','temps','deadline','live','checkunits','appbase','history','sc','irq','switch']:exercise('restart',k)
print('BOOT_BRANCH_OK check/restart/reject 15')
PY
```

### 승인된 새 프로필과 기본 부팅을 분리하는 배치

WSL Ubuntu · SHA256 `555b1b2922a127717c9c2fd57f47cbe8b052aef1c85e728ceca3bddfe4459111`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
def digest(b):return hashlib.sha256(b).hexdigest()
pr="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-vblank-1517cafd')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-2a845d388609d4b3')\nexpected='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\noriginal_start='b1be712091e7a6ff8237f91dda5ed87c7408bab057375ea88f71f818dc2d3a7c'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"boot-identity.json\":[613,\"c2aba11eeede7b6020d4a51d2b36fdba7d5a667dbdb5eae24dee566a41ec6c6d\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"trial-boot-plan.json\":[1039,\"9dd18fb75617265de890c78028be997122499fc43c28baa80282dce358a26573\"],\"trial-initramfs.cpio.gz\":[2764600,\"1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[19690,\"973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[38448,\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\",\"/opt/e850-hdmi-init/startup.py\":\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n stopped()\n\ndef join_records(prod,fd):\n d=P('/run/e850-check-c1f16b289509')\n def records(name,n,h):\n  buf=pin(d/name,[n,h])\n  items=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',buf)[1:]\n  need(b''.join(items)==buf,'record structure')\n  return items\n prefix=records('continuity.kmsg',239272,'5ef4a8af8768bc3b511af3efcf0e8c830b1cb3ae2237be522b2a269d29cd4cbf')\n ring=records('after.kmsg',172703,'a36eb49e291789afee2c05fc9111ecb5e317642ce3e5d9a04bda7211da63314a')\n seq=lambda x:int(x.split(b',',2)[1])\n need(len(prefix)==3060 and len(ring)==2098 and all(i==seq(x) for i,x in enumerate(prefix)),'stop position')\n need(all(x==prefix[seq(x)] for x in ring[:1919]),'overlap')\n rows=prefix+ring[1919:]\n need(len(rows)==3239 and sha(b''.join(rows))=='5345bf58a40ae898f6c49e0235133a52d332d2afc319ac1d3e925d8805db5e70','saved evidence')\n events=[]\n mon=prod.Monitor(fd)\n for i,x in enumerate(rows):\n  try:mon.inspect(x,False)\n  except RuntimeError as exc:\n   need(mon.last==i and str(exc).startswith(('kernel '+str(i)+' ','camera fault '+str(i)+' ')),'unknown historical fault')\n   events.append(i)\n need(events==[3059,3060,3061,3064,3065,3066,3067,3069,3071,3077,3078,3079,3081,3106,3126,3127,3156],'3AA event set')\n mon.drain(False,rows)\n report('ARCHIVED_FAILURES 17 '+str(mon.last))\n return mon\ndef stopped():\n failed={row.split()[0] for row in cmd('systemctl','list-units','--state=failed','--all','--no-legend','--plain','--no-pager').splitlines()}\n need(failed=={instances[0]},'failed unit set')\n state=cmd('systemctl','show',instances[0],'--property=ActiveState,Result,ExecMainStatus,NRestarts,MainPID')\n need(set(state.splitlines())=={'ActiveState=failed','Result=exit-code','ExecMainStatus=1','NRestarts=0','MainPID=0'},'broker status')\n need(cmd('systemctl','show',instances[1],'-p','ActiveState','--value') in ('active','inactive'),'icon')\n logs=s.check_output(['journalctl','-b','-u',instances[0],'-o','cat','--no-pager'],timeout=6)\n need(all(x in logs for x in (b'camera fault 3059 ',b'preview request=183 frame=183 capture=-5 stop=0',b'ISP child failed',b'CSI_ROUTED 139 4')) and logs.count(b'CAMERA_READY ')==2,'broker history')\n need(not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('camera','isp')),'socket')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_usage')=='0' and read('/proc/sys/kernel/printk').split()==['8','4','1','7'],'not restored')\n\nnewroot=P('/opt/e850-isp-32dcebb7-25a25ef3')\nnewplatform={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[39448,\"25a25ef339a19d0ed9eabf6327ea60b94d01c3352bc26762639bda60a8708040\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\npack={\"e850-platform.service\":[533,\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\"],\"hdmi.py\":[27518,\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\"],\"is-cis-ov5647.ko\":[39448,\"25a25ef339a19d0ed9eabf6327ea60b94d01c3352bc26762639bda60a8708040\"],\"startup-plan.json\":[28155,\"e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a\"]}\nupdate={\"isp.so\":[72448,\"3c7b0e4f1a14b22d290448084166c3ad618612f64b02541ad97ae1d2e54b25ac\"],\"e850_isp_stream.py\":[7810,\"257f801585d5a02cfa1182b78b8cd5ed806b6822375cd73b5cb19185ec8ce9bb\"],\"e850-isp.py\":[19690,\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\"]}\ndef source(blob):\n need(len(blob)==4020600 and sha(blob)=='2a845d388609d4b3064c8c4377dfa7c20526089b9ffee37e4c5fdf0ad55fae4c','bundle')\n data={}\n for k,(n,h) in {**changes,**pack,**update}.items():\n  data[k],blob=blob[:n],blob[n:]\n  need(sha(data[k])==h,'input '+k)\n need(not blob,'extra')\n for k in ('e850-isp.py','e850_isp_stream.py','hdmi.py'):compile(data[k],k,'exec')\n return data\ndef inputs():\n t=inbox.lstat()\n need(inbox.resolve(strict=True)==inbox and stat.S_ISDIR(t.st_mode) and t.st_uid==1000 and stat.S_IMODE(t.st_mode)==0o700,'input dir')\n p=inbox/'payload';t=p.lstat()\n need(t.st_uid==1000 and stat.S_IMODE(t.st_mode)==0o600,'delivery')\n return source(checked(p,'2a845d388609d4b3064c8c4377dfa7c20526089b9ffee37e4c5fdf0ad55fae4c',4020600))\ndef stage_boot(data,check):\n dev=active.parent.stat().st_dev\n inventory(active,hashes,dev)\n need(not os.path.lexists(peer),'existing peer')\n need(shutil.disk_usage(active.parent).free>272*1024**2,'boot copy reserve')\n with tempfile.TemporaryDirectory(prefix='.e850-stage-',dir=active.parent) as temp:\n  d=P(temp)/'candidate';d.mkdir()\n  for sub in ('core','dvs'):(d/sub).mkdir()\n  for k,h in target.items():\n   b=data[k] if k in changes else (active/k).read_bytes()\n   need(sha(b)==h,'source '+k)\n   finish_file(d/k,b,0o644)\n   check()\n  for p in (d/'core',d/'dvs',d):p.chmod(0o755);syncdir(p)\n  inventory(d,target,dev)\n  check()\n  need(not os.path.lexists(peer),'peer race')\n  os.rename(d,peer)\n  syncdir(peer.parent)\n inventory(peer,target,dev)\n inventory(active,hashes,dev)\ndef staged_platform():\n d=newroot/'platform'\n layout(d,newplatform)\n pin(newroot/'hdmi.py',pack['hdmi.py'])\n need({p.name for p in d.iterdir()}==set(newplatform),'platform inventory')\n nextops=runpy.run_path(str(d/'startup.py'))\n nextops['state'](False);nextops['dt_preflight']()\n paths=nextops['files']()\n need(len(paths)==21 and paths['fimc_is']==d/'fimc-is.ko' and paths['is_cis_ov5647']==d/'is-cis-ov5647.ko','selection')\n need(all(nextops['live'](n) for n in nextops['PLAN']['baseline']),'baseline')\ndef appstage(k):return approot/('.vblank-'+k)\ndef oldfile(k):return approot/(k+'.orig-'+app[k][1][:8])\ndef stage_candidate(data,check):\n need(not os.path.lexists(newroot) and not os.path.lexists(peer),'previous directory')\n need(all(not os.path.lexists(q) for k in update for q in (appstage(k),oldfile(k))),'previous app')\n owned(newroot.parent)\n stage_boot(data,check)\n d=newroot/'platform'\n newroot.mkdir(mode=0o700)\n d.mkdir(mode=0o700)\n for k,v in newplatform.items():\n  if k=='authorized':continue\n  b=data[k] if k in data else pin(trial/k,v)\n  need([len(b),sha(b)]==v,'source file '+k)\n  finish_file(d/k,b,0o600)\n  check()\n finish_file(newroot/'hdmi.py',data['hdmi.py'],0o600)\n syncdir(d);syncdir(newroot);syncdir(newroot.parent)\n auth=pin(trial/'authorized',newplatform['authorized'])\n need(auth==b'E850-APPROVED-COLD-TRIAL\\n','authorization')\n finish_file(d/'authorized',auth,0o600)\n syncdir(d)\n staged_platform()\n check()\n for k in update:\n  finish_file(oldfile(k),pin(approot/k,app[k]),0o600)\n  finish_file(appstage(k),data[k],0o600)\n syncdir(approot)\ndef stage_check():\n for k,v in update.items():\n  need(pin(oldfile(k),app[k])==pin(approot/k,app[k]),'app recovery')\n  pin(appstage(k),v)\n staged_platform()\ndef enter_app(check):\n stage_check()\n for k,v in update.items():\n  check()\n  os.replace(appstage(k),approot/k)\n  syncdir(approot)\n  pin(approot/k,v)\n layout(approot,{**app,**update})\n prod=module(approot/'e850-isp.py')\n need(prod.cam.NOTES=={\"fimc_is\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"is_cis_ov5647\":\"55b852f77a83aaa42b4bc05e88a614954f3e69c30aa5b8d384855449eaaa958f\"} and list(prod.ENGINE)==update['isp.so'] and not prod.cam.compatible(),'wrong version binding')\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1] in ('check','restart') and sys.argv[2]==expected,'args')\n first=sys.argv[1]=='check'\n diskroot()\n owned(approot)\n checkunits()\n live(after)\n ops=load_platform(True)\n appbase(True)\n prod=module(approot/'e850-isp.py')\n cam=prod.cam\n stable(cam,True)\n prod.inputs()\n prod.idle_routes(prod.routes())\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n dev=P('/').stat().st_dev\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='f89bcbf8a128ff4ad15c69aa152356c474216758a7085059c12ec2c320525f6b','target')\n inventory(active,hashes,dev)\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n mon=join_records(prod,fd)\n def check():safe();mon.drain(False)\n def idle():stable(cam,True);prod.idle_routes(prod.routes())\n def drain():mon.drain(False)\n check()\n if first:\n  data=inputs()\n  check()\n  stage_candidate(data,check)\n  report('STAGE_VBLANK '+str(mon.last))\n stage_check()\n checkunits();live(after);appbase(True)\n for dest,rows in ((active,hashes),(peer,target)):inventory(dest,rows,dev)\n diskroot()\n for _ in range(3):\n  print('Temperature',ops['temps'](),flush=True);time.sleep(1)\n idle();ops['state'](False);drain()\n os.sync()\n def io():\n  x=read('/sys/class/block/mmcblk0/stat').split();return (int(x[6]),int(x[8]))\n for _ in range(8):\n  x=io();time.sleep(.6)\n  if x==io() and not x[1]:break\n else:raise RuntimeError('write activity')\n drain();ops['state'](False)\n need(time.monotonic()<limit and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','deadline')\n idle();check()\n need(time.monotonic()<limit,'deadline')\n if sys.argv[1]=='check':\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return\n enter_app(check)\n os.sync()\n idle();check();ops['state'](False)\n need(time.monotonic()<limit,'last deadline')\n report('ORDERLY_REBOOT_REQUEST '+str(mon.last))\n s.run(['systemctl','reboot'],check=True,timeout=10)\nif __name__=='__main__':\n try:\n  checked_boot(float(sys.argv[3]))\n  print('RESULT_OK',flush=True)\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
assert pr.count("s.run(['systemctl','reboot']")==1 and pr.index("if sys.argv[1]=='check'")<pr.index("s.run(['systemctl','reboot']")
assert not any(x in pr for x in ("'systemctl','poweroff'",'--activate','saveenv','rmmod','insmod'))
compile(pr,'pair-boot','exec')
print('TARGET',len(pr),digest(pr.encode()))
import gzip,base64
raw=pr.encode()
assert digest(raw)=='93f053c8048d89b62cd661820f858870a49f7239ff64892b61de08ce4314c2d0'
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-check-'+token+'/check.py'
job='e850-isp-check-'+token
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {digest(raw)} && systemd-run --collect -p StandardOutput=append:{src}.log -p StandardError=inherit --unit={job} -p RuntimeMaxSec=120 -p SendSIGKILL=no /usr/bin/python3 -I -B {src} check {boot} $(($(cut -d. -f1 /proc/uptime)+100))')
extra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*9)
extra.append("cat "+src+".log|grep -E '^STAGE_|^ARCHIVED_FAILURES|^TRIAL_STOP|^Temperature|^PREBOOT_CHECK|^RuntimeError|^AssertionError'|tail -18|cut -c1-182|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(if grep -qx RESULT_OK "+src+".log;then echo 0;else echo 1;fi);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
print('CHECK_ONLY',token)
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
assert 'RC:0' in res['details'] and any(t.startswith('JOB:PREBOOT_CHECK_OK_') for t in res['details'])
PY
```

### 18:13 KST 결과

4c3ff3a의 새 후보 4020600 B를 보드 RAM에 전달했다. SHA256 2a845d388609d4b3064c8c4377dfa7c20526089b9ffee37e4c5fdf0ad55fae4c 일치. 기존 3AA 오류의 실제 해제와 로그 연속성을 전제로 별도 폴더에만 배치한다. 대상 24503 B SHA256 93f053c8048d89b62cd661820f858870a49f7239ff64892b61de08ce4314c2d0. 임시 유닛 41명령 최대 962 B. 실물 0~3238 원문 결합 SHA256 5345bf58a40ae898f6c49e0235133a52d332d2afc319ac1d3e925d8805db5e70 중 정확한 17개 오류만 이번 정상 복귀의 지난 실패로 분리했다. 신규 오류와 EPIPE·비연속·내용 불일치 거부를 재생했다. 20개 보존과 5개 교체, 배치·부팅 모의에서 거부 7개와 15개를 확인했다. 원래 실패한 서비스는 현재 기동하지 않는다. 새 세 파일의 최종 교체는 부팅 직전이고 예전 복구 사본을 유지한다.

### 새 부팅 경로·CRC·크기를 실측 UART에 대조

WSL Ubuntu · SHA256 `c48176594a3c2b142b29196cae8697b9167f5beea2e41175c13aa76c5e7a2ca2`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'DRY'
from pathlib import Path
import hashlib,re,sys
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
import zlib,json
private=Path.home()/'.local/share/e850-evidence'
package=private/'e850-isp-package-a7tbgkbh'
candidate=private/'e850-isp-vblank-kh48ijec/candidate/trial-initramfs.cpio.gz'
firm=private/'e850-early-pair-ct54k0_e/candidate/ov5647.dtb'
image=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
def checked_payload(candidate):
 data=candidate.read_bytes()
 assert candidate.resolve()==candidate and len(data)==2764600
 assert hashlib.sha256(data).hexdigest()=='1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053' and zlib.crc32(data)==0x8a2a4539
 return data
checked_payload(candidate)
assert len(image.read_bytes())==46926148 and zlib.crc32(image.read_bytes())==0x7ab0f2cf
assert hashlib.sha256(firm.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af' and zlib.crc32(firm.read_bytes())==0xa9438ca7
mani=(package/'manifest.json').read_bytes()
assert hashlib.sha256(mani).hexdigest()=='a1e86ee1a9f88d2cbc21e77927fa1288892ac9a4255a7ff50e69ca8aeb55d927'
assert json.loads(mani)['target']=='/opt/e850-isp-32dcebb7-25a25ef3'
alt='/boot/e850-isp-vblank-1517cafd/'
assert alt=='/boot/e850-isp-vblank-1517cafd/'
def replace_one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
loader=inspect.getsource(ns['i2c_loaded'])
loader=replace_one(loader,'    for addr,name,n,crc in files:',"""    need(pair=='ports' and lan_supply and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'a9438ca7'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'f004e89e')), 'scoped boot inputs')
    files=files[:2]+((0x8c300000,'trial-initramfs.cpio.gz',2764600,'8a2a4539'),)
    for addr,name,n,crc in files:""")
loader=replace_one(loader,"        text=a.command(fd,f'ext4load", """        if name=='trial-initramfs.cpio.gz':path='"""+alt+"""'+name
        text=a.command(fd,f'ext4load""")
loader=replace_one(loader,"        a.note('LAN9514_RAM_FDT_READBACK_PASS' if lan_supply else 'ITMON_PEER_CRC_AND_FDT_PASS '+pair)\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","        a.note('ISP_MODULES_BOOT_CRC_AND_FDT_PASS')\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'")
exec(loader,g)
assert g['i2c_loaded'].__globals__['lan_supply_edit'] is g['lan_supply_edit']
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
trial=(Path.home()/'.local/share/e850-evidence/e850-fit-boot-oquzep4j/session.log').read_bytes()
assert hashlib.sha256(trial).hexdigest()=='973b5119c84d3f73adab1a81ae2e9a79dca48715231f1d490bfa12a8dd9794a4'
text=trial.decode(errors='replace').replace('\r','')
parts=text.split('[HOST] U-Boot: ')[1:]
first=next(i for i,v in enumerate(parts) if v.startswith('ext4load mmc 0:18 80000000 '))
last=max(i for i,v in enumerate(parts[first:],first) if v.startswith('fdt header\n'))
records=parts[first:last+1]
old='/boot/e850-ov-ready-30f86673/'
active='/boot/e850-r3-tmu-trial/'
assert sum(s.startswith('ext4load') and old in s for s in records)==2
# Remap only the explicit trial file, its count, its CRC range and the active DTB path.
def mapped(s):
 assert 'saveenv' not in s.split('\n')[0]
 if s.startswith('ext4load mmc 0:18 8c300000 '):
  return s.replace(old,alt)
 if s.startswith('crc32 8c300000 '):
  return s.replace('f004e89e','8a2a4539')
 return s
assert sum(r.count('f004e89e') for r in records)==1
records=[mapped(s) for s in records]
assert 'f004e89e' not in ''.join(records) and sum(r.count('8a2a4539') for r in records)==1
assert max(len(s.split('\n')[0]) for s in records)<1024
key=re.match(r"setenv r([0-9a-f]{4})0 '",records[6])[1]
from unittest.mock import patch
def replay(rows):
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
replay(records)
print('RAM_REPLAY',len(records),flush=True)
for crc in ('7ab0f2cf','a9438ca7','8a2a4539'):
 assert sum(s.count(crc) for s in records)==1
 try:replay([s.replace(crc,'8a763079') for s in records])
 except RuntimeError as ex:assert 'CRC/range mismatch' in str(ex)
 else:raise AssertionError('CRC mismatch')
for a1,b1 in [('2764600 bytes read','2848121 bytes read'),('8c5a2f37','8c5a2f38'),(alt,'/boot/bad-input/')]:
 failrows=[s.replace(a1,b1) for s in records]
 assert failrows!=records
 try:replay(failrows)
 except (RuntimeError,AssertionError):pass
 else:raise AssertionError('incorrect boot source, size or range')
print('REJECT 6/6')
DRY
```

### 검증된 별도 30 fps 경로의 정상 재시작과 FTDI 단발 선택

WSL Ubuntu · SHA256 `ec56ac5332a974cd75e510b3d52cbb7d904fc0f3b23d4f37196a8f09e002b399`

```bash
set -eu
umask 077
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import hashlib,re,sys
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
import zlib,json
private=Path.home()/'.local/share/e850-evidence'
package=private/'e850-isp-package-a7tbgkbh'
candidate=private/'e850-isp-vblank-kh48ijec/candidate/trial-initramfs.cpio.gz'
firm=private/'e850-early-pair-ct54k0_e/candidate/ov5647.dtb'
image=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
def checked_payload(candidate):
 data=candidate.read_bytes()
 assert candidate.resolve()==candidate and len(data)==2764600
 assert hashlib.sha256(data).hexdigest()=='1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053' and zlib.crc32(data)==0x8a2a4539
 return data
checked_payload(candidate)
assert len(image.read_bytes())==46926148 and zlib.crc32(image.read_bytes())==0x7ab0f2cf
assert hashlib.sha256(firm.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af' and zlib.crc32(firm.read_bytes())==0xa9438ca7
mani=(package/'manifest.json').read_bytes()
assert hashlib.sha256(mani).hexdigest()=='a1e86ee1a9f88d2cbc21e77927fa1288892ac9a4255a7ff50e69ca8aeb55d927'
assert json.loads(mani)['target']=='/opt/e850-isp-32dcebb7-25a25ef3'
alt='/boot/e850-isp-vblank-1517cafd/'
assert alt=='/boot/e850-isp-vblank-1517cafd/'
def replace_one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
loader=inspect.getsource(ns['i2c_loaded'])
loader=replace_one(loader,'    for addr,name,n,crc in files:',"""    need(pair=='ports' and lan_supply and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'a9438ca7'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'f004e89e')), 'scoped boot inputs')
    files=files[:2]+((0x8c300000,'trial-initramfs.cpio.gz',2764600,'8a2a4539'),)
    for addr,name,n,crc in files:""")
loader=replace_one(loader,"        text=a.command(fd,f'ext4load", """        if name=='trial-initramfs.cpio.gz':path='"""+alt+"""'+name
        text=a.command(fd,f'ext4load""")
loader=replace_one(loader,"        a.note('LAN9514_RAM_FDT_READBACK_PASS' if lan_supply else 'ITMON_PEER_CRC_AND_FDT_PASS '+pair)\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","        a.note('ISP_MODULES_BOOT_CRC_AND_FDT_PASS')\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'")
exec(loader,g)
assert g['i2c_loaded'].__globals__['lan_supply_edit'] is g['lan_supply_edit']
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
import tempfile,contextlib,os,zipfile,subprocess as sp,time
from unittest.mock import patch
entry=ns['acm_external_start']
base_image=private/'e850-early-ov-edrqir5b/trial-initramfs.cpio.gz'
assert hashlib.sha256(base_image.read_bytes()).hexdigest()=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
assert zlib.crc32(base_image.read_bytes())==0x8a763079
g['acm_payload']=checked_payload
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-once-'))
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def observed(data):
 if known_frames(data):return True
 if not data.endswith(b'\r\n'):return False
 history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
 assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'
 for line in data.splitlines(keepends=True):
  x=re.fullmatch(rb'\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] (wlbt: slsi_rx_debug: WF_FW_INFO: \|cpu PHY\|id 0x203C\|arg 0x00000003\|count 1\|timestamp) +\d+\|\r\n',line)
  if not x or history.count(b';'+x[1])<2:return False
 return bool(data)
sample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()
assert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'
frame=sample.split(b'recovery\n',1)[1]
assert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\r\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])
g['quiet_check']=quiet_check
exec(f.once(inspect.getsource(entry),"need(log.tell()==quiet,'UART still active before external start')","quiet_check(log,quiet,result,a,fd)"),g)
entry=g['acm_external_start']
wait_start=g['acm_window']
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
assert entry.__globals__['acm_payload'] is checked_payload and g['i2c_loaded'].__globals__ is g
assert 'saveenv' not in loader and 'fdt set' not in lan
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d; test -d /boot/e850-isp-vblank-1517cafd; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+64
 signal('FTDI_READY '+str(limit))
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['i2c_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)'''
compile(body,'controller','exec')
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nextra=[f'test \"$(sha256sum /run/e850-check-b58dd6793558/check.py|cut -c1-64)\" = 93f053c8048d89b62cd661820f858870a49f7239ff64892b61de08ce4314c2d0 && systemd-run --collect --unit=e850-isp-once-96c3959e --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I -B /run/e850-check-b58dd6793558/check.py restart {boot} {limit}']\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\ntry:\n rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nexcept subprocess.TimeoutExpired as exc:\n rc,count=124,len(lines)\n stdout=(exc.stdout or b'').rpartition(b'\\n')[0]+b'\\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\\n'\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
  job=job.replace('extra=[f', 'limit='+str(limit)+'\nextra=[f')
  assert proc.poll() is None and 0<limit<10**8
  result=sp.run(['bash','-c',job],timeout=45)
  print('CONTROL',result.returncode,flush=True)
sys.exit(proc.wait())
OUTER
```

### 18:14 KST 결과

9ee2ba5 배치가 실물에서 끝났다. 17개 이전 오류를 원문으로 확인하고 이후 3315번까지 연속 감시했다. 새 부팅과 원본 폴더를 확인해 시험 구성으로 한 번 재시작한다. e850-platform-obs-b58dd6793558.json SHA256 8e62f094ea2f97ddd1c5db78408cb0010ee52dedb67f3699693e392bfa8540ed. PREBOOT_CHECK_OK 3315 49000. 381408 KiB 여유. 단위·센서 대기·복구본·모듈 21개의 새 선택 확인. WSL에서 실제 U-Boot 입력 65건 재생과 크기·주소·경로 또는 CRC 불일치 6건 거부, 실물 RAM 검사기 해시 대조와 제어 명령 길이·구문 확인. U-Boot 저장 환경과 기존 부팅 폴더 유지. 전환은 실제 FTDI 수신·카메라 정지·저장장치·온도 재확인 후에만 허용한다.

### 부팅 기록과 실제 모듈·서비스 및 PC 상태

WSL Ubuntu · SHA256 `faf7724875ba5948e07319afea23b5fba4da4def0b2471e79b5ffdab00d6a964`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/python3 -I - "$HOME/.local/share/e850-evidence/e850-isp-once-1x8xl06r" <<'PY'
import sys,pathlib,hashlib
p=pathlib.Path(sys.argv[1])
assert p.resolve()==p and p.is_dir() and p.stat().st_uid==0
for q in sorted(p.iterdir()):
 if q.is_file() and not q.is_symlink() and q.stat().st_size<16777216:
  print(q.name,q.stat().st_size,hashlib.sha256(q.read_bytes()).hexdigest())
PY
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64);echo OBS=STARTSHA:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64);echo OBS=SYSTEM:$(systemctl is-system-running || true):$(wc -l </proc/modules):$(cut -d. -f1 /proc/uptime);echo OBS=P24:$(cat /sys/fs/ext4/mmcblk0p24/errors_count):$(df -k /boot|tail -1|awk '{print $4}');echo OBS=EXT4:$(dmesg|grep -ci 'EXT4-fs.*recovery complete'||true)","for p in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py /opt/e850-camera/e850-camera.py /opt/e850-isp/e850-isp.py /sys/module/ems/notes/.note.gnu.build-id /sys/module/fimc_is/notes/.note.gnu.build-id /sys/module/is_cis_ov5647/notes/.note.gnu.build-id; do echo OBS=ID:$p:$(sha256sum \"$p\"|cut -c1-64);done","for p in e850-isp@e850 e850-isp-icon@e850 e850-camera@e850 e850-camera-icon@e850 e850-wifi e850-access e850-xfce@e850 e850-platform e850-poweroff.socket;do echo OBS=UNIT:$p:$(systemctl show \"$p\" -p ActiveState -p SubState -p Result --value|tr '\\n' ',');done","for p in 14410000.is_sensor1 14430000.exynos_is;do d=/sys/bus/platform/devices/$p;echo OBS=CAM:$p:$(cat $d/power/runtime_status):$(cat $d/power/runtime_usage);done;echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=CAMERA:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=HEAP:$(stat -c %a.%u.%g /dev/dma_heap/system-uncached);echo OBS=START:$(wc -c </run/e850-platform-startup.kmsg);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)","echo OBS=OV:$(dmesg|grep -ic 'single OV5647 front module'||true);echo OBS=CAL_SKIP:$(dmesg|grep -ic 'not used EEPROM/OTP cal'||true);echo OBS=CAL_FAIL:$(dmesg|grep -icE '(EEPROM|OTP|load_cal|apply_tune_set).*(fail|crc err)'||true);echo OBS=ISP_REQ:$(dmesg|grep -icE 'setfile_ov5647.bin|is_lib.bin|is_rta.bin'||true);echo OBS=DEFER:$(wc -l </sys/kernel/debug/devices_deferred);echo OBS=UART:$(cat /sys/class/tty/console/active|tr ' ' '_');echo OBS=KMSG:$(test -r /dev/kmsg && echo readable || echo unavailable)","p=/run/e850-desktop-e850/workspace/Desktop;for n in OV5647.desktop OV5647-ISP.desktop PowerOff.desktop;do echo OBS=ICON:$n:$(test -x \"$p/$n\" && echo yes || echo no);done;echo OBS=FWDIR:$(cat /sys/module/firmware_class/parameters/path);echo OBS=LISTENER:$(find /run/e850-camera -type s 2>/dev/null|wc -l)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
r=$?
powershell.exe -NoProfile -NonInteractive -Command '
$ErrorActionPreference="Stop"
$ssh = @(Get-Process -Name ssh -ErrorAction SilentlyContinue)
$vnc = @(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
"SSH "+$ssh.Count+" VIEWER "+$vnc.Count
$tcp = @(Get-NetTCPConnection -ErrorAction Stop)
"SSH_UP "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.RemotePort -eq 2222 -and $_.State -eq "Established"}).Count
"TUNNEL "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.LocalAddress -eq "127.0.0.1" -and $_.LocalPort -eq 15990 -and $_.State -eq "Listen"}).Count
"VIEW "+@($tcp|Where-Object {$vnc.Id -contains $_.OwningProcess -and $_.RemoteAddress -eq "127.0.0.1" -and $_.RemotePort -eq 15990 -and $_.State -eq "Established"}).Count
'
exit "$r"
```

### 18:18 KST 결과

759f010의 ISP 전용 30 fps 후보로 단발 부팅했다. 실제 모듈·서비스와 PC 원격 상태를 확인하고 ISP → RAW 전환을 검증한다. FTDI e850-isp-once-1x8xl06r, 제어 e850-platform-obs-7bc8b2ef7fc5.json SHA256 2be539eef73276a2910d32144f9333ac4afa0a6735fd6c6ab30d425592d9ffb2. FTDI_READY 2288, CONTROL 0, FRESH_PROMPT, THREE_CRC_FDT_OK, KERNEL_ACM_ORDER_OK. 영구 부팅 구성 변경이나 촬영 판정은 아직 없다. 다음 확인은 이전 부팅과 다른 boot ID 및 대상 파일로 한정한다.

### 같은 부팅에서 독립적으로 무선 기동 실패 구분

WSL Ubuntu · SHA256 `0dad52eb04f8b8e5e866a306bf2e0b6da078d54a2162bad527c25c48a7da0049`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for n in e850-wifi e850-access wpa_supplicant@wlan0 systemd-networkd e850-remote-dns e850-tailscaled;do echo OBS=U:$n:$(systemctl show $n -p ActiveState,Result,ExecMainStatus --value|tr '\\n' ',');done;echo OBS=NET:$(cat /sys/class/net/wlan0/operstate):$(ip -4 -o addr show dev wlan0|wc -l);echo OBS=EPOCH:$(date +%s);echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=WLAN:$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -c1-64)","journalctl -b -u e850-wifi -o cat --no-pager|grep -E '^(WLAN_|Traceback|RuntimeError:|OSError:)'|tr -c '[:alnum:].:/_= ,@+\\n-' '_'|tr ' ' '_'|cut -c1-220|tail -14|sed 's/^/OBS=W:/' ;systemctl --failed --no-legend --no-pager --plain|awk '{print \"OBS=FAILED:\"$1}';echo OBS=DROP:$(systemctl show e850-wifi -p DropInPaths --value|tr ' ' ,);echo OBS=WPA:$(wpa_cli -i wlan0 status 2>/dev/null|sed -n 's/^wpa_state=//p')"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 18:19 KST 결과

30 fps 후보 부팅 7bbac878에서 7개 실행 파일·모듈 식별값과 ISP·Xfce·아이콘 3개를 확인했다. e850-wifi 기동 실패로 PC 터널이 없어 COM12로 해당 서비스 상태를 확인한다. FTDI session.log 151344 B cb762978ec6c1c8b3640cb21ebc79256bbf06f6b74bbc1a6ca9aa2693a660dc9, progress.log 4371 B f95f3cd899ccca78a6a3a44abf1d453381fd17afef01afda69c74d2f2104843f. e850-platform-obs-d68b97fd6d69.json f2b8733908e6ac3f0ffded15583bdfe50248356b5c423d7b4e3be6858fde3db7. 77개 적재, deferred 0, DVFS 1, 센서와 IS suspended 0, 41/40/39°C, ext4 0, p24 381480 KiB 여유, e850-access inactive, PC SSH·VNC 0. 기존 단독 RAW 서비스는 소유권 분리로 exec-condition이다. 사용자 조작이나 재부팅 없이 기동 실패 지점을 확인한다.

### 실패로 판정된 seq 2162와 인접 기록 및 이전 단계의 무선 상태

WSL Ubuntu · SHA256 `0f9936abeed8a40a38add24ee559fc27a0921c8d7f0852529e76fe84fbf624bd`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","python3 -IB -c 'exec(\"import os,re,hashlib\\nfd=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nfor _ in range(12000):\\n try:b=os.read(fd,8192)\\n except BlockingIOError:break\\n i=int(b.split(b\\\",\\\")[1])\\n if i==2162 or i==0:print(\\\"OBS=EV:\\\",i,hashlib.sha256(b).hexdigest(),sep=\\\":\\\")\\n if i in range(2160,2166):\\n  s=re.sub(r\\\"([a-fA-F0-9]{2}:){5}[a-fA-F0-9]{2}|([^ ]*(?:ssid|passw|identity)\\\\S*)\\\",\\\"private\\\",b.decode(errors=\\\"replace\\\").strip(),flags=re.I)\\n  print(\\\"OBS=MSG:\\\"+re.sub(\\\"[^0-9a-zA-Z./+=_:@,-]\\\",\\\"_\\\",s)[:245])\\n if i>2165:break\")'","echo OBS=IF:$(cat /sys/class/net/wlan0/flags):$(cat /sys/class/net/wlan0/operstate);echo OBS=SC:$(cat /sys/module/scsc_mx/parameters/disable_recovery_handling);echo OBS=NV:$(cat /proc/sys/kernel/tainted):$(wc -l </proc/modules);echo OBS=WK:$(cat /sys/class/net/wlan0/ifindex);echo OBS=HS:$(sha256sum /etc/systemd/system/e850-wifi.service.d/20-verified-init.conf|cut -c1-64);echo OBS=SYS:$(systemctl show e850-wifi -p RemainAfterExit,Type --value|tr '\\n' ,)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 18:20 KST 결과

이번 부팅의 Wi-Fi는 인증 전에 WLAN_BOOT_STOP kernel fault signature at seq 2162로 중단됐다. 해당 커널 이벤트로 공통 장애 여부와 이미 적재된 모듈을 유지할 복구 방법을 구분한다. COM12 e850-platform-obs-fd11da86a820.json b4accb5ad89951fa415dc44cf9548889c70092988cf4cbd22f293f4eb15e391a. 07632eaf… 실행 파일, before_phy 최대 57°C, 1225번 초기 MMC 검토 후 2162번 중단, wlan0 down, supplicant·원격 의존 서비스 미실행. 이미 모듈을 올린 단계를 그대로 다시 실행하지 않는다.

### 대조할 PHY 준비 시각·네트워크 소유자와 직접 읽기

WSL Ubuntu · SHA256 `e103dcd0d5cd3cef220d18d737fb8f23e6623b6c193e24b3bf71a1a2f4b6c31f`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","journalctl -b --no-pager -o short-monotonic -u systemd-networkd -u e850-wifi|grep -E 'wlan0: (Link UP|Configuring with|Gained|Link DOWN)|WLAN_(THERMAL.*zone=G3D|BOOT_STOP|MMC_PENDING|KMSG_)'|sed -E 's/\\].*(wlan0: |WLAN_)/] \\1/'|tr -c 'a-zA-Z0-9:=./,@+_\\n-' '_'|cut -c1-132|sed 's/^/OBS=WHEN:/' ;echo OBS=VER:$(systemctl --version|head -1|awk '{print $2}');echo OBS=RULE:$(sha256sum /etc/systemd/network/20-wlan0.network|cut -c1-64);echo OBS=DROP:$(ls /etc/systemd/network/20-wlan0.network.d|tr '\\n' ,);echo OBS=RUN:$(test ! -e /run/systemd/system/e850-wifi.service.d && echo clean||echo exists)","test \"$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -c1-64)\" = 07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074;python3 -IB -c 'import runpy;g=runpy.run_path(\"/usr/local/libexec/e850-wlan-boot.py\");g[\"verify_storage_progress\"]();print(\"OBS=MMC:direct4096_ok\");print(\"OBS=LOADED:\"+str(set(g[\"MODULES\"])<=g[\"live_modules\"]()))';echo OBS=CONNECTED:$(iw dev wlan0 link|grep -cx 'Not connected.'||true)","echo OBS=SOURCE:$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -c1-64)","echo OBS=INDEX:$(stat -c %s /run/e850-platform-startup.kmsg);echo OBS=EXTRA:$(systemctl show e850-wifi -p ExecStartPost --value|grep -Fc wpa_supplicant@wlan0);echo OBS=COUNTER:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LATE:$(journalctl -k -b -o cat --no-pager|grep -Fc 'Unexpected interrupt latency');echo OBS=MC:$(journalctl -k -b -o cat --no-pager|grep -Eic 'I/O error|EXT4-fs (error|warning)|JBD2:.*(error|abort)|(mmc0:|mmcblk0:|12100000.dwmmc0:).*(timeout|timed out|crc error|error -[0-9]+)'||true);echo OBS=PHY:$(iw phy \"$(basename \"$(readlink -f /sys/class/net/wlan0/phy80211)\")\" info|grep -Fc '2412 MHz [1] (20.0 dBm)'||true)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 18:22 KST 결과

2162번은 WLBT DBUS_BAAW begin과 end 사이의 dwmmc0 IRQ 지연이다. wlan0가 UP 상태가 된 시각과 실제 저장 진행을 검사한다. e850-platform-obs-385d08c7b178.json 8b316555eb2daf82acac576a41d8d7911c9f9db3439c8472c5aa6794cb1b3076. 원문 SHA256 c96da241915495f8b3a79dc3ea8a32a841f8aef13affbba00eb2733610915feb 재구성 일치, 기존 pending_irq_record=True, IF 0x1003, PHY 미인증. before_phy 1회만 기록됐다. 기존 검증기 자체 파일의 첫 4096 B 직접 읽기와 블록 읽기 카운터 증가·ext4 결함을 함께 검사한다. 사전 길이 검사에서 초과 명령을 분리했다.

### 이전 설치본의 실제 PHY 확인 코드·사건 바이트와 음성 대조

WSL Ubuntu · SHA256 `fab57453df37200a58cc6c272cbf88ceffe58501ca9f399b032880367ff841b4`

```bash
python3 -I - <<'PY'
import pathlib,hashlib,runpy,ast,re
from unittest.mock import patch
from pathlib import Path as P
src="import os,hashlib,re,runpy,subprocess as s,sys,stat,time,contextlib,traceback\nfrom pathlib import Path as P\nos.umask(0o077)\ndef need(t,m):\n if not t:raise RuntimeError(m)\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef out(*a,timeout=7):return s.check_output(a,text=True,timeout=timeout).strip()\ndef state(unit):return out('systemctl','show',unit,'-p','ActiveState','--value')\ndef read(p):return P(p).read_text().strip()\ndef source(p,h):\n need(p.resolve(strict=True)==p and p.lstat().st_uid==0 and not p.lstat().st_mode&0o022 and sha(p.read_bytes())==h,p.name)\n return runpy.run_path(str(p))\nboot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'\nwpath=P('/usr/local/libexec/e850-wlan-boot.py')\nwhash='07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074'\ndef basic():\n need(os.geteuid()==0 and os.getppid()==1 and sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','device')\n w=source(wpath,whash)\n need(os.uname().release==w['RELEASE'] and read('/sys/devices/system/cpu/online')=='0-7' and read('/proc/sys/kernel/tainted')=='12288','platform')\n need(w['root_healthy']() and w['temperature']()<76000,'safety')\n return w\n\nwunit='e850-wifi.service'\nwpau='wpa_supplicant@wlan0.service'\nbase=P('/etc/systemd/system/e850-wifi.service.d/20-verified-init.conf')\ndef confirm(w):\n iface=P('/sys/class/net/wlan0')\n need(set(w['MODULES']) <= w['live_modules']() and 'scsc_bt' not in w['live_modules'](),'WLAN modules')\n for name,(d,h) in w['MODULES'].items():\n  p=P('/lib/modules',w['RELEASE'],d,name+'.ko')\n  need(w['file_mode'](p,0o644) and sha(p.read_bytes())==h,'module '+name)\n need(int(read(iface/'flags'),16)&1 and read('/sys/module/scsc_mx/parameters/disable_recovery_handling')=='1','radio')\n need(state(wpau)=='inactive' and state('systemd-networkd')=='active' and out('/usr/sbin/iw','dev','wlan0','link')=='Not connected.','auth state')\n need(w['file_mode'](P('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf'),0o600),'profile')\n need(sha(P('/etc/systemd/network/20-wlan0.network').read_bytes())==w['DHCP_SHA'],'dhcp')\n w['firmware']()\n previous=P('/run/e850-platform-startup.kmsg').read_bytes()\n need(sha(previous)=='610347752e1068441391d5c80ea6d5c6ff4c4a3016465bd4a61893a3ae16c04f','original history')\n c=source(P('/opt/e850-camera/e850-camera.py'),'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9')\n with contextlib.ExitStack() as scope:\n  class Watch(c['Monitor']):\n   def drain(self,collect=False,archive=None):return super().drain(collect,archive)\n   def inspect(self,b,collect):\n    super().inspect(b,collect)\n    m=b.partition(b';')[2]\n    need(not w['STORAGE_FAULT'].search(m),'storage '+str(self.last))\n    if w['FAULT'].search(m):\n     need(w['pending_irq_record'](b),'fault '+str(self.last))\n     if self.last==1225:need(previous.startswith(self.saved+b) and w['early_storage_event'](b,bytes(self.saved),previous),'startup')\n     else:need(self.last==2162 and sha(b)=='c96da241915495f8b3a79dc3ea8a32a841f8aef13affbba00eb2733610915feb','unverified IRQ')\n     self.faults.append(self.last)\n    self.saved.extend(b)\n  mon=Watch(c['descriptor'](scope,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\n  mon.saved=bytearray();mon.faults=[]\n  mon.attach()\n  need(mon.faults==[1225,2162] and mon.last>2165 and mon.saved.startswith(previous),'event set')\n  mon.live_latency=2162\n  tail=\"def finish(iface,monitor):\\n controls = list(Path('/proc/driver').glob('mxman_ctrl*/mx_panic'))\\n require(len(controls) == 1 and file_mode(controls[0], 0o600), 'firmware panic control mode differs')\\n reg = command(['/usr/sbin/iw', 'reg', 'get'], monitor)\\n require('country 00: DFS-UNSET' in reg and '(2402 - 2472 @ 40), (N/A, 20), (N/A)' in reg,\\n         'WLAN regulatory policy differs')\\n phy = (iface / 'phy80211').resolve(strict=True).name\\n require(re.fullmatch(r'phy[0-9]+', phy), 'WLAN PHY identity differs')\\n channels = command(['/usr/sbin/iw', 'phy', phy, 'info'], monitor)\\n enabled = [row.strip() for row in channels.splitlines() if '2412 MHz' in row]\\n require(len(enabled) == 1 and re.fullmatch(r'\\\\* 2412 MHz \\\\[1\\\\] \\\\(20\\\\.0 dBm\\\\)', enabled[0]),\\n         'Saved profile frequency unavailable')\\n temperature('after_phy')\\n monitor.drain()\\n if monitor.live_latency is not None:\\n     # Command completion and PHY/regulatory checks above must also pass.\\n     # Any repeat, storage error or stream gap remains fatal.\\n     monitor.wlbt_starting = False\\n     monitor.drain()\\n     verify_storage_progress()\\n     time.sleep(.25)\\n     monitor.drain()\\n     require(root_healthy(), 'root changed after direct read')\\n     temperature('after_storage')\\n     print(f'WLAN_MMC_READBACK_OK seq={monitor.live_latency}', file=sys.stderr)\\n\"\n  ns=dict(w)\n  exec(compile(tail,'original-phy-checks','exec'),ns)\n  ns['finish'](iface,mon)\n  mon.drain(False)\n  path=P(__file__).with_name('live.kmsg')\n  with path.open('xb') as f:f.write(mon.saved)\n  print('STAGE_WLAN_OK',mon.last,mon.peak,sha(mon.saved),flush=True)\ndef parent():\n w=basic()\n need(sys.argv[2]==boot and sys.argv[1]=='check' and time.monotonic()+30<float(sys.argv[3]),'args')\n need(state(wunit)=='failed' and state(wpau)=='inactive' and state('e850-access')=='inactive','original state')\n path=P(__file__)\n need(re.fullmatch('/run/e850-check-[0-9a-f]{12}/check.py',str(path)) and path.resolve()==path and path.stat().st_uid==0 and path.parent.stat().st_mode&0o777==0o700,'location')\n def drops():return out('systemctl','show',wunit,'-p','DropInPaths','--value').split()\n need(drops()==[str(base)] and sha(base.read_bytes())=='73d6e2fe50d00d5d2f58aa5286bb1f10f1aad28d28e341e5999e05e8631a0f5c','binding')\n need('WLAN_BOOT_STOP kernel fault signature at seq 2162' in out('journalctl','-b','-u',wunit,'--no-pager','-o','cat').splitlines(),'reason')\n d=P('/run/systemd/system/e850-wifi.service.d')\n conf=d/'90-continue.conf'\n payload='[Service]\\nExecStart=\\nExecStart=/usr/bin/python3 -IB '+str(path)+' live '+boot+'\\n'\n d.mkdir(0o755)\n try:\n  with conf.open('x') as f:f.write(payload)\n  out('systemctl','daemon-reload',timeout=14)\n  need(drops()==[str(base),str(conf)],'runtime binding')\n  cmd=out('systemctl','show',wunit,'-p','ExecStart','--value')\n  need(cmd.count('argv[]=')==1 and str(path)+' live '+boot in cmd and 'e850-wlan-boot.py' not in cmd,'binding')\n  out('systemctl','start',wunit,timeout=30)\n  need(state(wunit)=='active','phy validation')\n finally:\n  if conf.exists() and conf.read_text()==payload:conf.unlink()\n  d.rmdir()\n  out('systemctl','daemon-reload',timeout=14)\n need(drops()==[str(base)] and state(wunit)=='active' and str(wpath) in out('systemctl','show',wunit,'-p','ExecStart','--value'),'restoration')\n need((path.parent/'live.kmsg').stat().st_size>160153,'boot proof')\n out('systemctl','--no-block','start','e850-access.service')\n print('STAGE_NETWORK_WAIT',flush=True)\n for _ in range(40):\n  w['temperature']()\n  if state('e850-access')=='active':break\n  time.sleep(.5)\n print('PREBOOT_CHECK_OK',state(wunit),state(wpau),state('e850-access'),sha((path.parent/'live.kmsg').read_bytes()),flush=True)\n print('RESULT_OK',flush=True)\nif __name__=='__main__':\n try:\n  if sys.argv[1:] == ['live',boot]:confirm(basic())\n  else:parent()\n except Exception as exc:\n  print('TRIAL_STOP',type(exc).__name__,'.'.join(str(x.lineno) for x in traceback.extract_tb(exc.__traceback__)),str(exc)[:90] if isinstance(exc,RuntimeError) else '-',flush=True)\n  raise"
assert hashlib.sha256(src.encode()).hexdigest()=='db1fc0bd568ae308d3a7a29dc0d3b8f65ba5e3c5c4853c89433ad62acca2635c'
t={}
exec(compile(src,'w','exec'),t)
path=P.home()/'.local/share/e850-evidence/e850-fcq-pair-0_t1vhii/prior.py'
assert t['sha'](path.read_bytes())==t['whash']
w=runpy.run_path(str(path))
tree=ast.parse(src)
tail=next(n.value.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(getattr(a,'id','')=='tail' for a in n.targets))
assert '\n'.join('   '+x for x in tail.splitlines()[1:]) in path.read_text()
exec(compile(tail,'phy','exec'),w)
b=b'4,2162,33166217,-;'+w['LATENCY']+b'\n SUBSYSTEM=platform\n DEVICE=+platform:12100000.dwmmc0\n'
assert t['sha'](b) in src and w['pending_irq_record'](b)
for bad in (b.replace(b'2162',b'2163'),b.replace(b'12100000',b'12110000'),b.replace(b'latency',b'latency timeout'),b[:-2]):
 assert not(w['pending_irq_record'](bad) and t['sha'](bad) in src)
assert w['STORAGE_FAULT'].search(b'mmc0: data CRC error')
assert "systemctl','start',wunit" in src and src.index("out('systemctl','start',wunit")<src.index("out('systemctl','--no-block','start','e850-access.service")
assert 'ip\', \'link' not in src and 'insmod' not in src and 'reset-failed' not in src
assert t['confirm'].__globals__ is t and t['parent'].__globals__ is t
print('RESUME_OK exact PHY tail, IRQ digest + 4 variants, CRC rejection, service binding')
PY
```

### 동일 부팅에서 이미 켜진 WLAN을 검증한 뒤 기존 인증·터널 서비스로 복귀

WSL Ubuntu · SHA256 `44f914fe2381a608a6c886e1458229bd8e27ab2ec961ea119c7c9be272704bef`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
def digest(b):return hashlib.sha256(b).hexdigest()
pr="import os,hashlib,re,runpy,subprocess as s,sys,stat,time,contextlib,traceback\nfrom pathlib import Path as P\nos.umask(0o077)\ndef need(t,m):\n if not t:raise RuntimeError(m)\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef out(*a,timeout=7):return s.check_output(a,text=True,timeout=timeout).strip()\ndef state(unit):return out('systemctl','show',unit,'-p','ActiveState','--value')\ndef read(p):return P(p).read_text().strip()\ndef source(p,h):\n need(p.resolve(strict=True)==p and p.lstat().st_uid==0 and not p.lstat().st_mode&0o022 and sha(p.read_bytes())==h,p.name)\n return runpy.run_path(str(p))\nboot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'\nwpath=P('/usr/local/libexec/e850-wlan-boot.py')\nwhash='07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074'\ndef basic():\n need(os.geteuid()==0 and os.getppid()==1 and sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','device')\n w=source(wpath,whash)\n need(os.uname().release==w['RELEASE'] and read('/sys/devices/system/cpu/online')=='0-7' and read('/proc/sys/kernel/tainted')=='12288','platform')\n need(w['root_healthy']() and w['temperature']()<76000,'safety')\n return w\n\nwunit='e850-wifi.service'\nwpau='wpa_supplicant@wlan0.service'\nbase=P('/etc/systemd/system/e850-wifi.service.d/20-verified-init.conf')\ndef confirm(w):\n iface=P('/sys/class/net/wlan0')\n need(set(w['MODULES']) <= w['live_modules']() and 'scsc_bt' not in w['live_modules'](),'WLAN modules')\n for name,(d,h) in w['MODULES'].items():\n  p=P('/lib/modules',w['RELEASE'],d,name+'.ko')\n  need(w['file_mode'](p,0o644) and sha(p.read_bytes())==h,'module '+name)\n need(int(read(iface/'flags'),16)&1 and read('/sys/module/scsc_mx/parameters/disable_recovery_handling')=='1','radio')\n need(state(wpau)=='inactive' and state('systemd-networkd')=='active' and out('/usr/sbin/iw','dev','wlan0','link')=='Not connected.','auth state')\n need(w['file_mode'](P('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf'),0o600),'profile')\n need(sha(P('/etc/systemd/network/20-wlan0.network').read_bytes())==w['DHCP_SHA'],'dhcp')\n w['firmware']()\n previous=P('/run/e850-platform-startup.kmsg').read_bytes()\n need(sha(previous)=='610347752e1068441391d5c80ea6d5c6ff4c4a3016465bd4a61893a3ae16c04f','original history')\n c=source(P('/opt/e850-camera/e850-camera.py'),'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9')\n with contextlib.ExitStack() as scope:\n  class Watch(c['Monitor']):\n   def drain(self,collect=False,archive=None):return super().drain(collect,archive)\n   def inspect(self,b,collect):\n    super().inspect(b,collect)\n    m=b.partition(b';')[2]\n    need(not w['STORAGE_FAULT'].search(m),'storage '+str(self.last))\n    if w['FAULT'].search(m):\n     need(w['pending_irq_record'](b),'fault '+str(self.last))\n     if self.last==1225:need(previous.startswith(self.saved+b) and w['early_storage_event'](b,bytes(self.saved),previous),'startup')\n     else:need(self.last==2162 and sha(b)=='c96da241915495f8b3a79dc3ea8a32a841f8aef13affbba00eb2733610915feb','unverified IRQ')\n     self.faults.append(self.last)\n    self.saved.extend(b)\n  mon=Watch(c['descriptor'](scope,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\n  mon.saved=bytearray();mon.faults=[]\n  mon.attach()\n  need(mon.faults==[1225,2162] and mon.last>2165 and mon.saved.startswith(previous),'event set')\n  mon.live_latency=2162\n  tail=\"def finish(iface,monitor):\\n controls = list(Path('/proc/driver').glob('mxman_ctrl*/mx_panic'))\\n require(len(controls) == 1 and file_mode(controls[0], 0o600), 'firmware panic control mode differs')\\n reg = command(['/usr/sbin/iw', 'reg', 'get'], monitor)\\n require('country 00: DFS-UNSET' in reg and '(2402 - 2472 @ 40), (N/A, 20), (N/A)' in reg,\\n         'WLAN regulatory policy differs')\\n phy = (iface / 'phy80211').resolve(strict=True).name\\n require(re.fullmatch(r'phy[0-9]+', phy), 'WLAN PHY identity differs')\\n channels = command(['/usr/sbin/iw', 'phy', phy, 'info'], monitor)\\n enabled = [row.strip() for row in channels.splitlines() if '2412 MHz' in row]\\n require(len(enabled) == 1 and re.fullmatch(r'\\\\* 2412 MHz \\\\[1\\\\] \\\\(20\\\\.0 dBm\\\\)', enabled[0]),\\n         'Saved profile frequency unavailable')\\n temperature('after_phy')\\n monitor.drain()\\n if monitor.live_latency is not None:\\n     # Command completion and PHY/regulatory checks above must also pass.\\n     # Any repeat, storage error or stream gap remains fatal.\\n     monitor.wlbt_starting = False\\n     monitor.drain()\\n     verify_storage_progress()\\n     time.sleep(.25)\\n     monitor.drain()\\n     require(root_healthy(), 'root changed after direct read')\\n     temperature('after_storage')\\n     print(f'WLAN_MMC_READBACK_OK seq={monitor.live_latency}', file=sys.stderr)\\n\"\n  ns=dict(w)\n  exec(compile(tail,'original-phy-checks','exec'),ns)\n  ns['finish'](iface,mon)\n  mon.drain(False)\n  path=P(__file__).with_name('live.kmsg')\n  with path.open('xb') as f:f.write(mon.saved)\n  print('STAGE_WLAN_OK',mon.last,mon.peak,sha(mon.saved),flush=True)\ndef parent():\n w=basic()\n need(sys.argv[2]==boot and sys.argv[1]=='check' and time.monotonic()+30<float(sys.argv[3]),'args')\n need(state(wunit)=='failed' and state(wpau)=='inactive' and state('e850-access')=='inactive','original state')\n path=P(__file__)\n need(re.fullmatch('/run/e850-check-[0-9a-f]{12}/check.py',str(path)) and path.resolve()==path and path.stat().st_uid==0 and path.parent.stat().st_mode&0o777==0o700,'location')\n def drops():return out('systemctl','show',wunit,'-p','DropInPaths','--value').split()\n need(drops()==[str(base)] and sha(base.read_bytes())=='73d6e2fe50d00d5d2f58aa5286bb1f10f1aad28d28e341e5999e05e8631a0f5c','binding')\n need('WLAN_BOOT_STOP kernel fault signature at seq 2162' in out('journalctl','-b','-u',wunit,'--no-pager','-o','cat').splitlines(),'reason')\n d=P('/run/systemd/system/e850-wifi.service.d')\n conf=d/'90-continue.conf'\n payload='[Service]\\nExecStart=\\nExecStart=/usr/bin/python3 -IB '+str(path)+' live '+boot+'\\n'\n d.mkdir(0o755)\n try:\n  with conf.open('x') as f:f.write(payload)\n  out('systemctl','daemon-reload',timeout=14)\n  need(drops()==[str(base),str(conf)],'runtime binding')\n  cmd=out('systemctl','show',wunit,'-p','ExecStart','--value')\n  need(cmd.count('argv[]=')==1 and str(path)+' live '+boot in cmd and 'e850-wlan-boot.py' not in cmd,'binding')\n  out('systemctl','start',wunit,timeout=30)\n  need(state(wunit)=='active','phy validation')\n finally:\n  if conf.exists() and conf.read_text()==payload:conf.unlink()\n  d.rmdir()\n  out('systemctl','daemon-reload',timeout=14)\n need(drops()==[str(base)] and state(wunit)=='active' and str(wpath) in out('systemctl','show',wunit,'-p','ExecStart','--value'),'restoration')\n need((path.parent/'live.kmsg').stat().st_size>160153,'boot proof')\n out('systemctl','--no-block','start','e850-access.service')\n print('STAGE_NETWORK_WAIT',flush=True)\n for _ in range(40):\n  w['temperature']()\n  if state('e850-access')=='active':break\n  time.sleep(.5)\n print('PREBOOT_CHECK_OK',state(wunit),state(wpau),state('e850-access'),sha((path.parent/'live.kmsg').read_bytes()),flush=True)\n print('RESULT_OK',flush=True)\nif __name__=='__main__':\n try:\n  if sys.argv[1:] == ['live',boot]:confirm(basic())\n  else:parent()\n except Exception as exc:\n  print('TRIAL_STOP',type(exc).__name__,'.'.join(str(x.lineno) for x in traceback.extract_tb(exc.__traceback__)),str(exc)[:90] if isinstance(exc,RuntimeError) else '-',flush=True)\n  raise"
assert not any(x in pr for x in ("'systemctl','reboot'","'poweroff'","renameat2","os.system("))
assert not any(x in pr for x in ("'systemctl','poweroff'",'--activate','saveenv','rmmod','insmod'))
compile(pr,'pair-boot','exec')
print('TARGET',len(pr),digest(pr.encode()))
import gzip,base64
raw=pr.encode()
assert digest(raw)=='db1fc0bd568ae308d3a7a29dc0d3b8f65ba5e3c5c4853c89433ad62acca2635c'
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-check-'+token+'/check.py'
job='e850-wifi-check-'+token
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {digest(raw)} && systemd-run --collect -p StandardOutput=append:{src}.log -p StandardError=inherit --unit={job} -p RuntimeMaxSec=120 -p SendSIGKILL=no /usr/bin/python3 -I -B {src} check {boot} $(($(cut -d. -f1 /proc/uptime)+100))')
extra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*9)
extra.append("cat "+src+".log|grep -E '^STAGE_|^ARCHIVED_FAILURES|^TRIAL_STOP|^Temperature|^PREBOOT_CHECK|^RuntimeError|^AssertionError'|tail -22|cut -c1-182|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(if grep -qx RESULT_OK "+src+".log;then echo 0;else echo 1;fi);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
extra.append("journalctl -b -u e850-wifi --no-pager -o cat |grep -E '^(STAGE_|TRIAL_STOP|WLAN_MMC_READBACK_OK|WLAN_BOOT_STOP|RuntimeError)'|tail -6|cut -c1-142|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=UNIT:/';echo OBS=ACT:$(systemctl show e850-wifi wpa_supplicant@wlan0 e850-access -p ActiveState --value|tr '\\n' ,):$(cat /sys/class/net/wlan0/operstate);echo OBS=OVR:$(test ! -e /run/systemd/system/e850-wifi.service.d && echo clean||echo exists)")
print('WLAN_CHECK',token)
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
assert 'RC:0' in res['details'] and any(t.startswith('JOB:PREBOOT_CHECK_OK_') for t in res['details'])
PY
```

### 18:24 KST 결과

기존 networkd가 32.092초에 wlan0 설정을 시작했고 3회 준비 중 1회만 끝났다. WLBT가 이미 기동 중이어서 기존 기동기가 멈췄고 34.700초에 Link UP이 기록됐다. 현재 PHY를 재시작하지 않고 인증과 원격 서비스를 복구한다. e850-platform-obs-fe3c7c362d3c.json 8b5d89c1577c471bc7c78bff61c54a6cf9895e33787255df70c1211657c4cd03. systemd 252, 2개 지연(초기 1225, PHY 2162), 저장 결함 0, 직접 4096 B 일치, 카운터 증가, ext4 오류 0, 모듈 Live와 채널 1·미연결 확인. 관측 시계와 커널 시계의 소수점 차이를 원인으로 단정하지 않는다. R230. 기존 설치본 꼬리 코드 일치, 지연 원문 재구성, 인접 변형 4개·CRC 거부, 23개 최대 963 B. 새 부팅 설정은 아직 변경하지 않는다. 현재 회복은 /run의 단발 ExecStart에서 원래 검증·원문 연속성·저장 진행을 요구하고 원래 ExecStartPost를 통해 인증한다. finally에서 실행 정의를 복원한다.

### 두 Xfce 클라이언트·CSI IRQ·타이밍·오류 전파 대조

WSL Ubuntu · SHA256 `ee433c40940b0cddb594956655c1371e6511b6e1db859970a289365b29abf352`

```bash
python3 -IB - <<'PY'
from unittest.mock import patch
from types import SimpleNamespace as N
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,ast,hashlib,io
src="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-vblank-1517cafd')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-25a25ef3')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\nexpected='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'\noriginal_start='610347752e1068441391d5c80ea6d5c6ff4c4a3016465bd4a61893a3ae16c04f'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"boot-identity.json\":[613,\"c2aba11eeede7b6020d4a51d2b36fdba7d5a667dbdb5eae24dee566a41ec6c6d\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"trial-boot-plan.json\":[1039,\"9dd18fb75617265de890c78028be997122499fc43c28baa80282dce358a26573\"],\"trial-initramfs.cpio.gz\":[2764600,\"1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[19690,\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"257f801585d5a02cfa1182b78b8cd5ed806b6822375cd73b5cb19185ec8ce9bb\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"3c7b0e4f1a14b22d290448084166c3ad618612f64b02541ad97ae1d2e54b25ac\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[39448,\"25a25ef339a19d0ed9eabf6327ea60b94d01c3352bc26762639bda60a8708040\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\",\"/opt/e850-hdmi-init/startup.py\":\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"55b852f77a83aaa42b4bc05e88a614954f3e69c30aa5b8d384855449eaaa958f\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n if is_trial:\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\n need(cmd('systemctl','is-system-running')=='running','system')\n\ndef validate(trial_default=False):\n diskroot()\n live(after)\n ops=load_platform(True)\n checkunits()\n appbase(True)\n prod=module(approot/'e850-isp.py')\n stable(prod.cam,True)\n prod.inputs()\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n dev=P('/').stat().st_dev\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='f89bcbf8a128ff4ad15c69aa152356c474216758a7085059c12ec2c320525f6b','map')\n inventory(active,target if trial_default else hashes,dev)\n inventory(peer,hashes if trial_default else target,dev)\n mapping=prod.routes()\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\n prod.idle_routes(mapping)\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\n for root in (prod.cam.HOME,prod.ISP_HOME):\n  st=(root/'preview.sock').lstat()\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\n return prod,ops\ndef service():\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\n data=dict(l.split('=',1) for l in info.splitlines())\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\n return data['InvocationID']\nimport signal,subprocess as sp\nclientcode=\"from pathlib import Path as P\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\ndef ready():\\n start=time.monotonic()\\n while True:\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\n  if all(p.exists() for p in paths):\\n   for p in paths:\\n    st=p.lstat()\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\n   return\\n  assert time.monotonic()-start<6\\n  time.sleep(.05)\\ndef launch(app,name,h,flag,code,limit):\\n ready()\\n p=P('/opt/e850-'+app)\\n icon=P(os.environ['HOME'])/'Desktop'/name\\n st=icon.lstat()\\n assert stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o700\\n b=icon.read_bytes()\\n assert b==(p/name).read_bytes()\\n assert hashlib.sha256(b).hexdigest()==h\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\n args=shlex.split(line)\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\n assert job.returncode==0\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\nmissed={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ninit=tk.Tk.__init__\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw)\\\\n self.after(29000,self.quit)\\\\ntk.Tk.__init__=safe\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n==1:\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n  window.after(21000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\n if n in (4,90,280):\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\n  window.winfo_pointerxy()\\\\n  b=pixels(panel)\\\\n  samples[n]=b\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\nsys.argv=sys.argv[2:]\\\\ntry:\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\n except SystemExit as e:assert e.code==0\\\\nfinally:\\\\n for n,b in missed.items():\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\nassert len(frames)>=220 and 20_500_000_000<=frames[-1]-frames[0]<24_000_000_000\\\\nassert len(samples)==len(set(samples.values()))==3\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\",33)\\nready()\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\"from pathlib import Path as P\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\nsys.argv=sys.argv[2:]\\\\ntimes=[]\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\ndef notice(self,*a,**kw):\\\\n result=show(self,*a,**kw)\\\\n if kw.get('image'):\\\\n  times.append(time.monotonic_ns())\\\\n  if len(times)==1:\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n   w=self.master\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\n return result\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\nexcept SystemExit as e:assert e.code==0\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\",14)\\nready()\\nprint('CLIENT_RETURNED',flush=True)\"\ndef client(nonce):\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1]=='check' and sys.argv[2]==expected,'args')\n root=P(__file__).parent\n owned(root)\n nonce=root.name[-12:]\n need(re.fullmatch('[a-f0-9]{12}',nonce) and root==P('/run/e850-check-'+nonce),'location')\n prod,ops=validate()\n before=service()\n need(sha(clientcode.encode())=='12f600e09468f1dce721b53ea6d50805bd1abeb1dbcb62cdc30391dcb21fc2e2','client hash')\n def messages():\n  return s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\n prior=messages()\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'listener history')\n with contextlib.ExitStack() as stack:\n  log=stack.enter_context((root/'continuity.kmsg').open('xb',buffering=0))\n  class Watch(prod.Monitor):\n   def inspect(self,record,collect):\n    need(log.write(record)==len(record),'evidence')\n    super().inspect(record,collect)\n  mon=Watch(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\n  mon.attach()\n  initial=mon.last\n  report('STAGE_READY '+str(initial))\n  need(time.monotonic()+40<limit,'deadline')\n  safe()\n  child=client(nonce)\n  try:\n   while child.poll() is None:\n    mon.drain(False)\n    need(time.monotonic()+10<limit,'viewer time')\n    time.sleep(.04)\n   out,_=child.communicate(timeout=2)\n  finally:\n   if child.poll() is None:\n    os.killpg(child.pid,signal.SIGTERM)\n    child.wait(timeout=4)\n  (root/'display.txt').write_bytes(out)\n  for row in out.splitlines():\n   if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',row):report('STAGE_'+row.decode())\n  mon.drain(False)\n  lines=messages()\n  (root/'service.txt').write_bytes(lines)\n  need(lines.startswith(prior) and b'Traceback' not in lines,'service journal')\n  rows=lines[len(prior):].splitlines()\n  for row in rows:\n   if re.fullmatch(rb'(?:ISP_RELEASED|RELEASED|CSI_ROUTED|CAM_REQUEST|CAM_RELEASE|CAMERA_READY) [0-9., \\[\\]]+',row):report('STAGE_'+row.decode())\n  need(child.returncode==0 and b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'viewer')\n  need([r.split()[0] for r in rows if r.startswith((b'ISP_RELEASED ',b'RELEASED ',b'CAMERA_READY '))]==[b'ISP_RELEASED',b'CAMERA_READY',b'RELEASED',b'CAMERA_READY'],'sessions')\n  need(rows.count(b'CSI_ROUTED 139 4')==1,'first IRQ registration')\n  rawlog=(root/'continuity.kmsg').read_bytes()\n  need(rawlog.count(b'OV5647 ISP HTS=1852 VTS=1050 period=33336 us')==1,'physical VTS')\n  report('STAGE_TIMING_1050')\n  need(service()==before,'changed owner')\n  validate()\n  mon.drain(False)\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak)+' '+sha((root/'continuity.kmsg').read_bytes()))\nif __name__=='__main__':\n try:\n  checked_boot(float(sys.argv[3]))\n  print('RESULT_OK',flush=True)\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
g={'__name__':'fixture'}
exec(compile(src,'bootcheck','exec'),g)
client=g['clientcode']
assert hashlib.sha256(client.encode()).hexdigest()=='12f600e09468f1dce721b53ea6d50805bd1abeb1dbcb62cdc30391dcb21fc2e2'
scripts=[ast.literal_eval(n.args[4]) for n in ast.walk(ast.parse(client)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='launch']
assert len(scripts)==2 and 'window.after(21000,' in scripts[0] and 'w.after(3000,' in scripts[1]
for x in scripts:compile(x,'window','exec')
previous=Path.home()/'.local/share/e850-evidence/e850-isp-observation-k45r0glt'
out=(previous/'client.txt').read_bytes()
assert b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out
def case(err):
 with TemporaryDirectory() as root:
  tok='2468135790ab'
  path=Path(root)/('e850-check-'+tok)
  path.mkdir()
  def convert(x):
   return path if x=='/run/e850-check-'+tok else Path(x)
  class M:
   def __init__(self,*a):self.last=2210;self.peak=68000
   def inspect(self,b,c):self.last+=1
   def attach(self):self.inspect(b'one' if err=='timing' else b'OV5647 ISP HTS=1852 VTS=1050 period=33336 us',False)
   def drain(self,x):
    self.inspect(b'two',False)
    if err=='overheat':raise RuntimeError('temperature')
  class Child:
   returncode=int(err=='client')
   def poll(self):return self.returncode
   def communicate(self,timeout):return out.replace(b'UNMATCHED 0',b'UNMATCHED 1') if err=='pixels' else out,None
  prod=N(Monitor=M,cam=N(descriptor=lambda *a:3))
  prior=b'CAMERA_READY 2222\n'
  rows=prior+(b'' if err=='csi' else b'CSI_ROUTED 139 4\n')+b'ISP_RELEASED 245 248 80 4500000 66000 0 [690000] 2814\nCAMERA_READY 2814\nRELEASED 62 62 3.23 61000 3402\nCAMERA_READY 3402\n'
  sent=[]
  def launch(t):sent.append(t);return Child()
  def owner(*a):
   return 'MainPID=79\nActiveState=active\nSubState=running\nNRestarts='+str(int(err=='restarted'))+'\nInvocationID='+('a' if not sent or err!='owner' else 'b')*32
  seen=[]
  def check():
   if err=='inputs':raise RuntimeError('validation')
   return prod,{}
  with patch.dict(g,P=convert,__file__=str(path/'check.py'),owned=lambda x:None,validate=check,safe=lambda:None,client=launch,cmd=owner,report=seen.append),patch.object(os,'getppid',return_value=1),patch.object(os,'geteuid',return_value=0),patch.object(os,'uname',return_value=N(machine='aarch64')),patch.object(sys,'argv',['check.py','check',g['expected'] if err!='boot' else 'old','100']),patch.object(g['time'],'monotonic',return_value=80 if err=='timeout' else 1),patch.object(g['s'],'check_output',side_effect=[rows if err=='used' else prior,rows.replace(b'ISP_RELEASED',b'MISSING') if err=='journal' else rows]):
   try:g['checked_boot'](100)
   except RuntimeError as e:
    assert err and not any(k.startswith('PREBOOT_CHECK_OK') for k in seen)
    assert len(sent)==int(err in ('client','pixels','owner','journal','overheat','csi','timing'))
    return
   assert not err and seen[-1].startswith('PREBOOT_CHECK_OK') and len(sent)==1 and len(seen)>7
for err in ['', 'boot','inputs','used','restarted','owner','client','pixels','journal','overheat','timeout','csi','timing']:case(err)
print('CONTROL_OK client and two nested windows, real prior client log, 1 accepted 12 refused')
PY
```

### ISP VTS 1050 실제 Xfce 표시 후 RAW 전환과 종료 감시

WSL Ubuntu · SHA256 `e8822152cf278601b656cd68c9d79ecac628c5e10eda99c7595a56d85a03c1d6`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+155\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\ndef digest(b):return hashlib.sha256(b).hexdigest()\npr=\"import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\\nfrom pathlib import Path as P\\nos.umask(0o077)\\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\\ndef need(ok,err):\\n if not ok:raise RuntimeError(err)\\ndef read(p):return P(p).read_text().strip()\\ndef sha(b):return hashlib.sha256(b).hexdigest()\\ndef checked(p,h,n):\\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\\n  st=os.fstat(f.fileno())\\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\\n  b=f.read(n+1)\\n  need(len(b)==n and sha(b)==h,'content '+p.name)\\n  return b\\ndef owned(p):\\n st=p.lstat()\\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\\ndef syncdir(p):\\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\\n try:os.fsync(fd)\\n finally:os.close(fd)\\n\\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\\ndef report(msg):\\n import syslog\\n syslog.openlog('e850-isp-boot')\\n syslog.syslog(syslog.LOG_NOTICE,msg)\\n print(msg,flush=True)\\n\\ndef pair_inventory(d,hashes,mode,dev):\\n    def checkdir(p):\\n        s=p.lstat()\\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\\n    checkdir(d)\\n    names=set(hashes)\\n    sub={k.split('/')[0] for k in names if '/' in k}\\n    for n in sub:checkdir(d/n)\\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\\n    for n,h in hashes.items():\\n        p=d/n\\n        s=p.lstat()\\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\\n\\n\\n\\ndef finish_file(p,b,mode):\\n with p.open('xb') as f:\\n  need(f.write(b)==len(b),'short_'+p.name)\\n  f.flush()\\n  os.fchmod(f.fileno(),mode)\\n  os.fsync(f.fileno())\\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\\n\\nactive=P('/boot/e850-r3-tmu-trial')\\npeer=P('/boot/e850-isp-vblank-1517cafd')\\napproot=P('/opt/e850-isp')\\noldapp=P('/opt/e850-camera')\\noriginal=P('/opt/e850-ov-4796ad7d/platform')\\ntrial=P('/opt/e850-isp-32dcebb7-25a25ef3')/'platform'\\nsystem=P('/etc/systemd/system')\\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\\nexpected='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'\\noriginal_start='610347752e1068441391d5c80ea6d5c6ff4c4a3016465bd4a61893a3ae16c04f'\\nhashes={\\\"boot-identity.json\\\":\\\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\\\",\\\"core/core.sh\\\":\\\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\\\",\\\"core/deps.txt\\\":\\\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\\\",\\\"core/ems.ko\\\":\\\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\\\",\\\"core/exynos_acme.ko\\\":\\\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\\\",\\\"core/exynos_dm.ko\\\":\\\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\\\",\\\"core/exynos_thermal.ko\\\":\\\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\\\",\\\"core/freq_qos_tracer.ko\\\":\\\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\\\",\\\"core/sha256.txt\\\":\\\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\\\",\\\"debian-check.py\\\":\\\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\\\",\\\"dvs.dtb\\\":\\\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\\\",\\\"dvs/fimc-is.ko.xz\\\":\\\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\\\",\\\"dvs/is-cis-s5krc1s.ko.xz\\\":\\\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\\\",\\\"module-graph.json\\\":\\\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\\\",\\\"ov5647-cap.py\\\":\\\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\\\",\\\"ov5647.before-i2c.dtb\\\":\\\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\\\",\\\"ov5647.dtb\\\":\\\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\\\",\\\"smsc95xx.ko\\\":\\\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\\\",\\\"trial-boot-plan.json\\\":\\\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\\\",\\\"trial-initramfs.cpio.gz\\\":\\\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\\\"}\\nchanges={\\\"boot-identity.json\\\":[613,\\\"c2aba11eeede7b6020d4a51d2b36fdba7d5a667dbdb5eae24dee566a41ec6c6d\\\"],\\\"core/ems.ko\\\":[1058344,\\\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\\\"],\\\"core/sha256.txt\\\":[402,\\\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\\\"],\\\"trial-boot-plan.json\\\":[1039,\\\"9dd18fb75617265de890c78028be997122499fc43c28baa80282dce358a26573\\\"],\\\"trial-initramfs.cpio.gz\\\":[2764600,\\\"1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053\\\"]}\\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\\napp={\\\"e850-isp.py\\\":[19690,\\\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\\\"],\\\"e850-preview.py\\\":[17038,\\\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\\\"],\\\"e850-camera.py\\\":[19487,\\\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\\\"],\\\"e850_ov5647_color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"],\\\"e850_isp_stream.py\\\":[7810,\\\"257f801585d5a02cfa1182b78b8cd5ed806b6822375cd73b5cb19185ec8ce9bb\\\"],\\\"install-icon.py\\\":[2024,\\\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\\\"],\\\"OV5647-ISP.desktop\\\":[260,\\\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\\\"],\\\"e850-isp@.service\\\":[466,\\\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\\\"],\\\"e850-isp-icon@.service\\\":[574,\\\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\\\"],\\\"e850-ov-raw-pair.py\\\":[2767,\\\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\\\"],\\\"isp.so\\\":[72448,\\\"3c7b0e4f1a14b22d290448084166c3ad618612f64b02541ad97ae1d2e54b25ac\\\"],\\\"e850-nv12.so\\\":[69144,\\\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\\\"]}\\nfw={\\\"is_lib.bin\\\":[5581712,\\\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\\\"],\\\"is_rta.bin\\\":[2496320,\\\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\\\"],\\\"setfile_ov5647.bin\\\":[656956,\\\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\\\"]}\\npast={\\\"authorized\\\":[25,\\\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\\\"],\\\"e850-platform.service\\\":[523,\\\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\\\"],\\\"fimc-is.ko\\\":[7658024,\\\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\\\"],\\\"is-cis-ov5647.ko\\\":[32688,\\\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\\\"],\\\"snapshot.ko\\\":[17224,\\\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\\\"],\\\"startup-plan.json\\\":[28155,\\\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\\\"],\\\"startup.py\\\":[10478,\\\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\\\"]}\\nfuture={\\\"authorized\\\":[25,\\\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\\\"],\\\"e850-platform.service\\\":[533,\\\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\\\"],\\\"fimc-is.ko\\\":[7659424,\\\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\\\"],\\\"is-cis-ov5647.ko\\\":[39448,\\\"25a25ef339a19d0ed9eabf6327ea60b94d01c3352bc26762639bda60a8708040\\\"],\\\"snapshot.ko\\\":[17224,\\\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\\\"],\\\"startup-plan.json\\\":[28155,\\\"e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a\\\"],\\\"startup.py\\\":[10478,\\\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\\\"]}\\nbefore={\\\"/etc/systemd/system/e850-platform.service\\\":\\\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\\\",\\\"/opt/e850-hdmi-init/startup.py\\\":\\\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\\\",\\\"/opt/e850-camera/e850-camera.py\\\":\\\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\\\",\\\"/opt/e850-isp/e850-isp.py\\\":\\\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\\\",\\\"/sys/module/ems/notes/.note.gnu.build-id\\\":\\\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\\\",\\\"/sys/module/fimc_is/notes/.note.gnu.build-id\\\":\\\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\\\",\\\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\\\":\\\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\\\"}\\nafter={\\\"/etc/systemd/system/e850-platform.service\\\":\\\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\\\",\\\"/opt/e850-hdmi-init/startup.py\\\":\\\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\\\",\\\"/opt/e850-camera/e850-camera.py\\\":\\\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\\\",\\\"/opt/e850-isp/e850-isp.py\\\":\\\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\\\",\\\"/sys/module/ems/notes/.note.gnu.build-id\\\":\\\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\\\",\\\"/sys/module/fimc_is/notes/.note.gnu.build-id\\\":\\\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\\\",\\\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\\\":\\\"55b852f77a83aaa42b4bc05e88a614954f3e69c30aa5b8d384855449eaaa958f\\\"}\\nunits=['e850-isp@.service','e850-isp-icon@.service']\\ninstances=[k.replace('@.','@e850.') for k in units]\\nroles=['e850-camera@e850','e850-camera-icon@e850']\\ndef pin(p,row):\\n owned(p);return checked(p,row[1],row[0])\\ndef layout(p,items):\\n owned(p)\\n for k,v in items.items():pin(p/k,v)\\ndef ident(p,h):\\n owned(p)\\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\\ndef safe():\\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\\n need(len(zs)==3,'zones')\\n for z in zs:\\n  t=int(read(z/'temp'))\\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\\ndef diskroot():\\n safe()\\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\\n  need(not os.path.lexists(p),'another trial')\\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\\n owned(active.parent)\\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\\ndef inventory(d,rows,dev):\\n need(len(rows)==20 and len(hashes)==20,'count')\\n pair_inventory(d,rows,0o755,dev)\\ndef module(p):\\n spec=importlib.util.spec_from_file_location('local_camera',p)\\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\\n return mod\\ndef appbase(staged):\\n keys=dict(app)\\n if not staged:keys['e850-isp.py']=[17381,\\\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\\\"]\\n layout(approot,keys)\\n layout(approot/'firmware',fw)\\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\\ndef servicepath(name):\\n return system/name\\ndef no_units():\\n for n in units:\\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\\n for inst in instances:\\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\\ndef verify_unit(inst):\\n template=inst.replace('@e850.','@.')\\n path=servicepath(template)\\n pin(path,app[template])\\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\\n link=system/(folder+'.wants')/inst\\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\\ndef checkunits():\\n for inst in instances:verify_unit(inst)\\ndef live(profile):\\n for p,h in profile.items():\\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\\n  else:ident(P(p),h)\\ndef load_platform(is_trial):\\n layout(original,past);layout(trial,future)\\n pin(trial.parent/'hdmi.py',[27518,\\\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\\\"])\\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\\\n','auth')\\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\\n op['state'](False)\\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\\n return op\\ndef stable(cam,is_trial):\\n safe()\\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\\n cam.idle()\\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\\n for n in roles:\\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\\n if is_trial:\\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\\n need(cmd('systemctl','is-system-running')=='running','system')\\n\\ndef validate(trial_default=False):\\n diskroot()\\n live(after)\\n ops=load_platform(True)\\n checkunits()\\n appbase(True)\\n prod=module(approot/'e850-isp.py')\\n stable(prod.cam,True)\\n prod.inputs()\\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\\n dev=P('/').stat().st_dev\\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='f89bcbf8a128ff4ad15c69aa152356c474216758a7085059c12ec2c320525f6b','map')\\n inventory(active,target if trial_default else hashes,dev)\\n inventory(peer,hashes if trial_default else target,dev)\\n mapping=prod.routes()\\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\\n prod.idle_routes(mapping)\\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\\n for root in (prod.cam.HOME,prod.ISP_HOME):\\n  st=(root/'preview.sock').lstat()\\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\\n return prod,ops\\ndef service():\\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\\n data=dict(l.split('=',1) for l in info.splitlines())\\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\\n return data['InvocationID']\\nimport signal,subprocess as sp\\nclientcode=\\\"from pathlib import Path as P\\\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\\\ndef ready():\\\\n start=time.monotonic()\\\\n while True:\\\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\\\n  if all(p.exists() for p in paths):\\\\n   for p in paths:\\\\n    st=p.lstat()\\\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\\\n   return\\\\n  assert time.monotonic()-start<6\\\\n  time.sleep(.05)\\\\ndef launch(app,name,h,flag,code,limit):\\\\n ready()\\\\n p=P('/opt/e850-'+app)\\\\n icon=P(os.environ['HOME'])/'Desktop'/name\\\\n st=icon.lstat()\\\\n assert stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o700\\\\n b=icon.read_bytes()\\\\n assert b==(p/name).read_bytes()\\\\n assert hashlib.sha256(b).hexdigest()==h\\\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\\\n args=shlex.split(line)\\\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\\\n assert job.returncode==0\\\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\\\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\\\\\nfrom pathlib import Path as P\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\ndst.mkdir(0o700)\\\\\\\\nlib=c.CDLL('libX11.so.6')\\\\\\\\nptr=c.c_void_p\\\\\\\\ndef fn(name,restype,*args):\\\\\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\\\\\nclass XImage(c.Structure):\\\\\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\\\\\ndef pixels(panel):\\\\\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\\\\\n d=op(None)\\\\\\\\n assert d\\\\\\\\n try:\\\\\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\\\\\n  assert p\\\\\\\\n  try:\\\\\\\\n   x=XImage.from_address(p)\\\\\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\\\\\n   rgb=bytearray(640*480*3)\\\\\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\\\\\n   return b'P6\\\\\\\\\\\\\\\\n640 480\\\\\\\\\\\\\\\\n255\\\\\\\\\\\\\\\\n'+bytes(rgb)\\\\\\\\n  finally:dispose(p)\\\\\\\\n finally:close(d)\\\\\\\\nframes=[]\\\\\\\\nsamples={}\\\\\\\\nmissed={}\\\\\\\\noriginal=tk.Tk.update_idletasks\\\\\\\\nphoto=tk.PhotoImage.__init__\\\\\\\\ndef newphoto(self,*a,**kw):\\\\\\\\n photo(self,*a,**kw)\\\\\\\\n self.proof=kw.get('data')\\\\\\\\ninit=tk.Tk.__init__\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw)\\\\\\\\n self.after(29000,self.quit)\\\\\\\\ntk.Tk.__init__=safe\\\\\\\\ndef update(window):\\\\\\\\n original(window)\\\\\\\\n assert window.title()=='OV5647 ISP'\\\\\\\\n panel,=window.winfo_children()\\\\\\\\n frames.append(time.monotonic_ns())\\\\\\\\n n=len(frames)\\\\\\\\n if n==1:\\\\\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n  window.after(21000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\\\\\n if n in (4,90,280):\\\\\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\\\\\n  window.winfo_pointerxy()\\\\\\\\n  b=pixels(panel)\\\\\\\\n  samples[n]=b\\\\\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\\\\\ntk.PhotoImage.__init__=newphoto\\\\\\\\ntk.Tk.update_idletasks=update\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntry:\\\\\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\\\\\n except SystemExit as e:assert e.code==0\\\\\\\\nfinally:\\\\\\\\n for n,b in missed.items():\\\\\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\\\\\n for n,b in samples.items():\\\\\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\\\\\nassert len(frames)>=220 and 20_500_000_000<=frames[-1]-frames[0]<24_000_000_000\\\\\\\\nassert len(samples)==len(set(samples.values()))==3\\\\\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\\\\\",33)\\\\nready()\\\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\\\\\"from pathlib import Path as P\\\\\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntimes=[]\\\\\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\\\\\ndef notice(self,*a,**kw):\\\\\\\\n result=show(self,*a,**kw)\\\\\\\\n if kw.get('image'):\\\\\\\\n  times.append(time.monotonic_ns())\\\\\\\\n  if len(times)==1:\\\\\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n   w=self.master\\\\\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\\\\\n return result\\\\\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\\\\\nexcept SystemExit as e:assert e.code==0\\\\\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\\\\\",14)\\\\nready()\\\\nprint('CLIENT_RETURNED',flush=True)\\\"\\ndef client(nonce):\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\\ndef checked_boot(limit):\\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\\n need(len(sys.argv)==4 and sys.argv[1]=='check' and sys.argv[2]==expected,'args')\\n root=P(__file__).parent\\n owned(root)\\n nonce=root.name[-12:]\\n need(re.fullmatch('[a-f0-9]{12}',nonce) and root==P('/run/e850-check-'+nonce),'location')\\n prod,ops=validate()\\n before=service()\\n need(sha(clientcode.encode())=='12f600e09468f1dce721b53ea6d50805bd1abeb1dbcb62cdc30391dcb21fc2e2','client hash')\\n def messages():\\n  return s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\\n prior=messages()\\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'listener history')\\n with contextlib.ExitStack() as stack:\\n  log=stack.enter_context((root/'continuity.kmsg').open('xb',buffering=0))\\n  class Watch(prod.Monitor):\\n   def inspect(self,record,collect):\\n    need(log.write(record)==len(record),'evidence')\\n    super().inspect(record,collect)\\n  mon=Watch(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\\n  mon.attach()\\n  initial=mon.last\\n  report('STAGE_READY '+str(initial))\\n  need(time.monotonic()+40<limit,'deadline')\\n  safe()\\n  child=client(nonce)\\n  try:\\n   while child.poll() is None:\\n    mon.drain(False)\\n    need(time.monotonic()+10<limit,'viewer time')\\n    time.sleep(.04)\\n   out,_=child.communicate(timeout=2)\\n  finally:\\n   if child.poll() is None:\\n    os.killpg(child.pid,signal.SIGTERM)\\n    child.wait(timeout=4)\\n  (root/'display.txt').write_bytes(out)\\n  for row in out.splitlines():\\n   if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',row):report('STAGE_'+row.decode())\\n  mon.drain(False)\\n  lines=messages()\\n  (root/'service.txt').write_bytes(lines)\\n  need(lines.startswith(prior) and b'Traceback' not in lines,'service journal')\\n  rows=lines[len(prior):].splitlines()\\n  for row in rows:\\n   if re.fullmatch(rb'(?:ISP_RELEASED|RELEASED|CSI_ROUTED|CAM_REQUEST|CAM_RELEASE|CAMERA_READY) [0-9., \\\\[\\\\]]+',row):report('STAGE_'+row.decode())\\n  need(child.returncode==0 and b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'viewer')\\n  need([r.split()[0] for r in rows if r.startswith((b'ISP_RELEASED ',b'RELEASED ',b'CAMERA_READY '))]==[b'ISP_RELEASED',b'CAMERA_READY',b'RELEASED',b'CAMERA_READY'],'sessions')\\n  need(rows.count(b'CSI_ROUTED 139 4')==1,'first IRQ registration')\\n  rawlog=(root/'continuity.kmsg').read_bytes()\\n  need(rawlog.count(b'OV5647 ISP HTS=1852 VTS=1050 period=33336 us')==1,'physical VTS')\\n  report('STAGE_TIMING_1050')\\n  need(service()==before,'changed owner')\\n  validate()\\n  mon.drain(False)\\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak)+' '+sha((root/'continuity.kmsg').read_bytes()))\\nif __name__=='__main__':\\n try:\\n  checked_boot(float(sys.argv[3]))\\n  print('RESULT_OK',flush=True)\\n except Exception as exc:\\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\\n  report('TRIAL_STOP '+trace+' '+msg[:96])\\n  raise\"\nassert not any(x in pr for x in (\"'systemctl','reboot'\",\"'poweroff'\",\"renameat2\",\"os.system(\"))\nassert not any(x in pr for x in (\"'systemctl','poweroff'\",'--activate','saveenv','rmmod','insmod'))\ncompile(pr,'pair-boot','exec')\nprint('TARGET',len(pr),digest(pr.encode()))\nimport gzip,base64\nraw=pr.encode()\nassert digest(raw)=='3edddd98bed85b352274c3c517f6e5e5def509d5acdf1ac26649031b45f29010'\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-check-'+token+'/check.py'\njob='e850-isp-check-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {digest(raw)} && systemd-run --collect -p StandardOutput=append:{src}.log -p StandardError=inherit --unit={job} -p RuntimeMaxSec=120 -p SendSIGKILL=no /usr/bin/python3 -I -B {src} check {boot} $(($(cut -d. -f1 /proc/uptime)+100))')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*10)\nextra.append(\"cat \"+src+\".log|grep -E '^STAGE_|^ARCHIVED_FAILURES|^TRIAL_STOP|^Temperature|^PREBOOT_CHECK|^RuntimeError|^AssertionError'|tail -22|cut -c1-182|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(if grep -qx RESULT_OK \"+src+\".log;then echo 0;else echo 1;fi);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('CHECK_ONLY',token)\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\ntry:\n rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nexcept subprocess.TimeoutExpired as exc:\n rc,count=124,len(lines)\n stdout=(exc.stdout or b'').rpartition(b'\\n')[0]+b'\\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\\n'\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nassert 'RC:0' in res['details'] and any(t.startswith('JOB:PREBOOT_CHECK_OK_') for t in res['details'])\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' check {boot} $(' in job and job.count('systemd-run')==1
assert 'exec' not in job.split('extra.append(f')[-1].split('extra.extend')[0]
sp.run(['bash','-n'],input=job,text=True,check=True)
if sys.argv[1]=='dry':
 print('RX_BINDING_OK',len(body),len(job));sys.exit()
assert sys.argv[1]=='live'
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body);proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 match=re.fullmatch(r'RX_READY (e850-isp-ftdi-[-_a-z0-9]+[.]log)',line.strip())
 if match:
  assert not sent and proc.poll() is None
  path=P.home()/'.local/share/e850-evidence'/match[1]
  assert path.is_file() and path.stat().st_uid==os.getuid() and path.resolve()==path
  sent=True
  result=sp.run(['bash','-c',job],timeout=140)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 18:25 KST 결과

동일 부팅에서 Wi-Fi·인증·e850-access가 active로 복귀했다. 이제 ISP 21초 후 RAW 3초를 실행한다. 다음 부팅용 networkd 설정은 아직 보드 미적용이다. e850-platform-obs-e48cb21ae061.json 1d6c9ae0cd20b04b5856be5ccf31da83abf836b53e862ef594a9755429062345. #0~2377 02f92cc2eb44fd0ad1bc8f38a397189b073b95ef51cd18e85794d2a62caa1a09, 48°C, WLAN_MMC_READBACK_OK seq=2162, wlan0 up, OVR clean. [Debian 12 systemd.network](https://manpages.debian.org/bookworm/systemd/systemd.network.5.en.html) 기준 30-e850-link-owner.conf 4a11d91cca38f58c8f504b0356299177a8f7daba9e37d889a26cff28197f6e77는 DHCP와 기존 온라인 요구를 유지하며 IFF_UP 설정을 기존 검증 서비스로 모은다. 다음 실측 모의 1건 수용 12건 거부, 실제 이전 표시 결과 재사용, 수신 전용 FTDI, 44개 최대 962 B. 클라이언트·관측기 SHA256 12f600e09468f1dce721b53ea6d50805bd1abeb1dbcb62cdc30391dcb21fc2e2 및 3edddd98bed85b352274c3c517f6e5e5def509d5acdf1ac26649031b45f29010.

### 같은 촬영의 로그·화면·성능 시간축과 IRQ·전력 상태 회수

WSL Ubuntu · SHA256 `055c3513d2f03219b60607eb799254a11fb6dd03f70f8aff939fe9c5ff247cce`

```bash
set -uo pipefail
stats=$(
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for n in 131 133 135 139; do p=/sys/kernel/irq/$n; q=/proc/irq/$n;echo OBS=IRQ:$n:$(cat $p/hwirq):$(cat $p/chip_name):$(cat $p/actions|tr ' ' '_'):$(test -d \"$q\" && echo dir || echo absent);for a in smp_affinity_list affinity_hint effective_affinity_list;do echo OBS=AFF:$n:$a:$(if test -f \"$q/$a\";then cat \"$q/$a\";else echo absent;fi);done;done;echo OBS=DFLT:$(cat /proc/irq/default_smp_affinity)","for p in 14410000.is_sensor1 14430000.exynos_is;do d=/sys/bus/platform/devices/$p;echo OBS=CAM:$p:$(cat $d/power/runtime_status):$(cat $d/power/runtime_usage);done;echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=CAMERA:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=HEAP:$(stat -c %a.%u.%g /dev/dma_heap/system-uncached);echo OBS=START:$(wc -c </run/e850-platform-startup.kmsg);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)","echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PRINTK:$(cat /proc/sys/kernel/printk|tr '\\t' '_');echo OBS=ISP:$(systemctl is-active e850-isp@e850):$(systemctl is-active e850-isp-icon@e850):$(systemctl is-active e850-xfce@e850);echo OBS=ROUTED:$(journalctl -b -u e850-isp@e850 -o cat --no-pager|grep -c '^CSI_ROUTED 139 4'||true);echo OBS=RELEASE:$(journalctl -b -u e850-isp@e850 -o cat --no-pager|grep -c '^ISP_RELEASED '||true);echo OBS=RESTART:$(systemctl show e850-isp@e850 -p NRestarts --value)","umask 077;cd /run/e850-check-3c914b320b57;test \"$(sha256sum check.py|cut -c1-64)\" = 3edddd98bed85b352274c3c517f6e5e5def509d5acdf1ac26649031b45f29010;test \"$(stat -c %u.%a .)\" = 0.700;echo OBS=OLD:$(stat -c %s ring.kmsg 2>/dev/null||echo absent);set -C;journalctl -b -u e850-isp@e850 -o short-monotonic --no-pager >service.log;test -s service.log;test -s continuity.kmsg;test -s check.py.log;test \"$(df -k --output=avail /dev/shm|tail -1)\" -gt 32768","umask 077;cd /run/e850-check-3c914b320b57;set -C;printf %s 'eNpNkMFPwjAYxe/7KxoubcMyUGRZFvCAciASRvBkjCHd9oF1W7u0RdD4x/t1GPC2vff66+uTTauNI9oGu3KqbaRbUIwOSvgcVI3d0xC1bLt5zFbLl5/ue5WtZsvs4YkH+FtbgIrtynAYDnmwF62dvr4FR+neSUfqiZ0DE3lUL+yd8h4nwhJ9cGlAdtoQSaQiRqg9sJt4lNxx1IkzX2nuyxgQpYfH4/Eo5ujAqYDWkVmti0qq/SKbG6NNmmOw+mcbXYFayxbONjrEV4tEi51KhtdHDuqacc/EQhZwghrr+hSfTEe3Xi+0clIdILhEciJUSa7HJ8koSeJhggkvHo10wHKEAu6SGiEtkM0BKc25Ces2K2ptAZ/Fgz+sP9uJ5ZlvI+uEY/S6HeUoba38hvth0Bqp0M1mz9P5erGep7RvnWGX/rxPUWJ0S6MPLRVrR' > after.z64","umask 077;cd /run/e850-check-3c914b320b57;set -C;printf %s 'MswEJ5NgqtTpRVQfP0vz2Sjqg==' >> after.z64","umask 077;cd /run/e850-check-3c914b320b57;set -C;python3 -IB -c 'import zlib,base64;print(zlib.decompress(base64.b64decode(open(\"after.z64\",\"rb\").read(),validate=True)).decode(),end=\"\")' >after.py; test \"$(sha256sum after.py|cut -c1-64)\" = 8e600c77bbf6980b2d708a54b357e4227de65ff158e431055b6c0c6cb075b7ff;python3 -IB after.py 2>after.err || { echo OBS=KERR:$(tail -1 after.err|cut -c1-90|tr -c 'a-zA-Z0-9_' '_');exit 92; };echo OBS=RING:$(stat -c %s after.kmsg)","umask 077;cd /run/e850-check-3c914b320b57;d=/dev/shm/e850-private-3c914b320b57;mkdir -m 700 \"$d\";tar --format=ustar -cf \"$d/capture.tar\" continuity.kmsg after.kmsg service.log check.py.log display.txt;cd \"$d\";test \"$(stat -c %s capture.tar)\" -lt 16777216;test \"$(stat -c %a.%h capture.tar)\" = 600.1;echo OBS=DATA:3c914b320b57:$(stat -c %s capture.tar):$(sha256sum capture.tar|cut -c1-64);chown 1000 capture.tar;chown 1000 ."]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
)
rc=$?
set -e
printf '%s\n' "$stats"
test "$rc" = 0
IFS=: read -r marker nonce n h < <(printf '%s\n' "$stats"|grep '^DATA:')
[[ "$marker" = DATA && "$nonce" = 3c914b320b57 && "$n" =~ ^[0-9]+$ && "$h" =~ ^[0-9a-f]{64}$ ]]
python3 -I - read "$nonce" "$n" "$h" <<'PY'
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

import re,tarfile,io
import sys
token,extent,expected=sys.argv[2],int(sys.argv[3]),sys.argv[4]
boot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'
assert re.fullmatch('[a-f0-9]{12}',token) and re.fullmatch('[a-f0-9]{64}',expected)
path='/dev/shm/e850-private-'+token+'/capture.tar'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-observation-'))
(p/'capture.tar').write_bytes(data)
assert (p/'capture.tar').read_bytes()==data
print('EVIDENCE',p.name,len(data),expected)
allowed={'continuity.kmsg','after.kmsg','service.log','check.py.log','display.txt'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)==allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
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
import io,tarfile,stat,statistics
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a; cd /dev/shm/e850-x11-3c914b320b57; test "$(stat -c %a.%u .)" = 700.1000; set -- display.json; if test -f raw.json;then set -- "$@" raw.json;fi; for i in 4 90 280; do for ext in ppm expected; do if test -f "$i.$ext"; then set -- "$@" "$i.$ext";fi;done;done; for f in "$@"; do test -f "$f" && ! test -L "$f" && test "$(stat -c %u.%h "$f")" = 1000.1 && test "$(stat -c %s "$f")" -le 921615;done; tar --format=ustar -cf - "$@"'
s.run(['sh','-n','-c',cmd],check=True)
a=ssh(cmd)
assert 0<len(a)<6000000
root=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-boot-xfce-'))
print('PRIVATE',root.name)
assert root.is_dir() and not root.stat().st_mode&0o077
d=root/'xfce'
d.mkdir(0o700)
def sha(b):return hashlib.sha256(b).hexdigest()
with tarfile.open(fileobj=io.BytesIO(a),mode='r:') as tar:
 for f in tar:
  assert f.isfile() and f.name in ('4.ppm','90.ppm','280.ppm','4.expected','90.expected','280.expected','display.json','raw.json')
  b=tar.extractfile(f).read()
  assert len(b)==f.size
  if f.name.endswith(('.ppm','.expected')):assert len(b)==921615 and b.startswith(b'P6\n640 480\n255\n')
  with (d/f.name).open('xb') as z:z.write(b)
  assert sha((d/f.name).read_bytes())==sha(b)
  print(f.name,len(b),sha(b))
assert {p.name for p in d.iterdir()}=={'4.ppm','90.ppm','280.ppm','display.json','raw.json'}
ts=json.loads((d/'display.json').read_bytes())
capture=json.loads((root/'timing.json').read_bytes()) if (root/'timing.json').exists() else None
assert all(type(t)is int and (not i or ts[i-1]<t) for i,t in enumerate(ts))
if len(ts)>=2:
 if capture is not None:assert capture[3][2]<=ts[0]
 else:print('NO_FRAME_TIMESTAMP')
 dt=[(b-a)/1e6 for a,b in zip(ts,ts[1:])]
 print('DISPLAY',len(ts),'RATE',round(1000/statistics.mean(dt),3),'MAX_MS',round(max(dt),2),'MEDIAN_MS',round(statistics.median(dt),2))
if (d/'raw.json').exists():
 t=json.loads((d/'raw.json').read_bytes())
 assert all(type(x) is int and (not i or t[i-1]<x) for i,x in enumerate(t))
 if len(t)>=2:print('RAW_WINDOW',len(t),round((len(t)-1)*1.e9/(t[-1]-t[0]),3))
PY
powershell.exe -NoProfile -NonInteractive -Command '
$ErrorActionPreference="Stop"
$ssh = @(Get-Process -Name ssh -ErrorAction SilentlyContinue)
$vnc = @(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
"SSH "+$ssh.Count+" VIEWER "+$vnc.Count
$tcp = @(Get-NetTCPConnection -ErrorAction Stop)
"SSH_UP "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.RemotePort -eq 2222 -and $_.State -eq "Established"}).Count
"TUNNEL "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.LocalAddress -eq "127.0.0.1" -and $_.LocalPort -eq 15990 -and $_.State -eq "Listen"}).Count
"VIEW "+@($tcp|Where-Object {$vnc.Id -contains $_.OwningProcess -and $_.RemoteAddress -eq "127.0.0.1" -and $_.RemotePort -eq 15990 -and $_.State -eq "Established"}).Count
'
```

### 18:26 KST 결과

실물 1517cafd 후보에서 VTS 1050을 읽고 ISP 643/643, Xfce 418회·21.029105초·서로 다른 세 표본 일치, 닫은 뒤 RAW 62/62·화면 60회·3.010676초를 확인했다. 두 세션 모두 정상 반환, 최대 56°C이다. 기본 부팅 전환 전에 증거를 회수한다. 208ad10. e850-platform-obs-3c914b320b57.json e7ba6d016a646762f997d7b1993830e1dd3f1faa2fc21e6e64219e16f0f1d9ef. e850-isp-ftdi-mktb07j_.log 13927 B 8cd8fa2261ae8aafcdb394af591f8412fef732070e8b543bb66aa9d157f0b83b. CSI_ROUTED 139 4 한 번, ISP_RELEASED 643 643 420 22106482 56000 0 [690000] 4023, CAM_REQUEST 650000 670000 670000, CAM_RELEASE 650000, RELEASED 62 62 3.219 55000 4346. 연속 기록 6b4a4acdb1e007f32ab33ec6875ff01417b27aa302f7763c70d3699b763236e2. 커널 패닉·BUG·ITMON·SysMMU·ext4 오류·CSIS 문자열 FTDI에서 0건. 자동 화면 관측은 PC에서 사용자가 클릭하는 독립 검증과 구분한다.

### 실제 프레임 번호와 연속 로그·완료 간격 비교

WSL Ubuntu · SHA256 `5b0b35ddca94c5ee4275d68b7c6c3621900c8541934ff984ba7808dfa2ba216e`

```bash
python3 -IB - <<'PY'
import re,hashlib,os
from pathlib import Path as P
p=P.home()/'.local/share/e850-evidence/e850-isp-observation-fd_2r0x4'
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
import statistics as st
def compare(label,rows):
 events={}
 for r in rows:
  m=re.search(rb'\[(3XP|M0P)\]\[F(\d+)\] DONE\(([0-3])\)',r)
  if m:
   stage,i,k=m.groups();events.setdefault(stage,{})[int(i)]=time(r)
 if not b'3XP' in events or not b'M0P' in events:return
 a,b=events[b'3XP'],events[b'M0P']
 pairs=sorted(set(a)&set(b))
 dt=[a[j]-a[i] for i,j in zip(pairs,pairs[1:]) if i+1==j]
 end=[b[i]-a[i] for i in pairs]
 print(label,'pairs',len(pairs),'series',pairs[0],pairs[-1],'median-step',st.median(dt) if dt else 0,'max-step',max(dt or [0]),'time ms', (a[pairs[-1]]-a[pairs[0]])//1000,'3XP/M0P latency median,max',st.median(end),max(end),'late>16ms',sum(v>=16000 for v in end))
compare('now',d.values())
assert max(d)+1==len(d) and over>0 and all(i==seq(d[i]) for i in range(len(d)))
print('ALL',len(d),hashlib.sha256(b''.join(d.values())).hexdigest())
for n,x in sorted(d.items()):
 if n<2437:continue
 v=msg(x)
 if re.search('ov5647|[0-9]+\\), cl|[dD][vV][fF][sS].*([0-9]0000|table)|ITMON|BUG:|Kernel panic|timeout|fault|DTP|LATE_SHOT|NDONE|F[Ss].*F[Ee]|overlapped|critical fail|drained|framerate|frame.rate|start trigger',v,re.I):print(n,v)
print('BROKER')
for l in (p/'service.log').read_text().splitlines():
 m=re.search(r'(CSI_ROUTED |ISP_RELEASED |CAMERA_READY |CAM_REQUEST |CAM_RELEASE |RELEASED |(Runtime|O[Ss]|Timeout)Error: |MCS_PENDING ).*',l)
 if m:print(re.sub(r'0x[0-9A-Fa-f]{6,}','addr',m[0])[:162])
PY
```

### 정상 부팅 수신기 원본 로그 대조와 실패 입력

WSL Ubuntu · SHA256 `b6558ed26a762a69c176511cd6586d516e767462411bfc16e5598bda86d73eba`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import hashlib,re,sys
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
import zlib,json
private=Path.home()/'.local/share/e850-evidence'
package=private/'e850-isp-package-a7tbgkbh'
candidate=private/'e850-isp-vblank-kh48ijec/candidate/trial-initramfs.cpio.gz'
firm=private/'e850-early-pair-ct54k0_e/candidate/ov5647.dtb'
image=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
def checked_payload(candidate):
 data=candidate.read_bytes()
 assert candidate.resolve()==candidate and len(data)==2764600
 assert hashlib.sha256(data).hexdigest()=='1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053' and zlib.crc32(data)==0x8a2a4539
 return data
checked_payload(candidate)
assert len(image.read_bytes())==46926148 and zlib.crc32(image.read_bytes())==0x7ab0f2cf
assert hashlib.sha256(firm.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af' and zlib.crc32(firm.read_bytes())==0xa9438ca7
mani=(package/'manifest.json').read_bytes()
assert hashlib.sha256(mani).hexdigest()=='a1e86ee1a9f88d2cbc21e77927fa1288892ac9a4255a7ff50e69ca8aeb55d927'
assert json.loads(mani)['target']=='/opt/e850-isp-32dcebb7-25a25ef3'
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
import tempfile,contextlib,os,zipfile,subprocess as sp,time
from unittest.mock import patch
entry=ns['acm_external_start']
base_image=private/'e850-early-ov-edrqir5b/trial-initramfs.cpio.gz'
assert hashlib.sha256(base_image.read_bytes()).hexdigest()=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
assert zlib.crc32(base_image.read_bytes())==0x8a763079
g['acm_payload']=checked_payload
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']

def boot(m,a,fd,new,resume,integration,plan,candidate):
 text=a.read_uart(fd,240,lambda v:cold.boot_evidence(v,expected) or 'E850_BOOT_LOAD_FAILED' in v or 'Kernel panic' in v)
 assert cold.boot_evidence(text,expected),'default boot evidence incomplete; no automatic retry'
 text+=a.read_uart(fd,10)
 assert cold.boot_evidence(text,expected)
 ns['acm_uart_order'](text)
 signal('DEFAULT_ACM_ORDER_OK')

hist=(private/'e850-isp-panic-rx-6f6y58wv.log').read_bytes()
assert hashlib.sha256(hist).hexdigest()=='41d05b12c7173ece423746d9bf71e3530cdd6dccbc8dd048caac83b0a7a6add3'
old=hist[hist.index(b'U-Boot 2026.01-dirty'):].replace(b'\x00',b'').decode(errors='replace').replace('\r','')
signal=print
class Trace:
 def read_uart(self,fd,t,fn=None):
  if t==10:return ''
  assert t==240 and fn(old)
  return old
print('FOUND',cold.boot_evidence(old,expected))
boot(m,Trace(),-1,new,resume,integration,plan,candidate)
assert not any(cold.boot_evidence(f,expected) for f in [old.replace('2764600 bytes','1234 bytes'),old+'\nKernel panic',old+'\n=> ',old.replace('USB_STATE=CONFIGURED','dropped')])
print('DEFAULT_COLD_RX_FIXTURE_OK')
PY
```

### 활성 경로 교환·복구와 실제 커널 기록 재생

WSL Ubuntu · SHA256 `38e98e9cae798f35208dd43cbbd957dc63f18939cf8c2b4e07fcde84e1fd675b`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import hashlib,tempfile,runpy,os,re,sys,configparser
from unittest.mock import patch
from types import SimpleNamespace as N
raw="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-vblank-1517cafd')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-25a25ef3')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\nexpected='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'\noriginal_start='610347752e1068441391d5c80ea6d5c6ff4c4a3016465bd4a61893a3ae16c04f'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"boot-identity.json\":[613,\"c2aba11eeede7b6020d4a51d2b36fdba7d5a667dbdb5eae24dee566a41ec6c6d\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"trial-boot-plan.json\":[1039,\"9dd18fb75617265de890c78028be997122499fc43c28baa80282dce358a26573\"],\"trial-initramfs.cpio.gz\":[2764600,\"1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[19690,\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"257f801585d5a02cfa1182b78b8cd5ed806b6822375cd73b5cb19185ec8ce9bb\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"3c7b0e4f1a14b22d290448084166c3ad618612f64b02541ad97ae1d2e54b25ac\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[39448,\"25a25ef339a19d0ed9eabf6327ea60b94d01c3352bc26762639bda60a8708040\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\",\"/opt/e850-hdmi-init/startup.py\":\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"55b852f77a83aaa42b4bc05e88a614954f3e69c30aa5b8d384855449eaaa958f\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n if is_trial:\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\n need(cmd('systemctl','is-system-running')=='running','system')\n\ndef validate(trial_default=False):\n diskroot()\n live(after)\n ops=load_platform(True)\n checkunits()\n appbase(True)\n prod=module(approot/'e850-isp.py')\n stable(prod.cam,True)\n prod.inputs()\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n dev=P('/').stat().st_dev\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='f89bcbf8a128ff4ad15c69aa152356c474216758a7085059c12ec2c320525f6b','map')\n inventory(active,target if trial_default else hashes,dev)\n inventory(peer,hashes if trial_default else target,dev)\n mapping=prod.routes()\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\n prod.idle_routes(mapping)\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\n for root in (prod.cam.HOME,prod.ISP_HOME):\n  st=(root/'preview.sock').lstat()\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\n return prod,ops\ndef service():\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\n data=dict(l.split('=',1) for l in info.splitlines())\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\n return data['InvocationID']\ndef join_records(prod,fd):\n d=P('/run/e850-check-3c914b320b57')\n def records(name,n,h):\n  buf=pin(d/name,[n,h])\n  items=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',buf)[1:]\n  need(b''.join(items)==buf,'record structure')\n  return items\n prefix=records('continuity.kmsg',299142,'6b4a4acdb1e007f32ab33ec6875ff01417b27aa302f7763c70d3699b763236e2')\n ring=records('after.kmsg',157237,'64dce8c417687e99fcc590801007d27fb13153e8ff6a507efa6b85aa525303c7')\n seq=lambda x:int(x.split(b',',2)[1])\n need(len(prefix)==4347 and len(ring)==2567 and all(i==seq(x) for i,x in enumerate(prefix)),'stop position')\n need(all(x==prefix[seq(x)] for x in ring[:2560]),'overlap')\n rows=prefix+ring[2560:]\n need(len(rows)==4354 and sha(b''.join(rows))=='f07dcab4c05ac1a4efedc3cfb907ff1805dd7d8f18be684e8c60f1df48dc762d','saved evidence')\n mon=prod.Monitor(fd)\n for i,x in enumerate(rows):\n  need(seq(x)==i,'archived sequence')\n  mon.inspect(x,False)\n mon.drain(False,rows)\n report('STAGE_CONTINUITY '+str(mon.last))\n return mon\nimport ctypes\npolicy=\"# /etc/systemd/network/20-wlan0.network.d/30-e850-link-owner.conf\\n# e850-wifi.service owns the first IFF_UP after its thermal and module checks.\\n# Keep DHCP and the original online requirement with systemd-networkd.\\n[Link]\\nActivationPolicy=manual\\nRequiredForOnline=yes\\n\".encode()\nnet=P('/etc/systemd/network/20-wlan0.network.d')\nlink=net/'30-e850-link-owner.conf'\ngateway=net/'40-remote-gateway.conf'\nph='4a11d91cca38f58c8f504b0356299177a8f7daba9e37d889a26cff28197f6e77'\ndef network(installed=False):\n owned(net)\n need(sha(policy)==ph and net.stat().st_dev==P('/').stat().st_dev,'policy')\n need(set(net.iterdir())==({gateway,link} if installed else {gateway}),'drop-ins')\n ident(net.parent/'20-wlan0.network','fb2d789da04796745b141f426604309b824afdead201b5477927098e002d1897')\n ident(gateway,'189a341575428d22d25b500c93edb9ee6a6fe0888da950536ae0e6ba1cf87990')\n ident(P('/usr/local/libexec/e850-wlan-boot.py'),'07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074')\n wifi='/etc/systemd/system/e850-wifi.service.d/20-verified-init.conf'\n ident(P(wifi),'73d6e2fe50d00d5d2f58aa5286bb1f10f1aad28d28e341e5999e05e8631a0f5c')\n need(cmd('systemctl','show','e850-wifi','-p','DropInPaths','--value')==wifi and cmd('systemctl','--version').split()[1]=='252','networkd binding')\n need(cmd('systemctl','is-active','wpa_supplicant@wlan0')=='active' and read('/sys/class/net/wlan0/operstate')=='up','authentication')\n if installed:\n  need(pin(link,[len(policy),ph])==policy and stat.S_IMODE(link.stat().st_mode)==0o644,'network policy')\ndef rename(a,b,flag):\n f=ctypes.CDLL(None,use_errno=True).renameat2\n f.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)\n f.restype=ctypes.c_int\n if f(-100,os.fsencode(a),-100,os.fsencode(b),flag)!=0:raise OSError(ctypes.get_errno(),'renameat2')\ndef swap_pair():\n rename(active,peer,2)\n for d in (active,peer,active.parent):syncdir(d)\ndef activate(check):\n network()\n tmp=net/('.e850-'+expected[:12]+'.pending')\n finish_file(tmp,policy,0o644)\n need(pin(tmp,[len(policy),ph])==policy,'pending')\n check()\n rename(tmp,link,1)\n syncdir(net)\n network(True)\n check()\n swap_pair()\n report('STAGE_DIRECTORY_EXCHANGED')\n network(True)\n validate(True)\n check()\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1] in ('check','restart') and sys.argv[2]==expected,'args')\n prod,ops=validate()\n cam=prod.cam\n network()\n owner=service()\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n mon=join_records(prod,fd)\n def check():\n  safe();mon.drain(False)\n  need(service()==owner and time.monotonic()+5<limit,'last state')\n def idle():stable(cam,True);prod.idle_routes(prod.routes())\n def drain():mon.drain(False)\n check()\n for _ in range(3):\n  print('Temperature',ops['temps'](),flush=True);time.sleep(1)\n idle();ops['state'](False);drain()\n os.sync()\n def io():\n  x=read('/sys/class/block/mmcblk0/stat').split();return (int(x[6]),int(x[8]))\n for _ in range(8):\n  x=io();time.sleep(.6)\n  if x==io() and not x[1]:break\n else:raise RuntimeError('write activity')\n drain();ops['state'](False)\n need(time.monotonic()<limit and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','deadline')\n idle();check()\n need(time.monotonic()<limit,'deadline')\n if sys.argv[1]=='check':\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return\n activate(check)\n os.sync()\n idle();check();ops['state'](False)\n need(time.monotonic()<limit,'last deadline')\n report('ORDERLY_REBOOT_REQUEST '+str(mon.last))\n s.run(['systemctl','reboot'],check=True,timeout=10)\nif __name__=='__main__':\n try:\n  checked_boot(float(sys.argv[3]))\n  print('RESULT_OK',flush=True)\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
assert hashlib.sha256(raw.encode()).hexdigest()=='6f4ba425f690a95f573c2cd3bba0c5b5f87f5cd49a1bebd9bc85f43c7db76bdb'
ns={'__name__':'offline'}
exec(compile(raw,'boot','exec'),ns)
prod=ns['module'](P('tools/desktop/e850-isp.py'))
assert ns['sha'](P('tools/desktop/e850-isp.py').read_bytes())==ns['app']['e850-isp.py'][1]
assert ns['sha'](ns['policy'])==ns['ph'] and P('tools/functional-acceptance/wlan-boot/30-e850-link-owner.conf').read_bytes()==ns['policy']
cfg=configparser.ConfigParser()
cfg.read_string(ns['policy'].decode())
assert cfg['Link']['ActivationPolicy']=='manual' and cfg.getboolean('Link','RequiredForOnline')
p=P.home()/'.local/share/e850-evidence/e850-isp-observation-fd_2r0x4'
def convert(x):return p if str(x)=='/run/e850-check-3c914b320b57' else P(x)
def pin(x,row):
 b=x.read_bytes()
 assert [len(b),ns['sha'](b)]==row
 return b
ring=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',(p/'after.kmsg').read_bytes())[1:]
saved=ns['join_records']
assert saved.__globals__ is ns
with patch.dict(ns,P=convert,pin=pin,report=print),patch.object(prod.cam,'thermal',return_value=43000):
 def play(final):
  with patch.object(os,'read',side_effect=[ring[0],BrokenPipeError(),ring[1],BrokenPipeError(),*ring[2:],*final,BlockingIOError()]):
   return saved(prod,123)
 assert play([]).last==4353
 for bad in [b'3,4354,55,-;I/O error\n',b'3,4354,55,-;[3AA] CheckInputCritical failed\n',b'6,4355,55,-;gap\n']:
  try:play([bad])
  except RuntimeError:pass
  else:raise AssertionError('unexpected accept')
with tempfile.TemporaryDirectory() as td:
 root=P(td);a=root/'a';b=root/'b';nd=root/'net'
 for x in (a,b,nd):x.mkdir()
 (a/'a').write_bytes(b'base');(b/'b').write_bytes(b'new')
 def validate(x):
  assert x and (a/'b').read_bytes()==b'new' and (b/'a').read_bytes()==b'base'
 def network(installed=False):
  f=nd/'30.conf'
  assert f.exists()==installed and (not installed or f.read_bytes()==ns['policy'])
 with patch.dict(ns,net=nd,active=a,peer=b,link=nd/'30.conf',validate=validate,network=network,report=print,pin=pin):
  ns['activate'](lambda:None)
  validate(True);network(True)
  try:ns['rename'](nd/'30.conf',a/'b',1)
  except FileExistsError:pass
  else:raise AssertionError('overwrote file')
  ns['swap_pair']()
  assert (a/'a').read_bytes()==b'base' and (b/'b').read_bytes()==b'new'
print('PAIR_OK 4354 historical records, 2 pre-overlap gaps, 3 faults refused, no-replace and swap back')
PY
```

### 실보드의 기본 설정 교환 전 검사

WSL Ubuntu · SHA256 `aa35d5da765ef70afb472331960cc1b4ee0257320eb54137aeb929be644a2910`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
def digest(b):return hashlib.sha256(b).hexdigest()
pr="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-vblank-1517cafd')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-25a25ef3')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\nexpected='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'\noriginal_start='610347752e1068441391d5c80ea6d5c6ff4c4a3016465bd4a61893a3ae16c04f'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"boot-identity.json\":[613,\"c2aba11eeede7b6020d4a51d2b36fdba7d5a667dbdb5eae24dee566a41ec6c6d\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"trial-boot-plan.json\":[1039,\"9dd18fb75617265de890c78028be997122499fc43c28baa80282dce358a26573\"],\"trial-initramfs.cpio.gz\":[2764600,\"1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[19690,\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"257f801585d5a02cfa1182b78b8cd5ed806b6822375cd73b5cb19185ec8ce9bb\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"3c7b0e4f1a14b22d290448084166c3ad618612f64b02541ad97ae1d2e54b25ac\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[39448,\"25a25ef339a19d0ed9eabf6327ea60b94d01c3352bc26762639bda60a8708040\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"e6ac98335ac9f6ebca48073a86a36631868ed45b5cf7e3764edaa5492d225a9a\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"7a4679f45d9d0a3b21a068dcebe9fa310af78d3d34556ad92d55611d4eb759b5\",\"/opt/e850-hdmi-init/startup.py\":\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"e273b0b68a8235e405c772986907583c8b9f143b98799867885d9dda6052f4b5\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"55b852f77a83aaa42b4bc05e88a614954f3e69c30aa5b8d384855449eaaa958f\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"7ac2da4f5fd380de0d19410ca0665a6efc5ee263f10c379bd25b653748d965b0\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n if is_trial:\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\n need(cmd('systemctl','is-system-running')=='running','system')\n\ndef validate(trial_default=False):\n diskroot()\n live(after)\n ops=load_platform(True)\n checkunits()\n appbase(True)\n prod=module(approot/'e850-isp.py')\n stable(prod.cam,True)\n prod.inputs()\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n dev=P('/').stat().st_dev\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='f89bcbf8a128ff4ad15c69aa152356c474216758a7085059c12ec2c320525f6b','map')\n inventory(active,target if trial_default else hashes,dev)\n inventory(peer,hashes if trial_default else target,dev)\n mapping=prod.routes()\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\n prod.idle_routes(mapping)\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\n for root in (prod.cam.HOME,prod.ISP_HOME):\n  st=(root/'preview.sock').lstat()\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\n return prod,ops\ndef service():\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\n data=dict(l.split('=',1) for l in info.splitlines())\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\n return data['InvocationID']\ndef join_records(prod,fd):\n d=P('/run/e850-check-3c914b320b57')\n def records(name,n,h):\n  buf=pin(d/name,[n,h])\n  items=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',buf)[1:]\n  need(b''.join(items)==buf,'record structure')\n  return items\n prefix=records('continuity.kmsg',299142,'6b4a4acdb1e007f32ab33ec6875ff01417b27aa302f7763c70d3699b763236e2')\n ring=records('after.kmsg',157237,'64dce8c417687e99fcc590801007d27fb13153e8ff6a507efa6b85aa525303c7')\n seq=lambda x:int(x.split(b',',2)[1])\n need(len(prefix)==4347 and len(ring)==2567 and all(i==seq(x) for i,x in enumerate(prefix)),'stop position')\n need(all(x==prefix[seq(x)] for x in ring[:2560]),'overlap')\n rows=prefix+ring[2560:]\n need(len(rows)==4354 and sha(b''.join(rows))=='f07dcab4c05ac1a4efedc3cfb907ff1805dd7d8f18be684e8c60f1df48dc762d','saved evidence')\n mon=prod.Monitor(fd)\n for i,x in enumerate(rows):\n  need(seq(x)==i,'archived sequence')\n  mon.inspect(x,False)\n mon.drain(False,rows)\n report('STAGE_CONTINUITY '+str(mon.last))\n return mon\nimport ctypes\npolicy=\"# /etc/systemd/network/20-wlan0.network.d/30-e850-link-owner.conf\\n# e850-wifi.service owns the first IFF_UP after its thermal and module checks.\\n# Keep DHCP and the original online requirement with systemd-networkd.\\n[Link]\\nActivationPolicy=manual\\nRequiredForOnline=yes\\n\".encode()\nnet=P('/etc/systemd/network/20-wlan0.network.d')\nlink=net/'30-e850-link-owner.conf'\ngateway=net/'40-remote-gateway.conf'\nph='4a11d91cca38f58c8f504b0356299177a8f7daba9e37d889a26cff28197f6e77'\ndef network(installed=False):\n owned(net)\n need(sha(policy)==ph and net.stat().st_dev==P('/').stat().st_dev,'policy')\n need(set(net.iterdir())==({gateway,link} if installed else {gateway}),'drop-ins')\n ident(net.parent/'20-wlan0.network','fb2d789da04796745b141f426604309b824afdead201b5477927098e002d1897')\n ident(gateway,'189a341575428d22d25b500c93edb9ee6a6fe0888da950536ae0e6ba1cf87990')\n ident(P('/usr/local/libexec/e850-wlan-boot.py'),'07632eafdbd65013f4b0c90b62da8a5d78f26fad779013c62a28401d755a2074')\n wifi='/etc/systemd/system/e850-wifi.service.d/20-verified-init.conf'\n ident(P(wifi),'73d6e2fe50d00d5d2f58aa5286bb1f10f1aad28d28e341e5999e05e8631a0f5c')\n need(cmd('systemctl','show','e850-wifi','-p','DropInPaths','--value')==wifi and cmd('systemctl','--version').split()[1]=='252','networkd binding')\n need(cmd('systemctl','is-active','wpa_supplicant@wlan0')=='active' and read('/sys/class/net/wlan0/operstate')=='up','authentication')\n if installed:\n  need(pin(link,[len(policy),ph])==policy and stat.S_IMODE(link.stat().st_mode)==0o644,'network policy')\ndef rename(a,b,flag):\n f=ctypes.CDLL(None,use_errno=True).renameat2\n f.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)\n f.restype=ctypes.c_int\n if f(-100,os.fsencode(a),-100,os.fsencode(b),flag)!=0:raise OSError(ctypes.get_errno(),'renameat2')\ndef swap_pair():\n rename(active,peer,2)\n for d in (active,peer,active.parent):syncdir(d)\ndef activate(check):\n network()\n tmp=net/('.e850-'+expected[:12]+'.pending')\n finish_file(tmp,policy,0o644)\n need(pin(tmp,[len(policy),ph])==policy,'pending')\n check()\n rename(tmp,link,1)\n syncdir(net)\n network(True)\n check()\n swap_pair()\n report('STAGE_DIRECTORY_EXCHANGED')\n network(True)\n validate(True)\n check()\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1] in ('check','restart') and sys.argv[2]==expected,'args')\n prod,ops=validate()\n cam=prod.cam\n network()\n owner=service()\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n mon=join_records(prod,fd)\n def check():\n  safe();mon.drain(False)\n  need(service()==owner and time.monotonic()+5<limit,'last state')\n def idle():stable(cam,True);prod.idle_routes(prod.routes())\n def drain():mon.drain(False)\n check()\n for _ in range(3):\n  print('Temperature',ops['temps'](),flush=True);time.sleep(1)\n idle();ops['state'](False);drain()\n os.sync()\n def io():\n  x=read('/sys/class/block/mmcblk0/stat').split();return (int(x[6]),int(x[8]))\n for _ in range(8):\n  x=io();time.sleep(.6)\n  if x==io() and not x[1]:break\n else:raise RuntimeError('write activity')\n drain();ops['state'](False)\n need(time.monotonic()<limit and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','deadline')\n idle();check()\n need(time.monotonic()<limit,'deadline')\n if sys.argv[1]=='check':\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return\n activate(check)\n os.sync()\n idle();check();ops['state'](False)\n need(time.monotonic()<limit,'last deadline')\n report('ORDERLY_REBOOT_REQUEST '+str(mon.last))\n s.run(['systemctl','reboot'],check=True,timeout=10)\nif __name__=='__main__':\n try:\n  checked_boot(float(sys.argv[3]))\n  print('RESULT_OK',flush=True)\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
assert pr.count("s.run(['systemctl','reboot']")==1 and pr.index("if sys.argv[1]=='check'")<pr.index("s.run(['systemctl','reboot']")
assert not any(x in pr for x in ("'systemctl','poweroff'",'--activate','saveenv','rmmod','insmod'))
compile(pr,'pair-boot','exec')
print('TARGET',len(pr),digest(pr.encode()))
import gzip,base64
raw=pr.encode()
assert digest(raw)=='6f4ba425f690a95f573c2cd3bba0c5b5f87f5cd49a1bebd9bc85f43c7db76bdb'
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-check-'+token+'/check.py'
job='e850-isp-check-'+token
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {digest(raw)} && systemd-run --collect -p StandardOutput=append:{src}.log -p StandardError=inherit --unit={job} -p RuntimeMaxSec=120 -p SendSIGKILL=no /usr/bin/python3 -I -B {src} check {boot} $(($(cut -d. -f1 /proc/uptime)+100))')
extra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*9)
extra.append("cat "+src+".log|grep -E '^STAGE_|^ARCHIVED_FAILURES|^TRIAL_STOP|^Temperature|^PREBOOT_CHECK|^RuntimeError|^AssertionError'|tail -18|cut -c1-182|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(if grep -qx RESULT_OK "+src+".log;then echo 0;else echo 1;fi);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
print('CHECK_ONLY',token)
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
assert 'RC:0' in res['details'] and any(t.startswith('JOB:PREBOOT_CHECK_OK_') for t in res['details'])
PY
```

### 18:30 KST 결과

643쌍의 하드웨어 완료와 PM·IRQ 복원, SSH·VNC 각 1개를 확인했다. 저장된 부팅 환경을 유지하며 두 디렉터리를 교환하기 전 최종 상태를 확인한다. eb90252. e850-platform-obs-1af533a3fa8f.json 14780c6ccedb8b75c8b1ffd03bf34743e1d8f6118d8434c65e280985de3d544d. 3XP와 M0P F1~643, 21.401초, 중앙 간격 33.371 ms, 단계 차 중앙 8.440 ms, 최대 20.484 ms, 16 ms 이상 13개. CSI·3AA1·ISP0·MCS0 FS=FE=643, MCS DMA 643. 종료 후 4개 IRQ 모두 0-7, sensor1·IS suspended 0, DVFS 1, /lib/firmware, printk 8 4 1 7, 서비스 재기동 0회, 온도 42/42/40°C. Xfce 주기 중앙 48.33 ms 최대 111.28 ms. 2회 EPIPE 이전의 442와 812를 포함해 2560개 원문 중복 일치, 통합 #0~4353 누락 0, SHA256 f07dcab4c05ac1a4efedc3cfb907ff1805dd7d8f18be684e8c60f1df48dc762d. WSL 일반 사용자에서 tmu_boot가 요구한 FTDI 접근권 때문에 실제 WSL root로 과거 기록 재생, 수신 양성·실패 4개 확인, 실물 전환 전 모의 복귀·덮어쓰기 거부·오류 3개 거부 및 39개 최대 962 B. 실제 제어기 SHA256 6f4ba425f690a95f573c2cd3bba0c5b5f87f5cd49a1bebd9bc85f43c7db76bdb. 실물 check는 교환하지 않는다. 별도 restart에서만 20개씩 두 묶음을 검증하고 원자 교환한다. 개인 영상·원본 로그 보존 위치와 SHA256은 아래와 같다. Library 연결은 확인되지 않았다.

```text
e850-isp-observation-fd_2r0x4 471040 9230cc7a2b84275f8a06c5a1c3b3efbae2a14df5935d4d775bcffe77e2dd2b60
continuity.kmsg 299142 6b4a4acdb1e007f32ab33ec6875ff01417b27aa302f7763c70d3699b763236e2
after.kmsg 157237 64dce8c417687e99fcc590801007d27fb13153e8ff6a507efa6b85aa525303c7
service.log 859 ce6785e33eea41e38cee59ee12be6c365ab78ecfbb8d8c3a3e9afb9ab0fd23eb
check.py.log 494 bc106bc53d269daf3e8a4d4e26e693454a91b6bac8b7b1199670335fe599fabe
display.txt 251 368ccd51278b795a7a3fcfa254e6ce012bbce163cba048f71d2d0aadb4317214
PRIVATE e850-isp-boot-xfce-__iy6kne
display.json 5852 fb35cddb6a558cc1bf0f88328f54a9a967dbc04de6d98da7d490ed62db54c6fc
raw.json 840 f855a197c32ee269bda28fd8c936b4c57c120fa19d1dcdf3757dbc4228d309d9
4.ppm 921615 0f87c1eb9467ddb4bb3c236761aea4f717ce79c9efeb0f7f215d102573eb8ed6
90.ppm 921615 96bf2dedeea8f229c4a83a5b598a0fb9de0ede91f97a0e18c6aa2ca66448c20e
280.ppm 921615 598cb1ba8660562535c198b62a9aedffe4d8caee8c2b1f74c59dabf33275e94c
```

### 검증한 두 부팅 디렉터리의 원자 교환과 정상 재부팅·UART 수신 전용 기록

WSL Ubuntu · SHA256 `2fed557537f5636834ec8c2851cd35abf7f0b488f2af8b109294b854ac2927e6`

```bash
set -eu
umask 077
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import hashlib,re,sys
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
import zlib,json
private=Path.home()/'.local/share/e850-evidence'
package=private/'e850-isp-package-a7tbgkbh'
candidate=private/'e850-isp-vblank-kh48ijec/candidate/trial-initramfs.cpio.gz'
firm=private/'e850-early-pair-ct54k0_e/candidate/ov5647.dtb'
image=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
def checked_payload(candidate):
 data=candidate.read_bytes()
 assert candidate.resolve()==candidate and len(data)==2764600
 assert hashlib.sha256(data).hexdigest()=='1517cafd16dd4a21430bb176cadcbc388be5bff88677c9911327713171577053' and zlib.crc32(data)==0x8a2a4539
 return data
checked_payload(candidate)
assert len(image.read_bytes())==46926148 and zlib.crc32(image.read_bytes())==0x7ab0f2cf
assert hashlib.sha256(firm.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af' and zlib.crc32(firm.read_bytes())==0xa9438ca7
mani=(package/'manifest.json').read_bytes()
assert hashlib.sha256(mani).hexdigest()=='a1e86ee1a9f88d2cbc21e77927fa1288892ac9a4255a7ff50e69ca8aeb55d927'
assert json.loads(mani)['target']=='/opt/e850-isp-32dcebb7-25a25ef3'
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
import tempfile,contextlib,os,zipfile,subprocess as sp,time
from unittest.mock import patch
entry=ns['acm_external_start']
base_image=private/'e850-early-ov-edrqir5b/trial-initramfs.cpio.gz'
assert hashlib.sha256(base_image.read_bytes()).hexdigest()=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
assert zlib.crc32(base_image.read_bytes())==0x8a763079
g['acm_payload']=checked_payload
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-default-'))
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def observed(data):
 if known_frames(data):return True
 if not data.endswith(b'\r\n'):return False
 history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
 assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'
 for line in data.splitlines(keepends=True):
  x=re.fullmatch(rb'\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] (wlbt: slsi_rx_debug: WF_FW_INFO: \|cpu PHY\|id 0x203C\|arg 0x00000003\|count 1\|timestamp) +\d+\|\r\n',line)
  if not x or history.count(b';'+x[1])<2:return False
 return bool(data)
sample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()
assert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'
frame=sample.split(b'recovery\n',1)[1]
assert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\r\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])
g['quiet_check']=quiet_check
exec(f.once(inspect.getsource(entry),"need(log.tell()==quiet,'UART still active before external start')","quiet_check(log,quiet,result,a,fd)"),g)
entry=g['acm_external_start']
wait_start=g['acm_window']
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
assert entry.__globals__['acm_payload'] is checked_payload
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a; test -d /boot/e850-isp-vblank-1517cafd; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+92
 signal('FTDI_READY '+str(limit))
def boot(m,a,fd,new,resume,integration,plan,candidate):
 text=a.read_uart(fd,240,lambda v:cold.boot_evidence(v,expected) or 'E850_BOOT_LOAD_FAILED' in v or 'Kernel panic' in v)
 assert cold.boot_evidence(text,expected),'default boot evidence incomplete; no automatic retry'
 text+=a.read_uart(fd,10)
 assert cold.boot_evidence(text,expected)
 ns['acm_uart_order'](text)
 signal('DEFAULT_ACM_ORDER_OK')
 text+=a.read_uart(fd,45)
 assert cold.boot_evidence(text,expected) and 'Kernel panic' not in text
 signal('DEFAULT_LATE_RX_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)'''
compile(body,'controller','exec')
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nextra=[f'test \"$(sha256sum /run/e850-check-efc9618befac/check.py|cut -c1-64)\" = 6f4ba425f690a95f573c2cd3bba0c5b5f87f5cd49a1bebd9bc85f43c7db76bdb && systemd-run --collect --unit=e850-isp-promote-7bbac878 --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I -B /run/e850-check-efc9618befac/check.py restart {boot} {limit}']\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\ntry:\n rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nexcept subprocess.TimeoutExpired as exc:\n rc,count=124,len(lines)\n stdout=(exc.stdout or b'').rpartition(b'\\n')[0]+b'\\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\\n'\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
  job=job.replace('extra=[f', 'limit='+str(limit)+'\nextra=[f')
  assert proc.poll() is None and 0<limit<10**8
  result=sp.run(['bash','-c',job],timeout=45)
  print('CONTROL',result.returncode,flush=True)
sys.exit(proc.wait())
OUTER
```

### 18:32 KST 결과

실기기 기본 전환 전 검사 통과. FTDI 수신 상태에서만 Wi-Fi 링크 소유자 설정을 배치하고 1517cafd와 기존 b6609ba6을 교환한 뒤 정상 재부팅한다. 아직 기본 부팅 완료 판정 전이다. 16fffd5. e850-platform-obs-efc9618befac.json a8653f1276f3dac357d38f61648ec436eb99b29fd284f66a79bf38f261424f6a, 39/39, #4379 연속, 온도 3회 최대 48°C, p24 여유 381488 KiB. 제어기는 검증한 6f4ba425…와 같은 파일을 restart로 실행한다. 저장 U-Boot 환경·커널·GPT 유지, 교환 후 이전 디렉터리는 /boot/e850-isp-vblank-1517cafd에 남는다. 실패 시 교환 유무와 두 전체 지문을 우선 확인한다. 수신기는 U-Boot 입력이 없고 기존 부팅 조건 확인 뒤 55초 추가 기록, 자동 재시도 없음.

### 정상 재부팅 후 UART 전체 기록·실행 모듈·무선 시작 순서·PC 원격 상태

WSL Ubuntu · SHA256 `36dc0855311a1d99735bc0d160a7a53280eea7226dcbb93849676d9b003d4aac`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/python3 -I - "$HOME/.local/share/e850-evidence/e850-isp-default-jhyaq6cy" <<'PY'
import sys,pathlib,hashlib
p=pathlib.Path(sys.argv[1])
assert p.resolve()==p and p.is_dir() and p.stat().st_uid==0
for q in sorted(p.iterdir()):
 if q.is_file() and not q.is_symlink() and q.stat().st_size<16777216:
  print(q.name,q.stat().st_size,hashlib.sha256(q.read_bytes()).hexdigest())
s=(p/'session.log').read_bytes().replace(b'\r',b'')
a=s.rfind(b'U-Boot 2026.01-dirty')
assert a>0
t=s[a:]
for code in (b'NOTICE:  LDFW Decryption success',b'Hit any key to stop autoboot:',b'46926148 bytes read in ',b'161412 bytes read in ',b'2764600 bytes read in ',b'Kernel command line:',b'OV5647 ISP modules selected for this boot',b'[stage1-storage] Handing PID1',b'USB_STATE=CONFIGURED',b'Kernel panic',b'BUG:',b'Call trace:',b'EXT4-fs error',b'Unknown key',b'Unknown lvalue',b'failed to enable ep0',b'=> '):
 print('UART',code.decode(),t.count(code))
print('UART_RESTART',s[:a].count(b'Restarting system'),s[:a].count(b'All filesystems unmounted.'))
PY
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64);echo OBS=STARTSHA:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64);echo OBS=SYSTEM:$(systemctl is-system-running || true):$(wc -l </proc/modules):$(cut -d. -f1 /proc/uptime);echo OBS=P24:$(cat /sys/fs/ext4/mmcblk0p24/errors_count):$(df -k /boot|tail -1|awk '{print $4}');echo OBS=EXT4:$(dmesg|grep -ci 'EXT4-fs.*recovery complete'||true)","for p in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py /opt/e850-camera/e850-camera.py /opt/e850-isp/e850-isp.py /sys/module/ems/notes/.note.gnu.build-id /sys/module/fimc_is/notes/.note.gnu.build-id /sys/module/is_cis_ov5647/notes/.note.gnu.build-id; do echo OBS=ID:$p:$(sha256sum \"$p\"|cut -c1-64);done","for p in e850-isp@e850 e850-isp-icon@e850 e850-camera@e850 e850-camera-icon@e850 e850-wifi e850-access e850-xfce@e850 e850-platform e850-poweroff.socket;do echo OBS=UNIT:$p:$(systemctl show \"$p\" -p ActiveState -p SubState -p Result --value|tr '\\n' ',');done","for p in 14410000.is_sensor1 14430000.exynos_is;do d=/sys/bus/platform/devices/$p;echo OBS=CAM:$p:$(cat $d/power/runtime_status):$(cat $d/power/runtime_usage);done;echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=CAMERA:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=HEAP:$(stat -c %a.%u.%g /dev/dma_heap/system-uncached);echo OBS=START:$(wc -c </run/e850-platform-startup.kmsg);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)","echo OBS=OV:$(dmesg|grep -ic 'single OV5647 front module'||true);echo OBS=CAL_SKIP:$(dmesg|grep -ic 'not used EEPROM/OTP cal'||true);echo OBS=CAL_FAIL:$(dmesg|grep -icE '(EEPROM|OTP|load_cal|apply_tune_set).*(fail|crc err)'||true);echo OBS=ISP_REQ:$(dmesg|grep -icE 'setfile_ov5647.bin|is_lib.bin|is_rta.bin'||true);echo OBS=DEFER:$(wc -l </sys/kernel/debug/devices_deferred);echo OBS=UART:$(cat /sys/class/tty/console/active|tr ' ' '_');echo OBS=KMSG:$(test -r /dev/kmsg && echo readable || echo unavailable)","p=/run/e850-desktop-e850/workspace/Desktop;for n in OV5647.desktop OV5647-ISP.desktop PowerOff.desktop;do echo OBS=ICON:$n:$(test -x \"$p/$n\" && echo yes || echo no);done;echo OBS=FWDIR:$(cat /sys/module/firmware_class/parameters/path);echo OBS=LISTENER:$(find /run/e850-camera -type s 2>/dev/null|wc -l)","for p in /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz /boot/e850-isp-vblank-1517cafd/trial-initramfs.cpio.gz /etc/systemd/network/20-wlan0.network.d/30-e850-link-owner.conf;do echo OBS=SAVED:$p:$(sha256sum \"$p\"|cut -c1-64);done; echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=NETWORK:$(cat /sys/class/net/wlan0/operstate):$(wpa_cli -i wlan0 status 2>/dev/null|sed -n 's/^wpa_state=//p'):$(ip -4 -o addr show dev wlan0|wc -l)","journalctl -b --no-pager -o short-monotonic -u systemd-networkd -u e850-wifi|grep -E 'wlan0: (Link UP|Configuring with|Gained|Link DOWN)|WLAN_(THERMAL.*zone=G3D|BOOT_STOP|MMC_PENDING|MMC_READBACK_OK|KMSG_|DRIVER_READY)'|sed -E 's/\\].*(wlan0: |WLAN_)/] \\1/'|tr -c 'a-zA-Z0-9:=./,@+_\\n-' '_'|cut -c1-132|sed 's/^/OBS=WHEN:/' ;echo OBS=VER:$(systemctl --version|head -1|awk '{print $2}');echo OBS=FAILED:$(systemctl --failed --no-legend --no-pager --plain|awk '{print $1}'|tr '\\n' ,)","echo OBS=REGISTER:$(networkctl status wlan0 --no-pager 2>/dev/null|awk '/Activation Policy:/{print $NF}');echo OBS=WHEN_UP:$(journalctl -b -u e850-wifi -o cat --no-pager|grep -c 'before_phy zone=G3D'||true);echo OBS=DYNAMIC:$(ip -4 -o addr show dev wlan0 scope global dynamic|wc -l);echo OBS=OWNER:$(systemctl show e850-isp@e850 -p NRestarts --value):$(find /run/e850-isp -type s|wc -l);echo OBS=CLOCK:$(timedatectl show --property=Timezone --property=NTPSynchronized --value | tr '\\n' ,);echo OBS=BOOTLOG:$(journalctl -k -b -o cat --no-pager|grep -Fc 'OV5647 ISP modules selected for this boot'||true)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
r=$?
powershell.exe -NoProfile -NonInteractive -Command '
$ErrorActionPreference="Stop"
$ssh = @(Get-Process -Name ssh -ErrorAction SilentlyContinue)
$vnc = @(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
"SSH "+$ssh.Count+" VIEWER "+$vnc.Count
$tcp = @(Get-NetTCPConnection -ErrorAction Stop)
"SSH_UP "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.RemotePort -eq 2222 -and $_.State -eq "Established"}).Count
"TUNNEL "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.LocalAddress -eq "127.0.0.1" -and $_.LocalPort -eq 15990 -and $_.State -eq "Listen"}).Count
"VIEW "+@($tcp|Where-Object {$vnc.Id -contains $_.OwningProcess -and $_.RemoteAddress -eq "127.0.0.1" -and $_.RemotePort -eq 15990 -and $_.State -eq "Established"}).Count
'
exit "$r"
```

### 18:34 KST 결과

수신 전용 UART에서 정상 기본 부팅을 확인했다. 1517cafd 기본 파일과 이전 b6609ba6 복구본, 적용된 모듈, 두 카메라 아이콘, 최초 무선 기동 시각과 PC 터널을 대조한다. 66dd2c0. e850-isp-default-jhyaq6cy, e850-platform-obs-3ff12d2998a6.json 2be539eef73276a2910d32144f9333ac4afa0a6735fd6c6ab30d425592d9ffb2. FTDI_READY 1100, CONTROL 0, DEFAULT_ACM_ORDER_OK 및 DEFAULT_LATE_RX_OK. U-Boot 명령이나 키 송신 없음. COM12 후속 관측은 기존 boot ID 거부, 10개 최대 956 B 사전 점검. DC 단독 기동은 별도이다.

### 사용자가 Power Off를 누를 때 FTDI 수신 전용 종료 관측

WSL Ubuntu · SHA256 `3204b610574a42560fd170d465ef337817e42cc5a027a2a2f4cc878a94ae796f`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$(id -u)" "$(id -g)" <<'PY'
from pathlib import Path as P
import hashlib,os,sys,time,runpy,termios,select,tempfile,stat
os.umask(0o077)
p=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'
ns=runpy.run_path(str(p))
base=P.home()/'.local/share/e850-evidence'
uid=int(sys.argv[1]);gid=int(sys.argv[2])
assert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base
fd,attrs=ns['uart']()
try:
 os.setgroups([]);os.setgid(gid);os.setuid(uid)
 assert os.geteuid()==uid
 k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-shutdown-',suffix='.log')
 path=P(n)
 with os.fdopen(k,'wb',buffering=0) as out:
  stop=path.with_suffix('.done')
  assert not stop.exists()
  tail=b''
  end=time.monotonic()+300
  print('RX_READY',path.name,flush=True)
  while time.monotonic()<end and out.tell()<6000000:
   if select.select([fd],[],[],.20)[0]:
    b=os.read(fd,8192)
    if not b:raise RuntimeError('FTDI lost')
    out.write(b)
    tail=(tail+b)[-100000:]
    if b'reboot: Power down' in tail:break
   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break
  out.flush()
finally:
 termios.tcsetattr(fd,termios.TCSANOW,attrs)
 os.close(fd)
b=path.read_bytes()
print('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)
markers=(b"Remounting '/' read-only",b'All filesystems unmounted.',b'systemd-shutdown[1]: Powering off.',b'reboot: Power down')
print('CHECK',[b.find(x) for x in markers],flush=True)
assert all(x in b for x in markers) and not any(x in b for x in (b'Kernel panic',b'EXT4-fs error',b'Buffer I/O error',b'BUG:',b'JBD2: Detected IO errors'))
print('ORDERLY_OFF_OK',flush=True)
PY
```

### 18:35 KST 결과

기본 부팅 실물 통과. 1517cafd 기본, b6609ba6 복구본으로 교환됐으며 77개 적재, 실패 유닛 0, Wi-Fi 자동 인증과 PC SSH·터널·VNC 각 1개, 아이콘 3개 확인. 사용자가 현장에 있어 GUI로 정상 종료 후 독립 DC 절차를 진행한다. a91639b. FTDI e850-isp-default-jhyaq6cy/session.log 249578 B 9745b4d0d2c707660aa1487f6190ada0f604756eaa6aaa2ca11225b79f0520b7, 자동 선택 ISP 한 번, U-Boot 프롬프트 0. COM12 e850-platform-obs-cc6e11014e53.json 7762189115cc24228931b94636cb06150e352498aab91e76f16cb8680a740bb6. 새 부팅 b77a1d35, 7개 지문 일치, ext4 0, PM suspended 0, DVFS 1, 41/40/40°C, poweroff.socket listening. networkd manual, 준비 3회 완료 후 37.044초에 UP, 38.430초에 carrier, 동적 IPv4 1, 시각 동기화 완료. 후속 수신기는 기존 FTDI 열기와 정상 종료 4개 원문 조건을 사용하며 보드 송신이 없다.

### Windows 자동 뷰어 관측 구문 검사

WSL Ubuntu · SHA256 `f2407548bfd045b71bdf50e2a1685663ac642f63a102b8aa1fc52149db926560`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$e=$null;$t=$null;[void][System.Management.Automation.Language.Parser]::ParseInput([Console]::In.ReadToEnd(),[ref]$t,[ref]$e);if($e.Count){$e.Count;exit 1};"PS_PARSE_OK"' <<'POWERSHELL'
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$log=Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1
if(!$log){throw "Missing log"}
$clock=[Diagnostics.Stopwatch]::StartNew()
while($clock.Elapsed.TotalSeconds -lt 165){
 $tail=Get-Content -LiteralPath $log.FullName -Tail 1
 if(@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue).Count -eq 1 -and @([IO.Ports.SerialPort]::GetPortNames()|Where-Object {$_ -eq "COM12"}).Count -eq 0){break}
 Start-Sleep -Seconds 3
}
"EndUTC="+[DateTime]::UtcNow.ToString("o")
"Elapsed="+[int]$clock.Elapsed.TotalSeconds
$stream=[IO.File]::Open($log.FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
try{
 $mem=New-Object IO.MemoryStream
 $stream.CopyTo($mem)
 $mem.Position=0
 "PrefixBytes="+$mem.Length
 "PrefixSHA="+(Get-FileHash -InputStream $mem).Hash
}finally{$stream.Dispose();$mem.Dispose()}
$ws=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
foreach($w in $ws){
 $p=Get-CimInstance Win32_Process -Filter ("ProcessId="+$w.Id)
 $parent=Get-CimInstance Win32_Process -Filter ("ProcessId="+$p.ParentProcessId)
 $auto=($parent.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect")
 $manual=($parent.CommandLine -match "Open-E850\.ps1")
 $links=@(Get-NetTCPConnection -OwningProcess $w.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
 "VNC auto=$auto manual=$manual connected=$links responsive="+$w.Responding
}
$d=Join-Path $env:LOCALAPPDATA E850Remote
$autoPath=Join-Path $d "Open-E850-Auto.ps1"
$startup=Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"
if(!(Test-Path $startup)){throw "Missing shortcut"}
$lnk=(New-Object -ComObject WScript.Shell).CreateShortcut($startup)
"Match="+($lnk.TargetPath -eq (Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe") -and $lnk.Arguments -ceq ("-NoLogo -NoProfile -NonInteractive -File "+[char]34+$autoPath+[char]34+" -AutoConnect"))
"SHA="+(Get-FileHash $autoPath).Hash
"VPN="+(Get-Service Tailscale).Status
$k="HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder"
if(Test-Path $k){
 $v=(Get-Item $k).GetValue("E850 Remote.lnk")
 if($null -eq $v){"Override=absent"}else{"OverrideByte="+[int]$v[0]}
}else{"OverrideKey=absent"}
"PowerShell="+$PSVersionTable.PSVersion.Major
"Policy="+(Get-ExecutionPolicy)
"AutoPrograms="+@(Get-CimInstance Win32_Process -Filter ("Name="+[char]39+"powershell.exe"+[char]39)|Where-Object{$_.CommandLine -match "(?i)-File\s+`"[^`"]+\\Open-E850-Auto\.ps1`"\s+-AutoConnect\s*$"}).Count
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
POWERSHELL
```

### 보드 독립 POWER 시 PC 원격 세션과 자동 접속 부모 프로세스 확인

WSL Ubuntu · SHA256 `32c5ce5ed038f4afac4b452d3687e454437ab4b6f4c97784aa016f76177ccff9`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$log=Get-ChildItem -LiteralPath $d -Filter "*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1
if(!$log){throw "Missing log"}
$clock=[Diagnostics.Stopwatch]::StartNew()
while($clock.Elapsed.TotalSeconds -lt 165){
 $tail=Get-Content -LiteralPath $log.FullName -Tail 1
 if(@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue).Count -eq 1 -and @([IO.Ports.SerialPort]::GetPortNames()|Where-Object {$_ -eq "COM12"}).Count -eq 0){break}
 Start-Sleep -Seconds 3
}
"EndUTC="+[DateTime]::UtcNow.ToString("o")
"Elapsed="+[int]$clock.Elapsed.TotalSeconds
$stream=[IO.File]::Open($log.FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
try{
 $mem=New-Object IO.MemoryStream
 $stream.CopyTo($mem)
 $mem.Position=0
 "PrefixBytes="+$mem.Length
 "PrefixSHA="+(Get-FileHash -InputStream $mem).Hash
}finally{$stream.Dispose();$mem.Dispose()}
$ws=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
foreach($w in $ws){
 $p=Get-CimInstance Win32_Process -Filter ("ProcessId="+$w.Id)
 $parent=Get-CimInstance Win32_Process -Filter ("ProcessId="+$p.ParentProcessId)
 $auto=($parent.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect")
 $manual=($parent.CommandLine -match "Open-E850\.ps1")
 $links=@(Get-NetTCPConnection -OwningProcess $w.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
 "VNC auto=$auto manual=$manual connected=$links responsive="+$w.Responding
}
$d=Join-Path $env:LOCALAPPDATA E850Remote
$autoPath=Join-Path $d "Open-E850-Auto.ps1"
$startup=Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"
if(!(Test-Path $startup)){throw "Missing shortcut"}
$lnk=(New-Object -ComObject WScript.Shell).CreateShortcut($startup)
"Match="+($lnk.TargetPath -eq (Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe") -and $lnk.Arguments -ceq ("-NoLogo -NoProfile -NonInteractive -File "+[char]34+$autoPath+[char]34+" -AutoConnect"))
"SHA="+(Get-FileHash $autoPath).Hash
"VPN="+(Get-Service Tailscale).Status
$k="HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder"
if(Test-Path $k){
 $v=(Get-Item $k).GetValue("E850 Remote.lnk")
 if($null -eq $v){"Override=absent"}else{"OverrideByte="+[int]$v[0]}
}else{"OverrideKey=absent"}
"PowerShell="+$PSVersionTable.PSVersion.Major
"Policy="+(Get-ExecutionPolicy)
"AutoPrograms="+@(Get-CimInstance Win32_Process -Filter ("Name="+[char]39+"powershell.exe"+[char]39)|Where-Object{$_.CommandLine -match "(?i)-File\s+`"[^`"]+\\Open-E850-Auto\.ps1`"\s+-AutoConnect\s*$"}).Count
"Serial="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")

'
```

### 18:37 KST 결과

사용자 GUI 정상 종료를 FTDI로 확인했다. DC·센서만 남긴 독립 POWER 부팅과 수동 두 아이콘 확인으로 넘어간다. 29d7031. e850-isp-shutdown-a2q3r0bl.log 5421 B 16a6547bd120fad02ba73dcc94afc7a6036c912fb158b68f93cd530c6ce8560a. 읽기 전용 전환, 전체 해제, Powering off, Power down 오프셋 1437/1631/2629/5206. 오류 표지 0. 사용자가 직접 분리·전원을 조작한다. PC는 자동 접속기의 기존 프로세스만 관측하며 뷰어 수동 연결과 보드 제어는 없다.

### 기존 두 부팅 거부, 독립 운용 서비스·센서 지문·시계 관측

WSL Ubuntu · SHA256 `c366a8eec29bd6eda0bcb94c356776dd285c30142e2176d5dfe5be153cc71410`

```bash
python3 -I - read <<'PY'
import sys
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-retrieve-err-',delete=False) as f:
   f.write(r.stderr);print(P(f.name).name)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
import re
boot=ssh('head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64').decode().strip()
import re
assert re.fullmatch('[a-f0-9]{64}',boot) and boot not in ('b77a1d35fbd01a55a82d020fbec91f8d3986cf16823cd659b80a561170a8f78c','7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a')
print('BOOT',boot,flush=True)
assert re.fullmatch('[0-9a-f]{64}',boot) and boot not in ('31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819','1798db48b7c25bb7bd5ac734b7e2aa1c57225903a66deb76843c2ac0494a182a')
assert boot not in ('b9131a0ae7833f630d5a0169eddd3069f0927f69f5cec740ce9ae74173ae394f','76283b105d376ebe7dd3d719a1210f40d0922892a132c4bd2644cd36f1bda7fb')
print('BOOT',boot,flush=True)
code=r'''import json,subprocess as s,os,pwd,hashlib,sys
from pathlib import Path as p
v=lambda q:p(q).read_text().strip()
boot=hashlib.sha256(v('/proc/sys/kernel/random/boot_id').encode()).hexdigest()
assert boot==sys.argv[1] and os.getuid()==1000
def run(*a):
 return s.check_output(a,text=True,timeout=6).strip()
state={}
for unit in ['fake-hwclock','systemd-timesyncd','e850-poweroff.socket','e850-power-icon@e850','e850-platform','e850-wifi','wpa_supplicant@wlan0','e850-remote-dns','e850-tailscaled','e850-access','e850-desktop@e850','e850-xfce@e850','e850-isp@e850','e850-isp-icon@e850']:
 row=dict(x.split('=',1) for x in run('systemctl','show',unit,'-p','ActiveState','-p','NRestarts','-p','ActiveEnterTimestampMonotonic').splitlines())
 state[unit]=[row['ActiveState'],int(row.get('NRestarts','0')),round(float(row['ActiveEnterTimestampMonotonic'])/1e6,3)]
d={'boot':boot,'units':state,'uptime':int(float(v('/proc/uptime').split()[0])),'sys':s.run(['systemctl','is-system-running'],text=True,capture_output=True,timeout=7).stdout.strip(),'net':v('/sys/class/net/wlan0/carrier'),'cpu':v('/sys/devices/system/cpu/online'),'root':run('findmnt','-rn','-o','SOURCE,FSTYPE','/'),'storage':int(v('/sys/fs/ext4/mmcblk0p24/errors_count')),'cam_freq':int(v('/sys/class/devfreq/17000040.devfreq_cam/cur_freq')),'runtime':[v('/sys/bus/platform/devices/'+dev+'/power/runtime_status') for dev in ('14410000.is_sensor1','14430000.exynos_is')]}
for path in ('/sys/class/udc/13600000.dwc3/state','/sys/class/drm/card0-HDMI-A-1/status'):
 try:d[p(path).parent.name]=v(path)
 except OSError:d[p(path).parent.name]='unavailable'
d['idle']=p('/run/e850-camera/preview.sock').is_socket() and not p('/run/e850-camera/latest').exists()
d['isp_icon']=hashlib.sha256(p('/run/e850-desktop-e850/workspace/Desktop/OV5647-ISP.desktop').read_bytes()).hexdigest()
d['isp_module']=hashlib.sha256(p('/sys/module/fimc_is/notes/.note.gnu.build-id').read_bytes()).hexdigest()
d['sensor_module']=hashlib.sha256(p('/sys/module/is_cis_ov5647/notes/.note.gnu.build-id').read_bytes()).hexdigest()
d['icon']=hashlib.sha256(p('/run/e850-desktop-e850/workspace/Desktop/OV5647.desktop').read_bytes()).hexdigest()
d['dns']=hashlib.sha256(p('/etc/systemd/system/e850-remote-dns.service').read_bytes()).hexdigest()
d['netdev']=sorted(i for i in os.listdir('/sys/class/net') if i in ('wlan0','tailscale0','eth0','usb0') and v('/sys/class/net/'+i+'/operstate') in ('up','unknown'))
import time
d['floor']=int(p('/etc/fake-hwclock.data').stat().st_mtime)
d['rtc']=v('/sys/class/rtc/rtc0/since_epoch')
d['tz']=run('date','+%Z%z')
d['timezone']=v('/etc/timezone')
d['power']=hashlib.sha256(p('/run/e850-desktop-e850/workspace/Desktop/PowerOff.desktop').read_bytes()).hexdigest() if p('/run/e850-desktop-e850/workspace/Desktop/PowerOff.desktop').is_file() else 'missing'
d['power_socket']=p('/run/e850-poweroff.sock').is_socket()
d['helper']=p('/usr/bin/xfce4-mime-helper').is_file() and 'FileManager=thunar' in v('/etc/xdg/xfce4/helpers.rc').splitlines()
d['tmu']={v(z/'type'):[int(v(z/'temp')),v(z/'mode')] for z in p('/sys/class/thermal').glob('thermal_zone*')}
d['clock']=run('timedatectl','show','-p','NTPSynchronized','--value')
d['boot_sync']=p('/run/systemd/timesync/synchronized').exists()
d['failed']=len(run('systemctl','--failed','--no-pager','--no-legend','--plain').splitlines())
d['issues']=[q.split()[0] for q in run('systemctl','--failed','--no-pager','--no-legend','--plain').splitlines() if q.split() and q.split()[0].startswith(('e850-','systemd-','wpa','fake-'))]
d['jobs']=[q.split()[1] for q in run('systemctl','list-jobs','--no-legend','--no-pager').splitlines() if len(q.split())>=2 and q.split()[1].startswith(('e850-','systemd-','wpa','fake-'))][:8]
d['time']=time.time()
print(json.dumps(d))
'''
compile(code,'effective','exec')
import time
begin=time.time()
z=json.loads(ssh('python3 -I - '+boot,code.encode()))
end=time.time()
w=int(s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()']).strip())
z.update(host_window=[begin,end],estimated_lag=[round(begin-z['time'],3),round(end-z['time'],3)],pc_time=w)
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-clock-',suffix='.json',delete=False) as f:
 b=json.dumps(z,sort_keys=True,indent=2).encode()
 f.write(b)
 print(P(f.name).name,len(b),hashlib.sha256(b).hexdigest())
print(z)
assert z['isp_icon']=='c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3' and z['sensor_module']=='55b852f77a83aaa42b4bc05e88a614954f3e69c30aa5b8d384855449eaaa958f' and z['isp_module']=='16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5'
assert z['sys']=='running' and z['net']=='1' and z['cpu']=='0-7' and z['storage']==0 and z['root']=='/dev/mmcblk0p24 ext4'
assert all(u[0]=='active' and u[1]==0 and u[2]>0 for u in z['units'].values())
assert z['13600000.dwc3']=='not attached' and len(z['tmu'])==3 and all(5000<=v[0]<76000 and v[0]!=10000 and v[1]=='enabled' for v in z['tmu'].values())
assert z['failed']==0 and z['timezone']=='Asia/Seoul' and z['tz']=='KST+0900'
assert z['helper'] and z['power_socket'] and z['power']=='278fcdba27a949d9ea6f3ba2e8da6feba973b99f0032502eaea1bce78cb678d8'
assert z['icon']=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
assert z['clock']=='yes' and z['boot_sync'] and abs(end-w/1000)<4 and begin-1<z['time']<end+1
PY
```

### 사용자가 직접 연 ISP 640×480 창만 두 장 받아 개인 증거로 기록

WSL Ubuntu · SHA256 `13051671b16a1fc37b0c1f012b882d89825f20180d871a982d67b9d1e9c9744f`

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
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=285)
 if r.returncode or r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-cold-obs-err-',delete=False) as f:f.write(r.stderr);print(P(f.name).name)
  raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
import base64,zlib,struct,array,time
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and s==b'OV5647 ISP':matches.append((w,s))
 return matches
lib=c.CDLL('libX11.so.6')
ptr=c.c_void_p
def fn(name,restype,*args):
 f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f
op=fn('XOpenDisplay',ptr,c.c_char_p)
grab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)
pixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)
dispose=fn('XDestroyImage',c.c_int,ptr)
close=fn('XCloseDisplay',c.c_int,ptr)
def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
def snapshot(window):
 rootid=L();xx=I();yy=I();ww=U();hh=U();border=U();depth=U()
 geom=fn('XGetGeometry',I,D,L,PTR(L),PTR(I),PTR(I),PTR(U),PTR(U),PTR(U),PTR(U))
 assert geom(display,window,*[c.byref(x) for x in (rootid,xx,yy,ww,hh,border,depth)])
 w,h=ww.value,hh.value
 assert (w,h,depth.value)==(640,480,24)
 assert live({window})
 d=op(None)
 assert d
 try:
  img=grab(d,window,0,0,w,h,0xffffff,2)
  assert img
  try:
   raw=b''.join(b'\0'+b''.join((pixel(img,x,y)&0xffffff).to_bytes(3,'big') for x in range(w)) for y in range(h))
  finally:dispose(img)
 finally:close(d)
 assert len(set(raw))>12
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')

assert hashlib.sha256((desk/'OV5647.desktop').read_bytes()).hexdigest()=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
assert hashlib.sha256((desk/'OV5647-ISP.desktop').read_bytes()).hexdigest()=='c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3'
def cam():
 return int(P('/sys/class/devfreq/17000040.devfreq_cam/cur_freq').read_text())
def running():
 return all((P('/sys/bus/platform/devices')/x/'power/runtime_status').read_text().strip()=='active' for x in ('14410000.is_sensor1','14430000.exynos_is'))
for k in range(240):
 if k%5==0:thermal()
 present=live(windows())
 if len(present)==1 and running() and not P('/run/e850-isp/preview.sock').exists():break
 time.sleep(.35)
else:raise RuntimeError('no active ISP preview')
win=present[0][0]
q=[]
for _ in range(5):
 assert live(windows())==present and running()
 q.append([time.monotonic_ns(),cam(),thermal()])
 time.sleep(.2)
first=snapshot(win)
time.sleep(.45)
final=snapshot(win)
q.append([time.monotonic_ns(),cam(),thermal()])
meta=dict(first_temp=start,final_temp=thermal(),rows=q,boot=sys.argv[1],name='OV5647 ISP',runtime=running())
for k,pic in (('first',first),('final',final)):
 meta[k]=base64.b64encode(pic).decode()
print(json.dumps(meta))
'''
compile(code,'observe','exec')
boot=ssh('head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64').decode().strip()
import re
assert re.fullmatch('[a-f0-9]{64}',boot) and boot not in ('b77a1d35fbd01a55a82d020fbec91f8d3986cf16823cd659b80a561170a8f78c','7bbac8783c1c58abcced7adfdcd0e276a5151e2b90dee791696258bd8caf200a')
print('BOOT',boot,flush=True)
result=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-isp-'))
print('EVIDENCE',result.name,flush=True)
meta=json.loads(ssh('python3 -I - '+boot,code.encode()))
def save(name,b):
 with (result/name).open('xb') as f:f.write(b)
 print(name,len(b),hashlib.sha256(b).hexdigest())
def unpack(b):
 assert b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',b[16:24])==(640,480)
 data=zlib.decompress(b[41:41+int.from_bytes(b[33:37],'big')])
 assert len(data)==480*1921 and not any(data[::1921])
 return b''.join(data[i+1:i+1921] for i in range(0,len(data),1921))
imgs=[]
for key in ('first','final'):
 b=base64.b64decode(meta.pop(key),validate=True)
 save('xfce-'+key+'.png',b)
 imgs.append(unpack(b))
q=meta['rows']
meta['changed_bytes']=sum(a!=b for a,b in zip(*imgs))
meta['chroma_bytes']=sum(a!=b for a,b in zip(imgs[0][0::3],imgs[0][2::3]))
save('metrics.json',json.dumps(meta,indent=2).encode())
print('ISP_CAM',sorted(set(x[1] for x in q)),'MAX',max(x[2] for x in q),'DIFF',meta['changed_bytes'],'CHROMA',meta['chroma_bytes'],flush=True)
assert meta['runtime'] and min(x[1] for x in q)>0 and meta['boot']==boot
assert meta['changed_bytes'] and meta['chroma_bytes'] and max(v[-1] for v in q)<76000
PY
```

### 18:39 KST 결과

사용자가 USB·UART 없이 DC만 연결하고 POWER를 한 번 눌러 동작등이 켜졌다고 확인했다. 로그인된 유선 Windows PC의 기존 자동 접속기와 두 아이콘을 확인 중이다. a121127. 최초 관측 시점의 PC SSH·뷰어는 0개였다. 새 부팅 ID를 확인하며 관측기는 앱을 직접 열지 않는다. 이전 실제 X11 촬영·상태 관측 코드에서 ISP 창 이름과 모듈 식별을 분리하고 자식 3765/4585 B를 컴파일했다. 센서와 IS 활성, 점유 소켓, 화면 크기, 표본 차이 및 CAM 보고값을 검증한다. 화면 원본은 WSL 사용자 전용이다.

### 18:40 KST 결과

사용자의 DC 단독 POWER 뒤 유선 PC 자동 뷰어가 실행되고 터널에 연결됐다. 새 부팅값과 수동 카메라 화면을 확인한다. 7ec8e11. PC 자동 접속기의 부모 프로세스와 연결 확인. VNC auto=True manual=False connected=1 responsive=True, Serial=False, 시작 바로가기 일치, VPN Running, 자동 실행 프로세스 1개. Windows 실행기 SHA256 5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10, 관측한 로그 앞 2795 B 65369D8ED4245D09DCFCB8A20E7D143F0918E799FC147922D1125521BCF349C0. 관측 시간 133초에는 사용자의 분리 준비가 포함되어 POWER 뒤 접속 지연으로 쓰지 않는다.

### 동일 독립 기동에서 ISP 종료와 두 수신 소켓·CAM·절전 복귀

WSL Ubuntu · SHA256 `c3f4919542dbf923b8ffe7dfd0987910de6657abb1bc5155863b937ca7cc0d8a`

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
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and (s.startswith(b'OV5647  |  LIVE #') or s==b'OV5647 ISP'):matches.append((w,s))
 return matches
def v(path):return P(path).read_text().strip()
def devices():return [v('/sys/bus/platform/devices/'+i+'/power/runtime_status') for i in ('14410000.is_sensor1','14430000.exynos_is')]
def read():
 return {'active':len(live(windows())),'latest':P('/run/e850-camera/latest').exists(),'ready':all(P('/run/e850-'+t+'/preview.sock').is_socket() for t in ('camera','isp')),'freq':int(v('/sys/class/devfreq/17000040.devfreq_cam/cur_freq')),'devices':devices(),'max':thermal()}
def released(x):
 return x['active']==0 and not x['latest'] and x['ready'] and x['freq']==650000 and x['devices']==['suspended','suspended']
def run(*a):
 return sp.check_output(a,text=True,timeout=6).strip()
samples=[]
for i in range(150):
 t=read()
 samples.append(t)
 if released(t) and len(samples)>1 and released(samples[-2]):break
 time.sleep(.5)
units=['e850-isp@e850','e850-isp-icon@e850','e850-xfce@e850','e850-access','e850-wifi','e850-tailscaled']
d={'samples':samples,'boot':sys.argv[1],'uptime':v('/proc/uptime').split()[0],'restarts':run('systemctl','show','-p','NRestarts','--value',*units).split(),'active':run('systemctl','is-active',*units).split(),'failed':len(run('systemctl','--failed','--no-legend','--no-pager','--plain').splitlines()),'storage':int(v('/sys/fs/ext4/mmcblk0p24/errors_count')),'usb':v('/sys/class/udc/13600000.dwc3/state'),'net':v('/sys/class/net/wlan0/carrier')}
print(json.dumps(d))
'''
compile(code,'post','exec')
d=json.loads(ssh('python3 -I - bca40651710653f960179bbf818433aeee3195096f15bf27f453b4bc0c264bfd',code.encode()))
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-released-',suffix='.json',delete=False) as f:
 b=json.dumps(d,sort_keys=True,indent=2).encode()
 f.write(b)
 print(P(f.name).name,len(b),hashlib.sha256(b).hexdigest())
q=d.pop('samples')
print(d,len(q),q[-1],max(x['max'] for x in q))
assert len(q)>1 and all(x['active']==0 and not x['latest'] and x['ready'] and x['freq']==650000 and x['devices']==['suspended','suspended'] for x in q[-2:])
assert d['failed']==d['storage']==0 and d['active']==['active']*6 and d['restarts']==['0']*6 and d['net']=='1' and d['usb']=='not attached'
PY
```

### 동일한 사용자 Xfce 세션의 RAW10 촬영·창 전환·프레임 증거

WSL Ubuntu · SHA256 `3f9feb44bd083d74e398de23589b07e82a7fa79ae26c50bbe0235ee02d302e73`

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
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=285)
 if r.returncode or r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-cold-obs-err-',delete=False) as f:f.write(r.stderr);print(P(f.name).name)
  raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
import base64,zlib,struct,array,time
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and s.startswith(b'OV5647  |  LIVE #'):matches.append((w,s))
 return matches
lib=c.CDLL('libX11.so.6')
ptr=c.c_void_p
def fn(name,restype,*args):
 f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f
op=fn('XOpenDisplay',ptr,c.c_char_p)
grab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)
pixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)
dispose=fn('XDestroyImage',c.c_int,ptr)
close=fn('XCloseDisplay',c.c_int,ptr)
def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
def snapshot(window):
 rootid=L();xx=I();yy=I();ww=U();hh=U();border=U();depth=U()
 geom=fn('XGetGeometry',I,D,L,PTR(L),PTR(I),PTR(I),PTR(U),PTR(U),PTR(U),PTR(U))
 assert geom(display,window,*[c.byref(x) for x in (rootid,xx,yy,ww,hh,border,depth)])
 w,h=ww.value,hh.value
 assert (w,h,depth.value)==(640,480,24)
 assert live({window})
 d=op(None)
 assert d
 try:
  img=grab(d,window,0,0,w,h,0xffffff,2)
  assert img
  try:
   raw=b''.join(b'\0'+b''.join((pixel(img,x,y)&0xffffff).to_bytes(3,'big') for x in range(w)) for y in range(h))
  finally:dispose(img)
 finally:close(d)
 assert len(set(raw))>12
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')

assert hashlib.sha256((desk/'OV5647.desktop').read_bytes()).hexdigest()=='2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8'
latest=P('/run/e850-camera/latest')
def slot(full):
 with latest.open('rb') as f:
  q=os.fstat(f.fileno())
  assert q.st_uid==0 and stat.S_IMODE(q.st_mode)==0o640 and stat.S_ISREG(q.st_mode) and q.st_size==614416
  fcntl.flock(f,fcntl.LOCK_SH)
  seq,stamp=struct.unpack('<QQ',f.read(16))
  raw=f.read() if full else b''
  fcntl.flock(f,fcntl.LOCK_UN)
 assert seq>0 and 0<=time.monotonic_ns()-stamp<=1500000000
 return [seq,stamp],raw
def info(win):
 t=live({win} & windows())
 assert len(t)==1
 m=re.fullmatch(rb'OV5647  \|  LIVE #(\d+)  \|  (\d+\.\d+) fps  \|  RAW10 software color',t[0][1])
 assert m
 return [int(m[1]),float(m[2])]
def cam():
 return int(P('/sys/class/devfreq/17000040.devfreq_cam/cur_freq').read_text())
before=cam()
for i in range(252):
 if i%5==0:thermal()
 current=live(windows())
 if current and latest.exists():break
 time.sleep(.4)
else:raise RuntimeError('no active preview')
assert len(current)==1
win=current[0][0]
q=[]
for k in range(24):
 entry,_=slot(False)
 q.append([*info(win),*entry,cam(),thermal()])
 time.sleep(.25)
first=snapshot(win)
r,raw=slot(True)
time.sleep(.5)
final=snapshot(win)
meta=dict(before=before,first_temp=start,final_temp=thermal(),rows=q,raw_slot=r)
for k,pic in (('first',first),('final',final),('raw',raw)):
 meta[k]=base64.b64encode(pic).decode()
print(json.dumps(meta))
'''
compile(code,'observe','exec')
result=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-visible-'))
print('EVIDENCE',result.name,flush=True)
meta=json.loads(ssh('python3 -I - bca40651710653f960179bbf818433aeee3195096f15bf27f453b4bc0c264bfd',code.encode()))
def save(name,b):
 with (result/name).open('xb') as f:f.write(b)
 print(name,len(b),hashlib.sha256(b).hexdigest())
def unpack(b):
 assert b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',b[16:24])==(640,480)
 data=zlib.decompress(b[41:41+int.from_bytes(b[33:37],'big')])
 assert len(data)==480*1921 and not any(data[::1921])
 return b''.join(data[i+1:i+1921] for i in range(0,len(data),1921))
imgs=[]
for key in ('first','final','raw'):
 b=base64.b64decode(meta.pop(key),validate=True)
 if key=='raw':
  save('preview-640x480.bggr10le',b)
  a=array.array('H',b)
  assert len(a)==640*480 and min(a)<max(a)<=1023
  print('RAW10',min(a),max(a))
 else:
  save('xfce-'+key+'.png',b)
  imgs.append(unpack(b))
q=meta['rows']
meta['rate_raw']=(q[-1][2]-q[0][2])*1e9/(q[-1][3]-q[0][3])
meta['changed_bytes']=sum(a!=b for a,b in zip(*imgs))
meta['chroma_bytes']=sum(a!=b for a,b in zip(imgs[0][0::3],imgs[0][2::3]))
save('metrics.json',json.dumps(meta,indent=2).encode())
print('TITLE',q[0][:2],q[-1][:2],'RAW',q[0][2],q[-1][2],round(meta['rate_raw'],2),'CAM',sorted(set(v[-2] for v in q)),'MAX',max(v[-1] for v in q),'DIFF',meta['changed_bytes'],'CHROMA',meta['chroma_bytes'])
assert len(q)==24 and q[-1][0]>q[0][0] and q[-1][1]>0 and all(u[2]<v[2] and u[3]<v[3] for u,v in zip(q,q[1:]))
assert meta['changed_bytes'] and meta['chroma_bytes'] and max(v[-1] for v in q)<76000
PY
```

### 18:41 KST 결과

독립 DC 부팅 bca40651에서 14개 서비스 모두 active, USB not attached, Xfce의 OV5647 ISP 창 640×480 실영상 두 장을 확인했다. CAM 690000 kHz, 최고 58°C. ISP 종료 후 같은 세션의 RAW 확인을 진행한다. 602af10. WSL e850-dc-clock-_85_wpis.json 2450 B 94c910eb9394040ff6c22193ab10379a58703a6a567595f7bc56e446995d9f1e. 커널 기준 Xfce 32.845초, ISP 아이콘 33.275초, Wi-Fi 37.137초, 원격 SSH 44.643초. 재시작·실패 0, KST/NTP 정상. USB 미연결, HDMI sysfs 값은 unavailable로 별도 판정. 실행 중 IS와 센서 active, 커널 두 모듈 note 및 세 아이콘 지문 일치. Xfce 창의 대응 바이트 721359개 변화, 첫 영상 R/B 차이 267964픽셀. 사용자 촬영본은 별도다. 이전 관측기의 활성 서비스 주체를 e850-isp로 바꾸고 두 소켓에 대해 검사한다. WSL 비공개 원본은 아래에 보존했다.

```text
e850-dc-isp-ghyc76qf
xfce-first.png 597560 33c22835bc3d66a127a995ae59cf8607897cfb629cfb786de8732fd76bb536bc
xfce-final.png 598854 383b7e2ca778a6971b9eaabbefb8f00ad2a74ffd6189261e8cc7980f3169973d
metrics.json 586 f5eb0545f2eb8ab2938b544fcc3a54505770ec4610d03368a2a95e546a345998
```

### 18:42 KST 결과

독립 ISP 종료 뒤 CAM 650000 kHz, 두 장치 절전, 두 소켓 재대기, 서비스 재시작과 실패 0을 확인했다. 같은 화면에서 사용자가 OV5647 Camera를 선택할 때 RAW를 관측한다. d9fae09. WSL e850-dc-released-c4q4buwx.json 739 B 505540263e6e43a064c895f25579fa71c5e6fd4b391eb6bfe74232ce8b4d28f9. 기동 157.13초, 두 표본, 44°C 이하, USB not attached, wlan0 carrier 1. 다음 관측은 직전 기록의 raw60 코드를 사용한다.

### 패키지 상태와 이름·버전·아키텍처 3열 점검

WSL Ubuntu · SHA256 `f2a9e40b64af2d2ab3d6ef16ebef54e50a18c964e98f3b1fbbc3c9ce93b2521f`

```bash
python3 -IB - <<'PY'
import subprocess as s
rows=s.check_output(['dpkg-query','-W','-f=${db:Status-Status}\\t${Package}\\t${Version}\\t${Architecture}\\n'],text=True,timeout=12).splitlines()
rows=sorted(l.split('\t')[1:] for l in rows if l.startswith('installed\t'))
assert rows and all(len(r)==3 and all(r) for r in rows)
print("DPKG_FIELDS",len(rows))
PY
```

### 정상 독립 기동에서 설치 구성에 필요한 공개 가능한 항목만 수집

WSL Ubuntu · SHA256 `5ba705693aa65754f168740fcda7677f48c6449e653f3a32ef1a91d909006fbc`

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

code="from pathlib import Path as P\nimport os,hashlib,json,re,subprocess as s,sys\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef get(p):\n try:return sha(P(p).read_bytes())\n except (FileNotFoundError,PermissionError):return None\nassert os.getuid()==1000 and sha(read('/proc/sys/kernel/random/boot_id').encode())==sys.argv[1]\ndata={'kernel':os.uname().release,'modules':{},'units':{},'partitions':[]}\nfor l in read('/proc/modules').splitlines():\n name,size,rc,deps,state=l.split()[:5]\n assert re.fullmatch('[A-Za-z0-9_-]+',name) and state=='Live'\n q=P('/sys/module')/name\n data['modules'][name]=[int(size),sorted(x.name for x in (q/'holders').iterdir()),get(q/'notes/.note.gnu.build-id')]\nfor p in sorted(P('/etc/systemd/system').glob('e850-*')):\n if p.suffix not in ('.service','.socket') or not p.is_file():continue\n data['units'][p.name]=get(p)\nfor q in sorted(P('/sys/block/mmcblk0').glob('mmcblk0p*')):\n n=int(read(q/'partition'))\n label=next((a[9:] for a in read(q/'uevent').splitlines() if a.startswith('PARTNAME=')),'-')\n data['partitions'].append([n,int(read(q/'start')),int(read(q/'size')),label])\ndata['partitions'].sort()\ndata['packages']=s.check_output(['dpkg-query','-W','-f=${db:Status-Status}\\\\t${Package}\\\\t${Version}\\\\t${Architecture}\\\\n'],text=True,timeout=12).splitlines()\ndata['packages']=sorted(l.split('\\t')[1:] for l in data['packages'] if l.startswith('installed\\t'))\nprint(json.dumps(data,sort_keys=True))"
compile(code,'installed inventory','exec')
inventory=ssh("python3 -IB - bca40651710653f960179bbf818433aeee3195096f15bf27f453b4bc0c264bfd",code.encode())
q=json.loads(inventory)
assert 0<len(inventory)<1048576
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-dc-inventory-',suffix='.json',delete=False) as f:
 f.write(inventory)
 print(P(f.name).name,len(inventory),hashlib.sha256(inventory).hexdigest())
print('INVENTORY',len(q['modules']),len(q['units']),len(q['packages']),len(q['partitions']))
assert len(q['modules'])==77 and any(row[:3]==[24,8957968,113184672] for row in q['partitions'])
PY
```

### 18:43 KST 결과

RAW 실측을 기다리는 동안 같은 독립 기동에서 eMMC 파티션 구조, 적재 모듈과 의존 관계, 패키지 버전, 서비스 해시를 기존 SSH로 수집한다. 현재 부팅에서 1517cafd…의 실제 구성과 이전 문서에 남은 60 fps·RAW 전용 구성을 구별한다. 부팅 이력으로 적재 순서를 확인하고 sysfs holders와 구분한다. 계정·IP·MAC·카드 고유값·장치 원본·설정 내용은 수집 목록에서 제외했다. dpkg-query 3열 형식 WSL 확인과 SSH 자식 코드 컴파일 통과.

### 현재 카메라 창 종류·전력 상태·공유 서비스의 읽기 전용 확인

WSL Ubuntu · SHA256 `1033d876b42cf2f4f85a755756bdb26a1dfe4ffacdf26983b859246c0ff75b5b`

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
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
import pwd,runpy,shlex,base64,zlib,io,contextlib
uid=os.getuid()
rt=P('/run/e850-desktop-'+pwd.getpwuid(uid).pw_name)
home=rt/'workspace'
desk=home/'Desktop'
os.environ.update(HOME=str(home),XDG_RUNTIME_DIR=str(rt),DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),LANG='C.UTF-8')
import re,time
import ctypes as c,os,time,sys,subprocess as sp
from pathlib import Path
x=c.CDLL('libX11.so.6')
L=c.c_ulong;D=c.c_void_p;S=c.c_char_p;U=c.c_uint;I=c.c_int;PTR=c.POINTER
def api(name,ret,*args):
 f=getattr(x,name);f.argtypes=args;f.restype=ret;return f
display=api('XOpenDisplay',D,S)(None)
assert display
root=api('XDefaultRootWindow',L,D)(display)
atom=api('XInternAtom',L,D,S,I)
get=api('XGetWindowProperty',I,D,L,L,c.c_long,c.c_long,I,L,PTR(L),PTR(I),PTR(L),PTR(L),PTR(D))
free=api('XFree',I,D)
def prop(w,key):
 kind,fmt,n,after,p=L(),I(),L(),L(),D()
 assert get(display,w,atom(display,key,0),0,512,0,0,c.byref(kind),c.byref(fmt),c.byref(n),c.byref(after),c.byref(p))==0
 if not p:return []
 try:
  if fmt.value==32:return c.cast(p,PTR(L))[:n.value]
  if fmt.value==8:return c.string_at(p,n.value)
  return []
 finally:free(p)
def windows():return set(prop(root,b'_NET_CLIENT_LIST'))
def live(ids):
 matches=[]
 for w in ids:
  s=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
  if s and (s.startswith(b'OV5647  |  LIVE #') or s==b'OV5647 ISP'):matches.append((w,s))
 return matches
def v(path):return P(path).read_text().strip()
def devices():return [v('/sys/bus/platform/devices/'+i+'/power/runtime_status') for i in ('14410000.is_sensor1','14430000.exynos_is')]
def read():
 return {'active':len(live(windows())),'latest':P('/run/e850-camera/latest').exists(),'ready':all(P('/run/e850-'+t+'/preview.sock').is_socket() for t in ('camera','isp')),'freq':int(v('/sys/class/devfreq/17000040.devfreq_cam/cur_freq')),'devices':devices(),'max':thermal()}
def released(x):
 return x['active']==0 and not x['latest'] and x['ready'] and x['freq']==650000 and x['devices']==['suspended','suspended']
def run(*a):
 return sp.check_output(a,text=True,timeout=6).strip()
for w in windows():
 t=prop(w,b'_NET_WM_NAME') or prop(w,b'WM_NAME')
 if not t or not isinstance(t,bytes) or b'OV5647' not in t:continue
 print('WINDOW',next((x for x in ('Waiting for camera','Camera unavailable','LIVE #','Last frame','OV5647 ISP','OV5647') if x.encode() in t),'other'))
print('DEVICE',read())
print('BROKER',run('systemctl','show','e850-isp@e850','-p','ActiveState','-p','Result','-p','NRestarts','--value').split())
'''
compile(code,'live state','exec')
print(ssh('python3 -I - bca40651710653f960179bbf818433aeee3195096f15bf27f453b4bc0c264bfd',code.encode()).decode())
PY
```

### 18:43 KST 결과

독립 부팅에서 77개 모듈·17개 서비스 파일·375개 패키지·14개 열거 파티션을 저장했다. RAW 창과 슬롯이 감지된 뒤 LIVE 창이 표본 도중 사라졌다. 자동 재실행 없이 장치와 창 상태를 확인한다. 46a1d2e. e850-dc-inventory-3ht6c7l_.json 27107 B 860490be3b17296d7e2addf567fb1ab2f33b259a5204a8e2756bd7e79fa90291. e850-cold-obs-err-jo5lvr3j 125 B 9ce204833a82bfe9f99025b7a2a3bdb5919dd0b2586abdfa2d95fe4e958564ea, info 96번 줄 LIVE 창 개수 불일치. 기동 자체가 실패했는지 사용자 닫기 또는 상태 전환인지 구분해야 한다.

### 이미 저장한 기본 부팅 UART 원본을 WSL 일반 계정으로 읽을 수 있게 비공개 보존

WSL Ubuntu · SHA256 `c26190651a5d508e74da591fb3d36b545c33e1ecd92dc4f5d0c3e4b7bb59b2de`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$(id -u)" "$(id -g)" <<'PY'
import hashlib,sys,os,re,pathlib,stat
p=pathlib.Path.home()/'.local/share/e850-evidence'
uid,gid=map(int,sys.argv[1:])
assert uid>0 and gid>0 and p.resolve(strict=True)==p and p.stat().st_uid==uid and stat.S_IMODE(p.stat().st_mode)==0o700
q=p/'e850-isp-default-jhyaq6cy/session.log'
assert q.resolve(strict=True)==q and q.is_file() and q.stat().st_uid==0 and q.stat().st_size==249578
b=q.read_bytes()
def sha(s):return hashlib.sha256(s).hexdigest()
assert sha(b)=='9745b4d0d2c707660aa1487f6190ada0f604756eaa6aaa2ca11225b79f0520b7'
os.setgroups([]);os.setgid(gid);os.setuid(uid);os.umask(0o077)
out=p/'e850-ov5647-default-uart-9745b4d0.log'
if not os.path.lexists(out):
 with out.open('xb') as f:
  assert f.write(b)==len(b)
  f.flush();os.fsync(f.fileno())
assert out.resolve(strict=True)==out and out.stat().st_uid==uid and stat.S_IMODE(out.stat().st_mode)==0o600 and out.read_bytes()==b
print(out.name,len(b),sha(b))
last=-1
for marker in (b'All filesystems unmounted.',b'Restarting system',b'U-Boot 2026.01-dirty',b'Loading Environment from MMC',b'Hit any key to stop autoboot:',b'Starting kernel ...',b'Linux version 5.10.157',b'Kernel command line:',b'Root identity matched:',b'OV5647 ISP modules selected for this boot',b'Handing PID1 to /sbin/init'):
 i=b.find(marker)
 print(i,marker.decode())
 assert i>last
 last=i
for marker in (b'NOTICE:',b'BL31',b'USB_STATE=CONFIGURED',b'login:',b'Started OpenBSD',b'eth0: link up',b'WLAN_DRIVER_READY',b'Started E850',b'wlbt:',b'Kernel panic'):
 print('POSITION',b.find(marker),marker.decode())
print('RECEIVED',b.count(b'\n'))
PY
```

### 18:46 KST 결과

독립 POWER → Wi-Fi → PC 자동 Xfce → 수동 ISP → 수동 RAW → 절전 복귀 통과. 사용자가 RAW 움직임과 직접 X로 닫기를 확인했다. 이 구간의 추가 FPS·파일 저장만 미완료다. UART는 직전 정상 재부팅 기록으로 구분한다. 54196a7의 읽기 전용 상태 확인에서 active 창 0, latest 없음, 두 소켓 준비, 650000 kHz, sensor1·IS suspended, 48°C, e850-isp success/active/재시작 0이었다. 최초 LIVE와 유효한 공유 슬롯을 확인한 뒤 창이 닫혔다. 완성 표본을 요구하는 관측기 중단을 장치 고장으로 분류하지 않는다. 독립 POWER 때 UART는 연결하지 않았다. 직전 동일 기본 구성의 FTDI 기록 9745b4d0…을 원본 보존한 채 개인 계정 폴더에 모드 0600으로 복사·검증한다. 이전 GUI 종료 이후 추가 전원 상태는 추정하지 않는다.

### 일반 사용자용 UART 사본 생성과 부팅 이정표 확인

WSL Ubuntu · SHA256 `c26190651a5d508e74da591fb3d36b545c33e1ecd92dc4f5d0c3e4b7bb59b2de`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$(id -u)" "$(id -g)" <<'PY'
import hashlib,sys,os,re,pathlib,stat
p=pathlib.Path.home()/'.local/share/e850-evidence'
uid,gid=map(int,sys.argv[1:])
assert uid>0 and gid>0 and p.resolve(strict=True)==p and p.stat().st_uid==uid and stat.S_IMODE(p.stat().st_mode)==0o700
q=p/'e850-isp-default-jhyaq6cy/session.log'
assert q.resolve(strict=True)==q and q.is_file() and q.stat().st_uid==0 and q.stat().st_size==249578
b=q.read_bytes()
def sha(s):return hashlib.sha256(s).hexdigest()
assert sha(b)=='9745b4d0d2c707660aa1487f6190ada0f604756eaa6aaa2ca11225b79f0520b7'
os.setgroups([]);os.setgid(gid);os.setuid(uid);os.umask(0o077)
out=p/'e850-ov5647-default-uart-9745b4d0.log'
if not os.path.lexists(out):
 with out.open('xb') as f:
  assert f.write(b)==len(b)
  f.flush();os.fsync(f.fileno())
assert out.resolve(strict=True)==out and out.stat().st_uid==uid and stat.S_IMODE(out.stat().st_mode)==0o600 and out.read_bytes()==b
print(out.name,len(b),sha(b))
last=-1
for marker in (b'All filesystems unmounted.',b'Restarting system',b'U-Boot 2026.01-dirty',b'Loading Environment from MMC',b'Hit any key to stop autoboot:',b'Starting kernel ...',b'Linux version 5.10.157',b'Kernel command line:',b'Root identity matched:',b'OV5647 ISP modules selected for this boot',b'Handing PID1 to /sbin/init'):
 i=b.find(marker)
 print(i,marker.decode())
 assert i>last
 last=i
for marker in (b'NOTICE:',b'BL31',b'USB_STATE=CONFIGURED',b'login:',b'Started OpenBSD',b'eth0: link up',b'WLAN_DRIVER_READY',b'Started E850',b'wlbt:',b'Kernel panic'):
 print('POSITION',b.find(marker),marker.decode())
print('RECEIVED',b.count(b'\n'))
PY
```

### 18:53 KST 결과

독립 POWER → Wi-Fi → 유선 PC 자동 Xfce → ISP와 RAW 수동 표시 → 절전 복귀 통과. UART는 앞선 정상 재부팅에서 따로 받았다. [두 부팅별 증거](../REPORT_EVIDENCE_KO.md). FTDI 수신 원본 e850-isp-default-jhyaq6cy/session.log와 WSL 개인 사본 e850-ov5647-default-uart-9745b4d0.log는 249578 B로 바이트가 같고 SHA256 9745b4d0d2c707660aa1487f6190ada0f604756eaa6aaa2ca11225b79f0520b7이다. U-Boot, Linux, 루트 확인과 PID 1 인계를 순서대로 확인했다. login 프롬프트와 독립 DC 부팅의 직렬 기록은 없다. 원본 비공개, 별도 Library 저장 미확인. 종료 방법을 안내했다. 추가 부팅, 종료, 재연결은 수행하지 않았다.

### Minicom 수신본 대조와 비공개 부팅 구간 분리

WSL Ubuntu · SHA256 `b95e4572c10b762aaaec20aa5474d801694cf3418defbea91d84426a465fd854`

```bash
set -eu
python3 -I - <<'PY'
import hashlib,os,re,stat
from pathlib import Path
d=Path.home()/'.local/share/e850-evidence'
assert d.resolve(strict=True)==d and d.stat().st_uid==os.getuid() and stat.S_IMODE(d.stat().st_mode)==0o700
p=d/'e850-ov5647-default-uart-9745b4d0.log'
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='9745b4d0d2c707660aa1487f6190ada0f604756eaa6aaa2ca11225b79f0520b7'
start=b.index(b'U-Boot 2026.01-dirty')
assert start==18728 and b.count(b'U-Boot 20')==1
boot=b[start:]
assert b'\x00' not in boot and b'[HOST]' not in boot
assert boot.count(b'\x1b[K')==boot.count(b'\x1b')==5
view=boot.replace(b'\x1b[K',b'').decode('utf8').replace('\r\n','\n').replace('\r','\n').replace('\n','\r\n').encode()
assert not re.search(rb'[^\x20-\x7e\r\n\t]',view)
assert all(view.count(t)==boot.count(t) for t in (b'ERROR',b'warning',b'failed',b'Boot',b'Hit any key',b'link becomes ready',b'DHCP [ACK]'))
for name in ['e850-uart-20261201_131551.log','stage1-nocqe-uart-full-20261202-105046-QR435R.txt']:
 old=(Path('../logs/uart')/name).read_bytes().replace(b'\r',b'')
 line=b'U-Boot 2026.01-dirty'
 a=old[old.index(line):].splitlines()
 c=view.splitlines()
 print(name,len(old),a[0]==c[0],a[2]==c[2],a[3]==c[3],a[5]==c[5],a[6][:25]==c[6][:25],b'=> ' in old,b'=> ' in view)
 assert a[0]==c[0] and a[2]==c[2] and a[3]==c[3]
os.umask(0o077)
for name,data in [('E850-UART-Boot.txt',view),('E850-UART-Boot.raw.log',boot)]:
 out=d/name
 if not os.path.lexists(out):
  with out.open('xb') as f:
   assert f.write(data)==len(data)
   f.flush();os.fsync(f.fileno())
 assert out.resolve(strict=True)==out and out.stat().st_uid==os.getuid() and stat.S_IMODE(out.stat().st_mode)==0o600 and out.read_bytes()==data
 print(name,len(data),len(data.splitlines()),hashlib.sha256(data).hexdigest())
PY
```

### 19:09 KST 결과

기본 설정의 [UART 공개본](../evidence/ov5647-default-uart-20261217.log#L232)을 추가했다. DC 단독 POWER와 ISP·RAW 실측은 별도 부팅이며 통과 상태를 유지한다. 원본 249578 B 중 U-Boot는 18728 바이트부터다. 기존 Minicom 두 파일과 첫 6줄이 일치한다. 공개본은 식별 정보·긴 16진수·제어 문자를 처리한 뒤 244404 B, SHA256 a040fdd09887f24d95ad758536024a56ced139dd8a3cdded72eb0b97711b5ce7. 원본 대비 error, fail, warning, panic, lost, timeout, call trace, Oops, BUG:, failed, unavailable 문자열 수가 같다. 개인용 E850-UART-Boot.raw.log 230850 B d8b7483300ce8b4e18909f57e28cba75bcaafd4bae3af3323cdc07a69e7bbde8. 최초 보기용 생성에서 ANSI 5개 검출로 기록 전에 정지했다. ESC[K만 검증 후 제거한 E850-UART-Boot.txt 230840 B 284bee6eac0e905b913417cdd5b8517894157d5924c18b223965613cb239426f. 전원 전환이나 촬영 반복 없음.

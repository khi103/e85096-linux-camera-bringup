# ITMON과 카메라 DVFS 후보의 근거 및 실험 코드

2026-12-15 KST, 기준 6965493. 아래 경로와 명령은 WSL Ubuntu의 실험 기록이다. 이력용 경로에는 비공개 증거가 포함되므로 새 보드 설치용으로 실행하지 않는다. 실제 보드 쓰기·재부팅·모듈 적재·촬영은 수행하지 않았다.

## ITMON

- [Linaro E850-96 커널](https://gitlab.com/Linaro/96boards/e850-96/kernel)의 android-exynos-4.14-linaro 8d23dbb648c85f05eda3242ec0a1b393e39fa9a1, drivers/soc/samsung/debug/exynos3830-itmon.c, SHA256 d05463c0b6501cfda7a40546fa12aeae6cf2d6d30d6672693f8d3a0f9e6f3be5. Samsung Electronics, Hosung Kim, 2019, GPL-2.0-only. 생성 헤더에 원 저작권과 라이선스를 유지한다. LK 5fc51357fc4ecc77aef78d7ea95ddd8c9114c70b 공개 트리에서 해당 표를 제공하는 코드를 찾지 못했다.
- 5.10 원본은 같은 저장소 android-exynos-5.10-linaro 3b6b9ca5103485746684be1921bc01c0c04c8420, exynos-itmon.c 54558a2edbbd5273d0b9ed5477d8dcbe962e64cf80c44acd18ee57721fb0ba1e. 기존 우리 exynos-debug-probe-errors.patch 적용 후 4e4da8d9c9e41f38b6ad328f765f34c884b7febf97e8a868db7d972598e4349a, exynos-itmon-local.h ab007502f46a150cf31ec2c30f7da5a52a48135b6a7edaddf13a539ba09b64e8. 이번 변경에는 교수님 소스에서 표를 복사하지 않았다.
- 우리 [생성기](../../tools/boot-stabilization/e850-itmon-tables.py)는 4.14 배열을 5.10 구조체로 옮긴다. [패치](../../tools/boot-stabilization/exynos3830-itmon-static.patch)는 명시적 DT 속성이 있을 때 SoC·호환 문자열·IRQ 순서·no-map·0xeffef000의 64 KiB 예약을 검사한다. 펌웨어 헤더나 예약 메모리를 작성하지 않는다. IRQF_NO_AUTOEN으로 초기화 후 IRQ를 활성화하며 지정되지 않은 affinity를 설정하지 않는다. 기존 오류 정책은 유지한다. 실제 버스 오류에 따른 S2D 및 정지 위험 때문에 실보드 시험과 복구는 승인 경계다. 결합·두 IRQ 등록·오류·온도·저장소·원격 접속·기존 부팅 복귀를 모두 확인해야 한다. 인위적 오류 주입은 하지 않는다.
- 빌드의 임시 작업 경로는 /tmp/e850-itmon-6QTi1MnY이다. 기존 /tmp/e850-debug-KYzKV92y/build를 cp -a로 별도 복사했다. 아래 패치 대조는 새 임시 경로에 다시 적용한 뒤 빌드 입력과 바이트 비교했다. CPIO는 기존 parse_cpio·encode_cpio에 의존하는 시험물이다. 일반 설치 파일과 분리한다.

## 카메라

- [공개 보드 설정](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850/-/blob/cd24fc8ea5d6fb771ea6db020e60d73d9b288078/BoardConfig.mk) 122–125행은 후면 S5K4EC, 전면 NOTHING이다. OV5647용 ISP 자료로 사용할 근거가 없다. 호환 DDK·RTA 및 setfile_ov5647.bin의 합법적 취득과 검증은 미완료다.
- is-dt.c의 parse_dvfs_table은 is_dvfs 자식 수를 센다. 현재는 0이라 is-dvfs.c의 표 0 선택이 실패한다. is-device-ischain.c의 QoS 소유권 획득·반납과 is-groupmgr.c의 시나리오 변경은 ISP 체인을 전제로 한다. 센서 단독 RAW 경로에 임의로 적용하지 않는다.
- 5.10의 s5e3830-erd3830-camera.dtsi SHA256 badc323c05cb8366bb36a3f218e3196a90bf6ad1132619244001ea655880415b에서 59개 시나리오의 236개 셀을 추출했다. 드라이버 77개 중 원본에 없는 18개는 임의 생성하지 않았다. 보드가 지원하지 않는 MIF 1794000 kHz 46개만 1539000으로 제한한 검토용 DTB다. 일반 front_preview의 CAM/MIF/INT는 670000/676000/534000 kHz 그대로다. 고속·초기 구간의 대역폭 적합성, 시작·실패·종료 시 QoS와 프레임 연속성은 실측 전이다. 전압과 클럭을 강제하지 않았다.
- 센서 포트 후보는 OV5647 전용이다. 미사용 0·2만 비활성화하고 chain_config와 1번의 use_cphy·scramble은 종전의 0을 명시한다. ITMON 전용 DTB와 합치지 않았다.

## 실행 이력

COM12 수집 코드의 첫 인자는 비공개 직전 부팅 식별값의 SHA256, 둘째 인자는 dry 또는 live다. 실측 결과는 [실험 로그](../EXPERIMENT_LOG.md)에 정리했다. 임시 폴더명은 실행마다 달라진다.

### LK 경로 확인

```bash
set -eu
p=$(mktemp -d /tmp/e850-lk-source-XXXXXXXX)
echo "$p"
git clone --no-checkout --depth 1 --single-branch --quiet https://gitlab.com/Linaro/96boards/e850-96/lk.git "$p/lk"
cd "$p/lk"
test "$(git rev-parse HEAD)" = 5fc51357fc4ecc77aef78d7ea95ddd8c9114c70b
git log -1 --format='%H %cs %D'
git ls-tree -r --name-only HEAD |grep -Ei 'itmon|keepdata|busmon|s5e3830|it_mon' |grep -Ei 'itmon|keepdata|busmon|it_mon' |head -30
git grep -i -n -E '(itmon|0xbeefbeef|keepdata)' HEAD -- '*.h' '*.c' '*.S' '*.mk'|head -42|cut -c1-172
```

### 커널·보드 출처

```bash
set -eu
root=$(mktemp -d /tmp/e850-bsp-XXXXXXXX)
echo "$root"
cd "$root"
git clone --quiet --filter=blob:none --no-checkout --depth 1 --branch android-exynos-4.14-linaro https://gitlab.com/Linaro/96boards/e850-96/kernel.git kernel
cd kernel
test "$(git rev-parse HEAD)" = 8d23dbb648c85f05eda3242ec0a1b393e39fa9a1
git ls-tree -r --name-only HEAD |grep -iE 'itmon|busmon' |head -34
git ls-tree -r --name-only HEAD |grep -iE 'is_lib.bin|setfile_ov5647|is_rta.bin|3830.*cam.*dtsi'|head -18
git ls-tree -r --name-only HEAD |grep -Ei '3830.*itmon|itmon.*3830' |while read -r file; do git show "HEAD:$file" > "../$(basename "$file")";sha256sum "../$(basename "$file")"; done
cd ..
git clone --quiet --no-checkout --depth 1 https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850.git erd
git -C erd rev-parse HEAD
git -C erd grep -niE 'setfile_|is_lib.bin|is_rta.bin|itmon|camera.*(so|bin)' HEAD -- '*.mk' '*.rc' '*.sh' '*.bp'|head -32|cut -c1-173
```

### 모듈 입력 재구성 대조

```bash
set -eu
d=drivers/soc/samsung/debug
root=$(mktemp -d /tmp/e850-verify-XXXXXXXX)
mkdir -p "$root/$d"
cp /tmp/e850-debug-KYzKV92y/$d/exynos-itmon{.c,-local.h} "$root/$d/"
grep CONFIG_EXYNOS_ITMON /tmp/e850-debug-KYzKV92y/$d/Makefile > "$root/$d/Makefile"
python3 -I tools/boot-stabilization/e850-itmon-tables.py /tmp/e850-bsp-virn7BW8/exynos3830-itmon.c "$root/$d/e850-itmon-tables.h"
git -C "$root" apply --unidiff-zero "$PWD/tools/boot-stabilization/exynos3830-itmon-static.patch"
for file in exynos-itmon.c e850-itmon-tables.h exynos-itmon-local.h Makefile; do cmp "$root/$d/$file" /tmp/e850-itmon-6QTi1MnY/$d/$file;done
echo REPLAY_OK
```

### 증분 빌드

```bash
set -euo pipefail
root=/tmp/e850-itmon-6QTi1MnY
base=$HOME/soc-project/linux510-out-base/r3-residual-ov5647-xchoe938
d=drivers/soc/samsung/debug
src=$base/vendor-src
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
for f in .config Module.symvers include/config/kernel.release; do cmp "$root/build/$f" "$base/build/$f"; done
make -C "$src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$root/$d" -j2 modules > "$root/build.log" 2>&1 || { tail -23 "$root/build.log" |cut -c1-180; exit 1; }
if grep -Ei 'warning:|error:|undefined symbol' "$root/build.log"; then exit 2;fi
m=exynos-itmon
llvm-strip --strip-debug -o "$root/$m.ko" "$root/$d/$m.ko"
sha256sum "$root/$m.ko" "$root/$d/$m.c" "$root/build.log"
wc -c "$root/$m.ko"
for n in vermagic name depends;do test "$(modinfo -F "$n" "$root/$m.ko")" = "$(modinfo -F "$n" /tmp/e850-debug-KYzKV92y/$m.ko)";done
modprobe --dump-modversions "$root/$m.ko" > "$root/$m.crc"
awk 'NR==FNR {c[$2]=$1; next} !($2 in c) || c[$2]!=$1 {print "mismatch",$2; bad++} END{print FNR, "imports",bad+0,"mismatches";exit (bad || !FNR)}' "$root/build/Module.symvers" "$root/$m.crc"
for f in .config Module.symvers include/config/kernel.release; do cmp "$root/build/$f" "$base/build/$f"; done
llvm-nm -S "$root/$d/$m.ko"|grep -E 'erd_(data_path|groups|peri_path|rpathinfo|masterinfo)'
date
```

### ELF 대조

```bash
python3 -I - /tmp/e850-itmon-6QTi1MnY /tmp/e850-bsp-virn7BW8/exynos3830-itmon.c <<'PY'
from pathlib import Path
from elftools.elf.elffile import ELFFile
import runpy,hashlib,re,struct,sys
root,source=map(Path,sys.argv[1:])
gen=runpy.run_path('tools/boot-stabilization/e850-itmon-tables.py')['generate']
data=source.read_bytes()
src=data.decode()
assert (root/'drivers/soc/samsung/debug/e850-itmon-tables.h').read_text()==gen(data)
for bad in [data[:-1],data.replace(b'0x12413000',b'0x12413001'),data.replace(b'462,',b'460,')]:
 try:gen(bad)
 except ValueError:continue
 raise AssertionError('bad input')
with (root/'drivers/soc/samsung/debug/exynos-itmon.ko').open('rb') as f:
 elf=ELFFile(f)
 assert elf['e_machine']=='EM_AARCH64' and elf.little_endian
 sym=elf.get_section_by_name('.symtab')
 def table(name,size):
  s,=sym.get_symbol_by_name('erd_'+name)
  off=s['st_value']
  b=elf.get_section(s['st_shndx']).data()[off:off+s['st_size']]
  assert len(b)%size==0
  return [b[i:i+size] for i in range(0,len(b),size)]
 def name(b):return b.split(b'\0')[0].decode()
 for path in ['data_path','peri_path']:
  nodes=table(path,54)
  ref=re.findall(r'\{([MS])_NODE,\s+"([^"]+)",\s+(0x\w+),',src.split(' '+path+'[] = {')[1].split('};')[0])
  assert len(nodes)==len(ref)==22
  for node,(kind,label,base) in zip(nodes,ref):
   assert name(node[:16])==label and int.from_bytes(node[22:30],'little')==int(base,16)
   assert node[16]==(3 if kind=='S' else 0) and (node[17]&63)==(19 if kind=='S' else 3)
   assert int.from_bytes(node[16:22],'little')>>14==(0xfffff if kind=='S' else 0)
   assert not any(node[30:])
 for b,(label,base,t) in zip(table('groups',83),[('DATA',0x12563000,3),('PERI',0x12973000,1)],strict=True):
  assert name(b[:16])==label and struct.unpack_from('<Q',b,16)==(base,)
  assert struct.unpack_from('<II',b,41)==(22,t)
 for key,size,count in [('rpathinfo',36,37),('masterinfo',44,44)]:
  rows=table(key,size)
  inputs=re.findall(r'\{([^{}]+)\},',src.split(' '+key+'[] = {')[1].split('};')[0])
  assert len(rows)==len(inputs)==count
  for row,entry in zip(rows,inputs):
   m=re.search(r'GENMASK\((\d+),\s*(\d+)\)',entry)
   if m:
    hi,lo=map(int,m.groups())
    mask=((1<<(hi+1))-1)^((1<<lo)-1)
   else:
    assert entry.rsplit(',',1)[-1].strip()=='0'
    mask=0
   a,b=re.findall('"([^"]+)"',entry)
   if key=='rpathinfo':
    idx,port,dest,bits=struct.unpack('<H16s16sH',row)
    assert (idx,name(port),name(dest),bits)==(int(entry.split(',')[0]),a,b,mask)
   else:
    port,user,master,bits=struct.unpack('<16sH24sH',row)
    assert (name(port),user,name(master),bits)==(a,sum(1<<int(i) for i in re.findall(r'BIT\((\d+)\)',entry)),b,mask)
 print('ARM64_TABLES_MATCH routes=37 masters=44 groups=2 nodes=44 negative=3')
PY
```

### 원본 확보

```bash
set -euo pipefail
umask 077
root=/tmp/e850-itmon-6QTi1MnY
t=/mnt/c/Users/Public/e850-autonomous-platform-20261212-013816-9abafe.tar.gz
echo "3df1ce9fa7f96d0acb9d03928bda2a68b5dbdf2749acd4eebef49e479e6bb221  $t"|sha256sum -c -
tar -tzf "$t"|grep -E 'initramfs|cpio'
tar -xOzf "$t" boot-kit/trial-initramfs.cpio.gz > "$root/orig.gz"
echo "43f55b3e12f592c9528ee30ceca8588ce8d25c5fbe555999f726522475e3bbc9  $root/orig.gz" |sha256sum -c -
gzip -dc "$root/orig.gz"|cpio -it --quiet|grep -E 'itmon|sha|init$|plan|manifest'
zcat "$root/orig.gz" |strings | grep -E 'exynos-itmon.ko|exynos_itmon ' |cut -c1-168|head -12
```

### 시험 파일 분리

```bash
python3 -I - /tmp/e850-itmon-6QTi1MnY <<'PY'
import runpy,hashlib,gzip,subprocess,sys,os,re,struct,zlib,ast
from pathlib import Path
root=Path(sys.argv[1])
sha=lambda x: hashlib.sha256(x).hexdigest()
os.umask(0o077)
b=Path('/mnt/c/Users/Public/e850-step56-tmu-kit.py').read_bytes()
assert sha(b)=='1da0d7dc1540e9b45dd006e6599460b3a9fce9ac280dc3876da05429c197299c'
def need(cond,msg):
 if not cond:raise RuntimeError(msg)
func=[x for x in ast.parse(b).body if isinstance(x,ast.FunctionDef) and x.name in ('parse_cpio','encode_cpio')]
assert len(func)==2
exec(compile(ast.Module(func,[]),'newc','exec'))
blob=(root/'orig.gz').read_bytes()
assert sha(blob)=='43f55b3e12f592c9528ee30ceca8588ce8d25c5fbe555999f726522475e3bbc9'
rows=parse_cpio(gzip.decompress(blob))
key,=[n for n,r,f,d in rows if n.endswith('/exynos-itmon.ko')]
old,=[d for n,r,f,d in rows if n==key]
new=(root/'exynos-itmon.ko').read_bytes()
assert sha(new)=='bb5ec3d626437ba7ac4e3c64ba2bf871a2cdbca05d7d31c46758fc373a146814'
print(len(rows),key,sha(old),len(old))
for n,r,f,d in rows:
 if sha(old).encode() in d:print('embedded',n)
 if n.endswith('.plan') and b'exynos_itmon' in d:print(n,d.split(b'exynos_itmon')[0].count(b'\n')+1)
assert len(rows)==131 and sha(old)=='7e9cf420ab473508a0a6ee36e06d0118c71496c03a719f1670eedfcd809713ab'
assert not any(sha(old).encode() in d for n,r,f,d in rows)
path=root/'orig-itmon.ko'
if not path.exists():path.write_bytes(old)
assert path.read_bytes()==old
def meta(p,k):
 return subprocess.check_output(['modinfo','-F',k,p])
for k in ('name','vermagic','depends','alias','signer','firmware','parm'):
 assert meta(path,k)==meta(root/'exynos-itmon.ko',k),k
out=encode_cpio([(n,r,f,new if n==key else d) for n,r,f,d in rows])
result=gzip.compress(out,compresslevel=9,mtime=0)
reloaded=parse_cpio(gzip.decompress(result))
for (n,r,f,d),(v,s,g,b) in zip(rows,reloaded,strict=True):
 assert (n,r,f[:6],f[7:])==(v,s,g[:6],g[7:]) and g[6]==len(b) and b==(new if n==key else d)
def save(name,data):
 path=root/name
 if not path.exists():
  with path.open('xb') as fp:fp.write(data)
 assert data==path.read_bytes()
 print(name,len(data),hex(zlib.crc32(data)),sha(data))
save('itmon-trial.cpio.gz',result)
import runpy
from pathlib import Path
m=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')
c=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
raw=c['compact_metadata']((Path.home()/'.local/share/e850-evidence/e850-ov-i2c-only-8354f6xn/ov5647-metadata-only.dtb').read_bytes())
assert c['sha'](raw)=='6c88894030561c85d9e414daba4aab4d248ff3b022fe34f679fc4729251392d1'
h,mem,n,_=m['parse_fdt'](raw)
import tempfile,copy
assert n['/ITMON@0']['interrupts']==struct.pack('>6I',0,462,4,0,461,4)
node=n['/reserved-memory/log_itmon']
assert node['reg']==struct.pack('>3I',0,0xeffef000,65536) and node['no-map']==b'' and node['phandle']==n['/ITMON@0']['memory-region']
before=copy.deepcopy(n)
def changed(candidate,name,node,prop,*values):
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'trial.dtb';p.write_bytes(candidate)
  subprocess.run(['fdtput','-t','i',p,node,prop,*values],check=True)
  after=p.read_bytes()
 assert m['parse_fdt'](after)[1:3]==(mem,name)
 return after
prop='samsung,exynos3830-static-itmon'
assert prop not in before['/ITMON@0']
before['/ITMON@0'][prop]=b''
dt=changed(raw,before,'/ITMON@0',prop)
save('itmon-only.dtb',dt)
ports=m['disable_ports'](raw,219)
want=copy.deepcopy(n)
for path in m['PORTS']:want[path]['status']=b'disabled\0'
for path,prop in [('/exynos_is@14440000','chain_config'),('/is_sensor1@14410000','use_cphy'),('/is_sensor1@14410000','scramble')]:
 assert prop not in want[path]
 want[path][prop]=bytes(4)
 ports=changed(ports,want,path,prop,'0')
save('ov5647-port-config.dtb',ports)

PY
```

### 부팅 기록 순서 분석 본문

```python
p=d/'restored-service.zip'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='66ac6f1f915f7d2a0cc7a3a1e20955da7c8a38cfb18bebcc7b1d7ee63150d5ad'
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None
 k=z.read('e850-platform-startup.kmsg')
assert hashlib.sha256(k).hexdigest()=='2f6afc7562eccfcaf2c5bc5a8833cf13ce8b477c6eca4c6f8f4812b952e788ce'

events=[]
for l in k.decode(errors='replace').splitlines():
 m=re.match(r'^(\d+),(\d+),(\d+),[^;]+;(.*)',l)
 if m and re.search('is_resource_open is fail|E850_CAMERA_(CORE|SENSOR)_READY|failed to read out thermal zone|E850_TMU_INIT COMPLETE|ITMON@0|\\.is_sensor[02] failed|dvfs table|chain configuration|vender_dt is fail|dm_scaler: failed',m[4]):
  events.append((int(m[2]),int(m[3]),m[4]))
for seq,t,name in events:
 if 'is_resource_open is fail' not in name:print(seq,t,name[:95])
for marker,test in (('CORE_READY',False),('SENSOR_READY',True)):
 ready,=[seq for seq,t,name in events if marker in name]
 errors=[seq for seq,t,name in events if 'is_resource_open is fail(-11)' in name and ('is_ssx' in name)==test]
 print(marker,'pre',sum(x<ready for x in errors),'post',sum(x>=ready for x in errors),'range',min(errors),max(errors))
```

### 보드 읽기 전용 수집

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
extra=[r"""for d in /sys/class/devfreq/*; do if test -e "$d/available_frequencies";then echo FREQ=$(basename "$d"):$(cat "$d/available_frequencies"|xargs|tr ' ' ':'); echo QOS=$(basename "$d"):$(cat "$d/min_freq"):$(cat "$d/max_freq"):$(cat "$d/governor");fi;done;echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count);for z in /sys/class/thermal/thermal_zone*;do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode");done""",
r"""echo CLASH=$(python3 -I -c 'import re;print(sum(any(int(a,16)<hi and int(b,16)>=lo for lo,hi in ((0x12403000,0x12567000),(0x12803000,0x12977000))) for a,b in re.findall("^ *([a-f0-9]+)-([a-f0-9]+) :",open("/proc/iomem").read(),re.M)))'); echo IRQ=$(grep -Ec 'GIC[^ ]* +((493|494) )' /proc/interrupts); echo PATHS=$(ls -d /proc/device-tree/exynos_is@14440000/is_dvfs /proc/device-tree/ITMON@0/samsung,exynos3830-static-itmon 2>/dev/null |wc -l); echo NODES=$(ls -1 /sys/class/video4linux |wc -l); echo KERR=$(journalctl -b -k --no-pager -o cat | grep -c 'is_resource_open is fail(-11)'); echo THERM=$(journalctl -b -k --no-pager -o cat|grep -c 'failed to read out thermal zone')"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:FREQ|QOS|CLASH|IRQ|PATHS|NODES|KERR|THERM|FREE|PRESENT|TOOLS|ROLE|KT|INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

### 실제 등록 자원 확인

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
extra=[r"""python3 -I -c 'import re;print("\n".join("REG=%s-%s:%s"%(a,b,re.sub("[^A-Za-z0-9@_.-]","_",n)[:60]) for a,b,n in re.findall("^ *([a-f0-9]+)-([a-f0-9]+) : (.+)$",open("/proc/iomem").read(),re.M) if any(int(a,16)<hi and int(b,16)>=lo for lo,hi in ((0x12403000,0x12567000),(0x12803000,0x12977000)))))'"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:REG|FREQ|QOS|CLASH|IRQ|PATHS|NODES|KERR|THERM|FREE|PRESENT|TOOLS|ROLE|KT|INHIBITRC|LENGTH|CURRENT|HDMI|ACTIVE|GUIAPP|EXT4|JOBS|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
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

### 주소 대조

```python
from pathlib import Path
import hashlib,re,json,sys
root=Path(sys.argv[1])
b=(Path.home()/'.local/share/e850-evidence/e850-tmu-readiness-90c05c06bfc4.json').read_bytes()
assert hashlib.sha256(b).hexdigest()=='8e06eb43ec3071e7ed9f96e16ea73f263a0fa0072e935b249425f310d2f25f80'
ranges=[tuple(int(x,16) for x in re.fullmatch(r'REG=([a-f0-9]+)-([a-f0-9]+):exynos-bts_.+',l).groups()) for l in json.loads(b)['details']]
s=(root/'drivers/soc/samsung/debug/e850-itmon-tables.h').read_text()
bases=[int(i,16) for i in re.findall(r'\.phy_regs = (0x[0-9A-Fa-f]+)',s)]
assert len(bases)==len(set(bases))==46 and len(ranges)==17
def overlaps(a,b,base):return a<base+16384 and b>=base
assert not any(overlaps(a,b,v) for a,b in ranges for v in bases)
assert all(overlaps(v,v,v) and overlaps(v+16383,v+16384,v) and not overlaps(v+16384,v+16385,v) for v in bases)
print('16K_WINDOWS=46 BTS=17 OVERLAPS=0')
```

### 카메라 표 후보 생성

```python
import runpy
from pathlib import Path
m=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')
c=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
raw=c['compact_metadata']((Path.home()/'.local/share/e850-evidence/e850-ov-i2c-only-8354f6xn/ov5647-metadata-only.dtb').read_bytes())
assert c['sha'](raw)=='6c88894030561c85d9e414daba4aab4d248ff3b022fe34f679fc4729251392d1'
h,mem,n,_=m['parse_fdt'](raw)
import json,hashlib,re,os,sys,tempfile,subprocess
root=Path(sys.argv[1])
observed=(Path.home()/'.local/share/e850-evidence/e850-tmu-readiness-c65bb6cd4731.json').read_bytes()
assert m['sha'](observed)=='9422718a6242acc7f632ba46d72378b7298eced8754da72e723a66d0e8d57e23'
rates={}
for row in json.loads(observed)['details']:
 match=re.fullmatch(r'FREQ=\w+\.devfreq_(mif|cam|int):([0-9:]+)',row)
 if match:rates[match[1]]=set(map(int,match[2].split(':')))
assert rates==m['FREQ']
dts=(m['SRC']/m['DTS']).read_bytes()
info=m['table_review'](dts)
orig=info['vendor_rows']
base='/exynos_is@14440000'
assert not any(v.startswith(base+'/is_dvfs') for v in n)
assert n[base+'/vender']['front_sensor_id']==(219).to_bytes(4,'big')
source=(m['SRC']/m['CAM']/'ischain/is-v8_20_0/is-hw-dvfs.c').read_text()
keys=re.findall(r'\{"(\w+_)"\s*,\s*(IS_SN_\w+)\}',source)
print('keys',len(keys),'rows',len(orig),'unsupported',len(info['unsupported']))
print('not_in_DT',[k for k,i in keys if k+'cam' not in orig])
print('not_parsed',sorted({v.rsplit('_',1)[0]+'_' for v in orig}-set(k for k,i in keys)))
print('selected',[(x,orig.get(x)) for x in ('front_preview_cam','front_preview_mif','front_preview_int','front_preview_high_speed_fps_mif','max_mif')])

import copy,struct,zlib
ports=(root/'ov5647-port-config.dtb').read_bytes()
assert m['sha'](ports)=='ed3d3ac0496960f2b9007822fd71863d0677eb2cc3a6fec4ee393d00fabb90b4'
_,mem2,expected,_=m['parse_fdt'](ports)
assert mem2==mem
def adjust(rows):
 assert set(rows)==set(orig) and len(rows)==236
 changed={}
 for k,v in rows.items():
  domain=k.rsplit('_',1)[1]
  if domain=='hpg':assert v==orig[k]
  elif v not in rates[domain]:
   assert domain=='mif' and v==1794000 and k in info['unsupported']
   changed[k]=max(rates[domain])
 assert len(changed)==46 and set(changed.values())=={1539000}
 return {**rows,**changed}
fixed=adjust(orig)
for k,v in [('front_preview_int',0),('front_preview_cam',1794000),('max_mif',1539000)]:
 try:adjust({**orig,k:v})
 except AssertionError:continue
 raise RuntimeError('negative test')
p=base+'/is_dvfs'
desc=re.findall(r'\btable0\s*\{\s*desc\s*=\s*"([^"]+)"',dts.decode())
assert desc==['dvfs table v0.0 for 12M/8M/5M']
expected[p]={}
expected[p+'/table0']={'desc':desc[0].encode()+b'\0',**{k:m['cell'](v) for k,v in fixed.items()}}
with tempfile.TemporaryDirectory() as tmp:
 f=Path(tmp)/'ov.dtb';f.write_bytes(ports)
 def put(*args):subprocess.run(['fdtput',*args],check=True)
 for node in (p,p+'/table0'):put('-c',f,node)
 put('-t','s',f,node,'desc',desc[0])
 for k,v in fixed.items():put('-t','i',f,node,k,str(v))
 out=f.read_bytes()
assert m['parse_fdt'](out)[1:3]==(mem,expected)
dst=root/'ov5647-dvfs-review.dtb'
with dst.open('xb') as f:f.write(out)
print(dst.name,len(out),m['sha'](out),hex(zlib.crc32(out)))
```

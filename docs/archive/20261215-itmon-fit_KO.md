# ITMON 시험 산출물을 일반 부팅 크기에 맞추기

기준 f18f0d6. **WSL Ubuntu에서 파일만 생성했다.** [기존 시험](20261215-itmon-live_KO.md)의 승인 및 실측은 일반 부팅 파일 교체·원격 복구·오류 검출 검증으로 확대하지 않는다.

[입력 생성](20261215-itmon-dvfs_KO.md)에서 Samsung 4.14의 정적 표와 5.10 드라이버를 사용했다. 이번에는 교수님 자료나 새 모듈 변경 없이 시험 파일을 다시 포장했다. 현재 활성 U-Boot 환경 사본의 e850_dtb는 mmc 0:18의 /boot/e850-r3-tmu-trial/ov5647.dtb를 0x8c000000에 읽고 크기 0x27684를 검사한다. e850_initrd는 같은 디렉터리의 trial-initramfs.cpio.gz를 0x8c300000에 읽고 0x2a2f38을 검사한다. 예비 슬롯의 별도 경로와 크기는 변경하지 않았다. 다른 보드에는 이 값들을 강제하지 않는다.

DTB에서 속성 이름 끝의 동일한 문자열을 공유하고 기존 토큰 순서·위치와 값을 보존했다. DTC 1.7.0의 정렬된 출력과 경고가 원본과 일치한다. unit_address_vs_reg 102건, unit_address_format 38건, unique_unit_address 20건, avoid_unnecessary_addr_size 2건이다. 기존 /ITMON@0 및 /reserved-memory/log_itmon 이름과 reg 유무에 관한 경고도 보존했다. 이 결과는 장치의 주소 배치가 모두 올바르다는 증거가 아니다.

initramfs는 zlib 1.3 memLevel 7로 단일 gzip을 만들었다. 5.10의 lib/decompress_inflate.c 181–183행이 소비한 길이를 돌려주고 init/initramfs.c 477–482행은 뒤의 0을 건너뛴다. WSL 작업본 SHA256은 각각 f0f38f38695d7faeafda3f6add0067f9ab876a4d0fc120482313452ebf8be043, 67b2fcc620107c435b3c7cda396df0078cf1431057afc0ae4d18e3415fa45bfe다. 저장 환경 편집·검사 제거·바이너리 잘라내기를 하지 않는다.

## WSL Ubuntu 실행 이력

첫 명령은 f18f0d6의 제어기를 사용한다. 다음 비교에서 p는 첫 명령이 출력한 전용 디렉터리로 지정했다. 자동 판정 회귀 시험은 수정된 제어기와 WSL 관리 환경에서 d를 비공개 증거 폴더 아래 e850-platform-boot-4c1dbfce19 경로로 지정했다. 개인 실험 재개용 코드다.

### 재포장과 반례

```bash
python3 -I - /tmp/e850-itmon-6QTi1MnY <<'PY'
import runpy,hashlib,struct,zlib,os,gzip,tempfile,subprocess,sys
from pathlib import Path
os.umask(0o077)
root=Path(sys.argv[1])
t=Path('tools/boot-stabilization')
def require(condition):
 if not condition:raise ValueError('input or output mismatch')
def digest(data):return hashlib.sha256(data).hexdigest()
def pinned(p,h):
 b=p.read_bytes()
 require(digest(b)==h)
 return b
pinned(t/'e850-ov-functional-trial.py','274b3753f3e93a4c65eb237fc8df5b389d21e63ec9d92555c5f06800df08b9ad')
pinned(t/'e850-residual-stabilization.py','f9ee03b653f3d2856dd7ff5e8d3fd90d0d2f6c4f9d36edfc9b2adfc5d5593353')
c=runpy.run_path(str(t/'e850-ov-functional-trial.py'))
parse=runpy.run_path(str(t/'e850-residual-stabilization.py'))['parse_fdt']
def get(n):
 size,h,crc=c['ITMON_FILES'][n]
 b=c['checked'](root/n,h,size)
 require(len(b)==size and '%08x'%zlib.crc32(b)==crc)
 return b
def packdt(raw,size):
 h,mem,nodes,pos=parse(raw)
 _,total,start,st,ro,v,last,cpu,ns,nt=h
 require(total==len(raw)==st+ns and size<total)
 b=bytearray(raw[:st])
 # Share NUL-terminated suffixes across property names. Preserve all structure tokens.
 strings=bytearray()
 names={k.encode('ascii')+b'\0' for props in nodes.values() for k in props}
 for name in sorted(names,key=lambda x:(-len(x),x)):
  if name not in strings:strings.extend(name)
 i=start
 while i<start+nt:
  tok,=struct.unpack_from('>I',b,i)
  i+=4
  if tok==1:i=(b.index(0,i)+4)&~3
  elif tok==3:
   length,off=struct.unpack_from('>II',b,i)
   key=raw[st+off:raw.index(0,st+off)+1]
   struct.pack_into('>I',b,i+4,strings.index(key))
   i+=8+((length+3)&~3)
  else:require(tok in (2,4,9))
 require(i==start+nt and tok==9 and st+len(strings)<=size)
 struct.pack_into('>I',b,4,size)
 struct.pack_into('>I',b,32,len(strings))
 out=bytes(b+strings).ljust(size,b'\0')
 h2,*content=parse(out)
 require(content==[mem,nodes,pos] and h2[2:8]==h[2:8] and h2[9]==nt)
 return out
def verifygz(b,data,limit):
 z=zlib.decompressobj(31)
 require(len(b)==limit and z.decompress(b)==data and z.eof and not z.unconsumed_tail)
 require(not any(z.unused_data) and gzip.decompress(b)==data)
 return len(z.unused_data)
dt=get('itmon-only.dtb')
init=get('itmon-trial.cpio.gz')
raw=gzip.decompress(init)
require(digest(raw)=='72a45a54d78925916ed8a6535a609ff833549de68b53f35d221bdaaeacb8aca4')
out=packdt(dt,0x27684)
z=zlib.compressobj(9,zlib.DEFLATED,31,7)
new=(z.compress(raw)+z.flush()).ljust(0x2a2f38,b'\0')
pad=verifygz(new,raw,0x2a2f38)
def dtcheck(b):
 return subprocess.run(['dtc','-I','dtb','-O','dts','-s','-'],input=b,capture_output=True,check=True)
a=dtcheck(dt);b=dtcheck(out)
require(a.stdout==b.stdout and a.stderr==b.stderr)
for test in (lambda:packdt(dt,142232),lambda:packdt(dt[:-1],0x27684),lambda:verifygz(new[:-1],raw,len(new)),lambda:verifygz(new[:-1]+b'X',raw,len(new)),lambda:verifygz(new,raw[:-1],len(new))):
 try:test()
 except (ValueError,RuntimeError):continue
 raise ValueError('invalid input accepted')
print('PASS 5 NEGATIVE',zlib.ZLIB_RUNTIME_VERSION,'gzip pad',pad,'DT pad',len(out)-sum(parse(out)[0][i] for i in (3,8)),'nodes',len(parse(out)[2]),'dts',digest(a.stdout),'dtc warnings',len(a.stderr.splitlines()))
folder=Path(tempfile.mkdtemp(prefix='e850-itmon-fit-',dir='/tmp'))
print(folder)
for name,data in [('ov5647.dtb',out),('trial-initramfs.cpio.gz',new)]:
 p=folder/name
 with p.open('xb') as f:f.write(data)
 require(p.read_bytes()==data)
 print(name,len(data),digest(data),'%08x'%zlib.crc32(data))
PY
```

### 별도 도구로 비교

```bash
set -eu
p=/tmp/e850-itmon-fit-xp673q69
q=/tmp/e850-itmon-6QTi1MnY
gzip -t "$p/trial-initramfs.cpio.gz"
cmp <(gzip -dc "$p/trial-initramfs.cpio.gz") <(gzip -dc "$q/itmon-trial.cpio.gz")
python3 -I - "$p/ov5647.dtb" "$q/itmon-only.dtb" <<'PY'
import ctypes as c,sys
from pathlib import Path
lib=c.CDLL('libfdt.so.1')
full=lib.fdt_check_full
full.argtypes=[c.c_void_p,c.c_size_t]
full.restype=c.c_int
for f in sys.argv[1:]:
 b=Path(f).read_bytes()
 assert full(b,len(b))==0 and full(b,len(b)-1)<0
 print('libfdt pass',len(b))
PY
dtc -I dtb -O dts -s - < "$p/ov5647.dtb" 2>&1 >/dev/null |sed -n 's/.*Warning (\([^)]*\)).*/\1/p'|sort|uniq -c
date
```

### 복귀 후 결과 판정

```python
import runpy,inspect
from pathlib import Path
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
p=d.parent/'e850-itmon-boot-26b625d472'
a=(p/'itmon.txt').read_text()
b=(p/'e850-itmon-return-f08c318fd6/itmon.txt').read_text()
test=m['itmon_result']
test(a,b)
for x,y in [(a,b+b),(b,a),(a+a,b),('',b),(a,''),(a,a),(b,b)]+[('ITMON_OBSERVED '+v+'\n',b) for v in ('1 0 1 1','1 1 0 1','1 1 1 0','1 1 2 1','1 1 1 2')]:
 try:test(x,y)
 except RuntimeError:continue
 raise ValueError('invalid trial result accepted')
s=inspect.getsource(m['itmon_restore'])
assert s.index('collect_restored(')<s.index('itmon_result(')<s.index('ITMON_BINDING_AND_IRQ_REGISTRATION_PASS')
for key in ('itmon_resume','tmu_boot'):
 assert 'itmon_restore(f,ctx,result,boot,fresh)' in inspect.getsource(m[key])
print('REAL_RECORDS_AND_12_NEGATIVES_PASS')
```

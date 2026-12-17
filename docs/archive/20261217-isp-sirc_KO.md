# E850-96 OV5647용 초기 색 보정 후보

2026-12-17 10:11 KST, a57afe9 기준 WSL Ubuntu 실험. [정적 행렬 비교](20261217-isp-mapping_KO.md)에서 찾지 못한 내부 위치를 이번에 삼성 DDK의 직렬화 코드에서 식별했다. 입력 바이너리를 실행하지 않았다. 보드 설치와 ISP 동작은 미실시다.

## 내부 형식

[공식 erd850](20261215-isp-source_KO.md) b15a82a9의 is_lib.bin 86a640aa…에서 0x1fa2e0 주변의 매직 검사, 0x1fa32c 이후의 이름별 크기 분기 및 0x428870부터의 이름 포인터 65개를 정적 대조했다. 아래 주소는 이 파일의 오프셋에만 해당한다. 다른 DDK에 적용하지 않는다. 4H5YC·5E9의 3AA/ISP 각 2개 항목에서 모두 매직 0x35700068, 길이 327429, SDK 표기 SIRC-ISP-SDK-R2.02.00을 확인했다. 8 B 헤더와 65개 구역의 길이 합 및 끝의 0 세 바이트를 합치면 정확히 327440 B다. GM1SP는 5E9와 동일해 제외했다.

- 0x2d3f3c에서 ccmTuning 길이 8456 B, 0x2d44e4부터 주간 8개 항목의 시작 136 B와 간격 244 B, 0x2c20c4부터 PreCCM의 signed 16비트 계수 9개를 확인했다. 네 블록의 33개 슬롯에서 세 행 모두 합이 256이다. 1/256은 이에 근거한 해석이다. OuterCCM과 후속 벡터 연산까지 동일한 색 응답을 보장하지 않는다.
- 0x2c3350에서 rgbGammaTuningParams 길이 9780 B, 0x2c3444부터 실내·실외 공통 및 채널별 출력 표 8개와 X 축을 식별했다. 각 표는 unsigned 16비트 65개이며 공식 예시에서 처음 32개가 증가하고 나머지가 최댓값 16383이다. X 축은 보존했다.
- [구역별 차이](20261217-isp-sections.tsv)는 각 327440 B 항목의 시작 기준 오프셋과 크기, 4H5YC 내부 0↔1, 5E9 내부 0↔1, 두 센서의 0끼리와 1끼리 서로 다른 바이트 수다. 총 65개 중 24개에서 차이가 있었다. 동일 바이트도 OV5647에 적합하다는 뜻은 아니다.

## 4700 K 가정의 첫 조합

[호스트 조립 코드](../../tools/desktop/e850_ov5647_setfile.py) SHA256 1db2faf051f82b5992e803270e56322000adcfe4c83ff7934fb5f131c43b4be2. [광원과 감마 원본](20261217-ov5647-color_KO.md), [MCSC 생성](20261216-isp-resume_KO.md). 공식 5E9의 표와 두 블록을 사용했다. 동일 계열 E850 V3 예시이며 학생 모듈과 같은 2592×1944 및 VGA 크기 설정이 있다는 점만 참고했다. 센서 배열과 타이밍이 다르다. normal preview 시나리오 0은 항목 0을 선택한다.

- 4700 K는 Raspberry Pi 표의 한 지점이다. 현재 보드에서 측정한 색온도가 아니다. AWB 좌표의 단위를 모르므로 주간 8칸에 같은 값으로 넣은 정적 비교본이다. 4700 K의 단순 환산 범위 −172…515는 삼성 예시의 −141…414를 넘는다. 단위행렬과 1:1 보간 후 행 합을 256으로 보정해 −86…386을 얻었다. 3000 K의 절반 강도도 −185…440이라 제외했다. 관측 범위는 실험용 선택 조건으로, 하드웨어 허용 범위는 미확정이다.
- 14비트 X 축에 OV5647 곡선을 보간했다. 16비트 입력 65536개와 원본 곡선 사이 최대 정규화 오차 0.0014278. 실제 영상 색 오차는 미측정이다. 기존 N23 수동 색·톤 제어를 중복 적용하지 않는다.
- 3AA/ISP 항목별 534 B와 495 B, 학생 MCSC 208 B만 달라졌다. 변경 허용 구간 밖은 동일하다. 다른 센서의 AE·AWB·렌즈 및 잔여 색 처리, VRA, 꼬리 64 B를 보존했다. 꼬리의 무결성 규칙은 미확인이다. 기존 V3 조립기 재구성, 커널 파서 발췌의 WSL ASan·UBSan 및 ARM64 정적 QEMU 시험을 통과했다. 오류 10건 거부. DDK 적재·실제 센서 동작·ISP 출력은 검증하지 않았다.
- 비공개 WSL ~/.local/share/e850-evidence/e850-offline-ccm-Oat0kVrV/ov5647-4700K.candidate, 권한 0600, 656956 B, SHA256 d63e2df16e19918046e9882e0f9ac4419a1de14282e781cb4dc157b610ed9994. 원본 배포권과 별개로 파생 파일은 공개하지 않는다. Library 미연결. 설치 파일명으로 복사하지 않는다.

## 실행 기록

아래는 개발 환경의 경로다. 최초 조립 시 과거 packer의 src가 JSON 경로 변수를 덮어쓰면서 AttributeError가 발생했다. 별도 이름공간에서 pack과 code만 가져왔다. WSL 파서 통과 후 qemu-aarch64 명령 부재로 저장 전에 멈춰 기존 qemu-aarch64-static을 확인하고 ARM64 분기만 이어갔다. 아래 두 번째 명령의 ARM64 반복문에 WSL용 ('cc',['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie'],[])를 추가하면 일반 WSL에서도 확인할 수 있다.

### 공식 바이너리와 65개 구역의 대응

WSL Ubuntu · SHA256 `a595f6e5d62044cc86e16d9cfcbabb89246fccc2980d59bccb4af4cf8cc57926`

```bash
python3 -I - <<'PY'
import collections,struct,subprocess,hashlib,math,re
from pathlib import Path
refroot='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
rev='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'
def get(name):
 return subprocess.check_output(['git','-C',refroot,'show',rev+name+'.bin'])
samples=[]
for model,digest in [('4h5yc','9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26'),('5e9','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')]:
 data=get('setfile_'+model)
 assert hashlib.sha256(data).hexdigest()==digest
 for off,n in struct.iter_unpack('<II',data[880:896]):
  b=data[920+off:920+off+n]
  assert len(b)==n==327440
  samples.append(b)
lib=get('is_lib')
assert hashlib.sha256(lib).hexdigest()=='86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'
def cstr(i):
 return lib[i:lib.find(b'\0',i)][:120].decode('ascii','replace')
def refs(begin=131072,end=0x3a0000):
 regs={}
 for i in range(begin,end,4):
  op=struct.unpack_from('<I',lib,i)[0];rd=op&31;rn=(op>>5)&31
  if (op&0x9f000000)==0x90000000:
   imm=((op>>29)&3)+((op>>3)&0x1ffffc)
   regs[rd]=(i,(i&~4095)+((imm-((imm>>20)<<21))<<12))
  if op&0xffc00000==0x91000000 and rn in regs:
   o,v=regs[rn]
   if i-o<=100:
    yield (i,v+((op>>10)&4095))
keys={m.start():m.group()[1:-3].decode() for m in re.finditer(rb'"[a-zA-Z0-9_]{1,}" :',lib)}
hits={i:keys[v] for i,v in refs() if v in keys}
def brief(s,n):
 print(' '.join(f'{i:x}:{k}' for i,k in hits.items() if s<=i<s+n))
def ins(i):
 return struct.unpack_from('<I',lib,i)[0]
def calls(start,end):
 for i in range(start,end,4):
  z=ins(i)
  if z&0x7c000000==0x14000000:
   yield i,i+((z&0x3ffffff)-((z&0x2000000)<<1))*4
base=struct.unpack_from('<Q',lib,0x428870)[0]-0x3d6ba9
names=[cstr(i-base) for i in struct.unpack_from('<65Q',lib,0x428870)]
def sx(i,n):
 return (i^(1<<(n-1)))-(1<<(n-1))
labels={i:cstr(v) for i,v in refs(0x1fa32c,0x1fa884) if 0x3a0000<=v<0x41ffff}
def decode():
 match={}
 for i,target in calls(0x1fa37c,0x1fa884):
  if target!=0xe3b00:continue
  k={0x1fa380:'SdkVersion',0x1fa390:'PlatformDataTuning',0x1fa3a0:'AFC',0x1fa3b0:'af'}.get(i,labels.get(i-4))
  p=i+4
  assert ins(p)&0xff00001f in (0x34000000,0x35000000)
  d=p+4 if ins(p)>>24==0x35 else p+4*sx((ins(p)>>5)&0x7ffff,19)
  if d==0x1fa364:size=320
  elif d==0x1fa884:size=588
  elif ins(d)&0xffe0001f==0x52800008:size=(ins(d)>>5)&65535
  else:raise ValueError(k)
  match[k]=size
 return match
match=decode()
assert list(match)==names and sum(match.values())==327429
sections={};pos=8
for k in names:
 sections[k]=[b[pos:pos+match[k]] for b in samples]
 pos+=match[k]
assert all(struct.unpack_from('<II',b)==(896532584,pos-8) and b[pos:]==bytes(3) for b in samples)
assert hits[0x2c20c4]=='PreCCM' and hits[0x2c2210]=='OuterCCM'
assert ins(0x2d3f3c)==0x52842102 and ins(0x2c3350)==0x5284c682
assert ins(0x2c2098)==0x52801e82
def fields(start,end,baseop,scale):
 return [((ins(i)>>10)&4095)*scale for i in range(start,end,4) if (ins(i)&0xffc003ff)==baseop]
assert fields(0x2c20c4,0x2c2210,0x79c00282,2)==list(range(0,18,2))
slots=['outdoorCcm','shadyCcm']+['indoorCcm'+str(i) for i in range(6)]
for j,k in enumerate(slots):
 addr=0x2d44e4+40*j
 assert hits[addr]==k and ins(addr+8)==0x91000281+((136+244*j)<<10)
 assert list(calls(addr+16,addr+20))[0][1]==0x2c206c
assert [hits[i] for i in (0x2c3444,0x2c34cc,0x2c355c,0x2c3704,0x2c38ac)]==['usDualGammaLutRGB'+k for k in ('Indoor','Outdoor','Indoor3','Outdoor3')]+['usGammaLutRGBX']
assert fields(0x2c3444,0x2c3910,0x79400282,2)==list(range(16,1057,130))
assert sum(ins(i)==0xf10202ff for i in range(0x2c3444,0x2c3910,4))==9
p=8
for k,items in sections.items():
 print(k,p,match[k],*[sum(x!=y for x,y in zip(items[i],items[j])) for i,j in ((0,1),(2,3),(0,2),(1,3))])
 p+=match[k]
for s in sections['rgbGammaTuningParams']:
 for row in struct.iter_unpack('<65H',s[16:1186]):
  assert row[0]==0 and row[31:]==(16383,)*34 and all(a<b for a,b in zip(row[:31],row[1:32]))
for s in sections['ccmTuning']:
 for j in range(33):
  for r in range(3):
   assert sum(struct.unpack_from('<3h',s,136+244*j+6*r))==256
print('MAPPED',p)
PY
```

### 기존 조립기와 커널 파서로 후보 생성

WSL Ubuntu · SHA256 `6d57d85966539defed75a891da19b9c720ba67740b40a82fec07827f5bd27c71`

```bash
python3 -IB - <<'PY'
import collections,struct,subprocess,hashlib,math,re
from pathlib import Path
refroot='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
rev='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'
def get(name):
 return subprocess.check_output(['git','-C',refroot,'show',rev+name+'.bin'])
samples=[]
for model,digest in [('4h5yc','9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26'),('5e9','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')]:
 data=get('setfile_'+model)
 assert hashlib.sha256(data).hexdigest()==digest
 for off,n in struct.iter_unpack('<II',data[880:896]):
  b=data[920+off:920+off+n]
  assert len(b)==n==327440
  samples.append(b)
import sys,tempfile,json,bisect,shutil
assert shutil.which('qemu-aarch64-static') and shutil.which('aarch64-linux-gnu-gcc')
from fractions import Fraction
sys.path.insert(0,str(Path('tools/desktop').resolve()))
import e850_ov5647_setfile as gen
src=Path('/tmp/e850-color-bVjudNUM/ov5647.json')
mc=Path.home().joinpath('.local/share/e850-evidence/e850-inactive-tonemap-9f4aov24/output.mcsc').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(Path(gen.__file__).read_bytes())=='1db2faf051f82b5992e803270e56322000adcfe4c83ff7934fb5f131c43b4be2'
assert sha(Path('tools/desktop/e850_ov5647_color.py').read_bytes())=='2f3fa187802575a065a6af1e6a812c59d957697ebdf469bb3a939721251b640d'
p=Path('docs/archive/20261216-isp-pack_KO.md').read_bytes()
assert sha(p)=='d7064612d7d63136938836f46c3c2436e8c498ba56602f4e23f15a9348e7c51a'
s=p.decode().split("python3 -I - live <<'PY'\n",1)[1]
s=s[:s.index('maps=[[0]')]+s[s.index("code=r'''"):s.index('with tempfile.TemporaryDirectory()')]
s=s.replace('e850-ispcals-QTUwxQWm','e850-frame-ctrl-FAWo1iTb')
scope={}
exec(compile(s,'archived-packer','exec'),scope)
pack,code=scope['pack'],scope['code']
points=next(r['rpi.contrast']['gamma_curve'] for r in json.loads(src.read_bytes())['algorithms'] if 'rpi.contrast' in r)
def interp(v,x,y):
 i=min(len(x)-2,bisect.bisect_right(x,v)-1)
 return y[i]+(v-x[i])*(y[i+1]-y[i])/(x[i+1]-x[i])
def verify(blob):
 assert len(blob)==656956 and blob[:920]==data[:920] and blob[655800:656772]==mc and blob[656772:]==data[656772:]
 rows=[struct.unpack_from('<70I',blob,28+i*280) for i in range(3)]
 blocks=[blob[920+o:920+o+n] for o,n in struct.iter_unpack('<II',blob[880:920])]
 assert pack(rows,blocks,blob[-64:])==blob and rows[0][0]==0
 for i,block in enumerate(blocks[:2]):
  old=samples[i+2]
  original=bytearray(block)
  allowed=[(166076,167116)]+[(180380+244*j,180398+244*j) for j in range(8)]
  for a,b in allowed:original[a:b]=old[a:b]
  assert original==old
  v=list(struct.iter_unpack('<65H',block[166076:167246]))
  assert len(set(v[:8]))==1
  x,y=v[8][:32],v[0][:32]
  assert v[0][31:]==(16383,)*34
  error=max(abs(interp(t*16383/65535,x,y)/16383-interp(t,points[::2],points[1::2])/65535) for t in range(65536))
  print('block',i,'delta',sum(a!=b for a,b in zip(block,old)),'max normalized error',round(error,7))
  for j in range(8):
   m=struct.unpack_from('<9h',block,180380+244*j)
   assert all(sum(m[s:s+3])==256 for s in (0,3,6))
   assert m==gen._matrix(src,4700,Fraction(1,2))
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 wrong=d/'wrong.json';wrong.write_bytes(src.read_bytes()+b' ')
 axis=struct.unpack_from('<65H',samples[2],167116)
 for bad in [lambda:gen.compose(data[:-1],mc,src,4700),lambda:gen.compose(data,mc,wrong,4700),
             lambda:gen.compose(data,mc[:-1],src,4700),lambda:gen.compose(data,mc,src,5000),
             lambda:gen.compose(data,mc,src,3000),lambda:gen._block(samples[2][:-1],src,(0,)*9),
             lambda:gen._block(bytes(327440),src,(0,)*9),lambda:gen._curve(src,axis[:-1]),
             lambda:gen._curve(src,axis[:3]+axis[2:3]+axis[4:]),lambda:gen._curve(src,axis[:-1]+(0,))]:
  try:bad()
  except ValueError:continue
  raise AssertionError
 print('reject 10')
 for t in [3000,4700,6500]:
  for f in [Fraction(1),Fraction(1,2)]:
   v=gen._matrix(src,t,f)
   print(t,str(f),min(v),max(v))
 blob=gen.compose(data,mc,src,4700)
 verify(blob)
 for cc,flags,cmd in [('aarch64-linux-gnu-gcc',['-static'],['qemu-aarch64-static'])]:
  exe=str(d/'parse')
  subprocess.run([cc,'-x','c',*flags,'-o',exe,'-'],input=code.encode(),check=True)
  subprocess.run(cmd+[exe],input=blob,check=True)
  print(cc,'V3_LAYOUT_OK')
 out=Path(tempfile.mkdtemp(prefix='e850-offline-ccm-'))/'ov5647-4700K.candidate'
 with out.open('xb') as f:f.write(blob)
 out.chmod(0o600)
 assert out.read_bytes()==blob
 print('OFFLINE',out,len(blob),sha(blob),'scaler delta',sum(a!=b for a,b in zip(mc,data[655800:656772])))
PY
```

### 개인 경로 보존과 검증

WSL Ubuntu · SHA256 `dbde9cc961fcf6926d605090f5afedc3dedd0375793b0b31929534cee10e79a9`

```bash
set -eu
umask 077
d=$(mktemp -d "$HOME/.local/share/e850-evidence/e850-offline-ccm-XXXXXXXX")
f=ov5647-4700K.candidate
install -m 600 /tmp/e850-offline-ccm-l51sge9s/"$f" "$d/$f"
cd "$d"
echo "d63e2df16e19918046e9882e0f9ac4419a1de14282e781cb4dc157b610ed9994  $f" | sha256sum -c -
stat -c '%a %s %n' "$d/$f"
```

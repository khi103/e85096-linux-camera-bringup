# OV5647 고정 광원 후보와 중립 대조군

2026-12-17 10:19 KST · 86b26e8의 [삼성 내부 형식](20261217-isp-sirc_KO.md)에서 이어진 WSL 실험. 실물 펌웨어 경로와 기존 앱을 변경하지 않았다. [조립 모듈](../../tools/desktop/e850_ov5647_setfile.py)은 호스트에서만 사용한다. 두 파일은 배포 금지 상태의 개인 비교 자료다.

## 센서와 보정 경로

1. 이전 [CIS 조회 추가본](20261217-ov5647-limits_KO.md) 0fc972fe…의 VGA 모드는 0x3503에 0을 써서 센서 AEC·AGC를 사용한다. CIS에는 노출·게인 범위 조회가 있지만 프레임별 수동 설정 함수가 없다. 센서 노출 설정과 DDK의 통계용 AE를 혼동하지 않는다. 두 후보에서 31200 B ae 구역을 그대로 뒀다. 수동 노출 강제와 이중 제어는 하지 않는다.
2. 삼성 vendor/default/is-vender.c 08273c3f… 287~298행은 EEPROM 또는 OTP가 있을 때 데이터를 복사한다. hardware/is-hw-3aa.c ea51124a… 1105~1124행은 튜닝 적용 후 보정 데이터를 넘겨 결과를 조회한다. 네 공식 예시 항목 모두 aaIF+348~350의 bUseFROMCalData_AF·AWB·AS가 1이다. is_lib.bin 86a640aa…에서 UpdateTuneSet_Legacy의 0x146ca0, 0x146ce8, 0x146ed4, 0x146d58과 0x146ee4의 LSC 진단을 대조했다. 실기기에서 어느 분기를 쓰는지는 미확인이다.
3. 고정 초점, 사용 가능한 모듈 보정 메모리가 없다고 가정한 별도 입력에서만 세 값에 0을 사용했다. 이 조건은 실물 모듈에 대한 판정이 아니다. CRC 오류를 이 조건으로 재해석하지 않는다. DDK 코드와 오류 처리, 보정 데이터 검사 및 드라이버 호출은 변경하지 않았다. 실제 보정 메모리와 모듈 구성을 확인하기 전 적용하지 않는다.
4. awbb+8의 조정값 두 개와 +14의 세 게인에서 공식 1024 기준을 참고했다. +12의 수동 설정과 4700 K 가정의 R/G/B 1413/1024/1333을 사용한다. aaIF의 원래 masterDefault, 센서별 다른 AWB 로직과 상호작용은 미검증이다. [OV5647 참조 표](20261217-ov5647-color_KO.md)의 값은 이 보드의 광원 측정값이 아니다.
5. grasTuning+2352부터 6600 B씩 6개 절대 이득 표를 확인했다. 각 33×25×4 u16이며 네 공식 항목에서 내용이 같고 중앙이 대부분 128이었다. 별도 grasLutTuning은 signed 값이므로 덮어쓰지 않았다. [VC4 격자](https://github.com/raspberrypi/libcamera/blob/670581c2f85fed5b4596bc19275748a7b8316579/src/ipa/rpi/controller/controller.cpp#L35)와 [렌즈 밝기 보정](https://github.com/raspberrypi/libcamera/blob/670581c2f85fed5b4596bc19275748a7b8316579/src/ipa/rpi/controller/rpi/alsc.cpp#L742-L763)의 밝기 항만 사용한다. 16×12 셀 중심에서 전체 화면의 균일한 33×25 노드로 선형 보간하고 가장자리에서는 가까운 셀, 최소 이득은 128로 정규화했다. 색별 렌즈·크롭·광축을 측정하지 않아 네 평면을 동일하게 뒀다. 공식 uBypass=0, CGrasDisable=1을 유지했다. 이 표가 실제로 적용되는지는 알 수 없다.

## 후보와 결과

WSL ~/.local/share/e850-evidence/ 아래 권한 0600, 각 656956 B. 원본과 파생 바이너리는 GitHub에 올리지 않았다. Library 미연결.

| 입력 | 보존 위치 | SHA256 |
|---|---|---|
| 4700 K, 격자 128~208 | e850-offline-fixed-t6llk698/ov5647-fixed-4700K.candidate | 09cc3e4026c8fd4965b3e225fe8e9dcf1211ba7867bf5d3e88e2c265ebaffe60 |
| 이득 중립, 격자 128 | e850-offline-neutral-deh667q8/ov5647-neutral-4700K.candidate | d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c |

- WSL ASan·UBSan와 ARM64 QEMU 커널 파서 통과. 두 입력에서 각각 지정한 필드와 보존 범위의 변조 11건을 호스트 대조로 거부했다. 두 번째 조립 코드에서 첫 번째 입력의 해시도 재현했다. DDK가 거부하거나 승인한 기록은 없다.
- [실제 RAW 4장](20261216-ov-xfce_KO.md) e7ff7998… 재사용. 추가 촬영 없음. BGGR 셀 76800개, 채널 230400개/장. 검정 16, 백색 1023을 가정했다. 게인 → PreCCM → 밝기 격자 순서의 선형 계산에서 1 초과인 채널 수다. 실제 ISP의 처리 순서·DRC·채널별 보정과 다를 수 있다. 오른쪽 대조군은 색 행렬과 감마를 유지한 채 화이트 밸런스와 렌즈 이득을 모두 1로 두었다.

| 프레임 | RAW 1023 포함 셀 | 게인만 | PreCCM까지 | 격자까지 | 격자로 추가된 채널 중 원본 무포화 셀 | 중립 대조군 |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 1321 | 2649 | 2702 | 3015 | 18 | 287 |
| 1 | 1686 | 3248 | 3394 | 10389 | 6560 | 560 |
| 2 | 6635 | 24058 | 26728 | 44489 | 13628 | 8156 |
| 3 | 9303 | 29817 | 32731 | 46651 | 9890 | 9402 |

고정 이득을 정상 설정으로 채택하지 않는다. 마지막 프레임은 렌즈 이득 추가로 13920개가 더 넘었다. 중립 대조군의 4.08%는 색 정확도나 실제 ISP 동작을 증명하지 않는다. 촬영하려면 먼저 모듈 보정 경로와 제어 우선순위를 확인하고, 복구가 가능한 부팅에서 단독 점유·76°C 감시·자동 종료가 연결된 한 프레임 시험이 필요하다. 장면은 균일한 무광 흰색 면과 중성 회색·색 표본을 분리하고 광원을 기록한다. 촬영 후 프레임 번호와 M0P 출력, 색 포화, 센서 정지 및 열·오류 로그를 확인한다. 하드웨어 ISP 촬영 0장.

## WSL 실행 이력

첫 고정 광원 조립 당시 소스 276127ff…에 중립 대조군 선택만 추가한 최종본 a184a387b4efba3859f547cb8d16677a420add8803c7c615ca1f1bedd242cbcc를 사용한다. 아래 첫 조립 명령의 과거 해시를 재현하려면 최종본에서 neutral_control 인자를 제거하고 gains와 plane을 고정 광원 분기의 두 줄로 되돌린다. 최신 명령은 두 파일을 모두 생성해 첫 결과와 일치하는지 대조한다. 실행 시 mkdtemp 결과 경로를 사용한다.

### DDK 구역과 입력 형식

WSL Ubuntu · SHA256 `9c870c1918270312067a8ae83decb6fd3d1be17d84fdcc76ccafdc87236ef60b`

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
for key,pc,n in [('aaIF',0x272da4,372),('awbb',0x2a9b88,17880),('grasTuning',0x2d5470,41960),('grasLutTuning',0x2d8358,26532)]:
 assert match[key]==n and ins(pc)==(0x52800002+(n<<5))
def field(pc,name,lpc,offset,op,scale):
 assert hits[pc]==name and ins(lpc)==op+((offset//scale)<<10)
for i,k in enumerate(('AF','AWB','AS')):
 field(0x273198+i*44,'bUseFROMCalData_'+k,0x2731a0+i*44,348+i,0x39400282,1)
field(0x2a9bec,'awbCalibrationAdjustGains',0x2a9c0c,8,0x79400282,2)
field(0x2a9c6c,'AwbManualEnable',0x2a9c74,12,0x39400282,1)
field(0x2a9c98,'AwbManualRGBGains',0x2a9cac,14,0x79400282,2)
field(0x2d54ec,'uBypass',0x2d54f8,16,0xb9400282,4)
field(0x2d5520,'CGrasDisable',0x2d5528,20,0x79400282,2)
field(0x2d6bc8,'lutGridGainGolden',0x2d6bdc,2352,0x79400282,2)
assert hits[0x2d6c44]=='lutGridGain'
assert [((ins(pc)>>5)&65535) for pc in [0x2d6c88,0x2d6d10,0x2d6d94,0x2d6e14,0x2d6e94]]==[8954+6600*i for i in range(5)]
assert b'ISP_GrasLutHandler_33_25_Create' in lib and b'ISP_GrasBlockLut25x33.cpp' in lib
assert hits[0x2d83cc]=='lut' and ins(0x2d83e4)==0x79c00682
for pc,off in [(0x146ca0,349),(0x146ce8,350),(0x146ed4,350),(0x146d58,348)]:
 assert ins(pc)==0x39400328+(off<<10)
assert dict(refs(0x146edc,0x146eec))[0x146ee4]==0x3a251e
assert 'Load LSC data from setfile' in cstr(0x3a251e)
for j in range(4):
 t=sections['grasTuning'][j]
 print(j,'from',tuple(sections['aaIF'][j][348:351]),'gras',struct.unpack_from('<IH',t,16),'awb',struct.unpack_from('<HHBx3H',sections['awbb'][j],8))
 assert 128==min(struct.unpack_from('<19800H',t,2352))
 assert max(struct.unpack_from('<19800H',t,2352))<=889
assert len(set(x[2352:41952] for x in sections['grasTuning']))==1
print('absolute grids agree',len(set(sections['grasLutTuning'])))
PY
```

### 첫 고정 광원 조립 이력

WSL Ubuntu · SHA256 `1b9fbaf28acf52fa7e38b8a61f13395d2f56f873244adf6e3d1afbc1d7f0d64f`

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
assert sha(Path(gen.__file__).read_bytes())=='276127ffc473dac719b036262b7a814c059d550035d144491214109bb6216620'
assert sha(Path('tools/desktop/e850_ov5647_color.py').read_bytes())=='2f3fa187802575a065a6af1e6a812c59d957697ebdf469bb3a939721251b640d'
p=Path('docs/archive/20261216-isp-pack_KO.md').read_bytes()
assert sha(p)=='d7064612d7d63136938836f46c3c2436e8c498ba56602f4e23f15a9348e7c51a'
s=p.decode().split("python3 -I - live <<'PY'\n",1)[1]
s=s[:s.index('maps=[[0]')]+s[s.index("code=r'''"):s.index('with tempfile.TemporaryDirectory()')]
s=s.replace('e850-ispcals-QTUwxQWm','e850-frame-ctrl-FAWo1iTb')
scope={}
exec(compile(s,'archived-packer','exec'),scope)
pack,code=scope['pack'],scope['code']
import os
for tool in ('cc','qemu-aarch64-static','aarch64-linux-gnu-gcc'):
 assert shutil.which(tool)
base=gen.compose(data,mc,src,4700)
assert sha(base)=='d63e2df16e19918046e9882e0f9ac4419a1de14282e781cb4dc157b610ed9994'
blob=gen.compose_fixed_light(data,mc,src)
print('candidate',len(blob),sha(blob))
rpi=next(a['rpi.alsc'] for a in json.loads(src.read_bytes())['algorithms'] if 'rpi.alsc' in a)
lut=rpi['luminance_lut']
assert rpi['luminance_strength']==0.5
def verify2(b):
 assert len(b)==len(base)
 tmp=bytearray(b)
 for p in (920,328360):
  assert b[p+180220:p+180223]==bytes(3)
  assert struct.unpack_from('<HHBx3H',b,p+145024)==(1024,1024,1,1413,1024,1333)
  grid=struct.unpack_from('<825H',b,p+191052)
  assert min(grid)==128 and max(grid)<=889
  assert b[p+191052:p+230652]==struct.pack('<825H',*grid)*24
  for y in range(12):
   for x in range(16):
    expected=128*(1+lut[16*y+x])/(1+min(lut))
    assert abs(grid[33*(2*y+1)+2*x+1]-expected)<=0.5
  assert grid[0]==grid[34] and grid[-1]==grid[-35]
  for a,z in ((145024,145029),(145030,145036),(180220,180223),(191052,230652)):
   tmp[p+a:p+z]=base[p+a:p+z]
 assert tmp==base
verify2(blob)
print('gain limits',min(struct.unpack_from('<825H',blob,191972)),max(struct.unpack_from('<825H',blob,191972)))
print('delta',sum(a!=b for a,b in zip(blob,base)))
for pos in (0,920+105476,920+145028,920+145029,920+180220,920+188720,920+191052,328360+230651,328360+230660,655800,len(blob)-1):
 m=bytearray(blob);m[pos]^=1
 try:verify2(bytes(m))
 except AssertionError:continue
 raise ValueError(pos)
print('11 faults rejected')
with tempfile.TemporaryDirectory() as tmp:
 for cc,flags,cmd in [('cc',['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie'],[]),('aarch64-linux-gnu-gcc',['-static'],['qemu-aarch64-static'])]:
  exe=tmp+'/parse'
  subprocess.run([cc,'-x','c',*flags,'-o',exe,'-'],input=code.encode(),check=True)
  subprocess.run(cmd+[exe],input=blob,check=True)
  print(cc,'V3_LAYOUT_OK')
os.umask(0o077)
out=Path(tempfile.mkdtemp(prefix='e850-offline-fixed-',dir=Path.home()/'.local/share/e850-evidence'))/'ov5647-fixed-4700K.candidate'
with out.open('xb') as f:f.write(blob)
assert out.read_bytes()==blob and out.stat().st_mode&0o777==0o600
print(out.parent.name)
PY
```

### 곡선 및 채널 계산

WSL Ubuntu · SHA256 `55b33aa2d8bd0143259a1f4bb0c7c06c8b10315747851585a52e021a8624ded1`

```bash
python3 -I - <<'PY'
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
from bisect import bisect_right
import array,sys
p=Path.home()/'.local/share/e850-evidence'
raw=(p/'e850-ov-gui-w461butj/burst.raw').read_bytes()
assert sha256(raw).hexdigest()=='e7ff7998eb424a3cad5682ed3ad99318a417ec07b0524195044f91c21e66d02b'
assert sys.byteorder=='little' and len(raw)==3072000
b=(p/'e850-offline-fixed-t6llk698/ov5647-fixed-4700K.candidate').read_bytes()
assert sha256(b).hexdigest()=='09cc3e4026c8fd4965b3e225fe8e9dcf1211ba7867bf5d3e88e2c265ebaffe60'
assert unpack_from('<I',b,28)[0]==0
m=unpack_from('<9h',b,920+180380)
g=unpack_from('<3H',b,920+145030)
l=unpack_from('<825H',b,920+191052)
x=unpack_from('<32H',b,920+167116)
y=unpack_from('<32H',b,920+166076)
def tone(a):
 u=min(1,max(0,a))*16383
 j=min(30,bisect_right(x,u)-1)
 return (y[j]+(y[j+1]-y[j])*(u-x[j])/(x[j+1]-x[j]))/16383
def light(i,j):
 x=(i+.5)/10;y=(j+.5)/10
 k=int(y)*33+int(x)
 x-=int(x);y-=int(y)
 return ((l[k]*(1-x)+l[k+1]*x)*(1-y)+(l[k+33]*(1-x)+l[k+34]*x)*y)/128
assert tone(0)==0 and tone(1)==1 and all(tone(t/1023)<=tone((t+1)/1023) for t in range(1023))
for f in range(4):
 s=raw[f*768000:(f+1)*768000]
 assert not any(s[614400:])
 r=array.array('H',s[:614400])
 assert min(r)<max(r)<=1023
 means=[0.]*3;low=0;over=[0,0]
 for j in range(240):
  for i in range(320):
   o=j*1280+i*2
   rgb=(r[o+641],(r[o+1]+r[o+640])/2,r[o])
   v=[max(0,c-16)/1007*w/1024 for c,w in zip(rgb,g)]
   gain=light(i,j)
   for k in range(3):
    a=(m[3*k]*v[0]+m[3*k+1]*v[1]+m[3*k+2]*v[2])/256
    low+=a<0;over[0]+=a>1;over[1]+=a*gain>1
    means[k]+=tone(a*gain)
 print(f,low,over,[round(u/76800,5) for u in means])
PY
```

### 상한 초과 구분

WSL Ubuntu · SHA256 `84ba51ff40196556043e04dcb24df51143329ac9fed489a33f5b1f2dd38729a9`

```bash
python3 -I - <<'PY'
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
from bisect import bisect_right
import array,sys
p=Path.home()/'.local/share/e850-evidence'
raw=(p/'e850-ov-gui-w461butj/burst.raw').read_bytes()
assert sha256(raw).hexdigest()=='e7ff7998eb424a3cad5682ed3ad99318a417ec07b0524195044f91c21e66d02b'
assert sys.byteorder=='little' and len(raw)==3072000
b=(p/'e850-offline-fixed-t6llk698/ov5647-fixed-4700K.candidate').read_bytes()
assert sha256(b).hexdigest()=='09cc3e4026c8fd4965b3e225fe8e9dcf1211ba7867bf5d3e88e2c265ebaffe60'
assert unpack_from('<I',b,28)[0]==0
m=unpack_from('<9h',b,920+180380)
g=unpack_from('<3H',b,920+145030)
l=unpack_from('<825H',b,920+191052)
x=unpack_from('<32H',b,920+167116)
y=unpack_from('<32H',b,920+166076)
def light(i,j):
 x=(i+.5)/10;y=(j+.5)/10
 k=int(y)*33+int(x)
 x-=int(x);y-=int(y)
 return ((l[k]*(1-x)+l[k+1]*x)*(1-y)+(l[k+33]*(1-x)+l[k+34]*x)*y)/128

for f in range(4):
 s=raw[f*768000:(f+1)*768000]
 assert not any(s[614400:])
 r=array.array('H',s[:614400])
 assert min(r)<max(r)<=1023
 count=[0]*9
 for j in range(240):
  for i in range(320):
   o=j*1280+2*i
   raw4=[r[o+641],r[o+1],r[o+640],r[o]]
   rgb=(raw4[0],(raw4[1]+raw4[2])/2,raw4[-1])
   u=[max(0,c-16)/1007 for c in rgb]
   w=[s*gain/1024 for s,gain in zip(u,g)]
   gain=light(i,j)
   count[0]+=int(1023 in raw4)
   for k in range(3):
    cc=(m[3*k]*w[0]+m[3*k+1]*w[1]+m[3*k+2]*w[2])/256
    a=cc*gain
    count[1]+=int(rgb[k]>=1023)
    count[2]+=int(w[k]>1)
    count[3]+=int(cc>1)
    count[4]+=int(a>1)
    count[5]+=int(a>1 and 1023 not in raw4)
    count[6]+=int(a>1>=cc)
    count[7]+=int(a>1 and i>=80 and i<240 and j>=60 and j<180)
    count[8]+=int(a>1 and cc<=1 and 1023 not in raw4)
 print(f,count)
PY
```

### 중립 대조군과 첫 결과 일치 확인

WSL Ubuntu · SHA256 `5f5a3350b11022abc8835859634dde718920c2c0d5edde02135f0f4cc253a73a`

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
assert sha(Path(gen.__file__).read_bytes())=='a184a387b4efba3859f547cb8d16677a420add8803c7c615ca1f1bedd242cbcc'
assert sha(Path('tools/desktop/e850_ov5647_color.py').read_bytes())=='2f3fa187802575a065a6af1e6a812c59d957697ebdf469bb3a939721251b640d'
p=Path('docs/archive/20261216-isp-pack_KO.md').read_bytes()
assert sha(p)=='d7064612d7d63136938836f46c3c2436e8c498ba56602f4e23f15a9348e7c51a'
s=p.decode().split("python3 -I - live <<'PY'\n",1)[1]
s=s[:s.index('maps=[[0]')]+s[s.index("code=r'''"):s.index('with tempfile.TemporaryDirectory()')]
s=s.replace('e850-ispcals-QTUwxQWm','e850-frame-ctrl-FAWo1iTb')
scope={}
exec(compile(s,'archived-packer','exec'),scope)
pack,code=scope['pack'],scope['code']
import os
for tool in ('cc','qemu-aarch64-static','aarch64-linux-gnu-gcc'):
 assert shutil.which(tool)
base=gen.compose(data,mc,src,4700)
assert sha(base)=='d63e2df16e19918046e9882e0f9ac4419a1de14282e781cb4dc157b610ed9994'
assert sha(gen.compose_fixed_light(data,mc,src))=='09cc3e4026c8fd4965b3e225fe8e9dcf1211ba7867bf5d3e88e2c265ebaffe60'
try:gen.compose_fixed_light(data,mc,src,neutral_control='no')
except ValueError:pass
else:raise ValueError('ambiguous control')
blob=gen.compose_fixed_light(data,mc,src,neutral_control=True)
print('candidate',len(blob),sha(blob))
rpi=next(a['rpi.alsc'] for a in json.loads(src.read_bytes())['algorithms'] if 'rpi.alsc' in a)
lut=rpi['luminance_lut']
assert rpi['luminance_strength']==0.5
def verify2(b):
 assert len(b)==len(base)
 tmp=bytearray(b)
 for p in (920,328360):
  assert b[p+180220:p+180223]==bytes(3)
  assert struct.unpack_from('<HHBx3H',b,p+145024)==(1024,1024,1,1024,1024,1024)
  grid=struct.unpack_from('<825H',b,p+191052)
  assert min(grid)==128 and max(grid)==128
  assert b[p+191052:p+230652]==struct.pack('<825H',*grid)*24
  for y in range(12):
   for x in range(16):
    expected=128
    assert abs(grid[33*(2*y+1)+2*x+1]-expected)<=0.5
  assert grid[0]==grid[34] and grid[-1]==grid[-35]
  for a,z in ((145024,145029),(145030,145036),(180220,180223),(191052,230652)):
   tmp[p+a:p+z]=base[p+a:p+z]
 assert tmp==base
verify2(blob)
print('gain limits',min(struct.unpack_from('<825H',blob,191972)),max(struct.unpack_from('<825H',blob,191972)))
print('delta',sum(a!=b for a,b in zip(blob,base)))
for pos in (0,920+105476,920+145028,920+145029,920+180220,920+188720,920+191052,328360+230651,328360+230660,655800,len(blob)-1):
 m=bytearray(blob);m[pos]^=1
 try:verify2(bytes(m))
 except AssertionError:continue
 raise ValueError(pos)
print('11 faults rejected')
with tempfile.TemporaryDirectory() as tmp:
 for cc,flags,cmd in [('cc',['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie'],[]),('aarch64-linux-gnu-gcc',['-static'],['qemu-aarch64-static'])]:
  exe=tmp+'/parse'
  subprocess.run([cc,'-x','c',*flags,'-o',exe,'-'],input=code.encode(),check=True)
  subprocess.run(cmd+[exe],input=blob,check=True)
  print(cc,'V3_LAYOUT_OK')
os.umask(0o077)
out=Path(tempfile.mkdtemp(prefix='e850-offline-neutral-',dir=Path.home()/'.local/share/e850-evidence'))/'ov5647-neutral-4700K.candidate'
with out.open('xb') as f:f.write(blob)
assert out.read_bytes()==blob and out.stat().st_mode&0o777==0o600
print(out.parent.name)
PY
```

### 중립 대조군 비교

WSL Ubuntu · SHA256 `2ffde16b557bc277becee8785495f2744cc8b57ef0b862307d602aa5f03b9b85`

```bash
python3 -I - <<'PY'
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
from bisect import bisect_right
import array,sys
p=Path.home()/'.local/share/e850-evidence'
raw=(p/'e850-ov-gui-w461butj/burst.raw').read_bytes()
assert sha256(raw).hexdigest()=='e7ff7998eb424a3cad5682ed3ad99318a417ec07b0524195044f91c21e66d02b'
assert sys.byteorder=='little' and len(raw)==3072000
b=(p/'e850-offline-neutral-deh667q8/ov5647-neutral-4700K.candidate').read_bytes()
assert sha256(b).hexdigest()=='d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c'
assert unpack_from('<I',b,28)[0]==0
m=unpack_from('<9h',b,920+180380)
g=unpack_from('<3H',b,920+145030)
l=unpack_from('<825H',b,920+191052)
x=unpack_from('<32H',b,920+167116)
y=unpack_from('<32H',b,920+166076)
def light(i,j):
 x=(i+.5)/10;y=(j+.5)/10
 k=int(y)*33+int(x)
 x-=int(x);y-=int(y)
 return ((l[k]*(1-x)+l[k+1]*x)*(1-y)+(l[k+33]*(1-x)+l[k+34]*x)*y)/128

for f in range(4):
 s=raw[f*768000:(f+1)*768000]
 assert not any(s[614400:])
 r=array.array('H',s[:614400])
 assert min(r)<max(r)<=1023
 count=[0]*9
 for j in range(240):
  for i in range(320):
   o=j*1280+2*i
   raw4=[r[o+641],r[o+1],r[o+640],r[o]]
   rgb=(raw4[0],(raw4[1]+raw4[2])/2,raw4[-1])
   u=[max(0,c-16)/1007 for c in rgb]
   w=[s*gain/1024 for s,gain in zip(u,g)]
   gain=light(i,j)
   count[0]+=int(1023 in raw4)
   for k in range(3):
    cc=(m[3*k]*w[0]+m[3*k+1]*w[1]+m[3*k+2]*w[2])/256
    a=cc*gain
    count[1]+=int(rgb[k]>=1023)
    count[2]+=int(w[k]>1)
    count[3]+=int(cc>1)
    count[4]+=int(a>1)
    count[5]+=int(a>1 and 1023 not in raw4)
    count[6]+=int(a>1>=cc)
    count[7]+=int(a>1 and i>=80 and i<240 and j>=60 and j<180)
    count[8]+=int(a>1 and cc<=1 and 1023 not in raw4)
 print(f,count)
PY
```

### 고정 광원 당시 소스 재구성 및 해시 대조 (276127ffc473dac719b036262b7a814c059d550035d144491214109bb6216620)

WSL Ubuntu · SHA256 `bc7b72f1665caac92099438d6e775d35e444f9e1cccc250fe7c4d0f3e2ab966c`

```bash
sed -e 's/source, \*, neutral_control=False/source/' -e '/    # Isolate PreCCM/,/^    else:$/d' -e 's/^        gains = pack/    gains = pack/' -e 's/^        plane = _reference_grid/    plane = _reference_grid/' tools/desktop/e850_ov5647_setfile.py | sha256sum
```

# OV5647 보정값과 삼성 setfile을 결합할 수 있는 범위

2026-12-17 09:55 KST, 6b27dd3 기준. WSL Ubuntu에서 공식 입력을 읽고 비교했다. 보드에 쓰거나 DDK를 실행하지 않았다. 기존 소프트웨어 카메라와 보호 설정은 그대로다.

## 직접 대입할 위치가 있는가

[이전 변환](20261217-isp-defaults_KO.md)에서 센서 간 워드 치환으로 원본을 복원하지 못했다. 이번에는 삼성 센서 자신의 알려진 값으로 필드 위치를 식별할 수 있는지 시험했다.

- [공식 erd850](20261215-isp-source_KO.md) b15a82a9의 4H5YC와 5E9를 썼다. GM1SP는 5E9와 바이너리와 정적 행렬이 같아 제외했다. N23 11e9c19a의 hal3/exynos3830/SensorInfos/ExynosCameraSensorInfo.cpp에서 각 Base 생성자로 연결되고 core/src/common_v2/SensorInfos/ExynosCameraSensorInfoBase.cpp에서 4H5_YC 및 5E9의 COLOR_MATRIX1·2와 FORWARD_MATRIX1·2를 지정한다. [원본 취득과 이전 연속 배열 비교](20261217-ov5647-color_KO.md)를 참고한다.
- 네 행렬에 전치 유무, 행·열 순열 각 6개, 표현 12개, 행 간격 3·4·6·8·12·16원소, 초기 블록 2개를 조합했다. 센서별 41,472개 조합에 일치 0건이다. 연속 배열도 포함한 조합 수이며 통계적으로 독립인 표본 수는 아니다. 시작 위치가 다른 합성 표 4건을 검출하고 각각 절단본과 마지막 값 변조본을 거부했다. HAL 정적 행렬과 ISP 내부 계수의 의미가 같다는 전제가 성립하지 않을 수 있다.
- CIS setA/B에서 0x034C~F의 출력 폭과 높이, 0x0340~3의 프레임 줄 수와 줄 길이를 추출했다. 4H5YC 각 4모드, 5E9 각 11모드에서 종류별 중복 제거 후 A/B 각각 7·8쌍 및 11·11쌍을 얻었다. 양 순서, 양 엔디언, 16·32비트 정수와 float32의 인접한 쌍으로 찾으면 두 센서 모두 0건이다. 비연속·다른 단위나 런타임 전달 가능성은 남는다. 5E9에도 VGA 모드가 있지만 최대 해상도나 출력 크기만으로 교체 위치를 정할 수 없다.

## 렌즈와 검은색 기준값

- Raspberry Pi libcamera 670581c2의 ov5647.json은 rpi.alsc에 조도 표 192개, Cr·Cb 각각 3000·5000·6500 K에서 192개씩을 제공한다. rpi.black_level의 1024는 원본의 수치다. 이 보드에서 측정하거나 삼성 입력 단위로 환산하지 않았다.
- PABLO v8_20_0의 일반 요청에서는 shading.mode·strength, stats.lensShadingMapMode, blacklevel.lock만 확인했다. 4×17×13은 stats_dm의 결과 배열이다. 여기에 입력 표를 써도 요청이 되지 않는다. [N23 변환기](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/blob/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23/core/src/common_v2/ExynosCameraMetadataConverter.cpp#L4237-4244)는 결과에 1.0 네 개를 고정 전달한다. 이 HAL 응답으로 렌즈 보정 적용을 판정하지 않는다. Debian 직접 요청의 실물 응답은 미확인이다.
- [조합 시험](20261216-isp-resume_KO.md)의 V3 외부 구조 및 MCSC, [OV5647 색 제어](20261217-ov5647-color_KO.md)와 밝기 곡선은 용도에 맞게 분리한다. 3AA·ISP 초기 보정에는 [호환 원본 또는 생성 규격과 렌즈 보정 절차](20261216-isp-tuning_KO.md)가 필요하다. 이번 결과는 다른 인코딩이나 맞춤 제작 가능성을 배제하지 않는다.

## 입력 해시와 실행 이력

개발 사본의 상대 경로는 drivers/media/platform/exynos/camera 아래 sensor/module_framework/cis 및 vendor/mcd/v8_20_0이다. 아래 명령의 /tmp는 당시 사본 경로다. 원본 재취득 시 경로와 해시를 확인한다.

| 파일 | SHA256 |
|---|---|
| is-cis-4h5yc-setA.h | f3c6139ff0b7baba0b270377fddc9ed48726aa9efb18848ebb891535486ed2ba |
| is-cis-4h5yc-setB.h | 1f38e06ed28b292c59954263b076b7664db7c7417cab00898031260a5f52e811 |
| is-cis-5e9-setA.h | 8c77a2e4d06ff235de12bc8c85471119c2e844b314f4e59f23d8ef3371e454b9 |
| is-cis-5e9-setB.h | 64245cc40f42c3323d882eaa166a7281d5bc9a7f34b5eb92b766535fdb4574d8 |
| is-metadata-vendor.h | 41c346f80c38856029268b51cd2b061d4606070746d89bdf2b585df7767dc869 |
| ExynosCameraSizeTable4H5.h | 2a138f3684db73f0872c22fa7ab7b8498fed9f7afcd554b98ca9d8788209a3c6 |
| ExynosCameraSizeTable5E9.h | 880b791f7d8bd9204bd72ea9d7ad67f51a7f0d2e68fbae39a82d9a072065321c |
| ExynosCameraMetadataConverter.cpp | dfa825a1046c7b7d13abfcea733cf99f462227428f2332f90beb521babd65968 |
| ov5647.json | 9a0026dd6159e3c3752c54f6b0613a12beab4a42b9eee16fb22f66edabd61817 |

### 색 행렬과 CIS 수치 검색

WSL Ubuntu · SHA256 `fcd1095649e7821230dc3feaa443702e57256215ba61add90a33a15310e574c0`

```bash
python3 -I - <<'PY'
import hashlib,itertools,struct,subprocess,re
from pathlib import Path
base=Path('/tmp/e850-color-bVjudNUM')
root='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
ref='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/setfile_'
rootcam=Path('/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938/drivers/media/platform/exynos/camera')
def locate(blob,rows,unit):
 pos=blob.find(rows[0])
 while pos>=0:
  for step in (3,4,6,8,12,16):
   if all(blob.startswith(row,pos+i*step*unit) for i,row in enumerate(rows)):
    yield pos,step
  pos=blob.find(rows[0],pos+1)
rows=[bytes(range(i,i+6)) for i in (1,10,20)]
for alignment in range(4):
 case=bytes(alignment)+b'xx'.join(rows)
 assert list(locate(case,rows,2))==[(alignment,4)]
 assert not list(locate(case[:-1],rows,2))
 assert not list(locate(case[:-1]+b'?',rows,2))
def positions(data,key):
 out=set()
 i=data.find(key)
 while i>=0:
  out.add(i)
  i=data.find(key,i+1)
 return out
assert positions(b'aaaa',b'aa')=={0,1,2}
matrices={}; geo={}
for model,table in [('4h5yc','4H5'),('5e9','5E9')]:
 src=(base/('ExynosCameraSizeTable'+table+'.h')).read_text()
 tables=re.findall(r'camera_metadata_rational\s+((?:COLOR|FORWARD)_MATRIX[12]_\w+)\[\]\s*=\s*\{(.*?)\};',src,re.S)
 assert len(tables)==4,(model,len(tables))
 vals=[]
 for name,data in tables:
  m=[(int(x),int(y)) for x,y in re.findall(r'\{\s*(-?\d+)\s*,\s*(\d+)\s*\}',data)]
  assert len(m)==9,(name,len(m))
  vals.append(m)
 matrices[model]=vals
 b=subprocess.check_output(['git','-C',root,'show',ref+model+'.bin'])
 assert hashlib.sha256(b).hexdigest() == ('9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')[int(model=='5e9')]
 blocks=[b[920+o:920+o+n] for o,n in struct.iter_unpack('<II',b[880:896])]
 assert all(len(block)==327440 for block in blocks)
 hits=set(); tried=0
 for k,mat in enumerate(vals):
  for tr,order in itertools.product((False,True),itertools.permutations(range(3))):
   pairs=[mat[(3*j+i if tr else 3*i+j)] for i in range(3) for j in order]
   enc=[struct.pack('<18i',*itertools.chain.from_iterable(pairs)),struct.pack('<9f',*(x/y for x,y in pairs))]
   enc += [struct.pack('<9'+fmt,*(round(x*(1<<shift)/y) for x,y in pairs)) for shift in range(8,13) for fmt in ('h','i')]
   for e in enc:
    w=len(e)//9
    group=[e[i:i+3*w] for i in range(0,len(e),3*w)]
    for n,block in enumerate(blocks):
     for roworder in itertools.permutations(group):
      for pos,step in locate(block,roworder,w):
       hits.add((k,n,pos,step))
      tried+=6
 print(model,'layouts including dense',tried,'matrix hits',len(hits))
 geo[model]=set()
 for variant in 'AB':
  h=(rootcam/f'sensor/module_framework/cis/is-cis-{model}-set{variant}.h').read_bytes()
  print(variant,hashlib.sha256(h).hexdigest())
  modes=re.findall(r'const u32 sensor_\w+?_(\d+)x(\d+)_\w+\[\]\s*=\s*\{(.*?)\};',h.decode(),re.S)
  assert modes
  pairs=set()
  for width,height,body in modes:
   regs={int(k,16):int(v,16) for k,v in re.findall(r'(0x[0-9a-fA-F]+),\s*(0x[0-9a-fA-F]+),\s*0x0*1\b',re.sub(r'//.*','',body))}
   if not all(reg in regs for reg in (832,833,834,835,844,845,846,847)):continue
   f,l,x,y=[regs[i]*256+regs[i+1] for i in (832,834,844,846)]
   pairs.update([('size',x,y),('timing',l,f)])
  assert pairs
  for kind,x,y in pairs:
   for fmt,rev in itertools.product(('<HH','>HH','<II','>II','<ff','>ff'),(False,True)):
    key=struct.pack(fmt,*((y,x) if rev else (x,y)))
    for n,block in enumerate(blocks):
     for pos in positions(block,key):
      geo[model].add((kind,fmt,rev,n,pos,x,y))
  print('modes',len(modes),'unique pairs',len(pairs))
 print('geometry hits',len(geo[model]))
shared=[(a,b) for a in geo['4h5yc'] for b in geo['5e9'] if a[:5]==b[:5] and a[5:]!=b[5:]]
print('paired geometry',len(shared))
PY
```

### 렌즈 표와 일반 제어 필드 비교

WSL Ubuntu · SHA256 `6f2b367d9f1105432b0cb111f3b6a3929fe92de28e10909942f92264f5699d93`

```bash
python3 -I - <<'PY'
from pathlib import Path
import json,re,hashlib
p=Path('/tmp/e850-color-bVjudNUM')
h=Path('/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938/drivers/media/platform/exynos/camera/vendor/mcd/v8_20_0/is-metadata-vendor.h')
for file in (p/'ExynosCameraSizeTable4H5.h',p/'ExynosCameraSizeTable5E9.h',p/'ov5647.json',p/'ExynosCameraMetadataConverter.cpp',h):
 print(file.name,hashlib.sha256(file.read_bytes()).hexdigest())
d={k:v for entry in json.loads((p/'ov5647.json').read_bytes())['algorithms'] for k,v in entry.items()}
s=d['rpi.alsc']
print('reference',d['rpi.black_level'],len(s['luminance_lut']))
for key in ['calibrations_Cb','calibrations_Cr']:
 print(key,[(tab['ct'],len(tab['table'])) for tab in s[key]])
for name in ['shading_ctl','blacklevel_ctl','stats_ctl','stats_dm']:
 body=h.read_text().split('struct camera2_'+name+' {')[1].split('};')[0]
 print(name,[line.strip().split(';')[0] for line in body.splitlines() if line.strip() and ('stats' not in name or 'lensShading' in line)])
cpp=(p/'ExynosCameraMetadataConverter.cpp').read_text()
for line in cpp.splitlines():
 if re.search(r'dst->ctl\.(blacklevel|shading|stats\.lensShading)|const float lensShadingMap|settings->update\(ANDROID_STATISTICS_LENS_SHADING_MAP,',line) and '=' in line and '!=' not in line:
  print(line.strip().split(' = ')[0])
assert 'const float lensShadingMap[] = {1.0, 1.0, 1.0, 1.0};' in cpp
assert 'settings->update(ANDROID_STATISTICS_LENS_SHADING_MAP, lensShadingMap, 4);' in cpp
PY
```

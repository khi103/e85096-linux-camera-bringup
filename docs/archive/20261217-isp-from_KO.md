
# OV5647용 초기 보정 경로 검토

[직전 DMA 시험](20261217-isp-dma_KO.md) 뒤의 WSL 오프라인 분석이다. [공식 원본, 취득 위치와 섹션 판별](20261217-isp-fixed_KO.md)의 해시 검사를 재사용한다. erd850 b15a82a9…의 is_lib.bin 86a640aa…에 한정하며 주소는 파일 오프셋이다. 원본이나 조합 파일은 배포하지 않는다.

## 검토한 입력과 반환값

- 벤더 트리 3b6b9ca5…의 s5e3830-erd3830-camera.dtsi badc323c…에서 전면 4H5YC(id 1, position 1)는 별도 EEPROM 노드가 없다. 다른 위치의 5E9와 GM1SP에는 있다. OV5647 보드 설정에도 EEPROM 노드가 없고 기본 vendor의 is_vender_cal_load는 EEPROM과 use_otp_cal이 없을 때 읽기를 하지 않는다. 센서에 OTP 자체가 없다는 물리적 증명은 아니다.
- DICO_LoadCalData(fd1a4) → 116670 → SIRCSDK_LoadCalibrationData(103160) → SetCalDataBase(38cc98) → 3번 객체의 가상 함수표 3f1470 +584 → 14697c. 146a1c의 CheckFromHeader가 먼저 실행된다. 551594에서 84바이트 간격 59개 유효 레코드의 첫 비교 문자열이 모두 비어 있지 않았다. 전체가 0인 가상 입력은 일치하지 않는다. 실물의 할당 버퍼 초기값은 별도 확인한다.
- 146a24 → IsM2MCalExist(143170). 31e6d8이 반환하는 런타임 aaIF의 +348, +349, +350 중 하나라도 설정되면 보정 데이터 경로를 유지한다. 모두 0이면 143210의 FROM 없음 진단과 143240 → SetGrasLutWithBaseValue(142eb4) 경로가 있다. 이 경우 146de4에서 1을 반환하며 fd208의 0x4000 비교와 fd210의 csneg를 거치면 외부 결과는 0이다. 진단은 보존한다. 실물 EEPROM, OTP, 헤더, CRC 또는 다른 단계의 실패를 성공으로 바꾸지 않는다.
- DICO_GetCalData(fd280) → 116724 → 103204 → 같은 표 +592 → 147090. CAL_TYPE_LSC_UVSP(2)일 때 14712c에서 3162f8을 통해 객체 +392가 가리키는 데이터의 +116/+118(s16), +120/+124(u32)를 읽는다. is-hw-uvsp-cac.c가 읽는 중심 좌표와 두 계수다. 직렬화된 필드와 런타임 객체의 대응은 추가로 추적한다.
- 코드의 문자열 주소 후보는 실제 명령, 분기와 참조 레지스터로 대조한다. 해시가 다른 빌드에서 오프셋을 재사용하지 않는다. 전체 로그·제한 자료는 공개하지 않는다. 아래 cal2~cal14는 각각 첫 역어셈블 명령(cal1)을 기준으로 한 독립 차분이며 순차 적용하지 않는다.

### 보정 함수 문자열 사용처

WSL Ubuntu · SHA256 `76fac0a8bb2fe05627f1cd049d3f1542d0e8fee9fafcbe631b3c4f490c4c96a0`

```bash
set -eu
cd ../linux510-vendor
for f in arch/arm64/boot/dts/exynos/board/erd/camera/{s5e3830-erd3830-camera,module_5e9,module_4h5yc}.dtsi; do sha256sum "$f";grep -Ein '(use[_,.-]?otp|eeprom|rom_id|[Cc]al.data|setfile_name|5e9|4h5yc|sensor_id|position|actuator)' "$f" |head -17; done
cd - >/dev/null
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib
s=P('docs/archive/20261217-isp-fixed_KO.md').read_text().split('WSL Ubuntu · SHA256 '+chr(96)+'9c870c1918270312067a8ae83decb6fd3d1be17d84fdcc76ccafdc87236ef60b'+chr(96))[1]
sh=s.split(chr(96)*3+'bash\n',1)[1].split(chr(96)*3+'\n',1)[0]
assert hashlib.sha256(sh.encode()).hexdigest()=='9c870c1918270312067a8ae83decb6fd3d1be17d84fdcc76ccafdc87236ef60b'
exec(sh.split("<<'PY'\n",1)[1].split('for key,pc,n in')[0])
for i,v in refs():
 if not 0x3a0000<=v<0x420000:continue
 k=cstr(v)
 if re.search(r'load.cal|loadcal|get.cal|no cal|calData|cal.data (is|err|valid|fail)|using default|invalid.cal|not.support.*cal|calibration data|cal.*(crc|checksum)',k,re.I) and not k.startswith('"'):
  print('%x %x %s'%(i,v,k[:90].strip()))
PY
```

### 함수 분기 확인 기준 명령

WSL Ubuntu · SHA256 `b2870f84ec199a487c353bbf88d68701bf7ebbe6e37d31cad61cb1b520e5f855`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib
s=P('docs/archive/20261217-isp-fixed_KO.md').read_text().split('WSL Ubuntu · SHA256 '+chr(96)+'9c870c1918270312067a8ae83decb6fd3d1be17d84fdcc76ccafdc87236ef60b'+chr(96))[1]
sh=s.split(chr(96)*3+'bash\n',1)[1].split(chr(96)*3+'\n',1)[0]
assert hashlib.sha256(sh.encode()).hexdigest()=='9c870c1918270312067a8ae83decb6fd3d1be17d84fdcc76ccafdc87236ef60b'
exec(sh.split("<<'PY'\n",1)[1].split('for key,pc,n in')[0])
import tempfile,os
os.umask(0o077)
def show(*ranges,pattern=None):
 with tempfile.TemporaryDirectory() as d:
  l=P(d)/'ddk';l.write_bytes(lib)
  for a,e in ranges:
   r=dict(refs(max(0,a-256),e))
   q=subprocess.check_output(['aarch64-linux-gnu-objdump','-b','binary','-m','aarch64','-D','--start-address='+hex(a),'--stop-address='+hex(e),l],text=True)
   for row in q.splitlines():
    z=row.split('\t')
    if len(z)<3:continue
    i=int(z[0].strip(': '),16)
    s=' '.join(z[2:]).replace('0x','').split('//')[0].strip()
    if i in r and 0x3a0000<=r[i]<0x41ffff:s+='  '+cstr(r[i]).strip()[:63]
    if not pattern or re.search(pattern,s):print('%x'%i,s)
show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
for i,v in refs(0x390000,0x3a0000):
 if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
PY
```

cal2 · SHA256 `bde0ddcd1486af2de49cd7978f2671bb03a666504bf53c5255772f970e735c9c`

```diff
--- current
+++ cal2
@@ -22,5 +22,7 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x38cc98,0x38ce88),pattern='^b|^ret|ldrb|ldrh|^cb|^cmp|^tb|  [^ ]+')
+for i,v in refs(0x386000,0x3a0000):
+ if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|calibrationdata|default|sensor.?id|unknown sensor|no cal|not supported|cal.*skip',cstr(v),re.I):
+  print('%x'%i,cstr(v)[:75].strip())
+print(hex(base),len(lib))
 PY
```

cal3 · SHA256 `57f3bb15732cefef369504b36b848ab5b53aedb9bf24584184a016e89b5a1717`

```diff
--- current
+++ cal3
@@ -22,5 +22,11 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+for i,v in refs():
+ if 0x3a0000<=v<0x41ffff and re.search('load.?calib|load.?cal|caldata\\b|cal.*project|proj.*cal.*(support|invalid)|cal.*(proj|sensor).*(invalid|err)|not supported.*cal|invalid.*cal|cal.*not.use',cstr(v),re.I) and not cstr(v).startswith('"'):
+  print('%x'%i,cstr(v)[:74].strip())
+def ptr(i):return struct.unpack_from('<Q',lib,i)[0]-base
+j=0
+for i in range(0x410000,len(lib)-8,8):
+ if 0x20000<ptr(i)<0x3a0000 and not ptr(i)&3:j+=1;continue
+ if j>=74:print('T',hex(i-8*j),j,hex(ptr(i-8*j+584)))
+ j=0
 PY
```

cal4 · SHA256 `45485f6f99227139f8f22e24e773cc8772103db2dd9a38fa1b4ed963083e053f`

```diff
--- current
+++ cal4
@@ -22,5 +22,9 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x17e460,0x17e548),(0x38b744,0x38b830),(0x38ba20,0x38bacc))
+print('callers',[(hex(i),hex(v)) for i,v in calls(0x20000,0x3a0000) if 0x38b6c0<=v<=0x38b810])
+def ptr(i):return struct.unpack_from('<Q',lib,i)[0]-base
+c=collections.Counter()
+for i in range(0x400000,len(lib)-8,8):
+ if 0<=ptr(i)<0x3a0000:c[hex(ptr(i)//0x10000)]+=1
+print('ptr',sum(c.values()),c.most_common(6))
 PY
```

cal5 · SHA256 `3d116bcac8fdef5a340b95f37de439961f3f9e82faa8f8e8868a7ba654a389e9`

```diff
--- current
+++ cal5
@@ -22,5 +22,4 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x38b5f0,0x38b690),(0x38b798,0x38b8c0),(0x38c7e0,0x38c884))
+print([(hex(i),hex(t)) for i,t in calls(0x20000,0x3a0000) if 0x38b548<t<=0x38b694 or t==0x38b798][:18])
 PY
```

cal6 · SHA256 `7aed0fb74681f7196109d982f06d446cbec06595a429717faa1b11254c329e72`

```diff
--- current
+++ cal6
@@ -22,5 +22,3 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x1469e8,0x146c78),(0x38b690,0x38b794),pattern=r'(^b|^cb|^tb|^ret|^cmp|^ldrb|^ldrh|^ldr w|  [a-zA-Z:\[]|^mov w1,|^mov w0,|^strb|^add x2[3-8])')
 PY
```

cal7 · SHA256 `b291d2898256ccafc7d1187ceb1baf295f6e9883d4de3b31e08edce79ff0435d`

```diff
--- current
+++ cal7
@@ -22,5 +22,3 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x38b504,0x38b5e8),(0x38b69c,0x38b760),(0x38c8ec,0x38c918),(0x146de4,0x146e2c))
 PY
```

cal8 · SHA256 `40fac3c00e341a21431d172506d9c0a93760395ee4e5340aaae6a9157c757d51`

```diff
--- current
+++ cal8
@@ -22,5 +22,4 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x38b688,0x38b6a0),(0x143170,0x143210),(0x146c70,0x147090),pattern=r'^(?:cb|tb|b\.|b |ret|cmp|ldrb |mov w0|mov w25|ldr w1,)|  [^ ]+')
+print(hex(len(lib)),lib[0x551594:0x551594+80].hex(' '))
 PY
```

cal9 · SHA256 `e93622da2faa030ff9a3d0d755bb951f687ec66d44b029eefe3972b98a0e4686`

```diff
--- current
+++ cal9
@@ -22,5 +22,9 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x1431dc,0x14328c),(0x1469d0,0x146a34),(0x147060,0x147090))
+for i in range(240):
+ z=0x551594+84*i;k=struct.unpack_from('<I',lib,z)[0]
+ if k==0x89:
+  print('sentinel',i,hex(z));break
+ if not lib[z+12] or not lib[z+32] and not lib[z+64] and k>=119:print(i,k,cstr(z+12)[:19])
+print('find',[(hex(i),hex(t)) for i,t in calls(0x20000,0x3a0000) if 0x1468a0<t<0x146a48 or t==0x143170][:20])
 PY
```

cal10 · SHA256 `323fdad09cd5e306c3d1c4752b05e119c84f7c28a6f1f66f0a8739762f0f04aa`

```diff
--- current
+++ cal10
@@ -22,5 +22,9 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+print(cstr(0x3a94f6))
+show((0x142eb4,0x143170),(0x146958,0x1469d0),(0x1031ec,0x103214),pattern=r'^(?:cb|tb|b\.|bl |b |ret|cmp|str w|mov w0|mov w1|stp x29|sub sp)|  [^ ]+')
+def ptrs(a,b):
+ for i in range(0x3a0000,len(lib)-8,8):
+  x=struct.unpack_from('<Q',lib,i)[0]-base
+  if a<=x<b:print('ptr %x -> %x'%(i,x))
+ptrs(0x146920,0x146a28)
 PY
```

cal11 · SHA256 `16883627baf63313f8cabc3ac61d339dc2ee149ff5cbe35026b3f9cc5ed1612c`

```diff
--- current
+++ cal11
@@ -22,5 +22,8 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+tab=0x3f16b8-584
+print('base',hex(tab))
+for a in range(-3,6):print(a,hex(struct.unpack_from('<Q',lib,tab+a*8)[0]-base))
+print('refs',[(hex(i),hex(t)) for i,t in refs() if abs(t-tab)<32][:17])
+print('pointers',[(hex(i),hex(t)) for i in range(0x3a0000,len(lib)-8,8) if abs((t:=struct.unpack_from('<Q',lib,i)[0]-base)-tab)<32][:11])
+show((0x142eb4,0x142f88),(0x31e6d8,0x31e724),(0x14697c,0x1469ac))
 PY
```

cal12 · SHA256 `725e7df0fffea9aec5cdeee6b308d20d033d7c8b83b61ee63d7c78b0b681a4f3`

```diff
--- current
+++ cal12
@@ -22,5 +22,4 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0xfd278,0xfd2a8),(0x116724,0x1167ec),(0x144a8c,0x144b10),(0x103204,0x103304),pattern=r'^bl|^ldr x|^ldr w|^cmp|^cs|  [^ ]|^mov w0|^mov w1|^mov w2|^str x|^add x\d+, x\d+, #470|^ret|^cb')
+print([(hex(i),hex(v)) for i,v in refs() if 0x3a0000<=v<0x41ffff and 'GetCalibration' in cstr(v)][:10])
 PY
```

cal13 · SHA256 `6e1f27f68f5c7b763d7ecee6e0edd846aab9d678a4a2d61944182227e0a5d8c5`

```diff
--- current
+++ cal13
@@ -22,5 +22,8 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+print('get',hex(struct.unpack_from('<Q',lib,0x3f1470+592)[0]-base))
+show((0x147090,0x147188),(0x103238,0x103296),(0x146a08,0x146a2c))
+for i in range(59):
+ rec=lib[0x551594+84*i:0x551594+84*(i+1)];a,u,v=struct.unpack_from('<III',rec)
+ assert rec[12] and u<0x10000,(i,a,u)
+print('all 59 require a nonempty header')
 PY
```

cal14 · SHA256 `52bbc1e15bbbe7fde83ebd1027848bf0d60387c08d8824b20ed558669d965a64`

```diff
--- current
+++ cal14
@@ -22,5 +22,8 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x3162f8,0x316320),(0x3134d0,0x313510),(0x142f84,0x14303c))
+for k in names:
+ if not re.search(r'gras|ash|lsc|lens|rad|aai|platform',k,re.I):continue
+ print(k,match[k],[(struct.unpack_from('<hhii',b,116)) for b in sections[k]])
+for i,v in hits.items():
+ if re.search(r'centerX|centerY|biquad|LscCenter|Lsc_Center|shadingCenter',v,re.I):print(hex(i),v)
 PY
```

### 12:56 KST 결과

삼성 DDK에서 외부 보정 데이터가 없을 때 기본 렌즈 표를 선택하는 분기를 확인했다. 다음은 실제 런타임 표와 OV5647 식별 경로 대조다. 하드웨어 촬영 전이다. 4개 원본은 AF/AWB/AS=1/1/1, 기존 고정광·중립 후보는 0/0/0이다. 실제 보드에서 이 값이 사용되는지와 CRC·초기 보정 결과는 미확인이다. 표준 RAW 구동과 복구 파일은 그대로다.

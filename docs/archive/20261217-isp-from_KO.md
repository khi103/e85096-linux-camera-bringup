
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

## 커널과 두 라이브러리의 센서 등록

1. [전면 센서 선택 패치](../../tools/boot-stabilization/isp-front-profile.patch)와 is-device-ischain.c의 is_ischain_init_wrap에서 위치 1 → front_sensor_id → module->sensor_id를 대조한다. is_itf_open_wrap → is_hardware_open → 3AA init → is_lib_isp_object_create에서 object 정보 비트 16~27에 219를 전달한다. 0xfab38의 12비트 추출과 대조했다. 1은 이 보드의 위치이며 센서 ID는 219다.
2. is_ischain_init_wrap에서 센서 등록 플래그가 없으면 is_sensor_register_itf가 DDK → RTA 순으로 함수를 호출한다. 후보 fimc-is.ko 2dcee40e…와 디버그 포함 9ce00b20…의 Build ID d344420b582027ed9ebd1c82b486aaa05aef2f5b가 일치한다. 단일 .o는 LLVM IR이어서 구조체 오프셋을 ELF로 조회할 수 없었다. 최종 링크의 DWARF4로 확인했다. is_sensor_interface 안의 cis_itf_ops +8, 그 안의 get_module_id +392다. 소스의 module 미지정 오류는 0을 반환해도 ID를 채우지 않는다. 실제 등록과 센서 ID 일치가 필요하다.
3. KASAN_HW_TAGS, VA_BITS=39, USE_ONE_BINARY, USE_RTA_BINARY. 호출 주소는 조립된 모듈 기준 DDK 파일 시작 +0xe0040, 별도 RTA 시작 +0x40, 두 등록 진입점 간 거리는 0x540000이다. DDK 0x1039cc, [RTA 78777730…](20261215-isp-source_KO.md) 0x99c가 같은 슬롯의 콜백으로 빈 자리 또는 이미 등록된 ID를 찾는다. DDK WRAP_GetSensorDriver(0x108ce0)는 네 자리에서 ID를 다시 비교한다. 이 등록 함수들의 고정 기종 허용 목록은 관찰되지 않았다. 다른 과정의 기종별 분기나 센서 명령 호환성은 별개다.
4. is-resourcemgr.c는 위치별 0x10400 바이트를 할당한다. 이 빌드는 ION 미사용, Samsung system heap이다. 신규 페이지는 __GFP_ZERO, 풀 반환 시에는 system_heap_zero_buffer, 메모리 압력 시에는 풀에 반환하지 않는다. 할당 직후의 상태와 다른 부팅·모듈 사용 뒤 상태를 구분한다. 인식 프로젝트가 없을 때 0x38b7d4의 Undefined project 진단이 가능하다. 로그를 지우거나 CRC 성공으로 해석하지 않는다.
5. GRAS 생성자 0x3131a4~0x313200은 41960바이트를 할당하고 객체 +392에 저장한다. 0x2d59ac → 0x2d7040은 AlphaParamBase를 +116에서 시작한다. 실측한 원본 4개와 파생 4개 항목의 (2328,1748,37376,16384)는 DDK 내장 초기 상태 (2312,1734,32768,16384)와 다르다. CONFIG_PABLO_V8_20_0의 is-hw-chain.c에서 두 MCSC의 max_uvsp=0, uvsp=MCSC_CAP_NOT_SUPPORT다. 조회 성공 검사는 유지하며 수치를 OV5647용으로 임의 환산하지 않는다. DDK의 GRAS 처리 여부는 이 MCSC 기능과 별도다.

아래 확인은 기존 [원본 구역 분석](20261217-isp-fixed_KO.md)에 이어 수행한다. cal15 이후의 역어셈블 차분도 위 cal1 각각을 기준으로 한다. 임시 경로는 해당 WSL 실험 인스턴스를 가리킨다.

### 최종 모듈의 DWARF와 커널 설정

실행 원문 SHA256 3803ce15ea283f237dc89aaa719badd126fce165b6f3d6560db7da0943475d16 (아래 [7]행 끝에 공백 한 칸씩). 배포용은 끝 공백만 정리했다.

WSL Ubuntu · SHA256 `2cc70fe952e12769689de4c75523cb0254e6f6c924f0cdfd7b27c080099d7198`

```bash
set -eu
K=/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938
b="$K/build"
c=drivers/media/platform/exynos/camera
rg -n '^CONFIG_(DEBUG_INFO|PABLO_|CAMERA_VENDER|CAMERA_EEPROM)' "$b/.config"|head -15
cd "$K/$c"
pahole -F dwarf -C is_sensor_interface,is_cis_interface_ops fimc-is.ko|grep -E 'cis_itf_ops;|get_module_id\)|get_module_position\)|set_sensor_3a_mode\)|magic;'
rg -n 'pb_cal\[|CAL_SIZE' is-resourcemgr.c|head -14
rg -n 'get_module_id|front_sensor_id' vendor/default/is-vender.c sensor/module_framework/is-interface-sensor.c
rg -n 'SENSOR_NAME_OV5647|SENSOR_NAME_NOTHING' include/exynos_is_dt.h
rg -n 'CAL_DATA|CAL_SIZE|CALDATA' ischain/is-v8_20_0 |head -14
rg -n 'fmgr|force_stop' hardware/is-hw-3aa.c |head -3
```

### 주소 매크로와 빌드 종류

실행 원문 SHA256 1db0e1dffddace6b91c12b1af472db6b73fdc2128b4cc0afafce7ab93f8cf93b (아래 [7, 8]행 끝에 공백 한 칸씩). 배포용은 끝 공백만 정리했다.

WSL Ubuntu · SHA256 `4222784ca2f1eb3f707e9c492a27f92a8f2b1b658912b6e34936330670db90cf`

```bash
set -eu
K=/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938
b="$K/build"
c=drivers/media/platform/exynos/camera
cd "$K/$c"
rg -n 'CONFIG_(KASAN|ARM64_VA_BITS|BPF_JIT|RANDOMIZE_BASE|DMABUF_HEAPS|ION)' "$b/.config"|head -30
rg -n 'LIB_OFFSET|__LIB_START|BPF_OFS|LIB_START|CAMERA.*(BASE|START)' include/is-binary.h
rg -n 'USE_ONE_BINARY|ENABLE_DYNAMIC_HEAP|USE_RTA_BINARY' ischain/is-v8_20_0/is-config.h
aarch64-linux-gnu-nm -n fimc-is.ko |grep -E 'is_load_bin|is_load_lib|is_load_rta|is_sensor_register|is_sensor_regit|is_load_ddk|register_sensor|is_load_library|is_load_.*(binary|lib)'|head -30
aarch64-linux-gnu-objdump -d fimc-is.ko |grep -oE '0xffffff[a-f0-9]{10}( |$)'|sort |uniq -c |sort -nr |head -15
rg 'CAMERA|BPF_JIT_REGION_SIZE|KASAN_SHADOW_END' "$b/source"/arch/arm64/include/asm/memory.h|head -15
```

### 모듈에 반영된 두 진입점과 할당기

WSL Ubuntu · SHA256 `5547a7348cb8c8ef3ead7f74769aa33df5e26d661a38d4c48fbe5808260be797`

```bash
set -eu
K=/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938
b="$K/build"
c=drivers/media/platform/exynos/camera
cd "$K/$c"
aarch64-linux-gnu-objdump -d --disassemble=is_sensor_register_itf fimc-is.ko |grep -E 'mov[kz]?\s+x|blr\s+x|tbnz|blraa'|head -25
for f in is_load_ddk_bin is_load_rta_bin; do aarch64-linux-gnu-objdump -d --disassemble="$f" fimc-is.ko|grep -E 'movk.*lsl #32|0xff[c-f][0-9]|0x[0-9a-f]{4}, lsl #16' |head -16; done
cd "$b/source"
rg -n 'zero|__GFP_ZERO|clear_highpage|memset' drivers/dma-buf/heaps/samsung/*system* drivers/dma-buf/heaps/*system* 2>/dev/null |head -18
find drivers/dma-buf -iname '*system*.c'
```

### 공식 바이너리 명령 필드·구조체 대조와 분기 모형

WSL Ubuntu · SHA256 `1a57350be3b4823e6f23326086a9ebaf2afbb7e46f79c0c4aedb87053feebc4a`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib
s=P('docs/archive/20261217-isp-fixed_KO.md').read_text().split('WSL Ubuntu · SHA256 '+chr(96)+'9c870c1918270312067a8ae83decb6fd3d1be17d84fdcc76ccafdc87236ef60b'+chr(96))[1]
sh=s.split(chr(96)*3+'bash\n',1)[1].split(chr(96)*3+'\n',1)[0]
assert hashlib.sha256(sh.encode()).hexdigest()=='9c870c1918270312067a8ae83decb6fd3d1be17d84fdcc76ccafdc87236ef60b'
exec(sh.split("<<'PY'\n",1)[1].split('for key,pc,n in')[0])
rta=subprocess.check_output(['git','-C','/tmp/e850-reference-3vsi871c/device_samsung_erd850','show','b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/is_rta.bin'])
assert hashlib.sha256(rta).hexdigest()=='7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137'
ddk=lib
from itertools import product
def u32(image,pc):return struct.unpack_from('<I',image,pc)[0]
def target(image,pc):
 op=u32(image,pc)
 assert op>>26==37
 return pc+((op&0x3ffffff)^0x2000000)*4-0x8000000
ko=P('/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938/drivers/media/platform/exynos/camera/fimc-is.ko')
assert hashlib.sha256(ko.read_bytes()).hexdigest()=='9ce00b203b1759db14b1611363e9d44dda32f216ff735a1faf0ad9b1fe51a1b0'
layout=subprocess.check_output(['pahole','-F','dwarf','-C','is_sensor_interface,is_cis_interface_ops',ko],text=True)
def offset(field):
 ln,=[ln for ln in layout.splitlines() if field in ln]
 return int(ln.split('/*')[1].split()[0])
slot=offset('cis_itf_ops;')+offset('(*get_module_id)')
assert slot==400
def reads(img,pc):
 op=u32(img,pc)
 assert op&0xffc00000==0xf9400000
 return (op>>10&4095)*8
for img,pc,fun,load in [(lib,0xe0048,0x1039cc,0x1039e4),(rta,0x48,0x99c,0x9b0)]:
 assert target(img,pc)==fun and reads(img,load)==slot
for pc in (0x108d30,0x108dfc,0x108fb4,0x10900c):
 assert reads(lib,pc)==slot
assert (u32(lib,0xfab38)>>16&63,u32(lib,0xfab38)>>10&63)==(16,27)
assert ((219<<16)>>16&4095)==219
assert all(((x<<16)>>16&4095)!=219 for x in (0,1,218,220))
print('DDK RTA',slot,'module 219, other IDs distinct')
assert target(lib,0x146a1c)==0x38b504 and target(lib,0x146a24)==0x143170
assert target(lib,0x143240)==0x142eb4
def from_exit(flags):
 pc=0x1431e8
 for _ in range(3):
  op=u32(lib,pc)
  assert op&0xffc003ff==0x39400008
  w8=flags[(op>>10&4095)-348]
  br=u32(lib,pc+4)
  assert br&0xfe00001f==0x34000008
  if bool(w8)==bool(br>>24&1):return pc+4+(br>>5&0x7ffff)*4
  pc+=8
 return pc
for f in product(range(2),repeat=3):
 assert from_exit(f)==(0x143200 if any(f) else 0x143210)
for f in ((255,0,0),(0,2,0),(0,0,128)):assert from_exit(f)==0x143200
assert target(lib,0x2d59b4)==0x2d7040
assert (u32(lib,0x2d59ac)>>10&4095)==116 and reads(lib,0x3162f8)==392
def center(data):return struct.unpack_from('<hhII',data,116)
assert center(lib[0x442160:])==(2312,1734,32768,16384)
for sample in samples:
 assert from_exit(sample[179872+348:179872+351])==0x143200
 assert center(sample[188700:])==(2328,1748,37376,16384)
root=P.home()/'.local/share/e850-evidence'
for name,sha in [('e850-offline-fixed-t6llk698/ov5647-fixed-4700K.candidate','09cc3e4026c8fd4965b3e225fe8e9dcf1211ba7867bf5d3e88e2c265ebaffe60'),('e850-offline-neutral-deh667q8/ov5647-neutral-4700K.candidate','d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c')]:
 x=(root/name).read_bytes()
 assert hashlib.sha256(x).hexdigest()==sha
 for i in range(2):
  s=x[920+i*327440:920+(i+1)*327440]
  assert from_exit(s[179872+348:179872+351])==0x143210
  assert center(s[188700:])==center(samples[2+i][188700:])
print('branch model 11, original 4, private 4, coordinates preserved')
PY
```

cal15 · SHA256 `35e2bceca8c4d1d5cb4e1d696682ea193a0b42d7f87e7738e6f70db0580eb283`

```diff
--- current
+++ cal15
@@ -22,5 +22,7 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x2d7078,0x2d7168),(0x3161c0,0x316300),pattern=r'(^str|^ldr|mov w[12],|  u|^add x[01], x[12][0-9])')
+print('get-callers',[(hex(k),hex(t)) for k,t in calls(0x20000,0x3a0000) if t==0x3162f8][:15])
+print('write',list(map(hex,[i for i in range(0x312000,0x31a000,4) if ins(i)&0xfffffc00==0xf900c400][:24])))
+for k,v in hits.items():
+ if 0x2d6e00<=k<0x2d7500:print(hex(k),v)
 PY
```

cal16 · SHA256 `faee657a3871d34b82840514c149ec1d28c3e3a3860be92463bb69f9e3d15999`

```diff
--- current
+++ cal16
@@ -22,5 +22,5 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x313160,0x313234),(0x146c48,0x146c94),(0x142ef0,0x142f7c))
+print('calls',[(hex(k),hex(t)) for k,t in calls(0x2d5470,0x2d8358) if 0x2d6fc0<=t<=0x2d709c])
+print('length flags',[(len(s),s[188700+116:188700+128].hex()) for s in samples])
 PY
```

cal17 · SHA256 `3a623a13923590e0c0dcab6aa099babc1159f512f6d35c0f977d9fa23300770e`

```diff
--- current
+++ cal17
@@ -22,5 +22,7 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x2d596c,0x2d5a14),(0x2d7040,0x2d70a8))
+dflt=lib[0x442160:0x442160+match['grasTuning']]
+print('default equal',[(s==dflt,sum(a!=b for a,b in zip(s,dflt))) for s in sections['grasTuning']])
+for i in range(0,145,16): print(i,struct.unpack_from('<8H',dflt,i))
+print('grids',[(dflt[2352:41952]==s[2352:41952]) for s in sections['grasTuning']])
 PY
```

sid1 · SHA256 `2491b089485c0cc6690ed908c29ae78d656dab0a72222b30c725cba1d5629bb0`

```diff
--- current
+++ sid1
@@ -22,5 +22,6 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+for i,v in refs():
+ if not 0x3a0000<=v<0x41ffff:continue
+ s=cstr(v)
+ if re.search(r'(?:Object_?Create|CreateObject|Sensor(ID|_id)|Module_?Id|Obj_Info|sensor id|sensor model|unknown sensor|ov5647|[45][he][59][^0-9])',s,re.I) and not s.startswith('"') and len(s)<230:print('%x'%i,s.strip()[:83])
 PY
```

sid2 · SHA256 `4832d05124babdc0264095e3b4a7d48d1223e10c9ddd5f6833b2c2340687a95b`

```diff
--- current
+++ sid2
@@ -22,5 +22,4 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x1089a0,0x108a64),(0x108c08,0x108f54),(0xfaae0,0xfab7c),pattern=r'^(?:[ct]b|b\.|cmp|sub |ubfx|lsr |b |bl |ldr w|mov w|ret)|  (?:\[|[A-Za-z])')
+print('call',[(hex(i),hex(t)) for i,t in calls(0x20000,0x3a0000) if 0x108920<=t<=0x108f44][:35])
 PY
```

sid3 · SHA256 `56ef997a74f04d01b8bb9bb27fe910823618cdaa6c1629d18acf477ffd6e6aab`

```diff
--- current
+++ sid3
@@ -22,5 +22,3 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x108ce0,0x108d60),(0x108dec,0x108e30),(0x108fa4,0x109068),(0x116b84,0x116be8))
 PY
```

sid4 · SHA256 `f90bb4a3cefd11bd79a884ac8367c1a7ff229038ada6b10c9e5903fed7705b0b`

```diff
--- current
+++ sid4
@@ -22,5 +22,5 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x0,0x58),(0x20000,0x20060))
+print('possible boundaries',[(hex(i),hex(t)) for i,t in calls(0,0x400) if i%0x40==0][:8])
+print('related refs',[(hex(i),cstr(a)[:62]) for i,a in refs() if 0x3a0000<=a<0x420000 and re.search(r'(?:register.*sensor|sensor.*regist)',cstr(a),re.I)][:14])
 PY
```

sid5 · SHA256 `719386b678a371cfd7d298db41703de77bdc450c620a2fb23b083cfb5b582280`

```diff
--- current
+++ sid5
@@ -22,5 +22,9 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+rta=subprocess.check_output(['git','-C','/tmp/e850-reference-3vsi871c/device_samsung_erd850','show','b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/is_rta.bin'])
+assert hashlib.sha256(rta).hexdigest()=='7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137'
+ddk=lib
+show((0xe0040,0xe0060),(0x1039c8,0x103b18),pattern=r'^(?:b |bl |[ct]b|b\.|cmp|sub |ubfx|lsr |ldr w|mov w|ret|ldr x|blr|str x)|  (?:\[|[A-Za-z])')
+lib=rta
+show((0x40,0x68))
+print('refs rta',[(hex(i),cstr(a)[:48]) for i,a in refs(0,len(lib)) if 0<a<len(lib) and re.search(r'(register.*sensor|sensor.*regist|invalid moduleID|get_module_id)',cstr(a),re.I)][:17])
 PY
```

sid6 · SHA256 `20f69ad9081e1ab16a6c578f260c915f271ea49fc8f9525696896001450c0ce9`

```diff
--- current
+++ sid6
@@ -22,5 +22,8 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+rta=subprocess.check_output(['git','-C','/tmp/e850-reference-3vsi871c/device_samsung_erd850','show','b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/is_rta.bin'])
+assert hashlib.sha256(rta).hexdigest()=='7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137'
+ddk=lib
+lib=rta
+show((0x99c,0xbb0),pattern=r'^(?:b |bl |[ct]b|b\.|cmp|add x1,|ubfx|lsr |ldr w|mov w|ret|ldr x|blr|str x)|  (?:\[|[A-Za-z])')
+print('rta id strings',[(hex(i),cstr(a).strip()[:53]) for i,a in refs(0,len(lib)) if 0<a<len(lib) and re.search(r'invalid.*sensor|sensor.*(?:invalid|error)|sensor[_ ]?id|module[_ ]?id',cstr(a),re.I) and len(cstr(a))<120][:12])
 PY
```

sid7 · SHA256 `09d0986722eea360da64a7c881f014ef4c213fac17ed638eea48af87919a979d`

```diff
--- current
+++ sid7
@@ -22,5 +22,3 @@
     if not pattern or re.search(pattern,s):print('%x'%i,s)
-show((0xfd180,0xfd274),(0x103148,0x103204),(0x11668c,0x116750))
-for i,v in refs(0x390000,0x3a0000):
- if 0x3a0000<=v<0x41ffff and re.search('4h5|5e9|5647|gm1|loadcal|calibrationdata|default',cstr(v),re.I):print('%x'%i,cstr(v)[:64])
+show((0x38b504,0x38b5f0),(0x38b7c8,0x38b81c),(0x146a04,0x146a40),(0x1431d8,0x143250))
 PY
```

### 13:02 KST 결과

OV5647 ID 219의 커널 → DDK·RTA 등록 슬롯과 초기 보정 분기 모형 11건 일치. 다음은 초기 표 적용과 센서 제어 콜백 대조다. 실물 ISP 미기동. WSL의 후보 2dcee40e…와 동일 Build ID의 DWARF에서 get_module_id가 +400이다. 두 공식 파일도 +400을 사용한다. 네 공식 항목과 비공개 후보 네 항목의 분기 차이를 확인했다. CAL_TYPE_LSC_UVSP의 센터·계수는 원본 유지, 해당 MCSC UVSP 미지원. 기존 RAW·GUI 유지.

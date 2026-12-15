# OV5647 튜닝 파일 취득 경로와 OBTE 실측

2026-12-16 KST, 7069731 기준. [공식 erd850 입력](20261215-isp-source_KO.md), [튜닝 처리와 공급처 요청 사양](20261216-isp-tuning_KO.md)에 이어 초기 세트파일을 만들 수 있는 경로를 확인했다. 보드에는 프로그램이나 파일을 설치하지 않았다.

## 후보별 근거

| 출처 | 확인한 내용 | 현재 적용 판단 |
|---|---|---|
| [공식 universal3830](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/universal3830/-/tree/8bfd9659e2bed8956900a5e404c33e724652e59d/firmware/camera) | Android 13 브랜치 2커밋, 이력에서 경로 289개. 2P7SQ·2T7SX·6B2는 ISV7 MB04, 2X5SP·5E9·GM1SP는 ISV5 LC01 | 모두 설계 비트 0x798, 시나리오 51, 처리 블록 6개. [erd850 비교본](20261216-isp-layout_KO.md)의 ISV8 PF01, 0x608, 70, 3과 다르다. 6개 중 5개는 erd850 Android 10 트리에 동일한 Git 객체가 있다. 어느 파일도 OV5647 호환 근거가 없다. |
| 기존 Android 10 vendor.img | SHA256 083e38d1eb4d6907951af5314d3362b80d5cfc9e70077d0ec5e55711dc7155e1, 314572800 B. 헤더와 개수 표 조건을 만족한 위치 2개. 각각 알려진 파일의 첫 256 B와 대조한 집합 안에 있다. | debugfs로 3L6와 4EC 각각 642388 B, V3 시나리오 64, 블록 3, 시작 848 확인. 평문 OV5647 표기 0건. 압축·분할·다른 포맷까지 배제하지 않는다. |
| [공통 HAL 제어 코드](https://gitlab.com/Linaro/96boards/e850-96/platform/hardware/samsung_slsi/-/blob/244cf598f039d585e4d30e8a20620a8eee6f15f4/exynos/libcamera3/common_v2/Tuning/modules/ExynosCameraTuningController.cpp#L1390-1450) | SIMMYCMD_GET_TUNESETFILE_VER와 SIMMYCMD_GET_ISPTUNERAW_SETFILEV3는 로그 후 break. [JSON 처리](https://gitlab.com/Linaro/96boards/e850-96/platform/hardware/samsung_slsi/-/blob/244cf598f039d585e4d30e8a20620a8eee6f15f4/exynos/libcamera3/common_v2/Tuning/modules/ExynosCameraTuningJson.cpp#L259)는 기존 버퍼를 전달한다. | 버전 조회 명령 이름만으로 파일 생성 기능을 인정할 수 없다. |
| [N23 튜닝 인터페이스](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/blob/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23/core/src/common_v2/Tuning/ExynosCameraTuningInterface.cpp#L8-46) | 해당 소스의 활성 분기는 start, updateShot, updateImage에서 곧바로 NO_ERROR를 반환한다. [센서 목록](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/blob/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23/hal3/exynos850/SensorInfos/ExynosCameraSensorInfo.cpp) 등 두 플랫폼 경로와 공통 튜닝 디렉터리의 파일 11+19개에서 OV5647 항목을 찾지 못했다. | 조사한 파일 범위에 한한다. 해당 Android HAL을 Debian에서 실행하지 않았다. |

[공식 그룹](https://gitlab.com/Linaro/96boards/e850-96)의 하위 프로젝트 포함 목록 48개에서 후보를 추렸다. vendor/samsung_slsi와 kernel의 공개 릴리스 API는 각각 HTTP 200, 빈 배열이었다. erd850 릴리스 API는 HTTP 403으로 미확인이다. 그룹 목록 출력 마지막 숫자는 프로젝트 응답에 없는 필드의 기본값이어서 릴리스 수로 쓰지 않는다. GitHub 코드 검색에서 setfile_ov5647.bin과 OV5647·is_simmian 조합으로 유효한 입력을 찾지 못했다. [보드 다운로드 안내](https://www.96boards.org/documentation/consumer/e850-96b/downloads/)는 준비 중이며 Linaro에 연락하도록 안내한다. [Linaro 문의처](https://www.linaro.org/contact/)에 기존 요청 사양과 함께 지원 가능한 OV5647 렌즈·모드, 85a9df0 호환 초기 ISP setfile, Simmian/OBTE 사용자 도구와 스키마 제공 여부를 확인할 수 있다. 외부로 요청을 전송하지 않았다.

## 실제 보드에서 확인한 범위

WSL Ubuntu → Windows PowerShell → 전용 SSH 설정 → 대상 Linux 일반 계정. 사전 조건은 이전 부팅 해시와 동일한 부팅이고 실제 관찰 시점은 08:44–08:45 KST였다. 다음 네 자리는 순서대로 sysfs misc 등록, 문자 장치, 현재 계정 읽기, 쓰기 여부다. 등록을 확인하기 위해 장치를 열거나 ioctl을 보내지 않았다.

```text
parser PASS 1614
shape True stderr_bytes 0 rc 0
SSH_RC=0
is_simmian=1100
is_tuning_json=0000
is_tuning_socket=0000
COMPLETE=yes
```

is_simmian은 등록됐고 일반 계정에서 읽기·쓰기 권한이 없다. 두 다른 이름의 노드는 조회 경로에서 확인되지 않았다. [공통 HAL 디스패처](https://gitlab.com/Linaro/96boards/e850-96/platform/hardware/samsung_slsi/-/blob/244cf598f039d585e4d30e8a20620a8eee6f15f4/exynos/libcamera3/common_v2/Tuning/ExynosCameraTuningDispatcher.cpp#L39)와 [명령 파서](https://gitlab.com/Linaro/96boards/e850-96/platform/hardware/samsung_slsi/-/blob/244cf598f039d585e4d30e8a20620a8eee6f15f4/exynos/libcamera3/common_v2/Tuning/ExynosCameraTuningCommandParser.cpp#L95)는 각각 is_tuning_json, is_tuning_socket을 연다. 노드 이름과 프로토콜이 일치한다는 근거가 없어 심볼릭 링크나 권한 변경을 하지 않는다.

로컬 OV 후보의 CONFIG_PABLO_OBTE_SUPPORT=m, fimc-is.mod의 lib/pablo-obte.o를 확인했다. is-core.c의 pablo_obte_init → lib/pablo-obte.c의 misc_register에서 is_simmian을 등록한다. DDK를 사용하는 분기는 3AA 초기화에서 튜닝 인터페이스를 얻으며 pablo_user_write_json은 해당 인터페이스가 없으면 실패한다. PABLO_SETFILE_VERSION은 get_binary_version을 조회한다. is-device-ischain.c의 is_itf_setfile → is_ischain_loadsetf → request_binary 경로는 그대로 남는다. 이 관찰은 초기 파일 취득이나 ISP 영상 처리 시험을 대신하지 않는다.

## WSL Ubuntu 개발 이력

아래 블록은 이번 조사 당시의 명령을 보존한다. 호스트 임시 경로와 동일 부팅 조건은 학생 환경에 한정한다. 실기기 확인은 원래 세 번째 PowerShell 전송 본문을 가져오는 [이전 기록](20261216-isp-tuning_KO.md)에 의존한다. 신규 설치 절차가 아니다. 저장소별 OID와 로컬 입력을 확인했으며 원본 코드는 배포하지 않는다.

### 그룹과 릴리스 조회

```bash
python3 -I - <<'PY'
import urllib.request as u,json
from urllib.parse import quote
base='https://gitlab.com/api/v4/'
for p in ('groups/Linaro%2F96boards%2Fe850-96/projects?include_subgroups=true&per_page=100','projects/Linaro%2F96boards%2Fe850-96%2Fdevice%2Fsamsung%2Ferd850/releases','projects/Linaro%2F96boards%2Fe850-96%2Fplatform%2Fvendor%2Fsamsung_slsi/releases','projects/Linaro%2F96boards%2Fe850-96%2Fkernel/releases'):
 try:
  with u.urlopen(base+p,timeout=10) as r:
   d=json.load(r);print(p,r.status,len(d),r.headers.get('X-Next-Page'))
   for it in d:print(it.get('path_with_namespace',it.get('tag_name')),len(it.get('assets',{}).get('links',[])))
 except Exception as e: print(p,type(e).__name__,str(e)[:85])
PY
```

### 추가 원본 취득

```bash
set -euo pipefail
umask 077
tmp=$(mktemp -d /tmp/e850-u3830-XXXXXXXX)
echo "$tmp"
cd "$tmp"
git clone -q --bare --filter=blob:none https://gitlab.com/Linaro/96boards/e850-96/device/samsung/universal3830.git u
git -C u for-each-ref --format='%(objectname) %(refname)' refs/heads/ refs/tags/
git -C u rev-list --all --count
git -C u log --all --name-only --format= --no-renames |sort -u > files
wc -l files
grep -Ei 'camera|firmware.*(setfile|is_)|ov.?5647|\.zip$|\.tar|obte|tuning' files |sed -n '1,65p'
```

### 추가 원본 객체 및 헤더 확인

```bash
python3 -I - <<'PY'
import subprocess,hashlib,struct,re
u='/tmp/e850-u3830-otZPph5i/u'
e='/tmp/e850-isp-inputs-Ed9byUP6/erd850'
def git(path,*args):
 return subprocess.check_output(['git','-C',path,*args],timeout=28)
seen={}
for src,path,ref in [('erd13',e,'b15a82a94da414496f2ff2d283e368f9d4c008bd'),('erd10',e,'cd24fc8ea5d6fb771ea6db020e60d73d9b288078'),('u3830',u,'8bfd9659e2bed8956900a5e404c33e724652e59d')]:
 rows=git(path,'ls-tree','-r',ref,'--','firmware/camera').decode().splitlines()
 assert rows
 print(src,flush=True)
 for line in rows:
  meta,name=line.split('\t');short=name.split('/')[-1];oid=meta.split()[-1]
  if not re.fullmatch(r'(setfile_\w+|(?:fimc_)?is_(lib|rta))\.bin',short):continue
  previous=seen.get(oid,'-')
  seen.setdefault(oid,src+'/'+short)
  if src!='u3830':continue
  b=git(path,'show',ref+':'+name)
  assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==oid
  print(short,len(b),hashlib.sha256(b).hexdigest(),previous,'OV?',bool(re.search(rb'ov[-_ ]?5647',b,re.I)))
  if short.startswith('setfile_'):
   m,bits,tag,rev,n,ips,start=struct.unpack_from('<II4s4sIII',b)
   print(hex(m),hex(bits),tag,rev,n,ips,start)
   if m==0x12345679 and 0<ips<=32 and 0<n<=128:
    p=28+4*n*ips
    counts=struct.unpack_from('<%dI'%ips,b,p)
    assert p+4*ips+8*sum(counts)<=start<=len(b)
    entries=[struct.unpack_from('<II',b,p+4*ips+8*i) for i in range(sum(counts))]
    assert all(start+o+l<=len(b) for o,l in entries)
    print(counts,[l for o,l in entries])
print('unique objects',len(seen))
PY
```

### 추가 원본의 크기·해시와 형식

```text
erd13
erd10
u3830
fimc_is_lib.bin 4433504 69293cb986908e8aff38c86762507543fa708e5d6db6d6bcefd8a5a4e5aeb64b - OV? False
fimc_is_rta.bin 2167232 ad77473f103710022a6f2a6b0ab468556375025fa31a751b2178e3348d25a5e6 - OV? False
setfile_2p7sq.bin 545420 663a096d5cfa48530aa481b8a8afedfc9fd4f4773c9f8c5c82da13bd5074e1a4 erd10/setfile_2p7sq.bin OV? False
0x12345679 0x798 b'ISV7' b'MB04' 51 6 1356
(4, 1, 1, 1, 2, 1) [134256, 134256, 134256, 134256, 356, 1952, 760, 1924, 1924, 60]
setfile_2t7sx.bin 545420 663a096d5cfa48530aa481b8a8afedfc9fd4f4773c9f8c5c82da13bd5074e1a4 erd10/setfile_2p7sq.bin OV? False
0x12345679 0x798 b'ISV7' b'MB04' 51 6 1356
(4, 1, 1, 1, 2, 1) [134256, 134256, 134256, 134256, 356, 1952, 760, 1924, 1924, 60]
setfile_2x5sp.bin 296208 68f0cf4367c6a48242c22cc4f0423a189d1aa68dcd62533125f1d5f6856740c2 erd10/setfile_2x5sp.bin OV? False
0x12345679 0x798 b'ISV5' b'LC01' 51 6 1332
(2, 1, 1, 1, 1, 1) [144880, 144880, 356, 1952, 760, 1924, 60]
setfile_5e9.bin 296208 68f0cf4367c6a48242c22cc4f0423a189d1aa68dcd62533125f1d5f6856740c2 erd10/setfile_2x5sp.bin OV? False
0x12345679 0x798 b'ISV5' b'LC01' 51 6 1332
(2, 1, 1, 1, 1, 1) [144880, 144880, 356, 1952, 760, 1924, 60]
setfile_6b2.bin 681616 8ed5c154f1c3c3a4b474b514456818ce1224c44e572a8ced6f296aeaafcba869 erd10/setfile_6b2.bin OV? False
0x12345679 0x798 b'ISV7' b'MB04' 51 6 1372
(5, 1, 1, 1, 3, 1) [134256, 134256, 134256, 134256, 134256, 356, 1952, 760, 1924, 1924, 1924, 60]
setfile_gm1sp.bin 296208 479f91fa77eb6dcafa616783b8b474e834e1fb2eb1de05db4622794692fc3ecb - OV? False
0x12345679 0x798 b'ISV5' b'LC01' 51 6 1332
(2, 1, 1, 1, 1, 1) [144880, 144880, 356, 1952, 760, 1924, 60]
unique objects 15
```

### HAL 소스 조회와 객체 대조

```bash
python3 -I - <<'PY'
from pathlib import Path
import subprocess,re,hashlib
base=Path('/tmp/e850-reference-3vsi871c')
for repo,ref,paths in [
('platform_hardware_samsung_slsi','244cf598f039d585e4d30e8a20620a8eee6f15f4',['exynos/libcamera3/common_v2/Tuning']),
('platform_vendor_samsung_slsi','11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb',['exynos/camera/N23/hal3/exynos850','exynos/camera/N23/hal3/exynos3830','exynos/camera/N23/core/src/common_v2/Tuning/ExynosCameraTuningInterface.cpp'])]:
 def git(*args):return subprocess.check_output(['git','-C',str(base/repo),*args],timeout=22)
 rows=git('ls-tree','-r',ref,'--',*paths).decode().splitlines()
 assert rows
 print(repo,len(rows),flush=True)
 hits={}
 for row in rows:
  meta,name=row.split('\t');obj=meta.split()[-1]
  b=git('show',ref+':'+name)
  assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==obj
  for i,line in enumerate(b.decode(errors='replace').splitlines(),1):
   for tag,pat in [('ov',r'OV.?5647'),('ids',r'(4H5|5E9|GM1|SENSOR_NAME_|SENSOR_IMX|SENSOR_S5K)'),('tools',r'OBTE|[.]bin\b|setfile|TUNING.*JSON|JSON.*TUNING|USE_TUNING|TUNING_SYSTEM|TUNING_TOOL|/dev/|tuning.*[.]so')]:
    if re.search(pat,line,re.I):
     hits[tag]=hits.get(tag,0)+1
     if tag=='ov' or (tag=='ids' and hits[tag]<14) or (tag=='tools' and re.search('setfile|OBTE|[.]bin|/dev/|USE_TUNING|TUNING_SYSTEM|TUNING_TOOL',line,re.I)):print(name.split('/')[-1],i,line.strip()[:115])
 print(hits,flush=True)
PY
```

### 기존 이미지의 헤더 후보 확인

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,subprocess,struct,re,collections
img=Path.home()/'soc-project/linux510-out-base/r3-wlbt-firmware-3zdk8gm5/vendor.img'
def candidates(data):
 for match in re.finditer(rb'[\x78\x79]\x56\x34\x12',data):
  off=match.start()
  v=3 if data[off]==121 else 2
  n=28 if v==3 else 16
  if off+n>len(data):continue
  scenarios,ips,start=struct.unpack_from('<III',data,off+n-12)
  if not(1<=scenarios<=128 and (1<=ips<=32 if v==3 else 3<=ips<=6)):continue
  t=off+n+4*scenarios*ips
  if t+4*ips>off+start or off+start>len(data):continue
  counts=struct.unpack_from('<%dI'%ips,data,t)
  if max(counts)>128 or t+4*ips+8*sum(counts)>off+start:continue
  yield off,v,scenarios,ips,start,counts
pos=struct.pack('<IIII',0x12345678,1,3,40)+bytes(24)
assert len(list(candidates(pos)))==1 and not list(candidates(pos[:-1]))
assert not list(candidates(b'\x79\x56\x34\x12'+bytes(30)))
data=img.read_bytes()
assert hashlib.sha256(data).hexdigest()=='083e38d1eb4d6907951af5314d3362b80d5cfc9e70077d0ec5e55711dc7155e1'
known={}
for name in ['3l6','4ec']:
 b=subprocess.check_output(['debugfs','-R','cat /firmware/setfile_'+name+'.bin',str(img)])
 assert len(b)==642388 and next(candidates(b))[0]==0
 known.setdefault(b[:256],[]).append(name)
 print(name,hashlib.sha256(b).hexdigest(),list(candidates(b)))
hits=list(candidates(data))
print('headers',len(hits),'known prefix',sum(data[h[0]:h[0]+256] in known for h in hits))
print('groups',collections.Counter(h[1:] for h in hits).most_common(5))
print('ov strings',len(re.findall(rb'ov[-_ ]?5647',data,re.I)))
print('names',sorted(set(s.decode() for s in re.findall(rb'setfile_[a-z0-9_]{1,32}\.bin',data,re.I)))[:40])
PY
```

### 전송 회귀 시험과 보드 없는 PowerShell 비교

```bash
python3 -I - <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4])+r'''
test -d /sys/module/fimc_is
for n in is_simmian is_tuning_json is_tuning_socket; do
 s=0; c=0; r=0; w=0
 if test -d "/sys/class/misc/$n"; then s=1; fi
 if test -c "/dev/$n"; then c=1; fi
 if test -r "/dev/$n"; then r=1; fi
 if test -w "/dev/$n"; then w=1; fi
 printf '%s=%s%s%s%s\n' "$n" "$s" "$c" "$r" "$w"
done
echo COMPLETE=yes
'''
assert target.startswith('set -eu\ntest "$(id -u)"') and '/proc/sys/kernel/random/boot_id' in target
subprocess.run(['sh','-n'],input=target,text=True,check=True)
def valid(out,rc):
 lines=out.splitlines()
 return rc==0 and len(lines)==5 and lines[0]=='SSH_RC=0' and lines[-1]=='COMPLETE=yes' and all(re.fullmatch(n+'=[01]{4}',v) for n,v in zip(('is_simmian','is_tuning_json','is_tuning_socket'),lines[1:4]))
mock='SSH_RC=0\nis_simmian=1100\nis_tuning_json=0000\nis_tuning_socket=0000\nCOMPLETE=yes\n'
assert valid(mock,0) and not any(valid(s,0) for s in (mock.replace('1100','UnexpectedLine'),mock.replace('is_simmian=','is_simmian_'),mock.replace('SSH_RC=0','SSH_RC=-1'),mock.replace('is_tuning_json','is_tuning_socket'),mock[:-6])) and not valid(mock,3)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(is_simmian|is_tuning_json|is_tuning_socket)=[01]{4}$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(script.encode('utf-16le')).decode()]
assert len(' '.join(args))<8000
print('parser PASS',len(' '.join(args)),flush=True)

mockps=script[:script.index('$r=&')]+'''$r=@("is_simmian=1100","is_tuning_json=0000","is_tuning_socket=0000","COMPLETE=yes")
$rc=0
'''+script[script.index('"SSH_RC="'):]
args[-1]=base64.b64encode(mockps.encode('utf-16le')).decode()
p=subprocess.run(args,capture_output=True,timeout=12)
print(p.returncode,repr(p.stdout[:140]),len(p.stderr),valid(p.stdout.decode('ascii','replace'),p.returncode))
import xml.etree.ElementTree as ET
if p.stderr.startswith(b'#< CLIXML'):
 print(re.findall(rb' S="([A-Za-z]+)"',p.stderr))
 for enc in ('utf-8','cp949'):
  try: doc=ET.fromstring(p.stderr.split(b'\n',1)[1].decode(enc))
  except (UnicodeDecodeError,ET.ParseError):continue
  print(enc,[(i.tag.split('}')[-1],i.get('S')) for i in doc]);break
nops=mockps
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',nops]
p=subprocess.run(args,capture_output=True,timeout=12)
print('second',p.returncode,len(p.stderr),valid(p.stdout.decode('ascii','replace'),p.returncode))
PY
```

### 실기기 등록과 접근 여부 조회

```bash
python3 -I - live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4])+r'''
test -d /sys/module/fimc_is
for n in is_simmian is_tuning_json is_tuning_socket; do
 s=0; c=0; r=0; w=0
 if test -d "/sys/class/misc/$n"; then s=1; fi
 if test -c "/dev/$n"; then c=1; fi
 if test -r "/dev/$n"; then r=1; fi
 if test -w "/dev/$n"; then w=1; fi
 printf '%s=%s%s%s%s\n' "$n" "$s" "$c" "$r" "$w"
done
echo COMPLETE=yes
'''
assert target.startswith('set -eu\ntest "$(id -u)"') and '/proc/sys/kernel/random/boot_id' in target
subprocess.run(['sh','-n'],input=target,text=True,check=True)
def valid(out,rc):
 lines=out.splitlines()
 return rc==0 and len(lines)==5 and lines[0]=='SSH_RC=0' and lines[-1]=='COMPLETE=yes' and all(re.fullmatch(n+'=[01]{4}',v) for n,v in zip(('is_simmian','is_tuning_json','is_tuning_socket'),lines[1:4]))
mock='SSH_RC=0\nis_simmian=1100\nis_tuning_json=0000\nis_tuning_socket=0000\nCOMPLETE=yes\n'
assert valid(mock,0) and not any(valid(s,0) for s in (mock.replace('1100','UnexpectedLine'),mock.replace('is_simmian=','is_simmian_'),mock.replace('SSH_RC=0','SSH_RC=-1'),mock.replace('is_tuning_json','is_tuning_socket'),mock[:-6])) and not valid(mock,3)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(is_simmian|is_tuning_json|is_tuning_socket)=[01]{4}$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
print('parser PASS',len(' '.join(args)),flush=True)
if sys.argv[1]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii','replace')
 print('shape',valid(out,p.returncode),'stderr_bytes',len(p.stderr),'rc',p.returncode)
 if not valid(out,p.returncode) or p.stderr:sys.exit('incomplete SSH observation')
 print(out.strip())
PY
```

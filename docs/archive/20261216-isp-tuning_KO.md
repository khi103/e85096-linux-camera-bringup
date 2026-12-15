# OV5647 하드웨어 ISP의 연결과 튜닝 처리

기준 f62f6c9712dd7faacb8adad1223e1187abffd34b. 아래는 개발 이력이다. [원본 취득과 라이선스](20261215-isp-source_KO.md), [입력 길이 검사](20261215-isp-bounds_KO.md), [처리 블록과 항목 표](20261216-isp-layout_KO.md), [별도 CIS와 DT 수정](20261216-ov5647-mode1_KO.md)을 구분한다. 이전 RAW 촬영과 소프트웨어 변환 결과는 이번 시험에서 재사용한 기준이다. 하드웨어 ISP가 영상을 출력했다는 증거로 사용하지 않는다.

## 실제 연결과 경로

Windows PowerShell에서 기존 전용 SSH 설정과 비루트 계정을 사용했다. 동일 부팅 16397초에 서비스 실패 0, taint 12288, 온도 38/37/36°C, WLAN 반송파 1, TX 큐 71개 시간 초과 합계 0. 유휴 CAM/INT/MIF는 각각 650000/100000/676000 kHz였다. 첫 두 명령은 예상하지 않은 출력이 있어 부분 증거로 제한했다. 마지막 코어 대조에서 SSH_RC=0, COMPLETE=yes 및 필요한 세 필드를 확인했다.

| 관찰 대상 | 확인한 값 | 입증 범위 |
|---|---|---|
| 센서 | 14410000.is_sensor1 → exynos-is-sensor, 그룹 2, suspended | 드라이버 결합, 유휴 상태 |
| 카메라 코어 | exynos_is@14440000 → 14430000.exynos_is → exynos-is, 그룹 2, suspended | DT 노드 이름과 실제 장치 이름 차이, video130의 부모 일치 |
| 모듈 및 비디오 노드 | is_cis_ov5647, video110 30s, video130 i0s, video131–134 i0c/p/v/w, video136 i0g, video170 m0p | 노드 등록. 데이터 흐름을 실측하려면 같은 프레임의 입력과 출력이 필요하다 |

카메라 장치를 열지 않았다. 전원과 QoS를 요청한 뒤 라이브러리를 읽기 때문에 누락된 파일을 확인하려고 열지 않는다. 장치 번호와 부팅 해시는 이 학생 보드의 관찰값에 한한다. 독립 POWER 시험과 케이블 분리도 수행하지 않았다.

## 파일별 취득 결과

- [WinLink 하드웨어 설명서](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=8)는 Exynos 850의 ISP 기능을 기술한다. [Linaro Android 13](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850/-/blob/b15a82a94da414496f2ff2d283e368f9d4c008bd/device.mk#L527-531)의 is_lib.bin과 is_rta.bin은 취득 경로와 버전 위치까지 대조했다. Debian에서 실행한 적은 없다.
- erd850의 Android 10 cd24fc8ea5d6fb771ea6db020e60d73d9b288078 및 Android 13 b15a82a94da414496f2ff2d283e368f9d4c008bd에서 도달 가능한 22개 커밋의 경로에 2p7sq, 2t7sx, 2x5sp, 3l6, 4ec, 4h5yc, 5e9, 6b2, gm1sp 튜닝 파일이 있었다. [문서 원본](https://gitlab.com/Linaro/96boards/e850-96/doc/-/tree/47ffd9231a35c9a9e71a921d92396f37bfe54a22) 13개 커밋과 HEAD의 두 PDF 추출 텍스트에서도 OV5647용 자료를 찾지 못했다. pdftotext가 없어 첫 파이프라인 결과를 폐기하고 pypdf 6.7.5로 읽었다. 이미지 속 문자는 판정하지 않았다.
- 교수님 개발 참고본 ff875bb와 포크 e514a95의 DT 이름 및 센서 레지스터 생성기는 ISP 튜닝 파일을 제공하지 않는다. 이번 공개 브랜치·릴리스 조회는 HTTP 404로 최신 비공개 범위는 판단할 수 없다. Windows Public과 WSL의 프로젝트 ZIP 133개 및 첫 단계 중첩 ZIP 27개에서 지정한 .bin 이름이 없었다. 다른 경로·형식 또는 비공개 원본이 없다고 단정할 수 없다.
- 공식 파일 대조에서 4h5yc는 5e9·gm1sp와 해시가 달랐고 후자 두 개는 동일했다. 세 파일의 V3 설계 비트 0x608, 3AA/ISP·MCSC·VRA 개수 2/1/2, MCSC 크기 972 B, 버전 0x14027434는 일치했다. 이 값은 규격 비교용이다. 다른 센서 파일을 바꿔 쓰거나 임의 값을 생성하지 않는다.

## 실제 호출 경로와 학생 수정

Samsung PABLO v8.20.0 원본의 라이선스·기여자 표기를 유지한다. [앞선 패치](20261216-isp-layout_KO.md) 적용본을 기준으로 아래 순서대로 별도 사본의 바이트와 패치 해시를 확인한 뒤 git apply --unidiff-zero --check 및 실제 적용을 수행했다. 각 빌드와 실험은 아래에 따로 기록한다.

1. is_ischain_init → is_itf_setfile → is_itf_setfile_wrap → is_hardware_load_setfile → 블록별 load_setfile → is_lib_isp_create_tune_set → CALL_LIBOP. 3AA가 있으면 ISP 중복 호출은 원본처럼 건너뛴다. [생성·적용·삭제](../../tools/boot-stabilization/isp-tune-result.patch)에서 생성 오류를 즉시 반환하고 성공한 비트만 기록한다. 일반 표 상한 128과 arm64의 ulong 비트 수 64를 구분한다. 적용 대상 생성 여부를 확인하고 보정 적재 실패 시 조회를 진행하지 않는다. 삭제 중 같은 블록의 나머지 항목을 확인하면서 첫 오류와 삭제되지 않은 비트를 남긴다. 상위 is_hardware_delete_setfile과 is_itf_close_wrap은 오류에서 중단하므로 전체 정리나 자동 복구를 보증하지 않는다.
2. [MCSC 적재와 선택](../../tools/boot-stabilization/isp-mcsc-tuning.patch)에서 첫 주소부터 연속 복사하던 부분을 바꿨다. 모든 항목의 주소 존재·길이·버전을 먼저 확인한 뒤 각 주소로부터 복사한다. 시나리오와 적재 상태를 확인한다. 실파일 3개는 MCSC 한 항목이라 두 번째 위치 오류는 합성 입력에서만 재현했다. DISABLE_SETFILE은 is-interface-wrap.c의 적재·적용을 함께 생략한다. is-hw-mcscaler-v3.c는 cur_setfile을 NULL로 초기화하고 apply에서 지정한 후 sc_coef와 sc_bchs를 참조한다. 검증된 기본 설정 없이 이 경로를 끄지 않는다.
3. [보정의 오류 표시](../../tools/boot-stabilization/isp-cal-status.patch)에서 길이 12인 버전 필드에 최대 11바이트를 복사하고 바로 뒤를 0으로 유지한다. 실제 반환값과 로그를 보존하면서 load_cal_data와 get_cal_data를 구분한다. fimc-is.mod의 vendor/default/is-vender.o와 is-config.h의 ENABLE_CAL_LOAD를 확인했다. EEPROM 및 OTP가 모두 없으면 복사를 건너뛸 수 있고 3AA는 별도로 kvaddr_cal을 사용한다. 주소 존재만으로 유효한 보정값을 입증할 수 없다.

## 공급처에 확인할 사양과 기능 승인 조건

[96Boards 지원 안내](https://www.96boards.org/documentation/consumer/e850-96b/support/)는 문의 경로다. 파일 공급 여부는 미확정이며 외부로 문의를 전송하지 않았다.

> WinLink E850-96, Exynos 850 S5E3830, Linux 5.10 PABLO v8.20.0과 위 Android 13 DDK·RTA 조합에서 전면 OV5647 모듈과 렌즈용 ISP 튜닝 파일 또는 합법적으로 취득 가능한 생성 도구와 규격을 요청합니다. MIPI CSI-2 2레인 VC0 RAW10, 우선 640×480 명목 60 fps, 추가 1296×972 명목 30 fps입니다. 지원 모듈 및 렌즈 식별 방법, Bayer 순서와 반전, 보정 EEPROM·OTP 요구 여부와 미사용 시 공식 설정, 3AA/ISP·MCSC 시나리오 대응, 호환 버전, 체크섬, 평가·재배포 조건 및 신규 실습자 취득 경로를 알려 주십시오.

수령 시 WSL Ubuntu에서 원본 해시와 출처, 지원 렌즈·모드·보정, 시나리오, DDK·RTA 및 블록별 형식을 확인한다. 이후 별도 복구 가능한 통합 구성에서 유한 촬영으로 센서 입력 → 3AA → ISP → MCSC 출력의 프레임 번호·오류·색상·속도와 전후 QoS·온도·정리를 확인한다. 원격 Xfce 창의 실제 컬러 화면까지 별도 증거로 남긴다. 불일치나 실제 오류 시 해당 시험을 멈추고 활성 구성과 복구본을 유지한다. 아직 시행 전이다.

## 재개용 실행 이력

임시 디렉터리·부팅 해시·모듈 번호는 이 실험에서만 쓰였다. SSH 구간은 PowerShell 전송용 Base64를 자리표시자로 바꾸고 본문을 따로 보존했다. 초기 두 결과는 UnexpectedLine으로 전체 성공 판정에서 제외했다. 보드 명령은 이력으로만 보존한다.

### WSL Ubuntu 원본 이력

```bash
set -eu
umask 077
root=$(mktemp -d /tmp/e850-isp-inputs-XXXXXXXX)
echo "$root"
cd "$root"
for entry in releases branches;do
 curl --max-time 12 -sSL -o "$entry.json" -w "$entry %{http_code}\n" "https://api.github.com/repos/philipdekim-OnD01/e85096-dvs-bringup/$entry"
 python3 -I -c 'import json,sys; r=json.load(open(sys.argv[1]));print([(i.get("name"),[x.get("name") for x in i.get("assets",[])]) for i in r] if isinstance(r,list) else r.get("message"))' "$entry.json"
done
for p in device/samsung/erd850 doc; do
 d="${p##*/}"
 git clone -q --bare --filter=blob:none "https://gitlab.com/Linaro/96boards/e850-96/$p.git" "$d"
 git -C "$d" for-each-ref --format='%(objectname) %(refname)' refs/heads/
 git -C "$d" rev-list --all --count
 git -C "$d" log --all --format= --name-only --no-renames | grep -Ei 'ov5647|camera.*(guide|tuning|\.pdf)|setfile.*\.bin|/is_(lib|rta)\.bin'|sort -u | head -55
done
git -C erd850 log --all --format='%h %s' -- firmware/camera|head -18
git -C doc ls-tree -r --name-only HEAD|grep -Ei 'sensor|isp|camera|board|manual' |head -22
```

### WSL Ubuntu 공식 안내서 텍스트

```bash
cd /tmp/e850-isp-inputs-Ed9byUP6/doc && python3 -I - <<'PY'
import sys,json,hashlib,urllib.request,subprocess,zipfile,io,os,re
from pathlib import Path
os.umask(0o077)
m=json.load(urllib.request.urlopen('https://pypi.org/pypi/pypdf/6.7.5/json',timeout=15))
w,=[f for f in m['urls'] if f['filename'].endswith('py3-none-any.whl')]
b=urllib.request.urlopen(w['url'],timeout=20).read()
assert hashlib.sha256(b).hexdigest()==w['digests']['sha256']
print(w['filename'],hashlib.sha256(b).hexdigest())
dest=Path('..')/w['filename']
if not dest.exists():
 with dest.open('xb') as f:f.write(b)
assert dest.read_bytes()==b
sys.path.insert(0,str(dest.absolute()))
from pypdf import PdfReader
for name in ('E850-96 Mainline Kernel Guide.pdf','E850-96 Software User Guide.pdf'):
 raw=subprocess.check_output(['git','show','HEAD:'+name]);pdf=PdfReader(io.BytesIO(raw))
 print(name,len(pdf.pages),hashlib.sha256(raw).hexdigest())
 for i,page in enumerate(pdf.pages):
  for line in page.extract_text().splitlines():
   if re.search(r'ov5647|camera|\bisp\b|tuning|setfile|s5k4ec|s5k5e9',line,re.I):print(i+1,line[:109])
PY
```

### WSL Ubuntu ZIP 이름 대조

```python
import zipfile,io,re,hashlib,collections
from pathlib import Path
wanted=re.compile(r'^(?:setfile[^/]*|(?:is_lib|is_rta)|[^/]*5647[^/]*)\.bin$',re.I)
counts=collections.Counter()
def index(p,depth=0):
 with zipfile.ZipFile(p) as z:
  counts['zip']+=1
  for e in z.infolist():
   n=e.filename.replace('\\','/').split('/')[-1]
   if wanted.fullmatch(n):
    counts['hit']+=1
    print('hit',hashlib.sha256(e.filename.encode()).hexdigest()[:12],e.file_size)
   if n.lower().endswith('.zip'):
    if depth or e.file_size>8*1024*1024 or e.flag_bits&1:
     counts['nested_skipped']+=1
    else:
     with z.open(e) as f:
      data=f.read(8388609)
     assert len(data)<=8388608
     index(io.BytesIO(data),1)
def sample(items):
 t=io.BytesIO()
 with zipfile.ZipFile(t,'w') as z:
  for k,v in items:z.writestr(k,v)
 return t.getvalue()
index(io.BytesIO(sample([('target.zip',sample([('cam/SETFILE_OV5647.BIN',b'') ])),('is_lib.bin.txt',b'')])))
assert counts=={'zip':2,'hit':1}
counts.clear()
for root in (Path('/mnt/c/Users/Public'),Path.home()/'soc-project'):
 for p in (root.glob('*.zip') if root.name=='Public' else (p for pattern in ('*.zip','*/*.zip','*/*/*.zip') for p in root.glob(pattern))):
  if p.is_symlink() or not p.is_file() or not re.search(r'850|5647|camera|soc[-_]|dvs|^step',p.name,re.I):continue
  counts['top']+=1
  try:index(p)
  except (OSError,RuntimeError,zipfile.BadZipFile,NotImplementedError,ValueError) as ex:counts[type(ex).__name__]+=1
print(counts)
```

### WSL Ubuntu 출력 키 회귀 시험

```bash
set -eu
d=x/exynos_is@14440000;drv=exynos-is;grp=2;pwr=suspended
old=$(printf "DEV=%s:%s:%s:%s\n" "$(basename "$d")" "$drv" "$grp" "$pwr"|tr -c '[:alnum:]\n.:-' _)
new=$(printf 'DEV=';printf "%s:%s:%s:%s\n" "$(basename "$d")" "$drv" "$grp" "$pwr"|tr -c '[:alnum:]\n.:-' _)
test "$old" != "$new"
test "$new" = 'DEV=exynos_is_14440000:exynos-is:2:suspended'
echo "$new"
```

### Windows PowerShell 전송 1

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){ throw "launcher"}

$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850 "echo <BASE64>|base64 -d|timeout 12 sh" 2>&1
$rc=$LASTEXITCODE
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(DEV|UPTIME|REFS|FREQ|TAINT|FAILED|TEMP|NET|COMPLETE)=[A-Za-z0-9_:+.-]+$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
```

### 대상 Linux 셸 1

```bash
set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -d' ' -f1)" = f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846
echo UPTIME=$(cut -d. -f1 /proc/uptime)
echo TAINT=$(cat /proc/sys/kernel/tainted)
echo FAILED=$(systemctl --failed --plain --no-legend --no-pager|wc -l)
for z in /sys/class/thermal/thermal_zone*;do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode");done
echo NET=$(cat /sys/class/net/wlan0/carrier):$(awk '{s+=$1} END{print NR ":" s}' /sys/class/net/wlan0/queues/tx-*/tx_timeout)
for d in /sys/bus/platform/devices/*;do
 case "${d##*/}" in
  *14440000*|*14410000*|*camera*|*is_sensor*|*sysmmu*cam*|*1455*|*is-chain*|*pablo*|*is_core*|*devfreq*cam*|*is-sensor*) ;;
  *)continue;;
 esac
 drv=none;grp=none;pwr=na
 if test -L "$d/driver";then drv=$(basename "$(readlink "$d/driver")");fi
 if test -L "$d/iommu_group";then grp=$(basename "$(readlink "$d/iommu_group")");fi
 if test -r "$d/power/runtime_status";then pwr=$(cat "$d/power/runtime_status");fi
 echo DEV=$(basename "$d"):$drv:$grp:$pwr
done
echo REFS=$(cat /sys/module/fimc_is/refcnt)
for dev in /sys/class/devfreq/*;do test -r "$dev/cur_freq" || continue; echo FREQ=$(basename "$dev"):$(cat "$dev/cur_freq");done
echo COMPLETE=yes
```

### Windows PowerShell 전송 2

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){ throw "launcher"}

$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850 "echo <BASE64>|base64 -d|timeout 12 sh" 2>&1
$rc=$LASTEXITCODE
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(DEV|DT|HOLDER|PATH|COMPLETE)=[A-Za-z0-9_:+.-]+$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
```

### 대상 Linux 셸 2

```bash
set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -d' ' -f1)" = f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846
for d in /sys/bus/platform/devices/*;do
 case "${d##*/}" in
  *14440000*|*is-core*|*exynos_is*|*isp*) ;;
  *)continue;;
 esac
 drv=none;grp=none;pwr=na
 if test -L "$d/driver";then drv=$(basename "$(readlink "$d/driver")");fi
 if test -L "$d/iommu_group";then grp=$(basename "$(readlink "$d/iommu_group")");fi
 if test -r "$d/power/runtime_status";then pwr=$(cat "$d/power/runtime_status");fi
 printf "DEV=%s:%s:%s:%s\n" "$(basename "$d")" "$drv" "$grp" "$pwr" | tr -c '[:alnum:]\n.:-' _
 if test -d "$d/of_node";then echo DT=$(basename "$(readlink -f "$d/of_node")" |tr -c '[:alnum:]\n.:-' _);fi
done
for n in /sys/module/fimc_is/holders/*;do test -L "$n" ||continue;echo HOLDER=$(basename "$n");done
for n in /sys/class/video4linux/*;do v=$(cat "$n/name");case "$v" in *i0*|*isp*|*30s*|*m0p*)echo PATH=$(basename "$n"):$(echo "$v"|tr -c '[:alnum:]\n.:-' _);;esac;done
echo COMPLETE=yes
```

### Windows PowerShell 전송 3

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){ throw "launcher"}

$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850 "echo <BASE64>|base64 -d|timeout 12 sh" 2>&1
$rc=$LASTEXITCODE
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(DEV|DT|ISPDEV|COMPLETE)=[A-Za-z0-9_:+.-]+$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
```

### 대상 Linux 셸 3

```bash
set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -d' ' -f1)" = f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846
for d in /sys/bus/platform/devices/*;do
 case "${d##*/}" in
  *14440000*|*exynos_is*) ;;
  *)continue;;
 esac
 drv=none;grp=none;pwr=na
 if test -L "$d/driver";then drv=$(basename "$(readlink "$d/driver")");fi
 if test -L "$d/iommu_group";then grp=$(basename "$(readlink "$d/iommu_group")");fi
 if test -r "$d/power/runtime_status";then pwr=$(cat "$d/power/runtime_status");fi
 printf 'DEV=';printf "%s:%s:%s:%s\n" "$(basename "$d")" "$drv" "$grp" "$pwr" | tr -c '[:alnum:]\n.:-' _
 if test -d "$d/of_node";then echo DT=$(basename "$(readlink -f "$d/of_node")" |tr -c '[:alnum:]\n.:-' _);fi
done
 test -L /sys/class/video4linux/video130 || exit 2
cd /sys/class/video4linux/video130
echo ISPDEV=$(basename "$(readlink -f device)"|tr -c '[:alnum:]\n.:-' _)
echo COMPLETE=yes
```

## 호스트 검증 명령과 산출물

WSL Ubuntu에서 기존 설정과 카메라 소스를 별도 경로에 복사했다. 실제 커널 빌드에는 Clang r450784e 14.0.7, 모의시험에는 호스트 cc 13.3.0과 ASan·UBSan을 사용했다. 임시 디렉터리 경로는 각 실행이 반환한 실제 경로다. 빌드별로 .config, Module.symvers, kernel.release, modinfo 항목, 심벌 CRC 309개, 내보낸 심벌 52개를 비교했다. 모의시험에서는 두 프로필의 해당 함수 원문 또는 각각의 동작을 대조했다. 실제 라이브러리와 하드웨어를 구동하지 않았다.

```text
cf3ba9bcc146f5966b8376b6087d32de64da1f6cda6de59ff5605fabd7307029  /tmp/e850-isptune-FPNlEZkg/ov5647-xchoe938/build.log
85be28baeee4dcd4962c874c5aacaf70c6cd6ada5c70ddd866948331a1453c41  /tmp/e850-isptune-FPNlEZkg/ov5647-xchoe938/drivers/media/platform/exynos/camera/fimc-is.ko
46b5f6be9e80cf8da172fafcdbc6432165c7fae93e1fa3fd54ea37ce04d82fd9  /tmp/e850-isptune-FPNlEZkg/ov5647-xchoe938/fimc-is.ko
a8fc50e858aa23e3cdc91d791072a962fcb4ea52f85c8cfd275d4a47d12cbaff  /tmp/e850-isptune-FPNlEZkg/dvs-e3ow9qpc/build.log
c22c699e494a5164e67f4b55ceb8a4b4c5c633bb16df0e984213c30cf5a0c425  /tmp/e850-isptune-FPNlEZkg/dvs-e3ow9qpc/drivers/media/platform/exynos/camera/fimc-is.ko
f96d1e874a5c06331e8b714917d56f83dd21a8e158acdbb69a1437506c4649f2  /tmp/e850-isptune-FPNlEZkg/dvs-e3ow9qpc/fimc-is.ko
42a2020318612daa7d9777579722ed2b95de16af457ce876e2107b73748962e7  /tmp/e850-mcsc-CN5ku9PL/ov5647-xchoe938/build.log
57e90bbea4e64c349b85abf1042a2e8b4a3e93b0572289030bbfd6a1ae68ca2f  /tmp/e850-mcsc-CN5ku9PL/ov5647-xchoe938/drivers/media/platform/exynos/camera/fimc-is.ko
750ee15389506b08eaf7e14eb78a863f57701f3f7840986d59e487681f0e47ea  /tmp/e850-mcsc-CN5ku9PL/ov5647-xchoe938/fimc-is.ko
9b433115ed665d62d58d021d458c4f9c5fbfc70ce332cc398d98c0013068eb86  /tmp/e850-mcsc-CN5ku9PL/dvs-e3ow9qpc/build.log
ba9aeff1d512e815bb609f0dd2318e813369bbba463fa275e524a24767ae060e  /tmp/e850-mcsc-CN5ku9PL/dvs-e3ow9qpc/drivers/media/platform/exynos/camera/fimc-is.ko
c8fb1dccc36be64c0da89fcfaff4aa8af86a3e4ea317ab3d1bdc13462fade0c9  /tmp/e850-mcsc-CN5ku9PL/dvs-e3ow9qpc/fimc-is.ko
9eb5e356ea953176c7382a049b96cbfbbb8737be3c227cf064105ff1eaac2bd2  /tmp/e850-ispcals-QTUwxQWm/ov5647-xchoe938/build.log
59e4730a601caccc7d3a5032a2e12b2e5241a69a9d21c5a93ba2ab8e4161afcc  /tmp/e850-ispcals-QTUwxQWm/ov5647-xchoe938/drivers/media/platform/exynos/camera/fimc-is.ko
da1e9560e88027aedcd08ba33b06421176d723d8909851f483adbf716ddaae4a  /tmp/e850-ispcals-QTUwxQWm/ov5647-xchoe938/fimc-is.ko
99a703ff1e5822a07125791bccd485cf8248eef17c86cbfb23cdf3d5d3c6e255  /tmp/e850-ispcals-QTUwxQWm/dvs-e3ow9qpc/build.log
e9d76fedc92174a0b9298bb1ba63d4c4e6daeb7b6c70fc7298755ffb831a9c70  /tmp/e850-ispcals-QTUwxQWm/dvs-e3ow9qpc/drivers/media/platform/exynos/camera/fimc-is.ko
8cb42e3e7db6207bee69e551455d527b0d3c3f1e1aa30d80cc3d44129dc4f474  /tmp/e850-ispcals-QTUwxQWm/dvs-e3ow9qpc/fimc-is.ko
```

### WSL Ubuntu 3AA와 ISP 증분 빌드

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-tune-result.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-isptune-XXXXXXXX)
echo "$work"
echo "4dd9ffc65eb71f7ff9adc0727cd3490ef55aebe32dfe29cddff6ae690073c980  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-isplayout-hex3GETR/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "77fa0558d5159ad3a9b3066a966b84d0ec2123b27cd8d77b62bd47adc33fd102  $old/hardware/is-hw-3aa.c" | sha256sum -c -
 echo "608d4b3b727bc755c5a2743a1167b759aebf9e1ba9afca13a9ed228faae6778f  $old/hardware/is-hw-isp.c" | sha256sum -c -
 cp -a "/tmp/e850-isplayout-hex3GETR/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/hardware/is-hw-3aa.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-hw-3aa.o|is-hw-isp.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-hw-3aa.o' "$root/build.log"
 grep -Fq '/is-hw-isp.o' "$root/build.log"
 if grep -E 'warning:|error:' "$root/build.log";then exit 1;fi
 cmp "$base/build/.config" "$root/build/.config"
 cmp "$base/build/Module.symvers" "$root/build/Module.symvers"
 cmp "$base/build/include/config/kernel.release" "$root/build/include/config/kernel.release"
 llvm-strip --strip-debug -o "$root/fimc-is.ko" "$new/fimc-is.ko"
 for ko in "$new/fimc-is.ko" "$root/fimc-is.ko"; do
  for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
   test "$(modinfo -F "$field" "$old/fimc-is.ko")" = "$(modinfo -F "$field" "$ko")"
  done
  modprobe --dump-modversions "$old/fimc-is.ko" | sort > "$root/previous.crc"
  modprobe --dump-modversions "$ko" | sort > "$root/next.crc"
  cmp "$root/previous.crc" "$root/next.crc"
  test "$(wc -l < "$root/next.crc")" = 309
 done
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$old/Module.symvers" | sort > "$root/old.export"
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$new/Module.symvers" | sort > "$root/new.export"
 cmp "$root/old.export" "$root/new.export"
 test "$(wc -l < "$root/new.export")" = 52
 sha256sum "$root/build.log" "$new/fimc-is.ko" "$root/fimc-is.ko"
 echo "$profile ABI PASS"
done
```

### WSL Ubuntu 3AA와 ISP 함수 비교

```bash
python3 -I - <<'PY'
import subprocess,tempfile
from pathlib import Path
old=Path('/tmp/e850-isplayout-hex3GETR')
new=Path('/tmp/e850-isptune-FPNlEZkg')
cam='drivers/media/platform/exynos/camera/hardware'
stubs=r'''
#include <stdint.h>
#include <errno.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
typedef unsigned long ulong;
typedef uint32_t u32;
enum exynos_sensor_position { FRONT=1,SENSOR_POSITION_MAX=2 };
#define HW_INIT 0
#define HW_TUNESET 1
#define SETFILE_V2 2
#define SETFILE_V3 3
#define IS_MAX_SCENARIO 128
#define BITS_PER_LONG 64
#define DEV_HW_3AA0 0
#define DEV_HW_3AA1 1
#define DEV_HW_3AA2 2
#define CAL_TYPE_LSC_UVSP 0
#define FIMC_BUG(x) assert(!(x))
#define msdbg_hw(...)
#define mserr_hw(...)
#define msinfo_hw(...)
#define mswarn_hw(...)
#define test_bit(i,p) ((*(p) >> (i)) & 1UL)
#define test_bit_variables test_bit
#define clear_bit(i,p) (*(p)&=~(1UL<<(i)))
#define set_bit(i,p) (*(p)|=1UL<<(i))
struct tune {ulong tune_count;};
struct mem {ulong kvaddr_cal[2];};
struct support {struct mem *minfo;};
struct is_hw_3aa {struct tune lib[1];struct support *lib_support;};
struct is_hw_isp {struct tune lib[1];};
struct is_hw_ip_setfile {int version;u32 using_count,index[128];struct {ulong addr;u32 size;} table[128];};
struct hw {int sensor_position[1];int cal_info[2];};
struct is_hw_ip {int id;ulong state;void *priv_info;struct hw *hardware;struct is_hw_ip_setfile setfile[2];};
static int make_at,remove_at,calerr,created,removed,applied,loaded,got;
static int is_lib_isp_create_tune_set(struct tune*t,ulong a,u32 sz,u32 i,int flag,u32 in){
 assert(flag==1 && in==0);created++;return (int)i==make_at?-EIO:0;}
static int is_lib_isp_apply_tune_set(struct tune*t,u32 i,u32 in){applied++;return 0;}
static int is_lib_isp_delete_tune_set(struct tune*t,u32 i,u32 in){removed++;return (int)i==remove_at?-EBUSY:0;}
static int is_lib_isp_load_cal_data(struct tune*t,u32 in,ulong a){loaded++;return calerr;}
static int is_lib_isp_get_cal_data(struct tune*t,u32 in,int *d,int typ){got++;return 0;}
'''
tests=r'''
int main(void){
 struct hw h={{1},{0}};
 struct mem m={{0,123}};
 struct support sup={&m};
 struct is_hw_BLOCK priv={0};
#if IS3AA
 priv.lib_support=&sup;
#endif
 struct is_hw_ip x={3,1,&priv,&h};
 struct is_hw_ip_setfile *s=&x.setfile[1];
 ulong map=8;
 s->using_count=2;s->version=SETFILE_V3;
 remove_at=-1;make_at=0;
 int rc=is_hw_BLOCK_load_setfile(&x,0,map);
#if PRE
 assert(rc==0 && created==2 && priv.lib[0].tune_count==3 && test_bit(HW_TUNESET,&x.state));
 puts("BLOCK prior failure masked");return 0;
#else
 assert(rc==-EIO && created==1 && !priv.lib[0].tune_count && !test_bit(HW_TUNESET,&x.state));
 make_at=1;created=0;
 assert(is_hw_BLOCK_load_setfile(&x,0,map)==-EIO && created==2 && priv.lib[0].tune_count==1);
 s->index[0]=1;
 assert(is_hw_BLOCK_apply_setfile(&x,0,0,map)==-EINVAL && applied==0);
 assert(is_hw_BLOCK_delete_setfile(&x,0,map)==0 && removed==1 && !priv.lib[0].tune_count);
 make_at=-1;removed=0;created=0;
 assert(is_hw_BLOCK_load_setfile(&x,0,map)==0 && created==2 && priv.lib[0].tune_count==3);
 assert(is_hw_BLOCK_apply_setfile(&x,0,0,map)==0 && applied==1);
 assert(is_hw_BLOCK_apply_setfile(&x,128,0,map)==-EINVAL && applied==1);
#if IS3AA
 assert(loaded==1 && got==1);
 calerr=-EIO;
 assert(is_hw_BLOCK_apply_setfile(&x,0,0,map)==-EIO && loaded==2 && got==1);
 m.kvaddr_cal[1]=0;
 assert(is_hw_BLOCK_apply_setfile(&x,0,0,map)==-EINVAL && loaded==2 && got==1);
#else
 assert(is_hw_BLOCK_load_setfile(&x,0,map|1)==0 && created==2);
#endif
 remove_at=0;
 assert(is_hw_BLOCK_delete_setfile(&x,0,map)==-EBUSY && removed==2 && priv.lib[0].tune_count==1);
 priv.lib[0].tune_count=0;remove_at=-1;
 s->using_count=65;
 assert(is_hw_BLOCK_load_setfile(&x,0,map)==-E2BIG && created==2);
 assert(is_hw_BLOCK_delete_setfile(&x,0,map)==-E2BIG && removed==2);
 s->using_count=64;
 assert(is_hw_BLOCK_load_setfile(&x,0,map)==0 && priv.lib[0].tune_count==~0UL);
 assert(!is_hw_BLOCK_delete_setfile(&x,0,map) && !priv.lib[0].tune_count);
 puts("BLOCK create apply cleanup PASS");
#endif
}
'''
with tempfile.TemporaryDirectory() as d:
 for tag in ('3aa','isp'):
  for base in (old,new):
   def source(profile):return (base/profile/cam/('is-hw-'+tag+'.c')).read_text()
   s=source('ov5647-xchoe938')
   assert s==source('dvs-e3ow9qpc')
   a=s.index('static int is_hw_'+tag+'_load_setfile(')
   b=s.index('\n}',s.index('static int is_hw_'+tag+'_delete_setfile(',a))+2
   code=stubs+s[a:b]+tests.replace('BLOCK',tag)
   exe=d+'/run'
   subprocess.run(['cc','-x','c','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-DPRE='+str(int(base==old)),'-DIS3AA='+str(int(tag=='3aa')),'-o',exe,'-'],input=code.encode(),check=True)
   subprocess.run([exe],check=True)
PY
```

### WSL Ubuntu 공식 파일과 MCSC 구조 대조

```python
import subprocess,struct,hashlib
path='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
ref='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'
from pathlib import Path
cam=Path('/tmp/e850-isptune-FPNlEZkg/ov5647-xchoe938/drivers/media/platform/exynos/camera')
import re
version=int(re.search(r'#define\s+MCSC_SETFILE_VERSION\s+\((0x\w+)\)',(cam/'ischain/is-v8_20_0/is-hw-chain.h').read_text())[1],16)
p=subprocess.run(['pahole','-C','hw_mcsc_setfile',str(cam/'fimc-is.ko')],capture_output=True,check=True,text=True)
size=int(re.search(r'/\* size: (\d+),',p.stdout)[1])
print('MCSC ABI',hex(version),size)
for model,expected in [('4h5yc','9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26'),('5e9','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a'),('gm1sp','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')]:
 b=subprocess.check_output(['git','-C',path,'show',ref+'setfile_'+model+'.bin'])
 assert hashlib.sha256(b).hexdigest()==expected
 m,bits,v,rev,n,ips,data=struct.unpack_from('<II4s4sIII',b)
 print(model,hex(m),hex(bits),v,rev,n,ips,data)
 assert m==0x12345679 and n<=128 and ips<=32
 a=28+n*ips*4
 counts=struct.unpack_from('<%dI'%ips,b,a)
 t=a+4*ips
 entries=[struct.unpack_from('<II',b,t+8*i) for i in range(sum(counts))]
 print('counts',counts,'table end',t+len(entries)*8,'end',max(data+o+s for o,s in entries),'size',len(b))
 assert t+len(entries)*8<=data and all(o+s<=len(b)-data for o,s in entries)
 print('sizes',[s for _,s in entries][:20])
 assert bits==0x608 and counts==(2,1,2)
 offset,length=entries[counts[0]]
 print('MCSC',model,length,hex(struct.unpack_from('<I',b,data+offset)[0]))
 assert length==size and struct.unpack_from('<I',b,data+offset)[0]==version
```

### WSL Ubuntu MCSC 증분 빌드

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-mcsc-tuning.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-mcsc-XXXXXXXX)
echo "$work"
echo "442852b41ec9fb2a81b3cfa92a6810c3707c5d5be72da01f61b05641b439a186  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-isptune-FPNlEZkg/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "8a34cf6645ff7afef402a0e20ff9b720255f3060834babb362ebef2d8b4348f2  $old/hardware/is-hw-mcscaler-v3.c" | sha256sum -c -
 cp -a "/tmp/e850-isptune-FPNlEZkg/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/hardware/is-hw-mcscaler-v3.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-hw-mcscaler-v3.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-hw-mcscaler-v3.o' "$root/build.log"
 if grep -E 'warning:|error:' "$root/build.log";then exit 1;fi
 cmp "$base/build/.config" "$root/build/.config"
 cmp "$base/build/Module.symvers" "$root/build/Module.symvers"
 cmp "$base/build/include/config/kernel.release" "$root/build/include/config/kernel.release"
 llvm-strip --strip-debug -o "$root/fimc-is.ko" "$new/fimc-is.ko"
 for ko in "$new/fimc-is.ko" "$root/fimc-is.ko"; do
  for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
   test "$(modinfo -F "$field" "$old/fimc-is.ko")" = "$(modinfo -F "$field" "$ko")"
  done
  modprobe --dump-modversions "$old/fimc-is.ko" | sort > "$root/previous.crc"
  modprobe --dump-modversions "$ko" | sort > "$root/next.crc"
  cmp "$root/previous.crc" "$root/next.crc"
  test "$(wc -l < "$root/next.crc")" = 309
 done
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$old/Module.symvers" | sort > "$root/old.export"
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$new/Module.symvers" | sort > "$root/new.export"
 cmp "$root/old.export" "$root/new.export"
 test "$(wc -l < "$root/new.export")" = 52
 sha256sum "$root/build.log" "$new/fimc-is.ko" "$root/fimc-is.ko"
 echo "$profile ABI PASS"
done
```

### WSL Ubuntu MCSC 함수 비교

```bash
python3 -I - <<'PY'
import subprocess,tempfile
from pathlib import Path
old=Path('/tmp/e850-isptune-FPNlEZkg')
new=Path('/tmp/e850-mcsc-CN5ku9PL')
cam='drivers/media/platform/exynos/camera/hardware'
stubs=r'''
#include <stdint.h>
#include <errno.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
typedef unsigned long ulong;
typedef uint32_t u32;
enum exynos_sensor_position { FRONT=1,SENSOR_POSITION_MAX=2 };
#define HW_INIT 0
#define HW_TUNESET 1
#define SETFILE_V2 2
#define SETFILE_V3 3
#define IS_MAX_SCENARIO 128
#define BITS_PER_LONG 64
#define DEV_HW_3AA0 0
#define DEV_HW_3AA1 1
#define DEV_HW_3AA2 2
#define CAL_TYPE_LSC_UVSP 0
#define FIMC_BUG(x) assert(!(x))
#define msdbg_hw(...)
#define mserr_hw(...)
#define msinfo_hw(...)
#define mswarn_hw(...)
#define test_bit(i,p) ((*(p) >> (i)) & 1UL)
#define test_bit_variables test_bit
#define clear_bit(i,p) (*(p)&=~(1UL<<(i)))
#define set_bit(i,p) (*(p)|=1UL<<(i))
struct tune {ulong tune_count;};
struct mem {ulong kvaddr_cal[2];};
struct support {struct mem *minfo;};
struct is_hw_3aa {struct tune lib[1];struct support *lib_support;};
struct is_hw_isp {struct tune lib[1];};
struct is_hw_ip_setfile {int version;u32 using_count,index[128];struct {ulong addr;u32 size;} table[128];};
struct hw {int sensor_position[1];int cal_info[2];};
struct is_hw_ip {int id;ulong state;void *priv_info;struct hw *hardware;struct is_hw_ip_setfile setfile[2];};

#include <string.h>
#define IS_MAX_SETFILE 128
#define MCSC_SETFILE_VERSION 0x14027434
#define unlikely(x) (x)
struct is_hw_mcsc_cap {int dummy;};
static struct is_hw_mcsc_cap cap0;
#define GET_MCSC_HW_CAP(x) (&cap0)
struct hw_mcsc_setfile {u32 setfile_version;unsigned char rest[968];};
struct is_hw_mcsc {struct hw_mcsc_setfile setfile[2][128],*cur_setfile[2][1];};
'''
tests=r'''
int main(void){
 struct hw h={{FRONT}};
 static struct is_hw_mcsc priv;
 struct is_hw_ip x={.state=1,.priv_info=&priv,.hardware=&h};
 struct is_hw_ip_setfile *f=&x.setfile[FRONT];
 struct hw_mcsc_setfile rows[3]={0};
 for(int i=0;i<3;i++){rows[i].setfile_version=MCSC_SETFILE_VERSION;rows[i].rest[0]=i;}
 f->version=SETFILE_V3; f->using_count=2; f->index[0]=1;
 for(int i=0;i<2;i++){f->table[i].addr=(ulong)&rows[i*2];f->table[i].size=972;}
#define LOAD() is_hw_mcsc_load_setfile(&x,0,1)
#define APPLY(i) is_hw_mcsc_apply_setfile(&x,i,0,1)
 assert(sizeof(rows[0])==972);
#if PRE
 assert(!LOAD() && !APPLY(0) && priv.cur_setfile[FRONT][0]->rest[0]==1);
 puts("prior selected adjacent row");
#else
 assert(!is_hw_mcsc_load_setfile(&x,0,0) && x.state==1 && APPLY(0)==-EINVAL);
 priv.setfile[FRONT][0].rest[0]=9;
 rows[2].setfile_version=0;
 assert(LOAD()==-EINVAL && priv.setfile[FRONT][0].rest[0]==9);
 rows[2].setfile_version=MCSC_SETFILE_VERSION;
 f->table[1].size--; assert(LOAD()==-EINVAL && x.state==1); f->table[1].size++;
 f->table[1].addr=0; assert(LOAD()==-EINVAL); f->table[1].addr=(ulong)&rows[2];
 f->using_count=0; assert(LOAD()==-EINVAL);
 f->using_count=129; assert(LOAD()==-EINVAL); f->using_count=2;
 h.sensor_position[0]=2; assert(LOAD()==-EINVAL && APPLY(0)==-EINVAL); h.sensor_position[0]=FRONT;
 assert(!LOAD() && !APPLY(0) && priv.cur_setfile[FRONT][0]->rest[0]==2);
 f->index[1]=2;
 assert(APPLY(1)==-EINVAL && APPLY(128)==-EINVAL && priv.cur_setfile[FRONT][0]->rest[0]==2);
 puts("MCSC entry validation and selection PASS");
#endif
}
'''
with tempfile.TemporaryDirectory() as d:
 for base in (old,new):
  def source(profile):return (base/profile/cam/'is-hw-mcscaler-v3.c').read_text()
  s=source('ov5647-xchoe938')
  assert s==source('dvs-e3ow9qpc')
  a=s.index('static int is_hw_mcsc_load_setfile(')
  b=s.index('static int is_hw_mcsc_delete_setfile(',a)
  code=stubs+s[a:b]+tests
  exe=d+'/run'
  subprocess.run(['cc','-x','c','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-DPRE='+str(int(base==old)),'-o',exe,'-'],input=code.encode(),check=True)
  subprocess.run([exe],check=True)
PY
```

### WSL Ubuntu 중간 후보 보존

```bash
python3 -I - <<'PY'
import os,tempfile,hashlib,shutil
from pathlib import Path
os.umask(0o077)
p=Path.home()/'.local/share/e850-evidence'
assert p.resolve(strict=True)==p and p.stat().st_uid==os.getuid() and p.stat().st_mode&0o077==0
out=Path(tempfile.mkdtemp(prefix='e850-inactive-mcsc-',dir=p))
for f,h in [["ov5647-xchoe938/build.log","42a2020318612daa7d9777579722ed2b95de16af457ce876e2107b73748962e7"],["ov5647-xchoe938/fimc-is.ko","750ee15389506b08eaf7e14eb78a863f57701f3f7840986d59e487681f0e47ea"],["dvs-e3ow9qpc/build.log","9b433115ed665d62d58d021d458c4f9c5fbfc70ce332cc398d98c0013068eb86"],["dvs-e3ow9qpc/fimc-is.ko","c8fb1dccc36be64c0da89fcfaff4aa8af86a3e4ea317ab3d1bdc13462fade0c9"]]:
 src=Path('/tmp/e850-mcsc-CN5ku9PL')/f
 target=out/f
 target.parent.mkdir(exist_ok=True)
 assert src.resolve(strict=True)==src and hashlib.sha256(src.read_bytes()).hexdigest()==h
 shutil.copyfile(src,target)
 assert hashlib.sha256(target.read_bytes()).hexdigest()==h
 print(f,target.stat().st_size)
print(out.name)
PY
```

### WSL Ubuntu 보정 함수 비교

```bash
python3 -I - <<'PY'
from pathlib import Path
import tempfile,subprocess,re
stub=r'''
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
typedef uint32_t u32;
typedef unsigned long ulong;
struct is_lib_isp {int func,object;};
struct cal_info {int data[4];};
#define FIMC_BUG(x) assert(!(x))
#define __nocfi
#define CALL_LIBOP(a,b,...) result
#define dbg_lib(...)
#define err_lib(...) snprintf(msg,sizeof(msg),__VA_ARGS__)
#define minfo_lib(fmt,id,v) snprintf(ver,sizeof(ver),"%s",v)
static int result;
static char msg[80],ver[40];
'''
test=r'''
int main(void) {
 struct is_lib_isp obj={1,1};
 struct cal_info info={0};
 unsigned char buf[64]; memset(buf,'A',sizeof(buf));
 result=-EIO;
 assert(is_lib_isp_load_cal_data(&obj,0,(ulong)buf)==-EIO);
#if PRE
 assert(!strcmp(msg,"apply_tune_set fail (-5)"));
 assert(is_lib_isp_get_cal_data(&obj,0,&info,0)==-EIO && !strcmp(msg,"apply_tune_set fail (-5)"));
 puts("prior mislabeled both calibration failures");
#else
 assert(!strcmp(msg,"load_cal_data fail (-5)") && !strcmp(ver,"AAAAAAAAAAA"));
 assert(is_lib_isp_get_cal_data(&obj,0,&info,0)==-EIO && !strcmp(msg,"get_cal_data fail (-5)"));
 assert(is_lib_isp_load_cal_data(&obj,0,0)==-EINVAL);
 result=0;
 buf[32+2]=0;
 assert(!is_lib_isp_load_cal_data(&obj,0,(ulong)buf) && !strcmp(ver,"AA"));
 assert(!is_lib_isp_get_cal_data(&obj,0,&info,0));
 puts("calibration reporting PASS");
#endif
}
'''
cam=Path('drivers/media/platform/exynos/camera')
patch=Path('tools/boot-stabilization/isp-cal-status.patch').resolve()
with tempfile.TemporaryDirectory() as d:
 root=Path(d)
 for prof in ['ov5647-xchoe938','dvs-e3ow9qpc']:
  src=Path('/tmp/e850-mcsc-CN5ku9PL')/prof/cam
  name=cam/'interface/is-interface-ddk.c'
  target=root/prof/name
  target.parent.mkdir(parents=True)
  target.write_bytes((src/'interface/is-interface-ddk.c').read_bytes())
  size=re.search(r'#define\s+IS_CAL_VER_SIZE\s+\((\d+)\)',(src/'include/is-binary.h').read_text())[1]
  assert size=='12'
  for pre in (1,0):
   if not pre:subprocess.run(['git','apply','--unidiff-zero',str(patch)],cwd=root/prof,check=True)
   s=target.read_text()
   body=s[s.index('int __nocfi is_lib_isp_load_cal_data('):s.index('int __nocfi is_lib_isp_sensor_info_mode_chg(')]
   code=stub+body+test
   exe=str(root/'test')
   subprocess.run(['cc','-x','c','-fsanitize=address,undefined','-fno-sanitize-recover=all','-ftrivial-auto-var-init=pattern','-no-pie','-DIS_CAL_VER_SIZE='+size,'-DPRE='+str(pre),'-o',exe,'-'],input=code.encode(),check=True)
   subprocess.run([exe],check=True)
PY
```

### WSL Ubuntu 최종 증분 빌드

```bash
set -euo pipefail
repo=$PWD
patchfile="$repo/tools/boot-stabilization/isp-cal-status.patch"
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
clang --version | head -1
umask 077
work=$(mktemp -d /tmp/e850-ispcals-XXXXXXXX)
echo "$work"
echo "49e03c9e2e642ed647dae9a37f9ca863b23749365a46eec0f7500f7b58304048  $patchfile"|sha256sum -c -
for profile in ov5647-xchoe938 dvs-e3ow9qpc; do
 base="$HOME/soc-project/linux510-out-base/r3-residual-$profile"
 cam=drivers/media/platform/exynos/camera
 old="/tmp/e850-mcsc-CN5ku9PL/$profile/$cam"
 root="$work/$profile"
 new="$root/$cam"
 test ! -e "$root"
 mkdir -p "$new"
  echo "cf42fcb3d991253def8a4cd0317598c2c722998400c42828799da86c07bf4fb9  $old/interface/is-interface-ddk.c" | sha256sum -c -
 cp -a "/tmp/e850-mcsc-CN5ku9PL/$profile/build" "$root/build"
 cp -a "$old/." "$new/"
 test ! -L "$new/interface/is-interface-ddk.c"
 test -z "$(find "$new" -name '*.cmd' -type l -print -quit)"
 find "$new" -type f -name '*.cmd' -exec sed -i "s|$old/|$new/|g;s|$old |$new |g" {} +
 (cd "$root"; git apply --unidiff-zero --check "$patchfile"; git apply --unidiff-zero "$patchfile"; if git apply --unidiff-zero --check "$patchfile" 2>/dev/null; then exit 1; fi)
 make -C "$base/vendor-src" O="$root/build" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$root/build.log" 2>&1 || { tail -15 "$root/build.log" |cut -c1-230; exit 1; }
 grep -E 'is-interface-ddk.o|warning:|error:' "$root/build.log"|cut -c1-160
 grep -Fq '/is-interface-ddk.o' "$root/build.log"
 if grep -E 'warning:|error:' "$root/build.log";then exit 1;fi
 cmp "$base/build/.config" "$root/build/.config"
 cmp "$base/build/Module.symvers" "$root/build/Module.symvers"
 cmp "$base/build/include/config/kernel.release" "$root/build/include/config/kernel.release"
 llvm-strip --strip-debug -o "$root/fimc-is.ko" "$new/fimc-is.ko"
 for ko in "$new/fimc-is.ko" "$root/fimc-is.ko"; do
  for field in name vermagic depends softdep firmware parm signer sig_id sig_key sig_hashalgo; do
   test "$(modinfo -F "$field" "$old/fimc-is.ko")" = "$(modinfo -F "$field" "$ko")"
  done
  modprobe --dump-modversions "$old/fimc-is.ko" | sort > "$root/previous.crc"
  modprobe --dump-modversions "$ko" | sort > "$root/next.crc"
  cmp "$root/previous.crc" "$root/next.crc"
  test "$(wc -l < "$root/next.crc")" = 309
 done
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$old/Module.symvers" | sort > "$root/old.export"
 awk '$3 ~ /\/fimc-is$/ {print $1,$2,$4,$5}' "$new/Module.symvers" | sort > "$root/new.export"
 cmp "$root/old.export" "$root/new.export"
 test "$(wc -l < "$root/new.export")" = 52
 sha256sum "$root/build.log" "$new/fimc-is.ko" "$root/fimc-is.ko"
 echo "$profile ABI PASS"
done
```

### WSL Ubuntu 최종 후보 보존

```bash
python3 -I - <<'PY'
import os,tempfile,hashlib,shutil
from pathlib import Path
os.umask(0o077)
p=Path.home()/'.local/share/e850-evidence'
assert p.resolve(strict=True)==p and p.stat().st_uid==os.getuid() and p.stat().st_mode&0o077==0
out=Path(tempfile.mkdtemp(prefix='e850-inactive-ispcal-',dir=p))
for f,h in [["ov5647-xchoe938/build.log","9eb5e356ea953176c7382a049b96cbfbbb8737be3c227cf064105ff1eaac2bd2"],["ov5647-xchoe938/fimc-is.ko","da1e9560e88027aedcd08ba33b06421176d723d8909851f483adbf716ddaae4a"],["dvs-e3ow9qpc/build.log","99a703ff1e5822a07125791bccd485cf8248eef17c86cbfb23cdf3d5d3c6e255"],["dvs-e3ow9qpc/fimc-is.ko","8cb42e3e7db6207bee69e551455d527b0d3c3f1e1aa30d80cc3d44129dc4f474"]]:
 src=Path('/tmp/e850-ispcals-QTUwxQWm')/f
 target=out/f
 target.parent.mkdir(exist_ok=True)
 assert src.resolve(strict=True)==src and hashlib.sha256(src.read_bytes()).hexdigest()==h
 shutil.copyfile(src,target)
 assert hashlib.sha256(target.read_bytes()).hexdigest()==h
 print(f,target.stat().st_size)
print(out.name)
PY
```

# OV5647 하드웨어 ISP 개발 재개

2026-12-16 23:20 KST. e1913d3 기준. [이전 결정과 공급처별 조사](20261216-isp-decision_KO.md), [실기기 노드](20261216-isp-ready_KO.md), [출력 표시기](20261216-nv12-view_KO.md)를 이어간다. 기존 앱은 그대로 사용한다.

- [튜닝 외부 구조](20261216-isp-pack_KO.md)의 920 B는 3AA·ISP 내부 보정값을 포함하지 않는다. DDK와 RTA 파일이 있어도 이 값과 실행 호환성은 별도다.
- 실험 순서는 커널과 사용자 프로그램 사이의 프레임 형식 확정, 적용 가능한 보정 데이터와 라이브러리 조합 검토, 복구 가능한 환경에서 실제 경로 검증이다. 기존 패닉을 낸 저장 영역 검색과 이미 통과한 RAW 수신 시험을 반복하지 않는다.
- 판정에는 처리 블록별 성공, 연속 프레임 번호와 정상 NV12 출력, 원격 화면에서의 컬러 및 움직임, 종료 후 자원 회수와 전력 상태 확인이 필요하다. 76°C 실험 중단과 실제 열 보호를 유지한다.

## 23:26 KST · 사용자 공간 프레임 형식 선택

[공식 Samsung SLSI N23 원본](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/tree/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23)의 hal3/exynos850/Android.mk가 고르는 EXYNOS850_META를 그대로 쓰면 학생 보드 커널과 맞지 않는다. 실제 부팅 모듈 4225e64c…와 전원 전 검사 후보 7f5273e8…의 각 빌드 직후 디버그 정보에서 14개 구조체의 크기와 필드 위치·크기 201항목을 대조했다. 두 모듈의 비교 결과는 같았다. 이 비교는 전체 DDK 호환성 증명이 아니다.

| 입력 | 전체 크기 | node_group 위치 | shot 위치 | magicNumber 위치 및 값 |
|---|---:|---:|---:|---|
| v8_20_0 / N23 exynos3830 | 51160 | 88 | 2872 | 51152 · 0x92345678 |
| N23 exynos850 | 51104 | 84 | 2864 | 51096 · 0x34567892 |

- exynos850 대조 시 누락·추가 필드를 포함한 차이 98개. exynos3830은 hwLls_mode와 hwlls_mode의 철자만 다르며 같은 위치 3888, 크기 8이다. is-device-ischain.c에서 magicNumber를 검사하므로 상수만 교체해도 위치가 다르면 거부된다. 이 문제는 향후 이식 시 예상 오류다. 과거 실기기 패닉의 원인으로 판정하지 않았다.
- DDK와 RTA의 원본 해시는 [기존 파일](20261216-isp-runtime_KO.md)과 일치한다. 비교한 4개 상수의 리틀엔디언 원문은 두 파일에서 모두 0건이다. 파일 내부 형식을 단정하지 않는다. 다른 모델의 펌웨어는 사용하지 않는다.
- WSL Ubuntu에서 git, gcc-aarch64-linux-gnu, dwarves(pahole), python3 사용. 아래는 실제 실험 경로다. 재현할 때는 공식 저장소를 git clone --bare --filter=blob:none 으로 받아 해당 커밋을 사용한다. 첫 명령의 임시 폴더를 이후 명령에 대입한다. 모듈은 [전면 단일 프로필](20261216-isp-front_KO.md)과 [전원 전 검사](20261216-isp-ready_KO.md)의 strip 전 ELF다. Android 종속 헤더는 include guard로 생략하고 메타데이터 선언만 사용했다. Samsung Electronics의 원본 헤더는 GPL-2.0 또는 Apache-2.0 이중 라이선스이며 원본 표기를 유지한다.

### 프레임 처리 원본 확보

WSL Ubuntu · SHA256 `e52dc21441f7989bd676bb64487c6d3b88834f68ae38b488761901a482e26ccb`

```bash
set -eu
cd /tmp/e850-reference-3vsi871c/platform_vendor_samsung_slsi; r=11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb:exynos/camera/N23;
d=$(mktemp -d /tmp/e850-ov-abi-XXXXXXXX)
echo "$d"
for f in hal3/exynos850/ExynosCameraConfig.h core/src/9xxx/{fimc-is-metadata_exynos850.h,ExynosCameraFrameFactoryPreview.cpp,ExynosCameraSizeControl.cpp} core/src/common_v2/ExynosCameraUtils.cpp; do
 git show "$r/$f" > "$d/${f##*/}"
done
cd "$d"
sha256sum *
```

### Android 빌드 선택과 3830 헤더 확보

WSL Ubuntu · SHA256 `9b4489e49a7e860b7aa10d5e71badc4af9b7f5153890bdd12203c9d63fd69add`

```bash
set -eu
cd /tmp/e850-reference-3vsi871c/platform_vendor_samsung_slsi; r=11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb:exynos/camera/N23;
d=/tmp/e850-ov-abi-cBTys0Tg
for f in core/src/9xxx/{fimc-is-metadata.h,fimc-is-metadata_exynos3830.h,ExynosCameraFrameFactory.cpp,ExynosCameraParameters.cpp} core/src/common_v2/Pipes2/ExynosCameraPipe.cpp hal3/exynos850/Android.mk; do
 git show "$r/$f" > "$d/${f##*/}"
done
cd "$d"
grep -nE 'SHOT_MAGIC_NUMBER|#include.*metadata|EXYNOS.*(850|3830)|SOC.*(850|3830)' fimc-is-metadata{,_exynos3830}.h Android.mk |head -30; grep -n 'SHOT_MAGIC_NUMBER\|magicNumber' *.cpp|head -20
```

### AArch64용 구조체 크기와 위치 대조

WSL Ubuntu · SHA256 `f423c3a22c6e14de7263a7fd600dc82dab779616c521c0a1e313c9337b251083`

```bash
set -eu
cd /tmp/e850-ov-abi-cBTys0Tg
cat > layout.c <<'EOF'
#include <stdint.h>
#include <stdbool.h>
#include <linux/types.h>
#define EXYNOS_CAMERA_CONFIG_H__
#include HAL_HEADER
struct camera2_shot_ext abi;
const unsigned magic = SHOT_MAGIC_NUMBER;
EOF
for name in 3830 850; do
 aarch64-linux-gnu-gcc -g -O0 -DHAL_HEADER="\"fimc-is-metadata_exynos$name.h\"" -c layout.c -o "$name.o"
done
types=camera2_shot_ext,camera2_node_group,camera2_node,camera2_stream,camera2_shot,camera2_ctl,camera2_dm,camera2_uctl,camera2_aa_ctl,camera2_scaler_ctl,camera2_scaler_uctl,camera2_request_ctl,camera2_request_dm,camera2_sensor_ctl
for obj in 3830.o 850.o /tmp/e850-isp-front-i16d0uQH/ov5647-xchoe938/drivers/media/platform/exynos/camera/fimc-is.ko; do
 pahole -C "$types" "$obj" > "${obj##*/}.txt"
done
pahole -C "$types" /tmp/e850-isp-power-ZdNdhXcT/ov5647-xchoe938/drivers/media/platform/exynos/camera/fimc-is.ko > guard.txt
python3 -I - <<'PY'
import re
from pathlib import Path
def read(path):
 m={}
 for line in Path(path+'.txt').read_text().splitlines():
  if line.startswith('struct '): s=line.split()[1]
  v=re.search(r'\b(\w+)(?:\[\d+\])*;\s+/\*\s+(\d+)\s+(\d+)',line)
  if v:m[s+'.'+v[1]]=tuple(map(int,v.groups()[1:]))
  v=re.search(r'/\* size: (\d+),',line)
  if v:m[s]=int(v[1])
 assert sum('.' not in k for k in m)==14
 return m
kernel=read('fimc-is.ko')
assert kernel == read('guard')
for name in ['850.o','3830.o']:
 m=read(name)
 diffs=[(k,kernel.get(k),m.get(k)) for k in sorted(kernel.keys()|m.keys()) if kernel.get(k)!=m.get(k)]
 if name=='3830.o':
  m['camera2_uctl.hwLls_mode']=m.pop('camera2_uctl.hwlls_mode')
  assert m==kernel
 else:assert len(diffs)>0
 print(name,len(kernel),len(m),len(diffs),diffs[:8])
 print('size, node, shot, magic',m['camera2_shot_ext'],m['camera2_shot_ext.node_group'],m['camera2_shot_ext.shot'],m['camera2_shot_ext.shot'][0]+m['camera2_shot.magicNumber'][0])
PY
```

### 라이브러리 해시와 상수 직접 대조

WSL Ubuntu · SHA256 `5385f93f0559e738ad44926705665f194eec6e852ec78e5a5821bda553068938`

```bash
cd /tmp/e850-reference-3vsi871c/device_samsung_erd850
python3 -I - <<'PY'
import hashlib,subprocess
for name in ['is_lib.bin','is_rta.bin']:
 b=subprocess.check_output(['git','show','b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'+name])
 print(name,hashlib.sha256(b).hexdigest(),[(hex(v),b.count(v.to_bytes(4,'little'))) for v in (0x92345678,0x34567892,0x20192012,0x20192010)])
PY
```

두 Git 조회의 실제 실행문은 N23 뒤 세미콜론 다음에 공백 1개가 더 있었다. 문서에는 줄 끝 공백 제거 후의 해시를 기록했다. 원본 실행 해시는 각각 46d8f6e3a617abb408bdb88c6cff874c9e04d9f504448fcba4d1a4b787624af2, 2887e20006c646a675c4cd5d52c0e489af11d7a526bf99610d3fdbf25d3c4c7b이다.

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

## 23:30 KST · 프레임 전달부

[구현](../../tools/desktop/e850-isp-frame.c)과 [호출 규약](../../tools/desktop/e850-isp-frame.h)은 독립 라이브러리다. [N23 전면 설정](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/blob/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23/hal3/exynos850/ExynosCameraConfig.h)과 ExynosCameraFrameFactoryPreview.cpp의 단일 카메라 분기를 사용했다. SS1/VC0 → 31S(OTF), 31P → I0S(M2M), ISP → MCSC(OTF) → M0P. 커널의 31P와 M0P 처리와 is-groupmgr.c의 동적 cid 배정을 확인했다. 노드 번호에서 100을 뺀 vid를 쓴다. 이 보드용 출력은 is-video.c가 지원하는 단일 영상 평면 NV12이며 HAL 기본 NV21M과 다르다.

- 애플리케이션이 승인된 제어값과 시나리오를 담은 독립된 51200 B 평면을 준비한다. e850_31s가 출력 요청을 구성한다. 센서 RAW10과 31S 리더의 포맷 표기를 구분한다. 완료된 31S와 31P의 리더 인덱스, 요청 번호, 실제 프레임 번호 및 오류를 확인한 후 e850_i0s가 같은 메타데이터에 ISP 출력 요청을 설정한다. 31P 영상 307200 B와 함께 I0S로 전달할 때까지 소유권을 유지한다. e850_m0p의 반환 포인터는 M0P 재등록 전까지만 쓴다. 460800 B 영상만 [NV12 표시기](20261216-nv12-view_KO.md)에 넘긴다.
- 영상 메모리 확보와 큐 실행, 센서 제어값과 튜닝은 이 라이브러리가 제공하지 않는다. 중복 확인된 입력이나 합성 입력은 실측이 아니다. ASan/UBSan 48장 정상·오류 모의, AArch64 링크 통과. 샌드박스 내부의 LeakSanitizer ptrace 오류는 같은 검사를 WSL에서 실행해 해결했다. 실행 중인 카메라와 프리뷰에는 변경 없음.
- SHA256 C 4e566474def4b380c7a83c2729088c3d6c3b60c4a76efd0e8a8067d1187cbd76, 헤더 64b4c781b83805b8570e4648fa5a948387b4e55087a1101bac0eadf0d41620ff, AArch64 라이브러리 0569669ac47158d038364419fc88297b5877836fdc3b5ba81f953cd6fb7e76b4.

### 프레임 전달부 빌드와 합성 시험

WSL Ubuntu · SHA256 `5085aa0f460de0b92dc03f7c95413bbaff92ee12f400baaf1651b2cf54a506ee`

```bash
set -eu
d=/tmp/e850-ov-abi-cBTys0Tg
cd tools/desktop
echo "4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b  $d/fimc-is-metadata_exynos3830.h" | sha256sum -c -
cat > "$d/frame.c" <<'EOF'
#include <assert.h>
#include <stdio.h>
#include "e850-isp-frame.c"
#include "e850-nv12.c"
static _Alignas(8) unsigned char ctrl[E850_META], capture[E850_META];
static uint8_t buf[E850_NV12], rgb[E850_BA81 * 3];
int main(void) {
    Shot *s = (void *)ctrl;
    Stream *m = (void *)capture;
    const uint8_t *p = NULL;
    struct e850_capture cap = {capture, sizeof capture, buf, E850_BA81,
                                V4L2_PIX_FMT_SBGGR8, 640, 4, 0};
    assert(e850_31s(ctrl, 51160, 1, V4L2_PIX_FMT_SBGGR12) == -EINVAL);
    assert(e850_31s(ctrl, E850_META, 0, V4L2_PIX_FMT_SBGGR12) == -EINVAL);
    for (unsigned i=1; i<=48; ++i) {
        memset(ctrl, 0, E850_META);
        memset(capture, 0, E850_META);
        s->setfile = 3;
        assert(!e850_31s(ctrl, E850_META, i, V4L2_PIX_FMT_SBGGR12));
        assert(s->node_group.capture[0].vid==22 && s->node_group.leader.vid==20);
        s->shot.dm.request.frameCount = i+91;
        cap.format=V4L2_PIX_FMT_SBGGR8; cap.used=E850_BA81;
        m->rcount=i; m->fcount=i+91; m->findex=4; m->fvalid=1;
        memcpy(m->output_crop_region,vga,sizeof(vga));
        assert(e850_i0s(ctrl,E850_META,&cap,i+1,0)==-EBADMSG);
        assert(e850_i0s(ctrl,E850_META,&cap,i,V4L2_BUF_FLAG_ERROR)==-EIO);
        assert(!e850_i0s(ctrl,E850_META,&cap,i,0));
        assert(s->node_group.capture[0].vid==70 && s->node_group.leader.vid==30);
        assert(s->setfile==3 && s->shot.ctl.request.frameCount==i);
        assert(e850_i0s(ctrl,E850_META,&cap,i,0)==-EPROTO);
        cap.format=V4L2_PIX_FMT_NV12; cap.used=E850_NV12;
        m->findex=cap.leader_index=2;
        memset(buf,i+20,E850_BA81);
        memset(buf+E850_BA81,128,E850_BA81/2);
#define FINISH() e850_m0p(ctrl,E850_META,&cap,i,i+91,0,&p)
        assert(!FINISH() && p==buf);
        assert(!e850_nv12_rgb(p,E850_NV12,rgb,sizeof rgb,640,480,0));
        assert(rgb[0]==i+20 && rgb[sizeof rgb-1]==i+20);
#define BAD(field,value,err) do { __typeof__(field) old=(field); (field)=(value); p=buf; assert(FINISH()==-(err) && !p); (field)=old; } while (0)
        BAD(cap.flags,V4L2_BUF_FLAG_ERROR,EIO);
        BAD(s->invalid,1,EIO);
        BAD(cap.used,E850_NV12-1,EINVAL);
        BAD(cap.stride,672,EINVAL);
        BAD(cap.format,V4L2_PIX_FMT_NV21,EINVAL);
        BAD(cap.meta_size,51199,EINVAL);
        BAD(s->shot.magicNumber,0x34567892,EPROTO);
        BAD(m->fvalid,0,EBADMSG);
        BAD(m->findex,3,EBADMSG);
        BAD(m->rcount,i+1,EBADMSG);
        BAD(m->fcount,i+90,EBADMSG);
        BAD(m->output_crop_region[2],638,EBADMSG);
        cap.leader_index=4;
    }
    puts("HOST_SYNTHETIC_OK 48");
}
EOF
gcc -I. -I"$d" -std=gnu11 -Wall -Wextra -Werror -O1 -fsanitize=address,undefined -no-pie "$d/frame.c" -o "$d/test"
"$d/test"
aarch64-linux-gnu-gcc -I"$d" -std=gnu11 -Wall -Wextra -Werror -O2 -fPIC -shared -Wl,-z,defs,-z,relro,-z,now e850-isp-frame.c e850-nv12.c -o "$d/libe850-isp.so"
file "$d/libe850-isp.so"
sha256sum e850-isp-frame.[ch] e850-nv12.c "$d/libe850-isp.so"
```

### 기존 SSH로 영상 노드와 메모리 장치 권한 조회

WSL Ubuntu · SHA256 `510409a43aa9fe5107f22693613cb7817e2a69ee4fc1653ecbaf5bc685f53e56`

```bash
python3 -I - send <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
import sys,re
cmd=r'''set -eu
export LC_ALL=C
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id | sha256sum | cut -d' ' -f1)" = 31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819
for f in /sys/class/thermal/thermal_zone*/temp; do
 t=$(cat "$f"); test "$t" -lt 76000; test "$t" -gt 0
done
for n in 101 120 122 130 160 170 214; do
 f=/sys/class/video4linux/video$n
 if test -c /dev/video$n && test -r "$f/name"; then
   printf 'VIDEO %s %s ' "$n" "$(cat "$f/name")"
   if test -r /dev/video$n && test -w /dev/video$n; then echo RW; else echo LIMITED; fi
 else echo "VIDEO $n missing"; fi
done
for f in /dev/dma_heap/system /dev/dma_heap/linux,cma /dev/ion; do
 if test -c "$f" && test -r "$f" && test -w "$f"; then echo "ALLOC $f RW"; else echo "ALLOC $f unavailable"; fi
done
echo DONE'''
def parse(raw):
 rows=raw.decode('ascii').splitlines()
 if len(rows)!=11 or rows[-1]!='DONE':raise ValueError('incomplete')
 for n,row in zip([101,120,122,130,160,170,214],rows):
  if not re.fullmatch(f'VIDEO {n} (missing|[a-zA-Z0-9_.:-]+ (RW|LIMITED))',row):raise ValueError('node name')
 for n,row in zip(['system','linux,cma','ion'],rows[7:10]):
  if row not in ['ALLOC /dev/'+('dma_heap/' if n!='ion' else '')+n+' '+mode for mode in ('RW','unavailable')]:raise ValueError('heap')
 return rows
sample=(''.join('VIDEO %d missing\n'%n for n in [101,120,122,130,160,170,214])+'ALLOC /dev/dma_heap/system RW\nALLOC /dev/dma_heap/linux,cma unavailable\nALLOC /dev/ion unavailable\nDONE\n').encode()
assert len(parse(sample))==11
for bad in (sample[:-6],sample.replace(b'122',b'123'),sample.replace(b' RW',b' invalid')):
 try:parse(bad)
 except ValueError:continue
 raise RuntimeError
s.run(['dash','-n'],input=cmd.encode(),check=True)
if sys.argv[1]=='send':
 b=ssh(cmd)
 fd,path=tempfile.mkstemp(prefix='e850-isp-nodes-',dir=P.home()/'.local/share/e850-evidence',suffix='.txt')
 with os.fdopen(fd,'wb') as f:f.write(b)
 print(P(path).name,len(b),hashlib.sha256(b).hexdigest(),flush=True)
 print(*parse(b),sep='\n')
else:print('DRY_OK')
PY
```

### 23:30 KST · 실기기 조회 결과

1c247ce, SSH 정상 완료. 보드 부팅 해시 31208d08…에서 일반 계정으로 video120(31S), 122(31P), 130(I0S), 160(M0S), 170(M0P), 214(VC0) 노드 존재와 파일 읽기·쓰기 권한을 확인했다. open·QBUF·STREAMON은 실행하지 않았다. WSL 비공개 e850-isp-nodes-wcm9ygam.txt 304 B SHA256 2929982649ca92743690bd21e4ed3b5108f33480bfd1358e2eae822ca807cd2a. Library 연결 없음.

조회에서 video101이 없고 system, linux,cma, ion은 미사용 또는 권한 없음으로 나왔다. 이 항목을 보드 결함으로 판정하면 안 된다. is-video.h에서 SS0의 vid가 1이므로 **SS1은 video102**다. 기존 [카메라 서비스](../../tools/desktop/e850-camera.py)의 capture_session은 video102와 video214 및 **/dev/dma_heap/system-uncached**를 사용했다. 그 근거를 재사용한다. 이번 조회는 해당 할당기의 일반 계정 권한을 측정하지 않았다. 별도 권한 완화 없이 기존 서비스의 버퍼 할당 방식을 유지한다.

## 23:34 KST · 공식 제품이 선택하는 HAL 확인

[제품 설정](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850/-/blob/b15a82a94da414496f2ff2d283e368f9d4c008bd/full_erd3830_t.mk) → TARGET_SOC=s5e3830 → [N23 최상위 분기](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/blob/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23/hal3/Android.mk) → exynos3830/Android.mk → USE_CAMERA_EXYNOS3830_META. 앞서 비교한 exynos850 폴더는 이 제품에서 선택되지 않는다. 공식 제품 빌드의 결함으로 해석하지 않는다. 선택된 exynos3830 설정도 SS1, 31S, OTF → M2M → OTF, 3AP의 SBGGR8은 같다. [BoardConfig.mk](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850/-/blob/b15a82a94da414496f2ff2d283e368f9d4c008bd/BoardConfig.mk#L166-172)는 전면 S5K4H5YC, 후면 S5KGM1SP와 비활성 보조 S5K5E9다. 파일이 같은 후면 두 예시를 OV5647용 공통 기본값으로 쓸 근거가 없다.

SS1이 리더이고 31S는 OTF 자식이다. SS1의 촬영 메타데이터가 is_devicemgr_shot_callback에서 자식으로 전달된다. 31S 자체에 별도 원본 영상을 DMA로 주입하지 않는다. I0S는 31P 영상과 완료된 원본 메타데이터를 가져간다. 커널 is_video_buffer_queue에서 같은 인덱스의 주소 변경을 거부할 수 있어 매핑을 고정한다. ISP는 STREAMON 뒤에 QBUF를 받는다. Linux 기본 캡처 예제 순서를 그대로 적용하지 않는다.

### 보드 설정과 N23 프로필 비교

WSL Ubuntu · SHA256 `b48f266469e00dfd91cf4043d5c6fdb2d396d68cbdfa670e841f4ef388e67adc`

```bash
set -eu
cd /tmp/e850-reference-3vsi871c
d=/tmp/e850-ov-abi-cBTys0Tg
for f in BoardConfig.mk device.mk; do
 git -C device_samsung_erd850 show b15a82a94da414496f2ff2d283e368f9d4c008bd:"$f" > "$d/$f"
 grep -nEi 'TARGET_(SOC|BOARD_PLATFORM)|CAMERA|SETFILE' "$d/$f" |head -25
done
for f in Android.mk ExynosCameraConfig.h; do
 git -C platform_vendor_samsung_slsi show 11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb:exynos/camera/N23/hal3/exynos3830/"$f" > "$d/3830-$f"
done
cd "$d"
grep -nE 'EXYNOS3830_META|TARGET_(SOC|BOARD_PLATFORM)' 3830-Android.mk|head -10
grep -E '^#define (FRONT_CAMERA_(SINGLE_.*OTF|3AA_NUM|FLITE_NUM)|CAMERA_3AP_BAYER_FORMAT|CAMERA_FLITE_BAYER_FORMAT |USE_PAF|FRONT_0_CAMERA_FLITE_NUM|CAMERA_PACKED_BAYER_ENABLE)' 3830-ExynosCameraConfig.h|head -21
sha256sum 3830-* BoardConfig.mk device.mk
```

### 선택되는 HAL 및 사용자 영역의 평면 구성 확인

WSL Ubuntu · SHA256 `b5cb2b2db70f0400b04fe3dfcc3ef8aad0ae658201255814a93916cb61863868`

```bash
set -eu
cd /tmp/e850-reference-3vsi871c
d=/tmp/e850-ov-abi-cBTys0Tg
for f in BootConfig.mk full_erd3830_t.mk; do
 git -C device_samsung_erd850 show b15a82a94da414496f2ff2d283e368f9d4c008bd:"$f" > "$d/$f"
done
for f in hal3/Android.mk core/src/common_v2/ExynosCameraNode.cpp; do
 git -C platform_vendor_samsung_slsi show 11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb:exynos/camera/N23/"$f" > "$d/top-${f##*/}"
done
cd "$d"
grep -E '(TARGET_SOC|TARGET_BOARD_PLATFORM|3830|850|include.*mk)' top-Android.mk BootConfig.mk full_erd3830_t.mk |head -25
grep -nE 'QBUF|bytesused|planes\[i\].length|m_v4l2Buffer' top-ExynosCameraNode.cpp |head -12
```

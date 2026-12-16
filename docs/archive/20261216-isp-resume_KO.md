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

## 23:39 KST · DMA-BUF와 I0S의 소유권

d424f58 이후 [전달부](../../tools/desktop/e850-isp-frame.c)의 e850_submit_isp는 31P 영상과 SS1 원본 제어 메타데이터를 같은 I0S 인덱스에 고정한다. 큐에는 307200 B와 51200 B의 두 DMA-BUF를 제출한다. QBUF 오류는 소유권을 풀지 않고 그대로 반환한다. e850_finish_isp는 먼저 돌아온 다른 인덱스를 보존하고 일치하는 M0P를 찾은 뒤에만 NV12 포인터를 빌려준다. 호출자는 nonblocking fd, 시간 제한, 종료 정리와 열 보호를 담당한다. 현재 운용 서비스에는 연결하지 않았다.

- 커널 videobuf2-v4l2.c는 OUTPUT과 CAPTURE의 bytesused 처리가 다르다. 해당 PABLO 소스에 vb2_set_plane_payload 호출이 없어 CAPTURE의 0을 곧바로 실패로 처리하지 않는다. 호출자는 QUERYBUF로 확인한 유효 영상 길이와 실제 매핑 범위를 보장해야 한다. 0 외의 충돌하는 길이, 프레임 상태·범위·번호 오류는 계속 거부한다.
- WSL에서 합성 슬롯 두 개와 ioctl 대역으로 역순 반환, QBUF 오류와 재제출 거부, EAGAIN 보존, V4L2_BUF_FLAG_ERROR, fd 불일치, 범위 밖 인덱스, 중복 fd, 잘못된 요청 번호를 시험했다. 첫 모의 실행에서는 정적 카운터의 외부 변경을 컴파일러가 보지 못해 실패했다. 대역의 관찰값만 volatile로 바꾼 뒤 UBSan -O0/1/2와 ASan+UBSan -O1 통과. 실제 ioctl 시험은 미수행이다.
- SHA256 C ef72f1ed11a4886aac317ccb16838bc5b6b1ce8e0374aa4c9c8829eb1370a6ca, 헤더 f574b2a6c877a3d4ed26ffb1e9d962a7312683cec6ba4f682947846a2770b779, 70120 B AArch64 라이브러리 1d8619688305a8a515846aab1fc3cd24af9c3be5ab2244d5daf4bad2382ffc3e. 앞 절의 첫 버전 모의 시험은 1c247ce 소스에 해당한다.
- GitLab 공개 API에서 LinaroLtd/e850-96 프로젝트 4개 중 카메라·펌웨어 후보 이름 0개, erd850과 vendor/samsung_slsi의 공개 포크 각각 0개. 비공개 배포 여부는 미상.

### 다른 공개 그룹과 포크 경로

WSL Ubuntu · SHA256 `92691959ef6a21ca3c919009e103ba1a13c7b84ef36b88212b417ca97db845d0`

```bash
python3 -I - <<'PY'
import urllib.parse, urllib.request,json
def query(kind,p,s):
 u='https://gitlab.com/api/v4/'+kind+'/'+urllib.parse.quote(p,safe='')+'/'+s
 try:
  with urllib.request.urlopen(u,timeout=15) as f:
   data=json.load(f)
   print(p,len(data),'next',f.getheader('x-next-page',''))
   if kind=='groups':
    print([x['path'] for x in data if any(w in x['path'] for w in ('erd','cam','kernel','3830','firmware','slsi'))])
   else:
    print('public',sum(x['visibility']=='public' for x in data))
    for i,x in enumerate(data):
     if x['visibility']!='public':continue
     path='firmware/camera' if p.endswith('erd850') else 'exynos/camera/N23/hal3'
     t='https://gitlab.com/api/v4/projects/'+str(x['id'])+'/repository/tree?per_page=100&path='+path
     try:
      with urllib.request.urlopen(t,timeout=12) as fp:
       print(i,[item['name'] for item in json.load(fp) if '5647' in item['name'].lower() or 'tuning' in item['name'].lower() or 'setfile' in item['name'].lower()])
     except OSError as e:print(i,type(e).__name__,getattr(e,'code',None))
 except OSError as e:print(p,type(e).__name__,getattr(e,'code',None))
query('groups','LinaroLtd/e850-96','projects?include_subgroups=true&per_page=100')
for r in ('device/samsung/erd850','platform/vendor/samsung_slsi'):
 query('projects','Linaro/96boards/e850-96/'+r,'forks?per_page=100')
PY
```

### DMA-BUF 큐 모의와 교차 빌드

WSL Ubuntu · SHA256 `7a62c6bd2ac177dc53407a199de3527c1fb928a2ff0707cfb8d45abc2d36694a`

```bash
set -eu
d=/tmp/e850-ov-abi-cBTys0Tg
cd tools/desktop
echo "4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b  $d/fimc-is-metadata_exynos3830.h" | sha256sum -c -
cat > "$d/dma.c" <<'EOF'
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include "e850-isp-frame.c"
#include "e850-nv12.c"
static struct e850_isp_slot slots[2];
static struct e850_capture cap[2];
static _Alignas(8) unsigned char shot[2][E850_META], meta[2][E850_META];
static uint8_t image[2][E850_NV12],rgb[E850_BA81*3];
static volatile unsigned returned, queued, fault;
int __wrap_ioctl(int fd, unsigned long op, ...) {
    va_list args;
    va_start(args,op);
    struct v4l2_buffer *b=va_arg(args,struct v4l2_buffer *);
    va_end(args);
    assert(fd==55 && b->length==2 && b->memory==V4L2_MEMORY_DMABUF);
    assert(b->type==V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE);
    struct v4l2_plane *p=b->m.planes;
    if (op==VIDIOC_QBUF) {
        assert(b->index==queued && queued<2);
        assert(p[0].m.fd==slots[queued].image_fd && p[1].m.fd==slots[queued].shot_fd);
        assert(p[0].length==307200 && p[1].length==51200);
        assert(p[0].bytesused==307200 && p[1].bytesused==51200);
        assert(!p[0].data_offset && !p[1].data_offset);
        if (fault==1) {errno=EIO;return -1;}
        queued++;
        return 0;
    }
    assert(op==VIDIOC_DQBUF && returned<2);
    if (fault==2) {errno=EAGAIN;return -1;}
    unsigned i=1-returned++;
    b->index=i;
    p[0].m.fd=slots[i].image_fd; p[1].m.fd=slots[i].shot_fd;
    if (fault==3)b->flags=V4L2_BUF_FLAG_ERROR;
    if (fault==4)p[1].m.fd++;
    if (fault==5)b->index=2;
    return 0;
}
static void init(unsigned i) {
    memset(shot[i],0,E850_META);
    slots[i]=(struct e850_isp_slot){10+2*i,11+2*i,image[i],shot[i],E850_META,0,0,0};
    cap[i]=(struct e850_capture){meta[i],E850_META,image[i],E850_BA81,V4L2_PIX_FMT_SBGGR8,640,i,0,0};
    Shot *s=(void *)shot[i];
    s->setfile=3;
    assert(!e850_31s(s,E850_META,i+10,V4L2_PIX_FMT_SBGGR12));
    s->shot.dm.request.frameCount=i+100;
    Stream *m=(void *)meta[i];
    m->fvalid=1; m->fcount=i+100; m->rcount=i+10; m->findex=i;
    memcpy(m->output_crop_region,vga,sizeof(vga));
}
#define SUB(i) e850_submit_isp(55,slots,2,i,&cap[i],10+i,0)
#define END(i) e850_finish_isp(55,slots,2,&cap[i],&p)
int main(void) {
    const uint8_t *p=NULL;
    for (unsigned test=0;test<8;test++) {
        queued=returned=0; fault=test;
        init(0);init(1);
        if(test==1){assert(SUB(0)==-EIO && SUB(0)==-EBUSY && !queued);continue;}
        if(test==6){slots[1].shot_fd=slots[0].image_fd;assert(SUB(0)==-EINVAL && !queued);continue;}
        for(unsigned i=0;i<2;i++) {
            cap[i].bytesused=307199;
            assert(SUB(i)==-EINVAL);
            cap[i].bytesused=i?307200:0;
            assert(!SUB(i) && SUB(i)==-EBUSY);
            Shot *s=(void *)shot[i];
            assert(s->node_group.capture[0].vid==70 && s->setfile==3);
            cap[i].format=V4L2_PIX_FMT_NV12;
            cap[i].used=E850_NV12;
            cap[i].bytesused=i?E850_NV12:0;
        }
        if(test==2){assert(END(0)==-EAGAIN && !p && !returned);fault=0;}
        if(test==3){assert(END(0)==-EIO && !p);continue;}
        if(test==4 || test==5){assert(END(0)==-EPROTO && !p);continue;}
        if(test==7){((Stream *)(void *)meta[0])->rcount++;assert(END(0)==-EBADMSG && !p);continue;}
        for(unsigned i=0;i<2;i++) {
            assert(!END(i) && p==image[i] && returned==2);
            assert(!e850_nv12_rgb(p,E850_NV12,rgb,sizeof rgb,640,480,0));
            assert(END(i)==-EPROTO && !p);
        }
    }
    puts("HOST_MOCK_DMABUF_OK 8");
}
EOF
gcc -I. -I"$d" -std=gnu11 -Wall -Wextra -Werror -O1 -fsanitize=address,undefined -no-pie -Wl,--wrap=ioctl "$d/dma.c" -o "$d/dma"
"$d/dma"
aarch64-linux-gnu-gcc -I"$d" -std=gnu11 -Wall -Wextra -Werror -O2 -fPIC -shared -Wl,-z,defs,-z,relro,-z,now e850-isp-frame.c e850-nv12.c -o "$d/libe850-isp-dma.so"
aarch64-linux-gnu-nm -D "$d/libe850-isp-dma.so" |grep ' e850_'
sha256sum e850-isp-frame.[ch] "$d/libe850-isp-dma.so"
```

### 보드 일반 계정의 AArch64 라이브러리와 메타데이터 할당 시험

WSL Ubuntu · SHA256 `54d931d57194c07a0c03643c3e2f6cf5c155ea21ff9ce10536e9743ce9009cf7`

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
 if r.returncode or r.stderr:
  import re
  print('SSH_STOP',r.returncode,len(r.stderr),re.findall(rb'line (\d+),',r.stderr),re.findall(rb'([A-Za-z]+Error):',r.stderr))
  raise RuntimeError('target stop')
 return r.stdout
import sys,shlex
lib=P('/tmp/e850-ov-abi-cBTys0Tg/libe850-isp-dma.so').read_bytes()
digest='1d8619688305a8a515846aab1fc3cd24af9c3be5ab2244d5daf4bad2382ffc3e'
assert len(lib)==70120 and hashlib.sha256(lib).hexdigest()==digest
target=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()=='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
assert P('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status').read_text().strip()=='suspended'
assert P('/dev/video102').is_char_device()
base=P('/run/user')/str(os.getuid())
st=base.stat()
assert st.st_uid==os.getuid() and stat.S_ISDIR(st.st_mode) and st.st_mode&0o077==0
assert os.statvfs(base).f_bavail*os.statvfs(base).f_frsize>8388608
blob=sys.stdin.buffer.read(70121)
assert len(blob)==70120 and hashlib.sha256(blob).hexdigest()=='LIB_SHA'
heap=P('/dev/dma_heap/system-uncached')
assert heap.is_char_device()
rw=os.access(heap,os.R_OK|os.W_OK)
with tempfile.TemporaryDirectory(dir=base) as tmp,ExitStack() as stack:
 path=P(tmp)/'frame.so'
 with path.open('xb') as fh:assert fh.write(blob)==len(blob)
 assert hashlib.sha256(path.read_bytes()).hexdigest()=='LIB_SHA'
 a=c.CDLL(str(path))
 if rw:
  hf=os.open(heap,os.O_CLOEXEC|os.O_RDWR|os.O_NOFOLLOW)
  stack.callback(os.close,hf)
 def buf(size):
  fd=-1
  if rw:
   req=bytearray(struct.pack('<QIIQ',(size+4095)&~4095,0,os.O_CLOEXEC|os.O_RDWR,0))
   fcntl.ioctl(hf,0xc0184800,req)
   fd=struct.unpack_from('<I',req,8)[0]
   stack.callback(os.close,fd)
  return stack.enter_context(mmap.mmap(fd,size))
 def addr(b):return c.addressof(c.c_char.from_buffer(b))
 ctrl=buf(51200)
 ctrl[:]=bytes(51200)
 u,p,n=c.c_uint32,c.c_void_p,c.c_size_t
 a.e850_31s.argtypes=[p,n,u,u]
 assert a.e850_31s(addr(ctrl),51200,9,int.from_bytes(b'BG12','little'))==0
 def word(pos):return struct.unpack_from('<I',ctrl,pos)[0]
 assert [word(j) for j in (88,136,3588,51152)]==[20,22,9,0x92345678]
 assert a.e850_31s(addr(ctrl),51199,10,int.from_bytes(b'BG12','little'))==-22
 assert thermal()<76000
assert not P(tmp).exists()
assert P('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status').read_text().strip()=='suspended'
print(json.dumps(dict(abi='AArch64',ss1=True,heap_rw=rw,backing='DMA_BUF' if rw else 'anonymous',before=start,after=thermal(),cleanup=True)))'''.replace('LIB_SHA',digest)
compile(target,'arm','exec')
if sys.argv[1]=='send':
 result=ssh('python3 -I -c '+shlex.quote(target),lib)
 fd,path=tempfile.mkstemp(prefix='e850-isp-arm-',dir=P.home()/'.local/share/e850-evidence',suffix='.json')
 with os.fdopen(fd,'wb') as f:f.write(result)
 data=json.loads(result)
 assert data['abi']=='AArch64' and data['cleanup'] and data['ss1'] and data['backing']==('DMA_BUF' if data['heap_rw'] else 'anonymous')
 print(P(path).name,len(result),hashlib.sha256(result).hexdigest(),data)
else:print('DRY_OK',len(target))
PY
```

### 23:39 KST · 첫 실행 중단 원인

9951e18에서 SSH 종료 1, stderr 324 B, 대상 21행의 base.stat()에서 FileNotFoundError. boot, TMU, 저장소, ISP suspended 및 video102 존재 확인 후 /run/user/UID가 없었다. 라이브러리를 저장하거나 할당기를 열기 전이다. [기존 Xfce](../../tools/desktop/e850-xfce.py)와 실제 NV12 시험에서 사용한 systemd 전용 경로로 수정한다. 현재 계정 0700과 심볼릭 링크가 아닌 디렉터리임을 확인한다. 수정된 전체 명령 SHA256 7ae66bb6ef6abf46b29cb31dacae125bca88ead2119d007d11b23ad6af65b114.

### 기존 Xfce 런타임으로 임시 경로 수정

WSL Ubuntu · SHA256 `56f772be7e1fdfc94650f4459edaeb1feeb8a2f9d4cba775f39d6c1e7fea200c`

```bash
python3 -I - <<'PY'
import hashlib,pathlib
t=pathlib.Path('docs/archive/20261216-isp-resume_KO.md').read_text().split('### 보드 일반 계정의 AArch64 라이브러리와 메타데이터 할당 시험\n')[1].split('```bash\n',1)[1].split('\n```',1)[0]
assert hashlib.sha256((t+'\n').encode()).hexdigest()=='54d931d57194c07a0c03643c3e2f6cf5c155ea21ff9ce10536e9743ce9009cf7'
t=t.replace("base=P('/run/user')/str(os.getuid())\nst=base.stat()","import pwd\nbase=P('/run/e850-desktop-'+pwd.getpwuid(os.getuid()).pw_name)\nst=base.lstat()").replace('st.st_mode&0o077==0','stat.S_IMODE(st.st_mode)==0o700')
assert hashlib.sha256((t+'\n').encode()).hexdigest()=='7ae66bb6ef6abf46b29cb31dacae125bca88ead2119d007d11b23ad6af65b114'
import subprocess
subprocess.run(['bash','-eu'],input=t+'\n',text=True,check=True)
PY
```

### 23:40 KST · ARM64 일반 사용자 실행 결과

55aa01b에서 libe850-isp-dma.so를 보드 임시 디렉터리에 생성하고 해시를 다시 대조했다. CPU가 e850_31s를 실행해 리더와 캡처 vid, 요청 번호, magic 위치 및 짧은 메타데이터 거부를 확인했다. video102 존재. 일반 계정에 system-uncached RW가 없어 anonymous 메모리를 사용했다. 46→45°C, ISP 절전 유지, 임시 폴더 제거 확인. WSL 비공개 e850-isp-arm-aaidbo91.json 124 B SHA256 786a0414e348c5cb7b9d6f1d48fc5d87d0186a510ca0362fc3b7cd0a44f1eeb1. Library 미연결. 다음은 기존 카메라 생산자 계정에서 실제 세 물리 할당 크기를 따로 검증한다. 일반 사용자에게 장치 권한을 추가하지 않는다.

### 할당 형식과 거부 조건 모의

WSL Ubuntu · SHA256 `635e3823c8102ecd65cf6c5fc6475ccfe59a3d979c92d9e0cf8ab2d8f8c24dcb`

```bash
python3 -I - <<'PY'
import os,fcntl,struct
from unittest.mock import patch
code="import fcntl as f,os,mmap,struct as s;h=os.open(\"/dev/dma_heap/system-uncached\",os.O_RDWR|os.O_NOFOLLOW);a=[51200,307200,460800];d=[s.unpack(\"QIIQ\",f.ioctl(h,0xc0184800,s.pack(\"QIIQ\",(n+4095)&~4095,0,os.O_RDWR|os.O_CLOEXEC,0)))[1] for n in a];os.close(h);assert len(set(d))==3;b=[mmap.mmap(i,n) for i,n in zip(d,a)];[os.close(i) for i in d];[s.pack_into(\"I\",m,len(m)-4,len(m)) for m in b];assert [s.unpack_from(\"I\",m,len(m)-4)[0] for m in b]==a;[m.close() for m in b];print(\"OBS=DMA3_OK\")"
def alloc(h,op,data):
 n,fd,flags,mode=struct.unpack("QIIQ",data)
 assert h>=0 and op==0xc0184800 and flags==os.O_CLOEXEC|os.O_RDWR and fd==mode==0
 assert n in (53248,307200,462848)
 fd=os.memfd_create('test')
 os.ftruncate(fd,n)
 return struct.pack("QIIQ",n,fd,flags,mode)
for mock in (alloc,PermissionError()):
 h=os.open('/dev/null',os.O_RDWR)
 with patch('os.open',return_value=h),patch('fcntl.ioctl',side_effect=mock):
  try:exec(code,{})
  except PermissionError:
   assert mock!=alloc
   os.close(h)
   print('DENIED_STOP')
  else:assert mock==alloc
PY
```

### COM12에서 세 DMA-BUF 동시 할당과 해제

WSL Ubuntu · SHA256 `0e2e2419953777c808d017b774962fe9fc219b25e9f8c242435e25b9d9a8588f`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","for n in 14430000.exynos_is 14410000.is_sensor1;do test \"$(cat /sys/bus/platform/devices/$n/power/runtime_status)\" = suspended || exit 21; done;test \"$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs)\" = 1 && test \"$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)\" -gt 65536 || exit 22;echo OBS=CAM_IDLE","timeout 5 python3 -I -c 'import fcntl as f,os,mmap,struct as s;h=os.open(\"/dev/dma_heap/system-uncached\",os.O_RDWR|os.O_NOFOLLOW);a=[51200,307200,460800];d=[s.unpack(\"QIIQ\",f.ioctl(h,0xc0184800,s.pack(\"QIIQ\",(n+4095)&~4095,0,os.O_RDWR|os.O_CLOEXEC,0)))[1] for n in a];os.close(h);assert len(set(d))==3;b=[mmap.mmap(i,n) for i,n in zip(d,a)];[os.close(i) for i in d];[s.pack_into(\"I\",m,len(m)-4,len(m)) for m in b];assert [s.unpack_from(\"I\",m,len(m)-4)[0] for m in b]==a;[m.close() for m in b];print(\"OBS=DMA3_OK\")'","for n in 14430000.exynos_is 14410000.is_sensor1;do test \"$(cat /sys/bus/platform/devices/$n/power/runtime_status)\" = suspended || exit 21; done;echo OBS=CAM_IDLE_END","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if res['details']!=['THERMAL_OK','CAM_IDLE','DMA3_OK','CAM_IDLE_END','THERMAL_END']:sys.exit(2)
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY

```

### 23:42 KST · 세 DMA-BUF 동시 할당과 회수

9a088b2, 기존 COM12 ACM 관리자 세션에서 5단계 모두 rc=0. THERMAL_OK → CAM_IDLE → DMA3_OK → CAM_IDLE_END → THERMAL_END. system-uncached에서 51200 B(메타데이터), 307200 B(BA81), 460800 B(NV12)를 각각 4096 B 경계로 올려 할당했다. 세 fd가 다르고, 동시 매핑 후 각 논리 길이의 마지막 4바이트를 CPU로 쓰고 읽어 일치했다. fd와 매핑을 모두 닫았다. 실제 장치가 프레임을 기록한 증거는 아니다. WSL 비공개 e850-platform-obs-c0458dc07225.json 329 B SHA256 151cda13139ca1e2ee8781070b1e4755392ca319546f7393cab98b1df80a5a90. Library 연결 없음.

## 23:45 KST · 직접 생성할 수 있는 MCSC 출력 설정

[학생 작성 생성기](../../tools/boot-stabilization/e850-mcsc.py)는 Python 3 표준 라이브러리만 사용한다. WSL Ubuntu의 저장소 최상위에서 새 파일 경로로 실행한다. 특정 PC의 빌드 폴더와 다른 센서의 바이너리를 입력으로 쓰지 않는다.

```console
python3 -I tools/boot-stabilization/e850-mcsc.py output.mcsc
MCSC_V820 972 d4b27e5fd984c93751093d65dd04809846b237bdc07b937552cd8c5781cd4a79
```

이 출력은 PABLO v8.20.0의 **MCSC 블록 하나**다. 펌웨어로 설치하지 않는다. 3AA·ISP의 센서·렌즈 보정이나 V3 컨테이너, DDK·RTA 호환성을 제공하지 않는다. 파일 경로 중복이나 .bin 확장자는 거부한다. 생성기 SHA256 f2b0464e71dd619f91ac1670fa9f04d064432979ed0b56fbb2972d1a6c19f9a0.

| 오프셋 | 구성과 근거 |
|---|---|
| 0 | is-hw-chain.h에 정의된 버전 0x14027434 |
| 4, 28 | 8비트 전체·제한 범위의 밝기, 대비, 색차. is_hw_bchs_range 기본값 |
| 600 | is_hw_bchs_clamp의 Y·C 상하한. 제한 범위에서 Y 16…235, C 16…240 |
| 632 | get_scaler_coef_ver1에서 adjust_coef=false인 경우에 대응하는 7개 필터 선택값 |
| 52…599, 660…971 | ABI에 필요한 공간이다. 대상 is-hw-chain.c가 DJAG·CAC·TDNR 미지원으로 선언하므로 사용하지 않는 필드는 0으로 둔다. 다른 버전에 이 값을 강제하지 않는다. |

Samsung Electronics의 GPL-2.0 커널 기본값을 따랐다. 교수님 소스의 RAW 표시와 독립적으로 작성했다. 실제 모듈의 DWARF와 구간을 대조한 뒤 벤더 함수의 레지스터 접근만 호스트 대역으로 바꿔 두 색 범위와 필터 경계 앞·해당·뒤 21건의 결과를 비교했다. 모두 일치했다. 공식 세 예시와 전체 범위, 상하한, 필터 부분이 일치했다. 제한 범위는 각 2바이트, 미사용 구간은 각각 141·65바이트가 달랐다. 전체 블록을 그대로 재현했다는 뜻은 아니다.

실제 M0P 사용 시 is-subdev-mcsp.c는 V4L2_QUANTIZATION_FULL_RANGE를 명시한 경우만 전체 범위를 선택한다. 전체 범위에 맞춰 e850-preview.py --range full을 사용한다. NV12 한 영상 평면 내에서 Y 다음 UV 위치는 640×480이다. 메타데이터는 별도 평면이다. 이 선택은 개발 후보이며 아직 실제 색상표와 대조하지 않았다.

### 학생 블록 생성 및 커널 함수와 비교

WSL Ubuntu · SHA256 `c689bea00223d4130c3272b3e6f9946e2b819314e9438009621a8e6569ae453b`

```bash
set -eu
d=$(mktemp -d /tmp/e850-mcsc-profile-XXXXXXXX)
echo "$d"
src=tools/boot-stabilization/e850-mcsc.py
python3 -I "$src" "$d/output.mcsc"
if python3 -I "$src" "$d/output.mcsc" 2>"$d/exists"; then exit 2; fi
grep -q FileExistsError "$d/exists"
if python3 -I "$src" "$d/setfile_ov5647.bin" 2>"$d/name"; then exit 3; fi
test ! -e "$d/setfile_ov5647.bin"
sha256sum "$src"
cd /tmp/e850-isp-front-i16d0uQH/ov5647-xchoe938/drivers/media/platform/exynos/camera
pahole -C hw_mcsc_setfile fimc-is.ko > "$d/layout"
python3 -I - "$d" <<'PY'
import sys,re
from pathlib import Path as P
d=P(sys.argv[1])
layout=(d/'layout').read_text()
for field,offset,size in [('setfile_version',0,4),('sc_base',4,48),('djag',52,548),('sc_bchs',600,32),('sc_coef',632,28),('djag_wb',660,16),('cac',676,296)]:
 assert re.search(r'\b'+field+r'(?:\[\d+\])?;\s+/\*\s*'+str(offset)+r'\s+'+str(size)+r'\s*\*/',layout),field
assert 'size: 972,' in layout
def extract(text,start):
 p=text.index(start)
 return text[p:text.index('\n}',p)+2]
drv=P('hardware/is-hw-mcscaler-v3.c').read_text()
hdr=P('hardware/is-hw-mcscaler-v3.h').read_text()
api=P('hardware/api/is-hw-api-mcscaler-v8_20-v8_21.c').read_text()
ah=P('hardware/api/is-hw-api-mcscaler-v3.h').read_text()
chain=P('ischain/is-v8_20_0')
cfg=(chain/'is-config.h').read_text()
assert not re.search(r'^#define\s+(ENABLE_10BIT_MCSC|USE_YUV_RANGE_BY_ISP)\b',cfg,re.M)
for feature in ['cac','tdnr','djag']:
 values=re.findall(r'cap->'+feature+r'\s*=\s*(\w+);',(chain/'is-hw-chain.c').read_text())
 assert values and set(values)=={'MCSC_CAP_NOT_SUPPORT'}
with (d/'defaults.c').open('x') as f:
 def emit(x):print(x,file=f)
 emit('''#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#define __iomem
#define dbg_hw(...)
#define SCALER_OUTPUT_YUV_RANGE_FULL 0
typedef uint32_t u32;
static u32 range[6], clamp[4];
#define is_scaler_set_b_c(p,id,a,b) do{range[0]=a;range[1]=b;}while(0)
#define is_scaler_set_h_s(p,id,a,b,c,d) memcpy(range+2,(u32[]){a,b,c,d},16)
#define is_scaler_set_bchs_clamp(p,id,a,b,c,d) memcpy(clamp,(u32[]){a,b,c,d},16)''')
 emit(next(line for line in (chain/'is-hw-chain.h').read_text().splitlines() if line.startswith('#define MCSC_SETFILE_VERSION')))
 for prefix in ['struct scaler_bchs_clamp_cfg {','struct scaler_coef_cfg {']:emit(extract(hdr,prefix)+';')
 emit(extract(ah,'enum mcsc_filter_coeff {')+';')
 for line in ah.splitlines():
  if line.startswith('#define RATIO_X'):emit(line)
 for name in ['void is_hw_bchs_range(', 'void is_hw_bchs_clamp(']:emit(extract(drv,name))
 for name in ['u32 get_scaler_coef_ver1(', 'u32 get_scaler_coef_ver2(']:emit(extract(api,name))
 emit('''int main(int argc,char **argv){
  u32 data[243];
  FILE *fp=fopen(argv[1],"rb");
  assert(fp && fread(data,1,972,fp)==972 && fgetc(fp)==EOF);
  fclose(fp);
  assert(data[0]==MCSC_SETFILE_VERSION);
  for(int y=0;y<2;++y){
   is_hw_bchs_range(NULL,0,y);
   is_hw_bchs_clamp(NULL,0,y,NULL);
   assert(!memcmp(range,data+1+6*y,24) && !memcmp(clamp,data+150+4*y,16));
  }
  struct scaler_coef_cfg c;
  memcpy(&c,data+158,sizeof(c));
  u32 ratios[]={RATIO_X8_8,RATIO_X7_8,RATIO_X6_8,RATIO_X5_8,RATIO_X4_8,RATIO_X3_8,RATIO_X2_8};
  for(int i=0;i<7;++i)for(int j=-1;j<=1;++j){
   u32 r=ratios[i]+j;
   assert(get_scaler_coef_ver1(r,false)==get_scaler_coef_ver2(r,&c));
  }
  for(int i=13;i<150;++i)assert(data[i]==0);
  for(int i=165;i<243;++i)assert(data[i]==0);
  puts("MCSC_DEFAULTS_OK ranges=2 ratios=21");
}''')
PY
gcc -std=gnu11 -Wall -Werror -O2 -fsanitize=undefined "$d/defaults.c" -o "$d/defaults"
"$d/defaults" "$d/output.mcsc"
```

### 공식 원본과 MCSC 필드별 비교

WSL Ubuntu · SHA256 `da1457e026d4c3277b86429ee7a186ab2e7f2945f2c2a46ae7b9cdd2746bad1b`

```bash
python3 -I - <<'PY'
import struct,subprocess
from pathlib import Path
d=Path('/tmp/e850-mcsc-profile-nkYNPSUd/output.mcsc').read_bytes()
assert len(d)==972
for name in ('4h5yc','5e9','gm1sp'):
 b=subprocess.check_output(['git','-C','/tmp/e850-reference-3vsi871c/device_samsung_erd850','show','b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/setfile_'+name+'.bin'])
 assert len(b)==656956 and struct.unpack_from('<I',b,24)[0]==920
 off,size=struct.unpack_from('<II',b,920-3*8)
 assert size==972 and off==327440*2
 block=b[920+off:920+off+size]
 assert block[:4]==d[:4]
 print(name,[(key,sum(x!=y for x,y in zip(d[a:z],block[a:z]))) for key,a,z in [('full',4,28),('narrow',28,52),('clamp',600,632),('coef',632,660),('unused1',52,600),('unused2',660,972)]])
PY
```

## 23:49 KST · 큐의 출력 범위와 표시기 연결

9bb8ebe 이후 e850_set_format은 S_INPUT이 완료된 31P·I0S·M0P의 S_FMT를 담당한다. BA81 640×480 입력, NV12 640×480 출력, 별도 51200 B 메타데이터 한 평면이다. V4L2_QUANTIZATION_FULL_RANGE와 YCBCR_ENC_601을 명시한다. is_video_set_format_mplane → is_queue_set_format_mplane → is-subdev-mcsp.c의 범위 분기에서 기본값이 제한 범위로 해석되는 것을 피한다. 실제 출력이 요청대로인지 보려면 색상표 촬영이 필요하다.

1. 상위 프로그램에서 노드·제어값·튜닝을 확인하고 S_INPUT, e850_set_format, REQBUFS, QUERYBUF 순서로 준비한다. 장치별로 인덱스와 메모리 매핑을 고정한다. 전체 스트림 시작과 중단 제어는 아직 연결하지 않았다.
2. 31P를 회수하면 e850_capture_info로 등록한 버퍼와 대조한다. fcount·rcount·findex와 crop은 메타데이터에서 읽는다. e850_submit_isp가 SS1에서 넘어온 촬영 메타데이터와 31P 영상을 I0S에 제출한다. M0P도 e850_capture_info를 거쳐 e850_finish_isp로 짝을 맞춘다. EAGAIN은 대기 한도 내에서만 처리한다. 실제 오류에서 버퍼 소유권을 임의 해제하지 않는다.
3. 표시기는 기존 e850-preview.py --range full로 460800 B 단위의 영상만 받는다. WSL 시험은 convert_frame의 실제 e850-nv12.so 호출까지 확인했고 창을 띄우지 않았다. M0P 재등록 후에 수신자가 그 포인터를 보유하지 않도록 한다. 서비스와 앱은 여전히 RAW 소프트웨어 경로다.

모의 시험은 잘못된 범위, 줄 간격, 권한과 구분되는 EBUSY, 지원하지 않는 역할, 잘못된 캡처 인덱스·오류 플래그·오프셋·fd·길이·crop·fvalid를 거부했다. 전체 범위의 무채색 0·16·235·255가 프리뷰의 RGB 값으로 보존됐다. SHA256 C 3272e85d5b45fa45cae4edaa0625728240cc31b7bc413fa8470f3f0ca7f0dbe8, 헤더 1749896e3f12cccee201831f11279d7f900666d956e22abbc76da04a2f522255, AArch64 라이브러리 bac28447412776b147d890dfa3f0080c01a24f60b891e04b91354701597fca52. 이 버전은 호스트 시험과 교차 빌드만 했다. 앞의 보드 실측은 1d861968… 버전이다.

### V4L2 형식 및 기존 앱의 전체 범위 변환 시험

WSL Ubuntu · SHA256 `02edb9774308425632ce7b4b6198decfefda8385069a67d188ed104051f5109d`

```bash
set -eu
d=/tmp/e850-ov-abi-cBTys0Tg
cd tools/desktop
echo "4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b  $d/fimc-is-metadata_exynos3830.h" | sha256sum -c -
cat > "$d/format.c" <<'EOF'
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include "e850-isp-frame.c"
static _Alignas(8) unsigned char meta[E850_META];
static uint8_t image[E850_NV12];
int __wrap_ioctl(int fd, unsigned long op, ...) {
    va_list args;
    va_start(args,op);
    struct v4l2_format *f=va_arg(args,struct v4l2_format *);
    va_end(args);
    assert(op==VIDIOC_S_FMT);
    assert(f->type==(fd==30?10:9));
    struct v4l2_pix_format_mplane *p=&f->fmt.pix_mp;
    assert(p->width==640 && p->height==480 && p->num_planes==2);
    assert(p->plane_fmt[0].bytesperline==640 && p->plane_fmt[1].sizeimage==51200);
    if(fd>=70){
        assert(p->pixelformat==V4L2_PIX_FMT_NV12 && p->plane_fmt[0].sizeimage==460800);
        assert(p->quantization==V4L2_QUANTIZATION_FULL_RANGE && p->ycbcr_enc==V4L2_YCBCR_ENC_601);
        if(fd==71)p->quantization=V4L2_QUANTIZATION_DEFAULT;
        if(fd==72)p->plane_fmt[0].bytesperline=672;
        if(fd==73){errno=EBUSY;return -1;}
    }else assert(p->pixelformat==V4L2_PIX_FMT_SBGGR8 && p->plane_fmt[0].sizeimage==307200);
    return 0;
}
int main(void){
    assert(!e850_set_format(22,E850_31P) && !e850_set_format(30,E850_I0S));
    assert(!e850_set_format(70,E850_M0P));
    assert(e850_set_format(71,E850_M0P)==-EPROTO);
    assert(e850_set_format(72,E850_M0P)==-EPROTO);
    assert(e850_set_format(73,E850_M0P)==-EBUSY);
    assert(e850_set_format(60,60)==-EINVAL);
    struct e850_pair p={4,5,image,meta,sizeof image,sizeof meta};
    struct e850_capture cap;
    Stream *m=(void *)meta;
    m->fvalid=1;m->rcount=2;m->fcount=8;m->findex=3;
    memcpy(m->output_crop_region,vga,16);
    struct v4l2_plane planes[2]={{.length=E850_NV12,.m.fd=4},{.length=E850_META,.m.fd=5}};
    struct v4l2_buffer b={.length=2,.type=9,.memory=4,.m.planes=planes};
#define GET() e850_capture_info(E850_M0P,&b,&p,1,&cap)
    assert(!GET() && cap.leader_index==3 && cap.image==image && cap.used==460800);
#define BAD(f,x,e) do{__typeof__(f) v=f; f=x; assert(GET()==-(e) && !cap.image); f=v;}while(0)
    BAD(b.index,1,EINVAL); BAD(b.flags,V4L2_BUF_FLAG_ERROR,EIO);
    BAD(planes[0].data_offset,1,EPROTO); BAD(planes[1].m.fd,7,EPROTO);
    BAD(planes[1].bytesused,83,EPROTO); BAD(planes[0].bytesused,460799,EPROTO);
    BAD(p.image_capacity,460799,EPROTO); BAD(m->fvalid,0,EBADMSG);
    BAD(m->output_crop_region[3],478,EBADMSG);
    planes[0].length=planes[0].bytesused=307200;
    assert(!e850_capture_info(E850_31P,&b,&p,1,&cap) && cap.used==307200);
    puts("HOST_FORMAT_OK");
}
EOF
gcc -I. -I"$d" -std=gnu11 -Wall -Wextra -Werror -O2 -fsanitize=undefined -Wl,--wrap=ioctl "$d/format.c" -o "$d/format"
"$d/format"
gcc -I"$d" -std=gnu11 -Wall -Wextra -Werror -O2 -fPIC -shared -Wl,-z,defs e850-isp-frame.c e850-nv12.c -o "$d/e850-nv12.so"
python3 -I - "$d" <<'PY'
import sys,runpy
from pathlib import Path
render=runpy.run_path('e850-preview.py')['convert_frame'](Path(sys.argv[1]),False)
raw=bytes([0,16,235,255])*(640*480//4)+bytes([128])*(640*480//2)
ppm=render(raw)
assert ppm==b'P6\n640 480\n255\n'+bytes([0]*3+[16]*3+[235]*3+[255]*3)*(640*480//4)
print('FULL_RANGE_RENDER_OK')
PY
aarch64-linux-gnu-gcc -I"$d" -std=gnu11 -Wall -Wextra -Werror -O2 -fPIC -shared -Wl,-z,defs,-z,relro,-z,now e850-isp-frame.c e850-nv12.c -o "$d/libe850-isp-full.so"
sha256sum e850-isp-frame.[ch] "$d/libe850-isp-full.so"
```

## 23:53 KST · 다른 센서와 MCSC 설정을 조합할 때 검출되는 오류

9749502에서 [기존 조립 함수](20261216-isp-pack_KO.md)와 4225e64c… 빌드 소스의 e850_setfile_layout, parse_setfile_header, parse_setfile_info를 사용했다. 장치와 커널 주변 자료형은 대역이다. [공식 예시](20261215-isp-source_KO.md) 중 바이트가 서로 다른 두 파일과 학생 MCSC 결과만 사용했다. 5E9와 GM1SP가 동일한 사례는 둘 사이의 파일 공유 사례다. OV5647에 공동 사용이 가능한지는 확인되지 않았다.

| 3AA·ISP 데이터 / 해당 시나리오 표 | MCSC / VRA·꼬리 | WSL 형식 검사, 656956 B 조합 SHA256 |
|---|---|---|
| 4H5YC / 4H5YC | 학생 / 4H5YC | 통과 024496d05fe895590e20495b4cfd13c76d239cf14f73b68f993e0e0afbe38719 |
| 5E9 / 5E9 | 학생 / 4H5YC | 통과 feb1c3f79649c7b57433ce3ddeccd28815afcfe41c1e4d388a50ebf310a3012a |
| 5E9 / 4H5YC | 학생 / 4H5YC | 통과 ec4093689b7d30d0bcfa2c9590f451d5fd93961596b707a3e7737eaca6c40c23 |

세 번째는 의도적으로 다른 표를 넣었다. 시나리오 4, 6, 7, 8, 12, 27, 37, 43에서 선택이 바뀌어도 두 인덱스가 범위 안이면 구조 검사에서 구분할 수 없다. 이 차이가 VGA 프리뷰에 해당한다고 단정하지 않는다. MCSC 크기를 0xffffffff로 바꾼 대조군은 범위 검사에서 거부됐다. 모든 조합은 메모리에서만 만들고 폐기했다. 원본 꼬리는 다시 계산하지 않았다. DDK의 내부 검사, 실제 로딩과 화질은 시험하지 않았다.

hardware/is-hw-control.c의 SETFILE_DESIGN_BIT_3AA_ISP와 set_hw_slots_bit는 3AA와 ISP에 같은 표를 연결한다. 예시의 327440 B 두 항목을 각각 3AA 전용·ISP 전용으로 해석해 교체할 근거가 없다. [CIS 기준](20261216-isp-input_KO.md) OV5647은 BGGR이고 비교 센서들은 GRBG다. [다른 플랫폼의 OV5647 설정](https://github.com/raspberrypi/libcamera/blob/670581c2f85fed5b4596bc19275748a7b8316579/src/ipa/rpi/vc4/data/ov5647.json)은 의미와 단위가 대응되는 항목만 참고할 수 있다. 호환을 입증하려면 센서·렌즈·모드에 맞는 3AA·ISP 데이터와 선택표 또는 해당 필드 규격과 생성 절차가 필요하다. 대체품을 적용하려면 공급자가 이 조합의 호환성을 명시했거나 같은 근거를 확보해야 한다.

### 타 센서 시나리오 표와 출력 블록의 교차 조합

WSL Ubuntu · SHA256 `81fde932f1b53dda9019ad89d7fbac1ab58dbabed3a9be6332a49aa5c64150bc`

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,struct,subprocess,tempfile
p=Path('docs/archive/20261216-isp-pack_KO.md').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(p)=='d7064612d7d63136938836f46c3c2436e8c498ba56602f4e23f15a9348e7c51a'
s=p.decode().split("python3 -I - live <<'PY'\n",1)[1]
s=s[:s.index('maps=[[0]')]+s[s.index("code=r'''"):s.index('with tempfile.TemporaryDirectory()')]
s=s.replace('e850-ispcals-QTUwxQWm','e850-isp-front-i16d0uQH')
exec(compile(s,'pack-9749502','exec'))
path='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
ref='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/setfile_'
def source(sensor,digest):
 b=subprocess.check_output(['git','-C',path,'show',ref+sensor+'.bin'])
 assert sha(b)==digest
 return [struct.unpack_from('<70I',b,28+i*280) for i in range(3)],[b[920+o:920+o+n] for o,n in struct.iter_unpack('<II',b[880:920])],b[-64:]
a,x,t=source('4h5yc','9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26')
b,y,_=source('5e9','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')
m=Path('/tmp/e850-mcsc-profile-nkYNPSUd/output.mcsc').read_bytes()
assert sha(m)=='d4b27e5fd984c93751093d65dd04809846b237bdc07b937552cd8c5781cd4a79'
cases=[('4h5yc+student',a,x[:2]+[m]+x[3:]),('5e9+student+4h5yc',[b[0],*a[1:]],y[:2]+[m]+x[3:]),('wrong_map',a,y[:2]+[m]+x[3:])]
print('scenario conflict',[i for i in range(70) if a[0][i]!=b[0][i]])
with tempfile.TemporaryDirectory() as tmp:
 exe=tmp+'/parse'
 code=code.replace('assert(!e850_setfile_layout(&bin));','if(e850_setfile_layout(&bin)){free(b);return 42;}')
 subprocess.run(['cc','-x','c','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-o',exe,'-'],input=code.encode(),check=True)
 for label,rows,parts in cases:
  blob=pack(rows,parts,t)
  assert len(blob)==656956 and blob[655800:656772]==m
  subprocess.run([exe],input=blob,check=True)
  print(label,'LAYOUT_ONLY',sha(blob))
 bad=bytearray(blob)
 struct.pack_into('<I',bad,900,0xffffffff)
 assert subprocess.run([exe],input=bad).returncode==42
 print('oversized MCSC rejected')
PY
```

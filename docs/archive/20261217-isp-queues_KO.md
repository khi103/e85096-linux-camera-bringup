# 전면 OV5647 ISP 큐 시작과 역순 정리

2026-12-17 00:23 KST · 667efff 다음 WSL Ubuntu 개발 시험. 현재 사용 중인 RAW 프리뷰와 독립된 [프레임 코드](../../tools/desktop/e850-isp-frame.c)에 큐 제어를 추가했다. [색 보정 시험](20261217-ov5647-color_KO.md)의 6쌍은 실제 DDK 대신 모의 콜백을 썼다. 해당 조합을 보드에 넣지 않았다.

## 순서의 근거와 적용 범위

[Samsung SLSI N23 고정 원본](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/tree/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23)의 [기존 취득 절차](20261216-isp-resume_KO.md)와 exynos3830 전면 단일 프로필을 사용했다. 교수님 RAW 예제는 이 ISP 순서의 출처가 아니다.

- ExynosCameraFrameFactoryPreviewVendor.cpp의 일반 startPipes 822·852·878행은 ISP → 3AA → 준비 후 센서의 순서다. stopPipes 1104·1133·1169행은 센서 → 3AA → ISP 순서다. instantOn 경로와 구분했다.
- ExynosCameraMCPipe.cpp 3578·3606행의 m_startNode와 m_stopNode는 OUTPUT_NODE부터 MAX_CAPTURE_NODE 미만까지 존재하는 큐를 각각 내림차순과 오름차순으로 다룬다. ExynosCameraNode.h 133~192행과 ExynosCameraFrameFactory.cpp의 getNodeType에 따라 연결된 최소 다섯 큐에 적용했다. 31S와 M0S는 OTF_NODE_7과 OTF_NODE_6이므로 이 반복에 포함되지 않는다. 두 노드의 입력 연결 설정은 별도로 필요하다.
- 학생 코드의 e850_start_queues는 미리 노드 식별과 S_INPUT, 형식, 버퍼 할당을 끝낸 서로 다른 파일 기술자 5개와 0 초기화한 상태를 받는다. 순서는 **M0P(170) → I0S(130) → 31P(122) → VC0(214) → SS1(102)** 이다. I0S와 SS1은 OUTPUT_MPLANE, 나머지는 CAPTURE_MPLANE이다. 커널 is-video.c의 is_video_streamon은 형식과 큐 상태를 검사한다. is-video-isp.c의 QBUF는 IS_QUEUE_STREAM_ON이 필요하다.
- 시작 실패 시 성공한 큐만 즉시 역순으로 정리한다. 첫 시작 오류와 각 STREAMOFF 오류를 나눠 보존한다. 실패한 종료는 active에 남긴다. 같은 상태에서 다시 시작하거나 자동 재시도하지 않는다. 정상 종료 시 호출자는 먼저 센서를 멈추고 진행 중인 버퍼를 회수해야 한다. 종료 실패 시 회수 성공으로 기록하지 않고 장치 해제 전 매핑과 메모리를 재사용하지 않는다.
- 이번 구현은 큐의 STREAMON/OFF 부분이다. 공식 HAL의 forceDone, 버퍼 회수와 센서 제어까지 자동으로 수행하지 않는다. 실기기 실행을 위해서는 검증된 초기 튜닝과 모듈 보정 조건, S_INPUT·버퍼 준비·최초 QBUF·센서 시작 및 종료·회수 제어를 통합해야 한다. 76°C 중단, TMU·DVFS, 프레임 오류 감시와 독립 복구 경로를 유지한다. 전원 전환이나 모듈 교체는 수행하지 않았다.

## 실행 기록

아래 WSL 명령의 임시 폴더와 부분 복제 경로는 실험 이력이다. 재현할 때는 위 커밋을 별도 디렉터리에서 사용한다. 원본 소스는 재배포하지 않는다. 각 파일을 새로 받는 명령은 기존 파일을 덮어쓰지 않는다.

### MCPipe 원본

WSL Ubuntu · SHA256 `8992a1ed2ea77851cba160125ceebe2bfba4246290421c2c215896e60f7ce7a8`

```bash
set -eo pipefail
cd /tmp/e850-ov-abi-cBTys0Tg
test ! -e ExynosCameraMCPipe.cpp
umask 077
git -C /tmp/e850-reference-3vsi871c/platform_vendor_samsung_slsi show 11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb:exynos/camera/N23/core/src/common_v2/MCPipes/ExynosCameraMCPipe.cpp > ExynosCameraMCPipe.cpp
sha256sum ExynosCameraMCPipe.cpp ExynosCameraFrameFactoryPreview.cpp
grep -nE '::start\(|::stop\(|m_startNode|m_stopNode|->start\(|->stop\(' ExynosCameraMCPipe.cpp|head -32
```

### 일반 프리뷰 시작과 종료

WSL Ubuntu · SHA256 `4cc4a53e1d68c837eeef7685917e45fd9d0a8ec787ee4ab6f5ebbb2bcf0646a8`

```bash
set -eu
cd /tmp/e850-ov-abi-cBTys0Tg
umask 077
for p in hal3/9xxx/ExynosCameraFrameFactoryPreviewVendor.cpp core/src/common_v2/ExynosCameraCommonDefine.h core/src/9xxx/ExynosCameraDefine.h;do
 f="${p##*/}"
 test ! -e "$f"
 git -C /tmp/e850-reference-3vsi871c/platform_vendor_samsung_slsi show 11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb:exynos/camera/N23/"$p" > "$f"
 sha256sum "$f"
 grep -nE '::startPipes|::stopPipes|startSensorPipe\(|stopSensorPipe\(|PIPE_ISP.*(start|stop)|MAX_CAPTURE_NODE|OTF_NODE_1\b|CAPTURE_NODE_18\b' "$f" |head -18
done
```

### 공통 열거형 대조

WSL Ubuntu · SHA256 `4bae370994362e47e5aaa24b6bc3a65a232dcca276649cea10384d0cf5dc3f24`

```bash
set -eu
cd /tmp/e850-ov-abi-cBTys0Tg
umask 077
f=ExynosCameraCommonEnum.h
test ! -e "$f"
git -C /tmp/e850-reference-3vsi871c/platform_vendor_samsung_slsi show 11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb:exynos/camera/N23/core/src/common_v2/"$f" > "$f"
sha256sum "$f"
grep -nE 'MAX_CAPTURE_NODE|CAPTURE_NODE_(1|4|18)\b|OTF_NODE_[167]\b|OUTPUT_NODE\b' "$f" |head -17
grep -n 'PIPE_VC0\|PIPE_3AP\|PIPE_MCSC0' ExynosCameraFrameFactoryPreview.cpp |head -13
```

### 실제 노드 경계가 있는 헤더까지 취득

WSL Ubuntu · SHA256 `86d6d84f23da537a74b2f5356831ce2070097f1b41dabcc5a71b155981d591c6`

```bash
set -eu
cd /tmp/e850-ov-abi-cBTys0Tg
umask 077
for p in common_v2/Pipes2/ExynosCameraPipe.h common_v2/ExynosCameraCommonStructure.h common_v2/ExynosCameraNode.h common_v2/ExynosCameraFrameFactoryBase.h common_v2/MCPipes/ExynosCameraMCPipe.h 9xxx/ExynosCameraFrameFactory.h;do
 f="${p##*/}"
 test ! -e "$f"
 git -C /tmp/e850-reference-3vsi871c/platform_vendor_samsung_slsi show 11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb:exynos/camera/N23/core/src/"$p" > "$f"
 sha256sum "$f"
 if grep -q 'OTF_NODE_1\b' "$f";then grep -nE 'MAX_CAPTURE_NODE|CAPTURE_NODE_(1|4|18)\b|OTF_NODE_[167]\b|OUTPUT_NODE\b' "$f"|head -15;break;fi
done
```

### 모의 ioctl 및 ARM64 교차 빌드

WSL Ubuntu · SHA256 `0b917fb08fe5178ff71c75d433920c0aaba7f5931a01e2f5fb83c1b81fead422`

```bash
set -euo pipefail
umask 077
cd tools/desktop
h=/tmp/e850-ov-abi-cBTys0Tg
d=$(mktemp -d /tmp/e850-queue-order-XXXXXXXX)
echo "$d"
echo "4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b  $h/fimc-is-metadata_exynos3830.h"|sha256sum -c -
opts=(-I"$h" -std=gnu11 -Wall -Wextra -Werror -O2)
gcc "${opts[@]}" -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie -Wl,--wrap=ioctl e850-isp-frame.c -x c - -o "$d/test" <<'C'
#include <assert.h>
#include <errno.h>
#include <linux/videodev2.h>
#include <stdarg.h>
#include <stdio.h>
#include "e850-isp-frame.h"
static int calls,on,off,fail,mask;
static const int ids[]={170,130,122,214,102};
int __wrap_ioctl(int fd,unsigned long op,...) {
 va_list l;va_start(l,op);
 enum v4l2_buf_type ty=*va_arg(l,enum v4l2_buf_type *);
 va_end(l);
 ++calls;
 assert((int)ty==((fd==130 || fd==102)?10:9));
 if(op==VIDIOC_STREAMON){
   assert(!off && on<5 && fd==ids[on]);
   if(on==fail){errno=EIO;return -1;}
   ++on;
 }else{
   assert(op==VIDIOC_STREAMOFF && off<on);
   int i=on-1-off++;
   assert(fd==ids[i]);
   if(mask&(1<<i)){errno=EPIPE+i;return -1;}
 }
 return 0;
}
int main(void){
 struct e850_streams blank={0};
 assert(e850_stop_queues(&blank)==-EINVAL);
 assert(e850_start_queues(&blank,102,214,122,130,102)==-EINVAL);
 assert(e850_start_queues(&blank,102,214,122,-1,170)==-EBADF);
 assert(!calls);
 int cases=0;
 for(fail=0;fail<=5;fail++)for(mask=0;mask<(1<<fail);mask++){
  struct e850_streams q={0};
  on=off=calls=0;
  int rc=e850_start_queues(&q,102,214,122,130,170);
  assert(rc==(fail<5?-EIO:0) && on==fail);
  assert(fail==5?(off==0 && q.active==31 && !q.stopped):(off==on && q.stopped));
  int first=0;
  for(int i=0;i<5;i++)if(mask&(1<<i))first=-(EPIPE+i);
  assert(e850_stop_queues(&q)==first && q.stopped && q.active==(unsigned)mask);
  for(int i=0;i<5;i++)assert(q.stop_error[i]==((mask&(1<<i))?-(EPIPE+i):0));
  assert(e850_stop_queues(&q)==first);
  assert(e850_start_queues(&q,102,214,122,130,170)==-EBUSY);
  assert(calls==fail*2+(fail<5) && off==on);
  ++cases;
 }
 printf("QUEUE_MOCK_OK %d + 3 invalid, no retries\n",cases);
}
C
"$d/test"
aarch64-linux-gnu-gcc "${opts[@]}" -fPIC -shared -Wl,-z,defs,-z,relro,-z,now e850-isp-frame.c e850-nv12.c -o "$d/queues.so"
aarch64-linux-gnu-nm -D "$d/queues.so" |grep -E 'e850_(start|stop)_queues'
sha256sum e850-isp-frame.[ch] "$d/queues.so"
```

## 결과

N23 ExynosCameraMCPipe.cpp SHA256 `2cb8923001a1fc3ce4018f27941643f8ee19a8356fed145c9643f6058f550b00`, ExynosCameraFrameFactoryPreviewVendor.cpp `f71f73ba1a041feb649808413f5339208b20cda91904536055381c7b0da000e8`, ExynosCameraNode.h `a1bc41c9e2d2bf5a0948394178c2873a05d235d5a224bbef4a6e1ab4d6e99d9f`, ExynosCameraFrameFactory.cpp `ea47ccf296ef542c07df3e19b2e1b5e02a3ba6865c9b27f605e1081ceeb97fb0`.

일반 WSL에서 ASan·UBSan 및 누수 검사 유지. `QUEUE_MOCK_OK 63 + 3 invalid, no retries`. 시작 성공 개수 0~5에 대해 정리 실패의 모든 부분집합을 검사했다. 잘못된 입력은 시작 전 종료, 기술자 중복, 음수 기술자다. 장치 ioctl은 전부 대역이다. 보드 미전송·미실행.

| 파일 | SHA256 |
|---|---|
| e850-isp-frame.c | `1d702ebc3fee2b650715aaf14716c1adf2dcd678a6f59117098e7f96afadfc03` |
| e850-isp-frame.h | `1c1c841a22a2f00cca028e5c93248f3927f40a40ee521100fb0442c3e207e1e0` |
| /tmp/e850-queue-order-v9bkSqu3/queues.so | `9f3c2507a79d2600728ca3cd55019ca2273d7b4470e27625299215ba3871adfe` |

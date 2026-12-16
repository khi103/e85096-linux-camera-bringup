# E850-96의 초기 USB 장치 모드

이 디렉터리는 U-Boot 이후 Linux의 복구 콘솔에 쓰는 외부 모듈 소스다. 정상 원격 제어는 Wi-Fi에서 동작한다. USB 호스트가 연결되지 않아도 초기 스크립트는 로컬 드라이버 준비를 확인해야 한다.

## 원본과 변경 구분

- **벤더 커널**에서는 `drivers/usb/dwc3/dwc3-exynos.c`가 `dwc3_exynos_vbus_event`를 GPL 심벌로 제공한다. 이 보드의 빌드 기준 3b6b9ca5103485746684be1921bc01c0c04c8420에서 해당 심벌의 CRC는 0xeb0c14bc다. 같은 커널의 `dwc3-exynos-otg.c`는 gadget 등록과 OTG 상태 전환을 처리한다. 일반 배포판의 헤더만으로는 필요한 내부 구조체를 사용할 수 없다.
- **개발 참고 구현**은 Philip Kim의 E850-96 프로젝트에서 추가한 외부 모듈이다. 이력상 최초 추가 3fe18fac00ea27209a752fbb4d8a2bcec0d6ed0f, gadget 대기 추가 01f6e44726e4d68a9e678f54e5ab0df8a7c41adc (philipdekim-OnD01), 원래 경로 `modules/e850-vbus/e850-vbus.c`다. 이 저장소의 [소스](e850-vbus.c)는 SPDX GPL-2.0이 명시된 파일을 수정 없이 보존한 것이다. [라이선스 전문](COPYING)과 함께 사용한다. 원본 SHA256은 `2dd6ad7d167fb0e2725723698bb891545e70e0c69f45b8b8943d70f7bb203d9c`다.
- **학생 변경**은 이 저장소의 Kbuild와 initramfs에서의 호출 조건이다. 벤더의 OTG 시작과 gadget 등록 사이에 VBUS 이벤트를 넣으면 복구 콘솔이 준비되지 않을 수 있다. 해당 C 코드에는 5초 대기가 지나도 이벤트를 보내는 경로가 있다. 따라서 모듈의 대기만 믿고 직접 적재하지 않는다. [초기화 순서](../../docs/archive/20261216-acm-ep0_KO.md)에 따라 OTG probe가 끝나고 드라이버가 연결된 뒤 id=1, b_sess=0, b_idle을 재확인하고 ACM을 바인딩한 다음 vbus 단계를 실행한다. 논리적인 장치 모드 이벤트로 외부 전원이나 물리적인 케이블 연결을 확인할 수는 없다.

## WSL Ubuntu에서 빌드

이 저장소 루트에서 시작한다. 아래 명령은 이미 구성한 동일 버전의 커널 소스인 KERNEL_SRC, 생성 헤더·.config·Module.symvers·scripts가 있는 별도 커널 빌드 트리 KERNEL_OUT, Android clang-r450784e의 실행 파일 경로가 설정돼 있어야 한다. 이 디렉터리 밖의 개인 소스나 강의자료를 불러오지 않는다.

```bash
set -euo pipefail
: "${KERNEL_SRC:?}" "${KERNEL_OUT:?}"
test -s "$KERNEL_OUT/Module.symvers"
work=$(mktemp -d)
cp modules/e850-vbus/{Kbuild,e850-vbus.c} "$work/"
make -C "$KERNEL_SRC" O="$KERNEL_OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 \
  CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- \
  CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 \
  KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$work" -j2 modules
llvm-strip --strip-debug -o "$work/compact.ko" "$work/e850-vbus.ko"
modinfo -F vermagic "$work/compact.ko"
modinfo -F depends "$work/compact.ko"
modprobe --dump-modversions "$work/compact.ko"
sha256sum "$work/compact.ko"
```

현재 구성의 modinfo가 출력하는 직접 의존성은 `dwc3-exynos-usb`이며 커널 모듈 이름은 `dwc3_exynos_usb`다. 참조 심벌 7개의 CRC를 같은 빌드의 Module.symvers와 비교한다. [기동 파일 명세](../../initramfs/ov5647/early-modules.tsv)의 37번 경로에는 compact.ko를 e850-vbus.ko라는 이름으로 넣는다. 다른 빌드 경로에서는 디버그 정보를 제거한 뒤에도 GNU build ID가 달라질 수 있다. [비교 실험](../../docs/archive/20261216-independent-boot_KO.md)에서 기준 경로를 맞췄을 때 실제 부팅 파일의 11616바이트와 모두 일치했다. 새 빌드에서 차이가 나면 원인을 확인하고 해당 후보의 명세를 별도 생성한다. 기존 이미지의 해시 검사를 건너뛰거나 실행 중인 보드에서 모듈을 내리지 않는다.

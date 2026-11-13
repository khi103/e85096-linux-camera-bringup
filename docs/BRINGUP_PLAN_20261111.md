# E850-96 Linux 5.10 and OV5647 Bring-Up: Initial Analysis and Safety Plan

> **2026-11-13 현재 상태 갱신:** 이 문서는 2026-11-11 작성 당시 계획을 보존한 역사적 기준 문서입니다. 이후 DVS Fork 동기화, 사용자 보드 U-Boot 재연결, 'mmc part' 실측이 완료되었습니다. 최신 판정 및 실행 파일은 [STATUS_20261113.md](STATUS_20261113.md)와 [tools/uart-oneclick](../tools/uart-oneclick/README_KO.md)를 참고하세요. 아래의 과거 '미실행' 서술은 당시 기록이지 11-13 현재 판정이 아닙니다.


기준일: 2026-11-11 (KST)  
상태: **Desktop review 완료, 사용자 보드 신규 검증 미실행**

## 1. 근거 구분

- **[U] 사용자 검증**: 사용자 이전 실습 저장소의 실제 UART 로그에서 확인한 U-Boot v2026.01 부팅 및 프롬프트
- **[P] 교수님 기록**: 공식 저장소에 작성된 실험 결과. 학생 보드 재현을 의미하지 않음
- **[S] 소스 확인**: 공식 GitHub에 존재하는 실제 코드 및 설명서
- **[N] 미검증**: 추정하거나 실측하지 않은 항목

원본 강의자료 `E850_Linux.Bringup.Realtime.Vision.v01.20261102.html`, `DVS_Exynos850_김임환교수_수정본.html` 및 요청 PDF 3개는 현재 Work/Library 검색에서 접근하지 못했다. 슬라이드별 원문 대조는 추후 재확인해야 하며 파일 내용을 추측하지 않는다.

## 2. 참조 코드 및 이력

- [P] [BRINGUP_STATUS](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/BRINGUP_STATUS.md): 교수님 테스트 요약과 잔여 위험
- [P] [E85096-LINUX510-BOOT](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/E85096-LINUX510-BOOT.md): LK / Android boot.img v2 / Linux 5.10 / Debian 12 / OV5647
- [P] [E85096-OV5647-CHIPID-RAW-LOG](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/E85096-OV5647-CHIPID-RAW-LOG.md): CN4, 전원, I²C, ID 원시 로그
- [P] [E85096-OV5647-VENDOR510-DEBIAN-PLAN](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/E85096-OV5647-VENDOR510-DEBIAN-PLAN.md): 초기 전략 및 안전 게이트. 일부 상태는 이후 성공 기록으로 갱신되었으므로 날짜와 장을 대조한다.
- [S] [WINDOWS-WSL2-DRIVER-DEV](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/WINDOWS-WSL2-DRIVER-DEV.md): 기존 Windows 11/WSL2 환경 활용. 문서의 Linux 7.2.8 빌드 예시를 vendor 5.10에 그대로 적용하지 않는다.
- [S] [OV5647 Pablo CIS](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/tree/main/modules/ov5647-pablo): `apply.sh`, `build-module.sh`, `is-cis-ov5647.c`, 센서 DT, `bypass.sh`
- [S] [Linux 5.10 도구](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/tree/main/tools/linux510): `build-bootimg.sh`, initramfs, `ov5647-cap.py`, `raw10-view.py`
- [U] [이전 U-Boot UART 로그](https://github.com/khi103/e85096-uboot/blob/main/logs/u-boot-firstboot.log)
- [S] [공식 U-Boot E850-96 보드 문서](https://docs.u-boot-project.org/en/v2026.01/board/samsung/e850-96.html)

확인 시점의 공식 저장소 `main` = `ff875bb8` (2026-11-10), DVS Fork `main` = `e406a9c3`. 개인 Fork는 공식 저장소보다 28커밋 뒤에 있었으며, 별도 동기화하지 않았다.

## 3. 부팅 경로 비교 및 차단 조건

[P] 교수님 경로: 원본 LK → Android `boot` 파티션의 Header v2 `boot.img` (vendor Linux 5.10 Image, initramfs, 병합 DTB) → Android `userdata` 파티션에 구성한 Debian 12 rootfs. CPU idle 문제를 `cpuidle.off=1`로 우회했다고 기록했다.

[U] 현재 경로: Exynos boot chain → 수정된 U-Boot v2026.01 → Linux 미진입. 기존 UART 로그에는 `/EFI/firmware/ldfw.bin` 누락, `Cannot persist EFI variables without system partition`, `EFI boot manager: Cannot load any image`, `No USB controllers found`가 있다. 네 가지 메시지는 서로 관련 가능성이 있으나 단일 원인이라고 단정하지 않는다.

**안전 게이트:** 유효한 LK 복구 이미지와 검증된 복구 절차가 없으므로 eMMC 파티션 편집, 부트로더 플래싱, Linux 파티션 포맷 및 펌웨어 기록을 수행하지 않는다. Android `boot.img`를 U-Boot EFI 부트 이미지로 간주하지 않는다.

## 4. 소스 확인으로 정리한 OV5647 파이프라인

```text
OV5647 (CN4, 2-lane CSI-2 RAW10)
  | Control: HSI2C2, 7-bit I2C address 0x36, ID registers 0x300A/0x300B
  | Power: LDO32 (3.3 V) + CAM_GPIO GPG1[5]
  v
Exynos850 CSIS1 / CSI VC0
  v
CSIS WDMA + DMA-BUF
  v
V4L2 capture node (professor's 5.10 BSP: /dev/video214)
  v
RAW buffer -> Bayer BGGR decoding -> /dev/fb0 -> HDMI
```

[P] Android 10 실험에서 I²C 장치 노드는 `/dev/i2c-8`이었다. 후속 vendor 5.10 실험의 버스 번호는 다를 수 있으므로 **버스 번호를 고정하지 말고 HSI2C2 컨트롤러와 DT를 대조한다**. [P] Linux 5.10 Pablo 드라이버에서 ID `0x5647` 확인, CSIS VC0 캡처, 실시간 HDMI 및 VTS/콘솔 출력 수정 후 약 55~63 fps 기록이 존재한다.

**데이터 표현 주의:** 교수님 VC0 DMA 실측은 640×480 RAW10을 MIPI packed 384,000 B가 아닌 little-endian 16-bit/pixel 형태 614,400 B로 쓴 사례다. 이 크기와 Bayer 배열을 직접 검증하기 전 파일 해석을 고정하지 않는다.

**필수 의존성:** Linaro/Samsung vendor 5.10 소스, 대응 `.config`, `Module.symvers`, 커널 `Image`/DTB, 해당 ABI의 `fimc-is.ko`와 `is-cis-ov5647.ko`; 단순히 WSL2 설치가 되어 있다고 해서 이 빌드 준비물이 존재하는 것은 아니다.

## 5. 순차 검증 게이트

1. **G0 현재 U-Boot 읽기 전용 점검:** UART 원본 로그, `mmc part`, 이후 필요한 경우 `version`, `printenv`, `help booti` 등을 단계적으로 확인한다. 모든 원본 출력 보존.
2. **G1 Linux 부팅 경로 결정:** 현재 부트로더가 지원하는 RAM/기존 저장장치 기반 로딩 여부, 이미지 호환성, LDFW/DTB/Initramfs 의존성, 복구 방법 확인. 검증되지 않은 eMMC 쓰기 금지.
3. **G2 호스트 빌드 분석:** WSL2에서 vendor 5.10 소스 및 패치, `.config`, 모듈 의존성을 검토하고 빌드 재현. 빌드 성공과 실제 부팅 성공을 분리한다.
4. **G3 Linux 기본 기능:** 부팅 완료 증거, `uname -a`, CPU online, 타이머/clocksource, `/proc/interrupts`, dmesg, `/dev` 장치 확인.
5. **G4 OV5647 전원과 I²C:** 모듈 실물/케이블/전원 확인 → regulator/GPIO/핀mux 확인 → 실제 I²C bus 식별 → 0x36 응답 → 0x5647 Chip ID.
6. **G5 CSI와 RAW:** 센서 stream-on, CSIS IRQ/오류, VC0 DMA, 버퍼 완료, RAW 크기/포맷, Bayer 변환과 이미지 유효성 검증.
7. **G6 실시간 출력:** HDMI framebuffer/DECON/DSIM/브리지 검증, 실측 fps와 프레임 손실 기록.
8. **G7 DVS 전환 대비:** 공유 가능한 전원/I²C/CSIS/DMA 경로와 달라지는 센서 전압/리셋/데이터 프로토콜 분리.

## 6. 첫 번째 안전한 보드 실험 (아직 실행하지 않음)

장비: 기존 1.8 V UART, 115200 8N1, U-Boot 프롬프트 `=>`.

**첫 명령 하나:**
```text
=> mmc part
```

목적: 실제 eMMC GPT의 파티션 명칭과 구조를 읽기 전용으로 관찰하여 ESP 존재 여부 및 LK 실험 당시 Android 파티션 구조와 비교한다. UART 출력 원문, 시각, 사진을 기록한다. 출력이 기대와 다르면 그 시점에서 멈추고 재분석한다.

금지: `mmc write`, `mmc erase`, `gpt write`, `fastboot flash`, `env save`, 부트로더 변경.

## 7. 기록 형식

각 단계는 목적 → 환경 → 근거 소스/커밋 → 명령 → **원본 출력** → 관찰 → 판정(PASS/FAIL/NOT TESTED) → 미검증 사항 → 다음 게이트로 작성한다. [P] 교수님 기록과 [U] 사용자 보드 실험을 보고서에서 섞지 않는다.

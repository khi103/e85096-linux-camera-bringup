# Experiment and Evidence Log

> 주의: 이 문서는 실험자의 현재 보드 결과와 외부 참고 기록을 명시적으로 구분합니다. 직접 실행하지 않은 명령에는 성공 판정을 기록하지 않습니다.

## DOC-001: 교수님 GitHub와 이전 U-Boot 자료 검토

- 날짜: 2026-11-11
- 유형: 문서 및 소스 검토 (실제 보드 신규 구동 **없음**)
- 환경: 연결된 GitHub 저장소와 Work 파일 검색
- 목적: LK 기반 vendor Linux 5.10 실험과 현재 U-Boot의 차이 확인
- 증거: [교수님 BRINGUP_STATUS](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/BRINGUP_STATUS.md), [Linux 5.10 부팅 및 카메라 기록](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/E85096-LINUX510-BOOT.md), [이전 U-Boot UART 로그](https://github.com/khi103/e85096-uboot/blob/main/logs/u-boot-firstboot.log)
- 확인: 교수님 LK 경로와 현재 U-Boot 경로가 다름. 현재 보드에서 Linux가 부팅되었다는 신규 증거 없음.
- 원본 강의자료 상태: 요청한 HTML 2개 및 PDF 3개를 현재 Work/Library에서 찾지 못함
- 판정: **문서 검토 PASS / 실제 보드 Bring-Up NOT TESTED**
- 다음 단계: EXP-001의 읽기 전용 파티션 확인

## EXP-001: U-Boot GPT 구조 관찰 (예정)

- 상태: **NOT TESTED**
- 목적: ESP 존재 여부와 현 eMMC 파티션 구성을 확인
- 연결: 기존 검증된 1.8 V UART (115200 8N1), 콘솔 `=>`
- 실행 예정 명령: `mmc part` (읽기 전용)
- 실제 명령 실행 시각: 미기록
- UART 원본 출력: 미수집
- 사진 또는 로그 파일: 미수집
- 판정: **NOT TESTED**
- 후속: 실제 출력과 Android 파티션 정보 비교. 복구 경로와 이미지 호환성 확인 전에는 플래싱하지 않음.

## 기록 템플릿

```text
Experiment ID:
Date and time (KST):
Hardware / connections:
Kernel / U-Boot version:
Source commit and configuration:
Objective:
Commands executed:
Raw UART / dmesg / I2C / V4L2 output:
Observed result:
PASS / FAIL / NOT TESTED:
Cause: confirmed / hypothesis:
Unverified points:
Next safe action:
```

## DOC-002: 강의자료 원문 확보 및 현재 하드웨어 상태 확인

- 날짜: 2026-11-11 (KST)
- 유형: 자료 접근 및 준비 상태 재확인
- 접근 가능해진 자료: `E850_Linux.Bringup.Realtime.Vision.v01.20261102 (1).html` (31장), `DVS_Exynos850_김임환교수_수정본 (1).html` (34장), `E850-96 Software User Guide.pdf`, `E850-96 Mainline Kernel Guide.pdf`, `2025311372_김형인_U-Boot리포트.pdf`
- GitHub 상태: 교수님 공식 `main`과 개인 DVS Fork `main`의 커밋 `ff875bb8` 동일 확인
- 현재 물리적 보드: 수정된 U-Boot 설치, OV5647 모듈 미연결(사용자 확인)
- 계획: 기존에 검증한 1.8 V UART 배선을 연결하고 U-Boot `=>` 프롬프트에서 읽기 전용 `mmc part` 실행
- 신규 실험 로그: **없음**
- 판정: **자료 접근 확인 PASS / 보드 실행 NOT TESTED**

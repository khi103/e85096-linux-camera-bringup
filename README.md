# E850-96 Linux and OV5647 Camera Bring-Up

Exynos850 기반 WinLink E850-96 보드에서 Linux 부팅과 OV5647 이미지 센서 구동을 단계적으로 검증하는 실습 저장소입니다.

> 기준일: 2026-11-11. **현재 보드의 Linux 부팅, OV5647 동작 및 영상 캡처는 아직 사용자 실험으로 검증되지 않았습니다.**
> 현재 보드에는 수정된 U-Boot v2026.01이 설치되어 있습니다. 기존 LK를 전제로 한 절차를 그대로 실행하지 않습니다.

## 저장소 역할
- 본 저장소: 개인 실험 절차, 직접 작성한 소스 및 스크립트, 하드웨어 로그, 최종 보고서
- [교수님 공식 소스](https://github.com/philipdekim-OnD01/e85096-dvs-bringup): 참고 문서와 구현 코드
- [DVS Fork](https://github.com/khi103/e85096-dvs-bringup): 필요시 별도 브랜치에서 upstream 기여
- [이전 U-Boot 실습](https://github.com/khi103/e85096-uboot): 완료된 실험 기록. 변경하지 않음

## 현재 확인 사항과 출처 구분
| 항목 | 상태 | 증거 유형 |
| --- | --- | --- |
| 수정된 U-Boot 버전 문자열 및 `=>` 프롬프트 | 확인됨 | 사용자 이전 실험, U-Boot 저장소 UART 로그 |
| LDFW `/EFI/firmware/ldfw.bin` 누락 및 EFI 부팅 실패 | 이전 UART 로그에서 확인 | 사용자 이전 실험 로그 |
| Linux 5.10 / Debian 12 / OV5647 RAW 캡처 / HDMI | 교수님 저장소의 실행 기록 존재 | 교수님 기록, **사용자 검증 아님** |
| 현재 보드 Linux 부팅 | 미검증 | 추가 검증 필요 |
| 현재 보드 OV5647 I²C Chip ID, CSI-2, DMA, HDMI | 미검증 | 추가 검증 필요 |

## 진행 문서
- [안전한 Bring-Up 분석 및 계획](docs/BRINGUP_PLAN_20261111.md)
- [실험 로그 및 증거 관리](docs/EXPERIMENT_LOG.md)

## 첫 번째 하드웨어 검증
기존 UART 연결에서 U-Boot `=>` 프롬프트에 **`mmc part`** 하나만 실행하여 eMMC 파티션 구성을 읽기 전용으로 확인합니다. 출력 원본을 보존한 뒤 다음 단계로 넘어갑니다.

**금지:** 검증된 복구 경로를 확보하기 전에 `gpt write`, `mmc write`, `mmc erase`, `fastboot flash`, `env save` 및 미검증 부트로더 기록을 수행하지 않습니다.

## 업로드 제한
배포 권한이 확인되지 않은 강의자료, 벤더 커널 원본, 바이너리 펌웨어, OS 이미지, 인증 정보 및 개인 식별 정보를 저장소에 올리지 않습니다. 교수님 자료는 링크와 출처만 인용합니다.

## 2026-11-11 재연결 준비 상태
- GitHub 교수님 공식 저장소와 개인 DVS Fork `main`이 같은 커밋 `ff875bb8`임을 확인했다.
- 요청했던 강의자료 HTML 2개(31장 Linux 강의, 34장 DVS 강의)와 보드 가이드 PDF 2개, 이전 실습 PDF 1개를 이번 대화 첨부로 읽을 수 있게 되었다. 자료 원본은 이 저장소에 업로드하지 않는다.
- **OV5647 모듈은 아직 보드에 연결하지 않았다.** 현재 첫 하드웨어 작업은 UART를 다시 연결하고 U-Boot의 `mmc part` 출력만 읽기 전용으로 확보하는 것이다.
- 현 시점 신규 보드 시험은 여전히 **NOT TESTED**이다.

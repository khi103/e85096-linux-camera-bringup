# E850-96 Linux and OV5647 Camera Bring-Up

Windows 11 + WSL2 Ubuntu 24.04 호스트에서 WinLink E850-96(Exynos850)의 Linux 부팅과 OV5647 이미지 센서 구동을 단계별로 검증하는 실습 프로젝트입니다.

> **최종 갱신: 2026-11-13 (KST)**. 현 보드에는 수정된 U-Boot v2026.01이 설치되어 있습니다. **Linux 5.10 / Debian 12 부팅과 OV5647 영상 수집은 아직 학생 보드에서 성공하지 않았습니다.** 교수님 LK 기반 실험 성공을 학생 실험과 혼동하지 않습니다.

## 지금까지의 학생 실험 결과

| 항목 | 상태 | 근거 |
| --- | --- | --- |
| Windows 관리자 PowerShell의 **e850** 명령 | **PASS** | WSL2 Ubuntu-24.04, usbipd, /dev/ttyUSB0 및 Minicom 2.9 연결 확인 |
| 변경된 U-Boot v2026.01 | **PASS** | UART에 식별 문자열과 E850-96 Model 표시 |
| eMMC MMC 0 / GPT 파티션 표 | **PASS** | 2026-11-13 U-Boot 'mmc part' 실제 출력 |
| 표준 EFI System Partition | **출력에서 확인되지 않음** | 출력된 14개 파티션 모두 비표준 Type GUID, ESP GUID 미표시 |
| LDFW 로딩과 U-Boot 자동 OS 부팅 | **FAIL** | /EFI/firmware/ldfw.bin 미발견, EFI Boot Manager가 이미지 로딩 실패 |
| Linux 커널 실행 / Debian 12 | **NOT TESTED(미도달)** | 커널 로그 또는 Linux 셸 없음 |
| OV5647 센서의 물리적 연결 | **사용자 확인** | 보드에 이미 연결한 상태. I2C/전원 및 데이터는 미검증 |
| OV5647 I2C Chip ID, MIPI CSI-2, RAW10, HDMI, fps | **NOT TESTED** | 실제 사용자 실험 로그 없음 |
| 원래 LK 복구 | **NOT TESTED** | 검증된 복구 방법 확보되지 않음 |

전체 현황 및 원인 구분은 **[docs/STATUS_20261113.md](docs/STATUS_20261113.md)**를 확인하세요.

## e850 UART 자동 실행 프로그램

소스 및 설치 안내: **[tools/uart-oneclick/README_KO.md](tools/uart-oneclick/README_KO.md)**

### 최초 설치

1. GitHub 저장소에서 **Code > Download ZIP**을 누르거나 저장소를 Clone합니다.
2. 압축을 푼 폴더에서 **tools/uart-oneclick/**로 이동합니다.
3. **Install-E850-UART.cmd**를 더블클릭해 설치합니다.
4. 설치기는 **C:\E850-UART**에 소스 파일을 복사하고 사용자 PATH를 설정합니다. Windows System32는 수정하지 않습니다.

### 매번 UART 연결

보드 전원 OFF에서 1.8 V USB-UART를 연결한 다음 Windows 관리자 PowerShell에서:

~~~powershell
e850
~~~

명령은 WSL2 및 USB-UART 전달을 준비하고 Minicom을 실행합니다. **Minicom이 열린 후 사용자가 직접 보드 전원을 켭니다.** 이 프로그램이 보드 전원을 켜거나 Linux를 자동 부팅하는 것은 아닙니다.

- Windows 실행기 로그: C:\E850-UART\logs\
- WSL2 UART 캡처: ~/soc-project/logs/uart/
- Minicom 종료: Ctrl+A 후 X
- 기존 v2는 실보드에서 통신 성공. GitHub의 v2.1은 Minicom 설정 경고를 수정했으며 **변경 후 재시험은 아직 없음**.

## 실험 기록과 계획

- [현재 기능별 상태](docs/STATUS_20261113.md)
- [mmc part 원문](docs/logs/20261113-mmc-part.txt)
- [실험 로그](docs/EXPERIMENT_LOG.md)
- [초기 분석 및 안전한 Bring-Up 계획](docs/BRINGUP_PLAN_20261111.md)
- [교수님 공식 소스](https://github.com/philipdekim-OnD01/e85096-dvs-bringup)
- [학생 DVS Fork](https://github.com/khi103/e85096-dvs-bringup) (2026-11-11 확인 시 교수님 main과 동일 SHA ff875bb8)
- [이전 U-Boot 과제](https://github.com/khi103/e85096-uboot) (변경하지 않음)

## 향후 검증 순서

1. U-Boot 자동 부팅 환경을 읽기 전용으로 확인하고 Linux Image/DTB/Initramfs의 안전한 경로 분석
2. WSL2에서 vendor Linux 5.10 소스, 커널 구성 및 카메라 드라이버 검토
3. 검증된 복구 경로를 확보한 뒤 Linux 실행 단계 검증
4. Linux CPU, IRQ, timer와 OV5647 전원 및 I2C Chip ID 확인
5. MIPI CSI-2 / CSIS DMA RAW10, Bayer 변환, HDMI 실시간 출력 및 fps 측정

**현재 U-Boot를 원래 LK로 되돌리는 검증된 방법이 없으므로, 미검증 파티션 수정, eMMC 쓰기, 플래싱, 환경변수 저장은 하지 않습니다.**

## 저작권과 공개 제한

허락받지 않은 강의자료, 벤더 소스, 펌웨어, Android 및 Linux 시스템 이미지, 인증 정보는 GitHub에 업로드하지 않습니다. 원본 실험 로그를 공개할 때는 개인/장치 식별 정보 포함 여부를 검토합니다. 이 저장소는 학생의 자체 실험 기록과 직접 만든 호스트 스크립트를 관리합니다.

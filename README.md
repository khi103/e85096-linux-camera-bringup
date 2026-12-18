# E850-96 Linux와 OV5647

U-Boot가 설치된 WinLink E850-96에 Debian 12 ARM64를 구축하고 유선 Windows PC에서 OV5647 실시간 컬러 영상을 보는 프로젝트입니다.

**[실습 가이드 시작](docs/START_HERE_KO.md)** · [전체 구성과 원본 출처](docs/RELEASE_COMPOSITION_KO.md) · [부팅·종료 통합 로그 TXT](docs/evidence/03-OV5647-U-Boot-to-Power-down.txt) · [부팅 UART 로그](docs/evidence/ov5647-default-uart-20261217.log#L232) · [U-Boot부터 종료까지의 기록과 RAW·ISP 실측](docs/REPORT_EVIDENCE_KO.md#u-boot부터-전원-종료까지의-통합-기록)

## 처음 설치하는 경우

1. [WSL Ubuntu에서 설치 이미지 만들기](docs/START_HERE_KO.md#3-이미지-한-번에-만들기)에서 커널, Device Tree, 드라이버, 펌웨어, Debian과 앱을 조립합니다.
2. [신규 장비 설치](release/ov5647/INSTALL_KO.md)에서 기존 자료와 복구 경로를 확보한 뒤 파티션과 부팅 조건을 확인합니다. **userdata 쓰기는 기존 데이터를 지웁니다.**
3. [최초 등록과 접속](release/ov5647/REMOTE_KO.md)에서 보드 시각, Wi-Fi, 사설망, SSH 키와 PC 실행기를 설정합니다.

PC에서 3 GiB ext4와 Fastboot용 sparse를 만들고 전체 복원과 파일 구성을 확인했습니다. 새 이미지의 신규 보드 설치·첫 부팅·복구와 Windows 새 로그인 직후의 자동 접속은 미시험입니다. 사용자의 개인 이미지와 계정 정보는 배포하지 않습니다.

## 등록을 마친 장비의 일상 사용

[기존 보드의 독립 전원 시험](docs/REPORT_EVIDENCE_KO.md#기본-설정에서-수집한-두-부팅의-증거)에서 DC와 OV5647만 연결하고 POWER를 한 번 눌렀습니다. Wi-Fi에 자동 연결된 보드에 로그인된 유선 Windows PC의 대기 실행기가 접속해 Xfce를 열었습니다. 보드에 UART, USB, HDMI가 필요하지 않았습니다.

| 바탕화면 항목 | 동작 |
| --- | --- |
| OV5647 Camera | RAW10을 NumPy와 LUT로 변환해 표시합니다. 보드 앱에서 19.60 fps를 측정했습니다. |
| OV5647 ISP | 하드웨어 ISP와 MCSC를 사용합니다. 보드 앱에서 19.83 fps를 측정했습니다. |
| Home · File System | Thunar로 파일을 엽니다. 영구 보관할 작업은 사용자 홈 또는 PC에 저장합니다. |
| Power Off | 촬영과 작업을 마치고 확인창에서 정상 종료합니다. 뷰어 창의 X는 원격 접속만 종료합니다. |

카메라는 아이콘을 선택할 때 시작합니다. 한 경로를 닫아 센서가 해제된 뒤 다른 경로를 사용합니다. [ISP·RAW 측정과 문제 해결 과정](docs/archive/20261217-isp-vblank_KO.md)에 수신과 표시, 절전 복귀 결과가 있습니다.

## 개발과 검증 자료

- [모듈 의존성·서비스·펌웨어 표](release/ov5647/README.md)와 [벤더 원본·기여자·커널 패치](release/ov5647/kernel/README.md)를 제공합니다.
- [실험 이력](docs/EXPERIMENT_LOG.md)과 [기능별 증거](docs/REPORT_EVIDENCE_KO.md)에 기존 실기 결과와 PC 검사 범위를 기록했습니다.
- [최신 인수인계](docs/HANDOFF_KO.md), [협업 규칙](AGENTS.md), [스크립트 검증 규칙](docs/SCRIPT_ENGINEERING_KO.md)을 확인한 뒤 개발을 이어갑니다.
- [DVS 개발](https://github.com/khi103/e85096-linux-dvs-bringup)은 별도의 비공개 저장소입니다. 접근 권한이 필요합니다. 이 OV5647 구성에서 보드 Ethernet, Bluetooth와 NPU는 검증 대상에서 제외했습니다.

원저자의 저작권·라이선스와 기여자 표기를 유지합니다. 사용 조건이 있는 파일은 해당 원본 출처에서 취득합니다. 강의 자료와 이전 개인 실험 폴더를 설치 입력으로 요구하지 않습니다.

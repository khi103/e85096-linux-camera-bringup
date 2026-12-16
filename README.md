# E850-96 Linux·카메라 구축

이번 프로젝트는 OV5647 영상 구현을 먼저 검증하고 센서를 교체한 뒤 DVS를 검증합니다. Bluetooth, NPU, 보드의 Ethernet은 최종 검증에서 제외합니다. 유선 PC에서 Wi-Fi 보드를 원격 제어하는 구성은 유지합니다.

설치된 U-Boot에서 WinLink E850-96의 Debian 12 ARM64 시스템을 구축하고 프로젝트에 필요한 주변장치와 OV5647·DVS 센서를 검증합니다. 개발 환경은 Windows 11과 WSL2 Ubuntu 24.04입니다.

## 처음 시작하는 분

1. [실습 가이드](docs/START_HERE_KO.md)에서 보드·호스트 준비, 소스 출처와 구축 순서를 확인합니다.
2. [배포 구성과 재현 조건](docs/RELEASE_COMPOSITION_KO.md)에서 커널, Device Tree, 모듈 ABI, 펌웨어, rootfs, OV5647·DVS 프로필의 구성과 남은 입력을 확인합니다.
3. 보드 연결과 설치 전에 [UART 연결 안내](tools/uart-oneclick/README_KO.md)와 [설치·복구 안전 조건](docs/INSTALLATION_GATE_KO.md)을 확인합니다.

## 현재 확인된 기능
학생 보드에서 Debian eMMC 부팅, CPU 8개, USB ACM, HDMI 출력, GPU OpenCL, OV5647 RAW와 제한된 HDMI 소프트웨어 컬러 출력을 확인했습니다. 정상 재부팅으로 [I²C 수정과 debug-kinfo 자동 기동](docs/archive/20261215-platform-install_KO.md), Wi-Fi Enterprise 자동 인증과 DHCP, 유선 PC의 인증된 SSH 및 원격 GUI 연결도 확인했습니다.

[ITMON 일반 부팅](docs/archive/20261215-itmon-activation_KO.md)에서 결합과 두 인터럽트 등록을 확인했습니다. [CPU 초기화와 OV5647 포트 수정](docs/archive/20261216-dm-ready_KO.md)을 기본 부팅에 적용했습니다. 부하 시험에서 두 CPU 정책이 각각 12개 동작점을 모두 사용했습니다. [Windows 원격 화면과 입력](docs/REPORT_EVIDENCE_KO.md)을 확인했고 Xfce 바탕화면과 패널에서 파일 관리자를 열 수 있습니다.

[USB 초기화 동기화 및 관리자 복구](docs/archive/20261216-reset-prep_KO.md)를 학생 보드의 RAM 부팅에서 확인했습니다. USB ACM과 키 기반 SSH에서 관리자 명령을 실행했습니다. 기존 eMMC의 기본 부팅 파일은 보존했습니다.

[OV5647 카메라 앱](docs/archive/20261216-camera-service_KO.md)은 시험 부팅에서 Xfce 아이콘으로 실행하고 창을 닫아 촬영을 끝냅니다. 소프트웨어 컬러 화면이 초당 약 20회 갱신됐습니다. 기본 부팅 후 [CAM 주파수 전환 시험](docs/archive/20261216-cam-request_KO.md)에서 7.255초 동안 137장을 수신하고 132회 표시했습니다. [하드웨어 ISP 개발 재개와 미해결 조건](docs/archive/20261216-isp-resume_KO.md), [커널 패닉·복구](docs/archive/20261216-isp-remaining_KO.md)는 별도로 기록했습니다.

[OV5647 구성을 기본 부팅 경로에 적용](docs/archive/20261216-ov-fit-trial_KO.md)한 뒤 정상 재부팅했습니다. UART로 명령을 보내지 않아도 Debian과 Wi-Fi가 기동하고 로그인된 유선 Windows PC에서 원격 Xfce 뷰어가 자동으로 연결됐습니다. 카메라는 사용자가 바탕화면 아이콘을 눌러 시작합니다. USB와 UART는 관측용으로 연결된 상태였습니다. 독립 DC 전원에서 POWER 한 번으로 원격 제어까지 복귀하는 시험, 새 PC 로그인, DVS 이벤트와 별도 보드의 독립 재현은 남아 있습니다. [최신 인수인계](docs/HANDOFF_KO.md)에서 진행 상황을 확인할 수 있습니다.

## 소스와 검증 자료

- [실험 기록](docs/EXPERIMENT_LOG.md)에서 실행 코드, 입력·출력, 변경 이유와 실패 복구 이력을 찾을 수 있습니다.
- [보고서 검증 증거](docs/REPORT_EVIDENCE_KO.md)에서 실제 로그·측정·영상 자료와 최종 통합 시험에서 확보할 항목을 확인할 수 있습니다.
- [스크립트 검증 표준](docs/SCRIPT_ENGINEERING_KO.md)과 [저장소 협업 규칙](AGENTS.md)은 개발과 장비 검증에 적용됩니다.

원본 벤더·업스트림 소스와 교수님 참고 구현, 학생 변경의 출처를 구분해 기록합니다. 각 원본의 저작권·라이선스와 기여자 표기를 따릅니다. 배포가 제한된 강의자료, 소스, 펌웨어 및 시스템 이미지와 비공개 실험 원본·자격증명은 GitHub에 게시하지 않습니다.

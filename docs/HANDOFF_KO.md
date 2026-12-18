# E850-96 Bring-up: 최신 체크포인트

## 현재 재개 지점 (2026-12-18 16:08 KST)
- [03 통합 기록과 RAW·ISP 실측](REPORT_EVIDENCE_KO.md#u-boot부터-전원-종료까지의-통합-기록). 실기 부팅 저널에서 기동 완료 44.653초와 53초 이후 기록을 확인했다. 원문은 WSL 개인 폴더 `~/.local/share/e850-evidence/OV5647-20261217-default/`에 있다. Git에는 동일 내용을 복호화할 수 있는 암호화 파일만 보관하며 암호는 개인 폴더의 `03-OV5647-U-Boot-to-Power-down.txt.passphrase`에 있다. 원본과 암호를 외부에 게시하지 않는다. `v1.0.0`은 `1a45db4`로 유지한다.
- [d194a8a](https://github.com/khi103/e85096-linux-camera-bringup/commit/d194a8a86d9a62dfd6286d60b7d41b20926e828c)에서 Xfce용 e850-nv12.so만 0644로 고치고 PC 이미지를 재생성했다. 일반 계정의 ARM64 시험에서 구본의 Permission denied를 재현하고 수정본의 실제 로드와 NV12 세 색 변환을 확인했다. 데스크톱 12개와 관리자 전용 4개를 검사했다. 기존 정상 보드에 권한 변경이나 재설치를 하지 않는다.
- [실측 구성과 설치 준비](../release/ov5647/README.md) PC 설치본 조립과 확인을 마쳤다. [실습 절차](START_HERE_KO.md), [전체 구성](RELEASE_COMPOSITION_KO.md), [설치](../release/ov5647/INSTALL_KO.md), [첫 등록](../release/ov5647/REMOTE_KO.md)을 연결했다. 기존 실기 결과를 유지하고 새 보드에 쓰지 않았다.
- [최종 ISP·RAW와 기본 부팅 기록](archive/20261217-isp-vblank_KO.md), [실험 기록](EXPERIMENT_LOG.md), [원본을 비식별 처리한 UART 로그](evidence/ov5647-default-uart-20261217.log#L232). 29d7031의 재부팅과 8d700b8의 DC 단독 부팅은 별도다. 원본 보존 직후의 RAM 검증 부팅을 종료하고 74bba0b에서 사용자가 다시 POWER로 기존 Debian 및 원격 GUI 복귀를 확인했다. 실제 전원과 케이블은 다음 동작 전에 확인한다. 자료 정리를 위해 통과한 시험을 반복하지 않는다.
- [증거 자료](REPORT_EVIDENCE_KO.md). UART 원본과 Minicom 구간은 WSL 개인 보관소에 있고 사용자 촬영 사진은 사용자가 보유한다. 원본·키·장치 고유값은 공개하지 않는다.
- Bluetooth·NPU·보드 Ethernet은 사용자 결정으로 제외했다. DVS는 [독립 저장소](https://github.com/khi103/e85096-linux-dvs-bringup)에서 진행한다. 물리 교체 전에는 완전 전원 격리가 필요하다. 두 세션에서 동시에 보드를 조작하지 않는다. 실험 중단은 전 동작 76°C 이상이며 TMU와 DVFS 보호는 유지한다.

## 현재 부팅과 복구

- 66dd2c0 이후 실제 기본 경로는 eMMC p24 ext4의 /boot/Image-r3(7d85aad0…), /boot/e850-r3-tmu-trial/ov5647.dtb(30f86673…), trial-initramfs.cpio.gz(1517cafd…)다. /boot/e850-isp-vblank-1517cafd 아래에 직전 b6609ba6…를 보존했다. 이름으로 판정하지 않는다. U-Boot 2026.01-dirty의 저장 환경을 바꾸지 않았다.
- 기본 경로에서 Wi-Fi·사설망·SSH·Xvnc·Xfce와 두 아이콘이 자동 준비된다. 로그인된 유선 Windows PC에서 대기 중인 실행기가 연결한다. 사용자가 원하는 카메라 아이콘을 선택한다. 이전 독립 RAW 서비스 대신 e850-isp@e850 및 e850-isp-icon@e850이 두 경로를 담당한다.
- [첫 부팅 시각과 인증](START_HERE_KO.md#dc-차단-뒤-첫-wi-fi-인증을-위한-시각-복원), [종료와 바탕화면](START_HERE_KO.md#원격-화면에서-파일-열기와-보드-종료). 사용자 동작이 필요한 경우에만 안내한다. 실물 쓰기 전에 복구 파일·환경·온도·저장소·독립 관찰 경로를 다시 확인한다.
- [과거 실험의 순서와 당시 복구 상태](https://github.com/khi103/e85096-linux-camera-bringup/blob/ababae2d26e3922e50e7650e2994a311ccfbbd43/docs/HANDOFF_KO.md)는 이전 시점의 기록이다.

## 설치 파일과 작업 경계

- [조립 및 검사](START_HERE_KO.md)의 수정 설치본 12개는 WSL 개인 폴더 `~/.local/share/e850-releases/ov5647-d194a8a/`, PC 읽기 기준은 형제 폴더 `readback-d194a8a/`에 있다. 179461f는 결함 재현용으로만 보존한다. 새 UUID, 암호, 부팅 설정과 기준표는 같은 조립 결과끼리 사용한다. 검증한 통합 빌드와 Debian 캐시를 재사용했다. 새 PC에서 한 번에 빌드한 실적은 없다.
- d6772d8의 [읽기 도구](../tools/debian-rootfs/e850-verify-installed-rootfs.py)는 새 파일로 PC 기준 192개를 만들었고 기존 UART 응답을 재생했다. [신규 설치](../release/ov5647/INSTALL_KO.md)와 [첫 로그인·접속](../release/ov5647/REMOTE_KO.md)은 실물 미시험이다. 사용자 지시로 새 보드 설치·복구 실증을 진행하지 않는다.
- 기존 장비의 개인 복사본 `~/.local/share/e850-evidence/E850-96-Original.ext4`는 p24 앞의 Linux 3 GiB다. 전체 파티션이나 U-Boot·환경의 원본으로 사용하지 않는다. 기존 정상 보드의 설정을 덮어쓰거나 자료 정리를 위해 다시 부팅하지 않는다.

## 기능별 검증 현황

필수 기능과 공통 의존성, 선택 장치를 구분한다. 이전 장치 목록과 실험 이력은 [실험 기록](EXPERIMENT_LOG.md) 및 8289f33에 보존했다. 배포 제한 및 안전 조건은 그대로 유지한다.

| 기능 | 확인 근거 | 남은 검증 | 상태 |
| --- | --- | --- | --- |
| EMS | provider·tables·scheduler 준비, policy_failed N, CPU 8개 | 장기 부하 안정성 | 기본 동작 통과 |
| TMU | LITTLE0·1·G3D 온도, step_wise 각 8개 연결 | EMS 표 24개 확인. DTM 보정표 없음, 임계 온도 강제 시험 안 함 | 온도 실측 통과 |
| CPUFreq/DVFS | schedutil 정책 2개·각 12개 OPP, PMIC 설정 변화 | 물리 전압은 미계측 | 제한 부하 전환 실측 통과 |
| CPU8 Debian·저장소 | CPU0–7, eMMC p24 ext4, 독립 기동과 정상 종료 | 장기간 안정성 | 실기기 통과 |
| USB·네트워크 | ACM, Wi-Fi·DHCP, Tailscale, 유선 PC SSH/SFTP·자동 GUI | 송신 큐 후보의 실효성, PC 로그인 직후 자동 대기 | 독립 기동과 제어 통과 |
| OV5647 | RAW 수신 62쌍, Xfce 60회 표시 19.60 fps와 독립 부팅 시 사용자 영상 확인 | 장기 안정성 | 소프트웨어 실시간 컬러 통과 |
| 카메라 DVFS | CAM 650000 → ISP 690000 또는 RAW 670000 → 650000 kHz | 물리 전압 별도 | 전환·복귀 통과 |
| 하드웨어 ISP | [VTS 1050](archive/20261217-isp-vblank_KO.md), 연속 643쌍, Xfce 418회 표시 19.83 fps, 독립 전원 실영상 | 자동 보정 품질 및 장기 안정성 | 프리뷰 통과 |
| HDMI | 브리지 115회 쓰기, 실물 RGB와 tty1 표시 | HPD 불일치 원인 미확정. GPA2[4] 풀다운 변경 후보는 실물 미적용 | 실물 출력 통과, 감지 미해결 |
| GPU | Mali-G52 OpenCL 3.0 벡터 256/256, CPU 대체 없이 정리 | 지속 부하와 렌더링은 별도 | 기본 연산 통과 |
| DVS | 전용 모듈과 DT 호스트 검증 | OV5647 완료 후 완전 전원 격리 및 센서 교체, 이벤트 수집 | 보류 |

[실습 가이드](START_HERE_KO.md), [배포 구성](RELEASE_COMPOSITION_KO.md), [스크립트 검증 규칙](SCRIPT_ENGINEERING_KO.md)을 사용한다. 최종 보고서에서 기존 실측과 신규 설치본의 PC 검사 범위를 구분한다.

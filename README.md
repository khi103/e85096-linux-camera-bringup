# E850-96 Linux and OV5647 Camera Bring-Up

Windows 11 + WSL2 Ubuntu 24.04 호스트에서 WinLink E850-96(Exynos850)의 Linux 부팅과 OV5647 이미지 센서 구동을 단계별로 검증하는 실습 프로젝트입니다.

> **최종 갱신: 2026-12-07 (KST)**. EXP-093 STEP 5-9-10-26-8-6까지 학생 보드에서 자동 Read-only Rootfs 검증 완료. 기존 Linux 5.10 RAM 부팅/USB ACM Root Shell 성공에 이어 Debian 12 통합 이미지의 eMMC userdata(p24) Flash(66/66), 설치 영역 3 GiB CRC32 Readback(192/192), U-Boot ext4 부팅 파일 3개 적재/CRC 비교 PASS. STEP 5-9-10-26-3에서 신규 Debian 호환 kernel 및 target USB ACM 초기화 성공, 첫 Linux read-only root verify는 USB helper 인자 덮어쓰기로 중단됐으나 STEP 5-9-10-26-6-6-2 수정 Initramfs 실기기에서 USB setup-only/MMC 초기화/Primary GPT/p24 인식 PASS. Root identity FAIL 원인도 STEP 5-9-10-26-6-8에서 BusyBox tr의 공백 문자 클래스 처리 오류로 확인(실제 첫 4KiB 및 UUID 일치, 수정 pipeline RAM 시험 PASS). STEP 5-9-10-26-6-9 수동 ext4 ro,noload mount 실기기 PASS(/tmp/rocheck, ro,norecovery). STEP 5-9-10-26-6-10 Debian 12.15 root contents 및 unmount PASS(수동 read-only 전체 검증 완료). 두 오류를 수정한 Initramfs의 실제 RAM 부팅에서 8.038768s READ-ONLY ROOT VERIFY PASS; no switch_root 확인. Rootfs 식별/ro,noload mount/내용 검사/unmount 및 ACM shell PASS. systemd/POWER 버튼 독립 자동 부팅/HDMI/OV5647 실제 영상은 미검증. 교수님 LK 기반 보드 결과와 학생 실측 결과를 구분합니다.

**2026-12-07 최신 결과: STEP 28-3 실제 Debian 12 systemd 및 eMMC p24 RW root/ACM root login PASS. 독립 POWER 부팅은 아직 미검증. 최신 판정은 [HANDOFF](docs/HANDOFF_KO.md) 우선.**

## 현재 상태 및 빠른 시작

- **[새 대화 인수인계 및 최신 체크포인트](docs/HANDOFF_KO.md)**: 다음 실험 단계, 실제 검증 상태, 안전 조건, 고정 재개 프롬프트. [협업 및 체크포인트 갱신 규칙](AGENTS.md)에 따라 실험 결과마다 갱신합니다.

| 항목 | 상태 |
| --- | --- |
| U-Boot / WSL2 / Minicom | PASS |
| Vendor Linux 5.10.157 및 144개 module 빌드 | PASS |
| No-CQE RAM Boot / COM12 ACM root shell | PASS |
| OV5647 runtime DT / I2C client 7-0036 등록 | PASS (물리 I2C 응답 아님) |
| OV5647 driver binding/Chip ID/CSI/영상 | NOT TESTED |
| Debian 12 ARM64 rootfs | HOST PASS (3 GiB 원본 host image, e2fsck 및 SHA256 확인; 별도 통합 사본을 보드 설치에 사용) |
| Debian 통합 설치 이미지 | HOST PASS (신규 kernel/144 module/42 early module/boot files; 3 GiB ext4); userdata(p24) 설치 검증 별도 |
| 설치용 Sparse 및 Readback 기준 | HOST PASS (sparse 1092444344 B, 192 CRC32 기준) |
| 실제 eMMC userdata Flash | PASS (66/66 Sending/Writing OKAY, FLASH_EXIT=0; 139.129 s) |
| 실제 설치 영역 Readback | PASS (16 MiB x 192, 3 GiB CRC32 일치; 전체 eMMC/암호학적 동일성 검증 아님) |
| U-Boot eMMC /boot 적재 | PASS (`mmc 0:18`, Image/DTB/initramfs 크기 및 CRC32 일치; Linux는 `/dev/mmcblk0p24`) |
| eMMC 적재 신규 Debian 호환 kernel / target USB ACM | PASS (STEP 5-9-10-26-3, Linux 5.10.157-debian, USB CONFIGURED/ACM shell ready) |
| Linux read-only root verify / Debian systemd | AUTOMATED READ-ONLY ROOT VERIFY PASS (8.038768 s kernel timestamp; USB/identity-fixed RAM initramfs, 42 modules, primary GPT/p24, UUID, ext4 ro,noload, contents, unmount, ACM); SYSTEMD BOOT PASS (STEP 28-3) |
| HDMI Linux 화면 / 영구 부팅 | NOT TESTED; 기존 U-Boot 자동 부팅 실패 이력 |
| eMMC | No-CQE primary GPT/일부 read 및 U-Boot 설치 영역 readback PASS; alternate GPT/장시간 backup panic/복구 가능성 미해결 |

- **[시스템 구성과 독립 재현 가이드](docs/SYSTEM_REPRODUCTION_KO.md)**: 아키텍처, 출처/commit, 파일 구성, 현재 상태, 재현 방법, 남은 제약.
- **[Debian rootfs 구축 스크립트](tools/debian-rootfs/e850-build-debian-rootfs.sh)**: 기존 학생 kernel/modules를 유지하고 host에서만 이미지 생성. 기존 완료 이미지는 보존하며 불필요한 재빌드 금지.
- **[영구 부팅 설계 입력 수집기](tools/debian-rootfs/e850-collect-boot-inputs.py)**: 실제 initramfs와 rootfs/Kernel 구성 및 재현 증거를 호스트에서 확보.
- **[저장장치 기반 Debian 부팅 설계](docs/STORAGE_BOOT_DESIGN_KO.md)**: 실제 Stage1 소스 검토, systemd 설정 차이, 저장장치 접근 비활성화 상태의 boot 후보 생성 코드.
- **[설치 및 Cold Boot 검증 계획](docs/INSTALLATION_GATE_KO.md)**: 실제 통합 이미지 해시, 설치 승인/복구 조건, 수동 부팅과 자동 부팅 검증 순서.
- **[기존 Stage1 원본 7개 파일](initramfs/recovery-stage1/)**: 실제 복구 archive와 일치 확인한 스크립트 및 plan.
- **[실험 로그](docs/EXPERIMENT_LOG.md)** 및 **[상태 기록](docs/STATUS_20261113.md)**: 실행 결과/오류/후속 계획.
- 개인 fork 없이 접근 가능한 교수님 원본에서 정확한 reference commit을 취득하는 방법은 재현 가이드 참조. 전체 config/patch/firmware 및 실제 cold boot까지 신규 환경에서 재현 검증된 것은 아님.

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

**2026-12-07 STEP 27 사전 점검 결과 수집 완료:** target 7/7, eMMC inflight 0 0, LDFW 후보/ENV 설정 확인. 실제 systemd 부팅 PASS; 영구 부팅 미검증. 다음은 별도 승인 및 물리 접근 조건에서 [Fastboot 재개 부팅 스크립트 v3](tools/debian-rootfs/e850-boot-v3.py)로 STEP 28 수행. 최초 v1은 version 명령 입력 혼입으로 중단되었고 실제 부팅 미수행; v2 UART/적재/attach 성공, device 목록 해석 오류로 중단; v3 동일 Fastboot 세션 재개. 자세한 최신 상태와 실행법은 [HANDOFF](docs/HANDOFF_KO.md). 전체 eMMC backup/복구는 미확립이며 추가 flash/saveenv/firmware 쓰기는 금지.

1. 완료된 호스트 산출물/manifest, recovery 이미지 및 기존 UART/부분 eMMC/GPT backup 보존. 검증된 userdata 설치 및 CRC32 Readback/부팅 파일 적재는 반복하지 않음.
2. 완료된 EXP-093 STEP 5-9-10-26-8-6: [USB 수정](tools/debian-rootfs/e850-fix-storage-initramfs.py) 및 [identity 수정](tools/debian-rootfs/e850-fix-root-identity.py) 후 실제 ARM64 회귀시험 및 RAM 부팅 자동 Read-only Rootfs 검증 PASS. 동일 verify 반복 불필요. 수정 archive의 영구 설치는 미수행.
3. LDFW/TRNG 및 저장장치 쓰기/복구 조건 검토 후 별도 승인에 따라 `e850.storage=boot` 및 Debian systemd handover 실측. 일반 mount/systemd에서 쓰기 가능.
4. 수정 boot artifact 영구 설치 및 U-Boot 환경 backend/저장 위치/복구 검증 후 자동 bootcmd 구성, 물리 POWER cold boot 검증.
5. 필요한 검증된 driver/service 자동 초기화, HDMI Linux 화면, OV5647 I2C Chip ID/CSI RAW 수집.
6. DVS sensor/driver/데이터 경로 확장 및 응용 프로그램 검증.

**2026-12-07 현재 설치 및 적재 검증은 PASS, 첫 verify 부팅에서 USB helper 오류로 MMC 검증에 도달하지 못한 원인을 확인했습니다. 수정 Initramfs 호스트 및 실기기 시험에서 USB Helper 오류 해결과 MMC/p24 인식 PASS를 확인했습니다. Root identity 실패 원인은 BusyBox tr 처리 오류로 확인됐으며 수정 추출 방식은 실제 RAM snapshot에서 PASS입니다. 별도 수동 read-only mount, Debian 12.15 root contents, unmount 및 idle I/O까지 PASS입니다. 두 오류 수정 후보의 실제 RAM 부팅 및 자동 Rootfs 검증까지 PASS입니다. 기존 eMMC /boot 원본은 보존된 상태로 systemd/영구 부팅 전 LDFW/TRNG 및 쓰기/복구 조건을 검토합니다. 기존 userdata 삭제 의사 기록과 별도 실습 승인/완전한 백업 및 복구 가능성은 구분합니다. 추가 flash/erase/GPT 수정/boot0/boot1 쓰기/saveenv/임의 재부팅 및 위험한 driver 적재는 금지하며, 원본 eMMC DTB의 storage=off 설정을 보존합니다.**

최신 근거: [실험 로그 STEP 5-9-10-25-3](docs/EXPERIMENT_LOG.md#step-5-9-10-25-3-emmc-ext4-부팅-파일-직접-읽기-및-crc-검증-성공-2026-12-07-kst), [설치 및 Cold Boot 검증 계획](docs/INSTALLATION_GATE_KO.md).

## 저작권과 공개 제한

허락받지 않은 강의자료, 벤더 소스, 펌웨어, Android 및 Linux 시스템 이미지, 인증 정보는 GitHub에 업로드하지 않습니다. 원본 실험 로그를 공개할 때는 개인/장치 식별 정보 포함 여부를 검토합니다. 이 저장소는 학생의 자체 실험 기록과 직접 만든 호스트 스크립트를 관리합니다.

# E850-96 Bring-up: 새 대화 인수인계 및 최신 체크포인트

- 기준: 2026-12-07 15:01 KST, STEP 28-2 Fastboot parser 오류.
- 저장소: khi103/e85096-linux-camera-bringup, main (private).
- STEP 26 실험 증거 commit: [8e29a0be98179a1b1269ccb4225335b560fec4dc](https://github.com/khi103/e85096-linux-camera-bringup/commit/8e29a0be98179a1b1269ccb4225335b560fec4dc).
- 완료: STEP 27 및 STEP 28-2 Kernel/DTB 적재/USB attach. 다음 STEP 28-3 동일 Fastboot 세션 재개 (systemd NOT RUN).
- 접근 범위: 이전 대화의 전체 원문 및 원본 첨부는 새 대화에서 직접 확인되지 않았다. 이전 분석이 저장된 GitHub 기록을 근거로 인계한다. 로컬 보드/WSL 파일은 사용자가 실행하고 제출한다.

## 새 대화에서 사용할 고정 프롬프트

> SoC설계 프로젝트의 E850-96 Linux/OV5647/DVS Bring-up 작업을 이어서 진행하자. GitHub khi103/e85096-linux-camera-bringup의 최신 main에서 AGENTS.md와 docs/HANDOFF_KO.md를 먼저 읽고 실제 HEAD와 최신 실험 기록을 대조해. 이미 PASS인 실험은 반복하지 말고, 마지막 완료 단계 다음의 미완료 단계부터 이어서 진행해. Windows PowerShell/WSL/U-Boot/target shell 명령을 구분하고 안전한 검증 단위로 묶어서 제시해. 내가 결과를 제출하면 근거 기반으로 판정하고 실험 기록 및 HANDOFF_KO.md를 다음 명령 제시 전에 GitHub에 갱신하고 commit을 확인해. 호스트 시험과 실보드 시험, 교수님 결과를 구분하고 위험한 저장장치 작업은 별도 승인과 안전 게이트 없이 수행하지 마. GitHub에 없는 원문이나 미수행 실험을 확인했다고 말하지 마.

## 1. 최종 목표와 현재 위치

POWER 버튼만으로 E850-96에서 U-Boot -> Linux vendor 5.10 -> Debian 12 systemd -> 필요한 드라이버/서비스 자동 초기화 -> HDMI/OV5647 이미지 획득 -> DVS로 확장하는 독립 시스템. 교수님은 LK 기반 참조 시스템을 사용하며 학생은 이미 U-Boot를 설치한 별도 경로이다.
- U-Boot 2026.01-dirty, UART/WSL, Linux build, RAM-only boot, USB ACM root shell: PASS.
- Debian 호환 kernel 및 144개 full modules/42개 early modules 통합: HOST PASS, 신규 kernel 실보드 RAM boot PASS.
- eMMC userdata(p24) 설치: 66/66 Fastboot write ACK, exit 0, 139.129 s; 3 GiB 설치 영역 16 MiB x 192 CRC32 readback PASS. 전체 eMMC나 암호학적 동일성 증거 아님.
- U-Boot /boot 3개 파일 실제 ext4load/CRC PASS. U-Boot 파티션 번호 16진수이므로 mmc 0:18, Linux /dev/mmcblk0p24.
- OV5647 runtime DT 및 I2C client 7-0036 등록 PASS. 실제 ACK/Chip ID 0x5647/driver binding/CSI/영상은 NOT TESTED. I2C bus는 실제 컨트롤러/DT 기준으로 확인.
- USB helper 요청 mode 덮어쓰기 및 BusyBox tr 공백 클래스 처리 두 오류 수정 후 자동 rootfs verify PASS. 원래 eMMC /boot archive는 보존되고 수정본은 RAM-only.
- systemd handover, 수정 artifact 영구 설치, bootcmd/saveenv, 독립 POWER cold boot, HDMI 화면, 실제 OV5647 영상, DVS: NOT TESTED.

## 2. 마지막 근거와 보드 상태

최종 원본 로그: e850-runtime-20261207-142159-84dd8d5c2387.log, 108327 B, 1604행, SHA256 418c871cf88f7b21c12ff4f4f69d5740a333f591dfe44132fcc203687598f984. 이전 대화에서 검증 후 요약이 EXPERIMENT_LOG 마지막 STEP 5-9-10-26-8-6, STATUS 274, INSTALLATION_GATE 35에 기록됨. 원본 전문은 미업로드.

- 12/12 runtime 명령 rc=0, 42 modules; e850.stage1=storage e850.storage=verify root=/dev/mmcblk0p24.
- USB ACM setup complete/no host wait 6.308689 s; END mmc 6.971425 s, primary GPT/p24 인식.
- 8.011231 s Root identity matched: /dev/mmcblk0p24.
- 8.018404 s EXT4-fs mounted filesystem without journal. Opts: noload.
- 8.038768 s READ-ONLY ROOT VERIFY PASS; no switch_root. 시간은 kernel timestamp, POWER-to-boot 시간 아님.
- PID1 stage1-storage, ACM uid0 shell, /proc/mounts rootfs/proc/sysfs/devtmpfs/configfs만, 대상 ext4 정상 unmount. 마지막 상태에서 전원/FTDI/COM12 유지. 현재 연결은 다음 실험에서 확인. Minicom 마지막 출력 정지는 UART 누락 및 recovery shell 대기로 설명 가능, 자동 verify 반복 불필요.
- 최신 dmesg에서 panic/Oops/Call trace/block I/O error/CQE timeout 미관찰. FMP/SMU SMC -1/access control failure, alternate GPT invalid 재현; TRNG SMC -1/No RNG device 이전 boot log에서 재현. 장시간 읽기/쓰기 안정성 및 완전 복구 미확립. 이번 inflight 미조회.
- 이전 UART 파일 e850-20261207-identityfix-boot.log, 23137 B, SHA256 3364a65514c4738d91078ee927d806724659779cccc1244ceec75025ffec75f7.

## 3. 환경 및 검증 산출물

- Windows 11 / WSL2 Ubuntu 24.04 / Minicom 115200 8N1, 기존 FTDI USB-UART 1.8 V, target USB ACM COM12 (1d6b:0104). 기존 PowerShell SerialPort 변수 $p. BUSID는 재연결 때 다시 확인. FTDI와 Fastboot gadget을 혼동하지 않는다.
- WSL ~/soc-project/linux510-vendor (vendor source base 3b6b9ca5103485746684be1921bc01c0c04c8420), ~/soc-project/linux510-out-base (원본과 후보 유지), reference checkout ff875bb8fa31bfece6f6b1e937374761fea31170.
- 신규 kernel release: 5.10.157-debian-g3b6b9ca51034-dirty. Root UUID 91c58707-3ba3-4eff-9441-f4288b5426e1.
- OUT/debian-integrated-fzq_8b47 및 OUT/flash-prep-gS79HJ (OUT=~/soc-project/linux510-out-base). 원본 rootfs 및 sparse/CRC reference 보존.
- 수정 archive: OUT/storage-identityfix-ysudvdoi/initramfs-e850-storage-identityfix.cpio.gz, 2336458 B (0x23a6ca), CRC32 8273166c, SHA256 60a7f618f458d86d508a0413ec18a1742220cfa01438d367f9240d2ba42bffcf. 실제 RAM stage/verify PASS, 영구 설치 NOT RUN.
- eMMC /boot/Image: 46926148 B, CRC32 fb52d892, RAM 0x80000000; /boot/e850-storage-disabled.dtb: 161412 B, CRC32 8c6182ea, RAM 0x8c000000; 기존 /boot/initramfs-e850-storage.cpio.gz: 2336451 B, CRC32 bb264508, 수정 archive RAM 주소 0x8c300000.
- 검증된 RAM FDT bootargs: maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage dummy_hcd.num=0 e850.vbus=1 e850.storage=verify root=/dev/mmcblk0p24. fdt_high/initrd_high=0x90000000. 이 값은 재현 참고용이지 지금 재실행하라는 뜻이 아니다.

## 4. STEP 27 완료 및 STEP 28 UART 오류 수정 (systemd NOT RUN)

사용자 실제 첨부 e850-preflight-20261207-144142-b14c81e0090c.log: 3880 B, Python splitlines 130행, SHA256 1e40d8272befb66b47c3d92e58a551bde1d5449ad11b8ab39d77c9036645e553. STEP 5-9-10-27 target 7/7, HOST_SECTION_RC 0 전부, HOST_PROBE_RC 0, TARGET/HOST_CAPTURE_COMPLETE True. release 5.10.157-debian-g3b6b9ca51034-dirty, storage=verify/root=/dev/mmcblk0p24, mounts RAM rootfs/proc/sysfs/devtmpfs/configfs만. entropy_avail=36, /dev/hwrng character 10:183 존재(실제 TRNG readiness 미입증), mmcblk0 inflight=0 0, boot1 force_ro=1(Linux 정책). WSL LDFW 후보 ~/soc-project/e850-96-dltool/images/ldfw.img, U-Boot ~/soc-project/u-boot/.config 실제 ENV_SIZE=0x10000, ENV_OFFSET=0x0, ENV_OFFSET_REDUND=0x10000, ENV_IS_IN_MMC=y, ENV_MMC_DEVICE_INDEX=0, ENV_MMC_EMMC_HW_PARTITION=2; 상대 end 설정 및 DT/SW partition 사용 안 함. CMD_BOOTI/CRC32/FASTBOOT/SOURCE/EXT4/FS_GENERIC=y. HOME LDFW/config find SEARCH_RC=1이므로 검색 완전성 미확립; Public find rc=0/후보 없음. 수정 archive 정확한 크기 2336458 B 확인, 이 로그에서 내용 해시 재확인하지 않음. STEP 27 **사전 점검 결과 수집 완료**, 저장장치/firmware 안전성 전부 PASS 아님. 전체 backup/alternate GPT/FMP/SMU/TRNG 미해결. 기존 3GiB 설치/CRC/자동 verify PASS 유지. 로그 전문 미업로드.

STEP 28 최초 시도: 사용자 실제 STEP 28 최초 스크립트 실행: BOOT 입력 후 version 단계에서 STOP: Wrong U-Boot. 첨부 e850-systemd-boot-20261207-145441-3c6e9f.log 312 B, SHA256 b929996213e65a023e716f9e9d97d858a25768617030f024fcc5726252956d54. version echo 뒤 Unknown command ESC[29 / 110Rversion 및 => 확인. 이전 동일 유형 UART 입력 혼입 재현; 실제 다른 U-Boot 버전이라는 증거 아님. 스크립트의 초기 입력 동기화 누락 및 오분류. 부팅 명령, kernel load, MMC write, Fastboot 단계에 도달하지 않음. STEP 28-1 UART 초기 조회 실패, systemd NOT RUN. 이전 PASS 유지.

최신 실측: STEP 28-2 v2 실행: 기존 UART 입력 문제 해결, 실제 U-Boot 2026.01-dirty, DRAM/LMB, MMC0/p24 guard 통과, ext4load Image 46926148 B 및 DTB 161412 B 성공. Fastboot RAM buffer 0x8c300000/0x300000 시작 및 usbipd 18d1:0002 attach 성공. Fastboot devices -l 실제 단일 serial 00450ae50e9c23e0의 별도 줄 usb:1-2를 v2가 독립 device로 오인. stage 이전 호스트 parser 오류로 중단; booti/쓰기 없음. 첨부 로그 SHA256 7b724c41c8f9bdfcce3db7953713ad98f8dd272f2fc3c70bc4ffdef848ba8170.

STEP 28-3: 동일 전원/USB 세션, 기존 승인과 물리 접근 유지 조건에서 e850-boot-v3.py를 Public에 저장하고 WSL `sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-boot-v3.py --resume-fastboot` 실행. 현재 Fastboot에서 단일 target 확인, RAM stage, 3개 CRC, volatile FDT, booti, ACM 확인 진행. 이전 적재/사전 조회/BOOT 승인 반복 없음. 세션 변경 시 resume 금지. v3 실제 로그 parser, 복수/다른 device 거부, FDT/env fixture 및 Python compile PASS; 보드 미시험. SHA256 d0a49faeef70a67cf1316b3380996d7fc5dd6b63df07627596702e0fa9c3a2e8. p24 부팅 쓰기 위험 및 전체 복구 미확립 유지. saveenv/flash 금지. 사용자 응답 지연 불만: 현재 오류 중심으로 짧게 답변하고 대형 기록 재조회 최소화.

## 5. 금지 및 후속 게이트

- 전원/FTDI/COM12와 기존 recovery/원본 보존. 변경된 조건이 없으면 flash/readback/boot CRC/자동 root verify 재시험 금지.
- 전체 eMMC backup 실패 및 alternate GPT, FMP/SMU, LDFW/TRNG, environment bad CRC/default env 미해결. 추가 flash/erase/GPT repair/boot0/boot1 write/saveenv/임의 firmware load/copy/위험 driver probe 금지. STEP 28에 한해 별도 승인과 물리 접근 조건에서 계획된 U-Boot 재진입 및 boot-mode의 p24 mount/switch_root 허용; 다른 재부팅/쓰기 금지. p24 이전 설치 허용을 다른 쓰기 허용으로 확대하지 않는다.
- 이후: firmware/TRNG/환경 및 쓰기/복구 검토 -> 별도 승인 하의 e850.storage=boot 및 systemd handover -> 수정 archive의 지속 설치 및 자동 bootcmd/env 검증 -> USB/host 없이 독립 POWER cold boot/recovery -> HDMI -> OV5647 물리 I2C ID/CSI RAW -> DVS. 정상 부팅 완료나 일정 보장 없음.
- 보고서 파일 미수정 유지. 완전한 repo-only 재현 아직 검증 안 됨.

## 6. 근거 파일과 유지 규칙

- [AGENTS.md](../AGENTS.md): 매 세션 시작 및 체크포인트 갱신 규칙.
- [README.md](../README.md): 전체 기능 상태, 빠른 시작.
- [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md): 전체 순차 실험 이력; 최신 STEP 5-9-10-27 및 STEP 28 계획부터 확인.
- [STATUS_20261113.md](STATUS_20261113.md): 현재 상태와 역사적 상태; 최신 277절 우선.
- [INSTALLATION_GATE_KO.md](INSTALLATION_GATE_KO.md): 설치/Cold Boot 및 안전 조건; 최신 38절 우선.
- [SYSTEM_REPRODUCTION_KO.md](SYSTEM_REPRODUCTION_KO.md), [STORAGE_BOOT_DESIGN_KO.md](STORAGE_BOOT_DESIGN_KO.md), [BRINGUP_PLAN_20261111.md](BRINGUP_PLAN_20261111.md): 구조/재현/설계/초기 계획. 이전 날짜의 상태 서술이 현재 기록을 덮어쓰지 않도록 주의.
- 교수님 reference: https://github.com/philipdekim-OnD01/e85096-dvs-bringup ; 학생 DVS fork: https://github.com/khi103/e85096-dvs-bringup ; 기존 U-Boot: https://github.com/khi103/e85096-uboot (별도 저장소, 수정하지 않음).
- 이후에는 이 문서의 체크포인트를 최신 실험과 함께 교체하고 실제 GitHub commit을 확인한다. 이전 실험은 EXPERIMENT_LOG/Git history에 유지. 자동 백그라운드 기록이 아니라 활성 대화에서 매 의미 있는 실험 결과마다 갱신하는 절차이다.

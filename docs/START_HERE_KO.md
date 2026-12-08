# E850-96 처음부터 재현하기: 실행 순서와 증거

기준: 2026-12-08, STEP29-9 실제 r2 POWER 단독 boot 및 USB ACM PASS, STEP30 준비.

**이 문서는 재현 절차의 안내 지도이지 신규 PC/초기 보드에서 전 과정이 검증된 설치기는 아니다.** 현재 학생 보드에서 성공한 실험과 독립 재현 완료를 구별한다. 기존 정상 보드에서는 성공한 쓰기 작업을 재실행하지 않는다.

## 1. 시작 전 준비 및 출처

- WinLink E850-96, 보드 정격 전원 어댑터, USB 데이터 연결, 1.8 V 호환 UART 및 해당 보드 핀 배치/전압 확인. UART 핀 및 부트 모드 스위치는 해당 보드 매뉴얼과 [이전 U-Boot 프로젝트](https://github.com/khi103/e85096-uboot)를 확인한다. 3.3/5 V UART 임의 연결 금지.
- Windows 11, WSL2 Ubuntu 24.04. USBIPD, FTDI, Minicom: [설치/실행 안내](../tools/uart-oneclick/README_KO.md), EXP-002~005. USB 장치의 BUSID와 COM 번호는 기기마다 확인한다. 기존 COM12는 특정 PC에서의 관측값이다.
- Linux vendor source: https://gitlab.com/Linaro/96boards/e850-96/kernel.git, branch android-exynos-5.10-linaro, base commit `3b6b9ca5103485746684be1921bc01c0c04c8420`.
- 교수님 reference: https://github.com/philipdekim-OnD01/e85096-dvs-bringup, 실제 사용 commit `ff875bb8fa31bfece6f6b1e937374761fea31170`. LK 기반 참고 코드와 학생 U-Boot 경로 구분.
- U-Boot: [학생 프로젝트](https://github.com/khi103/e85096-uboot), 로컬 소스 HEAD `127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3`, 실제 실행 버전 2026.01-dirty. 정확한 dirty 변경분/빌드 config/설치 복구 경로는 추가 확보 대상이다.
- Clang r450784e Android build 8508608, 14.0.7, archive commit `5538393cf30cb39da6d53730a9b85f36958230da`. ARM64/ARM32 cross compiler, QEMU, Docker, ARM64 Ubuntu 22.04 container, Debian bookworm package source. 자세한 환경/버전/출처는 [시스템 재현 상세](SYSTEM_REPRODUCTION_KO.md)와 EXP-018~041.
- 초기 보드인지 기존 Android/U-Boot가 있는 보드인지 확인. 기존 데이터 및 담당자 권한, 복구 수단 확인 전 플래시/환경 쓰기/부트 파티션 변경 금지.

저장소 접근 권한이 있는 새 WSL에서 문서만 확보하는 비파괴 명령:

```bash
git clone https://github.com/khi103/e85096-linux-camera-bringup.git
cd e85096-linux-camera-bringup
git rev-parse HEAD
```

## 2. 순차 실행 가이드

각 행의 EXP/STEP은 [EXPERIMENT_LOG](EXPERIMENT_LOG.md)에서 검색한다. 실패했던 경로와 수정 후 성공 경로를 구별한다. 아래 실행 파일은 기존 실험의 정확한 입력/해시를 보호하는 재현용 코드이며 새로운 입력용 범용 설치 프로그램이 아니다.

| 순서 | 해야 할 작업 | 따라갈 기록/실행 파일 | 완료 판정 |
|---|---|---|---|
| 1 | U-Boot 설치와 UART 연결 | 별도 U-Boot 프로젝트, EXP-002~015, UART 설치 안내 | 실제 U-Boot prompt, version, bdinfo |
| 2 | WSL/Docker/QEMU/툴체인 설치 | EXP-018~033 | ARM64 실행 및 Clang 확인 |
| 3 | Vendor kernel 설정 병합 및 SoC/OV5647/HDMI 변경 | EXP-034~054 | 실제 config/diff, 필요한 Kconfig 및 DT |
| 4 | Kernel, 모듈, DTB/DTBO 빌드 | EXP-055~064 | Image, Module.symvers, 142+2 모듈 및 vermagic |
| 5 | BusyBox RAM 부팅과 UART/USB 전송 | EXP-065~077 | PID1, CRC, RAM 부팅 |
| 6 | Stage1 initramfs 및 ACM/모듈 의존성 | EXP-078~093; [원본 Stage1](../initramfs/recovery-stage1/) | 실제 USB ACM root shell, 모듈 적재 |
| 7 | Debian ARM64 rootfs 생성 | [e850-build-debian-rootfs.sh](../tools/debian-rootfs/e850-build-debian-rootfs.sh), STEP 5-9-10-13 전후 | host e2fsck/hash PASS |
| 8 | 기존 입력 수집, 저장장치 후보 | [e850-collect-boot-inputs.py](../tools/debian-rootfs/e850-collect-boot-inputs.py), [e850-prepare-storage-boot.py](../tools/debian-rootfs/e850-prepare-storage-boot.py), STEP 5-9-10-14~16 | 원본 fingerprint, 초기 read-only guard |
| 9 | Debian 호환 커널과 모듈 | [e850-build-systemd-kernel.sh](../tools/debian-rootfs/e850-build-systemd-kernel.sh), STEP 5-9-10-17~18 | FHANDLE=y, 144 matching modules |
| 10 | 통합 ext4 이미지 | [e850-integrate-debian-boot.py](../tools/debian-rootfs/e850-integrate-debian-boot.py), STEP 5-9-10-19 | 3 GiB ext4, 42 matching early modules |
| 11 | Sparse 변환 및 readback 기준 | [e850-prepare-flash-image.sh](../tools/debian-rootfs/e850-prepare-flash-image.sh), [e850-prepare-readback.py](../tools/debian-rootfs/e850-prepare-readback.py), STEP 5-9-10-20~22 | SHA256 roundtrip, 192 CRC32 기준 |
| 12 | 승인된 eMMC p24 설치 | [설치 안전 조건](INSTALLATION_GATE_KO.md), STEP 5-9-10-23~24 | 66/66 실제 flash ACK, exit 0 |
| 13 | eMMC readback 및 boot file 검사 | [e850-verify-installed-rootfs.py](../tools/debian-rootfs/e850-verify-installed-rootfs.py), STEP 5-9-10-25 | 192/192 CRC, 3 boot file |
| 14 | USB/identity helper 수정 및 read-only 검증 | [USB 수정](../tools/debian-rootfs/e850-fix-storage-initramfs.py), [identity 수정](../tools/debian-rootfs/e850-fix-root-identity.py), STEP 5-9-10-26 | 실제 ro,noload mount/unmount, no switch_root |
| 15 | 최초 Debian systemd 부팅 | [e850-boot-v3.py](../tools/debian-rootfs/e850-boot-v3.py), STEP28 | 실제 systemd PID1, ext4 RW root, Debian shell |
| 16 | Metadata backup, LDFW/Initramfs 설치 | [STEP29 스크립트 및 명령](../tools/boot-stabilization/README.md), STEP29-1~3 | 로컬 backup hash 및 새 파일 SHA256 |
| 17 | U-Boot env 저장 및 LDFW/자동 부팅 | e850-auto-v2.py, STEP29-4 | env reload, LDFW decryption, reset 자동 systemd boot |
| 18 | Alternate GPT 복구 | e850-gpt-repair.py, STEP29-5 | 보조 7 sectors, primary CRC 유지, 오류 소멸 |
| 19 | 잔여 Kernel/driver 개선 | e850-kernel-cleanup.py, STEP29-6 | host/실보드 r2 boot/autofs PASS |
| 20 | POWER 단독 부팅, USB 접속, HDMI/OV5647 | 최신 [HANDOFF](HANDOFF_KO.md) | POWER/USB PASS; HDMI/OV5647 미검증, DVS 별도 |

## 3. 실제 명령을 찾고 사용하는 방법

원래 실행 파일들을 Windows Public 또는 동일 구조로 복사했을 때의 기존 경로 예시이다. 아래 HOST 명령도 기존 입력을 전제로 한 역사적 명령이다. 입력 디렉터리/해시 guard를 우회하지 말고 신규 환경에서는 생성된 manifest와 일치하도록 검증된 방식으로 일반화해야 한다.

```bash
# WSL: 단계 7~11 (기존 입력이 갖춰진 경우)
BASE="$HOME/soc-project/linux510-out-base"
bash /mnt/c/Users/Public/e850-build-debian-rootfs.sh
python3 /mnt/c/Users/Public/e850-collect-boot-inputs.py "$BASE/debian12-rootfs-lh5OH0"
python3 /mnt/c/Users/Public/e850-prepare-storage-boot.py "$BASE/debian12-rootfs-lh5OH0"
bash /mnt/c/Users/Public/e850-build-systemd-kernel.sh
# 통합기의 인자 형식: ROOTFS_DIR KERNEL_DIR (권한/loop mount namespace 조건은 소스 및 STEP19 확인)
python3 /mnt/c/Users/Public/e850-integrate-debian-boot.py "$BASE/debian12-rootfs-lh5OH0" "$BASE/systemd-kernel-RgINyh"
bash /mnt/c/Users/Public/e850-prepare-flash-image.sh
python3 /mnt/c/Users/Public/e850-prepare-readback.py
```

위 통합기 명령은 소스에서 확인한 인자 형식의 예시이며 사용자 과거 전체 실행 문자열을 독립 확인한 것은 아니다. 각 파일의 실제 결과와 경로는 실험 이력을 참조한다. Rootfs 디렉터리의 suffix, UUID, Image SHA 등은 현재 학생 실험의 값이다.

실보드 설치 단계는 무조건 복사 실행하지 않는다. STEP24에서 실제 실행한 fastboot는 `fastboot -s [확인된 대상 serial] -S 16M flash userdata rootfs-integrated.simg` 형식이었다. 기존 보드에서 20 MiB RAM buffer, p24 userdata, 512-byte sector, 실제 단일 Fastboot 장치 확인 및 설치 승인 후에만 수행했다. 신규 보드의 일치 여부를 검증하기 전에는 명령 사용 금지. 현재 보드에서는 이미 PASS이므로 재실행하지 않는다.

STEP25의 실제 승인된 readback 명령, STEP26의 두 수정 스크립트와 STEP28 boot-v3 호출은 실험 이력 및 각 코드 참조. STEP29 모든 실행 명령/정확한 SHA256은 [별도 인덱스](../tools/boot-stabilization/README.md)에 보존했다. STEP29-1, v1 auto는 중단된 이력이며 성공 경로에서 대체 버전 사용.

## 4. 이미 설치된 보드의 일상 사용

현재 eMMC 자동 부팅 경로는 U-Boot reset에서 실측 성공했다. 정상 종료 후 POWER 버튼 단독 부팅 및 USB ACM 접속 시험도 2026-12-08 실측 PASS이다. 완료 후 목표 사용법은 전원 어댑터와 PC USB 데이터 케이블 연결, POWER 버튼, Windows 장치 관리자에서 실제 USB ACM COM 포트 확인, 시리얼 터미널 접속이다. U-Boot/Fastboot 파일 적재나 rootfs 재설치는 일상 접속에 필요하지 않다. 현재 USB ACM root autologin은 신뢰된 실습 물리 연결에 한정한다. SSH 및 HDMI는 별도 검증. 개발은 기존 Linux 위에서 필요한 driver/DT/application을 수정하는 방식이며 내장 driver/ABI 변경은 matching kernel과 modules 및 재부팅이 필요할 수 있다.

## 5. 재현성 감사: 아직 없는 입력과 시험

| 항목 | 현재 확인 범위 | 완료에 필요한 증거 |
|---|---|---|
| 실험 기록 및 최신 실행 코드 | EXP 이력, repo scripts 및 STEP29 7개 SHA256 대조 | 오래된 수동 명령/실패 분기와 전체 첨부 전수 대조는 미완료 |
| 최초 U-Boot 설치 | 별도 저장소/실제 버전/현재 동작 | 정확한 소스 revision + dirty patch, config, 설치/복구 자료의 권한 확인 및 독립 재현 |
| Linux 소스 변경분 | base commit, 실험 로그 및 로컬 수집 위치 | 최종 config, tracked patch, untracked 신규 소스, DT/overlay, e850-vbus/e850-cpuhp 원본의 완전한 manifest/승인된 배포 |
| 외부 소스/펌웨어 | reference commit, LDFW 후보 hash, 도구 버전 | 원본 접근권한/정확한 취득 경로, license, 검증 가능한 checksum. 무단 복제 금지 |
| 호스트 입력 | 기존 경로/이미지/해시/manifest 및 빌드 스크립트 | 재현용 패키지 버전/컨테이너 digest, 전체 입력 확보, 새 환경에서 고정 경로/UUID/hash 의존성 검토 |
| eMMC | 학생 보드 설치 영역 readback, metadata backup 및 복구 PASS | 전체 backup/복구 경로 미확립. 다른 보드 데이터 삭제 및 안전 조건 별도 |
| 독립 설치 | 현재 학생 장비에서 실제 PASS | 초기 상태 별도 보드 + 새 PC/WSL에서 문서만 보고 실행, 단계별 로그 대조 |
| 최종 제품 기능 | Debian/systemd, reset 자동 boot | cleanup 및 POWER 단독 boot PASS; HDMI/OV5647 실측 및 해당 절차 기록 |

로컬 `~/soc-project/linux510-out-base/boot-integration-inputs-jrq56oss/local-source`와 review ZIP은 실제 수집했던 위치이다. 현재 GitHub에 전체 변경분이 들어있다고 간주하지 않는다. cleanup 빌드 완료; 기존 소스와 빌드 디렉터리를 유지한다. 변경분/설정/외부 입력의 인벤토리를 우선 확보하고, 공개/공유 가능한 학생 작성 소스만 저장하며 제한 자료는 출처와 취득 절차를 기록한다.

최종 승인 기준: 다른 실습자가 별도 초기 보드와 신규 호스트에서 문서와 허가된 입력만으로 설치 및 단계별 검증을 수행하고, 결과를 기록하여 재현 PASS를 입증해야 한다. 현재는 **실험 이력 보존 및 재현 준비 단계**이며 독립 재현 PASS가 아니다.

### STEP29-7 candidate integration and installation (NOT RUN)

New script tools/boot-stabilization/e850-r2-install.py, 15697 B, SHA256 72bc38495439963e9aff60f3a67f322bc9b4a4a251a5ff8fb96ba47074bdfa96, Git blob 917865fb7eb660448d10df9a9733ec32dd1e4658. Existing successful cleanup-kernel-ev_rcc3q reused; NO kernel rebuild. Save script in Public; run ordinary WSL user (no sudo): python3 -I /mnt/c/Users/Public/e850-r2-install.py. Requires existing SHA-verified e850-install-bootfiles.ps1 from STEP29-3 in same Public path, FTDI/USB preserved and COM12 free. Validate 4 actual candidate hashes, all 144 module hashes and vermagic, replace 42 early modules and matching plan release/dependency order in verified fixed archive, retain original non-module entries/helpers and DTB. Signed early module bytes unchanged; unsigned debug strip metadata check; real ARM64 BusyBox syntax to be run on WSL. Create distinct r2-candidate-* dir and bundle in Public. With existing lab authorization, INSTALL-R2 approval permits new files /boot/Image-r2, /boot/initramfs-r2.cpio.gz, /lib/modules/5.10.157-debian-r2-g3b6b9ca51034-dirty on current Debian p24 only. Verified old boot files, root UUID/systemd/release/RW/boot1 RO, free space; reuse actual STEP29-3 binary serial transfer and SHA256 for package and all installed files, no old file/module removal or overwrite, no saveenv/GPT write/reboot. Target extraction regular paths only, stop on destination already exists. Host bundle/temporary script retained. Python compile, synthetic newc roundtrip, exact prior PowerShell template transformations, embedded target Python compile PASS. Actual WSL integration/PowerShell/board NOT TESTED. Upload only e850-r2-install-*.log. After install, separately controlled volatile candidate boot and autofs validation; saved default still old. RNG/RTC/journal/firmware/other warning fixes and repro input archival remain. Do not repeat previous build. No claim of autofs runtime PASS yet.

### STEP29-7 actual installation PASS (2026-12-07)

Actual e850-r2-install-20261207-215315-279122.log 6315 B SHA256 19a62372db46ca6cec996d2daeec1225d419d1ae125cd06eeca55c21e7a8adf9. Candidate OUT/r2-candidate-n7hnhk4v, FULL_MODULE_HASH_AND_VERMAGIC_PASS 144, EARLY_MODULE_AND_ARCHIVE_PASS 42. Image-r2 46926148 B CRC c7fbcc92 SHA256 338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b; initramfs-r2.cpio.gz 2336867 B (0x23a863) CRC 97f70b02 SHA256 6111475ca702e8909217b459c28870de87581831aaab4ba242e659b0b166cf93. Bundle 99574518 B, expanded 325310993 B SHA256 e66543970db8772fb5ad2e75421078f1f639d69e35468c9a075fedde0d01d4ae. Transfer reached total, INSTALL_PASS matching bundle hash, R2_INSTALL_PASS and STEP29_7_INSTALL_COMPLETE. Actual p24 new /boot/Image-r2, /boot/initramfs-r2.cpio.gz and matching 144 module release installed with per-file verification by script; original boot files retained. Existing DTB unchanged. Current old kernel remains running; new candidate not yet booted. No new saveenv/GPT write/reboot. Do not repeat build, integration or install.

### STEP29-8 one-time r2 boot (NOT RUN)

New e850-r2-test.py (7865 B SHA256 7ff2311f36106378f4dbfa3d5d4b0052cc0e32d53286c934f881494da194ebe8, Git blob 5313dfd24e09e3ee21ba3cf58a79e8652039b987). Save Public, keep SHA-verified e850-auto-v2.py there, close Minicom; WSL sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-r2-test.py. TEST-R2 approval with physical recovery access. Software reboot via existing ACM (first this route, not previously validated), concurrent UART capture and interrupt only after U-Boot banner/countdown, check known saved env and LMB/MMC, actual new files ext4load & CRC including old DTB; one-time booti without setenv/saveenv. Actual runtime gates PID1/systemd, p24 RW, new release, Debian, running, zero failed, autofs registered and previous warning absent; also capture actual automount/remaining RNG/journal/firmware warnings. Python compile, prior actual LMB fixture, mock candidate boot and bad CRC rejection PASS; no actual software reboot/PowerShell/board test yet. If fails stop, no forced reset/power cycle; --at-uboot only if confirmed prompt and prior state appropriate. Default saved old boot unchanged, no raw writes. Upload e850-r2-test-*.log only. After actual pass, approve new default separately and cold POWER independent boot; remaining RNG/RTC/firmware/driver issues and repro archival not yet resolved.

### STEP29-8 actual one-time r2 boot PASS (2026-12-07)

Actual e850-r2-test-20261207-222128-43403c.log independently read in container: 113320 B SHA256 3c2086c3e7beee440bd660e1d8aff410466d892922a9b17943d103ca3dc5ebfd. Existing Debian -debian systemctl reboot actual PASS, orderly filesystem unmount/remount RO and Restarting system, U-Boot reached without physical button. Saved env read OK, LDFW decrypt x5, 5 LMB reservations clear, old bootcmd unchanged; r2 Image CRC c7fbcc92, DTB 8c6182ea, initramfs 97f70b02 and sizes actual PASS. One-time booti only, no saveenv. New release 5.10.157-debian-r2-g3b6b9ca51034-dirty actual; BASE/USB/VBUS/MMC loaded 34+2+1+5, root identity at 7.962030s and systemd handover 8.020520s. Debian 12 p24 ext4 RW,noatime, systemd running, zero failed units. Actual proc filesystems nodev autofs, /proc/sys/fs/binfmt_misc autofs mount, automount ActiveState=active SubState=running, previous autofs4/automount unsupported warnings absent (query echo not counted). R2_SYSTEMD_AUTOFS_PASS, STEP29_8_PASS. KASLR enabled, CRNG init done, no kernel panic or actual prior FMP/SMU/alternate GPT errors. Remaining genuine problems: regulatory.db early -2, initial console warning, Linux RNG none, time before build time, journal unclean warning despite shutdown SIGTERM (previous journal verify passed; exact cause not established). Other existing vendor DT/driver warnings remain, one CPU intentional. Current r2 live, previous default persisted; no rebuild/install/reflash needed. Raw logs kept local.

### STEP29-9 r2 default promotion and optional cold test (NOT RUN)

New tools/boot-stabilization/e850-r2-default.py, 8357 B SHA256 4e7b65045e3cfd4a9f8cfcb221443fc197ab1b5808fe60841d6560622670c49f, blob afcd564a6c5aac78dc1e5ba84fee94050a9055a6. Save Public, existing exact e850-r2-test.py, e850-auto-v2.py, e850-repair-v2.ps1 retained. WSL sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-r2-default.py. Close Minicom; physical recovery access and lab authorization necessary. PREPARE-R2 -> read-only backup current 128KiB boot1 env in new Public e850-env-r2-* folder, host/target SHA and CRC-valid baseline slots check; software reboot via proven path, intercept U-Boot, confirm old env and actual ext4/CRC/LMB/FDT before changing only e850_kernel/e850_initrd/bootcmd. SAVE-R2 separate approval -> saveenv once and reset autoboot without interruption. Original files/modules retained; no raw block writes/GPT changes/flash. Optional COLD-R2 -> orderly poweroff, confirm OFF only after physically off, press POWER when asked, UART read only (no host boot commands), verify actual r2 systemd/autofs. Enter instead skips cold test. Upload e850-r2-default-*.log only. No automatic retries or forced power cuts. Python compile and mocked configure with actual STEP29-8 CRC/LMB/FDT fixtures PASS, refusal and CRC mismatch stop before saveenv, synthetic redundant env valid/invalid backup guards PASS. Actual new saveenv, reset, cold POWER and PS backup on current r2 not tested. Full eMMC recovery not established. Warning remediation still pending and separate from boot PASS; do not claim all system work complete. Future exact source/config/patch manifest archival remains.

### STEP29-9 실제 r2 영구 저장 및 자동 boot: host 판정 오류 (2026-12-08 11:50 KST)

사용자 e850-r2-default-20261208-115000-c4fb5e.log actual container read 118139 B, SHA256 08fbad3e72a6f162a27cdf45d0f0eb828268fefb8cc3d9917c923266e1532bd7. Live r2 guard PASS, /dev/mmcblk0boot1 force_ro=1, user area 122142720 sectors. New pre-save 128KiB backup C:/Users/Public/e850-env-r2-20261208-115011-E850_88b3fd199cdd/boot1-env.bin SHA256 4bafd752e0ee4d521cbc6ec37e5845797011b0a2c2d09ef721e52eb9b9bf92cf, one CRC-valid baseline slot per script. Keep local. Software reboot PASS, baseline env and known MMC/LMB/CRC PASS, only e850_kernel/e850_initrd/bootcmd changed to r2. R2_DEFAULT_REHEARSAL_PASS; saveenv actual 'Writing to redundant MMC(0)... OK', R2_ENV_SAVE_ACK. Reset actual 'Reading from redundant MMC(0)... OK', LDFW decrypt x5, countdown 5->0 uninterrupted, actual bytes 46926148/161412/2336867, r2 Linux version, USB CONFIGURED, root identity 7.969228s, systemd handover 8.029722s, automount setup 9.161999s, CRNG done 12.376935s, log through 36s. Host script tested literal 'Reading from MMC(0)... OK', missed redundant variant. False negative, not observed target boot failure. Persisted r2 and automatic systemd handover PASS; current live COM12 runtime not queried after reset; cold POWER NOT RUN. No repeated saveenv/reset/rebuild/flash/install. Remaining firmware/console/time/journal/driver warnings still present. Current pre-save backup distinct from post-save environment; latter not independently backed up yet.

### STEP29-9 continuation: e850-r2-cold.py (NOT RUN)

New script tools/boot-stabilization/e850-r2-cold.py 6191 B SHA256 3f159478eba9bd2be6d58bc3b2a092f3d3d631dbf415a0b4236d037fd0d90104, Git blob 2f599869f5f97e404a23a7fc30704932ca1e612b. Save Public, preserve exact prior log, e850-r2-test.py and e850-auto-v2.py. Close Minicom; run WSL sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-r2-cold.py. Existing prior log SHA and actual last-boot evidence gate; accepts both normal/redundant env load OK. Actual old log and normalized variant PASS; bad env/release/size, missing handover, panic and prompt rejection tests PASS. Prior real shutdown fixture PASS, non-shutdown negative PASS. Python compile PASS. Actual board execution not yet tested. Reuses tested COM12 read-only runtime query first, then COLD-R2 approval; orderly poweroff via COM12, UART shutdown marker and operator OFF confirmation, physical POWER once when prompted, receive-only UART capture through systemd and CRNG, then actual live r2 runtime query. No saveenv, no U-Boot command transmission or reset, no rebuild. PC/USB/FTDI remain connected for passive observation; not a USB-disconnected boot test. Upload e850-r2-cold-*.log. If any guard fails stop, no automatic retry/forced power cut. Prior e850-r2-default.py historical only, DO NOT rerun.


### STEP29-9 final POWER-button boot and live Debian PASS (2026-12-08 KST)

Actual e850-r2-cold-20261208-115909-79d9e5.log, read directly from uploaded file: 108015 B SHA256 42c2f4d04dc93d9e8fa7e956bfaf000d3ea57f4cb4439c396b0e95620a58b4d9. Initial live r2 systemd/rootfs/autofs PASS confirms previous saved-env reset completed despite host literal-string false negative. Actual orderly poweroff: filesystem remount RO, all filesystems unmounted, Powering off, reboot: Power down; operator confirmed OFF and physical POWER pressed (user report). U-Boot banner, redundant MMC environment read OK, LDFW decrypt x5, uninterrupted countdown 5->0, bytes 46926148/161412/2336867, r2 Linux version, debug-snapshot boot seq #1, 42 modules loaded in 34+2+1+5 groups, USB configured, p24 identity 7.960997s, systemd handover 8.019584s (from kernel start), automount 9.153528s, CRNG init 12.368479s. Actual post-cold COM12 query: PID1 systemd, Debian 12, release 5.10.157-debian-r2-g3b6b9ca51034-dirty, ext4 RW,noatime p24, systemctl running, 0 failed units, nodev autofs and binfmt automount active/running, root shell prompt. COLD_UART_BOOT_PASS, R2_SYSTEMD_AUTOFS_PASS, STEP29_9_COLD_POWER_PASS; no STOP or actual Kernel panic observed. No host boot command, saveenv, flash or rebuild in this test. PC/USB/FTDI connected for observation and subsequent login; physically disconnected host boot not tested. Normal operational goal POWER -> eMMC Debian -> USB ACM achieved. Previous old boot files and modules kept. No further repeat boot trials for the same gate. Full eMMC recovery not established. Residual warnings: cfg80211 regulatory.db -2, initial console, RTC/time reset, journald unclean message (again despite orderly shutdown), Linux rng_current none, ITMON/DT/USB/MMC warnings and intentional CPU/cpuidle constraints. HDMI and OV5647 real sensor/video not tested. Report files untouched. Raw logs retained locally.

### STEP30: read-only evidence for remaining warnings and reproduction (NOT RUN)

New tools/boot-stabilization/e850-postboot-audit.py, 6882 B SHA256 a50ca2d03e62a72a62e35d368421b6de667419da8540596af390e151e25ade02, Git blob b489f94b0465dc29cd34de37f093d0bb5cbf775e. Save Public; run ordinary WSL user (no sudo): python3 -I /mnt/c/Users/Public/e850-postboot-audit.py. Requires existing hash-verified e850-auto-v2.py and e850-r2-install.py. COM12 free, keep existing running r2. Target read-only RTC platform/driver/module evidence, RNG DT compatible, time/journal headers, regulatory db pair fingerprints and console, HDMI service and modprobe dry-run, existing sensor node. Host source/config snapshot match, preserve tracked patch/config/module manifests and external module source locally, untracked inventory (not full untracked contents); inspect exact r2 archive nodes and early firmware presence, bounded actual vendor RNG/RTC source matches, hashes. No target writes, driver probe, build, U-Boot commands, reboot or power cycle. Python compile and six embedded shell syntax checks actually passed in assistant container; PowerShell/WSL/board not tested. Upload only e850-postboot-audit-*.log, do not upload local-source folder without review; no private keys or firmware copied by this collector. Optional probes use true to retain partial evidence; COMPLETE means collected output, not feature PASS. Repro completeness requires full permitted untracked source/provenance and independent clean-host/board test. Next use actual evidence to fix non-boilerplate issues with minimal changes before HDMI/OV5647; avoid repeating all successful gates.


### STEP30 actual diagnostic and source snapshot PASS (2026-12-08)

User upload e850-postboot-audit-20261208-133954-a49b53.log, directly read 22094 bytes SHA256 80f0b313933a46945f67bb2f5661a7bde659959e2918c78c7384de8b5f44ad88. LIVE_AUDIT_COMPLETE, STEP30_EVIDENCE_COMPLETE. r2 systemd p24 ext4 rw. RTC class empty, actual MFD platform child s2mpu12-rtc exists, platform:s2mpu12-rtc, installed matching rtc-s2mpu12.ko, name rtc_s2mpu12 depends s2mpu12_mfd; no driver symlink output. No new module loaded. No RTC registered or NTP; system clock April 27 vs actual Dec 8. Archived journal headers OFFLINE and prior tails later than repeated boot start 2026-04-27 19:48:56 UTC (including Apr 28 09:17:13); current ONLINE normal for active file. Backwards realtime is evidenced and a plausible explanation for rotation warning; not yet proven sole cause. No deletion or journal repair. RNG available empty, entropy 256, only PMIC compatible grep hit, no matching RNG compatible observed. HW_RANDOM_EXYNOS_SWD off, Makefile exyswd-rng.o, generic exynos5250-trng MMIO not proven appropriate. Check actual source file before considering driver.
Regulatory database exists on Debian, same SHA256 2fb33ca0074db573e05ef7dd50bb45b63c0ff98b7e852e1105ebad536fae8e6b for upstream/debian, active Debian signature 7417102f349fc43bb96197cf77a854b42d6f7702076064a3c83ef34cc42c5a6d, upstream signature c941c08f51c93e46722293b85631604c3740d86c3de0c75f79aef50d2e919179. Initramfs verified no regulatory.db. Future signed-pair verification against actual kernel trust; don't disable signature checks. /dev/console present correctly c 5:1 in archive, so earlier missing-node hypothesis rejected; runtime /proc/consoles only exynos4210 early and dss-1, console=ram retained for now. HDMI service disabled, actual service modprobe dpu -> fb-hold.py -> LT8912B; r2 dependency dry run successful (not real probe), no framebuffer output; OV5647 I2C client 7-0036 exists, actual chip response not checked.
Local snapshot OUT/postboot-audit-mg8gelf9/local-source includes vendor-tree.diff SHA256 ae6a30c05fa7a73c0c64b96612e6d9b870c244985457ff5dd4b896d785a1006e, .config 74c0572ed8ea2441f40ab51af623c1b212bd9372181c536c548bf7dbcbc5df17, module-files.sha256 114e51bcccad444083128e3d9d44492a5ba6315734939953c089a04b0462a76a, external source Kbuild/C, other manifests. Untracked nonignored inventory empty (SHA empty e3b0c442...); ignored files not audited. Source contents not uploaded, must review permission and preserve approved reproducible inputs before independent reproduction claim. Raw log local. No target writes/reboot/build.

### STEP31 RTC live trial (NOT RUN)

New tools/boot-stabilization/e850-rtc-test.py, 5348 bytes SHA256 d0c776df6a11655605ce4a8fb0fc256ea7e70daaacadcb9206cb4edfba042c03, Git blob bf0b3b369cad476904b859af1d86965d6e7ab969 verified exact local file. Public path, ordinary WSL user: python3 -I /mnt/c/Users/Public/e850-rtc-test.py. Reuses exact e850-auto-v2.py COM12 helper, uses already captured r2 module manifest to check actual installed module hash, MFD and platform identity, module dry run. Reports bounded vendor RTC probe/SWD RNG source (if present) and config evidence. RTC-TEST approval: explicitly modprobe rtc_s2mpu12; requires binding to actual platform child, /dev/rtc0, readable hardware clock before setting time. Sets system UTC from Windows PC clock and writes RTC via standard hwclock, only after successful probe/read. Checks RTC advances and agrees with system time. Captures status/remaining dmesg. Does not add autoload, change boot files, reflash, rebuild, reboot or saveenv. Python compile and generated 5 shell command syntax checks passed locally; PowerShell and live driver behavior not tested. On any error stop with evidence; no retry/unload or forced shutdown. Upload e850-rtc-test-*.log. RTC retention across poweroff and restoring time before journald require later validation; journal cause not conclusively proven. Need actual SWD source and firmware trust evidence before deciding further fixes.


### STEP31 actual RTC live PASS (2026-12-08 13:45 KST)

User uploaded e850-rtc-test-20261208-134543-a2949f.log, actual 17523 B SHA256 86520c203aec02d6579f379865507871a93b9817002ea255532e69c1fdab7869. Matching rtc_s2mpu12 module SHA256 7e5c05e7ae47cfa0cc78aafbdf3bd9a221947c0bb448634767e29545a62f4898. Existing MFD child verified, modprobe/binding /dev/rtc0 actual PASS. Initially driver initialized RTC from platform data 2022-01-01 12:00:00 and set system clock to this date (hctosys actual 1). Driver log WTSR/SMPL enabled during normal probe; no extra direct PMIC writes. PC epoch 1796705153 = 2026-12-08 04:45:53 UTC (13:45:53 KST), date -u and hwclock --systohc succeeded, RTC epochs 1796705155 -> 1796705157 in 2s, system 1796705156. Postcheck r2 systemd running, 0 failed. RTC_LIVE_CLOCK_PASS and STEP31_RTC_LIVE_PASS. NTP unavailable; PC-based sync, not NTP. RTC retention across orderly poweroff and complete external power removal not tested. Journal timestamps jumped backwards on initial RTC registration then forwards on sync; do not claim journal warning resolved. No reboot, boot archive or env change, so RTC manual module not yet automatically loaded next boot. User explicitly requires all accepted functionality to be automatically activated on POWER boot; distinguish live success and installed/persistent verified success.

Actual vendor exyswd-rng.c present. SMC_CMD_RANDOM/HWRNG_INIT/GET_DATA through arm_smccc_smc; explicit startup health/KAT failure path calls panic, long retry bounds. Do not enable blindly or bypass health tests. Need verified secure firmware compatibility and safe test strategy; software CRNG already initialized. Serial Samsung console built-in but console=ram and actual initial console warning remains; dev/console c5:1 present, not missing node. USB_DUMMY_HCD=y intentional dummy_hcd.num=0 excludes emulated UDC; can consider removal in a future planned build. No unsupported hardware assumptions.

### STEP32 early RTC + optional verified signed regulatory database candidate (NOT RUN)

New tools/boot-stabilization/e850-early-fix.py, 9518 B SHA256 fb08fb09fca27fc51f77517a643cf7799cd85f54d64a4f928a202db23014b9eb, Git blob dffbb9649e5285eeffecce4d959a44330d0617d0. Save Windows Public, retain exact prior e850-r2-install.py and e850-install-bootfiles.ps1. WSL ordinary user: python3 -I /mnt/c/Users/Public/e850-early-fix.py. No sudo, no rebuild, no reboot. Reuse exact current r2 Image, 144 module tree, original 42 early module archive members. Add separate verified rtc module to /bin and hook in storage boot path after validated root mount, before systemd; check MFD, actual hctosys and epoch, explicit FAIL log if RTC not restored. Keep existing boot path on ordinary RTC error; module hang/panic cannot be excluded. Attempt read-only extraction of upstream regdb pair from existing integrated ext4 image using debugfs and exact board hashes, verify detached signature against sforshee DER contained in current Image. OpenSSL -noverify disables chain validation only with exact embedded signer and -nointern; actual kernel acceptance remains to test. If cert/path/hash/signature fails, report REGDB_NOT_ADDED and build RTC-only candidate, never disable kernel signature checks. Existing initramfs dev/console retained; no console or RNG changes. Source archive and module SHA/ABI guards, all original archive members preserved except exact storage hook, synthetic archive transform with/without fw, local Python compile, BusyBox shell syntax and target receiver Python compile actually passed. WSL ARM64 BusyBox syntax and actual archive checked at execution. INSTALL-EARLY approval allows side-by-side installation /boot/initramfs-r2-early.cpio.gz via previous verified transfer template, no replacement of old boot files, no env/GPT/raw writes. Actual WSL/board execution not tested. Upload only e850-early-fix-*.log. After installed candidate, one-time boot test with saved old r2 default, verify RTC time restored before systemd and journal/regdb status. Promote only after actual success, then POWER boot gate with new settings. Current confirmed r2 default retained. Additional reproduction source upload and independent test still pending.

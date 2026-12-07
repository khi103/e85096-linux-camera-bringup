# E850-96 Bring-up: 최신 체크포인트

- 기준: 2026-12-07, STEP29-7 신규 r2 파일 실설치 PASS; 신규 kernel 부팅 미수행.
- 저장소: khi103/e85096-linux-camera-bringup (private main). 이전 실험 기록과 원본 HANDOFF는 Git 이력 및 [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md)에 보존.
- 최신 완료 근거: [29-4 reset 자동 부팅](https://github.com/khi103/e85096-linux-camera-bringup/commit/f22f76abe8a3339718268fbf826c35ce14f6308f), [29-5 GPT 복구](https://github.com/khi103/e85096-linux-camera-bringup/commit/2da937a37ced9457365d1b2bef21a99364f7731f).

## 현재 보드 및 다음 행동

현재 Debian GNU/Linux 12 systemd, p24 ext4 rw,noatime, 0 failed units, COM12 USB ACM(1d6b:0104) root shell. 이전 U-Boot reset 자동 부팅 및 POWER->U-Boot 진입 실측 성공. 보조 GPT 복구 시 countdown 중단 후 run bootcmd 실행: 독립 POWER->Debian 시험은 아직 미완료. 전원/FTDI/USB 유지. cleanup 빌드 종료 성공; 보드 종료/재부팅 불필요. 사용자는 전체 부팅 기반 반복 재구축 없이 Linux 위에서 HDMI, OV5647, DVS 드라이버/응용프로그램을 개발하는 것을 목표로 함.

이미 실행한 e850-kernel-cleanup.py 호스트 빌드 PASS. 재실행 금지. STEP29-7 설치 완료. 다음 STEP29-8 일회성 r2 boot 시험이다. 아래 실행 절차 참조. 아래 실제 결과를 참고한다.

## 이미 완료한 실제 작업

- U-Boot 2026.01-dirty, vendor Linux 5.10.157-debian-g3b6b9ca51034-dirty, Debian 12 설치 및 root login PASS.
- eMMC p24 3 GiB rootfs Fastboot 66/66 ACK, 16 MiB x192 CRC32 readback PASS. 전체 eMMC backup/recovery 미확립.
- 수정 Initramfs 설치 및 LDFW 설치 SHA256 일치. boot1 saveenv ACK, reset 후 env reload OK, bootdevpart=24 decimal, 5초 countdown, 자동 bootcmd 및 systemd rootfs PASS.
- LDFW decryption success 5회, KASLR enabled. 이전 U-Boot TRNG SMC -1/No RNG device 및 FMP/SMU/access control 오류 미관측, Linux hwrng rng_current=none은 미해결.
- STEP29-5 보조 GPT 7 sectors(3584 B) 복구 PASS. primary CRC c4224675 unchanged, tail CRC 857542f7, entry CRC b76c7246. p24 extent 유지. 실제 Linux alternate GPT warning 사라짐, systemd 0 failed units.
- OV5647 runtime DT 및 I2C client 7-0036 등록만 PASS. 실제 Chip ID/ACK/CSI/영상 미검증. HDMI 미검증.

## 환경 및 필수 산출물

- Windows 11, WSL2 Ubuntu 24.04, FTDI 1.8V UART /dev/ttyUSB0 115200 8N1, COM12는 Linux USB ACM. 새 PC/연결 시 실제 COM 번호 확인.
- WSL ~/soc-project/linux510-vendor (base 3b6b9ca5103485746684be1921bc01c0c04c8420), ~/soc-project/linux510-out-base (OUT), ~/soc-project/u-boot (127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3). 교수님 reference ff875bb8fa31bfece6f6b1e937374761fea31170, LK와 학생 U-Boot 구분.
- 원본 kernel OUT/systemd-kernel-RgINyh; 144 matching modules, early 42. Integrated rootfs OUT/debian-integrated-fzq_8b47, flash OUT/flash-prep-gS79HJ. Root UUID 91c58707-3ba3-4eff-9441-f4288b5426e1.
- eMMC DP6DAB 122142720 x512 B. p24 = U-Boot mmc 0:18(hex), Linux /dev/mmcblk0p24, extent 0x88b010..0x747bfaf. env MMC dev0 hwpartition2 (Linux boot1), 64 KiB x2 offsets 0/0x10000.
- /boot/Image 46926148 B CRC fb52d892 RAM 0x80000000; /boot/e850-storage-disabled.dtb 161412 B CRC 8c6182ea RAM 0x8c000000; /boot/initramfs-e850-storage-identityfix.cpio.gz 2336458 B CRC 8273166c RAM 0x8c300000, SHA256 60a7f618f458d86d508a0413ec18a1742220cfa01438d367f9240d2ba42bffcf. 기존 archive 보존. /EFI/firmware/ldfw.bin 4112384 B SHA256 b9695a932133e3a85996ca88b0cd4ec85a04b99fda77d836ec877b946b9749be.
- RAM bootargs: maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage dummy_hcd.num=0 e850.vbus=1 e850.storage=boot root=/dev/mmcblk0p24. fdt_high/initrd_high=0x90000000. 기존 자동 bootcmd는 e850-auto-v2.py 참조.
- 로컬 metadata backup: C:\Users\Public\e850-repair-v2-20261207-153039-E850_4c5e1dc286a4. gpt-primary.bin SHA256 c0112a492a70d0f2f2be0a52fb7fdb43e26fb9cec0fcc0821c91b8836e9ef345; gpt-tail.bin(복구 전) 5f4d7bdbee52d1b58a8f7aa51ca77b0091d8e5ab5332e31478b44e08bb8127f3; boot1-env.bin(저장 전 128KiB) fa43239bcee7b97ca62f007cc68487560a39e19f74f3dde7486db3f98df8e471. 전체 복구 backup 아님.

## 미완료 및 안전 조건

- AUTOFS_FS=y, LOCALVERSION=-debian-r2 후보 호스트 빌드 PASS, 실보드 미검증. autofs4/automount, Linux hwrng none, 정상 종료 후 journald 손상 경고 재발, regulatory.db, vendor DT/probe 및 1 CPU/cpuidle 제한 등 원인 검토. 경고 숨기기 금지. EFI/KVM 등 사용하지 않는 기능과 결함을 구분.
- 전체 eMMC 복구 미확립. 승인 없는 저장장치/boot0/boot1/env/GPT/firmware 변경 및 강제 전원 차단 금지. 원래 이미지 및 backup 유지. 후보와 원본 module ABI 혼용 금지.
- 최종: POWER 단독 부팅 후 USB ACM Linux 접속 검증, HDMI, OV5647 센서 I2C/CSI/영상, 자동 실행, DVS 확장. 완성 후 U-Boot/rootfs 반복 구축 불필요, 필요한 driver/DT/kernel만 수정.
- 원격 접속, HDMI GUI, 실제 영상은 미검증. Raw 로그/firmware/벤더 이미지/개인정보는 로컬에 보존.

## 기록 및 재개

[AGENTS.md](../AGENTS.md), [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md), [STEP29 실행 스크립트와 SHA256](../tools/boot-stabilization/README.md), [SYSTEM_REPRODUCTION_KO.md](SYSTEM_REPRODUCTION_KO.md). 이전 문서의 오래된 상태는 본 체크포인트로 대체한다. 매 의미 있는 결과 후 실험 기록과 HANDOFF 및 신규 실행 소스까지 같은 commit에 저장/검증. 새 대화는 실제 HEAD 및 이 문서부터 확인하고 완료된 시험 반복 금지. 모든 이전 수동 명령/로그를 전수 대조한 것은 아니며 repo-only 재현 미확립.

## 제3자 재현성 요구

사용자가 처음 보는 사람도 전 과정을 재현할 수 있는 수준의 문서화를 요구. [초심자 순차 가이드 및 재현성 감사](START_HERE_KO.md) 추가. 최종 config/dirty patch/untracked 소스/외부 입력 provenance/초기 보드 복구/신규 PC 독립 실행 검증 부족을 명시. cleanup 결과 수신 완료. 재현 입력 확보 및 검증을 다음 작업에 포함.

### STEP 29-6 실제 완료 (2026-12-07)

사용자 제출 e850-cleanup-20261207-172922-dcfdb1.log, 16321 B, SHA256 1bd7d249fd940e3c9ba10054a2fcd2a5a12dda67ced4369eac42ccf26e1ca8c4. 실제 WSL 전체 Image/modules 및 외부 e850-vbus/e850-cpuhp CC/LTO/MODPOST/LD 완료, AUTOFS_CANDIDATE_HOST_PASS, AUTOFS_BUILD_PASS_HOST_ONLY. config delta AUTOFS_FS n->y 및 LOCALVERSION -debian->-debian-r2만. 후보 OUT/cleanup-kernel-ev_rcc3q, release 5.10.157-debian-r2-g3b6b9ca51034-dirty. .config SHA256 74c0572ed8ea2441f40ab51af623c1b212bd9372181c536c548bf7dbcbc5df17, Image 338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b, Module.symvers cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6, modules.order 8eec9c696ecc384f4ca9e4347af4dd3ef439b055c57a7c2cc4656fe081e52098. 144 matching modules/vermagic/dependency guards는 기존 스크립트 성공 marker에 근거, 개별 module manifest 전문은 미제출. 원래 kernel 유지, 새 kernel 설치/부팅 미수행. 전체 build.log 전문 미수신; 모든 compiler warning 부재라고 단정하지 않음.

실기기 조회는 build 시작 시점의 기존 -debian kernel: systemd/p24 ext4 RW, RNG current none/available empty, /dev/hwrng char node만 존재; HW_RANDOM=y, HW_RANDOM_HISI=y, HW_RANDOM_EXYNOS_SWD unset, actual exynos-trng.c compatible samsung,exynos5250-trng 및 Makefile HW_RANDOM_EXYNOS 관측. Exynos850 SWD SMC/DT binding은 추가 검증 후 적용, 무조건 5250 MMIO compatible 사용 금지. journalctl --verify 3 files PASS, JOURNAL_VERIFY_RC=0 (현재 구조 무결성 검사이며 이전 정상 종료 경고 원인 해결 아님). journald active/result success. 실제 UTC 2026-04-27 (실험 날짜와 불일치), /dev/rtc* 출력 없음, RTC_DRV_S2MPU12=m, RTC_CLASS=y. RTC binding/module/시간 동기화 확인 필요. wireless-regdb 2026.05.30-1~deb12u1 설치됨, rootfs의 upstream/debian db와 .p7s 파일 존재, cfg80211 built-in/require signed; 초기 initramfs에 firmware 미포함 가능성이 높으나 archive 및 trust key 검사 필요. AUTOFS_FS 기존 n 및 BINFMT_MISC=y. 원본 로그는 로컬 보존.

다음 STEP29-7: 이미 완성된 cleanup-kernel-ev_rcc3q 재빌드 금지. 기존 검증 identityfix archive의 42 early modules와 plan 경로를 -debian-r2에 맞추고 144 full module tree/manifest 보존, original helpers/UUID/DTB 및 기존 boot fallback 유지. 실제 초기 archive 내 regulatory.db/.p7s 및 console node 확인, 필요시 검증된 upstream 서명 pair만 추가. 신규 파일로 별도 설치/volatile boot 후 실제 systemd/autofs 확인, 영구 기본값 전환은 실보드 성공 후. 정확한 source/config/untracked/external module/manifest 재현 입력도 보존하되 제한 자료는 로컬 보존 및 승인된 출처 기록. 현재 사용자 질의는 완료 여부; 추가 실험 명령 미제시. No reboot required now.

### STEP29-7 candidate integration and installation (NOT RUN)

New script tools/boot-stabilization/e850-r2-install.py, 15697 B, SHA256 72bc38495439963e9aff60f3a67f322bc9b4a4a251a5ff8fb96ba47074bdfa96, Git blob 917865fb7eb660448d10df9a9733ec32dd1e4658. Existing successful cleanup-kernel-ev_rcc3q reused; NO kernel rebuild. Save script in Public; run ordinary WSL user (no sudo): python3 -I /mnt/c/Users/Public/e850-r2-install.py. Requires existing SHA-verified e850-install-bootfiles.ps1 from STEP29-3 in same Public path, FTDI/USB preserved and COM12 free. Validate 4 actual candidate hashes, all 144 module hashes and vermagic, replace 42 early modules and matching plan release/dependency order in verified fixed archive, retain original non-module entries/helpers and DTB. Signed early module bytes unchanged; unsigned debug strip metadata check; real ARM64 BusyBox syntax to be run on WSL. Create distinct r2-candidate-* dir and bundle in Public. With existing lab authorization, INSTALL-R2 approval permits new files /boot/Image-r2, /boot/initramfs-r2.cpio.gz, /lib/modules/5.10.157-debian-r2-g3b6b9ca51034-dirty on current Debian p24 only. Verified old boot files, root UUID/systemd/release/RW/boot1 RO, free space; reuse actual STEP29-3 binary serial transfer and SHA256 for package and all installed files, no old file/module removal or overwrite, no saveenv/GPT write/reboot. Target extraction regular paths only, stop on destination already exists. Host bundle/temporary script retained. Python compile, synthetic newc roundtrip, exact prior PowerShell template transformations, embedded target Python compile PASS. Actual WSL integration/PowerShell/board NOT TESTED. Upload only e850-r2-install-*.log. After install, separately controlled volatile candidate boot and autofs validation; saved default still old. RNG/RTC/journal/firmware/other warning fixes and repro input archival remain. Do not repeat previous build. No claim of autofs runtime PASS yet.

### STEP29-7 actual installation PASS (2026-12-07)

Actual e850-r2-install-20261207-215315-279122.log 6315 B SHA256 19a62372db46ca6cec996d2daeec1225d419d1ae125cd06eeca55c21e7a8adf9. Candidate OUT/r2-candidate-n7hnhk4v, FULL_MODULE_HASH_AND_VERMAGIC_PASS 144, EARLY_MODULE_AND_ARCHIVE_PASS 42. Image-r2 46926148 B CRC c7fbcc92 SHA256 338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b; initramfs-r2.cpio.gz 2336867 B (0x23a863) CRC 97f70b02 SHA256 6111475ca702e8909217b459c28870de87581831aaab4ba242e659b0b166cf93. Bundle 99574518 B, expanded 325310993 B SHA256 e66543970db8772fb5ad2e75421078f1f639d69e35468c9a075fedde0d01d4ae. Transfer reached total, INSTALL_PASS matching bundle hash, R2_INSTALL_PASS and STEP29_7_INSTALL_COMPLETE. Actual p24 new /boot/Image-r2, /boot/initramfs-r2.cpio.gz and matching 144 module release installed with per-file verification by script; original boot files retained. Existing DTB unchanged. Current old kernel remains running; new candidate not yet booted. No new saveenv/GPT write/reboot. Do not repeat build, integration or install.

### STEP29-8 one-time r2 boot (NOT RUN)

New e850-r2-test.py (7865 B SHA256 7ff2311f36106378f4dbfa3d5d4b0052cc0e32d53286c934f881494da194ebe8, Git blob 5313dfd24e09e3ee21ba3cf58a79e8652039b987). Save Public, keep SHA-verified e850-auto-v2.py there, close Minicom; WSL sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-r2-test.py. TEST-R2 approval with physical recovery access. Software reboot via existing ACM (first this route, not previously validated), concurrent UART capture and interrupt only after U-Boot banner/countdown, check known saved env and LMB/MMC, actual new files ext4load & CRC including old DTB; one-time booti without setenv/saveenv. Actual runtime gates PID1/systemd, p24 RW, new release, Debian, running, zero failed, autofs registered and previous warning absent; also capture actual automount/remaining RNG/journal/firmware warnings. Python compile, prior actual LMB fixture, mock candidate boot and bad CRC rejection PASS; no actual software reboot/PowerShell/board test yet. If fails stop, no forced reset/power cycle; --at-uboot only if confirmed prompt and prior state appropriate. Default saved old boot unchanged, no raw writes. Upload e850-r2-test-*.log only. After actual pass, approve new default separately and cold POWER independent boot; remaining RNG/RTC/firmware/driver issues and repro archival not yet resolved.

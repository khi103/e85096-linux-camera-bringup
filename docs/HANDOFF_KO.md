# E850-96 Bring-up: 최신 체크포인트

- 기준: 2026-12-08 16:12 KST STEP37 실제 r3 부팅 및 runtime PASS, bootargs gate FAIL. 마지막 관측 live r3 Debian12 p24 ext4 rw,noatime, systemd running, failed units 0, COM12 root shell, RTC 정상. 기존 r2 early POWER 기본값 보존.
- 다음 STEP37-B: [e850-r3-args-test.py](../tools/boot-stabilization/e850-r3-args-test.py) Public 저장, WSL `sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-r3-args-test.py`, TEST-ARGS 승인. e850-r3-args-test-*.log 제출. 기존 r3 빌드/설치 반복 금지. 전원/USB/FTDI 연결 유지. no saveenv.
- 이전 evidence commit: e2fb5a4120208ce4658e1028d0c7d455a6c4667e. STEP37 실제 결과 및 다음 명령은 아래 참조.

## 완료된 기반

- U-Boot 2026.01-dirty, Linux 5.10.157 vendor, Debian 12, eMMC p24 3GiB 설치(66/66 flash, 192/192 CRC readback).
- LDFW 설치 및 environment 복구, KASLR enabled, 이전 FMP_SECURITY/SMU/GPT 경고 미관측. 보조 GPT 7 sectors 복구 완료.
- r2 AUTOFS_FS=y kernel 및 144 matching modules, 42 early modules 생성/별도 설치/실기기 부팅. autofs4 이전 오류 해결, binfmt automount 활성.
- r2 default saveenv: redundant MMC 저장/재로드 OK. 이전 host parser의 redundant 문자열 누락으로 false negative였으나 실제 reset 자동부팅 및 이후 live runtime 성공. 물리 POWER 시험도 실제 완료. [실험 기록](EXPERIMENT_LOG.md), [실행 코드](../tools/boot-stabilization/README.md).

## 고정 환경/복구 참조

- Windows 11, WSL2 Ubuntu 24.04, USB ACM COM12 VID:PID 1d6b:0104, FTDI 0403:6001 ttyUSB0 115200 8N1 1.8V. 새 PC 실제 포트 확인.
- WSL ~/soc-project/linux510-vendor (3b6b9ca5103485746684be1921bc01c0c04c8420), ~/soc-project/linux510-out-base (OUT), ~/soc-project/u-boot (127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3), LLVM clang-r450784e. 교수님 LK reference ff875bb8fa31bfece6f6b1e937374761fea31170.
- r2: OUT/cleanup-kernel-ev_rcc3q, OUT/r2-candidate-n7hnhk4v. eMMC p24=U-Boot mmc 0:18(hex), bootdevpart=24(decimal), UUID 91c58707-3ba3-4eff-9441-f4288b5426e1, eMMC DP6DAB 122142720 sectors x512, p24 extent 0x88b010..0x747bfaf.
- /boot/Image-r2 46926148 B CRC c7fbcc92 SHA256 338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b; /boot/e850-storage-disabled.dtb 161412 B CRC 8c6182ea; /boot/initramfs-r2.cpio.gz 2336867 B CRC 97f70b02 SHA256 6111475ca702e8909217b459c28870de87581831aaab4ba242e659b0b166cf93. /lib/modules/5.10.157-debian-r2-g3b6b9ca51034-dirty. Original Image/identityfix and old modules retained.
- Saved e850_kernel=/boot/Image-r2, e850_initrd=/boot/initramfs-r2-early.cpio.gz (2437822 B CRC b69cf007 SHA256 647a06150171801ac5368a98feafb3aee2bfe6d8f1b365cdb0938cbde4451742), bootcmd length 0x2532be, 5s countdown, bootdev=mmc, bootdevnum=0, bootdevpart=24, Image/DTB/initramfs RAM 0x80000000/0x8c000000/0x8c300000, fdt_high/initrd_high=0x90000000. Bootargs unchanged incl maxcpus=1 console=ram cpuidle.off=1 clk_ignore_unused e850.storage=boot. Full command values in e850-r2-default.py and experiment log.
- Original metadata backups C:/Users/Public/e850-repair-v2-20261207-153039-E850_4c5e1dc286a4; pre-r2 saveenv 128KiB backup C:/Users/Public/e850-env-r2-20261208-115011-E850_88b3fd199cdd/boot1-env.bin SHA256 4bafd752e0ee4d521cbc6ec37e5845797011b0a2c2d09ef721e52eb9b9bf92cf. Post-r2 environment raw backup not yet taken. Full eMMC recovery not established.
- Latest actual log and SHA see STEP29-9 final in EXPERIMENT_LOG. Previous handoff versions retained in Git history.

## 잔여 목표 및 제한

- RTC/time before build, journald unclean warning after orderly shutdown, Linux hwrng none, early regulatory.db/console, vendor DT/probe/module signature and 1-CPU constraints. Real cause and function verification, not log suppression. No blind SMC/voltage/clock changes.
- HDMI and OV5647 (client registration only prior) next after remaining baseline work, then actual video. DVS future project. USB disconnected boot, full restore and independent reproduction still unverified.
- No unapproved writes/reboot, destructive command or risky driver probe. Preserve working boot fallback. Reproduction: [START_HERE_KO.md](START_HERE_KO.md), source/config and manifest capture with access/license review, full untracked source/provenance and clean host/board test pending. Never upload private keys or raw firmware/logs by default.


### STEP37 actual r3 boot PASS, command-line gate FAIL (2026-12-08 16:10–16:12 KST)

Actual uploaded e850-r3-test-20261208-161021-85149b.log, directly read 120538 B SHA256 53103b30326b40b7adddcc116ca3ecaa60ba2b4c2797d4775f9a91b7627ee0bf. R3_PREFLIGHT_PASS, orderly reboot, U-Boot saved early-r2 baseline verified, LMB and MMC identity PASS, actual r3 Image/DTB/initramfs CRC 7ab0f2cf/8c6182ea/da3e801a and sizes PASS. RAM FDT print confirmed dummy_hcd.num=0 removed, but actual kernel command line and /proc/cmdline still contain it. Likely final U-Boot FDT setup overwrites chosen bootargs using environment; exact local source/binary relationship not yet established (remote pinned U-Boot ref lookup returned 404). No saveenv. R3_UART_PASS, actual wens certificate serial 61c038651aabdcf94bd0ac7ff06c7248db18c600 loaded at 1.780208s, no actual regdb load errors or emulated UDC warning captured. iw reg get returned global country 00 and rules; not RF functional proof. USB_STATE=CONFIGURED at 6.729444s, root identity at 7.950937s, early RTC restored at 8.073892s before systemd handover at 8.092615s. Live r3 Debian12 p24 ext4 rw,noatime, systemd running, zero failed units, autofs active/running, RTC_BIND_HCTOSYS_PASS, RTC/system epoch 1796713924, journal started/flushed without prior time/unclean warnings; CRNG init 12.403264s, rng_current none, initial console warning and vendor warnings remain. R3_SYSTEMD_AUTOFS_PASS and EARLY_RTC_RUNTIME_PASS actual. STOP: Candidate command line mismatch; no retry or forced power cut. Overall STEP37 partial PASS, bootargs FAIL; board last observed live r3, saved r2 early unchanged. Do not rebuild/reinstall/repeat successful gates independently. Raw log local.

### STEP37-B volatile bootargs correction (NOT RUN)

tools/boot-stabilization/e850-r3-args-test.py 6707 B SHA256 ed32ce86bdf5b5fcd4b841abc9d95b30d43494cd519919ebc55b9849a6c770bb Git blob 9970da3871a42abfbaaa76d198118f1c4ab80963. Save Public, keep exact prior log and helpers. Close Minicom; WSL sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-r3-args-test.py. Read-only local U-Boot source HEAD, bounded FDT code evidence and actual r3 config hash; recovery input guard and live r3 preflight. TEST-ARGS approval with physical recovery access, orderly reboot, verify saved r2 environment and load CRCs, setenv bootargs in RAM only removing exactly dummy_hcd.num=0, verify printenv, FDT and actual Linux runtime command line. No saveenv, flash, build, reinstall or forced power cut. Rechecking dependent boot/runtime evidence is necessary for the changed bootargs. Python compilation and mocked volatile command order, missing-change and persistent-write rejection tests passed in assistant container; actual helper integration and WSL/PowerShell/board execution not tested. Upload e850-r3-args-test-*.log; stop on error without retry. Expected STEP37B_R3_BOOTARGS_PASS. Promote r3 only after success and separately approved persistent environment update and POWER test; full eMMC recovery not established.

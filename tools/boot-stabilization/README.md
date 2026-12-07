# STEP 29 실행 코드 및 실험 기록

2026-12-07 기준. 원본 첨부에서 복구하고 기존 기록의 SHA256과 비교한 스크립트 목록입니다. 아래 명령은 역사적 실행 경로이며 성공한 쓰기 작업을 다시 수행하라는 뜻이 아닙니다.

| 파일 | SHA256 | 상태 |
|---|---|---|
| [e850-repair.ps1](e850-repair.ps1) | `4bc855cb7bf92232518efbf1a1bd627ae8e88dbf45ffd9d044c75afef3a879be` | 호스트 Base64 오류, 대체됨 |
| [e850-repair-v2.ps1](e850-repair-v2.ps1) | `c48c0d2d1cbbbd9d9ef1e0244fc25e6c9bbec9e6b5bbdc02837e4c5fa9278028` | 백업 PASS |
| [e850-install-bootfiles.ps1](e850-install-bootfiles.ps1) | `ee48a69510e4c9545c68a62213fa70f182898c9aab3a3dcda98222b021bde26f` | 파일 설치 PASS |
| [e850-auto.py](e850-auto.py) | `d662d4e6d0924c2567f3f4e650dc8d049ea17b1d18fc77ce11b02b2aaffb160c` | LMB guard 중단, 대체됨 |
| [e850-auto-v2.py](e850-auto-v2.py) | `1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20` | 실보드 reset 자동 부팅 PASS |
| [e850-gpt-repair.py](e850-gpt-repair.py) | `cb0c3cb3f284cfd330e9e51005961f6ebb0234048e964b3657078b9603a3bf55` | 보조 GPT 복구 PASS |
| [e850-kernel-cleanup.py](e850-kernel-cleanup.py) | `71b315ea7a31e8d3885171dad181ef4d8397e7a2f0db11fc9c7ca07f2e4a8c32` | 실제 host 빌드 PASS, 보드 미적용 |

## 실행 명령 (이력)

Windows PowerShell (Public에 해당 파일 보존):
```powershell
& "$env:PUBLIC\e850-repair.ps1"
& "$env:PUBLIC\e850-repair-v2.ps1"
& "$env:PUBLIC\e850-install-bootfiles.ps1"
```
WSL:
```bash
sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-auto.py
sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-auto-v2.py --at-uboot
sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-gpt-repair.py
python3 -I /mnt/c/Users/Public/e850-kernel-cleanup.py
```
각 스크립트 내부에 실제 UART/PowerShell/target 명령 및 안전 게이트가 있다. 사용자 원본 로그, firmware, eMMC 백업 및 바이너리 이미지들은 로컬 보존. 모든 이전 채팅/수동 명령 전체를 전수 대조한 것은 아니며 repo-only 재현 시험도 미완료. 기존 원본 로그를 공개하지 않는다.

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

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

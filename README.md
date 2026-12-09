# E850-96 Linux and OV5647 Camera Bring-Up

Windows 11 + WSL2 Ubuntu 24.04 호스트에서 WinLink E850-96(Exynos850)의 Linux 부팅과 OV5647 이미지 센서 구동을 단계별로 검증하는 실습 프로젝트입니다.

> **최종 갱신: 2026-12-09 (KST)**. STEP52 CPU8 Debian/EMS/CPUFreq 정책/eMMC 임시 파일 R/W 실제 PASS, STEP53 ACPM 10 C, STEP54 NUM_PROBE=0 실측 PASS(열 측정 정확성 BLOCKED), STEP55 소스/DT/빌드 준비 PASS, 대상 모듈 빌드 STOP 및 증분 재개 준비. [최신 HANDOFF](docs/HANDOFF_KO.md) 우선.

**최종 납품 기준:** 이 GitHub 저장소와 최종 보고서만으로 신규 실습자가 처음부터 동일한 시스템을 구현하고 검증할 수 있어야 한다. 별도의 교수님 제공 파일, 이전 채팅/개인 실험 파일 및 기존 PC 상태에 의존하지 않는다. 공개 upstream/도구는 정확한 취득 및 검증 절차를 문서화하고, 권리 제한 필수 입력은 합법적 확보/대체가 되기 전까지 재현 blocker로 기록한다. 독립 재현은 아직 미검증이다. [고정 협업 규칙](AGENTS.md), [재현 가이드](docs/START_HERE_KO.md) 참조.

## 현재 상태 및 빠른 시작

**처음 접하는 실습자는 [처음부터 재현하기: 단계별 안내 및 누락 항목](docs/START_HERE_KO.md)부터 확인하세요.** 현재 실보드 성공과 신규 환경 독립 재현 완료는 다릅니다.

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

## 최신 상태 및 다음 작업 (2026-12-07)

**실제 Debian 12 eMMC 자동 부팅 PASS (U-Boot reset).** LDFW/Environment 저장 및 reload, KASLR, FMP/SMU 기존 오류 미관측, 보조 GPT 복구 후 Debian 재부팅 확인. POWER 버튼만 누르는 독립 부팅 최종 시험은 남아 있다. STEP29-6 별도 cleanup kernel 호스트 빌드 PASS, 다음 matching boot artifact 통합 및 실제 검증. 최신 상태는 [HANDOFF](docs/HANDOFF_KO.md), [실험 이력](docs/EXPERIMENT_LOG.md), [STEP29 코드/명령/SHA256](tools/boot-stabilization/README.md) 참조. 성공한 쓰기 작업을 반복하지 않는다. HDMI/OV5647 실제 영상 및 DVS는 미완료. 전체 eMMC 복구 미확립.

## 저작권과 공개 제한

허락받지 않은 강의자료, 벤더 소스, 펌웨어, Android 및 Linux 시스템 이미지, 인증 정보는 GitHub에 업로드하지 않습니다. 원본 실험 로그를 공개할 때는 개인/장치 식별 정보 포함 여부를 검토합니다. 이 저장소는 학생의 자체 실험 기록과 직접 만든 호스트 스크립트를 관리합니다.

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

**2026-12-09 STEP47-B:** 실제 QoS 단독 적재 및 binding PASS. CPU8 RAM/storage off 유지, CPUFreq policy 없음. STEP47-C: 실제 DT dynamic governor 기본 선택과 per-domain mask 초기화 위험 검토, host-only patch candidate dry-run (NOT RUN); 원본 EMS load HOLD. [최신 체크포인트](docs/HANDOFF_KO.md).

**2026-12-09 STEP47-C:** EMS mask candidate dry-run PASS, 원본 source 미수정/미빌드. AMU 및 late scheduler initialization 미검증으로 원본 EMS 활성화 HOLD. STEP47-D host/live read-only audit (NOT RUN). [최신 체크포인트](docs/HANDOFF_KO.md).

**2026-12-09 STEP47-D:** EMS host/live prerequisite audit PASS; uarch-mlt absent, 70/70 query RC0, QoS/CPU8 baseline intact. STEP47-E isolated EMS mask candidate host build and ABI comparison (NOT RUN); no module activation or Image installation. [최신 체크포인트](docs/HANDOFF_KO.md).

**2026-12-09 STEP47-E:** 독립 EMS mask candidate build 및 226 import CRC/전체 symvers 비교 PASS; 기존 r3 unchanged. STEP47-F exact candidate RAM staging and temporary RO ECT evidence (NOT RUN); no module activation or Image installation. [최신 체크포인트](docs/HANDOFF_KO.md).

**2026-12-09 STEP47-F:** 수정 EMS exact RAM staging PASS (8304/8304 transfer, 260/260 decode, SHA), QoS/CPU8 유지. RO debugfs mount/unmount PASS, ECT ap_thermal unavailable. STEP47-G focused EMS/ECT prerequisite audit (NOT RUN); no module activation. [최신 체크포인트](docs/HANDOFF_KO.md).

**2026-12-09 STEP47-G:** EMS focused audit PASS (98/98 RC0, 15/15 phandles, candidate SHA), CPU8/QoS 유지. ECT probe precedes version print; AP Thermal availability not established. STEP47-H targeted ECT header and late-init audit (NOT RUN); no module activation. [최신 체크포인트](docs/HANDOFF_KO.md).

**2026-12-09 STEP47-H:** ECT header PARA/000e, 15584 B, 7 headers, RO mount/unmount and 66/66 queries PASS. EMS energy lookup/late-init issues identified; STEP47-I bounded ECT reader host preparation and unapplied index candidate (NOT RUN); no EMS activation. [최신 체크포인트](docs/HANDOFF_KO.md).

**2026-12-09 우선순위 조정 (계획):** STEP47-I 사용자 실행 중, 결과 미제출. 이후 OV5647 첫 프레임을 기존 r3 Debian에서 가능한 범위로 우선 검토. 전체 SoC 안정화 목표 유지, 실제 의존성과 안전 조건 검토 및 별도 승인 없이 probe/reboot 금지. [최신 체크포인트](docs/HANDOFF_KO.md).

**2026-12-09 STEP47-I / STEP48:** ECT reader host build PASS (139336 B, 5 import CRC), index patch dry-run 미적용. 전체 기능 정상화 목표 유지, 교수님 reference parity 및 전체 의존성/소스 통합 검토와 실제 ECT reader 구동을 한 실행으로 묶음 (NOT RUN). 수집/빌드 PASS를 기능 PASS로 간주 금지. [최신 체크포인트](docs/HANDOFF_KO.md).

**고정 수행 원칙 (2026-12-09):** [AGENTS.md](AGENTS.md)의 Fixed execution policy가 전체 기능 정상화 및 통합 작업의 기준이다. 임의 목표 변경, 불필요한 반복 조사/빌드/전송 금지. STEP48 사용자 실행 중, 결과 미제출. [최신 체크포인트](docs/HANDOFF_KO.md).

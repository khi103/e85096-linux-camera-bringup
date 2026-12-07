# E850-96 Bring-up: 새 대화 인수인계 및 최신 체크포인트

- 기준: 2026-12-07 17:21 KST 시작, STEP 29-5 GPT 복구 및 Debian 재부팅 PASS.
- 저장소: khi103/e85096-linux-camera-bringup, main (private).
- STEP 26 실험 증거 commit: [8e29a0be98179a1b1269ccb4225335b560fec4dc](https://github.com/khi103/e85096-linux-camera-bringup/commit/8e29a0be98179a1b1269ccb4225335b560fec4dc).
- 완료: EXP-093 STEP 5-9-10-28-3 실제 Debian systemd/root login PASS. 다음 STEP 29 잔여 오류 원인 검토 후 영구 부팅 (NOT RUN).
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
- systemd handover, Debian 12 root login, eMMC p24 RW root: PASS. 수정 artifact 영구 설치, bootcmd/saveenv, 독립 POWER cold boot, HDMI, OV5647 영상, DVS: NOT TESTED.

## 2. 마지막 근거와 보드 상태

최종 원본 로그: e850-runtime-20261207-142159-84dd8d5c2387.log, 108327 B, 1604행, SHA256 418c871cf88f7b21c12ff4f4f69d5740a333f591dfe44132fcc203687598f984. 이전 대화에서 검증 후 요약이 EXPERIMENT_LOG 마지막 STEP 5-9-10-26-8-6, STATUS 274, INSTALLATION_GATE 35에 기록됨. 원본 전문은 미업로드.

- 12/12 runtime 명령 rc=0, 42 modules; e850.stage1=storage e850.storage=verify root=/dev/mmcblk0p24.
- USB ACM setup complete/no host wait 6.308689 s; END mmc 6.971425 s, primary GPT/p24 인식.
- 8.011231 s Root identity matched: /dev/mmcblk0p24.
- 8.018404 s EXT4-fs mounted filesystem without journal. Opts: noload.
- 8.038768 s READ-ONLY ROOT VERIFY PASS; no switch_root. 시간은 kernel timestamp, POWER-to-boot 시간 아님.
- PID1 stage1-storage, ACM uid0 shell, /proc/mounts rootfs/proc/sysfs/devtmpfs/configfs만, 대상 ext4 정상 unmount. 위는 STEP 26 역사적 상태. 현재는 Debian RW root 실행 중이며 자동 ACM checker가 COM12 handle을 닫음. 전원/FTDI 유지. Minicom 마지막 출력 정지는 UART 누락 및 recovery shell 대기로 설명 가능, 자동 verify 반복 불필요.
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

## 4. STEP 28 완료 및 STEP 29 영구 부팅

2026-12-07 STEP 5-9-10-28-3 실제 Debian 12 eMMC 부팅 PASS. 첨부 e850-systemd-boot-20261207-150721-2aea33.log, 107049 B, Python splitlines 1225, SHA256 6ef2cbbd6457766a75fbc5148cb69005f4e60da093cbb75ca1d46303574c4e34. 동일 Fastboot session resume, stage 2336458 B OKAY 0.174 s, CRC 세 개 fb52d892/8c6182ea/8273166c 일치, FDT bootargs storage=boot, booti 성공. Kernel 8.013829 s root identity, 8.020894 s noload mount, 8.047064 s ordered mount, 8.069441 s PID1 handover, 8.244788 s systemd 252.39-1~deb12u2 running, 10.503433 s root remount, 12.417796 s crng init done. ACM 실제 Debian 12 ttyGS0 root autologin, root@e850-96 shell 응답, /proc/1/comm=systemd, /dev/mmcblk0p24 / ext4 rw,noatime, ID=debian, 고유 marker 및 RC=0. 자동 SYSTEMD_ROOTFS_NOT_CONFIRMED는 실제 증거와 모순되는 host 판정 false negative(ANSI/line ending 처리 가능성, 정확 원인 미확정). 수동 근거 판정 PASS, 재부팅/재시험 불필요. U-Boot TRNG SMC -1, FMP/SMU access control failure, alternate GPT invalid 및 autofs4 미지원 경고 지속. 전체 service 상태/장시간 안정성/하드웨어 RNG/복구 미확립. 1 CPU 제한 유지. 시간은 kernel timestamp, 전체 power-to-login 시간 아님. raw log 미업로드.

STEP 29 영구 부팅: 현재 Debian RW root 및 전원 유지, 강제 전원 차단 금지. 다음은 현재 성공 세션에서 수정 initramfs를 안전하게 전송하여 기존 /boot 원본을 보존한 별도 파일로 설치하고 해시 확인, boot1 환경 영역 읽기 백업 및 외부 보존, 이후 승인된 U-Boot 자동 bootcmd 저장 및 PC 없이 cold boot 검증. 아직 실제 설치/환경 쓰기/POWER 부팅 미실행. boot1 force_ro 해제 또는 직접 write, GPT repair, 전체 flash, firmware 쓰기 금지. p24 쓰기 승인과 boot1 환경 저장 승인은 구분. 이번 응답에서는 추가 명령 실행을 요구하지 않고 성공 기록 및 다음 목표만 확정.


## STEP 29 우선순위 정정 (2026-12-07)

사용자가 기존 목표는 단순 Debian 부팅이 아니라 오류/경고 원인 해결과 안정적인 독립 부팅임을 재확인했다. STEP 28-3 실제 Debian boot PASS는 유지하되 영구 부팅 설정으로 바로 넘어가지 않는다. 현재 실행 중인 Debian을 유지하고 기존 로그와 LDFW 후보의 형식/출처/호환성, TRNG/KASLR, FMP/SMU, alternate GPT, environment bad CRC 및 autofs4/driver probe 문제를 원인별로 검토한다. 기능적 결함과 의도된 설정/선택적 기능 경고를 구분하고 경고 숨김으로 해결을 주장하지 않는다. EFI 경로를 사용하지 않는다면 대체 boot 경로 검증과 EFI 자체 복구를 구분한다. 새로운 실험 결과 없음. 기존 전체 백업/복구 제약, 별도 승인 전 boot1 쓰기/saveenv/GPT repair/firmware load 금지 유지. 필요한 조치 후 영구 부팅 완성. 긴 명령 및 불필요한 반복 금지.


## STEP 29-1 실행 파일 준비 (NOT RUN)

공식 U-Boot v2026.01 보드 문서 및 LDFW loader 변경 소스 https://lists.u-boot-project.org/pipermail/u-boot/2025-August/596080.html 검토: LDFW는 EL3 Monitor를 통해 TRNG를 지원하며 ESP 경로 및 raw partition fallback이 있다. 실제 학생 소스의 fs backend/bootdevpart 적용 방식과 ldfw.img 형식은 검증 필요. 기존 Android GPT에 ESP/ldfw 전용 partition 없음. FMP/SMU와 LDFW 인과관계 미확정. 현재 Debian 부팅 PASS 유지. 이번 대화에 e850-repair.ps1 (8285 B, SHA256 4bc855cb7bf92232518efbf1a1bd627ae8e88dbf45ffd9d044c75afef3a879be) 제공: Windows Public에 저장, PowerShell `& "$env:PUBLIC\e850-repair.ps1"` 실행. COM12 기존 Debian root guard, RNG/실패 서비스/관련 dmesg, /boot 조회, GPT 앞/뒤 34 sectors 각각 및 boot1 env 후보 128 KiB 읽기 백업, host/target hash 비교, 실제 WSL firmware 후보와 U-Boot/FMP 소스 및 GPT/env CRC 분석. Bash/Python 문법 검증 PASS, PowerShell 및 보드 미시험. 결과는 Public e850-repair-* 폴더의 result.log만 제출, bin backup은 로컬 보존. 전체 eMMC/boot1 백업이 아니며 이전 장시간 I/O 위험 때문에 소량 조회에 한정. 실제 firmware/환경/GPT 쓰기, reboot 없음. 이번 파일은 대화 첨부로 제공되며 repository에 script bytes는 아직 저장하지 않음. 이후 결과로 원인별 수정 결정, 경고 숨김 금지.


## STEP 29-2 현재 작업

2026-12-07 STEP 29-1 실제 result.log 15180 B SHA256 07d797e74bdc8c91799d0c06acb122d46d125f8f0dbcce8c9517e4fb4da604eb. Debian PID1 systemd, p24 RW, 0 failed units, running, entropy=256, rng_current=none, boot1 force_ro=1, 512 B sector/122142720 sectors. FMP/SMU SMC -1 on both hosts, alternate GPT invalid, autofs4 unavailable; CONFIG_AUTOFS_FS unset. LDFW candidate 4112384 B SHA256 b9695a932133e3a85996ca88b0cd4ec85a04b99fda77d836ec877b946b9749be, first LE magic 0x10adab1e matches actual U-Boot source. Actual loader first attempts /EFI/firmware/ldfw.bin then raw ldfw partition; default part 1, bootdevpart parsed decimal. Max 4MiB, 0x88000000; init_ldfw walks blob headers and invokes EL3 SMC. Actual FMP driver direct secure monitor calls return -1; causality with LDFW not established. No firmware load, writes or reboot. Backup stopped at PowerShell FromBase64String overload error (unparenthesized -replace argument); no verified backup. STEP 29-2: e850-repair-v2.ps1 attachment 7913 B SHA256 c48c0d2d1cbbbd9d9ef1e0244fc25e6c9bbec9e6b5bbdc02837e4c5fa9278028, correct decode via separate variable; omit completed source/runtime checks, retain live guard and three read-only metadata backups, inspect complete LDFW header chain and actual fs probe/env config. Embedded bash/Python syntax checked; PowerShell/board untested. Save Public and run `& "$env:PUBLIC\e850-repair-v2.ps1"`; upload only result.log, keep binary backups local. No GPT/env/firmware writes yet; after evidence, choose real LDFW path and GPT recovery, do not conflate CRC or header match with firmware compatibility. Script bytes delivered via chat attachment only.


## STEP 29-3 현재 작업

2026-12-07 STEP 29-2 실제 result.log 3390 B, splitlines 93, SHA256 38defb849f5fb00f7352b70b51e51d0a398fda70444ac8289332d52b8a2beb93. Debian PID1 systemd/p24 ext4 rw, boot1 force_ro=1, 512-byte sectors, 122142720 sectors. Metadata backups verified host/target hash in C:\Users\Public\e850-repair-v2-20261207-153039-E850_4c5e1dc286a4: gpt-primary.bin 17408 B SHA256 c0112a492a70d0f2f2be0a52fb7fdb43e26fb9cec0fcc0821c91b8836e9ef345; gpt-tail.bin 17408 B SHA256 5f4d7bdbee52d1b58a8f7aa51ca77b0091d8e5ab5332e31478b44e08bb8127f3; boot1-env.bin 131072 B SHA256 fa43239bcee7b97ca62f007cc68487560a39e19f74f3dde7486db3f98df8e471. Neither full boot1 nor full eMMC backup. Primary GPT header and entry array CRC valid (0xb1fdacdd / 0xb76c7246), count 24 entries x128 B, last usable 122142686. Tail header duplicates primary geometry (current LBA1, alternate 122142719, entries LBA2), so not valid alternate header at last LBA. Both redundant ENV offsets 0/0x10000 stored CRC=0, computed redundant CRC=0xda0cf517, flag=0. LDFW 6 valid headers cover all 4112384 B, no trailing bytes, CryptoManagerV50/fmp_fw_V20/drm_fw/srpmb_fw/hdcp_fw/tail_fw. Header format valid, signature/EL3 compatibility not established. Actual fs_set_blk_dev_with_part() loops supported FS probes, CONFIG_FS_EXT4=y; LDFW file loader uses generic fs_read, so p24 ext4 /EFI/firmware/ldfw.bin and bootdevpart=24 (decimal) is supported by reviewed source path, target verification still required. No board writes/reboot yet.

STEP 29-3 NOT RUN: deliver e850-install-bootfiles.ps1 (8904 B SHA256 ee48a69510e4c9545c68a62213fa70f182898c9aab3a3dcda98222b021bde26f; embedded target Python compile PASS; actual PowerShell/board untested; script bytes provided as conversation attachment). Save to Public; run `& "$env:PUBLIC\e850-install-bootfiles.ps1"` and enter INSTALL if approved. Verify existing 3 local backup hashes and both host input hashes, target systemd/p24 UUID/RW and original archive, then transfer 2 files over existing COM12 with bounded binary chunks/ack and SHA verification; install new /EFI/firmware/ldfw.bin and /boot/initramfs-e850-storage-identityfix.cpio.gz without replacing existing originals. Only p24 file additions; no boot1/GPT write, no firmware execution or reboot. Upload result.log only. After install, plan separate approved U-Boot env configuration with bootdevpart=24, test actual LDFW/TRNG/FMP/SMU, use verified fixed initramfs and known bootargs for automatic boot. Alternate GPT recovery needs separately approved exact metadata plan and offline/unmounted target; no blind repair on running root. CONFIG_AUTOFS_FS and residual functional warnings remain. Do not claim warning resolution until observed. No repeated completed diagnostic. Preserve current Debian and all local backups.


## STEP 29-4 현재 작업

2026-12-07 STEP 29-3 actual result.log 717 B, SHA256 f6dc72abe16f1b43c8d472cdd30df83eb1eebe821f388bb5cf0d3746d4634131. Existing metadata backups revalidated locally; LDFW 4112384 B INSTALL_PASS SHA256 b9695a932133e3a85996ca88b0cd4ec85a04b99fda77d836ec877b946b9749be, initramfs 2336458 B INSTALL_PASS SHA256 60a7f618f458d86d508a0413ec18a1742220cfa01438d367f9240d2ba42bffcf, INSTALL_COMPLETE. Actual p24 /EFI/firmware/ldfw.bin and /boot/initramfs-e850-storage-identityfix.cpio.gz file installation PASS based on known script guards/hash/fsync and completion markers, originals retained. No firmware execution/GPT/env write/reboot. Systemd PASS remains.

STEP 29-4 NOT RUN: e850-auto.py provided as chat attachment (17918 B, SHA256 d662d4e6d0924c2567f3f4e650dc8d049ea17b1d18fc77ce11b02b2aaffb160c; Python compile, real prior UART CRC/layout/header fixtures, mocked normal/load failure/CRC mismatch/save failure gates PASS; PowerShell/board untested). Save to Public; WSL `sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-auto.py`. Existing FTDI attached, Minicom closed, physical access. Separately approve SAVEENV only if lab approval and acceptance of incomplete recovery; LDFW EL3 compatibility not yet verified and failure may obstruct U-Boot recovery. Script verifies existing local 128KiB env/GPT backups, local config, LDFW hash; requests orderly Debian poweroff via COM12; user confirms actual off by OFF then physical POWER on, script stops autoboot. U-Boot version/layout/MMC guards, verifies actual new on-media LDFW and corrected initramfs read/CRC, rehearses guarded ext4 bootcmd (no Fastboot), sets bootdev=mmc/bootdevnum=0/bootdevpart=24 decimal, bootdelay=5 and verified bootargs/addresses, saves environment via supported saveenv once and only on success resets from U-Boot to test automatic startup. No raw boot1/GPT/boot0 write. Captures UART and COM12 systemd/RNG/warnings, upload e850-auto-*.log only. If failure, preserve state, do not retry or force power cut. If already at known U-Boot prompt option --at-uboot skips shutdown, not after save or arbitrary state. This combines LDFW path/env repair and automatic boot setup to minimize cycles; not proof firmware, FMP/SMU or cold boot succeeds. Alternate GPT correction separate offline approval. autofs4 and other warning resolution pending. U-Boot official v2026.01 board doc https://docs.u-boot-project.org/en/v2026.01/board/samsung/e850-96.html and command parsing docs consulted; actual source already reviewed. Script bytes in conversation only; no raw logs or firmware uploaded.


## STEP 29-4 실제 실행 중단 (2026-12-07)

사용자 실제 e850-auto.py 출력: SAVEENV 승인 입력, Debian systemd/p24 RW guard PASS, orderly poweroff request, UART에서 all filesystems detached, syncing, reboot: Power down 확인. OFF 입력 후 물리 POWER 버튼으로 U-Boot 2026.01-dirty 재진입 PASS. bdinfo에서 Unexpected LMB reservation count로 중단; saveenv/bootdevpart/bootcmd 변경 및 firmware 실행 미수행(해당 단계에 도달하지 않음). 현재 U-Boot prompt 상태 유지, 추가 power cycle 불필요. 다음: WSL tail -60 /mnt/c/Users/Public/e850-auto-20261207-165323-dfdc18.log 출력으로 실제 DRAM/LMB 전체 구간 확인; count만으로 오류 판단하지 말고 실제 적재/relocation 범위와 예약 영역 비중첩 검증 후 기존 세션 재개. 원본 로그 전문 미확인. GPT/env write 및 재부팅 금지 유지.


## STEP 29-4 LMB guard 수정 (2026-12-07)

실제 UART bdinfo: DRAM bank0 0x80000000–0xffffffff, reserved.count=5. 예약 범위 bab00000–bfffffff, f0000000–f01fffff, fcecc000–fceecfff, fceede00–ffffffff, 880000000–8ffffffff 모두 부팅 RAM 검사 범위 [0x80000000,0x90000000) 밖. 기존 7개 고정 검사 오류. e850-auto-v2.py (18391 B SHA256 1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20) 대화 첨부: 실제 예약 개수/인덱스/범위 및 중첩 검사, 5/7개 정상 및 count 불일치/중복/역전/중첩 거부 host test PASS, Python compile PASS. 보드 미시험. Public에 저장 후 WSL `sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-auto-v2.py --at-uboot`, 동일 U-Boot prompt 및 Minicom 종료 상태 유지, 기존 실습/복구 위험 승인 조건에서 SAVEENV 입력. 기존 shutdown/OFF/POWER 반복 없음. LDFW/bootcmd 저장 전 CRC 및 load rehearsal, saveenv 후 reset은 기존 승인 대상. 새 로그 하나 제출. GPT 수정 금지. 펌웨어 및 실제 자동 부팅 여전히 미검증.


## STEP 29-4 자동 부팅 및 LDFW 실측 성공 (2026-12-07 17:04 KST 시작)

실제 e850-auto-20261207-170401-d74df6.log 114177 B, 1479 splitlines, SHA256 122b4534335118c5925f45ed01e5eea6ef330f29c30fa4e7c5f4c5c2791a7abe. LMB 5 reservations PASS, MMC guards PASS, LDFW ext4 read 4112384 B CRC f7d85dff PASS, kernel/DTB/fixed initramfs CRC fb52d892/8c6182ea/8273166c PASS, volatile env rehearsal PASS. saveenv ACK OK, U-Boot reset 후 MMC env reload OK (Bad CRC 미발생), bootdevpart=24로 LDFW Decryption success 5회(6개 전체 blob 실행 검증 아님), 5초 countdown 자동 eMMC 3파일 적재/booti. 새 boot 구간에서 이전 TRNG SMC -1/No RNG device, FMP_SECURITY/SMU_INIT/RESUME/access control failure 미관측; 양 host fmp_mmc_sec_cfg init=1 이후 진행, KASLR enabled 0.373207s. Linux hardware RNG rng_current=none 유지(리눅스 hwrng 기능은 미확인); crng init done 12.357042s. Root identity 7.957295s, PID1 handover 8.012846s, root remount 10.478866s, ACM systemd/p24 ext4 rw/Debian 12/running/0 failed units, SYSTEMD_ROOTFS_PASS 및 RC0. **저장된 환경의 U-Boot reset 자동 부팅 PASS**; 물리 POWER cold boot 및 host-free 시험은 아직 미수행. Alternate GPT invalid 6.990932s, autofs4 missing 8.174454s, journald 이전 파일 corrupted or uncleanly shut down 후 rename/replace 10.949050s, 기타 플랫폼 probe/설정 경고 잔존. 원인 확정/전부 해결로 간주 금지. 다음 STEP 29-5: 현재 Debian RW 유지. offline GPT 교정은 검증된 primary/tail backup 및 정확한 변경 범위/별도 승인 후 수행; autofs4 및 Linux RNG 등 기능 원인 조사/조치, cold boot는 정상 shutdown 후 검증. saveenv/설치/성공한 reset boot 반복 불필요. 전체 eMMC 복구 미확립. 사용자 이번 질의는 정상 여부 판정으로 새 명령 요구하지 않음.


## STEP 29-5 현재 작업

STEP 29-5 offline alternate GPT repair preparation (NOT RUN). e850-gpt-repair.py delivered as conversation attachment, SHA256 cb0c3cb3f284cfd330e9e51005961f6ebb0234048e964b3657078b9603a3bf55. Uses previous tested UART/COM12 routines from auto-v2. Local gpt-primary/tail backups SHA256 checked; reconstruct secondary GPT from valid primary header/24 x 128 B entries, preserve partition count and all extents, 32-sector reserved table area starting LBA 122142687, actual 6-sector entries LBA 122142687..122142692, header LBA 122142719, no writes elsewhere. New header current/alternate/entry LBAs and CRC recalculated. Host synthetic fixture matching recorded geometry/table CRC, exact write scope, approval refusal, corrupt entry rejection, Python compile PASS; real backups only on user's host, actual board repair NOT TESTED. Source reference https://uefi.org/specs/UEFI/2.9_A/05_GUID_Partition_Table_Format.html and U-Boot mmc docs. Save to Public and run WSL sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-gpt-repair.py. Existing live Debian session: START to begin clean shutdown only, UART shutdown markers + OFF only after physical poweroff confirmed, press POWER when prompted; stop autoboot. Reconfirm live primary/tail CRC against existing backups, validate RAM layout/MMC/bootcmd, construct header in RAM, require separate REPAIR-GPT approval before raw writes limited to secondary GPT, verify entire expected tail and unchanged primary CRC, run existing bootcmd and collect live Debian evidence. No new saveenv, Fastboot, full backup, primary GPT/boot partitions/userdata write. Do not retry or force off on failure; keep local backups. Full eMMC recovery not guaranteed; lab authorization needed. If already at known U-Boot prompt use --at-uboot only with unchanged pre-write state. Current reset automatic boot PASS, cold independent boot not yet confirmed. Linux hwrng none/autofs4/other warnings remain. Script bytes not yet in repo, attachment provided.


## STEP 29-5 보조 GPT 복구 실제 성공 / STEP 29-6 다음 작업

실제 e850-gpt-repair-20261207-172120-35f720.log 117553 B SHA256 224ff36f4f8bdeaebcc311aad82ba1f366e50f1c3c15ff7946ba09a765180d59. Debian orderly shutdown, POWER -> U-Boot env read OK and LDFW decryption success five times, host intercepted countdown for repair. Prewrite primary/tail CRC c4224675/a83095a3 match backups. Wrote exactly secondary entries LBA122142687..122142692 and header LBA122142719 (7 sectors, 3584 B); entry CRC b76c7246, full 34-sector tail postwrite CRC857542f7, primary CRC c4224675 unchanged, same mmc part inventory; GPT_METADATA_REPAIR_PASS. Existing run bootcmd (manual command after repair, not an independent cold autoboot) -> kernel GPT warning absent, p24 identity 7.955796s, systemd handover 8.011335s, RW Debian12, running, zero failed units, SYSTEMD_ROOTFS_PASS, DEBIAN_BOOT_PASS. FMP/SMU errors remain absent, KASLR enabled, Linux rng_current none. autofs4 missing and automount unsupported. Journal corrupted or uncleanly shut down warning recurred after orderly shutdown; cause unconfirmed. Existing vendor DT/driver probe warnings remain, 1 CPU/cpuidle off intentionally retained. No further GPT repair or saveenv needed. Cold host-free boot not yet verified.

STEP 29-6 NOT RUN: e850-kernel-cleanup.py (10103 B SHA256 71b315ea7a31e8d3885171dad181ef4d8397e7a2f0db11fc9c7ca07f2e4a8c32), conversation attachment. Save Public, run as normal WSL user (NO sudo) python3 -I /mnt/c/Users/Public/e850-kernel-cleanup.py. Verified Python compile, embedded bash -n, transport file SHA; actual WSL/build/board not tested. Uses existing e850-auto-v2.py SHA-verified COM12 read-only routines; requires retained file. Captures RNG registration/DT/module evidence, journal verification/time/RTC/shutdown service properties and signed regulatory DB presence, actual vendor RNG/Kconfig source. Original known working systemd-kernel-RgINyh config/Image/Module.symvers SHA guard, exact previous successful build flags and source snapshot, separate cleanup-kernel-* directory, only AUTOFS_FS=y and LOCALVERSION=-debian-r2 delta allowed, rebuild Image/modules plus two external modules, stage all 144 matching modules, vermagic/deps/hash verification; no existing artifacts overwritten, no target persistent writes or reboot. Full build.log stored in candidate directory, compact e850-cleanup-*.log in Public to upload. Source-specific RNG/RTC/journal/DT fixes not chosen blindly; remaining issue evidence gathered in same run. Full kernel rebuild selected to avoid CFI/LTO ABI mismatch and old/new module mixing; candidate still needs matching initramfs integration and actual controlled boot verification before persistent adoption. Do not claim autofs fixed yet. No raw log or binary uploaded to GitHub.

## 5. 금지 및 후속 게이트

- 전원/FTDI/COM12와 기존 recovery/원본 보존. 변경된 조건이 없으면 flash/readback/boot CRC/자동 root verify 재시험 금지.
- 전체 eMMC backup 실패 및 alternate GPT, FMP/SMU, LDFW/TRNG, environment bad CRC/default env 미해결. 추가 flash/erase/GPT repair/boot0/boot1 write/saveenv/임의 firmware load/copy/위험 driver probe 금지. STEP 28에 한해 별도 승인과 물리 접근 조건에서 계획된 U-Boot 재진입 및 boot-mode의 p24 mount/switch_root 허용; 다른 재부팅/쓰기 금지. p24 이전 설치 허용을 다른 쓰기 허용으로 확대하지 않는다.
- 이후: firmware/TRNG/환경 및 쓰기/복구 검토 -> 별도 승인 하의 e850.storage=boot 및 systemd handover -> 수정 archive의 지속 설치 및 자동 bootcmd/env 검증 -> USB/host 없이 독립 POWER cold boot/recovery -> HDMI -> OV5647 물리 I2C ID/CSI RAW -> DVS. 정상 부팅 완료나 일정 보장 없음.
- 보고서 파일 미수정 유지. 완전한 repo-only 재현 아직 검증 안 됨.

## 6. 근거 파일과 유지 규칙

- [AGENTS.md](../AGENTS.md): 매 세션 시작 및 체크포인트 갱신 규칙.
- [README.md](../README.md): 전체 기능 상태, 빠른 시작.
- [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md): 전체 순차 실험 이력; 최신 STEP 5-9-10-27 및 STEP 28 계획부터 확인.
- [STATUS_20261113.md](STATUS_20261113.md): 현재 상태와 역사적 상태; 최신 278절 우선.
- [INSTALLATION_GATE_KO.md](INSTALLATION_GATE_KO.md): 설치/Cold Boot 및 안전 조건; 최신 39절 우선.
- [SYSTEM_REPRODUCTION_KO.md](SYSTEM_REPRODUCTION_KO.md), [STORAGE_BOOT_DESIGN_KO.md](STORAGE_BOOT_DESIGN_KO.md), [BRINGUP_PLAN_20261111.md](BRINGUP_PLAN_20261111.md): 구조/재현/설계/초기 계획. 이전 날짜의 상태 서술이 현재 기록을 덮어쓰지 않도록 주의.
- 교수님 reference: https://github.com/philipdekim-OnD01/e85096-dvs-bringup ; 학생 DVS fork: https://github.com/khi103/e85096-dvs-bringup ; 기존 U-Boot: https://github.com/khi103/e85096-uboot (별도 저장소, 수정하지 않음).
- 이후에는 이 문서의 체크포인트를 최신 실험과 함께 교체하고 실제 GitHub commit을 확인한다. 이전 실험은 EXPERIMENT_LOG/Git history에 유지. 자동 백그라운드 기록이 아니라 활성 대화에서 매 의미 있는 실험 결과마다 갱신하는 절차이다.

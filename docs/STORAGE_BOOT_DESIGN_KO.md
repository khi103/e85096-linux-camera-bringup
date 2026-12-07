# E850-96 저장장치 기반 Debian 부팅 설계 (STEP 5-9-10-15)

## 실제 입력 및 판정 (2026-12-05)

첨부 e850-boot-review-jrq56oss.zip을 직접 읽어 122488 bytes, SHA256 c29f44b4ac8f4afa84259084b67c430c99fb628e9699d8fa7bf1e69f82408608, 37개 파일, ZIP CRC 검사 정상 확인. ZIP 자체는 공개하지 않는다. SUMMARY에서 기존 세 복구 산출물 hash 일치, archive/boot-root 7개 파일 MATCH, staging 144개 확인. 실제 source-head 3b6b9ca5103485746684be1921bc01c0c04c8420, config SHA256 bdd6b8b5ce10afe37568578bfb167f5ae2443563bbf9741dfec5ff09a6036920. source-status의 신규 소스는 intent-to-add로 기록되어 별도 untracked 0개라는 결과와 모순되지 않음; local vendor diff의 전문은 미제공. Debian packages 183개, systemd/systemd-sysv/udev 252.39-1~deb12u2. ext4 3 GiB, 4096-byte block 786432개, clean, LABEL=rootfs, UUID c2461719-55af-4cdc-b9ce-cd26dabad35d. debugfs 실제 /etc/fstab 및 /sbin/init -> /lib/systemd/systemd, 대상 executable 0755 확인. 이는 호스트 이미지 분석이며 board Debian boot가 아님.

## 기존 구현과 새 코드

[initramfs/recovery-stage1](../initramfs/recovery-stage1)의 세 스크립트와 4개 plan은 첨부 ZIP의 실제 바이트를 Git blob SHA로 7/7 일치 검증 후 커밋 d80d550b7792dbabc017a168e5c06f48dcf0616c. 원본은 계속 복구용으로 보존한다. BASE/USB/VBUS/MMC plan의 행 수 34/26/25/14, 공통 의존성을 제외한 고유 42개. 기존 loader는 /proc/modules 기반 중복 적재 방지 및 insmod; 기존 init은 none/base/usb만 처리하고 USB helper는 host configured 이후 interactive shell 반복, storage root 전환 없음.

[tools/debian-rootfs/e850-prepare-storage-boot.py](../tools/debian-rootfs/e850-prepare-storage-boot.py) 신규 설계: SHA256 7876906b91f0e911b54ffbac73c58f96f010547041259f9cba3b3e47cb778d3a, Git blob e732dbf8c1f4fbeab95548e00648e3954b0ed9be, commit 3fa700773372aebd14b9ae39d9789db7fed12f2a. 실제 원본 archive hash guard 및 newc parser, 기존 42개 .ko/device node/파일 metadata 유지, init과 USB helper만 수정하고 stage1-storage 추가. USB setup-only는 gadget/VBUS 준비 후 return하여 USB host configured를 기다리는 기존 shell loop와 분리한다. init이 exec로 storage helper에 PID1 인계. MMC는 explicit mode/partition이 있을 때만 기존 mmc.plan으로 적재, 30초 장치 노드 대기. BusyBox 1.30.1 목록에 switch_root, mount, dd, od 등이 있지만 blkid가 없으므로 선택한 partition에서 4 KiB만 읽어 ext4 magic(0xEF53, offset 1080) 및 UUID(offset 1128, 16 B) 확인. partition capacity >= 3 GiB 확인. verify 모드는 ro,noload mount 후 실제 init/modules/fstab 검사 및 unmount, 복구 ACM 대기. boot 모드는 별도 승인 이후 사용; 일반 ro mount도 journal replay가 발생할 수 있으며 systemd가 rootfs를 RW remount할 수 있음. dev/sys/proc mount tree를 옮기고 exec BusyBox switch_root /newroot /sbin/init. 부분 move 실패 시 역순 rollback 시도; switch_root 이후 실패는 복구를 보장하지 않음. host 부재 상황에서도 정상 부팅 경로는 ACM configured를 기다리지 않도록 설계했지만 실제 UDC setup/이동/systemd handover는 미검증. 최초 실제 부팅은 물리 접근 가능할 때만.

후보 DTB의 bootargs는 e850.stage1=storage e850.storage=off, root 미지정으로 storage/ MMC를 활성화하지 않는다. 설치 대상 파티션을 임의로 p24로 가정하지 않는다. 기존 No-CQE 속성 및 RAM buffer 범위 보존. 별도 storage-boot-candidate-XXXXXX 디렉터리에만 archive/DTB/코드/ARTIFACTS.txt/BOOT_SCOPE.txt/SYSTEMD_CONFIG_REVIEW.txt를 생성한다. 기존 rootfs의 fstab LABEL=rootfs는 최종 설치 후보에서 label 유일성 또는 UUID 사용 검토가 필요하다.

## Linux kernel과 systemd의 호환성

기존 kernel 5.10은 systemd v252의 최소 버전(3.15)을 충족하지만 개별 설정은 별개이다. [systemd v252 README](https://github.com/systemd/systemd/blob/v252/README)와 실제 final.config 비교:

| 항목 | 실제 설정 | 판단 |
| --- | --- | --- |
| DEVTMPFS, CGROUPS, INOTIFY_USER, SIGNALFD, TIMERFD, EPOLL, UNIX, SYSFS, PROC_FS | y | 기본 요구 충족 |
| FHANDLE | n | upstream 명시 요구; mount/udev 호환성 검토 필요 |
| FW_LOADER_USER_HELPER | y | upstream 권고 n과 다름; vendor firmware 경로 영향 검토 |
| NET_NS | y | PrivateNetwork 지원 |
| USER_NS | n | PrivateUsers 사용하는 서비스 제약 |
| AUTOFS_FS, TMPFS_XATTR, TMPFS_POSIX_ACL | n | upstream 권장 기능 미포함 |
| CGROUP_PIDS | n | 프로세스 수 제어 제약 |

실제 systemd 실행 실패를 본 것이 아니므로 무조건 boot 불능으로 단정하지 않는다. 기존 .config나 module ABI를 즉시 변경하지 않으며, 호환 설정 보완이 필요한 경우 별도 출력 디렉터리에서 최소 변경을 검증하고 해당 Image/modules/rootfs를 같은 빌드 기준으로 다시 정합화한다. 기존 144개 module과 현재 rootfs의 무조건 재사용/호환을 보장하지 않는다. 기존 작동하는 recovery를 그대로 보존한다.

## 호스트 준비 시험 및 사용법

assistant 환경에서 Python py_compile, ZIP의 실제 7개 스크립트/plan을 포함한 synthetic newc archive, unchanged member 및 GNU cpio listing, x86 host BusyBox syntax와 4 KiB ext4 magic/UUID fixture PASS. 실제 ARM64 BusyBox/실제 initramfs/DTB 수정은 사용자 WSL에서 아래 builder로 확인해야 한다. 실제 mount, MMC probe, UDC handover 및 systemd boot는 아직 실행하지 않았다.

실행은 기존 성공 OUT 디렉터리를 명시한다.
```bash
python3 /mnt/c/Users/Public/e850-prepare-storage-boot.py "$OUT"
```
기존 원본 kernel/config/initramfs/DTB hash와 rootfs의 기존 recorded SHA256/크기를 확인, 3 GiB rootfs 자체 재해시/재빌드 없음. QEMU ARM64 BusyBox sh -n/od fixture 검사, fdtput 사본 bootargs 및 No-CQE guard, 후보 크기/CRC/SHA256 검사. 완료 marker STORAGE_BOOT_CANDIDATE_READY 및 PASS (HOST ONLY; STORAGE DISABLED; NOT BOOT TESTED). 실제 장치 전송/재부팅 없음.

## 아직 필요한 설치 결정

2026-12-07까지 보드 물리 조작 불가. host-only 작업 우선. 실제 저장장치 접근/설치/bootloader boot path는 기존 alternate GPT/FMP/SMU/backup panic, 정확한 partition과 독립 U-Boot boot 경로, LDFW/ESP, 백업 및 교수님 승인 검토 이후에만 진행. GPT repair/flash/saveenv/새 모듈 probe/재부팅 금지 조건 유지. U-Boot 자동부팅 설정이나 실제 저장장치 write는 이 코드에 포함하지 않았다. 후보 준비가 독립 전원 부팅 완료를 의미하지 않는다. README, STATUS, EXPERIMENT_LOG, 재현 가이드를 동시 갱신. 보고서 아직 수정하지 않음.

## 실제 WSL 후보 생성 결과 및 다음 커널 (2026-12-05)

사용자 WSL storage-boot-candidate-9gbtsu5f에서 ARM64 BusyBox 및 superblock fixture PASS. initramfs 2336122 B/CRC32 eae965a1, DTB 161412 B/CRC32 8c6182ea, 기존 buffer 이내, storage disabled, 실제 board boot 미검증. 정확한 SHA256은 EXP-093 STEP 5-9-10-16 참조. 기존 recovery image와 3 GiB Debian rootfs는 보존한다.

systemd v252 공식 README의 CONFIG_FHANDLE 요구에 따라 [호스트 전용 별도 호환 커널 빌드](../tools/debian-rootfs/e850-build-systemd-kernel.sh)를 준비했다. 현재는 CONFIG_FHANDLE=y 및 LOCALVERSION=-debian만 변경하고 optional config/vendor firmware helper는 유지한다. 실제 boot failure의 증거는 아직 없으며 필수 요구사항에 근거한 선제적 호환성 보완이다. 새 O= 출력과 matching 144 modules를 생성한 후 기존 rootfs 사본/새 initramfs를 재정합화한다. 기존 후보의 KVER/UUID/hash guard는 현재 이미지에만 해당하고 그대로 새 kernel에 사용할 수 없다. 스크립트 bash -n 및 blob 검증 완료, 실제 WSL 실행 미수행.

U-Boot 기존 ext4load/booti 지원 구성과 이전 GPT inventory를 근거로 승인된 기존 ext4 partition에 /boot artifacts와 rootfs를 함께 두는 설치 후보를 우선 검토한다. p24 userdata는 용량상 후보이지 쓰기 승인이나 데이터 삭제 허용이 아니다. 공식 E850-96 U-Boot ESP/LDFW/USB 부팅 문서를 참고하되 GPT 재작성/erase/USB host 전환은 수행하지 않는다. 수동 ext4load/booti 성공, 안전한 복구 및 환경 저장 조건 확인 후 자동 부팅 검증으로 진행. LDFW missing과 boot1 env bad CRC는 미해결이다.

## Debian 호환 커널 호스트 빌드 성공 (2026-12-05)

사용자 실제 WSL 완료 화면에서 5.10.157-debian-g3b6b9ca51034-dirty 및 SYSTEMD KERNEL BUILD: PASS (HOST ONLY; MODULES STAGED; NOT BOOT TESTED), 외부 2개 모듈 빌드와 기존 config hash 검증 확인. STEP 5-9-10-17 HOST PASS. 다음은 새 kernel manifest 수집 및 기존 rootfs 사본/초기 initramfs의 모듈 release 정합화. 기존 kernel용 storage candidate를 새 kernel과 혼용하지 않는다. 실제 부팅과 systemd 호환성은 아직 검증하지 않았다.

## Kernel 및 Debian 이미지 통합 (2026-12-05)

사용자 실제 신규 build manifest에서 FHANDLE 및 LOCALVERSION 두 항목만 변경, new release 5.10.157-debian-g3b6b9ca51034-dirty, 144 module hash rows, Image SHA256 6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc 확인. [e850-integrate-debian-boot.py](../tools/debian-rootfs/e850-integrate-debian-boot.py)에서 기존 Debian rootfs 및 신규 빌드를 정합화한다.

- 고정된 기존 rootfs/candidate/new kernel hash 및 144개 모듈 manifest 검증. 이전 e850-prepare-storage-boot.py의 newc parser를 SHA256 확인 후 재사용(동일 디렉터리 필요).
- 실제 이전 storage archive의 42개 초기 모듈 집합 및 4개 plan 유지. 새 빌드의 모듈로 교체하고 unsigned 모듈만 debug-strip, 선언된 의존성/metadata/새 release 경로 확인 및 depmod. signed 사본 변경 금지. 원래 init/USB 코드와 device node는 유지; storage helper UUID만 새 rootfs와 정합화.
- 새 regular file rootfs-integrated.ext4를 원본의 sparse 사본으로 만들고 새 UUID 설정, filesystem feature 변경 시 중단. WSL private mount namespace에서 loop backing file 확인 후 기존 release 모듈 교체, 144개 모듈 hash 확인, /boot/Image, /boot/e850-storage-disabled.dtb, /boot/initramfs-e850-storage.cpio.gz 복사 및 fstab UUID 설정. 기존 source image/hash 보존, unmount 후 e2fsck와 SHA256. WSL sudo/unshare/loop/e2fsprogs 지원 필요; 실패 시 새 output만 보존하고 오류 확인. 실제 통합 및 device boot 미검증.
- 후보 DTB는 e850.storage=off, root 미지정. 이미지에 /boot 파일이 있어도 물리 POWER 자동 부팅이 완성된 것은 아니다. 기존 GPT/설치 대상/복구 가능성/승인, LDFW 및 U-Boot env 문제가 남음. 12월7일까지 host-only.

실행 (검증된 경로에 한정, WSL):
```bash
python3 /mnt/c/Users/Public/e850-integrate-debian-boot.py "$HOME/soc-project/linux510-out-base/debian12-rootfs-lh5OH0" "$HOME/soc-project/linux510-out-base/systemd-kernel-RgINyh"
```
완료 marker: INTEGRATED_BOOT_READY=... 및 DEBIAN BOOT INTEGRATION: PASS (HOST ONLY; NOT INSTALLED OR BOOT TESTED). Python/Bash syntax와 실제 ZIP script/plan 기반 mocked module fixture 통과. 실제 WSL 파일시스템 loop mount 및 새 ARM64 boot 미시험.

## 통합 이미지 실제 생성 성공 (2026-12-05)

사용자 실제 WSL 통합 완료 화면: debian-integrated-fzq_8b47, Image-copy module and boot file verification: PASS, 최종 e2fsck Pass 1~5/15940 files/230903 blocks, ROOTFS_UUID=91c58707-3ba3-4eff-9441-f4288b5426e1, DEBIAN BOOT INTEGRATION: PASS (HOST ONLY; NOT INSTALLED OR BOOT TESTED), prompt 복귀. Image 46926148 B SHA256 6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc, DTB 161412 B SHA256 1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16, initramfs 2336451 B SHA256 7671d90d4d2526be2cd0f1550ee349c39c9b43aa0977b9523227ff54df38fd5d, rootfs-integrated.ext4 3221225472 B SHA256 2825d9e4000e58d59e9a24736e2284587b90261aabf752ade20f19f84c4d53fb. **STEP 5-9-10-19 HOST INTEGRATION PASS**. 원본 이미지 및 신규 144개 full modules/42개 early module subset 정합성 등 선행 검사는 통합 스크립트 최종 marker에 근거. 실제 board 부팅 미검증.

다음 STEP 5-9-10-20: 통합 이미지 ext4 features 및 호스트 fastboot/sparse 도구 확인, [설치 및 Cold Boot 검증 계획](INSTALLATION_GATE_KO.md) 참조. p24 userdata 기존 데이터 삭제/설치 허용 및 복구 가능성 미확인, 기존 backup 중단. 설치 대상 확정 전 flash/쓰기 금지. 기존 3 GiB 통합 이미지 재빌드 불필요. U-Boot fastboot 설치 방식은 별도 검토, 기존 stage 성공이 flash 성공을 보장하지 않음. U-Boot ext4load/booti 수동 확인 → verify(ro,noload) → Debian systemd handover → 자동 bootcmd/Cold Boot 순서. LDFW/환경 저장/alternate GPT 및 eMMC 안정성 미해결. 12월7일까지 물리 접근 불가이므로 host-only, 기존 보드 상태/연결/복구 산출물 보존. HDMI/Wi-Fi/SSH 및 camera 미검증/자동 실행 보류. 보고서 host integration 결과 반영 후보, 아직 미수정.

## U-Boot 자동 부팅 및 LDFW/Environment 후속 검증 게이트 (2026-12-07, EXP-093)

사용자 질문: bad CRC, LDFW 누락, EFI 자동 부팅 실패를 해결하지 않아도 되는가. 공식 U-Boot v2026.01 E850-96 문서(https://docs.u-boot-project.org/en/v2026.01/board/samsung/e850-96.html) 재확인. 기존 U-Boot env bad CRC/default environment는 OS 파일 CRC와 별개; 공식 보드 구성은 eMMC boot0에 bootloader/firmware, boot1에 environment, user area에 GPT/OS. 학생의 dirty build 실제 env backend/offset/size/HW partition 및 boot1 내용은 영구 저장 전 별도 확인, 복구 가능성 및 허가 검토 필요. 현재 저장 환경 초기화나 saveenv 수행하지 않음. LDFW는 공식 문서상 EL3 SMC로 적재되며 TRNG 등의 기능에 필요, 기본 ESP 내 /EFI/firmware/ldfw.bin 및 bootdev/bootdevnum/bootdevpart로 탐색 장치 설정. 단순 무해한 경고로 간주하지 않음. 실제 보드와 firmware 호환성/출처/라이선스/현 GPT와 탐색 FS/파티션 확인 및 TRNG 기능 검증을 systemd boot-mode(일반 mount 및 쓰기 가능) 진입 전 별도 검토 게이트로 추가. 기존 FMP/SMU 실패와 LDFW 누락의 인과관계 미확정; 임의 firmware 복사/ESP 포맷/GPT repair 금지. 이전 bootcmd=bootflow scan -lb 및 EFI 실패는 현재 수동 ext4load/booti로 우회하고 있음. 최종 독립 POWER boot 목표에는 기존 p24의 직접 ext4load/booti 기반 자동 bootcmd 후보와 정식 ESP/EFI 방식 비교 후 결정; EFI를 사용하지 않는 경우 EFI 부팅 자체의 복구가 필수는 아님. LDFW 적재는 bootcmd 선택과 별개. USB host scan 실패는 현재 gadget Fastboot와 구분, USB Host 전환 시 gadget 기능 상실 위험(공식 문서) 및 이후 HDMI/camera/DVS에 필요한 기능 기준으로 검토. 자동 verify -> firmware/TRNG 및 storage write/복구 검토 -> 별도 systemd handover -> 지속 boot artifact/env 및 자동 bootcmd 검증 -> USB/호스트 없이 POWER cold boot 및 recovery -> HDMI/OV5647/DVS 순서. 기존 backup 실패/alternate GPT/FMP/SMU 미해결, 전체 매체 안정성 또는 정상 자동부팅 주장 금지. 보고서 유지.

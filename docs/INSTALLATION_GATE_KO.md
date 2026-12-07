# 통합 Debian 이미지 설치 및 Cold Boot 검증 계획

## 1. 현재 실측 완료 범위 (2026-12-05, EXP-093 STEP 5-9-10-19)

WSL에서 debian-integrated-fzq_8b47 생성, Image-copy module and boot file verification: PASS, e2fsck Pass 1~5 정상, DEBIAN BOOT INTEGRATION: PASS (HOST ONLY; NOT INSTALLED OR BOOT TESTED) 및 prompt 복귀. 이전 144개 full module tree 및 42개 early subset의 hash/ABI/구문/보존 guard는 해당 통합 스크립트의 최종 marker에 근거한다. 실제 보드 설치/부팅/주변장치 작동은 아직 증명하지 않았다.

| File | Bytes | SHA256 |
| --- | ---: | --- |
| boot/Image | 46926148 | 6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc |
| boot/e850-storage-disabled.dtb | 161412 | 1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16 |
| boot/initramfs-e850-storage.cpio.gz | 2336451 | 7671d90d4d2526be2cd0f1550ee349c39c9b43aa0977b9523227ff54df38fd5d |
| rootfs-integrated.ext4 | 3221225472 | 2825d9e4000e58d59e9a24736e2284587b90261aabf752ade20f19f84c4d53fb |

Kernel release 5.10.157-debian-g3b6b9ca51034-dirty; Rootfs UUID 91c58707-3ba3-4eff-9441-f4288b5426e1. 최종 e2fsck 15940/196608 files, 230903/786432 blocks. 기존 rootfs/커널/복구 이미지 보존. 현재 DTB는 e850.stage1=storage e850.storage=off, root 미지정. 자동 실행하지 않는 의도적인 안전 설정이다. HDMI/Wi-Fi/SSH 자동 활성화도 보류 상태이다.

## 2. 설치 경로와 위험 구분

공식 U-Boot E850-96 문서: https://docs.u-boot.org/en/latest/board/samsung/e850-96.html (Booting Overview, Flashing Linux Images, Flashing Overview). 기본 공식 Linux 설치는 ESP/rootfs GPT 재작성 방식이고 boot0에는 bootloader, boot1에는 environment를 둔다. 현재 학생 보드 Android GPT/alternate header 이상/미완료 backup에 이 재작성 절차를 직접 적용하지 않는다. 공식 ext4 load 문서: https://docs.u-boot.org/en/latest/usage/filesystems/ext4.html.

기존 U-Boot에서 CMD_EXT4/CMD_FS_GENERIC/CMD_BOOTI 지원을 확인한 이력과 p24(userdata) 8957968~122142639 LBA/56592336 KiB의 실제 GPT 기록을 활용한다. 승인된 기존 파티션에 통합 ext4 이미지와 /boot 파일을 설치하고 U-Boot에서 직접 읽어 booti하는 방식이 1차 후보이다. GPT 전체 재작성 및 bootloader 교체를 피할 수 있다. 단, p24를 덮어쓰면 그 안의 기존 Android userdata 파일시스템과 데이터가 손실될 수 있다. p24가 빈 파티션이거나 삭제 승인되었다는 증거는 없으며 3 GiB만 쓰는 것도 안전한 데이터 보존을 보장하지 않는다. 이전 전체 eMMC backup은 panic으로 중단되어 p24 복구를 보장하지 않는다.

다른 장치로 부팅하는 대안은 microSD/USB storage의 실제 U-Boot 및 Linux controller 지원을 먼저 확인해야 한다. 공식 문서에서도 SD Boot ROM 경로는 미검증이며 USB storage는 USB host mode 등 전제가 있다. 기존 USB Fastboot gadget 성공은 USB host boot 성공이 아니다.

설치 transport는 U-Boot fastboot를 1차 검토하여 이전 Linux eMMC 장시간 backup 경로와 분리한다. 기존 RAM stage는 작은 파일의 RAM 전송 검증일 뿐 fastboot flash 성공 증거가 아니다. 3 GiB raw ext4의 호스트 sparse 파일 속성과 Android sparse image 포맷은 다르다. max-download-size/실제 partition name과 GPT 인식/sparse write 지원/분할 처리/복구 경로 확인 후에만 설치 명령을 확정한다. 현재 flash 명령 미제공. eMMC raw write 및 GPT repair, boot0/boot1 직접 쓰기 금지.

## 3. 원격 작업 중 남은 설치 준비 (STEP 5-9-10-20)

기존 이미지 재빌드/전체 해시 반복 불필요. 실제 통합 이미지의 ext4 feature 목록 및 호스트 img2simg/simg2img/fastboot 버전만 조회하여 transport 및 U-Boot ext4 호환성 검토. 물리 접근 불가 기간에는 보드 전원/기존 FTDI/COM12 유지(안전한 전원 및 냉각 조건), 실제 MMC 적재/재부팅/flash/saveenv 금지. 사용자에게 p24 데이터 삭제 및 설치 권한/복구 가능성 확인 요청. 승인 전 설치 파티션 미확정.

## 4. 물리 접근 가능 이후 실행 순서 (예정, 실제 명령은 확인 후 제공)

1. 이전 recovery 이미지/로그/partial 및 GPT backup 위치, 실제 설치 대상의 백업 또는 데이터 삭제 허용, 담당자 승인, 복구 수단 확보. 기존 backup 실패를 성공으로 간주하지 않는다. 안전 조건이 충족되지 않으면 저장장치 쓰기를 진행하지 않는다.
2. U-Boot 콘솔로 진입하여 장치와 partition을 읽기 전용 조회, 실제 fastboot와 filesystem 기능, 전송 한도 및 LDFW/환경 상태 확인. 파티션 번호/이름/범위를 기존 기록과 대조한다. 정해진 설치 방식으로만 image를 설치하며 다른 파티션 및 GPT/boot0은 변경하지 않는다. 설치 후 readback 검증 조건을 먼저 정한다.
3. U-Boot ext4ls/ext4load로 /boot의 Kernel/DTB/Initramfs를 읽고 각 파일 크기 및 CRC32/SHA256을 검증. 기존 RAM 주소 0x80000000/0x8c000000/0x8c300000 및 actual LMB/relocation 확인. 원본 storage-disabled DTB는 유지하고 RAM상의 FDT /chosen/bootargs를 명시적 verify 모드와 확정 root 장치로 변경. 기존 bootargs 유지 및 U-Boot env override 방지. verify 모드라도 MMC probe/read에서 장애 발생 가능하며 물리 접근 상태에서만 시험. ext4 UUID 및 ro,noload mount PASS 후 다음 단계로.
4. 동일 파일의 수동 booti에서 explicit storage=boot 및 확정 root device로 systemd handover 시험. 일반 mount/systemd에서 쓰기가 발생할 수 있으므로 승인 후만. uname -r, /proc/mounts, systemctl is-system-running 및 failed units, 실제 UUID, ACM/부팅 로그 확인. HDMI/Wi-Fi/camera 자동화는 개별 검증 이전에 강제하지 않는다.
5. 성공한 부팅 명령을 자동화. U-Boot bootcmd나 Standard Boot 설정 방식은 실제 파티션 bootable flag 및 environment persistence에 맞춰 선택한다. LDFW missing, U-Boot env bad CRC 및 boot1 환경 저장 안전성은 별도 검증. 성공 전 saveenv 금지. 이후 물리 POWER cold boot와 rootfs 파일/설정 지속성 확인.
6. HDMI login 콘솔, 필요한 camera driver/power/MCLK/I2C Chip ID/CSI RAW 및 시스템 서비스 검증 후 자동 시작 구성. DVS는 이후 별도 센서 드라이버 및 DT 확장.

현재까지는 HOST BUILD/INTEGRATION PASS, 전체 설치/독립 부팅/HDMI/OV5647은 NOT TESTED. 전체 독립 재현도 미완료. 현 단계에서 보고서에는 host integration 결과만 실측으로 반영 가능하며 보고서 파일은 아직 수정하지 않는다.

## 5. 사용자 설치 대상 선택 및 Sparse Image 준비 (STEP 5-9-10-20~21)

사용자 userdata 덮어쓰기 허용 질문에 "어 상관없어"라고 응답하여 p24를 1차 설치 대상으로 선택했다. 사용자 의사와 교수님 별도 승인 증거/백업 완료 여부는 구분한다. 기존 Android userdata는 손실될 수 있고 복원 가능성을 보장하지 않는다. 기존 GPT 및 다른 파티션은 보존 목표이며 실제 설치 전에 장치/partition mapping 및 복구 경로를 확인한다.

WSL 실제 ext4 feature 목록: has_journal ext_attr resize_inode dir_index filetype extent 64bit flex_bg sparse_super large_file huge_file dir_nlink extra_isize metadata_csum. Fastboot 34.0.4-debian 설치, img2simg/simg2img PATH 미발견. upstream [v2026.01 ext4 header](https://github.com/u-boot/u-boot/blob/v2026.01/include/ext4fs.h)의 read compatibility 및 [MMC sparse handler](https://github.com/u-boot/u-boot/blob/v2026.01/drivers/fastboot/fb_mmc.c)/[image sparse implementation](https://github.com/u-boot/u-boot/blob/v2026.01/lib/image-sparse.c) 확인. metadata_csum은 읽기 가능성과 실제 checksum 검증 및 쓰기 지원을 구별해야 한다. 실제 수정 U-Boot read/flash 미검증, ext4 feature 임의 변경 금지.

호스트 설치 준비:
```bash
sudo apt-get update && sudo apt-get install -y android-sdk-libsparse-utils
bash /mnt/c/Users/Public/e850-prepare-flash-image.sh
```
[스크립트 원본](../tools/debian-rootfs/e850-prepare-flash-image.sh), 기존 통합 raw image 경로 고정, 별도 flash-prep-XXXXXX 생성. img2simg 일반 모드에서 4096 B block/전체 logical coverage 및 DONT_CARE 부재 확인. simg2img 복원 결과의 SHA256이 기존 3 GiB raw image의 기록된 SHA256과 일치해야 PASS. 이는 host 변환 검증이며 fastboot 분할 전송과 실제 eMMC 내용 readback은 별개. DONT_CARE skip은 U-Boot MMC backend에서 이전 데이터를 지우지 않으므로 initial input image의 skip을 허용하지 않는다. 실제 전송 시 host resparse 과정에서 생성되는 skip은 전체 chunk의 coverage/readback을 기준으로 별도 검증한다. 실제 사용자 변환/flash 미시험. 문법 및 모의 RAW/FILL/DONT_CARE fixture 검증 완료. 12월7일 전 물리 접근이 불가능하므로 host-only. 실제 설치는 안전한 buffer, partition lookup, 복구 가능성 및 물리 접근 확인 이후 별도 진행.

## 5. 실제 호스트 도구 확인 및 p24 참고 근거 (2026-12-05)

사용자 실제 WSL ext4-superblock.txt features: has_journal ext_attr resize_inode dir_index filetype extent 64bit flex_bg sparse_super large_file huge_file dir_nlink extra_isize metadata_csum. command -v img2simg simg2img 출력 없음(PATH상 미발견, 전체 시스템 미설치 단정 금지), fastboot version 34.0.4-debian, /usr/lib/android-sdk/platform-tools/fastboot. **STEP 5-9-10-20 호스트 조회 PASS**, sparse 도구 및 변환은 아직 미수행, U-Boot 실제 ext4 feature 호환성 및 flash/readback 미검증. 실제 reference commit ff875bb8fa31bfece6f6b1e937374761fea31170의 build-rootfs.sh 및 E85096-LINUX510-BOOT.md §5 재조회에서 userdata=mmcblk0p24, 3 GiB ext4 sparse image, Android 사용자 데이터 삭제 및 참고 보드에서 해당 영역을 backup 제외한 기록 확인. 기존 학생 보드 p24는 약 53.97 GiB, GPT 보존 ext4 /boot+rootfs 방식의 우선 설치 후보. 사용자의 '거기에 깔아야하는거 아니야?' 질문은 설치 위치 확인으로 해석하며 데이터 삭제/교수님 승인/복구 조건 충족으로 간주하지 않음. 참고 LK의 flash 명령 그대로 실행 금지.

다음 STEP 5-9-10-21: Ubuntu 24.04 공식 android-sdk-libsparse-utils 설치(https://packages.ubuntu.com/noble/amd64/android-sdk-libsparse-utils/filelist), img2simg/simg2img 경로 및 package 버전 확인, 기존 debian-integrated-fzq_8b47/rootfs-integrated.ext4를 별도 mktemp flash-prep 디렉터리에 Android sparse 포맷으로 변환, simg2img round-trip 사본 크기 및 SHA256 2825d9e4000e58d59e9a24736e2284587b90261aabf752ade20f19f84c4d53fb 비교, sparse 실제 byte/hash 기록. 성공 시 host transport artifact 확보일 뿐 장치 sparse 지원/flash 성공 및 actual readback 보장 아님. Raw host sparse file과 Android sparse 포맷 구분. 기존 rootfs/boot images/partial/GPT backup 보존. 12월7일까지 물리 접근 불가, host-only, MMC probe/flash/erase/GPT repair/saveenv/재부팅 금지. 설치 대상 데이터 폐기 허용/권한/복구 수단 확보 전 write 금지. 실제 U-Boot 전송 buffer 및 sparse 분할/partition 명칭/읽기 검증은 물리 접근 후 확인. 기존 보고서 수정 보류.

## 6. Sparse Image 실제 생성 및 분할/Readback 계획 (2026-12-05)

사용자 실제 WSL apt install android-sdk-libsparse-utils=1:34.0.4-1build3 성공. e850-prepare-flash-image.sh 출력 FLASH_PREP_DIR=flash-prep-gS79HJ, sparse v1.0/4096 B block/expanded 3221225472 B, RAW=141 FILL=160 DONT_CARE=0 CRC32=0, SPARSE LAYOUT PASS(full logical block coverage), roundtrip.ext4: OK, sparse bytes=1092444344, SHA256 b8eb781d161f5fd66f31b68d57395f2b697555d5bfcf12b26dbf147caec3f025, fastboot 34.0.4-debian, FLASH_PREP_READY 및 SPARSE IMAGE PREPARATION: PASS (HOST ONLY; NOT FLASHED). **STEP 5-9-10-21 HOST PASS**. CRC32=0은 CRC32 chunk 개수이며 checksum 불일치가 아님. Expanded raw checksum 일치는 roundtrip guard 근거. 실제 eMMC write/readback 미수행.

실제 로컬 U-Boot .config excerpt: ENV_SIZE=0x10000/OFFSET=0, ENV_IS_IN_MMC=y/ENV_MMC_DEVICE_INDEX=0/ENV_MMC_EMMC_HW_PARTITION=2, CMD_FASTBOOT/CMD_EXT4/FASTBOOT/FASTBOOT_FLASH_MMC/FS_EXT4=y, FASTBOOT_FLASH_MMC_DEV=0, BUF_ADDR=0x8a000000/BUF_SIZE=0x30000000(768 MiB). 파일 1092444344 B(약 1041.84 MiB)는 기본 buffer보다 크므로 단일 download 불가. 공식 https://docs.u-boot.org/en/v2026.01/android/fastboot.html 및 AOSP fastboot get_sparse_limit/resparse 코드 참고. 기존 실제 RAM download/CRC 검증 성공한 0x88000000/0x1400000(20 MiB) buffer 및 host -S 16M 제한을 분할 후보로 선택(아직 실행 금지, 실제 bdinfo/LMB/getvar/partition mapping/alias/MMC backend/flash behavior 검증 후 확정). 원본 full coverage sparse와 host resparse의 DONT_CARE skip 구분. 이전 help hash unknown, crc32 지원 확인을 활용. 실제 사용자 로컬 U-Boot 버전의 split flash/readback 및 sparse skip은 미검증. default buffer를 확대해 해결하지 않는다.

다음 STEP 5-9-10-22: [e850-prepare-readback.py](../tools/debian-rootfs/e850-prepare-readback.py) 신규 SHA256 a091c5251c6885c70fdda0bc26f22a3c5cd987a6114fd2921a866f6b1fb91b4d, commit 547bb3c1eb2ee0ca9590259e04716cf35b25b996, Git blob ace254725705b2aa3ec8fef4c9f009b6b48e5f43. Python 문법 검사/3-chunk CRC fixture/잘못된 SHA256 거부 PASS, 실제 사용자 WSL 실행 전. 기존 3 GiB ext4 한 번 읽어 전체 SHA256 및 16 MiB 192개 relative LBA/CRC32 기준과 /boot 3개 file CRC32 산출. sparse recorded manifest/size guard(이번 스크립트에서 sparse payload 재해시하지 않음). 새 readback-reference 디렉터리에 TSV/JSON/scope 저장, 기존 이미지/보드 미변경. 기준값은 향후 실제 U-Boot readback 자동화 및 ext4load 비교용; 실제 partition start/sector size 재검증 전 absolute LBA 명령 사용 금지. 이후 새 빌드 없이 12월7일 물리 접근 가능한 상태에서 U-Boot 안전 preflight, 승인된 p24 설치/검증, explicit storage verify/boot, 자동 부팅 순서. Android userdata 삭제 허용/실습 승인 및 복구 수단 미확정, 기존 backup panic/alternate GPT 유지, 현 단계 flash/reboot/MMC probe/saveenv 금지. HDMI/OV5647/systemd 실기기 미검증, 보고서 미수정.

## 7. Readback 기준 생성 완료 및 실제 설치 재개 조건 (2026-12-05)

사용자 실제 WSL python3 /mnt/c/Users/Public/e850-prepare-readback.py 출력: ROOTFS SHA256: PASS; readback chunks: 192. Image 46926148 B CRC32 fb52d892, e850-storage-disabled.dtb 161412 B CRC32 8c6182ea, initramfs-e850-storage.cpio.gz 2336451 B CRC32 bb264508. READBACK_REFERENCE_READY=linux510-out-base/flash-prep-gS79HJ/readback-reference-z_0ilo17, HOST ONLY; NOT FLASHED OR READ BACK, prompt 복귀. **STEP 5-9-10-22 HOST PASS**. 스크립트 guard에 근거하여 기존 raw rootfs SHA256 및 3개 /boot 파일 SHA256 확인, 16 MiB x 192개 CRC32 기준 TSV 및 boot-files.json 생성 성공. 개별 192개 CRC값 전문은 미제공이며 실제 eMMC readback은 미수행. sparse payload 자체는 이 단계에서 재해시하지 않고 기존 manifest/size 확인만 수행.

호스트 이미지 구축/통합/sparse 변환/검증 기준 준비 완료. 추가 반복 빌드/동일 검증 지시 없음. 현재 storage=off 및 HDMI/Wi-Fi/SSH disabled 상태 유지. 다음 STEP 5-9-10-23은 2026-12-07 이후 실제 물리 접근 가능 시 U-Boot 콘솔 안전 preflight: 설치 권한/기존 Android userdata 데이터 처리/복구 조건 확인, 실제 mmc0 user area 및 userdata GPT mapping/geometry 확인, bdinfo/LMB 및 기존 검증 RAM buffer 확인, fastboot 전송 제한/partition backend 확인. 과거 기본 GPT/읽기 성공과 alternate GPT/장시간 backup panic 미해결을 구별. p24는 우선 후보, 설치 승인과 복구 조건 확인 전 쓰기 금지. 이후에만 승인된 분할 설치, 실제 readback(192개 수동 입력 반복 대신 지원 명령 및 UART 제어 조건을 확인하여 자동화), ext4load boot file CRC, ro,noload verify, systemd boot, U-Boot 자동 부팅 및 cold boot 순으로 진행. 현재 실제 flash/설치/부팅 미수행. 기존 UART/FTDI/COM12와 원본/backup 보존, 물리 접근 불가 동안 재부팅/MMC probe/eMMC write/flash/erase/GPT repair/saveenv 금지. 독립 전원 부팅/HDMI/OV5647/DVS 및 repo-only 재현 미완료. 보고서 파일 수정하지 않음.

## 8. 실제 userdata Flash 성공 (2026-12-07)

사용자 실제 WSL 직접 실행 fastboot -s 00450ae50e9c23e0 -S 16M flash userdata rootfs-integrated.simg (로그 tee) 출력: Sending sparse 'userdata' 1/66~66/66 각각 OKAY, Writing 'userdata' 66회 모두 OKAY, Finished. Total time: 139.129s, FLASH_EXIT=0. **EXP-093 STEP 5-9-10-24-3 실제 eMMC userdata(p24) Flash 프로토콜 PASS**. 첫 확인 입력 중단과 구별. 16MiB 분할 및 20MiB 실제 buffer 적용 성공, 대상 3GiB 통합 Debian image. 마지막 sparse 7380 KB 및 write 27.995s, 그 원인은 확정하지 않음. Warning: skip copying userdata image avb footer (userdata partition size: 57950552064, userdata image size: 140728893682136). AOSP fastboot copy_avb_footer 참고 소스 https://android.googlesource.com/platform/system/core/+/8a20643f7ffe9e175db11455accb8a0f49fbdb21/fastboot/fastboot.cpp 에서 footer 이동을 건너뛰는 경고 분기 확인. 표시된 image size는 실제 1092444344 B sparse/3221225472 B expanded와 불일치, 정확한 Debian fastboot 버전 내부 원인은 미확정. 해당 경고가 발생했으나 66/66 write acknowledgement와 exit0 확인. Android AVB footer relocation은 직접 U-Boot booti 방식의 raw Debian ext4 설치 요구 아님. 실제 매체 byte 일치, ext4/boot, 기타 파티션 무변경의 독립 검증, 전체 UART 로그 및 로그 경로/hash는 아직 미제공. 재플래싱 근거 없음.

다음 STEP 5-9-10-25: 현재 Flash 완료 후 Minicom 마지막 UART 메시지 보존, Ctrl+C로 Fastboot만 종료 및 => 확인, 전원/USB/FTDI 유지. Minicom Ctrl+A Q(quit without reset), 확인 후 WSL에서 e850-verify-installed-rootfs.py --at-uboot-prompt 사용. 신규 script commit 04a2a9509ecd6b3520af8d781fe4a53beca1a3b1, Git blob a1baf2924ffc56e865eb54110a6eea1341584da1, SHA256 d74590dfb1721256965e65655a66058225cac575380b1c8c42f0f2259234e0fa. Python compile, mock 192-chunk success/CRC mismatch stop/LMB overlap stop 및 PTY echo/prompt fixture PASS. 실제 FTDI/U-Boot serial automation 미시험. stdlib만 사용, fuser/FTDI VID/PID/독점 ttyUSB0 검사, version/LMB/MMC user area/block size/p24 extent guard, 16MiB read into 0x88000000/CRC compare 192회, /boot ext4ls 및 파일명 확인, uart.raw/readback.tsv 저장. 오류 시 중단, 새 write/flash/erase/boot/reboot/saveenv 금지. 실제 3GiB readback은 이전 전체 eMMC read 안정성 이슈와 별도이며 CRC 일치 범위만 입증. readback PASS 이후 /boot 파일 실제 ext4load/CRC 및 storage verify -> systemd 최초 boot -> persistent auto boot 순으로 진행. 보고서 아직 유지.

## 9. 전체 설치 영역 Readback 성공 및 U-Boot 파티션 표기 (2026-12-07)

사용자 실제 WSL sudo env HOME="$HOME" python3 -I ... --at-uboot-prompt 출력 READBACK_LOG_DIR=flash-prep-gS79HJ/installed-readback-6c0mx6gr; U-Boot/RAM/MMC0/userdata guards PASS; READBACK 1/192~192/192 PASS; ROOTFS READBACK CRC32: 192/192 PASS (3 GiB). **STEP 5-9-10-25-2 전체 설치 영역 16 MiB × 192 CRC32 READBACK PASS**. 사용자 제공 최종 marker 및 progress를 근거로 비교 완료 판정(192개 세부 TSV/raw UART 전문 미제공, CRC32는 cryptographic byte identity 증명은 아님). 후속 ext4ls mmc 0:24 /boot에서 Invalid partition 36 / Couldn't find partition mmc 0:24 / STOP: Boot file missing: Image. 원인: 작성한 스크립트의 decimal/hex 혼동. upstream U-Boot v2026.01 disk/part.c 실제 코드 blk_get_device_part_str의 part=(int)hextoul(part_str,&ep), Invalid partition %d 확인. 0:24는 0x24=36, p24(10진)는 0x18, 올바른 U-Boot 장치 표기는 0:18. Linux root device는 /dev/mmcblk0p24 그대로. ext4 filesystem 또는 Image 누락으로 판정하지 않음. 기존 검증 스크립트의 ext4ls 인자만 0:18로 정정, commit 15166482d92bd55bb547765a22f2f0bee8386124; 수정 버전 실기기 시험 아직 미수행. 이미 완료한 192 CRC 비교 재실행/재플래싱 불필요.

다음 STEP 5-9-10-25-3: 기존 FTDI/전원/U-Boot prompt 유지, Readback Python 종료 후 기존 Minicom e85096 설정으로 115200 8N1 reconnect (별도 UART log -C, -o no-init). ext4ls mmc 0:18 /boot로 실제 파일명/크기 확인. 성공 시 각 파일을 RAM에 ext4load mmc 0:18, load 성공 조건에서 crc32 <addr> ${filesize} 확인: Image addr 0x80000000 size 46926148=0x2cc0944 CRC fb52d892; DTB addr 0x8c000000 size 161412=0x27684 CRC 8c6182ea; initramfs addr 0x8c300000 size 2336451=0x23a6c3 CRC bb264508. 최신 LMB 및 이전 RAM 부팅 검증 주소를 활용. 실패/불일치 시 다음 명령 중단. 기존 kernel raw Image이므로 unzip 불필요. 실제 ext4load/bootargs 수정/booti 아직 미수행. 이후 storage=verify 및 root=/dev/mmcblk0p24의 RAM FDT 설정 후 ro,noload 검증 및 별도 systemd boot. 현재 GPT/flash/saveenv/자동 부팅 설정/재부팅 금지. 보고서 미수정.

## 10. eMMC 부팅 파일 직접 읽기 성공 (2026-12-07)

사용자 실제 Minicom 2.9 ttyUSB0 재접속(10:48:32 표시), ext4ls mmc 0:18 /boot 성공, 3 file(s)/2 dir(s), Image 46926148 B, e850-storage-disabled.dtb 161412 B, initramfs-e850-storage.cpio.gz 2336451 B. ext4load mmc 0:18으로 Image 0x80000000 46926148 B/540 ms/82.9 MiB/s, CRC32 fb52d892 (0x80000000~0x82cc0943); DTB 0x8c000000 161412 B/3 ms/51.3 MiB/s CRC32 8c6182ea (0x8c000000~0x8c027683); initramfs 0x8c300000 2336451 B/28 ms/79.6 MiB/s CRC32 bb264508 (0x8c300000~0x8c53a6c2). 모두 기존 호스트 크기/CRC 기준 일치. 세 ext4load 시간 합계 571 ms(전체 부팅 시간 아님). **STEP 5-9-10-25-3 U-Boot ext4 filesystem 및 eMMC boot artifacts load/CRC PASS**. 0:18 수정 실제 검증 완료. 외부 PC 부팅 파일 전송 없이 현재 RAM 세 파일 준비 완료, 실제 Linux 부팅 미수행.

다음 STEP 5-9-10-26: 기존 eMMC/No-CQE DTB에서 Linux read-only root verify 수행. 원본 eMMC DTB는 storage off 유지, RAM FDT만 fdt addr 0x8c000000 / fdt resize 0x1000 후 기존 bootargs 보존하면서 e850.storage=off를 verify로 교체 및 root=/dev/mmcblk0p24 추가. 기존 성공 relocation fdt_high/initrd_high=0x90000000, 환경 bootargs와 RAM FDT /chosen/bootargs 일치. 명령 각 줄 확인 후 booti 0x80000000 0x8c300000:0x23a6c3 0x8c000000. raw Image이므로 unzip 불필요. 실제 stage1-storage 소스 확인: USB setup-only, MMC plan, UUID guard, ext4 ro,noload mount, Debian init/modules/fstab 확인, unmount 후 READ-ONLY ROOT VERIFY PASS; no switch_root 및 USB ACM fallback. verify 모드에서도 MMC probe/panic 위험은 남음, 물리 접근 및 UART 유지. 기존 GPT/원본 DTB 변경, saveenv, flash, 추가 eMMC 명시적 쓰기 금지. 실제 verify 성공 시 후속 별도 boot 모드에서 systemd handover 시험(일반 mount/systemd write 가능). 아직 systemd/영구 자동부팅/HDMI/OV5647 미시험. 보고서 유지.

## 11. 첫 storage verify 전 RAM FDT 확인 (2026-12-07)

사용자 실제 Minicom U-Boot 출력: 기존 ext4load/CRC 재제시(Image 46926148 B/0x80000000/fb52d892; DTB 161412 B/0x8c000000/8c6182ea; initramfs 2336451 B/0x8c300000/bb264508), STEP 5-9-10-25-3 PASS 유지. fdt addr 0x8c000000 정상, header magic 0xd00dfeed/totalsize 0x27684(161412 B)/off_dt_struct 0x38/off_dt_strings 0x22b80/off_mem_rsvmap 0x28/version 17/last_comp_version 16/boot_cpuid_phys 0x0/size_dt_strings 0x4b04/size_dt_struct 0x22b48/number mem_rsv 0x0. fdt print /dwmmc0@12100000 출력에서 compatible samsung,exynos-dw-mshc, status okay, support-cmdq 속성 미관찰, cqhci_mem reg resource, HS200/HS400, mmc-inline-crypt, fmp-id/smu-id 및 slot@0 bus-width=8 유지. Linux runtime CQE/실제 MMC probe는 아직 미검증. printenv bootargs fdt_high initrd_high 모두 not defined(이전 RAM 부팅 초기 상태와 일치). fdt print /chosen bootargs 출력은 'maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 cl'에서 잘림; 다른 긴 DT property 줄도 일부 잘려 있으므로 전체 인자/출력 절단 원인은 미확정. **STEP 5-9-10-26-1 FDT header/No-CQE 구조/초기 환경 PASS, bootargs 전문 확인 PENDING**. 아직 RAM FDT resize/bootargs 변경/booti 미실행.

다음 STEP 5-9-10-26-1 잔여 확인: upstream [U-Boot v2026.01 cmd/fdt.c](https://github.com/u-boot/u-boot/blob/v2026.01/cmd/fdt.c)의 fdt get addr/size (map_to_sysmem 및 env_set_hex) 지원을 확인. 현재 Minicom에서 fdt get addr e850_args_addr /chosen bootargs, fdt get size e850_args_size /chosen bootargs, printenv e850_args_addr e850_args_size를 한 줄씩 실행. 주소 및 크기가 현재 DTB [0x8c000000,0x8c027684) 내부이고 합산 범위가 유효할 때 md.b ${e850_args_addr} ${e850_args_size}로 전체 문자열/NUL을 짧은 행으로 확인. 이전 실제 VBUS No-CQE args 및 storage builder의 변환(e850.stage1=storage, e850.storage=off 추가)을 기준으로 예상 283 B(0x11b, NUL 포함; 실제값 미확인), root= 미지정. 불일치/오류 시 중단; 원인 확인 전 bootargs 임의 덮어쓰기 금지. 이후 별도 RAM FDT resize/verify args/relocation 검증 및 booti. 추가 ext4load/CRC/readback/flash/rebuild 반복 불필요. 기존 FTDI/전원/복구 산출물/GPT backup 유지, MMC probe/panic 위험으로 물리 접근 조건에서만 부팅. saveenv/GPT 수정/추가 eMMC 쓰기/임의 재부팅 금지. 보고서 유지.

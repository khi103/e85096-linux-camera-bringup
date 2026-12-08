# E850-96 시스템 구성 및 독립 재현 가이드 (역사적 상세 기록)

이 문서는 학생의 실제 E850-96 보드 실험, 교수님 참고 시스템, 현재 미검증 작업을 구별한다. 최종 목적은 물리 POWER 버튼으로 Linux가 독립 부팅하고 필요한 드라이버/서비스가 자동 초기화되어 OV5647과 DVS 등 장치를 사용할 수 있는 시스템이다. 현재 RAM-only BusyBox/ACM 복구 및 Debian ARM64 host rootfs 이미지 구축 성공. 보드 설치/영구 부팅/HDMI/센서 기능은 미검증이다.

## 1. 시스템 구조와 목표

- U-Boot: DRAM, boot device, Image/DTB/initramfs 로딩과 Linux 진입. 현재 학생 보드 U-Boot 2026.01-dirty; 기존 Android LK가 아닌 경로.
- Linux vendor 5.10.157: CPU, 메모리, IRQ, bus/driver 기반. 최종 커널 릴리스 5.10.157-g3b6b9ca51034-dirty.
- Device Tree: 보드/SoC 주소, pinctrl, clock, regulator, I2C, camera 연결 기술. 노드가 존재하는 것과 물리 장치 응답은 별개.
- 초기 initramfs: RAM에서 PID1 실행, 최소 파일시스템 mount, 의존 순서에 따라 BASE/USB/VBUS 적재, ACM 확보. 현재 정상 복구 이미지에는 MMC plan도 있으나 자동 적재하지 않는다.
- Debian 12 ARM64 rootfs: kernel과 별도인 사용자 공간. systemd/udev/kmod, 셸, 관리 도구, Python, I2C/V4L2, 응용 프로그램/서비스/모듈 저장 경로 포함. 최종적으로 저장장치 rootfs로 전환해야 한다.
- HDMI: DECON/DPU → DSIM → LT8912B → HDMI; fbcon/tty1 로그인 및 bridge 초기화 서비스. OV5647: HSI2C7/0x36 및 Pablo sensor/CSI/DMA. DVS는 공통 기반을 재사용하되 별도 센서 전원/DT/driver/data format 검증 필요.
- 최종 boot sequence: POWER → U-Boot → 검증된 kernel+DTB+initramfs → 저장장치 rootfs 접근 → switch_root /sbin/init → systemd/서비스 → 사용자 제어. 현재 switch_root/저장장치 부팅은 미구현 또는 미검증.

## 2. 출처와 로컬 입력

| 입력 | 출처/위치 | 확인 상태 |
| --- | --- | --- |
| 학생 U-Boot 작업 | https://github.com/khi103/e85096-uboot | 기존 보드에서 정상 U-Boot 진입 |
| Vendor kernel | https://gitlab.com/Linaro/96boards/e850-96/kernel.git, android-exynos-5.10-linaro, base commit 3b6b9ca5103485746684be1921bc01c0c04c8420 | EXP-029 |
| LLVM | AOSP clang-r450784e, Android build 8508608, Clang/LLD 14.0.7, Gitiles archive commit 5538393cf30cb39da6d53730a9b85f36958230da | EXP-036 전후 |
| 교수님 참고 | https://github.com/philipdekim-OnD01/e85096-dvs-bringup | LK 기반 Debian/Camera/HDMI 구현 참고 |
| Host | Windows 11, WSL2 Ubuntu 24.04, Docker ARM64 Ubuntu 22.04, QEMU/binfmt | 이전 실험 |
| Kernel tree | ~/soc-project/linux510-vendor | 기존 작업 트리 보존 |
| Build output | ~/soc-project/linux510-out-base | 기존 .config, Image, modules.order, Module.symvers 등 |
| Full module staging | linux510-out-base/stage1-initramfs/root/lib/modules/5.10.157-g3b6b9ca51034-dirty | 144개 .ko, 기존 142개 + e850-vbus/e850-cpuhp 2개 |
| Recovery initramfs source | linux510-out-base/stage1-initramfs/boot-root | 기존 최소 42개 .ko와 base/usb/vbus/mmc plan |
| Reference checkout | ~/soc-project/e85096-dvs-bringup/tools/linux510 | 이번 빌드의 실제 commit ff875bb8fa31bfece6f6b1e937374761fea31170; 개별 reference-tools.sha256은 수집 후 검토 |
| Official U-Boot boot design | https://docs.u-boot.org/en/latest/board/samsung/e850-96.html | ESP/LDFW/Standard Boot 참고, 파티션 삭제 명령 금지 |

개인 fork는 원본 확보의 필수 조건이 아니다. 새 환경에서는 교수님 원본 저장소에 접근 권한이 있으면 해당 저장소를 직접 clone하고, 실제 reference-commit.txt에 기록된 정확한 커밋을 checkout한다. 이번 실제 빌드 reference-commit.txt는 ff875bb8fa31bfece6f6b1e937374761fea31170이다. 원본 main 별도 조회값 e514a95b4df96ef0d8406793fbfa10442339886a와 다르므로 main을 무조건 사용하지 않는다. 기존 작업 디렉터리가 있으면 삭제/덮어쓰기하지 않는다.

예시 (새 환경, 대상 경로가 없는 경우에만):

```bash
mkdir -p ~/soc-project
git clone --no-checkout https://github.com/philipdekim-OnD01/e85096-dvs-bringup.git ~/soc-project/e85096-dvs-bringup
# 기록된 실제 커밋 SHA를 확인하여 명시적으로 checkout
git -C ~/soc-project/e85096-dvs-bringup checkout --detach <RECORDED_REFERENCE_COMMIT>
# 확보한 reference-tools.sha256의 상대 경로는 tools/linux510 기준이다.
cd ~/soc-project/e85096-dvs-bringup/tools/linux510
sha256sum -c /path/to/reference-tools.sha256
```

원본 접근 불가/commit 미존재/hash 불일치이면 임의 대체하지 않는다. 현재 reference checkout은 build 중이므로 변경하지 않는다. 허가/라이선스가 확인되지 않은 교수님 소스, 강의자료, 펌웨어, vendor 전체 소스/이미지, 개인 데이터는 이 저장소에 무단 복제하지 않는다. 원본 접근 없이 완전히 오프라인으로 재현 가능한 저장소는 아직 아니다.

## 3. 이전 구현이 필요한 이유와 재현 범위

- EXP-029~039: vendor 소스/빌드 환경/config 구성. 초기 병합은 SoC 모듈 부족으로 실패; gki_defconfig → s5e3830-base_defconfig → erd3830_t_defconfig → erd3830_t_mali.cfg 순서 병합, olddefconfig 및 DEVTMPFS 설정 검증. 실제 최종 .config 파일 보존 필요.
- EXP-044~049: OV5647 센서 ID 219, CIS/Kconfig/Makefile/board DT 통합 및 ISP bypass. I2C 7-bit 주소 0x36과 내부 sensor ID 219와 Chip ID 0x5647은 서로 다르다.
- HDMI: DPU include/패널/DECON/VT/fbcon/cfb 패치. 교수님 LT8912B 도구의 레지스터 초기화 절차와 연계. 실제 출력 미검증.
- Kernel build: Image/modules/dtbs, 원본 142개 .ko, 외부 2개 빌드 및 동일 vermagic 확인. 도구/빌드 변수/patch 전체와 untracked 신규 파일은 호스트에서 별도로 보존해야 한다. 단순 커널 commit만으로 현재 수정된 빌드를 재현할 수 없다.
- EXP-080~083: 144개 full staging, depmod, 의존성 조사, 42개 compact subset, 서명 확인 후 debug-strip 사본, 4개 group 계획 및 BusyBox applet 검사. 기존 최소 initramfs에서 BASE 34 + USB 2 + VBUS 1 = 37개 신규 모듈 적재 실측. MMC 및 camera 자동 적재 제외.
- EXP-093: No-CQE DT 실험, eMMC primary GPT/일부 read 성공과 alternate GPT 이상, FMP/SMU 경고 및 장시간 backup panic 기록. RAM-only 복구 성공. 현재 Linux /proc/partitions는 ram0~15이며 eMMC mount 없음.
- 2026-12-04 현재 OV5647 runtime DT 및 I2C client 7-0036 등록, of_node 연결 확인. driver 미바인딩, /sys/class/video4linux 비어 있음. 실제 ACK/Chip ID/CSI/영상 미검증. 카메라 static closure 20개 중 기존 적재 10, 추가 10개; 동적 probe/firmware 의존성은 별도.
- 과거 기록과 원시 실험/실패 경로는 [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md), [STATUS_20261113.md](STATUS_20261113.md) 참조. 기존 완료 단계는 신규 보드 검증과 구분한다.

## 4. 검증된 RAM-only 복구 이미지 (보드 물리 접근 가능한 때만 재현)

| 파일 (linux510-out-base 기준) | 크기 B | CRC32 | RAM 주소 |
| --- | ---: | --- | --- |
| stage0-initramfs/Image-stage0.gz | 19153915 | 53753da7 | 0x88000000 |
| dt-verify/boot-stage1-usb-vbus-nocqe.dtb | 161392 | f64e87f0 | 0x8c000000 |
| stage1-initramfs/initramfs-stage1.cpio.gz | 2327395 | d50ea3ad | 0x8c300000 |
| raw kernel (압축 해제 후) | 46926148 | ffaf7bbe | 0x80000000 |

주소/DRAM/LMB는 실제 보드에서 이전 검증 범위와 일치할 때만 사용. EXP-093 STEP 5-9-10-1~8-2에 UART/USBIPD/WSL의 실제 순서, 단일 Fastboot 대상 확인, 각 CRC/SHA256, bounded unzip 및 FDT/relocation 확인이 기록되어 있다. 명령을 한 번에 전송하거나 검증 없이 재부팅하지 않는다. 이것은 기존 recovery 절차의 기록이며 영구 부팅 절차가 아니다.

## 5. Debian rootfs 구축 스크립트 (이번 실제 실행)

원본 스크립트: [tools/debian-rootfs/e850-build-debian-rootfs.sh](../tools/debian-rootfs/e850-build-debian-rootfs.sh), SHA256 4c1c6b06e3f386b90f16a75f7c8c9cd7594a8aa71c0d26043599d27b0817b8f1, 6406 bytes, bash -n PASS (assistant 환경). GitHub blob 일치 검증 완료. 실제 WSL 실행은 12월 4일 다운로드/검증 진행 화면 이후 12월 5일 제출한 완료 화면에서 Base system installed successfully, e2fsck Pass 1~5, 15937/196608 files, 218326/786432 blocks, 3.0G rootfs.ext4, DEBIAN ARM64 ROOTFS BUILD: PASS (HOST IMAGE ONLY), rootfs.ext4: OK, ROOTFS_READY 및 shell prompt를 확인했다. 호스트 이미지 생성/검사 PASS. 2026-12-05 사용자 결과에서 OUT=debian12-rootfs-lh5OH0, kernel release 및 reference commit ff875bb8fa31bfece6f6b1e937374761fea31170, SHA256SUMS 90f459bfecec5552be4ac87d973b3cb684daa8ac97d60763eb078f893af6c768, manifest 파일 목록/BUILD_SCOPE를 확인했다. 개별 패키지/의존성 전문 및 reference tool hashes는 후속 수집 대상이다. 스크립트의 선행 guard 통과는 완료 marker에 근거하며 개별 산출물 직접 재검증은 별도이다.

스크립트는 교수님 build-rootfs.sh를 통째로 실행하지 않는다. Debian package list와 도구/서비스 구성 방식을 참고하여 학생용 host-only 스크립트를 작성하였다.

| 구성 | 이번 선택 및 근거 |
| --- | --- |
| debootstrap arm64 bookworm | Debian 12 최소 userspace 및 systemd, udev, kmod, i2c-tools, v4l-utils, Python/numpy, SSH/네트워크 도구 설치 |
| 144 module staging | 기존 학생 kernel과 일치하는 전체 원본 .ko 및 metadata 복사; 재빌드/strip 없음; depmod 재생성 |
| /etc/modprobe.d/e850-validation.conf | 초기 검증용으로 모든 staging 모듈의 alias 자동적재를 blacklist. 명시적 modprobe 가능; 향후 검증된 정책으로 변경 필요. 자동 적재가 완성된 최종 이미지가 아님 |
| /etc/e850/reference-autoload.deny | 교수님 원본 deny 정책 참고용 사본, active config 아님 |
| serial-getty@ttyGS0 | 현재 검증된 ACM 경로 사용 예정; UDC configured 확인 후 local root autologin. 신뢰된 물리 개발 연결에서만 사용. 운영 배포 전 인증 필요 |
| serial-getty@ttySAC0 | mask하여 디버그 UART 혼용 방지 |
| 사용자 e850 / SSH | 기본 비밀번호 없음, ssh disabled. 원격 보드 네트워크 접속은 아직 별도 설정 필요 |
| HDMI/Wi-Fi 서비스 | 원본 파일 설치, enable 하지 않음; 이 학생 보드 검증 이후 활성화. Wi-Fi firmware 미포함 |
| LK rebootarg/to-fastboot, p24 flash | 제외. 현재 U-Boot 경로/파티션 안전성 미확정 |
| 이미지 | 3 GiB raw ext4 regular file, LABEL=rootfs, 기존 출력 보존을 위한 mktemp 고유 디렉터리. 실제 저장장치 미변경 |
| 컨테이너 | ARM64 Ubuntu 22.04 Docker --privileged (debootstrap 목적). 기존 입력을 읽기 전용 bind mount, 새 output만 쓰기용. 스크립트에 보드 접근 명령 없음. privileged 자체가 장치 접근을 원천적으로 격리하는 보안 경계는 아니다 |

참고 파일 (원본 checkout의 tools/linux510에서 복사; 실제 hash manifest로 추적):
- build-rootfs.sh: 패키지/설계 참고만, 직접 실행하지 않음.
- autoload.deny: 자동적재 제외 정책 참고.
- fb-test.py: framebuffer test, fb-hold.py: framebuffer open/unblank 유지.
- lt8912b-hdmi.sh: DSI clock이 준비된 뒤 LT8912B bridge 설정. 실행 전 실제 I2C/전원 경로 검증.
- e850-hdmi.service: modprobe dpu → fb-hold.py → bridge 초기화. 이 이미지에서는 disabled.
- ov5647-cap.py: Pablo leader/VC0 V4L2 ioctl, DMABUF 및 캡처. raw10-view.py: RAW10 unpack/색 변환/표시.
- e850-wifi.sh, e850-wifi.service: Wi-Fi driver/네트워크 연결, firmware 및 네트워크 설정 필요. disabled.

기존 WSL 환경의 실행 (새로운 빌드가 필요할 때에만):

```bash
bash /mnt/c/Users/Public/e850-build-debian-rootfs.sh
```

실제 실행 중인 작업이 있으면 재실행하지 않는다. GitHub 소스에서도 bash로 직접 실행할 수 있다. 현재 스크립트는 고정 로컬 경로/144개/KVER 검사를 포함하며 완전한 신규 환경 자동 bootstrap은 아직 아니다.

산출물은 ~/soc-project/linux510-out-base/debian12-rootfs-XXXXXX/ 에 생성:
- kernel.release, reference-commit.txt, reference-tools.sha256
- build.log, module-names.txt, deps-fimc-is.txt, deps-is-cis-ov5647.txt, deps-dpu.txt
- packages.txt, BUILD_SCOPE.txt, rootfs.ext4, SHA256SUMS
- 마지막 marker: DEBIAN ARM64 ROOTFS BUILD: PASS (HOST IMAGE ONLY), ROOTFS_READY=<경로>

PASS는 파일시스템 작성/정적 검증 및 SHA256만 뜻한다. Docker/debootstrap/dpkg 설정/e2fsck 실패 시 로그 보존, 기존 recovery 이미지 변경 금지. 설치 가능한 rootfs라는 판정 및 보드 실측은 별도. Debian 저장소 패키지와 Docker tag는 시간이 지나면 바뀔 수 있으므로 빌드 package list/hash 및 향후 digest/snapshot 저장이 필요하며 지금은 bit-for-bit 재현을 보장하지 않는다.

## 6. 영구 부팅 설계용 실제 입력 수집

[tools/debian-rootfs/e850-collect-boot-inputs.py](../tools/debian-rootfs/e850-collect-boot-inputs.py)는 완료된 WSL rootfs 디렉터리를 명시 인자로 받는다. 이번 실험의 recorded hash/commit 및 기존 recovery fingerprint를 guard로 사용한다. 이전 결과를 덮어쓰거나 재빌드하지 않으며, 현재 보드에 접근하지 않는다.

실행: python3 e850-collect-boot-inputs.py "$OUT" (OUT는 위 성공 경로).

review ZIP: 실제 cpio archive의 /init, loader, USB helper와 4개 plan, archive listing, kernel config/source HEAD/모듈 hash 및 metadata, Debian manifest/패키지 목록/의존성, ext4 read-only 조회. local-source: vendor diff, untracked 목록 및 선별 원본, 기존 patch, build.log. 후자는 ZIP에서 제외하며 실제 권리/민감 정보 검토 후 재현 자료로 활용한다. 이 스크립트는 이번 특정 build 기준 수집기이며 신규 보드 전체 자동 설치기가 아니다. assistant 환경 문법/모의 fixture 검증 통과, 실제 WSL 결과 대기.

## 7. 남은 작업/실제 중단 조건

1. WSL build 완료 확인됨. 기존 결과 디렉터리의 SHA256SUMS, kernel.release, reference-commit.txt, reference-tools.sha256, module-names.txt, deps-*.txt, packages.txt, BUILD_SCOPE.txt, build.log를 원본 이미지 재빌드 없이 보존/검토. 12월 7일 월요일 전 물리 전원 조작 불가; host 작업 및 현재 세션의 읽기 전용 검사 우선. 사용자가 부재 중 무리한 장치 적재/전원 변경/재부팅/플래시 금지.
2. 기존 최종 config, 정확한 kernel patch/diff 및 untracked 파일 목록, DTS/DTB, init/loader/plan, build 명령, 모듈 이름/경로/depends/vermagic/hash를 호스트에서 확보. 권리 및 민감정보 확인 후 학생이 작성한 소스/문서와 배포 허용 패치 저장. 외부 소스는 pinned provenance 및 접근 방법 기록. 기존 로그만으로 신규 기기에서 완전 자동 재현된다고 주장하지 않는다.
3. U-Boot 호환 boot artifact/부팅 경로 및 early init의 저장장치 root 전환 설계. 기존 /init은 USB 진단 셸용이므로 switch_root 연결은 새 구현/검증 필요. 교수님 LK boot.img 설치 명령을 그대로 적용하지 않는다.
4. eMMC LDFW/ESP/alternate GPT/READ 및 이전 panic/백업 상태, 정확한 partition 선택, 복구 수단, 담당자 플래싱 승인 검토. 필요 시 대체 부팅 장치 가능성 검토. 읽기 성공만으로 안전한 쓰기 판정 금지.
5. 실제 boot/rootfs 통합, 안전한 설치, systemd running, 재부팅 후 설정/파일 지속 확인. 실제 HDMI, camera driver probe/Chip ID/RAW stream 및 필요한 서비스의 자동 초기화 검증. 이후 DVS로 확대.
6. 완료 기준: PC 없이 POWER 버튼 부팅, 저장장치 rootfs, 제어 가능한 Linux 콘솔, 필요한 검증된 driver/service 준비. HDMI 로그인과 GUI desktop을 구별. 실제 결과 전에는 완료 표기 금지.

관련 보고서는 현재 변경하지 않는다. 신규 rootfs/부팅/HDMI/OV5647 실측 근거 및 재현 문서가 확보되면 기존 한국어 보고서에 설계/실험을 구분하여 반영한다.

## 8. 실제 Stage1 소스 확보 및 저장장치 boot 후보 (2026-12-05)

실제 ZIP 37개 파일의 분석 완료. 원본 init/loader/USB helper와 네 plan은 [initramfs/recovery-stage1](../initramfs/recovery-stage1)에 Git blob 7/7 일치 검증하여 보존했다. [저장장치 boot 설계](STORAGE_BOOT_DESIGN_KO.md)와 [후보 생성기](../tools/debian-rootfs/e850-prepare-storage-boot.py)를 추가했다. 기존 kernel, initramfs, DTB, Debian image는 변경하지 않으며 별도 후보는 e850.storage=off로 생성한다. 실제 WSL 후보 생성, systemd 호환성 및 storage/영구 boot 검증은 미완료. 전체 config/patch는 호스트에 보존되어 있으나 repo-only 전체 재현 검증은 미완료.

## 9. Debian 호환 커널 및 통합 이미지 (2026-12-05)

신규 systemd 호환 커널 빌드 완료, config diff 및 kernel/module manifest 확인(실제 실험 STEP 5-9-10-17~18). 기존 rootfs는 수정하지 않고 [통합 스크립트](../tools/debian-rootfs/e850-integrate-debian-boot.py)로 새 144개 모듈 및 일치하는 42개 초기 모듈, /boot 파일을 새 ext4 사본에 통합하는 단계. 이전 parser script 재사용 및 SHA256 고정, 실제 source/config/module hashes는 EXPERIMENT_LOG 참조. [저장장치 부팅 설계](STORAGE_BOOT_DESIGN_KO.md)에 검증 조건/실행 명령/남은 설치 조건 기록. 통합 스크립트 문법 및 mock fixture PASS, 사용자 WSL 실행 대기. 설치/부팅/모듈 실제 probe는 미검증이며 전체 독립 재현도 아직 완료하지 않았다.

## 10. 통합 이미지 및 설치 전 검증 (2026-12-05)

사용자 실제 WSL 통합 완료 화면: debian-integrated-fzq_8b47, Image-copy module and boot file verification: PASS, 최종 e2fsck Pass 1~5/15940 files/230903 blocks, ROOTFS_UUID=91c58707-3ba3-4eff-9441-f4288b5426e1, DEBIAN BOOT INTEGRATION: PASS (HOST ONLY; NOT INSTALLED OR BOOT TESTED), prompt 복귀. Image 46926148 B SHA256 6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc, DTB 161412 B SHA256 1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16, initramfs 2336451 B SHA256 7671d90d4d2526be2cd0f1550ee349c39c9b43aa0977b9523227ff54df38fd5d, rootfs-integrated.ext4 3221225472 B SHA256 2825d9e4000e58d59e9a24736e2284587b90261aabf752ade20f19f84c4d53fb. **STEP 5-9-10-19 HOST INTEGRATION PASS**. 원본 이미지 및 신규 144개 full modules/42개 early module subset 정합성 등 선행 검사는 통합 스크립트 최종 marker에 근거. 실제 board 부팅 미검증.

다음 STEP 5-9-10-20: 통합 이미지 ext4 features 및 호스트 fastboot/sparse 도구 확인, [설치 및 Cold Boot 검증 계획](INSTALLATION_GATE_KO.md) 참조. p24 userdata 기존 데이터 삭제/설치 허용 및 복구 가능성 미확인, 기존 backup 중단. 설치 대상 확정 전 flash/쓰기 금지. 기존 3 GiB 통합 이미지 재빌드 불필요. U-Boot fastboot 설치 방식은 별도 검토, 기존 stage 성공이 flash 성공을 보장하지 않음. U-Boot ext4load/booti 수동 확인 → verify(ro,noload) → Debian systemd handover → 자동 bootcmd/Cold Boot 순서. LDFW/환경 저장/alternate GPT 및 eMMC 안정성 미해결. 12월7일까지 물리 접근 불가이므로 host-only, 기존 보드 상태/연결/복구 산출물 보존. HDMI/Wi-Fi/SSH 및 camera 미검증/자동 실행 보류. 보고서 host integration 결과 반영 후보, 아직 미수정.

## 11. 설치용 sparse 이미지 및 readback 기준 (2026-12-05)

사용자 실제 WSL apt install android-sdk-libsparse-utils=1:34.0.4-1build3 성공. e850-prepare-flash-image.sh 출력 FLASH_PREP_DIR=flash-prep-gS79HJ, sparse v1.0/4096 B block/expanded 3221225472 B, RAW=141 FILL=160 DONT_CARE=0 CRC32=0, SPARSE LAYOUT PASS(full logical block coverage), roundtrip.ext4: OK, sparse bytes=1092444344, SHA256 b8eb781d161f5fd66f31b68d57395f2b697555d5bfcf12b26dbf147caec3f025, fastboot 34.0.4-debian, FLASH_PREP_READY 및 SPARSE IMAGE PREPARATION: PASS (HOST ONLY; NOT FLASHED). **STEP 5-9-10-21 HOST PASS**. CRC32=0은 CRC32 chunk 개수이며 checksum 불일치가 아님. Expanded raw checksum 일치는 roundtrip guard 근거. 실제 eMMC write/readback 미수행.

실제 로컬 U-Boot .config excerpt: ENV_SIZE=0x10000/OFFSET=0, ENV_IS_IN_MMC=y/ENV_MMC_DEVICE_INDEX=0/ENV_MMC_EMMC_HW_PARTITION=2, CMD_FASTBOOT/CMD_EXT4/FASTBOOT/FASTBOOT_FLASH_MMC/FS_EXT4=y, FASTBOOT_FLASH_MMC_DEV=0, BUF_ADDR=0x8a000000/BUF_SIZE=0x30000000(768 MiB). 파일 1092444344 B(약 1041.84 MiB)는 기본 buffer보다 크므로 단일 download 불가. 공식 https://docs.u-boot.org/en/v2026.01/android/fastboot.html 및 AOSP fastboot get_sparse_limit/resparse 코드 참고. 기존 실제 RAM download/CRC 검증 성공한 0x88000000/0x1400000(20 MiB) buffer 및 host -S 16M 제한을 분할 후보로 선택(아직 실행 금지, 실제 bdinfo/LMB/getvar/partition mapping/alias/MMC backend/flash behavior 검증 후 확정). 원본 full coverage sparse와 host resparse의 DONT_CARE skip 구분. 이전 help hash unknown, crc32 지원 확인을 활용. 실제 사용자 로컬 U-Boot 버전의 split flash/readback 및 sparse skip은 미검증. default buffer를 확대해 해결하지 않는다.

다음 STEP 5-9-10-22: [e850-prepare-readback.py](../tools/debian-rootfs/e850-prepare-readback.py) 신규 SHA256 a091c5251c6885c70fdda0bc26f22a3c5cd987a6114fd2921a866f6b1fb91b4d, commit 547bb3c1eb2ee0ca9590259e04716cf35b25b996, Git blob ace254725705b2aa3ec8fef4c9f009b6b48e5f43. Python 문법 검사/3-chunk CRC fixture/잘못된 SHA256 거부 PASS, 실제 사용자 WSL 실행 전. 기존 3 GiB ext4 한 번 읽어 전체 SHA256 및 16 MiB 192개 relative LBA/CRC32 기준과 /boot 3개 file CRC32 산출. sparse recorded manifest/size guard(이번 스크립트에서 sparse payload 재해시하지 않음). 새 readback-reference 디렉터리에 TSV/JSON/scope 저장, 기존 이미지/보드 미변경. 기준값은 향후 실제 U-Boot readback 자동화 및 ext4load 비교용; 실제 partition start/sector size 재검증 전 absolute LBA 명령 사용 금지. 이후 새 빌드 없이 12월7일 물리 접근 가능한 상태에서 U-Boot 안전 preflight, 승인된 p24 설치/검증, explicit storage verify/boot, 자동 부팅 순서. Android userdata 삭제 허용/실습 승인 및 복구 수단 미확정, 기존 backup panic/alternate GPT 유지, 현 단계 flash/reboot/MMC probe/saveenv 금지. HDMI/OV5647/systemd 실기기 미검증, 보고서 미수정.

## 12. Readback 기준 생성 완료 (2026-12-05)

사용자 실제 WSL python3 /mnt/c/Users/Public/e850-prepare-readback.py 출력: ROOTFS SHA256: PASS; readback chunks: 192. Image 46926148 B CRC32 fb52d892, e850-storage-disabled.dtb 161412 B CRC32 8c6182ea, initramfs-e850-storage.cpio.gz 2336451 B CRC32 bb264508. READBACK_REFERENCE_READY=linux510-out-base/flash-prep-gS79HJ/readback-reference-z_0ilo17, HOST ONLY; NOT FLASHED OR READ BACK, prompt 복귀. **STEP 5-9-10-22 HOST PASS**. 스크립트 guard에 근거하여 기존 raw rootfs SHA256 및 3개 /boot 파일 SHA256 확인, 16 MiB x 192개 CRC32 기준 TSV 및 boot-files.json 생성 성공. 개별 192개 CRC값 전문은 미제공이며 실제 eMMC readback은 미수행. sparse payload 자체는 이 단계에서 재해시하지 않고 기존 manifest/size 확인만 수행.

호스트 이미지 구축/통합/sparse 변환/검증 기준 준비 완료. 추가 반복 빌드/동일 검증 지시 없음. 현재 storage=off 및 HDMI/Wi-Fi/SSH disabled 상태 유지. 다음 STEP 5-9-10-23은 2026-12-07 이후 실제 물리 접근 가능 시 U-Boot 콘솔 안전 preflight: 설치 권한/기존 Android userdata 데이터 처리/복구 조건 확인, 실제 mmc0 user area 및 userdata GPT mapping/geometry 확인, bdinfo/LMB 및 기존 검증 RAM buffer 확인, fastboot 전송 제한/partition backend 확인. 과거 기본 GPT/읽기 성공과 alternate GPT/장시간 backup panic 미해결을 구별. p24는 우선 후보, 설치 승인과 복구 조건 확인 전 쓰기 금지. 이후에만 승인된 분할 설치, 실제 readback(192개 수동 입력 반복 대신 지원 명령 및 UART 제어 조건을 확인하여 자동화), ext4load boot file CRC, ro,noload verify, systemd boot, U-Boot 자동 부팅 및 cold boot 순으로 진행. 현재 실제 flash/설치/부팅 미수행. 기존 UART/FTDI/COM12와 원본/backup 보존, 물리 접근 불가 동안 재부팅/MMC probe/eMMC write/flash/erase/GPT repair/saveenv 금지. 독립 전원 부팅/HDMI/OV5647/DVS 및 repo-only 재현 미완료. 보고서 파일 수정하지 않음.

## 자동 Read-only Rootfs 검증 완료 및 재현 범위 (2026-12-07, EXP-093 STEP 5-9-10-26-8-6)

사용자 첨부 e850-runtime-20261207-142159-84dd8d5c2387.log 실제 container Python 검증: 108327 B, splitlines 1604행, SHA256 418c871cf88f7b21c12ff4f4f69d5740a333f591dfe44132fcc203687598f984, HOST_SECTION_RC 12개 모두 0, 고유 END marker 0~11 각각 rc=0. 실제 /proc/cmdline e850.stage1=storage/e850.storage=verify/root=/dev/mmcblk0p24 각 1회, release 5.10.157-debian-g3b6b9ca51034-dirty. /proc/modules 42개, /bin/stage1-usb 2404 B 및 REQUESTED_MODE 보존 코드, /bin/stage1-storage 4717 B 및 magic/uuid pipeline tr -d ' \n' 두 곳 실제 runtime 내용 확인. BASE END 34/0 at 5.547519s, USB END 2/24 at 5.971997s, VBUS END 1/24 at 6.292305s, ACM setup complete; no host wait 6.308689s, BEGIN mmc 6.338115s, END mmc 5/9 at 6.971425s, HS400 Enhanced strobe 7.003246s (199875000 Hz), DP6DAB 58.2 GiB, primary GPT 7.046013s, p24 열거 7.051586s, p24 56592336 KiB. **8.011231s Root identity matched: /dev/mmcblk0p24; 8.018404s EXT4-fs (mmcblk0p24): mounted filesystem without journal. Opts: noload; 8.038768s READ-ONLY ROOT VERIFY PASS; no switch_root**. 실제 helper 분기상 UUID/magic/4KiB/size guard, ro,noload mount, check_root(실행 권한, init symlink, module release 디렉터리, fstab 파일, dev/proc/sys 실제 디렉터리), 정상 umount 이후에만 최종 marker 도달. /proc/mounts rootfs/proc/sysfs/devtmpfs/configfs만(매체 mount 없음). PID1 stage1-storage sleeping/interactive ACM shell uid0 확인 및 12개 명령 응답 정상. 8.038768s는 Linux kernel timestamp이며 전원 인가부터 시간 아님. 이번 inflight 미조회; 명시적 매체 쓰기나 systemd 전환은 수행하지 않음. 이전 UART 무출력은 누락 구간과 정상 verify 이후 recovery shell 대기 때문으로 설명 가능. FMP_SECURITY/SMU_INIT/RESUME ret -1/access control failure 양 host, alternate GPT invalid 기존 문제 재현. dmesg 범위에서 kernel panic/Oops/Call trace/block I/O error/CQE timeout 미관찰. 실제 long read/write 안정성 및 전체 eMMC 복구 가능성 미검증. **EXP-093 STEP 5-9-10-26-8-6 자동 read-only Rootfs 검증 최종 PASS; STEP 26 종료.** 기존 설치 boot file은 최초 archive 그대로이며 USB/identity 수정본은 RAM-only. 원본 로그 개인/호스트 정보 포함, GitHub 전문 미업로드. 보고서 파일 변경 없음.

재현에 사용한 최종 후보: storage-identityfix-ysudvdoi/initramfs-e850-storage-identityfix.cpio.gz, 2336458 B, CRC32 8273166c, SHA256 60a7f618f458d86d508a0413ec18a1742220cfa01438d367f9240d2ba42bffcf. 기존 USB-fixed 원본과 [identity repair](../tools/debian-rootfs/e850-fix-root-identity.py) 사용. eMMC p24의 Image/DTB ext4load 및 CRC32 fb52d892/8c6182ea, 새 archive 0x8c300000 RAM fastboot stage, 세 파일 CRC 확인, RAM FDT verify bootargs 설정, booti 0x80000000 0x8c300000:0x23a6ca 0x8c000000. 상세 명령 및 검증 기록은 EXPERIMENT_LOG STEP 26-8 참조. 기존 eMMC /boot에 새 archive를 아직 설치하지 않았으므로 독립 POWER 부팅이 재현된 것은 아님.

다음 STEP 5-9-10-27: Debian systemd 및 영구 부팅 전 LDFW/TRNG/저장 환경과 복구 조건 검토. 자동 verify 재실행/동일 kernel/DTB/CRC 반복 금지. 공식 U-Boot v2026.01 E850-96 문서 https://docs.u-boot-project.org/en/v2026.01/board/samsung/e850-96.html 및 개발자 TRNG 패치 https://lists.denx.de/pipermail/u-boot/2024-July/558887.html: LDFW는 EL3 SMC 및 TRNG 지원에 필요, 공식 images 저장소에 후보 있음. LDFW 누락과 FMP/SMU 오류 인과관계, Linux hwrng driver 상태, 실제 학생 firmware 호환성 미확정. 기존 ACM $p에서 cat /proc/sys/kernel/random/entropy_avail; ls -l /dev/hwrng, cat /sys/block/mmcblk0/inflight; cat /sys/block/mmcblk0boot1/force_ro 조회(읽기 전용 sysfs/procfs, hwrng 장치 데이터 읽지 않음). WSL find "$HOME" -maxdepth 7 -type f -iname '*ldfw*' -print 2>/dev/null 및 find "$HOME" -maxdepth 6 -type f -path '*/u-boot/.config' -print 2>/dev/null, 기존 Public 폴더 LDFW 후보 검색. 실제 firmware/환경 config 위치와 결과를 한 번에 제출; 후보 없음도 결과. 이전 STEP 5-5-2 config ENV_IS_IN_MMC=y/ENV_MMC_DEVICE_INDEX=0/ENV_MMC_EMMC_HW_PARTITION=2 근거 유지, 저장 offset/size/boot1 백업/복구 조건 추가 확인 예정. Linux entropy 수치나 hwrng 장치 존재만으로 TRNG 기능 또는 cryptographic readiness 판정 금지. p24 설치 승인과 다른 영역 쓰기 승인은 별개. 현재 전원/FTDI/COM12 유지; 임의 firmware load/복사, GPT repair, saveenv, flash, rw mount, switch_root 실행 금지. 이후 검토 근거 및 별도 승인으로 systemd 실제 부팅 시도, 최종 수정 archive의 영구 설치 및 자동 bootcmd/독립 POWER boot 검증. 보고서 유지.


## 2026-12-07 최신 보완

STEP28 실제 Debian 부팅, STEP29-4 저장 환경 reset 자동 부팅 및 STEP29-5 GPT 복구 PASS. 위 각 절의 과거 미실행/금지 상태는 당시의 기록이며 현재 상태는 [HANDOFF](HANDOFF_KO.md)를 따른다. 신규 실습자용 [순차 가이드 및 재현성 누락 목록](START_HERE_KO.md)을 우선 사용한다. STEP29 원본 코드 및 명령은 [부팅 안정화 인덱스](../tools/boot-stabilization/README.md)에 저장했다. 최종 독립 재현 시험은 미완료.

## 2026-12-08 최신 상태

STEP29-9 physical POWER -> U-Boot -> eMMC r2 Debian 12 -> USB ACM 실측 PASS. 0 failed units, autofs active. 이전 역사적 미완료 표기는 당시 기록. [HANDOFF](HANDOFF_KO.md) 및 [실험 로그](EXPERIMENT_LOG.md)의 최신 STEP29-9/30 우선. 재플래시/저장 반복 금지. 잔여 경고, USB 분리 부팅, 전체 복구, HDMI/OV5647 및 제3자 재현 미완료.

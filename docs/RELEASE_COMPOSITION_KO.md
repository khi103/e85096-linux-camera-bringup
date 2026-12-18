# U-Boot 이후의 전체 구성과 근거

[처음 설치하기](START_HERE_KO.md) · [소스·실측 파일 대조표](../release/ov5647/README.md) · [검증 증거](REPORT_EVIDENCE_KO.md)

이 문서의 기준은 **실제 독립 부팅과 두 카메라 경로가 동작한 학생 보드** 및 **그 구성을 새로운 식별자로 조립한 PC 이미지**다. 기존 보드의 복구용 사본과 과거 실험 중간본은 신규 설치 입력에서 제외한다. 새 파일은 PC 조립과 파일시스템 대조를 통과했다. 새 장비에 설치해서 부팅·복구까지 시험한 상태는 아니다.

## 1. 기준 및 별도 빌드 소비자

| 구분 | 출처와 고정 지점 | 적용 방법과 이유 |
| --- | --- | --- |
| 기존 부트로더 | [U-Boot v2026.01](https://source.denx.de/u-boot/u-boot/-/tree/127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3), E850-96 defconfig | 설치된 U-Boot에서 시작한다. 학생 장비 식별 문자열은 필요 없다. Linux 환경변수는 키와 부트로더 코드에서 분리한다. |
| 벤더 기반 Linux | [Linaro E850-96 Linux 5.10.157](https://gitlab.com/Linaro/96boards/e850-96/kernel/-/tree/3b6b9ca5103485746684be1921bc01c0c04c8420), 트리 `b4309e5add56e0505fb2cd9d59eb4bf82095dacb` | Exynos 850의 전원·인터커넥트·열 관리, Pablo·Mali·SCSC 드라이버의 기준이다. |
| 개발 참고 및 원저자 | Philip Kim (philipdekim-OnD01), 참고 시점 `ff875bb8fa31bfece6f6b1e937374761fea31170` | OV5647 CIS·setA, 카메라와 HDMI DTSI, LT8912B 코드 중 7개 파일의 일치와 CPUHP·VBUS의 출처를 [커널 기여 내역](../release/ov5647/kernel/README.md)에 기록했다. 설치 도구가 교수님 저장소나 강의 자료를 받지 않는다. |
| 프로젝트 변경 | [기본 패치](../release/ov5647/kernel/e850-base.patch) → [통합 모듈 패치](../release/ov5647/kernel/e850-platform.patch) → [보드 DT 패치](../release/ov5647/kernel/e850-board.patch) | 기본 트리 `3d08d1c11223d7ef0029bdbf12084349721ec163`와 통합 트리 `1a3d5e983757d00303d82518f5b0b3ca4d568fe9`를 구분한다. 합성한 보드 DTS는 별도로 패치한다. 수정 사유와 모듈별 의존성은 아래에 있다. |
| 도구 | [AOSP Clang r450784e](https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+/5538393cf30cb39da6d53730a9b85f36958230da/clang-r450784e/) 14.0.7, DTC 1.7.0, WSL Ubuntu 24.04 | 커널은 ThinLTO와 CFI에 필요한 LLVM을 사용한다. 사용자 공간 ARM64 라이브러리는 GCC 13 교차 컴파일 후 [카메라 버전 표](../release/ov5647/camera.json)와 대조한다. |
| 조립 | [입력 획득과 빌드](../tools/e850-install.py), [이미지 생성](../tools/e850_image.py) | 저장소 최상위에서 [WSL 명령](START_HERE_KO.md#3-이미지-한-번에-만들기)의 `image`를 사용한다. `fetch`는 다운로드, `prepare`는 일부 설치 재료, `kernel`·`modules`·`debian`은 개별 빌드에 사용한다. |

프로젝트의 변경 내역은 [실험 기록](EXPERIMENT_LOG.md)에서 커밋, 입력·출력과 실패 원인을 대조할 수 있다. 원본의 저작권과 SPDX, [커널 COPYING](../release/ov5647/kernel/COPYING), 펌웨어별 [LICENSE·NOTICE 및 취득 주소](../release/ov5647/sources.json), Debian 패키지의 `/usr/share/doc`를 유지한다. 공개 다운로드와 재배포 허가는 구분한다. 배포가 제한된 바이너리는 사용자가 원 출처에서 적법하게 취득해야 한다. 직접 취득할 수 없는 입력은 임의 대체하거나 완료로 표시하지 않는다.

## 2. 커널과 Device Tree

최종 release는 `5.10.157-debian-r3-g3b6b9ca51034-dirty`다. [전체 Config](../release/ov5647/kernel/kernel.config), [기본 인덱스](../release/ov5647/kernel/modules.dep.base), [빌드 순서](../release/ov5647/kernel/modules.order), [심벌 버전](../release/ov5647/kernel/Module.symvers.gz)을 함께 사용한다.

| 설정 묶음 | 기능 |
| --- | --- |
| `ARM64=y`, `SMP=y`, `NR_CPUS=32`, `ARM_PSCI_FW=y` | Config의 상한과 실제 8코어를 구분한다. DT의 CPU 번호와 PSCI, U-Boot의 `maxcpus=8`이 함께 필요하다. |
| `BLK_DEV_INITRD=y`, `MMC=y`, `MMC_DW_EXYNOS=m`, `EXT4_FS=y` | 초기 RAM에서 장치와 전원·클록 의존성을 먼저 준비하고 eMMC를 사용할 수 있게 한다. |
| `MODULES=y`, `MODVERSIONS=y`, `MODULE_SIG=y`, `LTO_CLANG_THIN=y`, `CFI_CLANG=y` | 기본 커널 ABI를 유지한다. 새 빌드의 심벌, 의존성, build-id와 해시를 대조한다. 서명 개인 키는 공유하지 않는다. |
| `CPU_FREQ=y`, `THERMAL=y`, `EXYNOS_THERMAL_V2=m` | 두 CPU 정책과 3개 TMU 영역의 보호·측정을 유지한다. CPU DVFS와 카메라 CAM 요청은 별개다. |
| `USB_CONFIGFS_ACM=y`, `SCSC_WLAN=m`, `TUN=y` | 최초 관리 콘솔, 무선 연결과 사설망용 인터페이스다. |
| `VIDEO_EXYNOS_PABLO_ISP=m`, `PABLO_V8_20_0=y`, `CAMERA_CIS_OV5647_OBJ=m`, `MALI_MIDGARD=m` | Pablo 경로의 OV5647과 Mali를 사용한다. 범용 `CONFIG_VIDEO_OV5647`은 꺼져 있다. |

DTS 입력은 `s5e3830.dts`와 `board/erd/s5e3830-erd3830.dts`다. 전처리와 오버레이 합성 뒤 ITMON 경로, CPU PSCI, 전원, eMMC CQE, OV5647 타이밍과 카메라 DVFS를 적용한다. [DT 검증](../release/ov5647/kernel/README.md#device-tree)에서 기존 161,412 B와 신규 161,854 B의 예약·노드·속성 토큰 5,429개를 대조했다. DTB의 바이트 길이가 달라져 새 파일 크기를 U-Boot에 반영한다.

## 3. 모듈별 역할과 적재 순서

[전체 77개 모듈](../release/ov5647/modules.tsv)은 `phase`, `step`, `group`, 이름, 선정 이유, 선행 의존성 `depends`, 참조하는 모듈 `holders`, 실측 파일과 빌드 식별자를 기록한다. 순번은 해당 단계 안에서 읽는다. 단순 적재 수는 기능 검증을 대신할 수 없다.

| 단계 | 개수 | 호출 경로와 이유 |
| --- | ---: | --- |
| 초기 RAM | 48 | [계획](../release/ov5647/initramfs/etc/stage1)과 [코어 초기화](../release/ov5647/initramfs/e850-r3-core/core.sh)에서 기본 34, USB 2, VBUS 1, 코어 5, MMC 5, RTC 1을 준비한다. USB 드라이버의 준비 조건을 기다린다. PC 케이블 접속을 Debian 진입 조건으로 두지 않는다. |
| 플랫폼 | 22 | [서비스](../release/ov5647/platform/e850-platform-direct.service)와 [시작 계획](../release/ov5647/platform/startup-plan.json)이 TMU 관찰 모듈 1개와 플랫폼 모듈 21개를 올린다. 전원·DMA·DVFS 공급자를 소비자보다 먼저 준비한다. |
| 무선 | 6 | [Wi-Fi 기동](../release/ov5647/platform/e850-wlan-boot.py)이 검증한 모듈과 펌웨어를 사용해 PHY와 인터페이스를 준비한다. |
| 디버그 정보 | 1 | [debug-kinfo](../tools/platform/e850-debug-kinfo.service)가 커널 진단 메타데이터를 연결한다. |

기본 커널 모듈 142개와 외부 모듈 2개의 빌드 목록에서 실제 적용 대상을 선별한다. 실측본과 25개가 동일했고 43개는 디버그 섹션 제거 후 일치했다. 나머지 9개는 [개별 변경 이유와 적용 방식](../release/ov5647/kernel/README.md#현재-플랫폼-모듈)을 따른다. ITMON은 실제 버스 표를 사용하고 EMS·ACME·TMU는 공급자 준비와 정책 등록 순서를 바로잡았다. 카메라는 센서 타이밍·DMA 종료, 무선은 권한과 로그 관리 오류를 수정했다.

신규 루트에는 `/usr/lib/modules/<release>` 아래 74개를 배치하고 `depmod`로 인덱스를 생성한다. `/opt/e850-platform`에는 `snapshot.ko`, `fimc-is.ko`, `is-cis-ov5647.ko`를 별도로 둔다. `/etc/modprobe.d/e850-validation.conf`는 udev의 별칭 기반 자동 적재가 명시적 순서를 앞지르지 않게 한다. [초기 RAM의 75개 파일](../release/ov5647/initramfs-files.tsv)과 [적재 대상 순서](../release/ov5647/kernel/initramfs.order)를 함께 확인한다. 신규 파일의 실제 식별자는 결과물 `module-build.json`을 사용한다.

## 4. Debian 루트와 시스템 서비스

- [Debian 12 ARM64 375개](../release/ov5647/packages.tsv)에 버전·아키텍처를 전부 기록했다. [고정한 .deb 입력](../release/ov5647/debian.tsv)은 원격 보조 도구를 포함해 377개다. [BusyBox와 Tailscale](../release/ov5647/host-inputs.json), [펌웨어와 헤더](../release/ov5647/sources.json)를 합친 입력 401개를 길이와 SHA-256으로 검증한다. 커널·LLVM·컨테이너와 직접 취득하는 Arm 파일은 별도다.
- [격리 빌드](../release/ov5647/debian-build.sh)는 검증한 패키지를 로컬 입력으로 사용한다. `dpkg --audit`와 설치 목록 대조 뒤 기존 호스트 키, machine-id 및 임시 시드를 제거한다. 새 설치본마다 UUID와 첫 로그인 암호를 새로 만들고 root 잠금, 일반 사용자 `e850`, sudo와 video 그룹, 첫 로그인 암호 변경을 적용한다.
- 루트는 3 GiB ext4다. 생성한 UUID를 초기 RAM과 `/etc/fstab`의 `defaults,noatime 0 1`에 반영한다. `/lib`는 `usr/lib`로 연결한다. 빌드 시 `fakeroot`의 소유권과 ping의 `CAP_NET_RAW`를 이미지 안에서 다시 확인한다.
- [실측 시스템의 17개 서비스·소켓](../release/ov5647/services.tsv) 중 이전 `e850-hdmi.service`를 제외한 16개를 새 이미지에 둔다. 기존 RAW 단독 서비스 두 개는 기본 시작에서 제외한다. [직접 기동 서비스](../release/ov5647/platform/e850-platform-direct.service)는 학생 장비의 시험용 bind mount와 복구 사본 없이 동작하도록 준비했다. 새 이미지에서 활성화한 링크 14개는 기본 Debian 유닛도 포함한다.
- 기본 SSH 서비스와 소켓, `ttySAC0` getty는 차단하고 `ttyGS0`에서 ACM 연결 후 PAM으로 로그인한다. Wi-Fi 프로필, 사설망 등록, 접속 키와 HDMI 승인 값은 [최초 등록](../release/ov5647/REMOTE_KO.md)에서 해당 기기의 값으로 구성한다.

### DC 차단 대비 시각 저장

`fake-hwclock.service`가 저장 시각을 읽은 뒤 Wi-Fi를 시작해 RTC 초기화로 인증서 검증이 실패하던 문제를 줄인다. 최초 시각은 조립 시 UTC다. 긴 전원 차단 후에는 [시각 확인](../release/ov5647/REMOTE_KO.md#1-처음-로그인하고-시각-확인)이 필요할 수 있다.

## 5. 펌웨어와 GPU

| 입력 | 취득·검증 및 설치 |
| --- | --- |
| LDFW | [ERD850 prebuilts](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850-prebuilts/-/tree/8a0deab968d773f34ffdd605178e1ad47c2e0ba8)의 `ldfw.img`와 기존 사용본을 비교했다. `/EFI/firmware/ldfw.bin`에 둔다. |
| DDK, RTA, 5E9 자료 | [ERD850 펌웨어](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850/-/tree/b15a82a94da414496f2ff2d283e368f9d4c008bd/firmware/camera)의 원본과 [카메라 구성](../release/ov5647/camera.json)을 구분한다. `is_lib.bin`, `is_rta.bin`과 생성한 `setfile_ov5647.bin`은 `/opt/e850-isp/firmware`에 배치한다. |
| Mali-G52 | [Arm에서 직접 취득하는 방법](START_HERE_KO.md#mali-gpu-사용자-라이브러리)을 따른다. `/opt/e850-gpu-r38p0`와 전용 DRM 의존 경로에 필요한 파일만 둔다. 라이선스 문서도 설치한다. 기존 장비에서 OpenCL 벡터 256/256을 확인했다. 원격 바탕화면 가속 여부와 별개다. |

## 6. WLAN 원본·수정·적용 대응 (2026-12-15)

초기 Android vendor의 파일과 [Linaro SLSI Android 10](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/tree/35c08c7ca1ad4993784af6af073f7d65e2487428/mx140/firmware)의 10개를 대조했다. `nacho_s612` 아래 9개와 `slsi_reg_database.bin`을 `/vendor/etc/wifi`에 배치하고 `/usr/lib/etc/wifi`로 연결한다. 서명된 `regulatory.db`와 검증용 인증서는 유지한다. Bluetooth 설정 파일이 함께 있어도 Bluetooth 기능 시험에 포함하지 않는다.

[Wi-Fi 유닛](../release/ov5647/platform/e850-wifi.service)이 프로필과 드라이버 준비 후 `wpa_supplicant@wlan0`을 시작한다. [DHCP 설정](../release/ov5647/platform/20-wlan0.network)에 [링크 주체 지정](../tools/functional-acceptance/wlan-boot/30-e850-link-owner.conf)과 [기본 게이트웨이](../tools/desktop/40-remote-gateway.conf)를 추가한다. 사설망 서비스는 인증된 임대에서 얻은 DNS를 별도 마운트로 사용한다. [등록 절차](../release/ov5647/REMOTE_KO.md#2-wi-fi와-보드의-tailscale-등록)에서 개인 계정은 보드에 직접 입력한다.

## 7. 설치 이후 eMMC와 부팅 구성의 실제 기준선

[전체 파티션 맵](../release/ov5647/partitions.tsv)에 번호, 이름, 역할, 시작·끝 LBA, 섹터 수, 바이트 수와 보존 여부가 있다. 기준 GPT의 24개 슬롯 중 사용 중인 14개는 p1 efs, p5 dtbo, p12 super, p13 cache, p14 modem, p15 boot, p16 persist, p17 recovery, p18 misc, p19 mnv, p20 frp, p21 vbmeta, p22 metadata, p24 userdata다. 빈 슬롯은 새 쓰기 영역이 아니다.

Linux 설치 영역은 p24의 앞 3 GiB다. 기존 Android p15 boot와 p17 recovery, 나머지 GPT, eMMC 하드웨어 파티션 boot0·boot1에 Linux 이미지를 쓰지 않는다. U-Boot 환경 저장은 boot1 앞부분의 별도 작업이다. 첫 기기의 고유 주소·키·원본을 새 보드에 이식하지 않는다.

[기존 부팅 파일](../release/ov5647/boot-files.tsv)에서 `부팅`과 `보존`을 구별한다. [U-Boot 환경 12개](../release/ov5647/platform/uboot-reference.txt)와 [최종 커널 인자](../release/ov5647/platform/bootargs.txt)는 실측 기록이다. 새 출력의 `u-boot-verify.txt`와 `u-boot-boot.txt`를 사용한다.

1. U-Boot가 LDFW와 `/boot/Image-r3`, `/boot/e850-r3-tmu-trial/ov5647.dtb` 및 같은 폴더의 `trial-initramfs.cpio.gz`를 읽는다. `e850_kernel`, `e850_dtb`, `e850_initrd`가 크기를 확인한다. `e850_fdt`가 `/chosen/bootargs`를 설정한 뒤 `bootcmd`의 `booti`로 넘긴다.
2. `rdinit=/init` → [초기 프로그램](../release/ov5647/initramfs/init) → [저장소 확인](../release/ov5647/initramfs/bin/stage1-storage.in) 순서다. p24와 ext4 magic·UUID를 확인하고 `ro,noload`로 먼저 연다. `verify` 모드는 마운트 해제 후 J1에서 대기한다. `boot` 모드는 정상 조건에서 PID 1을 Debian으로 넘긴다.
3. systemd가 플랫폼을 준비한다. 원격 데스크톱과 무선 인증이 각자 시작되므로 AP가 늦어도 로컬 세션을 준비할 수 있다. PC에서 인증된 GUI에 접속하고 카메라 아이콘을 선택한다.

[보드별 확인과 실제 설치 명령](../release/ov5647/INSTALL_KO.md) · [기존 UART 공개본](evidence/ov5647-default-uart-20261217.log#L232)

## OV5647 사용자 앱

`/opt/e850-isp`는 root:root 0755이다. Xfce의 `e850-preview.py --isp`는 촬영 요청 전에 `ctypes.CDLL`로 NV12 표시 변환기 `e850-nv12.so`를 연다. 실기 배치와 동일한 root:root 0644로 설치해야 일반 계정이 읽을 수 있다. root로 실행하는 `e850-isp@e850`만 여는 `isp.so`와 `firmware/{is_lib,is_rta,setfile_ov5647}.bin`은 0600으로, 전용 폴더는 0700으로 유지한다. `tools/e850-install.py`가 조립 시 역할별 권한을 검사하고 `tools/e850_image.py`가 완성된 ext4 구조와 실제 접근 경로를 확인한다.

[카메라 서비스](../tools/desktop/e850-isp@.service)가 두 경로의 소켓과 센서 사용권을 관리한다. [아이콘 설치기](../tools/desktop/e850-isp-icon@.service)가 두 실행 항목을 만든다. Xfce 접속만으로 촬영이 시작되지는 않는다.

| 경로 | 처리 순서 | 기존 보드 실측 |
| --- | --- | --- |
| OV5647 Camera | 센서 → CSI·DMA → RAW10 수신 → [NumPy/LUT 변환](../tools/desktop/e850-camera.py) → 공유 버퍼 → [Xfce 표시](../tools/desktop/e850-preview.py) | 수신 62쌍, 표시 60회, 19.60 fps. CAM 650 → 670 → 650 MHz |
| OV5647 ISP | 센서 → CSI·3AA → [Pablo ISP·MCSC](../tools/desktop/e850_isp_stream.py) → NV12 → 표시용 변환 → 공유 버퍼와 Xfce 창 | VTS 1050에서 643쌍, 표시 418회, 19.83 fps. CAM 650 → 690 → 650 MHz |

[기존 수신·정지 문제와 해결 이력](archive/20261217-isp-vblank_KO.md)을 확인한다. 수신과 변환, 화면 갱신은 분리되어 매 프레임 저장이나 해시 검사를 수행하지 않는다. 표시 속도는 보드 앱에서 측정했다. Windows 모니터의 표시 속도와 센서의 원시 수신률은 별개다.

ISP에는 [5E9 가공](../tools/boot-stabilization/e850-mcsc.py)과 [OV5647용 보정](../tools/desktop/e850_ov5647_setfile.py)을 적용한다. [Raspberry Pi의 OV5647 자료](https://github.com/raspberrypi/libcamera/blob/670581c2f85fed5b4596bc19275748a7b8316579/src/ipa/rpi/vc4/data/ov5647.json)는 색 행렬과 감마의 참고값이다. 이 보드에 맞게 생성한 프로필이며 제조사 인증 전용 튜닝, 자동 화이트밸런스 품질과 장기 안정성은 확인하지 않았다.

## 원격 접속 구성

`wlan0` → EAP → DHCP → [사설 DNS](../tools/desktop/e850-remote-dns.service) → [Tailscale](../tools/desktop/e850-tailscaled.service) → [등록 PC의 SSH](../tools/desktop/e850-access.service) → 로컬 포트 전달 → 보드의 Xvnc → Openbox·Xfce 순서로 접속한다. 두 장치가 같은 AP를 사용할 필요는 없다. 사설망을 통한 SSH·SFTP와 VNC 터널만 허용한다.

### 네트워크 시각과 Xfce 파일 관리자

[원격 화면](../tools/desktop/e850-desktop.py)은 800×600, DISPLAY `:90`, 루프백 15990을 사용한다. [Xfce와 Thunar](../tools/desktop/e850-xfce.py)는 비루트 세션으로 기동한다. 전용 보드 종료 아이콘과 [정상 종료 처리](../tools/desktop/e850-power.py)를 사용한다. 시각 복원은 인증 이전에 수행한다. 원격 바탕화면은 HDMI 복제 화면과 구분한다.

## 결과물·운용 경계

`build.json`은 저장소 커밋, 조립 코드 SHA-256, 커널 트리, 패키지와 모듈 개수, 새 UUID, 대상 기록·부팅 여부를 담는다. `installed-files.json`은 추가 파일의 내용과 권한, `module-build.json`은 빌드별 식별자를 담는다. `SHA256SUMS`는 초기 암호를 제외한 10개 파일을 확인한다. 게시용 Git에는 생성 이미지, 비밀번호, 장치별 값과 개인 원본을 넣지 않는다.

실험 중단 기준은 전 동작 76°C 이상이다. 실제 TMU·DVFS 보호를 유지한다. 사용자 지정으로 보드 Ethernet, Bluetooth와 NPU를 제외했다. [DVS 작업](https://github.com/khi103/e85096-linux-dvs-bringup)은 별도 저장소에서 기존 OV5647 부팅 경로를 보존하고 진행한다.

[이전 구성 문서와 변경 이력](archive/20261217-prior-composition_KO.md) · [최신 재개 지점](HANDOFF_KO.md)

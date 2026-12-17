# E850-96 OV5647 실측 구성

**[전체 이미지 조립](../../docs/START_HERE_KO.md) → [U-Boot에서 설치](INSTALL_KO.md) → [첫 로그인과 PC 접속](REMOTE_KO.md)**

WSL Ubuntu에서 `image`로 설치용 ext4와 sparse를 생성한다. [기본 커널 빌드](kernel/README.md)와 아래 `prepare`는 구성 요소별 확인에 사용한다. 사용자 계정과 키가 포함된 개인용 복사본은 배포하지 않는다.

U-Boot가 설치된 새 보드용 재현 자료이다. 2026년 12월 17일 기본 부팅을 전환한 뒤 [UART로 정상 재부팅](../../docs/evidence/ov5647-default-uart-20261217.log#L232)과 [독립 전원 운용](../../docs/REPORT_EVIDENCE_KO.md)을 각각 확인했다. 여기 기록한 학생 보드 실측과 새 보드 설치 합격을 구분한다. **새 보드 설치와 복구 시험은 아직 완료되지 않았다.**

<a id="wsl-ubuntu에서-설치-파일-준비"></a>

## WSL Ubuntu에서 중간 재료만 준비하기

실습자 계정으로 Ubuntu 24.04의 Linux 홈에서 실행한다. 컴파일러는 `gcc-13-aarch64-linux-gnu 13.3.0-6ubuntu2~24.04.2cross1`, 링커는 `binutils-aarch64-linux-gnu 2.42-4ubuntu2.12`, 교차 개발 헤더는 `libc6-dev-arm64-cross 2.39-0ubuntu8cross1`, Python은 3.12.3에서 대조했다. 컴파일러 변경으로 출력이 다르면 해시 비교에서 멈춘다.

```bash
sudo apt-get update
sudo apt-get install git python3 ca-certificates dpkg gcc-aarch64-linux-gnu libc6-dev-arm64-cross
cd ~
git clone https://github.com/khi103/e85096-linux-camera-bringup.git
cd e85096-linux-camera-bringup
git rev-parse HEAD
python3 -I tools/e850-install.py prepare
```

기존 체크아웃이라면 저장소에서 마지막 두 명령만 실행한다. 설치 준비 프로그램은 일반 계정으로 실행한다. `~/e850-build`와 그 아래 `cache`는 본인만 접근할 수 있는 Linux 디렉터리여야 한다. 다운로드만 필요하면 `prepare` 대신 `fetch`를 사용한다. 캐시가 준비된 뒤에는 `python3 -I tools/e850-install.py prepare --offline`으로 네트워크 없이 조립할 수 있다.

정상 출력에 `INPUTS_OK 401 bytes 239800178`, `CAMERA_MATCH 15`, `HOST_PAYLOAD`, `TARGET_INSTALL_NOT_RUN`이 나온다. 출력한 경로의 tar는 보드에 쓰기 전 단계의 개인용 설치 재료다. 파일명을 바꾸어 eMMC에 쓰거나 부팅 이미지로 취급하지 않는다. 비밀번호·접속 키·기존 장비의 ID는 들어 있지 않다. 캐시가 변조되거나 손상된 경우 검사를 끄지 말고 기존 폴더를 남겨 두고 새 `--work` 경로에서 다시 받는다.

| 구성 | 조립 방법과 확인 기준 |
| --- | --- |
| Debian ARM64 | [설치 버전](packages.tsv)에 대응하는 [다운로드 목록](debian.tsv)으로 375개를 받는다. 원격 도구용 4개는 기존 목록과 2개가 겹쳐 고유 .deb는 총 377개다. |
| ISP와 RAW | [카메라 파일 대조표](camera.json)에 따라 DDK·RTA를 대조하고 5E9 초기값에서 OV5647용 프로필을 만든다. ARM64 공유 라이브러리 두 개를 빌드해 실측본과 바이트 단위로 비교한다. |
| 초기 부팅과 원격 접속 | [도구 원본](host-inputs.json)에서 정적 BusyBox와 Tailscale을 꺼낸다. Windows 실행기는 `windows/Open-E850.ps1`에 있다. 비밀값은 새 장비에서 설정한다. |
| 신규 배치 | 기존 보드에서 이전본으로 돌아가기 위해 쓰던 별도 경로와 bind mount를 대체할 [직접 시작 서비스](platform/e850-platform-direct.service), [HDMI 시작기](platform/hdmi.py), [무선 서비스](platform/e850-wifi.service)를 준비한다. 플랫폼은 `/opt/e850-platform`에서 직접 기동한다. HDMI는 별도 등록 후 해당 보드의 `/etc/e850/boot1-env.sha256`과 쓰기 보호를 확인한다. 기존 보드에는 적용하지 않았다. |

[조립 코드](../../tools/e850-install.py)는 URL, 파일 크기, SHA-256, 서비스와 바탕화면 진입점 및 tar 내부 파일 권한을 확인한다. `image`에서 커널·DTB·모듈과 루트 파일시스템을 통합한다. 실제 설치·복구는 별도다. Bootloader 환경을 임의로 복사하지 않는다.

## 무엇을 대조했는가

| 파일 | 읽는 법 |
| --- | --- |
| [partitions.tsv](partitions.tsv) | 실제 열거 14개와 보존한 GPT 24개 슬롯 중 사용 중인 14개가 번호·이름·시작·길이 모두 일치했다. 단위는 512 B다. 빈 번호나 간격을 새 쓰기 영역으로 간주하지 않는다. |
| [boot-files.tsv](boot-files.tsv) | U-Boot가 적재한 Image·DTB·initramfs와 같은 경로에 보존한 연구 파일을 구분한다. LDFW는 그 전에 읽는 별도 파일이다. |
| [modules.tsv](modules.tsv) | 77개 적재 모듈의 용도, 단계별 순번, 파일 경로, 파일 바이트 수와 SHA-256, 빌드 식별자 섹션의 SHA-256, 커널 적재 크기다. `depends`는 먼저 필요한 모듈이고 `holders`는 이를 참조하는 모듈이다. |
| [initramfs-files.tsv](initramfs-files.tsv) | 실제 초기 RAM의 일반 파일 75개에 대해 경로, 소유권, 권한과 해시를 수집했다. 빈 파일인 `modules.devname`도 포함한다. |
| [packages.tsv](packages.tsv) | 독립 부팅에서 설치된 Debian 패키지 375개의 정확한 버전과 아키텍처다. 수동 배치한 모듈, 펌웨어, 앱과 서비스 파일도 따로 필요하다. |
| [services.tsv](services.tsv) | `e850-*` 서비스와 소켓 17개의 역할과 해시다. 파일 존재, 활성화 설정, 현재 실행 상태를 따로 확인한다. `-`는 동일 원문을 연결하지 못한 항목이다. |
| [sources.json](sources.json) | 실제 사용한 파일과 일치하는 공개 원본의 고정 주소·길이·SHA-256이다. 저작권·배포 고지와 빌드 입력도 포함한다. |

## 실측 장비의 기존 기동 순서

아래는 당시 장비의 파일 길이와 시험용 bind mount를 포함한다. 새 이미지에는 [직접 기동 경로](../../docs/RELEASE_COMPOSITION_KO.md#4-debian-루트와-시스템-서비스)와 빌드마다 새로 생기는 U-Boot 설정을 사용한다.

[U-Boot 환경변수 12개](platform/uboot-reference.txt)는 현재 장비의 부팅 설정을 설명하기 위한 자료다. 전체 환경 덤프와 분리했다. 기존 U-Boot는 v2026.01 소스 `127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3`의 E850-96 defconfig에 개인 식별 문자열만 추가한 버전이다. 이 문자열은 Linux 기동에 필요하지 않다. 처음 설치한 U-Boot를 다시 빌드하거나 쓰지 않았다. 이후 별도로 저장한 환경은 eMMC boot1의 두 슬롯에 있다.

기존 콘솔의 `mmc dev`, `mmc part`, `bdinfo`와 `printenv bootcmd bootargs e850_kernel e850_dtb e850_initrd e850_fdt fdt_high initrd_high bootdelay`로 매체, 파티션, 메모리 범위와 설정을 확인한다. 기존 Linux의 p24는 U-Boot에서 16진수로 `0:18`이다. 기본 인자와 [실제 Linux 명령행](platform/bootargs.txt) 사이에는 커널 내장 인자가 추가된다. 설치 시에는 새로 생성한 파일 크기에 맞춰 각 `filesize` 비교값과 `booti`의 ramdisk 길이를 함께 갱신한다. 장비별 주소·환경 덤프를 그대로 복제하지 않는다.

1. U-Boot가 `/EFI/firmware/ldfw.bin`을 읽고, eMMC 사용자 영역의 ext4에서 `/boot/Image-r3`와 `/boot/e850-r3-tmu-trial/` 안의 `ov5647.dtb`, `trial-initramfs.cpio.gz`를 적재한다. 파일 크기는 차례로 46926148, 161412, 2764600 B다. 처음 보드의 파티션 번호와 RAM 배치는 [설치 안전 조건](INSTALL_KO.md)에 따라 확인한다.
2. [커널 인자](platform/bootargs.txt)의 `rdinit=/init`이 [초기 프로그램](initramfs/init)을 실행한다. [계획 파일](initramfs/etc/stage1)과 [코어 초기화](initramfs/e850-r3-core/core.sh)를 통해 기본 34개, USB 2개, VBUS 1개, 코어 5개, MMC 5개, RTC 1개를 사용한다. USB 준비는 드라이버의 기동 조건을 기다린다. PC 케이블은 상시 연결할 필요가 없다.
3. [저장소 인계](initramfs/bin/stage1-storage.in)는 실제 루트의 ext4 magic·UUID를 검사하고 `ro,noload`로 먼저 확인한다. ISP 모듈·계획·서비스와 HDMI 초기화의 해시를 검증한 뒤 서비스와 HDMI 스크립트를 bind mount하고 PID 1을 Debian으로 넘긴다. 재현 템플릿의 `@ROOT_UUID_HEX@`는 새 ext4의 UUID 16바이트를 하이픈 없는 소문자 32자리로 쓴다. `@ENV_SHA256@`는 새 보드의 검증한 환경 해시이고 `@ISP_HDMI_SHA256@`는 그 값을 반영한 [HDMI 코드](platform/hdmi.py.in)의 해시다. [의존성 템플릿](initramfs/e850-r3-core/modules/deps.txt.in)의 `@SPACE@`는 의존성이 없는 첫 행의 구분자 한 칸이다. 미치환 파일을 직접 설치하지 않는다.
4. [플랫폼 서비스](platform/e850-platform.service)는 [초기화 프로그램](platform/startup.py)으로 TMU 읽기 모듈과 [계획](platform/startup-plan.json)의 21개 모듈을 올린다. [무선 기동](platform/e850-wlan-boot.py)은 별도 6개 모듈을 시작한다. [networkd 설정](../../tools/functional-acceptance/wlan-boot/30-e850-link-owner.conf)은 PHY 준비 직후 인터페이스를 한 곳에서 올리게 한다. [debug-kinfo](../../tools/platform/e850-debug-kinfo.service)는 플랫폼과 Wi-Fi, HDMI 초기화 뒤 별도 모듈 1개를 올린다. 적재 순번은 각 단계 안에서 해석한다.
5. 일반 계정에 Xvnc·Openbox·Xfce가 기동하고, 무선 인증·DHCP·Tailscale과 SSH 터널을 통해 유선 PC가 접속한다. [카메라 서비스](../../tools/desktop/e850-isp@.service)는 아이콘을 누를 때까지 대기한다. 한 창을 닫고 센서가 풀리면 다른 경로를 사용할 수 있다. 실험 중단은 76°C 이상이며 TMU·DVFS는 유지한다.

## 원본과 변경 범위

- [Linaro E850-96 커널](https://gitlab.com/Linaro/96boards/e850-96/kernel/-/tree/3b6b9ca5103485746684be1921bc01c0c04c8420) Linux 5.10.157 기반이다. [최종 Config](kernel/kernel.config), [빌드 순서](kernel/modules.order), [기본 모듈 인덱스](kernel/modules.dep.base), [심볼 버전](kernel/Module.symvers.gz)을 보존했다. 압축 해제한 Module.symvers SHA-256은 `cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6`이다. 기본 인덱스에 추가한 교체 모듈은 실측 목록을 대조하고 최종 rootfs에서 depmod로 다시 산출해야 한다. 커널의 기존 저작권 및 GPL-2.0 조건은 [원본 COPYING](https://gitlab.com/Linaro/96boards/e850-96/kernel/-/blob/3b6b9ca5103485746684be1921bc01c0c04c8420/COPYING)을 따른다.
- 초기 eMMC의 Android vendor 파티션에서 확보한 무선 10개 파일과 [Linaro SLSI Android 10](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/tree/35c08c7ca1ad4993784af6af073f7d65e2487428/mx140/firmware)의 내용을 모두 바이트 단위로 대조했다. `nacho_s612/` 아래 9개와 상위 `slsi_reg_database.bin`을 사용한다. Android 13의 대응 트리는 이 중 3개만 같은 내용을 제공했다. Bluetooth 설정 파일 한 개는 기존 무선 펌웨어 묶음의 구성원이며 Bluetooth 동작 검증과 구분한다.
- LDFW는 실제 사용한 dltool의 `images/ldfw.img`와 [공식 prebuilts](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850-prebuilts/-/tree/8a0deab968d773f34ffdd605178e1ad47c2e0ba8)가 같았다. [카메라 원본](https://gitlab.com/Linaro/96boards/e850-96/device/samsung/erd850/-/tree/b15a82a94da414496f2ff2d283e368f9d4c008bd/firmware/camera)의 DDK·RTA와 5E9 원본을 구분한다. [Raspberry Pi OV5647](https://github.com/raspberrypi/libcamera/blob/670581c2f85fed5b4596bc19275748a7b8316579/src/ipa/rpi/vc4/data/ov5647.json)에서 색 행렬·감마를 참고하고 [MCSC](../../tools/boot-stabilization/e850-mcsc.py)와 [보정 코드](../../tools/desktop/e850_ov5647_setfile.py)로 해당 보드용 중립 프로필을 생성했다. 제조사 인증 색 보정이나 자동 화이트밸런스 품질은 미검증이다.
- 저장소의 LICENSE·NOTICE와 각 파일의 고지를 유지한다. 펌웨어는 원 출처에서 직접 취득하고 개인 정보와 기존 장비의 키는 재현 세트에 넣지 않는다. 교수님 참고 코드, 원본 커널, 학생 수정과 나머지 독립 재현 조건은 [배포 구성](../../docs/RELEASE_COMPOSITION_KO.md)을 참고한다.

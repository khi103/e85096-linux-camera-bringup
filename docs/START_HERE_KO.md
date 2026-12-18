# E850-96에 Debian과 OV5647 설치하기

시작 조건은 **U-Boot가 이미 설치된 E850-96**이다. 이 문서에서 Linux 설치 파일을 만들고, 새 보드에 쓸 때의 안전 조건과 첫 등록, 일상 사용 순서까지 확인한다.

| 단계 | 확인한 범위 |
| --- | --- |
| 기존 보드 | DC와 OV5647만 연결해 POWER 한 번으로 Debian과 무선망, 로그인된 유선 Windows PC의 원격 Xfce를 확인했다. 사용자가 RAW와 ISP 아이콘을 각각 열어 움직이는 영상을 확인했다. [실측 기록](REPORT_EVIDENCE_KO.md) |
| 새 설치 파일 | [이미지 조립 코드](../tools/e850-install.py)로 3 GiB ext4 및 전송용 Android sparse를 생성했다. PC에서 파일·권한·링크와 sparse 전체 복원을 확인했다. 이번에는 별도로 만든 동일 버전의 커널과 Debian을 재사용했다. 새 PC의 처음부터 끝까지 한 번에 수행한 시험은 남아 있다. |
| 신규 보드 | 이 새 이미지의 실물 설치·최초 부팅·계정 등록·복구 및 새 Windows 로그인 직후의 동작은 미시험이다. 이전 실측과 신규 설치 확인을 분리한다. |

기존 정상 동작 보드에 다시 설치할 이유가 없다. 이미 등록했다면 [평소 사용 방법](#독립-전원과-자동-접속)으로 이동한다.

## 1. 시작 전 준비 및 출처

- 호스트는 Windows x64와 WSL Ubuntu 24.04, Linux 홈의 작업 공간을 기준으로 한다. 커널과 컴파일러를 보존하고 임시 ext4를 동시에 다루므로 여유 공간 35 GiB 이상을 권장한다. USB 없이도 PC 조립까지 진행할 수 있다.
- 실물 설치에는 독립 DC 전원, FTDI UART, J1 USB 데이터 케이블, 맞는 OV5647과 냉각·복구 수단이 필요하다. 센서를 바꿀 때는 정상 종료 후 DC와 모든 USB 전원 경로를 분리하고 보드와 센서의 커넥터 방향을 확인한다. UART는 U-Boot 콘솔, J1은 Fastboot와 Linux ACM 접속에 사용한다.
- [소스와 배포 구성](RELEASE_COMPOSITION_KO.md)에 벤더 원본, 참고 구현, 프로젝트 변경과 사용 조건을 구분했다. 기기별 키·암호·UUID·학생 보드 환경 덤프를 받아 쓸 필요가 없다. 교수님 저장소나 실험 ZIP도 설치 입력에 포함하지 않는다.
- 일상 운용에 보드 Ethernet·Bluetooth·NPU는 사용하지 않는다. [DVS 별도 작업](https://github.com/khi103/e85096-linux-dvs-bringup)은 접근 권한이 있는 사용자만 볼 수 있다. 여기서는 OV5647을 장착한 구성을 다룬다.

## 2. WSL Ubuntu 준비

Windows에 WSL이 없다면 [Microsoft 설치 안내](https://learn.microsoft.com/en-us/windows/wsl/install)에 따라 관리자 Windows PowerShell에서 `wsl --install -d Ubuntu-24.04`를 사용한다. 초기 사용자와 암호는 본인 계정으로 설정한다. 기존 배포판은 `wsl --list --verbose`로 WSL 2인지 확인한다.

다음은 새 WSL Ubuntu 24.04에서 한 번 수행한다. 기존 작업 디렉터리가 있으면 보존하고 새 경로에서 시작한다. Docker를 이미 운영하는 환경에서는 해당 설치를 유지하고 같은 ARM64 컨테이너를 사용할 수 있는지 확인한다.

```bash
sudo apt-get update
sudo apt-get install git ca-certificates python3 build-essential bc bison flex libssl-dev libelf-dev libncurses-dev dwarves device-tree-compiler cpio kmod gcc-aarch64-linux-gnu gcc-arm-linux-gnueabi libc6-dev-arm64-cross binutils-aarch64-linux-gnu patch apt-utils docker.io qemu-user-static fakeroot e2fsprogs android-sdk-libsparse-utils openssl minicom fastboot psmisc
sudo systemctl start docker
cd ~
git clone https://github.com/khi103/e85096-linux-camera-bringup.git
cd e85096-linux-camera-bringup
git rev-parse HEAD
install -d -m 700 "$HOME/e850-build"
```

로그에 기록할 값은 마지막 커밋 ID다. 설치 도구는 본인 소유의 비공개 디렉터리만 사용한다. Linux 홈에 모든 빌드 결과를 두고, 관리자 셸에서 설치 도구 자체를 실행하지 않는다.

### ARM64 빌드 환경

WSL Ubuntu에서 다음 명령을 사용한다. `sudo`는 **WSL 계정**의 관리자 인증이다. 이미지 안에는 이 비밀번호가 들어가지 않는다.

```bash
base=ubuntu@sha256:b000e69a50ff940390233025e7a337fb8469b509e2334fa4d018ac30f3e18cdb
sudo docker pull --platform linux/arm64 "$base"
sudo docker run --rm --pull=never --network=none --platform linux/arm64 "$base" dpkg --print-architecture
```

마지막 출력은 `arm64`다. `exec format error`이면 WSL의 ARM64 binfmt 등록과 `qemu-user-static`을 확인한다. Docker 데몬이 꺼져 있으면 먼저 해당 배포판의 systemd와 Docker를 정상화한다. `--engine wsl`은 현재 Ubuntu 배포판의 `wsl.exe`를 통해 Docker만 실행한다. Docker가 일반 계정에서 이미 동작하면 `--engine docker`도 사용할 수 있다.

### Mali GPU 사용자 라이브러리

[Arm 공식 드라이버](https://developer.arm.com/Downloads/-/Mali%20GPUs%20User-Space%20Binary%20Drivers)에서 ODROID-N2+용 GNU/Linux Mali-G52 `BXODROIDN2PL-r38p0-01eac0.tar`의 이용 조건을 확인하고 권한이 있으면 그대로 내려받는다. Windows에서 받았다면 WSL Ubuntu에서 **본인이 받은 파일**을 `~/e850-build/`로 복사한다. 다음 명령은 파일을 실행하지 않는다.

```bash
mali="$HOME/e850-build/BXODROIDN2PL-r38p0-01eac0.tar"
sha256sum "$mali"
```

기대 SHA-256은 `c41b6aec84a583d660ad84cbaad6080ea7b1ca687c5eec03e7fab874a2705186`이다. 패키지의 부팅·설치 스크립트와 다른 보드의 커널은 사용하지 않는다. 이용할 수 없는 경우 `--mali`와 경로를 생략하면 OpenCL 사용자 라이브러리 제외가 출력된다. 이 경우 GPU까지 포함한 전체 구성의 재현은 미완료다.

## 3. 이미지 한 번에 만들기

WSL Ubuntu의 저장소 최상위에서 실행한다. 네트워크로 가져오는 원본과 패치, 빌드 결과는 [배포 구성](RELEASE_COMPOSITION_KO.md)과 [커널 빌드](../release/ov5647/kernel/README.md)에 연결했다.

```bash
python3 -I tools/e850-install.py image --engine wsl --jobs 3 --mali "$HOME/e850-build/BXODROIDN2PL-r38p0-01eac0.tar"
```

| 출력 | 의미 |
| --- | --- |
| `INPUTS_OK 401` | 개별 다운로드의 URL·길이·해시가 일치한다. Linux Git과 Clang, Arm 원본, debootstrap, 컨테이너는 별도 입력이다. |
| `KERNEL_BASE`, `PLATFORM_ABI_OK` | 새 작업에서는 기본 커널과 통합 모듈 빌드까지 진행한다. 기존 통합 빌드가 있으면 해당 산출물의 검사를 이어간다. |
| `DEBIAN_BUILD_LOG` | 처음에는 Debian 설치가 오래 걸릴 수 있다. 표시된 로그 경로를 다른 WSL 창에서 `tail -f`로 확인한다. |
| `DPKG_TREE_OK 375`, `DEBIAN_TREE_OK` | 설치 패키지·버전·아키텍처·상태와 루트 구조가 일치한다. |
| `GPU_PRIVATE_RUNTIME 5 LINKS 10 DRM_OK`, `MODULES_VERIFIED 77`, `INITRAMFS_OK 131` | 사설 라이브러리 경로, 모듈의 심벌·의존성 및 초기 RAM 구조를 확인했다. |
| `DESKTOP_ACCESS_OK 12 CAPTURE_PRIVATE 4` | Xfce 계정이 표시 파일을 읽을 수 있고 촬영용 라이브러리와 세 펌웨어의 관리자 전용 권한이 유지된다. |
| `EXT4_READBACK_OK`, `SPARSE_ROUNDTRIP_OK`, `HOST_IMAGE_OK` | PC에서 이미지 내부와 원상 복원을 확인했다. `TARGET_INSTALL_NOT_RUN`은 정상 출력이다. |

이 검사를 추가한 구현은 `d194a8a`이다. 이전 `179461f` 산출물은 Xfce에서 표시 라이브러리를 열 수 없다. 신규 설치에는 수정된 소스로 조립한 파일 세트를 사용한다. 이미 만든 ext4만 수정하면 sparse와 읽기 기준이 달라진다. [첫 로그인 확인](../release/ov5647/REMOTE_KO.md)에서는 일반 사용자로 라이브러리를 연다.

조립 완료 후 WSL Ubuntu에서 다음을 수행한다.

```bash
out="$HOME/e850-build/e850-ov5647"
(cd "$out" && sha256sum -c SHA256SUMS)
python3 -I tools/debian-rootfs/e850-verify-installed-rootfs.py --image-dir "$out"
```

모두 `OK`, `HOST_REFERENCE_OK 192`, `UART_NOT_OPENED`를 확인한다. 새 UUID, 초기 암호와 빌드 식별자에 따라 결과 파일의 해시는 달라진다. 해당 디렉터리의 체크섬을 사용한다.

- `e850-ov5647.ext4`는 비압축 3 GiB Linux 루트다. `e850-ov5647.simg`는 이 파일을 Fastboot에 보내기 위한 형식이다. 같은 내용을 두 번 쓰지 않는다.
- `u-boot-verify.txt`와 `u-boot-boot.txt`는 해당 이미지에 맞춘 콘솔 설정이다. 어느 파일도 스스로 부팅하거나 환경을 저장하지 않는다.
- `first-login.txt`는 이 설치본의 첫 로컬 로그인에 한 번 쓸 암호다. 계정은 `e850`이다. 로그·사진·Git에 넣지 않는다. `Connect-PC.ps1`과 `Open-E850.ps1`은 본인 PC 등록과 접속용이다.
- `build.json`, `installed-files.json`, `module-build.json`, `e2fsck.log`, `SHA256SUMS`로 출처·권한·해시와 결과를 추적한다. 전체 출력 폴더는 개인 보관용이다.
- `prepare`로 생성한 tar, Debian 중간 tar와 기존 학생 보드의 개인 복사본은 이 절차의 전송 파일로 쓰지 않는다.

### 중단 후 재개

- 다운로드가 중단되면 같은 작업 폴더의 검증된 캐시를 유지한다. 파일 열기·해시·컴파일러 불일치가 있으면 원본과 도구 버전을 확인한다. 검사를 끄거나 다르게 나온 값을 새 기준으로 덮어쓰지 않는다.
- 별도의 기본 빌드까지 끝났다면 [모듈 통합](../release/ov5647/kernel/README.md#현재-플랫폼-모듈) 절차를 확인한다. `--kernel-dir`는 `vendor-src`와 `build`가 모두 있는 **통합 빌드** 폴더를 받는다. `--offline`은 입력 캐시와 커널·컴파일러가 준비된 경우에만 사용한다.
- 터미널이 닫히면 기존 빌드 로그와 `docker ps`를 먼저 확인한다. 같은 빌드를 동시에 시작하지 않는다. `ROOTFS_DPKG_OK`, `ROOTFS_FACTORY_EMPTY`, `ROOTFS_TAR_OK`를 새 출력 방식의 완료 표지로 사용한다. 결과가 완전히 남아 있으면 같은 명령으로 저장 단계를 재개할 수 있다.
- `STOP` 또는 `INCOMPLETE_PRIVATE_BUILD`가 나오면 해당 디렉터리를 설치에 쓰지 않는다. 기존 완성본은 보존한다. [검증 규칙](SCRIPT_ENGINEERING_KO.md)에서 실제 증상과 수정 경위를 확인한다.

## 4. 최초 설치와 개인 설정

1. [U-Boot에서 신규 보드에 설치](../release/ov5647/INSTALL_KO.md)에서 GPT, 복구본과 전원 조건을 확인한다. 기존 userdata를 덮어쓰는 단계가 포함된다.
2. [첫 로그인과 Wi-Fi·PC 연결](../release/ov5647/REMOTE_KO.md) 순서로 새 보드의 시간, 네트워크 및 암호·키를 설정한다. 그 과정에서도 설정 파일을 쓰므로 장치를 강제로 끄지 않는다.
3. 같은 문서에서 두 카메라 경로와 정상 종료를 확인한다. 실기기에서 시험하려면 사용자 조작과 안전 조건을 먼저 충족한다. 이 프로젝트의 실험 중단 기준은 **76°C 이상**이다. TMU와 DVFS의 실제 보호 기능도 유지한다.

## 독립 전원과 자동 접속

보드는 DC와 OV5647만 연결하고 Windows는 유선 인터넷, 로그인된 Tailscale 및 등록된 대기 실행기를 유지한다. POWER 한 번으로 Debian → Wi-Fi → 사설망 → SSH → 원격 Xfce가 준비된다. Windows가 해당 보드에 접속한다. 사용자가 원하는 아이콘을 눌렀을 때만 카메라가 시작된다. [기존 독립 구동 결과](archive/20261217-independent-power_KO.md)와 [최종 ISP·RAW](archive/20261217-isp-vblank_KO.md)를 구분해 읽는다.

### DC 차단 뒤 첫 Wi-Fi 인증을 위한 시각 복원

기존 보드의 RTC는 DC를 완전히 분리하면 2022년으로 돌아갔다. `fake-hwclock`은 마지막 저장 시각을 하한으로 복원한다. 장기간 꺼 두거나 인증서가 변경된 경우에는 [첫 설정의 UTC 확인](../release/ov5647/REMOTE_KO.md#1-처음-로그인하고-시각-확인)을 따른다. CA와 인증 서버 도메인 검증을 유지한다.

### 원격 화면에서 파일 열기와 보드 종료

Xfce의 Home과 File System은 Thunar로 연다. 카메라 창의 X로 촬영을 닫고 작업을 저장한다. **Power Off**를 눌러 확인해야 보드가 정상 종료된다. 뷰어 X는 원격 창만 닫는다. 동작등만으로 저장 완료나 전원 차단을 판정하지 않는다. [종료와 재접속](../release/ov5647/REMOTE_KO.md#5-카메라와-종료)을 참고한다.

[변경 전 실습·실험 기록](archive/20261217-prior-guide_KO.md) · [전체 실험 이력](EXPERIMENT_LOG.md) · [최신 인수인계](HANDOFF_KO.md)

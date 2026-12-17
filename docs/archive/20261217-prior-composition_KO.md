> **과거 실험 기록 보관본** · [현재 실습 절차](../START_HERE_KO.md) · [현재 배포 구성](../RELEASE_COMPOSITION_KO.md)
>
> 이 문서의 명령과 제한은 당시 장비와 해당 시점의 상태에만 해당한다. 신규 보드 설치에 사용하지 않는다.
> [이전 원문](https://github.com/khi103/e85096-linux-camera-bringup/blob/179461fcb994b6c5b64cf42f059ef544d00458fb/docs/RELEASE_COMPOSITION_KO.md)의 SHA-256은 `ccebf0e9499432a0f208cccabd70caccd319baa869504516dd2042f589bd5553`이다. 보관 위치에 따라 상대 링크를 조정했다.

# E850-96 재현 빌드 구성 및 남은 합격 조건

[통합 변경 72개 파일과 TMU 진단 모듈](../../release/ov5647/kernel/README.md#현재-플랫폼-모듈), [기본 DT와 보드의 차이](../../release/ov5647/kernel/e850-board.patch)를 공개했다. 새 모듈의 ABI와 DT 속성은 WSL 확인 결과다. 이전 시험의 센서별 임시 폴더와 구분한다.

[기본 커널 재현](../../release/ov5647/kernel/README.md)을 WSL에서 진행했다. 원본 Linux와 실제 변경 26개 파일을 고정해 커널과 모듈 144개를 빌드했다. 심벌 15,329개와 부팅 커널 버전이 일치한다. 최종 교체 모듈, DTB와 초기 RAM 파일은 별도로 조립해야 한다. 개인용 백업은 공개 설치 입력으로 사용하지 않는다. Debian ARM64 패키지는 네트워크와 장치 접근을 분리한 호스트 컨테이너에서 375개 전부 설치했다. 설치 장비의 개별 비밀값은 제외한다. [실험 기록](../archive/20261217-private-image/README.md)에 비공개 원본과 재현 입력의 차이가 있다.

[설치 묶음 준비](../../release/ov5647/README.md#wsl-ubuntu에서-설치-파일-준비)는 원본 401개를 직접 취득한다. 377개 deb와 부팅·카메라·무선·원격 실행 파일 및 고지가 포함된다. 새 보드용 직접 배치 서비스와 실물의 단계별 교체용 서비스는 구분한다.

[실측 기준 목록](../../release/ov5647/README.md)이 현재 기준이다. eMMC 14개 유효 파티션, 모듈 77개, 패키지 375개, 서비스·소켓 17개와 커널 ABI·초기 RAM 구성의 대응 관계를 확인했다. 펌웨어 원본은 [고정 다운로드 목록](../../release/ov5647/sources.json)에 있다. 다음 이력의 예전 해시와 임시 경로는 당시의 기록이다.

[독립 전원 실측 구성](../archive/20261217-isp-vblank_KO.md)은 1517cafd… initramfs, EMS 15a52fb7…, fimc-is 32dcebb7…, OV5647 CIS 25a25ef3…, e850-isp.py e273b0b6…이다. ISP는 VTS 1050, RAW는 원래 VGA 모드다. `30-e850-link-owner.conf`로 wlan0를 올리는 작업을 기존 기동기로 일원화했다. 기본 부팅 적용과 DC 단독 두 아이콘 동작을 모두 확인했다. 아래 이전 후보 해시는 그 시점에만 해당한다.

[별도 ISP 시험 부팅](../archive/20261217-isp-eof_KO.md)은 Image-r3 및 DTB 30f86673…를 유지한다. b6609ba6… 기반 시험 initramfs f2083f3a…의 1회 바인드로 fimc-is 32dcebb7…와 CIS dc79716a…를 조합한다. 직접 작성한 [종료 동기화](../../tools/boot-stabilization/ov5647-isp-frame-end.patch)는 이 CIS에만 적용했다. [제어 라이브러리](../../tools/desktop/e850-isp-frame.c) da588f06…는 이전과 같은 d8ac4d82…에 4700 K 컬러 제어 52 B f433a78d…와 TONEMAP_MODE_FAST를 사용한다. 아래 수동 곡선 입력은 이전 시험에 해당한다. 실물 출력의 화질 불량으로 배포 대상에서 보류했다.

[실물 ISP 입력과 로그](../archive/20261217-isp-active_KO.md)에서 DDK·RTA 85a9df0, 중립 후보 d8ac4d82…, 4700 K 입력 c0434685…, 촬영기 f6510cec…를 시험했다. 640×480 RAW10 → SS1·VC0 → 31S·31P(BA81) → I0S → M0S·M0P(NV12) 구성이다. 센서 크기 직후 SS1 형식을 먼저 확정해야 한다. 펌웨어 검색 경로는 한 요청 동안만 RAM 경로를 우선하고 기본값으로 복귀한다. 정식 패키지에는 실험용 튜닝과 제어기를 넣지 않는다.

[시험 부팅](../archive/20261217-isp-integration_KO.md)은 b6609ba6…를 [조립기](../../tools/boot-stabilization/e850-isp-boot-package.py)로 바꾼 별도 8f58b2a1…와 기본 DTB 30f86673…를 사용한다. fimc-is.ko 32dcebb7…와 is-cis-ov5647.ko c46d27f2…의 적재를 확인했다. 기본 부팅·설치 목록은 그대로다. [후보 빌드와 검증](../archive/20261217-isp-arm64_KO.md)에 제어 패치와 SIRC 입력 확인을 기록했다.

[ISP 버퍼 준비](../archive/20261217-isp-prepare_KO.md)의 e850-isp-frame.c·h와 e850-isp-session.c·h는 하나의 ABI로 다시 빌드하는 실험 코드다. 기존 배포본과 섞지 않는다.

[독립 DC 시험](../archive/20261217-independent-power_KO.md)에서 기본 부팅 경로는 /boot/e850-r3-tmu-trial, DTB 30f86673…, initramfs b6609ba6…다. 검증한 3센서 초기 검사와 Debian에서 각 76°C 이상을 중단 조건으로 사용한다. 무선 설정은 [실습 설정](#독립-전원과-자동-접속)을 참고한다.

[전용 실험 경로](../archive/20261217-isp-active_KO.md)는 실물에서 단독 점유, 커널 기록 감시와 프레임 반환까지 확인했다. 종료 결함이 남아 있다. 기본 구성은 검증된 RAW 앱 287b3bef…를 사용한다.

[고정 광원과 중립 비교](../archive/20261217-isp-fixed_KO.md)의 중립 후보만 격리 시험에 사용했다. 어느 쪽도 설치 대상으로 확정하지 않았다. 검증된 Xfce 앱은 CPU의 NumPy와 LUT로 RAW를 변환한다. Mali-G52 OpenCL 검증은 이와 별개의 결과다.

[OV5647 초기 색 보정 후보](../archive/20261217-isp-sirc_KO.md)는 5E9 기반의 WSL 실험 파일이다. 65개 구역 중 색 행렬·감마 일부와 별도 MCSC를 변경했다. 다른 센서의 자동 노출·화이트 밸런스·렌즈 자료가 남아 있어 설치 목록에서 제외한다.

[OV5647 보정값 대조](../archive/20261217-isp-mapping_KO.md)에서 확인한 렌즈 표는 일반 요청으로 입력할 수 없다. N23 HAL이 돌려주는 고정값 네 개는 보정 적용의 증거에서 제외한다.

[기본값·기존 센서 변환·전용 입력 시험](../archive/20261217-isp-defaults_KO.md)에서 만든 784 B 밝기 곡선과 972 B 출력 계수는 초기 setfile로 설치하지 않는다. 정상 RAW 경로의 커널 설정은 유지한다.

[OV5647 ISP 시험 아이콘](../archive/20261217-isp-icon_KO.md)은 현재 세션에서 준비 상태만 확인했다. 실제 영상은 기존 OV5647 Camera 아이콘으로 본다. ISP 아이콘과 임시 파일은 정상 설치 목록에서 제외한다.

[OV5647 수동 실행](../archive/20261216-camera-service_KO.md)과 [VGA 시작 순서 수정](../archive/20261216-vga-start_KO.md)을 거쳐 [기본 부팅](../archive/20261216-ov-fit-trial_KO.md)과 [독립 전원](../archive/20261217-independent-power_KO.md)에서 원격 제어를 확인했다. [카메라 DVFS](../archive/20261216-cam-request_KO.md)는 650000 → 670000 → 650000 kHz로 변했다. 새 Windows 로그인부터의 자동 시작은 아직 별도로 확인하지 않았다.

카메라 서비스 tools/desktop/e850-camera.py의 SHA256은 287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9이다. 기존 앱은 c4ca9b9c…다. 커널과 DT는 동일하다. 이 구현에는 DT의 exynos_is@14440000/is_dvfs/table0/front_preview_cam과 interactive devfreq, /dev/cam_throughput이 필요하다. 단일 전면 프리뷰의 CAM 요청만 적용한다. ISP와 INT·MIF 시나리오 전체는 활성화하지 않는다. 주파수 정책 변경 앱은 기본 부팅을 확인한 뒤 설치했으며 다음 독립 기동에서 서비스 시작을 확인한다.

Windows에서는 로그인한 계정의 Tailscale과 [자동 연결 실행기](../../tools/desktop/Open-E850.ps1)가 필요하다. [시작프로그램 등록 원리](../archive/20261216-live-desktop_KO.md)에서 사용한 파일의 새 버전은 [5bbf2897…](../archive/20261216-power-ready_KO.md)이다. PC는 켜진 상태에서 Windows에 로그인해 있어야 하고 유선 인터넷을 사용할 수 있다. 보드와 같은 무선망 접속이나 수동 터미널 실행은 필요하지 않다. 양쪽에서 사전 등록된 Tailscale 경로가 열려 있어야 한다. SSH 연결 후 실행기가 데스크톱 서비스의 준비를 기다린다. 등록된 바로가기는 Open-E850-Auto.ps1을 -AutoConnect로 호출한다. 이전 버전의 해시가 고정된 실험 명령을 새 버전에 그대로 실행하지 않는다. 창을 직접 닫으면 같은 온라인 상태에서 즉시 다시 열지 않는다. 자동 대기는 이미 설정한 인증과 보드의 온라인 상태를 전제로 한다.

[USB PHY·초기 온도 통합 후보](../archive/20261216-phy-cooling_KO.md)는 WSL 보관본이다. 41a7ed22…의 초기 31번 모듈은 207656 B 9a4e5f1f…다. 아래 실측 버전의 모듈은 206392 B d6e09893…이다. 실제 부팅을 확인하기 전에는 배포 기본 구성으로 사용하지 않는다.

### 정상 부팅을 실측한 OV5647 구성

| 입력 | 크기(B) | SHA256 |
| --- | ---: | --- |
| Image-r3 | 46926148 | 7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1 |
| ov5647.dtb | 161412 | 30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af |
| trial-initramfs.cpio.gz | 2764600 | bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356 |

기본 디렉터리에 20개 파일을 둔다. 동일 파일 14개, 새 부팅 파일 2개, CRC와 해시를 갱신한 명세 2개, DVS 보관용 XZ 2개다. 커널은 상위 /boot에 있다. 이전 20개 전체는 교환한 경로에 보존한다. 전원 인가 후 U-Boot → Linux → initramfs의 stage1-storage → Debian systemd → 플랫폼 모듈 및 서비스 순으로 진입한다. Wi-Fi 및 원격 접속 준비 뒤 Windows 대기 프로그램이 인증 터널과 뷰어를 연다. 별도 Xfce 세션과 카메라 서비스가 준비돼도 촬영은 아이콘으로만 시작한다. XZ 파일은 현재 OV 경로에서 읽지 않는다. DVS 전용 구성에는 원래 모듈의 해제 및 ABI 검증이 필요하다. 배포용 통합 이미지나 완성된 자동 설치기는 아직 없다.

현재 검증한 OV5647 경로는 SS1/VC0 → DMA → NumPy/LUT → Xfce다. [하드웨어 ISP 개발을 재개](../archive/20261216-isp-resume_KO.md)했다. 기존 소프트웨어 프리뷰에는 DDK·RTA·OV5647용 ISP 튜닝 파일이 필요하지 않다. FIMC-IS와 센서 모듈은 계속 필요하다.

[MCSC 출력 설정 생성기](../../tools/boot-stabilization/e850-mcsc.py)의 972 B 결과와 [프레임 전달 코드](../../tools/desktop/e850-isp-frame.c)는 개발용이다. 3AA·ISP의 OV5647용 보정 데이터가 없으므로 신규 보드 설치 목록에서 제외한다.
[OV5647 색 보정 실험](../archive/20261217-ov5647-color_KO.md)은 3000·4700·6500 K 요청을 보드 ARM64 메모리에서 구성했다. 다른 센서의 프리뷰 블록 2종은 WSL에서 요청 전달과 실패 처리만 시험했다. 초기 튜닝 및 EEPROM·OTP 사용 조건은 확인되지 않았다. 실제 ISP 처리와 색 정확도는 미검증이다. 정상 설치는 기존 Xfce 카메라 아이콘과 소프트웨어 변환을 유지한다.
[ISP 한 프레임 제어](../archive/20261217-isp-session_KO.md)는 개발용이다. 보드에서 DMA-BUF 6개를 사용했으며 센서와 ISP 호출은 대역이다. 기본 설치본에서 제외한다.
[OV5647 타이밍과 노출 수정](../archive/20261217-ov5647-timing_KO.md)은 실기기 미적용 후보이다. 현재 설정의 VGA 60은 모드 이름이다. 기존 DMA 로그의 센서 프레임 번호 간격은 약 16 ms였다. 화면 표시율은 별도로 측정한다.

[센서 조회 수정](../archive/20261217-ov5647-limits_KO.md)은 타이밍 수정 이후의 별도 CIS 후보 c46d27f2…다. 부팅용 파일에는 포함하지 않았다. 보드 DT 대조는 완료했고 커널 적용과 ISP 영상은 미검증이다. 실험용 31S 요청의 수동 노출·WDR 충돌 검사도 설치 앱과 분리한다.

[ISP 자동 수집 실험](../archive/20261217-isp-observation_KO.md)의 m0p.nv12, m0p.ppm, review.json은 합성 입력으로 검증한 비공개 진단 출력이다. 현행 설치 앱에서는 사용하지 않는다.

[부팅 후보의 크기와 저장 공간](../archive/20261216-ov-boot-fit_KO.md)을 대조한다. 기존 U-Boot 환경은 DT 0x27684, initramfs 0x2a2f38을 검사한다. 이 값은 해당 보드의 저장 설정이다. 새 보드에서는 본인의 환경과 실제 파일 크기를 먼저 대조한다. 설치 전 보드 Linux 셸에서 `df -Pk /boot`로 ext4 여유를 확인한다. 이 보드는 APT의 서명된 목록을 유지하면서 압축 인덱스를 사용해 256 MiB 이상의 여유를 확보했다.

### 초기 RAM의 모듈과 검사 버전

[초기 USB 복구 모듈 소스와 빌드](../../modules/e850-vbus/README_KO.md)는 이 저장소에 포함했다. [초기 파일 대조](../archive/20261216-independent-boot_KO.md)에 따라 VBUS는 디버그 정보 제거본을 사용하고 RTC는 커널 빌드의 drivers/rtc/rtc-s2mpu12.ko를 그대로 bin/e850-rtc-s2mpu12.ko로 넣는다. 기존 r3 커널 생성 트리를 사용한 모듈 검증이다. 신규 PC에서의 전체 커널 빌드와 무케이블 POWER 검증은 남아 있다.

[저장본의 48개 모듈](../../initramfs/ov5647/early-modules.tsv)은 실제 적재 순서다. 1–34는 보드 공통 전원·클럭·버스와 USB 제어기 의존성, 35–37은 USB 알림과 VBUS, 38–42는 QoS 추적·EMS·TMU·DM·ACME, 43–47은 eMMC, 48은 RTC다. Debian의 전체 77개와 합산하지 않는다. [기동 기록과 검증 절차](../archive/20261216-early-ov_KO.md)의 저장본에는 과거 CPU 2개 70°C 검사가 남았다. [새 core.sh](../../initramfs/ov5647/e850-r3-core/core.sh)를 포함한 [20개 구성](../archive/20261216-ov-reserve_KO.md)은 /boot/e850-early-b6609ba6에 비활성 배치했다. 세 센서 76°C 검사와 실제 부팅은 아직 현장 검증 전이다. b6609ba6…와 현재 기본 bf3c887b…를 혼용하지 않는다.

## OV5647 사용자 앱

검증된 커널과 4225e64c… / 4796ad7d… 모듈, Debian Xfce, python3-numpy, python3-tk와 e850-platform.service를 전제로 한다. 신규 설치는 대상 Linux에서 저장소 최상단을 열고 일반 데스크톱 계정으로 실행한다. 기존 설치에 덮어쓰지 않는다. 소스의 NOTES에는 모듈 ELF note의 SHA256이 들어 있다. 새 빌드의 ABI·메타데이터와 실측을 확인한 뒤 해당 빌드에 맞춰야 한다. 학생 보드의 고유 ID가 아니다.

```bash
set -eu
user=$(id -un)
test "$(id -u)" -ge 1000
test ! -e /opt/e850-camera
sudo install -d -m 0755 /opt/e850-camera
sudo install -m 0644 tools/desktop/e850-camera.py tools/desktop/e850-preview.py tools/desktop/install-icon.py tools/desktop/OV5647.desktop tools/functional-acceptance/e850-ov-raw-pair.py /opt/e850-camera/
sudo install -m 0644 tools/desktop/e850-camera@.service tools/desktop/e850-camera-icon@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now "e850-camera@$user.service" "e850-camera-icon@$user.service"
systemctl is-active "e850-camera@$user.service" "e850-camera-icon@$user.service"
sudo journalctl -b -u "e850-camera@$user.service" --no-pager
```

앱 설치 예시는 신규 보드에서 아직 일괄 검증하지 않았다. 부팅 후 READY, 아이콘 실행 후 LIVE, 닫은 뒤 RELEASED와 READY를 확인한다. 실패하면 해당 요청을 중단하고 로그를 보존한다. ExecCondition이 맞지 않으면 구형 부팅본에서 실행하지 않는다. 수신기는 실제 사용자 UID와 UNIX 소켓을 확인하고, 화면 변환은 일반 계정에서 실행한다. 로컬 순번 검사 함수에는 실험용 호스트 전송·이력 파일 의존성이 없다.

## 이전 기동 구성


2026-12-16 적용 범위. Bluetooth·NPU·보드 Ethernet은 프로젝트 구현과 최종 검증에서 제외한다. 기존 측정·출처·산출물은 보존한다. Wi-Fi와 유선 PC의 원격 연결, USB ACM 및 USB Host는 유지한다. 공유 드라이버나 허브를 임의로 제거하지 않는다. DVS는 OV5647 영상 검증을 마친 뒤 완전 전원 격리와 센서 교체를 거쳐 별도 프로필로 검증한다. 그전에는 DVS 시험을 보류한다.

[시험 부팅 실측](../archive/20261216-isp-trial_KO.md)에서 4225e64c…와 CIS 737f4e00…을 적재했다. HDMI는 e6f8d1a1… 원본과 분리된 시험용 RAM 8d8dfa86…를 사용했다. Wi-Fi는 ae18863c…에서 [기동 여유 패치](../../tools/functional-acceptance/wlan-boot/phy-margin.patch)를 적용한 6fb25c8e…로 교체했다. 영구 부팅 프로필과 새 Wi-Fi 자동 기동은 미검증이다.

[보드의 별도 시험 폴더](../archive/20261216-isp-stage_KO.md)에 4225e64c…를 설치하고 적재 전 검사를 통과했다. 해당 폴더의 initramfs 2e12cdfa…와 DT e925b82c…를 기본 부팅에 적용하지 않았다.

[단일 전면 프로필](../archive/20261216-isp-front_KO.md) 4225e64c…는 아래 후보에 DT 처리를 추가한 시험용 모듈이다. 같은 CIS와 DT를 쓴다.

[전원 요청 전 검사 후보](../archive/20261216-isp-ready_KO.md)는 MCSC 수정 뒤에 적용한다. OV5647용 fimc-is.ko 7f5273e8…, CIS 737f4e00…, DT e925b82c…는 미설치 개발 구성이다. 실제 ISP 출력·DVFS가 검증되기 전에는 배포본에서 제외한다.

[현장 복구 준비](../archive/20261216-reset-prep_KO.md)에서 현재 보드의 Image-r3·ov5647.dtb·trial-initramfs.cpio.gz 원본을 SSH로 읽어 WSL 산출물과 일치함을 확인했다. USB 동기화 후보는 별도 보존한다. 개발 PC의 관리자 확인 옵션은 GUI 기동과 분리했고 설치본 교체는 하지 않았다.

개발용 [FTDI 복구 제어기](../archive/20261216-acm-ep0_KO.md)는 WSL 호스트에서만 사용한다. [실제 복구](../archive/20261216-reset-prep_KO.md)에서 YMODEM 및 RAM CRC, COM12 root, SSH sudo, 원격 GUI 재연결을 확인했다. 정상 배포본과 실제 보드의 저장된 부팅 구성은 그대로다.

[UART 실측](../archive/20261216-acm-ep0_KO.md)에서 uart0(0x13820000, 115200) 초기 출력과 Linux의 직렬 로그인 구성을 분리했다. CONFIG_SERIAL_EXYNOS=m, exynos-cpupm에 의존하는 exynos_tty.ko는 설치만 됐다. 자동 적재 차단과 ttySAC0 로그인 마스킹을 유지했다. 개발용 USB ACM은 ttyGS0을 사용한다.

[원격 영상 표시](../archive/20261216-nv12-view_KO.md)에는 Python 3, python3-tk, e850-preview.py와 같은 디렉터리의 ARM64 e850-nv12.so, 일반 계정의 X 인증이 필요하다. 입력은 BT.601 NV12 640×480, 460800 B/프레임으로 한정한다. 실제 시험은 임시 폴더에서 실행했다. 아직 영구 설치 및 실시간 카메라 입력 연결 전이다.

[ISP 출력 수정](../archive/20261216-isp-mcsc-frame_KO.md)은 기존 3AA 수정 이후 isp-mcsc-frame.patch를 적용하는 개발 후보이다. 새 OV 모듈 63389c39…와 CIS 737f4e00…, DT e925b82c… 조합의 호스트 ABI를 확인했다. 저장된 일반 부팅 구성에 포함하지 않았다.

원격 화면은 일반 계정으로 Xvnc :90에 인증해 800×600, 깊이 24를 확인했다. [영상 장치 12개와 DMA 메모리](../archive/20261216-acm-ep0_KO.md)의 권한은 서로 다르다. 현재 촬영용 system-uncached는 0600이다. 제한된 촬영 프로세스와 일반 계정의 GUI 사이에 영상 전달이 필요하다. ACM 후보 전송용 lrzsz와 PTY 시험은 WSL 실험 도구다.

[최초 USB Host 실측](../archive/20261216-usb-trial_KO.md)은 루트만 확인했다. [LDO24 수정](../archive/20261216-lan9514_KO.md)을 저장 DT ca0efc62…에 RAM에서만 적용한 뒤 [USB Host 실측](../archive/20261216-usb-window_KO.md)에서 DWC3 → xhci_exynos → USB2 → LAN9514 → 내장 Ethernet USB 기능을 확인했다. ACM 복귀까지 통과했다. 31347f05…와 580035fc…는 미설치다. [시험 부팅](../archive/20261216-lan-wlan_KO.md) 당시 무선 인증 재개 후 SSH로 접속했다. [다음 RAM 시험](../archive/20261216-wlan-thermal_KO.md)에서 자동 연결을 확인했다. 첫 중단 시점의 실제 온도는 미상이다.

[무선 기동 코드](../archive/20261216-wlan-thermal_KO.md)는 verified-wlbt-apm-progress → verified-storage-history → verified-storage-progress → thermal-evidence 순서로 패치를 적용한다. 설치본 14450 B ae18863c08ab5258ca82a6e94f43a6fe15aa69054e0137fb4f2d6212427747a0, 백업 14252 B 374038a9…. 재부팅 전 44°C와 기동 중 55°C는 별개의 검사다.

[ACM 순서 수정](../archive/20261216-acm-ep0_KO.md)은 기존 f58a2acd…에서 bin/stage1-usb에 usb-wait-otg.patch와 usb-wait-probe.patch를 차례로 적용한다. 당시 후보는 2767853 B, 0x2a3bed, CRC32 217d1497, SHA256 41d7abe4ef1a0d2b9c9d0de5ea2e8b98da5fd746e87d77fc268cf3fe2e7fcab2. 새 initramfs는 RAM 부팅과 USB 실측을 통과했고 현재 저장 경로는 2764600 B로 유지한다. 이전 임시 후보 2767616 B도 별도 보존한다.

[현재 카메라 후보](../archive/20261216-ov-pair_KO.md)는 3AA와 CIS, 모드 DT를 함께 보관한다. [USB](../archive/20261216-usb-route_KO.md)는 DWC3 dual-role과 xhci_exynos 모듈을 사용한다. 직접 의존 모듈은 dwc3_exynos_usb, phy_exynos_usbdrd_super, exynos_cpupm이다. J1의 ACM과 내부 허브는 같은 경로를 사용하므로 동시 구동하지 않는다.

2026-12-16 갱신. [일반 부팅 및 복구 기록](../archive/20261216-dm-ready_KO.md) 기준이다. 원본 증거와 제한된 소스·펌웨어는 공개하지 않는다. [1296×972 모드 보정](../archive/20261216-ov5647-mode1_KO.md)의 DTB e925b82c…와 CIS 737f4e00…는 비활성 후보로 별도 보존했다. 아래 기본 부팅 파일에는 포함하지 않았다.

| 교환 전 일반 부팅 파일 (현재 복구본) | 바이트 | SHA256 |
|---|---:|---|
| ov5647.dtb | 161412 | ca0efc62d1850f6a51edc82bdaa49778d5615fc28c793c778acf0fe0794d6feb |
| trial-initramfs.cpio.gz | 2764600 | f58a2acdd16b3ae77880ceb083e8f8eba4bcdd84f11427d087ce6824bb25a855 |
| core/exynos_acme.ko 및 initramfs 내 동일 모듈 | 67696 | b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44 |

[주파수 표 보정과 조립](../archive/20261216-opp-dvfs_KO.md)에 [정책 생성 순서](../../tools/boot-stabilization/exynos-acme-policy-ready.patch)와 [도메인 초기값](../../tools/boot-stabilization/exynos-acme-domain-init.patch) 수정을 차례로 적용했다. [ITMON](../archive/20261215-itmon-activation_KO.md)과 카메라 표를 유지하고 OV 전용 DT에서 연결되지 않은 센서 0·2만 비활성화했다. 파일 20개 해시 목록의 SHA256은 87b84228ebbc9577797dbd0fc6955ee438d7be608c87a5527980e156ad5fc1ce다.

- 위 표의 직전 20개는 현재 /boot/e850-ov-ready-30f86673에 있다. /boot/e850-r3-tmu-trial에는 문서 상단의 OV 구성이 있다. /boot/e850-ports-test는 [직전 OPP](../archive/20261216-opp-live_KO.md) b4367574…·10367fc8…이다. /boot/e850-opp-test는 그 이전 ITMON 2dec5959…·ffdfc0a2…이다. 최초 구성은 .next-itmon에 유지한다. /boot/e850-dm-test에는 차이 파일 6개만 남아 부팅할 수 없다. 서로 다른 버전의 DTB와 initramfs를 조합하지 않는다.
- [WLAN 기동 프로그램](../archive/20261215-wlan-live_KO.md) 374038a9…와 [Windows 실행기](../../tools/desktop/Open-E850.ps1) 0198dab5…는 당시 버전이다. 현재 관측한 WLAN은 07632eaf…, PC 자동 실행기는 5bbf2897…다. 기존 Wi-Fi 프로필과 PC별 인증이 필요하다. [무선 장애와 복귀](../archive/20261216-wlan-watchdog_KO.md)를 참조한다. 독립 전원 복귀 시험은 남아 있다.
- OV5647의 실기기 ISP 기동은 23:20에 개발을 재개했으며 아직 검증하지 않았다. [공급 원본](../archive/20261215-isp-source_KO.md), [입력과 메모리 검사](../archive/20261215-isp-bounds_KO.md), [처리 블록별 튜닝 표](../archive/20261216-isp-layout_KO.md)를 참조한다. 마지막 두 변경은 호스트에서 검증했다. Android 10과 13 라이브러리를 혼용하지 않는다.

[DVFS 공통 패치 적용 순서](../archive/20261215-dvfs-index_KO.md)는 기존 ISP 로더 보호, OV5647에만 CSI 순서 수정, 공통 인덱스 보호 순서다. DVS와 OV5647의 fimc-is.ko는 각각 빌드한다. 실기기 적용 전 후보로 구분하며 ITMON 시험에 포함하지 않는다.

[ITMON 정적 표의 원본·변경·검증 및 카메라 DVFS 후보](../archive/20261215-itmon-dvfs_KO.md)는 호스트 시험 구성이다. 현행 initramfs와 DTB를 유지한다. 새 보드용 출하 조건에는 실기기 ITMON 결합, 지원 주파수와 QoS 수명 확인, 실제 ISP 영상이 남아 있다.

## U-Boot 설치 후 단일 파일로 설치하는 목표

0936ac9에서 [debug-kinfo 기동 코드와 설치 이력](../archive/20261215-platform-install_KO.md)을 일반 부팅으로 확인했다. e850-platform.service와 e850-wifi.service, e850-hdmi-init.service의 작업 후 e850-debug-kinfo.service가 기존 삼성 debug-snapshot-debug-kinfo.ko를 1회 적재한다. 내장 Google 드라이버까지 결합해 지연 목록이 비었다. ITMON은 별도 예약 데이터가 필요한 미해결 항목이다.

현재 보드에서는 17224 B snapshot.ko, startup-plan.json, 10478 B 플랫폼 startup.py와 WLAN 워커가 자동 기동한다. [실기기 해시](../EXPERIMENT_LOG.md)는 17:42 이후 기록에 있다. 9887937의 HDMI startup.py 26185 B, unit 666 B가 무선 드라이버 작업 종료 후 LT8912B에 전송한다. 무선 인증과 DHCP는 독립적으로 진행한다. [HDMI 교체 경로](../archive/20261215-hdmi-temperature_KO.md) 참조.

[I²C 소스 패치](../../tools/boot-stabilization/erd3830-codec-button-metadata.patch)와 동일한 노드 이동을 58b998d에서 RAM으로 검증했다. 0936ac9는 기본 DT의 161424 B 비교본에서 미사용 문자열과 패딩만 정리해 161412 B로 설치했다. [빌드 근거와 복구 원본](../archive/20261215-platform-install_KO.md)을 참고한다. 비활성 포트 조정까지 포함한 161472 B 후보는 설치하지 않았다. CPU 매핑, CQE, initramfs, 커널과 U-Boot 환경은 유지했다. 준비용 DTB의 내장 maxcpus=1과 실제 저장 프로필의 maxcpus=8을 구분한다.

후보를 구성할 때 TMU 모듈과 시작 계획·검사 코드, HDMI 내장 MANIFEST의 길이·해시를 한 묶음으로 검증한다. 무선 기동 코드는 원본에 verified-wlbt-apm-progress.patch, verified-storage-history.patch 순으로 적용한다. [복구 기록](../archive/20261215-tmu-restore_KO.md)의 학생 보드별 사전 조건과 시험용 제어기는 최종 이미지에 포함하지 않는다.

16:36 후속 촬영에서 복귀한 기본 부팅이 LITTLE1 상태 확인에 실패했다. 온도 확인 [호스트 수정본](../../tools/platform/e850_tmu_init_read.c)과 서비스 파일 2개는 함께 검증해야 하며 단일 설치 후보에 아직 채택하지 않는다. [ITMON·debug-kinfo 수정](../../tools/boot-stabilization/exynos-debug-probe-errors.patch)은 호스트 빌드 단계다. ITMON 표의 적법한 공급과 부팅 중 전달, debug-kinfo 예약 메모리 사용 및 실제 장치 바인딩은 미검증이다.

과거 ISP 개발 입력의 출처·버전·취득 조건은 [원본 비교](../archive/20261215-isp-source_KO.md)에 보존한다.

12월 15일 정상 재부팅에서 기존 저장 프로필의 Wi-Fi 자동 연결 및 전용 원격 제어를 확인했다. 보드의 자동 기동과 Windows 사용자 실행 뷰어를 구분한다. `/opt/e850-ov-csi-test`의 두 모듈과 시험 설정은 임시 부팅에서만 평가했다. 남은 CSI 동시 수신과 프레임 번호 건너뜀, 하드웨어 ISP 및 카메라 DVFS를 검증하기 전까지 기본 설치 구성에서 제외한다. [촬영 결과](../REPORT_EVIDENCE_KO.md)를 참조한다.

**현재 설계 단계다.** 지원하는 U-Boot가 설치된 E850-96에서 PC용 설치 패키지 하나를 실행해 다음 절차를 이어가는 것이 목표다. 배포판은 Git 태그와 커밋, 설치 파일의 SHA-256, 구성 파일별 크기·해시·출처·라이선스, 빌드 및 복구 절차를 함께 제공한다.

1. PC에서 압축을 풀고 무결성을 확인한다. 커널 Image·Config, initramfs, 센서별 DTB, ABI가 맞는 모듈과 의존성, 허용 펌웨어, Debian rootfs, 서비스와 앱을 묶는다. OV5647과 DVS는 실제 연결에 맞춰 한 프로필만 선택한다. 실험용 제어 프로그램은 상시 서비스에서 제외한다.
2. 장치에서 U-Boot 버전·환경, DRAM, eMMC 용량과 전체 GPT를 읽어 지원 구성과 대조한다. 학생 보드의 p24는 관측값이다. Linux 영역이 없거나 구성이 다르면 쓰기 전에 중단한다. 빈 eMMC의 파티션 생성은 별도 설계와 검증이 필요하다.
3. 대상 영역·변경 범위·복원 경로를 제시한다. 기존 환경과 영향받는 데이터의 백업 및 복구 가능성을 확인하고 쓰기 승인을 받은 뒤 해당 Linux 영역에만 설치하고 다시 읽어 검증한다. boot0·boot1·GPT·기존 U-Boot는 보존한다. 새 부팅 경로를 임시 검증하고 영구 환경 변경은 별도 승인과 복구 확인을 거친다.
4. 보드별 파일시스템 식별자를 확인하고 machine-id와 SSH 호스트 키는 새로 생성한다. Wi-Fi, 일반 계정과 PC 공개키, VPN 기기 등록은 최초 설정에서 처리한다. 계정 정보·개인키·토큰·기존 보드의 고유 주소는 배포하지 않는다.
5. 신규 PC와 별도 보드에서 설치와 복구를 확인한다. 이후 DC 단독 POWER 한 번으로 부팅, Wi-Fi 자동 접속, 유선 PC의 SSH·SFTP·GUI 제어, 네트워크 재연결, 각 센서의 실제 영상 및 필수 플랫폼 기능을 검증한다. 설치 성공과 기능 합격을 따로 기록한다.

재배포 제한 파일은 권리자가 허용한 원본의 버전·취득 방법과 해시를 명시하고 설치기가 입력을 검증해야 한다. 교수님 참고 저장소와 개인 백업은 필수 취득 경로에서 제외한다. 적법한 공급 경로가 없는 필수 파일이 남으면 독립 배포를 보류한다.

## 1. 기준 및 별도 빌드 소비자

2026-12-15 [ISP 로더 수정 후보](../archive/20261215-isp-setfile_KO.md)는 OV5647·DVS 모듈의 호스트 빌드와 ABI 비교를 통과했다. [실험 로그](../EXPERIMENT_LOG.md)에 원본·수정본 해시와 검증 결과를 보존했다. 기존 백업과 현재 DDK·RTA 버전 정보 위치가 달라 적재를 보류했다. 활성 설치본은 변경하지 않았다.

2026-12-15 14:46:37 설치 확인. 학생 작성 `/usr/local/bin/e850-desktop.py` SHA-256 `c778eb336053ccc6dad3c9cbc1b7dde790b75da3921f45565ab6202736d6a50f`, `/etc/systemd/system/e850-desktop@.service` `05ba6fbc3001b19f72b26643d8b79e47e05d167c9f01a0a117cd7a5bc5ab7509` 두 파일 모두 root:root 0644. 일반 사용자별 인스턴스가 multi-user.target.wants에 등록됐다. Wi-Fi와 독립적으로 실행한다. /usr/local/libexec는 기존 root 전용이어서 GUI 설치 위치에서 제외했다. 로컬 가상 화면과 유선 PC의 원격 클릭을 확인했다. 재부팅 후 자동 실행은 미검증이다.

원격 데스크톱의 학생 작성 후보는 [tools/desktop](../../tools/desktop)이다. systemd → 비루트 Python 세션 → Xauthority 및 일회성 VNC 파일 → Xtigervnc :90(800×600, 24비트, 루프백 15990) → Openbox·xterm → systemd READY 순서다. 개인별 /run 디렉터리의 파일은 비밀로 관리하며 서비스가 끝나면 폐기한다. SSH 터널을 통한 접속과 자동 부팅은 별도 합격 조건이다. 실험에만 쓰는 설치 도구와 Tk 검사는 부팅 의존성에서 제외한다.

공통 vendor kernel base: `3b6b9ca5103485746684be1921bc01c0c04c8420` (출처: [START_HERE_KO.md](../START_HERE_KO.md)). 실제 release `5.10.157-debian-r3-g3b6b9ca51034-dirty`. LLVM clang-r450784e, LLD 14.0.7. 기존 base Image 46926148 B, SHA256 7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1, CRC32 7ab0f2cf. base .config SHA256 ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777; Module.symvers 15329 rows, SHA256 cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6.

| 빌드 소비자 | 실제 HEAD 기준 소스 패치 구성 | config 변경 | build symbol 입력/자체 exports |
| --- | --- | --- | --- |
| r3 base Image/modules | 26개 파일 | 기준 | 15329 / 기준 |
| OV5647 provider | 62개 (base 23 동일, 3 변경, 36 추가) | 없음 | 15277 / 52 |
| DVS provider + CIS | 76개 (base 18 동일, 8 변경, 50 추가), untracked CIS/DT 5개 | CONFIG_CAMERA_CIS_S5KRC1S_OBJ=n→m | 15277 / 52 |
| EMS | 39개 (base 26 동일, 13 추가) | 없음 | 15310 / 19 |
| Thermal | 외부 thermal/samsung C/H/Makefile, parent header 3개 | 없음 | 15324 / 5 |
| Ethernet | base 26 동일 + 외부 SMSC PHY/MAC 소스 | CONFIG_SMSC_PHY, CONFIG_USB_NET_SMSC95XX=n→m | 15329 / 0 |
| Native Bluetooth | 31개 (base 26 동일, 5 추가) | CONFIG_SCSC_BT_BLUEZ=n→m | 15325 / 4 |

실제 17:46 및 18:46 증거의 모든 member hash 검증 후 각 패치 블록을 비교했다. 모든 variant의 전체 patch는 동일 원본 vendor HEAD를 기준으로 한다. 신규 작업공간에서 각 전체 patch를 독립 적용하는 구조로 재현한다. base patch 뒤에 전체 variant patch를 다시 적용하거나 OV/DVS를 하나의 소스/DT로 덮어쓰지 않는다. 합법적으로 확보 가능한 정확한 소스와 patch가 준비된 이후에만 새 환경에서 적용 검사 및 빌드를 수행한다. 현재 학생 PC에서 다시 빌드할 필요는 없다.

실제 symbol row 대조에서 각 filtered input은 baseline에서 해당 provider exports만 제외한다. 남은 row의 CRC/owner/export type/namespace 차이 없음. replacement의 52/52/19/5/4개 exports CRC/type/namespace 원본 일치. 절대 경로 owner는 해당 모듈의 상대 경로로 해석하며 숫자 CRC 일치와 모듈 실기기 동작은 구별한다. 새 환경에서는 실제 빌드에서 생성한 Module.symvers를 사용하고, 보존된 원본 symvers를 임의로 다른 커널에 주입하지 않는다.

## 2. 신규 환경에서 재현해야 할 순서

1. 설치된 U-Boot에서 프롬프트 및 부팅·복구 호환성을 확인한다. 커널·펌웨어·툴체인·사용자 공간 패키지는 실제 제조사 또는 업스트림 원본의 정확한 revision, 검증값 및 라이선스를 확보한다. 허용된 교수님 변경과 학생 변경은 귀속을 남겨 벤더 기준 패치 또는 전체 소스로 학생 저장소에 보존한다. 새 환경의 DT, eMMC partition map, UART 장치, 전압 및 복구 가능성은 실제 기기에서 확인한다.
2. r3 base Image, full modules 및 Module.symvers 빌드. 동일 release/config 및 CRC ABI 계약을 검증한다. 동일 모듈 구성과 빌드 입력을 확보하더라도 바이너리 bit-for-bit 재현은 독립적으로 확인해야 한다.
3. 각 variant별 source/config와 동일 base ABI를 사용해 별도 준비 및 scoped module build. 자체 export 제거/재생성과 original ABI 일치, 실제 imports/metadata/ELF 확인. DVS의 5개 untracked 소스 및 독립 CIS/DT 구성 포함. 외부 TMU는 원본 GPU cooling 설정 및 8 exports 보존. Ethernet PHY/MAC 모듈은 PHY-first. Bluetooth는 recovery와 IRQ/MIF lifetime 실제 검증 전 적재 금지.
4. 초기 RAM boot 및 Debian rootfs 구성. 원본 설치에서 사용한 stage1-load/stage1-usb/stage1-storage, 계획/의존성, core.sh 및 체크섬 계약을 보존하되 신규 장치 고유 식별자나 과거 로그 경로에 의존하지 않는 구축기로 일반화한다. rootfs 초기 패키지 목록은 보존됐으나 최종 라이브 패키지/설정 델타와 별개다.
5. 동일 shared Image/initramfs와 OV/DVS별 DTB/서비스를 설치 후보로 생성한다. 실제 승인된 별도 경로에 설치할 때만 기존 recovery와 원본을 보존하여 target readback/CRC/동일성 검사를 적용한다. 신규 설치기, recovery와 최종 배포권은 아직 미완료이다.

## 3. 실제 initramfs 및 서비스 계약

공통 trial initramfs 2764600 B, SHA256 43f55b3e12f592c9528ee30ceca8588ce8d25c5fbe555999f726522475e3bbc9, CRC32 1eb20199. 실제 inventory 130개: 52 directories, 75 regular files, 3 char devices; early 42 modules와 5 core modules. 선정한 12개 부팅 텍스트의 해시는 해당 inventory와 모두 일치한다. core checksum 파일 두 사본은 byte-identical.

| Core 모듈 | bytes | SHA256 |
| --- | ---: | --- |
| freq_qos_tracer.ko | 23152 | f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422 |
| ems.ko | 1058280 | 5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5 |
| exynos_thermal.ko | 179616 | f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad |
| exynos_dm.ko | 46744 | c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166 |
| exynos_acme.ko | 67272 | 8325908cb5957435e2050d2abc284155091d2bbde055e858e31bf2253d053c0f |

실제 설치된 자동 초기화 서비스는 21 모듈과 TMU 진단을 사용한다. 기존 saved CPU8 profile은 자동 부팅/서비스 초기화 실제 PASS; 새 OV/DVS 후보는 각각 21 모듈 startup plan으로 분리한다. 기존 service를 trial에서만 mask하고 각 selector를 검증하는 설계이다. DVS profile은 별도 물리 전원 분리와 센서 교체가 선행되어야 한다. 현 단계에서 두 후보를 설치/활성화하지 않는다.

| 최신 별도 camera profile | provider compact bytes / SHA256 | DTB bytes / SHA256 |
| --- | --- | --- |
| OV5647 | 7640824 / 1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403 | 161460 / d4f762d8494c1f65bce0f64903f3768622eddfcba08662fa7848ff731adf655c |
| DVS | 7643880 / 8a882f5c661a777cfe97e3ec118815a1a86608089605b1e010c09d9d46713aa4 | 160926 / 8e0037da7d32b8a08acd5c73551e3113921819e2fea5d19041a4bdee6b8023ac |

## 4. 남은 독립 재현 차단 조건

- 벤더 원본 취득 및 검증, 참조 변경 재배포 또는 적법한 대체 구현, 펌웨어 제조사 원본의 입수 및 권리 확인이 필요하다. 교수님 저장소 또는 개인 실험 ZIP으로만 취득 가능한 필수 입력은 `BLOCKED`다.
- 최종 가이드의 시작점인 설치된 U-Boot에서 버전, 실제 설정과 부팅·복구 호환성을 검증해야 한다. 부트로더 설치 이력·config/patch는 복구 참조로 유지한다. LDFW가 필요한 경로의 독립 취득 및 적용 검증은 남아 있다.
- initramfs에는 정적 BusyBox 1794520 B (SHA256 0a41864f87a0737804f0f4a68a1cfa1ed22374f4f75a1be3eb376e2659ce1316), regulatory.db/.p7s, 모듈 및 생성된 depmod metadata가 있다. 현재 일부 바이너리는 identity만 있고 정확한 원천 패키지/빌드 recipe/바이트가 독립적으로 확보되지 않았다. CPIO inventory는 복원된 부팅 이미지 자체가 아니다. DTB 생성/수정 절차와 전체 최종 rootfs delta도 실제 clean-host 재현 검증 필요.
- 신규 기기용 일반화된 구축/설치/복구/검증 코드, 실제 clean-host 및 별도 보드 실행. 기존 로그/개인 PC 경로/기기 식별자에 의존하는 historical resume script는 최종 installer가 아니다.

## 5. 실제 하드웨어 합격 순서

사용자 최신 확인: 물리 접근만 불가능하며 PC를 통한 ACM/UART 접근은 가능하다. 실제 현재 상태를 검증한 뒤 독립적인 소프트웨어 기능 시험부터 진행한다. 물리 POWER/센서 교체/전기적 역할 변경 및 실제 복구가 필요한 위험 작업만 해당 조건을 충족할 때 진행한다. 추가 중복 자료 수집 또는 재빌드는 요구하지 않는다.

- 기존 saved CPU8 boot/service, RTC live sync, 기존 OV RAW 획득과 GPU 등록 등은 성공 이력 유지. 다음은 현재 전원/ACM/FTDI/idle/thermal 및 recovery를 확인하고 기존 cold POWER 시험의 동일 boot 전제와 맞는 경우에만 이전 검증된 controller를 사용한다. 물리 OFF와 짧은 POWER 입력 확인, 강제 전원 차단/재시도 금지. RTC retention/SMP shutdown 판단은 실측 기반.
- 신규 OV/DVS profile의 별도 경로 설치/volatile boot/finite monitored capture/restore는 실제 적용 controller의 검증과 승인 필요. 현재 두 tar는 HOST_ONLY_NOT_FOR_INSTALL. DVS event capture와 실제 의미 검증 별도.
- HDMI 실제 화면, GPU 연산, USB host/Ethernet/NPU conditional enumeration, Wi-Fi/Bluetooth 실제 기능은 독립 recovery 및 각 안전 조건 아래 검증한다. USB role 변경으로 유일한 ACM을 상실하지 않는다. Bluetooth host ABI success는 radio/recovery 안전성 PASS가 아니다.
- 전체 기능, 독립 POWER 및 clean-host/별도 보드 재현까지 모두 실제 확인되어야 최종 합격이다. 이미 PASS인 기능은 의존성 변경 또는 최종 재현 확인에 필요한 경우에만 재시험한다.

## 6. WLAN 원본·수정·적용 대응 (2026-12-15)

[학생 송신 큐 패치](../../tools/boot-stabilization/scsc-fcq-active-credit.patch)는 벤더 scsc_wifi_fcq.c에 git apply --unidiff-zero로 적용하는 별도 시험 후보이다. [실험 이력과 산출물](../archive/20261216-fcq-hpd_KO.md)에 분리 빌드, 모듈과 서비스의 해시 결합 및 보존본을 기록했다. [HDMI 시험용 DT](../../tools/boot-stabilization/e85096-hdmi-hpd-bias.dtso)는 별도 비교 대상이다. 현재 기본 설치 구성은 유지한다.

| 구분 | 실제 출처 및 적용 근거 | 현재 보드 적용 및 재현 상태 |
| --- | --- | --- |
| 벤더 커널 | Linaro 96Boards E850-96 vendor kernel, `android-exynos-5.10-linaro`, `3b6b9ca5103485746684be1921bc01c0c04c8420`. 실제 로컬 checkout의 origin과 HEAD 확인. `drivers/misc/samsung/scsc/`, `drivers/net/wireless/scsc/`가 빌드 기준이다. 기존 regulatory parser와 규칙은 유지했다. | 정확한 원본 URL은 [START_HERE](../START_HERE_KO.md#1-시작-전-준비-및-출처). 새 WSL에서의 취득 및 전체 빌드 검증은 남아 있다. |
| 교수님 참고 변경 | 개발 당시 참조 `ff875bb8fa31bfece6f6b1e937374761fea31170`의 `modules/scsc-wifi/vendor-fixes.patch`, Git blob `b52bac33d4efa9f0ceab3fd9780828876495d80d`. `drivers/misc/samsung/scsc/mxproc.c`에서 펌웨어 panic 제어를 root 전용으로 제한하고, `drivers/net/wireless/scsc/dev.c`에서 WLAN 로그 버퍼·락·포맷을 보정했다. LK 환경의 부팅 명령과 서비스 동작은 이식 근거에 포함되지 않는다. | 기존 [빌드 컨트롤러](../../tools/functional-acceptance/e850-reference-integrate.py)의 적용 이력은 12월 14일 22:25의 10개 모듈 export/import ABI 확인과 연결된다. 이 코드는 개발 때 참조 checkout을 사용했다. 최종 재현은 적법하게 보존한 벤더 기준 패치 또는 검증한 대체 구현이 필요하다. |
| 학생 통합 | 기존 r3 ABI에서 두 모듈을 교체했다. 기존 unit을 보존하고 `/lib/modules/<release>/updates/e850-wifi/`, `/etc/wpa_supplicant/wpa_supplicant-wlan0.conf`, `/etc/systemd/network/20-wlan0.network`를 사용한다. TTLS/PAP·시스템 CA·서버 도메인 제한과 DHCP의 기본 라우트/DNS 제외는 [저장 컨트롤러](../../tools/functional-acceptance/e850-wifi-provision.py)에 있다. [부팅 구성](../../tools/functional-acceptance/wlan-boot)은 core와 networkd 이후 기존 실측 순서로 모듈을 올리고 `disable_recovery_handling=1`을 유지하며, 드라이버·펌웨어 확인 뒤 인터페이스 supplicant를 시작한다. | 임시 모듈 적재, 펌웨어 초기화, 임시 인증/DHCP 및 영구 파일 저장을 실보드에서 확인했다. 12월 15일 13:24에 실제 대상의 백업, `depmod` 결과 두 교체 모듈 선택, Wi-Fi 부팅 서비스 enabled/inactive를 확인했다. 콜드 POWER에서의 자동 연결과 원격 접속은 실측 대기다. |
| WLBT 펌웨어 | 실제 사용한 펌웨어는 학생 보드의 Android `super` 백업에서 필요한 논리 파티션 범위를 확인하여 확보했다. 실보드의 `/vendor/etc/wifi`와 `/lib/etc/wifi` 연결을 사용한다. LK 참고 추출 코드와 실제 취득 경로를 구분한다. | 제조사 원본 배포 이미지의 정확한 버전, 신규 실습자용 적법한 취득 절차 또는 대체 이미지의 검증이 남아 있다. 원본 펌웨어는 비공개로 유지한다. |

12월 14일 22:25 후보의 크기와 SHA-256

| 산출물 | Bytes | SHA-256 |
| --- | ---: | --- |
| `scsc_mx.ko` | 442072 | `0a77e3c9fc1374c9be53493fbac85049a714cf06fb70c6b3e641e30f4c8bf966` |
| `scsc_wlan.ko` | 1913048 | `04109247d72cbf349e008d25db117adf95e1229e32c9087f72348efcd5dd2ea9` |

WSL에 보존된 actual `reference.patch` 2132 B는 위 참조 blob과 일치하며 SHA-256 `2dbfc2ff854c052015d099c4ff48e0fb2852b9ed900cf7d0b820150d1f2dcc79`다. 동일 작업공간의 `build/.config` 206829 B는 `ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777`, `build/Module.symvers` 936149 B는 `87ece75e122ad0f3582e8205ace13c86cb03619433e6a3acdb3c4278fcbc4d0d`다. 이 식별자와 개별 모듈 ABI 근거를 보존했다. 신규 실습에서 사용할 해당 입력의 배포 및 취득 절차는 아직 검증 전이다.

단계별 입력·실행·출력과 실패 근거는 [EXPERIMENT_LOG.md](../EXPERIMENT_LOG.md)의 12월 12일 17:46/18:46, 12월 14일 22:25/22:40/23:30 및 12월 15일 WLAN 항목에 있다. 실제 작업 재개는 [HANDOFF_KO.md](../HANDOFF_KO.md), 기능별 시각 증거와 데이터 흐름은 [REPORT_EVIDENCE_KO.md](../REPORT_EVIDENCE_KO.md)를 따른다.

현재 보드의 WLAN 구동 파일은 위 [부팅 구성](../../tools/functional-acceptance/wlan-boot)의 초기 버전에 [학생 보정 패치](../../tools/functional-acceptance/wlan-boot/verified-wlbt-apm-progress.patch)를 적용한 것이다. 설치 파일 SHA-256은 `454de00a5ec426ca2b1627f97cc5293ca016df8df95ad0cf53f1f9f5bbbc47eb`다. 벤더 펌웨어가 높은 등급으로 기록하는 APM 진행 메시지와 실제 장애를 구분하며, 원본 커널 로그는 보존한다. 설치 서비스는 WLAN·DHCP 준비 흐름을 구동하고, [호스트 도구](../../tools/functional-acceptance/e850-wifi-boot-fault.py)는 실제 실험 원문을 대조하고 교체 이력을 기록한다. 입력 ZIP과 ACM은 초기 설정·실험용이며 일상 부팅에서 요구되지 않는다.

## 7. 설치 이후 eMMC와 부팅 구성의 실제 기준선

12월 7일에 보존한 primary GPT 17408 B를 기존 Windows 원본에서 읽었다. 헤더 CRC `b1fdacdd`, 24개 128 B 엔트리 배열 CRC `b76c7246`, 배열 SHA-256 `0537d791c15dd381a9deb8ebc5889bdd42ad437154283b0ca3c250d80f53cdc0`가 검증됐다. 표는 해당 보드의 512 B 논리 섹터에서 유효한 14개 엔트리 전체다. 역할의 세부 증거가 없는 Android 영역은 저장된 GPT 이름을 표기했고, 변경 범위는 승인된 Linux 설치 이력을 기준으로 했다.

| GPT 번호 | GPT 이름 | 시작–끝 LBA (16진수) | 관측한 역할 및 처리 |
| ---: | --- | --- | --- |
| 1 | `efs` | `00000400–0000a3ff` | 기존 Android `efs`, 보존 |
| 5 | `dtbo` | `00026420–00026c1f` | 기존 Android DT overlay 영역, 보존 |
| 12 | `super` | `0003f390–0074738f` | Android 논리 파티션 컨테이너. 보존된 이미지에서 일부 펌웨어를 읽기 전용으로 회수 |
| 13 | `cache` | `00747390–007dd38f` | 기존 Android 캐시 영역, 보존 |
| 14 | `modem` | `007dd390–0080f38f` | 기존 `modem`, 보존 |
| 15 | `boot` | `0080f390–0084138f` | 기존 Android 부트 영역, 보존 |
| 16 | `persist` | `00841390–0085038f` | 기존 `persist`, 보존 |
| 17 | `recovery` | `00850390–0086438f` | 기존 Android 복구 영역, 보존 |
| 18 | `misc` | `00864390–0087838f` | 기존 `misc`, 보존 |
| 19 | `mnv` | `00878390–0088238f` | 기존 `mnv`, 보존 |
| 20 | `frp` | `00882390–0088278f` | 기존 `frp`, 보존 |
| 21 | `vbmeta` | `00882790–0088280f` | 기존 Android 부팅 검증 메타데이터, 보존 |
| 22 | `metadata` | `00882810–0088a80f` | 기존 `metadata`, 보존 |
| 24 | `userdata` | `0088b010–0747bfaf` | Linux 설치 대상. 승인된 ext4 3 GiB 초기 이미지 구간을 기록해 전체 설치 구간 readback 및 Debian `/` 동작 확인 |

eMMC boot1의 이중 U-Boot 환경 영역과 user area 끝의 보조 GPT는 위 파티션 목록과 별개다. 기존 `saveenv`는 boot1 환경을 갱신했고, STEP29-5에서 보조 GPT 엔트리 6 sectors와 헤더 1 sector만 복구했다. 그때 보존한 것은 메타데이터 사본이다. 실제 eMMC 전체 백업 및 복구 확인 범위는 [설치 안전 조건](../INSTALLATION_GATE_KO.md)과 [STEP29 기록](../EXPERIMENT_LOG.md)을 따른다.

학생 보드의 검증된 부팅은 `bootdev=mmc`, `bootdevnum=0`, `bootdevpart=24`, `bootdelay=5`를 사용했다. 12월 14일 POWER 시험 환경 백업에는 정상 CPU8 프로필의 `/boot/Image-r3`, `/boot/e850-r3-tmu-trial/ov5647.dtb`, `/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz`와 구형 복구용 환경이 남아 있다. `e850_kernel`, `e850_dtb`, `e850_initrd`는 ext4 적재와 실제 크기 검사 명령을 보관하며 `e850_fdt`는 선택한 DT의 `/chosen/bootargs` 설정을 담당한다. `bootcmd`는 네 검사 후 `booti`로 전달한다. `/EFI/firmware/ldfw.bin`은 LDFW에 쓰인다. 실제 RAM 주소·크기의 유효성은 현재 U-Boot의 DRAM/LMB와 각 파일 readback으로 검증한다.

새 보드는 U-Boot `mmc list`, `part list mmc 0`과 Linux `lsblk`·`blkid`의 장치 및 파일시스템 용량/이름/범위를 서로 확인한다. `0`은 기존 보드의 관측값으로, 대상 컨트롤러가 다르면 실제 번호를 사용한다. 확정한 파티션을 바탕으로 bootdev와 파일시스템 식별자를 생성한다. 예를 들어 기존 보드의 `userdata` 24는 U-Boot `ext4load` 표기에서는 `0:18`이고 Linux에서는 p24다. 학생 원본의 GUID·UUID·COM·환경 백업을 복제하지 않는다. 신규 기기를 위한 적용 및 복구 절차와 검증 조건은 [실습 가이드](../START_HERE_KO.md)와 [설치 안전 조건](../INSTALLATION_GATE_KO.md)에 연결한다.

최종 재현 입력에는 baseline/variant 커널 Config와 전체 `modules.order`·`modules.dep`·`Module.symvers`, DT 소스/overlay, 자동 적재 여부와 적재 순서, 모듈별 선택 근거, 펌웨어 허용 취득 경로, rootfs 패키지·unit·네트워크·응용 프로그램 설정의 확정 manifest가 필요하다. 현재 공통 initramfs와 21개 모듈 startup, 변형별 ABI는 위 구성과 대응하며, 135개 GUI 관련 설치 검증은 최종 전체 rootfs manifest와 구분한다. 해당 파일마다 원본 대비 변경, 적용 명령, 정상 출력을 기록한다. 최종 설치기와 계정·키 없는 설정 템플릿, 신규 보드에서의 전 기능 검증은 미완료다.

## 원격 접속 구성

2026-12-15의 실습 보드는 유선 Windows에서 직접 들어오는 TCP가 시간 초과였다. 승인된 동일 사용자 네트워크에 양쪽을 등록해 인터넷에 SSH나 VNC 포트를 공개하지 않고 제어했다. 기기와 PC가 바뀌면 VPN 등록·기기 주소·SSH 키를 새로 대조한다.

1. Windows x64에서 [공식 설치 파일](https://pkgs.tailscale.com/stable/tailscale-setup-1.106.6-amd64.msi)의 SHA-256과 Authenticode를 확인한다. 설치와 계정 연결은 [실험 로그](../EXPERIMENT_LOG.md)의 Windows 설치 항목을 따른다. tray 앱은 유지한다. Windows에서는 Tailscale DNS 및 별도 서브넷 수용을 중지하고 PC가 연결을 시작하도록 했다.
2. 보드는 [공식 ARM64 1.106.6](https://pkgs.tailscale.com/stable/tailscale_1.106.6_arm64.tgz)에서 두 바이너리를 사용했다. 시스템 전역의 iptables 기본값은 변경하지 않았다. [Debian 원본 패키지](https://deb.debian.org/debian/pool/main/i/iptables/)의 iptables, libip4tc2, libip6tc2, libxtables12 1.8.9-2 ARM64를 서비스 전용으로 풀었다. 각 파일의 SHA와 경로, 설치·검증 명령은 [설치기](../../tools/desktop/install-remote.py)에 있다. 커널은 TUN, IP 다중 라우팅 테이블과 xtables legacy를 사용한다.
3. 기존 Wi-Fi 인증 → networkd의 임대 게이트웨이 → e850-remote-dns가 준비한 전용 DNS → e850-tailscaled → e850-access 순서다. [게이트웨이 설정](../../tools/desktop/40-remote-gateway.conf)은 /etc/systemd/network/20-wlan0.network.d 아래에 둔다. 기존 시스템 resolv.conf가 아닌 DHCP DNS가 필요한 두 프로세스에만 읽기 전용 마운트를 적용했다. DHCP DNS가 바뀌는 경우와 새 부팅 시의 자동 복구는 추가 검증 대상이다.
4. PC 전용 키를 생성하고 공개키만 보드에 저장한다. 보드 콘솔에서 확인한 Ed25519 호스트 키로 Windows known_hosts를 고정한다. [접속 제약](../../tools/desktop/e850-access.py)은 tailscale0에서 지정 PC의 IPv4 TCP 2222만 통과시킨다. 다른 인터페이스와 사용자 방화벽 정책을 보존한다. 일반 계정, 공개키 인증, internal-sftp와 127.0.0.1:15990 로컬 전달만 사용한다. 주소 또는 키가 달라지면 해시 검사를 해제하지 말고 관리 콘솔에서 두 기기와 원인을 대조한다.
5. Windows 사용자 전용 폴더 %LOCALAPPDATA%/E850Remote에 ssh_config, known_hosts, e850_ed25519 키 쌍, vncviewer.exe와 [실행기](../../tools/desktop/Open-E850.ps1)가 있다. 이 PC의 설정과 비밀은 재배포하지 않는다. 실행기는 세션마다 발급되는 VNC 파일을 SSH로 받아 사용한 다음 지운다. 수신 포트가 점유되면 기존 뷰어와 터널을 확인한다. 서비스 상태는 보드의 systemctl status e850-remote-dns e850-tailscaled e850-access 및 systemctl status "e850-desktop@$USER"로 대조한다.

보드 앱·설치기·unit은 학생 작성분이다. Tailscale, TigerVNC, Debian 패키지 및 OpenSSH는 각 원 배포처의 이용 및 라이선스 조건을 따른다. 전용 설치기는 실제 과거 상태를 확인하는 재개 도구이며 신규 시스템의 설치 시험은 아직 남아 있다.

## 2026-12-16 적용 상태

[Debian arm64 패키지와 표시](../archive/20261216-xfce_KO.md)는 Openbox·Xtigervnc에 패널과 바탕화면을 추가했다. tools/desktop/e850-xfce.py와 e850-xfce@.service는 각각 /usr/local/bin과 /etc/systemd/system에 설치했다. dbus-run-session으로 세션 버스를 분리한다. [ACME와 카메라 표 후보](../archive/20261216-opp-dvfs_KO.md)는 기존 ITMON 기본 부팅과 구분한다. 현재 부팅에서 확인한 기능과 다음 부팅에서의 자동 실행을 구별한다.

## Windows 자동 복귀와 CPU 후보 기능 확인

[정상 재부팅 및 처리 순서](../archive/20261216-opp-live_KO.md). Windows 28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89 전용 실행기에서 이미 열린 세션의 복구를 확인했다. 최초 Windows 로그인 때 실행기를 자동 시작하는 기능이나 전원 시험 결과로 인용하지 않는다.

## 과거 연구용 ISP 튜닝 처리 후보

[적용 순서와 명령](../archive/20261216-isp-tuning_KO.md). 기존 길이·표 패치 위에 isp-tune-result.patch, isp-mcsc-tuning.patch, isp-cal-status.patch 순이다. WSL 개인 보관 e850-inactive-ispcal-ffs8lr3z의 fimc-is.ko는 OV 7648992 B da1e9560e88027aedcd08ba33b06421176d723d8909851f483adbf716ddaae4a, DVS 7652296 B 8cb42e3e7db6207bee69e551455d527b0d3c3f1e1aa30d80cc3d44129dc4f474이다. 중간본 e850-inactive-mcsc-zzvud057과 구분한다. 별도 CIS와 DTB 변경은 포함하지 않았다. 설치·배포·실기기 승인 전이다.

### ISP 튜닝 도구와 초기 입력의 구분

[2026-12-16 OBTE 대조](../archive/20261216-isp-obte_KO.md). 실기기에 is_simmian이 등록돼 있다. 확인한 HAL 예제와 universal3830용 ISV5·ISV7 파일은 설치 대상에 포함하지 않는다. 지원되는 OV5647용 초기 입력 또는 생성 규격, 보정·사용 조건은 미확보다.

### 3AA 입력 보정 후보

[OV5647 입력과 DMA 높이 수정](../archive/20261216-isp-input_KO.md)은 기존 isp-cal-status.patch 다음에 isp-3aa-input.patch를 추가한 비활성 호스트 구성이다. 개인 WSL e850-inactive-3aa-v6gcmjce에 OV fimc-is.ko 7648992 B fbe1f8d79ae845ef4787d7506a7f1116807d9a80137f45aee03c5268720d217c, DVS fimc-is.ko 7652296 B a35aaf0df8df6e279ddc88efeed45ded8ddbc77d5bdf65e5cd83f6c8c89fce55와 빌드 로그가 있다. 활성 설치 파일에 포함되지 않는다.

## [OV5647 Xfce 표시](../archive/20261216-ov-xfce_KO.md)

기존 e850-preview.py에 BGGR10 정지 화면을 추가했다. NV12 입력 모드는 유지한다. Exynos3830 공식 사용자 메타데이터와 모듈의 주요 배치가 일치한다. 카메라 ISP 튜닝과 영상 검증은 미완료다.

## 2026-12-16 기동·카메라 구성 변경

[보드에 반영한 76°C 공통 실험 기준](../archive/20261216-thermal-policy_KO.md)과 [ISP의 분리 설치·출처·함수 시험](../archive/20261216-isp-runtime_KO.md)을 적용 범위별로 구분한다. 기본·시험 부팅과 HDMI, Wi-Fi, 진단의 파일 변경 및 실온 조회를 확인했다. 다음 부팅의 동작은 미검증이다. 공식 DDK·RTA는 /opt/e850-isp-fw-85a9df0에 보관했다. OV5647 전용 세트파일 미확보로 ISP 출력은 미검증이다. 3AA 버전 조회 수정 모듈은 호스트 후보다.

## PC 자동 접속과 카메라 수동 실행

최종 인수 조건은 18:03의 자동 영상 실행 기록을 정정한다. 최초 보드 Wi-Fi·PC 인증 설정 뒤 로그인한 Windows PC에서 유선 네트워크와 Tailscale을 사용한다. 로그인 시 연결 대기 프로그램을 자동 시작하고 화면이 잠기지 않은 세션에서 대기한다. DC와 센서만 연결한 보드의 POWER를 한 번 누르면 Wi-Fi·SSH·Xfce가 기동하고 PC에서 인증된 뷰어가 자동으로 보드 바탕화면을 표시해야 한다. HDMI·USB·UART와 PC 접속 명령, PuTTY·WSL·PowerShell 창, 뷰어 수동 기동은 필요 없어야 한다. 카메라 자동 실행 금지. 보드의 Xfce 바탕화면 카메라 아이콘을 눌러 프리뷰를 시작하고 창을 닫으면 촬영과 장치 사용을 종료한다. 제어·전송·통신 단절 후 복귀와 전체 실측은 별도 검증 대상이다.

## 독립 전원과 자동 접속

초기 등록한 WPA2-Enterprise 네트워크에서 한 채널의 약한 AP만 선택하면 GUI가 떠도 원격에서 접속할 수 없다. 보드의 `iw phy` 결과에서 2.4 GHz 채널 1~11이 사용 가능함을 확인한 후 root 소유 0600인 `/etc/wpa_supplicant/wpa_supplicant-wlan0.conf`의 해당 network 블록에서 다음 두 줄을 적용한다. 기존 인증서, 서버 도메인, EAP와 CCMP 검증을 유지한다. 개인 인증 정보와 장치 주소는 각 보드에 별도로 등록하고 저장소에 넣지 않는다.

```ini
scan_freq=2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462
freq_list=2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462
```

[e850-remote-dns.service](../../tools/desktop/e850-remote-dns.service)는 networkd가 wlan0에 라우팅 가능한 IPv4를 부여할 때까지 기다린 뒤 WPA 완료와 해당 DHCP 임대의 DNS를 점검한다. 이때까지 Tailscale과 SSH가 대기한다. AP가 없으면 원격 연결도 대기한다. DNS 검사는 90초, 실행 제한은 100초다. 서비스 설치 위치는 `/etc/systemd/system/e850-remote-dns.service`이며 `systemctl daemon-reload` 뒤 다음 기동부터 적용된다. 기존 [설치 코드](../../tools/desktop/install-remote.py)에는 이 유닛의 SHA256을 반영했다. 과거 보드 전용 검사기를 신규 설치에 바로 사용하지 않는다.

Windows는 등록한 사용자로 로그인하고 유선 인터넷과 Tailscale을 유지한다. E850 Remote 시작 바로가기가 연결을 기다린다. 독립 기동 시험에서는 USB·UART·HDMI 없이 POWER 한 번으로 시작하고 자동 뷰어에 Xfce가 나타난 뒤에만 카메라 아이콘을 누른다. 수동 재접속과 콘솔 복구는 이 시험의 성공에 포함하지 않는다.

### DC 차단 대비 시각 저장

Debian Bookworm arm64의 [공식 fake-hwclock 0.12+nmu1 패키지](https://deb.debian.org/debian/pool/main/f/fake-hwclock/fake-hwclock_0.12+nmu1_all.deb)를 사용한다. 6336 B, SHA256 `9fb739482b77a4ca17b913d3d9dae8145599bd0a8a2f055fb868d264da1a2fdb`. 배포판 원본은 수정하지 않았다. Bookworm InRelease SHA256 `77737fa4b34f2693e982cc9ee35736816c35a7778fc2d326cc1bbf5b301fe1aa`의 Debian 서명 2개, arm64 Packages.xz와 패키지 SHA256을 확인했다. 이때 사용한 키링에 없던 추가 서명 하나와 검사 명령은 [실험 기록](../archive/20261217-independent-power_KO.md)에 보존했다. 신규 설치에서는 현행 Debian 키링과 서명 검증을 사용한다.

| 설치 대상 | SHA256 또는 역할 |
|---|---|
| `/sbin/fake-hwclock` | `ad11fd33353586c445c50f2f33c4401d6e32944636feb932d619e61bf82f9c6c` |
| `/lib/systemd/system/fake-hwclock.service` | `3b43de77852012a09e72bc3a5dc9bba50eeebea3ceaee1c1fc6884a5e0e1ee39` |
| `/etc/fake-hwclock.data` | 각 보드의 최초 설정과 정상 종료 때 생성하는 UTC 하한. 배포본에 실험 시각을 넣지 않는다. |

`sysinit.target` 이전에 load, 종료 시 save를 실행한다. [최초 설정과 복구 순서](../START_HERE_KO.md#dc-차단-뒤-첫-wi-fi-인증을-위한-시각-복원)를 따른다. 이 시험에서만 사용한 ACM 종료 확인 훅과 저널 공간 회수는 새 보드 설치 구성에서 제외한다.

### 네트워크 시각과 Xfce 파일 관리자

1. Debian Bookworm arm64 [systemd-timesyncd 252.39-1~deb12u2](https://deb.debian.org/debian/pool/main/s/systemd/systemd-timesyncd_252.39-1~deb12u2_arm64.deb) 62172 B, SHA256 `700be69248209d27e58ee0736f1460bc8acb10c1e717efc985ebd23dd5fd7714`. 보드의 systemd와 libsystemd-shared도 이 버전이다. 새 rootfs에서는 systemd와 일치하는 패키지로 해결하며 기존 NTP 서비스와 충돌시키지 않는다. systemd-timesyncd.service 원본 `0e2cc5ea697a01cf8eef93cbadaaa029d23fb9759af459315ee0b3a349214303`을 유지했다. 설정 파일은 아래와 같다. 외부 네트워크 연결 전에도 로컬 시각 복원은 가능해야 하므로 네트워크 도달을 sysinit의 필수 조건으로 추가하지 않는다.

```ini
[Time]
NTP=216.239.35.0 216.239.35.4 216.239.35.8 216.239.35.12
FallbackNTP=
```

2. [Xfce 기본 패키지](../../tools/desktop/xfce-packages.json)에 [누락된 패키지 6개](../../tools/desktop/xfce-file-manager-packages.json)를 추가한다. 두 명세의 순서는 패키지 이름·버전·아키텍처·Debian 상대 경로·SHA256·바이트 수·설치 KiB다. 경로는 `https://deb.debian.org/debian/` 기준이다. 서명된 Bookworm arm64 색인과 대조한다. `xfce4-settings`가 실행할 helper와 `/etc/xdg/xfce4/helpers.rc`를 제공하고, `xfce4-helpers`가 Thunar 실행 규칙을 제공한다. `python3-urllib3`, `python3-six`, `libupower-glib3`, `libxklavier16`은 보드에서 빠진 종속성이다. 설치 시 합계 6517 KiB이며, 추가 데스크톱 세션을 시작하지 않는다.
3. 서명된 저장소가 연결된 대상 Debian root라면 `apt-get install --no-install-recommends systemd-timesyncd xfce4-settings xfce4-helpers`로 설치할 수 있다. 실제 보드에서는 네트워크 시각 패키지와 Xfce 패키지를 나눠 설치했다. 오프라인에서는 각 묶음의 검증된 deb만 들어 있는 디렉터리에서 `dpkg --no-act --install ./*.deb` 후 `dpkg --install ./*.deb`와 `dpkg --audit`로 확인한다. 미충족 항목은 같은 배포판의 일치하는 패키지로 해결한다. 학교 인증 자료와 개인 파일은 포함하지 않는다.
4. [Power Off](../../tools/desktop/PowerOff.desktop) → [일반 사용자 확인창](../../tools/desktop/e850-power.py) → [계정 전용 Unix 소켓](../../tools/desktop/e850-poweroff.socket) → [단일 요청 서비스](../../tools/desktop/e850-poweroff@.service) → `systemctl --no-block poweroff`. [아이콘 설치 유닛](../../tools/desktop/e850-power-icon@.service)이 Xfce 기동 뒤 휘발성 바탕화면을 채운다. 응답할 계정은 e850으로 제한한다. 접근 권한은 해당 계정에 부여되며 확인창과 일회 값은 오조작과 재전송 방지 수단이다. 동일 계정의 다른 프로그램과 별도의 보안 경계를 만들지는 않는다. 종료 서비스는 임의 명령·강제 종료·재부팅을 받지 않는다. 관리자 암호, 전역 sudo 규칙이나 Xfce의 `NoNewPrivileges`는 변경하지 않았다. [설치 및 사용법](../START_HERE_KO.md#원격-화면에서-파일-열기와-보드-종료), [적용 전후 실측](../archive/20261217-independent-power_KO.md)을 참고한다.

### N23 실험용 제어와 프리뷰 준비

[ISP 버퍼 준비](../archive/20261217-isp-prepare_KO.md)의 N23 헤더와 e850-isp-frame.c 1f41e8da…, e850-isp-session.c fd20f5f5…, e850_ov5647_color.py 48810935…를 함께 사용한다. 실험용 arm64-real.so는 8e3fecf8…이고 기본 시스템 배포 품목에서 제외한다. e850-camera.py의 설치본과 실험용 단독 점유 구현을 구분한다.

[삼성 DMA와 수명 판정](../archive/20261217-isp-dma_KO.md)에서 실험용 Python은 f8873d2a…로 갱신했다. 48810935…는 과거 대역과 최초 실기기 대조본이다. 실행 중인 RAW 앱과 펌웨어 구성은 유지했다.

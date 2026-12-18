# 최종 실습 가이드의 기능 검증 증거

## 기본 설정에서 수집한 두 부팅의 증거

**[최종 UART 공개본의 U-Boot 시작 줄](evidence/ov5647-default-uart-20261217.log#L232)** · [전체 수신 구간](evidence/ov5647-default-uart-20261217.log) · [ISP 선택과 systemd 인계](evidence/ov5647-default-uart-20261217.log#L1498-L1515) · [무선 링크와 DHCP ACK](evidence/ov5647-default-uart-20261217.log#L2664-L2677)

이 파일은 FTDI 수신 세션을 공개용으로 가공한 244404 B, SHA-256 `a040fdd09887f24d95ad758536024a56ced139dd8a3cdded72eb0b97711b5ce7`이다. 이전 Linux 종료부터 시작한다. 2행은 호스트 수집기 기록이다. 63행에 재시작, 232행에 새 U-Boot, 243~247행에 LDFW 복호화, 255~257행에 Image·DTB·initramfs 읽기, 266행에 커널 시작, 583행에 PID 1, 1244행에 USB 구성, 1590~1592행에 TMU 세 영역, 2676행에 DHCP ACK가 있다. 앞의 Linux 종료 메시지와 뒤의 새 부팅 메시지를 구분한다.

이름, 빌드 호스트, 호스트명, 네트워크 이름·주소, 인증서 지문과 긴 16진수 값 등을 대괄호로 가렸다. NUL과 깨진 수신 바이트는 표시 문자로 바꿨다. CR과 LF를 줄 단위로 정리하고 화면 제어 문자와 줄 끝 공백을 제거했다. 원문 경고와 실패 메시지의 순서를 유지했다. 아래 바이트 위치는 **비공개 원본** 기준이다.

예전 Minicom 수신본 두 개와 U-Boot부터 처음 여섯 줄이 일치한다. 이전 수동 부팅의 `=>`는 이번 자동 부팅에서 나타나지 않는다. 개인 보관용 `E850-UART-Boot.raw.log`는 원본의 18728 바이트부터 수신 끝까지 230850 B다. `E850-UART-Boot.txt`는 같은 구간의 화면 지우기 제어 5개와 줄바꿈을 메모장용으로 정리한 2452줄이다. 비공개 두 파일은 WSL의 같은 증거 폴더에 둔다.

| 시험과 목적 | 연결 조건 | 증거와 사용 범위 |
| --- | --- | --- |
| [기본 전환 후 정상 재부팅](archive/20261217-isp-vblank_KO.md) · 부팅 과정 | FTDI UART 수신, J1 연결. U-Boot 입력 없음 | `e850-ov5647-default-uart-9745b4d0.log`. 직렬 출력에서 MMC 환경 로드, 커널 시작, 루트 확인, ISP 프로필 선택, PID 1 인계를 확인한다. 원본에 `login:`이 없어 사용자 로그인은 별도 증거로 다룬다. |
| [DC만 연결한 POWER 한 번](archive/20261217-isp-vblank_KO.md) · 실제 운용 | OV5647과 DC만 연결. UART·J1·HDMI 분리 | 사용자 동작 확인, Windows 뷰어 자동 연결, SSH 수집값과 Xfce의 ISP 프레임 2장, RAW 움직임과 X 종료, 런타임 절전 복귀. 이 시동의 U-Boot 직렬 기록은 없다. |

WSL Ubuntu에서 본인 전용 사본을 `less ~/.local/share/e850-evidence/e850-ov5647-default-uart-9745b4d0.log`로 연다. `/U-Boot 2026` 검색 후 Enter로 해당 위치로 이동하고 `q`로 닫는다. 실제 수신 파일과 사본은 모두 249578 B, SHA-256 `9745b4d0d2c707660aa1487f6190ada0f604756eaa6aaa2ca11225b79f0520b7`이다. 공개 보고서에는 식별자를 가린 필수 구간만 사용한다.

| UART 원본의 시작 바이트 위치(0부터) | 확인한 출력 |
| ---: | --- |
| 5379 | `Restarting system` |
| 18728 | `U-Boot 2026.01-dirty` |
| 18935 | `Loading Environment from MMC` |
| 19302 | `Hit any key to stop autoboot:` |
| 19941 | `Starting kernel ...` |
| 20103 | `Linux version 5.10.157` |
| 132777 | `Root identity matched:` |
| 134191 | `OV5647 ISP modules selected for this boot` |
| 134292 | `Handing PID1 to /sbin/init` |

## U-Boot부터 전원 종료까지의 통합 기록

**[03 통합 로그 전체 열기](evidence/03-OV5647-U-Boot-to-Power-down.txt)** · [카메라 준비](evidence/03-OV5647-U-Boot-to-Power-down.txt#L2286-L2287) · [시스템 기동 완료](evidence/03-OV5647-U-Boot-to-Power-down.txt#L2765) · [종료](evidence/03-OV5647-U-Boot-to-Power-down.txt#L3111)

12월 17일 기본 설정으로 재부팅했을 때 **RAW와 ISP를 모두 사용할 수 있는 상태까지** 확인했다. 실제 영상은 아래의 별도 촬영 기록에서 확인한다.

| 확인한 내용 | 증거 |
| --- | --- |
| ISP와 RAW의 프레임 수 및 표시 성능 | [18:26 실측](archive/20261217-isp-vblank_KO.md#L2131-L2133). 기본 부팅 전환 직전 ISP 643쌍과 Xfce 418회 표시, 종료 후 RAW 62쌍과 Xfce 60회 표시를 측정했다. 각각 19.83 fps와 19.60 fps다. |
| 최종 기본 설정의 기동과 종료 | [부팅 UART](evidence/ov5647-default-uart-20261217.log#L232) 및 아래 통합본 발췌. 공용 서비스와 두 아이콘이 준비되었다. [COM12와 PC 확인](archive/20261217-isp-vblank_KO.md#L2698)에서 모듈 77개, 실패 유닛 0개, 무선망과 원격 접속을 확인했다. |
| DC 단독 부팅 뒤 두 아이콘 실행 | [ISP 영상 두 장과 절전 복귀](archive/20261217-isp-vblank_KO.md#L3350-L3363), [RAW 움직임과 X로 닫은 뒤의 상태](archive/20261217-isp-vblank_KO.md#L3542-L3544). 이때 UART는 분리되어 있었다. 이 부팅에서 RAW의 추가 fps 표본은 얻지 못했다. |

### 03 통합본에서 발췌한 실제 메시지

다음은 통합본의 1300, 2216, 2286, 2287, 2765, 3058, 3111행이다. 표시가 없는 행은 UART, `[J]`는 systemd 저널이다. [공용 서비스](../tools/desktop/e850-isp.py#L450)가 요청을 기다릴 때 `CAMERA_READY`가 출력된다. [아이콘 설치 유닛](../tools/desktop/e850-isp-icon@.service#L12-L13)이 RAW와 ISP 아이콘을 함께 설치한다. 이 구성에서는 이전 전용 서비스의 `Skipped due to 'exec-condition'`이 함께 나타난다.

```text
[   13.312017] [3:        busybox:    1] [stage1-storage] OV5647 ISP modules selected for this boot
[J] [  32.029303] [           ] journal systemd | Started e850-isp@e850.service - E850 local OV5647 RAW and ISP capture for e850.
[J] [  33.097181] [           ] journal systemd | Finished e850-isp-icon@e850.service - Install local OV5647 RAW and ISP launchers for e850.
[J] [  33.152417] [           ] stdout python3 | CAMERA_READY 2077
[J] [  44.653169] [           ] journal systemd | Startup finished in 13.156s (kernel) + 31.496s (userspace) = 44.653s.
[J] [ 214.056937] [           ] driver systemd-journald | Journal stopped
[  214.749423] [0:systemd-shutdow:    1] reboot: Power down
```

### 기록 범위와 원본 보관

[통합본](evidence/03-OV5647-U-Boot-to-Power-down.txt)은 3,115행의 일반 텍스트다. 원본의 행 번호와 줄바꿈을 유지하고 2961행의 로그 쓰기용 비밀값 한 곳만 `[LOG_WRITE_ID_REMOVED]`로 바꾸었다. 개인 계정, 기기 및 네트워크 식별 정보가 남아 있어 이 파일은 비공개 저장소 안에서만 열람한다. 외부 공유에는 위 발췌와 비식별 UART 기록을 사용한다.

- [수집기](archive/20261217-isp-vblank_KO.md#L2528-L2537)가 초기 부팅 조건을 확인하고 10초와 45초를 추가 수신했다. 53.655414초는 이 파일의 마지막 부팅 UART 메시지 시각이다. 기동 완료 시각은 systemd의 44.653초다.
- 보관한 eMMC 사본에서 같은 부팅 ID의 저널 2개를 찾아 2,990건을 읽었다. UART와 중복되는 2,398건을 한 번만 표시하고 592건에 `[J]`를 붙였다. 첫 번째 시각은 저널의 단조 시각이고, 두 번째는 기록된 경우에 한해 커널 원본 시각이다. 서로 다른 시계의 인접 행 순서는 근사다.
- 종료 UART는 212.573938초에 시작했다. 두 UART 구간 사이에는 저널에 남은 기록만 있다. 원본 UART의 2,452행과 종료 파일의 63행을 보존했다. 종료 파일의 마지막 줄은 `Power down` 이후 수신 중간에 끝난 조각이다. 이 통합본은 전체 시간의 연속 UART 수신을 증명하지 않는다.
- [실험 이력](EXPERIMENT_LOG.md)에 대조 방법과 SHA-256을 기록했다. 보고서에는 위 발췌와 비식별 UART 기록을 사용한다.

## 영상과 기능별 측정 이력

[최종 OV5647 독립 실측](archive/20261217-isp-vblank_KO.md)에서 사용자 POWER 한 번, USB 미연결, PC 자동 VNC, 14개 활성 유닛, ISP 컬러 화면 2장, RAW 움직임과 직접 닫기, 양쪽 절전 복귀를 확인했다. 18:40 KST WSL e850-dc-isp-ghyc76qf/xfce-first.png 및 xfce-final.png, metrics.json을 보존했다. 새 RAW 스크린샷·fps는 사용자가 관측 중 창을 닫아 없다. 동일 코드의 21초 통합 시험에서 ISP 19.830 fps, RAW 19.597 fps였다. 독립 POWER와 케이블 연결 시험 수치를 섞지 않는다.

[15:00 KST 단일 ISP 실측](archive/20261217-isp-eof_KO.md) cae1eba. e850-isp-observation-zq0rfc8q/frame/m0p.nv12, m0p.ppm, review.json은 M0P 1번 프레임의 전달 성공과 화질 실패를 함께 보여준다. tail.kmsg #2592~2631과 health.json에서 수직 소거 구간 설정과 FS/FE 정합, CAM 복귀를 확인한다. 보고서의 오류 분석에 사용하며 정상 컬러 예시로 쓰지 않는다. 원본은 비공개로 보존한다.

[첫 실물 ISP 두 요청](archive/20261217-isp-active_KO.md) 14:24~14:31 KST. 4446e7c의 e850-isp-observation-7al_ax1u는 초기 연결 순서 결함의 증거다. 1b976fe의 e850-isp-observation-4hcsm008은 센서 → 3AA1 → ISP0 → MCS0까지 프레임 1 반환과 종료 결함을 함께 보인다. 영상 파일이 없으므로 보고서에는 순서와 장애 근거로만 인용한다. 감마·종료를 수정한 뒤 NV12 원본·화면·연속 프레임 번호·프레임률·무오류 종료 근거를 별도로 확보한다.

[실제 1회 부팅](archive/20261217-isp-integration_KO.md)의 UART와 COM12, SSH 증거는 모듈 2개 적재와 원격 복귀를 입증한다. [삼성 ARM64 명령 시험](archive/20261217-isp-arm64_KO.md)은 WSL에서 실행했다. 두 결과 모두 센서 실영상의 증거로 쓰지 않는다.

[유선 복구 부팅과 실제 DMA](archive/20261217-isp-dma_KO.md) 2a066e9 이후 12:42~12:50 KST. e850-isp-wired-4dfzzycb.json은 두 아이콘 서비스와 원격 접속, e850-uart-move-tl2zarf4.log는 부팅 뒤의 별도 UART 수신, e850-acm-dma-link-4jwx8uhi.json과 e850-acm-dma-link-8_uxryiq.json은 합성 대조·실물 DMA와 오류 경로의 증거다. 사용자 사진 및 실제 센서 영상과 구분한다.

[ISP 입력 확인](archive/20261217-isp-prepare_KO.md) 2baf364 이후 12:06 KST e850-isp-front-dc-yu02gebz.json은 독립 부팅의 DT·드라이버·장치 대응 및 일반 계정 권한 근거다. 향후 구조도의 연결 근거로 사용한다. 하드웨어 영상을 증명하지 않는다.

[GUI 종료와 두 번째 독립 기동](archive/20261217-independent-power_KO.md). 11:49:23 KST 4701487a3866.json은 종료 후 루트 ro 및 마지막 UTC 저장, 11:53:17 Windows 로그 857 B는 자동 뷰어 복귀를 보여 준다. `e850-dc-clock-72swixlo.json`은 이동 후 NTP 동기화와 종료 아이콘 시작 실패가 함께 들어 있는 원본이다. 이를 `e850-ui-result-qtd778c5`와 대조하면 수정된 두 설치기와 실패 0, Xfce 무중단을 확인할 수 있다. 두 부팅은 각각 76283b10…과 a8de9c23…이다. 955086c 이후 PowerOff.desktop 278fcdba…, e850-power.py b5b79c59…, install-icon.py 18ba3c3d…를 적용했다.

[DC와 OV5647만으로 시작한 실기기](archive/20261217-independent-power_KO.md)에서 2026-12-17 11:27~11:30 KST POWER 1회와 PC 자동 Xfce 표시, 아이콘 실행 및 종료를 확인했다. 기본 부팅 변경 b4b6395, 시각 복원 적용 전 소스 기준 13d816d, OV5647 앱 287b3bef…와 PC 5bbf2897…를 사용했다. WSL 비공개 `e850-dc-visible-kxbys9ze`의 `xfce-first.png`와 `xfce-final.png`는 같은 창의 시점 차이, `preview-640x480.bggr10le`는 센서 입력, `metrics.json`은 창 갱신 및 주파수·온도 표본을 보여 준다. 전체 경로는 RAW10 → NumPy/LUT → Xvnc → SSH 터널 → PC 뷰어다. 19.33 fps는 공유 버퍼 수신 속도, 19.6 fps는 앱이 보고한 표시 속도다.

[ISP 창 실측](archive/20261217-isp-icon_KO.md). 2026-12-17 08:50 KST e850-isp-status-wq0w_v3b.png는 Xfce의 입력 누락·서비스 미기동 안내 화면이다. 98764bd 직후 변경분의 해시와 재현 명령은 실행 기록에 있다. 실제 ISP 영상과 색·속도·종료 실측은 미확보다.

[독립 기동 준비](archive/20261216-power-ready_KO.md) 뒤 실물 사진은 보드를 옮긴 다음 사용자가 촬영했다. 11:53:17 KST 자동 연결, 12:00 KST 움직이는 컬러 영상과 촬영 여부를 사용자에게 확인했다. 원본 파일명·정확한 촬영 시각·사진 해시와 구도는 아직 미확인이다. 자료 관리용 권장 이름은 `e850-dc-ov5647-remote.jpg`다. 공개 전 계정·인물·네트워크 주소·기기 식별자·위치 메타데이터를 제거한다.

[OV5647 수동 실행](archive/20261216-camera-service_KO.md)과 [VGA 시작 순서 수정](archive/20261216-vga-start_KO.md)을 거쳐 [기본 부팅](archive/20261216-ov-fit-trial_KO.md)과 [독립 전원](archive/20261217-independent-power_KO.md)에서 원격 제어를 확인했다. [카메라 DVFS](archive/20261216-cam-request_KO.md)는 650000 → 670000 → 650000 kHz로 변했다. 새 Windows 로그인부터의 자동 시작은 아직 별도로 확인하지 않았다.

WSL 비공개 e850-cam-qos-3l24cm42는 기본 부팅 31208d08…에서 변경된 서비스의 Xfce 실행 창과 주파수 35개 표본을 기록했다. e850-platform-obs-f3096801ca7d.json에서 7.255초 동안 DMA 137장, 공유 버퍼 게시 134장, 최고 48°C 및 대기 복귀를 확인했다. 표시 로그에서 변환 133장, Tk 표시 132회이며 표시창의 중간 측정값은 18.6 fps다. 드라이버의 cur_freq 보고값과 실제 전압·클럭 계측, PC 화면의 동영상 프레임 수를 구분한다. 별도 촬영을 반복하지 않고 최종 통합 시 케이블 없는 보드와 원격 창을 한 화면에 담는다.

### 정상 재부팅 후 자동 연결 근거

[일반 재부팅과 자동 복귀](archive/20261216-ov-fit-trial_KO.md)의 WSL 비공개 e850-ov-autoboot-lvizg2ls/session.log는 1784b5c의 수신 전용 제어기로 수집한 U-Boot·커널·systemd 인계 기록이다. e850-platform-obs-c6c81a8c44d5.json에는 새 기본 파일과 복구 파일 해시, 부팅 57초 시점의 상태가 있다. 같은 실행의 Windows 프로세스·연결 판정은 실험 로그에 별도로 기록했다. e850-default-start-4vzfrxob는 인증 SSH로 받은 기동 기록이다. 독립 POWER 시에는 케이블이 보이는 보드 전체와 로그인된 유선 PC 화면, 아이콘 실행 전후 및 종료 상태를 함께 기록한다. 이번에는 독립 전원이나 새 영상 촬영을 시험하지 않았다.

2026-12-16 적용 범위. Bluetooth·NPU·보드 Ethernet은 프로젝트 구현과 최종 검증에서 제외한다. 기존 측정·출처·산출물은 보존한다. Wi-Fi와 유선 PC의 원격 연결, USB ACM 및 USB Host는 유지한다. 공유 드라이버나 허브를 임의로 제거하지 않는다. DVS는 OV5647 영상 검증을 마친 뒤 완전 전원 격리와 센서 교체를 거쳐 별도 프로필로 검증한다. 그전에는 DVS 시험을 보류한다.

[시험 부팅 실측](archive/20261216-isp-trial_KO.md). e850-isp-boot-r4e7i08i/session.log와 새 부팅 kmsg는 서비스 선택과 센서 결합, e850-isp-profile-vbysdjr6.txt는 장치 응답·유휴 복귀, e850-platform-obs-cca0ce19e51b.json은 Wi-Fi 복구, e850-platform-obs-ef98529ec56e.json은 HDMI 초기화 증거다. 다음 통합 검증에 자동 Wi-Fi 재접속·실제 ISP 프레임과 카메라 DVFS를 남긴다. HPD false라 물리 화면 촬영을 요청하지 않았다.

2026-12-16 14시 52분 KST [NV12 합성 입력에서 유선 PC까지](archive/20261216-nv12-view_KO.md). 02f29c2 기반 e850-nv12.c와 e850-preview.py. Windows 전용 뷰어의 시험 영역 282×24 PNG 3개와 WSL의 e850-nv12-uzdsvbmr.json을 재사용한다. 실제 렌즈를 통한 컬러 장면, 센서·ISP 출력 순번, 카메라 DVFS, 프레임 누락과 지연은 최종 통합 검증에서 확보한다.

2026-12-16 13시 37분 KST [USB Host 역할과 하위 장치](archive/20261216-usb-window_KO.md). 11efaf7의 f364a46ae03d와 RAM vdd_lan 설정에서 e850-usb-read-c5224kat.txt는 역할 변경 및 0424:9514 → 0424:ec00 열거와 복귀를, e850-platform-obs-6a2bc95d50c8.json은 J1 재연결 후 ACM과 원격 접속 상태를 입증한다. 회로 사진과 함께 공급 전원 변경 전후를 비교한다. 외부 포트 데이터 전송, Ethernet 통신, NPU 동작 증거로 사용하지 않는다.

기준 2026-12-15 KST. 실험의 실행 코드·입력·오류·측정값은 [실험 기록](EXPERIMENT_LOG.md)에 보존한다. 이 문서는 보고서에서 입증할 범위와 통합 승인 시험 중 채울 자료를 연결한다. 기존 성공의 확인에는 보존된 자료를 사용한다.

## 현재 재사용할 증거

2026-12-15 22:48 KST b298a76. 비공개 e850-ov-idle-c_022kdy/devfreq.json은 카메라를 시작하기 전의 드라이버 보고값이다. 통합 검증 때 같은 항목에 시나리오·QoS·프레임 시간을 추가한다. [실측과 후보](archive/20261215-ov-dvfs-table_KO.md).

- 2026-12-15 21:46:30 KST, 7c5c952. Windows 전용 폴더 e850-remote-input-20261215-214630.png 800×600 SHA256 5d00d05e0a1deb1d93483b6bed99b0e632a879165d84efbc4c9611c2c64e1654. [정상 재부팅](archive/20261215-wlan-live_KO.md) 후 유선 PC에서 전용 바로가기를 열고 시험 창에 클릭해 보드 응답과 녹색 전환을 확인했다. 21:40:41의 e850-disconnect-20261215-214041.png는 구 실행기의 10054 진단용이다. 최종 통합 시 독립 POWER와 자연 단절 후 복귀를 별도 확인한다.

- 2026-12-15 21:31:54 KST. Windows 전용 폴더 e850-remote-input-20261215-213154.png 800×600, SHA256 de052b67f37971c5751bce638b06a9ff9f01775d89cdbd4ef76b4ade730b0a11. [728e32c 뷰어와 c9c1e6a 시험 복귀](archive/20261215-itmon-return_KO.md) 이후 유선 PC 입력과 후속 색 변화, SSH 클릭 수신. 터널은 VPN 중계 경유. 자동 복귀 및 USB 없는 독립 POWER의 증거로 사용하지 않는다.
- 같은 실험의 WSL 비공개 e850-itmon-boot-26b625d472/itmon.txt 및 e850-itmon-return-f08c318fd6/itmon.txt와 각 restored-service.zip을 ITMON 드라이버 결합과 기존 부팅 복귀 비교에 사용한다. 실제 버스 오류는 주입하지 않았다.

- 0936ac9, 20:30:06 KST. Windows 전용 폴더 e850-remote-input-20261215-203006.png, SHA-256 8932ba765dd4bef0fbd1d8c719602984940ac8581b3866e184379a4cea76068a. WSL e850-platform-boot-37abc00e55와 e850-tmu-status-4a182ac29e5d.json. [실행 이력](archive/20261215-platform-install_KO.md). 일반 부팅에서 새 DT와 두 진단 장치 결합, 자동 인증·주소 할당, 유선 PC에서 뷰어를 다시 연 뒤 800×600 보드 창의 실제 입력과 색 변화를 증명한다. 독립 전원·자동 재접속·실시간 카메라·물리 화면은 이 이미지로 판정하지 않는다.

- 58b998d, 20:07:34 KST. `e850-remote-input-20261215-200734.png`와 WSL e850-i2c-boot-6fd9bb172a, e850-tmu-status-e8445c073111.json, e850-tmu-readiness-4eb9eb4f6536.json은 RAM에서 DT를 변경한 뒤 Linux 장치 경로, 부팅 로그, 늦은 Wi-Fi 자동 인증과 유선 PC 제어가 함께 성립한 증거다. 원격 클릭 후 화면 변화와 보드 측 수신을 대조했다. 직전 6bb98d의 e850-kinfo-307c3f7004/session.log는 공급자와 소비자 동시 결합 증거다. 서로 다른 부팅의 결과다.

- 9887937, 19:43:29 KST Windows 전용 폴더 `e850-remote-input-20261215-194329.png` 및 WSL e850-tmu-boot-14584e0733, e850-tmu-status-1a0822033f29.json. 800×600에서 원격 클릭 후 녹색 표시와 보드 수신 표식을 대조했다. HDMI 브리지 전송·모드 판독은 같은 부팅의 별도 로그로 확인한다. HPD false였다. 다음 승인된 실물 통합 시 보드·HDMI 연결과 모니터 전체 화면이 한 프레임에 들어오게 촬영한다. 개인정보가 보이는 PC 창은 제외한다.

- 804915f, 19:34:54 KST Windows 전용 폴더 `e850-remote-input-20261215-193454.png`, WSL e850-tmu-boot-f636860534 및 e850-tmu-status-7232237a0c4b.json. 무선 자동 인증 후 유선 PC에서 바로가기를 열고 클릭한 결과다. 가상 화면과 HDMI 초기화는 독립적으로 판정한다.

- 4fd490b, 18:25:30 KST, Windows 전용 폴더 `e850-remote-input-20261215-182530.png`와 WSL `e850-tmu-boot-498c58648c/restored-service.zip`, `e850-tmu-status-1e3996fc120b.json`. 정상 재부팅 후 보드의 자동 초기화·Wi-Fi·전용 SSH와 일반 사용자 GUI, 유선 PC에서 다시 연 뷰어의 실제 입력 및 화면 변화에 대응한다. [HDMI 부분 설정 중단](archive/20261215-hdmi-temperature_KO.md)은 별도 실패다. 이 자료로 물리 HDMI나 독립 DC 부팅을 입증하지 않는다.

- eb2bec9, 17:44:30 및 17:45:56 KST Windows 전용 폴더의 `e850-remote-input-20261215-174430.png` 및 `e850-remote-input-20261215-174556.png`. 각각 Wi-Fi 절전 임시 해제 및 자동 원복 직후에 보드 Tk 클릭과 Windows 800×600의 초록 배경을 함께 확인했다. COM12 JSON, SHA-256 및 시간 해석은 [실험 기록](EXPERIMENT_LOG.md) 참조. 이 이미지는 원격 조작 증거이며 카메라 영상이나 독립 POWER 증거로 사용하지 않는다.

- 83da6e1, 17:28:06 KST Windows 전용 폴더의 e850-remote-input-20261215-172806.png. 800×600 Openbox, 전용 VNC·SSH 경로, 파랑에서 녹색으로 바뀐 시험 창과 보드 입력 확인용이다. 사진과 주소는 공개하지 않는다. [적용 및 입력 시험](archive/20261215-tmu-restore_KO.md) 참조.

- f86f626 동일 부팅 복구 후 e850-tmu-status-b709d7dd875c.json으로 22개 초기화와 EAP·DHCP·원격 서비스 실행을 확인했다. 아래의 16:36 복귀 직후 상태와 구분한다. 첫 VNC 터널이 끊겼으므로 입력 증거는 별도로 관리한다.

- 2026-12-15 16:36:50 KST 시작, `028df33`. WSL `e850-ov-trial-20261215-163650-b07f47/target-result.zip`의 cycle0/1 JSON, RAW 두 표본과 kernel.kmsg로 파일 출력 지연 변경 전후의 DMA 간격을 비교한다. 촬영 성공과 복귀 시 온도 확인 실패를 별도 판정한다. 같은 폴더의 restored-service.zip 및 [분석 코드](archive/20261215-tmu-debug_KO.md)를 사용한다. 이번 부팅의 원격 GUI는 작동하지 않았다. 16:11 화면은 이전 부팅의 증거로만 사용한다.

- 2026-12-15 15:59:45 KST 시작, `be6345c`의 시험용 OV5647 및 `2fe0784`의 시작 순서 수정. 비공개 WSL `e850-ov-trial-20261215-155945-08f310/target-result.zip` 안의 두 RAW10 표본과 커널 로그는 제한 촬영과 CSI 타이밍 비교용이다. 시각 자료로 사용하기 전에 피사체의 개인정보를 검토한다. 실시간 ISP 영상은 별도 확보 대상이다.
- 같은 시험의 저장 프로필 복귀 직후 `e850-ov-return-wifi-fdec938d899f.json` 및 16:11:57 Windows `%LOCALAPPDATA%\E850Remote\e850-remote-input-20261215-161157.png`는 자동 인증·DHCP와 유선 PC의 복귀 후 원격 클릭을 입증한다. [확인 코드](archive/20261215-host-evidence_KO.md)와 실제 해시는 [실험 기록](EXPERIMENT_LOG.md)에 연결했다. PC에서 뷰어를 다시 열었다. 독립 DC 시작과 네트워크 단절 복구 증거는 별도로 필요하다.

2026-12-15 14:46:37 KST의 `e850-desktop-20261215-144637.png`는 [학생 작성 서비스](../tools/desktop)의 800×600 가상 화면 원본이다. `856d6ba` 이후 R73 수정과 같은 체크포인트에 해당한다. e850-platform 활성, 일반 계정 Openbox, X :90, 24비트, E850 Linux xterm 창과 E850 프롬프트가 보인다. 보드 XGetImage → ACM → 비공개 WSL 보관본 SHA-256 `0d1cc8782215b7d234435c7560784f42dcc003cfc655bb248fbe7587f7625fa5`. 보고서의 보드측 GUI 실행 증거로 사용한다. HDMI 물리 출력, 유선 PC에서의 인증·키 입력, OV5647 영상 증거는 별도로 확보한다.

| 기능 | 보존된 실제 자료 및 기록 commit | 보고서 활용 |
| --- | --- | --- |
| Debian, CPU8, 저장장치 및 POWER | STEP52의 systemd PID 1, CPU0–7 affinity, p24 임시 파일 R/W 기록. `e850-autonomous-hdmi-power-20261214-125343-ffe3c2.zip`의 `acceptance.json`과 UART 로그, `4d6c517`. | 부트 단계, Linux 진입 및 기존 프로필의 전원 단독 부팅을 설명한다. WLAN·원격까지 포함한 최종 프로필은 별도 결과가 필요하다. |
| 열 측정·EMS·CPUFreq/DVFS | STEP57의 3개 열 센서 측정 및 트립, STEP52 EMS 상태, `e850-platform-runtime-resume-20261214-233042-99f5be.zip`의 두 정책 32개 표본과 주파수·residency, 12월 14일 23:30 기록. | 측정값과 관측된 정책 동작을 제시한다. 보호 동작, 물리 클럭 및 전압 실측의 검증 범위를 각각 표시한다. |
| HDMI·USB Device | 12월 14일 11:49 RGB와 tty1 표시 현장 관측, 12:53 실제 HPD·자동 HDMI와 ACM 복원, `4d6c517`. 12월 15일 11:05 COM12 단독 열기 로그. | 기존 HDMI 출력과 ACM 복원 근거. 사진 파일은 현재 확인 범위에 없다. |
| GPU | `e850-gpu-opencl-20261214-100255-d9e612.zip`, 12월 14일 10:02 기록. ARM Mali-G52, OpenCL 벡터 256/256, CPU fallback 없음과 정리 결과. | GPU 연산 기능의 실제 검증 자료로 사용한다. |
| WLAN 및 로컬 가상 GUI | `e850-yonsei-ownership-resume-20261215-015044-c73945.zip`, `9534f60`의 승인된 EAP·DHCP 결과. `e850-gui-idle-resume-20261214-213829-97231e.zip`, `cf10e5e`의 loopback Xtigervnc·Openbox·xterm·Tk 결과. | 네트워크와 가상 디스플레이의 개별 검증. PC 원격 화면은 최종 연결 시험에서 확보한다. |
| OV5647 RAW 및 HDMI 컬러 | `e850-camera-frames-20261210-144830-8bdc97.zip`, `1f24217`에서 RAW 회수 및 `frame_0.png`~`frame_2.png`를 보존했다. `e850-color-live-trial-20261214-171717-183352.zip`, `215b2cd`는 서로 다른 네 RAW·fb 해시와 물리 HDMI에서 컬러 1장 이상을 본 기록이다. | RAW 포맷과 제한된 컬러 출력을 설명한다. 회수 PNG는 초기 어두운 장면과 포맷 분석에 사용하며 연속 컬러 영상은 실제 동작 중 확보한다. |

증거의 ZIP SHA-256과 실행 코드의 식별자는 각 실험 기록에 있다. 접근 가능한 Windows Public에서 초기 `frame_0.png` SHA-256 `c3bf8bc9929946a79a6498432173d97556eeec259d8ca6fb3ddf4d722dc1aa40`, `frame_1.png` `c097a7756e6db71e87960aa7f0c9f481858fd1f0dc474e49f8872ac3a1c1dff0`, `frame_2.png` `cc492f5bf046d936ed1e281c61dfa4fe43d09cc44fef984d747695a21e19991c`를 확인했다. 원본 사진·로그·이미지는 승인된 비공개 경로에 저장한다. 보고서나 Git에는 게시 가능한 복제본과 식별자를 사용한다.

## 남은 증거와 수집 시점

| 자료 | 이미 확보한 증거 | 추가 확보가 유용한 시점 |
| --- | --- | --- |
| 무케이블 원격 운영 | 독립 POWER 시 연결 조건, 사용자의 움직임 확인과 사진 촬영 진술, Xfce 화면과 센서 복귀 측정이 있다. | 보고서에는 사용자가 보유한 사진을 우선 쓴다. 보드의 DC 연결, 비어 있는 UART·J1, 센서와 PC의 컬러 창이 식별되는지 확인하고 계정·주소를 가린다. |
| 부팅 전 과정 | 별도 정상 재부팅에서 FTDI 수신 원본과 비식별 공개 로그를 확보했다. | UART를 꽂은 기록과 DC 단독 시험의 캡션을 분리한다. 로그를 얻기 위해 독립 시동을 다시 하지 않는다. |
| 신규 PC·보드 | Windows 로그인 중 자동 접속과 기존 보드의 ISP·RAW를 확인했다. | 신규 설치·복구 시험은 사용자 지시로 수행하지 않는다. 추후 실제 새 환경을 운용할 때만 Windows 새 로그인, 등록 키와 SSH 지문 확인 결과, 최초 부팅과 카메라 종료를 별도 기록한다. |
| DVS | OV5647의 측정값은 DVS 판정에 사용하지 않는다. | [독립 DVS 저장소](https://github.com/khi103/e85096-linux-dvs-bringup)에서 실제 전원 격리와 교체가 필요한 시점에 커넥터 방향과 센서 연결을 촬영하고, 승인된 동작 중 이벤트 프레임과 시간을 기록한다. |

사용자가 제외한 Bluetooth·NPU·보드 Ethernet은 촬영이나 검증을 요청하지 않는다. 이전 시점의 [증거 계획](https://github.com/khi103/e85096-linux-camera-bringup/blob/d6772d8813c51150a04dd56aa275e1f891bfefb2/docs/REPORT_EVIDENCE_KO.md)은 당시의 범위를 담는다. 자료명은 `e850-<기능>-<KST날짜시각>-<종류>.<확장자>`를 권장한다. 원본별 파일명, 바이트 수, SHA-256, 실험 조건과 시각, 입력 파일·커밋, 보고서 용도와 공개 가능 범위를 함께 관리한다.

## 구성도와 데이터 흐름도의 근거

- [시스템 구성](RELEASE_COMPOSITION_KO.md)은 U-Boot와 eMMC, 초기 RAM, Debian, 드라이버의 연결을 나타낸다. [모듈 표](../release/ov5647/modules.tsv)의 depends와 holders로 화살표 방향을 확인한다.
- [카메라](RELEASE_COMPOSITION_KO.md#ov5647-사용자-앱)는 OV5647에서 시작해 CSI·DMA 이후 RAW 소프트웨어 변환과 3AA·ISP·MCSC를 구분한다. 수신 수와 앱 표시 횟수, 사용자 관찰을 따로 표시한다.
- [원격 접속](RELEASE_COMPOSITION_KO.md#원격-접속-구성)은 보드 Wi-Fi와 유선 Windows 사이에서 Tailscale을 사용한다. PC가 SSH 연결을 열고 보드의 루프백 Xvnc로 전달한다. 카메라 실행 명령은 원격 바탕화면에서 사용자가 선택한다.

## PC 설치 파일 확인 근거

2026-12-18 KST. [수정 조립 코드](https://github.com/khi103/e85096-linux-camera-bringup/commit/d194a8a86d9a62dfd6286d60b7d41b20926e828c)의 `e850-ov5647.ext4`와 `e850-ov5647.simg`를 대조했다. 표시 파일의 내용은 동일하다. root 소유 0600이던 구본은 Xfce 계정에서 열리지 않았고, 0644인 수정본은 실제 ARM64 Python으로 로드하고 640×480 시험 영상 3개의 모든 픽셀을 변환했다. [실험 기록](EXPERIMENT_LOG.md)에서 PC 검증과 실기 촬영을 구분한다. 관리자 전용 파일 4개는 0600을 유지했다.

### 과거 PC 조립본 (신규 설치 사용 금지)

2026-12-17 21:37~21:39 KST. [179461f 조립 코드](https://github.com/khi103/e85096-linux-camera-bringup/tree/179461fcb994b6c5b64cf42f059ef544d00458fb)와 [d6772d8 검사 기록](https://github.com/khi103/e85096-linux-camera-bringup/commit/d6772d8813c51150a04dd56aa275e1f891bfefb2)을 사용한다. 파일별 해시는 [실험 로그](EXPERIMENT_LOG.md)에 있다.

| 비공개 자료 | 조건과 결과 | 보고서 활용 |
| --- | --- | --- |
| `e850-ov5647.ext4`, `e850-ov5647.simg`, `e2fsck.log` | Mali 포함, 3 GiB ext4 5단계 검사와 127청크 전송본 전체 복원 일치 | 설치 파일 생성과 형식 변환 검증 |
| `build.json`, `installed-files.json`, `module-build.json`, `SHA256SUMS` | 375개 패키지, 77개 모듈, 추가 구성 554개와 일반 파일 325개, 체크섬 10개 | 재현 가능한 입력과 장치별로 달라지는 항목 분리 |
| `rootfs-readback.tsv` | PC 기준 16 MiB × 192개. 기존 UART 응답 일부 재생과 오류 거부 시험 | 설치 후 검사 설계. 새 보드의 실제 읽기 결과로 사용하지 않는다. |

기존 장비 개인 원본 `E850-96-Original.ext4`는 [USB 보존 시험](archive/20261217-private-image/README.md)에서 4 MiB × 768개를 대조한 같은 기기의 루트다. 다른 장비용 설치 파일과 섞지 않는다.

## 유선 Windows 원격 제어

| 시점(KST) | 전용 폴더 원본 | 확인 범위 |
|---|---|---|
| 2026-12-15 15:09:24 | e850-viewer-20261215-150924.png | 800×600 TigerVNC 클라이언트의 Openbox 및 E850 Linux 터미널 |
| 2026-12-15 15:10:27 | e850-remote-input-20261215-151027.png | Windows에서 보내고 보드 Tk에서 수신한 클릭과 녹색 결과 표시 |

두 화면은 이 체크포인트의 Open-E850.ps1 및 install-remote.py로 구성한 연결에서 얻었다. 파일 크기와 SHA는 실험 로그에 있다. 보드 Wi-Fi, PC 유선 Ethernet, Tailscale 1.106.6, OpenSSH 포트 전달 조건이다. 창 내부만 캡처했고 원본은 비공개다. 복구용 케이블이 남아 있었으므로 독립 POWER 입증 사진이나 실시간 카메라 영상으로 쓰지 않는다.

### ITMON 일회 부팅 뒤 원격 조작 2026-12-15 23:29:50 KST

- Windows 전용 폴더 e850-remote-input-20261215-232950.png SHA256 f464284bba3bbea311caddb11a8860ffa6b3395285ab8db203750758ab01e50f. a1d06ae와 e850-itmon-boot-1be8c2af6c. 0×0 보조 창과 800×600 창 분리, SSH로 실행한 Tk 창의 클릭 이벤트 및 색상 변화 확인. PC 재실행 뒤 GUI 입력과 응답 증거다. 새 실행기의 자연 단절 후 복귀 검증은 남아 있다. 원본은 로컬 비공개 보관.

### 일반 부팅과 Windows 실행기 적용 2026-12-15 23:52:21 KST

- f929e06. Windows E850Remote의 e850-remote-input-20261215-235221.png 2c4ff598637c46bfc2c67d442114311ba114a4cc2502c2c625d32402caca291b. ITMON 기본 부팅, 자동 Wi-Fi, 유선 PC의 전용 바로가기로 접속한 실제 800×600 GUI 원격 입력과 화면 응답. 최초 연결 자동 복귀와 구분한다. 보드 부팅 로그와 화면 원본은 비공개 로컬 보관.
- **독립 전원 실습 촬영 예정**. 정상 종료가 확인된 뒤 조작 안내에 따라 DC와 센서만 연결한 보드, USB·UART·HDMI 단자가 비어 있는 모습, POWER 누르는 손과 유선 PC 화면을 한 구도에 둔다. POWER 누르기 직전부터 연결 복귀 및 원격 클릭까지 연속 촬영한다. 네트워크 이름, 계정, 주소, 보드 식별자는 노출하지 않는다. 권장 파일명 e850-dc-power-remote.mp4. 실제 촬영 전이며 당시 시각·해시·실행기 버전과 결과는 추후 대조한다.

## 2026-12-16 00:19 KST — Xfce 실제 표시 및 PC 입력

80bbda0, 기존 암호화 경로, 800×600, HDMI 미러링과 구별한다. 비공개 WSL e850-xfce-g47pm2bi.png 19267 B 48c15a0a4ff12877321f669f5312f3cc894303fe71cecf4cfcdfc27bb4cc4abc. Applications, 패널, Home, File System, 기존 터미널 표시 확인. 같은 42초 구간 Windows E850Remote/e850-remote-input-20261216-001909.png 34212e430b74ff3904eac85530f34bdebc95d4d1159825a5d29a8664fac3c8bd. 전용 뷰어에서 제어 색상과 Tk 수신 동시 확인. GUI 구현과 실제 제어 증거이며 자동 재접속·카메라 수용 증거로 사용하지 않는다.

## 2026-12-16 00:25 KST — Windows에서 보드 파일 관리자 실행

3606a96. [전용 화면 기준점과 클릭](archive/20261216-xfce_KO.md). 바탕화면 e850-xfce-h_xraeov.png 3b9fb7ac98145facc19b7005aede5e982cda3da4906b87ad30b873149cca8288, Windows E850Remote/e850-files-20261216-002538.png d2b12a9628598eb871987dd2e9dc33477d323a0b76549fe1fe0d6e2b6fc0c731, WSL e850-xfce-x_80maad.png b30e2e31f863e6a20ce5ef8614f721ce8e0b083caf330ee6cfd011a49ece7862. 800×600 Thunar workspace 창 확인. 로컬 경로·계정명은 공개 전 가린다.

## 2026-12-16 02:02 KST — 정상 재부팅 후 Windows 자동 복귀

bd1271f [실측 구간과 코드](archive/20261216-opp-live_KO.md). Windows 유선 PC에서 끊긴 SSH와 전용 뷰어의 자동 복귀를 같은 실행기 세션에서 확인했다. WSL 비공개 e850-xfce-18mpam5u.png 19222 B e664ed85da0a472a82984e8946162e142a3017bfc285b938e13d792b410084d3. Windows E850Remote/e850-remote-input-20261216-020210.png 9e2155ee08d0949d930e0620fc80d9518beb6d8b0f28746548e36e1dfbe4f69e. 실제 800×600 창과 Tk 입력 성공, PS 0, SSH 0. 전원 버튼이나 단독 DC 시험 결과와 구분한다.

## 2026-12-16 02:35–02:37 KST — 실제 통신 단절과 복귀

29b6575 [실행기](../tools/desktop/Open-E850.ps1) 50ff3c08… 설치 뒤 Windows 개인 로그 connection-0892f09b1f044b41ad8af51e9aa9ecc4.log. 02:31:41.339 세션 0에서 desktop=True. 02:35:39.861 SSH 255 종료 후 02:35:42.246 단절 창 정리, 02:36:17.550 세션 1에서 desktop=True. 약 37.689초. 판독 시 전용 뷰어 1개, 응답 있음, 루프백 터널과 소켓 소유 일치. 파일 전송 중 실제 SSH 경로 단절 사례로 인용한다. Wi-Fi 재인증과 구분한다. 자동 복귀 횟수는 동일 실행기의 최초 접속 이후 최대 두 번이다. 이후에는 등록된 바로가기로 새로 연다. 암호·개인 주소는 공개하지 않는다.

## 2026-12-16 통합 시험과 기본 부팅 후 Windows 원격 연결

- cbce4f5에서 Windows 개인 기록 connection-22921f2d614148eeac9c50c3a134a8a2.log. 실행기 0198dab5…, 전용 뷰어 단절부터 자동 복귀까지 69.241초와 67.655초. 세 번째 세션이 종료되어 03:09:15에 실행기가 설정 상한에서 끝났다.
- 8458f9a 일반 부팅 후 유선 PC에서 확인한 [실행 명령과 실측 수치](archive/20261216-dm-ready_KO.md). 기존 바로 가기를 직접 다시 열었다. connection-e34da18c9ebf43efbba602df0770b0d6.log 03:10:22 desktop=True. SSH 255 뒤 뷰어 단절 03:12:39.587부터 03:12:50.553까지 10.965초 후 자동 복귀. 전용 연결 1개와 소유권·반응성 확인. 이 기록은 무선 연속성 및 화면 복귀 시간의 근거다. 사용자 입력과 화면은 위의 기존 자료를 재사용한다. 로그인 정보·주소·원본 화면은 공개하지 않는다.
- 최종 통합 때 필요한 사진은 케이블과 센서 연결이 보이는 보드 전체, 유선 PC의 원격 GUI와 같은 피사체가 보이는 OV5647 컬러 창이다. 물리 독립 부팅 및 실제 ISP 영상 증거는 미확보다. 이를 위한 재촬영·전원 조작은 진행하지 않았다.

## 2026-12-16 ISP 등록과 처리 증거의 구분

[복구 부팅의 V4L2 응답](archive/20261216-isp-ready_KO.md)을 장치 등록과 입출력 방향의 증거로 사용한다. 3481f92 기준 e850-isp-ready-kp6dj040.txt 및 e850-isp-caps-jj9ae424.txt. video130은 첫 실행의 응답만 기록되었다. 실제 OV5647 프레임과 실시간 성능 자료는 미확보다.

[실제 연결과 함수 시험](archive/20261216-isp-tuning_KO.md)은 f62f6c9 기준의 처리 경로 설명과 드라이버 변경 근거로만 쓴다. 유휴 상태에서 영상은 획득하지 않았다. 통합 시험 때 동일 세션의 입력·출력 순번, 시각, 모드, 누락 수, QoS·온도 전후값과 정리 결과를 기록하고 원격 Xfce 컬러 창에서 비식별 피사체의 움직임과 색을 확인한다. 기능 검증용 영상·화면·성능 자료는 아직 없다.

## 2026-12-16 튜닝 장치 확인

[08:45 KST 실측 및 원본 소스](archive/20261216-isp-obte_KO.md)를 7069731 기준의 장치 등록과 튜닝 도구 제약 설명에 사용한다. 센서 프레임·컬러 출력 증거에는 포함하지 않는다.

## 2026-12-16 10:30 KST — 현재 부팅의 무선 상태와 ISP 호스트 시험

[네트워크 누적값과 3AA 입력](archive/20261216-isp-input_KO.md). f5d09de에서 이어진 SSH 관찰을 무선 경과 근거로 사용한다. 앞선 부팅의 송신 시간 초과, 이번 부팅의 단절과 누적 드롭 3건 사이에 인과관계를 부여하지 않는다. 실제 색 표적과 움직임, 입력·출력 순번과 동적 QoS는 적합한 ISP 입력을 확보한 뒤 통합 시험에서 기록한다.

## 2026-12-16 J1 및 UART 실사진

사용자 촬영, Windows 파일 시각 11:10 KST. 촬영 시각 자체와 PC 쪽 분리 순간은 미확인이다. e2cb046 이후 [실기기 시험](archive/20261216-usb-trial_KO.md)과 [U16 전원 대조](archive/20261216-lan9514_KO.md)를 함께 사용한다. WSL 개인 보존 e850-j1-photos-p7FJQZuW. 공개본은 기판 식별 스티커와 2차원 코드, EXIF를 제거한 뒤 별도 검토한다.

| 파일 | 크기(B) 및 SHA256 | 용도와 한계 |
|---|---|---|
| e850-j1.jpg | 3980259 / 922cf10a55262d1f29aa68b32ed685e46712db6b5683a0d51825a219513c9223 | REV2.0, 보드 쪽 J1, UART 배선·USB-A·U16 LAN9514, 전원과 부팅 스위치 위치. PC 쪽 케이블 상태와 U18 실장은 이 사진으로 확인하지 않는다. |
| e850-uart.jpg | 3505196 / b3a4486f65b731660bf4b1bd80adc25fefb51c227220659984dc677ccd77a86b | USB UART 변환기와 점퍼·신호선 구분. 사진만으로 I/O 전압을 보증하지 않는다. |

## 2026-12-16 13시 59분 KST — RAM DT와 Wi-Fi 자동 기동

9628a85에서 정상 재부팅한 뒤 USB가 인식되지 않는 상태로 유선 PC의 전용 SSH를 이용했다. [원격 측정](archive/20261216-wlan-thermal_KO.md) e850-wlan-gui-lnpg7lew.txt와 e850-wlan-gui-pzlxujih.txt가 뷰어 실행 전후, e850-wlan-xfce-y1r2c35z.png가 보드의 800×600 Xfce 가상 화면이다. WSL 원본 SHA256 69b6c6830eff26dbe81b51e48e5e9fd3331001906e26bf08da6bc0730b2f5edc, 19333 B, PNG CRC 확인. PC 뷰어는 다시 실행했다. 이 증거는 독립 POWER·뷰어 자동 복귀·카메라 화면의 합격 증거로 쓰지 않는다. 원본은 비공개다.

### 2026-12-16 15:42–15:51 KST — 1회 RESET 후 실제 USB와 SSH 관리 경로

27341cc 이후 [시각별 순서·파일별 SHA256 및 실행 코드](archive/20261216-reset-prep_KO.md). 사용자 e850-j1.jpg의 RESET SW3 위치와 실제 보드 설정을 대조했다. e850-ftdi-reset-17r5libt/session.log는 YMODEM과 부팅 순서, e850-reset-start-0i1a9fs6.kmsg 및 e850-reset-live-esrkuvgg.kmsg는 OTG 등록부터 연결까지의 시간과 오류 부재, e850-platform-obs-38980808daa1.json 및 e850-platform-obs-cf09da9bcdd9.json은 사용자 관리 콘솔과 자동 연결 증거다. 관리자 암호 화면은 촬영하지 않는다. GUI는 기존 앱 재연결 실측이며 새 외부 촬영은 없다. 영구 부팅 및 독립 POWER 증거와 구분한다.

2026-12-16 17:14 KST, d3164f3 [복구 화면과 종료 증거](archive/20261216-isp-trial_KO.md). e850-isp-xfce-vijsfvpa.png, Xvnc :90, 800×600, PNG CRC 확인. Windows SSH 및 VNC 재연결 뒤 보드 X11에서 저장한 화면이다. 설치 후 정상적인 Xfce 패널과 터미널 설명에 사용한다. e850-isp-close-x26qu3br.kmsg는 세 장치 조회 후 해제 검증에 사용한다.

## [OV5647 Xfce 표시](archive/20261216-ov-xfce_KO.md)

e850-ov-gui-w461butj/screen.png와 burst.raw, kernel.kmsg는 2026-12-16 17:27경 OV5647에서 Xfce까지 소프트웨어 색 변환 정지 화면 경로 증거다. 실시간 영상·ISP는 별도 검증하며 원본은 비공개 보관한다.

## 2026-12-16 기동·카메라 구성 변경

[보드에 반영한 76°C 공통 실험 기준](archive/20261216-thermal-policy_KO.md)과 [ISP의 분리 설치·출처·함수 시험](archive/20261216-isp-runtime_KO.md)을 적용 범위별로 구분한다. 기본·시험 부팅과 HDMI, Wi-Fi, 진단의 파일 변경 및 실온 조회를 확인했다. 다음 부팅의 동작은 미검증이다. 공식 DDK·RTA는 /opt/e850-isp-fw-85a9df0에 보관했다. OV5647 전용 세트파일 미확보로 ISP 출력은 미검증이다. 3AA 버전 조회 수정 모듈은 호스트 후보다.

## 2026-12-16 19:09 KST 자동 원격 연결과 패닉 기록

[실측과 코드](archive/20261216-isp-remaining_KO.md). a1d33d8 기반, 4796ad7d 일회 선택. 로그인 중인 Windows 대기 프로그램이 새 부팅 후 뷰어를 열었다. 자동 프로세스 부모와 연결 1개, 사용자 서비스와 PM은 9e9ad1373a4e·1edba023eec2로 대조했다. 복구 이전/이후 커널 원문은 WSL 비공개 e850-last-kmsg-thx3354c, e850-current-kmsg-w4fv9gun이다. 보고서에는 식별자를 제외한 호출 계층과 복구 시각을 쓴다. 독립 POWER 및 PC 신규 로그인, 장기 안정성은 별도다. [하드웨어 ISP 제외와 실시간 컬러의 증거](archive/20261216-isp-decision_KO.md)를 구분한다.

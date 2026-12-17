# E850-96 Bring-up: 최신 체크포인트

## 현재 재개 지점 (2026-12-17 15:59 KST)
- [ISP 실물 시험 준비](archive/20261217-isp-window_KO.md) 6aa7acc 네 슬롯에서 46쌍 48.98 fps, 24회 표시 중 픽셀 비교 예외로 조기 종료. 커널 신규 결함 0, CSI 63/63, ISP·MCS 61/61. X11 동기화 수정 후 실제 Xfce 시험 패턴 67장·표본 5장 통과. 다음은 ISP 192회다.
- [ISP ARM64 함수 시험](archive/20261217-isp-arm64_KO.md) 커널 두 모듈과 삼성 DDK 사이의 노출·게인 여섯 조회가 WSL에서 통과했다. 다음은 실물 시험 진입부와 모듈·펌웨어 격리 및 복구 준비다. 보드 ISP는 아직 미기동이다.
- [ISP 초기 보정 입력](archive/20261217-isp-from_KO.md) OV5647 ID 219의 커널 → DDK·RTA 등록 슬롯과 초기 보정 분기 모형 11건 일치. 다음은 초기 표 적용과 센서 제어 콜백 대조다. 실물 ISP 미기동.
- [ISP 입력과 제어 준비](archive/20261217-isp-prepare_KO.md) [보드 DMA 회수](archive/20261217-isp-dma_KO.md) 통과. 6e17c2ff…에서 COM12 root·FTDI 수신·Wi-Fi SSH·Xfce가 확인됐다. 다음은 4H5YC의 전면 보정 경로와 OV5647 식별값 대조다. 하드웨어 ISP 촬영 전이다.
- [독립 POWER 시험](archive/20261217-independent-power_KO.md) **독립 POWER → 유선 PC 자동 Xfce → 수동 OV5647 컬러 실시간 영상 및 GUI 정상 종료 실측 통과.** 사용자가 보드를 옮긴 뒤에도 움직이는 컬러 영상과 사진 촬영을 확인했다. 당시 a8de9c23…은 USB·UART 없이 DC와 센서로 운용했다. 두 아이콘 설치기 영구 적용 후 running, 실패 0, 41°C, NTP yes. 현행 GUI와 RAW를 보존하며 미검증 하드웨어 ISP 준비를 이어간다.
- 첫 DC 차단 때 RTC가 2022년으로 돌아가 Wi-Fi 인증서의 유효 기간 오류가 발생했다. 955086c에서 정상 종료 시각을 복원해 첫 독립 기동을 확인했다. 이후 systemd-timesyncd와 Asia/Seoul을 설정하고 다시 DC를 차단한 뒤 정상 인증과 시각 동기화를 확인했다.
- [현재 실습 절차](START_HERE_KO.md#원격-화면에서-파일-열기와-보드-종료). 두 아이콘 설치기 18ba3c3d…는 workspace를 먼저 준비한다. 사용자 인증은 Windows SSH 전용 창에서만 한다. 일반 계정 비대화식 관리자 권한은 없다. 실물 복구가 필요한 시험 전에 현물 상태부터 확인한다.
- [증거 목록](REPORT_EVIDENCE_KO.md). e850-dc-visible-kxbys9ze, e850-dc-released-sop2gncj.json, e850-dc-clock-72swixlo.json, e850-ui-result-qtd778c5는 WSL 비공개 보존. 사진은 사용자 보유로 파일 자체는 아직 확인하지 못했다. 이동 후 6e17c2ff…에서 수정한 아이콘 서비스 두 개의 자동 기동 확인. Windows 신규 로그인은 미실시다.
- 사용자 결정으로 Bluetooth·NPU·보드 Ethernet은 제외했다. DVS는 OV5647 후 완전 전원 격리, 부품 교체, 전용 구성으로 별도 확인한다. 실험 중단은 전 동작에서 76°C 이상이며 TMU·DVFS를 유지한다.
- [이전 인수인계 전문](https://github.com/khi103/e85096-linux-camera-bringup/blob/955086c3084fd87ff3eb73cc80df48d9e9d366f3/docs/HANDOFF_KO.md)과 [실험 이력](EXPERIMENT_LOG.md)에 과거 진단·후보·복구 과정을 보존했다.

## 현재 부팅과 복구

- [초기 온도·종료 판정](archive/20261216-early-ov_KO.md)과 3센서 부팅 실측에서 온도 9개를 FTDI와 SSH 양쪽에서 대조했다.
- [기존 소프트웨어 프리뷰](archive/20261216-cam-request_KO.md) CAM 650000→670000→650000, 137 DMA, 132 표시, 48°C. 새 부팅과 구분한다.
- [기본 부팅 전환 이력](archive/20261216-ov-fit-trial_KO.md)과 최신 실측을 구분한다. 이미 적용한 교환을 반복하지 않는다.
- PC 자동 실행기 5bbf2897…는 등록된 시작 바로가기로 1개 실행했다. 새 Windows 로그인 자동 시작 실측은 별도다.
- U-Boot 환경 01b99e84… 유지. /boot/e850-r3-tmu-trial에 30f86673…와 b6609ba6…, /boot/e850-early-b6609ba6에 30f86673…와 bf3c887b…, /boot/e850-ov-ready-30f86673에 ca0efc62…와 f58a2acd…가 있다.
- U-Boot 2026.01-dirty, Linux 5.10.157 vendor, Debian 12, eMMC p24 3GiB 설치(66/66 flash, 192/192 CRC readback).
- LDFW 설치 및 environment 복구, KASLR enabled, 이전 FMP_SECURITY/SMU/GPT 경고 미관측. 보조 GPT 7 sectors 복구 완료.

## 다음 실험과 ISP 근거

- WSL Ubuntu에서 [고정 광원 후보](archive/20261217-isp-fixed_KO.md)와 [단독 점유와 정리](archive/20261217-isp-owner_KO.md) 이후의 미해결 동작을 확인한다. 3AA·ISP·MCSC 호환 입력과 단독 실행 준비, 복구 경로 없이 장치를 열거나 펌웨어를 배치하지 않는다.
- 설치 앱 287b3bef…와 호스트 단독 점유 후보 19a53b67…를 구분한다. [ISP 시험 아이콘](archive/20261217-isp-icon_KO.md)은 과거 한 세션의 /run에만 있었다. 당시 안내 창을 실제 촬영 증거로 사용하지 않는다.
- 86b26e8 이후 [고정 광원과 중립 비교](archive/20261217-isp-fixed_KO.md)에서 기존 RAW 4장으로 밝기 상한 초과를 확인했다. 두 파일은 WSL 실험용이다. 실제 Xfce 앱의 RAW 색 변환은 CPU의 NumPy와 LUT를 사용한다. Mali-G52 OpenCL의 기존 연산 검증과 하드웨어 ISP 촬영은 별개다. 09cc3e40…와 d8ac4d82…의 WSL·QEMU 파서 통과. 실물 모듈의 보정 입력과 실측 광원, 복구가 가능한 시험 부팅 및 단독 감시를 확보하기 전에는 설치하지 않는다.
- a57afe9 이후 [OV5647 초기 색 보정 후보](archive/20261217-isp-sirc_KO.md)는 5E9 기반의 WSL 실험 파일이다. 65개 구역 중 색 행렬·감마 일부와 별도 MCSC를 변경했다. 다른 센서의 자동 노출·화이트 밸런스·렌즈 자료가 남아 있어 설치 목록에서 제외한다. 656956 B d63e2df1… WSL·ARM64 QEMU 파서 통과, ISP 미가동. [정적 행렬 검색](archive/20261217-isp-mapping_KO.md) 대신 DDK의 직렬화 경로를 추적했다. 다음은 AE·AWB 및 렌즈 적용 경로 검토다.
- e8bffde 이후 [ISP 기본값 시험](archive/20261217-isp-defaults_KO.md). 파일 생략은 MCSC 미선택으로 -EINVAL. MCSC만으로는 3AA 보정 호출이 없다. 공식 센서 간 단순 변환 4건 모두 원본과 불일치. N23 밝기 곡선 784 B는 프레임 제어용. e850-inactive-tonemap-9f4aov24 보존. 3AA·ISP 초기 입력 미확보, 보드 미적용.
- b114545 이후 [ISP 한 프레임 자동 종료·저장](archive/20261217-isp-observation_KO.md). WSL·QEMU에서 각각 2개 합성 입력과 15개 오류 통과. 실물 버퍼 한 개의 합성 NV12 460800 B 저장·회수 통과. e850-isp-save-vlkp8rdo.json 보존. WSL 화면 분석·기록 결합 완료. 실물 ISP 촬영·표시 미실시.
- 014c4c7 이후 [ISP 요청 제어](archive/20261217-ov5647-limits_KO.md). 커널·N23 제어 9개 일치. 수동 노출·WDR 5건이 대역 스트림 시작에 진입하던 문제 수정. 실물 DDK의 센서 AEC 연동 및 프레임별 제어는 초기 보정과 함께 확인해야 한다.
- ed0074f 이후 [OV5647 노출·게인](archive/20261217-ov5647-limits_KO.md). CIS c46d27f2…는 ec28ccb6…에 조회 6개를 추가한 비활성 후보. WSL·QEMU에서 24개 오값 재현 및 수정. 보드 RAM 대역과 실제 DT 네 모드 일치, fps 변조 4건 거부, 43°C. 기존 RAW 운용 유지.
- 3750563 이후 [OV5647 타이밍](archive/20261217-ov5647-timing_KO.md). VGA 58.333 MHz, 초기 노출 500줄. CIS ec28ccb6…와 별도 DTB df952b41…는 호스트 후보. 실기기 네 모드와 AEC 설정 대조 완료. e850-inactive-timing-qbkhww9t 보존. 현장 복구 가능 시 CIS 단독 효과부터 분리 측정한다.
- 9f910bc 이후 [한 프레임 통합](archive/20261217-isp-session_KO.md). S_INPUT·버퍼·센서 기동과 회수 구현. I0S 반환 길이 검사 수정 후 WSL·QEMU 각 95건 통과. f50805f 일반 계정 heap 접근 거부. COM12 할당과 SSH 계정 전달로 해결. 실제 버퍼 6개로 ARM64 시험 6건 통과. 44→44°C. 장치 호출은 대역이다. 352381e 이후 커널 소스 기반 입력 7개·버퍼 크기 5개 일치.
- 38e0514 이후 [OV5647 색 보정](archive/20261217-ov5647-color_KO.md). N23 정적 행렬의 내부 위치 미확정. 4e02058 이후 ctl.color 연결·RAW 4장 호스트 대조 완료. 7766d06 보드 ARM64 요청 3종 확인, ISP 절전 유지. 4bf4029 이후 제어 오류 반환 후보 2dcee40e… 증분 빌드 및 ABI 비교 통과. b1c118d 호스트에서 2개 프리뷰 블록과 3개 색온도의 요청 전달 6쌍·오류 차단 42건 통과. ecab02d 이후 기본 벤더 함수의 EEPROM·OTP 미사용 성공 반환과 버퍼 미변경을 WSL에서 재현했다.
- [ISP 개발 재개와 실행 기록](archive/20261216-isp-resume_KO.md). e1913d3 → 384ace7 제품 HAL·ABI 대조, 9951e18 I0S 큐 구현, 55aa01b 보드 ARM64 일반 메모리 실행, 9a088b2 세 DMA-BUF 할당·CPU 접근·회수 실측. 9bb8ebe 이후 M0P 전체 범위 처리 bac28447…는 WSL 시험과 교차 빌드. 9749502 이후 4H5YC·5E9 교차 조합 3종에서 선택표 불일치도 외부 형식 검사 통과. 호환성 및 실제 ISP 영상·큐 미검증.
- WSL Ubuntu에서 `python3 -I tools/boot-stabilization/e850-mcsc.py output.mcsc`로 972 B d4b27e5f… 출력 블록을 생성했다. 설치 금지. 다음 입력은 OV5647 센서·렌즈·VGA에 맞는 3AA/ISP 보정과 시나리오 매핑 또는 [공급처 생성 절차](archive/20261216-isp-tuning_KO.md)다. EEPROM·OTP 입력 또는 공식 생략 조건도 확인한다. 미확보 상태에서 펌웨어 활성화 금지. 현장 부재, 기존 아이콘과 연결 유지.
- f5d09de 이후 [ISP 항목 비교와 3AA 입력 수정](archive/20261216-isp-input_KO.md). OV5647의 OTF 입력 BGGR 및 DMA 높이 수정본 호스트 48건과 두 프로필 빌드·ABI 통과. WSL e850-inactive-3aa-v6gcmjce, OV fbe1f8d7…, DVS a35aaf0d… 미설치. 밝기 두 필드만으로 OV5647용 내부 데이터 생성은 불가하다. 호환 입력 확보 후 색 표적·실제 순번과 QoS를 확인한다. 현재 부팅 26466초에 TX 시간 초과·송신 오류 0, 드롭 3건, 실패 서비스 0. 기존 단절 원인은 미확정이다.
- dba1dce 이후 [ISP 파일 구조 재조립](archive/20261216-isp-pack_KO.md) 호스트 시험 통과. 공식 비교본 3개를 원본 내용으로 재조립하고 실제 파서로 확인했다. OV5647용 3AA/ISP 내부 데이터와 생성 규격은 여전히 필요하다. V3의 decrypt_flag를 임의 변경하지 않는다.
- 6d45fe1 이후 [설치 규칙 대조](EXPERIMENT_LOG.md). erd850 Android 13은 GM1SP·4H5YC·5E9에 대응한다. OV5647에 다른 파일명을 연결하는 근거가 없다. 참고 DT에 명시된 두 ISP 바이너리는 모두 미확보다. DVS의 Delta_10_2000FPS.txt는 센서 설정이며 예정된 이벤트 수집은 ISP 우회 경로다. OV5647 하드웨어 ISP용 초기 튜닝을 우선 확보한다.
- 실제 SSH에서 is_simmian 등록 확인. 일반 계정 읽기·쓰기 불가, is_tuning_json과 is_tuning_socket 미등록. 권한 변경이나 장치 열기 없이 확인했다. [Linaro 문의처](https://www.linaro.org/contact/)와 [공급처 사양](archive/20261216-isp-tuning_KO.md)을 연결했다. 문의 전송은 하지 않았다. erd850 릴리스 API 403은 미확인이다.
- 7069731 이후 [공식 HAL과 추가 배포본](archive/20261216-isp-obte_KO.md). universal3830의 후보 6개와 기존 Android 10 이미지에서 호환 입력을 찾지 못했다. N23의 튜닝 함수가 성공을 반환해도 실제 생성이 이뤄지지 않는다. OBTE 등록과 OV5647용 초기 튜닝 보유를 구분한다.
- 2d0222d 이후 [공개 OV5647 JSON](https://github.com/raspberrypi/libcamera/blob/670581c2f85fed5b4596bc19275748a7b8316579/src/ipa/rpi/vc4/data/ov5647.json)의 target은 bcm2835로 확인했다. Exynos 850용 setfile로 직접 사용할 수 없다. [실험 기록](EXPERIMENT_LOG.md)에 원본 해시와 취득·문의 경로를 남겼다.

## 그 밖의 잔여 문제와 재현 자료

- HDMI의 GPA2[4] 내부 풀다운 확인, 원인은 미확정. 변경 DT b37780f6…는 임시 비교용으로 보류한다. [EMS 표](archive/20261216-ems-opp.csv) 두 정책 24/24 OPP 대응. DTM 보정표가 없으므로 계수 이식 금지. 현장 복구 가능 전에는 기존 연결 유지.
- 35c8c87 이후 [SCSC 큐 수정](archive/20261216-fcq-hpd_KO.md). 재사용 큐의 유휴 표시 오류 재현·수정, ABI 대조 통과. WSL e850-fcq-pair-0_t1vhii의 모듈 55482c76…와 시작 프로그램 c233f9d9…는 한 쌍이다. 기존 실기기 04109247…와 07632eaf… 유지. 실제 송신 정체의 인과 및 개선 미검증. 현장 복구 가능 전까지 실물 교체 금지.
- bf8e6ae 이후 [독립 부팅 입력과 전송](archive/20261216-independent-boot_KO.md). VBUS 소스 보존 및 재빌드 11616 B 일치, RTC 3개 이미지 일치. 직전 패닉의 최초 손상 주체 미상. 저장소 광역 재탐색 금지. 아직 현장 부재.
- f2d6d67 이후 [원격 단절 대조](archive/20261216-wlan-watchdog_KO.md). 03:12:37 SSH 255, 화면 자동 복귀. 큐 71개 시간 초과 0, EAP 1회. 원인 미확정. [ISP 표 경로](archive/20261216-isp-layout_KO.md)와 [1296×972 모드 30 fps 수정](archive/20261216-ov5647-mode1_KO.md)은 호스트 시험만 통과했다. 현재 부팅에는 기존 46 fps 표기가 남는다. 비활성 WSL e850-inactive-mode1-seu8hbg6. 다음 입력은 동일 OV5647·렌즈용 setfile_ov5647.bin 또는 허용된 생성 규격 및 호환 DDK·RTA 근거다. 받은 뒤 WSL에서 sha256sum과 버전·모드·표 대조를 먼저 하고, 현재 구성과 일치하는 통합 후보로 실제 ISP 입력·출력, 프레임 번호와 전후 QoS를 확인한다. 타 센서 대체·무리한 장치 열기·단독 DT 교환 금지.
- bd1271f Windows 뷰어와 [Xfce](archive/20261216-xfce_KO.md) 실기기 적용 완료. [입력 증거](REPORT_EVIDENCE_KO.md) 보존. 동일 실행기에서 두 차례 정상 재부팅 후 자동 재접속 70.736초와 70.813초.
- **ISP 원본**. [공식 Linaro Android 13 두 라이브러리](archive/20261215-isp-source_KO.md) b15a82a9… 형식 대조, 5.10 카메라 원본 트리 일치. 기존 백업은 Android 10이다. 실기기 미적재. OV5647 ISP 튜닝 파일 미확보. 실제 학생 수정본의 경로와 메모리 초기화를 점검한다. 상태 보고 뒤에도 독립적인 구현을 이어간다.
- **ITMON 복구 사본**. [재포장](archive/20261215-itmon-fit_KO.md), [20개 파일 대조](archive/20261215-itmon-pair_KO.md). WSL /tmp/e850-itmon-pair-7bnqyoow/current 및 candidate 보존. CPUIdle은 cpuidle.off=1 유지.

## 기능별 검증 현황

필수 기능과 공통 의존성, 선택 장치를 구분한다. 이전 장치 목록과 실험 이력은 [실험 기록](EXPERIMENT_LOG.md) 및 8289f33에 보존했다. 배포 제한 및 안전 조건은 그대로 유지한다.

| 기능 | 확인 근거 | 남은 검증 | 상태 |
| --- | --- | --- | --- |
| EMS | provider·tables·scheduler 준비, policy_failed N, CPU 8개 | 장기 부하 안정성 | 기본 동작 통과 |
| TMU | LITTLE0·1·G3D 온도, step_wise 각 8개 연결 | EMS 표 24개 확인. DTM 보정표 없음, 임계 온도 강제 시험 안 함 | 온도 실측 통과 |
| CPUFreq/DVFS | schedutil 정책 2개·각 12개 OPP, PMIC 설정 변화 | 물리 전압은 미계측 | 제한 부하 전환 실측 통과 |
| CPU8 Debian·저장소 | CPU0–7, eMMC p24 ext4, 독립 기동과 정상 종료 | 장기간 안정성 | 실기기 통과 |
| USB·네트워크 | ACM, Wi-Fi·DHCP, Tailscale, 유선 PC SSH/SFTP·자동 GUI | 송신 큐 후보의 실효성, PC 로그인 직후 자동 대기 | 독립 기동과 제어 통과 |
| OV5647 | 독립 기동에서 RAW 19.33 fps, Xfce 앱 19.6 fps, 사용자 컬러 동영상 관측 | 장기 안정성 및 하드웨어 ISP 별도 | 소프트웨어 실시간 컬러 통과 |
| 카메라 DVFS | 650000 → 670000 → 650000 kHz, 35개 프리뷰 표본 | 주파수 보고값과 물리 계측 구분 | CAM 요청 및 복귀 실측 통과 |
| 하드웨어 ISP | [개발 재개](archive/20261216-isp-resume_KO.md) | 실제 DMA 6개·동기화·회수 통과, 영상은 합성. OV5647 초기 튜닝과 실기기 시험 필요 | 실영상 미검증 |
| HDMI | 브리지 115회 쓰기, 실물 RGB와 tty1 표시 | HPD 불일치 원인 미확정. GPA2[4] 풀다운 변경 후보는 실물 미적용 | 실물 출력 통과, 감지 미해결 |
| GPU | Mali-G52 OpenCL 3.0 벡터 256/256, CPU 대체 없이 정리 | 지속 부하와 렌더링은 별도 | 기본 연산 통과 |
| DVS | 전용 모듈과 DT 호스트 검증 | OV5647 완료 후 완전 전원 격리 및 센서 교체, 이벤트 수집 | 보류 |

[실습 가이드](START_HERE_KO.md), [배포 구성](RELEASE_COMPOSITION_KO.md), [스크립트 검증 규칙](SCRIPT_ENGINEERING_KO.md)을 사용한다. GitHub와 최종 보고서만으로 새 보드를 구축하는 시험이 남았다.

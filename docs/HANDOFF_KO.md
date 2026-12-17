# E850-96 Bring-up: 최신 체크포인트

## 현재 재개 지점 (2026-12-17 10:30 KST)
- 10:35 KST 현재 31208d08…의 장시간 로그 순환으로 기존 정상 전환 검사가 전원 요청 전에 멈췄다. 같은 부팅 저널·상주 감시 대조 1c6d369c…의 check만 먼저 수행한다.
- 사용자가 현장에 복귀했다. [독립 POWER 시험](archive/20261217-independent-power_KO.md)을 ISP 적용보다 먼저 진행한다. 현행 31208d08…에서 SSH·유휴·저장·열·Windows 자동 뷰어 조회. 기존 USB 동작을 보존하는 b6609ba6…를 우선 일회 기동할 준비다. 정상 종료 실측 전 케이블 분리 금지.
- 8f3b401 이후 [단독 점유·종료 감시](archive/20261217-isp-owner_KO.md)는 WSL 대역에서만 확인했다. 설치된 RAW 앱 287b3bef…를 유지하고 전용 ISP 서비스가 실측되기 전 두 아이콘을 함께 실행하지 않는다. 실물 preflight와 장치 준비 및 전용 생산자 미연결. 사용자 부재 중 새 부팅·펌웨어 적용 금지. 현장 복귀 후 복구 수단부터 확인한다.
- 86b26e8 이후 [고정 광원과 중립 비교](archive/20261217-isp-fixed_KO.md)에서 기존 RAW 4장으로 밝기 상한 초과를 확인했다. 두 파일은 WSL 실험용이다. 실제 Xfce 앱의 RAW 색 변환은 CPU의 NumPy와 LUT를 사용한다. Mali-G52 OpenCL의 기존 연산 검증과 하드웨어 ISP 촬영은 별개다. 09cc3e40…와 d8ac4d82…의 WSL·QEMU 파서 통과. 실물 모듈의 보정 입력과 실측 광원, 복구가 가능한 시험 부팅 및 단독 감시를 확보하기 전에는 설치하지 않는다.

- a57afe9 이후 [OV5647 초기 색 보정 후보](archive/20261217-isp-sirc_KO.md)는 5E9 기반의 WSL 실험 파일이다. 65개 구역 중 색 행렬·감마 일부와 별도 MCSC를 변경했다. 다른 센서의 자동 노출·화이트 밸런스·렌즈 자료가 남아 있어 설치 목록에서 제외한다. 656956 B d63e2df1… WSL·ARM64 QEMU 파서 통과, ISP 미가동. [정적 행렬 검색](archive/20261217-isp-mapping_KO.md) 대신 DDK의 직렬화 경로를 추적했다. 다음은 AE·AWB 및 렌즈 적용 경로 검토다.
- e8bffde 이후 [ISP 기본값 시험](archive/20261217-isp-defaults_KO.md). 파일 생략은 MCSC 미선택으로 -EINVAL. MCSC만으로는 3AA 보정 호출이 없다. 공식 센서 간 단순 변환 4건 모두 원본과 불일치. N23 밝기 곡선 784 B는 프레임 제어용. e850-inactive-tonemap-9f4aov24 보존. 3AA·ISP 초기 입력 미확보, 보드 미적용.
- 98764bd 이후 [Xfce ISP 시험 아이콘](archive/20261217-isp-icon_KO.md)을 현재 /run에만 추가했다. 실창 캡처와 종료 완료. Missing 3개, 서비스 Offline, ISP 촬영 0장. 기존 소프트웨어 아이콘 유지. 전용 생산자와 단독 점유·감시·종료를 연결하고 3AA·ISP 초기 보정을 검증하기 전 실물 기동 금지.

- b114545 이후 [ISP 한 프레임 자동 종료·저장](archive/20261217-isp-observation_KO.md). WSL·QEMU에서 각각 2개 합성 입력과 15개 오류 통과. 실물 버퍼 한 개의 합성 NV12 460800 B 저장·회수 통과. e850-isp-save-vlkp8rdo.json 보존. WSL 화면 분석·기록 결합 완료. 실물 ISP 촬영·표시 미실시.
- 014c4c7 이후 [ISP 요청 제어](archive/20261217-ov5647-limits_KO.md). 커널·N23 제어 9개 일치. 수동 노출·WDR 5건이 대역 스트림 시작에 진입하던 문제 수정. 실물 DDK의 센서 AEC 연동 및 프레임별 제어는 초기 보정과 함께 확인해야 한다.
- ed0074f 이후 [OV5647 노출·게인](archive/20261217-ov5647-limits_KO.md). CIS c46d27f2…는 ec28ccb6…에 조회 6개를 추가한 비활성 후보. WSL·QEMU에서 24개 오값 재현 및 수정. 보드 RAM 대역과 실제 DT 네 모드 일치, fps 변조 4건 거부, 43°C. 기존 RAW 운용 유지.
- 3750563 이후 [OV5647 타이밍](archive/20261217-ov5647-timing_KO.md). VGA 58.333 MHz, 초기 노출 500줄. CIS ec28ccb6…와 별도 DTB df952b41…는 호스트 후보. 실기기 네 모드와 AEC 설정 대조 완료. e850-inactive-timing-qbkhww9t 보존. 현장 복구 가능 시 CIS 단독 효과부터 분리 측정한다.
- 9f910bc 이후 [한 프레임 통합](archive/20261217-isp-session_KO.md). S_INPUT·버퍼·센서 기동과 회수 구현. I0S 반환 길이 검사 수정 후 WSL·QEMU 각 95건 통과. f50805f 일반 계정 heap 접근 거부. COM12 할당과 SSH 계정 전달로 해결. 실제 버퍼 6개로 ARM64 시험 6건 통과. 44→44°C. 장치 호출은 대역이다. 352381e 이후 커널 소스 기반 입력 7개·버퍼 크기 5개 일치.
- 38e0514 이후 [OV5647 색 보정](archive/20261217-ov5647-color_KO.md). N23 정적 행렬의 내부 위치 미확정. 4e02058 이후 ctl.color 연결·RAW 4장 호스트 대조 완료. 7766d06 보드 ARM64 요청 3종 확인, ISP 절전 유지. 4bf4029 이후 제어 오류 반환 후보 2dcee40e… 증분 빌드 및 ABI 비교 통과. b1c118d 호스트에서 2개 프리뷰 블록과 3개 색온도의 요청 전달 6쌍·오류 차단 42건 통과. ecab02d 이후 기본 벤더 함수의 EEPROM·OTP 미사용 성공 반환과 버퍼 미변경을 WSL에서 재현했다.
- [ISP 개발 재개와 실행 기록](archive/20261216-isp-resume_KO.md). e1913d3 → 384ace7 제품 HAL·ABI 대조, 9951e18 I0S 큐 구현, 55aa01b 보드 ARM64 일반 메모리 실행, 9a088b2 세 DMA-BUF 할당·CPU 접근·회수 실측. 9bb8ebe 이후 M0P 전체 범위 처리 bac28447…는 WSL 시험과 교차 빌드. 9749502 이후 4H5YC·5E9 교차 조합 3종에서 선택표 불일치도 외부 형식 검사 통과. 호환성 및 실제 ISP 영상·큐 미검증.
- WSL Ubuntu에서 `python3 -I tools/boot-stabilization/e850-mcsc.py output.mcsc`로 972 B d4b27e5f… 출력 블록을 생성했다. 설치 금지. 다음 입력은 OV5647 센서·렌즈·VGA에 맞는 3AA/ISP 보정과 시나리오 매핑 또는 [공급처 생성 절차](archive/20261216-isp-tuning_KO.md)다. EEPROM·OTP 입력 또는 공식 생략 조건도 확인한다. 미확보 상태에서 펌웨어 활성화 금지. 현장 부재, 기존 아이콘과 연결 유지.
- HDMI의 GPA2[4] 내부 풀다운 확인, 원인은 미확정. 변경 DT b37780f6…는 임시 비교용으로 보류한다. [EMS 표](archive/20261216-ems-opp.csv) 두 정책 24/24 OPP 대응. DTM 보정표가 없으므로 계수 이식 금지. 현장 복구 가능 전에는 기존 연결 유지.
- 35c8c87 이후 [SCSC 큐 수정](archive/20261216-fcq-hpd_KO.md). 재사용 큐의 유휴 표시 오류 재현·수정, ABI 대조 통과. WSL e850-fcq-pair-0_t1vhii의 모듈 55482c76…와 시작 프로그램 c233f9d9…는 한 쌍이다. 기존 실기기 04109247…와 07632eaf… 유지. 실제 송신 정체의 인과 및 개선 미검증. 현장 복구 가능 전까지 실물 교체 금지.
- bf8e6ae 이후 [독립 부팅 입력과 전송](archive/20261216-independent-boot_KO.md). VBUS 소스 보존 및 재빌드 11616 B 일치, RTC 3개 이미지 일치. 직전 패닉의 최초 손상 주체 미상. 저장소 광역 재탐색 금지. 아직 현장 부재.
- 67b6101 이후 [독립 기동 준비](archive/20261216-power-ready_KO.md). 기존 SSH로 9개 서비스 실제 의존성과 시작 시각 확인. PC 자동 대기는 SSH 연결 후 GUI 준비를 기다리도록 수정하고 실제 인증 조회 통과 후 5bbf2897… 설치·백업 확인. 현장 부재, 보드와 뷰어 유지.

- 774636e 이후 [USB2 PHY·열 관리·무선·HDMI](archive/20261216-phy-cooling_KO.md). 보드 31208d08…에서 ECT GEN 9/9 확인, 전력계수 표 없음. 냉각 장치 24개 연결, 메모리 송신 32 MiB 최대 1 MiB/s 일치. R38은 대역 수정 패치다. 현장 사용자 부재 중 전원 전환 금지.
- WSL e850-phy-ov-5bsi87eb의 20개 파일은 온도 변경과 USB PHY 9a4e5f1f…를 포함한다. initramfs 41a7ed22… CRC f78f9e8d. 보드에 먼저 배치한 b6609ba6…는 온도 변경만 포함한다. 두 버전의 CRC와 명세를 혼용하지 않는다.
- f6d624e 이후 [부팅 후보 실기기 배치](archive/20261216-ov-reserve_KO.md). 31208d08…에서 SSH와 COM12 사용. 과거 비활성 OV 모듈 2개를 XZ로 보존했다. WSL e850-early-pair-ct54k0_e에 대응하는 /boot/e850-early-b6609ba6에 20개를 저장하고 검증했다. 후보는 비활성이다. 256 MiB 제외 3244032 B. 기본과 복구본은 유지한다. 배치 재실행 금지.
- 다음은 사용자가 현장에서 복구 가능한 때 FTDI와 COM12, 유휴·열·저장·복구 상태를 확인한 뒤 일회 재부팅이다. 통합 후보 41a7ed22…는 기본 경로 검증과 RAM 전송 결합 대역 통과. 실제 FTDI에서는 대역을 실행하지 말고 실제 콘솔과 현재 저장본을 대조한 제어기로 RAM에만 전송한다. 온도 단독 대안은 [65개 명령 대역](archive/20261216-ov-reserve_KO.md)처럼 활성 커널과 새 별도 경로 DTB a9438ca7·initramfs 8a763079를 RAM으로 읽는다. 온도 단독 경로에서만 YMODEM 불필요. 같은 크기인 기존 f004e89e 응답을 거부했다. 실제 기동과 초기 G3D 표본은 미검증이다. 저장 환경 변경·강제 RESET 금지.
- 14f5cc0 이후 [초기 부팅·온도 검사·종료 판정](archive/20261216-early-ov_KO.md). 실제 기본 경로의 초기 core.sh에만 70°C·CPU 2개 검사가 남아 있다. Debian 앱은 76°C다. 새 3센서 76°C 후보 b6609ba6…의 실물 기동은 미실시다.
- 기본 경로 교환은 실제 초기 표본·부팅·서비스를 확인한 뒤다. 사용자 부재 중에는 정상 종료하지 않는다.
- d288fbb 이후 [CAM 주파수 요청](archive/20261216-cam-request_KO.md). 기본 부팅 31208d08… · 앱 287b3bef. CAM 650000→670000→650000, 137 DMA, 132 표시, 48°C 확인. R180 자동 실행기 교체 완료, 현재 구버전 세션 2 유지. 독립 POWER는 초기 검사 적용·실측 이후다.
- 5aadfea 이후 [파일 크기 변경 후 기동 조건](archive/20261216-ov-fit-trial_KO.md). 1784b5c 이후 새 기본 구성 31208d08… 자동 부팅과 Windows 자동 뷰어·SSH 원본 회수 통과. 20개 교환 완료, 재실행 금지. 현재 Wi-Fi, SSH, GUI 유지. 일반 부팅 후 카메라 갱신 결과는 위 항목을 따른다.
- 초기 검사 적용과 실측을 마친 뒤 독립 POWER 시험 직전에 유휴·열·저장·복구·FTDI 수신을 다시 확인한다. 지금은 동작 상태를 유지한다. 이전 1회 RESET 승인을 재사용하지 않는다. 종료 완료 전에 케이블 분리나 전원 조작을 안내하지 않는다.
- Windows 현재 로그인에 떠 있는 프로그램은 교체 전 버전의 마지막 세션이다. 독립 시험 시 기존 대기 프로그램 종료·잠금 해제 확인 뒤 신버전 대기 1개를 보장한다. 새 로그인 자동 시작 실측은 별도다. 기존 부팅 경로를 다시 교환하지 않는다. FTDI와 USB가 없을 때 재부팅 결과는 원격 SSH로 검증한다.
- 일반 부팅에서 U-Boot 저장 환경 SHA256 01b99e84… 유지. 기본 DT 30f86673…와 initramfs bf3c887b…는 /boot/e850-r3-tmu-trial에 있다. 직전 20개 복구본은 /boot/e850-ov-ready-30f86673이다. 이전 [커널 패닉 분석](archive/20261216-isp-remaining_KO.md)에서 포인터 손상의 최초 원인은 미상이다. 동일 대용량 탐색 금지.
- 19:06 사용자 변경. [OV5647 하드웨어 ISP 제외와 공학적 근거](archive/20261216-isp-decision_KO.md). 23:20 개발 재개 전의 이력이다. 센서·CSI·DMA·NumPy/LUT·Xfce 아이콘 경로를 유지한다.

## 이전 단계별 기록

현재 상태는 위 재개 지점과 아래 기능별 검증 현황을 따른다. 아래 과거 단계의 미완료 표시나 시험 명령을 현재 상태에 그대로 적용하지 않는다.

- 89303d3 이후 [아이콘과 카메라 서비스](archive/20261216-camera-service_KO.md). OV5647 소프트웨어 실시간 아이콘 설치·반복 실행·정리 통과. 45cd40f3… 시험 부팅에서 촬영 검증. 등록 후 복구 부팅에서 두 서비스 활성. CAM 전환·영구 적용·독립 POWER는 별도다.
- 3f6166b 이후 [OV5647 첫 프레임](archive/20261216-vga-start_KO.md). 6a44cc2 이후 45cd40f3…에서 VGA 25초 521 DMA, Xfce 512회 표시, 종료·PM 정상. 기존 Windows 수동 실행기가 자동 재접속. 아이콘 재실행 결과는 위 항목에 기록했다.
- 84aed1c 이후 [원격 바탕화면과 카메라](archive/20261216-live-desktop_KO.md). Windows 로그인 대기 설치, Xfce 첫 실측 222 DMA, 약 20.56 fps 표시. 다음 두 번은 첫 프레임에서 실패. 같은 조건 재시도 금지. VGA의 0x0100 시작 시점 수정 결과는 위 항목에 기록했다.
- 보드에 DC 전원과 센서만 연결하고 POWER를 한 번 누르면 Debian·Wi-Fi·SSH·Xfce가 기동하고, 로그인된 유선 실습 PC에서 인증 터널과 뷰어가 자동으로 열려 보드 바탕화면이 나타나야 한다. HDMI·USB·UART, PC 접속 명령 및 뷰어 수동 실행 없이 접속해야 한다. 카메라는 자동으로 켜지지 않는다. 원격 Xfce 바탕화면의 카메라 아이콘을 사용자가 누를 때만 실시간 컬러 프리뷰를 시작한다. 창을 닫으면 촬영을 종료하고 자원을 해제한다. 실제 원격 제어·파일 전송과 일시 단절 후 재접속도 확인한다. 최초 인증 설정은 별도다. 전체 동작은 미검증이다.
- 01995d6 이후 [하드웨어 ISP 입력 배치](archive/20261216-isp-runtime_KO.md). [공통 실험 기준](archive/20261216-thermal-policy_KO.md) 보드 6개 파일 76°C 적용. 공식 DDK·RTA 분리 설치 완료. 전용 setfile 미확보, 센서 교체 및 POWER 금지. 포크 7339eea1… 기반 NumPy/LUT 연속 Xfce 표시를 독립적으로 진행한다. 스냅숏 재시험 금지.
- e7d9697 이후 [Xfce 카메라와 ISP](archive/20261216-ov-xfce_KO.md). 실제 센서 스냅숏 표시. 공식 N23 튜너 활성 경로와 별도 setfile 명령은 생성 기능 없음. 프레임 ABI 일치. 현재 SS1의 경고 3쌍과 4장 DMA 시각을 대조했다.
- d3164f3 이후 [보드 적용](archive/20261216-isp-trial_KO.md). 정상 재부팅 1회 사용 완료, d654d922…에서 새 OV5647 모듈 실기동 및 QUERYCAP 3/3. Wi-Fi 인증·SSH·VNC·COM12 복구, HDMI 브리지 초기화. RAM 시험 상태 유지, 추가 재부팅·POWER 없음.
- [단일 OV5647 연결](archive/20261216-isp-front_KO.md) 시험 모듈 4225e64c…와 CIS 737f4e00…의 빌드 ID가 실행 중인 모듈과 일치한다. DT e925b82c…, RAM initramfs 2e12cdfa… 2768766 B. 전면 프로필 1666, CIS 결합 1955, vendor -22 재현 0. en_dvfs=1과 mode1 30은 설정값이다.
- Wi-Fi 초기 PHY 직후 56°C로 중단. 냉각 후 EAP·DHCP·원격 접속 복구. 최초 e850-wifi 실패 기록 유지. 6fb25c8e… 설치, .before-phy-30854ca3aada 백업. 다음 부팅에서 자동 연결 검증 필요. HDMI 시험용 RAM 설정으로 초기화 PASS, HPD false. 현재 e850-isp-boot-r4e7i08i, e850-isp-profile-vbysdjr6.txt, 커널 0–2444, 3개 close 0, Xfce e850-isp-xfce-vijsfvpa.png. 이전 [기동 전 검사](archive/20261216-isp-ready_KO.md) 참고.
- Debian의 활성 펌웨어 경로에는 세 입력이 없다. 두 라이브러리는 위 별도 경로에 있다. [DDK·RTA 원본](archive/20261215-isp-source_KO.md)과 [OV5647용 튜닝·보정 사양](archive/20261216-isp-tuning_KO.md)을 구분한다. 호환 입력을 확보하기 전에는 EOS를 보내지 않는다. 입력 확보 뒤 유한 프레임의 순번·색상·DVFS·정리·원격 표시를 검증한다. 독립 POWER는 마지막이다.

- 8289f33 이후 사용자 범위 변경. Bluetooth·NPU·보드 Ethernet은 프로젝트 구현과 최종 검증에서 제외한다. 기존 측정·출처·산출물은 보존한다. Wi-Fi와 유선 PC의 원격 연결, USB ACM 및 USB Host는 유지한다. 공유 드라이버나 허브를 임의로 제거하지 않는다. DVS는 OV5647 영상 검증을 마친 뒤 완전 전원 격리와 센서 교체를 거쳐 별도 프로필로 검증한다. 그전에는 DVS 시험을 보류한다.

- c157a68 이후 [복구 부팅 로그 판독](archive/20261216-reset-prep_KO.md). seq 0–2416에서 카메라 -11은 코어·센서 준비 전 28건, 준비 후 0건. OV5647 결합 1970. 별도 vendor DT -22, regdb 조회 및 ECT 전력계수 문제는 유지. ISP 데이터와 카메라 DVFS 실측은 여전히 필요하다.

- 27341cc 이후 [RESET 1회 및 실제 관리자 복구](archive/20261216-reset-prep_KO.md). 승인된 1회 사용 완료. 추가 전원 전환 금지. WSL e850-ftdi-reset-17r5libt, RAM 후보 41d7abe4… 2767853 B, CRC 217d1497. UART boot 및 실제 COM12 UID 0, configured high-speed. 커널 0–2416 연속, EP0 실패·재시도·ext4 오류 0. USB 초기화 순서 실기기 1회 통과. 이전 복구 부팅 해시 a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a.
- 이전 복구 부팅 e850-platform-obs-38980808daa1.json 및 e850-platform-obs-cf09da9bcdd9.json. Wi-Fi 자동 연결, 77개, 실패 서비스 0, 43/40/39°C. PC에서 키 기반 SSH, 기존 실행기로 뷰어와 터널 재연결. 사용자가 COM12에서 보드 전용 암호 설정, 일반 계정 상태 P와 SSH sudo UID 0 확인. 비밀 입력은 사용자 개인 콘솔에서만 한다. PuTTY가 COM12를 점유할 수 있다. 닫기 전에 상태를 확인하고 SSH를 기본으로 사용한다. FTDI는 U-Boot 복구용이고 Linux ttySAC0 로그인은 비활성이다.
- eMMC 기본 부팅 파일은 그대로다. RAM 후보를 저장본 위에 단순 복사하지 않는다. 환경의 0x2a2f38을 0x2a3bed와 혼용하지 않는다. 직전 45cd40f3… RAM 시험 길이는 0x2a4092다. 영구 적용은 미완료다. 독립 POWER 시험은 여전히 마지막이다. 기존 부팅 파일 3개는 e850-pre-recovery-ai2ce9e8.zip에 보존했다. 새 경로 전환 전에는 재부팅 시 원본으로 돌아간다.
- 과거 [복구 부팅의 온도 기준](archive/20261216-reset-prep_KO.md)은 76°C 공통 기준으로 대체했다.

- 02f29c2 이후 [NV12 출력 시험](archive/20261216-nv12-view_KO.md). e850-nv12-fp64iyt7.json에서 시작 조건 미충족, R145 적용 후 e850-nv12-uzdsvbmr.json에서 실제 보드 18프레임 처리, PC 배색 3개와 PNG 검증. 입력은 합성 NV12, 앱 임시 실행 후 정리. 센서·하드웨어 ISP·카메라 DVFS·실시간 속도 검증은 남았다.

- 5421799 이후 [ISP MCSC 출력 수정](archive/20261216-isp-mcsc-frame_KO.md) 비활성 e850-inactive-ov-mcsc-abew807d, OV fimc-is.ko 63389c39…, 모드 DT e925b82c…, CIS 737f4e00…. 호스트 31건 및 두 프로필 빌드·ABI 통과, 설치 전. DISABLE_SETFILE은 활성화하지 않는다. OV5647 전용 데이터·공식 생성 규격 중 하나를 확보해야 한다.

- **기준 보존**. 저장 DT ca0efc62…, initramfs f58a2acd…, U-Boot 환경 불변. 31347f05… 및 580035fc… DT는 미설치, RAM에서만 LDO24를 3.3 V vdd_lan으로 사용했다. WLAN 기동 파일은 ae18863c…로 변경, .before-thermal-6ce75c188649 원본 보존. 과거 부팅 식별자·고정 해시가 있는 명령을 새 부팅에 재실행하지 않는다.
- **USB Host 실측**. 11efaf7 기반 [f364a46ae03d](archive/20261216-usb-window_KO.md)에서 LAN9514 0424:9514와 내장 Ethernet USB 기능 0424:ec00 열거, Device와 COM12 복귀 통과. e850-usb-read-c5224kat.txt, e850-platform-obs-6a2bc95d50c8.json. 그때의 [LDO24 변경](archive/20261216-lan9514_KO.md) 이전에는 루트만 확인했다. Ethernet 통신·외부 포트 미검증. 300c:5801 미관측, LDO30과 5801_RSTn 변경 없음.
- 실측 원본은 WSL 비공개 보관, ChatGPT Library 미연결. [실험 기록](EXPERIMENT_LOG.md)에서 각 실행별 해시와 중단 과정 확인. 기존 PASS를 반복하지 않는다. 독립 POWER는 마지막이다.

- [OV5647 통합 후보](archive/20261216-ov-pair_KO.md) e850-inactive-ov-pair-lbx9kuo2. 활성 DT의 DVFS·ITMON 유지, 새 CIS에서 FIMC-IS 직접 심벌 5개와 커널 13개 일치. 보드 미설치. 호환 튜닝 및 DDK·RTA 제약 유지.

- f5d09de 이후 [ISP 항목 비교와 3AA 입력 수정](archive/20261216-isp-input_KO.md). OV5647의 OTF 입력 BGGR 및 DMA 높이 수정본 호스트 48건과 두 프로필 빌드·ABI 통과. WSL e850-inactive-3aa-v6gcmjce, OV fbe1f8d7…, DVS a35aaf0d… 미설치. 밝기 두 필드만으로 OV5647용 내부 데이터 생성은 불가하다. 호환 입력 확보 후 색 표적·실제 순번과 QoS를 확인한다. 현재 부팅 26466초에 TX 시간 초과·송신 오류 0, 드롭 3건, 실패 서비스 0. 기존 단절 원인은 미확정이다.

- dba1dce 이후 [ISP 파일 구조 재조립](archive/20261216-isp-pack_KO.md) 호스트 시험 통과. 공식 비교본 3개를 원본 내용으로 재조립하고 실제 파서로 확인했다. OV5647용 3AA/ISP 내부 데이터와 생성 규격은 여전히 필요하다. V3의 decrypt_flag를 임의 변경하지 않는다.

- 6d45fe1 이후 [설치 규칙 대조](EXPERIMENT_LOG.md). erd850 Android 13은 GM1SP·4H5YC·5E9에 대응한다. OV5647에 다른 파일명을 연결하는 근거가 없다. 참고 DT에 명시된 두 ISP 바이너리는 모두 미확보다. DVS의 Delta_10_2000FPS.txt는 센서 설정이며 예정된 이벤트 수집은 ISP 우회 경로다. OV5647 하드웨어 ISP용 초기 튜닝을 우선 확보한다.

- 실제 SSH에서 is_simmian 등록 확인. 일반 계정 읽기·쓰기 불가, is_tuning_json과 is_tuning_socket 미등록. 권한 변경이나 장치 열기 없이 확인했다. [Linaro 문의처](https://www.linaro.org/contact/)와 [공급처 사양](archive/20261216-isp-tuning_KO.md)을 연결했다. 문의 전송은 하지 않았다. erd850 릴리스 API 403은 미확인이다.

- 7069731 이후 [공식 HAL과 추가 배포본](archive/20261216-isp-obte_KO.md). universal3830의 후보 6개와 기존 Android 10 이미지에서 호환 입력을 찾지 못했다. N23의 튜닝 함수가 성공을 반환해도 실제 생성이 이뤄지지 않는다. OBTE 등록과 OV5647용 초기 튜닝 보유를 구분한다.

- 2d0222d 이후 [공개 OV5647 JSON](https://github.com/raspberrypi/libcamera/blob/670581c2f85fed5b4596bc19275748a7b8316579/src/ipa/rpi/vc4/data/ov5647.json)의 target은 bcm2835로 확인했다. Exynos 850용 setfile로 직접 사용할 수 없다. [실험 기록](EXPERIMENT_LOG.md)에 원본 해시와 취득·문의 경로를 남겼다.

- f62f6c9 이후 **이전 ISP 실험 이력**. [연결·튜닝 처리·공급처 확인 사양](archive/20261216-isp-tuning_KO.md). video130 → 14430000.exynos_is, 센서와 그룹 2 확인. 3AA·ISP, MCSC 및 보정 패치는 호스트 시험과 증분 빌드 통과. 최종 WSL e850-inactive-ispcal-ffs8lr3z의 OV da1e9560…, DVS 8cb42e3e… 모두 미설치다. ZIP 160개와 공식 이력에서도 OV5647 모듈·렌즈용 튜닝을 확보하지 못했다. 우선 지원 튜닝·보정 사양과 DDK·RTA 호환 근거를 대조한다. 현재 부팅에서 ISP 열기, 타 센서 파일 대체, DISABLE_SETFILE 사용 금지.

- 8458f9a [일반 부팅 적용 완료](archive/20261216-dm-ready_KO.md), 22500b0에 결과 보존. e850-itmon-boot-36d83e31d5 및 e850-tmu-status-ddf4e1fce615.json. 26/26, 77/77 Live, 42/40/39°C, DHCP 36.874초. 활성 DTB ca0efc62…, initramfs f58a2acd…, ACME b4e6430c…. **교환·설치·부하 재실행 금지**. /boot/e850-ports-test는 직전 OPP, e850-opp-test는 기존 ITMON, .next-itmon은 최초 구성. DM 6개는 부팅 불가. [보존본](RELEASE_COMPOSITION_KO.md)은 개인 WSL e850-verified-profiles-p3eagea8 및 e850-retired-dm-lrzaup_n.
- f2d6d67 이후 [원격 단절 대조](archive/20261216-wlan-watchdog_KO.md). 03:12:37 SSH 255, 화면 자동 복귀. 큐 71개 시간 초과 0, EAP 1회. 원인 미확정. [ISP 표 경로](archive/20261216-isp-layout_KO.md)와 [1296×972 모드 30 fps 수정](archive/20261216-ov5647-mode1_KO.md)은 호스트 시험만 통과했다. 현재 부팅에는 기존 46 fps 표기가 남는다. 비활성 WSL e850-inactive-mode1-seu8hbg6. 다음 입력은 동일 OV5647·렌즈용 setfile_ov5647.bin 또는 허용된 생성 규격 및 호환 DDK·RTA 근거다. 받은 뒤 WSL에서 sha256sum과 버전·모드·표 대조를 먼저 하고, 현재 구성과 일치하는 통합 후보로 실제 ISP 입력·출력, 프레임 번호와 전후 QoS를 확인한다. 타 센서 대체·무리한 장치 열기·단독 DT 교환 금지.
- cbce4f5 일회 시험과 복귀, 8458f9a 기본 부팅에서 CPU 초기 오류 3건과 포트 -22 두 건 해소 확인. CPU0·4 349·166회, 정책별 12/12, 표 밖 0. 전력 계수 모델 미제공, 초기 장치 준비 전 메시지 및 seq1248 dwmmc 지연 이력 유지.
- bd1271f Windows 뷰어와 [Xfce](archive/20261216-xfce_KO.md) 실기기 적용 완료. [입력 증거](REPORT_EVIDENCE_KO.md) 보존. 동일 실행기에서 두 차례 정상 재부팅 후 자동 재접속 70.736초와 70.813초.
- **독립 POWER는 마지막**. 상시 승인 적용. COM12와 FTDI 복구, 열 보호, 원본을 유지한다. 미해결 항목은 커널 패닉의 선행 원인, 카메라 동적 QoS, 영구 부팅 전환과 장기 안정성이다.
- 8178c81 e850-pair-stage-c53ec76c60 카메라 6개 파일은 비활성이다. [기존 카메라 표](archive/20261215-ov-dvfs-table_KO.md)의 170323 B 단독 후보에는 ITMON이 없다. 사용 금지.

- [SSH 일반 계정과 장치 12개](archive/20261215-camera-access_KO.md) 권한 확인. ISP 실행 전. 실제 부팅 폴더와 Image-r3 해시 확인. ITMON 후보와 현재 원본은 기존 I²C 수정 전의 CRC와 구별해야 한다.

- **ISP 원본**. [공식 Linaro Android 13 두 라이브러리](archive/20261215-isp-source_KO.md) b15a82a9… 형식 대조, 5.10 카메라 원본 트리 일치. 기존 백업은 Android 10이다. 실기기 미적재. OV5647 ISP 튜닝 파일 미확보. 실제 학생 수정본의 경로와 메모리 초기화를 점검한다. 상태 보고 뒤에도 독립적인 구현을 이어간다.

- **이력**. [첫 일회 시험](archive/20261215-itmon-live_KO.md), [복귀](archive/20261215-itmon-return_KO.md), [Wi-Fi 복구](archive/20261215-wlan-live_KO.md). 이후 942b73b에서 일반 부팅으로 바뀌었다. [Windows 복구 시험](archive/20261215-default-remote_KO.md)에서 255 모의 분기 통과, 실제 단절 시 원인 기록 추가.
- **카메라**. [ISP 입력·페이지 검사](archive/20261215-isp-bounds_KO.md)에 이어 /tmp/e850-isplayout-hex3GETR 두 프로필 빌드·ABI 및 슬롯 대역 64건 확인. 전체 기동·실제 촬영 검증 전이다. 미사용 포트 비활성화와 보드별 MIF 상한을 반영한 237개 속성은 기본 부팅에서 확인했다.

- **GUI 현재 구성**. Xtigervnc·Openbox·Xfce 패널·xfdesktop·Thunar. 터미널 단독은 과거 단계다. 이전 설치·입력 실험을 반복하지 않는다.

- **0936ac9 일반 부팅 적용 완료**. [실행 코드·구성·복구 경로](archive/20261215-platform-install_KO.md), [실험 기록](EXPERIMENT_LOG.md). WSL 비공개 e850-platform-boot-37abc00e55, e850-tmu-status-4a182ac29e5d.json. 첫 쓰기 전 중단 후 R87 적용, 파일 교환과 정상 재부팅 각 1회. 이전 제어기 및 0936ac9 설치 재실행 금지. 원본 /boot/e850-r3-tmu-trial/ov5647.before-i2c.dtb 유지, 새 ov5647.dtb 161412 B 6c888940…92d1. boot1 앞 128 KiB 동일.
- **실측**. I²C8 자식 7개, 메타데이터 경로·심벌·참조 정상, modalias 오류 0. OV5647 결합. e850-debug-kinfo.service enabled, 요청 1회, 두 장치 결합, 지연 0. 77/77 Live, systemd 실패 0, 온도 41/41/40°C enabled, ext4 오류 0. HDMI 123/123, 쓰기 115, HPD false. 물리 출력은 이번에 관측하지 않았다.
- **이전 일반 부팅의 원격 기록**. 20:30:06 수동 복구 실측은 [증거 목록](REPORT_EVIDENCE_KO.md)에 보존했다.
- **ITMON 복구 사본**. [재포장](archive/20261215-itmon-fit_KO.md), [20개 파일 대조](archive/20261215-itmon-pair_KO.md). WSL /tmp/e850-itmon-pair-7bnqyoow/current 및 candidate 보존. CPUIdle은 cpuidle.off=1 유지.
- 028df33 제한 촬영 2×4 RAW10 32–48 ms, 겹침 0건, shot mismatch 6건. 기존 촬영·온도 복구·60초 절전 비교 재실행 금지. 카메라 DVFS 잔여. 이더넷·Bluetooth·NPU 제외, DVS 보류. 기존 SFTP 성공과 HDMI 물리 출력 이력 보존.
- **카메라**. [시작 순서 수정](archive/20261215-ov-csi_KO.md) 실측에서 CSI 겹침 9→1, shot mismatch 6건. Lost start/end, DTP 및 DVFS 미선택은 이번 로그에 없다. 당시에는 제한 RAW10 및 소프트웨어 HDMI 컬러만 확인됐다. 새 모듈은 /opt/e850-ov-csi-test에 비활성 보존하며 기본 설치에 승격하지 않았다.
- **남은 작업**. 카메라 DVFS와 영구 적용은 [이전 ISP 보류](archive/20261216-isp-decision_KO.md)와 구분한다. DVS는 별도 프로필·센서 교체 전 완전 전원 격리와 승인 필요. [모듈별 남은 문제](archive/20261215-modules_KO.md)와 [I²C DT 후보](archive/20261215-host-evidence_KO.md) 참조.
- **안전**. COM12 ACM과 FTDI 복구 유지. 직접 POWER 조작이 필요 없는 프로젝트 작업은 2026-12-16 사용자 상시 승인 적용. 새 시험·정상 복귀·검증본 적용에 중복 질문 금지. 실제 보호 조건과 복구본 유지, 강제 언로드·saveenv·원시 MMC 쓰기 금지. [실험](EXPERIMENT_LOG.md), [증거](REPORT_EVIDENCE_KO.md), [신규 보드 절차](START_HERE_KO.md), [구성](RELEASE_COMPOSITION_KO.md).

## 기능별 검증 현황

필수 기능과 공통 의존성, 선택 장치를 구분한다. 이전 장치 목록과 실험 이력은 [실험 기록](EXPERIMENT_LOG.md) 및 8289f33에 보존했다. 배포 제한 및 안전 조건은 그대로 유지한다.

| 기능 | Evidence / blocker | 다음 조치 / acceptance | 상태 |
| --- | --- | --- | --- |
| EMS | STEP52 actual provider/tables/scheduler Y, policy_failed N, CPU8 Debian | Preserve exact candidate; sustained stability and thermal-dependent protection remain unverified | BASIC RUNTIME PASS |
| TMU | LITTLE0·1·G3D 온도, step_wise 각 8개 연결 | EMS 표 24개 확인. DTM 보정표 없음, 임계 온도 강제 시험 안 함 | 온도 실측 통과 |
| CPUFreq/DVFS | schedutil 정책 2개·각 12개 OPP, PMIC 설정 변화 | 물리 전압은 미계측 | 제한 부하 전환 실측 통과 |
| CPU8 Debian·저장소 | CPU0–7 및 eMMC 일반 부팅 확인 | 독립 POWER와 장기 안정성 | 일반 부팅 통과 |
| USB·네트워크 | ACM, Wi-Fi 인증·DHCP, VPN 및 PC SSH/SFTP/GUI 입력 | 송신 큐 패치 대역 통과. 실제 단절 개선, 독립 POWER 미검증 | 부분 확인 |
| OV5647 | 일반 부팅에서 137 DMA, Xfce 132회, 종료 및 대기 확인 | 독립 기동과 장기 안정성 | 실시간 소프트웨어 컬러 통과 |
| 카메라 DVFS | 650000 → 670000 → 650000 kHz, 35개 프리뷰 표본 | 주파수 보고값과 물리 계측 구분 | CAM 요청 및 복귀 실측 통과 |
| 하드웨어 ISP | [개발 재개](archive/20261216-isp-resume_KO.md) | 실제 버퍼 6개·한 프레임 모의 시험. OV5647 초기 튜닝과 실기기 시험 필요 | 실영상 미검증 |
| HDMI | 브리지 115회 쓰기, 실물 RGB와 tty1 표시 | HPD 불일치 원인 미확정. GPA2[4] 풀다운 변경 후보는 실물 미적용 | 실물 출력 통과, 감지 미해결 |
| GPU | Actual Mali-G52 OpenCL3.0 256/256 vector PASS, no CPU fallback, cleanup/thermal/log guards PASS | Preserve private runtime; no repeat; sustained/rendering benchmark not established | BASIC FUNCTIONAL PASS |
| DVS | 전용 모듈과 DT 호스트 검증 | OV5647 완료 후 완전 전원 격리 및 센서 교체, 이벤트 수집 | 보류 |

STEP49 design: separate EMS provider setup from publishing scheduler hooks; allow necessary provider dependencies without using uninitialized energy states; only enable policy-dependent hooks after valid policy tables and reviewed task/rq state; fail closed on initialization/OPP/partial-hook errors, no disabling thermal protection. A host-build candidate now implements the readiness design; runtime correctness remains unverified. STEP48 private ZIP and pinned reference were used for the integrated build candidate; see latest EXPERIMENT_LOG. Existing partial source selection is not exhaustive, firmware inventory/runtime probe still unverified. STEP51 offline preparation completed. STEP52 installation verified, resume actual trial under current state-based safety conditions; no automatic background work. No repeat build or transfer.

## 완료된 기반

- U-Boot 2026.01-dirty, Linux 5.10.157 vendor, Debian 12, eMMC p24 3GiB 설치(66/66 flash, 192/192 CRC readback).
- LDFW 설치 및 environment 복구, KASLR enabled, 이전 FMP_SECURITY/SMU/GPT 경고 미관측. 보조 GPT 7 sectors 복구 완료.
- r2 AUTOFS_FS=y kernel 및 144 matching modules, 42 early modules 생성/별도 설치/실기기 부팅. autofs4 이전 오류 해결, binfmt automount 활성.
- r2 default saveenv: redundant MMC 저장/재로드 OK. 이전 host parser의 redundant 문자열 누락으로 false negative였으나 실제 reset 자동부팅 및 이후 live runtime 성공. 물리 POWER 시험도 실제 완료. [실험 기록](EXPERIMENT_LOG.md), [실행 코드](../tools/boot-stabilization/README.md).

## 고정 환경/복구 참조

- Windows 11, WSL2 Ubuntu 24.04, USB ACM COM12 VID:PID 1d6b:0104, FTDI 0403:6001 ttyUSB0 115200 8N1 1.8V. 새 PC 실제 포트 확인.
- WSL ~/soc-project/linux510-vendor (3b6b9ca5103485746684be1921bc01c0c04c8420), ~/soc-project/linux510-out-base (OUT), ~/soc-project/u-boot (127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3), LLVM clang-r450784e. 교수님 LK reference ff875bb8fa31bfece6f6b1e937374761fea31170.
- r2: OUT/cleanup-kernel-ev_rcc3q, OUT/r2-candidate-n7hnhk4v. eMMC p24=U-Boot mmc 0:18(hex), bootdevpart=24(decimal), UUID 91c58707-3ba3-4eff-9441-f4288b5426e1, eMMC DP6DAB 122142720 sectors x512, p24 extent 0x88b010..0x747bfaf.
- /boot/Image-r2 46926148 B CRC c7fbcc92 SHA256 338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b; /boot/e850-storage-disabled.dtb 161412 B CRC 8c6182ea; /boot/initramfs-r2.cpio.gz 2336867 B CRC 97f70b02 SHA256 6111475ca702e8909217b459c28870de87581831aaab4ba242e659b0b166cf93. /lib/modules/5.10.157-debian-r2-g3b6b9ca51034-dirty. Original Image/identityfix and old modules retained.
- Saved r3 default: e850_kernel=/boot/Image-r3, e850_initrd=/boot/initramfs-r3.cpio.gz (2441492 B, CRC da3e801a), bootcmd initrd length 0x254114; bootargs removed only dummy_hcd.num=0, retain maxcpus=1 console=ram cpuidle.off=1 clk_ignore_unused e850.storage=boot. DTB unchanged, bootdev=mmc, bootdevnum=0, bootdevpart=24, 5s countdown, RAM 0x80000000/0x8c000000/0x8c300000, fdt_high/initrd_high=0x90000000. Old r2 early archive 2437822 B CRC b69cf007 SHA256 647a06150171801ac5368a98feafb3aee2bfe6d8f1b365cdb0938cbde4451742 retained. Full values in STEP38 actual log / script.
- Original metadata backups C:/Users/Public/e850-repair-v2-20261207-153039-E850_4c5e1dc286a4; pre-r2 saveenv 128KiB backup C:/Users/Public/e850-env-r2-20261208-115011-E850_88b3fd199cdd/boot1-env.bin SHA256 4bafd752e0ee4d521cbc6ec37e5845797011b0a2c2d09ef721e52eb9b9bf92cf. Pre-STEP34 backup also exists (see EXPERIMENT_LOG); post-STEP34 saved early-r2 environment raw backup captured during STEP38 (128 KiB, SHA256 cbbabd46b9e6cf0bbb63693230ec1a4ed0e7512c7a514ef305cb68783f7abfb6; local Public/e850-env-r2-20261208-174000-* exact path in log). Full eMMC recovery not established.
- Latest actual log and SHA see STEP47-I below; STEP38–45-C history in EXPERIMENT_LOG. Previous handoff versions retained in Git history.

## 과거 단계의 제한과 관측 기록

- STEP38 POWER 시험 중 첫 U-Boot 카운트다운 재시작 1회, 최종 자동부팅 PASS. 사용자 사후 설명: 짧게 POWER 입력 후 LED가 즉시 보이지 않아 약 5초간 다시 누름. 재시작과 정황 일치하나 실제 reset cause/첫 시도 신뢰성 미확정(STEP40 reset attribute empty). 다음 승인된 POWER 시험에서 버튼 1회 짧게 입력 후 UART 관찰, LED만 보고 반복/장시간 입력 금지. 별도 PMIC/watchdog 수정 및 불필요한 POWER/saveenv 재시험 금지.
- RTC/time-before-build and journald warnings absent in recent captures; r3 regdb/dummy UDC warning gates PASS. Remaining initial console, Linux hwrng none, vendor DT/probe/module signature, CPU idle/hotplug and saved 1-CPU default constraints. Real cause and function verification, not log suppression. No blind SMC/voltage/clock changes.
- STEP44 eight-core RAM boot PASS across both clusters; physical MPIDRs 0/100/200/300/10000/10100/10200/10300 hex, CPU0–7 affinity and IPI snapshots PASS. STEP45-B diagnosis PASS: all three thermal zones disabled/EINVAL, Exynos thermal/ACME modules absent from RAM but staged, workload NOT RUN. STEP45-C resume PASS: 42+1 inventory, three live providers registered/unbound, actual LITTLE1 hotplug DT 91/96 C, all five module dependencies/hashes and local bundle verified. STEP46 actual RAM stage PASS (archive and three .ko size/SHA, no load); STEP47-A source collection PASS; STEP47-B QoS load/bind PASS; STEP47-C host preflight/candidate dry-run PASS; STEP47-D combined AMU/EMS live prerequisite audit PASS; STEP47-E isolated host build/ABI PASS; STEP47-F exact candidate RAM staging PASS, ECT AP Thermal unavailable; STEP47-G audit PASS, ECT timing and late-init risks; STEP47-H ECT header/late-init evidence PASS; STEP47-I reader host build/index dry-run PASS; STEP48 integrated source/dependency and reader runtime metadata PASS; STEP49 coordinated host build PASS; STEP50 module/DT and STEP51 offline kit HOST PASS; STEP52 installation PASS, post-install verifier STOP, resume next; sustained stress, thermal management, hotplug and multicore Debian not yet verified; console exact errno/probe cause unresolved. GPU Mali-G52 MP1 hardware present, previous pd-g3d on at boot, Mali driver absent from last RAM module inventory, acceleration unverified. GPU read-only inventory during resume; no probe. HDMI service disabled/no framebuffer, OV5647 client only/no driver or video/media nodes; DPU dry-run PASS, actual activation not tested. Full-platform objective fixed; independent safe camera validation only after actual prerequisites and approval, then separate DVS configuration. USB disconnected boot, full restore and independent reproduction still unverified.
- STEP48 completed; preserve loaded reader, completed STEP46 RAM stage and STEP47-B QoS; original and mask-only EMS load HOLD, no TMU load before coordinated readiness review; no workload until valid thermal readiness; no unapproved writes/reboot, destructive command or risky driver probe. Preserve working boot fallback. Reproduction: [START_HERE_KO.md](START_HERE_KO.md), source/config and manifest capture with access/license review, full untracked source/provenance and clean host/board test pending. Never upload private keys or raw firmware/logs by default.

# E850-96 Bring-up: 최신 체크포인트

## 현재 재개 지점 (2026-12-16 00:29 KST)

- 3606a96 원격 Windows에서 파일 관리자 실행과 실제 Thunar 표시 확인. [ITMON+ACME+카메라 표](archive/20261216-opp-dvfs_KO.md) /tmp/e850-opp-dvfs-gfz3teqo/candidate. 호스트 크기·내용 검증 통과. 새 시험 승인·복구 조건 전 보드 미변경.

- 84c4489 e850-panel-c2bcd389cf 기존 PID 보존, 실제 Xfce 표시와 enabled active. --enable-panel 반복 금지. Thunar 실행 확인. [ACME 후보](archive/20261216-cpu-rail_KO.md) /tmp/e850-acme-cyAiBUTv/exynos_acme.ko 54794262… 호스트 시험만 완료. 동작 중 교체 금지.

- cc9a8cc e850-xfce-853d59e47f 49개 설치 완료. 남은 루트 공간 361103360 B. --install-xfce 반복 금지. [원격 창 실측](archive/20261216-xfce_KO.md)과 서비스 연동을 진행한다.

- 2158826 [CPU 156개 표본](archive/20261216-cpu-rail_KO.md) e850-cpu-rail-1cd14ef7a3. R105 해결. CPU0 부하 140회 전환, CPU4 부하 정책 4 통계 미반영. 기존 부하 반복 금지. [GUI용 49개 패키지](archive/20261216-xfce_KO.md) 확정. PAM 유지, 오프라인 설치·실제 화면 미검증.

- **POWER 최종 단계 보류**. a1cd052의 다음 물리 단계 지시는 사용자 지시로 철회했다. 현재 연결과 부팅을 유지한다. CPU 두 정책의 전환과 TMU, GUI 및 재접속, ISP·카메라 DVFS·실시간 컬러와 시험 가능한 잔여 오류를 먼저 처리한다. 기존 종료 경로 실행 금지.
- f929e06 Windows 80e5db0a… 적용. 전용 바로가기 입력 확인, 자연 단절 후 복귀 미검증. COM12와 WSL ttyUSB0 인식 확인. 현재 부팅 SHA 접두부 a4c3627165704646.

- 942b73b [ITMON 일반 부팅 적용 완료](archive/20261215-itmon-activation_KO.md). e850-itmon-boot-b4f5248025. ITMON_DEFAULT_BOOT_AND_ENV_PASS, 활성 2dec5959…와 ffdfc0a2…, .next-itmon에 원본 6c888940…와 43f55b3e… 보존. UART 수신만으로 정상 부팅, IRQ 2개와 131072 B 환경 일치. 재교환 및 이전 부팅·복구 인자 실행 금지. Windows 149dbea8… 자동 복귀 실패, VPN·SSH·데스크톱 서비스 정상. 자동 복귀 수정과 카메라 시험을 이어간다.
- 8178c81 e850-pair-stage-c53ec76c60. PAIR_INACTIVE_VERIFIED 20+6. 재전송 금지. 카메라 시험본은 비활성이다.

- [원본·후보 UART 복구 경로](archive/20261215-itmon-recovery_KO.md) 52개 명령과 두 조합 및 반례 19건은 모의 검증이다. 일반 부팅 적용 이후 .next-itmon은 원본이다. [배치 이력](archive/20261215-pair-stage_KO.md)과 [통합 후보](archive/20261215-integration_KO.md)는 이전 상태다.
- [카메라 DVFS](archive/20261215-ov-dvfs-table_KO.md). 기존 170323 B 단독 후보에는 ITMON이 없다. /tmp/e850-camera-itmon-fynf0s6b/ov5647-itmon-dvfs.dtb 169975 B에 ITMON과 카메라 표를 함께 보존. 일반 부팅 제한 161412 B 초과. 호스트 검증만 완료. 기본 DTB 덮어쓰기 금지.

- [SSH 일반 계정과 장치 12개](archive/20261215-camera-access_KO.md) 권한 확인. ISP 실행 전. 실제 부팅 폴더와 Image-r3 해시 확인. ITMON 후보와 현재 원본은 기존 I²C 수정 전의 CRC와 구별해야 한다.

- **ISP 원본**. [공식 Linaro Android 13 두 라이브러리](archive/20261215-isp-source_KO.md) b15a82a9… 형식 대조, 5.10 카메라 원본 트리 일치. 기존 백업은 Android 10이다. 실기기 미적재. OV5647 ISP 튜닝 파일 미확보. 실제 학생 수정본의 경로와 메모리 초기화를 점검한다. 상태 보고 뒤에도 독립적인 구현을 이어간다.

- **이력**. [첫 일회 시험](archive/20261215-itmon-live_KO.md), [복귀](archive/20261215-itmon-return_KO.md), [Wi-Fi 복구](archive/20261215-wlan-live_KO.md). 이후 942b73b에서 일반 부팅으로 바뀌었다. [Windows 복구 시험](archive/20261215-default-remote_KO.md)에서 255 모의 분기 통과, 실제 단절 시 원인 기록 추가.
- **카메라**. [ISP 입력·페이지 검사](archive/20261215-isp-bounds_KO.md) /tmp/e850-ispbound-WUZKSOfA는 /tmp/e850-dvguard-MtyOCdu8의 DVFS 보정을 포함한다. 두 구성 빌드·ABI 및 모의 26건 통과. 실기기 미적용. 메모리 할당은 모듈 결합 때도 사용하므로 검증된 복구 경로를 보존한다. 미사용 포트와 MIF 변경은 별도 후보다.

- **GUI 상태**. 같은 부팅의 전용 SSH로 Xtigervnc·Openbox·xterm 각 1개 확인. 현재 E850 $ 터미널만 자동 실행된다. [실기기 APT 모의 계산](EXPERIMENT_LOG.md)에서 Openbox를 유지하고 xfdesktop4·xfce4-panel·thunar 추가 시 50개, 약 90 MiB, 제거·업그레이드 0개다. 설치하지 않았다. 이후 전용 세션의 D-Bus·파일 권한과 기존 원격 복구 경로를 유지하고 실제 바탕화면·앱 실행·재접속으로 판정한다.

- **0936ac9 일반 부팅 적용 완료**. [실행 코드·구성·복구 경로](archive/20261215-platform-install_KO.md), [실험 기록](EXPERIMENT_LOG.md). WSL 비공개 e850-platform-boot-37abc00e55, e850-tmu-status-4a182ac29e5d.json. 첫 쓰기 전 중단 후 R87 적용, 파일 교환과 정상 재부팅 각 1회. 이전 제어기 및 0936ac9 설치 재실행 금지. 원본 /boot/e850-r3-tmu-trial/ov5647.before-i2c.dtb 유지, 새 ov5647.dtb 161412 B 6c888940…92d1. boot1 앞 128 KiB 동일.
- **실측**. I²C8 자식 7개, 메타데이터 경로·심벌·참조 정상, modalias 오류 0. OV5647 결합. e850-debug-kinfo.service enabled, 요청 1회, 두 장치 결합, 지연 0. 77/77 Live, systemd 실패 0, 온도 41/41/40°C enabled, ext4 오류 0. HDMI 123/123, 쓰기 115, HPD false. 물리 출력은 이번에 관측하지 않았다.
- **이전 일반 부팅의 원격 기록**. 20:30:06 수동 복구 실측은 [증거 목록](REPORT_EVIDENCE_KO.md)에 보존했다.
- **ITMON 복구 사본**. [재포장](archive/20261215-itmon-fit_KO.md), [20개 파일 대조](archive/20261215-itmon-pair_KO.md). WSL /tmp/e850-itmon-pair-7bnqyoow/current 및 candidate 보존. CPUIdle은 cpuidle.off=1 유지.
- 028df33 제한 촬영 2×4 RAW10 32–48 ms, 겹침 0건, shot mismatch 6건. 기존 촬영·온도 복구·60초 절전 비교 재실행 금지. ISP·카메라 DVFS 잔여. 이더넷·DVS·NPU 제외. 기존 SFTP 성공과 HDMI 물리 출력 이력 보존.
- **카메라**. [시작 순서 수정](archive/20261215-ov-csi_KO.md) 실측에서 CSI 겹침 9→1, shot mismatch 6건. Lost start/end, DTP 및 DVFS 미선택은 이번 로그에 없다. 제한 RAW10 및 과거 소프트웨어 HDMI 컬러만 확인됐다. 새 모듈은 /opt/e850-ov-csi-test에 비활성 보존하며 기본 설치에 승격하지 않았다.
- **남은 작업**. [ISP 로더](archive/20261215-isp-setfile_KO.md)의 호환 DDK·RTA 및 OV5647 전용 튜닝 입력과 실제 ISP 출력·카메라 DVFS는 여전히 필요하다. DVS는 별도 프로필·센서 교체 전 완전 전원 격리와 승인 필요. [모듈별 남은 문제](archive/20261215-modules_KO.md)와 [I²C DT 후보](archive/20261215-host-evidence_KO.md) 참조.
- **안전**. COM12 ACM 및 FTDI 복구 연결 유지. 새 시험 부팅·영구 적용·전원/케이블 조작은 기존 승인 재사용 금지. 강제 언로드·saveenv·MMC 쓰기 금지. [실험](EXPERIMENT_LOG.md), [증거](REPORT_EVIDENCE_KO.md), [신규 보드 절차](START_HERE_KO.md), [구성](RELEASE_COMPOSITION_KO.md). 과거 기록의 다음 단계는 현재 실행 지시가 아니다.

## 통합 Blocker/Fix Matrix (STEP48)

NPU 활용 검토 (사용자 요청): SPR5801S1(U18)는 단순 불필요 장치로 제외하지 않는다. 기존 USB Host/Ethernet 통합 검증에 실제 실장/USB enumeration 확인을 포함(동일 GTI SPR5801S의 타 보드 SDK 문서상 VID:PID 300c:5801). Firefly GTI SDK 문서에 Linux aarch64 및 USB userspace 접근 사례 존재; E850-96에서 실제 호환성/SDK 접근 권한/모델 지원은 미확인. OV5647/DVS 캡처와 CPU baseline 확보 후, 지원 시 CNN inference offload와 CPU 대비 latency/throughput/power 비교를 프로젝트 활용 목표로 포함. GRU 등 모든 연산이 NPU에서 지원된다고 가정하지 않음. 새 독립 실험, 무조건적인 커널 드라이버 개발, 펌웨어/SDK 임의 설치나 현재 STEP49 변경 금지. 미실장/지원 불가 시 근거 기록, 기존 필수 기능 완료를 막지 않음.

**필수 기능/의존성 기준 (사용자 확정):** 교수님 제공 과제/강의자료와 pinned reference 및 실제 모듈 의존성으로 REQUIRED FUNCTION / REQUIRED DEPENDENCY / NOT REQUIRED 또는 NOT ESTABLISHED 구분. 불필요한 모듈은 비활성 유지. Audio/microSD/MFC/GDC/scaler/NPU 등은 실제 필요성이 확인될 때만 작업; 기존 합의된 주요 기능은 유지. 전체 하드웨어 목록은 자동 활성화 목록이 아님. 통합 실행 프로그램 내부 검증 및 안전 STOP 사용. NPU evidence: WinLink Hardware User Manual v1.12 p.6 lists GTI NPU U18, official 96Boards product description includes NPU, and official schematic sheet 16 identifies SPR5801S / U18 (SPR5801S1). This is a separate board-design component, not proof of a populated/usable NPU on the student's physical board. NPU is an explicit conditional project acceleration opportunity; include non-invasive enumeration in the USB host acceptance batch, and assess SDK/model compatibility before any separate activation. Course source lookup in this turn did not retrieve the original lecture HTML; do not claim complete course review.

**보드 전체 inventory (official manual + actual STEP48):** S612 Wi-Fi/BT, LAN9514 Ethernet, USB-A×2/Micro-B, microSD, audio/ASoC, MFC/ISP/GDC/scaler, expansion I/O, PMIC/RTC/watchdog/LED/buttons. Actual CONFIG_USB_USBNET=y, CONFIG_USB_NET_SMSC95XX not set → review/enable SMSC95XX in next coordinated candidate; no standalone build or interruption of STEP49. USB host/device mutually exclusive per manual; host/Ethernet mode gate needs independent UART/recovery. GTI NPU U18 listed in official design; student board population/driver/SDK not established; conditional acceleration goal above. Integrate only project-required hardware and dependencies into the same peripheral test batch, not a new serial audit. See EXPERIMENT_LOG.

**주변장치 acceptance 명확화:** STEP49 이후 기존 주변장치 통합 검증 범위에 실제 실장/지원되는 Wi-Fi(AP scan/connect/IP/data), Bluetooth(controller/discovery/pairing/data), USB Host(물리 포트별 enumeration/data) 및 USB Device(ACM/지원 Gadget)를 명시적으로 포함. RTC, GPIO/I2C/SPI/UART, watchdog/PMIC는 실제 지원 및 기존 증거에 따라 필요한 기능/안전 검증을 포함하되, 임의의 미지원 기능이나 별도 연구 목표를 추가하지 않는다. 기존 PASS 재시험은 상태/의존성 변경 또는 최종 통합 재현에 필요할 때만 수행. 한 주변장치 통합 검증으로 묶고, STEP49 host build preserved; STEP50 host prep only, runtime gates unchanged. 모두 실측 PASS와 미지원/미실장/미검증을 구분한다.

| 기능 | Evidence / blocker | 다음 조치 / acceptance | 상태 |
| --- | --- | --- | --- |
| EMS | STEP52 actual provider/tables/scheduler Y, policy_failed N, CPU8 Debian | Preserve exact candidate; sustained stability and thermal-dependent protection remain unverified | BASIC RUNTIME PASS |
| Thermal | Actual STEP57 NUM_PROBE=3, valid raw/core/trip and plausible temperature; recovery 40/37/35 C enabled | Preserve corrected kit; calibrated protection and sustained workload not verified | MEASUREMENT RUNTIME PASS; protection pending |
| CPUFreq/DVFS | Two schedutil policies actual; software-reported frequency changes; physical voltage/clock not verified | Verify genuine transitions and thermal constraints after temperature validity | PARTIAL RUNTIME PASS |
| CPU8 Debian/storage | STEP52 systemd CPU0-7, eight affinity checks, p24 temporary 1 MiB R/W PASS | Preserve live trial; final independent POWER default promotion and stability not verified | TRIAL PASS |
| USB/network | ACM, Wi-Fi 인증·DHCP, VPN 및 PC SSH/SFTP/GUI 입력 실측 | 독립 POWER·재연결 및 USB Host | 부분 확인 |
| OV5647 | 수정 후보 2×4 RAW 성공, 기본 구성에서 HDMI 유한 컬러, 이후 CSI 첫 프레임 실패 | CSI 시작 타이밍·연속 수신·GUI | 연속 동작 보류 |
| 하드웨어 ISP | fimc_is 적재, 전용 세트파일 미확보 | DDK·RTA 호환성, 실제 ISP 처리 출력 및 카메라 DVFS 확인 | 필수 미통과 |
| HDMI | Actual 115 bridge writes, RGB monitor output and tty1 login observed | Autonomous startup integration, HPD discrepancy and R38 snapshot check pending; no repeat passed pattern | BASIC PHYSICAL VIDEO PASS; full gate STOP |
| GPU | Actual Mali-G52 OpenCL3.0 256/256 vector PASS, no CPU fallback, cleanup/thermal/log guards PASS | Preserve private runtime; no repeat; sustained/rendering benchmark not established | BASIC FUNCTIONAL PASS |
| DVS | is_cis_s5krc1s missing from actual graph; reference CN4 overlay exclusive with OV5647 | DVS modules/DT HOST PASS, approved sensor swap/event capture | HOST PASS; runtime HOLD |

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

## 잔여 목표 및 제한

- STEP38 POWER 시험 중 첫 U-Boot 카운트다운 재시작 1회, 최종 자동부팅 PASS. 사용자 사후 설명: 짧게 POWER 입력 후 LED가 즉시 보이지 않아 약 5초간 다시 누름. 재시작과 정황 일치하나 실제 reset cause/첫 시도 신뢰성 미확정(STEP40 reset attribute empty). 다음 승인된 POWER 시험에서 버튼 1회 짧게 입력 후 UART 관찰, LED만 보고 반복/장시간 입력 금지. 별도 PMIC/watchdog 수정 및 불필요한 POWER/saveenv 재시험 금지.
- RTC/time-before-build and journald warnings absent in recent captures; r3 regdb/dummy UDC warning gates PASS. Remaining initial console, Linux hwrng none, vendor DT/probe/module signature, CPU idle/hotplug and saved 1-CPU default constraints. Real cause and function verification, not log suppression. No blind SMC/voltage/clock changes.
- STEP44 eight-core RAM boot PASS across both clusters; physical MPIDRs 0/100/200/300/10000/10100/10200/10300 hex, CPU0–7 affinity and IPI snapshots PASS. STEP45-B diagnosis PASS: all three thermal zones disabled/EINVAL, Exynos thermal/ACME modules absent from RAM but staged, workload NOT RUN. STEP45-C resume PASS: 42+1 inventory, three live providers registered/unbound, actual LITTLE1 hotplug DT 91/96 C, all five module dependencies/hashes and local bundle verified. STEP46 actual RAM stage PASS (archive and three .ko size/SHA, no load); STEP47-A source collection PASS; STEP47-B QoS load/bind PASS; STEP47-C host preflight/candidate dry-run PASS; STEP47-D combined AMU/EMS live prerequisite audit PASS; STEP47-E isolated host build/ABI PASS; STEP47-F exact candidate RAM staging PASS, ECT AP Thermal unavailable; STEP47-G audit PASS, ECT timing and late-init risks; STEP47-H ECT header/late-init evidence PASS; STEP47-I reader host build/index dry-run PASS; STEP48 integrated source/dependency and reader runtime metadata PASS; STEP49 coordinated host build PASS; STEP50 module/DT and STEP51 offline kit HOST PASS; STEP52 installation PASS, post-install verifier STOP, resume next; sustained stress, thermal management, hotplug and multicore Debian not yet verified; console exact errno/probe cause unresolved. GPU Mali-G52 MP1 hardware present, previous pd-g3d on at boot, Mali driver absent from last RAM module inventory, acceleration unverified. GPU read-only inventory during resume; no probe. HDMI service disabled/no framebuffer, OV5647 client only/no driver or video/media nodes; DPU dry-run PASS, actual activation not tested. Full-platform objective fixed; independent safe camera validation only after actual prerequisites and approval, then separate DVS configuration. USB disconnected boot, full restore and independent reproduction still unverified.
- STEP48 completed; preserve loaded reader, completed STEP46 RAM stage and STEP47-B QoS; original and mask-only EMS load HOLD, no TMU load before coordinated readiness review; no workload until valid thermal readiness; no unapproved writes/reboot, destructive command or risky driver probe. Preserve working boot fallback. Reproduction: [START_HERE_KO.md](START_HERE_KO.md), source/config and manifest capture with access/license review, full untracked source/provenance and clean host/board test pending. Never upload private keys or raw firmware/logs by default.

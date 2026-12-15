# E850-96 실제 적재 모듈과 남은 문제

2026-12-15 15:30 KST, Linux `5.10.157-debian-r3-g3b6b9ca51034-dirty`, OV5647 연결 상태. 같은 부팅에서 COM12로 확인했다. 커널 내장 기능과 디스크에만 있는 모듈은 목록에 포함되지 않는다. 참조 수는 관측 순간의 값이다. 0도 정상일 수 있으며 `Live`만으로 장치 초기화나 기능 성공을 판단할 수 없다.

## 기능별 판정

23:47 일반 부팅 기준 [ITMON 적용 완료](20261215-itmon-activation_KO.md). ITMON@0 결합, DATA·PERI IRQ 등록, 77/77 Live, 지연 장치와 실패 서비스 0건이다. 이 시점의 서비스와 PC 복구는 [일반 부팅 관찰](20261215-default-remote_KO.md)을 참조한다. 아래 시각별 기록은 적용 전 이력이다.

21:47 기준 [일반 재부팅](20261215-wlan-live_KO.md) 뒤 77/77 Live, 지연 장치 및 실패 서비스 0. ITMON은 일반 구성에서 여전히 미결합이다. WLAN 자동 인증·DHCP와 바로가기 실행 후 원격 입력까지 확인했다. 아래 과거 상태와 구분한다.

21:35 기준 [ITMON 실기기 결합](20261215-itmon-live_KO.md)과 [저장 프로필 복귀](20261215-itmon-return_KO.md) 확인. 시험 구성의 IRQ 2개 등록과 현재 일반 부팅의 ITMON 미결합을 구분한다. 복귀 후 Wi-Fi·DNS·SSH 성공, 실패 unit 0개다.

21:05 기준 [DVFS 인덱스 보호](20261215-dvfs-index_KO.md) 두 구성의 호스트 ABI 확인 완료. 실제 적용과 ISP 출력은 남아 있다. ITMON은 부팅 시험 승인 대기 중이다.

20:54 기준 [ITMON·DVFS 실험](20261215-itmon-dvfs_KO.md). ITMON 대체 표 모듈은 호스트 빌드만 통과했다. 온도 초기 오류 6건과 카메라 자원 준비 전 오류 28건은 준비 완료 뒤 반복되지 않았다. 미사용 센서 포트, DVFS, 촬영 동기 문제는 별도다.

20:06 시점 58b998d의 RAM 부팅에서 I²C 오류 0건, I²C8 자식 7개, OV5647 결합, HDMI 모드 판독과 원격 GUI 사용을 확인했다. 76/76 Live이며 debug-kinfo는 영구 등록하지 않아 다시 지연 1건이다. [실기기 결과](20261215-i2c-ram_KO.md)를 참조한다.

19:55 시점에는 [debug-kinfo 공급자](20261215-i2c-ram_KO.md) 1회 적재로 Live 77개, 지연 장치 0개가 됐다. 기존 부팅 자동 적재 목록은 유지했다.

19:45 갱신. 9887937에서 HDMI 자동 초기화와 모드 판독 성공, 실패 서비스 0개. 76개 Live 가운데 exynos_itmon은 장치 결합 실패다. debug-kinfo는 공급자 미적재로 지연 중이다. I²C 메타데이터 이동은 병합 후 비교까지 성공했으나 보드에는 이전 DT가 남아 있다. 아래는 15:30 시점의 목록이다.

16:14 후속 실측은 아래의 15:30 목록과 구분한다. `be6345c`의 임시 부팅에서 2×4 RAW10 수신과 정리 성공, CSI 겹침 1건 및 shot mismatch 6건. 저장 부팅 복귀 후 Wi-Fi 자동 인증, DHCP와 유선 PC에서 다시 연 GUI의 클릭 성공. [실험 기록](../EXPERIMENT_LOG.md) 참조.

| 기능 | 실측 결과 | 남은 문제 |
|---|---|---|
| CPU·EMS·저장소 | CPU 0–7, 스케줄러, Debian, eMMC 읽기·쓰기 확인 | 장시간 부하 안정성. 과거 MMC 지연과 dwmmc 설정 진단 별도 확인 |
| CPUFreq·열관리 | schedutil 정책 2개, 주파수 변화 보고, 온도 영역 3개, CPU·GPU 냉각장치 등록 | 초기 ACME 정책 조회, 초기 온도 -22, ECT 계수 누락 시 DT 대체값 사용. 실제 전압 변화·열 제한 동작 미확인 |
| CPUIdle | cpuidle.off=1에 따라 등록 비활성 | 부팅 정책 유지. CPUFreq와 별도 |
| ITMON·I²C·debug-kinfo | [0936ac9 일반 부팅](20261215-platform-install_KO.md)에서 I²C8 메타데이터 오류 0, debug-kinfo 두 장치 자동 결합, 77/77 Live, 지연 0 | ITMON@0은 keepdata 불일치로 probe -12, 미결합 |
| OV5647·CSI | 수정 후보 RAW 8장, 기본 구성 HDMI 소프트웨어 컬러 4장 확인 | 별도 시도 첫 프레임 LOST_FS·VC0 오류·DTP, 후보 인터럽트 겹침 9회, 연속 수신·표시 미통과 |
| 하드웨어 ISP | fimc_is 적재, 해당 장치 노드 확인 | **필수 미통과**. DDK·RTA 호환성 및 OV5647 세트파일, 실제 ISP 출력과 카메라 DVFS 확인 필요 |
| DVS | 전용 모듈·DT 호스트 빌드 | OV5647과 CN4 공유. DVS용 부팅·이벤트 미검증 |
| GPU·HDMI | Mali OpenCL 256/256, 물리 HDMI 출력 확인 | 실제 GUI 가속 미확인, HDMI HPD 상태 차이 및 자동 시작 점검 |
| Wi-Fi·원격 GUI | 수동 연결 이후 인증·DHCP, 유선 PC에서 VPN·SSH·SFTP·VNC 입력 확인 | 수정 후 DC 단독 POWER 자동 연결·재접속·연속 영상 미확인 |
| USB·BT | ACM 통신 확인 | PHY·TCXO 메시지 영향, USB Host·보드 Ethernet·Bluetooth 실기기 검증 잔여. NPU는 장치 열거 시에만 후속 확인 |
| 기타 | ABOX 관련 모듈 적재 | ABOX 펌웨어 및 WLBT 진단은 각 기능·공통 의존성 영향 기준으로 분류. 오디오 독립 시험은 요구 근거가 있을 때 수행 |

실패 상태의 unit은 `e850-wifi.service`와 최초 DNS 실패가 발생한 일회성 `e850-remote-stage-*.service` 한 건이다. 후속 원격 설치와 입력 검증은 성공했다. 실패 이력은 지우지 않았다.

## 실측 목록

보드 Linux 셸에서 `awk '{print $1,$3,$5}' /proc/modules`, `uname -r`, `systemctl list-units --failed --plain --no-legend --no-pager`로 확인하는 항목이다. 아래는 /proc/modules 표시 순서이며 부팅 적재 순서를 뜻하지 않는다.

| 모듈 | 참조 수 | 상태 |
|---|---:|---|
| `scsc_wlan` | 0 | Live |
| `scsc_wifilogger` | 1 | Live |
| `scsc_mx` | 2 | Live |
| `scsc_platform_mif` | 1 | Live |
| `scsc_logring` | 4 | Live |
| `scsc_log_collection` | 3 | Live |
| `gpu_cooling` | 0 | Live |
| `mali_kbase` | 1 | Live |
| `is_cis_ov5647` | 0 | Live |
| `fimc_is` | 1 | Live |
| `i2c_dev` | 0 | Live |
| `dpu` | 1 | Live |
| `cfbfillrect` | 1 | Live |
| `cfbcopyarea` | 1 | Live |
| `cfbimgblt` | 1 | Live |
| `fb` | 71 | Live |
| `exynos_pd_dbg` | 0 | Live |
| `exynos_devfreq` | 1 | Live |
| `exynos_bts` | 3 | Live |
| `exynos_btsops3830` | 1 | Live |
| `dma_buf_container` | 1 | Live |
| `votf` | 1 | Live |
| `camerapp` | 1 | Live |
| `samsung_dma_heap` | 16 | Live |
| `samsung_iommu` | 7 | Live |
| `samsung_iommu_group` | 0 | Live |
| `phy_exynos_mipi` | 2 | Live |
| `e850_tmu_init_read` | 0 | Live |
| `rtc_s2mpu12` | 1 | Live |
| `dw_mmc_exynos` | 0 | Live |
| `dw_mmc_pltfm` | 1 | Live |
| `dw_mmc` | 2 | Live |
| `dw_mmc_exynos_fmp` | 2 | Live |
| `cqhci` | 1 | Live |
| `exynos_acme` | 0 | Live |
| `exynos_dm` | 2 | Live |
| `exynos_thermal` | 2 | Live |
| `ems` | 3 | Live |
| `freq_qos_tracer` | 4 | Live |
| `e850_vbus` | 0 | Live |
| `usb_notifier` | 0 | Live |
| `usb_notify_layer` | 1 | Live |
| `acpm_mfd_bus` | 0 | Live |
| `exynos_pd` | 2 | Live |
| `dwc3_exynos_usb` | 3 | Live |
| `phy_exynos_usbdrd_super` | 3 | Live |
| `s2m_pdic_module` | 1 | Live |
| `s2m_muic_module` | 0 | Live |
| `s2mu106_pmeter` | 0 | Live |
| `cpif` | 1 | Live |
| `mcu_ipc` | 1 | Live |
| `s2mu106_charger` | 0 | Live |
| `s2mu106_mfd` | 3 | Live |
| `ifconn_notifier` | 3 | Live |
| `exynos_cpupm` | 7 | Live |
| `i2c_s3c2410` | 0 | Live |
| `i2c_exynos5` | 0 | Live |
| `pinctrl_samsung_core` | 43 | Live |
| `clk_exynos` | 0 | Live |
| `cmupmucal` | 11 | Live |
| `exynos_el3_mon` | 1 | Live |
| `ect_parser` | 7 | Live |
| `exynos_reboot` | 0 | Live |
| `s2mpu12_regulator` | 5 | Live |
| `s2mpu12_mfd` | 17 | Live |
| `snd_soc_aud3004x_5p` | 1 | Live |
| `pmic_class` | 1 | Live |
| `snd_soc_samsung_abox` | 5 | Live |
| `exynos_itmon` | 4 | Live |
| `shm_ipc` | 2 | Live |
| `snd_soc_samsung_abox_gic` | 1 | Live |
| `exynos_pm_qos` | 11 | Live |
| `exynos_acpm` | 8 | Live |
| `dss` | 14 | Live |
| `exynos_pmu` | 8 | Live |
| `exynos_chipid_v2` | 3 | Live |

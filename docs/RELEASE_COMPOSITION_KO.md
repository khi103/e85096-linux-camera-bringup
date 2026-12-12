# E850-96 재현 빌드 구성 및 남은 합격 조건

기준: 2026-12-12 18:46 KST. 기존 성공 산출물을 보존한다. 이 문서는 실제 보존된 소스/ABI/부팅 정보의 교차 검증 결과와 신규 환경 빌드 구성이다. 아직 독립 실행 가능한 완성 배포본이나 설치 승인이 아니다. 원본 증거와 제한된 소스/펌웨어는 공개하지 않는다.

## 1. 기준 및 별도 빌드 소비자

공통 vendor kernel base: `3b6b9ca5103485746684be1921bc01c0c04c8420` (출처: [START_HERE_KO.md](START_HERE_KO.md)). 실제 release `5.10.157-debian-r3-g3b6b9ca51034-dirty`. LLVM clang-r450784e, LLD 14.0.7. 기존 base Image 46926148 B, SHA256 7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1, CRC32 7ab0f2cf. base .config SHA256 ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777; Module.symvers 15329 rows, SHA256 cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6.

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

1. 공개 또는 적법하게 접근 가능한 U-Boot/kernel/툴체인/reference 입력의 정확한 revision 및 라이선스 확보. base 소스 전체와 허용된 수정 사항을 별도 작업공간에 준비한다. 새 환경의 DT, eMMC partition map, UART 장치, 전압 및 복구 가능성은 실제 기기에서 확인한다.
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

- 전체 적법한 소스 취득 및 공개 배포 권한 확인: vendor/reference 수정 소스 및 firmware. 원본 사적 ZIP은 최종 배포 의존성이 아니다. 필요한 입력이 별도 제한 자료에만 있다면 BLOCKED로 기록한다.
- 실제 U-Boot 빌드와 설치 바이너리의 대응 관계, 초기 bootloader/LDFW 설치 및 안전 복구 재현. 기존 U-Boot config/patch는 확보했으나 실제 설치 바이너리 대응 미검증.
- initramfs에는 정적 BusyBox 1794520 B (SHA256 0a41864f87a0737804f0f4a68a1cfa1ed22374f4f75a1be3eb376e2659ce1316), regulatory.db/.p7s, 모듈 및 생성된 depmod metadata가 있다. 현재 일부 바이너리는 identity만 있고 정확한 원천 패키지/빌드 recipe/바이트가 독립적으로 확보되지 않았다. CPIO inventory는 복원된 부팅 이미지 자체가 아니다. DTB 생성/수정 절차와 전체 최종 rootfs delta도 실제 clean-host 재현 검증 필요.
- 신규 기기용 일반화된 구축/설치/복구/검증 코드, 실제 clean-host 및 별도 보드 실행. 기존 로그/개인 PC 경로/기기 식별자에 의존하는 historical resume script는 최종 installer가 아니다.

## 5. 실제 하드웨어 합격 순서

사용자 최신 확인: 물리 접근만 불가능하며 PC를 통한 ACM/UART 접근은 가능하다. 실제 현재 상태를 검증한 뒤 독립적인 소프트웨어 기능 시험부터 진행한다. 물리 POWER/센서 교체/전기적 역할 변경 및 실제 복구가 필요한 위험 작업만 해당 조건을 충족할 때 진행한다. 추가 중복 자료 수집 또는 재빌드는 요구하지 않는다.

- 기존 saved CPU8 boot/service, RTC live sync, 기존 OV RAW 획득과 GPU 등록 등은 성공 이력 유지. 다음은 현재 전원/ACM/FTDI/idle/thermal 및 recovery를 확인하고 기존 cold POWER 시험의 동일 boot 전제와 맞는 경우에만 이전 검증된 controller를 사용한다. 물리 OFF와 짧은 POWER 입력 확인, 강제 전원 차단/재시도 금지. RTC retention/SMP shutdown 판단은 실측 기반.
- 신규 OV/DVS profile의 별도 경로 설치/volatile boot/finite monitored capture/restore는 실제 적용 controller의 검증과 승인 필요. 현재 두 tar는 HOST_ONLY_NOT_FOR_INSTALL. DVS event capture와 실제 의미 검증 별도.
- HDMI 실제 화면, GPU 연산, USB host/Ethernet/NPU conditional enumeration, Wi-Fi/Bluetooth 실제 기능은 독립 recovery 및 각 안전 조건 아래 검증한다. USB role 변경으로 유일한 ACM을 상실하지 않는다. Bluetooth host ABI success는 radio/recovery 안전성 PASS가 아니다.
- 전체 기능, 독립 POWER 및 clean-host/별도 보드 재현까지 모두 실제 확인되어야 최종 합격이다. 이미 PASS인 기능은 의존성 변경 또는 최종 재현 확인에 필요한 경우에만 재시험한다.

증거: [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md)의 2026-12-12 17:46 및 18:46 항목, [HANDOFF_KO.md](HANDOFF_KO.md). 원본은 개인 Library와 학생 보존 경로에 있으며 공개 원문/펌웨어 포함 금지.

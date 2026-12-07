# Experiment and Evidence Log

> 주의: 이 문서는 실험자의 현재 보드 결과와 외부 참고 기록을 명시적으로 구분합니다. 직접 실행하지 않은 명령에는 성공 판정을 기록하지 않습니다.

## DOC-001: 교수님 GitHub와 이전 U-Boot 자료 검토

- 날짜: 2026-11-11
- 유형: 문서 및 소스 검토 (실제 보드 신규 구동 **없음**)
- 환경: 연결된 GitHub 저장소와 Work 파일 검색
- 목적: LK 기반 vendor Linux 5.10 실험과 현재 U-Boot의 차이 확인
- 증거: [교수님 BRINGUP_STATUS](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/BRINGUP_STATUS.md), [Linux 5.10 부팅 및 카메라 기록](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/E85096-LINUX510-BOOT.md), [이전 U-Boot UART 로그](https://github.com/khi103/e85096-uboot/blob/main/logs/u-boot-firstboot.log)
- 확인: 교수님 LK 경로와 현재 U-Boot 경로가 다름. 현재 보드에서 Linux가 부팅되었다는 신규 증거 없음.
- 원본 강의자료 상태: 요청한 HTML 2개 및 PDF 3개를 현재 Work/Library에서 찾지 못함
- 판정: **문서 검토 PASS / 실제 보드 Bring-Up NOT TESTED**
- 다음 단계: EXP-001의 읽기 전용 파티션 확인

## EXP-001: U-Boot GPT 구조 관찰 (초기 계획, 실제 실행은 EXP-003 참조)

- 상태(최초 계획 시점): **NOT TESTED**. 2026-11-13 EXP-003에서 실행 및 출력 수집
- 목적: ESP 존재 여부와 현 eMMC 파티션 구성을 확인
- 연결: 기존 검증된 1.8 V UART (115200 8N1), 콘솔 `=>`
- 실행 예정 명령: `mmc part` (읽기 전용)
- 실제 명령 실행 시각: 미기록
- UART 원본 출력: 미수집
- 사진 또는 로그 파일: 미수집
- 판정: **NOT TESTED**
- 후속: 실제 출력과 Android 파티션 정보 비교. 복구 경로와 이미지 호환성 확인 전에는 플래싱하지 않음.

## 기록 템플릿

```text
Experiment ID:
Date and time (KST):
Hardware / connections:
Kernel / U-Boot version:
Source commit and configuration:
Objective:
Commands executed:
Raw UART / dmesg / I2C / V4L2 output:
Observed result:
PASS / FAIL / NOT TESTED:
Cause: confirmed / hypothesis:
Unverified points:
Next safe action:
```

## DOC-002: 강의자료 원문 확보 및 현재 하드웨어 상태 확인

- 날짜: 2026-11-11 (KST)
- 유형: 자료 접근 및 준비 상태 재확인
- 접근 가능해진 자료: `E850_Linux.Bringup.Realtime.Vision.v01.20261102 (1).html` (31장), `DVS_Exynos850_김임환교수_수정본 (1).html` (34장), `E850-96 Software User Guide.pdf`, `E850-96 Mainline Kernel Guide.pdf`, `2025311372_김형인_U-Boot리포트.pdf`
- GitHub 상태: 교수님 공식 `main`과 개인 DVS Fork `main`의 커밋 `ff875bb8` 동일 확인
- 현재 물리적 보드: 수정된 U-Boot 설치, OV5647 모듈 미연결(사용자 확인)
- 계획: 기존에 검증한 1.8 V UART 배선을 연결하고 U-Boot `=>` 프롬프트에서 읽기 전용 `mmc part` 실행
- 신규 실험 로그: **없음**
- 판정: **자료 접근 확인 PASS / 보드 실행 NOT TESTED**

## DOC-003: Windows UART one-command launcher 준비

- 날짜: 2026-11-13 (KST)
- 유형: 호스트 실행 보조 도구 작성 (실제 보드 시험 **미실행**)
- 작업: 관리자 PowerShell에서 `e850` 입력만으로 WSL2 시작, usbipd-win USB-UART 검색 및 연결, WSL2 UART 포트 확인, Minicom 시작, 로그 저장까지 이어지는 Windows용 스크립트와 설치용 ZIP 작성.
- 설치 위치: `C:\\E850-UART`; 현 사용자 PATH에 설치 폴더를 등록. System32 변경 없음.
- 권한: 관리자 PowerShell이면 재승격 없이 실행. 일반 PowerShell은 최초 `usbipd bind` 시 UAC 승인 요청.
- 안전 범위: 보드 U-Boot 명령, eMMC 변경, 플래싱, 카메라 제어는 자동 실행하지 않음.
- 소스: 이번 채팅에서 전달한 `E850-96_UART_e850_Command_Setup.zip` (로컬 PC에 설치 후 사용). 공개 저장소에 벤더 소스 및 강의자료 업로드 없음.
- 정적 점검: ZIP 무결성 확인 및 Bash `bash -n` 검사 통과.
- 실제 Windows 11/WSL2 USB-UART 및 Minicom 동작 검증: **NOT TESTED**.
- 다음: 사용자 PC에서 설치 및 첫 `e850` 실행 결과 수집.

## EXP-002: e850 자동 UART 연결과 U-Boot 재부팅 검증 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 증거: 이번 대화에서 사용자가 제출한 Windows PowerShell/Minicom 화면 이미지. **스크린샷 파일은 저장소에 업로드하지 않음**
- 장비: Windows 11 관리자 PowerShell, WSL2 Ubuntu 24.04, USB-UART 장치 `0403:6001`, E850-96 보드 (이미지 센서 모듈 물리적 연결 상태)
- 실행: 호스트 `e850` 명령으로 WSL2/usbipd 연결 및 Minicom 자동 실행 후, 사용자가 보드 전원 ON
- 관찰: [OK] WSL distro Ubuntu-24.04, USB-UART Shared, usbipd WSL attach info, `/dev/ttyUSB0`, UART 115200 8N1 and flow control OFF, Minicom 2.9 구동, U-Boot v2026.01-dirty 식별 문자열 표시, `Model: WinLink E850-96 board`, `MMC: mmc@12100000: 0` 출력
- UART 로그 저장 경로 (개인 사용자명 제외): `~/soc-project/logs/uart/e850-uart-20261113_145300.log` (도구에 기록된 경로, 파일 내용의 별도 검사는 미실행)
- 경고: Minicom `Line 8 of the personal config file is unparseable` 출력. Minicom은 실행되고 UART 출력 수신. 추후 설정 파일 확인 필요.
- U-Boot 부팅 장애: `/EFI/firmware/ldfw.bin` 없음, `LDFW loading failed (-2)`, EFI boot manager 이미지 탐색 실패, `Boot failed (err=-14)`; 이전 기록과 동일한 증상
- 판정: **UART 자동화 및 U-Boot 실행 PASS / Linux 부팅 FAIL(미도달) / OV5647 I²C와 MIPI/RAW 모두 NOT TESTED**
- 안전 유의: 센서 케이블 변경은 보드 전원 OFF 상태에서만 수행. 복구 경로가 검증되기 전까지 eMMC 쓰기, flash, erase, env save 금지.
- 다음 명령(미실행): U-Boot `=>` 프롬프트에서 `mmc part` 하나만 실행하고 출력 원문 공유.


## EXP-003: U-Boot eMMC GPT 파티션 읽기 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 이전 연결: EXP-002에서 검증한 e850/Minicom UART 연결
- 목적: 현재 보드의 MMC 0 GPT 파티션 구성을 읽기 전용으로 확인
- 보드 명령: 'mmc part' (사용자 직접 입력)
- 원시 결과: [docs/logs/20261113-mmc-part.txt](logs/20261113-mmc-part.txt). 사용자가 이번 대화에 붙여 넣은 출력 원문을 옮겼으며 PC에서 UART 로그 원본 파일 자체를 열어 검증한 것은 아님
- 사용자 결과: 'Partition Map for mmc device 0 -- Partition Type: EFI', efs(1), dtbo(5), super(12), cache(13), modem(14), boot(15), persist(16), recovery(17), misc(18), mnv(19), frp(20), vbmeta(21), metadata(22), userdata(24) 14개 파티션 정보 출력
- 주요 Type GUID: '4e595845-534f-4150-5254-4954494f4e00' (출력된 항목에서 공통)
- 표준 ESP Type GUID 'c12a7328-f81f-11d2-ba4b-00a0c93ec93b': **출력에서 발견되지 않음**. 'Partition Type: EFI'는 GPT 포맷 표시로 해석
- 판정: **U-Boot MMC/GPT 파티션 열람 PASS. 부팅 이미지 내용 및 ESP/파일시스템 검증 NOT TESTED.**
- 주의: boot(15), userdata(24)가 존재한다는 것은 내용물이나 Linux 설치 상태를 입증하지 않음
- 다음: 읽기 전용 'printenv bootcmd' 등을 한 단계씩 검토. eMMC 쓰기 및 LK 복구 미검증 플래싱 금지

## DOC-004: 원클릭 UART 프로그램 소스와 현재 상태 공개 범위 정리

- 날짜: 2026-11-13 (KST)
- 경로: [tools/uart-oneclick](../tools/uart-oneclick/README_KO.md)
- GitHub에 자체 작성한 Windows CMD, PowerShell, WSL2 Bash 스크립트 및 한글 설치 설명 등록
- 실보드 검증: 이전 버전 v2의 원클릭 WSL2/UART/Minicom 시작 및 U-Boot 로그 수신 PASS (EXP-002)
- v2.1 변경: Minicom config line 8 경고의 원인으로 추정한 'pu local_echo' 필드를 'pu localecho'로 변경
- **v2.1 수정 후 실보드 재검증 미실시**
- 기록 목적: 실행 프로그램을 재현 가능하게 유지하고, 사용자 실험과 교수님 수행 결과를 분리
- 현재 전체 상태: [STATUS_20261113.md](STATUS_20261113.md)


## EXP-004: U-Boot 자동 부팅 명령 확인 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 목적: 기존 수정 U-Boot가 OS 자동 부팅 시 수행하는 명령 파악
- 보드 명령: `printenv bootcmd` (U-Boot 콘솔, 읽기 전용)
- **사용자 제공 실제 출력:**
  
  ```text
  => printenv bootcmd
  bootcmd=bootflow scan -lb
  ```

- 확인 사실: U-Boot 환경변수 `bootcmd`가 `bootflow scan -lb`로 설정되어 있다. 현재 자동 부팅 경로는 U-Boot Standard Boot의 bootflow 검색 방식이다.
- 공식 U-Boot 문서 해석: `-l`은 검색된 bootflow 출력, `-b`는 유효한 bootflow의 부팅 시도를 의미한다. 참고: https://docs.u-boot.org/en/latest/usage/cmd/bootflow.html
- 이전 EXP-002 부팅 실패와의 관계: EFI manager가 이미지를 찾지 못했고 파일 `/EFI/firmware/ldfw.bin`도 없었다는 로그와 부합한다. 특정 한 가지 원인이 확정된 것은 아니다.
- 판정: **`bootcmd` 읽기 및 현재 Standard Boot 명령 확인 [U/PASS] / Linux 진입 [U/FAIL/미도달]**.
- 미검증: 부팅 방법 목록, 실제 파일시스템/부팅 이미지, `booti` 실행 가능 경로, LDFW 의존성, 복구 방안, Linux/OV5647 동작.
- 안전 조건: `setenv`, `saveenv`, `bootflow scan -b`, `mmc write`, `fastboot flash` 등 설정 변경/강제 부팅/저장장치 기록 명령은 아직 실행하지 않는다.
- 다음 읽기 전용 후보: `bootmeth list` (지원되는 부팅 방법 목록 확인, 실행 결과를 보고 다음 단계 결정).
- 호스트 원클릭 실행기: 이미 실기기 검증된 v2를 계속 쓸 수 있으며 v2.1 설치는 다음에 Minicom을 종료하고 보드를 끈 뒤 실행 가능. v2.1은 여전히 미검증.

## EXP-005: v2.1 UART 연결 후 U-Boot 부팅 재검증 (사용자 실험)

- 날짜: 2026-11-13 (KST), 사용자가 제출한 Windows Terminal 화면 기준
- 실험: 업데이트된 e850 호스트 실행기로 WSL2 Ubuntu-24.04 및 usbipd 연결, Minicom을 먼저 실행한 뒤 사용자가 E850-96 보드 전원 ON
- 환경 관찰: USB-UART 0403:6001, BUSID 1-12, 상태 Attached, /dev/ttyUSB0, 115200 8N1, flow control OFF, Minicom 2.9, UART 로그 경로 ~/soc-project/logs/uart/e850-uart-20261113_162137.log
- 기존 Minicom 설정 파일 8행 오류는 이번 시작 화면에서 관찰되지 않았음. 실제 로그 파일 내용의 별도 검증은 미실행.
- 사용자 UART 캡처에서 확인:

    U-Boot 2026.01-dirty (Oct 15 2026 - 18:19:33 +0900) - Hyung In Kim
    Model: WinLink E850-96 board
    DRAM: 2 GiB (total 4 GiB)
    MMC: mmc@12100000: 0
    Loading Environment from MMC... *** Warning - bad CRC, using default environment
    ** File not found /EFI/firmware/ldfw.bin **
    ERROR: LDFW loading failed (-2)
    Cannot persist EFI variables without system partition
    EFI boot manager: Cannot load any image
    Boot failed (err=-14)
    No USB controllers found
    (1 bootflow, 1 valid)
    =>

- 판정: **v2.1 UART/Minicom 연결과 U-Boot 실행 PASS. Linux 자동 부팅 FAIL, Linux 커널 진입 없음. OV5647 I2C/CSI/DMA/HDMI NOT TESTED.**
- '1 valid bootflow'는 Linux 커널/OS가 부팅되었다는 의미가 아님.
- Minicom 상태창 Offline은 UART 출력 수신과 별개인 모뎀 carrier 표시일 수 있음. 화면 스크롤/상태줄 반복 현상은 재현 원인 미확정.
- 개인정보가 포함될 수 있는 화면 이미지는 저장소에 게시하지 않고 사용자가 제출한 로그 내용을 요약하여 기록함.
- 다음 안전한 읽기 전용 후보: U-Boot 프롬프트에서 bootmeth list. 쓰기/erase/flash 명령은 실행하지 않음.

## EXP-006: U-Boot Standard Boot 방법 목록 확인 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 사용자 직접 실행한 U-Boot 명령: `bootmeth list` (읽기 전용, OS 부팅/저장장치 쓰기 없음)
- 증거: 사용자 Minicom 캡처의 출력 전사 [docs/logs/20261113-bootmeth-list.txt](logs/20261113-bootmeth-list.txt)
- 관찰한 5개 방법: extlinux (Order 0 Seq 0), script (Order 1 Seq 1), efi_mgr (glob Seq 2), efi (Order 3 Seq 3), pxe (Order 4 Seq 4)
- `glob`는 EFI Boot Manager의 전역 부팅 방식임을 의미하며 부팅 성공 여부를 뜻하지 않음. 설명서: https://docs.u-boot.org/en/latest/usage/cmd/bootmeth.html
- 판정: **등록된 bootmeth 조회 PASS**. Linux 이미지/DTB/initramfs 존재 여부 및 유효한 OS 부팅 경로는 여전히 **NOT TESTED**. 기존 EFI 부팅 실패 상태도 변함없음.
- 보고서 적용: 3.2. U-Boot 부팅 방식 확인, 그림 3에 이번 캡처 사용
- 다음 읽기 전용 후보: `bootdev list`로 현재 U-Boot가 인식하는 부팅 장치의 목록을 확인. U-Boot 설정/파티션/이미지 변경 금지.

## EXP-007: U-Boot 부팅 장치 목록 확인 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 명령: `bootdev list` (읽기 전용, 사용자 U-Boot 콘솔에서 실행)
- 증거: 사용자 스크린샷의 출력 전사 [docs/logs/20261113-bootdev-list.txt](logs/20261113-bootdev-list.txt)
- 실제 출력: `Seq 0`, `Probed [ + ]`, `Status OK`, `Uclass mmc`, `Name mmc@12100000.bootdev`, `(1 bootdev)`
- 의미: U-Boot Standard Boot가 사용 가능한 부팅 장치로 MMC 계열 컨트롤러 `mmc@12100000`의 bootdev 하나를 표시. `[ + ]`는 probe 수행, `OK`는 U-Boot가 장치를 정상적으로 인식함을 표시.
- 주의: 정상 인식과 Linux 커널/DTB/initramfs 존재 및 부팅 성공은 별개. 사용자 보드 Linux 5.10, Debian 12 및 OV5647 검증 상태는 변경 없음.
- 보고서 배치: 3.2절 `U-Boot 부팅 방식 및 장치 확인`에 앞서 측정된 5 bootmeth와 함께 기록하고 부팅 장치 출력 스크린샷 그림 4로 배치.
- 다음 읽기 전용 후보: `bootflow scan -l` (`-b` 옵션 없이 bootflow 재검색 및 출력. 일부 하드웨어 탐색/파일 읽기가 발생하지만 저장장치 쓰기 및 OS 실행은 시도하지 않음).
- 공식 U-Boot 명령 문서: https://docs.u-boot.org/en/latest/usage/cmd/bootdev.html

## EXP-008: U-Boot 부팅 구성 검색 결과 확인 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 명령: `bootflow scan -l` (사용자 직접 입력, `-b` 없음, 저장장치 쓰기나 실제 부팅 시도 없음)
- 증거: 사용자 Minicom 스크린샷. 화면에 표시된 명령과 결과를 [docs/logs/20261113-bootflow-scan-l.txt](logs/20261113-bootflow-scan-l.txt)에 전사.
- 관찰: `Scanning global bootmeth 'efi_mgr':`, `0 efi_mgr ready (none) 0 <NULL>`, `Scanning bootdev 'mmc@12100000.bootdev':`, `Hunting with: ethernet`, `No more bootdevs`, `(1 bootflow, 1 valid)` 후 U-Boot `=>` 복귀.
- 판정: **Bootflow 스캔 및 목록 확인 PASS.** 전역 efi_mgr가 ready로 발견된 반면 MMC 저장장치 자체에 연결된 extlinux/script/EFI 파일 기반의 추가 bootflow는 화면 목록에 표시되지 않음.
- 중요: `valid`/`ready`는 Linux 커널 부팅 성공이 아니며, 앞서 EFI manager의 이미지 로딩 실패 기록을 뒤집지 않음.
- 한계: `-l`은 완성되지 않은 bootflow와 실패 원인을 모두 보여 주는 옵션이 아니므로, 각 파일/파티션의 존재 유무나 Linux 부팅 이미지 부재를 확정할 수 없음.
- 다음 후보: `bootflow scan -ale` (공식 U-Boot에서 `-a`: 실패 항목도 수집, `-l`: 스캔 도중 목록, `-e`: 실패 상세 표시; `-b` 제외). 읽기 위주 진단, 실행 전 스크립트/환경 변경이나 저장장치 플래시 명령 금지.
- 보고서: 3.2. U-Boot 부팅 방식 및 장치 확인 끝부분에 부팅 구성 검색 결과 추가, 그림 5.

## EXP-009: 전체 Bootflow 후보 및 실패 원인 확인 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 사용자 명령: `bootflow scan -ale`. U-Boot가 검색 결과 출력 후 `=>`로 정상 복귀. `-a`는 실패 후보도 수집, `-l`은 검색 목록 출력, `-e`는 실패 정보 출력. `-b`가 없어 부팅 시도하지 않음.
- **사용자 붙여넣기 로그 원문 전체 보존:** [20261113-bootflow-scan-ale.txt](logs/20261113-bootflow-scan-ale.txt) (원문 252줄; 사용자가 채팅에 붙여넣은 텍스트, 실제 PC UART 로그와의 별도 대조는 미실시)
- 최종 요약: `(121 bootflows, 1 valid)`. 121개는 부팅 시도 조합/후보 수이지 부팅 가능한 OS 수 또는 eMMC 파티션 수가 아님.
- 로그 항목 상태별 수: efi_mgr `ready` 1건, extlinux `fs` 1건 및 `media` 29건, script `fs` 1건 및 `media` 29건, efi `fs` 1건 및 `media` 29건, pxe `base` 30건. 합계 121건.
- 유일한 `ready` 항목은 전역 EFI Boot Manager `efi_mgr`, 파티션과 연결되지 않은 `(none)`/`<NULL>` 상태. 이는 성공적인 Linux 부팅을 입증하지 않음.
- MMC의 part 1에서는 extlinux, script, EFI 방식이 `fs` 단계까지 진행한 뒤 각각 설정/스크립트/EFI 파일의 `File not found, err=-1` 메시지로 실패. 화면에 표시된 일부 파일 이름은 열 너비로 잘려 있으므로 정확한 파일명 전체를 확정하지 않음.
- 다수 다른 탐색 항목은 `No partition found, err=-2/-22` 또는 `No media/partition found, err=-524`를 기록. 이는 해당 Bootflow 방식의 탐색 실패 표시이지 `mmc part`에서 이미 확인한 GPT 파티션(예: boot 15, userdata 24)이 실제로 없어졌다는 뜻은 아님.
- **중요 구조적 차이:** 교수님 LK 기반 강의 실습은 Android boot.img Header v2를 사용하며, 현 U-Boot Standard Boot 검색에서 extlinux/script/EFI 파일이 확인되지 않은 것만으로 raw Android boot 파티션 내용 유무를 판단할 수 없음.
- 판정: **모든 후보 진단 완료 PASS**, eMMC/부팅 장치 탐색은 수행, **Linux 자동 부팅은 FAIL/커널 미도달**, **OV5647/CSI/DMA/HDMI는 NOT TESTED**.
- 보고서 위치: 3.2절 `U-Boot 부팅 방식 및 장치 확인` 말미에 탐색/실패 패턴 요약 추가. 121행 전체를 그림으로 넣지 않고 주요 줄만 코드/표로 인용, 원문은 실험 로그로 보존.
- 다음 안전 진단 후보: U-Boot 프롬프트 `help abootimg`로 Android Boot Image 도구 탑재 여부 조회 (조회만 수행, 장치/메모리 변경 없음). 해당 명령이 없더라도 U-Boot의 `CONFIG_ANDROID_BOOT_IMAGE` 지원 부재를 증명하지는 않음.
- 공식 U-Boot 문서: https://docs.u-boot.org/en/latest/usage/cmd/bootflow.html 및 https://docs.u-boot.org/en/stable/android/boot-image.html

## EXP-010: U-Boot Android Boot Image 명령 지원 확인 및 교수님 LK/UEFI 경로 비교

- 날짜: 2026-11-13 (KST)
- 직접 보드 명령: `help abootimg` (읽기 전용 U-Boot 도움말 출력)
- 관찰: `abootimg - manipulate Android Boot Image`; subcommands: `addr`, `dump dtb`, `get ver`, `get recovery_dtbo`, `get dtb_load_addr`, `get dtb --index=<num>`.
- 판정: **Android Boot Image 메타데이터/DTB 분석 명령의 빌드 포함 PASS**, 현재 eMMC boot 파티션의 이미지 존재/헤더 버전/호환성 및 `bootm` 부팅 가능 여부 **NOT TESTED**.
- 근거(직접 검토한 교수님 강의자료): `E850_Linux.Bringup.Realtime.Vision.v01.20261102` slide 4-6 = LK 유지 → boot.img v2 (vendor Linux 5.10 Image, initramfs, DTB) → Debian 12 userdata. Slide 10은 eMMC boot p15, userdata p24, 백업 및 복구 경로 선행, 실제 flash 담당자 원칙을 설명.
- 근거(교수님 GitHub): [E85096-LINUX510-BOOT.md](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/E85096-LINUX510-BOOT.md)에서 LK 부트로더를 유지한 boot.img v2 실험, tools/linux510/build-bootimg.sh / mkbootimg_v2.py / build-rootfs.sh 제공. 교수님 실험에서는 LK fastboot boot 실패 후 백업과 복구 설비를 마련하고 Android boot 파티션에 기록해 Linux 커널 진입 확인.
- 교수님 저장소의 별도 [E85096-ANDROID-TO-LINUX.md](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/E85096-ANDROID-TO-LINUX.md)는 LK→U-Boot + ESP/rootfs 일반 경로를 소개하나, 실습 기기의 Android GPT 14 파티션에 무변경 적용되는 검증된 절차가 아님.
- 공식 U-Boot 문서 [Android Boot Image](https://docs.u-boot.org/en/latest/android/boot-image.html)는 기존 Android boot.img를 RAM으로 읽어 DTB/DTBO 준비 후 `bootm`으로 실행하는 예시를 소개함. 현재 보드에서 사용 가능성, 주소, 안전성은 확인 필요. **이 예시의 mmc 번호/주소/DTB 인덱스 등을 무작정 복사하지 않음**.
- 별도의 보드 공식 문서 [E850-96](https://docs.u-boot.org/en/latest/board/samsung/e850-96.html)는 U-Boot Standard Boot에서 ESP+rootfs, `/EFI/firmware/ldfw.bin`을 설명. 현재 UART은 파일 부재 및 표준 ESP 미확인을 보여 줌.
- 결론: Android boot.img를 즉시 재패키징/플래싱할 이유 없음. 먼저 현재 U-Boot의 명령 지원과 이미지 및 복구 경로를 읽기 전용으로 검증하고, 필요 이미지 빌드 계획을 별도로 결정.
- 다음 U-Boot 안전 명령 후보: `help bootm` (읽기 전용, bootm 탑재/사용법 확인).

## EXP-011: U-Boot bootm 명령 지원 확인 및 안전한 Android boot.img 검사 준비

- 날짜: 2026-11-13 (KST)
- 사용자 직접 실행: `help bootm` (읽기 전용, 실행/플래싱 없음)
- 사용자 제공 Minicom 스크린샷: `bootm - boot application image from memory`, `Usage: bootm [addr [arg ...]]`, Linux 커널용 initrd/FDT 인자 안내 및 `start`, `loados`, `ramdisk`, `fdt`, `cmdline`, `bdt`, `prep`, `go` 서브커맨드 표시.
- 직접 관찰 판정: **현재 U-Boot에 bootm 명령 포함 PASS**. 이 결과만으로 Android Boot Image v2 호환, 현재 MMC `boot` 이미지 내용, DTB/DTBO/ramdisk 유효성 및 커널 부팅 성공을 입증하지는 않음.
- 공식 U-Boot Android Boot Image 문서에 의하면 적절한 빌드 설정(CONFIG_ANDROID_BOOT_IMAGE), 메모리에 적재된 이미지, 필요한 DTB 구성 조건에서 `bootm`을 사용할 수 있음. 현재 보드 적용은 미검증.
- 다음 점검(읽기 전용, 이미지 로딩 전): `bdinfo`로 DRAM bank, relocaddr, FDT, U-Boot 예약 메모리 범위를 확인. 그다음 `printenv loadaddr` 및 선택한 주소 안전성 검토 후 **1블록(512B) 헤더 읽기 등 최소한의 RAM 전용 진단**을 별도 설계. 현재까지 eMMC 쓰기 금지.
- 참조: https://docs.u-boot.org/en/latest/usage/cmd/bootm.html , https://docs.u-boot.org/en/latest/android/boot-image.html , https://docs.u-boot.org/en/latest/usage/cmd/bdinfo.html

## EXP-012: bdinfo 기반 DRAM 맵 및 적재 안전성 1차 확인

- 날짜: 2026-11-13 (KST)
- 사용자 직접 실행: `bdinfo` (읽기 전용 U-Boot 명령, eMMC 쓰기/부팅 시도 없음)
- 실제 사용자 제공 출력 원문: [docs/logs/20261113-bdinfo.txt](logs/20261113-bdinfo.txt)
- DRAM bank 0: 0x80000000 시작, 크기 0x80000000 (2 GiB), LMB 범위 0x80000000-0xffffffff.
- DRAM bank 1: 0x880000000 시작, 크기 0x80000000 (2 GiB), LMB 범위 0x880000000-0x8ffffffff. 두 bank는 연속하지 않음. 전체 DRAM 4 GiB.
- U-Boot relocaddr 0xfff06000, FDT fdt_blob 0xfdeede10, SP 0xfdeede00.
- LMB reserved[0]: 0xbab00000-0xbfffffff (no-map). reserved[1]: 0xf0000000-0xf01fffff. reserved[2..5]: 0xfcc00000..0xffffffff 일부 (no-overwrite). reserved[6]은 두 번째 DRAM bank 전체 (no-overwrite).
- 판정: **bdinfo 및 DRAM/LMB 구성 확인 PASS**. 가능한 RAM load address는 아직 미확정: LMB에 표기되지 않은 펌웨어/플랫폼 점유도 추가 검토 필요.
- 다음 읽기 전용 점검은 `printenv loadaddr` 하나. 실제 `mmc read`, `md.b`, `abootimg addr`, `bootm` 실행은 주소 안전성 검증 뒤 단계별로 결정.
- 목표: 현재 eMMC `boot` 파티션 #15의 데이터(기존 GPT 시작 LBA 0x0080f390)의 첫 섹터를 추후 안전한 RAM에 **읽기만** 하여 Android boot image header 여부 식별. eMMC 파티션 재기록/포맷은 금지.
- 공식 U-Boot memory docs: https://docs.u-boot.org/en/latest/develop/memory.html 및 bdinfo: https://docs.u-boot.org/en/latest/usage/cmd/bdinfo.html

## EXP-013: U-Boot 이미지 기본 적재 주소 조회 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 직접 실행: `printenv loadaddr` (읽기 전용)
- 실제 출력:
  ```text
  => printenv loadaddr
  loadaddr=0x80000000
  =>
  ```
- 이전 EXP-012 `bdinfo`와 대조: 값 `0x80000000`은 첫 번째 DRAM bank 시작 주소와 동일함.
- **판정:** loadaddr 조회 PASS. 주소가 실제 펌웨어와 부팅 이미지에 대해 안전하다는 판정은 **NOT TESTED**. U-Boot 메모리 예약 영역, RAM 이미지 크기, 임시 버퍼 등을 검토하기 전 `mmc read`, `bootm` 등을 실행하지 않음.
- 교수님 Linux 강의자료의 실습 순서: 슬라이드 4~6 LK 기반 Linux 5.10 실행, 20 Linux CPU 상태 확인, 23 OV5647 전원/I2C/Chip ID 검증, 24~25 CSIS/DMA RAW 수집, 27 HDMI 출력. 이는 교수님 보드 기준이며 현재 U-Boot 보드가 Linux를 부팅한 것은 아님.
- 다음 작업: 직접 이미지 로딩보다 교수님 boot.img 및 U-Boot 호환성과 안전한 이미지 조회 방법을 먼저 분석한다.

## EXP-014: 기존 Android boot 파티션 첫 블록 RAM 읽기 성공

- 날짜: 2026-11-13 (KST)
- 사용자 직접 수행 U-Boot 명령: `mmc read 0x81000000 0x80f390 1`.
- 실제 UART 화면 출력: `MMC read: dev # 0, block # 8450960, count 1 ... 1 blocks read: OK` 및 `=>` 복귀.
- 근거: 앞서 `mmc part`에서 eMMC 파티션 #15 `boot`의 시작 LBA `0x0080f390` 확인, `bdinfo`에서 bank0 및 LMB 예약 범위 확인.
- 내용: eMMC 장치 0의 시작 LBA 8450960에서 블록 1개(일반적인 MMC 512B 블록)를 RAM 주소 0x81000000에 읽음. eMMC 자체에는 기록하지 않음.
- **판정:** MMC→RAM 1블록 읽기 PASS. RAM 데이터 내용, Android magic `ANDROID!`, 이미지 헤더 버전/커널 정보, Linux 부팅 가능 여부는 **NOT TESTED**.
- 다음: `md.b 0x81000000 0x40`으로 이미 RAM에 읽은 64바이트만 조회하여 Android boot image magic `41 4e 44 52 4f 49 44 21` 확인. 이미지 실행, 저장장치 쓰기, 플래싱 금지.
- 보고서: 3.3절 말미에 RAM 읽기와 헤더 검증을 이어서 기록. 실험 전체 결론은 보류.

## EXP-015: 기존 boot 파티션 Android Boot Image 헤더 64B 확인

- 날짜: 2026-11-13 (KST)
- 선행: EXP-014에서 eMMC 0, boot GPT 파티션 #15의 시작 LBA 0x80f390에서 1블록(512B)을 RAM 0x81000000으로 읽음
- 사용자 직접 U-Boot 명령: `md.b 0x81000000 0x40` (RAM 64바이트 조회, eMMC 쓰기 없음)
- 사용자 제공 화면의 처음 48바이트 전사:
  ```text
  81000000: 41 4e 44 52 4f 49 44 21 0c 60 66 01 00 80 00 10
  81000010: 2c 21 0c 00 00 00 00 10 00 00 00 00 00 00 f0 10
  81000020: 00 00 00 10 00 08 00 00 02 00 00 00 3c 01 00 14
  ```
- 이미지 헤더 해석(리틀 엔디언): magic `ANDROID!`, kernel_size=0x0166600C, kernel_addr=0x10008000, ramdisk_size=0x000C212C, ramdisk_addr=0x10000000, page_size=0x800(2048), header_version=2.
- **판정:** 기존 eMMC boot 파티션 시작 부분에 Android Boot Image v2 형식의 헤더가 있음을 실측 확인 PASS. 전체 이미지 무결성, 내부 커널 종류/버전, U-Boot와의 호환성 및 실제 Linux 구동은 **NOT TESTED**.
- 교수님 출처 비교: [E85096-LINUX510-BOOT.md 2.1 및 7.3](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/E85096-LINUX510-BOOT.md): 기존 Android 10 stock header v2, kernel_size 0x0166600c, ramdisk_size 0x000c212c 값과 **정확히 일치**. 따라서 stock Android 10 이미지일 가능성이 높지만 동일한 이미지라는 증거로는 부족(전체 SHA256/커널 식별 미확인). 교수님 Linux 5.10 첫 빌드의 kernel_size 46926148 B와도 다름.
- 다음 보드 단계 후보: 현재 이미지만으로 Linux 5.10 구동을 결정하지 않고 교수님 build-bootimg.sh, initramfs, DTB 및 U-Boot Android Boot Image v2 호환 경로를 분석. 추가 eMMC read나 bootm, flash는 별도 안전성 검토 전 실행하지 않음.
- 보고서: 3.3 `부팅 이미지 적재를 위한 메모리 구성 확인` 뒤에 `3.4 기존 boot 파티션의 Android Boot Image 확인` 절로 이어서 기술 가능.

## EXP-016: WSL2 호스트의 Linux/boot/rootfs 빌드 이미지 검색 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 실행 환경: Windows PowerShell에서 WSL2 Ubuntu 셸 진입. 현재 작업 디렉터리 `/mnt/c/WINDOWS/system32`; `~`는 Ubuntu 사용자 홈 디렉터리.
- 사용자 직접 실행 명령: `find ~/soc-project -type f \( -name 'Image' -o -name 'boot.img' -o -name 'rootfs.simg' \) -print`.
- 실제 관찰: 명령이 오류 메시지 없이 종료되어 셸 프롬프트로 복귀했고, 매칭되는 파일 경로는 출력되지 않았음.
- 판정: **해당 경로 내 세 파일명 검색 완료 PASS / `~/soc-project` 아래의 해당 이름을 가진 빌드 산출물 발견되지 않음**.
- 한계: 소스 트리 존재 여부, 다른 경로의 이미지 파일, 압축 아카이브 및 교수님 저장소 소스 보유 여부는 이 명령으로 확인하지 못함. 보드 eMMC의 Android boot 파티션 헤더 실측(EXP-015)은 별개.
- 다음 읽기 전용 점검: WSL2에서 `ls -la ~/soc-project` 한 줄로 프로젝트 폴더 구성 확인. 커널 빌드 및 이미지 플래싱은 소스/툴체인/호환성 확인 전 보류.

## EXP-017: WSL2 ~/soc-project 작업 폴더 구성 확인 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 사용자 명령: `ls -la ~/soc-project` (읽기 전용, Windows PowerShell에서 WSL Ubuntu 실행 후 입력).
- 실제 화면 확인: 폴더 `e850-96-dltool/`, `e85096-uboot/`, `logs/`, `midterm/`, `u-boot/`; 파일 `e850-96-name.patch`, `e850-boot-full.log`, `e850-uart.log`, `u-boot-firstboot.log`, `u-boot-original.bin` 등이 존재.
- EXP-016 `find` 결과와 결합해 **이 프로젝트 폴더 아래에서는 Linux 커널 `Image`, Android `boot.img`, `rootfs.simg`가 발견되지 않음**. 소스 트리 자체 및 다른 위치의 빌드 산출물 존재 여부는 확인되지 않음.
- `u-boot-original.bin`은 U-Boot 부트로더 바이너리로 확인 가능한 명칭이며 Linux Image 또는 Android boot.img로 간주해서는 안 됨.
- 판정: 현재 호스트 소스/로그 구성 확인 PASS, Linux 5.10 빌드 환경과 산출물 준비 여부 NOT TESTED.
- 다음 권장: 사용자의 개인 fork `https://github.com/khi103/e85096-dvs-bringup`의 `tools/linux510` 소스를 WSL2에 clone하여 문서 및 빌드 의존성부터 점검. 이 clone은 호스트 파일 생성만 하며 보드/eMMC 변경 없음.

## EXP-018: 개인 DVS Fork 소스 WSL2 clone 완료

- 날짜: 2026-11-13 (KST)
- 사용자 실행: `git clone https://github.com/khi103/e85096-dvs-bringup.git ~/soc-project/e85096-dvs-bringup`
- 사용자 스크린샷 결과: `Receiving objects: 100% (909/909)`, `Resolving deltas: 100% (449/449), done.` 이후 WSL 셸 프롬프트 복귀.
- 판정: **개인 Fork 저장소 WSL2 복제 성공 PASS**. 이번 단계에서 Linux 5.10 커널 자체 빌드, Android boot.img, Debian rootfs 이미지 생성은 미실시.
- 다음 호스트 전용 읽기 명령: `ls -la ~/soc-project/e85096-dvs-bringup/tools/linux510`로 Linux 부팅 도구 구성 확인.
- 안전: 본 작업은 호스트 Git clone만 수행했으며 보드 eMMC, U-Boot 설정, 파티션에는 변경 없음.

## EXP-019: WSL2 Linux 5.10 boot/rootfs 보조도구 확인

- 날짜: 2026-11-13 (KST)
- 사용자 직접 실행: `ls -la ~/soc-project/e85096-dvs-bringup/tools/linux510`
- 실측: 사용자 WSL2 화면에 `build-bootimg.sh`, `build-rootfs.sh`, `mkbootimg_v2.py`, `init`, `modules.stage1`, `autoload.deny`, `vendor_boot_module_order_s5e3830.cfg`, `ov5647-cap.py`, `raw10-view.py` 등 존재.
- 판정: **개인 Fork의 Linux 5.10 보조 도구 복제 및 파일 존재 확인 PASS**. 이 단계에서 kernel Image, .ko 모듈, Device Tree 바이너리, Debian rootfs, 완성된 boot.img 생성/복구는 미수행.
- 교수님 `tools/linux510/build-bootimg.sh` 실제 코드 확인: LK용 Android boot.img header v2 빌더이며 컨테이너 `/o`에 `include/config/kernel.release`, `modules.order`, `arch/arm64/boot/Image`, `arch/arm64/boot/dts/exynos/s5e3830.dtb` 및 `board/erd/s5e3830-erd3830.dtbo` 같은 선행 커널 빌드 산출물을 요구함. `/b/mmcblk0p15.img.gz` 백업이 없으면 `restore-android` 기능을 제공하지 못함.
- 현재 학생 장비는 이미 U-Boot이므로 LK에서 부팅되는 교수님 이미지 빌더를 변경 없이 적용하거나 eMMC boot/userdata 파티션에 기록해서는 안 됨.
- 다음 호스트 안전 점검: `docker --version`으로 WSL2에 Docker CLI가 있는지 확인(호스트 상태만 조회). 이후 Docker daemon과 커널 소스 확보, 빌드 도구 체계 검증 필요.

## EXP-020: WSL2 Docker CLI 상태 확인 (사용자 실험)

- 날짜: 2026-11-13 (KST)
- 사용자 직접 실행: `docker --version` (WSL2 Ubuntu 셸).
- 실제 화면: `Command 'docker' not found, but can be installed with:`와 `sudo apt install docker.io`, `sudo apt install podman-docker` 설치 후보 출력.
- 판정: **현재 WSL2 Ubuntu 셸에서 Docker CLI 사용 불가**. Docker daemon, Docker Desktop의 설치 여부 및 WSL integration 상태는 이 한 명령으로 확정할 수 없음.
- 아직 하지 않은 작업: Docker 설치, vendor Linux 5.10 kernel 소스 확보/빌드, initramfs/DTB/boot.img/rootfs 작성 및 보드 플래싱.
- 안전한 종료: 현재 보드는 U-Boot `=>`에서 대기하고 기록 작업이 없으므로 Minicom을 Ctrl+A, X, Yes로 닫은 뒤 보드 전원 분리 가능. 별도 Ubuntu 셸 `exit`, PowerShell 종료. 다음 실습에 환경 확인부터 이어서 진행.
- 용어: 보고서 및 안내에서는 특정 개인을 반복 지칭하지 않고 `실습 참고 저장소`, `제공된 Linux 5.10 소스`를 사용한다.

## EXP-021: WSL2 호스트 빌드 환경 재확인

- 날짜: 2026-11-27 (KST)
- 사용자 직접 실행: `uname -m`, `df -h "$HOME"`, `free -h`, `docker --version`.
- 실제 화면: `x86_64`; `/dev/sdd` mounted on `/`, size 1007G, used 3.3G, avail 953G, use 1%; RAM 7.7Gi total, 7.3Gi available; swap 2.0Gi total, unused; `Command 'docker' not found`.
- 로그인 안내에 WSL kernel headers 경로의 96 MB 영역 사용률 100%가 표시됨. 전체 WSL 루트 파일시스템의 공간 부족을 뜻하지 않음.
- 판정: 호스트 환경 조회 PASS; Docker CLI 사용 불가. Docker Desktop/daemon 상태, 실제 Windows VHD 저장 드라이브 여유 공간은 미확인.
- WSL 가상 디스크의 953G 여유 표시를 실제 Windows 물리 디스크의 여유로 간주하지 않음. 공식 참고: https://learn.microsoft.com/en-us/windows/wsl/disk-space
- x86_64 호스트와 ARM64 대상의 차이를 고려해 커널은 크로스 컴파일, ARM64 사용자 공간 구성은 필요 시 에뮬레이션을 이용하는 방향을 검토. 실제 빌드 방법은 소스와 도구 확인 후 결정.
- 다음: WSL에서 `df -h /mnt/c`, `ps -p 1 -o comm=`, `nproc`로 Windows C: 여유 공간, init/systemd 여부, 가용 논리 CPU 수 조회. 필요하면 WSL VHD의 실제 저장 위치도 확인. 설치 및 빌드는 아직 진행하지 않음.
- 보드는 전원 OFF 유지하도록 안내. eMMC/부트로더 쓰기 없음. Linux/OV5647 실기기 검증 상태 변화 없음.

## EXP-022: Windows 저장 공간 및 WSL 서비스/CPU 확인

- 날짜: 2026-11-27 (KST)
- 사용자 직접 실행: `df -h /mnt/c`, `ps -p 1 -o comm=`, `nproc` (WSL2 Ubuntu).
- 실측: C: 222G total, 202G used, 21G available, 91% used; PID 1 `systemd`; 가용 논리 CPU 4개.
- 판정: 호스트 상태 조회 PASS. systemd 동작 확인, Docker 설치/실행 미검증. Windows C: 여유 공간이 작으므로 WSL VHD 실제 위치 및 다른 드라이브의 공간 확인 전 대규모 패키지 설치/커널 빌드는 보류.
- WSL 내부 953G 여유는 물리 디스크 여유가 아님. 이번 작업을 위한 여유 공간 권장치 50G 이상(가능하면 80~100G)은 계획 추정치이지 공식 최소 요구 사항이 아님.
- 다음: Windows PowerShell에서 `Get-PSDrive -PSProvider FileSystem` 및 `Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss\*' | Select-Object DistributionName,BasePath`로 다른 드라이브와 Ubuntu VHD 저장 위치를 조회. 파일 삭제, WSL 이동, Docker 설치는 아직 하지 않음.
- 보드 전원 OFF 유지. eMMC/부트로더 변경 없음.

## EXP-023: D 드라이브 저장 공간 확인 및 Docker 설치 방안 결정

- 날짜: 2026-11-27 (KST)
- 사용자 직접 실행: `df -h /mnt/d` (WSL2 Ubuntu).
- 실제 출력: D: 586G total, 23G used, 564G available, 4% used.
- 사용자는 기존 WSL 환경이 D 드라이브에서 실행 중이라고 설명함. VHDX의 실제 등록 경로는 이번 출력만으로 확인된 것이 아님.
- 판정: D 드라이브 공간 충분. WSL VHDX가 D에 있는 경우 기존 배포판을 이동할 필요 없음. C: 21G 여유라는 이유만으로 빌드를 보류하지 않음.
- 다음 단계: 기존 Ubuntu 배포판의 `docker.io` 패키지를 APT로 설치 (`sudo apt update && sudo apt install docker.io`). 별도 Docker Desktop 설치 또는 Docker 공식 저장소 추가는 이번 단계에서 하지 않음. 설치 후 Docker daemon 및 컨테이너 실행을 별도로 검증할 예정. Ubuntu 패키지 참조: https://packages.ubuntu.com/noble/docker.io
- 보드 전원 OFF 유지. 설치 성공, ARM64 컨테이너 실행, 커널 빌드, 보드 부팅 및 OV5647은 아직 미검증.

## EXP-024: WSL2 Ubuntu Docker 패키지 설치 (2026-11-27)

- 사용자 실행: `sudo apt update && sudo apt install docker.io`.
- 사용자 제공 설치 완료 화면: `Setting up docker.io (29.1.3-0ubuntu3~24.04.2)`, docker 그룹 생성, `docker.service` 및 `docker.socket` systemd 활성화 링크 생성, 패키지 처리 후 셸 프롬프트 복귀. 화면에 설치 오류는 나타나지 않음.
- 판정: Docker 패키지 설치 완료 확인. Docker 데몬의 실제 실행, Docker API 및 컨테이너 구동은 아직 미검증. 설치된 docker 그룹에 사용자를 추가하는 설정은 수행하지 않음.
- 다음 호스트 검증 명령: `docker --version`, `systemctl is-active docker`, `sudo docker run --rm hello-world`. hello-world 이미지는 호스트에 다운로드될 수 있으며, 컨테이너는 종료 후 삭제됨.
- Linux 5.10 빌드, ARM64 컨테이너 실행 및 실제 보드 부팅/OV5647 구동은 아직 미완료. 보드는 전원 OFF 유지.

## EXP-025: Docker 서비스 및 AMD64 컨테이너 실행 검증 (2026-11-27)

- 사용자 실행: `docker --version`, `systemctl is-active docker`, `sudo docker run --rm hello-world`.
- 사용자 제공 화면: `active`, `hello-world:latest` 이미지 다운로드 성공, `Hello from Docker!`, 설치 정상 동작 안내 및 `(amd64)` 표시, 셸 프롬프트 복귀. 이번 화면의 상단에는 CLI 버전 출력이 보이지 않으므로 29.1.3은 EXP-024의 설치 패키지 버전 근거로 기록함.
- 판정: Docker 서비스 실행, Docker Hub 연결/이미지 다운로드, AMD64 테스트 컨테이너 실행 PASS. ARM64 에뮬레이션, ARM64 크로스 컴파일, Linux 5.10 및 보드 부팅은 미검증.
- 다음 호스트 검증: `sudo docker run --rm --platform linux/arm64 ubuntu:22.04 uname -m`. 실습 참고 저장소의 이미지 제작 스크립트가 사용하는 Ubuntu 22.04 ARM64 사용자 공간 실행 여부를 먼저 확인. `aarch64`가 예상 결과이며 `exec format error` 발생 시 ARM64 에뮬레이션 환경을 추가 구성할 예정. 아직 ARM64 지원을 성공으로 기록하지 않음. 참고: https://docs.docker.com/build/building/multi-platform/
- 커널 빌드는 가능한 한 x86-64 호스트에서 ARM64 크로스 컴파일을 사용하고, QEMU는 ARM64 사용자 공간 구성에 필요한 경우 활용하는 방향. 보드 전원 OFF, eMMC 변경 없음.

## EXP-026: ARM64 컨테이너 최초 실행 및 아키텍처 불일치 확인 (2026-11-27)

- 사용자 실행: `sudo docker run --rm --platform linux/arm64 ubuntu:22.04 uname -m`.
- 사용자 화면에서 Ubuntu 22.04 이미지 다운로드 성공 이후 `exec /usr/bin/uname: exec format error` 출력, WSL 셸 복귀 확인.
- 판정: ARM64 이미지 다운로드 PASS, ARM64 컨테이너 실행 FAIL. 앞서 검증한 Docker 서비스와 AMD64 컨테이너 실행은 PASS 유지.
- 원인 추정: x86-64 WSL 호스트에서 ARM64 사용자 공간 실행을 위한 QEMU/binfmt_misc 등록이 없거나 유효하지 않음. 등록 상태 자체는 아직 확인하지 않았음.
- 다음: WSL2 Ubuntu에 APT로 `qemu-user-static` 설치 후 `cat /proc/sys/fs/binfmt_misc/qemu-aarch64`로 등록 상태 확인, 같은 ARM64 컨테이너 명령을 재실행. `enabled`, flags에 `F` 포함 여부와 `aarch64` 출력 검증 예정. 성공 전까지 ARM64 환경 미검증으로 유지.
- 참고: https://docs.docker.com/build/building/multi-platform/ 및 https://packages.ubuntu.com/noble-updates/qemu-user-static
- QEMU 사용자 모드 에뮬레이션은 ARM64 사용자 공간 이미지 제작에 활용하며 커널은 별도의 ARM64 크로스 컴파일로 빌드할 계획. 보드 전원 OFF 유지, eMMC 변경 없음.

## EXP-027: QEMU 및 ARM64 컨테이너 실행 재검증 (2026-11-27)

- 사용자 실행: `sudo apt install qemu-user-static`, `cat /proc/sys/fs/binfmt_misc/qemu-aarch64`, `sudo docker run --rm --platform linux/arm64 ubuntu:22.04 uname -m`.
- 화면에서 qemu-user-static 패키지 `1:8.2.2+ds-0ubuntu1.18` 설치 완료, binfmt_misc `enabled`, interpreter `/usr/libexec/qemu-binfmt/aarch64-binfmt-P`, flags `POF` 확인. 재실행 출력 `aarch64`.
- 판정: **ARM64 사용자 공간 에뮬레이션/테스트 컨테이너 실행 PASS**. EXP-026의 exec format error 해결. 실제 이미지 제작 스크립트 전체 실행, ARM64 커널 크로스 컴파일, Linux 부팅, 센서 구동은 미검증.
- 제공된 부팅 환경 구성 파일의 `E85096-OV5647-VENDOR510-DEBIAN-PLAN.md`에는 Android 13 기반 vendor Linux 5.10 및 `erd3830_t_defconfig`, `E85096-LINUX510-BOOT.md`에는 Image, DTB, DTBO 및 모듈 산출물 요구 사항이 기록되어 있음. 공개 Linaro E850-96 커널 GitLab의 `android-exynos-5.10-linaro` 브랜치를 후보로 확인(실제 사용자 PC에서의 clone과 참조 커밋 일치 여부 미검증).
- 다음 호스트 작업: `cd ~/soc-project && git clone --depth 1 --single-branch --branch android-exynos-5.10-linaro https://gitlab.com/Linaro/96boards/e850-96/kernel.git linux510-vendor` 후 커밋, 커널 버전, defconfig 및 빌드 설정을 확인. 기존 U-Boot/참고 저장소 파일은 변경하지 않음. 정확한 Clang 버전 및 빌드 의존성은 해당 소스의 설정을 확인한 뒤 결정.
- 보고서: 4.2절에 QEMU 기반 ARM64 사용자 공간 실행 환경 구성 내용만 추가하고 단순 설치/테스트 화면은 생략. 보드 전원 OFF, eMMC 변경 없음.

## EXP-028: Exynos850 벤더 Linux 5.10 소스 복제 (2026-11-27)

- 사용자 실행: `cd ~/soc-project` 후 `git clone --depth 1 --single-branch --branch android-exynos-5.10-linaro https://gitlab.com/Linaro/96boards/e850-96/kernel.git linux510-vendor`.
- 사용자 제공 화면: 78,449개 객체 수신 완료(213.13 MiB), 6,389개 델타 처리 완료, 74,117개 파일 업데이트 완료 및 셸 프롬프트 복귀.
- 판정: 공개 Linaro E850-96 벤더 커널 브랜치의 로컬 복제 PASS. 정확한 HEAD 커밋, 커널 버전, 참조 실습 커밋과의 일치 여부, 빌드 구성 및 도구 요구사항은 미검증. shallow clone이므로 전체 이력은 포함되지 않음.
- 다음 호스트 조회: `cd ~/soc-project/linux510-vendor`, `git log -1 --format='%H%n%s'`, `make -s kernelversion`, `find arch/arm64/configs -name '*erd3830*' -print`, `cat build.config.erd3830_t`로 버전/구성 확인. 빌드와 소스 수정은 아직 미수행.
- 보고서: 4.3절에서 벤더 커널 소스와 대상 보드 설정을 다룸. 단순 복제 화면은 생략 가능. 보드 전원 OFF 유지, eMMC 및 U-Boot 변경 없음.

## EXP-029: Linux 5.10.157 소스 버전 및 ERD3830 빌드 설정 확인 (2026-11-27)

- 사용자 실행: `git log -1 --format='%H%n%s'`, `make -s kernelversion`, `find arch/arm64/configs -name '*erd3830*' -print`, `cat build.config.erd3830_t` (linux510-vendor).
- HEAD: `3b6b9ca5103485746684be1921bc01c0c04c8420`, `[FIXES] exynos-ufcc: Fix NULL pointer dereference on init fail`; kernelversion `5.10.157`. 참고 부팅 기록의 `5.10.157-00010-g3b6b9ca51034-dirty`와 커밋 접두사가 일치. 동일 기반 소스로 판단할 강한 근거이나 참조 빌드의 패치 및 최종 .config까지 동일하지는 않음.
- 발견 파일: `erd3830_t_mali.cfg`, `erd3830_tu_mr_mali.cfg`, `erd3830_tu_mr_defconfig`, `erd3830_t_defconfig`.
- 빌드 설정: `DEFCONFIG=erd3830_gki_defconfig`, `FRAGMENT_CONFIG=erd3830_t_defconfig`, `GKI_DEFCONFIG=gki_defconfig`, `MALI_CONFIG=erd3830_t_mali.cfg`, `USE_MERGE_CONFIG=1`, `TARGET_SOC=s5e3830`, `BUILD_KERNEL_MODULES=true`, `DTBO_MERGE_OUTPUT=true`, `MAKE_GOALS`에 dtbs 포함. 합성 defconfig 생성 방법 및 실제 .config는 미검증.
- Android 기본 빌드 설정에 `BOARD_BOOT_HEADER_VERSION=4`, `BOOT_IMAGE_HEADER_VERSION=4`, AVB 및 Android 전용 initramfs 관련 변수가 포함됨. 이는 원래 Android BSP 패키징 설정으로, 실습에서 사용할 v2 이미지 패키징과 구분. v4 빌드/플래싱 또는 해당 변수를 변경하지 않음.
- 참고 저장소의 `docs/E85096-LINUX510-BOOT.md`에는 Android Clang 14.0.7 (`clang-r450784e`), `ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__` 등이 기록되어 있음. 해당 도구 확보 및 일치 여부 미검증.
- 다음: `cat build.config.common build.config.aarch64`, `ls -l build.config.gki*`, `ls -l arch/arm64/configs/{gki_defconfig,erd3830_gki_defconfig,erd3830_t_defconfig,erd3830_t_mali.cfg}`로 상위 빌드 설정과 실제 파일을 확인하여 GKI 설정 병합 및 툴체인 준비 방안을 결정. 커널 빌드/패치 적용 및 이미지 제작은 아직 미실행. 보드 전원 OFF, eMMC 변경 없음.

## EXP-030: 공통 ARM64 빌드 설정과 GKI fragment 파일 확인 (2026-11-27)

- 사용자 실행: `cat build.config.common build.config.aarch64`, `ls -l build.config.gki*`, `ls -l arch/arm64/configs/{gki_defconfig,erd3830_gki_defconfig,erd3830_t_defconfig,erd3830_t_mali.cfg}`.
- 실제 출력: `LLVM=1`, `ARCH=arm64`, `KMI_GENERATION=4`, `KCFLAGS="${KCFLAGS} -D__ANDROID_COMMON_KERNEL__"`, `CLANG_PREBUILT_BIN=prebuilts/clang/host/linux-x86/clang-${CLANG_VERSION}/bin`, `HERMETIC_TOOLCHAIN=${HERMETIC_TOOLCHAIN:-1}`, `MAKE_GOALS`에 Image/modules. 이전 ERD3830 설정에서 dtbs 추가. 공통 설정은 별도 `build.config.constants`를 참조.
- `gki_defconfig`(18188 bytes), `erd3830_t_defconfig`(1048 bytes), `erd3830_t_mali.cfg`(1951 bytes) 존재. `erd3830_gki_defconfig`는 현재 checkout의 해당 경로에서 찾지 못함. `USE_MERGE_CONFIG=1` 및 GKI/FRAGMENT/MALI 설정으로 보아 빌드 시 통합 설정을 생성할 가능성이 높으나, 벤더 빌드 스크립트의 실제 병합 순서와 생성 절차는 아직 확인되지 않음. 누락을 소스 복제 오류로 단정하지 않음.
- Android 공통 커널은 config fragment 병합 도구를 제공함: https://android.googlesource.com/kernel/configs/ . 이는 특정 벤더 병합 순서를 입증하지 않음.
- 다음 호스트 조회: `cat build.config.constants build.config.gki build.config.gki.aarch64`, `git grep -n -E 'USE_MERGE_CONFIG|FRAGMENT_CONFIG|MALI_CONFIG|erd3830_gki_defconfig' -- '*.sh' AndroidKernel.mk Makefile | head -n 60`, `command -v clang clang-14 ld.lld llvm-strip aarch64-linux-gnu-gcc arm-linux-gnueabi-gcc`로 구체적인 도구 버전, 병합 구현과 기존 설치 도구 확인. 출력이 없으면 해당 범위에 일치 항목이 없다는 뜻이며 외부 Android 빌드 저장소 의존 여부를 별도로 검토.
- 판정: 공통 설정 및 fragment 존재 확인 PASS. 최종 `.config`, 정확한 컴파일러 버전, 빌드 및 Linux 부팅 미검증. 소스 수정, 보드 전원 인가, eMMC 기록 없음. 보고서 4.3절에 기술적 설정 구조를 추가하되 실제 병합 전 완료로 표현하지 않음.

## EXP-031: Android Clang 리비전 및 기존 툴체인 확인 (2026-11-27)

- 사용자 실행: `cat build.config.constants build.config.gki build.config.gki.aarch64`, `git grep -n -E 'USE_MERGE_CONFIG|FRAGMENT_CONFIG|MALI_CONFIG|erd3830_gki_defconfig' -- '*.sh' AndroidKernel.mk Makefile | head -n 60`, `command -v clang clang-14 ld.lld llvm-strip aarch64-linux-gnu-gcc arm-linux-gnueabi-gcc`.
- 실측: `BRANCH=android13-5.10`, `CLANG_VERSION=r450784e`, GKI 기본 설정과 KMI/ABI 및 GKI 이미지 패키징 관련 설정. 지정한 검색 범위의 병합 구현 출력 없음. `command -v`의 유일한 출력 `/usr/bin/aarch64-linux-gnu-gcc`.
- 판정: 소스가 요구하는 Android Clang 리비전 확인 PASS. 기존 ARM64 GCC 경로 확인 PASS. Clang/LLD/llvm-strip/ARM32 GCC가 현재 검색 경로에 없음; 시스템 전체 미설치라고 단정하지 않음. 실제 defconfig 병합 방식, LLVM 실행 및 커널 빌드는 미검증.
- AOSP 공식 도구 소스의 커밋 `5538393cf30cb39da6d53730a9b85f36958230da`는 `clang-r450784e` (Android Clang 14.0.7, build 8508608)를 추가한 기록: https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+/5538393cf30cb39da6d53730a9b85f36958230da . 다운로드 후보는 해당 커밋의 단일 Clang 디렉터리 Gitiles archive. 실제 압축 파일 다운로드 및 실행은 미검증.
- 다음: 호스트 Linux 홈의 `~/soc-project/toolchains/clang-r450784e`에 정확한 x86-64 실행용 Android LLVM 툴체인을 별도로 확보하고 `bin/clang --version`, `bin/ld.lld --version`, `bin/llvm-strip --version` 확인. 기존 U-Boot/GCC/PATH의 영구 변경 없음. 다운로드 실패 또는 런타임 의존성 오류 시 결과 확인 후 다른 공식 확보 방식 또는 호환 컨테이너를 검토.
- 보고서: 4.3절에 BRANCH와 Clang 리비전 선정 근거를 포함하되 실제 도구 확보 성공/빌드 성공은 이후 기록. 보드 전원 OFF 및 eMMC 쓰기 금지 유지.

## EXP-032: 지정된 Android Clang/LLVM 툴체인 확보 및 실행 검증 (2026-11-27)

- 사용자 실행: AOSP 공식 Gitiles archive (commit `5538393cf30cb39da6d53730a9b85f36958230da`, `clang-r450784e` 디렉터리) 다운로드 및 압축 해제. 저장 위치 `~/soc-project/toolchains/clang-r450784e`.
- 사용자 화면: 535M 다운로드 완료. `bin/clang --version` 출력 Android build 8508608, based on r450784e, clang version 14.0.7, default target x86_64-unknown-linux-gnu. `bin/ld.lld --version`: LLD 14.0.7. `bin/llvm-strip --version`: LLVM 14.0.7git. 세 도구 실행 성공, 셸 복귀.
- 판정: **소스 지정 Android LLVM 리비전 확보 및 호스트 실행 PASS**. ARM64 대상 커널 컴파일 및 링크 자체는 아직 미검증. 기존 GCC/U-Boot 환경과 별도 경로 사용, 영구 PATH 변경 미수행.
- 다음: WSL2에서 `sudo apt install build-essential bc bison flex libssl-dev libelf-dev libncurses-dev dwarves device-tree-compiler cpio kmod rsync gcc-arm-linux-gnueabi binutils-arm-linux-gnueabi`로 커널 빌드용 호스트 패키지 및 ARM32 호환 도구를 확보. 이후 실제 로컬 config fragment와 merge_config.sh를 확인하고 별도 O= 출력 디렉터리에서 후보 .config 생성 및 의존성 검증. 정확한 벤더 병합 순서/참조 .config 재현 여부는 미확인. 일반 Kbuild 방식은 https://docs.kernel.org/5.18/kbuild/llvm.html 참조.
- 보고서: 4.3절의 Clang 선정 근거 문장을 도구 확보 및 버전 확인 완료로 갱신. 단순 설치 캡처는 생략. 보드 전원 OFF 유지, eMMC 변경 없음.

## EXP-033: 커널 빌드 의존성 설치 및 초기 설정 병합 준비 (2026-11-27 KST)

- 사용자 실행: `sudo apt install build-essential bc bison flex libssl-dev libelf-dev libncurses-dev dwarves device-tree-compiler cpio kmod rsync gcc-arm-linux-gnueabi binutils-arm-linux-gnueabi`.
- 사용자 제공 화면에서 cpio, ARM32 binutils/GCC 및 관련 라이브러리, libelf-dev, pahole, dwarves 등의 패키지 설정 완료와 셸 프롬프트 복귀를 확인. 화면에 설치 오류는 나타나지 않음. 모든 의존성의 실제 빌드 호환성은 아직 미검증.
- 다음 단계: `~/soc-project/linux510-out`을 별도 출력 디렉터리로 사용하고, 기존 .config가 있는 경우 덮어쓰지 않음. 커널 트리의 `scripts/kconfig/merge_config.sh -m -O`에 `gki_defconfig`, `erd3830_t_defconfig`, `erd3830_t_mali.cfg`를 순서대로 입력해 후보 .config를 생성한 뒤 요청 설정을 `config.requested`로 보존하고, Android Clang r450784e를 해당 작업의 PATH 앞에 추가하여 ARM64/LLVM/LLVM_IAS/CROSS_COMPILE/TARGET_SOC/KCFLAGS 설정으로 `make O=... olddefconfig`를 수행할 예정. 병합 및 Kconfig 로그 보존.
- 이 병합 순서는 확인된 빌드 변수에 기반한 초기 검증용 구성 방안이며 원래 벤더 전체 빌드 시스템의 정확한 병합 구현을 재현했다고 단정하지 않음. 실제 최종 설정 및 커널 빌드 성공은 아직 미검증.
- 생성 후 MODULES, BLK_DEV_INITRD, DEVTMPFS, DEVTMPFS_MOUNT, MMC, MMC_BLOCK, MMC_DW, MMC_DW_EXYNOS, EXT4_FS, I2C, MEDIA_SUPPORT 설정값 조회 예정. 보드 전원 OFF 유지. 소스 패치, 플래싱 및 eMMC 변경 없음.

## EXP-034: GKI/ERD3830/Mali 초기 커널 설정 병합 및 olddefconfig 완료 (2026-11-27 KST)

- 사용자 실행: 별도 `~/soc-project/linux510-out` 출력 디렉터리에서 `scripts/kconfig/merge_config.sh -m -O`로 `gki_defconfig`, `erd3830_t_defconfig`, `erd3830_t_mali.cfg` 순서의 설정을 병합하고, 지정 Android Clang/ARM64 환경에서 `make O=... olddefconfig` 수행.
- 화면 실측: 세 설정 파일 병합, `configuration written to .config`, make 출력 디렉터리 정상 종료, `ls -lh`에서 `.config` 크기 187K 표시 확인. **초기 커널 설정 생성 PASS.** 전체 커널/모듈/DTB 빌드는 아직 미실행. 원래 벤더 빌드의 최종 설정과 동일하다고 단정하지 않음.
- 입력 설정과 결과의 비교를 위해 `config.requested`, `merge-config.log`, `olddefconfig.log`를 보존하도록 실행 명령을 구성했음. 이 파일들의 개별 내용은 아직 직접 확인하지 않음.
- 참고 저장소의 `tools/linux510/modules.stage1` 및 `modules/ov5647-pablo/apply.sh` 검토: 초기 모듈 적재에 eMMC, I2C, PMIC, 핀 제어 등이 필요하며 OV5647 추가 스크립트는 `CONFIG_CAMERA_CIS_OV5647_OBJ=m` 및 `CAMERA_CIS_SELECT` 의존성, 센서 ID, CIS 소스와 보드 DT include를 수정함. 아직 패치 적용하지 않음.
- 다음: `scripts/config --file "$CFG" --state`를 사용해 생성된 .config의 initramfs/devtmpfs, 저장장치/파일시스템, UART, I2C, 카메라 관련 설정을 읽기 전용으로 조회. `y`, `m`, `n`, `undef` 구분 후 변경 필요 사항 결정. 보고서 4.4절에 실제 설정 생성 과정 기록. 보드 전원 OFF, eMMC/U-Boot 변경 없음.

## EXP-035: 초기 Kconfig의 필수 하드웨어 기능 점검 (2026-11-27 KST)

- 사용자 실행: `scripts/config --file ~/soc-project/linux510-out/.config --state`로 지정된 커널 옵션 조회.
- 실제 결과 y: MODULES, BLK_DEV_INITRD, RD_GZIP, TMPFS, MMC, MMC_BLOCK, EXT4_FS, SERIAL_SAMSUNG, SERIAL_SAMSUNG_CONSOLE, I2C, MEDIA_SUPPORT, VIDEO_DEV. n: DEVTMPFS, MMC_DW, PINCTRL_SAMSUNG, MODULE_SIG_FORCE, TRIM_UNUSED_KSYMS. undef: DEVTMPFS_MOUNT, MMC_DW_EXYNOS, I2C_EXYNOS5, CAMERA_CIS_SELECT, CAMERA_CIS_OV5647_OBJ.
- 판정: 설정 조회 PASS, 초기 후보 설정의 SoC 드라이버 구성 불충분. 일반 MMC/I2C/미디어 지원과 실제 Exynos 하드웨어 드라이버 지원은 구별해야 함. `undef`는 .config에 해당 항목이 없다는 뜻이며 소스 자체의 부재 또는 하드웨어 실패를 증명하지 않음. OV5647 추가 패치는 아직 적용하지 않음.
- 정확한 벤더 병합 절차 및 Kconfig 의존성 미확인. 공개 GitLab의 해당 커밋 설정 파일에 대한 웹 직접 조회는 실패했으므로 로컬 소스를 확인해야 함. 임의로 모든 드라이버를 강제로 활성화하지 않음.
- 다음: `config.requested`와 `.config`의 SoC 및 주요 드라이버 항목을 비교, ERD3830 fragment 실제 내용 및 로컬 Kconfig 정의/의존성 조회, 필요한 설정이 포함된 추가 설정 파일 후보 검색. 그 후 변경할 항목과 y/m 여부 결정. 소스 수정, 커널 빌드, eMMC 쓰기 없음. 보드 전원 OFF 유지.

## EXP-036: Exynos 전용 드라이버의 Kconfig 의존성 확인 (2026-11-27 KST)

- 사용자 제공 `git grep -n -A 8 ...` 실제 출력에서 `arch/arm64/Kconfig.platforms`의 ARCH_EXYNOS 정의 및 COMMON_CLK_SAMSUNG, PINCTRL, PINCTRL_EXYNOS select 확인. ARM32의 별도 ARCH_EXYNOS 정의와 구분함.
- I2C_EXYNOS5: OF 및 (ARCH_EXYNOS || COMPILE_TEST) 의존, ARCH_EXYNOS에서 default y. MMC_DW_EXYNOS: MMC_DW 의존, MMC_DW_PLTFM select. PINCTRL_SAMSUNG: OF_GPIO 의존. CAMERA_CIS_SELECT: EXYNOS_DEVICE_CAMERA_MODULE 의존.
- 사용자 터미널 `(END)`는 Git pager 출력 종료 화면으로 판단. `q`로 종료 안내, 이후 `git --no-pager grep` 사용. 앞서 요청한 ERD3830 fragment 원문 및 설정 파일 검색 결과는 이번 사용자 메시지에 포함되지 않음.
- 판정: 주요 Kconfig 의존성 확인 PASS. 실제 ARCH_EXYNOS 등 상위 설정의 활성화 상태 및 병합 전후 차이는 아직 미확인. 의존성 확인만으로 특정 원인을 확정하지 않음.
- 다음: `config.requested`와 `.config`에서 ARCH_EXYNOS, OF, OF_GPIO, PINCTRL, PINCTRL_EXYNOS, MMC_DW, MMC_DW_EXYNOS, I2C_EXYNOS5, EXYNOS_DEVICE_CAMERA_MODULE, CAMERA_CIS_SELECT 등의 상태 비교 및 `erd3830_t_defconfig` 원문 확인. 추가 설정 파일 검색은 pager 없이 수행. 커널 설정 변경 및 빌드는 아직 보류. 보드 전원 OFF 유지.

## EXP-037: 병합 전후 설정 비교 및 Exynos 플랫폼 누락 확인 (2026-11-27 KST)

- 사용자 제공 `config.requested`와 `linux510-out/.config` 비교 결과: ARCH_EXYNOS, OF, OF_GPIO, PINCTRL, PINCTRL_EXYNOS, PINCTRL_SAMSUNG, MMC_DW, MMC_DW_EXYNOS, I2C_EXYNOS5, EXYNOS_DEVICE_CAMERA_MODULE, CAMERA_CIS_SELECT 모두 병합 직후 undef. olddefconfig 이후 OF/OF_GPIO/PINCTRL=y, ARCH_EXYNOS/PINCTRL_SAMSUNG/MMC_DW=n, 나머지 undef.
- 판정: 병합 직후 입력에서 위 옵션을 명시하지 않았고 ARCH_EXYNOS 비활성화가 확인됨. I2C_EXYNOS5 등의 Exynos 전용 Kconfig 의존성 미충족을 설명하는 중요한 근거. 단, MMC_DW 및 카메라 등 모든 옵션의 누락 원인을 ARCH_EXYNOS 하나로 확정하지 않음. 초기 설정 후보는 대상 보드용으로 불충분.
- 기존 사용자 메시지에 `erd3830_t_defconfig` 원문 및 다른 설정 파일 검색 출력은 미포함. 현재 확보한 벤더 GitLab의 정확한 커밋에서 해당 파일/디렉터리를 직접 웹 조회했으나 응답을 얻지 못함. 참고 저장소의 CONFIG_ARCH_EXYNOS 코드 검색도 결과 없음. 따라서 사용자 로컬 소스에서 추가 설정 조각을 확인해야 함.
- 다음 읽기 전용 조회: `cat arch/arm64/configs/erd3830_t_defconfig`, `git ls-files fragments`, `git --no-pager grep -n -E '^CONFIG_(ARCH_EXYNOS|MMC_DW_EXYNOS|PINCTRL_SAMSUNG|I2C_EXYNOS5|EXYNOS_DEVICE_CAMERA_MODULE|CAMERA_CIS_SELECT)=[ym]' -- arch/arm64/configs fragments`. 다른 보드 설정이나 원래 Android-Q 절차를 5.10에 임의 적용하지 않음. 확인된 보드용 설정을 우선 병합한 뒤 필요한 추가 옵션 결정.
- 기존 `.config` 및 `config.requested` 보존. 소스/설정 변경, 커널 빌드 및 보드/eMMC 작업 없음. 보고서 4.4절은 실제 수정과 재검증 후 전후 비교로 정리할 예정.

## EXP-038: Exynos SoC 기본 설정 파일 후보 발견

- 사용자 추가 제공: 이전 `cat arch/arm64/configs/erd3830_t_defconfig` 및 `git grep -l` 출력. ERD3830 T fragment는 SOC_EXYNOS3830_ANDROID_VERSION_T=y와 USB, 오디오, 카메라 CIS/ACT/FLASH, MUIC/PDIC/PMIC 관련 추가 설정을 포함. ARCH_EXYNOS, MMC_DW_EXYNOS, PINCTRL_SAMSUNG, I2C_EXYNOS5, CAMERA_CIS_SELECT는 제시된 fragment에서 직접 정의되지 않음.
- 검색 결과: `arch/arm64/configs/defconfig`, `arch/arm64/configs/hikey960_gki.fragment`, `arch/arm64/configs/s5e3830-base_defconfig`. 이 중 s5e3830-base_defconfig는 대상 SoC에 해당하는 기본 설정 후보로 선정. grep -l 결과만으로 어느 옵션이 포함되는지 전부 확정할 수 없음.
- 다음 읽기 전용 확인: `wc -l arch/arm64/configs/s5e3830-base_defconfig`; `grep -nE '^(CONFIG_|# CONFIG_)(ARCH_EXYNOS|SOC_EXYNOS3830|COMMON_CLK_SAMSUNG|OF|OF_GPIO|PINCTRL|PINCTRL_EXYNOS|PINCTRL_SAMSUNG|MMC_DW|MMC_DW_EXYNOS|I2C_EXYNOS5|EXYNOS_DEVICE_CAMERA_MODULE|CAMERA_CIS_SELECT|DEVTMPFS|DEVTMPFS_MOUNT)(=| is not set)' arch/arm64/configs/s5e3830-base_defconfig`; `git --no-pager grep -n 's5e3830-base_defconfig' -- 'build.config*'`.
- 기존 초기 설정의 원인 후보를 좁혔으나 실제 base 내용 및 공식 병합 순서는 미확인. 다음 출력 확인 후 별도 후보 설정 병합 및 olddefconfig, 전후 비교 진행. 보드 전원 OFF, 커널 빌드/플래싱 미수행.

## EXP-039: 누락된 Exynos3830 기본 설정 확인 및 수정 후보 구성 계획 (2026-11-27 KST)

- 사용자 실행: `wc -l arch/arm64/configs/s5e3830-base_defconfig`, 주요 CONFIG 항목 grep, `git --no-pager grep -n 's5e3830-base_defconfig' -- 'build.config*'`.
- 실제 출력: base 파일 237줄, line 3 `CONFIG_ARCH_EXYNOS=y`, line 7 `CONFIG_PINCTRL_SAMSUNG=m`, line 23 `CONFIG_I2C_EXYNOS5=m`, line 45 `CONFIG_MMC_DW=m`, line 46 `CONFIG_MMC_DW_EXYNOS=m`. build.config* 검색 출력 없음.
- 판정: EXP-035/037에서 누락된 5개 주요 설정의 벤더 기본 설정 파일 확인 PASS. 초기 병합에서 이 파일을 제외한 것이 해당 옵션을 명시하지 않았던 직접적 원인. 실제 Kconfig 적용 결과와 나머지 부팅/카메라 기능은 재검증 필요. build.config 검색만으로 공식 전체 빌드 시스템의 병합 순서를 확정하지 않음.
- 다음: 기존 `~/soc-project/linux510-out`은 변경하지 않고, 별도 `~/soc-project/linux510-out-base`에 `gki_defconfig` → `s5e3830-base_defconfig` → `erd3830_t_defconfig` → `erd3830_t_mali.cfg` 순서로 후보 설정을 병합. 이 순서는 공통→SoC→보드→GPU 설정에 기반한 실험 선택. `config.requested`, `merge-config.log`, `olddefconfig.log` 보존, 기존/신규 .config 상태 비교. 지정 Android Clang r450784e 및 ARM64 빌드 변수 유지. 기존 출력 및 소스 수정 없음. DEVTMPFS/카메라 추가 설정은 결과 확인 후 별도 적용.
- 현재 보드 전원 OFF, 커널 빌드와 Linux/OV5647 실제 동작 미검증. 보고서 4.4절은 재병합 검증 후 수정 전후 표로 정리.

## EXP-040: Exynos3830 기본 설정 추가 및 Kconfig 재검증 (2026-11-27 KST)

- 사용자 실행: 별도 `~/soc-project/linux510-out-base`에서 `gki_defconfig` → `s5e3830-base_defconfig` → `erd3830_t_defconfig` → `erd3830_t_mali.cfg` 병합 후 Android Clang r450784e/ARM64 환경의 `make O=... olddefconfig` 수행. 초기 `linux510-out` 유지.
- 실제 로그: PRINTK_CALLER=y가 base fragment에서 not set으로 재정의됨. Kconfig 경고 `override: reassigning to symbol EXYNOS_FLEXPMU_DBG`, `override: LTO_CLANG_THIN changes choice state`. 종료 시 `configuration written to .config`, 결과 크기 202K. 경고는 설정 생성을 중단시키지 않았지만 최종 선택값 및 빌드 호환성 확인 필요.
- 실제 수정 전→후: ARCH_EXYNOS n→y; PINCTRL_SAMSUNG n→m; PINCTRL_EXYNOS undef→y; I2C_EXYNOS5 undef→m; MMC_DW n→m; MMC_DW_EXYNOS undef→m; EXYNOS_DEVICE_CAMERA_MODULE undef→y; CAMERA_CIS_SELECT undef→y. DEVTMPFS n→n, DEVTMPFS_MOUNT undef→undef, CAMERA_CIS_OV5647_OBJ undef→undef.
- 판정: **SoC 기본 설정 추가 및 주요 설정 반영 PASS**. Kconfig 수준의 활성화 확인이며 실제 모듈 컴파일/적재, 하드웨어 제어 및 Linux 부팅은 미검증. 공식 벤더 전체 병합 순서와 일치 여부 역시 미확정.
- 제공된 `tools/linux510/init` 및 `docs/E85096-LINUX510-BOOT.md` 7.5~7.9 확인: 초기 /dev 관리를 위해 DEVTMPFS=y, DEVTMPFS_MOUNT=y를 사용한 구성 기록이 있으며 initramfs init은 devtmpfs를 직접 마운트하고 실패 시 tmpfs/mdev 대체 경로를 사용함. DEVTMPFS_MOUNT만으로 initramfs에서 /dev가 자동 마운트된다고 가정하지 않음.
- 다음 호스트 작업: `linux510-out-base/.config`를 `.config.before-devtmpfs`로 보존한 후 `scripts/config -e DEVTMPFS -e DEVTMPFS_MOUNT`, 동일한 ARM64 LLVM 환경에서 `olddefconfig` 수행. 변경 전후 diffconfig 및 DEVTMPFS/DEVTMPFS_MOUNT와 EXYNOS_FLEXPMU_DBG, PRINTK_CALLER, LTO_NONE/LTO_CLANG_THIN/LTO_CLANG_FULL 최종값 검토. 아직 수행하지 않음. OV5647 소스와 DT 패치는 이후 별도 적용 예정.
- 보고서 4.4절: 초기 설정에서 누락된 SoC base를 발견하고 추가한 원인 분석 및 실제 전후 비교 기록. 보드 전원 OFF, U-Boot/eMMC 변경 없음.

## EXP-041: devtmpfs 활성화 및 최종 설정값 확인 (2026-11-27 KST)

- 사용자 실행: `linux510-out-base/.config`를 `.config.before-devtmpfs`로 백업한 뒤 `scripts/config -e DEVTMPFS -e DEVTMPFS_MOUNT`, 동일 ARM64 Android LLVM 환경으로 `make O=... olddefconfig` 실행, `scripts/diffconfig` 비교.
- 실제 결과: `configuration written to .config`; diffconfig `DEVTMPFS n -> y`, `+DEVTMPFS_MOUNT y` 두 항목만 변경. 최종 DEVTMPFS=y, DEVTMPFS_MOUNT=y, PRINTK_CALLER=n, EXYNOS_FLEXPMU_DBG=m, LTO_NONE=n, LTO_CLANG_THIN=y, LTO_CLANG_FULL=n.
- 판정: 의도한 devtmpfs 설정 변경 및 Kconfig 반영 PASS. 실제 장치 노드 생성, 모듈 적재, ThinLTO 빌드 호환성은 미검증. 제공된 `tools/linux510/init`는 initramfs에서 devtmpfs를 직접 마운트하고 실패 시 tmpfs/mdev로 대체함. LTO/디버그 설정은 현재 값 유지.
- 다음: 제공된 `modules/ov5647-pablo/README.md`, `apply.sh`, 두 카메라 DTSI를 직접 검토함. apply.sh는 센서 C/H/setfile, 센서 ID 219, Kconfig/Makefile, ERD3830 DTS include 및 defconfig를 수정함. 실행 전 로컬 커널 트리의 변경 여부, 기존 카메라 include, 센서 ID 및 설정을 확인하여 CN4 중복 구성이나 기존 변경 덮어쓰기를 피함. 실제 OV5647 적용은 미수행. 보드 전원 OFF, U-Boot/eMMC 변경 없음.

## EXP-042: OV5647 통합 전 커널 트리 및 제공 파일 확인 (2026-11-27 KST)

- 사용자 실행: `git status --short`, ERD3830 보드 DTS의 include 조회, `modules/ov5647-pablo` 및 files 목록 조회.
- 관찰: git status 출력 없음; `s5e3830-erd3830.dts` 15행에서 `s5e3830-board_common.dtsi`만 직접 include. 공통 DTSI 내부의 카메라 구성까지 없다는 뜻은 아님. OV5647 C/H/setA 및 module/board DTSI 5개 존재. apply.sh 2277 bytes, bypass.sh 7691 bytes, Kbuild/build-module.sh 등 제공.
- 제공된 참고 저장소의 `ff875bb8fa31bfece6f6b1e937374761fea31170`에서 apply.sh(blob dc66cac2e42f75ba62abd56c52f6e4683e0a94fa)와 bypass.sh(blob 91ea54f91d441a6ce4fdbc8b88d958db74c25a71)를 확인. apply.sh는 OV5647 소스/DT 복사, 센서 ID 219 등록, CIS Kconfig/Makefile 및 ERD3830 fragment/보드 include 수정. bypass.sh는 별도의 Pablo ISP 우회 수정. 로컬 실제 파일 hash와 전체 동작은 미검증.
- 판정: 적용 전 소스 트리 상태 및 필요한 파일 존재 확인 PASS. 기존 공통 DTSI의 카메라 설정과 센서 ID 중복 여부는 아직 미확인. 다음 단계에서 로컬 apply.sh의 hash, 두 센서 ID 헤더 및 board common의 include/카메라 정의를 읽기 전용으로 확인한 후 적용. bypass.sh는 아직 실행하지 않음.
- 보드 전원 OFF 유지. 로컬 커널 소스, .config, eMMC 변경 없음.

## EXP-043: OV5647 센서 ID 및 보드 DTS 적용 전 점검 (2026-11-27 KST)

- 사용자 실행: `grep -nE 'SENSOR_NAME_OV32A1Q|SENSOR_NAME_OV5647|[[:space:]]219([[:space:]]|$)'`를 두 exynos_is_dt.h에 적용. 두 헤더 모두 366행 `#define SENSOR_NAME_OV32A1Q 218`만 출력. 검사 범위에서 OV5647 정의 및 십진수 219 중복 출력 없음.
- board common DTSI 검색 결과: 17행 interrupt-controller/s5e3830.h, 18행 erd3830-pmic.dtsi, 19행 주석 처리된 CP sit dtsi, 20행 univ3830 CP sipc dtsi, 21행 gpio/gpio.h. 요청한 검색 패턴에서 직접적인 카메라 설정/카메라 include는 출력되지 않음. 전체 재귀 include와 phandle 충돌 여부는 DT 빌드 시 확인 필요.
- 로컬 `git hash-object .../modules/ov5647-pablo/apply.sh` 결과 `dc66cac2e42f75ba62abd56c52f6e4683e0a94fa`. 이전 직접 검토한 참고 저장소 파일의 blob SHA와 일치.
- 판정: 적용 전 지정 범위 점검 PASS. 다음은 변경 없는 벤더 트리에서 기존 커밋 유지 상태를 재확인하고 로컬 `apply.sh`를 실행, `git status --short`, `git diff --stat`, `git diff --check`, tracked 파일의 실제 diff 및 추가 파일 목록 확인. 기존 커밋을 보존하고 별도 로컬 작업 브랜치를 사용. 스크립트는 호스트 커널 소스만 변경하며 실제 보드에 접근하지 않음. 적용 자체와 새 Kconfig 심볼 활성화는 아직 미수행. 이후 별도 `.config` 백업, CAMERA_CIS_OV5647_OBJ=m 및 olddefconfig 검증 예정. bypass.sh 미적용, 보드 전원 OFF, U-Boot/eMMC 변경 없음.

## EXP-044: OV5647 센서 드라이버 및 Device Tree 소스 통합 (2026-11-27 KST)

- 사용자 실행: 깨끗한 벤더 커널 트리에서 로컬 브랜치 `e85096-ov5647-bringup` 생성 및 제공된 `modules/ov5647-pablo/apply.sh` 실행, git status/diff/stat/check 확인.
- 실제 출력: apply.sh 성공 메시지, 두 센서 헤더 367행 `SENSOR_NAME_OV5647 219`, 보드 DTS 16행 `#include "camera/s5e3830-e850-ov5647-camera.dtsi"`. 기존 6개 파일 수정, 신규 5개 파일(untracked) 추가. 추적 파일의 diff stat 14 insertions, 삭제 없음. `git diff --check` 출력 없음(신규 미추적 파일은 검사 범위 밖).
- 실제 diff: `s5e3830-erd3830.dts`는 `/plugin/;` 선언이 있는 보드 overlay이며 common include 뒤 카메라 include 추가. `erd3830_t_defconfig`에 `CONFIG_CAMERA_CIS_OV5647_OBJ=m`; 두 exynos_is_dt.h에 센서 ID 219; CIS Kconfig에 tristate/depends on CAMERA_CIS_SELECT/default n; CIS Makefile에 `obj-$(CONFIG_CAMERA_CIS_OV5647_OBJ) += is-cis-ov5647.o` 추가. 신규 C/H/setA 및 두 DTSI 파일 존재 확인.
- 판정: **소스 통합 PASS**, 아직 실제 .config에 새 설정 반영, 컴파일, DTB/DTBO 및 하드웨어 검증 미수행. 센서 ID 219는 Pablo 내부 식별 번호이며 Chip ID 0x5647 및 I2C 7-bit 주소 0x36과 다름.
- 참고 저장소의 `ff875bb8fa31bfece6f6b1e937374761fea31170`에서 `is-cis-ov5647.c` (blob e0d6d69224891897cc68dfe09dd996e1f788fd75) 직접 검토: I2C probe, Chip ID 로깅, global setfile, mode change, VC0/VTS, AEC/AGC 및 test_pattern, stream on/off 구현. init의 Chip ID 실패는 로그만 기록하고 반환 0이며 probe 성공만으로 센서 통신을 확인할 수 없음. 로컬 신규 파일 일치 여부 추가 검증 예정.
- 다음: 신규 5개 파일을 제공 파일과 cmp 비교, git add -N으로 diff 검사/통계에 포함(실제 커밋 아님), 통합 patch를 로컬 출력 디렉터리에 보존. 기존 `.config`를 `.config.before-ov5647`로 백업, scripts/config -m CAMERA_CIS_OV5647_OBJ 및 동일 ARM64 LLVM olddefconfig, diffconfig/상위 옵션 검증. bypass.sh는 별도 코드 분석 후 적용 여부 결정. 보드 전원 OFF, U-Boot 및 eMMC 변경 없음.

## EXP-045: OV5647 Kconfig 반영 확인 및 전체 시스템 구성 범위 재검토 (2026-11-27 KST)

- 사용자 화면: `linux510-out-base/.config`의 OV5647 모듈 설정 반영 및 `olddefconfig` 정상 완료. diffconfig `+CAMERA_CIS_OV5647_OBJ m`, EXYNOS_DEVICE_CAMERA_MODULE=y, CAMERA_CIS_SELECT=y, CAMERA_CIS_OV5647_OBJ=m. **OV5647 Kconfig 설정 반영 PASS**. 사용자 화면에 이전 신규 파일 cmp/git add -N/patch 보존 작업의 출력은 포함되지 않아 해당 검증은 미확인.
- 사용자 질문에 따라 제공된 `E850_Linux.Bringup.Realtime.Vision.v01.20261102 (1).html` 원문 슬라이드 4–12(부팅), 13–21(SMP/CPU ID/타이머/hotplug/idle), 22–26(OV5647), 27(HDMI), 28(Wi-Fi/SSH), 30(학생 실습 범위) 재확인. 참고 실험은 LK 기반으로 이루어졌으므로 사용자 U-Boot 환경과 동일하지 않음. 10페이지의 학생 읽기 전용 원칙/실제 플래시 담당자 제한 준수.
- 참고 `tools/linux510/modules.stage1`, `autoload.deny`, `build-bootimg.sh` 확인: modules.order의 모듈을 복사한 뒤 vendor 순서+modules.order에서 중복/deny 항목을 제외해 modules.load 생성, stage1 별도 적재, depmod. Wi-Fi(scsc_), 카메라(fimc-is/is-), 일부 display(dpu/fb/dss), exynos_mct/hardlockup 등 자동 적재 제외. 빌드 여부와 자동 적재 여부 구분.
- `docs/E85096-LINUX510-BOOT.md` 확인: Wi-Fi scsc_mx/scsc_platform_mif/scsc_wlan 모듈 및 별도 펌웨어/사용자 공간 필요; 8-core 구동은 DT CPU reg/PSCI/bootargs 호환 검증, ARM arch timer 사용; hotplug는 별도 e850-cpuhp 모듈; C2 idle 복귀 문제는 cpuidle.off=1 우회. 특정 구형 LK/BL31 조건의 결과를 사용자 U-Boot에 그대로 적용하지 않음.
- 다음: OV5647 통합 상태 유지, bypass/전체 빌드 전 현재 .config의 CPU/SMP/PSCI/timer, 부팅 필수 장치, Wi-Fi/BT, USB, display, camera/DMA 주요 항목을 읽기 전용 감사. y/m/n/undef의 구분 및 실제 vendor Makefile/Kconfig/외부 모듈 필요성 확인. 전체 Image/modules/dtbs 빌드 및 stage1 모듈 존재/의존성/DT 검증, 실제 Linux 부팅과 코어 구동 확인 후 카메라 및 주변장치 기능을 순차 검증. 모든 드라이버 강제 활성화/자동 적재하지 않음. 보드 전원 OFF, U-Boot/eMMC 변경 없음.

## EXP-046: 전체 플랫폼 커널 설정 감사 및 HDMI 콘솔 보완 계획 (2026-11-27 KST)

- 사용자 .config 조회: SMP=y, NR_CPUS=32(커널 설정상의 최대 지원 CPU 수, 실제 online 수 아님), HOTPLUG_CPU/ARM_PSCI_FW/ARM_ARCH_TIMER/CPU_IDLE/CPU_FREQ=y. COMMON_CLK/REGULATOR/PM/PM_GENERIC_DOMAINS=y. MMC_DW_EXYNOS/PINCTRL_SAMSUNG/I2C_EXYNOS5/I2C_CHARDEV=m, EXT4_FS/DEVTMPFS=y. USB/USB_GADGET/USB_DWC3/USB_CONFIGFS=y. NET/INET/WLAN/CFG80211/MAC80211/BT=y. DRM=y, FB=m, FRAMEBUFFER_CONSOLE=undef. DMA_SHARED_BUFFER/IOMMU_SUPPORT/MEDIA_SUPPORT/VIDEO_DEV/CAMERA_CIS_SELECT=y, CAMERA_CIS_OV5647_OBJ=m.
- 벤더 설정: SCSC_CORE_CM/SCSC_CORE/SCSC_PLATFORM/SCSC_WLAN/SCSC_BT=m, SCSC_CORE_FW_LOCATION="/vendor/etc/wifi", SCSC_WLAN_ANDROID=y, EXYNOS_DPU30=m, EXYNOS_CPUPM/EXYNOS_CPUHP/EXYNOS_ACPM/EXYNOS_PMU/EXYNOS_PM/EXYNOS_PM_QOS=m, EXYNOS_CHIPID=y, EXYNOS_CHIPID_V2=m. 사용자가 제공한 grep 출력에 EXYNOS_MCT/FIMC_IS/LT8912에 해당하는 항목은 없으나 정확한 벤더 심볼명 확인 전 비활성화 판정하지 않음.
- `grep -c` 실제 결과: y 2012개, m 160개. bool/tristate 설정 항목 수이며 실제 내장 오브젝트/.ko 개수와 동일하지 않음. **전체 주요 기능의 설정 조회 PASS**, 모듈 빌드/적재/실기기 검증은 아직 미수행.
- 참고 저장소 docs/E85096-LINUX510-BOOT.md 8.2, 9.1, 10, 11.3, 11.8, 11.13 및 tools/linux510/build-bootimg.sh/build-rootfs.sh 재검토. HDMI는 DPU 모듈 외에 보드 DT/패널/브리지/프레임버퍼 수정 필요. 9.1절에서는 FB=m을 유지하며 VT, VT_CONSOLE, HW_CONSOLE, CONSOLE_TRANSLATIONS, VT_HW_CONSOLE_BINDING, DUMMY_CONSOLE, FRAMEBUFFER_CONSOLE, FRAMEBUFFER_CONSOLE_DETECT_PRIMARY를 활성화. Wi-Fi는 이미 커널 옵션이 m이며 별도의 호환 펌웨어/사용자 공간 필요. CPU는 DT/PSCI 호환성 및 실제 online 검증 필요; EXYNOS_CPUHP와 제공 e850-cpuhp 외부 모듈은 별개. MCT/hardlockup/ecc 자동 적재 제외는 참고 환경에서의 우회이며 현재 U-Boot 보드에 무검증 적용하지 않음.
- 다음 호스트 작업: .config.before-vt 백업, 변경 전 VT/fbcon 값 조회, 참고 9.1절의 VT/fbcon 설정 적용 및 동일 ARM64 LLVM olddefconfig, diffconfig와 최종값 비교. FB=m 유지. 추가로 stage1 PMIC/USB configfs 및 MCT 빌드 심볼을 읽기 전용으로 확인. HDMI/ISP bypass 및 외부 모듈 소스는 적용 전 검토. 보드 OFF, eMMC 변경 없음. 이전 ov5647-integration.patch 생성 결과는 미확인.

## EXP-047: VT 및 framebuffer 콘솔 설정 반영 (2026-11-27 KST)

- 사용자 `olddefconfig` 정상 종료 및 diffconfig 확인. VT n→y; CONSOLE_TRANSLATIONS, DUMMY_CONSOLE, FONT_8x8, FRAMEBUFFER_CONSOLE, FRAMEBUFFER_CONSOLE_DETECT_PRIMARY, HW_CONSOLE, VT_CONSOLE, VT_CONSOLE_SLEEP, VT_HW_CONSOLE_BINDING 신규 y. DUMMY_CONSOLE_COLUMNS=80, ROWS=25; FONTS/FRAMEBUFFER_CONSOLE_LEGACY_ACCELERATION/FRAMEBUFFER_CONSOLE_ROTATION=n; FONT_AUTOSELECT=y 항목 제거.
- 최종 조회: VT/VT_CONSOLE/HW_CONSOLE/VT_HW_CONSOLE_BINDING/DUMMY_CONSOLE/FRAMEBUFFER_CONSOLE/FRAMEBUFFER_CONSOLE_DETECT_PRIMARY=y, FB=m 유지. **VT/fbcon Kconfig 반영 PASS**. 실제 fbcon 코드는 FB 모듈 빌드 구조에 따라 포함되며 HDMI 동작 자체는 미검증.
- 참고 `modules/e850-hdmi/apply.sh` (blob 50b74959133b916f0fa6da46a9b367be5c7a5e4b) 검토: LT8912B 패널 등록/DT include, DSIM NULL 검사, DECON fb_ops 및 버퍼 매핑/열기 닫기/팔레트 수정, FB_CFB_* select 추가. 아직 적용하지 않음. `modules/ov5647-pablo/bypass.sh`도 검토하였으나 미적용.
- 다음: 초기 부팅용 modules.stage1을 기준으로 로컬 Makefile 및 .config에서 SoC clock/PMIC/watchdog/USB gadget ACM/ECM 관련 설정 대응을 확인. 이름이 일치하지 않는 옵션은 실제 소스 매핑으로 판단. 이후 카메라 ISP 우회 및 HDMI 소스/DT 패치 검토, 전체 Image/modules/dtbs 빌드. 기존 OV5647 신규 파일 검증/패치 보존 결과는 미확인. 보고서 4.4절에 전체 기능 감사 및 VT 설정 보완 추가. 보드 전원 OFF, eMMC/U-Boot 변경 없음.

## EXP-048: 초기 부팅 드라이버 설정 및 실제 빌드 심볼 매핑 확인 (2026-11-27 KST)

- 사용자 .config 조회: COMMON_CLK_SAMSUNG=y, EXYNOS_CHIPID_V2/EXYNOS_ACPM/EXYNOS_ACPM_MFD_BUS/EXYNOS_PMU/MFD_S2MPU12/REGULATOR_S2MPU12/I2C_S3C2410/MMC_DW_EXYNOS/S3C2410_WATCHDOG=m, WATCHDOG=y, USB_CONFIGFS_ACM/ECM/NCM=y, EXYNOS_MCT=undef, CLKSRC_EXYNOS_MCT=m.
- 실제 Makefile 출력: CONFIG_COMPOSITE_CLK_SAMSUNG → clk_exynos.o, CONFIG_CLKSRC_EXYNOS_MCT → exynos_mct.o, CONFIG_VIDEO_EXYNOS_PABLO_ISP → fimc-is.o, CONFIG_VIDEO_EXYNOS4_FIMC_IS → exynos-fimc-is.o(다른 드라이버), CONFIG_MMC_DW_EXYNOS → dw_mmc-exynos.o, CONFIG_RTC_DRV_S2MPU12 → rtc-s2mpu12.o. 검색에 없는 PMIC/USB 빌드 항목은 비활성화라고 단정하지 않음.
- 판정: 주요 초기 부팅 및 USB gadget 설정 조회 PASS. COMMON_CLK_SAMSUNG=y만으로 clk_exynos.ko의 생성은 확정할 수 없으며 COMPOSITE_CLK_SAMSUNG과 VIDEO_EXYNOS_PABLO_ISP 실제값 추가 확인 필요. stage1 목록의 .ko 존재 및 의존성은 빌드 후 검증. CLKSRC_EXYNOS_MCT=m 유지; 참고 환경의 MCT 자동 적재 제외는 boot 이미지 및 U-Boot/펌웨어 호환 검토 시 고려.
- 다음: COMPOSITE_CLK_SAMSUNG/VIDEO_EXYNOS_PABLO_ISP 및 주요 카메라 설정 조회. 제공된 OV5647 ISP bypass 스크립트(참고 blob 91ea54f91d441a6ce4fdbc8b88d958db74c25a71)와 세 include(각 blob f120e37c0d97bac47200b93667f5cd3261e70ecc, 097969aadd9299cc2195fa82324a1a9776701d7f, 1c53b6e31d4e7f18f7ca9bba96420c8ce2567f09) 검토. 기존 OV5647 통합 상태 보존, 대상 카메라 프레임워크 4개 파일의 변경 전 상태 확인 후 ISP 우회 코드 적용 예정. 적용/빌드는 아직 미수행. 보드 전원 OFF, eMMC/U-Boot 변경 없음.

## EXP-049: OV5647 RAW 수집용 ISP 우회 패치 적용 (2026-11-27 KST)

- 사용자 확인: COMPOSITE_CLK_SAMSUNG=m, VIDEO_EXYNOS_PABLO_ISP=m. Clock 및 Pablo 프레임워크 모듈 빌드 설정 확인.
- 사용자 실행: `modules/ov5647-pablo/bypass.sh` hash 검사 및 대상 네 파일의 기존 변경 없음 확인을 포함한 실행 스크립트. 제공 출력에서 is-groupmgr.c의 센서 fallback, is-hw-chain.c의 OTF 경로 생략, is-device-sensor_v2.c의 센서 그룹 연결/head/tail, frame end shot count/semaphore 반환, line IRQ의 미준비 VC0 leader frame 검색, is-device-csi_v4.c의 no-ISP frame-start trigger 및 VC0 DMA subdev/leader 처리 확인.
- 실제 diff stat: 4 files changed, 52 insertions(+), 6 deletions(-). `git diff --check` 출력 없음. 로컬 `ov5647-bypass.patch` 저장을 포함하는 명령을 실행했으나 파일 크기/hash는 아직 확인하지 않음. **제공 ISP 우회 패치 적용 및 지정 diff 형식 검사 PASS**, 전체 코드 검토/컴파일/RAW 스트리밍은 미검증.
- 발견 사항: `is_hw_camif_cfg()`의 `if (!ischain)`에서 신규 `return 0;` 뒤 기존 `ret = -ENODEV; return ret;` 두 문장이 남음(사용자 출력 1002–1004행). 도달 불가능한 기존 코드이며 현재 컴파일 오류 발생을 확인한 것은 아님. 해당 분기만 좁은 조건으로 정리하고 함수 주변 및 전체 diff 검증 예정. 참고 스크립트 자체는 변경하지 않으며, 로컬 추가 수정은 원본 패치와 구분하여 보존할 계획.
- 다음: 위 두 줄만 제거하는 안전한 국소 정리 및 최종 bypass diff 확인. 이후 HDMI 패치 적용 전 대상 소스/DT 및 예약 메모리 검토, 전체 커널/모듈/DT 빌드 준비. 보드 전원 OFF, U-Boot/eMMC 변경 없음.

## EXP-050: ISP 우회 코드의 도달 불가능한 오류 반환 제거 (2026-11-27 KST)

- 사용자 실행: `is-hw-chain.c`에서 bypass 로그 및 `return 0;` 바로 뒤의 `ret = -ENODEV; return ret;` 두 문장을 정확히 한 곳에서 제거하는 Python 정규식 수정. `Unreachable code removed successfully.` 출력 확인.
- 실제 diff: `is_hw_camif_cfg()`의 `if (!ischain)`에서 원본 merr/ret=-ENODEV/return ret 세 줄을 minfo/return 0 두 줄로 변경. `git diff --check` 출력 없음. **국소 코드 정리 PASS**, 실제 컴파일 및 RAW 수집은 미검증.
- 다음: 기존 bypass patch는 원본 적용 상태 기록으로 보존하고, 정리 완료 네 파일의 최종 diff를 `linux510-out-base/ov5647-bypass-final.patch`로 별도 보존. 이전 patch 파일의 존재/해시는 아직 직접 검증하지 않음.
- HDMI 적용 전 제공된 `modules/e850-hdmi/apply.sh`(blob 50b74959133b916f0fa6da46a9b367be5c7a5e4b), `s5e3830-e850-hdmi.dtsi`(blob be4b77057a0fcc56397c38014a629a1ec23a991d), `panel-lontium-lt8912b.c`(blob 9241ab102b8db0ed03da196540697b0345329cd9) 검토. 스크립트는 패널 등록, DSIM NULL 검사, DECON fb_ops/매핑/참조 계수/팔레트 및 Kconfig FB_CFB_* select, board DT include를 수정하나 SoC DPU DTSI include 활성화는 별도 확인 필요. HDMI DTSI는 1920x1080@60, DSI 4 lanes, panel ID 0xff, I2C_1 및 GPIO, fb_handover 0xF9800000/0x02800000을 정의. 참고 LK 환경의 메모리 예약을 현재 U-Boot 환경에 안전하다고 단정하지 않음. 로컬 파일/hash, DPU include 상태와 fb_handover/DT 예약 영역을 먼저 조회. 실제 HDMI 패치 미적용, 보드 OFF, eMMC 변경 없음.

## EXP-051: ISP 우회 패치 보존 및 HDMI 적용 전 DT/전압 확인 (2026-11-27 KST)

- 사용자 출력: `ov5647-bypass.patch` 및 `ov5647-bypass-final.patch` 모두 6.1K 표시. 원본 적용 상태와 후속 정리 상태의 로컬 패치 파일 존재 확인. 해시/파일의 전체 내용은 별도 미검증.
- HDMI 제공 파일: apply.sh 및 신규 C/DTSI 2개 존재. 로컬 apply.sh blob `50b74959133b916f0fa6da46a9b367be5c7a5e4b`가 검토한 참고본과 일치. 실제 SoC DTS 37행 `//#include "s5e3830-dpu.dtsi"` 주석 확인. DPU DTSI의 memory-region 및 rmem DTSI의 fb_handover 노드(0xF9800000, size 0x02800000)도 주석 상태 확인.
- 사용자 질문에 따라 UART 1.8 V 신호 레벨과 CN4 카메라 모듈 3.3 V 공급 전원을 구분. 참고 `docs/E85096-OV5647-CHIPID-RAW-LOG.md` 13–23, 41행에서 CN4 pin 15 CAM_VDD_33 = PMIC VLDO32, 3.3 V 및 I2C/CAM_GPIO/MCLK 레벨 시프터 기록 확인. 카메라 DTSI는 LDO32 3300000 uV 지정. 이는 참고 보드 회로/실측 기록이며 현재 학생 보드 및 장착 모듈의 전압을 직접 측정한 결과가 아님. 기존 UART 점퍼 1.8 V 유지, 외부 전원 추가 연결 및 전원 변경 금지. 실제 카메라 모듈 정격/배선 및 회로도 대조 후 구동.
- 판정: 패치 보존 및 지정 범위 HDMI 적용 전 확인 PASS. 다음: 검토한 HDMI apply.sh 및 신규 파일 hash를 확인 후 호스트 소스에 적용, SoC DPU DTSI include 활성화, 카메라/HDMI include 및 변경 파일/diff 검사. 기존 base rmem의 주석 노드는 별도로 활성화하지 않음(HDMI overlay가 해당 노드를 정의). fb_handover 범위 [0xF9800000, 0xFC000000)는 40 MiB; 현재 U-Boot의 적재/LMB 및 병합 DT 예약 영역과 호환성 미검증이므로 실제 이미지 적재/부팅 전 검증 필요. 보드 OFF, eMMC 및 U-Boot 변경 없음.

## EXP-052: HDMI 드라이버/Device Tree 변경 확인 및 Bash 오류 후 검증 필요 (2026-11-27 KST)

- 사용자 실행 결과 초기에 `-bash: command substitution: line 585: unexpected EOF while looking for matching \x60)\x27`가 2회 출력됨(닫는 괄호를 찾지 못한 명령 치환 오류). 첫 출력 줄도 뒤섞인 형태. 붙여넣기 또는 셸 구문 처리 문제 가능성은 있으나 정확한 발생 위치/원인은 미확정. 앞서 적용 전 검사들이 모두 유효하게 실행됐다고 단정하지 않음.
- 이후 HDMI apply.sh 출력: DSIM panel NULL 검사, cfb_fillrect/copyarea/imageblit, screen_base=vaddr, decon_fb_users 참조 계수와 fb_open, TRUECOLOR, decon_setcolreg 출력, Kconfig의 FB_CFB_FILLRECT select, LT8912B 패널 Makefile/extern/panel_list 등록 확인. Kconfig 출력 범위상 나머지 FB_CFB select의 실제 반영은 추가 확인 필요.
- `DPU Device Tree enabled.` 출력, SoC DTS 37행의 DPU include 활성화 및 보드 DTS 15~17행 common/OV5647/HDMI include 확인. Git status에서 dpu30 기존 7개 파일(Kconfig, Makefile, decon_core.c, decon_dsi.c, dsim_drv.c, panels/exynos_panel_drv.c, panels/exynos_panel_drv.h) 수정, SoC DTS와 기존 보드 DTS 수정, 신규 HDMI DTSI/C 파일 2개 미추적 상태. OV5647 신규 5개는 intent-to-add 상태로 관찰됨. tracked 변경 diff check 출력 없음.
- 판정: HDMI 소스 변경 반영 확인, 초기 셸 오류가 있었으므로 적용 전체 검증은 보류. 스크립트 재실행 금지. 다음: 로컬 apply.sh 구문/hash 재확인, 제공 신규 2개 파일과 실제 복사본 cmp, HDMI 관련 scoped git diff 전체 확인 및 FB_CFB_* select 검사. 신규 파일 intent-to-add 및 diff check는 파일 일치 확인 후 수행. 이후 olddefconfig로 FB_CFB_* 의존성 반영/확인. 기존 OV5647/ISP bypass 변경 유지. 실제 빌드, DT 병합 및 메모리 충돌 검증, 보드 구동 미수행. 보드/eMMC 쓰기 작업 없음.

## EXP-053: HDMI 적용 후 소스 일치 및 실제 diff 검증 (2026-11-27 KST)

- 사용자 실행: `sh -n "$HDMI/apply.sh"`, `git hash-object`, 신규 패널 C와 HDMI DTSI의 원본/복사본 `cmp`, DPU와 SoC/board DTS 범위의 `git --no-pager diff`.
- 실측: `Script syntax OK`, blob SHA `50b74959133b916f0fa6da46a9b367be5c7a5e4b`, `HDMI panel source OK`, `HDMI Device Tree OK`. 이전 Bash 명령 치환 오류의 정확한 원인은 미확정이나 적용 스크립트 자체의 구문 및 신규 파일 일치 확인.
- 실제 diff: 보드 overlay는 common/OV5647/HDMI include 모두 유지; SoC DTS DPU include 주석 해제. DPU Kconfig에 FB_CFB_FILLRECT/COPYAREA/IMAGEBLIT select 모두 추가. Makefile의 EXYNOS_COMMON_PANEL 조건부 오브젝트 목록에 LT8912B 추가; panel_list[2] 등록 및 extern 선언 확인. DECON에 atomic 참조 계수/fb_open, cfb_* fb_ops, screen_base 매핑 유지, TRUECOLOR 설정 추가. decon_setcolreg에서 OFF 상태 조기 반환과 printk 제거, DSIM IRQ에서 panel NULL 검사 추가 확인.
- 판정: **HDMI 소스 적용 및 지정 범위 검증 PASS**. 커널 컴파일, .ko의 실제 구성, 메모리 매핑 수명/참조 계수 동작, DT 병합, U-Boot 예약 메모리 호환성 및 실제 HDMI 출력은 미검증. 스크립트 재실행 불필요.
- 다음: 신규 HDMI C/DTSI를 git add -N으로 diff에 포함하고 전체 변경의 diff --check 및 통합 patch 보존. `.config.before-hdmi` 백업 후 동일 ARM64 LLVM 빌드 변수로 olddefconfig, diffconfig 및 EXYNOS_DPU30/EXYNOS_COMMON_PANEL/FB/FRAMEBUFFER_CONSOLE/FB_CFB_* 최종 설정 조회. 현재 EXYNOS_COMMON_PANEL 값은 미확인. FB_CFB_*는 Kconfig select에 따라 결정되므로 직접 강제 변경하지 않음. 이후 CPU hotplug/USB VBUS 외부 모듈 검토와 전체 빌드 준비. 보드 OFF, U-Boot/eMMC 변경 없음.

## EXP-054: 통합 패치 보존 및 HDMI Kconfig 재반영 (2026-11-27 KST)

- 사용자 실행: HDMI 신규 파일 2개 git add -N, 전체 git diff --check HEAD 및 diff --stat HEAD, kernel-integration.patch 저장. 실제 결과 25 files changed, 1324 insertions(+), 18 deletions(-), 통합 패치 52K, diff check 출력 없음. 통합 patch는 원본 벤더 HEAD 대비 소스 변경 이력이며 별도 O= 출력의 .config는 포함하지 않음.
- HDMI Kconfig 변경 후 `.config.before-hdmi` 백업 및 olddefconfig 수행. diffconfig 실제 결과 `+FB_CFB_COPYAREA m`, `+FB_CFB_FILLRECT m`, `+FB_CFB_IMAGEBLIT m` 세 항목만 신규 반영. EXYNOS_DPU30=m, EXYNOS_COMMON_PANEL=y, PHY_EXYNOS_MIPI_DSIM=m, FB=m, FRAMEBUFFER_CONSOLE=y, FB_CFB_FILLRECT/COPYAREA/IMAGEBLIT=m, CAMERA_CIS_OV5647_OBJ=m 유지. **통합 소스 패치 보존 및 설정 반영 PASS**. 실제 빌드와 장치 구동은 미검증.
- 참고 저장소의 `modules/e850-vbus/{Kbuild,build-module.sh,e850-vbus.c}` 및 `modules/e850-cpuhp/{Kbuild,build-module.sh,e850-cpuhp.c}`를 직접 검토. 두 모듈 모두 외부 Kbuild M= 모듈; e850-vbus는 Exynos DWC3 glue 및 private header, VBUS event 함수에 의존. e850-cpuhp는 CPU hotplug callback에서 보드 전용 PMU MMIO를 직접 접근하므로 현재 U-Boot/DT/펌웨어 호환성 및 CPU 가능 목록 검증 전 적재/CPU 토글 금지. 참고 build scripts는 Docker 전용 경로 및 rm -rf 사용, 로컬에서는 그대로 실행하지 않음.
- 다음: 현재 WSL2 x86_64 및 지정 Clang r450784e 환경에서 최종 .config 사본을 보존하고 디스크/RAM 상태 확인, `make O=... -j2 Image modules dtbs`로 1차 전체 커널 빌드 시도. 기존 설정을 임의 변경하지 않고 오류는 실제 로그로 분석. 완료 후 Image, Module.symvers, modules.order, 필요한 DTB/DTBO 및 모듈 산출물 확인. 외부 모듈은 동일한 전체 빌드 출력과 심볼 정보에 맞추어 후속 빌드 예정. 참고 LK 환경의 CPU/전원/예약 메모리 수정 및 flash 절차는 현재 U-Boot에 그대로 적용하지 않음. 보드 전원 OFF, eMMC 변경 없음.

## EXP-055: 첫 전체 커널 빌드의 링크 준비 단계 오류 (2026-11-27 KST)

- 사용자 실행: 앞서 안내한 WSL2 ARM64 Android Clang r450784e 환경의 `make O=... -j2 Image modules dtbs` 전체 빌드. 사용자 제공 화면에서 GPU 및 기타 드라이버 컴파일 진행 후 MobiCore 모듈 LTO, drivers/built-in.a 아카이브, `.version`, `include/generated/compile.h`, `.tmp_initcalls.lds` 생성 단계 확인.
- 실제 실패: `scripts/link-vmlinux.sh: 51: python: not found`, `Makefile:1285: vmlinux Error 127`, 상위 `make: *** [Makefile:185: __sub-make] Error 2`. **첫 전체 빌드 FAIL**, 직접 확인된 실패 원인은 호스트의 `python` 명령어 부재. 컴파일 단계가 상당 부분 진행됐으나 전체 Image/modules/dtbs 완료는 확인되지 않음. 이후 링크/모듈/DT 오류 가능성은 남아 있음.
- 다음: 로컬 `scripts/link-vmlinux.sh` 43–57행 및 Python 3 버전 확인, Ubuntu의 `python-is-python3` 패키지로 python 명령 제공, `python --version` 확인. 기존 `.config.pre-build`, kernel-build.log 및 빌드 산출물 보존, 같은 O= 및 빌드 변수로 증분 재실행하며 별도 kernel-build-retry1.log 저장. make clean/mrproper 금지. 패키지 설치/재빌드는 아직 미실행. 보드 전원 OFF, U-Boot/eMMC 변경 없음.

## EXP-056: Python 오류 이후 증분 빌드의 모듈 최종 링크 확인 (2026-11-27 KST)

- 사용자 재시도 출력에서 `.tmp_initcalls.lds`, `.tmp_symversions.lds`, `LTO vmlinux.o` 단계 진입 확인. 최초 `python: not found` 오류 지점은 통과. Python 패키지 설치 및 버전 출력 자체는 사용자 메시지에 미포함.
- 이후 사용자 제공 화면에서 `LD [M]`으로 exynos_thermal.ko, gpu_cooling.ko, exynos_tty.ko, dwc3-exynos-usb.ko, xhci-exynos.ko, usb_notifier.ko, usb_notify_layer.ko, s2m_pdic_module.ko, cfbcopyarea.ko, cfbfillrect.ko, cfbimgblt.ko, fb.ko, dpu.ko, s3c2410_wdt.ko, 오디오 모듈 등 최종 링크 메시지와 make[1] Leaving directory, 셸 프롬프트 복귀 확인. 화면 마지막 구간에 오류 없음.
- 판정: 증분 재빌드가 정상 종료된 것으로 보이며 모듈 링크 진행 확인. 전체 빌드 성공 확정은 실제 종료 상태(직후라면 `$?`), Image/vmlinux/Module.symvers/modules.order/DTB/DTBO 존재 및 크기, 모듈 목록 및 주요 필수 모듈 실물 확인 이후로 보류. 실제 보드 동작은 아직 미검증.
- 다음: 출력 디렉터리의 핵심 산출물, kernel.release, modules.order 항목 수 및 실제 .ko 수, 주요 부팅/카메라/Wi-Fi/HDMI 모듈 경로와 vermagic 확인. 이후 동일 빌드 환경에서 외부 모듈 빌드 및 initramfs 구성. 사용자 U-Boot 부팅 경로 검토 전 eMMC 쓰기 없음. 보드는 전원 OFF 유지.

## EXP-057: Linux 5.10.157 전체 크로스 컴파일 성공 및 산출물 확인 (2026-11-27 KST)

- 사용자 `echo $?` 결과 0. `make O=... -j2 Image modules dtbs` 증분 재빌드 정상 종료 확인. 첫 빌드의 python 명령 누락은 후속 재시도에서 통과했으며 실제 python-is-python3 설치 출력은 미제공.
- 사용자 `ls -lh` 실측 표시: Module.symvers 917K, arch/arm64/boot/Image 45M, s5e3830-erd3830.dtbo 46K, s5e3830.dtb 127K, modules.order 5.6K, vmlinux 500M. ls -lh의 반올림 표시값이며 정확한 바이트 수 아님. kernel.release=`5.10.157-g3b6b9ca51034-dirty`. `modules.order` 142줄 및 실제 .ko 142개 일치. **커널 Image/modules/dtbs 전체 빌드 PASS**.
- 사용자 주요 모듈 이름 비교: clk_exynos, exynos_acpm, pinctrl-samsung-core, dw_mmc-exynos, i2c-exynos5, s2mpu12_mfd, s2mpu12-regulator, scsc_mx, scsc_platform_mif, scsc_wlan, fimc-is, is-cis-ov5647, dwc3-exynos-usb, fb, dpu, cfbcopyarea, cfbfillrect, cfbimgblt 모두 OK. `exynos_pmu.ko`만 exact filename NOT FOUND. 19개 조회 중 18개 확인; PMU 실제 이름/Makefile/설정 확인 전 드라이버 누락으로 단정하지 않음. 모듈 파일명 하이픈/밑줄 차이 가능.
- 다음: CONFIG_EXYNOS_PMU와 실제 Makefile 매핑, *pmu*.ko 및 modules.builtin 조회, 로컬 참고 modules.stage1 목록과 빌드 모듈 목록을 하이픈/밑줄 정규화하여 비교. vmlinux/OV5647 모듈의 ELF 대상 아키텍처 및 vermagic/depends 확인. 모든 필요 모듈이 생성되었다는 최종 판단은 이 감사 이후. 외부 e850-vbus/e850-cpuhp 빌드는 동일 출력의 Module.symvers로 후속 수행.
- 보고서 4.7절에 실제 빌드 명령, python 오류 및 증분 재시도, 실제 성공/산출물 표를 기록. DT 병합, 외부 모듈, initramfs/rootfs 및 U-Boot 부팅 경로 검증은 남음. 실기기 Linux 및 주변장치 구동 미검증. 보드 전원 OFF, eMMC 변경 없음.

## EXP-058: PMU 파일명 확인, stage1 필수 모듈 및 ARM64 산출물 검증 (2026-11-27 KST)

- 사용자 출력: CONFIG_EXYNOS_PMU=m; drivers/soc/samsung/Makefile:9 `obj-$(CONFIG_EXYNOS_PMU) += exynos-pmu.o`; find 결과 exynos-flexpmu-dbg.ko, cmupmucal.ko, exynos-pmu.ko 확인. 이전 exact filename exynos_pmu.ko NOT FOUND는 하이픈/밑줄 차이였음. modules.builtin의 PMU grep 출력 없음. 설정 재변경 불필요.
- 사용자 stage1 비교 출력: 참고 로컬 tools/linux510/modules.stage1의 활성 항목 18개 모두 OK (exynos-chipid_v2, exynos-reboot, clk_exynos, pinctrl-samsung-core, i2c-exynos5, i2c-s3c2410, exynos-pd, exynos_acpm, acpm-mfd-bus, s2mpu12_mfd, s2mpu12-regulator, dw_mmc-exynos, s3c2410_wdt, phy-exynos-usbdrd-super, usb_notify_layer, usb_notifier, s2m_pdic_module, dwc3-exynos-usb). 붙여넣기 표시가 일부 뒤섞였으나 실제 비교 출력은 18개 모두 OK. 파일 존재 여부 확인이며 의존성 해석 및 적재 성공 검증은 별도.
- file 결과: vmlinux ELF64 LSB PIE executable ARM aarch64, statically linked, debug_info/not stripped, BuildID SHA1 1aa1ec221e96289260940c8a003f026b4f5040e8. is-cis-ov5647.ko ELF64 LSB relocatable ARM aarch64, debug_info/not stripped, BuildID SHA1 935735204ef95504fa64e6bedcaf99e3ba19d62e. modinfo vermagic `5.10.157-g3b6b9ca51034-dirty SMP preempt mod_unload modversions aarch64`, depends `fimc-is`. 릴리스 일치 및 아키텍처/선언된 모듈 의존성 확인 PASS. 전체 CRC 의존성/런타임 구동은 미검증.
- 판정: **커널 크로스 컴파일 산출물 및 참고 stage1 파일 존재 감사 PASS**. 다음은 검토한 e850-vbus/e850-cpuhp의 Kbuild 및 C 소스를 별도 linux510-out-base/ext-* 디렉터리로 복사하여 동일 ARM64 LLVM 환경과 Module.symvers를 활용한 외부 모듈 빌드. 원본 참고 저장소의 Docker 전용 삭제/복사 스크립트는 직접 실행하지 않음. 모듈 vermagic/depends 확인 후 DT/부팅 이미지 검토. e850-cpuhp PMU MMIO 직접 접근 및 e850-vbus 초기화 조건은 실기기 적재 전에 별도 검증; 자동 적재 금지 상태 유지. 보드 OFF, eMMC/U-Boot 변경 없음.

## EXP-059: CPU Hotplug 및 USB VBUS 외부 모듈 빌드 (2026-11-27 KST)

- 사용자 실행: 동일 `linux510-out-base` 커널 출력 및 Module.symvers를 사용해 `ext-e850-cpuhp`, `ext-e850-vbus`에 참고 Kbuild/C 파일 복사, ARM64 Android Clang r450784e 환경에서 M= 외부 모듈 빌드. 터미널 명령 표시 일부 뒤섞임에도 두 모듈의 CC/LTO/MODPOST/LD 및 정상 결과 출력 확인.
- e850-cpuhp.ko: 188K 표시, ELF64 LSB relocatable ARM aarch64, debug_info/not stripped, BuildID SHA1 044446404ffab8aa458ead3f05587669f3fb5897; modinfo depends 빈 문자열. e850-vbus.ko: 390K 표시, 동일 ELF 아키텍처, debug_info/not stripped, BuildID SHA1 8472acfc1f6997d03990a0adc1045a32c20a85a1; depends=dwc3-exynos-usb. 두 모듈 vermagic `5.10.157-g3b6b9ca51034-dirty SMP preempt mod_unload modversions aarch64` 일치. **외부 모듈 빌드 PASS**. 기존 142개 + 외부 2개 = 확보 모듈 144개(전체 재계수는 다음 감사에서 확인).
- 다음: 별도 staging 디렉터리에서 fdtoverlay로 원본 s5e3830.dtb와 s5e3830-erd3830.dtbo를 병합하고, dtc 역변환 및 fdtget으로 model/compatible/bootargs/CPU reg/메모리/OV5647/HDMI/예약 메모리 조회. 원본 산출물 및 bootargs/CPU ID 변경하지 않음. 참고 LK용 CPU reg 및 bootargs 수정은 현재 U-Boot 환경에서 무검증 적용 금지. fb_handover 40 MiB 예약 범위와 U-Boot LMB/DT 비교 필요. 실제 모듈 적재 및 CPU PMU MMIO 안전성 미검증, 외부 모듈 자동 적재 보류. 보드 전원 OFF, eMMC 쓰기 없음.

## EXP-060: SoC DTB 및 보드 DTBO 병합 확인 (2026-11-27 KST)

- 사용자 실행: 별도 `linux510-out-base/dt-verify`에서 `fdtoverlay`로 s5e3830.dtb + s5e3830-erd3830.dtbo 병합, `dtc -I dtb -O dts` 역변환. `DT Merge Complete` 출력. ls -lh 결과 merged.dtb 158K, merged.dts 193K, dtc-warnings.log 28K. **병합 및 역변환 성공**, 경고 내용/원인 검토 및 실제 보드 호환성은 아직 미검증.
- 실제 compatible=`samsung,armv8 samsung,exynos3830`; /cpus 아래 cpu-map 및 cpu@0000~cpu@0007 8개 CPU 노드. 8개 노드 존재는 실제 online 상태의 증거가 아님. 원본 bootargs=`maxcpus=1 console=ram s3c2410_wdt.tmr_atboot=1 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on firmware_class.path=/vendor/firmware sec_debug.cp=3 rcupdate.rcu_expedited=1 transparent_hugepage=never loop.max_part=7`. Linux용 bootargs/CPU reg는 아직 변경하지 않음.
- /reserved-memory에 fb_handover 및 el3mon_reserve, seclog_mem 등 기존 예약 노드 존재. merged.dts에서 lt8912b_1080p60(10행), is_sensor_ov5647@36(37행), ov5647@36(2560행), fb_handover(2830행) 확인. Device Tree 노드 존재 검증이며 status/reg/실제 하드웨어 동작은 별도.
- 다음: dtc 경고 유형 요약 및 대표 메시지, /cpus 각 reg, /memory 및 fb_handover reg 값 조회. 이전 U-Boot bdinfo의 raw 로그 경로 직접 fetch는 404였으므로 기존 요약만으로 주소 안전성 확정하지 않음. 원본 bootargs 및 CPU ID 수정 전 현재 U-Boot/펌웨어/메모리 배치와 비교. 보드 OFF, eMMC 변경 없음.
- 보고서 Section 4 그림은 중복 설치 캡처보다 카메라/HDMI 경로 구조도, 실제 커널 링크 완료, 산출물 검증, 통합 DT 확인 화면을 우선 권장. 번호는 최종 문서 순서에 맞춰 조정.

## EXP-061: 병합 Device Tree 경고 및 CPU 식별값/Framebuffer 예약 주소 확인 (2026-11-27 KST)

- 사용자 dtc 경고 집계: unit_address_vs_reg 102, unit_address_format 38, unique_unit_address 20, avoid_unnecessary_addr_size 2, 총 162개. 대표 경고에서 논리 센서 모듈 노드 `/is_sensor_ov5647@36`에 reg/ranges가 없는 경우와 `/reserved-memory/fb_handover` 및 기존 벤더 예약 노드에 unit address가 없는 경우 확인. 경고만으로 부팅 불가 또는 실제 MMIO 충돌로 판단하지 않음. unique_unit_address의 구체적 경고 및 SoC 기본 DTB와 비교 검토 필요. 이름/속성 임의 수정 금지.
- 사용자 CPU reg(두 32-bit cell, hex): CPU0~7 각각 `0 0`, `0 100`, `0 200`, `0 300`, `0 10000`, `0 10100`, `0 10200`, `0 10300`. 참고 `docs/E85096-LINUX510-BOOT.md` 11.8의 vendor 5.10 DT 값과 일치. 참고 LK/BL31에서 사용한 수정 값은 0,1,2,3,100,101,102,103(hex)이나 현재 U-Boot 환경에서 동일한 BL31/PSCI 해석인지 미검증. 초기 Linux 부팅은 CPU0으로 제한한 진단 구성을 우선 고려하고 8코어는 별도 검증. 현재 원본 merged.dtb는 수정하지 않음.
- fb_handover reg=`0 f9800000 2800000`, [0xF9800000,0xFC000000), 40 MiB. 이전 사용자 실제 bdinfo 원문 `docs/logs/20261113-bdinfo.txt`를 이번에 정확한 경로로 재조회 성공. 첫 DRAM bank [0x80000000,0x100000000) 내에 위치하고 당시 LMB 7개 예약 범위와 직접 겹치지 않음(당시 [0xF0000000,0xF0200000) 및 0xFCC00000 이상 예약 등). 이 비교만으로 실제 적재/커널 예약 안전성은 확정 불가. 전체 merged DT의 memory/reg 및 reserved-memory 범위, firmware와 향후 이미지 적재 주소 확인 필요.
- 다음: 로컬에서 원본 SoC DTB의 역변환 경고를 별도 기록, merged의 unique_unit_address 20개 원문 및 avoid_unnecessary_addr_size 확인, root memory nodes/reg, reserved-memory #address-cells/#size-cells 및 각 하위 노드 reg, PSCI 설정 조회. 추가 파일 작성은 검증 로그만. 실제 DT/bootargs/CPU ID 수정, 보드 구동 및 eMMC 쓰기 없음.

## EXP-062: SoC DTB와 병합 DTB 경고 비교 및 예약 메모리 조회 (2026-11-27 KST)

- 사용자 실제 경고 집계: 병합 전 SoC DTB(현재 DPU 활성화 빌드 산출물이며 수정 전 벤더 원본과는 구분) 154개(unit_address_vs_reg 95, unit_address_format 37, unique_unit_address 20, avoid_unnecessary_addr_size 2), 병합 DTB 162개(각 102/38/20/2). 총 +8, 주소 중복 경고 수 변화 없음. 개별 경고의 동일 여부는 원문 비교 전 확정하지 않음.
- 사용자 제공 20개 duplicate unit-address 경고: USI/syscon 0x11C22000, HSI2C/SPI/UART 0x11D00000 및 0x11D20000, D-PHY/sensor0~2 0x14400000/0x14410000/0x14420000, syscon/ACPM 0x11A50000, LITTLE0/LITTLE1/G3D 0x10070000 및 ABOX 하위 노드 @0. 동일 노드 주소 표기만으로 실제 동시 MMIO 사용 충돌을 확정하지 않음. 주요 통신 노드 status 및 원본 경고와의 차이 검토 필요.
- /reserved-memory의 #address-cells=2, #size-cells=1. 실제 정적 reg: fb_handover 0xF9800000 size 0x02800000; el3mon_reserve 0xBFF80000 size 0x80000; seclog_mem 0xC3000000 size 0x80000; log_itmon 0xEFFEF000 size 0x10000; debug_kinfo_reserved 0xFCFFF000 size 0x1000; ect_binary 0x90000000 size 0x4B000; gnss_rmem 0xEE000000 size 0x600000; cp_rmem 0xD0000000 size 0x8800000; mfc_fw_rmem 0x8A2400000 size 0x400000; log_bcm 0xFC000000 size 0x100000. 나머지 13개 직접 하위 노드는 reg 없음(동적 size 또는 하위 노드 여부 별도 확인). fb_handover의 반열린 범위 [0xF9800000,0xFC000000)는 제시된 정적 reg들과 직접 중첩되지 않으며 log_bcm과 인접. 이전 bdinfo LMB와 직접 겹치지 않음. 전체 예약/메모리 적재 안전성은 미확정.
- 판정: 병합 전후 경고 수 및 정적 예약 영역 조회 PASS. 경고의 무조건 수정이나 재빌드 미수행. 다음은 경고 원문을 경로 제거 후 비교하고, 주요 USI/카메라 노드 status, root memory 및 PSCI method, reg 없는 예약 노드의 size/alloc-ranges/하위 노드를 확인. 초기 부팅은 현재 U-Boot/BL31 호환성 확인을 위해 CPU ID 원본 유지 및 maxcpus=1 진단 후보를 우선 고려, 이후 SMP 확장. 실제 bootargs 수정, RAM 적재, 보드 가동 및 eMMC 쓰기 없음.

## EXP-063: DT 경고 원문, PSCI 및 DRAM 구성 검증과 초기 부팅 후보 설계 (2026-11-27 KST)

- 사용자 `comm -13` 비교 결과, 병합 후 새 경고는 8개로 확인: aud3004x@07의 leading zero 1개, PMIC/GPIO 버튼 3개, cp_mailbox/gnss_mailbox 2개, is_sensor_ov5647@36 1개, fb_handover 1개. 이전 경고 집계와 일치하며 새로운 unique_unit_address 경고 없음. 조회한 HSI2C/SPI/UART 노드(0x11D00000, 0x11D20000의 각 3개) 모두 disabled. 다른 공유 주소의 런타임 동작까지 검증한 것은 아님.
- PSCI compatible=arm,psci-1.0, method=smc 확인. CPU reg 매핑은 변경하지 않음. /memory@80000000 reg=0 80000000 80000000, /memory@880000000 reg=8 80000000 80000000. 이전 U-Boot bdinfo와 동일한 두 2 GiB bank 기술. 당시 LMB에서 bank1 전체가 no-overwrite였으므로 Linux의 실제 사용 가능 메모리 및 안전한 이미지 배치와 구분.
- reg 없는 직접 하위 예약 노드 중 12개 size 확인: memlog_region=0x1400000, abox-rmem=0x1400000, abox-dbg=0x400000, abox-slog=0x2800000, log_backtrace=0x2000, wifibt_if=0xc00000, crypto=0x2000000, vstream=0x1c00000, tui=0xc00000, vframe=0x5800000, vscaler=0x2000000, ext_ui=0x1800000. debug_snapshot은 직접 size 없음(기존 경고에 하위 reg 노드 확인, 전체 하위 구성 미검증). 동적 배치 및 예약 성공은 실제 부팅 시 확인 필요.
- 판정: **지정 DT 구조 및 경고 비교 PASS**. 현재 경고 제거를 위한 소스 재수정/커널 재빌드는 하지 않음. 이 결과는 U-Boot/BL31/실제 DT 하드웨어 동작 또는 전체 메모리 안전성 PASS가 아님.
- 참고 tools/linux510/build-bootimg.sh 및 init 원문 재검토. LK 대상 스크립트의 CPU reg 재매핑, Android header v2 패키징, userdata RW mount 및 LK 복구/재부팅 동작을 사용자 U-Boot에 그대로 적용하지 않음. 최초 시험은 저장장치를 변경하지 않는 RAM 기반 진단 initramfs로 계획. 다음 호스트 작업은 원본 merged.dtb를 보존하고 boot-stage0.dtb 후보 복사본에 maxcpus=1, console=ram, keep_bootcon, earlycon=exynos4210,mmio32,0x13820000, cpuidle.off=1, panic=0, clocksource=arch_sys_counter, clk_ignore_unused, printk.devkmsg=on, loglevel=8, firmware_class.path=/lib/firmware, rdinit=/init 부팅 인자 적용 및 조회. CONFIG_CMDLINE/강제 옵션, UART 노드 확인. 첫 진단은 CPU0, UART 로그, /init 도달 확인을 우선하며 자동 모듈 적재/루트 전환/CPU hotplug는 보류. 실제 U-Boot bootargs 우선순위, RAM 전달 경로와 안전한 적재 위치는 아직 미확정. 보드 OFF, eMMC 쓰기 없음.

## EXP-064: 초기 진단 DTB 부팅 인자 구성 및 커널 내장 cmdline 확인 (2026-11-27 KST)

- 사용자 실행 결과: 기존 merged.dtb 158K(15:31) 유지, boot-stage0.dtb 158K(16:09) 생성. 원본 bootargs는 Android/BSP 기존 설정 그대로이며 신규 DTB의 실제 bootargs=`maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init`. **DTB 복사 및 부팅 인자 반영 PASS**, 실제 커널 수신 cmdline은 미확인. CPU reg 원본 유지.
- 실제 .config: CONFIG_CMDLINE="stack_depot_disable=on kasan.stacktrace=off kvm-arm.mode=protected cgroup_disable=pressure cgroup.memory=nokmem", CONFIG_CMDLINE_EXTEND=y, CMDLINE_FROM_BOOTLOADER/FORCE not set. DT 지정 인자 외 커널 내장 문자열도 고려 필요. 참고 docs/E85096-LINUX510-BOOT.md 11.9에서는 EL1 부팅에서 KVM is not available 확인; 현재 U-Boot 진입 EL/실제 KVM 동작은 미검증. 기존 설정 유지, 실제 /proc/cmdline 및 부팅 로그로 검증 예정.
- 다음: 별도 `linux510-out-base/stage0-initramfs`에 ARM64 Ubuntu 22.04 컨테이너의 busybox-static 바이너리 확보, ELF architecture/정적 링크 검사. PID1은 proc/sysfs/devtmpfs 마운트, /dev/kmsg로 stage0 marker/kernel release/cmdline/CPU online 및 주기적인 alive 로그 출력, 종료하지 않음. 커널의 gen_init_cpio(없으면 해당 소스의 호스트 컴파일)로 newc archive 및 gzip 생성, archive 목록/무결성 확인. 초기 진단에는 144개 모듈을 자동 적재하지 않고 USB gadget, watchdog 활성화, eMMC 마운트 및 root 전환, LK 전용 복구 도구를 제외. 실제 U-Boot 이미지 전달 수단/안전한 RAM 배치/DT 수정 정책은 별도 확인 필요. 호스트 initramfs 생성은 아직 미수행, 보드 OFF 및 eMMC 변경 없음.

## EXP-065: ARM64 정적 BusyBox 확보 확인 (2026-11-27 KST)

- 사용자 실행: WSL2 Ubuntu에서 `sudo docker run --rm --platform linux/arm64 ubuntu:22.04`를 사용하여 ARM64 busybox-static 패키지를 설치하고 컨테이너의 /bin/busybox 바이트를 `linux510-out-base/stage0-initramfs/busybox`로 저장. sudo 비밀번호 입력 후 진행.
- 사용자 화면 실측: busybox-static 패키지 버전 `1:1.30.1-7ubuntu3.1`, ARM64 패키지 설치 완료. file 결과 ELF 64-bit LSB executable, ARM aarch64, statically linked, stripped, GNU/Linux 3.7.0. ls 표시 약 1.8M, 실행 권한 부여 확인. readelf 결과 Class ELF64, Machine AArch64. **ARM64 정적 BusyBox 확보 PASS**. `debconf: delaying package configuration, since apt-utils is not installed`는 설치 실패가 아님. 실제 E850-96 실행은 미검증.
- 다음: 동일 stage0 디렉터리에 최소 PID1 `/init` 작성. /proc, /sys, /dev 마운트 및 /dev/kmsg 진단 로그로 PID, uname, cmdline, CPU online, 주기적 생존 메시지 출력. 모듈 자동 적재, eMMC 마운트/쓰기, USB gadget, watchdog 구동, root 전환 제외. 커널 소스의 usr/gen_init_cpio.c를 호스트 도구로 컴파일하여 manifest 기반 newc cpio 및 gzip 생성. archive 목록, gzip 무결성 및 해시 검증 예정. 실제 U-Boot의 이미지 전달/적재 주소 및 커널 초기화 미검증. 보드 전원 OFF 유지.

## EXP-066: Stage 0 진단 initramfs 생성 및 아카이브 확인 (2026-11-27 KST)

- 사용자 화면: 최소 PID1 스크립트 작성, 호스트 gen_init_cpio 빌드 및 manifest 기반 newc/gzip 이미지 생성 후 cpio -itv 출력. ls에서 `stage0-initramfs/initramfs.cpio.gz` 943K(16:23) 확인. 명령의 set -e/pipefail 및 gzip -t 후 후속 출력으로 호스트 생성/압축 무결성 검사 성공 판단.
- 실제 archive 목록: bin, dev, proc, sys (0755), tmp (1777), bin/busybox 1794520 bytes (0755), init 514 bytes (0755), dev/console c 5:1 (0600), dev/null c 1:3 (0666), dev/kmsg c 1:11 (0600), root:root. cpio 3509 blocks. SHA256 출력 확인. 화면에서 읽은 해시 `203d60de8524eb89c6ab0deb55e4f219c52e1d889673b9ec997c0783dd4ade8d` (추후 로컬 sha256sum으로 재확인).
- **Stage0 initramfs 호스트 제작 PASS**, E850-96 실행 미검증. 스크립트는 사용자 공간 저장장치 마운트/쓰기, 모듈 자동 적재, USB gadget, root 전환을 수행하지 않음. 현재 mount 반환값을 검사하지 않으므로 STAGE0 INIT SUCCESS 문자열만으로 proc/sys/dev 마운트 성공까지 확정하지 않음. 실제 /proc/cmdline, CPU online, 주기적 alive 로그와 함께 판단.
- 다음: 실제 커널 .config의 BLK_DEV_INITRD/RD_GZIP/BINFMT_ELF/BINFMT_SCRIPT/PROC_FS/SYSFS/DEVTMPFS/PRINTK/EARLYCON 관련 설정 확인, archive 내부 /init 원문 대조 및 부팅 산출물 크기/해시 확인. 이후 U-Boot 콘솔의 booti/bootm 및 호스트 이미지 수신 수단 지원 여부를 help로 읽기 전용 조회. 보드 부팅/RAM 적재/eMMC 쓰기 아직 없음. 현재 4.10절은 생성 결과 기준 작성 가능.

## EXP-067: 초기 Linux 부팅 산출물 최종 호스트 검증 (2026-11-27 KST)

- 사용자 실제 출력: CONFIG_BLK_DEV_INITRD, RD_GZIP, BINFMT_ELF, BINFMT_SCRIPT, PROC_FS, SYSFS, DEVTMPFS, PRINTK, SERIAL_EARLYCON 모두 y. ARM64 raw Image offset 56의 magic `41 52 4d 64` 확인. 파일 표시 크기 Image 45M, boot-stage0.dtb 158K, initramfs.cpio.gz 943K.
- SHA256 Image `19ffd7489581c242ddecb06257600ec36ef0d8e80a139e7cc9dbf153efe59fc2`; boot-stage0.dtb `ec2403e42b20ae80449eb8224f3f0d9509dfefb9c2a2367b4920fd3e2fab557a`; initramfs.cpio.gz `203d60de8524eb89c6ab0deb55e4f219c52e1d889673b9ec997c0783dd4ade8d`. initramfs hash EXP-066과 일치. 실제 byte 크기/ARM64 header text_offset/image_size 및 보드 전송 후 해시 검증은 이후 수행.
- 판정: **호스트 부팅 산출물 및 지정 커널 옵션 검증 PASS**, 실제 이미지 로딩/커널 실행/압축 해제/PID1/UART 동작 미검증. 다음 사용자 USB-UART(1.8 V) 기존 환경으로 U-Boot 프롬프트 진입, autoboot 중단 후 읽기 전용 `version`, `help booti`, `help loady`, `help loadb`, `help fastboot`, `help tftpboot`, `help dhcp`, `help load`, `help usb`, `help hash`, `printenv loadaddr kernel_addr_r fdt_addr_r ramdisk_addr_r bootargs bootm_low bootm_size`, `bdinfo` 조회. 지원 명령 확인 후 전송 경로 선택. 이전 USB/네트워크/EFI 부팅 실패와 LK 참고 환경 차이를 고려. 아직 실제 RAM 적재, boot 실행, eMMC write, saveenv/flash 미수행.

## EXP-068: 현재 U-Boot의 부팅/이미지 전송 명령 지원 확인 (2026-11-27 KST)

- 사용자 실제 U-Boot `version`: 2026.01-dirty (Oct 15 2026 18:19:33 +0900), aarch64-linux-gnu-gcc 13.3.0, GNU ld 2.42. 보드 U-Boot 프롬프트 진입 성공.
- 실제 `help` 출력으로 booti, bootm, loady, loadb, fastboot, tftpboot, dhcp, load, usb 명령 존재 확인. `help hash`는 Unknown command. booti 구문 `booti [addr [initrd[:size]] [fdt]]`이며 RAW initrd 크기를 명시할 수 있음. 비압축 ARM64 Image를 직접 실행하는 후보 경로. loady는 serial YMODEM, loadb는 serial Kermit, fastboot는 USB/UDP 모드와 -l/-s 버퍼 옵션을 지원. fastboot 도움말 기본 버퍼 주소 0x8a000000, 크기 0x30000000은 안전한 적재 주소를 확정하는 근거가 아니며 그대로 사용하지 않음.
- 판정: **명령 존재 확인 PASS**. 실제 USB/네트워크 컨트롤러 동작이나 fastboot 전송 성공을 의미하지 않음. 기존 실험의 USB 컨트롤러 미검출을 고려해 이미 검증된 UART 연결에서 YMODEM을 유력한 후보로 선정하되, 먼저 메모리/환경/CRC32 확인 후 작은 DTB의 전송 검증 계획 수립. 큰 Image는 UART에서 오래 걸리므로 다른 실제 사용 가능한 경로도 비교. hash 미지원으로 crc32 명령의 존재 및 호스트 CRC32 대조 가능 여부 확인 예정.
- 다음: U-Boot `printenv loadaddr kernel_addr_r fdt_addr_r ramdisk_addr_r bootargs bootm_low bootm_size fdt_high initrd_high`, `bdinfo`, `help crc32`, `help fdt`, 필요시 `help dm` 등의 조회. 정확한 Image/DTB/initramfs byte 크기와 ARM64 Image 헤더 및 정적/동적 예약 메모리, U-Boot LMB와 실제 주소 선택 및 relocation을 별도 검토. 아직 loady/fastboot/booti 실행, 메모리 적재, 환경 변경 및 eMMC 쓰기 없음.

## EXP-069: U-Boot 적재 환경 및 LMB 재확인 (2026-11-27 KST)

- 사용자 실제 printenv: loadaddr=kernel_addr_r=0x80000000, fdt_addr_r=0x8c000000, ramdisk_addr_r=0x8c300000. bootargs/bootm_low/bootm_size/fdt_high/initrd_high 미정의. 기본값을 후보로 검토하되 kernel Image header 및 실제 booti relocation 검증 전 최종 주소 확정하지 않음.
- bdinfo 재조회: DRAM bank0 [0x80000000,0x100000000), bank1 [0x880000000,0x900000000), 기존 EXP-012와 동일. LMB 예약 7개, bank1 전체 no-overwrite. bank0 예약 [0xbab00000,0xc0000000), [0xf0000000,0xf0200000), 0xfcc00000/0xfcea4000/0xfcea6000부터의 일부 영역, [0xfceede00,0x100000000). relocaddr 0xfff06000, fdt_blob 0xfdeede10, irq_sp/sp start 0xfdeede00, UART 115200, current eth unknown, eth-1addr not set, IP null. 기본 후보 주소들은 bank0의 표시 LMB 예약 밖이며 알려진 정적 DT 예약 영역과 직접 겹치지 않음(실제 점유 범위/추가 예약 검증 필요).
- help crc32 지원: crc32 address count [addr]. help fdt 지원: addr, header, print, rsvmem print 등. **환경 및 명령 조회 PASS**. hash 미지원 대안으로 호스트 zlib.crc32와 U-Boot crc32를 exact byte count로 비교 예정. CRC32는 전송 오류 검사이며 암호학적 인증 아님.
- 다음: U-Boot 콘솔 유지 상태에서 별도 WSL 터미널로 Image/DTB/initramfs exact bytes, hex length, CRC32 및 SHA256, Image header text_offset/image_size/flags, DT memreserve 및 debug_snapshot 하위 reg/ranges 조회. lrzsz의 sb 설치 여부 확인. 작은 DTB 한 개를 YMODEM으로 전송하는 후보 주소 0x8c000000은 추가 예약 확인 이후 시험. 115200에서 45 MiB raw Image 전송은 매우 느리므로 실제 경로/압축 지원 검토 후 진행. 부팅 중 U-Boot의 FDT/initrd/커널 재배치와 실제 cmdline 검증 필요. 현재 RAM 적재/booti/환경 변경/eMMC 쓰기 없음.
- 명령 참고: https://docs.u-boot.org/en/v2026.10/usage/cmd/loady.html (filesize), https://docs.u-boot.org/en/stable/usage/cmd/booti.html (raw initrd size, relocation), https://manpages.ubuntu.com/manpages/noble/man1/minicom.1.html (file transfer).

## EXP-070: 부팅 산출물 정확한 크기/CRC32 및 DT 예약 조회 (2026-11-27 KST)

- 사용자 호스트 실측: Image 46926148 B (0x02cc0944), CRC32 ffaf7bbe; boot-stage0.dtb 161360 B (0x27650), CRC32 6fd1c9db; initramfs.cpio.gz 965366 B (0xebaf6), CRC32 36378745. ARM64 헤더 text_offset=0, image_size=0x2cc0000, flags=0xa (little endian, 4 KiB page, bit3 placement flag). 파일 크기는 header image_size보다 0x944 B 크므로 전송/CRC는 실제 파일 전체 기준. 0x80000000은 2 MiB 정렬 충족.
- DT explicit /memreserve 없음; /reserved-memory/debug_snapshot props #address-cells, #size-cells, phandle. 하위 reg: header 0xf0000000/0x10000, log_kernel 0xf0010000/0x200000, log_platform 0xf0210000/0x200000, log_first 0xf0610000/0x200000, log_kevents 0xf0810000/0x430000, log_kevents_small 0xf0810000/0xa6000, log_arrdumpreset 0xf0d10000/0x400000. kevents/small 주소 중첩은 실제 의미/런타임 추가 확인 필요. 조회한 snapshot 범위는 이미지 후보들과 직접 중첩 없음. /memreserve 부재는 /reserved-memory 부재와 다름.
- 기본 env 기준 적재 후보의 반열린 범위: Image [0x80000000,0x82cc0944), DTB [0x8c000000,0x8c027650), initramfs [0x8c300000,0x8c3ebaf6). 서로 및 현재까지 확인한 정적 DT/LMB 영역과 직접 겹치지 않음. 실제 booti relocation/동적 예약/펌웨어 동작은 별도 검증. 처음에는 DTB만 0x8c000000에 YMODEM 전송 시험.
- 사용자 `command -v sb` 결과 `/usb/bin/sb`로 기재(일반적인 /usr/bin/sb와 다르므로 실제 경로 및 sb --version 재확인 권장). Minicom 업로드 경로를 DTB 디렉터리로 설정하거나 파일명 입력창에 절대 경로 사용. U-Boot `loady 0x8c000000` 기본 115200, Minicom Ctrl+A S YMODEM에서 boot-stage0.dtb 하나만 선택. 수신 Total Size 0x27650, printenv filesize, crc32 0x8c000000 0x27650 기대값 6fd1c9db. 일치 후 fdt addr 0x8c000000 (working FDT, -c 금지), fdt header, fdt print /chosen bootargs 조회. 이번 기록 시점에는 실제 YMODEM 미실행, kernel/initramfs 적재/booti/saveenv/eMMC 쓰기 없음.

## EXP-071: 첫 DTB YMODEM 전송 시도 및 수신 시간 초과 (2026-11-27 KST)

- 사용자 화면: WSL `/usr/bin/sb`, lrzsz 0.12.21rc 확인. U-Boot `loady 0x8c000000`에서 115200 bps YMODEM 대기 및 C 출력 확인. Minicom Ctrl+A S 업로드 메뉴/디렉터리 탐색으로 boot-stage0.dtb 선택 시도. `Timed out`, `## Binary (ymodem) download aborted`, 업로드 창의 `Unknown command 'B00000000000000'` 계열 출력 확인. 전송 성공/수신 크기/CRC 미확인. 시간 초과 후 바이너리 프로토콜 신호가 U-Boot CLI로 전달됐을 가능성, 송신 프로토콜 설정 오류 가능성도 배제하지 않음.
- 다음: 송신 중단 후 U-Boot 프롬프트 확인, `printenv loadxy_timeout`으로 기존 값 기록, RAM 환경에만 `setenv loadxy_timeout 0` 설정(공식 loady 문서상 초기 수신 대기 무제한; saveenv 금지). Minicom Ctrl+A O File transfer protocols의 ymodem upload 설정 `/usr/bin/sb -vv`, U/D=U, IO-Red.=Y 확인 후 loady 재시도. 성공 시 filesize=27650 및 CRC32=6fd1c9db 대조. 이번 시점에서는 timeout 변경/재전송은 아직 사용자 실행 미확인. 실패 시 기존 serial 상태 및 프로토콜 설정 추가 진단. eMMC 쓰기/booti 없음.
- 참고: https://docs.u-boot.org/en/v2026.10/usage/cmd/loady.html ; https://man7.org/linux/man-pages/man1/minicom.1.html

## EXP-072: YMODEM 기반 DTB RAM 적재 및 CRC32 검증 성공 (2026-11-27 KST)

- 사용자 Minicom File transfer protocols 화면 확인: ymodem upload B 항목 `sb -vv`, Name Y, U/D U, FullScr N, IO-Red Y, Multi Y로 정상. 기존 `loadxy_timeout` 미정의 상태에서 RAM 환경에 `setenv loadxy_timeout 0` 적용, 파일 선택 창 대신 파일 경로 직접 입력 방식으로 변경 후 재시험 안내. 사용자 성공 화면에서 `loadxy_timeout=0` 확인. 두 변경의 개별 효과는 분리 검증하지 않음.
- 사용자 실제 U-Boot `loady 0x8c000000` 출력: Ready for binary (ymodem) download to 0x8C000000 at 115200 bps, Total Size=0x00027650=161360 Bytes, Start Addr=0x8C000000. `printenv filesize`: 27650. `crc32 0x8c000000 0x27650`: CRC32 for 8c000000 ... 8c02764f ==> 6fd1c9db. 호스트 EXP-070 값과 일치.
- **DTB UART YMODEM 전송 및 CRC32 검증 PASS**. 실제 저장 매체 쓰기 없이 DRAM 적재 확인. FDT 구조 해석 및 Linux 실행은 아직 미검증. 전송 CRC 일치는 오류 검출 결과이며 암호학적 인증 아님.
- 다음: `fdt addr 0x8c000000` (working FDT, -c 금지), `fdt header`, `fdt print /chosen bootargs`로 수신 DTB 확인. 정상인 경우 initramfs.cpio.gz를 `loady 0x8c300000`으로 동일 방식 전송, filesize=ebaf6 (965366 bytes), `crc32 0x8c300000 0xebaf6` 기대값 36378745 대조. 보드 전원 유지, reset/saveenv/flash/booti 미실행. 대용량 Image 전송은 별도 경로/압축 검토 후 결정.
- 보고서 그림 13: 사용자가 제공한 DTB 수신 완료 및 CRC32 검증 화면을 (a), (b)로 묶어 사용 가능. 실제 Linux 부팅 성공과 구분.

## EXP-073: YMODEM 기반 initramfs DRAM 적재 및 CRC32 검증 성공 (2026-11-27 KST)

- 사용자 실제 화면: `loady 0x8c300000`, 115200 bps, Total Size=0x000ebaf6=965366 Bytes, Start Addr=0x8C300000. `printenv filesize` = ebaf6. `crc32 0x8c300000 0xebaf6` 출력: CRC32 for 8c300000 ... 8c3ebaf5 ==> 36378745. 호스트 EXP-070 값과 일치. **initramfs UART YMODEM 전송 및 CRC32 검증 PASS**. DTB도 EXP-072에서 전송/CRC PASS. DTB fdt header/bootargs 조회 출력은 이번 사용자 화면에 없어 완료로 기록하지 않음.
- 다음: raw Image 46926148 B를 UART 115200 8N1에서 보내면 이상적 하한도 약 68분이므로 gzip 압축 전송을 우선 검토. U-Boot 실제 `help unzip`, `printenv kernel_comp_addr_r kernel_comp_size`로 지원/설정 조회, `fdt addr 0x8c000000` (working FDT, -c 금지), `fdt header`, `fdt print /chosen bootargs` 확인. 별도 WSL에서 원본 보존하고 stage0-initramfs/Image-stage0.gz 생성, gzip -t 및 gzip -dc | cmp 로 원본 일치 확인, 정확한 압축 파일 크기/CRC32 출력. 아직 압축 이미지 수신/압축 해제 주소 및 방식 확정 전. unzip 지원 시 별도 RAM source에서 kernel_addr_r로 bounded decompress 및 raw Image CRC ffaf7bbe 재확인을 검토; 미지원이면 booti 압축 해제 버퍼 범위를 따로 계산하거나 raw 전송. U-Boot booti v2026.01 문서: https://docs.u-boot.org/en/v2026.01/usage/cmd/booti.html (압축 지원은 빌드별, kernel_comp_size의 최대 10배 해제 범위). 기존 eMMC 쓰기/영구 환경 저장 없음. 보드 전원 유지.
- 보고서 그림 14 후보: 실제 initramfs 수신 완료 및 CRC32 일치 단일 화면. 최초 Linux 부팅은 아직 미수행.

## EXP-074: GZIP 커널 생성 및 U-Boot unzip 지원 확인 (2026-11-27 KST)

- 사용자 실제 U-Boot 화면: `help unzip` 지원, 구문 `unzip srcaddr dstaddr [dstsize]`. `kernel_comp_addr_r=0x88000000`, `kernel_comp_size=0x4000000`. `fdt addr 0x8c000000` working FDT 설정 성공, header magic 0xd00dfeed, totalsize 0x27650(161360), version 17, last_comp_version 16, memreserve count 0. `fdt print /chosen bootargs`에서 maxcpus=1, console=ram, keep_bootcon, earlycon 시작 부분 조회 확인(화면 오른쪽 잘려 전체 문자열 미확인). EXP-072 DTB CRC 일치 근거 유지.
- 호스트 실제 gzip 검증: `Compressed Image Verification PASS` (gzip -t, decompressed bytes cmp 원본 성공). Image-stage0.gz 19153915 B = 0x012443fb, CRC32 53753da7, 원본 46926148 B. 약 59.2% 크기 감소. 원본 보존. **압축 파일 호스트 검증 PASS**, U-Boot 압축 해제는 아직 미실행.
- 계획: 압축 source [0x88000000,0x892443fb), raw output [0x80000000,0x82cc0944), DTB [0x8c000000,0x8c027650), initrd [0x8c300000,0x8c3ebaf6). 기본 env와 기존 조회된 LMB/정적 DT 예약 범위 기준 상호 중첩 없음. 별도 `unzip` 방식으로 booti 자동 압축 해제의 큰 임시 버퍼 사용을 회피. `loady 0x88000000` 후 YMODEM Image-stage0.gz 전송, filesize=12443fb, crc32 0x88000000 0x12443fb 기대 53753da7. 일치한 경우에만 `unzip 0x88000000 0x80000000 0x03000000` (48 MiB 출력 상한, 후보 [0x80000000,0x83000000), 다른 적재 범위와 분리). 해제 출력 길이 0x02cc0944 및 `crc32 0x80000000 0x02cc0944` 기대 ffaf7bbe, `md.b 0x80000038 4` 기대 41 52 4d 64, 기존 DTB/initrd CRC 재확인. 사용자 보드 소스 cmd/unzip.c 직접 조회는 404, upstream v2026.01 파일 조회도 실패하여 실행 구문은 실제 help 출력 근거. 실제 구현 동작은 보드 결과로 검증. `kernel_comp_size` 변경 불필요, eMMC 쓰기/saveenv/booti 미수행. 실제 부팅 시 initrd 정확한 길이 0xebaf6 별도 지정 필요(filesize가 변경될 수 있음). 전원 유지.

## EXP-075: 압축 커널 YMODEM 전송 및 U-Boot 압축 해제 검증 성공 (2026-11-27 KST)

- 실제 사용자 U-Boot 화면: `loady 0x88000000`, 115200 bps, Total Size=0x012443fb=19153915 Bytes, Start Addr=0x88000000; filesize=12443fb; crc32 0x88000000 0x12443fb => 53753da7. EXP-074 압축 파일 호스트 CRC 일치.
- `unzip 0x88000000 0x80000000 0x03000000`: Uncompressed size 46926148 = 0x2CC0944. filesize=2cc0944. `crc32 0x80000000 0x02cc0944` => ffaf7bbe; `md.b 0x80000038 4` => 41 52 4d 64 (ARMd). 기존 DTB `crc32 0x8c000000 0x27650` => 6fd1c9db; initramfs `crc32 0x8c300000 0xebaf6` => 36378745. 모두 호스트 기준 일치. **압축 커널 전송/압축 해제/세 부팅 이미지 CRC32 검증 PASS**. Linux 실제 실행 미검증.
- 다음 최초 stage0 RAM boot: 사용자 기존 default 환경에 fdt_high/initrd_high 미정의였음. 높은 주소의 예약/하위 debug_snapshot 및 2번째 bank LMB 제한을 피하도록 RAM 환경 변수 `setenv fdt_high 0x90000000`, `setenv initrd_high 0x90000000`을 적용하는 보수적 배치 정책. U-Boot 2026.01 공식 env 문서(https://docs.u-boot.org/en/v2026.01/usage/environment.html)에 근거. 실제 재배치 위치와 부팅 로그로 검증. saveenv 금지. 기존 DT bootargs 및 CPU0/idle 제한 유지. `booti 0x80000000 0x8c300000:0xebaf6 0x8c000000` (raw initramfs의 명시적 실제 길이 사용, 현재 filesize는 커널 크기이므로 사용하지 않음). 공식 booti 문서 https://docs.u-boot.org/en/v2026.01/usage/cmd/booti.html. Minicom 전체 로그 확보 권장. U-Boot가 Linux로 제어권 이전 후에는 정상적으로 프롬프트에 돌아오지 않을 수 있음. UART 로그/오류/정지 지점 기록, 정상 판단은 stage0 PID1 및 실제 cmdline/CPU online/alive 반복 확인 기준. 실제 boot 명령 및 추가 환경 변경은 아직 사용자 실행 미확인. eMMC 쓰기 및 영구 환경 저장 미수행. reset/power-off 시 DRAM 데이터 소실.
- 보고서 그림 15: 사용자 실제 압축 커널 수신 및 해제, raw CRC/magic, DTB/initramfs CRC 재검증 스크린샷.

## EXP-076: U-Boot 기반 Linux 최초 RAM 부팅 및 PID 1 지속 실행 확인 (2026-11-27 KST)

- 이전 EXP-075 세 이미지 CRC 검증 성공 후 사용자 화면에서 `setenv fdt_high 0x90000000`, `setenv initrd_high 0x90000000` 적용 확인. 안내한 booti 구문 `booti 0x80000000 0x8c300000:0xebaf6 0x8c000000`. 이번 화면에는 booti 명령 실행 원문/재배치 주소/초기 커널 로그가 없어 원본 UART 로그 확보 후 상세 검증 예정.
- 사용자 18:19 KST 제공 실제 Minicom 화면: 커널 시간 277.053563~407.112089초, CPU 0, busybox PID 1, `[stage0] System alive`가 약 5초 간격으로 반복 출력. 이는 작성한 /init의 마지막 무한 루프에 도달하여 Linux 사용자 공간이 실제 실행 중임을 입증. **최초 Stage 0 RAM 부팅 및 PID 1 지속 동작 PASS**(초기 로그, /proc/cmdline, CPU online, 마운트 상태 등 상세 검증 별도). 대화형 셸 없음은 설계 의도. 실제 Debian 12/8코어/모듈/OV5647/HDMI 동작 성공으로 확대 해석하지 않음.
- 다음: 보드 전원 및 Minicom 연결 유지, 별도 WSL에서 `~/soc-project/boot-stage0-uart.log` 존재/크기 확인 및 초기 부팅/PID1 로그 추출, 실제 커널 버전/명령줄/CPU online/재배치 위치/오류 확인. 캡처 파일 경로/저장 성공은 현재 화면에서 직접 확인되지 않음. 아직 reset/전원 종료/추가 모듈 적재/eMMC 쓰기 없음. 보고서 그림 16 후보: 최초 Linux 부팅 및 Stage0 PID1 주기적 생존 로그. 초기 로그와 함께 최종 작성.

## EXP-077: 최초 Stage 0 Linux 부팅 로그 상세 검증 (2026-11-27 KST)

- 사용자 제공 `붙여넣은 텍스트(1).txt` 119줄은 전체 UART 원본이 아니라 `head -n 80`, Stage0 첫 15줄, 오류 키워드 grep 출력의 발췌본. 실제 로그 `~/soc-project/boot-stage0-uart.log`는 사용자 ls 결과 36K, 18:20, root:root. 최초 보드 실행 `booti 0x80000000 0x8c300000:0xebaf6 0x8c000000` 원문 확인. Ramdisk 재배치 0x8ff14000, end 0x8ffffaf6 OK; DTB 재배치 0x8fee9000, end 0x8ff1364f OK. 0x90000000 상한 아래 및 상호 비중첩. Starting kernel 확인.
- 실측 kernel release 5.10.157-g3b6b9ca51034-dirty, Android Clang/LLD 14.0.7, #2 SMP PREEMPT, physical CPU 0x0 [0x410fd051], Machine model Samsung ERD3830 board based on EXYNOS3830. earlycon exynos4210 MMIO32 0x13820000 및 bootconsole enabled. KVM is not available. Ignoring kvm-arm.mode. EFI not found (직접 booti 경로에서 정상적으로 예상 가능한 상태; EFI 경로 미검증).
- Stage0 실측: PID1 reached 1.867953 s, kernel 1.880010 s, aarch64 1.882526 s, cmdline 1.888151 s, CPU online 0 at 1.921615 s, STAGE0 INIT SUCCESS 1.925042 s, first System alive 6.933321 s, 다음 약 5 s 간격. EXP-076 사용자 화면으로 407.112089 s까지 계속 동작 확인. 위 시간은 kernel log 기준이며 전원 인가~부팅 시간 아님. 실제 /proc/cmdline에 CONFIG_CMDLINE_EXTEND의 내장 문자열과 DT bootargs 모두 존재. /proc/cmdline 및 /sys/devices/system/cpu/online 값은 procfs/sysfs 접근 성공 근거. devtmpfs mount 결과는 스크립트 미검사로 아직 확정 불가. **Stage0 커널 실행, PID1, CPU0, proc/sys 진단 및 생존 로그 PASS.**
- DRAM 1048576 pages(4 KiB 기준 4 GiB), DMA32 524288 pages 및 Normal 524288 pages 확인. 동적 CMA ext_ui 24 MiB/vscaler 32 MiB/crypto 32 MiB/vframe 88 MiB/mfc_fw_rmem 4 MiB는 고주소 bank1에 배치; tui 12 MiB/vstream 28 MiB는 bank0. 로그에 fb_handover [0xf9800000,0xfc000000) 40960 KB 실제 예약 확인. 총 물리 메모리와 Linux 가용 메모리는 구분. 이전 U-Boot LMB bank1 no-overwrite는 U-Boot 단계 정책이며 Linux allocator가 bank1을 인식/예약한 것과 동일 의미 아님. 실제 CMA 소비자 DMA 주소 폭/할당 성공, framebuffer 출력, 전체 예약 중첩/가용량은 미검증.
- 경고 분석: U-Boot exynos-trng SMC init -1/No RNG device(하드웨어 RNG 초기화 실패, Linux 난수 공급 전반의 실패로 단정하지 않음); failed to register cpuidle driver (cpuidle.off=1과 관련 가능, 정확한 return code/원인 미검증); regulatory.db -2 및 cfg80211 load fail (최소 initramfs firmware 미포함, Wi-Fi 동작 미검증); unable to open an initial console (regular console 장치 초기화 미검증, earlycon 로그 및 PID1 실행 성공). panic=0 등 오류 grep에 포함된 cmdline은 실제 panic 아님. 제공 발췌에서 Oops/Kernel panic 관찰 없음. 전체 로그 검토 및 장기 안정성 미검증.
- 다음: 원본 UART 로그를 WSL 호스트에서 snapshot 파일로 복사하고 SHA256/핵심 로그 추출, 원본 첨부 또는 보존. 보드 전원 및 UART 유지, 현재 Stage0는 대화형 셸/모듈 미포함이므로 런타임에서 바로 modprobe 실행 불가. Stage1 별도 initramfs 설계(기존 144개 모듈의 의존성/크기, BSP 초기화 순서, USB ACM/ECM 사용자 공간 접근 검토, auto-watchdog/cpuhp/카메라/HDMI 동시 적재 금지). 차기 재부팅 시 이미지 재전송 필요 가능성 및 빠른 전송 경로 검토; 현재 이미지 잔존 가정 금지. eMMC 쓰기/영구 환경 저장 없음. Section5는 최초 RAM 부팅 성공을 근거로 작성 가능, Debian/8코어/카메라/HDMI 동작과 구분.

## EXP-078: Stage 1 모듈 의존성 및 USB Gadget 설정 확인 (2026-11-27 KST)

- 사용자 실제 WSL 출력: kernel.release 5.10.157-g3b6b9ca51034-dirty, find *.ko 총 144개. 요청한 Stage 1 후보 18개 모두 발견. 의존성 없는 항목: exynos-chipid_v2, pinctrl-samsung-core, i2c-exynos5, i2c-s3c2410, acpm-mfd-bus, usb_notify_layer. 직접 depends: exynos-reboot=exynos-chipid_v2,dss,s2mpu12-regulator; clk_exynos=cmupmucal; exynos-pd=exynos-cpupm,dwc3-exynos-usb,snd-soc-samsung-abox,cmupmucal; exynos_acpm=dss; s2mpu12_mfd=snd-soc-aud3004x-5p,exynos_acpm; s2mpu12-regulator=s2mpu12_mfd,exynos_acpm,pmic_class; dw_mmc-exynos=dw_mmc,dw_mmc-pltfm,cmupmucal,dw_mmc-exynos-fmp,exynos-pmu; phy-exynos-usbdrd-super=s2m_pdic_module,exynos-cpupm; usb_notifier=ifconn_notifier,usb_notify_layer,dwc3-exynos-usb; s2m_pdic_module=ifconn_notifier; dwc3-exynos-usb=exynos_pm_qos,phy-exynos-usbdrd-super,exynos-cpupm; e850-vbus=dwc3-exynos-usb. 직접 의존성과 재귀적 의존성 구분.
- 실제 config: MODULES=y, MODULE_SIG=y, MODULE_SIG_FORCE not set, DEVTMPFS=y, USB_DWC3=y, USB_DWC3_GADGET not set, USB_DWC3_DUAL_ROLE=y, USB_GADGET=y, USB_LIBCOMPOSITE=y, USB_CONFIGFS=y, USB_CONFIGFS_ACM=y, USB_CONFIGFS_ECM=y. DUAL_ROLE 구성은 gadget 기능을 포함하는 후보이며 실제 USB Device Controller/ACM/ECM 및 서명 정책의 런타임 검증은 남음. **후보 모듈 존재 및 지정 config 확인 PASS**. 모듈 적재 성공으로 확대 해석하지 않음.
- 다음: WSL의 별도 stage1-initramfs/root/lib/modules/$KVER에 modules.order의 142개와 두 외부 모듈을 원본 보존 복사, modules.order 설치 경로에 맞게 기록, modules.builtin 및 가능하면 modules.builtin.modinfo 복사. 서명/버전 정보를 보존하기 위해 아직 strip 미적용. depmod -b (필요 시 System.map 심볼 진단) 및 host modprobe --show-depends -C /dev/null -d staging root -S KVER로 실제 대상에서는 적재하지 않고 재귀 의존성 확인. 모든 모듈을 자동 적재하지 않음. 초기 watchdog/CPU hotplug/카메라/HDMI 자동 활성화 보류, exynos-pd 등 의존 드라이버의 자동 실행은 별도 검토. 이후 필요한 모듈 closure 선정, Stage 1 PID1/USB 접속/원격 재부팅 방안 설계. Stage0 원본 UART snapshot 보존 완료 여부는 아직 사용자 출력 없음. 현재 보드 Stage0 실행 유지, 저장장치 변경 및 재부팅 없음.

## EXP-079: Stage 1 의존성 조회 일부 확인 및 주말 작업 전 점검 (2026-11-27 KST)

- 사용자 화면의 `modprobe --show-depends` 출력 후반부에서 stage1-initramfs/root/lib/modules/5.10.157-g3b6b9ca51034-dirty 경로의 s2mu106_mfd, mcu_ipc, cpif, s2mu106_pmeter, s2m_muic_module, s2m_pdic_module, phy-exynos-usbdrd-super, dwc3-exynos-usb, extra/e850-vbus 등 insmod 계획 출력 확인. 이는 호스트 의존성 조회이지 실제 모듈 삽입 로그가 아님. 화면 앞부분/depmod 결과/전체 모듈 수 및 vermagic 집계/각 명령 종료코드는 이번에 제공되지 않아 전체 검증 완료로 기록하지 않음.
- 사용자 보고 Minicom 커널 시간 2753초(약 45분 53초). Stage0 장시간 실행 정황을 기록. 무인 48시간 운용의 열/전원 안전성과 실제 원격 reset 수단은 미검증. 현재 Stage0는 대화형 셸 없음. 주말에는 WSL 호스트 작업 가능, 실제 Stage1 부팅은 물리 또는 검증된 원격 전원/리셋 접근 필요. 실험실 정책 및 무인 안전 확인되지 않은 경우 성공 UART 로그를 보존하고 보드 전원을 정상적인 실험실 전원 차단 절차로 끄는 방향 권장(현재 Stage0 사용자 스크립트 eMMC mount/write 없음; 전체 장치 상태까지 보증하지 않음). 원격 작업용 PC 전원/절전/접속은 별도 확인. 실제 종료/재부팅 여부는 미확인.
- 다음: 기존 stage1-initramfs/root에서 144개 복사 여부, modules.dep, vermagic 및 전체 모듈 의존성 오류를 재확인하고 적재 대상 closure 선정. Stage1 제작/USB 셸 및 reboot 검증 후 실제 주변장치 실험. 재부팅 시 기존 RAM 이미지 잔존 가정 금지, 필요 시 재전송. eMMC 기록/영구 환경 변경 없음.

## EXP-080: Stage 1 전체 모듈 트리 및 재귀 의존성 최종 호스트 검증 (2026-11-29 KST)

- 사용자 Stage0 UART snapshot `boot-stage0-success-20261129-000034.log` 67K 생성, SHA256 `2913c46e46aeefc56a9b4aa4ac781414b2fad877a932ff1e9e43dd73f186b6a7`. 이전 사용자 보고 보드 PC 연결 해제, 현재 호스트 작업만 진행. 실제 전원/온도 상태는 별도 확인하지 않음.
- `stage1-initramfs/root/lib/modules/5.10.157-g3b6b9ca51034-dirty`: 144개 .ko, du -sh 265M, modules.dep/dep.bin/alias/alias.bin/builtin/builtin.modinfo/order/softdep/symbols 등 생성 확인. modules.devname 0 bytes 자체는 오류 근거 아님. 144개 모두 동일 vermagic `5.10.157-g3b6b9ca51034-dirty SMP preempt mod_unload modversions aarch64`. **모듈 복사/지정 메타데이터 확인 PASS**.
- 사용자 `modprobe -C /dev/null -d ROOT -S KVER --show-depends` 18/18 PASS. insmod 계획 내 고유 모듈 수(대상 자체 포함): exynos-chipid_v2 1, exynos-reboot 14, clk_exynos 8, pinctrl-samsung-core 1, i2c-exynos5 1, i2c-s3c2410 1, exynos-pd 26, exynos_acpm 3, acpm-mfd-bus 1, s2mpu12_mfd 10, s2mpu12-regulator 12, dw_mmc-exynos 14, phy-exynos-usbdrd-super 23, usb_notify_layer 1, usb_notifier 26, s2m_pdic_module 20, dwc3-exynos-usb 24, e850-vbus 25. 전체 closure union의 개수/크기는 아직 미산출. 이 결과는 호스트 적재 계획이며 실제 삽입/심볼 CRC/서명/driver probe 성공은 미검증.
- 다음: dependency-check 18개 로그에서 insmod 경로 union 추출, 대상 경로 및 파일 존재 검증, signed/unsigned 메타데이터와 실제 module signature trailer 점검, 원본 전체 tree를 보존하면서 별도 compact-root에 closure 복사. 서명된 모듈은 원본 바이트 유지, 서명 없는 모듈만 동일 LLVM 도구의 --strip-debug를 적용하는 후보로 검토. modules.order 필터 및 builtin metadata 복사, depmod 재생성, 각 후보 재귀 의존성 원본과 비교하고 크기/서명/vermagic 확인. 자동 적재는 별도 단계에서 결정하며 MMC/CPUHP/카메라/HDMI 등을 무분별하게 자동 적재하지 않음. Stage1 이미지/USB 셸 및 실제 재부팅은 아직 미구성/미검증. 보드 연결 또는 저장장치 쓰기 불필요.

## EXP-081: Stage 1 의존성 closure 선별 및 모듈 디버그 정보 제거 (2026-11-29 KST)

- 사용자 실제 compact-root 생성 출력: 18개 의존성 로그의 고유 insmod 대상 42개 선정(전체 144개 중 102개 제외). 서명 검사에서 보존 대상 0개, llvm-strip --strip-debug 적용 42개. 동일 42개 파일 크기 합 47,827,424 B -> 5,970,952 B (45.6118 MiB -> 5.6943 MiB, 87.5156% 감소). 전체 원본 staging tree 265M, compact module directory 6.3M(메타데이터/파일시스템 점유량 포함, du 표시). 원본 root 및 빌드 산출물 보존. 이전 스크립트의 set -euo pipefail와 최종 출력 근거로 각 모듈 name/vermagic/depends/softdep/firmware 비교 및 depmod 수행 성공.
- 사용자 최적화 이후 modprobe --show-depends 18개 조회 완료(명령 자체 실패 없음). 정확한 순서까지 diff 비교한 결과 9 PASS, 9 DIFFERENCE. 차이 대상 clk_exynos, dw_mmc-exynos, dwc3-exynos-usb, e850-vbus, exynos-pd, exynos-reboot, phy-exynos-usbdrd-super, s2m_pdic_module, usb_notifier. 업로드한 전체 diff의 +/- insmod 행을 대상별 multiset 비교한 결과 9개 모두 추가/삭제 행 내용 및 중복 횟수가 일치하여 적재 계획 내 모듈 순서만 변경됨. 주로 exynos-pmu/ect_parser 교환, exynos-pd의 pinctrl-samsung-core/exynos-cpupm 위치 변경, exynos-reboot의 exynos-chipid_v2 위치 변경. 명령 출력 차이는 실제 모듈 누락 또는 하드웨어 오류로 판단하지 않음. 순서 변경 원인은 확정하지 않으며 모듈 적재/런타임 probe는 아직 미검증.
- 다음: 기존/최적화 modprobe 로그의 경로 정규화 후 Counter 비교(중복 횟수 포함) 및 compact 모듈의 modinfo 직접 depends 기준 첫 등장 순서, builtin 예외를 원본/최적화 각각 검증. 결과가 동일 집합이며 직접 의존 순서 위반 없을 때 정적 확인 PASS; softdep/하드웨어 초기화와 실제 USB 사용은 추후 별도 검증. 자동 적재 목록/Stage1 PID1 및 USB ACM 구성은 이후 단계. 보드 미연결, RAM/저장장치/기존 Stage0 변경 없음.

## EXP-082: 최적화 모듈의 정적 의존성 최종 검증 (2026-11-29 KST)

- 사용자 실제 화면: Final Dependency Verification, 18/18 PASS. 9개 UNCHANGED(acpm-mfd-bus, exynos-chipid_v2, exynos_acpm, i2c-exynos5, i2c-s3c2410, pinctrl-samsung-core, s2mpu12-regulator, s2mpu12_mfd, usb_notify_layer), 9개 REORDERED(clk_exynos, dw_mmc-exynos, dwc3-exynos-usb, e850-vbus, exynos-pd, exynos-reboot, phy-exynos-usbdrd-super, s2m_pdic_module, usb_notifier). 이전 Python 검사 기준 원본/compact의 정규화된 전체 적재 계획 Counter 동일 및 양쪽 계획에서 modinfo 직접 depends가 최초 대상 등장 이전에 등장(내장 모듈 제외). **정적 의존성 검증 PASS**, softdep의 런타임 의미, 심볼 CRC/적재 성공, driver probe/hardware 동작은 미검증.
- 참고 저장소 tools/linux510/init, modules.stage1, vendor_boot_module_order_s5e3830.cfg, modules/e850-vbus/e850-vbus.c 원문 재조회. 참고 init은 modprobe 순서, configfs ACM/ECM 구성 후 e850-vbus 적재, UDC configured 이전 ttyGS0 접근 금지. e850-vbus는 DWC3 glue의 gadget 준비를 최대 5초 대기 후 VBUS event를 호출하는 코드이며, 실제 현재 보드의 USB 연결/driver 호환성이 선행 조건. LK 전용 recovery, watchdog, rootfs RW 및 CPUHP 자동 적재는 그대로 적용하지 않음.
- 다음: 별도 boot-root에 compact-root 복사, 원본 dependency-check의 검증된 적재 순서를 보존하여 base/usb/vbus/mmc 계획을 생성. BusyBox ARM64 applet 지원 확인, 명시적 insmod 계획 기반 loader 및 PID1 mount/로그/heartbeat 구현. MMC/e850-vbus는 각각 별도 단계, VBUS는 USB gadget 구성 후에만 시행; 참고 순서상 exynos-reboot/exynos-pd 등이 간접 USB/오디오/CP 관련 모듈을 포함할 수 있으므로 단계명만으로 기능 분리 보장하지 않음. 자동 부팅 모듈 적재는 보드 실험 전 검토. 실제 Stage1 USB 스크립트/이미지/부팅은 미수행, 보드 미연결. 보고서 6.2 최적화 및 정적 검증 결과 작성 가능, 그림17은 검증 출력 및 최적화 결과.

## EXP-083: Stage 1 단계별 모듈 적재 계획 및 BusyBox applet 확인 (2026-11-29 KST)

- 사용자 실제 boot-root 복사 및 plan 생성 결과 base=34, usb=26, vbus=25, mmc=14 modules, Load Plan Generation PASS. 파일 base.plan 3.4K, usb.plan 2.7K, vbus.plan 2.5K, mmc.plan 1.4K. 42개 compact 모듈의 공통 의존성 중복 포함이므로 합산 99개는 실제 고유 모듈 개수가 아님. 이전 생성 스크립트는 원본 show-depends 순서를 각 group에서 첫 등장 기준 유지하고 base/usb에 e850_vbus/e850_cpuhp/s3c2410_wdt/dw_mmc_exynos가 없는지 검사. base에 간접 USB/오디오/CP 관련 모듈이 포함되는 점을 유지. 병합된 계획의 직접 depends 순서 검증 및 runtime 적재는 별도.
- 사용자 ARM64 qemu-aarch64-static BusyBox --list 조회 결과 15/15 PASS: sh, mount, insmod, modprobe, lsmod, grep, cat, sleep, mkdir, ln, setsid, reboot, ifconfig, ip, dmesg. applet 존재 확인이며 실제 보드 동작이나 세부 옵션 지원 보장은 아님. **호스트 load plan/BusyBox 확인 PASS**.
- 다음: boot-root에 최소 PID1 및 /bin/stage1-load 구현. 계획별 명시적 insmod 경로, /proc/modules로 중복 적재 방지, 각 module start/success/error 로그 및 실패 시 후속 단계 정지/heartbeat 유지. 초기 mount 성공/실패 확인. bootargs e850.stage1=none/base/usb에 따라 단계 선택(미지정 기본 none), usb 모드에서 base 및 usb 계획 후 gadget script를 호출하도록 설계. 별도 USB ACM 우선, ECM은 선택 구성, UDC configured 상태 확인 후에만 ttyGS0 셸 열기; e850-vbus는 gadget bind 이후 별도 명시적 사용 조건 검토. 자동 MMC/Watchdog/CPUHP/카메라/HDMI 및 eMMC 쓰기 제외. 먼저 PID1/loader 작성 및 QEMU BusyBox sh -n 구문 검증, 이후 USB helper 구현 및 실제 initramfs 생성. 현재 보드 미연결, runtime 검증 없음.

## EXP-084: Stage 1 PID1 및 명시적 모듈 적재 스크립트 작성 (2026-11-29 KST)

- 사용자 실제 출력: boot-root/bin/stage1-load 829 bytes, boot-root/init 약 1.4K, 두 파일 실행 권한 확인. qemu-aarch64-static ARM64 BusyBox `sh -n`의 Stage 1 Module Loader Syntax PASS 및 Stage 1 Init Syntax PASS 확인. **호스트 스크립트 작성/구문 검사 PASS**, 실제 PID1/mount/insmod/driver probe 미검증.
- 이전 안내 코드 기준 /init은 proc/sys/devtmpfs 마운트 실패를 검사, BusyBox applet 링크 구성, cmdline e850.stage1=none(기본)/base/usb 선택, 그룹 적재 실패 시 이후 단계 중지 및 10초 heartbeat 유지. stage1-load는 /proc/modules 중복 확인 후 명시적 insmod 계획 사용. base/usb 간접 의존성 포함, MMC/WD/CPUHP 자동 적재 제외. 사용자 출력은 구문 검사이며 원본 코드의 전체 바이트 비교나 실행 검증은 하지 않음.
- 다음: /bin/stage1-usb 작성. Linux configfs USB gadget 구성 후 UDC bind, 명시적 e850.vbus=1에서만 e850-vbus plan 호출, UDC configured 및 ttyGS0 character device 확인 뒤 BusyBox setsid -c sh -i 실행. 최초 ACM 단독 구성, ECM은 이후 추가. 참고 저장소 init의 VBUS 및 ttyGS0 대기 순서 활용, Windows CDC ACM class/subclass 02/02 선택(호스트 실제 인식 미검증), 테스트 식별자는 참고 저장소 1d6b:0104 재사용(실험실 전용, 배포용 VID/PID 아님). 로컬 신뢰 USB 연결의 무인증 root shell이므로 별도 명시적 usb 모드에서만 실행. UDC 미발견/구성 실패 로그와 후속 단계 중지, 실제 연결 전 tty 접근 금지. ARM64 BusyBox setsid -c 옵션 및 helper 구문 확인 예정. custom PID1의 일반 reboot 처리 미검증(추후 실제 재부팅 검증 필요). 보드 미연결, 저장장치 변경 없음.
- 참고 https://docs.kernel.org/usb/gadget_configfs.html ; https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-driver-installation-based-on-compatible-ids

## EXP-085: Stage 1 USB ACM 접속 helper 및 ConfigFS 지원 확인 (2026-11-29 KST)

- 사용자 실제 출력: `boot-root/bin/stage1-usb` 약 2.2K, 실행권한, QEMU ARM64 BusyBox sh -n Stage 1 USB Helper Syntax PASS. /init 약 1.4K 및 stage1-load 829 B 기존 유지. BusyBox 1.30.1 setsid --help에서 `-c Set controlling terminal to stdin` 확인. CONFIG_USB_LIBCOMPOSITE=y, CONFIG_USB_CONFIGFS=y, CONFIG_USB_CONFIGFS_ACM=y, CONFIG_CONFIGFS_FS=y. **호스트 USB helper 작성/구문/지정 설정 확인 PASS**, 실제 ConfigFS/UDC/USB/셸 실행 미검증.
- 앞서 작성한 helper는 ACM 단독 구성, UDC 검색 및 gadget bind, e850.vbus=1인 경우만 vbus plan, UDC configured 및 ttyGS character node 확인 후 setsid -c busybox sh -i. 무인증 root 셸은 신뢰 실험실 호스트 전용. ECM/일반 reboot 처리 및 실제 케이블/USB 호스트 인식은 별도 검증. base/usb 간접 의존성으로 인해 하드웨어 초기화의 완전 분리는 보장하지 않음.
- 다음: 기존 boot-root를 그대로 보존하면서 Stage1 gen_init_cpio manifest 작성, root:root 권한 및 static /dev/console,/dev/null,/dev/kmsg 추가, 42개 .ko와 4개 plan 경로 및 필수 파일 검증, stage0의 호스트 gen_init_cpio 도구 재사용하여 initramfs-stage1.cpio.gz 생성 및 gzip/cpio 목록/CRC32/SHA256 검증. 실제 생성 크기/해시는 사용자 결과 이후 기록. boot-stage0.dtb 및 Image 보존, 실제 stage1 boot mode/DT 후보 및 재전송/반복 부팅 정책 별도 결정. 현재 보드 미연결, eMMC 변경 및 실제 모듈 적재 없음.

## EXP-086: Stage 1 initramfs 패키징 및 호스트 무결성 검증 (2026-11-29 KST)

- 사용자 실제 WSL 출력: Modules 42, Manifest entries 115, Load plan paths PASS, Archive modules 42, Required files PASS, GZIP Integrity PASS, Stage 1 Image Generation PASS. `linux510-out-base/stage1-initramfs/initramfs-stage1.cpio.gz` 생성(01:10 KST, ls -lh 2.3M). SHA256 `be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94`.
- 별도 Python zlib.crc32 실측: Stage0 965366 B (0x000ebaf6, 0.921 MiB), CRC32 36378745로 EXP-070과 일치. Stage1 2327395 B (0x00238363, 2.220 MiB), CRC32 d50ea3ad. Stage1은 Stage0 대비 약 2.411배(+1362029 B). CRC 일치는 전송 오류 확인용이며 암호학적 인증 아님. SHA256은 사용자 출력 기록.
- **호스트 Stage1 패키징/제공된 무결성 검사 PASS**. 명령 입력 부분이 일부 섞여 있어 실제 전체 manifest 및 cpio 개별 파일 권한, root:root, 정적 /dev/console,/dev/null,/dev/kmsg의 major/minor와 archive 내부 스크립트의 정확한 바이트는 제공 출력만으로 확정하지 않음. 실제 보드에서 PID1/모듈/USB/셸은 아직 미검증. 사용자 이전 보드 연결 해제 상태에서 호스트 작업 수행.
- 다음: 기존 Stage0 DTB/커널/Stage0 및 Stage1 initramfs의 해시 재확인, Stage1 newc 내부 경로/권한/정적 device node 및 필수 파일 검증. 검증된 Stage0 DTB 복사본에서 /chosen/bootargs만 변경해 e850.stage1=none/base/usb 후보 생성, maxcpus=1/cpuidle.off=1/earlycon 및 기타 기존 안전 인자 유지. 처음 none, 이후 base, 이후 usb(VBUS 기본 비활성, 필요 시 별도 명시적 e850.vbus=1 검토). 새로운 DTB 크기/CRC32와 U-Boot RAM 후보 범위 및 relocation 재검토 후 실제 전송 계획 작성. eMMC/영구 환경 저장/보드 재부팅 미수행. 보고서 Stage1 패키징 결과는 호스트 검증 범위로 작성.

## EXP-087: Stage 1 부팅 전 검증 및 전용 Device Tree 준비 (2026-11-29 KST)

### STEP 1: 기존 부팅 산출물 및 아카이브 상세 점검

- 사용자 실제 WSL 출력: `linux510-out-base/dt-verify/boot-stage0.dtb` SHA256 `ec2403e42b20ae80449eb8224f3f0d9509dfefb9c2a2367b4920fd3e2fab557a`, `arch/arm64/boot/Image` SHA256 `19ffd7489581c242ddecb06257600ec36ef0d8e80a139e7cc9dbf153efe59fc2`, 두 값 모두 EXP-067과 일치. Stage1 initramfs SHA256 `be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94` EXP-086과 일치. Stage0 initramfs는 EXP-086에서 크기/CRC 일치 확인했으며 이번 출력에서 SHA 재검사는 하지 않음.
- 실제 cpio -itv 출력: bin/busybox 1794520 B, bin/stage1-load 829 B, bin/stage1-usb 2230 B, init 1410 B 모두 일반 파일 0755 root:root. dev/console c 5:1 0600, dev/null c 1:3 0666, dev/kmsg c 1:11 0600 모두 root:root. **지정 실행 파일/정적 character device node 검증 PASS**. 실제 mount/PID1/console 접근 및 module load 미검증.
- /usr/bin/dtc, /usr/bin/fdtget, /usr/bin/fdtput 확인. boot-root/init 42행 `e850.stage1=*) MODE=${arg#e850.stage1=} ;;`, bin/stage1-usb 97행 `*" e850.vbus=1 "*)` 확인. 지정 제어 인자 처리 코드 존재 PASS; 실행 분기/전체 스크립트 및 하드웨어 동작은 별도 검증. 사용자 최종 Stage 1 Pre-Boot Check Complete 출력 확인. **EXP-087 STEP 1 호스트 사전 검증 PASS**.
- 다음 STEP 2: 검증된 boot-stage0.dtb 복사본에 /chosen/bootargs의 기존 CPU0/earlycon/cpuidle.off 등 인자를 유지한 채 e850.stage1=none/base/usb만 추가한 독립 DTB 3개 생성. e850.vbus=1은 아직 추가하지 않음. 각 fdtget readback, dtc 정렬 역변환 비교에서 bootargs 외 논리적 DT 변경 없음 확인, 정확한 크기/CRC32/SHA256 출력 및 원본 SHA 재확인. 생성 전후 실제 파일 확인 필요. 이후 압축 kernel/모든 이미지 RAM 범위와 전송 계획 검증. 보드 미연결 호스트 작업, eMMC 쓰기 및 saveenv 없음. 실제 Stage1 부팅은 아직 미수행.

### STEP 2: Stage 1 전용 DTB 생성 및 검증

- 사용자 실제 WSL 출력: 원본 boot-stage0.dtb SHA256 및 기존 /chosen/bootargs 확인 PASS. 기존 maxcpus=1, console=ram, keep_bootcon, earlycon=exynos4210,mmio32,0x13820000, cpuidle.off=1, panic=0, clocksource=arch_sys_counter, clk_ignore_unused, printk.devkmsg=on, loglevel=8, firmware_class.path=/lib/firmware, rdinit=/init 모두 유지하고 e850.stage1=none/base/usb만 각각 추가. e850.vbus=1 미추가.
- 실제 생성된 dt-verify/boot-stage1-none.dtb: 161376 B (0x27660), CRC32 3a23b812, SHA256 5c7e95173510e11ead2b54b1ef271dc43eb57c026b55b48aefb6b3e844db41d9. boot-stage1-base.dtb: 161376 B, CRC32 1cf9420c, SHA256 92c419386cfe5559b2fda21fc388389ba346e52680728c381a921e6a24d2e8ec. boot-stage1-usb.dtb: 161376 B, CRC32 0fa1b219, SHA256 9fc27716af924c0cd10ba4da8ffd5f3ca18963d72273a91e0b55de4d9c72c964. 세 파일 모두 Stage0(161360 B) 대비 16 B 증가.
- 사용자 출력에서 각 fdtget readback 및 정렬 DTS 비교의 Boot Arguments PASS, Bootargs-only Modification PASS, Original Stage 0 Preservation PASS, Stage 1 DTB Generation PASS 확인. **EXP-087 호스트 사전 점검 및 Stage1 DTB 후보 생성 PASS**. 논리적 Device Tree 비교이며 물리적 하드웨어/런타임 초기화 검증이 아님. 실제 U-Boot/커널 수신 bootargs와 boot mode 전환은 미검증.
- 다음 EXP-088: 검증된 원본 Image 및 Image-stage0.gz의 크기/CRC 및 gzip 해제 후 바이트 비교, Stage0/Stage1 initramfs와 3 DTB의 기존 해시 재확인, ARM64 Image header 및 초기 RAM 후보 범위/48 MiB unzip 상한 검증. 이전 적재 후보 raw [0x80000000,0x82cc0944), bounded unzip [0x80000000,0x83000000), compressed [0x88000000,0x892443fb), DTB [0x8c000000,0x8c027660), Stage1 initramfs [0x8c300000,0x8c538363), relocation 상한 0x90000000. 상호 중첩 및 이전 확인된 DT/LMB 예약과의 관계를 호스트 기준 검토하되 실제 LMB/relocation은 보드에서 재확인. 아카이브 스크립트와 로컬 파일의 바이트 비교 및 코드 점검 후 실제 none 모드부터 진행. 보드 미연결 호스트 단계, 실제 RAM 전송/부팅/eMMC 쓰기/saveenv 없음.

## EXP-088: 전체 부팅 산출물 및 RAM 메모리 배치 최종 호스트 검증 (2026-11-29 KST)

### STEP 1: Kernel Image 및 압축 파일 검증

- 긴 터미널 붙여넣기 문제 가능성으로 기존 통합 검증을 짧은 단계별 명령으로 분리. 사용자 실제 WSL 출력: arch/arm64/boot/Image 46926148 B, stage0-initramfs/Image-stage0.gz 19153915 B로 기존 EXP-070/074와 일치. 원본 Image SHA256 19ffd7489581c242ddecb06257600ec36ef0d8e80a139e7cc9dbf153efe59fc2로 EXP-067과 일치. 압축 파일 SHA256 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc 확보.
- gzip -t 성공, gzip -dc | cmp 원본 Image 성공. 사용자 GZIP Integrity PASS, Kernel Byte Comparison PASS 확인. **STEP 1 호스트 검증 PASS**. 압축 해제 데이터와 검증된 원본 동일. 재빌드/재압축 불필요. 이번 명령에서 CRC32 및 ARM64 Image header는 재조회하지 않음.
- 다음 STEP 2: 짧은 Python 명령으로 ARM64 header magic/text_offset/image_size/flags, 원본/압축 CRC32(기존 ffaf7bbe/53753da7) 재검증. 이후 DTB, initramfs, RAM 범위, 스크립트 검증 순차 진행. 전체 EXP-088 및 실제 보드 부팅 미완료. 보드 미연결 호스트 읽기 전용 작업. 보고서 EXP-088 완료 시 6-6절, 그림 19, 표 20부터 작성(제목 한글).

### STEP 2: ARM64 Image Header 및 CRC32 검증

- 사용자 실제 WSL 출력: ARM64 Image magic 41 52 4d 64, text_offset 0x0, image_size 0x2cc0000, flags 0xa. EXP-070 헤더 값과 모두 일치. flags 기준 little-endian, 4 KiB page size 및 physical placement flag 설정. Header image_size와 실제 파일 크기는 구분하며 전송/CRC32에는 실제 파일 크기 46926148 B(0x2cc0944)를 사용.
- Raw Image CRC32 ffaf7bbe, GZIP Image CRC32 53753da7로 EXP-070/074/075와 일치. **STEP 2 호스트 검증 PASS**. STEP 1의 SHA256 및 압축 해제 후 바이트 비교 결과와 함께 기존 커널 및 압축 산출물 재사용 근거 확보. 실제 Stage1 보드 부팅은 아직 미검증.
- 다음 STEP 3: Stage0 DTB와 Stage1 none/base/usb DTB 총 4개의 크기/CRC32/SHA256 및 bootargs를 기존 기록과 비교. 이후 STEP 4 initramfs, STEP 5 RAM 후보 배치, STEP 6 초기화 스크립트 검토 순차 수행. 호스트 읽기 전용 작업, eMMC 쓰기/보드 부팅 없음.

### STEP 3: Device Tree 무결성 검증

- 사용자 실제 WSL 출력: boot-stage0.dtb 161360 B(0x27650), CRC32 6fd1c9db, SHA256 ec2403e42b20ae80449eb8224f3f0d9509dfefb9c2a2367b4920fd3e2fab557a. EXP-067/070/087의 기존 값과 일치.
- boot-stage1-none.dtb 161376 B(0x27660), CRC32 3a23b812, SHA256 5c7e95173510e11ead2b54b1ef271dc43eb57c026b55b48aefb6b3e844db41d9. boot-stage1-base.dtb 161376 B, CRC32 1cf9420c, SHA256 92c419386cfe5559b2fda21fc388389ba346e52680728c381a921e6a24d2e8ec. boot-stage1-usb.dtb 161376 B, CRC32 0fa1b219, SHA256 9fc27716af924c0cd10ba4da8ffd5f3ca18963d72273a91e0b55de4d9c72c964. 세 파일 모두 EXP-087 STEP 2 생성 결과와 일치.
- **STEP 3 PASS**: DTB 4개 크기/CRC32/SHA256 기존 기록 일치. 이전 부팅 인자 및 논리적 DT 비교 결과는 EXP-087에서 확인했으며 이번에는 별도로 fdtget/dtc를 재실행하지 않음. 실제 Stage1 RAM 적재 및 부팅은 미검증.
- 다음 STEP 4: Stage0/Stage1 initramfs의 크기/CRC32/SHA256 및 GZIP 무결성 재확인. 이후 STEP 5 RAM 후보 주소 배치, STEP 6 archive script 바이트 비교/초기화 코드 점검 순차 진행. 기존 산출물 수정 없이 호스트 작업. 보고서는 EXP-088 전체 완료 후 6-6절, 그림 19, 표 20부터 작성(제목 한글).

### STEP 4: Initramfs 무결성 검증

- 사용자 실제 WSL 출력: Stage0 initramfs.cpio.gz 965366 B (0x000ebaf6), CRC32 36378745, SHA256 203d60de8524eb89c6ab0deb55e4f219c52e1d889673b9ec997c0783dd4ade8d. GZIP 해제 성공, CPIO 1796608 B. 압축 파일 크기/CRC32/SHA256 EXP-066/067/070/086과 일치.
- Stage1 initramfs-stage1.cpio.gz 2327395 B (0x00238363), CRC32 d50ea3ad, SHA256 be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94. GZIP 해제 성공, CPIO 8103424 B. 압축 파일 크기/CRC32/SHA256 EXP-086과 일치.
- **STEP 4 PASS**: 두 initramfs 압축 산출물의 기존 값 일치 및 GZIP 무결성 확인. 압축 해제 후 CPIO 크기는 별도 기록하며, U-Boot에서 loady/booti 및 CRC32에 사용할 길이는 압축 파일의 실제 크기임. CPIO 해제 성공 자체는 아카이브 내부 스크립트 실행 또는 실제 Linux 초기화 성공을 의미하지 않음. 아카이브 스크립트 바이트 비교는 STEP 6에서 수행 예정.
- 다음 STEP 5: 호스트 실제 파일 길이를 기준으로 raw Image 및 bounded unzip buffer [0x80000000,0x83000000), compressed kernel [0x88000000,0x892443fb), DTB [0x8c000000,0x8c027660), Stage1 initramfs [0x8c300000,0x8c538363) 배치/중첩 여부 및 0x90000000 상한 확인. 이전 LMB/정적 DT 예약 정보는 참고하며 실제 부팅 시 재확인 필요. STEP 6 초기화 스크립트 최종 검토 이후 전체 EXP-088 판정. 보드 미연결 호스트 읽기 전용 작업, 실제 부팅 및 eMMC 쓰기 없음. 보고서 6-6절, 그림 19, 표 20부터 작성(제목 한글).

### STEP 5: RAM Memory Map 검증

- 사용자 실제 WSL 출력: Kernel unzip buffer [0x80000000,0x83000000), compressed kernel [0x88000000,0x892443fb), Stage1 NONE DTB [0x8c000000,0x8c027660), Stage1 initramfs [0x8c300000,0x8c538363). 각 종료 주소는 미포함(exclusive). 실제 파일 크기 기준 계산 결과가 기존 계획과 일치함. Raw Image 실제 46926148 B(0x02cc0944), 출력 영역 [0x80000000,0x82cc0944), 48 MiB unzip 상한 이내.
- 사용자 출력 Kernel Unzip Buffer PASS, RAM Address Range PASS, RAM Region Overlap NONE 확인. 명령 입력 텍스트 일부 혼재에도 최종 검증 출력이 정상적으로 제공됨. **STEP 5 호스트 초기 적재 후보 범위 검증 PASS**: 지정 4개 영역 간 중첩 없음, 모든 범위 [0x80000000,0x90000000) 이내. 이전 EXP-069/070 LMB/DT 예약 정보와 정적으로 비교 가능한 후보이며 이번 명령이 실제 U-Boot LMB 또는 전체 reserved-memory를 재검사한 것은 아님. 실제 보드의 DRAM/LMB 및 U-Boot FDT/initrd 재배치 결과는 후속 보드 실험에서 확인.
- 다음 STEP 6: Stage1 압축 아카이브에서 init/bin/stage1-load/bin/stage1-usb를 stdout으로 추출하여 로컬 boot-root 원본과 바이트 비교하고, ARM64 BusyBox sh -n 재검증 및 소스 출력으로 PID1 mount/부팅 모드 분기/실패 처리/모듈 로더/USB gadget 및 VBUS 조건/셸 실행 흐름 검토. 호스트 읽기 전용, 실제 스크립트 실행·insmod·보드 부팅·eMMC 쓰기 없음. 전체 EXP-088은 STEP 6까지 검토 후 판정. 보고서 6-6절, 그림 19, 표 20부터 작성(한글 제목).

### STEP 6-1: 초기화 스크립트 바이트 비교 및 구문 검증

- 사용자 실제 WSL 출력: /init, /bin/stage1-load, /bin/stage1-usb 각각 Byte Comparison PASS 및 Syntax Check PASS, 최종 Stage 1 Script Verification PASS. gzip -dc | cpio -i --to-stdout --quiet | cmp로 아카이브 내부 파일과 boot-root 원본의 바이트 일치 확인. qemu-aarch64-static boot-root/bin/busybox sh -n으로 ARM64 BusyBox 기반 구문 검사 성공.
- **STEP 6-1 PASS**: 지정된 스크립트 3개 모두 아카이브-원본 바이트 일치 및 구문 검사 통과. 실제 PID1 실행, 마운트, insmod, USB gadget/ACM 동작 및 오류 처리 로직의 런타임 검증은 아님. 기존 파일 수정 및 실제 스크립트 실행 없음.
- 다음 STEP 6-2: nl -ba로 boot-root/init, bin/stage1-load, bin/stage1-usb 전체 원문 조회 및 부팅 모드 분기, 실패 처리, 모듈 이름/경로, 중복 적재 방지, configfs/UDC/VBUS/셸 실행 조건 검토. 필요 시 수정 및 재패키징 후 재검증. 전체 EXP-088 최종 판정은 코드 검토 이후. 보고서 6-6절, 그림 19, 표 20부터 작성(한글 제목). 보드 미연결 호스트 단계, eMMC 쓰기 및 saveenv 없음.

### STEP 6-2: 초기화 스크립트 원문 및 정적 논리 검토

- 사용자 실제 WSL nl -ba 전체 출력: /init 77행, /bin/stage1-load 51행, /bin/stage1-usb 124행. EXP-088 STEP 6-1에서 archive 원본 바이트 일치 및 ARM64 BusyBox sh -n PASS 확인한 파일의 원문.
- /init: PATH=/bin, 표준 입출력 /dev/null, /dev/kmsg 로그, hold 10초 heartbeat, proc/sys/devtmpfs mount 및 BusyBox --install -s 실패 시 hold, kernel/arch/cmdline/CPU online 출력, e850.stage1=none 기본 및 none/base/usb 분기. none에서는 모듈 적재 없이 Diagnostic mode hold. base/usb에서 base plan, usb에서 usb plan 및 helper 실행. PID1 정상 reboot/signal 처리 및 실제 /dev/kmsg/마운트 동작 미검증.
- stage1-load: base/usb/vbus/mmc 그룹 제한, /etc/stage1/$GROUP.plan 존재 확인, /proc/modules 기반 중복 방지, 계획 경로 insmod, /tmp/module-error.log 캡처, 실패 시 exit 1, loaded/skipped 집계. 주의: -f만 검사하고 plan redirection/read 자체의 실패 및 마지막 행 개행 누락을 별도 검출하지 않는 구조. 실제 archive /tmp 디렉터리/plan 경로/개행 및 모듈 참조를 BASE 전 별도 확인. insmod 성공과 driver probe/hardware 기능 성공은 구분.
- stage1-usb: set -eu, ConfigFS 마운트, 단일 UDC 탐색 약 60초 제한, ACM descriptor 및 function/symlink 구성, port_num에서 ttyGS 번호 산출, UDC bind, e850.vbus=1 명시 시에만 vbus plan, configured 및 ttyGS character device 확인 후 BusyBox setsid -c sh -i. USB 대기는 무제한이며 10초 상태 로그. 로컬 신뢰 PC 전용 무인증 root shell. VID/PID는 실험용 참고 식별자이며 제품 배포용 아님. 실제 UDC/USB/host enumeration/controlling tty/reconnect 및 정상 reboot 미검증. 참고 Linux 5.10 ACM: https://www.kernel.org/doc/html/v5.10/usb/gadget-testing.html , ConfigFS: https://www.kernel.org/doc/html/latest/usb/gadget_configfs.html .
- **EXP-088 호스트 산출물/초기 RAM 후보 배치/스크립트 바이트·구문 검증 및 정적 소스 검토 완료**. 현재 NONE 최초 부팅을 차단할 명백한 코드 오류는 발견하지 못했으나 런타임 전체 PASS 아님. 원본 Initramfs 수정/재생성 없이 NONE부터 단계적으로 시험하는 방침 유지. BASE 전 /tmp 및 4개 archive plan의 실제 포함/경로/마지막 개행 확인, USB 전 VBUS 및 host 접근 조건 확인. 실제 보드 재연결 시 EXP-089에서 UART/원래 U-Boot/DRAM/LMB/env 및 전송 지원을 읽기 전용 확인 후 기존 YMODEM RAM 전송/CRC32/압축 해제 및 booti 진행 여부 결정. 보드 미연결 상태의 호스트 작업, 실제 RAM 적재/Stage1 부팅/저장장치 쓰기 없음. 보고서 6-6절, 그림 19, 표 20부터 한글 제목으로 작성.

## EXP-089: Stage 1 실제 RAM 부팅 준비 (2026-11-29 KST)

### STEP 1: Initramfs 보조 검사 — Load Plan 및 /tmp

- 사용자 실제 WSL cpio -itv 출력: etc/stage1/base.plan(3452 B), mmc.plan(1371 B), usb.plan(2683 B), vbus.plan(2544 B) 모두 root:root 0644 일반 파일. tmp는 root:root 1777 디렉터리(drwxrwxrwt). Stage1 loader/USB helper의 오류 로그 경로 및 4개 plan의 아카이브 포함 확인.
- boot-root/etc/stage1의 실제 wc -l: base 34, mmc 14, usb 26, vbus 25, 네 파일 모두 마지막 바이트 0a(LF). 기존 EXP-083 계획 행 수와 일치. **STEP 1 호스트 보조 검사 PASS**: archive 내 plan 존재/권한, /tmp 권한, 로컬 원본 행 수/마지막 개행 확인. 이번 명령은 archive plan 자체와 원본의 바이트 비교나 각 경로/의존 순서 재검사를 수행하지 않았으므로 그 검증과 실제 module load 성공은 별도. 필요 시 BASE 전 확인.
- 다음 STEP 2: 보드에 물리적으로 접근 가능한 시점에 기존 1.8 V UART/Windows 관리자 PowerShell e850/Minicom 115200 8N1 연결, 실제 U-Boot 프롬프트 확보, version/bdinfo/printenv로 DRAM/LMB/적재 주소/환경 재확인. 실제 보드 현재 전원 상태와 연결은 사용자 출력 없으므로 미확인. 이후 지원 명령 및 UART 전송 설정 확인 후 DTB/Stage1 initramfs/GZIP kernel을 기존 YMODEM 경로로 순차 RAM 적재, CRC32 및 압축 해제 검증 후 NONE 모드 booti를 별도 판단. 보드 미접근 시 여기서 대기 상태로 종료하며 파일 재빌드/재패키징/eMMC 쓰기/saveenv 없음. 보고서는 EXP-089 실제 결과에 따라 6-7절, 그림 20, 표 22부터 작성(그림/표 제목 한글).

### STEP 2: 실제 보드 재연결 및 U-Boot 상태 재검증 (2026-11-30 KST)

- 사용자 실제 Minicom 2.9 (/dev/ttyUSB0, 화면 14:40:36) 및 U-Boot 콘솔 재접속. version: U-Boot 2026.01-dirty (Oct 15 2026 18:19:33 +0900), aarch64-linux-gnu-gcc 13.3.0, GNU ld 2.42. WinLink E850-96, MMC 0, serial@13820000, 115200 bps. 기존 수정 U-Boot와 일치. 부팅 배너 일부 반복이 관찰되나 원인은 판정하지 않음. 자동 EFI 부팅 실패 후 => 프롬프트 확보. bad CRC/default environment, LDFW 파일 없음 -2, ESP/EFI image 실패 -14, TRNG SMC -1, Ethernet/USB controller 미검출 등 기존 증상 재현. Stage0 직접 RAM 부팅과 구분하며 해당 기능 정상으로 판단하지 않음.
- bdinfo: bank0 [0x80000000,0x100000000), bank1 [0x880000000,0x900000000), 각각 2 GiB, 총 4 GiB. relocaddr 0xfff06000, fdt_blob 0xfdeede10, irq_sp/sp 0xfdeede00, TLB 0xffff0000. LMB reserved 7개: [0xbab00000,0xc0000000), [0xf0000000,0xf0200000), [0xfcc00000,0xfcc01000), [0xfcea4000,0xfcea5000), [0xfcea6000,0xfceed000), [0xfceede00,0x100000000), bank1 전체 [0x880000000,0x900000000). EXP-069 기존 출력과 동일. EXP-088 STEP 5 초기 적재 후보 및 48 MiB unzip buffer 모두 bank0 내이며 표시된 LMB 예약과 직접 중첩 없음. 실제 U-Boot 재배치 및 런타임 점유 검증은 별도.
- 실제 printenv: loadaddr/kernel_addr_r 0x80000000, fdt_addr_r 0x8c000000, ramdisk_addr_r 0x8c300000, kernel_comp_addr_r 0x88000000, kernel_comp_size 0x4000000. fdt_high/initrd_high/bootargs/loadxy_timeout 미정의. 기존 DRAM 및 적재 환경과 일치. 이전 RAM 변수/적재 데이터의 유지 가정 금지. **STEP 2 UART/U-Boot/DRAM/LMB/적재 환경 조회 PASS**. 실제 Stage1 전송/부팅 미수행.
- 다음 STEP 3: 기존 EXP-071/072 성공 절차에 따라 RAM 환경에만 setenv loadxy_timeout 0 및 printenv 확인. loady 0x8c000000에서 Minicom Ctrl+A S YMODEM으로 dt-verify/boot-stage1-none.dtb 한 파일 전송. 기대 수신 161376 B(0x27660), filesize=27660, crc32 0x8c000000 0x27660 기대 3a23b812. 일치 후 fdt addr 0x8c000000 (working FDT), fdt header, fdt print /chosen bootargs로 e850.stage1=none 및 기존 진단 인자 확인. 이번 기록 시점에서 전송/환경 변경 미실행. 보드 전원 유지, saveenv/flash/mmc write/booti 금지. 보고서 6-7절, 그림 20, 표 22부터 실제 전송/부팅 결과 확인 후 작성.

### STEP 3: Stage 1 NONE DTB YMODEM 전송 및 CRC32 검증 (2026-11-30 KST)

- 사용자 실제 U-Boot 출력: loadxy_timeout=0 확인, loady 0x8c000000 실행, 115200 bps YMODEM 수신 성공. Total Size=0x00027660=161376 Bytes, Start Addr=0x8C000000, printenv filesize=27660. crc32 0x8c000000 0x27660 결과 CRC32 for 8c000000 ... 8c02765f ==> 3a23b812. EXP-087/088 NONE DTB 호스트 크기 및 CRC32와 정확히 일치.
- **STEP 3 DTB RAM 적재 및 CRC32 검증 PASS**. CRC32는 전송 오류 검사용이며 암호학적 인증이 아님. 이번 출력에서 FDT header 및 실제 bootargs 조회는 아직 하지 않았고, 커널/Initramfs 적재 및 Stage1 실행도 미검증.
- 다음: fdt addr 0x8c000000 (working FDT, -c 금지), fdt header, fdt print /chosen bootargs로 NONE mode 및 기존 진단 인자 확인. 정상일 경우 STEP 4 loady 0x8c300000으로 stage1-initramfs/initramfs-stage1.cpio.gz 전송, 기대 2327395 B(0x238363), filesize=238363, crc32 0x8c300000 0x238363 기대 d50ea3ad. 결과 확인 전 압축 Kernel 전송/booti 보류. 보드 전원 유지, reset/saveenv/flash/mmc write 없음. 보고서 6-7절 그림 20(a) 후보: 실제 NONE DTB 수신 및 CRC 검증 화면, 후속 initramfs 수신 화면과 조합 가능.

### STEP 4: Stage 1 Initramfs YMODEM 전송 및 CRC32 검증 (2026-11-30 KST)

- 사용자 실제 U-Boot 출력: loady 0x8c300000, 115200 bps YMODEM 수신 성공. Total Size=0x00238363=2327395 Bytes, Start Addr=0x8C300000, printenv filesize=238363. crc32 0x8c300000 0x238363 결과 CRC32 for 8c300000 ... 8c538362 ==> d50ea3ad. EXP-086/088의 호스트 크기 및 CRC32와 일치. **STEP 4 Stage1 initramfs RAM 적재 및 CRC32 검증 PASS**. DTB RAM 적재/CRC도 STEP 3에서 PASS. 전송 오류 검사이며 암호학적 인증이나 실제 초기화 동작 검증은 아님.
- 이전 요청의 fdt addr/header/print /chosen bootargs 실제 출력은 이번 사용자 메시지에 포함되지 않아 완료로 기록하지 않음. 압축 커널 전송 전에 fdt addr 0x8c000000 (working FDT, -c 금지), fdt header, fdt print /chosen bootargs로 FDT magic 0xd00dfeed, totalsize 0x27660, e850.stage1=none 및 기존 maxcpus=1/cpuidle.off=1/earlycon 인자 확인. 예상과 다른 경우 전송 중단 및 원인 검토.
- 다음 STEP 5: 정상 FDT 확인 후 loady 0x88000000으로 stage0-initramfs/Image-stage0.gz 한 파일 YMODEM 전송. 기대 크기 19153915 B(0x012443fb), filesize=12443fb, crc32 0x88000000 0x12443fb 기대 53753da7. 결과 확인 후 별도 bounded unzip 및 raw Image CRC/magic 검증 계획. 실제 kernel 전송/압축 해제/booti 미수행. 보드 전원 유지, reset/saveenv/flash/mmc write 금지. 보고서 6-7절 그림 20(b) 후보: 실제 initramfs 수신 및 CRC32 검증 화면. 표 22 이후 실제 결과로 작성.

### STEP 5-1: 압축 Kernel YMODEM 첫 시도 실패 (2026-11-30 KST)

- 사용자 Minicom 화면: fdt header 후반부 size_dt_struct 0x22b24, number mem_rsv 0x0 표시 및 fdt print /chosen bootargs 실행 확인. bootargs 앞부분 maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 확인되나 화면 오른쪽에서 잘려 전체 bootargs/Stage1 mode 및 header magic/totalsize는 이번 화면만으로 확인 불가.
- 사용자 화면에 loady 0x88000000 입력 및 ymodem upload 창의 Retry 0: Got TIMEOUT, Unknown command 'B00000000000000', Transfer incomplete 표시. Ready for binary/Total Size/Start Addr/압축 kernel CRC32 성공 출력 없음. **STEP 5 첫 압축 Kernel 전송 FAIL**. 일반 U-Boot CLI에 전송 프로토콜 신호가 전달된 가능성이 높으나 수신 대기 미진입/중도 종료/호스트 설정 등 정확한 원인 미확정. EXP-071의 유사 오류 참고. 이전 DTB/initramfs 전송 성공 기록 유지하되 현재 RAM 데이터 보존 재검사 예정.
- 다음: 전송 완료/실패 창 닫기, U-Boot => 프롬프트 확인. 실제 loadxy_timeout 조회 및 DTB CRC32 3a23b812/initramfs CRC32 d50ea3ad 재검사. 일치하면 RAM에만 setenv loadxy_timeout 0 적용/조회 후 loady 0x88000000 실행. 실제 Ready for binary (ymodem) download ... 및 C 수신 대기 표시 확인 후에만 Minicom Ctrl+A S ymodem 전송. 대기 표시가 없으면 업로드하지 않고 콘솔 출력 수집. 반복 오류 시 Minicom ymodem upload sb -vv/IO-Redir 설정 검사. 보드 전원 유지, reset/saveenv/flash/mmc write/booti 금지. 커널 압축 해제/Stage1 부팅 미수행.

### STEP 5-2: 압축 Kernel YMODEM 재전송 성공 (2026-11-30 KST)

- 사용자 첫 재시도 화면에서 Minicom ymodem upload Sending: Image-stage0.gz, Bytes Sent: 19153920, BPS: 7576, Transfer complete 확인. 송신량 표시와 실제 파일 길이의 5 B 차이는 전송 단위 패딩 가능성이 있으나 해당 화면만으로 원인 확정하지 않음. 화면 배경의 loadxy_timeout=0 및 NONE DTB CRC32 3a23b812 확인. initramfs 재조회 값은 창에 가려져 확인 불가.
- 사용자 후속 실제 U-Boot 화면: printenv filesize=12443fb, crc32 0x88000000 0x12443fb 결과 CRC32 for 88000000 ... 892443fa ==> 53753da7. 수신 길이 19153915 B(0x012443fb) 및 CRC32 EXP-074/088 호스트 값과 일치. **STEP 5 압축 Kernel RAM 전송 및 CRC32 최종 PASS**. 이전 STEP 5-1 실패는 별도 이력 보존. 재시도 성공이 첫 실패의 정확한 원인을 입증하지는 않음.
- 다음 STEP 6: 기존 EXP-075와 동일하게 unzip 0x88000000 0x80000000 0x03000000 실행, 출력 길이 46926148 B(0x02cc0944), printenv filesize, crc32 0x80000000 0x02cc0944 기대 ffaf7bbe, md.b 0x80000038 4 기대 41 52 4d 64. DTB CRC32 3a23b812 및 initramfs CRC32 d50ea3ad 재검증. 정상 결과 확인 후 별도로 RAM 환경 재배치 상한과 booti 검토. 실제 unzip/Stage1 부팅은 아직 미수행. 보드 전원 유지, reset/saveenv/flash/mmc write 금지. 보고서 6-7절, 그림 20의 DTB/initramfs 전송 결과 및 추가 커널 검증 화면은 실제 출력에 맞춰 구성.

### STEP 6: Kernel 압축 해제 및 전체 RAM 적재 데이터 검증 (2026-11-30 KST)

- 사용자 실제 Minicom/U-Boot 화면: 압축 kernel filesize=12443fb, crc32 0x88000000 0x12443fb=53753da7 재확인. unzip 0x88000000 0x80000000 0x03000000 실행 결과 Uncompressed size: 46926148 = 0x2CC0944, printenv filesize=2cc0944. 기존 EXP-075 방식 및 호스트 EXP-088 값과 일치.
- crc32 0x80000000 0x02cc0944 결과 CRC32 for 80000000 ... 82cc0943 ==> ffaf7bbe. md.b 0x80000038 4 결과 41 52 4d 64 (ARMd). Raw ARM64 Image의 길이/CRC32/Magic 일치. DTB crc32 0x8c000000 0x27660=3a23b812, Stage1 initramfs crc32 0x8c300000 0x238363=d50ea3ad 모두 호스트 값과 일치. **STEP 6 압축 해제 및 전체 초기 RAM 적재 데이터 CRC32 검증 PASS**. 압축 해제 후 기존 DTB/initramfs도 CRC 일치. CRC32는 전송/데이터 오류 검사용이며 암호학적 인증이 아님.
- 다음 STEP 7: 기존 Stage0 EXP-075/076에서 사용한 RAM 환경 재배치 정책을 재사용하여 setenv fdt_high 0x90000000 및 setenv initrd_high 0x90000000, printenv fdt_high initrd_high로 확인. bootargs는 DTB 값을 사용(기존 미정의 상태 유지). NONE DTB CRC 검증 완료, 앞서 FDT bootargs 화면은 일부만 확인되었으므로 실제 커널 cmdline에서 e850.stage1=none 및 진단 인자 재확인. booti 0x80000000 0x8c300000:0x238363 0x8c000000으로 raw kernel/압축 initramfs 길이 명시/DTB 전달. 현재 filesize는 raw kernel 길이이므로 initramfs 길이에 사용하지 않음. 실제 U-Boot FDT/initrd 재배치 범위, Starting kernel, PID1 reached, kernel/arch/bootargs/CPU online, Boot mode: none, Diagnostic mode, 10초 간격 heartbeat 및 오류를 UART로 관찰. 이번 기록 시점에서 실제 booti 미실행, Stage1 부팅 미검증. saveenv/flash/mmc write 금지. 보고서 6-7절 그림 21 후보: 사용자 실제 압축 해제 및 3개 부팅 산출물 CRC 검증 화면.

### STEP 7: Stage 1 NONE 최초 RAM 부팅 및 PID1 진입 (2026-11-30 KST)

- 사용자 제공 320줄 UART 텍스트: Starting kernel, Linux 5.10.157-g3b6b9ca51034-dirty, exynos4210 earlycon MMIO32 0x13820000, bootconsole enabled, DRAM totalpages 1048576(4 KiB pages, 4 GiB), DMA32/Normal 각각 524288 pages, PSCIv1.1, arch_timer 26.00 MHz 및 arch_sys_counter 전환, SMP 1 processor, CPU EL1, devtmpfs initialized 확인. 여러 줄의 오른쪽 끝이 잘려 있어 전체 kernel command line/예약 범위/세부 오류 및 U-Boot booti 명령/fdt_high/initrd_high/FDT·initrd 실제 재배치 출력은 이번 첨부만으로 확인 불가.
- 실제 kernel log 시간: Trying to unpack rootfs image as initramfs 0.872192 s, Freeing initrd memory 2272K 0.988140 s, Run /init as init process 1.915294 s, PID1 reached 1.943393 s, Kernel 1.963550 s, Architecture aarch64 1.965888 s, CPU online 0 1.998714 s, Boot mode none 2.004345 s, Diagnostic mode 2.007852 s, 첫 System alive: Diagnostic mode 12.015504 s. /init의 실패 시 hold 구조상 proc/sys/devtmpfs mount 및 BusyBox applet 설치 분기 통과 근거. **Stage1 NONE 최초 RAM 부팅/PID1/진단 모드 및 첫 heartbeat PASS**. 연속 heartbeat 3회 이상, 장기 안정성, 정확한 전체 cmdline 및 재배치 로그는 추가 확인. 시간은 커널 로그 기준으로 전원 인가~부팅 시간 아님. NONE은 명시적 stage1 모듈 적재 및 interactive shell 미실행 모드이고 내장 드라이버 초기화와 구분.
- 경고/제한: EFI 없음, KVM/HYP unavailable (EL1), KASLR seed 없음, CPU0 cache hierarchy 미검출, failed to register cpuidle driver, regulatory.db 미포함, No soundcards found, unable to open an initial console 관찰. 현재 NONE 부팅을 막지 않음. 제공 범위에서 kernel panic/Oops 미관찰, 전체 시스템 기능 정상 판정 아님. 신규 주의점: dummy_hcd.0 USB Host+Gadget Emulator 및 dummy host controller 등록(1.303853 s 이후) 확인. 실제 E850 물리 USB Controller 동작의 증거 아님. 현재 stage1-usb가 /sys/class/udc/* 단일 항목을 요구하므로 dummy UDC가 존재할 경우 물리 UDC와 함께 검출되어 실패 또는 잘못된 선택 가능. 실제 UDC 목록 미확인. CONFIG_USB_DUMMY_HCD 및 로컬 vendor dummy_hcd 소스/향후 UDC 선택 로직을 검토 후 USB 모드 결정. 기존 Kernel/Stage1 이미지 즉시 수정하지 않음.
- 다음: 보드 전원/Minicom 유지, Diagnostic mode heartbeat 3회 이상 및 실제 화면 확보. 별도 WSL에서 ~/soc-project/logs/uart/e850-uart-*.log 최신 실제 로그 확인, snapshot 및 SHA256 보존(원본 변경 없음). 전체 Bootargs 및 가능하면 U-Boot 재배치 로그 확인. NONE은 대화형 셸/모드 전환 명령을 처리하지 않으므로 BASE 부팅에는 별도 U-Boot 재진입 및 RAM 이미지 검증/필요 시 재전송 필요. 반복 대용량 UART 전송 비용을 고려해 다음 시험 전 USB dummy UDC 및 부팅 전략 검토, 기존 115200 검증 경로 유지 또는 별도 검증된 전송 방법만 사용. 실제 reset/BASE/USB/OV5647/eMMC 쓰기/saveenv 미수행. 보고서 6-7절 그림 20(a,b) DTB/initramfs, 그림 21 압축 해제/CRC, 그림 22 NONE PID1/heartbeat 후보, 표 22부터 실측 결과로 작성. 기존 그림 20 스크립트 캡처는 생략하기로 한 사용자 결정 유지.

### STEP 8: Stage 1 NONE 지속 실행 및 UART 로그 보존 준비 (2026-11-30 KST)

- 사용자 실제 WSL 화면: ~/soc-project/logs/uart/e850-uart-20261130_144036.log 존재, 일반 파일 -rw-r--r--, ls -lh 41K, 표시 수정시각 Nov 30 16:36. sudo grep -aF '[stage1]' | tail -n 15 결과 CPU0 busybox PID 1의 System alive: Diagnostic mode가 kernel time 142.045185~282.077112 s 범위에서 15회 연속 확인. 별도 grep -acF 결과 28회. STEP 7 첫 heartbeat 12.015504 s와 함께 약 10초 간격 반복 확인.
- **STEP 8-1/8-2 Stage1 NONE 지속 실행/원본 로그 위치 확인 PASS**. 적어도 kernel time 282.077112 s(약 4분 42초)까지 진단 모드 유지 증거. 전원 인가~부팅 시간 또는 장기 안정성/전체 하드웨어 정상 판정 아님. 실제 모듈 적재 및 대화형 USB shell 미검증. 화면을 그림 22(주기적 생존 로그 및 지속 실행 검증 결과)로 사용 가능.
- 다음 STEP 8-3: 기존 UART 로그 원본을 읽기 전용으로 유지하고, 실제 경로의 특정 시점 byte length 기준 별도 snapshot 파일 생성 및 SHA256/크기/heartbeat count 확인. snapshot에서 전체 cmdline, PID1 진입 및 가능한 U-Boot booti/재배치 로그를 추가 조회(누락 시 미확인으로 기록). 현재 snapshot 생성 및 해시 확보는 미수행. 보고서 6-7절, 표 22, 그림 20(a,b) DTB/initramfs, 그림 21 압축 해제/CRC, 그림 22 heartbeat. 다음 BASE 시험은 보드 reset/재전송 전 전략 검토, dummy_hcd UDC 관련 확인은 USB 시험 전 수행. 보드 전원/Minicom 유지, eMMC 쓰기/saveenv 없음.

### STEP 8-3: Stage 1 NONE UART 성공 로그 Snapshot 보존 (2026-11-30 KST)

- 사용자 실제 WSL 화면: ~/soc-project/logs/uart/stage1-none-success-20261130-163928-eL6st4.log, -rw-------, 42K, 16:39. SHA256 c8bb0f1d9d3d3e35eaff30c138e34e98399fbf52e56d76e6d43d517eaf4d8166. 기존 원본 UART 로그 별도 snapshot 생성 성공 및 heartbeat 42회 확인. 실제 파일 자체는 로컬 WSL에 있으며 GitHub에 원본 로그/바이너리 업로드하지 않음.
- 실제 booti 0x80000000 0x8c300000:0x238363 0x8c000000, Loading Ramdisk to 8fdc7000, end 8ffff363 ... OK, Loading Device Tree to 000000008fd9c000, end 000000008fdc665f ... OK, Starting kernel. Ramdisk 크기 0x238363 및 DTB/ramdisk 표시 범위 상호 중첩 없음, 모두 0x90000000 미만. 실제 kernel cmdline에서 maxcpus=1, console=ram, keep_bootcon, earlycon=exynos4210,mmio32,0x13820000, cpuidle.off=1, panic=0, clocksource=arch_sys_counter, clk_ignore_unused, printk.devkmsg=on, loglevel=8, firmware_class.path=/lib/firmware, rdinit=/init, e850.stage1=none 및 내장 CONFIG_CMDLINE_EXTEND 문자열 확인. PID1/Kernel/architecture/CPU online 0/Boot mode none 재확인.
- **EXP-089 Stage1 NONE 최초 RAM 부팅 및 지속 실행, UART 로그 보존 완료(PASS)**. 현재 부팅은 eMMC에 Linux를 설치한 것이 아닌 RAM 전용 실행. 보드 전원 OFF 시 RAM 적재 파일 및 실행 상태 소실, WSL 소스/산출물/로그와 기존 eMMC/U-Boot는 유지. Warm reset 시 RAM 잔존 및 재사용 가능성은 미검증이며 기존 적재 데이터가 유지된다고 가정하지 않음. 실제 영구 Linux 설치/자동 부팅 및 eMMC 쓰기는 미수행. NONE에서는 셸/모드 전환 불가. 다음 단계 BASE 모듈 시험 전 더 빠른 재전송/검증된 비파괴 부팅 경로 및 dummy UDC 대응 검토; 영구 설치는 안전한 복구 및 저장장치 설계 확인 후 별도 단계로 검토. 사용자가 보드 종료 여부를 문의하였으며 현재 전원 OFF 실행 여부는 미확인. 보고서 6-7절 표 22, 그림 20~22 사용.

## EXP-090: BASE 및 USB 모드 부팅 준비 (2026-11-30 KST)

### STEP 1: Dummy USB Controller 커널 구성 및 소스 확인

- 사용자 실제 WSL .config 출력: CONFIG_USB_DWC3=y, CONFIG_USB_DWC3_DUAL_ROLE=y, CONFIG_USB_GADGET=y, CONFIG_USB_DUMMY_HCD=y, CONFIG_USB_CONFIGFS_ACM=y. dummy_hcd는 커널 내장 드라이버이며 일반 rmmod로 제거하는 로드 가능 모듈이 아님. EXP-089의 dummy_hcd.0 에뮬레이터 초기화 로그와 일치.
- 사용자 vendor drivers/usb/gadget/udc/dummy_hcd.c grep 출력: 56행 gadget_name="dummy_udc", 1063행 dummy_udc_probe, 1071행 dum->gadget.name = gadget_name, 1083행 usb_add_gadget_udc(&pdev->dev, &dum->gadget), 2810행 platform_driver_register(&dummy_udc_driver), 2877행 module_init(init) 확인. **STEP 1 구성 및 소스 조회 PASS**. 실제 /sys/class/udc 목록 및 물리 DWC3의 UDC 등록 성공은 미검증. gadget.name 문자열만으로 sysfs UDC 장치 이름 전체를 단정하지 않음. 기존 stage1-usb의 단일 UDC 요구 조건에 영향을 줄 가능성 있음.
- 다음 STEP 2: 해당 로컬 dummy_hcd.c의 module_param(num), init의 num 범위 검사/초기화 분기, platform_device_alloc/register와 udc/core.c의 dev_set_name 및 parent 기반 이름 결정 코드 확인. 커널 재빌드 없는 임시 부팅 인자 방식 또는 물리 UDC를 명시적으로 구별하는 helper 개선을 근거에 따라 선택. 일반적인 init 이름을 무차별 blacklist하지 않음. 기존 성공 Kernel/DTB/initramfs 보존, BASE/USB 실행 및 고속 UART 전송 미검증. 보드 재부팅/저장장치 쓰기 없음. 보고서 다음 6-8절, 그림 23, 표 23.

### STEP 2: Dummy UDC 초기화 조건 및 sysfs 이름 분석 (2026-11-30 KST)

- 사용자 로컬 vendor dummy_hcd.c 출력: mod_data.num=1 (68~72행), module_param_named(num, mod_data.num, uint, S_IRUGO) (77행). init의 2767~2771행은 num < 1 또는 num > MAX_NUM_UDC 시 오류 로그 후 -EINVAL 반환. 이후 2773~2785행의 platform_device_alloc(driver_name,i) 및 platform_device_alloc(gadget_name,i)보다 먼저 종료. 따라서 num=0이 실제 내장 파라미터로 반영된다면 dummy HCD/UDC platform device 생성 이전 초기화 종료가 가능한 소스 기반 후보. 정식 disable 옵션이 아닌 의도적 범위 오류를 통한 진단용 우회이며 실제 보드 미검증.
- 사용자 drivers/usb/gadget/udc/core.c 1273~1275행 gadget dev 이름 및 parent 설정, 1304~1309행 udc->dev.parent 및 dev_set_name(kobject_name(&gadget->dev.parent->kobj)) 확인. STEP 1 gadget_name=dummy_udc 및 플랫폼 장치 index 0과 종합해 dummy_udc.0 형태의 sysfs 이름 예상, 실제 UDC 목록 미확인. **STEP 2 소스 분석 PASS**, 물리 USB 초기화 및 선택 성공은 미검증.
- 다음 STEP 3: local udc/Makefile의 CONFIG_USB_DUMMY_HCD object 매핑, include/linux/moduleparam.h의 built-in MODULE_PARAM_PREFIX, 기존 modules.builtin.modinfo의 dummy_hcd 메타데이터/num 파라미터 확인. 일치하면 dummy_hcd.num=0을 추가한 별도 USB 모드 DTB 후보 작성 및 기존 bootargs/원본 보존/CRC 검증. BASE는 기존 검증 후보 유지. 기존 커널/Initramfs 재빌드 및 보드 재부팅/eMMC 쓰기 없음. 실제 적용 후 예상 초기화 오류 로그, dummy UDC 미생성 및 물리 UDC 동작은 별도 실측. 사용자 보고서 번호 정정: 다음 6-8절, 그림 23, 표 22 (이전 계획 표 23에서 정정).

### STEP 3: Dummy HCD 내장 Kernel Parameter 이름 검증 (2026-11-30 KST)

- 사용자 실제 vendor Makefile 11행 obj-$(CONFIG_USB_DUMMY_HCD) += dummy_hcd.o 확인. include/linux/moduleparam.h 11~18행: MODULE인 경우 MODULE_PARAM_PREFIX 빈 문자열, 내장인 경우 MODULE_PARAM_PREFIX KBUILD_MODNAME ".". EXP-090 STEP 1의 CONFIG_USB_DUMMY_HCD=y와 일치.
- 실제 linux510-out-base/modules.builtin.modinfo NUL 구분 문자열 조회에서 dummy_hcd.description=USB Host+Gadget Emulator, dummy_hcd.file=drivers/usb/gadget/udc/dummy_hcd, dummy_hcd.parmtype=num:uint, dummy_hcd.parm=num:number of emulated controllers 및 is_super_speed/is_high_speed bool 파라미터 확인. **STEP 3 소스/빌드 메타데이터 검증 PASS**. dummy_hcd.num=0이 내장 파라미터 이름과 일치하는 근거 확보. STEP 2의 범위 오류(-EINVAL) 경로를 이용하는 진단용 후보이며 실제 kernel cmdline 반영, dummy UDC 미생성, 물리 UDC 등록/ACM 통신은 미검증.
- 다음 STEP 4: 기존 dt-verify/boot-stage1-usb.dtb를 SHA256(9fc27716af924c0cd10ba4da8ffd5f3ca18963d72273a91e0b55de4d9c72c964)으로 확인하고, 임시 복사본의 /chosen/bootargs에 dummy_hcd.num=0만 추가하여 boot-stage1-usb-nodummy.dtb 별도 생성. fdtget readback, 정렬 DTS 비교에서 bootargs 이외 논리적 변경 없음, 원본 보존 및 실제 size/CRC32/SHA256 확보. 기존 BASE/NONE/USB DTB, kernel 및 initramfs 유지. 실제 보드 재부팅/저장장치 쓰기 없음. 후속 고속 UART 전송 지원 및 안전한 BASE 시험 계획 검토. 보고서 다음 6-8절, 그림 23, 표 22(사용자 정정).

### STEP 4-1/4-2: No-Dummy DTB 별도 생성 (2026-11-30 KST)

- 긴 Python 명령의 터미널 붙여넣기 문제로 작업을 짧은 Bash 명령으로 분리. 사용자 실제 dt-verify/boot-stage1-usb.dtb SHA256 9fc27716af924c0cd10ba4da8ffd5f3ca18963d72273a91e0b55de4d9c72c964로 EXP-087/088 기존 값 일치(STEP 4-1 PASS).
- 실제 사용자 실행: mktemp로 동일 디렉터리 임시 파일 생성, 기존 USB DTB 복사, fdtget 기존 bootargs 조회, fdtput으로 dummy_hcd.num=0 추가, ln -T로 boot-stage1-usb-nodummy.dtb를 기존 파일 덮어쓰기 없이 별도 생성. set -eu 및 최종 DTB Generation PASS 출력 확인(STEP 4-2 생성 PASS). 기존 Kernel/Initramfs/DTB를 직접 수정하지 않는 절차.
- 다음 STEP 4-3: 기존/신규 DTB bootargs 실제 readback 및 dtc -q -s 정렬 DTS diff에서 bootargs 한 속성 변경만 확인, 두 파일 SHA256 및 신규 실제 크기/hex/CRC32 조회. 전체 STEP 4 최종 검증은 해당 출력 이후 판정. 실제 Dummy Controller 초기화 제한/물리 USB 동작/BASE 부팅 미검증. 보드 재부팅 및 eMMC 쓰기 없음. 보고서 6-8절, 그림 23, 표 22(사용자 정정).

### STEP 4-3: No-Dummy DTB 부팅 인자 및 무결성 검증 (2026-11-30 KST)

- 사용자 실제 fdtget 출력: 기존 진단 부팅 인자와 e850.stage1=usb 유지 및 dummy_hcd.num=0 추가. dtc -q -s 정렬 DTS diff에서 /chosen/bootargs 한 속성만 변경, 다른 논리적 DT 정의 유지. 기존 linux,initrd-start/end 속성도 변경하지 않음(실제 U-Boot booti에서 전달되는 initrd 위치는 별도 실측).
- 사용자 실제 boot-stage1-usb-nodummy.dtb 161392 B(0x00027670), CRC32 bcfa15fb, SHA256 1fd24b0e8c89a3618de1f4913703cb3ba16dee3e694891d8ccb3e0566463de8a, 로컬 권한 0600. 기존 boot-stage1-usb.dtb 161376 B 및 SHA256 9fc27716af924c0cd10ba4da8ffd5f3ca18963d72273a91e0b55de4d9c72c964 유지. 신규 파일 크기 +16 B. 기존 USB CRC32 0fa1b219는 EXP-088 기록이며 이번에는 신규 파일 CRC32만 재산출. **STEP 4-3 및 No-Dummy DTB 호스트 생성/검증 PASS**. 실제 kernel parameter 적용, dummy UDC 미생성 및 물리 DWC3/ACM 동작은 미검증.
- 다음 STEP 5: 기존 로컬 U-Boot 소스와 빌드 config에서 loady의 선택 baudrate 인자/전환 방식 및 serial baudrate table/Exynos serial driver 확인. 검증된 115200 bps 경로를 유지하면서 고속 후보 지원 여부를 검토하고, 실제 U-Boot 재진입 시 help loady 및 작은 DTB 전송/CRC 시험으로 먼저 검증. 이전 RAM 이미지 잔존 가정 금지. BASE 모드와 USB 모드는 순차 검증하며 기존 성공 kernel/initramfs/DTB 및 저장장치 보존. 실제 고속 전송/재부팅/BASE/USB 미수행. 보고서 6-8절, 그림 23, 표 22부터 이어감(사용자 정정).

### STEP 5: UART 전송 속도 유지 결정 (2026-11-30 KST)

- 사용자 Baud Rate 변경에 대한 우려에 따라 고속 UART 지원 검토/시험은 생략. 기존 실제 검증된 115200 bps, 8N1, flow control OFF, 1.8 V USB-UART, YMODEM 경로 유지. 교수님 강의자료에 속도 변경 금지 규정이 있는지는 원문 재확인하지 않아 단정하지 않음. UART 고속 모드 지원/동작 미검증, 실제 설정 변경 없음.
- **EXP-090 No-Dummy USB DTB 호스트 준비 완료**. 실제 dummy 초기화 제한 및 USB ACM 동작은 미검증. BASE 실험은 원본 boot-stage1-base.dtb 사용. 보고서 다음 6-8절, 그림 23, 표 22(사용자 정정).

## EXP-091: Stage 1 BASE 실제 RAM 부팅 및 플랫폼 모듈 적재 검증 (2026-11-30 KST)

### STEP 1: U-Boot 재진입 및 초기 적재 환경 재확인 준비

- 이전 NONE 성공 UART snapshot 보존 후 보드 전원 재인가/Minicom 재접속 절차 안내. 사용자 후속 실제 화면에서 Minicom 2.9, ttyUSB0, 115200 8N1 및 U-Boot => 프롬프트 확인. 기존 LDFW/EFI/TRNG/USB controller 관련 오류 재현. 실제 전원 OFF/ON 순간 자체는 화면에서 직접 확인하지 못함. **U-Boot 재진입 PASS**, 이번 세션의 DRAM/LMB 및 환경변수는 아직 미조회.
- 다음: version, bdinfo, printenv loadaddr kernel_addr_r fdt_addr_r ramdisk_addr_r kernel_comp_addr_r kernel_comp_size 및 fdt_high/initrd_high/bootargs/loadxy_timeout 확인. 이전 EXP-089와 일치할 경우 115200 YMODEM으로 BASE DTB(161376 B, 0x27660, CRC32 1cf9420c) 0x8c000000, Stage1 initramfs(2327395 B, CRC32 d50ea3ad) 0x8c300000, 압축 kernel(19153915 B, CRC32 53753da7) 0x88000000 순차 재적재, 개별 CRC 검증. 기존 RAM 이미지 잔존 가정 금지. bounded unzip 및 booti는 후속 단계별 판정. BASE 모드는 34개 계획 항목의 적재/skip 및 오류/heartbeat를 관찰하며 insmod 성공과 실제 하드웨어 probe/기능 성공을 구분. 현재 전송/부팅 미수행, saveenv/flash/mmc write 금지.

### STEP 1-2: U-Boot 및 DRAM/LMB 실측 재확인 (2026-11-30 KST)

- 사용자 실제 version: U-Boot 2026.01-dirty (Oct 15 2026 - 18:19:33 +0900), GCC 13.3.0, GNU ld 2.42. bdinfo baudrate 115200 bps, 64-bit, DRAM bank0 [0x80000000,0x100000000), bank1 [0x880000000,0x900000000), 각 2 GiB, 총 4 GiB. relocaddr 0xfff06000, fdt_blob 0xfdeede10, irq_sp/sp start 0xfdeede00.
- LMB memory 2개, reserved 7개: [0xbab00000,0xc0000000), [0xf0000000,0xf0200000), [0xfcc00000,0xfcc01000), [0xfcea4000,0xfcea5000), [0xfcea6000,0xfceed000), [0xfceede00,0x100000000), [0x880000000,0x900000000). EXP-089 값과 일치. printenv kernel_addr_r=0x80000000, fdt_addr_r=0x8c000000, ramdisk_addr_r=0x8c300000, kernel_comp_addr_r=0x88000000 확인. 이전 검증된 초기 적재 및 bounded unzip 범위와 LMB 예약 영역 중첩 없음. **STEP 1 주요 환경 재확인 PASS**. 이번 출력에는 kernel_comp_size, fdt_high, initrd_high, bootargs, loadxy_timeout 미포함. booti 이전 관련 환경 별도 확인/설정 예정.
- 다음 STEP 2: RAM 환경 setenv loadxy_timeout 0 (saveenv 금지), printenv 확인 후 loady 0x8c000000, 기존 dt-verify/boot-stage1-base.dtb를 115200 YMODEM으로 전송. 수신 filesize=27660 (161376 B), CRC32 1cf9420c 확인. 이후 fdt addr/header/bootargs 조회로 BASE 모드 확인. 이번 세션 전송/압축 해제/실제 BASE 모듈 적재 미수행. 보고서 6-8절, 그림 23, 표 22 유지.

### STEP 2: BASE DTB RAM 전송 및 CRC32 검증 (2026-11-30 KST)

- 사용자 실제 Minicom 화면: setenv loadxy_timeout 0, printenv loadxy_timeout=0, loady 0x8c000000, Ready for binary (ymodem) download at 115200 bps, Total Size 0x00027660 = 161376 Bytes, Start Addr 0x8c000000, filesize=27660, crc32 0x8c000000 0x27660 결과 1cf9420c. 기존 EXP-088 BASE DTB 호스트 값 일치. **STEP 2 RAM 전송/CRC32 PASS**. 실제 fdt header/bootargs 조회는 다음 단계에서 수행. 사용자 화면 보고서 BASE DTB 전송 증빙으로 보존 권장.
- 다음: U-Boot fdt addr 0x8c000000, fdt header, fdt print /chosen bootargs로 BASE 모드 및 기존 진단 인자 확인. 일치하면 Stage1 initramfs 0x8c300000 YMODEM 전송, filesize=238363 (2327395 B), CRC32 d50ea3ad 확인. 기존 115200 bps 유지. 압축 Kernel 전송/압축 해제/실제 BASE 부팅 및 모듈 적재 미수행. eMMC 쓰기/saveenv 없음. 보고서 6-8절, 그림 23, 표 22 유지.

### STEP 3-1: BASE DTB FDT Header 및 bootargs 출력 확인 (2026-11-30 KST)

- 사용자 실제 Minicom 화면에서 fdt addr 0x8c000000 및 Working FDT set to 8c000000 확인. fdt header magic 0xd00dfeed, totalsize 0x27660 (161376), off_dt_struct 0x38, off_dt_strings 0x22b5c, off_mem_rsvmap 0x28, version 17, last_comp_version 16, boot_cpuid_phys 0, size_dt_strings 0x4b04, size_dt_struct 0x22b24, number mem_rsv 0 확인. 기존 STEP 2 size/CRC32 1cf9420c와 일치. FDT header 확인 PASS.
- fdt print /chosen bootargs 출력은 화면 오른쪽에서 cpui 부근까지 보이고 끝의 e850.stage1=base는 미표시. Minicom linewrap/화면 폭 영향 가능성이 높으나 정확한 출력 절단 원인은 미확정. DTB 손상 근거 없음, 전체 bootargs 실측 확인은 보류. Minicom Ctrl+A 후 W로 linewrap ON 확인 후 동일 fdt print 재조회 권장. 필요 시 WSL 원본 UART 로그 또는 호스트 fdtget 및 CRC 일치 근거로 추가 확인. BASE DTB 재전송 불필요. 기존 115200 bps 유지. Initramfs 전송/BASE 부팅/모듈 적재 미수행, 저장장치 쓰기 없음.

### STEP 3-1 보완: BASE bootargs 표시 확인 (2026-11-30 KST)

- 사용자 Linewrap 안내 후 bootargs가 잘 표시된다고 확인. BASE bootargs 재조회는 사용자 확인 기준 완료, 전체 재출력 원문/화면은 추가 제출되지 않음. 기존 BASE DTB size/CRC32/FDT header 검증과 함께 다음 STEP 3-2 진행. 기존 115200 bps 유지.
- 다음 STEP 3-2/3-3: loady 0x8c300000으로 기존 Stage1 initramfs.cpio.gz(실제 파일명 initramfs-stage1.cpio.gz) YMODEM 전송, filesize=238363, CRC32 d50ea3ad 확인. 실제 전송 및 BASE 부팅 미수행. 저장장치 쓰기/saveenv 없음. 보고서 6-8절, 그림 23, 표 22 유지.

### STEP 3-2: Stage1 Initramfs YMODEM 송신 완료 (2026-11-30 KST)

- 사용자 실제 Minicom 화면: linewrap 이후 fdt print /chosen bootargs 전체 출력 및 마지막 e850.stage1=base 확인. 기존 FDT CRC32/header 검증과 함께 STEP 3-1 최종 확인 PASS.
- loady 0x8c300000, Ready for binary (ymodem) download at 115200 bps. 송신 창 Sending initramfs-stage1.cpio.gz, Bytes Sent 2327424, BPS 7444, Transfer complete, READY: press any key to continue 확인. **STEP 3-2 송신 프로그램 전송 완료**, U-Boot 수신 Total Size/filesize 및 CRC32는 창에 가려져 아직 미확인. 송신 표시 크기와 실제 파일 2327395 B 차이는 YMODEM 패딩 가능성이 있으며 실제 수신 크기로 판정.
- 다음 STEP 3-3: 완료 창 닫고 U-Boot => 프롬프트 복귀 확인, printenv filesize=238363 및 crc32 0x8c300000 0x238363=d50ea3ad 확인. 일치 후 압축 Kernel 전송 진행. 실제 BASE boot 및 module load 미수행, 기존 115200 bps 유지, 저장장치 쓰기/saveenv 없음. 보고서 6-8절, 그림 23, 표 22 유지.

### STEP 3-3: Stage1 Initramfs 실제 수신 크기 및 CRC32 검증 (2026-11-30 KST)

- 사용자 실제 Minicom 화면: BASE bootargs 전체 문자열 끝 e850.stage1=base 재확인. loady 0x8c300000, 115200 bps, Total Size 0x00238363 = 2327395 Bytes, Start Addr 0x8c300000. 최초 rintenv filesize 오타 Unknown command 이후 정상 printenv filesize=238363. crc32 0x8c300000 0x238363 결과 주소 0x8c300000~0x8c538362, d50ea3ad 두 차례 확인. 기존 EXP-086/088 호스트 값과 일치. **EXP-091 STEP 3 Stage1 initramfs RAM 전송 및 CRC32 PASS**. 오타 자체의 영향 관찰되지 않음. 해당 화면 보고서 Initramfs 전송 증빙으로 보존 권장.
- 다음 STEP 4: 기존 stage0-initramfs/Image-stage0.gz를 loady 0x88000000 및 115200 bps YMODEM으로 재전송, 실제 filesize=12443fb (19153915 B), CRC32 53753da7 검증. 실패 시 수신 상태/timeout 및 이미 적재한 DTB/initramfs CRC 확인 후 재시도. 압축 해제/실제 BASE 부팅 및 모듈 적재는 아직 미수행. 기존 UART 속도 유지, eMMC 쓰기/saveenv 없음. 보고서 다음 6-8절, 그림 23, 표 22 유지.

### STEP 4: 압축 Kernel RAM 전송 및 CRC32 검증 완료 (2026-11-30 KST)

- 사용자 실제 Minicom 화면에서 loady 0x88000000, Ready for binary (ymodem) download at 115200 bps, Total Size 0x012443fb = 19153915 Bytes, Start Addr 0x88000000, printenv filesize=12443fb, crc32 0x88000000 0x12443fb 결과 0x88000000~0x892443fa, CRC32 53753da7 확인. 기존 호스트 및 EXP-089 압축 Kernel 검증값과 일치. 이번 제공 화면에서 압축 Kernel 전송 실패는 관찰되지 않음. **EXP-091 STEP 4 압축 Kernel RAM 전송 및 CRC32 PASS**. 이전 단계 BASE DTB/initramfs도 수신 검증 완료.
- 다음 STEP 5: bounded unzip 0x88000000 0x80000000 0x03000000, 실제 raw 크기 46926148 B(0x02cc0944), filesize=2cc0944, CRC32 ffaf7bbe, md.b 0x80000038 4에서 ARM64 magic 41 52 4d 64 확인. BASE DTB CRC32 1cf9420c 및 initramfs CRC32 d50ea3ad 재검증. 모든 검증 성공 후 별도 STEP 6 fdt_high/initrd_high 및 bootargs 환경 확인/설정, booti 수행 예정. 아직 압축 해제/BASE 부팅/34개 계획 항목 적재 미수행. 115200 bps 유지, eMMC 쓰기/saveenv 없음. 보고서 6-8절, 그림 23, 표 22 유지.

### STEP 5: Kernel 압축 해제 및 전체 RAM 산출물 무결성 검증 (2026-11-30 KST)

- 사용자 실제 Minicom 화면: unzip 0x88000000 0x80000000 0x03000000 성공, Uncompressed size 46926148 = 0x2CC0944, filesize=2cc0944, crc32 0x80000000 0x02cc0944 결과 ffaf7bbe, md.b 0x80000038 4 결과 41 52 4d 64. 후속 crc32 0x8c000000 0x27660=1cf9420c, crc32 0x8c300000 0x238363=d50ea3ad 재검증 모두 일치. **EXP-091 STEP 5 PASS**. 기존 EXP-089 성공 kernel과 동일, BASE DTB/initramfs 무결성 재확인. 이번 화면 보고서 증빙 보존 권장.
- 다음 STEP 6-1: U-Boot printenv bootargs 확인(이전 미정의, DTB bootargs 보존 목적), setenv fdt_high 0x90000000 및 setenv initrd_high 0x90000000 후 printenv로 재확인. bootargs가 정의되어 있으면 실제 값을 먼저 검토하여 BASE DTB 인자가 덮어써지지 않게 함. RAM 환경만 사용, saveenv 금지. 모든 조건 일치 시 STEP 6-2 booti 0x80000000 0x8c300000:0x238363 0x8c000000. 실제 PID1 및 Boot mode base, stage1-load base의 34개 계획 항목 적재/skip 결과와 최초 실패 또는 BASE MODULE LOAD COMPLETE 및 STAGE1 MODULE LOAD COMPLETE 생존 로그 확인. 모듈 적재와 실제 장치 probe/기능 성공은 구분. 현재 booti/BASE 모듈 적재 미수행. eMMC 쓰기 없음. 보고서 6-8절, 그림 23, 표 22 유지.

### STEP 6/7-1: BASE 실제 부팅, 모듈 적재 및 지속 실행 (2026-11-30 KST)

- 사용자 제출 UART 로그 1177줄 및 후속 생존 로그 분석. 실제 booti 0x80000000 0x8c300000:0x238363 0x8c000000, ramdisk relocated 0x8fdc7000~end 0x8ffff363, DTB 0x8fd9c000~end 0x8fdc665f, 모두 OK, 0x90000000 미만/비중첩. 환경 설정 명령 자체는 제출 범위에 없음. Kernel 5.10.157-g3b6b9ca51034-dirty, ARM64 EL1, CPU0 1 core, 4 GiB DRAM, 26 MHz arch_timer, e850.stage1=base/maxcpus=1/cpuidle.off=1 확인. Initramfs unpack 0.872023s, freeing initrd 0.987943s, Run /init 1.915288s, PID1 1.943204s, base 2.004117s.
- 실제 BEGIN base 2.009407s, Loading 34건/OK 34건(첨부 텍스트 직접 집계), END base: loaded=34 skipped=0 at 5.624112s, 계획 실행 3.614705s, BASE MODULE LOAD COMPLETE 5.632268s, STAGE1 MODULE LOAD COMPLETE 5.648899s. **STEP 6 BASE 실제 부팅 및 34/34 계획 모듈 적재 PASS**. 제공 로그 범위 내 loader FAIL/Oops/Kernel panic 미관찰. 전체 하드웨어 기능 PASS 아님.
- 적재 순서: exynos_chipid_v2, exynos_pmu, dss, exynos_acpm, exynos_pm_qos, snd_soc_samsung_abox_gic, shm_ipc, exynos_itmon, snd_soc_samsung_abox, pmic_class, snd_soc_aud3004x_5p, s2mpu12_mfd, s2mpu12_regulator, exynos_reboot, ect_parser, exynos_el3_mon, cmupmucal, clk_exynos, pinctrl_samsung_core, i2c_exynos5, i2c_s3c2410, exynos_cpupm, ifconn_notifier, s2mu106_mfd, s2mu106_charger, mcu_ipc, cpif, s2mu106_pmeter, s2m_muic_module, s2m_pdic_module, phy_exynos_usbdrd_super, dwc3_exynos_usb, exynos_pd, acpm_mfd_bus.
- 실제 probe/초기화 증거: chipid S5E3830 REV 0x1, DSS probe successful, ACPM IPC/ACPM probe done, ECT probe done, cmupmucal ECT version 000e/9 DVFS 도메인 테이블 출력(실제 DVFS 동작 미검증), clk_exynos Clock setup completed, GPIO hogs lt8912b_reset_n/mipi_switch_hdmi, HSI2C 138c0000 timing IPCLK 199875000 OP_CLK 400000, S3C i2c-0/1/2 adapter 등록. exynos_pd 6개 domain(pd-aud/dpu/mfcmscl/is/hsi/g3d) on/initialize 로그. ACPM MFD bus probe succeeded, S2MPU12 PMIC rev 0x1 검출 및 PMIC probe Loading end. USB PHY 135d0000 및 DWC3 13600000 비동기 probe 진행, dwc3_probe 종료, OTG init done, Binding gadget dwc3-gadget 6.126158s. 실제 UDC 목록/USB host enumeration/ACM/센서 I2C 미검증. i2c-8 로그는 ACPM MFD bus 자식 but_zones 오류와 연관되어 있으며 교수님 환경의 카메라 bus 번호를 그대로 사용하면 안 됨. 실제 sysfs adapter/DT 매핑 재확인 필요.
- 주의: unsigned module verification failure/taint(적재 거부 아님), ITMON Invalid Keep data/probe -12에도 loader OK, pinctrl sysreg_cmgp 미등록/muxed EINT IRQ 미발견, CPIF 일부 ECT table 미발견, ACPM MFD bus but_zones modalias/device creation 실패. USB PHY vdd075_usb/vdd18_usb dummy regulator, IRQ index 2 누락/SS ReWA 요청 실패(-22, 호환성상 probe 실패 반환 안 함), pmu_offset_tcxo/pmu_mask_tcxo 및 DWC3 usb-pm-qos-hsi0 누락(-22), dwc3-vbus dummy regulator. 실제 USB 연결 성공 증거 아님. 기존 TRNG/initial console/cpuidle/regulatory.db 경고 및 dummy_hcd 초기화도 관찰. BASE DTB에는 dummy_hcd.num=0 미적용.

### STEP 7-1: BASE 지속 실행 및 미사용 전원 레일 로그 확인

- 사용자 추가 로그: 25.668331s heartbeat, 31.919238s vdd_ldo32: disabling, 31.919517s vdd_ldo30: disabling, 31.919782s vmmc: disabling, 이후 35.670584/45.672871/55.675048/65.677291/75.679531/85.681706/95.683964s heartbeat. 첫 15.666021s 포함 총 9회(제공된 범위), 약 10초 주기, kernel time 95.683964s까지 생존. **STEP 7-1 지속 실행 확인 PASS**. regulator unused cleanup 가능성 높으나 실제 전압/정확한 소비자/소스 미검증. LDO32는 향후 카메라 전원, vmmc는 MMC 시험에서 확인할 항목이며 LDO30 용도는 DT/소스 확인 필요. 현 단계에서 무작정 regulator 강제 활성화/전압 수정하지 않음. 세 레일 로그 이후에도 heartbeat 유지. 다음 STEP 7-2 별도 WSL에서 최신 원본 UART 로그 경로, END base 및 heartbeat 수/최근 로그 확인 후 별도 snapshot/SHA256 및 base.plan 순서 대조. 보드 전원/Minicom 유지. 이후 USB No-Dummy DTB로 순차 검증 계획(USB PHY/전원/UDC/ACM 실제 검증), 저장장치 쓰기 금지. 보고서 6-8절, 그림 23, 표 22부터 이어감(사용자 정정), 원본 로그 snapshot 미완료.

### STEP 7-2: BASE UART 원본 및 지속 실행 확인 (2026-11-30 KST)

- 사용자 실제 WSL 화면: ~/soc-project/logs/uart/e850-uart-20261130_170338.log, -rw-r--r--, ls -lh 88K, 수정시각 Nov 30 20:44. grep -aF '[stage1-loader] END base:' 결과 5.624112s loaded=34 skipped=0. 최근 15개 [stage1] 출력 모두 System alive: STAGE1 MODULE LOAD COMPLETE, kernel time 615.800565~755.831692s. grep -acF로 해당 heartbeat 총 75회 확인. 약 10초 주기 유지, 적어도 kernel time 755.831692s(12분 35.83초)까지 실행 증거. 최초 15.666021s heartbeat부터 마지막까지 약 740초. 기존 31.919s regulator disabling 이후에도 생존. **STEP 7-2 BASE 지속 실행 및 UART 원본 확인 PASS**. 제공된 관찰 범위의 생존 검증이며 장시간 부하/모든 장치 기능 검증은 아님.
- 다음 STEP 7-3: 동일 WSL에서 원본 UART 로그의 시점별 byte length를 읽어 별도 mktemp snapshot에 복사, snapshot size/SHA256 및 END base/최근 heartbeat/heartbeat 수 확인. 원본 변경 없음. 이후 STEP 7-4 base.plan 및 실제 loader OK 목록/순서 대조, 오류 로그 정리 후 EXP-091 완료 판정 및 보고서 작성. 현재 snapshot 생성/해시 확보 및 전체 plan 순서 대조 미수행. 보드 전원/Minicom 유지, eMMC 쓰기/saveenv 없음. 보고서 6-8절, 그림 23, 표 22부터 이어감(사용자 정정).

### STEP 7-3: BASE 성공 UART Snapshot 보존 (2026-11-30 KST)

- 사용자 실제 WSL 화면: ~/soc-project/logs/uart/stage1-base-success-20261130-204638-6iMt8s.log, -rw-------, 89K, Nov 30 20:46. SHA256 347bb44229e389353ab8e6db21ab0c7d902bb176eabf92ff2ee5dda961385ad4. 이전 원본 e850-uart-20261130_170338.log에서 별도 snapshot 복사 절차 후 파일/해시 출력 확인. 실제 snapshot 원본 바이트는 로컬 WSL에 있으며 GitHub에는 증빙 메타데이터만 기록.
- Snapshot grep 결과 END base 5.624112s loaded=34 skipped=0, 최근 5개 heartbeat kernel time 825.847336/835.849462/845.851660/855.853914/865.856224s, 전체 86회. 최초 heartbeat 15.666021s부터 마지막까지 약 850.19s; kernel time 기준 마지막 14분 25.856초. 약 10초 주기, 기존 regulator disabling 이후 지속 실행 확인. **STEP 7-3 성공 UART Snapshot 보존 PASS**. 부하 안정성/전체 장치 probe 및 기능 검증은 아님.
- 다음 STEP 7-4: 기존 boot-root/etc/stage1/base.plan의 첫 필드(모듈명)와 snapshot의 [stage1-loader] OK: 모듈명 목록을 순서대로 diff, Loading/OK/FAIL 수 확인. 호스트 계획과 실제 적재 순서 일치 확인 후 EXP-091 최종 판정 및 보고서 작성. 필요 시 실제 initramfs 아카이브 내 base.plan과 호스트 파일 동일성 추가 검증. 아직 순서 대조 미수행. 기존 보드/Minicom 전원 유지, eMMC 쓰기/saveenv 없음. 다음 보고서 6-8절, 그림 23, 표 22(사용자 정정).

### STEP 7-4: BASE 모듈 계획 및 실제 적재 순서 최종 검증 (2026-12-01 KST 확인)

- 사용자 실제 WSL 화면: PLAN=~/soc-project/linux510-out-base/stage1-initramfs/boot-root/etc/stage1/base.plan, wc -l=34, 보존 UART SNAP 내 [stage1-loader] Loading 34건, OK: 34건, FAIL 0건. awk로 호스트 계획 첫 필드와 실제 OK 모듈명의 마지막 필드를 추출하고 CR 제거 후 diff -u 결과 차이 없음, BASE Module Load Order: PASS 출력. **STEP 7-4 PASS**. 호스트 계획과 실제 성공 목록의 이름/순서 일치. 아카이브 내 계획의 전체 바이트 동일성 검증과는 구분.
- **EXP-091 완료(PASS: BASE 실제 RAM Boot/34개 계획 항목 적재/순서/관찰 범위 지속 실행 및 로그 보존)**. 실제 PID1 1.943204s, loader BEGIN 2.009407s, END 5.624112s, 실행 3.614705s, loaded=34 skipped=0, STAGE1 MODULE LOAD COMPLETE 5.648899s, heartbeat 86회/마지막 865.856224s. ITMON probe -12, pinctrl/ACPM but_zones, USB dummy regulator/SS ReWA IRQ, unused regulator disabling 등 미해결 사항 유지. 모든 device probe/기능, 8-core, USB enumeration/ACM, MMC/카메라/HDMI 미검증. 영구 설치/저장장치 쓰기/saveenv 미수행. 보고서 6-8절 BASE 실험, 그림 23~25, 표 22~23; No-Dummy DTB 준비는 후속 USB 실험과 함께 설명 예정. 다음 6-9절, 그림 26, 표 24부터.
- 다음 EXP-092 Stage1 USB No-Dummy 부팅 및 ACM Shell 검증 준비: WSL read-only로 기존 kernel/Stage1 initramfs/USB No-Dummy DTB SHA256과 USB plan/기존 helper 확인, 특히 archive base/usb plan과 host 계획 동일성 및 USB 추가 계획 항목 확인. 실제 보드 재부팅 전 검증, 현재 보드 전원 상태는 추가 확인 필요. 기존 UART 115200 유지. USB 물리 UDC 목록/부팅 인자 적용/ACM host enumeration 및 shell은 후속 실측. eMMC 변경 금지.

### 보고서 간소화 및 번호 정정 (2026-12-01)

- 사용자 요청: 최종 보고서에 필수 연구 내용과 대표 증빙만 포함하고 반복 전송/CRC/환경 설정 화면과 중복 표는 생략. 세부 실험 기록은 기존 GitHub 로그와 로컬 UART 증빙에 유지.
- 6-8절 BASE 모드 구동 및 플랫폼 드라이버 검증: 그림 23 한 개(실제 BASE 적재 완료 및 heartbeat 86회/마지막 865.856224s가 확인되는 snapshot 화면), 표 없음. 모듈 34/34, 순서 일치, 적재 시간, 주요 초기화 및 미검증 사항은 본문 서술. 앞서 기록한 그림 23~25 및 표 22~23 계획을 대체. 다음 보고서 6-9절, 그림 24, 표 22(필요한 경우에만 사용). No-Dummy DTB의 기술적 변경 근거 및 실제 USB 검증은 후속 절에 서술. 실험 결과 자체 변경 없음.

### 보고서 작성 기준 재정립 (2026-12-01)

- 사용자 요청의 핵심: 단순 분량 축소가 아니라 목적→설계/구현 방법→필수 명령어→실제 실행 결과→기술적 분석을 연결하여 작성. 실험 목적을 입증하는 대표 명령어 및 실제 결과와 그림은 유지하되 반복 전송, CRC/SHA, heartbeat 횟수/가동 시간 등의 부수적 지표는 GitHub/로컬 원본 기록에 유지하고 최종 보고서에서는 필요하지 않으면 생략.
- 6-8절 BASE 실험 최종 구성: 34개 base.plan, e850.stage1=base, 실제 booti 명령어, 자동 호출 /bin/stage1-load base 및 insmod, END base loaded=34 skipped=0/BASE MODULE LOAD COMPLETE, diff 기반 계획과 실제 적재 순서 일치, ACPM/Clock/PMIC/Power Domain/I2C 초기화 및 USB/ITMON 미해결 사항. 그림 23은 실제 BASE Module Load Order: PASS 화면(34/34/0 및 순서 비교) 사용, 표 없음. 이전 heartbeat snapshot 그림 계획 대체. 다음 6-9절, 그림 24, 표 22(필요 시). 실험 결과 자체 변경 없음.

### 보고서 재현성 중심 작성 원칙 확정 (2026-12-01)

- 사용자 최종 요청: 처음 보는 독자도 개발 목적/구현 원리를 이해하고 동일한 시스템을 구축할 수 있는 기술 보고서로 작성. 필수 전제조건, 파일 경로, 실행 환경(호스트/U-Boot/타깃 구분), 핵심 구현 및 명령어, 실제 결과와 기술적 의미, 미검증 사항을 연결. 반복 전송 화면, CRC/SHA 증빙, heartbeat 수/시간 및 본문과 중복되는 그림/표는 필요하지 않으면 생략. 이전 절의 공통 절차는 참조하고 현재 절에 필요한 변경점과 재현에 필요한 핵심 명령은 제시.
- 6-8절 BASE 보고서 최종 수정: 기본 플랫폼 목적 및 base.plan 34개 의존 순서, /init→/bin/stage1-load base→insmod, 파일 위치, e850.stage1=base, loady/압축 해제/재배치/booti 명령, 실제 loaded=34 skipped=0 및 DWC3 gadget binding, 초기화 증거 및 ITMON/USB 미해결 오류. 그림 및 표 없음. 이전 그림 23 적재 순서 화면 삽입 계획을 취소. 다음 보고서 6-9절, 그림 23, 표 22(실제 필요 시에만 사용). 실험 결과 변경 없음.

## EXP-092: Stage 1 USB No-Dummy 구동 및 ACM Shell 검증 (2026-12-01 KST)

### STEP 1: USB 모듈 계획 및 초기화 스크립트 검토

- 사용자 실제 WSL boot-root/etc/stage1/usb.plan 26행 확인, EXP-091 실제 BASE 34개 적재 목록과 비교하여 공통 24개, 추가 usb_notify_layer 및 usb_notifier 2개 확인. USB 계획 순서: exynos_pmu, ect_parser, dss, exynos_acpm, exynos_el3_mon, exynos_pm_qos, cmupmucal, pinctrl_samsung_core, exynos_cpupm, ifconn_notifier, i2c_exynos5, s2mu106_mfd, s2mu106_charger, snd_soc_samsung_abox_gic, shm_ipc, exynos_itmon, snd_soc_samsung_abox, mcu_ipc, cpif, s2mu106_pmeter, s2m_muic_module, s2m_pdic_module, phy_exynos_usbdrd_super, usb_notify_layer, dwc3_exynos_usb, usb_notifier. /init의 base 선행 적재 및 stage1-load의 /proc/modules 중복 skip 로직을 전제로 BASE loaded=34 skipped=0, USB loaded=2 skipped=24, 합계 36개 적재 예상(실측 아님). 호스트 plan/실제 initramfs 내 plan 바이트 일치 여부는 다음 단계 확인.
- 사용자 실제 stage1-usb 소스: set -eu, configfs mount, UDC glob 단일 항목 조건 및 최대 약 60초 탐색, e850stage1 configfs gadget/실험용 VID 0x1d6b PID 0x0104, CDC ACM function acm.usb0 및 port_num 기반 /dev/ttyGS 포트, UDC bind, e850.vbus=1인 경우만 vbus.plan 추가 적재, 기본 별도 VBUS override 비활성, UDC configured/char device 확인 후 BusyBox setsid -c sh -i, 재실행 loop. 현재 USB helper는 dummy/physical을 직접 구별하지 않음. EXP-090 No-Dummy DTB의 dummy_hcd.num=0 진단용 우회 후보 사용 예정, 실제 파라미터 효과 및 UDC 목록 미검증. VBUS override 비활성은 별도 강제 적재를 하지 않는다는 뜻이며 전체 VBUS/전원 동작을 보장하지 않음. ACM root shell은 인증 없는 실험용이므로 신뢰된 로컬 PC에만 연결.
- **STEP 1 호스트 구성/소스 검토 PASS**. 다음 STEP 2: 기존 Image-stage0.gz, initramfs-stage1.cpio.gz, boot-stage1-usb-nodummy.dtb SHA256 재확인, gzip/cpio archive 내 init, stage1-load, stage1-usb, base.plan, usb.plan을 boot-root 파일과 바이트 비교. 이 검사가 모두 정상이라면 기존 산출물 재사용 및 115200 bps YMODEM 부팅. 실제 보드 현재 상태/재부팅/USB ACM/물리 UDC/센서/MMC 동작 미검증. eMMC 변경/saveenv 금지. 보고서 6-9절, 그림 23, 표 22(필요 시), 재현 가능한 핵심 절차 및 실제 결과 중심.

### STEP 2-1/2-2: USB 부팅 산출물 및 archive 구성 확인 (2026-12-01 KST)

- 사용자 WSL 실제 sha256sum: stage0-initramfs/Image-stage0.gz = 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc; stage1-initramfs/initramfs-stage1.cpio.gz = be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94; dt-verify/boot-stage1-usb-nodummy.dtb = 1fd24b0e8c89a3618de1f4913703cb3ba16dee3e694891d8ccb3e0566463de8a. 모두 이전 검증값 일치. **STEP 2-1 PASS**.
- gzip -dc | cpio -it | grep 실제 결과 bin/stage1-load, bin/stage1-usb, etc/stage1/base.plan, etc/stage1/usb.plan, init 존재 확인. **STEP 2-2 archive 항목 존재 확인 PASS**. 개별 내용 바이트 일치는 아직 미검증.
- 다음 STEP 2-3: 각 archive 항목을 GNU cpio -i --to-stdout으로 표준출력 추출하고 boot-root 파일과 SHA256 또는 cmp로 비교, gzip/cpio 실패 검출을 위해 pipefail 적용. 5개 항목 일치 후 실제 USB RAM boot 준비. 기존 kernel/initramfs 그대로 유지, No-Dummy DTB 크기 161392 B(0x27670), CRC32 bcfa15fb. USB 실측/재부팅 미수행. 기존 115200 bps 유지, eMMC 쓰기/saveenv 금지. 보고서 6-9절, 그림23, 표22(필요 시), 재현 가능한 핵심 절차 중심.

### STEP 2-3: Initramfs 내부 파일 바이트 일치 검증 (2026-12-01 KST)

- 사용자 실제 WSL 명령: set -euo pipefail, gzip -dc "$ARC" | cpio -i --to-stdout "$F" | cmp - "$BOOT/$F"를 init, bin/stage1-load, bin/stage1-usb, etc/stage1/base.plan, etc/stage1/usb.plan에 대해 순차 실행. 5개 모두 PASS 출력. **STEP 2-3 및 STEP 2 부팅 산출물 검증 PASS**. 기존 archive 내 5개 핵심 파일과 host boot-root의 바이트 단위 일치 확인. 기존 Kernel/Initramfs 그대로 재사용하며 USB No-Dummy DTB만 적용.
- 다음 STEP 3: 기존 BASE 성공 로그 보존 완료 상태에서 보드 전원 재인가 및 Minicom 재접속, U-Boot version/bdinfo/주요 환경변수 재확인. UART 기존 115200 bps 유지, 이전 RAM 데이터 잔존 가정 금지. 이후 별도 단계에서 No-Dummy DTB 0x8c000000(size 0x27670, CRC32 bcfa15fb), initramfs 0x8c300000(size 0x238363, CRC32 d50ea3ad), gzip kernel 0x88000000(size 0x12443fb, CRC32 53753da7) 전송 예정. 실제 USB 부팅/UDC/ACM 기능 및 전원 재인가 여부 미확인. 저장장치 쓰기/saveenv 없음. 보고서 6-9절, 그림 23, 표 22(필요 시), 재현 가능한 핵심 명령 및 기능 검증 중심.

### 영구 부팅 우선순위 변경 (2026-12-01)

- 사용자 반복 대용량 UART 전송 비용 문제 제기. 기존 NONE/BASE 및 34개 계획 적재 성공 결과 보존, EXP-092 USB 후보 호스트 검증 완료 상태에서 기존 STEP 3 이후 대용량 파일 전송은 보류. 독립적 저장장치 기반 개발 부팅 및 shell 확보를 센서 개발보다 우선하고 별도 모듈별 재부팅 최소화. USB ACM shell만으로 전원 OFF 후 UART 재전송이 없어지는 것은 아님.
- 기존 실측 EXP-003 MMC0 GPT Android 파티션, EXP-014/015 boot #15 시작 섹터 읽기 및 Android boot.img v2 헤더 확인. 표준 ESP 미확인, 기존 자동 EFI/LDFW 실패, LK 복구 미검증. U-Boot v2026.01 공식 E850-96 문서 https://docs.u-boot-project.org/en/v2026.01/board/samsung/e850-96.html 의 eMMC 부트/환경/OS 영역 구분 및 USB dltool 복구/ESP Linux 경로 참고. 96Boards 하드웨어에 microSD 슬롯 존재하나 이 보드의 U-Boot SD 읽기 지원 및 SD 부팅 미검증(공식 문서도 Boot ROM SD 부팅 미검증); 기존 eMMC U-Boot에서 SD 파일을 읽어 booti 하는 방법은 별개 후보. DIP 변경하지 않음.
- 다음 read-only U-Boot 조회 mmc list, printenv boot_targets bootcmd. 이전 실측 GPT/읽기 결과 재사용. 외부 저장매체에서 검증된 Image/DTB/initramfs 직접 로드 가능하면 먼저 선택, 아니면 복구 경로/기존 데이터 백업 및 eMMC 파티션 사용 계획 확인 후 승인된 영구 설치 진행. 임시 Shell/저장장치 접근 확보를 위한 RAM 전송이 추가로 필요할 수 있으며 횟수/성공 미확정. 새 Kernel 재빌드/전체 모듈 시험 반복을 기본 절차로 하지 않음. 현재 보드 상태/새 전송/복구/저장장치 쓰기 미확인 또는 미수행, saveenv/flash/erase/포맷 금지 유지. UART 115200 유지. 보고서 재현성 중심 및 6-9절/그림23/표22(필요 시) 유지.

### USB Shell 우선 확보 계획 재개 (2026-12-01)

- 사용자가 기존 계획 재개에 동의. EXP-092 STEP 2까지 검증한 기존 Kernel/Initramfs/USB No-Dummy DTB를 그대로 사용하여 STEP 3 U-Boot 재진입 및 주요 메모리 환경 확인부터 진행. USB ACM Shell 확보 직후 실행 중 Linux에서 MMC 모듈 적재/저장장치 읽기 검증 및 안전한 eMMC 영구 설치 준비를 우선 진행. 별도의 모드별 RAM Boot 반복은 최소화. USB 실패 또는 설치 전 재부팅 필요 시 UART 재전송 가능성은 남음. 기존 115200 bps 유지, 실제 재부팅/USB/저장장치 기능은 미검증. eMMC 쓰기/saveenv/flash/erase/포맷은 안전한 대상 및 백업/복구 절차 확인 전 금지 유지. 보고서 6-9절, 그림 23, 표 22(필요 시) 유지.

### STEP 3: USB No-Dummy 부팅 U-Boot/DRAM 환경 재확인 (2026-12-01 KST)

- 사용자 실제 version: U-Boot 2026.01-dirty (Oct 15 2026 - 18:19:33 +0900), GCC 13.3.0, GNU ld 2.42. bdinfo에서 115200 bps, 64-bit, DRAM bank0 [0x80000000,0x100000000), bank1 [0x880000000,0x900000000), 각 2 GiB, 총 4 GiB, relocaddr 0xfff06000, fdt_blob 0xfdeede10 및 IRQ/SP 0xfdeede00 확인. LMB reserved 7개 범위는 EXP-091 STEP 1-2와 동일. printenv kernel_addr_r=0x80000000, fdt_addr_r=0x8c000000, ramdisk_addr_r=0x8c300000, kernel_comp_addr_r=0x88000000 일치. **STEP 3 주요 환경 재확인 PASS**. 이번 출력에는 bootargs/fdt_high/initrd_high/loadxy_timeout 미포함, 후속 설정/조회 예정.
- 다음 STEP 4: setenv loadxy_timeout 0 (RAM만), loady 0x8c000000으로 기존 boot-stage1-usb-nodummy.dtb 전송. filesize=27670(161392 B), CRC32 bcfa15fb, fdt print /chosen bootargs에서 e850.stage1=usb dummy_hcd.num=0 확인 예정. 이후 기존 initramfs 및 압축 Kernel 재전송/무결성 확인 후 USB 부팅. 실제 USB 모드/UDC/ACM 기능 미검증. 115200 bps 유지, eMMC 쓰기/saveenv 없음. USB Shell 확보 직후 MMC 검증 및 안전한 영구 설치 준비 우선. 보고서 6-9절, 그림23/표22(필요 시).

### STEP 4: USB No-Dummy DTB RAM 전송 및 CRC32 검증 (2026-12-01 KST)

- 사용자 실제 Minicom 화면: setenv loadxy_timeout 0, printenv loadxy_timeout=0, loady 0x8c000000 at 115200 bps, Total Size 0x00027670 = 161392 Bytes, Start Addr 0x8c000000, filesize=27670, CRC32 for 8c000000 ... 8c02766f ==> bcfa15fb. 기존 EXP-090 호스트 DTB 크기/CRC32 일치. fdt addr 0x8c000000 Working FDT 설정 확인. **STEP 4 DTB 전송/CRC32 PASS**. fdt print /chosen bootargs는 화면 오른쪽에서 잘려 e850.stage1=usb dummy_hcd.num=0 끝부분의 실제 표시 미확인. Ctrl+A 후 W로 linewrap 활성화 및 재출력 확인 권장, 기존 SHA/CRC 일치로 DTB 재전송 불필요.
- 다음 STEP 5: 전체 bootargs 확인 후 loady 0x8c300000으로 기존 stage1-initramfs/initramfs-stage1.cpio.gz 전송, filesize=238363 (2327395 B), CRC32 d50ea3ad 확인. 이후 압축 Kernel 전송 및 압축 해제, USB No-Dummy 실제 부팅. 실제 dummy 초기화 제한/UDC/ACM 미검증. 115200 bps 유지, eMMC 쓰기/saveenv 없음. USB Shell 확보 직후 MMC 검증 및 안전한 영구 설치 준비 우선. 보고서 6-9절/그림23/표22(필요 시), 핵심 구현/재현 절차 및 기능 검증 중심.

### STEP 5: USB 모드 bootargs 및 Stage1 Initramfs 전송 검증 (2026-12-01 KST)

- 사용자 실제 Minicom 화면에서 줄바꿈 적용 후 fdt print /chosen bootargs의 e850.stage1=usb dummy_hcd.num=0 확인. 기존 진단 인자 유지. STEP 4의 DTB 크기 0x27670 및 CRC32 bcfa15fb와 함께 부팅 인자 확인 PASS. 실제 Kernel parameter 적용 효과는 부팅 이후 판정.
- loady 0x8c300000 at 115200 bps, Total Size 0x00238363 = 2327395 Bytes, Start Addr 0x8c300000, filesize=238363, crc32 0x8c300000 0x238363 결과 d50ea3ad 확인. 기존 Stage1 initramfs 호스트 및 BASE 실험 값과 일치. **EXP-092 STEP 5 RAM 전송 및 CRC32 PASS**.
- 다음 STEP 6-1/6-2: 기존 stage0-initramfs/Image-stage0.gz를 loady 0x88000000으로 YMODEM 전송하고 filesize=12443fb(19153915 B), CRC32 53753da7 확인. 이후 bounded unzip/ARM64 magic 및 DTB/initramfs CRC 재검증, booti는 별도 단계. 실제 USB 모드 부팅, dummy 초기화 제한, 물리 UDC/ACM 통신 미검증. 기존 115200 bps 유지, eMMC 쓰기/saveenv 없음. USB Shell 확보 직후 MMC 및 안전한 영구 설치 준비 우선. 보고서 6-9절, 그림23/표22(필요한 경우), 핵심 구현/재현 절차 및 기능 검증 중심.

### STEP 6-1/6-2: USB 모드 압축 Kernel RAM 전송 검증 (2026-12-01 KST)

- 사용자 실제 Minicom 화면: loady 0x88000000, Ready for binary (ymodem) download at 115200 bps, Total Size 0x012443fb = 19153915 Bytes, Start Addr 0x88000000, printenv filesize=12443fb, crc32 0x88000000 0x12443fb 결과 0x88000000~0x892443fa, CRC32 53753da7. 기존 EXP-089/091 및 호스트 값 일치. **STEP 6-1/6-2 압축 Kernel 전송/CRC32 PASS**. USB No-Dummy DTB 및 initramfs 이전 검증과 함께 세 파일 RAM 적재 완료. 이번 화면에서 전송 오류 미관찰.
- 다음 STEP 6-3: bounded unzip 0x88000000 0x80000000 0x03000000, filesize=2cc0944 (46926148 B), CRC32 ffaf7bbe, md.b 0x80000038 4의 ARM64 magic 41 52 4d 64 확인. USB No-Dummy DTB 0x8c000000/0x27670/CRC32 bcfa15fb 및 initramfs 0x8c300000/0x238363/CRC32 d50ea3ad 재검증. 이후 STEP 7에서 bootargs 환경 및 fdt_high/initrd_high 확인 후 실제 booti 수행. 아직 압축 해제/USB 부팅/dummy 초기화 제한/물리 UDC/ACM 통신 미검증. UART 115200 bps 유지, eMMC 쓰기/saveenv 없음. Shell 확보 직후 MMC 검증 및 안전한 영구 설치 준비 우선. 보고서 6-9절/그림23/표22(필요 시), 반복 전송 증빙 생략.

### STEP 6-3: USB 모드 Kernel 압축 해제 및 전체 RAM 산출물 검증 (2026-12-01 KST)

- 사용자 실제 Minicom 화면: unzip 0x88000000 0x80000000 0x03000000 성공, Uncompressed size 46926148 = 0x2CC0944, filesize=2cc0944, crc32 0x80000000 0x02cc0944=ffaf7bbe, md.b 0x80000038 4=41 52 4d 64. USB No-Dummy DTB crc32 0x8c000000 0x27670=bcfa15fb, initramfs crc32 0x8c300000 0x238363=d50ea3ad 재검증 일치. **STEP 6-3 PASS**. 동일 Kernel/Initramfs 및 신규 No-Dummy DTB RAM 적재 준비 완료. 기존 EXP-091와 같은 bounded unzip 범위.
- 다음 STEP 7-1: printenv bootargs 확인(기존 미정의 예상, DTB 인자 보존 목적), setenv fdt_high 0x90000000 및 setenv initrd_high 0x90000000, printenv로 확인. 값 정의 또는 불일치 시 먼저 검토. STEP 7-2 booti 0x80000000 0x8c300000:0x238363 0x8c000000 실행 예정. 실제 cmdline e850.stage1=usb dummy_hcd.num=0, dummy_hcd 범위 오류 및 물리 UDC 탐색, base loaded=34 skipped=0/usb loaded=2 skipped=24(예상), stage1-usb UDC 이름/ACM binding/Waiting 또는 FAIL 및 실제 USB host enumeration 확인. USB 장치 연결 및 Shell은 다음 실측 단계. 실패하더라도 바로 재부팅하지 않고 UART 로그 보존 및 원인 분석. 115200 bps 유지, 기존 eMMC 쓰기/saveenv 없음. Shell 확보 직후 MMC 및 안전한 영구 설치 준비 우선. 보고서 6-9절, 그림23/표22(필요 시), 핵심 구현/재현 절차 중심.

### STEP 7: USB No-Dummy 실제 부팅 및 물리 ACM Gadget Binding (2026-12-01 KST)

- 사용자 제공 UART 텍스트(977줄, 마지막 46.177528s) 직접 분석. 실제 booti 0x80000000 0x8c300000:0x238363 0x8c000000, ramdisk 0x8fdc7000~end 0x8ffff363, DTB 0x8fd9c000~end 0x8fdc666f 재배치 OK, 이전 RAM 상한 이내/비중첩. 환경 설정 명령 자체는 제출 범위에 없음. Kernel 5.10.157-g3b6b9ca51034-dirty, maxcpus=1, cpuidle.off=1, e850.stage1=usb dummy_hcd.num=0 실제 kernel cmdline 확인. PID1 1.868200s, Boot mode usb 1.930345s. 1.302756s Number of emulated UDC must be in range of 1...32 (의도한 -EINVAL 초기화 경로), dummy_hcd.0 host controller 로그 없음. 단일 물리 UDC 선택과 함께 진단용 Dummy 초기화 제한 목표 달성.
- 실제 BASE END 5.549508s loaded=34 skipped=0, USB END 5.974002s loaded=2 skipped=24, USB 추가 usb_notify_layer 및 usb_notifier OK, 전체 Loading/OK 각각 36건, loader FAIL 0건(첨부 파일 직접 집계). USB MODULE LOAD COMPLETE 5.987745s. 기존 ITMON probe -12, pinctrl, regulator/SS ReWA 등 경고 재현; USB notifier의 redriver GPIO invalid/-2 경고 추가, otg_notify 등록 및 notifier probe 로그 확인. 전체 장치 기능 성공은 아님.
- 실제 stage1-usb UDC: 13600000.dwc3 6.021881s, ACM gadget bound: /dev/ttyGS0 6.095420s, VBUS override disabled 6.113662s. DWC3 pullup current_dr_role=255, runtime suspend, PHY isolation/LDO off 및 이후 OTG init done 6.225548s, Binding gadget dwc3-gadget 6.257724s. **STEP 7 Linux USB RAM Boot/36개 모듈 적재/Dummy 초기화 제한/물리 ACM Gadget Binding PASS**. UDC state=not attached 6.145269/16.162324/26.167517/36.172564/46.177528s, ACM shell ready 미출력. host enumeration/실제 Shell 통신은 미검증. vdd_ldo32/vdd_ldo30/vmmc disabling 재현. 제공 범위 내 panic/Oops 및 loader FAIL 미관찰.
- 다음 STEP 8-1: 보드 전원/기존 1.8V UART/Minicom 유지. WinLink 공식 하드웨어 매뉴얼 J1 Micro USB Type B device port, SW1 HOST_SEL mux 확인(본문 조회; PDF 스크린샷 조회 실패), 기존 Type A host port 및 UART 어댑터와 구분. 별도 Windows PowerShell에서 Get-PnpDevice -PresentOnly로 USB VID_1D6B&PID_0104 및 Ports 클래스 확인, 데이터 지원 USB 케이블을 실제 USB device 포트에 연결/필요 시 재연결하고 UART UDC state 변화/Windows 신규 장치 확인. 현재 케이블 연결/스위치 상태 미확인, DIP 스위치 임의 변경 또는 전원 차단 금지. 교수님 docs/E85096-LINUX510-BOOT.md에서 S2MU106 PDIC 부재로 VBUS 이벤트 미전달 및 e850-vbus.ko 우회 기록 확인. 현재 not attached의 원인은 미확정(케이블/포트/mux/VBUS 역할 전환 가능), 우선 물리 연결 실측. VBUS override 강제 실행/재부팅은 아직 하지 않음. MMC 시험은 Shell 확보 후 진행. eMMC 쓰기/saveenv 없음. 보고서 6-9절, 그림23, 표22(필요 시).

### STEP 8-1/8-2: Windows USB 장치 인식 초기 확인 (2026-12-01 KST)

- 사용자 관리자 Windows PowerShell 5.1 실제 화면: Get-PnpDevice -PresentOnly | Where-Object {$_.InstanceId -like '*VID_1D6B&PID_0104*'} 결과 없음. Get-PnpDevice -PresentOnly -Class Ports 결과 OK Ports 통신 포트(COM1), InstanceId ACPI\PNP...만 표시. 예상 Stage1 ACM VID/PID 및 신규 COM 포트 확인 실패(이 조회 시점 기준). COM1은 기존 PC의 ACPI 통신 포트로 Stage1 ACM 증거가 아님. Windows에서 USB enumeration 자체가 실패했는지, 미연결/unknown USB 장치 등인지 아직 미확정. 기존 UART 어댑터는 WSL 전달 상태일 수 있으므로 COM 목록으로 UART 연결 실패를 단정하지 않음.
- 실제 STEP 7 물리 UDC/ACM binding PASS 유지. 현재 USB 데이터 케이블의 별도 Device/OTG 포트 연결 여부 및 새 UART 로그는 미제공. 다음: 기존 보드 전원/UART/Minicom 그대로 유지, 별도 USB 데이터 케이블의 실제 Device 포트 연결 및 필요 시 재연결, Windows usbipd list 및 Get-PnpDevice -PresentOnly -Class USB 출력과 최신 stage1-usb UDC 상태 확인. DIP/전원/기존 UART 변경 및 임의 강제 전원 제어 금지. 동일 not attached 및 장치 미검출 지속 시 교수님 기록의 VBUS event 미전달 가능성 검토. 기존 e850-vbus 모듈은 이미 준비했지만 현재 e850.vbus=1 미설정이며 대화형 shell 미확보로 실행 중 적재 불가; 재부팅 필요 여부는 실제 연결 확인 후 결정. eMMC 쓰기/saveenv 없음. 보고서 6-9절/그림23/표22 필요 시, 문제 해결 및 재현 가능한 핵심 절차 중심.

### STEP 8-3: Windows USB Descriptor 요청 실패 장치 관찰 (2026-12-01 KST)

- 사용자 Windows 관리자 PowerShell 실제 usbipd list: BUSID 1-1 VID:PID 0000:0002 알 수 없는 USB 장치(장치 설명자 요청 실패), Not shared; 1-12 0403:6001 USB Serial Converter Attached(기존 UART 유지). 나머지 HID 장치 1-3/1-4. Persisted Exynos3830 LK Bootloader는 과거 공유 기록이며 현재 연결 장치 증거 아님. Get-PnpDevice -PresentOnly -Class USB에서도 해당 unknown USB 장치 Error 확인. 예상 Stage1 ACM 1d6b:0104 미검출. Windows native enumeration 확인이 우선이며 실패 장치를 WSL에 attach하지 않음.
- **STEP 8-3: USB descriptor failure 장치 관찰**, 해당 장치가 E850-96인지 아직 미확정. 다음 STEP 8-4: 보드 전원/기존 UART/Minicom 및 1-12 유지, 별도 E850 USB Device 데이터 케이블의 PC 측만 분리하고 usbipd list, 재연결 후 usbipd list 및 최신 UART stage1-usb 상태 확인. 1-1 사라짐/재등장 여부(버스 ID 변경 가능) 및 UDC 상태 변화로 보드 관련 여부 구분. 다른 장치이면 올바른 Device 포트/데이터 케이블 확인. 보드 장치로 확인되고 descriptor 오류/UDC not attached 지속 시 검증된 대체 데이터 케이블/직결 USB 포트 시험 후 VBUS 이벤트 문제 검토. 기존 VBUS override disabled, 실행 중 shell 미확보, 재부팅/강제 VBUS/스위치 변경/저장장치 쓰기 미수행. 보고서 6-9절, 그림23/표22 필요 시, 재현 가능한 핵심 절차 중심.

### STEP 8-4: USB 케이블 분리/재연결 비교 및 VBUS 원인 후보 (2026-12-01 KST)

- 사용자 정정: 첫 usbipd list는 별도 USB 데이터 케이블 분리 후, 두 번째는 재연결 후. 두 출력 모두 BUSID 1-1 0000:0002 unknown USB descriptor request failed(Not shared), 1-12 0403:6001 UART Attached 및 HID 장치 동일. E850 Stage1 1d6b:0104 미검출, 1-1은 분리 상태에서도 존재하므로 E850 관련 오류일 가능성 낮아졌으나 장치 정체/Windows 목록 갱신 시점은 미확정. 사용자 Minicom에서 UDC state=not attached 약 10초마다 반복 확인. **STEP 8-4 연결 상태 미변화 관찰, USB ACM enumeration 미성공**. Windows native USB enumeration 문제를 WSL attach로 해결하지 않음.
- 교수님 upstream modules/e850-vbus/e850-vbus.c 및 docs/E85096-LINUX510-BOOT.md 7.16 직접 확인. E850-96에서 reference ERD3830의 S2MU106 PDIC 경로 부재로 VBUS event 미전달, current_dr_role=255/runtime suspend 사례 기록. e850-vbus가 dwc3_exynos_vbus_event(dev,true)를 호출하고 최신 upstream은 OTG gadget pointer를 최대 5초 대기함(우리 실제 빌드 소스와 동일 버전인지 재확인 필요). EXP-092 실제 current_dr_role=255, PHY isolation/LDO off, VBUS override disabled, not attached와 정합성 높음. 현재 보드 원인 확정/override 실측 성공은 아님.
- 다음: 보드 전원 및 UART 유지, 올바른 USB Device 포트와 검증된 데이터 케이블/다른 PC 직결 USB 포트로 한 차례 물리 연결 확인. WSL host에서 vbus.plan 및 boot-root e850-vbus 모듈/실제 archive와 로컬 소스 확인을 병행할 수 있음. 상태 동일 시 e850.vbus=1 별도 DTB 및 module/OTG 준비 조건을 검토하여 VBUS override 시험 결정. 현재 /init은 helper 대기 중이며 UART는 로그 전용, ACM shell 미확보로 현 세션에서 직접 insmod 실행할 제어 경로 미확인. 재부팅/대용량 UART 재전송은 최소화하되 필요 가능성 명시, 이전 RAM 잔존 가정 금지. 물리 전원/스위치 임의 변경 및 eMMC 쓰기/saveenv 금지. MMC는 Shell 확보 직후 진행. 보고서 6-9절, 그림23/표22 필요 시.

### STEP 8-5: VBUS 적재 계획 및 모듈 존재 확인 (2026-12-01 KST)

- 사용자 실제 WSL boot-root/etc/stage1/vbus.plan 전체 출력: 25개 항목, 마지막 e850_vbus /lib/modules/5.10.157-g3b6b9ca51034-dirty/extra/e850-vbus.ko. 앞 24개는 EXP-092 STEP 7 실제 BASE/USB 적재 성공 목록에 포함. find boot-root/lib/modules -iname '*vbus*.ko'에서 위 파일 존재 확인. **STEP 8-5 호스트 계획/모듈 존재 확인 PASS**. 기존 USB helper는 e850.vbus=1일 때 Gadget bind 후 vbus.plan을 실행하므로 해당 조건 적용 시 VBUS loaded=1 skipped=24, 총 37개 모듈 예상(아직 실제 적재 미수행).
- 다음 STEP 8-6: 로컬 실제 빌드 소스 linux510-out-base/ext-e850-vbus/e850-vbus.c 확인(특히 DWC3 OTG gadget 준비 대기와 dwc3_exynos_vbus_event 호출), boot-root의 module modinfo vermagic/depends 확인, 기존 archive의 vbus.plan 및 e850-vbus.ko를 호스트 파일과 cmp. 기존 EXP-092 kernel/initramfs 및 DTB 보존. 검증 후 e850.vbus=1 추가 별도 DTB 후보 생성, 재부팅 방법/기존 RAM 재사용 가능성은 안전하게 별도 검토. RAM 잔존 가정 금지. 케이블 교체/다른 PC 포트 결과는 아직 미제공. 현재 대화형 shell 없으므로 실행 중 직접 모듈 적재 방법 미확인. VBUS 이벤트는 소프트웨어 통지로 실제 전원/물리 연결 검증 대체 불가. 강제 VBUS/재부팅/eMMC 쓰기/saveenv 미수행. 보고서 6-9절, 그림23/표22 필요 시, 재현성 중심.

### STEP 8-6: VBUS 실제 빌드 소스 및 archive 구성 확인 (2026-12-01 KST)

- 사용자 실제 linux510-out-base/ext-e850-vbus/e850-vbus.c 출력 확인: samsung,exynos-dwusb compatible node 및 platform_device 탐색, dev_get_drvdata/READ_ONCE(exynos->dotg)/READ_ONCE(dotg->otg.gadget)로 최대 5000 ms(10 ms 간격) 대기 후 dwc3_exynos_vbus_event(&pdev->dev,true), 결과 로그 및 오류 시 put_device. upstream 검토 소스와 해당 초기화 로직 일치. 주의: 5초 경과 시 준비 여부를 재검사하여 실패 반환하지 않고 이벤트를 호출함. 기존 EXP-092에서 OTG init done 6.225548s 및 Binding gadget 6.257724s(ACM configfs bind 6.095420s 이후) 확인했으므로 기존 모듈 재사용 후보로 유지하되 실제 VBUS 초기화 순서/결과 검증 필요. VBUS event는 소프트웨어 연결 통지이며 물리 전압 인가 명령이나 실제 케이블 연결 증거 아님.
- 사용자 modinfo vermagic=5.10.157-g3b6b9ca51034-dirty SMP preempt mod_unload modversions aarch64, depends=dwc3-exynos-usb 확인. 이전 실제 USB 부팅에서 의존 모듈 적재 성공. gzip/cpio 목록에 etc/stage1/vbus.plan 및 lib/modules/5.10.157-g3b6b9ca51034-dirty/extra/e850-vbus.ko 존재. **STEP 8-6 소스/metadata/아카이브 항목 확인 PASS**. 실제 모듈 적재 및 USB 통신은 미검증, archive 항목 내용 일치는 다음 검사에서 판정.
- 다음 STEP 8-7: gzip/cpio --to-stdout/cmp로 vbus.plan 및 e850-vbus.ko 바이트 일치 확인, 기존 boot-stage1-usb-nodummy.dtb 복사본에 e850.vbus=1만 추가한 boot-stage1-usb-vbus.dtb 별도 생성(원본 및 기존 성공 산출물 유지, 덮어쓰기 금지), readback/정렬 DTS diff/CRC32/SHA256 검증. 기존 kernel/initramfs 재빌드 불필요. 현재 세션 UART는 로그 전용, ACM shell 미확보로 직접 VBUS 모듈 적재 불가. 재부팅 및 UART 재전송 필요 가능성 있으며 검증된 부팅 경로 외 임의 저장장치 쓰기 금지. 케이블 교체/다른 PC 포트 결과 미제공. 현재 전원 유지, VBUS 강제 실행/재부팅/eMMC 쓰기/saveenv 미수행. 보고서 6-9절, 그림23/표22 필요 시, 재현 가능한 핵심 절차 중심.

### STEP 8-7-1/8-7-2: VBUS archive 내용 및 원본 DTB 검증 (2026-12-01 KST)

- 사용자 WSL 실제 set -euo pipefail 적용 gzip/cpio --to-stdout/cmp 결과 etc/stage1/vbus.plan 및 lib/modules/5.10.157-g3b6b9ca51034-dirty/extra/e850-vbus.ko 모두 PASS. 실제 부팅 archive와 boot-root의 두 파일 바이트 동일성 확인. STEP 8-7-1 PASS.
- 사용자 sha256sum boot-stage1-usb-nodummy.dtb = 1fd24b0e8c89a3618de1f4913703cb3ba16dee3e694891d8ccb3e0566463de8a, 기존 EXP-090 값 일치. STEP 8-7-2 PASS. 기존 Kernel/initramfs 그대로 재사용 가능.
- 다음 STEP 8-8: 동일 디렉터리 임시 복사본에서 /chosen/bootargs에 e850.vbus=1 추가, ln -T로 기존 파일 덮어쓰기 없이 boot-stage1-usb-vbus.dtb 별도 생성, fdtget 및 정렬 DTS diff로 bootargs-only 변경 확인, 신규 크기/CRC32/SHA256과 원본 SHA256 확인. 실제 VBUS 이벤트/ACM enumeration/shell 미검증. 기존 세션에 대화형 shell 없음, 추가 부팅 필요 가능성 높음. 기존 RAM 잔존 가정 금지. 보드 전원/UART 115200 유지, eMMC 쓰기/saveenv 금지. 케이블 교체 및 다른 PC 포트 시험 결과 미제공. 보고서 6-9절, 그림23/표22 필요 시, 재현 가능한 핵심 구현 및 실제 기능 결과 중심.

### STEP 8-8: VBUS 활성화 DTB 생성 및 무결성 검증 (2026-12-01 KST)

- 사용자 실제 WSL에서 기존 boot-stage1-usb-nodummy.dtb의 임시 복사본에 e850.vbus=1을 추가하고 ln -T로 boot-stage1-usb-vbus.dtb 별도 생성, VBUS DTB Generation: PASS. fdtget에서 기존 진단 인자 및 e850.stage1=usb dummy_hcd.num=0 e850.vbus=1 확인. dtc -q -s 정렬 DTS diff에서 /chosen/bootargs 한 속성만 변경, 나머지 논리적 정의 및 기존 initrd-start/end 유지. 기존 원본 USB DTB SHA256 9fc27716af924c0cd10ba4da8ffd5f3ca18963d72273a91e0b55de4d9c72c964 및 No-Dummy DTB SHA256 1fd24b0e8c89a3618de1f4913703cb3ba16dee3e694891d8ccb3e0566463de8a 그대로 유지.
- 신규 boot-stage1-usb-vbus.dtb: 161404 B(0x2767c), CRC32 47615ab0, SHA256 48dfea16376723a32f18f6cb7b6556c962294aec551675b6f40436645b1fef08, 권한 0600, 이전 No-Dummy DTB보다 +12 B. **STEP 8-8 호스트 생성/검증 PASS**. 기존 kernel/initramfs 재사용. 기존 USB 실험에서 36개 모듈/물리 UDC/ACM binding 성공, VBUS override 미적용 및 host enumeration 실패. VBUS 이벤트 전달 및 USB ACM 통신 실제 성공 미검증.
- 다음 STEP 9: 현재 USB 실패/부분 성공 UART 로그 원본을 별도 snapshot으로 보존 후 기존 U-Boot 재진입 및 DRAM/주소 확인. 검증된 115200 bps YMODEM 경로 유지, 신규 VBUS DTB 0x8c000000/0x2767c/CRC32 47615ab0, 기존 initramfs 및 압축 kernel 전송/압축 해제/CRC 후 동일 booti. 현재 UART는 로그 전용/ACM shell 없음, 재부팅 없이 모듈 적재할 검증된 경로 없음. 추가 RAM 전송 필요하며 마지막 전송 보장 불가. 기존 RAM 잔존 가정 금지. 실제 VBUS 적용 시 loaded=1 skipped=24 예상, e850-vbus 반환값/OTG gadget 준비 및 UDC configured/Windows enumeration/양방향 shell 확인. 별도 Device 데이터 케이블 연결 및 기존 UART 유지. eMMC 쓰기/saveenv 금지. Shell 확보 직후 MMC 검증 및 영구 설치 준비. 보고서 6-9절/그림23/표22 필요 시, 핵심 구현 및 재현성 중심.

### STEP 9-2: VBUS 부팅 재시험 U-Boot 재진입 (2026-12-01 KST)

- 사용자 실제 UART 출력: U-Boot 2026.01-dirty (Oct 15 2026 - 18:19:33 +0900), WinLink E850-96, MMC mmc@12100000:0, default environment(bad CRC), LDFW 파일 미발견(-2), EFI Boot Manager 실패(-14), No USB controllers found 등 기존 부팅 증상 재현. U-Boot 프롬프트 진입 성공. bdinfo DRAM bank0 [0x80000000,0x100000000), bank1 [0x880000000,0x900000000), 총 4 GiB, LMB reserved 7개 동일, 115200 bps, relocaddr 0xfff06000/fdt_blob 0xfdeede10. **STEP 9-2 U-Boot/DRAM 확인 PASS**. STEP 9-1 snapshot 보존 실행 출력은 사용자 미제공이므로 완료 미확인; 이전 USB UART 원본은 재부팅 전후 별도 확인 필요. 현재 세션 bootargs/fdt_high/initrd_high 및 주요 환경 변수 조회는 미제공.
- 반복 전송 대기 및 상호 확인을 줄이기 위해 기존 검증된 주소에서 VBUS DTB(0x8c000000, size 0x2767c, CRC32 47615ab0), initramfs(0x8c300000, size 0x238363, CRC32 d50ea3ad), gzip kernel(0x88000000, size 0x12443fb, CRC32 53753da7) 순차 loady 및 각 수신 크기/CRC32 검사, DTB bootargs e850.stage1=usb dummy_hcd.num=0 e850.vbus=1 확인. 일치하는 경우에만 다음 전송 진행. 세 전송 결과를 함께 제출 가능. 아직 이번 전송/압축 해제/booti/VBUS/ACM 검증 미수행. 기존 115200 bps 유지, eMMC 쓰기/saveenv 없음. Shell 확보 직후 MMC 읽기 검증 및 영구 설치 준비 우선. 보고서 6-9절, 그림23/표22(필요 시), 핵심 절차와 실제 기능 결과 중심.

### STEP 9-3: VBUS 재시험 부팅 파일 전송 및 중복 Echo 관찰 (2026-12-01 KST)

- 사용자 Minicom 화면에서 fdt print /chosen bootargs 결과 e850.stage1=usb dummy_hcd.num=0 e850.vbus=1 확인. 화면 상단 FDT_ERR_NOTFOUND 및 명령 문자열 중복 표시 관찰, 이후 정상 출력 확인. 원인 local echo 가능성 있으나 미확정. Minicom Ctrl+A E로 local echo OFF 여부 확인 및 직접 입력 권장. 화면에 신규 VBUS DTB 전송 크기/CRC32 원문 미포함, 사용자 전체 전송 완료 보고는 있으나 DTB CRC32 실측 재확인 필요.
- Initramfs loady 0x8c300000/115200 bps, Total Size 0x238363=2327395 B, filesize=238363, CRC32 d50ea3ad 일치. 압축 Kernel loady 0x88000000/115200 bps, Total Size 0x12443fb=19153915 B, filesize=12443fb, CRC32 53753da7 일치. **STEP 9-3 Initramfs/압축 Kernel 전송 및 CRC32 PASS**, VBUS DTB 부팅 인자 확인 PASS, DTB CRC32는 보류. 기존 UART 전송 결과와 일치하여 재전송 불필요(추가 무결성 검사 일치 조건).
- 다음 STEP 9-4: Local Echo/실제 명령 입력 상태 확인, bounded unzip 0x88000000 0x80000000 0x03000000, raw size 0x02cc0944/CRC32 ffaf7bbe/ARM64 magic 41 52 4d 64, VBUS DTB 0x8c000000 size 0x2767c CRC32 47615ab0 및 initramfs 0x8c300000 size 0x238363 CRC32 d50ea3ad 확인. 모든 값 일치 및 bootargs 환경 미정의/fdt_high/initrd_high=0x90000000 확인 후 동일 booti 가능. 하나라도 불일치하면 중단 및 원인 확인. 실제 VBUS/ACM 미검증. 보드 전원/115200 bps 유지, eMMC 쓰기/saveenv 없음. 보고서 6-9절/그림23/표22(필요 시).

### STEP 9-4/9-5: VBUS 활성화 실제 부팅 및 USB CONFIGURED (2026-12-01 KST)

- 사용자 제출 UART 텍스트 1003줄(UTF-8 기준 81657 bytes)을 직접 읽어 분석. Starting kernel부터 기록되며 이번 압축 해제/최종 CRC/booti/재배치 및 U-Boot 환경 설정 명령의 실제 출력은 제출 범위에 없어 개별 실측 확인 보류. Linux 5.10.157-g3b6b9ca51034-dirty, 실제 kernel cmdline maxcpus=1 cpuidle.off=1 e850.stage1=usb dummy_hcd.num=0 e850.vbus=1 확인. dummy 초기화 제한 메시지 1.302880s, PID1 1.868434s, Boot mode usb 1.931756s. BASE END 5.551234s loaded=34 skipped=0, USB END 5.975809s loaded=2 skipped=24, VBUS END 6.302633s loaded=1 skipped=24. 직접 집계 Loading 37/OK 37/FAIL 0, 제공 범위 내 Kernel panic/Oops 없음.
- 실제 물리 UDC 13600000.dwc3 6.040219s, ACM gadget bound /dev/ttyGS0 6.105895s, BEGIN vbus 6.124444s, OTG init done 6.215581s, Binding gadget dwc3-gadget 6.243294s, Loading e850_vbus 6.268640s. e850-vbus: VBUS on for 13600000.usb after 0 ms: 0 at 6.280638s, Turn on gadget 6.288475s, OK e850_vbus 6.296879s. 순서상 OTG gadget 준비 이후 모듈 적재 확인, 이번 대기 timeout 발생 없음. 이후 runtime resume/PHY LDO on/__dwc3_gadget_start 완료, USB_STATE=CONNECTED 6.621727s, USB_STATE=CONFIGURED 7.280302s, ACM shell ready /dev/ttyGS0 16.360845s, retry_configuration already configuration done 27.819516s. 이전 No-Dummy 단독 부팅 not attached와 달리 VBUS 이벤트 활성화 후 target USB configuration 성공. **STEP 9-5 VBUS 이벤트/물리 USB Gadget/host configuration/ACM Shell 준비 PASS**. 실제 PC COM/VID PID 조회 및 양방향 명령 실행은 미수행. 아직 EXP-092 최종 Shell 통신 완료 판정하지 않음.
- 기존 ITMON probe -12, USB dummy regulator/IRQ/redriver 경고, 서명 및 out-of-tree module taint, vdd_ldo32/vdd_ldo30/vmmc disabling 재현. 전체 하드웨어 기능/장시간 부하/전원 관리 검증 아님. eMMC 영구 설치/자동 부팅/저장장치 쓰기 미수행. 현재 전원 및 UART 유지 필수, 추가 RAM 전송 불필요한 상태에서 PC Shell 확보 우선.
- 다음 STEP 10-1: 별도 Windows PowerShell usbipd list 및 Get-PnpDevice -PresentOnly -Class Ports로 실제 1d6b:0104/신규 COM 장치 식별. 기존 FTDI 0403:6001(이전 BUSID 1-12) UART는 분리/재공유 금지. PC native COM 또는 별도 USB ACM만 WSL에 전달하여 새 세션에서 ttyACM 확인 후 id/uname -a/cat /proc/cmdline/모듈 상태 읽기 검증. 호스트 명령과 타깃 명령 구분. 인증 없는 실험용 root shell은 신뢰된 로컬 PC에만 연결. Shell 확보 직후 MMC 읽기 및 기존 저장장치 안전성 검토, eMMC 쓰기/saveenv 금지 유지. STEP 9-1 이전 novbus snapshot 결과 미제공. 보고서 6-9절, 그림23/표22 필요 시, USB 문제 해결/핵심 명령/실제 통신 결과 중심.

### STEP 10-1: Windows USB ACM 장치 인식 성공 (2026-12-01 KST)

- 사용자 실제 Windows 관리자 PowerShell 화면: usbipd list Connected에서 BUSID 1-11, VID:PID 1d6b:0104, USB 직렬 장치(COM12), Not shared 확인. Get-PnpDevice -PresentOnly -Class Ports에서 USB 직렬 장치(COM12) Status OK. 기존 UART BUSID 1-12, 0403:6001 USB Serial Converter Attached 유지. 기존 1-1은 현재 33fa:0001 BARROT Bluetooth Adapter로 정상 표시(이전 unknown 0000:0002의 동일 물리 장치 여부는 단정하지 않음). Persisted Exynos3830 LK Bootloader는 현재 연결 증거 아님.
- **STEP 10-1 Windows USB enumeration 및 CDC ACM COM 포트 인식 PASS**. 이전 STEP 9-5의 VBUS on 반환 0, USB_STATE=CONFIGURED 및 ACM shell ready에 대응하는 호스트 측 실측 증거 확보. 아직 실제 양방향 Shell 명령 송수신 미검증.
- 다음 STEP 10-2: 기존 UART/Minicom 및 보드 전원 유지, WSL attach로 추가 USB 재연결을 유발하지 않고 Windows PowerShell 5.1의 System.IO.Ports.SerialPort로 현재 COM12 직접 열기(DTR/RTS true, 115200 8N1은 ACM line coding 설정이며 기존 물리 UART 속도 변경 아님). CR로 echo E850_ACM_OK; id; uname -a; tty 전송 후 ReadExisting으로 실제 target root/ARM64/kernel/tty 확인. 명령 echo만으로 PASS 판단하지 않음. 포트 열기/응답 실패 시 오류 및 UART 상태 확인, 현재 세션 재부팅 금지. 현재 USB Shell은 무인증 실험용 root이므로 신뢰된 개발 PC에서만 사용. 이후 실제 interactive 접속 방법 확정 및 MMC 모듈/저장장치 읽기 검증, 안전한 eMMC 영구 설치 준비 우선. 저장장치 쓰기/saveenv/flash 미수행. 보고서 6-9절, 그림23/표22 필요 시에만, 재현 가능한 핵심 명령 및 실측 결과 중심.

### STEP 10-2: Windows COM12를 통한 실제 USB ACM Shell 명령어 송수신 (2026-12-01 KST)

- 사용자 실제 Windows 관리자 PowerShell 화면: 기존 COM12 객체 IsOpen=False 조회 후 System.IO.Ports.SerialPort('COM12',115200,'None',8,'One') 생성, DtrEnable=True, RtsEnable=True, Open() 실행. Write("\x60recho E850_ACM_OK; id; uname -a; tty\x60r") 및 ReadExisting() 결과 BusyBox v1.30.1 (Ubuntu 1:1.30.1-7ubuntu3.1) ash banner, / # prompt, E850_ACM_OK, uid=0 gid=0, Linux (none) 5.10.157-g3b6b9ca51034-dirty #2 SMP PREEMPT Fri Nov 27 15:02:46 KST 2026 aarch64 GNU/Linux, /dev/ttyGS0 및 후속 / # prompt 확인. 실제 shell 명령 응답과 타깃 장치/커널 확인. 이전 여러 줄 붙여넣기 문제는 한 줄씩 실행하여 해결, 정확한 원인 미확정. PowerShell prompt 끝 [28;5R 표시는 terminal cursor position report 계열 제어 문자열 가능성, 실제 출력 오류 또는 Linux 실패 증거 아님.
- **EXP-092 STEP 10-2 및 전체 실험 PASS: USB No-Dummy + VBUS 적용 RAM Boot, 37개 모듈 적재(34+2+1), 물리 DWC3 UDC 13600000.dwc3/ACM ttyGS0, USB configured, Windows 1d6b:0104 COM12, 실제 양방향 root shell 확보**. VBUS 미적용 not attached와 적용 configured 결과 대조 및 교수님 e850-vbus.ko 적용 근거 확보. 여전히 maxcpus=1, ITMON/PHY/IRQ/regulator 등의 경고 및 전체 하드웨어 기능 미검증. 인증 없는 실험용 root shell이므로 신뢰된 로컬 PC 전용. 기존 UART/Minicom은 진단 로그용으로 유지. eMMC 영구 설치/자동 부팅 미수행. STEP 9-1 이전 novbus snapshot 여부 및 STEP 9-4 실제 U-Boot 압축 해제/CRC/booti 출력은 미제공, 별도 원본 UART 로그로 확인 가능. 현재 실제 보드 재부팅 및 추가 UART 전송 불필요.
- 다음 EXP-093: 현재 열린 Windows COM12 SerialPort 객체를 통해 target /etc/stage1/mmc.plan, /proc/partitions, /proc/mounts를 읽기 전용 조회. 기존 계획 및 자동 probe 영향 검토 후 /bin/stage1-load mmc 실행 여부 결정. 기존 GPT/저장장치 보존, 실제 MMC 인식/읽기 확인 및 안전한 백업/복구 경로 검토 후 영구 설치 계획 진행. 임의 mmc write/format/flash/saveenv 금지. 보드 전원 및 기존 UART 유지, COM12 재개방/WSL attach 불필요. 보고서 6-9절 USB 연결 및 VBUS 문제 해결/재현 가능한 핵심 절차/실제 shell 응답 중심, 그림/표 없이 본문 및 코드/로그로 작성 가능. 다음 6-10절, 그림23, 표22(필요할 경우).

## EXP-093: Linux MMC/eMMC Bring-up 및 영구 설치 준비 (2026-12-01 KST)

### STEP 1: MMC 모듈 계획 및 적재 전 저장장치 상태 확인

- 사용자 실제 Windows COM12 SerialPort Write/ReadExisting을 통한 타깃 BusyBox shell 명령 수행: cat /etc/stage1/mmc.plan, cat /proc/partitions; cat /proc/mounts. 계획 14개 항목 중 기존 BASE와 공통 9개(exynos_pmu, ect_parser, dss, exynos_acpm, exynos_el3_mon, exynos_pm_qos, cmupmucal, pinctrl_samsung_core, exynos_cpupm), 신규 cqhci, dw_mmc_exynos_fmp, dw_mmc, dw_mmc_pltfm, dw_mmc_exynos 순서 5개 확인. 이전 37개 적재 상태 기준 MMC loaded=5 skipped=9, 총 42개 예상(미실측).
- /proc/partitions는 ram0~ram15 각 8192 blocks만 표시, mmcblk 장치 없음. /proc/mounts는 rootfs/proc/sysfs/devtmpfs/configfs만 표시, eMMC 파일시스템 마운트 없음. **STEP 1 적재 전 기준 상태 및 계획 조회 PASS**. 기존 U-Boot MMC0 GPT 열람/boot header 읽기와 Linux MMC 인식은 별개. 교수님 upstream docs/E85096-LINUX510-BOOT.md에서 MMC 모듈 기반 eMMC 정상 인식 기록 및 별도 후속 실험에서 간헐 CQHCI cmd error -110 사례 확인. 현재 학생 보드의 해당 오류는 관찰되지 않았음. 이전 vmmc disabling 로그가 있으므로 실제 MMC probe 결과/전원 경고 확인 필요.
- 다음 STEP 2: 현재 Windows PowerShell COM12 열린 객체를 이용해 /bin/stage1-load mmc 실행 및 shell 반환코드 출력, 기존 UART의 loader 로그 확인. 모듈 적재는 하드웨어 초기화를 수행하며 단순 조회가 아니지만 명시적인 eMMC 데이터 쓰기/마운트/포맷은 수행하지 않음. 반환 및 UART 로그 정상 확인 후 /proc/partitions, /proc/mounts, /dev/mmc* 조회. 적재 성공과 eMMC 카드/파티션 인식 및 실제 읽기 성공을 구분. 오류/정지 시 무조건 재실행/리셋하지 않고 로그 분석. 기존 보드 전원/115200 UART/COM12 유지, 추가 RAM 전송 불필요. 저장장치 백업/복구 및 설치 대상 확정 전 eMMC 쓰기/포맷/flash/saveenv 금지. 보고서 6-10절, 그림23, 표22(필요 시), 핵심 재현 절차 및 실측 중심.

### STEP 2: MMC 모듈 적재 및 eMMC 장치 최초 인식 (2026-12-01 KST)

- 사용자 실제 Windows COM12 PowerShell 화면: /bin/stage1-load mmc; echo MMC_LOAD_RC=$? 실행 결과 MMC_LOAD_RC=0 및 / # prompt 반환. USB ACM을 통해 재부팅 없이 MMC 모듈 적재 계획 실행 성공. 개별 loader END mmc/loaded/skipped 로그 및 실제 /proc/modules 전체 목록은 아직 미제공, 기존 예상 loaded=5 skipped=9/총 42개를 실측 수치로 확정하지 않음.
- 실제 /proc/partitions에서 ram0~ram15 외 major179 minor0 #blocks=61071360 mmcblk0 신규 확인(약 58.2 GiB). ls -l /dev/mmc*에서 /dev/mmcblk0 (179,0), /dev/mmcblk0boot0 (179,8), /dev/mmcblk0boot1 (179,16), /dev/mmcblk0rpmb (238,0) 확인. **MMC loader 반환 성공 및 eMMC 블록 장치 인식 PASS**. 개별 mmcblk0p* 파티션은 이번 화면에 없음. EXP-003의 U-Boot GPT 파티션 14개와 비교하여 Linux partition scanning 결과/지연/오류 또는 GPT parser 설정 확인 필요. 아직 eMMC 데이터 읽기/파티션 인식/마운트/쓰기/영구 설치는 미검증. eMMC boot0/boot1/RPMB는 별도 보호 대상으로 유지.
- 다음 STEP 3: 현재 COM12에서 /proc/partitions 재조회, /sys/block/mmcblk0/size 및 queue/logical_block_size 확인, dmesg의 mmc/cqhci/GPT/partition/I/O error/timeout 관련 로그 조회(실제 loader/probe 및 읽기 오류 확인). WSL 호스트 기존 .config에서 CONFIG_EFI_PARTITION/CONFIG_PARTITION_ADVANCED/CONFIG_MSDOS_PARTITION 확인. 원인 확정 전 임의 rescan/모듈 재적재/파티션 재작성/강제 전원 조작 금지. 현재 화면에는 MMC 초기화 UART 로그가 미제공. 기존 115200 UART/COM12/보드 전원 유지. eMMC 데이터 쓰기/포맷/flash/saveenv 금지. 보고서 6-10절, 그림23/표22 필요 시, 재현성 중심.

### STEP 3-1: eMMC sector 0 읽기 실패 및 CQE recovery 확인 (2026-12-01 KST)

- 사용자 실제 COM12 PowerShell shell /proc/partitions 재조회: ram0~ram15, mmcblk0 61071360 KiB만 존재, mmcblk0p* 여전히 미등록. dmesg MMC 관련 마지막 50행에서 dwmmc_exynos 12100000.dwmmc0 register/status dump, cmd index 44, CMD0 logging 44/ARG 00080000, mmc0: running CQE recovery 2984.018262s, bus speed recovery 390380/49968750/199875000 Hz, blk_update_request I/O error dev mmcblk0 sector 0 op READ 2984.075510s, Buffer I/O error logical block 0 2984.087518s, mmcblk0: unable to read partition table 2984.096878s 확인. 이후 / # prompt 유지. **STEP 3-1 eMMC 데이터 읽기 및 partition scan FAIL**, MMC loader 및 card/block device 인식은 이전 PASS 유지. CQE 오류 이전 최초 원인 로그는 tail 범위에서 제외되어 미확인. GPT parser 부재만으로 설명할 수 없는 sector 0 read failure. 이전 U-Boot GPT/boot header 읽기 성공 근거와 비교하여 Linux MMC/CQE 데이터 경로 우선 검토, 실제 매체/전원/타이밍/DMA 문제 가능성 배제하지 않음. 사용자 host .config 결과 미제공.
- 교수님 docs/E85096-LINUX510-BOOT.md에서 별도 LK 기반 실험의 CQHCI cmd error -110 및 partition scan 실패, 재부팅 후 정상화 기록(1746~1748행), 다른 CQHCI Oops 사례(1575행) 재확인. 학생 보드 이번 최초 error IRQ/errno 미확인, 동일 원인 단정 및 재부팅 해법 그대로 적용 금지.
- 다음 STEP 3-2: 별도 WSL에서 최신 UART 원본 로그의 stage1-loader END mmc, cqhci/error IRQ/timeout/CQE recovery/mmcblk0/I/O error 등 요약 추출(레지스터 덤프 제외), 기존 .config EFI_PARTITION/PARTITION_ADVANCED 및 MMC CQHCI 설정, 실제 vendor dw_mmc/host.c/debugfs.c 등의 CQE capability 및 런타임 제어 가능성 소스 조회. 현재 USB shell/보드 전원 유지. 최초 CQE 오류 및 안전한 CQE 우회 경로 확인 전 재시도/재적재/강제 rescan/재부팅/저장장치 쓰기/포맷/saveenv 금지. CQE를 비활성화할 수 있다면 기존 세션 내 안전한 방법을 우선 검토하되 지원 여부 미확인. 보고서 6-10절, 그림23, 표22 필요 시, 원인 및 해결 과정 중심.

### STEP 3-2: GPT 지원 및 CQE capability 제어 소스 확인 (2026-12-01 KST)

- 사용자 실제 WSL .config: CONFIG_PARTITION_ADVANCED not set, CONFIG_MSDOS_PARTITION=y, CONFIG_EFI_PARTITION=y, CONFIG_MMC_DW=m, CONFIG_MMC_DW_DEBUG=m, CONFIG_MMC_DW_PLTFM=m, CONFIG_MMC_DW_EXYNOS=m, CONFIG_MMC_DW_EXYNOS_FMP=y, CONFIG_MMC_CQHCI=m. GPT 지원 존재 확인. sector 0 READ 실패는 GPT parser 미구성으로 설명되지 않음.
- 최신 UART grep/tail 40행에서 CQHCI raw dump, TERRI=0x0000882c, response index 0x0d/arg 0x00000900, running CQE recovery 2984.018262s 및 sector0 READ I/O error/Buffer I/O error/unable to read partition table 재확인. 최초 CQHCI error IRQ/errno 및 loader END는 tail에서 제외되어 미확인. raw register 값의 의미는 현 vendor 소스 대조 전 단정하지 않음.
- 사용자 vendor drivers/mmc/host/dw_mmc.c 4098 MMC_CAP2_CQE 분기, 4552 pdata->caps2 |= MMC_CAP2_CQE, 4554~4555 disable-cqe-dcmd 부재 시 MMC_CAP2_CQE_DCMD 추가 확인. CQE 활성화의 외부 조건은 grep에 표시되지 않아 주변 문맥 필요. disable-cqe-dcmd는 DCMD 제한이지 CQE 전체 disable 근거 아님. drivers/mmc/core/debugfs.c 234 debugfs_create_x32("caps2", S_IRUSR, root, &host->caps2), 읽기 전용 노출 확인. 현재 검증된 runtime disable 경로 없음. **STEP 3-2 GPT config/소스 조회 PASS**, 실제 eMMC 읽기 및 파티션 인식 FAIL 유지, CQE 근본 원인 미확정.
- 다음 STEP 3-3: WSL vendor dw_mmc.c 4535~4570(필요시 추가 문맥)에서 CQE enable 조건 확인, module_param 및 MMC core cmdq sysfs 관련 코드 확인. UART 원본은 tail raw dump 대신 error IRQ/cmd error/data error/timeout/END mmc 등 좁은 필터로 최초 오류 확보. 기존 COM12/전원 유지. 런타임 안전 제어 가능성 확인 전 unbind/rmmod/rescan/레지스터 변경/재부팅 금지. 안전한 runtime 방법이 없으면 원본 보존 및 최소 DTB 또는 모듈 변경 후보 검토, 실제 적용 경로 별도 확인. eMMC 데이터 쓰기/포맷/saveenv 금지. 보고서 6-10절, 그림23/표22 필요 시, 핵심 재현 절차 및 실제 결과 중심.

### STEP 3-3: support-cmdq 활성화 조건 및 최초 CQHCI 오류 확인 (2026-12-01 KST)

- 사용자 실제 vendor dw_mmc.c 4535~4570행에서 of_find_property(np,"support-cmdq",NULL)가 참인 경우 pdata->caps2 |= MMC_CAP2_CQE 및 host->has_cqe=true, disable-cqe-dcmd 속성이 없을 때 MMC_CAP2_CQE_DCMD 추가 확인. 해당 경로는 속성 존재 검사이므로 값을 0으로 변경해도 제거 효과가 보장되지 않음. support-cmdq 부재가 이 코드 경로에서 CQE 설정을 방지하는 후보이며 다른 capability 설정 경로 존재 여부 및 실제 DT 속성 확인 필요. 사용자 module_param grep에서 dw_mmc/dw_mmc-exynos 결과 없음, cqhci.c 경로는 존재하지 않아 CQHCI 자체 파라미터 조사 미완료. mmc/core/mmc.c 804/863 cmdq_en 노출 및 1866~1891 host MMC_CAP2_CQE/card cmdq_support에 따른 mmc_cmdq_enable 코드 확인. 해당 sysfs 속성의 쓰기 가능 여부는 아직 미확인(이전 debugfs caps2는 읽기 전용). 검증된 runtime CQE disable 수단 없음.
- 사용자 UART 핵심 grep 실측: END mmc loaded=5 skipped=9 at 2974.936645s, 따라서 이전 BASE/USB/VBUS 37개와 합산한 42개 계획 항목 적재 성공. 최초 cqhci error IRQ status 0x00000000 cmd error -110 data error 0 TERRI 0x0000882c at 2975.025011s. 오류 총 6회(2975.025011/2976.530983/2978.035628/2979.561025/2981.067121/2982.571596s), CQE recovery 6회 후 2984.096878s unable to read partition table. -110은 ETIMEDOUT. **STEP 3-3 소스/오류 및 실제 적재 수 확인 PASS**, eMMC sector 0 읽기/partition scan FAIL 유지. CQE 전송 경로에서 명령 timeout은 확인했으나 근본 원인 및 CQE 비활성화 효과 미검증.
- 다음 STEP 3-4: 현재 COM12 shell에서 실제 MMC 플랫폼 DT 노드 support-cmdq 존재/driver symlink/MMC 관련 모듈 및 의존 refcount/마운트 상태 읽기 확인. WSL에서 vendor MMC remove/module_exit 경로 및 실제 CQHCI 소스 위치 확인. 가능하면 원본 Kernel/Initramfs 보존 상태에서 별도 MMC core 모듈에 명시적 CQE disable 진단 옵션을 구현/동일 빌드 ABI 검증하고, 안전한 module unload/rebind 및 USB 파일 전달 지원이 확인되는 경우에만 현재 RAM 세션에서 교체 시험. 또는 별도 DTB에서 support-cmdq 속성 제거하여 검증하는 대안. 안전한 교체 경로는 미확인, 다른 CQE capability 설정 경로도 확인 필요. 무작정 rmmod/unbind/sysfs cmdq 쓰기/devmem/rescan/재부팅 및 eMMC 쓰기/포맷/flash/saveenv 금지 유지. 보드 전원/COM12/UART 유지. 보고서 6-10절, 그림23/표22 필요 시, 원인/해결/핵심 명령 및 실제 결과 중심.

### STEP 3-4: 실제 MMC DT 속성 및 모듈 제거 경로 확인 (2026-12-01 KST)

- 사용자 실제 COM12 /proc/modules: dw_mmc_exynos refcount 0, dw_mmc_pltfm refcount 1(dw_mmc_exynos), dw_mmc refcount 2(dw_mmc_exynos,dw_mmc_pltfm), dw_mmc_exynos_fmp refcount 2(dw_mmc_exynos,dw_mmc), cqhci refcount 1(dw_mmc), 모두 Live. /proc/mounts rootfs/proc/sysfs/devtmpfs/configfs만, eMMC 마운트 없음. /sys/bus/platform/devices/12100000.dwmmc0/of_node/support-cmdq 실제 존재, 권한 0444/크기 0인 boolean DT 속성 확인. 이전 소스의 CQE enable 조건과 실제 DT 일치. 모듈 refcount 0 및 미마운트는 제거 가능성을 검토하는 근거이나 안전한 제거를 보장하지 않음.
- 사용자 vendor 소스에서 dw_mmc.c 4974 dw_mci_remove, 5004 export, 5134 module_exit; dw_mmc-exynos.c 1553~1559 remove→dw_mci_pltfm_remove, 1571 callback; dw_mmc-pltfm.c 87~94 remove→dw_mci_remove 확인. CQHCI 소스 실제 cqhci-core.c 및 cqhci-crypto.c 위치 확인. **STEP 3-4 읽기 전용 조회 PASS**. 제거 함수 내부 자원 정리/CQE teardown/현재 pending I/O/다른 CQE 설정 경로는 미확인. eMMC 읽기 FAIL 상태 유지.
- 다음 STEP 3-5: vendor remove 함수 본문 및 CQE capability 설정 경로, live MMC inflight/cmdq_en, BusyBox base64/sha256sum/rmmod 지원을 확인. 별도 .config OF_DYNAMIC/OF_OVERLAY 및 Module.symvers of_remove_property 심볼 조회로 소규모 live DT 변경 후보도 검토(미검증, 무작정 적용 금지). 기존 Kernel/Initramfs/모듈 보존. 안전한 제거 확인 후 최소 수정 모듈 또는 검증된 DT 속성 변경으로 재탐색하는 후보 중 선정. 실제 module unload/unbind/DT 변경/재부팅/쓰기 미수행. 기존 UART 및 COM12/전원 유지. 저장장치 쓰기/포맷/flash/saveenv 금지. 보고서 6-10절, 그림23, 표22 필요 시, 재현 가능한 핵심 구현 및 실제 결과 중심.

### STEP 3-5: MMC 제거 함수 본문 및 런타임 변경 후보 확인 (2026-12-01 KST)

- 사용자 WSL 실제 dw_mmc.c 4974~5005: dw_mci_remove에서 slot cleanup, RINTSTS/INTMASK, CLKENA/CLKSRC MMIO, sto_timer 삭제, card_workqueue/sd_card_det_workqueue/pm_workqueue destroy, QoS 제거, DMA exit, reset assert, CIU/BIU clock disable. dw_mmc-exynos.c 1553~1563: pm_runtime_disable, pm_runtime_set_suspended, pm_runtime_put_noidle 후 dw_mci_pltfm_remove; pltfm remove에서 dw_mci_remove 호출. 특히 runtime suspend 상태의 MMIO 접근 및 공용 pm_workqueue 제거 영향, cleanup_slot 내부 MMC/CQE teardown 미확인으로 refcount 0만으로 안전한 unbind/rmmod를 단정하지 않음.
- 사용자 CQE grep에서 dw_mmc.c의 support-cmdq(4551~4555)가 host->has_cqe 및 caps2 설정하는 경로 확인, 다른 조회 위치는 사용/검사 분기. 조회 범위 내 추가 설정 경로 없음(전체 트리 보장 아님). .config grep: CONFIG_OF_OVERLAY not set, CONFIG_OF_DYNAMIC 줄은 출력되지 않음(미설정 여부를 별도 확인하지 않음). Module.symvers of_remove_property CRC 0x312ea74a, vmlinux EXPORT_SYMBOL_GPL 확인. live DT 변경의 API 후보이나 실제 구현/지원 및 안전성 미검증.
- 사용자 실제 COM12 /sys/block/mmcblk0/inflight=0 0, 현재 순간 읽기/쓰기 in-flight 없음. BusyBox applet 조회 dd/rmmod/sha256sum 존재, base64 미출력. **STEP 3-5 조회 PASS**, eMMC 데이터 읽기/partition scan FAIL 유지. 파일 전송 대안으로 shell printf의 octal escape 기반 소규모 binary 재구성 및 SHA256 검증 후보.
- 다음 STEP 3-6: 실제 vendor drivers/of/base.c of_remove_property 및 내부 함수 문맥, dw_mci_cleanup_slot/pm_workqueue/runtime PM 관련 경로, COM12에서 MMC platform runtime_status/control/driver 및 mmc_host 목록 확인. printf binary test는 파이프 SHA256으로만 시행(저장장치 쓰기 없음). 기존 드라이버를 보존하며 DT의 support-cmdq만 제거하는 소형 GPL 보조 모듈을 우선 검토(안전한 unbind/rebind 및 API 지원 확인 조건), 불가 시 별도 dw_mmc 모듈 수정/검증 또는 별도 DTB 부팅. 현재 실제 DT 변경/모듈 제거/재초기화 미수행, CQE 비활성화 효과 및 실제 읽기 복구 미검증. 보드 전원/COM12/UART 유지, eMMC 쓰기/포맷/flash/saveenv/임의 unbind/rmmod 금지. 보고서 6-10절, 그림23, 표22(필요 시), 핵심 구현/재현 및 결과 중심.

### STEP 3-6: OF 속성 제거 API 및 바이너리 전달 기초 검증 (2026-12-01 KST)

- 사용자 실제 vendor drivers/of/base.c 1827~1878: __of_remove_property는 property 연결 목록에서 대상 속성을 제외하여 np->deadprops로 이동(기존 포인터 수명 보존), of_remove_property는 of_mutex/devtree_lock으로 보호 후 sysfs 속성 제거 및 OF_RECONFIG_REMOVE_PROPERTY 통지, EXPORT_SYMBOL_GPL. 이전 Module.symvers의 export와 실제 구현 일치. 현재 live DT 적용 자체는 미수행.
- dw_mci_cleanup_slot 4135~4141: mmc_remove_host, host->slot=NULL, mmc_free_host. pm_workqueue는 dw_mmc.c 84행 static 공용 포인터, probe 4870 생성, 실패/제거 4943/4990 destroy; 다른 bound MMC controller 및 runtime PM 영향 확인 필요. Exynos runtime resume wrapper 및 suspend/resume callback 확인. 사용자 실제 platform 12100000.dwmmc0 runtime_status=active, power/control=auto, driver symlink dwmmc_exynos. 이전 inflight=0 0/미마운트/refcount 및 현재 active는 재초기화 후보 근거이나 vendor remove 안전성 보장은 아님.
- 사용자 Windows COM12 shell 및 WSL printf '\000\001\177\200\377' | sha256sum 결과 모두 0150a92bb1212cd00516b65fde0704614760000963874fcbb11eaa734ee87809. **STEP 3-6 API/소스 및 5바이트 octal binary 재구성 PASS**. 실제 파일 전체 전송 및 insmod는 아직 미수행. eMMC sector0 READ FAIL 유지.
- 다음 STEP 4-1: 동일 Android Clang r450784e/기존 linux510-out-base Module.symvers 및 config를 사용하여 별도 ext-e850-mmc-nocqe 디렉터리에 소형 GPL 외부 모듈 제작. 플랫폼 bus의 12100000.dwmmc0만 대상으로 device_lock 하에 driver 분리 여부 확인, of_node 및 support-cmdq 존재 확인 후 of_remove_property 호출, 실제 제거 여부/반환값 로그. bound 상태에서는 -EBUSY 반환하도록 방어. module exit에서 DT 복원하지 않음(재부팅 시 원본 DTB로 복원, 복구용 원본 DTB 유지). 기존 MMC 모듈/Kernel/Image/initramfs/DTB 원본 변경 없음. ABI/depends/size 및 compact stripped 모듈 확인 후 USB ACM octal 방식으로 RAM에 전송, 파일 SHA256 일치 검증. 실제 MMC unbind/rebind는 다음 단계에서 단일 bound host/no mount/no inflight/PM active 조건 재확인 및 위험 검토 후 적용. 아직 실제 제거/재초기화/읽기 복구 미검증. eMMC 쓰기/포맷/flash/saveenv 금지, 보드 전원/COM12/UART 유지. 보고서 6-10절, 그림23, 표22 필요 시.

### STEP 4-1: CQE 비활성화 외부 모듈 소스 작성 (2026-12-01 KST)

- 사용자 실제 WSL에서 linux510-out-base/ext-e850-mmc-nocqe/e850-mmc-nocqe.c 작성. 긴 heredoc 붙여넣기 잘림 문제를 5개 구간의 cat > 및 cat >>로 해결. 최종 cat 출력에서 include 5개, match_mmc, bus_find_device(platform_bus_type, 12100000.dwmmc0), device_lock, bound driver -EBUSY guard, of_node 및 support-cmdq 확인, of_remove_property, device_unlock/put_device, result 로그, module_init/exit, GPL license 및 description 모두 확인. **STEP 4-1 소스 작성 PASS**(사용자 출력 육안 대조), 실제 컴파일/링크/ABI/파일 전송/insmod 미검증. 보조 모듈 제거 시 DT 속성 자동 복원 없음. 재부팅 시 기존 DTB로 복원.
- 다음 STEP 4-2: 기존 Android Clang r450784e 및 linux510-out-base의 기존 빌드 설정/Module.symvers 활용, linux510-vendor에서 make O=... M=... ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ modules 실행. modinfo 및 ls -lh 결과 확인 후 별도 stripped 모듈 생성, USB ACM RAM 전송/검증 진행. 현재 보드 전원/COM12/UART 유지, 실제 unbind/DT 수정/재부팅/eMMC 쓰기 금지. 기존 Kernel/Initramfs/DTB/MMC 모듈 유지. 보고서 6-10절, 그림23/표22 필요 시.

### STEP 4-2: e850-mmc-nocqe 외부 모듈 빌드 성공 (2026-12-01 KST)

- 사용자 실제 WSL make O=linux510-out-base M=ext-e850-mmc-nocqe ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ modules 출력에서 CC/LTO/MODPOST/CC mod.o/LD .ko 완료, 오류 없이 셸 복귀. modinfo license GPL, description E850-96 MMC CQE diagnostic helper, name e850_mmc_nocqe, depends 빈 문자열, vermagic 5.10.157-g3b6b9ca51034-dirty SMP preempt mod_unload modversions aarch64 확인. ls -lh 249K, Dec 1 17:23. **STEP 4-2 외부 모듈 빌드 PASS**, vermagic 일치 및 선언된 추가 모듈 의존성 없음 확인. 실제 런타임 심볼 로딩/insmod/DT 변경은 미검증.
- 다음 STEP 4-3: 원본 .ko 보존, llvm-strip --strip-debug -o e850-mmc-nocqe.ram.ko로 전송용 사본 작성, modinfo/ls 결과 확인 및 /mnt/c/Users/Public/에 복사. STEP 4-4: 현재 열린 COM12 SerialPort의 ReadLine/timeout 기반 명령 완료 응답(E850_RC=0) 확인과 128B 단위 octal printf append로 /tmp/e850-mmc-nocqe.ko를 RAM rootfs에 전송. 기존 대상 파일 존재 시 noclobber로 중단, 중간 오류 시 추가 전송 중단, Windows Get-FileHash와 target sha256sum 비교. 파일 전체 전달 및 일치 여부는 아직 미검증. 실제 MMC unbind/helper insmod/rebind는 전송 검증 이후 별도 수행. 기존 보드 전원/COM12/UART 유지, 재부팅/eMMC 쓰기/포맷/flash/saveenv 금지. 보고서 6-10절, 그림23/표22 필요 시.

### STEP 4-3/4-4: CQE 보조 모듈 USB ACM RAM 전송 검증 (2026-12-01 KST)

- 사용자 실제 Windows PowerShell에서 C:\Users\Public\e850-mmc-nocqe.ram.ko ReadAllBytes 길이 11672 B 확인. COM12 기존 SerialPort ReadTimeout=15000/NewLine=LF, Send-E850 함수로 각 target shell command 후 E850_RC=0 확인. mkdir -p /tmp, noclobber로 /tmp/e850-mmc-nocqe.ko 생성, 128B 단위 octal printf append loop 오류 없이 완료. Windows Get-FileHash와 target sha256sum의 SHA256 87f439443b48e3c3a6dd5920a8b4dcdf47340ad63d0be1726f5cafc86e3d9ef4 일치. **STEP 4-3 전송용 파일 확보 및 STEP 4-4 전체 모듈 RAM 전송 PASS**. WSL llvm-strip 실행 출력/strip 후 modinfo는 별도 미제공, 원본 모듈 빌드/metadata는 이전 단계 실측. USB ACM 기반 binary 전달 실측 성공, eMMC 기록 없이 RAM rootfs에 파일 확보. 아직 runtime insmod 및 실제 DT 변경 미수행.
- 다음 STEP 5-1: MMC host 단일 여부(공용 pm_workqueue), eMMC mount/inflight 없는 조건 및 runtime PM 상태 재확인. 현재 COM12 Send-E850로 guard 실행, 단일 mmc0 조건 및 no MMC mount/inflight 확인 후 해당 장치 power/control=on 설정으로 runtime autosuspend 제한 및 active 확인. 조건 모두 만족할 때만 platform driver dwmmc_exynos의 12100000.dwmmc0 unbind 요청 및 반환코드/driver symlink/host 상태 확인. vendor remove 구현의 위험성 때문에 정지/timeout/error 시 중복 실행/강제 제거/재부팅 금지, 기존 UART 로그 확인. 다음 STEP 5-2 helper insmod 및 DT property 제거 검증, STEP 5-3 rebind/read-only GPT 인식 검증은 unbind 성공 확인 이후 별도. 기존 Kernel/Initramfs/DTB/MMC 모듈 원본 유지, eMMC write/format/flash/saveenv 미수행. 보드 전원/UART/COM12 유지. 보고서 6-10절, 그림23/표22 필요 시.

### STEP 5-1-1: 단일 MMC Host 안전 조건 검사 중단 (2026-12-01 KST)

- 사용자 실제 Windows COM12 Send-E850 'set -- /sys/class/mmc_host/mmc*; [ "$#" -eq 1 ] && [ "$1" = /sys/class/mmc_host/mmc0 ]' 실행 결과 E850_RC=1 및 PowerShell throw. USB ACM 명령/응답은 정상, 단일 mmc0 Host 안전 조건 불충족으로 분리 단계 중단. 실제 Host 개수/이름은 아직 미확인이며 복수 Host 존재를 단정하지 않음. 이후 power/control 변경 및 unbind/insmod/rebind 실행 결과 미제공; 실행하지 않도록 안내. 기존 eMMC 읽기 FAIL 상태와 전송 완료된 RAM helper 유지.
- 다음 STEP 5-1-2: COM12로 ls -l /sys/class/mmc_host/ 및 ls -l /sys/bus/platform/drivers/dwmmc_exynos/ 조회, 각 Host의 platform controller 매핑 및 실제 bound controller 수 확인. 이전 소스상 static pm_workqueue가 probe 시 생성되고 remove 시 destroy되므로 복수 controller가 같은 core를 사용하는 경우 단일 unbind가 다른 controller에 영향을 줄 위험 검토. 안전 조건을 무시하거나 강제 제거하지 않음. 현재 원본 Kernel/DTB/Initramfs/MMC 모듈 및 USB shell/보드 전원 유지, eMMC 쓰기/포맷/flash/saveenv/재부팅 금지. 보고서 6-10절, 그림23/표22 필요 시.

### STEP 5-1-2: 복수 MMC Host 확인 및 live unbind 보류 (2026-12-01 KST)

- 사용자 실제 Windows COM12 ls -l /sys/class/mmc_host/: mmc0 -> ../../devices/platform/12100000.dwmmc0/mmc_host/mmc0, mmc1 -> ../../devices/platform/13500000.dwmmc2/mmc_host/mmc1. /sys/bus/platform/drivers/dwmmc_exynos/에서 12100000.dwmmc0 및 13500000.dwmmc2 두 장치 bound, module dw_mmc_exynos, bind/unbind 파일 존재 확인. mmc0는 기존 eMMC 실측, mmc1의 연결 매체 종류 미확인. **STEP 5-1-2 Host 구성 조회 PASS; 기존 단일 Host guard 불충족 및 live unbind 경로 보류**. dw_mmc.c의 static pm_workqueue가 각 probe에서 생성되고 remove에서 destroy되는 구조 때문에 한 Controller 제거 시 타 Controller의 queue 사용 영향 및 순차 제거 시 중복 해제 위험. 해당 위험은 소스 기반 추론이며 실제 크래시는 미발생/미시험. 안전 guard를 우회하지 않음. 현재 helper 11672 B RAM 전송 PASS 상태 유지, 실제 DT 제거/모듈 분리/재연결 미수행. eMMC sector0 읽기 및 GPT scan FAIL 유지.
- 이후 방향: 원본 boot-stage1-usb-vbus.dtb를 보존하고 실제 12100000.dwmmc0 OF 노드의 support-cmdq 속성만 제거한 별도 진단 DTB 생성. Kernel/Image/initramfs 전체 재빌드 불필요. 현재 COM12 shell로 readlink -f /sys/bus/platform/devices/12100000.dwmmc0/of_node를 조회하여 정확한 DT 경로 확보. WSL 기존 .config의 CONFIG_KEXEC/CONFIG_KEXEC_FILE/CONFIG_KEXEC_CORE 등 조회로 실행 중 Linux에서 RAM 재부팅 후보 가능성 판단(지원/툴/플랫폼 재초기화 성공 미검증). 기존 U-Boot의 외부 microSD 파일 읽기/부팅 미검증이므로 대체 전송 경로를 확인하기 전 현재 세션 종료 금지. 가능한 빠른 부팅 경로가 없다면 검증된 UART RAM boot 재사용을 최후 수단으로 검토, CQE 비활성화 후 실제 읽기 및 GPT scan 성공 여부는 미검증. 기존 보드 전원/COM12/UART 및 eMMC 데이터 유지, unbind/rmmod/helper insmod/재부팅/eMMC 쓰기/포맷/flash/saveenv 금지. 보고서 6-10절, 그림23/표22 필요 시.

### STEP 5-2: KEXEC 미지원 및 eMMC OF 경로 확정 (2026-12-01 KST)

- 사용자 WSL 기존 linux510-out-base/.config에서 CONFIG_KEXEC, CONFIG_KEXEC_FILE, CONFIG_CRASH_DUMP 모두 not set 확인. 현재 실행 중인 Kernel에서 kexec 재부팅 경로 사용 불가. Windows COM12 readlink -f /sys/bus/platform/devices/12100000.dwmmc0/of_node 결과 /sys/firmware/devicetree/base/dwmmc0@12100000. 수정할 FDT 경로 /dwmmc0@12100000 확정. **STEP 5-2 조회 PASS**, 대체 kexec 경로 불가. 이전 복수 MMC Host 및 공유 workqueue 위험에 따라 live unbind/helper 적용 보류 유지. 보조 모듈은 빌드 및 전송 성공했으나 실제 적용하지 않음.
- 다음 STEP 5-3: WSL dt-verify/boot-stage1-usb-vbus.dtb의 별도 사본 boot-stage1-usb-vbus-nocqe.dtb 생성, fdtput -d로 /dwmmc0@12100000 support-cmdq 속성만 제거. 정렬 DTS diff와 bootargs 확인, 원본 유지. Kernel 및 initramfs 기존 산출물 그대로 사용. U-Boot v2026.01 공식 문서는 Boot ROM SD 부팅 미검증으로 명시, 기존 eMMC U-Boot에서 외부 SD 파일을 읽는 경로는 별개이나 현 보드에서 미검증. 기존 사용자 U-Boot repo README의 upstream v2026.01 및 IDENT_STRING만 수정한 빌드 근거에 따라 WSL ~/soc-project/u-boot/u-boot.dtb의 13500000 MMC controller status 및 .config 파일 읽기 지원 확인(원본 로컬 위치는 README 기준, 실제 존재 여부 미확인). microSD/리더 보유 여부 확인 후 가능하면 외부 매체 경로 선택; 불가 시 기존 검증된 UART RAM boot를 최후 수단으로 사용. 기존 USB shell과 보드 전원 유지, 현재 eMMC 읽기/파티션 인식 FAIL. 아직 새 DTB 생성/재부팅/전송 및 CQE 우회 효과 미검증. eMMC 쓰기/포맷/flash/saveenv/DIP 변경 금지. 보고서 6-10절, 그림23/표22 필요 시.

### STEP 5-3: No-CQE DTB 생성 및 단일 속성 변경 검증 (2026-12-01 KST)

- 사용자 실제 WSL linux510-out-base/dt-verify에서 원본 boot-stage1-usb-vbus.dtb를 별도 boot-stage1-usb-vbus-nocqe.dtb로 복사 후 fdtput -d로 /dwmmc0@12100000 support-cmdq 제거. dtc -q -s -I dtb -O dts 비교 결과 support-cmdq 한 줄만 제거됨. 새 DTB의 /chosen bootargs에서 maxcpus=1, console=ram, keep_bootcon, earlycon=exynos4210,mmio32,0x13820000, cpuidle.off=1, panic=0, clocksource=arch_sys_counter, clk_ignore_unused, printk.devkmsg=on, loglevel=8, firmware_class.path=/lib/firmware, rdinit=/init, e850.stage1=usb, dummy_hcd.num=0, e850.vbus=1 확인. **STEP 5-3 생성 및 변경 범위 검증 PASS**, 실제 새 DTB 부팅/적용 미수행.

### STEP 5-4: U-Boot MMC 구성 및 vendor CQE 초기화 경로 검증 (2026-12-01 KST)

- 사용자 실제 u-boot/u-boot.dtb 검색: alias mmc0=/soc@0/mmc@12100000. 해당 노드와 Linux /dwmmc0@12100000은 base 0x12100000, main resource 0x2000, IRQ 0x1c4, 8-bit bus, FIFO depth 0x40, non-removable, HS200/HS400/enhanced strobe 및 CIU divider 3 설정 일치. U-Boot DTB 검색 범위에서는 0x13500000 MMC/SD controller 노드 없음. 실제 SD 파일 읽기 가능 여부는 U-Boot config 및 지원 경로 미확인으로 단정하지 않음. Linux의 추가 cqhci_mem 0x12108000/0x200, support-cmdq, mmc-inline-crypt, enable-ulp-mode, card-init-hwacg-ctrl 확인. compatible/clock-names/timing cell 형식은 상이하여 U-Boot 설정값을 Linux에 그대로 복사하지 않음.
- 사용자 실제 vendor dw_mmc.c 4551~4556 support-cmdq 존재 검사에 의한 pdata->caps2 MMC_CAP2_CQE/DCMD 설정 및 host->has_cqe=true, 3781~3782 mmc->caps2 |= host->pdata->caps2, 4097~4112 CONFIG_MMC_CQHCI 및 mmc->caps2 & MMC_CAP2_CQE 조건의 cqhci_pltfm_init()/cqhci_init(), 성공 시 CMDQ host enabled!!! 로그 확인. cqhci-core.c 1286~1303 cqhci_pltfm_init 내 cqhci_mem 검색 및 MMIO 매핑 경로 확인. 검색한 dw_mmc 계열 소스 및 core/host.c에서 추가 CQE capability 설정 경로 미발견(전체 트리의 부재를 증명하지 않음). 기존 .config CONFIG_MMC_CQHCI=m 확인. **STEP 5-4 소스 및 구성 조회 PASS**. support-cmdq만 제거하면 확인된 CQE 초기화 경로가 우회될 것으로 예상, runtime 검증 필요. cqhci_mem/다른 DT 속성/커널 설정은 변경하지 않음.

### STEP 5-5: 기존 RAM 부팅 산출물 및 대체 부팅 경로 조사 (2026-12-01 KST)

- 사용자 실제 ls: arch/arm64/boot/Image 45M, stage1-initramfs/initramfs-stage1.cpio.gz 2.3M, dt-verify/boot-stage1-usb-vbus.dtb 및 boot-stage1-usb-vbus-nocqe.dtb 각 158K 확인. 기존 stage1 archive/script 검증 및 UART 부팅 성공 기록에 대한 shell history 확인. history 1674에서 stage0-initramfs/Image-stage0.gz를 이전 boot 산출물 확인에 사용한 흔적, 1611에서 booti/Loading Ramdisk/Loading Device Tree/Starting kernel 및 Stage 1 NONE 성공 UART snapshot 추출 이력 확인. 실제 전송 Kernel은 원본 Image로 임의 대체하지 않고 기존 gzip 산출물과 이전 UART 명령/주소/크기 확인 필요. find에서 기존 DVS fork tools/boot-fastboot.sh 및 vendor scripts/mkuboot.sh 발견했으나 현 보드에 적용 가능한 부팅 방식으로 검증되지 않음. **STEP 5-5 파일 존재/이력 조회 PASS, 부팅 경로 조사 진행 중**.
- 다음: 기존 U-Boot .config의 MMC/SD 및 RAM boot 지원, 실제 UART 부팅 로그에서 loady/booti 등의 재현 명령과 RAM 주소/파일 크기 및 기존 Image-stage0.gz 확인. 외부 SD 경로는 controller/지원 및 실제 매체 확인 없이 가정하지 않음. 기존 UART RAM boot 재사용은 대안 경로 검증 후 결정. Kernel/Image/Initramfs/원본 DTB/MMC 모듈 보존. 기존 COM12 및 UART/전원 유지, 재부팅/live unbind/helper insmod/쓰기/포맷/flash/saveenv/DIP 변경 금지 유지. 이전 eMMC mmcblk0 장치 인식 PASS, sector 0 READ 및 partition scan FAIL 유지. 새 DTB 적용, CQE 우회 및 실제 eMMC 읽기 복구는 NOT TESTED.

### STEP 5-5-1: U-Boot 명령 지원 및 기존 압축 Kernel 확인 (2026-12-01 KST)

- 사용자 실제 WSL u-boot/.config에서 CONFIG_CMD_BOOTI/CMD_LOADB/CMD_MMC/CMD_USB/CMD_EXT4/CMD_FAT/CMD_FS_GENERIC/MMC/DM_MMC/MMC_DW/MMC_DW_EXYNOS/USB_STORAGE/GZIP=y 확인. CONFIG_ENV_IS_IN_MMC=y, ENV_MMC_DEVICE_INDEX=0, ENV_MMC_EMMC_HW_PARTITION=2 및 FASTBOOT_FLASH_MMC=y 확인. MMC/USB/파일시스템 명령 지원은 실제 외부 매체나 USB controller 초기화 성공과 별개. Fastboot flash 지원을 RAM 전송 성공으로 해석하지 않음. 현재 검색은 CMD_LOADY 행을 표시하지 않았으나 이전 U-Boot 실제 help 및 loady 전송 성공 기록이 존재.
- 사용자 실제 stage0-initramfs/Image-stage0.gz 19M(Nov 27 17:17) 확인. UART 원본 e850-uart-20261201_131551.log(193K) 및 이전 no-VBUS/BASE/NONE 로그 존재 확인. 기존 EXP-092 STEP 9-3 기록의 실제 loady: initramfs 0x8c300000/0x238363/CRC32 d50ea3ad, gzip kernel 0x88000000/0x12443fb/CRC32 53753da7; DTB 적재 주소 0x8c000000. 기존 검증된 bounded unzip 0x88000000 0x80000000 0x03000000 및 booti 0x80000000 0x8c300000:0x238363 0x8c000000 기록 참조. 이번 파일의 정확한 byte 크기/CRC/SHA 및 최신 UART boot 명령은 아직 재검증 전. 기존 U-Boot USB controller 미검출 기록과 실제 fastboot help 지원 기록 확인. Linux의 COM12 성공을 U-Boot USB 지원으로 확대하지 않음.
- **STEP 5-5-1 구성 및 기존 파일/로그 존재 조회 PASS**, 대체 전송 경로 미확정. 다음 STEP 5-5-2: WSL에서 U-Boot USB/PHY/host/gadget/fastboot 관련 .config 및 DT node/status/role, 최신 VBUS UART 부팅 핵심 명령/CRC 로그 확인. USB/SD 우회 경로가 검증되지 않으면 기존 UART RAM boot 사용 검토. 새 DTB 실제 적용 및 eMMC sector 0 READ/GPT 복구 NOT TESTED, 이전 READ/partition scan FAIL 유지. 기존 COM12/UART/전원 유지, live unbind/helper insmod/재부팅/eMMC 쓰기/포맷/flash/saveenv/DIP 변경 금지. 기존 산출물 보존.

### STEP 5-5-2: U-Boot USB/Fastboot 구성 및 기존 VBUS RAM boot 원본 로그 확인 (2026-12-01 KST)

- 사용자 실제 WSL u-boot/.config에서 CONFIG_USB/DM_USB/DM_USB_GADGET/USB_HOST/USB_XHCI_HCD/USB_XHCI_DWC3/USB_XHCI_DWC3_OF_SIMPLE/USB_DWC3/USB_DWC3_GADGET/USB_DWC3_GENERIC/PHY_EXYNOS_USBDRD/USB_GADGET/USB_STORAGE/FASTBOOT/USB_FUNCTION_FASTBOOT=y 확인. Fastboot 기본 buffer addr=0x8a000000, size=0x30000000, USB dev=0. 최대 buffer 범위 [0x8a000000,0xba000000)는 기존 DTB 0x8c000000 및 initramfs 0x8c300000 적재 주소를 포함하므로 실제 RAM 전송에 기본 주소/크기를 무검증 사용하지 않음. FASTBOOT_FLASH_MMC 및 OEM_FORMAT 지원은 RAM download/boot 성공과 별개이며 flash/erase/format 금지.
- 사용자 실제 U-Boot DTB: usb@13600000 compatible samsung,exynos850-dwusb3, status okay, ranges 0x13600000/0x10000, clocks bus_early/ref, vdd10/vdd33 공급 phandle. 하위 usb@0 compatible snps,dwc3, reg 0x0/0x10000, phys 0x28 0x0, phy-names usb2-phy, dr_mode otg, usb-role-switch 및 role-switch-default-mode host. phy@135d0000 compatible samsung,exynos850-usbdrd-phy, status okay, reg 0x135d0000/0x100, phandle 0x28. 구성/노드 존재 확인은 실제 DM binding, PHY/clock/regulator 초기화, USB role 전환 또는 enumeration 성공을 보장하지 않음. 이전 U-Boot No USB controllers found 실측 기록과 구분.
- 사용자 실제 e850-uart-20261201_131551.log 핵심 grep: DTB loady 0x8c000000 size 0x2767c(161404 B)/CRC32 47615ab0, initramfs loady 0x8c300000 size 0x238363(2327395 B)/CRC32 d50ea3ad, gzip kernel loady 0x88000000 size 0x12443fb(19153915 B)/CRC32 53753da7. unzip 0x88000000 0x80000000 0x03000000, raw kernel CRC32 ffaf7bbe(0x80000000~0x82cc0943), DTB/initramfs 재검증 일치. booti 0x80000000 0x8c300000:0x238363 0x8c000000, ramdisk 0x8fdc7000~end 0x8ffff363 OK, DTB 0x8fd9c000~end 0x8fdc667b OK, Starting kernel 확인. EXP-092 이전 기록과 일치. 최신 원본의 RAM boot 재현 경로 확인 완료. 새 No-CQE DTB CRC/크기는 아직 계산하지 않음.
- **STEP 5-5-2 USB 구성/DT 및 기존 UART RAM boot 증거 조회 PASS**, 대체 USB 전송 동작 미검증. 다음 STEP 5-5-3: 현재 local U-Boot source에서 Exynos USB wrapper/PHY 및 snps,dwc3 compatible match와 Fastboot gadget 초기화 호출 경로를 읽기 전용 확인. 기존 U-Boot의 USB controller 미검출 원인 후보를 좁히고 실제 지원 근거 부족 시 더 이상의 불필요한 우회 조사 없이 기존 검증된 UART RAM boot 준비. 원본 산출물/현재 COM12/UART/전원 유지. 재부팅, live unbind/helper insmod, eMMC 쓰기/포맷/flash/saveenv/DIP 변경 금지 유지. eMMC sector0 READ 및 GPT scan FAIL, No-CQE runtime 효과 NOT TESTED.

### STEP 5-5-3: U-Boot USB Driver Matching 및 Fastboot 초기화 경로 확인 (2026-12-01 KST)

- 사용자 실제 local U-Boot git grep 결과: drivers/phy/phy-exynos-usbdrd.c:374 samsung,exynos850-usbdrd-phy, drivers/usb/dwc3/dwc3-generic.c:709 및 drivers/usb/host/dwc3-of-simple.c:94 samsung,exynos850-dwusb3, drivers/usb/host/xhci-dwc3.c:240 snps,dwc3 compatible match 존재 확인. 앞서 확인한 DT node의 compatible과 대응함. 이는 소스상 match 후보 존재 근거이며 실제 빌드/DM binding/PHY/clock/regulator/role 초기화 성공 또는 UDC 등록을 보장하지 않음. 기존 No USB controllers found 원인은 미확정.
- cmd/fastboot.c:85~94 udc_device_get_by_index(controller_index,&udc), 오류 시 USB init failed 반환, 성공 경로 g_dnl_clear_detach/g_dnl_register("usb_dnl_fastboot"); 163행 fastboot_init((void *)buf_addr,buf_size) 확인. USB Fastboot 초기화 코드 확인, 실제 USB enumeration/RAM download 미검증. 기본 buffer addr/size 무검증 사용 및 flash/erase/format 금지 유지.
- **STEP 5-5-3 소스 조회 PASS**. 추가 U-Boot 소스 변경/재빌드 없이, 다음 controlled RAM boot 시에만 검증된 메모리 범위/실제 help/호스트 도구 확인 후 제한된 Fastboot RAM 전송 시험 후보. 실패 또는 근거 부족 시 기존 115200 UART YMODEM RAM boot 재사용. SD 및 USB host 대안 실제 사용 미검증. 다음 STEP 5-6: WSL 기존 gzip kernel/initramfs/원본 VBUS DTB의 byte size/CRC32/SHA256을 이전 실측값과 대조, No-CQE DTB의 size/CRC32/SHA256 및 단일 속성 diff/bootargs 재검증. Windows fastboot.exe 존재 여부 읽기 전용 확인. 이후 현재 UART/COM12 상태와 복구 경로 확인 후 별도 단계에서 controlled U-Boot 진입 여부 결정. 현재 전원/COM12/UART 유지, 임의 재부팅/live unbind/helper insmod/eMMC write/format/flash/saveenv/DIP 변경 금지. 기존 eMMC sector0 READ/GPT FAIL, No-CQE runtime 적용/복구 NOT TESTED.

### STEP 5-6-1: No-CQE RAM boot 산출물 무결성 및 기준값 확보 (2026-12-01 KST)

- 사용자 실제 WSL Python read_bytes/zlib.crc32/hashlib.sha256 결과:
  - stage0-initramfs/Image-stage0.gz: 19153915 B (0x12443fb), CRC32 53753da7, SHA256 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc.
  - stage1-initramfs/initramfs-stage1.cpio.gz: 2327395 B (0x238363), CRC32 d50ea3ad, SHA256 be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94.
  - dt-verify/boot-stage1-usb-vbus.dtb: 161404 B (0x2767c), CRC32 47615ab0, SHA256 48dfea16376723a32f18f6cb7b6556c962294aec551675b6f40436645b1fef08.
  - dt-verify/boot-stage1-usb-vbus-nocqe.dtb: 161392 B (0x27670), CRC32 f64e87f0, SHA256 88d3daec06f785264caaea0b11434c4e4cd289ac297577b8e7a7a00ecd43946b.
- 기존 세 파일 size/CRC32는 EXP-092 VBUS 실제 UART 부팅 기록과 일치, gzip kernel/initramfs SHA256도 기존 기록과 일치. 신규 DTB는 원본보다 12 B 작고 STEP 5-3 sorted DTS diff에서 support-cmdq 한 속성만 제거 및 bootargs 확인 완료. **STEP 5-6-1 호스트 산출물 무결성 비교 PASS, 신규 DTB size/CRC32/SHA256 기준값 확보**. 신규 DTB 실제 RAM 전송/부팅은 미수행. 기존 Kernel/Initramfs 재생성 불필요.

### STEP 5-6-2: Windows Fastboot 실행 환경 조회 재시도 필요 (2026-12-01 KST)

- 사용자 Windows PowerShell에서 Select-Object 줄이 먼저 표시되고 이후 Get-Command fastboot.exe -ErrorAction SilentlyContinue | 입력이 빈 파이프 요소 오류(ParserError, EmptyPipeElement)로 종료. 명령 구문 실패이며 Fastboot 실행 파일 미설치 또는 USB 통신 실패의 증거 아님. **STEP 5-6-2 조회 PENDING**, Ctrl+C로 일반 프롬프트 복귀 후 Get-Command fastboot.exe -ErrorAction SilentlyContinue 한 줄만 재실행 예정. 결과 없으면 현재 명령 검색 경로에서 미발견으로 판정하며 설치 여부 전체를 단정하지 않음.
- 다음: Windows Fastboot 조회 결과 확인 및 기존 RAM boot 경로/현재 연결 상태에 따라 제한된 RAM 전송 시도 또는 검증된 UART YMODEM 선택. 실제 U-Boot 진입/재부팅은 별도 단계에서 결정. 현재 COM12/UART/전원 및 기존 산출물 유지, live unbind/helper insmod/eMMC 쓰기/포맷/flash/saveenv/DIP 변경 금지. eMMC sector0 READ/GPT scan FAIL 유지, No-CQE 실제 적용 및 읽기 복구 NOT TESTED.

### STEP 5-6-2-1: Windows Fastboot 단일 명령 조회 및 전송 경로 선정 준비 (2026-12-01 KST)

- 사용자 실제 Windows PowerShell Get-Command fastboot.exe -ErrorAction SilentlyContinue 실행 후 출력 없이 정상 프롬프트 복귀. 이전 EmptyPipeElement 구문 오류는 해소. **STEP 5-6-2-1 명령 조회 PASS / 현재 PowerShell 명령 검색 경로에서 fastboot.exe 미발견**. 다른 폴더 설치 여부 및 U-Boot USB 통신 실패/성공을 이 결과만으로 단정하지 않음.
- KEXEC 미지원, 공유 pm_workqueue 위험으로 live unbind/helper 적용 보류, U-Boot DTB 외부 SD controller 미확인, 기존 U-Boot USB controller 미검출 기록, USB Fastboot source/config 후보 존재하나 runtime 미검증. No-CQE 실험 우선이며 추가 신규 U-Boot 수정/빌드 및 Windows 도구 설치 없이 WSL 기존 fastboot 도구 존재 여부만 마지막 확인. 미발견 시 기존 검증된 UART YMODEM RAM boot 사용 방향. 발견되어도 USB enumeration 및 안전한 RAM buffer/실제 명령 검증 전 전송 성공을 단정하지 않음.
- 다음 STEP 5-6-3: WSL command -v fastboot 및 fastboot.exe 조회, 현재 VBUS UART 로그/COM12 shell 상태 읽기 전용 재확인 후 부팅 경로 결정. No-CQE DTB 0x27670/CRC32 f64e87f0, gzip kernel/initramfs 기존 무결성 검증 PASS. 실제 새 DTB RAM 전송/boot/CQE 우회/eMMC sector0 READ/GPT 복구 NOT TESTED, 이전 READ/GPT FAIL 유지. 기존 전원/COM12/UART/산출물 유지, 임의 재부팅/live unbind/helper insmod/eMMC write/format/flash/saveenv/DIP 변경 금지.

### STEP 5-6-3: WSL Fastboot 및 기존 COM12 세션 확인 (2026-12-01 KST)

- 사용자 실제 WSL command -v fastboot 결과 /usr/bin/fastboot, command -v fastboot.exe 결과 NOT FOUND. Windows native 도구 추가 설치 없이 WSL fastboot 실행 후보 존재 확인(버전, stage 기능 및 USB 접근은 미검증). 기존 UART e850-uart-20261201_131551.log 193K, 마지막 수정 Dec 1 17:27. tail에서 2984.018262s CQE recovery, 2984.075510s mmcblk0 sector0 READ I/O error, 2984.087518s Buffer I/O error, 2984.096878s unable to read partition table 재확인. 이후 6438~6441s throughput/random 로그 존재. 과거 오류 재확인이지 이번 신규 READ 시도 결과 아님. 로그 파일 존재만으로 현재 Minicom 캡처 활성 여부를 단정하지 않음.
- 사용자 실제 Windows COM12 기존 $p.Write("echo E850_ALIVE\r") 및 ReadExisting에서 E850_ALIVE와 / # prompt 정상 반환. **STEP 5-6-3 WSL 도구 존재/기존 COM12 shell 응답 조회 PASS**. 현재 Linux session 유지 확인, Fastboot 실제 UDC/USB enumeration/RAM download 미검증. 기존 mmcblk0 장치 인식 PASS, sector0 READ/GPT scan FAIL 유지.
- 다음 STEP 5-7-1: WSL에서 fastboot --version/--help의 stage(RAM download) 지원 및 기존 Minicom/ttyUSB0 상태 확인, 현재 VBUS/MMC UART 원본의 고유 파일명 snapshot 생성 및 SHA256 기록. Windows usbipd list로 기존 FTDI UART/ACM 연결 구분, COM12에서 /proc/mounts 및 /sys/block/mmcblk0/inflight 재조회. eMMC 미마운트/idle 및 UART 복구 경로 확인 후 별도 단계에서 controlled 전원 재인가 및 U-Boot autoboot 중단. 새 Fastboot USB device가 Windows에서 실제 열거되고 WSL 전달 가능할 때만 해당 장치를 명시적으로 사용, 기존 FTDI UART detach 금지. 실제 U-Boot help와 LMB 확인 후 좁은 RAM buffer에서 작은 No-CQE DTB stage/download 및 CRC32 검증을 후보로 검토. 불가 시 기존 검증 UART YMODEM 즉시 전환. fastboot flash/erase/format/boot 명령 무검증 실행 및 기본 0x30000000 buffer 사용 금지. 현재 보드 전원/COM12/UART 유지, 아직 재부팅/live unbind/helper insmod/eMMC 쓰기/saveenv/DIP 변경 없음. No-CQE 실제 적용 및 읽기 복구 NOT TESTED.

### STEP 5-7-1: No-CQE 재부팅 전 최종 준비 및 VBUS/MMC 실험 로그 보존 (2026-12-01 KST)

- 사용자 WSL fastboot version 34.0.4-debian, Installed as /usr/lib/android-sdk/platform-tools/fastboot 확인. fastboot --help에 devices [-l], stage IN_FILE, get_staged OUT_FILE, RAM kernel download/boot 설명 존재. 호스트 stage 명령 지원 확인이며 U-Boot USB enumeration/download 및 안전한 RAM buffer 사용 가능성은 아직 미검증.
- WSL /dev/ttyUSB0 (root:dialout, major188 minor0) 존재, Minicom PID1108: minicom -o -8 -D /dev/ttyUSB0 -b 115200 -C ~/soc-project/logs/uart/e850-uart-20261201_131551.log e85096. Windows usbipd list에서 FTDI USB-UART BUSID 1-12 VID:PID 0403:6001 Attached, Linux USB ACM COM12 BUSID 1-11 VID:PID 1d6b:0104 Not shared 확인. 기존 UART 전달 유지, ACM/Fastboot 장치와 구분. Persisted Exynos3830 LK Bootloader 기록은 현재 장치가 아님.
- 사용자 WSL 기존 UART 원본의 고유 snapshot stage1-vbus-mmc-20261201-221958-quOBCT.log 생성, 193K, SHA256 8840500632149822e676450996da5e3a95485079032b39b9a4b7b3ea24d297cf. 원본 로그 덮어쓰지 않음. 기존 VBUS/MMC 실패 실험 증거 보존.
- 사용자 COM12 /proc/mounts 출력 rootfs/proc/sysfs/devtmpfs/configfs만 존재, eMMC 마운트 없음. /sys/block/mmcblk0/inflight 0 0 확인, 해당 조회 시점 진행 중인 읽기/쓰기 없음. **STEP 5-7-1 호스트 도구/연결 상태/로그 보존/저장장치 사전 조건 확인 PASS**. 실제 No-CQE 부팅/읽기 복구는 NOT TESTED. eMMC sector0 READ/GPT scan 이전 FAIL 유지.
- 다음 STEP 5-7-2: 현재 Minicom UART 및 FTDI USBIPD 연결 유지, 기존 COM12 SerialPort 정상 close 후 이전 검증된 방식으로 보드 전원 재인가 및 autoboot 중단하여 U-Boot => 프롬프트 진입. 전원 재인가 시 기존 RAM boot session/COM12 및 RAM helper 소실 예상, 호스트 산출물과 snapshot 유지. eMMC 마운트/I/O 상태가 변경된 경우 진행 중단. U-Boot에서 version/bdinfo/printenv kernel_addr_r fdt_addr_r ramdisk_addr_r kernel_comp_addr_r 및 help fastboot 확인 후 별도 단계에서 LMB/실제 명령 구문 기반 제한된 RAM-only Fastboot 시험 또는 기존 UART YMODEM 선택. 아직 전원 재인가/fastboot 실행/파일 전송/No-CQE 적용은 미수행. eMMC write/erase/format/flash/saveenv/DIP 변경 금지, 기본 Fastboot 0x30000000 buffer 무검증 사용 금지, 이전 RAM 내용 잔존 가정 금지.

### STEP 5-7-2: U-Boot 재진입 및 RAM 환경 확인 (2026-12-02 KST)

- 사용자 실제 U-Boot => 프롬프트, version: U-Boot 2026.01-dirty (Oct 15 2026 - 18:19:33 +0900), GCC 13.3.0, GNU ld 2.42. 이전 EXP-092/091 버전과 일치. 전원 재인가 자체 및 COM12 close 명령의 출력은 별도 미제공, 현재 U-Boot 재진입은 실제 화면으로 확인.
- bdinfo: 115200 bps, 64-bit, DRAM bank0 [0x80000000,0x100000000), bank1 [0x880000000,0x900000000), 각 2 GiB 총 4 GiB; relocaddr 0xfff06000, fdt_blob 0xfdeede10, irq_sp/sp start 0xfdeede00. LMB reserved 7개 [0xbab00000,0xc0000000), [0xf0000000,0xf0200000), [0xfcc00000,0xfcc01000), [0xfcea4000,0xfcea5000), [0xfcea6000,0xfceed000), [0xfceede00,0x100000000), [0x880000000,0x900000000). 이전 검증 기록과 일치. printenv kernel_addr_r=0x80000000, fdt_addr_r=0x8c000000, ramdisk_addr_r=0x8c300000, kernel_comp_addr_r=0x88000000 일치. 이전 RAM 데이터 잔존 가정하지 않음.
- help fastboot 실제 출력: fastboot [-l addr] [-s size] usb <controller> | udp, 기본 addr 0x8a000000/size 0x30000000. **STEP 5-7-2 U-Boot 재진입 및 RAM 환경/명령 구문 조회 PASS**. Fastboot 실제 실행/USB enumeration/RAM 전송은 아직 미검증.
- 다음 STEP 5-7-3: 기본 buffer 대신 No-CQE DTB 시험 전용 buffer [0x8c000000,0x8c040000), size 0x40000(256 KiB)를 선정. DTB 161392 B(0x27670) 수용 가능, 기존 kernel/initramfs 적재 범위 및 조회된 LMB reserved와 중첩 없음. U-Boot에서 fastboot -l 0x8c000000 -s 0x40000 usb 0으로 UDC/gadget 초기화 시험, Windows 관리자 PowerShell usbipd list로 새 실제 USB 장치 식별. 아직 bind/attach/stage 수행하지 않음. 기존 FTDI 0403:6001(BUSID 1-12 이전 확인) 분리 금지, persisted LK 장치를 새 Fastboot 장치로 간주하지 않음. 초기화 실패 또는 새 장치 미검출 시 반복 초기화/재빌드 없이 Ctrl+C로 U-Boot 프롬프트 복귀 시도 후 기존 YMODEM 경로 검토. 새 장치 확인 시 별도 단계에서 해당 장치에만 WSL 전달 및 RAM-only stage/CRC32 f64e87f0 검증 예정. No-CQE DTB 실제 적용, CQE 우회, sector0 READ/GPT 복구 NOT TESTED; 이전 eMMC READ/GPT FAIL 유지. fastboot flash/erase/format/boot, eMMC write/saveenv/DIP 변경 금지. 원본 Kernel/Initramfs/DTB/MMC 모듈 및 snapshot 보존.

### STEP 5-7-3: Fastboot USB Enumeration 최초 성공 (2026-12-02 KST)

- 사용자 실제 U-Boot => fastboot -l 0x8c000000 -s 0x40000 usb 0 실행 후 추가 출력/프롬프트 반환 없음. 지정된 No-CQE DTB 전용 RAM buffer [0x8c000000,0x8c040000) 사용 요청. U-Boot 화면에서 USB init failed 등 오류 메시지 미관찰. Windows USB 열거 결과와 함께 Fastboot 대기 상태로 판단하며 실제 download 및 buffer 적용은 후속 검증 필요.
- 사용자 실제 Windows PowerShell usbipd list Connected에서 BUSID 1-11 VID:PID 18d1:0002 USB download gadget Not shared 신규 확인. 이전 Linux ACM 1d6b:0104가 아닌 U-Boot gadget이며 이전 .config의 USB_GADGET_VENDOR_NUM/PRODUCT_NUM과 일치. 기존 FTDI USB-UART BUSID 1-12 VID:PID 0403:6001 Attached 유지. Persisted Exynos3830 LK Bootloader는 과거 기록이며 현재 Fastboot 장치로 사용하지 않음.
- **STEP 5-7-3 U-Boot USB gadget Windows enumeration PASS**. 기존 U-Boot USB host controller 미검출 기록과 구분하며 Host Mode/storage 지원 성공을 의미하지 않음. WSL USBIPD attach, Fastboot protocol/device 조회 및 RAM stage/download/CRC 검증은 아직 미수행. 실제 No-CQE DTB 적용/eMMC 읽기 복구 NOT TESTED, 기존 sector0 READ/GPT scan FAIL 유지.
- 다음 STEP 5-7-4: 현재 U-Boot Fastboot 대기 상태 및 FTDI UART 유지. Windows 관리자 PowerShell에서 현재 확인된 1-11 장치에만 usbipd bind --busid 1-11 후 usbipd attach --wsl --busid 1-11, usbipd list로 Attached 검증. WSL lsusb -d 18d1:0002 및 fastboot devices -l로 장치 접근 확인, 필요 시 권한 문제 구분. 기존 1-12 FTDI detach/재공유 금지, BUSID/VID:PID 변경 시 재식별 후 진행. 실제 fastboot stage는 장치 확인 이후 별도 수행, 작은 No-CQE DTB size 0x27670/CRC32 f64e87f0의 RAM-only 전송 및 U-Boot CRC 검증 예정. fastboot flash/erase/format/boot/reboot, eMMC write/saveenv/DIP 변경 금지. 원본 및 기존 UART 로그 유지.

### STEP 5-7-4: Fastboot USBIPD 연결 및 WSL 장치 조회 준비 (2026-12-02 KST)

- 사용자 실제 Windows PowerShell usbipd bind --busid 1-11 및 usbipd attach --wsl --busid 1-11 실행, Ubuntu-24.04/NAT 연결 안내 후 프롬프트 반환. usbipd list에서 BUSID 1-11 VID:PID 18d1:0002 USB download gadget Attached, 기존 BUSID 1-12 VID:PID 0403:6001 USB Serial Converter Attached 확인. 기존 FTDI UART 유지. **Windows USBIPD bind/attach PASS**. WSL 내부 장치 노출 및 Fastboot protocol 접근은 별도 검증 필요.
- 사용자 WSL lsusb -d 18d1:0002 실행 결과 Command 'lsusb' not found 및 sudo apt install usbutils 안내. USB 조회 도구 부재이며 Fastboot 장치 연결 또는 프로토콜 실패의 증거가 아님. fastboot devices -l 실행 결과는 아직 미제공. 신규 패키지 설치 없이 sysfs /sys/bus/usb/devices/*/idVendor,idProduct 조회 및 기존 fastboot devices -l 사용으로 확인 예정. 일반 사용자 조회 결과가 없거나 USB 접근 권한 오류일 때만 sudo 조회로 권한 문제 구분. **STEP 5-7-4 Windows 전달 PASS / WSL 장치 확인 PENDING**.
- 다음 STEP 5-7-4-1: 기존 U-Boot Fastboot 대기 및 256 KiB buffer, UART/USBIPD 연결 유지. 별도 WSL 터미널에서 sysfs VID/PID 18d1:0002 확인 및 fastboot devices -l 조회(필요시 sudo). 장치 확인 후 별도 단계에서 정확한 No-CQE DTB(161392 B, 0x27670, CRC32 f64e87f0) RAM-only stage 및 U-Boot CRC32 검증. 아직 stage/download/CRC/No-CQE boot 미수행. Fastboot flash/erase/format/boot/reboot, eMMC write/saveenv/DIP 변경 금지. 기존 eMMC sector0 READ/GPT scan FAIL 유지, CQE 우회 및 읽기 복구 NOT TESTED. 원본 및 로그 보존.

### STEP 5-7-4-1: WSL Fastboot 장치 인식 성공 (2026-12-02 KST)

- 사용자 실제 WSL sysfs 조회에서 /sys/bus/usb/devices/1-2, idVendor=18d1, idProduct=0002, product=USB download gadget 확인. 일반 사용자 fastboot devices -l 실행 결과 Android Fastboot 장치 1개, serial 표시 및 usb:1-2 확인(장치 고유 serial은 기록에 불필요하여 생략). Windows USBIPD 연결에 이어 WSL USB enumeration 및 일반 사용자 Fastboot 장치 검색 성공. lsusb/usbutils 설치나 sudo 사용 불필요. **STEP 5-7-4-1 PASS**. 실제 Fastboot download command 응답 및 RAM 데이터 일치는 아직 미검증.
- 다음 STEP 5-7-5: 기존 U-Boot fastboot -l 0x8c000000 -s 0x40000 usb 0 대기 상태에서 WSL No-CQE DTB의 size 161392 B/0x27670 및 SHA256 88d3daec06f785264caaea0b11434c4e4cd289ac297577b8e7a7a00ecd43946b 재확인 후, 실제 확인한 serial을 명시하여 fastboot -s SERIAL stage FILE 실행(timeout 60s). stage는 다운로드 RAM 전송 시험으로 flash 명령 미사용. OKAY/정상 종료 확인 시에만 Minicom Ctrl+C로 Fastboot 종료 시도 및 => 복귀 후 crc32 0x8c000000 0x27670, 기대값 f64e87f0 확인. 실패/timeout/CRC 불일치/프롬프트 미복귀 시 중복 실행 및 추가 전송 금지, 출력 확인 후 원인 분석. 실제 전송 크기/CRC32 일치 여부 및 이후 별도 buffer의 initramfs/kernel 전송은 아직 미검증.
- 기존 FTDI UART/Minicom/전원 및 원본 Kernel/Initramfs/DTB/MMC module/로그 보존. Fastboot flash/erase/format/boot/reboot, eMMC write/saveenv/DIP 변경 금지. 기존 eMMC sector0 READ/GPT scan FAIL 유지, No-CQE runtime 적용 및 읽기 복구 NOT TESTED.

### STEP 5-7-5: No-CQE DTB Fastboot RAM Download 성공 (2026-12-02 KST)

- 사용자 실제 WSL STEP 5-7-5 pre-transfer size guard 및 SHA256 검증 통과(boot-stage1-usb-vbus-nocqe.dtb 161392 B, SHA256 88d3daec06f785264caaea0b11434c4e4cd289ac297577b8e7a7a00ecd43946b). 지정 Fastboot serial의 stage 명령 실행 결과 Sending (157 KB) OKAY [0.016s], Finished. Total time: 0.017s, Fastboot Stage: PASS. DTB 전송 속도는 해당 측정 구간 기준 약 10.1 MB/s이며 대용량 전송 속도는 미검증.
- 사용자 실제 Minicom U-Boot => 프롬프트 복귀 후 crc32 0x8c000000 0x27670 실행 결과 CRC32 for 8c000000 ... 8c02766f ==> f64e87f0. 호스트 기준값 일치. **STEP 5-7-5 USB Fastboot RAM download 및 수신 CRC32 PASS**, 기존 UART YMODEM 대체용 소용량 RAM 전송 최초 실측 성공. 기존 U-Boot 변경/재빌드 및 eMMC 쓰기 없이 수행한 RAM-only 실험. No-CQE DTB로 실제 Linux 부팅 및 eMMC 읽기 복구는 아직 미검증.
- 다음 STEP 5-7-6: Stage 1 Initramfs 2327395 B (0x238363), CRC32 d50ea3ad, SHA256 be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94. 현재 U-Boot =>에서 fastboot -l 0x8c300000 -s 0x300000 usb 0으로 별도 3 MiB RAM buffer [0x8c300000,0x8c600000) 사용. 이전 bdinfo의 LMB reserved 및 DTB/Kernel 배치와 중첩 없음. Fastboot 재진입 시 Windows usbipd list로 장치 재열거/attach 상태 확인, 현재 18d1:0002 장치만 필요시 attach(미공유인 경우 bind 선행), 기존 FTDI 0403:6001 연결 유지. WSL fastboot devices -l에서 동일 장치 및 serial 확인 후 파일 size/SHA256 검증, serial 지정 fastboot stage RAM 전송. 성공 시 Minicom Ctrl+C 후 crc32 0x8c300000 0x238363 및 기존 DTB crc32 0x8c000000 0x27670 재검증. 실패/timeout/CRC 불일치/프롬프트 미복귀 시 추가 전송 금지. 압축 Kernel 전송은 이후 별도 단계. 기존 전원/UART/원본 Kernel/Initramfs/DTB/MMC module/로그 유지. fastboot flash/erase/format/boot/reboot, eMMC write/saveenv/DIP 변경 금지. 기존 eMMC READ/GPT FAIL 유지, No-CQE runtime 적용 및 복구 NOT TESTED.

### STEP 5-7-6: Stage 1 Initramfs Fastboot RAM Download 성공 및 기존 DTB 유지 검증 (2026-12-02 KST)

- 사용자 실제 Windows usbipd list에서 Fastboot USB download gadget BUSID 1-11, VID:PID 18d1:0002 Shared, 기존 FTDI UART BUSID 1-12 0403:6001 Attached 확인. Fastboot 모드 재진입 후 usbipd attach --wsl --busid 1-11 실행, Ubuntu-24.04/NAT 안내 후 반환. 별도 bind 불필요. WSL 실제 Fastboot 전송 성공으로 재연결 동작 확인. 별도의 재attach 이후 usbipd list/fastboot devices -l 출력은 미제공.
- 사용자 WSL Stage 1 Initramfs size guard 및 SHA256 검증 통과: 2327395 B (0x238363), SHA256 be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94. Fastboot stage (2272 KB) OKAY [0.184s], Finished. Total time: 0.185s, Fastboot Initramfs Stage: PASS. 전송 구간 평균 약 12.65 MB/s. 기존 EXP-091 UART YMODEM Initramfs 전송 표시 BPS 7444 대비 약 1700배(준비/재연결 시간 제외, 전송 구간 비교).
- 사용자 실제 Minicom: fastboot -l 0x8c300000 -s 0x300000 usb 0, Starting download of 2327395 bytes, downloading of 2327395 bytes finished. DWC3 warning "request ... was not queued to ep1in-bulk" 3회 관찰(전송 전/중/후), 원인 미확정. Fastboot OKAY, 프롬프트 복귀 및 CRC 일치로 이번 전송 실패 또는 데이터 손상 증거 없음. 경고 자체는 미해결 상태이며 추가 드라이버 수정/재빌드 없이 현재 실험 진행.
- U-Boot crc32 0x8c300000 0x238363 결과 0x8c300000~0x8c538362 ==> d50ea3ad, 기존 No-CQE DTB crc32 0x8c000000 0x27670 결과 0x8c000000~0x8c02766f ==> f64e87f0. 모두 기존 기준값 일치. **STEP 5-7-6 Initramfs Fastboot RAM 전송/CRC32 및 기존 DTB 유지 PASS**. 별도 RAM buffer 재설정 후 두 산출물 무결성 확보. No-CQE 실제 부팅/CQE 우회/eMMC READ/GPT 복구는 미검증.
- 다음 STEP 5-7-7: 기존 압축 Kernel Image-stage0.gz 19153915 B (0x12443fb), CRC32 53753da7, SHA256 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc. U-Boot fastboot -l 0x88000000 -s 0x1400000 usb 0, 별도 20 MiB buffer [0x88000000,0x89400000), 기존 raw kernel/DTB/initramfs 적재 및 확인된 LMB reserved 범위와 중첩 없음. Windows usbipd list로 18d1:0002 장치 재식별 및 필요시 attach, 기존 FTDI UART 유지. WSL fastboot devices -l의 대상 확인 후 size/SHA256 guard 및 serial 지정 timeout 60s fastboot stage. 성공 시 Ctrl+C 후 crc32 0x88000000 0x12443fb 기대값 53753da7 및 기존 DTB/Initramfs CRC 재검증. 모든 일치 후 별도 압축 해제/boot 환경 확인 단계 진행. 실패/timeout/CRC 불일치/프롬프트 미복귀 시 추가 전송 중단.
- 기존 전원/UART/원본 Kernel/Initramfs/DTB/MMC 모듈 및 로그 보존. Fastboot flash/erase/format/boot/reboot, eMMC write/saveenv/DIP 변경 금지. 기존 eMMC sector0 READ/GPT scan FAIL 유지, No-CQE runtime 적용/복구 NOT TESTED.

### STEP 5-7-7: Compressed Kernel Fastboot RAM Download 및 전체 Boot Artifact CRC 검증 성공 (2026-12-02 KST)

- 사용자 실제 WSL Image-stage0.gz size/SHA256 guard 통과: 19153915 B (0x12443fb), SHA256 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc. Fastboot stage 18704 KB OKAY [1.568s], Finished. Total time: 1.569s, Fastboot Compressed Kernel Stage: PASS. 순수 전송 구간 평균 약 12.22 MB/s. 이번 단계 별도의 Windows 재attach 출력 및 fastboot devices -l 출력은 미제공이나 실제 지정 장치 전송 성공 확인.
- 사용자 실제 U-Boot: fastboot -l 0x88000000 -s 0x1400000 usb 0, Starting download of 19153915 bytes, downloading of 19153915 bytes finished. DWC3 ep1in-bulk request not queued 경고 3회 재현(Initramfs 단계와 같은 유형), 근본 원인 미확정. Fastboot OKAY 및 정상 프롬프트 복귀/CRC 일치로 이번 경고에 따른 데이터 손상 또는 전송 실패 증거 없음.
- 사용자 실제 U-Boot crc32 0x88000000 0x12443fb 결과 0x88000000~0x892443fa ==> 53753da7, crc32 0x8c000000 0x27670 결과 0x8c000000~0x8c02766f ==> f64e87f0, crc32 0x8c300000 0x238363 결과 0x8c300000~0x8c538362 ==> d50ea3ad. 모두 기존 호스트 기준값 일치. **STEP 5-7-7 압축 Kernel Fastboot RAM download 및 전체 3개 Boot Artifact CRC32 PASS**. DTB/Initramfs/Kernel 전송 합계 21642702 B, Fastboot 표시 download 시간 합계 1.768s(전체 command 표시 시간 합계 1.771s), 평균 약 12.24 MB/s. USBIPD/재연결/준비/CRC 검증 시간 제외. 이전 UART YMODEM Initramfs BPS 7444 기준 동일 합계 크기 전송 약 48.46분은 추정치이며 이번 실측 전체 작업시간이 아님. 대용량 포함 Fastboot RAM-only 전송 경로 최초 검증 완료. 기존 U-Boot 재빌드/변경 및 eMMC 쓰기 없음.
- 다음 STEP 5-8-1: 이전 검증 명령 unzip 0x88000000 0x80000000 0x03000000으로 48 MiB 출력 한도 내 raw ARM64 Image 압축 해제. 예상 출력 크기 46926148 B (0x2cc0944), raw CRC32 ffaf7bbe, Image magic md.b 0x80000038 4에서 41 52 4d 64 확인. 압축 해제 후 DTB/Initramfs CRC32 f64e87f0/d50ea3ad 재검증. 성공 시 fdt addr 0x8c000000, fdt header, fdt print /chosen bootargs 및 fdt print /dwmmc0@12100000에서 No-CQE DTB 속성/부팅 인자 확인, printenv bootargs/fdt_high/initrd_high로 이전 boot 환경 비교. DTB 수정 및 booti는 이번 검증 이후 별도 단계. 실패/출력 크기/CRC/magic 불일치 시 중단.
- 기존 전원/UART/원본 Kernel/Initramfs/DTB/MMC 모듈/로그 유지. fastboot flash/erase/format/boot/reboot, eMMC write/saveenv/DIP 변경 금지. 기존 eMMC sector0 READ/GPT scan FAIL 유지, No-CQE 실제 Linux boot/CQE 우회/읽기 복구 NOT TESTED.

### STEP 5-8-1: Kernel 압축 해제 및 No-CQE RAM Boot 최종 검증 (2026-12-02 KST)

- 사용자 실제 U-Boot unzip 0x88000000 0x80000000 0x03000000 실행, Uncompressed size 46926148 = 0x2CC0944, printenv filesize=2cc0944, crc32 0x80000000 0x2cc0944 결과 0x80000000~0x82cc0943 ==> ffaf7bbe, md.b 0x80000038 4 결과 41 52 4d 64(ARM64 Image magic). 이전 검증 기준과 모두 일치. 압축 해제 후 No-CQE DTB CRC32 f64e87f0 및 Stage1 initramfs CRC32 d50ea3ad 재검증 일치. **Kernel 압축 해제/크기/CRC/magic 및 기존 RAM 산출물 보존 PASS**.
- fdt addr 0x8c000000 정상, fdt header magic 0xd00dfeed, totalsize 0x27670(161392 B), version 17/last compatible version 16 확인. fdt print /chosen bootargs에서 maxcpus=1, console=ram, keep_bootcon, earlycon=exynos4210,mmio32,0x13820000, cpuidle.off=1, panic=0, clocksource=arch_sys_counter, clk_ignore_unused, printk.devkmsg=on, loglevel=8, firmware_class.path=/lib/firmware, rdinit=/init, e850.stage1=usb, dummy_hcd.num=0, e850.vbus=1 유지 확인(터미널 줄바꿈 제외).
- fdt print /dwmmc0@12100000 전체 출력에서 support-cmdq 속성 부재 확인, reg-names dw_mmc/cqhci_mem 및 cqhci_mem 0x12108000/0x200, status okay, mmc-inline-crypt, enable-ulp-mode, HS200/HS400/enhanced-strobe 및 8-bit slot 구성 유지. 이전 host sorted DTS diff의 단일 속성 제거와 일치. 실제 RAM에 준비된 No-CQE DTB 확인 PASS. Linux runtime에서 CQE capability/초기화가 실제 우회되는지는 아직 미검증.
- printenv bootargs fdt_high initrd_high 결과 세 변수 모두 not defined. bootargs 미정의 상태 유지하여 DTB 자체의 /chosen bootargs 사용. fdt_high/initrd_high는 기존 EXP-091/092 성공 절차에 맞춰 RAM 환경에서 0x90000000 설정 후 확인 예정. **STEP 5-8-1 전체 Boot Artifact 최종 검증 PASS**, booti는 아직 미실행.
- 다음 STEP 5-8-2: U-Boot setenv fdt_high 0x90000000; setenv initrd_high 0x90000000 및 printenv fdt_high initrd_high 확인. bootargs 미정의 유지, saveenv 금지. 값 일치 시 기존 검증된 booti 0x80000000 0x8c300000:0x238363 0x8c000000 실행. 기존 UART/Minicom 유지, Linux 부팅/ramdisk 및 DTB relocation, PID1, stage1 USB/VBUS/ACM 초기화 로그 관찰. 이후 Windows USB ACM 재열거 및 새 SerialPort shell 확보, runtime DT support-cmdq 부재/bootargs 확인 후 별도 MMC module loading 및 읽기 시험 예정. 현재 No-CQE 실제 Linux Boot/CQE 우회/eMMC READ/GPT 복구 NOT TESTED; 기존 eMMC sector0 READ/GPT scan FAIL 유지. eMMC 쓰기/flash/erase/format/saveenv/DIP 변경 및 임의 재부팅 금지, 원본 산출물/로그 보존.

### STEP 5-8-2: No-CQE Linux RAM Boot 및 전체 UART 로그 확보 준비 (2026-12-02 KST)

- 사용자 제공 최신 UART 필터 결과 136줄 확인. 원본 e850-uart-20261201_131551.log는 282K(Dec 2 10:46 표시). 최신 booti 0x80000000 0x8c300000:0x238363 0x8c000000, ramdisk relocation 0x8fdc7000~0x8ffff363 OK, DTB relocation 0x8fd9c000~0x8fdc666f OK, Starting kernel 확인. 직전 STEP 5-8-1에서 검증한 No-CQE DTB 크기/CRC와 일치하는 부팅 경로. 실제 fdt_high/initrd_high 설정 명령의 출력은 아직 미제공.
- Linux 5.10.157-g3b6b9ca51034-dirty, cmdline maxcpus=1/cpuidle.off=1/rdinit=/init/e850.stage1=usb/dummy_hcd.num=0/e850.vbus=1 유지, PID 1 reached 1.869756s, aarch64, CPU online 0, Boot mode usb 1.933026s. END base loaded=34 skipped=0, END usb loaded=2 skipped=24, END vbus loaded=1 skipped=24, 총 신규 37개 loader 적재 확인. UDC 13600000.dwc3, ACM gadget bound /dev/ttyGS0, VBUS on 반환값 0, USB_STATE=CONNECTED 6.623322s/CONFIGURED 6.751947s, ACM shell ready 16.362929s 확인. **STEP 5-8-2 Linux RAM boot 및 Stage1 BASE/USB/VBUS loader/target ACM 초기화 PASS**. Windows COM 재열거 및 실제 양방향 shell 통신은 아직 미확인. 모든 하드웨어 probe/기능 성공을 의미하지 않음.
- 필터 로그에서 Number of emulated UDC must be in range of 1...32(dummy_hcd.num=0 설정에 따른 기존 의도된 진단 경로와 일치), dwc3-vbus supply not found/dummy regulator, e850_vbus out-of-tree taint, vdd_ldo32/vdd_ldo30/vmmc disabling 관찰. 후자의 원인/실제 전원 영향 미확정. grep/head/tail로 제한된 발췌 로그이므로 전체 부팅 오류/경고/probe audit은 PENDING. 사용자 요청에 따라 원본 UART 전체를 고유 파일명으로 snapshot 및 SHA256 확인, Windows Public 경로에 검증된 사본을 만들어 대화에 업로드한 뒤 이전 baseline과 비교 분석 예정. 원본 및 기존 snapshot 유지. 원본 로그의 개인정보/장치 식별 정보 포함 가능성 때문에 GitHub에는 전체 raw log를 무검토 업로드하지 않음.
- 다음 STEP 5-8-3: 최신 UART 원본 전체 확인 및 Windows usbipd list/COM 장치 재식별, 기존 FTDI UART 유지. ACM shell 재확보 및 runtime DT /dwmmc0@12100000/support-cmdq 부재와 /proc/cmdline, MMC 모듈 미적재 상태를 읽기 전용 확인한 후 별도 MMC load/READ 검증. 현재 MMC module loading/CQE 우회/eMMC sector0 READ/GPT 복구 NOT TESTED, 기존 eMMC READ/GPT FAIL 유지. 전원/UART 유지, eMMC 쓰기/flash/format/saveenv/DIP 변경/임의 재부팅 금지.

### STEP 5-8-3: 전체 UART 비교 분석 및 COM12 재열거 확인 (2026-12-02 KST)

- 사용자 첨부 원본 snapshot stage1-nocqe-uart-full-20261202-105046-QR435R.txt의 실제 파일을 직접 읽어 크기 288188 B, LF 3387개, SHA256 47f08f785b8b23e790c287b921149bb4e14c8b8b477af886c22d930b8eefd0be 산출. Windows 사본과 WSL 원본의 사용자 측 비교 결과 자체는 미제공. raw file은 개인/장치 식별 정보 포함 가능성으로 GitHub에 업로드하지 않음. 줄 번호는 원본 파일 기준: 이전 VBUS booti/Starting kernel 139/149행, 151~1066행 기존 Linux 초기화, 1067~2234행 기존 MMC 적재/CQE 오류 및 후속 로그, 2237~2469행 U-Boot 재진입/Fastboot/검증, 2470행 최신 Starting kernel, 2472~3387행 No-CQE Linux 초기화. 현재 snapshot 마지막 timestamp 36.014980s. 두 부팅의 오류 혼동 금지.
- 최신 U-Boot 원본에서 fdt_high/initrd_high=0x90000000 설정 및 booti 실제 명령 확인(2455~2465행). Fastboot ep1in-bulk request not queued 경고는 DTB 전송에서도 3회 발생한 것으로 전체 원본에서 추가 확인(2328~2333행), 세 전송 합계 9회. 모든 download/CRC32 PASS 기존 판정 유지. 기존 U-Boot 환경 bad CRC/default env, LDFW missing -2, EFI boot err -14, TRNG SMC -1, USB host controller 미검출 재현(2237~2272행), 수동 RAM boot는 성공. USB gadget Fastboot와 USB host boot 지원은 별개.
- 두 Linux boot의 MMC 적재 전 916개 timestamped 메시지를 전부 추출하여 timestamp/task prefix 제거 후 메시지 multiset 비교. 913/916 일치(99.67%), 나머지 3개는 audit time 0.304→0.300 및 DWC3 dotg/fsm 주소값 차이. 순서/실행 시간 동일 또는 기능 완전 검증을 의미하지 않음. 이 캡처 범위에서 새로운 오류/경고 메시지 미발견. CPU0/EL1, PSCI 1.1, arch_timer 26 MHz, 4 GiB total/3484276 KiB available/241664 KiB CMA reserved, DSS/ACPM/ECT/clock setup, S2MPU12 PMIC, I2C-0/1/2와 HSI2C 400 kHz 설정, 6개 power domain 초기화, BASE/USB/VBUS 34/2/1개 신규 적재 및 USB CONFIGURED/ACM shell ready 확인. 실제 다중 CPU/DVFS/카메라 sensor/CSI-2/HDMI 기능은 아직 미검증.
- 기존 반복 오류/제약: ITMON Invalid Keep data 및 probe -12(2869~2873행; insmod OK와 probe FAIL 구분), pinctrl sysreg_cmgp 및 muxed EINT IRQ 누락(3062~3065행), ACPM MFD 자식 but_zones I2C device 생성 실패(3244~3248행; camera I2C failure로 간주하지 않음), USB PHY vdd075_usb/vdd18_usb dummy regulator, SS ReWA IRQ -22, TCXO property -22, redriver GPIO/USB PM QoS 및 dwc3-vbus dummy regulator 경고(3244~3260/3277/3332~3333행). ACM 기본 통신은 target ready 및 Windows enumeration까지 확인, 실제 양방향 shell은 다음 단계. CP shared memory img_offset fallback 및 CP_CPU/CP_EM/CP_MCW frequency table 누락, regulatory.db -2, cache hierarchy 미검출, 초기 console warning, KVM/HYP/KASLR 제한 및 module signature/out-of-tree taint도 baseline과 동일. maxcpus=1/cpuidle.off=1/dummy_hcd.num=0/clk_ignore_unused는 진단 설정이며 실제 정상 플랫폼 기능으로 확대하지 않음. vdd_ldo32/vdd_ldo30/vmmc disabling은 기존 1063~1065행 및 최신 3384~3386행에서 모두 재현; 실제 rail 및 eMMC 관련 여부 미확정.
- 이전 MMC 실패 원본의 추가 중요 근거: 12100000.dwmmc0에서 sysreg regmap lookup 실패 및 mmc-io-coherency node 미발견, FMP_SECURITY 및 SMU_INIT/RESUME SMC ret(-1), dw_mci_probe access control 초기화 실패(1078~1085행). 13500000.dwmmc2에도 해당 SMC/access control 실패 및 Unbalanced pm_runtime_enable 기록. 이후 eMMC HS400 enhanced strobe/card/58.2 GiB block device 인식, CQE enabled, cmd -110 6회, sector0 READ/GPT scan 실패. CQE와 별개로 FMP/SMU/firmware compatibility, DMA/coherency, 전원 및 HS400 timing이 후속 원인 후보이며 근본 원인 미확정. 보안 설정을 우회하거나 여러 속성을 동시에 변경하지 않음. 최신 No-CQE Linux log에는 MMC loader 실행 및 CQE/card/GPT 로그가 아직 없음. 오류 부재를 CQE 비활성화/READ 복구 성공으로 확대하지 않음.
- 사용자 실제 Windows usbipd list에서 BUSID 1-11 VID:PID 1d6b:0104 USB 직렬 장치(COM12) Not shared, FTDI 1-12 0403:6001 Attached 유지. Persisted USB download gadget/LK는 과거 공유 기록이며 현재 Fastboot 장치가 아님. **STEP 5-8-3 전체 snapshot 분석 및 Windows ACM 재열거 PASS**, 기존 문제 유지 및 새로운 초기화 오류 미발견(캡처 범위), 현재 COM12 양방향 통신/Runtime DT/CQE/READ 복구 NOT TESTED.
- 다음 STEP 5-8-4: 기존 EXP-092 성공 방식의 Windows SerialPort COM12 115200 8N1 DTR/RTS true 재개방. echo E850_NOCQE_ACM_OK/id/uname/tty/cat /proc/cmdline 확인, 실제 root shell 응답 검증. Target /sys/firmware/devicetree/base/dwmmc0@12100000 존재 및 support-cmdq 부재 확인(cqhci_mem resource를 추가 제거하지 않음), /proc/modules, /proc/partitions, /proc/mounts, /etc/stage1/mmc.plan 읽기 전용 조회 후 다음 별도 MMC load. 현재 전원/Minicom/UART 유지, 임의 재부팅, unbind, rmmod, helper insmod, eMMC write/flash/format/saveenv/DIP 변경 금지. 이후 주요 실험은 전체 UART snapshot을 보존해 분석, 원본 파일 재첨부 없이 이번 증거 활용.

### STEP 5-8-3-1: 최신 booti 로그 단독 재검증 및 이전 실험 증거 분리 (2026-12-02 KST)

- 사용자 지적에 따라 누적 UART snapshot과 최신 부팅 단독 로그의 분석 범위를 명확히 분리. 새로 첨부한 붙여넣은 텍스트(1).txt 파일(82044 B, SHA256 485c09089ed4cccac4de5067fc06ac2bcd60ee691d2ea8c3b3fae4d56b4c2476, 실제 splitlines 기준 928줄)을 직접 다시 읽음. 첫 행 booti 0x80000000 0x8c300000:0x238363 0x8c000000, 마지막 36.014980s usb_notify reserve_state_check booting delay finished. 이번 부팅 단독 결과로 아래 판정 정리. 이전 STEP 5-8-3의 누적 비교 기록은 역사적 참고로만 유지하며 현재 결과로 합산하지 않음.
- 이번 booti 로그에서 ramdisk/DTB relocation OK(5~6행), TRNG SMC -1/No RNG(8~9행), Linux 5.10.157 및 cmdline 유지(14/94행), CPU0 1개 활성화/EL1/4 GiB memory 및 CMA 초기화, initramfs unpack/PID1 1.869756s(190~191/308~319행), BASE 34/USB 2/VBUS 1 신규 적재(793/843/891행), UDC 13600000.dwc3(850행), ACM gadget bound(863행), VBUS 반환 0(887행), USB CONFIGURED 6.751947s 및 ACM shell ready 16.362929s(920~922행) 재확인. 이번 캡처에 실제 kernel panic/Oops/Call Trace 관찰되지 않음. 전체 하드웨어 기능 검증과 구분.
- 이번 부팅에서 직접 확인된 미해결 문제: ITMON Invalid Keep data 및 probe error -12(411~414행; module OK와 device probe 실패 구분, 원인 미확정), pinctrl sysreg_cmgp 미등록 2회 및 muxed EINT IRQ 미발견(603~606행), ACPM I2C but_zones modalias/device 생성 실패(785/787행), USB PHY vdd075_usb/vdd18_usb dummy regulator 및 SS ReWA IRQ -22(786~795행), TCXO property -22(800~801행), redriver GPIO(818~820행), DWC3 PM QoS/dwc3-vbus dummy regulator(873~874행). 기본 ACM 초기화/Windows 열거는 성공하였으나 기타 USB 기능 및 GPIO/카메라 영향 미검증. vdd_ldo32/vdd_ldo30/vmmc disabling(925~927행)은 실제 로그이나 해당 rail이 eMMC 전원인지, 향후 MMC 초기화 때 재활성화되는지, 읽기 실패 원인인지 미확정. CP img_offset DT fallback/CP frequency table 누락(402/698/705/707행), TRNG/KASLR seed, KVM/HYP, cache hierarchy, regulatory.db -2, initial console 및 module signature/out-of-tree taint 등도 확인. maxcpus=1, cpuidle.off=1, dummy_hcd.num=0은 현재 의도된 진단 설정과 부합하며 모든 경고를 장애로 단정하지 않음.
- 이번 최신 booti 로그 범위에 U-Boot bad CRC/LDFW loading failed/USB host scan/Fastboot ep1in-bulk 경고, FMP_SECURITY/SMU_INIT/RESUME 실패, CMDQ enabled/CQE timeout, mmcblk0 sector 0 READ/GPT 실패 메시지는 없음. 전자는 booti 이전, 후자는 이전 CQE 활성화 MMC 실험의 증거로만 분류. 이번 MMC loader/host probe/card/READ 미수행(로그상 관련 적재 기록 없음, runtime /proc/modules 별도 확인 예정). 따라서 No-CQE가 MMC 문제를 해결 또는 재현했다고 판단하지 않음. **이번 RAM Boot 및 target ACM 초기화 PASS / 일부 플랫폼 probe·설정 문제 존재 / Runtime DT와 MMC 기능 검증 PENDING**. 현 단계에서 기존 경고를 해결하기 위해 DT/driver를 추가 변경할 근거 없음. 우선 STEP 5-8-4 기존 COM12 root shell 재확보 및 runtime DT support-cmdq 부재/MMC 적재 전 기준 조회 유지. 이후 MMC module load 직전 UART offset 저장, 실행 이후 신규 로그 전체만 분리 및 보존하여 이번 실험 결과 판정. 전원/UART 유지, eMMC write/flash/format/saveenv/DIP 변경 금지. GitHub raw UART 미업로드.

### STEP 5-8-4: COM12 Shell 재확보 및 Runtime No-CQE DT 검증 성공 (2026-12-02 KST)

- 사용자 실제 Windows PowerShell 기존 SerialPort close 조건 확인 후 COM12 115200 8N1, DTR/RTS true로 재개방, IsOpen=True. echo E850_NOCQE_ACM_OK; id; uname -a; tty 실행 결과 BusyBox v1.30.1 ash, marker, uid=0 gid=0, Linux 5.10.157-g3b6b9ca51034-dirty #2 SMP PREEMPT Fri Nov 27 15:02:46 KST 2026 aarch64 GNU/Linux, /dev/ttyGS0, / # prompt 반환. **실제 COM12 양방향 root shell PASS**.
- Runtime DT /sys/firmware/devicetree/base/dwmmc0@12100000 디렉터리 존재 및 하위 support-cmdq 조회 No such file or directory 확인. 이전 STEP 5-8-1의 U-Boot No-CQE DTB 검증과 일치. **Runtime DT support-cmdq 제거 PASS**, 실제 host/card CQE 초기화 우회 여부는 MMC probe 이후 확인 필요.
- /proc/cmdline에서 maxcpus=1, console=ram, keep_bootcon, earlycon=exynos4210,mmio32,0x13820000, cpuidle.off=1, panic=0, clocksource=arch_sys_counter, clk_ignore_unused, printk.devkmsg=on, loglevel=8, firmware_class.path=/lib/firmware, rdinit=/init, e850.stage1=usb, dummy_hcd.num=0, e850.vbus=1 유지. /proc/modules 실제 37개(BASE 34 + USB 2 + VBUS 1), 모두 Live. cqhci, dw_mmc_exynos_fmp, dw_mmc, dw_mmc_pltfm, dw_mmc_exynos 미적재. /proc/partitions는 ram0~ram15만 존재, /proc/mounts는 rootfs/proc/sysfs/devtmpfs/configfs만 존재하며 eMMC block device 및 mount 미관찰. /etc/stage1/mmc.plan 총 14개, 기존 BASE 공통 9개 및 신규 5개(cqhci -> dw_mmc_exynos_fmp -> dw_mmc -> dw_mmc_pltfm -> dw_mmc_exynos) 확인. 예상 loaded=5 skipped=9, 총 42개(아직 미실측). cqhci 모듈 적재는 driver 의존성 유지이며 eMMC CQE 활성화와 별개. **STEP 5-8-4 PASS**.
- 다음 STEP 5-8-5: 기존 Minicom 누적 UART 파일의 byte offset 및 device/inode를 MMC 명령 실행 직전에 별도 WSL 터미널 변수로 저장. 기존 COM12 객체에서 /bin/stage1-load mmc 실행 및 shell 반환코드 확인(PS single-quoted target command로 $? 보존), 모듈 적재/비동기 probe 로그 관찰. 반환 성공 후 /proc/partitions, /proc/mounts, /sys/class/mmc_host, /dev/mmc* 및 /proc/modules MMC 항목, 가능하면 mmc0:0001/cmdq_en 읽기 전용 조회. cmdq_en 미노출 자체는 CQE off 확증 아님. 해당 WSL 터미널에서 동일 inode 및 end offset 검증 후 시작 offset부터 snapshot 시점까지 새롭게 추가된 UART bytes 전체를 고유 파일로 보존, Windows 사본 cmp/SHA256 검증, 신규 로그만 대화 첨부. 원본 누적 로그는 보존. 이전 세션 CQE/FMP/SMU 오류를 이번 실측으로 혼합하지 않음. 예상 판정: loader/host/card 인식/CQE 활성화 여부/자동 partition scan을 독립 검증. 별도의 sector read는 후속 단계. 실패/정지 시 중복 load/재부팅하지 않고 신규 로그 수집. 현재 MMC load/CQE 동작/READ/GPT 복구 NOT TESTED. 기존 전원/UART/COM12 유지, eMMC 명시적 데이터 쓰기/마운트/flash/format/saveenv/DIP 변경 금지.

### STEP 5-8-5: No-CQE MMC 적재 및 14개 파티션 인식 성공 (2026-12-02 KST)

- 사용자 실제 WSL 실험 시작 전 UART offset=288188 B, device:inode=2096:39502, 원본 ~/soc-project/logs/uart/e850-uart-20261201_131551.log 확인. 이번 MMC 신규 UART 구간 snapshot/첨부는 아직 미제공. 이전 부팅 및 CQE 활성화 세션과 분리.
- 사용자 실제 COM12 /bin/stage1-load mmc 실행, MMC_LOAD_RC=0 및 / # prompt 반환. **MMC loader 실행 PASS**. 실제 신규 모듈 수(예상 5개), loader END/probe 상세는 이번 신규 UART 로그 또는 /proc/modules 재확인 필요.
- /proc/partitions 실제 mmcblk0 61071360 KiB(약 58.24 GiB), 사용자 영역 partition 14개 인식: p1=20480 KiB, p5=1024, p12=3686400, p13=307200, p14=102400, p15=102400, p16=30720, p17=40960, p18=40960, p19=20480, p20=512, p21=64, p22=16384, p24=56592336. /dev/mmcblk0 및 해당 14개 block devices, mmcblk0boot0/boot1, mmcblk0rpmb char device 존재 확인. 비연속 partition 번호를 오류 또는 손실로 단정하지 않으며 이전 U-Boot에서 인식된 14개 partition 개수와 일치. 정확한 GPT header/partition name/start/size/CRC 일치 여부는 후속 읽기 전용 검증 필요.
- /sys/class/mmc_host/mmc0 -> ../../devices/platform/12100000.dwmmc0/mmc_host/mmc0, mmc1 -> ../../devices/platform/13500000.dwmmc2/mmc_host/mmc1, 두 호스트 등록 확인. /proc/mounts는 rootfs/proc/sysfs/devtmpfs/configfs만 존재, eMMC mount 없음. 실제 MMC card sysfs /sys/bus/mmc/devices/mmc0:0001/cmdq_en 읽기 가능 및 값 0. **eMMC card command queue mode disabled 확인 PASS**, CQHCI host 초기화 생략 및 오류/경고 여부는 신규 UART로 추가 검증.
- 이전 CQE 활성화 조건에서는 eMMC block device는 인식되었으나 CQE cmd -110/sector0 READ/GPT scan 실패 및 사용자 partition 0개였음. 현재 support-cmdq 단일 DT 속성 제거, 동일 kernel/initramfs, runtime property 부재 확인 후 MMC load 성공 및 14개 partition device 생성. **No-CQE 조건에서 partition enumeration 복구 PASS**, CQE 경로 관련 강한 실험적 근거. 정확한 CQE failure mechanism 또는 FMP/SMU 실패 해결 여부는 미확정이며 이번 UART 원본 미제공. Partition scan 과정의 읽기 성공 근거와 명시적 sector0 dd read/GPT raw verification은 구분. 장시간 읽기 안정성/쓰기/파일시스템 및 영구 설치 미검증.
- 다음 STEP 5-8-5-1: 기존 WSL 터미널의 LOG/MMC_LOG_OFFSET/MMC_LOG_ID 변수 유지, 동일 inode 확인 후 byte 288188 이후부터 현재 END까지 신규 UART bytes 전체를 고유 snapshot에 저장, size/cmp/SHA256 확인 및 Windows Public 사본만 대화 첨부. 기존 raw 누적 로그 및 이전 부팅 로그 재첨부 불필요. 이번 로그에서 loader END, host/card mode, CQE 초기화/timeout/recovery 여부, FMP/SMU/access control/sysreg/io-coherency 경고 및 partition scan 결과를 독립 판정. 신규 UART 확인 이후 별도 read-only sector0/1 및 GPT metadata 검증 단계. 현재 추가 driver/DT 수정이나 재부팅 불필요. eMMC 명시적 write/mount/flash/format/saveenv/DIP 변경 금지. 기존 전원/UART/COM12/원본 유지, raw logs GitHub 미업로드.

### STEP 5-8-5-1: No-CQE MMC 신규 UART 분석 및 Alternate GPT 오류 확인 (2026-12-02 KST)

- 사용자 제공 이번 MMC 실험 단독 UART 텍스트 범위: 2057.885425s [stage1-loader] BEGIN mmc ~ 2058.431239s mmcblk0 partition list. 이전 CQE 활성화 세션 및 이전 boot 로그와 분리. 별도 export size/SHA256 출력은 미제공이므로 실제 제공 텍스트 기준으로 판정하며 raw snapshot hash를 추정하지 않음.
- cqhci, dw_mmc_exynos_fmp, dw_mmc, dw_mmc_pltfm, dw_mmc_exynos 순서로 각 OK, END mmc: loaded=5 skipped=9 (2058.362923s). 앞선 MMC_LOAD_RC=0 및 module plan과 일치. 신규 5개 적재 PASS, 기존 37개 기준 총 42개 예상(전체 /proc/modules 재조회는 미수행).
- 12100000.dwmmc0 host0 IRQ94, 13500000.dwmmc2 host1 IRQ95, DW MMC version 270a, IDMAC 64-bit address mode/internal DMA, 64-bit host data width/64-deep FIFO 초기화 메시지 확인. host1 card detect IRQ199 등록 및 pinctrl wake 설정 확인. host0 initial bus actual 390380 Hz, 이후 49968750 Hz 및 199875000 Hz (200 MHz request). mmc0 new HS400 Enhanced strobe MMC card at address 0001 (2058.382917s), mmcblk0 DP6DAB 58.2 GiB, boot0/boot1 각 4 MiB, rpmb 16 MiB char device 확인. 이전 cmdq_en=0 및 이번 UART에서 CQHCI version/CMDQ host enabled/Command Queue Engine enabled/cmd -110/CQE recovery 메시지 미관찰. **No-CQE 조건에서 HS400 ES 유지, CQE 우회 및 자동 partition enumeration PASS**. Host/card CQE 오류 근본 원인 및 장시간 안정성은 미확정.
- 이번에도 두 MMC host에서 sysreg regmap lookup failed, supports-highspeed deprecated, mmc-io-coherency node 미발견 및 mmc iocc not enable, FMP_SECURITY/SMU_INIT/RESUME SMC ret(-1), dw_mci_probe access control init failed(-1) 재현. host1 Unbalanced pm_runtime_enable 및 disable-wp deprecated도 존재. host0 fmp_mmc_init_crypt Exynos FMP Version 3.1.0 출력은 보안 초기화 성공 증거로 간주하지 않음. FMP/SMU 실패가 존재하는 상태에서도 이번 기본 partition scan 성공, 해당 실패가 기본 읽기 실패를 필연적으로 유발하지는 않음을 실험적으로 확인. FMP/SMU 보안 기능, sysreg/coherency 및 host1 실제 card I/O는 별도 미검증. 보안 설정 우회/임의 수정 금지.
- 새로 확인된 실제 GPT 경고: 2058.425539s "Alternate GPT is invalid, using primary GPT." 이후 2058.431239s "mmcblk0: p1 p5 p12 p13 p14 p15 p16 p17 p18 p19 p20 p21 p22 p24". **Primary GPT 기반 14개 partition 인식 PASS / Alternate GPT validation FAIL**. 이전 CQE 활성화 세션에서는 sector0 read 실패로 partition table 자체 읽기 실패. 이번 경고가 기존 eMMC GPT 상태에 기인하는지, backup 위치/CRC/geometry 문제인지, 읽기 데이터 문제인지 미확정. No-CQE 변경으로 GPT가 손상됐다는 증거 없음. 자동 GPT 읽기 성공과 explicit dd sector read 및 독립 GPT CRC 검증을 구분. GPT 복구/재작성/format/partition resize 금지.
- 다음 STEP 5-8-6: 기존 전원/COM12/Minicom 유지, WSL UART 현재 offset/device-inode 새로 기록(이번 read-only 실험 분리). Windows COM12에서 /sys/block/mmcblk0/size, queue/logical_block_size, /proc/mounts 확인. 512 B logical sector 및 예상 122142720 sectors 확인 시 LBA0/1 각각 dd if=/dev/mmcblk0 of=/dev/null bs=512 count=1 [skip=1] 및 반환코드 확인. Backup GPT header 후보 마지막 LBA 122142719 읽기는 geometry 검증 이후 별도 수행 가능하며 read 성공과 GPT 유효성을 구분. /sys/block/mmcblk0/mmcblk0p*/uevent,start,size로 읽기 전용 partition metadata 수집 및 기존 U-Boot layout과 비교 예정. 실패 시 추가 반복/재부팅 금지. eMMC write/mount/flash/format/saveenv/DIP 변경, GPT 복구 도구 실행 금지. raw log 원본 보존, 신규 UART만 분석. 영구 설치는 GPT/백업/읽기 안정성 확인 이후.

### STEP 5-8-6: No-CQE eMMC LBA0/LBA1 READ 검증 성공 (2026-12-02 KST)

- 사용자 실제 COM12에서 /sys/block/mmcblk0/size=122142720 및 queue/logical_block_size=512 확인. 512-byte sector 기준 user area capacity 62537072640 B(61071360 KiB, 약 58.24 GiB), 마지막 LBA 122142719. 기존 /proc/partitions 용량과 일치.
- 사용자 실제 dd if=/dev/mmcblk0 of=/dev/null bs=512 count=1 결과 1+0 records in/out, SECTOR0_READ_RC=0, shell prompt 정상 복귀. 이어 dd if=/dev/mmcblk0 of=/dev/null bs=512 skip=1 count=1 결과 1+0 records in/out, SECTOR1_READ_RC=0 및 prompt 정상 복귀. **STEP 5-8-6 Linux block device LBA0/LBA1 명시적 READ PASS**. 이전 CQE 활성화 세션 sector0 I/O failure와 대비되는 결과. 일반 buffered read이므로 cache bypass/물리 매체 재읽기/전 영역 안정성 검증으로 확대하지 않음. dd output은 /dev/null이며 명시적 eMMC 데이터 쓰기 없음.
- 앞서 runtime support-cmdq 부재, cmdq_en=0, 동일 HS400 ES/199875000 Hz 및 14개 partition enumeration/primary GPT scan 성공과 함께 CQE 관련 읽기 장애의 실험적 우회 성공으로 판단. 정확한 CQE failure mechanism 미확정. FMP/SMU SMC/access-control 오류 및 alternate GPT invalid 경고는 앞선 STEP 5-8-5-1에서 관찰된 미해결 사항. 이번 READ 실험의 WSL offset 및 신규 UART 출력은 미제공, 오류 로그 부재를 추가 주장하지 않음.
- 다음 STEP 5-8-6-1: 기존 WSL READ_LOG_OFFSET/READ_LOG_ID가 존재할 경우 동일 inode 및 end offset 검증, 이번 READ 신규 UART가 0 B인지 확인하거나 신규 bytes 전체만 고유 snapshot으로 저장/첨부. 변수 미설정 시 이번 READ 구간의 독립 로그 수집 불가로 기록하며 offset 추정 금지. 이후 별도 GPT header 읽기 전용 조사: 현재 geometry 기준 LBA0(PMBR), LBA1(primary GPT header), LBA122142719(물리 마지막 logical sector, alternate header 후보) 각각 512 B를 target RAM rootfs /tmp 고유 mktemp 파일로 dd, size guard, od -Ax -tx1 -v 전체 hex 출력 및 성공 marker 확인. 실제 primary header의 alternate_lba가 마지막 LBA와 다른 경우 후속 검증하며 현재 단계에서 위치나 CRC 원인 단정 금지. 실제 partition entry arrays 및 header/array CRC 독립 검증은 후속 단계. eMMC 데이터 쓰기/mount/flash/format/GPT repair/saveenv/DIP 변경 금지. 기존 COM12/전원/Minicom/UART 및 원본 보존. raw UART/sector data 무검토 GitHub 업로드 금지. 영구 설치 및 전체 읽기 안정성 미검증.

### STEP 5-8-6-1: GPT Header raw read 및 위치 불일치 확인 (2026-12-02 KST)

- 사용자 실제 WSL 이전 LBA0/1 READ 구간 동일 inode/offset 검증 및 New Bytes: 0 / No new UART messages 확인. 신규 GPT 실험 시작 offset 294466 B, device:inode 2096:39502. 이번 GPT read 이후 신규 UART 여부는 아직 미제공.
- 사용자 실제 COM12 D=$(mktemp -d /tmp/exp093-gpt.XXXXXX) 결과 /tmp/exp093-gpt.fMXiv2. dd if=/dev/mmcblk0 of="$D/lba-N.bin" bs=512 skip=N count=1, size 512 guard 및 od -Ax -tx1 -v를 LBA0/1/122142719에 대해 수행. 각 1+0 records in/out, 512 B 전체 hex 및 READ_OK, prompt 반환. **3개 sector raw read PASS**. 일반 buffered read이며 cache bypass 미검증. 출력은 target RAM rootfs, 명시적인 eMMC 데이터 쓰기 없음.
- 제공된 hex를 little-endian으로 직접 해석하고 host Python struct/zlib로 계산. LBA0 PMBR signature 55aa, protective type 0xee, starting LBA 1, size 122142718 sectors(현재 geometry의 기대 122142719보다 1 sector 작음; 원인 미확정). LBA1 EFI PART, revision 0x10000, header size 92, stored header CRC32 0xb1fdacdd; CRC field 0으로 처리한 92-byte 재계산값 0xb1fdacdd 일치. current_lba=1, alternate_lba=122142719, first_usable_lba=1024, last_usable_lba=122142686, entries_lba=2, number=24, entry_size=128, stored entry-array CRC32=0xb76c7246. 실제 entry array 3072 B/6 sectors LBA2~7의 독립 CRC 및 entry metadata 미검증.
- 제공된 마지막 LBA122142719의 전체 512-byte hex가 LBA1 내용과 동일. header CRC 자체는 동일하게 유효하나 last-LBA 위치에서 current_lba=1, alternate_lba=122142719, entries_lba=2로 자기 위치/상대 위치/array 배치가 정상 backup header와 불일치. **읽어온 alternate header의 구조적 유효성 FAIL**, 앞선 Linux Alternate GPT is invalid, using primary GPT 경고 설명 가능. 실제 media에 primary header가 중복 기록된 것인지 읽기/주소 매핑 경로에서 동일 데이터가 반환된 것인지는 미확정. 제공 hex 기준 host 계산 SHA256: PMBR d45bce74eb14f65d98d9fb5449937abc7367e79bc59f0c78ea14cc2d442f7f30, primary/last header 각각 98879192ace274b2537c0c591a9afad4e0798c440a62afc87914cea736dd6344. Target file hash 비교 예정. Raw bytes/식별 데이터 GitHub 미업로드.
- 다음 STEP 5-8-6-2: WSL GPT_LOG_OFFSET 이후 신규 UART 확인 및 다음 구간 offset 기록. COM12 현재 RAM directory 유지, 기존 3개 sector sha256sum 확인, read-only dd로 primary entry array LBA2~7(3072 B) 및 last usable 뒤의 LBA122142687~122142719(33 sectors, 16896 B) RAM snapshot 확보. size guard 및 SHA256, primary entry array 전체 hex 제공, tail snapshot의 마지막 sector를 RAM에서 분리하여 기존 last header와 hash 비교. 6-sector array 후보 tail 앞 6개/마지막 header 직전 6개 hash 조회 가능; 위치는 후보일 뿐 유효 backup array 확정 아님. primary entry array CRC 및 partition extent/name 검증 이후 backup array/읽기 안정성/independent path 검토. 기존 원본/전원/UART/COM12 유지. GPT repair/rewrite, eMMC write/mount/flash/format/saveenv/DIP 변경 금지. 영구 설치 및 security 기능 미검증.

### STEP 5-8-6-2: Primary GPT Entry Array CRC 및 24개 Entry 분석 (2026-12-02 KST)

- 사용자 실제 WSL GPT Header READ 구간 신규 UART 0 B, 다음 GPT_ARRAY_LOG_OFFSET=294466 B/device:inode=2096:39502 확인. 이번 array capture 이후 UART delta는 아직 미제공. 첨부 PowerShell 텍스트 원본 13553 B/234 splitlines, SHA256 7bd67625eb93159028f8a448f0ab640a5d822aa5f68b3250a8d45fb0b372b3b5. raw text는 GitHub 미업로드.
- 사용자 실제 COM12 기존 RAM 파일 SHA256 확인: LBA0 d45bce74eb14f65d98d9fb5449937abc7367e79bc59f0c78ea14cc2d442f7f30, LBA1 및 last LBA122142719 각각 98879192ace274b2537c0c591a9afad4e0798c440a62afc87914cea736dd6344. 이전 제공 hex 독립 해석과 일치. Primary entries LBA2~7 dd 6+0 in/out, size guard=3072, PRIMARY_ARRAY_CAPTURE_OK, sha256sum 0537d791c15dd381a9deb8ebc5889bdd42ad437154283b0ca3c250d80f53cdc0. 첨부 od hex 192행 주소 0x000~0xbf0 연속/행당16B 검증 및 Python으로 3072 B 복원, SHA256 동일, zlib.crc32=0xb76c7246으로 primary GPT header 저장 array CRC와 일치. **Primary header/entry array CRC32 PASS**. CRC 일치가 GPT 전체 표준 적합성/파일시스템/실제 파티션 내용 무결성까지 의미하지 않음.
- 사용자 실제 tail LBA122142687~122142719 dd 33+0 records, 16896 B size guard, TAIL_CAPTURE_OK, SHA256 e8b08c49c1c2c37b63b20a30a55538a723b58ace47731fa05ba954c1230f2fdf. RAM tail-33.bin의 마지막 sector SHA256 및 별도 last sector read SHA256이 LBA1과 모두 동일. 연속/단일 buffered read 결과 일치, 독립 physical read/address mapping 또는 실제 매체 중복 저장 확증은 아님. Tail 전체 hex/바이너리는 미제공이므로 tail hash 독립 재계산/backup array CRC 검증은 미수행.
- Python struct <QQQ 및 UTF-16LE로 24개 entry 실제 decode, 아래는 index/name/start LBA/end LBA/Type GUID nonzero 여부. 번호는 GPT slot index이며 Linux device 번호와 일치:
  - 1 efs 1024~41983 nonzero
  - 2 env 41984~42015 zero
  - 3 kernel 42016~103455 zero
  - 4 ramdisk 103456~156703 zero
  - 5 dtbo 156704~158751 nonzero
  - 6 ldfw 158752~166783 zero
  - 7 keystorage 166784~166799 zero
  - 8 tzsw 166800~168847 zero
  - 9 harx 168848~172943 zero
  - 10 harx_rkp 172944~177039 zero
  - 11 logo 177040~258959 zero
  - 12 super 258960~7631759 nonzero
  - 13 cache 7631760~8246159 nonzero
  - 14 modem 8246160~8450959 nonzero
  - 15 boot 8450960~8655759 nonzero
  - 16 persist 8655760~8717199 nonzero
  - 17 recovery 8717200~8799119 nonzero
  - 18 misc 8799120~8881039 nonzero
  - 19 mnv 8881040~8921999 nonzero
  - 20 frp 8922000~8923023 nonzero
  - 21 vbmeta 8923024~8923151 nonzero
  - 22 metadata 8923152~8955919 nonzero
  - 23 dtb 8955920~8957967 zero
  - 24 userdata 8957968~122142639 nonzero
- 24개 기록된 extent가 first usable 1024부터 연속, overlap 없음, 마지막 end=122142639으로 last usable 122142686까지 47 sectors 남음. Nonzero Type GUID 14개(ASCII EXYNOSPARTITION + NUL), zero Type GUID 10개는 Linux GPT parser의 unused entry 취급과 실제 /proc/partitions 미생성 번호(2/3/4/6/7/8/9/10/11/23) 정확히 일치. Zero Type에도 name/unique identifier/start/end 값 존재. 제조사 의도/실제 raw data 용도는 미확정, free space로 간주하거나 임의 수정 금지. 14개 노출 partition extent 크기도 이전 /proc/partitions와 일치. **STEP 5-8-6-2 primary GPT entry integrity 및 partition inventory PASS / alternate header 구조 FAIL 유지 / backup array 미검증**.
- 다음 STEP 5-8-6-3: WSL GPT_ARRAY_LOG_OFFSET 이후 이번 array READ delta UART 확인. 이미 RAM에 확보한 primary-entries.bin 및 tail-33.bin을 사용하여 tail header 이전 32-sector 영역 내 연속 6-sector 후보 27개(offset 0~26, LBA122142687~122142713 시작)를 SHA256 비교, 정확한 primary array 사본 존재/위치 확인. 모든 window hash 및 matching LBA 출력, 실제 eMMC 추가 READ 없음. 이후 RAM metadata 파일 5개 외부 host 백업 및 필요 시 cache-bypass/독립 읽기 경로, vendor GPT 생성 코드 조사 예정. Backup header를 수정하지 않고 alternate array 후보를 식별하며, match 부재 시 tail 내 exact copy 미발견으로만 판정. GPT repair/rewrite, eMMC write/mount/flash/format/saveenv/DIP 변경 금지. 현재 COM12/전원/UART/원본 유지. FMP/SMU 및 전체 read stability/영구 설치 미검증.

### STEP 5-8-6-3: Backup GPT Entry Array 동일 사본 확인 (2026-12-02 KST)

- 사용자 실제 WSL GPT Array READ UART Evidence: New Bytes: 0, No new UART messages. 이전 GPT_ARRAY_LOG_OFFSET=294466 B/device:inode=2096:39502에서 신규 UART 없음 확인. UART 메시지 부재는 캡처 범위의 관찰이며 전체 I/O 안정성 확증 아님.
- 사용자 실제 COM12에서 RAM /tmp/exp093-gpt.fMXiv2의 primary-entries.bin(3072 B) 및 tail-33.bin(16896 B) 대상으로 27개의 연속 6-sector 후보(offset 0~26, start LBA122142687~122142713)를 순차 SHA256 계산. 모든 후보 출력, PRIMARY_ARRAY_MATCH_LBA=122142713, MATCH_COUNT=1, TAIL_SCAN_COMPLETE 및 shell 정상 복귀. **STEP 5-8-6-3 RAM tail 내 primary entry array exact-match 사본 식별 PASS**. 검사 과정은 RAM 파일만 읽고 임시 RAM window 파일을 사용, eMMC 추가 READ/write 없음.
- LBA122142687~122142707 시작의 21개 window가 모두 SHA256 e80232b4d18d0bb7e794be263ba937626f383f9917d4b8a737ba893a8f752293. Host에서 3072 B zero buffer SHA256 직접 재계산 및 일치 확인. 겹치는 window union LBA122142687~122142712 (26 sectors, 13312 B)는 확보된 tail snapshot상 zero-filled로 판단. 이어지는 5개 window(122142708~122142712)는 서로 다른 SHA, 마지막 window 122142713~122142718은 primary array SHA256 0537d791c15dd381a9deb8ebc5889bdd42ad437154283b0ca3c250d80f53cdc0과 일치. Primary array의 이전 독립 CRC32 0xb76c7246과 동일 데이터임을 강하게 뒷받침하나 backup array raw bytes의 독립 CRC 계산은 아직 미수행.
- 현재 확보된 데이터: primary header LBA1/current=1/alternate=122142719/entries_lba=2, primary entries LBA2~7; tail 26 zero sectors, backup entries LBA122142713~122142718, last header LBA122142719는 primary header와 동일하여 current/alternate 및 entry-array LBA 불일치. **Primary header/array CRC PASS, backup entry array exact-copy hash PASS, alternate header 구조 FAIL 유지**. PMBR size 1-sector 차이와 vendor-specific zero-type entries 등은 별도 유지. 제조사 GPT 생성 방식, 실제 media 내용 vs read-path 문제 및 발생 시점 미확정. Backup header 외 다른 문제가 없다고 단정하지 않음. 독립 cache-bypass/physical media 확인 미수행. 기존 eMMC 데이터/boot metadata 보존, GPT repair/rewrite 금지.
- 다음 STEP 5-8-7: RAM에 확보한 5개 파일(lba-0.bin, lba-1.bin, lba-122142719.bin, primary-entries.bin, tail-33.bin; 합계 21504 B, 마지막 header 중복 포함)을 기존 COM12 통해 Windows 사용자 홈의 고유 backup directory로 전송. 검증된 od -Ax -tx1 -v 출력과 marker/offset/size 검증, host SHA256을 기존 target SHA256과 대조한 뒤 binary 저장/파일 재해시. 이전 raw sector/array read 결과의 RAM snapshot 백업으로서 전체 eMMC/boot partition/payload backup 아님. 실제 backup 성공 및 backup entry CRC host 재계산은 아직 미수행. 기존 COM12/전원/UART 유지, target eMMC 추가 READ/write/mount/flash/format/GPT repair/saveenv/DIP 변경 금지. GitHub raw data 미업로드. 이후 읽기 안정성/독립 경로와 vendor layout 조사 후 설치 대상 결정.

### STEP 5-8-7: GPT Metadata Windows 호스트 백업 성공 (2026-12-02 KST)

- 사용자 실제 Windows PowerShell COM12 IsOpen=True 유지, 기존 target RAM /tmp/exp093-gpt.fMXiv2 및 Windows 사용자 홈 E85096-GPT-Backup-20261202-115334 신규 디렉터리 생성 확인. 사용자 환경에서 PowerShell은 반드시 한 줄씩 실행할 수 있는 명령으로 제공해야 함. Save-E850File 함수도 single-line 정의 및 파일별 개별 실행 방식으로 수정하여 실제 성공.
- SerialPort NewLine LF/ReadTimeout 15000 ms, 파일별 고유 BEGIN/END marker, BusyBox od -Ax -tx1 -v, 16-byte 행/연속 offset/final offset/size/SHA256 guard 기반 RAM 파일 binary 복원. Windows 저장 후 Get-FileHash 재검증. 사용자 실제 5개 파일 각각 PASS, 디렉터리 listing과 최종 Get-FileHash/Sum 확인:
  - lba-0.bin 512 B SHA256 d45bce74eb14f65d98d9fb5449937abc7367e79bc59f0c78ea14cc2d442f7f30
  - lba-1.bin 512 B SHA256 98879192ace274b2537c0c591a9afad4e0798c440a62afc87914cea736dd6344
  - lba-122142719.bin 512 B SHA256 98879192ace274b2537c0c591a9afad4e0798c440a62afc87914cea736dd6344
  - primary-entries.bin 3072 B SHA256 0537d791c15dd381a9deb8ebc5889bdd42ad437154283b0ca3c250d80f53cdc0
  - tail-33.bin 16896 B SHA256 e8b08c49c1c2c37b63b20a30a55538a723b58ace47731fa05ba954c1230f2fdf
- 합계 21504 B(마지막 header 중복 포함), target에서 이전에 확보한 SHA256과 Windows 실제 저장 파일 5/5 일치. **STEP 5-8-7 GPT metadata host backup 및 COM12 RAM-to-host binary transfer PASS**. 2026-12-02 11:53~11:54 파일 생성 시각, 정확한 순수 전송 시간/throughput은 미측정. 백업은 기존 RAM metadata snapshot의 보존이며 전체 eMMC/boot0/boot1/RPMB/partition payload backup 또는 독립 physical read 검증 아님. eMMC 추가 read/write 없이 RAM 파일만 전송, raw 데이터/개인 경로 전체는 GitHub 미업로드.
- 다음 STEP 5-8-8: Windows에 백업한 실제 파일을 WSL Python 표준 라이브러리로 읽기 전용 독립 검증. 5개 size/SHA256 확인, primary/alternate header CRC 재계산, primary array CRC 및 tail offset 26*512의 3072-byte backup array CRC 직접 계산, primary/backup array exact equality, tail 앞 26 sectors zero, tail 마지막 header와 기존 last header 일치 검증. 현재 알려진 alternate header current/alternate/entries LBA 불일치는 의도적으로 FAIL 유지, PMBR size 1-sector 차이 및 zero-type vendor entries 유지. 이어 기존 COM12에서 /bin/busybox dd --help를 한 줄씩 조회하여 iflag=direct 등 cache-bypass 읽기 지원 여부 확인, 해당 옵션의 실제 사용/성공은 다음 별도 검증. 현재 GPT backup 후에도 기존 eMMC 전체 읽기 안정성, GPT 제조사 원인/FMP/SMU 및 영구 설치 미검증. 기존 전원/UART/COM12 및 백업 보존, GPT repair/eMMC write/mount/flash/format/saveenv/DIP 변경/임의 재부팅 금지.

### STEP 5-8-8: Host GPT 독립 검증 및 Direct I/O 준비 (2026-12-02 KST)

- 사용자 실제 WSL에서 긴 heredoc 대신 제공된 verify_gpt.py를 Windows Public 경로에서 python3로 실행. 기존 Windows 백업 디렉터리 E85096-GPT-Backup-20261202-115334의 5개 파일 크기/SHA256 PASS. Primary/Backup header stored/calculated CRC b1fdacdd 모두 일치, primary current=1/alternate=122142719/entries=2 위치 모두 True, backup 동일 primary header 내용으로 location/alternate/array LBA 모두 False. Primary/Backup entry array CRC b76c7246 모두 일치, Array Equal/Tail Zero Area/Header Equal/Tail Header Match 모두 True. **STEP 5-8-8 host backup 및 양쪽 array 독립 CRC/equality PASS**, backup header 구조 FAIL 유지. GPT 전체 표준 적합성/실제 매체 상태/장시간 안정성은 미검증. Host 파일 검증만 수행, eMMC 접근/복구 없음.
- 사용자 실제 COM12 /bin/busybox dd --help: BusyBox v1.30.1, iflag=skip_bytes|fullblock, iflag=direct 미지원 목록 확인. 일반 buffered dd로 cache bypass 보장 불가. drop_caches/flushbufs 등 전체 시스템 변경 대신 read-only O_DIRECT AArch64 user-space helper 사용 결정. WSL 및 PowerShell 긴 코드 붙여넣기 어려움에 따라 긴 코드는 별도 파일 제공, 실행 명령은 짧은 한 줄씩 제공.
- 다음 STEP 5-8-9-1 준비: E850-DirectRead.zip(5198 B, SHA256 7ef854bc0860ef46ed61786c391d92e9d8c80091c817728af3a0817771064c15) 제공. e850-direct-read.c, clang/lld로 빌드한 static freestanding ARM64 ELF(4744 B SHA256 bbaa4724f2d7915927faffafa7dceb28947e6fe2facf9735df56a38ac297568d), upload-direct-read.ps1, README. ELF build -Wall -Wextra -Werror 및 readelf/file inspection PASS, AArch64 Linux syscall numbers/arm64 O_DIRECT ABI와 block ioctl 확인, no dynamic loader, 4096-aligned buffers. 고정 /dev/mmcblk0 O_RDONLY|O_DIRECT open, F_GETFL read-only/direct 확인, geometry BLKGETSIZE64=62537072640/BLKSSZGET=512 guard, pread64 first/last 4096 B each, stdout binary 8192 B on success, stderr diagnostics. 실제 ARM64 실행 미검증. PowerShell script는 기존 open COM12와 local ELF size/hash guard, target RAM /tmp/exp093-gpt.fMXiv2/e850-direct-read.elf noclobber 생성, 기존 검증된 octal printf 128 B chunk upload 방식, 고유 marker/RC/size/SHA256 검증 및 chmod700만 수행. Helper 실행 안 함. 새 uploader의 실기 실행 및 PowerShell syntax runtime validation 미수행. 실행 정책 오류 시 정책 변경 없이 오류 확인. 원본 사용자 데이터 및 GPT backup 보존.
- 다음 사용자 수행은 zip을 Windows Public에 풀고 기존 COM12로 uploader 1줄 실행 후 transfer PASS/실측 hash 확인까지. 별도 STEP 5-8-9-2에서 UART offset/inode 기록, O_DIRECT first/last read를 RAM file로만 redirect 및 기존 GPT backup 데이터 비교 예정. O_DIRECT는 Linux page cache 우회이며 eMMC 내부 cache bypass 또는 전 영역 안정성 보장 아님. eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/임의 재부팅 금지. 기존 전원/UART/COM12/백업 유지. 새 helper/uploader raw artifact GitHub 미업로드; FMP/SMU 및 backup GPT 구조 문제 유지.

### STEP 5-8-9-1: AArch64 Direct READ helper RAM 전송 성공 (2026-12-02 KST)

- 사용자 실제 Windows Public E850-DirectRead 압축 해제 결과 e850-direct-read.c 3607 B, e850-direct-read.elf 4744 B, README.txt 1264 B, upload-direct-read.ps1 2440 B. 기존 COM12 $p로 upload-direct-read.ps1 -Port $p 실행 결과 Local ELF size and SHA256: PASS, target RAM /tmp/exp093-gpt.fMXiv2/e850-direct-read.elf SHA256 bbaa4724f2d7915927faffafa7dceb28947e6fe2facf9735df56a38ac297568d, RAM Helper Transfer: PASS, Helper has NOT been executed. **STEP 5-8-9-1 uploader 및 RAM binary transfer PASS**. 실제 O_DIRECT 실행/읽기 성공은 아직 미검증. 전송 과정 eMMC 접근/쓰기 없음.
- 제공 zip의 실제 C source/README/ELF hash 재확인. Helper 고정 /dev/mmcblk0 O_RDONLY|O_DIRECT, F_GETFL, BLKGETSIZE64/BLKSSZGET guard, 4 KiB aligned buffer 및 pread64 first/last 4 KiB, stdout binary 8192 B, stderr diagnostics. 현재 known geometry 62537072640 B/512 B, LBA0~7 및 122142712~122142719만 읽음.
- STEP 5-8-9-2 기대값 독립 계산: 이전 사용자 제공 PMBR/primary header hex 및 실제 첨부 array 192행(3072 B)을 복원, tail zero 26 sectors + primary array copy + last header로 tail 재구성. 각각의 SHA256을 사용자 실제 host backup size/hash와 대조하여 4개 재구성 파일 모두 일치. First 4096 B SHA256 29c1f5a2a3070f72c503209bcd04f7973808112f2da5befcf4cee0eb80292d98, last 4096 B SHA256 dc44a40c1d75d6e16eadff98547078ba404e8f0cb92c139b8291fcc844af2c5b, concatenated 8192 B SHA256 6fad9ab448b37709a2a26ac5259d152088efedbbad02aa300b87974d88ca6761. 이 값들은 이전 검증된 snapshot 기반 기대값이지 이번 direct-read 실측값이 아님.
- 다음 STEP 5-8-9-2: WSL 기존 UART LOG의 DIRECT_LOG_OFFSET/ID 짧은 개별 명령으로 기록. COM12에서 D=/tmp/exp093-gpt.fMXiv2 guard 및 set -C로 RAM output direct-first-last.bin 신규 생성만 허용하고 helper stdout redirect. O_DIRECT=ON O_RDONLY=ON, DIRECT_READ_OK bytes=8192 및 DIRECT_READ_RC=0 확인 후 wc -c, SHA256 expected와 비교. 실패/timeout/short read/hash 불일치 시 재실행/overwrite 금지, 신규 UART 구간만 수집. 실제 O_DIRECT는 Linux page cache 우회 시험이며 eMMC 내부 cache/전체 device stability 및 독립 U-Boot read 검증 아님. FMP/SMU 및 alternate GPT 구조 미해결. 기존 전원/COM12/UART/host backup 유지, eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/재부팅 금지. PowerShell/WSL 짧은 한 줄씩 제공.

### STEP 5-8-9-2: No-CQE eMMC Direct READ 검증 성공 (2026-12-02 KST)

- 사용자 실제 WSL DIRECT_LOG_OFFSET=294658 B, DIRECT_LOG_ID=2096:39502. 실험 종료 stat 동일 2096:39502 294658, tail offset+1 출력 없음. **이번 Direct READ 구간 신규 UART 0 B**. 이전 GPT 실험 시작/종료 확인 offset 294466과의 차이 192 B는 이번 Direct READ 시작 전 발생한 구간이며 원문 미제공으로 이번 실험 오류 여부에 포함하지 않음.
- 사용자 실제 COM12 기존 RAM helper 실행: (set -C; "$D/e850-direct-read.elf" > "$D/direct-first-last.bin"); echo DIRECT_READ_RC=$? 결과 O_DIRECT=ON O_RDONLY=ON, DIRECT_READ_OK bytes=8192, DIRECT_READ_RC=0 및 shell 복귀. 기존 helper의 fixed geometry guard/first-last pread64 완료 marker와 일치. wc -c=8192 B, target SHA256=6fad9ab448b37709a2a26ac5259d152088efedbbad02aa300b87974d88ca6761로 이전 metadata snapshot에서 계산한 기대값과 정확히 일치. **STEP 5-8-9-2 O_RDONLY|O_DIRECT first/last 4 KiB READ 및 snapshot equality PASS**. 읽은 LBA0~7, 122142712~122142719에서 buffered/direct 결과 일치. eMMC 데이터 쓰기 없이 RAM에 새 파일만 생성.
- Linux page cache 우회에서도 동일 alternate header 내용 반환, page cache에만 남은 오류 가능성 감소. eMMC 내부 cache, controller/address mapping, 독립 U-Boot read 및 제조사 GPT 생성 원인 미검증. GPT primary header/양쪽 entry arrays 검증 및 host backup 완료 상태, alternate header 구조/FMP/SMU 초기화 문제 미해결. 이번 신규 UART에 해당 오류 재발이 관찰됐다고 주장하지 않음. 전체 저장 영역/장시간 안정성/쓰기 기능/영구 설치 미검증.
- 다음 STEP 5-8-10: 변경 없는 현재 No-CQE HS400 ES 상태에서 read-only 분산 영역 sample test. WSL 동일 LOG 신규 offset/inode 기록, COM12 /proc/mounts 및 /sys/block/mmcblk0/stat 전후 수집. BusyBox dd if=/dev/mmcblk0 of=/dev/null bs=1M count=64 (start offset 0 MiB), skip=32768 count=64 (32 GiB), skip=57344 count=64 (56 GiB) 3개 개별 실행, 각 64+0 records in/out 및 RC=0 검증. 합계 192 MiB=393216 sectors logical reads; Linux block stat field3 sectors read delta 및 field7 sectors written delta 확인(캐시/다른 요청 영향 고려, 정확한 delta를 선단정하지 않음). 1 MiB=1048576 B, geometry 범위 내, 앞쪽 메타데이터/파티션 영역과 중후반 userdata 내 표본. 일반 buffered sequential read sample이며 전체 eMMC scan 또는 direct I/O 전 영역 시험 아님; output /dev/null, 원본에 명시적 쓰기 없음. UART 신규 구간만 분리 분석. 실패/timeout 시 반복 금지. 다음 영구 설치 방안은 기존 boot/partition 보존 및 실제 recovery/backup 계획 검토 후 결정. WSL/PowerShell 명령 짧은 한 줄씩 제공. 기존 전원/COM12/UART/호스트 backup 유지, eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/임의 reboot 금지.

### STEP 5-8-10: eMMC 분산 영역 192 MiB READ 검증 성공 (2026-12-02 KST)

- 사용자 실제 WSL SAMPLE_LOG_OFFSET=294658 B, SAMPLE_LOG_ID=2096:39502, 종료 stat 동일 inode/offset 및 tail offset+1 출력 없음. 이번 sample READ 신규 UART 0 B. 이전 부팅/초기화 오류 로그와 분리.
- 사용자 실제 COM12 /proc/mounts rootfs/proc/sysfs/devtmpfs/configfs만 확인, eMMC mount 없음. BusyBox dd if=/dev/mmcblk0 of=/dev/null bs=1M count=64, skip=32768 count=64, skip=57344 count=64의 세 분산 표본(0/32/56 GiB 시작 위치, 각 64 MiB) 모두 64+0 records in/out, FIRST_READ_RC=0/MID_READ_RC=0/LAST_READ_RC=0 및 shell 정상 복귀. 명시적 READ 합계 201326592 B=192 MiB=393216 sectors. **STEP 5-8-10 distributed buffered READ sample PASS**.
- 실제 /sys/block/mmcblk0/stat 전 12 0 240 6 0 0 0 0 0 36 6 0 0 0 0 0 0, 후 399 0 396528 1093 0 0 0 0 0 780 1093 0 0 0 0 0 0. 완료 READ 요청 +387, READ sectors +396288 (=202899456 B=193.5 MiB), 누적 READ time +1087 ms, I/O active time +744 ms, write completed/sector/discard/flush delta 모두 0, inflight 0 전후. 명시적 읽기보다 3072 sectors(1.5 MiB) 증가, read-ahead 등 가능한 원인이나 확정 아님. 통계 시간은 wall-clock elapsed가 아니므로 throughput 미산출. mmcblk0 block statistics의 write delta 0으로 관찰 범위 내 user-area block write 없음, eMMC 내부 동작/별도 hardware partitions까지 보증하지 않음.
- 기존 No-CQE 동일 HS400 ES 조건의 GPT first/last 4 KiB direct read PASS 및 이번 분산 buffered read PASS를 근거로 basic eMMC read bring-up의 시험 범위 내 성공 판정. 전 영역 scan/장시간 반복/쓰기/FS mount/영구 boot 미검증, 192 MiB는 전체 58.24 GiB의 약 0.32% 표본. Alternate GPT 구조 및 FMP/SMU 초기화 문제는 이전 실제 로그의 미해결 사항이며 이번 신규 UART에서 재발 관찰한 것이 아님.
- 다음 STEP 5-9-1: 영구 설치 전 데이터 보존/백업 경로 및 filesystem 지원 조사. WSL 기존 linux510-out-base .config의 USB_CONFIGFS_MASS_STORAGE/USB_F_MASS_STORAGE/USB_LIBCOMPOSITE, EXT4_FS/FAT_FS/VFAT_FS 확인, usb_f_mass_storage.ko 산출물 조회, df -h "$HOME" /mnt/c 용량 확인. COM12 기존 USB gadget configfs 이름/boot0/boot1 size/force_ro 조회만 수행. 기존 RAM boot 경로 보존, Windows/WSL로 대용량 eMMC read-only backup 전송 경로(USB mass storage ro=1 후보)의 실제 지원/실행 및 충분한 host disk capacity 미확인. 외부 boot media 가능성도 후속 검토. USB gadget 변경/UMS bind/자동 mount 및 eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/재부팅 금지. 실제 설치 대상/백업 및 복구 방식 결정 이전에 기존 boot metadata 및 partition payload 보존. 사용자 WSL/PowerShell 명령은 짧은 한 줄 단위로만 제공, 긴 코드 필요 시 파일로 제공.

### STEP 5-9-1: USB Mass Storage 및 백업 저장 공간 사전 조사 (2026-12-02 KST)

- 사용자 실제 WSL linux510-out-base .config 조회 CONFIG_USB_LIBCOMPOSITE=y, CONFIG_USB_F_MASS_STORAGE=y, CONFIG_USB_CONFIGFS_MASS_STORAGE=y, CONFIG_EXT4_FS=y, CONFIG_FAT_FS=y, CONFIG_VFAT_FS=y. find . -name usb_f_mass_storage.ko 결과 없음. Built-in 설정과 일치하며 별도 module 부재 자체는 오류가 아님. **설정 수준의 USB mass storage/FS 지원 확인 PASS**, runtime configfs mass_storage function 생성/USB enumeration/host read-only export는 미검증.
- 사용자 실제 df -h "$HOME" /mnt/c: WSL /dev/sdd 1007G total/14G used/942G available/2%; C: 222G total/211G used/12G available/95%. WSL 논리 여유 공간과 Windows 물리 backing storage를 구분. WSL ext4.vhdx 실제 위치 및 다른 Windows volume 용량 미확인. 현재 C: 여유로 raw backup 불가, VHDX가 C:에 있다면 WSL home 대용량 저장도 host disk-full 위험. eMMC user area 62537072640 B (58.2421875 GiB) + boot0/boot1 각 4194304 B =62545461248 B (58.25 GiB) raw backup minimum, 추가 작업 공간 별도 필요. RPMB는 일반 raw block image backup 대상과 구분하며 접근/백업 미수행. 압축 효과는 미검증으로 storage 부족 해소 가정 금지.
- 사용자 실제 COM12 /sys/block/mmcblk0boot*/size=8192/8192 (512-byte units, each 4 MiB), force_ro=1/1. 기존 boot partition Linux force-ro 상태 유지. ConfigFS /sys/kernel/config/usb_gadget 아래 e850stage1 하나 존재. **조회 PASS**, boot payload backup 및 read-only mass-storage export는 미수행. 기존 active USB ACM 변경/UDC unbind 시 COM12 단절 가능하므로 현재 변경 금지.
- 다음 STEP 5-9-2: Windows PowerShell에서 HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss\* DistributionName/BasePath 조회 및 Get-Volume DriveLetter/FileSystem/Size/SizeRemaining 조회로 실제 backing volume/free space 확인. COM12 기존 e850stage1의 UDC, functions, configs symlink 구조, /sys/block/mmcblk0/ro 조회만 수행. 충분한 backup destination 및 COM12 단절 시 제어/복구 경로 확보 전 UDC unbind/bind, mass_storage function 생성 및 backing device 설정 금지. 최소 58.25 GiB raw backup 및 여유 headroom 확보 검토(실무 권고 70~80 GiB 이상, 필요량은 후속 artifact 규모에 따라 달라짐). 저장공간 해결 불가 시 외부 저장매체 또는 RAM boot 기반 OV5647 우선 진행을 대안으로 검토하되 사용자 승인 없이 영구 설치 목표 변경하지 않음. 기존 No-CQE RAM boot/COM12/전원/원본/host GPT backup 유지. eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/재부팅 금지. 짧은 한 줄 명령으로만 제공.

### STEP 5-9-2: D 드라이브 백업 용량 확인 (2026-12-02 KST)

- 사용자 지적에 따라 C: 정리 또는 WSL VHDX 이동이 아닌 D: 직접 저장 경로 검토. 실제 WSL df -h /mnt/d 결과 D:\ 586G total, 34G used, 553G available, 6%, /mnt/d mounted. Windows Get-Volume -DriveLetter D 결과 NTFS, Fixed, Healthy, OperationalStatus OK, SizeRemaining 552.12 GB, Size 585.94 GB (PowerShell 표시는 1024 기반 단위). WSL/Windows 표시 차이는 반올림 수준.
- **STEP 5-9-2 호스트 backup destination capacity PASS**. 기존 eMMC user area 62537072640 B 및 boot0/1 각 4194304 B 합계 62545461248 B=58.25 GiB raw 이미지 저장에 충분. 현재 수치 기준 백업 후 약 493.87 GiB 여유 예상(기타 사용량/metadata 변화 제외). 기존 C: 12G 여유 부족 이슈는 D: 직접 저장 경로로 우회 가능, WSL VHDX 이전 불필요. 실제 backup 파일 생성, D: 쓰기 시험, raw export 및 payload backup은 아직 미수행.
- 다음 STEP 5-9-3: WSL mkdir -p /mnt/d/soc-project/backups 및 ls -ld/df -h로 backup parent directory 준비와 free space 재확인. COM12 기존 gadget e850stage1의 UDC/functions/configs 상세, mmcblk0 ro 및 /proc/mounts 조회. 이전 제안한 USB gadget 상세 조회는 아직 결과 미제공으로 별도 진행. 현재 ACM 연결 유지 및 복구 경로 평가 후 read-only mass storage 기능 시험 설계. UDC unbind/rebind와 Windows 자동 mount/write를 방지할 제어 계획 확정 전 실제 eMMC backing LUN 노출 금지. USBIPD로 composite device 전달 시 COM12 단절 가능성 고려. 기존 GPT metadata host backup/전원/UART/COM12 및 force_ro 보존. eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/재부팅 금지. 모든 WSL/PowerShell 명령은 짧은 한 줄 단위. 긴 script는 별도 파일 제공.

### STEP 5-9-3: D 드라이브 백업 경로 및 활성 USB Gadget 확인 (2026-12-02 KST)

- 사용자 실제 WSL mkdir -p /mnt/d/soc-project/backups 및 ls -ld 성공, 디렉터리 존재 확인. 이전 D: NTFS 여유 552.12 GiB와 함께 backup destination 준비 PASS. 실제 image 생성/대용량 write 시험은 미수행.
- 사용자 실제 COM12 ConfigFS e850stage1/UDC=13600000.dwc3, functions에 acm.usb0 한 개, configs/*/의 acm.usb0 symlink가 기존 function을 가리킴. Configuration directory 이름 자체는 이번 listing에서 미확인. /sys/block/mmcblk0/ro=0(user area Linux write 가능 상태이며 write 발생 증거 아님), /proc/mounts rootfs/proc/sysfs/devtmpfs/configfs만 존재, eMMC 미마운트. **STEP 5-9-3 조회 및 backup path 준비 PASS**, 기존 ACM 정상 유지. Runtime mass storage 미검증.
- 다음 STEP 5-9-4: 먼저 실제 eMMC 대신 기존 target RAM directory /tmp/exp093-gpt.fMXiv2에 1 MiB zero-filled ums-test.bin 신규 생성(set -C shell redirect로 overwrite 방지), size=1048576 및 SHA256=30e14955ebf1352266dc2ff8067e68104607e750abb9d3b36582b8af909fcb58 (host zero-buffer 계산 기대값) 확인. 기존 active gadget 아래 unlinked mass_storage.backup function instance만 mkdir, lun.0/ro=1 설정 및 readback 이후 RAM backing file 지정, ro/file readback 확인. ConfigFS의 mass_storage/lun.0/file,ro 인터페이스는 upstream Linux 5.10 Gadget Testing 문서(https://www.infradead.org/~mchehab/kernel_docs/usb/gadget-testing.html) 참고, vendor runtime 실제 지원 여부 별도 확인. Function 생성 실패 시 중단, UDC unbind/rebind나 config symlink 변경하지 않음. UDC 및 기존 config 구조/실제 config 이름, BusyBox setsid/nohup/blockdev applet 여부 조회. **현재 단계에서는 host enumeration/eMMC export 없음**. 다음 단계에서 detached RAM script 및 rollback/control 경로 검증 후 RAM-only UMS 연결, WSL host disk identification/read-only 확인 및 hash test 설계. 실제 eMMC 노출 전에 LUN ro=1과 가능하면 추가 block read-only 보호/복구 절차 검토. 기존 전원/UART/COM12/host GPT backup 유지, eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/재부팅 금지. PowerShell/WSL 짧은 개별 한 줄 명령 사용. FMP/SMU 및 alternate GPT 구조 문제 미해결 유지.

### STEP 5-9-4: RAM read-only Mass Storage Function 준비 성공 (2026-12-02 KST)

- 사용자 실제 COM12 D=/tmp/exp093-gpt.fMXiv2 확인 후 noclobber dd if=/dev/zero bs=1M count=1 > "$D/ums-test.bin", 1+0 records in/out, size 1048576 B, SHA256 30e14955ebf1352266dc2ff8067e68104607e750abb9d3b36582b8af909fcb58 기대값 일치. RAM 시험 파일 생성 PASS, eMMC backing device 사용 없음.
- 실제 G=/sys/kernel/config/usb_gadget/e850stage1 및 F="$G/functions/mass_storage.backup" 설정, mkdir "$F" 및 UMS_FUNCTION_OK, lun.0/ro=1 설정/readback 이후 lun.0/file에 RAM ums-test.bin 지정. 최종 ro=1/file=/tmp/exp093-gpt.fMXiv2/ums-test.bin 확인. **STEP 5-9-4 vendor kernel runtime mass_storage function 생성 및 read-only RAM backing 설정 PASS**. Host USB enumeration, SCSI read/write-protect 및 data transfer는 아직 미검증.
- 실제 UDC=13600000.dwc3 유지, configuration 이름 c.1 확인, configs/c.1의 symlink는 기존 acm.usb0만 존재. mass_storage.backup은 unlinked function instance 상태. 기존 COM12 shell 정상 유지. UDC unbind/rebind 또는 실제 eMMC LUN 노출 없음.
- 실제 BusyBox applet list에서 blockdev, setsid, sleep 확인, nohup 미출력(BusyBox applet 목록 기준). 이전 stage1-usb 작성 기록의 setsid -c sh -i 및 재실행 loop 근거 있음. 실제 USB 재구성 중 해당 loop/ACM shell 복구 및 detached process 생존은 미검증. 이번 신규 UART offset/로그 별도 미제공이므로 신규 kernel 오류 부재 단정하지 않음.
- 다음 STEP 5-9-5: USB 변경 전 제어 프로세스 사전 검증. COM12 /bin/stage1-usb 끝부분 조회하여 현재 runtime shell 재실행 loop 확인, 기존 UDC state 조회. 기존 RAM D에서 noclobber를 사용한 detached setsid sh -c 테스트를 백그라운드 실행( stdin /dev/null, stdout/stderr RAM setsid-test.log, cat /proc/$$/stat, sleep, DETACHED_OK marker). PID/PGID/SID/tty_nr 확인으로 별도 session 및 controlling tty 부재 검증, 단 실제 USB disconnect 시 생존과 rollback은 후속 RAM-only 시험으로 검증. UDC 및 ACM configuration 변경하지 않음. 결과 확인 이후 RAM script에 preflight 및 rollback 경로를 구성하여 ACM+RAM UMS 연결 시험. eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/임의 재부팅 금지. 기존 전원/UART/COM12/host backup/boot partition force_ro 유지. 짧은 PowerShell 명령 한 줄씩 제공, 긴 코드 필요 시 검증 가능한 파일 제공.

### STEP 5-9-5: ACM 재실행 및 독립 Session 검증 성공 (2026-12-02 KST)

- 사용자 실제 COM12 tail -n 30 /bin/stage1-usb: e850.vbus=1 조건부 vbus load, while true UDC state/ttyGS character device 확인 후 configured이면 setsid -c busybox sh -i 실행, 종료 후 sleep2, 미설정이면 sleep10 대기. 현재 실행 환경의 ACM 재실행 loop 확인. UDC state configured 및 최종 UDC=13600000.dwc3 유지.
- 사용자 실제 setsid sh -c 'cat /proc/$$/stat; sleep 2; echo DETACHED_OK' stdin /dev/null stdout/stderr RAM setsid-test.log, background/noclobber 실행. stat 시작 410 (sh) S 1 410 410 0 -1: PID410/PPID1/PGID410/SID410/tty_nr0/tpgid-1. 독립 session/controlling tty 없음 확인, DETACHED_OK 및 Done 출력. **STEP 5-9-5 독립 session 실행 및 ACM loop 확인 PASS**. 실제 USB disconnect 중 생존/재연결 및 UDC 복구 미검증. 이번 UART delta 미제공. eMMC 접근/UDC 변경 없음.
- 다음 STEP 5-9-6 RAM-only composite trial용 E850-UMS-Trial.zip 제공, 5528 B SHA256 4f01cdceaa852f29c4080f3ae61e73ecf4d3e04bc8c0790c69b4745d344dbde3. ums-trial.sh 3425 B SHA256 870b8165c23b9307b67dd394e2258204d73c444773b8607657033c93e73de8ee, BusyBox sh -n 및 POSIX sh -n PASS. upload-ums-trial.ps1은 이전 실측 성공한 octal upload 방식 기반 size/hash/noclobber guard 및 RAM chmod; run-ums-trial.ps1은 기존 COM12와 baseline disk 조회, detached trial launch/old serial close, host 신규 1 MiB USB disk unique identification 및 read-only raw SHA256 검증 시도. PowerShell script syntax/runtime 및 vendor kernel UDC rebind 미검증. zip integrity PASS. 신규 script는 eMMC block device를 열지 않음.
- Target trial은 기존 UDC/c.1/acm link/ro=1/RAM backing path/size/hash 사전 guard, 기존 device class/subclass/protocol 보존, 8초 후 UDC unbind, temporary EF/02/01 (Microsoft composite IAD enumeration guide https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/enumeration-of-the-composite-parent-device) 및 mass_storage.backup symlink만 추가, 동일 VID/PID 유지, UDC rebind 후 90초 시험. 정상 종료/일반 shell 오류 시 EXIT trap으로 기존 ACM-only config/descriptor/UDC 복귀 시도, rollback bind/configured marker 및 RAM log/kmsg 증거. ConfigFS 절차 참조 https://docs.kernel.org/usb/gadget_configfs.html. Windows driver binding/VID-PID cache 및 raw disk read 지원, kernel UDC hang 발생 여부 미확인. Kernel hang 시 rollback 보장 불가. 다른 신규 USB disk 연결 금지, Windows initialize/format prompt 취소, 실제 eMMC backing 변경 금지.
- 사용자 수행: zip Windows Public 압축해제, uploader로 RAM script 전송만 검증, WSL 신규 UART offset/inode 저장 후 run-ums-trial.ps1 1줄 실행. Host는 baseline 대비 신규 USB bus 1 MiB nonboot/nonsystem disk 하나만 read-only open, expected zero-file SHA256 비교 시도. 종료 후 usbipd list 및 COM port 재식별, 기존 ACM 재개방/target log/UDC/link 및 신규 UART로 실제 rollback 판정. 실패/불확실 시 재실행/임의 재부팅 금지. eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경 금지, 기존 UART/전원/backup 유지. PowerShell/WSL 명령 짧은 한 줄 단위. 실제 eMMC export/전체 backup 미수행.

### STEP 5-9-6: RAM USB Mass Storage host READ 및 Target rollback 성공 (2026-12-02 KST)

- 사용자 실제 Windows upload-ums-trial.ps1 -Port $p 실행: local script size/SHA256 PASS, target RAM /tmp/exp093-gpt.fMXiv2/ums-trial.sh SHA256 870b8165c23b9307b67dd394e2258204d73c444773b8607657033c93e73de8ee, RAM Trial Script Transfer PASS. 이어 run-ums-trial.ps1 실제 실행, 기존 COM12 handle close. Baseline disks 두 개의 SATA disk만 확인. 신규 Disk Number 2 Linux File-Stor Gadget, BusType USB, Size=1048576 B, IsReadOnly=True, IsBoot=False, IsSystem=False. RAM_READ_BYTES=1048576, SHA256=30e14955ebf1352266dc2ff8067e68104607e750abb9d3b36582b8af909fcb58, 이전 target RAM 시험 파일 SHA256과 일치. Trial USB disk no longer detected, HOST_DISK_FOUND=True HOST_RAM_HASH_MATCH=True. **RAM-backed USB Mass Storage enumeration/read-only host status/1 MiB host read and hash PASS**. 실제 SCSI write-rejection 시험은 미수행(의도적으로 쓰지 않음). 실제 eMMC backing/USB read는 미수행.
- 사용자 실제 WSL UMS_LOG_OFFSET=294880 B, UMS_LOG_ID=2096:39502, 종료 299724 B/동일 inode, 신규 4844 B. 사용자 제공 이번 실험 UART 범위 17156.664583~17269.075103s, 이전 부팅/MMC 오류 로그와 분리. ORIGINAL_DESCRIPTOR=0x02/0x02/0x00, PREFLIGHT_OK=17156.665240s, ORIGINAL_UNBOUND=17164.678201s, COMPOSITE_BOUND=17166.743611s, USB_STATE=CONFIGURED=17167.081339s, stage1-usb ACM shell ready=17176.705776s. Composite UDC configured까지 0.337728s. TRIAL_STATE configured t=10~80, RAM_TEST_SHA256 기대값 일치, TRIAL_WINDOW_COMPLETE=17256.996375s, ROLLBACK_BEGIN=17256.996664s, ROLLBACK_BIND_OK=17259.112032s, USB_STATE=CONFIGURED=17259.742100s, ROLLBACK_CONFIGURED=17260.122262s, TRIAL_EXIT=0 ROLLBACK_RC=0, ACM shell ready=17269.075103s. 독립 PID420이 두 USB disconnect를 포함한 시험 완료 및 target 자동 rollback 성공. PREFLIGHT부터 target restored ACM shell ready까지 112.409863s. Composite 동안 target ACM shell ready는 확인했으나 host에서 그 ACM 포트 양방향 연결은 시험하지 않음.
- 이번 실제 신규 UART의 오류/경고: ACM shell exited with error 2회(의도적 disconnect 직후), file-storage thread ep2out can't queue to disabled endpoint 3회(rollback 중 DWC3 gadget stop 이후). Endpoint 해제 중 queue 요청의 구체적 원인/재현성 미확정. file-storage throughput 0(0) MB/sec 메시지 3회, 실제 host read/hash PASS이며 wall-clock throughput 미측정. 제공 신규 로그에서 panic/Oops/hang 관찰되지 않음. 이전 FMP/SMU 및 alternate GPT 문제는 미해결 상태 유지하되 이번 로그의 신규 오류로 분류하지 않음.
- 사용자 실제 Windows usbipd list: 1-11 VID/PID 1d6b:0104 USB serial COM12 Not shared, 기존 FTDI 1-12 Attached, SerialPort.GetPortNames에 COM12 존재. **Target rollback bind/configured 및 host ACM 재열거 PASS**, 복구된 COM12 실제 open/양방향 통신과 descriptor/configfs 원상복귀 readback은 아직 미수행. 따라서 다음 단계에서 최종 복구 검증. UMS trial은 RAM 파일만 노출했으므로 eMMC 전체 백업/설치/쓰기 미수행.
- 다음 STEP 5-9-6-1: 기존 COM12 재개방(115200 8N1 DTR/RTS true), echo marker/id/tty로 실제 shell 복구 확인. 새 shell에서 G/F/D 변수 다시 설정, 기존 UDC state/config c.1 ACM-only symlink 및 device descriptor 원래 0x02/0x02/0x00 readback, unlinked mass_storage.backup ro/file 상태 확인. BusyBox blockdev --help 및 --getro 지원/실제 mmcblk0/boot0/boot1 ro 조회, /proc/mounts와 /sys/block/mmcblk0/stat baseline, USB current_speed 조회. 모든 명령 조회용이며 UDC/ro/actual eMMC backing 변경 금지. 다음 실제 백업에서는 block-level read-only 및 LUN ro=1 이중 보호 적용과 readback을 설계하고, Windows native USB raw read를 D:\soc-project\backups로 직접 저장하는 방식 우선 검토(USBIPD whole-device 전달 불필요 후보). 90초 RAM trial을 58.25 GiB backup에 그대로 재사용하지 않음; 명시적 완료/오류 중단/복귀 제어와 boot0/boot1 LUN 식별, 충분한 backup time, host byte count/SHA256 및 GPT 비교 검증 계획 필요. eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/재부팅 금지. 기존 UART/전원/backup 유지. WSL/PowerShell 짧은 한 줄 단위, 긴 script는 별도 파일.

### STEP 5-9-6-1: ACM 양방향 통신 및 원래 USB 구성 복구 확인 (2026-12-04 KST)

- 사용자 실제 Windows PowerShell COM12 SerialPort 신규 객체 115200 8N1, DTR/RTS true, NewLine LF, ReadTimeout 15000, Open/IsOpen=True. E850_ACM_RESTORED, uid=0 gid=0, tty=/dev/ttyGS0, BusyBox 1.30.1 ash prompt 반환. **STEP 5-9-6-1 restored ACM 실제 양방향 통신 PASS**, 이전 RAM UMS trial의 target rollback 및 Windows 재열거에 대한 최종 shell 복구 검증 완료.
- 사용자 실제 새 shell G=/sys/kernel/config/usb_gadget/e850stage1, F=G/functions/mass_storage.backup, D=/tmp/exp093-gpt.fMXiv2 설정. UDC=13600000.dwc3, c.1 configuration symlink acm.usb0만 존재, mass_storage.backup 미연결 유지. Descriptor class/subclass/protocol=0x02/0x02/0x00으로 원래 값과 일치. 기존 unlinked mass_storage.backup lun.0/ro=1 및 file=/tmp/exp093-gpt.fMXiv2/ums-test.bin readback. **기존 ACM configuration 및 descriptor 복구 PASS**. 현재 실제 eMMC backing LUN 미설정.
- 실제 BusyBox blockdev --help에 --setro/--setrw/--getro/--getss/--getsize64/--getsz 등 지원 확인. /sys/block/mmcblk0*/ro=0/1/1(user area/boot0/boot1), eMMC 미마운트(rootfs/proc/sysfs/devtmpfs/configfs만 존재). 실제 mmcblk0 stat 399 0 396528 1093 0 0 0 0 0 780 1093 0 0 0 0 0 0, 이전 STEP 5-8-10 종료와 모든 값 일치, 관찰 범위의 mmcblk0 READ/WRITE sector/request 증가 없음. 다른 hardware partition/내부 동작까지 단정하지 않음. UDC current_speed=high-speed(USB 2.0 High-Speed), 이론적 signaling 480 Mb/s이며 실제 UMS throughput 미측정. 이번 조회 전후의 독립 UART offset/delta 미제공.
- 다음 STEP 5-9-7: WSL 새 RO 실험 UART offset/inode 기록. COM12 eMMC 미마운트 및 inflight=0 0 재확인 후 BusyBox blockdev --setro /dev/mmcblk0 및 --getro=1 확인. boot0/1 기존 ro=1 유지, 노출된 14개 partition --getro 조회(필요시 별도 보호 적용, 현재 미수행). Linux software block read-only guard이며 eMMC hardware permanent write protection 설정 아님. 이후 기존 mass_storage.backup unlinked, lun.0/ro=1, user-area block --getro=1 조건 확인 후 lun.0/file에 /dev/mmcblk0 지정, ro/file 및 UDC/ACM-only config 재조회. 실제 eMMC backing file open만 준비하며 USB host에는 아직 노출하지 않음. 보호 값 불일치/오류 발생 시 중단, 반복 실행/강제 eject/--setrw 금지. 실제 전체 58.25 GiB backup은 별도 script로 native Windows raw read-only handle/D: unique output/size/hash, explicit control/rollback 설계 후 실행. 90초 RAM trial을 그대로 재사용하지 않음. 동일 크기 boot0/1은 식별 가능한 별도 순서로 백업 검토. 기존 COM12/전원/UART/host backup 유지, eMMC data write/mount/flash/format/GPT repair/saveenv/DIP 변경/재부팅 금지. 짧은 한 줄 명령만 제공.

### STEP 5-9-7: User Area RO 적용 및 개별 Partition RO 미전파 확인 (2026-12-04 KST)

- 사용자 실제 COM12 /sys/block/mmcblk0/inflight=0 0, blockdev --setro /dev/mmcblk0 실행 후 --getro=1, /sys/block/mmcblk0*/ro=1/1/1(user area, boot0, boot1). User-area software read-only 적용 PASS, boot0/1 기존 RO 유지.
- 이어 blockdev --getro 조회 결과 14개 partition(p1,p5,p12~p22,p24) 모두 0. **전체 disk RO PASS / 개별 partition RO guard FAIL**, 단계 중단. 실제 write 시도는 수행하지 않으므로 이 값만으로 모든 partition write 경로 허용 여부까지 단정하지 않음. 기존 eMMC 읽기 장애 재발 증거 없음. 실제 eMMC LUN backing 변경 및 USB export 미수행(사용자 제공 출력 범위). 이번 RO_LOG_OFFSET/ID 및 UART delta 미제공.
- 설명: Linux 5.10 계열 block ioctl BLKROSET은 set_device_ro를 호출하며, 해당 계열 genhd 구현은 bdev->bd_part->policy를 개별적으로 설정하는 사례가 있음. set_disk_ro(여러 partition을 순회하는 kernel 내부 API)와 다름. 공개 참고 https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux-stable-rc.git/+/refs/tags/v5.10.247/block/ioctl.c 및 https://android.googlesource.com/kernel/common/+/refs/heads/android-gs-pantah-5.10-android13-qpr3-beta1/block/genhd.c . 실제 vendor 소스 구현은 아직 직접 확인하지 않았으므로 현재 실측을 근거로 판정. Whole device RO 설정으로 기존 partition의 RO flag까지 전파된다는 이전 기대를 수정. Kernel 재빌드/GPT 수정 불필요.
- 다음 STEP 5-9-7-1: eMMC 미마운트 및 inflight=0 0 재확인, 기존 /dev/mmcblk0p* 14개에 한해 blockdev --setro 각각 수행하고 오류 발생 시 loop 중단. 이후 user area/boot0/boot1 및 각 partition --getro 모두 1 확인. WSL vendor block/genhd.c set_device_ro/bdev_read_only 구현은 짧은 grep으로 별도 조회 가능. 모든 RO guard PASS 전 lun.0/file 변경 금지. 기존 전원/COM12/UART/backup 유지, 기존 RO 해제(--setrw), eMMC data write/mount/flash/format/GPT repair/saveenv/DIP 변경/재부팅 금지. Software RO flag 적용만 수행하며 hardware permanent protection 아님. 이후 unlinked LUN backing 준비 및 Windows read-only raw backup은 별도 검증 단계.

### STEP 5-9-7-1: 개별 Partition RO 보호 적용 성공 (2026-12-04 KST)

- 사용자 실제 COM12 /proc/mounts 조회: rootfs/proc/sysfs/devtmpfs/configfs만 존재, eMMC 미마운트. /sys/block/mmcblk0/inflight=0 0 (설정 전 확인). 기존 /dev/mmcblk0p* 각각 blockdev --setro 실행 후 정상 prompt 반환.
- 실제 --getro readback에서 p1,p5,p12,p13,p14,p15,p16,p17,p18,p19,p20,p21,p22,p24 총 14개 모두 1. /sys/block/mmcblk0*/ro=1/1/1, user area/boot0/boot1 기존 RO 유지. **STEP 5-9-7-1 전체 17개 block device software RO guard PASS**. 이전 STEP 5-9-7의 per-partition RO 미전파 문제는 개별 RO 설정으로 해결. 데이터 쓰기 시험 및 hardware permanent write protection 적용은 미수행. 이번 실험 독립 UART offset/delta 및 block stat 전후 미제공이므로 신규 kernel log 부재/실제 write counter 변화까지 단정하지 않음.
- 다음 STEP 5-9-7-2: 새 UART offset/inode 기록, 기존 e850stage1 c.1 ACM-only 구성 및 UDC=13600000.dwc3 유지, mass_storage.backup unlinked 및 lun.0/ro=1/file=RAM ums-test.bin 확인. 기존 mmcblk0 --getro=1, no mount/inflight guard 유지 상태에서 unlinked lun.0/file을 /dev/mmcblk0으로 변경하고 LUN_RC=0, ro=1/file=/dev/mmcblk0 및 block --getro=1 readback, UDC/c.1 기존 ACM-only 유지 확인. 실패 시 반복/강제 eject 금지. 실제 host eMMC export, UDC unbind/rebind 및 전체 raw backup은 아직 미수행. 이후 별도 read-only Windows raw backup/rollback script로 D: 저장 및 SHA256/geometry/GPT 일치 검증 설계. 90초 RAM trial script 재사용 금지. eMMC data write/mount/flash/format/GPT repair/saveenv/DIP 변경/--setrw/임의 재부팅 금지. 기존 COM12/전원/UART/host backup 유지. 짧은 한 줄 단위 명령 제공.

### STEP 5-9-7-2: Read-only eMMC Backing Device 지정 성공 (2026-12-04 KST)

- 사용자 실제 WSL LUN_LOG_OFFSET=299724 B, LUN_LOG_ID=2096:39502, 종료 stat 동일 offset/inode, tail 신규 UART 출력 없음. 이번 LUN 설정 구간 신규 UART 0 B.
- 사용자 실제 COM12 기존 mass_storage.backup lun.0/ro=1 및 RAM ums-test.bin backing, c.1 ACM-only 확인 후 echo /dev/mmcblk0 > lun.0/file, LUN_RC=0. 최종 lun.0/ro=1/file=/dev/mmcblk0, blockdev --getro /dev/mmcblk0=1, UDC=13600000.dwc3/c.1 acm.usb0만 연결 유지. **STEP 5-9-7-2 eMMC read-only backing 지정 및 이중 보호 readback PASS**. Mass Storage function은 unlinked 상태로 host eMMC export/실제 USB payload read/전체 backup 미수행. 이번 I/O stat 전후 미제공, write counter 변화 추가 단정 금지. 기존 17개 block RO 이전 단계 확인 유지.
- 다음 STEP 5-9-8 user-area backup용 E850-eMMC-Backup.zip (10691 B, SHA256 c8958e5ea9a51f76e28f3c4655277385a53ae3759ee5899988672a6a135dfe2a) 준비. emmc-user-export.sh 5376 B SHA256 d2bbec427bce395251743a2aec7fc9e34cf2a5cd2669175bd9ceceb667168bd7, upload-emmc-export.ps1, run-emmc-user-backup.ps1, README. Archive integrity 및 POSIX/BusyBox shell -n PASS. Target script의 정상 종료/host control timeout/RO preflight 실패 흐름은 실제 block/USB 대신 임시 경로/모의 blockdev로 검증 PASS; PowerShell parser/runtime 및 실제 vendor UDC/large raw I/O 미검증. 기존 host metadata의 head 4096 B SHA256 29c1f5a2a3070f72c503209bcd04f7973808112f2da5befcf4cee0eb80292d98, tail 16896 B SHA256 e8b08c49c1c2c37b63b20a30a55538a723b58ace47731fa05ba954c1230f2fdf 재구성/기존 hash 일치 확인.
- 설계: user area mmcblk0 62537072640 B(58.24 GiB), 512 B sector, 59640 x 1MiB read. Boot0/1 각각 4MiB 별도 순서 백업 예정(RPMB 제외). Target preflight 17 RO/geometry/mount/inflight/descriptor/UDC/unlinked LUN/RAM test hash guard; 기존 composite EF/02/01 방식 적용, unique session token 기반 Composite ACM control 확인 및 host go/heartbeat/stop RAM marker. 고정 90초 copy window 사용하지 않음. Host control 미확보 180초 또는 heartbeat 미갱신 약300초 시 rollback 시도; 정상 복사/오류 시 host raw handle close 이후 stop 전달. Existing ACM-only descriptor/UDC 및 RAM backing file 복구 시도, block software RO는 유지. Kernel/UDC hang 시 복구 보장 불가. 이전 RAM trial에서 composite ACM host 양방향 제어 미검증이므로 이번 guard 실패 가능.
- Windows native backup runner는 관리자/기존 COM12 및 PnP VID/PID, D: NTFS 70GiB free, 기존 GPT backup 5개 size/hash 검증, 고유 D:\soc-project\backups\EXP093-emmc-user-* 생성 및 metadata copy. Baseline disk 제외 신규 USB disk 유일/size/sector/read-only/nonboot/nonsystem/product identity 확인, composite ACM token handshake 및 source first 4KiB hash 확인 전 bulk copy 금지. PhysicalDrive read-only handle, stream SHA256/last33 sectors hash/size check, D: .partial 신규 파일 저장, host 파일 독립 reread SHA256 일치 후 mmcblk0.img rename 및 SHA manifest. 실패 시 partial 보존, 재시도 금지. 전체 source 독립 재읽기는 미수행 예정으로 host stream vs saved image 검증과 구분. GPT 결함 그대로 보존.
- 사용자 다음 수행: zip을 Windows Public 압축 해제, upload-emmc-export.ps1로 RAM 전송 및 hash PASS 확인, WSL BACKUP_LOG_OFFSET/ID 기록, run-emmc-user-backup.ps1 -Port $p 한 줄 실행. 복사 중 다른 USB storage 연결/포맷/초기화 금지, 신규 UART/host output/COM 재식별 후 실제 rollback 확인. 복사/복구 성공은 아직 미수행. 기존 UART/전원/원본/RO/backup 보존, eMMC data write/mount/flash/format/GPT repair/saveenv/DIP 변경/--setrw/재부팅 금지. PowerShell/WSL 짧은 한 줄 단위 제공.

### STEP 5-9-8: eMMC User Area USB READ 중단 및 원인 조사 (2026-12-04 KST)

- 사용자 실제 upload-emmc-export.ps1 -Port $p 실행, local script size/SHA256 PASS, target /tmp/exp093-gpt.fMXiv2/emmc-user-export.sh SHA256 d2bbec427bce395251743a2aec7fc9e34cf2a5cd2669175bd9ceceb667168bd7, RAM Export Script Transfer PASS. run-emmc-user-backup.ps1 실행, 신규 D:\soc-project\backups\EXP093-emmc-user-20261204-120437-6b39122f 디렉터리 및 D: space/original GPT metadata PASS. Baseline PC SATA disk0/1 제외, 신규 Disk2 Linux File-Stor Gadget USB size62537072640 B/logical sector512/IsReadOnly=True/IsBoot=False/IsSystem=False. COMPOSITE_CONTROL_OK=COM13 및 SOURCE_GPT_HEAD_MATCH=True. **실제 eMMC read-only USB export/geometry/source identification/composite ACM control/초기 raw read PASS**.
- 실제 progress 324009984 B/0.52%/30.72 MiB/s부터 2338324480 B/3.74%/31.64 MiB/s까지 7회 출력(마지막 2230 MiB=약 2.18 GiB). 이후 .NET raw FileStream.Read() MethodInvocationException/IOException "없는 장치를 지정했습니다.", COPY_COMPLETE=False STOP_ACK=False 및 incomplete backup 경고. **STEP 5-9-8 full user-area backup FAIL/incomplete**, 일부 USB read 성공. 마지막 progress는 실제 실패 offset/최종 partial size가 아님. 완료 image/전체 source-stream SHA256/host reread SHA256/target rollback 및 현재 disk/ACM 상태 미검증.
- 현재 제공된 E850-eMMC-Backup.zip의 target/host source 재열람: 이전 RAM trial의 90초 고정 window는 사용하지 않음. Host는 약 10초마다 Invoke-Target heartbeat command 성공 뒤 progress 출력, 마지막 progress 시점까지 해당 제어 응답 수신 근거 있음. Target은 go 이전 host-control timeout180초, 이후 heartbeat 미변경150회/sleep2(약300초) 및 runtime_RO guard/stop marker에 따라 종료/restore 시도. Host finally에서 raw/out handle close 후 stop 시도, STOP_ACK=False이므로 target stop/rollback 완료를 주장하지 않음. 이번 예외만으로 USB 실제 disconnect, DWC3/MMC 오류, runtime_RO failure, host driver 문제 및 watchdog/rollback 중 어느 경로인지 확정 불가. 이번 신규 UART 미제공, 이전 FMP/SMU/alternate GPT 및 CQE 오류와 혼합 금지.
- 다음 STEP 5-9-8-1: 재실행/overwrite/delete/resume/전원 재인가 금지. 현재 Windows usbipd list, SerialPort.GetPortNames(), Get-Disk 상태 및 위 고유 backup directory의 실제 .partial 파일 길이/mtime 조회. WSL 기존 BACKUP_LOG_OFFSET/BACKUP_LOG_ID와 현재 stat inode/size 일치 확인 후 start 이후 전체 신규 UART만 고유 snapshot으로 D: backup directory에 저장하여 사용자 첨부(기존 원본 및 partial 보존). 시작 offset 미설정 시 추정하지 않고 명시. Host event log/target RAM control result/export.log/stat/RO/backing/descriptor 상태는 신규 UART 및 현재 COM 재열거 상태에 따라 후속 조회. **실패 원인/복구 상태 확인 전 기존 script 재실행 및 backing 변경 금지**. 전체 eMMC/Boot0/Boot1 backup 미완료, 영구 설치 미수행. eMMC data write/mount/flash/format/GPT repair/saveenv/DIP 변경/--setrw/재부팅 금지, 전원/UART/원본/partial 유지. 짧은 한 줄씩 제공.

### STEP 5-9-8-1: USB descriptor 요청 실패 및 partial image 확인 (2026-12-04 KST)

- 사용자 실제 Windows usbipd list: BUSID 1-11 VID/PID 0000:0002 알 수 없는 USB 장치(장치 설명자 요청 실패), Not shared. 기존 FTDI UART 1-12 0403:6001 Attached 유지. SerialPort.GetPortNames에는 COM13이 남아 있으나 실제 통신 미검증, COM12 재인식 없음. Get-Disk는 기존 SATA disk 0/1만 표시, 이전 export Disk2 없음. **Host eMMC USB disk 소실 및 USB descriptor enumeration failure 확인**, 정상 ACM rollback 확인 불가. 실제 Target UDC/Kernel/MMC 상태는 신규 UART 확인 전 미확정. COM13 목록 존재를 살아 있는 control session으로 간주하지 않음.
- 사용자 실제 D: backup 디렉터리 EXP093-emmc-user-20261204-120437-6b39122f에 gpt-metadata 및 mmcblk0.img.partial 2641362944 B, 마지막 수정 2026-12-04 12:06:17. 2519 MiB(약 2.46 GiB), 5158912 x 512 B sectors, 전체 62537072640 B 대비 약 4.22%. 마지막 progress 2338324480 B(3.74%) 이후에도 일부 파일 기록됨. 실제 source failure offset, partial의 내용/무결성 및 안전한 resume 가능성은 미검증. Partial 유지, delete/overwrite/resume 금지.
- 사용자 실제 WSL BACKUP_LOG_ID=2096:39502, BACKUP_LOG_OFFSET=299854 B, 현재 stat=2096:39502 334679 B. **File ID 동일**, 마지막 값은 파일 크기. 신규 로그 34825 B 존재. 사용자가 ID 차이로 오인해 추출 전 중단했으므로 실제 UART 내용은 아직 미제공. 이전 LUN 실험 종료 299724 B 이후 시작 전 130 B는 이번 백업 로그에 포함하지 않음.
- 다음: WSL 실제 동일 inode 확인 후 BACKUP_LOG_OFFSET 이후 현재 snapshot end까지만 D: backup 디렉터리의 고유 uart-backup-*.txt에 저장, 크기/line count/SHA256 확인 후 사용자 첨부. 현재 USB descriptor error의 원인(UDC/DWC3, MMC I/O, target rollback/heartbeat, host driver 등)은 미확정, 과거 CQE/FMP/SMU 로그를 이번 오류와 혼합 금지. COM13 open/USB 케이블 분리/re-enumeration 강제/재부팅/스크립트 재실행/--setrw/eMMC write/mount/flash/format/GPT repair 금지. 전원/FTDI UART/원본/partial 보존. 신규 UART 근거에 따라 target 살아 있는지 및 복구 절차 별도 결정. 전체 backup 및 영구 설치 미완료.

### STEP 5-9-8-2: 대용량 백업 중 Kernel Panic 확인 (2026-12-04 KST)

- 사용자 첨부 이번 백업 신규 UART uart-backup-8ne2Cx.txt 실제 bytes 검사: 34825 B, 344 LF/344 splitlines, SHA256 8cfd55e5b2f9bb308bbd008b9781d1b30e008a127ba72107b670f9a4f72ce900. 이전 실측 offset 299854~334679 B/동일 inode2096:39502에 정확히 일치. Raw UART 및 pointer/task dump는 GitHub 미업로드.
- 실제 신규 UART: PREFLIGHT_OK STAT_BEFORE=399 0 396528 1093 0 0 0 0 0 780 1093 0 0 0 0 0 0 at 177501.835765s; 의도적 USB disconnect 및 ORIGINAL_UNBOUND 177509.854678s, COMPOSITE_BOUND 177511.941804s, USB_STATE=CONFIGURED 177512.249197s, HOST_CONTROL_READY 177523.013509s. 이후 file-storage throughput 80개 sample(최초 9, 이후 27~33 MB/sec kernel 표시값, 마지막 31 MB/sec at 177601.558629s). Host 이전 실측 progress 및 partial 2641362944 B=2519 MiB와 함께 정상 초기 eMMC export/read 증거.
- 이번 최초 이상: 177601.560996s PID1009 busybox BUG: Bad rss-counter state MM_SHMEMPAGES val21; PID1008 MM_FILEPAGES val1/MM_ANONPAGES val13/MM_SHMEMPAGES val221; 177601.582465s BUG: non-zero pgtables_bytes on freeing mm:4096. 177601.594439s Kernel panic - not syncing: CFI failure (target: 0x0), CPU0 PID1008 busybox, 5.10.157-g3b6b9ca51034-dirty #2, Tainted G OE. 최초 이상부터 panic 33.443 ms, HOST_CONTROL_READY부터 panic 78.580930s. Call trace panic -> __cfi_slowpath+0x184/0x1a8 -> rcu_do_batch+0x360/0x858 -> rcu_core -> rcu_core_si -> IRQ exit/EL1 exception path -> kernel_wait4+0x1d0/0x2ac -> __arm64_sys_wait4. RCU callback 처리 중 NULL target CFI failure가 검출된 근거. 직접적인 crash 원인은 kernel panic; 최초 corruption 발생 지점/RCU callback identity/BusyBox child command는 아직 미확정. RSS accounting 및 page-table freeing consistency 위반이 CFI failure 전에 나타나므로 kernel memory/lifetime corruption 의심. CFI 기능 자체 결함 또는 eMMC 물리 불량으로 단정하지 않음.
- Panic Report CPU0 last work mmc_blk_mq_complete_work timestamp177601.593211s (panic 1.228 ms 전), last irq arch_timer_handler_virt. 해당 기록은 직전 작업 맥락이지 MMC 완료 함수가 직접 panic을 유발했다는 stack 증거 아님. CPU1 slot에 DWC3 등 기록 존재하나 maxcpus=1 baseline 및 실제 online 상태와 별도 검토, 해당 slot만으로 CPU1 online 단정하지 않음. DSS core register/context saved, DSU/L1 no error 표시, 177603.929515s end Kernel panic. 모든 메모리/하드웨어 무결성 보증 아님.
- 이번 신규 로그에는 최초 의도적 UDC disconnect 외에 panic 전 USB disconnect, MMC I/O error/timeout/CQE recovery/FMP_SECURITY/SMU_INIT, runtime_RO failure, heartbeat_timeout, HOST_STOP, STAT_AFTER, ROLLBACK_BEGIN/ROLLBACK_CONFIGURED/EXPORT_EXIT marker가 없음. Windows IOException/USB descriptor request failed 및 STOP_ACK=False는 target panic과 일치하는 후속 증상으로 판단. Host 이벤트 절대시각 대조는 미수행. 정상 90초 trial timeout/rollback으로 인한 중단 아님. Panic으로 shell trap/자동 복귀 실행 확인 불가. 이번 실험 이후 block write counter 최종값은 미제공이며 RO 보호하의 명시적 read-only 시도와 실제 전 영역 data integrity를 구분.
- 기존 zip script source 재조회: runtime heartbeat 변경 때 ro_guard가 blockdev --getro 등을 반복 실행. BusyBox process 생성/종료와 대용량 MMC+USB read가 동시에 진행되는 workload. 반복 guard가 직접 원인이라는 증거 없음. 진단 후보: RCU/mm teardown/allocator lifecycle bug, DMA/coherency/addressing corruption 또는 vendor driver interaction, kernel/module build ABI/CFI mismatch, 장시간 uptime/hardware 영향. 이전 FMP/SMU, sysreg/io-coherency, alternate GPT 문제는 별도 미해결 사항이며 이번 panic의 인과관계 미확정.
- 다음 STEP 5-9-8-3: 현재 panic 상태에서 COM13 재개방/USB reset/백업 재시도 금지, 기존 partial 삭제/덮어쓰기/resume 금지. Windows partial SHA256 fingerprint 보존(해당 hash 자체는 source 일치 검증 아님). WSL 기존 linux510-out-base의 vmlinux/System.map/.config 존재 및 file/CFI/LTO/DEBUG_INFO/KASAN/DEBUG_VM/PREEMPT config, SHA256 provenance 확인. Vendor kernel/fork.c RSS/pgtables check, kernel/cfi.c failure, kernel/rcu/tree.c rcu_do_batch, drivers/mmc/core/block.c mmc_blk_mq_complete_work 소스 위치 조사. 실제 matching vmlinux와 기존 compiler tools 확보 후 rcu_do_batch+0x360/0x858 및 kernel_wait4+0x1d0/0x2ac symbolize/disassemble. 현재 실제 vendor 소스 원인 분석/CFI 변경 미수행. 이후 기존 verified No-CQE RAM boot를 통해 controlled recovery, 새 RO 설정 및 baseline 확인. 순차 local read-only (>2519 MiB, 예: 3 GiB) without UMS와 process churn/USB RAM-only traffic 분리 실험 계획. 재현 시험은 controlled recovery 이후 별도 검증; 아직 미실행. CFI disable 또는 MMC/USB/clock/DT multiple changes 금지. 대용량 backup은 안정성/원인 격리 이후 chunk verified retry 또는 독립 read-only bootloader path 검토. 기존 전원/UART/원본/partial/backup artifact 보존; eMMC data write/mount/flash/format/GPT repair/saveenv/DIP 변경/--setrw/임의 재부팅 금지. 모든 terminal 명령은 짧은 한 줄 단위. 전체 backup/영구 설치 미완료.

### STEP 5-9-8-3: Panic 분석용 Kernel 산출물 및 Partial SHA256 확보 (2026-12-04 KST)

- 사용자 실제 WSL linux510-out-base 조회: vmlinux 약500M, System.map 약11M (Nov27 15:12), .config 약202K (Nov27 14:24). file vmlinux: ELF64 little-endian AArch64 PIE, statically linked, BuildID[sha1]=1aa1ec221e96289260940c8a003f026b4f5040e8, with debug_info, not stripped. SHA256:
  - vmlinux a002b904054e1edc9f6ada58b801782df10dbd7172000796554f60c801e8bd5b
  - System.map cad1e9b390d295e2b5d97f44a7b96cc83165fd1a76a6e93cc82af111386a90cc
  - .config bdd6b8b5ce10afe37568578bfb167f5ae2443563bbf9741dfec5ff09a6036920
- **STEP 5-9-8-3 host crash-analysis artifacts/provenance 확보 PASS**. 현재 artifact의 BuildID 및 hash 확보를 실제 running kernel과 완전 동일함의 증거로 간주하지 않음. Panic trace의 symbol size/offset과 ELF 대조 예정. 기존 artifact/source 변경 및 재빌드 없음.
- 사용자 실제 .config CONFIG_PREEMPT=y/PREEMPT_RCU=y, LTO_CLANG_THIN=y, CFI_CLANG=y/CFI_CLANG_SHADOW=y, CFI_PERMISSIVE not set, DEBUG_INFO=y/DWARF4=y/BTF=y, DEBUG_VM 및 DEBUG_VM_PGTABLE not set. CONFIG_KASAN=y/KASAN_HW_TAGS=y, GENERIC/SW_TAGS not set. Hardware tag KASAN은 arm64 MTE runtime 지원/활성화가 필요하므로 build config만으로 실제 KASAN 활성 단정 금지. 일반 참고 Linux KASAN docs https://kernel.org/doc/html/v5.15/dev-tools/kasan.html . 이번 panic에 KASAN 보고가 없는 것이 corruption 배제 근거는 아님. CFI 비활성화 또는 KASAN mode 변경은 현재 단계에서 수행하지 않음.
- 사용자 실제 vendor source grep: kernel/fork.c:697 Bad rss-counter state, kernel/cfi.c:31 WARN_RATELIMIT 및 :33 panic, kernel/rcu/tree.c:2425 static void rcu_do_batch 및 :2726 caller, drivers/mmc/core/block.c:2071 mmc_blk_mq_complete_work. 로그 문자열/함수 정의 위치 확인이며 compiled instruction/source line mapping 및 원인 분석은 미수행.
- 사용자 실제 Windows Get-FileHash "$B\mmcblk0.img.partial" SHA256 38197e5ceb2e049ae3b5fa771ffd1a0d641aeb9b1e236178f0f6635ce49ab4cf. 기존 partial 크기2641362944 B에 대한 fingerprint 확보, eMMC 원본과 일치하는지/안전한 resume 여부는 미검증. Raw partial/GPT payload/Kernel binary는 GitHub 미업로드.
- 다음 STEP 5-9-8-4: 기존 vendor tree의 scripts/faddr2line 및 aarch64-linux-gnu-readelf/addr2line 존재 확인. V=../linux510-out-base/vmlinux, readelf -sW로 rcu_do_batch/kernel_wait4/__cfi_slowpath symbol size 확인(로그 기대 0x858/0x2ac/0x1a8). CROSS_COMPILE=aarch64-linux-gnu- bash scripts/faddr2line "$V" 각 함수+offset/size decode. rcu_do_batch+0x360 및 직전 ARM64 instruction +0x35c 후보를 함께 조회(간접 call return address 가능성, 실제 disassembly 전 확정하지 않음), kernel_wait4+0x1d0, __cfi_slowpath+0x184. Linux stable 5.10 script 참고 https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux.git/+/refs/heads/linux-5.10.y/scripts/faddr2line ; 실제 vendor script 차이/도구 오류 가능, 실패 시 결과 제공 후 기존 Android LLVM 도구 활용 검토. kernel/fork.c 680~730, kernel/cfi.c 20~85, drivers/mmc/core/block.c 2060~2105 실제 source context 확인. 필요한 rcu tree 구간은 decode 결과로 좁힘. No-CQE RAM recovery 및 분리 부하 시험은 다음 별도 단계. 현재 Target panic 상태에서 COM13 강제 연결/USB reset/reboot/backup retry/partial overwrite·delete·resume 금지. 기존 vmlinux/DTB/initramfs/UART/partial/RO 보존, eMMC data write/mount/flash/format/GPT repair/saveenv/DIP 변경/--setrw 금지. 짧은 한 줄 명령으로 제공.

### STEP 5-9-8-4: Crash symbol 크기 불일치 및 vendor source 확인 (2026-12-04 KST)

- 사용자 실제 WSL vendor scripts/faddr2line(8305 B) 및 /usr/bin/aarch64-linux-gnu-addr2line, aarch64-linux-gnu-readelf 존재 확인. V=../linux510-out-base/vmlinux, CROSS_COMPILE=aarch64-linux-gnu-. ELF symbols: rcu_do_batch @ffffffc008212f38 size1920=0x780, kernel_wait4 @ffffffc0081692cc size640=0x280, __cfi_slowpath @ffffffc0083273d8 size396=0x18c. Panic trace sizes 0x858(2136),0x2ac(684),0x1a8(424), 차이216/44/28 B.
- 사용자 실제 faddr2line rcu_do_batch+0x360/0x858 및 +0x35c/0x858, kernel_wait4+0x1d0/0x2ac, __cfi_slowpath+0x184/0x1a8 모두 size mismatch/no match. **분석 도구 존재 PASS / 정확한 crash source-line mapping BLOCKED**. Symbol 크기 검증 무시 또는 ELF size로 임의 치환 금지. 실제 booted Image와 vmlinux 불일치 가능성 및 kallsyms symbol interval/ELF size/필터링 차이를 구분. 공개 Linux 5.10.y faddr2line source(https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux.git/+/refs/heads/linux-5.10.y/scripts/faddr2line) 및 upstream size mismatch 수정 기록(https://lists.openwall.net/linux-kernel/2016/10/26/86) 확인: kallsyms는 다음 symbol까지의 간격, ELF st_size와 차이 가능, script의 계산/필터링도 영향. 실제 vendor 구현 및 symbol interval은 후속 확인. GitHub 기존 최초 빌드 검증에서 vmlinux BuildID 1aa1ec221e96289260940c8a003f026b4f5040e8가 현재와 일치함 확인. 기존 RAM boot raw Image SHA256 19ffd7489581c242ddecb06257600ec36ef0d8e80a139e7cc9dbf153efe59fc2, 46926148 B/CRC32 ffaf7bbe, gzip SHA256 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc, 19153915 B/CRC32 53753da7 기록. 이력 일치는 binary link relation의 직접 검증 아님.
- 사용자 실제 vendor fork.c 680~730: check_mm은 mm->rss_stat.count[i] nonzero와 mm_pgtables_bytes(mm) nonzero를 pr_alert; __mmdrop은 last reference 해제 경로로 mm_free_pgd, destroy_context, mmu_notifier_subscriptions_destroy, check_mm, put_user_ns, free_mm 순서. 이번 RSS/page table 경고는 mm final teardown consistency violation과 부합하나 corruption/lifetime root cause 및 정확한 compiled call site 미확정. 사용자 실제 cfi.c 20~85: CONFIG_CFI_PERMISSIVE 미설정 시 enforcing slowpath 및 handle_cfi_failure panic. CFI가 문제를 검출한 사실과 근본 원인을 구분. MMC core/block.c 2060~2105: mmc_blk_mq_complete_work는 container_of(work, mmc_queue, complete_work) 후 mmc_blk_mq_complete_prev_req(mq,NULL), 주변 complete_lock/complete_req 및 request done 경로 확인. DSS last-work와 연결 가능한 조사 단서이나 직접 원인 증거 아님. source lines 원본 자체는 GitHub 미업로드.
- 다음 STEP 5-9-8-5: WSL linux510-out-base에서 기존 raw Image 및 gzip SHA256/size, gzip 해제 SHA256을 기존 boot 기록과 대조. arch/arm64/boot/.Image.cmd의 기록된 objcopy command 조회(실행하지 않음), 기존 Android LLVM toolchain llvm-objcopy 존재 확인, 이후 동일 변환 옵션으로 별도 임시 파일 생성/cmp를 통한 vmlinux→Image provenance 검증 예정(원본 덮어쓰기 금지). System.map 3개 symbol 주변 행 확인, vendor scripts/faddr2line 및 kernel/kallsyms.c의 size 산정/필터링 코드 조회. 실제 symbol interval과 artifact 관계 확인 후에만 crash offset disassembly 및 DWARF mapping 진행. Kernel 재빌드/CFI 비활성화/offset guard 무시 금지. Target panic 상태 유지, 기존 UART/partial/GPT backup/원본 보존, eMMC write/mount/flash/format/GPT repair/saveenv/DIP 변경/--setrw/임의 재부팅 금지. 모든 명령 짧은 한 줄 단위.

### STEP 5-9-8-5: Boot Image 해시 및 kallsyms Symbol 간격 확인 (2026-12-04 KST)

- 사용자 실제 WSL raw Image SHA256 19ffd7489581c242ddecb06257600ec36ef0d8e80a139e7cc9dbf153efe59fc2, stage0-initramfs/Image-stage0.gz SHA256 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc, gzip -dc 결과 raw SHA256과 동일. 이전 실제 RAM boot 전송 산출물의 기록된 hash와 일치. .Image.cmd 실제 cmd_arch/arm64/boot/Image := llvm-objcopy -O binary -R .note -R .note.gnu.build-id -R .comment -S vmlinux arch/arm64/boot/Image. 현재 vmlinux에서 별도 raw Image 재생성/cmp는 미수행.
- 사용자 실제 System.map adjacent symbol: rcu_do_batch ffffffc008212f38 -> kfree_rcu_work ffffffc008213790, interval 0x858; kernel_wait4 ffffffc0081692cc -> do_wait ffffffc008169578, interval 0x2ac; __cfi_slowpath ffffffc0083273d8 -> __ubsan_handle_cfi_check_fail_abort ffffffc008327580, interval 0x1a8. **3/3 intervals exactly match panic trace sizes**. Vendor kernel/kallsyms.c:258 symbol_end=kallsyms_sym_address(i), :274 *symbolsize=symbol_end-symbol_start. 따라서 이전 ELF st_size/faddr2line derived-size mismatch와 별개로 Panic의 kallsyms size는 현재 System.map으로 설명 가능. Vendor faddr2line:125/164 ELF size read, :175 next ELF symbol interval calculation, :190 section end fallback, :212/219 mismatch checks. 실제 faddr2line의 어떤 내부 ELF symbol이 shorter interval을 만들었는지는 미확인. 다른 kernel이라고 단정할 근거 없음. **Boot artifact hash 및 kallsyms size reconciliation PASS**, 정확한 compiled line mapping은 vmlinux→Image byte equality 및 disassembly 후 가능.
- 사용자 전체 eMMC backup 필수 여부 및 USB 장애 이후 재부팅 필요 여부 문의. 원래 과제 OV5647 sensor 및 DVS bring-up은 eMMC 영구 설치/전체 backup을 필수 전제로 하지 않음. 현재 58.24 GiB user-area backup 미완료(2519 MiB partial 보존), boot0/1 payload backup 미완료, GPT metadata backup 완료. **권고: 전체 backup 및 영구 eMMC 설치는 보류하고 기존 검증된 Fastboot RAM boot를 통한 camera bring-up 우선 진행**, eMMC 내용 변경하지 않는 조건. 영구 설치 목표 자체를 폐기하거나 backup 성공으로 기록하지 않음. Kernel Panic 근본 원인 미확정 및 장시간 안정성 제한을 보고서에 명시. 실제 camera workload 안정성 및 capture 저장/추가 driver/firmware/DT 요구는 별도 검증. eMMC 쓰기 전에는 설치 방식에 따른 보존/복구 및 필요한 범위 backup 다시 검토.
- 현재 이전 신규 UART의 end Kernel panic 확인 및 source/partial/build artifact fingerprints 보존으로 panic 상태 유지 필요 없음. USB data cable 재연결만으로 panic kernel 복구 불가, 물리 USB hardware 고장 단정 금지. **다음 STEP 5-9-9 controlled recovery: 이전 검증된 전원 재인가 방식으로 U-Boot 재진입 허용**, old SerialPort handle 닫기(열린 경우), FTDI UART 1-12/Minicom capture 유지, E850-96 전원 OFF/ON 및 autoboot 중단, U-Boot =>/version 확인. Target data USB cable은 필요시 재연결 가능하나 FTDI 분리 금지, DIP 변경 금지. RAM session/helper/RO flags는 재부팅 후 소실 또는 초기화될 수 있음. 기존 eMMC 부팅 경로/데이터 보호 위해 autoboot 중단, eMMC flash/write/format/saveenv 금지. 실제 전원 재인가/복구 아직 미수행. 이후 기존 Fastboot stage+CRC 방식으로 동일 Image/No-CQE DTB/initramfs 재전송, camera 우선 목적이라면 MMC module은 필요 시까지 미적재. 새로운 RAM boot 실제 검증 및 camera module dependency/DT/power/clock 조회는 별도. U-Boot 재진입에 앞서 근본원인 완전 규명 또는 full backup을 요구하지 않음.
- 선택적 host-only provenance 후속: 기존 clang-r450784e/bin/llvm-objcopy로 .Image.cmd와 동일 옵션 사용, 고유 /tmp raw Image 생성 및 cmp. 일치 후 실제 rcu_do_batch+0x35c/+0x360 등 absolute ELF addresses에 addr2line/disassembly 적용 가능; source mapping이 camera RAM boot의 선행 blocker는 아님. 기존 artifacts 덮어쓰기/재빌드/CFI disable 없음. 기존 UART, partial image, metadata, D: backup 및 source 보존. PowerShell/WSL 짧은 한 줄씩 제공.

### STEP 5-9-9: Kernel Panic 이후 U-Boot 복구 성공 (2026-12-04 KST)

- 사용자 실제 Minicom 출력: U-Boot 2026.01-dirty (Oct 15 2026 - 18:19:33 +0900), WinLink E850-96 board, DRAM 2 GiB (total 4 GiB), 170 devices/21 uclasses/separate devicetree, MMC mmc@12100000:0, UART In/Out/Err serial@13820000. 실제 `=> version` 응답 및 GCC 13.3.0/GNU ld 2.42 확인. 기존 U-Boot 버전 기록과 일치. **STEP 5-9-9 controlled recovery/U-Boot prompt PASS**. 전원 재인가 순간 및 이전 COM handle close 자체는 사용자 출력에 미포함.
- 이번 U-Boot 실제 메시지: MMC environment bad CRC/default environment, /EFI/firmware/ldfw.bin not found/LDFW loading failed(-2), No ethernet found, EFI variables persistence 실패, TRNG SMC init -1/Missing RNG, Boot0000 mmc0 load fail/EFI bootflow err=-14, bootflow USB scan No USB controllers found. 이전 U-Boot 실험의 알려진 메시지 유형과 일치. 현재 로그는 U-Boot에 한정되며 Linux 재부팅 또는 현재 Linux panic 여부를 시험한 것은 아님. U-Boot bootflow USB host scan 실패와 USB Fastboot gadget 기능을 구분: 이전 실제 Fastboot RAM stage 성공 기록 존재, 이번 재부팅 후 Fastboot 재시험 필요.
- Hit any key to stop autoboot:0 이후 실제 EFI bootflow/boot device scan 시도 및 실패 후 `=>` prompt 진입. 이번에는 autoboot 중단 성공으로 기록하지 않음. EFI variable persistence 실패 로그 확인; 부팅 스캔 중 eMMC 쓰기 발생 여부를 이번 출력만으로 독립 확증하지 않음. 추가 reboot 필요 없음.
- 방향: 사용자 이전 백업 필수 여부 질의에 따라 기존 58.24 GiB user-area full backup 및 영구 설치는 보류 권고, 기존 RAM-only No-CQE Linux 부팅을 재현하여 OV5647 먼저 진행. 이전 panic root cause/long-run stability/FMP/SMU/alternate GPT 구조 및 incomplete 2519 MiB partial backup/boot payload 미백업은 미해결 유지. 과제 목표를 위한 RAM camera bring-up은 전체 eMMC backup 완료를 필수 전제로 삼지 않으며 eMMC 수정은 금지. Reboot 이후 이전 RAM files/modules/RO flags 잔존 가정 금지. Camera에 MMC 필요성이 확인되기 전 MMC module load 보류 예정.
- 다음 STEP 5-9-10-1: 현재 U-Boot에서 bdinfo 및 printenv kernel_addr_r fdt_addr_r ramdisk_addr_r kernel_comp_addr_r 조회, 기존 RAM address/LMB 기록과 비교. WSL linux510-out-base의 기존 Image-stage0.gz/boot-stage1-usb-vbus-nocqe.dtb/initramfs-stage1.cpio.gz SHA256 확인(각각 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc, 88d3daec06f785264caaea0b11434c4e4cd289ac297577b8e7a7a00ecd43946b, be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94). 기존 Fastboot RAM-only stage 3개 분리 buffer 및 CRC 재현은 조회 확인 이후 별도 단계. 기존 FTDI/Minicom UART 유지, USBIPD는 대상 gadget 재열거 확인 이후, eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경 금지. 현재 host 원본/partial/GPT backup 보존. 모든 명령 짧은 한 줄씩 제공. 새로운 Linux boot/ACM/OV5647 아직 미수행.

### STEP 5-9-10-1: 재부팅 후 RAM Boot 주소 및 산출물 재검증 성공 (2026-12-04 KST)

- 사용자 실제 U-Boot bdinfo: DRAM bank0 start=0x80000000 size=0x80000000, bank1 start=0x880000000 size=0x80000000, relocaddr=0xfff06000, baudrate=115200, LMB reserved.count=7. Reserved ranges [0xbab00000-0xbfffffff], [0xf0000000-0xf01fffff], [0xfcc00000-0xfcc00fff], [0xfcea4000-0xfcea4fff], [0xfcea6000-0xfceecfff], [0xfceede00-0xffffffff], [0x880000000-0x8ffffffff]. 기존 STEP 5-7-2와 동일한 RAM layout. 실제 printenv kernel_addr_r=0x80000000, fdt_addr_r=0x8c000000, ramdisk_addr_r=0x8c300000, kernel_comp_addr_r=0x88000000 모두 기존 주소와 일치.
- 사용자 실제 WSL linux510-out-base 3개 SHA256 재조회: stage0-initramfs/Image-stage0.gz 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc; dt-verify/boot-stage1-usb-vbus-nocqe.dtb 88d3daec06f785264caaea0b11434c4e4cd289ac297577b8e7a7a00ecd43946b; stage1-initramfs/initramfs-stage1.cpio.gz be79aedb6241ffd155261713019edadea8bb883bc11824e9d61a9efdeb312f94. 모두 이전 실제 RAM boot artifact 기록과 일치. **STEP 5-9-10-1 RAM layout 및 boot artifact fingerprint 재검증 PASS**. 기존 raw kernel decompression output bound [0x80000000,0x83000000), compressed buffer [0x88000000,0x89400000), DTB buffer [0x8c000000,0x8c040000), initramfs buffer [0x8c300000,0x8c600000) 간 비중첩 및 현재 LMB reservation 비중첩 확인. 이번 출력은 SHA256 및 layout 확인이며 실제 RAM 재적재/부팅은 아직 미수행.
- 다음 STEP 5-9-10-2: 기존 검증된 Fastboot RAM-only 절차 재사용. WSL 기존 UART LOG offset/inode 새로 기록, U-Boot fastboot -l 0x8c000000 -s 0x40000 usb 0. Windows usbipd list로 VID:PID 18d1:0002 실제 USB download gadget 확인, 해당 BUSID만 필요시 bind 및 attach --wsl, 기존 FTDI 0403:6001 Attached 유지. BUSID 1-11은 실제 조회에서 일치할 때만 사용. WSL fastboot devices -l로 단일 target/serial 확인(이전 00450ae50e9c23e0 재사용 여부 확인), 기존 No-CQE DTB만 fastboot stage로 RAM download, 성공 후 Minicom Ctrl+C, U-Boot crc32 0x8c000000 0x27670 기대 f64e87f0. 실패/불일치 시 다음 transfer 금지, 실제 initramfs/kernel stage 및 booti는 후속 단계. Fastboot flash/erase/format/boot/reboot 및 eMMC write/saveenv/GPT repair/DIP 변경 금지. 이전 backup partial/GPT metadata/host artifacts/UART 보존. 새로운 Linux RAM boot 이후 MMC module은 camera 필요 확인 전 보류. 전체 backup/영구 설치 및 panic root cause 미해결 유지. 짧은 개별 명령으로 제공.

### STEP 5-9-10-2-1: Fastboot gadget 재열거 및 WSL attach 대기 (2026-12-04 KST)

- 사용자 실제 Minicom에서 Fastboot 시작 후 Windows usbipd list: 1-11 VID:PID 18d1:0002 USB download gadget Shared, 기존 FTDI 1-12 0403:6001 Attached. **재부팅 이후 Windows Fastboot gadget enumeration PASS**. 이전 Linux panic 후의 descriptor 요청 실패와 달리 정상 VID/PID 및 gadget 이름 확인. 실제 WSL 전달은 아직 미완료.
- 사용자 실제 WSL RECOVERY_LOG_OFFSET=337972 B, RECOVERY_LOG_ID=2096:39502 저장, fastboot devices -l 출력 없음. Windows 1-11 Shared는 USBIPD 공유 설정만 된 상태로 Attached와 다름. 이번 출력 기준 WSL attach 미수행/미완료가 직접적인 우선 확인 사항. Fastboot protocol 실패 또는 USB hardware 고장으로 단정하지 않음. 실제 RAM stage/CRC 미수행.
- 다음: Minicom Fastboot 대기 유지, 관리자 PowerShell usbipd attach --wsl --busid 1-11 (이미 Shared이므로 bind 생략), usbipd list에서 1-11 및 기존 FTDI 1-12 Attached 확인. WSL fastboot devices -l 단일 대상 및 기존 serial 00450ae50e9c23e0 확인 후 timeout 60s fastboot -s 00450ae50e9c23e0 stage dt-verify/boot-stage1-usb-vbus-nocqe.dtb. 성공 후 Minicom Ctrl+C 및 crc32 0x8c000000 0x27670 기대 f64e87f0. attach 실패/serial 불일치/stage 실패 시 중단 및 실제 출력 확인. 이전 FTDI detach/재부팅/USB cable 분리 불필요. eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경 금지. 기존 UART/partial/GPT backup/boot artifacts 보존. 전체 backup/영구 설치/panic root cause 미해결 유지.

### STEP 5-9-10-2-2: No-CQE DTB Fastboot 재전송 및 CRC 검증 성공 (2026-12-04 KST)

- 사용자 실제 관리자 PowerShell usbipd attach --wsl --busid 1-11 성공(Ubuntu-24.04/NAT). usbipd list에서 1-11 VID:PID 18d1:0002 USB download gadget Attached, 기존 FTDI 1-12 0403:6001 Attached 유지. WSL fastboot devices -l 단일 대상 기존 serial 00450ae50e9c23e0, Android Fastboot, usb:1-2 확인. 이전 STEP 5-9-10-2-1의 Shared/WSL 미연결 상태 해결.
- 사용자 실제 U-Boot fastboot -l 0x8c000000 -s 0x40000 usb 0, WSL timeout 60s fastboot -s 00450ae50e9c23e0 stage dt-verify/boot-stage1-usb-vbus-nocqe.dtb, Sending 157 KB OKAY [0.017s], total 0.054s. U-Boot 다운로드 161392 B 완료, `=>` prompt 복귀 및 crc32 0x8c000000 0x27670 결과 f64e87f0 (8c000000~8c02766f). 기존 No-CQE DTB 크기/CRC와 일치. **STEP 5-9-10-2-2 WSL attach, Fastboot RAM-only DTB stage 및 CRC32 PASS**. 이번 CRC 일치가 실제 Linux boot 성공을 의미하지 않음.
- 이번 실제 Minicom 전송 로그에 dwc3-generic-peripheral usb@0 request was not queued to ep1in-bulk 경고 3회. 이전 Fastboot 실험과 같은 유형, 실제 transfer/CRC 성공, 근본 원인 미확정. 이전 Linux backup 중 Kernel Panic과 별개로 현재 U-Boot 전송 범위에서 판정. RECOVERY_LOG_OFFSET=337972 B/ID=2096:39502 이전 기록 유지, 이번 전체 UART 신규 snapshot은 아직 미제공.
- 다음 STEP 5-9-10-3: 기존 RAM DTB 보존, U-Boot fastboot -l 0x8c300000 -s 0x300000 usb 0, 관리자 PowerShell usbipd list로 18d1:0002 실제 BUSID/Shared 또는 Attached 확인 후 필요한 경우만 attach --wsl --busid 1-11. 기존 FTDI 유지. WSL fastboot devices -l 단일 기존 serial 확인 후 timeout 60s fastboot -s 00450ae50e9c23e0 stage stage1-initramfs/initramfs-stage1.cpio.gz. 기존 2327395 B=0x238363 기대. 성공 후 Minicom Ctrl+C, crc32 0x8c300000 0x238363 기대 d50ea3ad 및 기존 DTB crc32 0x8c000000 0x27670 기대 f64e87f0. 두 CRC 일치 후 kernel stage 별도 진행. 실패/불일치 시 중단. eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경/추가 재부팅 금지. 기존 artifacts/partial/GPT backup 보존, full backup/영구 설치/panic root cause 미해결 유지, RAM camera bring-up 우선. 짧은 한 줄 명령 제공.

### STEP 5-9-10-3: Stage 1 Initramfs Fastboot 재전송 및 CRC 검증 성공 (2026-12-04 KST)

- 사용자 실제 U-Boot `fastboot -l 0x8c300000 -s 0x300000 usb 0`, WSL `fastboot devices -l` 단일 기존 serial 00450ae50e9c23e0/Android Fastboot/usb:1-2, `timeout 60s fastboot -s 00450ae50e9c23e0 stage stage1-initramfs/initramfs-stage1.cpio.gz`: Sending 2272 KB OKAY [0.174s], total 0.205s. U-Boot 2327395 B 다운로드 완료 및 `=>` prompt 복귀. 이번 Windows USBIPD 출력 및 전체 UART snapshot은 미제공.
- 사용자 실제 `crc32 0x8c300000 0x238363` = d50ea3ad (8c300000~8c538362), `crc32 0x8c000000 0x27670` = f64e87f0 (8c000000~8c02766f). 기존 STEP 5-9-10-1 및 이전 검증 기록의 크기/CRC 기준과 일치. **STEP 5-9-10-3 Initramfs RAM-only stage/CRC 및 기존 No-CQE DTB 보존 PASS**. DWC3 ep1in-bulk request not queued 경고 3회, transfer 및 CRC 일치, 근본 원인 미확정.
- 다음 STEP 5-9-10-4: 기존 STEP 5-7-7과 동일하게 U-Boot `fastboot -l 0x88000000 -s 0x1400000 usb 0`, Windows USBIPD에서 18d1:0002 실제 BUSID 확인 및 필요시에만 WSL attach(기존 FTDI 유지), WSL fastboot devices -l 단일 대상/serial 확인. 기존 `stage0-initramfs/Image-stage0.gz` 19153915 B (0x12443fb), SHA256 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc 확인 후 `timeout 60s fastboot -s 00450ae50e9c23e0 stage stage0-initramfs/Image-stage0.gz`. 성공 후 Minicom Ctrl+C(이미 prompt 복귀 시 불필요) 및 CRC32 kernel 0x88000000/0x12443fb=53753da7, DTB 0x8c000000/0x27670=f64e87f0, initramfs 0x8c300000/0x238363=d50ea3ad 재검증. 실패/불일치 시 중단. 압축 해제 및 booti는 별도 단계. 실제 kernel 재전송/Linux boot/ACM/camera 미수행. eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경/추가 재부팅 금지. 기존 UART/FTDI/partial/GPT backup/artifacts 보존. 전체 backup/영구 설치/panic root cause 미해결 유지. 반복 전송 결과는 실험 로그 중심, 보고서 추가는 유의미한 기능 검증 시 기존 형식에 맞춰 판단. 모든 명령 짧은 한 줄씩 제공.

### STEP 5-9-10-4: 압축 Kernel Fastboot 재전송 및 전체 RAM 산출물 CRC 검증 성공 (2026-12-04 KST)

- 사용자 실제 WSL fastboot devices -l 단일 대상 00450ae50e9c23e0/Android Fastboot/usb:1-2 확인, stage0-initramfs/Image-stage0.gz SHA256 940ac5950e0aedb6b715deca60d8625e2b2cb2fdd1cdbd1c43e960d597ef40fc 기존 기준과 일치. timeout 60s fastboot -s 00450ae50e9c23e0 stage stage0-initramfs/Image-stage0.gz 결과 Sending 18704 KB OKAY [1.446s], total 1.448s. U-Boot fastboot -l 0x88000000 -s 0x1400000 usb 0, 19153915 B 다운로드 완료 및 => prompt 복귀. 표시 전송 시간 기준 약 13.25 MB/s (USBIPD/준비/CRC 시간 제외). 이번 Windows USBIPD 출력 및 전체 UART snapshot은 미제공.
- 사용자 실제 crc32 0x88000000 0x12443fb=53753da7 (88000000~892443fa), crc32 0x8c000000 0x27670=f64e87f0 (8c000000~8c02766f), crc32 0x8c300000 0x238363=d50ea3ad (8c300000~8c538362). 모두 기존 기준과 일치. **STEP 5-9-10-4 압축 Kernel RAM-only stage 및 3개 boot artifact CRC32 PASS**. DWC3 ep1in-bulk request not queued 경고 3회 재현, 전송/CRC 일치, 근본 원인 미확정. 이번 재전송은 기존 경로 재현이며 Linux boot 성공을 의미하지 않음.
- 다음 STEP 5-9-10-5: 기존 STEP 5-8-1 검증 절차 재현. Minicom에서 unzip 0x88000000 0x80000000 0x03000000 (48 MiB 출력 한도), 예상 Uncompressed size 46926148 B (0x2cc0944), printenv filesize=2cc0944, crc32 0x80000000 0x2cc0944=ffaf7bbe, md.b 0x80000038 4=41 52 4d 64, crc32 0x8c000000 0x27670=f64e87f0, crc32 0x8c300000 0x238363=d50ea3ad. 각 명령 한 줄씩, 불일치/오류 시 중단. 압축 해제 성공 후 별도 DTB/boot 환경 확인 및 booti 단계 진행. 실제 압축 해제/Linux boot/ACM/camera 미수행. 기존 FTDI/UART/partial/GPT backup/artifacts 보존, eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경/추가 재부팅 금지. 전체 backup/영구 설치/panic root cause 미해결 유지, MMC camera 필요성 확인 전 적재 보류. 반복 전송 결과는 실험 로그 중심, 보고서 수정 보류.

### STEP 5-9-10-5: Kernel 압축 해제 및 전체 RAM 산출물 무결성 재검증 성공 (2026-12-04 KST)

- 사용자 실제 Minicom U-Boot unzip 0x88000000 0x80000000 0x03000000 성공, Uncompressed size 46926148 = 0x2CC0944, printenv filesize=2cc0944, crc32 0x80000000 0x2cc0944=ffaf7bbe (80000000~82cc0943), md.b 0x80000038 4=41 52 4d 64 (ARMd). 기존 STEP 5-8-1 기준과 일치. 기존 48 MiB bounded output 사용.
- 사용자 실제 crc32 0x8c000000 0x27670=f64e87f0 및 crc32 0x8c300000 0x238363=d50ea3ad, prompt 복귀. **STEP 5-9-10-5 Kernel 압축 해제/크기/CRC/magic 및 No-CQE DTB/Stage1 initramfs 보존 PASS**. 세 boot artifact RAM 준비 완료, 실제 Linux boot는 아직 미수행. 이번 전체 UART snapshot 미제공.
- 다음 STEP 5-9-10-6: 기존 STEP 5-8-1의 DTB/부팅 환경 검증 재현. Minicom fdt addr 0x8c000000, fdt header (magic d00dfeed/totalsize 0x27670/version 17/last compatible 16), fdt print /chosen bootargs (기존 maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=usb dummy_hcd.num=0 e850.vbus=1 유지), fdt print /dwmmc0@12100000 (support-cmdq 부재, status okay, cqhci_mem resource 등 기존 구성 유지), printenv bootargs fdt_high initrd_high. bootargs 미정의 유지, relocation 변수 미정의이면 기존 성공 절차대로 RAM 환경에 setenv fdt_high 0x90000000 및 setenv initrd_high 0x90000000 각각 설정, 이미 동일하면 생략, 예상 외 환경/DTB/오류 시 중단. printenv fdt_high initrd_high로 확인 후 결과 제출, booti는 별도 단계. Linux runtime No-CQE/CQE capability, ACM/camera 미수행. 기존 FTDI/UART/partial/GPT backup/artifacts 보존, eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경/추가 재부팅 금지. 전체 backup/영구 설치/panic root cause 미해결 유지. MMC module camera 필요성 확인 전 적재 보류. 보고서 기존 형식 유지, 이번 반복 준비 절차는 실험 로그 중심. 모든 명령 짧은 한 줄씩 제공.

### STEP 5-9-10-6: No-CQE DTB 및 RAM Boot 환경 최종 검증 성공 (2026-12-04 KST)

- 사용자 실제 U-Boot fdt addr 0x8c000000 성공, fdt header magic d00dfeed, totalsize 0x27670 (161392 B), version 17/last_comp_version 16, off_dt_struct 0x38/off_dt_strings 0x22b6c, size_dt_struct 0x22b34/size_dt_strings 0x4b04. fdt print /chosen bootargs에서 maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=usb dummy_hcd.num=0 e850.vbus=1 확인(터미널 줄바꿈 연결). 기존 STEP 5-8-1 기준 일치.
- 사용자 실제 fdt print /dwmmc0@12100000 전체 출력: support-cmdq 부재, compatible samsung,exynos-dw-mshc, status okay, reg-names dw_mmc/cqhci_mem 및 cqhci_mem 0x12108000/0x200, fmp-id/ smu-id 0, mmc-inline-crypt, enable-ulp-mode, HS200/HS400/enhanced-strobe 및 slot bus-width 8 유지. 실제 runtime CQE capability/동작은 미검증.
- 사용자 실제 printenv bootargs fdt_high initrd_high 세 변수 not defined; setenv fdt_high 0x90000000 및 setenv initrd_high 0x90000000 각각 실행, printenv fdt_high initrd_high 양쪽 0x90000000 확인. bootargs는 미정의 상태 유지, DTB bootargs 사용 예정. **STEP 5-9-10-6 DTB/bootargs/No-CQE 구조 및 RAM relocation 환경 검증 PASS**. 아직 booti/Linux boot 미수행. 기존 UART 전체 신규 snapshot 미제공.
- 다음 STEP 5-9-10-7: 기존 STEP 5-8-2 성공 명령 Minicom booti 0x80000000 0x8c300000:0x238363 0x8c000000 한 줄 실행. ramdisk/DTB relocation OK, Starting kernel, Linux 5.10.157, PID1, Stage1 USB mode, BASE/USB/VBUS 신규 loader(이전 34/2/1), UDC 13600000.dwc3, ACM gadget bound, VBUS on, USB_STATE 및 ACM shell ready 로그 확인. 이전 값/시간은 비교 기준, 이번 실측은 별도 기록. 기존 UART/FTDI/Minicom 유지, 새 로그는 이번 booti부터 분리하여 보존. panic/Oops/실패 시 추가 명령/재부팅 금지, 실제 로그 제출. target ACM ready와 Windows COM 재열거/양방향 shell은 별개로 판정. 이후 ACM 통신 및 runtime 환경 조회, MMC module 적재 없이 camera 경로 조사 우선. 기존 partial/GPT backup/artifacts 보존, eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경 금지. 전체 backup/영구 설치/panic root cause 미해결 유지. 이번 준비 절차 보고서 수정 보류, 실제 기능 결과 확보 시 기존 보고서 형식에 맞춰 반영 여부 판단.

### STEP 5-9-10-7: Kernel Panic 이후 No-CQE Linux RAM Boot 및 Target ACM 초기화 복구 성공 (2026-12-04 KST)

- 사용자 첨부 이번 부팅 단독 UART snapshot stage1-recovery-boot-20261204_172651-dyz5FE.txt 직접 검증: 81738 B, LF 925개/splitlines 925줄, SHA256 5f4ae962810efba2f6464e3552e73ff5b0637ddf40183a2f6e0f0e5769882405. 첫 행 booti 0x80000000 0x8c300000:0x238363 0x8c000000, 마지막 36.014987s usb_notify reserve_state_check booting delay finished(925행), booti 1회. 692행 '[    4' 불완전 로그 및 4.724659~4.759119s 사이 일부 메시지 누락 가능성 확인. 원본과 Windows 사본의 hash 일치 여부 별도 미제공. 전체 raw file은 기존 원칙대로 저장소에 미업로드, 사용자 원본 보존.
- 실제 ramdisk relocation 0x8fdc7000~0x8ffff363 OK, DTB relocation 0x8fd9c000~0x8fdc666f OK, Starting kernel(5~11행), Linux 5.10.157-g3b6b9ca51034-dirty, aarch64/EL1/CPU0, 기존 cmdline maxcpus=1 cpuidle.off=1 rdinit=/init e850.stage1=usb dummy_hcd.num=0 e850.vbus=1 유지, Memory 3484276K/4194304K available/241664K CMA reserved(100행). PID1 1.867329s(314행), USB boot mode 1.930537s(319행). BASE 34/0 at 5.550797s(790행), USB 2/24 at 5.969112s(840행), VBUS 1/24 at 6.302184s(887행), 총 loader OK 37개. UDC 13600000.dwc3 6.018264s(847행), ACM bound /dev/ttyGS0 6.096703s(860행), e850-vbus on 반환 0 at 6.273221s(883행), USB CONNECTED 6.620676s/CONFIGURED 7.289745s(917~918행), ACM shell ready 16.351686s(919행). **STEP 5-9-10-7 Linux RAM boot 및 target BASE/USB/VBUS/ACM 초기화 복구 PASS**. 기존 STEP 5-8-2 PID1 1.869756s/CONFIGURED 6.751947s/ACM ready 16.362929s와 비교해 기존 기능 경로 재현. 이번 캡처에서 Kernel Panic/Oops/Call Trace 미관찰; 장기 안정성 및 이전 panic 원인 해결 입증 아님.
- 기존 경고 재현: TRNG SMC -1/No RNG, KVM/HYP/KASLR 제한, regulatory.db/initial console, unsigned/out-of-tree module taint, ITMON Invalid Keep data/probe -12(412~414행; loader OK와 probe FAIL 별개), pinctrl sysreg_cmgp/muxed EINT(603~606행), CP ECT table 누락, ACPM MFD but_zones I2C 생성 실패(782~784행), USB PHY dummy regulator/SS ReWA/TCXO 및 USB redriver/QoS/VBUS 경고, vdd_ldo32/vdd_ldo30/vmmc disabling(922~924행). 기존 STEP 5-8-3의 알려진 유형과 비교했으며 이전 raw snapshot과의 전수 동일성 비교는 미수행. 초기 media/V4L2 core(164~165행), clock setup(599행), I2C 0/1/2 및 HSI2C 400 kHz(609~617행), pd-is initialized(756~758행), PMIC probe 확인. Camera-specific OV5647/CSI probe/stream 미검증. 이번 로그에 dwmmc/eMMC/CQE 적재/READ 실패 기록 없음; MMC runtime 상태는 shell에서 별도 조회. 기존 MMC READ/GPT/backup panic 미해결 유지.
- 다음 STEP 5-9-10-8-1: Windows 관리자 PowerShell usbipd list 및 Get-PnpDevice -PresentOnly -Class Ports | Format-Table Status,FriendlyName,InstanceId -AutoSize, USB ACM 1d6b:0104/실제 COM 번호 확인. 기존 FTDI 0403:6001 Attached 유지. COM12는 과거 값으로 재확인 필요, Windows ACM에 대한 WSL attach/bind 불필요. 다음 별도 단계에서 실제 COM SerialPort 115200 8N1/DTR RTS 및 기존 포트 객체 상태 확인 후 양방향 shell 검증, runtime DT/모듈/장치 및 camera 경로 읽기 전용 조회. 현재 Windows ACM 재열거/실제 shell 통신/OV5647 미검증. MMC module camera 필요 확인 전 적재 보류, 기존 FTDI/UART/partial/GPT backup/artifacts 보존, eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경/재부팅 금지. 전체 backup/영구 설치/panic root cause 미해결. 보고서 기존 부팅 경로의 복구 재현으로 이번에는 실험 로그 중심, shell 복구 및 camera 기능 검증 시 추가 반영 판단.

### STEP 5-9-10-8-1: Windows USB ACM 재열거 및 COM12 확인 성공 (2026-12-04 KST)

- 사용자 실제 관리자 PowerShell usbipd list: BUSID 1-11 VID:PID 1d6b:0104 USB 직렬 장치(COM12) Not shared, FTDI 1-12 VID:PID 0403:6001 Attached 유지. Persisted USB download gadget/LK bootloader는 이전 공유 기록이며 현재 장치와 구분. Get-PnpDevice -PresentOnly -Class Ports 결과 COM12 Status OK, InstanceId USB\VID_1D6B&PID_0104\E850-STAGE1 확인. **STEP 5-9-10-8-1 Windows ACM 재열거 PASS**, 이전 성공 COM12와 일치. COM12 직접 Windows 접근 예정이므로 USBIPD bind/attach 불필요. 실제 포트 개방/양방향 명령 응답 아직 미검증.
- 다음 STEP 5-9-10-8-2: 이전 STEP 5-8-4 방식으로 PowerShell 기존 $p 객체의 PortName/IsOpen 확인, 기존 COM12 handle이 열려 있을 때만 Close, 다른 포트에는 영향 금지. 신규 System.IO.Ports.SerialPort('COM12',115200,'None',8,'One'), DtrEnable/RtsEnable true, Open 및 IsOpen 확인. CR로 echo E850_RECOVERY_ACM_OK; id; uname -a; tty 전송 후 ReadExisting, 실제 marker/uid=0/5.10.157-g3b6b9ca51034-dirty/aarch64/ttyGS0 및 / # prompt 확인. 명령 echo만으로 PASS 판단 금지. 오류 시 중단, UART/FTDI 유지. 이후 별도 읽기 전용 runtime DT/모듈/마운트/카메라 경로 조사. MMC 모듈 적재 보류, eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경/재부팅 금지. 기존 partial/GPT backup/artifacts 유지, 전체 backup/영구 설치/panic root cause 미해결. 보고서 반복 재열거 결과 수정 보류. 모든 명령 한 줄씩.

### STEP 5-9-10-8-2: Kernel Panic 이후 Windows COM12 양방향 Root Shell 복구 성공 (2026-12-04 KST)

- 사용자 실제 Windows PowerShell 기존 $p.PortName=COM12/IsOpen=False, 신규 System.IO.Ports.SerialPort('COM12',115200,'None',8,'One'), DtrEnable=True/RtsEnable=True, Open 및 IsOpen=True. CR 명령 echo E850_RECOVERY_ACM_OK; id; uname -a; tty 실행 후 ReadExisting에서 BusyBox v1.30.1 (Ubuntu 1:1.30.1-7ubuntu3.1) ash banner, 실제 marker E850_RECOVERY_ACM_OK, uid=0 gid=0, Linux (none) 5.10.157-g3b6b9ca51034-dirty #2 SMP PREEMPT Fri Nov 27 15:02:46 KST 2026 aarch64 GNU/Linux, /dev/ttyGS0, / # prompt 확인. **STEP 5-9-10-8-2 COM12 실제 양방향 root shell PASS**, STEP 5-9-10의 RAM boot/ACM 복구 경로 성공. 이전 eMMC 백업 중 panic 근본 원인/장기 안정성 해결을 의미하지 않음.
- 기존 EXP-044/045/049 소스 통합, CAMERA_CIS_OV5647_OBJ=m 및 ISP bypass 적용, 기존 빌드 기록 is-cis-ov5647.ko aarch64/동일 vermagic/depends fimc-is, merged DT의 is_sensor_ov5647@36 및 ov5647@36 노드 확인 이력 재검토. 기존 Stage1은 42개 .ko 및 base/usb/vbus/mmc plan만 포함하도록 설계된 최소 RAM rootfs이며 카메라 자동 적재 제외. 현재 runtime camera DT/모듈/노드 및 물리 센서 연결/전원 상태는 아직 미확인. 기존 부팅 산출물 재빌드 불필요, 현재 runtime 상태 조회 후 필요한 camera dependency closure 및 RAM 전송 방안 검토.
- 다음 STEP 5-9-10-9: 현재 열린 PowerShell $p 유지, target cat /proc/cmdline, cat /proc/mounts, cat /proc/partitions, cat /proc/modules, ls -l /sys/bus/i2c/devices, find /sys/firmware/devicetree/base -name '*ov5647*', find /lib/modules -name '*ov5647*' 및 -name '*fimc-is*' 등 읽기 전용 runtime baseline 조사. /sys/firmware/devicetree/base/dwmmc0@12100000 및 support-cmdq 부재 별도 확인. 명령은 짧은 한 줄 단위 Write(CR)/ReadExisting, 긴 출력은 추가 ReadExisting으로 prompt까지 확인. 실제 모듈 적재, I2C scan, GPIO/regulator/clock 제어 및 device bind는 미수행/보류. 이후 WSL 기존 소스/빌드/DT/의존성 비교 및 camera 실험 단계 별도 설계. 기존 FTDI/UART/partial/GPT backup/artifacts 보존, MMC module 적재/eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경/임의 재부팅 금지. 전체 backup/영구 설치/panic root cause 미해결. 보고서는 이번 기존 shell 복구 재현을 실험 로그에 기록하고 신규 카메라 기능/새로운 재현 근거 확보 시 기존 한국어 보고서 형식에 맞춰 추가 여부 판단.

### STEP 5-9-10-9: RAM-only Linux runtime baseline 및 OV5647 DT/I2C Client 등록 확인 (2026-12-04 KST)

- 사용자 첨부 PowerShell 실행 결과(11171 B, splitlines 171, SHA256 a88850faca224f454538baf7d938820d8537d3ceb4168ffcbe7d29030ae39c60) 직접 분석. /proc/cmdline 기존 maxcpus=1/cpuidle.off=1/rdinit=/init/e850.stage1=usb/dummy_hcd.num=0/e850.vbus=1 유지. /proc/mounts rootfs rw, proc/sysfs/devtmpfs/configfs만 존재, eMMC mount 없음. /proc/partitions ram0~ram15만 존재, mmcblk 장치 없음. /proc/modules 37개 기존 BASE/USB/VBUS 적재 확인, MMC/CQE 및 fimc_is/is_cis_ov5647 미적재. RAM rootfs size 1742136k는 파일시스템 한도이며 실제 가용 메모리와 구분.
- 실제 runtime /sys/firmware/devicetree/base/dwmmc0@12100000 listing에서 support-cmdq 부재 및 나머지 속성 존재 확인. 실제 CQE 동작/READ 복구는 미검증. /sys/bus/i2c/devices에 i2c-0/1/2/7/8, 7-0036 -> ../../../devices/platform/138c0000.hsi2c/i2c-7/7-0036 등록. runtime DT find에서 /hsi2c@138C0000/ov5647@36, /is_sensor_ov5647@36 및 /__symbols__/is_sensor_ov5647 확인. **STEP 5-9-10-9 runtime baseline/No-CQE DT/OV5647 DT 및 I2C client 등록 PASS**. DT 기반 client 등록은 물리 센서 ACK/Chip ID/probe 성공 증거 아님. find /lib/modules -name '*ov5647*' 및 '*fimc-is*' 출력 없음; 최소 Stage1 camera 모듈 미포함 설계와 일치. 실제 sensor 연결/전원/CSI/영상 미검증.
- 다음 STEP 5-9-10-10: 기존 COM12 $p 유지, read-only target cat /sys/bus/i2c/devices/7-0036/name, readlink -f /sys/bus/i2c/devices/7-0036/of_node, ls -l /sys/bus/i2c/devices/7-0036/driver (없으면 미바인딩 가능), cat /proc/meminfo, ls -l /sys/class/video4linux 확인. WSL linux510-out-base 기존 stage1-initramfs/root 전체 144개 module staging tree 및 metadata 존재 확인, KVER=5.10.157-g3b6b9ca51034-dirty, find 두 .ko 및 크기 확인, modprobe -C /dev/null -d ROOT -S KVER --show-depends fimc-is/is-cis-ov5647로 재귀 의존성 조회(호스트 dry plan, 실제 삽입 금지). 현재 37개와 비교하여 신규 module 수/크기/firmware/transfer method 검토. 기존 source/boot artifacts/원본 module tree 유지. 별도 strip/패키징/전송/적재는 후속 단계. CN4 OV5647 실제 연결 및 방향은 사용자 확인 필요, 현재 전원 상태에서 탈부착 금지. MMC 적재 및 I2C scan/GPIO/regulator/clock 변경 보류. eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경/재부팅 금지, 기존 FTDI/UART/partial/GPT backup 유지. 보고서 반영 후보: 최초 runtime OV5647 DT/client 등록, 실제 센서 기능 확인과 구분하여 후속 camera 실험과 함께 정리. 이번 raw attachment 미업로드, 보고서 수정 보류.

### STEP 5-9-10-10: OV5647 Client 미바인딩 확인 및 Camera 의존성 closure 조사 (2026-12-04 KST)

- 사용자 실제 COM12 조회: 7-0036/name=exynos-is-cis-ov564, of_node=/sys/firmware/devicetree/base/hsi2c@138C0000/ov5647@36, driver symlink 없음(No such file or directory), /sys/class/video4linux total 0. DT 기반 I2C client 등록 상태이나 driver binding/물리 ACK/Chip ID/영상 기능 미검증. /proc/meminfo MemTotal 3746132 kB, MemAvailable 3458252 kB, CmaTotal 241664 kB, CmaFree 238280 kB. 현재 시점의 조회값이며 DMA allocation 성공을 보장하지 않음. CN4 실제 모듈 연결 여부 답변 미제공.
- 사용자 첨부 WSL 원본 13066 B/82줄/SHA256 1da5bb433ae87f5bcdfc3dd7132e3d13d8271525d288bbefe1679bd2ca17bed6 직접 분석. 기존 stage1-initramfs/root/lib/modules/5.10.157-g3b6b9ca51034-dirty 144개 .ko 유지, is-cis-ov5647.ko 662K/fimc-is.ko 55M 표시(정확한 바이트/strip 후 크기 미검증). modprobe --show-depends fimc-is 34 insmod 행/19 unique, is-cis-ov5647 35행/20 unique. 하이픈/밑줄 정규화 후 이전 실제 37개 적재 목록과 대조: 기존 10개(exynos_pmu, ect_parser, dss, exynos_acpm, exynos_el3_mon, exynos_pm_qos, cmupmucal, exynos_itmon, clk_exynos, pinctrl_samsung_core), 신규 10개(first occurrence order: exynos-btsops3830, exynos-bts, camerapp, votf, dma-buf-container, phy-exynos-mipi, samsung-iommu-group, samsung_iommu, fimc-is, is-cis-ov5647). **STEP 5-9-10-10 runtime client 상태/host module 및 정적 dependency 조사 PASS**. 실제 dependency loading/firmware/probe는 미수행, 기존 ITMON probe 실패 등은 유지.
- 사용자 요구: 개별 전송/검증 반복 대신 부팅 후 전체 모듈을 사용할 수 있는 환경 및 최종 전원 인가 자동 부팅 방향 명확화. 제안: 기존 검증된 최소 Stage1 recovery 이미지 보존, 별도 통합 RAM rootfs에 전체 144개 모듈 파일/metadata 및 필요한 userspace/firmware를 준비, 서명된 모듈 원본 유지 및 unsigned 사본만 debug-strip/metadata/depmod 검증. 전체 파일 가용과 전부 자동 적재는 구분. 초기 통합 이미지에서는 기존 BASE/USB/VBUS 37개만 자동 적재 유지, camera 등은 명시적 group으로 검증한 후 검증된 그룹만 자동 적재 후보. 현재 MMC/WD/CPUHP 등 위험/미검증 모듈 자동 적재 금지. 기존 root/boot-root/No-CQE DTB/Kernel/Stage1 archive 불변. 새 이미지 압축 크기 및 RAM/LMB/relocation 범위 확인 후 별도 boot 계획(현재 0x300000 initramfs buffer 확대 필요 가능성), 실제 새 이미지 전송/재부팅 전 별도 확인. 전원 인가만으로 자동 부팅/영구 rootfs는 eMMC READ/GPT/backup panic 원인 및 안전한 저장장치 부팅 경로 해결 또는 검증된 대체 경로 필요, 현재 완료 아님.
- 다음 STEP 5-9-10-11: WSL에서 별도 full-ram-root staging 디렉터리에 기존 boot-root 복사 및 full 144-module tree 복사, 원본 보존 확인, file count/size 및 기존 Android LLVM llvm-strip/gen_init_cpio 위치 확인. 이후 사본 최적화/depmod/카메라 plan/firmware 조사/압축 검증을 호스트에서 묶어 진행. 현재 COM12/Minicom/전원 유지, 실제 insmod/I2C scan/카메라 핫플러그/전원 변경/재부팅 금지. eMMC flash/write/erase/format/saveenv/GPT repair/DIP 변경 금지, 기존 FTDI/UART/partial/GPT backup 보존. 보고서 후속 통합 rootfs 및 camera 실측 결과 확보 시 기존 형식 반영, 현재 수정 보류.

### STEP 5-9-10-10-A: 최종 통합/영구 부팅 목표 재정립 및 교수님/Linaro 자료 재검토 (2026-12-04 KST, 문서 검토)

- 사용자 목표 명확화: 물리 POWER 버튼으로 전원 인가 후 bootloader가 Linux를 자동 부팅하고 필요한 모듈/서비스를 초기화하여 HDMI에서 Linux 화면을 볼 수 있는 통합 환경. 현재 RAM-only BusyBox shell은 개발/복구 중간 단계이지 최종 목표가 아님. 별도 신규 보드 명령 실행 없음. 과제의 정확한 평가 범위(특히 학생 직접 플래싱, GUI desktop)는 원본 강의 HTML을 이번 세션에서 재확보하지 못해 확정하지 않음. 기존 EXP-045의 슬라이드 10 읽기 전용/플래싱 담당자 제한 기록 유지.
- 실제 교수님 저장소 원문 재조회: [Linux boot manual](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/E85096-LINUX510-BOOT.md) 0/2/5/8.1/8.2/9.2/9.3절: LK → eMMC boot.img → initramfs → Debian 12 switch_root (reference p24), systemctl is-system-running=running, HDMI 1080p/tty1 login 및 OV5647 수동 modprobe 성공 기록. 8.1절 udev 자동 camera 적재 중 panic 및 blacklist 조치 이력 확인. [build-rootfs.sh](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/tools/linux510/build-rootfs.sh) 실제 소스에 debootstrap ARM64 bookworm, systemd/udev/kmod/i2c-tools/v4l-utils/python3/numpy/SSH, 모듈/depmod, HDMI/Wi-Fi service enable 및 blacklist 구성 확인; reference init의 switch_root 경로 확인. [BRINGUP_STATUS](https://github.com/philipdekim-OnD01/e85096-dvs-bringup/blob/main/docs/BRINGUP_STATUS.md) 실제 reference 보드 cold boot HDMI 검증 및 OV5647/DVS 실험 이력 확인. 교수님 보드 결과를 사용자 실측으로 간주하지 않음. 교수님 LK용 boot.img/partition flash 명령을 사용자 U-Boot에 직접 적용 금지.
- 공식 [U-Boot E850-96 안내](https://docs.u-boot.org/en/latest/board/samsung/e850-96.html), [Linaro BSP](https://gitlab.com/Linaro/96boards/e850-96/), [Linaro 문서](https://gitlab.com/Linaro/96boards/e850-96/doc), [dltool](https://gitlab.com/LinaroLtd/e850-96/tools/dltool) 확인: U-Boot Standard Boot/ESP/ldfw.bin 및 Linux rootfs 경로, USB storage 대안 및 복구 지원. 현재 U-Boot의 LDFW missing, ESP/EFI 자동 부팅 실패, USB host controller 미인식, 이전 Linux No-CQE primary GPT/sector read 성공 및 alternate GPT/FMP/SMU/장기 read panic 미해결 상태와 구분. 공식 문서의 erase/saveenv/flash/partition 작성 명령 실행 금지. USB gadget Fastboot와 USB host boot는 다름, mainline kernel과 vendor Pablo 지원도 구분.
- 계획 정정: 이전 STEP 5-9-10-11 full-ram-root 복사/전체 module initramfs 확대는 선택적 임시 개발 경로로 보류(사용자 실행 여부 미확인). 최종 우선 설계는 교수님 build-rootfs.sh/init/서비스를 기존 WSL 빌드 및 KVER에 맞춰 재사용하는 Debian rootfs + U-Boot 호환 부팅 구성. 현재 검증된 RAM recovery 이미지와 세션 보존; 호스트에서 rootfs 기존 산출물/스크립트/패키지/firmware/저장장치 경로를 검토한 뒤 별도 작업 디렉터리 생성 및 오프라인 검증. 파일 가용성과 자동 적재/실제 probe는 별개, 검증된 group만 초기화; 카메라 10개 신규 closure는 필요 시 실행 중 RAM 세션에서 검증 가능하며 각 모듈 시험마다 reboot 필요 없음. 지속 설치는 정확한 대상 파티션/복구 수단/담당자 승인/안전한 저장장치 접근 확인 이후, cold boot와 HDMI 실제 화면을 최종 검증. 현재 영구 설치/HDMI/센서 실제 동작 미완료. 보고서에는 설계 방향 정정 후보, 실측 성공 시 반영. 기존 FTDI/UART/partial/GPT backup/artifacts 보존, MMC 무단 적재/flash/write/erase/format/saveenv/GPT repair/DIP 변경/재부팅 금지.

### STEP 5-9-10-11: Debian 12 ARM64 rootfs 호스트 빌드 착수 및 재현 자료 정리 (2026-12-04 KST)

- 사용자 실제 첨부 WSL 화면: debootstrap의 Retrieving/Validating libv4l/libwrap/libxtables/libxxhash/libzstd/login/logsave/lsb-base/mawk/media-types/mount/nano/ncurses 등 출력. 캡처 범위 오류 없음. **HOST ROOTFS BUILD IN PROGRESS**, 이미지 생성/완료 marker/패키지·reference hash는 미제공. 기존 보드의 상태 변경 또는 Debian boot 성공을 의미하지 않음.
- 실행 제공 스크립트 원본 tools/debian-rootfs/e850-build-debian-rootfs.sh (6406 B, SHA256 4c1c6b06e3f386b90f16a75f7c8c9cd7594a8aa71c0d26043599d27b0817b8f1, Git blob 74b95617df4eceddb74e304bd9cad0d7a7780240) 커밋 b58c57ec77db3d17d5a2a40999d8a8e58340de6a; 로컬 bash -n PASS 및 원본 blob 일치 확인. 교수님 build-rootfs.sh를 그대로 실행하지 않고 package 구성/도구/service 참고, 기존 학생 144개 모듈 원본 staging 복사/depmod, alias autoload blacklist, UDC configured gate ACM getty, debug UART getty mask, SSH/HDMI/Wi-Fi 자동 실행 보류, LK reboot/flash 제외, 3 GiB raw ext4 host file 생성/읽기 전용 e2fsck 및 SHA256 검사 예정. Docker privileged는 debootstrap 용도, 보드 접근 명령 없음; 장치 접근 자체를 물리적으로 격리하는 보안 경계는 아님. rootfs build pass와 storage installation/boot pass를 별개로 관리.
- 재현 문서 docs/SYSTEM_REPRODUCTION_KO.md 커밋 a3f4f009da0cdd374de4d2719c39ee05be6f4777: 시스템 구조, pinned vendor source/툴체인, 이전 config/DT/ISP/HDMI patch 및 staging 경로, 정확한 RAM recovery 산출물/CRC, 현재 스크립트 설계 근거와 reference 도구별 역할, fork 없이 교수님 원본 checkout 및 hash 검증 절차, 잔여 재현 자료/설치 gate 정리. README 현재 상태 갱신 커밋 72b985348048342bdaa641946f3dfe36a683ebaa. 사용자 WSL의 정확한 reference commit/hash는 build output 수집 후 확정, 교수님 원본 main 조회 e514a95b4df96ef0d8406793fbfa10442339886a를 실제 WSL commit으로 간주하지 않음. 전체 최종 .config/patch/diff/새 파일/실제 init/plan/build manifest/firmware provenance 및 독립 신규 환경 검증은 미완료. 권리 및 민감정보 확인 후 보존하고 개인 fork에 의존하지 않는 경로 마련; 허가되지 않은 참고 소스/firmware/강의자료/디스크 전체 이미지 복제 금지.
- 사용자 제약: 2026-12-07 월요일까지 물리 POWER 조작 불가, 원격 PC 접속으로 작업. PC sleep/hibernate 방지 및 원격 접속 확인, 안전한 전원/냉각 조건 하에서만 보드 유지, 기존 FTDI/UART/COM12 연결 보존. 그 전 host-only 및 read-only 조사 우선; 위험한 module probe, MMC 적재/보드 재부팅/전원 변경/flash/write/erase/format/saveenv/GPT repair/DIP 변경 금지. 보드 panic 시 물리 복구 보장 못 함. 기존 partial/GPT backup 보존.
- 다음: 현재 실행 중인 WSL build를 재실행하지 말고 최종 ROOTFS_READY 또는 오류 로그 확인. build.log, packages.txt, kernel.release, reference-commit.txt, reference-tools.sha256, module-names.txt, deps-*.txt, SHA256SUMS 및 BUILD_SCOPE.txt 보존. rootfs 생성 성공 확인 후 호스트의 실제 소스/config/patch/initramfs 재현 자료 수집 및 U-Boot 호환 switch_root/boot layout 오프라인 설계 진행. 영구 설치는 eMMC/복구 및 승인 조건 충족 후 물리 접근 가능 때 진행. 보고서 현재 수정 보류.

### STEP 5-9-10-12: Debian 12 ARM64 rootfs 호스트 구축 성공 (2026-12-05 KST, 사용자 제출일)

- 사용자 실제 WSL 완료 화면: Base system installed successfully; Python3.11, python3-numpy, openssh-server 등 configure, serial-getty@ttyGS0.service enable 및 ttySAC0 getty mask, ssh disable 확인. e2fsck 1.46.5 Pass 1~5 정상 완료, rootfs: 15937/196608 files (0.1% non-contiguous), 218326/786432 blocks. rootfs.ext4 3.0G (표시 mtime Dec 4 09:25, 시간대 미확인), DEBIAN ARM64 ROOTFS BUILD: PASS (HOST IMAGE ONLY), rootfs.ext4: OK, ROOTFS_READY 및 WSL prompt 복귀. **HOST ROOTFS BUILD/FILESYSTEM/HASH CHECK PASS**. 스크립트의 144개 모듈/ARM64/필수 프로그램/카메라 및 DPU 의존성 선행 guard는 완료 marker와 기존 저장한 script에 근거. 실제 hash 문자열 및 출력 manifest 파일 내용은 미제공; 독립 재계산/보드 부팅 성공으로 확대하지 않음.
- 기존 rootfs 이미지 재빌드 불필요. 실제 성공 디렉터리의 SHA256SUMS, kernel.release, reference-commit.txt, reference-tools.sha256, module-names.txt, deps-*.txt, packages.txt, BUILD_SCOPE.txt, build.log를 호스트에서 수집/검토, 이후 kernel config/patch/DT/초기 init/loader/plan 등 재현 자료 보존 및 U-Boot 호환 boot/switch_root 설계. 현재 보드에는 Debian 미설치; HDMI/Wi-Fi/SSH 활성화 및 자동 부팅 미검증. 실제 install/flash는 저장장치/복구/권한 조건 충족 및 물리 접근 가능 후 수행. 2026-12-07까지 물리 전원 조작 불가, host-only 작업 우선, 현재 RAM 세션/FTDI/COM12 및 기존 backup 보존, 위험 probe/MMC 적재/eMMC 쓰기/flash/erase/format/saveenv/GPT repair/DIP 변경/재부팅 금지. 이번 결과는 보고서의 rootfs 구성 및 무결성 검증에 반영할 실측 후보; 보고서 파일 수정은 아직 하지 않음.

### STEP 5-9-10-13: Debian rootfs 산출물/실제 reference commit 확인 및 저장장치 boot 통합 준비 (2026-12-05 KST)

- 사용자 WSL OUT=linux510-out-base/debian12-rootfs-lh5OH0. ls -lh 결과 rootfs.ext4 3.0G, 디렉터리 total 802M(논리 크기와 디스크 할당량 차이, sparse 특성에 부합), build.log 43K, deps-dpu 17K, deps-fimc-is 4.0K, deps-is-cis-ov5647 4.2K, module-names 1.9K, packages 5.0K, kernel.release 29 B, reference-commit.txt 41 B, reference-tools.sha256 805 B, SHA256SUMS 78 B, BUILD_SCOPE.txt 105 B. 목록 존재 확인이며 개별 manifest 전문 분석은 후속.
- 실제 kernel.release=5.10.157-g3b6b9ca51034-dirty, reference-commit=ff875bb8fa31bfece6f6b1e937374761fea31170 (실제 사용 버전, 현재 upstream main과 구분), rootfs SHA256SUMS=90f459bfecec5552be4ac87d973b3cb684daa8ac97d60763eb078f893af6c768. 이전 스크립트 최종 hash check PASS와 연결하되 이번 단계에서 rootfs 전체 재해시하지 않았음. BUILD_SCOPE.txt: rootfs image only; NOT installed; HDMI/Wi-Fi disabled; local ACM root autologin; Wi-Fi firmware pending. **STEP 5-9-10-13 host manifest 목록/식별값 확인 PASS**. Debian 보드 미설치, 영구 부팅 및 주변장치 미검증 유지.
- 다음 STEP 5-9-10-14: 보드 전원 조작 없이 실제 기존 archive의 /init, stage1-load, stage1-usb 및 base/usb/vbus/mmc plan, bootargs/DT, kernel config/source HEAD/module provenance, Debian package/depends/manifest와 ext4 구조를 한 번에 수집. 새 tools/debian-rootfs/e850-collect-boot-inputs.py (SHA256 6e8f142e44bf74d1feeb81e15a26a00b8a885991308772ba182311f7f18df517, commit 9c4ffe411b0d2a0dbeba4e1ab554d44647fe2446; assistant 환경 py_compile/모의 newc 및 144 module fixture PASS, Git blob 일치, 실제 WSL 실행 미수행). 성공 OUT를 명시 입력, 원본 3 GiB rootfs 재빌드/재해시 없음, 기존 작은 recovery artifacts는 hash guard, 실제 newc archive에서 지정 파일 추출, 모듈 staging hashes 및 read-only debugfs/dumpe2fs 조회. git diff/선별 untracked source/기존 patch는 local-source에 별도 보존, review ZIP에는 포함하지 않음. review ZIP의 config/경로 정보도 사용자 검토 후 첨부. Windows Public에는 review ZIP만 고유 이름으로 복사. optional 도구 조회 실패 시 출력에 기록하고 PASS를 완전 검증으로 확대하지 않음. 전체 독립 재현 및 실제 설치 미검증.
- 기존 /init은 BusyBox 진단용이며 USB helper가 interactive shell을 실행; 저장장치 root 선택, MMC 준비, mount 및 switch_root, USB host를 기다리지 않는 독립 부팅, systemd 인계는 실제 소스 검토 후 별도 설계. 2026-12-07까지 물리 접근 불가, host-only 작업/기존 recovery 보존, 위험 probe/MMC 적재/eMMC 쓰기/flash/erase/format/saveenv/GPT repair/DIP 변경/재부팅 금지. 전체 eMMC backup/panic/설치 승인 미해결. 보고서 변경 없음.

### STEP 5-9-10-14: 영구 부팅 설계 입력 및 재현 자료 호스트 수집 성공 (2026-12-05 KST)

- 사용자 실제 WSL python3 /mnt/c/Users/Public/e850-collect-boot-inputs.py "$OUT" 실행, OUTPUT=linux510-out-base/boot-integration-inputs-jrq56oss, Existing boot artifact fingerprints: PASS, REVIEW_ZIP_WINDOWS=C:\Users\Public\e850-boot-review-jrq56oss.zip, REVIEW_ZIP=boot-integration-inputs-jrq56oss/e850-boot-review-jrq56oss.zip, LOCAL_SOURCE_ONLY=boot-integration-inputs-jrq56oss/local-source, BOOT INPUT COLLECTION: PASS (HOST ONLY). **STEP 5-9-10-14 수집 스크립트 실행 PASS**. 기존 recovery 3개 artifact fingerprint guard 통과 및 수집/ZIP 생성/Windows 복사는 실제 완료 marker에 근거. 기존 3 GiB rootfs 재빌드/재해시 및 보드 접근 없음.
- ZIP 파일 전문, 개별 optional debugfs/fdtget/dumpe2fs 출력, archive/boot-root 비교 및 local-source 누락 여부는 아직 제출되지 않아 분석 미수행. 소스 및 patch 로컬 보존은 스크립트 성공과 출력 경로 근거이며 독립적인 재현 검증을 뜻하지 않음. 기존 rootfs/부팅 산출물/partial/GPT backup 보존.
- 다음: 사용자가 Windows Public의 e850-boot-review-jrq56oss.zip 내용 확인 후 첨부. local-source 디렉터리 및 전체 vendor source/3 GiB rootfs 업로드 불필요. 실제 /init, loader, USB helper, MMC plan, DT bootargs, rootfs/모듈 manifest 및 kernel config 확인 후 독립적인 storage-root initramfs와 switch_root/ACM getty 인계 설계. U-Boot 저장장치 boot 경로 및 설치 대상/복구/승인 별도. 2026-12-07까지 물리 접근 불가, host-only 우선, 위험 probe/MMC 적재/eMMC 쓰기/flash/erase/format/saveenv/GPT repair/DIP 변경/재부팅 금지. 영구 설치 및 HDMI/OV5647 미검증. 보고서 수정 보류.

### STEP 5-9-10-15: 실제 Boot Review ZIP 분석 및 storage-root 후보 코드 작성 (2026-12-05 KST)

- 사용자 첨부 e850-boot-review-jrq56oss.zip 직접 분석: 122488 B, 37개 파일, SHA256 c29f44b4ac8f4afa84259084b67c430c99fb628e9699d8fa7bf1e69f82408608, ZIP CRC 검사 PASS. SUMMARY의 기존 3개 복구 artifact hash/7개 archive-boot-root MATCH/144개 staging 기록 확인, config SHA256 bdd6b8b5ce10afe37568578bfb167f5ae2443563bbf9741dfec5ff09a6036920, kernel source HEAD 3b6b9ca5103485746684be1921bc01c0c04c8420. ext4 clean 3GiB, block 4096/786432, UUID c2461719-55af-4cdc-b9ce-cd26dabad35d, LABEL=rootfs, fstab LABEL=rootfs / ext4 defaults,noatime 0 1, /sbin/init -> /lib/systemd/systemd 0755. Debian 183개 package, systemd/udev 252.39-1~deb12u2. 실제 원본 init/loader/USB 및 plan 4개를 Git blob 7/7 일치 검증하여 initramfs/recovery-stage1에 보존(커밋 d80d550b7792dbabc017a168e5c06f48dcf0616c). 사용자 vendor diff는 local-source에 유지, ZIP 원본/전체 vendor 소스/이미지 미업로드.
- 실제 kernel config와 systemd v252 README 비교: FHANDLE=n(명시 요구), FW_LOADER_USER_HELPER=y(권고와 불일치), USER_NS/AUTOFS_FS/TMPFS_XATTR/TMPFS_POSIX_ACL/CGROUP_PIDS=n 확인. 실제 boot failure가 입증된 것은 아니며 전체 ABI 재정합화가 필요한 변경은 별도 검토. BusyBox applet 목록 switch_root 지원/blkid 부재 확인.
- 신규 tools/debian-rootfs/e850-prepare-storage-boot.py (14856 B, SHA256 7876906b91f0e911b54ffbac73c58f96f010547041259f9cba3b3e47cb778d3a, Git blob e732dbf8c1f4fbeab95548e00648e3954b0ed9be, commit 3fa700773372aebd14b9ae39d9789db7fed12f2a) 작성. 원본 hash guard/newc 42개 module 및 기존 plan 보존, init storage branch와 USB setup-only 추가, explicit mode/partition/size/UUID guard, ro,noload verify 및 별도 boot switch_root 후보 구현. 기본 후보 DTB e850.storage=off/MMC 미적재/설치 partition 미지정. assistant Python compile/실제 ZIP 스크립트 및 plan 기반 synthetic archive/unchanged member/cpio listing/host BusyBox syntax 및 UUID fixture PASS, GitHub source blob 일치. 실제 WSL build/ARM64 applet 및 DTB 검사/장치 실행 미수행. 자세한 설계 docs/STORAGE_BOOT_DESIGN_KO.md. **ZIP 검토 및 후보 코드 정적 검증 PASS / 실제 storage boot NOT TESTED**.
- 다음 STEP 5-9-10-16: WSL에서 기존 OUT를 인자로 신규 builder 한 번 실행, 원본 hash 및 실제 archive 파싱/QEMU ARM64 BusyBox syntax/od fixture/fdtput copy/No-CQE/RAM buffer guard/CRC/SHA 결과 확보. 후보 artifact만 별도 생성; 실제 보드 전송/재부팅 금지. 시스템 설정 gap 및 설치 target/복구/승인/독립 boot path 별도 검토. 월요일 12월7일 전 물리 접근 불가, 기존 FTDI/COM12/RAM session/backup/rootfs 보존. 이전 panic 원인, alternate GPT, 영구 부팅 및 Camera/HDMI 미해결. 보고서 수정 보류.

### STEP 5-9-10-16: 저장장치 부팅 후보 실제 WSL 생성 성공 (2026-12-05 KST)

- 사용자 실제 WSL 결과 CANDIDATE_DIR=storage-boot-candidate-9gbtsu5f, ARM64 BusyBox syntax and superblock fixture PASS, initramfs-storage-candidate.cpio.gz 2336122 B (0x23a57a), CRC32 eae965a1, SHA256 45ea594fce8cfb87618c51af0fd1c1e8b49f480eabc38583b81eb0da1dcd0e4e; boot-storage-disabled.dtb 161412 B (0x27684), CRC32 8c6182ea, SHA256 1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16. STORAGE_BOOT_CANDIDATE_READY 및 PASS (HOST ONLY; STORAGE DISABLED; NOT BOOT TESTED). **STEP 5-9-10-16 호스트 후보 생성/ARM64 fixture/크기/hash guard PASS**. 기존 0x300000/0x40000 RAM buffer 이내. 실제 보드 전송/부팅/MMC 접근/switch_root 미수행.
- 실제 SYSTEMD CONFIG REVIEW에서 FHANDLE=n, FW_LOADER_USER_HELPER=y, USER_NS/AUTOFS_FS/TMPFS_XATTR/TMPFS_POSIX_ACL/CGROUP_PIDS=n 재확인. 첨부 final.config 및 systemd v252 공식 README(https://github.com/systemd/systemd/blob/v252/README) 재대조: FHANDLE은 libudev/mount handling 명시 요구, 단순 권장 항목 아님. 실제 systemd boot 실패를 관측한 것은 아니다. FW_LOADER_USER_HELPER=n 권고와 현재 설정 차이, 기타 기능별/권장 설정은 유지하여 하드웨어/firmware 경로 동시 변경을 피한다. 기존 config/exportfs 등 검토 후 FHANDLE=y 및 식별용 LOCALVERSION=-debian만 반영하는 별도 후보를 선택. 원본 recovery 및 Debian rootfs 유지, 기존 .ko와 신규 kernel을 혼용하지 않는다.
- 다음 STEP 5-9-10-17: tools/debian-rootfs/e850-build-systemd-kernel.sh 신규(5064 B, SHA256 5a1677f65814da759895edcb28f471a01596f96bcbb118191cf05da5918a8b31, Git blob cc974dff4f79879f785d19bc1973ea11347ee6fe, commit 1ed43b1840ca971f58f8759ac607f78e2edc3fc2). bash -n PASS 및 로컬/저장소 blob 일치; 실제 WSL 빌드는 미수행. 기존 vendor HEAD/source diff snapshot/config hash guard, 16 GiB free-space gate, 별도 O=systemd-kernel-XXXXXX, 기존 Clang14/ARM64/TARGET_SOC/KCFLAGS 사용, olddefconfig 후 지정 외 설정 변화 시 중단, Image/modules 및 기존 외부 e850-vbus/e850-cpuhp 재빌드, 144개 module staging/depmod/vermagic/static deps/hash 확인. 기본 -j2는 이전 검증 설정을 따른 선택, 소스 재다운로드/전체 Debian debootstrap 재수행 없음. 이후 성공 새 kernel과 module ABI에 맞춰 기존 Debian ext4 사본 및 storage initramfs/plan 경로를 재정합화할 예정. 현재 후보는 기존 kernel 기준이며 새 kernel과 혼용 금지.
- 영구 boot path 검토: 기존 U-Boot .config CMD_EXT4/CMD_FS_GENERIC/MMC/BOOTI 지원 기록(STEP 5-5)과 GPT inventory(p24 userdata 8957968~122142639, 56592336 KiB) 활용. 기존 GPT 전체 재작성 대신 승인된 기존 ext4 partition에 /boot kernel/DTB/initramfs와 rootfs를 함께 두고 U-Boot ext4load + booti 수동 검증 후 자동 bootcmd를 구성하는 후보. p24는 용량상 후보일 뿐 설치 승인/원본 data 폐기 허용 및 실제 ext4load/readback/쓰기 안정성 확인 전 대상 확정 금지. ESP/LDFW 누락, U-Boot env bad CRC 및 eMMC HW partition2 환경 저장(boot1) 안전성은 별도. 공식 E850-96 문서(https://docs.u-boot.org/en/latest/board/samsung/e850-96.html)의 ESP/LDFW 및 USB host 전환은 참고; GPT erase/USB host 변경/flash/saveenv 금지. 기존 USB gadget/SD 미검증 대안 유지. 2026-12-07까지 host-only 작업, 현재 board/FTDI/COM12/backup 보존. 보고서 후보 실측 host artifact 생성 기록, 아직 수정하지 않음.

### STEP 5-9-10-17: Debian systemd 호환 Kernel 및 matching modules 호스트 빌드 성공 (2026-12-05 KST)

- 사용자 첨부 실제 WSL 화면: Image/modules 빌드 종료 후 New kernel release: 5.10.157-debian-g3b6b9ca51034-dirty, 외부 e850-vbus/e850-cpuhp 각각 CC/LTO/MODPOST/LD 성공, 기존 linux510-out-base/.config: OK, SYSTEMD KERNEL BUILD: PASS (HOST ONLY; MODULES STAGED; NOT BOOT TESTED), SYSTEMD_KERNEL_READY 및 prompt 복귀. **STEP 5-9-10-17 HOST BUILD PASS**. FHANDLE=y/LOCALVERSION/config delta, 144개 staging/vermagic/depmod/dependency guard 통과는 기존 스크립트 최종 marker 근거; 개별 manifest/hash 전문은 아직 미제공. 실제 kernel/systemd/driver boot 미시험.
- 다음 STEP 5-9-10-18: 신규 성공 디렉터리의 kernel.release/config.diff/SHA256SUMS 및 module staging manifest 확인, 기존 Debian rootfs 사본 및 storage initramfs의 모듈을 새 release와 정합화하는 호스트 통합 작업. 기존 3 GiB Debian 패키지 재설치 불필요, 기존 recovery 및 storage-disabled 후보 보존, old/new module 혼용 금지. 12월7일까지 물리 접근 불가, board/FTDI/COM12 유지, 재부팅/MMC probe/eMMC write/flash/saveenv/GPT repair 금지. 실제 설치 대상/복구/승인/LDFW/자동 부팅 미해결. 보고서 반영 후보, 아직 수정하지 않음.

### STEP 5-9-10-18: Debian 호환 Kernel manifest 확인 및 통합 이미지 준비 (2026-12-05 KST)

- 사용자 실제 WSL NEW=linux510-out-base/systemd-kernel-RgINyh, kernel.release=5.10.157-debian-g3b6b9ca51034-dirty, config.diff의 FHANDLE n -> y / LOCALVERSION "" -> "-debian" 두 항목 확인. SHA256SUMS 실측: .config 1e18aeb00fb1c34aee2780a833c4e2ac3a37381b695d49b72e593125896e3a59, arch/arm64/boot/Image 6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc, Module.symvers cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6, modules.order 8eec9c696ecc384f4ca9e4347af4dd3ef439b055c57a7c2cc4656fe081e52098. Image ls -lh 45M (rounded, exact bytes pending), module-files.sha256 144 lines, WSL df -h /dev/sdd 1007G total/21G used/935G avail/3%. **STEP 5-9-10-18 manifest 식별값/config diff 확인 PASS**. 이번 사용자 출력은 저장된 해시 목록이며 실제 파일 재계산은 통합 시 검증. Windows 물리 디스크 실제 여유 공간은 별도이며 df 표시만으로 보장하지 않음.
- 다음 STEP 5-9-10-19: tools/debian-rootfs/e850-integrate-debian-boot.py (13614 B, SHA256 1da977cde277bdfffe3d1b9023603678168337d5b46f3dd2a4bb0f8b2408aff0, Git blob 7a0e4c3cce8e3938c565322bc0ce967dc803185f, commit 8886d883a1c3f396f34df28d8d1b0d5b30756efd). 원본 rootfs/new kernel/144 module manifest/기존 storage candidate 및 이전 parser script hash 확인. 이전 e850-prepare-storage-boot.py와 동일 디렉터리 필요. 기존 42개 early subset의 새 .ko 선택, 서명 모듈 원본 유지/unsigned debug-strip 사본의 modinfo 비교, depmod, 기존 plan 직접 의존 순서/새 경로 검증, 실제 ARM64 BusyBox syntax/크기 guard, UUID guard 변경, 기존 DTB storage off 유지. 별도 debian-integrated-XXXXXX의 regular file rootfs-integrated.ext4만 sparse 복사 및 tune2fs UUID 변경, ext4 feature 변화 시 중단, private mount namespace에서 loop backing file 확인 후 copy 내 기존 release 교체/144개 해시 검사 및 /boot/Image, /boot/e850-storage-disabled.dtb, /boot/initramfs-e850-storage.cpio.gz 설치, fstab UUID 정합화, unmount/e2fsck/hash 및 원본 rootfs 보존 확인. 새 UUID는 host clone 식별용. 기존 원본 이미지/커널/복구 이미지 변경 없음. 기존 Ubuntu/WSL의 loop/unshare/tune2fs 지원은 실제 사용자 환경에서 확인 필요. Python compile/bash -n 및 실제 ZIP의 script/plan 기반 synthetic archive fixture PASS(모듈 metadata 및 tool 동작 mock, x86 host BusyBox syntax 사용); 실제 WSL integration/ARM64/module loading/mount/boot 미시험. GitHub blob과 제공 script 일치.
- 설치 대상/승인/복구 및 U-Boot ext4load/자동 bootcmd/LDFW/환경 저장 검증은 별도. 후보 DTB의 storage off 유지; 실제 eMMC access/flash/write/saveenv/재부팅 금지. 2026-12-07까지 물리 접근 불가, host-only 작업, 기존 FTDI/COM12/backup 보존. HDMI/Wi-Fi 서비스 disabled 유지, 실제 systemd 및 Camera/HDMI 기능 미검증. 보고서 현재 수정 보류.

### STEP 5-9-10-19: 신규 Kernel 및 Debian 통합 설치 후보 이미지 생성 성공 (2026-12-05 KST)

- 사용자 실제 WSL 통합 완료 화면: debian-integrated-fzq_8b47, Image-copy module and boot file verification: PASS, 최종 e2fsck Pass 1~5/15940 files/230903 blocks, ROOTFS_UUID=91c58707-3ba3-4eff-9441-f4288b5426e1, DEBIAN BOOT INTEGRATION: PASS (HOST ONLY; NOT INSTALLED OR BOOT TESTED), prompt 복귀. Image 46926148 B SHA256 6462c0cae3787959b54469205874f2b2dd2b0470504b3dc9b96a9d0e297e58fc, DTB 161412 B SHA256 1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16, initramfs 2336451 B SHA256 7671d90d4d2526be2cd0f1550ee349c39c9b43aa0977b9523227ff54df38fd5d, rootfs-integrated.ext4 3221225472 B SHA256 2825d9e4000e58d59e9a24736e2284587b90261aabf752ade20f19f84c4d53fb. **STEP 5-9-10-19 HOST INTEGRATION PASS**. 원본 이미지 및 신규 144개 full modules/42개 early module subset 정합성 등 선행 검사는 통합 스크립트 최종 marker에 근거. 실제 board 부팅 미검증.
- 다음 STEP 5-9-10-20: 통합 이미지 ext4 features 및 호스트 fastboot/sparse 도구 확인, [설치 및 Cold Boot 검증 계획](INSTALLATION_GATE_KO.md) 참조. p24 userdata 기존 데이터 삭제/설치 허용 및 복구 가능성 미확인, 기존 backup 중단. 설치 대상 확정 전 flash/쓰기 금지. 기존 3 GiB 통합 이미지 재빌드 불필요. U-Boot fastboot 설치 방식은 별도 검토, 기존 stage 성공이 flash 성공을 보장하지 않음. U-Boot ext4load/booti 수동 확인 → verify(ro,noload) → Debian systemd handover → 자동 bootcmd/Cold Boot 순서. LDFW/환경 저장/alternate GPT 및 eMMC 안정성 미해결. 12월7일까지 물리 접근 불가이므로 host-only, 기존 보드 상태/연결/복구 산출물 보존. HDMI/Wi-Fi/SSH 및 camera 미검증/자동 실행 보류. 보고서 host integration 결과 반영 후보, 아직 미수정.

### STEP 5-9-10-20: 통합 이미지 ext4 특성 및 호스트 Fastboot 확인, userdata 설치 후보 선택 (2026-12-05 KST)

- 사용자 실제 WSL 출력: Filesystem features: has_journal ext_attr resize_inode dir_index filetype extent 64bit flex_bg sparse_super large_file huge_file dir_nlink extra_isize metadata_csum. command -v img2simg simg2img 출력 없음(현재 PATH에서 미발견), fastboot version 34.0.4-debian, installed as /usr/lib/android-sdk/platform-tools/fastboot. **STEP 5-9-10-20 호스트 조회 완료**. Sparse 변환 도구 확보/변환 및 실제 U-Boot filesystem read/flash 미검증.
- 사용자 userdata 덮어쓰기 허용 여부 질문에 "어 상관없어" 응답. 기존 Android userdata 손실을 허용하는 사용자 의사 확인으로 기록, p24를 1차 설치 대상으로 선택. 다른 partition/GPT/bootloader/boot0은 보존 목표. 교수님 별도 서면 승인이나 p24의 복구 가능한 전체 백업을 확보했다는 증거는 없음. 기존 전체 backup panic/partial 보존 및 alternate GPT/FMP/SMU/eMMC 안정성 문제 미해결. 기존 p24 LBA 8957968~122142639, 56592336 KiB, 실제 설치 전 target/partition mapping 확인. 3 GiB 이미지 설치는 기존 Android userdata 복원이나 나머지 공간 secure erase/확장을 뜻하지 않는다.
- upstream v2026.01 [include/ext4fs.h](https://github.com/u-boot/u-boot/blob/v2026.01/include/ext4fs.h) 실제 소스 검토: 64bit/extent/flex_bg 읽기 지원, metadata_csum 등 RO 호환 기능은 파일 읽기와 전체 checksum 검증/쓰기 지원을 구분. 현재 ext4 feature 제거/재포맷 불필요 후보, 실제 학생 수정 U-Boot에서 ext4load 검증 필요. [drivers/fastboot/fb_mmc.c](https://github.com/u-boot/u-boot/blob/v2026.01/drivers/fastboot/fb_mmc.c) sparse image 분기/write_sparse_image 및 reserve 확인, [lib/image-sparse.c](https://github.com/u-boot/u-boot/blob/v2026.01/lib/image-sparse.c) DONT_CARE skip 의미 확인. [공식 Fastboot 문서](https://docs.u-boot.org/en/v2026.01/android/fastboot.html) -l/-s download buffer 및 GPT name mapping 참고. upstream 지원이 현재 수정 U-Boot/실제 전송과 flash 성공을 보장하지 않음. 호스트 sparse 파일 특성과 Android Sparse Image 구별.
- 다음 STEP 5-9-10-21: Ubuntu 24.04 [android-sdk-libsparse-utils](https://packages.ubuntu.com/noble/amd64/android-sdk-libsparse-utils/filelist) 설치. 신규 [e850-prepare-flash-image.sh](../tools/debian-rootfs/e850-prepare-flash-image.sh) 3581 B, SHA256 0a605dbbde95ba51bc93082f7531bf5dea282d518fed46cf3d149f48701920cb, Git blob c03384f20b8b04ce924ef2c1551fd993a700b943, commit fb91c93181c350ca159a90e46cc1f324c506fa6c. bash -n/Python compile/RAW+FILL 및 DONT_CARE rejection synthetic fixture PASS, 저장소 blob 일치. 실제 WSL img2simg/simg2img 수행 미검증. 일반 img2simg 모드(호스트 hole skip -s 미사용), header/4096 B block/full logical coverage 확인 및 DONT_CARE chunk 거부, simg2img roundtrip SHA256 기존 raw hash 비교, 성공 시 임시 복원 파일만 삭제. 새 flash-prep-XXXXXX에 sparse image/manifest/host tool 버전/가능한 local U-Boot config excerpt 생성. 현재 raw rootfs 및 recovery 재빌드/변경 없음. 출력 실패 시 원인 확인, target flash 하지 않음. 원본 sparse의 full coverage는 향후 fastboot 분할 chunk의 skip 동작 및 실제 target readback 검증을 대체하지 않는다.
- 2026-12-07 물리 접근 가능 전까지 host-only, 기존 FTDI/COM12/전원/backup 유지 조건. 향후 실제 U-Boot에서 partition mapping/flash backend/안전한 download buffer와 getvar max-download-size/분할 write/복구 가능성 확인 후 userdata에만 설치 계획. 실제 flash, GPT repair, erase, boot0/boot1 write, saveenv, 재부팅은 아직 수행하지 않음. 현재 DTB storage=off, HDMI/Wi-Fi/SSH 자동 실행 보류, 실제 Debian 및 sensor boot 미검증. 보고서 유지.

**설치 권한 재확인 메모 (STEP 5-9-10-20):** 이번 대화에서 사용자가 직접 확인한 것은 userdata(p24)가 설치 위치인지에 관한 질문이다. 기존 기록에 사용자 데이터 삭제 동의가 기재되어 있으나 이번 메시지에서 해당 동의를 독립적으로 재확인하지는 않았다. 이를 새 플래싱 승인으로 간주하지 않고 실제 설치 전 데이터 처리 권한, 교수님 실습 제한 및 복구 조건을 확인한다. 현재 host sparse 준비만 진행하며 보드 변경 없음. 설치 조건 세부 문서는 INSTALLATION_GATE_KO.md 참조.

### STEP 5-9-10-21: 설치용 Android Sparse Image 생성 및 원본 복원 검증 성공 (2026-12-05 KST)

- 사용자 실제 WSL apt install android-sdk-libsparse-utils=1:34.0.4-1build3 성공. e850-prepare-flash-image.sh 출력 FLASH_PREP_DIR=flash-prep-gS79HJ, sparse v1.0/4096 B block/expanded 3221225472 B, RAW=141 FILL=160 DONT_CARE=0 CRC32=0, SPARSE LAYOUT PASS(full logical block coverage), roundtrip.ext4: OK, sparse bytes=1092444344, SHA256 b8eb781d161f5fd66f31b68d57395f2b697555d5bfcf12b26dbf147caec3f025, fastboot 34.0.4-debian, FLASH_PREP_READY 및 SPARSE IMAGE PREPARATION: PASS (HOST ONLY; NOT FLASHED). **STEP 5-9-10-21 HOST PASS**. CRC32=0은 CRC32 chunk 개수이며 checksum 불일치가 아님. Expanded raw checksum 일치는 roundtrip guard 근거. 실제 eMMC write/readback 미수행.
- 실제 로컬 U-Boot .config excerpt: ENV_SIZE=0x10000/OFFSET=0, ENV_IS_IN_MMC=y/ENV_MMC_DEVICE_INDEX=0/ENV_MMC_EMMC_HW_PARTITION=2, CMD_FASTBOOT/CMD_EXT4/FASTBOOT/FASTBOOT_FLASH_MMC/FS_EXT4=y, FASTBOOT_FLASH_MMC_DEV=0, BUF_ADDR=0x8a000000/BUF_SIZE=0x30000000(768 MiB). 파일 1092444344 B(약 1041.84 MiB)는 기본 buffer보다 크므로 단일 download 불가. 공식 https://docs.u-boot.org/en/v2026.01/android/fastboot.html 및 AOSP fastboot get_sparse_limit/resparse 코드 참고. 기존 실제 RAM download/CRC 검증 성공한 0x88000000/0x1400000(20 MiB) buffer 및 host -S 16M 제한을 분할 후보로 선택(아직 실행 금지, 실제 bdinfo/LMB/getvar/partition mapping/alias/MMC backend/flash behavior 검증 후 확정). 원본 full coverage sparse와 host resparse의 DONT_CARE skip 구분. 이전 help hash unknown, crc32 지원 확인을 활용. 실제 사용자 로컬 U-Boot 버전의 split flash/readback 및 sparse skip은 미검증. default buffer를 확대해 해결하지 않는다.
- 다음 STEP 5-9-10-22: [e850-prepare-readback.py](../tools/debian-rootfs/e850-prepare-readback.py) 신규 SHA256 a091c5251c6885c70fdda0bc26f22a3c5cd987a6114fd2921a866f6b1fb91b4d, commit 547bb3c1eb2ee0ca9590259e04716cf35b25b996, Git blob ace254725705b2aa3ec8fef4c9f009b6b48e5f43. Python 문법 검사/3-chunk CRC fixture/잘못된 SHA256 거부 PASS, 실제 사용자 WSL 실행 전. 기존 3 GiB ext4 한 번 읽어 전체 SHA256 및 16 MiB 192개 relative LBA/CRC32 기준과 /boot 3개 file CRC32 산출. sparse recorded manifest/size guard(이번 스크립트에서 sparse payload 재해시하지 않음). 새 readback-reference 디렉터리에 TSV/JSON/scope 저장, 기존 이미지/보드 미변경. 기준값은 향후 실제 U-Boot readback 자동화 및 ext4load 비교용; 실제 partition start/sector size 재검증 전 absolute LBA 명령 사용 금지. 이후 새 빌드 없이 12월7일 물리 접근 가능한 상태에서 U-Boot 안전 preflight, 승인된 p24 설치/검증, explicit storage verify/boot, 자동 부팅 순서. Android userdata 삭제 허용/실습 승인 및 복구 수단 미확정, 기존 backup panic/alternate GPT 유지, 현 단계 flash/reboot/MMC probe/saveenv 금지. HDMI/OV5647/systemd 실기기 미검증, 보고서 미수정.

### STEP 5-9-10-22: 설치 후 Readback CRC32 기준 생성 성공 (2026-12-05 KST)

- 사용자 실제 WSL python3 /mnt/c/Users/Public/e850-prepare-readback.py 출력: ROOTFS SHA256: PASS; readback chunks: 192. Image 46926148 B CRC32 fb52d892, e850-storage-disabled.dtb 161412 B CRC32 8c6182ea, initramfs-e850-storage.cpio.gz 2336451 B CRC32 bb264508. READBACK_REFERENCE_READY=linux510-out-base/flash-prep-gS79HJ/readback-reference-z_0ilo17, HOST ONLY; NOT FLASHED OR READ BACK, prompt 복귀. **STEP 5-9-10-22 HOST PASS**. 스크립트 guard에 근거하여 기존 raw rootfs SHA256 및 3개 /boot 파일 SHA256 확인, 16 MiB x 192개 CRC32 기준 TSV 및 boot-files.json 생성 성공. 개별 192개 CRC값 전문은 미제공이며 실제 eMMC readback은 미수행. sparse payload 자체는 이 단계에서 재해시하지 않고 기존 manifest/size 확인만 수행.
- 호스트 이미지 구축/통합/sparse 변환/검증 기준 준비 완료. 추가 반복 빌드/동일 검증 지시 없음. 현재 storage=off 및 HDMI/Wi-Fi/SSH disabled 상태 유지. 다음 STEP 5-9-10-23은 2026-12-07 이후 실제 물리 접근 가능 시 U-Boot 콘솔 안전 preflight: 설치 권한/기존 Android userdata 데이터 처리/복구 조건 확인, 실제 mmc0 user area 및 userdata GPT mapping/geometry 확인, bdinfo/LMB 및 기존 검증 RAM buffer 확인, fastboot 전송 제한/partition backend 확인. 과거 기본 GPT/읽기 성공과 alternate GPT/장시간 backup panic 미해결을 구별. p24는 우선 후보, 설치 승인과 복구 조건 확인 전 쓰기 금지. 이후에만 승인된 분할 설치, 실제 readback(192개 수동 입력 반복 대신 지원 명령 및 UART 제어 조건을 확인하여 자동화), ext4load boot file CRC, ro,noload verify, systemd boot, U-Boot 자동 부팅 및 cold boot 순으로 진행. 현재 실제 flash/설치/부팅 미수행. 기존 UART/FTDI/COM12와 원본/backup 보존, 물리 접근 불가 동안 재부팅/MMC probe/eMMC write/flash/erase/GPT repair/saveenv 금지. 독립 전원 부팅/HDMI/OV5647/DVS 및 repo-only 재현 미완료. 보고서 파일 수정하지 않음.

### STEP 5-9-10-23-1: 영구 설치 재개 전 RAM 세션 확인 (2026-12-07 KST)

- 사용자 실제 Windows PowerShell 출력: $p.IsOpen=True, COM12에서 cat /proc/mounts 정상 응답(rootfs rw, proc, sysfs, devtmpfs, configfs만 존재), cat /proc/partitions 정상 응답(ram0~ram15 각각 8192 blocks, mmcblk 장치 없음), / # prompt 복귀. 기존 RAM-only Linux 환경 유지 확인. **STEP 5-9-10-23-1 전원 재인가 전 RAM 세션/저장장치 마운트 상태 조회 PASS**. 현재 출력에서는 eMMC 마운트 또는 block device 노출이 관찰되지 않음. 모든 저수준 하드웨어 접근 부재까지 입증하지는 않음. 실제 전원 조작/U-Boot 진입은 아직 미수행.
- 다음 STEP 5-9-10-23-2: 보드 물리 접근 가능 조건에서 기존 Minicom 및 FTDI UART/USBIPD capture 유지, PowerShell $p.Close()로 COM12 handle 종료 후 기존 검증 방식으로 전원 OFF/ON 및 autoboot 중단. => prompt 확보 후 version, bdinfo, mmc dev, mmc info, mmc part, printenv bootcmd fastboot_partition_alias_userdata fastboot_raw_partition_userdata를 한 줄씩 조회. 현재 U-Boot와 설치 대상/실제 geometry/DRAM LMB/환경을 확인하며 쓰기는 수행하지 않음. 기존 RAM 세션 소실 예상, 호스트 통합 ext4/sparse/CRC reference/복구 이미지 및 partial/GPT backup 유지. 기존 p24 userdata 삭제 권한/교수님 실습 승인/복구 조건 및 실제 flash 분할 지원 확인 전 flash/erase/mmc write/saveenv/GPT repair/DIP 변경 금지. 보고서 유지.

### STEP 5-9-10-23-2: U-Boot 재진입 및 실제 설치 대상 확인 (2026-12-07 KST)

- 사용자 실제 Minicom => 출력: U-Boot 2026.01-dirty (Oct 15 2026 18:19:33 +0900), GCC 13.3.0/GNU ld 2.42, DRAM bank0 [0x80000000,0x100000000), bank1 [0x880000000,0x900000000), 4 GiB, relocaddr 0xfff06000/fdt_blob 0xfdeede10 및 LMB 7개 예약 범위 이전 기록과 동일. mmc dev: mmc0(part 0), mmc info: mmc@12100000, DP6DAB, 52MHz DDR52, 512 B read block, 8-bit DDR, MMC5.1, capacity 58.2 GiB, boot capacity 4 MiB, RPMB 16 MiB, boot area 0/1 not write protected. Linux 이전 HS400/CQE 및 panic과 다른 실행 환경; 이번 출력만으로 read/write 안정성 입증 아님. mmc part EFI/GPT 14개 이름 및 extent 이전 inventory 일치. userdata p24 start 0x0088b010=8957968, end 0x0747bfaf=122142639 inclusive, 113184672 sectors, 57950552064 B=0xd7e1f4000=53.970657 GiB; 3 GiB 이미지 수용 가능. bootcmd=bootflow scan -lb, fastboot_partition_alias_userdata 및 fastboot_raw_partition_userdata not defined. **STEP 5-9-10-23-2 U-Boot 재진입/DRAM 및 MMC user-area/primary GPT 대상 조회 PASS**. 실제 전원 OFF/ON 동작 자체는 직접 관측하지 않음. alternate GPT 이상 및 이전 backup panic 미해결. 실제 flash/boot/readback 미수행.
- 다음 STEP 5-9-10-23-3: v2026.01 공식 Fastboot 문서 https://docs.u-boot.org/en/v2026.01/android/fastboot.html 근거로 getvar 환경 override 여부를 printenv fastboot.max-download-size fastboot.partition-size:userdata fastboot.has-slot:userdata fastboot.is-userspace fastboot.version-bootloader로 추가 조회. 정의된 값이 있으면 중단 및 확인. 기존 검증 0x88000000~0x893fffff 20 MiB buffer는 최신 LMB와 비중첩. fastboot -l 0x88000000 -s 0x1400000 usb 0으로 USB gadget 초기화, Windows usbipd list에서 실제 새 Fastboot 장치만 필요시 bind/attach, 기존 FTDI 유지. WSL fastboot devices -l에서 단일 대상 확인 및 serial 지정, getvar version-bootloader/max-download-size/partition-size:userdata/has-slot:userdata/is-userspace 조회. 기대 0x01400000/0xd7e1f4000/no/no(표기 차이 허용, 지원 불가 시 결과 검토). 실제 설치 권한/데이터 삭제 허용/복구 수단 및 분할 전송 조건 확인 전 flash/erase/mmc write/saveenv/GPT repair 금지. 현재는 read-only protocol preflight, 기존 sparse 및 readback 기준 재생성 불필요. 보고서 유지.

### STEP 5-9-10-23-3: Fastboot 실제 조회 및 UART 경고 원인 분석 (2026-12-07 KST)

- 사용자 실제 Minicom printenv fastboot.max-download-size / fastboot.partition-size:userdata / fastboot.has-slot:userdata / fastboot.is-userspace / fastboot.version-bootloader 5개 not defined. fastboot -l 0x88000000 -s 0x1400000 usb 0 실행. Windows usbipd list BUSID 1-11 18d1:0002 USB download gadget Shared, 1-12 0403:6001 USB Serial Converter Attached. 후속 사용자 실제 WSL getvar 5개 성공(version-bootloader U-Boot 2026.01-dirty; max-download-size 0x01400000; partition-size:userdata 0x0000000d7e1f4000; has-slot:userdata no; is-userspace no), 각각 Finished. Total time 0.001/0.002/0.002/0.004/0.002s. 실제 attach 명령 출력은 미제공이나 getvar 성공으로 Fastboot 통신 확인. **STEP 5-9-10-23-3 Fastboot read-only preflight PASS**. 파티션 크기 57950552064 B 및 20 MiB buffer 실측 일치. Minicom DWC3 request was not queued to ep1in-bulk 5회, Bad device specification mmc userdata_a 2회, Couldn't find partition mmc userdata_a 1회. upstream v2026.01 drivers/fastboot/fb_getvar.c의 getvar_has_slot 직접 확인: 먼저 userdata_a 조회, 미발견 시 userdata 조회 성공하면 OKAY no 반환. 실제 응답과 일치, userdata 부재/flash 실패 증거 아님. upstream drivers/usb/gadget/f_fastboot.c fastboot_tx_write의 usb_ep_dequeue 이후 usb_ep_queue 확인; U-Boot 개발자 메일링 리스트 2026-05-31 https://lists.u-boot-project.org/pipermail/u-boot/2026-May/620482.html 동일 DWC3 메시지 및 stale dequeue 논의 확인. 학생 수정 소스의 동일 경로 및 장시간 전송은 미검증, 경고를 모든 경우 무해하다고 단정하지 않음. 이번 5개 getvar 성공 및 이전 RAM stage 성공 근거로 현재 재빌드/재부팅 불필요.
- 다음 STEP 5-9-10-24: 기존 flash-prep-gS79HJ/rootfs-integrated.simg SHA256SUMS 확인 및 승인된 userdata 데이터 폐기/실습 설치 권한/복구 경로 확인 후 실제 설치. 기존 sparse payload 1092444344 B는 20 MiB buffer에 단일 적재 불가, host Fastboot -S 16M 분할 후보 유지. 설치 전 Fastboot 세션/FTDI UART/전원/USB 연결 유지, 추가 getvar 반복 불필요. 기존 불완전 백업/alternate GPT 및 복구 제약 유효. 승인 및 안전 조건 충족 전 flash/erase/mmc write/saveenv 금지. 이후 flash 실제 OKAY 및 readback/boot 파일 검증 후 storage verify/boot. 현 시점 실제 flash/설치/boot 미수행. 보고서 유지.

### STEP 5-9-10-24-1: 설치 직전 sparse 이미지 최종 확인 (2026-12-07 KST)

- 사용자 실제 WSL cd ~/soc-project/linux510-out-base/flash-prep-gS79HJ && sha256sum -c SHA256SUMS 출력 rootfs-integrated.simg: OK. **STEP 5-9-10-24-1 설치 직전 sparse SHA256 검사 PASS**. 이전 생성 시 sparse SHA256 b8eb781d161f5fd66f31b68d57395f2b697555d5bfcf12b26dbf147caec3f025, 1092444344 B 기록 유지. 이번 출력은 로컬 manifest 기준 파일 일치 확인이며 실제 target write/readback 아님. 기존 Fastboot preflight PASS 및 20 MiB download buffer, userdata 53.97 GiB 확인 기록과 연결.
- 다음 STEP 5-9-10-24-2: 기존 Android userdata 삭제 허용/담당자 실습 설치 권한 및 실제 복구 수단 확인을 전제로, 기존 연결된 E850-96 하나만 식별하여 fastboot -s SERIAL -S 16M flash userdata rootfs-integrated.simg 실행 예정. 기존 20 MiB buffer에 맞춘 16 MiB 최대 sparse 분할은 호스트 Android fastboot의 -S/resparse 기능 사용. 전체 backup 실패로 기존 userdata 복원 보장 없음. 다른 파티션/GPT/bootloader/boot0/boot1/환경 저장은 변경하지 않는 계획. 실제 설치 성공 미확인, 중간 실패 시 자동 재시도/erase/format/reboot 금지 및 UART와 WSL 출력 보존. 완료 후 U-Boot prompt에서 readback CRC32와 ext4 boot files 검증 예정. 아직 사용자 데이터 삭제 승인과 복구 조건을 이번 메시지에서 직접 재확인하지 않았음. 보고서 유지.

### STEP 5-9-10-24-2: 첫 설치 시도 종료 지점 확인 필요 (2026-12-07 KST)

- 사용자 실제 WSL STEP 5-9-10-24-2 시도: Target device 00450ae50e9c23e0, Authorize userdata overwrite (INSTALL-USERDATA): INSTALL-USERDATA 입력 표시 이후 즉시 WSL prompt 복귀. Sending sparse/Writing/OKAY/FAILED/FLASH COMPLETE/LOG 출력 모두 미제공. **설치 완료 미확인(중단 지점 조사 중)**. 이전 스크립트는 set -e 및 read -r -p, 정확 문자열 비교 실패 시 메시지 없이 exit 1; 입력 처리 단계 종료 가능성이 있으나 실제 exit code/입력 문자열/mktemp 및 fastboot 실행 여부는 미확인. 사용자 입력은 userdata overwrite 의사 표시로 기록하되 복구 수단/실습 권한 확보 증거와는 구분. 다음: 동일 WSL에서 직전 exit status(가능한 경우), flash-userdata-*.log 존재/mtime/size/내용 및 fastboot process/장치 상태 조회, 동일 시점 UART 메시지 확인. 원인 확인 전 재시도/erase/format/reboot/saveenv 금지. 로그 없는 경우에도 실제 미기록 판정은 근거를 검토 후 결정. 기존 이미지/USB/FTDI/보드 연결 유지. 스크립트 개선 시 명시적 단계 출력/입력 실패 진단/로그 경로 사전 출력/종료 상태 기록. 보고서 유지.

### STEP 5-9-10-24-3: 첫 설치 시도의 호스트 중단 확인 및 직접 명령 전환 (2026-12-07 KST)

- 사용자 실제 직전 종료코드 1, 현재 flash-prep-gS79HJ에서 flash-userdata-*.log 없음, pgrep -a -x fastboot 출력 없음, fastboot devices -l에서 00450ae50e9c23e0 Android Fastboot usb:1-2 정상 확인, Minicom 신규 메시지 없다고 보고. 이전 스크립트의 read/문자열 비교 단계에서 종료되어 flash 호출 전 중단된 것으로 판단(정확한 입력 처리 원인 및 실제 매체 변경 없음의 독립 검증은 미확인). **STEP 5-9-10-24-2 호스트 중단 원인 범위 확인 PASS / 실제 flash 미수행 판단**. 사용자 INSTALL-USERDATA 입력 의사 확인 기록 유지, 실습 설치 권한/복구 조건 확보를 전제로 확인 prompt를 반복하지 않고 단일 serial 고정 명령으로 진행: cd ~/soc-project/linux510-out-base/flash-prep-gS79HJ, LOG=$(mktemp ...), 로그 경로 사전 출력, subshell set -o pipefail 및 fastboot -s 00450ae50e9c23e0 -S 16M flash userdata rootfs-integrated.simg 2>&1 | tee "$LOG", 종료 코드 출력. 기존 파일/20 MiB buffer/FTDI/USB 연결 유지. 다른 partition/GPT/bootloader 변경 금지. 실패 시 자동 재시도/erase/reboot/saveenv 금지. 실제 설치 완료 및 readback 미검증, 보고서 유지.

### STEP 5-9-10-24-4: 실제 Debian 통합 이미지 userdata Flash 성공 (2026-12-07 KST)

- 사용자 실제 WSL 직접 실행 fastboot -s 00450ae50e9c23e0 -S 16M flash userdata rootfs-integrated.simg (로그 tee) 출력: Sending sparse 'userdata' 1/66~66/66 각각 OKAY, Writing 'userdata' 66회 모두 OKAY, Finished. Total time: 139.129s, FLASH_EXIT=0. **EXP-093 STEP 5-9-10-24-3 실제 eMMC userdata(p24) Flash 프로토콜 PASS**. 첫 확인 입력 중단과 구별. 16MiB 분할 및 20MiB 실제 buffer 적용 성공, 대상 3GiB 통합 Debian image. 마지막 sparse 7380 KB 및 write 27.995s, 그 원인은 확정하지 않음. Warning: skip copying userdata image avb footer (userdata partition size: 57950552064, userdata image size: 140728893682136). AOSP fastboot copy_avb_footer 참고 소스 https://android.googlesource.com/platform/system/core/+/8a20643f7ffe9e175db11455accb8a0f49fbdb21/fastboot/fastboot.cpp 에서 footer 이동을 건너뛰는 경고 분기 확인. 표시된 image size는 실제 1092444344 B sparse/3221225472 B expanded와 불일치, 정확한 Debian fastboot 버전 내부 원인은 미확정. 해당 경고가 발생했으나 66/66 write acknowledgement와 exit0 확인. Android AVB footer relocation은 직접 U-Boot booti 방식의 raw Debian ext4 설치 요구 아님. 실제 매체 byte 일치, ext4/boot, 기타 파티션 무변경의 독립 검증, 전체 UART 로그 및 로그 경로/hash는 아직 미제공. 재플래싱 근거 없음.
- 다음 STEP 5-9-10-25: 현재 Flash 완료 후 Minicom 마지막 UART 메시지 보존, Ctrl+C로 Fastboot만 종료 및 => 확인, 전원/USB/FTDI 유지. Minicom Ctrl+A Q(quit without reset), 확인 후 WSL에서 e850-verify-installed-rootfs.py --at-uboot-prompt 사용. 신규 script commit 04a2a9509ecd6b3520af8d781fe4a53beca1a3b1, Git blob a1baf2924ffc56e865eb54110a6eea1341584da1, SHA256 d74590dfb1721256965e65655a66058225cac575380b1c8c42f0f2259234e0fa. Python compile, mock 192-chunk success/CRC mismatch stop/LMB overlap stop 및 PTY echo/prompt fixture PASS. 실제 FTDI/U-Boot serial automation 미시험. stdlib만 사용, fuser/FTDI VID/PID/독점 ttyUSB0 검사, version/LMB/MMC user area/block size/p24 extent guard, 16MiB read into 0x88000000/CRC compare 192회, /boot ext4ls 및 파일명 확인, uart.raw/readback.tsv 저장. 오류 시 중단, 새 write/flash/erase/boot/reboot/saveenv 금지. 실제 3GiB readback은 이전 전체 eMMC read 안정성 이슈와 별도이며 CRC 일치 범위만 입증. readback PASS 이후 /boot 파일 실제 ext4load/CRC 및 storage verify -> systemd 최초 boot -> persistent auto boot 순으로 진행. 보고서 아직 유지.

### STEP 5-9-10-25-1: Readback UART 접근권한 오류 (2026-12-07 KST)

- 사용자 실제 WSL python3 /mnt/c/Users/Public/e850-verify-installed-rootfs.py --at-uboot-prompt 출력 READBACK_LOG_DIR=flash-prep-gS79HJ/installed-readback-pglg6g9n, STOP: [Errno 13] Permission denied: '/dev/ttyUSB0', No automatic retry, reboot, or write. 기존 코드에서 reference 및 FTDI 확인과 출력 디렉터리 생성 후 os.open(PORT, O_RDWR|O_NOCTTY|O_NONBLOCK)에서 실패한 것으로 분석. UART command/mmc read/CRC 비교 시작 전 host 접근권한 오류. **STEP 5-9-10-25-1 UART OPEN FAIL / READBACK NOT RUN**. 설치 STEP 5-9-10-24 Flash PASS 유지; 재플래싱/재부팅 필요 없음. 실제 장치 owner/group 및 현재 사용자 group 미제공. 다음: Minicom 종료 상태 유지, ls -l /dev/ttyUSB0 및 sudo fuser -v /dev/ttyUSB0로 다른 프로세스 사용 여부 확인. 비점유 상태에서 기존 검증 script SHA256 d74590dfb1721256965e65655a66058225cac575380b1c8c42f0f2259234e0fa 확인 후 일회성 sudo env HOME="$HOME" python3 -I /mnt/c/Users/Public/e850-verify-installed-rootfs.py --at-uboot-prompt. 명시적 HOME은 Path.home()이 기존 사용자 빌드/CRC manifest를 참조하게 하기 위함. 전역 chmod 666/udev 변경/새 로그인/WSL 재시작/USB detach 불필요. root 소유로 생성되는 새 로그 디렉터리는 실제 경로 확인 후 필요한 경우 해당 디렉터리만 사용자에게 소유권 환원. 스크립트 보드 검증은 아직 미수행, 기존 U-Boot prompt/FTDI/전원 유지 및 오류 시 중단. 보고서 유지.

### STEP 5-9-10-25-2: 전체 설치 영역 CRC32 Readback 성공 및 ext4 파티션 표기 정정 (2026-12-07 KST)

- 사용자 실제 WSL sudo env HOME="$HOME" python3 -I ... --at-uboot-prompt 출력 READBACK_LOG_DIR=flash-prep-gS79HJ/installed-readback-6c0mx6gr; U-Boot/RAM/MMC0/userdata guards PASS; READBACK 1/192~192/192 PASS; ROOTFS READBACK CRC32: 192/192 PASS (3 GiB). **STEP 5-9-10-25-2 전체 설치 영역 16 MiB × 192 CRC32 READBACK PASS**. 사용자 제공 최종 marker 및 progress를 근거로 비교 완료 판정(192개 세부 TSV/raw UART 전문 미제공, CRC32는 cryptographic byte identity 증명은 아님). 후속 ext4ls mmc 0:24 /boot에서 Invalid partition 36 / Couldn't find partition mmc 0:24 / STOP: Boot file missing: Image. 원인: 작성한 스크립트의 decimal/hex 혼동. upstream U-Boot v2026.01 disk/part.c 실제 코드 blk_get_device_part_str의 part=(int)hextoul(part_str,&ep), Invalid partition %d 확인. 0:24는 0x24=36, p24(10진)는 0x18, 올바른 U-Boot 장치 표기는 0:18. Linux root device는 /dev/mmcblk0p24 그대로. ext4 filesystem 또는 Image 누락으로 판정하지 않음. 기존 검증 스크립트의 ext4ls 인자만 0:18로 정정, commit 15166482d92bd55bb547765a22f2f0bee8386124; 수정 버전 실기기 시험 아직 미수행. 이미 완료한 192 CRC 비교 재실행/재플래싱 불필요.
- 다음 STEP 5-9-10-25-3: 기존 FTDI/전원/U-Boot prompt 유지, Readback Python 종료 후 기존 Minicom e85096 설정으로 115200 8N1 reconnect (별도 UART log -C, -o no-init). ext4ls mmc 0:18 /boot로 실제 파일명/크기 확인. 성공 시 각 파일을 RAM에 ext4load mmc 0:18, load 성공 조건에서 crc32 <addr> ${filesize} 확인: Image addr 0x80000000 size 46926148=0x2cc0944 CRC fb52d892; DTB addr 0x8c000000 size 161412=0x27684 CRC 8c6182ea; initramfs addr 0x8c300000 size 2336451=0x23a6c3 CRC bb264508. 최신 LMB 및 이전 RAM 부팅 검증 주소를 활용. 실패/불일치 시 다음 명령 중단. 기존 kernel raw Image이므로 unzip 불필요. 실제 ext4load/bootargs 수정/booti 아직 미수행. 이후 storage=verify 및 root=/dev/mmcblk0p24의 RAM FDT 설정 후 ro,noload 검증 및 별도 systemd boot. 현재 GPT/flash/saveenv/자동 부팅 설정/재부팅 금지. 보고서 미수정.

### STEP 5-9-10-25-3: eMMC ext4 부팅 파일 직접 읽기 및 CRC 검증 성공 (2026-12-07 KST)

- 사용자 실제 Minicom 2.9 ttyUSB0 재접속(10:48:32 표시), ext4ls mmc 0:18 /boot 성공, 3 file(s)/2 dir(s), Image 46926148 B, e850-storage-disabled.dtb 161412 B, initramfs-e850-storage.cpio.gz 2336451 B. ext4load mmc 0:18으로 Image 0x80000000 46926148 B/540 ms/82.9 MiB/s, CRC32 fb52d892 (0x80000000~0x82cc0943); DTB 0x8c000000 161412 B/3 ms/51.3 MiB/s CRC32 8c6182ea (0x8c000000~0x8c027683); initramfs 0x8c300000 2336451 B/28 ms/79.6 MiB/s CRC32 bb264508 (0x8c300000~0x8c53a6c2). 모두 기존 호스트 크기/CRC 기준 일치. 세 ext4load 시간 합계 571 ms(전체 부팅 시간 아님). **STEP 5-9-10-25-3 U-Boot ext4 filesystem 및 eMMC boot artifacts load/CRC PASS**. 0:18 수정 실제 검증 완료. 외부 PC 부팅 파일 전송 없이 현재 RAM 세 파일 준비 완료, 실제 Linux 부팅 미수행.
- 다음 STEP 5-9-10-26: 기존 eMMC/No-CQE DTB에서 Linux read-only root verify 수행. 원본 eMMC DTB는 storage off 유지, RAM FDT만 fdt addr 0x8c000000 / fdt resize 0x1000 후 기존 bootargs 보존하면서 e850.storage=off를 verify로 교체 및 root=/dev/mmcblk0p24 추가. 기존 성공 relocation fdt_high/initrd_high=0x90000000, 환경 bootargs와 RAM FDT /chosen/bootargs 일치. 명령 각 줄 확인 후 booti 0x80000000 0x8c300000:0x23a6c3 0x8c000000. raw Image이므로 unzip 불필요. 실제 stage1-storage 소스 확인: USB setup-only, MMC plan, UUID guard, ext4 ro,noload mount, Debian init/modules/fstab 확인, unmount 후 READ-ONLY ROOT VERIFY PASS; no switch_root 및 USB ACM fallback. verify 모드에서도 MMC probe/panic 위험은 남음, 물리 접근 및 UART 유지. 기존 GPT/원본 DTB 변경, saveenv, flash, 추가 eMMC 명시적 쓰기 금지. 실제 verify 성공 시 후속 별도 boot 모드에서 systemd handover 시험(일반 mount/systemd write 가능). 아직 systemd/영구 자동부팅/HDMI/OV5647 미시험. 보고서 유지.

### STEP 5-9-10-26-1: RAM FDT 및 초기 환경 확인, bootargs 전문 확인 대기 (2026-12-07 KST)

- 사용자 실제 Minicom U-Boot 출력: 기존 ext4load/CRC 재제시(Image 46926148 B/0x80000000/fb52d892; DTB 161412 B/0x8c000000/8c6182ea; initramfs 2336451 B/0x8c300000/bb264508), STEP 5-9-10-25-3 PASS 유지. fdt addr 0x8c000000 정상, header magic 0xd00dfeed/totalsize 0x27684(161412 B)/off_dt_struct 0x38/off_dt_strings 0x22b80/off_mem_rsvmap 0x28/version 17/last_comp_version 16/boot_cpuid_phys 0x0/size_dt_strings 0x4b04/size_dt_struct 0x22b48/number mem_rsv 0x0. fdt print /dwmmc0@12100000 출력에서 compatible samsung,exynos-dw-mshc, status okay, support-cmdq 속성 미관찰, cqhci_mem reg resource, HS200/HS400, mmc-inline-crypt, fmp-id/smu-id 및 slot@0 bus-width=8 유지. Linux runtime CQE/실제 MMC probe는 아직 미검증. printenv bootargs fdt_high initrd_high 모두 not defined(이전 RAM 부팅 초기 상태와 일치). fdt print /chosen bootargs 출력은 'maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 cl'에서 잘림; 다른 긴 DT property 줄도 일부 잘려 있으므로 전체 인자/출력 절단 원인은 미확정. **STEP 5-9-10-26-1 FDT header/No-CQE 구조/초기 환경 PASS, bootargs 전문 확인 PENDING**. 아직 RAM FDT resize/bootargs 변경/booti 미실행.
- 다음 STEP 5-9-10-26-1 잔여 확인: upstream [U-Boot v2026.01 cmd/fdt.c](https://github.com/u-boot/u-boot/blob/v2026.01/cmd/fdt.c)의 fdt get addr/size (map_to_sysmem 및 env_set_hex) 지원을 확인. 현재 Minicom에서 fdt get addr e850_args_addr /chosen bootargs, fdt get size e850_args_size /chosen bootargs, printenv e850_args_addr e850_args_size를 한 줄씩 실행. 주소 및 크기가 현재 DTB [0x8c000000,0x8c027684) 내부이고 합산 범위가 유효할 때 md.b ${e850_args_addr} ${e850_args_size}로 전체 문자열/NUL을 짧은 행으로 확인. 이전 실제 VBUS No-CQE args 및 storage builder의 변환(e850.stage1=storage, e850.storage=off 추가)을 기준으로 예상 283 B(0x11b, NUL 포함; 실제값 미확인), root= 미지정. 불일치/오류 시 중단; 원인 확인 전 bootargs 임의 덮어쓰기 금지. 이후 별도 RAM FDT resize/verify args/relocation 검증 및 booti. 추가 ext4load/CRC/readback/flash/rebuild 반복 불필요. 기존 FTDI/전원/복구 산출물/GPT backup 유지, MMC probe/panic 위험으로 물리 접근 조건에서만 부팅. saveenv/GPT 수정/추가 eMMC 쓰기/임의 재부팅 금지. 보고서 유지.

### STEP 5-9-10-26-1-A: Minicom Line Wrap 및 전체 bootargs 검증 완료 (2026-12-07 KST)

- 사용자 Minicom 자동 줄바꿈 활용 제안에 따라 Ctrl+A 후 W로 Line Wrap 활성화 안내. 사용자 재실행 fdt print /chosen bootargs 및 fdt print /dwmmc0@12100000에서 긴 줄이 다음 줄에 정상 이어진 전체 출력 제공. 기존 잘린 표시 문제 해결, DTB 손상 증거 없음. 이전 fdt get addr/size/md.b 제안은 불필요하여 취소(실행 확인 없음). 실제 bootargs(표시 줄바꿈 연결): maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage dummy_hcd.num=0 e850.vbus=1 e850.storage=off. 실제 이전 No-CQE DTB 인자 및 storage builder 변환과 일치; root= 미지정, storage off 1회, stage1 storage 1회. 전체 MMC DT에서 support-cmdq 부재, status okay, 기존 HS400/inline-crypt/FMP/SMU/8-bit 및 기존 속성 유지 확인. 기존 CRC/header/초기 환경 검증과 종합하여 **STEP 5-9-10-26-1 최종 PASS**. 실제 Linux runtime CQE/스토리지 동작은 미검증. RAM FDT 변경/booti는 아직 미실행.
- 다음 STEP 5-9-10-26-2: 같은 U-Boot 세션/FTDI/전원 유지, RAM working FDT 0x8c000000에 fdt resize 0x1000. 사용자 실측 인자를 유지하면서 off->verify 교체 및 root=/dev/mmcblk0p24 추가. 목표 bootargs: maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage dummy_hcd.num=0 e850.vbus=1 e850.storage=verify root=/dev/mmcblk0p24. U-Boot setenv bootargs 첫 구간 입력 후 ${bootargs}를 인용한 짧은 한 줄 명령으로 나머지 인자 순차 연결; fdt set /chosen bootargs "${bootargs}"로 단일 문자열 적용(실제 upstream v2026.01 cmd/fdt.c의 fdt_parse_prop/fdt_setprop 확인, 문자열은 한 인자로 전달). setenv fdt_high 0x90000000, setenv initrd_high 0x90000000. fdt header, fdt print /chosen bootargs, printenv bootargs fdt_high initrd_high 출력 대조. 오류 발생 시 다음 명령 중단. 환경 및 RAM FDT 일치/영역 확인 전 booti 금지; 다음 STEP 5-9-10-26-3에서만 booti 0x80000000 0x8c300000:0x23a6c3 0x8c000000 예정. 기존 eMMC 원본 DTB storage=off 및 설치 이미지 보존, 추가 적재/CRC/readback/rebuild 불필요. verify에서도 MMC probe/panic 가능, 물리 접근/UART 필수. saveenv/flash/erase/GPT 수정/추가 eMMC 쓰기/임의 재부팅 금지. systemd/자동부팅/HDMI/OV5647 미검증, 보고서 유지.

### STEP 5-9-10-26-2: RAM FDT verify 부팅 인자 및 재배치 환경 설정 성공 (2026-12-07 KST)

- 사용자 실제 Minicom U-Boot 출력: fdt resize 0x1000, setenv bootargs 분할 입력 5회, fdt set /chosen bootargs "${bootargs}", setenv fdt_high 0x90000000, setenv initrd_high 0x90000000 모두 오류 표시 없이 => 복귀. 실제 fdt header: magic 0xd00dfeed, totalsize 0x29000 (167936 B), off_dt_struct 0x38, off_dt_strings 0x22b98, off_mem_rsvmap 0x28, version 17, last_comp_version 16, boot_cpuid_phys 0x0, size_dt_strings 0x4b04, size_dt_struct 0x22b60, number mem_rsv 0x0. 이전 totalsize 0x27684 대비 6524 B 증가, structure 0x18 증가. 실제 fdt print /chosen bootargs와 printenv bootargs(표시 줄바꿈 연결) 일치: maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage dummy_hcd.num=0 e850.vbus=1 e850.storage=verify root=/dev/mmcblk0p24. 원래 인자 모두 유지, e850.storage=off를 verify로 정확히 교체, root=/dev/mmcblk0p24 1회 추가, 중복 mode/root 없음. 실제 fdt_high/initrd_high 양쪽 0x90000000. 기존 검증 주소 및 크기로 RAM Image [0x80000000,0x82cc0944), 수정된 FDT [0x8c000000,0x8c029000), initramfs [0x8c300000,0x8c53a6c3) 상호 비중첩, 이전 세션 DRAM/LMB 및 성공 relocation 조건 활용(이번 bdinfo 재조회 없음). **STEP 5-9-10-26-2 RAM FDT 및 U-Boot verify bootargs/relocation 설정 PASS**. 원본 eMMC DTB storage=off 보존(이번 명령은 RAM 및 임시 env 변경, 매체 재읽기 아님). 실제 booti/Linux MMC probe/read-only mount/systemd는 미수행.
- 다음 STEP 5-9-10-26-3: 물리 접근 가능 상태, 동일 Minicom/FTDI UART/전원/USB 연결 및 로그 캡처 유지. U-Boot =>에서 booti 0x80000000 0x8c300000:0x23a6c3 0x8c000000 한 줄 실행. Image raw, initramfs 실제 2336451 B=0x23a6c3(마지막 filesize에 의존하지 않음), 검증 완료한 RAM FDT 사용. 기존 DTB CRC는 원본에 대한 값이므로 수정 후 기존 CRC와 비교하지 않음. 추가 ext4load/readback/rebuild/flash 불필요. [storage helper 생성 소스](../tools/debian-rootfs/e850-prepare-storage-boot.py) 및 [통합 스크립트](../tools/debian-rootfs/e850-integrate-debian-boot.py) 확인: USB setup-only -> explicit verify/root 인자 검사 -> MMC plan -> /dev/mmcblk0p24 및 최소 6291456 sector -> 4KiB superblock ext4 magic 53ef/통합 UUID 91c58707-3ba3-4eff-9441-f4288b5426e1 확인 -> ro,noload mount /newroot -> systemd 실행파일/init symlink/현재 kernel release module 디렉터리/fstab 존재 및 dev/proc/sys 검사 -> unmount -> [stage1-storage] READ-ONLY ROOT VERIFY PASS; no switch_root -> ACM recovery shell(호스트 연결 및 UDC configured 조건). 기대 release 5.10.157-debian-g3b6b9ca51034-dirty. UART booti부터 최종 marker 또는 최초 오류/마지막 메시지까지 원문 확보. verify에서도 MMC probe/read panic 및 alternate GPT/FMP/SMU 문제 가능, 성공 전 자동 재시도/재부팅/추가 probe 금지. rootfs mount 해제 및 ACM shell 실제 확인 후에만 후속 systemd boot 검토. saveenv/flash/erase/GPT repair/명시적 eMMC 추가 쓰기 금지. 기존 보고서 미수정.

### STEP 5-9-10-26-3: 신규 Debian kernel 부팅 및 ACM 초기화 성공, storage verify 미확인 (2026-12-07 KST)

- 사용자 첨부 원본 e850-20261207-storage-verify.log: 14098 B, 160 LF lines, SHA256 9b12a158950779d7e2e0ff04c5cff82fa0068eca5706760148f14d52e29be7b6. 실제 booti 0x80000000 0x8c300000:0x23a6c3 0x8c000000, ramdisk relocation 0x8fdc5000/end 0x8ffff6c3 OK, DTB relocation 0x8fd99000/end 0x8fdc4fff OK, Starting kernel. 실제 Linux release 5.10.157-debian-g3b6b9ca51034-dirty 일치. USB PHY/DWC3 초기화, USB_STATE=CONNECTED 6.610430s/CONFIGURED 6.667862s, [stage1-usb] ACM shell ready: /dev/ttyGS0 16.341307s, retry_configuration already configuration done 27.821411s, vdd_ldo32/vdd_ldo30/vmmc disabling 31.917444~31.917973s, 마지막 usb_notify reserve_state_check booting delay finished 36.013335s. 기존 TRNG SMC -1/No RNG 및 UEFI not found 관찰. 캡처 57행/127행의 메시지 접합 및 0~2.95s/3.42~6.33s 구간 누락 증거로 완전한 UART 로그 아님. 실제 kernel cmdline, PID1 boot mode, module loader 결과, MMC probe, UUID/root mount, [stage1-storage] READ-ONLY ROOT VERIFY PASS; no switch_root 미관찰; 첨부 범위에서 kernel panic/Oops 미관찰, 전체 부팅/장기 안정성 보장 아님. **STEP 5-9-10-26-3 eMMC에서 읽은 신규 kernel/ramdisk/DTB 실행 및 target USB configuration PASS, read-only root verify PENDING (원인 조사)**. Host ACM shell 응답 아직 미확인. GitHub의 storage 생성 코드 modify()는 /init storage 분기에서 exec /bin/stage1-storage, USB helper --setup-only에서 ACM setup complete; no host wait 후 exit 0, 이어 MMC plan/UUID guard/ro,noload 검증하도록 설계. 실제 ACM shell ready는 USB helper 대화형 분기의 메시지로 예상 storage 분기와 차이. 실제 runtime cmdline/스크립트/프로세스 미조회이므로 bootargs override, 분기 불일치, 실제 initramfs 내용 불일치 등은 가설에 한정. 원본 로그에 사용자/호스트 식별 정보가 포함되어 전문을 GitHub에 올리지 않음.
- 다음 STEP 5-9-10-26-4: 동일 부팅 세션/전원/FTDI Minicom 유지. Windows 관리자 PowerShell usbipd list 및 Get-PnpDevice -PresentOnly -Class Ports로 1d6b:0104/E850-STAGE1 ACM 실제 COM 번호 확인(기존 COM12, WSL bind/attach 금지). 실제 COM12 일치 시 기존 검증 방식 115200 8N1 DTR/RTS true로 SerialPort 연결 및 marker/id/uname/tty 확인. 이후 현재 /proc/cmdline, /proc/partitions, /proc/mounts, ps, /init 및 /bin/stage1-usb 분기, /bin/stage1-storage 존재와 관련 인자/marker, dmesg 전체를 읽기 전용으로 조회하여 Windows Public 고유 파일로 수집(시작/종료 marker 및 timeout, 원본 유지, dmesg -c 사용 금지). 실제 runtime boot mode와 cmdline 확인 후 원인 분석. 별도 MMC module 적재/수동 storage helper 실행/재부팅/flash/erase/saveenv/추가 eMMC 쓰기 금지. 이전 eMMC flash 및 192/192 CRC readback, boot artifact load PASS 유지; Rootfs 검증 및 systemd/자동부팅/HDMI/OV5647 미완료. 보고서 유지.

### STEP 5-9-10-26-4-1: Windows ACM 재열거 및 FTDI 연결 확인 (2026-12-07 KST)

- 사용자 실제 관리자 PowerShell usbipd list: BUSID 1-11 VID:PID 1d6b:0104 USB 직렬 장치(COM12) Not shared, BUSID 1-12 VID:PID 0403:6001 FTDI USB Serial Converter Attached. Get-PnpDevice -PresentOnly -Class Ports 결과 COM12 Status OK, InstanceId USB\VID_1D6B&PID_0104\E850-STAGE1. Persisted의 USB download gadget/LK Bootloader는 과거 공유 기록이며 현재 장치 상태와 별개. **STEP 5-9-10-26-4-1 Windows ACM 재열거 PASS**. 기존 FTDI WSL 연결 및 Windows COM12 직접 접근 구성 정상. 실제 SerialPort open/양방향 root shell 및 runtime cmdline/MMC/rootfs 검증은 아직 미수행. 전체 Debian 부팅 PASS가 아님.
- 다음 STEP 5-9-10-26-4-2: Windows 관리자 PowerShell에서 기존 COM12 handle만 필요한 경우 종료하고 115200 8N1, DTR/RTS true로 신규 SerialPort open. echo E850_STORAGE_DIAG; id; uname -r; tty 응답/실제 root shell 확인 후 cat /proc/cmdline 최우선 조회. 실제 e850.stage1/e850.storage/root 인자 확인 후 /proc/partitions, /proc/mounts, /init 및 storage helper/전체 dmesg 조사. 기존 부팅 세션과 FTDI 유지, COM12를 WSL에 attach/bind하지 않음. 임의 재부팅, MMC 모듈 수동 적재, eMMC 쓰기/flash/saveenv 금지. 오류 시 중단. 보고서 유지.

### STEP 5-9-10-26-4-2: COM12 실제 Root Shell 및 runtime storage bootargs 검증 성공 (2026-12-07 KST)

- 사용자 실제 Windows PowerShell: COM12 115200 8N1 DTR/RTS true, Open/IsOpen=True. BusyBox v1.30.1 ash, echo E850_STORAGE_DIAG 실제 응답, uid=0 gid=0, uname -r=5.10.157-debian-g3b6b9ca51034-dirty, tty=/dev/ttyGS0, / # prompt 복귀. 실제 cat /proc/cmdline 전문: stack_depot_disable=on kasan.stacktrace=off kvm-arm.mode=protected cgroup_disable=pressure cgroup.memory=nokmem maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage dummy_hcd.num=0 e850.vbus=1 e850.storage=verify root=/dev/mmcblk0p24. 기존 U-Boot/FDT 인자 모두 유지, e850.stage1=storage/e850.storage=verify/root=/dev/mmcblk0p24 각각 1회, rdinit=/init. 앞부분 5개 추가 kernel 인자의 구체적 출처는 미확인. **STEP 5-9-10-26-4-2 COM12 양방향 Root Shell 및 실제 storage verify cmdline PASS**. U-Boot->Linux storage 인자 전달 실패 가설 제외. 기존 UART [stage1-usb] ACM shell ready와 설계 --setup-only 분기의 차이 원인은 미확정; 실제 /init, helper, PID1 및 실행 프로세스 확인 필요. MMC module/device 및 rootfs mount/verify는 아직 미확인, systemd 전환 성공 아님.
- 다음 STEP 5-9-10-26-4-3: 동일 COM12 열린 $p 세션 사용, read-only cat /proc/partitions /proc/mounts /proc/modules, ps, /proc/1/cmdline, ls -l 및 cat /init /bin/stage1-usb /bin/stage1-storage, dmesg 조회. Windows Public의 고유 로그 파일로 함께 저장(standalone 종료 marker/timeout/partial 보존, dmesg -c 금지); UART 누락 구간은 ring buffer에 남아 있을 때만 복구 가능. 사용자 실제 출력/실행 경로 확인 후 원인 판단. 기존 Minicom/FTDI/전원/설치 및 backup 유지, COM 재개방/재부팅/수동 helper 실행/MMC 모듈 적재/flash/saveenv/추가 eMMC 쓰기 금지. 기존 소스/산출물 변경 없음, 보고서 유지.

- STEP 5-9-10-26-4-3 실행 방식 정정: 사용자 기존 작업 원칙에 따라 긴 PowerShell/WSL 코드 직접 붙여넣기 대신 다운로드 가능한 스크립트 파일 제공, Windows Public 저장 및 현재 세션에서 짧은 한 줄 실행. [e850-runtime-diag.ps1](../tools/runtime-diagnostics/e850-runtime-diag.ps1) 다운로드, Git commit 21b043eca5c867cbe2cdb891b1dfaf4cbda31a23, Git blob e1089218c77f02a8a455acd8a2d9f6bd744e19ef, SHA256 2b2896e507861fd70cf0ecf77cc0f9f81256ddeb8910b12a09fc2672db230591, 3526 B, GitHub 재조회 일치. 기존 열린 COM12 $p를 -Port 인자로 전달, 포트 재개방 없음, 대상별 짧은 읽기 전용 명령/고유 종료 marker 및 RC/timeout, 고유 Windows Public 로그/부분 로그 보존. 스크립트 실제 PowerShell 구문 실행 및 보드 시험은 아직 미수행. 현재 COM12 세션/FTDI/전원 보존, MMC probe/쓰기/재부팅 금지. 보고서 유지.

### STEP 5-9-10-26-4-3: Runtime 진단 완료 및 USB setup-only 인자 덮어쓰기 원인 규명 (2026-12-07 KST)

- 사용자 첨부 e850-runtime-20261207-120216-5ed6fb02b77b.log 실제 100668 B, Python splitlines 1509행, SHA256 b090340aa93b92fc1bf5b06615aee519b623787d9e817f417350f4d3d5d04bb2. 12개 고유 E850_END marker 0~11 및 HOST_SECTION_RC 모두 0, dmesg 915개 timestamped 행(수집 범위, kernel panic/Call trace 미관찰). e850-runtime-diag.ps1 실제 COM12 수집 PASS. /proc/partitions ram0~ram15만, /proc/mounts rootfs/proc/sysfs/devtmpfs/configfs만, /proc/modules 37개, MMC module/probe/mount 없음. ps: PID1 /bin/busybox sh /bin/stage1-storage (S), PID162 /bin/busybox sh /bin/stage1-usb --setup-only, PID207 /bin/busybox sh -i. /proc/1/cmdline 일치. 실제 /init 1522 B 및 storage helper 4729 B, USB helper 2373 B. dmesg PID1 reached 1.859525s, Boot mode storage 1.927297s, END base 34/0 at 5.547231s, usb 2/24 at 5.965616s, vbus 1/24 at 6.291845s, PID162 Waiting for USB host configuration 6.308245s, ACM shell ready 16.341307s; BEGIN mmc 및 storage marker 없음. **STEP 5-9-10-26-4-3 진단 수집 PASS / ROOT CAUSE IDENTIFIED / root verify NOT REACHED**. 실제 /bin/stage1-usb는 UDC 탐색 중 set -- /sys/class/udc/*로 위치 매개변수를 덮어쓰고 이후 if [ "${1:-}" = "--setup-only" ]를 검사. 전달된 --setup-only가 UDC 경로로 교체되어 USB helper가 정상 반환하지 않고 기존 무한 대기/대화형 ACM 분기로 진입, PID1이 child 종료를 기다려 MMC plan에 도달하지 못함. Bootargs/Storage 분기/실제 스크립트 존재 확인으로 이전 가설 축소. Rootfs verify 실패를 eMMC/파일시스템 고장으로 간주하지 않음. 다른 ITMON -12, dummy regulator, regulatory.db, vmmc disabling 및 기존 GPT/FMP/SMU 문제는 별도 미해결. 원본 로그는 개인/호스트 정보 포함, GitHub에는 분석과 hash만 기록.
- 다음 STEP 5-9-10-26-5: [e850-fix-storage-initramfs.py](../tools/debian-rootfs/e850-fix-storage-initramfs.py) 신규 host-only repair, commit 2b9ba4fcf0edaa07115b806e0961c99801653cdb, Git blob 69ba7060f6102d38d9d353b7655b102602c2b2fd, 8458 B SHA256 14c35f348390aa486be907226ea20756f0be6603ec7d66ae56dfd8389f95a6b0. 실제 runtime USB helper 텍스트 CRLF 정규화 2373 B SHA256 8007f8752a8b1f8419d16e70731d2c4a8ba5432f13edd5a64e7b8f2f0bfd9564. BB 선언 직후 REQUESTED_MODE=${1:-} 저장, 이후 setup-only 검사에 "$REQUESTED_MODE" 사용(두 위치만 변경). 수정본 2404 B. assistant 환경 py_compile, host BusyBox ash syntax, 실제 runtime helper 기반 mock filesystem 회귀시험(original --setup-only는 대기 분기 진입, fixed --setup-only는 exit 0 및 marker, normal recovery는 기존 대기 유지) BusyBox ash 및 /bin/sh PASS; 48-member synthetic newc/42-module fixture의 다른 member metadata/data 동일 및 helper hash mismatch reject PASS. 실제 ARM64 BusyBox 및 WSL 원본 archive 대상 시험은 아직 미수행. 신규 스크립트는 기존 통합 archive size/CRC/SHA, helper hash, UUID, 42 module/release 및 다른 모든 archive member 보존 검사; 실제 archive BusyBox qemu-aarch64-static sh -n 수행 후 3 MiB 이내 새 storage-usbfix-XXXXXX 디렉터리/새 initramfs/manifest 생성. 기존 builder와 integration script는 고정 parser hash 및 역사적 재현을 위해 그대로 보존. 향후 신규 image에는 수정본 적용 필요. 다운로드 파일을 Windows Public에 저장하고 WSL python3 /mnt/c/Users/Public/e850-fix-storage-initramfs.py 한 줄 실행, USB_FIX_READY 및 HOST ONLY marker와 CRC/size/SHA 제출. 현재 보드/COM12/UART 유지, live PID 종료/수동 helper 실행/MMC module 적재/재부팅/flash/추가 eMMC 쓰기 금지. HOST PASS 이후 복구 조건 확인하여 기존 검증 RAM 전송/boot 경로를 이용한 수정 initramfs RAM-only 시험(새 크기/CRC 기준, 기존 kernel 및 DTB 유지). 실제 root verify PASS 전 저장장치 부팅 파일 업데이트/systemd/자동 부팅 금지. 보고서 유지.

### STEP 5-9-10-26-5: 수정 Initramfs 실제 WSL 생성 및 회귀 검증 성공 (2026-12-07 KST)

- 사용자 실제 WSL python3 /mnt/c/Users/Public/e850-fix-storage-initramfs.py 출력: USB CONTROL FLOW REGRESSION: PASS (mock filesystem), ARM64 BUSYBOX SYNTAX: PASS, SOURCE_SHA256=7671d90d4d2526be2cd0f1550ee349c39c9b43aa0977b9523227ff54df38fd5d, OLD_HELPER_SHA256=8007f8752a8b1f8419d16e70731d2c4a8ba5432f13edd5a64e7b8f2f0bfd9564, NEW_HELPER_SHA256=f6573cf44b64316a733b8c7ef7c37d3efa65d3641a0b3c50dc38ab8a83d56925, INITRAMFS_BYTES=2336471 (0x23a6d7), CRC32=62d74a5a, SHA256=e057aeb21015cc25c398f1e6d7c13b5d768875abdd43d80fad2b481850e7aa97, USB_FIX_READY=~/soc-project/linux510-out-base/storage-usbfix-d1cnp80_, USB FIX BUILD: PASS (HOST ONLY; NOT BOOT TESTED). **STEP 5-9-10-26-5 HOST PASS**. 기존 initramfs 대비 압축 크기 +20 B, 기존 3 MiB buffer 수용. 스크립트 완료 marker에 근거하여 실제 원본 archive 및 helper fingerprint 검사, 모의 회귀시험, 실제 archive ARM64 BusyBox QEMU 구문 검사, 42개 early module 및 다른 archive member 보존, gzip roundtrip 확인 완료. 실제 생성 파일의 독립 재해시/보드 전송/실기기 동작은 아직 미수행. 기존 eMMC 설치 이미지/원본 kernel/DTB/initramfs 유지, 이번 작업은 호스트만 변경.
- 다음 STEP 5-9-10-26-6-1: 현재 보드 물리 접근 가능한 조건에서 기존 열린 Windows COM12 $p로 cat /proc/partitions; cat /proc/mounts 읽기 전용 확인. 기존 runtime log와 동일하게 ram0~ram15만/저장장치 mount 없음일 때만 $p.Close(), 기존 Minicom/FTDI/USBIPD UART 유지, 이전 검증된 물리 전원 OFF/ON 및 autoboot 중단 방식으로 controlled U-Boot 재진입. Minicom 별도 고유 capture 파일(기존 파일 보존, Ctrl+A L로 전환) 및 version/bdinfo/mmc dev 확인. 예상 외 장치/마운트/DRAM/LMB/오류 또는 물리 접근 불가 시 중단. 기존 성공 산출물/partial/GPT backup 보존. 기존 RAM 내용은 재부팅으로 소실되므로 U-Boot에서 기존 eMMC mmc 0:18 /boot/Image 및 e850-storage-disabled.dtb만 ext4load 및 기존 CRC 확인, 수정 initramfs만 WSL 기존 검증 Fastboot stage(0x8c300000/0x300000 buffer, 실제 18d1:0002 및 serial 확인, no flash)로 RAM 전송 및 CRC32 62d74a5a 확인 예정. 새 initramfs 2336471 B=0x23a6d7로 booti 크기 변경; 기존 RAM FDT storage verify/root 및 relocation 설정은 재적용 필요. 주소/LMB/USB 장치 및 산출물 확인 후 단계별 명령 제공. 이번에는 controlled U-Boot 재진입 전까지 실기기 추가 부팅 미수행. saveenv/flash/erase/GPT repair/추가 eMMC 쓰기/live PID 종료/수동 MMC 적재 금지. 수정 initramfs의 실기기 verify PASS 전 원본 eMMC boot 파일 반영 및 systemd/자동 부팅 보류. 보고서 유지.

### STEP 5-9-10-26-6-1: U-Boot 재진입 및 메모리/MMC 상태 확인 (2026-12-07 KST)

- 사용자 실제 Windows PowerShell 전원 재인가 전 cat /proc/partitions; cat /proc/mounts: ram0~ram15 각각 8192 blocks, mmcblk 장치 없음, rootfs/proc/sysfs/devtmpfs/configfs만 mount. / # 정상 반환, $p.Close() 실행. 이후 사용자 Minicom U-Boot 2026.01-dirty (Oct 15 2026 - 18:19:33 +0900), WinLink E850-96, default env(bad CRC), LDFW /EFI/firmware/ldfw.bin 미발견 -2, No ethernet, EFI variables persistence 실패, TRNG SMC -1/Missing RNG, Boot0000 load fail/EFI boot err=-14, USB host controller 미발견 등 기존 부팅 경고 재현. 자동 부팅 중단 시도 여부는 출력에서 독립 확인 불가, countdown 0 이후 bootflow scan 실패 및 => 진입 확인. version 입력에서 Unknown command 및 Unknown command '110Rversion' 발생, 실제 version 명령 정상 출력 미확인(부팅 banner의 버전은 확인). ANSI CPR 응답 CSI row;column R가 명령 입력에 혼입되었을 가능성([XTerm control sequences](https://invisible-island.net/xterm/ctlseqs/ctlseqs.html)), 원시 수신 제어 문자가 없으므로 정확한 발생원/원인 미확정. 이후 bdinfo 및 mmc dev 정상 응답으로 CLI 기능 유지 확인. DRAM bank0 [0x80000000,0x100000000), bank1 [0x880000000,0x900000000), 각 2 GiB/총 4 GiB, baudrate 115200, relocaddr 0xfff06000, fdt_blob 0xfdeede10, LMB reserved 7개 [0xbab00000-0xbfffffff], [0xf0000000-0xf01fffff], [0xfcc00000-0xfcc00fff], [0xfcea4000-0xfcea4fff], [0xfcea6000-0xfceecfff], [0xfceede00-0xffffffff], [0x880000000-0x8ffffffff] 이전 기록과 일치. mmc dev: mmc0(part 0). **STEP 5-9-10-26-6-1 U-Boot 재진입/DRAM/LMB/MMC user-area 선택 PASS; version 명령 입력 오류 별도 확인 필요.** 실제 전원 조작, 새 capture 파일 생성 여부 및 Linux MMC write 안정성은 독립 확인 아님. 기존 eMMC 설치 손상 증거 없음.
- 다음 STEP 5-9-10-26-6-2: 동일 Minicom =>에서 Ctrl+C로 명령 입력 버퍼 취소 후 version 직접 한 줄 입력, 정상 출력 및 기존 banner와 일치 시 기존 eMMC p24(0x18)에서 Image/DTB 두 파일만 RAM 적재: if ext4load mmc 0:18 0x80000000 /boot/Image; then crc32 0x80000000 ${filesize}; fi (46926148 B/fb52d892), if ext4load mmc 0:18 0x8c000000 /boot/e850-storage-disabled.dtb; then crc32 0x8c000000 ${filesize}; fi (161412 B/8c6182ea). 하나라도 오류/불일치 시 중단. 이전 RAM 데이터 잔존 가정 없음. 수정 initramfs는 WSL의 storage-usbfix-d1cnp80_ 후보만 이후 0x8c300000/0x300000 Fastboot stage(실제 USB 장치/serial/manifest 확인) 예정. CRC 62d74a5a, size 0x23a6d7. 기존 FTDI/전원/로그 유지, 현재 추가 전원 재인가 불필요. USB host scan 실패와 gadget 지원 구분. 아직 새로운 RAM 적재/Fastboot/booti 미실행, saveenv/flash/erase/GPT repair/eMMC 쓰기 금지, 보고서 유지.

### STEP 5-9-10-26-6-2: 기존 eMMC Kernel/DTB RAM 재적재 및 CRC 검증 성공 (2026-12-07 KST)

- 사용자 실제 Minicom version 재실행: U-Boot 2026.01-dirty (Oct 15 2026 - 18:19:33 +0900), aarch64-linux-gnu-gcc Ubuntu 13.3.0-6ubuntu2~24.04.1 13.3.0, GNU ld 2.42. 이전 110Rversion 입력 오류 재현되지 않음. if ext4load mmc 0:18 0x80000000 /boot/Image; then crc32 0x80000000 ${filesize}; fi: 46926148 B/539 ms/83 MiB/s, CRC32 fb52d892 (0x80000000~0x82cc0943). if ext4load mmc 0:18 0x8c000000 /boot/e850-storage-disabled.dtb; then crc32 0x8c000000 ${filesize}; fi: 161412 B/3 ms/51.3 MiB/s, CRC32 8c6182ea (0x8c000000~0x8c027683). 두 파일 기존 기준값과 일치, => 정상 반환. **STEP 5-9-10-26-6-2 기존 eMMC Image/DTB 재적재 및 CRC32 PASS**. 기존 initramfs는 이번에 적재하지 않음. 실제 수정 initramfs 전송/bootargs 설정/booti는 미수행.
- 다음 STEP 5-9-10-26-6-3: WSL cd ~/soc-project/linux510-out-base/storage-usbfix-d1cnp80_, sha256sum -c SHA256SUMS 및 sha256sum initramfs-e850-storage-usbfix.cpio.gz/ stat -c %s 파일명 확인. 기대 SHA256 e057aeb21015cc25c398f1e6d7c13b5d768875abdd43d80fad2b481850e7aa97, 크기 2336471 B=0x23a6d7. Minicom fastboot -l 0x8c300000 -s 0x300000 usb 0 (기존 검증 RAM buffer [0x8c300000,0x8c600000), 최신 LMB 및 Image/DTB와 비중첩). Windows usbipd list에서 실제 18d1:0002 USB download gadget 확인, 기존 FTDI 0403:6001 유지. 실제 Fastboot BUSID가 1-11이고 Shared이면 attach --wsl --busid 1-11, Not shared이면 해당 장치만 bind 후 attach, Attached이면 생략. WSL fastboot devices -l 단일 대상 및 기존 serial 00450ae50e9c23e0 확인된 경우에만 timeout 60s fastboot -s 00450ae50e9c23e0 stage initramfs-e850-storage-usbfix.cpio.gz. OKAY 확인 후 필요할 때만 Minicom Ctrl+C, => 복귀 후 crc32 0x8c300000 0x23a6d7 기대 62d74a5a; 기존 Image와 DTB CRC 재확인은 전송 후 별도 판단. 실패/불일치/다른 USB 장치/serial/프롬프트 미복귀 시 중단. 이후 별도 단계에서 기존 RAM FDT verify bootargs 및 relocation 설정/검증 후 새 크기로 booti. 현재 board 전원/FTDI/capture/기존 원본 유지. 추가 eMMC 쓰기, flash/erase/saveenv/GPT repair/임의 재부팅 금지. 실제 USB-fixed 부팅/Rootfs 검증 미완료, 보고서 유지.

### STEP 5-9-10-26-6-3: USB-fixed Initramfs Fastboot RAM 적재 및 CRC 검증 성공 (2026-12-07 KST)

- 사용자 실제 Windows PowerShell usbipd list: BUSID 1-11 VID/PID 18d1:0002 USB download gadget Shared, FTDI 1-12 0403:6001 Attached 유지. usbipd attach --wsl --busid 1-11 실행, Ubuntu-24.04/NAT 안내 후 WSL fastboot 통신 성공. WSL storage-usbfix-d1cnp80_에서 sha256sum -c SHA256SUMS 결과 initramfs-e850-storage-usbfix.cpio.gz 및 stage1-usb.fixed 모두 OK, stat 2336471 B, fastboot devices -l 단일 대상 serial 00450ae50e9c23e0 Android Fastboot usb:1-2. timeout 60s fastboot -s 00450ae50e9c23e0 stage initramfs-e850-storage-usbfix.cpio.gz: Sending 2281 KB OKAY 0.184s, total 0.186s (표시 전송 시간 기준 약 12.11 MiB/s, 전체 부팅 시간 아님). Minicom fastboot -l 0x8c300000 -s 0x300000 usb 0, 다운로드 2336471 B 시작 및 완료, ep1in-bulk request was not queued 경고 3회(기존 유형 재현), => 복귀 및 crc32 0x8c300000 0x23a6d7 결과 62d74a5a (0x8c300000~0x8c53a6d6). 호스트/보드 크기 및 CRC 기준 일치. 경고에 따른 손상/전송 실패 증거 없음, 경고 원인 자체 해결은 아님. **STEP 5-9-10-26-6-3 수정 Initramfs Fastboot RAM stage 및 CRC32 PASS**. 기존 Kernel/DTB는 직전 단계에서 CRC 검증 완료, 이번 전송 이후 재CRC 미실행. 새 부팅/실제 USB setup-only 반환/MMC/rootfs 검증 미수행.
- 다음 STEP 5-9-10-26-6-4: 동일 U-Boot =>에서 수정 Initramfs 전송 후 보존 확인용 crc32 0x80000000 0x2cc0944 (fb52d892), crc32 0x8c000000 0x27684 (8c6182ea) 각각 한 번 실행. 파일 재적재/전체 매체 readback 불필요. 일치 시 fdt addr 0x8c000000, fdt resize 0x1000 후 이전 STEP 5-9-10-26-2에서 실제 검증된 짧은 setenv bootargs 순차 연결 및 fdt set /chosen bootargs "${bootargs}" 적용. 목표 bootargs: maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage dummy_hcd.num=0 e850.vbus=1 e850.storage=verify root=/dev/mmcblk0p24. setenv fdt_high 0x90000000, setenv initrd_high 0x90000000, fdt header, fdt print /chosen bootargs, printenv bootargs fdt_high initrd_high 검증. 기존 원본 eMMC DTB storage=off 유지. 모든 결과 일치 이후 별도 STEP 5-9-10-26-6-5에서 새 initramfs 크기 0x23a6d7로 booti 0x80000000 0x8c300000:0x23a6d7 0x8c000000 예정. 부팅 전 새 고유 Minicom capture 시작(기존 파일 보존), 실제 MMC probe/panic 위험 때문에 물리 접근/FTDI 유지 필수. USB helper setup-only 종료 marker, BEGIN mmc 및 root identity/ro,noload 검증 PASS/no switch_root와 ACM 복구 확인 예정. 추가 eMMC 쓰기/flash/erase/GPT repair/saveenv/임의 재부팅 금지. 기존 원본/backup 유지, 보고서 수정 보류.

### STEP 5-9-10-26-6-4: USB-fixed RAM verify 부팅 환경 설정 성공 (2026-12-07 KST)

- 사용자 실제 Minicom fdt header: magic 0xd00dfeed, totalsize 0x29000 (167936 B), off_dt_struct 0x38, off_dt_strings 0x22b98, off_mem_rsvmap 0x28, version 17, last_comp_version 16, boot_cpuid_phys 0x0, size_dt_strings 0x4b04, size_dt_struct 0x22b60, number mem_rsv 0x0. STEP 5-9-10-26-2 이전 verify 부팅 설정 결과와 일치. fdt print /chosen bootargs와 printenv bootargs는 Minicom 표시 줄바꿈 연결 시 완전히 동일: maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage dummy_hcd.num=0 e850.vbus=1 e850.storage=verify root=/dev/mmcblk0p24. storage=verify/root 각각 1회, storage=off 없음, 기존 진단 인자 유지. fdt_high=0x90000000, initrd_high=0x90000000. 수정 FDT [0x8c000000,0x8c029000), 기존 Image [0x80000000,0x82cc0944), 수정 Initramfs [0x8c300000,0x8c53a6d7) 상호 비중첩 및 이전 DRAM/LMB 범위와 일치. **STEP 5-9-10-26-6-4 RAM FDT/Bootargs/relocation 설정 PASS**. 단, 직전 요청한 Fastboot 전송 후 Image/원본 DTB CRC 재검사 결과는 이번 제출에 미포함으로 실행/일치 여부 미확인(전송 전 STEP 6-2 CRC PASS 및 새 Initramfs STEP 6-3 CRC PASS는 유지). 해당 이전 출력 확인 전 최종 booti gate 미확정. 수정 후 FDT에 원본 CRC를 재적용하지 않음. 실제 USB-fixed 부팅/Rootfs verify는 아직 미실행.
- 다음 STEP 5-9-10-26-6-5: 사용자 기존 Minicom capture/scrollback에서 Fastboot 전송 직후 Image crc32 0x80000000 0x2cc0944=fb52d892 및 원본 DTB crc32 0x8c000000 0x27684=8c6182ea 일치 여부 확인. 누락/미실행/불일치 시 booti 보류 및 실제 상황 확인(이미 수정한 RAM FDT에 원본 CRC 비교 금지). 두 CRC 확인 및 물리 접근 가능 조건에서만 새 고유 capture /mnt/c/Users/Public/e850-20261207-usbfix-storage-verify.log 시작(Ctrl+A L, 기존 capture Close 후 새 파일, 동명 파일 존재 시 suffix 추가, Minicom/FTDI 연결 유지). 보드 전원 및 USB 연결 유지, Minicom =>에서 booti 0x80000000 0x8c300000:0x23a6d7 0x8c000000 한 줄 실행. 기존 initramfs 크기 0x23a6c3 사용 금지. 기대 [stage1-usb] ACM setup complete; no host wait -> [stage1-loader] BEGIN mmc -> Root identity matched: /dev/mmcblk0p24 -> READ-ONLY ROOT VERIFY PASS; no switch_root. MMC module load 및 root 읽기/마운트 단계의 기존 panic 위험은 남아 있음. 오류 또는 멈춤 시 UART 로그 그대로 보존, 임의 reset/재시도 금지. Capture 종료 후 Windows Public 로그 첨부, ACM 재열거/실제 shell 및 dmesg는 후속 별도 검증. 기존 eMMC 원본 유지, saveenv/flash/erase/GPT repair/추가 쓰기 금지. systemd/독립 자동 부팅/HDMI/OV5647 미검증, 보고서 유지.

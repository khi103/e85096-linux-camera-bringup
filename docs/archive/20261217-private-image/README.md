# 2026-12-17 · 개인 보관용 ext4와 분리 빌드 실험

## 실물에서 보존한 범위

학생 보드의 최종 운용 상태를 사용자 전용 무압축 파일 1개로 보존했다. 저장 장치 p24의 시작부터 ext4 superblock이 가리키는 786,432 × 4,096 B 전부를 읽었다. 활성 파일, 파일시스템 메타데이터와 파일시스템 내부 빈 블록까지 포함한 3,221,225,472 B다. 할당량은 2,544 MiB였다. 113,184,672개 섹터인 p24의 파일시스템 이후 영역, GPT, 다른 파티션, U-Boot, boot1 환경과 Windows 실행기는 포함하지 않는다. 개인 설정과 키도 들어 있으므로 이 파일은 공개·재배포용 입력으로 쓰지 않는다.

| 순서 | 실행 환경과 코드 | 확인 결과 |
| --- | --- | --- |
| 1 | WSL Ubuntu의 [FTDI 수신](ftdi.py.txt)과 [일회성 검증 부팅](verify.py.txt) | FTDI 115200 8N1. POWER 한 번 후 U-Boot 배너·메모리 예약·기본 환경·기본 파일 3개 CRC32·PSCI CPU 8개 대조. RAM에서만 `e850.storage=verify`를 사용했다. 저장 환경과 eMMC를 바꾸지 않았다. |
| 2 | Windows PowerShell [J1 USB ACM 상태](status.ps1.txt) | `READ-ONLY ROOT VERIFY PASS; no switch_root`, PID 1 BusyBox, eMMC 마운트 0개, 온도 3개 활성. 일반 Debian과 GUI는 이 일회성 부팅에서 시작하지 않는다. |
| 3 | [초기 수신](history/bulk.ps1.txt), [종료 경계 조사](history/bulk-tail.ps1.txt) | 4 MiB 연속 전송에서 시간 초과. 이후 받은 4,193,298 B에 종료 표지까지 포함되어 있어 정상 블록으로 인정하지 않았다. 실제 보드의 파일 손상 근거는 없다. |
| 4 | [사용한 수신 코드](reader.ps1.txt) | 보드 쪽 작업 파일은 RAM에만 생성했다. 128 KiB × 32회 요청당 4 MiB 한 블록을 구성한다. 보드 SHA-256, PC 수신값, PC 파일 재읽기가 모두 같을 때만 ACK. 768/768, 평균 5.98 MiB/s, 전송 중 보고된 최고 43°C. 76°C 중단과 TMU 보호 유지. |
| 5 | WSL [최종 검사](finish.py.txt)와 [Windows 경로 확인](history/win-check.ps1.txt) | `e2fsck -f -n` 5/5, 종료 0. [부팅 파일](../../../release/ov5647/boot-files.tsv) 3개와 LDFW 1개 크기·SHA-256 일치. 계정·프로필·앱 등 12개 항목은 내용 출력 없이 inode·크기로 확인했다. 전체 해시 계산 후 0600으로 최종 이름을 부여했다. Windows에서 동일 크기와 헤더, 마지막 바이트를 읽었다. |

실험에서 [진행 표시](progress.ps1.txt)는 복사 파일 크기와 로그를 관찰했다. 커널의 실제 컴파일 줄은 3,622개이고 과거 3,629개의 비율이 완료 조건은 아니다. Debian의 개별 진행 알림도 설치 목록의 수와 다르다. 완료 판정은 프로세스 종료와 아래의 결과를 기준으로 했다. 전원 종료나 초기화, 쓰기와 복구 실증을 실행하지 않았다.

## 깨끗한 호스트용 입력 대조

- GitHub의 5f16b94를 다른 위치에 받고 별도 HOME에서 [조립 도구](../../../tools/e850-install.py)의 `prepare`를 실행했다. 입력 401개 239,800,178 B와 카메라 15개가 일치했다. 294,492,160 B 묶음의 전체 해시는 [실험 기록](../../EXPERIMENT_LOG.md)에 있다.
- [기본 커널 시험](history/kernel.sh.txt)에서 별도 디렉터리의 공개 원본을 사용했다. 고정 커밋과 적용 트리는 [빌드 안내](../../../release/ov5647/kernel/README.md)에 있다. 이번 시험은 같은 커밋을 브랜치에서 받은 뒤 수동으로 고정된 도구를 풀고 실제 `build_base`를 호출했다. 전체 CLI 재실행과 구분한다. 기본 커널 이미지 길이와 모듈 ABI가 일치했다. 새 호스트의 Image 해시는 실물과 다르다.
- [패키지 색인](history/mirror.py.txt), [실행 명령](history/build.sh.txt), [ARM64 debootstrap](history/debootstrap.sh.txt)에서 375개 .deb를 고정 해시와 대조한 후 격리한 file 저장소로만 구성했다. 네트워크와 보드 장치는 연결하지 않았다. 사전 대조된 입력만 사용하므로 임시 색인에 배포판 서명이 없다. 외부 APT 저장소의 서명 검증은 변경하지 않는다.
- Debian bookworm debootstrap 1.0.128+nmu2+deb12u2의 `usr-is-merged` 의존을 실측 패키지인 `usrmerge`로 맞췄다. 컨테이너 안의 proc 마운트 실패가 기록됐다. 권한을 추가하지 않고 설치를 진행했으며 ARM64 dpkg-query 이름·버전·아키텍처와 전체 기대 목록이 일치했다. dpkg --audit 출력 없음, ROOTFS_DPKG_OK, 종료 0. 이 시험은 컨테이너 종료 후 rootfs를 보존하지 않았다. 하드웨어 부팅 증거로 사용하지 않는다.

## 이력 보존

아래 텍스트는 1회성 실행 이력이다. 당시의 임시 경로, 장비 종류, 모의 입력과 이전 실험에 고정되어 있으므로 신규 보드 명령으로 사용하지 않는다. 개인 경로의 사용자 이름은 `<WSL_USER>`로 대체했다. 기기별 UART·환경 덤프와 비밀값은 제외했다. 아래 SHA-256은 저장소에 보존한 본문 기준이다.

```text
ftdi.py.txt 3409 8f39b60ad8b7c0dc4f49a65cdd2d2b141bf983ad49a8f1d56793d932f9c3321a
verify.py.txt 8464 9817a467fee56bb9a6fb353db6f902276ebe580069a925d55a82c549f231bbca
status.ps1.txt 2012 f586799e23c5a34a535a5e66693e3f47344cbbdfe4ef65f66aee543c7d0c520f
reader.ps1.txt 6854 2396d7f9af47d5bd82d85d2b2d8e9eac025916713cffdde93d1ee572604ecd61
finish.py.txt 3305 da01d4192049bbd6c68cc05b8348146d958b72f05c9bcebeb1796002cbde7acf
progress.ps1.txt 2852 79280a29a94c5dd5c9eb48e0afb0380c669185fd9aac88ef0477a7f05afafd72
history/bulk.ps1.txt 6248 89eb2980e76a92437204b9e07da95eae0ceae6f1b60aba650b5cc211b137850a
history/bulk-tail.ps1.txt 6482 4c57d574ab9288a64235c50314e166ad31ced627df434d34820566aeb3831ae6
history/win-check.ps1.txt 610 3b1605b2a4ea6c5fa0a45b5fc660b709b105c004ca3223071f82600eeb1f8bb1
history/mirror.py.txt 1562 fa7835e317488bd4b9d4ecfe264165bf9b6ac51aa4d990859f4a99ce5b2f0cae
history/build.sh.txt 590 dc2b02e8c00da10082871e5c65d039829d6145ed71ac25b35ee5277b4ce731f6
history/debootstrap.sh.txt 1208 c40f22f4e4030fef4ff3a6fd3779425501c4e46d5275619c371d4cc8eff36df7
history/kernel.sh.txt 484 e28022176acb126abbdbd06b9ed99d5805b8ecaeaae58acd76aa2d6edd1b3979
```

## 보존 후 사용자 요청으로 확인한 정상 부팅

20:27 KST. 사용자가 종료를 승인했다. [전환 전 상태](power/idle.ps1.txt)에서 BusyBox PID 1, eMMC 마운트 0, 연속 두 번 0/0 inflight, TMU 세 영역 34/35/34°C를 읽었다. initramfs의 `stage1-storage`가 복구 셸을 제공하고 일반 init이 없었다. [종료 요청](power/shutdown.ps1.txt)은 같은 조건과 커널의 전원 종료 핸들러 등록을 확인하고 동기화 후 1회만 커널에 직접 전원을 끄도록 요청했다. 일반 Debian에서는 이 방식을 쓰지 않고 Power Off 아이콘을 사용한다.

- [읽기 전용 FTDI](power/listen.py.txt) 로그에서 `Power down`과 `Power off(0)`가 나타났다. [Windows 장치](power/device.ps1.txt)에서 COM12와 ACM이 사라졌다. PowerShell에서 종료 요청 송신 후 이미 사라진 장치에 Close를 호출하여 IOException과 호스트 종료 코드 1이 발생했다. 종료 요청을 반복하지 않았다.
- `Power down` 이후 7개 보조 CPU의 `Call trace`는 고정된 벤더 소스의 `drivers/soc/samsung/debug/debug-snapshot-utils.c`에서 `dbg_snapshot_ipi_stop` → `dbg_snapshot_save_context(regs, true)` → `dump_stack()`을 호출하는 구간이다. 이 구간에 panic, Oops, I/O 오류는 관측되지 않았다. PS_HOLD 마지막 문자열은 수신되지 않았다. 전원 레일 전압을 측정한 시험은 아니다.
- 20:28 KST. 사용자 POWER 후 `U-Boot 2026.01-dirty (Oct 15 2026 - 18:19:33 +0900)`가 재출력됐다. 이어 `e850.storage=boot`, 코어 검사, p24 확인, PID 1 전달, systemd 시작까지 확인했다. 코어 온도 9표본의 최대는 37°C였다. UART와 J1을 연결한 상태였다. DC만으로 동작한 증거는 8d700b8에 따로 보존했다.
- 20:29 KST. [첫 조회](power/pc/viewer.ps1.txt)는 원격 화면이 아직 열리기 전이었다. [연결 결과](power/pc/connection.ps1.txt)에서 해당 뷰어 1개와 127.0.0.1 터널 1개, 실행기 `desktop=True`를 확인했다. 기존 로그를 열어 둔 실행기는 Windows 최종 수정 시각이 늦게 반영될 수 있어 출력된 마지막 UTC 시각과 실제 소켓을 함께 확인했다. 카메라를 반복 시험하지 않았다.

```text
listen.py.txt 2325 7dfd5b0003800f2fb513251f571f565e30aac265d60f4dcbf6f4ff2284557301
idle.ps1.txt 2090 052df2ebd3e890a9b880dd922dd7d57463da0a6c327fd9d25478c67c6209bf49
shutdown.ps1.txt 3499 c167e8e5c8ddaa69f369d375968b7fb516bac8099b3ca52a9536055dc4d4db83
device.ps1.txt 264 f5758ab5d8bfc7c3ea1f7f59c4bf2c844afaea80d75ebad4d99f820090e8d93c
viewer.ps1.txt 525 f1bfe7146db2415f8632e6e02a73bb67b7b301710d9a8ba99cd4a117869bd8d2
connection.ps1.txt 1423 fc360e6d421ee7e0f12ed6bd8adb92c9ca32d6b75436adc31b89dc1d379ef352
```

# U-Boot가 준비된 E850-96에 Linux 설치

[WSL Ubuntu 이미지 만들기](../../docs/START_HERE_KO.md) → **신규 장비 설치** → [최초 등록과 원격 화면](REMOTE_KO.md)

**이 절차는 새 장비를 위한 것이다.** 기존 학생 장비의 설치 이력과 새 파일의 PC 검사를 바탕으로 작성했다. 이 새 이미지의 실물 설치와 복구는 미시험이다. 현재 정상 동작 중인 장비나 DVS로 전환한 장비에서 실행하지 않는다.

## 1. 쓰기 전에 확인할 사항

| 대상 | 진행 조건 |
| --- | --- |
| 전원과 센서 | 전원 경로를 모두 분리한 상태에서 OV5647 방향과 커넥터를 확인해 장착한다. 독립 DC, 냉각, 전원 이상 시 현장 대응과 복구 수단이 필요하다. |
| 기존 자료 | 같은 보드의 원래 GPT 양 끝, eMMC boot0·boot1, U-Boot 설정과 기존 부팅 파일, **전체 userdata** 및 장치 고유 자료를 외부에 백업하고 길이·해시와 복구 경로를 확인한다. 운영 중 쓰기가 있는 루트를 그대로 복사한 파일에 의존하지 않는다. |
| 복구 가능성 | 현재 U-Boot에서 자동 부팅을 중단할 수 있어야 한다. 장비의 원래 매체·파티션을 확인하고, 제조사 또는 관리자가 검증한 해당 장비용 복원 절차와 복구 입력이 없으면 쓰기를 보류한다. |
| 입력 | [조립 확인](../../docs/START_HERE_KO.md#3-이미지-한-번에-만들기)을 통과한 본인의 출력 폴더를 사용한다. 개인 보관용 Linux 3 GiB와 설치용 sparse 모두 전체 eMMC나 p24의 백업을 대신할 수 없다. |
| 권한 | 대상 장비와 자료 삭제 범위를 확인한 소유자의 허가가 필요하다. 물리 조작, 영구 환경 저장, 복구는 각각 실제 상태에 맞춰 진행한다. |

열 이상, I/O 오류, 반복적인 전원 흔들림, 드라이버 결함 또는 장치 불일치가 있으면 해당 동작을 중단한다. Linux에서 실험 중단 온도는 76°C 이상이다. 하드웨어 보호는 그대로 둔다. 전원 차단이나 RESET으로 쓰기 동작을 끊지 않는다.

## 2. 두 콘솔 구분하기

- **FTDI UART**는 보드 부팅 직후부터 U-Boot 프롬프트와 초기 커널 출력을 받는다. 기준 USB 식별자는 `0403:6001`이다. 전용 보드 UART 케이블을 사용한다.
- **J1 USB**는 U-Boot에서는 Fastboot, Linux에서는 ACM이다. Windows에서 두 모드의 BUSID나 COM 번호가 달라질 수 있다. FTDI에 보이는 초기 커널 로그만으로 Debian 로그인을 기대하지 않는다.
- [Microsoft의 WSL USB 연결](https://learn.microsoft.com/en-us/windows/wsl/connect-usb)에 따라 usbipd-win을 준비한다. 아래 예에서 BUSID와 장치 경로는 직접 확인한 값으로 바꾼다. 다른 셸에서 같은 포트를 동시에 열지 않는다.

**Windows PowerShell**에서 WSL Ubuntu 창을 열어 둔 상태로 FTDI를 확인한다.

```powershell
usbipd list
$uart = Read-Host "FTDI BUSID"
```

`Not shared`인 FTDI에 한해 관리자 Windows PowerShell에서 `usbipd bind --busid <확인한 BUSID>`를 한 번만 수행한다. 일반 Windows PowerShell에서 공유 상태가 `Shared`일 때 다음을 실행한다. 이미 `Attached`라면 해당 WSL의 장치를 확인한다.

```powershell
usbipd attach --wsl --busid $uart
```

**WSL Ubuntu**에서 FTDI 경로를 확인한다. 아래 셸에서 `uart`와 `out`을 계속 사용한다. `dialout` 권한이 없으면 `sudo usermod -aG dialout "$USER"` 적용 후 새 그룹으로 재로그인하고 확인한다. 장치를 전체 사용자에게 개방하지 않는다.

```bash
cd ~/e85096-linux-camera-bringup
out="$HOME/e850-build/e850-ov5647"
ls -l /dev/serial/by-id/ /dev/ttyUSB*
id
read -r -p 'FTDI ttyUSB 경로: ' uart
umask 077
logdir=$(mktemp -d "$HOME/e850-build/uart-XXXXXXXX")
minicom -o -D "$uart" -b 115200 -C "$logdir/boot.log"
```

Minicom은 115200, 8N1, 하드웨어·소프트웨어 흐름 제어 모두 꺼짐으로 설정한다. 수신 준비 후 보드를 기동해 자동 부팅 대기 중 일반 키로 중단한다. `=>`가 확인돼야 한다. 로그에 고유 식별자가 있을 수 있으므로 원문은 개인 보관한다.

## 3. 보드와 메모리 대조

**U-Boot Minicom**에서 한 줄씩 실행한다.

```text
version
bdinfo
mmc dev
mmc info
mmc part
printenv bootcmd bootargs e850_kernel e850_dtb e850_initrd e850_fdt fdt_high initrd_high bootdelay bootdev bootdevnum bootdevpart
help fastboot
help ext4load
help booti
help crc32
```

1. 기준은 [공식 E850-96 U-Boot](https://docs.u-boot.org/en/latest/board/samsung/e850-96.html) 2026.01 계열이다. `mmc0(part 0)`, `mmc@12100000`, 512 B 블록과 [GPT 전체 표](partitions.tsv)의 14개 사용 항목을 확인한다. 사용자 영역 p24 `userdata`는 LBA `0x88b010`부터 `0x747bfaf`까지 113,184,672섹터다. 새 보드의 고유 UUID 값은 별개다. 초기 보드에 프로젝트 환경변수가 없는 경우에는 원래 설정과 부재 상태를 기록한다.
2. `bdinfo`에서 첫 메모리 영역 `0x80000000–0xffffffff`와 LMB 예약 7개를 확인한다. 읽기 검증용 `0x88000000`부터 `0x1400000`바이트, 아래 부팅용 메모리, 각 시점의 U-Boot·예약 영역이 충돌하지 않아야 한다. 다른 배치면 보드별 검토가 먼저다.
3. 새 보드의 부팅·복구 경로가 확보되어 있고 해당 U-Boot가 eMMC 사용자 영역의 이름 `userdata`에 Fastboot 쓰기를 지원해야 한다. [설치 이력](../../docs/INSTALLATION_GATE_KO.md)의 과거 파일명, 장치 번호와 해시를 재사용하지 않는다.

## 4. 신규 장비의 userdata에 한 번 쓰기

**기존 userdata의 데이터가 소실된다.** GPT와 Android 부팅 파티션, boot0·boot1을 직접 기록하는 단계가 없다. 대상 3 GiB는 6,291,456섹터다. 파티션의 나머지 내용이 보존된다고 가정하지 않는다. 크기 확장과 초기화를 추가하지 않는다.

**U-Boot Minicom**에서 `fastboot usb 0`을 실행한다. [U-Boot Fastboot 문서](https://docs.u-boot.org/en/latest/android/fastboot.html)에 설명된 USB 전송 모드다. Windows PowerShell에서 `usbipd list`로 새 **J1 Fastboot** 장치를 대조한다. 필요하면 2절과 같은 방식으로 이 장치만 공유하고 WSL에 연결한다. FTDI는 유지한다.

**WSL Ubuntu**에서 새로 확인한 단일 대상의 시리얼만 입력한다. 목록에 없거나 권한 오류가 있으면 케이블 상태, 장치 모드, WSL 할당과 해당 장치의 udev 권한을 확인한다. 다른 장치로 대체하지 않는다.

```bash
fastboot devices
read -r -p '대상 Fastboot serial: ' serial
fastboot -s "$serial" getvar product
fastboot -s "$serial" getvar partition-size:userdata
fastboot -s "$serial" getvar max-download-size
```

이름·용량을 U-Boot 출력과 대조한다. 기준 userdata는 57,950,552,064 B다. 전송 버퍼는 기준 768 MiB이며 아래 명령은 호스트 분할 크기를 16 MiB로 제한한다. 조회를 지원하지 않으면 해당 U-Boot의 실제 설정과 파티션 대응을 먼저 확인한다. 대상을 확정한 뒤 **WSL Ubuntu에서 이 쓰기 명령만 한 번** 실행한다.

```bash
fastboot -s "$serial" -S 16M flash userdata "$out/e850-ov5647.simg"
```

모든 조각의 `Sending`, `Writing` 성공과 마지막 종료 코드 0을 확인한다. 실패·시간 초과·불명확한 응답이면 출력과 UART 원본을 보존하고 쓰기·자동 재시도·부팅을 멈춘다. `erase`, `-w`, GPT 변경, 장치 분리로 해결하지 않는다.

## 5. 기록한 바이트 확인

전송 종료가 확실할 때만 **U-Boot Minicom**에서 Ctrl+C로 Fastboot를 종료한다. `=>`를 확인하고 Minicom에서 Ctrl+A, Q로 모뎀 초기화 없이 나간다. FTDI가 다른 프로그램에서 열려 있으면 진행하지 않는다.

**WSL Ubuntu**의 로컬 터미널에서 실행한다.

```bash
python3 -I tools/debian-rootfs/e850-verify-installed-rootfs.py --image-dir "$out" --port "$uart" --at-uboot-prompt
```

[읽기 코드](../../tools/debian-rootfs/e850-verify-installed-rootfs.py)는 장치·RAM·GPT를 재확인하고 16 MiB씩 `mmc read`와 `crc32`를 수행한다. 기대 출력은 다음과 같다.

```text
ROOTFS READBACK CRC32: 192/192 PASS (3 GiB)
E850 OV5647 EXT4 DIRECTORY OK
INSTALLED ROOTFS READBACK: PASS (NOT BOOT TESTED)
```

`READBACK_LOG_DIR`의 개인 로그를 보존한다. 읽기나 CRC가 실패하면 해당 구간, 매체, 전원과 원본 파일을 대조한다. 통과 전에 Debian을 부팅하지 않는다. `--image-dir`만 사용한 결과는 PC 기준표이며 실제 읽기와 구분한다.

## 6. 읽기 전용 확인과 임시 부팅

**WSL Ubuntu**에서 별도 창으로 `cat "$out/u-boot-verify.txt"`를 확인하고 같은 FTDI에 `minicom -o -D "$uart" -b 115200 -C "$logdir/verify.log"`로 재접속한다. 새 창에는 경로 변수를 다시 지정한다.

**U-Boot Minicom**에서 `=>`를 확인한 뒤 생성된 `u-boot-verify.txt`의 `setenv` 행을 한 줄씩 입력한다. `printenv`로 3절의 변수를 다시 비교한다. `e850.storage=verify`가 한 번만 있어야 한다. 이 상태를 저장하지 않는다.

| 파일 | 기준 적재 주소 | 이번 PC 조립의 크기 |
| --- | --- | --- |
| `/boot/Image-r3` | `0x80000000` | 46,926,148 B |
| `/boot/e850-r3-tmu-trial/ov5647.dtb` | `0x8c000000` | 161,854 B |
| `/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz` | `0x8c300000` | 2,674,594 B |

`ext4load mmc 0:18`의 `18`은 16진수로 Linux p24다. `0:24`는 36번이다. [booti](https://docs.u-boot.org/en/latest/usage/cmd/booti.html)의 두 번째 인수는 initramfs 주소와 **해당 파일의 실제 길이**를 사용한다. 새 빌드의 `filesize`와 생성된 설정이 맞아야 한다.

**U-Boot Minicom**에서 `run bootcmd`를 입력한다. `E850_BOOT_LOAD_FAILED`가 나오면 저장·재시도하지 않고 이름, 길이, 주소를 확인한다. J1이 Linux ACM으로 바뀌면 Windows에서 현재 COM 포트를 확인하고 PuTTY의 Serial 모드 115200, 8N1, 흐름 제어 없음으로 열거나, 새 ACM 장치를 WSL에 연결해 해당 `/dev/ttyACM*`를 연다. 한 쪽에서만 사용한다.

**대상 Linux의 J1 복구 셸**은 물리적으로 통제된 환경에서만 사용한다. [초기 프로그램](initramfs/bin/stage1-storage.in)은 오류 때도 복구 셸을 열 수 있다. 다음을 확인한다.

```sh
/bin/busybox dmesg | /bin/busybox grep stage1-storage
/bin/busybox cat /proc/mounts
/bin/busybox cat /sys/block/mmcblk0/inflight
```

`READ-ONLY ROOT VERIFY PASS; no switch_root`와 p24 마운트 해제, 진행 중인 I/O 0, 저장소·열 관련 결함 부재가 모두 필요하다. 이 모드는 Debian에 진입하지 않는다. **검증 전용 RAM 상태에서만** 복구 콘솔과 재기동 조건을 모두 확인한 후 BusyBox의 `/bin/busybox sync`와 `/bin/busybox reboot -f`로 U-Boot에 돌아갈 수 있다. 쓰기 마운트, 장치 오류, 상태 불명, Debian 실행 중에는 이 방법을 사용하지 않는다.

U-Boot 자동 부팅을 중단하고 이번에는 **생성한 `u-boot-boot.txt`**의 전체 설정을 같은 방식으로 적용한다. `e850.storage=boot`와 [부팅 인자](platform/bootargs.txt)의 역할을 검토하고 `run bootcmd`로 임시 기동한다. 이때부터 ext4 쓰기가 가능하다. [첫 로그인·Wi-Fi·PC 등록](REMOTE_KO.md#1-처음-로그인하고-시각-확인)을 마친다.

## 7. 검증한 설정만 유지하기

정상 로그인과 관리자 복구 경로, 루트·플랫폼, 무선망과 PC 접속을 확인한 뒤 작업을 저장한다. 실제 장비의 환경 백업, 복구 가능성, UART 수신과 저장소 상태를 다시 확인한다. **대상 Debian 셸**에서 `sudo systemctl reboot`로 정상 재부팅해 UART에서 자동 부팅을 중단한다.

**U-Boot Minicom**에서 새 출력의 `u-boot-boot.txt`를 다시 입력하고 12개 변수와 나머지 환경의 변경 여부를 모두 대조한다. [환경 저장](https://docs.u-boot.org/en/latest/usage/cmd/env.html)은 RAM 전체 환경을 비휘발성 매체에 기록한다. 기준 U-Boot는 eMMC boot1의 64 KiB 두 슬롯을 사용한다. 설치된 U-Boot의 백엔드와 오프셋, 기존 정상 환경과 복구본을 검토한 경우에만 이 변경을 승인해 `env save`를 한 번 실행한다. `verify` 설정, 임시 다운로드 변수, 다른 장비 환경은 저장하지 않는다. 직접 boot1을 쓰거나 쓰기 보호를 해제하지 않는다.

저장 성공과 재조회 후 `run bootcmd`로 기동한다. 다음 정상 기동에서 환경이 실제로 유지되는지도 별도 확인한다. [HDMI 등록과 일상 운용](REMOTE_KO.md#5-카메라와-종료)은 이후 절차다.

## 문제가 생긴 경우

- **쓰기 전**에는 변경하지 않은 원래 부팅 경로로 복귀한다. RAM에만 입력한 값과 영구 저장한 값을 구분한다.
- **쓰기 중 또는 직후**에는 해당 userdata의 유효성을 가정하지 않는다. FTDI 상태를 유지하고 최초 실패 위치와 응답, 동일 장비의 전체 복구본을 대조한다. 원본을 써야 할 때는 장치별 승인된 복원 절차만 사용한다. 임의의 전체 디스크 복사 명령은 제공하지 않는다.
- **부팅 실패** 시 U-Boot로 들어갈 수 있으면 자동 부팅을 중단해 실제 경로와 크기를 확인한다. 같은 장비에서 데이터가 보존된 원래 부팅 경로가 확인될 때만 이전 환경을 RAM에서 시험한다. U-Boot에도 접근할 수 없으면 현장 복구가 필요하다. 영구 설정 저장이나 강제 재시도로 실패 원인을 덮지 않는다.

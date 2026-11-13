# E850-96 Windows 11 One-Command UART Launcher

Windows 11 + WSL2 Ubuntu 24.04 + usbipd-win + Minicom을 연결해 E850-96 UART 콘솔을 여는 호스트용 스크립트입니다.

## 검증 상태 (2026-11-13)

- **사용자 실보드 PASS:** 관리자 PowerShell의 e850 실행, WSL2 Ubuntu-24.04 구동, USB-UART(0403:6001) 검색 및 usbipd attach, /dev/ttyUSB0 인식, Minicom 2.9 실행, E850-96 U-Boot v2026.01 부팅 로그 수신.
- **Linux 부팅 FAIL/미도달:** U-Boot에서 LDFW /EFI/firmware/ldfw.bin을 찾지 못하고 EFI Boot Manager도 이미지를 찾지 못함.
- **센서 NOT TESTED:** OV5647 모듈은 물리적으로 연결했지만 I2C, CSIS, RAW10, HDMI 검증은 수행하지 않음.
- **v2.1 변경:** 사용자 실험에서 나타난 Minicom 'personal config line 8 is unparseable' 경고에 대응하여 설정 키를 'pu local_echo'에서 'pu localecho'로 수정. **v2.1 수정 후 재실행 검증은 아직 없음.**
- 스크립트는 U-Boot 명령을 자동 전송하거나 보드 전원을 켜지 않습니다. 실제 보드 전원은 사용자가 켭니다.

## 최초 설치

1. 저장소 페이지에서 **Code > Download ZIP**을 선택하거나 GitHub에서 Clone합니다.
2. 압축을 풀고 **tools/uart-oneclick/** 폴더로 이동합니다.
3. 해당 폴더 안의 **Install-E850-UART.cmd**를 더블클릭합니다.
4. Windows UAC 승인 요청이 나오면 승인합니다.
5. 설치기가 다음 파일을 C:\E850-UART에 복사하고 Windows **사용자 PATH**에 폴더를 추가합니다.
   - e850.cmd
   - Start-E850-UART.ps1
   - e850-uart-console.sh
   - README_KO.md
6. PowerShell을 완전히 닫고 새로운 **관리자 PowerShell**을 실행합니다.

기존 v2 설치 사용자도 새 소스 파일을 받은 다음 **Install-E850-UART.cmd**를 재실행하면 덮어쓸 수 있습니다.

## 매번 보드를 켜기 전에

1. **보드 전원을 끈 상태**로 기존 1.8 V USB-UART 연결을 준비합니다. GND-GND, 보드 TX-어댑터 RX, 보드 RX-어댑터 TX, VCC 미연결.
2. USB-UART 어댑터를 Windows에 연결합니다.
3. 관리자 PowerShell에서 다음 한 줄만 실행합니다.

~~~powershell
e850
~~~

4. 실행기가 WSL2를 켜고, Windows에서 usbipd list로 USB-UART BUSID를 찾고, 필요 시 bind한 다음 WSL2에 attach합니다.
5. WSL2에서 /dev/ttyUSB* 포트를 확인하고 Minicom을 115200 8N1, hardware/software flow control OFF로 실행합니다.
6. **Minicom 화면이 열리면 그때 직접 E850-96 전원 버튼을 누릅니다.** 부팅 로그가 보이면 U-Boot 프롬프트에서 필요한 실험 명령을 직접 입력합니다.
7. Minicom 종료는 Ctrl+A, 다음 X입니다.

e850 명령을 인식하지 못하면 새 PowerShell에서 다음 명령으로 실행해도 됩니다.

~~~powershell
& "C:\E850-UART\e850.cmd"
~~~

## 오류 처리

- WSL2/usbipd 없음, UART 후보 없음, USB attach 실패, /dev/ttyUSB* 없음, Minicom 없음 등의 경우 오류를 출력하고 다음 단계로 진행하지 않습니다.
- UART 후보가 여러 개면 선택을 요청합니다.
- Windows 관리자 권한은 설치와 최초 usbipd bind에 필요할 수 있습니다. Ubuntu UART 권한은 별개이며 sudo 비밀번호 입력이 필요할 수 있습니다.
- Minicom이 열려도 전원, 케이블, 실제 부팅, Linux/센서 동작이 성공했다는 뜻은 아닙니다.

## 로그 위치

- Windows 실행기 상태: C:\E850-UART\logs\launcher-YYYYMMDD-HHMMSS.txt
- WSL2 UART 원본: ~/soc-project/logs/uart/e850-uart-YYYYMMDD_HHMMSS.log

로그에는 보드 정보가 포함될 수 있습니다. **공개 전에는 개인식별정보와 장치 고유 정보, 펌웨어/시스템 내용이 포함되지 않았는지 확인하세요.**

## 안전 제한

- E850-96 보드/eMMC에 쓰지 않습니다. U-Boot 명령, flash, erase, env save, DTB 변경, 이미지 전송을 자동 실행하지 않습니다.
- 현재 설치된 수정 U-Boot를 LK로 복구하는 절차가 검증되지 않았으므로 기존 Android 가이드의 fastboot flash를 그대로 실행하지 마세요.
- Windows의 개인 사용자 PATH만 변경하며 System32는 변경하지 않습니다.
- 강의자료, 벤더 코드, 바이너리 펌웨어, Android/Debian 이미지 등 배포 권한이 확인되지 않은 파일은 이 저장소에 넣지 않습니다.

## 참고 링크

- Microsoft WSL USB: https://learn.microsoft.com/ko-kr/windows/wsl/connect-usb
- usbipd-win: https://github.com/dorssel/usbipd-win/wiki/WSL-support
- U-Boot 파티션 명령: https://docs.u-boot.org/en/latest/usage/cmd/part.html
- 프로젝트 전체 현재 상태: ../../docs/STATUS_20261113.md

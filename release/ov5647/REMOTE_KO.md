# 처음 등록하고 유선 Windows에서 원격 제어하기

[신규 장비 설치](INSTALL_KO.md)에서 Debian을 임시로 부팅한 뒤 사용하는 절차다. **기존에 등록된 장비에는 다시 적용하지 않는다.** 기존 실기에서 사용한 무선·원격 경로를 새 계정과 새 키로 만들도록 구성했다. 신규 이미지의 최초 등록 전체는 실기 미시험이다.

PC는 유선 인터넷을 사용해도 된다. 양쪽에 인터넷이 있어야 하고 동일 사용자의 Tailscale 사설망과 기관 정책에서 연결을 허용해야 한다. AP 격리, 계정 만료, 네트워크 차단을 자동으로 우회하지 않는다.

## 1. 처음 로그인하고 시각 확인

**대상 Linux 셸**은 J1 USB의 ACM 로그인 콘솔이다. FTDI는 부팅 관찰용으로 유지한다. Windows의 현재 COM 포트를 확인해 PuTTY Serial 115200, 8N1, 흐름 제어 없음으로 접속한다. 다른 장비의 COM 번호를 고정하지 않는다. WSL에 연결된 ACM이라면 WSL의 해당 포트만 사용한다.

조립 출력의 `first-login.txt`를 본인 화면에서만 열고 `e850`으로 로그인한다. 현재 암호를 다시 요구하면 이 초기 암호를 입력한 뒤 새 보드용 암호를 두 번 입력한다. 로그인 화면으로 돌아가면 새 암호로 다시 접속한다. root의 직접 로그인은 잠겨 있다. WSL, Wi-Fi, Windows, 보드 암호는 별개다. 비밀번호나 인증 URL을 기록하는 캡처는 끈다.

```bash
id
sudo -k id -u
uname -r
findmnt -no SOURCE,FSTYPE,OPTIONS /
cat /sys/fs/ext4/mmcblk0p24/errors_count
cat /sys/block/mmcblk0boot1/force_ro
cat /sys/devices/system/cpu/online
systemctl is-active e850-platform.service
systemctl --failed --no-pager
paste /sys/class/thermal/thermal_zone*/type
paste /sys/class/thermal/thermal_zone*/temp
date -u
```

- 사용자 `e850`의 `sudo` 결과는 `0`, 커널은 `5.10.157-debian-r3-g3b6b9ca51034-dirty`, 루트는 `/dev/mmcblk0p24 ext4`, 오류 수 `0`, 쓰기 보호 `1`, CPU `0-7`, 플랫폼 `active`가 기대값이다.
- 온도는 1/1000°C 단위다. LITTLE0·LITTLE1·G3D를 확인한다. 새 등록 도구는 세 영역 모두 활성, 5000 이상 76000 미만, 초기 대체값 10000 제외 및 에뮬레이션 해제를 검사한다. 76°C 이상이나 실제 이상 징후가 있으면 부하를 중단한다. 보호 기능을 바꾸지 않는다.
- `sudo journalctl -b -u e850-platform.service --no-pager`와 `sudo tail -n 60 /run/e850-platform-startup.log`로 실패 지점을 확인한다. 프로필이나 승인 파일을 기다리는 유닛과 실행 후 실패한 유닛을 구분한다.

신규 장비의 **대상 Linux 셸**에서 `e850`으로 로그인한 상태로 표시 변환기를 확인한다. `sudo`는 사용하지 않는다. 이 검사는 센서를 열지 않는다.

```bash
lib=/opt/e850-isp/e850-nv12.so
stat -c '%U %G %a %s %h' "$lib"
python3 -IB - "$lib" <<'PY'
import ctypes, os, sys
if os.geteuid() != 1000:
    raise SystemExit("Check e850 login")
ctypes.CDLL(sys.argv[1]).e850_nv12_rgb
print("DISPLAY_LIBRARY_OK")
PY
```

정상 출력은 `root root 644 69144 1`과 `DISPLAY_LIBRARY_OK`다. `Permission denied`가 발생하면 `id`와 `ls -ld /opt /opt/e850-isp`로 계정과 경로를 확인하고 이미지의 `build.json`과 조립 결과를 비교한다. 별도 권한 변경은 필요 없다. 촬영 서비스 전용 `isp.so`와 펌웨어는 0600으로 유지한다.

DC가 완전히 끊어지면 RTC가 과거로 돌아갈 수 있다. **WSL Ubuntu**에서 시각이 정확한지 확인하고 `date -u +%s`를 실행한다. **대상 Linux 셸**에서 실제 시각이 틀렸을 때만 다음을 실행한다. 인증서의 유효기간 검사에 필요하다.

```bash
read -r -p '현재 UTC epoch 초: ' utc
sudo date -u -s "@$utc"
date -u
sudo fake-hwclock save
systemctl is-enabled fake-hwclock.service
```

이전 시각을 하한으로 복원하는 기능이다. 장기간 전원을 분리했다면 첫 네트워크 인증 전에 다시 확인한다.

## 2. Wi-Fi와 보드의 Tailscale 등록

**대상 Linux 셸**에서 [최초 설정 프로그램](first-setup.py)을 실행한다. 이 대화형 도구는 WPA2-Enterprise, TTLS/PAP, CCMP, 2.4 GHz 채널 1–11용이다. 기관에서 시스템 CA와 이 조건을 지원하는지 먼저 확인한다.

```bash
sudo python3 -I /usr/local/sbin/e850-setup.py wifi
```

1. `SSID`에는 실제 Wi-Fi 이름을 쓴다.
2. 서버 도메인은 해당 기관이 안내한 RADIUS 인증서 도메인 접미사를 입력한다. 네트워크 이름이나 로그인 ID에서 추측하지 않는다.
3. `Wi-Fi identity`와 `Wi-Fi password`에는 본인에게 허가된 계정과 암호를 입력한다. 두 입력은 화면에 나타나지 않는다. 파일은 root 전용 0600이며 16진수 필드는 복원 가능하다. 원본 및 사설 백업을 보호한다.

`PROFILE_SAVED` 뒤 다음을 실행한다. 일반 가정용 PSK 또는 인증 방식이 다른 망에는 이 생성기를 사용하지 않는다. 관리자가 제공한 호환 `wpa_supplicant` 프로필과 CA 설정, `ctrl_interface=/run/wpa_supplicant`를 검토한 후 동일 경로 `/etc/wpa_supplicant/wpa_supplicant-wlan0.conf`와 소유자 root, 권한 0600을 지킨다. 다른 인증 방식은 별도 검증이 필요하다.

```bash
sudo systemctl start e850-wifi.service
sudo wpa_cli -i wlan0 status
ip -4 -brief address show wlan0
ip -4 route show default
```

처음에는 프로필이 없어 부팅 시 서비스가 건너뛰어진다. 시작 직후에는 인증과 DHCP가 진행 중일 수 있다. `wpa_state=COMPLETED`, IPv4 주소 및 `wlan0` 기본 경로를 확인한다. 문제가 있으면 `sudo journalctl -b -u e850-wifi -u wpa_supplicant@wlan0 -u systemd-networkd --no-pager`로 프로필, 시각, 인증서, PHY 시작, 임대 중 어디까지 진행됐는지 확인한다. SSID, 식별자와 IP는 공개하지 않는다.

```bash
sudo systemctl enable --now e850-tailscaled.service
sudo /opt/e850-remote/tailscale up --accept-dns=false --accept-routes=false --shields-up --hostname=e850-96 --timeout=6m
sudo /opt/e850-remote/tailscale status
```

보드가 출력한 일회성 로그인 링크를 PC 브라우저에서 직접 인증한다. [Tailscale CLI](https://tailscale.com/docs/reference/tailscale-cli)의 `--shields-up`을 유지한다. 아래 등록 도구가 제한 규칙을 설치하고 확인할 때까지 외부에서 보드로 들어오는 연결을 허용하지 않는다.

## 3. Windows PC 첫 등록

[Windows OpenSSH 클라이언트](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse), [Tailscale x64 1.106.6](https://pkgs.tailscale.com/stable/tailscale-setup-1.106.6-amd64.msi), [TigerVNC Viewer x64 1.16.2](https://sourceforge.net/projects/tigervnc/files/stable/1.16.2/)가 기준이다. 공식 배포처에서 MSI와 단독 실행 파일을 본인 Downloads에 내려받고 실행 전에 대조한다. 소프트웨어 배포 조건과 기관 정책도 확인한다.

**Windows PowerShell 5.1**에서 다음을 실행한다.

```powershell
$msi = "$env:USERPROFILE\Downloads\tailscale-setup-1.106.6-amd64.msi"
$viewer = "$env:USERPROFILE\Downloads\vncviewer64-1.16.2.exe"
Get-AuthenticodeSignature -FilePath $msi,$viewer | Select-Object Path,Status
Get-FileHash -Algorithm SHA256 -Path $msi,$viewer
Get-Command ssh.exe,ssh-keygen.exe,sftp.exe
```

두 서명은 `Valid`, MSI의 SHA-256은 `9b7bef47bc3b6eb717118fc591413321eb0737c59b801c5347ec71dd25cab38b`, Viewer는 `58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9`여야 한다. 다른 버전이면 검사값을 임의 변경하지 않는다. Tailscale이 설치되지 않은 PC에서 확인한 MSI로 설치한 뒤 본인 계정으로 새 PowerShell을 연다.

```powershell
$ts = "$env:ProgramFiles\Tailscale\tailscale.exe"
& $ts up --accept-routes=false --accept-dns=false --shields-up --hostname=e850-lab-pc --timeout=5m
& $ts status
```

기존 Tailscale 설정이 있는 PC에서는 기존 정책을 보존하고 상태부터 확인한다. 두 장치가 같은 Tailscale 사용자로 등록되어 온라인이어야 한다. 다른 사람의 계정으로 공유한 피어는 등록에 사용할 수 없다.

**WSL Ubuntu**의 조립 폴더에서 `explorer.exe .`로 열어 `Connect-PC.ps1`과 `Open-E850.ps1` **두 파일만** Windows 개인 작업 폴더에 복사한다. 이미지와 최초 암호는 복사할 필요가 없다. **Windows PowerShell 5.1**에서 그 폴더로 이동해 실행한다. 스크립트 실행 정책은 조직 기준을 지킨다.

```powershell
.\Connect-PC.ps1 -Step Prepare
```

[등록 코드](Connect-PC.ps1)는 서명과 해시를 확인하고 `%LOCALAPPDATA%\E850Remote`에 본인만 접근하는 키와 뷰어를 준비한다. 기존 폴더가 있으면 보존하고 중단한다. SSH 키 암호를 설정하는 편이 좋다. 자동 접속은 `BatchMode`이므로 미리 본인 Windows OpenSSH 에이전트에 잠금 해제된 키를 등록해야 한다. [Microsoft 키 관리 안내](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_keymanagement)에 따라 서비스가 꺼진 경우에만 조직에서 허용한 관리자 Windows PowerShell에서 `Set-Service -Name ssh-agent -StartupType Automatic`과 `Start-Service ssh-agent`를 실행한다. 키는 본인의 일반 Windows PowerShell에서 추가한다.

```powershell
$d = Join-Path $env:LOCALAPPDATA "E850Remote"
Get-Service ssh-agent
ssh-add "$d\e850_ed25519"
ssh-add -l
```

`Prepare`가 표시한 `PC_VPN`과 `ssh-ed25519`로 시작하는 **공개 키 한 줄**을 준비한다. `e850_ed25519.pub`만 사용한다. 확장자 없는 개인 키는 PC를 벗어나지 않는다.

## 4. 보드와 PC 서로 확인하기

**대상 Linux의 J1 콘솔**에서 실행한다. PC의 Tailscale IPv4와 공개 키를 순서대로 입력한다.

```bash
sudo python3 -I /usr/local/sbin/e850-setup.py pair
```

[접속 제어](../../tools/desktop/e850-access.py)가 등록한 PC의 TCP 2222만 사설망에서 허용한다. SSH는 보드의 Tailscale IPv4에 바인딩하고 공개 키로 일반 사용자 `e850`만 받는다. 터널 목적지는 `127.0.0.1:15990`으로 제한한다. 필터와 SSH 상태 확인 뒤에만 보드의 ShieldsUp을 해제한다. `BOARD_VPN`, `BOARD_HOST_KEY`와 SHA-256 지문을 **직접 연결한 콘솔**에서 확인한다.

**Windows PowerShell 5.1**에서 다음을 실행한다. `BOARD_VPN`에는 보드 주소, `BOARD_HOST_KEY`에는 표시된 Base64 부분만 입력한다.

```powershell
.\Connect-PC.ps1 -Step Pair
```

두 화면의 호스트 키 지문이 같은지 비교한다. 다르면 접속하지 않는다. 일치할 때만 **Windows PowerShell 5.1**에서 접속한다.

```powershell
$d = Join-Path $env:LOCALAPPDATA "E850Remote"
ssh.exe -F "$d\ssh_config" e850 "id -un && uname -r"
sftp.exe -F "$d\ssh_config" e850
```

`e850`과 커널 버전, `sftp>`가 나오면 `pwd`와 `ls`로 확인한 뒤 `bye`로 나간다. 첫 명령은 SSH 안에서 보드의 sudo 암호를 한 번 확인한다. PC 접속 비밀을 저장하지 않는다.

```powershell
& "$d\Open-E850.ps1" -VerifyAdmin
& "$d\Open-E850.ps1" -AutoConnect
```

첫 명령은 `E850_SSH_SUDO_UID_0`을 확인한 뒤 다음으로 진행한다. 두 번째는 연결 대기 상태를 유지하고 보드가 준비되면 뷰어를 연다. 전용 Windows 사용자 세션을 유지한다. 새 로그인부터 대기시키려면 실행 창의 `shell:startup`에서 해당 사용자용 바로 가기를 만들고 다음 형식을 사용한다. `<실제 폴더>`에는 PowerShell에서 출력한 `$d`의 절대경로를 쓴다.

```text
powershell.exe -NoProfile -WindowStyle Hidden -File "<실제 폴더>\Open-E850.ps1" -AutoConnect
```

이미 실행 중이면 중복 실행하지 않는다. 새 로그인 직후 에이전트·Tailscale·실행기까지 모두 복원되는지는 별도 확인이 필요하다. [실행기](../../tools/desktop/Open-E850.ps1)의 `connection-*.log`는 개인 폴더에 남는다. 뷰어를 X로 닫으면 즉시 다시 열리지 않는다. 자동 대기는 연결 부재를 세 번 확인한 뒤 다음 기동을 기다린다. 같은 부팅 중 다시 열려면 활성 뷰어·터널이 없는지 확인한 뒤 다른 PowerShell에서 `& "$d\Open-E850.ps1"`을 사용한다.

## 5. 카메라와 종료

**대상 Linux 셸**에서 서비스 상태와 바인딩을 확인한다. `systemctl is-active`는 각 행을 따로 읽는다.

```bash
systemctl is-active e850-desktop@e850 e850-xfce@e850 e850-isp@e850 e850-isp-icon@e850 e850-poweroff.socket e850-power-icon@e850
systemctl is-active e850-wifi e850-remote-dns e850-tailscaled e850-access
sudo ss -ltnp
```

- 기대 상태는 각 유닛 `active`, SSH는 사설망의 보드 IPv4 포트 2222, VNC는 루프백 포트 15990이다. 공유기 포트 포워딩이나 공용 VNC를 열지 않는다.
- Xfce에서 `OV5647 Camera`는 RAW10을 NumPy/LUT로 변환한다. `OV5647 ISP`는 카메라 ISP와 MCSC로 처리한다. 하나씩 열어 손이나 피사체의 **연속적인 움직임**과 정상 종료를 확인한다. 바탕화면이 열려도 카메라는 자동으로 시작하지 않는다. 창 X로 종료하고 센서가 해제된 뒤 다른 아이콘을 연다.
- Home과 File System은 Thunar로 연다. 원격 작업 공간은 `/run`에 있으므로 영구 보존할 파일은 `/home/e850` 또는 본인 PC에 저장한다.
- 임시 부팅에서 처음 등록한 경우 먼저 [정상 부팅 설정 유지](INSTALL_KO.md#7-검증한-설정만-유지하기)를 마친다. 일상 사용을 마칠 때는 촬영과 다른 작업을 닫고 바탕화면의 **Power Off**와 확인창을 누른다. SSH 관리자 셸에서는 `sudo systemctl poweroff`를 사용할 수 있다. 뷰어 X는 접속만 종료한다. 동작등 소등만으로 저장소 쓰기 완료를 판단하지 않는다.

### 선택 기능인 물리 HDMI

독립 원격 Xfce에는 HDMI가 필요하지 않다. 저장 환경과 실제 정상 기동 및 boot1 배치까지 확인한 보드에만 적용한다. **대상 Debian Bash 셸**에서 `cat /sys/block/mmcblk0boot1/force_ro`가 `1`인지 확인한 뒤 두 환경 슬롯을 읽기만 한다.

```bash
set -o pipefail
sudo dd if=/dev/mmcblk0boot1 bs=65536 count=2 iflag=fullblock status=none | sha256sum
```

읽기 성공을 확인하고, 검토한 해당 보드의 현재 환경 131,072 B의 SHA-256과 일치할 때만 `sudo python3 -I /usr/local/sbin/e850-setup.py hdmi`를 실행해 그 값을 입력한다. `HDMI_NEXT_BOOT`는 다음 기동 허가다. 실제 출력은 이후 연결한 모니터의 화면으로 구분한다. 기존 장비에서 영상 출력과 HPD 감지의 불일치가 있었다.

### 실패 범위 좁히기

| 증상 | 확인할 지점 |
| --- | --- |
| ACM 로그인 화면이 없음 | J1의 현재 장치 모드, 프로세스 점유, UDC `configured` 상태, UART에서 Debian 인계 성공 여부를 확인한다. FTDI와 J1을 바꾸어 입력하지 않는다. |
| IPv4는 있으나 원격이 열리지 않음 | 기본 경로와 임대 DNS, `e850-remote-dns`, Tailscale 사용자와 장치 승인, 필터, `e850-access` 순으로 확인한다. 두 장치의 IP를 공개하지 않는다. |
| 키 등록이 중간에 멈춤 | 기존 파일과 로컬 콘솔을 보존한다. SSH 키 지문, 입력한 공개 키와 실제 피어를 다시 대조한다. 등록 폴더 삭제, 키 검사 해제, 방화벽 해제로 해결하지 않는다. |
| 바탕화면만 보이거나 아이콘이 없음 | `sudo journalctl -b -u e850-isp@e850 -u e850-isp-icon@e850 -u e850-xfce@e850 --no-pager`로 호환성 검사와 X 세션을 구분한다. |
| 촬영 중단 | TMU 상태, 센서 오류, CAM 전환과 종료 후 해제 기록을 확인한다. 안전 중단을 무시해 재시작하거나 센서를 통전 중 교체하지 않는다. |

[실제 부팅·촬영 증거](../../docs/REPORT_EVIDENCE_KO.md) · [구성 및 데이터 흐름](../../docs/RELEASE_COMPOSITION_KO.md)

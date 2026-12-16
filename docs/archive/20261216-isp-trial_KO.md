# OV5647 수정본 한 번 부팅하기

[실제 분리 설치](20261216-isp-stage_KO.md) e8f5601 이후. 일반 사용자의 재현 명령과 구분하는 특정 보드 실행 기록이다. 기존 저장 경로와 복구용 USB 동기화 이미지는 보존한다. 호환 ISP 튜닝이 없는 상태에서는 영상 처리 개시를 금지한다.

- 원본 3개와 복구본 해시·바이트 일치, 저장 환경 131072 B 01b99e84…, 슬롯 (0,5),(65536,4). 첫 inspect.getsource는 동적 uart_gate 소스를 찾지 못했다. 기존 tmu_boot의 바인딩 확인과 실제 함수 참조를 사용했다.
- 준비 시 77개, 대기 작업·억제·실행 중 편집기 0, ttyGS0, 온도 41/40/39°C, eMMC ext4 오류 0, ACM configured. 실제 UART 송신 전이다.
- 로그 첫 시도는 RC1로 원인 미확정. 두 번째 시도는 이중 문자열 줄바꿈 오류로 미수집. 원문 문자열 수정 뒤 실제 /dev/kmsg에서 EPIPE 두 건이 발생했다. 단일 연속 구간 가정으로 중단했다. e850-isp-idle-e75l7xpv.kmsg 179434 B 1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0. 기존 0–2002, 389–2416 및 새 442,812,898–2688 세 구간을 대조해 중복 충돌·누락·기존 기동 검사 오류 0. 2688 레코드 SHA256 5e0299b48287db07ad4a22f48b5773f30ff03f84dae14de2530ab30eb3ed275e. 이후 오류나 누락 시 재부팅 금지.
- 첫 창의 이전 해시 및 현행 소스 링크. [보드 기동 전제](../../tools/boot-stabilization/e850-isp-trial-reboot.py) 865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6, [인증 창](../../tools/boot-stabilization/Start-E850IspTrial.ps1) f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2. 이 파일만으로 실행하지 않는다. UART 수신 중의 유효 시간, 사용자 로컬 입력과 실제 sudo 인증이 모두 필요하다.

## 이번 부팅의 결과와 복구 경계

2026-12-16 KST, e8f5601의 분리 설치 후 **승인된 정상 재부팅 1회 사용 완료**. 저장된 커널·DT·initramfs와 U-Boot 환경은 그대로다. FTDI에서 Image-r3, 시험 DT, 시험 initramfs의 CRC와 FDT를 대조했다. 이번 RAM 명령의 initramfs 길이는 0x2a3f7e이며 저장본 0x2a2f38이나 이전 ACM 시험본 0x2a3bed와 혼용하지 않는다. 아래 실행 기록은 시험 이력이다. 기존 부팅 식별자와 기한을 재사용하지 않는다.

1. 첫 번째 창에서 sudo 세션이 열리고 닫혔다. 두 번째는 사용자 관측 `TRIAL_STOP 86.46.43.4 other session`과 SSH_RC=84가 일치했다. 당시 who 원문은 없어서 정확한 터미널 번호는 미확정이다. 수정 후에는 상위 sudo의 제어 터미널, 현재 tty와 ttyGS0를 구분했다. 세 번째 창에서만 실제 재부팅했다. SSH_RC=-1 이후 FTDI 재시작 표식 1회와 새 부팅 해시로 판정했다.
2. stage1-storage에서 시험 유닛을 선택했다. 커널 순번 1215 선택 → 1666 전면 단일 모듈 → 1910 코어 → 1937 센서 → 1955 OV5647 결합. 새 부팅에서 기존 vendor DT -22 재현 0, deferred 0. WSL에서 각 모듈에 `aarch64-linux-gnu-objcopy -O binary -j .note.gnu.build-id "$f" /dev/stdout | sha256sum`을 적용해 실행 중인 /sys/module 하위 note와 비교했다. fimc_is a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2, is_cis_ov5647 60b3b224f45bf01a852db705fb538841bfa6db9b840e8c07ab0393db1c739eac 일치.
3. USB 동기화 908 → 유휴 909 → ACM 결합 914, EP0 오류·재시도 0. COM12 configured high-speed 및 관리자 명령 응답. 새 SSH가 시간 초과였을 때 이 경로로 Wi-Fi를 복구했다. Windows PATH에서 tailscale.exe를 찾지 못했던 조회의 board=0은 증거에서 제외했다. 검증된 실행기는 Program Files의 절대 경로를 쓴다.
4. 무선 모듈 전 최고 51°C, PHY 직후 LITTLE0 56°C로 최초 서비스 중단. 냉각 후 wlan0 flags=0x1003 및 미연결, 저장 프로필의 권한·주파수·기존 로그 중첩을 검증하고 인증부터 시작했다. EAP와 DHCP 후 e850-access가 e850-remote-dns → e850-tailscaled를 요구한다. 인증된 PC SSH와 Xfce VNC 터널 복구. 최초 e850-wifi.service 실패 상태를 지우지 않았다.
5. [PHY 준비 여유](../../tools/functional-acceptance/wlan-boot/phy-margin.patch)는 기존 [온도 기록](20261216-wlan-thermal_KO.md) 후 적용한다. 기존 HDMI 준비 기준을 참고해 부하 투입 전 44°C 이하 3회 연속, 간격 1초, 최대 30초를 선정했다. 실제 기록의 5°C 상승에 여유를 둔 시작 조건이다. 55°C 중단과 TMU는 유지한다. 실제 유휴 측정으로 대기 함수가 반환했고 파일 교체를 확인했다. 다음 부팅의 PHY 가동과 자동 인증은 미검증이다. 복구 시 /usr/local/libexec/e850-wlan-boot.py.before-phy-30854ca3aada의 ae18863c…를 대조하고 코드의 replace_worker와 같은 원자적 교체 절차를 사용한다. 실행 중인 무선 모듈을 재적재하지 않는다.
6. 기존 HDMI 서비스는 시험용 e850-platform.service 식별 불일치로 브리지 접근 전 중단했다. [전용 검사](../../tools/boot-stabilization/isp-hdmi-profile.patch)는 원본 구성품, 9개 시험 파일과 실제 마운트 inode·명령을 대조한다. /run/systemd/system/e850-hdmi-init.service.d/50-isp-trial.conf가 이번에만 /run/e850-isp-service-30854ca3aada/hdmi.py를 선택한다. 칩 ID 18/178, 115회 쓰기를 포함한 123회 접근, mode bit 1, HPD false. 재시도 금지. 저장된 HDMI 서비스는 유지한다.
7. 비관리자 SSH에서 VIDIOC_QUERYCAP 측정값은 video130 i0s·video110 30s가 0x84202002/0x04202002, video170 m0p가 0x84201001/0x04201001이었다. 센서 ID 219, DT mode1 30은 설정값이다. DDK·RTA·OV5647 튜닝과 라이선스 및 보정 조건이 갖춰질 때까지 EOS를 보내지 않는다. 실제 ISP 처리와 영상은 미검증이다.

### 원본 및 코드 식별

개인 WSL 증거 폴더에 e850-isp-start-zlw11nkw.kmsg 157785 B 5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3, e850-isp-live-9f4a3u_k.kmsg 172288 B bc3d436246a77cce946203ba4ec644dd72335b0b299309a169398f9c37cab5d3 보존. 두 구간을 결합해 0–2382 연속 확인. ChatGPT Library 미연결. 공개 저장소에는 비식별 결과와 실행 코드만 기록했다.

| 최종 파일 | SHA256 |
|---|---|
| e850-isp-trial-reboot.py | 3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913 |
| Start-E850IspTrial.ps1 | 4fb16b368f80785eb1cf6ad0081a220fc13034f4e55d89c369c10375d6d8f58f |
| phy-margin.patch | d9d0a8dae576657a1f26d6c7f6845de15f7f260862ec993aec8b74e312ea0fc4 |
| Wi-Fi 적용본 15073 B | 6fb25c8e783298d4924f125cf061f8706476b606540fb116f21ea3180d3afdd5 |
| isp-hdmi-profile.patch | 9a65e48cc9a7957a511ce370837547eacbc0913c0daa211ff35f3bdcfad00f9d |
| HDMI 시험본 27694 B | 8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5 |

### 기존 WSL 제어기 조회와 동적 참조 한계

WSL Ubuntu · SHA256 `32b62699b7058a7e7e2196b0e525ad6a9b95a55a44820fbbf4f0046ab5e349d1`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
ctl.uart_guard(a,as_root=True)
ns['acm_payload'](candidate)
print(inspect.getsource(b.wait_reboot)[:2100])
print(inspect.getsource(a.check_crc)[:550])
print(inspect.getsource(m.uart_gate)[:770])
print(inspect.getsource(m.kernel_end)[:440])
print('env',hashlib.sha256(env).hexdigest(),len(env))
PY
```

### 실제 바인딩과 환경 원본

WSL Ubuntu · SHA256 `3703fce355e502c843a0a6ad7c69bb24b384a2268ff3cb076de382bbd7f04cc5`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
print('ENV',hashlib.sha256(env).hexdigest(),promote.env_check(env,saved,new))
print('UART',m.uart_gate.__code__.co_names,m.kernel_end.__code__.co_names)
ctl.uart_guard(a,as_root=True)
ns['acm_payload'](candidate)
print('READY')
PY
```

### 기동 직전 상태

WSL Ubuntu · SHA256 `5c202ba5f8ad30cc2a519b56797953ec103122b88c949fc9505e19bc070d049e`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""set -e
echo SYSTEM=$(systemctl is-system-running)
echo JOBS=$(systemctl list-jobs --no-legend --no-pager|wc -l)
echo INHIBIT=$(systemd-inhibit --list --no-legend --no-pager|wc -l)
echo BUSY=$(ps -eo comm= | grep -Ex 'mousepad|nano|vi|vim|emacs|gedit|code|firefox|chromium|libreoffice|make|apt|apt-get|dpkg|rsync|scp|sftp-server|dd|mkfs.ext4|fsck'|wc -l)
echo TTY=$(who|awk '{print $2}')
echo MODULES=$(wc -l </proc/modules)
echo TEMP=$(cat /sys/class/thermal/thermal_zone*/temp)
echo ROOT=$(findmnt -no SOURCE /)
echo KMSG_SIZE=$(stat -c %s /run/e850-platform-startup.kmsg)
echo ACTIVITY=$(systemctl is-active e850-platform e850-access e850-wifi e850-xfce@e850)
echo ACM=$(cat /sys/class/udc/13600000.dwc3/state)
echo CORE=$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status)
echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count)
echo KINFO=$(test -L /sys/bus/platform/devices/debug-kinfo/driver && echo ok)
echo LINK=$(readlink -f /etc/systemd/system/multi-user.target.wants/e850-platform.service)
echo AUTH=$(stat -c %a /opt/e850-isp-4225e64c)
""").decode())
PY
```

### 첫 로그 수집 중단

WSL Ubuntu · SHA256 `48cad8684b0fe4b0fab9f6eb0ce708a6616a7f6c244f009e71724b5a29d33905`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
import re
raw=ssh(gate+"""timeout 8 python3 -I - <<'END'
import sys,os
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(fd,0,0)
for i in range(16000):
 try:b=os.read(fd,65536)
 except BlockingIOError:break
 sys.stdout.buffer.write(b)
else:raise RuntimeError()
END""")
assert 0<len(raw)<2097152
root=P.home()/'.local/share/e850-evidence'
old=(root/'e850-reset-start-0i1a9fs6.kmsg').read_bytes()
plan=json.loads((root/'e850-isp-current-73jfogef/startup-plan.json').read_bytes())
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
seq=[int(x.split(b',',2)[1]) for x in rows]
print('KMSG',seq[0],seq[-1],'overlap',rows[0] in old)
with tempfile.NamedTemporaryFile(dir=root,prefix='e850-isp-idle-',suffix='.kmsg',delete=False) as f:
 f.write(raw);print(P(f.name).name,len(raw),sha(raw))
assert raw==b''.join(rows) and seq==list(range(seq[0],seq[-1]+1))
for n,row in zip(seq,rows):
 msg=row.split(b';',1)[1].splitlines()[0].decode(errors='replace')
 if re.search(plan['fault'],msg,re.I) and not re.search(plan['benign'],msg):print('FAULT',n)
PY
```

### 중첩 명령 오류

WSL Ubuntu · SHA256 `8abd5820387867aba7ac03480c5cb66df7b07f6a18a0209de1da7405a27e6082`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),r.stderr.splitlines()[-1][:100]))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
import re
raw=ssh(gate+"""timeout 8 python3 -I - <<'END'
import sys,os
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(fd,0,0)
for i in range(16000):
 try:b=os.read(fd,65536)
 except BlockingIOError:break
 except BrokenPipeError:
  sys.stdout.buffer.write(b'!EPIPE\n');continue
 sys.stdout.buffer.write(b)
else:raise RuntimeError()
END""")
print('EPIPE',raw.count(b'!EPIPE'))
assert 0<len(raw)<2097152
root=P.home()/'.local/share/e850-evidence'
old=(root/'e850-reset-start-0i1a9fs6.kmsg').read_bytes()
plan=json.loads((root/'e850-isp-current-73jfogef/startup-plan.json').read_bytes())
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
seq=[int(x.split(b',',2)[1]) for x in rows]
print('KMSG',seq[0],seq[-1],'overlap',rows[0] in old)
with tempfile.NamedTemporaryFile(dir=root,prefix='e850-isp-idle-',suffix='.kmsg',delete=False) as f:
 f.write(raw);print(P(f.name).name,len(raw),sha(raw))
assert raw.lstrip(b'!EPIPE\n')==b''.join(rows) and seq==list(range(seq[0],seq[-1]+1))
for n,row in zip(seq,rows):
 msg=row.split(b';',1)[1].splitlines()[0].decode(errors='replace')
 if re.search(plan['fault'],msg,re.I) and not re.search(plan['benign'],msg):print('FAULT',n)
PY
```

### 원문 보존과 구간 판정 중단

WSL Ubuntu · SHA256 `55384ad67cfabb1783e7c4df0f8fe47c15915e07c5323e338573911c1074a45a`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),r.stderr.splitlines()[-1][:100]))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
import re
raw=ssh(gate+r"""timeout 8 python3 -I - <<'END'
import sys,os
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(fd,0,0)
for i in range(16000):
 try:b=os.read(fd,65536)
 except BlockingIOError:break
 except BrokenPipeError:
  sys.stdout.buffer.write(b'!EPIPE\n');continue
 sys.stdout.buffer.write(b)
else:raise RuntimeError()
END""")
print('EPIPE',raw.count(b'!EPIPE'))
assert 0<len(raw)<2097152
root=P.home()/'.local/share/e850-evidence'
old=(root/'e850-reset-start-0i1a9fs6.kmsg').read_bytes()
plan=json.loads((root/'e850-isp-current-73jfogef/startup-plan.json').read_bytes())
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
seq=[int(x.split(b',',2)[1]) for x in rows]
print('KMSG',seq[0],seq[-1],'overlap',rows[0] in old)
with tempfile.NamedTemporaryFile(dir=root,prefix='e850-isp-idle-',suffix='.kmsg',delete=False) as f:
 f.write(raw);print(P(f.name).name,len(raw),sha(raw))
assert raw.removeprefix(b'!EPIPE\n')==b''.join(rows) and seq==list(range(seq[0],seq[-1]+1))
for n,row in zip(seq,rows):
 msg=row.split(b';',1)[1].splitlines()[0].decode(errors='replace')
 if re.search(plan['fault'],msg,re.I) and not re.search(plan['benign'],msg):print('FAULT',n)
PY
```

### 원본 대조

WSL Ubuntu · SHA256 `bc1146f6289853de4e36025b83859696c5de8d55f912c3112d897b3063267c9e`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence'
plan=json.loads((d/'e850-isp-current-73jfogef/startup-plan.json').read_bytes())
allrows={};clash=[];fault=[]
for n in ('e850-reset-start-0i1a9fs6','e850-reset-live-esrkuvgg','e850-isp-idle-e75l7xpv'):
 b=(d/(n+'.kmsg')).read_bytes()
 print(n,len(b),hashlib.sha256(b).hexdigest())
 for chunk in b.split(b'!EPIPE\n'):
  if not chunk: continue
  rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',chunk)[1:]
  assert chunk==b''.join(rows)
  seq=[int(x.split(b',',2)[1]) for x in rows]
  print('block',seq[0],seq[-1],len(seq),'continuous',len(seq)==seq[-1]+1-seq[0])
  for i,x in zip(seq,rows):
   if i in allrows and x!=allrows[i]:clash.append(i)
   allrows[i]=x
   msg=x.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace')
   if re.search(plan['fault'],msg,re.I) and not re.search(plan['benign'],msg):fault.append(i)
print('clash',clash[:12],'gaps',sorted(set(range(max(allrows)+1))-set(allrows))[:10],'faults',fault[:18])
print('tail',[(x,y.split(b';',1)[-1][:51]) for x,y in sorted(allrows.items())[-4:]])
PY
```

### 전송 전 진입점과 원본 일치

WSL Ubuntu · SHA256 `3f081f380560a67b87cf86645129fede549015946179f1defdcd2f4d96c0d56e`

```bash
python3 -I - upload <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
import sys
f=P('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert sha(f.read_bytes())=='f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'
b=f.with_name('e850-isp-trial-reboot.py').read_bytes()
assert sha(b)=='865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6'
compile(b,'stage','exec')
win=s.check_output(['wslpath','-w',f],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['powershell.exe','-NoProfile','-NonInteractive','-File',win,'-CheckOnly']
r=s.run(cmd,timeout=15,capture_output=True)
if r.returncode:print(r.stderr.decode('cp949',errors='replace')[:280]);sys.exit(1)
assert r.stdout.strip()==b'TRIAL_LAUNCHER_CHECK'
print('TRIAL_LAUNCHER_CHECK',flush=True)
tmp='/dev/shm/e850-isp-064c312a5d5fbae2ca'
if sys.argv[1]=='upload':
 out=ssh(gate+'test -d /opt/e850-isp-4225e64c; cd '+tmp+'; test "$(stat -c %u:%a .)" = 1000:700; umask 077; set -C; cat > trial.py; sha256sum trial.py',b)
 assert out.split()==[sha(b).encode(),b'trial.py']
 print('SOURCE_HASH_OK',flush=True)
PY
```

### 부팅 분기의 선택 오류

WSL Ubuntu · SHA256 `7357b9bc9ac5b1ece0b7818fda0b67df8adf27c62e81b3ef75f55e8b25d22a72`

```bash
python3 -I - <<'PY'
import types,inspect,runpy,hashlib,re
from pathlib import Path as P
p=P('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ns=runpy.run_path(str(p))
def scoped(source):
 def once(old,new):
  nonlocal source
  assert source.count(old)==1,old
  source=source.replace(old,new)
 once('def i2c_loaded(', 'def front_loaded(')
 once('    for addr,name,n,crc in files:',"""    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2768766,'1c3f3b8f'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-isp-4225e64c/'+name")
 once("return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","return 'booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
S=types.SimpleNamespace
rr=S(ARGS='args',FDT_ENV='fdt',BOOT_FILES=((0x80000000,'Image-r3',46926148,'7ab0f2cf'),(0x8c000000,'ov5647.dtb',161412,'65522f5b'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'1eb20199')),exact_marker=lambda text,ok,bad:guard(ok in text and bad not in text))
def guard(ok):
 if not ok:raise RuntimeError('fixture')
def run(fault):
 done=[]
 expected=[('80000000','/boot/Image-r3',46926148,'7ab0f2cf'),('8c000000','/opt/e850-isp-4225e64c/ov5647.dtb',161412,'3f1fc887'),('8c300000','/opt/e850-isp-4225e64c/initramfs.cpio.gz',2768766,'1c3f3b8f')]
 def cmd(fd,s,*args):
  i=len(done);done.append(s)
  assert len(s)<=150 and 'saveenv' not in s and 'reset' not in s and 'write' not in s
  if i==fault:return 'Z_BAD'
  if i<6:
   a,f,n,h=expected[i//2]
   if i%2:
    assert s=='crc32 '+a+' '+hex(n)[2:]
    return h
   assert s=='ext4load mmc 0:18 '+a+' '+f
   return str(n)+' bytes read'
  if 'fdt print /cpus' in s:
   j=int(re.search(r'@(\d+)',s)[1]);return 'reg = <0x00000000 0x%08x>'%[0,1,2,3,256,257,258,259][j]
  if s=='fdt header':return 'HDR'
  return 'Z_OK'
 a=S(command=cmd,check_crc=lambda t,addr,n,h:guard(t==h),verify_header=lambda t:guard(t=='HDR'),note=lambda s:None)
 try:
  out=g['front_loaded'](a,0,rr,S(configure_extended_args=lambda *a:None),None,dict(e850_fdt='fdt',bootargs='args',fdt_high='0x90000000',initrd_high='0x90000000'),pair='ports',lan_supply=True)
 except RuntimeError:
  assert fault is not None and len(done)==fault+1
  return
 assert fault==None and out=='booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'
 return len(done)
n=run(None)
for i in range(n):run(i)
print('UART cases',n+1)
PY
```

### 대상 분기와 오류 응답 모의

WSL Ubuntu · SHA256 `0505832418bd858e97085f81f2fc63e87f470a4e91b6c19f3ba7f51bce7af087`

```bash
python3 -I - <<'PY'
import types,inspect,runpy,hashlib,re
from pathlib import Path as P
p=P('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ns=runpy.run_path(str(p))
def scoped(source):
 def once(old,new):
  nonlocal source
  assert source.count(old)==1,old
  source=source.replace(old,new)
 once('def i2c_loaded(', 'def front_loaded(')
 once('    for addr,name,n,crc in files:',"""    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2768766,'1c3f3b8f'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-isp-4225e64c/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
S=types.SimpleNamespace
rr=S(ARGS='args',FDT_ENV='fdt',BOOT_FILES=((0x80000000,'Image-r3',46926148,'7ab0f2cf'),(0x8c000000,'ov5647.dtb',161412,'65522f5b'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'1eb20199')),exact_marker=lambda text,ok,bad:guard(ok in text and bad not in text))
def guard(ok):
 if not ok:raise RuntimeError('fixture')
def run(fault):
 done=[]
 expected=[('80000000','/boot/Image-r3',46926148,'7ab0f2cf'),('8c000000','/opt/e850-isp-4225e64c/ov5647.dtb',161412,'3f1fc887'),('8c300000','/opt/e850-isp-4225e64c/initramfs.cpio.gz',2768766,'1c3f3b8f')]
 def cmd(fd,s,*args):
  i=len(done);done.append(s)
  assert len(s)<=150 and 'saveenv' not in s and 'reset' not in s and 'write' not in s
  if i==fault:return 'Z_BAD'
  if i<6:
   a,f,n,h=expected[i//2]
   if i%2:
    assert s=='crc32 '+a+' '+hex(n)[2:]
    return h
   assert s=='ext4load mmc 0:18 '+a+' '+f
   return str(n)+' bytes read'
  if 'fdt print /cpus' in s:
   j=int(re.search(r'@(\d+)',s)[1]);return 'reg = <0x00000000 0x%08x>'%[0,1,2,3,256,257,258,259][j]
  if s=='fdt header':return 'HDR'
  return 'Z_OK'
 a=S(command=cmd,check_crc=lambda t,addr,n,h:guard(t==h),verify_header=lambda t:guard(t=='HDR'),note=lambda s:None)
 try:
  out=g['front_loaded'](a,0,rr,S(configure_extended_args=lambda *a:None),None,dict(e850_fdt='fdt',bootargs='args',fdt_high='0x90000000',initrd_high='0x90000000'),pair='ports',lan_supply=True)
 except RuntimeError:
  assert fault is not None and len(done)==fault+1
  return
 assert fault==None and out=='booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'
 return len(done)
n=run(None)
for i in range(n):run(i)
print('UART cases',n+1)
PY
```

### 이전 실측 레코드와 만료 시간

WSL Ubuntu · SHA256 `aa1db036a901fdae99903a2c424a7a2221e7b917f827ae536dea90125b8f7969`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import re,hashlib
s=P('tools/boot-stabilization/e850-isp-trial-reboot.py').read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6'
g={'__name__':'dry'}
exec(s,g)
try:g['main'](-1)
except RuntimeError as e:assert str(e)=='expired'
else:raise AssertionError('time gate')
d=P.home()/'.local/share/e850-evidence'
raw=(d/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
chunks=[v for v in raw.split(b'!EPIPE\n') if v]
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',chunks[-1])[1:]
assert len(rows)==1791 and rows[-1].split(b',')[1]==b'2688' and hashlib.sha256(rows[-1]).hexdigest() in s
assert hashlib.sha256(rows[-1][:-1]).hexdigest() not in s
assert hashlib.sha256((d/'e850-reset-start-0i1a9fs6.kmsg').read_bytes()).hexdigest() in s
print('boot anchor and expiry OK')
PY
```

### UART 선점과 시험용 서비스 선택

WSL Ubuntu · SHA256 `de5e8d33fe2d8cf2ba73bb930c58965987f5f61bf059890018022b34b24a0db6`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
import subprocess as sp,time
def scoped(source):
 def once(old,new):
  nonlocal source
  assert source.count(old)==1,old
  source=source.replace(old,new)
 once('def i2c_loaded(', 'def front_loaded(')
 once('    for addr,name,n,crc in files:',"""    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2768766,'1c3f3b8f'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-isp-4225e64c/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
exec(f.once(inspect.getsource(ns['acm_window']),'a.read_uart(fd,90,','a.read_uart(fd,195,'),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert ns['sha'](st.read_bytes())=='f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'
assert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6'
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-boot-'))
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a; test -d /opt/e850-isp-4225e64c; cd /dev/shm/e850-isp-064c312a5d5fbae2ca; sha256sum trial.py stage.py|cut -c1-64; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert out[:2]==['865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6','48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'] and len(out)==3
 limit=int(out[2])+120
 job=r"""
$ErrorActionPreference="Stop"
$f='__WIN__'
if((Get-FileHash -LiteralPath $f).Hash -ne 'f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'){throw 'source'}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'),"-Deadline","__LIMIT__")
"OPEN"
"""
 r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',job.replace('__WIN__',win).replace('__LIMIT__',str(limit))],capture_output=True,timeout=15)
 assert not r.returncode and not r.stderr and r.stdout.strip()==b'OPEN'
 signal('TRIAL_WINDOW_OPEN_CAMERA_ONLY')
 g['acm_window'](a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and g['acm_window'] is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)
PY
```

### Windows 창과 경로 확인

WSL Ubuntu · SHA256 `23282ca020d0c8062a91818b5e93d30cb5bd6f23d571ffab0e0ebe2c5598f2ce`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
import subprocess as sp
from pathlib import Path
win=sp.check_output(['wslpath','-w',Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()],text=True).strip()
ps=r'''
$ErrorActionPreference='Stop'
Get-Process powershell -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowTitle -like '*E850 ISP*'} | Select-Object Id,MainWindowTitle
$f='__WIN__'
"EXISTS="+(Test-Path -LiteralPath $f)
if(Test-Path -LiteralPath $f) {(Get-FileHash -LiteralPath $f).Hash}
"OPEN"
'''
r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps.replace('__WIN__',win)],capture_output=True,timeout=15)
print('ps',r.returncode,r.stdout[:280],r.stderr.decode('cp949',errors='replace')[:170])
PY
```

### FTDI 환경에서 자식 창 재현

WSL Ubuntu · SHA256 `6191adf30954049835404059823505adf0970682324917daa4c0a3119796ac0a`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
import subprocess as sp
from pathlib import Path
win=sp.check_output(['wslpath','-w',Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()],text=True).strip()
job=r"""
$ErrorActionPreference="Stop"
$f='__WIN__'
if((Get-FileHash -LiteralPath $f).Hash -ne 'f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'){throw 'source'}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'),"-CheckOnly")
"OPEN";$x.WaitForExit();echo $x.ExitCode
"""
r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',job.replace('__WIN__',win)],capture_output=True,timeout=15)
print('ps',r.returncode,r.stdout[:180],r.stderr.decode('cp949',errors='replace')[:220])
PY
```

### 인수 표기와 실행 환경 대조

WSL Ubuntu · SHA256 `cb5088b2aa047dd851206eda93644c48347b6bce7e0e7ea8d3a4da5b503a297c`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
import subprocess as sp
from pathlib import Path
win=sp.check_output(['wslpath','-w',Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()],text=True).strip()
job=r"""
$ErrorActionPreference="Stop"
$f='__WIN__'
if((Get-FileHash -LiteralPath $f).Hash -ne 'f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'){throw 'source'}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @('-NoProfile','-File',([char]34 + $f + [char]34),"-CheckOnly")
"OPEN";$x.WaitForExit();echo $x.ExitCode
"""
r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',job.replace('__WIN__',win)],capture_output=True,timeout=15)
print('ps',r.returncode,r.stdout[:180],r.stderr.decode('cp949',errors='replace')[:220])
PY
```

### 일반 WSL에서 자식 창 성공

WSL Ubuntu · SHA256 `a39988142af59390200497911f64e7a877b353cac3da4015b219beae05623e5c`

```bash
python3 -I - <<'PY'
import subprocess as sp
from pathlib import Path
win=sp.check_output(['wslpath','-w',Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()],text=True).strip()
job=r"""
$ErrorActionPreference="Stop"
$f='__WIN__'
if((Get-FileHash -LiteralPath $f).Hash -ne 'f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'){throw 'source'}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'),"-CheckOnly")
"OPEN";$x.WaitForExit();echo $x.ExitCode
"""
r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',job.replace('__WIN__',win)],capture_output=True,timeout=15)
print('ps',r.returncode,r.stdout[:180],r.stderr.decode('cp949',errors='replace')[:220])
PY
```

### 일반 WSL이 창을 열고 FTDI가 수신

WSL Ubuntu · SHA256 `5ad2c2ad78c4d132046937cf6e17c75690bbe5a715cdf058ae20655bc13aed32`

```bash
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
import subprocess as sp,time
def scoped(source):
 def once(old,new):
  nonlocal source
  assert source.count(old)==1,old
  source=source.replace(old,new)
 once('def i2c_loaded(', 'def front_loaded(')
 once('    for addr,name,n,crc in files:',"""    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2768766,'1c3f3b8f'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-isp-4225e64c/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
exec(f.once(inspect.getsource(ns['acm_window']),'a.read_uart(fd,90,','a.read_uart(fd,195,'),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert ns['sha'](st.read_bytes())=='f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'
assert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6'
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-boot-'))
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a; test -d /opt/e850-isp-4225e64c; cd /dev/shm/e850-isp-064c312a5d5fbae2ca; sha256sum trial.py stage.py|cut -c1-64; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert out[:2]==['865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6','48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'] and len(out)==3
 limit=int(out[2])+120
 signal('FTDI_READY '+str(limit))
 g['acm_window'](a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and g['acm_window'] is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)'''
compile(body,'controller','exec')
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job=r"""
$ErrorActionPreference="Stop"
$f='__WIN__'
if((Get-FileHash -LiteralPath $f).Hash -ne 'f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'){throw 'source'}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'),"-Deadline","__LIMIT__")
"OPEN"
"""
  r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',job.replace('__WIN__',win).replace('__LIMIT__',str(limit))],capture_output=True,timeout=15)
  if r.returncode or r.stderr or r.stdout.strip()!=b'OPEN':
   print('WINDOW_RESULT',r.returncode,r.stdout[:80],r.stderr[:100],flush=True)
  else:print('TRIAL_WINDOW_OPEN_CAMERA_ONLY',flush=True)
sys.exit(proc.wait())
OUTER
```

### UART 원본 해시

WSL Ubuntu · SHA256 `76d16c3a8f8844d82a16bc484ba408c2b34ea2670fb60b9feba46741bcd63a73`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib
for n in ('e850-isp-boot-gr73f3rr','e850-isp-boot-_3kb9lt2'):
 p=Path.home()/'.local/share/e850-evidence'/n/'session.log'
 b=p.read_bytes()
 print(n,len(b),hashlib.sha256(b).hexdigest(),b.hex() if len(b)<16 else 'review')
PY
```

### 비식별 수신 판독

WSL Ubuntu · SHA256 `c6ec41acf2f464ac9eccb24184a522bbf5f507c0c49abcf7569e74016890c18a`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib
for n in ('e850-isp-boot-gr73f3rr','e850-isp-boot-_3kb9lt2'):
 p=Path.home()/'.local/share/e850-evidence'/n/'session.log'
 b=p.read_bytes()
 print(n,len(b),hashlib.sha256(b).hexdigest(),__import__('re').sub(rb'(?:[0-9A-Fa-f]{2}:){5}..|(?:\d+\.){3}\d+|[0-9a-fA-F]{12,}',b'REDACTED',b)[:850])
PY
```

### 정상 4건과 음성 6사례

WSL Ubuntu · SHA256 `4898b70c3c82721bb5af50484bd31d5ca0671eaff3c92522351a50b1995ed80a`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib
import re
private=Path.home()/'.local/share/e850-evidence'
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert known_frames((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])

print('RX classification PASS')
PY
```

### 정숙 구간과 수신 함수 바인딩

WSL Ubuntu · SHA256 `c4fac0e328cd1d67d4ba1ec7efcb8d47040b30edaa0cc56feec5f4d2de1902c2`

```bash
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
import subprocess as sp,time
def scoped(source):
 def once(old,new):
  nonlocal source
  assert source.count(old)==1,old
  source=source.replace(old,new)
 once('def i2c_loaded(', 'def front_loaded(')
 once('    for addr,name,n,crc in files:',"""    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2768766,'1c3f3b8f'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-isp-4225e64c/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
exec(f.once(inspect.getsource(ns['acm_window']),'a.read_uart(fd,90,','a.read_uart(fd,195,'),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert ns['sha'](st.read_bytes())=='f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'
assert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6'
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-boot-'))
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert known_frames((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])
g['quiet_check']=quiet_check
exec(f.once(inspect.getsource(entry),"need(log.tell()==quiet,'UART still active before external start')","quiet_check(log,quiet,result,a,fd)"),g)
entry=g['acm_external_start']
wait_start=g['acm_window']
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a; test -d /opt/e850-isp-4225e64c; cd /dev/shm/e850-isp-064c312a5d5fbae2ca; sha256sum trial.py stage.py|cut -c1-64; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert out[:2]==['865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6','48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'] and len(out)==3
 limit=int(out[2])+120
 signal('FTDI_READY '+str(limit))
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)'''
compile(body,'controller','exec')
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job=r"""
$ErrorActionPreference="Stop"
$f='__WIN__'
if((Get-FileHash -LiteralPath $f).Hash -ne 'f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'){throw 'source'}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'),"-Deadline","__LIMIT__")
"OPEN"
"""
  r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',job.replace('__WIN__',win).replace('__LIMIT__',str(limit))],capture_output=True,timeout=15)
  if r.returncode or r.stderr or r.stdout.strip()!=b'OPEN':
   print('WINDOW_RESULT',r.returncode,r.stdout[:80],r.stderr[:100],flush=True)
  else:print('TRIAL_WINDOW_OPEN_CAMERA_ONLY',flush=True)
sys.exit(proc.wait())
OUTER
```

### 추가 수신 식별

WSL Ubuntu · SHA256 `3974f49bfa1714d686e953938091766dc47691ab277e721cc43f3745f31d624d`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib
for n in ('e850-isp-boot-i637v513',):
 p=Path.home()/'.local/share/e850-evidence'/n/'session.log'
 b=p.read_bytes()
 print(n,len(b),hashlib.sha256(b).hexdigest(),__import__('re').sub(rb'(?:[0-9A-Fa-f]{2}:){5}..|(?:\d+\.){3}\d+|[0-9a-fA-F]{12,}',b'REDACTED',b)[:850])
PY
```

### 실제 PHY 레코드 대조

WSL Ubuntu · SHA256 `169b75bd0e85fc4dee56beaa4d7e3021945e4f57bfd08bdda0244c27b4e7d9ce`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib
import re
private=Path.home()/'.local/share/e850-evidence'
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def observed(data):
 if known_frames(data):return True
 if not data.endswith(b'\r\n'):return False
 history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
 assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'
 for line in data.splitlines(keepends=True):
  x=re.fullmatch(rb'\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] (wlbt: slsi_rx_debug: WF_FW_INFO: \|cpu PHY\|id 0x203C\|arg 0x00000003\|count 1\|timestamp) +\d+\|\r\n',line)
  if not x or history.count(b';'+x[1])<2:return False
 return bool(data)
sample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()
assert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'
frame=sample.split(b'recovery\n',1)[1]
assert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\r\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])
print('PASS')
PY
```

### 동일 수신의 이력 확인을 추가한 한 번의 시험

WSL Ubuntu · SHA256 `6621b0c835672664bc54be8841b657e29be2055ebc590441e8552aa9f06dbbfd`

```bash
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
import subprocess as sp,time
def scoped(source):
 def once(old,new):
  nonlocal source
  assert source.count(old)==1,old
  source=source.replace(old,new)
 once('def i2c_loaded(', 'def front_loaded(')
 once('    for addr,name,n,crc in files:',"""    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2768766,'1c3f3b8f'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-isp-4225e64c/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
exec(f.once(inspect.getsource(ns['acm_window']),'a.read_uart(fd,90,','a.read_uart(fd,195,'),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert ns['sha'](st.read_bytes())=='f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'
assert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6'
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-boot-'))
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def observed(data):
 if known_frames(data):return True
 if not data.endswith(b'\r\n'):return False
 history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
 assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'
 for line in data.splitlines(keepends=True):
  x=re.fullmatch(rb'\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] (wlbt: slsi_rx_debug: WF_FW_INFO: \|cpu PHY\|id 0x203C\|arg 0x00000003\|count 1\|timestamp) +\d+\|\r\n',line)
  if not x or history.count(b';'+x[1])<2:return False
 return bool(data)
sample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()
assert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'
frame=sample.split(b'recovery\n',1)[1]
assert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\r\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])
g['quiet_check']=quiet_check
exec(f.once(inspect.getsource(entry),"need(log.tell()==quiet,'UART still active before external start')","quiet_check(log,quiet,result,a,fd)"),g)
entry=g['acm_external_start']
wait_start=g['acm_window']
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a; test -d /opt/e850-isp-4225e64c; cd /dev/shm/e850-isp-064c312a5d5fbae2ca; sha256sum trial.py stage.py|cut -c1-64; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert out[:2]==['865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6','48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'] and len(out)==3
 limit=int(out[2])+120
 signal('FTDI_READY '+str(limit))
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)'''
compile(body,'controller','exec')
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job=r"""
$ErrorActionPreference="Stop"
$f='__WIN__'
if((Get-FileHash -LiteralPath $f).Hash -ne 'f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2'){throw 'source'}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'),"-Deadline","__LIMIT__")
"OPEN"
"""
  r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',job.replace('__WIN__',win).replace('__LIMIT__',str(limit))],capture_output=True,timeout=15)
  if r.returncode or r.stderr or r.stdout.strip()!=b'OPEN':
   print('WINDOW_RESULT',r.returncode,r.stdout[:80],r.stderr[:100],flush=True)
  else:print('TRIAL_WINDOW_OPEN_CAMERA_ONLY',flush=True)
sys.exit(proc.wait())
OUTER
```

### 이전 시험용 소스 보존 · 재실행 금지

SHA256 `865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6`

```python
from pathlib import Path as P
import sys,os,hashlib,time,subprocess as s,re
def need(val,why):
 if not val:raise RuntimeError(why)
def read(n):return P(n).read_text().strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def cmd(*a):return s.check_output(a,text=True,timeout=6).strip()
envsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
def main(limit):
 need(os.getuid()==0 and 0<limit-time.monotonic()<=130,'expired')
 need(os.isatty(0) and os.isatty(1),'tty')
 code=P('/dev/shm/e850-isp-064c312a5d5fbae2ca/stage.py').read_bytes()
 need(sha(code)=='48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424','source')
 g={'__name__':'preboot'}
 exec(compile(code,'verified_stage','exec'),g)
 dst=g['dst']
 ops=g['verify']()
 g['owned'](dst)
 for k,(n,h) in g['files'].items():
  g['owned'](dst/k)
  g['checked'](dst/k,h,n)
 need((dst/'authorized').read_bytes()==(g['orig']/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\n','auth')
 for name,n,h in [('Image-r3',46926148,'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'),('e850-r3-tmu-trial/ov5647.dtb',161412,'ca0efc62d1850f6a51edc82bdaa49778d5615fc28c793c778acf0fe0794d6feb'),('e850-r3-tmu-trial/trial-initramfs.cpio.gz',2764600,'f58a2acdd16b3ae77880ceb083e8f8eba4bcdd84f11427d087ce6824bb25a855')]:
  f=P('/boot')/name
  need(f.resolve(strict=True)==f and f.stat().st_size==n and sha(f.read_bytes())==h,'boot file '+name)
 need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')
 with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')
 for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):
  need(not os.path.lexists(p),'another trial')
 def idle():
  need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')
  need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')
  need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')
  need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')
  own=sys.argv[4].removeprefix('/dev/')
  need(own.startswith('pts/') and all(r.split()[1] in (own,'ttyGS0') for r in cmd('who').splitlines()),'other session')
  need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')
  need(cmd('systemctl','is-system-running')=='running' and read('/sys/class/udc/13600000.dwc3/state')=='configured','system')
 idle()
 prefix=P('/run/e850-platform-startup.kmsg').read_bytes()
 need(sha(prefix)=='bf211e4108c5d2af10faf1ead4a1d442a4ea97a4fcf3b2f13cfc67153f6b9850','prefix')
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 os.lseek(fd,0,0)
 last=None
 def drain():
  nonlocal last
  for _ in range(16000):
   try:b=os.read(fd,65536)
   except BlockingIOError:break
   except BrokenPipeError:
    need(last is None or last<2688,'live gap')
    last=None
    continue
   m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',b)
   need(m and b.endswith(b'\n'),'record')
   seq=int(m[1]);txt=m[2].decode(errors='replace')
   need(seq<=2688 if last is None else seq==last+1,'gap')
   if seq==2688:need(sha(b)=='5e0299b48287db07ad4a22f48b5773f30ff03f84dae14de2530ab30eb3ed275e','anchor')
   last=seq
   need(not(ops['FAULT'].search(txt) and not ops['BENIGN'].search(txt)),'kernel '+str(seq))
  else:raise RuntimeError('record limit')
  need(last!=None and last>=2688,'short')
 drain()
 for _ in range(3):
  print('Temperature',ops['temps'](),flush=True);time.sleep(1)
 idle();ops['state'](False);drain()
 os.sync()
 def io():
  x=read('/sys/class/block/mmcblk0/stat').split();return (int(x[6]),int(x[8]))
 for _ in range(8):
  x=io();time.sleep(.6)
  if x==io() and not x[1]:break
 else:raise RuntimeError('write activity')
 drain();ops['state'](False)
 need(time.monotonic()<limit and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','deadline')
 print('ORDERLY_REBOOT_REQUEST',last,flush=True)
 s.run(['systemctl','reboot'],check=True,timeout=10)
if __name__=='__main__':
 try:main(float(sys.argv[3]))
 except Exception as exc:
  print('STOP',type(exc).__name__,str(exc)[:100],flush=True)
  tb=exc.__traceback__
  while tb.tb_next:tb=tb.tb_next
  sys.exit(80+tb.tb_lineno if tb.tb_lineno<125 else 209)
```

### 이전 시험용 소스 보존 · 재실행 금지

SHA256 `f1bb64565b8f3a6f1e4cf563cba526414acf368698716b30fa2270ec3571bfd2`

```powershell
param([switch]$CheckOnly, [int]$Deadline=0)
$ErrorActionPreference = 'Stop'
$d = Join-Path $env:LOCALAPPDATA E850Remote
$cfg = Join-Path $d ssh_config
$me = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = Get-Acl $d
if (!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or
    $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or
    ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Check private folder' }
$src = Join-Path $PSScriptRoot 'e850-isp-trial-reboot.py'
$expected = '865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6'
if ((Get-FileHash -LiteralPath $src).Hash -ne $expected) {throw 'Stage source changed'}
$exe = "$env:WINDIR\System32\OpenSSH\ssh.exe"
$cmd = "test -t 0 && test -t 1 || exit 41; test " + '$(id -u)' + " = 1000 || exit 42; " +
    "sudo -k /usr/bin/python3 -I -c 'import hashlib,pathlib,sys; b=pathlib.Path(sys.argv[1]).read_bytes(); " +
    "sys.exit(43) if hashlib.sha256(b).hexdigest()!=sys.argv[2] else exec(b)' " +
    '/dev/shm/e850-isp-064c312a5d5fbae2ca/trial.py ' + $expected + ' ' + $Deadline + ' $(tty)'
if ($CheckOnly) {Write-Host 'TRIAL_LAUNCHER_CHECK'; exit 0}
if ($Deadline -le 0) {throw 'No active UART window'}
$host.UI.RawUI.WindowTitle = 'E850 ISP - one-time reboot'
Write-Host 'E850 ISP | One orderly reboot for camera trial. Network will disconnect.'
if ((Read-Host 'Type TRIAL for one reboot or Enter to cancel') -cne 'TRIAL') { exit 40 }
Write-Host 'Enter your board password only at the sudo prompt.'
& $exe -tt -F $cfg -o BatchMode=yes -o StrictHostKeyChecking=yes -o ClearAllForwardings=yes e850 $cmd
$rc=$LASTEXITCODE
Write-Host ('E850 SSH exit ' + $rc)
Start-Sleep -Seconds 7
exit $rc
```

### 이전 시험용 소스 보존 · 재실행 금지

SHA256 `280fe5aea8531fa9f24ff2c93fd8105d60332191fdb4a152befa4e1faf4f9fe2`

```python
from pathlib import Path as P
import sys,os,hashlib,time,subprocess as s,re
def need(val,why):
 if not val:raise RuntimeError(why)
def read(n):return P(n).read_text().strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def cmd(*a):return s.check_output(a,text=True,timeout=6).strip()
envsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
def report(msg):
 import syslog
 syslog.openlog('e850-isp-trial')
 syslog.syslog(syslog.LOG_INFO,msg)
 print(msg,flush=True)
def main(limit):
 need(os.getuid()==0 and 0<limit-time.monotonic()<=130,'expired')
 need(os.isatty(0) and os.isatty(1),'tty')
 code=P('/dev/shm/e850-isp-064c312a5d5fbae2ca/stage.py').read_bytes()
 need(sha(code)=='48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424','source')
 g={'__name__':'preboot'}
 exec(compile(code,'verified_stage','exec'),g)
 dst=g['dst']
 report('STAGE_AUTHENTICATED')
 ops=g['verify']()
 g['owned'](dst)
 for k,(n,h) in g['files'].items():
  g['owned'](dst/k)
  g['checked'](dst/k,h,n)
 need((dst/'authorized').read_bytes()==(g['orig']/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\n','auth')
 for name,n,h in [('Image-r3',46926148,'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'),('e850-r3-tmu-trial/ov5647.dtb',161412,'ca0efc62d1850f6a51edc82bdaa49778d5615fc28c793c778acf0fe0794d6feb'),('e850-r3-tmu-trial/trial-initramfs.cpio.gz',2764600,'f58a2acdd16b3ae77880ceb083e8f8eba4bcdd84f11427d087ce6824bb25a855')]:
  f=P('/boot')/name
  need(f.resolve(strict=True)==f and f.stat().st_size==n and sha(f.read_bytes())==h,'boot file '+name)
 need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')
 with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')
 for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):
  need(not os.path.lexists(p),'another trial')
 report('STAGE_INPUTS_OK')
 def idle():
  need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')
  need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')
  need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')
  need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')
  own=sys.argv[4].removeprefix('/dev/')
  need(own.startswith('pts/') and all(r.split()[1] in (own,'ttyGS0') for r in cmd('who').splitlines()),'other session')
  need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')
  need(cmd('systemctl','is-system-running')=='running' and read('/sys/class/udc/13600000.dwc3/state')=='configured','system')
 idle()
 prefix=P('/run/e850-platform-startup.kmsg').read_bytes()
 need(sha(prefix)=='bf211e4108c5d2af10faf1ead4a1d442a4ea97a4fcf3b2f13cfc67153f6b9850','prefix')
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 os.lseek(fd,0,0)
 last=None
 def drain():
  nonlocal last
  for _ in range(16000):
   try:b=os.read(fd,65536)
   except BlockingIOError:break
   except BrokenPipeError:
    need(last is None or last<2688,'live gap')
    last=None
    continue
   m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',b)
   need(m and b.endswith(b'\n'),'record')
   seq=int(m[1]);txt=m[2].decode(errors='replace')
   need(seq<=2688 if last is None else seq==last+1,'gap')
   if seq==2688:need(sha(b)=='5e0299b48287db07ad4a22f48b5773f30ff03f84dae14de2530ab30eb3ed275e','anchor')
   last=seq
   need(not(ops['FAULT'].search(txt) and not ops['BENIGN'].search(txt)),'kernel '+str(seq))
  else:raise RuntimeError('record limit')
  need(last!=None and last>=2688,'short')
 drain()
 for _ in range(3):
  print('Temperature',ops['temps'](),flush=True);time.sleep(1)
 idle();ops['state'](False);drain()
 os.sync()
 def io():
  x=read('/sys/class/block/mmcblk0/stat').split();return (int(x[6]),int(x[8]))
 for _ in range(8):
  x=io();time.sleep(.6)
  if x==io() and not x[1]:break
 else:raise RuntimeError('write activity')
 drain();ops['state'](False)
 need(time.monotonic()<limit and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','deadline')
 report('ORDERLY_REBOOT_REQUEST '+str(last))
 s.run(['systemctl','reboot'],check=True,timeout=10)
if __name__=='__main__':
 try:main(float(sys.argv[3]))
 except Exception as exc:
  print('STOP',type(exc).__name__,str(exc)[:100],flush=True)
  tb=exc.__traceback__
  while tb.tb_next:tb=tb.tb_next
  frame=exc.__traceback__
  path=[]
  while frame:
   path.append(str(frame.tb_lineno))
   frame=frame.tb_next
  reason=str(exc)[:90] if isinstance(exc,RuntimeError) and re.fullmatch('[a-zA-Z0-9_.: -]+',str(exc)) else type(exc).__name__
  report('TRIAL_STOP '+'.'.join(path)+' '+reason)
  sys.exit(80+tb.tb_lineno if tb.tb_lineno<125 else 209)
```

### 이전 시험용 소스 보존 · 재실행 금지

SHA256 `ea06d01691ec3daaa6f0121cc5bc89363f78ab537f0a6db1ef1761e4595f0fb5`

```powershell
param([switch]$CheckOnly, [int]$Deadline=0)
$ErrorActionPreference = 'Stop'
$d = Join-Path $env:LOCALAPPDATA E850Remote
$cfg = Join-Path $d ssh_config
$me = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = Get-Acl $d
if (!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or
    $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or
    ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Check private folder' }
$src = Join-Path $PSScriptRoot 'e850-isp-trial-reboot.py'
$expected = '280fe5aea8531fa9f24ff2c93fd8105d60332191fdb4a152befa4e1faf4f9fe2'
if ((Get-FileHash -LiteralPath $src).Hash -ne $expected) {throw 'Stage source changed'}
$exe = "$env:WINDIR\System32\OpenSSH\ssh.exe"
$cmd = "test -t 0 && test -t 1 || exit 41; test " + '$(id -u)' + " = 1000 || exit 42; " +
    "sudo -k /usr/bin/python3 -I -c 'import hashlib,pathlib,sys; b=pathlib.Path(sys.argv[1]).read_bytes(); " +
    "sys.exit(43) if hashlib.sha256(b).hexdigest()!=sys.argv[2] else exec(b)' " +
    '/dev/shm/e850-isp-064c312a5d5fbae2ca/trial2.py ' + $expected + ' ' + $Deadline + ' $(tty)'
if ($CheckOnly) {Write-Host 'TRIAL_LAUNCHER_CHECK'; exit 0}
if ($Deadline -le 0) {throw 'No active UART window'}
$host.UI.RawUI.WindowTitle = 'E850 ISP - one-time reboot'
Write-Host 'E850 ISP | One orderly reboot for camera trial. Network will disconnect.'
if ((Read-Host 'Type TRIAL for one reboot or Enter to cancel') -cne 'TRIAL') { exit 40 }
Write-Host 'Enter your board password only at the sudo prompt.'
& $exe -tt -F $cfg -o BatchMode=yes -o StrictHostKeyChecking=yes -o ClearAllForwardings=yes e850 $cmd
$rc=$LASTEXITCODE
Write-Host ('E850 SSH exit ' + $rc)
$log=Join-Path $d ('camera-trial-'+$Deadline+'.txt')
[System.IO.File]::WriteAllText($log,('SSH_RC='+$rc))
if($rc -ne 0 -and $rc -ne 255){Start-Sleep -Seconds 30}
exit $rc
```

### 첫 번째 창 UART 기록

WSL Ubuntu · SHA256 `08c006171a1656d5b3d53e49cd217b83268413cb9e772648c06c17c7c41559d2`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib
p=Path.home()/'.local/share/e850-evidence/e850-isp-boot-urx5ghn_'
for n in ('session.log','progress.log'):
 b=(p/n).read_bytes()
 print(n,len(b),hashlib.sha256(b).hexdigest())
 for marker in (b'reboot: Restarting',b'U-Boot 2026',b'Hit any key',b'=> ',b'Starting kernel',b'OV5647 trial unit selected',b'OV5647 trial selection failed',b'Kernel panic',b'kernel BUG',b'ACM gadget bound',b'failed to enable ep0',b'E850_CAMERA_CORE_READY',b'OV5647 front module',b'isp-4225e64c',b'login:'):
  if marker in b:print(marker,b.count(marker))
PY
powershell.exe -NoProfile -NonInteractive -Command 'Get-Process powershell -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowTitle -like "*E850 ISP*"} | Select-Object Id,MainWindowTitle;[System.IO.Ports.SerialPort]::GetPortNames()'
```

### 전환 경계

WSL Ubuntu · SHA256 `4c69ac4c0d979970ac0ebaacce754802e22e2e9154acb6c1bac7f634b24ca74a`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""cut -d. -f1 /proc/uptime;who|awk '{print $2}';echo active=$(ps -eo comm=|grep -cx sudo || true);echo system=$(systemctl is-system-running);echo temp=$(cat /sys/class/thermal/thermal_zone*/temp)""").decode())
PY
powershell.exe -NoProfile -NonInteractive -Command '$p=Get-CimInstance Win32_Process -Filter "Name = `"powershell.exe`"" -ErrorAction SilentlyContinue;@($p|Where-Object {$_.CommandLine -match "Start-E850IspTrial[.]ps1" }).Count'
```

### 활동 상태

WSL Ubuntu · SHA256 `cb92b34c75327ed5c90110f1d33fdf88551afa1a122800157a8d9747f2417590`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""cat /sys/block/mmcblk0/size;stat -c '%n %s' /boot/Image-r3 /boot/e850-r3-tmu-trial/ov5647.dtb /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz;echo UPTIME=$(cut -d. -f1 /proc/uptime);echo journal=$(journalctl --no-pager -q -t sudo --since '-4min' 2>/dev/null|wc -l); echo TTY=$(who|awk '{print $2}');sha256sum /run/e850-platform-startup.kmsg;echo status=$(systemctl is-system-running)""").decode())
PY
```

### sudo 개폐

WSL Ubuntu · SHA256 `58f1b5c078ab032c4e52c6c2892ecd6c28de9659fa9e5f99556673822b87dc5b`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""python3 -I - <<'END'
import subprocess as s,json
rows=s.check_output(['journalctl','-q','-t','sudo','--since','-5min','--no-pager','-o','json']).splitlines()
for z in rows:
 j=json.loads(z);m=j['MESSAGE']
 print(j['__MONOTONIC_TIMESTAMP'],[t for t in ('session opened','session closed','authentication failure','COMMAND=','trial.py','865b3e36','3656','/dev/pts/','incorrect password') if t in m])
print('state',s.check_output(['systemctl','is-system-running'],text=True).strip())
END""").decode())
PY
```

### 명령 일치

WSL Ubuntu · SHA256 `307d711d159f73e9d78a6f5377ce174ab96d23de3d7b320effef8e93cac4e87f`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""python3 -I - <<'END'
import subprocess as s,json,re
for z in s.check_output(['journalctl','-q','-t','sudo','--since','-9min','--no-pager','-o','json']).splitlines():
 m=json.loads(z)['MESSAGE']
 if 'COMMAND=' in m and 'trial.py' in m:
  print('tty',re.findall(r'pts/[0-9]+',m),'args',bool(re.search(r'trial[.]py [0-9a-f]{64} 3656 /dev/pts/[0-9]+$',m)),'source', '865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6' in m)
print('uptime',open('/proc/uptime').read().split()[0])
END""").decode())
PY
```

### 부팅 파일과 로그 비교

WSL Ubuntu · SHA256 `cbe9503ee3156afac9f0e7664dd52637f3086164c4248637b7acec4f5a58ba82`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
code=P('tools/boot-stabilization/e850-isp-trial-reboot.py').read_text()
assert sha(code.encode())=='865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6'
test=code[:code.index('def main(limit)')]+"""
import runpy
ops=runpy.run_path('/opt/e850-platform/startup.py')
print('READABLE')
def check():
"""+code[code.index(' for name,n,h in'):code.index(" with open('/dev/mmcblk0boot1'")]+"""
 print('BOOT_FILES_OK')
"""+code[code.index(" prefix=P('/run/"):code.index(' for _ in range(3):')]+"""
 print('KMSG',last)
check()
"""
compile(test,'test','exec')
job=s.run(['ssh.exe','-T','-F',cfg,'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','e850',gate+'cd /dev/shm/e850-isp-064c312a5d5fbae2ca; timeout 15 python3 -I -'],input=test.encode(),capture_output=True,timeout=22)
print(job.returncode,job.stdout,job.stderr[-220:])
PY
```

### R161 보완

WSL Ubuntu · SHA256 `4a1d8cc2e43241e8f25cf22f8d2f8cf2db8d82434fa5b0a0ac513ed34131564d`

```bash
python3 - <<'PY'
from pathlib import Path as P
import hashlib
p=P('tools/boot-stabilization/e850-isp-trial-reboot.py')
s=p.read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6'
s=s.replace("def main(limit):","""def report(msg):
 import syslog
 syslog.openlog('e850-isp-trial')
 syslog.syslog(syslog.LOG_INFO,msg)
 print(msg,flush=True)
def main(limit):""")
s=s.replace(" ops=g['verify']()"," report('STAGE_AUTHENTICATED')\n ops=g['verify']()")
s=s.replace(" def idle():"," report('STAGE_INPUTS_OK')\n def idle():")
s=s.replace(" print('ORDERLY_REBOOT_REQUEST',last,flush=True)"," report('ORDERLY_REBOOT_REQUEST '+str(last))")
s=s.replace("  sys.exit(80+tb.tb_lineno if tb.tb_lineno<125 else 209)","""  frame=exc.__traceback__
  path=[]
  while frame:
   path.append(str(frame.tb_lineno))
   frame=frame.tb_next
  reason=str(exc)[:90] if isinstance(exc,RuntimeError) and re.fullmatch('[a-zA-Z0-9_.: -]+',str(exc)) else type(exc).__name__
  report('TRIAL_STOP '+'.'.join(path)+' '+reason)
  sys.exit(80+tb.tb_lineno if tb.tb_lineno<125 else 209)""")
compile(s,'trial','exec')
p.write_text(s)
h=hashlib.sha256(s.encode()).hexdigest()
print(h)
p=P('tools/boot-stabilization/Start-E850IspTrial.ps1')
s=p.read_text().replace('865b3e3656ab944ff1e70d9efa9fc84942bbad8ea7f3b90f1d486727219c95a6',h).replace('trial.py \' + $expected','trial2.py \' + $expected')
s=s.replace('Start-Sleep -Seconds 7',"""$log=Join-Path $d ('camera-trial-'+$Deadline+'.txt')
[System.IO.File]::WriteAllText($log,('SSH_RC='+$rc))
if($rc -ne 0 -and $rc -ne 255){Start-Sleep -Seconds 30}""")
p.write_text(s)
print(hashlib.sha256(s.encode()).hexdigest())
PY
```

### 기한 검사

WSL Ubuntu · SHA256 `b02f0348161701145186372cd53027fd625b5fe7c5d8182dc2314bcb41f5f30e`

```bash
python3 -I - <<'PY'
from unittest.mock import patch
from pathlib import Path as P
import sys,hashlib
p=P('tools/boot-stabilization/e850-isp-trial-reboot.py')
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='280fe5aea8531fa9f24ff2c93fd8105d60332191fdb4a152befa4e1faf4f9fe2'
with patch('syslog.syslog') as log,patch('subprocess.run') as send,patch.object(sys,'argv',['-c','a','b','-1']):
 try:exec(compile(b,'test','exec'),{'__name__':'__main__'})
 except SystemExit as e:assert e.code>0
 assert not send.called and log.call_count==1 and 'expired' in log.call_args.args[1]
PY
```

### 두 번째 창 전송

WSL Ubuntu · SHA256 `e3329a8d4bab1ba01a7820e59ba03adf95abb146a234c73fb20946d609b0424f`

```bash
python3 -I - upload <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
import sys
f=P('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert sha(f.read_bytes())=='ea06d01691ec3daaa6f0121cc5bc89363f78ab537f0a6db1ef1761e4595f0fb5'
b=f.with_name('e850-isp-trial-reboot.py').read_bytes()
assert sha(b)=='280fe5aea8531fa9f24ff2c93fd8105d60332191fdb4a152befa4e1faf4f9fe2'
compile(b,'stage','exec')
win=s.check_output(['wslpath','-w',f],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['powershell.exe','-NoProfile','-NonInteractive','-File',win,'-CheckOnly']
r=s.run(cmd,timeout=15,capture_output=True)
if r.returncode:print(r.stderr.decode('cp949',errors='replace')[:280]);sys.exit(1)
assert r.stdout.strip()==b'TRIAL_LAUNCHER_CHECK'
print('TRIAL_LAUNCHER_CHECK',flush=True)
tmp='/dev/shm/e850-isp-064c312a5d5fbae2ca'
if sys.argv[1]=='upload':
 out=ssh(gate+'test -d /opt/e850-isp-4225e64c; cd '+tmp+'; test "$(stat -c %u:%a .)" = 1000:700; umask 077; set -C; cat > trial2.py; sha256sum trial2.py',b)
 assert out.split()==[sha(b).encode(),b'trial2.py']
 print('SOURCE_HASH_OK',flush=True)
PY
```

### 업무와 세션

WSL Ubuntu · SHA256 `89b3a90312fa55f5335fae1c3f2debfc928b61fcc1188d5a7daac5d6cf1fa1bf`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""journalctl --no-pager -q -t e850-isp-trial -o cat --since '-4min'|tail -5;cut -d. -f1 /proc/uptime;who|awk '{print $2}';systemctl list-jobs --no-legend --no-pager;systemd-inhibit --list --no-legend --no-pager;wc -l </proc/modules;readlink /sys/bus/platform/devices/debug-kinfo/driver;cat /sys/class/udc/13600000.dwc3/state""").decode())
PY
```

### 두 번째 창과 FTDI

WSL Ubuntu · SHA256 `23881c5e2ff6665603cbffd43d160fb6ba542449cab05ab340972e34ead1f5ec`

```bash
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
import subprocess as sp,time
def scoped(source):
 def once(old,new):
  nonlocal source
  assert source.count(old)==1,old
  source=source.replace(old,new)
 once('def i2c_loaded(', 'def front_loaded(')
 once('    for addr,name,n,crc in files:',"""    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2768766,'1c3f3b8f'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-isp-4225e64c/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
exec(f.once(inspect.getsource(ns['acm_window']),'a.read_uart(fd,90,','a.read_uart(fd,195,'),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert ns['sha'](st.read_bytes())=='ea06d01691ec3daaa6f0121cc5bc89363f78ab537f0a6db1ef1761e4595f0fb5'
assert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='280fe5aea8531fa9f24ff2c93fd8105d60332191fdb4a152befa4e1faf4f9fe2'
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-boot-'))
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def observed(data):
 if known_frames(data):return True
 if not data.endswith(b'\r\n'):return False
 history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
 assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'
 for line in data.splitlines(keepends=True):
  x=re.fullmatch(rb'\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] (wlbt: slsi_rx_debug: WF_FW_INFO: \|cpu PHY\|id 0x203C\|arg 0x00000003\|count 1\|timestamp) +\d+\|\r\n',line)
  if not x or history.count(b';'+x[1])<2:return False
 return bool(data)
sample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()
assert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'
frame=sample.split(b'recovery\n',1)[1]
assert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\r\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])
g['quiet_check']=quiet_check
exec(f.once(inspect.getsource(entry),"need(log.tell()==quiet,'UART still active before external start')","quiet_check(log,quiet,result,a,fd)"),g)
entry=g['acm_external_start']
wait_start=g['acm_window']
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a; test -d /opt/e850-isp-4225e64c; cd /dev/shm/e850-isp-064c312a5d5fbae2ca; sha256sum trial2.py stage.py|cut -c1-64; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert out[:2]==['280fe5aea8531fa9f24ff2c93fd8105d60332191fdb4a152befa4e1faf4f9fe2','48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'] and len(out)==3
 limit=int(out[2])+120
 signal('FTDI_READY '+str(limit))
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)'''
compile(body,'controller','exec')
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job=r"""
$ErrorActionPreference="Stop"
$f='__WIN__'
if((Get-FileHash -LiteralPath $f).Hash -ne 'ea06d01691ec3daaa6f0121cc5bc89363f78ab537f0a6db1ef1761e4595f0fb5'){throw 'source'}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'),"-Deadline","__LIMIT__")
"OPEN"
"""
  r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',job.replace('__WIN__',win).replace('__LIMIT__',str(limit))],capture_output=True,timeout=15)
  if r.returncode or r.stderr or r.stdout.strip()!=b'OPEN':
   print('WINDOW_RESULT',r.returncode,r.stdout[:80],r.stderr[:100],flush=True)
  else:print('TRIAL_WINDOW_OPEN_CAMERA_ONLY',flush=True)
sys.exit(proc.wait())
OUTER
```

### 종료 코드

WSL Ubuntu · SHA256 `5861fde697d43d03e4630b44a5b32ca76d9ab873d3bfed24d656d2914af24e0e`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$d=Join-Path $env:LOCALAPPDATA E850Remote; $f=Join-Path $d camera-trial-4093.txt;if(Test-Path $f){Get-Content $f}else{"PENDING"}'
```

### 세션 시각

WSL Ubuntu · SHA256 `c437a7e2e7b8f098dc2fb38d3a19678ae055a3aea025b8d4b72218df0263cdd6`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""python3 -I - <<'END'
import subprocess as s,json
rows=s.check_output(['journalctl','-q','-b','--no-pager','-o','json','--since','-10min']).splitlines()
import re
for z in rows:
 j=json.loads(z);m=j.get('MESSAGE','')
 if not isinstance(m,str):continue
 if re.fullmatch(r'(?:STAGE_[A-Z_]+|TRIAL_STOP [a-zA-Z0-9_.: -]+)',m):print(m)
 elif j.get('SYSLOG_IDENTIFIER')=='sudo':print(j['__MONOTONIC_TIMESTAMP'],[t for t in ('session opened','session closed','trial2.py','4093','pts/1','pts/2','pts/0') if t in m])
print('busy',set(s.check_output(['ps','-eo','comm='],text=True).split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()))
print('auth size',__import__('os').stat('/opt/e850-platform/authorized').st_size)
print('logger',__import__('os').path.exists('/dev/log'))
END""").decode())
PY
```

### 조회 범위

WSL Ubuntu · SHA256 `a0b2f87b5892a210c990cc7127051c2b2cdbed7edd43936eff84071ac75efed2`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""python3 -I - <<'END'
import subprocess as s,json
import os,hashlib
for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized','/sys/kernel/debug/devices_deferred','/opt/e850-platform/authorized'):
 print(p,os.path.lexists(p),os.access(p,os.R_OK))
 if os.access(p,os.R_OK):print(len(open(p,'rb').read()),open(p,'rb').read()==b'E850-APPROVED-COLD-TRIAL\\n')
print('tty',[i.split()[1] for i in s.check_output(['who'],text=True).splitlines()])
for z in s.check_output(['journalctl','-q','-b','--no-pager','-o','json','--since','-15min']).splitlines():
 j=json.loads(z)
 if 3991000000<int(j['__MONOTONIC_TIMESTAMP'])<3993000000:print(j.get('SYSLOG_IDENTIFIER'),j.get('_TRANSPORT'),len(j['MESSAGE']))
END""").decode())
PY
```

### R162 보완

WSL Ubuntu · SHA256 `19051558580520017382224822e32c2c5983a96e41728077e4dc4b7cff15fc90`

```bash
python3 - <<'PY'
from pathlib import Path
import hashlib
p=Path('tools/boot-stabilization/e850-isp-trial-reboot.py')
s=p.read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='280fe5aea8531fa9f24ff2c93fd8105d60332191fdb4a152befa4e1faf4f9fe2'
s=s.replace('def main(limit):',r"""def session_check(outer,inner,parents,rows):
 need(all(re.fullmatch('/dev/pts/[0-9]+',p) for p in (outer,inner)),'tty names')
 need(os.stat(outer).st_rdev in parents,'sudo parent tty')
 allowed={outer[5:],inner[5:],'ttyGS0'}
 actual=[r.split()[1] for r in rows.splitlines()]
 need(all(t in allowed for t in actual),'other session')
 return 'TTY_CHECK outer=%s inner=%s records=%d'%(outer[5:],inner[5:],len(actual))
def sudo_terminals():
 pid=os.getppid()
 result=set()
 for _ in range(4):
  base=P('/proc')/str(pid)
  if (base/'exe').resolve(strict=True)!=P('/usr/bin/sudo'):break
  fields=(base/'stat').read_text().rsplit(')',1)[1].split()
  result.add(int(fields[4]))
  pid=int(fields[1])
 return result
def main(limit):""")
i=s.index('  own=sys.argv')
j=s.index("  need(read('/sys/fs/ext4",i)
s=s[:i]+"""  report(session_check(sys.argv[4],os.ttyname(0),sudo_terminals(),cmd('who')))
"""+s[j:]
s=s.replace('syslog.LOG_INFO','syslog.LOG_NOTICE').replace('  sys.exit(80+tb.tb_lineno if tb.tb_lineno<125 else 209)',"""  where=exc.__traceback__
  while where.tb_next and where.tb_next.tb_next:where=where.tb_next
  sys.exit(80+where.tb_lineno if where.tb_lineno<125 else 209)""")
compile(s,'trial','exec')
p.write_text(s)
h=hashlib.sha256(s.encode()).hexdigest()
print(h)
p=p.with_name('Start-E850IspTrial.ps1')
s=p.read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='ea06d01691ec3daaa6f0121cc5bc89363f78ab537f0a6db1ef1761e4595f0fb5'
s=s.replace('280fe5aea8531fa9f24ff2c93fd8105d60332191fdb4a152befa4e1faf4f9fe2',h).replace('trial2.py','trial3.py')
p.write_text(s)
print(hashlib.sha256(s.encode()).hexdigest())
PY
```

### R162 모의 검사

WSL Ubuntu · SHA256 `c6ce8d75cc2f1ebfed724fa06a1dd2a5bd9cf14cfc0cb4dedcd8c1a995679bad`

```bash
python3 -I - <<'PY'
from unittest.mock import patch
from pathlib import Path as P
import sys,hashlib
p=P('tools/boot-stabilization/e850-isp-trial-reboot.py')
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
with patch('syslog.syslog') as log,patch('subprocess.run') as send,patch.object(sys,'argv',['-c','a','b','-1']):
 try:exec(compile(b,'test','exec'),{'__name__':'__main__'})
 except SystemExit as e:assert e.code>0
 assert not send.called and log.call_count==1 and 'expired' in log.call_args.args[1]
import types
d={'__name__':'fixture'}
exec(compile(b,'fixture','exec'),d)
f=d['session_check']
a,c='/dev/pts/1','/dev/pts/2'
with patch('os.stat',return_value=types.SimpleNamespace(st_rdev=500)):
 for i,rows in ((a,'op pts/1'),(c,'op pts/1\nop pts/2\nroot ttyGS0')):
  assert f(a,i,{500},rows).startswith('TTY_CHECK')
 for v in [(a,c,{501},'op pts/1'),(a,c,{500},'op pts/3'),(a,'/dev/ttyGS0',{500},'op pts/1'),(a,c,{500},'root ttyGS1')]:
  try:f(*v)
  except RuntimeError:pass
  else:raise AssertionError()
print('2 valid 4 blocked + timeout')
PY
```

### 세 번째 전송

WSL Ubuntu · SHA256 `c276e7d6e221f9117bd756d8567a058c3475d377b9d7cc4be1d81313a9ece069`

```bash
python3 -I - upload <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
import sys
f=P('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert sha(f.read_bytes())=='4fb16b368f80785eb1cf6ad0081a220fc13034f4e55d89c369c10375d6d8f58f'
b=f.with_name('e850-isp-trial-reboot.py').read_bytes()
assert sha(b)=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
compile(b,'stage','exec')
win=s.check_output(['wslpath','-w',f],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['powershell.exe','-NoProfile','-NonInteractive','-File',win,'-CheckOnly']
r=s.run(cmd,timeout=15,capture_output=True)
if r.returncode:print(r.stderr.decode('cp949',errors='replace')[:280]);sys.exit(1)
assert r.stdout.strip()==b'TRIAL_LAUNCHER_CHECK'
print('TRIAL_LAUNCHER_CHECK',flush=True)
tmp='/dev/shm/e850-isp-064c312a5d5fbae2ca'
if sys.argv[1]=='upload':
 out=ssh(gate+'test -d /opt/e850-isp-4225e64c; cd '+tmp+'; test "$(stat -c %u:%a .)" = 1000:700; umask 077; set -C; cat > trial3.py; sha256sum trial3.py',b)
 assert out.split()==[sha(b).encode(),b'trial3.py']
 print('SOURCE_HASH_OK',flush=True)
PY
```

### 세 번째 창과 FTDI

WSL Ubuntu · SHA256 `55004b007188d476acd41269afa06c463e2bcf3fb43ddc999bf88006b09589c6`

```bash
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import sys,runpy,inspect,re,hashlib
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import tempfile,types,contextlib,os
from unittest.mock import patch
private=Path.home()/'.local/share/e850-evidence'
candidate=private/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
entry=ns['acm_external_start']
gate=ns['acm_window']
import zipfile,zlib
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
backup=private/'e850-pre-recovery-ai2ce9e8.zip'
ns['checked'](backup,'085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1',23144002)
with zipfile.ZipFile(backup) as zf:
 assert zf.testzip() is None
 for n,p,crc in [('boot/Image-r3',Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7ab0f2cf'),('boot/e850-r3-tmu-trial/ov5647.dtb',ns['PORT_ROOT']/'ov5647.dtb','2572fbf2'),('boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',ns['PORT_ROOT']/'trial-initramfs.cpio.gz','aab39030')]:
  data=zf.read(n)
  assert data==p.read_bytes() and zlib.crc32(data)==int(crc,16)
print('BOOT_ORIGINALS_MATCH',len(env),new['bootcmd'].split()[0],flush=True)
assert new['e850_dtb']=='ext4load mmc 0:18 8c000000 '+ns['I2C_DTB']+' && test "${filesize}" = 27684'
assert 'saveenv' not in new['bootcmd']
import subprocess as sp,time
def scoped(source):
 def once(old,new):
  nonlocal source
  assert source.count(old)==1,old
  source=source.replace(old,new)
 once('def i2c_loaded(', 'def front_loaded(')
 once('    for addr,name,n,crc in files:',"""    need(lan_supply and pair=='ports' and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'2572fbf2'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'aab39030')),'starting pair')
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'3f1fc887'),(0x8c300000,'initramfs.cpio.gz',2768766,'1c3f3b8f'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/opt/e850-isp-4225e64c/'+name")
 once("\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","\n        return 'booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'")
 return source

g=ns['i2c_loaded'].__globals__.copy()
exec(scoped(inspect.getsource(ns['i2c_loaded'])),g)
exec(f.once(inspect.getsource(ns['acm_window']),'a.read_uart(fd,90,','a.read_uart(fd,195,'),g)
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
assert ns['sha'](st.read_bytes())=='4fb16b368f80785eb1cf6ad0081a220fc13034f4e55d89c369c10375d6d8f58f'
assert ns['sha'](st.with_name('e850-isp-trial-reboot.py').read_bytes())=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-boot-'))
def known_frames(data):
 lines=data.splitlines(keepends=True)
 if len(lines)!=4 or not all(x.endswith(b'\r\n') for x in lines):return False
 expr=rb'^\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] wlbt: (.*)\r\n$'
 parts=[re.fullmatch(expr,v) for v in lines]
 return all(parts) and [m[1] for m in parts]==[
 b'slsi_rx_event_log_indication: WIFI_EVENT_FW_BEACON_REPORT_REQUEST, Operating Class:0, Measurement Mode:Undefined,Measurement Duration:14',
 b'slsi_rx_event_log_indication: Received Radio Measurement Frame (Radio Measurement Rep)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Radio Measurement Req)',
 b'slsi_wlan_dump_public_action_subtype: Received Radio Measurement Frame (Link Measurement Req)']
def observed(data):
 if known_frames(data):return True
 if not data.endswith(b'\r\n'):return False
 history=(private/'e850-isp-idle-e75l7xpv.kmsg').read_bytes()
 assert hashlib.sha256(history).hexdigest()=='1bb53ad424cd542b5397e8a425e7591b0cac61b3a493fe52d508816f5fdbafa0'
 for line in data.splitlines(keepends=True):
  x=re.fullmatch(rb'\[ *\d+\.\d+\] \[\d+: +kworker/u16:\d+: +\d+\] (wlbt: slsi_rx_debug: WF_FW_INFO: \|cpu PHY\|id 0x203C\|arg 0x00000003\|count 1\|timestamp) +\d+\|\r\n',line)
  if not x or history.count(b';'+x[1])<2:return False
 return bool(data)
sample=(private/'e850-isp-boot-i637v513/session.log').read_bytes()
assert hashlib.sha256(sample).hexdigest()=='12f8922344ad01282535780ecb33f3cfc635655ccb18313189b2fcb4582a1077'
frame=sample.split(b'recovery\n',1)[1]
assert observed(frame) and not any(observed(b) for b in [frame[:-1],frame+b'Kernel panic\r\n',frame.replace(b'203C',b'203D'),b'',frame.replace(b'0003',b'0004')])
def quiet_check(log,offset,result,a,fd):
 if log.tell()!=offset:
  log.flush()
  assert observed((result/'session.log').read_bytes()[offset:]),'Unexpected activity'
  offset=log.tell()
  a.read_uart(fd,3)
  assert log.tell()==offset,'No quiet interval'
record=(private/'e850-isp-boot-_3kb9lt2/session.log').read_bytes()
assert hashlib.sha256(record).hexdigest()=='406f49a96f58731697b895cdf6824263d71c93164e34e49156f991a6802f8dd1'
raw=record.split(b'recovery\n',1)[1]
assert known_frames(raw) and not any(known_frames(b) for b in [raw[:-1],raw+b'Kernel panic\n',raw.replace(b'Rep)',b'bad)'),b'=> ',b'',b'login:'])
g['quiet_check']=quiet_check
exec(f.once(inspect.getsource(entry),"need(log.tell()==quiet,'UART still active before external start')","quiet_check(log,quiet,result,a,fd)"),g)
entry=g['acm_external_start']
wait_start=g['acm_window']
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a; test -d /opt/e850-isp-4225e64c; cd /dev/shm/e850-isp-064c312a5d5fbae2ca; sha256sum trial3.py stage.py|cut -c1-64; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert out[:2]==['3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913','48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'] and len(out)==3
 limit=int(out[2])+120
 signal('FTDI_READY '+str(limit))
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a3f7e 0x8c000000'
 signal('THREE_CRC_FDT_OK')
 a.send(fd,cmd+'\r')
 text=a.read_uart(fd,240,lambda v:m.kernel_end(v,'boot'))
 m.kernel_ok(text)
 ns['acm_uart_order'](text)
 signal('KERNEL_ACM_ORDER_OK')
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal,acm_window=trigger,acm_ram_trial=boot):
 assert entry.__globals__['acm_window'] is trigger and wait_start is not trigger
 entry(f,ctx,candidate,result,receive_only=False)
print('RECONNECT_PENDING',flush=True)'''
compile(body,'controller','exec')
st=Path('tools/boot-stabilization/Start-E850IspTrial.ps1').resolve()
win=sp.check_output(['wslpath','-w',st],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(Path.home()),'/usr/bin/python3','-I','-',str(Path('tools/boot-stabilization/e850-ov-functional-trial.py').resolve())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body)
proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 m=re.fullmatch(r'FTDI_READY (\d+)',line.strip())
 if m:
  assert not sent and proc.poll()==None
  sent=True
  limit=int(m[1])
  job=r"""
$ErrorActionPreference="Stop"
$f='__WIN__'
if((Get-FileHash -LiteralPath $f).Hash -ne '4fb16b368f80785eb1cf6ad0081a220fc13034f4e55d89c369c10375d6d8f58f'){throw 'source'}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'),"-Deadline","__LIMIT__")
"OPEN"
"""
  r=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',job.replace('__WIN__',win).replace('__LIMIT__',str(limit))],capture_output=True,timeout=15)
  if r.returncode or r.stderr or r.stdout.strip()!=b'OPEN':
   print('WINDOW_RESULT',r.returncode,r.stdout[:80],r.stderr[:100],flush=True)
  else:print('TRIAL_WINDOW_OPEN_CAMERA_ONLY',flush=True)
sys.exit(proc.wait())
OUTER
```

### 시험 직후 UART·COM12 대조

WSL Ubuntu · SHA256 `a46c9fbd4faacc1a85cb92abc32f8c85a4a8f4702388305bd006b663a96456d0`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$d=Join-Path $env:LOCALAPPDATA E850Remote; $f=Join-Path $d camera-trial-4329.txt;if(Test-Path $f){Get-Content $f}else{"PENDING"}'
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib
p=Path.home()/'.local/share/e850-evidence/e850-isp-boot-r4e7i08i'
for n in ('session.log','progress.log'):
 b=(p/n).read_bytes()
 print(n,len(b),hashlib.sha256(b).hexdigest())
 for marker in (b'reboot: Restarting',b'U-Boot 2026',b'Hit any key',b'=> ',b'Starting kernel',b'OV5647 trial unit selected',b'OV5647 trial selection failed',b'Kernel panic',b'kernel BUG',b'ACM gadget bound',b'failed to enable ep0',b'E850_CAMERA_CORE_READY',b'OV5647 front module',b'isp-4225e64c',b'login:'):
  if marker in b:print(marker,b.count(marker))
PY
powershell.exe -NoProfile -NonInteractive -Command 'Get-Process powershell -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowTitle -like "*E850 ISP*"} | Select-Object Id,MainWindowTitle;[System.IO.Ports.SerialPort]::GetPortNames()'
```

### SSH 최초 복귀 판정

WSL Ubuntu · SHA256 `6fa7a606ff634c73c6e8d1950ccdae55222352fdac691c72318ee2a6d438bc71`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
import time,re
for i in range(15):
 r=s.run(['ssh.exe','-T','-F',cfg,'-o','ConnectTimeout=4','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','e850',"""set -eu
h=$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)
echo BOOT=$h
test "$h" != a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a
echo TRIAL=$(systemctl show e850-platform -p ExecStart --value | grep -c /opt/e850-isp-4225e64c/startup.py || true)
echo UNITS=$(systemctl is-active e850-platform e850-debug-kinfo e850-xfce@e850 e850-wifi e850-access e850-tailscaled)
echo FAILED=$(systemctl list-units --failed --no-legend|wc -l)
echo TEMP=$(cat /sys/class/thermal/thermal_zone*/temp)
echo USB=$(cat /sys/class/udc/13600000.dwc3/state /sys/class/udc/13600000.dwc3/current_speed)
echo STORAGE=$(cat /sys/fs/ext4/mmcblk0p24/errors_count)
echo MODS=$(wc -l </proc/modules)
echo PM=$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status)
echo CAMERA=$(cat /sys/module/fimc_is/initstate /sys/module/is_cis_ov5647/initstate)
echo SENSOR=$(basename "$(readlink -f /sys/bus/i2c/devices/7-0036/driver/module)")
echo TAINT=$(cat /proc/sys/kernel/tainted)
echo FPS=$(od -An -tu1 -j8 -N4 /sys/firmware/devicetree/base/is_sensor_ov5647@36/modes/mode1/common)
echo READY=$(stat -c %s /run/e850-platform-startup.kmsg)
"""],capture_output=True,timeout=17)
 if r.returncode==255 and not r.stdout:
  time.sleep(3);continue
 print('RC',r.returncode,'err',len(r.stderr),r.stdout.decode(),flush=True)
 assert not r.returncode and not r.stderr
 with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-online-',suffix='.txt',delete=False) as f:
  f.write(r.stdout);print(P(f.name).name,len(r.stdout),sha(r.stdout))
 break
else:raise RuntimeError('no SSH')
PY
```

### SSH 시간 초과와 Windows 경로 오류

WSL Ubuntu · SHA256 `bdcc238d06df16d754d86e439742b4e12ae78e0e90d3c57be27b0f090ae947e4`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
r=s.run(['ssh.exe','-T','-F',cfg,'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','e850','head -c36 /proc/sys/kernel/random/boot_id|sha256sum'],capture_output=True,timeout=12)
print(r.returncode,r.stdout[:64],[x for x in [b'Connection timed out',b'Connection refused',b'No route',b'Permission denied',b'Host key verification',b'Connection reset',b'Connection closed',b'Could not resolve',b'10060'] if x in r.stderr])
PY
powershell.exe -NoProfile -NonInteractive -Command '"PuTTY="+@(Get-Process putty -ErrorAction SilentlyContinue).Count;"VNC="+@(Get-Process vncviewer -ErrorAction SilentlyContinue).Count; [IO.Ports.SerialPort]::GetPortNames(); $z=(tailscale.exe status --json|ConvertFrom-Json); "network="+$z.BackendState; "board="+@($z.Peer.psobject.properties.Value|Where-Object {$_.HostName -match "e850" -and $_.Online}).Count'
```

### COM12에서 시험 부팅 상태

WSL Ubuntu · SHA256 `3699d68b4f070d047553af88fed98fcc3bce9a2dcc2f38a28285307a1019557c`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=UID:$(id -u);echo OBS=BOOT:$(tr -d '\\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64);echo OBS=ACCT:$(passwd -S e850|cut -d' ' -f2);echo OBS=ACM:$(cat /sys/class/udc/13600000.dwc3/state):$(cat /sys/class/udc/13600000.dwc3/current_speed);echo OBS=CPU:$(cat /sys/devices/system/cpu/online);echo OBS=EXT4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=MODULES:$(wc -l </proc/modules)","for z in /sys/class/thermal/thermal_zone*;do echo OBS=TEMP:$(cat \"$z/type\"):$(cat \"$z/mode\"):$(cat \"$z/temp\");done;for u in e850-platform e850-wifi e850-access e850-tailscaled e850-xfce@e850;do echo OBS=UNIT:$u:$(systemctl is-active \"$u\" || true):$(systemctl show --value -p Result \"$u\");done;echo OBS=FAILED:$(systemctl list-units --failed --no-pager --no-legend|wc -l)","echo OBS=EP0:$(dmesg|grep -c 'failed to enable ep0'||true);echo OBS=MOUNT:$(findmnt -nr -o SOURCE /);echo OBS=KERNEL:$(uname -r);echo OBS=RECOVERY:$(dmesg|grep -ic 'recovery complete'||true);echo OBS=ERRORS:$(dmesg|grep -iEc 'EXT4-fs error|I/O error|SQUASHFS error|Kernel panic|soft lockup|Internal error: Oops'||true);echo OBS=WIFI:$(cat /sys/class/net/wlan0/carrier 2>/dev/null||echo unknown);echo OBS=JOURNAL:$(journalctl -b -k -o cat --no-pager|wc -l)"]
extra+=[r"""f=/run/e850-platform-startup.log;echo OBS=TRIAL:$(systemctl show e850-platform -p ExecStart --value |grep -c '/opt/e850-isp-4225e64c/startup.py'||true);if test -f "$f";then tail -6 "$f"|sed -n -E '/^(MODULE_LOAD_PASS|RuntimeError|STOP|PLATFORM|E850|FileNotFound|PermissionError|Traceback)/p'|cut -c1-160|tr -c 'a-zA-Z0-9_./:\n' '_'|sed 's/^/OBS=FAIL:/';fi;echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=FPS:$(od -An -tu1 -j8 -N4 /sys/firmware/devicetree/base/is_sensor_ov5647@36/modes/mode1/common|xargs|tr ' ' .)"""]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 무선 중단 기록과 카메라 모듈 식별

WSL Ubuntu · SHA256 `daa0355a0215a6886f63fc655ab51f3584a61932c56c69f54d0357b74c457009`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["systemctl --failed --no-legend --no-pager|awk '{print \"OBS=FAILED:\" ($1==\"●\"?$2:$1)}';journalctl -b -u e850-wifi -o cat --no-pager|grep -E '^WLAN_|^E850_'|tail -9|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=EVENT:/';echo OBS=HASH:$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -c1-64);echo OBS=STATE:$(cat /sys/class/net/wlan0/operstate);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier)","for n in fimc_is is_cis_ov5647;do echo OBS=MOD:$n:$(cat /sys/module/$n/initstate):$(sha256sum /sys/module/$n/notes/.note.gnu.build-id 2>/dev/null|cut -c1-64);done;echo OBS=FRONT:$(dmesg|grep -c 'single OV5647 front module'||true);echo OBS=VENDOR:$(dmesg|grep -c 'is_vender_dt.*-22'||true);echo OBS=DEFER:$(wc -l </sys/kernel/debug/devices_deferred);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=START:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64)","for s in e850-wifi wpa_supplicant@wlan0 systemd-networkd ssh e850-remote-dns e850-access e850-tailscaled e850-debug-kinfo e850-hdmi-init; do echo OBS=STATUS:$s:$(systemctl is-active \"$s\"||true):$(systemctl show \"$s\" -p Result --value);done;echo OBS=U:$(cut -d. -f1 /proc/uptime);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 실제 WLAN 상태와 커널 기록 구간

WSL Ubuntu · SHA256 `27a9c5f3a2be32d6bc58c7360af6641153eb386c9fcf2d9a814ab4266bb58ddc`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=FLAGS:$(cat /sys/class/net/wlan0/flags);echo OBS=DISCONNECTED:$(iw dev wlan0 link|grep -cx 'Not connected.'||true);echo OBS=DEPEND:$(systemctl show wpa_supplicant@wlan0 -p Requires -p Wants --value|xargs|tr ' ' ,);echo OBS=HDMI:$(systemctl show e850-hdmi-init -p ExecMainStatus --value);journalctl -b -u e850-hdmi-init -o cat --no-pager |grep -E 'STOP|thermal|[Tt]emp'|tail -3|cut -c1-130|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=HDMI:/'","python3 -I -c 'import os,runpy; n=runpy.run_path(\"/usr/local/libexec/e850-wlan-boot.py\");m=n[\"KernelMonitor\"](); first=int(os.read(m.fd,65536).split(b\",\")[1]); print(\"OBS=FIRST:\",first,sep=\"\");os.lseek(m.fd,0,0);m.last=first-1;m.history=None;m.wlbt_starting=True;exec(\"try:m.drain()\\nexcept Exception as e:print(\\\"OBS=KERR:\\\",str(e).replace(\\\" \\\",\\\"_\\\"),sep=\\\"\\\")\");print(\"OBS=LAST:\",m.last,\":\",m.review_count,\":\",m.live_latency,sep=\"\")'","echo OBS=START:$(tail -10 /run/e850-platform-startup.kmsg|grep -E '^[0-9]+,[0-9]+,'|tail -1|cut -d, -f2);echo OBS=LINKS:$(find /run -maxdepth 1 -iname '*hdmi*' -printf '%f,');echo OBS=MMC:$(dmesg|grep -c 'Unexpected interrupt latency'||true);echo OBS=APM:$(dmesg|grep -c 'VALID !'||true);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .);echo OBS=HDMIEXEC:$(systemctl show e850-hdmi-init -p ExecStart --value|grep -Eo '/[a-zA-Z0-9./_-]+\\.py'|head -1)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 실행 중인 WLAN 인증 재개

WSL Ubuntu · SHA256 `19527f7a9bc59081705d5a80be736be6984a82dcd70122b8791f7e227a9271e0`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import base64,gzip,types
f=runpy.run_path('tools/functional-acceptance/e850-wifi-boot-fault.py')
new='ae18863c08ab5258ca82a6e94f43a6fe15aa69054e0137fb4f2d6212427747a0'
a=f['REPAIR_TARGET'].split('def replace_worker')[0]
assert a.count('  m.last=begin-1')==1
a=a.replace('  m.last=begin-1',r"""  data=Path('/run/e850-platform-startup.kmsg').read_bytes()
  need(digest(data)=='5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3','startup')
  rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',data)[1:]
  need(b''.join(rows)==data and len(rows)==1988 and all(int(x.split(b',')[1])==i for i,x in enumerate(rows)) and begin<len(rows),'prefix gap')
  need(ns['root_healthy']() and not ns['STORAGE_FAULT'].search(data),'root fault')
  for i,r in enumerate(rows[:begin]):
   if ns['FAULT'].search(r.split(b';',1)[1]):need(i==1252 and ns['early_storage_event'](r,b''.join(rows[:i]),data),'prefix fault')
  m.history.extend(b''.join(rows[:begin]))
  m.last=begin-1""").replace('  need(m.last>=begin',"""  need(m.history.startswith(data),'overlap')
  m.history=None
  need(m.last>=begin""")
b=f['ASSOC_TARGET']
assert b.count('monitor,_=current_kernel(ns,2181)')==1
b=b.replace('monitor,_=current_kernel(ns,2181)',"""need(out('systemctl','show','--value','-p','ActiveState','e850-wifi')=='failed','unit')
 need(out('systemctl','is-active','e850-platform')=='active' and ns['read']('/proc/sys/kernel/tainted')=='12288','platform')
 log=out('journalctl','-b','-u','e850-wifi','-o','cat','--no-pager')
 need([r for r in log.splitlines() if r.startswith('WLAN_BOOT_STOP')]==['WLAN_BOOT_STOP thermal state LITTLE0'] and 'phase=after_phy zone=LITTLE0 milli_c=56000 mode=enabled' in log,'thermal history')
 for _ in range(3):ns['temperature'](); time.sleep(1)
 monitor,_=current_kernel(ns,2333)""").replace("     print('WLAN_CURRENT_IP='+str(ip))","     ns['temperature']();monitor.drain()").replace("     return\n   time.sleep(1)","     out('systemctl','--no-block','start','e850-access.service')\n     return\n   time.sleep(1)").replace('monotonic()+42','monotonic()+130')
assert 'e850-access.service' in b and 'WLAN_CURRENT_IP' not in b
code=f'BOOT={boot!r}\nNEW={new!r}\n'+a+'\n'+b
compile(code,'assoc','exec')
test={'__name__':'fixture'}
exec(code,test)
for uid in (1000,0):
 test['os']=types.SimpleNamespace(geteuid=lambda:uid)
 try:test['associate']()
 except RuntimeError as ex:assert str(ex)=='boot identity'
 else:raise AssertionError()
raw=code.encode()
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
stage='/run/e850-wlan-repair-'+token
src=stage+'/associate.py'
extra=[f'test "$(findmnt -n -o FSTYPE /run)" = tmpfs && mkdir -m 0700 {stage}']
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-wlan-restore-{token} --property=RuntimeMaxSec=175 /usr/bin/python3 -I {src}")
extra.append("tail -10 /run/e850-hdmi-init.log|grep -iE 'stop|thermal|temperature|fail'|cut -c1-130|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=HDMI:/';echo OBS=JOB:"+token+"")
print('target',hashlib.sha256(raw).hexdigest())
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### EAP·DHCP 완료와 원격 링크 판정

WSL Ubuntu · SHA256 `87592a20e646cf155e8f4bd53530fbd2628436bd6cdc80f8e0f987f6687ce6ca`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-wlan-restore-e9f920af3b3b -o cat --no-pager|grep -E '^WLAN_CURRENT=|^WLAN_KMSG_EARLY|^Traceback|^.*Error:'|tail -6|cut -c1-110|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)","for s in e850-wlan-restore-e9f920af3b3b wpa_supplicant@wlan0 e850-remote-dns e850-access e850-tailscaled;do echo OBS=STATUS:$s:$(systemctl is-active \"$s\"||true):$(systemctl show \"$s\" -p Result --value);done;echo OBS=HDMI:$(sha256sum /opt/e850-hdmi-init/startup.py|cut -c1-64);echo OBS=USB:$(cat /sys/class/udc/13600000.dwc3/state);echo OBS=EXT4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 기존 실행기로 VNC 연결 복원

WSL Ubuntu · SHA256 `aec82655929d9432067e39e8c22a2036a9d2f3c5dc19579ae9b9844f87e632b9`

```bash
python3 -I - <<'PY'
import subprocess as s
ps=r'''$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$p=Join-Path $d Open-E850.ps1
if((Get-FileHash $p).Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){ throw "launcher" }
$cmd='test $(id -u) = 1000 && test $(head -c 36 /proc/sys/kernel/random/boot_id | sha256sum | cut -c1-64) = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b && test $(cat /sys/class/net/wlan0/carrier) = 1 && echo E850_PC_SSH_OK'
$r=& "$env:WINDIR\System32\OpenSSH\ssh.exe" -T -F "$d\ssh_config" -o BatchMode=yes -o StrictHostKeyChecking=yes e850 $cmd
if($LASTEXITCODE -ne 0 -or $r -cne "E850_PC_SSH_OK"){throw "SSH"}
$r
Get-ChildItem $d -Filter "connection-*.log"|Sort-Object LastWriteTime -Descending|Select-Object -First 1 |ForEach-Object {Get-Content $_.FullName -Tail 6|ForEach-Object {if($_ -match " (viewer=[a-z]+|stopLine=[0-9]+|start)$"){$Matches[1]}}}
$x=@(Get-CimInstance Win32_Process -Filter "Name=`"powershell.exe`""|Where-Object {$_.CommandLine -match " -File .*Open-E850.ps1`"?$"})
"supervisor="+$x.Count
if($x.Count -eq 0 -and !(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue) -and !(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)){
 $q=Start-Process -FilePath "$PSHOME\powershell.exe" -WindowStyle Minimized -PassThru -ArgumentList @("-NoProfile","-File",("`""+$p+"`""))
 Start-Sleep -Seconds 8
 "exited="+$q.HasExited
}
"view="+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe" -and $_.MainWindowHandle -ne 0}).Count
"links="+@(Get-NetTCPConnection -RemoteAddress 127.0.0.1 -RemotePort 15990 -State Established -ErrorAction SilentlyContinue).Count
'''
r=s.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",ps],capture_output=True,timeout=34)
print(r.returncode,len(r.stderr),r.stdout.decode('ascii','replace')[:270]);assert not r.returncode and not r.stderr
PY
```

### 새 부팅 커널 기록 보존

WSL Ubuntu · SHA256 `44c582280f22ce464f19c57ae78fbbae9e3e3d9c18d7fc12ddf64482e36eaba0`

```bash
python3 -I - pair live <<'PY'
import runpy,sys,hashlib,subprocess,os,tempfile,re
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/desktop/install-remote.py')
assert hashlib.sha256(Path('tools/desktop/install-remote.py').read_bytes()).hexdigest()=='6c7008f494f3454222cb06a0c2108c5154d8ff0c4994b9c093b79ce447c8374d'
cmd=r'''set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b
f=/run/e850-platform-startup.kmsg
test -f "$f" && test ! -L "$f" && test "$(stat -c %s "$f")" -lt 524288
sha256sum "$f" | cut -c1-64
cat "$f"
printf '\n!RING_START\n'
timeout 9 python3 -I - <<'EOS'
import os,sys,time,errno
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
out=[]
try:
 for i in range(16000):
  try:b=os.read(fd,65536)
  except BlockingIOError:break
  except BrokenPipeError:
   out.append(b'!EPIPE\n')
   continue
  if not b:break
  out.append(b)
 else:raise RuntimeError('limit')
finally:os.close(fd)
v=b''.join(out)
assert 0<len(v)<2097152
sys.stdout.buffer.write(v)
EOS
'''
subprocess.run(['sh','-n'],input=cmd,text=True,check=True)
compile(cmd.split("<<'EOS'\n")[1].split('\nEOS')[0],'board','exec')
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
def number(line):return int(line.split(b',',2)[1])
if sys.argv[2]=='dry':print('SSH',len(cmd));sys.exit()
cfg=m['windows'](type('Win',(),{'POWERSHELL':'powershell.exe'}),r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=22)
assert r.returncode==0 and not r.stderr and r.stdout.count(b'\n!RING_START\n')==1
raw,b=r.stdout.split(b'\n!RING_START\n')
h0,a=raw.split(b'\n',1)
assert hashlib.sha256(a).hexdigest().encode()==h0
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-isp-start-',suffix='.kmsg',delete=False) as f:
 f.write(a);print(Path(f.name).name,len(a),h0.decode())
h=hashlib.sha256(b).hexdigest()
print('RC',r.returncode,'stderr length',len(r.stderr),'EPIPE',b.count(b'!EPIPE'))
assert r.returncode==0 and not r.stderr and b
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-isp-live-',suffix='.kmsg',delete=False) as f:
 f.write(b)
 print(Path(f.name).name,len(b),h)
rows=split(a)
assert b''.join(rows)==a and all(number(v)==i for i,v in enumerate(rows))
print('startup',len(rows))
for c in b.split(b'!EPIPE\n'):
 if not c:continue
 part=split(c)
 assert b''.join(part)==c and all(number(v)==number(part[0])+i for i,v in enumerate(part))
 print('span',number(part[0]),number(part[-1]))
 for v in part:
  i=number(v)
  if i<len(rows):assert rows[i]==v
  elif i==len(rows):rows.append(v)
  else:raise RuntimeError('kernel log gap')
for marker in [b'Kernel panic',b'EXT4-fs error',b'I/O error',b'Internal error: Oops',b'failed to enable ep0',b'usb enumeration fail',b'Exynos OTG probe synchronized',b'Binding gadget dwc3-gadget',b'OTG peripheral idle before ACM',b'ACM gadget bound',b'VBUS on for',b'__dwc3_gadget_start +++',b'__dwc3_gadget_start ---',b'high-speed config']:
 print(marker,[(number(v),int(v.split(b',')[2])) for v in rows if marker in v][:6])
assert all(number(l)==n for n,l in enumerate(rows))
print('last',number(rows[-1]),'first seen',number(split(b)[0]))
for pat in [b'failed to enable ep0',b'retry USB enumeration',b'USB_STATE_CONFIGURED|high-speed config|USB_STATE_CONNECTED',b'dwc3_gadget_reset_interrupt',b'VBUS on for|VBUS off for',b'__dwc3_gadget_start',b'13600000[.](usb|dwc3)',b'usb disconnect|connected to host']:
 hits=[(number(l),int(l.split(b',',3)[2])//1000000) for l in rows if re.search(pat,l,re.I)]
 print(pat[:16],len(hits),hits[-3:])
PY
```

### HDMI 검사 대상

WSL Ubuntu · SHA256 `cf733fb402d4b9e8227f2b4c61d65742ec8b11faea9cbf7f2cdc4302ffa452d1`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,os,re
p=P.home()/'.local/share/e850-evidence/hdmi-ready-7077xxnc/startup.py'
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8'
for i,line in enumerate(b.decode().splitlines(),1):
 if re.search(r'^def |MANIFEST|installed\(|\bmain\(|_READY|prefix|/run/|/opt/|/etc/|^    [a-z_]+\(\)',line):print(i,line[:170])
PY
```

### HDMI 원본의 안전 조건

WSL Ubuntu · SHA256 `185acb9d97f2e4d1db710f3294664b018d55ac4156000b10b746e3ce3a64a9ab`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,os,re
p=P.home()/'.local/share/e850-evidence/hdmi-ready-7077xxnc/startup.py'
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8'
for i,line in enumerate(b.decode().splitlines(),1):
 if 35<=i<=44 or 60<=i<=82 or 119<=i<=132 or 251<=i<=320:print(i,line[:300])
PY
```

### 보드 원본 보관

WSL Ubuntu · SHA256 `062625cef4af3756c8fa5d142af47e0e7ea14dd9359c8a4f8356f770cf347101`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
import ast
out=ssh(gate+"cat /opt/e850-hdmi-init/startup.py")
assert sha(out)=='e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8'
dest=P.home()/'.local/share/e850-evidence/e850-isp-current-73jfogef/hdmi.py'
with dest.open('xb') as f:f.write(out)
print(len(out),sha(out))
print(ast.literal_eval(next(l[9:] for l in out.decode().splitlines() if l.startswith('MANIFEST='))).keys())
PY
```

### 원본에서 패치 생성과 회귀

WSL Ubuntu · SHA256 `5f21d5c078c6d89683bb8c97b439778d4e007756dd6d031538c462852d2984f2`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,ast,difflib
def sha(b):return hashlib.sha256(b).hexdigest()
folder=P.home()/'.local/share/e850-evidence/e850-isp-current-73jfogef'
orig=(folder/'hdmi.py').read_bytes()
assert sha(orig)=='e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8'
source=orig.decode()
manifest=ast.literal_eval(next(l[9:] for l in source.splitlines() if l.startswith('MANIFEST=')))
doc=P('docs/archive/20261216-isp-stage_KO.md').read_text()
files=ast.literal_eval('{'+doc.rsplit('\nfiles={\n',1)[1].split('}\ndef verify():')[0]+'}')
trial={k:list(v) for k,v in files.items()}
assert len(trial)==8 and trial['e850-platform.service'][1].startswith('fa3586f4')
trial['authorized']=manifest['authorized']
chunk="""    trial=P('/opt/e850-isp-4225e64c')
    expected="""+repr(trial)+"""
    need(trial.resolve(strict=True)==trial and trial.stat().st_uid==0 and trial.stat().st_mode&0o777==0o700,'Trial folder')
    need(set(p.name for p in trial.iterdir())==set(expected),'Trial inventory')
    for n,v in expected.items():
        p=trial/n
        need(ident(p)==v and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'Trial identity '+n)
    need(unit.samefile(trial/unit.name) and ident(unit)==expected[unit.name],'Active trial binding')
    need(subprocess.check_output(['systemctl','show',unit.name,'-p','ExecStart','--value'],text=True).count(str(trial/'startup.py'))==1,'Active trial command')
    for n,v in MANIFEST.items():
        if n!=unit.name:need(ident(dest/n)==v,'Original identity '+n)
"""
old=next(l for l in source.splitlines(True) if 'Installed identity differs' in l)
assert source.count(old)==1
new=source.replace(old,chunk)
assert new.split('def bridge_preflight')[1]==source.split('def bridge_preflight')[1]
compile(new,'hdmi','exec')
hdelta=''.join(difflib.unified_diff(source.splitlines(True),new.splitlines(True),'a/startup.py','b/startup.py',n=0))
print(len(new.encode()),sha(new.encode()),sha(hdelta.encode()))
import hashlib,runpy,subprocess,tempfile
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
old=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')['tmu_worker']()
delta=Path('tools/functional-acceptance/wlan-boot/verified-storage-progress.patch').read_bytes()
assert sha(old)=='a3776ceab86cf3edc89e1c596de7f086020eeb437269b48f2844c8800bbc4b04' and sha(delta)=='1ab3fbf2d98dfa9baf473b468e9b5408644be25a1475eb1cc0a166a00be00a3e'
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder)/'worker.py';p.write_bytes(old)
 subprocess.run(['patch','--batch','--fuzz=0','--silent',str(p)],input=delta,check=True)
 updated=p.read_bytes()
assert sha(updated)=='374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14'
old=updated
delta=Path('tools/functional-acceptance/wlan-boot/thermal-evidence.patch').read_bytes()
assert sha(delta)=='b0f2eef0c3d2e36277bc2367fa88bac9585716e65cb7e4780bf1df8fe9524af5'
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder)/'worker.py';p.write_bytes(old)
 subprocess.run(['patch','--batch','--fuzz=0','--silent',str(p)],input=delta,check=True)
 updated=p.read_bytes()
assert sha(updated)=='ae18863c08ab5258ca82a6e94f43a6fe15aa69054e0137fb4f2d6212427747a0'

import difflib
prior=updated.decode()
w=prior.replace('    seen = set()\n    for zone', '    seen = set()\n    peak = 0\n    for zone').replace('            seen.add(name)', '            seen.add(name)\n            peak = max(peak, value)')
w=w.replace("    require(seen == ZONES, 'thermal zones missing')", """    require(seen == ZONES, 'thermal zones missing')
    return peak


def wait_for_phy_margin(monitor):
    # Reserve headroom before turning on the radio. Do not retry PHY activation.
    deadline = time.monotonic() + 30
    stable = 0
    while time.monotonic() < deadline:
        monitor.drain()
        peak = temperature('before_phy')
        stable = stable + 1 if peak <= 44000 else 0
        if stable >= 3:
            require(time.monotonic() < deadline, 'WLAN PHY preparation timeout')
            return
        time.sleep(1)
    raise RuntimeError('WLAN PHY margin not reached')""")
w=w.replace('    monitor.wlbt_starting = True','    wait_for_phy_margin(monitor)\n    monitor.wlbt_starting = True')
assert w.count('wait_for_phy_margin(monitor)')==2 and w.count('peak = 0')==1
wdelta=''.join(difflib.unified_diff(prior.splitlines(True),w.splitlines(True),'a/e850-wlan-boot.py','b/e850-wlan-boot.py',n=0))
print('wifi',len(w.encode()),sha(w.encode()),sha(wdelta.encode()))
compile(w,'wlan','exec')
import types,contextlib,io,os
from unittest.mock import Mock
def check(call):
 try:call()
 except RuntimeError:return
 raise AssertionError('accepted mismatch')
g={'__name__':'probe'}
exec(w,g)
now=0
def sleep(n):
 global now
 now+=n
g['time']=types.SimpleNamespace(monotonic=lambda:now,sleep=sleep)
def run(vals,bad=False,mode='enabled',missing=False):
 vals=iter(vals);m=Mock()
 def zones(pattern):
  nonlocal current
  current=next(vals)
  return [P(n) for n in sorted(g['ZONES'])[:2 if missing else 3]]
 current=0
 g['Path']=lambda x:types.SimpleNamespace(glob=zones)
 g['read']=lambda p: p.parent.name if p.name=='type' else mode if p.name=='mode' else str(current)
 with contextlib.redirect_stderr(io.StringIO()):
  if bad:check(lambda:g['wait_for_phy_margin'](m))
  else:g['wait_for_phy_margin'](m)
 return m.drain.call_count
assert run([51000,44000,45000,44000,43000,42000])==6 and run([44000]*3)==3
for t in (56000,55000,10000,4999):assert run([t],True)==1
assert run([41000],True,'disabled')==1 and run([41000],True,missing=True)==1 and run([45000]*30,True)==30
assert prior[prior.index('    monitor.wlbt_starting = True'):]==w[w.index('    monitor.wlbt_starting = True'):]
with tempfile.TemporaryDirectory() as path:
 for delta,base,expected in ((wdelta,prior,w),(hdelta,source,new)):
  p=P(path)/'test.py';p.write_text(base)
  subprocess.run(['patch','-s','--fuzz=0',str(p)],input=delta,text=True,check=True)
  assert p.read_text()==expected
def need(x,s):
 if not x:raise RuntimeError(s)
with tempfile.TemporaryDirectory() as path:
 d=P(path);v=d/'trial';v.mkdir(mode=0o700)
 for n in trial:(v/n).touch()
 unit=d/'e850-platform.service';os.link(v/unit.name,unit)
 env=dict(P=P,unit=unit,dest=d,MANIFEST=manifest,need=need,ident=lambda p: trial[p.name] if p.parent==v or p==unit else manifest[p.name],subprocess=types.SimpleNamespace(check_output=lambda *a,**k:str(v/'startup.py')))
 sample=chunk.replace("P('/opt/e850-isp-4225e64c')",'P('+repr(str(v))+')').replace('st_uid==0','st_uid=='+str(os.getuid()))
 exec('def test():\n'+sample,env);env['test']()
 unit.unlink();unit.touch();check(env['test']);unit.unlink();os.link(v/unit.name,unit)
 origid=env['ident']
 env['ident']=lambda p: [] if p==v/'fimc-is.ko' else origid(p)
 check(env['test']);env['ident']=origid
 (v/'extra').touch();check(env['test'])
print('HDMI 1+3, WLAN 2+7')
P('tools/functional-acceptance/wlan-boot/phy-margin.patch').write_text(wdelta)
P('tools/boot-stabilization/isp-hdmi-profile.patch').write_text(hdelta)
PY
```

### Wi-Fi 수정 설치와 HDMI 시험용 기동

WSL Ubuntu · SHA256 `6d523b1f96f5f8525051aa45e9192850481f34dda771b1713c473d0127c89c06`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import base64,gzip
f=runpy.run_path('tools/functional-acceptance/e850-wifi-boot-fault.py')
a=f['REPAIR_TARGET'].split('def apply():')[0].replace('before-apm-','before-phy-')
d1=Path('tools/functional-acceptance/wlan-boot/phy-margin.patch').read_text()
d2=Path('tools/boot-stabilization/isp-hdmi-profile.patch').read_text()
assert hashlib.sha256(d1.encode()).hexdigest()=='d9d0a8dae576657a1f26d6c7f6845de15f7f260862ec993aec8b74e312ea0fc4' and hashlib.sha256(d2.encode()).hexdigest()=='9a65e48cc9a7957a511ce370837547eacbc0913c0daa211ff35f3bdcfad00f9d'
a=a[:a.index('def current_kernel')]+a[a.index('def replace_worker'):]
b=r'''import time
def patch(src,diff,expected):
 lines=src.decode().splitlines(True)
 for h in reversed(re.split(r'(?m)^@@ ',diff)[1:]):
  header,body=h.split(' @@\n',1)
  start=int(header.split()[0].split(',')[0][1:])
  if not header.split()[0].endswith(',0'):start-=1
  old=[l[1:] for l in body.splitlines(True) if l.startswith('-')]
  new=[l[1:] for l in body.splitlines(True) if l.startswith('+')]
  need(lines[start:start+len(old)]==old,'anchor')
  lines[start:start+len(old)]=new
 raw=''.join(lines).encode()
 need(digest(raw)==expected,'result hash')
 compile(raw,'worker','exec')
 return raw
def checked(p,h):
 need(p.resolve(strict=True)==p and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'ownership')
 raw=p.read_bytes()
 need(digest(raw)==h,'input')
 return raw
def apply():
 need(os.geteuid()==0 and digest(Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())==BOOT,'boot')
 wp=Path('/usr/local/libexec/e850-wlan-boot.py')
 hp=Path('/opt/e850-hdmi-init/startup.py')
 wo=checked(wp,'ae18863c08ab5258ca82a6e94f43a6fe15aa69054e0137fb4f2d6212427747a0')
 ho=checked(hp,'e6f8d1a1998bdded43bb710c24890d716e8c1b091d8b8be7d7dd389fd0120aa8')
 checked(Path('/etc/systemd/system/e850-hdmi-init.service'),'eaab01c5b8ea0c333ad869847a2ab0cf6f1ba948d66de9da51bf2fb7f53f0760')
 checked(Path('/etc/systemd/system/e850-wifi.service.d/20-verified-init.conf'),'73d6e2fe50d00d5d2f58aa5286bb1f10f1aad28d28e341e5999e05e8631a0f5c')
 checked(Path('/etc/systemd/system/e850-platform.service'),'fa3586f4a672d01caef7f191de43b81841cf11f78591bf6fbe5113373076a4bf')
 w=patch(wo,d1,WH);h=patch(ho,d2,HH)
 need(wp.stat().st_nlink==1 and wp.parent.stat().st_uid==0 and not wp.parent.stat().st_mode&0o022,'wlan path')
 need(out('findmnt','-nr','-o','FSTYPE','/run')=='tmpfs','run')
 need(out('systemctl','show','e850-hdmi-init','-p','ActiveState','--value')=='failed','hdmi state')
 need(Path('/run/e850-hdmi-init.log').read_text().strip()=='STOP: Installed identity differs e850-platform.service','prior hdmi')
 need(not list(Path('/run/e850-hdmi-init').iterdir()),'earlier bridge')
 for u in ('wpa_supplicant@wlan0','e850-platform','e850-access','e850-tailscaled'):
  need(out('systemctl','is-active',u)=='active','remote')
 ns={'__name__':'wlan_check'}
 exec(w,ns)
 need(ns['root_healthy']() and ns['read']('/sys/class/net/wlan0/carrier')=='1' and ns['read']('/proc/sys/kernel/tainted')=='12288','health')
 check={'__name__':'hdmi_check'}
 exec(h.split(b'rc=1;mon=None\ntry:')[0],check)
 check['BOOT']=ns['read']('/proc/sys/kernel/random/boot_id')
 check['state']();check['check_env']();check['fresh_anchor']()
 check['log']=Path(__file__).with_name('before.kmsg')
 m=check['Monitor']()
 try:ns['wait_for_phy_margin'](m);m.drain()
 finally:m.close()
 print('OBS=GUARD_OK',flush=True)
 folder=Path('/run/systemd/system/e850-hdmi-init.service.d')
 need(not os.path.lexists(folder),'dropin')
 script=Path(__file__).with_name('hdmi.py')
 with script.open('xb') as fp:fp.write(h)
 checked(script,HH)
 replace_worker(wp,wo,w,token)
 checked(wp,WH)
 print('OBS=WLAN_INSTALLED',flush=True)
 folder.mkdir(mode=0o755)
 cfg=folder/'50-isp-trial.conf'
 with cfg.open('x') as fp:fp.write('[Service]\nExecStart=\nExecStart=/usr/bin/python3 -I '+str(script)+'\n')
 out('systemctl','daemon-reload')
 need(str(script) in out('systemctl','show','e850-hdmi-init','-p','ExecStart','--value'),'binding')
 need(str(wp) in out('systemctl','show','e850-wifi','-p','ExecStart','--value'),'worker')
 out('systemctl','--no-block','start','e850-hdmi-init')
 print('OBS=HDMI_REQUESTED')
if __name__=='__main__':
 try:apply()
 except Exception as e:
  t=e.__traceback__
  while t.tb_next:t=t.tb_next
  print('OBS=STOP:'+str(t.tb_lineno)+':'+re.sub(r'[^A-Za-z0-9_.:-]','_',str(e)[:95]))
  sys.exit(1)
'''
wh='6fb25c8e783298d4924f125cf061f8706476b606540fb116f21ea3180d3afdd5'
hh='8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'
code=f'BOOT={boot!r}\nWH={wh!r}\nHH={hh!r}\ntoken={token!r}\nd1={d1!r}\nd2={d2!r}\n'+a+b
raw=code.encode()
d={'__name__':'dry'}
exec(compile(raw,'target','exec'),d)
h0=(Path.home()/'.local/share/e850-evidence/e850-isp-current-73jfogef/hdmi.py').read_bytes()
h=d['patch'](h0,d2,hh)
assert h.count(b'rc=1;mon=None\ntry:')==1
exec(h.split(b'rc=1;mon=None\ntry:')[0],{'__name__':'dry'})
import hashlib,runpy,subprocess,tempfile
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
old=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')['tmu_worker']()
delta=Path('tools/functional-acceptance/wlan-boot/verified-storage-progress.patch').read_bytes()
assert sha(old)=='a3776ceab86cf3edc89e1c596de7f086020eeb437269b48f2844c8800bbc4b04' and sha(delta)=='1ab3fbf2d98dfa9baf473b468e9b5408644be25a1475eb1cc0a166a00be00a3e'
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder)/'worker.py';p.write_bytes(old)
 subprocess.run(['patch','--batch','--fuzz=0','--silent',str(p)],input=delta,check=True)
 updated=p.read_bytes()
assert sha(updated)=='374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14'
old=updated
delta=Path('tools/functional-acceptance/wlan-boot/thermal-evidence.patch').read_bytes()
assert sha(delta)=='b0f2eef0c3d2e36277bc2367fa88bac9585716e65cb7e4780bf1df8fe9524af5'
with tempfile.TemporaryDirectory() as folder:
 p=Path(folder)/'worker.py';p.write_bytes(old)
 subprocess.run(['patch','--batch','--fuzz=0','--silent',str(p)],input=delta,check=True)
 updated=p.read_bytes()
assert sha(updated)=='ae18863c08ab5258ca82a6e94f43a6fe15aa69054e0137fb4f2d6212427747a0'
d['patch'](updated,d1,wh)
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
stage='/run/e850-isp-service-'+token
src=stage+'/apply.py'
extra=[f'test "$(findmnt -n -o FSTYPE /run)" = tmpfs && mkdir -m 0700 {stage}']
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-isp-service-{token} --property=RuntimeMaxSec=80 /usr/bin/python3 -I {src}")
print('target',token,hashlib.sha256(raw).hexdigest())
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 새 파일·백업과 브리지 결과

WSL Ubuntu · SHA256 `fe4e91fd67d1973e07e9272e439465fb392dabb174f2e12431d9a040288a03c3`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-isp-service-30854ca3aada -o cat --no-pager|grep '^OBS='|tail -6;echo OBS=PHY:$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -c1-64);echo OBS=HDMI:$(systemctl is-active e850-hdmi-init||true);tail -7 /run/e850-hdmi-init.log|grep -E '^STOP|^AUTONOMOUS|^BRIDGE_RESULT'|cut -c1-160|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=DISPLAY:/'","echo OBS=OLD:$(sha256sum /usr/local/libexec/e850-wlan-boot.py.before-phy-30854ca3aada 2>/dev/null|cut -c1-64);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .);echo OBS=STORAGE:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LOG:$(stat -c %s /run/e850-hdmi-init.log);echo OBS=BRIDGE:$(grep -c '^BRIDGE_IO' /run/e850-hdmi-init.log||true);echo OBS=JOB:$(systemctl is-active e850-isp-service-30854ca3aada||true)"]
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 수정본의 세 장치 응답과 실제 입력 조회

WSL Ubuntu · SHA256 `f2c2eb36608e36062fba8e53f02cbd15b71742c247fcce65cd46ecb8b9975b6b`

```bash
python3 -I - live <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
target=r'''from pathlib import Path as P
import subprocess as s,os,re
def report(key,val):print("LOG="+key+"_"+str(val))
import time
dt=P('/sys/firmware/devicetree/base')
sensor=dt/'is_sensor_ov5647@36'
cam=dt/'exynos_is@14440000'
def u(p):return int.from_bytes(p.read_bytes(),'big')
assert (sensor/'setfile_name').read_bytes()==b'setfile_ov5647.bin\0'
report('id_sensor_front',str(u(sensor/'sensor_id'))+','+str(u(cam/'vender/front_sensor_id')))
dev=P('/sys/bus/platform/devices/14430000.exynos_is')
assert (dev/'of_node').resolve()==cam
report('core', (dev/'driver').resolve().name)
import fcntl,struct,stat
def health(stage):
 st=(dev/'power/runtime_status').read_text().strip()
 temp=sorted(int(x.read_text()) for x in P('/sys/class/thermal').glob('thermal_zone*/temp'))
 taint=int(P('/proc/sys/kernel/tainted').read_text())
 report(stage,','.join(map(str,[st,taint,*temp])))
 assert st=='suspended' and taint==12288 and len(temp)==3 and min(temp)>=5000 and 10000 not in temp and max(temp)<55000
 assert {(x/'type').read_text().strip() for x in P('/sys/class/thermal').glob('thermal_zone*')}=={'LITTLE0','LITTLE1','G3D'}
 assert all((x/'mode').read_text().strip()=='enabled' for x in P('/sys/class/thermal').glob('thermal_zone*'))
 assert P('/sys/class/net/wlan0/carrier').read_text().strip()=='1'
 assert P('/sys/class/udc/13600000.dwc3/state').read_text().strip()=='configured'
 fail=s.check_output(['systemctl','list-units','--failed','--no-legend','--plain'],text=True).splitlines()
 assert [r.split()[0] for r in fail]==['e850-wifi.service']
 for unit in ('e850-platform','e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
  assert s.check_output(['systemctl','is-active',unit],text=True).strip()=='active'
 assert P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0'
 assert (dev/'debug/en_dvfs').read_text().strip()=='1'
 assert P('/sys/bus/i2c/devices/7-0036/driver/module').resolve().name=='is_cis_ov5647'
 assert (sensor/'modes/mode1/common').read_bytes()[8:12]==bytes([0,0,0,30])
assert u(sensor/'sensor_id')==u(cam/'vender/front_sensor_id')==219
health('before')
f=P('/lib/firmware')
paths=[f/'updates'/os.uname().release,f/'updates',f/os.uname().release,f]
custom=P('/sys/module/firmware_class/parameters/path').read_text().strip()
if custom:paths.append(P(custom))
report('fw_custom',int(bool(custom)))
for n in ['is_lib.bin','is_rta.bin','setfile_ov5647.bin']:
 def state(p):
  try:
   q=p.stat()
   return 'found'+str(q.st_size)
  except FileNotFoundError:return 'absent'
  except PermissionError:return 'denied'
 report(n,','.join(state(p/n) for p in paths+([P('/data/vendor/camera')] if n.startswith('setfile') else [])))
nodes=[]
for n,name,mask in [(130,'i0s',0x4002002),(110,'30s',0x4002002),(170,'m0p',0x4001001)]:
 v=P('/sys/class/video4linux/video'+str(n))
 p=P('/dev')/v.name
 a=p.stat()
 assert v.joinpath('device').resolve()==dev.resolve() and stat.S_ISCHR(a.st_mode)
 assert v.joinpath('name').read_text().strip()=='exynos-is-'+name
 assert v.joinpath('dev').read_text().strip()==str(os.major(a.st_rdev))+':'+str(os.minor(a.st_rdev))
 report(v.name,'read'+str(int(os.access(p,os.R_OK)))+','+oct(stat.S_IMODE(a.st_mode)))
 nodes.append((p,name,mask))
if all(os.access(p,os.R_OK) for p,_,_ in nodes):
 for p,name,mask in nodes:
  mask |= 0x00200000
  fd=os.open(p,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
  try:
   buf=bytearray(104)
   assert fcntl.ioctl(fd,0x80685600,buf)==0
   driver,card,bus,ver,caps,dc=struct.unpack_from('=16s32s32sIII',buf)
   report(name,hex(ver)+','+hex(caps)+','+hex(dc))
   report(name+'match',int(driver.rstrip(b'\x00')==('exynos-is-'+name).encode()))
   assert driver.rstrip(b'\x00')==('exynos-is-'+name).encode() and dc==mask and caps==mask|0x80000000
  finally:os.close(fd)
  health('closed'+name)
else:raise RuntimeError('no access')
report('complete','yes')'''
compile(target,'probe','exec')
assert target.count('fcntl.ioctl(')==1 and '0x80685600' in target and '0xc008561c' not in target
assert (0x4002002|0x00200000)==0x4202002 and (0x4001001|0x00200000)==0x4201001
if __import__('sys').argv[1]=='dry':print('dry');raise SystemExit
r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',gate+'test "$(id -u)" = 1000; timeout 25 python3 -I -'],input=target.encode(),capture_output=True,timeout=35)
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-profile-',suffix='.txt',delete=False) as f:
 f.write(r.stdout+r.stderr);print(P(f.name).name,len(r.stdout+r.stderr),sha(r.stdout+r.stderr))
print(r.returncode,r.stdout.decode()[:850],r.stderr[-125:])
assert not r.returncode and not r.stderr and r.stdout.endswith(b'LOG=complete_yes\n')
PY
```

### 종료 로그와 기존 커널 구간 대조

WSL Ubuntu · SHA256 `0d8a952b540462b43cad72f2fefe293544ddd2869a21e4dc715e102e1229a7e0`

```bash
python3 -I - pair live <<'PY'
import runpy,sys,hashlib,subprocess,os,tempfile,re
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/desktop/install-remote.py')
assert hashlib.sha256(Path('tools/desktop/install-remote.py').read_bytes()).hexdigest()=='6c7008f494f3454222cb06a0c2108c5154d8ff0c4994b9c093b79ce447c8374d'
cmd=r'''set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b
f=/run/e850-platform-startup.kmsg
test -f "$f" && test ! -L "$f" && test "$(stat -c %s "$f")" -lt 524288
sha256sum "$f" | cut -c1-64
cat "$f"
printf '\n!RING_START\n'
timeout 9 python3 -I - <<'EOS'
import os,sys,time,errno
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
out=[]
try:
 for i in range(16000):
  try:b=os.read(fd,65536)
  except BlockingIOError:break
  except BrokenPipeError:
   out.append(b'!EPIPE\n')
   continue
  if not b:break
  out.append(b)
 else:raise RuntimeError('limit')
finally:os.close(fd)
v=b''.join(out)
assert 0<len(v)<2097152
sys.stdout.buffer.write(v)
EOS
'''
subprocess.run(['sh','-n'],input=cmd,text=True,check=True)
compile(cmd.split("<<'EOS'\n")[1].split('\nEOS')[0],'board','exec')
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
def number(line):return int(line.split(b',',2)[1])
if sys.argv[2]=='dry':print('SSH',len(cmd));sys.exit()
cfg=m['windows'](type('Win',(),{'POWERSHELL':'powershell.exe'}),r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=22)
assert r.returncode==0 and not r.stderr and r.stdout.count(b'\n!RING_START\n')==1
raw,b=r.stdout.split(b'\n!RING_START\n')
h0,a=raw.split(b'\n',1)
assert hashlib.sha256(a).hexdigest().encode()==h0
d=Path.home()/'.local/share/e850-evidence'
z=(d/'e850-isp-live-9f4a3u_k.kmsg').read_bytes()
assert hashlib.sha256(z).hexdigest()=='bc3d436246a77cce946203ba4ec644dd72335b0b299309a169398f9c37cab5d3' and h0.decode()=='5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'
with tempfile.NamedTemporaryFile(dir=d,prefix='e850-isp-close-',suffix='.kmsg',delete=False) as f:
 f.write(b);print(Path(f.name).name,len(b),hashlib.sha256(b).hexdigest())
rows=split(a)
for buf in [z,b]:
 for c in buf.split(b'!EPIPE\n'):
  if not c:continue
  group=split(c)
  assert b''.join(group)==c and all(number(v)==number(group[0])+i for i,v in enumerate(group))
  for r in group:
   i=number(r)
   if i<len(rows):assert rows[i]==r
   else:assert i==len(rows);rows.append(r)
print('last',len(rows)-1)
for r in rows[2383:]:
 msg=r.split(b';',1)[1].split(b'\n',1)[0]
 if re.search(rb'(?i)panic|I/O error|ext4-fs error|oops|[[]@[]]|sensor|ischain|[[]FIMC|DTP|CSIS|BUG:|WARNING: CPU:|[[]IS[]]|camera',msg):
  print(number(r),re.sub(rb'0x[0-9a-fA-F]{6,}|[0-9a-f]{12,}',b'ADDR',msg)[:100])
PY
```

### 복구한 Xfce 가상 화면 보관

WSL Ubuntu · SHA256 `772aa8a2e1b69ecba1cca7ad12bc05e2af19fa185fefc9d13e6297e31b70884d`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
def shot():
 poll=cmd.split('for app in')[0]+"""for app in xfdesktop xfce4-panel; do test "$(pgrep -xu "$(id -u)" "$app"|wc -l)" = 1;done
exec python3 -I -
"""
 r=subprocess.run(ssh(poll),input=capture.encode(),capture_output=True,timeout=16)
 print('SHOT',r.returncode,len(r.stdout),len(r.stderr))
 if r.returncode==0 and r.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
  d=Path.home()/'.local/share/e850-evidence'
  with tempfile.NamedTemporaryFile(dir=d,prefix='e850-isp-xfce-',suffix='.png',delete=False) as f:
   f.write(r.stdout);print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest(),flush=True)
 else:raise RuntimeError('desktop image absent')
if sys.argv[2]=='dry':
 print(len(cmd),len(src),len(capture));sys.exit()

shot()
PY
```

### 실제 종료 구간 재판독과 PNG CRC

WSL Ubuntu · SHA256 `c5af4a6103743eb81330840bbab908abad5ff0a03c6c8d1c122308fb2a1833db`

```bash
python3 -I -W error - <<'PY'
import re,hashlib,struct,zlib
from pathlib import Path
d=Path.home()/'.local/share/e850-evidence'
b=(d/'e850-isp-close-x26qu3br.kmsg').read_bytes()
assert hashlib.sha256(b).hexdigest()=='5e03e1bc25d56558c8e41a3c3e0f221aab2bac9e05ef9b7a8a9e8d684f212d65'
rx=re.compile(rb'(?i)panic|I/O error|ext4-fs error|oops|\[@\]|sensor|ischain|\[FIMC|DTP|CSIS|\bBUG:|WARNING: CPU:|\[IS\]|camera')
assert rx.search(b'BUG: fault') and rx.search(b'WARNING: CPU:') and not rx.search(b'slsi_rx_debug:')
hits=[]
for line in b.splitlines():
 m=re.fullmatch(rb'\d+,(\d+),\d+,[^;]+;(.*)',line)
 if m and int(m[1])>2382 and rx.search(m[2]):hits.append((int(m[1]),m[2]))
assert [i for i,v in hits]==list(range(2417,2431))
for j,tag in [(0,b'ixs'),(5,b'3aa'),(10,b'mxp')]:
 k=j+(4 if j!=10 else 3)
 assert hits[j][1].endswith(b'is_'+tag+b'_video_open')
 assert hits[k-2][1].endswith(b'[WRN]close on opening')
 assert hits[k-1][1].endswith(b'[WRN]this chain has not been opened')
 assert hits[k][1].endswith(b'is_'+tag+b'_video_close(0,0):0')
p=(d/'e850-isp-xfce-vijsfvpa.png').read_bytes()
assert hashlib.sha256(p).hexdigest()=='22b4d13a983165245a5bf539676348a4dfcde5c95e9f038837d78ee58f361627'
assert struct.unpack('>II',p[16:24])==(800,600)
i=8
while i<len(p):
 n=int.from_bytes(p[i:i+4],'big')
 assert zlib.crc32(p[i+4:i+8+n])==int.from_bytes(p[i+8+n:i+12+n],'big')
 i+=n+12
assert i==len(p)
print('QUERY_CLOSE_3_OK PNG_CRC_OK')
PY
```

### 기동 이후 종료 기록과 보고서 자료

d3164f3 기준. e850-isp-close-x26qu3br.kmsg 172793 B 5e03e1bc25d56558c8e41a3c3e0f221aab2bac9e05ef9b7a8a9e8d684f212d65. 0–2444 연속이다. 2417–2421 ISP, 2422–2426 3AA, 2427–2430 MCSC에서 매번 open 직후 조회하고 EOS 없이 닫았다. 각 구간에서 close on opening과 this chain has not been opened가 함께 발생했다. [이전 소스 대조](20261216-isp-ready_KO.md)와 3개 close 반환값 0, 전력 상태 복귀가 일치한다. 스트리밍 도중 같은 메시지가 나오면 별도 판정한다.

17:14 KST. e850-isp-xfce-vijsfvpa.png 20057 B 22b4d13a983165245a5bf539676348a4dfcde5c95e9f038837d78ee58f361627. Xvnc :90의 800×600 Xfce 화면. 패널·바탕화면과 터미널을 확인했다. 화면 시계는 08:13으로 KST와 다르다. 물리 HDMI 및 카메라 재생은 별도 검증한다. WSL 개인 폴더 보존, 원본은 공개하지 않았다.

공개 자료 추가 검색어는 `setfile_ov5647.bin` 및 `S5E3830 OV5647 PABLO`다. [96Boards 사양](https://www.96boards.org/products/compare/)에서 확인 가능한 Bayer 입력 사양만으로 렌즈별 계수나 튜닝 파일의 호환성을 판정할 수 없다. 확인한 범위에서 새 적합 파일을 확보하지 못했다. [공급자에게 필요한 입력 사양](20261216-isp-tuning_KO.md)을 유지한다.

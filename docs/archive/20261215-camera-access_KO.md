# 원격 계정의 영상 장치 접근 범위

기준 fa389ac. WSL Ubuntu에서 Windows SSH를 사용했다. 보드에 대한 stat과 sysfs 이름, 접근 권한, 부팅 파일 정보 조회다. 실제 장치 열기와 ioctl은 수행하지 않았다.

5.10 drivers/media/platform/exynos/camera/is-video.h 112행의 EXYNOS_VIDEONODE_FIMC_IS는 100이며 is-video.c 1744–1745행이 내부 번호에 이를 더해 등록한다. 첫 확인의 내부 번호 그대로인 2, 10, 11, 12, 30, 31, 32, 60, 70, 71, 72는 ABSENT였다. VC0는 실제 번호로 확인했다. 두 번째 명령은 나머지 경로에 +100을 적용했다. 신규 보드에서는 /sys/class/video4linux/video*/name으로 실제 이름을 대조하고 내부 번호를 경로로 사용하지 않는다.

| 연결 지점 | 이 보드의 video 번호 | sysfs 이름에서 exynos-is- 뒤의 문자열 |
|---|---|---|
| 센서 1 및 RAW VC0 | 102, 214 | ss1, ssdevice_idvc0 |
| 3AA | 110, 111, 112 | 30s, 30c, 30p |
| ISP | 130, 131, 132 | i0s, i0c, i0p |
| MCSC | 160, 170, 171, 172 | m0s, m0p, m1p, m2p |

권한은 모두 0660이며 SSH 일반 계정의 video 보조 그룹과 각 장치 R/W 접근을 확인했다. 기존 센서 → CSIS → WDMA → RAW 메모리와 차후 센서 → CSIS → 3AA → ISP → MCSC → 응용 창을 구분한다. 후보 경로는 파일 접근 외에 센서 바인딩, 튜닝, 노드 포맷, 버퍼, DVFS 및 실제 프레임 검증이 필요하다. Xvnc :90 → SSH 터널 → 유선 PC의 TigerVNC 연결은 응용 창을 표시하는 경로다. GUI 서비스의 PrivateTmp와 별도 프로세스의 접근 조건도 확인해야 한다.

### 부팅 파일·권한과 첫 조회

```bash
python3 -I - live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
cmd="""set -eu
test "$(id -u)" -ge 1000
test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0
test "$(uname -r)" = 5.10.157-debian-r3-g3b6b9ca51034-dirty
systemctl is-active --quiet e850-desktop@$(id -un).service
python3 -I - <<'EOFPY'
import os,stat,hashlib
from pathlib import Path
bp=Path('/boot/e850-r3-tmu-trial')
dirs=[bp,bp/'core',bp/'dvs']
files=[p for d in dirs for p in d.iterdir() if p not in dirs]
assert len(files)==20 and all(p.is_file() and not p.is_symlink() for p in files)
print('XATTR',sum(bool(os.listxattr(p,follow_symlinks=False)) for p in dirs+files))
print('FLAGS',sorted(set(o for p in files for o in [oct(p.stat().st_mode&0o7777)])))
print('KERNEL',hashlib.sha256(Path('/boot/Image-r3').read_bytes()).hexdigest())
for f in (2,10,11,12,30,31,32,60,70,71,72,214):
 n='video'+str(f)
 d=Path('/dev')/n
 if not d.exists():print(n,'ABSENT');continue
 assert stat.S_ISCHR(d.stat().st_mode)
 name=(Path('/sys/class/video4linux')/n/'name').read_text().strip()
 print(n,name,oct(d.stat().st_mode&0o777),'RW',int(os.access(d,os.R_OK|os.W_OK)))
print('GUI_RUNTIME',int(os.access('/run/e850-desktop-'+os.environ['USER'],os.R_OK|os.X_OK)))
EOFPY
"""
subprocess.run(['bash','-n','-c',cmd],check=True)
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=24)
print('SSH',r.returncode,len(r.stderr),'denied',b'Permission denied' in r.stderr)
for s in r.stdout.decode().splitlines():
 if s.startswith(('XATTR ','FLAGS ','KERNEL ','video','GUI_RUNTIME ')):print(s)
if r.returncode:sys.exit(1)
PY
```

### 실제 장치 번호 적용

```bash
python3 -I - live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
cmd="""set -eu
test "$(id -u)" -ge 1000
test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0
test "$(uname -r)" = 5.10.157-debian-r3-g3b6b9ca51034-dirty
systemctl is-active --quiet e850-desktop@$(id -un).service
python3 -I - <<'EOFPY'
import os,stat,hashlib
from pathlib import Path
for f in (102,110,111,112,130,131,132,160,170,171,172):
 n='video'+str(f)
 d=Path('/dev')/n
 if not d.exists():print(n,'ABSENT');continue
 assert stat.S_ISCHR(d.stat().st_mode)
 name=(Path('/sys/class/video4linux')/n/'name').read_text().strip()
 print(n,name,oct(d.stat().st_mode&0o777),'RW',int(os.access(d,os.R_OK|os.W_OK)))
print('ROLE',int(__import__('grp').getgrnam('video').gr_gid in os.getgroups()))
EOFPY
"""
subprocess.run(['bash','-n','-c',cmd],check=True)
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=24)
print('SSH',r.returncode,len(r.stderr),'denied',b'Permission denied' in r.stderr)
for s in r.stdout.decode().splitlines():
 if s.startswith(('XATTR ','FLAGS ','KERNEL ','video','ROLE ')):print(s)
if r.returncode:sys.exit(1)
PY
```

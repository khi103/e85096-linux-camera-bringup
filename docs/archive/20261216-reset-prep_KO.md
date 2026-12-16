
# E850-96 관리자 복구 준비

기준 c820bf2. 일반 계정으로 가능한 보존 작업과 실제 FTDI 수신 준비를 수행했다. 하드웨어 RESET, 전원 차단, POWER 시험, USB 역할 변경, eMMC 부팅 파일 교체, 영구 환경 쓰기를 수행하지 않았다. 이 문서는 정상 설치 지침과 구분한다.

## 실제 보존 범위

WSL의 ~/.local/share/e850-evidence 아래 비공개 자료다. Library 저장은 확인하지 못했다. SSH는 등록된 PC와 보드의 키로만 연결했다. 전송한 두 ZIP의 CRC와 보드에서 계산한 파일별 SHA256을 대조했다. 개인키·암호·Wi-Fi 인증 파일을 복구 자료로 수집하지 않는다.

| 자료 | 크기 B | SHA256 | 내용 |
|---|---:|---|---|
| e850-pre-recovery-ai2ce9e8.zip | 23144002 | 085581c75fae4b1a4dca582603cb9f6c1c2123e2fe74b5281dbffe12fd9e24c1 | SSH에서 34개. 원본 부팅 파일, 네트워크 설정, 서비스, GUI 구성 5개, 프로그램, 패키지, 모듈 등 |
| e850-pre-config-ugmzoyzk.zip | 4378 | bbe6bb3ebe7bb36c91af56e6eae471113d546775a43628cddc3b90dd38b20ff2 | SSH에서 14개. /proc/self/mounts, 파티션, 서비스 상태, 온도, 실제 DT 속성 5개 등 |
| e850-recovery-reference-m8ahp9a6.zip | 160200 | 3011bd0116c37fa0fffde36d5e7afcef02f40d22d8ccbd5f3ff9e7898dbd1538 | WSL 재구성 WLAN 현재본과 직전본, 이전에 확보한 환경 131072 B |

첫 수집의 /proc/mounts 심볼릭 링크는 /proc/self/mounts로 보완했다. 실행 중인 /sys/firmware/fdt 전체와 root 전용 파일은 확보하지 못했다. 일반 계정 홈에서 지정한 종류의 별도 작업 파일은 0개였다. 저장하지 않은 편집기 내용과 메모리 상태, 전체 eMMC 및 자격증명의 백업은 포함하지 않는다. Wi-Fi 기동 코드는 패치로 재구성하여 이전 설치 검증값 ae18863c…와 대조했다. 현재 보드에서 새로 읽은 사본과 구분한다. 물리 복구 전 GUI 편집 내용은 저장한다.

| SSH 원본 | 길이 B | SHA256 | CRC32 |
|---|---:|---|---|
| /boot/Image-r3 | 46926148 | 7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1 | 7ab0f2cf |
| /boot/e850-r3-tmu-trial/ov5647.dtb | 161412 | ca0efc62d1850f6a51edc82bdaa49778d5615fc28c793c778acf0fe0794d6feb | 2572fbf2 |
| /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz | 2764600 | f58a2acdd16b3ae77880ceb083e8f8eba4bcdd84f11427d087ce6824bb25a855 | aab39030 |

세 파일 모두 WSL 원본과 바이트 일치했다. 이전 환경 두 슬롯의 bootcmd는 kernel·dtb·initrd·fdt 및 booti 경로를 사용하며 saveenv를 포함하지 않는다. 현재 부팅의 저장 환경 원본은 권한상 다시 읽지 못했다. 새 U-Boot에서 실제 환경, 파티션과 CRC를 재검사한다. [동기화 후보](20261216-acm-ep0_KO.md)는 SHA256 41d7abe4…의 2767853 B를 그대로 사용한다. 같은 장치 probe의 잠금 해제와 드라이버 결합, b_idle·ID·세션을 확인한 후에만 ACM을 연결한다. 고정 지연 시간에 의존하지 않는다.

## 현장 복구 순서와 위험

1. 기존 SSH·GUI를 유지하고 작업 내용을 저장한다. 정상 재부팅이 불가능한 현재 부팅에서 새 이미지를 실행하려면 현장 개입이 필요하다. [WinLink 매뉴얼 11쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=11), [REV2.0 회로도 7쪽](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-schematics.pdf#page=7)과 [사용자 보드 사진](../REPORT_EVIDENCE_KO.md)의 실크를 대조했다. 매뉴얼 6쪽 표기와 11쪽 본문이 달라 실물 RESET SW3를 기준으로 한다.
2. 두 방법 모두 정상 종료를 건너뛰며 [ext4 저널](https://www.kernel.org/doc/html/latest/filesystems/ext4/journal.html)이 저장하지 않은 데이터를 보장하지 않는다. RESET은 외부 DC를 유지해 실제 공급 차단과 재투입, USB 쪽 잔류 전원 변수를 줄인다. 내부 전원 유지나 eMMC 무손상을 보장할 수 없다. DC 분리와 POWER 장기 누름은 이번 절차에서 제외한다. RESET도 일반 POWER 합격 시험과 별개의 강제 복구이며 사용자 명시 승인 전에는 하지 않는다.
3. DC, J1 Micro USB 데이터 케이블, 별도 FTDI UART 배선을 유지한다. Minicom과 다른 직렬 프로그램은 열지 않는다. 사용자 명령은 없다. 승인 후 제어 담당자가 같은 부팅의 SSH와 냉각·저장·서비스·작업 상태, UART 점유를 확인하고 최종 동기화 및 유휴 확인을 한다. 현재 온도 판정은 아래 현장 복구 온도 기준 정정을 따른다. 오류나 발열, 쓰기 지속 등 이상 상태에서는 진행하지 않는다.
4. 실제 WSL 제어기의 acm_external_start는 기본값이 receive_only=True이다. 아래 준비 코드는 송신 호출까지 차단한다. 승인 및 안전 확인을 마친 별도 실행에서만 receive_only=False로 호출한다. 담당자가 ACM_UART_LISTENING_90S를 실시간 확인하고 사용자에게 신호를 보낸 뒤에만 사진 기준 microSD 슬롯 오른쪽, CN7 왼쪽의 단독 RESET SW3를 한 번 짧게 눌렀다 놓는다. POWER SW2·VOL·SW1은 건드리지 않는다. 90초가 지나면 조작하지 않는다. 네트워크와 GUI는 재시작 중 일시 중단된다.
5. 새 배너와 카운트다운이 확인되면 기존 제어기가 공백 한 번과 새 프롬프트를 확인하고 검증한 저장 파일을 RAM으로 읽는다. 수정본은 YMODEM으로 RAM에만 보낸다. 부팅 후 COM12 root, 부팅 ID, 커널·ext4·온도·Wi-Fi·SSH·GUI를 확인한다. [관리자 준비](../START_HERE_KO.md)로 로컬 USB 콘솔을 유지한 채 일반 계정의 보드 전용 암호를 설정하고 SSH sudo를 검증한다. Wi-Fi 없이 쓸 수 있는 경로는 실제 검증된 로컬 ACM과 부팅 시 FTDI다. Linux에서 별도 FTDI 로그인이 필요하면 드라이버·핀·콘솔 충돌과 인증을 먼저 검토하고 실측한 뒤에만 채택한다.
6. 자동 부팅 구간을 놓치면 송신 없이 저장 부팅 진행을 관찰한다. 전송 중단이나 CRC 불일치 시 booti를 보내지 않고 추가 RESET도 하지 않는다. U-Boot가 명령 모드인지부터 확인한다. 정상 프롬프트와 환경·저장소·주소를 다시 검증한 후 기존 파일 세 개를 다시 로드해 원본 CRC 세 개와 원본 길이 0x2a2f38을 확인하는 경로로 복귀한다. 부분 전송된 RAM을 부팅하지 않는다. 부팅 후 네트워크가 없으면 UART와 ACM 증거를 먼저 보존한다. 저장소 오류나 프롬프트 소실 시 자동 재시도·강제 복구를 하지 않는다.

## 도구와 검증 결과

- [제어기](../../tools/boot-stabilization/e850-ov-functional-trial.py) 13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027. 첫 수정본 c83ddddf…에서 e850-ftdi-prepare-q77ji_01/session.log 79 B c833f6c2cdc0dbee9fa3ef0092be284d648c98a62b0ac76adc20b04677b63fa8, 00 ef 수신 때문에 중단했다. 앞선 00 56과 원인 동일 여부는 불명이다. R150 수정 후 PTY 11건 통과. 실제 e850-ftdi-prepare-zqmwyyz6/session.log 6e160c6c88455a272e80855e50cbbc73f49028b90e248cdf3881d667ba80670b. 실제 115200, 첫 1초 0 B, 다음 3초 0 B, 송신 금지, 점유 해제 확인. 현재 수신 대기 중이 아니다.
- [Windows 실행기](../../tools/desktop/Open-E850.ps1) a9484e8e6109d56af0bebbb034e295657ca673bc1c57e87e7774c60b35592b4a. -VerifyAdmin은 GUI 생성과 분리했다. 로컬 셸 모의 7건과 PowerShell 모의 4건 통과. Windows 기존 설치본 0198dab5… 유지, 뷰어·터널 각 1. 실제 보드에서 관리자 인증은 미검증이다.
- 아래 코드는 해당 부팅 및 WSL 환경의 실험 기록이다. 실제 장치에서 반복하지 않는다.

### 부팅 파일과 설정 수집

WSL Ubuntu · SHA256 `8ec5d105e9d4a877680779c6a1395f93f3f5b2ce28e80889572f7d52226d82ec`

```bash
python3 -I - live <<'PY'
from pathlib import Path as P
import subprocess as s,sys,os,tempfile,zipfile,hashlib,json,zlib
os.umask(0o077)
target=r'''
from pathlib import Path as P
import hashlib,os,stat,sys,zipfile,json,subprocess as s,re
def sha(b):return hashlib.sha256(b).hexdigest()
def boot():return sha(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode())
assert os.getuid()>=1000 and boot()=='c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86'
assert P('/sys/class/net/wlan0/carrier').read_text().strip()=='1'
assert P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0'
items={};skip=[];total=0
paths=set(map(P,['/boot/Image-r3','/boot/e850-r3-tmu-trial/ov5647.dtb','/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz','/etc/fstab','/etc/modprobe.d/e850-validation.conf','/etc/systemd/network/20-wlan0.network','/etc/systemd/system/serial-getty@ttyGS0.service.d/autologin.conf','/proc/modules','/proc/mounts','/proc/cmdline','/sys/firmware/fdt']))
for dr,pattern in [('/etc/systemd/system','e850*.service'),('/etc/systemd/network','20-wlan0.network.d/*.conf'),('/usr/local/libexec','e850*.py*'),('/opt/e850-remote','e850*.py'),('/opt/e850-desktop','e850*.py'),('/usr/local/bin','e850*'),('/usr/local/bin','ov5647*.py'),('/etc/modules-load.d','e850*.conf'),('/dev/shm','e850*acm*.gz')]:
 paths.update(P(dr).glob(pattern))
for r in [P.home(),P('/run/e850-desktop-e850/workspace')]:
 for pat in ['*.py','*.sh','*.c','*.patch','e850*.txt','e850*.json','Desktop/**/*','Documents/**/*','.config/xfce4/**/*.xml','.config/xfce4/**/*.desktop']:
  for q in r.glob(pat):
   if q.suffix.lower() in ('.py','.sh','.c','.h','.md','.patch','.txt','.json','.desktop','.xml','.png','.jpg','.raw','.nv12','.dts','.dtb','.config','.csv','.log','.cpp'):paths.add(q)
with zipfile.ZipFile(sys.stdout.buffer,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 def save(n,b,mode):
  global total
  total+=len(b)
  assert total<=100*1024**2 and n not in items and '..' not in P(n).parts
  items[n]=[len(b),sha(b),mode]
  z.writestr(n,b)
 for p in sorted(paths):
  n=str(p).lstrip('/')
  try:
   if re.search('secret|credent|password|[.]key|[.]pem|token|[.]vnc|private|wpa_supplicant',n,re.I) or p.resolve()!=p or not p.is_file() or not os.access(p,os.R_OK) or p.stat().st_size>50*1024**2:skip.append(n);continue
   b=p.read_bytes()
   if re.search(b'-----BEGIN [^\\n]*PRIVATE KEY-----|(?im:^\\s*(?:password|psk|identity)\\s*=\\s*")',b):skip.append(n);continue
   save(n,b,stat.S_IMODE(p.stat().st_mode))
  except OSError:skip.append(n)
 for k,args in [('packages',['dpkg-query','-W']),('units',['systemctl','list-unit-files','e850*','--no-pager','--no-legend']),('jobs',['systemctl','list-jobs','--no-pager','--no-legend'])]:
  save('inventory/'+k,s.check_output(args,timeout=12),0o600)
 assert boot()=='c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86'
 z.writestr('manifest.json',json.dumps([items,skip],sort_keys=True))
'''
compile(target,'target','exec')
if sys.argv[1]=='dry':sys.exit()
assert sys.argv[1]=='live'
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
base=P.home()/'.local/share/e850-evidence'
with tempfile.NamedTemporaryFile(dir=base,prefix='e850-pre-recovery-',suffix='.zip',delete=False) as f:
 p=P(f.name)
 print(p.name,flush=True)
 job=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850','timeout 120 python3 -I -'],input=target.encode(),stdout=f,stderr=s.PIPE,timeout=145)
 if job.returncode or job.stderr:print(job.returncode,len(job.stderr),job.stderr[-160:]);sys.exit(1)
with zipfile.ZipFile(p) as z:
 items,skip=json.loads(z.read('manifest.json'))
 assert len(z.namelist())==len(items)+1 and z.testzip() is None
 for n,(size,h,mode) in items.items():
  b=z.read(n)
  assert len(b)==size and hashlib.sha256(b).hexdigest()==h
  if n.startswith('boot/') or n.endswith('e850-wlan-boot.py'):print(n,size,h,hex(zlib.crc32(b)))
 print('FILES',len(items),'SKIP',len(skip),'HOME',sum(n.startswith('home/') for n in items),'SESSION',sum(n.startswith('run/') for n in items))
 print('boot omissions',[n for n in skip if n.startswith('boot/')])
 print('SHA',p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
PY
```

### 실행 상태 및 DT 보완

WSL Ubuntu · SHA256 `d2cc140f9432122112ea988eff670a94c97e75daa84493b8e5b30cee5cad1ba6`

```bash
python3 -I - live <<'PY'
from pathlib import Path as P
import subprocess as s,sys,os,tempfile,zipfile,hashlib,json,zlib
os.umask(0o077)
target=r'''
from pathlib import Path as P
import hashlib,os,stat,sys,zipfile,json,subprocess as s,re
def sha(b):return hashlib.sha256(b).hexdigest()
def boot():return sha(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode())
assert os.getuid()>=1000 and boot()=='c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86'
assert P('/sys/class/net/wlan0/carrier').read_text().strip()=='1'
assert P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0'
items={};skip=[];total=0
paths=set(map(P,['/usr/local/libexec/e850-wlan-boot.py','/run/e850-desktop-e850/workspace/.config/openbox/rc.xml','/etc/systemd/network/20-wlan0.network.d/40-remote-gateway.conf']))
for r in [P('/tmp'),P('/dev/shm'),P('/run'),P.home()]:
 for q in r.glob('e850*'):
  if q.is_dir() and q.resolve()==q and q.stat().st_uid==os.getuid():
   for pat in ['*.c','*.h','*.py','*.sh','*.diff','*.patch','*.dtb','*.raw','*.nv12','*.png','*.csv','*.service']:
    paths.update(q.glob(pat))
  elif q.suffix in ('.py','.patch','.raw','.nv12','.service','.png','.c','.sh','.dtb'):paths.add(q)
with zipfile.ZipFile(sys.stdout.buffer,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 def save(n,b,mode):
  global total
  total+=len(b)
  assert total<=100*1024**2 and n not in items and '..' not in P(n).parts
  items[n]=[len(b),sha(b),mode]
  z.writestr(n,b)
 for p in sorted(paths):
  n=str(p).lstrip('/')
  try:
   if re.search('secret|credent|password|[.]key|[.]pem|token|[.]vnc|private|wpa_supplicant',n,re.I) or p.resolve()!=p or not p.is_file() or not os.access(p,os.R_OK) or p.stat().st_size>50*1024**2:skip.append(n);continue
   b=p.read_bytes()
   if re.search(b'-----BEGIN [^\\n]*PRIVATE KEY-----|(?im:^\\s*(?:password|psk|identity)\\s*=\\s*")',b):skip.append(n);continue
   save(n,b,stat.S_IMODE(p.stat().st_mode))
  except OSError:skip.append(n)
 save("inventory/mounts",P('/proc/self/mounts').read_bytes(),0o600)
 save("inventory/partitions",P('/proc/partitions').read_bytes(),0o600)
 save("inventory/os-release",P('/etc/os-release').read_bytes(),0o600)
 save("inventory/thermal",b' '.join(t.read_bytes() for t in sorted(P('/sys/class/thermal').glob('thermal_zone*/temp'))),0o600)
 for u in ['e850-wifi','e850-access','e850-desktop@e850','e850-xfce@e850']:
  save('inventory/'+u,s.check_output(['systemctl','show','-p','ActiveState,SubState,Result,UnitFileState',u+'.service'],timeout=4),0o600)
 for node in ['model','compatible','chosen/bootargs','usb@13600000/status','uart@13820000/status']:
  p=P('/sys/firmware/devicetree/base')/node
  if p.is_file() and os.access(p,os.R_OK):save('dt/'+node,p.read_bytes(),0o600)
 assert boot()=='c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86'
 z.writestr('manifest.json',json.dumps([items,skip],sort_keys=True))
'''
compile(target,'target','exec')
if sys.argv[1]=='dry':sys.exit()
assert sys.argv[1]=='live'
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
base=P.home()/'.local/share/e850-evidence'
with tempfile.NamedTemporaryFile(dir=base,prefix='e850-pre-config-',suffix='.zip',delete=False) as f:
 p=P(f.name)
 print(p.name,flush=True)
 job=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850','timeout 120 python3 -I -'],input=target.encode(),stdout=f,stderr=s.PIPE,timeout=145)
 if job.returncode or job.stderr:print(job.returncode,len(job.stderr),job.stderr[-160:]);sys.exit(1)
with zipfile.ZipFile(p) as z:
 items,skip=json.loads(z.read('manifest.json'))
 assert len(z.namelist())==len(items)+1 and z.testzip() is None
 for n,(size,h,mode) in items.items():
  b=z.read(n)
  assert len(b)==size and hashlib.sha256(b).hexdigest()==h
  if n.startswith('boot/') or n.endswith('e850-wlan-boot.py'):print(n,size,h,hex(zlib.crc32(b)))
 print('FILES',len(items),'SKIP',len(skip),'HOME',sum(n.startswith('home/') for n in items),'SESSION',sum(n.startswith('run/') for n in items))
 print('wlan omitted', 'usr/local/libexec/e850-wlan-boot.py' in skip,'DT',sum(n.startswith('dt/') for n in items),'TEMP',z.read('inventory/thermal').split())
 print('SHA',p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
PY
```

### Wi-Fi 코드 및 이전 환경 보존

WSL Ubuntu · SHA256 `d695486321a0c2add1db081ef3f386f8a3fe8b51ef4862c5867bd0ea08719c5f`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import os,hashlib,subprocess,runpy,tempfile,zipfile
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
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

d=Path.home()/'.local/share/e850-evidence'
env=(d/'e850-itmon-boot-36d83e31d5/after-boot1-env.bin').read_bytes()
assert len(env)==131072 and sha(env)=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
for row in env.split(b'\0'):
 if row.startswith(b'bootcmd='):
  print('boot env',len(row),{k.decode():k in row for k in (b'e850_kernel',b'e850_initrd',b'e850_dtb',b'e850_fdt',b'booti',b'saveenv')})
with tempfile.NamedTemporaryFile(dir=d,prefix='e850-recovery-reference-',suffix='.zip',delete=False) as out:
 with zipfile.ZipFile(out,'w') as z:
  z.writestr('reference/after-boot1-env.bin',env)
  z.writestr('rebuilt/e850-wlan-boot.py',updated)
  z.writestr('rebuilt/e850-wlan-boot.previous.py',old)
p=Path(out.name)
with zipfile.ZipFile(p) as z:
 assert z.testzip()==None and z.read('rebuilt/e850-wlan-boot.py')==updated and z.read('reference/after-boot1-env.bin')==env
print(p.name,p.stat().st_size,sha(p.read_bytes()))
PY
```

### 첫 FTDI 준비 호출, 수신 자료로 중단

WSL Ubuntu · SHA256 `b1802b36028123516b14d8940bcb7cc82e97b6c32e4705756a71ddaf485d9a99`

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
assert ns['sha'](Path(sys.argv[1]).read_bytes())=='c83ddddf147f260214788bdf50b8254caef5c64a0519b44032354e6f512d639c'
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
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-ftdi-prepare-'))
print('PRIVATE',result.name,flush=True)
def forbid(*args,**kw):raise RuntimeError("TX prohibited")
with patch.object(a,'send',forbid),patch.object(a,'command',forbid),patch.dict(entry.__globals__,acm_ram_trial=forbid,acm_window=forbid):
 entry(f,ctx,candidate,result)
ctl.uart_guard(a,as_root=True)
print('FTDI_RELEASED',ns['sha']((result/'session.log').read_bytes()))
PY
```

### 첫 수신 원본 확인

WSL Ubuntu · SHA256 `e3be975ea17d3778ccdfb80b9c0c9c1b9e01add944fba7776655ccf25cf906d6`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib,subprocess
p=Path.home()/'.local/share/e850-evidence/e850-ftdi-prepare-q77ji_01/session.log'
y=p.read_bytes()
print(len(y),hashlib.sha256(y).hexdigest())
print([v[:110] if v.startswith(b'[HOST]') else (len(v),v.hex() if len(v)<=8 else 'kept private') for v in y.split(b'\n')][:10])
print('released',subprocess.run(['fuser','-s','/dev/ttyUSB0']).returncode)
PY
```

### 수신 구간 회귀

WSL Ubuntu · SHA256 `defe88ca95cf1ac801cf7b23d39c8a9a32debb475ad37b7936231ce2096db892`

```bash
python3 -I - <<'PY'
from pathlib import Path
import runpy,contextlib,tempfile,types,pty,os,tty,termios
from unittest.mock import patch
ns=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
fun=ns['acm_external_start']
candidate=Path.home()/'.local/share/e850-evidence/e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz'
a=types.SimpleNamespace(host_guard=lambda:None)
ctl=types.SimpleNamespace(uart_guard=lambda a,as_root:None)
r=types.SimpleNamespace(ARGS='a',FDT_ENV='b')
new={'bootargs':'a','e850_fdt':'b','e850_initrd':'ext4load mmc 0:18 8c300000 /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz && test "${filesize}" = 2a2f38'}
x=[None]*17
x[3],x[4],x[10]=r,ctl,a
ctx=[[None]*11,types.SimpleNamespace(env_check=lambda *a:[(0,5),(65536,4)]),None,x,None,new,None]
master,fd=pty.openpty()
tty.setraw(fd,termios.TCSANOW)
cfg=termios.tcgetattr(fd)
cfg[4]=cfg[5]=termios.B115200
termios.tcsetattr(fd,termios.TCSANOW,cfg)
os.set_blocking(fd,False)
f=types.SimpleNamespace(serial=lambda auto:contextlib.nullcontext(fd))
def case(start,quiet=b'',active=False):
 data=iter([start,quiet]);events=[]
 def read(fd,t):
  raw=next(data)
  a.LOG.write(raw);a.LOG.flush()
  return raw.replace(b'\0',b'')
 a.read_uart=read
 with tempfile.TemporaryDirectory() as td,patch.dict(fun.__globals__,acm_window=lambda *args:events.append('window'),acm_ram_trial=lambda *args:events.append('ram')):
  try:fun(f,ctx,candidate,Path(td),receive_only=not active)
  except RuntimeError:
   assert not events
   return 'blocked'
 return events
try:
 for start in [b'',b'\0V',b'\0\xef']:
  assert case(start)==[] and case(start,active=True)==['window','ram']
 for start,quiet in [(b'=>',b''),(b'\0xx',b''),(b'login:',b''),(b'',b'\0'),(b'\0V',b'X')]:
  assert case(start,quiet,True)=='blocked'
 print('OPEN_WINDOW_REGRESSION_OK 11')
finally:os.close(master);os.close(fd)
PY
```

### 실제 FTDI 준비와 송신 차단

WSL Ubuntu · SHA256 `1a24375cad0ec442e4fa8322a826e5e1e7667545f591ca2ca782e136e0f3453e`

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
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-ftdi-prepare-'))
print('PRIVATE',result.name,flush=True)
def forbid(*args,**kw):raise RuntimeError("TX prohibited")
with patch.object(a,'send',forbid),patch.object(a,'command',forbid),patch.dict(entry.__globals__,acm_ram_trial=forbid,acm_window=forbid):
 entry(f,ctx,candidate,result)
ctl.uart_guard(a,as_root=True)
print('FTDI_RELEASED',ns['sha']((result/'session.log').read_bytes()))
PY
```

### 관리자 확인 셸 모의

WSL Ubuntu · SHA256 `fcbcbf3811c32b8f8d64218b5461ab75ba1813b25ebe96193e38d780479bffde`

```bash
python3 -I - <<'PY'
from pathlib import Path
import re,os,subprocess as s,pty
src=Path('tools/desktop/Open-E850.ps1').read_text()
a=src.index("    $check = ")
b=src.index("    & $ssh",a)
cmd=''.join(re.findall(r"'([^']*)'",src[a:b]))
assert cmd.count('sudo -k /usr/bin/id -u')==1 and cmd.count('passwd -S')==1
s.run(['sh','-n'],input=cmd,text=True,check=True)
def run(user=1000,groups='video sudo',state='P',rc=0,uid=0,tt=True):
 prefix='id(){ if test "$1" = -u; then echo %d; else echo %s; fi; }; passwd(){ echo demo %s; }; sudo(){ echo %s; return %d; }; '%(user,groups,state,uid,rc)
 a,b=pty.openpty()
 try:
  r=s.run(['sh','-c',prefix+cmd],stdin=b if tt else s.DEVNULL,stdout=b,stderr=s.PIPE,timeout=4)
  assert not r.stderr
  if not r.returncode:assert os.read(a,80).strip()==b'E850_SSH_SUDO_UID_0'
  return r.returncode
 finally:os.close(a);os.close(b)
assert [run(),run(tt=False),run(user=0),run(groups='video sudox'),run(state='L'),run(rc=1),run(uid=1000)]==[0,41,42,43,44,45,46]
print('SSH_PTY_MOCK_OK 7')
PY
```

### Windows 실행기 분기 모의

WSL Ubuntu · SHA256 `2eb7f0d26616a66db9cf49d07fd201e6f4ac5b79f010211319a2a70ab9c8c1fb`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as s
file=s.check_output(['wslpath','-w',str(P('tools/desktop/Open-E850.ps1').resolve())],text=True).strip()
assert "'" not in file
ps=r'''
$ErrorActionPreference="Stop"
$src=[IO.File]::ReadAllText('__FILE__')
$sb=[scriptblock]::Create($src)
if(!$sb.Ast.ParamBlock.Parameters.Name.VariablePath.UserPath.Contains("VerifyAdmin")){throw "switch"}
$mock=$src.Replace('$ssh = Join-Path $env:WINDIR "System32\OpenSSH\ssh.exe"','$ssh = "Test-E850Ssh"')
if($mock -ceq $src){throw "anchor"}
function Test-E850Ssh {
 if($args[0] -ne "-tt" -or $args[-2] -ne "e850" -or $args[-1] -notmatch 'sudo -k /usr/bin/id -u' -or $args -notcontains "ClearAllForwardings=yes"){ throw "args" }
 $global:LASTEXITCODE=$global:sim
 $global:seen++
}
$global:seen=0
foreach($n in 0,44,45,255){
 $global:sim=$n
 try { & ([scriptblock]::Create($mock)) -VerifyAdmin; if($n -ne 0){throw "unexpected success"} }
 catch {if($n -eq 0 -or $_.Exception.Message -ne "SSH administrator check failed ($n)"){throw}}
}
if($global:seen -ne 4){throw "invocations"}
"WINDOWS_PS_MOCK_OK"
$d=Join-Path $env:LOCALAPPDATA E850Remote
"CurrentViewer="+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"Tunnel="+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
"LauncherUnchanged="+((Get-FileHash "$d\Open-E850.ps1").Hash -eq "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af")
'''.replace('__FILE__',file)
assert len(ps)<4000
s.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],check=True,timeout=22)
PY
```

## 현장 복구 온도 기준 정정

[이전 실험](20261216-wlan-thermal_KO.md)에서 44°C는 저장 파일 교체 또는 정상 시험 부팅 전 여유를 본 값이다. 이번 FTDI 수신과 외부 RESET 준비에서는 44°C를 중단 조건으로 사용하지 않는다. 46°C 단일 표본으로 복구 준비를 막은 해석을 정정한다. 다른 실험의 이전 결과는 보존한다.

- 실제 보드 e850-recovery-thermal-4l91da_y.txt SHA256 e3194a5e9cd15dc345a65619484df456cfd5e865686327cfa43a62c40a20f16f. 8초 동안 5회, LITTLE0/LITTLE1/G3D 최고값 45/43/41°C에서 마지막 41/41/41°C. 세 구역 enabled, ext4 오류 0.
- e850-trip-recovery-1y1r06rr.txt SHA256 b6826e9e377c0dcd5fe3608e7152f3afa2790cef8cfb2eee194f264fc0879347. 별도 표본 46/43/41°C. 세 영역 모두 step_wise, active 20·76·81·86·91·96·101°C 및 hot 115°C. 연결된 냉각 장치 현재 단계 0/11, 0/11, 0/5. [Linux thermal sysfs](https://docs.kernel.org/driver-api/thermal/sysfs-api.html) 속성을 읽었다. 표시 온도까지의 안정 동작 또는 냉각 제어 발동을 실증하지 않았다. 두 자료는 WSL 비공개이며 Library 미확인이다.
- [보드 Wi-Fi 기동 코드](../../tools/functional-acceptance/wlan-boot/e850-wlan-boot.py)의 temperature는 55000 m°C 이상에서 기동을 중단한다. 보드에 배치된 이 조건을 이번에 바꾸지 않았다. 이 상태에서 호스트만 더 높은 온도로 재시작시키면 Wi-Fi가 복귀하지 않을 수 있다.
- 사용자의 완화 요청에 따라 55°C 이상 표본 하나로 전체 작업을 종료하지 않는다. FTDI 수신·자료 보존은 독립 수행하며 정상 센서에서 일시적으로 기준을 넘으면 재시작만 보류하고 냉각 후 직전 표본으로 판정한다. 보호 해제, 센서 비정상, 지속 상승 또는 실제 결함은 별도 중단 사유다. 고온 부하 시험이나 특수 전원 전환은 하지 않았다.

### SSH로 유휴 온도와 활성 상태 확인

WSL Ubuntu · SHA256 `d547a6478de930e3db652d0cf9071c9ffe2de53fe60062bfb7f64fb7f650b14e`

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
echo LOG=udc_$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo LOG=speed_$(cat /sys/class/udc/13600000.dwc3/current_speed)
echo LOG=usb_service_$(systemctl is-active serial-getty@ttyGS0.service || true)
python3 -I - <<'END' 2>&1
from pathlib import Path as P
import subprocess as s,os,re
def report(key,val):print("LOG="+key+"_"+str(val))
import time
zones=sorted(P('/sys/class/thermal').glob('thermal_zone*'))
assert len(zones)==3 and { (q/'type').read_text().strip() for q in zones }=={'G3D','LITTLE0','LITTLE1'}
for i in range(5):
 for zone in zones:
  name=(zone/'type').read_text().strip()
  temp=int((zone/'temp').read_text())
  mode=(zone/'mode').read_text().strip()
  report(str(i)+'_'+name,str(temp)+'_'+mode)
  assert mode=='enabled' and 5000<=temp<55000 and temp!=10000
 assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
 if i<4:time.sleep(2)
END
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
"LOG=com12_"+[int]([System.IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
"LOG=pc_viewer_"+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"LOG=pc_link_"+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
compile(target.split("<<'END' 2>&1\n")[1].split('\nEND')[0],'tty','exec')
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
if sys.argv[2]=='live':
 u=Path('/sys/class/tty/ttyUSB0/device').resolve()
 usb=next((t for t in u.parents if (t/'idVendor').exists()),None)
 assert usb and (usb/'idVendor').read_text().strip()=='0403' and (usb/'idProduct').read_text().strip()=='6001' and Path('/dev/ttyUSB0').is_char_device()
 print('FTDI_0403_6001_WSL_ttyUSB0')
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[1:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-recovery-thermal-',suffix='.txt',delete=False) as f:
  f.write(p.stdout)
  print(Path(f.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

### 현재 커널의 trip 및 냉각 장치 설정 조회

WSL Ubuntu · SHA256 `d15a5f9e2cf910f39a8527e5f8942b0ea98f5606f1991707e2cc7d7bac683164`

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
echo LOG=udc_$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo LOG=speed_$(cat /sys/class/udc/13600000.dwc3/current_speed)
echo LOG=usb_service_$(systemctl is-active serial-getty@ttyGS0.service || true)
python3 -I - <<'END' 2>&1
from pathlib import Path as P
import subprocess as s,os,re
def report(key,val):print("LOG="+key+"_"+str(val))
import time
zones=sorted(P('/sys/class/thermal').glob('thermal_zone*'))
assert len(zones)==3 and { (q/'type').read_text().strip() for q in zones }=={'G3D','LITTLE0','LITTLE1'}
for zone in zones:
 name=(zone/'type').read_text().strip()
 def field(p):return p.read_text().strip() if os.access(p,os.R_OK) else 'na'
 report(name+'_state',','.join(field(zone/x) for x in ('mode','policy','temp')))
 points=sorted(zone.glob('trip_point_*_temp'),key=lambda p:int(p.name.split('_')[2]))
 report(name+'_trips',','.join(field(p.with_name(p.name[:-4]+'type'))+':'+field(p) for p in points))
 links=sorted([c for c in zone.glob('cdev*') if c.is_symlink()])
 report(name+'_cooling',','.join(sorted(set(field(c/'type')+':'+field(c/'cur_state')+':'+field(c/'max_state') for c in links))))
END
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
"LOG=com12_"+[int]([System.IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
"LOG=pc_viewer_"+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"LOG=pc_link_"+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
compile(target.split("<<'END' 2>&1\n")[1].split('\nEND')[0],'tty','exec')
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
if sys.argv[2]=='live':
 u=Path('/sys/class/tty/ttyUSB0/device').resolve()
 usb=next((t for t in u.parents if (t/'idVendor').exists()),None)
 assert usb and (usb/'idVendor').read_text().strip()=='0403' and (usb/'idProduct').read_text().strip()=='6001' and Path('/dev/ttyUSB0').is_char_device()
 print('FTDI_0403_6001_WSL_ttyUSB0')
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[1:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-trip-recovery-',suffix='.txt',delete=False) as f:
  f.write(p.stdout)
  print(Path(f.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

### 승인된 1회 RESET 직전 SSH 유휴 검사와 실제 FTDI 연결

WSL Ubuntu · SHA256 `4cf195a69d4d0e660eef968ff01ccc749e3bdb7120bb65fd6ce8ff0ce2a982b3`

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
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-ftdi-reset-'))
print('PRIVATE',result.name,flush=True)
import subprocess as s,time
P=Path
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
ctl.uart_guard(a,as_root=True)
ns['acm_payload'](candidate)
payload=r'''
from pathlib import Path as P
import subprocess as s,hashlib,time,os
def need(ok,why):
 if not ok:raise RuntimeError(why)
def read(path):return P(path).read_text().strip()
def out(*args):return s.check_output(args,timeout=6,text=True).strip()
def health():
 need(os.getuid()>=1000 and hashlib.sha256(read('/proc/sys/kernel/random/boot_id').encode()).hexdigest()=='c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86','boot')
 need(read('/sys/class/net/wlan0/carrier')=='1','wifi')
 need(read('/sys/class/udc/13600000.dwc3/state')=='not attached','UDC changed')
 need(out('systemctl','is-system-running')=='running','system')
 need(not out('systemctl','list-jobs','--no-legend','--no-pager'),'jobs')
 need(not out('systemd-inhibit','--list','--no-legend','--no-pager'),'inhibitors')
 need(not set(out('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')
 need(len(read('/proc/modules').splitlines())==77,'modules')
 for line in out('who').splitlines():need(len(line.split())>1 and line.split()[1].startswith(('ttyGS','ttyACM')),'user')
def sample():
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')
 zs=sorted(P('/sys/class/thermal').glob('thermal_zone*'))
 vals={read(z/'type'):int(read(z/'temp')) for z in zs}
 need(len(zs)==3 and set(vals)=={'LITTLE0','LITTLE1','G3D'} and all(read(z/'mode')=='enabled' for z in zs),'zones')
 need(all(5000<=v<55000 and v!=10000 for v in vals.values()),'heat')
 return list(vals.values())
health()
for i in range(3):
 print('TMU',*sample(),flush=True)
 time.sleep(1)
health()
os.sync()
def storage():
 st=read('/sys/class/block/mmcblk0/stat').split()
 return (int(st[6]),int(st[8]))
for i in range(8):
 x=storage()
 time.sleep(.6)
 y=storage()
 if x==y and y[1]==0:break
else:raise RuntimeError('ongoing writes')
print('FINAL',*sample(),'IDLE',y[0],flush=True)
'''
compile(payload,'final-target','exec')
job=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850','timeout 40 python3 -I -'],input=payload.encode(),capture_output=True,timeout=55)
(result/'last-ssh.log').write_bytes(job.stdout+job.stderr)
print('SSH',job.returncode,job.stdout[:200],job.stderr[-190:],flush=True)
assert not job.returncode and not job.stderr and re.fullmatch(rb'(TMU \d+ \d+ \d+\n){3}FINAL \d+ \d+ \d+ IDLE \d+\n',job.stdout)
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
with (result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress),patch.dict(entry.__globals__,note=signal):
 entry(f,ctx,candidate,result,receive_only=False)
print('ACM_ORDER_OK',flush=True)
PY
```

### 전송 파일 읽기 위치와 UART 단계 확인

WSL Ubuntu · SHA256 `91b08e6dcfd73fa33b8bea4a53e269263f1bc37d4a3afb20acbe781825139586`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import time,hashlib
d=Path.home()/'.local/share/e850-evidence/e850-ftdi-reset-17r5libt'
b=(d/'session.log').read_bytes()
print(len(b),int(time.time()-(d/'session.log').stat().st_mtime))
for s in Path('/proc').glob('[0-9]*/comm'):
 try:
  if s.read_text().strip()=='sb':
   for f in (s.parent/'fd').iterdir():
    if f.resolve().name=='acm-initramfs.cpio.gz':
     print('SENDER_OFFSET', (s.parent/'fdinfo'/f.name).read_text().splitlines()[0],f.stat().st_size)
 except OSError:pass
for p in [b'U-Boot 2026.01-dirty',b'Hit any key',b'=> ',b'LAN9514_RAM_FDT_READBACK_PASS',b'Ready for binary',b'Total Size',b'Starting kernel',b'failed to enable ep0',b'ACM_UART_ORDER_ONLY']:
 print(p,b.count(p))
PY
```

## 1회 복구 실행

사용자 승인 후 e850-ftdi-reset-17r5libt에서 실제 실행했다. SSH RC0, 43/43/41 → 41/41/41 → 42/42/41°C, sync 후 41/42/41°C, eMMC 쓰기 섹터 175792에서 두 표본이 같고 처리 중 I/O 0. 첫 2 B 뒤 3초 무통신과 ACM_UART_LISTENING_90S를 확인하고 사용자에게 RESET SW3 1회만 안내했다. U-Boot 진입과 환경·원본 CRC·RAM의 LAN9514 설정 확인, YMODEM 시작. 실제 수신 로그에서 Ready for binary와 로컬 sb 위치 621568/2767853 B 확인. 전송 중인 상태를 성공으로 판정하지 않는다.

## 실제 복구 결과 및 SSH 관리자 검증

27341cc 이후 2026-12-16 15:51 KST. **이번 부팅에서 ACM과 관리자 접속을 확인했다.** 기존 Wi-Fi와 원격 GUI를 다시 사용할 수 있다. 기본 부팅 파일은 그대로다. RESET에 따른 통신 중단이 있었고 GUI 뷰어는 기존 실행기로 다시 열었다. 무중단 또는 장시간 중단 후 뷰어 자동 복구 성공으로 기록하지 않는다.

- WSL 비공개 e850-ftdi-reset-17r5libt의 session.log 133888 B 559b85166c878ddc107457535d9c2cf7693359e804fcfd799da8e51d9ef0ed22, progress.log 5683 B 2775d9075801b98bf9f607ab5f943a1c9827797aa61e6f4211bb0fc56f231a9f, last-ssh.log 102 B 4879555a578d63d29765b9b857449bcbf823a1a5f11692e38d16f77d0de4cf36. YMODEM 2767853 B, RAM CRC32 217d1497, booti, CORE_BASIC_RUNTIME_PASS, systemd 및 ACM_ORDER_OK. 새 부팅 해시 a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a.
- 실제 Windows COM12 VID_1D6B&PID_0104와 보드 Linux 관리 셸. e850-platform-obs-38980808daa1.json 1e55141d8da417f24c158e0f30589f920c647525f867dbf71f20aa35d233673f. 3/3, UID 0, configured high-speed, CPU 0–7, /dev/mmcblk0p24, ext4 오류 0, recovery complete 문자열 1회, 52/51/46°C. Wi-Fi activating, 당시 모듈 76개. 재시작은 하지 않았다.
- e850-platform-obs-cf09da9bcdd9.json 9f226cc6c11d654c61825806ca98d524226eaf23301e1f16610e02196ee4ca02. 같은 부팅에서 2/2, 77개, Wi-Fi·access·tailscaled·desktop·Xfce 모두 active/success, carrier 1, 실패 서비스 0. Wi-Fi 모듈 전 49/45/41°C, PHY 후 49/49/45°C, 후속 43/40/39°C. ext4 및 EP0 오류 0.
- SSH 일반 계정으로 e850-reset-start-0i1a9fs6.kmsg 159043 B bf211e4108c5d2af10faf1ead4a1d442a4ea97a4fcf3b2f13cfc67153f6b9850 및 e850-reset-live-esrkuvgg.kmsg 172608 B c16072a298c0528ecaa2e3da95846c05108407de93c7a0ea53ca7802b5c79f6e 보존. 0–2002와 389–2416의 중복 원본이 일치하고 EPIPE·누락이 없었다. 해당 구간에 EP0 활성화 실패, 열거 재시도, I/O error, EXT4-fs error, Kernel panic, Internal error: Oops가 없었다. 이 결과로 모든 종류의 오류가 사라졌다고 판단하지 않는다. Library 미연결.

| 순서 | 커널 이벤트 | 부팅 후 초 |
|---|---|---:|
| 906 | Binding gadget dwc3-gadget | 6.474128 |
| 908 | Exynos OTG probe synchronized | 7.233992 |
| 909 | OTG peripheral idle before ACM | 7.240649 |
| 914 | ACM gadget bound | 7.251480 |
| 920 | VBUS on for | 7.345095 |
| 938–939 | __dwc3_gadget_start 시작·종료 | 7.472143–7.478526 |

유선 PC에서 등록된 키로 새 부팅 해시와 일반 UID 1000 및 Wi-Fi carrier를 확인했다. E850_PC_SSH_OK. 기존 뷰어는 연결 종료, supervisor 0. 기존 실행기 SHA256 0198dab5…로 재연결한 후 보이는 뷰어 1, 로컬 포트 15990 연결 1. Windows에 설치한 실행기는 교체하지 않았다.

[PuTTY 0.85 직렬 설정](https://the.earth.li/~sgtatham/putty/0.85/htmldoc/Chapter3.html#using-cmdline-sercfg)은 유효 서명과 기존 세션·기본 프로필 부재 확인 후 COM12 115200,8,n,1,N을 사용했다. 제목에 COM12가 없어 창 확인 첫 결과는 False였다. 실제 제목 PuTTY, 프로세스 1개, 정상 응답이었다. 사용자가 로컬 root 콘솔에서 passwd e850으로 보드 전용 암호를 직접 설정했다. 암호는 수집하지 않았다. 키 기반 SSH에서 계정 상태 L→P를 대조하고, Windows의 별도 대화형 PowerShell에서 [저장소 실행기](../../tools/desktop/Open-E850.ps1) -VerifyAdmin을 호출했다. sudo -k /usr/bin/id -u 결과가 0일 때만 성공하는 분기에서 프로세스 종료 0. 원격 root 직접 로그인과 SSH 암호 로그인을 열지 않았다. 사용자의 대화형 입력이 필요하며 자동화에 암호를 저장하지 않는다.

재현 시 [관리자 경로 설정](../START_HERE_KO.md)을 먼저 진행한다. RESET은 정상 설치 절차가 아니다. 이번에 검증한 RAM 파일과 저장본은 길이가 다르다. RAM 파일을 원래 경로에 단순 복사하면 원래 환경의 길이 검사에 실패한다. 저장본·복구본·환경 보호를 유지하고 새 기본 경로 전환과 재부팅은 별도 검증한다.

### UART 크기와 순서 표식

WSL Ubuntu · SHA256 `518b5c72539e8128a9af8d4cd03b103afdf450ad6b3d3558f427407cf8786419`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import time,hashlib
d=Path.home()/'.local/share/e850-evidence/e850-ftdi-reset-17r5libt'
b=(d/'session.log').read_bytes()
import re
for f in ['session.log','progress.log','last-ssh.log']:
 data=(d/f).read_bytes()
 print(f,len(data),hashlib.sha256(data).hexdigest())
u=b.decode('ascii','replace').replace('\r','')
for tag in ['## Total Size','## Start Addr','217d1497','Starting kernel ...','Binding gadget dwc3-gadget','Exynos OTG probe synchronized','OTG peripheral idle before ACM','ACM gadget bound','VBUS on for','__dwc3_gadget_start +++','__dwc3_gadget_start ---','failed to enable ep0','Kernel panic','ACM_UART_ORDER_ONLY','systemd[1]','CORE_BASIC_RUNTIME_PASS','EXT4-fs error']:
 print(tag,u.count(tag),u.find(tag))
PY
```

### COM12 첫 실측

WSL Ubuntu · SHA256 `b8021801fe742717e3e88491be9e2d8686f34cf412529092ac787397d328907b`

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
boot='c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=UID:$(id -u);echo OBS=BOOT:$(tr -d '\\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64);echo OBS=ACCT:$(passwd -S e850|cut -d' ' -f2);echo OBS=ACM:$(cat /sys/class/udc/13600000.dwc3/state):$(cat /sys/class/udc/13600000.dwc3/current_speed);echo OBS=CPU:$(cat /sys/devices/system/cpu/online);echo OBS=EXT4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=MODULES:$(wc -l </proc/modules)","for z in /sys/class/thermal/thermal_zone*;do echo OBS=TEMP:$(cat \"$z/type\"):$(cat \"$z/mode\"):$(cat \"$z/temp\");done;for u in e850-platform e850-wifi e850-access e850-tailscaled e850-xfce@e850;do echo OBS=UNIT:$u:$(systemctl is-active \"$u\" || true):$(systemctl show --value -p Result \"$u\");done;echo OBS=FAILED:$(systemctl list-units --failed --no-pager --no-legend|wc -l)","echo OBS=EP0:$(dmesg|grep -c 'failed to enable ep0'||true);echo OBS=MOUNT:$(findmnt -nr -o SOURCE /);echo OBS=KERNEL:$(uname -r);echo OBS=RECOVERY:$(dmesg|grep -ic 'recovery complete'||true);echo OBS=ERRORS:$(dmesg|grep -iEc 'EXT4-fs error|I/O error|SQUASHFS error|Kernel panic|soft lockup|Internal error: Oops'||true);echo OBS=WIFI:$(cat /sys/class/net/wlan0/carrier 2>/dev/null||echo unknown);echo OBS=JOURNAL:$(journalctl -b -k -o cat --no-pager|wc -l)"]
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

### Wi-Fi 기동 완료 실측

WSL Ubuntu · SHA256 `e0c2fcf935215b5ca43a0900d9350aca0ea1d4d327a67207646cac9e361eea12`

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
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["for u in e850-wifi e850-access e850-tailscaled e850-desktop@e850 e850-xfce@e850;do echo OBS=UNIT:$u:$(systemctl is-active \"$u\" || true):$(systemctl show --value -p Result \"$u\");done;echo OBS=FAILED:$(systemctl list-units --failed --no-pager --no-legend|wc -l);echo OBS=carrier:$(cat /sys/class/net/wlan0/carrier 2>/dev/null||echo unknown);echo OBS=modules:$(wc -l </proc/modules)","journalctl -b -u e850-wifi -o cat --no-pager | grep -E 'WLAN_THERMAL|WLAN_DRIVER_READY|WLAN_STOP|thermal state|WIFI_STOP' | tail -7 | sed -E 's/[^a-zA-Z0-9._:=+,-]/_/g;s/^/OBS=/';echo OBS=EP0:$(journalctl -b -k -o cat --no-pager|grep -c 'failed to enable ep0'||true);echo OBS=EXT4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=THERM:$(cat /sys/class/thermal/thermal_zone*/temp|paste -sd,);echo OBS=USER:$(id -u e850):$(passwd -S e850 | cut -d' ' -f2);echo OBS=ADMIN:$(id -nG e850|tr ' ' '\\n'|grep -cx sudo)"]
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

### Windows 별도 터미널에서 SSH 관리자 인증

WSL Ubuntu · SHA256 `8bf31db4172c76d30848987a514f442ae6061e1b661459ee4367807fc9a9368f`

```bash
python3 -I - <<'PY'
import subprocess as s
from pathlib import Path
src=Path("tools/desktop/Open-E850.ps1").resolve()
file=s.check_output(['wslpath','-w',str(src)],text=True).strip()
assert "'" not in file and '"' not in file
ps=r'''
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$f='__FILE__'
if((Get-FileHash -LiteralPath $f).Hash -ne "a9484e8e6109d56af0bebbb034e295657ca673bc1c57e87e7774c60b35592b4a"){throw "source"}
$cmd='set -eu; test $(head -c 36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64) = a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a; test $(id -u) = 1000; set -- $(LC_ALL=C passwd -S); test x${2-} = xP; echo ACCOUNT_READY'
$r=& "$env:WINDIR\System32\OpenSSH\ssh.exe" -T -F $cfg -o BatchMode=yes -o StrictHostKeyChecking=yes e850 $cmd
if($LASTEXITCODE -ne 0 -or $r -cne 'ACCOUNT_READY'){throw 'Account not ready'}
$r
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'),"-VerifyAdmin")
"Interactive SSH started"
if(!$x.WaitForExit(180000)){throw "interactive check still open"}
"Verification exit="+$x.ExitCode
if($x.ExitCode -ne 0){exit 1}
'''
ps=ps.replace('__FILE__',file)
s.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],check=True,timeout=208)
PY
```

### 새 부팅의 전체 초기 커널 구간 대조

WSL Ubuntu · SHA256 `513b1e7ba1d12aa48617c820de340b30173b2ce57622f00b35cddbdb1679d7fd`

```bash
python3 -I - pair live <<'PY'
import runpy,sys,hashlib,subprocess,os,tempfile,re
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/desktop/install-remote.py')
assert hashlib.sha256(Path('tools/desktop/install-remote.py').read_bytes()).hexdigest()=='6c7008f494f3454222cb06a0c2108c5154d8ff0c4994b9c093b79ce447c8374d'
cmd=r'''set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a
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
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-reset-start-',suffix='.kmsg',delete=False) as f:
 f.write(a);print(Path(f.name).name,len(a),h0.decode())
h=hashlib.sha256(b).hexdigest()
print('RC',r.returncode,'stderr length',len(r.stderr),'EPIPE',b.count(b'!EPIPE'))
assert r.returncode==0 and not r.stderr and b
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-reset-live-',suffix='.kmsg',delete=False) as f:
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

### 기존 PuTTY 확인

Windows PowerShell

```powershell
$ErrorActionPreference="Stop"
$f=Join-Path $env:ProgramFiles "PuTTY\putty.exe"
$p="HKCU:\Software\SimonTatham\PuTTY\Sessions\Default%20Settings"
"PuttyVersion="+(Get-Item -LiteralPath $f).VersionInfo.FileVersion
"Signature="+(Get-AuthenticodeSignature -FilePath $f).Status
"ExistingPuTTY="+@(Get-Process -Name putty -ErrorAction SilentlyContinue).Count
if(Test-Path -LiteralPath $p){
 $o=Get-ItemProperty -LiteralPath $p
 "LogOff="+([int]$o.LogType -eq 0)
 "EchoAuto="+($o.LocalEcho -eq 2)
 "EditAuto="+($o.LocalEdit -eq 2)
}else{"NoProfile"}
"COM12="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
```

### SSH와 GUI 재연결 및 로컬 콘솔 열기

Windows PowerShell

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$p=Join-Path $d Open-E850.ps1
if((Get-FileHash $p).Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){ throw "launcher" }
$cmd='test $(id -u) = 1000 && test $(head -c 36 /proc/sys/kernel/random/boot_id | sha256sum | cut -c1-64) = a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a && test $(cat /sys/class/net/wlan0/carrier) = 1 && echo E850_PC_SSH_OK'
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

$ErrorActionPreference="Stop"
$f=Join-Path $env:ProgramFiles "PuTTY\putty.exe"
$p="HKCU:\Software\SimonTatham\PuTTY\Sessions\Default%20Settings"
"PuttyVersion="+(Get-Item -LiteralPath $f).VersionInfo.FileVersion
"Signature="+(Get-AuthenticodeSignature -FilePath $f).Status
"ExistingPuTTY="+@(Get-Process -Name putty -ErrorAction SilentlyContinue).Count
if(Test-Path -LiteralPath $p){
 $o=Get-ItemProperty -LiteralPath $p
 "LogOff="+([int]$o.LogType -eq 0)
 "EchoAuto="+($o.LocalEcho -eq 2)
 "EditAuto="+($o.LocalEdit -eq 2)
}else{"NoProfile"}
"COM12="+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
if(!(Test-Path -LiteralPath $p) -and (Get-AuthenticodeSignature -FilePath $f).Status -eq "Valid" -and !(Get-Process -Name putty -ErrorAction SilentlyContinue)){
 $acm=@(Get-PnpDevice -PresentOnly -Class Ports|Where-Object {$_.Status -eq "OK" -and $_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)$"})
 if($acm.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){throw "ACM"}
 $term=Start-Process -FilePath $f -ArgumentList @("-serial","COM12","-sercfg","115200,8,n,1,N") -PassThru
 Start-Sleep -Seconds 2
 $term.Refresh()
 "PuTTYwindow="+(!$term.HasExited -and $term.MainWindowHandle -ne 0 -and $term.MainWindowTitle -match "COM12")
}
```

### 창 제목 및 연결 상태 대조

Windows PowerShell

```powershell
$pp=@(Get-Process -Name putty -ErrorAction SilentlyContinue)
"PuTTY_count="+$pp.Count
foreach($pr in $pp){"HasWindow="+($pr.MainWindowHandle -ne 0); "Title="+($pr.MainWindowTitle -replace "[^\w \-\.:]","_");"Responding="+$pr.Responding}
"Viewer="+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.MainWindowHandle -ne 0}).Count
"Links="+@(Get-NetTCPConnection -RemoteAddress 127.0.0.1 -RemotePort 15990 -State Established -ErrorAction SilentlyContinue).Count
```

### 복구 부팅에서 준비 전후의 카메라 오류 구분

WSL Ubuntu · SHA256 `236bd5fe71b548a6ce6d6337ea415fbbe194edd228e678c666cc6717c9e70217`

```bash
python3 -I - <<'PY'
import re,hashlib
from pathlib import Path
d=Path.home()/'.local/share/e850-evidence'
def read(n,h):
 b=(d/n).read_bytes()
 assert hashlib.sha256(b).hexdigest()==h
 z=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
 assert b''.join(z)==b
 return {int(l.split(b',')[1]):l for l in z}
a=read('e850-reset-start-0i1a9fs6.kmsg','bf211e4108c5d2af10faf1ead4a1d442a4ea97a4fcf3b2f13cfc67153f6b9850')
b=read('e850-reset-live-esrkuvgg.kmsg','c16072a298c0528ecaa2e3da95846c05108407de93c7a0ea53ca7802b5c79f6e')
assert all(a[i]==b[i] for i in a.keys()&b.keys())
a.update(b)
assert list(a)==list(range(2417))
def select(v):return [n for n,b in a.items() if v in b]
core,=select(b'E850_CAMERA_CORE_READY')
sensor,=select(b'E850_CAMERA_SENSOR_READY')
cis,=select(b'OV5647 bound to sensor')
ids=select(b'is_resource_open is fail(-11)')
print('core,sensor,cis',core,sensor,cis,'before core',len([n for n in ids if n<core]),'before sensor',len([n for n in ids if core<n<sensor]),'later',len([n for n in ids if n>=sensor]))
for term in [b'failed to read out thermal zone',b'Failed to get power coeff from ECT',b'Failed to read regdb freq_ranges',b'is_vender_dt is fail',b'failed to register cpuidle driver',b'ITMON probe',b'itmon_probe',b'itmon probed',b'failed to enable ep0',b'EXT4-fs error']:
 print(term,select(term))
PY
```

c157a68 이후 실측 범위는 seq 0–2416이다. is_resource_open의 -11은 코어 준비 1925 이전 23건, 센서 준비 1952 이전 추가 5건, 그 이후 0건이다. r3-residual-ov5647의 drivers/media/platform/exynos/camera/is-resourcemgr.c 1618–1631에서 두 준비 조건에 대해 -EAGAIN을 반환한다. OV5647 결합은 1970이다. 이 구간에서 준비 후 같은 오류의 지속은 확인되지 않았다. 정상 프레임을 입증하는 자료는 아니다. 별도 1673–1684의 chain 및 vendor DT 속성 -22는 실제 적용 모드별 영향 확인이 필요하다.

TMU 초기 읽기 실패 6건은 959–1005, ECT 냉각 전력계수 조회 실패 2건은 1078·1091이다. 이후 활성 상태와 실제 온도, 냉각 연결을 확인했다. 2314의 regdb 조회 실패 시 r3의 drivers/net/wireless/scsc/mgt.c 893–902에 펌웨어 국가 목록 조회 분기가 있다. 연결 성공과 regdb 파서 문제를 구분한다. 247의 cpuidle은 기존 cpuidle.off=1 구성과 함께 해석한다. 별도 ABOX 음원 파일과 CP 모뎀 진단은 현재 과제 범위의 독립 시험 대상이 아니다. 어떤 오류도 일괄 무시하지 않는다.

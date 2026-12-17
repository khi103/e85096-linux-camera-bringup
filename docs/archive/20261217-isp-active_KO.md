
# OV5647 ISP 시험 부팅에서 영상 경로 연결

[직전 시험 부팅과 검증](20261217-isp-integration_KO.md)에서 이어진 일회성 실측 기록이다. 부팅 해시·고정 경로·버전은 해당 시점 증거다. 다른 보드에 그대로 실행하지 않는다. 민감한 원문은 비공개 WSL 증거 폴더에 둔다.

### 현재 부팅의 저장 여유와 영상 노드 확인

WSL Ubuntu · SHA256 `baef9384431a89dc77ccf97a833446722b71f2a8611fcb0945db963ca34bed0a`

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
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for p in /var/cache/apt/archives /var/lib/apt/lists /var/log/journal /var/log /opt/e850-isp-32dcebb7-c46d27f2 /var/cache/man /var/cache/fontconfig /tmp;do if test -d \"$p\";then echo OBS=SIZE:$p:$(du -skx \"$p\" 2>/dev/null|awk '{print $1}');fi;done;echo OBS=FREE:$(df -k --output=avail /|tail -1|tr -d ' ');echo OBS=ROOT:$(findmnt -n -o SOURCE -T /);echo OBS=LOG:$(journalctl --disk-usage|tr -c 'A-Za-z0-9.' _)","for n in 102 214 120 122 130 170 160;do p=/sys/class/video4linux/video$n; test -e \"$p\" && echo OBS=NODE:$n:$(cat $p/name):$(cat $p/dev)||echo OBS=MISSING:$n;done; for p in /data/vendor/camera /lib/firmware /lib/firmware/updates;do test ! -d \"$p\" || echo OBS=FW_DIR:$p:$(stat -c %a.%u.%g \"$p\");done; echo OBS=CAMERA_IDLE:$(systemctl show -p ConditionResult --value e850-camera@e850);echo OBS=FILES:$(df -k --output=avail /run|tail -1|tr -d ' ')"]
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

### 14:08 KST 결과

시험 부팅 c58a9e26…에서 일곱 노드 등록 확인. eMMC 가용 254020 KiB로 다음 재부팅 기준 미달. 다음은 복구본과 로그를 보존한 공간 확보 및 RAM에서 ISP 진입 준비다. a403e1c 뒤 COM12 root 3/3. 온도 46/45/44°C, p24 오류 0, /run 747212 KiB. exynos-is- 접두사 아래 102 ss1, 214 ssdevice_idvc0, 120 31s, 122 31p, 130 i0s, 170 m0p, 160 m0s 순으로 확인했다. 기존 앱 ConditionResult=no. 영구 저널 173004 KiB, 패키지 캐시 12 KiB. e850-platform-obs-11ae3d175500.json SHA256 a6b21806735ebd5bafb7049722377aad3ec201d95ae1b141d75a3932803f18a7. 실제 센서 개방 전이며 노드 등록만 확인했다.

guard12 → guard13 · SHA256 `4e0a0b8681409d982bededcace1c09a51f4af7eacfdd71ad134c91da68f76c73`

```diff
--- guard12
+++ guard13
@@ -12,3 +12,3 @@
 guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
-extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for p in /var/cache/apt/archives /var/lib/apt/lists /var/log/journal /var/log /opt/e850-isp-32dcebb7-c46d27f2 /var/cache/man /var/cache/fontconfig /tmp;do if test -d \"$p\";then echo OBS=SIZE:$p:$(du -skx \"$p\" 2>/dev/null|awk '{print $1}');fi;done;echo OBS=FREE:$(df -k --output=avail /|tail -1|tr -d ' ');echo OBS=ROOT:$(findmnt -n -o SOURCE -T /);echo OBS=LOG:$(journalctl --disk-usage|tr -c 'A-Za-z0-9.' _)","for n in 102 214 120 122 130 170 160;do p=/sys/class/video4linux/video$n; test -e \"$p\" && echo OBS=NODE:$n:$(cat $p/name):$(cat $p/dev)||echo OBS=MISSING:$n;done; for p in /data/vendor/camera /lib/firmware /lib/firmware/updates;do test ! -d \"$p\" || echo OBS=FW_DIR:$p:$(stat -c %a.%u.%g \"$p\");done; echo OBS=CAMERA_IDLE:$(systemctl show -p ConditionResult --value e850-camera@e850);echo OBS=FILES:$(df -k --output=avail /run|tail -1|tr -d ' ')"]
+extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","echo OBS=FW:$(stat -c %a.%u.%g /sys/module/firmware_class/parameters/path):$(cat /sys/module/firmware_class/parameters/path);echo OBS=SHM:$(df -k --output=avail /dev/shm|tail -1|tr -d ' ');set -- /var/log/journal/*/system@*.journal; if test -f \"$1\";then echo OBS=OLD:$#:$(stat -c %b \"$@\"|awk '{a+=$1}END{print a}'):$(journalctl --file=\"$1\" --header|awk '/State:/{print $2;exit}');fi;echo OBS=FALLOC:$(command -v fallocate);echo OBS=SPARE:$(stat -fc %f.%a.%s /boot)","for p in /var/cache/* /var/backups /usr/lib/debug /usr/share/doc /opt/e850-* /usr/share/locale /boot/*;do if test -d \"$p\";then a=$(du -skx \"$p\"|awk '{print $1}');if test \"$a\" -gt 2000;then echo OBS=SIZE:\"$p\":$a;fi;fi;done; echo OBS=JOURNAL:$(find /var/log/journal -name '*.journal*' -type f|wc -l)","python3 -IB -c 'import glob,os; js=sorted(glob.glob(\"/var/log/journal/*/system@*.journal\"),key=os.path.getmtime);print(\"OBS=BYTES:\"+str(sum(os.stat(j).st_size for j in js)));print(\"OBS=ZERO4K:\"+str(sum(b.count(bytes(4096)) for j in js[:6] for b in [open(j,\"rb\").read()])));print(\"OBS=BLOCKS:\"+str(sum(os.stat(j).st_blocks for j in js[:6])))'"]
 lines=[];marks=[]
```

### 14:09 KST 결과

펌웨어 기본 경로 /lib/firmware, sysfs 0644 root, /dev/shm 1873060 KiB를 확인했다. 보존 대상과 비활성 저널의 여유를 분리한다. 6744ef1 뒤 e850-platform-obs-cf407c55f42c.json 933ec9bdaa43b705bfc9ae4557d3b37b4774e445ed2bfd54033035603c17b055. COM12 네 요청 통과, 47/45/45°C. 루트의 일반 가용 블록은 4096 B × 63505개다. 영구 저널 29개 중 system@*.journal 7개 합계 50759696 B. 오래된 여섯 개의 연속 4 KiB 0 패턴 1130개는 실제 회수량이 아니다. 현재 원격 접속이 사용하는 /opt/e850-remote 및 /boot, /opt 복구 자료는 보존한다.

### 과거 .journal~ 파일과 희소 복제본의 WSL 대조

WSL Ubuntu · SHA256 `a6f49e30a069d88610f9c4ba8b6f577dec9fc4696cfcbb31bf6294183ca99cfd`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,fcntl,os,stat,subprocess,tempfile,time,sys,shutil
Mi=2**20
def need(x):
 if not x:raise RuntimeError('guard')
def stable(a):
 return (a.st_dev,a.st_ino,a.st_size,a.st_blocks,a.st_ctime_ns,a.st_mtime_ns,a.st_mode,a.st_nlink,a.st_uid,a.st_gid)
def metadata(p):
 s=p.lstat()
 return (s.st_size,s.st_uid,s.st_gid,s.st_mode,s.st_mtime_ns,{k:os.getxattr(p,k) for k in os.listxattr(p)})
def sync(p):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
def digest(p):return hashlib.sha256(p.read_bytes()).digest()
def closed(p):
 if not p.name.endswith('.journal~'):return False
 s=p.lstat()
 return stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid() and not s.st_mode&0o022 and p.resolve()==p and s.st_size<=32*Mi and time.time()-s.st_mtime>300
def sparse(p,check,copy=subprocess.run):
 need(closed(p))
 with p.open('rb') as f,tempfile.TemporaryDirectory(prefix='.pack-',dir=p.parent) as root:
  fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
  s=os.fstat(f.fileno())
  need(stable(s)==stable(p.lstat()))
  old=digest(p)
  tmp=P(root)/'sparse'
  check()
  copy(['cp','-a','--sparse=always','--reflink=never','--',str(p),str(tmp)],check=True,timeout=8)
  sync(tmp)
  need(tmp.lstat().st_nlink==1 and stat.S_ISREG(tmp.lstat().st_mode))
  need(metadata(tmp)==metadata(p) and digest(tmp)==old)
  gain=(s.st_blocks-tmp.lstat().st_blocks)*512
  if gain<Mi:return 0,old
  check()
  need(stable(s)==stable(p.lstat()) and closed(p))
  os.replace(tmp,p)
  sync(p.parent)
  need(digest(p)==old)
  return gain,old
def check():
 need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0')
 need(P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0')
 z=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))
 need(len(z)==3)
 for a in z:
  t=int((a/'temp').read_text())
  need(5000<=t<76000 and t!=10000 and (a/'mode').read_text().strip()=='enabled')
 need(shutil.disk_usage('/boot').free>=200*Mi)
def main():
 check()
 d=P('/var/log/journal')
 need(os.geteuid()==0 and d.stat().st_dev==P('/boot').stat().st_dev and d.resolve()==d)
 files=sorted(d.glob('*/*.journal~'))
 need(len(files)==16)
 done=gain=0
 seq=hashlib.sha256()
 for p in files:
  need(p.parent.stat().st_uid==0 and not p.parent.stat().st_mode&0o022)
  if not closed(p):continue
  n,h=sparse(p,check)
  seq.update(h)
  if n:
   done+=1;gain+=n
  if shutil.disk_usage('/boot').free>=280*Mi:break
 check()
 print('SPARSE',done,gain,shutil.disk_usage('/boot').free,seq.hexdigest(),flush=True)

with tempfile.TemporaryDirectory() as td:
 d=P(td)
 p=d/'archive.journal~';active=d/'system.journal'
 p.write_bytes(b'a'*4096+bytes(3*Mi)+b'X'+bytes(Mi))
 active.write_text('unchanged')
 os.chmod(p,0o640)
 os.utime(p,(time.time()-600,)*2)
 os.setxattr(p,'user.fixture',b'ok')
 assert not closed(active) and closed(p)
 link=d/'link.journal~';link.symlink_to(p)
 assert not closed(link)
 hard=d/'hard.journal~';os.link(p,hard)
 assert not closed(p);hard.unlink()
 def corrupt(args,**kwargs):
  subprocess.run(args,**kwargs)
  with open(args[-1],'r+b') as f:f.write(b'b')
 def abort():raise RuntimeError('guard')
 h=digest(p);m=metadata(p);s=stable(p.lstat())
 for test in [lambda:sparse(p,lambda:None,corrupt),lambda:sparse(p,abort)]:
  try:test();raise AssertionError
  except RuntimeError:pass
  assert stable(p.lstat())==s
 n,got=sparse(p,lambda:None)
 assert n>=3*Mi and h==got and metadata(p)==m and digest(p)==h and active.read_text()=='unchanged'
 assert sparse(p,lambda:None)[0]==0
 print('OK',n,oct(p.stat().st_mode),active.read_text())
PY
```

### 기존 COM12 전송으로 p24의 비활성 .journal~ 저장 공간만 정리

WSL Ubuntu · SHA256 `bc70a774290357a875f92ebe75605c2b3b660e83bdffe511067d76ab918e4f5d`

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
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
pr="from pathlib import Path as P\nimport hashlib,fcntl,os,stat,subprocess,tempfile,time,sys,shutil\nMi=2**20\ndef need(x):\n if not x:raise RuntimeError('guard')\ndef stable(a):\n return (a.st_dev,a.st_ino,a.st_size,a.st_blocks,a.st_ctime_ns,a.st_mtime_ns,a.st_mode,a.st_nlink,a.st_uid,a.st_gid)\ndef metadata(p):\n s=p.lstat()\n return (s.st_size,s.st_uid,s.st_gid,s.st_mode,s.st_mtime_ns,{k:os.getxattr(p,k) for k in os.listxattr(p)})\ndef sync(p):\n fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\ndef digest(p):return hashlib.sha256(p.read_bytes()).digest()\ndef closed(p):\n if not p.name.endswith('.journal~'):return False\n s=p.lstat()\n return stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid() and not s.st_mode&0o022 and p.resolve()==p and s.st_size<=32*Mi and time.time()-s.st_mtime>300\ndef sparse(p,check,copy=subprocess.run):\n need(closed(p))\n with p.open('rb') as f,tempfile.TemporaryDirectory(prefix='.pack-',dir=p.parent) as root:\n  fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)\n  s=os.fstat(f.fileno())\n  need(stable(s)==stable(p.lstat()))\n  old=digest(p)\n  tmp=P(root)/'sparse'\n  check()\n  copy(['cp','-a','--sparse=always','--reflink=never','--',str(p),str(tmp)],check=True,timeout=8)\n  sync(tmp)\n  need(tmp.lstat().st_nlink==1 and stat.S_ISREG(tmp.lstat().st_mode))\n  need(metadata(tmp)==metadata(p) and digest(tmp)==old)\n  gain=(s.st_blocks-tmp.lstat().st_blocks)*512\n  if gain<Mi:return 0,old\n  check()\n  need(stable(s)==stable(p.lstat()) and closed(p))\n  os.replace(tmp,p)\n  sync(p.parent)\n  need(digest(p)==old)\n  return gain,old\ndef check():\n need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0')\n need(P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0')\n z=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(z)==3)\n for a in z:\n  t=int((a/'temp').read_text())\n  need(5000<=t<76000 and t!=10000 and (a/'mode').read_text().strip()=='enabled')\n need(shutil.disk_usage('/boot').free>=200*Mi)\ndef other_handle(p):\n for fd in P('/proc').glob('[0-9]*/fd/*'):\n  try:\n   if os.readlink(fd)==str(p):return True\n  except (FileNotFoundError,ProcessLookupError):pass\n return False\ndef main():\n check()\n d=P('/var/log/journal')\n need(os.geteuid()==0 and d.stat().st_dev==P('/boot').stat().st_dev and d.resolve()==d)\n files=sorted(d.glob('*/*.journal~'))\n need(len(files)==16)\n done=gain=0\n seq=hashlib.sha256()\n for p in files:\n  need(p.parent.stat().st_uid==0 and not p.parent.stat().st_mode&0o022)\n  if not closed(p) or other_handle(p):continue\n  n,h=sparse(p,check)\n  seq.update(h)\n  if n:\n   done+=1;gain+=n\n  if shutil.disk_usage('/boot').free>=280*Mi:break\n check()\n print('SPARSE',done,gain,shutil.disk_usage('/boot').free,seq.hexdigest(),flush=True)\nif __name__=='__main__':main()"
compile(pr,'entry','exec')
import gzip,base64
raw=pr.encode()
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-sparse-'+token+'/check.py'
job='e850-isp-sparse-'+token
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=90 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src}')
extra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*4)
extra.append("journalctl -b -u "+job+" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -10|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show "+job+" -p ExecMainStatus --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
print('UNIT',token)
extra.insert(0,"test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)")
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

guard13 → guard14 · SHA256 `4e4f25ed2396832bfe8ad2d98fa18d18df44ea2a643b515ec683d4bbef16c0e9`

```diff
--- guard13
+++ guard14
@@ -12,3 +12,3 @@
 guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
-extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","echo OBS=FW:$(stat -c %a.%u.%g /sys/module/firmware_class/parameters/path):$(cat /sys/module/firmware_class/parameters/path);echo OBS=SHM:$(df -k --output=avail /dev/shm|tail -1|tr -d ' ');set -- /var/log/journal/*/system@*.journal; if test -f \"$1\";then echo OBS=OLD:$#:$(stat -c %b \"$@\"|awk '{a+=$1}END{print a}'):$(journalctl --file=\"$1\" --header|awk '/State:/{print $2;exit}');fi;echo OBS=FALLOC:$(command -v fallocate);echo OBS=SPARE:$(stat -fc %f.%a.%s /boot)","for p in /var/cache/* /var/backups /usr/lib/debug /usr/share/doc /opt/e850-* /usr/share/locale /boot/*;do if test -d \"$p\";then a=$(du -skx \"$p\"|awk '{print $1}');if test \"$a\" -gt 2000;then echo OBS=SIZE:\"$p\":$a;fi;fi;done; echo OBS=JOURNAL:$(find /var/log/journal -name '*.journal*' -type f|wc -l)","python3 -IB -c 'import glob,os; js=sorted(glob.glob(\"/var/log/journal/*/system@*.journal\"),key=os.path.getmtime);print(\"OBS=BYTES:\"+str(sum(os.stat(j).st_size for j in js)));print(\"OBS=ZERO4K:\"+str(sum(b.count(bytes(4096)) for j in js[:6] for b in [open(j,\"rb\").read()])));print(\"OBS=BLOCKS:\"+str(sum(os.stat(j).st_blocks for j in js[:6])))'"]
+extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","python3 -IB -c 'import glob,os;js=glob.glob(\"/var/log/journal/*/*.journal*\");t=[(\"old\",[j for j in js if j.endswith(\".journal\") and \"@\" in j]),(\"tilde\",[j for j in js if j.endswith(\"~\")]),(\"live\",[j for j in js if \"@\" not in j and j.endswith(\".journal\")])];print(\"\\n\".join(\"OBS=JR:%s:%s:%s:%s:%s\"%(k,len(a),sum(os.stat(j).st_blocks for j in a),sum(os.stat(j).st_size for j in a),sum(b.count(bytes(4096)) for j in a for b in [open(j,\"rb\").read()])) for k,a in t))'","for p in /var/log/journal/*/*@*.journal; do test -f \"$p\" || continue; echo OBS=STATE:$(journalctl --file=\"$p\" --header|awk '/State:/{print $2;exit}'):$(stat -c %s.%b.%h.%a.%u \"$p\");done;echo OBS=FREE:$(df -k --output=avail /boot|tail -1|tr -d ' ')"]
 lines=[];marks=[]
```

### 14:12 KST 결과

활성 저널과 일반 보관 저널은 그대로 둔다. 과거 .journal~ 사본의 데이터와 속성이 같을 때만 희소 파일로 교체한다. 9c3d7c9 뒤 COM12 rc 0. 46/46/45°C. e850-platform-obs-31f9f3d11384.json 5a96ad818a518da91cc1d2d05d69571e70491ae8919e1655e912c3a4ce43e220. 정상 보관 11개, 현재 2개, .journal~ 16개. 후자의 논리 크기 150994944 B, 할당 204336 섹터. WSL ext4 대역에서 활성 파일 제외, 링크 차단, 손상 주입·중단 시 원본 유지, 데이터 SHA256과 소유권·모드·mtime·xattr 일치, 4194304 B 회수, 두 번째 무변경. 원본의 inode 및 ctime은 교체 시 바뀐다. 원본 경로를 그대로 사용하고 전체 내용은 유지한다. 열린 파일은 제외한다. 실물 실행 전 12개 명령 최대 912자, bash 구문·압축 왕복·컴파일 확인.

### 14:12 KST 결과

시험 부팅 c58a9e26…의 eMMC 가용 292040 KiB로 256 MiB 복구 기준 충족. 다음은 기존 일회 촬영기와 실제 모듈·입력의 결합이다. 55ad18b의 동일 명령 COM12 12/12, 47/46/45°C, systemd 작업 rc 0. 과거 .journal~ 여섯 개에서 원문과 속성 대조 후 38936576 B 회수했다. 원문 해시열 SHA256 b501ad956d27c5350a4edec51329b573e22718115273ab3049c05a907deba1c3. 사후 가용 299053056 B. e850-platform-obs-b2380f08c520.json SHA256 2b88ee5078607b9ad3fbaae06539851e7ab29ce9c784a758cb4f2207ec4951f1. 영구 로그 삭제, 부팅 파일·커널 및 열 보호 변경 없음.

### NV12 수집기와 중립 제어 세트 조립의 초기 경로 오류

WSL Ubuntu · SHA256 `2a86bcfc62b32d7c2fa87dc58f4b2d66723275aac315afc9f2e1de1a172d131e`

```bash
set -eu
python3 -I - dry <<'PY'
from pathlib import Path as P
import ctypes,hashlib,subprocess,os,sys,json,struct,runpy,tempfile
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
d=P.home()/'.local/share/e850-evidence'
p=P('tools/desktop')
lib=P('/tmp/e850-isp-preview-1y2j7lso')
pins={
 'isp.so':(lib/'arm64-real.so','8e3fecf882ec368b708c6d39c577300e29600e7c4d56427e0e149b79c99f1927'),
 'e850-nv12.so':(lib/'arm64-nv12.so','9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda'),
 'color.py':(p/'e850_ov5647_color.py','f8873d2a55bd60350d5a8f0db901c22633a9c4aa0b3d008805bbf348502872ce'),
 'camera.py':(p/'e850-camera.py','19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728'),
 'display.py':(p/'e850-preview.py','ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072'),
 'setfile_ov5647.bin':(d/'e850-offline-neutral-deh667q8/ov5647-neutral-4700K.candidate','d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c')}
data={}
for name,(path,h) in pins.items():
 raw=path.read_bytes()
 assert path.resolve()==path and sha(raw)==h,name
 if name.endswith('.so'):
  assert raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20],'little')==183
 if name.endswith('.py'):compile(raw,name,'exec')
 data[name]=raw
src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
cm=runpy.run_path(str(pins['color.py'][0]))
param=bytes(cm['reference_color'](src,4700))+bytes(cm['reference_tonemap'](src))
assert len(param)==308 and sys.byteorder=='little'
data['controls']=param
parts={k:[len(b),sha(b)] for k,b in data.items()}
blob=b''.join(data.values())
ram='/dev/shm/e850-nv-'+sha(blob)[:16]
root='/run/e850-nv-'+sha(blob)[:16]
print('INPUT',ram,len(blob),sha(blob),parts['controls'][1],flush=True)
import shlex
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(findmnt -n -o FSTYPE --target /dev/shm)" = tmpfs; test "$(df -k --output=avail /dev/shm|tail -1)" -gt 32768; '
cmd+='set -- /sys/class/thermal/thermal_zone[0-9]*;test "$#" = 3; for f in "$@";do test "$(cat "$f/mode")" = enabled; t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 11;done; '
cmd+='mkdir -m700 '+ram+'; cd '+ram+'; '
for key,(n,h) in parts.items():
 assert shlex.quote(key)==key
 cmd+=f'head -c {n} > {key}; test "$(sha256sum {key}|cut -c1-64)" = {h}; '
cmd+='for f in "$@";do t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 12;done; echo ISP_RAM_CHECKED'
subprocess.run(['sh','-n','-c',cmd],check=True)
print('input',len(blob),sha(blob),len(cmd))
if sys.argv[1]=='dry':sys.exit()
assert sys.argv[1]=='send'
import subprocess as s
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout

actual=ssh(cmd,blob)
assert actual.strip()==b'ISP_RAM_CHECKED'
print(actual.decode().strip())
PY
```

pkg16 → pkg17 · SHA256 `d26ebd91c4107125c28b903ba3ec7af5236d86a6c39925c66fd283e4c8e39e46`

```diff
--- pkg16
+++ pkg17
@@ -8,3 +8,3 @@
 d=P.home()/'.local/share/e850-evidence'
-p=P('tools/desktop')
+p=P.cwd()/'tools/desktop'
 lib=P('/tmp/e850-isp-preview-1y2j7lso')
```

pkg17 → pkg18 · SHA256 `595628aa8d9a2237c61b9c1a22ec4bbecaf264280ade7d43aa3aa4707dd2f85a`

```diff
--- pkg17
+++ pkg18
@@ -25,2 +25,7 @@
  data[name]=raw
+with tempfile.TemporaryDirectory() as t:
+ origin=P(t)/'input';origin.write_bytes(data['color.py'])
+ alias=P(t)/'alias';alias.symlink_to(origin)
+ assert sha(alias.read_bytes())==sha(data['color.py']) and origin.resolve()==origin and alias.resolve()!=alias
+ assert sha(data['color.py'][:-1])!=pins['color.py'][1]
 src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
```

pkg18 → tx18 · SHA256 `61c6604feeefa6948a236c632e91fe8e8e6e41c4cdfc88eb19d1326a402028de`

```diff
--- pkg18
+++ tx18
@@ -1,3 +1,3 @@
 set -eu
-python3 -I - dry <<'PY'
+python3 -I - send <<'PY'
 from pathlib import Path as P
```

### 14:15 KST 결과

eMMC 285 MiB 가용. 일회 NV12 시험 입력 일곱 개를 묶었다. Wi-Fi SSH로 비활성 RAM에만 전송한 뒤 COM12에서 기존 촬영기를 연결한다. 7384906에서 R204 수정. pkg18 WSL 건식 852628 B 6896ec7a6fdaa2b69052c0920939c1c190cf07f936ea2f1c6aec4c8b7a1761b1. ARM64 실물용 8e3fecf8…와 NV12 표시 9e2bc92b…, 기존 교차 시험용 가상 ioctl은 제외. OV5647 원본 9a0026dd… 기반 4700 K 제어 308 B c043468565a4af7cdfd83eadbbfa98f7fd22597ddc8a6f748077a3311924f660, 중립 후보 d8ac4d82…를 구분했다. 전송 명령 1703자 구문 확인. 이전 모듈용 서비스와 기존 /lib/firmware는 유지한다. 실물 센서 입력 전.

### 현재 부팅 로그 재생과 경계·다른 문맥·파일 바꿔치기 대조

WSL Ubuntu · SHA256 `c60f144264c36fe482ac2149d8082c3592e2d489eeba576c32338714a1ecad33`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
from contextlib import contextmanager,ExitStack
import sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback
os.umask(0o077)
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
src=P('/dev/shm/e850-nv-6896ec7a6fdaa2b6')
base=P('/run/e850-nv-6896ec7a6fdaa2b6')
fw=base/'fw'
param=P('/sys/module/firmware_class/parameters/path')
pins={"isp.so":[72032,"8e3fecf882ec368b708c6d39c577300e29600e7c4d56427e0e149b79c99f1927"],"e850-nv12.so":[69144,"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda"],"color.py":[19481,"f8873d2a55bd60350d5a8f0db901c22633a9c4aa0b3d008805bbf348502872ce"],"camera.py":[19487,"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728"],"display.py":[15220,"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072"],"setfile_ov5647.bin":[656956,"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c"],"controls":[308,"c043468565a4af7cdfd83eadbbfa98f7fd22597ddc8a6f748077a3311924f660"]}
stock=P('/opt/e850-isp-fw-85a9df0')
libs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}
meta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'bcb8736a2ed60944cbf4ce751c57bff093263b0a24f55a8fc179a4637096f9ee'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,why):
 if not x:raise RuntimeError(why)
def read(p):return P(p).read_text().strip()
def cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()
def say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)
def current():
 need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')
 need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')
 need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')
 need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')
 need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')
 need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')
 zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))
 need(len(zs)==3,'thermal_zones')
 for z in zs:
  t=int(read(z/'temp'))
  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')
def directory(p,uid):
 st=p.lstat()
 need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')
def checked(p,pin,uid=0):
 n,h=pin
 fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(fd)
  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)
  b=f.read(n+1)
  need(len(b)==n and sha(b)==h,'digest_'+p.name)
  return b
def dest(k):return (fw if k.endswith('.bin') else base)/k
def stage():
 current()
 directory(src,1000)
 need({q.name for q in src.iterdir()}==set(pins),'unexpected')
 need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')
 base.mkdir(0o700)
 fw.mkdir(0o700)
 for k,pin in {**pins,**libs}.items():
  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)
  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')
  checked(dest(k),pin)
 current()
 say('READY_RAM',len(pins),len(libs))
def module(s):
 p=base/(s+'.py')
 b=checked(p,pins[p.name])
 m=types.ModuleType(s);m.__file__=str(p)
 exec(compile(b,str(p),'exec'),vars(m))
 return m
def origin():
 directory(base,0);directory(fw,0)
 need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')
 for k,pin in {**pins,**libs}.items():checked(dest(k),pin)
 need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\n','path')
 for name in [*libs,'setfile_ov5647.bin']:
  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):
   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')
 n=P('/proc/device-tree/is_sensor_ov5647@36')
 for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():
  need((n/k).read_bytes()==v.encode()+b'\0','dt_text')
 for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():
  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')
 need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')
 return True
def integrity(p,h):
 p=P(p)
 need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)
 need(sha(p.read_bytes())==h,'hash_'+p.name)
def recovery():
 for p,h in {
 '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',
 '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',
 '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',
 '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',
 '/etc/systemd/system/e850-platform.service':'5f83d801e526b77dd4f5d7efd40ed76dc51e5d93a637a94f351c04d429dcdbe8',
 '/opt/e850-hdmi-init/startup.py':'2268d74b0de5222ea6e8f1ac8c39b89ae0ee451c40f3cf6044c25c84b965bc44',
 '/run/e850-platform-startup.kmsg':'335b62085992eb85d7e3f30b6ce36366ed71297795dcb8b9287bb34b8fb3d61e'}.items():
  integrity(p,h)
 need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')
 with open('/dev/mmcblk0boot1','rb',buffering=0) as f:
  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')
 need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')
def driver_health():
 path='/opt/e850-isp-32dcebb7-c46d27f2/platform/startup.py'
 integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')
 import runpy
 ops=runpy.run_path(path)
 ops['state'](False)
 return ops
def healthy(cam):
 current()
 need(cmd('systemctl','is-system-running')=='running','system')
 need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')
 need(read('/sys/class/net/wlan0/carrier')=='1','wifi')
 for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:
  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)
 for unit in ['e850-camera@e850','e850-camera-icon@e850']:
  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)
 need(not os.path.lexists('/run/e850-camera/latest'),'RAW')
 need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')
 cam.idle()
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|unhandled exception',re.I)
def attach(cam,stack,ops,work):
 fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 os.lseek(fd,0,0)
 log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))
 class Watch(cam.Monitor):
  def inspect(self,record,collect):
   if getattr(self,'armed',False):
    need(log.write(record)==len(record),'log')
   super().inspect(record,collect)
   if self.last>2018:
    msg=record.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace')
    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))
    need(not fault.search(msg),'fault_'+str(self.last))
 mon=Watch(fd)
 mon.attach()
 need(mon.last>=2018,'short_kmsg')
 mon.armed=True
 return mon
def setup():
 current();origin();recovery()
 cam=module('camera')
 need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')
 cam.NOTES=meta.copy()
 need(cam.compatible(),'profile_notes')
 for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)
 healthy(cam)
 ops=driver_health()
 co=module('color')
 display=module('display')
 lib=c.CDLL(str(base/'isp.so'))
 for sym in ('e850_new_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)
 controls=checked(base/'controls',pins['controls'])
 need(c.sizeof(co.Color)==52 and c.sizeof(co.ToneMap)==256,'abi')
 color,curve=co.Color.from_buffer_copy(controls),co.ToneMap.from_buffer_copy(controls,52)
 co._check_controls(1,color,curve)
 render=display.convert_frame(base,False)
 for n,suffix in co._NODES:
  q=P('/dev/video'+str(n))
  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)
 co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)
 return cam,ops,co,lib,color,curve,render
def why(e):
 frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]
 msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\w.-]{1,76}',str(e)) else '-'
 say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)
def verify():
 cam,ops,co,lib,color,curve,render=setup()
 with ExitStack() as stack:
  acquired=stack.enter_context(cam.camera_owner())
  need(acquired,'owner')
  healthy(cam)
  import tempfile
  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))
  mon=attach(cam,stack,ops,work)
  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))

import tempfile,runpy
from unittest.mock import patch
print('source',len(pins))
with tempfile.TemporaryDirectory() as tmp:
 owner=os.geteuid()
 d=P(tmp);f=d/'ok';f.write_bytes(b'abc');pin=(3,sha(b'abc'))
 directory(d,owner)
 assert checked(f,pin,owner)==b'abc'
 link=d/'l';link.symlink_to(f)
 for q,x,uid in [(link,pin,owner),(f,(4,pin[1]),owner),(f,(3,sha(b'123')),owner),(f,pin,owner+1)]:
  try:checked(q,x,uid);raise AssertionError
  except (OSError,RuntimeError):pass
 p=P('tools/desktop')
 z=runpy.run_path(str(p/'e850-camera.py'))
 raw=(P.home()/'.local/share/e850-evidence/e850-isp-pair-start-zyonxp_q').read_bytes()
 assert sha(raw)=='335b62085992eb85d7e3f30b6ce36366ed71297795dcb8b9287bb34b8fb3d61e'
 rec=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
 assert len(rec)==2019
 with patch.dict(z['Monitor'].__init__.__globals__,thermal=lambda:45000):
  mon=z['Monitor'](-1)
  for row in rec:mon.inspect(row,False)
  assert mon.last==2018
  for seq,txt in enumerate(['kernel panic','WARNING: CPU: 1','System MMU fault','CSIS overflow','DTP detected','EXT4-fs error'],2019):
   try:mon.inspect(f'3,{seq},2,-;{txt}\n'.encode(),False);raise AssertionError
   except RuntimeError as e:assert str(e).startswith('kernel ')
 for x in ('ISP input setfile_ov5647.bin unavailable before power (-2)','[3AA] timeout','MCSC overflow','load_cal_data fail (-5)','is_group_shot is fail','apply_tune_set failed','itmon read error','mmc timeout','OV5647 fatal'):
  assert fault.search(x),x
 for x in ('slsi_rx_debug:','IS_HW create_tune_set done','[3AA] normal shot','[ISP] WARNING test','fimc-is module selected','OV5647 setfile name'):
  assert not fault.search(x),x
 paths=[P('/test/thermal_zone'+str(i)) for i in range(3)]
 def fixture(p):
  p=P(p)
  if p.name in ('emul_call','errors_count'):return '0'
  if p.name=='en_dvfs':return '1'
  if p.name=='mode':return 'enabled'
  i=int(p.parent.name[-1])
  if p.name=='type':return ('LITTLE0','LITTLE1','G3D')[i]
  assert p.name=='temp'
  return str(sample if i==slot else 44000)
 with patch.object(P,'glob',return_value=paths),patch.dict(z['thermal'].__globals__,value=fixture):
  for slot in range(3):
   sample=75999;assert z['thermal']()==75999
   for sample in (76000,81000,10000):
    try:z['thermal']();raise AssertionError
    except RuntimeError as e:assert str(e).startswith('TMU ')
 print('FIXTURES_OK',len(rec),mon.last)
PY
```

### COM12에서 RAM 입력 다시 검증 및 장치 개방 전 결합

WSL Ubuntu · SHA256 `b89976b50a1a54b5eb19c51479c3729c1c3931b9aa79a10ee1d8c4b413b53760`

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
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
pr="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'\nsrc=P('/dev/shm/e850-nv-6896ec7a6fdaa2b6')\nbase=P('/run/e850-nv-6896ec7a6fdaa2b6')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72032,\"8e3fecf882ec368b708c6d39c577300e29600e7c4d56427e0e149b79c99f1927\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19481,\"f8873d2a55bd60350d5a8f0db901c22633a9c4aa0b3d008805bbf348502872ce\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[308,\"c043468565a4af7cdfd83eadbbfa98f7fd22597ddc8a6f748077a3311924f660\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'bcb8736a2ed60944cbf4ce751c57bff093263b0a24f55a8fc179a4637096f9ee'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'5f83d801e526b77dd4f5d7efd40ed76dc51e5d93a637a94f351c04d429dcdbe8',\n '/opt/e850-hdmi-init/startup.py':'2268d74b0de5222ea6e8f1ac8c39b89ae0ee451c40f3cf6044c25c84b965bc44',\n '/run/e850-platform-startup.kmsg':'335b62085992eb85d7e3f30b6ce36366ed71297795dcb8b9287bb34b8fb3d61e'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-c46d27f2/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2018:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2018,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and c.sizeof(co.ToneMap)==256,'abi')\n color,curve=co.Color.from_buffer_copy(controls),co.ToneMap.from_buffer_copy(controls,52)\n co._check_controls(1,color,curve)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,curve,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,curve,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)"
compile(pr,'entry','exec')
import gzip,base64
raw=pr.encode()
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-nvram-'+token+'/check.py'
job='e850-isp-nvram-'+token
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=90 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src}')
extra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*4)
extra.append("journalctl -b -u "+job+" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -10|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show "+job+" -p ExecMainStatus --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
print('UNIT',token)
extra.insert(0,"test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)")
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

### 14:18 KST 결과

현재 부팅 확인 후 인증 SSH로 /dev/shm에 852628 B 전송, 일곱 입력의 실물 SHA256 일치. 다음은 COM12에서 root 전용 RAM 검증이다. 4fe58c9 tx18의 ISP_RAM_CHECKED와 rc 0. 저장된 DDK·RTA와 중립 후보를 root 전용 /run 아래에 분리해 검증한다. 이 단계에서는 firmware_class.path 변경, 장치 개방, QBUF가 없다. 새 모듈 두 개로 격리된 Python 프로세스의 NOTES만 바인드하고 이전 RAW 앱과 서비스는 유지한다. WSL vt19 실제 기동 0–2018 재생, 열 세 구역 각 75999 허용, 76000·81000 및 유효하지 않은 10000 차단, 실장치 소유권과 길이·해시·링크 대역, 6개 기본 고장 예와 추가 9개 검출·6개 인접 비고장 구별. job19 23개 명령 최대 912자, 10568 B 소스 구문·압축 왕복 대조. 하드웨어 기동 전.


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

### 영상 세션 진단 위치의 WSL 및 ARM64 일치

WSL Ubuntu · SHA256 `bb15d340083b5203c8309610291b2f821c56a64192f3bb794858b2135b3c67f2`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import struct,tempfile,subprocess as s
fields=['attempted','configured','allocated','started','ended','sensor_attempted','sensor_stop_error','meta_active','meta_stop_error','failed_node','failed_op','streams.stop_error','streams.active','streams.attempted','streams.stopped']
code='#include "e850-isp-session.h"\n#include <stddef.h>\nconst unsigned long layout[]={sizeof(struct e850_session),sizeof(struct e850_trial),offsetof(struct e850_trial,returned),offsetof(struct e850_trial,frame),'+','.join('offsetof(struct e850_session,'+v+')' for v in fields)+'};\n'
with tempfile.TemporaryDirectory() as d:
 f=P(d)/'x.o';b=P(d)/'x.bin'
 for prefix in ('','aarch64-linux-gnu-'):
  s.run([prefix+'gcc','-Wall','-Werror','-Itools/desktop','-x','c','-c','-','-o',f],input=code.encode(),check=True)
  s.run([prefix+'objcopy','-O','binary','-j','.rodata',f,b],check=True)
  layout=struct.unpack('<'+'Q'*(4+len(fields)),b.read_bytes())
  print(prefix,layout)
  if not prefix:ref=layout
  else:assert ref==layout
PY
```

### 동일 촬영기 전체 진입부와 ioctl 모의 성공 및 실패 경로

WSL Ubuntu · SHA256 `6f14a8ed4195a0d7b78f5951c881f2f10f09e8dfbcdcff5caee4033180dde89f`

```bash
set -eu
python3 -IB - <<'PY'
from pathlib import Path as P
import ctypes as c,os,importlib.util,hashlib,time,struct,tempfile,stat,functools
from contextlib import ExitStack
from unittest.mock import patch
p=P('tools/desktop')
d=P('/tmp/e850-isp-preview-1y2j7lso')
os.umask(0o077)
def module(name):
 s=importlib.util.spec_from_file_location(name,p/(name+'.py'))
 x=importlib.util.module_from_spec(s);s.loader.exec_module(x)
 return x
m=module('e850_ov5647_color');cam=module('e850-camera')
src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
def verify(f,h):assert hashlib.sha256(f.read_bytes()).hexdigest()==h
verify(d/'host-mock.so','fad661963cc5b44d14f624b82bba6cbed0031ecc2e98ceb3ddb7343475879eef')
verify(d/'host-nv12.so','e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae')
root=P(tempfile.mkdtemp(dir=d))
(root/'e850-nv12.so').symlink_to(d/'host-nv12.so')
render=module('e850-preview').convert_frame(root,False)

import subprocess,sys,json,types
assert hashlib.sha256((d/'mock.c').read_bytes()).hexdigest()=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
mock=(d/'mock.c').read_text().replace('s,E850_META,12','s,E850_META,1').replace('m->rcount=12','m->rcount=1')
(root/'mock.c').write_text(mock)
subprocess.run(['gcc','-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-Itools/desktop','-I/tmp/e850-ov-abi-cBTys0Tg','-Wl,-z,defs,-z,now,-z,relro,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl',root/'mock.c',p/'e850-isp-session.c','-o',root/'mock.so'],check=True)
lib=c.CDLL(str(root/'mock.so'))
lib.bind_plane.argtypes=[c.c_int,c.c_void_p]
lib.bind_plane.restype=lib.reset_mock.restype=None
cam.CAMERA_LOCK=root/'lock';cam.thermal=lambda:44300
read=P.read_text;lstat=P.lstat;fstat=os.fstat;open0=os.open;allocate=m._allocate_plane
assert [n for n,_ in m._NODES]==[lib.order(i) for i in range(7)]

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'\nsrc=P('/dev/shm/e850-nv-6896ec7a6fdaa2b6')\nbase=P('/run/e850-nv-6896ec7a6fdaa2b6')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72032,\"8e3fecf882ec368b708c6d39c577300e29600e7c4d56427e0e149b79c99f1927\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19481,\"f8873d2a55bd60350d5a8f0db901c22633a9c4aa0b3d008805bbf348502872ce\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[308,\"c043468565a4af7cdfd83eadbbfa98f7fd22597ddc8a6f748077a3311924f660\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'bcb8736a2ed60944cbf4ce751c57bff093263b0a24f55a8fc179a4637096f9ee'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'5f83d801e526b77dd4f5d7efd40ed76dc51e5d93a637a94f351c04d429dcdbe8',\n '/opt/e850-hdmi-init/startup.py':'2268d74b0de5222ea6e8f1ac8c39b89ae0ee451c40f3cf6044c25c84b965bc44',\n '/run/e850-platform-startup.kmsg':'335b62085992eb85d7e3f30b6ce36366ed71297795dcb8b9287bb34b8fb3d61e'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-c46d27f2/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2018:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2018,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and c.sizeof(co.ToneMap)==256,'abi')\n color,curve=co.Color.from_buffer_copy(controls),co.ToneMap.from_buffer_copy(controls,52)\n co._check_controls(1,color,curve)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,curve,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,curve,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-33376337025f/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-33376337025f/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,curve,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=2497,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,curve=curve) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  try:\n   review=co.guarded_observation(cam,mon,guard,prepare,1,time.monotonic_ns()+8_000_000_000,render,out,source='camera')\n   say('FRAME',review['request'],review['frame'],review['y_min'],review['y_max'],review['u_mean'],review['v_mean'])\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n work=base/'first-observation'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (base/'requested').exists(),'already_requested')\n with (base/'requested').open('x') as f:f.write(nonce)\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
qbind=m._bind_preview
cam.PRINTK=root/'printk'
cam.PRINTK.write_text('8 4 1 7')
def fakeval(q):
 if q==cam.PRINTK:return q.read_text()
 if str(q).endswith('ignore_loglevel'):return 'N'
 return '650000'
cam.value=fakeval
from contextlib import contextmanager
@contextmanager
def console():
 cam.PRINTK.write_text('5 4 1 7')
 try:yield
 finally:cam.PRINTK.write_text('8 4 1 7')
cam.console=console
param=root/'param';param.write_text('/lib/firmware'+chr(10))
origin=m.guarded_observation
def acquire(*a,**kw):
 assert kw['source']=='camera'
 return origin(*a,source='synthetic')
m.guarded_observation=acquire
def setpath(v):
 assert v in ['/lib/firmware',str(root/'fw')]
 param.write_text(v+chr(10))
g.update(healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for index,kind in enumerate(['normal','gate','partial','configure','frame','heat','flash','gap']):
 m._bind_preview=qbind
 q=root/kind;q.mkdir()
 color=m.reference_color(src,3000 if kind=='warm' else 6500 if kind=='cool' else 4700)
 curve=m.reference_tonemap(src)
 if kind=='color':color.gains[0]=0.9
 if kind=='curve':curve.xy[3]=float('nan')
 devs={'video'+str(x):x for x,k in m._NODES}|{'system-uncached':99}
 names={'video'+str(x):'exynos-is-'+k for x,k in m._NODES}
 st=lambda r:type('Stat',(),{'st_mode':stat.S_IFCHR,'st_rdev':r})
 def readtext(obj,*a,**kw):
  node=obj.parent.name
  if obj.name=='name' and node in names:
   return 'other' if kind=='name' and node=='video160' else names[node]
  if obj.name=='dev' and node in devs:
   n=devs[node]
   if kind=='identity' and n==130:n=9
   if kind=='alias' and n==160:n=102
   return '0:'+str(n)
  if str(obj).startswith('/proc/self/fdinfo/'):
   fd=int(obj.name);n=fstat(fd).st_size
   return f'size:\t{n}\nexp_name:\t'+('system' if kind=='export' else 'system-uncached')
  return read(obj,*a,**kw)
 def lst(obj,*a,**kw):
  if obj.name not in devs:return lstat(obj,*a,**kw)
  n=devs[obj.name]
  if kind=='symlink' and n==170:return type('L',(),{'st_mode':stat.S_IFLNK})
  return st(102 if kind=='alias' and n==160 else n)
 opened=[];closed=[];planes=[];idles=[]
 def fakeopen(path,flags,*a,**kw):
  if str(path).startswith('/dev/'):
   n=devs[path.name];assert flags&os.O_NOFOLLOW and flags&os.O_CLOEXEC and flags&os.O_RDWR
   if n==99 and kind=='heap':raise PermissionError('heap')
   if n!=99:
    assert flags&os.O_NONBLOCK
    if kind=='partial' and n==130:raise OSError('partial open')
   opened.append(n)
   if kind=='heat' and n==102:cam.thermal=lambda:76000;mon.next_check=0
   if kind=='gap' and n==160:os.write(wr,b'3,4,100,-;test\n')
   return n
  return open0(path,flags,*a,**kw)
 close0=os.close
 def fakeclose(fd):
  if fd in opened:closed.append(fd);return
  if fd in planes:
   assert closed==list(reversed(opened[1:]))
   planes.remove(fd)
  close0(fd)
 def fakealloc(heap,op,data):
  n,zero,flags,extra=struct.unpack('<QIIQ',data)
  assert heap==99 and op==0xc0184800 and not zero and not extra and flags==os.O_CLOEXEC|os.O_RDWR
  if kind=='duplicate' and len(planes)==3:fd=os.dup(planes[1])
  else:
   fd=os.memfd_create('mock',os.MFD_CLOEXEC)
   os.ftruncate(fd,n-4096 if kind=='len' else n)
  planes.append(fd)
  return struct.pack('<QIIQ',n,fd,0 if kind=='flags' else flags,0)
 def record(*a):
  pair=allocate(*a);lib.bind_plane(*pair);return pair
 def idle():
  assert closed==opened[::-1]
  idles.append(1)
  if len(idles)==2 and kind=='idle':raise RuntimeError('late busy')
  if len(idles)==2 and kind=='last':os.write(wr,b'3,2,100,-;CSIS CRC error\n')
 cam.idle=idle;cam.thermal=lambda:44300
 lib.reset_mock({'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),1 if kind=='configure' else 0)
 prepare=functools.partial(m.prepare_preview,lib=lib,request=13 if kind=='stale' else 12,color=color,curve=curve)
 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=2497
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   g['attempt']((cam,{},m,lib,color,curve,render),q)
  except (OSError,RuntimeError,ValueError) as e:
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'frame/review.json').read_text())
   assert (v['source'],v['request'],v['frame'])==('synthetic',1,17)
   assert json.loads((q/'session.json').read_text())['frame']==17
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],kind
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7'
 if kind=='gate':assert not opened
 if kind=='frame':assert json.loads((q/'session.json').read_text())['ended']==1
print('PAIR_OK',index+1,root)
PY
```

### 부모·자식 바인딩, 신호와 복원 검증

WSL Ubuntu · SHA256 `eb83586ff3ba7c8677449c46dc048b525b037b840a180827ebb14cea9ded69da`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import tempfile,hashlib,os,sys,types,signal
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'\nsrc=P('/dev/shm/e850-nv-6896ec7a6fdaa2b6')\nbase=P('/run/e850-nv-6896ec7a6fdaa2b6')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72032,\"8e3fecf882ec368b708c6d39c577300e29600e7c4d56427e0e149b79c99f1927\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19481,\"f8873d2a55bd60350d5a8f0db901c22633a9c4aa0b3d008805bbf348502872ce\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[308,\"c043468565a4af7cdfd83eadbbfa98f7fd22597ddc8a6f748077a3311924f660\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'bcb8736a2ed60944cbf4ce751c57bff093263b0a24f55a8fc179a4637096f9ee'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'5f83d801e526b77dd4f5d7efd40ed76dc51e5d93a637a94f351c04d429dcdbe8',\n '/opt/e850-hdmi-init/startup.py':'2268d74b0de5222ea6e8f1ac8c39b89ae0ee451c40f3cf6044c25c84b965bc44',\n '/run/e850-platform-startup.kmsg':'335b62085992eb85d7e3f30b6ce36366ed71297795dcb8b9287bb34b8fb3d61e'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-c46d27f2/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2018:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2018,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and c.sizeof(co.ToneMap)==256,'abi')\n color,curve=co.Color.from_buffer_copy(controls),co.ToneMap.from_buffer_copy(controls,52)\n co._check_controls(1,color,curve)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,curve,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,curve,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6'
g=dict(__name__='fixture',raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-33376337025f/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-33376337025f/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,curve,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=2497,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,curve=curve) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  try:\n   review=co.guarded_observation(cam,mon,guard,prepare,1,time.monotonic_ns()+8_000_000_000,render,out,source='camera')\n   say('FRAME',review['request'],review['frame'],review['y_min'],review['y_max'],review['u_mean'],review['v_mean'])\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n work=base/'first-observation'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (base/'requested').exists(),'already_requested')\n with (base/'requested').open('x') as f:f.write(nonce)\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
from unittest.mock import patch
assert g['healthy'].__globals__['current'] is g['current']
def check_parent(pid,ppid,allowed):
 with patch.object(os,'geteuid',return_value=0),patch.object(os,'getpid',return_value=pid),patch.object(os,'getppid',return_value=ppid),patch.object(os,'uname',return_value=types.SimpleNamespace(machine='aarch64')),patch.dict(g['current'].__globals__,read=lambda p:'stale'):
  try:g['current']();raise AssertionError
  except RuntimeError as e:assert str(e)==('wrong_boot' if allowed else 'privilege')
owner=os.getpid()
for seq in [(owner,1,True),(owner,2,False),(owner+1,owner,True),(owner+1,1,False),(owner+1,owner+2,False)]:
 check_parent(*seq)
print('PARENT_OK',flush=True)
with tempfile.TemporaryDirectory() as d:
 root=P(d)
 for i,mode in enumerate(['ok','exit','warm','expired']):
  base=root/mode;base.mkdir()
  param=base/'param';param.write_text('/lib/firmware\n')
  console=base/'console';console.write_text('8 4 1 7')
  class Mock:
   class Control:
    def write_text(self,value):
     assert value=='8\n'
     console.write_text(value.strip()+' 4 1 7')
   PRINTK=Control()
   CAM=base
   STOP=mode=='expired'
   def thermal(self):
    if mode=='warm':raise RuntimeError('thermal')
    return 44000
   def value(self,p):return console.read_text()
  def setpath(v):param.write_text(v+'\n')
  def fake(comps,work):
   setpath(str(base/'fw'));console.write_text('5 4 1 7')
   if mode=='warm':__import__('time').sleep(1)
   if mode=='exit':os._exit(3)
   setpath('/lib/firmware');console.write_text('8 4 1 7')
  def finish(work,nonce):assert nonce=='a'*12
  g.update(base=base,fw=base/'fw',setpath=setpath,param=param,setup=lambda:[Mock()],read=lambda p:44000,healthy=lambda cam:None,current=lambda:None,attempt=fake,export=finish)
  sys.argv=['run','once',g['boot'],'a'*12]
  try:g['execute']()
  except RuntimeError as e:
   assert mode!='ok';print(mode,str(e))
  else:assert mode=='ok'
  assert param.read_text()=='/lib/firmware\n' and console.read_text().strip()=='8 4 1 7'
  try:g['execute']();raise AssertionError
  except FileExistsError:pass
  print('RESTORE_OK',mode,flush=True)
PY
```

### 수신 전용 FTDI 확보 뒤 일회 ISP 실물 촬영과 증거 격리

WSL Ubuntu · SHA256 `23fe3dfc42a6f6f223295946b31709586979bab26b79982847a5749675311c90`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+75\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-33376337025f/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x,y=c.string_at(s,144),c.string_at(t,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work):\\n cam,ops,co,lib,color,curve,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=2497,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color,curve=curve) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  try:\\n   review=co.guarded_observation(cam,mon,guard,prepare,1,time.monotonic_ns()+8_000_000_000,render,out,source='camera')\\n   say('FRAME',review['request'],review['frame'],review['y_min'],review['y_max'],review['u_mean'],review['v_mean'])\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n work=base/'first-observation'\\n work.mkdir(0o700)\\n comps=setup()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (base/'requested').exists(),'already_requested')\\n with (base/'requested').open('x') as f:f.write(nonce)\\n pid=os.fork()\\n if not pid:\\n  try:\\n   attempt(comps,work)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-obs-'+token+'/check.py'\njob='e850-isp-obs-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' once {boot} {token}' in job and job.count('systemd-run')==1
assert 'exec' not in job.split('extra.append(f')[-1].split('extra.extend')[0]
sp.run(['bash','-n'],input=job,text=True,check=True)
if sys.argv[1]=='dry':
 print('RX_BINDING_OK',len(body),len(job));sys.exit()
assert sys.argv[1]=='live'
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body);proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 match=re.fullmatch(r'RX_READY (e850-isp-ftdi-[-_a-z0-9]+[.]log)',line.strip())
 if match:
  assert not sent and proc.poll() is None
  path=P.home()/'.local/share/e850-evidence'/match[1]
  assert path.is_file() and path.stat().st_uid==os.getuid() and path.resolve()==path
  sent=True
  result=sp.run(['bash','-c',job],timeout=100)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 14:23 KST 결과

보드에서 ISP 기동 직전 단계 통과. 일회용 RAM /run/e850-nv-6896ec7a6fdaa2b6, 기동 해시 c58a9e26…. 다음은 UART 수신 전용 기록을 병행한 첫 실물 요청이다. 87148fb job19 COM12 23/23, ISP_READY_RAM 7+2, ISP_PREPARED 2497, 최고 51°C, CAM 650000, p24 가용 292044 KiB. e850-platform-obs-33376337025f.json ab312ebec2d790de37678e4cc3ba349cbb49f1aacc8fe2a2fdd9e8c47db8c373. 실물 준비기 b07032de…와 별도 촬영 소유자 9c9511bc…를 결합했다. 기본 펌웨어 경로와 override 부재, DT 12개, systemd·모듈·복구 파일·보호 상태·기동 로그 연속성 확인. WSL과 ARM64의 구조체 각 144/312 B, 오프셋 19개 항목 일치. WSL 통합 대역 8개, 부모 구분 5개, 정상·자식 종료·신호·만료 4개, 중복 실행 거절. R205 반영. 실물 명령 건식 18개 최대 909자. 기존 console()으로 일시적으로 UART에는 경고 이상만 송신하고, 우선순위와 무관하게 /dev/kmsg를 수집·감시한다. TMU·DVFS 유지, 76°C 또는 실제 장애 시 중지, 수동 RESET 대행과 자동 재시도 금지. 실제 영상은 아직 미수집.

### 최초 요청 자료 회수

WSL Ubuntu · SHA256 `42567e77744dcbbed64abc7a17d7820202377935656957ee146777a988f8feeb`

```bash
python3 -I - read <<'PY'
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

import re,tarfile,io
token,extent,expected='ffaea5790e07',20480,'fae4fc45ca6c33ab4a3fc46f591b11d7598d6a3271871f96891d0231380db8d0'
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
assert re.fullmatch('[a-f0-9]{12}',token) and re.fullmatch('[a-f0-9]{64}',expected)
path='/dev/shm/e850-private-'+token+'/capture.tar'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-observation-'))
(p/'capture.tar').write_bytes(data)
assert (p/'capture.tar').read_bytes()==data
print('EVIDENCE',p.name,len(data),expected)
allowed={'camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)<=allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json'):print(json.loads(b))
PY
```

### 종료 구간 보완 시 메시지 미수신, 마지막 단계 rc 1

WSL Ubuntu · SHA256 `fc9a16eac8a10022a87957994e1e68b5dbafbdf75b0d8af88708e60e7d6289bd`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for p in 14410000.is_sensor1 14430000.exynos_is;do d=/sys/bus/platform/devices/$p;echo OBS=CAM:$p:$(cat $d/power/runtime_status):$(cat $d/power/runtime_usage);done;echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=CAMERA:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=HEAP:$(stat -c %a.%u.%g /dev/dma_heap/system-uncached);echo OBS=START:$(wc -c </run/e850-platform-startup.kmsg);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)","umask 077;python3 -IB -c \"exec(\\\"import os,hashlib\\\\nd='/dev/shm/e850-kmsg-ffaea5790e07'\\\\nfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\\\\nos.lseek(fd,0,0)\\\\na=[]\\\\nfor i in range(12000):\\\\n try:b=os.read(fd,65536)\\\\n except BlockingIOError:break\\\\n if int(b.split(b',',2)[1])>=2525:a.append(b)\\\\nbuf=b''.join(a)\\\\nassert 5512<len(buf)<4000000\\\\nf=os.open(d,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)\\\\nassert os.write(f,buf)==len(buf)\\\\nos.fchown(f,1000,-1)\\\\nprint('OBS=TAIL:%s:%s'%(len(buf),hashlib.sha256(buf).hexdigest()))\\\")\""]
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

### 보완한 실제 로그의 SHA256과 직전 구간 대조

WSL Ubuntu · SHA256 `63a37cec0dcfe3095a4edeff96ce98775bb20f82155dc5d0474377bdd3978e89`

```bash
python3 -I - read <<'PY'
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

import re,tarfile,io
token,extent,expected='ffaea5790e07',12716,'751d8aa169ee3ff7273666dcbc7eb8dc0cd036b8e14a6adfcafd3c4688af31e4'
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
path='/dev/shm/e850-kmsg-'+token
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P.home()/'.local/share/e850-evidence/e850-isp-observation-7al_ax1u'
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',data)[1:]
ids=[int(b.split(b',')[1]) for b in rows]
assert ids==list(range(2525,ids[-1]+1)) and b''.join(rows)==data
assert b''.join(rows[1:]).startswith((p/'camera.kmsg').read_bytes())
with (p/'tail.kmsg').open('xb') as f:f.write(data)
print('TAIL',extent,ids[0],ids[-1],expected)
PY
```

g22 → g25 · SHA256 `2be186ab5156fa3a6950b9d3be1c5a33600347befdb0f646c6b999f969fb74ee`

```diff
--- g22
+++ g25
@@ -12,3 +12,3 @@
 guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
-extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for p in 14410000.is_sensor1 14430000.exynos_is;do d=/sys/bus/platform/devices/$p;echo OBS=CAM:$p:$(cat $d/power/runtime_status):$(cat $d/power/runtime_usage);done;echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=CAMERA:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=HEAP:$(stat -c %a.%u.%g /dev/dma_heap/system-uncached);echo OBS=START:$(wc -c </run/e850-platform-startup.kmsg);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)","umask 077;python3 -IB -c \"exec(\\\"import os,hashlib\\\\nd='/dev/shm/e850-kmsg-ffaea5790e07'\\\\nfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\\\\nos.lseek(fd,0,0)\\\\na=[]\\\\nfor i in range(12000):\\\\n try:b=os.read(fd,65536)\\\\n except BlockingIOError:break\\\\n if int(b.split(b',',2)[1])>=2525:a.append(b)\\\\nbuf=b''.join(a)\\\\nassert 5512<len(buf)<4000000\\\\nf=os.open(d,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)\\\\nassert os.write(f,buf)==len(buf)\\\\nos.fchown(f,1000,-1)\\\\nprint('OBS=TAIL:%s:%s'%(len(buf),hashlib.sha256(buf).hexdigest()))\\\")\""]
+extra=["umask 077;python3 -IB -c 'exec(\"import os,hashlib,sys\\nsys.excepthook=lambda t,e,b:print(\\\"OBS=E:\\\"+t.__name__+\\\":\\\"+str(getattr(e,\\\"errno\\\",0)))\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(9999):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:assert not a;continue\\n if int(b.split(b\\\",\\\",2)[1])>=2525:a.append(b)\\nassert a[0].split(b\\\",\\\")[1]==b\\\"2525\\\"\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/dev/shm/e850-kmsg-ffaea5790e07\\\",\\\"xb\\\") as q:\\n q.write(b)\\n q.flush()\\n os.fchown(q.fileno(),1000,-1)\\nprint(\\\"OBS=TAIL:%s:%s\\\"%(len(b),hashlib.sha256(b).hexdigest()))\")'"]
 lines=[];marks=[]
```

### 14:27 KST 결과

첫 실물 요청에서 칩 0x5647, DDK·RTA 및 ISP0·3AA1 객체 생성, V3 PF01 파싱과 튜닝 두 세트 생성을 확인했다. 센서 모드가 늦어 STREAMON 전 중단, NV12 0장. 복원 완료. 다음은 SS1 S_FMT 순서 수정이다. 4446e7c trial21. COM12 18/18, 제어기 자체 rc 0과 별개로 촬영 자식 rc 1. e850-platform-obs-ffaea5790e07.json 5143d8ca230865a5e76b4551322b9db77bf3db96814d011a786078d95273f11a, FTDI e850-isp-ftdi-rhb41cxn.log 786 B 6faa7c8bb94c5cca1256e296049b6aa286cf5600e1385b45c0a19a36df5cb925. e850-isp-observation-7al_ax1u/capture.tar 20480 B fae4fc45ca6c33ab4a3fc46f591b11d7598d6a3271871f96891d0231380db8d0. R206. g22 세 번째 조회 rc 1, 직접 원인 문자열 미회수. g25는 첫 보존 레코드 전 EPIPE만 수용하고 #2525와 앞선 5512 B 전부를 대조했다. e850-platform-obs-3ca30dfd6573.json 6a0285d2b2cd55a90a379e333c5224091bff54c2051830303a329ef4b94e6efd, e850-platform-obs-b8bd0787f555.json 79f21f26cc7ebef86ab1c7a1a12994337bb4e13286b1f18baf04c001e4c4df39. tail.kmsg 12716 B 751d8aa169ee3ff7273666dcbc7eb8dc0cd036b8e14a6adfcafd3c4688af31e4. is-binary.c:191의 get_filesystem_binary 미지원은 직접 읽기 분기다. request_binary:297의 request_firmware 경로로 #2563·2565 85a9df0 및 #2608–2612 세트 생성 확인. 후미의 타 센서 버전 문자열은 원재료 흔적이며 OV5647 보정 인증이 아니다. #2585·2587·2596에서 !device->cfg → #2616에서 VGA 60 설정 → #2625 RAW10 모드 전환. configured=1, allocated=59, started=sensor_attempted=0. #2645–2679 양 세트·객체 해제와 전원 복귀. 양쪽 suspended/0, DVFS 1, CAM 650000, 최고 55°C, ext4 오류 0, taint 12288, /lib/firmware 복원, SSH 확인. 현재 기능 미통과.

### SS1 모드 선행 설정에 맞춘 ARM64와 WSL 조립

WSL Ubuntu · SHA256 `972bcd36d74479fab08d0b7ec127f6821ce453987f9fbfdd43bcbfcbb7860c62`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,tempfile,subprocess as sp,hashlib
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-ss1-first-'))
print('OUT',d,flush=True)
h=P('/tmp/e850-ov-abi-cBTys0Tg')
src=P('tools/desktop')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(src/'e850-isp-session.c')=='f40f9c5485640034903e65989766f313a9f3eb36cd8dc06fb75544b4963b47fd'
assert digest(src/'e850-isp-frame.c')=='1f41e8dac84adf693f09b142c663707ca580dc65c1571a49a6e2ed86852111b1'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
m=P('/tmp/e850-isp-preview-1y2j7lso/mock.c')
assert digest(m)=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
s=m.read_text()
def change(i,j):
 global s
 assert s.count(i)==1
 s=s.replace(i,j)
change('static int input,ctrl','static int ss1fmt,input,ctrl')
change('mask=ctrl=input=0','mask=ctrl=input=ss1fmt=0')
change('if(input)assert(ctrl==3);','if(input)assert(ctrl==3 && ss1fmt==1);')
change('assert(fd!=120 && fd!=160 && ctrl==4);','''assert(fd!=120 && fd!=160);
 if(fd==102 && op==VIDIOC_S_FMT){
  assert(ctrl==3 && input==1 && ss1fmt==0);
  ss1fmt++;
 }else assert(ctrl==4 && ss1fmt==1 && input==7);''')
change('s,E850_META,12','s,E850_META,1')
change('m->rcount=12','m->rcount=1')
change('int commands(void)','int format_ready(void){return ss1fmt*100+input;}\nint commands(void)')
(d/'mock.c').write_text(s)
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 for k,files in [('mock',['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl',d/'mock.c',src/'e850-isp-session.c']),('real',[src/'e850-isp-frame.c',src/'e850-isp-session.c'])]:
  out=d/(arch+'-'+k+'.so')
  sp.run(flags+files+['-o',out],check=True)
  print(out.name,out.stat().st_size,digest(out))
PY
```

### 선행 형식 성공·실패·오류 회수 시험

WSL Ubuntu · SHA256 `00caf0687a07e3551c39507f04fe7baae50c64f4bc89bd16204e242774671598`

```bash
set -eu
python3 -IB - <<'PY'
from pathlib import Path as P
import ctypes as c,os,importlib.util,hashlib,time,struct,tempfile,stat,functools
from contextlib import ExitStack
from unittest.mock import patch
p=P('tools/desktop')
d=P('/tmp/e850-isp-preview-1y2j7lso')
os.umask(0o077)
def module(name):
 s=importlib.util.spec_from_file_location(name,p/(name+'.py'))
 x=importlib.util.module_from_spec(s);s.loader.exec_module(x)
 return x
m=module('e850_ov5647_color');cam=module('e850-camera')
src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
def verify(f,h):assert hashlib.sha256(f.read_bytes()).hexdigest()==h
verify(d/'host-mock.so','fad661963cc5b44d14f624b82bba6cbed0031ecc2e98ceb3ddb7343475879eef')
verify(d/'host-nv12.so','e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae')
root=P(tempfile.mkdtemp(dir=d))
(root/'e850-nv12.so').symlink_to(d/'host-nv12.so')
render=module('e850-preview').convert_frame(root,False)

import subprocess,sys,json,types
assert hashlib.sha256((d/'mock.c').read_bytes()).hexdigest()=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
q0=P('/tmp/e850-ss1-first-gmcfnfor/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='af39069b0581ed9c0dd7d3be066aa28ac153deb832423a4b3e552c16d5e6dd0a'
lib=c.CDLL(str(q0))
lib.bind_plane.argtypes=[c.c_int,c.c_void_p]
lib.bind_plane.restype=lib.reset_mock.restype=None
cam.CAMERA_LOCK=root/'lock';cam.thermal=lambda:44300
read=P.read_text;lstat=P.lstat;fstat=os.fstat;open0=os.open;allocate=m._allocate_plane
assert [n for n,_ in m._NODES]==[lib.order(i) for i in range(7)]

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'\nsrc=P('/dev/shm/e850-nv-6896ec7a6fdaa2b6')\nbase=P('/run/e850-nv-6896ec7a6fdaa2b6')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72032,\"8e3fecf882ec368b708c6d39c577300e29600e7c4d56427e0e149b79c99f1927\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19481,\"f8873d2a55bd60350d5a8f0db901c22633a9c4aa0b3d008805bbf348502872ce\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[308,\"c043468565a4af7cdfd83eadbbfa98f7fd22597ddc8a6f748077a3311924f660\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'bcb8736a2ed60944cbf4ce751c57bff093263b0a24f55a8fc179a4637096f9ee'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'5f83d801e526b77dd4f5d7efd40ed76dc51e5d93a637a94f351c04d429dcdbe8',\n '/opt/e850-hdmi-init/startup.py':'2268d74b0de5222ea6e8f1ac8c39b89ae0ee451c40f3cf6044c25c84b965bc44',\n '/run/e850-platform-startup.kmsg':'335b62085992eb85d7e3f30b6ce36366ed71297795dcb8b9287bb34b8fb3d61e'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-c46d27f2/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2018:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2018,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and c.sizeof(co.ToneMap)==256,'abi')\n color,curve=co.Color.from_buffer_copy(controls),co.ToneMap.from_buffer_copy(controls,52)\n co._check_controls(1,color,curve)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,curve,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,curve,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-33376337025f/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-33376337025f/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"  def inspect(self,record,collect):\",b\"\"\"  def inspect(self,record,collect):\n   number=int(record.split(b',',2)[1])\n   if not getattr(self,'armed',False) and 2525<=number<=2679:\n    if number==2525:\n     self.before=hashlib.sha256()\n     self.past=[]\n    self.before.update(record)\n    try:self.verify(record,collect)\n    except RuntimeError as exc:\n     if self.last!=number or number not in (2585,2587,2596) or not str(exc).startswith('kernel '+str(number)+' ') or b'is_sensor_g_ex_mode:3384(!device->cfg)' not in record:raise\n     self.past.append(number)\n    if number==2679:\n     need(self.before.hexdigest()=='0e5ed56da8328e970e39c6bb3b94d5abd3c24147f77a8562b87b209d0c3eb7d3' and self.past==[2585,2587,2596],'previous_failure_changed')\n     self.previous=True\n     say('PREVIOUS_CFG_FAILURE',*self.past)\n   else:self.verify(record,collect)\n  def verify(self,record,collect):\"\"\")\ncode=once(code,b\"need(mon.last>=2018,'short_kmsg')\",b\"need(mon.last>=2691 and getattr(mon,'previous',False),'short_kmsg')\")\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"newlib=base/'isp-f6510cecad68e51d.so'\npins['isp.so']=[72080,'f6510cecad68e51d4e79da7b2988a542fda922d1b9bfd8c1b9637212d8217a10']\ndef dest(k):return newlib if k=='isp.so' else (fw\"\"\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef candidate():\n current()\n need(read(base/'requested')=='ffaea5790e07' and (base/'first-observation/health.json').is_file(),'wrong_history')\n integrity(base/'first-observation/health.json','cedae9a2751c2efda4283dd26ba20adfa3f8dff0746006e58e95de3e9a1c055b')\n integrity(base/'first-observation/session.json','8f317de36cb45b92f973359d927f09e35d5d79ff0c5459efd277be99a116788d')\n q=P('/dev/shm/e850-nv-f6510cecad68e51d')\n directory(q,1000)\n b=checked(q/'isp.so',pins['isp.so'],1000)\n with newlib.open('xb') as f:need(f.write(b)==len(b),'ram_copy')\n checked(newlib,pins['isp.so'])\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,curve,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=2497,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,curve=curve) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  try:\n   review=co.guarded_observation(cam,mon,guard,prepare,1,time.monotonic_ns()+8_000_000_000,render,out,source='camera')\n   say('FRAME',review['request'],review['frame'],review['y_min'],review['y_max'],review['u_mean'],review['v_mean'])\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n candidate()\n work=base/'mode-first-observation'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (base/'requested-cfg').exists(),'already_requested')\n with (base/'requested-cfg').open('x') as f:f.write(nonce)\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
qbind=m._bind_preview
cam.PRINTK=root/'printk'
cam.PRINTK.write_text('8 4 1 7')
def fakeval(q):
 if q==cam.PRINTK:return q.read_text()
 if str(q).endswith('ignore_loglevel'):return 'N'
 return '650000'
cam.value=fakeval
from contextlib import contextmanager
@contextmanager
def console():
 cam.PRINTK.write_text('5 4 1 7')
 try:yield
 finally:cam.PRINTK.write_text('8 4 1 7')
cam.console=console
param=root/'param';param.write_text('/lib/firmware'+chr(10))
origin=m.guarded_observation
def acquire(*a,**kw):
 assert kw['source']=='camera'
 return origin(*a,source='synthetic')
m.guarded_observation=acquire
def setpath(v):
 assert v in ['/lib/firmware',str(root/'fw')]
 param.write_text(v+chr(10))
g.update(tail=lambda *a:None,healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for index,kind in enumerate(['normal','gate','fmtfail','fmtbad','frame','heat','gap']):
 m._bind_preview=qbind
 q=root/kind;q.mkdir()
 color=m.reference_color(src,3000 if kind=='warm' else 6500 if kind=='cool' else 4700)
 curve=m.reference_tonemap(src)
 if kind=='color':color.gains[0]=0.9
 if kind=='curve':curve.xy[3]=float('nan')
 devs={'video'+str(x):x for x,k in m._NODES}|{'system-uncached':99}
 names={'video'+str(x):'exynos-is-'+k for x,k in m._NODES}
 st=lambda r:type('Stat',(),{'st_mode':stat.S_IFCHR,'st_rdev':r})
 def readtext(obj,*a,**kw):
  node=obj.parent.name
  if obj.name=='name' and node in names:
   return 'other' if kind=='name' and node=='video160' else names[node]
  if obj.name=='dev' and node in devs:
   n=devs[node]
   if kind=='identity' and n==130:n=9
   if kind=='alias' and n==160:n=102
   return '0:'+str(n)
  if str(obj).startswith('/proc/self/fdinfo/'):
   fd=int(obj.name);n=fstat(fd).st_size
   return f'size:\t{n}\nexp_name:\t'+('system' if kind=='export' else 'system-uncached')
  return read(obj,*a,**kw)
 def lst(obj,*a,**kw):
  if obj.name not in devs:return lstat(obj,*a,**kw)
  n=devs[obj.name]
  if kind=='symlink' and n==170:return type('L',(),{'st_mode':stat.S_IFLNK})
  return st(102 if kind=='alias' and n==160 else n)
 opened=[];closed=[];planes=[];idles=[]
 def fakeopen(path,flags,*a,**kw):
  if str(path).startswith('/dev/'):
   n=devs[path.name];assert flags&os.O_NOFOLLOW and flags&os.O_CLOEXEC and flags&os.O_RDWR
   if n==99 and kind=='heap':raise PermissionError('heap')
   if n!=99:
    assert flags&os.O_NONBLOCK
    if kind=='partial' and n==130:raise OSError('partial open')
   opened.append(n)
   if kind=='heat' and n==102:cam.thermal=lambda:76000;mon.next_check=0
   if kind=='gap' and n==160:os.write(wr,b'3,4,100,-;test\n')
   return n
  return open0(path,flags,*a,**kw)
 close0=os.close
 def fakeclose(fd):
  if fd in opened:closed.append(fd);return
  if fd in planes:
   assert closed==list(reversed(opened[1:]))
   planes.remove(fd)
  close0(fd)
 def fakealloc(heap,op,data):
  n,zero,flags,extra=struct.unpack('<QIIQ',data)
  assert heap==99 and op==0xc0184800 and not zero and not extra and flags==os.O_CLOEXEC|os.O_RDWR
  if kind=='duplicate' and len(planes)==3:fd=os.dup(planes[1])
  else:
   fd=os.memfd_create('mock',os.MFD_CLOEXEC)
   os.ftruncate(fd,n-4096 if kind=='len' else n)
  planes.append(fd)
  return struct.pack('<QIIQ',n,fd,0 if kind=='flags' else flags,0)
 def record(*a):
  pair=allocate(*a);lib.bind_plane(*pair);return pair
 def idle():
  assert closed==opened[::-1]
  idles.append(1)
  if len(idles)==2 and kind=='idle':raise RuntimeError('late busy')
  if len(idles)==2 and kind=='last':os.write(wr,b'3,2,100,-;CSIS CRC error\n')
 cam.idle=idle;cam.thermal=lambda:44300
 lib.reset_mock({'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)
 prepare=functools.partial(m.prepare_preview,lib=lib,request=13 if kind=='stale' else 12,color=color,curve=curve)
 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=2691
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   g['attempt']((cam,{},m,lib,color,curve,render),q)
  except (OSError,RuntimeError,ValueError) as e:
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'frame/review.json').read_text())
   assert (v['source'],v['request'],v['frame'])==('synthetic',1,17)
   assert json.loads((q/'session.json').read_text())['frame']==17
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],kind
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7'
 if kind=='normal':assert lib.format_ready()==107
 if kind in ('fmtbad','fmtfail'):
  r=json.loads((q/'session.json').read_text())
  assert r['node']==0 and r['op']&255==5 and r['started']==r['allocated']==0 and lib.commands()==5
  assert lib.format_ready()==(101 if kind=='fmtbad' else 1)
 if kind=='gate':assert not opened
 if kind=='frame':assert json.loads((q/'session.json').read_text())['ended']==1
print('PAIR_OK',index+1,root)
PY
```

### 실물 기록의 정확한 이전 구간과 재발 구분

WSL Ubuntu · SHA256 `bdba859beb2a03def161587bbce844ae114b989b3613f973d24987a2ab04ab54`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import tempfile,hashlib,os,sys,types,signal
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'\nsrc=P('/dev/shm/e850-nv-6896ec7a6fdaa2b6')\nbase=P('/run/e850-nv-6896ec7a6fdaa2b6')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72032,\"8e3fecf882ec368b708c6d39c577300e29600e7c4d56427e0e149b79c99f1927\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19481,\"f8873d2a55bd60350d5a8f0db901c22633a9c4aa0b3d008805bbf348502872ce\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[308,\"c043468565a4af7cdfd83eadbbfa98f7fd22597ddc8a6f748077a3311924f660\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'bcb8736a2ed60944cbf4ce751c57bff093263b0a24f55a8fc179a4637096f9ee'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'5f83d801e526b77dd4f5d7efd40ed76dc51e5d93a637a94f351c04d429dcdbe8',\n '/opt/e850-hdmi-init/startup.py':'2268d74b0de5222ea6e8f1ac8c39b89ae0ee451c40f3cf6044c25c84b965bc44',\n '/run/e850-platform-startup.kmsg':'335b62085992eb85d7e3f30b6ce36366ed71297795dcb8b9287bb34b8fb3d61e'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-c46d27f2/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2018:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2018,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and c.sizeof(co.ToneMap)==256,'abi')\n color,curve=co.Color.from_buffer_copy(controls),co.ToneMap.from_buffer_copy(controls,52)\n co._check_controls(1,color,curve)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,curve,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,curve,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6'
g=dict(__name__='fixture',raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-33376337025f/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-33376337025f/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"  def inspect(self,record,collect):\",b\"\"\"  def inspect(self,record,collect):\n   number=int(record.split(b',',2)[1])\n   if not getattr(self,'armed',False) and 2525<=number<=2679:\n    if number==2525:\n     self.before=hashlib.sha256()\n     self.past=[]\n    self.before.update(record)\n    try:self.verify(record,collect)\n    except RuntimeError as exc:\n     if self.last!=number or number not in (2585,2587,2596) or not str(exc).startswith('kernel '+str(number)+' ') or b'is_sensor_g_ex_mode:3384(!device->cfg)' not in record:raise\n     self.past.append(number)\n    if number==2679:\n     need(self.before.hexdigest()=='0e5ed56da8328e970e39c6bb3b94d5abd3c24147f77a8562b87b209d0c3eb7d3' and self.past==[2585,2587,2596],'previous_failure_changed')\n     self.previous=True\n     say('PREVIOUS_CFG_FAILURE',*self.past)\n   else:self.verify(record,collect)\n  def verify(self,record,collect):\"\"\")\ncode=once(code,b\"need(mon.last>=2018,'short_kmsg')\",b\"need(mon.last>=2691 and getattr(mon,'previous',False),'short_kmsg')\")\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"newlib=base/'isp-f6510cecad68e51d.so'\npins['isp.so']=[72080,'f6510cecad68e51d4e79da7b2988a542fda922d1b9bfd8c1b9637212d8217a10']\ndef dest(k):return newlib if k=='isp.so' else (fw\"\"\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef candidate():\n current()\n need(read(base/'requested')=='ffaea5790e07' and (base/'first-observation/health.json').is_file(),'wrong_history')\n integrity(base/'first-observation/health.json','cedae9a2751c2efda4283dd26ba20adfa3f8dff0746006e58e95de3e9a1c055b')\n integrity(base/'first-observation/session.json','8f317de36cb45b92f973359d927f09e35d5d79ff0c5459efd277be99a116788d')\n q=P('/dev/shm/e850-nv-f6510cecad68e51d')\n directory(q,1000)\n b=checked(q/'isp.so',pins['isp.so'],1000)\n with newlib.open('xb') as f:need(f.write(b)==len(b),'ram_copy')\n checked(newlib,pins['isp.so'])\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,curve,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=2497,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,curve=curve) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  try:\n   review=co.guarded_observation(cam,mon,guard,prepare,1,time.monotonic_ns()+8_000_000_000,render,out,source='camera')\n   say('FRAME',review['request'],review['frame'],review['y_min'],review['y_max'],review['u_mean'],review['v_mean'])\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n candidate()\n work=base/'mode-first-observation'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (base/'requested-cfg').exists(),'already_requested')\n with (base/'requested-cfg').open('x') as f:f.write(nonce)\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
from unittest.mock import patch
assert g['healthy'].__globals__['current'] is g['current']
def check_parent(pid,ppid,allowed):
 with patch.object(os,'geteuid',return_value=0),patch.object(os,'getpid',return_value=pid),patch.object(os,'getppid',return_value=ppid),patch.object(os,'uname',return_value=types.SimpleNamespace(machine='aarch64')),patch.dict(g['current'].__globals__,read=lambda p:'stale'):
  try:g['current']();raise AssertionError
  except RuntimeError as e:assert str(e)==('wrong_boot' if allowed else 'privilege')
owner=os.getpid()
for seq in [(owner,1,True),(owner,2,False),(owner+1,owner,True),(owner+1,1,False),(owner+1,owner+2,False)]:
 check_parent(*seq)
print('PARENT_OK',flush=True)
import re,types,hashlib,json,importlib.util
from contextlib import ExitStack
spec=importlib.util.spec_from_file_location('old','tools/desktop/e850-camera.py')
cam=importlib.util.module_from_spec(spec);spec.loader.exec_module(cam)
cam.thermal=lambda:53000
d=P.home()/'.local/share/e850-evidence'
plan=(d/'e850-inactive-isp-pair-rpkjujfz/startup-plan.json').read_bytes()
assert hashlib.sha256(plan).hexdigest().startswith('1da8c06b')
ops={'FAULT':re.compile(json.loads(plan)['fault'],re.I),'BENIGN':re.compile(json.loads(plan)['benign'])}
orig=(d/'e850-isp-observation-7al_ax1u/tail.kmsg').read_bytes()
assert hashlib.sha256(orig).hexdigest()=='751d8aa169ee3ff7273666dcbc7eb8dc0cd036b8e14a6adfcafd3c4688af31e4'
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',orig)[1:]
assert len(rows)==2691-2525+1
def receive(self):
 self.last=2524
 for row in sample:self.inspect(row,False)
for kind in ('ok','missing','modified','other','new','recurrence'):
 sample=rows.copy()
 if kind=='missing':sample.pop(1)
 if kind=='modified':sample[1]=sample[1].replace(b'CSI1',b'CSI2')
 if kind=='other':sample[1]=b'3,2526,1,-;CSIS overflow\n'
 if kind=='new':sample+=[b'3,2692,1,-;[BUG] x\n']
 try:
  with tempfile.TemporaryDirectory() as tmp,ExitStack() as stack,patch.object(cam,'descriptor',lambda *a:-1),patch.object(os,'lseek',lambda *a:0),patch.object(cam.Monitor,'attach',receive):
   watch=g['attach'](cam,stack,ops,P(tmp))
   if kind=='recurrence':
    watch.inspect(rows[2585-2525].replace(b',2585,',b',2692,'),False)
   assert kind=='ok' and watch.last==2691 and watch.past==[2585,2587,2596]
 except RuntimeError as e:
  print(kind,str(e)[:23]);assert kind!='ok'
with tempfile.TemporaryDirectory() as tmp:
 p=P(tmp);(p/'camera.kmsg').write_bytes(b''.join(rows[1:16]))
 for bad in (True,False):
  data=[BrokenPipeError(),*rows,BlockingIOError()]
  if bad:data.insert(4,BrokenPipeError())
  with patch.object(os,'open',lambda *a:999),patch.object(os,'close',lambda *a:None),patch.object(os,'lseek',lambda *a:0),patch.object(os,'read',side_effect=data):
   try:g['tail'](p,2525);assert not bad
   except BrokenPipeError:assert bad
 assert (p/'tail.kmsg').read_bytes()==orig
print('HISTORY_OK')
with tempfile.TemporaryDirectory() as d:
 root=P(d)
 for i,mode in enumerate(['ok','exit','warm','expired']):
  base=root/mode;base.mkdir()
  param=base/'param';param.write_text('/lib/firmware\n')
  console=base/'console';console.write_text('8 4 1 7')
  class Mock:
   class Control:
    def write_text(self,value):
     assert value=='8\n'
     console.write_text(value.strip()+' 4 1 7')
   PRINTK=Control()
   CAM=base
   STOP=mode=='expired'
   def thermal(self):
    if mode=='warm':raise RuntimeError('thermal')
    return 44000
   def value(self,p):return console.read_text()
  def setpath(v):param.write_text(v+'\n')
  def fake(comps,work):
   setpath(str(base/'fw'));console.write_text('5 4 1 7')
   if mode=='warm':__import__('time').sleep(1)
   if mode=='exit':os._exit(3)
   setpath('/lib/firmware');console.write_text('8 4 1 7')
  def finish(work,nonce):assert nonce=='a'*12
  g.update(candidate=lambda:None,base=base,fw=base/'fw',setpath=setpath,param=param,setup=lambda:[Mock()],read=lambda p:44000,healthy=lambda cam:None,current=lambda:None,attempt=fake,export=finish)
  sys.argv=['run','once',g['boot'],'a'*12]
  try:g['execute']()
  except RuntimeError as e:
   assert mode!='ok';print(mode,str(e))
  else:assert mode=='ok'
  assert param.read_text()=='/lib/firmware\n' and console.read_text().strip()=='8 4 1 7'
  try:g['execute']();raise AssertionError
  except FileExistsError:pass
  print('RESTORE_OK',mode,flush=True)
PY
```

### 소유권 확인 뒤 변경된 촬영기 한 파일만 전송하여 수정 경로 실행

WSL Ubuntu · SHA256 `15a0baf4beabf53640cd335b2a0b29cd4a4830f8ff1c9be9fc6186155307816f`

```bash
set -eu
python3 -I - send <<'PY'
from pathlib import Path as P
import os,hashlib,subprocess,sys
os.umask(0o077)
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
name='isp.so'
sha=lambda b:hashlib.sha256(b).hexdigest()
blob=P('/tmp/e850-ss1-first-gmcfnfor/arm64-real.so').read_bytes()
assert len(blob)==72080 and sha(blob)=='f6510cecad68e51d4e79da7b2988a542fda922d1b9bfd8c1b9637212d8217a10'
parts={name:[len(blob),sha(blob)]}
ram='/dev/shm/e850-nv-'+sha(blob)[:16]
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
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+75\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-33376337025f/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='b07032de7c1951510c6f0540febcb1eea456e57c27cc05ce2ee40ae742d55cc6':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"  def inspect(self,record,collect):\\\",b\\\"\\\"\\\"  def inspect(self,record,collect):\\n   number=int(record.split(b',',2)[1])\\n   if not getattr(self,'armed',False) and 2525<=number<=2679:\\n    if number==2525:\\n     self.before=hashlib.sha256()\\n     self.past=[]\\n    self.before.update(record)\\n    try:self.verify(record,collect)\\n    except RuntimeError as exc:\\n     if self.last!=number or number not in (2585,2587,2596) or not str(exc).startswith('kernel '+str(number)+' ') or b'is_sensor_g_ex_mode:3384(!device->cfg)' not in record:raise\\n     self.past.append(number)\\n    if number==2679:\\n     need(self.before.hexdigest()=='0e5ed56da8328e970e39c6bb3b94d5abd3c24147f77a8562b87b209d0c3eb7d3' and self.past==[2585,2587,2596],'previous_failure_changed')\\n     self.previous=True\\n     say('PREVIOUS_CFG_FAILURE',*self.past)\\n   else:self.verify(record,collect)\\n  def verify(self,record,collect):\\\"\\\"\\\")\\ncode=once(code,b\\\"need(mon.last>=2018,'short_kmsg')\\\",b\\\"need(mon.last>=2691 and getattr(mon,'previous',False),'short_kmsg')\\\")\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"newlib=base/'isp-f6510cecad68e51d.so'\\npins['isp.so']=[72080,'f6510cecad68e51d4e79da7b2988a542fda922d1b9bfd8c1b9637212d8217a10']\\ndef dest(k):return newlib if k=='isp.so' else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef candidate():\\n current()\\n need(read(base/'requested')=='ffaea5790e07' and (base/'first-observation/health.json').is_file(),'wrong_history')\\n integrity(base/'first-observation/health.json','cedae9a2751c2efda4283dd26ba20adfa3f8dff0746006e58e95de3e9a1c055b')\\n integrity(base/'first-observation/session.json','8f317de36cb45b92f973359d927f09e35d5d79ff0c5459efd277be99a116788d')\\n q=P('/dev/shm/e850-nv-f6510cecad68e51d')\\n directory(q,1000)\\n b=checked(q/'isp.so',pins['isp.so'],1000)\\n with newlib.open('xb') as f:need(f.write(b)==len(b),'ram_copy')\\n checked(newlib,pins['isp.so'])\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x,y=c.string_at(s,144),c.string_at(t,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work):\\n cam,ops,co,lib,color,curve,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=2497,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color,curve=curve) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  try:\\n   review=co.guarded_observation(cam,mon,guard,prepare,1,time.monotonic_ns()+8_000_000_000,render,out,source='camera')\\n   say('FRAME',review['request'],review['frame'],review['y_min'],review['y_max'],review['u_mean'],review['v_mean'])\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n candidate()\\n work=base/'mode-first-observation'\\n work.mkdir(0o700)\\n comps=setup()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (base/'requested-cfg').exists(),'already_requested')\\n with (base/'requested-cfg').open('x') as f:f.write(nonce)\\n pid=os.fork()\\n if not pid:\\n  try:\\n   attempt(comps,work)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-mode-'+token+'/check.py'\njob='e850-isp-mode-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' once {boot} {token}' in job and job.count('systemd-run')==1
assert 'exec' not in job.split('extra.append(f')[-1].split('extra.extend')[0]
sp.run(['bash','-n'],input=job,text=True,check=True)
if sys.argv[1]=='dry':
 print('RX_BINDING_OK',len(body),len(job));sys.exit()
assert sys.argv[1]=='live'
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body);proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 match=re.fullmatch(r'RX_READY (e850-isp-ftdi-[-_a-z0-9]+[.]log)',line.strip())
 if match:
  assert not sent and proc.poll() is None
  path=P.home()/'.local/share/e850-evidence'/match[1]
  assert path.is_file() and path.stat().st_uid==os.getuid() and path.resolve()==path
  sent=True
  result=sp.run(['bash','-c',job],timeout=100)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 14:31 KST 결과

센서 크기를 지정한 직후 SS1 S_FMT를 호출하도록 수정했다. 다음은 기존 DDK·RTA와 중립 후보를 유지한 채 f6510cec… 촬영기를 RAM에서 실측하는 단계다. 25f4560의 #2585–2596 오류. is-video-sensor.c:762의 크기를 is-device-sensor_v2.c:2925–2964가 모드 선택에 사용하고 is-interface-sensor.c:1025·3379가 ex_mode를 조회한다. FIMC_BUG는 이 버전에서 오류를 기록하고 -EINVAL을 반환한다. is-device-ischain.c:3293 이후 마지막 그룹 입력에서 객체를 만들기 전 cfg가 있어야 한다. 사용자 영역 변경만으로 기존 버퍼 수·큐 순서·열 보호를 유지한다. e850-isp-session.c f40f9c5485640034903e65989766f313a9f3eb36cd8dc06fb75544b4963b47fd. ARM64 72080 B f6510cecad68e51d4e79da7b2988a542fda922d1b9bfd8c1b9637212d8217a10. WSL 성공·오류 7개, 잘못된 SS1 형식과 ioctl 오류 모두 5번째 호출 중단, 뒤 S_INPUT·할당·기동 0. 첫 실측의 #2525–2679 전체 SHA256 고정, 과거 세 오류 보존 및 전체 해제까지의 기록 일치 요구. 삭제·변조·다른 오류·같은 오류 재발 모두 차단. #2525 전 EPIPE와 도중 EPIPE를 구분하고 별도 수집기로 종료 기록 원문 대조. 복원 대역 4개. FTDI 수신과 COM12 21개 최대 911자 건식 확인. 신규 입력이 없는 자동 재시도는 없다.

### 수정 후 프레임 세션 원문 회수

WSL Ubuntu · SHA256 `4c8194368c1ee8994fde723dfb2022613dcdc7424c69d2172c9bfa1e1ccc7d1a`

```bash
python3 -I - read <<'PY'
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

import re,tarfile,io
token,extent,expected='1a1cdc6590ca',81920,'5ecb791a68712d38aea826d834f01525045064d9dc346c2e555ffd1a611424f2'
boot='c58a9e26cc89a0b4c3a562388c721afc48b56d8f2e20d252a00e21560d51265d'
assert re.fullmatch('[a-f0-9]{12}',token) and re.fullmatch('[a-f0-9]{64}',expected)
path='/dev/shm/e850-private-'+token+'/capture.tar'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-observation-'))
(p/'capture.tar').write_bytes(data)
assert (p/'capture.tar').read_bytes()==data
print('EVIDENCE',p.name,len(data),expected)
allowed={'tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)<=allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json'):print(json.loads(b))
PY
```

### 프레임·감마·정지의 시점 연결 및 누락 검사

WSL Ubuntu · SHA256 `81cd5acfeabb8cc67e3a757d1735ca2e69d9fec429eb308a93aa70051286650a`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,json,re
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-4hcsm008'
def get(n,h):
 b=(d/n).read_bytes();assert hashlib.sha256(b).hexdigest()==h
 return b
raw=get('tail.kmsg','478cb22d8654ce7f96d56be93a621e89cef7c9ed3b4e1eea87d89d8a56e0a5fc')
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
assert b''.join(rows[1:])==get('camera.kmsg','39277707b3885efe96abfbac6bd16f36f50861fdd5b175c61bed44c3a34f7d19')
assert [int(l.split(b',')[1]) for l in rows]==list(range(2719,3226))
for seq,marker in [(2769,'sensor mode(640x480@60)'),(2806,'version(3)(PF01)'),(2846,'apply_setfile'),(2872,'stream on'),(2879,'[3XP][F1] DONE(0)'),(2890,'RgbGamma'),(2891,'RgbGamma'),(2894,'[M0P][F1] DONE(0)'),(2895,'Stream Off'),(2897,'stream off'),(3099,'fs(3), cl(3), fe(2)'),(3107,'fs(1), cl(0), fe(1), dma(1)'),(3114,'CINFIFO_LINES_ERROR'),(3126,'CINFIFO_TOTAL_SIZE_ERROR'),(3145,'wait FRAME_END timeout'),(3151,'disable fail')]:
 assert marker.encode() in rows[seq-2719],seq
assert b'!device->cfg' not in raw
for n in (2872,2879,2894,2895,2897,3145):print(n,int(rows[n-2719].split(b',')[2])-int(rows[2842-2719].split(b',')[2]))
for k in ('session','health'):print(k,json.loads((d/(k+'.json')).read_text()))
print('accepted', (d/'frame/review.json').exists())
PY
```

### 14:35 KST 결과

실물 SS1 모드 선행 성공. M0P 프레임 1 반환, 내부 F3가 끝나기 전 중단돼 3AA1 FRAME_END 시간 초과. RgbGamma 규격 오류도 확인. 두 문제 수정 전 실측 재시도 금지. 현재 두 장치 suspended/0. 1b976fe. COM12 21/21 e850-platform-obs-1a1cdc6590ca.json 34d379bf6140ec8e3f3248996fe7346b5dfa550eaef184a18569030f18bb1447. FTDI e850-isp-ftdi-vxxmwnxk.log 10497 B 8a434a2c41f96e259b3517d332a046d06410c8a1bd22e0f9f37e4a04c71ada1d. e850-isp-observation-4hcsm008/capture.tar 81920 B 5ecb791a68712d38aea826d834f01525045064d9dc346c2e555ffd1a611424f2. tail.kmsg 37416 B 478cb22d8654ce7f96d56be93a621e89cef7c9ed3b4e1eea87d89d8a56e0a5fc #2719–3225 전 구간 대조. #2769 640×480@60 모드 확정 후 !device->cfg 0회. #2846 apply_setfile. #2842 기준 5818 µs 센서 시작, 23422 µs 3XP·40706 µs M0P F1 DONE(0), 49631 µs 종료 요청, 51079 µs 센서 송신 정지. #2890·2891 RgbGamma Y 10160→10503, X 4096→4352. #3099 3AA1 FS3 FE2, #3107 MCS0 FS1 FE1 DMA1. #3114·3126 입력 줄·총량 오류, #3145 FRAME_END 시간 초과, #3151 disable 실패. 큐와 센서 정지 반환은 0이나 감시가 EIO, 자식 rc 1, NV12 저장 0. #3225 최고 54°C, CAM 650000→690000→650000, DVFS 1, 양쪽 suspended/0, taint 12288, ext4 오류 0, 기본 펌웨어 경로 복구 및 SSH 성공. R207 반영. 적용·색·연속 영상 검증 미완료.

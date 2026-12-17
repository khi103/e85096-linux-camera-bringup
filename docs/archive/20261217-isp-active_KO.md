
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

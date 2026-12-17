
# OV5647 ISP와 RAW의 기본 부팅 적용

[직전 실물 시험](20261217-isp-service_KO.md)에서 두 경로를 전환한 뒤 대기 복귀를 확인했다. 아래 명령은 해당 학생 보드의 당시 상태에 고정된 이력이다. 신규 보드에서 그대로 실행하지 않는다. 원본과 개인 로그는 비공개로 보관한다.

### 기존 부팅 구성과 저장 여유 확인

WSL Ubuntu · SHA256 `0055893a9a743f527957fc0c2e08b3c1116f51a16cbb3cc0b714c8bff68543b7`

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
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for x in / /boot /opt /var/log/journal /run;do if test -d \"$x\";then echo OBS=FS:$x:$(stat -c %d \"$x\"):$(df -k --output=avail \"$x\"|tail -1|tr -d ' '):$(findmnt -no FSTYPE -T \"$x\");fi;done;echo OBS=KMSG:$(journalctl --disk-usage|tr -cd a-zA-Z0-9.);echo OBS=SYSTEM:$(systemctl is-system-running)","for p in /var/log/journal /var/cache/apt/archives /var/lib/apt/lists /var/log /opt/e850-isp/firmware /opt/e850-isp-fw-85a9df0 /opt/e850-isp-32dcebb7-dc79716a /opt/e850-isp-32dcebb7-c46d27f2 /boot/e850-r3-tmu-trial;do if test -d \"$p\";then echo OBS=ALLOC:$p:$(du -ks \"$p\"|cut -f1);fi;done; echo OBS=CAM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage)","for p in /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz /boot/e850-r3-tmu-trial/ov5647.dtb /opt/e850-isp-32dcebb7-dc79716a/trial-initramfs.cpio.gz;do test -f \"$p\" && echo OBS=PATH:$p:$(stat -c %a:%u:%h:%s \"$p\"):$(sha256sum \"$p\"|cut -c1-64);done;echo OBS=ACTIVE:$(systemctl show e850-platform -p ActiveState --value)","systemd-analyze cat-config systemd/journald.conf|grep -E '^(Storage|SystemMaxUse|RuntimeMaxUse|SystemKeepFree|Compress|MaxRetentionSec|SystemMaxFileSize)='|sed 's/^/OBS=CONF:/' ;for n in e850-isp-ready-bb480778893c e850-isp@e850 e850-camera@e850 e850-camera-icon@e850;do echo OBS=UNIT:$n:$(systemctl show \"$n\" -p ActiveState --value);done"]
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

### 같은 CPIO를 고정 크기에 맞게 재압축

WSL Ubuntu · SHA256 `c4c7148124726138ec27623fb81c7b3ffb557801094dd51488edb48f4470cecc`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,gzip,hashlib,runpy,zlib,subprocess as sp,tempfile
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence'
sha=lambda b:hashlib.sha256(b).hexdigest()
old=(d/'e850-early-ov-edrqir5b/trial-initramfs.cpio.gz').read_bytes()
new=(d/'e850-isp-package-5asrm8e3/trial-initramfs.cpio.gz').read_bytes()
assert sha(old)=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643' and len(old)==0x2a2f38
assert sha(new)=='f2083f3a413952312f7e8dad4bf7c9a4c866c2253456c846609b1f5890fa0dff' and len(new)==2769579
raw=gzip.decompress(new)
assert sha(raw)=='4aa13ff23444f5f6df541c3e7f6c119cd27885a07b719e318046c20ee975df56'
codec=runpy.run_path('tools/debian-rootfs/e850-fix-storage-initramfs.py')
a=codec['parse'](gzip.decompress(old))
b=codec['parse'](raw)
assert len(a)==len(b)==131 and [x[0] for x in a]==[x[0] for x in b]
assert [x[0] for x,y in zip(a,b) if x!=y]==['bin/stage1-storage']
files={x[0]:x[3] for x in b}
assert files['e850-r3-core/core.sh']==P('initramfs/ov5647/e850-r3-core/core.sh').read_bytes()
helper=files['bin/stage1-storage']
assert helper.splitlines().count(b'    root="$NR/opt/e850-isp-32dcebb7-dc79716a"')==1 and helper.count(b'mount -o bind')==4
sp.run(['sh','-n'],input=helper,check=True)
print('BOOT_CPIO',len(b),len(raw),sha(raw),flush=True)
print(sp.check_output(['/usr/bin/pigz','-V'],text=True).strip(),flush=True)
c=sp.run(['/usr/bin/pigz','-n','-11','-I','1','-p','2','-c'],input=raw,capture_output=True,check=True,timeout=300,env={'PATH':'/usr/bin:/bin'})
assert not c.stderr and 0<len(c.stdout)<=len(old)
result=c.stdout.ljust(len(old),b'\0')
assert gzip.decompress(result)==raw==sp.check_output(['gzip','-dc'],input=result)
assert codec['parse'](gzip.decompress(result))==b
root=P(tempfile.mkdtemp(prefix='e850-isp-fit-',dir=d))
with (root/'trial-initramfs.cpio.gz').open('xb') as f:
 assert f.write(result)==len(old)
 f.flush();os.fsync(f.fileno())
assert (root/'trial-initramfs.cpio.gz').read_bytes()==result
print('FIT_VERIFIED',root.name,len(c.stdout),len(result),sha(result),'%08x'%zlib.crc32(result))
PY
```

### 이전 전환용 파일 목록의 적용 범위 확인

WSL Ubuntu · SHA256 `4077c2f219d44d479fedc8a14b586ca52e6e99c601606404db1a26a0eb02dd29`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import hashlib,json
home=P.home()/'.local/share/e850-evidence/e850-fit-peer-420kvjuj'
def pinned(name,h):
 data=(home/name).read_bytes()
 assert hashlib.sha256(data).hexdigest()==h
 return data
orig=json.loads(pinned('original.json','8ce61e876b4f9a6a0f4257a0f8d0ebddd26f814b1fc067459fb2400d0b4ca990'))
dest=json.loads(pinned('target.json','a1414b6137a591c2fe7a4e1eafdc8fd2a6c8ba9d1e5faf745c0b53c3e752e1e5'))
docs={k:pinned(k,dest[k]) for k in ['boot-identity.json','trial-boot-plan.json']}
print(len(dest),[n for n in dest if orig.get(n)!=dest[n]])
for k,b in docs.items():
 print(k,len(b),list(json.loads(b))[:35],b.count(b'b6609ba6'),b.count(b'2764600'))
 for line in b.splitlines():
  if b'initramfs' in line or b'b6609ba6' in line or b'2764600' in line: print(line[:134])
PY
```

### 희소 파일로 보존 가능한 범위의 대역 검증

WSL Ubuntu · SHA256 `f7f71adbd8e7267b23085b9f3a0231fc697de408da2b01b8207ebc8338236329`

```bash
python3 -IB - <<'PY'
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
def check():
 need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0')
 need(P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0')
 z=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))
 need(len(z)==3)
 for a in z:
  t=int((a/'temp').read_text())
  need(5000<=t<76000 and t!=10000 and (a/'mode').read_text().strip()=='enabled')
 need(shutil.disk_usage('/boot').free>=256*Mi)
def other_handle(p):
 for fd in P('/proc').glob('[0-9]*/fd/*'):
  try:
   if os.readlink(fd)==str(p):return True
  except (FileNotFoundError,ProcessLookupError):pass
 return False

def assess(d,guard):
 files=sorted(d.glob('*/*.journal~'))
 n=sz=est=0
 seq=hashlib.sha256()
 for p in files:
  guard()
  need(p.parent.stat().st_uid==os.geteuid() and not p.parent.stat().st_mode&0o022)
  if not closed(p) or other_handle(p):continue
  s=p.lstat()
  with p.open('rb') as f:
   fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
   need(stable(s)==stable(os.fstat(f.fileno())))
   b=f.read()
   need(len(b)==s.st_size and stable(s)==stable(p.lstat()))
  seq.update(hashlib.sha256(b).digest())
  used=s.st_blocks*512
  gain=used-4096*sum(b[i:i+4096]!=bytes(4096) for i in range(0,len(b),4096))
  if gain>=Mi:n+=1;est+=gain
  sz+=used
 guard()
 return len(files),sz,n,est,seq.hexdigest()
def main():
 d=P('/var/log/journal')
 need(os.geteuid()==0 and d.stat().st_dev==P('/boot').stat().st_dev and d.resolve()==d)
 print('CHECK',*assess(d,check),flush=True)

with tempfile.TemporaryDirectory() as td:
 d=P(td);s=d/'sample';s.mkdir()
 b=b'abc'+bytes(Mi*2)+b'123';p=s/'archive.journal~';p.write_bytes(b);os.utime(p,(time.time()-600,)*2)
 (s/'system.journal').write_bytes(b)
 (s/'other.journal~').symlink_to(p)
 with p.open('rb') as f: assert assess(d,lambda:None)[1:4]==(0,0,0)
 a=assess(d,lambda:None)
 assert a[0]==2 and a[2]==1 and a[3]>=Mi and p.read_bytes()==b and a[4]==hashlib.sha256(hashlib.sha256(b).digest()).hexdigest()
 print('CHECK_OK',*a[:4])
PY
```

### 비활성 과거 저널의 미할당 가능 공간을 읽기 전용으로 산출

WSL Ubuntu · SHA256 `2643b332471d4e417216daf59deb9198612e9afae1aa426e562ded1e6e0ce49d`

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
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
pr="from pathlib import Path as P\nimport hashlib,fcntl,os,stat,subprocess,tempfile,time,sys,shutil\nMi=2**20\ndef need(x):\n if not x:raise RuntimeError('guard')\ndef stable(a):\n return (a.st_dev,a.st_ino,a.st_size,a.st_blocks,a.st_ctime_ns,a.st_mtime_ns,a.st_mode,a.st_nlink,a.st_uid,a.st_gid)\ndef metadata(p):\n s=p.lstat()\n return (s.st_size,s.st_uid,s.st_gid,s.st_mode,s.st_mtime_ns,{k:os.getxattr(p,k) for k in os.listxattr(p)})\ndef sync(p):\n fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\ndef digest(p):return hashlib.sha256(p.read_bytes()).digest()\ndef closed(p):\n if not p.name.endswith('.journal~'):return False\n s=p.lstat()\n return stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid() and not s.st_mode&0o022 and p.resolve()==p and s.st_size<=32*Mi and time.time()-s.st_mtime>300\ndef check():\n need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0')\n need(P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0')\n z=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(z)==3)\n for a in z:\n  t=int((a/'temp').read_text())\n  need(5000<=t<76000 and t!=10000 and (a/'mode').read_text().strip()=='enabled')\n need(shutil.disk_usage('/boot').free>=256*Mi)\ndef other_handle(p):\n for fd in P('/proc').glob('[0-9]*/fd/*'):\n  try:\n   if os.readlink(fd)==str(p):return True\n  except (FileNotFoundError,ProcessLookupError):pass\n return False\n\ndef assess(d,guard):\n files=sorted(d.glob('*/*.journal~'))\n n=sz=est=0\n seq=hashlib.sha256()\n for p in files:\n  guard()\n  need(p.parent.stat().st_uid==os.geteuid() and not p.parent.stat().st_mode&0o022)\n  if not closed(p) or other_handle(p):continue\n  s=p.lstat()\n  with p.open('rb') as f:\n   fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)\n   need(stable(s)==stable(os.fstat(f.fileno())))\n   b=f.read()\n   need(len(b)==s.st_size and stable(s)==stable(p.lstat()))\n  seq.update(hashlib.sha256(b).digest())\n  used=s.st_blocks*512\n  gain=used-4096*sum(b[i:i+4096]!=bytes(4096) for i in range(0,len(b),4096))\n  if gain>=Mi:n+=1;est+=gain\n  sz+=used\n guard()\n return len(files),sz,n,est,seq.hexdigest()\ndef main():\n d=P('/var/log/journal')\n need(os.geteuid()==0 and d.stat().st_dev==P('/boot').stat().st_dev and d.resolve()==d)\n print('CHECK',*assess(d,check),flush=True)\nif __name__=='__main__':main()"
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
extra.append("journalctl -b -u "+job+" -o cat --no-pager|grep -E '^SPARSE|^CHECK|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -10|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show "+job+" -p ExecMainStatus --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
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

### 16:55 KST 결과

a757b25 후 기존 U-Boot 크기에 맞춘 ISP 후보 5b10bf2e… 검증. 실제 기본 부팅은 기존 b6609ba6…이다. 다음은 복구 여유 확보 후 현재 부팅 목록 대조이다. COM12 5/5, e850-platform-obs-99d9314f36d6.json SHA256 0c20231184b2c08a682fd6c23f6ea60519cdd54591ffcb1d1490f1865d276e92. p24 ext4 가용 264720 KiB는 256 MiB 기준에서 2576 KiB만 남아 후보 한 개보다 작다. 저널 143172 KiB, /run tmpfs 719964 KiB 가용. 43/43/42°C, running, 촬영 없음. WSL에서 원본 f2083f3a…는 2769579 B로 4979 B 초과. stage1 경로 끝에 /를 가정했던 준비 검사를 실제 대입문과 bind 4건으로 고쳤다. b6609ba6…와 131개 항목 중 bin/stage1-storage만 다르다. pigz 2.8 압축 2597037 B, 0으로 채워 2764600 B, gzip 두 경로 복원과 CPIO 전부 일치. e850-isp-fit-urmw0art/trial-initramfs.cpio.gz SHA256 5b10bf2e3b08cc76ad36d19f49605c255d723b3110be4b7f8653ef53e4939a2d CRC32 376c5f52. 원문 9845248 B SHA256 4aa13ff23444f5f6df541c3e7f6c119cd27885a07b719e318046c20ee975df56. 예전 20개 목록은 bf3c887b…용이므로 그대로 적용하지 않는다. 과거 .journal~ 중 열린 파일과 링크 제외 및 원문 유지 WSL 양성·음성 확인, COM 건식 12개 최대 912자. 실물 공간 산출은 대기.

### 16:57 KST 결과

2f2f8d9의 COM12 실측에서 .journal~ 16개 중 1개만 6791168 B 회수 가능하다. 20개 전체 폴더 유지가 필요해 다른 중복·미사용 공간을 확인한다. e850-platform-obs-8b1279850dd0.json SHA256 7de3331924890e16dfe0a0e509fe526d829f52f86b0b021e0c09c8d087207d4c. 12/12, rc 0, 43/42/41°C, 검사 대상 할당 65683456 B, 원문 해시열 652b73974cf541f04e81e9e4ba6bd3c3261371b6191cbb7851f66555442e7c85, 가용 264724 KiB. 변경 없음. 기존 기본 부팅 전체 목록은 WSL e850-early-pair-ct54k0_e/target.json SHA256 63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9이다. boot-identity.json과 trial-boot-plan.json 양쪽에 b6609ba6…와 CRC32가 있다. 회전한 *@*.journal만 대상으로 빈 영역 산출 대역에서 열린 파일과 링크·현행 파일 제외 확인. 실물 읽기 건식 14개 최대 912자.

### 회전된 일반 저널의 읽기 대역

WSL Ubuntu · SHA256 `cc0b2b5e9cf62da7bf57a3d8fec44f7241509ad4c76bd48be6745203bd6b10b6`

```bash
python3 -IB - <<'PY'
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
 if not (p.name.endswith('.journal') and '@' in p.name):return False
 s=p.lstat()
 return stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid() and not s.st_mode&0o022 and p.resolve()==p and s.st_size<=32*Mi and time.time()-s.st_mtime>300
def check():
 need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0')
 need(P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0')
 z=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))
 need(len(z)==3)
 for a in z:
  t=int((a/'temp').read_text())
  need(5000<=t<76000 and t!=10000 and (a/'mode').read_text().strip()=='enabled')
 need(shutil.disk_usage('/boot').free>=256*Mi)
def other_handle(p):
 for fd in P('/proc').glob('[0-9]*/fd/*'):
  try:
   if os.readlink(fd)==str(p):return True
  except (FileNotFoundError,ProcessLookupError):pass
 return False

def assess(d,guard):
 files=sorted(d.glob('*/*@*.journal'))
 n=sz=est=0
 seq=hashlib.sha256()
 for p in files:
  guard()
  need(p.parent.stat().st_uid==os.geteuid() and not p.parent.stat().st_mode&0o022)
  if not closed(p) or other_handle(p):continue
  s=p.lstat()
  with p.open('rb') as f:
   fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
   need(stable(s)==stable(os.fstat(f.fileno())))
   b=f.read()
   need(len(b)==s.st_size and stable(s)==stable(p.lstat()))
  seq.update(hashlib.sha256(b).digest())
  used=s.st_blocks*512
  gain=used-4096*sum(b[i:i+4096]!=bytes(4096) for i in range(0,len(b),4096))
  if gain>=Mi:n+=1;est+=gain
  sz+=used
 guard()
 return len(files),sz,n,est,seq.hexdigest()
def main():
 d=P('/var/log/journal')
 need(os.geteuid()==0 and d.stat().st_dev==P('/boot').stat().st_dev and d.resolve()==d)
 print('CHECK',*assess(d,check),flush=True)

with tempfile.TemporaryDirectory() as td:
 d=P(td);s=d/'sample';s.mkdir()
 b=b'abc'+bytes(Mi*2)+b'123';p=s/'system@older.journal';p.write_bytes(b);os.utime(p,(time.time()-600,)*2)
 (s/'system.journal').write_bytes(b)
 (s/'user@older.journal').symlink_to(p)
 with p.open('rb') as f: assert assess(d,lambda:None)[1:4]==(0,0,0)
 a=assess(d,lambda:None)
 assert a[0]==2 and a[2]==1 and a[3]>=Mi and p.read_bytes()==b and a[4]==hashlib.sha256(hashlib.sha256(b).digest()).hexdigest()
 print('CHECK_OK',*a[:4])
PY
```

### 회전된 일반 저널의 빈 영역과 부팅·후보 경로 사용량 확인

WSL Ubuntu · SHA256 `450525f4f580ea56dc8dcfeae8529b36b5ba1a923d955d146872e17c9f4b5f96`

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
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
pr="from pathlib import Path as P\nimport hashlib,fcntl,os,stat,subprocess,tempfile,time,sys,shutil\nMi=2**20\ndef need(x):\n if not x:raise RuntimeError('guard')\ndef stable(a):\n return (a.st_dev,a.st_ino,a.st_size,a.st_blocks,a.st_ctime_ns,a.st_mtime_ns,a.st_mode,a.st_nlink,a.st_uid,a.st_gid)\ndef metadata(p):\n s=p.lstat()\n return (s.st_size,s.st_uid,s.st_gid,s.st_mode,s.st_mtime_ns,{k:os.getxattr(p,k) for k in os.listxattr(p)})\ndef sync(p):\n fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\ndef digest(p):return hashlib.sha256(p.read_bytes()).digest()\ndef closed(p):\n if not (p.name.endswith('.journal') and '@' in p.name):return False\n s=p.lstat()\n return stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.geteuid() and not s.st_mode&0o022 and p.resolve()==p and s.st_size<=32*Mi and time.time()-s.st_mtime>300\ndef check():\n need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0')\n need(P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0')\n z=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(z)==3)\n for a in z:\n  t=int((a/'temp').read_text())\n  need(5000<=t<76000 and t!=10000 and (a/'mode').read_text().strip()=='enabled')\n need(shutil.disk_usage('/boot').free>=256*Mi)\ndef other_handle(p):\n for fd in P('/proc').glob('[0-9]*/fd/*'):\n  try:\n   if os.readlink(fd)==str(p):return True\n  except (FileNotFoundError,ProcessLookupError):pass\n return False\n\ndef assess(d,guard):\n files=sorted(d.glob('*/*@*.journal'))\n n=sz=est=0\n seq=hashlib.sha256()\n for p in files:\n  guard()\n  need(p.parent.stat().st_uid==os.geteuid() and not p.parent.stat().st_mode&0o022)\n  if not closed(p) or other_handle(p):continue\n  s=p.lstat()\n  with p.open('rb') as f:\n   fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)\n   need(stable(s)==stable(os.fstat(f.fileno())))\n   b=f.read()\n   need(len(b)==s.st_size and stable(s)==stable(p.lstat()))\n  seq.update(hashlib.sha256(b).digest())\n  used=s.st_blocks*512\n  gain=used-4096*sum(b[i:i+4096]!=bytes(4096) for i in range(0,len(b),4096))\n  if gain>=Mi:n+=1;est+=gain\n  sz+=used\n guard()\n return len(files),sz,n,est,seq.hexdigest()\ndef main():\n d=P('/var/log/journal')\n need(os.geteuid()==0 and d.stat().st_dev==P('/boot').stat().st_dev and d.resolve()==d)\n print('CHECK',*assess(d,check),flush=True)\nif __name__=='__main__':main()"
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
extra.append("journalctl -b -u "+job+" -o cat --no-pager|grep -E '^SPARSE|^CHECK|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -10|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show "+job+" -p ExecMainStatus --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
extra.append("for p in /opt/e850-* /boot/e850-* /var/backups /var/cache /usr/share/doc /usr/share/locale /usr/src /usr/lib/debug /root /tmp /usr/lib/modules /usr/lib/firmware; do if test -d \"$p\" && ! test -L \"$p\";then v=$(du -skx \"$p\"|cut -f1);if test \"$v\" -ge 1000; then echo OBS=DISK:$p:$v; fi; fi;done")
extra.append("for p in /boot/Image* /boot/*cpio* /boot/*img /boot/*gz;do test -f \"$p\" || continue;echo OBS=BOOT:$p:$(stat -c %s \"$p\");done; echo OBS=RESERVE:$(stat -f -c %S.%f.%a /boot);echo OBS=FS:$(findmnt -n -o FSTYPE /)")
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

### 16:58 KST 결과

bb280dd의 이력 생성 오류를 실제 실행 전에 발견해 원문 두 개를 보완했다. 부팅 경로와 로그는 변경하지 않았다. R219. 빈 차분을 제거하고 SHA256과 bash 구문 검사를 7개 원문에 적용했다. 다음 작업은 직전 예정된 읽기만 수행한다.

### 기존 20개 파일 목록과 새 3개 입력 검증

WSL Ubuntu · SHA256 `0626b00646a2418d6e392cd50f8d9377ff48710d9338b429f9f70f45d2c6e733`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import gzip,hashlib,json,zlib
sha=lambda b:hashlib.sha256(b).hexdigest()
root=P.home()/'.local/share/e850-evidence'
old=root/'e850-early-pair-ct54k0_e'
orig=(old/'target.json').read_bytes()
assert sha(orig)=='63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9'
bootmap=json.loads(orig)
assert len(bootmap)==20 and all(sha((old/'candidate'/name).read_bytes())==h for name,h in bootmap.items())
name='trial-initramfs.cpio.gz'
oldsha='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
assert bootmap[name]==oldsha
data=(root/'e850-isp-fit-urmw0art'/name).read_bytes()
assert len(data)==0x2a2f38 and sha(data)=='5b10bf2e3b08cc76ad36d19f49605c255d723b3110be4b7f8653ef53e4939a2d' and zlib.crc32(data)==0x376c5f52
assert gzip.decompress(data)==gzip.decompress((root/'e850-isp-package-5asrm8e3'/name).read_bytes())
changes={name:data}
for doc in ('boot-identity.json','trial-boot-plan.json'):
 b=(old/'candidate'/doc).read_bytes()
 assert b.count(oldsha.encode())==b.count(b'8a763079')==1
 changes[doc]=b.replace(oldsha.encode(),sha(data).encode()).replace(b'8a763079',b'376c5f52')
 j=json.loads(changes[doc])
 row=j[name] if name in j else j['load'][-1]
 assert (row['bytes'],row['sha256'],row['crc32'])==(len(data),sha(data),'376c5f52')
after={**bootmap,**{k:sha(v) for k,v in changes.items()}}
assert sum(bootmap[k]!=v for k,v in after.items())==3
print('MANIFEST',sha(json.dumps(after,sort_keys=True,separators=(',',':')).encode()),flush=True)
print(json.dumps(bootmap,sort_keys=True))
print(json.dumps({k:[len(b),sha(b)] for k,b in changes.items()}))
PY
```

### 전송 중단 시 완전한 표지만 보존하는 시험

WSL Ubuntu · SHA256 `0b34cb65ec16bc3236d8cafe95f1b98f61b346d6c6bc483abd1334a6f0854bf4`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","p=e850-isp-sparse-4be3dd49e9f4; journalctl -b -u \"$p\" -o cat --no-pager|grep -E '^(CHECK |RuntimeError|AssertionError|OSError)'|tail -4|cut -c1-170|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=END:/'; echo OBS=STATE:$(systemctl show \"$p\" -p ActiveState --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ');echo OBS=FS:$(stat -f -c %S.%f.%a /boot); echo OBS=DU:$(pgrep -cx du||true)"]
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
orig=helper.commands;query=preflight.QUERY
def partial(*a,**kw):raise subprocess.TimeoutExpired(['powershell.exe','-EncodedCommand','private'],75,output=b'STEP=0:0\r\nOBS=SUM:32\r\nSTEP=1:0')
helper.invoke=partial
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
assert res['rc']==124 and res['steps']==[(0,0)] and res['details']==['SUM:32'] and res['stop']=='WINDOWS_TRANSPORT:TimeoutExpired' and b'private' not in stdout
assert helper.commands is orig and query==preflight.QUERY
print('TIMEOUT_BOUNDARY_OK')
PY
```

### 일반 SSH로 이전 작업 상태와 부팅 경로 확인

WSL Ubuntu · SHA256 `4de944a309d52271f5aa0246b8f0ca8f7e7188baa7d344dba8dc29545fa2e4bc`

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
cmd="from pathlib import Path as P\nimport hashlib,os,subprocess as sp,re,shutil\nassert os.geteuid()==1000 and hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode()).hexdigest()=='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nprint('SYSTEM',sp.check_output(['systemctl','is-system-running'],text=True).strip(),shutil.disk_usage('/boot').free)\np=sp.run(['systemctl','show','e850-isp-sparse-4be3dd49e9f4','-p','ActiveState','-p','ExecMainStatus','-p','Result','-p','LoadState'],capture_output=True,text=True,timeout=5)\nprint('JOB',p.returncode,*[v for v in p.stdout.splitlines() if re.fullmatch('[A-Za-z]+=[A-Za-z0-9-]+',v)])\nfor root in ['/boot','/opt']:\n for q in sorted(P(root).glob('e850-*')):\n  if not re.fullmatch('e850-[a-zA-Z0-9._-]+',q.name) or q.is_symlink() or not q.is_dir(): continue\n  try: n=sum(v.lstat().st_blocks*512 for v in q.rglob('*'))\n  except PermissionError: continue\n  if n>1024**2:print('ALLOC',q.name,n)\nprint('DU',sp.run(['pgrep','-xc','du'],capture_output=True).stdout.strip().decode())"
compile(cmd,'GUI','exec')
print(ssh('/usr/bin/python3 -IB -',cmd.encode()).decode('ascii'))
PY
```

### COM12로 직전 작업 번호의 종료 기록만 회수

WSL Ubuntu · SHA256 `4f94579346fbf938a53a6169a529ff19301837b6139da94f6a397b0290bddb5f`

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
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","p=e850-isp-sparse-4be3dd49e9f4; journalctl -b -u \"$p\" -o cat --no-pager|grep -E '^(CHECK |RuntimeError|AssertionError|OSError)'|tail -4|cut -c1-170|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=END:/'; echo OBS=STATE:$(systemctl show \"$p\" -p ActiveState --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ');echo OBS=FS:$(stat -f -c %S.%f.%a /boot); echo OBS=DU:$(pgrep -cx du||true)"]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 17:00 KST 결과

177b226 읽기 전송에서 Windows가 75초를 넘겼다. 이전 작업 4be3dd49e9f4를 재실행하지 않고 상태와 종료 로그를 회수한다. COM12 시작 확인 후 e850-wifi-recovery-reboot.py invoke(post=True)에서 TimeoutExpired. 보드 실패로 판정할 근거는 없으며 응답 JSON은 생성되지 않았다. R220 대역에서 불완전 STEP, 인수 비노출, 복원 확인. 사후 조회 건식 2개 최대 805자. WSL에서 e850-early-pair-ct54k0_e 20개 원본 대조, initramfs와 두 JSON만 변경. 새 목록 정렬·압축 JSON SHA256 28060cd346ad31e254f5eedf9fefb035a3e1988271698bbc613a35f22a2b183c. 실제 적용 전이다.

### Windows·WSL에서 연결 상태만 확인

WSL Ubuntu · SHA256 `8281b048b8eba302b37a4e4bc4863f34b6fc4b8441c5e200d6c8184b1fd5a629`

```bash
set -e
for f in /sys/bus/usb/devices/1-1/{idVendor,idProduct,authorized,speed,power/runtime_status} /sys/class/tty/ttyUSB0/dev;do if [ -r "$f" ];then echo "${f##*/}=$(cat "$f")";fi;done
if [ -c /dev/ttyUSB0 ];then stat -c '%F %a %u.%g' /dev/ttyUSB0;fi
powershell.exe -NoProfile -NonInteractive -Command '
$ErrorActionPreference="Stop"
$devices = @(Get-PnpDevice -PresentOnly)
foreach($d in $devices) {
 if ($d.InstanceId -match "VID_(1D6B&PID_0104|0403&PID_6001|0000&PID_0002)") {
  $tag=$Matches[1]
  "DEVICE "+$tag+" "+$d.Class+" "+$d.Status+" "+$d.Problem
 }
}
"COM12 "+([IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
usbipd list | ForEach-Object { if ($_ -match "^([0-9-]+)\s+(0403:6001|1d6b:0104|0000:0002)\s+.+?\s{2,}(Attached|Shared|Not shared)\s*$") { "BUS "+$Matches[1]+" "+$Matches[2]+" "+$Matches[3] } }
$ssh = @(Get-Process -Name ssh -ErrorAction SilentlyContinue)
$vnc = @(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
"SSH "+$ssh.Count+" VIEWER "+$vnc.Count
Get-NetTCPConnection -ErrorAction Stop | Where-Object { $ssh.Id -contains $_.OwningProcess -or $vnc.Id -contains $_.OwningProcess } | Group-Object State | ForEach-Object {"LINK "+$_.Name+" "+$_.Count}
'
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/stat -c '%F %a %u.%g' /dev/ttyUSB0
```

### 기존 등록 대상과 호스트 키를 강제한 SSH 오류 분류

WSL Ubuntu · SHA256 `19adb4b8c14e7d4fbf2c1bcb4b2848a13c5778c54a7c97a8071f5da5bd67c884`

```bash
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
import re
dest=s.check_output(['ssh.exe','-G','-F',cfg,'e850'],stderr=s.DEVNULL,timeout=8)
p=re.findall(rb'(?m)^hostname ([^\r\n ]+)',dest)
port=re.findall(rb'(?m)^port ([0-9]+)',dest)
assert len(p)==1 and port==[b'22']
r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=6','e850','test "$(id -u)" = 1000 && head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64'],capture_output=True,timeout=14)
tags=[x for x in ('timed out','refused','reset','no route','denied','host key','could not resolve','closed','unreachable','banner') if x in r.stderr.decode(errors='replace').lower()]
print('SSH',r.returncode,len(r.stderr),tags,'BOOT_SAME',r.stdout.strip()==b'73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d','BOOT_HASH',bool(re.fullmatch(rb'[0-9a-f]{64}',r.stdout.strip())))
PY
```

### 17:02 KST 결과

c49de04 후 SSH 255, COM12 PnP 열거 성공 직후 OPEN:IOException으로 명령 전송 전 중단. 저장 변경을 보류하고 Windows와 FTDI 경로를 확인한다. e850-platform-obs-0c48b1bdbc93.json SHA256 3951e4e749f817269c6f9db02fca44767766684466bb89dd773a86545afaee8b, STEP 0개. SSH stderr 69 B만으로 원인을 단정할 수 없다. PnP, USBIP, 기존 연결 상태와 확인된 호스트 키를 사용해 검사한다. 전원·RESET·재연결은 수행하지 않는다.

### SSH 등록값 회귀 대역

WSL Ubuntu · SHA256 `0021d7014eb78820795b68a9e5b3ad7ad01ff45ad2c5e3067d81591007c869a6`

```bash
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
import re
dest=b'hostname 100.64.0.1\r\nport 2222\r\n'
assert 'Port 2222' in P('tools/desktop/install-remote.py').read_text()
assert 'Port\\s+2222' in P('tools/desktop/Open-E850.ps1').read_text()

p=re.findall(rb'(?m)^hostname ([^\r\n ]+)',dest)
port=re.findall(rb'(?m)^port ([0-9]+)',dest)
assert len(p)==1 and port==[b'2222'] and p[0].startswith(b'100.')

assert port!=[b'22']
print('PINNED_2222')
PY
```

### SSH 설치기와 동일한 설정으로 현재 대상 확인

WSL Ubuntu · SHA256 `b697bd7595d8f206f8139c76896f0f8273cbe584f900231f74ab562ca7ad3afa`

```bash
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
import re
assert 'Port 2222' in P('tools/desktop/install-remote.py').read_text()
assert 'Port\\s+2222' in P('tools/desktop/Open-E850.ps1').read_text()
dest=s.check_output(['ssh.exe','-G','-F',cfg,'e850'],stderr=s.DEVNULL,timeout=8)
p=re.findall(rb'(?m)^hostname ([^\r\n ]+)',dest)
port=re.findall(rb'(?m)^port ([0-9]+)',dest)
assert len(p)==1 and port==[b'2222'] and p[0].startswith(b'100.')
r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=6','e850','test "$(id -u)" = 1000 && head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64'],capture_output=True,timeout=14)
tags=[x for x in ('timed out','refused','reset','no route','denied','host key','could not resolve','closed','unreachable','banner') if x in r.stderr.decode(errors='replace').lower()]
print('SSH',r.returncode,len(r.stderr),tags,'BOOT_SAME',r.stdout.strip()==b'73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d','BOOT_HASH',bool(re.fullmatch(rb'[0-9a-f]{64}',r.stdout.strip())))
PY
```

### 기존 FTDI 수신기만 사용해 단시간 수신

WSL Ubuntu · SHA256 `83864991b964677314c6954817b9e7f8ea2e4ea39d506a08f9c319ecf3f1b8b3`

```bash
python3 -I - live <<'PY'
from pathlib import Path as P
import os,sys,subprocess as sp,hashlib
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+16\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault',b'watchdog',b'Soft lockup',b'Power down',b'U-Boot',b'MMC',b'timeout',b'wlbt',b'oom-kill')},flush=True)"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
p=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'
assert 'os.open(UART, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)' in p.read_text()
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
if sys.argv[1]=='dry':print('RX_BINDING_OK',len(body));sys.exit()
assert sys.argv[1]=='live'
sp.run(cmd,input=body.encode(),timeout=34,check=True)
PY
```

### 등록된 Tailscale 쌍과 Windows 전환 이벤트 유무

WSL Ubuntu · SHA256 `0620b9ec68d6054b3c32f409d616d4d2ecda8384fca264a32c14f94bdc952b3e`

```bash
powershell.exe -NoProfile -NonInteractive -Command '
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$peer = @(Get-Content -LiteralPath "$d\ssh_config" | ForEach-Object { if ($_ -match "^\s*HostName\s+(100\.(?:6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.\d+\.\d+)\s*$") { $Matches[1] } })
if ($peer.Count -ne 1) {exit 2}
$j=& "$env:ProgramFiles\Tailscale\tailscale.exe" status --json | ConvertFrom-Json
$b=@($j.Peer.PSObject.Properties.Value|Where-Object {$_.HostName -eq "e850-96" -and ($_.TailscaleIPs -contains $peer[0])})
"LINK "+$j.BackendState+" "+$j.Self.Online+" PAIR "+$b.Count
if ($b.Count -eq 1) {
 "BOARD online="+$b[0].Online+" active="+$b[0].Active+" seen="+$b[0].LastSeen+" handshake="+$b[0].LastHandshake
}
Get-Process -Name putty,minicom,WindowsTerminal,vncviewer -ErrorAction SilentlyContinue | Group-Object ProcessName | ForEach-Object { "PC "+$_.Name+" "+$_.Count }
Get-WinEvent -FilterHashtable @{LogName="System";StartTime=(Get-Date).AddMinutes(-20)} -ErrorAction SilentlyContinue | Where-Object { $_.ProviderName -match "Kernel-Power|Power-Troubleshooter|USBHUB|USBXHCI|usbser|Kernel-PnP|UserPnp" } | Select-Object -First 10 | ForEach-Object { "EVENT "+$_.TimeCreated.ToString("HHmmss")+" "+$_.ProviderName+" "+$_.Id }
exit 0
'
```

### 17:03 KST 결과

13c130d에서 1-11 COM12 열거 정상, 1-12 FTDI Attached와 ttyUSB0 문자 장치, PC SSH와 뷰어 각각 0. FTDI 수신·등록 VPN 연결 확인 중이다. USB 1-1의 별도 0000:0002는 열거 실패가 보이나 COM12와 버스가 다르다. Linux UART 권한 660 0.20. SSH 진단에서만 포트 가정 오류를 R221로 보정. 이전 접속기 실측 255와 구분한다. FTDI 738951a1… O_RDONLY·소유 확인·115200 수신 함수 재사용, TX 코드 없음, dry 길이 1510. 재부팅 없음.

### 비공개 UART 데이터의 행 여부 확인

WSL Ubuntu · SHA256 `ae61cdfc788a91bd6a083f664354e799a22acfcbb8b3cc406f9a64ba58bacfbe`

```bash
python3 -IB - <<'PY'
import collections,re,hashlib
from pathlib import Path as P
b=(P.home()/'.local/share/e850-evidence/e850-isp-ftdi-tro6_1p2.log').read_bytes()
assert hashlib.sha256(b).hexdigest()=='50b6ff8b326879f387aa056b6d6bd5a4203d4f4eae74ff61041a21bf0d8714e6'
rows=b.decode('ascii','replace').splitlines()
print(len(rows),sum(32<=v<=126 for v in b),max(map(len,rows)))
def filt(s):
 s=re.sub(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}|[0-9]+(?:\.[0-9]+){3}|\S{22,}', '<x>',s,flags=re.I)
 if re.search('pass|ssid|identity|secret|auth|token|key=',s,re.I):return '<private>'
 return s[:172]
print(*[filt(q) for q in rows[1:3]+rows[-3:-1]],sep='\n')
data=collections.Counter(re.sub(r'[0-9]+','N',filt(x)) for x in rows)
print(data.most_common(5))
PY
```

### 비공개 수신 분포 확인

WSL Ubuntu · SHA256 `152161c7089fb6d4eb12dd9bc086e171acf54e68b9229ad9685662587a1b357c`

```bash
python3 -IB - <<'PY'
import collections,re,hashlib
from pathlib import Path as P
b=(P.home()/'.local/share/e850-evidence/e850-isp-ftdi-tro6_1p2.log').read_bytes()
assert hashlib.sha256(b).hexdigest()=='50b6ff8b326879f387aa056b6d6bd5a4203d4f4eae74ff61041a21bf0d8714e6'
print('HEAD',b[:32].hex(),'TAIL',b[-32:].hex())
print('TOP',collections.Counter(b).most_common(16),'distinct',len(set(b)))
for off in [0,40000,80000,120000,160000]:
 a=b[off:off+22000]
 print(off,a[:12].hex(),collections.Counter(a).most_common(5),len(set(a)),min((sum(m!=n for m,n in zip(a,a[k:])),k) for k in range(1,65)))
PY
```

### 주기와 반복 부분 확인

WSL Ubuntu · SHA256 `f27dbb5c098e8b24a1d25cf1f71164e9ab9356b7bbb311fcda7820e2db9a0e1a`

```bash
python3 -IB - <<'PY'
import collections,re,hashlib
from pathlib import Path as P
b=(P.home()/'.local/share/e850-evidence/e850-isp-ftdi-tro6_1p2.log').read_bytes()
assert hashlib.sha256(b).hexdigest()=='50b6ff8b326879f387aa056b6d6bd5a4203d4f4eae74ff61041a21bf0d8714e6'
def shifts(a,l,top=7):return sorted(((sum(i==j for i,j in zip(a,a[k:])),k) for k in l),reverse=True)[:top]
print(shifts(b[:9000],range(1,600)))
print('sequence',b[8000:8390].hex(' '))
print('word',[(x.hex(),n) for x,n in collections.Counter(b[i:i+8] for i in range(len(b))).most_common(7)])
PY
```

### 반복 틀에서 시간·고정 필드 구별

WSL Ubuntu · SHA256 `a2a7e8277e1fd2978eac60968c4a7cb90ec3a01b8a531b5afe062afdd586903f`

```bash
python3 -IB - <<'PY'
import collections,re,hashlib
from pathlib import Path as P
b=(P.home()/'.local/share/e850-evidence/e850-isp-ftdi-tro6_1p2.log').read_bytes()
assert hashlib.sha256(b).hexdigest()=='50b6ff8b326879f387aa056b6d6bd5a4203d4f4eae74ff61041a21bf0d8714e6'
from collections import Counter
snips=b.split(bytes.fromhex('ebababab'))
print(len(snips),Counter(map(len,snips)).most_common(3))
a=[s for s in snips[1:-1] if len(s)==92]
for i in range(92):
 h=Counter(s[i] for s in a)
 v,c=h.most_common(1)[0]
 print('%d:%02x(%d)'%(i,v,len(h)),end=' ')
print()
print(Counter(s[:52] for s in a).most_common(1)[0][1])
PY
```

### 원래 모듈의 반복 분기와 직전 커널 보존 설정

WSL Ubuntu · SHA256 `c0456fd41fc1a648ee4017103b8deb95e865c4f615ec3ad201ff30f07d36fcf5`

```bash
set -eu
E="$HOME/.local/share/e850-evidence/e850-early-pair-ct54k0_e/candidate"
test "$(sha256sum "$E/core/ems.ko" | cut -c1-64)" = 5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5
strings "$E/core/ems.ko" |grep -F 'comm=%s pid=%d prio=%d isa=%s cpus_ptr=%*pbl'
"$HOME/soc-project/toolchains/clang-r450784e/bin/llvm-objdump" -d --no-show-raw-insn --start-address=0x16eb0 --stop-address=0x16ee8 "$E/core/ems.ko"
dtc -qqq -I dtb -O dts "$E/ov5647.dtb"|grep last_kmsg
grep -nE 'panic_notifier_list|next_node =|cpus_ptr=' "$HOME/soc-project/linux510-vendor/kernel/sched/ems/main.c"
```

### 기존 기본 파일 검증과 송신 없는 현장 복구 수신

WSL Ubuntu · SHA256 `07dca1e5e480172c98dece69bf7826c12c76e7b8386c3e953486f4996aca483b`

```bash
python3 -I - live <<'PY'
from pathlib import Path as P
import os,sys,subprocess as sp,hashlib
from pathlib import Path as P
import gzip,hashlib,json,zlib
sha=lambda b:hashlib.sha256(b).hexdigest()
root=P.home()/'.local/share/e850-evidence'
old=root/'e850-early-pair-ct54k0_e'
orig=(old/'target.json').read_bytes()
assert sha(orig)=='63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9'
bootmap=json.loads(orig)
assert len(bootmap)==20 and all(sha((old/'candidate'/name).read_bytes())==h for name,h in bootmap.items())
name='trial-initramfs.cpio.gz'
oldsha='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
assert bootmap[name]==oldsha
image=P.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
meta=json.loads((old/'candidate'/'boot-identity.json').read_bytes())
for k in ('Image-r3','ov5647.dtb',name):
 b=(image if k=='Image-r3' else (old/'candidate'/k)).read_bytes()
 assert (len(b),sha(b),'%08x'%zlib.crc32(b))==(meta[k]['bytes'],meta[k]['sha256'],meta[k]['crc32'])
assert meta[name]['crc32']=='8a763079' and meta['ov5647.dtb']['crc32']=='a9438ca7' and meta['Image-r3']['crc32']=='7ab0f2cf'
print('BACKUP_OK',len(bootmap),flush=True)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-panic-rx-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  start=time.monotonic()\n  new=None\n  buf=b''\n  first=True\n  end=start+1500\n  while time.monotonic()<end and out.tell()<21000000:\n   if select.select([fd],[],[],.25)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    if out.write(b)!=len(b):raise RuntimeError('storage')\n    buf=(buf+b)[-1048576:]\n    if first and (out.tell()>=32768 or b'U-Boot' in buf):\n     first=False\n     print('RX_ONLY_READY',path.name,out.tell(),buf.count(bytes.fromhex('c1d5cd7dc1d1c9f5')),flush=True)\n    if new is None and any(q in buf for q in (b'U-Boot ',b'BL2 Build',b'Starting kernel',b'Linux version 5.10',b'Booting Linux')):\n     new=time.monotonic();end=new+135\n     print('FRESH_RX',out.tell(),flush=True)\n    if new and (b'login:' in buf or b'Kernel panic' in buf or b'E850_BOOT_LOAD_FAILED' in buf):break\n   if first and time.monotonic()>start+6:\n    print('RX_NO_PATTERN',path.name,out.tell(),flush=True);break\n  os.fsync(out.fileno())\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',path.name,len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'U-Boot ',b'Linux version',b'Starting kernel',b'Kernel panic',b'BUG:',b'Call trace:',b'E850_BOOT_LOAD_FAILED',b'EXT4-fs error',b'recovery complete',b'login:')},flush=True)"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
p=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'
assert 'os.open(UART, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)' in p.read_text()
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
if sys.argv[1]=='dry':print('RX_BINDING_OK',len(body));sys.exit()
assert sys.argv[1]=='live'
sp.run(cmd,input=body.encode(),timeout=1700,check=True)
PY
```

### 17:08 KST 결과

c1c7638 이후 FTDI 연속 출력과 실제 ems.ko 대조에서 패닉 통지기 내부의 무한 반복 정황 확인. 정상 종료 수단은 없다. 기존 기본 파일 유지, FTDI 수신만 준비 후 사용자의 현장 RESET 1회가 필요하다. SSH 2222 timed out, 기존 짝 1개 Online이지만 최근 handshake 16:57:20, PC 터널과 GUI 없음. e850-isp-ftdi-tro6_1p2.log 183534 B SHA256 50b6ff8b326879f387aa056b6d6bd5a4203d4f4eae74ff61041a21bf0d8714e6. 16초간 개행 0, 주기 96, cpus_ptr에 해당하는 8바이트 1911회와 sugov:0 패턴. 일반 텍스트로 읽힌 원인은 없다. ems.ko 5bea9741…의 ems_panic_notifier_call에서 16ee0 → 16ee4가 첫 DL 노드를 다시 읽어 16eb0으로 분기한다. 원본 kernel/sched/ems/main.c 80–88행과 일치. 이 결함은 패닉 뒤 진단 루프이며 최초 패닉 원인은 미정이다. 직전 종료 때 ISP와 RAW 모두 닫혔고 부팅 파일은 변경하지 않았다. 현재 온도·미기록 쓰기 여부는 확인 불가하다. WSL 복구용 20개와 Image·DTB·기본 initramfs의 CRC32·SHA256 일치. [보드 설명서](https://www.96boards.org/documentation/consumer/e850-96b/hardware-docs/files/e850-96b-hardware-user-manual.pdf#page=12), [직전 현장 복구](20261216-isp-remaining_KO.md) 참조. 전원 유지, RESET은 비정상 종료이며 미기록 데이터 유실 가능. UART O_RDONLY, 기본 부팅만 감시, 강제 전환·송신 없음. 새 부팅 후 /proc/last_kmsg와 ext4, 정상 기본 서비스부터 대조한다.

### 현장 RESET 전후 수신 상태 요약

WSL Ubuntu · SHA256 `cadddf1dd011556c8baba09e242c845a1ffdf2400a1f3fedb4e69e70d3e5fe17`

```bash
python3 -IB - <<'PY'
from pathlib import Path
p=Path.home()/'.local/share/e850-evidence/e850-isp-panic-rx-6f6y58wv.log'
b=p.read_bytes()
print(len(b),b[-49152:].count(bytes.fromhex('c1d5cd7dc1d1c9f5')), {q.decode():b.count(q) for q in [b"U-Boot ",b"Starting kernel",b"Linux version",b"login:",b"Kernel panic",b"EXT4-fs error",b"recovery complete"]})
PY
```

### 새 기본 부팅 표지와 스토리지 확인

WSL Ubuntu · SHA256 `6532022f33ab77827261304a2cad9884512a5c57572e028f54074565c71b5cc1`

```bash
python3 -IB - <<'PY'
from pathlib import Path
p=Path.home()/'.local/share/e850-evidence/e850-isp-panic-rx-6f6y58wv.log'
b=p.read_bytes()
import re,hashlib
assert b.count(b'U-Boot ')==1
s=b[b.index(b'U-Boot '):].decode(errors='replace')
print('len',len(b),'boot',len(s))
print('EVENTS',[(k,s.count(k)) for k in ['Starting kernel','Linux version','Kernel panic','EXT4-fs error','recovery complete','I/O error','ttyGS0','login:','E850_CORE','e850-platform','mmcblk0p24','Reached target','failed to start']])
print(re.findall(r'\d+ bytes read',s)[:5],re.findall(r'^\[\s*(\d+)\.',s,re.M)[-1:])
print('TAIL',re.sub(r'[^\s]+[:=@./][^\s]+|[a-zA-Z0-9_]{16,}','...',s.splitlines()[-1])[:93])
PY
```

### 수정 전 ISP 초기 기록 재생 실패

WSL Ubuntu · SHA256 `59130eebecb8979daac2ce2f141710b06be0ba36fcb3a34eb085e8830b19d705`

```bash
python3 -IB - <<'PY'
import re,hashlib,runpy,os,types
from pathlib import Path as P
from unittest.mock import patch
d=P.home()/'.local/share/e850-evidence'
b=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
assert hashlib.sha256(b).hexdigest()=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'
p=P('tools/desktop/e850-isp.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83'
svc=runpy.run_path(str(p))
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
assert len(rows)==2021 and b''.join(rows)==b
def shot(extra):
 with patch.object(svc['cam'],'thermal',return_value=48000),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(b))),patch.object(P,'resolve',lambda x,strict:x),patch.object(P,'exists',lambda x:x.name=='e850-platform-startup.kmsg'),patch.object(P,'read_bytes',return_value=b),patch.object(os,'read',side_effect=extra+[BlockingIOError()]):
  m=svc['Monitor'](-1)
  m.attach()
  return m.last
assert shot(rows[2010:])==2020
for test in [[],[rows[-1].replace(b';',b';X',1)],rows[-1:]+[b'3,2021,100,-;MCSC overflow\n'],rows[-1:]+[b'6,2022,100,-;later\n'],rows[-1:]+[b'3,2021,102,-;EXT4-fs error\n']]:
 try:shot(test)
 except RuntimeError as ex:print('REJECT',str(ex).split()[0])
 else:raise AssertionError
print('STARTUP_HISTORY_OK',len(rows))
PY
```

### 두 부팅에서 원인 문자열 확인

WSL Ubuntu · SHA256 `653eef82f244ae0f1ec2efb1c4ee17785d662ab5a1d5c2b1c7cd456886a070a7`

```bash
python3 -IB - <<'PY'
import runpy,re,hashlib
from pathlib import Path as P
d=P.home()/'.local/share/e850-evidence'
svc=runpy.run_path('tools/desktop/e850-isp.py')
for p in sorted(d.glob('e850-isp-pair-start-*')):
 b=p.read_bytes()
 rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
 for n,r in enumerate(rows):
  msg=r.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace')
  m=svc['ISP_FAULT'].search(msg)
  if m: print(hashlib.sha256(b).hexdigest()[:8],n,m.group()[:100])
PY
```

### 실물 시작 이력의 중첩 및 실제 오류 검출 회귀

WSL Ubuntu · SHA256 `7ca5aacb7f788b7f38297501cedbd9a276e39457c1796b53dd48b6ed65e49ba9`

```bash
python3 -IB - <<'PY'
import re,hashlib,runpy,os,types
from pathlib import Path as P
from unittest.mock import patch
d=P.home()/'.local/share/e850-evidence'
b=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
assert hashlib.sha256(b).hexdigest()=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'
p=P('tools/desktop/e850-isp.py')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992'
svc=runpy.run_path(str(p))
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
assert len(rows)==2021 and b''.join(rows)==b
def shot(extra):
 with patch.object(svc['cam'],'thermal',return_value=48000),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(b))),patch.object(P,'resolve',lambda x,strict:x),patch.object(P,'exists',lambda x:x.name=='e850-platform-startup.kmsg'),patch.object(P,'read_bytes',return_value=b),patch.object(os,'read',side_effect=extra+[BlockingIOError()]):
  m=svc['Monitor'](-1)
  m.attach()
  return m.last
assert shot(rows[2010:])==2020
for test in [[],[rows[-1].replace(b';',b';X',1)],rows[-1:]+[b'3,2021,100,-;MCSC overflow\n'],rows[-1:]+[b'6,2022,100,-;later\n'],rows[-1:]+[b'3,2021,102,-;EXT4-fs error\n']]:
 try:shot(test)
 except RuntimeError as ex:print('REJECT',str(ex).split()[0])
 else:raise AssertionError
for msg in ('iommu: Default domain type: Translated ','iommu: Default domain type: Passthrough (set via kernel command line)'):
 assert shot([rows[-1],('6,2021,101,-;'+msg+'\n').encode()])==2021
for msg in ('iommu: Default domain type: Translated fault','S2MPU_ACCESS_VIOLATION','IOMMU_PAGE_FAULT','IOMMU: fault','IOMMU: TranslationFault','S2MPU Default permission fault','IOMMU: Default domain violation','iommu: Default domain type: Translated, page fault at 0'):
 try:shot([rows[-1],('3,2021,101,-;'+msg+'\n').encode()])
 except RuntimeError as e:assert 'fault' in str(e).lower() or 'violation' in str(e).lower()
 else:raise AssertionError(msg)
print('STARTUP_HISTORY_OK',len(rows))
PY
```

### 새 부팅에서만 허용할 상태 및 직전 DSS 식별 조회

WSL Ubuntu · SHA256 `0a564012a46536b934d8aae060d809836b082f5ad2a6c4a7fdf58bcffc8362a8`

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
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64);echo OBS=EXT4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=DSS:$(sha256sum /proc/last_kmsg|cut -c1-64);echo OBS=AGE:$(cut -d. -f1 /proc/uptime)","for u in e850-platform e850-wifi wpa_supplicant@wlan0 e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850;do echo OBS=UNIT:$u:$(systemctl is-active \"$u\"||true);done;echo OBS=FAIL:$(systemctl --failed --no-legend|wc -l);echo OBS=MODULES:$(wc -l </proc/modules);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)","echo OBS=LAST:$(wc -c </proc/last_kmsg);echo OBS=KLOG:$(dmesg |grep -Eic \"I/O error|EXT4-fs error|mmc.*timeout|Kernel panic|BUG:|Oops:\");echo OBS=REPLAY:$(dmesg|grep -ci \"recovery complete\");echo OBS=LASTLOG:$(grep -aEic \"I/O error|EXT4-fs error|Kernel panic|BUG:|Oops:|lockup|Call trace|rcu.*stall|Out of memory\" /proc/last_kmsg)","echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ');echo OBS=INIT:$(sha256sum /boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz|cut -c1-64);echo OBS=STATE:$(systemctl is-system-running || true);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l);echo OBS=DEFER:$(wc -l </sys/kernel/debug/devices_deferred);echo OBS=UDC:$(cat /sys/class/udc/13600000.dwc3/state)"]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 직전 원문 길이와 해시·부팅 ID 대역 검증

WSL Ubuntu · SHA256 `e57fb3514aed31b93100f3191bb83bf888cb7f81ee874a051140b486b7895f95`

```bash
python3 -I - dry <<'PY'
import sys
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=18)
 if r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-retrieve-err-',delete=False) as f:
   f.write(r.stderr);print(P(f.name).name)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
import re,gzip
prior='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
query=r'''set -eu
test "$(id -u)" = 1000
test "$(cat /proc/1/comm)" = systemd
boot=$(head -c36 /proc/sys/kernel/random/boot_id | sha256sum |cut -c1-64)
test "$boot" != PRIOR
test "$boot" = EXPECTED
printf '%s\n' "$boot"
cat /sys/fs/ext4/mmcblk0p24/errors_count
if ! test -r /proc/last_kmsg;then echo NO_READ;exit 0;fi
sha256sum /proc/last_kmsg | cut -c1-64
head -c 2097153 /proc/last_kmsg
'''.replace("PRIOR",prior)
s.run(['sh','-n','-c',query],check=True)
def unpack(raw):
 b,e,h,body=raw.split(b'\n',3)
 assert re.fullmatch(rb'[a-f0-9]{64}',b) and b.decode()!=prior and e.isdigit()
 if h==b'NO_READ' and not body:return b,e,None
 assert re.fullmatch(rb'[a-f0-9]{64}',h)
 data=body
 assert len(data)==2097152 and hashlib.sha256(data).hexdigest().encode()==h
 return b,e,data
if sys.argv[-1]=='dry':
 d=(P.home()/'.local/share/e850-evidence/e850-vga-start-z2s_6jqh').read_bytes()
 assert hashlib.sha256(d).hexdigest()=='47c35950969a0f64dbdc33ee18fa99770b35184a702dd43ca4b0e38a5a427d61'
 d=d.rjust(2097152,b'\0')
 a=b'f'*64+b'\n0\n'
 p=a+hashlib.sha256(d).hexdigest().encode()+b'\n'+d
 assert unpack(p)[2]==d and unpack(a+b'NO_READ\n')[2] is None
 for case in [p[:-3],p.replace(a,prior.encode()+b'\n0\n'),p[:67]+b'0'*64+p[131:],p[:67]+b'NO_READ\nbad']:
  try:unpack(case)
  except (AssertionError,ValueError,EOFError,gzip.BadGzipFile):continue
  raise RuntimeError('bad input accepted')
 print('DRY_ONLY 2 valid 4 rejected');quit()
assert sys.argv[-1]=='read'
b,e,data=unpack(ssh(query))
assert b==b'EXPECTED' and hashlib.sha256(data).hexdigest()=='PRIORHASH'
print(b.decode(), 'EXT4',e.decode())
assert data is not None
if data is None:print('DSS unavailable to current user');quit()
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-last-kmsg-',delete=False) as f:
 f.write(data)
 print(P(f.name).name,len(data),hashlib.sha256(data).hexdigest())
q='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+b.decode()+';cat /run/e850-platform-startup.kmsg'
now=ssh(q)
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-current-kmsg-',delete=False) as f:
 f.write(now)
 print(P(f.name).name,len(now),hashlib.sha256(now).hexdigest())

PY
```

### 17:10 KST 결과

RX_ONLY_READY 이후 운영자 RESET 1회 확인. 기본 부팅의 U-Boot와 Linux, ext4 recovery complete를 수신했다. 지금은 복구 후 서비스 상태·DSS 원문 확인 단계다. 6fe9c93 이후 e850-isp-panic-rx-6f6y58wv.log. 접수 전 32903 B에 고정 패턴 343회, 물리 RESET 이후 U-Boot 한 번, Image 46926148 B·DT 161412 B·기존 initramfs 2764600 B, 38초까지 UART에 새 panic·EXT4-fs error·I/O error 0. 전원 차단 없음. R222 별도 소프트웨어 결함 수정. tools/desktop/e850-isp.py 17538 B SHA256 ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992, WSL 실제 시작 로그 대역 성공 2021행과 새 오류 거부. 보드의 /opt/e850-isp는 아직 기존 90f41354…이다. 직전 원문 수신 WSL PowerShell 대역 2개 정상·4개 거부, 새 부팅 전용 COM12 건식 5개 최대 806자.

### 등록된 SSH 키와 COM12의 직전 로그 해시를 함께 확인

WSL Ubuntu · SHA256 `672f8075381ed5a7f8159a57790adc173c468b155ae35445c74afa2d6cd0bd45`

```bash
python3 -I - read <<'PY'
import sys
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=18)
 if r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-retrieve-err-',delete=False) as f:
   f.write(r.stderr);print(P(f.name).name)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
import re,gzip
prior='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
query=r'''set -eu
test "$(id -u)" = 1000
test "$(cat /proc/1/comm)" = systemd
boot=$(head -c36 /proc/sys/kernel/random/boot_id | sha256sum |cut -c1-64)
test "$boot" != PRIOR
test "$boot" = 07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30
printf '%s\n' "$boot"
cat /sys/fs/ext4/mmcblk0p24/errors_count
if ! test -r /proc/last_kmsg;then echo NO_READ;exit 0;fi
sha256sum /proc/last_kmsg | cut -c1-64
head -c 2097153 /proc/last_kmsg
'''.replace("PRIOR",prior)
s.run(['sh','-n','-c',query],check=True)
def unpack(raw):
 b,e,h,body=raw.split(b'\n',3)
 assert re.fullmatch(rb'[a-f0-9]{64}',b) and b.decode()!=prior and e.isdigit()
 if h==b'NO_READ' and not body:return b,e,None
 assert re.fullmatch(rb'[a-f0-9]{64}',h)
 data=body
 assert len(data)==2097152 and hashlib.sha256(data).hexdigest().encode()==h
 return b,e,data
if sys.argv[-1]=='dry':
 d=(P.home()/'.local/share/e850-evidence/e850-vga-start-z2s_6jqh').read_bytes()
 assert hashlib.sha256(d).hexdigest()=='47c35950969a0f64dbdc33ee18fa99770b35184a702dd43ca4b0e38a5a427d61'
 d=d.rjust(2097152,b'\0')
 a=b'f'*64+b'\n0\n'
 p=a+hashlib.sha256(d).hexdigest().encode()+b'\n'+d
 assert unpack(p)[2]==d and unpack(a+b'NO_READ\n')[2] is None
 for case in [p[:-3],p.replace(a,prior.encode()+b'\n0\n'),p[:67]+b'0'*64+p[131:],p[:67]+b'NO_READ\nbad']:
  try:unpack(case)
  except (AssertionError,ValueError,EOFError,gzip.BadGzipFile):continue
  raise RuntimeError('bad input accepted')
 print('DRY_ONLY 2 valid 4 rejected');quit()
assert sys.argv[-1]=='read'
b,e,data=unpack(ssh(query))
assert data is not None and b==b'07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30' and hashlib.sha256(data).hexdigest()=='0c93c07a6a927cacb8b7309a87919cbb7593a4f4562b1ae7b4a3cd5eb84d53d1'
print(b.decode(), 'EXT4',e.decode())
assert data is not None
if data is None:print('DSS unavailable to current user');quit()
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-last-kmsg-',delete=False) as f:
 f.write(data)
 print(P(f.name).name,len(data),hashlib.sha256(data).hexdigest())
q='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+b.decode()+';cat /run/e850-platform-startup.kmsg'
now=ssh(q)
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-current-kmsg-',delete=False) as f:
 f.write(now)
 print(P(f.name).name,len(now),hashlib.sha256(now).hexdigest())

PY
```

### ext4 범위와 직전 작업·마지막 저널 구간만 읽기

WSL Ubuntu · SHA256 `1392e77a13f449fdc08fb06a37e60fd6ae31a81115d3b1f5b50e7d21294ea797`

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
boot='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","echo OBS=EXT:$(stat -f -c %S.%b.%f.%a /boot):$(cat /sys/class/block/mmcblk0p24/size);echo OBS=MOUNT:$(findmnt -n -o FSTYPE /);echo OBS=BOOTPREV:$(journalctl --list-boots --no-pager|tail -2|head -1|awk '{print $1}');echo OBS=LIMIT:$(journalctl --disk-usage|tr -dc 'a-zA-Z.0-9:');echo OBS=LASTRUN:$(journalctl -b -1 -u e850-isp-sparse-4be3dd49e9f4 -o cat --no-pager|grep -c '^CHECK ' || true)","journalctl -b -1 -u e850-isp-sparse-4be3dd49e9f4 -o cat --no-pager|grep -E '^(CHECK |RuntimeError|OSError)'|head -2|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=END:/';echo OBS=JOURNALS:$(find /var/log/journal -name '*.journal~' -type f -printf '%b\\n'|awk '{s+=$1} END{print NR\".\"s}');echo OBS=ARCHIVED:$(find /var/log/journal -name '*@*.journal' -type f -printf '%b\\n'|awk '{s+=$1} END{print NR\".\"s}')","echo OBS=PRIORPANIC:$(journalctl -b -1 -k --no-pager -o cat|grep -icE 'Kernel panic|BUG:|Oops:|Call trace:|kernel NULL|rcu.*stall|lockup|Out of memory|SError|Unable to handle|\\[SCHED-SNAPSHOT\\]' || true); echo OBS=KMSG:$(dmesg|grep -Ei 'I/O error|EXT4-fs error|mmc.*timeout|Kernel panic|BUG:|Oops:'|grep -iv 'debug:'|wc -l);echo OBS=PREVIOUS:$(journalctl -b -1 --no-pager -o short-monotonic -n1|cut -d']' -f1|tr -dc '0-9.')"]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 17:11 KST 결과

c151cd5의 새 부팅 07d9c623…에서 COM12 root, 기본 b6609ba6…, 77개 모듈과 Wi-Fi·Xfce·RAW 복귀 확인. ext4 오류 0, 가용 245048 KiB로 쓰기를 보류했다. e850-platform-obs-6ccba75cb375.json SHA256 6d3d221b3b14ab037c05d7db42913cb3c908431c9362f79c5e59725c2d9902ce. 5/5, 84초 42/42/41°C, running, jobs·failed·deferred 0, link 1, UDC configured, 센서 suspended. ext4 recovery complete 1. 넓은 KLOG 매칭 4개는 원문 대조 전이다. 직전 DSS 2097152 B SHA256 0c93c07a6a927cacb8b7309a87919cbb7593a4f4562b1ae7b4a3cd5eb84d53d1, 광역 매칭 0. 등록된 SSH 대상에서 두 원문을 비공개 회수하고 과거 작업 결과와 파티션 범위를 읽는다. COM12 건식 4개 최대 805자. 부팅 경로·서비스 변경과 로그 삭제는 없다.

### DSS 전체 원문과 현재 시작 로그 대조

WSL Ubuntu · SHA256 `3e46b398e797a2c4ebb39558c5851fa92eee38442c5d532f17e3cf8264245e8c`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,collections
d=P.home()/'.local/share/e850-evidence'
for k,h in [('e850-last-kmsg-edokeun8','0c93c07a6a927cacb8b7309a87919cbb7593a4f4562b1ae7b4a3cd5eb84d53d1'),('e850-current-kmsg-d7gprnrj','b2bfd29316986539dd0840aa386f8bd5a2deedcd14882d52ad47c0ca2df032f1')]:
 b=(d/k).read_bytes()
 assert hashlib.sha256(b).hexdigest()==h
 lines=b.replace(b'\0',b'').decode(errors='replace').splitlines()
 ev=re.compile(r'I/O error|EXT4-fs error|mmc.*timeout|Kernel panic|BUG:|Oops:|lockup|rcu.*stall|Out of memory|Unable to handle|watchdog:|Internal error:|recovery complete|Kernel Booting SEQ|Call trace:|SCHED-SNAPSHOT|emergency restart',re.I)
 def clean(s):return re.sub(r'(?:[a-f0-9]{2}:){4,}[a-f0-9]{2}|\b[a-f0-9]{9,}\b|\b(\d{1,3}\.){3}\d{1,3}\b','ID',s,flags=re.I)[:148]
 events=[(n,clean(x)) for n,x in enumerate(lines) if ev.search(x)]
 print(k,len(b),len(lines),len(events))
 for n,x in events[:9]:print(n,x)
 if 'last-' in k:
  print('HEAD_TAIL',clean(lines[0]),clean(lines[-1]))
  print('TASKS',collections.Counter(m.group(1) if m.group(1).startswith('sugov:') else 'other' for x in lines if (m:=re.search(r'comm=(\S+) pid=',x))).most_common(4))
  print('OTHER',len([x for x in lines if 'cpus_ptr=' not in x]))
PY
```

### 직전 부팅 ID를 대조하고 현재 및 직전 커널 기록만 tmpfs에 확보

WSL Ubuntu · SHA256 `cf9ad18b3fa627d04c5359c3fee089b7f811a2f948d72099febd37abd69a84e7`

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
boot='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","prev=$(journalctl -b -1 -k -n 1 -o json --no-pager|python3 -IB -c 'import hashlib,json,sys,uuid; x=json.load(sys.stdin);print(hashlib.sha256(str(uuid.UUID(x[\"_BOOT_ID\"])).encode()).hexdigest())'); test \"$prev\" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && test \"$(findmnt -n -o FSTYPE /run)\" = tmpfs && test \"$(df -k --output=avail /run|tail -1)\" -gt 131072 && test \"$(id -u e850)\" = 1000 && test \"$(id -g e850)\" = 1000 || exit 21; umask 077; mkdir -m 700 /run/e850-kernel-66574f413e858cf9; echo OBS=PREVIOUS:$prev","d=/run/e850-kernel-66574f413e858cf9;test \"$(stat -c %u.%a \"$d\")\" = 0.700 || exit 22; umask 077; set -C; journalctl -k -b -1 --no-pager -o short-monotonic >\"$d/previous\"; journalctl -k -b 0 --no-pager -o short-monotonic >\"$d/current\";for n in previous current;do test -s \"$d/$n\";echo OBS=$n:$(stat -c %s \"$d/$n\"):$(sha256sum \"$d/$n\"|cut -c1-64);done; chgrp 1000 \"$d/previous\" \"$d/current\" \"$d\";chmod 640 \"$d/previous\" \"$d/current\"; chmod 710 \"$d\"","echo OBS=FAULT:$(grep -iEc \"kernel panic|Oops:|watchdog:|\\[SCHED-SNAPSHOT\\]|Unable to handle|Out of memory|Call trace:\" /run/e850-kernel-66574f413e858cf9/previous||true);echo OBS=ROOT:$(stat -c %u.%g.%a /run); echo OBS=FREE:$(df -k --output=avail /boot|tail -1|tr -d \" \");echo OBS=STABLE:$(systemctl is-system-running);echo OBS=PREVMARK:$(journalctl -b -1 --no-pager -n1 -o short-monotonic|cut -d']' -f1|tr -dc '0-9.')"]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 길이·해시·순서 해석기 회귀

WSL Ubuntu · SHA256 `eba7bba0ce94dde397fd51abe555573302f9f669b53afbe4679bc8ce18043974`

```bash
python3 -I - dry <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
import re,sys
directory='/run/e850-kernel-66574f413e858cf9'
batch='set -eu;test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30 || exit 29; cd '+directory+';test "$(stat -c %a.%u.%g .)" = 710.0.1000 || exit 28;for n in previous current;do test "$(stat -c %a.%u.%g.%h "$n")" = 640.0.1000.1 || exit 27; stat -c %s "$n"; sha256sum "$n" | cut -c1-64; cat "$n";done'
s.run(['sh','-n','-c',batch],check=True)
def split(data):
 out={}
 for k in ('previous','current'):
  n,h,data=data.split(b'\n',2);assert n.isdigit() and 0<int(n)<33554432
  chunk,data=data[:int(n)],data[int(n):]
  assert len(chunk)==int(n) and hashlib.sha256(chunk).hexdigest().encode()==h
  out[k]=chunk
 assert not data
 return out
if os.sys.argv[1]=='dry':
 x=b'3\n'+hashlib.sha256(b'abc').hexdigest().encode()+b'\nabc'
 assert split(x+x)=={'previous':b'abc','current':b'abc'}
 for y in (x,x+x+b'!',x+x[:-1],x.replace(b'abc',b'xyz')+x):
  try:split(y)
  except (ValueError,AssertionError):continue
  raise AssertionError
 print('JOURNAL_PARSER_OK');sys.exit(0)
root=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-kernel-pair-'))
data=split(ssh(batch))
for k,b in data.items():
 with (root/k).open('xb') as f:
  assert f.write(b)==len(b)
  f.flush();os.fsync(f.fileno())
 assert (root/k).read_bytes()==b
 print(root.name,k,len(b),hashlib.sha256(b).hexdigest())
PY
```

### 기존 SSH 키로 두 로그를 개인 WSL로 회수

WSL Ubuntu · SHA256 `67cb6cec6b5be52596cb40fce727ff7ecf2d2c90230431c80162234106594381`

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
import re
directory='/run/e850-kernel-66574f413e858cf9'
batch='set -eu;test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30 || exit 29; cd '+directory+';test "$(stat -c %a.%u.%g .)" = 710.0.1000 || exit 28;for n in previous current;do test "$(stat -c %a.%u.%g.%h "$n")" = 640.0.1000.1 || exit 27; stat -c %s "$n"; sha256sum "$n" | cut -c1-64; cat "$n";done'
s.run(['sh','-n','-c',batch],check=True)
def split(data):
 out={}
 for k in ('previous','current'):
  n,h,data=data.split(b'\n',2);assert n.isdigit() and 0<int(n)<33554432
  chunk,data=data[:int(n)],data[int(n):]
  assert len(chunk)==int(n) and hashlib.sha256(chunk).hexdigest().encode()==h
  out[k]=chunk
 assert not data
 return out
if os.sys.argv[1]=='dry':
 x=b'3\n'+hashlib.sha256(b'abc').hexdigest().encode()+b'\nabc'
 assert split(x+x)=={'previous':b'abc','current':b'abc'}
 for y in (x,x+x+b'!',x+x[:-1],x.replace(b'abc',b'xyz')+x):
  try:split(y)
  except (ValueError,AssertionError):continue
  raise AssertionError
 print('JOURNAL_PARSER_OK');sys.exit(0)
root=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-kernel-pair-'))
data=split(ssh(batch))
for k,b in data.items():
 with (root/k).open('xb') as f:
  assert f.write(b)==len(b)
  f.flush();os.fsync(f.fileno())
 assert (root/k).read_bytes()==b
 print(root.name,k,len(b),hashlib.sha256(b).hexdigest())
PY
```

### 17:13 KST 결과

27adbd6 후 SSH 복귀, 직전 DSS 전체 22075행이 sugov:0 반복이다. 직전 journal의 종료 구간은 별도로 남아 부팅 해시 확인 후 회수한다. e850-isp-panic-rx-6f6y58wv.log 634781 B SHA256 41d05b12c7173ece423746d9bf71e3530cdd6dccbc8dd048caac83b0a7a6add3. 새 U-Boot 1회, recovery complete 1회. e850-last-kmsg-edokeun8 SHA256 0c93c07a6a927cacb8b7309a87919cbb7593a4f4562b1ae7b4a3cd5eb84d53d1, 7789.414945–7973.362183초에 22075행 전부 동일 작업이라 최초 원인 없음. e850-current-kmsg-d7gprnrj SHA256 b2bfd29316986539dd0840aa386f8bd5a2deedcd14882d52ad47c0ca2df032f1, 새 부팅에서 debug:를 뺀 기존 광역 조건 일치 0. e850-platform-obs-30b257218f38.json SHA256 63ad25e569489f0ed1801b785e9cb087e126f1e1d19ef4545a13e3770951c9c7. COM12 4/4, 42/42/41°C. ext4 4096 B 단위 가용 61263, 파티션 113184672 sectors, journal 158.9 MiB. 직전 journal 마지막 7253.709772초, 광역 일치 106, 기존 작업 CHECK 결과 0. 부팅 ID 검증과 해시 기반 원문 회수 분기 대역 정상 1·거부 4. /run만 사용, 4개 최대 891자. 사용자 식별 정보와 원문은 GitHub에서 제외한다.

### 직전 저널과 현재 커널의 실제 일치 원문 분류

WSL Ubuntu · SHA256 `525c81e741e187e82e3af639f85bb49e4e00ecd2c00f364f591bc439ea601eb1`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,collections
d=P.home()/'.local/share/e850-evidence/e850-kernel-pair-v1lib455'
for k,h in [('previous','34a9cbe036157f0709ffc664c2c455782dd68f59eb13765f0a9973917567e02e'),('current','27a2ce779d7054293695c9a8e7f949646ded84cf25d699319850c401983eb4b8')]:
 b=(d/k).read_bytes()
 assert hashlib.sha256(b).hexdigest()==h
 lines=b.decode(errors='replace').splitlines()
 def clean(s):
  s=re.sub(r'^(\[.*?\]) \S+ kernel: ',r'\1 ',s)
  if re.search(r'pass|ssid|identity|secret|auth|token|key=',s,re.I):return '<private>'
  return re.sub(r'(?:[a-f0-9]{2}:){4,}[a-f0-9]{2}|\b[a-f0-9]{9,}\b|\b(\d{1,3}\.){3}\d{1,3}\b','ID',s,flags=re.I)[:154]
 common=re.compile('Kernel panic|BUG:|Oops:|Call trace:|kernel NULL|rcu.*stall|lockup|Out of memory|SError|Unable to handle|\\[SCHED-SNAPSHOT\\]',re.I)
 bad=[s for s in lines if common.search(s)]
 print(k,len(lines),len(bad),collections.Counter(common.search(x)[0] for x in bad))
 print('NONDEBUG',*[clean(x) for x in bad if 'debug:' not in x.lower()][-5:],sep='\n')
 if k=='previous':
  for x in lines[-12:]:print(clean(x))
 else:print('TAIL',clean(lines[-1]))
PY
```

### 회수한 RAM 사본을 root 전용으로 돌리고 파일시스템 경계 확인

WSL Ubuntu · SHA256 `23709afd15c127288b2666c10ed50de1b43a784a558e732cfb2ef6e29bb5f1be`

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
boot='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","d=/run/e850-kernel-66574f413e858cf9;test \"$(stat -c %u.%g.%a \"$d\")\" = 0.1000.710 && test \"$(sha256sum \"$d/previous\"|cut -c1-64)\" = 34a9cbe036157f0709ffc664c2c455782dd68f59eb13765f0a9973917567e02e && test \"$(sha256sum \"$d/current\"|cut -c1-64)\" = 27a2ce779d7054293695c9a8e7f949646ded84cf25d699319850c401983eb4b8 || exit 23; chmod 700 \"$d\";chmod 600 \"$d/previous\" \"$d/current\";echo OBS=LOCKED:$(stat -c %u.%a \"$d\")","echo OBS=FS:$(findmnt -n -o SOURCE,FSTYPE /|tr -s ' ' .);echo OBS=FREE:$(stat -f -c %S.%b.%f.%a /boot); echo OBS=SECTORS:$(cat /sys/class/block/mmcblk0p24/start).$(cat /sys/class/block/mmcblk0p24/size);echo OBS=JOURNAL:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=TOOLS:$(command -v resize2fs || echo missing).$(command -v tune2fs || echo missing);echo OBS=MEM:$(awk '/MemAvailable:/{print $2}' /proc/meminfo);echo OBS=RUN:$(df -k --output=avail /run|tail -1|tr -d \" \")","for p in /boot /opt;do python3 -IB -c 'import pathlib,sys,re;d=pathlib.Path(sys.argv[1]);fs=sorted(((sum(q.lstat().st_blocks for q in [p,*p.glob(\"*\"),*p.glob(\"*/*\")])//2,p.name) for p in d.iterdir() if re.fullmatch(\"e850-[a-zA-Z0-9._-]+|Image(?:-r3)?\",p.name) and not p.is_symlink()),reverse=True);print(\"OBS=TOTAL:\"+d.name+\":\"+str(sum(n for n,k in fs)));[print(\"OBS=TOP:\"+d.name+\":\"+k+\":\"+str(n)) for n,k in fs[:14] if n>=2000]' \"$p\";done","if command -v dumpe2fs >/dev/null;then LC_ALL=C dumpe2fs -h /dev/mmcblk0p24 2>/dev/null|grep -E '^(Block count:|Reserved block count:|Free blocks:|Block size:|Inode size:|Reserved GDT blocks:|Filesystem features:|Filesystem state:|Blocks per group:)'|tr -s ' ' .|sed 's/^/OBS=SUPER:/';fi; echo OBS=PKG:$(dpkg-query -W -f='${Installed-Size}\\n' 2>/dev/null|awk '{s+=$1} END{print s}');echo OBS=LOAD:$(cut -d' ' -f1 /proc/loadavg)"]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### Windows 전용 SSH 터널과 TigerVNC 소켓 상태

WSL Ubuntu · SHA256 `86ea67b1d5dec03083edbe502214a74f9174f249e639148144b641cda02b7b62`

```bash
powershell.exe -NoProfile -NonInteractive -Command '
$ErrorActionPreference="Stop"
$ssh = @(Get-Process -Name ssh -ErrorAction SilentlyContinue)
$vnc = @(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
"SSH "+$ssh.Count+" VIEWER "+$vnc.Count
$tcp = @(Get-NetTCPConnection -ErrorAction Stop)
"SSH_UP "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.RemotePort -eq 2222 -and $_.State -eq "Established"}).Count
"TUNNEL "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.LocalAddress -eq "127.0.0.1" -and $_.LocalPort -eq 15990 -and $_.State -eq "Listen"}).Count
"VIEW "+@($tcp|Where-Object {$vnc.Id -contains $_.OwningProcess -and $_.RemoteAddress -eq "127.0.0.1" -and $_.RemotePort -eq 15990 -and $_.State -eq "Established"}).Count
'
```

### 17:16 KST 결과

a7e0965의 직전 journal은 7253.709772초에서 끝난다. 광역 일치 106개는 debug: 105개 및 el1_serror 설정 1개다. 최초 예외는 미확보. 부팅 환경과 원본을 보존하고 용량 및 복구 후 PC 접속을 확인한다. e850-platform-obs-2f751996f379.json SHA256 2059942ab53104231e9d08fcc308da231405c8a8ee13d30528fb36379f54bc6d. 4/4, 42/41/40°C. 부팅 ID 73786bdf… 일치. e850-kernel-pair-v1lib455/previous 1222565 B SHA256 34a9cbe036157f0709ffc664c2c455782dd68f59eb13765f0a9973917567e02e, current 205975 B SHA256 27a2ce779d7054293695c9a8e7f949646ded84cf25d699319850c401983eb4b8. SSH 회수값과 COM12 일치. 직전 저널의 마지막은 WLBT 정보다. 원인으로 볼 근거는 없다. debug:의 끝이 bug:와 겹쳤고 dpm 기본 설정이 SError와 겹쳤다. 감시기에서 실제 커널 결함 검출은 유지한다. 대규모 순회 없이 부팅 및 도구 폴더 두 단계만 확인하고 ext4 범위와 실제 GUI 소켓을 확인한다. 5개 최대 830자.

### WSL 복구 원본과 DVS 압축 사본의 바이트 및 EMS 소스 대조

WSL Ubuntu · SHA256 `c6c4980f2823d0aa647f690c2d83a32c40b2247b66f7f5d7f04c2a1c5982d383`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import hashlib,lzma,os,stat
base=P.home()/'soc-project/linux510-out-base/r3-core-repair-8ijpejep'
old=base/'files/dvs/fimc-is.ko'
new=P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e/candidate/dvs/fimc-is.ko.xz'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(new.read_bytes())=='57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe'
assert lzma.decompress(new.read_bytes())==old.read_bytes() and sha(old.read_bytes())=='39381890e63fbc5419efa3b49ed8d328496f2a8c9ab384cd525766a9be11ce33'
print('DVS_ORIGINAL',len(old.read_bytes()),sha(old.read_bytes()),'XZ',new.stat().st_size,sha(new.read_bytes()))
assert sha((base/'vendor-src/kernel/sched/ems/ems.ko').read_bytes())=='c1195544c6426d5e773b40bff340b330845942b656f1a8f1ddbdd19c27a4fef6'
assert sha((base/'files/core/ems.ko').read_bytes())=='5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5'
print('EMS_MATCH',sha((base/'vendor-src/kernel/sched/ems/main.c').read_bytes()))
PY
```

### 기본·복구용을 제외한 과거 DVS 파일의 읽기 전용 식별

WSL Ubuntu · SHA256 `d83d3ddca9f9e5fae1886486a8829f16d318b58523c5649306325f6489e175c2`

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
boot='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","cd /boot;for d in e850-friday-trial e850-r3-trial e850-opp-test e850-ports-test;do f=\"$d/dvs/fimc-is.ko\";if test -f \"$f\" && test ! -L \"$f\";then echo OBS=FILE:$d:$(stat -c %u.%g.%a.%s.%h.%b.%i.%Y \"$f\"):$(sha256sum \"$f\"|cut -c1-64);else echo OBS=NO:$d;fi;done","echo OBS=DVS:$(grep -c -E 's5krc1s|is_cis_rc1' /proc/modules||true);echo OBS=ROOTDISK:$(stat -f -c %a /boot);echo OBS=IMAGES:$(sha256sum /boot/e850-r3-tmu-trial/dvs/fimc-is.ko.xz|cut -c1-64);echo OBS=ENV:$(head -c 131072 /dev/mmcblk0boot1 |sha256sum|cut -c1-64);echo OBS=MNT:$(awk '$5==\"/boot\" || $5 ~ \"^/boot/\"{n++}END{print n+0}' /proc/self/mountinfo);echo OBS=PROC:$(grep -c 'e850-' /proc/cmdline||true)","cd /boot;for d in e850-friday-trial e850-r3-trial e850-opp-test e850-ports-test;do test -d \"$d\" ||continue; echo OBS=DIR:$d:$(stat -c %a.%u.%g.%d \"$d\"):$(stat -c %a.%u.%g.%d \"$d\"/dvs);done; echo OBS=FS:$(stat -c %d /boot);echo OBS=STATE:$(systemctl is-system-running); echo OBS=PROTECT:$(cat /sys/block/mmcblk0boot1/force_ro)"]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 17:19 KST 결과

d5d865a의 실물 확인. 유선 PC SSH와 127.0.0.1 터널, VNC 연결 각각 1개다. 파티션을 건드리지 않고 과거 비활성 DVS 모듈 중복을 대조한다. e850-platform-obs-b04a6fd53728.json SHA256 e2528a285d09fde48644926e10ea47c862532d3a19f0be39b3aabd254b2240e6. 5/5, 41/41/40°C, RAM 로그 폴더 0700 복원. p24 시작 8957968 길이 113184672 sectors, 마운트 ext4 블록 786432×4096 B, 예비 블록 39321, 오류 0. 가용 61263×4096 B. /boot의 프로젝트 폴더 두 단계 490452 KiB. 과거 각 61520~61684 KiB, 현행 11364 KiB. WSL r3-core-repair-8ijpejep/files/dvs/fimc-is.ko 56979552 B SHA256 39381890e63fbc5419efa3b49ed8d328496f2a8c9ab384cd525766a9be11ce33는 기존 5981876 B xz의 복원값과 일치. 현재 부팅 디렉터리·두 복구 경로는 공유 대상으로 사용하지 않는다. 별도 4개 과거 경로 해시 확인은 건식 4개 최대 805자. 실제 카메라 증거와 별개다.

### EMS 패닉 통지기에서 DL 트리 순회 수정

WSL Ubuntu · SHA256 `cd93587fba2cf11155c33a77d876caa8906a0297d979ebd5fc0323b51fa8cfd5`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import difflib,hashlib,subprocess as sp
root=P.home()/'soc-project/linux510-out-base/r3-core-repair-8ijpejep/vendor-src'
p='kernel/sched/ems/main.c'
b=(root/p).read_bytes()
assert hashlib.sha256(b).hexdigest()=='cd03eef4a2ef4067628837a9e89bd6121c7392d302293a5eec07f2d41af570a3'
t=b.decode()
key='\t\t\t\tprint_task_info(p);\n\t\t\t\tnext_node = rq->dl.pushable_dl_tasks_root.rb_leftmost;'
assert t.count(key)==1
u=t.replace(key,'\t\t\t\tprint_task_info(p);\n\t\t\t\tnext_node = rb_next(next_node);')
assert u.count('rq->dl.pushable_dl_tasks_root.rb_leftmost;')==1 and 'next_node = rb_next(next_node);' in (root/'kernel/sched/deadline.c').read_text()
dst=P('tools/boot-stabilization/ems-panic-deadline.patch')
patch=''.join(difflib.unified_diff(t.splitlines(True),u.splitlines(True),fromfile='a/'+p,tofile='b/'+p,n=1))
sp.run(['git','-C',str(root),'apply','--check','-'],input=patch.encode(),check=True)
with dst.open('x') as f:f.write(patch)
print(hashlib.sha256(patch.encode()).hexdigest(),hashlib.sha256(u.encode()).hexdigest())
PY
```

### 실제 기존 모듈 설정을 이용한 ARM64 EMS 별도 증분 빌드

WSL Ubuntu · SHA256 `b7cc56cab6916b2341e12285bc32db470a3bde2c458b266663463002214fb850`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,re,runpy,tempfile,hashlib,shutil,subprocess as sp
os.umask(0o077)
W=P.home()/'soc-project/linux510-out-base/r3-core-repair-8ijpejep'
S=W/'vendor-src';E=S/'kernel/sched/ems';O=W/'build'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
helper=P('tools/boot-stabilization/e850-r3-ems-candidate-build.py')
assert sha(helper)=='36afb51cea06cd55dc4b972d974de72b5fd58487aeaeaa5f98204328e9418509'
h=runpy.run_path(str(helper));ll=h['LLVM']
env={'PATH':str(ll)+':/usr/sbin:/usr/bin:/sbin:/bin','HOME':str(P.home()),'LC_ALL':'C'}
run=lambda *a:sp.check_output(list(map(str,a)),env=env,stderr=sp.PIPE,timeout=25)
assert run('git','-C',S,'rev-parse','HEAD').decode().strip()==h['HEAD']
assert b'r450784e' in run(ll/'clang','--version') and b'14.0.7' in run(ll/'ld.lld','--version')
patch=P('tools/boot-stabilization/ems-panic-deadline.patch').resolve()
pins={O/'.config':'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777',O/'Module.symvers':'2de4acf5541f3e7ae18411d0afffc44f7d7ad8eb8d30cbdccbc6391da2589283',E/'ems.ko':'c1195544c6426d5e773b40bff340b330845942b656f1a8f1ddbdd19c27a4fef6',E/'main.c':'cd03eef4a2ef4067628837a9e89bd6121c7392d302293a5eec07f2d41af570a3',W/'files/core/ems.ko':'5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5',patch:'076f5de2bc9a7554e0e0aa1c7a859f5606f9963840842fd201494e4400bea90e',W/'repair.patch':'f9e0650808179521a4c30fff64d41f86d2369c3caeed3e887f47ce9920b21ab7',E/'Module.symvers':'82e19ab63ed6885acbae416e372d8a48116dbe85d6845b22ca171bc85bc90f8a'}
assert all(sha(k)==v for k,v in pins.items())
assert run('git','-C',S,'diff','--binary','--','kernel/sched/ems')==(W/'repair.patch').read_bytes()
assert (O/'include/config/kernel.release').read_text().strip()==h['REL']
init=E/'main.c'
work=P(tempfile.mkdtemp(prefix='e850-ems-panic-',dir='/tmp'))
print('WORK',work,flush=True)
out=work/'build';src=work/'tree';m=src/'kernel/sched/ems'
shutil.copytree(O,out,symlinks=True)
m.mkdir(parents=True)
for p in S.iterdir():
 if p.is_dir() and p.name not in ('.git','kernel'): (src/p.name).symlink_to(p)
for directory in ('kernel','kernel/sched'):
 for p in (S/directory).iterdir():
  if p.name not in ('ems','sched') and not p.name.startswith('.'): (src/directory/p.name).symlink_to(p)
for f in E.iterdir():
 if (f.name in ['Makefile','Kbuild'] or f.suffix in ('.h','.c','.S')) and not f.name.endswith('.mod.c'):
  assert f.is_file() and not f.is_symlink()
  shutil.copyfile(f,m/f.name)
sp.run(['patch','--fuzz=0','--batch','-p1','-i',str(patch)],env=env,cwd=src,check=True)
assert sha(m/'main.c')=='b05261f65f3cc9c39e08a6af6bacd2578f56b2fbcfcf845cd33d7b265a648509'
assert all(sha(f)==sha(E/f.name) for f in m.iterdir() if f.name!='main.c')
cmd=['make','-C',str(S),'O='+str(out),*h['FLAGS'],'M='+str(m),'-j3','modules']
with (work/'build.log').open('xb') as log:
 r=sp.run(cmd,env=env,stdout=log,stderr=sp.STDOUT,timeout=700)
print('BUILD',r.returncode,sha(work/'build.log'),flush=True)
assert r.returncode==0
def exports(path):
 return {(s[0],s[1],*s[3:]) for line in path.read_text().splitlines() if (s:=line.split())}
def versions(file):
 return {x.split()[1]:x.split()[0] for x in run('modprobe','--dump-modversions',file).decode().splitlines()}
def compare():
 a=E/'ems.ko';b=m/'ems.ko';c=work/'ems.ko'
 assert not run('modinfo','-F','signer',b).strip() and not b.read_bytes().endswith(b'~Module signature appended~\n')
 run(ll/'llvm-strip','--strip-debug','-o',c,b)
 for key in ('name','vermagic','depends','softdep','firmware','signer','parm'):
  assert run('modinfo','-F',key,a)==run('modinfo','-F',key,b)==run('modinfo','-F',key,c),key
 assert len(exports(m/'Module.symvers'))==19 and exports(m/'Module.symvers')==exports(E/'Module.symvers')
 old=versions(a);new=versions(b)
 assert new==versions(c)
 sym={t[1]:t[0] for line in (out/'Module.symvers').read_text().splitlines() if (t:=line.split())}
 assert old.keys()<=new.keys() and (new.keys()-old.keys())=={'rb_next'} and all(new[n]==old[n] for n in old)
 assert all(sym.get(n)==v for n,v in new.items()) and new['rb_next']=='0xca9360b5'
 assert b'rb_next' in run(ll/'llvm-objdump','-r',c)
 assert sha(out/'.config')==sha(O/'.config') and all(sha(k)==v for k,v in pins.items())
 print('EXPORTS',19,'IMPORTS',len(old),len(new),'rb_next',new['rb_next'])
 print('FULL',b.stat().st_size,sha(b),'COMPACT',c.stat().st_size,sha(c))
compare()
PY
```

### 정확한 반복문과 커널 rb_next를 사용한 대역 비교

WSL Ubuntu · SHA256 `02115bc258a644d6489454b7c36efdba380f05972a051369262f52f162eea13a`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import hashlib,re,tempfile,subprocess as sp,os
W=P.home()/'soc-project/linux510-out-base/r3-core-repair-8ijpejep/vendor-src'
T=P('/tmp/e850-ems-panic-ikafnu_0')
a=W/'kernel/sched/ems/main.c'
b=T/'tree/kernel/sched/ems/main.c'
assert hashlib.sha256(a.read_bytes()).hexdigest()=='cd03eef4a2ef4067628837a9e89bd6121c7392d302293a5eec07f2d41af570a3'
assert hashlib.sha256(b.read_bytes()).hexdigest()=='b05261f65f3cc9c39e08a6af6bacd2578f56b2fbcfcf845cd33d7b265a648509'
src=(W/'lib/rbtree.c').read_text()
f=src[src.index('struct rb_node *rb_next('):src.index('EXPORT_SYMBOL(rb_next)')].strip()
assert f.endswith('}')
def loop(p):
 text=p.read_text()
 return text[text.index('next_node = rq->dl.pushable_dl_tasks_root.rb_leftmost;'):text.index('\n\t\t}',text.index('while (next_node)'))]
old,new=map(loop,(a,b))
assert old.count('rb_leftmost')==2 and new.count('rb_leftmost')==new.count('rb_next(')==1
code=r'''
#include <stddef.h>
#include <assert.h>
#include <stdio.h>
struct rb_node {struct rb_node *parent, *rb_left, *rb_right;};
#define rb_parent(x) ((x)->parent)
#define RB_EMPTY_NODE(x) ((x)->parent==(x))
#define rb_entry(p,t,m) ((t*)((char*)(p)-offsetof(t,m)))
struct task_struct {int id;struct rb_node pushable_dl_tasks;};
struct rq {struct {struct {struct rb_node *rb_leftmost;} pushable_dl_tasks_root;} dl;};
static int seen[32], count;
static struct task_struct task[23];
#define print_task_info(p) do{if(count>=32)return;seen[count++]=(p)->id;}while(0)
'''+f
for name,s in [('old',old),('newer',new)]:
 code+='\nstatic void '+name+'(struct rq *rq){struct task_struct *p;struct rb_node *next_node;'+s+'}\n'
code+=r'''
static struct rb_node *tree(int lo,int hi,struct rb_node *parent) {
 if(lo==hi)return NULL;
 int mid=(lo+hi)/2;
 task[mid].id=mid;
 struct rb_node *p=&task[mid].pushable_dl_tasks;
 p->parent=parent;
 p->rb_left=tree(lo,mid,p);
 p->rb_right=tree(mid+1,hi,p);
 return p;
}
int main(void) {
 struct rq rq={0};
 for (int n=0;n<=23;n++) {
  struct rb_node *p=tree(0,n,NULL);
  while(p && p->rb_left)p=p->rb_left;
  rq.dl.pushable_dl_tasks_root.rb_leftmost=p;
  count=0;old(&rq);assert(count==(n?32:0));
  for(int x=0;x<count;x++)assert(seen[x]==0);
  count=0;newer(&rq);assert(count==n);
  for(int x=0;x<n;x++)assert(seen[x]==x);
 }
 puts("EMS_DL_OK 0..23 original_repeats=32 ordered_once=24");
}
'''
with tempfile.TemporaryDirectory() as out:
 dst=P(out)/'em'
 sp.run(['cc','-std=c11','-O2','-Wall','-Werror','-x','c','-','-o',dst],input=code.encode(),check=True)
 sp.run([dst],check=True,timeout=3)
log=(T/'build.log').read_text()
print('DIAGNOSTIC',*[x.split('/ems/')[-1] for x in log.splitlines() if 'warning:' in x][:5])
assert not re.search(r'(error:|modpost:.*undefined)',log,re.I)
PY
```

### 기존 DVS 원문으로 실제 하드링크 통합 및 분리 복원과 오류 주입

WSL Ubuntu · SHA256 `ef41feef6d61b0f96a3c582edcf5e0671f59934b2c1c306a4960eb0d9d1d0f6d`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,stat,hashlib,fcntl,subprocess,shutil,tempfile,sys
from contextlib import ExitStack
Mi=2**20
names={"e850-ports-test":[22702,1797353764],"e850-opp-test":[22675,1797344442],"e850-r3-trial":[16565,1796821505],"e850-friday-trial":[16540,1796815661]}
size=56979552
digest='39381890e63fbc5419efa3b49ed8d328496f2a8c9ab384cd525766a9be11ce33'
def need(x):
 if not x:raise RuntimeError('guard')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(Mi),b''):h.update(b)
 return h.hexdigest()
def sync(p):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)

def guard():
 need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64')
 need(hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode()).hexdigest()=='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30')
 need(P('/sys/class/udc/13600000.dwc3/state').read_text().strip()=='configured')
 need(P('/sys/block/mmcblk0boot1/force_ro').read_text().strip()=='1')
 need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()))
 need('s5krc1s' not in P('/proc/modules').read_text().lower())
 need(subprocess.check_output(['systemctl','is-system-running'],text=True,timeout=5).strip()=='running')
 need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0')
 need(P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0')
 z=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))
 need(len(z)==3)
 for a in z:
  t=int((a/'temp').read_text())
  need(5000<=t<76000 and t!=10000 and (a/'mode').read_text().strip()=='enabled')
 need(shutil.disk_usage('/boot').free>=200*Mi)
def recovery():
 with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(hashlib.sha256(f.read(131072)).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e')
 main=P('/boot/e850-r3-tmu-trial')
 for n,h in {'trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643','ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af','dvs/fimc-is.ko.xz':'57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe'}.items():
  need((main/n).lstat().st_nlink==1 and sha(main/n)==h)
 need(sha(P('/boot/Image-r3'))=='7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')
def join(root,ids,uid,gid,check,verify,replace=os.replace):
 check();verify()
 need(len(ids)==4 and len({v[0] for v in ids.values()})==4)
 dev=root.lstat().st_dev
 def folder(p):
  s=p.lstat()
  need(p.resolve(strict=True)==p and stat.S_ISDIR(s.st_mode) and s.st_uid==uid and s.st_gid==gid and s.st_dev==dev and not s.st_mode&0o022)
 def file(p,links,ino):
  s=p.lstat()
  need(stat.S_ISREG(s.st_mode) and (s.st_dev,s.st_ino,s.st_size,s.st_nlink,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(dev,ino,size,links,uid,gid,0o644))
  need(not os.listxattr(p))
  return s
 folder(root)
 paths=[]
 initial=[]
 with ExitStack() as stack:
  for n,(ino,mtime) in ids.items():
   need(n in names)
   p=root/n/'dvs/fimc-is.ko'
   folder(p.parent.parent);folder(p.parent)
   s=file(p,1,ino)
   need(s.st_mtime_ns//10**9==mtime)
   f=stack.enter_context(p.open('rb'))
   fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
   need(os.fstat(f.fileno()).st_ino==s.st_ino and sha(p)==digest)
   paths.append(p);initial.append(s)
   check()
  print('CHECK_ORIGINAL',*[s.st_mtime_ns for s in initial],flush=True)
  first=paths[0];ino=initial[0].st_ino
  for i,p in enumerate(paths[1:],1):
   check()
   a=file(first,i,ino);b=file(p,1,initial[i].st_ino)
   need(a.st_mtime_ns==initial[0].st_mtime_ns and b.st_ctime_ns==initial[i].st_ctime_ns)
   with tempfile.TemporaryDirectory(prefix='.dvs-link-',dir=p.parent) as d:
    link=P(d)/'module'
    os.link(first,link,follow_symlinks=False)
    file(link,i+1,ino)
    sync(link);sync(P(d))
    check()
    need(file(p,1,initial[i].st_ino).st_ctime_ns==initial[i].st_ctime_ns)
    replace(link,p)
    sync(p.parent)
   sync(p.parent)
   file(p,i+1,ino)
   print('CHECK_LINK',i,flush=True)
 for p in paths:file(p,4,ino)
 need(sha(first)==digest)
 check();verify()
 return sum(s.st_blocks*512 for s in initial[1:])

import time,lzma
root=P.home()/'soc-project/linux510-out-base/r3-core-repair-8ijpejep/files/dvs'
original=(root/'fimc-is.ko').read_bytes()
assert len(original)==size and hashlib.sha256(original).hexdigest()==digest
def fixture(td,buf):
 d=P(td)
 paths=[d/k/'dvs/fimc-is.ko' for k in names]
 for p in paths:
  p.parent.mkdir(parents=True)
  p.write_bytes(buf)
  p.chmod(0o644)
 return paths,{k:[p.stat().st_ino,int(p.stat().st_mtime)] for k,p in zip(names,paths)}
def test(kind,buf):
 global size,digest
 size=len(buf);digest=hashlib.sha256(buf).hexdigest()
 with tempfile.TemporaryDirectory() as td:
  p,m=fixture(td,buf)
  if kind=='symlink':p[-1].unlink();p[-1].symlink_to(p[0])
  if kind=='wrong':p[2].write_bytes(b'X'*size)
  if kind=='busy':
   lock=p[-1].open('rb');fcntl.flock(lock,fcntl.LOCK_EX)
  if kind=='uid':p[1].chmod(0o664)
  if kind=='inode':m[next(iter(m))][0]+=1
  state=[(i.lstat().st_ino,sha(i)) for i in p]
  status=[0]
  def check():
   status[0]+=1
   if kind=='thermal' and status[0]==7:raise RuntimeError('guard')
  def move(a,b):
   if kind=='io':raise OSError
   os.replace(a,b)
  try:gain=join(P(td),m,os.getuid(),os.getgid(),check,lambda:None,move)
  except (OSError,RuntimeError):
   assert kind!='ok' and state==[(i.lstat().st_ino,sha(i)) for i in p] and p[0].stat().st_nlink==1
   return
  assert kind=='ok' and len({i.stat().st_ino for i in p})==1 and gain>0
  for i in p[1:]:
   tmp=i.with_suffix('.copy')
   shutil.copy2(i,tmp);assert sha(tmp)==digest;os.replace(tmp,i);sync(i.parent)
  assert all(i.stat().st_nlink==1 and i.read_bytes()==buf for i in p)
  print('JOIN_AND_SPLIT',gain)
for case in ('symlink','wrong','busy','uid','inode','thermal','io'):test(case,b'original'*5000)
test('ok',original)
print('ARCHIVE_ONLY verified 7 failures')
PY
```

### 현행과 복구 경로 밖의 비활성 모듈만 동일 inode로 통합

WSL Ubuntu · SHA256 `f4f430525867a4768d3d0ca383e1546867fdb82934fce82cd32362703b0439b1`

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
boot='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
pr="from pathlib import Path as P\nimport os,stat,hashlib,fcntl,subprocess,shutil,tempfile,sys\nfrom contextlib import ExitStack\nMi=2**20\nnames={\"e850-ports-test\":[22702,1797353764],\"e850-opp-test\":[22675,1797344442],\"e850-r3-trial\":[16565,1796821505],\"e850-friday-trial\":[16540,1796815661]}\nsize=56979552\ndigest='39381890e63fbc5419efa3b49ed8d328496f2a8c9ab384cd525766a9be11ce33'\ndef need(x):\n if not x:raise RuntimeError('guard')\ndef sha(p):\n h=hashlib.sha256()\n with p.open('rb') as f:\n  for b in iter(lambda:f.read(Mi),b''):h.update(b)\n return h.hexdigest()\ndef sync(p):\n fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\ndef guard():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64')\n need(hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode()).hexdigest()=='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30')\n need(P('/sys/class/udc/13600000.dwc3/state').read_text().strip()=='configured')\n need(P('/sys/block/mmcblk0boot1/force_ro').read_text().strip()=='1')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()))\n need('s5krc1s' not in P('/proc/modules').read_text().lower())\n need(subprocess.check_output(['systemctl','is-system-running'],text=True,timeout=5).strip()=='running')\n need(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text().strip()=='0')\n need(P('/sys/kernel/debug/exynos-thermal/emul_call').read_text().strip()=='0')\n z=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(z)==3)\n for a in z:\n  t=int((a/'temp').read_text())\n  need(5000<=t<76000 and t!=10000 and (a/'mode').read_text().strip()=='enabled')\n need(shutil.disk_usage('/boot').free>=200*Mi)\ndef recovery():\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(hashlib.sha256(f.read(131072)).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e')\n main=P('/boot/e850-r3-tmu-trial')\n for n,h in {'trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643','ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af','dvs/fimc-is.ko.xz':'57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe'}.items():\n  need((main/n).lstat().st_nlink==1 and sha(main/n)==h)\n need(sha(P('/boot/Image-r3'))=='7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\ndef join(root,ids,uid,gid,check,verify,replace=os.replace):\n check();verify()\n need(len(ids)==4 and len({v[0] for v in ids.values()})==4)\n dev=root.lstat().st_dev\n def folder(p):\n  s=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(s.st_mode) and s.st_uid==uid and s.st_gid==gid and s.st_dev==dev and not s.st_mode&0o022)\n def file(p,links,ino):\n  s=p.lstat()\n  need(stat.S_ISREG(s.st_mode) and (s.st_dev,s.st_ino,s.st_size,s.st_nlink,s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(dev,ino,size,links,uid,gid,0o644))\n  need(not os.listxattr(p))\n  return s\n folder(root)\n paths=[]\n initial=[]\n with ExitStack() as stack:\n  for n,(ino,mtime) in ids.items():\n   need(n in names)\n   p=root/n/'dvs/fimc-is.ko'\n   folder(p.parent.parent);folder(p.parent)\n   s=file(p,1,ino)\n   need(s.st_mtime_ns//10**9==mtime)\n   f=stack.enter_context(p.open('rb'))\n   fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)\n   need(os.fstat(f.fileno()).st_ino==s.st_ino and sha(p)==digest)\n   paths.append(p);initial.append(s)\n   check()\n  print('CHECK_ORIGINAL',*[s.st_mtime_ns for s in initial],flush=True)\n  first=paths[0];ino=initial[0].st_ino\n  for i,p in enumerate(paths[1:],1):\n   check()\n   a=file(first,i,ino);b=file(p,1,initial[i].st_ino)\n   need(a.st_mtime_ns==initial[0].st_mtime_ns and b.st_ctime_ns==initial[i].st_ctime_ns)\n   with tempfile.TemporaryDirectory(prefix='.dvs-link-',dir=p.parent) as d:\n    link=P(d)/'module'\n    os.link(first,link,follow_symlinks=False)\n    file(link,i+1,ino)\n    sync(link);sync(P(d))\n    check()\n    need(file(p,1,initial[i].st_ino).st_ctime_ns==initial[i].st_ctime_ns)\n    replace(link,p)\n    sync(p.parent)\n   sync(p.parent)\n   file(p,i+1,ino)\n   print('CHECK_LINK',i,flush=True)\n for p in paths:file(p,4,ino)\n need(sha(first)==digest)\n check();verify()\n return sum(s.st_blocks*512 for s in initial[1:])\nif __name__=='__main__':\n gain=join(P('/boot'),names,0,0,guard,recovery)\n print('CHECK_RESULT',gain,shutil.disk_usage('/boot').free,flush=True)"
compile(pr,'entry','exec')
import gzip,base64
raw=pr.encode()
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-link-'+token+'/check.py'
job='e850-isp-link-'+token
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=90 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src}')
extra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*4)
extra.append("journalctl -b -u "+job+" -o cat --no-pager|grep -E '^SPARSE|^CHECK|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -10|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show "+job+" -p ExecMainStatus --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 17:23 KST 결과

3adcbf5 이후 과거 4개 DVS 원본은 모두 39381890…이고 링크 수 1이다. 부팅·복구 파일과 분리된 옛 4개 경로에서만 중복 저장을 정리한다. EMS 패닉 통지기 수정본은 호스트 ABI 확인까지 마쳤다. COM12 e850-platform-obs-da1faefdf411.json SHA256 ac6bdbaa4bd39b2c18c852792f30c4689b5a5527e0f059036de465b1f7262e7a. 4/4, 42/40/40°C, U-Boot 환경 01b99e84…, DVS 비활성, 옛 파일 각 56979552 B. ports-test의 복사본을 유지해 과거 파일 이름·내용·권한은 보존하고 mtime과 inode·링크 수는 통합한다. 독립 변경 전에는 사본 분리가 필요하다. /boot/e850-r3-tmu-trial, e850-early-b6609ba6, e850-ov-ready-30f86673와 /opt, 로그는 제외한다. WSL 동일 원문 통합 및 분리 왕복, 링크·변조·경합·권한·inode·온도 중단·I/O 거부. root 진입부 58ac2b69a8b1e92a57d3212a206f0e8a30e24167e12ece027c43ed0f2b10268f, COM12 건식 14개 최대 910자. 공간 확보 작업의 기존 200 MiB 여유 조건과 배치의 256 MiB 조건을 구분한다. EMS 원본 r3-core-repair-8ijpejep의 main.c cd03eef4…에 [한 줄 패치](../../tools/boot-stabilization/ems-panic-deadline.patch) 최초 문맥 포함판 SHA256 076f5de2bc9a7554e0e0aa1c7a859f5606f9963840842fd201494e4400bea90e. 수정본 b05261f6…는 첫 노드를 되읽던 부분만 rb_next로 바꿨다. WSL /tmp/e850-ems-panic-ikafnu_0/build.log 62debcce86d57990c0d5dbf1851da839c74c3924c6d962fd48b291854ee79386. 기존 ecs.c 64행 미사용 변수 경고 1개 보존. 전체 12693736 B 5b6cd612ab31f6ca80e6a9d5b4f61275a455ca0ae99f13fd710a78d6a0d4b678. compact 1058344 B 15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae. 19개 export·기존 233개 import 일치, rb_next 0xca9360b5 추가. 기존 반복문은 1개 이상에서 첫 작업을 32회 대역 한도까지 반복, 새 코드는 0~23개 각각 순서대로 한 번을 확인했다. 최초 패닉 원인은 미정이다. 보드 패닉 유발 시험은 하지 않는다.

### 기존 패치의 문맥 형식만 정리하고 빌드 원문과 일치 확인

WSL Ubuntu · SHA256 `e2fb6ad22b8a633551229e157bbcc9824b31291abc59efef924b18bb6591095d`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import difflib,hashlib,subprocess as sp
root=P.home()/'soc-project/linux510-out-base/r3-core-repair-8ijpejep/vendor-src'
p='kernel/sched/ems/main.c'
b=(root/p).read_bytes()
assert hashlib.sha256(b).hexdigest()=='cd03eef4a2ef4067628837a9e89bd6121c7392d302293a5eec07f2d41af570a3'
t=b.decode()
key='\t\t\t\tprint_task_info(p);\n\t\t\t\tnext_node = rq->dl.pushable_dl_tasks_root.rb_leftmost;'
assert t.count(key)==1
u=t.replace(key,'\t\t\t\tprint_task_info(p);\n\t\t\t\tnext_node = rb_next(next_node);')
assert u.count('rq->dl.pushable_dl_tasks_root.rb_leftmost;')==1 and 'next_node = rb_next(next_node);' in (root/'kernel/sched/deadline.c').read_text()
dst=P('tools/boot-stabilization/ems-panic-deadline.patch')
patch=''.join(difflib.unified_diff(t.splitlines(True),u.splitlines(True),fromfile='a/'+p,tofile='b/'+p,n=0))
sp.run(['git','-C',str(root),'apply','--unidiff-zero','--check','-'],input=patch.encode(),check=True)
assert hashlib.sha256(dst.read_bytes()).hexdigest()=='076f5de2bc9a7554e0e0aa1c7a859f5606f9963840842fd201494e4400bea90e'
import tempfile
with tempfile.TemporaryDirectory() as td:
 out=P(td)/'new'
 sp.run(['patch','--fuzz=0','--batch','-o',out,root/p],input=patch.encode(),check=True)
 assert out.read_text()==u and out.read_bytes()==P('/tmp/e850-ems-panic-ikafnu_0/tree/kernel/sched/ems/main.c').read_bytes()
dst.write_text(patch)
assert hashlib.sha256(dst.read_bytes()).hexdigest()==hashlib.sha256(patch.encode()).hexdigest()
print(hashlib.sha256(patch.encode()).hexdigest(),hashlib.sha256(u.encode()).hexdigest())
PY
```

### 최종 커밋 패치에서 같은 소스를 만드는 빌드 절차

WSL Ubuntu · SHA256 `36d0fa422aa9a5d5b6d766705dd2c49e0c3e1d6f11b4f2a7d3074f52b08eb541`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,re,runpy,tempfile,hashlib,shutil,subprocess as sp
os.umask(0o077)
W=P.home()/'soc-project/linux510-out-base/r3-core-repair-8ijpejep'
S=W/'vendor-src';E=S/'kernel/sched/ems';O=W/'build'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
helper=P('tools/boot-stabilization/e850-r3-ems-candidate-build.py')
assert sha(helper)=='36afb51cea06cd55dc4b972d974de72b5fd58487aeaeaa5f98204328e9418509'
h=runpy.run_path(str(helper));ll=h['LLVM']
env={'PATH':str(ll)+':/usr/sbin:/usr/bin:/sbin:/bin','HOME':str(P.home()),'LC_ALL':'C'}
run=lambda *a:sp.check_output(list(map(str,a)),env=env,stderr=sp.PIPE,timeout=25)
assert run('git','-C',S,'rev-parse','HEAD').decode().strip()==h['HEAD']
assert b'r450784e' in run(ll/'clang','--version') and b'14.0.7' in run(ll/'ld.lld','--version')
patch=P('tools/boot-stabilization/ems-panic-deadline.patch').resolve()
pins={O/'.config':'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777',O/'Module.symvers':'2de4acf5541f3e7ae18411d0afffc44f7d7ad8eb8d30cbdccbc6391da2589283',E/'ems.ko':'c1195544c6426d5e773b40bff340b330845942b656f1a8f1ddbdd19c27a4fef6',E/'main.c':'cd03eef4a2ef4067628837a9e89bd6121c7392d302293a5eec07f2d41af570a3',W/'files/core/ems.ko':'5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5',patch:'a9a847361bcb7e426d2e3d008958fcdf79e4c09c2c871fdb788b125c2599408c',W/'repair.patch':'f9e0650808179521a4c30fff64d41f86d2369c3caeed3e887f47ce9920b21ab7',E/'Module.symvers':'82e19ab63ed6885acbae416e372d8a48116dbe85d6845b22ca171bc85bc90f8a'}
assert all(sha(k)==v for k,v in pins.items())
assert run('git','-C',S,'diff','--binary','--','kernel/sched/ems')==(W/'repair.patch').read_bytes()
assert (O/'include/config/kernel.release').read_text().strip()==h['REL']
init=E/'main.c'
work=P(tempfile.mkdtemp(prefix='e850-ems-panic-',dir='/tmp'))
print('WORK',work,flush=True)
out=work/'build';src=work/'tree';m=src/'kernel/sched/ems'
shutil.copytree(O,out,symlinks=True)
m.mkdir(parents=True)
for p in S.iterdir():
 if p.is_dir() and p.name not in ('.git','kernel'): (src/p.name).symlink_to(p)
for directory in ('kernel','kernel/sched'):
 for p in (S/directory).iterdir():
  if p.name not in ('ems','sched') and not p.name.startswith('.'): (src/directory/p.name).symlink_to(p)
for f in E.iterdir():
 if (f.name in ['Makefile','Kbuild'] or f.suffix in ('.h','.c','.S')) and not f.name.endswith('.mod.c'):
  assert f.is_file() and not f.is_symlink()
  shutil.copyfile(f,m/f.name)
sp.run(['patch','--fuzz=0','--batch','-p1','-i',str(patch)],env=env,cwd=src,check=True)
assert sha(m/'main.c')=='b05261f65f3cc9c39e08a6af6bacd2578f56b2fbcfcf845cd33d7b265a648509'
assert all(sha(f)==sha(E/f.name) for f in m.iterdir() if f.name!='main.c')
cmd=['make','-C',str(S),'O='+str(out),*h['FLAGS'],'M='+str(m),'-j3','modules']
with (work/'build.log').open('xb') as log:
 r=sp.run(cmd,env=env,stdout=log,stderr=sp.STDOUT,timeout=700)
print('BUILD',r.returncode,sha(work/'build.log'),flush=True)
assert r.returncode==0
def exports(path):
 return {(s[0],s[1],*s[3:]) for line in path.read_text().splitlines() if (s:=line.split())}
def versions(file):
 return {x.split()[1]:x.split()[0] for x in run('modprobe','--dump-modversions',file).decode().splitlines()}
def compare():
 a=E/'ems.ko';b=m/'ems.ko';c=work/'ems.ko'
 assert not run('modinfo','-F','signer',b).strip() and not b.read_bytes().endswith(b'~Module signature appended~\n')
 run(ll/'llvm-strip','--strip-debug','-o',c,b)
 for key in ('name','vermagic','depends','softdep','firmware','signer','parm'):
  assert run('modinfo','-F',key,a)==run('modinfo','-F',key,b)==run('modinfo','-F',key,c),key
 assert len(exports(m/'Module.symvers'))==19 and exports(m/'Module.symvers')==exports(E/'Module.symvers')
 old=versions(a);new=versions(b)
 assert new==versions(c)
 sym={t[1]:t[0] for line in (out/'Module.symvers').read_text().splitlines() if (t:=line.split())}
 assert old.keys()<=new.keys() and (new.keys()-old.keys())=={'rb_next'} and all(new[n]==old[n] for n in old)
 assert all(sym.get(n)==v for n,v in new.items()) and new['rb_next']=='0xca9360b5'
 assert b'rb_next' in run(ll/'llvm-objdump','-r',c)
 assert sha(out/'.config')==sha(O/'.config') and all(sha(k)==v for k,v in pins.items())
 print('EXPORTS',19,'IMPORTS',len(old),len(new),'rb_next',new['rb_next'])
 print('FULL',b.stat().st_size,sha(b),'COMPACT',c.stat().st_size,sha(c))
compare()
PY
```

### 17:24 KST 결과

EMS 패치의 적용 후 파일이 앞서 빌드한 소스와 바이트 단위 일치한다. 과거 모듈 네 경로의 통합은 이력 확인 후 진행한다. R223. 패치 문맥 행에 대한 git diff --check에서 커밋 전에 중단됐다. 실물 명령은 발행하지 않았다. 최종 패치 a9a847361bcb7e426d2e3d008958fcdf79e4c09c2c871fdb788b125c2599408c, git apply --unidiff-zero --check 및 patch --fuzz=0으로 b05261f6… 일치. 같은 소스의 중복 빌드는 생략했다.

### 현재 부팅 압축 원문에서 EMS와 모듈 검사 파일 확인

WSL Ubuntu · SHA256 `9d29cb03c3ffecd48a447ffdb17e6987f441d910ae30b096fceb684235d0f56f`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import runpy,gzip,hashlib
root=P.home()/'.local/share/e850-evidence'
codec=runpy.run_path('tools/debian-rootfs/e850-fix-storage-initramfs.py')
data=(root/'e850-isp-fit-urmw0art/trial-initramfs.cpio.gz').read_bytes()
assert hashlib.sha256(data).hexdigest()=='5b10bf2e3b08cc76ad36d19f49605c255d723b3110be4b7f8653ef53e4939a2d'
entries=codec['parse'](gzip.decompress(data))
for z in entries:
 k,meta,kind,b=z
 if 'ems.ko' in k or 'sha256' in k or b'5bea9741' in b or b'core/ems.ko' in b:
  print(k,len(b),hashlib.sha256(b).hexdigest(),b.count(b'5bea9741'))
 if k=='bin/stage1-storage':
  for line in b.decode().splitlines():
   if any(x in line for x in ('sha256','e850-isp-','mount -o bind','efi','e850-platform.service','ems.ko','core/','archive','kmsg','mmcblk0p24')):print(line[:135])
print('API',[q for q in codec if callable(codec[q])][:19])
PY
```

### 고정 크기의 ISP와 EMS 후보 조립

WSL Ubuntu · SHA256 `4ae30f29a3468292850c78f1d42f1b11d3614baf26662ca749f03072b351a753`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,hashlib,runpy,json,tempfile,gzip,subprocess as sp,zlib,shutil
os.umask(0o077)
from pathlib import Path as P
import gzip,hashlib,json,zlib
sha=lambda b:hashlib.sha256(b).hexdigest()
root=P.home()/'.local/share/e850-evidence'
old=root/'e850-early-pair-ct54k0_e'
orig=(old/'target.json').read_bytes()
assert sha(orig)=='63c600989a01f63a55a4215311fc8b596060aa33ea9b2116e951f077dbbf31c9'
bootmap=json.loads(orig)
assert len(bootmap)==20 and all(sha((old/'candidate'/name).read_bytes())==h for name,h in bootmap.items())
name='trial-initramfs.cpio.gz'
oldsha='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
assert bootmap[name]==oldsha
image=P.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
meta=json.loads((old/'candidate'/'boot-identity.json').read_bytes())
for k in ('Image-r3','ov5647.dtb',name):
 b=(image if k=='Image-r3' else (old/'candidate'/k)).read_bytes()
 assert (len(b),sha(b),'%08x'%zlib.crc32(b))==(meta[k]['bytes'],meta[k]['sha256'],meta[k]['crc32'])
assert meta[name]['crc32']=='8a763079' and meta['ov5647.dtb']['crc32']=='a9438ca7' and meta['Image-r3']['crc32']=='7ab0f2cf'
print('BACKUP_OK',len(bootmap),flush=True)
candidate=root/'e850-isp-fit-urmw0art'/name
assert sha(candidate.read_bytes())=='5b10bf2e3b08cc76ad36d19f49605c255d723b3110be4b7f8653ef53e4939a2d'
codec=runpy.run_path('tools/debian-rootfs/e850-fix-storage-initramfs.py')
decode=codec['parse']
entries=decode(gzip.decompress(candidate.read_bytes()))
old_dir=old/'candidate'
path='e850-r3-core/modules/'
oldmod=(old_dir/'core/ems.ko').read_bytes()
oldtxt=(old_dir/'core/sha256.txt').read_bytes()
newmod=P('/tmp/e850-ems-panic-ikafnu_0/ems.ko').read_bytes()
assert len(newmod)==1058344 and sha(newmod)=='15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae'
assert len(oldmod)==1058280 and sha(oldmod)=='5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5'
assert oldtxt.count((sha(oldmod)+'  ems.ko').encode())==1
newtxt=oldtxt.replace(sha(oldmod).encode(),sha(newmod).encode())
table={e[0]:e[3] for e in entries}
assert table[path+'ems.ko']==oldmod and table[path+'sha256.txt']==oldtxt
updates={path+'ems.ko':newmod,path+'sha256.txt':newtxt}
records=[(n,r,h,updates.get(n,b)) for n,r,h,b in entries]
raw=codec['encode'](records)
dec=decode(raw)
assert len(entries)==len(records)==len(dec)==131
assert [e[0] for e,k in zip(entries,dec) if e!=k]==list(updates)
for e,k in zip(records,dec):
 assert e[:2]==k[:2] and e[3]==k[3] and e[2][:6]+e[2][7:]==k[2][:6]+k[2][7:]
for row in newtxt.decode().splitlines():
 h,n=row.split()
 assert sha(dict((e[0],e[3]) for e in dec)[path+n])==h
assert len(newtxt.splitlines())==5
sp.run(['sh','-n'],input=table['bin/stage1-storage'],check=True)
print('INPUT',len(raw),sha(raw),sha(newtxt),flush=True)
assert 'pigz 2.8' in sp.check_output(['pigz','-V'],text=True)
c=sp.run(['/usr/bin/pigz','-n','-11','-I','1','-p','2','-c'],input=raw,capture_output=True,check=True,timeout=300,env={'PATH':'/usr/bin:/bin'})
assert not c.stderr and 0<len(c.stdout)<=0x2a2f38
data=c.stdout.ljust(0x2a2f38,b'\0')
assert gzip.decompress(data)==raw==sp.check_output(['gzip','-dc'],input=data)
crc='%08x'%zlib.crc32(data)
changes={name:data,'core/ems.ko':newmod,'core/sha256.txt':newtxt}
for doc in ('boot-identity.json','trial-boot-plan.json'):
 b=(old_dir/doc).read_bytes()
 assert b.count(oldsha.encode())==b.count(b'8a763079')==1
 changes[doc]=b.replace(oldsha.encode(),sha(data).encode()).replace(b'8a763079',crc.encode())
 j=json.loads(changes[doc])
 row=j[name] if name in j else j['load'][-1]
 assert (row['bytes'],row['sha256'],row['crc32'])==(len(data),sha(data),crc)
after={**bootmap,**{k:sha(v) for k,v in changes.items()}}
assert sum(bootmap[k]!=v for k,v in after.items())==5
out=P(tempfile.mkdtemp(prefix='e850-isp-ems-',dir=root))
shutil.copytree(old_dir,out/'candidate')
for n,b in changes.items():
 p=out/'candidate'/n
 assert p.lstat().st_nlink==1 and p.resolve()==p
 p.write_bytes(b)
assert all(sha((out/'candidate'/n).read_bytes())==h for n,h in after.items())
assert all(sha((old_dir/n).read_bytes())==h for n,h in bootmap.items())
manifest=json.dumps(after,sort_keys=True,separators=(',',':')).encode()
with (out/'target.json').open('xb') as f:
 assert f.write(manifest)==len(manifest)
 f.flush();os.fsync(f.fileno())
print('FIT',out.name,len(c.stdout),len(data),sha(data),crc,sha(manifest))
print(json.dumps({k:[len(v),sha(v)] for k,v in changes.items()}))
PY
```

### 현재와 새 EMS 빌드 노트 구분

WSL Ubuntu · SHA256 `2035d7e80cc7b29923551abcbd36833c4ce96a6d124bc51bd10996b4914fdb31`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import hashlib,tempfile,subprocess as sp
old=P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e/candidate/core/ems.ko'
new=P.home()/'.local/share/e850-evidence/e850-isp-ems-frhc5yel/candidate/core/ems.ko'
with tempfile.TemporaryDirectory() as td:
 for p in [old,new]:
  dst=P(td)/'note'
  sp.run([P.home()/'soc-project/toolchains/clang-r450784e/bin/llvm-objcopy','--dump-section','.note.gnu.build-id='+str(dst),p,P(td)/'copy'],check=True)
  print(hashlib.sha256(dst.read_bytes()).hexdigest(),len(dst.read_bytes()))
PY
```

### 보드 tmpfs에만 바뀐 다섯 파일과 서비스 수정본 전송

WSL Ubuntu · SHA256 `843d947b38a026f7a7c28a24bc1b2414e8db5f5a7355e29b9eaefc7ddcd85af4`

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
from pathlib import Path as P
import hashlib,json,os
d=P.home()/'.local/share/e850-evidence/e850-isp-ems-frhc5yel'
h=lambda b:hashlib.sha256(b).hexdigest()
manifest=(d/'target.json').read_bytes()
assert h(manifest)=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596'
after=json.loads(manifest)
assert len(after)==20 and all(h((d/'candidate'/k).read_bytes())==v for k,v in after.items())
inputs={"trial-initramfs.cpio.gz":[2764600,"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3"],"core/ems.ko":[1058344,"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae"],"core/sha256.txt":[402,"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c"],"boot-identity.json":[613,"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826"],"trial-boot-plan.json":[1039,"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7"],"e850-isp.py":[17538,"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992"]}
data=b''
for k,(n,digest) in inputs.items():
 b=(P('tools/desktop/e850-isp.py') if k=='e850-isp.py' else d/'candidate'/k).read_bytes()
 assert len(b)==n and h(b)==digest
 if k.endswith('.py'):compile(b,k,'exec')
 data+=b
digest=h(data)
print('DATA',len(data),digest,flush=True)
import shlex
assert digest=='41bc629146759d19b758e04c918e52fc5757375018b66c950a1391c96963758d'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30; test "$(stat -f -c %T /dev/shm)" = tmpfs; test "$(df -k --output=avail /dev/shm|tail -1)" -gt 65536; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; set -- /sys/class/thermal/thermal_zone[0-9]*; test "$#" = 3;for z;do t=$(cat "$z/temp");test "$t" -ge 5000;test "$t" -ne 10000;test "$t" -lt 76000;test "$(cat "$z/mode")" = enabled;done; umask 077; mkdir /dev/shm/e850-boot-'+digest[:16]+'; cd /dev/shm/e850-boot-'+digest[:16]+'; set -C; cat > payload; test "$(stat -c %u.%a.%h.%s payload)" = 1000.600.1.'+str(len(data))+'; sha256sum payload'
s.run(['sh','-n','-c',cmd],check=True)
if os.sys.argv[1]=='read':
 assert ssh(cmd,data)==(digest+'  payload\n').encode()
 print('TX_VERIFIED')
else:assert os.sys.argv[1]=='dry'
PY
```

### 기존 기동본과 세션·카메라 사용 여부 확인

WSL Ubuntu · SHA256 `fceef8095ea9eb0aaa64695662315943b74c566fe70d313be09cd71fc7b1e8f6`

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
boot='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for p in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py /opt/e850-camera/e850-camera.py /opt/e850-isp/e850-isp.py /sys/module/ems/notes/.note.gnu.build-id /sys/module/fimc_is/notes/.note.gnu.build-id /sys/module/is_cis_ov5647/notes/.note.gnu.build-id;do echo OBS=LIVE:$p:$(sha256sum \"$p\"|cut -c1-64);done;echo OBS=UID:$(id -u e850); echo OBS=HEAD:$(sha256sum /run/e850-platform-startup.kmsg |cut -c1-64)","for p in e850-camera@e850 e850-camera-icon@e850 e850-isp@e850 e850-isp-icon@e850 e850-xfce@e850; do echo OBS=UNIT:$p:$(systemctl show \"$p\" -p ActiveState --value):$(systemctl show \"$p\" -p UnitFileState --value);done;echo OBS=JOB:$(systemctl list-jobs --no-legend |wc -l):$(systemd-inhibit --list --no-legend --no-pager|wc -l);echo OBS=SESSIONS:$(loginctl list-sessions --no-legend --no-pager|wc -l);echo OBS=WHO:$(who|awk '$2!=\"ttyGS0\"{n++}END{print n+0}')","echo OBS=KMSG:$(dmesg --raw|wc -l);echo OBS=CLK:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_usage);echo OBS=ST:$(systemctl is-system-running):$(wc -l </proc/modules):$(cat /sys/block/mmcblk0boot1/force_ro)"]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 17:28 KST 결과

7a8b85b 이후 DVS 중복 3개 170950656 B 회수, 가용 411992 KiB. 부팅 환경과 기본 세 파일·별도 DVS 보존. EMS와 ISP 조합 f0f430e3…를 별도 시험한다. 실물 COM12 14/14, rc 0, 42/40/40°C. e850-platform-obs-c38e1969810a.json SHA256 2e68729090b4d642217ad533531771ffe57b583a532208e3417a6688ca986a73. 비활성 e850-ports-test·e850-opp-test·e850-r3-trial·e850-friday-trial의 dvs/fimc-is.ko 4개는 inode 하나와 SHA256 39381890…을 공유한다. 기존 mtime_ns 순서대로 1797353764611994340, 1797344442771995642, 1796821505439999932, 1796815661431999914. 직접 덮어쓰기 금지. 독립 편집 전 하나씩 다른 임시 경로로 원본을 복사하고 해시·속성 확인 후 경로 교환과 디렉터리 fsync를 한다. 기존 WSL 원본도 별개다. e850-isp-ems-frhc5yel/target.json SHA256 33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596. 기존 20개 중 initramfs·EMS 및 검사표·부팅 JSON 두 개만 변경. 원문 9845760 B e06e219f722778d884cb47281888ae4a5b820a3940f143c4716c856a92ad5752. pigz 2.8 2597002 B → 2764600 B f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3 CRC32 a806498d. EMS 노트 3f9fce80… → da0f0b52…. 전송 대역 3842536 B 41bc629146759d19b758e04c918e52fc5757375018b66c950a1391c96963758d, COM12 건식 4개 최대 809자. 하드웨어 기동 전이다.

### 실제 U-Boot 기록에서 경로·CRC·범위 및 비저장 시험 대역

WSL Ubuntu · SHA256 `66b8e8ef18414d4ab5d95b4c48c7c793a6c024c081db71c98a3d99c22d175132`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'DRY'
from pathlib import Path
import hashlib,re,sys
from pathlib import Path
import sys,runpy,inspect,re,hashlib
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import types
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
g=ns['acm_external_start'].__globals__.copy()
assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','f004e89e')}
lan=inspect.getsource(ns['lan_supply_edit'])
start=lan.index("    verify('regulator-name', 'vmmc')")
end=lan.index("    verify('regulator-name', 'vdd_lan')")
lan=lan[:start]+lan[end:]
assert 'fdt set' not in lan and 'regulator-always-on' in lan
exec(lan,g)
import zlib,json
private=Path.home()/'.local/share/e850-evidence'
package=private/'e850-isp-package-5asrm8e3'
candidate=private/'e850-isp-ems-frhc5yel/candidate/trial-initramfs.cpio.gz'
firm=private/'e850-early-pair-ct54k0_e/candidate/ov5647.dtb'
image=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
def checked_payload(candidate):
 data=candidate.read_bytes()
 assert candidate.resolve()==candidate and len(data)==2764600
 assert hashlib.sha256(data).hexdigest()=='f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3' and zlib.crc32(data)==0xa806498d
 return data
checked_payload(candidate)
assert len(image.read_bytes())==46926148 and zlib.crc32(image.read_bytes())==0x7ab0f2cf
assert hashlib.sha256(firm.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af' and zlib.crc32(firm.read_bytes())==0xa9438ca7
mani=(package/'manifest.json').read_bytes()
assert hashlib.sha256(mani).hexdigest()=='2a0b8c5aa35cf5f71c572a4c2a41bf80b557d2f9df8e5afc3e757bd4577cc2db'
assert json.loads(mani)['target']=='/opt/e850-isp-32dcebb7-dc79716a'
alt='/boot/e850-isp-ems-f0f430e3/'
assert alt=='/boot/e850-isp-ems-f0f430e3/'
def replace_one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
loader=inspect.getsource(ns['i2c_loaded'])
loader=replace_one(loader,'    for addr,name,n,crc in files:',"""    need(pair=='ports' and lan_supply and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'a9438ca7'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'f004e89e')), 'scoped boot inputs')
    files=files[:2]+((0x8c300000,'trial-initramfs.cpio.gz',2764600,'a806498d'),)
    for addr,name,n,crc in files:""")
loader=replace_one(loader,"        text=a.command(fd,f'ext4load", """        if name=='trial-initramfs.cpio.gz':path='"""+alt+"""'+name
        text=a.command(fd,f'ext4load""")
loader=replace_one(loader,"        a.note('LAN9514_RAM_FDT_READBACK_PASS' if lan_supply else 'ITMON_PEER_CRC_AND_FDT_PASS '+pair)\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","        a.note('ISP_MODULES_BOOT_CRC_AND_FDT_PASS')\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'")
exec(loader,g)
assert g['i2c_loaded'].__globals__['lan_supply_edit'] is g['lan_supply_edit']
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
trial=(Path.home()/'.local/share/e850-evidence/e850-fit-boot-oquzep4j/session.log').read_bytes()
assert hashlib.sha256(trial).hexdigest()=='973b5119c84d3f73adab1a81ae2e9a79dca48715231f1d490bfa12a8dd9794a4'
text=trial.decode(errors='replace').replace('\r','')
parts=text.split('[HOST] U-Boot: ')[1:]
first=next(i for i,v in enumerate(parts) if v.startswith('ext4load mmc 0:18 80000000 '))
last=max(i for i,v in enumerate(parts[first:],first) if v.startswith('fdt header\n'))
records=parts[first:last+1]
old='/boot/e850-ov-ready-30f86673/'
active='/boot/e850-r3-tmu-trial/'
assert sum(s.startswith('ext4load') and old in s for s in records)==2
# Remap only the explicit trial file, its count, its CRC range and the active DTB path.
def mapped(s):
 assert 'saveenv' not in s.split('\n')[0]
 if s.startswith('ext4load mmc 0:18 8c300000 '):
  return s.replace(old,alt)
 if s.startswith('crc32 8c300000 '):
  return s.replace('f004e89e','a806498d')
 return s
assert sum(r.count('f004e89e') for r in records)==1
records=[mapped(s) for s in records]
assert 'f004e89e' not in ''.join(records) and sum(r.count('a806498d') for r in records)==1
assert max(len(s.split('\n')[0]) for s in records)<1024
key=re.match(r"setenv r([0-9a-f]{4})0 '",records[6])[1]
from unittest.mock import patch
def replay(rows):
 pending=list(rows)
 def read(fd,line,*args,**kw):
  assert fd is None and 'saveenv' not in line and 'fdt set' not in line
  actual,reply=pending.pop(0).split('\n',1)
  assert actual.replace(old,active)==line,(len(pending),actual.split()[0],line.split()[0])
  assert '\n=> ' in reply
  return reply.replace(old,active).split('\n=> ',1)[0]+'\n=> '
 sim=types.SimpleNamespace(read_env_value=a.read_env_value,command=read,check_crc=a.check_crc,verify_header=a.verify_header,note=lambda _:None)
 with patch.object(integration,'os',types.SimpleNamespace(urandom=lambda n:bytes.fromhex(key) if n==2 else None)):
  out=g['i2c_loaded'](sim,None,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert not pending and out=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
replay(records)
print('RAM_REPLAY',len(records),flush=True)
for crc in ('7ab0f2cf','a9438ca7','a806498d'):
 assert sum(s.count(crc) for s in records)==1
 try:replay([s.replace(crc,'8a763079') for s in records])
 except RuntimeError as ex:assert 'CRC/range mismatch' in str(ex)
 else:raise AssertionError('CRC mismatch')
for a1,b1 in [('2764600 bytes read','2848121 bytes read'),('8c5a2f37','8c5a2f38'),(alt,'/boot/bad-input/')]:
 failrows=[s.replace(a1,b1) for s in records]
 assert failrows!=records
 try:replay(failrows)
 except (RuntimeError,AssertionError):pass
 else:raise AssertionError('incorrect boot source, size or range')
print('REJECT 6/6')
DRY
```

### 실제 20개로 원본 보호와 거부 분기·systemd 링크·재시작 단일 분기 대역

WSL Ubuntu · SHA256 `a3f96ad2862078efc5cc85f64e0a89888d27dd8b5f5dcc43cb3688ec62a8b1ff`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import hashlib,json,os
d=P.home()/'.local/share/e850-evidence/e850-isp-ems-frhc5yel'
h=lambda b:hashlib.sha256(b).hexdigest()
manifest=(d/'target.json').read_bytes()
assert h(manifest)=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596'
after=json.loads(manifest)
assert len(after)==20 and all(h((d/'candidate'/k).read_bytes())==v for k,v in after.items())
inputs={"trial-initramfs.cpio.gz":[2764600,"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3"],"core/ems.ko":[1058344,"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae"],"core/sha256.txt":[402,"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c"],"boot-identity.json":[613,"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826"],"trial-boot-plan.json":[1039,"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7"],"e850-isp.py":[17538,"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992"]}
data=b''
for k,(n,digest) in inputs.items():
 b=(P('tools/desktop/e850-isp.py') if k=='e850-isp.py' else d/'candidate'/k).read_bytes()
 assert len(b)==n and h(b)==digest
 if k.endswith('.py'):compile(b,k,'exec')
 data+=b
digest=h(data)
print('DATA',len(data),digest,flush=True)
from unittest.mock import patch,Mock
import sys,stat,runpy,shutil,tempfile,types,time,json,hashlib,subprocess as sp
code="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-ems-f0f430e3')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\nexpected='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'\noriginal_start='b2bfd29316986539dd0840aa386f8bd5a2deedcd14882d52ad47c0ca2df032f1'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"trial-initramfs.cpio.gz\":[2764600,\"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"boot-identity.json\":[613,\"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826\"],\"trial-boot-plan.json\":[1039,\"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[17538,\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[38448,\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\",\"/opt/e850-hdmi-init/startup.py\":\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef source(blob):\n need(len(blob)==3842536 and sha(blob)=='41bc629146759d19b758e04c918e52fc5757375018b66c950a1391c96963758d','bundle')\n data={}\n for k,(n,h) in {**changes,'e850-isp.py':app['e850-isp.py']}.items():\n  data[k],blob=blob[:n],blob[n:]\n  need(sha(data[k])==h,'input '+k)\n need(not blob,'extra')\n compile(data['e850-isp.py'],'service','exec')\n return data\ndef inputs():\n t=inbox.lstat()\n need(inbox.resolve(strict=True)==inbox and stat.S_ISDIR(t.st_mode) and t.st_uid==1000 and stat.S_IMODE(t.st_mode)==0o700,'input dir')\n p=inbox/'payload';t=p.lstat()\n need(t.st_uid==1000 and stat.S_IMODE(t.st_mode)==0o600,'delivery')\n return source(checked(p,'41bc629146759d19b758e04c918e52fc5757375018b66c950a1391c96963758d',3842536))\ndef stage_boot(data,check):\n dev=active.parent.stat().st_dev\n inventory(active,hashes,dev)\n need(not os.path.lexists(peer),'existing peer')\n need(shutil.disk_usage(active.parent).free>272*1024**2,'boot copy reserve')\n with tempfile.TemporaryDirectory(prefix='.e850-stage-',dir=active.parent) as temp:\n  d=P(temp)/'candidate';d.mkdir()\n  for sub in ('core','dvs'):(d/sub).mkdir()\n  for k,h in target.items():\n   b=data[k] if k in changes else (active/k).read_bytes()\n   need(sha(b)==h,'source '+k)\n   finish_file(d/k,b,0o644)\n   check()\n  for p in (d/'core',d/'dvs',d):p.chmod(0o755);syncdir(p)\n  inventory(d,target,dev)\n  check()\n  need(not os.path.lexists(peer),'peer race')\n  os.rename(d,peer)\n  syncdir(peer.parent)\n inventory(peer,target,dev)\n inventory(active,hashes,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef deploy(data,check):\n no_units()\n orig=approot/'e850-isp.py'\n saved=approot/'e850-isp.py.orig-90f41354'\n need(not os.path.lexists(saved),'existing backup')\n stage=approot/'.e850-isp-ac358ea4'\n need(not os.path.lexists(stage),'stale staging')\n prior=pin(orig,[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"])\n finish_file(saved,prior,0o600)\n finish_file(stage,data['e850-isp.py'],0o600)\n syncdir(approot)\n check()\n need(orig.read_bytes()==prior and pin(stage,app['e850-isp.py'])==data['e850-isp.py'],'version')\n os.replace(stage,orig);syncdir(approot)\n appbase(True)\n q=s.run(['/usr/bin/python3','-IB',str(orig),'--compatible'],timeout=8,capture_output=True)\n need(q.returncode==1 and not q.stdout and not q.stderr,'unexpected previous profile')\n for n in units:\n  src=pin(approot/n,app[n])\n  finish_file(servicepath(n),src,0o644)\n syncdir(system)\n q=s.run(['systemd-analyze','verify','--man=no',*[str(servicepath(k)) for k in units]],timeout=10,capture_output=True)\n report('STAGE_UNIT_VERIFY '+str(q.returncode)+' '+str(len(q.stdout))+' '+str(len(q.stderr)))\n if q.stdout or q.stderr:\n  with (P(__file__).parent/'unit-check.log').open('xb') as log:log.write(q.stdout+q.stderr)\n need(q.returncode==0,'systemd verify')\n check()\n s.run(['systemctl','enable',*instances],timeout=18,check=True)\n checkunits()\n for n in instances:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')=='inactive','started before boot')\n syncdir(system)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n if is_trial:\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\n need(cmd('systemctl','is-system-running')=='running','system')\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1] in ('check','restart') and sys.argv[2]==expected,'args')\n first=sys.argv[1]=='check'\n diskroot()\n dev=P('/').stat().st_dev\n updated={**before,'/opt/e850-isp/e850-isp.py':app['e850-isp.py'][1]}\n live(before if first else updated)\n inventory(active,hashes,dev)\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596','map')\n ops=load_platform(False)\n appbase(not first)\n cam=module(oldapp/'e850-camera.py')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n stable(cam,False)\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n mon=cam.Monitor(fd)\n mon.attach()\n def check():safe();mon.drain(False)\n def idle():stable(cam,False)\n def drain():mon.drain(False)\n check()\n if first:\n  no_units()\n  owned(system)\n  data=inputs()\n  check()\n  stage_boot(data,check)\n  report('STAGE_NEW_BOOT '+str(mon.last))\n  deploy(data,check)\n  report('STAGE_UPDATED_SERVICE')\n checkunits()\n live(updated)\n appbase(True)\n need(not module(approot/'e850-isp.py').cam.compatible(),'wrong active profile')\n for n in instances:need(cmd('systemctl','show',n,'-p','ActiveState','--value')=='inactive','early trial')\n for dest,rows in ((active,hashes),(peer,target)):inventory(dest,rows,dev)\n diskroot()\n for _ in range(3):\n  print('Temperature',ops['temps'](),flush=True);time.sleep(1)\n idle();ops['state'](False);drain()\n os.sync()\n def io():\n  x=read('/sys/class/block/mmcblk0/stat').split();return (int(x[6]),int(x[8]))\n for _ in range(8):\n  x=io();time.sleep(.6)\n  if x==io() and not x[1]:break\n else:raise RuntimeError('write activity')\n drain();ops['state'](False)\n need(time.monotonic()<limit and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','deadline')\n idle();check()\n need(time.monotonic()<limit,'deadline')\n if sys.argv[1]=='check':\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return\n report('ORDERLY_REBOOT_REQUEST '+str(mon.last))\n s.run(['systemctl','reboot'],check=True,timeout=10)\nif __name__=='__main__':\n try:checked_boot(float(sys.argv[3]))\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
assert hashlib.sha256(code.encode()).hexdigest()=='72e9c63f11861e715fb381dc413d9c31bc7f169cfc5fc7e251476a2faf47b62f'
g={'__name__':'test'}
exec(compile(code,'boot','exec'),g)
assert g['target']==after and g['expected']=='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'
tmp=g['source'](data)
assert set(tmp)==set(inputs) and len(tmp)==6
def reject(fn):
 try:fn()
 except (AssertionError,RuntimeError,ValueError,OSError):return
 raise AssertionError('negative case')
for bad in [data[:-1],data+b'!',data[:120]+bytes([data[120]^1])+data[121:]]:reject(lambda:g['source'](bad))
with tempfile.TemporaryDirectory() as td:
 root=P(td);active=root/'orig';peer=root/'test'
 shutil.copytree(P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e/candidate',active)
 for p in [active,*active.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)
 ls=P.lstat
 def fake(self):
  a=ls(self)
  if self==root or root in self.parents:
   return types.SimpleNamespace(st_mode=a.st_mode,st_nlink=a.st_nlink,st_uid=0,st_gid=0,st_dev=a.st_dev,st_size=a.st_size)
  return a
 def nope():raise RuntimeError('thermal')
 with patch.object(P,'lstat',fake),patch.dict(g,active=active,peer=peer):
  reject(lambda:g['stage_boot'](tmp,nope))
  assert not peer.exists()
  reject(lambda:g['stage_boot']({**tmp,'core/ems.ko':b'bad'},lambda:None))
  assert not peer.exists()
  g['stage_boot'](tmp,lambda:None)
  assert {k:h((peer/k).read_bytes()) for k in after}==after
  reject(lambda:g['stage_boot'](tmp,lambda:None))
  link=peer/'bad'
  link.symlink_to(active)
  reject(lambda:g['inventory'](peer,after,root.stat().st_dev))
  link.unlink()
  assert all(h((active/n).read_bytes())==v for n,v in g['hashes'].items())
 print('PASS_INPUT_AND_STAGE 20 5 7')
 system=root/'etc/systemd/system';system.mkdir(parents=True)
 for n in g['units']:
  (system/n).write_bytes((P('tools/desktop')/n).read_bytes())
 sp.run(['systemctl','--root='+td,'enable',*g['instances']],check=True,capture_output=True)
 for inst,folder in zip(g['instances'],('multi-user.target','e850-xfce@e850.service')):
  p=system/(folder+'.wants')/inst
  assert p.is_symlink() and os.readlink(p).endswith(inst.replace('@e850.','@.')),(inst,os.readlink(p))
 print('PASS_ENABLE',len(g['instances']))
class Cam:
 class Monitor:
  last=2020;peak=45000
  def __init__(self,fd):assert fd==38
  def attach(self):pass
  def drain(self,*a):pass
 cam=types.SimpleNamespace(compatible=lambda:False)
def exercise(action,err=None):
 events=[]
 def fn(n,v=None):
  def record(*args,**kw):
   events.append(n)
   if n==err:raise RuntimeError(n)
   return v
  return record
 def shell(*args):
  if args[0]=='systemctl' and args[1]=='show':return 'inactive'
  raise AssertionError
 state={'state':fn('state'),'temps':fn('temps',[45000]*3)}
 params={n:fn(n) for n in ['live','diskroot','inventory','appbase','ident','owned','stable','safe','no_units','stage_boot','checkunits','deploy']}
 params.update(module=lambda *x:Cam,load_platform=fn('platform',state),cmd=shell,inputs=fn('blob',tmp),s=types.SimpleNamespace(run=fn('restart')),report=fn('report'),read=lambda name:'0 0 0 0 0 0 0 0 0' if name.endswith('/stat') else '0')
 with patch.dict(g,params),patch.object(sys,'argv',['check.py',action,g['expected'],'200']),patch.object(os,'getppid',return_value=1),patch.object(os,'geteuid',return_value=0),patch.object(os,'uname',return_value=types.SimpleNamespace(machine='aarch64')),patch.object(os,'open',return_value=38),patch.object(os,'sync'),patch.object(time,'sleep'),patch.object(time,'monotonic',return_value=500 if err=='deadline' else 10):
  if err or action=='wrong':
   reject(lambda:g['checked_boot'](200))
   assert 'restart' not in events
  else:
   g['checked_boot'](200)
   assert events.count('restart')==int(action=='restart') and events.count('deploy')==int(action=='check')
for k in ['check','restart','wrong']:exercise(k)
for k in ['platform','safe','inventory','stable','state','temps','deadline','live','checkunits','appbase']:exercise('restart',k)
print('BOOT_BRANCH_OK check/restart/reject 11')
PY
```

### 기존 기본 부팅 폴더 변경 없이 후보 폴더와 비활성 서비스 설치 및 점검

WSL Ubuntu · SHA256 `c0d091552b1d3033c78e51612a8c474058b0071d58d2cd8426439802d27d01bd`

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
boot='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
from pathlib import Path as P
def digest(b):return hashlib.sha256(b).hexdigest()
pr="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-ems-f0f430e3')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\nexpected='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'\noriginal_start='b2bfd29316986539dd0840aa386f8bd5a2deedcd14882d52ad47c0ca2df032f1'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"trial-initramfs.cpio.gz\":[2764600,\"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"boot-identity.json\":[613,\"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826\"],\"trial-boot-plan.json\":[1039,\"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[17538,\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[38448,\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\",\"/opt/e850-hdmi-init/startup.py\":\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef source(blob):\n need(len(blob)==3842536 and sha(blob)=='41bc629146759d19b758e04c918e52fc5757375018b66c950a1391c96963758d','bundle')\n data={}\n for k,(n,h) in {**changes,'e850-isp.py':app['e850-isp.py']}.items():\n  data[k],blob=blob[:n],blob[n:]\n  need(sha(data[k])==h,'input '+k)\n need(not blob,'extra')\n compile(data['e850-isp.py'],'service','exec')\n return data\ndef inputs():\n t=inbox.lstat()\n need(inbox.resolve(strict=True)==inbox and stat.S_ISDIR(t.st_mode) and t.st_uid==1000 and stat.S_IMODE(t.st_mode)==0o700,'input dir')\n p=inbox/'payload';t=p.lstat()\n need(t.st_uid==1000 and stat.S_IMODE(t.st_mode)==0o600,'delivery')\n return source(checked(p,'41bc629146759d19b758e04c918e52fc5757375018b66c950a1391c96963758d',3842536))\ndef stage_boot(data,check):\n dev=active.parent.stat().st_dev\n inventory(active,hashes,dev)\n need(not os.path.lexists(peer),'existing peer')\n need(shutil.disk_usage(active.parent).free>272*1024**2,'boot copy reserve')\n with tempfile.TemporaryDirectory(prefix='.e850-stage-',dir=active.parent) as temp:\n  d=P(temp)/'candidate';d.mkdir()\n  for sub in ('core','dvs'):(d/sub).mkdir()\n  for k,h in target.items():\n   b=data[k] if k in changes else (active/k).read_bytes()\n   need(sha(b)==h,'source '+k)\n   finish_file(d/k,b,0o644)\n   check()\n  for p in (d/'core',d/'dvs',d):p.chmod(0o755);syncdir(p)\n  inventory(d,target,dev)\n  check()\n  need(not os.path.lexists(peer),'peer race')\n  os.rename(d,peer)\n  syncdir(peer.parent)\n inventory(peer,target,dev)\n inventory(active,hashes,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef deploy(data,check):\n no_units()\n orig=approot/'e850-isp.py'\n saved=approot/'e850-isp.py.orig-90f41354'\n need(not os.path.lexists(saved),'existing backup')\n stage=approot/'.e850-isp-ac358ea4'\n need(not os.path.lexists(stage),'stale staging')\n prior=pin(orig,[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"])\n finish_file(saved,prior,0o600)\n finish_file(stage,data['e850-isp.py'],0o600)\n syncdir(approot)\n check()\n need(orig.read_bytes()==prior and pin(stage,app['e850-isp.py'])==data['e850-isp.py'],'version')\n os.replace(stage,orig);syncdir(approot)\n appbase(True)\n q=s.run(['/usr/bin/python3','-IB',str(orig),'--compatible'],timeout=8,capture_output=True)\n need(q.returncode==1 and not q.stdout and not q.stderr,'unexpected previous profile')\n for n in units:\n  src=pin(approot/n,app[n])\n  finish_file(servicepath(n),src,0o644)\n syncdir(system)\n q=s.run(['systemd-analyze','verify','--man=no',*[str(servicepath(k)) for k in units]],timeout=10,capture_output=True)\n report('STAGE_UNIT_VERIFY '+str(q.returncode)+' '+str(len(q.stdout))+' '+str(len(q.stderr)))\n if q.stdout or q.stderr:\n  with (P(__file__).parent/'unit-check.log').open('xb') as log:log.write(q.stdout+q.stderr)\n need(q.returncode==0,'systemd verify')\n check()\n s.run(['systemctl','enable',*instances],timeout=18,check=True)\n checkunits()\n for n in instances:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')=='inactive','started before boot')\n syncdir(system)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n if is_trial:\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\n need(cmd('systemctl','is-system-running')=='running','system')\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1] in ('check','restart') and sys.argv[2]==expected,'args')\n first=sys.argv[1]=='check'\n diskroot()\n dev=P('/').stat().st_dev\n updated={**before,'/opt/e850-isp/e850-isp.py':app['e850-isp.py'][1]}\n live(before if first else updated)\n inventory(active,hashes,dev)\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596','map')\n ops=load_platform(False)\n appbase(not first)\n cam=module(oldapp/'e850-camera.py')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n stable(cam,False)\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n mon=cam.Monitor(fd)\n mon.attach()\n def check():safe();mon.drain(False)\n def idle():stable(cam,False)\n def drain():mon.drain(False)\n check()\n if first:\n  no_units()\n  owned(system)\n  data=inputs()\n  check()\n  stage_boot(data,check)\n  report('STAGE_NEW_BOOT '+str(mon.last))\n  deploy(data,check)\n  report('STAGE_UPDATED_SERVICE')\n checkunits()\n live(updated)\n appbase(True)\n need(not module(approot/'e850-isp.py').cam.compatible(),'wrong active profile')\n for n in instances:need(cmd('systemctl','show',n,'-p','ActiveState','--value')=='inactive','early trial')\n for dest,rows in ((active,hashes),(peer,target)):inventory(dest,rows,dev)\n diskroot()\n for _ in range(3):\n  print('Temperature',ops['temps'](),flush=True);time.sleep(1)\n idle();ops['state'](False);drain()\n os.sync()\n def io():\n  x=read('/sys/class/block/mmcblk0/stat').split();return (int(x[6]),int(x[8]))\n for _ in range(8):\n  x=io();time.sleep(.6)\n  if x==io() and not x[1]:break\n else:raise RuntimeError('write activity')\n drain();ops['state'](False)\n need(time.monotonic()<limit and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','deadline')\n idle();check()\n need(time.monotonic()<limit,'deadline')\n if sys.argv[1]=='check':\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return\n report('ORDERLY_REBOOT_REQUEST '+str(mon.last))\n s.run(['systemctl','reboot'],check=True,timeout=10)\nif __name__=='__main__':\n try:checked_boot(float(sys.argv[3]))\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
assert pr.count("s.run(['systemctl','reboot']")==1 and pr.index("if sys.argv[1]=='check'")<pr.index("s.run(['systemctl','reboot']")
assert not any(x in pr for x in ("'systemctl','poweroff'",'--activate','saveenv','rmmod','insmod'))
compile(pr,'pair-boot','exec')
print('TARGET',len(pr),digest(pr.encode()))
import gzip,base64
raw=pr.encode()
assert digest(raw)=='72e9c63f11861e715fb381dc413d9c31bc7f169cfc5fc7e251476a2faf47b62f'
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(packed))==raw
src='/run/e850-check-'+token+'/check.py'
job='e850-isp-check-'+token
extra=['umask 077; mkdir -m 700 '+str(P(src).parent)]
extra.extend(f"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64" for i in range(0,len(packed),490))
extra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test "$(sha256sum {src}|cut -c1-64)" = {digest(raw)} && systemd-run --unit={job} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} check {boot} $(($(cut -d. -f1 /proc/uptime)+100))')
extra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*6)
extra.append("journalctl -b -u "+job+" -o cat --no-pager|grep -E '^STAGE_|^ARCHIVED_FAILURES|^TRIAL_STOP|^Temperature|^PREBOOT_CHECK|^RuntimeError|^AssertionError'|tail -10|cut -c1-182|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show "+job+" -p ExecMainStatus --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')")
print('CHECK_ONLY',token)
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
assert any(t.startswith('JOB:PREBOOT_CHECK_OK_') for t in res['details'])
PY
```

### 17:33 KST 결과

d2e57af 후 후보 입력 RAM 전송 일치, 실물 기존 RAW 활성과 보존용 커널·문서 대조. 다음은 별도 경로 배치와 유휴 확인이다. 현재 후보로 기동하지 않았다. e850-platform-obs-6a403ea152aa.json SHA256 e7786ef3dac1189eb36d5b189467b73eed2cc62d8bd622939b77193beacd649e. 4/4, 42/41/40°C, 77개, jobs·inhibitors·비관리 로그인·카메라 사용 0. 3842536 B tmpfs SHA256 41bc629146759d19b758e04c918e52fc5757375018b66c950a1391c96963758d. 기본 ems 노트 3f9fce80…, fimc_is a853f7f2…, CIS 140593b7…. 기존 UART 65개 재생과 CRC·범위·경로 오류 거부 6/6. 호스트의 실물 목록 대역 20개·변경 5개, 음성 7건, systemctl --root 두 링크와 분기 check·restart 및 거부 11건 확인. R224. 배치 원문 20318 B 72e9c63f11861e715fb381dc413d9c31bc7f169cfc5fc7e251476a2faf47b62f. COM12 건식 34개 최대 912자. 실행되는 check 분기는 별도 경로와 기존 미구동 ISP 앱의 사본, 변경한 앱·두 unit만 배치하고 현행 RAW·커널과 활성 부팅 디렉터리는 유지한다.

### 원본을 유지하는 FTDI 단발 시험 부팅과 재시작 직전 재검사

WSL Ubuntu · SHA256 `ff462b6be5cef443ada485f26bcddb4c3b3fe700ed24c9ce81fc6de150a098b8`

```bash
set -eu
umask 077
python3 -I - <<'OUTER'
from pathlib import Path
import subprocess as sp,sys,re,time
body=r'''from pathlib import Path
import hashlib,re,sys
from pathlib import Path
import sys,runpy,inspect,re,hashlib
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import types
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
g=ns['acm_external_start'].__globals__.copy()
assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','f004e89e')}
lan=inspect.getsource(ns['lan_supply_edit'])
start=lan.index("    verify('regulator-name', 'vmmc')")
end=lan.index("    verify('regulator-name', 'vdd_lan')")
lan=lan[:start]+lan[end:]
assert 'fdt set' not in lan and 'regulator-always-on' in lan
exec(lan,g)
import zlib,json
private=Path.home()/'.local/share/e850-evidence'
package=private/'e850-isp-package-5asrm8e3'
candidate=private/'e850-isp-ems-frhc5yel/candidate/trial-initramfs.cpio.gz'
firm=private/'e850-early-pair-ct54k0_e/candidate/ov5647.dtb'
image=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image'
def checked_payload(candidate):
 data=candidate.read_bytes()
 assert candidate.resolve()==candidate and len(data)==2764600
 assert hashlib.sha256(data).hexdigest()=='f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3' and zlib.crc32(data)==0xa806498d
 return data
checked_payload(candidate)
assert len(image.read_bytes())==46926148 and zlib.crc32(image.read_bytes())==0x7ab0f2cf
assert hashlib.sha256(firm.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af' and zlib.crc32(firm.read_bytes())==0xa9438ca7
mani=(package/'manifest.json').read_bytes()
assert hashlib.sha256(mani).hexdigest()=='2a0b8c5aa35cf5f71c572a4c2a41bf80b557d2f9df8e5afc3e757bd4577cc2db'
assert json.loads(mani)['target']=='/opt/e850-isp-32dcebb7-dc79716a'
alt='/boot/e850-isp-ems-f0f430e3/'
assert alt=='/boot/e850-isp-ems-f0f430e3/'
def replace_one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
loader=inspect.getsource(ns['i2c_loaded'])
loader=replace_one(loader,'    for addr,name,n,crc in files:',"""    need(pair=='ports' and lan_supply and not itmon and files[1:]==((0x8c000000,'ov5647.dtb',161412,'a9438ca7'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'f004e89e')), 'scoped boot inputs')
    files=files[:2]+((0x8c300000,'trial-initramfs.cpio.gz',2764600,'a806498d'),)
    for addr,name,n,crc in files:""")
loader=replace_one(loader,"        text=a.command(fd,f'ext4load", """        if name=='trial-initramfs.cpio.gz':path='"""+alt+"""'+name
        text=a.command(fd,f'ext4load""")
loader=replace_one(loader,"        a.note('LAN9514_RAM_FDT_READBACK_PASS' if lan_supply else 'ITMON_PEER_CRC_AND_FDT_PASS '+pair)\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'","        a.note('ISP_MODULES_BOOT_CRC_AND_FDT_PASS')\n        return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'")
exec(loader,g)
assert g['i2c_loaded'].__globals__['lan_supply_edit'] is g['lan_supply_edit']
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
import tempfile,contextlib,os,zipfile,subprocess as sp,time
from unittest.mock import patch
entry=ns['acm_external_start']
base_image=private/'e850-early-ov-edrqir5b/trial-initramfs.cpio.gz'
assert hashlib.sha256(base_image.read_bytes()).hexdigest()=='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
assert zlib.crc32(base_image.read_bytes())==0x8a763079
g['acm_payload']=checked_payload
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
ps=Path('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=sp.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-isp-once-'))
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
assert entry.__globals__['acm_payload'] is checked_payload and g['i2c_loaded'].__globals__ is g
assert 'saveenv' not in loader and 'fdt set' not in lan
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30; test -d /boot/e850-isp-ems-f0f430e3; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+64
 signal('FTDI_READY '+str(limit))
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['i2c_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert cmd=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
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
  job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nextra=[f'test \"$(sha256sum /run/e850-check-71ab92b9817a/check.py|cut -c1-64)\" = 72e9c63f11861e715fb381dc413d9c31bc7f169cfc5fc7e251476a2faf47b62f && systemd-run --unit=e850-isp-once-07d9c623 --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I -B /run/e850-check-71ab92b9817a/check.py restart {boot} {limit}']\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\ntry:\n rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nexcept subprocess.TimeoutExpired as exc:\n rc,count=124,len(lines)\n stdout=(exc.stdout or b'').rpartition(b'\\n')[0]+b'\\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\\n'\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
  job=job.replace('extra=[f', 'limit='+str(limit)+'\nextra=[f')
  assert proc.poll() is None and 0<limit<10**8
  result=sp.run(['bash','-c',job],timeout=45)
  print('CONTROL',result.returncode,flush=True)
sys.exit(proc.wait())
OUTER
```

### 17:36 KST 결과

38c8379의 별도 후보 배치와 서비스 검증이 실보드에서 성공했다. 기본 부팅은 원본 그대로다. 다음은 FTDI로 한 번만 후보를 선택하고 새 EMS, 카메라 서비스, GUI를 확인한다. 07d9c623에서 두 서비스 파일 검증·등록, /opt/e850-isp/e850-isp.py 수정본 교체와 복구본 보관, 별도 /boot/e850-isp-ems-f0f430e3의 20개 파일 검사를 통과했다. PREBOOT_CHECK_OK에서 47°C, 남은 공간 400604 KiB. e850-platform-obs-71ab92b9817a.json SHA256 9fbe0033110a9cfa735440eec24a2d8f1a8212dbb61496399c3e997b54fe6649. UART 실행기는 기존 재생 시험에 쓴 본체에 실제 RAM 검사기 경로와 SHA를 결합해 bash와 내외부 Python 구문, ACM 한 줄 727 B를 검증했다. 실제 시험 부팅은 아직 실행 전이다. FTDI 수신과 원본 보존을 확인한 후 정상 재시작한다. U-Boot에서 크기·CRC·DT 불일치, 보드 이상 시 멈추며 저장 환경은 변경하지 않는다.

### FTDI 제어기 전용 결과 크기와 해시 확인

WSL Ubuntu · SHA256 `13bfd46641ebc40d164077682b5c3be4bce3f18f260db2a512feac5bf51c2508`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/python3 -I - "$HOME/.local/share/e850-evidence/e850-isp-once-3yv_c6xn" <<'PY'
import sys,pathlib,hashlib
p=pathlib.Path(sys.argv[1])
assert p.resolve()==p and p.is_dir() and p.stat().st_uid==0
for q in sorted(p.iterdir()):
 if q.is_file() and not q.is_symlink() and q.stat().st_size<16777216:
  print(q.name,q.stat().st_size,hashlib.sha256(q.read_bytes()).hexdigest())
PY
```

### 새 부팅과 모듈 식별자, 원격 경로 및 아이콘 확인

WSL Ubuntu · SHA256 `701d786b7cd37d49c4dad6a70d208965f0af4fd0f8d59ade0616a5174e92693c`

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
boot='07d9c623aa2b15e375be5b94f7ae2c04b3ab0ceeb0a8327cbd5dda4f62db3d30'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64);echo OBS=STARTSHA:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64);echo OBS=SYSTEM:$(systemctl is-system-running || true):$(wc -l </proc/modules):$(cut -d. -f1 /proc/uptime);echo OBS=P24:$(cat /sys/fs/ext4/mmcblk0p24/errors_count):$(df -k /boot|tail -1|awk '{print $4}');echo OBS=EXT4:$(dmesg|grep -ci 'EXT4-fs.*recovery complete'||true)","for p in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py /opt/e850-camera/e850-camera.py /opt/e850-isp/e850-isp.py /sys/module/ems/notes/.note.gnu.build-id /sys/module/fimc_is/notes/.note.gnu.build-id /sys/module/is_cis_ov5647/notes/.note.gnu.build-id; do echo OBS=ID:$p:$(sha256sum \"$p\"|cut -c1-64);done","for p in e850-isp@e850 e850-isp-icon@e850 e850-camera@e850 e850-camera-icon@e850 e850-wifi e850-access e850-xfce@e850 e850-platform e850-poweroff.socket;do echo OBS=UNIT:$p:$(systemctl show \"$p\" -p ActiveState -p SubState -p Result --value|tr '\\n' ',');done","for p in 14410000.is_sensor1 14430000.exynos_is;do d=/sys/bus/platform/devices/$p;echo OBS=CAM:$p:$(cat $d/power/runtime_status):$(cat $d/power/runtime_usage);done;echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=CAMERA:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=HEAP:$(stat -c %a.%u.%g /dev/dma_heap/system-uncached);echo OBS=START:$(wc -c </run/e850-platform-startup.kmsg);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)","echo OBS=OV:$(dmesg|grep -ic 'single OV5647 front module'||true);echo OBS=CAL_SKIP:$(dmesg|grep -ic 'not used EEPROM/OTP cal'||true);echo OBS=CAL_FAIL:$(dmesg|grep -icE '(EEPROM|OTP|load_cal|apply_tune_set).*(fail|crc err)'||true);echo OBS=ISP_REQ:$(dmesg|grep -icE 'setfile_ov5647.bin|is_lib.bin|is_rta.bin'||true);echo OBS=DEFER:$(wc -l </sys/kernel/debug/devices_deferred);echo OBS=UART:$(cat /sys/class/tty/console/active|tr ' ' '_');echo OBS=KMSG:$(test -r /dev/kmsg && echo readable || echo unavailable)","p=/run/e850-desktop-e850/workspace/Desktop;for n in OV5647.desktop OV5647-ISP.desktop PowerOff.desktop;do echo OBS=ICON:$n:$(test -x \"$p/$n\" && echo yes || echo no);done;echo OBS=FWDIR:$(cat /sys/module/firmware_class/parameters/path);echo OBS=LISTENER:$(find /run/e850-camera -type s 2>/dev/null|wc -l)"]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
r=$?
powershell.exe -NoProfile -NonInteractive -Command '
$ErrorActionPreference="Stop"
$ssh = @(Get-Process -Name ssh -ErrorAction SilentlyContinue)
$vnc = @(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
"SSH "+$ssh.Count+" VIEWER "+$vnc.Count
$tcp = @(Get-NetTCPConnection -ErrorAction Stop)
"SSH_UP "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.RemotePort -eq 2222 -and $_.State -eq "Established"}).Count
"TUNNEL "+@($tcp|Where-Object {$ssh.Id -contains $_.OwningProcess -and $_.LocalAddress -eq "127.0.0.1" -and $_.LocalPort -eq 15990 -and $_.State -eq "Listen"}).Count
"VIEW "+@($tcp|Where-Object {$vnc.Id -contains $_.OwningProcess -and $_.RemoteAddress -eq "127.0.0.1" -and $_.RemotePort -eq 15990 -and $_.State -eq "Established"}).Count
'
exit "$r"
```

### 17:38 KST 결과

af513c1의 FTDI 단발 부팅에서 원본 확인, 정상 재부팅, 새 프롬프트, 커널·initramfs·DT CRC와 Linux ACM 순서를 모두 확인했다. 다음은 실보드 서비스와 새 모듈의 식별자 확인이다. U-Boot 저장 설정 변경 없음. FTDI_READY 1773, CONTROL 0, THREE_CRC_FDT_OK, KERNEL_ACM_ORDER_OK 후 종료 0. 제어 기록 e850-platform-obs-c54a9f0f3353.json SHA256 2be539eef73276a2910d32144f9333ac4afa0a6735fd6c6ab30d425592d9ffb2. 비공개 e850-isp-once-3yv_c6xn 안의 progress.log 4368 B SHA256 7faeb490d56ebce60f070fa699ef5444463fcf9abccbf013e0a0215b80ea4ecd, session.log 150632 B SHA256 ad70fe91253b6e485f2d64a516c468172e712054f1a79f82734ed563bc1f135d. 새 부팅 관측은 기존 07d9c623 거부 조건 및 UID·UDC·온도 게이트, ACM 7개 명령 최대 863 B, bash 구문을 확인했다. 이 시점에서는 서비스와 상시 부팅은 미판정이다.

### 기존 X11 결과와 동작 중단 조건 10개 재생

WSL Ubuntu · SHA256 `7f469eeb07dbc3e091918373a8ada934fc559f7932c477d9849307fa4a52d064`

```bash
python3 -IB - <<'PY'
from unittest.mock import patch
from types import SimpleNamespace as N
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,ast,hashlib,io
src="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-ems-f0f430e3')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\nexpected='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\noriginal_start='b1be712091e7a6ff8237f91dda5ed87c7408bab057375ea88f71f818dc2d3a7c'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"trial-initramfs.cpio.gz\":[2764600,\"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"boot-identity.json\":[613,\"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826\"],\"trial-boot-plan.json\":[1039,\"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[17538,\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[38448,\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\",\"/opt/e850-hdmi-init/startup.py\":\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n if is_trial:\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\n need(cmd('systemctl','is-system-running')=='running','system')\n\ndef validate(trial_default=False):\n diskroot()\n live(after)\n ops=load_platform(True)\n checkunits()\n appbase(True)\n prod=module(approot/'e850-isp.py')\n stable(prod.cam,True)\n prod.inputs()\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n dev=P('/').stat().st_dev\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596','map')\n inventory(active,target if trial_default else hashes,dev)\n inventory(peer,hashes if trial_default else target,dev)\n mapping=prod.routes()\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\n prod.idle_routes(mapping)\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\n for root in (prod.cam.HOME,prod.ISP_HOME):\n  st=(root/'preview.sock').lstat()\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\n return prod,ops\ndef service():\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\n data=dict(l.split('=',1) for l in info.splitlines())\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\n return data['InvocationID']\nimport signal,subprocess as sp\nclientcode=\"from pathlib import Path as P\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\ndef ready():\\n start=time.monotonic()\\n while True:\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\n  if all(p.exists() for p in paths):\\n   for p in paths:\\n    st=p.lstat()\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\n   return\\n  assert time.monotonic()-start<6\\n  time.sleep(.05)\\ndef launch(app,name,h,flag,code,limit):\\n ready()\\n p=P('/opt/e850-'+app)\\n icon=P(os.environ['HOME'])/'Desktop'/name\\n st=icon.lstat()\\n assert stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o700\\n b=icon.read_bytes()\\n assert b==(p/name).read_bytes()\\n assert hashlib.sha256(b).hexdigest()==h\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\n args=shlex.split(line)\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\n assert job.returncode==0\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\nmissed={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ninit=tk.Tk.__init__\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw)\\\\n self.after(10000,self.quit)\\\\ntk.Tk.__init__=safe\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n==1:\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n  window.after(4000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\n if n in (4,24,48):\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\n  window.winfo_pointerxy()\\\\n  b=pixels(panel)\\\\n  samples[n]=b\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\nsys.argv=sys.argv[2:]\\\\ntry:\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\n except SystemExit as e:assert e.code==0\\\\nfinally:\\\\n for n,b in missed.items():\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\nassert len(frames)>=35 and 3_650_000_000<=frames[-1]-frames[0]<6_000_000_000\\\\nassert len(samples)==len(set(samples.values()))==3\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\",15)\\nready()\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\"from pathlib import Path as P\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\nsys.argv=sys.argv[2:]\\\\ntimes=[]\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\ndef notice(self,*a,**kw):\\\\n result=show(self,*a,**kw)\\\\n if kw.get('image'):\\\\n  times.append(time.monotonic_ns())\\\\n  if len(times)==1:\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n   w=self.master\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\n return result\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\nexcept SystemExit as e:assert e.code==0\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\",14)\\nready()\\nprint('CLIENT_RETURNED',flush=True)\"\ndef client(nonce):\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1]=='check' and sys.argv[2]==expected,'args')\n root=P(__file__).parent\n owned(root)\n nonce=root.name[-12:]\n need(re.fullmatch('[a-f0-9]{12}',nonce) and root==P('/run/e850-check-'+nonce),'location')\n prod,ops=validate()\n before=service()\n need(sha(clientcode.encode())=='12c29d2f7fa038228c91cedc4306fa0e5378eba17ff3ab334c98ee5a8e0fe89e','client hash')\n def messages():\n  return s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\n prior=messages()\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'listener history')\n with contextlib.ExitStack() as stack:\n  log=stack.enter_context((root/'continuity.kmsg').open('xb',buffering=0))\n  class Watch(prod.Monitor):\n   def inspect(self,record,collect):\n    need(log.write(record)==len(record),'evidence')\n    super().inspect(record,collect)\n  mon=Watch(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\n  mon.attach()\n  initial=mon.last\n  report('STAGE_READY '+str(initial))\n  need(time.monotonic()+40<limit,'deadline')\n  safe()\n  child=client(nonce)\n  try:\n   while child.poll() is None:\n    mon.drain(False)\n    need(time.monotonic()+10<limit,'viewer time')\n    time.sleep(.04)\n   out,_=child.communicate(timeout=2)\n  finally:\n   if child.poll() is None:\n    os.killpg(child.pid,signal.SIGTERM)\n    child.wait(timeout=4)\n  (root/'display.txt').write_bytes(out)\n  for row in out.splitlines():\n   if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',row):report('STAGE_'+row.decode())\n  mon.drain(False)\n  lines=messages()\n  (root/'service.txt').write_bytes(lines)\n  need(lines.startswith(prior) and b'Traceback' not in lines,'service journal')\n  rows=lines[len(prior):].splitlines()\n  for row in rows:\n   if re.fullmatch(rb'(?:ISP_RELEASED|RELEASED|CAM_REQUEST|CAM_RELEASE|CAMERA_READY) [0-9., \\[\\]]+',row):report('STAGE_'+row.decode())\n  need(child.returncode==0 and b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'viewer')\n  need([r.split()[0] for r in rows if r.startswith((b'ISP_RELEASED ',b'RELEASED ',b'CAMERA_READY '))]==[b'ISP_RELEASED',b'CAMERA_READY',b'RELEASED',b'CAMERA_READY'],'sessions')\n  need(service()==before,'changed owner')\n  validate()\n  mon.drain(False)\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak)+' '+sha((root/'continuity.kmsg').read_bytes()))\nif __name__=='__main__':\n try:checked_boot(float(sys.argv[3]))\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
g={'__name__':'fixture'}
exec(compile(src,'bootcheck','exec'),g)
client=g['clientcode']
assert hashlib.sha256(client.encode()).hexdigest()=='12c29d2f7fa038228c91cedc4306fa0e5378eba17ff3ab334c98ee5a8e0fe89e'
scripts=[ast.literal_eval(n.args[4]) for n in ast.walk(ast.parse(client)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='launch']
assert len(scripts)==2 and 'window.after(4000,' in scripts[0] and 'w.after(3000,' in scripts[1]
for x in scripts:compile(x,'window','exec')
previous=Path.home()/'.local/share/e850-evidence/e850-isp-observation-k45r0glt'
out=(previous/'client.txt').read_bytes()
assert b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out
def case(err):
 with TemporaryDirectory() as root:
  tok='2468135790ab'
  path=Path(root)/('e850-check-'+tok)
  path.mkdir()
  def convert(x):
   return path if x=='/run/e850-check-'+tok else Path(x)
  class M:
   def __init__(self,*a):self.last=2210;self.peak=68000
   def inspect(self,b,c):self.last+=1
   def attach(self):self.inspect(b'one',False)
   def drain(self,x):
    self.inspect(b'two',False)
    if err=='overheat':raise RuntimeError('temperature')
  class Child:
   returncode=int(err=='client')
   def poll(self):return self.returncode
   def communicate(self,timeout):return out.replace(b'UNMATCHED 0',b'UNMATCHED 1') if err=='pixels' else out,None
  prod=N(Monitor=M,cam=N(descriptor=lambda *a:3))
  prior=b'CAMERA_READY 2222\n'
  rows=prior+b'ISP_RELEASED 245 248 80 4500000 66000 0 [690000] 2814\nCAMERA_READY 2814\nRELEASED 62 62 3.23 61000 3402\nCAMERA_READY 3402\n'
  sent=[]
  def launch(t):sent.append(t);return Child()
  def owner(*a):
   return 'MainPID=79\nActiveState=active\nSubState=running\nNRestarts='+str(int(err=='restarted'))+'\nInvocationID='+('a' if not sent or err!='owner' else 'b')*32
  seen=[]
  def check():
   if err=='inputs':raise RuntimeError('validation')
   return prod,{}
  with patch.dict(g,P=convert,__file__=str(path/'check.py'),owned=lambda x:None,validate=check,safe=lambda:None,client=launch,cmd=owner,report=seen.append),patch.object(os,'getppid',return_value=1),patch.object(os,'geteuid',return_value=0),patch.object(os,'uname',return_value=N(machine='aarch64')),patch.object(sys,'argv',['check.py','check',g['expected'] if err!='boot' else 'old','100']),patch.object(g['time'],'monotonic',return_value=80 if err=='timeout' else 1),patch.object(g['s'],'check_output',side_effect=[rows if err=='used' else prior,rows.replace(b'ISP_RELEASED',b'MISSING') if err=='journal' else rows]):
   try:g['checked_boot'](100)
   except RuntimeError as e:
    assert err and not any(k.startswith('PREBOOT_CHECK_OK') for k in seen)
    assert len(sent)==int(err in ('client','pixels','owner','journal','overheat'))
    return
   assert not err and seen[-1].startswith('PREBOOT_CHECK_OK') and len(sent)==1 and len(seen)>7
for err in ['', 'boot','inputs','used','restarted','owner','client','pixels','journal','overheat','timeout']:case(err)
print('CONTROL_OK client and two nested windows, real prior client log, 1 accepted 10 refused')
PY
```

### 자동 기동 서비스에 설치된 두 아이콘 명령을 연결하는 단발 실측

WSL Ubuntu · SHA256 `d9bc82f645a1533ffbe200e3f81b366c01c037cffc7dab2305f065bbef1e8baa`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+155\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\ndef digest(b):return hashlib.sha256(b).hexdigest()\npr=\"import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\\nfrom pathlib import Path as P\\nos.umask(0o077)\\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\\ndef need(ok,err):\\n if not ok:raise RuntimeError(err)\\ndef read(p):return P(p).read_text().strip()\\ndef sha(b):return hashlib.sha256(b).hexdigest()\\ndef checked(p,h,n):\\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\\n  st=os.fstat(f.fileno())\\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\\n  b=f.read(n+1)\\n  need(len(b)==n and sha(b)==h,'content '+p.name)\\n  return b\\ndef owned(p):\\n st=p.lstat()\\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\\ndef syncdir(p):\\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\\n try:os.fsync(fd)\\n finally:os.close(fd)\\n\\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\\ndef report(msg):\\n import syslog\\n syslog.openlog('e850-isp-boot')\\n syslog.syslog(syslog.LOG_NOTICE,msg)\\n print(msg,flush=True)\\n\\ndef pair_inventory(d,hashes,mode,dev):\\n    def checkdir(p):\\n        s=p.lstat()\\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\\n    checkdir(d)\\n    names=set(hashes)\\n    sub={k.split('/')[0] for k in names if '/' in k}\\n    for n in sub:checkdir(d/n)\\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\\n    for n,h in hashes.items():\\n        p=d/n\\n        s=p.lstat()\\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\\n\\n\\n\\ndef finish_file(p,b,mode):\\n with p.open('xb') as f:\\n  need(f.write(b)==len(b),'short_'+p.name)\\n  f.flush()\\n  os.fchmod(f.fileno(),mode)\\n  os.fsync(f.fileno())\\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\\n\\nactive=P('/boot/e850-r3-tmu-trial')\\npeer=P('/boot/e850-isp-ems-f0f430e3')\\napproot=P('/opt/e850-isp')\\noldapp=P('/opt/e850-camera')\\noriginal=P('/opt/e850-ov-4796ad7d/platform')\\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\\nsystem=P('/etc/systemd/system')\\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\\nexpected='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\\noriginal_start='b1be712091e7a6ff8237f91dda5ed87c7408bab057375ea88f71f818dc2d3a7c'\\nhashes={\\\"boot-identity.json\\\":\\\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\\\",\\\"core/core.sh\\\":\\\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\\\",\\\"core/deps.txt\\\":\\\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\\\",\\\"core/ems.ko\\\":\\\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\\\",\\\"core/exynos_acme.ko\\\":\\\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\\\",\\\"core/exynos_dm.ko\\\":\\\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\\\",\\\"core/exynos_thermal.ko\\\":\\\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\\\",\\\"core/freq_qos_tracer.ko\\\":\\\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\\\",\\\"core/sha256.txt\\\":\\\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\\\",\\\"debian-check.py\\\":\\\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\\\",\\\"dvs.dtb\\\":\\\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\\\",\\\"dvs/fimc-is.ko.xz\\\":\\\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\\\",\\\"dvs/is-cis-s5krc1s.ko.xz\\\":\\\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\\\",\\\"module-graph.json\\\":\\\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\\\",\\\"ov5647-cap.py\\\":\\\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\\\",\\\"ov5647.before-i2c.dtb\\\":\\\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\\\",\\\"ov5647.dtb\\\":\\\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\\\",\\\"smsc95xx.ko\\\":\\\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\\\",\\\"trial-boot-plan.json\\\":\\\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\\\",\\\"trial-initramfs.cpio.gz\\\":\\\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\\\"}\\nchanges={\\\"trial-initramfs.cpio.gz\\\":[2764600,\\\"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3\\\"],\\\"core/ems.ko\\\":[1058344,\\\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\\\"],\\\"core/sha256.txt\\\":[402,\\\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\\\"],\\\"boot-identity.json\\\":[613,\\\"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826\\\"],\\\"trial-boot-plan.json\\\":[1039,\\\"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7\\\"]}\\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\\napp={\\\"e850-isp.py\\\":[17538,\\\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\\\"],\\\"e850-preview.py\\\":[17038,\\\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\\\"],\\\"e850-camera.py\\\":[19487,\\\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\\\"],\\\"e850_ov5647_color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"],\\\"e850_isp_stream.py\\\":[7810,\\\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\\\"],\\\"install-icon.py\\\":[2024,\\\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\\\"],\\\"OV5647-ISP.desktop\\\":[260,\\\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\\\"],\\\"e850-isp@.service\\\":[466,\\\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\\\"],\\\"e850-isp-icon@.service\\\":[574,\\\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\\\"],\\\"e850-ov-raw-pair.py\\\":[2767,\\\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\\\"],\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"e850-nv12.so\\\":[69144,\\\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\\\"]}\\nfw={\\\"is_lib.bin\\\":[5581712,\\\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\\\"],\\\"is_rta.bin\\\":[2496320,\\\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\\\"],\\\"setfile_ov5647.bin\\\":[656956,\\\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\\\"]}\\npast={\\\"authorized\\\":[25,\\\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\\\"],\\\"e850-platform.service\\\":[523,\\\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\\\"],\\\"fimc-is.ko\\\":[7658024,\\\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\\\"],\\\"is-cis-ov5647.ko\\\":[32688,\\\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\\\"],\\\"snapshot.ko\\\":[17224,\\\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\\\"],\\\"startup-plan.json\\\":[28155,\\\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\\\"],\\\"startup.py\\\":[10478,\\\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\\\"]}\\nfuture={\\\"authorized\\\":[25,\\\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\\\"],\\\"e850-platform.service\\\":[533,\\\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\\\"],\\\"fimc-is.ko\\\":[7659424,\\\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\\\"],\\\"is-cis-ov5647.ko\\\":[38448,\\\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\\\"],\\\"snapshot.ko\\\":[17224,\\\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\\\"],\\\"startup-plan.json\\\":[28155,\\\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\\\"],\\\"startup.py\\\":[10478,\\\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\\\"]}\\nbefore={\\\"/etc/systemd/system/e850-platform.service\\\":\\\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\\\",\\\"/opt/e850-hdmi-init/startup.py\\\":\\\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\\\",\\\"/opt/e850-camera/e850-camera.py\\\":\\\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\\\",\\\"/opt/e850-isp/e850-isp.py\\\":\\\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\\\",\\\"/sys/module/ems/notes/.note.gnu.build-id\\\":\\\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\\\",\\\"/sys/module/fimc_is/notes/.note.gnu.build-id\\\":\\\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\\\",\\\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\\\":\\\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\\\"}\\nafter={\\\"/etc/systemd/system/e850-platform.service\\\":\\\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\\\",\\\"/opt/e850-hdmi-init/startup.py\\\":\\\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\\\",\\\"/opt/e850-camera/e850-camera.py\\\":\\\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\\\",\\\"/opt/e850-isp/e850-isp.py\\\":\\\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\\\",\\\"/sys/module/ems/notes/.note.gnu.build-id\\\":\\\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\\\",\\\"/sys/module/fimc_is/notes/.note.gnu.build-id\\\":\\\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\\\",\\\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\\\":\\\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\\\"}\\nunits=['e850-isp@.service','e850-isp-icon@.service']\\ninstances=[k.replace('@.','@e850.') for k in units]\\nroles=['e850-camera@e850','e850-camera-icon@e850']\\ndef pin(p,row):\\n owned(p);return checked(p,row[1],row[0])\\ndef layout(p,items):\\n owned(p)\\n for k,v in items.items():pin(p/k,v)\\ndef ident(p,h):\\n owned(p)\\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\\ndef safe():\\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\\n need(len(zs)==3,'zones')\\n for z in zs:\\n  t=int(read(z/'temp'))\\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\\ndef diskroot():\\n safe()\\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\\n  need(not os.path.lexists(p),'another trial')\\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\\n owned(active.parent)\\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\\ndef inventory(d,rows,dev):\\n need(len(rows)==20 and len(hashes)==20,'count')\\n pair_inventory(d,rows,0o755,dev)\\ndef module(p):\\n spec=importlib.util.spec_from_file_location('local_camera',p)\\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\\n return mod\\ndef appbase(staged):\\n keys=dict(app)\\n if not staged:keys['e850-isp.py']=[17381,\\\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\\\"]\\n layout(approot,keys)\\n layout(approot/'firmware',fw)\\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\\ndef servicepath(name):\\n return system/name\\ndef no_units():\\n for n in units:\\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\\n for inst in instances:\\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\\ndef verify_unit(inst):\\n template=inst.replace('@e850.','@.')\\n path=servicepath(template)\\n pin(path,app[template])\\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\\n link=system/(folder+'.wants')/inst\\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\\ndef checkunits():\\n for inst in instances:verify_unit(inst)\\ndef live(profile):\\n for p,h in profile.items():\\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\\n  else:ident(P(p),h)\\ndef load_platform(is_trial):\\n layout(original,past);layout(trial,future)\\n pin(trial.parent/'hdmi.py',[27518,\\\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\\\"])\\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\\\n','auth')\\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\\n op['state'](False)\\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\\n return op\\ndef stable(cam,is_trial):\\n safe()\\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\\n cam.idle()\\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\\n for n in roles:\\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\\n if is_trial:\\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\\n need(cmd('systemctl','is-system-running')=='running','system')\\n\\ndef validate(trial_default=False):\\n diskroot()\\n live(after)\\n ops=load_platform(True)\\n checkunits()\\n appbase(True)\\n prod=module(approot/'e850-isp.py')\\n stable(prod.cam,True)\\n prod.inputs()\\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\\n dev=P('/').stat().st_dev\\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596','map')\\n inventory(active,target if trial_default else hashes,dev)\\n inventory(peer,hashes if trial_default else target,dev)\\n mapping=prod.routes()\\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\\n prod.idle_routes(mapping)\\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\\n for root in (prod.cam.HOME,prod.ISP_HOME):\\n  st=(root/'preview.sock').lstat()\\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\\n return prod,ops\\ndef service():\\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\\n data=dict(l.split('=',1) for l in info.splitlines())\\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\\n return data['InvocationID']\\nimport signal,subprocess as sp\\nclientcode=\\\"from pathlib import Path as P\\\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\\\ndef ready():\\\\n start=time.monotonic()\\\\n while True:\\\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\\\n  if all(p.exists() for p in paths):\\\\n   for p in paths:\\\\n    st=p.lstat()\\\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\\\n   return\\\\n  assert time.monotonic()-start<6\\\\n  time.sleep(.05)\\\\ndef launch(app,name,h,flag,code,limit):\\\\n ready()\\\\n p=P('/opt/e850-'+app)\\\\n icon=P(os.environ['HOME'])/'Desktop'/name\\\\n st=icon.lstat()\\\\n assert stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o700\\\\n b=icon.read_bytes()\\\\n assert b==(p/name).read_bytes()\\\\n assert hashlib.sha256(b).hexdigest()==h\\\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\\\n args=shlex.split(line)\\\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\\\n assert job.returncode==0\\\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\\\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\\\\\nfrom pathlib import Path as P\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\ndst.mkdir(0o700)\\\\\\\\nlib=c.CDLL('libX11.so.6')\\\\\\\\nptr=c.c_void_p\\\\\\\\ndef fn(name,restype,*args):\\\\\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\\\\\nclass XImage(c.Structure):\\\\\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\\\\\ndef pixels(panel):\\\\\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\\\\\n d=op(None)\\\\\\\\n assert d\\\\\\\\n try:\\\\\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\\\\\n  assert p\\\\\\\\n  try:\\\\\\\\n   x=XImage.from_address(p)\\\\\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\\\\\n   rgb=bytearray(640*480*3)\\\\\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\\\\\n   return b'P6\\\\\\\\\\\\\\\\n640 480\\\\\\\\\\\\\\\\n255\\\\\\\\\\\\\\\\n'+bytes(rgb)\\\\\\\\n  finally:dispose(p)\\\\\\\\n finally:close(d)\\\\\\\\nframes=[]\\\\\\\\nsamples={}\\\\\\\\nmissed={}\\\\\\\\noriginal=tk.Tk.update_idletasks\\\\\\\\nphoto=tk.PhotoImage.__init__\\\\\\\\ndef newphoto(self,*a,**kw):\\\\\\\\n photo(self,*a,**kw)\\\\\\\\n self.proof=kw.get('data')\\\\\\\\ninit=tk.Tk.__init__\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw)\\\\\\\\n self.after(10000,self.quit)\\\\\\\\ntk.Tk.__init__=safe\\\\\\\\ndef update(window):\\\\\\\\n original(window)\\\\\\\\n assert window.title()=='OV5647 ISP'\\\\\\\\n panel,=window.winfo_children()\\\\\\\\n frames.append(time.monotonic_ns())\\\\\\\\n n=len(frames)\\\\\\\\n if n==1:\\\\\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n  window.after(4000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\\\\\n if n in (4,24,48):\\\\\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\\\\\n  window.winfo_pointerxy()\\\\\\\\n  b=pixels(panel)\\\\\\\\n  samples[n]=b\\\\\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\\\\\ntk.PhotoImage.__init__=newphoto\\\\\\\\ntk.Tk.update_idletasks=update\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntry:\\\\\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\\\\\n except SystemExit as e:assert e.code==0\\\\\\\\nfinally:\\\\\\\\n for n,b in missed.items():\\\\\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\\\\\n for n,b in samples.items():\\\\\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\\\\\nassert len(frames)>=35 and 3_650_000_000<=frames[-1]-frames[0]<6_000_000_000\\\\\\\\nassert len(samples)==len(set(samples.values()))==3\\\\\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\\\\\",15)\\\\nready()\\\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\\\\\"from pathlib import Path as P\\\\\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntimes=[]\\\\\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\\\\\ndef notice(self,*a,**kw):\\\\\\\\n result=show(self,*a,**kw)\\\\\\\\n if kw.get('image'):\\\\\\\\n  times.append(time.monotonic_ns())\\\\\\\\n  if len(times)==1:\\\\\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n   w=self.master\\\\\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\\\\\n return result\\\\\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\\\\\nexcept SystemExit as e:assert e.code==0\\\\\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\\\\\",14)\\\\nready()\\\\nprint('CLIENT_RETURNED',flush=True)\\\"\\ndef client(nonce):\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\\ndef checked_boot(limit):\\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\\n need(len(sys.argv)==4 and sys.argv[1]=='check' and sys.argv[2]==expected,'args')\\n root=P(__file__).parent\\n owned(root)\\n nonce=root.name[-12:]\\n need(re.fullmatch('[a-f0-9]{12}',nonce) and root==P('/run/e850-check-'+nonce),'location')\\n prod,ops=validate()\\n before=service()\\n need(sha(clientcode.encode())=='12c29d2f7fa038228c91cedc4306fa0e5378eba17ff3ab334c98ee5a8e0fe89e','client hash')\\n def messages():\\n  return s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\\n prior=messages()\\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'listener history')\\n with contextlib.ExitStack() as stack:\\n  log=stack.enter_context((root/'continuity.kmsg').open('xb',buffering=0))\\n  class Watch(prod.Monitor):\\n   def inspect(self,record,collect):\\n    need(log.write(record)==len(record),'evidence')\\n    super().inspect(record,collect)\\n  mon=Watch(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\\n  mon.attach()\\n  initial=mon.last\\n  report('STAGE_READY '+str(initial))\\n  need(time.monotonic()+40<limit,'deadline')\\n  safe()\\n  child=client(nonce)\\n  try:\\n   while child.poll() is None:\\n    mon.drain(False)\\n    need(time.monotonic()+10<limit,'viewer time')\\n    time.sleep(.04)\\n   out,_=child.communicate(timeout=2)\\n  finally:\\n   if child.poll() is None:\\n    os.killpg(child.pid,signal.SIGTERM)\\n    child.wait(timeout=4)\\n  (root/'display.txt').write_bytes(out)\\n  for row in out.splitlines():\\n   if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',row):report('STAGE_'+row.decode())\\n  mon.drain(False)\\n  lines=messages()\\n  (root/'service.txt').write_bytes(lines)\\n  need(lines.startswith(prior) and b'Traceback' not in lines,'service journal')\\n  rows=lines[len(prior):].splitlines()\\n  for row in rows:\\n   if re.fullmatch(rb'(?:ISP_RELEASED|RELEASED|CAM_REQUEST|CAM_RELEASE|CAMERA_READY) [0-9., \\\\[\\\\]]+',row):report('STAGE_'+row.decode())\\n  need(child.returncode==0 and b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'viewer')\\n  need([r.split()[0] for r in rows if r.startswith((b'ISP_RELEASED ',b'RELEASED ',b'CAMERA_READY '))]==[b'ISP_RELEASED',b'CAMERA_READY',b'RELEASED',b'CAMERA_READY'],'sessions')\\n  need(service()==before,'changed owner')\\n  validate()\\n  mon.drain(False)\\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak)+' '+sha((root/'continuity.kmsg').read_bytes()))\\nif __name__=='__main__':\\n try:checked_boot(float(sys.argv[3]))\\n except Exception as exc:\\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\\n  report('TRIAL_STOP '+trace+' '+msg[:96])\\n  raise\"\nassert not any(x in pr for x in (\"'systemctl','reboot'\",\"'poweroff'\",\"renameat2\",\"os.system(\"))\nassert not any(x in pr for x in (\"'systemctl','poweroff'\",'--activate','saveenv','rmmod','insmod'))\ncompile(pr,'pair-boot','exec')\nprint('TARGET',len(pr),digest(pr.encode()))\nimport gzip,base64\nraw=pr.encode()\nassert digest(raw)=='749b03349a4e8e529b6beb7d93b0f50f1e9a408776e972b6aa9af054fd9420a7'\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-check-'+token+'/check.py'\njob='e850-isp-check-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {digest(raw)} && systemd-run --unit={job} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} check {boot} $(($(cut -d. -f1 /proc/uptime)+100))')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*9)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^STAGE_|^ARCHIVED_FAILURES|^TRIAL_STOP|^Temperature|^PREBOOT_CHECK|^RuntimeError|^AssertionError'|tail -22|cut -c1-182|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('CHECK_ONLY',token)\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\ntry:\n rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nexcept subprocess.TimeoutExpired as exc:\n rc,count=124,len(lines)\n stdout=(exc.stdout or b'').rpartition(b'\\n')[0]+b'\\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\\n'\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nassert any(t.startswith('JOB:PREBOOT_CHECK_OK_') for t in res['details'])\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' check {boot} $(' in job and job.count('systemd-run')==1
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
  result=sp.run(['bash','-c',job],timeout=140)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 17:43 KST 결과

d00ef76의 시험 부팅 96c3959e에서 EMS·ISP·CIS 식별자와 플랫폼 7개 경로가 일치했다. PC의 SSH·터널·VNC 각 1개와 세 아이콘, 새 서비스 기동을 확인했다. 다음은 부팅으로 시작한 서비스의 실제 창 표시와 종료 검증이다. e850-platform-obs-da51eeeb3877.json SHA256 54db4debec6b15d2e95b2c42dbba0de2a99a4c401a9f60fbd818db2ade6dd3e8. 부팅 후 78초 systemd running, 모듈 77개, 지연 0, ext4 오류 및 저널 재생 0, TMU 42/41/40°C, CAM DVFS 1, 센서·ISP suspended/0, 펌웨어 요청 없음. 기존 RAW 전용 서비스는 ExecCondition에서 빠지고 통합 서비스와 아이콘 서비스가 활성이다. 기동 kmsg 159930 B SHA256 b1be712091e7a6ff8237f91dda5ed87c7408bab057375ea88f71f818dc2d3a7c. 설치 후 처음으로 두 아이콘의 실제 바이트와 명령을 사용한다. #46의 client.txt로 WSL 분기 정상 1개와 부팅·입력·사용 중·재시작·소유자 변경·자식·픽셀·저널·온도·시간 오류 10개 확인, 중첩 창 구문과 수신 전용 FTDI 결합, ACM 43개 최대 912 B 확인. 사용자 액션을 모사해 창 닫기를 요청하고 정상 반환과 IRQ 복귀를 검사한다. 기본 부팅 교체는 이 검사에 없다.

### 동작 전 IRQ 등록 위치 및 커널 소유자 대조

WSL Ubuntu · SHA256 `466459908ee53d30a4b5c33f2cf96a3ec437342065b8ec173198345c0b1f5eb6`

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
boot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for n in 131 133 135 139; do p=/sys/kernel/irq/$n; q=/proc/irq/$n;echo OBS=IRQ:$n:$(cat $p/hwirq):$(cat $p/chip_name):$(cat $p/actions|tr ' ' '_'):$(test -d \"$q\" && echo dir || echo absent);for a in smp_affinity_list affinity_hint effective_affinity_list;do echo OBS=AFF:$n:$a:$(if test -f \"$q/$a\";then cat \"$q/$a\";else echo absent;fi);done;done;echo OBS=DFLT:$(cat /proc/irq/default_smp_affinity)","echo OBS=FILE:$(journalctl -b -u e850-isp-check-c9bb19eb1281 -o cat --no-pager|grep '^FileNotFoundError:'|grep -oE '/proc/irq/[0-9]+/[a-z_]+'|tail -1);echo OBS=READY:$(journalctl -b -u e850-isp@e850 -o cat --no-pager|grep -c '^CAMERA_READY '||true):$(systemctl is-active e850-isp@e850);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=STREAM:$(journalctl -b -u e850-isp@e850 -o cat --no-pager|grep -c RELEASED||true)","for p in 14410000.is_sensor1 14430000.exynos_is;do d=/sys/bus/platform/devices/$p;echo OBS=CAM:$p:$(cat $d/power/runtime_status):$(cat $d/power/runtime_usage);done;echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=CAMERA:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=HEAP:$(stat -c %a.%u.%g /dev/dma_heap/system-uncached);echo OBS=START:$(wc -c </run/e850-platform-startup.kmsg);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)"]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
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

### 17:44 KST 결과

449537a에서 카메라를 열기 전 검사가 idle_routes → irq_state에서 FileNotFoundError로 멈췄다. 미촬영이다. 새 부팅의 IRQ 노출 시점과 기존 시험의 차이를 확인한 뒤 필요한 부분만 고친다. e850-platform-obs-c9bb19eb1281.json SHA256 f6e999feaa8ebb89e98d59304df1694d7662f93c3a9831c5f4bd76a0541c270a, COM12 명령 43개는 전송됐고 대상의 RC 1과 TRIAL_STOP 266.219.195.189.160.59.1059.1045가 남았다. 진입 코드가 실행한 검사는 실제 서비스에도 있어 두 경로를 함께 수정해야 한다. 부팅 경로에 변동 없음. 후속 읽기 명령은 4개 최대 836 B이며 실제 열기와 IRQ 쓰기는 포함하지 않는다.

### 실제 빈 CSI와 사용 후 생성된 IRQ를 구별하는 이전·수정 서비스 모의 대조

WSL Ubuntu · SHA256 `3f9aeee85f1a4873055c5f0853a89fb809b77b2fdfb6d6323bf3bae20ab9d936`

```bash
python3 -IB - <<'PY'
import os,sys,stat,hashlib,json,importlib.util,types as T,subprocess
from pathlib import Path as P
from unittest.mock import patch
src=P('tools/desktop/e850-isp.py')
spec=importlib.util.spec_from_file_location('service',src)
p=importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
evidence=P.home()/'.local/share/e850-evidence'
def evidence_rows(tok,h):
 b=(evidence/f'e850-platform-obs-{tok}.json').read_bytes()
 assert hashlib.sha256(b).hexdigest()==h
 return json.loads(b)['details']
r=evidence_rows('d223db6e1efb','30cf15d165dc33143940d185400a7a6990dca0d689b28aa048aa2718c5556216')
failure=evidence_rows('c9bb19eb1281','f6e999feaa8ebb89e98d59304df1694d7662f93c3a9831c5f4bd76a0541c270a')
assert 'RC:1' in failure and 'FILE:/proc/irq/139/smp_affinity_list' in r
old=subprocess.check_output(['git','show','fd57eb3:tools/desktop/e850-isp.py'])
assert hashlib.sha256(old).hexdigest()=='ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992'
prior={'__file__':str(src.resolve()),'__name__':'old'}
exec(compile(old,'prior','exec'),prior)
mapping={131:'5',133:'2',135:'3',139:'4'}
def case(kind):
 fields={}
 for line in r:
  cols=line.split(':')
  if cols[0]=='IRQ':
   for k,v in zip(('hwirq','chip_name','actions'),cols[2:5]):fields['/sys/kernel/irq/'+cols[1]+'/'+k]=v
  elif cols[0]=='AFF' and cols[3]!='absent':fields['/proc/irq/'+cols[1]+'/'+cols[2]]=cols[3]
  elif cols[0]=='DFLT':fields['/proc/irq/default_smp_affinity']=cols[1]
 csi='/proc/irq/139'
 act='/sys/kernel/irq/139/actions'
 def register():
  fields.update({csi+'/smp_affinity_list':'0-7',csi+'/affinity_hint':'00',csi+'/effective_affinity_list':'0'})
 def read(path):
  if str(path) not in fields:raise FileNotFoundError(str(path))
  return fields[str(path)]
 def probe(path):
  assert str(path)==csi
  if kind=='access':raise PermissionError('denied')
  if kind=='link':return T.SimpleNamespace(st_mode=stat.S_IFLNK,st_uid=0)
  if csi+'/smp_affinity_list' not in fields:raise FileNotFoundError(csi)
  return T.SimpleNamespace(st_mode=stat.S_IFDIR,st_uid=0)
 writes=[]
 def write(n,cpu):
  base='/proc/irq/'+str(n)
  assert base+'/smp_affinity_list' in fields
  writes.append((n,cpu))
  fields[base+'/smp_affinity_list']=cpu
  fields[base+'/effective_affinity_list']='0' if cpu=='0-7' else cpu
  if n==139 and cpu=='4' and kind=='partial':raise OSError('interrupted')
  p.irq_state(n,cpu)
 if kind in ('hot','missingfield'):register()
 if kind=='missingfield':del fields[csi+'/affinity_hint']
 if kind=='default':fields['/proc/irq/default_smp_affinity']='01'
 if kind=='wrong':fields['/sys/kernel/irq/139/hwirq']='175'
 if kind=='foreign':fields[act]='other'
 if kind=='other_missing':del fields['/proc/irq/131/smp_affinity_list']
 with patch.object(p,'read',read),patch.dict(prior,read=read),patch.object(P,'lstat',probe),patch.object(p,'routes',return_value=mapping),patch.object(p,'set_irq',write),patch.object(p.wire.ScalerEvents,'drain',create=True):
  if kind=='cold':
   try:prior['idle_routes'](mapping)
   except FileNotFoundError as e:assert str(e)==csi+'/smp_affinity_list'
   else:raise AssertionError('old cold path')
  try:
   with p.separate(mapping) as missing:
    assert missing==(None if kind=='hot' else 139)
    mon=p.Monitor.__new__(p.Monitor)
    mon.tracking=True
    mon.pending_csi=mapping if missing else None
    mon.drain(False)
    if missing:assert all(n!=139 for n,c in writes)
    if kind=='failed_open':raise RuntimeError(kind)
    if missing and kind!='unregistered':register()
    fields[act]='other' if kind=='wrong_handler' else 'CSI'
    if kind=='hint':fields[csi+'/affinity_hint']='10'
    if kind=='effective':fields[csi+'/effective_affinity_list']='3'
    try:
     mon.drain(False)
     assert mon.pending_csi is None
     p.csi_state(mapping,True)
     mon.drain(False)
     if kind=='child':raise RuntimeError(kind)
    finally:fields[act]=''
  except (RuntimeError, OSError, ValueError):
   assert kind not in ('cold','hot'),kind
   if kind not in ('child','partial'):assert not any(n==139 for n,c in writes)
  else:
   assert kind in ('cold','hot') and writes.count((139,'4'))==1 and writes.count((139,'0-7'))==1
   assert p.idle_routes(mapping) is None
  for n in mapping:
   if any(w==n for w,c in writes):p.irq_state(n,'0-7')
for k in ('cold','hot','missingfield','access','link','default','wrong','foreign','other_missing','failed_open','unregistered','wrong_handler','hint','effective','partial','child'):case(k)
print('FIRST_IRQ_OK old failure replay, cold/hot closure, 14 faults, child failure restored')
PY
```

### 검증한 서비스 파일 한 개의 임시 전달

WSL Ubuntu · SHA256 `2faf85c20c696c605f234e2948774740b77279bbffd381cd69349ff24612e33d`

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
h=lambda b:hashlib.sha256(b).hexdigest()
inputs={"e850-isp.py":[19690,"973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453"]}
data=b''
for k,(n,digest) in inputs.items():
 b=(P('tools/desktop/e850-isp.py') if k=='e850-isp.py' else d/'candidate'/k).read_bytes()
 assert len(b)==n and h(b)==digest
 if k.endswith('.py'):compile(b,k,'exec')
 data+=b
digest=h(data)
print('DATA',len(data),digest,flush=True)
import shlex
assert digest=='973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d; test "$(stat -f -c %T /dev/shm)" = tmpfs; test "$(df -k --output=avail /dev/shm|tail -1)" -gt 65536; test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0; set -- /sys/class/thermal/thermal_zone[0-9]*; test "$#" = 3;for z;do t=$(cat "$z/temp");test "$t" -ge 5000;test "$t" -ne 10000;test "$t" -lt 76000;test "$(cat "$z/mode")" = enabled;done; umask 077; mkdir /dev/shm/e850-boot-'+digest[:16]+'; cd /dev/shm/e850-boot-'+digest[:16]+'; set -C; cat > payload; test "$(stat -c %u.%a.%h.%s payload)" = 1000.600.1.'+str(len(data))+'; sha256sum payload'
s.run(['sh','-n','-c',cmd],check=True)
if os.sys.argv[1]=='read':
 assert ssh(cmd,data)==(digest+'  payload\n').encode()
 print('TX_VERIFIED')
else:assert os.sys.argv[1]=='dry'
PY
```

### 17:48 KST 결과

fd57eb3의 실측 결과는 CSI 소유자가 없을 때만 /proc/irq/139가 아직 없는 상태였다. 실측 로그를 적용해 서비스 동기화를 고쳤다. 다음은 수정본의 실보드 배치와 미실행 상태인 첫 촬영이다. e850-platform-obs-d223db6e1efb.json SHA256 30cf15d165dc33143940d185400a7a6990dca0d689b28aa048aa2718c5556216. 131, 133, 135는 0-7/00/0이고 139는 GIC-0 hwirq 174, actions 비어 있음, 기본 ff다. 기존 실패의 FTDI e850-isp-ftdi-6pn6o88o.log 2745 B SHA256 907a6c4b5b1f58e2578d9a57da0775c9f5f4cd12e219c3b013caa3e1f4960f82. 벤더 is-device-sensor_v2.c:3829, is-device-csi_v4.c:2075·1968, kernel/irq/manage.c:1722와 proc.c:338을 대조했다. e850-isp-session.c의 e850_begin이 SENSOR_STREAM을 반환한 뒤 첫 await_frame에서 실제 소유자에 동기화한다. 전역 마스크 변경 없음. tools/desktop/e850-isp.py 19690 B SHA256 973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453. WSL에서 기존 오류 재현 및 정상 두 경로, 오류 14개, 전송 파일·구문·Windows 경로를 확인했다. 실제 촬영은 아직 미실행이다.

### 복구본과 카메라 서비스 교체의 모의 확인

WSL Ubuntu · SHA256 `925078054bc6843e9355c6ba6bc3b73bc6b0fb14d4228cff4452c6b922dfe8d5`

```bash
python3 -IB - <<'PY'
import tempfile,hashlib,subprocess as sp,os,stat,sys,types
from unittest.mock import patch
from pathlib import Path
src="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-ems-f0f430e3')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\nexpected='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\noriginal_start='b1be712091e7a6ff8237f91dda5ed87c7408bab057375ea88f71f818dc2d3a7c'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"trial-initramfs.cpio.gz\":[2764600,\"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"boot-identity.json\":[613,\"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826\"],\"trial-boot-plan.json\":[1039,\"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[17538,\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[38448,\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\",\"/opt/e850-hdmi-init/startup.py\":\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n if is_trial:\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\n need(cmd('systemctl','is-system-running')=='running','system')\n\ndef validate(trial_default=False,checked_service=None):\n diskroot()\n live(after)\n ops=load_platform(True)\n checkunits()\n appbase(True)\n prod=module(checked_service or approot/'e850-isp.py')\n stable(prod.cam,True)\n prod.inputs()\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n dev=P('/').stat().st_dev\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596','map')\n inventory(active,target if trial_default else hashes,dev)\n inventory(peer,hashes if trial_default else target,dev)\n mapping=prod.routes()\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\n prod.idle_routes(mapping)\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\n for root in (prod.cam.HOME,prod.ISP_HOME):\n  st=(root/'preview.sock').lstat()\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\n return prod,ops\ndef service():\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\n data=dict(l.split('=',1) for l in info.splitlines())\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\n return data['InvocationID']\nimport signal,subprocess as sp\nclientcode=\"from pathlib import Path as P\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\ndef ready():\\n start=time.monotonic()\\n while True:\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\n  if all(p.exists() for p in paths):\\n   for p in paths:\\n    st=p.lstat()\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\n   return\\n  assert time.monotonic()-start<6\\n  time.sleep(.05)\\ndef launch(app,name,h,flag,code,limit):\\n ready()\\n p=P('/opt/e850-'+app)\\n icon=P(os.environ['HOME'])/'Desktop'/name\\n st=icon.lstat()\\n assert stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o700\\n b=icon.read_bytes()\\n assert b==(p/name).read_bytes()\\n assert hashlib.sha256(b).hexdigest()==h\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\n args=shlex.split(line)\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\n assert job.returncode==0\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\nmissed={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ninit=tk.Tk.__init__\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw)\\\\n self.after(10000,self.quit)\\\\ntk.Tk.__init__=safe\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n==1:\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n  window.after(4000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\n if n in (4,24,48):\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\n  window.winfo_pointerxy()\\\\n  b=pixels(panel)\\\\n  samples[n]=b\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\nsys.argv=sys.argv[2:]\\\\ntry:\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\n except SystemExit as e:assert e.code==0\\\\nfinally:\\\\n for n,b in missed.items():\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\nassert len(frames)>=35 and 3_650_000_000<=frames[-1]-frames[0]<6_000_000_000\\\\nassert len(samples)==len(set(samples.values()))==3\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\",15)\\nready()\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\"from pathlib import Path as P\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\nsys.argv=sys.argv[2:]\\\\ntimes=[]\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\ndef notice(self,*a,**kw):\\\\n result=show(self,*a,**kw)\\\\n if kw.get('image'):\\\\n  times.append(time.monotonic_ns())\\\\n  if len(times)==1:\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n   w=self.master\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\n return result\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\nexcept SystemExit as e:assert e.code==0\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\",14)\\nready()\\nprint('CLIENT_RETURNED',flush=True)\"\ndef client(nonce):\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\ndef deploy_fix():\n orig=approot/'e850-isp.py'\n newpin=[19690,\"973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453\"]\n saved=approot/'e850-isp.py.orig-ac358ea4'\n stage=approot/'.e850-isp-973f74b2.py'\n inbox=P('/dev/shm/e850-boot-973f74b244e7ff9d')\n st=inbox.lstat()\n need(inbox.resolve(strict=True)==inbox and stat.S_ISDIR(st.st_mode) and st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o700,'input dir')\n source=inbox/'payload';st=source.lstat()\n need(st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o600,'delivery')\n data=checked(source,newpin[1],newpin[0])\n compile(data,'updated service','exec')\n diskroot()\n checkunits()\n appbase(True)\n live(after)\n need(not os.path.lexists(saved) and not os.path.lexists(stage),'stage conflict')\n old=pin(orig,app[orig.name])\n before=service()\n prior=s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'existing client')\n finish_file(stage,data,0o600)\n syncdir(approot)\n need(pin(stage,newpin)==data,'readback')\n prod,ops=validate(checked_service=stage)\n need(prod.idle_routes(prod.routes())==139,'unexpected initial CSI state')\n with contextlib.ExitStack() as stack:\n  mon=prod.Monitor(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\n  mon.attach()\n  finish_file(saved,old,0o600)\n  syncdir(approot)\n  stable(prod.cam,True)\n  need(pin(saved,app[orig.name])==pin(orig,app[orig.name])==old and pin(stage,newpin)==data and before==service(),'changed')\n  mon.drain(False)\n  s.run(['systemctl','stop',*instances[::-1]],check=True,timeout=22)\n  for name in instances:\n   need(cmd('systemctl','show',name,'-p','ActiveState','--value')=='inactive','stop '+name)\n  for d in (prod.cam.HOME,prod.ISP_HOME):need(not os.path.lexists(d/'preview.sock'),'listener still present')\n  prod.cam.idle()\n  prod.idle_routes(prod.routes())\n  safe()\n  mon.drain(False)\n  need(pin(orig,app[orig.name])==old and pin(stage,newpin)==data,'stale')\n  os.replace(stage,orig);syncdir(approot)\n  app[orig.name]=newpin\n  after[str(orig)]=newpin[1]\n  appbase(True)\n  live(after)\n  mon.drain(False)\n  s.run(['systemctl','start',*instances],check=True,timeout=15)\n  for _ in range(80):\n   mon.drain(False)\n   if all((d/'preview.sock').is_socket() for d in (prod.cam.HOME,prod.ISP_HOME)):break\n   time.sleep(.1)\n  else:raise RuntimeError('listener start')\n  need(service()!=before,'stale broker')\n  report('STAGE_SERVICE_READY '+str(mon.last))\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1]=='check' and sys.argv[2]==expected,'args')\n root=P(__file__).parent\n owned(root)\n nonce=root.name[-12:]\n need(re.fullmatch('[a-f0-9]{12}',nonce) and root==P('/run/e850-check-'+nonce),'location')\n need(time.monotonic()+70<limit,'precheck deadline')\n deploy_fix()\n prod,ops=validate()\n before=service()\n need(sha(clientcode.encode())=='12c29d2f7fa038228c91cedc4306fa0e5378eba17ff3ab334c98ee5a8e0fe89e','client hash')\n def messages():\n  return s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\n prior=messages()\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'listener history')\n with contextlib.ExitStack() as stack:\n  log=stack.enter_context((root/'continuity.kmsg').open('xb',buffering=0))\n  class Watch(prod.Monitor):\n   def inspect(self,record,collect):\n    need(log.write(record)==len(record),'evidence')\n    super().inspect(record,collect)\n  mon=Watch(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\n  mon.attach()\n  initial=mon.last\n  report('STAGE_READY '+str(initial))\n  need(time.monotonic()+40<limit,'deadline')\n  safe()\n  child=client(nonce)\n  try:\n   while child.poll() is None:\n    mon.drain(False)\n    need(time.monotonic()+10<limit,'viewer time')\n    time.sleep(.04)\n   out,_=child.communicate(timeout=2)\n  finally:\n   if child.poll() is None:\n    os.killpg(child.pid,signal.SIGTERM)\n    child.wait(timeout=4)\n  (root/'display.txt').write_bytes(out)\n  for row in out.splitlines():\n   if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',row):report('STAGE_'+row.decode())\n  mon.drain(False)\n  lines=messages()\n  (root/'service.txt').write_bytes(lines)\n  need(lines.startswith(prior) and b'Traceback' not in lines,'service journal')\n  rows=lines[len(prior):].splitlines()\n  for row in rows:\n   if re.fullmatch(rb'(?:ISP_RELEASED|RELEASED|CSI_ROUTED|CAM_REQUEST|CAM_RELEASE|CAMERA_READY) [0-9., \\[\\]]+',row):report('STAGE_'+row.decode())\n  need(child.returncode==0 and b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'viewer')\n  need([r.split()[0] for r in rows if r.startswith((b'ISP_RELEASED ',b'RELEASED ',b'CAMERA_READY '))]==[b'ISP_RELEASED',b'CAMERA_READY',b'RELEASED',b'CAMERA_READY'],'sessions')\n  need(rows.count(b'CSI_ROUTED 139 4')==1,'first IRQ registration')\n  need(service()==before,'changed owner')\n  validate()\n  mon.drain(False)\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak)+' '+sha((root/'continuity.kmsg').read_bytes()))\nif __name__=='__main__':\n try:checked_boot(float(sys.argv[3]))\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
old=sp.check_output(['git','show','fd57eb3:tools/desktop/e850-isp.py'])
new=Path('tools/desktop/e850-isp.py').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(new)=='973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453'
def case(err):
 g={'__name__':'check'}
 exec(compile(src,'trial','exec'),g)
 with tempfile.TemporaryDirectory() as t:
  root=Path(t)
  folder=root/'program';folder.mkdir()
  srcdir=root/'input';srcdir.mkdir(mode=0o700)
  dest=folder/'e850-isp.py'
  dest.write_bytes(old)
  payload=srcdir/'payload';payload.write_bytes(new if err!='transport' else new[:-1]);payload.chmod(0o600)
  if err=='backup':(folder/'e850-isp.py.orig-ac358ea4').write_bytes(b'keep')
  for name in ['e850-camera.py','e850_isp_stream.py','e850_ov5647_color.py']:
   (folder/name).write_bytes((Path('tools/desktop')/name).read_bytes())
  events=[]
  def valid(checked_service):
   assert checked_service.read_bytes()==new
   service=g['module'](checked_service)
   assert service.HERE==folder and service.ENGINE[0]==72448
   service.cam.idle=lambda:None
   service.cam.descriptor=lambda *a:1
   service.cam.HOME=root/'camera';service.ISP_HOME=root/'isp'
   service.routes=lambda:None
   service.idle_routes=lambda m:None if err=='irq' else 139
   class Monitor:
    def __init__(self,fd):self.last=2300
    def attach(self):
     if err=='attach':raise RuntimeError('no overlap')
    def drain(self,c):pass
   service.Monitor=Monitor
   return service,{}
  def run(args,**kw):
   assert args[0]=='systemctl' and args[1] in ('stop','start') and set(args[2:])==set(g['instances'])
   events.append(args[1])
  def service():
   return 'old' if 'start' not in events or err=='owner' else 'new'
  def appbase(ok):
   assert g['app'][dest.name][1]==sha(dest.read_bytes())
  org=Path.lstat
  def statinput(p):
   a=org(p)
   if p in (srcdir,payload):return types.SimpleNamespace(st_uid=1000,st_mode=a.st_mode)
   return a
  def journal(*a,**kw):return b'CAMERA_READY 2200\n'+(b'RELEASED 1\n' if err=='used' else b'')
  def pin(p,row):return g['checked'](p,row[1],row[0])
  with patch.dict(g,approot=folder,P=lambda x:srcdir,diskroot=lambda:None,checkunits=lambda:None,appbase=appbase,live=lambda v:None,pin=pin,service=service,safe=lambda:None,validate=valid,stable=lambda *a:None,cmd=lambda *a:'inactive' if err!='stop' else 'active',report=lambda x:None),patch.object(sp,'run',run),patch.object(sp,'check_output',journal),patch.object(Path,'lstat',statinput),patch.object(Path,'is_socket',lambda p:err!='socket'),patch.object(g['time'],'sleep'):
   try:g['deploy_fix']()
   except RuntimeError as e:assert err,str(e)
   else:assert not err
  if err in ['transport','backup','attach','irq','used']:assert not events
  if err=='stop':assert events==['stop']
  if err in ['','socket','owner']:
   assert events==['stop','start'] and dest.read_bytes()==new and (folder/'e850-isp.py.orig-ac358ea4').read_bytes()==old
  else:assert dest.read_bytes()==old
for e in ['','transport','backup','irq','attach','used','stop','socket','owner']:case(e)
print('REPLACEMENT_OK old and new source, one change, eight faults')
PY
```

### 최초 CSI 등록 분기 적용 후 설치한 아이콘의 첫 실측

WSL Ubuntu · SHA256 `16d8abb42da6f81a1728c72d19eb5889fbc370e5ee6d48343137cd6b48248c1b`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+155\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\ndef digest(b):return hashlib.sha256(b).hexdigest()\npr=\"import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\\nfrom pathlib import Path as P\\nos.umask(0o077)\\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\\ndef need(ok,err):\\n if not ok:raise RuntimeError(err)\\ndef read(p):return P(p).read_text().strip()\\ndef sha(b):return hashlib.sha256(b).hexdigest()\\ndef checked(p,h,n):\\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\\n  st=os.fstat(f.fileno())\\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\\n  b=f.read(n+1)\\n  need(len(b)==n and sha(b)==h,'content '+p.name)\\n  return b\\ndef owned(p):\\n st=p.lstat()\\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\\ndef syncdir(p):\\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\\n try:os.fsync(fd)\\n finally:os.close(fd)\\n\\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\\ndef report(msg):\\n import syslog\\n syslog.openlog('e850-isp-boot')\\n syslog.syslog(syslog.LOG_NOTICE,msg)\\n print(msg,flush=True)\\n\\ndef pair_inventory(d,hashes,mode,dev):\\n    def checkdir(p):\\n        s=p.lstat()\\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\\n    checkdir(d)\\n    names=set(hashes)\\n    sub={k.split('/')[0] for k in names if '/' in k}\\n    for n in sub:checkdir(d/n)\\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\\n    for n,h in hashes.items():\\n        p=d/n\\n        s=p.lstat()\\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\\n\\n\\n\\ndef finish_file(p,b,mode):\\n with p.open('xb') as f:\\n  need(f.write(b)==len(b),'short_'+p.name)\\n  f.flush()\\n  os.fchmod(f.fileno(),mode)\\n  os.fsync(f.fileno())\\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\\n\\nactive=P('/boot/e850-r3-tmu-trial')\\npeer=P('/boot/e850-isp-ems-f0f430e3')\\napproot=P('/opt/e850-isp')\\noldapp=P('/opt/e850-camera')\\noriginal=P('/opt/e850-ov-4796ad7d/platform')\\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\\nsystem=P('/etc/systemd/system')\\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\\nexpected='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\\noriginal_start='b1be712091e7a6ff8237f91dda5ed87c7408bab057375ea88f71f818dc2d3a7c'\\nhashes={\\\"boot-identity.json\\\":\\\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\\\",\\\"core/core.sh\\\":\\\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\\\",\\\"core/deps.txt\\\":\\\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\\\",\\\"core/ems.ko\\\":\\\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\\\",\\\"core/exynos_acme.ko\\\":\\\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\\\",\\\"core/exynos_dm.ko\\\":\\\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\\\",\\\"core/exynos_thermal.ko\\\":\\\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\\\",\\\"core/freq_qos_tracer.ko\\\":\\\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\\\",\\\"core/sha256.txt\\\":\\\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\\\",\\\"debian-check.py\\\":\\\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\\\",\\\"dvs.dtb\\\":\\\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\\\",\\\"dvs/fimc-is.ko.xz\\\":\\\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\\\",\\\"dvs/is-cis-s5krc1s.ko.xz\\\":\\\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\\\",\\\"module-graph.json\\\":\\\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\\\",\\\"ov5647-cap.py\\\":\\\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\\\",\\\"ov5647.before-i2c.dtb\\\":\\\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\\\",\\\"ov5647.dtb\\\":\\\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\\\",\\\"smsc95xx.ko\\\":\\\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\\\",\\\"trial-boot-plan.json\\\":\\\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\\\",\\\"trial-initramfs.cpio.gz\\\":\\\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\\\"}\\nchanges={\\\"trial-initramfs.cpio.gz\\\":[2764600,\\\"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3\\\"],\\\"core/ems.ko\\\":[1058344,\\\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\\\"],\\\"core/sha256.txt\\\":[402,\\\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\\\"],\\\"boot-identity.json\\\":[613,\\\"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826\\\"],\\\"trial-boot-plan.json\\\":[1039,\\\"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7\\\"]}\\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\\napp={\\\"e850-isp.py\\\":[17538,\\\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\\\"],\\\"e850-preview.py\\\":[17038,\\\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\\\"],\\\"e850-camera.py\\\":[19487,\\\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\\\"],\\\"e850_ov5647_color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"],\\\"e850_isp_stream.py\\\":[7810,\\\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\\\"],\\\"install-icon.py\\\":[2024,\\\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\\\"],\\\"OV5647-ISP.desktop\\\":[260,\\\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\\\"],\\\"e850-isp@.service\\\":[466,\\\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\\\"],\\\"e850-isp-icon@.service\\\":[574,\\\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\\\"],\\\"e850-ov-raw-pair.py\\\":[2767,\\\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\\\"],\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"e850-nv12.so\\\":[69144,\\\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\\\"]}\\nfw={\\\"is_lib.bin\\\":[5581712,\\\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\\\"],\\\"is_rta.bin\\\":[2496320,\\\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\\\"],\\\"setfile_ov5647.bin\\\":[656956,\\\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\\\"]}\\npast={\\\"authorized\\\":[25,\\\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\\\"],\\\"e850-platform.service\\\":[523,\\\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\\\"],\\\"fimc-is.ko\\\":[7658024,\\\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\\\"],\\\"is-cis-ov5647.ko\\\":[32688,\\\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\\\"],\\\"snapshot.ko\\\":[17224,\\\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\\\"],\\\"startup-plan.json\\\":[28155,\\\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\\\"],\\\"startup.py\\\":[10478,\\\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\\\"]}\\nfuture={\\\"authorized\\\":[25,\\\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\\\"],\\\"e850-platform.service\\\":[533,\\\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\\\"],\\\"fimc-is.ko\\\":[7659424,\\\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\\\"],\\\"is-cis-ov5647.ko\\\":[38448,\\\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\\\"],\\\"snapshot.ko\\\":[17224,\\\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\\\"],\\\"startup-plan.json\\\":[28155,\\\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\\\"],\\\"startup.py\\\":[10478,\\\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\\\"]}\\nbefore={\\\"/etc/systemd/system/e850-platform.service\\\":\\\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\\\",\\\"/opt/e850-hdmi-init/startup.py\\\":\\\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\\\",\\\"/opt/e850-camera/e850-camera.py\\\":\\\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\\\",\\\"/opt/e850-isp/e850-isp.py\\\":\\\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\\\",\\\"/sys/module/ems/notes/.note.gnu.build-id\\\":\\\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\\\",\\\"/sys/module/fimc_is/notes/.note.gnu.build-id\\\":\\\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\\\",\\\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\\\":\\\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\\\"}\\nafter={\\\"/etc/systemd/system/e850-platform.service\\\":\\\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\\\",\\\"/opt/e850-hdmi-init/startup.py\\\":\\\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\\\",\\\"/opt/e850-camera/e850-camera.py\\\":\\\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\\\",\\\"/opt/e850-isp/e850-isp.py\\\":\\\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\\\",\\\"/sys/module/ems/notes/.note.gnu.build-id\\\":\\\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\\\",\\\"/sys/module/fimc_is/notes/.note.gnu.build-id\\\":\\\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\\\",\\\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\\\":\\\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\\\"}\\nunits=['e850-isp@.service','e850-isp-icon@.service']\\ninstances=[k.replace('@.','@e850.') for k in units]\\nroles=['e850-camera@e850','e850-camera-icon@e850']\\ndef pin(p,row):\\n owned(p);return checked(p,row[1],row[0])\\ndef layout(p,items):\\n owned(p)\\n for k,v in items.items():pin(p/k,v)\\ndef ident(p,h):\\n owned(p)\\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\\ndef safe():\\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\\n need(len(zs)==3,'zones')\\n for z in zs:\\n  t=int(read(z/'temp'))\\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\\ndef diskroot():\\n safe()\\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\\n  need(not os.path.lexists(p),'another trial')\\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\\n owned(active.parent)\\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\\ndef inventory(d,rows,dev):\\n need(len(rows)==20 and len(hashes)==20,'count')\\n pair_inventory(d,rows,0o755,dev)\\ndef module(p):\\n spec=importlib.util.spec_from_file_location('local_camera',p)\\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\\n return mod\\ndef appbase(staged):\\n keys=dict(app)\\n if not staged:keys['e850-isp.py']=[17381,\\\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\\\"]\\n layout(approot,keys)\\n layout(approot/'firmware',fw)\\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\\ndef servicepath(name):\\n return system/name\\ndef no_units():\\n for n in units:\\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\\n for inst in instances:\\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\\ndef verify_unit(inst):\\n template=inst.replace('@e850.','@.')\\n path=servicepath(template)\\n pin(path,app[template])\\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\\n link=system/(folder+'.wants')/inst\\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\\ndef checkunits():\\n for inst in instances:verify_unit(inst)\\ndef live(profile):\\n for p,h in profile.items():\\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\\n  else:ident(P(p),h)\\ndef load_platform(is_trial):\\n layout(original,past);layout(trial,future)\\n pin(trial.parent/'hdmi.py',[27518,\\\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\\\"])\\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\\\n','auth')\\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\\n op['state'](False)\\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\\n return op\\ndef stable(cam,is_trial):\\n safe()\\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\\n cam.idle()\\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\\n for n in roles:\\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\\n if is_trial:\\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\\n need(cmd('systemctl','is-system-running')=='running','system')\\n\\ndef validate(trial_default=False,checked_service=None):\\n diskroot()\\n live(after)\\n ops=load_platform(True)\\n checkunits()\\n appbase(True)\\n prod=module(checked_service or approot/'e850-isp.py')\\n stable(prod.cam,True)\\n prod.inputs()\\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\\n dev=P('/').stat().st_dev\\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596','map')\\n inventory(active,target if trial_default else hashes,dev)\\n inventory(peer,hashes if trial_default else target,dev)\\n mapping=prod.routes()\\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\\n prod.idle_routes(mapping)\\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\\n for root in (prod.cam.HOME,prod.ISP_HOME):\\n  st=(root/'preview.sock').lstat()\\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\\n return prod,ops\\ndef service():\\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\\n data=dict(l.split('=',1) for l in info.splitlines())\\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\\n return data['InvocationID']\\nimport signal,subprocess as sp\\nclientcode=\\\"from pathlib import Path as P\\\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\\\ndef ready():\\\\n start=time.monotonic()\\\\n while True:\\\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\\\n  if all(p.exists() for p in paths):\\\\n   for p in paths:\\\\n    st=p.lstat()\\\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\\\n   return\\\\n  assert time.monotonic()-start<6\\\\n  time.sleep(.05)\\\\ndef launch(app,name,h,flag,code,limit):\\\\n ready()\\\\n p=P('/opt/e850-'+app)\\\\n icon=P(os.environ['HOME'])/'Desktop'/name\\\\n st=icon.lstat()\\\\n assert stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o700\\\\n b=icon.read_bytes()\\\\n assert b==(p/name).read_bytes()\\\\n assert hashlib.sha256(b).hexdigest()==h\\\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\\\n args=shlex.split(line)\\\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\\\n assert job.returncode==0\\\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\\\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\\\\\nfrom pathlib import Path as P\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\ndst.mkdir(0o700)\\\\\\\\nlib=c.CDLL('libX11.so.6')\\\\\\\\nptr=c.c_void_p\\\\\\\\ndef fn(name,restype,*args):\\\\\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\\\\\nclass XImage(c.Structure):\\\\\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\\\\\ndef pixels(panel):\\\\\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\\\\\n d=op(None)\\\\\\\\n assert d\\\\\\\\n try:\\\\\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\\\\\n  assert p\\\\\\\\n  try:\\\\\\\\n   x=XImage.from_address(p)\\\\\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\\\\\n   rgb=bytearray(640*480*3)\\\\\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\\\\\n   return b'P6\\\\\\\\\\\\\\\\n640 480\\\\\\\\\\\\\\\\n255\\\\\\\\\\\\\\\\n'+bytes(rgb)\\\\\\\\n  finally:dispose(p)\\\\\\\\n finally:close(d)\\\\\\\\nframes=[]\\\\\\\\nsamples={}\\\\\\\\nmissed={}\\\\\\\\noriginal=tk.Tk.update_idletasks\\\\\\\\nphoto=tk.PhotoImage.__init__\\\\\\\\ndef newphoto(self,*a,**kw):\\\\\\\\n photo(self,*a,**kw)\\\\\\\\n self.proof=kw.get('data')\\\\\\\\ninit=tk.Tk.__init__\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw)\\\\\\\\n self.after(10000,self.quit)\\\\\\\\ntk.Tk.__init__=safe\\\\\\\\ndef update(window):\\\\\\\\n original(window)\\\\\\\\n assert window.title()=='OV5647 ISP'\\\\\\\\n panel,=window.winfo_children()\\\\\\\\n frames.append(time.monotonic_ns())\\\\\\\\n n=len(frames)\\\\\\\\n if n==1:\\\\\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n  window.after(4000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\\\\\n if n in (4,24,48):\\\\\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\\\\\n  window.winfo_pointerxy()\\\\\\\\n  b=pixels(panel)\\\\\\\\n  samples[n]=b\\\\\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\\\\\ntk.PhotoImage.__init__=newphoto\\\\\\\\ntk.Tk.update_idletasks=update\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntry:\\\\\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\\\\\n except SystemExit as e:assert e.code==0\\\\\\\\nfinally:\\\\\\\\n for n,b in missed.items():\\\\\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\\\\\n for n,b in samples.items():\\\\\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\\\\\nassert len(frames)>=35 and 3_650_000_000<=frames[-1]-frames[0]<6_000_000_000\\\\\\\\nassert len(samples)==len(set(samples.values()))==3\\\\\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\\\\\",15)\\\\nready()\\\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\\\\\"from pathlib import Path as P\\\\\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntimes=[]\\\\\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\\\\\ndef notice(self,*a,**kw):\\\\\\\\n result=show(self,*a,**kw)\\\\\\\\n if kw.get('image'):\\\\\\\\n  times.append(time.monotonic_ns())\\\\\\\\n  if len(times)==1:\\\\\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n   w=self.master\\\\\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\\\\\n return result\\\\\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\\\\\nexcept SystemExit as e:assert e.code==0\\\\\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\\\\\",14)\\\\nready()\\\\nprint('CLIENT_RETURNED',flush=True)\\\"\\ndef client(nonce):\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\\ndef deploy_fix():\\n orig=approot/'e850-isp.py'\\n newpin=[19690,\\\"973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453\\\"]\\n saved=approot/'e850-isp.py.orig-ac358ea4'\\n stage=approot/'.e850-isp-973f74b2.py'\\n inbox=P('/dev/shm/e850-boot-973f74b244e7ff9d')\\n st=inbox.lstat()\\n need(inbox.resolve(strict=True)==inbox and stat.S_ISDIR(st.st_mode) and st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o700,'input dir')\\n source=inbox/'payload';st=source.lstat()\\n need(st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o600,'delivery')\\n data=checked(source,newpin[1],newpin[0])\\n compile(data,'updated service','exec')\\n diskroot()\\n checkunits()\\n appbase(True)\\n live(after)\\n need(not os.path.lexists(saved) and not os.path.lexists(stage),'stage conflict')\\n old=pin(orig,app[orig.name])\\n before=service()\\n prior=s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'existing client')\\n finish_file(stage,data,0o600)\\n syncdir(approot)\\n need(pin(stage,newpin)==data,'readback')\\n prod,ops=validate(checked_service=stage)\\n need(prod.idle_routes(prod.routes())==139,'unexpected initial CSI state')\\n with contextlib.ExitStack() as stack:\\n  mon=prod.Monitor(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\\n  mon.attach()\\n  finish_file(saved,old,0o600)\\n  syncdir(approot)\\n  stable(prod.cam,True)\\n  need(pin(saved,app[orig.name])==pin(orig,app[orig.name])==old and pin(stage,newpin)==data and before==service(),'changed')\\n  mon.drain(False)\\n  s.run(['systemctl','stop',*instances[::-1]],check=True,timeout=22)\\n  for name in instances:\\n   need(cmd('systemctl','show',name,'-p','ActiveState','--value')=='inactive','stop '+name)\\n  for d in (prod.cam.HOME,prod.ISP_HOME):need(not os.path.lexists(d/'preview.sock'),'listener still present')\\n  prod.cam.idle()\\n  prod.idle_routes(prod.routes())\\n  safe()\\n  mon.drain(False)\\n  need(pin(orig,app[orig.name])==old and pin(stage,newpin)==data,'stale')\\n  os.replace(stage,orig);syncdir(approot)\\n  app[orig.name]=newpin\\n  after[str(orig)]=newpin[1]\\n  appbase(True)\\n  live(after)\\n  mon.drain(False)\\n  s.run(['systemctl','start',*instances],check=True,timeout=15)\\n  for _ in range(80):\\n   mon.drain(False)\\n   if all((d/'preview.sock').is_socket() for d in (prod.cam.HOME,prod.ISP_HOME)):break\\n   time.sleep(.1)\\n  else:raise RuntimeError('listener start')\\n  need(service()!=before,'stale broker')\\n  report('STAGE_SERVICE_READY '+str(mon.last))\\ndef checked_boot(limit):\\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\\n need(len(sys.argv)==4 and sys.argv[1]=='check' and sys.argv[2]==expected,'args')\\n root=P(__file__).parent\\n owned(root)\\n nonce=root.name[-12:]\\n need(re.fullmatch('[a-f0-9]{12}',nonce) and root==P('/run/e850-check-'+nonce),'location')\\n need(time.monotonic()+70<limit,'precheck deadline')\\n deploy_fix()\\n prod,ops=validate()\\n before=service()\\n need(sha(clientcode.encode())=='12c29d2f7fa038228c91cedc4306fa0e5378eba17ff3ab334c98ee5a8e0fe89e','client hash')\\n def messages():\\n  return s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\\n prior=messages()\\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'listener history')\\n with contextlib.ExitStack() as stack:\\n  log=stack.enter_context((root/'continuity.kmsg').open('xb',buffering=0))\\n  class Watch(prod.Monitor):\\n   def inspect(self,record,collect):\\n    need(log.write(record)==len(record),'evidence')\\n    super().inspect(record,collect)\\n  mon=Watch(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\\n  mon.attach()\\n  initial=mon.last\\n  report('STAGE_READY '+str(initial))\\n  need(time.monotonic()+40<limit,'deadline')\\n  safe()\\n  child=client(nonce)\\n  try:\\n   while child.poll() is None:\\n    mon.drain(False)\\n    need(time.monotonic()+10<limit,'viewer time')\\n    time.sleep(.04)\\n   out,_=child.communicate(timeout=2)\\n  finally:\\n   if child.poll() is None:\\n    os.killpg(child.pid,signal.SIGTERM)\\n    child.wait(timeout=4)\\n  (root/'display.txt').write_bytes(out)\\n  for row in out.splitlines():\\n   if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',row):report('STAGE_'+row.decode())\\n  mon.drain(False)\\n  lines=messages()\\n  (root/'service.txt').write_bytes(lines)\\n  need(lines.startswith(prior) and b'Traceback' not in lines,'service journal')\\n  rows=lines[len(prior):].splitlines()\\n  for row in rows:\\n   if re.fullmatch(rb'(?:ISP_RELEASED|RELEASED|CSI_ROUTED|CAM_REQUEST|CAM_RELEASE|CAMERA_READY) [0-9., \\\\[\\\\]]+',row):report('STAGE_'+row.decode())\\n  need(child.returncode==0 and b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'viewer')\\n  need([r.split()[0] for r in rows if r.startswith((b'ISP_RELEASED ',b'RELEASED ',b'CAMERA_READY '))]==[b'ISP_RELEASED',b'CAMERA_READY',b'RELEASED',b'CAMERA_READY'],'sessions')\\n  need(rows.count(b'CSI_ROUTED 139 4')==1,'first IRQ registration')\\n  need(service()==before,'changed owner')\\n  validate()\\n  mon.drain(False)\\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak)+' '+sha((root/'continuity.kmsg').read_bytes()))\\nif __name__=='__main__':\\n try:checked_boot(float(sys.argv[3]))\\n except Exception as exc:\\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\\n  report('TRIAL_STOP '+trace+' '+msg[:96])\\n  raise\"\nassert not any(x in pr for x in (\"'systemctl','reboot'\",\"'poweroff'\",\"renameat2\",\"os.system(\"))\nassert not any(x in pr for x in (\"'systemctl','poweroff'\",'--activate','saveenv','rmmod','insmod'))\ncompile(pr,'pair-boot','exec')\nprint('TARGET',len(pr),digest(pr.encode()))\nimport gzip,base64\nraw=pr.encode()\nassert digest(raw)=='33ef9dd6da183395c92d7cd4e802a6040bb954b4c7fa5c496f09ebd333770f7c'\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-check-'+token+'/check.py'\njob='e850-isp-check-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {digest(raw)} && systemd-run --unit={job} --property=RuntimeMaxSec=120 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} check {boot} $(($(cut -d. -f1 /proc/uptime)+100))')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*9)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^STAGE_|^ARCHIVED_FAILURES|^TRIAL_STOP|^Temperature|^PREBOOT_CHECK|^RuntimeError|^AssertionError'|tail -22|cut -c1-182|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('CHECK_ONLY',token)\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\ntry:\n rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nexcept subprocess.TimeoutExpired as exc:\n rc,count=124,len(lines)\n stdout=(exc.stdout or b'').rpartition(b'\\n')[0]+b'\\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\\n'\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nassert any(t.startswith('JOB:PREBOOT_CHECK_OK_') for t in res['details'])\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' check {boot} $(' in job and job.count('systemd-run')==1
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
  result=sp.run(['bash','-c',job],timeout=140)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 17:50 KST 결과

6e7eff7 수정본의 개인 RAM 전송에서 19690 B와 원본 해시가 일치했다. 원본을 별도로 보존하고 카메라 서비스만 교체한 뒤 처음 여는 ISP와 이어지는 RAW 반환을 검증한다. 현재 부팅 96c3959e, 원본 ac358ea4, 수정본 973f74b2. 활성 서비스의 미사용 확인과 새 코드의 실제 모듈 결합, 온도·로그 연속성, 정지·시작, 복구 사본 생성과 기존 파일 불변 조건을 검사한다. WSL에서 실제 두 소스와 파일 교체 성공 및 여덟 실패를 모의 검증했다. 대상 28527 B SHA256 33ef9dd6da183395c92d7cd4e802a6040bb954b4c7fa5c496f09ebd333770f7c, FTDI 수신 전용과 ACM 45개 최대 912 B. 카메라만 잠시 중지한다. 실물 변경 및 촬영은 이 시점에 실행 전이다.

### 이전 임시 점검 일치와 무관한 실패 구분

WSL Ubuntu · SHA256 `b92d878fc5e4883a5805f83438c28b0af33625bdf0c03312eaac3b532232f963`

```bash
python3 -IB - <<'PY'
import tempfile,sys,os,subprocess as sp,hashlib
from pathlib import Path as P
from unittest.mock import patch
source="import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\nfrom pathlib import Path as P\nos.umask(0o077)\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\ndef need(ok,err):\n if not ok:raise RuntimeError(err)\ndef read(p):return P(p).read_text().strip()\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef checked(p,h,n):\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\n  st=os.fstat(f.fileno())\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'content '+p.name)\n  return b\ndef owned(p):\n st=p.lstat()\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\ndef syncdir(p):\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n try:os.fsync(fd)\n finally:os.close(fd)\n\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\ndef report(msg):\n import syslog\n syslog.openlog('e850-isp-boot')\n syslog.syslog(syslog.LOG_NOTICE,msg)\n print(msg,flush=True)\n\ndef pair_inventory(d,hashes,mode,dev):\n    def checkdir(p):\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\n    checkdir(d)\n    names=set(hashes)\n    sub={k.split('/')[0] for k in names if '/' in k}\n    for n in sub:checkdir(d/n)\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\n    for n,h in hashes.items():\n        p=d/n\n        s=p.lstat()\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\n\n\n\ndef finish_file(p,b,mode):\n with p.open('xb') as f:\n  need(f.write(b)==len(b),'short_'+p.name)\n  f.flush()\n  os.fchmod(f.fileno(),mode)\n  os.fsync(f.fileno())\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\n\nactive=P('/boot/e850-r3-tmu-trial')\npeer=P('/boot/e850-isp-ems-f0f430e3')\napproot=P('/opt/e850-isp')\noldapp=P('/opt/e850-camera')\noriginal=P('/opt/e850-ov-4796ad7d/platform')\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\nsystem=P('/etc/systemd/system')\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\nexpected='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\noriginal_start='b1be712091e7a6ff8237f91dda5ed87c7408bab057375ea88f71f818dc2d3a7c'\nhashes={\"boot-identity.json\":\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\",\"core/core.sh\":\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\",\"core/deps.txt\":\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\",\"core/ems.ko\":\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\",\"core/exynos_acme.ko\":\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\",\"core/exynos_dm.ko\":\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\",\"core/exynos_thermal.ko\":\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\",\"core/freq_qos_tracer.ko\":\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\",\"core/sha256.txt\":\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\",\"debian-check.py\":\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\",\"dvs.dtb\":\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\",\"dvs/fimc-is.ko.xz\":\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\",\"dvs/is-cis-s5krc1s.ko.xz\":\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\",\"module-graph.json\":\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\",\"ov5647-cap.py\":\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\",\"ov5647.before-i2c.dtb\":\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\",\"ov5647.dtb\":\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\",\"smsc95xx.ko\":\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\",\"trial-boot-plan.json\":\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\",\"trial-initramfs.cpio.gz\":\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\"}\nchanges={\"trial-initramfs.cpio.gz\":[2764600,\"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3\"],\"core/ems.ko\":[1058344,\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\"],\"core/sha256.txt\":[402,\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\"],\"boot-identity.json\":[613,\"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826\"],\"trial-boot-plan.json\":[1039,\"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7\"]}\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\napp={\"e850-isp.py\":[17538,\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\"],\"e850-preview.py\":[17038,\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\"],\"e850-camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"e850_ov5647_color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"],\"e850_isp_stream.py\":[7810,\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\"],\"install-icon.py\":[2024,\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\"],\"OV5647-ISP.desktop\":[260,\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\"],\"e850-isp@.service\":[466,\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\"],\"e850-isp-icon@.service\":[574,\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\"],\"e850-ov-raw-pair.py\":[2767,\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\"],\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"]}\nfw={\"is_lib.bin\":[5581712,\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\"],\"is_rta.bin\":[2496320,\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"]}\npast={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[523,\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\"],\"fimc-is.ko\":[7658024,\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\"],\"is-cis-ov5647.ko\":[32688,\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nfuture={\"authorized\":[25,\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\"],\"e850-platform.service\":[533,\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\"],\"fimc-is.ko\":[7659424,\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\"],\"is-cis-ov5647.ko\":[38448,\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\"],\"snapshot.ko\":[17224,\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\"],\"startup-plan.json\":[28155,\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\"],\"startup.py\":[10478,\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\"]}\nbefore={\"/etc/systemd/system/e850-platform.service\":\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\",\"/opt/e850-hdmi-init/startup.py\":\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\"}\nafter={\"/etc/systemd/system/e850-platform.service\":\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\",\"/opt/e850-hdmi-init/startup.py\":\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\",\"/opt/e850-camera/e850-camera.py\":\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\",\"/opt/e850-isp/e850-isp.py\":\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\",\"/sys/module/ems/notes/.note.gnu.build-id\":\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\",\"/sys/module/fimc_is/notes/.note.gnu.build-id\":\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\",\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\":\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\"}\nunits=['e850-isp@.service','e850-isp-icon@.service']\ninstances=[k.replace('@.','@e850.') for k in units]\nroles=['e850-camera@e850','e850-camera-icon@e850']\ndef pin(p,row):\n owned(p);return checked(p,row[1],row[0])\ndef layout(p,items):\n owned(p)\n for k,v in items.items():pin(p/k,v)\ndef ident(p,h):\n owned(p)\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\ndef safe():\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\ndef diskroot():\n safe()\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\n  need(not os.path.lexists(p),'another trial')\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\n owned(active.parent)\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\ndef inventory(d,rows,dev):\n need(len(rows)==20 and len(hashes)==20,'count')\n pair_inventory(d,rows,0o755,dev)\ndef module(p):\n spec=importlib.util.spec_from_file_location('local_camera',p)\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\n return mod\ndef appbase(staged):\n keys=dict(app)\n if not staged:keys['e850-isp.py']=[17381,\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\"]\n layout(approot,keys)\n layout(approot/'firmware',fw)\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\ndef servicepath(name):\n return system/name\ndef no_units():\n for n in units:\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\n for inst in instances:\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\ndef verify_unit(inst):\n template=inst.replace('@e850.','@.')\n path=servicepath(template)\n pin(path,app[template])\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\n link=system/(folder+'.wants')/inst\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\ndef checkunits():\n for inst in instances:verify_unit(inst)\ndef live(profile):\n for p,h in profile.items():\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\n  else:ident(P(p),h)\ndef load_platform(is_trial):\n layout(original,past);layout(trial,future)\n pin(trial.parent/'hdmi.py',[27518,\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\"])\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\n','auth')\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\n op['state'](False)\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\n return op\ndef stable(cam,is_trial):\n safe()\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\n cam.idle()\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\n for n in roles:\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\n if is_trial:\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\n need(cmd('systemctl','is-system-running')=='running','system')\n\ndef validate(trial_default=False,checked_service=None):\n diskroot()\n live(after)\n ops=load_platform(True)\n checkunits()\n appbase(True)\n prod=module(checked_service or approot/'e850-isp.py')\n stable(prod.cam,True)\n prod.inputs()\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\n dev=P('/').stat().st_dev\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596','map')\n inventory(active,target if trial_default else hashes,dev)\n inventory(peer,hashes if trial_default else target,dev)\n mapping=prod.routes()\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\n prod.idle_routes(mapping)\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\n for root in (prod.cam.HOME,prod.ISP_HOME):\n  st=(root/'preview.sock').lstat()\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\n return prod,ops\ndef service():\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\n data=dict(l.split('=',1) for l in info.splitlines())\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\n return data['InvocationID']\nimport signal,subprocess as sp\nclientcode=\"from pathlib import Path as P\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\ndef ready():\\n start=time.monotonic()\\n while True:\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\n  if all(p.exists() for p in paths):\\n   for p in paths:\\n    st=p.lstat()\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\n   return\\n  assert time.monotonic()-start<6\\n  time.sleep(.05)\\ndef launch(app,name,h,flag,code,limit):\\n ready()\\n p=P('/opt/e850-'+app)\\n icon=P(os.environ['HOME'])/'Desktop'/name\\n st=icon.lstat()\\n assert stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o700\\n b=icon.read_bytes()\\n assert b==(p/name).read_bytes()\\n assert hashlib.sha256(b).hexdigest()==h\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\n args=shlex.split(line)\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\n assert job.returncode==0\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\nmissed={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ninit=tk.Tk.__init__\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw)\\\\n self.after(10000,self.quit)\\\\ntk.Tk.__init__=safe\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n==1:\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n  window.after(4000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\n if n in (4,24,48):\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\n  window.winfo_pointerxy()\\\\n  b=pixels(panel)\\\\n  samples[n]=b\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\nsys.argv=sys.argv[2:]\\\\ntry:\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\n except SystemExit as e:assert e.code==0\\\\nfinally:\\\\n for n,b in missed.items():\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\nassert len(frames)>=35 and 3_650_000_000<=frames[-1]-frames[0]<6_000_000_000\\\\nassert len(samples)==len(set(samples.values()))==3\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\",15)\\nready()\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\"from pathlib import Path as P\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\nsource=P(sys.argv[2])\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\nsys.argv=sys.argv[2:]\\\\ntimes=[]\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\ndef safe(self,*a,**kw):\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\ndef notice(self,*a,**kw):\\\\n result=show(self,*a,**kw)\\\\n if kw.get('image'):\\\\n  times.append(time.monotonic_ns())\\\\n  if len(times)==1:\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\n   w=self.master\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\n return result\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\nexcept SystemExit as e:assert e.code==0\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\",14)\\nready()\\nprint('CLIENT_RETURNED',flush=True)\"\ndef client(nonce):\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\ndef prior_checks():\n known={'c9bb19eb1281':('749b03349a4e8e529b6beb7d93b0f50f1e9a408776e972b6aa9af054fd9420a7','TRIAL_STOP 266.219.195.189.160.59.1059.1045 FileNotFoundError','/proc/irq/139/smp_affinity_list'),\n        'b76a22d11a5c':('33ef9dd6da183395c92d7cd4e802a6040bb954b4c7fa5c496f09ebd333770f7c','TRIAL_STOP 326.277.236.185.176.25.466.571 CalledProcessError','is-system-running')}\n ids={f'e850-isp-check-{k}.service' for k in known}\n def failed():\n  return {line.split()[0] for line in cmd('systemctl','list-units','--state=failed','--all','--no-legend','--plain','--no-pager').splitlines()}\n existing=failed()\n report('STAGE_FAILED_SET '+str(len(existing))+' '+str(existing==ids))\n need(existing==ids,'failed unit set')\n for token,(digest,marker,why) in known.items():\n  name='e850-isp-check-'+token+'.service'\n  path=P('/run/e850-check-'+token)/'check.py'\n  ident(path,digest)\n  values=cmd('systemctl','show',name,'--property=ActiveState,Transient,Result,ExecMainStatus,SubState')\n  need(set(values.splitlines())=={'ActiveState=failed','Transient=yes','Result=exit-code','ExecMainStatus=1','SubState=failed'},'failed state '+token)\n  data=s.check_output(['journalctl','-b','-u',name,'-o','cat','--no-pager'],timeout=5)\n  need(data.count(marker.encode())>=1 and why.encode() in data and not any(x in data for x in (b'STAGE_SERVICE_READY',b'STAGE_READY',b'PREBOOT_CHECK_OK',b'ISP_RELEASED',b'TimeoutExpired')),'journal '+token)\n  finish_file(P(__file__).parent/(token+'.log'),data,0o600)\n  report('ARCHIVED_FAILURES '+token+' '+sha(data))\n need(failed()==ids,'new failed units')\n s.run(['systemctl','reset-failed',*sorted(ids)],check=True,timeout=6)\n need(not failed() and cmd('systemctl','is-system-running')=='running','other failed units')\ndef deploy_fix():\n orig=approot/'e850-isp.py'\n newpin=[19690,\"973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453\"]\n saved=approot/'e850-isp.py.orig-ac358ea4'\n stage=approot/'.e850-isp-973f74b2.py'\n inbox=P('/dev/shm/e850-boot-973f74b244e7ff9d')\n st=inbox.lstat()\n need(inbox.resolve(strict=True)==inbox and stat.S_ISDIR(st.st_mode) and st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o700,'input dir')\n source=inbox/'payload';st=source.lstat()\n need(st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o600,'delivery')\n data=checked(source,newpin[1],newpin[0])\n compile(data,'updated service','exec')\n diskroot()\n checkunits()\n appbase(True)\n live(after)\n need(not os.path.lexists(saved) and pin(stage,newpin)==data,'stage conflict')\n old=pin(orig,app[orig.name])\n before=service()\n prior=s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'existing client')\n prior_checks()\n need(pin(stage,newpin)==data,'readback')\n prod,ops=validate(checked_service=stage)\n need(prod.idle_routes(prod.routes())==139,'unexpected initial CSI state')\n with contextlib.ExitStack() as stack:\n  mon=prod.Monitor(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\n  mon.attach()\n  finish_file(saved,old,0o600)\n  syncdir(approot)\n  stable(prod.cam,True)\n  need(pin(saved,app[orig.name])==pin(orig,app[orig.name])==old and pin(stage,newpin)==data and before==service(),'changed')\n  mon.drain(False)\n  s.run(['systemctl','stop',*instances[::-1]],check=True,timeout=22)\n  for name in instances:\n   need(cmd('systemctl','show',name,'-p','ActiveState','--value')=='inactive','stop '+name)\n  for d in (prod.cam.HOME,prod.ISP_HOME):need(not os.path.lexists(d/'preview.sock'),'listener still present')\n  prod.cam.idle()\n  prod.idle_routes(prod.routes())\n  safe()\n  mon.drain(False)\n  need(pin(orig,app[orig.name])==old and pin(stage,newpin)==data,'stale')\n  os.replace(stage,orig);syncdir(approot)\n  app[orig.name]=newpin\n  after[str(orig)]=newpin[1]\n  appbase(True)\n  live(after)\n  mon.drain(False)\n  s.run(['systemctl','start',*instances],check=True,timeout=15)\n  for _ in range(80):\n   mon.drain(False)\n   if all((d/'preview.sock').is_socket() for d in (prod.cam.HOME,prod.ISP_HOME)):break\n   time.sleep(.1)\n  else:raise RuntimeError('listener start')\n  need(service()!=before,'stale broker')\n  report('STAGE_SERVICE_READY '+str(mon.last))\ndef checked_boot(limit):\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\n need(len(sys.argv)==4 and sys.argv[1]=='check' and sys.argv[2]==expected,'args')\n root=P(__file__).parent\n owned(root)\n nonce=root.name[-12:]\n need(re.fullmatch('[a-f0-9]{12}',nonce) and root==P('/run/e850-check-'+nonce),'location')\n need(time.monotonic()+70<limit,'precheck deadline')\n deploy_fix()\n prod,ops=validate()\n before=service()\n need(sha(clientcode.encode())=='12c29d2f7fa038228c91cedc4306fa0e5378eba17ff3ab334c98ee5a8e0fe89e','client hash')\n def messages():\n  return s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\n prior=messages()\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'listener history')\n with contextlib.ExitStack() as stack:\n  log=stack.enter_context((root/'continuity.kmsg').open('xb',buffering=0))\n  class Watch(prod.Monitor):\n   def inspect(self,record,collect):\n    need(log.write(record)==len(record),'evidence')\n    super().inspect(record,collect)\n  mon=Watch(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\n  mon.attach()\n  initial=mon.last\n  report('STAGE_READY '+str(initial))\n  need(time.monotonic()+40<limit,'deadline')\n  safe()\n  child=client(nonce)\n  try:\n   while child.poll() is None:\n    mon.drain(False)\n    need(time.monotonic()+10<limit,'viewer time')\n    time.sleep(.04)\n   out,_=child.communicate(timeout=2)\n  finally:\n   if child.poll() is None:\n    os.killpg(child.pid,signal.SIGTERM)\n    child.wait(timeout=4)\n  (root/'display.txt').write_bytes(out)\n  for row in out.splitlines():\n   if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',row):report('STAGE_'+row.decode())\n  mon.drain(False)\n  lines=messages()\n  (root/'service.txt').write_bytes(lines)\n  need(lines.startswith(prior) and b'Traceback' not in lines,'service journal')\n  rows=lines[len(prior):].splitlines()\n  for row in rows:\n   if re.fullmatch(rb'(?:ISP_RELEASED|RELEASED|CSI_ROUTED|CAM_REQUEST|CAM_RELEASE|CAMERA_READY) [0-9., \\[\\]]+',row):report('STAGE_'+row.decode())\n  need(child.returncode==0 and b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'viewer')\n  need([r.split()[0] for r in rows if r.startswith((b'ISP_RELEASED ',b'RELEASED ',b'CAMERA_READY '))]==[b'ISP_RELEASED',b'CAMERA_READY',b'RELEASED',b'CAMERA_READY'],'sessions')\n  need(rows.count(b'CSI_ROUTED 139 4')==1,'first IRQ registration')\n  need(service()==before,'changed owner')\n  validate()\n  mon.drain(False)\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak)+' '+sha((root/'continuity.kmsg').read_bytes()))\nif __name__=='__main__':\n try:\n  checked_boot(float(sys.argv[3]))\n  print('RESULT_OK',flush=True)\n except Exception as exc:\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\n  report('TRIAL_STOP '+trace+' '+msg[:96])\n  raise"
g={'__name__':'tests'}
exec(compile(source,'repair','exec'),g)
def run(err):
 names=['e850-isp-check-'+t+'.service' for t in ('c9bb19eb1281','b76a22d11a5c')]
 out=[]
 with tempfile.TemporaryDirectory() as d:
  def cmd(*a):
   if a[1]=='list-units':
    if out:return 'other.service' if err=='late' else ''
    return '\n'.join(names)+('\ne850-wifi.service' if err=='other' else '')
   if a[1]=='show':
    assert a[2] in names
    return 'ActiveState=failed\nTransient=yes\nResult=exit-code\nExecMainStatus='+('9' if err=='exit' else '1')+'\nSubState=failed'
   assert a[1]=='is-system-running'
   return 'running'
  def logs(a,**kw):
   text='TRIAL_STOP 266.219.195.189.160.59.1059.1045 FileNotFoundError\n/proc/irq/139/smp_affinity_list' if names[0] in a else 'TRIAL_STOP 326.277.236.185.176.25.466.571 CalledProcessError\nis-system-running'
   return (('spoof' if err=='cause' else text)+('STAGE_READY' if err=='camera' else '')).encode()
  def action(a,**kw):
   assert a==['systemctl','reset-failed',*sorted(names)]
   assert len(list(P(d).glob('*.log')))==2
   out.append('done')
  def identity(p,h):
   if err=='source':raise RuntimeError('source')
  with patch.dict(g,cmd=cmd,__file__=d+'/apply',ident=identity,report=lambda x:None),patch.object(sp,'run',action),patch.object(sp,'check_output',logs):
   try:g['prior_checks']()
   except RuntimeError:assert err
   else:assert not err
   assert len(out)==int(err in ('','late'))
for e in ('','other','exit','cause','camera','source','late'):run(e)
print('EXACT_TRANSIENT_RESULTS_OK positive, six negative')
PY
```

### 보존한 임시 파일로 서비스 교체 재개 및 최초 실행 검증

WSL Ubuntu · SHA256 `6fe395b178faf80f1daddadae601797ba7360ef4290b086085e0feb5050b6f58`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+155\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\ndef digest(b):return hashlib.sha256(b).hexdigest()\npr=\"import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time\\nfrom pathlib import Path as P\\nos.umask(0o077)\\nos.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'\\ndef need(ok,err):\\n if not ok:raise RuntimeError(err)\\ndef read(p):return P(p).read_text().strip()\\ndef sha(b):return hashlib.sha256(b).hexdigest()\\ndef checked(p,h,n):\\n with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:\\n  st=os.fstat(f.fileno())\\n  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)\\n  b=f.read(n+1)\\n  need(len(b)==n and sha(b)==h,'content '+p.name)\\n  return b\\ndef owned(p):\\n st=p.lstat()\\n need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)\\ndef syncdir(p):\\n fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\\n try:os.fsync(fd)\\n finally:os.close(fd)\\n\\nimport re,traceback,tempfile,fcntl,json,importlib.util,contextlib\\ndef cmd(*a):return s.check_output(a,text=True,timeout=6).strip()\\nenvsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'\\ndef report(msg):\\n import syslog\\n syslog.openlog('e850-isp-boot')\\n syslog.syslog(syslog.LOG_NOTICE,msg)\\n print(msg,flush=True)\\n\\ndef pair_inventory(d,hashes,mode,dev):\\n    def checkdir(p):\\n        s=p.lstat()\\n        need(p.resolve(strict=True)==p and p.is_dir() and s.st_dev==dev and\\n             (s.st_uid,s.st_gid,s.st_mode&0o7777)==(0,0,mode) and not os.listxattr(p),'directory metadata '+p.name)\\n    checkdir(d)\\n    names=set(hashes)\\n    sub={k.split('/')[0] for k in names if '/' in k}\\n    for n in sub:checkdir(d/n)\\n    need({p.relative_to(d).as_posix() for p in d.rglob('*')}==names|sub,'directory inventory '+d.name)\\n    for n,h in hashes.items():\\n        p=d/n\\n        s=p.lstat()\\n        need(p.resolve(strict=True)==p and p.is_file() and s.st_dev==dev and\\n             (s.st_uid,s.st_gid,s.st_nlink,s.st_mode&0o7777)==(0,0,1,0o644) and\\n             not os.listxattr(p) and hashlib.sha256(p.read_bytes()).hexdigest()==h,'peer identity '+n)\\n\\n\\n\\ndef finish_file(p,b,mode):\\n with p.open('xb') as f:\\n  need(f.write(b)==len(b),'short_'+p.name)\\n  f.flush()\\n  os.fchmod(f.fileno(),mode)\\n  os.fsync(f.fileno())\\n need(p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==mode,'file_'+p.name)\\n\\nactive=P('/boot/e850-r3-tmu-trial')\\npeer=P('/boot/e850-isp-ems-f0f430e3')\\napproot=P('/opt/e850-isp')\\noldapp=P('/opt/e850-camera')\\noriginal=P('/opt/e850-ov-4796ad7d/platform')\\ntrial=P('/opt/e850-isp-32dcebb7-dc79716a')/'platform'\\nsystem=P('/etc/systemd/system')\\ninbox=P('/dev/shm/e850-boot-41bc629146759d19')\\nexpected='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'\\noriginal_start='b1be712091e7a6ff8237f91dda5ed87c7408bab057375ea88f71f818dc2d3a7c'\\nhashes={\\\"boot-identity.json\\\":\\\"a2088f3d8c6a5a83830fa463c15b22cbe285f1b2af0560d5f3684441154c5828\\\",\\\"core/core.sh\\\":\\\"dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c\\\",\\\"core/deps.txt\\\":\\\"458856372c82b562b8a12b34f12a6aa970cbfd885857f702dbbff3e447ea1bc1\\\",\\\"core/ems.ko\\\":\\\"5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5\\\",\\\"core/exynos_acme.ko\\\":\\\"b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44\\\",\\\"core/exynos_dm.ko\\\":\\\"c81192b501ef69d23b3fe07c794890c2f41767107d481692f5b1053648dc3166\\\",\\\"core/exynos_thermal.ko\\\":\\\"f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad\\\",\\\"core/freq_qos_tracer.ko\\\":\\\"f689fc5a9acec7eb4ffaf832447ab6d4845725cfb5b2f2d81f53c140629ff422\\\",\\\"core/sha256.txt\\\":\\\"f2decb6c46d9d161be631ef7a31ad00510b827e81d2a13892cbabd86c989d56e\\\",\\\"debian-check.py\\\":\\\"cc599b668440cf2ec365961c6e07f88282cfb0e9d33a898b5d9d3f8ec7514f02\\\",\\\"dvs.dtb\\\":\\\"1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8\\\",\\\"dvs/fimc-is.ko.xz\\\":\\\"57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe\\\",\\\"dvs/is-cis-s5krc1s.ko.xz\\\":\\\"1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1\\\",\\\"module-graph.json\\\":\\\"2a9cd4019e367212042990c150736e982fec64568a0797bf8a6464ee660776fb\\\",\\\"ov5647-cap.py\\\":\\\"d6db109452ea2a166108a3a06111950cbbcf4611de0b76167d3b98c1d32f4609\\\",\\\"ov5647.before-i2c.dtb\\\":\\\"e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41\\\",\\\"ov5647.dtb\\\":\\\"30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af\\\",\\\"smsc95xx.ko\\\":\\\"5b0661809a3fd5ab102371510a7637fb73d7bb874dda367b8a3b30fd13845e45\\\",\\\"trial-boot-plan.json\\\":\\\"d87e8f6b4db46aeafeda022ee7d9e6ed7c2a792508b17547c6651a44634539e6\\\",\\\"trial-initramfs.cpio.gz\\\":\\\"b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643\\\"}\\nchanges={\\\"trial-initramfs.cpio.gz\\\":[2764600,\\\"f0f430e39623ec1d4eb763406d20939634a3e8ca74d2b0fd025095af298afaf3\\\"],\\\"core/ems.ko\\\":[1058344,\\\"15a52fb7ac536cf4463e4a7a69089592b0939dab90538c2467be0196120e19ae\\\"],\\\"core/sha256.txt\\\":[402,\\\"12abeb13319ec6669831e1b7b67e4c64b0b828964d4f596a6ae6886f7e47a06c\\\"],\\\"boot-identity.json\\\":[613,\\\"ef3ede8b65dfa1b2148affec267733451cdc5a012fce52bf924ab9d41c552826\\\"],\\\"trial-boot-plan.json\\\":[1039,\\\"09680da9057c945dc47c34624a20fcb4aea50506853046835333f7f0674f02f7\\\"]}\\ntarget={**hashes,**{k:v[1] for k,v in changes.items()}}\\napp={\\\"e850-isp.py\\\":[17538,\\\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\\\"],\\\"e850-preview.py\\\":[17038,\\\"7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8\\\"],\\\"e850-camera.py\\\":[19487,\\\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\\\"],\\\"e850_ov5647_color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"],\\\"e850_isp_stream.py\\\":[7810,\\\"59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e\\\"],\\\"install-icon.py\\\":[2024,\\\"18ba3c3d0a4385c2fd0583a593e2fa24cd6d2bed52e22dae5e42d856f1d479fa\\\"],\\\"OV5647-ISP.desktop\\\":[260,\\\"c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3\\\"],\\\"e850-isp@.service\\\":[466,\\\"436fe9525423254d850f2df24df146762a698adc52e0151521097072118222ff\\\"],\\\"e850-isp-icon@.service\\\":[574,\\\"685ce0388800c3606c0cdab1e989c89ababd5755c4cb53fcd537381b7c792bbe\\\"],\\\"e850-ov-raw-pair.py\\\":[2767,\\\"66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4\\\"],\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"e850-nv12.so\\\":[69144,\\\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\\\"]}\\nfw={\\\"is_lib.bin\\\":[5581712,\\\"86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968\\\"],\\\"is_rta.bin\\\":[2496320,\\\"7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137\\\"],\\\"setfile_ov5647.bin\\\":[656956,\\\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\\\"]}\\npast={\\\"authorized\\\":[25,\\\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\\\"],\\\"e850-platform.service\\\":[523,\\\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\\\"],\\\"fimc-is.ko\\\":[7658024,\\\"4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b\\\"],\\\"is-cis-ov5647.ko\\\":[32688,\\\"4796ad7d3fabf2a1b43bbc07d79c91ac0bce118b6b330993b6d9d01f0183adde\\\"],\\\"snapshot.ko\\\":[17224,\\\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\\\"],\\\"startup-plan.json\\\":[28155,\\\"ded111eed2c85b3d94c45a47477254595b0cfbd67cf9f4e88b5863acf694ac2c\\\"],\\\"startup.py\\\":[10478,\\\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\\\"]}\\nfuture={\\\"authorized\\\":[25,\\\"eadd3962ab87ac9a3b4b70cd18880d9ba3e3557169e40f99b2a0cdf818a0d632\\\"],\\\"e850-platform.service\\\":[533,\\\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\\\"],\\\"fimc-is.ko\\\":[7659424,\\\"32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa\\\"],\\\"is-cis-ov5647.ko\\\":[38448,\\\"dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da\\\"],\\\"snapshot.ko\\\":[17224,\\\"bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a\\\"],\\\"startup-plan.json\\\":[28155,\\\"b9da84f0b2fee12b492ae89161d506249061e26c9bd8f8bc28e965f84a4632fc\\\"],\\\"startup.py\\\":[10478,\\\"c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f\\\"]}\\nbefore={\\\"/etc/systemd/system/e850-platform.service\\\":\\\"6978d498088371ef4c5a9d3b8d6102600fb64b7db2177ac85ed8c424b0c106cb\\\",\\\"/opt/e850-hdmi-init/startup.py\\\":\\\"5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7\\\",\\\"/opt/e850-camera/e850-camera.py\\\":\\\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\\\",\\\"/opt/e850-isp/e850-isp.py\\\":\\\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\\\",\\\"/sys/module/ems/notes/.note.gnu.build-id\\\":\\\"3f9fce804441454f5a87425b783e608c078e86595bf7eecb90c59a4e7f49a368\\\",\\\"/sys/module/fimc_is/notes/.note.gnu.build-id\\\":\\\"a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2\\\",\\\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\\\":\\\"140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037\\\"}\\nafter={\\\"/etc/systemd/system/e850-platform.service\\\":\\\"56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3\\\",\\\"/opt/e850-hdmi-init/startup.py\\\":\\\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\\\",\\\"/opt/e850-camera/e850-camera.py\\\":\\\"287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9\\\",\\\"/opt/e850-isp/e850-isp.py\\\":\\\"ac358ea43b8b6946459f8adf23021fb5e76077d185945aed738ec7014e85f992\\\",\\\"/sys/module/ems/notes/.note.gnu.build-id\\\":\\\"da0f0b5236ef92aee3d9fb2243e7c09cf03f3027a9de454f7225ded802991257\\\",\\\"/sys/module/fimc_is/notes/.note.gnu.build-id\\\":\\\"16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5\\\",\\\"/sys/module/is_cis_ov5647/notes/.note.gnu.build-id\\\":\\\"0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c\\\"}\\nunits=['e850-isp@.service','e850-isp-icon@.service']\\ninstances=[k.replace('@.','@e850.') for k in units]\\nroles=['e850-camera@e850','e850-camera-icon@e850']\\ndef pin(p,row):\\n owned(p);return checked(p,row[1],row[0])\\ndef layout(p,items):\\n owned(p)\\n for k,v in items.items():pin(p/k,v)\\ndef ident(p,h):\\n owned(p)\\n need(p.is_file() and sha(p.read_bytes())==h,'sha '+p.name)\\ndef safe():\\n need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')\\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','UDC')\\n need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','link')\\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\\n need(len(zs)==3,'zones')\\n for z in zs:\\n  t=int(read(z/'temp'))\\n  need(read(z/'mode')=='enabled' and 5000<=t<76000 and t!=10000,'temperature')\\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==expected,'stale')\\n need(read('/sys/devices/system/cpu/online')=='0-7','CPUs')\\n need(read('/sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs')=='1','DVFS')\\n need(not any(x.split()[4]=='/boot' or x.split()[4].startswith('/boot/') for x in P('/proc/self/mountinfo').read_text().splitlines()),'mount')\\ndef diskroot():\\n safe()\\n need(read('/sys/class/block/mmcblk0p24/start')=='8957968' and read('/sys/class/block/mmcblk0p24/size')=='113184672','root')\\n need(cmd('findmnt','-n','-o','SOURCE','/')=='/dev/mmcblk0p24','source')\\n need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')\\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')\\n for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):\\n  need(not os.path.lexists(p),'another trial')\\n ident(P('/boot/Image-r3'),'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1')\\n owned(active.parent)\\n need(active.parent.stat().st_dev==P('/').stat().st_dev,'device')\\ndef inventory(d,rows,dev):\\n need(len(rows)==20 and len(hashes)==20,'count')\\n pair_inventory(d,rows,0o755,dev)\\ndef module(p):\\n spec=importlib.util.spec_from_file_location('local_camera',p)\\n mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)\\n return mod\\ndef appbase(staged):\\n keys=dict(app)\\n if not staged:keys['e850-isp.py']=[17381,\\\"90f4135411e890d22a197c860dd8ac6d89d37be4dbbf2bb7005876d1e1995b83\\\"]\\n layout(approot,keys)\\n layout(approot/'firmware',fw)\\n need((approot/'firmware').stat().st_mode&0o777==0o700,'firmware mode')\\n need(read('/sys/module/firmware_class/parameters/path')=='/lib/firmware','firmware path')\\ndef servicepath(name):\\n return system/name\\ndef no_units():\\n for n in units:\\n  need(not os.path.lexists(servicepath(n)),'existing unit '+n)\\n for inst in instances:\\n  need(cmd('systemctl','show',inst,'-p','ActiveState','--value')=='inactive','trial already active')\\ndef verify_unit(inst):\\n template=inst.replace('@e850.','@.')\\n path=servicepath(template)\\n pin(path,app[template])\\n need(cmd('systemctl','is-enabled',inst)=='enabled','not enabled '+inst)\\n need(cmd('systemctl','show',inst,'-p','FragmentPath','--value')==str(path),'unit source')\\n need(not cmd('systemctl','show',inst,'-p','DropInPaths','--value'),'dropin')\\n folder='e850-xfce@e850.service' if '-icon@' in inst else 'multi-user.target'\\n link=system/(folder+'.wants')/inst\\n need(link.is_symlink() and link.resolve(strict=True)==path,'unit link '+inst)\\ndef checkunits():\\n for inst in instances:verify_unit(inst)\\ndef live(profile):\\n for p,h in profile.items():\\n  if p.startswith('/sys/module/'):need(sha(P(p).read_bytes())==h,'note '+p.split('/')[3])\\n  else:ident(P(p),h)\\ndef load_platform(is_trial):\\n layout(original,past);layout(trial,future)\\n pin(trial.parent/'hdmi.py',[27518,\\\"8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d\\\"])\\n need((original/'authorized').read_bytes()==(trial/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\\\\n','auth')\\n op=runpy.run_path(str((trial if is_trial else original)/'startup.py'))\\n op['state'](False)\\n need(is_trial==(P('/etc/systemd/system/e850-platform.service').read_bytes()==(trial/'e850-platform.service').read_bytes()),'bind')\\n return op\\ndef stable(cam,is_trial):\\n safe()\\n need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')\\n need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')\\n need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')\\n need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')\\n need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other console')\\n need(not cmd('loginctl','list-sessions','--no-legend','--no-pager'),'login')\\n cam.idle()\\n need(not os.path.lexists('/run/e850-camera/latest'),'active capture')\\n for n in ('e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket'):\\n  need(cmd('systemctl','is-active',n)=='active','unit '+n)\\n for n in roles:\\n  need(cmd('systemctl','show',n,'-p','ActiveState','--value')==('inactive' if is_trial else 'active'),'base '+n)\\n if is_trial:\\n  for n in instances:need(cmd('systemctl','is-active',n)=='active','instance '+n)\\n need(cmd('systemctl','is-system-running')=='running','system')\\n\\ndef validate(trial_default=False,checked_service=None):\\n diskroot()\\n live(after)\\n ops=load_platform(True)\\n checkunits()\\n appbase(True)\\n prod=module(checked_service or approot/'e850-isp.py')\\n stable(prod.cam,True)\\n prod.inputs()\\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate startup')\\n ident(P('/run/e850-platform-startup.kmsg'),original_start)\\n dev=P('/').stat().st_dev\\n need(sha(json.dumps(target,sort_keys=True,separators=(',',':')).encode())=='33b8027a45e0000de9ab6d44aa3feeacbe9856bf26f9eeb20d561bb4c215a596','map')\\n inventory(active,target if trial_default else hashes,dev)\\n inventory(peer,hashes if trial_default else target,dev)\\n mapping=prod.routes()\\n need(mapping=={131:'5',133:'2',135:'3',139:'4'},'interrupt route')\\n prod.idle_routes(mapping)\\n need(prod.PARAM.read_bytes()==prod.DEFAULT and read(prod.cam.PRINTK).split()==['8','4','1','7'],'system controls')\\n for root in (prod.cam.HOME,prod.ISP_HOME):\\n  st=(root/'preview.sock').lstat()\\n  need(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660,'listener')\\n return prod,ops\\ndef service():\\n info=cmd('systemctl','show',instances[0],'--property=InvocationID,MainPID,NRestarts,ActiveState,SubState')\\n data=dict(l.split('=',1) for l in info.splitlines())\\n need(data['ActiveState']=='active' and data['SubState']=='running' and data['NRestarts']=='0' and int(data['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',data['InvocationID']),'owner')\\n return data['InvocationID']\\nimport signal,subprocess as sp\\nclientcode=\\\"from pathlib import Path as P\\\\nimport os,sys,time,stat,socket,hashlib,subprocess as sp,re,shlex\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[a-f0-9]{12}',sys.argv[1])\\\\ndef ready():\\\\n start=time.monotonic()\\\\n while True:\\\\n  paths=[P('/run/e850-'+k+'/preview.sock') for k in ('camera','isp')]\\\\n  if all(p.exists() for p in paths):\\\\n   for p in paths:\\\\n    st=p.lstat()\\\\n    assert stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o660\\\\n   return\\\\n  assert time.monotonic()-start<6\\\\n  time.sleep(.05)\\\\ndef launch(app,name,h,flag,code,limit):\\\\n ready()\\\\n p=P('/opt/e850-'+app)\\\\n icon=P(os.environ['HOME'])/'Desktop'/name\\\\n st=icon.lstat()\\\\n assert stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o700\\\\n b=icon.read_bytes()\\\\n assert b==(p/name).read_bytes()\\\\n assert hashlib.sha256(b).hexdigest()==h\\\\n line,=[l[5:] for l in b.decode().splitlines() if l.startswith('Exec=')]\\\\n args=shlex.split(line)\\\\n assert args==['/usr/bin/python3','-I',str(p/'e850-preview.py'),flag]\\\\n job=sp.run([*args[:2],'-B','-c',code,sys.argv[1],*args[2:]],timeout=limit,stdin=sp.DEVNULL)\\\\n assert job.returncode==0\\\\nlaunch('isp','OV5647-ISP.desktop','c17bb78f8d0b3cb8952458429e835b1551d4b3a4a55004617b6a95178c3d44b3','--isp',\\\\\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\\\\\nfrom pathlib import Path as P\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\ndst.mkdir(0o700)\\\\\\\\nlib=c.CDLL('libX11.so.6')\\\\\\\\nptr=c.c_void_p\\\\\\\\ndef fn(name,restype,*args):\\\\\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\\\\\nclass XImage(c.Structure):\\\\\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\\\\\ndef pixels(panel):\\\\\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\\\\\n d=op(None)\\\\\\\\n assert d\\\\\\\\n try:\\\\\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\\\\\n  assert p\\\\\\\\n  try:\\\\\\\\n   x=XImage.from_address(p)\\\\\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\\\\\n   rgb=bytearray(640*480*3)\\\\\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\\\\\n   return b'P6\\\\\\\\\\\\\\\\n640 480\\\\\\\\\\\\\\\\n255\\\\\\\\\\\\\\\\n'+bytes(rgb)\\\\\\\\n  finally:dispose(p)\\\\\\\\n finally:close(d)\\\\\\\\nframes=[]\\\\\\\\nsamples={}\\\\\\\\nmissed={}\\\\\\\\noriginal=tk.Tk.update_idletasks\\\\\\\\nphoto=tk.PhotoImage.__init__\\\\\\\\ndef newphoto(self,*a,**kw):\\\\\\\\n photo(self,*a,**kw)\\\\\\\\n self.proof=kw.get('data')\\\\\\\\ninit=tk.Tk.__init__\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw)\\\\\\\\n self.after(10000,self.quit)\\\\\\\\ntk.Tk.__init__=safe\\\\\\\\ndef update(window):\\\\\\\\n original(window)\\\\\\\\n assert window.title()=='OV5647 ISP'\\\\\\\\n panel,=window.winfo_children()\\\\\\\\n frames.append(time.monotonic_ns())\\\\\\\\n n=len(frames)\\\\\\\\n if n==1:\\\\\\\\n  assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n  window.after(4000,lambda:window.tk.call(window.protocol('WM_DELETE_WINDOW')))\\\\\\\\n if n in (4,24,48):\\\\\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\\\\\n  window.winfo_pointerxy()\\\\\\\\n  b=pixels(panel)\\\\\\\\n  samples[n]=b\\\\\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\\\\\ntk.PhotoImage.__init__=newphoto\\\\\\\\ntk.Tk.update_idletasks=update\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntry:\\\\\\\\n try:runpy.run_path(str(source),run_name='__main__')\\\\\\\\n except SystemExit as e:assert e.code==0\\\\\\\\nfinally:\\\\\\\\n for n,b in missed.items():\\\\\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\\\\\n for n,b in samples.items():\\\\\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\\\\\nassert len(frames)>=35 and 3_650_000_000<=frames[-1]-frames[0]<6_000_000_000\\\\\\\\nassert len(samples)==len(set(samples.values()))==3\\\\\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\\\\\",15)\\\\nready()\\\\nlaunch('camera','OV5647.desktop','2c664f24c60960acb5c6bf6f40cb85847ba98aa9f6206a74a73b83610d1124e8','--camera',\\\\\\\"from pathlib import Path as P\\\\\\\\nimport hashlib,runpy,os,time,sys,tkinter as tk,json\\\\\\\\nd=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups() and d.stat().st_uid==1000\\\\\\\\nsource=P(sys.argv[2])\\\\\\\\nassert hashlib.sha256(source.read_bytes()).hexdigest()=='181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1'\\\\\\\\nsys.argv=sys.argv[2:]\\\\\\\\ntimes=[]\\\\\\\\ninit=tk.Tk.__init__;show=tk.Label.configure\\\\\\\\ndef safe(self,*a,**kw):\\\\\\\\n init(self,*a,**kw);self.after(9000,self.quit)\\\\\\\\ndef notice(self,*a,**kw):\\\\\\\\n result=show(self,*a,**kw)\\\\\\\\n if kw.get('image'):\\\\\\\\n  times.append(time.monotonic_ns())\\\\\\\\n  if len(times)==1:\\\\\\\\n   assert not any(os.path.lexists('/run/e850-'+p+'/preview.sock') for p in ('isp','camera'))\\\\\\\\n   w=self.master\\\\\\\\n   w.after(3000,lambda:w.tk.call(w.protocol('WM_DELETE_WINDOW')))\\\\\\\\n return result\\\\\\\\ntk.Tk.__init__=safe;tk.Label.configure=notice\\\\\\\\ntry:runpy.run_path(str(source),run_name='__main__')\\\\\\\\nexcept SystemExit as e:assert e.code==0\\\\\\\\nwith (d/'raw.json').open('x') as f:json.dump(times,f)\\\\\\\\nassert len(times)>=18 and 2_500_000_000<=times[-1]-times[0]<5_000_000_000\\\\\\\\nprint('RAW_WINDOW',len(times),(times[-1]-times[0])//1000,flush=True)\\\\\\\",14)\\\\nready()\\\\nprint('CLIENT_RETURNED',flush=True)\\\"\\ndef client(nonce):\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n return sp.Popen(['/usr/bin/python3','-IB','-c',clientcode,nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True,start_new_session=True)\\ndef prior_checks():\\n known={'c9bb19eb1281':('749b03349a4e8e529b6beb7d93b0f50f1e9a408776e972b6aa9af054fd9420a7','TRIAL_STOP 266.219.195.189.160.59.1059.1045 FileNotFoundError','/proc/irq/139/smp_affinity_list'),\\n        'b76a22d11a5c':('33ef9dd6da183395c92d7cd4e802a6040bb954b4c7fa5c496f09ebd333770f7c','TRIAL_STOP 326.277.236.185.176.25.466.571 CalledProcessError','is-system-running')}\\n ids={f'e850-isp-check-{k}.service' for k in known}\\n def failed():\\n  return {line.split()[0] for line in cmd('systemctl','list-units','--state=failed','--all','--no-legend','--plain','--no-pager').splitlines()}\\n existing=failed()\\n report('STAGE_FAILED_SET '+str(len(existing))+' '+str(existing==ids))\\n need(existing==ids,'failed unit set')\\n for token,(digest,marker,why) in known.items():\\n  name='e850-isp-check-'+token+'.service'\\n  path=P('/run/e850-check-'+token)/'check.py'\\n  ident(path,digest)\\n  values=cmd('systemctl','show',name,'--property=ActiveState,Transient,Result,ExecMainStatus,SubState')\\n  need(set(values.splitlines())=={'ActiveState=failed','Transient=yes','Result=exit-code','ExecMainStatus=1','SubState=failed'},'failed state '+token)\\n  data=s.check_output(['journalctl','-b','-u',name,'-o','cat','--no-pager'],timeout=5)\\n  need(data.count(marker.encode())>=1 and why.encode() in data and not any(x in data for x in (b'STAGE_SERVICE_READY',b'STAGE_READY',b'PREBOOT_CHECK_OK',b'ISP_RELEASED',b'TimeoutExpired')),'journal '+token)\\n  finish_file(P(__file__).parent/(token+'.log'),data,0o600)\\n  report('ARCHIVED_FAILURES '+token+' '+sha(data))\\n need(failed()==ids,'new failed units')\\n s.run(['systemctl','reset-failed',*sorted(ids)],check=True,timeout=6)\\n need(not failed() and cmd('systemctl','is-system-running')=='running','other failed units')\\ndef deploy_fix():\\n orig=approot/'e850-isp.py'\\n newpin=[19690,\\\"973f74b244e7ff9de2ec1b60e6f5d3b4f8eec40beaff66197432f2b598604453\\\"]\\n saved=approot/'e850-isp.py.orig-ac358ea4'\\n stage=approot/'.e850-isp-973f74b2.py'\\n inbox=P('/dev/shm/e850-boot-973f74b244e7ff9d')\\n st=inbox.lstat()\\n need(inbox.resolve(strict=True)==inbox and stat.S_ISDIR(st.st_mode) and st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o700,'input dir')\\n source=inbox/'payload';st=source.lstat()\\n need(st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o600,'delivery')\\n data=checked(source,newpin[1],newpin[0])\\n compile(data,'updated service','exec')\\n diskroot()\\n checkunits()\\n appbase(True)\\n live(after)\\n need(not os.path.lexists(saved) and pin(stage,newpin)==data,'stage conflict')\\n old=pin(orig,app[orig.name])\\n before=service()\\n prior=s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'existing client')\\n prior_checks()\\n need(pin(stage,newpin)==data,'readback')\\n prod,ops=validate(checked_service=stage)\\n need(prod.idle_routes(prod.routes())==139,'unexpected initial CSI state')\\n with contextlib.ExitStack() as stack:\\n  mon=prod.Monitor(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\\n  mon.attach()\\n  finish_file(saved,old,0o600)\\n  syncdir(approot)\\n  stable(prod.cam,True)\\n  need(pin(saved,app[orig.name])==pin(orig,app[orig.name])==old and pin(stage,newpin)==data and before==service(),'changed')\\n  mon.drain(False)\\n  s.run(['systemctl','stop',*instances[::-1]],check=True,timeout=22)\\n  for name in instances:\\n   need(cmd('systemctl','show',name,'-p','ActiveState','--value')=='inactive','stop '+name)\\n  for d in (prod.cam.HOME,prod.ISP_HOME):need(not os.path.lexists(d/'preview.sock'),'listener still present')\\n  prod.cam.idle()\\n  prod.idle_routes(prod.routes())\\n  safe()\\n  mon.drain(False)\\n  need(pin(orig,app[orig.name])==old and pin(stage,newpin)==data,'stale')\\n  os.replace(stage,orig);syncdir(approot)\\n  app[orig.name]=newpin\\n  after[str(orig)]=newpin[1]\\n  appbase(True)\\n  live(after)\\n  mon.drain(False)\\n  s.run(['systemctl','start',*instances],check=True,timeout=15)\\n  for _ in range(80):\\n   mon.drain(False)\\n   if all((d/'preview.sock').is_socket() for d in (prod.cam.HOME,prod.ISP_HOME)):break\\n   time.sleep(.1)\\n  else:raise RuntimeError('listener start')\\n  need(service()!=before,'stale broker')\\n  report('STAGE_SERVICE_READY '+str(mon.last))\\ndef checked_boot(limit):\\n need(os.getppid()==1 and os.geteuid()==0 and os.uname().machine=='aarch64','systemd')\\n need(len(sys.argv)==4 and sys.argv[1]=='check' and sys.argv[2]==expected,'args')\\n root=P(__file__).parent\\n owned(root)\\n nonce=root.name[-12:]\\n need(re.fullmatch('[a-f0-9]{12}',nonce) and root==P('/run/e850-check-'+nonce),'location')\\n need(time.monotonic()+70<limit,'precheck deadline')\\n deploy_fix()\\n prod,ops=validate()\\n before=service()\\n need(sha(clientcode.encode())=='12c29d2f7fa038228c91cedc4306fa0e5378eba17ff3ab334c98ee5a8e0fe89e','client hash')\\n def messages():\\n  return s.check_output(['journalctl','-b','_SYSTEMD_INVOCATION_ID='+before,'-o','cat','--no-pager'],timeout=5)\\n prior=messages()\\n need(prior.count(b'CAMERA_READY ')==1 and b'RELEASED' not in prior and b'Traceback' not in prior,'listener history')\\n with contextlib.ExitStack() as stack:\\n  log=stack.enter_context((root/'continuity.kmsg').open('xb',buffering=0))\\n  class Watch(prod.Monitor):\\n   def inspect(self,record,collect):\\n    need(log.write(record)==len(record),'evidence')\\n    super().inspect(record,collect)\\n  mon=Watch(prod.cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK))\\n  mon.attach()\\n  initial=mon.last\\n  report('STAGE_READY '+str(initial))\\n  need(time.monotonic()+40<limit,'deadline')\\n  safe()\\n  child=client(nonce)\\n  try:\\n   while child.poll() is None:\\n    mon.drain(False)\\n    need(time.monotonic()+10<limit,'viewer time')\\n    time.sleep(.04)\\n   out,_=child.communicate(timeout=2)\\n  finally:\\n   if child.poll() is None:\\n    os.killpg(child.pid,signal.SIGTERM)\\n    child.wait(timeout=4)\\n  (root/'display.txt').write_bytes(out)\\n  for row in out.splitlines():\\n   if re.fullmatch(rb'(?:ISP_DISPLAY|X11|X11_UNMATCHED|RAW_WINDOW|CLOSED)(?: [0-9]{1,10}){1,4}',row):report('STAGE_'+row.decode())\\n  mon.drain(False)\\n  lines=messages()\\n  (root/'service.txt').write_bytes(lines)\\n  need(lines.startswith(prior) and b'Traceback' not in lines,'service journal')\\n  rows=lines[len(prior):].splitlines()\\n  for row in rows:\\n   if re.fullmatch(rb'(?:ISP_RELEASED|RELEASED|CSI_ROUTED|CAM_REQUEST|CAM_RELEASE|CAMERA_READY) [0-9., \\\\[\\\\]]+',row):report('STAGE_'+row.decode())\\n  need(child.returncode==0 and b'CLIENT_RETURNED' in out and b'X11_UNMATCHED 0' in out and b'RAW_WINDOW ' in out,'viewer')\\n  need([r.split()[0] for r in rows if r.startswith((b'ISP_RELEASED ',b'RELEASED ',b'CAMERA_READY '))]==[b'ISP_RELEASED',b'CAMERA_READY',b'RELEASED',b'CAMERA_READY'],'sessions')\\n  need(rows.count(b'CSI_ROUTED 139 4')==1,'first IRQ registration')\\n  need(service()==before,'changed owner')\\n  validate()\\n  mon.drain(False)\\n  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak)+' '+sha((root/'continuity.kmsg').read_bytes()))\\nif __name__=='__main__':\\n try:\\n  checked_boot(float(sys.argv[3]))\\n  print('RESULT_OK',flush=True)\\n except Exception as exc:\\n  msg=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r'[a-zA-Z0-9_.: @+-]+',str(exc)) else type(exc).__name__\\n  trace='.'.join(str(f.lineno) for f in traceback.extract_tb(exc.__traceback__))[-65:]\\n  report('TRIAL_STOP '+trace+' '+msg[:96])\\n  raise\"\nassert not any(x in pr for x in (\"'systemctl','reboot'\",\"'poweroff'\",\"renameat2\",\"os.system(\"))\nassert not any(x in pr for x in (\"'systemctl','poweroff'\",'--activate','saveenv','rmmod','insmod'))\ncompile(pr,'pair-boot','exec')\nprint('TARGET',len(pr),digest(pr.encode()))\nimport gzip,base64\nraw=pr.encode()\nassert digest(raw)=='bc1e0977a4676af27e8f1165255447059d6553d9ec104586844051ea913e235c'\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-check-'+token+'/check.py'\njob='e850-isp-check-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {digest(raw)} && systemd-run --collect -p StandardOutput=append:{src}.log -p StandardError=inherit --unit={job} -p RuntimeMaxSec=120 -p SendSIGKILL=no /usr/bin/python3 -I -B {src} check {boot} $(($(cut -d. -f1 /proc/uptime)+100))')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done']*9)\nextra.append(\"cat \"+src+\".log|grep -E '^STAGE_|^ARCHIVED_FAILURES|^TRIAL_STOP|^Temperature|^PREBOOT_CHECK|^RuntimeError|^AssertionError'|tail -22|cut -c1-182|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(if grep -qx RESULT_OK \"+src+\".log;then echo 0;else echo 1;fi);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('CHECK_ONLY',token)\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\ntry:\n rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nexcept subprocess.TimeoutExpired as exc:\n rc,count=124,len(lines)\n stdout=(exc.stdout or b'').rpartition(b'\\n')[0]+b'\\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\\n'\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nassert 'RC:0' in res['details'] and any(t.startswith('JOB:PREBOOT_CHECK_OK_') for t in res['details'])\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' check {boot} $(' in job and job.count('systemd-run')==1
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
  result=sp.run(['bash','-c',job],timeout=140)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 17:53 KST 결과

f6df7fd 점검은 systemctl is-system-running의 종료 오류로 서비스 교체 이전에 멈췄다. R172를 다시 적용해 두 임시 점검의 실패 원문과 상태를 대조한 후 별도 파일부터 이어간다. e850-platform-obs-b76a22d11a5c.json SHA256 2a9859dab8e7766b210e0daa0e5f00e440baa778afaf84ec855d1117cd1f6638. TRIAL_STOP 326.277.236.185.176.25.466.571. FTDI e850-isp-ftdi-06932xdm.log 2138 B SHA256 ec28b5a594ee8589e3179800f4de585be7dbaf18218aa8a7d03daf60e8080cdc. 서비스 정지·활성 파일 교체·촬영 미진입이다. 이미 생성한 파일만 핀과 대조한다. R226 모의 1개 일치와 6개 거부, FTDI 수신 결합, 대상 30275 B SHA256 bc1e0977a4676af27e8f1165255447059d6553d9ec104586844051ea913e235c, ACM 47개 최대 962 B 확인. 이후 임시 유닛의 --collect와 전용 출력 파일로 실패 이력을 유지한다.

### 실물 3AA 오류 후 센서·IRQ 복귀 및 같은 부팅의 원문 보존

WSL Ubuntu · SHA256 `8bfca13ab20ffc7e721bd617a491b38e99c982851d2d357318916bdbf293526d`

```bash
set -euo pipefail
stats=$(
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for n in 131 133 135 139; do p=/sys/kernel/irq/$n; q=/proc/irq/$n;echo OBS=IRQ:$n:$(cat $p/hwirq):$(cat $p/chip_name):$(cat $p/actions|tr ' ' '_'):$(test -d \"$q\" && echo dir || echo absent);for a in smp_affinity_list affinity_hint effective_affinity_list;do echo OBS=AFF:$n:$a:$(if test -f \"$q/$a\";then cat \"$q/$a\";else echo absent;fi);done;done;echo OBS=DFLT:$(cat /proc/irq/default_smp_affinity)","for p in 14410000.is_sensor1 14430000.exynos_is;do d=/sys/bus/platform/devices/$p;echo OBS=CAM:$p:$(cat $d/power/runtime_status):$(cat $d/power/runtime_usage);done;echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=CAMERA:$(sha256sum /opt/e850-camera/e850-camera.py|cut -c1-64);echo OBS=HEAP:$(stat -c %a.%u.%g /dev/dma_heap/system-uncached);echo OBS=START:$(wc -c </run/e850-platform-startup.kmsg);echo OBS=TAINT:$(cat /proc/sys/kernel/tainted)","echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PRINTK:$(cat /proc/sys/kernel/printk|tr '\\t' '_');echo OBS=ISP:$(systemctl is-active e850-isp@e850):$(systemctl is-active e850-isp-icon@e850):$(systemctl is-active e850-xfce@e850);echo OBS=ROUTED:$(journalctl -b -u e850-isp@e850 -o cat --no-pager|grep -c '^CSI_ROUTED 139 4'||true);echo OBS=RELEASE:$(journalctl -b -u e850-isp@e850 -o cat --no-pager|grep -c '^ISP_RELEASED '||true);echo OBS=RESTART:$(systemctl show e850-isp@e850 -p NRestarts --value)","umask 077;cd /run/e850-check-c1f16b289509;test \"$(sha256sum check.py|cut -c1-64)\" = bc1e0977a4676af27e8f1165255447059d6553d9ec104586844051ea913e235c;test \"$(stat -c %u.%a .)\" = 0.700; test \"$(df -k --output=avail /dev/shm|tail -1)\" -gt 32768; set -C; journalctl -b -u e850-isp@e850 -o short-monotonic --no-pager >service.log; test -s continuity.kmsg;test -s check.py.log","umask 077;cd /run/e850-check-c1f16b289509;python3 -IB -c 'import os;exec(\"fd=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nwith open(\\\"ring.kmsg\\\",\\\"xb\\\") as out:\\n for i in range(16384):\\n  try:b=os.read(fd,65536)\\n  except BlockingIOError:break\\n  except BrokenPipeError:\\n   if out.tell():raise\\n   continue\\n  assert b and out.tell()<8388608\\n  out.write(b)\\n else:raise RuntimeError()\\nos.close(fd)\")'","umask 077;cd /run/e850-check-c1f16b289509;d=/dev/shm/e850-private-c1f16b289509;mkdir -m 700 \"$d\";tar --format=ustar -cf \"$d/capture.tar\" continuity.kmsg ring.kmsg service.log check.py.log c9bb19eb1281.log b76a22d11a5c.log;cd \"$d\";test \"$(stat -c %s capture.tar)\" -lt 16777216;test \"$(stat -c %a.%h capture.tar)\" = 600.1;echo OBS=DATA:c1f16b289509:$(stat -c %s capture.tar):$(sha256sum capture.tar|cut -c1-64);chown 1000 capture.tar;chown 1000 ."]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
)
printf '%s\n' "$stats"
IFS=: read -r marker nonce n h < <(printf '%s\n' "$stats"|grep '^DATA:')
[[ "$marker" = DATA && "$nonce" = c1f16b289509 && "$n" =~ ^[0-9]+$ && "$h" =~ ^[0-9a-f]{64}$ ]]
python3 -I - read "$nonce" "$n" "$h" <<'PY'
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
import sys
token,extent,expected=sys.argv[2],int(sys.argv[3]),sys.argv[4]
boot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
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
allowed={'continuity.kmsg','ring.kmsg','service.log','check.py.log','c9bb19eb1281.log','b76a22d11a5c.log'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)==allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
```

### 17:55 KST 결과

0bcdd8c에서 두 임시 검사만 대조해 보존했고 수정한 서비스가 기동했다. 첫 실물 요청은 커널 3059에서 3AA1 CheckInputCritical failed 0x4000으로 중단됐다. 센서·전원·IRQ 복귀와 원문을 확보하고 원인을 좁힌다. 기본 부팅 교체 보류. e850-platform-obs-c1f16b289509.json SHA256 ada43feda7f10527de030a6e7d60522928f241806c07e5b35d971594d1ec89a2. 두 임시 유닛의 신원 및 원인 일치, 로그 SHA256 bbb9dc009475415efc79a21e35a5b0dc8a4cf3882b755896fcc9eb1f49c54ebb, 96349d400195520731a54e5e3ea6e150b205bda4863c7154f98f8f036523ad43. 서비스 교체 후 연속 감시 시작 2515. 실물 ISP 검증 중 EndProcCriticalRegion(3634)로 중단해 RAW 창 합격 여부도 판정하지 않는다. 임의 재기동이나 자동 재촬영 없이 ACM 7개 최대 875 B와 기존 SSH 수신 경로를 묶어 원문을 회수한다. 원문은 공개하지 않는다.

### 실패한 커널 원문 회수의 내장 Python 추출과 구문 확인

WSL Ubuntu · SHA256 `280bb639bfed8a3f4d7a01056da337fd5266d85c7a493bccc6b2c3bcfe60b04d`

```bash
python3 -IB - <<'PY'
import shlex,ast
s="umask 077;cd /run/e850-check-c1f16b289509;python3 -IB -c 'import os;exec(\"fd=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nwith open(\\\"ring.kmsg\\\",\\\"xb\\\") as out:\\n for i in range(16384):\\n  try:b=os.read(fd,65536)\\n  except BlockingIOError:break\\n  except BrokenPipeError:\\n   if out.tell():raise\\n   continue\\n  assert b and out.tell()<8388608\\n  out.write(b)\\n else:raise RuntimeError()\\nos.close(fd)\")'"
a=shlex.split(s)[-1]
x=ast.parse(a)
b=x.body[1].value.args[0].value
print(b)
compile(b,'tail','exec')
PY
```

### 기존 회수 파일 보존과 보완한 순환 버퍼의 안전한 반출

WSL Ubuntu · SHA256 `3846c96150b98a22b2b6848a86b4e7546f74943269fd017dea025eac41e141bd`

```bash
set -uo pipefail
stats=$(
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;cd /run/e850-check-c1f16b289509;test \"$(sha256sum check.py|cut -c1-64)\" = bc1e0977a4676af27e8f1165255447059d6553d9ec104586844051ea913e235c;test \"$(stat -c %u.%a .)\" = 0.700;echo OBS=OLD:$(stat -c %s ring.kmsg 2>/dev/null||echo absent);test -s service.log;test -s continuity.kmsg;test -s check.py.log;test \"$(df -k --output=avail /dev/shm|tail -1)\" -gt 32768","umask 077;cd /run/e850-check-c1f16b289509;set -C;python3 -IB -c 'import zlib,base64;print(zlib.decompress(base64.b64decode(\"eNpNkEFPwzAMhe/9FVYvTaSqK4xVVQUcBhwQ04p24zSlrVuidkmVZGwgfjxOO4ndnPecz8+Wh1EbB9oGbfOgbaJHVCxaNPi16A+2i2LSyv3uudxuPn6neltu15vy6Y0H9BwsYs/aJk7jlAcn6T5hIoROyOE28YgwDs9VyEFY0EdXBNBqAxKkAiNUh+wmW+Z3nHRw5ruofAiDovHQbLVaZpwcPNc4OlgPuu6l6l7LF2O0KSpq7K9so3tU73LE2SYHZOunJg6HgfHCCGnRy7VWTqqjr4W1SBeoQKjmqvc+X+Z5lubU4cWTkQ5ZRWGQdp5BsDsS5TBPY9M96kFbpOg8uGD930lsZr5NrBOORf/3iThJeyt/8DEN/gD+7YFd\")).decode(),end=\"\")' > tail.py","umask 077;cd /run/e850-check-c1f16b289509;set -C;test \"$(sha256sum tail.py|cut -c1-64)\" = 5ddb5415ff82b7083da13260a984f5455bb102bd1477ec642231b1feed7f05f2;python3 -IB tail.py 2>tail.err || { echo OBS=KERR:$(tail -1 tail.err|cut -c1-90|tr -c 'a-zA-Z0-9_' '_');exit 92; };echo OBS=RING:$(stat -c %s tail2.kmsg)","umask 077;cd /run/e850-check-c1f16b289509;d=/dev/shm/e850-private-c1f16b289509;mkdir -m 700 \"$d\";tar --format=ustar -cf \"$d/capture.tar\" continuity.kmsg tail2.kmsg service.log check.py.log c9bb19eb1281.log b76a22d11a5c.log;cd \"$d\";test \"$(stat -c %s capture.tar)\" -lt 16777216;test \"$(stat -c %a.%h capture.tar)\" = 600.1;echo OBS=DATA:c1f16b289509:$(stat -c %s capture.tar):$(sha256sum capture.tar|cut -c1-64);chown 1000 capture.tar;chown 1000 ."]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
)
rc=$?
set -e
printf '%s\n' "$stats"
test "$rc" = 0
IFS=: read -r marker nonce n h < <(printf '%s\n' "$stats"|grep '^DATA:')
[[ "$marker" = DATA && "$nonce" = c1f16b289509 && "$n" =~ ^[0-9]+$ && "$h" =~ ^[0-9a-f]{64}$ ]]
python3 -I - read "$nonce" "$n" "$h" <<'PY'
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
import sys
token,extent,expected=sys.argv[2],int(sys.argv[3]),sys.argv[4]
boot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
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
allowed={'continuity.kmsg','tail2.kmsg','service.log','check.py.log','c9bb19eb1281.log','b76a22d11a5c.log'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)==allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
```

### 17:58 KST 결과

f14dda0 관측에서 실제 CSI CPU 4 설정 1회, IRQ 네 개 복원, 두 장치 suspended/0, 42/40/39°C를 확인했다. ISP 서비스는 failed로 중단했고 자동 재시작하지 않았다. Xfce는 활성이다. 미회수한 커널 원문만 보완한다. e850-platform-obs-e4cd1d867c9a.json SHA256 c2cc1b4ce6de3f227d5e249d3a0efc09b24242a461be2707d00bcbc07fbda5bd. 첫 미등록 문제의 통과 범위는 CSI_ROUTED 1회와 139가 0-7/00/0으로 복원된 것까지다. DVFS 1, /lib/firmware, printk 8/4/1/7. FTDI e850-isp-ftdi-aunrjelq.log 3786 B SHA256 04951d48a23183b1e4ffcd9b2727f0996286e73a88f3e6177033cbf876fabe0d. 진단 0~4 완료 후 5에서 종료 1, 이전 내장 Python 구문은 정상이다. 후속 5개 최대 888 B, 새 회수기 SHA256 5ddb5415ff82b7083da13260a984f5455bb102bd1477ec642231b1feed7f05f2. 기존 로그와 센서는 변경하지 않는다.

### 초기 17 B 뒤 EPIPE와 이후 원문 보존 모의

WSL Ubuntu · SHA256 `d118e2c0001367d1a9eb2ebae05a4657e70e50a3e9e723062e47e119fb1918cb`

```bash
python3 -IB - <<'PY'
import tempfile,zlib,base64,os,hashlib
from unittest.mock import patch
b="import os\nfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\nos.lseek(fd,0,0)\ngaps=[]\nwith open(\"after.kmsg\",\"xb\") as out:\n for i in range(16384):\n  try:b=os.read(fd,65536)\n  except BlockingIOError:break\n  except BrokenPipeError:\n   gaps.append(out.tell())\n   assert len(gaps)<=32\n   continue\n  assert b and out.tell()<8388608\n  out.write(b)\n else:raise RuntimeError()\nos.close(fd)\nassert out.closed and os.stat('after.kmsg').st_size>0\nprint('OBS=EPIPE:'+str(len(gaps))+':'+('_'.join(map(str,gaps)) or 'none'))\n".encode()
code=compile(b,'after','exec')
with tempfile.TemporaryDirectory() as d:
 os.chdir(d)
 with patch('os.open',return_value=99),patch('os.lseek'),patch('os.close'),patch('os.read',side_effect=[b'x'*17,BrokenPipeError(),b'next',BlockingIOError()]):
  exec(code,{})
 assert open('after.kmsg','rb').read()==b'x'*17+b'next'
print(base64.b64encode(zlib.compress(b,9)).decode())
print(hashlib.sha256(b).hexdigest())
PY
```

### 사후 진단의 커널 순환 구간과 누락 위치 회수

WSL Ubuntu · SHA256 `46709cba7e71659b54acc930dc59c119979f5cae1e0df7a07408eb735e034b55`

```bash
set -uo pipefail
stats=$(
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;cd /run/e850-check-c1f16b289509;test \"$(sha256sum check.py|cut -c1-64)\" = bc1e0977a4676af27e8f1165255447059d6553d9ec104586844051ea913e235c;test \"$(stat -c %u.%a .)\" = 0.700;echo OBS=OLD:$(stat -c %s ring.kmsg 2>/dev/null||echo absent);test -s service.log;test -s continuity.kmsg;test -s check.py.log;test \"$(df -k --output=avail /dev/shm|tail -1)\" -gt 32768","umask 077;cd /run/e850-check-c1f16b289509;set -C;printf %s 'eNpNkMFPwjAYxe/7KxoubcMyUGRZFvCAciASRvBkjCHd9oF1W7u0RdD4x/t1GPC2vff66+uTTauNI9oGu3KqbaRbUIwOSvgcVI3d0xC1bLt5zFbLl5/ue5WtZsvs4YkH+FtbgIrtynAYDnmwF62dvr4FR+neSUfqiZ0DE3lUL+yd8h4nwhJ9cGlAdtoQSaQiRqg9sJt4lNxx1IkzX2nuyxgQpYfH4/Eo5ujAqYDWkVmti0qq/SKbG6NNmmOw+mcbXYFayxbONjrEV4tEi51KhtdHDuqacc/EQhZwghrr+hSfTEe3Xi+0clIdILhEciJUSa7HJ8koSeJhggkvHo10wHKEAu6SGiEtkM0BKc25Ces2K2ptAZ/Fgz+sP9uJ5ZlvI+uEY/S6HeUoba38hvth0Bqp0M1mz9P5erGep7RvnWGX/rxPUWJ0S6MPLRVrR' > after.z64","umask 077;cd /run/e850-check-c1f16b289509;set -C;printf %s 'MswEJ5NgqtTpRVQfP0vz2Sjqg==' >> after.z64","umask 077;cd /run/e850-check-c1f16b289509;set -C;python3 -IB -c 'import zlib,base64;print(zlib.decompress(base64.b64decode(open(\"after.z64\",\"rb\").read(),validate=True)).decode(),end=\"\")' >after.py; test \"$(sha256sum after.py|cut -c1-64)\" = 8e600c77bbf6980b2d708a54b357e4227de65ff158e431055b6c0c6cb075b7ff;python3 -IB after.py 2>after.err || { echo OBS=KERR:$(tail -1 after.err|cut -c1-90|tr -c 'a-zA-Z0-9_' '_');exit 92; };echo OBS=RING:$(stat -c %s after.kmsg)","umask 077;cd /run/e850-check-c1f16b289509;d=/dev/shm/e850-private-c1f16b289509;mkdir -m 700 \"$d\";tar --format=ustar -cf \"$d/capture.tar\" continuity.kmsg after.kmsg service.log check.py.log c9bb19eb1281.log b76a22d11a5c.log;cd \"$d\";test \"$(stat -c %s capture.tar)\" -lt 16777216;test \"$(stat -c %a.%h capture.tar)\" = 600.1;echo OBS=DATA:c1f16b289509:$(stat -c %s capture.tar):$(sha256sum capture.tar|cut -c1-64);chown 1000 capture.tar;chown 1000 ."]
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
try:
 rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
except subprocess.TimeoutExpired as exc:
 rc,count=124,len(lines)
 stdout=(exc.stdout or b'').rpartition(b'\n')[0]+b'\nSTOP=WINDOWS_TRANSPORT:TimeoutExpired\n'
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
)
rc=$?
set -e
printf '%s\n' "$stats"
test "$rc" = 0
IFS=: read -r marker nonce n h < <(printf '%s\n' "$stats"|grep '^DATA:')
[[ "$marker" = DATA && "$nonce" = c1f16b289509 && "$n" =~ ^[0-9]+$ && "$h" =~ ^[0-9a-f]{64}$ ]]
python3 -I - read "$nonce" "$n" "$h" <<'PY'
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
import sys
token,extent,expected=sys.argv[2],int(sys.argv[3]),sys.argv[4]
boot='96c3959ef61897685c0e9a535ae72652be8988dd2680f08d2995e7a82e63fd8d'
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
allowed={'continuity.kmsg','after.kmsg','service.log','check.py.log','c9bb19eb1281.log','b76a22d11a5c.log'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)==allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
```

### 17:59 KST 결과

493cb1c의 회수기에서 첫 17 B 뒤에 EPIPE가 확인됐다. 저장된 실시간 기록과 커널 순환 구간을 따로 읽어 원문 일치 여부를 판정한다. 카메라를 다시 기동하지 않는다. e850-platform-obs-f7476ca95633.json SHA256 2e5c8674c03635360f5c8c7f9e32ffea7dd5e0b1d76cf0f82744f2566c894da0. R229의 17 B 이후 EPIPE 재현 및 원문 두 조각 보존 확인. 사후 회수기 SHA256 8e600c77bbf6980b2d708a54b357e4227de65ff158e431055b6c0c6cb075b7ff, 전송 6개 최대 871 B. /dev/kmsg 읽기 위치 변동과 카메라 촬영 중의 3AA 결함을 구분한다.

### 직전 연속 관측과 회수한 커널 기록의 바이트 대조

WSL Ubuntu · SHA256 `959be63e072418b96d467d17d486c4bd9a5fd08e6b9d48dc38bfa656ba1f8952`

```bash
python3 -IB - <<'PY'
import re,hashlib,os
from pathlib import Path as P
p=P.home()/'.local/share/e850-evidence/e850-isp-observation-n3v3qoov'
def split(path):
 b=(p/path).read_bytes()
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
 assert b==b''.join(a)
 return a
def seq(b):return int(b.split(b',',2)[1])
def time(b):return int(b.split(b',',3)[2])
def msg(b):
 t=b.split(b';',1)[1].split(b'\n')[0].decode('utf8','replace')
 return re.sub('0x[0-9a-fA-F]{6,}|[0-9a-fA-F]{11,}','addr',t)[:132]
a=split('continuity.kmsg');b=split('after.kmsg')
assert all(i==seq(x) for i,x in enumerate(a))
print('PRE',len(a),seq(a[-1]),'RING',len(b),seq(b[0]),seq(b[-1]),'GAPS',[(seq(x),seq(y)) for x,y in zip(b,b[1:]) if seq(y)!=seq(x)+1][:16])
d={seq(x):x for x in a}
assert all(x==d[seq(x)] for x in b if seq(x) in d)
over=sum(seq(x) in d for x in b)
d.update({seq(x):x for x in b})
print('MATCH',over,'MISSING',max(d)+1-len(d))
t=time(d[3059])
for n,row in sorted(d.items()):
 v=msg(row)
 if 3045<=n<=3074 or n>3074 and re.search('fs\\(\\d+\\), cl|stream off|failed.*(CSI|stop)|CINFIFO|mismatch|NDONE|NDONE|kernel panic|ITMON|LATE_SHOT|Shot timeout|suspend.*[Ee]rror',v):
  print(n,'%.3f'%((time(row)-t)/1000),v)
print('BROKER')
for l in (p/'service.log').read_text().splitlines():
 m=re.search(r'(CSI_ROUTED |ISP_RELEASED |CAMERA_READY |(Runtime|O[Ss]|Timeout)Error: |PermissionError: |FileNotFoundError: |MCS_PENDING ).*',l)
 if m:print(re.sub(r'0x[0-9A-Fa-f]{6,}','addr',m[0])[:162])
PY
```

### 이전 정상·실패 구간과 이번 3AA·M0P 프레임 간격 비교

WSL Ubuntu · SHA256 `2d279b9af3f3b4f49cad2bd46c2ae2f73af5fd47200dee9bcda28462f0cdc662`

```bash
python3 -IB - <<'PY'
import re,hashlib,os
from pathlib import Path as P
p=P.home()/'.local/share/e850-evidence/e850-isp-observation-n3v3qoov'
def split(path):
 b=(p/path).read_bytes()
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
 assert b==b''.join(a)
 return a
def seq(b):return int(b.split(b',',2)[1])
def time(b):return int(b.split(b',',3)[2])
def msg(b):
 t=b.split(b';',1)[1].split(b'\n')[0].decode('utf8','replace')
 return re.sub('0x[0-9a-fA-F]{6,}|[0-9a-fA-F]{11,}','addr',t)[:132]
a=split('continuity.kmsg');b=split('after.kmsg')
assert all(i==seq(x) for i,x in enumerate(a))
print('PRE',len(a),seq(a[-1]),'RING',len(b),seq(b[0]),seq(b[-1]),'GAPS',[(seq(x),seq(y)) for x,y in zip(b,b[1:]) if seq(y)!=seq(x)+1][:16])
d={seq(x):x for x in a}
assert all(x==d[seq(x)] for x in b if seq(x) in d)
over=sum(seq(x) in d for x in b)
d.update({seq(x):x for x in b})
print('MATCH',over,'MISSING',max(d)+1-len(d))
import statistics as st
def compare(label,rows):
 events={}
 for r in rows:
  m=re.search(rb'\[(3XP|M0P)\]\[F(\d+)\] DONE\(([0-3])\)',r)
  if m:
   stage,i,k=m.groups();events.setdefault(stage,{})[int(i)]=time(r)
 if not b'3XP' in events or not b'M0P' in events:return
 a,b=events[b'3XP'],events[b'M0P']
 pairs=sorted(set(a)&set(b))
 dt=[a[j]-a[i] for i,j in zip(pairs,pairs[1:]) if i+1==j]
 end=[b[i]-a[i] for i in pairs]
 print(label,'pairs',len(pairs),'series',pairs[0],pairs[-1],'median-step',st.median(dt) if dt else 0,'max-step',max(dt or [0]),'time ms', (a[pairs[-1]]-a[pairs[0]])//1000,'3XP/M0P latency median,max',st.median(end),max(end),'late>16ms',sum(v>=16000 for v in end))
compare('now',d.values())
for name in ['k45r0glt','gs_al3m7','tetjwdv6','dc6msuj9']:
 file=p.parent/('e850-isp-observation-'+name)/'tail.kmsg'
 compare(name,file.read_bytes().splitlines())
for n,x in sorted(d.items()):
 v=msg(x)
 if 2515<n<3057 and re.search('mode.*(60|30)|stream on|OV5647|[dD][vV][fF][sS]|fps|internal shot|mismatch|start trigger|width.*height|sensor.*start.*\\d+',v):print(n,v)
 if n>3085 and re.search('OV5647|CSI.*(?:fcount|count)|ITMON|BUG:|Kernel panic|timeout|fault',v):print(n,v)
PY
```

### 18:01 KST 결과

4ea09b3의 사후 수집과 실시간 감시에서 순번 0~3238을 전부 복원했다. ISP 요청 183까지 반환, F185~187은 3AA NDONE이다. RAW 속도·기존 기본 부팅을 보존하고 ISP 경로에서만 수직 블랭킹을 늘리는 30 fps 후보를 검증한다. 비공개 e850-isp-observation-n3v3qoov/capture.tar 430080 B SHA256 433d97f711dfc0c50512199825ee39848a1e003a55e52430e089662ec0470823. e850-platform-obs-1e210a5dd322.json f9dc30d5d360933dcf0a673be4cc292bd2caa853b54235946efb0301eedf4a0e. EPIPE 위치 17,34 B, 442→812→1143과 이후 구간의 중복 1919행 원문 일치. 3XP·M0P 184쌍, 완료 간격 중앙값 16.010 ms, 3XP 첫·끝 2.929초. #3057 FS/FE 동시 관측, #3058 LATE_SHOT, #3059 CheckInputCritical 0x4000, F185~187 NDONE, 3AA 187/186, ISP·MCS 184/184, stop 0, IRQ·펌웨어·전원 반환. #46 정상 1886쌍의 중앙값 15.998 ms여서 간격 자체를 유일 원인으로 단정하지 않는다. 새 부팅에서 CSI_ROUTED 139 4 이후 F184까지 완료했다. RESET 또는 과거 DVS 파일 공유가 원인인 증거는 없다. OV5647 VGA 58,333,000 Hz와 HTS 1852, VTS 504에서 활성 480행 외 24행뿐이다. ISP에만 1050행을 적용해 VBLANK를 570행으로 늘리고 실제 입력 간격과 3AA/ISP/MCS 계수, Xfce, RAW 전환을 판정한다. 출력 갱신 주기는 20 Hz를 유지한다.

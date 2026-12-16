
# LAN9514 시험 중 J1 감시 재개

[이전 작업](20261216-lan-wlan_KO.md)의 600초 대기가 만료된 후 분리 확인을 받았다. Windows에서 ACM은 사라졌고 Wi-Fi SSH는 유지됐다. 사용자 계정은 역할 파일을 읽을 수 없었다. UDC는 configured로 남았고 기존 USB_LINK는 분리 전의 마지막 표식이었다. 사용자가 재연결한 뒤 COM12에서 작업 만료, 역할 변경 0회, 신호 미전달을 확인했다. 기존 신호는 재사용하지 않는다.

이번 부팅의 원본 0~1996번을 기준으로 대조했다. 442~1150의 709행은 저널의 시각·등급·본문과 모두 일치했다. 0~441에서 13행, 1151~1996에서 67행의 본문이 달랐다. 해당 구간의 저널을 원본 대신 사용하지 않는다. 442, 812의 두 고정 경계 및 그 뒤 1043~1150의 실제 우측 경계는 매번 원본과 직접 비교한다. 저널 0~2346의 해시, 커널 원본 0~2346과 284~2346의 해시도 각각 고정한다. 대기 중 새 로그 누락, 과거의 경계 이동 범위 이탈, 새 EPIPE는 중단한다.

아래는 해당 부팅에만 해당하는 WSL Ubuntu 명령이다. 첫 세부 조회는 권한 의존성 때문에 실패했으며 재실행할 필요가 없다. 개인 키와 원본 기록은 공개하지 않는다.

### 접근 모드

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-3768a1692ab1
f=/run/$unit.status
test -r "$f"
if test -e /dev/shm/$unit;then token_status=present;else token_status=absent;fi
echo UDC=$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo ROLE=$(systemctl show -p ActiveState --value "$unit")
echo USB=$(grep -cx USB_READY "$f" || true):$(grep -cx USB_RESTORED "$f" || true)
echo IDS=$(grep -c '^ROLE_WRITE ' "$f" || true)
echo LOG=ticket_$token_status
cd /sys/bus/platform/devices
ok=yes
for d in 13600000.usb 13600000.dwc3;do v=$(cat "$d/power/runtime_status" 2>/dev/null || echo unavailable);echo LOG=pm_$v;test "$v" = active || ok=no;done
stat -c 'LOG=attr_%a:%u:%g' 13600000.usb/state
if command -v sudo >/dev/null;then
 if v=$(sudo -n /usr/bin/cat /sys/bus/platform/devices/13600000.usb/state 2>/dev/null);then echo LOG=role_$v;test "$v" = b_peripheral || ok=no;else ok=no;echo LOG=no_sudo_read;fi
else echo LOG=no_sudo;ok=no;fi
p=/sys/kernel/debug/usb/13600000.dwc3/link_state
if test "$ok" != yes;then echo LOG=link_unavailable;elif test -r "$p"; then echo LOG=state_$(tr ' ' _ <"$p")
elif command -v sudo >/dev/null;then
 if v=$(sudo -n /usr/bin/cat "$p" 2>/dev/null); then echo LOG=state_$(echo "$v"|tr ' ' _);else echo LOG=no_sudo_read;fi
else echo LOG=no_sudo;fi
echo LOG=status_$(systemctl show -p Result --value $unit)_$(systemctl show -p ExecMainStatus --value $unit)
echo LOG=ticket_$(test -e /dev/shm/$unit && echo present || echo absent)
echo LOG=port_$(cat /sys/class/udc/13600000.dwc3/current_speed 2>/dev/null || echo unavailable)
echo LOG=console_$(systemctl is-active serial-getty@ttySAC0 2>/dev/null || true)
for d in /sys/bus/usb/devices/*;do
 test -r "$d/idVendor" || continue
 echo DEV=$(basename "$d"):$(cat "$d/idVendor"):$(cat "$d/idProduct")
done
for t in /sys/class/thermal/thermal_zone*/temp;do test ! -r "$t" || echo TEMP=$(cat "$t");done
grep -E '^(USB_ARCHIVE_BRIDGE |USB_LINK |ROLE_WRITE |USB_CURSOR |COMMAND_RC=|HOLD:|USB_ENUM )' "$f"|cut -c1-75|tr -c 'a-zA-Z0-9.=:,_\n-' '_'|sed 's/^/LOG=/'
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
if sys.argv[2]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 if p.stderr:print([w for w in ['Permission denied','No such file','timed out','Connection refused','denied','Connection reset','not recognized','key verification failed'] if w.encode() in p.stderr])
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(p,v) for p,v in zip(('UDC=[a-z_]+','ROLE=[a-z]+','USB=[01]:[01]','IDS=[0-4]'),out[1:5]))
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[5:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-usb-read-',suffix='.txt',delete=False) as log:
  log.write(p.stdout)
  print(Path(log.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

### COM12 재연결

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu;u=e850-usb-3768a1692ab1;cd /run/$u;echo '9f18a7e3eb93c17735f9d429110d368d9540b8a4b61a3f60468b632f6cf0b3ce  worker.py'|sha256sum -c -;echo OBS=old:$(systemctl show --value -p ActiveState $u):$(grep -c '^ROLE_WRITE ' ../$u.status || true):$(test ! -e /dev/shm/$u && echo absent); tail -1 error|tr -cd 'a-zA-Z0-9. _:\\n-'|tr ' ' _|sed 's/^/OBS=error:/';echo OBS=temps:$(cat /sys/class/thermal/thermal_zone*/temp|tr '\\n' _);echo OBS=wifi:$(cat /sys/class/net/wlan0/carrier):$(systemctl is-active e850-access);echo OBS=done","set -eu; d=/sys/bus/platform/devices/13600000; test \"$(cat $d.usb/power/runtime_status)\" = active; test \"$(cat $d.dwc3/power/runtime_status)\" = active; test \"$(cat $d.usb/state)\" = b_peripheral; t=/sys/class/udc/13600000.dwc3; p=/sys/kernel/debug/usb/13600000.dwc3/link_state;echo OBS=baseline:$(cat \"$t/current_speed\"):$(cat \"$t/state\"):$(tr ' ' _ <\"$p\");stat -c 'OBS=permissions:%a:%u:%g' \"$p\"","python3 -I -c 'exec(\"import os,hashlib,time\\nf=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nos.lseek(f,0,0)\\nlast=-1;gap=0\\nfor _ in range(18000):\\n try:b=os.read(f,65536)\\n except BrokenPipeError:print(\\\"OBS=gap:\\\",last,sep=\\\"\\\");gap+=1;continue\\n except BlockingIOError:break\\n n=int(b.split(b\\\",\\\",2)[1])\\n if n!=last+1 or n in (0,812,4795,4920):print(\\\"OBS=anchor:\\\",n,\\\":\\\",hashlib.sha256(b).hexdigest(),sep=\\\"\\\")\\n last=n\\nprint(\\\"OBS=end:\\\",last,\\\":\\\",gap,sep=\\\"\\\")\")'"]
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

### 행별 비교

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["python3 -I -c 'exec(\"import json,hashlib,re,subprocess\\nr=open(\\\"/run/e850-platform-startup.kmsg\\\",\\\"rb\\\").read()\\na=re.findall(rb\\\"(?m)^(\\\\d+),(\\\\d+),(\\\\d+),[^;]+;([^\\\\n]*)\\\",r)\\nj=[json.loads(l) for l in subprocess.check_output([\\\"journalctl\\\",\\\"-b\\\",\\\"-k\\\",\\\"--no-pager\\\",\\\"-o\\\",\\\"json\\\"]).splitlines()]\\nf=[[i[\\\"_SOURCE_MONOTONIC_TIMESTAMP\\\"],i[\\\"PRIORITY\\\"],i[\\\"MESSAGE\\\"]] for i in j]\\nb=[i for i,(l,n,t,m) in enumerate(a) if [t.decode(),str(int(l)%8),m.decode(errors=\\\"replace\\\")]!=f[i]]\\nprint(\\\"OBS=span\\\",len(a),len(j),len(b),*b[:6],sep=\\\":\\\")\\nprint(\\\"OBS=j\\\",hashlib.sha256(json.dumps(f[:2347],separators=(\\\",\\\",\\\":\\\")).encode()).hexdigest(),sep=\\\":\\\")\")'"]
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

### 줄바꿈 비교

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["python3 -I -c 'exec(\"import json,hashlib,re,subprocess\\nr=open(\\\"/run/e850-platform-startup.kmsg\\\",\\\"rb\\\").read()\\na=re.findall(rb\\\"(?m)^(\\\\d+),(\\\\d+),(\\\\d+),[^;]+;([^\\\\n]*)\\\",r)\\nj=[json.loads(l) for l in subprocess.check_output([\\\"journalctl\\\",\\\"-b\\\",\\\"-k\\\",\\\"--no-pager\\\",\\\"-o\\\",\\\"json\\\"]).splitlines()]\\nf=[[i[\\\"_SOURCE_MONOTONIC_TIMESTAMP\\\"],i[\\\"PRIORITY\\\"],i[\\\"MESSAGE\\\"]] for i in j]\\nbad=[i for i,(l,n,t,m) in enumerate(a) if [t.decode(),str(int(l)%8),m.replace(b\\\"\\\\\\\\x0a\\\",b\\\"\\\\n\\\").decode(errors=\\\"replace\\\")]!=f[i]]\\nprint(\\\"OBS=bad\\\",len(bad),len([i for i in bad if i>=442]),*bad[-10:],sep=\\\":\\\")\")'"]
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

### 차이 집계

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["python3 -I -c 'exec(\"import json,hashlib,re,subprocess\\nr=open(\\\"/run/e850-platform-startup.kmsg\\\",\\\"rb\\\").read()\\na=re.findall(rb\\\"(?m)^(\\\\d+),(\\\\d+),(\\\\d+),[^;]+;([^\\\\n]*)\\\",r)\\nj=[json.loads(l) for l in subprocess.check_output([\\\"journalctl\\\",\\\"-b\\\",\\\"-k\\\",\\\"--no-pager\\\",\\\"-o\\\",\\\"json\\\"]).splitlines()]\\nf=[[i[\\\"_SOURCE_MONOTONIC_TIMESTAMP\\\"],i[\\\"PRIORITY\\\"],i[\\\"MESSAGE\\\"]] for i in j]\\nfrom collections import Counter\\nx=Counter()\\nfor l,n,t,m in a:\\n v,w,y=f[int(n)]\\n if int(n)>=442:\\n  z=m.decode(errors=\\\"replace\\\")\\n  x[(int(v!=t.decode()),int(w!=str(int(l)%8)),int(z!=y),int(z.strip()!=y.strip()),int(int(n)<=1150))]+=1\\nfor k,v in x.items():print(\\\"OBS=diff\\\",*k,v,sep=\\\":\\\")\")'"]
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

### 관측 범위 대역 시험

```bash
python3 -I - pair dry <<'PY'
import types,hashlib,runpy,io,contextlib
net=runpy.run_path('tools/functional-acceptance/e850-network-functional.py')
src=net['usb_trial']('ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0','a'*12,'b'*64)
g={'__name__':'check'}
exec(src,g)
rows=[('6,%d,1,-;row\n'%i).encode() for i in range(1997)]
def check(events):
 def consume(fd,n):
  v=events.pop(0)
  if v is None:raise BrokenPipeError()
  return v
 g['os']=types.SimpleNamespace(read=consume)
 mon=types.SimpleNamespace(fd=-1,last=-1)
 with contextlib.redirect_stdout(io.StringIO()):
  g['verify_lan_window'](mon,rows)
 assert not events and mon.last==1150
def good(n):return [rows[442],None,rows[812],None,*rows[n:1151]]
for n in [1043,1047,1150]:check(good(n))
for i,v in [(0,None),(0,rows[441]),(1,rows[443]),(2,rows[812]+b'x'),(2,rows[813]),(3,rows[813]),(4,rows[1042]),(4,rows[1151]),(4,rows[1043]+b'x'),(5,None),(-1,rows[1151])]:
 s=good(1043);s[i]=v
 try:check(s)
 except (RuntimeError,BrokenPipeError):continue
 raise AssertionError(i)
print('historical window PASS')

PY
```

### 이전 작업 만료 확인과 준비

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
import gzip,base64
net=runpy.run_path('tools/functional-acceptance/e850-network-functional.py')
secret=secrets.token_hex(32).encode()
src=net['usb_trial'](boot,token,hashlib.sha256(secret).hexdigest())
assert secret not in src
h=hashlib.sha256(src).hexdigest()
enc=base64.b64encode(gzip.compress(src,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(enc))==src
stage='/run/e850-usb-'+token
status=stage+'.status'
extra=["set -eu;unit=e850-usb-3768a1692ab1;test ! -e /dev/shm/$unit;grep -qx USB_READY /run/$unit.status; test \"$(sha256sum /run/$unit/worker.py|cut -c1-64)\" = 9f18a7e3eb93c17735f9d429110d368d9540b8a4b61a3f60468b632f6cf0b3ce; test -z \"$(grep '^ROLE_WRITE ' /run/$unit.status || true)\"; test \"$(systemctl show --value -p ActiveState $unit)\" = failed; grep -qx 'RuntimeError: expired' /run/$unit/error;u=e850-usb-24b25780a70d;test ! -e /dev/shm/$u;test \"$(systemctl show --value -p ActiveState $u)\" = failed;test -f /run/$u.status;test -z \"$(grep '^ROLE_WRITE ' /run/$u.status || true)\";echo OBS=old_expired",f'test "$(id -u)" = 0 && test "$(findmnt -n -o FSTYPE /run)" = tmpfs && test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs && test ! -e {status} && test ! -e /dev/shm/e850-usb-{token} && mkdir -m 0700 {stage}']
extra += ["printf %s '"+enc[i:i+600]+"' >> "+stage+"/src" for i in range(0,len(enc),600)]
extra += [f"set -eu;cd {stage};base64 -d src|gzip -d > worker.py; echo '{h}  worker.py'|sha256sum -c -;systemd-run --quiet --unit=e850-usb-{token} -p Type=exec -p Restart=no -p StandardOutput=file:{status} -p StandardError=file:{stage}/error /usr/bin/python3 -I {stage}/worker.py",
f"set -eu; for i in 1 2 3 4 5;do if grep -qx USB_READY {status};then echo OBS=armed_wait;exit 0;fi;sleep 1;done; tail -1 {stage}/error|tr -cd 'a-zA-Z0-9. _:\\n-'|tr ' ' _|sed 's/^/OBS=error:/';exit 30"]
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
print('TOKEN',token,'worker',len(src),h,flush=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
info=set(subprocess.check_output(['udevadm','info','--query=property','--name=/dev/ttyUSB0'],text=True).splitlines())
assert {'ID_VENDOR_ID=0403','ID_MODEL_ID=6001','ID_USB_DRIVER=ftdi_sio'}<=info
busy=subprocess.run(['fuser','/dev/ttyUSB0'],capture_output=True)
assert busy.returncode==1 and not busy.stdout and not busy.stderr
private=Path.home()/'.local/share/e850-evidence'/('e850-usb-'+token)
private.mkdir(mode=0o700)
with (private/'key').open('xb') as f:f.write(secret)
(private/'worker.py').write_bytes(src)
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

### 작업 998bbea16f4e의 독립 관측 및 전달 모의

다음은 해당 600초 작업의 기록이다. 만료 뒤에는 전달하지 않는다. 정상 분리 전에는 dry만 실행한다.

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-998bbea16f4e
f=/run/$unit.status
test -r "$f"
if test -e /dev/shm/$unit;then token_status=present;else token_status=absent;fi
echo UDC=$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo ROLE=$(systemctl show -p ActiveState --value "$unit")
echo USB=$(grep -cx USB_READY "$f" || true):$(grep -cx USB_RESTORED "$f" || true)
echo IDS=$(grep -c '^ROLE_WRITE ' "$f" || true)
echo LOG=ticket_$token_status
for i in 1 2 3; do echo LOG=udc_$(tr ' ' _ </sys/class/udc/13600000.dwc3/state);sleep 1;done
for d in /sys/bus/usb/devices/*;do
 test -r "$d/idVendor" || continue
 echo DEV=$(basename "$d"):$(cat "$d/idVendor"):$(cat "$d/idProduct")
done
for t in /sys/class/thermal/thermal_zone*/temp;do test ! -r "$t" || echo TEMP=$(cat "$t");done
grep -E '^(USB_ARCHIVE_WINDOW |USB_LINK |ROLE_WRITE |USB_CURSOR |COMMAND_RC=|HOLD:|USB_ENUM )' "$f"|cut -c1-75|tr -c 'a-zA-Z0-9.=:,_\n-' '_'|sed 's/^/LOG=/'
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
if sys.argv[2]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(p,v) for p,v in zip(('UDC=[a-z_]+','ROLE=[a-z]+','USB=[01]:[01]','IDS=[0-4]'),out[1:5]))
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[5:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-usb-read-',suffix='.txt',delete=False) as log:
  log.write(p.stdout)
  print(Path(log.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

```bash
python3 -I - pair dry <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-998bbea16f4e
f=/run/$unit.status
test "$(grep -cx USB_READY "$f")" = 1
test "$(grep -c '^ROLE_WRITE ' "$f" || true)" = 0
systemctl is-active -q "$unit"
case "$(cat /sys/class/udc/13600000.dwc3/state)" in default|"not attached") ;; *) exit 9;; esac
test "$(id -u)" -ge 1000
umask 077
cd /dev/shm
test ! -e "$unit"
p=$(mktemp .e850-XXXXXXXX)
printf %s '<SIGNAL>' >"$p"
test "$(stat -c %s:%a "$p")" = 64:600
mv -Tn "$p" "$unit"
test ! -e "$p"
echo COMPLETE=yes
'''
assert sys.argv[1:] in (['pair','dry'],['pair','detached'])
live=sys.argv[2]=='detached'
secret='a'*64
if live:
 import os,stat,hashlib
 assert stat.S_ISCHR(os.stat('/dev/ttyUSB0').st_mode)
 info=set(subprocess.check_output(['udevadm','info','--query=property','--name=/dev/ttyUSB0'],text=True).splitlines())
 assert {'ID_VENDOR_ID=0403','ID_MODEL_ID=6001','ID_USB_DRIVER=ftdi_sio'}<=info
 busy=subprocess.run(['fuser','/dev/ttyUSB0'],capture_output=True)
 assert busy.returncode==1 and not busy.stdout and not busy.stderr
 d=Path.home()/'.local/share/e850-evidence'/'e850-usb-998bbea16f4e'
 secret=(d/'key').read_text()
 src=(d/'worker.py').read_bytes()
 assert hashlib.sha256(src).hexdigest()=='5a956f4887083e523591d8173d4986e66c7c747fa6b5db22acb1fd852a4df54a'
 assert hashlib.sha256(secret.encode()).hexdigest().encode() in src
assert re.fullmatch('[0-9a-f]{64}',secret) and target.count('<SIGNAL>')==1
target=target.replace('<SIGNAL>',secret)
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
guard=r'''
$payload=[Console]::ReadLine()
if($payload -cnotmatch '^[A-Za-z0-9+/=]{100,3000}$'){throw "payload"}
foreach($i in 1,2){
 $all=@(Get-PnpDevice -PresentOnly -ErrorAction Stop)
 if($all.Count -lt 5){throw "pnp"}
 if(@($all|Where-Object {$_.InstanceId -match 'VID_1D6B&PID_0104' -or $_.FriendlyName -match '\(COM12\)'}).Count -ne 0 -or [IO.Ports.SerialPort]::GetPortNames() -contains 'COM12'){throw "ACM still present"}
 Start-Sleep -Milliseconds 450
}
'''
script='\n'.join(ps).replace('$cli="ssh.exe"',guard+'$cli="ssh.exe"').replace('<BASE64>','$payload')+r'''
"SSH_RC="+$rc
if($rc -ne 0 -or @($r).Count -ne 1 -or [string]$r -cne "COMPLETE=yes"){exit 3}
"COMPLETE=yes"
'''
assert script.count('ssh.exe')==1 and script.count('Get-PnpDevice')==1 and script.count('$payload')==3
assert payload not in script and secret not in script
raw=script
if not live:script='$ErrorActionPreference="Stop"; [void][scriptblock]::Create([Console]::In.ReadToEnd());"PARSED"'
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
print('length',len(' '.join(args)),len(payload),flush=True)
if live:
 p=subprocess.run(args,input=(payload+'\n').encode(),capture_output=True,timeout=48)
 print('remote_rcs',re.findall(r'(?m)^SSH_RC=(\d+)\s*$',p.stdout.decode('ascii','replace')))
 print('rc',p.returncode,'err_bytes',len(p.stderr),'accepted',p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes'])
 assert not p.returncode and not p.stderr and p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes']
else:
 p=subprocess.run(args,input=raw.encode(),capture_output=True,timeout=12)
 assert p.returncode==0 and not p.stderr and p.stdout.strip()==b'PARSED'
 print('PS parse ok')
PY
```

## 분리 원인과 장치 세션의 정상 종료

작업 998bbea16f4e에서 J1을 PC 쪽에서 분리했다. Windows의 ACM이 사라졌고 DWC3 링크는 On에서 Suspend로 바뀌었다. UDC는 configured로 남았다. 미전달 상태로 다시 연결하자 addressed On 뒤 configured On으로 복귀했다. USB 역할 변경 0회. 이전의 default 전환을 기대하고 분리만 반복할 근거가 없다.

Samsung 5.10 drivers/usb/dwc3/gadget.c의 dwc3_gadget_suspend_interrupt는 링크와 gadget suspend를 처리한다. udc의 설정 해제는 보장하지 않는다. dwc3-exynos-otg.c의 dwc3_otg_store_b_sess → dwc3_otg_run_sm → dwc3_otg_statemachine에서 ID=1인 B_PERIPHERAL의 세션을 정상 종료하면 B_IDLE에 도달한다. dwc3_otg_start_gadget(0) → dwc3-exynos.c의 dwc3_exynos_gadget_disconnect_proc가 gadget을 종료하고 USB_STATE_NOTATTACHED로 갱신한다. 이 과정에서 ttyGS0 연결이 종료될 수 있어 임시 작업은 systemd에서 분리 실행한다. configfs 드라이버 해제, 강제 리셋, 저장 프로필 변경은 사용하지 않는다.

새 경로의 첫 신호는 장치 세션 종료만 허용한다. 작업자 분리 확인, Windows 두 번 미검출, FTDI와 같은 부팅의 독립 SSH 유지, 초기 configured On, 현재 연속 configured Suspend와 xHCI 미적재를 확인한다. B_IDLE·ID=1·b_sess=0, not attached, 버스와 바인딩 없음을 확인하기 전에는 호스트 신호를 보내지 않는다. 두 번째 신호는 별개의 비밀값과 시각, PC·SSH 재검사 및 장치 종료 표식을 요구한다. 보드에서도 not attached를 모듈 적재 전후에 확인하고, configured에서는 ID를 변경할 수 없다. 두 번째 신호가 없으면 최대 90초 후 정상 유휴 상태에서만 장치 모드로 복귀한다. 만료나 오류를 호스트 통과로 기록하지 않는다.

### 재연결 확인

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu;u=e850-usb-998bbea16f4e;echo OBS=role:$(cat /sys/bus/platform/devices/13600000.usb/state):$(cat /sys/class/udc/13600000.dwc3/state):$(grep -c ^ROLE_WRITE /run/$u.status || true);echo OBS=wifi:$(cat /sys/class/net/wlan0/carrier):$(systemctl is-active e850-access);echo OBS=driver:$(cat /sys/class/udc/13600000.dwc3/function|tr ' ' _); for p in /sys/kernel/config/usb_gadget/*;do test -f \"$p/UDC\" || continue;echo OBS=gadget:$(basename \"$p\"):$(cat \"$p/UDC\"):$(ls \"$p/functions\"|tr '\\n' ,);done;echo OBS=getty:$(systemctl is-active serial-getty@ttyGS0);grep '^USB_LINK ' /run/$u.status |tail -4|sed 's/^/OBS=/;s/ /_/g';echo OBS=done"]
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

### 모의 시험

```bash
python3 -I - pair dry <<'PY'
import runpy,hashlib,json,tempfile,os,io,contextlib
from pathlib import Path
net=runpy.run_path('tools/functional-acceptance/e850-network-functional.py')
key=b'a'*64
src=net['usb_trial']('ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0','1'*12,hashlib.sha256(key).hexdigest())
host={'__name__':'fixture'}
exec(src,host)
obs=json.loads((Path.home()/'.local/share/e850-evidence/e850-platform-obs-153a2d770af5.json').read_text())
trace=[r.split(':')[2] for r in obs['details'] if r.startswith('change:')]
assert trace==['configured','default','configured']
rows=[dict(path=n,id=i,**{'class':c}) for n,i,c in [('usb1','1d6b:0002','09'),('1-1','0424:9514','09'),('1-1.4','300c:5801','ff')]]
top=host['topology']
assert top(rows)['candidate']==['1-1.4']
assert not any(top(r)['candidate'] for r in [rows[1:],rows[::2],rows[:2],rows[:2]+[dict(rows[2],path='2-1.4')]])
import types
key2=b'b'*64
def worker():
 g={'__name__':'new'}
 body=net['usb_trial']('ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0','f'*12,hashlib.sha256(key).hexdigest(),host_proof=hashlib.sha256(key2).hexdigest())
 exec(body,g)
 return g
def test(case):
 h=worker()
 with tempfile.TemporaryDirectory() as d:
  t=Path(d)/'proof';p=Path(d)/'proof-host';events=[]
  def save(f,data):
   f.write_bytes(data);f.chmod(0o600)
  state=['b_peripheral','1','1'];clock=[0];samples=[0]
  def role():return dict(zip(['state','id','b_sess','retry_disable'],state+['0']))
  def read(f):
   if f==h['UDC']:return 'not attached' if state[0]=='b_idle' and case!='busy' else 'configured'
   return '1'
  def link():
   samples[0]+=1
   return ('configured','On' if samples[0]==1 or case=='on' or (case=='resume' and samples[0]>4) else 'Suspend')
  def write(mon,k,v):
   if k=='id' and v=='0':assert read(h['UDC'])=='not attached' and p.exists()
   events.append(k+v)
   state[1 if k=='id' else 2]=v
   state[0]='a_host' if state[1]=='0' else ('b_idle' if state[2]=='0' else 'b_peripheral')
   return role()
  def pause(mon,s):
   clock[0]+=s
   if not t.exists():
    save(t,key2 if case=='wrong' else key)
    if case=='early':save(p,key2)
   if state[0]=='b_idle' and clock[0]>=4 and not p.exists() and case!='timeout':
    save(p,key if case=='reused' else key2)
    if case=='stale':os.utime(p,(1,1))
  def noop(*a):pass
  h.update(TICKET=t,STAGE=Path(d),linked=noop,link_sample=link,guard=noop,pause=pause,module_file=noop,
           read=read,roles=role,role_write=write,live=lambda n:n!='xhci_exynos',
           loadone=lambda *a:events.append('load'),no_usb_mounts=noop,
           enum=lambda:rows if state[0]=='a_host' else [],bound=lambda:['test'] if state[0]=='a_host' else [],
           time=types.SimpleNamespace(monotonic=lambda:clock[0],time=__import__('time').time))
  with contextlib.redirect_stdout(io.StringIO()) as out:
   try:h['cycle'](None)
   except RuntimeError as e:
    assert str(e)==dict(on='missing_suspend',resume='resume_or_driver',wrong='proof',early='premature_host',reused='proof',stale='ticket_age',busy='device_not_idle')[case]
    assert events==(['b_sess0'] if case in ['busy','reused','stale'] else [])
    return
  if case=='timeout':assert events==['b_sess0','b_sess1'] and 'USB_RESTORED_NO_HOST' in out.getvalue()
  else:assert case=='ok' and events==['b_sess0','load','id0','id1','b_sess1'] and 'USB_DEVICE_IDLE' in out.getvalue()
for case in ['ok','on','resume','wrong','early','reused','stale','busy','timeout']:test(case)
print('two-phase 9 PASS')

PY
```

### 이전 작업 만료 후 준비

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
import gzip,base64
net=runpy.run_path('tools/functional-acceptance/e850-network-functional.py')
secret=secrets.token_hex(32).encode()
key2=secrets.token_hex(32).encode()
assert key2!=secret
src=net['usb_trial'](boot,token,hashlib.sha256(secret).hexdigest(),host_proof=hashlib.sha256(key2).hexdigest())
assert secret not in src and key2 not in src
h=hashlib.sha256(src).hexdigest()
enc=base64.b64encode(gzip.compress(src,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(enc))==src
stage='/run/e850-usb-'+token
status=stage+'.status'
extra=["set -eu;unit=e850-usb-998bbea16f4e;test ! -e /dev/shm/$unit;grep -qx USB_READY /run/$unit.status; test \"$(sha256sum /run/$unit/worker.py|cut -c1-64)\" = 5a956f4887083e523591d8173d4986e66c7c747fa6b5db22acb1fd852a4df54a; test -z \"$(grep '^ROLE_WRITE ' /run/$unit.status || true)\"; test \"$(systemctl show --value -p ActiveState $unit)\" = failed; grep -qx 'RuntimeError: expired' /run/$unit/error;u=e850-usb-24b25780a70d;test ! -e /dev/shm/$u;test \"$(systemctl show --value -p ActiveState $u)\" = failed;test -f /run/$u.status;test -z \"$(grep '^ROLE_WRITE ' /run/$u.status || true)\";echo OBS=old_expired",f'test "$(id -u)" = 0 && test "$(findmnt -n -o FSTYPE /run)" = tmpfs && test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs && test ! -e {status} && test ! -e /dev/shm/e850-usb-{token} && mkdir -m 0700 {stage}']
extra += ["printf %s '"+enc[i:i+600]+"' >> "+stage+"/src" for i in range(0,len(enc),600)]
extra += [f"set -eu;cd {stage};base64 -d src|gzip -d > worker.py; echo '{h}  worker.py'|sha256sum -c -;systemd-run --quiet --unit=e850-usb-{token} -p Type=exec -p Restart=no -p StandardOutput=file:{status} -p StandardError=file:{stage}/error /usr/bin/python3 -I {stage}/worker.py",
f"set -eu; for i in 1 2 3 4 5;do if grep -qx USB_READY {status};then echo OBS=armed_wait;exit 0;fi;sleep 1;done; tail -1 {stage}/error|tr -cd 'a-zA-Z0-9. _:\\n-'|tr ' ' _|sed 's/^/OBS=error:/';exit 30"]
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
print('TOKEN',token,'worker',len(src),h,flush=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
info=set(subprocess.check_output(['udevadm','info','--query=property','--name=/dev/ttyUSB0'],text=True).splitlines())
assert {'ID_VENDOR_ID=0403','ID_MODEL_ID=6001','ID_USB_DRIVER=ftdi_sio'}<=info
busy=subprocess.run(['fuser','/dev/ttyUSB0'],capture_output=True)
assert busy.returncode==1 and not busy.stdout and not busy.stderr
private=Path.home()/'.local/share/e850-evidence'/('e850-usb-'+token)
private.mkdir(mode=0o700)
with (private/'host').open('xb') as f:f.write(key2)
with (private/'key').open('xb') as f:f.write(secret)
(private/'worker.py').write_bytes(src)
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

## 원본 1996번까지 저널을 대조한 뒤 USB 관측 재개

### 현재 경계

WSL Ubuntu · SHA256 `ca9be6cb4b8bbb10489d44325cd0e3405f1d96e09d3d78c7057dae461624b3b3`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["python3 -I -c 'exec(\"import os,hashlib,time\\nf=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nos.lseek(f,0,0)\\nlast=-1;gap=0\\nfor _ in range(18000):\\n try:b=os.read(f,65536)\\n except BrokenPipeError:print(\\\"OBS=gap:\\\",last,sep=\\\"\\\");gap+=1;continue\\n except BlockingIOError:break\\n n=int(b.split(b\\\",\\\",2)[1])\\n if n!=last+1 or n in (0,812,4795,4920):print(\\\"OBS=anchor:\\\",n,\\\":\\\",hashlib.sha256(b).hexdigest(),sep=\\\"\\\")\\n last=n\\nprint(\\\"OBS=end:\\\",last,\\\":\\\",gap,sep=\\\"\\\")\")'"]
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

### 차이 문자

WSL Ubuntu · SHA256 `6291cc477867b51216cb249577a7c2a2c9ac51f524e20a292038f06e82df7910`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["python3 -I -c 'exec(\"import json,hashlib,re,subprocess\\nr=open(\\\"/run/e850-platform-startup.kmsg\\\",\\\"rb\\\").read()\\na=re.findall(rb\\\"(?m)^(\\\\d+),(\\\\d+),(\\\\d+),[^;]+;([^\\\\n]*)\\\",r)\\nj=[json.loads(l) for l in subprocess.check_output([\\\"journalctl\\\",\\\"-b\\\",\\\"-k\\\",\\\"--no-pager\\\",\\\"-o\\\",\\\"json\\\"]).splitlines()]\\nf=[[i[\\\"_SOURCE_MONOTONIC_TIMESTAMP\\\"],i[\\\"PRIORITY\\\"],i[\\\"MESSAGE\\\"]] for i in j]\\nfrom collections import Counter\\nc=Counter()\\nfor l,n,t,m in a[442:]:\\n z=m.decode()\\n y=f[int(n)][2]\\n if z==y:continue\\n i=next((i for i,(u,v) in enumerate(zip(z,y)) if u!=v),min(len(z),len(y)))\\n c[(ord((z+\\\" \\\")[i]),ord((y+\\\" \\\")[i]),len(z)-len(y))]+=1\\nfor k,v in c.most_common(12):print(\\\"OBS=diff\\\",*k,v,sep=\\\":\\\")\")'"]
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

### 발신자 복원

WSL Ubuntu · SHA256 `c2a2f5cc0216472fc366c58336f2cb1c2f987c094f5c5819b548c74ae1e4e5fb`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["python3 -I -c 'exec(\"import json,hashlib,re,subprocess\\nr=open(\\\"/run/e850-platform-startup.kmsg\\\",\\\"rb\\\").read()\\na=re.findall(rb\\\"(?m)^(\\\\d+),(\\\\d+),(\\\\d+),[^;]+;([^\\\\n]*)\\\",r)\\nj=[json.loads(l) for l in subprocess.check_output([\\\"journalctl\\\",\\\"-b\\\",\\\"-k\\\",\\\"--no-pager\\\",\\\"-o\\\",\\\"json\\\"]).splitlines()]\\nbad=[]\\nfor l,n,t,m in a[442:]:\\n d=j[int(n)]\\n y=d[\\\"MESSAGE\\\"]\\n if m.decode()==y:continue\\n if m.decode()!=d.get(\\\"SYSLOG_IDENTIFIER\\\",\\\"\\\")+\\\"[\\\"+d.get(\\\"SYSLOG_PID\\\",\\\"\\\")+\\\"]: \\\"+y:bad.append(int(n))\\nprint(\\\"OBS=bad\\\",len(bad),*bad[:12],sep=\\\":\\\")\\nprint(\\\"OBS=p\\\",hashlib.sha256(json.dumps([[d.get(\\\"SYSLOG_IDENTIFIER\\\"),d.get(\\\"SYSLOG_PID\\\")]for d in j[:2347]],separators=(\\\",\\\",\\\":\\\")).encode()).hexdigest(),sep=\\\":\\\")\")'"]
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

### 헤더 대조

WSL Ubuntu · SHA256 `d2bde4c024e7f106329367b3c310dc359b4010d356bbfe9c4cdfa83f3bdd6c90`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["python3 -I -c 'exec(\"import json,hashlib,re,subprocess\\nr=open(\\\"/run/e850-platform-startup.kmsg\\\",\\\"rb\\\").read()\\na=re.findall(rb\\\"(?m)^(\\\\d+),(\\\\d+),(\\\\d+),[^;]+;([^\\\\n]*)\\\",r)\\nj=[json.loads(l) for l in subprocess.check_output([\\\"journalctl\\\",\\\"-b\\\",\\\"-k\\\",\\\"--no-pager\\\",\\\"-o\\\",\\\"json\\\"]).splitlines()]\\nfor i in (1218,1219,1222):\\n d=j[i]\\n m=a[i][3].decode()\\n y=d[\\\"MESSAGE\\\"]\\n z=d.get(\\\"SYSLOG_IDENTIFIER\\\",\\\"\\\")+\\\"[\\\"+d.get(\\\"SYSLOG_PID\\\",\\\"\\\")+\\\"]: \\\"\\n print(\\\"OBS=diff\\\",i,int(m.startswith(z)),int(m.endswith(y)),len(z),len(m)-len(y),*map(ord,m[:15]),sep=\\\":\\\")\")'"]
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

### 역슬래시 변환 대조

WSL Ubuntu · SHA256 `5a2aaea439767feed1bd5271aec0ffe3d61ecd343f13ada6bb0d73aec5c1bf4f`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["python3 -I -c 'exec(\"import json,hashlib,re,subprocess\\nr=open(\\\"/run/e850-platform-startup.kmsg\\\",\\\"rb\\\").read()\\na=re.findall(rb\\\"(?m)^(\\\\d+),(\\\\d+),(\\\\d+),[^;]+;([^\\\\n]*)\\\",r)\\nj=[json.loads(l) for l in subprocess.check_output([\\\"journalctl\\\",\\\"-b\\\",\\\"-k\\\",\\\"--no-pager\\\",\\\"-o\\\",\\\"json\\\"]).splitlines()]\\nfor i in (1218,1219,1222):\\n m=a[i][3].decode()[12:]\\n y=j[i][\\\"MESSAGE\\\"]\\n k=next(k for k in range(len(y)) if y[k]!=m[k])\\n print(\\\"OBS=diff\\\",i,int(m==y.replace(chr(92),chr(92)+\\\"x5c\\\")),ord(y[k]),*map(ord,m[k:k+4]),sep=\\\":\\\")\")'"]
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

### 경계 회귀

WSL Ubuntu · SHA256 `f1b6b0a8bec986aa206f138fb34d842d221f573460359e4f6c5aeee37388ff03`

```bash
python3 -I - pair dry <<'PY'
import types,hashlib,runpy,io,contextlib
net=runpy.run_path('tools/functional-acceptance/e850-network-functional.py')
src=net['usb_trial']('ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0','a'*12,'b'*64)
g={'__name__':'check'}
exec(src,g)
rows=[('6,%d,1,-;row\n'%i).encode() for i in range(1997)]
def check(events):
 def consume(fd,n):
  v=events.pop(0)
  if v is None:raise BrokenPipeError()
  return v
 g['os']=types.SimpleNamespace(read=consume)
 mon=types.SimpleNamespace(fd=-1,last=-1)
 with contextlib.redirect_stdout(io.StringIO()):
  g['verify_lan_window'](mon,rows)
 assert not events and mon.last==1996
def good(n):return [rows[442],None,rows[812],None,*rows[n:1997]]
for n in [1043,1047,1150,1166,1996]:check(good(n))
for i,v in [(0,None),(0,rows[441]),(1,rows[443]),(2,rows[812]+b'x'),(2,rows[813]),(3,rows[813]),(4,rows[1042]),(4,b'6,1997,1,-;row\n'),(4,rows[1043]+b'x'),(5,None),(-1,rows[1151])]:
 s=good(1043);s[i]=v
 try:check(s)
 except (RuntimeError,BrokenPipeError):continue
 raise AssertionError(i)
print('historical window PASS')


PY
```

### 준비

WSL Ubuntu · SHA256 `bb42792d77614040b3a40bbce8490d7762b8923f07f12796950799fad5adc7df`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
import gzip,base64
net=runpy.run_path('tools/functional-acceptance/e850-network-functional.py')
secret=secrets.token_hex(32).encode()
key2=secrets.token_hex(32).encode()
assert key2!=secret
src=net['usb_trial'](boot,token,hashlib.sha256(secret).hexdigest(),host_proof=hashlib.sha256(key2).hexdigest())
assert secret not in src and key2 not in src
h=hashlib.sha256(src).hexdigest()
enc=base64.b64encode(gzip.compress(src,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(enc))==src
stage='/run/e850-usb-'+token
status=stage+'.status'
extra=["set -eu;unit=e850-usb-be5b98f4562f;test ! -e /dev/shm/$unit;test ! -e /dev/shm/$unit-host; ! grep -qx USB_READY /run/$unit.status; test \"$(sha256sum /run/$unit/worker.py|cut -c1-64)\" = c0346304745dd5e56ef2f721cac14c0a67d8064639efed8255f3c5720fc0eeae; test -z \"$(grep '^ROLE_WRITE ' /run/$unit.status || true)\"; test \"$(systemctl show --value -p ActiveState $unit)\" = failed; grep -qx 'RuntimeError: window_boundary' /run/$unit/error;u=e850-usb-998bbea16f4e;test ! -e /dev/shm/$u;test \"$(systemctl show --value -p ActiveState $u)\" = failed;test -f /run/$u.status;test -z \"$(grep '^ROLE_WRITE ' /run/$u.status || true)\";echo OBS=old_failed_no_signal",f'test "$(id -u)" = 0 && test "$(findmnt -n -o FSTYPE /run)" = tmpfs && test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs && test ! -e {status} && test ! -e /dev/shm/e850-usb-{token} && mkdir -m 0700 {stage}']
extra += ["printf %s '"+enc[i:i+600]+"' >> "+stage+"/src" for i in range(0,len(enc),600)]
extra += [f"set -eu;cd {stage};base64 -d src|gzip -d > worker.py; echo '{h}  worker.py'|sha256sum -c -;systemd-run --quiet --unit=e850-usb-{token} -p Type=exec -p Restart=no -p StandardOutput=file:{status} -p StandardError=file:{stage}/error /usr/bin/python3 -I {stage}/worker.py",
f"set -eu; for i in 1 2 3 4 5;do if grep -qx USB_READY {status};then echo OBS=armed_wait;exit 0;fi;sleep 1;done; tail -1 {stage}/error|tr -cd 'a-zA-Z0-9. _:\\n-'|tr ' ' _|sed 's/^/OBS=error:/';exit 30"]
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
print('TOKEN',token,'worker',len(src),h,flush=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
info=set(subprocess.check_output(['udevadm','info','--query=property','--name=/dev/ttyUSB0'],text=True).splitlines())
assert {'ID_VENDOR_ID=0403','ID_MODEL_ID=6001','ID_USB_DRIVER=ftdi_sio'}<=info
busy=subprocess.run(['fuser','/dev/ttyUSB0'],capture_output=True)
assert busy.returncode==1 and not busy.stdout and not busy.stderr
private=Path.home()/'.local/share/e850-evidence'/('e850-usb-'+token)
private.mkdir(mode=0o700)
with (private/'host').open('xb') as f:f.write(key2)
with (private/'key').open('xb') as f:f.write(secret)
(private/'worker.py').write_bytes(src)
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

## f364a46ae03d 실측 절차

기록 보존용이다. 11efaf7에서 생성한 작업자 25756 B SHA256 `2709f2ae89eb51251d64aa1e1e6f4949ea671841099cda99deb17e89a6e7ad12`로 한 번만 진행했다. 연결 상태에서는 두 신호를 dry로 파싱한 뒤 SSH로 상태를 읽었다. 사용자 J1 분리 확인 뒤에만 장치 종료, 5초 대기, Host 승인, 16초 대기, 상태 확인을 순서대로 실행했다. 실패 시 재전송하지 않는다. 임시 신호는 게시하지 않는다. 복귀 확인과 PC 재인식 이후에만 COM12로 원본을 대조한다.

### SSH 현황

WSL Ubuntu · SHA256 `abcb9e235d494a0737d52c055408058fbb9cc8157c3d820294ef672288f88f41`

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-f364a46ae03d
f=/run/$unit.status
test -r "$f"
if test -e /dev/shm/$unit;then token_status=present;else token_status=absent;fi
echo UDC=$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo ROLE=$(systemctl show -p ActiveState --value "$unit")
echo USB=$(grep -cx USB_READY "$f" || true):$(grep -cx USB_RESTORED "$f" || true)
echo IDS=$(grep -c '^ROLE_WRITE ' "$f" || true)
echo LOG=ticket_$token_status
for i in 1 2 3; do echo LOG=udc_$(tr ' ' _ </sys/class/udc/13600000.dwc3/state);sleep 1;done
for d in /sys/bus/usb/devices/*;do
 test -r "$d/idVendor" || continue
 echo DEV=$(basename "$d"):$(cat "$d/idVendor"):$(cat "$d/idProduct")
done
for t in /sys/class/thermal/thermal_zone*/temp;do test ! -r "$t" || echo TEMP=$(cat "$t");done
grep -E '^(USB_DEVICE |USB_DEVICE_IDLE|USB_RESTORED|USB_ARCHIVE_WINDOW |USB_LINK |ROLE_WRITE |USB_CURSOR |COMMAND_RC=|HOLD:|USB_ENUM )' "$f"|cut -c1-75|tr -c 'a-zA-Z0-9.=:,_\n-' '_'|sed 's/^/LOG=/'
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
if sys.argv[2]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(p,v) for p,v in zip(('UDC=[a-z_]+','ROLE=[a-z]+','USB=[01]:[01]','IDS=[0-4]'),out[1:5]))
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[5:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-usb-read-',suffix='.txt',delete=False) as log:
  log.write(p.stdout)
  print(Path(log.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

### 장치 종료 신호

WSL Ubuntu · SHA256 `4bad00071f2d91970f99b5bbbb53ea120a0e77a5dea57b3b6c83f8bc7b42c08b`

```bash
python3 -I - pair detached <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-f364a46ae03d
f=/run/$unit.status
test "$(grep -cx USB_READY "$f")" = 1
test "$(grep -c '^ROLE_WRITE ' "$f" || true)" = 0
systemctl is-active -q "$unit"
test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured
test "$(grep '^USB_LINK ' "$f"|tail -1)" = "USB_LINK configured Suspend"
test ! -e "/dev/shm/$unit-host"
test "$(id -u)" -ge 1000
umask 077
cd /dev/shm
test ! -e "$unit"
p=$(mktemp .e850-XXXXXXXX)
printf %s '<SIGNAL>' >"$p"
test "$(stat -c %s:%a "$p")" = 64:600
mv -Tn "$p" "$unit"
test ! -e "$p"
echo COMPLETE=yes
'''
assert sys.argv[1:] in (['pair','dry'],['pair','detached'])
live=sys.argv[2]=='detached'
secret='a'*64
if live:
 import os,stat,hashlib
 assert stat.S_ISCHR(os.stat('/dev/ttyUSB0').st_mode)
 info=set(subprocess.check_output(['udevadm','info','--query=property','--name=/dev/ttyUSB0'],text=True).splitlines())
 assert {'ID_VENDOR_ID=0403','ID_MODEL_ID=6001','ID_USB_DRIVER=ftdi_sio'}<=info
 busy=subprocess.run(['fuser','/dev/ttyUSB0'],capture_output=True)
 assert busy.returncode==1 and not busy.stdout and not busy.stderr
 d=Path.home()/'.local/share/e850-evidence'/'e850-usb-f364a46ae03d'
 secret=(d/'key').read_text()
 src=(d/'worker.py').read_bytes()
 assert hashlib.sha256(src).hexdigest()=='2709f2ae89eb51251d64aa1e1e6f4949ea671841099cda99deb17e89a6e7ad12'
 assert hashlib.sha256(secret.encode()).hexdigest().encode() in src
assert re.fullmatch('[0-9a-f]{64}',secret) and target.count('<SIGNAL>')==1
target=target.replace('<SIGNAL>',secret)
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
guard=r'''
$payload=[Console]::ReadLine()
if($payload -cnotmatch '^[A-Za-z0-9+/=]{100,3000}$'){throw "payload"}
foreach($i in 1,2){
 $all=@(Get-PnpDevice -PresentOnly -ErrorAction Stop)
 if($all.Count -lt 5){throw "pnp"}
 if(@($all|Where-Object {$_.InstanceId -match 'VID_1D6B&PID_0104' -or $_.FriendlyName -match '\(COM12\)'}).Count -ne 0 -or [IO.Ports.SerialPort]::GetPortNames() -contains 'COM12'){throw "ACM still present"}
 Start-Sleep -Milliseconds 450
}
'''
script='\n'.join(ps).replace('$cli="ssh.exe"',guard+'$cli="ssh.exe"').replace('<BASE64>','$payload')+r'''
"SSH_RC="+$rc
if($rc -ne 0 -or @($r).Count -ne 1 -or [string]$r -cne "COMPLETE=yes"){exit 3}
"COMPLETE=yes"
'''
assert script.count('ssh.exe')==1 and script.count('Get-PnpDevice')==1 and script.count('$payload')==3
assert payload not in script and secret not in script
raw=script
if not live:script='$ErrorActionPreference="Stop"; [void][scriptblock]::Create([Console]::In.ReadToEnd());"PARSED"'
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
print('length',len(' '.join(args)),len(payload),flush=True)
if live:
 p=subprocess.run(args,input=(payload+'\n').encode(),capture_output=True,timeout=48)
 print('remote_rcs',re.findall(r'(?m)^SSH_RC=(\d+)\s*$',p.stdout.decode('ascii','replace')))
 print('rc',p.returncode,'err_bytes',len(p.stderr),'accepted',p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes'])
 assert not p.returncode and not p.stderr and p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes']
else:
 p=subprocess.run(args,input=raw.encode(),capture_output=True,timeout=12)
 assert p.returncode==0 and not p.stderr and p.stdout.strip()==b'PARSED'
 print('PS parse ok')
PY
```

### Host 신호

WSL Ubuntu · SHA256 `abe1380c80ff889cf9f07876d2a74f10c056a5b2960b1f60505422ba1a6ebf05`

```bash
python3 -I - pair detached <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-f364a46ae03d
f=/run/$unit.status
test "$(grep -cx USB_READY "$f")" = 1
test "$(grep -c '^ROLE_WRITE ' "$f" || true)" = 1
systemctl is-active -q "$unit"
test "$(cat /sys/class/udc/13600000.dwc3/state)" = "not attached"
test "$(grep -cx USB_DEVICE_IDLE "$f")" = 1
test "$(grep -cx 'ROLE_WRITE b_sess=0' "$f")" = 1
test -f "/dev/shm/$unit"
unit=$unit-host
test "$(id -u)" -ge 1000
umask 077
cd /dev/shm
test ! -e "$unit"
p=$(mktemp .e850-XXXXXXXX)
printf %s '<SIGNAL>' >"$p"
test "$(stat -c %s:%a "$p")" = 64:600
mv -Tn "$p" "$unit"
test ! -e "$p"
echo COMPLETE=yes
'''
assert sys.argv[1:] in (['pair','dry'],['pair','detached'])
live=sys.argv[2]=='detached'
secret='a'*64
if live:
 import os,stat,hashlib
 assert stat.S_ISCHR(os.stat('/dev/ttyUSB0').st_mode)
 info=set(subprocess.check_output(['udevadm','info','--query=property','--name=/dev/ttyUSB0'],text=True).splitlines())
 assert {'ID_VENDOR_ID=0403','ID_MODEL_ID=6001','ID_USB_DRIVER=ftdi_sio'}<=info
 busy=subprocess.run(['fuser','/dev/ttyUSB0'],capture_output=True)
 assert busy.returncode==1 and not busy.stdout and not busy.stderr
 d=Path.home()/'.local/share/e850-evidence'/'e850-usb-f364a46ae03d'
 secret=(d/'host').read_text()
 src=(d/'worker.py').read_bytes()
 assert hashlib.sha256(src).hexdigest()=='2709f2ae89eb51251d64aa1e1e6f4949ea671841099cda99deb17e89a6e7ad12'
 assert hashlib.sha256(secret.encode()).hexdigest().encode() in src
assert re.fullmatch('[0-9a-f]{64}',secret) and target.count('<SIGNAL>')==1
target=target.replace('<SIGNAL>',secret)
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
guard=r'''
$payload=[Console]::ReadLine()
if($payload -cnotmatch '^[A-Za-z0-9+/=]{100,3000}$'){throw "payload"}
foreach($i in 1,2){
 $all=@(Get-PnpDevice -PresentOnly -ErrorAction Stop)
 if($all.Count -lt 5){throw "pnp"}
 if(@($all|Where-Object {$_.InstanceId -match 'VID_1D6B&PID_0104' -or $_.FriendlyName -match '\(COM12\)'}).Count -ne 0 -or [IO.Ports.SerialPort]::GetPortNames() -contains 'COM12'){throw "ACM still present"}
 Start-Sleep -Milliseconds 450
}
'''
script='\n'.join(ps).replace('$cli="ssh.exe"',guard+'$cli="ssh.exe"').replace('<BASE64>','$payload')+r'''
"SSH_RC="+$rc
if($rc -ne 0 -or @($r).Count -ne 1 -or [string]$r -cne "COMPLETE=yes"){exit 3}
"COMPLETE=yes"
'''
assert script.count('ssh.exe')==1 and script.count('Get-PnpDevice')==1 and script.count('$payload')==3
assert payload not in script and secret not in script
raw=script
if not live:script='$ErrorActionPreference="Stop"; [void][scriptblock]::Create([Console]::In.ReadToEnd());"PARSED"'
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
print('length',len(' '.join(args)),len(payload),flush=True)
if live:
 p=subprocess.run(args,input=(payload+'\n').encode(),capture_output=True,timeout=48)
 print('remote_rcs',re.findall(r'(?m)^SSH_RC=(\d+)\s*$',p.stdout.decode('ascii','replace')))
 print('rc',p.returncode,'err_bytes',len(p.stderr),'accepted',p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes'])
 assert not p.returncode and not p.stderr and p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes']
else:
 p=subprocess.run(args,input=raw.encode(),capture_output=True,timeout=12)
 assert p.returncode==0 and not p.stderr and p.stdout.strip()==b'PARSED'
 print('PS parse ok')
PY
```

### ACM 복귀 대조

WSL Ubuntu · SHA256 `0f6d312039fe1f9eb3c3ff1ca06a34307674b0233f23d25983eea7255f722320`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu;u=e850-usb-f364a46ae03d;echo OBS=role:$(cat /sys/bus/platform/devices/13600000.usb/state):$(cat /sys/class/udc/13600000.dwc3/state):$(grep -c ^ROLE_WRITE /run/$u.status || true);echo OBS=wifi:$(cat /sys/class/net/wlan0/carrier):$(systemctl is-active e850-access);echo OBS=driver:$(cat /sys/class/udc/13600000.dwc3/function|tr ' ' _); for p in /sys/kernel/config/usb_gadget/*;do test -f \"$p/UDC\" || continue;echo OBS=gadget:$(basename \"$p\"):$(cat \"$p/UDC\"):$(ls \"$p/functions\"|tr '\\n' ,);done;echo OBS=getty:$(systemctl is-active serial-getty@ttyGS0);grep '^USB_LINK ' /run/$u.status |tail -4|sed 's/^/OBS=/;s/ /_/g';echo OBS=done","set -eu; d=/run/e850-usb-f364a46ae03d; test ! -s \"$d/error\";grep -qx USB_RESTORED \"$d.status\"; sha256sum \"$d/host.json\" \"$d.status\" \"$d/worker.py\"|cut -c1-64|sed s/^/OBS=hash:/; grep \"^USB_DEVICE \" \"$d.status\"|tr \" \" _|sed s/^/OBS=/; echo OBS=temps:$(cat /sys/class/thermal/thermal_zone*/temp|tr \"\\n\" ,);echo OBS=services:$(systemctl is-active e850-wifi e850-access wpa_supplicant@wlan0|tr \"\\n\" ,); echo OBS=done"]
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

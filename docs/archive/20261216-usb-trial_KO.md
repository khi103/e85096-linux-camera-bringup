# J1과 USB Host 한시 시험

e2cb046 [분리 관찰](20261216-usb-route_KO.md) 후속이다. 기존 [네트워크 시험](../../tools/functional-acceptance/e850-network-functional.py)의 COMMON, USB 및 [안전 함수](../../tools/functional-acceptance/wlan-boot/e850-wlan-boot.py)를 사용한다. 설치된 서비스 파일은 수정하지 않는다. 원래 54ea526d…와 당시에 고정한 호출자는 e2cb046에 보존했다. 새 경로는 usb_trial만 호출하고 이전 기본 실행을 사용하지 않는다.

Host 실험은 일시적으로만 사용한다. 실기기에서 작업자가 J1 분리를 확인해야 한다. Windows ACM 미연결 확인, 다른 FTDI 유지, 같은 부팅의 인증된 SSH로 짧은 유효시간의 일회성 확인을 전송해야 한다. 그 전에는 모듈 적재와 역할 전환을 실행하지 않는다. 대상에서 UDC 안정성 및 조건을 전후로 점검한다. Ethernet 모듈을 적재하거나 외부 기기를 연결하지 않는다. USB_RESTORED와 실제 상태를 확인하기 전에는 J1 재연결을 지시하지 않는다. 시리얼 단절 시 자동 재시도하지 않는다. 루트 허브 → 0424:9514 → 직접 하위 경로로 관찰한다. 300c:5801은 비교 후보이고 NPU 동작 합격을 뜻하지 않는다.

## 검증과 실제 결과

- e2cb046 기준 r3에서 시험했다. 과거 USB 기본 호출의 HDMI 안내와 Ethernet 적재, WLAN 재시험은 실행하지 않았다. 아래 코드는 당시의 한시 작업을 보존한 기록이다. 이번 일회 확인은 소비됐다. 이후 부팅에서 실행하려면 실제 부팅의 검토된 기준점과 복구 자료가 필요하다. CLI에서 아래 단계를 임의 재실행하지 않는다.
- 직전 관찰 기록을 대역으로 읽고 현재 대상 함수로 재생했다. 실제 전송과 별도로 진행한 모의 시험이다. 첫 단계 시리얼 호출의 압축과 길이 제한은 기존 preflight.plan과 동일한 방식이다. 상태 조회에서 ROLE은 systemd 실행 상태, USB는 준비·복귀 표식 수, IDS는 역할 쓰기 횟수다.
- 기존 커널 로그의 EPIPE 812→3664 및 812→3685는 기동 원본의 끝 1996을 넘는다. 원문을 복원하지 않았다. 기존 보존 자료와 이번 journal의 초기 4796개 시각·priority·본문, 실제 기록의 경계와 새 시험 시작점까지 대조했다. 이전 seq1248 지연은 EXT4 재마운트가 확인된 기동 구간이고 이후 저장소 오류 0개다. seq2164–2307 중 75개가 기존 펌웨어 초기화 문구와 일치했다. 임시 작업에서 이전의 누락과 별도로 기준점 이후의 새 간격·EPIPE·온도·저장소·커널 이상을 계속 감시했다.
- 실제 xHCI는 xhci-hcd-exynos.3.auto로 연결됐다. id와 b_sess 쓰기 및 읽기 확인, 8초 관찰, 복귀 모두 성공했다. USB 2.0 루트 1d6b:0002에서 포트 1개, USB 3.0 루트 1d6b:0003은 포트 0개다. host.json에는 루트 둘만 있다. LAN9514 미열거, NPU 하위 미확인. UDC configured와 COM12 root 응답, 41/40/39°C, 실패 서비스 0, ext4 오류 0.
- Samsung 5.10 drivers/usb/host/xhci-exynos.c의 두 devm_phy_get 실패 문구는 같다. seq4880 한 줄만으로 실패한 PHY를 특정할 수 없다. DT에 usb2-phy만 있고 maximum-speed가 high-speed인 점, USB2 버스 등록과 일치하는지 추가 확인한다. seq4881은 xhci_l2_support=0이어서 속성 읽기 성공(ret=0) 뒤에도 출력된다. seq4905는 drivers/usb/core/hub.c에서 SuperSpeed 루트의 bNbrPorts=0에 대한 -ENODEV다. USB2 하위 U16의 전원 문제와 분리한다. 어느 메시지도 숨기지 않는다.
- WSL 개인 보존 e850-platform-obs-86a73e1ae897.json, e850-usb-read-cqyubrws.txt, e850-platform-obs-2d79517d1051.json, e850-platform-obs-fdc43be810bc.json. 해시와 실패 경로는 [실험 이력](../EXPERIMENT_LOG.md)에 있다.

## WSL Ubuntu 실행 기록

공통 코드는 USB 시험 본체와 기존 COM12·Wi-Fi SSH 경로를 사용했다. 이전 비활성 준비본은 7574d277624e와 343e76ec4a41, 실제 한시 작업은 86a73e1ae897이다. 아래 재생은 실제 부팅 파일에 접근하지 않는다.

```bash
python3 -I - pair dry <<'PY'
import runpy,hashlib,json,tempfile,os,io,contextlib
from pathlib import Path
net=runpy.run_path('tools/functional-acceptance/e850-network-functional.py')
key=b'a'*64
src=net['usb_trial']('0'*64,'1'*12,hashlib.sha256(key).hexdigest())
host={'__name__':'fixture'}
exec(src,host)
obs=json.loads((Path.home()/'.local/share/e850-evidence/e850-platform-obs-153a2d770af5.json').read_text())
trace=[r.split(':')[2] for r in obs['details'] if r.startswith('change:')]
assert trace==['configured','default','configured']
rows=[dict(path=n,id=i,**{'class':c}) for n,i,c in [('usb1','1d6b:0002','09'),('1-1','0424:9514','09'),('1-1.4','300c:5801','ff')]]
top=host['topology']
assert top(rows)['candidate']==['1-1.4']
assert not any(top(r)['candidate'] for r in [rows[1:],rows[::2],rows[:2],rows[:2]+[dict(rows[2],path='2-1.4')]])
def test(scenario):
 with tempfile.TemporaryDirectory() as d:
  t=Path(d)/'proof'
  t.write_bytes(key if scenario!='wrong' else b'b'*64)
  t.chmod(0o600)
  if scenario=='old':os.utime(t,(1,1))
  events=[];state=['b_peripheral','1','1'];reads=iter(trace[:2]+[trace[2] if scenario=='reset' else 'default']*15)
  def roles():return dict(zip(['state','id','b_sess','retry_disable'],state+['0']))
  def read(p):
   if p==host['UDC']:return next(reads)
   return '1'
  def write(mon,k,v):
   events.append(k+v)
   state[1 if k=='id' else 2]=v
   state[0]='a_host' if state[1]=='0' else ('b_idle' if state[2]=='0' else 'b_peripheral')
   return roles()
  def noop(*args):pass
  host.update(TICKET=t,STAGE=Path(d),linked=noop,guard=noop,pause=noop,module_file=noop,
              read=read,roles=roles,role_write=write,live=lambda n:n!='xhci_exynos',
              loadone=lambda *a:events.append('load'),no_usb_mounts=noop,
              enum=lambda:rows if state[0]=='a_host' else [],bound=lambda: ['test'] if state[0]=='a_host' else [])
  with contextlib.redirect_stdout(io.StringIO()) as out:
   try:host['cycle'](None)
   except RuntimeError as ex:
    assert str(ex)=={'reset':'udc_changed','old':'ticket_age','wrong':'proof'}[scenario] and not events
    return
  assert scenario=='valid' and events==['load','b_sess0','id0','id1','b_sess1'] and 'USB_RESTORED' in out.getvalue()
for scenario in ['wrong','old','reset','valid']:test(scenario)
print('host fixture PASS')
import types
tail=src.decode().split('    last = None\n    lost = False')[1].split('def run_trial')[0]
exec('def play(mon,fields,progress=75):\n    last = None\n    lost = False'+tail,host)
fields={i:('101','6') for i in [812,3664,3665,4795]}
for i in range(3664,4796):fields[i]=('101','6')
real=host['os']
def replay(events):
 mon=types.SimpleNamespace(last=None,fd=-1,drain=lambda:None)
 def step(*args):
  n=events.pop(0)
  if n<0:raise BrokenPipeError()
  return ('6,%d,101,-;sample'%n).encode()
 host['os']=types.SimpleNamespace(read=step)
 try:host['play'](mon,fields)
 except RuntimeError:return False
 finally:host['os']=real
 return mon.last==4795
assert replay([4795])
assert replay([812,-1,*range(3664,4796)]) and replay([812,-1,*range(3685,4796)])
assert not replay([812,-1,4795])
assert not replay([812,-1,3664,3666])
assert not replay([812,-1,3664,-1])
assert not replay([812,3664])
assert not replay([4796])
print('cursor tests pass')
PY
```

### 임시 전송과 대기

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846'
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
extra=[f'test "$(id -u)" = 0 && test "$(findmnt -n -o FSTYPE /run)" = tmpfs && test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs && test ! -e {status} && test ! -e /dev/shm/e850-usb-{token} && mkdir -m 0700 {stage}']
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

### 독립 SSH 상태 확인

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4])+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-86a73e1ae897
f=/run/$unit.status
test -r "$f"
echo UDC=$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo ROLE=$(systemctl show -p ActiveState --value "$unit")
echo USB=$(grep -cx USB_READY "$f" || true):$(grep -cx USB_RESTORED "$f" || true)
echo IDS=$(grep -c '^ROLE_WRITE ' "$f" || true)
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE)=[a-z0-9_:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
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
 assert not p.returncode and not p.stderr and len(out)==6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(p,v) for p,v in zip(('UDC=[a-z_]+','ROLE=[a-z]+','USB=[01]:[01]','IDS=[0-4]'),out[1:-1]))
PY
```

### 실제 분리 확인 직후 한 번만 사용한 전달 경로

```bash
python3 -I - pair detached <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4])+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-86a73e1ae897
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
 d=Path.home()/'.local/share/e850-evidence'/'e850-usb-86a73e1ae897'
 secret=(d/'key').read_text()
 src=(d/'worker.py').read_bytes()
 assert hashlib.sha256(src).hexdigest()=='68db7d2201541be533be0acd4f128f9dbaa198d06c39899c8c0c0af0a80d60e9'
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
 print('rc',p.returncode,'err_bytes',len(p.stderr),'accepted',p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes'])
 assert not p.returncode and not p.stderr and p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes']
else:
 p=subprocess.run(args,input=raw.encode(),capture_output=True,timeout=12)
 assert p.returncode==0 and not p.stderr and p.stdout.strip()==b'PARSED'
 print('PS parse ok')
PY
```

### 복귀 증거

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4])+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-86a73e1ae897
f=/run/$unit.status
test -r "$f"
echo UDC=$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo ROLE=$(systemctl show -p ActiveState --value "$unit")
echo USB=$(grep -cx USB_READY "$f" || true):$(grep -cx USB_RESTORED "$f" || true)
echo IDS=$(grep -c '^ROLE_WRITE ' "$f" || true)
for d in /sys/bus/usb/devices/*;do
 test -r "$d/idVendor" || continue
 echo DEV=$(basename "$d"):$(cat "$d/idVendor"):$(cat "$d/idProduct")
done
for t in /sys/class/thermal/thermal_zone*/temp;do test ! -r "$t" || echo TEMP=$(cat "$t");done
grep -E '^(ROLE_WRITE |USB_CURSOR |COMMAND_RC=|HOLD:|USB_ENUM )' "$f"|cut -c1-75|tr -c 'a-zA-Z0-9.=:,_\n-' '_'|sed 's/^/LOG=/'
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

### COM12 복귀 후 원본 경로 확인

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu; cd /run/e850-usb-86a73e1ae897; echo '68db7d2201541be533be0acd4f128f9dbaa198d06c39899c8c0c0af0a80d60e9  worker.py'|sha256sum -c -; test -s host.json; test \"$(grep -cx USB_RESTORED $PWD.status)\" = 1; echo OBS=host:$(sha256sum host.json|cut -d' ' -f1);python3 -I -c 'import json\nd=json.load(open(\"host.json\"))\nprint(\"OBS=driver\",*d[\"drivers\"],sep=\":\")\nfor x in d[\"devices\"]:print(\"OBS=device\",x[\"path\"],x[\"id\"],x[\"class\"],sep=\":\")';echo OBS=udc:$(cat /sys/class/udc/13600000.dwc3/state); for n in state id b_sess;do echo OBS=$n:$(cat /sys/bus/platform/devices/13600000.usb/$n);done;echo OBS=errs:$(cat /sys/fs/ext4/mmcblk0p24/errors_count)","set -eu;set -- /sys/kernel/debug/pinctrl/139b0000.pinctrl*; test \"$#\" = 1 && test -d \"$1\" || exit 30; for n in pins pinmux-pins;do a=$(grep -F '(gpg1-6)' \"$1/$n\") || exit 31; test \"$(printf '%s\\n' \"$a\"|wc -l)\" = 1 || exit 32; printf 'OBS=%s:%s\\n' \"$n\" \"$(printf '%s' \"$a\"|tr ' ()' '___')\";done;echo OBS=temps:$(cat /sys/class/thermal/thermal_zone*/temp|tr '\\n' _);echo OBS=failed:$(systemctl --failed --no-legend |wc -l)","set -eu; journalctl -b -k --no-pager -o json | python3 -I -c 'import json,re,sys\nfor i,l in enumerate(sys.stdin):\n if i<4827:continue\n r=json.loads(l);s=str(r.get(\"MESSAGE\",\"\"))\n if re.search(\"usb [0-9]|hub [0-9]|xhci|portsc|Vbus|vbus|host mode|OTG SM|new (high|full|low)-speed|not responding|descriptor read\",s,re.I) and not re.search(\"serial|address|MAC|password|manufacturer|product:\",s,re.I):\n  print(\"OBS=event\",i,r[\"PRIORITY\"],re.sub(\"[^a-zA-Z0-9_.,:+/@=-]\",\"_\",s[:135]),sep=\":\")' |tail -48"]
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

### 전원 상태 확인

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu;for r in /sys/class/regulator/regulator.*;do n=$(cat \"$r/name\");case \"$n\" in vmmc|vdd_ldo30|vdd_ldo32|vdd33_usb) echo OBS=reg:$n:$(basename \"$(readlink -f \"$r/of_node\")\");for k in state microvolts min_microvolts max_microvolts num_users;do if test -r \"$r/$k\";then echo OBS=$n:$k:$(cat \"$r/$k\");fi;done;for f in \"$r\"/consumer:*;do if test -L \"$f\";then echo OBS=user:$n:$(basename \"$f\");fi;done;;esac;done;echo OBS=complete","set -eu; journalctl -b -k --no-pager -o short-monotonic |grep -E '(vmmc|vdd_ldo30|vdd_ldo32|vdd33_usb): (disabling|failed|enabling)'|sed -E 's/^.*(vmmc|vdd_ldo30|vdd_ldo32|vdd33_usb): ([a-z]+).*$/OBS=boot:\\1:\\2/';echo OBS=done"]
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

### 이전 점검의 대상 명령

기존 COM12 호출에서 전송한 extra 배열이다. 이전 준비본 해시에 연결된 읽기 전용 명령이다.

```python
# diag
extra=["set -eu; cd /run/e850-usb-7574d277624e; echo '0368adba66b97e3d6a5c5e9b970085a5ec949a07192f08aeb942bec83a9a6bfa  worker.py'|sha256sum -c -; python3 -I -c 'import runpy,re\nd=runpy.run_path(\"worker.py\")\nfor n in (\"linked\",\"initial\",\"temperature\",\"module_file\",\"KernelMonitor\"):\n try:\n  if n==\"KernelMonitor\":\n   m=d[n]();m.drain();print(\"OBS=last:\"+str(m.last));m.close()\n  elif n==\"module_file\":d[n](\"xhci_exynos\")\n  else:d[n]()\n  print(\"OBS=\"+n+\":ok\")\n except Exception as ex: print(\"OBS=\"+n+\":\"+type(ex).__name__+\":\"+re.sub(\"[^a-zA-Z0-9_.-]\",\"_\",str(ex))[:90])\n'","set -eu; cd /run/e850-usb-7574d277624e; echo '0368adba66b97e3d6a5c5e9b970085a5ec949a07192f08aeb942bec83a9a6bfa  worker.py'|sha256sum -c -; python3 -I -c 'import runpy,os\nd=runpy.run_path(\"worker.py\");m=d[\"KernelMonitor\"]();count=0;first=last=None\nwhile True:\n try:b=os.read(m.fd,65536)\n except BlockingIOError:break\n a,txt=b.split(b\";\",1);prio,num=map(int,a.split(b\",\")[:2])\n if first==None:first=num\n if last!=None and last+1!=num:raise ValueError()\n last=num\n if prio%8<=2 or d[\"FAULT\"].search(txt):\n  count+=1\n  if count<=8: print(\"OBS=fault:%s:%s:%s\"%(num,prio%8,bool(d[\"FAULT\"].search(txt))))\nprint(\"OBS=range:%s:%s:%s\"%(first,last,count))'"]
# range
extra=["cd /run/e850-usb-7574d277624e && echo '0368adba66b97e3d6a5c5e9b970085a5ec949a07192f08aeb942bec83a9a6bfa  worker.py'|sha256sum -c - && python3 -I -c 'import os,runpy,time\nd=runpy.run_path(\"worker.py\")\nm=d[\"KernelMonitor\"]()\ni=-1\nlo=g1=e1=f1=0\nend=time.monotonic()+4\nwhile time.monotonic()<end:\n try:b=os.read(m.fd,65536)\n except BlockingIOError:break\n except OSError as e:\n  e1+=1\n  print(\"OBS=errno:\",e.errno,i,sep=\":\")\n  if e1>3:break\n  continue\n a,t=b.split(b\";\",1)\n v,n=map(int,a.split(b\",\")[:2])\n if i<0:lo=n\n elif n!=i+1:\n  g1+=1\n  if g1<4:print(\"OBS=gap\",i,n,sep=\":\")\n if v%8<=2 or d[\"FAULT\"].search(t):\n  f1+=1\n  if f1<5:print(\"OBS=fault\",n,v%8,sep=\":\")\n i=n\nprint(\"OBS=range\",lo,i,g1,e1,f1,sep=\":\")'","set -eu; stat -c OBS=start:%s /run/e850-platform-startup.kmsg; sha256sum /run/e850-platform-startup.kmsg|cut -c1-64|sed 's/^/OBS=sha:/'"]
# jr
extra=["set -eu;find /run -xdev -maxdepth 4 -type f -name '*.kmsg' -print |while read -r f;do echo OBS=archive:$(basename \"$f\"):$(stat -c %s \"$f\"):$(grep -aE '^[0-9]+,[0-9]+,' \"$f\"|tail -1|cut -d, -f2):$(sha256sum \"$f\"|cut -d' ' -f1);done;echo OBS=root:$(findmnt -nr -o SOURCE,FSTYPE /|tr ' ' _);echo OBS=store:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=sys:$(systemctl is-system-running);echo OBS=watch:$(systemctl is-active e850-route-848c9d69a178 || true)","set -eu; cd /run/e850-usb-7574d277624e; echo '0368adba66b97e3d6a5c5e9b970085a5ec949a07192f08aeb942bec83a9a6bfa  worker.py'|sha256sum -c -; journalctl -b -k --no-pager -o json | python3 -I -c 'import json,sys,runpy\np=runpy.run_path(\"worker.py\")[\"FAULT\"]\nrows=[json.loads(r) for r in sys.stdin]\nts=[int(r.get(\"_SOURCE_MONOTONIC_TIMESTAMP\",-1)) for r in rows]\nerr=[r for r in rows if int(r.get(\"PRIORITY\",7))<=2 or p.search(str(r.get(\"MESSAGE\",\"\")).encode())]\nprint(\"OBS=journal\",len(rows),min(ts),max(ts),len(err),sep=\":\")\nfor r in err[:6]:print(\"OBS=alert\",r.get(\"_SOURCE_MONOTONIC_TIMESTAMP\",-1),r.get(\"PRIORITY\",7),sep=\":\")'"]
# jclass
extra=["set -eu; cd /run/e850-usb-7574d277624e; echo '0368adba66b97e3d6a5c5e9b970085a5ec949a07192f08aeb942bec83a9a6bfa  worker.py'|sha256sum -c -; journalctl -b -k --no-pager -o json|python3 -I -c 'import json,re,sys,runpy,collections\np=runpy.run_path(\"worker.py\")[\"FAULT\"]\nc=collections.Counter()\nfor i,l in enumerate(sys.stdin):\n r=json.loads(l);v=int(r.get(\"PRIORITY\",7));s=str(r.get(\"MESSAGE\",\"\"));m=p.search(s.encode())\n if v<=2 or m:\n  key=re.sub(\"[^A-Za-z0-9_.-]\",\"_\",s[:38]) if not m else re.sub(\"[^A-Za-z0-9_.-]\",\"_\",m[0].decode())\n  c[(v,key,i<2395)]+=1\nfor (v,key,early),n in c.most_common(26):print(\"OBS=alert\",v,key,early,n,sep=\":\")'","set -eu; journalctl -b -k -o json --no-pager|python3 -I -c 'import sys,json\na=list(map(json.loads,sys.stdin))\nfor i in [812,1996,2394,3664,4795]:\n r=a[i];print(\"OBS=idx\",i,r.get(\"_SOURCE_MONOTONIC_TIMESTAMP\"),r.get(\"PRIORITY\"),sep=\":\")\nprint(\"OBS=keys\",\",\".join(sorted(a[2394])),sep=\":\")';cat /run/e850-platform-startup.kmsg|grep -E '^[0-9]+,(812|1996),'|cut -d, -f1-3|sed 's/^/OBS=arc:/'"]
# apm
extra=["set -eu; cd /run/e850-usb-7574d277624e; echo '0368adba66b97e3d6a5c5e9b970085a5ec949a07192f08aeb942bec83a9a6bfa  worker.py'|sha256sum -c -; journalctl -b -k --no-pager -o json|python3 -I -c 'import json,sys,hashlib,runpy\np=runpy.run_path(\"worker.py\")[\"FAULT\"]\na=list(map(json.loads,sys.stdin))[:4796]\nf=[i for i,r in enumerate(a) if p.search(str(r[\"MESSAGE\"]).encode())]\nprint(\"OBS=fault\",*f,sep=\":\")\nprint(\"OBS=hash:\"+hashlib.sha256(json.dumps([[r[\"_SOURCE_MONOTONIC_TIMESTAMP\"],r[\"PRIORITY\"],r[\"MESSAGE\"]] for r in a],separators=(\",\",\":\")).encode()).hexdigest())\nprint(\"OBS=count\",len(a),a[4795][\"_SOURCE_MONOTONIC_TIMESTAMP\"],sep=\":\")'","set -eu; cd /run/e850-usb-7574d277624e; echo '0368adba66b97e3d6a5c5e9b970085a5ec949a07192f08aeb942bec83a9a6bfa  worker.py'|sha256sum -c -; journalctl -b -k --no-pager -o json|python3 -I -c 'import json,re,sys,hashlib\np=\"/usr/local/libexec/e850-wlan-boot.py\"\nb=open(p,\"rb\").read()\nassert hashlib.sha256(b).hexdigest()==\"374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14\"\nx=b[b.index(b\"WLBT_APM_PROGRESS =\"):b.index(b\"ZONES =\")]\nexec(x)\na=list(map(json.loads,sys.stdin))\nz=[(i,r[\"MESSAGE\"]) for i,r in enumerate(a) if int(r[\"PRIORITY\"])<=2]\nprint(\"OBS=apm\",len(z),min(i for i,s in z),max(i for i,s in z),sum(1 for i,s in z if WLBT_APM_PROGRESS.fullmatch(s.replace(\"\\n\",\"\\\\x0a\").encode())),sep=\":\")'"]
# bound
extra=["cd /run/e850-usb-343e76ec4a41 && echo 'f7a337af6cd923a6378f5e8f90555df147743ecff656e0f03b086a125b42d892  worker.py'|sha256sum -c - && python3 -I -c 'import os,runpy,time\nd=runpy.run_path(\"worker.py\")\nm=d[\"KernelMonitor\"]()\ni=-1\nlo=g1=e1=f1=0\nend=time.monotonic()+4\nwhile time.monotonic()<end:\n try:b=os.read(m.fd,65536)\n except BlockingIOError:break\n except OSError as e:\n  e1+=1\n  print(\"OBS=errno:\",e.errno,i,sep=\":\")\n  if e1>3:break\n  continue\n a,t=b.split(b\";\",1)\n v,n=map(int,a.split(b\",\")[:2])\n if i<0:lo=n\n elif n!=i+1:\n  g1+=1\n  if g1<4:print(\"OBS=gap\",i,n,sep=\":\")\n if v%8<=2 or d[\"FAULT\"].search(t):\n  f1+=1\n  if f1<5:print(\"OBS=fault\",n,v%8,sep=\":\")\n i=n\nprint(\"OBS=range\",lo,i,g1,e1,f1,sep=\":\")'"]
```

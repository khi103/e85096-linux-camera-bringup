
# RAM 전원 시험 후 무선 인증 재개

[LAN9514 시험](20261216-lan9514_KO.md)에서 U-Boot가 저장된 ports DT와 initramfs를 읽고 RAM의 LDO24만 변경했다. eMMC의 DT와 boot1 환경은 이전과 일치했다. Linux에서 vdd_lan enabled 3300000 µV, 사용자 1개, dwmmc2 소비자 없음, USB PHY의 LDO11 enabled, NPU LDO30 disabled. 허브 인식과 NPU 동작은 별도다.

설치된 WLAN 서비스는 모듈을 올리고 무선 인터페이스와 규제를 확인한 뒤 온도를 검사한다. 실패하면 ExecStartPost의 인증이 실행되지 않는다. 77개 Live, flags 0x1003, PHY 존재, 인증 서비스 inactive와 일치했다. LITTLE0의 초기 중단 값은 미기록이다. 현재의 정상 온도로 당시 위험을 부정할 수 없다.

무선 인증은 기존 드라이버와 부팅 설정을 유지하고 저장된 서비스의 PHY·규제·펌웨어·열 보호·저장소 조건을 다시 확인한 뒤 한 번만 시작한다. 기동 원본과 커널 링에 함께 남은 구간 전체가 일치해야 하며 0~2346과 284~2346은 각각 원본 SHA256으로 검증한다. 이후 순번 손실은 중단한다. 이 경로에는 insmod나 역할 전환이 없다. 인증 후에만 기존 DNS, Tailscale, 전용 SSH를 사용한다. 보드의 e850-wifi 실패 기록은 유지한다. 정상 자동 연결 합격과 구분한다.

다음은 해당 부팅 전용 WSL Ubuntu 명령이다. 원본·비밀번호·네트워크 주소는 공개하지 않는다. 새 설치용 실행 파일이 아니다.

### 첫 상태 조회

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
extra=["set -eu;for r in /sys/class/regulator/regulator.*; do n=$(basename \"$(readlink -f \"$r/of_node\")\"); case \"$n\" in LDO24|LDO25|LDO30|LDO11) echo OBS=$n:$(cat \"$r/name\"):$(cat \"$r/state\"):$(cat \"$r/microvolts\"):$(cat \"$r/num_users\"):$(find \"$r/\" -maxdepth 1 -name 'consumer*' -printf '%f,');;esac; done;echo OBS=temps:$(cat /sys/class/thermal/thermal_zone*/temp|tr '\\n' _); echo OBS=cpu:$(cat /sys/devices/system/cpu/online):$(cat /proc/sys/kernel/tainted);echo OBS=ext4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=bootro:$(cat /sys/block/mmcblk0boot1/force_ro);echo OBS=active:$(sha256sum /boot/e850-r3-tmu-trial/ov5647.dtb|cut -c1-64)","set -eu;echo OBS=mmc:$(basename \"$(readlink -f /sys/class/mmc_host/mmc0/device)\"):$(find -L /sys/class/mmc_host/mmc1 -maxdepth 1 -name 'mmc*:*' -printf x|wc -c); echo OBS=mods:$(wc -l </proc/modules):$(awk '{print $1,$5}' /proc/modules|LC_ALL=C sort|sha256sum|cut -c1-64);echo OBS=failed:$(systemctl --failed --no-legend --no-pager|wc -l);for svc in e850-platform e850-hdmi-init e850-wifi e850-remote-dns ssh; do echo OBS=$svc:$(systemctl is-active \"$svc\");done; echo OBS=link:$(cat /sys/class/net/wlan0/operstate):$(cat /sys/class/net/wlan0/carrier);echo OBS=usb:$(cat /sys/class/udc/*/state):$(cat /sys/bus/platform/devices/13600000.usb/state);echo OBS=deferred:$(wc -l </sys/kernel/debug/devices_deferred)","python3 -I -c 'exec(\"import os,hashlib,time\\nf=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nos.lseek(f,0,0);h=hashlib.sha256();n=-1;first=last=count=0\\nfor _ in range(16000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n p,i=map(int,b.split(b\\\",\\\",2)[:2])\\n assert i==n+1;n=i;h.update(b)\\n if p%8<=2:\\n  if count==0:first=n\\n  last=n;count+=1\\nprint(\\\"OBS=k:\\\",n,\\\":\\\",h.hexdigest(),\\\":\\\",first,\\\":\\\",last,\\\":\\\",count,sep=\\\"\\\")\")'","set -eu;echo OBS=env:$(dd if=/dev/mmcblk0boot1 bs=65536 skip=0 count=2 status=none|sha256sum|cut -c1-64);echo OBS=gui:$(systemctl is-active e850-access.service); echo OBS=auto:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64);echo OBS=up:$(cut -d. -f1 /proc/uptime);echo OBS=TX:$(cat /sys/class/net/wlan0/statistics/tx_errors);echo OBS=sd:$(cat /sys/class/mmc_host/mmc1/uevent|wc -l);echo OBS=done"]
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

### 온도 중단 근거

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
extra=["set -eu; echo OBS=wifi:$(systemctl is-active e850-wifi):$(systemctl is-active e850-access);journalctl -b -u e850-wifi.service -o cat --no-pager|grep -E '^WLAN_(BOOT_STOP|KMSG|MMC_)|^RuntimeError:'|tail -8|sed -E 's/[^a-zA-Z0-9_.:-]/_/g;s/^/OBS=reason:/'|cut -c1-145;echo OBS=errs:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=env:$(dd if=/dev/mmcblk0boot1 bs=65536 count=2 status=none|sha256sum|cut -c1-64);echo OBS=archive:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64);echo OBS=end","set -eu; journalctl -b -k --no-pager -o cat |grep -Ei 'I/O error|EXT4-fs (error|warning)|JBD2:|Unexpected interrupt latency|WARNING: CPU|BUG: |dwmmc.*(fail|error|timeout)|NETDEV WATCHDOG|vdd_lan|slsi_net_tx_timeout|Unable to handle|thermal.*fail'|sed -E 's/[^a-zA-Z0-9_.:-]/_/g;s/^/OBS=k:/'|cut -c1-145|head -12;echo OBS=done","python3 -I -c 'exec(\"import os,hashlib,time\\nf=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nos.lseek(f,0,0)\\nlast=-1;gap=0\\nfor _ in range(18000):\\n try:b=os.read(f,65536)\\n except BrokenPipeError:print(\\\"OBS=gap:\\\",last,sep=\\\"\\\");gap+=1;continue\\n except BlockingIOError:break\\n n=int(b.split(b\\\",\\\",2)[1])\\n if n!=last+1 or n in (0,812,4795,4920):print(\\\"OBS=anchor:\\\",n,\\\":\\\",hashlib.sha256(b).hexdigest(),sep=\\\"\\\")\\n last=n\\nprint(\\\"OBS=end:\\\",last,\\\":\\\",gap,sep=\\\"\\\")\")'"]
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

### 서비스와 무선 장치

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
extra=["set -eu;for n in e850-wifi systemd-networkd wpa_supplicant@wlan0 e850-remote-dns e850-access ssh;do echo OBS=$n:$(systemctl is-active $n):$(systemctl show --value -p Result $n):$(systemctl show -p Requires --value $n|tr ' ' _);done;echo OBS=flags:$(cat /sys/class/net/wlan0/flags):$(cat /sys/class/net/wlan0/operstate):$(cat /sys/class/net/wlan0/carrier);echo OBS=worker:$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -c1-64);echo OBS=panic:$(cat /sys/module/scsc_mx/parameters/disable_recovery_handling); echo OBS=thermal:$(cat /sys/class/thermal/thermal_zone*/temp|tr '\\n' _):$(cat /sys/class/thermal/thermal_zone*/mode|tr '\\n' _);echo OBS=done","set -eu; journalctl -b -u e850-wifi -o cat --no-pager|awk '/^WLAN_/{split($0,a,\" \");n[a[1]]++}END{for(k in n)print \"OBS=event:\"k\":\"n[k]}';echo OBS=kernel:$(journalctl -k -b --no-pager -o cat|grep -Eic 'I/O error|EXT4-fs (error|warning)|JBD2:.*(error|abort)|WARNING: CPU:|BUG: |NETDEV WATCHDOG|slsi_net_tx_timeout|Unable to handle|acpm_tmu.*IPC error|firmware panic');echo OBS=ext4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=units:$(systemctl --failed --no-legend --no-pager |awk '{print $1}'|tr '\\n' _);echo OBS=done","python3 -I -c 'exec(\"import os,hashlib,time\\nf=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nos.lseek(f,0,0);h=hashlib.sha256();n=None;first=last=count=0\\nfor _ in range(16000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n p,i=map(int,b.split(b\\\",\\\",2)[:2])\\n assert n is None or i==n+1;n=i;h.update(b)\\n if p%8<=2:\\n  if count==0:first=n\\n  last=n;count+=1\\nprint(\\\"OBS=k:\\\",n,\\\":\\\",h.hexdigest(),\\\":\\\",first,\\\":\\\",last,\\\":\\\",count,sep=\\\"\\\")\")'"]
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

### 두 로그 원인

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
extra=["set -eu; journalctl -b -k --no-pager -o cat |grep -Ei 'I/O error|EXT4-fs (error|warning)|JBD2:.*(error|abort)|WARNING: CPU:|BUG: |NETDEV WATCHDOG|slsi_net_tx_timeout|Unable to handle|acpm_tmu.*IPC error|firmware panic'|sed -E 's/[^a-zA-Z0-9_.:-]/_/g;s/^/OBS=kernel:/'|cut -c1-140;for u in e850-remote-dns e850-access e850-tailscaled wpa_supplicant@wlan0;do echo OBS=$u:$(systemctl show -p After --value $u|tr ' ' ,|cut -c1-225); done; echo OBS=state:$(systemctl is-active e850-tailscaled):$(systemctl is-active e850-access);echo OBS=done","set -eu; echo OBS=profile:$(stat -c %a.%u.%g /etc/wpa_supplicant/wpa_supplicant-wlan0.conf);echo OBS=phy:$(basename \"$(readlink -f /sys/class/net/wlan0/phy80211)\"); echo OBS=tx:$(cat /sys/class/net/wlan0/statistics/tx_errors);echo OBS=zones:$(cat /sys/class/thermal/thermal_zone*/temp|tr '\\n' _); echo OBS=jobs:$(systemctl list-jobs --no-legend --no-pager|wc -l);echo OBS=wpa:$(systemctl show -p Type --value wpa_supplicant@wlan0);echo OBS=done"]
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

### 호스트 모의 시험

```bash
python3 -I - pair dry <<'PY'
import runpy,hashlib,tempfile,subprocess,types,os,re
from pathlib import Path
a=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')['tmu_worker']()
path=Path('tools/functional-acceptance/wlan-boot/verified-storage-progress.patch')
with tempfile.TemporaryDirectory() as loc:
 p=Path(loc)/'e850-wlan-boot.py';p.write_bytes(a)
 subprocess.run(['patch','--batch','--fuzz=0',str(p)],input=path.read_bytes(),check=True)
 b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14'
import inspect,types,hashlib
net=runpy.run_path('tools/functional-acceptance/e850-network-functional.py')
s=net['usb_trial']('ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0','a'*12,'b'*64,auth_only=True)
h={'__name__':'test'}
exec(b,h)
a={'__name__':'check'}
exec(s,a)
for v in a.copy().values():
 if isinstance(v,types.FunctionType) and v.__globals__ is a:
  assert not inspect.getclosurevars(v).unbound.intersection({'KernelMonitor','time','os','sys','read','P','command','linked','platform_ready','initial','lan_cursor','need','temps'})
for msg,expected in [(b'printk: debug: skip boot console de-registration.',False),(b'Kernel virtual for debug: 0x1234',False),(b'BUG: test',True),(b'I/O error',True)]:
 assert bool(a['FAULT'].search(msg))==expected
assert set(['firmware','root_healthy','MODULES','STORAGE_FAULT','early_storage_event','WLBT_APM_PROGRESS','DHCP_SHA'])<=set(h)
assert 'insmod' not in s.decode() and s.count(b"'--no-block','start',service")==1
class M:
 def drain(self):pass
 def close(self):pass
def test(scenario):
 events=[]
 g=dict(a)
 exec(s,g)
 class Stub:
  def __init__(self,path): self.path=str(path)
  def __truediv__(self,n):return Stub(self.path+'/'+n)
  def resolve(self,strict):return types.SimpleNamespace(name='phy0')
  def glob(self,n):return ['panic']
 def query(args,**kwargs):
  if args[0]=='journalctl':return 'WLAN_BOOT_STOP thermal state LITTLE0'
  return {'wpa_supplicant@wlan0.service':'inactive','e850-wifi.service':'failed','systemd-networkd.service':'active'}[args[-1]]
 def cmd(args,m):
  if args[0]=='systemctl':
   assert args==['systemctl','--no-block','start','wpa_supplicant@wlan0.service']
   events.append('start')
  elif 'reg' in args:return 'country 00: DFS-UNSET (2402 - 2472 @ 40), (N/A, 20), (N/A)'
  else:return '' if scenario=='phy' else '* 2412 MHz [1] (20.0 dBm)'
 def temp():
  if scenario=='temp':raise RuntimeError('temp')
 def read(p):
  return {'state':'configured','flags':'0x1003','carrier':'0','disable_recovery_handling':'1'}[str(getattr(p,'path',p)).split('/')[-1]]
 g.update(KernelMonitor=M,lan_cursor=lambda mon:dict(h,firmware=lambda:None,root_healthy=lambda:scenario!='storage'),platform_ready=lambda:None,initial=lambda:None,subprocess=types.SimpleNamespace(check_output=query),P=Stub,file_mode=lambda p,m:scenario!='mode',digest=lambda p:h['DHCP_SHA'],read=read,live=lambda n:scenario!='module',command=cmd,temps=temp,time=types.SimpleNamespace(sleep=lambda n:None))
 try:g['resume_auth']()
 except RuntimeError as e:
  assert str(e)==dict(temp='temp',phy='channel',mode='profile',module='drivers',storage='storage')[scenario] and events==[]
  return
 assert scenario=='pass' and events==['start']
for case in ('temp','phy','mode','module','storage','pass'):test(case)
print('resume fixtures PASS')
PY
```

### 인증 재개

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
src=net['usb_trial'](boot,token,hashlib.sha256(secret).hexdigest(),auth_only=True)
assert secret not in src
h=hashlib.sha256(src).hexdigest()
enc=base64.b64encode(gzip.compress(src,mtime=0)).decode()
assert gzip.decompress(base64.b64decode(enc))==src
stage='/run/e850-wifi-resume-'+token
status=stage+'.status'
extra=[f'test "$(id -u)" = 0 && test "$(findmnt -n -o FSTYPE /run)" = tmpfs && test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs && test ! -e {status} && test ! -e /dev/shm/e850-usb-{token} && mkdir -m 0700 {stage}']
extra += ["printf %s '"+enc[i:i+600]+"' >> "+stage+"/src" for i in range(0,len(enc),600)]
extra += [f"set -eu;cd {stage};base64 -d src|gzip -d > worker.py; echo '{h}  worker.py'|sha256sum -c -; if python3 -I worker.py >result 2>error; then cat result; grep -qx OBS=auth_requested result;else cat result;tail -1 error|tr -cd 'a-zA-Z0-9. _:\\n-'|tr ' ' _|sed 's/^/OBS=error:/';exit 30;fi", "set -eu; echo OBS=wpa:$(systemctl is-active wpa_supplicant@wlan0):$(cat /sys/class/net/wlan0/carrier)"]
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
private=Path.home()/'.local/share/e850-evidence'/('e850-wifi-resume-'+token)
private.mkdir(mode=0o700)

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

### 30eee6a의 기록 시작점 대조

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
extra=["python3 -I -c 'exec(\"import hashlib,re,os\\nA=open(\\\"/run/e850-platform-startup.kmsg\\\",\\\"rb\\\").read()\\nv=re.split(rb\\\"(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)\\\",A)[1:]\\nn=len(v)\\nf=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=None\\nwhile len(v)<2347:\\n b=os.read(f,65536);i=int(b.split(b\\\",\\\")[1])\\n if a==None:a=i;assert a<n\\n if i<n:assert v[i]==b\\n else:assert i==len(v);v.append(b)\\nD=lambda i:hashlib.sha256(b\\\"\\\".join(v[i:])).hexdigest()\\nprint(\\\"OBS=range\\\",a,n,D(0),*[i for i in range(n) if D(i)==\\\"bd07d8fc556ec69f367d4613bc051513f2cea04669a1dfabb3169af47d19ed65\\\"],sep=\\\":\\\")\")'"]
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

### 인증 후 원격 복구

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
extra=["set -eu;test \"$(cat /sys/class/net/wlan0/carrier)\" = 1;test \"$(cat /sys/class/net/wlan0/operstate)\" = up;systemctl is-active --quiet wpa_supplicant@wlan0.service;test -n \"$(ip -o -4 addr show dev wlan0 scope global)\";test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0; test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured;echo OBS=wifi_up;test \"$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -c1-64)\" = 374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14;python3 -I -c 'import runpy;runpy.run_path(\"/usr/local/libexec/e850-wlan-boot.py\")[\"temperature\"]()';systemctl --no-block start e850-access.service;echo OBS=access_request","set -eu;for i in 1 2 3 4 5 6;do systemctl is-active --quiet e850-access.service && break;sleep 1;done; for u in e850-remote-dns e850-tailscaled e850-access;do echo OBS=$u:$(systemctl is-active $u);done;echo OBS=tx:$(cat /sys/class/net/wlan0/statistics/tx_errors);echo OBS=temps:$(cat /sys/class/thermal/thermal_zone*/temp|tr '\\n' _);echo OBS=done"]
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

```bash
python3 -I - live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured
systemctl is-active --quiet e850-access.service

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
if sys.argv[1]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 print('rc',p.returncode,'stderr',len(p.stderr),'out',p.stdout[:100])
 assert not p.returncode and not p.stderr and p.stdout.splitlines()==[b'SSH_RC=0',b'COMPLETE=yes']
PY
```

기존 [USB 전환](20261216-usb-trial_KO.md)의 모의 시험과 준비 명령에만 이번 새 부팅 해시를 대입했다. 서명 값은 실행마다 새로 생성한다. 실제 전환은 아직 수행하지 않았다. J1의 PC 쪽 USB만 분리됐다는 작업자 확인과 Windows 미인식, FTDI 및 동일 부팅 SSH 연결이 모두 요구된다. 이전 작업의 대기 상태나 키는 재사용하지 않는다.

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

### J1 분리 전 상태 점검

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-426038198e05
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

결과는 UDC=configured, ROLE=active, USB=1:0, IDS=0, COMPLETE=yes였다. 다음은 [이전 USB 시험](20261216-usb-trial_KO.md)의 전달과 복귀 확인 경로를 이 부팅에 맞춘 모의 실행이다. 실제 분리 확인 전에는 dry만 사용한다. 물리 확인 뒤에도 작업이 만료됐거나 UDC, FTDI, 부팅, 소비된 신호 상태가 다르면 전환하지 않는다.

```bash
python3 -I - pair dry <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-426038198e05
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
 d=Path.home()/'.local/share/e850-evidence'/'e850-usb-426038198e05'
 secret=(d/'key').read_text()
 src=(d/'worker.py').read_bytes()
 assert hashlib.sha256(src).hexdigest()=='617d474d0baeaf1c00dc0cb22839170c0616dd0e3dd84cd63c31cb30eeee67fc'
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

```bash
python3 -I - pair dry <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-426038198e05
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

## J1 분리 후 장치 설정 유지

2026-12-16 12:01 KST. 8e91309의 위 명령에서 분리 확인 뒤 전달 모드를 detached로 지정했다. Windows에 COM12가 없고 전달 파일도 없었으나 보드는 configured를 유지했다. rc3, 실제 역할 변경 0회. 뒤이어 같은 읽기 명령을 live로 실행했다. 호스트 전환 자체가 실행되지 않았다. 재연결 뒤 COM12, b_peripheral, 별도 무선 접근이 유지됐다. 예전 분리에서 default였다는 사실로 이번 연결 상태를 결정할 수 없다.

Samsung 5.10 drivers/usb/dwc3/gadget.c의 dwc3_gadget_disconnect_interrupt와 dwc3_gadget_reset_interrupt는 각각 NOTATTACHED 및 기본 상태로 가는 경로다. dwc3_gadget_suspend_interrupt는 링크 상태를 바꿔도 UDC 설정 상태가 남을 수 있다. 이번 분리 중 실제 DSTS는 미측정이다. debugfs.c의 dwc3_link_state_show는 장치 모드에서 DSTS를 읽고 debug.h의 dwc3_gadget_hs_link_string으로 표시한다. 두 runtime_status와 장치 역할을 확인하고 읽기만 한다. Suspend나 Disconnected라는 문자열 하나로 실제 케이블 분리와 전원 상태를 확정하지 않는다.

[기존 제어기](../../tools/functional-acceptance/e850-network-functional.py)의 대기 구간에서만 UDC와 link_state 변화를 묶어 저장한다. 대기할 때의 시작값은 configured와 On이다. 사용자 분리 확인, Windows 부재, FTDI, SSH, 같은 부팅과 1회 신호, 기존 UDC와 역할 검사는 유지한다.

### 신호 파일과 UDC 대조

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
unit=e850-usb-426038198e05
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

### 재연결 후 DWC3 관측 경로 확인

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
extra=["set -eu;echo OBS=udc:$(cat /sys/class/udc/13600000.dwc3/state); for d in /sys/bus/platform/devices/{13600000.usb,13600000.dwc3};do echo OBS=rpm:$(basename \"$d\"):$(cat \"$d/power/runtime_status\");done;for p in /sys/kernel/debug/usb/*/link_state /sys/kernel/debug/13600000.dwc3/link_state;do test -e \"$p\" || continue; echo OBS=debug:$p;done; echo OBS=service:$(systemctl is-active e850-usb-426038198e05);echo OBS=rolewrites:$(grep -c '^ROLE_WRITE ' /run/e850-usb-426038198e05.status || true);echo OBS=done","set -eu;journalctl -b -k -o cat --no-pager|grep -Ei '(dwc3|gadget|android_work|g_serial|configfs|ttyGS0|USB_STATE).*(suspend|disconnect|connect|reset|resume|configur)'|tail -15|sed -E 's/[^a-zA-Z0-9_.:-]/_/g;s/^/OBS=msg:/'|cut -c1-150;echo OBS=done"]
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

### 활성 장치 기준값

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
extra=["set -eu; d=/sys/bus/platform/devices/13600000; test \"$(cat $d.usb/power/runtime_status)\" = active; test \"$(cat $d.dwc3/power/runtime_status)\" = active; test \"$(cat $d.usb/state)\" = b_peripheral; t=/sys/class/udc/13600000.dwc3; p=/sys/kernel/debug/usb/13600000.dwc3/link_state;echo OBS=baseline:$(cat \"$t/current_speed\"):$(cat \"$t/state\"):$(tr ' ' _ <\"$p\");stat -c 'OBS=permissions:%a:%u:%g' \"$p\";echo OBS=wk:$(systemctl is-active e850-usb-426038198e05);echo OBS=markers:$(grep -c '^ROLE_WRITE ' /run/e850-usb-426038198e05.status || true):$(test ! -e /dev/shm/e850-usb-426038198e05 && echo absent);echo OBS=done"]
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

### USB 전환 및 관측 모의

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
  host.update(TICKET=t,STAGE=Path(d),linked=noop,link_sample=lambda:('configured','On'),guard=noop,pause=noop,module_file=noop,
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
def check_link(runtime,raw):
 a={'__name__':'check'}
 exec(src,a)
 reads=[]
 def read(p):
  reads.append(str(p))
  if p==a['UDC']:return 'configured'
  if str(p).endswith('runtime_status'):return runtime
  return raw
 a.update(read=read,roles=lambda:dict(state='b_peripheral',id='1',b_sess='1',retry_disable='0'))
 link=a['link_sample']()
 if runtime!='active':assert not any(k.endswith('/link_state') for k in reads)
 try:a['detached'](None,link[0])
 except RuntimeError as e:assert str(e)=='udc'
 else:raise AssertionError('configured accepted')
 return link
for s in ('On','Disconnected','Suspend','Early Suspend','Sleep'):
 assert check_link('active',s)==('configured',s)
assert check_link('suspended','On')==('configured','runtime_inactive')
print('link diagnostics PASS')
PY
```

### Windows와 COM12 복귀 확인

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
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu;cd /sys/bus/platform/devices/13600000.usb;echo OBS=role:$(cat state):$(cat id):$(cat b_sess):$(cat /sys/class/udc/13600000.dwc3/state); echo OBS=usb:$(find /sys/bus/usb/devices/ -maxdepth 1 -type l|wc -l):$(grep -c ^xhci_exynos /proc/modules || true); echo OBS=ext4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=wifi:$(cat /sys/class/net/wlan0/carrier):$(systemctl is-active e850-access);echo OBS=temps:$(cat /sys/class/thermal/thermal_zone*/temp|tr '\\n' _);echo OBS=done"]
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

### 온도 근거 패치 및 비교

[열 보호 기록 변경](../../tools/functional-acceptance/wlan-boot/thermal-evidence.patch)은 현재 설치본 374038a9…에만 적용하는 호스트 후보이다. 시작 전·PHY 확인 후·저장소 검증 후 단계와 온도 및 모드를 기록한다. 5°C 미만, 10°C 고정값, 55°C 이상, 보호 비활성 및 센서 부족 중단은 유지한다. 부팅 시 서비스 자동 재시작이나 알림 무시를 추가하지 않았다. 서비스 해시가 고정된 배포 경로에 바로 덮어쓰지 않는다.

```bash
python3 -I - pair dry <<'PY'
import runpy,hashlib,tempfile,subprocess,types,os,re
from pathlib import Path
a=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')['tmu_worker']()
path=Path('tools/functional-acceptance/wlan-boot/verified-storage-progress.patch')
with tempfile.TemporaryDirectory() as loc:
 p=Path(loc)/'e850-wlan-boot.py';p.write_bytes(a)
 subprocess.run(['patch','--batch','--fuzz=0',str(p)],input=path.read_bytes(),check=True)
 b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14'
from unittest.mock import patch
import io,contextlib
with tempfile.TemporaryDirectory() as loc:
 p=Path(loc)/'e850-wlan-boot.py'
 p.write_bytes(b)
 subprocess.run(['patch','--batch','--fuzz=0',str(p)],input=Path('tools/functional-acceptance/wlan-boot/thermal-evidence.patch').read_bytes(),check=True)
 fixed=p.read_bytes()
print(len(fixed),hashlib.sha256(fixed).hexdigest())
def run(src,value,mode='enabled',missing=False,phase='after_phy'):
 g={'__name__':'fixture'}
 exec(src,g)
 with tempfile.TemporaryDirectory() as loc:
  root=Path(loc)
  for i,n in enumerate(('LITTLE0','LITTLE1','G3D')[:2 if missing else 3]):
   z=root/('thermal_zone'+str(i));z.mkdir()
   for k,v in {'type':n+'_THERMAL','mode':mode if not i else 'enabled','temp':str(value if not i else 41000)}.items():
    (z/k).write_text(v)
  g['Path']=lambda p:root if str(p)=='/sys/class/thermal' else Path(p)
  out=io.StringIO()
  with contextlib.redirect_stderr(out):
   try:g['temperature'](*([phase] if src==fixed else []))
   except RuntimeError as e:return str(e),out.getvalue()
  return 'ok',out.getvalue()
for phase in ('before_modules','after_phy','after_storage'):
 for args in [(44000,),(54999,),(55000,),(10000,),(4999,),(42000,'disabled'),(42000,'enabled',True)]:
  old,_=run(b,*args)
  new,log=run(fixed,*args,phase=phase)
  assert old==new and (new=='ok')==(len(args)==1 and args[0] in (44000,54999))
  assert 'phase='+phase+' zone=LITTLE0 milli_c='+str(args[0]) in log
 assert fixed.count(("temperature('"+phase+"')").encode())==1
print('21 thermal comparisons PASS')
PY
```

### 링크 이벤트를 함께 기록할 때

같은 부팅에서 426038198e05가 신호 없이 만료된 뒤에만 다음 준비 명령이 유효하다. [기존 USB 제어기](../../tools/functional-acceptance/e850-network-functional.py)에서 link_sample이 0.5초마다 두 컨트롤러의 활성 여부와 UDC, DSTS 상태를 대조한다. 변경이 있을 때만 USB_LINK를 출력한다. 케이블 조작 없이 해당 시점의 링크 상태를 사후에 알아낼 수 없어 이 관측이 필요하다.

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
extra=["set -eu;unit=e850-usb-426038198e05;test ! -e /dev/shm/$unit;grep -qx USB_READY /run/$unit.status; test \"$(sha256sum /run/$unit/worker.py|cut -c1-64)\" = 617d474d0baeaf1c00dc0cb22839170c0616dd0e3dd84cd63c31cb30eeee67fc; test -z \"$(grep '^ROLE_WRITE ' /run/$unit.status || true)\"; test \"$(systemctl show --value -p ActiveState $unit)\" = failed; grep -qx 'RuntimeError: expired' /run/$unit/error;echo OBS=old_expired",f'test "$(id -u)" = 0 && test "$(findmnt -n -o FSTYPE /run)" = tmpfs && test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs && test ! -e {status} && test ! -e /dev/shm/e850-usb-{token} && mkdir -m 0700 {stage}']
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

### 부팅 원본 안의 순환 구간

24b25780a70d는 대기 직전 lan_cursor에서 EPIPE로 중단했다. 실제 순번은 442, EPIPE, 464로 확인했다. 부팅 원본은 0~1996을 보존한다. 원본과 모든 중첩 바이트·양쪽 경계를 비교하고, 0~2346 전체와 284~2346 해시 검증까지 완료해야 한다. 기동 원본을 넘어가는 손실과 새 관측 중 손실은 허용하지 않는다.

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
extra=["set -eu;cd /run/e850-usb-24b25780a70d;echo 'c1b24d1d4d49d2778fe3140f6f091a98c27917d1cef5fc88d0a33b4070ee316b  worker.py'|sha256sum -c -;grep 'line [0-9]' error|sed -E 's/.*line ([0-9]+), in ([^ ]+)/OBS=where:\\1:\\2/';echo OBS=rolewrites:$(grep -c '^ROLE_WRITE ' ../e850-usb-24b25780a70d.status || true);echo OBS=role:$(cat /sys/bus/platform/devices/13600000.usb/state);echo OBS=done","python3 -I -c 'exec(\"import os,hashlib,time\\nf=os.open(\\\"/dev/kmsg\\\",os.O_RDONLY|os.O_NONBLOCK)\\nos.lseek(f,0,0)\\nlast=-1;gap=0\\nfor _ in range(18000):\\n try:b=os.read(f,65536)\\n except BrokenPipeError:print(\\\"OBS=gap:\\\",last,sep=\\\"\\\");gap+=1;continue\\n except BlockingIOError:break\\n n=int(b.split(b\\\",\\\",2)[1])\\n if n!=last+1 or n in (0,812,4795,4920):print(\\\"OBS=anchor:\\\",n,\\\":\\\",hashlib.sha256(b).hexdigest(),sep=\\\"\\\")\\n last=n\\nprint(\\\"OBS=end:\\\",last,\\\":\\\",gap,sep=\\\"\\\")\")'"]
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

```bash
python3 -I - pair dry <<'PY'
import runpy,types,time
net=runpy.run_path('tools/functional-acceptance/e850-network-functional.py')
s=net['USB_TRIAL']
part=s[s.index('    first=True'):s.index('        if n==2346:')]
part=part[:part.index("        else:\n            body=rec.partition")]
def check(events):
 def consume(fd,n):
  v=events.pop(0)
  if v is None:raise BrokenPipeError()
  return v
 ns=dict(time=time,os=types.SimpleNamespace(read=consume),need=net['need'])
 exec('def play(mon,rows):\n'+part+'        if not events:return mon.last\n',ns)
 ns['events']=events
 return ns['play'](types.SimpleNamespace(fd=-1,last=-1),rows)
rows=[('6,%d,1,-;row\n'%i).encode() for i in range(1997)]
assert check([rows[442],None,rows[464],rows[465]])==465
assert check([rows[443],rows[444]])==444
for events in [[None,rows[464]],[rows[442]+b'x',None,rows[464]],[rows[442],None,rows[464]+b'x'],[rows[442],None,b'6,1997,1,-;row\n'],[rows[442],None,rows[464],None],[rows[442],rows[464]],[rows[1996],None]]:
 try:check(events)
 except (RuntimeError,BrokenPipeError):continue
 raise AssertionError('boundary accepted')
print('R75 PASS')
PY
```

이후에는 앞의 준비 명령 대신 아래 입력으로 두 작업 모두 끝났으며 전환 신호가 없었는지도 확인한다.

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
extra=["set -eu;unit=e850-usb-426038198e05;test ! -e /dev/shm/$unit;grep -qx USB_READY /run/$unit.status; test \"$(sha256sum /run/$unit/worker.py|cut -c1-64)\" = 617d474d0baeaf1c00dc0cb22839170c0616dd0e3dd84cd63c31cb30eeee67fc; test -z \"$(grep '^ROLE_WRITE ' /run/$unit.status || true)\"; test \"$(systemctl show --value -p ActiveState $unit)\" = failed; grep -qx 'RuntimeError: expired' /run/$unit/error;u=e850-usb-24b25780a70d;test ! -e /dev/shm/$u;test \"$(systemctl show --value -p ActiveState $u)\" = failed;test -f /run/$u.status;test -z \"$(grep '^ROLE_WRITE ' /run/$u.status || true)\";echo OBS=old_expired",f'test "$(id -u)" = 0 && test "$(findmnt -n -o FSTYPE /run)" = tmpfs && test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs && test ! -e {status} && test ! -e /dev/shm/e850-usb-{token} && mkdir -m 0700 {stage}']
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

## 3768a1692ab1 연결 진단과 역할 전환 구분

기존 426038198e05 및 24b25780a70d는 더 이상 사용하지 않는다. 대기 전 경계 검증 결과 USB_ARCHIVE_BRIDGE 443–477, 첫 USB_LINK는 configured On이다. 새 작업에서 사용할 조회와 신호 전달 모의는 다음과 같다. J1을 분리한 뒤에도 전환 조건을 충족하지 않으면 조회만 유지한다. 실제 입력과 다른 사용자 확인이나 신호를 재사용하지 않는다.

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
for i in 1 2 3; do echo LOG=udc_$(tr ' ' _ </sys/class/udc/13600000.dwc3/state);sleep 1;done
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
unit=e850-usb-3768a1692ab1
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
 d=Path.home()/'.local/share/e850-evidence'/'e850-usb-3768a1692ab1'
 secret=(d/'key').read_text()
 src=(d/'worker.py').read_bytes()
 assert hashlib.sha256(src).hexdigest()=='9f18a7e3eb93c17735f9d429110d368d9540b8a4b61a3f60468b632f6cf0b3ce'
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

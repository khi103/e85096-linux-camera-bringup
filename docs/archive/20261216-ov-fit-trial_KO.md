# OV5647 부팅 규격 일치 후보의 시험

5aadfea의 [비활성 후보](20261216-ov-boot-fit_KO.md)를 대상으로 한다. 기존 카메라 서비스의 모듈 일치·유휴·열 보호 및 커널 로그 연속성 검사를 기존 정상 재시작 제어기에 결합한다. check는 재부팅 전에 종료한다. restart는 FTDI와 현재 부팅의 별도 기동 조건이 충족되기 전에는 호출하지 않는다. 위험한 자동 재시도를 하지 않는다.

### 실제 부팅 로그와 인접 오류·순번 누락 대역

WSL Ubuntu · SHA256 `953955be131c66ef249ac2a090f2ffb100cbd207cd11b3d3df14ab9aee6ba4d0`

```bash
python3 -I - <<'PY'
import json,hashlib,sys,os,runpy
import base64,gzip
from pathlib import Path as P
d=P.home()/'.local/share/e850-evidence'
mdata=(d/'e850-vga-txg9pzwh/manifest.json').read_bytes()
profile=json.loads(mdata)
assert profile['is-cis-ov5647.ko'][1].startswith('4796ad7d') and profile['fimc-is.ko'][1].startswith('4225e64c') and len(profile)==7
pr=P('tools/boot-stabilization/e850-isp-trial-reboot.py').read_text()
assert hashlib.sha256(pr.encode()).hexdigest()=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
def change(a,b):
 global pr
 assert pr.count(a)==1,a
 pr=pr.replace(a,b)
def apart(a,b,c):
 change(pr[pr.index(a):pr.index(b,pr.index(a))],c)
apart('def session_check(', 'def main(limit):','')
apart(' need(os.isatty(0)', ' for name,n,h in [',r""" need(os.getppid()==1 and os.geteuid()==0,'systemd')
 need(sys.argv[1] in ['check','restart'] and sys.argv[2]=='30f86673','mode')
 need(sha(P('/proc/sys/kernel/random/boot_id').read_bytes().strip())=='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a','boot')
 def identity(p,n,h):
  st=p.lstat()
  need(p.resolve(strict=True)==p and p.is_file() and st.st_size==n and st.st_uid==0 and not st.st_mode&0o022 and sha(p.read_bytes())==h,'identity '+p.name)
 folder=P('/opt/e850-ov-4796ad7d')
 prof=folder/'platform'
 spec=@SPEC@
 need({f.name for f in prof.iterdir()}==set(spec),'inventory')
 for name,(n,h) in spec.items():identity(prof/name,n,h)
 need((prof/'authorized').read_bytes()==P('/opt/e850-platform/authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\n','auth')
 identity(folder/'hdmi.py',27508,'5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7')
 need((prof/'e850-platform.service').samefile('/etc/systemd/system/e850-platform.service') and (folder/'hdmi.py').samefile('/opt/e850-hdmi-init/startup.py'),'bindings')
 need(sha(P('/usr/local/libexec/e850-debug-kinfo.py').read_bytes())=='dd4b6981ad2fc19fd14c7b38cdf63b495aea1c13e7e6fb229970d48112518646','kinfo id')
 peer=P('/boot/e850-ov-ready-30f86673')
 identity(peer/'ov5647.dtb',161412,'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af')
 identity(peer/'trial-initramfs.cpio.gz',2764600,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')
 need({x.name for x in peer.iterdir()}=={'ov5647.dtb','trial-initramfs.cpio.gz'},'peer inventory')
 cam=P('/opt/e850-camera/e850-camera.py')
 data=cam.read_bytes()
 need(cam.resolve(strict=True)==cam and cam.stat().st_uid==0 and not cam.stat().st_mode&0o022 and sha(data)=='c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae','camera')
 g={'__name__':'monitor'}
 exec(compile(data,str(cam),'exec'),g)
 g['idle']()
 import runpy,shutil
 ops=runpy.run_path(str(prof/'startup.py'))
 need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')
""".replace('@SPEC@',repr(profile)))
change("report(session_check(sys.argv[4],os.ttyname(0),sudo_terminals(),cmd('who')))","""need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other session')
  g['idle']()
  need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','links')
  for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-camera@e850','e850-camera-icon@e850']:
   need(cmd('systemctl','is-active',unit)=='active','unit '+unit)""")
apart(" need(sha(prefix)==", " for _ in range(3):",r""" need(sha(prefix)=='f913e5785da972a67dda6c450f8db4da7f65796fe1becb88e907437f8b044098','startup')
 need(not P('/run/e850-camera-startup.kmsg').exists(),'unexpected second prefix')
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 os.lseek(fd,0,0)
 class Watch(g['Monitor']):
  def inspect(self,record,collect):
   super().inspect(record,collect)
   if self.last>1998:
    txt=record.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace')
    need(not (ops['FAULT'].search(txt) and not ops['BENIGN'].search(txt)),'kernel '+str(self.last))
    need(not re.search(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory',txt,re.I),'fault '+str(self.last))
 mon=Watch(fd)
 mon.attach()
 def drain():mon.drain(False)
 drain()
""")
change(" report('ORDERLY_REBOOT_REQUEST '+str(last))",""" idle()
 drain()
 if sys.argv[1]=='check':
  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return
 report('ORDERLY_REBOOT_REQUEST '+str(mon.last))""")
pr=pr.split("if __name__=='__main__':")[0]+"""if __name__=='__main__':
 try:main(float(sys.argv[3]))
 except Exception as e:print('STOP',type(e).__name__,str(e)[:100],flush=True);raise
"""
change("syslog.openlog('e850-isp-trial')","syslog.openlog('e850-ov-boot-check')")
code=pr
assert code.count("s.run(['systemctl','reboot']")==1 and code.index("if sys.argv[1]=='check'")<code.index("s.run(['systemctl','reboot']")

from unittest.mock import patch
import types,time,errno
sco={'__name__':'test'}
exec(code,sco)
import re
raw=(d/'e850-current-kmsg-w4fv9gun').read_bytes()
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
assert len(rows)==1999
watch=code[code.index(" class Watch"):code.index(" for _ in range(3):")]
cam=runpy.run_path('tools/desktop/e850-camera.py')
cam['Monitor'].__init__.__globals__['thermal']=lambda:44000
plan=json.loads((d/'e850-vga-txg9pzwh/startup-plan.json').read_text())
ops={k:re.compile(plan[k.lower()],re.I) for k in ['FAULT','BENIGN']}
def func():
 pass
src="def fixture():\n fd=1\n"+watch+" return mon.last"
sco.update(ops=ops,g=cam)
exec(src,sco)
for msg,expected in [(b'wlbt: slsi_rx_debug: WF_FW_INFO',True),(b'Internal error: Oops:',False),(b'itmon timeout',False),(b'Kernel panic',False),(b'EXT4-fs error',False),(b'CSIS overlapped',False),(None,False)]:
 it=iter(rows[-3:]+[b'6,'+(b'2000' if msg==None else b'1999')+b',34,-;'+(msg or b'text')+b'\n'])
 def read(*a):
  b=next(it,None)
  if b is None:raise BlockingIOError()
  return b
 with patch.object(P,'exists',return_value=False),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(raw))),patch.object(P,'read_bytes',return_value=raw),patch.object(os,'read',read):
  try:assert sco['fixture']()==1999
  except RuntimeError as e:print(str(e)[:80]);assert not expected
  else:assert expected
print('checks 7')
PY
```

### 재부팅 전 검사만 요청하는 check 호출

WSL Ubuntu · SHA256 `08ab4554318b2574cba2b4d6f016f6b207a7232d07f0b2b22c1dc6d59c959c38`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import base64,gzip
from pathlib import Path as P
d=P.home()/'.local/share/e850-evidence'
mdata=(d/'e850-vga-txg9pzwh/manifest.json').read_bytes()
profile=json.loads(mdata)
assert profile['is-cis-ov5647.ko'][1].startswith('4796ad7d') and profile['fimc-is.ko'][1].startswith('4225e64c') and len(profile)==7
pr=P('tools/boot-stabilization/e850-isp-trial-reboot.py').read_text()
assert hashlib.sha256(pr.encode()).hexdigest()=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
def change(a,b):
 global pr
 assert pr.count(a)==1,a
 pr=pr.replace(a,b)
def apart(a,b,c):
 change(pr[pr.index(a):pr.index(b,pr.index(a))],c)
apart('def session_check(', 'def main(limit):','')
apart(' need(os.isatty(0)', ' for name,n,h in [',r""" need(os.getppid()==1 and os.geteuid()==0,'systemd')
 need(sys.argv[1] in ['check','restart'] and sys.argv[2]=='30f86673','mode')
 need(sha(P('/proc/sys/kernel/random/boot_id').read_bytes().strip())=='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a','boot')
 def identity(p,n,h):
  st=p.lstat()
  need(p.resolve(strict=True)==p and p.is_file() and st.st_size==n and st.st_uid==0 and not st.st_mode&0o022 and sha(p.read_bytes())==h,'identity '+p.name)
 folder=P('/opt/e850-ov-4796ad7d')
 prof=folder/'platform'
 spec=@SPEC@
 need({f.name for f in prof.iterdir()}==set(spec),'inventory')
 for name,(n,h) in spec.items():identity(prof/name,n,h)
 need((prof/'authorized').read_bytes()==P('/opt/e850-platform/authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\n','auth')
 identity(folder/'hdmi.py',27508,'5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7')
 need((prof/'e850-platform.service').samefile('/etc/systemd/system/e850-platform.service') and (folder/'hdmi.py').samefile('/opt/e850-hdmi-init/startup.py'),'bindings')
 need(sha(P('/usr/local/libexec/e850-debug-kinfo.py').read_bytes())=='dd4b6981ad2fc19fd14c7b38cdf63b495aea1c13e7e6fb229970d48112518646','kinfo id')
 peer=P('/boot/e850-ov-ready-30f86673')
 identity(peer/'ov5647.dtb',161412,'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af')
 identity(peer/'trial-initramfs.cpio.gz',2764600,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')
 need({x.name for x in peer.iterdir()}=={'ov5647.dtb','trial-initramfs.cpio.gz'},'peer inventory')
 cam=P('/opt/e850-camera/e850-camera.py')
 data=cam.read_bytes()
 need(cam.resolve(strict=True)==cam and cam.stat().st_uid==0 and not cam.stat().st_mode&0o022 and sha(data)=='c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae','camera')
 g={'__name__':'monitor'}
 exec(compile(data,str(cam),'exec'),g)
 g['idle']()
 import runpy,shutil
 ops=runpy.run_path(str(prof/'startup.py'))
 need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')
""".replace('@SPEC@',repr(profile)))
change("report(session_check(sys.argv[4],os.ttyname(0),sudo_terminals(),cmd('who')))","""need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other session')
  g['idle']()
  need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','links')
  for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-camera@e850','e850-camera-icon@e850']:
   need(cmd('systemctl','is-active',unit)=='active','unit '+unit)""")
apart(" need(sha(prefix)==", " for _ in range(3):",r""" need(sha(prefix)=='f913e5785da972a67dda6c450f8db4da7f65796fe1becb88e907437f8b044098','startup')
 need(not P('/run/e850-camera-startup.kmsg').exists(),'unexpected second prefix')
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 os.lseek(fd,0,0)
 class Watch(g['Monitor']):
  def inspect(self,record,collect):
   super().inspect(record,collect)
   if self.last>1998:
    txt=record.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace')
    need(not (ops['FAULT'].search(txt) and not ops['BENIGN'].search(txt)),'kernel '+str(self.last))
    need(not re.search(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory',txt,re.I),'fault '+str(self.last))
 mon=Watch(fd)
 mon.attach()
 def drain():mon.drain(False)
 drain()
""")
change(" report('ORDERLY_REBOOT_REQUEST '+str(last))",""" idle()
 drain()
 if sys.argv[1]=='check':
  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return
 report('ORDERLY_REBOOT_REQUEST '+str(mon.last))""")
pr=pr.split("if __name__=='__main__':")[0]+"""if __name__=='__main__':
 try:main(float(sys.argv[3]))
 except Exception as e:print('STOP',type(e).__name__,str(e)[:100],flush=True);raise
"""
change("syslog.openlog('e850-isp-trial')","syslog.openlog('e850-ov-boot-check')")
code=pr
assert code.count("s.run(['systemctl','reboot']")==1 and code.index("if sys.argv[1]=='check'")<code.index("s.run(['systemctl','reboot']")
compile(code,'index','exec')
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
stage='/run/e850-ovcheck-'+token
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --unit=e850-ovcheck-{token} --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply check 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
print('BOOT_CHECK_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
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
res['wifi_parser_status']=res.pop('status',None)
res['transport_only']=rc==0 and res['steps']==[(i,0) for i in range(count)]
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 기동 전 검사 판정 회수

WSL Ubuntu · SHA256 `4571e434b059117e146b9d04950e62e9849139c01279559df536105adf9f57e7`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-ovcheck-8e179baf1b25; test -f \"$d/log\";tail -5 \"$d/log\"|cut -c1-111|tr -c 'a-zA-Z0-9_.,:/+\\n' _|sed 's/^/OBS=RUN:/'","echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .);echo OBS=SYS:$(systemctl is-system-running||true);echo OBS=FREE:$(df -Pk /boot|awk 'END{print $4}');echo OBS=STOR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=AGE:$(cut -d. -f1 /proc/uptime);echo OBS=CAM:$(systemctl is-active e850-camera@e850||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)"]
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

### FTDI 수신 준비 후 COM12 정상 재부팅과 RAM 후보 선택

WSL Ubuntu · SHA256 `860a64f3abe47f88d8c053c563209aa0afb70586aca75b778151d3e8c3f7990d`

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
    files=files[:1]+((0x8c000000,'ov5647.dtb',161412,'a9438ca7'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'f004e89e'))
    for addr,name,n,crc in files:""")
 once("else '/boot/e850-r3-tmu-trial/'+name","else '/boot/e850-ov-ready-30f86673/'+name")
 return source

g=ns['i2c_loaded'].__globals__.copy()
lan=inspect.getsource(ns['lan_supply_edit'])
start=lan.index("    verify('regulator-name', 'vmmc')")
end=lan.index("    verify('regulator-name', 'vdd_lan')")
lan=lan[:start]+lan[end:]
assert 'fdt set' not in lan and 'regulator-always-on' in lan
exec(lan,g)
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
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-fit-boot-'))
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
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a; test -d /boot/e850-ov-ready-30f86673; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+100
 signal('FTDI_READY '+str(limit))
 wait_start(a,fd)
 signal('FRESH_PROMPT')
def boot(m,a,fd,new,resume,integration,plan,candidate):
 m.uart_gate(a,fd,new)
 cmd=g['front_loaded'](a,fd,resume,integration,plan,new,pair='ports',lan_supply=True)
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
  job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nextra=[f'test \"$(sha256sum /run/e850-ovcheck-8e179baf1b25/apply|cut -c1-64)\" = 1766df6687470ecd63a09cb7991302b32f2ea775c9c2c58c850d43dfc952c020 && systemd-run --unit=e850-fit-trial-30f86673 --property=RuntimeMaxSec=130 --property=SendSIGKILL=no /usr/bin/python3 -I /run/e850-ovcheck-8e179baf1b25/apply restart 30f86673 {limit}']\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
  job=job.replace('extra=[f', 'limit='+str(limit)+'\nextra=[f')
  assert proc.poll() is None and 0<limit<10**8
  result=sp.run(['bash','-c',job],timeout=45)
  print('CONTROL',result.returncode,flush=True)
sys.exit(proc.wait())
OUTER
```

### WSL에서 위 제어기의 실제 호출부를 사용한 모의 시험

WSL Ubuntu · SHA256 `677178f6329b14686446dca424a1301256cef2ec7927c714688b909e06e52898`

```bash
python3 -I - <<'DRY'
from pathlib import Path
import ast,subprocess as sp,runpy,zlib,inspect,hashlib,types
p=Path('docs/archive/20261216-ov-fit-trial_KO.md')
wrapper=p.read_text().split("python3 -I - <<'OUTER'\n",1)[1].split('\nOUTER\n')[0]
compile(wrapper,'wrapper','exec')
def at(n):
 return ast.literal_eval(next(x.value for x in ast.walk(ast.parse(wrapper)) if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==n))
body=at('body');job=at('job')
compile(body,'child','exec')
ns=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
exec(body[body.index('def scoped('):body.index("exec(f.once(inspect.getsource(ns['acm_window']")])
orig=inspect.getsource(ns['i2c_loaded'])
for text in [orig+orig,orig.replace('def i2c_loaded','def test')]:
 try:scoped(text)
 except AssertionError:pass
 else:raise AssertionError('mismatch')
assert g['front_loaded'].__globals__ is g and 'fdt set' not in lan
root=Path.home()/'.local/share/e850-evidence/e850-inactive-ov-boot-d0pw7qqo'
files=((0x80000000,'Image-r3',46926148,'7ab0f2cf'),(0x8c000000,'ov5647.dtb',161412,'65522f5b'),(0x8c300000,'trial-initramfs.cpio.gz',2764600,'1eb20199'))
resume=types.SimpleNamespace(FDT_ENV='fdt',ARGS='test',BOOT_FILES=files,exact_marker=lambda v,a,b:check(v==a))
def check(v):assert v
prof=types.SimpleNamespace(configure_extended_args=lambda *x:None)
saved=dict(e850_fdt='fdt',bootargs='test',fdt_high='0x90000000',initrd_high='0x90000000')
class UART:
 def __init__(self,bad):
  self.bad=bad;self.cmd=[];self.count=0
 def command(self,fd,line,*a):
  self.cmd.append(line)
  assert all(s not in line for s in ['saveenv','fdt set','mmc write','reset','booti '])
  if line.startswith('ext4load'):
   n=files[self.count][1]
   assert line.split()[-1]==('/boot/'+n if self.count==0 else '/boot/e850-ov-ready-30f86673/'+n)
   return str(files[self.count][2])+' bytes read'
  if line.startswith('fdt print'):return 'reg = <0x00000000 0x'+format((0,1,2,3,256,257,258,259)[int(line.split('@')[1][:4])],'08x')+'>'
  return 'Z_OK'
 def check_crc(self,msg,addr,n,crc):
  assert (addr,n)==(files[self.count][0],files[self.count][2])
  expected=zlib.crc32((root/files[self.count][1]).read_bytes()) if self.count else 0x7ab0f2cf
  assert expected^(self.bad==self.count)==int(crc,16),'CRC'
  self.count+=1
 def verify_header(self,*x):pass
 def note(self,*x):pass
for bad in [0,1,2,None]:
 a=UART(bad)
 try:result=g['front_loaded'](a,None,resume,prof,None,saved,pair='ports',lan_supply=True)
 except AssertionError as e:assert bad is not None and str(e)=='CRC'
 else:
  assert bad is None and a.count==3 and result=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
  assert len([s for s in a.cmd if 'vdd_lan' in s])==1
  print('UART replay',len(a.cmd))
job=job.replace('extra=[f','limit=99999999\nextra=[f')
assert job.count('restart 30f86673')==1 and body.count("signal('FTDI_READY ")==1
cmd='\n'.join(x for x in job.splitlines() if not x.startswith('powershell.exe')).replace('pair live','pair dry')
assert 'pair dry' in cmd and 'pair live' not in cmd
sp.run(['bash','-c',cmd],check=True)
DRY
```

### 후보 기동 후 Windows 자동 세션과 보드 서비스의 읽기 전용 확인

WSL Ubuntu · SHA256 `bb755c17076b4fece15eaf181caded2f8a230b5a6c53a2374fdd1f2e001dc207`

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
boot='fa6b82417d02eff4e32cc9af2d3f792e386720ccab97ec5d74c6aa701906df0a'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=STORAGE:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FAULT:$(dmesg|grep -Eic 'I/O error|EXT4-fs error|mmc.*timeout|Kernel panic|\\bBUG:|Oops:|Unable to handle|soft lockup|Out of memory');echo OBS=STATUS:$(systemctl is-system-running);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64); echo OBS=START:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64); echo OBS=FAIL:$(systemctl --failed --no-legend|wc -l);echo OBS=MODULES:$(wc -l </proc/modules);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=REPLAY:$(dmesg|grep -ci 'recovery complete');echo OBS=LAN:$(tr -d '\\0' </proc/device-tree/acpm_mfd_bus@11A50000/s2mpu12mfd@1f/regulators/LDO24/regulator-name)","for f in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py; do echo OBS=LIVE:$(findmnt -M \"$f\" -nro FSROOT);done;for u in e850-platform e850-wifi e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850;do echo OBS=UNIT:$u:$(systemctl is-enabled $u):$(systemctl is-active $u);done","echo OBS=ROOT:$(findmnt -nro SOURCE,FSTYPE /|tr \" \" .);echo OBS=CAM:$(cat /sys/class/devfreq/17000040.devfreq_cam/cur_freq);echo OBS=CPU:$(cat /sys/devices/system/cpu/online);echo OBS=MODE:$(cat /sys/class/thermal/thermal_zone*/mode|xargs|tr \" \" .);echo OBS=FRESH:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FREE:$(df -Pk /boot |awk 'END{print $4}');echo OBS=JOURNALS:$(journalctl --list-boots --no-pager|wc -l)"]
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
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$ws=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
foreach($w in $ws){
 $p=Get-CimInstance Win32_Process -Filter ("ProcessId="+$w.Id)
 $parent=Get-CimInstance Win32_Process -Filter ("ProcessId="+$p.ParentProcessId)
 $auto=($parent.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect")
 $manual=($parent.CommandLine -match "Open-E850\.ps1")
 $links=@(Get-NetTCPConnection -OwningProcess $w.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
 "VNC auto=$auto manual=$manual connected=$links responsive="+$w.Responding
}'
```

### 부팅 환경과 기존 후보 영역 사용량 읽기

WSL Ubuntu · SHA256 `a3eb332e5fb1e9cfd46533a4cdffa3d3dbb6a1e29bbd2047aed3dd956145d2a2`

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
boot='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","test \"$(cat /sys/block/mmcblk0boot1/force_ro)\" = 1 || exit 23;echo OBS=ENV:$(head -c131072 /dev/mmcblk0boot1|sha256sum|cut -c1-64);echo OBS=START:$(stat -c%s /run/e850-platform-startup.kmsg);echo OBS=ERR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FREE:$(df -Pk /boot|awk 'END{print $4}')","for d in /boot/e850-* /opt/e850-* /var/cache/apt /usr/share/doc /var/lib/apt/lists /var/cache/man /var/cache/fontconfig;do test -d \"$d\" && test ! -L \"$d\" || continue;echo OBS=K:$d:$(du -skx \"$d\"|cut -f1);done","echo OBS=SESSION:$(who|awk '$2!=\"ttyGS0\"{c++}END{print c+0}');echo OBS=AGE:$(cut -d. -f1 /proc/uptime);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=ERR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count)"]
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

### 인증된 Windows SSH로 기동 로그 원본과 연속성 확인

WSL Ubuntu · SHA256 `200f7c5deb4429029e9183c1b3c9e7f179a1f1397a83287a12dceee5f4b4f13f`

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
boot='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'
data=ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';cat /run/e850-platform-startup.kmsg')
import re
assert hashlib.sha256(data).hexdigest()=='95d2fc536525e1be26eb5d350518a5d6215acd585742716f80ebeff65b1c071b'
seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',data)]
assert len(data)==158553 and seq==list(range(len(seq)))
print('SSH_NEW',seq[-1])
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-fit-start-',delete=False) as f:
 f.write(data)
 print(P(f.name).name)
PY
```

### WSL 원본 대조와 새 명세·DVS 보관용 XZ 생성

WSL Ubuntu · SHA256 `b2283807f173f1dd19370badb41c3515cab304eb03f5402d0f6fe7f83d150459`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import tempfile,hashlib,subprocess as sp,runpy,os,lzma,zlib,json
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence'
r=d/'e850-verified-profiles-p3eagea8/ports'
peer=d/'e850-inactive-ov-boot-d0pw7qqo'
ns=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
sha=lambda data:hashlib.sha256(data).hexdigest()
orig=ns['itmon_pair_files'](ns['PORT_ROOT'],'ports')
assert len(orig)==20 and orig=={str(p.relative_to(r)):sha(p.read_bytes()) for p in r.rglob('*') if p.is_file()}
out=P(tempfile.mkdtemp(dir=d,prefix='e850-fit-peer-'))
print(out.name,flush=True)
dest=dict(orig)
diff={}
for name,h in [('ov5647.dtb','30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af'),('trial-initramfs.cpio.gz','bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')]:
 b=(peer/name).read_bytes();assert sha(b)==h and len(b)==(r/name).stat().st_size
 diff[orig[name]]=h;diff[format(zlib.crc32((r/name).read_bytes()),'08x')]=format(zlib.crc32(b),'08x')
 dest[name]=h
for name in ['boot-identity.json','trial-boot-plan.json']:
 text=(r/name).read_text()
 for a,b in diff.items():
  assert text.count(a)==1
  text=text.replace(a,b)
 json.loads(text)
 (out/name).write_text(text);dest[name]=sha(text.encode())
for name in ['dvs/fimc-is.ko','dvs/is-cis-s5krc1s.ko']:
 data=(r/name).read_bytes()
 assert dest.pop(name)==sha(data)
 output=out/(name.split('/')[1]+'.xz')
 with output.open('xb') as f:sp.run(['xz','-6','--threads=1','-c',r/name],stdout=f,check=True)
 c=output.read_bytes()
 assert lzma.decompress(c)==data
 dest[name+'.xz']=sha(c)
 print(output.name,len(c),sha(c),flush=True)
assert len(dest)==20
for name,items in [('original.json',orig),('target.json',dest)]:
 blob=json.dumps(items,sort_keys=True).encode()
 (out/name).write_bytes(blob);print(name,sha(blob))
PY
```

### 기동 로그 압축 전송과 원본 대조

WSL Ubuntu · SHA256 `22dbf1d52b84cb828511a4effbef521402d8c9c2aeb802e4afa8722fca99f144`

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
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-retrieve-err-',delete=False) as f:
   f.write(r.stderr);print(P(f.name).name)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
boot='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'
import gzip
data=gzip.decompress(ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';gzip -1c /run/e850-platform-startup.kmsg'))
import re
assert hashlib.sha256(data).hexdigest()=='95d2fc536525e1be26eb5d350518a5d6215acd585742716f80ebeff65b1c071b'
seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',data)]
assert len(data)==158553 and seq==list(range(len(seq)))
print('SSH_NEW',seq[-1])
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-fit-start-',delete=False) as f:
 f.write(data)
 print(P(f.name).name)
PY
```

### 비활성 DVS 두 보관 파일만 SSH로 tmpfs에 전송

WSL Ubuntu · SHA256 `aabd0009cf38e08db6ba96f67dfdb2ee458539351bf444d2423c592e4e757285`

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
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=150)
 if r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-retrieve-err-',delete=False) as f:
   f.write(r.stderr);print(P(f.name).name)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
import re
new='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'
d=P.home()/'.local/share/e850-evidence/e850-fit-peer-420kvjuj'
inputs=[('fimc-is.ko.xz',5981876,'57407b4985114fa5b3a053855807369994e1f834f01b77a3d8b79b4ddd0ad8fe'),('is-cis-s5krc1s.ko.xz',154576,'1f4a1a4f12b1b6f4a4b59490f491da8766b331bf71b8ada978594cfe2120afc1')]
blob=b''
for name,n,h in inputs:
 f=d/name
 assert f.resolve()==f and f.stat().st_uid==os.getuid() and f.stat().st_size==n
 b=f.read_bytes()
 assert hashlib.sha256(b).hexdigest()==h
 blob+=b
h=hashlib.sha256(blob).hexdigest()
print('BLOB',len(blob),h)
q=r'''set -eu
test "$(id -u)" = 1000
test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = BOOT
test "$(systemctl is-system-running)" = running
test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0
test "$(findmnt -nro FSTYPE /dev/shm)" = tmpfs
test "$(df -Pk /dev/shm|awk 'END{print $4}')" -gt 150000
test "$(df -Pk /boot|awk 'END{print $4}')" -gt 271360
set -- /sys/class/thermal/thermal_zone[0-9]*
test "$#" -eq 3
for z;do test "$(cat "$z/mode")" = enabled;v=$(cat "$z/temp");test "$v" -ge 5000 && test "$v" -lt 76000 && test "$v" -ne 10000 || exit 9;done
test "$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)" = suspended
umask 077
set -C
f=/dev/shm/e850-ov-archive-a1414b61
test ! -e "$f" && test ! -L "$f" || exit 12
cat >"$f"
test "$(sha256sum "$f"|cut -c1-64)" = EXPECTED
echo XZ_RAM_READY'''.replace('BOOT',new).replace('EXPECTED',h)
s.run(['sh','-n','-c',q],check=True)
if sys.argv[-1]=='read':assert ssh(q,blob)==b'XZ_RAM_READY\n';print('XZ_RAM_READY')
PY
```

### 별도 20개 구성 조립 요청

WSL Ubuntu · SHA256 `4c4ec9b714b590b1402c62a29761c23fe2e8e0b41b8b3d4c3b24f0bc57b9619c`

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
boot='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import base64,gzip
from pathlib import Path as P
d=P.home()/'.local/share/e850-evidence'
mdata=(d/'e850-vga-txg9pzwh/manifest.json').read_bytes()
profile=json.loads(mdata)
assert profile['is-cis-ov5647.ko'][1].startswith('4796ad7d') and profile['fimc-is.ko'][1].startswith('4225e64c') and len(profile)==7
pr=P('tools/boot-stabilization/e850-isp-trial-reboot.py').read_text()
assert hashlib.sha256(pr.encode()).hexdigest()=='3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
def change(a,b):
 global pr
 assert pr.count(a)==1,a
 pr=pr.replace(a,b)
def apart(a,b,c):
 change(pr[pr.index(a):pr.index(b,pr.index(a))],c)
apart('def session_check(', 'def main(limit):','')
apart(' need(os.isatty(0)', ' for name,n,h in [',r""" need(os.getppid()==1 and os.geteuid()==0,'systemd')
 need(sys.argv[1] in ['check','restart'] and sys.argv[2]=='30f86673','mode')
 need(sha(P('/proc/sys/kernel/random/boot_id').read_bytes().strip())=='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82','boot')
 def identity(p,n,h):
  st=p.lstat()
  need(p.resolve(strict=True)==p and p.is_file() and st.st_size==n and st.st_uid==0 and not st.st_mode&0o022 and sha(p.read_bytes())==h,'identity '+p.name)
 folder=P('/opt/e850-ov-4796ad7d')
 prof=folder/'platform'
 spec=@SPEC@
 need({f.name for f in prof.iterdir()}==set(spec),'inventory')
 for name,(n,h) in spec.items():identity(prof/name,n,h)
 need((prof/'authorized').read_bytes()==P('/opt/e850-platform/authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\n','auth')
 identity(folder/'hdmi.py',27508,'5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7')
 need((prof/'e850-platform.service').samefile('/etc/systemd/system/e850-platform.service') and (folder/'hdmi.py').samefile('/opt/e850-hdmi-init/startup.py'),'bindings')
 need(sha(P('/usr/local/libexec/e850-debug-kinfo.py').read_bytes())=='dd4b6981ad2fc19fd14c7b38cdf63b495aea1c13e7e6fb229970d48112518646','kinfo id')
 peer=P('/boot/e850-ov-ready-30f86673')
 identity(peer/'ov5647.dtb',161412,'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af')
 identity(peer/'trial-initramfs.cpio.gz',2764600,'bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356')
 need({x.name for x in peer.iterdir()}=={'ov5647.dtb','trial-initramfs.cpio.gz'},'peer inventory')
 cam=P('/opt/e850-camera/e850-camera.py')
 data=cam.read_bytes()
 need(cam.resolve(strict=True)==cam and cam.stat().st_uid==0 and not cam.stat().st_mode&0o022 and sha(data)=='c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae','camera')
 g={'__name__':'monitor'}
 exec(compile(data,str(cam),'exec'),g)
 g['idle']()
 import runpy,shutil
 ops=runpy.run_path(str(prof/'startup.py'))
 need(shutil.disk_usage('/boot').free>256*1024**2 and read('/sys/block/mmcblk0boot1/force_ro')=='1','reserve')
""".replace('@SPEC@',repr(profile)))
change("report(session_check(sys.argv[4],os.ttyname(0),sudo_terminals(),cmd('who')))","""need(all(row.split()[1]=='ttyGS0' for row in cmd('who').splitlines()),'other session')
  g['idle']()
  need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','links')
  for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-camera@e850','e850-camera-icon@e850']:
   need(cmd('systemctl','is-active',unit)=='active','unit '+unit)""")
apart(" need(sha(prefix)==", " for _ in range(3):",r""" need(sha(prefix)=='95d2fc536525e1be26eb5d350518a5d6215acd585742716f80ebeff65b1c071b','startup')
 need(not P('/run/e850-camera-startup.kmsg').exists(),'unexpected second prefix')
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 os.lseek(fd,0,0)
 class Watch(g['Monitor']):
  def inspect(self,record,collect):
   super().inspect(record,collect)
   if self.last>1994:
    txt=record.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace')
    need(not (ops['FAULT'].search(txt) and not ops['BENIGN'].search(txt)),'kernel '+str(self.last))
    need(not re.search(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory',txt,re.I),'fault '+str(self.last))
 mon=Watch(fd)
 mon.attach()
 def drain():mon.drain(False)
 drain()
""")
change(" report('ORDERLY_REBOOT_REQUEST '+str(last))",""" idle()
 drain()
 if sys.argv[1]=='check':
  report('PREBOOT_CHECK_OK '+str(mon.last)+' '+str(mon.peak));return
 report('ORDERLY_REBOOT_REQUEST '+str(mon.last))""")
pr=pr.split("if __name__=='__main__':")[0]+"""if __name__=='__main__':
 try:main(float(sys.argv[3]))
 except Exception as e:print('STOP',type(e).__name__,str(e)[:100],flush=True);raise
"""
change("syslog.openlog('e850-isp-trial')","syslog.openlog('e850-ov-boot-check')")
from pathlib import Path as P
home=P.home()/'.local/share/e850-evidence/e850-fit-peer-420kvjuj'
def pinned(name,h):
 data=(home/name).read_bytes()
 assert hashlib.sha256(data).hexdigest()==h
 return data
orig=json.loads(pinned('original.json','8ce61e876b4f9a6a0f4257a0f8d0ebddd26f814b1fc067459fb2400d0b4ca990'))
dest=json.loads(pinned('target.json','a1414b6137a591c2fe7a4e1eafdc8fd2a6c8ba9d1e5faf745c0b53c3e752e1e5'))
docs={k:pinned(k,dest[k]) for k in ['boot-identity.json','trial-boot-plan.json']}
loader=P('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(loader.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ns=runpy.run_path(str(loader))
inv=ns['PAIR_STAGE'].split('def wait_thermal(')[0]
assert 'def pair_inventory' in inv and 'def pair_guard' not in inv
switch=ns['PAIR_ACTIVATE']
switch=switch[switch.index('    exchange='):switch.index('    pair_inventory(active,DEST')]
switch=switch.replace('pair_guard(mon)','guard()').replace('idle_for_reboot()','idle()').replace('mon.drain()','drain()').replace('ITMON_EXCHANGED','OV_EXCHANGED')
switch='\n'.join(x[3:] for x in switch.splitlines())
pr='import stat\nORIG='+repr(orig)+'\nDEST='+repr(dest)+'\nDOCS='+repr(docs)+'\n'+inv+'\n'+pr
change("sys.argv[1] in ['check','restart']","sys.argv[1] in ['stage','switch','normal']")
change(" need({x.name for x in peer.iterdir()}=={'ov5647.dtb','trial-initramfs.cpio.gz'},'peer inventory')",""" active=P('/boot/e850-r3-tmu-trial')
 if sys.argv[1]=='normal':active,peer=peer,active
 if sys.argv[1]=='stage':need({x.name for x in peer.iterdir()}=={'ov5647.dtb','trial-initramfs.cpio.gz'},'peer inventory')""")
change(" peer=P('/boot/e850-ov-ready-30f86673')"," peer=P('/boot/e850-r3-tmu-trial' if sys.argv[1]=='normal' else '/boot/e850-ov-ready-30f86673')")
change(" active=P('/boot/e850-r3-tmu-trial')\n if sys.argv[1]=='normal':active,peer=peer,active"," active=P('/boot/e850-ov-ready-30f86673' if sys.argv[1]=='normal' else '/boot/e850-r3-tmu-trial')")
change("  f=P('/boot')/name","  f=active/P(name).name if '/' in name else P('/boot')/name")
apart(" if sys.argv[1]=='check':"," s.run(['systemctl','reboot']",r""" parent=active.parent
 dev=P('/').stat().st_dev
 need(parent==peer.parent and parent.resolve(strict=True)==parent and parent.stat().st_dev==dev and parent.stat().st_uid==0 and not parent.stat().st_mode&0o022,'boot parent')
 need(not any(row.split()[4]==str(parent) for row in read('/proc/self/mountinfo').splitlines()),'boot mount')
 def guard():
  drain()
  need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and time.monotonic()<limit,'time or protection')
  need(shutil.disk_usage(parent).free>256*1024**2,'free')
  with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')
  need(g['thermal']()<76000,'thermal')
 def both():
  guard()
  pair_inventory(active,ORIG,0o755,dev)
  guard()
  pair_inventory(peer,DEST,0o755,dev)
  guard()
  idle()
  ops['state'](False)
  drain()
 need(len(ORIG)==len(DEST)==20,'count')
 if sys.argv[1]=='stage':
  assemble(active,peer,dev,guard,idle)
  both()
  report('OV_STAGED_'+str(mon.last)+'_'+str(mon.peak));return
 both()
 if sys.argv[1]=='switch':
  import ctypes
  do_switch(parent,active,peer,guard,idle,drain)
  active,peer=peer,active
  both()
  report('OV_DEFAULT_VERIFIED_'+str(mon.last)+'_'+str(mon.peak));return
 need(sys.argv[1]=='normal','not normal')
 report('ORDERLY_REBOOT_REQUEST '+str(mon.last))
""")
assembly=r"""
def assemble(active,peer,dev,guard,idle):
 import lzma,shutil
 tmp=P('/dev/shm/e850-ov-archive-a1414b61')
 need(tmp.parent.resolve(strict=True)==tmp.parent and any(x[1:3]==['/dev/shm','tmpfs'] for x in map(str.split,open('/proc/mounts'))),'tmpfs')
 st=tmp.lstat()
 need(stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_nlink==1 and st.st_mode&0o7777==0o600 and st.st_size==6136452,'input')
 with os.fdopen(os.open(tmp,os.O_RDONLY|os.O_NOFOLLOW),'rb') as f:blob=f.read(6136453)
 need(sha(blob)=='25ba488253f94bb614ca05706b67560e6ee80534a3e2f464ba0bf5351ff6ce5d','input sha')
 items=dict(DOCS)
 items.update({'dvs/fimc-is.ko.xz':blob[:5981876],'dvs/is-cis-s5krc1s.ko.xz':blob[5981876:]})
 guard()
 pair_inventory(active,ORIG,0o755,dev)
 guard()
 base={n:DEST[n] for n in ['trial-initramfs.cpio.gz','ov5647.dtb']}
 pair_inventory(peer,base,0o755,dev)
 for n in DEST:
  if n not in items and n not in base:
   need(DEST[n]==ORIG[n],'unexpected new file')
   items[n]=(active/n).read_bytes()
  if n.endswith('.xz'):
   dec=lzma.LZMADecompressor(memlimit=33554432)
   h=hashlib.sha256()
   b=items[n]
   for _ in range(65):
    h.update(dec.decompress(b,max_length=1048576));b=b''
    guard()
    if dec.eof:break
   need(dec.eof and not dec.unused_data and h.hexdigest()==ORIG[n[:-3]],'archive')
 need(len(items)==18 and all(sha(data)==DEST[n] for n,data in items.items()),'payload')
 budget=sum((len(b)+4095)//4096*4096 for b in items.values())+65536
 need(shutil.disk_usage(peer).free>256*1024**2+budget,'headroom')
 idle();guard()
 for n in ('core','dvs'):
  p=peer/n;p.mkdir(mode=0o755);p.chmod(0o755)
 for n,data in items.items():
  guard()
  with (peer/n).open('xb') as f:
   os.fchmod(f.fileno(),0o644)
   need(f.write(data)==len(data),'write')
   f.flush();os.fsync(f.fileno())
 for p in (peer/'core',peer/'dvs',peer,peer.parent):
  fd=os.open(p,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
  try:os.fsync(fd)
  finally:os.close(fd)
 guard()
 pair_inventory(peer,DEST,0o755,dev)
 print('STAGED_FREE',shutil.disk_usage(peer).free,flush=True)
def do_switch(parent,active,peer,guard,idle,drain):
 import ctypes
"""+switch+'\n'
code=assembly+pr
assert code.count("s.run(['systemctl','reboot']")==1 and code.count('need(exchange(')==1
compile(code,'ov default','exec')
packed=base64.b64encode(gzip.compress(code.encode(),mtime=0)).decode()
stage='/run/e850-ovdefault-'+token
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK",f'mkdir -m 700 {stage}']
extra.extend(f"umask 077;printf %s '{packed[i:i+500]}' >> {stage}/packed" for i in range(0,len(packed),500))
extra.append(f'umask 077; base64 -d {stage}/packed|gzip -d > {stage}/apply; test "$(sha256sum {stage}/apply|cut -c1-64)" = {hashlib.sha256(code.encode()).hexdigest()} && systemd-run -q --unit=e850-ovdefault-{token} --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:{stage}/log --property=StandardError=inherit /usr/bin/python3 -I {stage}/apply stage 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))')
print('OV_DEFAULT_SHA',hashlib.sha256(code.encode()).hexdigest(),'TOKEN',token,flush=True)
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
res['wifi_parser_status']=res.pop('status',None)
res['transport_only']=rc==0 and res['steps']==[(i,0) for i in range(count)]
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 기동 로그 재생과 WSL 20개 구성 검증·교환·원복

WSL Ubuntu · SHA256 `3bb78c0e10427b73a96748b85393f9c443de4b29f4f6862eb7167ab7da7c2168`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import runpy,hashlib,sys,os,json,shutil,tempfile
import re
t=P('docs/archive/20261216-ov-fit-trial_KO.md').read_text()
q=t.split('### 별도 20개 구성 조립 요청\n')[1].split("pair live <<'PY'\n")[1].split("packed=base64")[0]
exec(q[q.index('import base64,gzip'):])
assert hashlib.sha256(code.encode()).hexdigest()=='4b25073fa85fc7b8cc68f1492328ee2886b74dfd274af49773a8c4f7a1c463c5'
from unittest.mock import patch
import types,time,errno
sco={'__name__':'test'}
exec(code,sco)
import re
raw=(d/'e850-fit-start-jaovyyk8').read_bytes()
rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
assert len(rows)==1995
watch=code[code.index(" class Watch"):code.index(" for _ in range(3):")]
cam=runpy.run_path('tools/desktop/e850-camera.py')
cam['Monitor'].__init__.__globals__['thermal']=lambda:44000
plan=json.loads((d/'e850-vga-txg9pzwh/startup-plan.json').read_text())
ops={k:re.compile(plan[k.lower()],re.I) for k in ['FAULT','BENIGN']}
def func():
 pass
src="def fixture():\n fd=1\n"+watch+" return mon.last"
sco.update(ops=ops,g=cam)
exec(src,sco)
for msg,expected in [(b'wlbt: slsi_rx_debug: WF_FW_INFO',True),(b'Internal error: Oops:',False),(b'itmon timeout',False),(b'Kernel panic',False),(b'EXT4-fs error',False),(b'CSIS overlapped',False),(None,False)]:
 it=iter(rows[-3:]+[b'6,'+(b'1996' if msg==None else b'1995')+b',34,-;'+(msg or b'text')+b'\n'])
 def read(*a):
  b=next(it,None)
  if b is None:raise BlockingIOError()
  return b
 with patch.object(P,'exists',return_value=False),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(raw))),patch.object(P,'read_bytes',return_value=raw),patch.object(os,'read',read):
  try:assert sco['fixture']()==1995
  except RuntimeError as e:print(str(e)[:80]);assert not expected
  else:assert expected
print('checks 7')
with tempfile.TemporaryDirectory() as t:
 root=P(t).resolve()
 active=root/'active';peer=root/'peer';tmp=root/'transfer'
 shutil.copytree(d/'e850-verified-profiles-p3eagea8/ports',active)
 shutil.copytree(d/'e850-inactive-ov-boot-d0pw7qqo',peer)
 for p in [active,peer,*active.rglob('*'),*peer.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)
 blob=b''.join((home/n).read_bytes() for n in ('fimc-is.ko.xz','is-cis-s5krc1s.ko.xz'))
 g={'__name__':'mock'}
 test=code.replace('/dev/shm/e850-ov-archive-a1414b61',str(tmp)).replace("any(x[1:3]==['/dev/shm','tmpfs'] for x in map(str.split,open('/proc/mounts')))","True").replace('st.st_uid==1000','st.st_uid==os.getuid()').replace('==(0,0,','==(os.getuid(),os.getgid(),')
 exec(test,g)
 dev=root.stat().st_dev
 def ok():pass
 def busy():raise RuntimeError('busy')
 def check(a,b):
  for p,h in ((a,orig),(b,dest)):g['pair_inventory'](p,h,0o755,dev)
 for case in ('wrong','short','extra','busy','reserve','old','ok'):
  tmp.write_bytes(blob[:-1] if case=='short' else b'!'+blob[1:] if case=='wrong' else blob);tmp.chmod(0o600)
  if case=='extra':(peer/'alt').touch()
  if case=='old':(active/'core/core.sh').chmod(0o666)
  with patch.object(shutil,'disk_usage',lambda path:types.SimpleNamespace(free=(270000 if case=='reserve' else 272820)*1024)):
   try:g['assemble'](active,peer,dev,ok,busy if case=='busy' else ok)
   except RuntimeError as e:
    print(case,e);assert case!='ok' and not (peer/'core').exists()
   else:assert case=='ok'
  if case=='extra':(peer/'alt').rename(root/'alt')
  if case=='old':(active/'core/core.sh').chmod(0o644)
 check(active,peer)
 try:g['do_switch'](root,active,peer,ok,busy,ok)
 except RuntimeError as e:assert str(e)=='busy'
 else:raise AssertionError
 check(active,peer)
 g['do_switch'](root,active,peer,ok,ok,ok)
 check(peer,active)
 try:check(active,peer)
 except RuntimeError:pass
 else:raise AssertionError
 g['do_switch'](root,peer,active,ok,ok,ok)
 check(active,peer)
 print('20+20 exchange/restore ok')
PY
```

### 20개 조립 요청의 실제 판정 확인

WSL Ubuntu · SHA256 `6314817051b63e07627c94f9f788f82995e91aa0cd0c9662bafbf998dc891cdc`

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
boot='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-ovdefault-470286f66994; test -f \"$d/log\";tail -5 \"$d/log\"|cut -c1-111|tr -c 'a-zA-Z0-9_.,:/+\\n' _|sed 's/^/OBS=RUN:/'","echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .);echo OBS=SYS:$(systemctl is-system-running||true);echo OBS=FREE:$(df -Pk /boot|awk 'END{print $4}');echo OBS=STOR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=AGE:$(cut -d. -f1 /proc/uptime);echo OBS=CAM:$(systemctl is-active e850-camera@e850||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)"]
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

### 기본 부팅용 20개 구성 교환 요청

WSL Ubuntu · SHA256 `b5015e7daacd444dd02ab095a26a772654ecf32694544cbb0e6590ddccbc82e0`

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
boot='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","test \"$(sha256sum /run/e850-ovdefault-470286f66994/apply|cut -c1-64)\" = 4b25073fa85fc7b8cc68f1492328ee2886b74dfd274af49773a8c4f7a1c463c5 && grep -q '^OV_STAGED_2463_50000$' /run/e850-ovdefault-470286f66994/log && systemd-run -q --unit=e850-ov-switch-a1414b61 --property=RuntimeMaxSec=180 --property=SendSIGKILL=no --property=StandardOutput=append:/run/e850-ovdefault-470286f66994/switch --property=StandardError=inherit /usr/bin/python3 -I /run/e850-ovdefault-470286f66994/apply switch 30f86673 $(($(cut -d. -f1 /proc/uptime)+110))"]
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

### 저장 환경 정상 재부팅과 송신 없는 UART 관측

WSL Ubuntu · SHA256 `3a7403e802ab07ee862165686626d46babe90bacecaeed06f6bd452824ca3a00`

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
g=ns['acm_external_start'].__globals__.copy()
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
result=Path(tempfile.mkdtemp(dir=private,prefix='e850-ov-autoboot-'))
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
wait_start=gate
console=sys.stdout
def signal(msg):print(msg,file=console,flush=True)
signal('PRIVATE '+result.name)
def trigger(a,fd):
 check='set -eu; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82; test -d /boot/e850-ov-ready-30f86673; cut -d. -f1 /proc/uptime'
 out=sp.check_output(['ssh.exe','-T','-F',cfg,'-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','e850',check],timeout=12,text=True).splitlines()
 assert len(out)==1
 limit=int(out[0])+100
 signal('FTDI_READY '+str(limit))
def boot(m,a,fd,new,resume,integration,plan,candidate):
 text=a.read_uart(fd,240,lambda v:cold.boot_evidence(v,expected) or 'E850_BOOT_LOAD_FAILED' in v or 'Kernel panic' in v)
 assert cold.boot_evidence(text,expected),'default boot evidence incomplete; no automatic retry'
 text+=a.read_uart(fd,10)
 assert cold.boot_evidence(text,expected)
 ns['acm_uart_order'](text)
 signal('DEFAULT_ACM_ORDER_OK')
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
  job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nextra=[f'test \"$(sha256sum /run/e850-ovdefault-470286f66994/apply|cut -c1-64)\" = 4b25073fa85fc7b8cc68f1492328ee2886b74dfd274af49773a8c4f7a1c463c5 && systemd-run --unit=e850-ov-autoboot-a1414b61 --property=RuntimeMaxSec=130 --property=SendSIGKILL=no /usr/bin/python3 -I /run/e850-ovdefault-470286f66994/apply normal 30f86673 {limit}']\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
  job=job.replace('extra=[f', 'limit='+str(limit)+'\nextra=[f')
  assert proc.poll() is None and 0<limit<10**8
  result=sp.run(['bash','-c',job],timeout=45)
  print('CONTROL',result.returncode,flush=True)
sys.exit(proc.wait())
OUTER
```

### 일반 부팅 원본의 구간과 검사식 확인

WSL Ubuntu · SHA256 `a4955bb49f7cf736e5576155b9f4a348e50246ccf9e19c3d554098662d484c60`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import re,hashlib
p=Path.home()/'.local/share/e850-evidence/e850-itmon-boot-36d83e31d5/session.log'
raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='1e2f00e4d9e62a205ae2ba6d5555b043032a20500a33f5f723e71831a854f146'
t=raw.decode(errors='replace').replace('\r','')
t=t[t.rfind('U-Boot 2026.01-dirty'):]
for word in ('Handing PID1 to /sbin/init','Kernel panic','E850_CORE STOP'):
 i=t.index(word);line=t[:i].split('\n')[-1]
 print(word,i,'prefix len',len(line),'marker',t.rfind('[HOST]',0,i),'source',[(k,k in t[i-1500:i+1500]) for k in ('re.search','re.compile','grep','raise','function','\\n','if(','regex','|Oops','-match','query')])
 print(re.sub(r'[A-Za-z0-9]{10,}','XXX',t[i-35:i+len(word)+30]))
PY
```

### WSL 이전 부팅의 실제 UART 구간과 반례

WSL Ubuntu · SHA256 `2340981c262a2a8fca33927cb75aad1edf68420685ff330af34a60863a2cfdc2`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'DRY'
import sys,ast,subprocess as sp,re,hashlib
from pathlib import Path
s=Path('docs/archive/20261216-ov-fit-trial_KO.md').read_text()
wrapper=s.split("### 저장 환경 정상 재부팅과 송신 없는 UART 관측\n")[1].split("python3 -I - <<'OUTER'\n")[1].split("\nOUTER\n")[0]
compile(wrapper,'outer','exec')
def at(n):
 return ast.literal_eval(next(x.value for x in ast.walk(ast.parse(wrapper)) if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id==n))
body=at('body');job=at('job')
compile(body,'child','exec')
assert all(a not in body for a in ['a.send(','a.command(','wait_start(a,fd)','m.uart_gate('])
assert job.count('normal 30f86673')==1
job=job.replace('extra=[f','limit=99999999\nextra=[f')
cmd='\n'.join(x for x in job.splitlines() if not x.startswith('powershell.exe')).replace('pair live','pair dry')
assert 'pair dry' in cmd and 'pair live' not in cmd
sp.run(['bash','-c',cmd],check=True)
exec(body.split('import tempfile,types')[0])
d=Path.home()/'.local/share/e850-evidence'
p=d/'e850-itmon-boot-36d83e31d5/session.log'
t=p.read_bytes()
print('previous',len(t),hashlib.sha256(t).hexdigest(),flush=True)
text=t.decode(errors='replace').replace('\r','')
start=text.rfind('U-Boot 2026.01-dirty')
assert start>=0
assert hashlib.sha256(t).hexdigest()=='1e2f00e4d9e62a205ae2ba6d5555b043032a20500a33f5f723e71831a854f146'
text=text[start:]
pos=max(text.index(s)+len(s) for s in ('[stage1-storage] Handing PID1 to /sbin/init (systemd)','USB_STATE=CONFIGURED'))
text=text[:text.index('\n',pos)+1]
print('boot_check',cold.boot_evidence(text,expected),len(text))
for k in ('bootcmd','e850_initrd','e850_dtb','e850_fdt'):print(k,new[k])
assert cold.boot_evidence(text,expected)
assert not any(cold.boot_evidence(v,expected) for v in (text+'Kernel panic\n',text.replace('2764600 bytes','2764601 bytes'),text.replace('USB_STATE=CONFIGURED','USB_STATE=other'),text+'\n=> \n'))
trial=(d/'e850-fit-boot-oquzep4j/session.log').read_bytes()
assert hashlib.sha256(trial).hexdigest()=='973b5119c84d3f73adab1a81ae2e9a79dca48715231f1d490bfa12a8dd9794a4'
ns['acm_uart_order'](trial.decode(errors='replace'))
print('PASS')
DRY
```

### 기본 경로 교환 결과 확인

WSL Ubuntu · SHA256 `9780fddf2b908963c8727a6e79a41327dd93e5a6ace6eeb3a52864668ac4d7ca`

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
boot='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","d=/run/e850-ovdefault-470286f66994; test -f \"$d/switch\";tail -7 \"$d/switch\"|cut -c1-111|tr -c 'a-zA-Z0-9_.,:/+\\n' _|sed 's/^/OBS=RUN:/'","echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .);echo OBS=SYS:$(systemctl is-system-running||true);echo OBS=FREE:$(df -Pk /boot|awk 'END{print $4}');echo OBS=STOR:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=AGE:$(cut -d. -f1 /proc/uptime);echo OBS=CAM:$(systemctl is-active e850-camera@e850||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)"]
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

## 경로별 판정과 복구

기존 기본 경로는 /boot/e850-r3-tmu-trial, 별도 후보 경로는 /boot/e850-ov-ready-30f86673이다. 교환 후에는 후자가 직전 20개 전체의 복구 경로가 된다. 파일 SHA256을 기준으로 현재 방향을 판정한다. 교환 로그가 끊기거나 재부팅이 실패하면 반복 실행하지 않는다. U-Boot의 기존 환경 및 커널을 유지한다. 이전 환경의 DT·initramfs를 쓰려면 실제 프롬프트와 저장 환경을 확인한 뒤 기존 FTDI 절차에서 직전 구성의 경로와 CRC 2572fbf2, aab39030을 함께 사용한다. 이때 새 DT의 LDO24 검사를 그대로 적용하지 않는다. 경로 불일치, 커널·저장 오류, 냉각·복구 불확실 시 전환하지 않는다. 정상 복구된 Linux에서 두 디렉터리의 해시 전체와 부팅 환경, 유휴 상태를 재검사하고 반대 방향의 교환은 별도로 검토한다. WSL에서만 역교환을 검증했다. 실제 보드 복구를 위해 되돌리는 시험을 하지 않는다.

DVS용 XZ는 보존용이다. 별도 DVS 프로필에서는 XZ를 풀어 원래 길이와 SHA256을 검증한 뒤 그 프로필의 ABI와 결합을 검토한다. OV 부팅에서 적재하지 않는다. 기존 boot-identity.json 및 trial-boot-plan.json은 과거 시험의 명세이고 주소·크기·CRC와 해시를 대조하는 데 사용한다. 옛 시험용 부팅 인자를 현재 환경에 덧붙이지 않는다.

### 기본 자동 기동 후 서비스와 양쪽 DT·initramfs 및 환경 해시 확인

WSL Ubuntu · SHA256 `e568dadf8232b25c0ae05899f1e6cc50142c356d7e0ba09435358afe30462f67`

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
boot='9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" != '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["echo OBS=UP:$(cut -d. -f1 /proc/uptime);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr \" \" .);echo OBS=STORAGE:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FAULT:$(dmesg|grep -Eic 'I/O error|EXT4-fs error|mmc.*timeout|Kernel panic|\\bBUG:|Oops:|Unable to handle|soft lockup|Out of memory');echo OBS=STATUS:$(systemctl is-system-running);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","echo OBS=BOOT:$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64); echo OBS=START:$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64); echo OBS=FAIL:$(systemctl --failed --no-legend|wc -l);echo OBS=MODULES:$(wc -l </proc/modules);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier);echo OBS=REPLAY:$(dmesg|grep -ci 'recovery complete');echo OBS=LAN:$(tr -d '\\0' </proc/device-tree/acpm_mfd_bus@11A50000/s2mpu12mfd@1f/regulators/LDO24/regulator-name)","for f in /etc/systemd/system/e850-platform.service /opt/e850-hdmi-init/startup.py; do echo OBS=LIVE:$(findmnt -M \"$f\" -nro FSROOT);done;for u in e850-platform e850-wifi e850-access e850-xfce@e850 e850-camera@e850 e850-camera-icon@e850;do echo OBS=UNIT:$u:$(systemctl is-enabled $u):$(systemctl is-active $u);done","echo OBS=ROOT:$(findmnt -nro SOURCE,FSTYPE /|tr \" \" .);echo OBS=CAM:$(cat /sys/class/devfreq/17000040.devfreq_cam/cur_freq);echo OBS=CPU:$(cat /sys/devices/system/cpu/online);echo OBS=MODE:$(cat /sys/class/thermal/thermal_zone*/mode|xargs|tr \" \" .);echo OBS=FRESH:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=FREE:$(df -Pk /boot |awk 'END{print $4}');echo OBS=JOURNALS:$(journalctl --list-boots --no-pager|wc -l)","test \"$(cat /sys/block/mmcblk0boot1/force_ro)\" = 1 || exit 39;echo OBS=ENV:$(head -c131072 /dev/mmcblk0boot1|sha256sum|cut -c1-64);for f in /boot/e850-r3-tmu-trial/{ov5647.dtb,trial-initramfs.cpio.gz} /boot/e850-ov-ready-30f86673/{ov5647.dtb,trial-initramfs.cpio.gz};do echo OBS=FILE:$f:$(sha256sum \"$f\"|cut -c1-64);done"]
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
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$ws=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
foreach($w in $ws){
 $p=Get-CimInstance Win32_Process -Filter ("ProcessId="+$w.Id)
 $parent=Get-CimInstance Win32_Process -Filter ("ProcessId="+$p.ParentProcessId)
 $auto=($parent.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect")
 $manual=($parent.CommandLine -match "Open-E850\.ps1")
 $links=@(Get-NetTCPConnection -OwningProcess $w.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
 "VNC auto=$auto manual=$manual connected=$links responsive="+$w.Responding
}'
```

### 자동 부팅의 수신 기록 식별

WSL Ubuntu · SHA256 `4fd81c4871c2683ef4b0e375f434529d837097e276c8acbe27a3a8d05d48a097`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - <<'PY'
from pathlib import Path
import hashlib,re
p=Path.home()/'.local/share/e850-evidence/e850-ov-autoboot-lvizg2ls'
for name in ['session.log','progress.log']:
 b=(p/name).read_bytes()
 print(name,len(b),hashlib.sha256(b).hexdigest())
t=(p/'session.log').read_bytes().decode(errors='replace').replace('\r','')
for k in ['U-Boot 2026','Hit any key','=> ','46926148 bytes read','161412 bytes read','2764600 bytes read','Starting kernel ...','Linux version ','Kernel command line: ','Root identity matched: /dev/mmcblk0p24','Handing PID1 to /sbin/init (systemd)','USB_STATE=CONFIGURED','Kernel panic','E850_BOOT_LOAD_FAILED','E850_CORE STOP','ACM gadget bound','wlbt:']:
 print(k,t.count(k))
PY
```

### 새 기본 자동 기동의 SSH 원본 보존

WSL Ubuntu · SHA256 `9579578539be6f14caea40f40aab602c8eec2ea3065322125ac7feff1e54f424`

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
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','ConnectTimeout=5','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.stderr:
  with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-retrieve-err-',delete=False) as f:
   f.write(r.stderr);print(P(f.name).name)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr),[x for x in ("timed out","refused","closed","unreachable","reset","Permission denied","host key") if x.lower() in r.stderr.decode(errors="replace").lower()]))
 return r.stdout
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
import gzip
data=gzip.decompress(ssh('set -eu;test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+';gzip -1c /run/e850-platform-startup.kmsg'))
import re
assert hashlib.sha256(data).hexdigest()=='c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be'
seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',data)]
assert 0<len(data)<8388608 and seq==list(range(len(seq)))
print('SSH_NEW',seq[-1],len(data))
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-default-start-',delete=False) as f:
 f.write(data)
 print(P(f.name).name)
PY
```

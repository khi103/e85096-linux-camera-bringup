# HDMI 초기화 도중 온도 중단과 재발 방지 후보

2026-12-15 KST. 4fd490b에서 정상 재부팅 후 보드의 플랫폼·무선·원격 GUI는 자동 기동했다. 유선 PC에서는 E850 Linux 바로가기를 열어 원격 입력을 검증했다. [부팅 검증 원문](20261215-tmu-restore_KO.md) 참조.

## 실제 관측

- 플랫폼 서비스는 부팅 14.384065초부터 30.121828초까지 실행됐다. HDMI는 30.131316초부터 31.245251초까지, Wi-Fi 드라이버는 30.135840초부터 33.803260초까지 실행됐다. 시작 차이는 4.524 ms다.
- LT8912B의 BRIDGE_IO 1–25는 모두 RC 0이다. 읽기 3회와 쓰기 22회 뒤에 `STOP: Temperature safety STOP LITTLE0 55000`이 기록됐다. 전체 115회 쓰기와 모드 재확인은 미완료다. 이 값은 프로그램의 안전 중단선이다. 하드웨어 열 차단 발동이나 고장으로 단정하지 않는다.
- 플랫폼 kmsg 이후 HDMI 중단까지 추가된 구간에서 대소문자 구분 없는 scsc 22회와 wlbt 32회가 검출됐다. 동시에 기동했음을 보여 주며, 발열의 단일 원인으로 확정하지 않는다. 같은 부팅에서 레지스터 쓰기 재개나 초기화 서비스 재시작을 하지 않는다. 기존 물리 HDMI 성공과 이번 기동 결과를 분리한다.
- 보드 원본은 WSL root의 비공개 e850-hdmi-evidence-fee76ddf1b 폴더에 있다. 하드웨어 레지스터 표와 비공개 로그를 GitHub로 보내지 않는다.

## 소프트웨어 변경

[기존 서비스 생성기](../../tools/functional-acceptance/e850-autonomous-hdmi-power.py)의 설치용 unit과 시작 코드에 반영했다. 플랫폼은 실제 필수 의존성이며 Wi-Fi는 같은 기동 트랜잭션에 있을 때 순서만 지정한다. AP, DHCP와 VPN 성공에 의존하지 않는다. 드라이버 시작이 끝난 후 브리지 접근 전에 1초 간격으로 정상 표본 5개가 연속으로 44°C 이하여야 한다. 44°C는 이번 플랫폼 준비 구간의 관측 최고값을 사용한 시험 기준이며 제조사 정격이 아니다. 30초 이내에 준비되지 않으면 쓰기 전에 중단한다. 시작 직전에 상태와 boot1 및 온도를 재확인한다. 55°C 이상·비정상값·관측 실패·커널 오류는 기다리지 않고 중단한다. 모든 기존 I²C 접근 전후의 검사와 35초 작업 한도 및 재시도 금지를 유지한다.

호스트 후보는 hdmi-ready-m48ygt9f 폴더에 보존했다. 이번 보드에 설치하지 않았다. 원본 파일을 확인하지 않은 신규 보드에서 과거 시험 컨트롤러를 실행하지 않는다. 실제 적용에는 보존 원본과 수정본 신원, 기존 부팅·서비스·복구 상태, 부분 설정 복구 승인 및 새 기동 경로 확인이 필요하다. 완료 판정은 새 부팅에서 115회 쓰기·123회 전송·모드 읽기와 완료 표식, 3개 온도 영역, 카메라·GPU 유휴 상태, 무선과 GUI 유지를 함께 확인한다. 물리 화면 관측은 별도다.

## WSL Ubuntu 실행 이력

COM12 읽기에는 기존 관측기와 현재 부팅 해시를 사용했다. 증거 보존과 재생은 개인 파일을 만든 WSL root 실행 경로에서 수행했다. 일반 계정으로 첫 보존을 시도했을 때 파일 접근 권한이 없어 보드 연결 전에 종료됐다. 기존 권한을 완화하지 않았다. 마지막 systemd 검사에서는 WSL에 없는 보드 서비스를 임시 폴더에 구성했다. 실제 플랫폼 unit과 WLAN drop-in의 oneshot 모형을 사용했고 별도로 실제 보드의 관련 의존성도 대조했다.

### 초기 실패 상태

```python
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot=sys.argv[1]
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
lines,marks=m['commands'](helper,port,token)
lines,marks=lines[:1],marks[:1]
extra=[r"""for f in /etc/systemd/system/e850-hdmi-init.service /run/e850-hdmi-init.log /opt/e850-hdmi-init/startup.py;do echo FILE=${f##*/}:$(sha256sum "$f"|cut -d" " -f1);done; tail -4 /run/e850-hdmi-init.log|sed -E 's/[^a-zA-Z0-9.=-]/_/g;s/^/LOG=/'|cut -c1-128;echo RUNDIR=$(ls -A /run/e850-hdmi-init|wc -l); systemctl show e850-hdmi-init.service -p Requires -p Wants -p After -p DropInPaths -p Restart|sed -E 's/[= ]/:/g;s/^/UNIT=/'|cut -c1-132""",r"""for u in e850-platform e850-hdmi-init e850-wifi;do echo SERVICE=$u:$(systemctl show --value -p ExecMainStartTimestampMonotonic $u.service):$(systemctl show --value -p ExecMainExitTimestampMonotonic $u.service);done; for f in /run/e850-hdmi-init/*;do if test -f "$f";then echo SIZE=${f##*/}:$(stat -c %s "$f");fi;done; echo EARLIEST=$(python3 -I -c 'import os; f=os.open("/dev/kmsg",os.O_RDONLY|os.O_NONBLOCK);os.lseek(f,0,0);print(os.read(f,65536).split(b",")[1].decode())');echo HDMI=$(readlink -f /sys/devices/platform/14410000.is_sensor1/driver|xargs basename);echo EXTPATH=$(test -e /etc/systemd/system/e850-hdmi-init.service.d && echo 1 || echo 0)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:UNIT|SIZE|HDMI|EXTPATH|RUNDIR|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels)
res=preflight.parse(rc,stdout,count)
got=re.findall(rb'(?m)^ID=([0-9a-f-]{36})\s*$',stdout)
assert len(got)==1
res={'steps':res['steps'],'boot_sha256':hashlib.sha256(got[0]).hexdigest(),'status':'COLLECTED' if rc==0 and stdout.count(b'PHASE=COMPLETE')==1 else 'INCOMPLETE'}
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-readiness-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],res['details'])
```

### 비공개 증거 보존

```python
import runpy,os,contextlib,hashlib,json,re,io,zipfile
from pathlib import Path
os.umask(0o077)
t=runpy.run_path("tools/boot-stabilization/e850-ov-functional-trial.py")
private=Path.home()/'.local/share/e850-evidence'
d=private/'e850-tmu-boot-498c58648c'
boot=json.loads(t['checked'](d/'restored-boot.json','7ff4eeff39fe40f01d2ee3646a617ca7bd12b85a286c06874fe3e257a3ecfd09',484))['boot']
with zipfile.ZipFile(io.BytesIO(t['checked'](d/'restored-service.zip','452b1c45b28218f30230367d466141f5ee768f083cdc0825dada6d8f84d2d579',38820))) as z:
 assert z.testzip() is None
 core=z.read('e850-platform-startup.kmsg')
f,ctx=t['context']()
z,promote,ins,x,mf,new,env=ctx
base,r20,probe,resume,ctl,e,rr,m,kit,dummy,a,b,default,saved,expected,deploy,required=x
out=private/('e850-hdmi-evidence-'+os.urandom(5).hex())
out.mkdir(mode=0o700);print(out.name,flush=True)
e.CHUNK=4096
with (out/'log').open('xb') as log,contextlib.redirect_stdout(logfile:=io.StringIO()):
 a.LOG=log
 a.host_guard()
 assert f.native(m,a,dummy,expected)==boot
 q=lambda c,t=45:m.query(a,c,t)
 files={'/run/e850-hdmi-init.log':'94423d0c6f525f59b1f9cd2880fc7f73bb0230e70441f54bf65ee3d126f9c1d5','/opt/e850-hdmi-init/startup.py':'11bdf77b4342f9d8c0902d09c2235f0ddb60029a067a73d6b1c20dfefb9c1d37','/run/e850-hdmi-init/kernel.kmsg':None}
 for path,h in files.items():
  c='test -f '+path+' && test ! -L '+path+' && echo EVIDENCE $(stat -c %s '+path+') $(sha256sum '+path+'|cut -d" " -f1)'
  (size,digest),=re.findall(r'(?m)^EVIDENCE (\d+) ([0-9a-f]{64})\s*$',q(c))
  if h:
   assert h==digest and int(size)<=26000
   blob=promote.read_file(e,q,path,out/Path(path).name,int(size),h)
  else:
   assert int(size)==151447 and len(core)==146941
   pos=len(core)
   blob=core
   for i in range(pos,int(size),e.CHUNK):
    n=min(e.CHUNK,int(size)-i)
    blob+=e.chunk(q(e.cmd(e.GET,path,i,n),90),i,n)
   assert t['sha'](blob)==digest
   with (out/'kernel.kmsg').open('xb') as p:p.write(blob)
s=(out/'e850-hdmi-init.log').read_text()
rows=re.findall(r'(?m)^BRIDGE_IO (\d+) (read|write) .*? RC (\d+)',s)
assert [int(x[0]) for x in rows]==list(range(1,26)) and all(x[2]=='0' for x in rows)
print('ops',len(rows),'writes',sum(x[1]=='write' for x in rows),'STOP',s.splitlines()[-1])
extra=(out/'kernel.kmsg').read_bytes()[len(core):]
print('activity',[(key,len(re.findall(key.encode(),extra,re.I))) for key in ['scsc','wlbt','thermal','tmu','I/O error','panic','BUG:','WARNING: CPU:']])
for p in sorted(out.iterdir()):print(p.name,p.stat().st_size,t['sha'](p.read_bytes()))
```

### 실제 서비스 코드 기반 후보 및 경계 검사

```python
import ast,contextlib,io,os,runpy,types,hashlib,subprocess,tempfile
from pathlib import Path
os.umask(0o077)
d=Path.home()/'.local/share/e850-evidence/e850-hdmi-evidence-fee76ddf1b'
mod=runpy.run_path('tools/functional-acceptance/e850-autonomous-hdmi-power.py')
read=mod['checked']
old=read(d/'startup.py','11bdf77b4342f9d8c0902d09c2235f0ddb60029a067a73d6b1c20dfefb9c1d37',25045)
log=read(d/'e850-hdmi-init.log','94423d0c6f525f59b1f9cd2880fc7f73bb0230e70441f54bf65ee3d126f9c1d5',1022)
assert log.endswith(b'STOP: Temperature safety STOP LITTLE0 55000\n')
new=mod['with_bridge_ready'](old.decode())
unit=mod['UNIT_TEXT']
assert mod['sha'](unit.replace(b'Requires=e850-platform.service\n',b'').replace(b' e850-wifi.service\n',b'\n'))=='2cb2dc69c6527c08c1534c3a16da0adc882cc2aa14e208551b0c80f563442ca2'
assert b'Restart=no' in unit and b'Requires=e850-wifi' not in unit
assert new.count(b'bridge_ready(mon);r=program_bridge(mon)')==1
for bad in (new,old.replace(b'inv=inventory()',b'inv=None')):
 try:mod['with_bridge_ready'](bad.decode())
 except RuntimeError:pass
 else:raise AssertionError('bad anchor')
def funcs(src):
 return {n.name:ast.get_source_segment(src,n) for n in ast.parse(src).body if isinstance(n,ast.FunctionDef)}
a=funcs(old.decode());b=funcs(new.decode())
assert set(b)-set(a)=={'bridge_ready'} and all(a[k]==b[k] for k in a)
for name in ['temps','bridge_transfer','bridge_preflight','program_bridge','state','installed','check_env']:assert name in a
for case in ('steady','warm','limit','high','low','fixed','missing','off','drain','clock','env','last'):
 state={'time':0,'reads':0}
 class Clock:
  def monotonic(self):return state['time']
  def sleep(self,v):state['time']+=v
 class Mock:
  def glob(self,pattern):return [Path(n) for n in (['LITTLE0','LITTLE1'] if case=='missing' else ['LITTLE0','LITTLE1','G3D'])]
 def read_zone(p):
  if p.name=='type':return p.parent.name
  if p.name=='mode':return 'disabled' if case=='off' else 'enabled'
  if p.parent.name!='LITTLE0':return '40000'
  state['reads']+=1
  return str({'warm':50000 if state['reads']==3 else 43000,'limit':55000,'high':61000,'low':4999,
              'fixed':10000,'clock':45000,'last':45000 if state['reads']==6 else 44000}.get(case,44000))
 def guard(which):
  if case==which:raise RuntimeError(which)
 ns=dict(need=mod['need'],read=read_zone,P=lambda _:Mock(),time=Clock(),state=lambda:guard('state'),check_env=lambda:guard('env'))
 exec(b['temps']+'\n'+b['bridge_ready'],ns)
 try:
  with contextlib.redirect_stdout(io.StringIO()):ns['bridge_ready'](types.SimpleNamespace(drain=lambda:guard('drain')))
 except RuntimeError as ex:
  assert case not in ('steady','warm')
  if case=='limit':assert str(ex)=='Temperature safety STOP LITTLE0 55000' and state['reads']==1
  if case=='clock':assert state['time']==30
 else:assert (case,state['time']) in [('steady',4),('warm',7)]
print('READY 2 positive 10 negative 2 anchor; unchanged functions',len(a))
out=Path(tempfile.mkdtemp(prefix='hdmi-ready-',dir=d.parent))
for name,data in [('startup.py',new),('e850-hdmi-init.service',unit)]:
 path=out/name
 with path.open('xb') as f:f.write(data)
 assert path.read_bytes()==data
 print(name,len(data),mod['sha'](data))
print(out.name)
v=subprocess.run(['systemd-analyze','verify','--man=no',str(out/'e850-hdmi-init.service')],capture_output=True,text=True)
print('systemd',v.returncode,[x[:160] for x in v.stderr.splitlines() if 'e850' in x][:4])
```

### 현재 서비스 간 순서와 온도

```python
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot=sys.argv[1]
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
lines,marks=m['commands'](helper,port,token)
lines,marks=lines[:1],marks[:1]
extra=[r"""for u in e850-platform e850-hdmi-init e850-wifi wpa_supplicant@wlan0 e850-remote-dns e850-tailscaled e850-access;do for p in Before After Requires; do systemctl show --value -p "$p" "$u.service"|tr " " "\n"|grep -E '^(e850-(platform|hdmi-init|wifi|remote-dns|tailscaled|access)|wpa_supplicant@wlan0)\.service$'|sed "s/^/EDGE=$u:$p:/"; done;done; for z in /sys/class/thermal/thermal_zone*;do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode");done;echo EMMCRW=$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo TAINT=$(cat /proc/sys/kernel/tainted)"""]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:EDGE|EMMCRW|COUNT|MODE|ERRORS|ENTRY|FILE|FAILUNIT|EARLIEST|DEVS|KERNEL|STATE|TDRIVER|COOL|GFX|TEMP|EMUL|MOD|INIT|DAEMON|SNAP|LOG|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:=/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels)
res=preflight.parse(rc,stdout,count)
got=re.findall(rb'(?m)^ID=([0-9a-f-]{36})\s*$',stdout)
assert len(got)==1
res={'steps':res['steps'],'boot_sha256':hashlib.sha256(got[0]).hexdigest(),'status':'COLLECTED' if rc==0 and stdout.count(b'PHASE=COMPLETE')==1 else 'INCOMPLETE'}
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-readiness-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],res['details'])
```

### 호스트 의존성 검사

```python
import hashlib,graphlib,json,runpy,subprocess,tempfile
from pathlib import Path
private=Path.home()/'.local/share/e850-evidence'
m=runpy.run_path('tools/functional-acceptance/e850-autonomous-hdmi-power.py')
unit=m['UNIT_TEXT']
edges=json.loads(m['checked'](private/'e850-tmu-readiness-15185bebf476.json','547739f38a5931fc06220e3deade8a3ca88ff7c6b0797732358fbc0050824d7d',4096))['details']
g=graphlib.TopologicalSorter()
for s in edges:
 if not s.startswith('EDGE='):continue
 a,kind,b=s[5:].split(':');b=b.removesuffix('.service')
 if kind=='Before':g.add(b,a)
 if kind=='After':g.add(a,b)
g.add('e850-hdmi-init','e850-wifi')
assert 'e850-hdmi-init' in list(g.static_order())
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)
 platform=private/'e850-tmu-cuE5LLae/baseline/e850-platform.service'
 (t/platform.name).write_bytes(m['checked'](platform,'ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2',511))
 (t/m['UNIT']).write_bytes(unit)
 for wifi in (False,True):
  paths=[t/m['UNIT'],t/platform.name]
  if wifi:
   extra=Path('tools/functional-acceptance/wlan-boot/20-verified-init.conf').resolve()
   conf=m['checked'](extra,'73d6e2fe50d00d5d2f58aa5286bb1f10f1aad28d28e341e5999e05e8631a0f5c',2048)
   paths.append(t/'e850-wifi.service')
   paths[-1].write_bytes(conf.replace(b'[Service]\n',b'[Service]\nType=oneshot\nRemainAfterExit=yes\n'))
  r=subprocess.run(['systemd-analyze','verify','--man=no',*paths],capture_output=True,text=True)
  print('order verified',wifi,r.returncode,r.stderr[:160]);assert r.returncode==0
```

## 승인 후 변경 전 모의 시험

56cbf44 원본과 보존된 실제 실패 파일을 사용했다. [저장 프로필 부팅 도구](../../tools/boot-stabilization/e850-ov-functional-trial.py)의 `--review-hdmi-recovery`로 보드 쓰기 없이 COM12 명령을 생성한다. 전용 `--approved-hdmi-recovery` 분기는 한 부팅에만 대응하며 신규 보드 설치 절차에 포함하지 않는다. 기존 정책에 따른 복구 승인 후 사용한다. 대상의 원본 두 개는 각 교체 시 /opt/e850-hdmi-before-56cbf44/에 남긴다. 교체는 파일별로 원자적이며 둘 사이에 실패하면 재시도나 재부팅 없이 각 경로의 해시부터 확인한다. 같은 부팅에서 daemon-reload 또는 HDMI 재시작을 하지 않는다.

WSL Ubuntu root 임시 디렉터리에서 원본 파일 교체와 이상 상태를 재생한 코드다. COM12와 FTDI를 열지 않는다.

```python
import runpy,tempfile,os,hashlib,subprocess,types,contextlib,io
from pathlib import Path as P
from unittest.mock import Mock
t=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
hd=runpy.run_path('tools/functional-acceptance/e850-autonomous-hdmi-power.py')
private=P.home()/'.local/share/e850-evidence'
source=(private/'e850-hdmi-evidence-fee76ddf1b/startup.py').read_bytes()
new=hd['with_bridge_ready'](source.decode())
unit=hd['UNIT_TEXT']
prior=unit.replace(b'Requires=e850-platform.service\n',b'').replace(b' e850-wifi.service\n',b'\n')
def ident(p):
 b=P(p).read_bytes();return [len(b),hashlib.sha256(b).hexdigest()]
for case in ('good','hot','drift','existing','link','extra'):
 with tempfile.TemporaryDirectory() as d:
  root=P(d);startup=root/'startup.py';service=root/'e850-hdmi-init.service'
  link=root/'multi-user.target.wants'/service.name;link.parent.mkdir();link.symlink_to(service)
  backup=root/'prior'
  (root/'authorized').write_bytes(hd['AUTH'])
  startup.write_bytes(source);service.write_bytes(prior)
  for p in (startup,service):p.chmod(0o644)
  env=dict(P=P,os=os,need=t['need'],ident=ident,HD_AUTH=hd['AUTH'],HD_READY=hd['THERMAL_READY'],HD_UNIT=unit,
           HD_BEFORE={str(p):ident(p) for p in (startup,service)},HD_AFTER={str(p):[len(b),t['sha'](b)] for p,b in ((startup,new),(service,unit))},
           state=lambda:None,temps=lambda:dict(a=55000 if case=='hot' else 44000),failed_hdmi_only=lambda:None)
  if case=='existing':backup.mkdir()
  if case=='drift':service.write_bytes(prior+b' ')
  if case=='link':link.unlink()
  if case=='extra':
   env['subprocess']=Mock()
   env['subprocess'].run.return_value=types.SimpleNamespace(returncode=1,stdout='degraded')
   env['subprocess'].check_output.return_value='e850-hdmi-init.service failed\nother.service failed'
  try:
   if case=='extra':exec(t['HDMI_FAILED'],env)
   exec(t['HDMI_EXCHANGE'].replace('/opt/e850-hdmi-before-56cbf44',str(backup)),env)
   env['hdmi_exchange'](Mock())
  except RuntimeError as e:
   assert case!='good' and startup.read_bytes()==source and (not backup.exists() or not list(backup.iterdir()))
   print(case,str(e));continue
  assert case=='good' and startup.read_bytes()==new and service.read_bytes()==unit and (backup/startup.name).read_bytes()==source and (backup/service.name).read_bytes()==prior
  print('exchange ok')
print('all fixtures passed')
print([x for x in source.decode().splitlines() if 'def ident(' in x or 'def temps(' in x or 'import subprocess' in x])
```

## 804915f 적용과 첫 접근 전 중단

이전 복구 분기는 해당 커밋에서 확인한다. 보드 스크립트가 38.816초까지 준비 표본 5회를 얻고 39.014초 이전에 최종 검사에서 멈췄다. 30초 기한까지 여유가 있었고 최종 온도는 기록되지 않았다. 상태 검사와 boot1 검사 직후의 발열 원인은 확정하지 않는다. 수정본은 마지막 표본도 출력하고 44°C 초과 시 연속 횟수를 초기화한다. 전체 상태 검사는 6초 안에만 유효하며 첫 접근 직전 boot1·커널 감시·온도·기한을 확인한다. 기존 트랜잭션 내부 검사는 동일하다. 새 분기는 804915f의 실제 첫 접근 전 중단에만 대응해 startup.py를 /opt/e850-hdmi-before-804915f/에 보존한다.

다음은 당시의 WSL 실험 입력이다. COM12 관찰에는 부팅 ID의 SHA-256과 dry 또는 live를 전달했다. 개인 식별자는 생략한다.

### 직후 관찰

```python
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot=sys.argv[1]
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=[
"""echo FAILED=$(systemctl list-units --failed --no-legend --plain --no-pager |wc -l); for u in e850-platform e850-hdmi-init wpa_supplicant@wlan0 e850-wifi e850-remote-dns e850-tailscaled e850-access; do echo SERVICE=$u:$(systemctl show --value -p ActiveState $u.service):$(systemctl show --value -p Result $u.service); done; systemctl list-units --all 'e850-desktop@*.service' --no-legend --plain --no-pager|awk '{print "GUI="$2":"$3":"$4}'; awk '{n++;if($5!="Live") b++} END {print "LIVE="(n-b)":"n}' /proc/modules; echo TAINT=$(cat /proc/sys/kernel/tainted)""",
"""for n in dss-debug-kinfo debug-kinfo ITMON.0 ITMON@0; do d=/sys/bus/platform/devices/$n; if test -d "$d"; then if test -L "$d/driver"; then echo BOUND=$n; else echo UNBOUND=$n; fi; fi; done; if test -r /sys/kernel/debug/devices_deferred; then awk '{print "DEFER="$1}' /sys/kernel/debug/devices_deferred; fi; find /lib/modules/$(uname -r) -name '*kinfo*.ko*' -printf 'KINFO=%f\\n'; echo KINFO_MODULE=$(test -d /sys/module/debug_snapshot_debug_kinfo && echo Y || echo N); echo ITMON_MODULE=$(test -d /sys/module/exynos_itmon && echo Y || echo N)""",
"""journalctl -k -b -o cat --no-pager |grep -Eio 'Invalid Keep data of ITMON|modalias failure on .*/but_zones|probe of ITMON[^ ]* failed with error -[0-9]+|Unexpected interrupt latency|I/O error|EXT4-fs error|DTP detected|[[:space:]]BUG:|Oops:|kernel panic|thermal shutdown|deferred probe pending|Failed to register cpuidle|regulatory.db is malformed|firmware: failed to load [A-Za-z0-9._/-]+' |sort |uniq -c |awk '{$1=$1;gsub(/ /,"_");print "EVENT="$0}'; echo JOURNAL=$(journalctl -k -b -o cat --no-pager|wc -l)"""]
extra.append("""echo SAMPLES=$(grep -c '^E850_THERMAL_READY_SAMPLE' /run/e850-platform-startup.log);echo HDHASH=$(sha256sum /opt/e850-hdmi-init/startup.py|cut -d" " -f1); echo START=$(sha256sum /opt/e850-platform/startup.py|cut -d" " -f1); echo LOGHASH=$(sha256sum /run/e850-platform-startup.kmsg|cut -d" " -f1);echo LOGSIZE=$(stat -c %s /run/e850-platform-startup.kmsg);echo LAST=$(grep -aE '^[0-9]+,[0-9]+,' /run/e850-platform-startup.kmsg|tail -1|cut -d, -f2)""")
extra.append("""echo MODULES=$(grep -c '^MODULE_LOAD_PASS ' /run/e850-platform-startup.log); echo HDMIPASS=$(grep -c '^AUTONOMOUS_HDMI_INIT_PASS' /run/e850-hdmi-init.log); echo TMU=$(journalctl -b -k --no-pager -o cat|grep -c '^E850_TMU_INIT COMPLETE'); echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); echo WARN=$(journalctl -b -u e850-wifi --no-pager -o cat |grep -c '^WLAN_KMSG_EARLY_MMC_REVIEW'); for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode"); done; echo BOOTRO=$(cat /sys/block/mmcblk0boot1/force_ro)""")
extra.append(r"""f=/run/e850-hdmi-init.log;echo READY=$(grep -c '^HDMI_TEMPERATURE ' "$f");echo GOOD=$(grep -c '^BRIDGE_IO .* RC 0' "$f");echo OPS=$(grep -c '^BRIDGE_IO ' "$f");echo WRITES=$(grep -c '^BRIDGE_IO [0-9]* write ' "$f");echo UNIT=$(sha256sum /etc/systemd/system/e850-hdmi-init.service|cut -d" " -f1);tail -n 2 "$f"|sed -E 's/[^a-zA-Z0-9.=-]/_/g;s/^/ENDLOG=/'|cut -c1-127""")
extra.append(r"""if test -f /run/e850-hdmi-init/result.json;then python3 -I -c 'import json; d=json.load(open("/run/e850-hdmi-init/result.json"));assert d["boot"]==open("/proc/sys/kernel/random/boot_id").read().strip(); b=d["bridge"]; print("RESULT=%s:%s:%s:%s:%s:%s:%s:%s"%(b["volatile_programming"],b["writes"],b["transactions"],b["sync_bits"],b["hdmi_mode_bit"],b["hpd_after"],*b["chip_id"]))';else echo RESULT=absent;fi""")
extra.append(r"""for u in e850-platform e850-hdmi-init e850-wifi;do echo TIME=$u:$(systemctl show --value -p ExecMainStartTimestampMonotonic $u.service):$(systemctl show --value -p ExecMainExitTimestampMonotonic $u.service);done;for f in /opt/e850-hdmi-before-56cbf44/*;do echo OLD=$(sha256sum "$f"|cut -d" " -f1);done; echo HASH=$(sha256sum /run/e850-hdmi-init.log|cut -d" " -f1)""")
lines,marks=m['commands'](helper,port,token)
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if sys.argv[2]=='dry':sys.exit()
labels=r'(?:READY|GOOD|OPS|WRITES|UNIT|ENDLOG|RESULT|TIME|OLD|HASH|SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels,optional_index=3)
res=m['parse'](preflight,rc,stdout,count)
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-status-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],res.get('observations'),res['details'])
```

### 준비 중단 원본 회수

```python
import runpy,os,contextlib,hashlib,json,re,io,zipfile
from pathlib import Path
os.umask(0o077)
t=runpy.run_path("tools/boot-stabilization/e850-ov-functional-trial.py")
private=Path.home()/'.local/share/e850-evidence'
d=private/'e850-tmu-boot-f636860534'
boot=json.loads(t['checked'](d/'restored-boot.json','081f8563ddb9123b6beb5d3b7e2029a0e7f5d128d093574cf493431e6687ab6b',484))['boot']
with zipfile.ZipFile(io.BytesIO(t['checked'](d/'restored-service.zip','364c3de5c092856d748ebffd0dbe7a823b41b3b63fecf6223bec46c897356d76',38820))) as z:
 assert z.testzip() is None
 core=z.read('e850-platform-startup.kmsg')
f,ctx=t['context']()
z,promote,ins,x,mf,new,env=ctx
base,r20,probe,resume,ctl,e,rr,m,kit,dummy,a,b,default,saved,expected,deploy,required=x
out=private/('e850-hdmi-evidence-'+os.urandom(5).hex())
out.mkdir(mode=0o700);print(out.name,flush=True)
e.CHUNK=4096
with (out/'log').open('xb') as log,contextlib.redirect_stdout(logfile:=io.StringIO()):
 a.LOG=log
 a.host_guard()
 assert f.native(m,a,dummy,expected)==boot
 q=lambda c,t=45:m.query(a,c,t)
 files={'/run/e850-hdmi-init.log':'bf5ac1505ee49d2dbdf82b7525c1eb75900358e30252e9868ac64ef64104e985','/opt/e850-hdmi-init/startup.py':'d632dbfdefb3097cf8c595bfbf3f785fb276eb41281678281f11edce604150f7','/run/e850-hdmi-init/kernel.kmsg':None}
 for path,h in files.items():
  c='test -f '+path+' && test ! -L '+path+' && echo EVIDENCE $(stat -c %s '+path+') $(sha256sum '+path+'|cut -d" " -f1)'
  (size,digest),=re.findall(r'(?m)^EVIDENCE (\d+) ([0-9a-f]{64})\s*$',q(c))
  if h:
   assert h==digest and int(size)<=26000
   blob=promote.read_file(e,q,path,out/Path(path).name,int(size),h)
  else:
   assert int(size)==178772 and len(core)==147033
   pos=len(core)
   blob=core
   for i in range(pos,int(size),e.CHUNK):
    n=min(e.CHUNK,int(size)-i)
    blob+=e.chunk(q(e.cmd(e.GET,path,i,n),90),i,n)
   assert t['sha'](blob)==digest
   with (out/'kernel.kmsg').open('xb') as p:p.write(blob)
s=(out/'e850-hdmi-init.log').read_text()
rows=re.findall(r'(?m)^BRIDGE_IO (\d+) (read|write) .*? RC (\d+)',s)
assert not rows and s.count('HDMI_TEMPERATURE')==6
print('ops',len(rows),'writes',sum(x[1]=='write' for x in rows),'STOP',s.splitlines()[-1])
extra=(out/'kernel.kmsg').read_bytes()[len(core):]
print('activity',[(key,len(re.findall(key.encode(),extra,re.I))) for key in ['scsc','wlbt','thermal','tmu','I/O error','panic','BUG:','WARNING: CPU:']])
for p in sorted(out.iterdir()):print(p.name,p.stat().st_size,t['sha'](p.read_bytes()))
```

### 준비 표본 회귀 검사

```python
import ast,contextlib,io,os,runpy,types,hashlib,subprocess,tempfile
from pathlib import Path
os.umask(0o077)
d=Path.home()/'.local/share/e850-evidence/e850-hdmi-evidence-fee76ddf1b'
mod=runpy.run_path('tools/functional-acceptance/e850-autonomous-hdmi-power.py')
read=mod['checked']
old=read(d/'startup.py','11bdf77b4342f9d8c0902d09c2235f0ddb60029a067a73d6b1c20dfefb9c1d37',25045)
log=read(d/'e850-hdmi-init.log','94423d0c6f525f59b1f9cd2880fc7f73bb0230e70441f54bf65ee3d126f9c1d5',1022)
assert log.endswith(b'STOP: Temperature safety STOP LITTLE0 55000\n')
new=mod['with_bridge_ready'](old.decode())
unit=mod['UNIT_TEXT']
assert mod['sha'](unit.replace(b'Requires=e850-platform.service\n',b'').replace(b' e850-wifi.service\n',b'\n'))=='2cb2dc69c6527c08c1534c3a16da0adc882cc2aa14e208551b0c80f563442ca2'
assert b'Restart=no' in unit and b'Requires=e850-wifi' not in unit
assert new.count(b'bridge_ready(mon);r=program_bridge(mon)')==1
for bad in (new,old.replace(b'inv=inventory()',b'inv=None')):
 try:mod['with_bridge_ready'](bad.decode())
 except RuntimeError:pass
 else:raise AssertionError('bad anchor')
def funcs(src):
 return {n.name:ast.get_source_segment(src,n) for n in ast.parse(src).body if isinstance(n,ast.FunctionDef)}
a=funcs(old.decode());b=funcs(new.decode())
assert set(b)-set(a)=={'bridge_ready'} and all(a[k]==b[k] for k in a)
for name in ['temps','bridge_transfer','bridge_preflight','program_bridge','state','installed','check_env']:assert name in a
for case in ('steady','warm','limit','high','low','fixed','missing','off','drain','clock','env','last','last_limit','last_stuck','state','late'):
 state={'time':0,'reads':0}
 class Clock:
  def monotonic(self):return state['time']
  def sleep(self,v):state['time']+=v
 class Mock:
  def glob(self,pattern):return [Path(n) for n in (['LITTLE0','LITTLE1'] if case=='missing' else ['LITTLE0','LITTLE1','G3D'])]
 def read_zone(p):
  if p.name=='type':return p.parent.name
  if p.name=='mode':return 'disabled' if case=='off' else 'enabled'
  if p.parent.name!='LITTLE0':return '40000'
  state['reads']+=1
  return str({'warm':50000 if state['reads']==3 else 43000,'limit':55000,'high':61000,'low':4999,
              'fixed':10000,'clock':45000,'last_limit':55000 if state['reads']==6 else 44000,'last_stuck':45000 if state['reads']%6==0 else 44000,'last':45000 if state['reads']==6 else 44000}.get(case,44000))
 def guard(which):
  if case==which:raise RuntimeError(which)
  if case=='late' and which=='env':state['time']+=27
 ns=dict(need=mod['need'],read=read_zone,P=lambda _:Mock(),time=Clock(),state=lambda:guard('state'),check_env=lambda:guard('env'))
 exec(b['temps']+'\n'+b['bridge_ready'],ns)
 try:
  with contextlib.redirect_stdout(io.StringIO()):ns['bridge_ready'](types.SimpleNamespace(drain=lambda:guard('drain')))
 except RuntimeError as ex:
  assert case not in ('steady','warm','last')
  if case=='limit':assert str(ex)=='Temperature safety STOP LITTLE0 55000' and state['reads']==1
  if case=='last_limit':assert '55000' in str(ex) and state['reads']==6
  if case in ('clock','last_stuck'):assert state['time']==30
 else:assert (case,state['time']) in [('steady',4),('warm',7),('last',9)]
print('READY 3 positive 13 negative 2 anchor; unchanged functions',len(a))
out=Path(tempfile.mkdtemp(prefix='hdmi-ready-',dir=d.parent))
for name,data in [('startup.py',new),('e850-hdmi-init.service',unit)]:
 path=out/name
 with path.open('xb') as f:f.write(data)
 assert path.read_bytes()==data
 print(name,len(data),mod['sha'](data))
print(out.name)
```

### 시작 파일 보존 검사

```python
import runpy,tempfile,os,hashlib,subprocess,types,contextlib,io
from pathlib import Path as P
from unittest.mock import Mock
t=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
hd=runpy.run_path('tools/functional-acceptance/e850-autonomous-hdmi-power.py')
private=P.home()/'.local/share/e850-evidence'
source=(private/'e850-hdmi-evidence-fee76ddf1b/startup.py').read_bytes()
new=hd['with_bridge_ready'](source.decode())
source=(private/'e850-hdmi-evidence-df3c000319/startup.py').read_bytes()
k=(private/'e850-hdmi-evidence-df3c000319/kernel.kmsg').read_bytes()
import re
print([re.sub(r'0x[0-9A-Fa-f]+','address',v.decode(errors='replace'))[:155] for v in k[147033:].splitlines() if b'panic' in v.lower()])
unit=hd['UNIT_TEXT']
prior=unit
def ident(p):
 b=P(p).read_bytes();return [len(b),hashlib.sha256(b).hexdigest()]
for case in ('good','hot','drift','existing','link','extra'):
 with tempfile.TemporaryDirectory() as d:
  root=P(d);startup=root/'startup.py';service=root/'e850-hdmi-init.service'
  link=root/'multi-user.target.wants'/service.name;link.parent.mkdir();link.symlink_to(service)
  backup=root/'prior'
  (root/'authorized').write_bytes(hd['AUTH'])
  startup.write_bytes(source);service.write_bytes(prior)
  for p in (startup,service):p.chmod(0o644)
  env=dict(P=P,os=os,need=t['need'],ident=ident,HD_AUTH=hd['AUTH'],HD_READY=hd['THERMAL_READY'],HD_UNIT=unit,
           HD_BEFORE={str(p):ident(p) for p in (startup,service)},HD_AFTER={str(p):[len(b),t['sha'](b)] for p,b in ((startup,new),(service,unit))},
           state=lambda:None,temps=lambda:dict(a=55000 if case=='hot' else 44000),failed_hdmi_only=lambda:None)
  if case=='existing':backup.mkdir()
  if case=='drift':service.write_bytes(prior+b' ')
  if case=='link':link.unlink()
  if case=='extra':
   env['subprocess']=Mock()
   env['subprocess'].run.return_value=types.SimpleNamespace(returncode=1,stdout='degraded')
   env['subprocess'].check_output.return_value='e850-hdmi-init.service failed\nother.service failed'
  try:
   if case=='extra':exec(t['HDMI_FAILED'],env)
   exec(t['HDMI_EXCHANGE'].replace('/opt/e850-hdmi-before-804915f',str(backup)),env)
   env['hdmi_exchange'](Mock())
  except RuntimeError as e:
   assert case!='good' and startup.read_bytes()==source and (not backup.exists() or not list(backup.iterdir()))
   print(case,str(e));continue
  assert case=='good' and startup.read_bytes()==new and service.read_bytes()==unit and (backup/startup.name).read_bytes()==source and not (backup/service.name).exists()
  print('exchange ok')
print('all fixtures passed')
print([x for x in source.decode().splitlines() if 'def ident(' in x or 'def temps(' in x or 'import subprocess' in x])
```

### OV 기본 DTB와 수정 DTBO 병합

```python
from pathlib import Path
import tempfile, subprocess, hashlib,runpy
out=Path.home()/'soc-project/linux510-out-base'
base=out/'arch/arm64/boot/dts/exynos/s5e3830.dtb'
over=Path('/tmp/e850-erd-s7n275t0/OV/new.dtbo')
saved=out/'dt-verify/merged.dtb'
candidate=Path('/tmp/e850-i2c-dt-gcqebbtf/ov5647-inactive-ports-candidate-metadata.dtb')
for p,h in zip([base,over,saved,candidate],['388a10382f1d60299af3d3a4f567432463142c9a45692160b9a3ad956c138401','ab091614fdb6c9211894f37985be2d0b06c0637f2925a148ceca187e48d79a01','9ccebed095017651d93a41a60d17706b76639848f5a76a34de70de48bebd403e','7bb3248f9d21727af9f62aec0b1c39fd8910f0defd729f24f7cc85fd8554c632']):
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h
root=Path(tempfile.mkdtemp(prefix='e850-ov-merge-'))
merged=root/'ov5647-codec-metadata-merged.dtb'
subprocess.run(['fdtoverlay','-i',base,'-o',merged,over],check=True)
raw=merged.read_bytes()
print(root,len(raw),hashlib.sha256(raw).hexdigest())
parse=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')['parse_fdt']
a,b,c=[parse(p.read_bytes()) for p in (saved,merged,candidate)]
old='/acpm_mfd_bus@11A50000/but_zones'
new=old.replace('/but_zones','/aud3004x@07/but_zones')
assert a[1]==b[1] and a[0][5:8]==b[0][5:8]
x,y,z=[v[2] for v in (a,b,c)]
assert x['/__symbols__']['but_zones']==old.encode()+b'\0' and y['/__symbols__']['but_zones']==new.encode()+b'\0'
x[new]=x.pop(old);x['/__symbols__']['but_zones']=new.encode()+b'\0'
assert x==y and x[new]==z[new]
print('merge ok',len(x),'nodes')
def delta(y,z):
 return sorted((p,k) for p in y.keys()|z.keys() for k in y.get(p,{}).keys()|z.get(p,{}).keys() if y.get(p,{}).get(k)!=z.get(p,{}).get(k))
diff=delta(y,z)
print(len(diff),diff[:24])
```

### 기존 보드용 변환과 동등성 비교

```python
from pathlib import Path
import runpy,hashlib
parse=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')['parse_fdt']
root=Path('/tmp/e850-ov-merge-5_zcf4z3')
merged=root/'ov5647-codec-metadata-merged.dtb'
candidate=Path('/tmp/e850-i2c-dt-gcqebbtf/ov5647-inactive-ports-candidate-metadata.dtb')
assert hashlib.sha256(merged.read_bytes()).hexdigest()=='3c5b4155327a001df43b369cc350b57076fbd86745f12ab489c22d0d6515db25'
assert hashlib.sha256(candidate.read_bytes()).hexdigest()=='7bb3248f9d21727af9f62aec0b1c39fd8910f0defd729f24f7cc85fd8554c632'
b,c=[parse(p.read_bytes()) for p in (merged,candidate)]
y,z=b[2],c[2]
import subprocess,shutil
m=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')
stage=root/'ov5647-metadata-stage.dtb'
dest=root/'ov5647-metadata-port-guard.dtb'
assert not stage.exists() and not dest.exists()
shutil.copyfile(merged,stage)
for i in range(1,8):
 subprocess.run(['fdtput','-t','x',stage,f'/cpus/cpu@{i:04d}','reg','0',format((i//4)*256+i%4,'x')],check=True)
subprocess.run(['fdtput','-d',stage,'/dwmmc0@12100000','support-cmdq'],check=True)
args='maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000 cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init e850.stage1=storage dummy_hcd.num=0 e850.vbus=1 e850.storage=off'
subprocess.run(['fdtput','-t','s',stage,'/chosen','bootargs',args],check=True)
data=m['disable_ports'](stage.read_bytes(),219)
h,r,n,_=parse(data)
assert h[5:8]==c[0][5:8] and r==c[1] and n==z
try:m['disable_ports'](data,219)
except RuntimeError as e:assert 'Unused-port contract differs' in str(e)
else:raise AssertionError('duplicate')
with dest.open('xb') as f:f.write(data)
assert dest.read_bytes()==data
print(dest.name,len(data),hashlib.sha256(data).hexdigest(),len(n),data==candidate.read_bytes())
```

## 9887937 보드 적용 결과

[새 부팅의 실제 온도·HDMI·원격 GUI 및 다음 진단](20261215-hdmi-runtime_KO.md). 2026-12-15 19:45 KST 저장 프로필에서 전송 123/123, 쓰기 115, 모드 판독 및 완료 표식 확인. 기존 실패의 재실행은 필요하지 않다.

# Wi-Fi 부팅 중단 시점과 열 보호 기록

기존 [부팅 보조 프로그램 수정](20261215-itmon-return_KO.md)의 검증된 저장소 패치 뒤에 [온도 기록 패치](../../tools/functional-acceptance/wlan-boot/thermal-evidence.patch)를 적용한다. 31.474130~35.241481초의 실패는 모듈 적재 이후다. 11.131823초의 41°C는 당시 측정값을 대신하지 못한다. 이전 원본과 보호 조건을 유지한다. 현행 부팅의 인증 프로세스는 재시작하지 않는다.

코드는 이력 재현용이다. 보드별 일시 신호나 호스트 환경을 신규 설치에 요구하지 않는다. 설치 후에는 `journalctl -b -u e850-wifi --no-pager`에서 WLAN_THERMAL과 WLAN_DRIVER_READY 또는 구체적인 중단 조건을 찾는다. 교체 전 파일은 동일 폴더의 .before-thermal-실행번호이며 복구 시 원본 해시를 대조한다.

## 보드와 WSL 대조

### 보존 자료와 타이밍

WSL Ubuntu · SHA256 `50da771bfc87b6c8b52c0d904507d7b61f259e89a843c2da1671ecb212483303`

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
extra=["set -eu;d=/run/e850-usb-f364a46ae03d;test \"$(sha256sum $d/host.json|cut -c1-64)\" = f2894a640915da733551b45fa6f51b241a88d9b3a56e24be86e3a7bbd2c7ca16; base64 -w160 \"$d/host.json\"|sed s/^/OBS=usb:/; echo OBS=done","set -eu; for u in e850-wifi e850-access wpa_supplicant@wlan0;do echo OBS=times:$u:$(systemctl show -p ExecMainStartTimestampMonotonic --value \"$u\"):$(systemctl show -p ExecMainExitTimestampMonotonic --value \"$u\");done;systemctl list-units --failed --no-legend --plain --no-pager |awk '{print \"OBS=failed:\"$1}'; echo OBS=undo:$(stat -c %a_%h_%u_%s /usr/local/libexec/e850-wlan-boot.py);echo OBS=free:$(df -Pm /|tail -1|awk '{print $4}');echo OBS=trace:$(cat /sys/kernel/tracing/events/thermal/thermal_temperature/enable 2>/dev/null||echo na);echo OBS=done","set -eu; journalctl -b -k --no-pager -o short-monotonic|grep -iE 'thermal|LITTLE0|tmu.*temp'|grep -viE 'trip|Temperature:|zone.*registered'|tail -12|sed -E 's/[^a-zA-Z0-9_.:=-]/_/g;s/^/OBS=/';echo OBS=done"]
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
print(rc,res['steps'],*[r for r in res['details'] if not r.startswith('usb:')],sep='\n')
import base64
raw=base64.b64decode(''.join(r[4:] for r in res['details'] if r.startswith('usb:')),validate=True)
assert hashlib.sha256(raw).hexdigest()=='f2894a640915da733551b45fa6f51b241a88d9b3a56e24be86e3a7bbd2c7ca16'
assert json.loads(raw)['role']['state']=='a_host'
with (p.parent/'e850-usb-f364a46ae03d/host.json').open('xb') as f:f.write(raw)
print('HOST',len(raw))
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 기존 교체 경로와 원본 백업

WSL Ubuntu · SHA256 `8519c0a5fd254fbd60d60cee8949cbe9fd31359cb9952ecd8f5e950b84a954fe`

```bash
python3 -I - pair apply <<'PY'
import runpy,hashlib,json,re,tempfile,subprocess,secrets,sys,os
from pathlib import Path
os.umask(0o077)
d=Path.home()/'.local/share/e850-evidence'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(f,h):
 b=(d/f).read_bytes()
 assert sha(b)==h
 return json.loads(b)
boot='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
prior=get('e850-platform-obs-752c4c9a95c2.json','e936bf434644f60534183f8d01fd466e7cb1e361943cbea01260cad632458857')
assert prior['rc']==0 and 'undo:644_1_0_14252' in prior['details']
m=runpy.run_path('tools/functional-acceptance/e850-wifi-boot-fault.py')
helper,preflight,port=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')['load']()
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
compile(updated,'worker','exec')
s=m['REPAIR_TARGET']
def once(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
once('before-apm-','before-thermal-')
once(" m,begin=current_kernel(ns)", """ unit=Path('/etc/systemd/system/e850-wifi.service')
 need(digest(unit.read_bytes())=='764c3a412469036d13263a964e660d22107f3089abcf2056fdd2192e5433364c','wifi unit')
 need(digest(Path(str(unit)+'.d/20-verified-init.conf').read_bytes())=='73d6e2fe50d00d5d2f58aa5286bb1f10f1aad28d28e341e5999e05e8631a0f5c','drop-in')
 need(str(p) in out('systemctl','show','-p','ExecStart','--value',unit.name) and s.st_nlink==1,'entrypoint')
 log=out('journalctl','-b','-u','e850-wifi','-o','cat','--no-pager')
 need([v for v in log.splitlines() if v.startswith('WLAN_BOOT_STOP')]==['WLAN_BOOT_STOP thermal state LITTLE0'],'failure cause')
 need(os.statvfs(p.parent).f_bavail*os.statvfs(p.parent).f_frsize>128*1024*1024,'storage space')
 path=Path('/run/e850-usb-f364a46ae03d/worker.py')
 raw=path.read_bytes()
 need(digest(raw)=='2709f2ae89eb51251d64aa1e1e6f4949ea671841099cda99deb17e89a6e7ad12','monitor')
 h={'__name__':'preflight'}
 exec(compile(raw,str(path),'exec'),h)
 m=h['KernelMonitor']()
 h['lan_cursor'](m)
 h['linked']()
 h['initial']()
 need(h['read'](h['UDC'])=='configured' and ns['root_healthy'](),'usb or storage')
 need(out('systemctl','is-active','e850-access')=='active','access')
 begin=0""")
once(" print(f'WLAN_KMSG_AVAILABLE={begin}:{m.last}:{m.review_count}')", " print(f'WLAN_VERIFIED_END={m.last}')")
once(" m.close()\n iface=", " m.drain()\n iface=")
once(" replace_worker(p,old,candidate,token)", """ need(state=='UP' and link.startswith('Connected to '),'WLAN connection changed')
 need(out('systemctl','is-active','wpa_supplicant@wlan0.service')=='active','supplicant')
 ns['temperature']()
 m.drain()
 need(ns['root_healthy']() and all(int(out('cat',str(z)))<=44000 for z in Path('/sys/class/thermal').glob('thermal_zone*/temp')),'pre-write conditions')
 m.drain()
 replace_worker(p,old,candidate,token)
 m.drain()
 m.close()
 need(ns['root_healthy']() and digest(p.read_bytes())==NEW and digest(p.with_name(p.name+'.before-thermal-'+token).read_bytes())==OLD,'storage after update')""")
assert 'systemctl reboot' not in s and 'insmod' not in s
g=m['repair_plan'].__globals__
g.update(ORIGINAL_SHA=sha(old),CORRECTED_SHA=sha(updated),REPAIR_TARGET=s)
token=secrets.token_hex(6)
lines,marks=m['repair_plan'](boot,token,updated)
for line in lines:subprocess.run(['bash','-n','-c',line],check=True)
print('PLAN',len(lines),max(map(len,lines)),sha(s.encode()))
ns={'__name__':'mock'}
exec(compile(s,'repair','exec'),ns)
from unittest.mock import patch
for fail in [False,True]:
 with tempfile.TemporaryDirectory() as folder:
  p=Path(folder)/'worker.py';p.write_bytes(old)
  if fail:
   with patch.dict(ns,{'sync_directory':lambda d:(_ for _ in ()).throw(OSError())}):
    try:ns['replace_worker'](p,old,updated,token)
    except OSError:pass
    else:raise RuntimeError('failure skipped')
   assert p.read_bytes()==old
  else:
   ns['replace_worker'](p,old,updated,token)
   assert p.read_bytes()==updated and p.with_name(p.name+'.before-thermal-'+token).read_bytes()==old
print('atomic backup and failure mock ok')
fields=m['REPAIR_FIELDS']+r'|WLAN_VERIFIED_END=[0-9]+|WLAN_THERMAL phase=manual zone=(?:LITTLE0|LITTLE1|G3D) milli_c=-?[0-9]+ mode=[a-z]+'
if sys.argv[1:] == ['pair','dry']:
 def fake(transport,pt,tok,post):
  assert post and tok==token and fields in transport.QUERY and '$timeout=30000' in transport.QUERY
  assert helper.commands()==(lines,marks)
  assert re.fullmatch(fields,'WLAN_REPAIR=HOLD thermal state LITTLE0') and not re.fullmatch(fields,'WLAN_REPAIR=UPDATED extra')
  print('transport binding OK')
 helper.invoke=fake
 m['invoke'](helper,preflight,port,lines,marks,fields,token,final_ms=30000)
 sys.exit()
assert sys.argv[1:]==['pair','apply']
rc,out,count=m['invoke'](helper,preflight,port,lines,marks,fields,token,final_ms=30000)
result=preflight.parse(rc,out,count)
result['repair']=[row for row in out.decode('ascii',errors='replace').splitlines() if re.fullmatch(fields,row)]
result.update(restart='NOT_RUN',before=sha(old),candidate=sha(updated))
dest=d/('e850-wlan-worker-'+token+'.json')
with dest.open('x') as f:json.dump(result,f,sort_keys=True)
print(dest.name,sha(dest.read_bytes()),rc,result['steps'],result['repair'])
assert rc==0 and result['repair'].count('WLAN_REPAIR=UPDATED')==1 and result['steps']==[(i,0) for i in range(count)]

PY
```

## 설치 원본 대조

### 서비스와 원본 확인

WSL Ubuntu · SHA256 `d7f8bbc456b3bafe16aeb787f1c1b39aab27b9b87ad4ee0d002d6073d7dbfac4`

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
extra=["set -eu; for t in 24b25780a70d 3768a1692ab1 426038198e05 998bbea16f4e be5b98f4562f; do d=/run/e850-usb-$t;echo OBS=err:$t:$(tail -1 \"$d/error\"|tr -c 'a-zA-Z0-9._:' _):$(grep -c '^ROLE_WRITE ' \"$d.status\"||true);done;echo OBS=bytes:$(stat -c %s /run/e850-platform-startup.kmsg);echo OBS=jobs:$(systemctl list-jobs --no-pager --no-legend|wc -l);echo OBS=who:$(who|awk '{print $2}'|tr '\\n' ,);echo OBS=done","set -eu;for p in /usr/local/libexec/e850-wlan-boot.py{,.before-thermal-6ce75c188649};do echo OBS=worker:$(stat -c %s \"$p\"):$(sha256sum \"$p\"|cut -c1-64);done;echo OBS=tx:$(cat /sys/class/net/wlan0/statistics/tx_errors):$(cat /sys/class/net/wlan0/queues/tx-*/tx_timeout|sort -u|tr '\\n' ,);echo OBS=deferred:$(wc -l </sys/kernel/debug/devices_deferred);echo OBS=mod:$(wc -l </proc/modules);echo OBS=done"]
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

### 현재 부팅에 한정한 정상 재부팅과 RAM DT 적용

WSL Ubuntu · SHA256 `4b06827cc33665cef2a0da50d09fd48795c06174e2238f466829893ae66de6fa`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import sys,runpy,inspect,re
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import json,hashlib,os,types,contextlib,base64
private=Path.home()/'.local/share/e850-evidence'
live=private/'e850-itmon-boot-36d83e31d5'
sha=ns['sha'];need=ns['need'];checked=ns['checked']
boot=json.loads(checked(live/'restored-boot.json','1d283fd0d8e0f2c17101ae687575476f33b9c8b2257539a6b978e2d499e2a75f',484))['boot']
status=json.loads(checked(private/'e850-tmu-status-ddf4e1fce615.json','7a032629aca1be0ba873658a6f4e56d0b19dfedd42afc52fed13e60df9f9b808',16384))
need(sha(boot.encode())==status['boot_sha256'] and 'HDHASH='+hdsha in status['details'],'installed ports')
need(checked(live/'after-boot1-env.bin',sha(env),131072)==env and promote.env_check(env,saved,new)==[(0,5),(65536,4)],'slots')
ns['verify_port_startup'](live,'d181a8fbd7b206a71148a50e19898c931a9d2a075e664ee31d9e853cb64eb7f9')
prior_boot=boot
live=private/'e850-lan-boot-072dc99768'
boot=json.loads(checked(live/'restored-boot.json','0eda0abc8b23b82a91abc0ed022cee7260b1979762c41f4ca83f45ba0563f415',484))['boot']
assert sha(boot.encode())=='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
src=ns['lan_guard'](f,ctx,boot,hdsha,thermal=True)
ps=f.reboot_code(ctl,m,a,default,saved,expected,boot)
need(ps.count('systemctl reboot'+chr(96)+'r')==1 and len(base64.b64encode(ps.encode('utf-16-le')))<24000 and not any(x in ps for x in ['saveenv','poweroff','--force']),'reboot scope')
print('GUARD',len(src),sha(src),flush=True)
oldsrc=ns['lan_guard'](f,ctx,prior_boot,hdsha)
print('PRIOR',sha(oldsrc),flush=True)
for line in src.decode().splitlines():
 if line.startswith(('def read','def ident','def check_failed','    def drain','def state','    def __init__')):print(line[:125])
import io,ast,time
s=src.decode()
u={'__name__':'preboot_usb'}
worker=checked(private/'e850-usb-f364a46ae03d/worker.py','2709f2ae89eb51251d64aa1e1e6f4949ea671841099cda99deb17e89a6e7ad12',65536)
exec(worker,u)
g=dict(usb=u,re=re,need=need,time=time,BOOT=boot,LAST=1996,hashlib=hashlib)
g.update({n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(s).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ['FAULT','BENIGN']})
for n in ast.parse(s).body:
 if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ['Monitor','lan_idle']:
  exec(ast.get_source_segment(s,n),g)
def reject(call):
 try:call()
 except (RuntimeError,ValueError,BrokenPipeError):return
 raise AssertionError('accepted mismatch')
def drain(data):
 def rd(*args):
  if not data:raise BlockingIOError()
  v=data.pop(0)
  if v==b'':raise BrokenPipeError()
  return v
 g['os']=types.SimpleNamespace(read=rd)
 g['read']=lambda p:boot if p.endswith('boot_id') else '12288'
 obj=g['Monitor'].__new__(g['Monitor'])
 obj.fd=-1;obj.out=io.BytesIO();obj.last=2346;obj.total=158520
 obj.drain()
 assert obj.last==2347
drain([b"3,2347,99,-;hub 2-0:1.0: config failed, hub doesn't have any ports! (err -19)\n"])
for v in (b'',b'3,2348,99,-;gap\n',b'6,2347,99,-;I/O error\n',b'3,2347,99,-;SError\n',b'0,2347,99,-;unknown\n'):
 reject(lambda:drain([v]))
names=set(re.findall(r'(?m)^\| \x60(\w+)\x60 \| \d+ \| Live',Path('docs/archive/20261215-modules_KO.md').read_text()))|{'debug_snapshot_debug_kinfo'}
assert len(names)==77 and sha(''.join(n+' Live\n' for n in sorted(names)).encode())=='a7f8b8d9cc3721d0f0c21e527270902cb3891d8792306757fe58fd599be835d4'
def mod_test(active):
 g['read']=lambda p:'\n'.join(n+' 12 0 - Live' for n in active)
 g['usb']={'live':lambda n:n in active,'initial':lambda:(_ for _ in ()).throw(RuntimeError('modules exact'))}
 try:g['lan_idle']()
 except RuntimeError as err:
  if 'modules exact' in str(err):return
  raise
mod_test(names|{'xhci_exynos'})
reject(lambda:mod_test(names));reject(lambda:mod_test(names|{'wrong'}));reject(lambda:mod_test((names-{'ems'})|{'xhci_exynos','extra'}))
reject(lambda:ns['lan_guard'](f,ctx,'other',hdsha,thermal=True))
print('LAN_GUARD_FIXTURES_PASS',flush=True)
g['usb']=u
reject(lambda:drain([b'3,2347,99,-;host controller not responding\n']))
print('ENDPOINT_NEGATIVE_PASS')
assert sha(src)=='ebfd5af0027c956e18723b3fe7d11624ae14a550e9eb00fdd067f86d5071e6bb'
assert sha(oldsrc)=='09d0ecc6085420902bb6fc89cc2d48a66f545630a69b6cb9d4d6787b918af178'
assert b'WLAN predecessor' not in src and b'ae18863c08ab5258ca82a6e94f43a6fe15aa69054e0137fb4f2d6212427747a0' in src
history=json.loads(checked(private/'e850-platform-obs-1c324cced365.json','daccecc7423445c184a97acab4124df67679df59b53cd321134111d12e03e057',16384))['details']
err={}
for line in history:
 if line.startswith('err:'):
  _,key,text,count=line.split(':',1)[0],line.split(':')[1],line.split(':',2)[2].rsplit(':',1)[0],line.rsplit(':',1)[1]
  assert count=='0'
  err[key]=text
assert len(err)==5
def failed_case(extra='',bad=False,role=False,wifi=False):
 def run(*args,**kwargs):return types.SimpleNamespace(returncode=1,stdout='degraded')
 def output(args,**kwargs):
  if args[0]=='journalctl':return 'WLAN_BOOT_STOP thermal state '+('LITTLE1' if wifi else 'LITTLE0')
  if args[1]=='is-active':return 'active'
  return 'e850-wifi.service\n'+''.join('e850-usb-'+k+'.service\n' for k in err)+extra
 def rd(path):
  if str(path).endswith('.status'):return 'ROLE_WRITE' if role else 'USB_READY'
  key=path.parent.name[-12:]
  t=err[key]
  if bad:return 'unrelated'
  if t=='BrokenPipeError:__Errno_32__Broken_pipe_':return 'BrokenPipeError: [Errno 32] Broken pipe'
  return t.replace(':_',': ')[:-1]
 x=dict(subprocess=types.SimpleNamespace(run=run,check_output=output),need=need,P=Path,read=rd,usb={'linked':lambda:None},ident=lambda p:[0,'f6aa814ab77e36d6d5f744e0b1a7924a6877a2cabd2133ce9075fab0f0aa3a4f'])
 exec(ns['LAN_THERMAL_CHECK'],x)
 x['check_failed']()
failed_case()
for kw in [dict(extra='other.service'),dict(bad=True),dict(role=True),dict(wifi=True)]:reject(lambda:failed_case(**kw))
print('FAILURE_SCOPE_PASS')
for node in ast.parse(s).body:
 if isinstance(node,ast.FunctionDef) and node.name in ['temps','wait_thermal']:
  exec(ast.get_source_segment(s,node),g)
def heat(v,fault=False):
 from unittest.mock import patch
 tick=[0.]
 def sleep(t):tick[0]+=t
 def temps():
  temp=v[min(len(v)-1,int(tick[0]*2))]
  need(5000<=temp<55000 and temp!=10000,'sensor')
  return dict(G3D=42000,LITTLE0=temp,LITTLE1=41000)
 g.update(state=lambda:None,read=lambda p:'1' if fault else '0',temps=temps)
 with patch.object(time,'monotonic',lambda:tick[0]),patch.object(time,'sleep',sleep),contextlib.redirect_stdout(io.StringIO()):
  g['wait_thermal'](types.SimpleNamespace(drain=lambda:None))
 return tick[0]
assert heat([46000]*12+[44000])==6
for t in [45000,55000,10000]:reject(lambda:heat([t]))
reject(lambda:heat([41000],True))
print('THERMAL_GATE_TEST_PASS')
result=private/('e850-lan-thermal-'+os.urandom(5).hex())
result.mkdir(mode=0o700)
print('PRIVATE',result.name,flush=True)
console=sys.stdout
with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
 a.LOG=log;a.host_guard();ctl.uart_guard(a,as_root=True)
 need(f.native(m,a,d,expected)==boot,'boot changed')
 ctl.samples(m,a,d);ctl.faults(m,a,d)
 q=lambda c,t=45:m.query(a,c,t)
 out=ins.run_code(e,q,r15,'/run/'+result.name+'-preboot',src,timeout=150)
 ins.assert_rc(out,'OV_SAVED_PREBOOT_GUARD_PASS')
 need(all(out.splitlines().count(s)==1 for s in ['OV_SAVED_PREBOOT_GUARD_PASS','ITMON_OBSERVED 1 1 1 1','ENV_BACKUP 131072 '+sha(env)]) and len(re.findall(r'(?m)^THERMAL_CURSOR \d+\s*$',out))==1,'guard evidence')
 ctl.uart_guard(a,as_root=True)
 print('PREBOOT_PASS',file=console,flush=True)
 adapter=types.SimpleNamespace(configure_loaded=lambda *args:ns['i2c_loaded'](*args,pair='ports',lan_supply=True))
 with f.serial(a) as fd:f.trial_boot(m,a,b,ctl,d,default,saved,new,resume,adapter,integration,plan,expected,boot,fd)
 fresh=f.native(m,a,d,expected,boot)
 f.jwrite(result/'restored-boot.json',{'boot':fresh,'args':expected})
 print('LAN_NATIVE',sha(fresh.encode()),file=console,flush=True)
PY
```

## 유휴 온도와 기동 검사 분리

### 검증 함수 호출 대조

WSL Ubuntu · SHA256 `6f17d85b92cafcf0ccef9e206da5002a2e9483edcdff686fa42d2adc668fd497`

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
extra=["python3 -I -c 'exec(\"import ast,pathlib,hashlib\\ns=pathlib.Path(\\\"/run/e850-lan-thermal-e89266aeb3-preboot/resume-run.py\\\").read_bytes()\\nassert hashlib.sha256(s).hexdigest()==\\\"ebfd5af0027c956e18723b3fe7d11624ae14a550e9eb00fdd067f86d5071e6bb\\\"\\nfor n in ast.parse(s).body:\\n if isinstance(n,ast.FunctionDef) and n.name in (\\\"state\\\",\\\"temps\\\"):\\n  for item in n.body:print(\\\"OBS=fn\\\",n.name,item.lineno,*(ast.unparse(x.func) for x in ast.walk(item) if isinstance(x,ast.Call)),sep=\\\":\\\")\")'"]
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

### 상태 검사와 유휴 표본 분리 후 한 번만 실행

WSL Ubuntu · SHA256 `1b051e36d93d657185f6524b693252bfc09dddc6178b82f005882787c7524c8b`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import sys,runpy,inspect,re
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import json,hashlib,os,types,contextlib,base64
private=Path.home()/'.local/share/e850-evidence'
live=private/'e850-itmon-boot-36d83e31d5'
sha=ns['sha'];need=ns['need'];checked=ns['checked']
boot=json.loads(checked(live/'restored-boot.json','1d283fd0d8e0f2c17101ae687575476f33b9c8b2257539a6b978e2d499e2a75f',484))['boot']
status=json.loads(checked(private/'e850-tmu-status-ddf4e1fce615.json','7a032629aca1be0ba873658a6f4e56d0b19dfedd42afc52fed13e60df9f9b808',16384))
need(sha(boot.encode())==status['boot_sha256'] and 'HDHASH='+hdsha in status['details'],'installed ports')
need(checked(live/'after-boot1-env.bin',sha(env),131072)==env and promote.env_check(env,saved,new)==[(0,5),(65536,4)],'slots')
ns['verify_port_startup'](live,'d181a8fbd7b206a71148a50e19898c931a9d2a075e664ee31d9e853cb64eb7f9')
prior_boot=boot
live=private/'e850-lan-boot-072dc99768'
boot=json.loads(checked(live/'restored-boot.json','0eda0abc8b23b82a91abc0ed022cee7260b1979762c41f4ca83f45ba0563f415',484))['boot']
assert sha(boot.encode())=='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0'
src=ns['lan_guard'](f,ctx,boot,hdsha,thermal=True)
ps=f.reboot_code(ctl,m,a,default,saved,expected,boot)
need(ps.count('systemctl reboot'+chr(96)+'r')==1 and len(base64.b64encode(ps.encode('utf-16-le')))<24000 and not any(x in ps for x in ['saveenv','poweroff','--force']),'reboot scope')
print('GUARD',len(src),sha(src),flush=True)
oldsrc=ns['lan_guard'](f,ctx,prior_boot,hdsha)
print('PRIOR',sha(oldsrc),flush=True)
for line in src.decode().splitlines():
 if line.startswith(('def read','def ident','def check_failed','    def drain','def state','    def __init__')):print(line[:125])
import io,ast,time
s=src.decode()
u={'__name__':'preboot_usb'}
worker=checked(private/'e850-usb-f364a46ae03d/worker.py','2709f2ae89eb51251d64aa1e1e6f4949ea671841099cda99deb17e89a6e7ad12',65536)
exec(worker,u)
g=dict(usb=u,re=re,need=need,time=time,BOOT=boot,LAST=1996,hashlib=hashlib)
g.update({n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(s).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ['FAULT','BENIGN']})
for n in ast.parse(s).body:
 if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ['Monitor','lan_idle']:
  exec(ast.get_source_segment(s,n),g)
def reject(call):
 try:call()
 except (RuntimeError,ValueError,BrokenPipeError):return
 raise AssertionError('accepted mismatch')
def drain(data):
 def rd(*args):
  if not data:raise BlockingIOError()
  v=data.pop(0)
  if v==b'':raise BrokenPipeError()
  return v
 g['os']=types.SimpleNamespace(read=rd)
 g['read']=lambda p:boot if p.endswith('boot_id') else '12288'
 obj=g['Monitor'].__new__(g['Monitor'])
 obj.fd=-1;obj.out=io.BytesIO();obj.last=2346;obj.total=158520
 obj.drain()
 assert obj.last==2347
drain([b"3,2347,99,-;hub 2-0:1.0: config failed, hub doesn't have any ports! (err -19)\n"])
for v in (b'',b'3,2348,99,-;gap\n',b'6,2347,99,-;I/O error\n',b'3,2347,99,-;SError\n',b'0,2347,99,-;unknown\n'):
 reject(lambda:drain([v]))
names=set(re.findall(r'(?m)^\| \x60(\w+)\x60 \| \d+ \| Live',Path('docs/archive/20261215-modules_KO.md').read_text()))|{'debug_snapshot_debug_kinfo'}
assert len(names)==77 and sha(''.join(n+' Live\n' for n in sorted(names)).encode())=='a7f8b8d9cc3721d0f0c21e527270902cb3891d8792306757fe58fd599be835d4'
def mod_test(active):
 g['read']=lambda p:'\n'.join(n+' 12 0 - Live' for n in active)
 g['usb']={'live':lambda n:n in active,'initial':lambda:(_ for _ in ()).throw(RuntimeError('modules exact'))}
 try:g['lan_idle']()
 except RuntimeError as err:
  if 'modules exact' in str(err):return
  raise
mod_test(names|{'xhci_exynos'})
reject(lambda:mod_test(names));reject(lambda:mod_test(names|{'wrong'}));reject(lambda:mod_test((names-{'ems'})|{'xhci_exynos','extra'}))
reject(lambda:ns['lan_guard'](f,ctx,'other',hdsha,thermal=True))
print('LAN_GUARD_FIXTURES_PASS',flush=True)
g['usb']=u
reject(lambda:drain([b'3,2347,99,-;host controller not responding\n']))
print('ENDPOINT_NEGATIVE_PASS')
assert sha(src)=='7434540ec711c37935121958af34b1f3eabbf73caae181f87aece33e7561dd46'
assert s.count("print('LAN_FINAL'")==1
assert 'state()' not in s.split('def wait_thermal(mon):')[1].split('    while True:')[1].split("print('PAIR_TEMPERATURE'")[0]
assert 'idle_for_reboot();mon.drain()' in s and "v<=44000" in s
assert sha(oldsrc)=='09d0ecc6085420902bb6fc89cc2d48a66f545630a69b6cb9d4d6787b918af178'
assert b'WLAN predecessor' not in src and b'ae18863c08ab5258ca82a6e94f43a6fe15aa69054e0137fb4f2d6212427747a0' in src
history=json.loads(checked(private/'e850-platform-obs-1c324cced365.json','daccecc7423445c184a97acab4124df67679df59b53cd321134111d12e03e057',16384))['details']
err={}
for line in history:
 if line.startswith('err:'):
  _,key,text,count=line.split(':',1)[0],line.split(':')[1],line.split(':',2)[2].rsplit(':',1)[0],line.rsplit(':',1)[1]
  assert count=='0'
  err[key]=text
assert len(err)==5
def failed_case(extra='',bad=False,role=False,wifi=False):
 def run(*args,**kwargs):return types.SimpleNamespace(returncode=1,stdout='degraded')
 def output(args,**kwargs):
  if args[0]=='journalctl':return 'WLAN_BOOT_STOP thermal state '+('LITTLE1' if wifi else 'LITTLE0')
  if args[1]=='is-active':return 'active'
  return 'e850-wifi.service\n'+''.join('e850-usb-'+k+'.service\n' for k in err)+extra
 def rd(path):
  if str(path).endswith('.status'):return 'ROLE_WRITE' if role else 'USB_READY'
  key=path.parent.name[-12:]
  t=err[key]
  if bad:return 'unrelated'
  if t=='BrokenPipeError:__Errno_32__Broken_pipe_':return 'BrokenPipeError: [Errno 32] Broken pipe'
  return t.replace(':_',': ')[:-1]
 x=dict(subprocess=types.SimpleNamespace(run=run,check_output=output),need=need,P=Path,read=rd,usb={'linked':lambda:None},ident=lambda p:[0,'f6aa814ab77e36d6d5f744e0b1a7924a6877a2cabd2133ce9075fab0f0aa3a4f'])
 exec(ns['LAN_THERMAL_CHECK'],x)
 x['check_failed']()
failed_case()
for kw in [dict(extra='other.service'),dict(bad=True),dict(role=True),dict(wifi=True)]:reject(lambda:failed_case(**kw))
print('FAILURE_SCOPE_PASS')
for node in ast.parse(s).body:
 if isinstance(node,ast.FunctionDef) and node.name in ['temps','wait_thermal']:
  exec(ast.get_source_segment(s,node),g)
def heat(v,fault=False):
 from unittest.mock import patch
 tick=[0.]
 def sleep(t):tick[0]+=t
 def temps():
  temp=v[min(len(v)-1,int(tick[0]*2))]
  need(5000<=temp<55000 and temp!=10000,'sensor')
  return dict(G3D=42000,LITTLE0=temp,LITTLE1=41000)
 calls=[]
 g.update(state=lambda:calls.append(tick[0]),read=lambda p:'1' if fault else '0',temps=temps)
 with patch.object(time,'monotonic',lambda:tick[0]),patch.object(time,'sleep',sleep),contextlib.redirect_stdout(io.StringIO()):
  g['wait_thermal'](types.SimpleNamespace(drain=lambda:None))
 assert calls==[0.]
 return tick[0]
assert heat([46000]*12+[44000])==6
for t in [45000,55000,10000]:reject(lambda:heat([t]))
reject(lambda:heat([41000],True))
print('THERMAL_GATE_TEST_PASS')
result=private/('e850-lan-thermal-'+os.urandom(5).hex())
result.mkdir(mode=0o700)
print('PRIVATE',result.name,flush=True)
console=sys.stdout
with (result/'session.log').open('xb') as log,(result/'progress.log').open('x') as progress,contextlib.redirect_stdout(progress):
 a.LOG=log;a.host_guard();ctl.uart_guard(a,as_root=True)
 need(f.native(m,a,d,expected)==boot,'boot changed')
 ctl.samples(m,a,d);ctl.faults(m,a,d)
 q=lambda c,t=45:m.query(a,c,t)
 out=ins.run_code(e,q,r15,'/run/'+result.name+'-preboot',src,timeout=150)
 ins.assert_rc(out,'OV_SAVED_PREBOOT_GUARD_PASS')
 need(all(out.splitlines().count(s)==1 for s in ['OV_SAVED_PREBOOT_GUARD_PASS','ITMON_OBSERVED 1 1 1 1','ENV_BACKUP 131072 '+sha(env)]) and len(re.findall(r'(?m)^THERMAL_CURSOR \d+\s*$',out))==1,'guard evidence')
 ctl.uart_guard(a,as_root=True)
 print('PREBOOT_PASS',file=console,flush=True)
 adapter=types.SimpleNamespace(configure_loaded=lambda *args:ns['i2c_loaded'](*args,pair='ports',lan_supply=True))
 with f.serial(a) as fd:f.trial_boot(m,a,b,ctl,d,default,saved,new,resume,adapter,integration,plan,expected,boot,fd)
 fresh=f.native(m,a,d,expected,boot)
 f.jwrite(result/'restored-boot.json',{'boot':fresh,'args':expected})
 print('LAN_NATIVE',sha(fresh.encode()),file=console,flush=True)
PY
```

## 새 부팅의 유선 PC와 보드 원격 연결

### 초기 조회

WSL Ubuntu · SHA256 `3764280e81a0c96eb7fe898ae3d582f538915881ef5b711cba5fe8e58ec07444`

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
echo LOG=boot_$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)
echo LOG=wifi_$(systemctl is-active e850-wifi)
echo LOG=access_$(systemctl is-active e850-access)
echo LOG=xfce_$(pgrep -cx xfce4-panel || true)
echo LOG=vnc_$(pgrep -cx Xtigervnc || true)
echo LOG=desktop_$(pgrep -cx xfdesktop || true)
echo LOG=gui_socket_$(ss -Htn state established | grep -c ':15990 ' || true)
echo LOG=auth_file_$(test -r "/run/e850-desktop-$(id -un)/Xauthority" && echo present || echo absent)
echo LOG=control_$(id -u | awk '{print ($1>=1000?"user":"invalid")}')
echo COMPLETE=yes
'''
target=target.replace(')" = ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0',')" != ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')
assert '!= ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0' in target
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
"LOG=pc_viewer_"+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"LOG=pc_link_"+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
parse=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command','$ErrorActionPreference="Stop";[void][scriptblock]::Create([Console]::In.ReadToEnd());"PARSED"'],input=script.encode(),capture_output=True,timeout=10)
assert parse.returncode==0 and not parse.stderr and parse.stdout.strip()==b'PARSED'
assert 'xfce4-panel' in target and '15990' in target and 'e850-access' in target
print('PS_PARSE_PASS')
if sys.argv[2]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[1:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-wlan-gui-',suffix='.txt',delete=False) as log:
  log.write(p.stdout)
  print(Path(log.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

### 온라인 후 조회

WSL Ubuntu · SHA256 `234071495292989feeae39c9e115fbddd0458b914d057cba9095f2f6b8dfeeb1`

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
echo LOG=boot_$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)
echo LOG=wifi_$(systemctl is-active e850-wifi)
echo LOG=access_$(systemctl is-active e850-access)
echo LOG=xfce_$(pgrep -cx xfce4-panel || true)
echo LOG=vnc_$(pgrep -cx Xtigervnc || true)
echo LOG=desktop_$(pgrep -cx xfdesktop || true)
echo LOG=gui_socket_$(ss -Htn state established | grep -c ':15990 ' || true)
echo LOG=auth_file_$(test -r "/run/e850-desktop-$(id -un)/Xauthority" && echo present || echo absent)
echo LOG=control_$(id -u | awk '{print ($1>=1000?"user":"invalid")}')
echo COMPLETE=yes
'''
target=target.replace(')" = ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0',')" != ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0')
assert '!= ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0' in target
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
"LOG=pc_viewer_"+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"LOG=pc_link_"+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
parse=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command','$ErrorActionPreference="Stop";[void][scriptblock]::Create([Console]::In.ReadToEnd());"PARSED"'],input=script.encode(),capture_output=True,timeout=10)
assert parse.returncode==0 and not parse.stderr and parse.stdout.strip()==b'PARSED'
assert 'xfce4-panel' in target and '15990' in target and 'e850-access' in target
print('PS_PARSE_PASS')
if sys.argv[2]=='live':
 p=subprocess.run(args,capture_output=True,timeout=32)
 print('reason',re.findall(rb'(?i)connection timed out|connection refused|no route|host key verification failed|REMOTE HOST IDENTIFICATION HAS CHANGED|permission denied|closed|could not resolve|timed out|Get-NetTCPConnection|The term|launcher|timeout|commandnotfound|tty|Exception|ssh.exe|ssh:|kex_exchange_identification|reset by peer|ssh_config|denied|Connection reset',p.stderr)[:10])
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[1:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-wlan-gui-',suffix='.txt',delete=False) as log:
  log.write(p.stdout)
  print(Path(log.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

### 뷰어 경로 대조

WSL Ubuntu · SHA256 `89e9d63129bd7a3359006597f14a0ec21fb0a6404779b52608b8a9934d27dde2`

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
echo LOG=role_$(systemctl is-active serial-getty@ttyGS0)
echo LOG=unit_$(systemctl show -p Result --value e850-wifi)
echo LOG=times_$(systemctl show -p ExecMainStartTimestampMonotonic --value e850-wifi)_$(systemctl show -p ExecMainExitTimestampMonotonic --value e850-wifi)
echo LOG=failed_$(systemctl list-units --failed --plain --no-legend --no-pager|wc -l)
echo LOG=tx_$(cat /sys/class/net/wlan0/statistics/tx_errors)
echo LOG=ipv4_$(ip -o -4 addr show dev wlan0 scope global dynamic|wc -l)
echo LOG=live_$(grep -c ' Live ' /proc/modules)
journalctl -b -u e850-wifi -o cat --no-pager 2>/dev/null|grep '^WLAN_THERMAL '|sed -E 's/[^a-zA-Z0-9_.:=-]/_/g;s/^/LOG=/'
echo LOG=wifi_$(systemctl is-active e850-wifi)
echo LOG=access_$(systemctl is-active e850-access)
echo LOG=xfce_$(pgrep -cx xfce4-panel || true)
echo LOG=vnc_$(pgrep -cx Xtigervnc || true)
echo LOG=desktop_$(pgrep -cx xfdesktop || true)
echo LOG=gui_socket_$(ss -Htn state established | grep -c ':15990 ' || true)
echo LOG=auth_file_$(test -r "/run/e850-desktop-$(id -un)/Xauthority" && echo present || echo absent)
echo LOG=control_$(id -u | awk '{print ($1>=1000?"user":"invalid")}')
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
"LOG=pc_viewer_"+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"LOG=pc_link_"+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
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
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[1:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-wlan-gui-',suffix='.txt',delete=False) as log:
  log.write(p.stdout)
  print(Path(log.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

### 보드 전용 Xfce 화면 보존

WSL Ubuntu · SHA256 `667f838dd4c742522c032383f5c19d07ca03af37b9a972454552a3ec07998281`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
def shot():
 poll=cmd.split('for app in')[0]+"""for app in xfdesktop xfce4-panel; do test "$(pgrep -xu "$(id -u)" "$app"|wc -l)" = 1;done
exec python3 -I -
"""
 r=subprocess.run(ssh(poll),input=capture.encode(),capture_output=True,timeout=16)
 print('SHOT',r.returncode,len(r.stdout),len(r.stderr))
 if r.returncode==0 and r.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
  d=Path.home()/'.local/share/e850-evidence'
  with tempfile.NamedTemporaryFile(dir=d,prefix='e850-wlan-xfce-',suffix='.png',delete=False) as f:
   f.write(r.stdout);print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest(),flush=True)
 else:raise RuntimeError('desktop image absent')
if sys.argv[2]=='dry':
 print(len(cmd),len(src),len(capture));sys.exit()

shot()
PY
```

### 인증된 실행기로 연결

WSL Ubuntu에서 호출한 Windows PowerShell

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$p=Join-Path $d Open-E850.ps1
if((Get-FileHash $p).Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){ throw "launcher" }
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
```

## COM12 재등장 조건에서만 허용한 조회

### Windows에서 정상 포트를 확인하지 못해 실행하지 않은 본문

WSL Ubuntu · SHA256 `97dad682b90e1b3cd41aa383d6de610f00656cc621af77e3df954e13a59efad0`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='c62b11715e9af08c9e59943fb38267adb3b3d7542df8eda7cead3833a4537f86'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' || exit 23; '
extra=["set -eu; for u in e850-platform e850-hdmi-init e850-wifi wpa_supplicant@wlan0 systemd-networkd e850-remote-dns e850-tailscaled e850-access; do echo OBS=unit:$u:$(systemctl is-active \"$u\"):$(systemctl show --value -p Result \"$u\"):$(systemctl show --value -p ExecMainStartTimestampMonotonic \"$u\");done;echo OBS=failed:$(systemctl list-units --failed --no-pager --no-legend|wc -l);echo OBS=boot:$(cut -d. -f1 /proc/uptime);echo OBS=temps:$(cat /sys/class/thermal/thermal_zone*/temp|tr '\\n' ,)","set -eu; journalctl -b -u e850-wifi -o cat --no-pager|grep -E '^WLAN_(THERMAL|DRIVER_READY|BOOT_STOP|KMSG|MMC_)'|sed -E 's/[^a-zA-Z0-9_.:=-]/_/g;s/^/OBS=/'; echo OBS=install:$(sha256sum /usr/local/libexec/e850-wlan-boot.py|cut -c1-64);echo OBS=ext4:$(cat /sys/fs/ext4/mmcblk0p24/errors_count);echo OBS=live:$(grep -c ' Live ' /proc/modules);echo OBS=kmsg:$(stat -c %s /run/e850-platform-startup.kmsg):$(sha256sum /run/e850-platform-startup.kmsg|cut -c1-64);echo OBS=done","set -eu;echo OBS=wlan:$(cat /sys/class/net/wlan0/carrier):$(cat /sys/class/net/wlan0/operstate):$(ip -o -4 addr show dev wlan0 scope global dynamic|wc -l);echo OBS=tx:$(cat /sys/class/net/wlan0/statistics/tx_errors):$(cat /sys/class/net/wlan0/queues/tx-*/tx_timeout|sort -u|tr '\\n' ,);echo OBS=eap:$(journalctl -b -u wpa_supplicant@wlan0 -o cat --no-pager|grep -c EAP-SUCCESS); for r in /sys/class/regulator/regulator.*;do if test \"$(cat \"$r/name\")\" = vdd_lan;then echo OBS=lan:$(cat \"$r/state\"):$(cat \"$r/microvolts\"):$(cat \"$r/num_users\");fi;done;echo OBS=done"]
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

직전 PowerShell에서 VID_1D6B&PID_0104, COM12, Status OK 일치가 1개이며 SerialPort.GetPortNames()에 COM12가 있어야만 위 명령을 호출한다. 실제 ACM_NOT_READY 반환 4로 이 본문에는 진입하지 않았다. SSH에서 확인한 단계별 상태는 [EP0 기록](20261216-acm-ep0_KO.md)에 이어진다.

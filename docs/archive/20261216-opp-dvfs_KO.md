# CPU 동작점 수정과 카메라 DVFS 표의 일회 시험 입력

## 구성과 한계

기본 부팅과 .next-itmon을 바꾸지 않는다. 3606a96 [ACME 수정](20261216-cpu-rail_KO.md), [ITMON과 카메라 DVFS 표 결합](20261215-itmon-activation_KO.md), [압축 시험](20261215-itmon-fit_KO.md)을 연결한다. 기존 U-Boot의 DTB 0x27684, initramfs 0x2a2f38 크기 검사를 유지한다. 5.10.157 r3 CONFIG_OF_OVERLAY는 비활성이고 기존 e850_fdt에 fdt apply가 없다.

전체 DTB를 보존하고 최종 정적 시험본에서만 /__symbols__에 있는 pinctrl, abox 경로의 레이블 중 sensor 접두사를 제외한 160개를 제거했다. 관련 노드, 모든 phandle 참조, 셀과 메모리 예약, ITMON, ACME, but_zones, 카메라 센서 및 테이블은 그대로다. 빠진 레이블에 의존하는 외부 오버레이에는 원본을 사용해야 한다. 1037개 노드의 모든 속성을 허용 목록과 대조했다. table0은 desc 포함 237개 속성이다. 이 시험은 ISP 처리나 실제 QoS 발행을 증명하지 않는다.

initramfs의 130개 항목에서 exynos_acme.ko와 sha256.txt만 내용과 필요 크기를 변경했다. CPIO 이름·권한·링크·소유권과 나머지 파일 데이터를 대조했다. 두 JSON의 CRC32·SHA256도 함께 바꿨다. 후보 20개 중 변경 6개다. 기존 보드의 전용 입력이며 새 보드 설치 명령이 아니다.

### WSL Ubuntu 별도 작업 폴더에서 조립

```python
from pathlib import Path as P
import hashlib,runpy,subprocess,struct,tempfile,zlib,gzip,json,os,shutil
os.umask(0o077)
c=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
parse=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')['parse_fdt']
cpio=runpy.run_path('tools/boot-stabilization/e850-preserve-boot-core.py')['cpio_entries']
def sha(b):return hashlib.sha256(b).hexdigest()
def crc(b):return '%08x'%zlib.crc32(b)
def require(v):
 if not v:raise ValueError('layout')
base=P('/tmp/e850-itmon-pair-7bnqyoow/candidate')
before=c['itmon_pair_files'](base,'candidate')
full=c['checked'](P('/tmp/e850-camera-itmon-fynf0s6b/ov5647-itmon-dvfs.dtb'),'0c0a7933052cd9a9c9c08c77a504653c95294a6bd5134665568f9fff7ba3ec8a',169975)
work=P(tempfile.mkdtemp(prefix='e850-opp-dvfs-',dir='/tmp'))
print(work)
h,res,nodes,_=parse(full)
sym='/__symbols__'
doc=P('docs/archive/20261215-itmon-fit_KO.md').read_text()
exec(doc[doc.index('def packdt('):doc.index("dt=get('itmon-only.dtb')")].replace("size<total","size>0"))
remove=[k for k,v in nodes[sym].items() if v.startswith((b'/pinctrl@',b'/abox@')) and not k.startswith('sensor')]
assert {'but_zones','is_sensor1','exynos_is','hsi2c_2','is_sensor_ov5647'}<=set(nodes[sym])-set(remove)
stage=work/'intermediate.dtb';stage.write_bytes(full)
subprocess.run(['fdtput','-d',stage,sym]+remove,check=True)
reduced=stage.read_bytes()
print('removed labels',len(remove),'total',len(reduced),'struct end',parse(reduced)[0][3])
padded=packdt(reduced,200000)
hh=parse(padded)[0]
print('required',hh[3]+hh[8],'budget',161412)

dt=packdt(reduced,161412)
h2,res2,n2,_=parse(dt)
expect=dict(nodes)
expect[sym]={k:v for k,v in nodes[sym].items() if k not in remove}
assert res2==res and h2[5:8]==h[5:8] and n2==expect and list(n2)==list(nodes)
assert len(n2['/exynos_is@14440000/is_dvfs/table0'])==237
assert 'samsung,exynos3830-static-itmon' in n2['/ITMON@0']
def checkdt(b):
 return subprocess.run(['dtc','-I','dtb','-O','dts','-s','-'],input=b,capture_output=True,check=True)
one=checkdt(reduced);two=checkdt(dt)
assert (one.stdout,one.stderr)==(two.stdout,two.stderr)
print('dtb',len(n2),len(dt),crc(dt),sha(dt),len(two.stderr.splitlines()))
old=(base/'trial-initramfs.cpio.gz').read_bytes()
rows,files=cpio(old)
raw=gzip.decompress(old)
assert sha(raw)=='72a45a54d78925916ed8a6535a609ff833549de68b53f35d221bdaaeacb8aca4'
prefix='e850-r3-core/modules/'
name=prefix+'exynos_acme.ko';sums=prefix+'sha256.txt'
original=files[name]
new=c['checked'](P('/tmp/e850-acme-cyAiBUTv/exynos_acme.ko'),'547942623b520cc461c19d301f191e0a732c08348c18adc9372d8fbcddb7c8ee',67832)
hashes=files[sums].replace(sha(original).encode(),sha(new).encode())
assert files[sums]==(base/'core/sha256.txt').read_bytes() and hashes!=files[sums]
assert raw.count(original)==raw.count(files[sums])==1
p=raw.index(original); header=raw.rindex(b'070701',0,p)
assert int(raw[header+54:header+62],16)==len(original) and raw[header+110:].startswith(name.encode()+b'\0')
assert len(original)%4==len(new)%4==0
r=raw[:header+54]+('%08X'%len(new)).encode()+raw[header+62:p]+new+raw[p+len(original):]
r=r.replace(files[sums],hashes)
r=r.ljust((len(r)+511)&~511,b'\0')
for level,mem in [(9,7),(9,8),(9,9),(9,6),(9,5)]:
 z=zlib.compressobj(level,zlib.DEFLATED,31,mem)
 data=z.compress(r)+z.flush()
 print('gzip',level,mem,len(data))
 if len(data)<=len(old):break
init=data.ljust(len(old),b'\0')
print('pad',verifygz(init,r,len(old)))
after,contents=cpio(init)
assert contents==dict(files,**{name:new,sums:hashes})
for row in rows:
 if row['path'] in (name,sums):
  b=contents[row['path']];row.update(bytes=len(b),sha256=sha(b))
assert rows==after
print('init',len(after),len(init),crc(init),sha(init))
changed={'ov5647.dtb':dt,'trial-initramfs.cpio.gz':init,'core/sha256.txt':hashes,'core/exynos_acme.ko':new}
for file in ('boot-identity.json','trial-boot-plan.json'):
 b=(base/file).read_bytes()
 for k in ('ov5647.dtb','trial-initramfs.cpio.gz'):
  x=(base/k).read_bytes()
  for frm,to in ((sha(x),sha(changed[k])),(crc(x),crc(changed[k]))):
   assert b.count(frm.encode())==1
   b=b.replace(frm.encode(),to.encode())
 json.loads(b)
 changed[file]=b
dst=work/'candidate'
shutil.copytree(base,dst)
for n,b in changed.items():(dst/n).write_bytes(b)
table={k:sha((dst/k).read_bytes()) for k in before}
assert {k for k in table if table[k]!=before[k]}==set(changed)
digest=sha(''.join(table[k]+'  ./'+k+'\n' for k in sorted(table)).encode())
for path in ('acme_trial','old_trial'):
 c['PAIR_HASH'][path]=digest
 c['PAIR_CRC'][path]=(crc(dt),crc(init)) if path=='acme_trial' else c['PAIR_CRC']['candidate']
assert c['itmon_pair_files'](dst,'acme_trial')==table
for d,role in [(dst,'old_trial'),(base,'acme_trial')]:
 try:c['itmon_pair_files'](d,role)
 except RuntimeError:continue
 raise AssertionError
print('pair',digest,len(table),'changed',sorted(changed))
```

## 일회 시험 검토와 복귀 조건

WSL Ubuntu의 e850-ov-functional-trial.py --review-opp는 현재 자료에서만 실행하는 오프라인 검토다. 실제 실행은 NOT RUN이다. --approved-opp-trial은 이 후보의 별도 승인, 현재 부팅과 동일한 증거, 독립 복구 연결, 냉각, 사용 중 작업과 보존할 임시 파일이 없는 상태에서만 사용한다. 검증 실패 시 현재 상태와 로그를 보존한다. 기존 실행 인자를 임의로 재사용하지 않는다.

1. 기존 20개 활성 파일, .next-itmon 20개 원본, 카메라 6개, 환경, ITMON, 온도와 유휴 상태를 검사한다. 바뀐 6개를 전송하고 /boot/e850-opp-test에 나머지 14개를 복사해서 독립적으로 검사한다. 기존 폴더가 있으면 재실행하지 않는다.
2. 정상 재부팅 후 별도 시험 경로에 한해서 UART에서 U-Boot의 메모리 로드·CRC·FDT를 검사하고 booti로 부팅한다. saveenv, 기본 경로 교환이나 복구본 교체는 없다. 초기에 CPU 전환이 실패하면 접속이 끊길 수 있다. 정상 복귀를 보장하지 않으며 강제 리셋하지 않는다.
3. 새 부팅의 서비스 아카이브와 환경을 확인한다. table0 값 237개, ITMON IRQ와 ACME를 확인하고 기존 제한 부하 측정 결과를 cpu.json으로 보존한다. 이 단계에서 카메라 센서나 ISP를 가동하지 않는다. DVFS 요청·영상은 별도 기능 검증이 필요하다.
4. 안전한 정상 경로에서만 기존 기본 부팅으로 재부팅하고 UART 수신, 다른 부팅 ID, 동일한 환경과 ITMON, 시험 표 부재를 확인한다. OPP_MEASURED_DEFAULT_RESTORED는 실측 자료 확보와 복귀 표시다. 통계·발열·설정 전압과 자동 GUI를 실제 자료로 판정한다.

이하 모의 검증에서 실제 전송·재부팅은 없다. 첫 재생은 이미 인계가 끝난 자료여서 중단됐다. 기존 미완료 인계 검사를 유지하고 오프라인 모드에는 완료된 두 파일의 신원을 추가로 검사했다.

### WSL Ubuntu 보관 UART 응답 재생과 검토

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import sys,runpy,inspect,re
ns=runpy.run_path(sys.argv[1])
f,ctx=ns['context']()
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
root=Path('/tmp/e850-itmon-pair-7bnqyoow')
folders={k:ns['itmon_pair_files'](root/k,k) for k in ('candidate','current')}
assert {k for k in folders['current'] if folders['current'][k]!=folders['candidate'][k]}=={'ov5647.dtb','trial-initramfs.cpio.gz','boot-identity.json','trial-boot-plan.json'}
def reject(call):
 try:call()
 except (RuntimeError,ValueError):return
 raise AssertionError('accepted mismatch')
for k in folders:
 reject(lambda:ns['itmon_pair_files'](root/k,'current' if k=='candidate' else 'candidate'))
p=Path.home()/'.local/share/e850-evidence/e850-itmon-boot-26b625d472/session.log'
raw=ns['checked'](p,'ac69f646847a424914c99af006d9b72b96c1a90a49d30e2105f0e2a51a63ed63',97216).decode(errors='replace').replace('\r','')
text=raw[raw.index('[HOST] U-Boot: ext4load'):raw.index('[HOST] ITMON_RAM_CRC_AND_FDT_PASS')]
entries=[s.split('\n',1) for s in text.split('[HOST] U-Boot: ')[1:]]
assert len(entries)>40
print(integration.configure_extended_args.__code__.co_names)
class Mock:
 read_env_value=staticmethod(a.read_env_value)
 check_crc=staticmethod(a.check_crc)
 verify_header=staticmethod(a.verify_header)
 note=staticmethod(lambda *args:None)
 def __init__(self,role,bad):
  self.role=role;self.index=0;self.bad=bad
 def command(self,fd,cmd,*args,**kwargs):
  i=self.index;self.index+=1
  old,resp=entries[i]
  if self.role and i in (2,3,4,5):
   j=int(i>=4)
   addr=(0x8c000000,0x8c300000)[j]
   n=(161412,2764600)[j]
   if i%2:
    assert cmd=='crc32 %x %x'%(addr,n)
    crc={'opp':('c4320052','14623381'),'candidate':('b94ad730','ca7e75b9'),'current':('2f08224f','1eb20199')}[self.role][j]
    if i==self.bad:crc='65522f5b' if not j else '00000000'
    return 'CRC32 for %x ... %x ==> %s\n'%(addr,addr+n-1,crc)
   assert cmd=='ext4load mmc 0:18 %x /boot/e850-opp-test/%s'%(addr,('ov5647.dtb','trial-initramfs.cpio.gz')[j])
   return '%d bytes read in 10 ms\n'%(n-(i==self.bad))
  if cmd!=old:
   m1=re.search(r'setenv (r[0-9a-f]{4})0 ',cmd) if i==6 else None
   if m1:self.token=m1.group(1)
   if hasattr(self,'token'):
    old=old.replace('r08da',self.token);resp=resp.replace('r08da',self.token)
  if cmd!=old:raise ValueError('command mismatch '+str(i)+' '+cmd[:16])
  return resp.split('[HOST]')[0] if i!=self.bad else ''
def run(role,bad=None):
 obj=Mock(role,bad)
 cmd=ns['i2c_loaded'](obj,None,resume,integration,plan,new,itmon=role is None,pair=role)
 assert obj.index==len(entries) and cmd=='booti 0x80000000 0x8c300000:'+('0x2a2f38' if role else '0x2a38cf')+' 0x8c000000'

for role in ['opp']:
 run(role)
 for bad in (0,1,2,3,4,5,len(entries)-2,len(entries)-1):
  reject(lambda:run(role,bad))
reject(lambda:ns['i2c_loaded'](None,None,resume,integration,plan,new,itmon=True,pair='current'))
print('PAIR_HOST_PASS',len(entries),'OPP REPLAY / 8 LOAD NEGATIVES + 3 MIXED')

sys.argv=['controller','--review-opp']
ns['main']()
PY
```

### WSL 사용자 임시 폴더 시험

```python
import runpy,types,tempfile,os,hashlib,shutil
from pathlib import Path as P
c=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
need=c['need']
def once(s,a,b):
 assert s.count(a)==1
 return s.replace(a,b)
def ident(b):return [len(b),hashlib.sha256(b).hexdigest()]
f=types.SimpleNamespace(once=once,ident=ident)
base=P('/tmp/e850-itmon-pair-7bnqyoow/candidate')
ORIG=c['itmon_pair_files'](base,'candidate')
seed=c['PAIR_STAGE'].split('def pair_write(mon):')[0]+'state();mon=Monitor()\ntry:\n    backup()\n    pair_check(mon)\nfinally:mon.close()\n'
src,blob,tmp,items=c['opp_stage'](f,seed,ORIG)
script=src.split('state();mon=Monitor()')[0]
assert script.count('==(0,0,')==2
script=script.replace('==(0,0,','==(os.getuid(),os.getgid(),').replace('s.st_uid==0','s.st_uid==os.getuid()').replace("dev=P('/').stat().st_dev","dev=old.stat().st_dev")
script=once(script,"tmp.parent==P('/dev/shm')","tmp.parent==root")
script=once(script,"any(x[1:3]==['/dev/shm','tmpfs'] for x in map(str.split,open('/proc/mounts')))","tmp.parent==root")
exec(script)
class Mon:
 def drain(self):pass
def pair_guard(mon):mon.drain()
with tempfile.TemporaryDirectory() as td:
 root=P(td)
 ACTIVE=root/'default'
 OPP=root/'new'
 TMP=root/'incoming'
 CAM=root/'camera'
 CAM.mkdir()
 shutil.copytree(base,ACTIVE)
 for p in [ACTIVE,*ACTIVE.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)
 def bad():
  try:pair_write(Mon())
  except RuntimeError as err:print('rejected',err)
  else:raise AssertionError
 TMP.write_bytes(blob[:-1]);TMP.chmod(0o600);bad()
 TMP.write_bytes(blob[:-1]+bytes([blob[-1]^1]));bad()
 TMP.write_bytes(blob);TMP.chmod(0o644);bad();TMP.chmod(0o600)
 pair_write(Mon());bad()
 assert c['itmon_pair_files'](OPP,'opp')==items and c['itmon_pair_files'](ACTIVE,'candidate')==ORIG
 assert not list(CAM.iterdir())
print('MOCK_STAGE_20_PASS',ident(blob))
```

### 정상 복귀와 반례 모의

```python
import runpy,tempfile,contextlib,types
from pathlib import Path as P
from unittest.mock import patch
c=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
fn=c['itmon_restore']
T=types.SimpleNamespace
for mode in ('ok','changed','wrong_irq','wrong_tree','bad_recovery'):
 calls=[]
 def uart(*a,**k):
  calls.append('uart')
  if mode=='bad_recovery':raise RuntimeError('no independent recovery')
 def native(*a):
  return ('changed' if mode=='changed' else 'trial') if len(a)==4 else 'restored'
 def collect(f,ctx,restored,fresh):
  (restored/'itmon.txt').write_text('ITMON_OBSERVED 1 1 1 '+('0' if mode=='wrong_irq' else '1')+'\n')
 def send(a,code,cold,expected,fd,**kw):
  assert code=='normal' and fd=='passive' and not kw
  calls.append('reboot')
 x=[None]*17;x[4]=T(uart_guard=uart);x[7]=T(query=lambda a,cmd,t:'DEFAULT_TABLE_ABSENT\n' if mode!='wrong_tree' else '')
 f=T(native=native,serial=lambda a:contextlib.nullcontext('passive'),reboot_code=lambda *a:'normal',jwrite=lambda p,b:None)
 with tempfile.TemporaryDirectory() as tmp,patch.dict(fn.__globals__,{'collect_restored':collect,'passive_restore':send}):
  try:fn(f,([None]*11,None,None,x,None,None,None),P(tmp),'old','trial',opp=True)
  except RuntimeError as e:assert mode!='ok';print(mode,e)
  else:assert mode=='ok'
  assert calls==(['uart'] if mode in ('bad_recovery','changed') else ['uart','reboot'])
print('PASS 5')
```

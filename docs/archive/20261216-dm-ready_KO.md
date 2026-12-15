# CPU 정책 생성과 DVFS Manager 호출 순서

## 원인과 수정

39a83af 일반 부팅의 보드 Linux에서 policy0·4의 schedutil 누적 전환은 각각 2224·170회다. 반면 최초 기동의 seq1087에서 domain0 부팅 요청, 1088에서 dm_scaler가 CPU 정책 참조 실패, 1089에서 policy4 초기화가 이어졌다. 실제 오류 줄에 도메인 번호는 없다. 아래 원인 가설은 변경 전후의 실제 로그와 동작으로 검증한다.

- Samsung 커널 3b6b9ca5103485746684be1921bc01c0c04c8420의 drivers/cpufreq/exynos-acme.c에서 init_domain → init_dm은 모든 도메인에 대해 cpufreq_register_driver보다 먼저 실행된다. drivers/soc/samsung/dm/exynos-dm.c의 register_exynos_dm_freq_scaler는 포인터를 저장한다. 실제 호출은 __DM_CALL에서 제약 도메인을 순회할 때 수행한다. 정책이 만들어지지 않은 CPU의 cpufreq_cpu_get은 실패할 수 있다.
- [동작점 보정](20261216-cpu-rail_KO.md) 위에 [학생 변경](../../tools/boot-stabilization/exynos-acme-policy-ready.patch)을 적용했다. 교수님 레퍼런스에서 이식한 변경은 없다. cpufreq.c의 cpufreq_online이 per_cpu 자료를 연결한 뒤 CPUFREQ_CREATE_POLICY를 통지한다. 제약 초기화가 끝난 도메인은 이 통지에서 콜백을 등록한다. 등록 자체가 실패하면 오류를 기록하고 기존 냉각과 QoS 초기화를 계속한다. dm_scaler의 실패 검출, 주파수 제한, 부팅 QoS, 온도 보호와 로그는 유지한다.
- 의존성 비교를 원문 순서로 한 최초 빌드 명령은 비교에서 종료됐다. exynos_thermal의 열거 순서만 달라졌다. 아래 조립 단계에서 이름·vermagic·의존성 8개·심벌 CRC 110개, 실제 deps.txt와 대조한다. core.sh는 exynos_thermal 다음에 exynos_dm, exynos_acme 순으로 적재한다. 130개 CPIO 항목의 나머지 내용과 권한을 보존한다. 전송 대상은 20개 중 5개다.
- WSL 임시 경로와 이전 증거는 실험 이력에만 사용한다. 새 부팅 경로는 /boot/e850-dm-test다. 기존 기본 부팅과 두 복구 경로는 교환하지 않는다. 정상 복귀 시 기존 기본 부팅에도 table0이 있으므로 해당 경로를 확인한다. 실제 시험은 CPU 드라이버 변경으로 다시 측정해야 한다. 현재 회로에서 직접 전압을 잰 것은 아니다.

### WSL Ubuntu 모듈 빌드 이력 및 최초 비교 중단

```bash
set -euo pipefail
root=$PWD
base=$HOME/soc-project/linux510-out-base/r3-regdb-6eyv3jp4
src=$base/vendor-src
o=$base/build
p=$root/tools/boot-stabilization/exynos-acme-resolve.patch
p2=$root/tools/boot-stabilization/exynos-acme-policy-ready.patch
echo "9af87c47f1c2e0f0db560d649cb561e6be60a2110d30c61d42ba3268eac002b3  $p2
2b151aa2998ee874ddf3871c017e632d0f48c91c47c4b214290559da4f7b2ae9  $src/drivers/cpufreq/exynos-acme.h
9114b594ce9ae29de66cf27d8f2c87f9c07e728ed08083f6dc20c08f184636dd  $src/drivers/cpufreq/cpufreq.c
243a5898cb998b2dce8c35a15cfb31afade27330943dc75bfc2f34d2e28ae3cd  $src/drivers/soc/samsung/dm/exynos-dm.c" | sha256sum -c -
export PATH="$HOME/soc-project/toolchains/clang-r450784e/bin:$PATH"
umask 077
work=$(mktemp -d /tmp/e850-dm-ready-XXXXXXXX)
echo "$work"
test "$(git -C "$src" rev-parse HEAD)" = 3b6b9ca5103485746684be1921bc01c0c04c8420
echo "7273ba4436de8c5da8176253f0e2fb55c1eb3c7cfb1b9c4f3879dca0fa4d0abc  $src/drivers/cpufreq/exynos-acme.c
ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777  $o/.config
cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6  $o/Module.symvers" | sha256sum -c -
old=/tmp/e850-itmon-pair-7bnqyoow/candidate/core/exynos_acme.ko
llvm-strip --strip-debug -o - "$o/drivers/cpufreq/exynos-acme.ko" |cmp - "$old"
new=$work/drivers/cpufreq
out=$work/build
mkdir -p "$new" "$out/arch/arm64"
cp -a "$o"/{.config,Module.symvers,include,scripts,Makefile} "$out/"
cp -a "$o/arch/arm64/include" "$out/arch/arm64/"
cp "$src"/drivers/cpufreq/exynos-acme.{c,h} "$new/"
printf '%s\n' 'obj-m += exynos-acme.o' >"$new/Makefile"
(cd "$work";git apply --unidiff-zero --check "$p";git apply --unidiff-zero "$p";test "$(grep -c 'static unsigned int exynos_cpufreq_resolve_freq(' "$new/exynos-acme.c")" = 1)
cmp "$new/exynos-acme.c" /tmp/e850-acme-cyAiBUTv/drivers/cpufreq/exynos-acme.c
(cd "$work";git apply --unidiff-zero --check "$p2";git apply --unidiff-zero "$p2")
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$work/build.log" 2>&1 || { tail -15 "$work/build.log"|cut -c1-190;exit 1; }
grep -Ei 'WARN|error' "$work/build.log" || true
ko=$work/exynos_acme.ko
llvm-strip --strip-debug -o "$ko" "$new/exynos-acme.ko"
for name in vermagic depends name;do test "$(modinfo -F "$name" "$ko")" = "$(modinfo -F "$name" "$old")";done
modprobe --dump-modversions "$old"|sort > "$work/old.abi"
modprobe --dump-modversions "$ko"|sort > "$work/new.abi"
diff -u "$work/old.abi" "$work/new.abi"|head -20
wc -l "$work/new.abi"
sha256sum "$p" "$ko" "$new/exynos-acme.c"
llvm-nm "$ko" |grep exynos_cpufreq_resolve_freq
```

### 실제 notifier 함수의 모의 호출

```bash
set -eu
cd /tmp/e850-dm-ready-gC1lnxOa
python3 -I - <<'PY'
from pathlib import Path as P
s=P("drivers/cpufreq/exynos-acme.c").read_text()
notif=s[s.index("static int exynos_cpufreq_policy_notifier("):]
notif=notif[:notif.index("\n}")+2]
assert s.count('register_exynos_dm_freq_scaler(')==1 and s.count('domain->dm_ready = true;')==1
assert s.index('register_exynos_dm_constraint_table(')<s.index('domain->dm_ready = true;')<s.index('init_fail:',s.index('domain->dm_ready = true;'))
assert 'failed get cpufreq policy' in s
P('notify.c').write_text("""
#include <assert.h>
#define IS_ENABLED(x) 1
#define NOTIFY_OK 0
#define NOTIFY_BAD 2
#define CPUFREQ_CREATE_POLICY 42
#define pr_err(...) err++
#define pr_info(...) err++
struct notifier_block;
struct cpufreq_policy {int cpu;};
struct exynos_cpufreq_domain {int dm_type,dm_ready,id,dn;} dom[2]={{0,1},{1,1}};
int err,rc,cool[2],qos[2],published[2],registered[2],dm_scaler;
struct exynos_cpufreq_domain *find_domain(int i){return i>1 ? 0 : dom+i;}
int register_exynos_dm_freq_scaler(int i,int cb){assert(published[i]); registered[i]++;return rc;}
void exynos_cpufreq_cooling_register(int dn,struct cpufreq_policy *p){cool[p->cpu]++;}
int init_freq_qos(struct exynos_cpufreq_domain *d,struct cpufreq_policy *p){
 assert(cool[p->cpu] && (registered[p->cpu] || !d->dm_ready));
 for(int i=0;i<2;i++)assert(!registered[i] || published[i]);
 qos[p->cpu]++;return 0;
}
"""+notif+"""
int main(void){
 struct cpufreq_policy p={2};
 assert(exynos_cpufreq_policy_notifier(0,42,&p)==2);
 p.cpu=0;
 assert(!exynos_cpufreq_policy_notifier(0,41,&p) && !registered[0]);
 for(int i=0;i<2;i++){
  published[i]=1; p.cpu=i;
  assert(!exynos_cpufreq_policy_notifier(0,42,&p) && registered[i]==1 && qos[i]==1 && !err);
  if(!i)assert(!registered[1]);
 }
 dom[1].dm_ready=0;
 assert(!exynos_cpufreq_policy_notifier(0,42,&p) && registered[1]==1 && qos[1]==2);
 dom[1].dm_ready=1;rc=-19;
 assert(!exynos_cpufreq_policy_notifier(0,42,&p) && err==1 && cool[1]==3 && qos[1]==3);
}
""")
PY
cc -Wall -Werror -fsanitize=undefined -o notify notify.c
./notify
echo POLICY_ORDER_MOCK_PASS
```

### WSL Ubuntu ABI 대조 및 시험 구성 조립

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
base=P('/tmp/e850-opp-dvfs-gfz3teqo/candidate')
before=c['itmon_pair_files'](base,'opp')
work=P('/tmp/e850-dm-ready-gC1lnxOa')
dt=(base/'ov5647.dtb').read_bytes()
doc=P('docs/archive/20261215-itmon-fit_KO.md').read_text()
exec(doc[doc.index('def packdt('):doc.index("dt=get('itmon-only.dtb')")].replace("size<total","size>0"))
old=(base/'trial-initramfs.cpio.gz').read_bytes()
rows,files=cpio(old)
raw=gzip.decompress(old)
assert sha(raw)=='39afb7c6500db0ca3a6c08034b0ede6269fd6b7c8cab22724039a9cbaf58ea40'
prefix='e850-r3-core/modules/'
name=prefix+'exynos_acme.ko';sums=prefix+'sha256.txt'
original=files[name]
new=c['checked'](work/'exynos_acme.ko','2f385908bc7b6e2cf450ba2387bb512769b62eac8446c26e21e209f31e7db6f6',67968)
def info(f,k):
 return subprocess.check_output(['modinfo','-F',k,str(f)],text=True).strip()
def deps(f):
 return sorted(n.replace('-','_') for n in info(f,'depends').split(','))
ko=work/'exynos_acme.ko'; prior=base/'core/exynos_acme.ko'
assert all(info(ko,k)==info(prior,k) for k in ['name','vermagic'])
assert deps(ko)==deps(prior)
def abi(f):
 return sorted(subprocess.check_output(['modprobe','--dump-modversions',str(f)]).splitlines())
assert abi(ko)==abi(prior) and len(abi(ko))==110
dep=files[prefix+'deps.txt'].decode().splitlines()
line,=[l for l in dep if l.startswith('exynos_acme ')]
assert sorted(line.split()[1:])==deps(ko)
print('deps',deps(ko),len(abi(ko)))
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
changed={'trial-initramfs.cpio.gz':init,'core/sha256.txt':hashes,'core/exynos_acme.ko':new}
for file in ('boot-identity.json','trial-boot-plan.json'):
 b=(base/file).read_bytes()
 for k in ('trial-initramfs.cpio.gz',):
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

blob=b''.join(changed[k] for k in sorted(changed))
print('blob',len(blob),sha(blob))
```

### 파일 및 복귀 모의시험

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
base=P('/tmp/e850-opp-dvfs-gfz3teqo/candidate')
ORIG=c['itmon_pair_files'](base,'opp')
seed=c['PAIR_STAGE'].split('def pair_write(mon):')[0]+'state();mon=Monitor()\ntry:\n    backup()\n    pair_check(mon)\nfinally:mon.close()\n'
src,blob,tmp,items=c['opp_stage'](f,seed,ORIG,dm=True)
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
 assert c['itmon_pair_files'](OPP,'dm')==items and c['itmon_pair_files'](ACTIVE,'opp')==ORIG
 assert not list(CAM.iterdir())
print('MOCK_STAGE_20_PASS',ident(blob))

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
 x=[None]*17;x[4]=T(uart_guard=uart);x[7]=T(query=lambda a,cmd,t:'RETURN_TABLE_PRESENT\n' if mode!='wrong_tree' else '')
 f=T(native=native,serial=lambda a:contextlib.nullcontext('passive'),reboot_code=lambda *a:'normal',jwrite=lambda p,b:None)
 with tempfile.TemporaryDirectory() as tmp,patch.dict(fn.__globals__,{'collect_restored':collect,'passive_restore':send}):
  try:fn(f,([None]*11,None,None,x,None,None,None),P(tmp),'old','trial',opp=True,dm=True)
  except RuntimeError as e:assert mode!='ok';print(mode,e)
  else:assert mode=='ok'
  assert calls==(['uart'] if mode in ('bad_recovery','changed') else ['uart','reboot'])
print('PASS 5')
```

### WSL Ubuntu 기존 UART 재생과 오프라인 검토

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
    crc={'dm':('c4320052','927ddc1f'),'candidate':('b94ad730','ca7e75b9'),'current':('2f08224f','1eb20199')}[self.role][j]
    if i==self.bad:crc='65522f5b' if not j else '00000000'
    return 'CRC32 for %x ... %x ==> %s\n'%(addr,addr+n-1,crc)
   assert cmd=='ext4load mmc 0:18 %x /boot/e850-dm-test/%s'%(addr,('ov5647.dtb','trial-initramfs.cpio.gz')[j])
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

for role in ['dm']:
 run(role)
 for bad in (0,1,2,3,4,5,len(entries)-2,len(entries)-1):
  reject(lambda:run(role,bad))
reject(lambda:ns['i2c_loaded'](None,None,resume,integration,plan,new,itmon=True,pair='current'))
print('PAIR_HOST_PASS',len(entries),'DM REPLAY / 8 LOAD NEGATIVES + 3 MIXED')

sys.argv=['controller','--review-dm']
ns['main']()
PY
```

### 이 보드 한정 일회 시험

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --trial-dm
```

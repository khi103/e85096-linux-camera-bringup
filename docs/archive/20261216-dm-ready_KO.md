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

## 실제 부팅 시험과 후속 변경

befa0c0의 실행 결과다. e850-itmon-boot-54a9b733af에서 UART의 ITMON_PEER_CRC_AND_FDT_PASS dm 확인. 기동 로그 seq1077에서 policy0, 1087에서 domain0의 부팅 요청, 1088에서 policy4를 초기화했다. 직전 세 부팅의 dm_scaler 정책 참조 실패 1회가 0회로 바뀌었다. cpu.json 13666 B 3f25a61cf49e54eff4f66c3abcd41284bee1c334c4202b376db3669ff2a5b362. 157개 표본. CPU0 1449→1805, CPU4 157→310, 정책별 12개 동작점 체류 증가, 각 부하에서 표 밖 관측 0개. 전압 선택값 범위 637500–1125000 µV, 최고 43/42/39°C, 냉각 상태 0. 인위적인 과열 시험은 하지 않았다. restored-service.zip 41391 B 0a002ee45b1ad663d36e9a282898058406882e190aca71f64a2fd3369952cb37. 시작 kmsg 161295 B 68ab1adb89f4c0da998876a7388ad003c53094a8482bf98f8920225dc3ca8c72.

### 잔여 원인

- seq1038·1058의 cannot find cpufreq domain by cpu는 별개다. init_domain → init_dm → exynos_cpufreq_get → find_domain 순서에서 아직 list_add_tail이 실행되지 않았다. 이때 0을 DM 초기 governor_freq와 cur_freq에 전달할 수 있다. [학생 수정](../../tools/boot-stabilization/exynos-acme-domain-init.patch)은 온라인 CPU에서 이미 전달된 domain으로 같은 get_freq를 직접 호출한다. 오프라인 초기값과 전압·주파수 제한은 유지한다.
- seq1078·1091의 전력 계수 조회 실패는 남는다. cpu_cooling.c는 DTM_PWR_Coeff 조회 실패 시 각 CPU 노드의 dynamic-power-coefficient를 사용한다. 이 보드에서는 해당 속성이 /power-data/cpu 아래에만 있고 CPU 노드에는 없다. 따라서 전력 모델 없는 cpufreq_cooling_ops와 주파수 상한 QoS 경로다. exynos_tmu_v2.c의 exynos_build_static_power_table은 LITTLE0·LITTLE1이라는 이름을 지원하지 않아 125를 복사하면 냉각 장치 등록도 실패할 수 있다. 계수 임의 지정이나 오류 출력 제거는 하지 않는다. 실제 온도·주파수 제한 기능과 전력 모델 지원을 구분한다.
- 기동 로그에서 14400000과 14420000의 is_sensor_parse_dt가 id가 없어 -22를 반환했다. OV 전용 프로필에서 기존 disable_ports의 센서1·phandle·CPU 맵 검사 후 포트 0·2에만 disabled를 추가한다. DT 끝의 0 패딩 48 B를 사용한다. 기존 상태에서 실제로 사용 중인 포트나 다른 프로필에 일괄 적용하지 않는다.
- 표에 없는 I²C 77개와 INT·CAM·MIF 각 18개, ois_sensor_index는 원본과 기능 경로를 구분한다. is-dvfs.c의 I²C 값은 is_itf_i2c_lock을 호출할 조건이다. 임의 값으로 채우지 않는다. /is_sensor_ov5647@36/setfile_name은 setfile_ov5647.bin이다. [WinLink 보드 사양](https://www.96boards.org/product/e850-96b/)은 Bayer 입력 지원을 명시한다. [공식 지원 경로](https://www.96boards.org/documentation/consumer/e850-96b/support/)와 BSP 공급처에 확인할 대상은 Exynos 850 PABLO v8.20.0용 OV5647 모드별 튜닝 파일, DDK·RTA 버전 조합, 이용 조건이다. 공개 공급 여부가 확인되지 않았다. 외부 문의는 발송하지 않았다.
- WSL 첫 빌드는 modules.order 시계 경고가 발생했다. 분리된 경로의 두 번째 빌드는 경고가 없었다. 서로 다른 두 모듈을 ELF로 분석해 .note.gnu.build-id의 20 B 외에 모든 바이트가 같음을 확인했다. 두 번째 파일만 사용한다. 이력의 cmp는 두 전체 파일이 달라 실패했으며 아래 조립 단계에서 차이를 확인한다.

### 복귀 증거

DM_MEASURED_DEFAULT_RESTORED. e850-itmon-boot-0327557fce 복귀, restored-service.zip 41364 B 9e4f7095664c6e59e335e2a7905338bb533874ededfb3d285e22dfbdb0f254f6. 전체 세션 dff0052c8187a35b000e084d493e9a728d26bf9389a0db614cd248c9467e1ab5. 두 환경 원본과 ITMON 일치. 전용 뷰어 3회 제한 후 Windows에 남은 6시간 이상 된 프로젝트 조회용 자식 1개를 확인했다. 아래에서 사용한 일시적인 PID를 재사용하지 않는다.

### WSL Ubuntu 별도 경로 두 번째 빌드 및 첫 파일과 비교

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
work=$(mktemp -d /tmp/e850-dm-ports-XXXXXXXX)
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
p3=$root/tools/boot-stabilization/exynos-acme-domain-init.patch
echo "3dc75f26366c49795cb2288aab86b1c7676def77b049f53a90ff77c9fe77c223  $p3" | sha256sum -c -
cmp "$new/exynos-acme.c" /tmp/e850-dm-ready-gC1lnxOa/drivers/cpufreq/exynos-acme.c
(cd "$work";git apply --unidiff-zero --check "$p3";git apply --unidiff-zero "$p3")
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- CROSS_COMPILE_ARM32=arm-linux-gnueabi- TARGET_SOC=s5e3830 KCFLAGS=-D__ANDROID_COMMON_KERNEL__ M="$new" -j2 modules > "$work/build.log" 2>&1 || { tail -15 "$work/build.log"|cut -c1-190;exit 1; }
grep -Ei 'WARN|error' "$work/build.log" || true
ko=$work/exynos_acme.ko
llvm-strip --strip-debug -o "$ko" "$new/exynos-acme.ko"
for path in "$old" "$ko";do modinfo -F depends "$path"|tr ',' '\n' |sort > "$work/$(sha256sum "$path"|cut -c1-16).deps";done
cmp "$work/$(sha256sum "$old"|cut -c1-16).deps" "$work/$(sha256sum "$ko"|cut -c1-16).deps"
for name in vermagic name;do test "$(modinfo -F "$name" "$ko")" = "$(modinfo -F "$name" "$old")";done
modprobe --dump-modversions "$old"|sort > "$work/old.abi"
modprobe --dump-modversions "$ko"|sort > "$work/new.abi"
diff -u "$work/old.abi" "$work/new.abi"|head -20
wc -l "$work/new.abi"
sha256sum "$p" "$ko" "$new/exynos-acme.c"
llvm-nm "$ko" |grep exynos_cpufreq_resolve_freq
stat -c '%s' "$ko"
cmp "$ko" /tmp/e850-dm-ports-unQQyrYd/exynos_acme.ko
! grep -Ei 'warning:|error:' "$work/build.log"
```

### OV 포트와 도메인 변경 조립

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
work=P('/tmp/e850-dm-ports-IL0qxi05')
from elftools.elf.elffile import ELFFile
import io
other=P('/tmp/e850-dm-ports-unQQyrYd/exynos_acme.ko').read_bytes()
real=(work/'exynos_acme.ko').read_bytes()
assert 'warning:' not in (work/'build.log').read_text().lower()
note=ELFFile(io.BytesIO(real)).get_section_by_name('.note.gnu.build-id')
offset=note['sh_offset']+note['sh_size']-20
assert other[:offset]==real[:offset] and other[offset+20:]==real[offset+20:]
print("build-id only",offset)
r=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')
active=(base/'ov5647.dtb').read_bytes()
staged=r['disable_ports'](active,219)
assert len(staged)==len(active)+48 and staged[-48:]==bytes(48)
dt=staged[:4]+struct.pack('>I',len(active))+staged[8:-48]
h,res,nodes,_=parse(dt)
assert parse(staged)[1:3]==(res,nodes) and h[3]+h[8]<=len(dt)==161412
assert len(nodes['/exynos_is@14440000/is_dvfs/table0'])==237
print('dt',len(dt),crc(dt),sha(dt))
doc=P('docs/archive/20261215-itmon-fit_KO.md').read_text()
exec(doc[doc.index('def packdt('):doc.index("dt=get('itmon-only.dtb')")].replace("size<total","size>0"))
old=(base/'trial-initramfs.cpio.gz').read_bytes()
rows,files=cpio(old)
raw=gzip.decompress(old)
assert sha(raw)=='39afb7c6500db0ca3a6c08034b0ede6269fd6b7c8cab22724039a9cbaf58ea40'
prefix='e850-r3-core/modules/'
name=prefix+'exynos_acme.ko';sums=prefix+'sha256.txt'
original=files[name]
new=c['checked'](work/'exynos_acme.ko','b4e6430ca4f21d8c44f2d966e20eb3b80e5bb4405d5cc4a5283d2cbc99a25f44',67696)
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

blob=b''.join(changed[k] for k in sorted(changed))
print('blob',len(blob),sha(blob))
```

### Windows PowerShell 전용 실행기 잔여 자식 식별

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89"){ throw "launcher"}

$path="$d\Open-E850.ps1"
$lnk=Join-Path ([Environment]::GetFolderPath("Desktop")) "E850 Linux.lnk"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"|Where-Object {$_.ProcessId -ne $PID -and $_.CommandLine -match ' -File .*Open-E850.ps1"?$'}|ForEach-Object{
$pp=$_.ProcessId
Get-CimInstance Win32_Process -Filter "ParentProcessId=$pp"|ForEach-Object{
$p=Get-Process -Id $_.ProcessId -ErrorAction SilentlyContinue
if($_.Name -eq "ssh.exe"){
"ownConfig="+$_.CommandLine.Contains("$d\ssh_config")+" alias="+[bool]($_.CommandLine -match '\be850\b')+" password-fetch="+$_.CommandLine.Contains("vncpasswd")+" terminal="+$_.CommandLine.Contains("startx")+" noTty="+$_.CommandLine.Contains("-T")+" executable="+($_.ExecutablePath -eq "$env:WINDIR\System32\OpenSSH\ssh.exe")+" charCount="+$_.CommandLine.Length
Get-NetTCPConnection -OwningProcess $_.ProcessId -ErrorAction SilentlyContinue|ForEach-Object{"SSHState="+$_.State}
}
"Child="+$_.Name+" age="+[int]((Get-Date)-$_.CreationDate).TotalSeconds+" sameViewer="+($_.ExecutablePath -eq "$d\vncviewer.exe")+" ssh="+$_.CommandLine.Contains("127.0.0.1:15990")+" established="+@(Get-NetTCPConnection -OwningProcess $_.ProcessId -State Established -ErrorAction SilentlyContinue).Count+" frame="+[bool]$p.MainWindowHandle+" responding="+$p.Responding
}
"Matched ID="+$_.ProcessId+" exactArgs="+$_.CommandLine.EndsWith($s.Arguments)+" path="+$_.CommandLine.Contains($path)+" age="+[int]((Get-Date)-$_.CreationDate).TotalSeconds+" length="+$_.CommandLine.Length+" child="+@(Get-CimInstance Win32_Process -Filter "ParentProcessId=$($_.ProcessId)").Count
}
"Viewer="+@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"Listener="+[bool](Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue)
Get-ChildItem -LiteralPath $d -Filter "connection-*.log" |Sort-Object LastWriteTime -Descending|Select-Object -First 3|ForEach-Object{
"Log="+$_.Name.SubString(0,16)+" State="+[bool]((Get-Content -LiteralPath $_.FullName|Select-Object -Last 1) -match "stopLine=|viewer=closed")
}
```

### 확인한 Windows 전용 자식만 정리한 이력

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89"){ throw "launcher"}

$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && test `$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -d' ' -f1) = d526d317dfdb2f1fe93b1a365a777a77dfebd26552426ee245108fe82c7eda70 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89"){throw "launcher"}
$lnk=Join-Path ([Environment]::GetFolderPath("Desktop")) "E850 Linux.lnk"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if($s.TargetPath -ne "$PSHOME\powershell.exe" -or $s.Arguments -ne ("-NoProfile -NonInteractive -WindowStyle Hidden -File "+[char]34+$path+[char]34)){throw "shortcut"}
if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){"ExistingListener";exit 0}
if(@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count){"ExistingViewer";exit 0}
$parent=Get-CimInstance Win32_Process -Filter "ProcessId=28156"
if($parent -and $parent.Name -eq "powershell.exe" -and $parent.CommandLine.EndsWith($s.Arguments) -and ((Get-Date)-$parent.CreationDate).TotalHours -gt 5){
 $orphans=@(Get-CimInstance Win32_Process -Filter "ParentProcessId=28156" |Where-Object {$_.Name -eq "ssh.exe" -and $_.ExecutablePath -eq "$env:WINDIR\System32\OpenSSH\ssh.exe" -and $_.CommandLine.Contains("$d\ssh_config") -and $_.CommandLine.Contains("-T") -and $_.CommandLine.Contains(" e850 ") -and $_.CommandLine.Contains("base64 -w0 /run/e850-desktop-") -and $_.CommandLine.Contains("/vncpasswd") -and $_.CommandLine.Length -eq 152 -and ((Get-Date)-$_.CreationDate).TotalHours -gt 5})
 if($orphans.Count -ne 1){throw "unmatched child"}
 $child=Get-Process -Id $orphans[0].ProcessId
 $parentProc=Get-Process -Id $parent.ProcessId
 $states=@(Get-NetTCPConnection -OwningProcess $child.Id)
 if($states.Count -ne 1 -or $states[0].State -ne "Bound" -or $child.HasExited -or $parentProc.HasExited -or [math]::Abs(($child.StartTime-$orphans[0].CreationDate).TotalSeconds) -gt 1){throw "socket or identity"}
 $child.Kill()
 if(!$child.WaitForExit(4000) -or !$parentProc.WaitForExit(14000)){throw "old viewer helper pending"}
 "BOUND_HELPER_GONE"
}
if(@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"|Where-Object {$_.ProcessId -ne $PID -and $_.CommandLine -match ' -File .*Open-E850.ps1"?$'}).Count){throw "existing supervisor"}
Start-Process -FilePath $lnk
Start-Sleep 10
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
```

## 포트 통합 시험 준비와 Windows 조회 시간 제한

복귀한 부팅에서 e850-tmu-status-d4c619e6dcca.json c16be29c1cf3ea36bc79f65c27962cb2cc42638fbc7830f856248ecbdaa7271d. 26개 단계와 실제 서비스 확인. 이전 조회 코드에서 비공개 부팅 식별자의 단방향 해시만 d526d317…로 교체했다. HDMI 123, 모듈 77, 저장 오류 0, 초기 MMC 지연 1회. 현재 일반 부팅의 초기 ACME 참조 오류 1회도 예상과 일치한다. 이 검증본은 /boot/e850-ports-test만 새로 만든다. /boot/e850-dm-test는 이전 DM 시험본이다.

Windows 시험에서는 __B64__ 부분에 같은 커밋의 tools/desktop/Open-E850.ps1 원본을 Base64로 넣었다. 암호나 보드의 설정 파일은 포함하지 않는다. PC에 설치한 이전 실행기 해시와 ACL을 확인한다. 원격 조회가 종료 코드나 형식 오류로 실패하면 재인증하지 않는다. 이전 108행 실패의 구체적인 연결 원인은 당시 로그만으로 확정할 수 없다.

### WSL Ubuntu 임시 폴더 및 복귀 대역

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
src,blob,tmp,items=c['opp_stage'](f,seed,ORIG,dm='ports')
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
 assert c['itmon_pair_files'](OPP,'ports')==items and c['itmon_pair_files'](ACTIVE,'opp')==ORIG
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
  try:fn(f,([None]*11,None,None,x,None,None,None),P(tmp),'old','trial',opp=True,dm='ports')
  except RuntimeError as e:assert mode!='ok';print(mode,e)
  else:assert mode=='ok'
  assert calls==(['uart'] if mode in ('bad_recovery','changed') else ['uart','reboot'])
print('PASS 5')
```

### WSL Ubuntu UART 재생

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
    crc={'ports':('2572fbf2','aab39030'),'candidate':('b94ad730','ca7e75b9'),'current':('2f08224f','1eb20199')}[self.role][j]
    if i==self.bad:crc='65522f5b' if not j else '00000000'
    return 'CRC32 for %x ... %x ==> %s\n'%(addr,addr+n-1,crc)
   assert cmd=='ext4load mmc 0:18 %x /boot/e850-ports-test/%s'%(addr,('ov5647.dtb','trial-initramfs.cpio.gz')[j])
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

for role in ['ports']:
 run(role)
 for bad in (0,1,2,3,4,5,len(entries)-2,len(entries)-1):
  reject(lambda:run(role,bad))
reject(lambda:ns['i2c_loaded'](None,None,resume,integration,plan,new,itmon=True,pair='current'))
print('PAIR_HOST_PASS',len(entries),'PORTS REPLAY / 8 LOAD NEGATIVES + 3 MIXED')

sys.argv=['controller','--review-ports']
ns['main']()
PY
```

### Windows PowerShell 실행기 모의 검증

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "50ff3c08a21295c058ffeb300711fbc749feae76f3d1c1231d8d1df261268812"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

"PARSE_ACL_PASS"
function Write-E850State([string]$event) { $script:event=$event }
$x=$s.IndexOf('        $lookup = [Diagnostics.Process]::new()')
$y=$s.IndexOf('        $bytes = [Convert]',$x)
$test=$s.Substring($x,$y-$x)
$ssh="$env:WINDIR\System32\WindowsPowerShell\v1.0\powershell.exe"
foreach($mode in 'valid','malformed','failed','delayed'){
 $argsLine=switch($mode){
 'valid'{'-NoProfile -NonInteractive -Command "Write-Output AAAAAAAAAAA="'}
 'malformed'{'-NoProfile -NonInteractive -Command "Write-Output bad"'}
 'failed'{'-NoProfile -NonInteractive -Command "exit 9"'}
 'delayed'{'-NoProfile -NonInteractive -Command "Start-Sleep 6"'}
 }
 $body=$test -replace '(?m)^ +\$opts.Arguments = .*$',('            $opts.Arguments = ' + [char]39 + $argsLine + [char]39)
 if($body.Contains('base64 -w0')){throw 'test isolation'}
 if($mode -eq 'delayed'){$body=$body.Replace('WaitForExit(25000)','WaitForExit(250)')}
 $script:event='';$ok=$false
 try{. ([scriptblock]::Create($body));$ok=$true}catch{if($_.Exception.Message -notmatch 'Check Tailscale|did not answer'){throw}}
 if($ok -ne ($mode -eq 'valid')){throw $mode}
 if($mode -eq 'delayed' -and $script:event -ne 'lookup=timeout'){throw $mode}
 if($mode -eq 'failed' -and $script:event -ne 'lookupExit=9'){throw $mode}
}
"LOOKUP_MOCK_PASS_4"
$start=$s.IndexOf("function Write-E850State")
$end=$s.IndexOf("function Invoke-E850View")
. ([scriptblock]::Create($s.Substring($start,$end-$start)))

$start=$s.IndexOf('        while (!$window.WaitForExit')
$end=$s.IndexOf('    } finally {',$start)
$mock=[scriptblock]::Create($s.Substring($start,$end-$start))
function Get-E850Listener {return $listener}
function Get-NetTCPConnection {return $socket}
$viewer="own";$established=$true
foreach($case in "close","lost","wrong","socket","listener","refuse","live"){
 $script:ticks=0;$script:closed=0;$listener=$case -eq "listener";$socket=$case -eq "socket"
 $tunnel=[pscustomobject]@{HasExited=$case -ne "live";ExitCode=255;ExitTime=[datetime]"2026-12-01"}
 $window=[pscustomobject]@{Path="own";MainWindowTitle="TigerVNC";Id=1;ExitTime=[datetime]"2026-11-30"}
 if($case -eq "wrong"){$window.Path="foreign"}
 $window|Add-Member ScriptMethod WaitForExit {param($ms); $script:ticks++;return ($case -eq "close" -or $ms -eq 4000 -or $script:ticks -gt 3)}
 $window|Add-Member ScriptMethod Refresh {}
 $window|Add-Member ScriptMethod CloseMainWindow {$script:closed++;return ($case -ne "refuse")}
 try{$out=& $mock}catch{if($_.Exception.Message -notmatch "viewer"){throw};$out="STOP"}
 if($case -eq "lost"){if($out -ne $true -or $script:closed -ne 1){throw "lost test"}}
 elseif($case -in "close","live"){if($out -ne $false -or $script:closed){throw "live test"}}
 elseif($out -ne "STOP" -or ($case -ne "refuse" -and $script:closed)){throw "test"}
}

$listener=$false
foreach($case in "ordered","simultaneous","manual","startup","replaced","alive","status","interval"){
 $established=$case -ne "startup"
 $listener=$case -eq "replaced"
 $tunnel=[pscustomobject]@{HasExited=$case -ne "alive";ExitCode=255;ExitTime=[datetime]"2026-12-01"}
 if($case -eq "status"){$tunnel.ExitCode=0}
 $window=[pscustomobject]@{ExitTime=$tunnel.ExitTime.AddMilliseconds(20)}
 if($case -eq "simultaneous"){$window.ExitTime=$tunnel.ExitTime}
 if($case -eq "manual"){$window.ExitTime=$tunnel.ExitTime.AddMilliseconds(-20)}
 $window|Add-Member ScriptMethod WaitForExit {param($ms); return ($case -ne "interval" -or $ms -eq 1500)}
 $out=& $mock
 if($out -ne ($case -in "ordered","interval")){throw "order test $case"}
}
"MOCK_PASS_15"
if(Test-E850ViewerFrame 0){throw "invalid PID"}
function Test-E850ViewerFrame($idNumber){return ($case -eq "secondary" -and $idNumber -eq 1 -and $script:ticks -eq 2)}
foreach($case in "delayed","secondary","late","orderly","never","other","negative","absent","unknown","unverified"){
 $script:closed=0;$script:ticks=0;$viewer="own";$established=$false;$listener=$false;$socket=$false
 $tunnel=[pscustomobject]@{HasExited=$false;ExitCode=255;ExitTime=[datetime]"2026-12-01"}
 if($case -eq "orderly"){$tunnel.ExitCode=0}
 if($case -in "negative","unverified"){$tunnel.ExitCode=-1}
 if($case -eq "absent"){$tunnel.ExitCode=$null}
 if($case -eq "unknown"){$tunnel.ExitCode=-2}
 if($case -eq "other"){$tunnel.ExitCode=1}
 $window=[pscustomobject]@{Path="own";MainWindowTitle="loading";Id=1;HasExited=$false}
 $window|Add-Member ScriptMethod WaitForExit {param($ms)
   if($ms -eq 500 -and $case -eq "delayed"){$this.MainWindowTitle="TigerVNC"};if($ms -eq 4000){return $true}
   if($ms -eq 1000){
    $script:ticks++
    if($script:ticks -eq 2 -and $case -notin "never","secondary","unverified"){$this.MainWindowTitle="Test - TigerVNC"}
    if($script:ticks -eq 3){if($case -ne "delayed"){$this.MainWindowTitle="TigerVNC"};$tunnel.HasExited=$true}
    if($script:ticks -gt 4){throw "loop"}
   }
   return $false
 }
 $window|Add-Member ScriptMethod Refresh {}
 $window|Add-Member ScriptMethod CloseMainWindow {$script:closed++;return $true}
 function Get-NetTCPConnection {if($script:ticks -eq 2 -and ($window.MainWindowTitle -eq "Test - TigerVNC" -or $case -eq "secondary")){return 1}}
 try{$out=& $mock}catch{if($_.Exception.Message -notmatch "viewer"){throw};$out="STOP"}
 if($case -in 'delayed','secondary','late','orderly','negative'){if($out -ne $true -or $script:closed -ne 1){throw "bad $case"}}
 elseif($out -ne 'STOP' -or $script:closed){throw "unsafe $case"}
}
"MOCK_PASS_25"
```

### Windows PowerShell 원본 보관 및 교체

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg="$d\ssh_config"
$f="$d\Open-E850.ps1"
$raw=[Convert]::FromBase64String("__B64__")
$hash=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($raw)).Replace("-","")
if($hash -ne "50ff3c08a21295c058ffeb300711fbc749feae76f3d1c1231d8d1df261268812"){throw "source hash"}
$s=[Text.Encoding]::ASCII.GetString($raw)
$e=$null;$t=$null
$ast=[Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e)
if($e.Count){throw "syntax"}
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne [Security.Principal.WindowsIdentity]::GetCurrent().User -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash $f).Hash -ne "28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89" -or ((Get-Item $f).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "old hash"}

if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){"ACTIVE_LISTENER_KEEP";exit 0}
if(@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count){"ACTIVE_VIEWER_KEEP";exit 0}
$bak=$f+".before-28a80162"
$tmp=$f+".next-50ff3c08"
if((Test-Path $bak) -or (Test-Path $tmp)){throw "check prior backup"}
$stream=[IO.File]::Open($tmp,"CreateNew","Write","None")
try{$stream.Write($raw,0,$raw.Length);$stream.Flush($true)}finally{$stream.Dispose()}
if((Get-FileHash $tmp).Hash -ne $hash){throw "temp hash"}
[IO.File]::Replace($tmp,$f,$bak,$false)
if((Get-FileHash $f).Hash -ne $hash -or (Get-FileHash $bak).Hash -ne "28a801627345112fe3f454cd5b2d02489ec0cf2ce4ec4bacb8a12859da669f89"){throw "final hash"}
"BACKUP_OK_LAUNCHER_OK"

$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "50ff3c08a21295c058ffeb300711fbc749feae76f3d1c1231d8d1df261268812"){ throw "launcher"}

$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && test `$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -d' ' -f1) = d526d317dfdb2f1fe93b1a365a777a77dfebd26552426ee245108fe82c7eda70 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "50ff3c08a21295c058ffeb300711fbc749feae76f3d1c1231d8d1df261268812"){throw "launcher"}
$lnk=Join-Path ([Environment]::GetFolderPath("Desktop")) "E850 Linux.lnk"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if($s.TargetPath -ne "$PSHOME\powershell.exe" -or $s.Arguments -ne ("-NoProfile -NonInteractive -WindowStyle Hidden -File "+[char]34+$path+[char]34)){throw "shortcut"}
if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){"ExistingListener";exit 0}
if(@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count){"ExistingViewer";exit 0}
if(@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"|Where-Object {$_.ProcessId -ne $PID -and $_.CommandLine -match ' -File .*Open-E850.ps1"?$'}).Count){throw "existing supervisor"}
Start-Process -FilePath $lnk
Start-Sleep 10
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
```

### WSL Ubuntu 현재 보드용 명령

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --trial-ports
```

## 통합 시험과 원자적 교환 준비

cbce4f5 실행. CPU 초기화 오류 3건과 비활성 포트의 -22 두 건이 시험에서 사라지고 복귀 시 재현됐다. CPU0·4의 12개 동작점 체류가 모두 증가했다. [상세 수치](../EXPERIMENT_LOG.md)를 참조한다. Windows의 동일 실행기에서 재접속 두 번을 확인했다. 아래 순서로 WSL 비공개 시험, 복귀, 부모 세션 및 ACM 상태 파일을 대조했다.

```text
e850-itmon-boot-ba6f0eadda
after-boot1-env.bin 131072 01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e
itmon.txt 23 472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48
restored-boot.json 484 f382f1827d6ff9a30c085a58920909d67cefa27a23f596402004d30d94876579
restored-service.zip 40720 9761240d6fdd3b0511d6264600ececf2d6cfbc790457e90a96950f4436680606
crc None
e850-platform-startup.kmsg 157847 199d644a60b0f818a545a3845fcf61a5e06c2bd1613c17eb8fef7b752cf41337 b'1990'
cpu.json 13554 55f3161b04381640600d180bead1e754e07b49008e96e96edcf58a3a8dbd30fe
e850-itmon-boot-46c1f6c22b
after-boot1-env.bin 131072 01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e
itmon.txt 23 472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48
restored-boot.json 484 cca629a21041d277e2e4d801ad71ac2b2a4484d3e82a89f2c5f2b990438a28f6
restored-service.zip 41405 7ec9b8fa1ac5ce96c30a40cb7236c5cf3a569f52bfee25c7220ab7d6ea49fa37
crc None
e850-platform-startup.kmsg 161134 db260314c788cfadc0301ab0f9c7200ab64dab09bd2007eaf30781bdcccb6d73 b'2020'
session d57aa27abbe0bccb8cea3d510f7ee9f885aea836ba662393e85b7b11e34e8f62
e850-tmu-status-02efa420b7a0.json 1e0daf0523568ed3f9fc017adc1ee102e1003f5b1fda3162545321e9b2ccead0
```

상시 승인된 일반 부팅 적용은 기존 /boot/e850-r3-tmu-trial과 /boot/e850-ports-test만 교환한다. 교환 후에는 후자가 직전 OPP의 DTB·initramfs를 보유한다. 한 번 교환한 뒤 재사용 금지. 복구 시 실제 교환 여부와 CRC c4320052·14623381, UART 수신 및 기존 Image-r3를 확인한 뒤 prior-ports 경로를 사용한다. 잘못된 부팅 또는 중단 시 자동 교환·강제 리셋 금지. e850-dm-test는 보존한 차이 파일 6개만 있어 부팅 대상에서 제외한다. 실행 예시는 기존 장비 전용이다.

### WSL Ubuntu 복귀 측정

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='15c6a86f5697103f518f67b7b356f05c7fe44f8832cd2b2fa20e0f3e4484715f'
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
extra.append(r"""for u in e850-platform e850-hdmi-init e850-wifi;do echo TIME=$u:$(systemctl show --value -p ExecMainStartTimestampMonotonic $u.service):$(systemctl show --value -p ExecMainExitTimestampMonotonic $u.service);done;for f in /opt/e850-hdmi-before-804915f/*;do echo OLD=$(sha256sum "$f"|cut -d" " -f1);done; echo HASH=$(sha256sum /run/e850-hdmi-init.log|cut -d" " -f1)""")
extra.append(r"""f=/run/e850-hdmi-init.log; grep '^HDMI_BEFORE_IO ' "$f"|sed -E 's/[^a-zA-Z0-9.=-]/_/g;s/^/CHECK=/'|cut -c1-126; for f in /run/e850-hdmi-init.log /run/e850-hdmi-init/kernel.kmsg /run/e850-hdmi-init/result.json;do if test -f "$f"; then echo EVID=$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);fi;done;echo EMUL=$(cat /sys/kernel/debug/exynos-thermal/emul_call)""")
extra.append(r"""b=/proc/device-tree/acpm_mfd_bus@11A50000;c=$b/aud3004x@07;n=$c/but_zones;echo ORIGIN=$(test -e "$b/but_zones" && echo yes || echo no);echo NEW=$(test -d "$n" && echo yes || echo no);for x in "$n/phandle" "$n/#list-but-cells" "$c/but-zones-list";do echo DATA=$(od -An -v -tx1 "$x"|tr -d ' \n');done;echo SYMBOL=$(tr -d '\0' </proc/device-tree/__symbols__/but_zones);echo BUS=$(test -d /sys/bus/i2c/devices/i2c-8 && echo yes || echo no);echo OV=$(readlink -f /sys/bus/i2c/devices/7-0036/driver/module|xargs basename);echo LINK8=$(find /sys/bus/i2c/devices -name '8-*' |wc -l)""")
extra.append(r"""for u in wpa_supplicant@wlan0 e850-remote-dns e850-tailscaled e850-access e850-wifi;do journalctl --no-pager -b -u "$u.service" -o cat |grep -Eio 'EAP-FAILURE|AUTH-REJECT|DISCONNECTED|SSID-TEMP-DISABLED|NETWORK-NOT-FOUND|EAP-SUCCESS|authenticated DHCP unavailable|no such host|connection refused|timed out|network is unreachable|i/o timeout|failure|WLAN_BOOT_STOP|deauth|TLS: Certificate verification failed|no route to host|cert expired'|sort|uniq -c|awk -v u="$u" '{$1=$1;gsub(/ /,"_");print "NETWORK_EVENT="u":"$0}';done; echo FAILS=$(systemctl list-units --failed --plain --no-legend |awk '{print $1}'|paste -sd: -)""")
extra.append(r"""u=e850-debug-kinfo;for a in ActiveState SubState Result ConditionResult ExecMainStatus UnitFileState;do echo KSTATE=$a:$(systemctl show --value -p "$a" "$u.service");done;echo ONCE=$(journalctl -b -u "$u" --no-pager -o cat | grep -c '^KINFO_REQUEST_ONCE');echo KBOUND=$(journalctl -b -u "$u" --no-pager -o cat |grep -c '^KINFO_BOUND_PASS debug-snapshot-debug-kinfo debug-kinfo'); for d in dss-debug-kinfo debug-kinfo; do echo DRIVER=$d:$(readlink -e /sys/bus/platform/devices/$d/driver |xargs basename);done""")
extra.append(r"""for f in /usr/local/libexec/e850-debug-kinfo.py /etc/systemd/system/e850-debug-kinfo.service /boot/e850-r3-tmu-trial/ov5647.dtb /boot/e850-r3-tmu-trial/ov5647.before-i2c.dtb;do echo DISK=$(basename "$f"):$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);done;echo NDEFER=$(wc -l </sys/kernel/debug/devices_deferred);echo UP=$(cut -d. -f1 /proc/uptime)""")
extra.append(r"""for p in /usr/local/libexec/e850-wlan-boot.py /usr/local/libexec/e850-wlan-boot.py.before-progress-f471352925d2;do echo WFILE=$(stat -c %s "$p"):$(sha256sum "$p"|cut -d" " -f1);done;journalctl -b -u e850-wifi --no-pager -o cat|grep -E '^WLAN_(DRIVER_READY|KMSG_SUMMARY|MMC_|BOOT_STOP|KMSG_EARLY_MMC)'|sed -E 's/[^a-zA-Z0-9=_.:-]/_/g;s/^/WLOG=/'|cut -c1-119;echo WW=$(journalctl -b -k --no-pager -o cat|grep -c 'Unexpected interrupt latency');echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); echo IERR=$(journalctl -b -k --no-pager -o cat|grep -Eic 'I/O error|EXT4-fs (error|warning)|JBD2:.*(error|abort)')""")
extra.extend(["set -eu; for f in /boot/e850-r3-tmu-trial/core/exynos_acme.ko /boot/e850-r3-tmu-trial/ov5647.dtb /boot/e850-opp-test/ov5647.dtb /boot/e850-r3-tmu-trial.next-itmon/ov5647.dtb /opt/e850-ov-dvfs-test/fimc-is.ko;do if test -f \"$f\";then echo OBS=$f:$(sha256sum \"$f\"|cut -d\" \" -f1);else echo OBS=absent:$f;fi;done;for q in 0 4;do p=/sys/devices/system/cpu/cpufreq/policy$q;echo OBS=policy$q:$(cat $p/scaling_driver):$(cat $p/scaling_governor):$(cat $p/stats/total_trans):$(wc -l <$p/stats/time_in_state);done","set -eu; echo OBS=module:$(modinfo -n fimc_is 2>/dev/null || echo none); for d in /lib/firmware /vendor/firmware /system/vendor/firmware /data/vendor/camera /vendor/etc/camera /system/etc/firmware /mnt/vendor/firmware;do if test -d \"$d\";then echo OBS=dir:$d;find \"$d/\" -xdev \\( -iname '*ov5647*.bin' -o -iname is_lib.bin -o -iname is_rta.bin -o -iname 'setfile*.bin' \\) -type f -exec sha256sum {} +|awk '{print \"OBS=\"$2\":\"$1}';else echo OBS=absent:$d;fi;done;if test -r /sys/module/firmware_class/parameters/path; then echo OBS=custom:$(wc -c </sys/module/firmware_class/parameters/path);fi;echo OBS=sensor:$(tr -d '\\000' </proc/device-tree/is_sensor_ov5647@36/setfile_name)","set -eu; cd /proc/device-tree/exynos_is@14440000/is_dvfs/table0; python3 -I -c 'import hashlib,pathlib;t={p.name:p.read_bytes() for p in pathlib.Path(\".\").iterdir() if p.name!=\"name\"};print(\"OBS=table\",len(t),hashlib.sha256(b\"\".join(k.encode()+bytes(1)+t[k] for k in sorted(t))).hexdigest(),sep=\":\")';echo OBS=system:$(systemctl is-system-running);for p in xfce4-panel xfdesktop Xtigervnc;do echo OBS=$p:$(pgrep -ixc \"$p\");done;echo OBS=acme_errors:$(journalctl -b -k -o cat --no-pager|grep -c 'failed get cpufreq policy')"])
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
labels=r'(?:OBS|WFILE|WLOG|WW|IERR|DIRECT|CHECK|EVID|EMUL|NETWORK_EVENT|FAILS|KSTATE|ONCE|KBOUND|DRIVER|DISK|NDEFER|UP|ORIGIN|NEW|DATA|SYMBOL|BUS|OV|LINK8|READY|GOOD|OPS|WRITES|UNIT|ENDLOG|RESULT|TIME|OLD|HASH|SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels,optional_index=3)
res=m['parse'](preflight,rc,stdout,count)
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-status-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],[s for s in res['details'] if s.startswith(('OBS=','TIME=','FAILED=','WFILE=','WLOG=','WW=','IERR=','KSTATE=','LIVE=','TEMP=','EXT4=','SERVICE=','UNBOUND=','LAST=','LOGHASH=','TAINT=','HDMIPASS=','NEW=','ORIGIN=','WARN=','NDEFER=','EVENT=','BOUND=','LOGSIZE=','GUI=','BOOTRO=','GOOD=','OPS='))])
PY
```

### WSL Ubuntu 교환·반복 거부와 보존 시험

```python
from pathlib import Path as P
import tempfile,runpy,os,hashlib,shutil,contextlib
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
need=m['need']
code=m['PAIR_STAGE'].split('def pair_write(mon):')[0]+m['PAIR_ACTIVATE']
assert code.count('exchange(fd,')==1
# Map only ownership, device and free space in the temporary host fixture.
code=code.replace("(0,0,mode)","(os.getuid(),os.getgid(),mode)").replace("(0,0,1,0o644)","(os.getuid(),os.getgid(),1,0o644)").replace('parent.stat().st_uid==0','parent.stat().st_uid==os.getuid()').replace("dev=P('/').stat().st_dev","dev=parent.stat().st_dev")
exec(code)
class Watch:
 def drain(self):pass
def idle_for_reboot():
 if case=='busy':raise RuntimeError
def state():pass
def read(p):
 if p.endswith('force_ro'):return '1'
 if p.endswith('errors_count'):return '0'
 return '0 0 0:0 / / rw'
def temps():return dict(G3D=39000,LITTLE0=43000,LITTLE1=41000)
def ident(p):return [131072,ENV_SHA]
STAGE=P('/tmp')
ENV_SHA='test'
def make(d,count,tag,mode):
 d.mkdir(mode=mode)
 (d/'core').mkdir(mode=mode)
 out={}
 for i in range(count):
  k=('core/' if i%2 else '')+str(i)
  b=(tag+str(i)).encode()
  (d/k).write_bytes(b);(d/k).chmod(0o644)
  out[k]=hashlib.sha256(b).hexdigest()
 return out
with tempfile.TemporaryDirectory() as tmp:
 root=P(tmp)
 ACTIVE,PEER,CAM,BACK=[root/k for k in ['active','peer','cam','archive']]
 orig=P('/tmp/e850-itmon-pair-7bnqyoow')
 previous,trial=root/'previous',root/'trial'
 for d,src in [(ACTIVE,m['OPP_ROOT']),(PEER,m['PORT_ROOT']),(BACK,orig/'current'),(previous,orig/'candidate'),(trial,m['DM_ROOT'])]:
  if d==trial:
   dm=m['itmon_pair_files'](src,'dm')
   ports=m['itmon_pair_files'](m['PORT_ROOT'],'ports')
   retained={k:h for k,h in dm.items() if h!=ports[k]}
   assert len(retained)==6
   d.mkdir()
   for k in retained:
    (d/k).parent.mkdir(exist_ok=True)
    shutil.copyfile(src/k,d/k)
  else:shutil.copytree(src,d)
  for p in [d,*d.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)
 CAMHASH=make(CAM,6,'c',0o700)
 ORIG=m['itmon_pair_files'](ACTIVE,'opp')
 DEST=m['itmon_pair_files'](PEER,'ports')
 bak=m['itmon_pair_files'](BACK,'current')
 case='busy'
 try:pair_activate(Watch())
 except RuntimeError:pass
 else:raise AssertionError
 assert m['itmon_pair_files'](ACTIVE,'opp')==ORIG
 case='ok'
 pair_activate(Watch())
 try:pair_activate(Watch())
 except RuntimeError:pass
 else:raise AssertionError
 assert m['itmon_pair_files'](ACTIVE,'ports')==DEST
 assert m['itmon_pair_files'](PEER,'opp')==ORIG
 assert m['itmon_pair_files'](BACK,'current')==bak
 assert m['itmon_pair_files'](previous,'candidate')==m['itmon_pair_files'](orig/'candidate','candidate')
 assert {str(p.relative_to(trial)):hashlib.sha256(p.read_bytes()).hexdigest() for p in trial.rglob('*') if p.is_file()}==retained
 print('FIVE_PROFILE_PASS + BUSY AND REPEAT REJECTED')
```

### WSL Ubuntu 복구 경로 재생과 명세 검사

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
    crc={'prior-ports':('c4320052','14623381'),'candidate':('b94ad730','ca7e75b9'),'current':('2f08224f','1eb20199')}[self.role][j]
    if i==self.bad:crc='65522f5b' if not j else '00000000'
    return 'CRC32 for %x ... %x ==> %s\n'%(addr,addr+n-1,crc)
   assert cmd=='ext4load mmc 0:18 %x /boot/e850-ports-test/%s'%(addr,('ov5647.dtb','trial-initramfs.cpio.gz')[j])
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

for role in ['prior-ports']:
 run(role)
 for bad in (0,1,2,3,4,5,len(entries)-2,len(entries)-1):
  reject(lambda:run(role,bad))
reject(lambda:ns['i2c_loaded'](None,None,resume,integration,plan,new,itmon=True,pair='current'))
print('PAIR_HOST_PASS',len(entries),'PRIOR PORTS REPLAY / 8 LOAD NEGATIVES + 3 MIXED')

trial=Path.home()/'.local/share/e850-evidence/e850-itmon-boot-ba6f0eadda'
reject(lambda:ns['verify_port_startup'](trial/'e850-itmon-boot-46c1f6c22b','7ec9b8fa1ac5ce96c30a40cb7236c5cf3a569f52bfee25c7220ab7d6ea49fa37'))
reject(lambda:ns['verify_port_startup'](trial,'0'*64))
sys.argv=['controller','--review-ports-default']
ns['main']()
PY
```

### WSL Ubuntu 검증본 기본 적용 명령

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --install-ports-default
```

## 검증본 기본 부팅 적용

8458f9a에서 정상 재부팅 후 PORTS_DEFAULT_BOOT_AND_ENV_PASS. 현재 구성과 보관 위치는 [배포 구성](../RELEASE_COMPOSITION_KO.md)을 기준으로 한다. 교환한 두 디렉터리, 이전 ITMON·최초 구성, DM에 남은 6개와 미사용 카메라 시험 파일을 대조했다. 원본 환경은 읽기만 했다. ITMON_OBSERVED 1 1 1 1, HDMI 초기화 123/123. 강제 오류 주입, 물리 HDMI 관측과 전원 버튼 시험은 수행하지 않았다.

| 현상 | 시험 부팅 | 새 기본 부팅 | 해석 |
|---|---|---|---|
| TMU 초기 온도 -22 | 957–1003 | 957–1003 | 완료 1285·1291 전 6회씩 |
| 카메라 코어 -11 | 1853–1897 | 1860–1903 | 준비 1913·1919 전 23회씩 |
| 카메라 센서 -11 | 1931–1939 | 1937–1945 | 준비 1940·1946 전 5회씩 |
| 사용 센서 probe 및 OV 결합 | 1941·1958 | 1947·1964 | 1번 포트 성공, 0·2 오류 0 |
| CPU 전력 계수 미제공 | 1076·1089 | 1076·1089 | step_wise 및 주파수 냉각 연결 확인, 전력 모델 미검증 |

숫자는 부팅별 kmsg 순번이다. 표본은 기동 아카이브 범위다. v4l_id 규칙 1개를 확인했으나 실제 조기 호출 주체는 확정하지 않았다. 해당 -11은 is_resource_open의 준비 전 -EAGAIN 보호와 일치한다. 초기 로그는 유지하고 이후 오류와 구분한다. cpuidle.off=1에 따른 seq247과 초기 dwmmc0 지연 seq1248도 원본에 남는다.

```text
e850-itmon-boot-36d83e31d5
after-boot1-env.bin 131072 01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e
itmon.txt 23 472bbb3984a86d6f9ce48c67a545751371cea3a00d36dbbfd7179c4364a5ff48
restored-boot.json 484 1d283fd0d8e0f2c17101ae687575476f33b9c8b2257539a6b978e2d499e2a75f

restored-service.zip 40948 d181a8fbd7b206a71148a50e19898c931a9d2a075e664ee31d9e853cb64eb7f9
crc None
e850-platform-startup.kmsg 158520 9714a51b29f5ea2f4123c993515f258700d8cc6686b7ac5cd8180b33f68e20ff b'1996'
session 1e2f00e4d9e62a205ae2ba6d5555b043032a20500a33f5f723e71831a854f146
e850-tmu-status-ddf4e1fce615.json 7a032629aca1be0ba873658a6f4e56d0b19dfedd42afc52fed13e60df9f9b808
PRIVATE e850-verified-profiles-p3eagea8
PRESERVED ports 20 87b84228ebbc9577797dbd0fc6955ee438d7be608c87a5527980e156ad5fc1ce
PRESERVED opp 20 62bd2c0a76ef72edb5d8e93594b3b278e29babc4395959dfb59df173bc245150
PRESERVED candidate 20 1e33d2332a9a5896cea450b4bbd13323ca8af126bb22356f912ca0927a78b57f
PRESERVED current 20 40351bd58eae8ce5d8560406e07842cc29d463f0a05278ae0be05405dcdfc2ac
INACTIVE 2
```

보드의 실제 냉각 장치 연결과 원격 GUI 상태를 일반 계정에서 조회했다. 강제 온도 변경은 하지 않았다. 다음 표준 출력은 줄바꿈 LF 기준 e266888aa20865e5074e894649425ac84374bfe0b278ff791783ccb30dce44fb이다.

### Windows SSH 결과

```text
SSH_RC=0
GUI=desktop+xfce
ACTIVE=xfdesktop
ACTIVE=xfce4-panel
ACTIVE=openbox
POLICY=policy0:schedutil:788
POLICY=policy4:schedutil:160
LIMIT=LITTLE0:step_wise:thermal-cpufreq-0:0:20000:11
LIMIT=LITTLE0:step_wise:thermal-cpufreq-0:1:76000:11
LIMIT=LITTLE0:step_wise:thermal-cpufreq-0:2:81000:11
LIMIT=LITTLE0:step_wise:thermal-cpufreq-0:3:86000:11
LIMIT=LITTLE0:step_wise:thermal-cpufreq-0:4:91000:11
LIMIT=LITTLE0:step_wise:thermal-cpufreq-0:5:96000:11
LIMIT=LITTLE0:step_wise:thermal-cpufreq-0:6:101000:11
LIMIT=LITTLE0:step_wise:thermal-cpufreq-0:7:115000:11
LIMIT=LITTLE1:step_wise:thermal-cpufreq-1:0:20000:11
LIMIT=LITTLE1:step_wise:thermal-cpufreq-1:1:76000:11
LIMIT=LITTLE1:step_wise:thermal-cpufreq-1:2:81000:11
LIMIT=LITTLE1:step_wise:thermal-cpufreq-1:3:86000:11
LIMIT=LITTLE1:step_wise:thermal-cpufreq-1:4:91000:11
LIMIT=LITTLE1:step_wise:thermal-cpufreq-1:5:96000:11
LIMIT=LITTLE1:step_wise:thermal-cpufreq-1:6:101000:11
LIMIT=LITTLE1:step_wise:thermal-cpufreq-1:7:115000:11
LIMIT=G3D:step_wise:thermal-gpufreq-0:0:20000:5
LIMIT=G3D:step_wise:thermal-gpufreq-0:1:76000:5
LIMIT=G3D:step_wise:thermal-gpufreq-0:2:81000:5
LIMIT=G3D:step_wise:thermal-gpufreq-0:3:86000:5
LIMIT=G3D:step_wise:thermal-gpufreq-0:4:91000:5
LIMIT=G3D:step_wise:thermal-gpufreq-0:5:96000:5
LIMIT=G3D:step_wise:thermal-gpufreq-0:6:101000:5
LIMIT=G3D:step_wise:thermal-gpufreq-0:7:115000:5
QUEUES=71:0
TX_ERRORS=0
CARRIER=1
V4L_ID=1
COMPLETE=yes
```

### PowerShell 바로 가기 실행

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){ throw "launcher"}

$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850  "test `$(id -u) -ge 1000 && test `$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -d' ' -f1) = f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846 && systemctl is-active --quiet e850-desktop@`$(id -un).service && test -r /run/e850-desktop-`$(id -un)/vncpasswd && echo E850_SSH_DESKTOP" 2>&1
"SSH_RC="+$LASTEXITCODE
"SSH_DESKTOP="+($r -contains "E850_SSH_DESKTOP")
if($LASTEXITCODE -ne 0 -or !($r -contains "E850_SSH_DESKTOP")){exit 3}
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$path="$d\Open-E850.ps1"
if((Get-FileHash $path).Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){throw "launcher"}
$lnk=Join-Path ([Environment]::GetFolderPath("Desktop")) "E850 Linux.lnk"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
if($s.TargetPath -ne "$PSHOME\powershell.exe" -or $s.Arguments -ne ("-NoProfile -NonInteractive -WindowStyle Hidden -File "+[char]34+$path+[char]34)){throw "shortcut"}
if(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue){"ExistingListener";exit 0}
if(@(Get-Process vncviewer -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count){"ExistingViewer";exit 0}
if(@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'"|Where-Object {$_.ProcessId -ne $PID -and $_.CommandLine -match ' -File .*Open-E850.ps1"?$'}).Count){throw "existing supervisor"}
Start-Process -FilePath $lnk
Start-Sleep 10
"Connected="+[bool](Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 15990 -State Established -ErrorAction SilentlyContinue)
"Viewers="+@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
```

### Windows SSH 대상 Linux 셸 본문

```bash
set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -d' ' -f1)" = f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846
systemctl is-active --quiet "e850-desktop@$(id -un).service"
systemctl is-active --quiet "e850-xfce@$(id -un).service"
echo GUI=desktop+xfce
for p in xfdesktop xfce4-panel openbox; do pgrep -u "$(id -u)" -x "$p" >/dev/null; echo ACTIVE="$p"; done
for p in /sys/devices/system/cpu/cpufreq/policy*; do
 echo POLICY="$(basename "$p"):$(cat "$p/scaling_governor"):$(cat "$p/stats/total_trans")"
done
for z in /sys/class/thermal/thermal_zone*;do
 for f in "$z"/cdev[0-9]*; do
  test -L "$f" || continue
  i=$(cat "${f}_trip_point")
  echo LIMIT="$(cat "$z/type"):$(cat "$z/policy"):$(cat "$f/type"):$i:$(cat "$z/trip_point_${i}_temp"):$(cat "$f/max_state")"
 done
done
cd /sys/class/net/wlan0
printf 'QUEUES='; awk '{s+=$1} END{print NR ":" s}' queues/tx-*/tx_timeout
echo TX_ERRORS="$(cat statistics/tx_errors)"
echo CARRIER="$(cat carrier)"
cd /lib/udev/rules.d
for r in *v4l*.rules;do test -f "$r" ||continue;echo V4L_ID="$(grep -c 'v4l_id' "$r")";done
echo COMPLETE=yes
```

### Windows PowerShell 실행

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "0198dab5ab1f524efda0cb994b1ced2fc4d2a644eaeb874269762595ac4426af"){ throw "launcher"}

$cli="ssh.exe"
$r=& $cli -T -o ConnectTimeout=7 -o BatchMode=yes -F "$d\ssh_config" e850 "echo c2V0IC1ldQp0ZXN0ICIkKGlkIC11KSIgLWdlIDEwMDAKdGVzdCAiJCh0ciAtZCAnXG4nIDwvcHJvYy9zeXMva2VybmVsL3JhbmRvbS9ib290X2lkfHNoYTI1NnN1bXxjdXQgLWQnICcgLWYxKSIgPSBmMDA5OWFhNDQwMGY1ZjM3NGYxNzI4ZWQ0MWI0MmFmMmU4NDdiMmQyYjM5YWMwYzQyY2Y3MGVmNDg0MzMzODQ2CnN5c3RlbWN0bCBpcy1hY3RpdmUgLS1xdWlldCAiZTg1MC1kZXNrdG9wQCQoaWQgLXVuKS5zZXJ2aWNlIgpzeXN0ZW1jdGwgaXMtYWN0aXZlIC0tcXVpZXQgImU4NTAteGZjZUAkKGlkIC11bikuc2VydmljZSIKZWNobyBHVUk9ZGVza3RvcCt4ZmNlCmZvciBwIGluIHhmZGVza3RvcCB4ZmNlNC1wYW5lbCBvcGVuYm94OyBkbyBwZ3JlcCAtdSAiJChpZCAtdSkiIC14ICIkcCIgPi9kZXYvbnVsbDsgZWNobyBBQ1RJVkU9IiRwIjsgZG9uZQpmb3IgcCBpbiAvc3lzL2RldmljZXMvc3lzdGVtL2NwdS9jcHVmcmVxL3BvbGljeSo7IGRvCiBlY2hvIFBPTElDWT0iJChiYXNlbmFtZSAiJHAiKTokKGNhdCAiJHAvc2NhbGluZ19nb3Zlcm5vciIpOiQoY2F0ICIkcC9zdGF0cy90b3RhbF90cmFucyIpIgpkb25lCmZvciB6IGluIC9zeXMvY2xhc3MvdGhlcm1hbC90aGVybWFsX3pvbmUqO2RvCiBmb3IgZiBpbiAiJHoiL2NkZXZbMC05XSo7IGRvCiAgdGVzdCAtTCAiJGYiIHx8IGNvbnRpbnVlCiAgaT0kKGNhdCAiJHtmfV90cmlwX3BvaW50IikKICBlY2hvIExJTUlUPSIkKGNhdCAiJHovdHlwZSIpOiQoY2F0ICIkei9wb2xpY3kiKTokKGNhdCAiJGYvdHlwZSIpOiRpOiQoY2F0ICIkei90cmlwX3BvaW50XyR7aX1fdGVtcCIpOiQoY2F0ICIkZi9tYXhfc3RhdGUiKSIKIGRvbmUKZG9uZQpjZCAvc3lzL2NsYXNzL25ldC93bGFuMApwcmludGYgJ1FVRVVFUz0nOyBhd2sgJ3tzKz0kMX0gRU5Ee3ByaW50IE5SICI6IiBzfScgcXVldWVzL3R4LSovdHhfdGltZW91dAplY2hvIFRYX0VSUk9SUz0iJChjYXQgc3RhdGlzdGljcy90eF9lcnJvcnMpIgplY2hvIENBUlJJRVI9IiQoY2F0IGNhcnJpZXIpIgpjZCAvbGliL3VkZXYvcnVsZXMuZApmb3IgciBpbiAqdjRsKi5ydWxlcztkbyB0ZXN0IC1mICIkciIgfHxjb250aW51ZTtlY2hvIFY0TF9JRD0iJChncmVwIC1jICd2NGxfaWQnICIkciIpIjtkb25lCmVjaG8gQ09NUExFVEU9eWVzCg==|base64 -d|timeout 12 sh" 2>&1
$rc=$LASTEXITCODE
"SSH_RC="+$rc
foreach($line in $r){if($line -cmatch '^(GUI|ACTIVE|POLICY|LIMIT|QUEUES|TX_ERRORS|CARRIER|V4L_ID|COMPLETE)=[A-Za-z0-9_:+.-]+$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
```

### WSL Ubuntu 부팅 후 상태 수집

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
extra=[
"""echo FAILED=$(systemctl list-units --failed --no-legend --plain --no-pager |wc -l); for u in e850-platform e850-hdmi-init wpa_supplicant@wlan0 e850-wifi e850-remote-dns e850-tailscaled e850-access; do echo SERVICE=$u:$(systemctl show --value -p ActiveState $u.service):$(systemctl show --value -p Result $u.service); done; systemctl list-units --all 'e850-desktop@*.service' --no-legend --plain --no-pager|awk '{print "GUI="$2":"$3":"$4}'; awk '{n++;if($5!="Live") b++} END {print "LIVE="(n-b)":"n}' /proc/modules; echo TAINT=$(cat /proc/sys/kernel/tainted)""",
"""for n in dss-debug-kinfo debug-kinfo ITMON.0 ITMON@0; do d=/sys/bus/platform/devices/$n; if test -d "$d"; then if test -L "$d/driver"; then echo BOUND=$n; else echo UNBOUND=$n; fi; fi; done; if test -r /sys/kernel/debug/devices_deferred; then awk '{print "DEFER="$1}' /sys/kernel/debug/devices_deferred; fi; find /lib/modules/$(uname -r) -name '*kinfo*.ko*' -printf 'KINFO=%f\\n'; echo KINFO_MODULE=$(test -d /sys/module/debug_snapshot_debug_kinfo && echo Y || echo N); echo ITMON_MODULE=$(test -d /sys/module/exynos_itmon && echo Y || echo N)""",
"""journalctl -k -b -o cat --no-pager |grep -Eio 'Invalid Keep data of ITMON|modalias failure on .*/but_zones|probe of ITMON[^ ]* failed with error -[0-9]+|Unexpected interrupt latency|I/O error|EXT4-fs error|DTP detected|[[:space:]]BUG:|Oops:|kernel panic|thermal shutdown|deferred probe pending|Failed to register cpuidle|regulatory.db is malformed|firmware: failed to load [A-Za-z0-9._/-]+' |sort |uniq -c |awk '{$1=$1;gsub(/ /,"_");print "EVENT="$0}'; echo JOURNAL=$(journalctl -k -b -o cat --no-pager|wc -l)"""]
extra.append("""echo SAMPLES=$(grep -c '^E850_THERMAL_READY_SAMPLE' /run/e850-platform-startup.log);echo HDHASH=$(sha256sum /opt/e850-hdmi-init/startup.py|cut -d" " -f1); echo START=$(sha256sum /opt/e850-platform/startup.py|cut -d" " -f1); echo LOGHASH=$(sha256sum /run/e850-platform-startup.kmsg|cut -d" " -f1);echo LOGSIZE=$(stat -c %s /run/e850-platform-startup.kmsg);echo LAST=$(grep -aE '^[0-9]+,[0-9]+,' /run/e850-platform-startup.kmsg|tail -1|cut -d, -f2)""")
extra.append("""echo MODULES=$(grep -c '^MODULE_LOAD_PASS ' /run/e850-platform-startup.log); echo HDMIPASS=$(grep -c '^AUTONOMOUS_HDMI_INIT_PASS' /run/e850-hdmi-init.log); echo TMU=$(journalctl -b -k --no-pager -o cat|grep -c '^E850_TMU_INIT COMPLETE'); echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); echo WARN=$(journalctl -b -u e850-wifi --no-pager -o cat |grep -c '^WLAN_KMSG_EARLY_MMC_REVIEW'); for z in /sys/class/thermal/thermal_zone*; do echo TEMP=$(cat "$z/type"):$(cat "$z/temp"):$(cat "$z/mode"); done; echo BOOTRO=$(cat /sys/block/mmcblk0boot1/force_ro)""")
extra.append(r"""f=/run/e850-hdmi-init.log;echo READY=$(grep -c '^HDMI_TEMPERATURE ' "$f");echo GOOD=$(grep -c '^BRIDGE_IO .* RC 0' "$f");echo OPS=$(grep -c '^BRIDGE_IO ' "$f");echo WRITES=$(grep -c '^BRIDGE_IO [0-9]* write ' "$f");echo UNIT=$(sha256sum /etc/systemd/system/e850-hdmi-init.service|cut -d" " -f1);tail -n 2 "$f"|sed -E 's/[^a-zA-Z0-9.=-]/_/g;s/^/ENDLOG=/'|cut -c1-127""")
extra.append(r"""if test -f /run/e850-hdmi-init/result.json;then python3 -I -c 'import json; d=json.load(open("/run/e850-hdmi-init/result.json"));assert d["boot"]==open("/proc/sys/kernel/random/boot_id").read().strip(); b=d["bridge"]; print("RESULT=%s:%s:%s:%s:%s:%s:%s:%s"%(b["volatile_programming"],b["writes"],b["transactions"],b["sync_bits"],b["hdmi_mode_bit"],b["hpd_after"],*b["chip_id"]))';else echo RESULT=absent;fi""")
extra.append(r"""for u in e850-platform e850-hdmi-init e850-wifi;do echo TIME=$u:$(systemctl show --value -p ExecMainStartTimestampMonotonic $u.service):$(systemctl show --value -p ExecMainExitTimestampMonotonic $u.service);done;for f in /opt/e850-hdmi-before-804915f/*;do echo OLD=$(sha256sum "$f"|cut -d" " -f1);done; echo HASH=$(sha256sum /run/e850-hdmi-init.log|cut -d" " -f1)""")
extra.append(r"""f=/run/e850-hdmi-init.log; grep '^HDMI_BEFORE_IO ' "$f"|sed -E 's/[^a-zA-Z0-9.=-]/_/g;s/^/CHECK=/'|cut -c1-126; for f in /run/e850-hdmi-init.log /run/e850-hdmi-init/kernel.kmsg /run/e850-hdmi-init/result.json;do if test -f "$f"; then echo EVID=$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);fi;done;echo EMUL=$(cat /sys/kernel/debug/exynos-thermal/emul_call)""")
extra.append(r"""b=/proc/device-tree/acpm_mfd_bus@11A50000;c=$b/aud3004x@07;n=$c/but_zones;echo ORIGIN=$(test -e "$b/but_zones" && echo yes || echo no);echo NEW=$(test -d "$n" && echo yes || echo no);for x in "$n/phandle" "$n/#list-but-cells" "$c/but-zones-list";do echo DATA=$(od -An -v -tx1 "$x"|tr -d ' \n');done;echo SYMBOL=$(tr -d '\0' </proc/device-tree/__symbols__/but_zones);echo BUS=$(test -d /sys/bus/i2c/devices/i2c-8 && echo yes || echo no);echo OV=$(readlink -f /sys/bus/i2c/devices/7-0036/driver/module|xargs basename);echo LINK8=$(find /sys/bus/i2c/devices -name '8-*' |wc -l)""")
extra.append(r"""for u in wpa_supplicant@wlan0 e850-remote-dns e850-tailscaled e850-access e850-wifi;do journalctl --no-pager -b -u "$u.service" -o cat |grep -Eio 'EAP-FAILURE|AUTH-REJECT|DISCONNECTED|SSID-TEMP-DISABLED|NETWORK-NOT-FOUND|EAP-SUCCESS|authenticated DHCP unavailable|no such host|connection refused|timed out|network is unreachable|i/o timeout|failure|WLAN_BOOT_STOP|deauth|TLS: Certificate verification failed|no route to host|cert expired'|sort|uniq -c|awk -v u="$u" '{$1=$1;gsub(/ /,"_");print "NETWORK_EVENT="u":"$0}';done; echo FAILS=$(systemctl list-units --failed --plain --no-legend |awk '{print $1}'|paste -sd: -)""")
extra.append(r"""u=e850-debug-kinfo;for a in ActiveState SubState Result ConditionResult ExecMainStatus UnitFileState;do echo KSTATE=$a:$(systemctl show --value -p "$a" "$u.service");done;echo ONCE=$(journalctl -b -u "$u" --no-pager -o cat | grep -c '^KINFO_REQUEST_ONCE');echo KBOUND=$(journalctl -b -u "$u" --no-pager -o cat |grep -c '^KINFO_BOUND_PASS debug-snapshot-debug-kinfo debug-kinfo'); for d in dss-debug-kinfo debug-kinfo; do echo DRIVER=$d:$(readlink -e /sys/bus/platform/devices/$d/driver |xargs basename);done""")
extra.append(r"""for f in /usr/local/libexec/e850-debug-kinfo.py /etc/systemd/system/e850-debug-kinfo.service /boot/e850-r3-tmu-trial/ov5647.dtb /boot/e850-r3-tmu-trial/ov5647.before-i2c.dtb;do echo DISK=$(basename "$f"):$(stat -c %s "$f"):$(sha256sum "$f"|cut -d" " -f1);done;echo NDEFER=$(wc -l </sys/kernel/debug/devices_deferred);echo UP=$(cut -d. -f1 /proc/uptime)""")
extra.append(r"""for p in /usr/local/libexec/e850-wlan-boot.py /usr/local/libexec/e850-wlan-boot.py.before-progress-f471352925d2;do echo WFILE=$(stat -c %s "$p"):$(sha256sum "$p"|cut -d" " -f1);done;journalctl -b -u e850-wifi --no-pager -o cat|grep -E '^WLAN_(DRIVER_READY|KMSG_SUMMARY|MMC_|BOOT_STOP|KMSG_EARLY_MMC)'|sed -E 's/[^a-zA-Z0-9=_.:-]/_/g;s/^/WLOG=/'|cut -c1-119;echo WW=$(journalctl -b -k --no-pager -o cat|grep -c 'Unexpected interrupt latency');echo EXT4=$(cat /sys/fs/ext4/mmcblk0p24/errors_count); echo IERR=$(journalctl -b -k --no-pager -o cat|grep -Eic 'I/O error|EXT4-fs (error|warning)|JBD2:.*(error|abort)')""")
extra.extend(["set -eu; for f in /boot/e850-r3-tmu-trial/core/exynos_acme.ko /boot/e850-r3-tmu-trial/ov5647.dtb /boot/e850-opp-test/ov5647.dtb /boot/e850-r3-tmu-trial.next-itmon/ov5647.dtb /opt/e850-ov-dvfs-test/fimc-is.ko;do if test -f \"$f\";then echo OBS=$f:$(sha256sum \"$f\"|cut -d\" \" -f1);else echo OBS=absent:$f;fi;done;for q in 0 4;do p=/sys/devices/system/cpu/cpufreq/policy$q;echo OBS=policy$q:$(cat $p/scaling_driver):$(cat $p/scaling_governor):$(cat $p/stats/total_trans):$(wc -l <$p/stats/time_in_state);done","set -eu; echo OBS=module:$(modinfo -n fimc_is 2>/dev/null || echo none); for d in /lib/firmware /vendor/firmware /system/vendor/firmware /data/vendor/camera /vendor/etc/camera /system/etc/firmware /mnt/vendor/firmware;do if test -d \"$d\";then echo OBS=dir:$d;find \"$d/\" -xdev \\( -iname '*ov5647*.bin' -o -iname is_lib.bin -o -iname is_rta.bin -o -iname 'setfile*.bin' \\) -type f -exec sha256sum {} +|awk '{print \"OBS=\"$2\":\"$1}';else echo OBS=absent:$d;fi;done;if test -r /sys/module/firmware_class/parameters/path; then echo OBS=custom:$(wc -c </sys/module/firmware_class/parameters/path);fi;echo OBS=sensor:$(tr -d '\\000' </proc/device-tree/is_sensor_ov5647@36/setfile_name)","set -eu; cd /proc/device-tree/exynos_is@14440000/is_dvfs/table0; python3 -I -c 'import hashlib,pathlib;t={p.name:p.read_bytes() for p in pathlib.Path(\".\").iterdir() if p.name!=\"name\"};print(\"OBS=table\",len(t),hashlib.sha256(b\"\".join(k.encode()+bytes(1)+t[k] for k in sorted(t))).hexdigest(),sep=\":\")';echo OBS=system:$(systemctl is-system-running);for p in xfce4-panel xfdesktop Xtigervnc;do echo OBS=$p:$(pgrep -ixc \"$p\");done;echo OBS=acme_errors:$(journalctl -b -k -o cat --no-pager|grep -c 'failed get cpufreq policy')"])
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
labels=r'(?:OBS|WFILE|WLOG|WW|IERR|DIRECT|CHECK|EVID|EMUL|NETWORK_EVENT|FAILS|KSTATE|ONCE|KBOUND|DRIVER|DISK|NDEFER|UP|ORIGIN|NEW|DATA|SYMBOL|BUS|OV|LINK8|READY|GOOD|OPS|WRITES|UNIT|ENDLOG|RESULT|TIME|OLD|HASH|SAMPLES|HDHASH|START|LOGHASH|LOGSIZE|LAST|TEMP|MODULES|HDMIPASS|TMU|EXT4|WARN|BOOTRO|SERVICE|GUI|FAILED|LIVE|TAINT|BOUND|UNBOUND|DEFER|KINFO|KINFO_MODULE|ITMON_MODULE|EVENT|JOURNAL)=[A-Za-z0-9@_.:/-]{1,128}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,m['LABELS']+'|'+labels,optional_index=3)
res=m['parse'](preflight,rc,stdout,count)
assert res.get('boot_sha256')==boot
res.pop('ipv4',None)
res['details']=[s for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
p=Path.home()/'.local/share/e850-evidence'/('e850-tmu-status-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(res['status'],res['steps'],[s for s in res['details'] if s.startswith(('OBS=','TIME=','FAILED=','WFILE=','WLOG=','WW=','IERR=','KSTATE=','LIVE=','TEMP=','EXT4=','SERVICE=','UNBOUND=','LAST=','LOGHASH=','TAINT=','HDMIPASS=','NEW=','ORIGIN=','WARN=','NDEFER=','EVENT=','BOUND=','LOGSIZE=','GUI=','BOOTRO=','GOOD=','OPS='))])
PY
```

### 비공개 WSL 기동 아카이브 대조 함수

```python
def examine(root):
 with zipfile.ZipFile(root/'restored-service.zip') as z:
  assert z.testzip()==None
  raw=z.read('e850-platform-startup.kmsg')
  r=[(int(l.split(b',')[1]),l.split(b';',1)[-1]) for l in raw.splitlines() if re.match(rb'^\d+,\d+,',l)]
  print(root.name,hashlib.sha256(raw).hexdigest(),len(r))
  for k in (b'E850_TMU_INIT COMPLETE',b'failed to read out thermal zone',b'E850_CAMERA_CORE_READY',b'E850_CAMERA_SENSOR_READY',b'is_resource_open is fail(-11)',b'is_resource_open is fail',b'cannot find cpufreq domain',b'dm_scaler: failed',b'is_sensor_probe(-',b'is_sensor_probe(0)',b'OV5647 bound to sensor instance 1',b'Failed to get power coeff',b'WARNING: CPU:',b'NETDEV WATCHDOG',b'slsi_net_tx_timeout',b'EXT4-fs error',b'Failed to scale frequency',b'CSIS_ERR',b'DTP detected'):
   hits=[i for i,line in r if k in line]
   print(k.decode(),len(hits),hits[:1],hits[-1:])
  for subtype in [True,False]:
   hits=[i for i,line in r if b'is_resource_open is fail(-11)' in line and (b'is_ssx' in line)==subtype]
   print('SSX',subtype,len(hits),hits[:1],hits[-1:])
  print('thermal codes',sorted(set(x.split()[-1].decode() for _,x in r if b'failed to read out thermal zone' in x)))
examine(d)
```

### WSL Ubuntu 비공개 사본 보존

```bash
python3 -I - <<'PY'
from pathlib import Path
import os,runpy,hashlib,tempfile,shutil
c=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
os.umask(0o077)
root=Path.home()/'.local/share/e850-evidence'
assert root.resolve(strict=True)==root and root.stat().st_uid==os.getuid() and root.stat().st_mode&0o077==0
assert shutil.disk_usage(root).free>1024**3
old=Path('/tmp/e850-itmon-pair-7bnqyoow')
pairs={'ports':c['PORT_ROOT'],'opp':c['OPP_ROOT'],'candidate':old/'candidate','current':old/'current'}
inventories={role:c['itmon_pair_files'](src,role) for role,src in pairs.items()}
assert c['itmon_pair_files'](root/'e850-retired-dm-lrzaup_n/candidate','dm')==c['itmon_pair_files'](c['DM_ROOT'],'dm')
out=Path(tempfile.mkdtemp(prefix='e850-verified-profiles-',dir=root))
print('PRIVATE',out.name)
for role,src in pairs.items():
 shutil.copytree(src,out/role)
 assert c['itmon_pair_files'](out/role,role)==inventories[role]
 print('PRESERVED',role,len(inventories[role]),c['PAIR_HASH'][role])
for profile,digest in [('ov5647-xchoe938','4c93d2a8222f42256e8097eb12d84b15a6147a5a4807f2a324da9a394e7b74f4'),('dvs-e3ow9qpc','c05cb1328d0f45e79b0e4f12920670fadf3ce65d0cd89f95dab0ebee224a3a02')]:
 src=Path('/tmp/e850-isplayout-hex3GETR')/profile/'fimc-is.ko'
 dst=out/('inactive-'+profile+'.ko')
 assert c['sha'](src.read_bytes())==digest and src.is_file() and not src.is_symlink()
 shutil.copyfile(src,dst)
 assert c['sha'](dst.read_bytes())==digest
print('INACTIVE 2')
PY
```

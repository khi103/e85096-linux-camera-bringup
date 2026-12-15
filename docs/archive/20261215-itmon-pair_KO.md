# ITMON 부팅 경로와 복구용 파일 대조

7f17df8 기준 [크기 일치 후보](20261215-itmon-fit_KO.md). 시험 파일 두 개를 따로 교체하면 중간 상태에서 조합이 맞지 않을 수 있다. 보드의 현재 부팅 디렉터리에는 OV5647과 DVS 두 구성, 과거 I²C 수정 전 파일까지 있다. **아래 교환 시험은 WSL 임시 폴더에서만 수행했다.** 보드에는 읽기 전용으로 접근했다.

- 대상의 /, /boot, /boot/e850-r3-tmu-trial은 같은 파일시스템이며 root 소유 0755다. /boot 아래 별도 마운트 0개, ext4 오류 0개, 여유 477720576 B. 부팅 폴더는 20개 파일과 core, dvs 두 하위 폴더를 포함해 du -sb 63114100 B다. 최상위 이름·권한·링크와 하위 파일 경로 및 전체 내용 해시를 확인했다. 실제 교환 전에는 같은 boot, 파일 종류·모드·소유자·링크·확장 속성, 공간과 온도, 활성 세션, 복구 입력을 다시 확인해야 한다.
- 원본 묶음의 boot-identity.json과 trial-boot-plan.json은 기존 I²C 수정 전 ov5647.dtb와 일치한다. 현재 파일은 6c888940…이며 이전 e5a9f318…은 ov5647.before-i2c.dtb에 있다. 이력용 JSON을 현재 부팅 입력의 증거로 사용하지 않는다. 활성 U-Boot 환경은 크기와 경로를 사용한다. 새 구성은 두 JSON의 OV5647 DTB와 공통 initramfs 크기, CRC32, SHA256을 후보와 일치시켰다. module-graph.json은 의존성 정보로 남겼다. DVS DTB와 전용 모듈을 보존했지만 공통 initramfs 변경 후 DVS 동작은 검증하지 않았다.
- 20개 모두의 내용과 경로를 일치시킨 개인용 복구 사본과 후보에서 4개 파일만 다르다. 현재 활성 폴더와 별도 후보를 같은 상위 폴더 아래 만들고 모든 파일과 디렉터리를 동기화한 다음 renameat2(RENAME_EXCHANGE)로 교환하고 상위 폴더를 다시 동기화하는 방식을 검토했다. 교환 뒤 원래 경로와 백업의 해시를 각각 대조한다. 돌려놓을 때도 양쪽이 예상과 일치하는 경우만 역교환한다. 모의 시험은 전원 상실, 부팅 불능 시 UART 복구 또는 영구 설치 검증을 포함하지 않는다.
- 관리 환경에서 첫 코드에 [기존 제어기](../../tools/boot-stabilization/e850-ov-functional-trial.py) 절대 경로를 인자로 전달했다. 나머지는 일반 WSL Ubuntu의 python3 -I - 이며 Windows SSH 호출만 live 인자를 덧붙였다. 실험용으로 검증된 파일명과 해시는 [실험 기록](../EXPERIMENT_LOG.md)에 있다. 실제 보드 설치 명령으로 사용하지 않는다.

### WSL 관리 환경에서 동일 부팅과 디렉터리 확인

```python
from pathlib import Path
import os,hashlib,json,re,sys,runpy
os.umask(0o077)
pr=Path.home()/'.local/share/e850-evidence'
r=pr/'e850-platform-boot-4c1dbfce19'
sha=lambda b:hashlib.sha256(b).hexdigest()
def data(name,h):
 p=r/name
 assert p.resolve(strict=True)==p
 b=p.read_bytes()
 assert sha(b)==h
 return b
src=Path(sys.argv[1])
assert sha(src.read_bytes())=='939cf697615d133ff8ed7422747cbbcbbaea37e2566bdbff9b231dd187fb8d65'
ctx=runpy.run_path(str(src))
f,(z,promote,ins,x,mf,new,env)=ctx['context']()
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
boot=json.loads(data('restored-boot.json','7bac1422506d81266e3148b6c0ba75443a2d8a129f8ce0a637003b0fbe4c51ef'))['boot']
import subprocess
cmds=[
"""set -e; p=/boot/e850-r3-tmu-trial; test "$(realpath -e "$p")" = "$p"; stat -c 'DIR=%d:%u:%g:%a' / /boot "$p"; find "$p" -mindepth 1 -maxdepth 1 -printf 'ENTRY=%f:%y:%m:%U:%G:%n:%s\\n'; df -PB1 /boot|awk 'NR==2{print "FREE="$4}'; awk '$5 ~ "^/boot(/|$)" {n++} END {print "SUBMOUNTS="n+0}' /proc/self/mountinfo; cat /sys/fs/ext4/mmcblk0p24/errors_count""",
"""set -e; cd /boot/e850-r3-tmu-trial; for f in ov5647.dtb trial-initramfs.cpio.gz; do test -f "$f" && test ! -L "$f" || exit 6; echo ID=$f:$(sha256sum "$f"|cut -d' ' -f1); done; for p in /boot/e850-r3-tmu-trial.before-itmon /boot/e850-r3-tmu-trial.next-itmon; do test ! -e "$p" && test ! -L "$p" || exit 7; done; echo SLOTS=clear"""]
for cmd in cmds:
 assert len(cmd)<850
 subprocess.run(['bash','-n','-c',cmd],check=True)
assert data('after-boot1-env.complete.bin',sha(env))==env
with (r/'dir-read.log').open('xb') as log:
 a.LOG=log
 assert f.native(m,a,d,expected)==boot
 for cmd in cmds:
  out=m.query(a,'( '+cmd+' )')
  for line in out.splitlines():
   if re.fullmatch(r'(DIR|ENTRY|FREE|SUBMOUNTS|ID|SLOTS)=[A-Za-z0-9.:_/-]+',line):print(line)
 assert f.native(m,a,d,expected)==boot
print('SCAN_OK',sha((r/'dir-read.log').read_bytes()))
```

### 의존성 확인

```python
import tarfile,hashlib,io,json,re
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-autonomous-platform-20261212-013816-9abafe.tar.gz')
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='3df1ce9fa7f96d0acb9d03928bda2a68b5dbdf2749acd4eebef49e479e6bb221'
with tarfile.open(fileobj=io.BytesIO(b)) as t:
 for i in t:
  if not i.isfile() or not i.name.startswith('boot-kit/'):continue
  data=t.extractfile(i).read()
  if i.name.endswith('.json'):
   d=json.loads(data)
   print(i.name,len(data),list(d)[:15],[(x.decode(),data.count(x)) for x in (b'43f55b3e',b'7e9cf420',b'6c888940',b'exynos-itmon',b'initramfs',b'ov5647.dtb',b'dvs.dtb') if x in data])
  elif i.name.endswith('.py'):
   print(i.name,[j for j,l in enumerate(data.splitlines(),1) if re.search(rb'boot-identity|module-graph|trial-boot-plan|trial-initramfs',l)])
```

### 후보 메타데이터 작성과 혼합 반례

```python
import tarfile,hashlib,io,json,re
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-autonomous-platform-20261212-013816-9abafe.tar.gz')
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='3df1ce9fa7f96d0acb9d03928bda2a68b5dbdf2749acd4eebef49e479e6bb221'
with tarfile.open(fileobj=io.BytesIO(b)) as t:
 names=['boot-identity.json','trial-boot-plan.json','module-graph.json']
 blobs=[t.extractfile('boot-kit/'+k).read() for k in names]
import os,zlib,ctypes,tempfile
os.umask(0o077)
root=Path('/tmp/e850-itmon-fit-xp673q69')
before,plan,graph=map(json.loads,blobs)
def ident(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),crc32='%08x'%zlib.crc32(b))
assert [len(b) for b in blobs]==[613,1039,39602]
print('old',*[ident(b)['sha256'] for b in blobs])
assert b'7e9cf420' not in blobs[2]
assert len(plan['load'])==3
files=['ov5647.dtb','trial-initramfs.cpio.gz']
ids=['2dec595916388d5bb35f50b2722032801d1e0eefeafcb58130e4126405222d64','ffdfc0a2ec272877f6b208c1ea1d08765da8d53d8cf1588928e46d0938ce1088']
for n,h in zip(files,ids):
 item,=[q for q in plan['load'] if q['path']=='/boot/e850-r3-tmu-trial/'+n]
 assert all(item[k]==v for k,v in before[n].items())
 obj=ident((root/n).read_bytes())
 assert obj['bytes']==item['bytes'] and obj['sha256']==h
 item.update(obj)
 before[n]=obj
new=[]
for n,old,obj in zip(names[:2],blobs[:2],[before,plan]):
 b=json.dumps(obj,indent=2).encode()
 assert len(b)==len(old) and json.loads(b)==obj
 new.append(b)
def check(pair):
 a,b=map(json.loads,pair)
 for q in b['load']:
  n=Path(q['path']).name
  assert all(q[k]==v for k,v in a[n].items())
  if n in files:assert a[n]==ident((root/n).read_bytes())
 assert a['dvs.dtb']==json.loads(blobs[0])['dvs.dtb']
check(new)
for pair in [(new[0],blobs[1]),(blobs[0],new[1])]:
 try:check(pair)
 except AssertionError:continue
 raise RuntimeError('mixed metadata accepted')
with tempfile.TemporaryDirectory(prefix='itmon-exchange-') as d:
 a=Path(d)/'active'
 b=Path(d)/'backup'
 for folder,values in [(a,blobs[:2]),(b,new)]:
  folder.mkdir()
  for n,v in zip(names,values): (folder/n).write_bytes(v)
 swap=ctypes.CDLL(None,use_errno=True).renameat2
 for x,y in [(new,blobs[:2]),(blobs[:2],new)]:
  assert swap(-100,os.fsencode(a),-100,os.fsencode(b),2)==0
  for folder,values in [(a,x),(b,y)]:
   assert [z.read_bytes() for z in [folder/n for n in names[:2]]]==values
print('WSL_METADATA_SWAP_RETURN_OK')
for name,data in zip(names,new):
 with (root/name).open('xb') as f:f.write(data)
 print(name,ident(data))
check([(root/n).read_bytes() for n in names[:2]])
```

### Windows 일반 사용자 SSH로 실제 보드 대조

```python
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
cmd="""set -eu
p=/boot/e850-r3-tmu-trial
test "$(realpath -e "$p")" = "$p"
cd "$p"
test "$(stat -c %d .)" = "$(stat -c %d /)"
test "$(id -u)" -ge 1000
test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0
test -z "$(find . -xdev -mindepth 1 \\( ! -user root -o ! -group root -o -perm /022 -o ! \\( -type f -o -type d \\) -o \\( -type f -links +1 \\) \\) -print -quit)"
for n in ov5647.dtb trial-initramfs.cpio.gz boot-identity.json trial-boot-plan.json module-graph.json dvs.dtb ov5647.before-i2c.dtb;do
 test -f "$n"
 sha256sum "$n"
done
find . -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum
find . -type f -printf . |wc -c
du -sb . |cut -f1
"""
subprocess.run(['bash','-n','-c',cmd],check=True)
if sys.argv[1]=='dry':sys.exit()
result=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','ConnectTimeout=6','-F',cfg,'e850',cmd],capture_output=True,timeout=24)
print('rc',result.returncode,'stderr',len(result.stderr),'denied',b'Permission denied' in result.stderr)
for line in result.stdout.decode().splitlines():
 if re.fullmatch(r'[a-f0-9]{64}  [-A-Za-z0-9.]+|[0-9]+',line):print(line)
```

### 전체 원본 재구성과 교환·복구

```python
import tarfile,hashlib,io,json,re
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-autonomous-platform-20261212-013816-9abafe.tar.gz')
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='3df1ce9fa7f96d0acb9d03928bda2a68b5dbdf2749acd4eebef49e479e6bb221'
import os,ctypes,subprocess,tempfile,runpy
os.umask(0o077)
sha=lambda b:hashlib.sha256(b).hexdigest()
root=Path('/tmp/e850-itmon-fit-xp673q69')
with tarfile.open(fileobj=io.BytesIO(b)) as t:
 old={m.name[9:]:t.extractfile(m).read() for m in t if m.name.startswith('boot-kit/') and m.isfile()}
assert len(old)==19 and all('..' not in k and not k.startswith('/') for k in old)
c=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
old['ov5647.before-i2c.dtb']=old['ov5647.dtb']
old['ov5647.dtb']=c['compact_metadata']((Path.home()/'.local/share/e850-evidence/e850-ov-i2c-only-8354f6xn/ov5647-metadata-only.dtb').read_bytes())
def seal(files):
 return sha(''.join(sha(files[k])+'  ./'+k+'\n' for k in sorted(files)).encode())
print('before',seal(old))
assert seal(old)=='40351bd58eae8ce5d8560406e07842cc29d463f0a05278ae0be05405dcdfc2ac'
new=old.copy()
for k in ['ov5647.dtb','trial-initramfs.cpio.gz','boot-identity.json','trial-boot-plan.json']:
 new[k]=(root/k).read_bytes()
assert sum(old[k]!=new[k] for k in old)==4
out=Path(tempfile.mkdtemp(prefix='e850-itmon-pair-',dir='/tmp'))
print('after',seal(new),out)
a=out/'current'
b=out/'candidate'
def ensure(d,items):
 assert {str(k.relative_to(d)):k.read_bytes() for k in d.rglob('*') if k.is_file()}==items
 assert not any(k.is_symlink() or (k.is_file() and k.stat().st_nlink!=1) for k in d.rglob('*'))
for folder,images in [(a,old),(b,new)]:
 folder.mkdir()
 for k,data in images.items():
  f=folder/k;f.parent.mkdir(exist_ok=True)
  with f.open('xb') as w:
   w.write(data);w.flush();os.fsync(w.fileno())
 ensure(folder,images)
def syncdir(p):
 fd=os.open(p,os.O_DIRECTORY|os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
for q in (a,b):
 for d in (q/'core',q/'dvs',q):syncdir(d)
syncdir(out)
swap=ctypes.CDLL(None,use_errno=True).renameat2
for x,y in [(new,old),(old,new)]:
 assert swap(-100,os.fsencode(a),-100,os.fsencode(b),2)==0
 syncdir(out)
 ensure(a,x);ensure(b,y)
print('WSL_PAIR_FULL_ROUNDTRIP_OK')
```

# OV5647 저장 부팅의 USB 의존성과 초기 온도 검사

기준 [14f5cc0](https://github.com/khi103/e85096-linux-camera-bringup/commit/14f5cc0). [실기기 일반 부팅](20261216-ov-fit-trial_KO.md)의 initramfs bf3c887b…와 SSH로 받은 기동 로그 e850-default-start-4vzfrxob c453ae67…를 대조했다. 현재 부팅 31208d08…에서 전원·케이블·보드 파일·서비스·Windows 뷰어를 변경하지 않았다. 아래 WSL 명령은 해당 실험의 비공개 입력을 사용하는 보관 기록이다. 신규 설치에 과거 사용자 디렉터리나 이 보드의 파일시스템 UUID를 요구하지 않는다.

## 초기 동작 순서

1. /init은 e850.stage1=storage를 선택하고 base를 적재한 뒤 bin/stage1-storage로 넘어간다. USB 조립은 bin/stage1-load usb 다음 bin/stage1-usb --setup-only를 사용한다.
2. bin/stage1-usb는 인자를 REQUESTED_MODE에 저장하고 UDC와 Exynos OTG probe 완료, 드라이버 연결 및 b_idle을 확인한다. ACM을 바인딩하고 vbus 계획을 적재한다. ttyGS0인지 확인한 뒤 148행에서 성공 종료한다. 호스트의 configured를 기다리는 코드는 151행 이후다. 오류 시의 recover 루프에서 사용하는 ACM 복구 조건은 유지된다. VBUS 보조 드라이버의 논리 이벤트 자체로 실제 케이블 유무를 판정하지 않는다.
3. USB 모듈과 초기화 자체는 여전히 필수다. 이번 코드 대조로 물리적으로 케이블을 분리한 시험을 통과 처리할 수 없다. core → mmc → ext4 검증 → RTC 확인 → 마운트 인계와 프로필 검사 → systemd 순이다. 기존 initramfs 내부의 “single-boot” 주석은 처음 작성 당시의 설명이다. 저장 경로 승격 뒤에는 동일 파일이 정상 부팅에도 실행된다.
4. stage1-load는 /proc/modules를 대조해 이미 올라온 모듈만 건너뛴다. 실제 base 34+0, usb 2+24, vbus 1+24, mmc 5+9에서 앞은 새 적재, 뒤는 중복 건너뛰기 수다. core 5개와 PMIC RTC 1개를 포함하면 initramfs에 48개가 있다. [각 파일의 순서·직접 의존성·길이·해시](../../initramfs/ov5647/early-modules.tsv)를 현재 77개 전체 모듈 수와 구별한다. RTC는 별도 insmod와 시간 복원 로그로 판정했다. deps가 비었다고 DT 및 내장 드라이버 의존성이 없다는 뜻은 아니다.

## 저장본과 수정 후보

초기 검사인 e850-r3-core/core.sh는 저장본에서 LITTLE0와 LITTLE1만 세 차례 70000 m°C 미만인지 확인했다. 일반 기동 로그의 실제 순서쌍은 41000/40000, 42000/42000, 42000/42000이다. G3D probe의 센서 수 로그는 온도 표본이 아니다. 초기 드라이버 등록 중 -22가 발생할 수 있으며 exynos_tmu_v2.c의 exynos_get_temp는 데이터, 읽기 함수 또는 enabled 조건이 맞지 않으면 -EINVAL을 반환한다. 이후 값의 유효성은 별도로 검증해야 한다.

[수정 소스](../../initramfs/ov5647/e850-r3-core/core.sh)와 [차이](../../tools/boot-stabilization/ov-early-thermal.patch)는 각 구간에서 LITTLE0·LITTLE1·G3D를 하나씩만 허용하고 5000 이상 76000 미만, 오류 대체값 10000 제외, mode enabled를 요구한다. TMU trip과 냉각 장치, DVFS, 모듈 적재 순서, 커널 이상 검출과 원래 복구본을 바꾸지 않았다. debugfs가 아직 없는 초기 단계에는 Debian에서만 가능한 검사를 추가하지 않는다. 실제 보드에서 새 G3D 초기 표본을 검증해야 한다.

- 실제 31208d08…의 초기 스크립트는 123ee255…이고 저장된 initramfs는 bf3c887b…다. Debian 프리뷰의 76°C 정책과 별도다.
- WSL 사본 e850-early-ov-edrqir5b에서 core.sh 5035 B dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c, trial-initramfs.cpio.gz 2764600 B b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643, CRC32 8a763079. 내용 130개와 종료 레코드 중 스크립트 한 개만 변경됐다. 보드 기동·설치 미실시.
- 실제 적용 전에는 FTDI·ACM과 원본 복귀 경로, 저장 공간, 부팅 파일과 환경을 다시 확인한다. 초기 G3D가 유효하지 않거나 core에서 중단되면 기본 구성을 변경하지 않는다. 보드에서 20개 구성을 교체하려면 외부 core/core.sh와 두 명세도 함께 대조한다. 직전 여유 264304 KiB에서 256 MiB를 남기면 2160 KiB뿐이므로 2764600 B를 기존 디렉터리에 그대로 추가하지 않는다. 원본·복구본 삭제, 수동 단일 파일 교체 또는 전원 차단을 하지 않는다.

## 정상 종료 판정 준비

기존 종료용 파일은 다른 부팅 식별자와 모듈에 묶여 있다. 본문 마지막 명령은 실제 기본 기동 후 설치된 새 프리뷰 소스와 현재 기동 로그에 한해 기존 사전 검사와 수신 전용 코드의 변경을 WSL 메모리에서 컴파일한다. 대상 전달이나 전원 요청은 없다. 예전 정상 종료 UART의 네 표식과 누락·패닉·부트로더 재진입 반례를 확인한다. 실제 종료는 사용자가 보드 앞에 돌아온 후에만 현재 작업, 세션, 냉각과 복구 준비를 다시 확인하고 진행한다. 새 온도 후보에 이 버전의 종료 검사를 재사용하지 않는다.

### 설치본 분기와 USB 준비 순서 확인

WSL Ubuntu · SHA256 `12ce0dcfd0ddc3bdb1e520645b645c3c2f414ef7e20a6f72a4f04090d8125818`

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,runpy,re
p=Path.home()/'.local/share/e850-evidence/e850-inactive-ov-boot-d0pw7qqo/trial-initramfs.cpio.gz'
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356'
m=runpy.run_path('tools/boot-stabilization/e850-preserve-boot-core.py')
e,files=m['cpio_entries'](b)
print(len(e))
for name,blob in files.items():
 if blob[:2]==b'#!' or name=='init':
  print(name,len(blob))
  for i,s in enumerate(blob.decode().splitlines(),1):
   if re.search(r'USB|ACM|ttyGS|ttySAC|/udc/|gadget|CONFIGURED|\.sh|stage1|vb[uU]s|\/opt\/',s,re.I):print(i,s[:166])
PY
```

### 초기 적재 순서와 모듈 메타데이터 대조

WSL Ubuntu · SHA256 `fbcccdddc898086447dea13d9921a823dd7621c7363e1a08e66e2d069d7f396a`

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,runpy,re
p=Path.home()/'.local/share/e850-evidence/e850-inactive-ov-boot-d0pw7qqo/trial-initramfs.cpio.gz'
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356'
m=runpy.run_path('tools/boot-stabilization/e850-preserve-boot-core.py')
e,files=m['cpio_entries'](b)
import tempfile,subprocess as sp
sha=lambda b:hashlib.sha256(b).hexdigest()
assert len(e)==130
k=(Path.home()/'.local/share/e850-evidence/e850-default-start-4vzfrxob').read_bytes()
assert sha(k)=='c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be'
base=Path('initramfs/recovery-stage1')
assert files['bin/stage1-load']==(base/'bin/stage1-load').read_bytes()
output=Path('initramfs/ov5647')
names={}
groups={}
loaded=[]
def add(n,p,g):
 if n in names:
  assert names[n]==p
 else:
  assert p in files and p not in names.values()
  names[n]=p;groups[n]=g
for g in ('base','usb','vbus','core','mmc','rtc'):
 if g=='core':
  sc=files['e850-r3-core/core.sh']
  for n in re.findall(rb'(?:^|[ ;])load ([a-z0-9_]+)',sc,re.M):
   add(n.decode(),'e850-r3-core/modules/'+n.decode()+'.ko',g)
  assert len(names)==42
  loaded.extend(x.decode() for x in re.findall(rb';E850_CORE LOAD (\w+)',k))
 elif g=='rtc':
  p='bin/e850-rtc-s2mpu12.ko'
  n,=re.findall(rb'\x00name=(\w+)\x00',files[p]);add(n.decode(),p,g)
  assert b'EARLY RTC RESTORED:' in k
  loaded.append(n.decode())
 else:
  path='etc/stage1/'+g+'.plan'
  assert (base/path).read_bytes().replace(b'5.10.157-g3b6b9ca51034-dirty',b'5.10.157-debian-r3-g3b6b9ca51034-dirty')==files[path]
  for line in files[path].decode().splitlines():
   n,p=line.split()
   add(n,p.removeprefix('/'),g)
  records=k.split(b'[stage1-loader] BEGIN '+g.encode()+b'\n',1)[1].split(b'[stage1-loader] END '+g.encode()+b':',1)[0]
  loaded.extend(x.decode() for x in re.findall(rb'\[stage1-loader\] OK: (\w+)',records))
assert len(names)==48 and set(names.values())=={n for n in files if n.endswith('.ko')}
assert loaded==list(names),(len(loaded),next(((n,m) for n,m in zip(loaded,names) if n!=m),'-'))
rows=['order\tgroup\tmodule\tdepends\tbytes\tsha256\tpath']
with tempfile.TemporaryDirectory() as tmp:
 seen=set()
 for i,(n,p) in enumerate(names.items(),1):
  path=Path(tmp)/'input.ko';path.write_bytes(files[p])
  def info(k):return sp.check_output(['/usr/sbin/modinfo','-F',k,path],text=True).strip()
  assert info('name')==n and info('vermagic').split()[0]=='5.10.157-debian-r3-g3b6b9ca51034-dirty'
  deps=info('depends').replace('-','_')
  assert not deps or set(deps.split(','))<=seen,(n,deps)
  seen.add(n)
  rows.append('\t'.join([str(i),groups[n],n,deps or '-',str(len(files[p])),sha(files[p]),p]))
out=output/'early-modules.tsv'
text='\n'.join(rows)+'\n'
if out.exists():assert out.read_text()==text
else:
 with out.open('x') as f:f.write(text)
print('EARLY',len(rows)-1,sha(out.read_bytes()))
PY
```

### 기존 CPIO 함수와 압축 방법을 사용한 WSL 별도 후보 조립

WSL Ubuntu · SHA256 `090917cdfbe323ad4fb370b989527a8cb1004797b7ba831409ee8e47b0a2ef83`

```bash
python3 -I - <<'PY'
import runpy, gzip, hashlib, pathlib, tempfile, subprocess as sp, os, zlib, json
P=pathlib.Path
def sha(b):return hashlib.sha256(b).hexdigest()
d=P.home()/'.local/share/e850-evidence'
prev=d/'e850-inactive-ov-boot-d0pw7qqo/trial-initramfs.cpio.gz'
old=prev.read_bytes()
assert sha(old)=='bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356'
r=runpy.run_path('tools/debian-rootfs/e850-fix-storage-initramfs.py')
before=r['parse'](gzip.decompress(old))
key='e850-r3-core/core.sh'
f={x[0]:x[3] for x in before}
new=(P('initramfs/ov5647')/key).read_bytes()
assert sha(f[key])=='123ee2558fb2a016087a553992491448b9ec5a9bf9e3dc5a94065656a32f76d4'
assert sha(new)=='dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c'
patch=P('tools/boot-stabilization/ov-early-thermal.patch').read_bytes()
assert sha(patch)=='eb06773cfc3c9119427bfaf08b9d9d636ab9b860ddedbf506f3d0700268a0b6d'
with tempfile.TemporaryDirectory() as t:
 p=P(t)/key;p.parent.mkdir()
 p.write_bytes(f[key])
 sp.run(['patch','-p1','-F0','--batch','--forward'],cwd=t,input=patch,check=True)
 assert p.read_bytes()==new
 sp.run(['sh','-n',p],check=True)
raw=r['encode']([(n,name,mode,new if n==key else blob) for n,name,mode,blob in before])
after=r['parse'](raw)
assert len(before)==len(after)==131
for a,b in zip(before,after):
 if a[0]!=key:assert a==b
 else:
  meta=a[2].copy();meta[6]=len(new)
  assert b[:2]==a[:2] and b[2]==meta and b[3]==new
print('cpio_one_change',len(raw),sha(raw),flush=True)
c=sp.run(['/usr/bin/pigz','-n','-11','-I','1','-p','2','-c'],input=raw,capture_output=True,check=True,timeout=180,env={'PATH':'/usr/bin:/bin'})
assert not c.stderr and 0<len(c.stdout)<=len(old)==0x2a2f38
result=c.stdout.ljust(len(old),b'\0')
assert gzip.decompress(result)==raw==sp.check_output(['gzip','-dc'],input=result)
root=P(tempfile.mkdtemp(prefix='e850-early-ov-',dir=d))
os.umask(0o077)
for name,data in [('core.sh',new),('trial-initramfs.cpio.gz',result)]:
 with (root/name).open('xb') as out:out.write(data)
 assert (root/name).read_bytes()==data
 print(root.name,name,len(data),sha(data),'%08x'%zlib.crc32(data))
PY
```

### 제공된 ARM64 BusyBox의 sh에서 경계와 오류 시험

WSL Ubuntu · SHA256 `c11a833634cda23ad4416d8601dafd40e732329efcf6d7f58a5cc3754f204310`

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,runpy,re
p=Path.home()/'.local/share/e850-evidence/e850-inactive-ov-boot-d0pw7qqo/trial-initramfs.cpio.gz'
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356'
m=runpy.run_path('tools/boot-stabilization/e850-preserve-boot-core.py')
e,files=m['cpio_entries'](b)
import subprocess as sp, tempfile, os
qemu='/usr/bin/qemu-aarch64-static'
old=files['e850-r3-core/core.sh']
new=Path('initramfs/ov5647/e850-r3-core/core.sh').read_bytes()
assert hashlib.sha256(new).hexdigest()=='dffcbba53a2ebefc8eadecc466ae0a13892196d782693e6d3aef995ada87688c'
for name in ['bin/stage1-usb','bin/stage1-storage','init']:
 sp.run(['/bin/sh','-n'],input=files[name],check=True)
u=files['bin/stage1-usb']
assert b'/bin/stage1-usb --setup-only || hold' in files['bin/stage1-storage']
assert u.index(b'REQUESTED_MODE=')<u.index(b'set -- /sys/class/udc/*')<u.index(b'if [ "$REQUESTED_MODE" = "--setup-only" ]')<u.index(b'exit 0\nfi\n\nlog "Waiting for USB host configuration"')
k=(Path.home()/'.local/share/e850-evidence/e850-default-start-4vzfrxob').read_bytes()
assert hashlib.sha256(k).hexdigest()=='c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be'
assert k.index(b'Exynos OTG probe synchronized')<k.index(b'ACM setup complete; no host wait')<k.index(b'E850_CORE LOAD ems')<k.index(b'Handing PID1 to /sbin/init')
for boot in [old,new]:
 assert boot.count(b'\nthermal\n')==3
 assert boot.split(b'\nif [ ! -d /sys/module/freq_qos_tracer ')[1]==old.split(b'\nif [ ! -d /sys/module/freq_qos_tracer ')[1]
saved=[int(x) for x in re.findall(rb'E850_CORE TEMP LITTLE[01] (\d+)',k)]
assert len(saved)==6
cases=[('actual-cpu%d'%i, saved[i:i+2]+[43000],True) for i in (0,2,4)]
cases+= [('normal',[5000,70000,75999],True),('disabled',[41000]*3,False),('absent',[41000]*2,False),('duplicate',[41000]*3,False),('malformed',[40000,41000,'q'],False),('unknown',[41000]*3,False)]
for i in range(3):
 for v in (4999,10000,76000,81000):
  a=[42000]*3;a[i]=v;cases.append((str(i)+'-'+str(v),a,False))
with tempfile.TemporaryDirectory() as t:
 d=Path(t);bb=d/'busybox';bb.write_bytes(files['bin/busybox']);bb.chmod(0o700)
 sp.run([qemu,bb,'sh','-n'],input=new,check=True)
 def check(script,name,ts,ok):
  root=d/(name+'-'+str(len(script)));root.mkdir()
  for i,v in enumerate(ts):
   z=root/('thermal_zone%d'%i);z.mkdir()
   typ=['LITTLE0','LITTLE1_THERMAL','G3D_THERMAL'][i]
   if name=='duplicate' and i==2:typ='LITTLE0'
   if name=='unknown' and i==2:typ='unknown'
   for f,a in [('type',typ),('mode','disabled' if name=='disabled' and i==2 else 'enabled'),('temp',v),('trip_point_1_temp',76000)]:
    (z/f).write_text(str(a)+'\n')
  fn=script.decode().split('\nthermal(){')[1].split('\n}')[0]
  src='set -eu\nsay(){ echo "$*"; }\nfail(){ echo "$*"; exit 1; }\ncheck_log(){ :; }\nthermal(){'+fn.replace('/sys/class/thermal/',str(root)+'/')+'\n}\nthermal\n'
  r=sp.run([qemu,bb,'sh'],input=src,text=True,capture_output=True,env={'PATH':'/usr/bin:/bin'},timeout=8)
  assert not r.stderr and (r.returncode==0)==ok and (r.stdout.count('TEMP ')==3 if ok else 'thermal_' in r.stdout),(name,r)
 for x in cases:check(new,*x)
 check(old,'prior70',[70000,41000,42000],False)
print('BUSYBOX',hashlib.sha256(files['bin/busybox']).hexdigest(),'tests',len(cases)+1)
PY
```

### 실행하지 않는 종료 경로 컴파일과 과거 수신 기록 대조

WSL Ubuntu · SHA256 `eedfcfc82b48b8386a5c11af7a980c05e85107d5d5279eea70d3215bc8ac33c7`

```bash
python3 -I - <<'DRY'
from pathlib import Path as P
import ast,hashlib,subprocess as sp,runpy,json,re,sys,os,zipfile
sha=lambda b:hashlib.sha256(b).hexdigest()
def block(n,h):
 source=P('docs/archive/20261216-ov-fit-trial_KO.md').read_text()
 b=source.split('### '+n+'\n')[1].split("```bash\n",1)[-1].split("```")[0]
 assert sha(b.encode())==h
 return b
def once(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
archive=block('별도 20개 구성 조립 요청','4c4ec9b714b590b1402c62a29761c23fe2e8e0b41b8b3d4c3b24f0bc57b9619c')
prefix=archive.split("pair live <<'PY'\n")[1].split("packed=base64")[0]
ctx=dict(runpy=runpy,sys=sys,json=json,hashlib=hashlib,os=os)
exec(prefix[prefix.index('import base64,gzip'):],ctx)
assert sha(ctx['code'].encode())=='4b25073fa85fc7b8cc68f1492328ee2886b74dfd274af49773a8c4f7a1c463c5'
pr=ctx['pr']
pr=once(pr,'9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82','31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819')
pr=once(pr,'c4ca9b9cbeb977dddb8bce1b39d581277741b6a742575a874c78985aa82e34ae','287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9')
pr=once(pr,'95d2fc536525e1be26eb5d350518a5d6215acd585742716f80ebeff65b1c071b','c453ae6799482732f66f4e4b22ce42a60b635a0ee5e5f02297bb1ac9cdb8e8be')
pr=once(pr,'self.last>1994','self.last>1993')
pr=once(pr,"sys.argv[1] in ['stage','switch','normal']","sys.argv[1]=='normal'")
pr=once(pr," if sys.argv[1]=='stage':need({x.name for x in peer.iterdir()}=={'ov5647.dtb','trial-initramfs.cpio.gz'},'peer inventory')"," need(P('/run/e850-camera/preview.sock').is_socket() and not P('/run/e850-camera/latest').exists(),'preview busy')")
pr=pr[:pr.index(" if sys.argv[1]=='stage':")]+""" both()
 guard()
 idle()
 drain()
"""+pr[pr.index(" need(sys.argv[1]=='normal','not normal')"):]
pr=pr.replace("sys.argv[1]=='normal'","sys.argv[1]=='onsite-off'")
pr=once(pr,"s.run(['systemctl','reboot']","s.run(['systemctl','poweroff']")
pr=once(pr,'ORDERLY_REBOOT_REQUEST','ORDERLY_POWEROFF_REQUEST')
compile(pr,'offline_only','exec')
assert all(x not in pr for x in ('reboot','do_switch','assemble(','renameat2','saveenv','os.replace'))
assert pr.count("'poweroff'")==1 and pr.index(' both()\n guard()')<pr.index("'poweroff'")
assert ctx['dest']['trial-initramfs.cpio.gz'].startswith('bf3c887b') and ctx['orig']['trial-initramfs.cpio.gz'].startswith('f58a2acd')
print('REVIEW_ONLY',len(pr),sha(pr.encode()))
uart=block('저장 환경 정상 재부팅과 송신 없는 UART 관측','3a7403e802ab07ee862165686626d46babe90bacecaeed06f6bd452824ca3a00').split("<<'OUTER'\n")[1].split('\nOUTER')[0]
tree=ast.parse(uart)
body=ast.literal_eval(next(v.value for v in tree.body if isinstance(v,ast.Assign) and v.targets[0].id=='body'))
assert all(x not in body for x in ('a.send(','a.command(','m.uart_gate('))
old=body[body.index(' text=a.read_uart(fd,240'):body.index("with (result/'progress.log')")]
new=""" text=a.read_uart(fd,240,lambda v:cold.shutdown_evidence(v) or 'Kernel panic' in v)
 assert cold.shutdown_evidence(text) and 'Kernel panic' not in text and 'U-Boot 2026' not in text
 signal('ORDERLY_POWEROFF_OBSERVED')
"""
rx=once(body,old,new)
rx=once(rx,'9f5f3ace3319f2dfee7798d132fefdb63d1694055d45017960f4a6163d51df82','31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819')
rx=once(rx,'RECONNECT_PENDING','OFF_EVIDENCE_PENDING')
rx=once(rx,'e850-ov-autoboot-','e850-ov-poweroff-')
compile(rx,'passive_only','exec')
source=P('tools/boot-stabilization/e850-cold-platform.py').read_text()
fn=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='shutdown_evidence')
import types
cold=types.ModuleType('cold')
exec(ast.get_source_segment(source,fn),cold.__dict__)
p=P('/mnt/c/Users/Public/e850-wifi-cold-power-off-20261215-135007-d96483627ed0.zip')
assert sha(p.read_bytes())=='7b6b8eed6d054e0aeba35dcdc172890c6f4d095027389ea07408f28314231ecb'
with zipfile.ZipFile(p) as z:
 assert z.testzip()==None
 raw=z.read('uart.log')
assert sha(raw)=='1bc52d1b41a01468e094a93fe01eb0bef9248aa40ef0bd572800f0042d08cc0d'
text=raw.decode('ascii','replace').replace('\r','').replace('\0','')
def check(sample):
 seen=[]
 def read(fd,timeout,stop):
  stop(sample)
  return sample
 env=dict(a=types.SimpleNamespace(read_uart=read),fd=None,signal=seen.append,cold=cold)
 try:exec('if True:\n'+new,env)
 except AssertionError:return False
 return seen==['ORDERLY_POWEROFF_OBSERVED']
assert check(text)
for w in ("Remounting '/' read-only",'All filesystems unmounted.','systemd-shutdown[1]: Powering off.','reboot: Power down'):
 assert not check(text.replace(w,''))
for s in ('Kernel panic','U-Boot 2026'):assert not check(s+text)
print('UART_REPLAY',sha(rx.encode()),'7 cases')
DRY
```

## 보드를 변경하지 않는 일회 RAM 시험 준비

2026-12-16 20:22 KST. 실물 전원·UART·부팅을 조작하지 않았다. 현재 설치본과 후보는 둘 다 2764600 B라서 크기만으로 식별할 수 없다. 별도 eMMC 배치 없이 현장에서 검토할 순서는 다음과 같다.

1. 실제 부팅 ID·온도·보호·저장 상태·유휴·복구와 FTDI 수신을 다시 확인한다. 새 카운트다운과 새 프롬프트에서만 제어한다. 저장 환경을 변경하지 않는다.
2. 활성 경로의 Image-r3, ov5647.dtb, trial-initramfs.cpio.gz의 CRC32는 순서대로 7ab0f2cf, a9438ca7, f004e89e다. 이전 시험용 폴더를 읽지 않는다. DTB에 이미 적용된 LDO24 속성은 읽어서 확인한다. [일반 부팅 전의 RAM 시험](20261216-ov-fit-trial_KO.md)과 같은 방식이다.
3. 위 검사를 모두 통과한 경우에만 후보 b6609ba6…를 RAM 0x8c300000에 YMODEM으로 한 번 전송할 수 있다. 후보 CRC32는 8a763079다. 크기·주소·응답·CRC가 다르거나 송신이 중단되면 booti 금지, 재송신과 강제 재시작 금지다. 기존 eMMC 기본 파일의 무결성과 복귀 경로를 재확인한다.
4. 실제 기동 시 LITTLE0, LITTLE1, G3D 값 세 묶음과 STOP 부재, 저장소 인계, Debian과 원격 서비스 기동을 확인해야 한다. 두 시험은 분리된 호스트 검증이다. 실기기 전환 제어기 전체와 RAM 기동은 미실시다. 이 명령은 설치 방법이 아니다.

### R143 가상 직렬 전송

기존 대역의 입력과 CRC를 교체했다. 전송 시 파일명은 기존 송신기가 정하는 acm-initramfs.cpio.gz다. sb와 가상 수신기 사이의 실제 바이트, 블록 CRC16과 종료 확인, 텍스트 복귀, CRC32, booti 문자열과 터미널 속성 복원을 확인했다. 현재 저장본을 후보로 잘못 준 경우와 전송 반례 9개, 기동 순서 반례 5개를 거부했다. 여기서는 i2c_loaded를 대역으로 교체한다. 이 블록의 g를 실제 전송에 쓰지 않는다.

WSL Ubuntu · SHA256 `b763020b0ba5d7f2788cafdfa4fef0b0c9b858d267d96e4110a5d4b24e6caa39`

```bash
timeout 35 python3 -I - <<'OUTER'
from pathlib import Path
import inspect,hashlib,zlib,runpy
sha=lambda b:hashlib.sha256(b).hexdigest()
doc=Path('docs/archive/20261216-acm-ep0_KO.md').read_bytes()
assert sha(doc)=='73cd29836f5234d13cd5963f1c6acfd2d963e241cc582bc9f2e30a073b2601ae'
fixture=doc.decode().split('a1942457cfa38e0eb6904ebc67ceb055e5d0d669d86d5b698e39bb717586a22d',1)[1].split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
D=Path('tools/boot-stabilization')
controller=D/'e850-ov-functional-trial.py'
assert sha(controller.read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
assert sha((D/'e850-auto.py').read_bytes())=='d662d4e6d0924c2567f3f4e650dc8d049ea17b1d18fc77ce11b02b2aaffb160c'
ns=runpy.run_path(str(controller))
g=ns['acm_external_start'].__globals__.copy()
prev='41d7abe4ef1a0d2b9c9d0de5ea2e8b98da5fd746e87d77fc268cf3fe2e7fcab2'
new='b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
def adapt(s):
 return s.replace(prev,new).replace('2a3bed','2a2f38').replace('217d1497','8a763079')
base=Path.home()/'.local/share/e850-evidence'
orig=base/'e850-inactive-ov-boot-d0pw7qqo'
for p,h,crc in [(orig/'trial-initramfs.cpio.gz','bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356','f004e89e'),(orig/'ov5647.dtb','30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af','a9438ca7'),(Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1','7ab0f2cf')]:
 data=ns['checked'](p,h,46926148)
 assert zlib.crc32(data)==int(crc,16)
assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','f004e89e')}
for name in ('i2c_loaded','acm_payload','acm_loady','acm_ram_trial','acm_external_start'):
 exec(adapt(inspect.getsource(ns[name])),g)
 assert g[name].__globals__ is g
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
assert len(data)==46926148
try:g['acm_payload'](orig/'trial-initramfs.cpio.gz')
except RuntimeError as e:assert 'Identity differs' in str(e)
else:raise AssertionError('old same-length payload')
fixture=adapt(fixture).replace('2767853','2764600').replace('8c5a3bec','8c5a2f37')
def once(old,new):
 global fixture
 assert fixture.count(old)==1,old
 fixture=fixture.replace(old,new)
once('e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz','e850-early-ov-edrqir5b/trial-initramfs.cpio.gz')
once("p.name.encode()","b'acm-initramfs.cpio.gz'")
once("ns=runpy.run_path(str(D/'e850-ov-functional-trial.py'))","ns=g")
once("end.replace('2764600','2764600')","end.replace('2764600','2767853')")
once("end.replace('002a2f38','002a2f38')","end.replace('002a2f38','002a3bed')")
once("fake(crc='eaf927fb')","fake(crc='f004e89e')")
assert 'pty.openpty()' in fixture and 'acm_external_start' not in fixture
print('SAME_SIZE_REJECTED',sha(fixture.encode()),flush=True)
exec(compile(fixture,'R143-OV-PTY','exec'),dict(g=g))
OUTER
```

### R182 저장 파일 읽기부터 마지막 FDT까지 이전 UART 기록 재생

e850-fit-boot-oquzep4j/session.log의 저장 당시 경로 두 개를 현행 기본 경로로 대응시켰다. 과거 로그의 임시 변수 접두사만 재생 환경에서 고정한다. CRC와 실제 응답값은 유지했다. 명령 65개를 모두 소진하고, 파일별 CRC를 각각 후보 값으로 바꾼 반례 3개를 거부했다. 첫 판독은 CRC 화살표에서 잘렸고 다음 판독은 임시 변수명 차이로 중단됐다. 각각의 명령 SHA256은 088ee6b983932abeb80b99fb2fa077c0a85b3e6a5701bb8f5c67943681363959, b02e16cc4c206c197c04e7079fa624d446cd498b1348e155b21ab51c7eaf997a다. WSL에서 root로 기록한 원본 읽기에만 해당 계정이 필요하다. 실제 FTDI는 열지 않는다.

WSL Ubuntu · SHA256 `4bceeca90ba441fd4efcd42d6d917c2b697719f30acd5f0123e0079e277b3a0f`

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'DRY'
from pathlib import Path
import hashlib,re,sys
trial=(Path.home()/'.local/share/e850-evidence/e850-fit-boot-oquzep4j/session.log').read_bytes()
assert hashlib.sha256(trial).hexdigest()=='973b5119c84d3f73adab1a81ae2e9a79dca48715231f1d490bfa12a8dd9794a4'
text=trial.decode(errors='replace').replace('\r','')
from pathlib import Path
import sys,runpy,inspect,re,hashlib
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ns=runpy.run_path(sys.argv[1])
f,ctx,hdsha=ns['tmu_boot'](True,settled=True,wlan=True,pair_trial=True,pair_install=True,opp_install=True,ports_install=True)
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
import types
assert hashlib.sha256(env).hexdigest()=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
g=ns['acm_external_start'].__globals__.copy()
assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','f004e89e')}
lan=inspect.getsource(ns['lan_supply_edit'])
start=lan.index("    verify('regulator-name', 'vmmc')")
end=lan.index("    verify('regulator-name', 'vdd_lan')")
lan=lan[:start]+lan[end:]
assert 'fdt set' not in lan and 'regulator-always-on' in lan
exec(lan,g)
exec(inspect.getsource(ns['i2c_loaded']),g)
parts=text.split('[HOST] U-Boot: ')[1:]
first=next(i for i,v in enumerate(parts) if v.startswith('ext4load mmc 0:18 80000000 '))
last=max(i for i,v in enumerate(parts[first:],first) if v.startswith('fdt header\n'))
records=parts[first:last+1]
old='/boot/e850-ov-ready-30f86673/'
active='/boot/e850-r3-tmu-trial/'
assert sum(s.startswith('ext4load') and old in s for s in records)==2
key=re.match(r"setenv r([0-9a-f]{4})0 '",records[6])[1]
from unittest.mock import patch
def replay(rows):
 pending=list(rows)
 def read(fd,line,*args,**kw):
  assert fd is None and 'saveenv' not in line and 'fdt set' not in line
  actual,reply=pending.pop(0).split('\n',1)
  assert actual.replace(old,active)==line,(len(pending),actual.split()[0],line.split()[0])
  assert '\n=> ' in reply
  return reply.replace(old,active).split('\n=> ',1)[0]+'\n=> '
 sim=types.SimpleNamespace(read_env_value=a.read_env_value,command=read,check_crc=a.check_crc,verify_header=a.verify_header,note=lambda _:None)
 with patch.object(integration,'os',types.SimpleNamespace(urandom=lambda n:bytes.fromhex(key) if n==2 else None)):
  out=g['i2c_loaded'](sim,None,resume,integration,plan,new,pair='ports',lan_supply=True)
 assert not pending and out=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
replay(records)
print('RAM_REPLAY',len(records),flush=True)
for crc in ('7ab0f2cf','a9438ca7','f004e89e'):
 assert sum(s.count(crc) for s in records)==1
 try:replay([s.replace(crc,'8a763079') for s in records])
 except RuntimeError as ex:assert 'CRC/range mismatch' in str(ex)
 else:raise AssertionError('CRC mismatch')
print('REJECT 3/3')
DRY
```

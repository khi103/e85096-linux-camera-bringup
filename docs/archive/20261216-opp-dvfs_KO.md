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

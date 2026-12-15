# OV5647 카메라 DVFS 표와 실제 보드의 주파수 범위

기준 b298a76. 2026-12-15 22:48–22:49 KST. WSL Ubuntu → 등록한 Windows SSH → E850-96 Linux 일반 계정으로 확인했다. 카메라와 다른 부하를 새로 시작하지 않았다.

## 관측과 해석

- 현재 /proc/device-tree/exynos_is@14440000에 is_dvfs가 없고 front_sensor_id는 219, 1번 센서의 scenario는 0이다. fimc_is 적재와 표 선택은 별개의 조건이다. 현재 부팅 원본 DTB의 SHA256은 6c88894030561c85d9e414daba4aab4d248ff3b022fe34f679fc4729251392d1이다.
- 5.10 is-dt.c의 parse_dvfs_table은 표 자식 수를 dvfs_table_max에 저장한다. is-dvfs.c의 is_dvfs_sel_table은 인덱스가 등록된 표 수 이상이면 -EINVAL로 거부한다. 현재 DT에 이 표를 제공하지 않은 상태에서는 정상 표 선택의 전제가 없다. RAW 단독 경로에서는 ISP 체인의 선택을 수행하지 않을 수 있으므로 이전 RAW 촬영 로그에 오류 문자열이 없다는 사실만으로 판단하지 않는다.
- CONFIG_EXYNOS_PM_QOS=m이며 is-resourcemgr.h에서 exynos_pm_qos_update_request로 연결된다. s5e3830.dts와 is-dvfs.c 기준 CAM은 카메라, INT는 내부 버스, MIF는 메모리 버스에 대한 요청이다. 각 도메인의 interactive 정책과 관측값을 아래에 기록했다. drivers/devfreq/exynos/exynos-devfreq.c 183–190행의 get_cur_freq 구현은 previous_freq를 돌려준다. 전압이나 하드웨어 클럭 직접 측정값으로 인용하지 않는다.

| 도메인 | 지원 주파수(kHz) | 200 ms 간격 6회 보고값(kHz) |
|---|---|---|
| CAM | 690000, 680000, 670000, 660000, 650000 | 650000 × 6 |
| INT | 667000, 534000, 334000, 200000, 100000 | 100000 × 6 |
| MIF | 1539000, 1352000, 1014000, 845000, 676000, 546000, 421000 | 1539000, 1539000, 1352000, 1014000, 676000, 676000 |

## 후보의 범위와 판단 조건

- [이전 검토](20261215-itmon-dvfs_KO.md)에 사용한 Samsung 원본 s5e3830-erd3830-camera.dtsi의 59개 시나리오 236셀을 재사용한다. 학생 변경은 이 보드가 지원하지 않는 MIF 1794000 kHz 요청 46개를 관측된 상한 1539000 kHz로 제한했다. 요구 대역폭 충족 여부는 미검증이다. 다른 보드에 같은 상한을 강제하면 안 된다.
- 이번에는 활성 DT의 원래 센서 포트, ITMON, 메모리 예약, 다른 노드와 속성을 그대로 두고 is_dvfs와 table0만 추가했다. 전체 노드는 1035 → 1037이다. 기존 포트 변경 후보와 표 내용이 같은지 독립 비교했다. 원본에 없는 18개 시나리오와 I²C 값을 추정해서 채우지 않았다. is-dt.h의 DT_READ_U32는 누락 시 경고와 0을 남기므로 실제 사용할 행의 유효성, 요청과 해제를 반드시 구분한다.
- 일반 front_preview의 CAM/INT/MIF는 670000/534000/676000이다. is-hw-dvfs.c의 IS_SN_FRONT_PREVIEW_HIGH_SPEED_FPS는 전면 센서, fps > 30, 특정 동영상 플래그 제외 조건이 맞으면 일반 미리보기보다 먼저 선택될 수 있다. 해당 행은 690000/667000/1539000이다. 실제 선택 ID를 기록하기 전에는 어느 행도 고정하지 않는다.
- 결과 DTB 170323 B는 기존 저장 부팅 크기 161412 B와 맞지 않는다. 덮어쓰지 않는다. 별도 시험 구성에서 구동 전·중·후 시나리오, QoS 등록·갱신·해제, DMA 상태, 실제 연속 프레임과 컬러 출력을 함께 확인해야 한다. [ISP 라이브러리와 튜닝 파일](20261215-isp-source_KO.md)은 별도 전제다. 보드 설치나 실제 표 선택은 미실행이다.

## 실행 이력

### WSL에서 원격 상태 측정

```bash
python3 -I - live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
cmd="""set -eu
test "$(id -u)" -ge 1000
test "$(uname -r)" = 5.10.157-debian-r3-g3b6b9ca51034-dirty
test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0
python3 -I - <<'EOFPY'
import time,json,re
from pathlib import Path
def read(p):
 return p.read_text().strip()
dirs=sorted(p for p in Path('/sys/class/devfreq').iterdir() if re.fullmatch(r'[a-f0-9]+[.]devfreq_(mif|int|cam)',p.name))
assert len(dirs)==3
rows={}
for p in dirs:
 t={}
 for k in ('governor','available_frequencies','min_freq','max_freq','target_freq'):
  try:s=read(p/k)
  except (FileNotFoundError,PermissionError):s='unavailable'
  assert re.fullmatch('[0-9 ]+|[a-zA-Z0-9_-]+',s)
  t[k]=s
 rows[p.name]=t
samples=[]
for i in range(6):
 samples.append([time.monotonic_ns(),*[int(read(p/'cur_freq')) for p in dirs]])
 if i<5:time.sleep(.2)
print(json.dumps(dict(nodes=rows,samples=samples),sort_keys=True))
EOFPY
"""
subprocess.run(['bash','-n','-c',cmd],check=True)
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=24)
print('SSH',r.returncode,len(r.stderr),'denied',b'Permission denied' in r.stderr)
if r.returncode: print(r.stderr.decode(errors='replace')[-200:]);sys.exit(1)
import json,os,tempfile
os.umask(0o077)
data=json.loads(r.stdout)
assert len(data['nodes'])==3 and len(data['samples'])==6
out=Path(tempfile.mkdtemp(prefix='e850-ov-idle-',dir=Path.home()/'.local/share/e850-evidence'))/'devfreq.json'
with out.open('xb') as f:f.write(r.stdout)
assert out.read_bytes()==r.stdout
print(out.parent.name,len(r.stdout),hashlib.sha256(r.stdout).hexdigest())
print(data['nodes'],[s[1:] for s in data['samples']])
PY
```

### 실행 중인 DT 대조

```bash
python3 -I - live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
cmd="""set -eu
test "$(id -u)" -ge 1000
p=/proc/device-tree/exynos_is@14440000
test -d "$p" && test -r "$p" && test -x "$p"
test -e "$p/compatible"
if test -e "$p/is_dvfs";then echo TABLE=PRESENT;else echo TABLE=ABSENT;fi
test -r "$p/vender/front_sensor_id"
od -An -tu1 "$p/vender/front_sensor_id"
od -An -tu1 /proc/device-tree/is_sensor1@14410000/scenario
readlink -e /sys/module/fimc_is
"""
subprocess.run(['bash','-n','-c',cmd],check=True)
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=22)
print('SSH',r.returncode,len(r.stderr),r.stdout.decode()[:160])
if r.returncode:sys.exit(1)
PY
```

### WSL 단독 후보 생성

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,runpy,json,os,re,copy,tempfile,subprocess,zlib
os.umask(0o077)
m=runpy.run_path('tools/boot-stabilization/e850-residual-stabilization.py')
sha=m['sha']; parse=m['parse_fdt']
a=Path.home()/'.local/share/e850-evidence/e850-ov-idle-c_022kdy/devfreq.json'
assert sha(a.read_bytes())=='f52a34029e0eaa5e24fe33f279df0dda807ac0354298d3c0a8a6970c0d134b08'
rates={k.split('_')[-1]:set(map(int,v['available_frequencies'].split())) for k,v in json.loads(a.read_bytes())['nodes'].items()}
assert rates==m['FREQ']
src=(m['SRC']/m['DTS']).read_bytes()
assert sha(src)==m['DTS_SHA']
table=m['table_review'](src)
orig=table['vendor_rows']
base=Path('/tmp/e850-itmon-pair-7bnqyoow/current/ov5647.dtb')
raw=base.read_bytes()
assert sha(raw)=='6c88894030561c85d9e414daba4aab4d248ff3b022fe34f679fc4729251392d1'
root='/exynos_is@14440000'
node=root+'/is_dvfs'
tab=node+'/table0'
def pre(b):
 _,mem,n,_=parse(b)
 assert root in n and node not in n and n[root+'/vender']['front_sensor_id']==m['cell'](219)
 return mem,n
mem,n=pre(raw)
def adjust(src):
 assert src.keys()==orig.keys() and len(src)==236
 out=src.copy()
 for key,value in src.items():
  domain=key.rsplit('_',1)[1]
  if domain=='hpg':assert value==orig[key]
  elif value not in rates[domain]:
   assert domain=='mif' and value==1794000 and key in table['unsupported']
   out[key]=max(rates[domain])
 assert sum(out[k]!=src[k] for k in out)==46
 return out
rows=adjust(orig)
desc,=re.findall(r'\btable0\s*\{\s*desc\s*=\s*"([^"]+)"',src.decode())
assert desc=='dvfs table v0.0 for 12M/8M/5M'
expected=copy.deepcopy(n)
expected[node]={}
expected[tab]={'desc':desc.encode()+b'\0',**{k:m['cell'](v) for k,v in rows.items()}}
text='/dts-v1/;\n/plugin/;\n&{'+root+'} {\n is_dvfs {\n  table0 {\n   desc = "'+desc+'";\n'
text+=''.join('   '+k+' = <'+str(v)+'>;\n' for k,v in sorted(rows.items()))+'  };\n };\n};\n'
dst=Path(tempfile.mkdtemp(prefix='e850-ov-dvfs-',dir=Path.home()/'.local/share/e850-evidence'))
print(dst.name)
dts=dst/'camera-dvfs.dtso';dtbo=dst/'camera-dvfs.dtbo';result=dst/'ov5647-dvfs.dtb'
dts.write_text(text)
subprocess.run(['dtc','-@','-I','dts','-O','dtb','-o',dtbo,dts],check=True)
subprocess.run(['fdtoverlay','-i',base,'-o',result,dtbo],check=True)
b=result.read_bytes()
assert parse(b)[1:3]==(mem,expected)
other=Path('/tmp/e850-itmon-6QTi1MnY/ov5647-dvfs-review.dtb')
assert parse(other.read_bytes())[2][tab]==expected[tab]
for f in [lambda:pre(b),lambda:adjust({**orig,'front_preview_cam':500000}),lambda:adjust({**orig,'default_mif':0}),lambda:adjust({**orig,'front_preview_int':667001})]:
 try:f()
 except AssertionError:continue
 raise ValueError('bad input')
print('ONLY_TABLE',len(n),len(expected),'NEGATIVE_PASS 4')
for p in (dts,dtbo,result):
 data=p.read_bytes()
 print(p.name,len(data),sha(data),'%08x'%zlib.crc32(data))
PY
```

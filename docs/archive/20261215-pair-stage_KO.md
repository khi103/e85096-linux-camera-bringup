# 보드에 비활성 후보 두 세트 배치

[전송](20261215-integration_KO.md) 이후 [제어기](../../tools/boot-stabilization/e850-ov-functional-trial.py)의 --review-pair-stage를 먼저 실행한다. WSL Ubuntu 관리 환경의 과거 실험 재개 전용이며 기존 입력을 모두 검증한다. 기본 폴더는 읽기 전용으로 사용한다. 소유자·모드·장치·링크·확장 속성·전체 목록·해시를 대조한 뒤 신규 폴더에만 배치한다. 목적지가 이미 있으면 중단한다. 일부 작성 후 중단된 경로를 덮어쓰거나 자동 재시도하지 않는다. 온도와 저장소 상태, 복구 환경 검사를 유지한다. 기존 부팅 경로 교환, 서비스 활성화, 커널 모듈 적재와 재부팅은 이 단계에 포함하지 않는다.

### WSL Ubuntu 호출 경로

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --review-pair-stage
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --stage-inactive-pair
```

### 권한과 해시 모의시험

```python
import runpy,tempfile,os,hashlib,shutil
from pathlib import Path as P
ns=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
need=ns['need']
exec(ns['PAIR_STAGE'])
with tempfile.TemporaryDirectory() as d:
 root=P(d)
 def fake_login(p):return p.stat().st_uid
 root.chmod(0o755)
 dev=root.stat().st_dev
 p=root/'one';p.write_bytes(b'1');p.chmod(0o644)
 h={'one':hashlib.sha256(b'1').hexdigest()}
 if os.geteuid()!=0:
  assert ns['PAIR_STAGE'].count('==('+'0,0,')==2
  exec(ns['PAIR_STAGE'].replace('==(0,0,','==(os.getuid(),os.getgid(),'))
 def check():pair_inventory(root,h,0o755,dev)
 def bad():
  try:check()
  except RuntimeError:return
  raise ValueError('bad fixture accepted')
 check()
 p.write_bytes(b'2');bad();p.write_bytes(b'1')
 p.chmod(0o666);bad();p.chmod(0o644)
 more=root/'other';more.touch();bad();more.unlink()
 more.symlink_to(p);bad();more.unlink()
 backup=root.parent/(root.name+'-other')
 try:
  os.link(p,backup);bad()
 finally:
  if backup.exists():backup.unlink()
 check()
 print('INVENTORY_OK 5_NEGATIVES')
```

## 적용 전 온도 여유 재검증

단발 측정으로 중단된 뒤 대상 파일이 생기지 않은 사실과 냉각을 대조했다. 기존 R87의 최대 30초 대기와 매회 상태 검사를 적용했다. 저장소 오류, 잘못된 온도, 55°C 이상은 즉시 중단하며 파일 작업은 44°C 이하만 허용한다. 이미 활성화된 구성에 반복 적용하지 않는다.

### 최초 중단 상태 판독

```bash
python3 -I - live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
cmd="""set -eu
test "$(cat /sys/fs/ext4/mmcblk0p24/errors_count)" = 0
for p in /boot/e850-r3-tmu-trial.next-itmon /opt/e850-ov-dvfs-test /dev/shm/e850-prepare-ee7679345e5df787b073;do
if test -e "$p" || test -L "$p";then stat -c '%n %s %a' "$p";else echo "ABSENT $p";fi
done
for p in /sys/class/thermal/thermal_zone*;do cat "$p/type" "$p/temp" "$p/mode";done"""
subprocess.run(['bash','-n','-c',cmd],check=True)
p=subprocess.run(['ssh.exe','-T','-F',cfg,'-o','BatchMode=yes','e850',cmd],timeout=22)
sys.exit(p.returncode)
PY
```

### R87 경계

```python
from pathlib import Path as P
import runpy,hashlib,os,time
from unittest.mock import patch
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
need=m['need']
exec(m['PAIR_STAGE'])
clock=[0]
def read(path):
 if path.endswith('errors_count'):return err
 return '0 0 0:0 / / rw'
def state():pass
class Watch:
 def drain(self):pass
STAGE=P('/tmp')
ENV_SHA='a'
def ident(p):return [131072,ENV_SHA]
def temps():
 v=next(seq)
 return {'G3D':39000,'LITTLE0':v,'LITTLE1':42000}
def tick(delay):clock[0]+=delay
with patch.object(time,'monotonic',lambda:clock[0]),patch.object(time,'sleep',tick):
 for inputs,err,ok in [([45000,44000],'0',True),([38000],'0',True),([45000]*62,'0',False),([55000],'0',False),([10000],'0',False),([4000],'0',False),([38000],'1',False)]:
  seq=iter(inputs)
  try:pair_guard(Watch())
  except RuntimeError:assert not ok
  else:assert ok
print('R87_THERMAL_PASS 7')
```

### 공통 실행 환경 검토

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import sys,runpy
ns=runpy.run_path(sys.argv[1])
fn=ns['tmu_boot']
entry=ns['main']
ctx=ns['context']()
fn.__globals__['context']=lambda:ctx
for opt in ('--review-pair-stage','--review-pair-trial'):
 sys.argv=['trial',opt]
 assert entry()==0
PY
```

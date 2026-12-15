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

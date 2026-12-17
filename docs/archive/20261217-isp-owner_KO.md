# OV5647 단독 점유와 ISP 시험 종료 순서

2026-12-17 10:23 KST · 8f3b401 이후. WSL Ubuntu에서 실행했다. 보드의 RAW 앱 287b3bef…와 Wi-Fi, 원격 GUI, 커널과 부팅 파일은 변경하지 않았다.

## 동작 구조

- 기존 [RAW 생산자](../../tools/desktop/e850-camera.py) 후보 19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728. serve → 인증 → session → camera_owner → raw_session. 플래시·기동·종료와 독립된 /run/e850-ov5647.lock 파일에 비차단 flock을 사용한다. 소유자, 일반 파일, 권한 0600 및 링크 수를 검사한다. 두 서비스의 런타임 폴더 밖에 두고 닫을 때 삭제하지 않는다. 다른 경로가 점유 중이면 카메라를 열거나 준비 바이트를 보내지 않는다. 이 잠금은 두 프로그램이 같은 inode를 쓰는 경우에 유효하다. 기존 앱이나 제3자에 대한 강제 배제 수단은 아니며 장치 사용 여부도 검사한다.
- [시험용 진입점](../../tools/desktop/e850_ov5647_color.py) 549aef163152253bad8848aed0e14f7bf5a91f243d3a22e4550bc7f6a1d9507d. guarded_observation → 같은 camera_owner → 기존 Monitor 연속성 및 idle → preflight → 빈 개인 폴더 → prepare → 공통 _collect → C e850_collect_one → 장치 해제 → idle 및 커널 로그·열 재검사 → review_output. CPU·GPU 세 영역의 온도와 저장 상태, 카메라 DVFS는 기존 thermal을 사용한다. 실제 구동 앱은 시험용 함수를 가져오지 않는다.
- 시험에서 prepare는 일곱 장치와 DMA를 대역으로 준비했다. 실제 준비 함수, 펌웨어·모듈·복구 실물 대조와 전용 소켓 서비스는 여전히 미연결이다. 현행 idle의 모듈 식별자를 유지한다. CIS 후보 적용 시 실제 빌드 ID와 의존 관계를 먼저 확인한다. 실험 코드를 설치된 카메라 대신 복사하지 않는다. [기존 한 프레임 시험](20261217-isp-observation_KO.md)의 대역과 헤더를 사용한다.

## 시험 결과

첫 12건 이후 성공 보고서 생성이 최종 유휴 확인보다 빠른 문제를 발견했다. 진단 원본 저장과 화면 변환·보고서 생성을 분리했다. 변경 후 정상, 점유 중, 중단, 시한 경과, 로그 시작 미확인, 입력 거부, 준비 실패, 76000 m°C, 커널 순번 누락, CSI CRC, 프레임 불일치, 종료 후 점유, 기존 증거 폴더, 권한 오류, 종료 시 CSI 오류까지 15건을 확인했다. 종료 시 오류 2건은 m0p.nv12만 남았다. 잘못된 잠금 파일 3건 거부와 기존 collect_and_review → C 합성 프레임 17 반환도 확인했다. RAW 진입은 실제 획득 함수 대신 중첩 점유 확인 함수를 사용했다. 새 촬영이나 GPU 시험은 하지 않았다.

### 호스트 회귀 시험

WSL Ubuntu · SHA256 `90b9e0ae038c40663b5d54dc3084b72df5cfadca9d6668082c44affe41f97bc5`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
from contextlib import contextmanager
import hashlib,importlib.util,subprocess as sp,os,runpy,time,ctypes as c,json,errno,tempfile
f=P('docs/archive/20261217-isp-observation_KO.md').read_bytes()
assert hashlib.sha256(f).hexdigest()=='42358424062e313f141dcf9f4369327ceaf7d573942c5ebbc5a7fd2481ff518f'
start=f.decode().split("python3 -I - <<'PY'\nfrom pathlib import Path as P\nimport tempfile,subprocess as sp,os,runpy,time,hashlib,ctypes as c,json,errno\n")[-1]
assert start.startswith('os.umask(')
ns=dict(globals())
exec(compile(start.split("for variant,code in")[0],'mock','exec'),ns)
lib,p,m,d=map(ns.get,('lib','p','m','d'))
sp.run(['gcc','-shared','-fPIC','-Werror','-Wall','-Wextra','-O2',p/'e850-nv12.c','-o',d/'e850-nv12.so'],check=True)
render=runpy.run_path(str(p/'e850-preview.py'))['convert_frame'](d,False)
s=importlib.util.spec_from_file_location('camera',p/'e850-camera.py')
cam=importlib.util.module_from_spec(s);s.loader.exec_module(cam)
cam.CAMERA_LOCK=d/'owner'
def raw(*args):
 with cam.camera_owner() as acquired:assert not acquired
 return 41
cam.raw_session=raw
assert cam.session(None,None,None,None)==41
for kind in ('normal','busy','stop','expired','nohistory','preflight','configure','heat','gap','fault','frame','post','prior','unsafe','latefault'):
 q=d/kind;q.mkdir(mode=0o700)
 if kind=='prior':(q/'review.json').touch()
 if kind=='unsafe':q.chmod(0o755)
 calls=[];cam.STOP=(kind=='stop')
 def idle():
  calls.append('idle')
  if kind=='post' and calls.count('idle')>1:raise RuntimeError('camera busy')
 cam.idle=idle
 cam.thermal=lambda:44300
 rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
 mon=cam.Monitor(rd)
 if kind!='nohistory':mon.last=1
 def gate():
  calls.append('gate')
  return kind!='preflight'
 @contextmanager
 def prepare(check):
  calls.append('open')
  try:
   assert cam.session(None,None,None,None) is None
   if kind=='configure':raise RuntimeError('configure')
   assert not lib.prepare(0,15,6 if kind=='frame' else 0)
   if kind=='heat':cam.thermal=lambda:76000;mon.next_check=0
   if kind=='gap':os.write(wr,b'3,4,100,-;test\n')
   if kind=='fault':os.write(wr,b'3,2,100,-;CSIS CRC error\n')
   yield lib,lib.session(),lib.trial()
  finally:
   calls.append('close')
   if kind=='latefault':os.write(wr,b'3,2,100,-;CSIS CRC error\n')
   with cam.camera_owner() as got:assert not got
 end=time.monotonic_ns()+(-100 if kind=='expired' else 2000000000)
 from contextlib import nullcontext
 with (cam.camera_owner() if kind=='busy' else nullcontext()):
  try:result=m['guarded_observation'](cam,mon,gate,prepare,12,end,render,q,source='synthetic')
  except (OSError,RuntimeError) as e:
   exp={'busy':'OV5647 busy','stop':'cancelled','expired':'expired','nohistory':'continuity','preflight':'inputs','configure':'configure','heat':'thermal','gap':'kmsg gap','fault':'CSIS CRC','post':'camera busy','frame':'capture_error','latefault':'CSIS CRC','prior':'prior observation','unsafe':'private observation'}
   assert exp[kind] in str(e),(kind,str(e))
  else:
   assert kind=='normal' and result['frame']==17 and result['peak_mc']==44300 and lib.stopped_clean()
  if kind in ('post','latefault'):assert [f.name for f in q.iterdir()]==['m0p.nv12']
  if kind in ('prior','unsafe','busy','stop','expired','nohistory','preflight'):assert 'open' not in calls
  else:assert calls[-2:]==['close','idle']
 os.close(rd);os.close(wr)
 with cam.camera_owner() as got:assert got
for kind in ('link','mode','hardlink'):
 cam.CAMERA_LOCK=d/kind
 if kind=='link':cam.CAMERA_LOCK.symlink_to(d/'owner')
 if kind=='mode':cam.CAMERA_LOCK.touch();cam.CAMERA_LOCK.chmod(0o644)
 if kind=='hardlink':os.link(d/'owner',cam.CAMERA_LOCK)
 try:
  with cam.camera_owner():raise AssertionError
 except (OSError,RuntimeError):pass
print('GUARDED 15 cases, 3 invalid files, RAW contention')
q=d/'plain';q.mkdir(mode=0o700)
assert not lib.prepare(0,15,0)
a=m['collect_and_review'](lib,lib.session(),lib.trial(),12,time.monotonic_ns()+2000000000,lambda:44300,render,q,source='synthetic')
assert a['frame']==17 and lib.stopped_clean()
print('ORIGINAL ENTRY OK')
PY
```

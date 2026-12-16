
# ISP 단일 프레임의 자동 종료·저장과 화면 분석

2026-12-17 08:09 KST · b114545 기준. [한 프레임 큐](20261217-isp-session_KO.md)와 [수동 제어 충돌 판정](20261217-ov5647-limits_KO.md)을 재사용했다. 이 문서는 실험 기록이다. 사용자 아이콘, 보드 부팅 및 설치 파일은 바꾸지 않았다.

## 호출 순서와 판정

- 상위 제어기는 별도 복구, 부팅 상태, 76°C 실험 한도, TMU·커널·저장 상태, 호환 튜닝, 세션 소유권을 먼저 확인한다. 현재 호환 입력이 없어 실제 영상 장치는 열지 않는다. 보드별 장치 번호와 부팅 식별값을 그대로 재사용하지 않는다.
- [기존 세션](../../tools/desktop/e850-isp-session.c)은 올바른 파일 기술자 7개, e850_configure 완료, 매핑 6개와 작성한 31S 요청을 전제로 한다. [헤더](../../tools/desktop/e850-isp-session.h)의 e850_trial 끝에 frame이 추가되었으므로 이전 구조체와 혼용하지 않는다. 중간 SS1·31P·I0S 메타데이터는 기존 비캐시 heap 전제다. 실제 ISP 경로의 캐시 일관성과 반환 순서는 여전히 실측 대상이다.
- [collect_and_review](../../tools/desktop/e850_ov5647_color.py) → e850_collect_one → e850_begin → e850_advance → 일치한 M0P의 DMA_BUF_IOCTL_SYNC READ 시작·복사·종료 → e850_end → 저장 → review_output → [기존 뷰어](../../tools/desktop/e850-preview.py) convert_frame의 full-range 변환으로 연결한다. 마지막 일치 판정 시 초기화되는 슬롯의 번호를 직전에 보존한다. 출력은 자동으로 다시 촬영하지 않는다. -EAGAIN만 같은 요청 안에서 잠깐 기다린다. 단조시계 종료 시한은 진행 호출 사이에서 검사하며 커널 내부에서 막힌 ioctl까지 중단할 수 없다.
- Python 호출자는 같은 빌드의 세션과 시험 구조체 주소, 요청 번호, 절대 종료 시각(ns), 감시 함수, 변환 함수, 0700 전용 폴더와 입력 출처를 제공한다. 감시 함수는 온도와 실제 드라이버 상태를 함께 확인해야 한다. 감시 예외는 음수 오류로 전달하고 원래 예외를 보존한다. 자동 종료 범위는 센서와 큐다. 파일 기술자 해제 후 DMA 매핑을 정리하는 책임은 소유자에게 있다. 전원 전환 및 커널 장애 후 재시작 기능은 없다.
- 640×480 NV12 전체 범위 출력 m0p.nv12 460800 B, P6 형식 m0p.ppm 921615 B, 계측 review.json을 전용 디렉터리에 저장한다. 파일은 0600이며 기존 파일을 덮어쓰지 않는다. 원본은 임시 파일 완성 후에만 공개 이름을 만든다. 변환 또는 기록 오류 시 원본이 남을 수 있다. 보고서는 요청·프레임 번호, 최대 온도, Y 범위와 평균, UV 평균, 양 끝 밝기 픽셀 수, 무채색·균일 휘도·전체 0 여부, SHA256과 출처를 기록한다. 이 값은 진단 자료다. 특정 장면의 합격이나 실제 색 재현을 자동 판정하지 않는다. PPM은 표시 입력이고 Xfce 스크린샷과 다르다.
- 실물 결과에 필요한 다음 입력은 [3AA·ISP 초기 보정과 시나리오, 센서 AEC 연동 근거](20261216-isp-tuning_KO.md)다. [다른 센서 표의 차이](20261216-isp-decision_KO.md)와 [교차 조합의 거짓 통과](20261216-isp-resume_KO.md) 때문에 파일명 변경·검사 생략·장치 오류 후 자동 재시도는 하지 않는다.

## 결과와 파일

| 항목 | 판정과 증거 |
|---|---|
| WSL ASan·UBSan와 QEMU ARM64 | 각각 합성 정상 수집 2건, 오류 15건 통과. 중간 및 마지막 감시 실패, 76000 경계, 시한, 번호·길이 차이, 동기화, 센서·큐 정리, 복합 오류, 디렉터리 권한과 중복 파일을 구분했다. 평탄한 입력도 데이터로 보존한다. |
| 보드 ARM64, 실제 DMA-BUF 한 개 | COM12 관리자 할당 후 SSH 일반 계정에 전달했다. CPU가 작성한 시험 패턴에 WRITE와 READ 동기화, 파일 전체 대조, /run 임시 폴더 회수 확인. 카메라 ioctl은 대역이며 센서와 ISP는 절전 상태를 유지했다. 임시 객체의 실제 ioctl은 전달된 버퍼 동기화에만 연결했다. 관찰 전 44°C, 수집 중 7회 최대 42°C, 후 41°C. 관리자 경로의 5개 명령 정상, 최장 881 B. |
| WSL 화면 변환 | 앞에서 저장한 ARM64 대역 출력과 중성 UV 대조군을 포함해 4종, 거부 32건 통과. 실제 Python → C → Python 연결은 합성 2건과 오류 6건 통과. C와 Python 결과 구조체 44 B 일치. 보드에서 이 Python 결합 경로와 실제 카메라를 구동하지 않았다. |
| 실물 ISP 영상 | 미실시. 하드웨어로 처리한 픽셀·연속성·프레임률·원격 표시 근거가 없다. 현재 소프트웨어 프리뷰의 기존 실측을 유지한다. |

WSL 비공개 ~/.local/share/e850-evidence 아래 e850-platform-obs-90bfebddd7c4.json 329 B SHA256 `0299a9d39a3d896630387eebf73cc5023ebf557e2f9da433c23caa72d34c658e`, e850-isp-save-vlkp8rdo.json 228 B `bd26403ecf6954abf7d801a841049d6f956c8956c49ae5731580807fe5ed8148`. Library는 연결되지 않았다. 합성 NV12 `864efef7f1ef6cc5332ea1f596a9322230c6c10d729f60c8aae86a179f64ad3a`, 변환한 PPM `b5a3376397e71e51a8a710a68fa68cacb9d98d8926c4ce7ea0998f462e6bb57c`. 보고서에는 자동화 시험의 예시로만 사용한다. 실제 장면 원본은 포함하지 않았다.

- e850-isp-session.c `5dc76f883c871386d600cfd6b40078e5ad48bbefaa520c0ba48d1aad978e60c1`
- e850-isp-session.h `2ebaae0bbeb1dff760a7a64f8ecdac33a90f8e5447dc472b51cd93c66d243ad5`
- e850_ov5647_color.py `82995ed342d1aa4a1cfc6257c3174f27670956a500fa1c6191b848c6e8a475c9`

## 실험 당시의 명령

WSL Ubuntu에서 실행했다. 임시 폴더는 매번 새로 생성되며 아래 경로는 이전 명령의 실제 출력이다. N23 헤더는 [원본 취득 경로](20261216-isp-resume_KO.md), 대역 입력은 Git의 b114545를 사용한다. 보드 전달은 실행 당시 부팅과 COM12, 로컬 인증에 한정된 이력이다. 실제 전달 전에 pair live를 pair dry로 바꿔 다른 수신자 차단을 확인했다. 보드에 남는 설치 명령은 없다.

### 대역 양방향 오류 및 저장

WSL Ubuntu · SHA256 `2dae0f1996eb67185f83bd8cc12de9a29a553a5fc4ef60d116967efdf43b98bc`

```bash
python3 -I - <<'PY'
import subprocess as sp,hashlib,tempfile,os
from pathlib import Path as P
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-observe-'))
print(d,flush=True)
h=P('/tmp/e850-ov-abi-cBTys0Tg')
assert hashlib.sha256((h/'fimc-is-metadata_exynos3830.h').read_bytes()).hexdigest()=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
old='b114545ed1c54e1a9f2715c47f29d036cfde1ce2'
sh=sp.check_output(['git','show',old+':docs/archive/20261217-isp-session_KO.md']).decode().split('\x60\x60\x60bash\n',1)[1].split('\x60\x60\x60\n',1)[0]
assert hashlib.sha256(sh.encode()).hexdigest()=='9a4e2817005e3c49334f2e3177a38ea8a546398a91d9ab956926f886b119b427'
code=sh.split("<<'C'\n",1)[1].split(' rc=e850_begin(&s,&t,12);',1)[0]
code=code.replace('#include <assert.h>',r'''
#include <assert.h>
#include <linux/dma-buf.h>
#include <unistd.h>
static int root,syncs,checks,stop_calls,stop_fail;
static uint64_t now_ns;
int __wrap_clock_gettime(clockid_t,struct timespec *);
'''.replace('static uint64_t','#include <stdint.h>\n#include <time.h>\nstatic uint64_t'))
code=code.replace(' s->st_mode=S_IFCHR;s->st_rdev=fd;',r'''
 if(fd==root)return fstatat(root,".",s,0);
 s->st_mode=S_IFCHR;s->st_rdev=fd;''')
code=code.replace(' assert(fd>=100);',r'''
 if(op==DMA_BUF_IOCTL_SYNC){
  assert(fd==24 && started==1 && !stopped);
  struct dma_buf_sync *b=arg;
  assert(b->flags==(unsigned)(DMA_BUF_SYNC_READ|(syncs?DMA_BUF_SYNC_END:DMA_BUF_SYNC_START)));
  ++syncs;
  if((bad==25 && syncs==1) || ((bad==32 || bad==33) && syncs==2))return reject(EIO);
  return 0;
 }
 assert(fd>=100);
 if(op==VIDIOC_STREAMOFF){
  stop_calls++;
  if(bad==27 && fd==170){stop_fail++;return reject(EIO);}
 }''')
code=code.replace('else stopped++;','else {stopped++; if(bad==26 || bad==33)return reject(EIO);}')
code=code.replace('static int run(',r'''
int __wrap_clock_gettime(clockid_t c,struct timespec *out){
 assert(c==CLOCK_MONOTONIC);now_ns+=1000000;
 *out=(struct timespec){.tv_nsec=(long)now_ns};
 return 0;
}
static int check(void *ctx){
 assert(ctx==&checks);checks++;
 if(bad==19)return 76000;
 if(bad==20 && checks==2)return 76000;
 if(bad==21 && checks==2)return -EPIPE;
 if(bad==22)return 10000;
 if(bad==23 && stopped)return -EIO;
 if(bad==28)return 75999;
 return 43000;
}
static int run(''')
code+=r'''
 syncs=checks=stop_calls=stop_fail=0;now_ns=0;
 memset(img[2],0,sizeof img[2]);
 if(bad!=29){
  for(unsigned i=0;i<E850_BA81;i++)img[2][i]=i%256;
  for(unsigned i=E850_BA81;i<E850_NV12;i+=2){img[2][i]=90;img[2][i+1]=180;}
 }
 struct e850_observation r;
 rc=e850_collect_one(&s,&t,12,bad==24?3000000:30000000,check,&checks,root,&r);
 assert(r.request==12);
 if(s.started){
  assert(s.ended && stop_calls==5 && stopped==1 && started==1);
  assert(mask==(bad==27?1:0) && stop_fail==(bad==27));
  int saved=count;
  assert(e850_end(&s)==r.stop_error && saved==count);
  assert(e850_begin(&s,&t,12)==-EBUSY);
 }else assert(!started && !syncs && !stop_calls);
 if(bad==32)assert(r.capture_error==-EIO && !r.stop_error);
 if(bad==33)assert(r.capture_error==-EIO && r.stop_error==-EIO);
 if(bad==26||bad==27)assert(r.stop_error==-EIO && !r.capture_error);
 if(bad==19||bad==22||bad==30||bad==31)assert(!s.started);
 if(bad==20||bad==21||bad==23||bad==24)assert(s.started && !r.stop_error);
 if(bad==25||bad==26||bad==27)assert(syncs==(bad==25?1:2));
 if(bad==30||bad==31)assert(rc==r.save_error);
 if(!rc){
  assert(r.frame==17 && syncs==2 && !mask && !r.save_error);
  if(bad==29)assert(!r.y_min && !r.y_max && !r.u_mean && !r.v_mean);
  else assert(!r.y_min && r.y_max==255 && r.y_mean==127 && r.u_mean==90 && r.v_mean==180);
  if(bad==28)assert(r.peak_mc==75999);
 }
 return rc;
}
int main(void){
 root=open(".",O_DIRECTORY|O_RDONLY);
 assert(root>=0);
 int cases[][2]={{19,-ERANGE},{20,-ERANGE},{21,-EPIPE},{22,-ENODATA},{23,-EIO},
 {24,-ETIMEDOUT},{25,-EIO},{26,-EIO},{27,-EIO},{32,-EIO},{33,-EIO},{6,-EBADMSG},{16,-EPROTO}};
 for(unsigned i=0;i<sizeof cases/sizeof *cases;i++){
  int rc=run(0,15,cases[i][0]);
  if(rc!=cases[i][1]){fprintf(stderr,"case=%d got=%d\n",cases[i][0],rc);return 2;}
  assert(access("m0p.nv12",F_OK) && access(".m0p.part",F_OK));
 }
 assert(!fchmod(root,0755));
 assert(run(0,0,31)==-EACCES);
 assert(!fchmod(root,0700));
 assert(!run(0,15,29));
 assert(!rename("m0p.nv12","flat.nv12"));
 assert(!run(0,15,28));
 assert(run(0,0,30)==-EEXIST);
 assert(access(".m0p.part",F_OK));
 puts("OBSERVE_OK valid=2 fault=15 no_retry=1");
}
'''
(d/'trial.c').write_text(code)
for cc,flags,cmd in [('gcc',['-fsanitize=address,undefined','-no-pie','-fno-sanitize-recover=all'],[]),('aarch64-linux-gnu-gcc',[],['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu'])]:
 p=d/cc
 p.mkdir()
 exe=p/'test'
 sp.run([cc,'-std=gnu11','-O2','-Wall','-Wextra','-Werror','-Itools/desktop','-I'+str(h),*flags,'-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl,--wrap=clock_gettime',d/'trial.c','tools/desktop/e850-isp-session.c','-o',exe],check=True)
 sp.run(cmd+[exe],cwd=p,check=True,timeout=10)
 for name,b in [('m0p.nv12',bytes(range(256))*1200+bytes([90,180])*76800),('flat.nv12',bytes(460800))]:
  f=p/name
  assert f.read_bytes()==b and f.stat().st_mode&0o777==0o600
  print(cc,name,len(b),hashlib.sha256(b).hexdigest())
PY
```

### 실제 버퍼에만 동기화를 전달하는 ARM64 빌드

WSL Ubuntu · SHA256 `044e716973212c496d81f148e0d5e12909f42bcad14de67ada2f261b66135a9d`

```bash
set -euo pipefail
umask 077
d=$(mktemp -d /tmp/e850-isp-save-XXXXXXXX)
echo "$d"
src=/tmp/e850-isp-observe-u0na23x_/trial.c
echo "98ec6c3b2a214a805fc9d5ce74c421e3efde682a86ca9be4ab142df26299975f  $src"|sha256sum -c -
python3 -I - "$src" "$d/mock.c" <<'PY'
from pathlib import Path as P
import sys
s=P(sys.argv[1]).read_text().split('int main(void){')[0]
s=s.replace('static int root,','#include <stdint.h>\nstatic int dma;\nstatic uint8_t *mapping;\nstatic int (*temperature)(void);\nextern int __real_ioctl(int,unsigned long,...);\nstatic int root,')
s=s.replace('assert(fd==24 &&','assert(fd==dma &&')
s=s.replace('  return 0;\n }\n assert(fd>=100);','  return __real_ioctl(dma,DMA_BUF_IOCTL_SYNC,b);\n }\n assert(fd>=100);')
assert s.count('__real_ioctl(')==2
s=s.replace('int image=20+2*x, shot=fd==130?21:image+1;', 'int image=fd==170?dma:20+2*x, shot=fd==130?21:21+2*x;')
s=s.replace('return 43000;', 'return temperature();')
s=s.replace(' memset(img[2],0,sizeof img[2]);',' t.m0p.image=mapping;t.m0p.image_fd=dma;\n memset(img[2],0,sizeof img[2]);')
s=s.replace(' rc=e850_collect_one(&s,&t,12,bad==24?3000000:30000000,', ''' struct timespec now;
 if(clock_gettime(CLOCK_MONOTONIC,&now))return -errno;
 rc=e850_collect_one(&s,&t,12,(uint64_t)now.tv_sec*1000000000+now.tv_nsec+2000000000,''')
assert 'bad==24?' not in s
s+=r'''
__attribute__((visibility("default")))
int exercise(int dir, int real_dma, uint8_t *p, int (*thermal)(void)){
 if(!thermal || !p || dir==real_dma || real_dma<0 || (real_dma>=20 && real_dma<=25))return -EINVAL;
 root=dir;dma=real_dma;mapping=p;temperature=thermal;
 int rc=run(0,15,0);
 if(rc)return rc;
 return checks>2 && syncs==2 && started==1 && stopped==1 && !mask?1:-EIO;
}
'''
P(sys.argv[2]).write_text(s)
PY
aarch64-linux-gnu-gcc -std=gnu11 -Itools/desktop -I/tmp/e850-ov-abi-cBTys0Tg -O2 -Wall -Wextra -Werror -fPIC -fvisibility=hidden -shared -Wl,-z,defs,-z,relro,-z,now -Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl "$d/mock.c" tools/desktop/e850-isp-session.c -o "$d/arm.so"
aarch64-linux-gnu-nm -D "$d/arm.so" > "$d/sym"
test "$(awk '$2=="T"{print $3}' "$d/sym")" = exercise
grep ' U ioctl@' "$d/sym"
if grep -E ' U (open@|system|exec|syscall)' "$d/sym"; then exit 1;fi
stat -c %s "$d/arm.so"
sha256sum "$d"/{mock.c,arm.so}
```

### Windows PowerShell·COM12와 SSH를 통한 실제 버퍼 검사

WSL Ubuntu · SHA256 `6db88cab698ef1b518a7cc8e40b8b387be382454805bdfcfa9fe6754927cf665`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
import sys,shlex
lib=P('/tmp/e850-isp-save-uXB2V21L/arm.so').read_bytes()
digest='c59cde0491fd32e2d7e8942d9dbb9597d7bfdee3112a2ad674eec6ed06a547f6'
assert len(lib)==73048 and hashlib.sha256(lib).hexdigest()==digest
profiles=b''
target=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()=='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
def thermal():
 zones={}
 for z in P('/sys/class/thermal').glob('thermal_zone*'):
  name=(z/'type').read_text().strip().removesuffix('_THERMAL')
  t=int((z/'temp').read_text())
  assert name not in zones and 5000<=t<76000 and t!=10000 and (z/'mode').read_text().strip()=='enabled'
  zones[name]=t
 assert zones.keys()=={'LITTLE0','LITTLE1','G3D'}
 return max(zones.values())
start=thermal()
assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0
assert P('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status').read_text().strip()=='suspended'
assert all(P('/dev/video'+str(k)).is_char_device() for k in (102,214,120,122,130,170,160))
import pwd
base=P('/run/e850-desktop-'+pwd.getpwuid(os.getuid()).pw_name)
st=base.lstat()
assert st.st_uid==os.getuid() and stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700
assert os.statvfs(base).f_bavail*os.statvfs(base).f_frsize>8388608
payload=sys.stdin.buffer.read(73049)
assert hashlib.sha256(payload).hexdigest()=='PAYLOAD_SHA'
blob,profiles=payload[:73048],payload[73048:]
assert len(blob)==73048 and hashlib.sha256(blob).hexdigest()=='LIB_SHA'
with tempfile.TemporaryDirectory(dir=base) as tmp,ExitStack() as stack:
 path=P(tmp)/'frame.so'
 with path.open('xb') as fh:assert fh.write(blob)==len(blob)
 assert hashlib.sha256(path.read_bytes()).hexdigest()=='LIB_SHA'
 a=c.CDLL(str(path))
 import resource
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 import socket,secrets
 with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
  address='e850-'+secrets.token_hex(12)
  listener.bind('\0'+address)
  listener.settimeout(40)
  listener.listen(1)
  print(address,os.getpid(),os.getuid(),flush=True)
  sock,_=listener.accept()
  with sock:
   sock.settimeout(5)
   assert struct.unpack('3i',sock.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]==0
   msg,received,flags,_=socket.recv_fds(sock,1,6)
   for fd in received:stack.callback(os.close,fd)
   assert msg==b'1' and len(received)==1 and not flags
 fd=received[0]
 assert os.fstat(fd).st_size==462848 and fd not in (102,214,120,122,130,170,160) and not 20<=fd<=25
 b=stack.enter_context(mmap.mmap(fd,460800))
 sample=bytes(range(256))*1200+bytes([90,180])*76800
 fcntl.ioctl(fd,0x40086200,struct.pack('Q',2))
 try:b[:]=sample
 finally:fcntl.ioctl(fd,0x40086200,struct.pack('Q',6))
 df=os.open(tmp,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 stack.callback(os.close,df)
 temps=[]
 @c.CFUNCTYPE(c.c_int)
 def check():
  try:
   v=thermal()
   temps.append(v)
   return v
  except Exception:return -5
 a.exercise.argtypes=[c.c_int,c.c_int,c.c_void_p,type(check)]
 rc=a.exercise(df,fd,c.addressof(c.c_char.from_buffer(b)),check)
 assert rc==1 and len(temps)>2
 output=P(tmp)/'m0p.nv12'
 assert stat.S_IMODE(output.stat().st_mode)==0o600 and output.read_bytes()==sample
 sha=hashlib.sha256(output.read_bytes()).hexdigest()
 assert sha=='864efef7f1ef6cc5332ea1f596a9322230c6c10d729f60c8aae86a179f64ad3a'
 assert thermal()<76000
assert not P(tmp).exists()
assert P('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status').read_text().strip()=='suspended'
print(json.dumps(dict(abi='AArch64',source='synthetic',planes=1,sha=sha,peak=max(temps),checks=len(temps),isp='suspended',before=start,after=thermal(),cleanup=True)))'''.replace('LIB_SHA',digest).replace('PAYLOAD_SHA',hashlib.sha256(lib+profiles).hexdigest())
compile(target,'arm','exec')
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='31208d0808a8752e607ac82f28ca04b05c71a018f7e3b1e55e18d6c6ea51c819'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_OK","for n in 14430000.exynos_is 14410000.is_sensor1;do test \"$(cat /sys/bus/platform/devices/$n/power/runtime_status)\" = suspended || exit 21; done;test \"$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs)\" = 1 && test \"$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)\" -gt 65536 || exit 22;echo OBS=CAM_IDLE","","for n in 14430000.exynos_is 14410000.is_sensor1;do test \"$(cat /sys/bus/platform/devices/$n/power/runtime_status)\" = suspended || exit 21; done;echo OBS=CAM_IDLE_END","test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test $# -eq 3 || exit 33;for t;do test \"$(cat \"$t/mode\")\" = enabled || exit 34;v=$(cat \"$t/temp\");test \"$v\" -ge 5000 && test \"$v\" -lt 76000 && test \"$v\" -ne 10000 || exit 35;done;echo OBS=THERMAL_END"]
import socket,struct,fcntl,time
cmd='import fcntl as f,os,struct as s,socket as z;c=z.socket(z.AF_UNIX);c.settimeout(2);c.connect(chr(0)+"ADDR");assert s.unpack("3i",c.getsockopt(1,17,12))[:2]==(PID,UID);h=os.open("/dev/dma_heap/system-uncached",os.O_RDWR|os.O_NOFOLLOW);d=[s.unpack("QIIQ",f.ioctl(h,0xc0184800,s.pack("QIIQ",(n+4095)&~4095,0,os.O_RDWR|os.O_CLOEXEC,0)))[1] for n in (460800,)];os.close(h);assert len(set(d))==1 and z.send_fds(c,[b"1"],d)==1;[os.close(i) for i in d];c.close();print("OBS=DMA1_OK")'
dry=sys.argv[2]=='dry'
if dry:
 address='e850-'+'a'*24;pid='9999999';uid='59999'
else:
 session=s.Popen(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','-o','ConnectTimeout=8','e850','python3 -I -c '+shlex.quote(target)],stdin=s.PIPE,stdout=s.PIPE,stderr=s.PIPE)
 session.stdin.write(lib+profiles);session.stdin.close();session.stdin=None
 first=session.stdout.readline().decode('ascii').strip()
 if not first:
  errors=session.stderr.read()
  raise RuntimeError((session.wait(),len(errors),re.findall(rb'line (\d+),|([A-Za-z]+Error):',errors)))
 address,pid,uid=first.split()
assert re.fullmatch(r'e850-[0-9a-f]{24}',address) and re.fullmatch('[1-9][0-9]{0,6}',pid) and re.fullmatch('[1-9][0-9]{3,4}',uid) and 1000<=int(uid)<60000
cmd=cmd.replace('ADDR',address).replace('PID',pid).replace('UID',uid)
compile(cmd,'sender','exec')
extra[2]="timeout 5 python3 -I -c '"+cmd+"'"
lines=[];marks=[]
for s in extra:
 mark='WIFI_CHECK_'+token+'_'+str(len(marks))
 marks.append(mark)
 lines.append("( "+guard+s+" ); printf '\\n%s %s\\n' "+mark+' "$?"')
for line in lines:
 assert len(line.encode())<=1000
 subprocess.run(['bash','-n','-c',line],check=True)
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
assert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])
assert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\nx','bad=0'])
assert len(marks)==len(extra) and len(set(marks))==len(marks)
print('COUNT',len(marks),'MAX',max(map(len,lines)))
if dry:
 from unittest.mock import patch
 import mmap
 addr='e850-'+secrets.token_hex(12)
 def alloc(h,op,data):
  n,fd,flags,mode=struct.unpack("QIIQ",data)
  assert h>=0 and op==0xc0184800 and flags==os.O_CLOEXEC|os.O_RDWR and fd==mode==0
  fd=os.memfd_create('test');os.ftruncate(fd,n);return struct.pack("QIIQ",n,fd,flags,mode)
 with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
  sock.bind('\0'+addr);sock.listen(2);sock.settimeout(2)
  for who in (os.getuid()+1,os.getuid()):
   fixture=cmd.replace(address,addr).replace('('+pid+','+uid+')',str((os.getpid(),who)))
   with patch('os.open',lambda *a:os.dup(1)),patch('fcntl.ioctl',side_effect=alloc):
    try:exec(fixture,{})
    except AssertionError:assert who!=os.getuid()
    else:assert who==os.getuid()
   client,_=sock.accept()
   with client:
    msg,items,fl,_=socket.recv_fds(client,1,6)
    assert not fl and len(items)==(1 if who==os.getuid() else 0)
    for fd in items:os.close(fd)
 print('PEER_OK',len(target))
 sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if res['details']!=['THERMAL_OK','CAM_IDLE','DMA1_OK','CAM_IDLE_END','THERMAL_END']:sys.exit(2)

result,err=session.communicate(timeout=8)
if session.returncode or err:
 raise RuntimeError((session.returncode,len(err),re.findall(rb'line (\d+),|([A-Za-z]+Error):',err)))
fd,path=tempfile.mkstemp(prefix='e850-isp-save-',dir=P.home()/'.local/share/e850-evidence',suffix='.json')
with os.fdopen(fd,'wb') as f:f.write(result)
data=json.loads(result)
assert data['abi']=='AArch64' and data['cleanup'] and data['source']=='synthetic' and data['planes']==1 and data['isp']=='suspended'
print(P(path).name,len(result),hashlib.sha256(result).hexdigest(),data)
PY
```

### NV12 파일 판독과 화면 변환

WSL Ubuntu · SHA256 `4403e2e09a6625ef178dd1741223db799808a613c1d24232a635cac16c0e2582`

```bash
python3 -I - <<'PY'
import hashlib,os,json,runpy,subprocess as sp,tempfile,stat
from pathlib import Path as P
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-output-review-'))
print(d)
p=P('tools/desktop')
for f,h in [('e850-nv12.c','a60396bd6e2ee055f71ec8118916b0458c9ab4dbc017bcc5f84f82687b315d60'),('e850-preview.py','181e37c10a3745b111098d562516094e005ca79030324396f955f96ab7e104a1')]:
 assert hashlib.sha256((p/f).read_bytes()).hexdigest()==h
sp.run(['gcc','-shared','-fPIC','-Werror','-Wall','-Wextra','-O2',p/'e850-nv12.c','-o',d/'e850-nv12.so'],check=True)
render=runpy.run_path(str(p/'e850-preview.py'))['convert_frame'](d,False)
review=runpy.run_path(str(p/'e850_ov5647_color.py'))['review_output']
src=P('/tmp/e850-isp-observe-u0na23x_/aarch64-linux-gnu-gcc')
def expect_error(f):
 try:f()
 except (OSError,ValueError):return
 raise AssertionError('accepted wrong input')
for i,(b,means,expected) in enumerate([
 ((src/'m0p.nv12').read_bytes(),[0,255,127,90,180],(False,False,False)),
 ((src/'flat.nv12').read_bytes(),[0,0,0,0,0],(True,False,True)),
 (bytes(range(256))*1200+bytes([128])*153600,[0,255,127,128,128],(False,True,False)),
 (bytes([128])*460800,[128]*5,(True,True,False))]):
 q=d/str(i)
 q.mkdir(mode=0o700)
 f=q/'m0p.nv12'
 obs=dict(request=12,frame=17,capture_error=0,stop_error=0,save_error=0)
 obs.update(zip(('y_min','y_max','y_mean','u_mean','v_mean'),means))
 def call(o=obs,conv=render):return review(q,o,conv,source='synthetic')
 f.write_bytes(b[:-1])
 expect_error(call)
 f.write_bytes(b)
 for name in ('capture_error','stop_error','save_error','frame','y_mean'):
  expect_error(lambda:call(dict(obs,**{name:0 if name=='frame' else -1})))
 expect_error(lambda:call(conv=lambda x:b''))
 assert not (q/'review.json').exists() and not (q/'m0p.ppm').exists()
 a=call()
 assert (a['flat_y'],a['neutral_uv'],a['all_zero'])==expected
 expect_error(call)
 assert json.loads((q/'review.json').read_bytes())==a and a['source']=='synthetic'
 assert all(stat.S_IMODE(z.stat().st_mode)==0o600 for z in q.iterdir())
 ppm=(q/'m0p.ppm').read_bytes()
 assert hashlib.sha256(ppm).hexdigest()==a['ppm_sha256']
 if i>=2:assert ppm[15:]==b''.join(bytes([n])*3 for n in b[:307200])
 if i==0:assert a['black_y']==a['white_y']==1200 and a['nv12_sha256']=='864efef7f1ef6cc5332ea1f596a9322230c6c10d729f60c8aae86a179f64ad3a'
 print(i,expected,a['ppm_sha256'])
print('REVIEW_OK images=4 negative=32')
PY
```

### Python 호출과 C 자동 종료의 연결

WSL Ubuntu · SHA256 `df04b2c3d6ae3bfaa7ffd5a9532db703a037160e6b83512463a3f3b96cd72101`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import tempfile,subprocess as sp,os,runpy,time,hashlib,ctypes as c,json,errno
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-joined-'))
print(d,flush=True)
p=P('tools/desktop')
f=P('/tmp/e850-isp-observe-u0na23x_/trial.c')
assert hashlib.sha256(f.read_bytes()).hexdigest()=='98ec6c3b2a214a805fc9d5ce74c421e3efde682a86ca9be4ab142df26299975f'
s=f.read_text().split(' struct e850_observation r;')[0]
s=s[:s.index('static int check(void *ctx)')]+s[s.index('static int run(int fault'):]
s=s.replace('if(fd==root)return fstatat(root,','if(fd<100)return fstatat(fd,').replace('static int root,syncs','static int syncs')
s=s.replace('static int run(int fault,int waits,int variant) {','struct e850_session s;struct e850_trial t;\nint prepare(int fault,int waits,int variant) {')
s=s.replace(' struct e850_session s={0};',' memset(&s,0,sizeof s);').replace(' struct e850_trial t={0};',' memset(&t,0,sizeof t);')
s+=r'''
 return 0;
}
void *session(void){return &s;}
void *trial(void){return &t;}
int stopped_clean(void){return started==1 && stopped==1 && stop_calls==5 && !mask && s.ended;}
int never_started(void){return !started && !s.started;}
unsigned result_size(void){return sizeof(struct e850_observation);}
'''
(d/'mock.c').write_text(s)
sp.run(['gcc','-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(p),'-I/tmp/e850-ov-abi-cBTys0Tg','-Wl,-z,defs,--wrap=ioctl,--wrap=stat,--wrap=fstat,--wrap=fcntl',d/'mock.c',p/'e850-isp-session.c','-o',d/'mock.so'],check=True)
lib=c.CDLL(str(d/'mock.so'))
lib.session.restype=lib.trial.restype=c.c_void_p
m=runpy.run_path(str(p/'e850_ov5647_color.py'))
assert lib.result_size()==c.sizeof(m['Observation'])==44
render=runpy.run_path(str(p/'e850-preview.py'))['convert_frame'](P('/tmp/e850-output-review-gaew3s0o'),False)
for variant,code in [(0,0),(29,0),(6,errno.EBADMSG),(26,errno.EIO),(34,errno.EIO),(35,errno.ERANGE),(36,errno.EIO),(37,errno.EEXIST)]:
 q=d/str(variant);q.mkdir(mode=0o700)
 if variant==37:(q/'review.json').write_bytes(b'old')
 assert not lib.prepare(0,15,variant)
 calls=[]
 def monitor():
  calls.append(1)
  if variant==34 and len(calls)==2:raise RuntimeError('kmsg gap')
  if variant==35:return 76000
  if variant==36:return None
  return 44300
 try:
  report=m['collect_and_review'](lib,lib.session(),lib.trial(),12,time.monotonic_ns()+2000000000,monitor,render,q,source='synthetic')
 except OSError as e:
  if variant==37:assert isinstance(e,FileExistsError) and (q/'review.json').read_bytes()==b'old'
  else:assert e.errno==code and not list(q.iterdir())
  if variant==34:assert isinstance(e.__cause__,RuntimeError)
 else:
  assert code==0 and json.loads((q/'review.json').read_bytes())==report
  assert report['request']==12 and report['frame']==17 and report['peak_mc']==44300
  assert report['all_zero']==(variant==29) and report['flat_y']==(variant==29)
  assert report['source']=='synthetic' and len(list(q.iterdir()))==3
  print(variant,report['nv12_sha256'],report['ppm_sha256'])
 if variant>=35:assert lib.never_started()
 else:assert lib.stopped_clean()
print('JOINED_OK output=2 rejected=6')
PY
```

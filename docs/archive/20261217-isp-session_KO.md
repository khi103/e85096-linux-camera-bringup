# OV5647 한 프레임의 ISP 입력 연결과 회수 시험

2026-12-17 KST · 9f910bc [큐 순서](20261217-isp-queues_KO.md) 다음 개발 단계. [구현](../../tools/desktop/e850-isp-session.c)과 [호출 조건](../../tools/desktop/e850-isp-session.h)은 실험 전용이다. 기존 RAW 아이콘이나 부팅 서비스에서 부르지 않는다. 아래 재현은 WSL 모의 호출과 ARM64 메모리 시험이다. 센서 스트리밍과 DDK 작동을 입증하지 않는다.

## 입력 연결

같은 [N23 고정 소스](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/tree/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23)에서 ExynosCameraFrameFactory.cpp의 m_getSensorId, ExynosCameraFrameFactoryPreview.cpp의 노드와 EOS, ExynosCameraMCPipe.cpp의 m_setInput·m_setSetfile, ExynosCameraCommonEnum.h의 M2M=0·OTF=1을 사용했다. Linux PABLO is-video.h의 일반 프리뷰 전면 비트 조합은 (1 << 16) | (상위 vid << 8) | (OTF << 4) | leader다. OTF란 중간 메모리 큐 없이 다음 블록에 바로 전달하는 방식이다.

| S_INPUT 순서 | 영상 노드 | 입력값 | 역할 |
|---|---|---|---|
| SS1 | 102 | 0x10201 | 센서 리더 |
| VC0 | 214 | 0x10200 | SS1에서 31S로 연결 |
| 31P | 122 | 0x11410 | 3AA 출력 |
| 31S | 120 | 0x17210 | VC0에서 직접 수신 |
| I0S | 130 | 0x11600 | 31P 메모리 입력 |
| M0P | 170 | 0x13c10 | NV12 출력 |
| M0S | 160 | 0x11e10 | ISP에서 직접 수신 |

- 센서 엔드포인트를 먼저 확보하고 나머지 여섯 노드를 같은 세션에서 연 상태가 입력 조건이다. is-devicemgr.c가 센서의 next_device를 설정한다. SS1 입력 지정 직후 IS_END_OF_STREAM(+58)은 is_video_s_ctrl → is_ischain_open_wrap(true)로 개방을 마무리한다. HAL 3.2와 VGA 센서 크기를 지정한다. 나머지 입력에서 is_ischain_init_wrap은 열린 그룹 수와 초기화 수가 같을 때 연결한다. is-groupmgr.c는 다음 그룹의 source_vid가 앞 그룹에 존재해야 한다. 일반 프리뷰 번호 0은 I0S에 제어로 지정한다. 번호 자체가 튜닝을 제공하지 않는다.
- e850_configure → 각 S_FMT·REQBUFS(4)·QUERYBUF(모든 인덱스) → e850_begin → e850_start_queues → M0P·31P·SS1 QBUF → 센서 시작 → e850_advance 순으로 호출한다. SS1의 BG10 평면 384000 B, 31P와 I0S의 BA81 307200 B, M0P의 NV12 460800 B와 각 51200 B 메타데이터를 구분한다. 단일 프레임 시험에서 0번 슬롯만 쓴다. VC0는 OTF 연결이며 추가 RAW 저장 요청을 넣지 않는다. 31S 메타데이터의 BG12는 N23 전면 설정에서 가져왔다. 해당 보드 RAW10과의 실측이 필요하다.
- SS1과 31P 회수가 모두 끝나면 e850_submit_isp가 31P 영상과 SS1 메타데이터를 I0S로 전달한다. M0P와 I0S 회수 후에만 NV12 포인터를 돌려준다. 제출 실패는 재시도하지 않는다. e850_end는 센서 종료와 큐별 종료 오류를 따로 남긴다. 상위 호출자는 유효한 DMA-BUF와 쓰기 가능한 매핑, 기존 76°C·커널 감시·시간 제한·복구 조건, 모든 종료 경로의 기기 해제 후 메모리 정리를 책임진다. 하드웨어 호출을 위한 실행 프로그램에는 연결하지 않았다.
- is-device-sensor_v2.c의 e850_raw_sensor_only는 ischain 연결 시 거짓이다. 기존 VC0 성공을 31P 성공으로 계산하지 않는다.

## 검증 결과

최초 WSL 시험 SHA256 `81b97f5897edabde85b77fc0042e6afff750c62e65f15201b5686f7657feb11a`, session.c `72888d041d544c16862d8836ff3442aca517b458de6f0e38f239f6f83ee22ed5`. `MISSED variant=10`으로 I0S 메타데이터가 51200 B에서 51199 B로 줄어도 성공한 결함을 재현했다. [프레임 회수](../../tools/desktop/e850-isp-frame.c)에서 OUTPUT의 큐 종류·메모리·길이·오프셋·실제 사용량을 확인한다. CAPTURE에서 bytesused가 0일 수 있는 기존 분기를 보존한다.

수정 후 WSL ASan·UBSan 및 QEMU ARM64 각각 `SESSION_OK timings=16 faults=61 mismatch=18`. 네 큐의 첫 회수 지연 조합 16개, ioctl 위치별 실패 61개, 기술자·버퍼·카운터·요청 불일치 18개다. 대역이 조건을 검사했으며 실제 커널이 해당 입력을 수락했다는 증거는 없다. WSL /tmp/e850-isp-session-ZKgQXf27. ARM64 arm-test `0d8344dcd06a51d0634ed3a4359617325ff144f14b356aa23d39e0a6fd08ef84`, session.so `005f0809742c3aa22f2d66a83161deb34d646955f26ac3bb24776dba96208554`. 아래 검사에서는 소스 파일 해시도 출력한다. 원본 헤더는 [N23 취득 절차](20261216-isp-resume_KO.md), 색 보정 입력은 [고정 JSON](20261217-ov5647-color_KO.md)을 따른다. 실제 임시 경로는 해당 실험의 기록이다.

### 오류 수정 후 WSL과 ARM64 대역

WSL Ubuntu · SHA256 `9a4e2817005e3c49334f2e3177a38ea8a546398a91d9ab956926f886b119b427`

```bash
set -euo pipefail
umask 077
d=$(mktemp -d /tmp/e850-isp-session-XXXXXXXX)
echo "$d"
cd tools/desktop
h=/tmp/e850-ov-abi-cBTys0Tg
echo "4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b  $h/fimc-is-metadata_exynos3830.h"|sha256sum -c -
cat > "$d/session.c" <<'C'
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <fcntl.h>
#include "e850-isp-frame.c"
#include "e850-isp-session.h"
static const int dev[]={102,214,120,122,130,170,160};
static volatile int count,fail,delay,bad,started,stopped,queued,released,mask;
static _Alignas(8) uint8_t img[3][E850_NV12],meta[3][E850_META];
static int input,ctrl;
int __wrap_stat(const char *p,struct stat *s) {
 int id=0;assert(sscanf(p,"/dev/video%d",&id)==1);
 s->st_mode=S_IFCHR;s->st_rdev=id;return 0;
}
int __wrap_fstat(int fd,struct stat *s) {
 s->st_mode=S_IFCHR;s->st_rdev=fd;return 0;
}
int __wrap_fcntl(int fd,int op,...){
 assert(op==F_GETFL && fd>0);return O_RDWR|O_NONBLOCK;
}
static int reject(int e){errno=e;return -1;}
int __wrap_ioctl(int fd,unsigned long op,...) {
 va_list a;va_start(a,op);
 void *arg=va_arg(a,void *);va_end(a);
 assert(fd>=100);
 int call=++count;
 if(call==fail)return reject(EIO);
 unsigned type=fd==102||fd==130?10:9;
 unsigned bytes=fd==102||fd==214?384000:fd==170?460800:307200;
 if(op==VIDIOC_S_INPUT){
  static const int order[]={102,214,122,120,130,170,160};
  static const unsigned word[]={0x10201,0x10200,0x11410,0x17210,0x11600,0x13c10,0x11e10};
  assert(input<7 && fd==order[input] && *(unsigned*)arg==word[input]);
  if(input)assert(ctrl==3);
  input++;return 0;
 }
 if(op==VIDIOC_S_CTRL){
  struct v4l2_control *c=arg;
  unsigned id=c->id-0x009a1000;
  if(id==14){
   assert(fd==102);
   if(c->value){assert(queued==3 && mask==31);started++;}
   else stopped++;
   return 0;
  }
  static const unsigned key[]={58,902,69,51};
  static const int val[]={1,1,0x28001e0,0};
  assert(ctrl<4 && id==key[ctrl] && c->value==val[ctrl]);
  assert(ctrl==3?(input==7 && fd==130):(input==1 && fd==102));
  ctrl++;return 0;
 }
 assert(fd!=120 && fd!=160 && ctrl==4);
 if(op==VIDIOC_S_FMT){
  struct v4l2_format *f=arg;
  assert(f->type==type && f->fmt.pix_mp.width==640 && f->fmt.pix_mp.height==480);
  assert(f->fmt.pix_mp.pixelformat==(fd==170?V4L2_PIX_FMT_NV12:bytes==384000?V4L2_PIX_FMT_SBGGR10:V4L2_PIX_FMT_SBGGR8));
  if(bad==1)f->fmt.pix_mp.width++;
  return 0;
 }
 if(op==VIDIOC_REQBUFS){
  struct v4l2_requestbuffers *r=arg;
  assert(r->type==type && r->count==4 && r->memory==4);
  if(bad==2)r->count=3;
  return 0;
 }
 if(op==VIDIOC_STREAMON || op==VIDIOC_STREAMOFF){
  assert(*(unsigned*)arg==type);
  unsigned bit=fd==170?1:fd==130?2:fd==122?4:fd==214?8:16;
  if(op==VIDIOC_STREAMON){assert((unsigned)mask==bit-1);mask|=bit;}
  else {assert(mask&bit);mask&=~bit;released++;}
  return 0;
 }
 struct v4l2_buffer *b=arg;
 struct v4l2_plane *p=b->m.planes;
 assert(b->type==type && b->memory==4);
 if(op==VIDIOC_QUERYBUF){
  assert(b->index<4 && b->length>=2);
  b->length=2;p[0].length=bytes;p[1].length=51200;
  if(bad==3 && fd==170 && b->index==3)p[1].length--;
  return 0;
 }
 assert(b->index==0 && b->length==2 && mask==31 && fd!=214);
 int x=fd==102?0:fd==170?2:1;
 int image=20+2*x, shot=fd==130?21:image+1;
 if(op==VIDIOC_QBUF){
  const int order[]={170,122,102,130};
  assert(queued<4 && fd==order[queued]);
  assert(p[0].m.fd==image && p[1].m.fd==shot);
  assert(p[0].length==bytes && p[1].length==51200);
  if(fd==130 && bad==4)return reject(EAGAIN);
  queued++;return 0;
 }
 assert(op==VIDIOC_DQBUF && started==1);
 int bit=fd==102?1:fd==122?2:fd==170?4:8;
 if(delay&bit){delay&=~bit;return reject(EAGAIN);}
 p[0].m.fd=image;p[1].m.fd=shot;
 p[0].length=bytes;p[1].length=51200;
 if(type==10){p[0].bytesused=bytes;p[1].bytesused=51200;}
 if(bad==15 && fd==130)p[0].data_offset++;
 if(bad==16 && fd==130)p[0].bytesused--;
 if(bad==17 && fd==102)p[1].bytesused--;
 if(bad==18 && fd==130)b->memory=V4L2_MEMORY_MMAP;
 if(fd==102)((Shot*)meta[0])->shot.dm.request.frameCount=17;
 if(fd==122||fd==170){
  Stream *m=(void*)meta[x];
  m->fcount=17;m->findex=0;m->rcount=12;m->fvalid=1;
  memcpy(m->output_crop_region,vga,sizeof(vga));
  if(bad==5 && fd==122)m->rcount++;
  if(bad==6 && fd==170)m->fcount++;
  if(bad==7 && fd==170)m->findex++;
 }
 if(bad==8 && fd==102)b->flags|=V4L2_BUF_FLAG_ERROR;
 if(bad==9 && fd==130)p[1].m.fd++;
 if(bad==10 && fd==130)p[1].length--;
 return 0;
}
static int run(int fault,int waits,int variant) {
 struct e850_session s={0};
 struct e850_trial t={0};
 count=started=stopped=queued=released=mask=0;
 ctrl=input=0;fail=fault;delay=waits;bad=variant;
 int fds[E850_NODES];memcpy(fds,dev,sizeof dev);
 if(bad==11)fds[2]=fds[1];
 int rc=e850_configure(&s,fds);
 if(rc){assert(!started && !mask && e850_configure(&s,fds)==-EBUSY);return rc;}
 memset(meta,0,sizeof meta);
 struct e850_pair *pairs[]={&t.ss1,&t.p31,&t.m0p};
 for(int i=0;i<3;i++)*pairs[i]=(struct e850_pair){20+2*i,21+2*i,img[i],meta[i],sizeof img[i],sizeof meta[i]};
 Shot *shot=(void*)meta[0];
 shot->shot.ctl.aa.aeTargetFpsRange[0]=shot->shot.ctl.aa.aeTargetFpsRange[1]=60;
 assert(!e850_31s(shot,E850_META,12,V4L2_PIX_FMT_SBGGR12));
 if(bad==12)shot->setfile=3;
 if(bad==13)t.ss1.image_fd=t.p31.meta_fd;
 if(bad==14)shot->node_group.capture[1].vid=114;
 rc=e850_begin(&s,&t,12);
 if(!rc){
  for(int i=0;i<8;i++){rc=e850_advance(&s,&t);if(rc!=-EAGAIN)break;}
  assert(rc!=-EAGAIN);
  if(!rc)assert(t.nv12==img[2] && queued==4 && !delay);
 }
 if(s.started){
  int end=e850_end(&s),saved=count;
  assert(e850_end(&s)==end && count==saved);
  assert(e850_advance(&s,&t)==-EINVAL && e850_begin(&s,&t,12)==-EBUSY);
  if(!end)assert(!mask && (!started||stopped));
  if(!rc)rc=end;
 }
 if(rc && s.fatal)assert(!t.nv12);
 return rc;
}
int main(void){
 assert(run(0,0,0)==0);
 int n=count;
 for(int j=1;j<16;j++)assert(!run(0,j,0));
 for(int j=1;j<=n;j++)assert(run(j,0,0)<0);
 for(int j=1;j<=18;j++){
  if(run(0,0,j)>=0){fprintf(stderr,"MISSED variant=%d\n",j);return 1;}
 }
 printf("SESSION_OK timings=16 faults=%d mismatch=18\n",n);
}
C
flags=(-std=gnu11 -I. -I"$h" -O2 -Wall -Wextra -Werror)
wrap=(-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl)
gcc "${flags[@]}" "${wrap[@]}" -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie "$d/session.c" e850-isp-session.c -o "$d/test"
"$d/test"
aarch64-linux-gnu-gcc "${flags[@]}" "${wrap[@]}" "$d/session.c" e850-isp-session.c -o "$d/arm-test"
aarch64-linux-gnu-gcc "${flags[@]}" -fPIC -shared -Wl,-z,defs,-z,relro,-z,now e850-isp-{frame,session}.c e850-nv12.c -o "$d/session.so"
qemu-aarch64-static -L /usr/aarch64-linux-gnu "$d/arm-test"
sha256sum "$d/arm-test" "$d/session.so" e850-isp-{frame,session}.[ch]
```

### 보드용 모의 라이브러리 격리

WSL Ubuntu · SHA256 `be78699bc341bc13ae58264788c49f7f91ce9cdf2f638a6b791cd8962552faf5`

```bash
set -euo pipefail
umask 077
d=$(mktemp -d /tmp/e850-isp-planes-XXXXXXXX)
echo "$d"
cd tools/desktop
h=/tmp/e850-ov-abi-cBTys0Tg
f=/tmp/e850-isp-session-ZKgQXf27/session.c
echo "dce79c25abb39ffb06bc711ba0516f697533efda561c9ed0c28f6f27898fadf7  $f"|sha256sum -c -
python3 -I - "$f" "$d/mock.c" <<'PY'
import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text().split('int main(void){')[0]
s=s.replace('static _Alignas(8) uint8_t img[3][E850_NV12],meta[3][E850_META];','''static uint8_t *img[3], *meta[3];
static int dma[6];
static const struct e850_color *profile;''')
s=s.replace('20+2*x, shot=fd==130?21:image+1','dma[2*x], shot=fd==130?dma[1]:dma[2*x+1]')
s=s.replace('memset(meta,0,sizeof meta);','for(int i=0;i<3;i++)memset(meta[i],0,E850_META);')
s=s.replace('20+2*i,21+2*i,img[i],meta[i],sizeof img[i],sizeof meta[i]','dma[2*i],dma[2*i+1],img[i],meta[i],i==0?384000:i==1?307200:460800,E850_META')
s=s.replace('if(bad==12)','assert(!e850_set_color(shot,E850_META,profile));if(bad==12)')
s=s.replace('if(fd==102)((Shot*)','''if(fd==130){
   Shot *r=(void*)meta[0];
   assert(!memcmp(r->shot.ctl.color.gains,profile->gains,16));
   for(int i=0;i<9;i++)assert(r->shot.ctl.color.transform[i].num==profile->matrix[i]);
 }
 if(fd==102)((Shot*)''')
s+='''
__attribute__((visibility("default")))
int exercise(int *fds, void **maps, const struct e850_color *profiles) {
 for(int i=0;i<3;i++){img[i]=maps[2*i];meta[i]=maps[2*i+1];}
 memcpy(dma,fds,sizeof(dma));
 for(int i=0;i<3;i++){
  profile=profiles+i;
  if(run(0,1<<i,0))return -1;
  if(run(0,8,10)!=-EPROTO)return -2;
 }
 return 6;
}
'''
Path(sys.argv[2]).write_text(s)
PY
for arch in gcc aarch64-linux-gnu-gcc; do
 "$arch" -std=gnu11 -I. -I"$h" -O2 -Wall -Wextra -Werror -fPIC -fvisibility=hidden -shared -Wl,-z,defs,-z,relro,-z,now -Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl "$d/mock.c" e850-isp-session.c -o "$d/$arch.so"
 aarch64-linux-gnu-nm -D "$d/$arch.so" > "$d/$arch.sym"
 test "$(awk '$2=="T"{print $3}' "$d/$arch.sym")" = exercise
 if grep -E ' U (ioctl|open|openat|stat|fstat|fcntl|system|exec|syscall)' "$d/$arch.sym"; then exit 1;fi
done
ls -l "$d/"*.so
sha256sum "$d/"*.so "$d/mock.c"
```

### WSL에서 Windows SSH를 통한 임시 메모리 시험

WSL Ubuntu · SHA256 `1aa2ade51f93ca6b677115cdd4e2f13b81480f56466a71932fd80d6d91c207d5`

```bash
python3 -I - send <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:
  import re
  print('SSH_STOP',r.returncode,len(r.stderr),re.findall(rb'line (\d+),',r.stderr),re.findall(rb'([A-Za-z]+Error):',r.stderr))
  raise RuntimeError('target stop')
 return r.stdout
import sys,shlex
lib=P('/tmp/e850-isp-planes-zHejSzfi/aarch64-linux-gnu-gcc.so').read_bytes()
digest='9f22c162d96fc31e676eb36f5ae050877046c3e26339499fc4d69f890dc3a8a0'
assert len(lib)==72008 and hashlib.sha256(lib).hexdigest()==digest
import runpy
make=runpy.run_path('tools/desktop/e850_ov5647_color.py')['reference_color']
profiles=b''.join(bytes(make('/tmp/e850-color-bVjudNUM/ov5647.json',k)) for k in (3000,4700,6500))
assert len(profiles)==156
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
payload=sys.stdin.buffer.read(72165)
assert hashlib.sha256(payload).hexdigest()=='PAYLOAD_SHA'
blob,profiles=payload[:72008],payload[72008:]
assert len(blob)==72008 and hashlib.sha256(blob).hexdigest()=='LIB_SHA'
with tempfile.TemporaryDirectory(dir=base) as tmp,ExitStack() as stack:
 path=P(tmp)/'frame.so'
 with path.open('xb') as fh:assert fh.write(blob)==len(blob)
 assert hashlib.sha256(path.read_bytes()).hexdigest()=='LIB_SHA'
 a=c.CDLL(str(path))
 import resource
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 heap=P('/dev/dma_heap/system-uncached')
 assert heap.is_char_device()
 hf=os.open(heap,os.O_CLOEXEC|os.O_RDWR|os.O_NOFOLLOW)
 stack.callback(os.close,hf)
 fds=(c.c_int*6)()
 maps=(c.c_void_p*6)()
 for i,n in enumerate((384000,51200,307200,51200,460800,51200)):
  req=bytearray(struct.pack('<QIIQ',(n+4095)&~4095,0,os.O_CLOEXEC|os.O_RDWR,0))
  fcntl.ioctl(hf,0xc0184800,req)
  fd=struct.unpack_from('<I',req,8)[0]
  stack.callback(os.close,fd)
  assert fd not in (102,214,120,122,130,170,160)
  b=stack.enter_context(mmap.mmap(fd,n))
  maps[i]=c.addressof(c.c_char.from_buffer(b))
  fds[i]=fd
 assert len(set(fds))==len(set(maps))==6
 a.exercise.argtypes=[c.POINTER(c.c_int),c.POINTER(c.c_void_p),c.c_void_p]
 assert a.exercise(fds,maps,c.create_string_buffer(profiles))==6
 assert thermal()<76000
assert not P(tmp).exists()
assert P('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status').read_text().strip()=='suspended'
print(json.dumps(dict(abi='AArch64',profiles=3,planes=6,tests=6,isp='suspended',before=start,after=thermal(),cleanup=True)))'''.replace('LIB_SHA',digest).replace('PAYLOAD_SHA',hashlib.sha256(lib+profiles).hexdigest())
compile(target,'arm','exec')
if sys.argv[1]=='dry':
 import ctypes as c,mmap
 host=P('/tmp/e850-isp-planes-zHejSzfi/gcc.so')
 assert hashlib.sha256(host.read_bytes()).hexdigest()=='c2a342941e15fe354bd88c4ed3663efd2c73a866e91f5e03f8c3066b70dd3497'
 a=c.CDLL(str(host))
 fds=(c.c_int*6)(3,4,5,6,7,8)
 mem=[mmap.mmap(-1,n) for n in (384000,51200,307200,51200,460800,51200)]
 maps=(c.c_void_p*6)(*[c.addressof(c.c_char.from_buffer(b)) for b in mem])
 assert a.exercise(fds,maps,c.create_string_buffer(profiles))==6
 for b in mem:b.close()
 assert len(target)<7000
if sys.argv[1]=='send':
 result=ssh('python3 -I -c '+shlex.quote(target),lib+profiles)
 fd,path=tempfile.mkstemp(prefix='e850-isp-planes-',dir=P.home()/'.local/share/e850-evidence',suffix='.json')
 with os.fdopen(fd,'wb') as f:f.write(result)
 data=json.loads(result)
 assert data['abi']=='AArch64' and data['cleanup'] and data['profiles']==3 and data['isp']=='suspended'
 print(P(path).name,len(result),hashlib.sha256(result).hexdigest(),data)
else:print('DRY_OK',len(target))
PY
```

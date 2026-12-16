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

### COM12 할당과 기존 SSH 계정의 버퍼 수신

WSL Ubuntu · SHA256 `70c5bf8777beb65e5a585f9c3ee055202411a1cfcb9076718dee2e549d2d4f24`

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
   assert msg==b'6' and len(received)==6 and not flags
 fds=(c.c_int*6)(*received)
 maps=(c.c_void_p*6)()
 for i,n in enumerate((384000,51200,307200,51200,460800,51200)):
  fd=fds[i]
  assert os.fstat(fd).st_size==(n+4095)&~4095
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
cmd='import fcntl as f,os,struct as s,socket as z;c=z.socket(z.AF_UNIX);c.settimeout(2);c.connect(chr(0)+"ADDR");assert s.unpack("3i",c.getsockopt(1,17,12))[:2]==(PID,UID);h=os.open("/dev/dma_heap/system-uncached",os.O_RDWR|os.O_NOFOLLOW);d=[s.unpack("QIIQ",f.ioctl(h,0xc0184800,s.pack("QIIQ",(n+4095)&~4095,0,os.O_RDWR|os.O_CLOEXEC,0)))[1] for n in (384000,51200,307200,51200,460800,51200)];os.close(h);assert len(set(d))==6 and z.send_fds(c,[b"6"],d)==1;[os.close(i) for i in d];c.close();print("OBS=DMA6_OK")'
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
    assert not fl and len(items)==(6 if who==os.getuid() else 0)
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
if res['details']!=['THERMAL_OK','CAM_IDLE','DMA6_OK','CAM_IDLE_END','THERMAL_END']:sys.exit(2)

result,err=session.communicate(timeout=8)
if session.returncode or err:
 raise RuntimeError((session.returncode,len(err),re.findall(rb'line (\d+),|([A-Za-z]+Error):',err)))
fd,path=tempfile.mkstemp(prefix='e850-isp-planes-',dir=P.home()/'.local/share/e850-evidence',suffix='.json')
with os.fdopen(fd,'wb') as f:f.write(result)
data=json.loads(result)
assert data['abi']=='AArch64' and data['cleanup'] and data['profiles']==3 and data['isp']=='suspended'
print(P(path).name,len(result),hashlib.sha256(result).hexdigest(),data)
PY
```

## COM12와 SSH 결합 결과

처음에는 일반 계정이 heap을 직접 열어 대상 38행에서 PermissionError가 발생했다. 장치 권한을 변경하지 않았다. 기존 COM12 제어기는 부팅 식별, USB 상태, ext4, 온도 76°C 미만·비모의, 카메라 두 블록 절전과 DVFS, 여유 메모리를 확인했다. 관리자 프로세스는 지정된 SSH 프로세스의 PID·UID를 확인한 뒤 할당한 파일 기술자 6개만 SCM_RIGHTS로 전달했다. 수신자는 관리자 UID와 개수·크기·고유성을 확인했다. WSL에서 pair dry로 다른 UID 거부도 확인했다.

2026-12-17 00:35 KST 보드 실측. COM12 명령 5개 최대 912 B 모두 RC 0. THERMAL_OK → CAM_IDLE → DMA6_OK → CAM_IDLE_END → THERMAL_END. 일반 계정이 실제 DMA-BUF 6개를 매핑하고 3000·4700·6500 K 각각 정상 전달과 짧은 메타데이터 거부를 확인했다. 시험용 라이브러리의 카메라 ioctl은 대역이고 메모리 할당만 실제 장치에서 실행했다. 수신 전후 44°C, ISP suspended, 임시 파일 정리 완료. 프레임 출력과 색 정확도는 미실측이다.

WSL 개인 증거 폴더 `~/.local/share/e850-evidence`에 아래 두 원본을 보관한다. Library 미연결. 원본은 업로드하지 않았다.

| 파일 | SHA256 |
|---|---|
| e850-platform-obs-739fa801b03c.json | `ab9158c23d105260951d613faa0484f214549dc4a7f22e2b138ee01fb5f0a42c` |
| e850-isp-planes-droiwe3c.json | `98a39dfeae6926015c5a4a5c759615d4d7f8fdbda52fed8eaf9c9aabf0b21973` |

### 후보 커널의 입력 마스크와 평면 크기 계산 대조

WSL Ubuntu · SHA256 `89396ff5650479a109970681fa26be003bd0e68fc6bf0e5275841f728424e59c`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,re,tempfile,subprocess
root=P('/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938/drivers/media/platform/exynos/camera')
def read(path,sha):
 b=path.read_bytes()
 assert hashlib.sha256(b).hexdigest()==sha
 return b.decode()
src=read(root/'is-video.c','a51d73cb7ebc8b3773d7aba514f7a85b6f81cfb5fddad5e2cd2c3a35b6d1f49f')
vh=read(root/'is-video.h','1c1b621156dc28b3042203ca76fcdec6391d3ea4a6272e149fe2c28af9d8ebf8')
fixture=read(P('/tmp/e850-isp-session-ZKgQXf27/session.c'),'dce79c25abb39ffb06bc711ba0516f697533efda561c9ed0c28f6f27898fadf7')
cfg=(root/'ischain/is-v8_20_0/is-config.h').read_text()
assert '#define META_ITF_VER_20192003' in cfg and 'META_ITF_VER_20192002' not in cfg
def extract(text,start):
 i=text.index(start)
 return text[i:text.index('\n}',i)+2]+'\n'
code=r'''
typedef uint32_t u32;
#define SZ_32K 32768
#define SZ_16K 16384
#define SZ_2K 2048
#define BITS_PER_BYTE 8u
#define IS_MAX_PLANES 8
#define ALIGN(a,b) (((a)+(b)-1)&~((b)-1))
#define max(a,b) ((a)>(b)?(a):(b))
#define dbg(...)
#define err(...) assert(0)
struct is_fmt {int num_planes; u32 bitsperpixel[8];};
struct is_frame_cfg {struct is_fmt *format; u32 width,height,bytesperline[8];};
'''
code+=src[src.index('#define NUM_OF_META_PLANE'):src.index('#endif',src.index('#define NUM_OF_META_PLANE'))+6]+'\n'
code+='\n'.join(x for x in vh.splitlines() if x.startswith('#define INPUT_'))+'\n'
code+=extract(vh,'enum is_video_dev_num {').strip()+';\n'
code+=extract(src,'static void setup_plane_widths(')
code+=next(x for x in src.splitlines() if x.startswith('#define ALIGN_SBGGR10('))+'\n'
for fn in ('sbggr10x_sps','default_sps','widths01_420_sps'):
 code+=extract(src,'static void '+fn+'(')
code+='static unsigned checked[256][2];\nstatic void calc(int fd,struct v4l2_pix_format_mplane *p){struct is_fmt fmt={0};struct is_frame_cfg fc={&fmt,p->width,p->height,{p->plane_fmt[0].bytesperline,p->plane_fmt[1].bytesperline}};switch(p->pixelformat){\n'
for fmt in ['SBGGR8','SBGGR10','NV12']:
 row=re.search(r'\.pixelformat\s*= V4L2_PIX_FMT_'+fmt+r',([^}]+\}[^}]+)\}',src)[1]
 assert re.search(r'\.num_planes\s*= 1 \+ NUM_OF_META_PLANE',row)
 bits=re.search(r'\.bitsperpixel\s*= (\{[^}]+\})',row)[1]
 fn=re.search(r'\.setup_plane_sz\s*= (\w+)',row)[1]
 code+='case V4L2_PIX_FMT_'+fmt+':fmt=(struct is_fmt){1+NUM_OF_META_PLANE,'+bits+'};'+fn+'(&fc,checked[fd]);break;\n'
code+='default:assert(0);}}\n'
code+=r'''
static int routed;
static void route(int fd,unsigned v){
 const int upstream[]={IS_VIDEO_SS1_NUM,IS_VIDEO_SS1_NUM,IS_VIDEO_31S_NUM,IS_VIDEO_SS1VC0_NUM,IS_VIDEO_31P_NUM,IS_VIDEO_M0S_NUM,IS_VIDEO_I0S_NUM};
 const int dest[]={IS_VIDEO_SS1_NUM,IS_VIDEO_SS1VC0_NUM,IS_VIDEO_31P_NUM,IS_VIDEO_31S_NUM,IS_VIDEO_I0S_NUM,IS_VIDEO_M0P_NUM,IS_VIDEO_M0S_NUM};
 assert(routed<7 && fd==100+dest[routed] && (v>>24)==0);
 assert(((v&INPUT_POSITION_MASK)>>INPUT_POSITION_SHIFT)==1);
 assert((int)((v&INPUT_VINDEX_MASK)>>INPUT_VINDEX_SHIFT)==upstream[routed]);
 assert(((v&INPUT_INTYPE_MASK)>>INPUT_INTYPE_SHIFT)==(fd==120||fd==122||fd==160||fd==170));
 assert(((v&INPUT_LEADER_MASK)>>INPUT_LEADER_SHIFT)==(fd==102));
 ++routed;
}
'''
fixture=fixture.replace('static const int dev[]',code+'static const int dev[]').replace('if(op==VIDIOC_S_INPUT){','if(op==VIDIOC_S_INPUT){route(fd,*(unsigned*)arg);')
fixture=fixture.replace('if(bad==1)f->fmt.pix_mp.width++;','calc(fd,&f->fmt.pix_mp);')
fixture=fixture.replace('p[0].length=bytes;p[1].length=51200;','p[0].length=checked[fd][0];p[1].length=checked[fd][1];')
fixture=fixture.split('int main(void){')[0]+r'''
int main(void){
 assert(run(0,6,0)==0 && routed==7);
 for(int i=0;i<7;i++)if(checked[dev[i]][0])printf("%d %u %u\n",dev[i],checked[dev[i]][0],checked[dev[i]][1]);
 return 0;
}'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/size'
 subprocess.run(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-Itools/desktop','-I/tmp/e850-ov-abi-cBTys0Tg','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl','-x','c','-','tools/desktop/e850-isp-session.c','-o',exe],input=fixture.encode(),check=True)
 subprocess.run([exe],check=True)
PY
```

## 352381e 이후 커널 소스 대조

WSL Ubuntu에서 is-video.h의 열거형·입력 마스크와 is-video.c의 실제 형식 표, setup_plane_widths, sbggr10x_sps, default_sps, widths01_420_sps를 추출했다. 위 session.c의 고정 QUERYBUF 응답을 S_FMT에서 얻은 크기의 계산 결과로 교체했다. 실제 세션 함수가 지정한 7개 노드의 전면 위치·연결 방식·리더와 입력 인덱스가 일치했다. ASan·UBSan 검사를 유지한 호스트 실행 결과는 아래와 같다.

| 노드 | 영상 B | 메타데이터 B |
|---|---:|---:|
| SS1 · VC0 | 384000 | 51200 |
| 31P · I0S | 307200 | 51200 |
| M0P | 460800 | 51200 |

- ischain/is-v8_20_0/is-config.h는 META_ITF_VER_20192003과 MSB_OF_3AA_DMA_OUT=7을 선택한다. is-video-isp.c의 추가 평면 제어는 사용하지 않는다. is-subdev-3ap.c와 is-subdev-isp.c에서 메모리 경로가 큐의 형식과 비트 폭을 입력받는다. is-param.h의 DMA_OUTPUT_FORMAT_BAYER와 DMA_INPUT_FORMAT_BAYER 값은 모두 0, 폭은 8이고 MSB는 양쪽 모두 7이다. SS1 입력 BG10, 3AA OTF의 10비트 BGGR와 출력 BA81의 단계 차이를 유지한다. 이 대조만으로 색상 위상과 렌즈 보정이 검증되지는 않는다.
- is-groupmgr.c에서 frame->rcount와 fcount는 각각 ctl.request.frameCount와 dm.request.frameCount에서 받는다. is-device-sensor_v2.c의 is_sensor_dm_tag가 실제 센서 fcount를 기록하고 is-device-ischain.c가 리더 인덱스를 기록한다. hardware/is-hw-control.c의 완료 통지와 interface/is-interface-ischain.c의 sub_frame 완료 경로가 rcount 및 fcount를 전달한다. 실제 완료 순서와 오류 동작은 실기기 증거가 필요하다.
- [교차 조합 6쌍](20261217-ov5647-color_KO.md)은 센서 전용 블록의 내용을 DDK가 수락하는지 확인하지 않는다. 미해결 입력은 [공급처 요구 사양](20261216-isp-tuning_KO.md#공급처에-확인할-사양과-기능-승인-조건)의 호환 초기 튜닝 또는 생성 규격, 보정 사용 조건이다. 해당 입력과 현장 복구 수단이 준비된 뒤에만 비활성 후보와 실제 장치 제어를 결합한다. 일반 설치본에 대역이나 타 센서 튜닝을 포함하지 않는다.

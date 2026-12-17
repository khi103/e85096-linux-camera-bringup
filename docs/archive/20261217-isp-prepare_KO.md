
# OV5647 ISP 준비와 실제 부팅의 입력 대조

2026-12-17 KST, 기준 2baf364. [단독 점유와 감시](20261217-isp-owner_KO.md) 다음 단계다. 보드 이동 뒤 기본 부팅 a8de9c23…에서 파일과 sysfs 속성 및 장치 번호만 읽는다. 이 단계에서 장치 열기·카메라 스트리밍·I²C 질의·OTP 조작·펌웨어 적재는 없다. Xfce 바탕화면과 소프트웨어 카메라를 보존한다.

### 현재 DT 30f86673과 실물 입력·드라이버·영상 노드 대조

WSL Ubuntu · SHA256 `66b1b3b59f7d921d795721929d159196a9e320cc31d8fedaa4f7f661d2df900a`

```bash
python3 -I - read <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,os,tempfile
os.umask(0o077)
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
code=r'''import os,sys,hashlib,ctypes as c,struct,mmap,fcntl,tempfile,stat,json
from pathlib import Path as P
from contextlib import ExitStack
os.umask(0o077)
assert os.uname().machine=='aarch64' and 1000<=os.getuid()<60000
assert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest()==sys.argv[1]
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

import re,subprocess as sp
def state():
 return [P('/sys/bus/platform/devices/'+x+'/power/runtime_status').read_text().strip() for x in ['14410000.is_sensor1','14430000.exynos_is']]
def sha(path):return hashlib.sha256(P(path).read_bytes()).hexdigest()
n=P('/proc/device-tree/is_sensor_ov5647@36')
def textprop(q):return (n/q).read_bytes().rstrip(b'\0').decode('ascii')
def cell(k):
 b=(n/k).read_bytes()
 assert len(b)%4==0 and 4<=len(b)<=48
 return list(struct.unpack('>'+'I'*(len(b)//4),b))
v={'start':start,'power':state(),'system':sp.check_output(['systemctl','is-system-running'],text=True).strip(),'names':{k:textprop(k) for k in ('sensor_name','status','setfile_name','sensor_maker')},'cells':{k:cell(k) for k in ('position','bitwidth','active_width','active_height','id','sensor_id','modes/mode0/common','modes/mode0/vc0')}}
v['children']=sorted(i.name for i in n.iterdir() if i.is_dir())
v['cal_props']=sorted(i.name for i in n.rglob('*') if re.search(r'otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I))
dev=P('/sys/bus/i2c/devices/7-0036')
v['driver']=(dev/'driver/module').resolve(strict=True).name
v['cis_named_files']=[x.name for x in dev.iterdir() if re.search(r'otp|eeprom|calib|nvmem|lens|actuator',x.name,re.I)]
v['v4l2']={}
for i in [102,214,120,122,130,170,160]:
 p=P('/sys/class/video4linux/video'+str(i))
 node=P('/dev')/p.name
 st=node.lstat()
 assert stat.S_ISCHR(st.st_mode)
 pair=(os.major(st.st_rdev),os.minor(st.st_rdev))
 assert (p/'dev').read_text().strip()=='%d:%d'%pair
 v['v4l2'][i]=[(p/'name').read_text().strip(),*pair,os.access(node,os.R_OK|os.W_OK)]
v['heap']=[P('/dev/dma_heap/system-uncached').is_char_device(),os.access('/dev/dma_heap/system-uncached',os.R_OK|os.W_OK)]
v['profile']={k:sha('/sys/module/'+k+'/notes/.note.gnu.build-id') for k in ('fimc_is','is_cis_ov5647') if os.access('/sys/module/'+k+'/notes/.note.gnu.build-id',os.R_OK)}
v['producer']=sha('/opt/e850-camera/e850-camera.py') if os.access('/opt/e850-camera/e850-camera.py',os.R_OK) else None
v['power_end']=state()
v['end']=thermal()
print(json.dumps(v,sort_keys=True))'''
compile(code,'target','exec')
data=ssh('python3 -I - a8de9c23464db1ee8f9ddd506e4641257f359cfc07ece8bffda7cc00a6095072',code.encode())
with tempfile.NamedTemporaryFile(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-front-dc-',suffix='.json',delete=False) as f:
 f.write(data)
 print(P(f.name).name,len(data),hashlib.sha256(data).hexdigest())
z=json.loads(data)
print(z)
dt=P.home()/'.local/share/e850-evidence/e850-early-pair-ct54k0_e/candidate/ov5647.dtb'
assert hashlib.sha256(dt.read_bytes()).hexdigest()=='30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af'
for cat,flag in [('cells','u'),('names','s')]:
 for key,val in z[cat].items():
  path,_,field=key.rpartition('/')
  a=s.check_output(['fdtget','-t',flag,dt,('/is_sensor_ov5647@36/'+path).rstrip('/'),field],text=True).strip()
  got=a if flag=='s' else list(map(int,a.split()))
  assert val==got,key
assert z['driver']=='is_cis_ov5647' and z['names']['setfile_name']=='setfile_ov5647.bin'
assert z['power']==z['power_end'] and z['system']=='running'
print('DT_MATCH',len(z['names'])+len(z['cells']))
PY
```

### 12:06 KST 결과

a8de9c23… 부팅의 OV5647 DT 속성 12개와 DTB 30f86673…가 일치했다. SSH로 영상 노드 7개와 모듈 ID를 확인했다. 일반 계정의 system-uncached DMA 힙 접근은 불가하다. 현 상태를 유지하며 별도 ISP 버퍼 준비를 진행한다. 시작·종료 40°C, 센서와 IS 모두 suspended, systemd running. SS1/VC0/31S/31P/I0S/M0P/M0S 각각의 이름·장치 번호와 접근 가능 여부를 대조했다. 열거나 ioctl을 실행하지 않았다. 카메라 앱 287b3bef…, fimc_is a853f7f2…, is_cis_ov5647 140593b7…. DT의 보정 관련 자식과 CIS sysfs 이름만으로 물리 OTP 유무를 결론내릴 수 없다. WSL 비공개 e850-isp-front-dc-yu02gebz.json 1190 B, SHA256 `23ca193aba02cb1b9c0222e74438149f3f379428676a46e097dc88fbd1fc0422`. 독립 복구와 입력 조합 검증 전에는 장치를 열지 않는다.

DTB `30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af`, OV5647 OMNIVISION, position=1, id=1, sensor_id=219, 2592×1944 10 bit, mode0 common `[640,480,60,0,0,1,275,2,0,5,0]`, VC0 `[0,43,640,480,43,0,640,480]`, setfile_ov5647.bin. 실제 CIS 드라이버 is_cis_ov5647. 영상 노드 video102/214/120/122/130/170/160은 이 부팅의 경로다. 새 보드에서는 sysfs의 이름과 dev를 조회해 장치 번호를 대조한다. 영구 권한 변경 없이 기존 전용 실행 서비스의 자원 수명 관리를 참고한다.

## DMA-BUF 소유권과 영상 회수

[Linux DMA-BUF 사용자 접근 규약](https://docs.kernel.org/driver-api/dma-buf.html)과 실제 vendor 5.10 drivers/dma-buf/dma-buf.c:402,1062 및 heaps/system_heap.c:171–215를 비교했다. uncached 힙에서 일반 scatterlist 동기화를 건너뛰어도 kernel vmap 분기와 사용자 접근 구간은 구분된다. 메타데이터를 직접 접근했던 사실이 과거 실물 오동작 원인이라고 단정하지 않는다.

- SS1의 shot은 최초 검사 READ, SS1·31P 회수 후 I0S 전환 RW, I0S 회수 후 READ다. I0S에 넘기기 전에 RW를 마친다. 31P와 M0P 메타데이터는 회수 뒤 마지막 참조 또는 중단 정리까지 READ다. 영상 READ는 모든 대응이 맞은 뒤 수행한다.
- DMA_BUF_IOCTL_SYNC가 EINTR·EAGAIN이면 동일 fd와 플래그만 한 번 재개한다. 지속되는 EAGAIN은 -EBUSY로 종료해 DQBUF 대기로 오인하지 않는다. 노드 재개방·재제출·재촬영이 없다. CPU 접근, 센서, 큐의 종료 오류를 구분한다. 주소 범위 겹침과 오버플로, SS1·VC0의 변경된 영상·메타 길이는 거부한다.
- 대역 시험은 예전 Git 기록의 C 입력에서 생성한다. N23 메타데이터 헤더의 [원본 취득과 식별](20261216-isp-resume_KO.md)을 참조한다. 출력에 표시되는 OBSERVE_OK의 no_retry는 촬영·큐 전환에 대한 표기다. 현재 임시 경로는 시험 이력으로만 보존한다.

### WSL과 ARM64에서 DMA 접근 구간 및 오류 회귀

WSL Ubuntu · SHA256 `859d2c6353411bdb024a7963267375c587f0c83265076d5706657d547b7fc1e3`

```bash
set -eu
python3 -I - <<'PY'
import hashlib,os,subprocess as sp,tempfile
from pathlib import Path as P
os.umask(0o077)
def block(name,sha):
 txt=sp.check_output(['git','show','2baf364:docs/archive/20261217-isp-'+name+'_KO.md']).decode()
 c=txt.split('\x60\x60\x60bash\n',1)[1].split('\x60\x60\x60\n',1)[0]
 assert hashlib.sha256(c.encode()).hexdigest()==sha
 return c
observe=block('observation','2dae0f1996eb67185f83bd8cc12de9a29a553a5fc4ef60d116967efdf43b98bc')
exec(observe.split("<<'PY'\n",1)[1].split("(d/'trial.c').write_text(code)",1)[0])
session=sh.split("<<'C'\n",1)[1].split('\nC\n',1)[0]+'\n'
for s,digest in [(session,'dce79c25abb39ffb06bc711ba0516f697533efda561c9ed0c28f6f27898fadf7'),(code,'98ec6c3b2a214a805fc9d5ce74c421e3efde682a86ca9be4ab142df26299975f')]:
 assert hashlib.sha256(s.encode()).hexdigest()==digest
def change(s,k,v):
 assert s.count(k)==1,k
 return s.replace(k,v)
def adapt(s):
 s=change(s,'static int input,ctrl;',r'''static int input,ctrl,seq,interrupted,sync_restarts,oldfd;
static unsigned long long oldflags;
static unsigned active;''')
 s=change(s,'ctrl=input=0;',r'''seq=0;active=0;interrupted=sync_restarts=0;ctrl=input=0;''')
 s=change(s,' assert(fd>=100);',r''' if(op==DMA_BUF_IOCTL_SYNC){
  struct dma_buf_sync *b=arg;
  static const int meta[]={21,21,23,21,21,23,25,21,21,25};
  static const int mode[]={1,5,1,3,7,5,1,1,5,5};
  if(fd==24){assert(!active && seq==10);return 0;}
  assert(fd==21||fd==23||fd==25);
  if(interrupted){
   assert(fd==oldfd && b->flags==oldflags);
   interrupted=0;sync_restarts++;
  }else if(bad>=40 && bad<=89 && (bad<50 || bad>=60) && seq==(bad-40)%10){
   oldfd=fd;oldflags=b->flags;interrupted=1;
   return reject((bad<50 || (bad>=70 && bad<80))?EAGAIN:EINTR);
  }
  if(!fail && (!bad||bad==28||bad==29||bad>=70)){
   if(!(seq<10 && fd==meta[seq] && b->flags==(unsigned)mode[seq])){fprintf(stderr,"stage %d fd %d flags %llu bad %d failure %d\n",seq,fd,(unsigned long long)b->flags,bad,fail);abort();}
  }
  unsigned bit=1u<<(fd-20);
  int fault=(bad>=40 && bad<=69 && seq==(bad-40)%10);
  if(b->flags&DMA_BUF_SYNC_END){assert(active&bit);active&=~bit;}
  else {assert(!(active&bit));if(!fault)active|=bit;}
  seq++;
  if(fault)return reject(bad<50?EAGAIN:bad<60?EIO:EINTR);
  return 0;
 }
 assert(fd>=100);
 if(op==VIDIOC_STREAMOFF || op==VIDIOC_STREAMON)assert(!active);
 if(op==VIDIOC_QBUF)assert(!(active&2));''')
 s=change(s,'if(bad==1)f->fmt.pix_mp.width++;','''if(bad==1)f->fmt.pix_mp.width++;
  if(bad==37 && fd==214)f->fmt.pix_mp.plane_fmt[0].sizeimage--;
  if(bad==38 && fd==102)f->fmt.pix_mp.plane_fmt[1].sizeimage--;''')
 s=change(s,'if(bad==12)shot->setfile=3;','''if(bad==12)shot->setfile=3;
 if(bad==34)t.p31.image=t.ss1.image+8;
 if(bad==35)t.m0p.image=(const uint8_t*)UINTPTR_MAX;
 if(bad==36)t.m0p.meta=t.p31.image+8;''')
 return s
session=adapt(session)
session=change(session,'if(!rc)assert(t.nv12==img[2] && queued==4 && !delay);','if(!rc)assert(t.nv12==img[2] && queued==4 && !delay && seq==10);')
session=change(session,'if(rc && s.fatal)assert(!t.nv12);','assert(!active);if(rc && s.fatal)assert(!t.nv12);')
session=change(session,'int n=count;','''int n=count;
 for(int j=34;j<=38;j++){assert(run(0,0,j)<0 && !started && !seq);}''')
# Also verify every successful image access comes after ten meta transitions.
code=change(code,'if(op==DMA_BUF_IOCTL_SYNC){','if(op==DMA_BUF_IOCTL_SYNC && fd==24){assert(seq==10 && !active);')
code=adapt(code)
code=change(code,'assert(r.request==12);','''assert(r.request==12 && !active && !interrupted);
 if(bad>=40 && bad<=89)assert(sync_restarts==(bad<50 || bad>=60));
 if(bad>=40 && bad<=69){
  assert(rc==(bad<50?-EBUSY:bad<60?-EIO:-EINTR) && !t.nv12 && !r.frame && !syncs);
  assert(queued==((bad-40)%10<2?0:(bad-40)%10<5?3:4));
 }''')
code=change(code,'int cases[][2]=','''for(int i=70;i<=89;i++){
  assert(!run(0,15,i));
  assert(!unlinkat(root,"m0p.nv12",0));
 }
 for(int i=40;i<=69;i++){
  assert(run(0,15,i)==(i<50?-EBUSY:i<60?-EIO:-EINTR));
  assert(access("m0p.nv12",F_OK) && access(".m0p.part",F_OK));
 }
 int cases[][2]=''')
for name,src in [('session',session),('trial',code)]:
 (d/(name+'.c')).write_text(src)
 for cc,flags,q in [('gcc',['-fsanitize=address,undefined','-no-pie','-fno-sanitize-recover=all'],[]),('aarch64-linux-gnu-gcc',[],['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu'])]:
  wd=d/(name+cc)
  wd.mkdir()
  cmd=[cc,'-std=gnu11','-Wall','-Wextra','-Werror','-O2','-Itools/desktop','-I'+str(h),*flags,'-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl'+(',--wrap=clock_gettime' if name=='trial' else ''),d/(name+'.c'),'tools/desktop/e850-isp-session.c','-o',wd/'test']
  sp.run(cmd,check=True)
  sp.run(q+[wd/'test'],cwd=wd,check=True)
  if name=='trial':
   for file,data in [('flat.nv12',bytes(460800)),('m0p.nv12',bytes(range(256))*1200+bytes([90,180])*76800)]:
    p=wd/file
    assert p.read_bytes()==data and p.stat().st_mode&0o777==0o600
   print(cc,'dma transition faults=30, interrupted=20, geometry=2, overlaps/address=3, output exact')
PY
```

다음 diff는 위 최종 명령을 기준으로 각 중간본을 복원한다. 각각 현재 본문을 current로 복사하고 하나의 diff만 적용한다. sync4는 호출 55에서 I0S 회수 실패 시에도 정상 순서를 강제한 오탐, sync4b는 수정을 거친 뒤 샌드박스의 ptrace 제약으로 LSan이 실패해 WSL에서 실행한 버전이다. sync4c는 C 대역의 completed 이름 충돌로 빌드 실패했다.

sync4 · SHA256 `4688f51c3c6825cb099d8bb11561026d81ac99da5108ad78f43eb109f0e78054`

```diff
--- current
+++ sync4
@@ -19,6 +19,5 @@
 def adapt(s):
- s=change(s,'static int input,ctrl;',r'''static int input,ctrl,seq,interrupted,sync_restarts,oldfd;
-static unsigned long long oldflags;
+ s=change(s,'static int input,ctrl;',r'''static int input,ctrl,seq;
 static unsigned active;''')
- s=change(s,'ctrl=input=0;',r'''seq=0;active=0;interrupted=sync_restarts=0;ctrl=input=0;''')
+ s=change(s,'ctrl=input=0;',r'''seq=0;active=0;ctrl=input=0;''')
  s=change(s,' assert(fd>=100);',r''' if(op==DMA_BUF_IOCTL_SYNC){
@@ -29,14 +28,7 @@
   assert(fd==21||fd==23||fd==25);
-  if(interrupted){
-   assert(fd==oldfd && b->flags==oldflags);
-   interrupted=0;sync_restarts++;
-  }else if(bad>=40 && bad<=89 && (bad<50 || bad>=60) && seq==(bad-40)%10){
-   oldfd=fd;oldflags=b->flags;interrupted=1;
-   return reject((bad<50 || (bad>=70 && bad<80))?EAGAIN:EINTR);
-  }
-  if(!fail && (!bad||bad==28||bad==29||bad>=70)){
-   if(!(seq<10 && fd==meta[seq] && b->flags==(unsigned)mode[seq])){fprintf(stderr,"stage %d fd %d flags %llu bad %d failure %d\n",seq,fd,(unsigned long long)b->flags,bad,fail);abort();}
+  if(!bad||bad==28||bad==29){
+   assert(seq<10 && fd==meta[seq] && b->flags==(unsigned)mode[seq]);
   }
   unsigned bit=1u<<(fd-20);
-  int fault=(bad>=40 && bad<=69 && seq==(bad-40)%10);
+  int fault=(bad>=40 && bad<=59 && seq==(bad-40)%10);
   if(b->flags&DMA_BUF_SYNC_END){assert(active&bit);active&=~bit;}
@@ -44,3 +36,3 @@
   seq++;
-  if(fault)return reject(bad<50?EAGAIN:bad<60?EIO:EINTR);
+  if(fault)return reject(bad<50?EAGAIN:EIO);
   return 0;
@@ -66,14 +58,9 @@
 code=adapt(code)
-code=change(code,'assert(r.request==12);','''assert(r.request==12 && !active && !interrupted);
- if(bad>=40 && bad<=89)assert(sync_restarts==(bad<50 || bad>=60));
- if(bad>=40 && bad<=69){
-  assert(rc==(bad<50?-EBUSY:bad<60?-EIO:-EINTR) && !t.nv12 && !r.frame && !syncs);
+code=change(code,'assert(r.request==12);','''assert(r.request==12 && !active);
+ if(bad>=40 && bad<=59){
+  assert(rc==-EIO && !t.nv12 && !r.frame && !syncs);
   assert(queued==((bad-40)%10<2?0:(bad-40)%10<5?3:4));
  }''')
-code=change(code,'int cases[][2]=','''for(int i=70;i<=89;i++){
-  assert(!run(0,15,i));
-  assert(!unlinkat(root,"m0p.nv12",0));
- }
- for(int i=40;i<=69;i++){
-  assert(run(0,15,i)==(i<50?-EBUSY:i<60?-EIO:-EINTR));
+code=change(code,'int cases[][2]=','''for(int i=40;i<=59;i++){
+  assert(run(0,15,i)==-EIO);
   assert(access("m0p.nv12",F_OK) && access(".m0p.part",F_OK));
@@ -93,3 +80,3 @@
     assert p.read_bytes()==data and p.stat().st_mode&0o777==0o600
-   print(cc,'dma transition faults=30, interrupted=20, geometry=2, overlaps/address=3, output exact')
+   print(cc,'dma transition faults=20, geometry=2, overlaps/address=3, output exact')
 PY
```

sync4b · SHA256 `57d64f7cbbe7c9596570f89e67e1d84e09cfd1fefbdc1d273d26d1afe5843857`

```diff
--- current
+++ sync4b
@@ -19,6 +19,5 @@
 def adapt(s):
- s=change(s,'static int input,ctrl;',r'''static int input,ctrl,seq,interrupted,sync_restarts,oldfd;
-static unsigned long long oldflags;
+ s=change(s,'static int input,ctrl;',r'''static int input,ctrl,seq;
 static unsigned active;''')
- s=change(s,'ctrl=input=0;',r'''seq=0;active=0;interrupted=sync_restarts=0;ctrl=input=0;''')
+ s=change(s,'ctrl=input=0;',r'''seq=0;active=0;ctrl=input=0;''')
  s=change(s,' assert(fd>=100);',r''' if(op==DMA_BUF_IOCTL_SYNC){
@@ -29,10 +28,3 @@
   assert(fd==21||fd==23||fd==25);
-  if(interrupted){
-   assert(fd==oldfd && b->flags==oldflags);
-   interrupted=0;sync_restarts++;
-  }else if(bad>=40 && bad<=89 && (bad<50 || bad>=60) && seq==(bad-40)%10){
-   oldfd=fd;oldflags=b->flags;interrupted=1;
-   return reject((bad<50 || (bad>=70 && bad<80))?EAGAIN:EINTR);
-  }
-  if(!fail && (!bad||bad==28||bad==29||bad>=70)){
+  if(!fail && (!bad||bad==28||bad==29)){
    if(!(seq<10 && fd==meta[seq] && b->flags==(unsigned)mode[seq])){fprintf(stderr,"stage %d fd %d flags %llu bad %d failure %d\n",seq,fd,(unsigned long long)b->flags,bad,fail);abort();}
@@ -40,3 +32,3 @@
   unsigned bit=1u<<(fd-20);
-  int fault=(bad>=40 && bad<=69 && seq==(bad-40)%10);
+  int fault=(bad>=40 && bad<=59 && seq==(bad-40)%10);
   if(b->flags&DMA_BUF_SYNC_END){assert(active&bit);active&=~bit;}
@@ -44,3 +36,3 @@
   seq++;
-  if(fault)return reject(bad<50?EAGAIN:bad<60?EIO:EINTR);
+  if(fault)return reject(bad<50?EAGAIN:EIO);
   return 0;
@@ -66,14 +58,9 @@
 code=adapt(code)
-code=change(code,'assert(r.request==12);','''assert(r.request==12 && !active && !interrupted);
- if(bad>=40 && bad<=89)assert(sync_restarts==(bad<50 || bad>=60));
- if(bad>=40 && bad<=69){
-  assert(rc==(bad<50?-EBUSY:bad<60?-EIO:-EINTR) && !t.nv12 && !r.frame && !syncs);
+code=change(code,'assert(r.request==12);','''assert(r.request==12 && !active);
+ if(bad>=40 && bad<=59){
+  assert(rc==-EIO && !t.nv12 && !r.frame && !syncs);
   assert(queued==((bad-40)%10<2?0:(bad-40)%10<5?3:4));
  }''')
-code=change(code,'int cases[][2]=','''for(int i=70;i<=89;i++){
-  assert(!run(0,15,i));
-  assert(!unlinkat(root,"m0p.nv12",0));
- }
- for(int i=40;i<=69;i++){
-  assert(run(0,15,i)==(i<50?-EBUSY:i<60?-EIO:-EINTR));
+code=change(code,'int cases[][2]=','''for(int i=40;i<=59;i++){
+  assert(run(0,15,i)==-EIO);
   assert(access("m0p.nv12",F_OK) && access(".m0p.part",F_OK));
@@ -93,3 +80,3 @@
     assert p.read_bytes()==data and p.stat().st_mode&0o777==0o600
-   print(cc,'dma transition faults=30, interrupted=20, geometry=2, overlaps/address=3, output exact')
+   print(cc,'dma transition faults=20, geometry=2, overlaps/address=3, output exact')
 PY
```

sync4c · SHA256 `0b530a442c670fde3f9d816b75c982c6dfa33081eb82213b1103105ed4854f22`

```diff
--- current
+++ sync4c
@@ -19,6 +19,6 @@
 def adapt(s):
- s=change(s,'static int input,ctrl;',r'''static int input,ctrl,seq,interrupted,sync_restarts,oldfd;
+ s=change(s,'static int input,ctrl;',r'''static int input,ctrl,seq,interrupted,completed,oldfd;
 static unsigned long long oldflags;
 static unsigned active;''')
- s=change(s,'ctrl=input=0;',r'''seq=0;active=0;interrupted=sync_restarts=0;ctrl=input=0;''')
+ s=change(s,'ctrl=input=0;',r'''seq=0;active=0;interrupted=completed=0;ctrl=input=0;''')
  s=change(s,' assert(fd>=100);',r''' if(op==DMA_BUF_IOCTL_SYNC){
@@ -31,3 +31,3 @@
    assert(fd==oldfd && b->flags==oldflags);
-   interrupted=0;sync_restarts++;
+   interrupted=0;completed++;
   }else if(bad>=40 && bad<=89 && (bad<50 || bad>=60) && seq==(bad-40)%10){
@@ -67,3 +67,3 @@
 code=change(code,'assert(r.request==12);','''assert(r.request==12 && !active && !interrupted);
- if(bad>=40 && bad<=89)assert(sync_restarts==(bad<50 || bad>=60));
+ if(bad>=40 && bad<=89)assert(completed==(bad<50 || bad>=60));
  if(bad>=40 && bad<=69){
```

### 기존 코드의 동기화 누락과 검증 대역 오탐 분리

WSL Ubuntu · SHA256 `363474ab37e8160b12cd11d106e3ed465530cf509b56ffac6a76e38c387058b1`

```bash
set -eu
python3 -I - <<'PY'
import subprocess as sp,os,tempfile
from pathlib import Path as P
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-fault-'))
src=P('/tmp/e850-isp-observe-wiz4s5m7/session.c').read_text()
assert src.count('if(!fail && (!bad||bad==28||bad==29)){')==1
old=src.replace('if(!fail && (!bad||bad==28||bad==29)){','if(!bad||bad==28||bad==29){')
for label,code in [('regression',old),('prechange',src)]:
 if label=='prechange':
  for n in ['e850-isp-'+i+'.'+j for i in ['session','frame'] for j in ['h','c']]:
   (d/n).write_bytes(sp.check_output(['git','show','2baf364:tools/desktop/'+n]))
 (d/'session.c').write_text(code)
 sp.run(['gcc','-std=gnu11','-O2','-include','linux/dma-buf.h','-Wall','-Werror','-Wextra','-Itools/desktop','-I/tmp/e850-ov-abi-cBTys0Tg','-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl',d/'session.c',d/'e850-isp-session.c' if label=='prechange' else 'tools/desktop/e850-isp-session.c','-o',d/label],check=True)
 r=sp.run([d/label],cwd=d,capture_output=True)
 print(label,r.returncode,r.stderr[:175])
 assert r.returncode and (b'failure ' in r.stderr if label=='regression' else b'seq==10' in r.stderr)
PY
```

입력은 sync4b가 생성한 session.c다. fail4는 구버전이 linux/dma-buf.h를 포함한다고 가정해 구버전 대역의 빌드가 실패했다. 헤더를 명시한 뒤 두 대역 모두 예측한 검사가 실패함을 확인했다. 첫 대역은 stage 7 fd 25 flags 5 failure 55, 두 번째는 성공 분기의 seq==10 누락이다.

fail4 · SHA256 `088181a0688c845a9c43715ae64926a0bfeea73d0f86cfb578a32f5b747b9ca3`

```diff
--- current
+++ fail4
@@ -14,3 +14,3 @@
  (d/'session.c').write_text(code)
- sp.run(['gcc','-std=gnu11','-O2','-include','linux/dma-buf.h','-Wall','-Werror','-Wextra','-Itools/desktop','-I/tmp/e850-ov-abi-cBTys0Tg','-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl',d/'session.c',d/'e850-isp-session.c' if label=='prechange' else 'tools/desktop/e850-isp-session.c','-o',d/label],check=True)
+ sp.run(['gcc','-std=gnu11','-O2','-Wall','-Werror','-Wextra','-Itools/desktop','-I/tmp/e850-ov-abi-cBTys0Tg','-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl',d/'session.c',d/'e850-isp-session.c' if label=='prechange' else 'tools/desktop/e850-isp-session.c','-o',d/label],check=True)
  r=sp.run([d/label],cwd=d,capture_output=True)
```

### 12:15 KST 결과

현재 DC 부팅에서 DT 12개·영상 노드 7개를 대조했다. ISP 메타데이터 동기화와 겹침 차단은 WSL·ARM64 대역 각각 167건을 통과했다. 다음은 권한을 유지한 6개 버퍼의 준비와 회수다. 2baf364의 잘못된 성공을 메타 접근 누락으로 재현했다. 정상 지연 16, 장치 오류 61, 불일치 18, 합성 2, 관측 오류 15, 지속 동기화 실패 30, 일시 중단 20, 길이 2, 주소 3. 양쪽에서 두 결과 파일과 0600 일치. ASan·LSan·UBSan은 WSL에서 실행했다. 실물 ISP 미가동. R193에 대역 오류와 교정 기록. e850-isp-frame.c dee97226…, e850-isp-session.c 1595a008….

## VGA 프리뷰 요청과 메모리 준비

기준 1acc9b5. [공식 N23 HAL](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/blob/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23/core/src/common_v2/ExynosCameraMetadataConverter.cpp#L1300) SHA256 dfa825a1…의 1317~1475 및 1781행을 참고했다. 기본 브랜치 35c08c7 대신 기존 N23 헤더와 동일한 11e9c19를 선택했다. 원본은 Android HAL을 위한 구현이다. 교수 레퍼런스의 RAW 연속 수집과 별도로 우리 코드는 Linux에서 OV5647의 단일 요청을 구성한다. 메타데이터를 0으로 초기화한 뒤 PREVIEW, AUTO, CENTER, AF·플래시·WDR 끔, 센서 AEC/AGC, FULL, 수동 색 변환·곡선을 명시한다. 얼굴 우선 장면을 쓰지 않고 고정 초점·얼굴 처리 미사용·DT mode 0의 60 fps 요청으로 한정한다. 60은 요청값이다. 입력의 4700 K는 이전 센서 비교 기준이며 실측 광원과 구분한다. 관측용 소스만 변경하며 실행 서비스는 변경하지 않는다.

### 참고 트리의 기본 분기와 차이 확인

WSL Ubuntu · SHA256 `68cc544da0de89f98c5777921a911f0b54da9583d7a31d7b2a4b60eee152a06a`

```bash
set -euo pipefail
cd /tmp/e850-reference-3vsi871c/platform_vendor_samsung_slsi
for f in 9xxx/ExynosCameraParameters common_v2/ExynosCameraMetadataConverter; do
 git show 35c08c7ca1ad4993784af6af073f7d65e2487428:exynos/camera/core/src/"$f".cpp | grep -nE 'aeTargetFpsRange|initMetadata|\.aa\.(aeMode|afMode|awbMode|aeLock|sceneMode|mode|captureIntent|vendor_cameraId|aeAntibandingMode)|wdr_mode =|AA_CONTROL_AUTO' | sed -n '1,24p'
done
```

### N23의 촬영 제어 원본 식별

WSL Ubuntu · SHA256 `8f764810b8003b55118a34a4ff3ed7fd34a8e8f2f3e1ed0dd6d0ddb24657c2ad`

```bash
set -euo pipefail
cd /tmp/e850-reference-3vsi871c/platform_vendor_samsung_slsi
obj=11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb:exynos/camera/N23/core/src/common_v2/ExynosCameraMetadataConverter.cpp
test "$(git rev-parse "$obj")" = a4bc25e8ac1f5a5023f11866ca8f82819b5b08ac
git show "$obj" | sha256sum
git show "$obj" | grep -nE '(shot->(ctl\.(aa|flash|request|sensor|tonemap|edge|color|noise|scaler)|uctl\.flashMode)|aa\.vendor_cameraId|wdr_mode = |AA_AEMODE_ON)' | sed -n '1,64p'
```

### 실제 커널 컴파일 옵션으로 N23 제어 비교

WSL Ubuntu · SHA256 `931eb17593f3adcbeddcd39c07b1aad528f485658f8feec87b0094c0d280d1cf`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import shlex,subprocess as sp,tempfile,hashlib
w=P('/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938/drivers/media/platform/exynos/camera')
m=w/'sensor/module_framework'
d=P(tempfile.mkdtemp(prefix='e850-ae-abi-'))
print(d)
n=P('/tmp/e850-ov-abi-cBTys0Tg')
def verify(p,h):
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h
verify(n/'fimc-is-metadata_exynos3830.h','4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b')
verify(m/'is-interface-sensor.c','39488845473befb83186fafa28716dad9a8ef82f034110c4337223967eba7e4d')
verify(w/'vendor/default/v8_20_0/is-metadata-vendor.h','f25f15a8ab0edb67523917fc36c105636542369b81192dedae8df8ab2b36f12c')
cmd=shlex.split((m/'.is-interface-sensor.o.cmd').read_text().splitlines()[0].split(' := ')[1])
assert cmd[0]=='clang' and cmd[1].startswith('-Wp,-MMD,') and cmd[-4:]==['-c','-o',str(m/'is-interface-sensor.o'),str(m/'is-interface-sensor.c')]
args=cmd[2:-4]
assert not any(x.startswith(('-Wp,','-o','-MD','-MF','-save-temps','-Xclang','-load','@')) for x in args)
fields=['shot.ctl.aa.'+x for x in 'captureIntent mode sceneMode effectMode aeMode aeLock aeRegions aeAntibandingMode aeTargetFpsRange afMode afTrigger vendor_isoMode vendor_aeflashMode awbLock awbMode'.split()]
fields+=['shot.'+x for x in 'ctl.request.metadataMode ctl.sensor.frameDuration ctl.sensor.exposureTime ctl.sensor.sensitivity ctl.flash.flashMode uctl.flashMode uctl.isModeUd.wdr_mode ctl.noise.mode ctl.edge.mode ctl.noise.strength ctl.edge.strength ctl.color.vendor_saturation ctl.color.gains ctl.color.transform ctl.tonemap.mode'.split()]
enums='AA_CAPTURE_INTENT_PREVIEW AA_CONTROL_AUTO AA_SCENE_MODE_DISABLED AA_EFFECT_OFF AA_AEMODE_CENTER AA_AE_LOCK_OFF AA_AE_ANTIBANDING_AUTO AA_AFMODE_OFF AA_AF_TRIGGER_IDLE AA_ISOMODE_AUTO AA_FLASHMODE_OFF AA_AWBMODE_OFF AA_AWB_LOCK_OFF METADATA_MODE_FULL CAM2_FLASH_MODE_OFF CAMERA_FLASH_MODE_OFF CAMERA_WDR_OFF PROCESSING_MODE_FAST COLORCORRECTION_MODE_TRANSFORM_MATRIX TONEMAP_MODE_CONTRAST_CURVE'.split()
terms=['__builtin_offsetof(struct camera2_shot_ext,'+x+')' for x in fields]+enums
c='#include "e850-isp-frame.c"\n#include <stdio.h>\nint main(void){\n'+''.join('printf("%u ",(unsigned)'+x+');\n' for x in terms)+'}\n'
sp.run(['aarch64-linux-gnu-gcc','-Itools/desktop','-I'+str(n),'-Wall','-Wextra','-Werror','-x','c','-','-o',d/'n23'],input=c.encode(),check=True)
v=sp.check_output(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',d/'n23']).decode().split()
print(v,flush=True)
assert len(v)==len(terms)
c='#include "'+cmd[-1]+'"\n'+''.join('_Static_assert('+k+'=='+x+',"abi");\n' for k,x in zip(terms,v))
sp.run([P.home()/'soc-project/toolchains/clang-r450784e/bin/clang',*args,'-fsyntax-only','-x','c','-'],cwd=w.parents[4]/'build',input=c.encode(),check=True)
print('KERNEL_N23_OK',len(v))
PY
```

### 12:21 KST 결과

N23 프리뷰 요청의 필드 위치 30개와 열거값 20개가 커널과 일치했다. 다음은 버퍼 준비부터 단일 요청 종료까지 연결 검증이다. 공식 N23 HAL 11e9c19, exynos3830 헤더 4f272d2b…, 빌드 대상 vendor/default/v8_20_0 f25f15a8…와 기존 .is-interface-sensor.o.cmd 적용. QEMU와 Clang 정적 단언 50건 통과. 설치·기능 판정과 별도다.

## 준비 콜백과 ABI 결합

단일 실험의 진입점은 e850_ov5647_color.guarded_observation이다. 공용 잠금·감시·유휴 검사 → preflight(펌웨어·보정·바인딩·복구) → 비공개 경로 → prepare_preview → preview_buffers → _bind_preview → e850_new_preview → e850_preview_shot → e850_configure → e850_collect_one → 장치 역순 종료 → C 포인터 해제 → mmap·fd 회수 → 유휴 및 로그 재확인 → 영상 검토 순이다. 임의 GUI 경로로 C 포인터, 보정이나 장치 fd를 넘기지 않는다. S_INPUT 전에 7개 이름과 dev를 전부 확인하고 open 직후 재대조한다. 5.10의 dma-buf.c:439–460,481–490은 fdinfo에 exp_name과 size를, inode에 고유 번호를 기록한다. dma-heap.c:139–154와 heaps/system_heap.c:457,572를 근거로 system-uncached만 수용한다. 메타데이터·배열 크기와 CPU 접근 범위를 동시에 검사한다. 별도 운영 서비스 등록은 하지 않았다.

아래 실험은 앞선 sync4d가 만든 trial.c의 ioctl 대역과 실제 memfd·mmap을 함께 사용한다. 임시 산출물 경로를 바꾸는 경우 SHA256을 먼저 대조한다. arm64-real.so는 장치를 열지 않으며 호출자가 장치를 소유해야 한다. 본 단계에서 해당 라이브러리로 촬영하지 않았다.

### 호스트와 ARM64 공유 라이브러리 빌드

WSL Ubuntu · SHA256 `1605dcaeec0516a7aad898bee4a6abba83f1af1e1da87d28aef2057583c530c2`

```bash
set -eu
python3 -IB - <<'PY'
from pathlib import Path as P
import hashlib,tempfile,subprocess as sp,os
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-preview-'))
print(d,flush=True)
header=P('/tmp/e850-ov-abi-cBTys0Tg')
p=P('tools/desktop')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(header/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
mock=P('/tmp/e850-isp-observe-tqsj24t1/trial.c')
assert sha(mock)=='3db1bfecd8f3769571747b1c993f38111291622e395f2e0994caba88930ba967'
s=mock.read_text().split('int __wrap_clock_gettime(clockid_t c,struct timespec *out)')[0]
def change(x,y):
 global s
 assert s.count(x)==1,x
 s=s.replace(x,y)
change('static int root,syncs,checks,stop_calls,stop_fail;','static int syncs,stop_calls,stop_fail,seed;')
change('static uint64_t now_ns;','')
change(' if(fd==root)return fstatat(root,".",s,0);',' if(fd<100)return fstatat(fd,".",s,0);')
change('static _Alignas(8) uint8_t img[3][E850_NV12],meta[3][E850_META];',r'''
static uint8_t *meta[3], *pixels;
static int fds[6],used;
void bind_plane(int fd,void *ptr){
 assert(used<6 && fd>=0 && fd<100 && ptr);
 if(used&1)meta[used/2]=ptr;
 if(used==4)pixels=ptr;
 fds[used++]=fd;
}''')
change(' if(op==DMA_BUF_IOCTL_SYNC && fd==24)',r''' if(op==DMA_BUF_IOCTL_SYNC){
  int i=0;while(i<used && fd!=fds[i])i++;
  assert(i<6 && used==6);fd=20+i;
  if(seed<2){
   assert(fd==21 && ((struct dma_buf_sync*)arg)->flags==(unsigned)(seed?7:3));
   seed++;
   if((bad==101 && seed==1)||(bad==102 && seed==2))return reject(EIO);
   return 0;
  }
 }
 if(op==DMA_BUF_IOCTL_SYNC && fd==24)''')
change(' int image=20+2*x, shot=fd==130?21:image+1;',r''' int image=fds[2*x], shot=fd==130?fds[1]:fds[2*x+1];
 if(fd==102 && op==VIDIOC_QBUF){
  Shot *s=(void*)meta[0];
  assert(seed==2 && !e850_validate_31s(s,E850_META,12));
  assert(!s->shot.ctl.sensor.exposureTime && !s->shot.ctl.sensor.sensitivity);
  assert(s->shot.ctl.sensor.frameDuration==16666666 && s->shot.ctl.aa.aeMode==AA_AEMODE_CENTER);
  assert(s->shot.ctl.aa.mode==AA_CONTROL_AUTO && s->shot.ctl.aa.afMode==AA_AFMODE_OFF);
  assert(s->shot.ctl.aa.awbMode==AA_AWBMODE_OFF && s->shot.ctl.flash.flashMode==CAM2_FLASH_MODE_OFF);
  assert(s->shot.ctl.tonemap.mode==TONEMAP_MODE_CONTRAST_CURVE && s->shot.ctl.color.mode==COLORCORRECTION_MODE_TRANSFORM_MATRIX);
 }
 if(fd==170 && op==VIDIOC_DQBUF && !(delay&4)){
  for(unsigned i=0;i<E850_BA81;i++)pixels[i]=(uint8_t)i;
  for(unsigned i=E850_BA81;i<E850_NV12;i+=2){pixels[i]=90;pixels[i+1]=180;}
 }''')
s+=r'''
void reset_mock(int variant,int fault) {
 bad=variant;fail=fault;delay=15;
 seed=used=seq=active=interrupted=sync_restarts=syncs=stop_calls=stop_fail=0;
 count=started=stopped=queued=released=mask=ctrl=input=0;
}
int state(void) {
 assert(!active && !mask);
 assert(started==stopped);
 if(started)assert(stop_calls==5 && released==5);
 return started;
}
int commands(void){return count;}
int checked(void){return seed==2 && seq==10 && syncs==2 && queued==4 && !delay;}
int order(int i){return i>=0 && i<7?dev[i]:-1;}
'''
(d/'mock.c').write_text(s)
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(p),'-I'+str(header),'-Wl,-z,defs,-z,now,-z,relro']
 for key,files in [('mock',['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl',d/'mock.c',p/'e850-isp-session.c']),('real',[p/'e850-isp-frame.c',p/'e850-isp-session.c']),('nv12',[p/'e850-nv12.c'])]:
  out=d/(arch+'-'+key+'.so')
  sp.run(flags+files+['-o',out],check=True)
  print(out.name,out.stat().st_size,sha(out))
PY
```

### 노드·할당·메타데이터·종료 통합 시험

WSL Ubuntu · SHA256 `012b2f409b3d2e3f5d0fd1eacf5f5213b8a52af4b959a6936b8b8b05a1225da7`

```bash
set -eu
python3 -IB - <<'PY'
from pathlib import Path as P
import ctypes as c,os,importlib.util,hashlib,time,struct,tempfile,stat,functools
from contextlib import ExitStack
from unittest.mock import patch
p=P('tools/desktop')
d=P('/tmp/e850-isp-preview-1y2j7lso')
os.umask(0o077)
def module(name):
 s=importlib.util.spec_from_file_location(name,p/(name+'.py'))
 x=importlib.util.module_from_spec(s);s.loader.exec_module(x)
 return x
m=module('e850_ov5647_color');cam=module('e850-camera')
src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
def verify(f,h):assert hashlib.sha256(f.read_bytes()).hexdigest()==h
verify(d/'host-mock.so','fad661963cc5b44d14f624b82bba6cbed0031ecc2e98ceb3ddb7343475879eef')
verify(d/'host-nv12.so','e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae')
root=P(tempfile.mkdtemp(dir=d))
(root/'e850-nv12.so').symlink_to(d/'host-nv12.so')
render=module('e850-preview').convert_frame(root,False)
lib=c.CDLL(str(d/'host-mock.so'));lib.bind_plane.argtypes=[c.c_int,c.c_void_p]
lib.bind_plane.restype=lib.reset_mock.restype=None
cam.CAMERA_LOCK=root/'lock';cam.thermal=lambda:44300
read=P.read_text;lstat=P.lstat;fstat=os.fstat;open0=os.open;allocate=m._allocate_plane
assert [n for n,_ in m._NODES]==[lib.order(i) for i in range(7)]
for index,kind in enumerate(['normal','gate','name','identity','alias','symlink','changed','heap','len','duplicate','export','flags','seed1','seed2','color','curve','stale','partial','configure','frame','heat','gap','idle','last','empty','prior','cool','flash','warm']):
 q=root/kind;q.mkdir()
 color=m.reference_color(src,3000 if kind=='warm' else 6500 if kind=='cool' else 4700)
 curve=m.reference_tonemap(src)
 if kind=='color':color.gains[0]=0.9
 if kind=='curve':curve.xy[3]=float('nan')
 devs={'video'+str(x):x for x,k in m._NODES}|{'system-uncached':99}
 names={'video'+str(x):'exynos-is-'+k for x,k in m._NODES}
 st=lambda r:type('Stat',(),{'st_mode':stat.S_IFCHR,'st_rdev':r})
 def readtext(obj,*a,**kw):
  node=obj.parent.name
  if obj.name=='name' and node in names:
   return 'other' if kind=='name' and node=='video160' else names[node]
  if obj.name=='dev' and node in devs:
   n=devs[node]
   if kind=='identity' and n==130:n=9
   if kind=='alias' and n==160:n=102
   return '0:'+str(n)
  if str(obj).startswith('/proc/self/fdinfo/'):
   fd=int(obj.name);n=fstat(fd).st_size
   return f'size:\t{n}\nexp_name:\t'+('system' if kind=='export' else 'system-uncached')
  return read(obj,*a,**kw)
 def lst(obj,*a,**kw):
  if obj.name not in devs:return lstat(obj,*a,**kw)
  n=devs[obj.name]
  if kind=='symlink' and n==170:return type('L',(),{'st_mode':stat.S_IFLNK})
  return st(102 if kind=='alias' and n==160 else n)
 opened=[];closed=[];planes=[];idles=[]
 def fakeopen(path,flags,*a,**kw):
  if str(path).startswith('/dev/'):
   n=devs[path.name];assert flags&os.O_NOFOLLOW and flags&os.O_CLOEXEC and flags&os.O_RDWR
   if n==99 and kind=='heap':raise PermissionError('heap')
   if n!=99:
    assert flags&os.O_NONBLOCK
    if kind=='partial' and n==130:raise OSError('partial open')
   opened.append(n)
   if kind=='heat' and n==102:cam.thermal=lambda:76000;mon.next_check=0
   if kind=='gap' and n==160:os.write(wr,b'3,4,100,-;test\n')
   return n
  return open0(path,flags,*a,**kw)
 close0=os.close
 def fakeclose(fd):
  if fd in opened:closed.append(fd);return
  if fd in planes:
   assert closed==list(reversed(opened[1:]))
   planes.remove(fd)
  close0(fd)
 def fakealloc(heap,op,data):
  n,zero,flags,extra=struct.unpack('<QIIQ',data)
  assert heap==99 and op==0xc0184800 and not zero and not extra and flags==os.O_CLOEXEC|os.O_RDWR
  if kind=='duplicate' and len(planes)==3:fd=os.dup(planes[1])
  else:
   fd=os.memfd_create('mock',os.MFD_CLOEXEC)
   os.ftruncate(fd,n-4096 if kind=='len' else n)
  planes.append(fd)
  return struct.pack('<QIIQ',n,fd,0 if kind=='flags' else flags,0)
 def record(*a):
  pair=allocate(*a);lib.bind_plane(*pair);return pair
 def idle():
  assert closed==opened[::-1]
  idles.append(1)
  if len(idles)==2 and kind=='idle':raise RuntimeError('late busy')
  if len(idles)==2 and kind=='last':os.write(wr,b'3,2,100,-;CSIS CRC error\n')
 cam.idle=idle;cam.thermal=lambda:44300
 lib.reset_mock({'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),1 if kind=='configure' else 0)
 prepare=functools.partial(m.prepare_preview,lib=lib,request=13 if kind=='stale' else 12,color=color,curve=curve)
 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=1 if kind!='empty' else None
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   result=m.guarded_observation(cam,mon,lambda:kind!='gate',prepare,12,time.monotonic_ns()+2000000000,render,q,source='synthetic')
  except (OSError,RuntimeError,ValueError) as e:
   exp={'gate':'inputs','name':'unexpected video','identity':'mapping','alias':'aliased','symlink':'mapping','changed':'device changed','heap':'heap','len':'export','duplicate':'export','export':'export','flags':'export','seed1':'preparation','seed2':'preparation','color':'preparation','curve':'preparation','stale':'capture_error','partial':'partial open','configure':'configuration','frame':'capture_error','heat':'thermal','gap':'kmsg gap','idle':'late busy','last':'CSIS CRC','empty':'continuity','prior':'prior observation','flash':'capture_error'}
   assert exp[kind] in str(e),(kind,str(e))
   assert not (q/'review.json').exists() and ((q/'m0p.nv12').exists()==(kind in ['idle','last']))
  else:
   assert kind in ('normal','cool','warm') and result['frame']==17 and result['source']=='synthetic'
   assert lib.checked() and result['u_mean']==90 and result['v_mean']==180
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],(kind,opened,closed)
 assert lib.state()==(kind in ['normal','cool','warm','frame','flash','idle','last']),kind
 if kind in ['gate','name','identity','alias','symlink','heap','empty','prior']:assert not opened
 if kind in ['seed1','seed2','color','curve','len','duplicate','export','flags']:assert opened==[99]
 if kind not in ['stale','normal','cool','warm','frame','flash','idle','last','configure']:assert not lib.commands()
print('BINDING_OK',index+1,'private',root)
PY
```

최초 대역 prep5h는 이미 닫힌 fd 번호를 추적 목록에 계속 남겨 보고서용 fd 번호가 재사용될 때 종료 순서 오류를 냈다. 복원용 diff와 SHA256은 아래와 같다.

prep5h · SHA256 `2178bbd6c1c835def5010fbc1a79509b8999369b60852a51b39c80244ab7c5d4`

```diff
--- current
+++ prep5h
@@ -69,5 +69,3 @@
   if fd in opened:closed.append(fd);return
-  if fd in planes:
-   assert closed==list(reversed(opened[1:]))
-   planes.remove(fd)
+  if fd in planes:assert closed==list(reversed(opened[1:]))
   close0(fd)
@@ -109,3 +107,3 @@
    assert lib.checked() and result['u_mean']==90 and result['v_mean']==180
- assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],(kind,opened,closed)
+ assert sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],(kind,opened,closed)
  assert lib.state()==(kind in ['normal','cool','warm','frame','flash','idle','last']),kind
```

### 12:24 KST 결과

N23 프리뷰 구성과 장치·버퍼 회수를 기존 단일 요청에 연결했다. WSL 통합 대역 29건을 통과했다. 다음은 독립 DC에서 장치를 열지 않고 실제 힙·매핑·제어를 연결하는 시험이다. N23 필드 30·열거값 20 대조 이후 3000/4700/6500 K 합성 3건과 노드·잘못된 DMA 내보내기·중복·중단·부분 개방·메타데이터·최종 유휴 오류 26건을 구분했다. R194 수정 후 종료 순서 및 열린 fd 수 일치. ARM64 빌드 72032 B 8e3fecf8…이며 활성 ISP 서비스·실제 ISP 출력은 없다.

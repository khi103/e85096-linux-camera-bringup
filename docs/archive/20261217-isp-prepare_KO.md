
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


# OV5647 ISP 연속 요청과 입력·출력 비교

[첫 실물 NV12](20261217-isp-eof_KO.md)는 프레임 끝과 DMA 반환이 맞아도 화질이 실패할 수 있음을 보였다. 부팅마다 달라지는 경로와 식별자를 포함한 아래 코드는 해당 시험의 기록이다. 다른 시스템의 설치 절차로 실행하지 않는다. 공급자 원본과 원시 영상은 비공개로 유지한다.

### 초기 모의 장치 빌드에서 컴파일러가 지적한 결함

WSL Ubuntu · SHA256 `1678dfd710262ff57965231d0f36473a6f96963494dc499795ba1168fb902ab2`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,tempfile,subprocess as sp,hashlib
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-stream-'))
print('OUT',d,flush=True)
h=P('/tmp/e850-ov-abi-cBTys0Tg')
src=P('tools/desktop')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(src/'e850-isp-session.c')=='a00d7044d5c0f0c1add7cc383d0b57d62defcce95c5f9e305eb8ce418be2c4f8'
assert digest(src/'e850-isp-frame.c')=='a932922e0a102e507b8cbe49d803f5ba0a9d21a9910329fe29e15ea93b6c2541'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='c67941d3546fb656176903a4d5a371c32d2501e50a71f1b884aadd6eae23f103'
assert digest(src/'e850_ov5647_color.py')=='3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3'
m=P('/tmp/e850-isp-preview-1y2j7lso/mock.c')
assert digest(m)=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
s=m.read_text()
def change(i,j):
 global s
 assert s.count(i)==1
 s=s.replace(i,j)
change('static int input,ctrl','static int ss1fmt,input,ctrl')
change('mask=ctrl=input=0','mask=ctrl=input=ss1fmt=0')
change('if(input)assert(ctrl==3);','if(input)assert(ctrl==3 && ss1fmt==1);')
change('assert(fd!=120 && fd!=160 && ctrl==4);','''assert(fd!=120 && fd!=160);
 if(fd==102 && op==VIDIOC_S_FMT){
  assert(ctrl==3 && input==1 && ss1fmt==0);
  ss1fmt++;
 }else assert(ctrl==4 && ss1fmt==1 && input==7);''')
change('s,E850_META,12','s,E850_META,1')
change('m->rcount=12','m->rcount=1')
change('int commands(void)','int format_ready(void){return ss1fmt*100+input;}\nint commands(void)')
change('assert(s->shot.ctl.tonemap.mode==TONEMAP_MODE_CONTRAST_CURVE', '''const struct camera2_tonemap_ctl expected={.mode=TONEMAP_MODE_FAST};
  assert(!memcmp(&expected,&s->shot.ctl.tonemap,sizeof(expected)));
  assert(s->shot.ctl.tonemap.mode==TONEMAP_MODE_FAST''')
change('static int syncs,','static unsigned generation;\nstatic int auxsync;\nstatic uint8_t *inter;\nstatic int syncs,')
change('if(used==4)pixels=ptr;', 'if(used==4)pixels=ptr;\n if(used==2)inter=ptr;')
change('  if(seed<2){','''  if(fd==21 && seq==10 && ((struct dma_buf_sync*)arg)->flags==3) {
   assert(!active && seed==2 && syncs==2 && !auxsync && queued==4 && !delay && started && !stopped);
   seed=seq=syncs=queued=0;delay=15;generation++;
   if(bad==105)return reject(EIO);
  }
  if(fd==22){
   assert(seq==10 && !active && syncs==1 && started==1 && !stopped);
   unsigned flags=((struct dma_buf_sync*)arg)->flags;
   assert(flags==(unsigned)(auxsync?5:1));
   if(bad==106 && !auxsync && generation==1)return reject(EIO);
   auxsync=!auxsync;
   if(bad==107 && !auxsync && generation==1)return reject(EIO);
   return 0;
  }
  if(seed<2){''')
change('assert(fd==24 && started==1 && !stopped);','assert(fd==24 && started==1 && !stopped && !auxsync);')
change('if(call==fail)return reject(EIO);','''if(call==fail)return reject(EIO);
 if(op==VIDIOC_QBUF && generation==1 && bad>=111 && bad<=114 && queued==bad-111)return reject(EAGAIN);''')
change('e850_validate_31s(s,E850_META,1)','e850_validate_31s(s,E850_META,generation+1)')
change('pixels[i]=(uint8_t)i','pixels[i]=(uint8_t)(i+generation)')
change('if(fd==102)((Shot*)meta[0])->shot.dm.request.frameCount=17;','''unsigned frame=(bad==103)?17:17+3*generation;
 if(fd==102)((Shot*)meta[0])->shot.dm.request.frameCount=frame;
 if(fd==122)memset(inter,1+generation,E850_BA81);''')
change('m->fcount=17;m->findex=0;m->rcount=1;', '''m->fcount=frame;m->findex=0;m->rcount=generation+1;
  if(generation==1 && bad==104 && fd==170)m->rcount--;''')
change('bad=variant;fail=fault;delay=15;','generation=0;auxsync=0;bad=variant;fail=fault;delay=15;')
change('assert(!active && !mask);','assert(!active && !mask && !auxsync);')
change('int commands(void)','int frames(void){return generation+1;}\nint commands(void)')
(d/'mock.c').write_text(s)
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 for k,files in [('mock',['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl',d/'mock.c',src/'e850-isp-session.c']),('real',[src/'e850-isp-frame.c',src/'e850-isp-session.c'])]:
  out=d/(arch+'-'+k+'.so')
  sp.run(flags+files+['-o',out],check=True)
  print(out.name,out.stat().st_size,digest(out))
PY
```

### 모의 장치 수정과 WSL, ARM64 연속 수신 라이브러리 빌드

WSL Ubuntu · SHA256 `dd1be5a8fed0f1a4bb9b826d59ecf63dd0cf47f8a0d2a516298f5c674a6e90d0`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,tempfile,subprocess as sp,hashlib
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-stream-'))
print('OUT',d,flush=True)
h=P('/tmp/e850-ov-abi-cBTys0Tg')
src=P('tools/desktop')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(src/'e850-isp-session.c')=='a00d7044d5c0f0c1add7cc383d0b57d62defcce95c5f9e305eb8ce418be2c4f8'
assert digest(src/'e850-isp-frame.c')=='a932922e0a102e507b8cbe49d803f5ba0a9d21a9910329fe29e15ea93b6c2541'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='c67941d3546fb656176903a4d5a371c32d2501e50a71f1b884aadd6eae23f103'
assert digest(src/'e850_ov5647_color.py')=='3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3'
m=P('/tmp/e850-isp-preview-1y2j7lso/mock.c')
assert digest(m)=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
s=m.read_text()
def change(i,j):
 global s
 assert s.count(i)==1
 s=s.replace(i,j)
change('static int input,ctrl','static int ss1fmt,input,ctrl')
change('mask=ctrl=input=0','mask=ctrl=input=ss1fmt=0')
change('if(input)assert(ctrl==3);','if(input)assert(ctrl==3 && ss1fmt==1);')
change('assert(fd!=120 && fd!=160 && ctrl==4);','''assert(fd!=120 && fd!=160);
 if(fd==102 && op==VIDIOC_S_FMT){
  assert(ctrl==3 && input==1 && ss1fmt==0);
  ss1fmt++;
 }else assert(ctrl==4 && ss1fmt==1 && input==7);''')
change('s,E850_META,12','s,E850_META,1')
change('m->rcount=12','m->rcount=1')
change('int commands(void)','int format_ready(void){return ss1fmt*100+input;}\nint commands(void)')
change('assert(s->shot.ctl.tonemap.mode==TONEMAP_MODE_CONTRAST_CURVE', '''const struct camera2_tonemap_ctl expected={.mode=TONEMAP_MODE_FAST};
  assert(!memcmp(&expected,&s->shot.ctl.tonemap,sizeof(expected)));
  assert(s->shot.ctl.tonemap.mode==TONEMAP_MODE_FAST''')
change('static int syncs,','static unsigned generation;\nstatic int auxsync;\nstatic unsigned char *inter;\nstatic int syncs,')
change('if(used==4)pixels=ptr;', 'if(used==4)pixels=ptr;\n if(used==2)inter=ptr;')
change('  if(seed<2){','''  if(fd==21 && seq==10 && ((struct dma_buf_sync*)arg)->flags==3) {
   assert(!active && seed==2 && syncs==2 && !auxsync && queued==4 && !delay && started && !stopped);
   seed=seq=syncs=queued=0;delay=15;generation++;
   if(bad==105)return reject(EIO);
  }
  if(fd==22){
   assert(seq==10 && !active && syncs==1 && started==1 && !stopped);
   unsigned flags=((struct dma_buf_sync*)arg)->flags;
   assert(flags==(unsigned)(auxsync?5:1));
   if(bad==106 && !auxsync && generation==1)return reject(EIO);
   auxsync=!auxsync;
   if(bad==107 && !auxsync && generation==1)return reject(EIO);
   return 0;
  }
  if(seed<2){''')
change('assert(fd==24 && started==1 && !stopped);','assert(fd==24 && started==1 && !stopped && !auxsync);')
change('if(call==fail)return reject(EIO);','''if(call==fail)return reject(EIO);
 if(op==VIDIOC_QBUF && generation==1 && bad>=111 && bad<=114 && queued==bad-111)return reject(EAGAIN);''')
change('e850_validate_31s(s,E850_META,1)','e850_validate_31s(s,E850_META,generation+1)')
change('pixels[i]=(uint8_t)i','pixels[i]=(uint8_t)(i+generation)')
change('if(fd==102)((Shot*)meta[0])->shot.dm.request.frameCount=17;','''unsigned frame=(bad==103)?17:17+3*generation;
 if(fd==102)((Shot*)meta[0])->shot.dm.request.frameCount=frame;
 if(fd==122)memset(inter,1+generation,E850_BA81);''')
change('m->fcount=17;m->findex=0;m->rcount=1;', '''m->fcount=frame;m->findex=0;m->rcount=generation+1;
  if(generation==1 && bad==104 && fd==170){m->rcount--;}\n  ''')
change('bad=variant;fail=fault;delay=15;','generation=0;auxsync=0;bad=variant;fail=fault;delay=15;')
change('assert(!active && !mask);','assert(!active && !mask && !auxsync);')
change('int commands(void)','int frames(void){return generation+1;}\nint commands(void)')
(d/'mock.c').write_text(s)
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 for k,files in [('mock',['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl',d/'mock.c',src/'e850-isp-session.c']),('real',[src/'e850-isp-frame.c',src/'e850-isp-session.c'])]:
  out=d/(arch+'-'+k+'.so')
  sp.run(flags+files+['-o',out],check=True)
  print(out.name,out.stat().st_size,digest(out))
PY
```

### 단일 스트림에서 일치한 12개 요청과 오류 경로의 호스트 모형

WSL Ubuntu · SHA256 `59fd7374fca78ac44c252f1e0d34396d842720674644eb2ba670572c8ed25715`

```bash
set -eu
ulimit -c 0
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

import subprocess,sys,json,types
assert hashlib.sha256((d/'mock.c').read_bytes()).hexdigest()=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
q0=P('/tmp/e850-isp-stream-sdobxna9/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='ad197a8c3c3717c0b1e5f0871e3f74996d15727c61941eef6a2d99e606da0f9d'
lib=c.CDLL(str(q0))
lib.bind_plane.argtypes=[c.c_int,c.c_void_p]
lib.bind_plane.restype=lib.reset_mock.restype=None
cam.CAMERA_LOCK=root/'lock';cam.thermal=lambda:44300
read=P.read_text;lstat=P.lstat;fstat=os.fstat;open0=os.open;allocate=m._allocate_plane
assert [n for n,_ in m._NODES]==[lib.order(i) for i in range(7)]

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72288,\"2edcac5a44e5be2887adc773697f1a402917e2add34376b01d08ea0ae01df672\"],\"color.py\":[22543,\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\"]}\nincoming=P('/dev/shm/e850-nv-0de726764c22457a')\ncandidate=base/'stream-0de726764c22457a'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|unhandled exception\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=2724,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (1,4,12):samples[req]=(nv,ba)\n   return True\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n stage_changes()\n work=candidate/'pairs'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'requested').exists(),'already_requested')\n with (candidate/'requested').open('x') as f:f.write(nonce)\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
qbind=m._bind_preview
cam.PRINTK=root/'printk'
cam.PRINTK.write_text('8 4 1 7')
def fakeval(q):
 if q==cam.PRINTK:return q.read_text()
 if str(q).endswith('ignore_loglevel'):return 'N'
 return '650000'
cam.value=fakeval
from contextlib import contextmanager
@contextmanager
def console():
 cam.PRINTK.write_text('5 4 1 7')
 try:yield
 finally:cam.PRINTK.write_text('8 4 1 7')
cam.console=console
param=root/'param';param.write_text('/lib/firmware'+chr(10))
origin=m.guarded_observation
def acquire(*a,**kw):
 assert kw['source']=='camera'
 return origin(*a,source='synthetic')
m.guarded_observation=acquire
def setpath(v):
 assert v in ['/lib/firmware',str(root/'fw')]
 param.write_text(v+chr(10))
g.update(tail=lambda *a:None,healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for index,kind in enumerate(['normal','gate','fmtfail','fmtbad','frame','heat','gap','duplicate_frame','stale_meta','reuse','aux_start','aux_end','output_start','output_end','stop','stopqueue','q_m0p','q_p31','q_ss1','q_i0s','color','changed','partial','duplicate','seed1','seed2','flash','flags','len','export','name','heap','identity','alias','symlink']):
 m._bind_preview=qbind
 q=root/kind;q.mkdir()
 color=m.reference_color(src,3000 if kind=='warm' else 6500 if kind=='cool' else 4700)

 if kind=='color':color.gains[0]=0.9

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
 lib.reset_mock({**{"duplicate_frame":103,"stale_meta":104,"reuse":105,"aux_start":106,"aux_end":107,"output_start":25,"output_end":32,"stop":26,"stopqueue":27,"q_m0p":111,"q_p31":112,"q_ss1":113,"q_i0s":114},'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)

 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=2724
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   g['attempt']((cam,{},m,lib,color,render),q)
  except (OSError,RuntimeError,ValueError) as e:
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(12)]
   assert lib.checked()==1 and lib.frames()==12 and lib.state()==1
   for r in [1,4,12]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(12-1)
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],kind
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7'
 if kind=='normal':assert lib.format_ready()==107
 if kind in ('fmtbad','fmtfail'):
  r=json.loads((q/'session.json').read_text())
  assert r['node']==0 and r['op']&255==5 and r['started']==r['allocated']==0 and lib.commands()==5
  assert lib.format_ready()==(101 if kind=='fmtbad' else 1)
 if kind=='gate':assert not opened
 if kind in ["duplicate_frame","stale_meta","reuse","aux_start","aux_end","output_start","output_end","stop","stopqueue","q_m0p","q_p31","q_ss1","q_i0s"] and kind not in ('stopqueue','stop','aux_end','output_end'):
  assert lib.frames()<=2,kind
 if kind=='frame':assert json.loads((q/'session.json').read_text())['ended']==1
print('PAIR_OK',index+1,root)
PY
```

test32 → single33 · SHA256 `2cb3fd57ffe073436ef1ea8aa49969af6f35d10db8395a1d2acfae1f7f4d2e09`

```diff
--- test32
+++ single33
@@ -24,4 +24,4 @@
 assert hashlib.sha256((d/'mock.c').read_bytes()).hexdigest()=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
-q0=P('/tmp/e850-isp-gamma-lt9h0wv1/host-mock.so')
-assert hashlib.sha256(q0.read_bytes()).hexdigest()=='677ed708ce4f8af2b30216f6d3758d64995853541d0e4f7a2b8cc2c5f5b3622f'
+q0=P('/tmp/e850-isp-stream-sdobxna9/host-mock.so')
+assert hashlib.sha256(q0.read_bytes()).hexdigest()=='ad197a8c3c3717c0b1e5f0871e3f74996d15727c61941eef6a2d99e606da0f9d'
 lib=c.CDLL(str(q0))
```

### 변경된 두 파일만 보내고 UART 수신 중 12개 요청 시행

WSL Ubuntu · SHA256 `a3cb2ad4a2d3bb537a2698b6e5d15ac5d30213ddcdce99e7852f2969a9e6826a`

```bash
set -eu
python3 -I - send <<'PY'
from pathlib import Path as P
import os,hashlib,subprocess,sys
os.umask(0o077)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
sha=lambda b:hashlib.sha256(b).hexdigest()
parts={"isp.so":[72288,"2edcac5a44e5be2887adc773697f1a402917e2add34376b01d08ea0ae01df672"],"color.py":[22543,"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3"]}
files=[P('/tmp/e850-isp-stream-sdobxna9/arm64-real.so'),P('tools/desktop/e850_ov5647_color.py')]
blob=b''
for (key,(length,digest)),p in zip(parts.items(),files,strict=True):
 raw=p.read_bytes()
 assert [len(raw),sha(raw)]==[length,digest]
 if key.endswith('.py'):compile(raw,key,'exec')
 else:assert raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20],'little')==183
 blob+=raw
ram='/dev/shm/e850-nv-'+sha(blob)[:16]
import shlex
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(findmnt -n -o FSTYPE --target /dev/shm)" = tmpfs; test "$(df -k --output=avail /dev/shm|tail -1)" -gt 32768; '
cmd+='set -- /sys/class/thermal/thermal_zone[0-9]*;test "$#" = 3; for f in "$@";do test "$(cat "$f/mode")" = enabled; t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 11;done; '
cmd+='mkdir -m700 '+ram+'; cd '+ram+'; '
for key,(n,h) in parts.items():
 assert shlex.quote(key)==key
 cmd+=f'head -c {n} > {key}; test "$(sha256sum {key}|cut -c1-64)" = {h}; '
cmd+='for f in "$@";do t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 12;done; echo ISP_RAM_CHECKED'
subprocess.run(['sh','-n','-c',cmd],check=True)
print('input',len(blob),sha(blob),len(cmd))
if sys.argv[1]=='dry':sys.exit()
assert sys.argv[1]=='send'
import subprocess as s
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout

actual=ssh(cmd,blob)
assert actual.strip()==b'ISP_RAM_CHECKED'
print(actual.decode().strip())
PY
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+75\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72288,\\\"2edcac5a44e5be2887adc773697f1a402917e2add34376b01d08ea0ae01df672\\\"],\\\"color.py\\\":[22543,\\\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\\\"]}\\nincoming=P('/dev/shm/e850-nv-0de726764c22457a')\\ncandidate=base/'stream-0de726764c22457a'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|unhandled exception\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x,y=c.string_at(s,144),c.string_at(t,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work):\\n cam,ops,co,lib,color,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=2724,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (1,4,12):samples[req]=(nv,ba)\\n   return True\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n directory(base,0)\\n directory(incoming,1000)\\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\\n candidate.mkdir(0o700)\\n for key,pin in updates.items():\\n  raw=checked(incoming/key,pin,1000)\\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\\n  checked(dest(key),pin)\\n directory(candidate,0)\\n current()\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n stage_changes()\\n work=candidate/'pairs'\\n work.mkdir(0o700)\\n comps=setup()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'requested').exists(),'already_requested')\\n with (candidate/'requested').open('x') as f:f.write(nonce)\\n pid=os.fork()\\n if not pid:\\n  try:\\n   attempt(comps,work)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-pairs-'+token+'/check.py'\njob='e850-isp-pairs-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' once {boot} {token}' in job and job.count('systemd-run')==1
assert 'exec' not in job.split('extra.append(f')[-1].split('extra.extend')[0]
sp.run(['bash','-n'],input=job,text=True,check=True)
if sys.argv[1]=='dry':
 print('RX_BINDING_OK',len(body),len(job));sys.exit()
assert sys.argv[1]=='live'
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body);proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 match=re.fullmatch(r'RX_READY (e850-isp-ftdi-[-_a-z0-9]+[.]log)',line.strip())
 if match:
  assert not sent and proc.poll() is None
  path=P.home()/'.local/share/e850-evidence'/match[1]
  assert path.is_file() and path.stat().st_uid==os.getuid() and path.resolve()==path
  sent=True
  result=sp.run(['bash','-c',job],timeout=100)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 15:07 KST 결과

실물 첫 프레임의 검은 영역을 진단할 연속 촬영기 준비. 모의 35건과 단일 요청 공통 경로 7건 통과. 다음은 센서 기동 한 번으로 12개 요청을 보내는 시험이다. a945ca6 이후. 연속 호출 e850_run_preview는 입력을 모두 회수한 뒤 같은 매핑만 재사용한다. 프레임별 해시나 디스크 쓰기는 없고 1·4·12번 31P와 M0P만 메모리에 잡아 정리 후 보존한다. 모의 장치의 선언·들여쓰기 오류를 수정했다. ARM64 72288 B 2edcac5a44e5be2887adc773697f1a402917e2add34376b01d08ea0ae01df672, 색상 제어 모듈 3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3. 단일 요청 모형은 직전 문서 test32에서 새 공통 코드를 확인하는 single33으로 변경. 21명령 최대 912 B, 시험기 ee7d733bb3e920b4fc134c0ae8d4fa031a58353f2412f450c1c96806de34f91b. 실물 화질과 프레임 연속성은 아직 미검증이다.

### 첫 연속 요청의 복구 기록 회수

WSL Ubuntu · SHA256 `3d346bf360723ff1abf5186d26835fe5f6909b6a34ce5d87391a78a2b2582b4f`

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

import re,tarfile,io
token,extent,expected='0a63a5a6b66d',839680,'7410a823a728f505572b0fce295fdf2e30b4376040a1e51b43938f02717d052c'
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[a-f0-9]{12}',token) and re.fullmatch('[a-f0-9]{64}',expected)
path='/dev/shm/e850-private-'+token+'/capture.tar'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-observation-'))
(p/'capture.tar').write_bytes(data)
assert (p/'capture.tar').read_bytes()==data
print('EVIDENCE',p.name,len(data),expected)
allowed={'timing.json','frame/1.nv12','frame/1.ba81','frame/4.nv12','frame/4.ba81','frame/12.nv12','frame/12.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)<=allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
```

### 수신과 정지 오류 시각

WSL Ubuntu · SHA256 `862cb68bc7fc2dd24e7efe796718cbac6c49c83ee044a586061b77341d89daef`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-n9qe144m'
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
t=(d/'tail.kmsg').read_bytes()
a=(d/'camera.kmsg').read_bytes()
tail=rows(t)
assert b''.join(tail)==t and b''.join(tail[1:]).startswith(a)
first=int(tail[0].split(b',')[1])
print('KMSG',first,first+len(tail)-1,len(tail),'trailing',len(tail)-len(rows(a))-1)
base=None
for n,r in enumerate(tail,first):
 seq,tm=map(int,r.split(b',')[1:3])
 assert n==seq
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace').replace('[@][0]','')
 if 'stream on' in m:base=tm
 if re.search(r'OV5647 preview|stream (?:on|off)|Stream (?:On|Off)|(?:3XP|M0P)\]\[F\d+\] DONE|fs\(\d+\), cl|error|fail|CorruptedIntr|RgbGamma|warning|timeout|invalid |NDONE|\[BUG\]|\[ERR\]|sensor mode|apply_setfile|([A-Z]+:-E)|IOMMU.*fault|\[OV5647\]',m,re.I):
  print(seq,(tm-base)//100 if base else 0,re.sub(r'0x[0-9a-fA-F]{6,}','addr',m)[:117])
if (d/'exception.txt').exists():print('STOP',(d/'exception.txt').read_text().splitlines()[-1][:162])
PY
```

### 31P와 M0P의 원본 밝기 분포 비교

WSL Ubuntu · SHA256 `fc1697950067f0d32d99f77436c7c335e82292491407bb1638c13a4d6c05f5e7`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-n9qe144m'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='7410a823a728f505572b0fce295fdf2e30b4376040a1e51b43938f02717d052c'
out=P(tempfile.mkdtemp(prefix="e850-isp-view-"))
print(out)
dll=P('/tmp/e850-isp-preview-1y2j7lso/host-nv12.so')
assert sha(dll.read_bytes())=='e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae'
(out/'e850-nv12.so').symlink_to(dll)
convert=runpy.run_path('tools/desktop/e850-preview.py')['convert_frame'](out,False)
timing=json.loads((d/'timing.json').read_bytes())
assert all(q[0]==i+1 and (not i or q[1]>timing[i-1][1] and q[2]>timing[i-1][2]) for i,q in enumerate(timing))
print('matched',len(timing),[q[1] for q in timing[:24]])
if len(timing)>1:
 dur=(timing[-1][2]-timing[0][2])/1e9
 print('span',round(dur,4),'Hz',round((len(timing)-1)/dur,2))
prev={}
for f in sorted((d/'frame').glob('*.nv12'),key=lambda f:int(f.stem)):
 nv=f.read_bytes();ba=f.with_suffix('.ba81').read_bytes()
 assert len(ba)==307200 and len(nv)==460800
 (out/(f.stem+'.ppm')).write_bytes(convert(nv))
 (out/(f.stem+'.pgm')).write_bytes(b'P5\n640 480\n255\n'+ba)
 for k,x in [('31P',ba),('Y',nv[:307200])]:
  mean=sum(x)/len(x)
  print(f.stem,k,min(x),max(x),round(mean,2),'zero',x.count(0),'bottom', [round(sum(x[i:i+38400])/38400,2) for i in range(0,len(x),38400)],'changed',sum(a!=b for a,b in zip(prev.get(k,b''),x)))
  prev[k]=x
 print('UV',[(min(c),max(c),round(sum(c)/len(c),2)) for c in [nv[307200::2],nv[307201::2]]])
PY
```

### 실물 종료 상태 보존

WSL Ubuntu · SHA256 `2ccbc65c990d20fb8446b3dc60f5a4402f9287b910228dd4f3c6ba3ada27eb16`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-33\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 다음 평가를 위해 커널 이력을 보존

WSL Ubuntu · SHA256 `9c6786ee3d2adeefc99bfb604b713cfb241285038b3fb7fbbaec8492ce0a45b1`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-33\",\"rb\").read(); assert len(r)==167988 and hashlib.sha256(r).hexdigest()==\"8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98\";f=open(\"/dev/shm/e850-history-8fe76e22e222\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-8fe76e22e222')
assert len(r)==167988 and hashlib.sha256(r).hexdigest()=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 실제 2개 구간의 SHA와 모든 오류 검출 위치

WSL Ubuntu · SHA256 `57d93865c04f170d2ba26cb875ea539303e20b680f9119693d14c6ded99c77cf`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,hashlib,re,runpy,json
d=P.home()/'.local/share/e850-evidence'
def sha(v):return hashlib.sha256(v).hexdigest()
def need(x,why='check'):
 if not x:raise RuntimeError(why)
def split(raw,n,end):
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
 need(b''.join(a)==raw and len(a)==end+1-n,'rows')
 for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\n'),'continuity')
 return a
def join(pre,history):
 need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')
 need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')
 a,b=split(pre,0,2020),split(history,1325,3314)
 need(a[1325:]==b[:696],'overlap')
 rows=a[:1325]+b
 need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')
 need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')
 return rows
pre=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
rows=join(pre,hist)
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=2020:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### vb2 완료 대기와 오류 모의 장치 빌드

WSL Ubuntu · SHA256 `a89e6da91ac42a6bdad2c359595051912a2713d66a4033bca207c6011d549d71`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,tempfile,subprocess as sp,hashlib
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-stream-'))
print('OUT',d,flush=True)
h=P('/tmp/e850-ov-abi-cBTys0Tg')
src=P('tools/desktop')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(src/'e850-isp-session.c')=='e0af7ae66d052aea5f6922b66947637963b9e016f57b2039b93de978b4e45f1c'
assert digest(src/'e850-isp-frame.c')=='a932922e0a102e507b8cbe49d803f5ba0a9d21a9910329fe29e15ea93b6c2541'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='c67941d3546fb656176903a4d5a371c32d2501e50a71f1b884aadd6eae23f103'
assert digest(src/'e850_ov5647_color.py')=='3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3'
m=P('/tmp/e850-isp-preview-1y2j7lso/mock.c')
assert digest(m)=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
s=m.read_text()
def change(i,j):
 global s
 assert s.count(i)==1
 s=s.replace(i,j)
change('static int input,ctrl','static int ss1fmt,input,ctrl')
change('mask=ctrl=input=0','mask=ctrl=input=ss1fmt=0')
change('if(input)assert(ctrl==3);','if(input)assert(ctrl==3 && ss1fmt==1);')
change('assert(fd!=120 && fd!=160 && ctrl==4);','''assert(fd!=120 && fd!=160);
 if(fd==102 && op==VIDIOC_S_FMT){
  assert(ctrl==3 && input==1 && ss1fmt==0);
  ss1fmt++;
 }else assert(ctrl==4 && ss1fmt==1 && input==7);''')
change('s,E850_META,12','s,E850_META,1')
change('m->rcount=12','m->rcount=1')
change('int commands(void)','int format_ready(void){return ss1fmt*100+input;}\nint commands(void)')
change('assert(s->shot.ctl.tonemap.mode==TONEMAP_MODE_CONTRAST_CURVE', '''const struct camera2_tonemap_ctl expected={.mode=TONEMAP_MODE_FAST};
  assert(!memcmp(&expected,&s->shot.ctl.tonemap,sizeof(expected)));
  assert(s->shot.ctl.tonemap.mode==TONEMAP_MODE_FAST''')
change('static int syncs,','static unsigned generation;\nstatic int auxsync;\nstatic unsigned char *inter;\nstatic int syncs,')
change('if(used==4)pixels=ptr;', 'if(used==4)pixels=ptr;\n if(used==2)inter=ptr;')
change('  if(seed<2){','''  if(fd==21 && seq==10 && ((struct dma_buf_sync*)arg)->flags==3) {
   assert(!active && seed==2 && syncs==2 && !auxsync && queued==4 && !delay && started && !stopped);
   seed=seq=syncs=queued=0;delay=15;generation++;
   if(bad==105)return reject(EIO);
  }
  if(fd==22){
   assert(seq==10 && !active && syncs==1 && started==1 && !stopped);
   unsigned flags=((struct dma_buf_sync*)arg)->flags;
   assert(flags==(unsigned)(auxsync?5:1));
   if(bad==106 && !auxsync && generation==1)return reject(EIO);
   auxsync=!auxsync;
   if(bad==107 && !auxsync && generation==1)return reject(EIO);
   return 0;
  }
  if(seed<2){''')
change('assert(fd==24 && started==1 && !stopped);','assert(fd==24 && started==1 && !stopped && !auxsync);')
change('if(call==fail)return reject(EIO);','''if(call==fail)return reject(EIO);
 if(op==VIDIOC_QBUF && generation==1 && bad>=111 && bad<=114 && queued==bad-111)return reject(EAGAIN);''')
change('e850_validate_31s(s,E850_META,1)','e850_validate_31s(s,E850_META,generation+1)')
change('pixels[i]=(uint8_t)i','pixels[i]=(uint8_t)(i+generation)')
change('if(fd==102)((Shot*)meta[0])->shot.dm.request.frameCount=17;','''unsigned frame=(bad==103)?17:17+3*generation;
 if(fd==102)((Shot*)meta[0])->shot.dm.request.frameCount=frame;
 if(fd==122)memset(inter,1+generation,E850_BA81);''')
change('m->fcount=17;m->findex=0;m->rcount=1;', '''m->fcount=frame;m->findex=0;m->rcount=generation+1;
  if(generation==1 && bad==104 && fd==170){m->rcount--;}\n  ''')
change('bad=variant;fail=fault;delay=15;','generation=0;auxsync=0;bad=variant;fail=fault;delay=15;')
change('assert(!active && !mask);','assert(!active && !mask && !auxsync);')
change('int commands(void)','int frames(void){return generation+1;}\nint commands(void)')
change('#include <assert.h>','#include <assert.h>\n#include <poll.h>')
change('int __wrap_ioctl(int fd,','''static int leader,output,waits;
int __wrap_poll(struct pollfd *p,nfds_t n,int ms) {
 assert(p && n==1 && ms==5 && mask==31 && started==1 && !stopped);
 assert((p->fd==102 && p->events==POLLOUT && queued==3) ||
        (p->fd==170 && p->events==POLLIN && queued==4));
 waits++;
 if(bad==120)return reject(EINTR);
 if(bad==121){p->revents=POLLHUP|p->events;return 1;}
 if(bad==122){p->revents=POLLNVAL;return 1;}
 if(bad==123 && p->fd==170){p->revents=POLLERR;return 1;}
 if(bad==124){p->revents=p->fd==170?POLLOUT:POLLIN;return 1;}
 if(waits%3==1)return 0;
 if(p->fd==102)leader=1;else output=1;
 p->revents=p->events;
 return 1;
}
int __wrap_ioctl(int fd,''')
change('int bit=fd==102?1:', '''if(fd==102){assert(leader);leader=0;}
 if(fd==170){assert(output);output=0;}
 int bit=fd==102?1:''')
change('generation=0;auxsync=0;', 'leader=output=waits=0;generation=0;auxsync=0;')
change('int frames(void)', 'int waited(void){return waits;}\nint frames(void)')
(d/'mock.c').write_text(s)
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 for k,files in [('mock',['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl,--wrap=poll',d/'mock.c',src/'e850-isp-session.c']),('real',[src/'e850-isp-frame.c',src/'e850-isp-session.c'])]:
  out=d/(arch+'-'+k+'.so')
  sp.run(flags+files+['-o',out],check=True)
  print(out.name,out.stat().st_size,digest(out))
PY
```

### 대기 시간 초과와 잘못된 이벤트 등 연속 수신기 40건

WSL Ubuntu · SHA256 `d5b173d31a5535c8606098e09be3e02f8af9be6dfafabe65dbc8df9106c840d4`

```bash
set -eu
ulimit -c 0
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

import subprocess,sys,json,types
assert hashlib.sha256((d/'mock.c').read_bytes()).hexdigest()=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
q0=P('/tmp/e850-isp-stream-fjhe6_6w/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='51f249128e93c97f96f547ec73bd589ba665653290c0130582215bfbd01c57a9'
lib=c.CDLL(str(q0))
lib.bind_plane.argtypes=[c.c_int,c.c_void_p]
lib.bind_plane.restype=lib.reset_mock.restype=None
cam.CAMERA_LOCK=root/'lock';cam.thermal=lambda:44300
read=P.read_text;lstat=P.lstat;fstat=os.fstat;open0=os.open;allocate=m._allocate_plane
assert [n for n,_ in m._NODES]==[lib.order(i) for i in range(7)]

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72328,\"13f5881d5af42d525d02dcda9f49a1c277b4ac7b8ed0d04b4f048310c40ab9e0\"],\"color.py\":[22543,\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\"]}\nincoming=P('/dev/shm/e850-nv-e6ff97d6b87aa89d')\ncandidate=base/'stream-e6ff97d6b87aa89d'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=3314,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=3314,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (1,4,12):samples[req]=(nv,ba)\n   return True\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n stage_changes()\n work=candidate/'pairs'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'requested').exists(),'already_requested')\n with (candidate/'requested').open('x') as f:f.write(nonce)\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
qbind=m._bind_preview
cam.PRINTK=root/'printk'
cam.PRINTK.write_text('8 4 1 7')
def fakeval(q):
 if q==cam.PRINTK:return q.read_text()
 if str(q).endswith('ignore_loglevel'):return 'N'
 return '650000'
cam.value=fakeval
from contextlib import contextmanager
@contextmanager
def console():
 cam.PRINTK.write_text('5 4 1 7')
 try:yield
 finally:cam.PRINTK.write_text('8 4 1 7')
cam.console=console
param=root/'param';param.write_text('/lib/firmware'+chr(10))
origin=m.guarded_observation
def acquire(*a,**kw):
 assert kw['source']=='camera'
 return origin(*a,source='synthetic')
m.guarded_observation=acquire
def setpath(v):
 assert v in ['/lib/firmware',str(root/'fw')]
 param.write_text(v+chr(10))
g.update(tail=lambda *a:None,healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for index,kind in enumerate(['normal','interruption','hup','badfd','bad_m0p','wrong_event','gate','fmtfail','fmtbad','frame','heat','gap','duplicate_frame','stale_meta','reuse','aux_start','aux_end','output_start','output_end','stop','stopqueue','q_m0p','q_p31','q_ss1','q_i0s','color','changed','partial','duplicate','seed1','seed2','flash','flags','len','export','name','heap','identity','alias','symlink']):
 m._bind_preview=qbind
 q=root/kind;q.mkdir()
 color=m.reference_color(src,3000 if kind=='warm' else 6500 if kind=='cool' else 4700)

 if kind=='color':color.gains[0]=0.9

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
 lib.reset_mock({'interruption':120,'hup':121,'badfd':122,'bad_m0p':123,'wrong_event':124,**{"duplicate_frame":103,"stale_meta":104,"reuse":105,"aux_start":106,"aux_end":107,"output_start":25,"output_end":32,"stop":26,"stopqueue":27,"q_m0p":111,"q_p31":112,"q_ss1":113,"q_i0s":114},'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)

 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=3314
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   g['attempt']((cam,{},m,lib,color,render),q)
  except (OSError,RuntimeError,ValueError) as e:
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(12)]
   assert lib.waited()>=48 and lib.checked()==1 and lib.frames()==12 and lib.state()==1
   for r in [1,4,12]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(12-1)
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],kind
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7'
 if kind=='normal':assert lib.format_ready()==107
 if kind in ('fmtbad','fmtfail'):
  r=json.loads((q/'session.json').read_text())
  assert r['node']==0 and r['op']&255==5 and r['started']==r['allocated']==0 and lib.commands()==5
  assert lib.format_ready()==(101 if kind=='fmtbad' else 1)
 if kind=='gate':assert not opened
 if kind in ["duplicate_frame","stale_meta","reuse","aux_start","aux_end","output_start","output_end","stop","stopqueue","q_m0p","q_p31","q_ss1","q_i0s"] and kind not in ('stopqueue','stop','aux_end','output_end'):
  assert lib.frames()<=2,kind
 if kind=='frame':assert json.loads((q/'session.json').read_text())['ended']==1
print('PAIR_OK',index+1,root)
PY
```

### 현재 부트 ID 및 펌웨어 식별자에 결합한 이력 감시기 19건

WSL Ubuntu · SHA256 `43a464cdf8ddc19d11a187ced0a5949d98f9bcff3efdd1e6ffc7334e3fb04acd`

```bash
python3 -IB - <<'PY'
import json,types,os,hashlib,re,tempfile
from pathlib import Path as P
from unittest.mock import patch
from contextlib import ExitStack
d=P.home()/'.local/share/e850-evidence'

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72328,\"13f5881d5af42d525d02dcda9f49a1c277b4ac7b8ed0d04b4f048310c40ab9e0\"],\"color.py\":[22543,\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\"]}\nincoming=P('/dev/shm/e850-nv-e6ff97d6b87aa89d')\ncandidate=base/'stream-e6ff97d6b87aa89d'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=3314,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=3314,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (1,4,12):samples[req]=(nv,ba)\n   return True\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n stage_changes()\n work=candidate/'pairs'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'requested').exists(),'already_requested')\n with (candidate/'requested').open('x') as f:f.write(nonce)\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
g=g['_g']
assert g['dest']('isp.so')==g['candidate']/'isp.so' and g['dest']('color.py')==g['candidate']/'color.py'
assert g['dest']('camera.py')==g['base']/'camera.py'
cam=g['types'].ModuleType('camera')
p=P('tools/desktop/e850-camera.py')
cam.__file__=str(p)
assert g['sha'](p.read_bytes())==g['pins']['camera.py'][1]
exec(compile(p.read_bytes(),str(p),'exec'),vars(cam))
cam.thermal=lambda:52000
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
ops={'FAULT':re.compile(plan['fault'],re.I),'BENIGN':re.compile(plan['benign'])}
start=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
assert g['sha'](start)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'
prev=(d/'e850-isp-observation-4hcsm008/tail.kmsg').read_bytes()
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
msgs=[b'good',b'OV5647 preview CSI drained FS=FE=5',b'OV5647 preview standby select failed (-5)',b'OV5647 preview drain failed (-110)',b'CSIS CRC error',b'itmon timeout',b'gap',b'no-overlap']+[split(prev)[n-2719].split(b';',1)[1].strip() for n in (3114,3126,3130,3145)]
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
msgs+=[split(hist)[n-1325].split(b';',1)[1].strip() for n in (2953,2955,2973,2976,3202,3220)]
msgs+=[b'corrupt']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'3316' if msg==b'gap' else b'3315')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==3315
   except RuntimeError as e:assert i>=2;print(i,str(e)[:28])
   else:assert i<2
print('LIVE_GUARD',len(msgs))
PY
```

### SS1 및 M0P 완료 신호 기반 수신기와 12개 연속 요청

WSL Ubuntu · SHA256 `6312de7c12a2cb8dd4dbeb60f0aa0cae6003501cc06103ad2f337676e81f2d11`

```bash
set -eu
python3 -I - send <<'PY'
from pathlib import Path as P
import os,hashlib,subprocess,sys
os.umask(0o077)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
sha=lambda b:hashlib.sha256(b).hexdigest()
parts={"isp.so":[72328,"13f5881d5af42d525d02dcda9f49a1c277b4ac7b8ed0d04b4f048310c40ab9e0"],"color.py":[22543,"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3"]}
files=[P('/tmp/e850-isp-stream-fjhe6_6w/arm64-real.so'),P('tools/desktop/e850_ov5647_color.py')]
blob=b''
for (key,(length,digest)),p in zip(parts.items(),files,strict=True):
 raw=p.read_bytes()
 assert [len(raw),sha(raw)]==[length,digest]
 if key.endswith('.py'):compile(raw,key,'exec')
 else:assert raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20],'little')==183
 blob+=raw
ram='/dev/shm/e850-nv-'+sha(blob)[:16]
import shlex
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(findmnt -n -o FSTYPE --target /dev/shm)" = tmpfs; test "$(df -k --output=avail /dev/shm|tail -1)" -gt 32768; '
cmd+='set -- /sys/class/thermal/thermal_zone[0-9]*;test "$#" = 3; for f in "$@";do test "$(cat "$f/mode")" = enabled; t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 11;done; '
cmd+='mkdir -m700 '+ram+'; cd '+ram+'; '
for key,(n,h) in parts.items():
 assert shlex.quote(key)==key
 cmd+=f'head -c {n} > {key}; test "$(sha256sum {key}|cut -c1-64)" = {h}; '
cmd+='for f in "$@";do t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 12;done; echo ISP_RAM_CHECKED'
subprocess.run(['sh','-n','-c',cmd],check=True)
print('input',len(blob),sha(blob),len(cmd))
if sys.argv[1]=='dry':sys.exit()
assert sys.argv[1]=='send'
import subprocess as s
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout

actual=ssh(cmd,blob)
assert actual.strip()==b'ISP_RAM_CHECKED'
print(actual.decode().strip())
PY
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+75\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72328,\\\"13f5881d5af42d525d02dcda9f49a1c277b4ac7b8ed0d04b4f048310c40ab9e0\\\"],\\\"color.py\\\":[22543,\\\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\\\"]}\\nincoming=P('/dev/shm/e850-nv-e6ff97d6b87aa89d')\\ncandidate=base/'stream-e6ff97d6b87aa89d'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.drain(False,rows)\\n need(mon.last>=3314,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x,y=c.string_at(s,144),c.string_at(t,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work):\\n cam,ops,co,lib,color,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=3314,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (1,4,12):samples[req]=(nv,ba)\\n   return True\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n directory(base,0)\\n directory(incoming,1000)\\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\\n candidate.mkdir(0o700)\\n for key,pin in updates.items():\\n  raw=checked(incoming/key,pin,1000)\\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\\n  checked(dest(key),pin)\\n directory(candidate,0)\\n current()\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n stage_changes()\\n work=candidate/'pairs'\\n work.mkdir(0o700)\\n comps=setup()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'requested').exists(),'already_requested')\\n with (candidate/'requested').open('x') as f:f.write(nonce)\\n pid=os.fork()\\n if not pid:\\n  try:\\n   attempt(comps,work)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-poll-'+token+'/check.py'\njob='e850-isp-poll-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' once {boot} {token}' in job and job.count('systemd-run')==1
assert 'exec' not in job.split('extra.append(f')[-1].split('extra.extend')[0]
sp.run(['bash','-n'],input=job,text=True,check=True)
if sys.argv[1]=='dry':
 print('RX_BINDING_OK',len(body),len(job));sys.exit()
assert sys.argv[1]=='live'
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body);proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 match=re.fullmatch(r'RX_READY (e850-isp-ftdi-[-_a-z0-9]+[.]log)',line.strip())
 if match:
  assert not sent and proc.poll() is None
  path=P.home()/'.local/share/e850-evidence'/match[1]
  assert path.is_file() and path.stat().st_uid==os.getuid() and path.resolve()==path
  sent=True
  result=sp.run(['bash','-c',job],timeout=100)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 15:14 KST 결과

첫 연속 요청 1/12에서 중단. 31P부터 하단 300줄 검정. 두 번째 요청에서 완료 전 DQBUF 로그와 CSIS 중첩, F4 NDONE. 양쪽 suspended/0을 확인했다. 다음은 완료 신호를 기다리는 수정본 실측이다. 8be84c8, e850-platform-obs-0a63a5a6b66d.json 9701934ad0556dc4c9e766dc980a8cbd788b2bb0b10482dc81a6946787cbf768, e850-isp-ftdi-27x_cq3x.log a014886edc717e0cae6cfb817c6f1df1dfe6d56c4176a7458cb3db7525e22b28, e850-isp-observation-n9qe144m/capture.tar 839680 B 7410a823a728f505572b0fce295fdf2e30b4376040a1e51b43938f02717d052c. frame/1.ba81 3fba12468e946eec5ac88a981a96451859017efe2733de1e9dfdc20a809b40ea와 1.nv12 fd022dc58062fa3eee2832a97b1e2a5403c507168eb59c83d1cd1a05d57d1e34. 31P 0 영역 260732/307200, Y 266518/307200. 2944번 SS1 shot mismatch(4,2)는 is-groupmgr.c에서 내부 프레임 진행에 맞춰 fcount 전진. #2945~2952 빈 DQBUF, #2953~2956 실제 인터럽트 중첩·누락, #2963 F4 CIN ROW 8794 µs, #2973~2977 NDONE. 시간 순서는 확인했지만 UART 출력의 단독 인과는 미확정이다. #2984 CSI FS=FE=7이나 3AA FE 4/5, #3216 시간 초과, #3220 pixelCount 불일치, #3221 CoreReset 이후 닫힘. is-hw-control.c 재개방 시 Vvalid와 카운터 초기화. 최고 52°C, DVFS 1, CAM 650000과 /lib/firmware 복귀. e850-platform-obs-7404ae05959a.json a87a4fd2e1ffd0a4c792c500a3ed54e2970b947e07085d0aa59366500cc729e8, e850-isp-history-qwk86kzf/prefix.kmsg 1325…3314 8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98. 연결 이력 3315개 전체 일치와 오류 13개를 고정했다. 실제 커널 vb2 소스 비교, poll 모의 40건, 실물 이력 모의 19건 통과. 새 ARM64 13f5881d5af42d525d02dcda9f49a1c277b4ac7b8ed0d04b4f048310c40ab9e0, 실행기 96bebccb4a8ef4bf4d77affba9d991d51b1bfdcd58e312413c0b2086256fb0ae. 최대 911 B 24개. 동일 실패 반복 금지.

### 두 번째 연속 요청의 결과 수신

WSL Ubuntu · SHA256 `1aa2fb22aafca0d78aebfadd1c7c56fc2560cd7ff9f12c2eb462dfdd2bc091d0`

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

import re,tarfile,io
token,extent,expected='1ba0725e5d86',1597440,'70927cc037c5981fe903a6bb375d1cd54ded7dd30c180edf042e28a7a0f43484'
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[a-f0-9]{12}',token) and re.fullmatch('[a-f0-9]{64}',expected)
path='/dev/shm/e850-private-'+token+'/capture.tar'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-observation-'))
(p/'capture.tar').write_bytes(data)
assert (p/'capture.tar').read_bytes()==data
print('EVIDENCE',p.name,len(data),expected)
allowed={'timing.json','frame/1.nv12','frame/1.ba81','frame/4.nv12','frame/4.ba81','frame/12.nv12','frame/12.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)<=allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
```

### 두 번째 로그와 종료 상태 확인

WSL Ubuntu · SHA256 `54548d71243af73a164d8db597d24de3fadfb2344a6a832a2c124c6e7f318501`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-gs_al3m7'
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
t=(d/'tail.kmsg').read_bytes()
a=(d/'camera.kmsg').read_bytes()
tail=rows(t)
assert b''.join(tail)==t and b''.join(tail[1:]).startswith(a)
first=int(tail[0].split(b',')[1])
print('KMSG',first,first+len(tail)-1,len(tail),'trailing',len(tail)-len(rows(a))-1)
base=None
for n,r in enumerate(tail,first):
 seq,tm=map(int,r.split(b',')[1:3])
 assert n==seq
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace').replace('[@][0]','')
 if 'stream on' in m:base=tm
 if re.search(r'OV5647 preview|stream (?:on|off)|Stream (?:On|Off)|(?:3XP|M0P)\]\[F\d+\] DONE|fs\(\d+\), cl|error|fail|CorruptedIntr|RgbGamma|warning|timeout|invalid |NDONE|\[BUG\]|\[ERR\]|sensor mode|apply_setfile|([A-Z]+:-E)|IOMMU.*fault|\[OV5647\]',m,re.I):
  print(seq,(tm-base)//100 if base else 0,re.sub(r'0x[0-9a-fA-F]{6,}','addr',m)[:117])
if (d/'exception.txt').exists():print('STOP',(d/'exception.txt').read_text().splitlines()[-1][:162])
PY
```

### 31P·M0P 밝기와 색 분포

WSL Ubuntu · SHA256 `559a4596f8ebb7305118d2212cc2b93d3d2a15135762176ee3befe2bb08799d9`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-gs_al3m7'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='70927cc037c5981fe903a6bb375d1cd54ded7dd30c180edf042e28a7a0f43484'
out=P(tempfile.mkdtemp(prefix="e850-isp-view-"))
print(out)
dll=P('/tmp/e850-isp-preview-1y2j7lso/host-nv12.so')
assert sha(dll.read_bytes())=='e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae'
(out/'e850-nv12.so').symlink_to(dll)
convert=runpy.run_path('tools/desktop/e850-preview.py')['convert_frame'](out,False)
timing=json.loads((d/'timing.json').read_bytes())
assert all(q[0]==i+1 and (not i or q[1]>timing[i-1][1] and q[2]>timing[i-1][2]) for i,q in enumerate(timing))
print('matched',len(timing),[q[1] for q in timing[:24]])
if len(timing)>1:
 dur=(timing[-1][2]-timing[0][2])/1e9
 print('span',round(dur,4),'Hz',round((len(timing)-1)/dur,2))
prev={}
for f in sorted((d/'frame').glob('*.nv12'),key=lambda f:int(f.stem)):
 nv=f.read_bytes();ba=f.with_suffix('.ba81').read_bytes()
 assert len(ba)==307200 and len(nv)==460800
 (out/(f.stem+'.ppm')).write_bytes(convert(nv))
 (out/(f.stem+'.pgm')).write_bytes(b'P5\n640 480\n255\n'+ba)
 for k,x in [('31P',ba),('Y',nv[:307200])]:
  mean=sum(x)/len(x)
  print(f.stem,k,min(x),max(x),round(mean,2),'zero',x.count(0),'bottom', [round(sum(x[i:i+38400])/38400,2) for i in range(0,len(x),38400)],'changed',sum(a!=b for a,b in zip(prev.get(k,b''),x)))
  prev[k]=x
 print('UV',[(min(c),max(c),round(sum(c)/len(c),2)) for c in [nv[307200::2],nv[307201::2]]])
PY
```

### 종료 후 로그 보존과 인터럽트 분포

WSL Ubuntu · SHA256 `2f2c280e87c1155c206b0c730355e86c1755b4c57f10b690052b319e9e052472`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-34\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(csis|csidma|3aa|taa|tpu|mcsc|mcs[0-9]|pablo|isp|^is[-_]|fimc)/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 보존한 원문을 SSH로 회수

WSL Ubuntu · SHA256 `5ba101858668f765825be104c01f3a23cb953dda33251bb76b39b45089dfaf6a`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-34\",\"rb\").read(); assert len(r)==159081 and hashlib.sha256(r).hexdigest()==\"1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5\";f=open(\"/dev/shm/e850-history-1eea94ec632a\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'","echo OBS=ALLOWED:$(awk '/Cpus_allowed_list/{print $2}' /proc/self/status);echo OBS=ON:$(cat /sys/devices/system/cpu/online);echo OBS=ACTIVE:$(cat /sys/devices/system/cpu/active 2>/dev/null || echo NA);echo OBS=IRQ:$(cat /proc/irq/135/effective_affinity_list)"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-1eea94ec632a')
assert len(r)==159081 and hashlib.sha256(r).hexdigest()=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 기동부터 연속 요청까지 로그 연결

WSL Ubuntu · SHA256 `c4d5a782a0610f43b374c521ced14203957dad8feb32490c9a6b994362f6fbd6`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,hashlib,re,runpy,json
d=P.home()/'.local/share/e850-evidence'
def sha(v):return hashlib.sha256(v).hexdigest()
def need(x,why='check'):
 if not x:raise RuntimeError(why)
def split(raw,n,end):
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
 need(b''.join(a)==raw and len(a)==end+1-n,'rows')
 for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\n'),'continuity')
 return a
def join(pre,history):
 need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')
 need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')
 a,b=split(pre,0,2020),split(history,1325,3314)
 need(a[1325:]==b[:696],'overlap')
 rows=a[:1325]+b
 need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')
 need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')
 return rows
pre=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
rows=join(pre,hist)
def add(rows,b):
 need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')
 c=split(b,1774,3737)
 need(rows[1774:]==c[:1541],'overlap 34')
 rows=rows[:1774]+c
 need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')
 return rows
rows=add(rows,(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=3314:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### 완료 상태 조회와 모의 오류 처리 빌드

WSL Ubuntu · SHA256 `ff955bcb6039923365f73f8026c267610037a26433d17535f84ec5543effca3c`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,tempfile,subprocess as sp,hashlib
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-isp-stream-'))
print('OUT',d,flush=True)
h=P('/tmp/e850-ov-abi-cBTys0Tg')
src=P('tools/desktop')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(src/'e850-isp-session.c')=='98f180f0eaf98f65a374cc9c4f377282ccaf7f2ba73a886119446f145662ae58'
assert digest(src/'e850-isp-frame.c')=='a932922e0a102e507b8cbe49d803f5ba0a9d21a9910329fe29e15ea93b6c2541'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='c67941d3546fb656176903a4d5a371c32d2501e50a71f1b884aadd6eae23f103'
assert digest(src/'e850_ov5647_color.py')=='3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3'
m=P('/tmp/e850-isp-preview-1y2j7lso/mock.c')
assert digest(m)=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
s=m.read_text()
def change(i,j):
 global s
 assert s.count(i)==1
 s=s.replace(i,j)
change('static int input,ctrl','static int ss1fmt,input,ctrl')
change('mask=ctrl=input=0','mask=ctrl=input=ss1fmt=0')
change('if(input)assert(ctrl==3);','if(input)assert(ctrl==3 && ss1fmt==1);')
change('assert(fd!=120 && fd!=160 && ctrl==4);','''assert(fd!=120 && fd!=160);
 if(fd==102 && op==VIDIOC_S_FMT){
  assert(ctrl==3 && input==1 && ss1fmt==0);
  ss1fmt++;
 }else assert(ctrl==4 && ss1fmt==1 && input==7);''')
change('s,E850_META,12','s,E850_META,1')
change('m->rcount=12','m->rcount=1')
change('int commands(void)','int format_ready(void){return ss1fmt*100+input;}\nint commands(void)')
change('assert(s->shot.ctl.tonemap.mode==TONEMAP_MODE_CONTRAST_CURVE', '''const struct camera2_tonemap_ctl expected={.mode=TONEMAP_MODE_FAST};
  assert(!memcmp(&expected,&s->shot.ctl.tonemap,sizeof(expected)));
  assert(s->shot.ctl.tonemap.mode==TONEMAP_MODE_FAST''')
change('static int syncs,','static unsigned generation;\nstatic int auxsync;\nstatic unsigned char *inter;\nstatic int syncs,')
change('if(used==4)pixels=ptr;', 'if(used==4)pixels=ptr;\n if(used==2)inter=ptr;')
change('  if(seed<2){','''  if(fd==21 && seq==10 && ((struct dma_buf_sync*)arg)->flags==3) {
   assert(!active && seed==2 && syncs==2 && !auxsync && queued==4 && !delay && started && !stopped);
   seed=seq=syncs=queued=0;delay=15;generation++;
   if(bad==105)return reject(EIO);
  }
  if(fd==22){
   assert(seq==10 && !active && syncs==1 && started==1 && !stopped);
   unsigned flags=((struct dma_buf_sync*)arg)->flags;
   assert(flags==(unsigned)(auxsync?5:1));
   if(bad==106 && !auxsync && generation==1)return reject(EIO);
   auxsync=!auxsync;
   if(bad==107 && !auxsync && generation==1)return reject(EIO);
   return 0;
  }
  if(seed<2){''')
change('assert(fd==24 && started==1 && !stopped);','assert(fd==24 && started==1 && !stopped && !auxsync);')
change('if(call==fail)return reject(EIO);','''if(call==fail)return reject(EIO);
 if(op==VIDIOC_QBUF && generation==1 && bad>=111 && bad<=114 && queued==bad-111)return reject(EAGAIN);''')
change('e850_validate_31s(s,E850_META,1)','e850_validate_31s(s,E850_META,generation+1)')
change('pixels[i]=(uint8_t)i','pixels[i]=(uint8_t)(i+generation)')
change('if(fd==102)((Shot*)meta[0])->shot.dm.request.frameCount=17;','''unsigned frame=(bad==103)?17:17+3*generation;
 if(fd==102)((Shot*)meta[0])->shot.dm.request.frameCount=frame;
 if(fd==122)memset(inter,1+generation,E850_BA81);''')
change('m->fcount=17;m->findex=0;m->rcount=1;', '''m->fcount=frame;m->findex=0;m->rcount=generation+1;
  if(generation==1 && bad==104 && fd==170){m->rcount--;}\n  ''')
change('bad=variant;fail=fault;delay=15;','generation=0;auxsync=0;bad=variant;fail=fault;delay=15;')
change('assert(!active && !mask);','assert(!active && !mask && !auxsync);')
change('int commands(void)','int frames(void){return generation+1;}\nint commands(void)')
change('#include <assert.h>','#include <assert.h>\n#include <poll.h>')
change('int __wrap_ioctl(int fd,','''static int leader,output,waits;
int __wrap_poll(struct pollfd *p,nfds_t n,int ms) {
 assert(p && n==1 && ms==5 && mask==31 && started==1 && !stopped);
 assert((p->fd==102 && p->events==POLLOUT && queued==3) ||
        (p->fd==170 && p->events==POLLIN && queued==4));
 waits++;
 if(bad==120)return reject(EINTR);
 if(bad==121){p->revents=POLLHUP|p->events;return 1;}
 if(bad==122){p->revents=POLLNVAL;return 1;}
 if(bad==123 && p->fd==170){p->revents=POLLERR;return 1;}
 if(bad==124){p->revents=p->fd==170?POLLOUT:POLLIN;return 1;}
 if(waits%3==1)return 0;
 if(p->fd==102)leader=1;else output=1;
 p->revents=p->events;
 return 1;
}
int __wrap_ioctl(int fd,''')
change('int bit=fd==102?1:', '''if(fd==102){assert(leader);leader=0;}
 if(fd==170){assert(output);output=0;}
 int bit=fd==102?1:''')
change('generation=0;auxsync=0;', 'leader=output=waits=0;generation=0;auxsync=0;')
change('int frames(void)', 'int waited(void){return waits;}\nint frames(void)')
change('static int leader,output,waits;', 'static int leader,output,waits,done,pending;')
change('if(bad==3 && fd==170 && b->index==3)p[1].length--;','''if(bad==3 && fd==170 && b->index==3)p[1].length--;
  if(started){
   assert(b->index==0 && (fd==122 || fd==130));
   unsigned bit=fd==122?2:8;
   if(delay&bit){
    delay&=~bit;
    b->flags=V4L2_BUF_FLAG_QUEUED;
    pending++;
   }else {
    done|=bit;
    b->flags=V4L2_BUF_FLAG_DONE;
   }
   if(bad==125 && fd==122)b->flags|=V4L2_BUF_FLAG_ERROR;
   if(bad==126 && fd==130)b->flags|=V4L2_BUF_FLAG_ERROR;
   if(bad==127 && fd==130)b->flags=0;
   if(bad==128 && fd==130)b->flags=V4L2_BUF_FLAG_DONE|V4L2_BUF_FLAG_QUEUED;
   if(bad==129 && fd==130)return reject(EIO);
  }''')
change('if(delay&bit){delay&=~bit;return reject(EAGAIN);}', '''if(fd==122 || fd==130){assert((done&bit) && !(delay&bit));done&=~bit;}
 if(delay&bit){delay&=~bit;return reject(EAGAIN);}''')
change('leader=output=waits=0;', 'done=pending=leader=output=waits=0;')
change('int waited(void)', 'int deferred(void){return pending;}\nint waited(void)')
change('if(!fail && (!bad||bad==28||bad==29||bad>=70)){','''if (bad>=126 && bad<=129 && seq==7) {
   assert(fd==25 && b->flags==(DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ) && active==(1u<<5));
  } else if(!fail && (!bad||bad==28||bad==29||bad>=70)){''')
(d/'mock.c').write_text(s)
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 for k,files in [('mock',['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl,--wrap=poll',d/'mock.c',src/'e850-isp-session.c']),('real',[src/'e850-isp-frame.c',src/'e850-isp-session.c'])]:
  out=d/(arch+'-'+k+'.so')
  sp.run(flags+files+['-o',out],check=True)
  print(out.name,out.stat().st_size,digest(out))
PY
```

### 촬영 수명과 반환 순서 45건

WSL Ubuntu · SHA256 `0a3ce481e066feb318faa4f3ac8e1b5e0788de4baeffaf65ada94729b768966d`

```bash
set -eu
ulimit -c 0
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

import subprocess,sys,json,types
assert hashlib.sha256((d/'mock.c').read_bytes()).hexdigest()=='5ebc01befc001fe571e56f4fe47e82f23eaf4fd3c228511e4d7eb0f5127a3cb5'
q0=P('/tmp/e850-isp-stream-gnv247b4/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='491dad67086d3bbc87a9070a2da344ef2fb1f2a0283f49fb1398bdb6bbf46a7e'
lib=c.CDLL(str(q0))
lib.bind_plane.argtypes=[c.c_int,c.c_void_p]
lib.bind_plane.restype=lib.reset_mock.restype=None
cam.CAMERA_LOCK=root/'lock';cam.thermal=lambda:44300
read=P.read_text;lstat=P.lstat;fstat=os.fstat;open0=os.open;allocate=m._allocate_plane
assert [n for n,_ in m._NODES]==[lib.order(i) for i in range(7)]

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72360,\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\"],\"color.py\":[22543,\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\"]}\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\ncandidate=base/'stream-70ec10b1df35662b'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=3737,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=3737,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (1,4,12):samples[req]=(nv,ba)\n   return True\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(4,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_4_7')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'pairs'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'requested').exists(),'already_requested')\n with (candidate/'requested').open('x') as f:f.write(nonce)\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
qbind=m._bind_preview
cam.PRINTK=root/'printk'
cam.PRINTK.write_text('8 4 1 7')
def fakeval(q):
 if q==cam.PRINTK:return q.read_text()
 if str(q).endswith('ignore_loglevel'):return 'N'
 return '650000'
cam.value=fakeval
from contextlib import contextmanager
@contextmanager
def console():
 cam.PRINTK.write_text('5 4 1 7')
 try:yield
 finally:cam.PRINTK.write_text('8 4 1 7')
cam.console=console
param=root/'param';param.write_text('/lib/firmware'+chr(10))
origin=m.guarded_observation
def acquire(*a,**kw):
 assert kw['source']=='camera'
 return origin(*a,source='synthetic')
m.guarded_observation=acquire
def setpath(v):
 assert v in ['/lib/firmware',str(root/'fw')]
 param.write_text(v+chr(10))
g.update(tail=lambda *a:None,healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for index,kind in enumerate(['normal','interruption','hup','badfd','bad_m0p','wrong_event','qerr31','qerrisp','empty','contradict','qfail','gate','fmtfail','fmtbad','frame','heat','gap','duplicate_frame','stale_meta','reuse','aux_start','aux_end','output_start','output_end','stop','stopqueue','q_m0p','q_p31','q_ss1','q_i0s','color','changed','partial','duplicate','seed1','seed2','flash','flags','len','export','name','heap','identity','alias','symlink']):
 m._bind_preview=qbind
 q=root/kind;q.mkdir()
 color=m.reference_color(src,3000 if kind=='warm' else 6500 if kind=='cool' else 4700)

 if kind=='color':color.gains[0]=0.9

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
 lib.reset_mock({'interruption':120,'hup':121,'badfd':122,'bad_m0p':123,'wrong_event':124,'qerr31':125,'qerrisp':126,'empty':127,'contradict':128,'qfail':129,**{"duplicate_frame":103,"stale_meta":104,"reuse":105,"aux_start":106,"aux_end":107,"output_start":25,"output_end":32,"stop":26,"stopqueue":27,"q_m0p":111,"q_p31":112,"q_ss1":113,"q_i0s":114},'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)

 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=3737
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   g['attempt']((cam,{},m,lib,color,render),q)
  except (OSError,RuntimeError,ValueError) as e:
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(12)]
   assert lib.waited()>=48 and lib.deferred()==24 and lib.checked()==1 and lib.frames()==12 and lib.state()==1
   for r in [1,4,12]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(12-1)
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],kind
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7'
 if kind=='normal':assert lib.format_ready()==107
 if kind in ('fmtbad','fmtfail'):
  r=json.loads((q/'session.json').read_text())
  assert r['node']==0 and r['op']&255==5 and r['started']==r['allocated']==0 and lib.commands()==5
  assert lib.format_ready()==(101 if kind=='fmtbad' else 1)
 if kind=='gate':assert not opened
 if kind in ["duplicate_frame","stale_meta","reuse","aux_start","aux_end","output_start","output_end","stop","stopqueue","q_m0p","q_p31","q_ss1","q_i0s"] and kind not in ('stopqueue','stop','aux_end','output_end'):
  assert lib.frames()<=2,kind
 if kind=='frame':assert json.loads((q/'session.json').read_text())['ended']==1
print('PAIR_OK',index+1,root)
PY
```

### 과거와 신규 결함 식별, 프로세스 배치 시험

WSL Ubuntu · SHA256 `d09998b2d1120c1771abbe8dc9ff20f3eb4b2430ee41f8c6002b3cafe28d2c86`

```bash
python3 -IB - <<'PY'
import json,types,os,hashlib,re,tempfile
from pathlib import Path as P
from unittest.mock import patch
from contextlib import ExitStack
d=P.home()/'.local/share/e850-evidence'

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72360,\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\"],\"color.py\":[22543,\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\"]}\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\ncandidate=base/'stream-70ec10b1df35662b'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=3737,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=3737,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (1,4,12):samples[req]=(nv,ba)\n   return True\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(4,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_4_7')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'pairs'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'requested').exists(),'already_requested')\n with (candidate/'requested').open('x') as f:f.write(nonce)\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
outer=g
g=g['_g']
assert g['dest']('isp.so')==g['candidate']/'isp.so' and g['dest']('color.py')==g['candidate']/'color.py'
assert g['dest']('camera.py')==g['base']/'camera.py'
cam=g['types'].ModuleType('camera')
p=P('tools/desktop/e850-camera.py')
cam.__file__=str(p)
assert g['sha'](p.read_bytes())==g['pins']['camera.py'][1]
exec(compile(p.read_bytes(),str(p),'exec'),vars(cam))
cam.thermal=lambda:52000
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
ops={'FAULT':re.compile(plan['fault'],re.I),'BENIGN':re.compile(plan['benign'])}
start=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
assert g['sha'](start)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'
prev=(d/'e850-isp-observation-4hcsm008/tail.kmsg').read_bytes()
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
msgs=[b'good',b'OV5647 preview CSI drained FS=FE=5',b'OV5647 preview standby select failed (-5)',b'OV5647 preview drain failed (-110)',b'CSIS CRC error',b'itmon timeout',b'gap',b'no-overlap']+[split(prev)[n-2719].split(b';',1)[1].strip() for n in (3114,3126,3130,3145)]
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
msgs+=[split(hist)[n-1325].split(b';',1)[1].strip() for n in (2953,2955,2973,2976,3202,3220)]
hist2=(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes()
msgs+=[split(hist2)[n-1774].split(b';',1)[1].strip() for n in (3593,3596,3597,3645)]
msgs+=[b'corrupt',b'corrupt2']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist2)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'3739' if msg==b'gap' else b'3738')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   if str(path)=='/run/e850-isp-archive-34':return hist2+(b'!' if msg==b'corrupt2' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==3738
   except RuntimeError as e:assert i>=2;print(i,str(e)[:28])
   else:assert i<2
import os
for i,aff in enumerate([[set(range(8)),set(range(4,8))],[{0}],[set(range(8)),{1}]]):
 with patch.object(os,'sched_getaffinity',side_effect=aff),patch.object(os,'sched_setaffinity') as ss:
  try:outer['placement']()
  except RuntimeError as e:assert i and str(e) in ('affinity','affinity_read')
  else:assert i==0
  if i!=1:ss.assert_called_once_with(0,set(range(4,8)))
  else:ss.assert_not_called()
print('LIVE_GUARD',len(msgs),'AFFINITY',3)
PY
```

### CPU 4~7 촬영 프로세스와 QUERYBUF를 적용한 RAM 시험

WSL Ubuntu · SHA256 `1acd49bae430ad4e284b2a4c19c16e09511f8eec79797548698c339a7fa32ece`

```bash
set -eu
python3 -I - send <<'PY'
from pathlib import Path as P
import os,hashlib,subprocess,sys
os.umask(0o077)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
sha=lambda b:hashlib.sha256(b).hexdigest()
parts={"isp.so":[72360,"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe"],"color.py":[22543,"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3"]}
files=[P('/tmp/e850-isp-stream-gnv247b4/arm64-real.so'),P('tools/desktop/e850_ov5647_color.py')]
blob=b''
for (key,(length,digest)),p in zip(parts.items(),files,strict=True):
 raw=p.read_bytes()
 assert [len(raw),sha(raw)]==[length,digest]
 if key.endswith('.py'):compile(raw,key,'exec')
 else:assert raw[:6]==b'\x7fELF\x02\x01' and int.from_bytes(raw[18:20],'little')==183
 blob+=raw
ram='/dev/shm/e850-nv-'+sha(blob)[:16]
import shlex
cmd='set -eu; umask 077; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(findmnt -n -o FSTYPE --target /dev/shm)" = tmpfs; test "$(df -k --output=avail /dev/shm|tail -1)" -gt 32768; '
cmd+='set -- /sys/class/thermal/thermal_zone[0-9]*;test "$#" = 3; for f in "$@";do test "$(cat "$f/mode")" = enabled; t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 11;done; '
cmd+='mkdir -m700 '+ram+'; cd '+ram+'; '
for key,(n,h) in parts.items():
 assert shlex.quote(key)==key
 cmd+=f'head -c {n} > {key}; test "$(sha256sum {key}|cut -c1-64)" = {h}; '
cmd+='for f in "$@";do t=$(cat "$f/temp");test "$t" -ge 5000 && test "$t" -lt 76000 && test "$t" != 10000 || exit 12;done; echo ISP_RAM_CHECKED'
subprocess.run(['sh','-n','-c',cmd],check=True)
print('input',len(blob),sha(blob),len(cmd))
if sys.argv[1]=='dry':sys.exit()
assert sys.argv[1]=='send'
import subprocess as s
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
cfg=s.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command','\n'.join(ps+['Join-Path $d ssh_config'])],timeout=10,text=True).strip()
assert cfg.endswith(r'\E850Remote\ssh_config') and '\n' not in cfg
def ssh(script,data=None):
 r=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',script],input=data,capture_output=True,timeout=130)
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout

actual=ssh(cmd,blob)
assert actual.strip()==b'ISP_RAM_CHECKED'
print(actual.decode().strip())
PY
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+75\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72360,\\\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\\\"],\\\"color.py\\\":[22543,\\\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\\\"]}\\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\\ncandidate=base/'stream-70ec10b1df35662b'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.drain(False,rows)\\n need(mon.last>=3737,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x,y=c.string_at(s,144),c.string_at(t,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work):\\n cam,ops,co,lib,color,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=3737,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (1,4,12):samples[req]=(nv,ba)\\n   return True\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n directory(base,0)\\n directory(incoming,1000)\\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\\n candidate.mkdir(0o700)\\n for key,pin in updates.items():\\n  raw=checked(incoming/key,pin,1000)\\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\\n  checked(dest(key),pin)\\n directory(candidate,0)\\n current()\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(4,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_4_7')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'pairs'\\n work.mkdir(0o700)\\n comps=setup()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'requested').exists(),'already_requested')\\n with (candidate/'requested').open('x') as f:f.write(nonce)\\n pid=os.fork()\\n if not pid:\\n  try:\\n   attempt(comps,work)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' once {boot} {token}' in job and job.count('systemd-run')==1
assert 'exec' not in job.split('extra.append(f')[-1].split('extra.extend')[0]
sp.run(['bash','-n'],input=job,text=True,check=True)
if sys.argv[1]=='dry':
 print('RX_BINDING_OK',len(body),len(job));sys.exit()
assert sys.argv[1]=='live'
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body);proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 match=re.fullmatch(r'RX_READY (e850-isp-ftdi-[-_a-z0-9]+[.]log)',line.strip())
 if match:
  assert not sent and proc.poll() is None
  path=P.home()/'.local/share/e850-evidence'/match[1]
  assert path.is_file() and path.stat().st_uid==os.getuid() and path.resolve()==path
  sent=True
  result=sp.run(['bash','-c',job],timeout=100)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 15:23 KST 결과

175598f 실물에서 10/12쌍, F10 컬러 장면 관측. F32·33 NDONE으로 중단했다. 센서와 코어 suspended/0 복귀. 다음은 QUERYBUF와 사용자 프로세스 CPU 4~7을 적용해 12회 요청하는 1회 시험이다. FTDI e850-isp-ftdi-b8qq6nzf.log 2812 B SHA256 6ea7b355aad42e6f640129cb42e4a6322642ab634e5b816d4da0b98c51e92aad, e850-platform-obs-1ba0725e5d86.json c4262ef209665815368a7fa7b2c5facff6dcd70be35d895a2efe430cdf566135. 개인 WSL e850-isp-observation-gs_al3m7/capture.tar 1597440 B 70927cc037c5981fe903a6bb375d1cd54ded7dd30c180edf042e28a7a0f43484. F1,4,7,10,13,16,19,22,25,27의 첫·끝 간격 0.4245초, 표본 구간 21.2 fps. 최초 Y 평균 6.99, F10 31P 평균 135.36 SHA256 4b7b2fce0f8d3e6fe49029d1f6280315e3936d6578916d18ddf2dce3e9f51c07, M0P Y/U/V 143.80/124.75/142.59 SHA256 e5092815d389d034848d91b2bc4815149a800b0127c88c2048f38ff3f7c7bd79. 분홍 기운 관찰. I0S -11 네 건 뒤 #3593 CSIS 중첩, #3596 CheckInputCritical 실패, F32·33 NDONE, #3645/3674 미반환 큐. 3AA 33/33, MCS 31, 최고 54°C, CAM 690000→650000, DVFS 1, 저장 오류 0, 경로 복구. e850-platform-obs-f51fe2d30802.json 2b6244d2b7741c63eff028713b815384c52436858b811255c6266c4a261a2e91, e850-platform-obs-831a1c168fe5.json 483e2f1c24314baaba70088972b289e89431e3d018053f503b93af145d4c2fa6. e850-isp-history-79yk2se9/prefix.kmsg 1774..3737 1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5. 0..3737 복원 8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6. IRQ135 MCS 26건 모두 CPU0. 실행 프로세스만 분산할 계획이며 인과 미확인. R211 모의 45+24+3 통과, ARM64 72360 B 4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe, 제어기 b453ad997dd6607709e9161645387d9adb6bf27996f55a88a1914d7c7c6e5cd1. COM12 25개 최대 912자 및 FTDI 연결 모의 통과. 후속 실물 미실행.

### 개인 결과 회수 35

WSL Ubuntu · SHA256 `cd18141524492fa48b625a67ab2644dfafb03b4d979acac220e68f31c770f796`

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

import re,tarfile,io
token,extent,expected='660fa148e615',51200,'8a2af50d7f610e6fefa1d5c7005d2ff38c34acc86875501d54f3bc14ecb05a62'
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[a-f0-9]{12}',token) and re.fullmatch('[a-f0-9]{64}',expected)
path='/dev/shm/e850-private-'+token+'/capture.tar'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-observation-'))
(p/'capture.tar').write_bytes(data)
assert (p/'capture.tar').read_bytes()==data
print('EVIDENCE',p.name,len(data),expected)
allowed={'timing.json','frame/1.nv12','frame/1.ba81','frame/4.nv12','frame/4.ba81','frame/12.nv12','frame/12.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)<=allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
```

### 커널과 종료 기록 판독 35

WSL Ubuntu · SHA256 `d69e6eb73333f45c13d95b10773f31d26d7c31826c5f91c7d96e5f584c8ab657`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-051upro_'
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
t=(d/'tail.kmsg').read_bytes()
a=(d/'camera.kmsg').read_bytes()
tail=rows(t)
assert b''.join(tail)==t and b''.join(tail[1:]).startswith(a)
first=int(tail[0].split(b',')[1])
print('KMSG',first,first+len(tail)-1,len(tail),'trailing',len(tail)-len(rows(a))-1)
base=None
for n,r in enumerate(tail,first):
 seq,tm=map(int,r.split(b',')[1:3])
 assert n==seq
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace').replace('[@][0]','')
 if 'stream on' in m:base=tm
 if re.search(r'OV5647 preview|stream (?:on|off)|Stream (?:On|Off)|(?:3XP|M0P)\]\[F\d+\] DONE|fs\(\d+\), cl|error|fail|CorruptedIntr|RgbGamma|warning|timeout|invalid |NDONE|\[BUG\]|\[ERR\]|sensor mode|apply_setfile|([A-Z]+:-E)|IOMMU.*fault|\[OV5647\]',m,re.I):
  print(seq,(tm-base)//100 if base else 0,re.sub(r'0x[0-9a-fA-F]{6,}','addr',m)[:117])
if (d/'exception.txt').exists():print('STOP',(d/'exception.txt').read_text().splitlines()[-1][:162])
PY
```

### 영상 쌍 집계 35

WSL Ubuntu · SHA256 `763a7b2a9002c4c943d07319d4c2212f5e0a7a3afd6cb68dbe9c34d328cb3701`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-051upro_'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='8a2af50d7f610e6fefa1d5c7005d2ff38c34acc86875501d54f3bc14ecb05a62'
out=P(tempfile.mkdtemp(prefix="e850-isp-view-"))
print(out)
dll=P('/tmp/e850-isp-preview-1y2j7lso/host-nv12.so')
assert sha(dll.read_bytes())=='e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae'
(out/'e850-nv12.so').symlink_to(dll)
convert=runpy.run_path('tools/desktop/e850-preview.py')['convert_frame'](out,False)
timing=json.loads((d/'timing.json').read_bytes())
assert all(q[0]==i+1 and (not i or q[1]>timing[i-1][1] and q[2]>timing[i-1][2]) for i,q in enumerate(timing))
print('matched',len(timing),[q[1] for q in timing[:24]])
if len(timing)>1:
 dur=(timing[-1][2]-timing[0][2])/1e9
 print('span',round(dur,4),'Hz',round((len(timing)-1)/dur,2))
prev={}
for f in sorted((d/'frame').glob('*.nv12'),key=lambda f:int(f.stem)):
 nv=f.read_bytes();ba=f.with_suffix('.ba81').read_bytes()
 assert len(ba)==307200 and len(nv)==460800
 (out/(f.stem+'.ppm')).write_bytes(convert(nv))
 (out/(f.stem+'.pgm')).write_bytes(b'P5\n640 480\n255\n'+ba)
 for k,x in [('31P',ba),('Y',nv[:307200])]:
  mean=sum(x)/len(x)
  print(f.stem,k,min(x),max(x),round(mean,2),'zero',x.count(0),'bottom', [round(sum(x[i:i+38400])/38400,2) for i in range(0,len(x),38400)],'changed',sum(a!=b for a,b in zip(prev.get(k,b''),x)))
  prev[k]=x
 print('UV',[(min(c),max(c),round(sum(c)/len(c),2)) for c in [nv[307200::2],nv[307201::2]]])
PY
```

### 상태 대조와 원문 보존 35

WSL Ubuntu · SHA256 `061bb81f81e13cfae7fc6e1422e6b68ebd6ad05650e99efc3a6e6ca320c8cbb0`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-35\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 후속 이력 회수 35

WSL Ubuntu · SHA256 `18b5b8bf71229823f0ca85fa51f86354504a44108478890d8813eebf68eac03f`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-35\",\"rb\").read(); assert len(r)==159816 and hashlib.sha256(r).hexdigest()==\"e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286\";f=open(\"/dev/shm/e850-history-e14cbcc3d3f8\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-e14cbcc3d3f8')
assert len(r)==159816 and hashlib.sha256(r).hexdigest()=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 35

WSL Ubuntu · SHA256 `57448307c46ac2cbd1f3c31b7356ba93973f2971f05317b88714a36a2e9c1769`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,hashlib,re,runpy,json
d=P.home()/'.local/share/e850-evidence'
def sha(v):return hashlib.sha256(v).hexdigest()
def need(x,why='check'):
 if not x:raise RuntimeError(why)
def split(raw,n,end):
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
 need(b''.join(a)==raw and len(a)==end+1-n,'rows')
 for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\n'),'continuity')
 return a
def join(pre,history):
 need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')
 need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')
 a,b=split(pre,0,2020),split(history,1325,3314)
 need(a[1325:]==b[:696],'overlap')
 rows=a[:1325]+b
 need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')
 need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')
 return rows
pre=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
rows=join(pre,hist)
def add(rows,b):
 need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')
 c=split(b,1774,3737)
 need(rows[1774:]==c[:1541],'overlap 34')
 rows=rows[:1774]+c
 need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')
 return rows
rows=add(rows,(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes())
def add35(rows,b):
 need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')
 c=split(b,2118,4070)
 need(rows[2118:]==c[:1620],'overlap 35')
 rows=rows[:2118]+c
 need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')
 return rows
rows=add35(rows,(d/'e850-isp-history-6nt9hmrz/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=3737:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### 검출 경계와 복귀 경로 모의 36

WSL Ubuntu · SHA256 `43af6979b242a88a448a1c1b536bc526c76f0e6dee10d9792d9cc9f48b9aa743`

```bash
python3 -IB - <<'PY'
import json,types,os,hashlib,re,tempfile
from pathlib import Path as P
from unittest.mock import patch
from contextlib import ExitStack
d=P.home()/'.local/share/e850-evidence'

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72360,\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\"],\"color.py\":[22543,\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\"]}\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\ncandidate=base/'stream-70ec10b1df35662b'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=4070,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=4070,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (1,4,12):samples[req]=(nv,ba)\n   return True\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n for i in routes:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(4,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_4_7')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'irqs'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'irq_requested').exists(),'already_requested')\n with (candidate/'irq_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
outer=g
g=g['_g']
assert g['dest']('isp.so')==g['candidate']/'isp.so' and g['dest']('color.py')==g['candidate']/'color.py'
assert g['dest']('camera.py')==g['base']/'camera.py'
cam=g['types'].ModuleType('camera')
p=P('tools/desktop/e850-camera.py')
cam.__file__=str(p)
assert g['sha'](p.read_bytes())==g['pins']['camera.py'][1]
exec(compile(p.read_bytes(),str(p),'exec'),vars(cam))
cam.thermal=lambda:52000
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
ops={'FAULT':re.compile(plan['fault'],re.I),'BENIGN':re.compile(plan['benign'])}
start=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
assert g['sha'](start)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'
prev=(d/'e850-isp-observation-4hcsm008/tail.kmsg').read_bytes()
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
msgs=[b'good',b'OV5647 preview CSI drained FS=FE=5',b'OV5647 preview standby select failed (-5)',b'OV5647 preview drain failed (-110)',b'CSIS CRC error',b'itmon timeout',b'gap',b'no-overlap']+[split(prev)[n-2719].split(b';',1)[1].strip() for n in (3114,3126,3130,3145)]
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
msgs+=[split(hist)[n-1325].split(b';',1)[1].strip() for n in (2953,2955,2973,2976,3202,3220)]
hist2=(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes()
msgs+=[split(hist2)[n-1774].split(b';',1)[1].strip() for n in (3593,3596,3597,3645)]
hist3=(d/'e850-isp-history-6nt9hmrz/prefix.kmsg').read_bytes()
msgs+=[split(hist3)[n-2118].split(b';',1)[1].strip() for n in (3954,3993,4011)]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist3)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'4072' if msg==b'gap' else b'4071')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   if str(path)=='/run/e850-isp-archive-34':return hist2+(b'!' if msg==b'corrupt2' else b'')
   if str(path)=='/run/e850-isp-archive-35':return hist3+(b'!' if msg==b'corrupt3' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==4071
   except RuntimeError as e:assert i>=2;print(i,str(e)[:28])
   else:assert i<2
import os
for i,aff in enumerate([[set(range(8)),set(range(4,8))],[{0}],[set(range(8)),{1}]]):
 with patch.object(os,'sched_getaffinity',side_effect=aff),patch.object(os,'sched_setaffinity') as ss:
  try:outer['placement']()
  except RuntimeError as e:assert i and str(e) in ('affinity','affinity_read')
  else:assert i==0
  if i!=1:ss.assert_called_once_with(0,set(range(4,8)))
  else:ss.assert_not_called()
print('LIVE_GUARD',len(msgs),'AFFINITY',3)
import os
for scenario in ['ok','application','mismatch','wrong_name','missing','cpu','busy','wrong_hint','bad_mask','offline','drift','restore_failure']:
 writes=[]
 modes={i:'0-7' for i in (131,133,135)}
 nums={131:'3a1-0-0',133:'itp0-0-0',135:'mcs0-0'}
 def fake_read(p):
  if p=='/sys/devices/system/cpu/online':return '0-6' if scenario=='offline' else '0-7'
  if p=='/proc/interrupts':
   rows=[]
   for i,n in nums.items():
    if scenario=='missing' and i==131:continue
    values=[i,0,0,0,0,0,0,0]
    if modes[i]!='0-7':values[int(modes[i]) if scenario!='cpu' else 7]+=2
    if scenario=='wrong_name' and i==135:n='mcs1-0'
    rows.append(str(i)+': '+ ' '.join(map(str,values))+' GICv3 151 Level '+n)
   return '\n'.join(rows)
  i=int(p.parent.name)
  if p.name=='affinity_hint':return '01' if scenario=='wrong_hint' else '00'
  if p.name=='effective_affinity_list':
   if scenario=='mismatch' and i==133 and modes[i]=='2':return '0'
   return modes[i].split('-')[0]
  assert p.name=='smp_affinity_list'
  return '6' if scenario=='bad_mask' else modes[i]
 def getfd(path,flags):
  assert str(path).endswith('/smp_affinity_list')
  return int(path.parent.name)
 def fakewrite(i,b):
  v=b.decode().strip()
  assert v=='0-7' or int(v)=={131:1,133:2,135:3}[i]
  writes.append((i,v))
  if scenario=='restore_failure' and i==133 and v=='0-7':raise OSError(5,'mock')
  modes[i]=v
  return len(b)
 with patch.dict(outer,read=fake_read,cmd=lambda *a:'active' if scenario=='busy' else 'inactive',healthy=lambda c:None),patch.object(P,'resolve',lambda me,strict:me),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0)),patch.object(os,'open',getfd),patch.object(os,'write',fakewrite),patch.object(os,'close',lambda fd:None):
  try:
   with outer['split_irq'](None):
    assert modes=={131:'1',133:'2',135:'3'}
    if scenario=='application':raise RuntimeError('execution')
    if scenario=='drift':modes[131]='3'
  except RuntimeError as e:assert str(e)=={'application':'execution','mismatch':'irq_effective_133','wrong_name':'irq_name','missing':'irqs','cpu':'irq_moved','busy':'balance','wrong_hint':'irq_hint','bad_mask':'irq_mask_131','offline':'cpu','drift':'irq_mask_131','restore_failure':'irq_restore'}[scenario],str(e)
  else:assert scenario=='ok'
 assert all(m=='0-7' or (scenario=='restore_failure' and i==133) for i,m in modes.items())
 if scenario in ['wrong_name','missing','busy','wrong_hint','bad_mask','offline']:assert not writes
 elif scenario=='mismatch':assert writes[-2:]==[(133,'0-7'),(131,'0-7')]
 else:assert writes[-3:]==[(135,'0-7'),(133,'0-7'),(131,'0-7')]
print('IRQ_OK',12)
PY
```

### 사용 중인 세 IRQ만 배치하고 읽어 복원하는 촬영

WSL Ubuntu · SHA256 `b5b7a165bee456553c67c0a59dcaae8b157caf139a8b88baa5583bcded5ab98e`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+75\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72360,\\\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\\\"],\\\"color.py\\\":[22543,\\\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\\\"]}\\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\\ncandidate=base/'stream-70ec10b1df35662b'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.drain(False,rows)\\n need(mon.last>=4070,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x,y=c.string_at(s,144),c.string_at(t,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work):\\n cam,ops,co,lib,color,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=4070,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (1,4,12):samples[req]=(nv,ba)\\n   return True\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n directory(base,0)\\n directory(candidate,0)\\n for key,pin in updates.items():checked(dest(key),pin)\\n current()\\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\\ndef getirq():\\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\\n irq={}\\n for row in read('/proc/interrupts').splitlines():\\n  a=row.split()\\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\\n   i=int(a[0][:-1])\\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\\n   irq[i]=list(map(int,a[1:9]))\\n need(irq.keys()==routes.keys(),'irqs')\\n return irq\\ndef verify_irq(i,mode):\\n p=P('/proc/irq')/str(i)\\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\\ndef change_irq(i,mode):\\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\\n b=(mode+'\\\\n').encode('ascii')\\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\\n try:need(os.write(fd,b)==len(b),'irq_write')\\n finally:os.close(fd)\\n verify_irq(i,mode)\\n@contextmanager\\ndef split_irq(cam):\\n healthy(cam)\\n before=getirq()\\n for i in routes:verify_irq(i,'0-7')\\n changed=[]\\n try:\\n  for i,(_,cpu) in routes.items():\\n   changed.append(i)\\n   change_irq(i,str(cpu))\\n  say('IRQ_PREPARED')\\n  try:\\n   yield\\n  finally:\\n   after=getirq()\\n   for i,(_,cpu) in routes.items():\\n    delta=[a-b for a,b in zip(after[i],before[i])]\\n    say('IRQ',i,*delta)\\n    verify_irq(i,str(cpu))\\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\\n finally:\\n  errors=[]\\n  for i in reversed(changed):\\n   try:change_irq(i,'0-7')\\n   except BaseException as e:\\n    why(e)\\n    errors.append(i)\\n  need(not errors,'irq_restore')\\n  say('IRQ_RESTORED',len(changed))\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(4,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_4_7')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'irqs'\\n work.mkdir(0o700)\\n comps=setup()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'irq_requested').exists(),'already_requested')\\n with (candidate/'irq_requested').open('x') as f:f.write(nonce)\\n with split_irq(cam):\\n  capture(comps,work,cam,console,nonce)\\ndef capture(comps,work,cam,console,nonce):\\n pid=os.fork()\\n if not pid:\\n  try:\\n   attempt(comps,work)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' once {boot} {token}' in job and job.count('systemd-run')==1
assert 'exec' not in job.split('extra.append(f')[-1].split('extra.extend')[0]
sp.run(['bash','-n'],input=job,text=True,check=True)
if sys.argv[1]=='dry':
 print('RX_BINDING_OK',len(body),len(job));sys.exit()
assert sys.argv[1]=='live'
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body);proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 match=re.fullmatch(r'RX_READY (e850-isp-ftdi-[-_a-z0-9]+[.]log)',line.strip())
 if match:
  assert not sent and proc.poll() is None
  path=P.home()/'.local/share/e850-evidence'/match[1]
  assert path.is_file() and path.stat().st_uid==os.getuid() and path.resolve()==path
  sent=True
  result=sp.run(['bash','-c',job],timeout=100)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 15:28 KST 결과

3cdc5ae 첫 F1에서 MCS0 시작·종료 중첩으로 중단, 반환 완료 0쌍. 최고 52°C, 센서·코어 suspended/0 복귀. 다음은 기존 RAM 앱과 IRQ 131/133/135만 CPU 1/2/3으로 분리하는 12회 시험. #3954에서 MCS0 0x3, #3955 F1 DONE(0), #3957 CSI 2/2, ISP와 MCS 각 1/1. 종료 중 #3993/4011 큐 잔류가 연쇄 예외로 이어졌다. 최종 예외만 보면 최초 원인이 가려진다. is-hw-mcscaler-v3.c:107은 두 비트를 각각 처리한다. 사용자 공간의 완료 쌍이 확인되지 않아 중첩 검출 유지. is-v8_20_0/is-hw-chain.c의 이름과 /proc/interrupts를 대조해 3a1-0-0 128건, itp0-0-0 30건, mcs0-0 27건 모두 CPU0임을 확인했다. 마스크 0-7, 실효 0, 힌트 00, irqbalance 비활성. gic_set_affinity는 온라인 교집합의 첫 코어를 사용한다. 수신 프로세스 CPU 4~7 유지, 카메라 비가동 중만 세 IRQ를 설정하고 각 실효 코어, 횟수 증분과 역순 복구까지 대조한다. 시스템 기본 마스크, CSI 및 다른 IRQ는 유지한다. WSL 신규 이력 28건, 배치 3건, IRQ 정상·실패 12건 및 COM12 27개 최대 912자와 FTDI 결합 모의 통과. 제어기 094bc70e94f276ce6b0a583ca32e97d6b8db59885f3032cce6a49d17c357a273 실물 미실행. WSL 개인 증거 e850-platform-obs-660fa148e615.json 1384f37477c22cb8b9a87af64ede83380f86ff528dd9ef5b0b3f97ec3cd7e649, e850-isp-ftdi-0h07677m.log 1836 fd1fff41a989fe4934925c8afe8d6a31c60684c9c817bf94a312f619a333ae7f, e850-isp-observation-051upro_/capture.tar 51200 8a2af50d7f610e6fefa1d5c7005d2ff38c34acc86875501d54f3bc14ecb05a62, e850-platform-obs-ba21fa09d478.json 1010f61d93f44247fe04449adccf4d96dc5fb01b041776e382a25d08cb4ac31e, e850-platform-obs-9e4967b05842.json 6d7186fe5fa896744110aa491641630da2ba515d602e7904414b7730dfabc30d, e850-isp-history-6nt9hmrz/prefix.kmsg 2118 4070 159816 e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286, 결합 SHA256 b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414.

### 개인 결과 회수 36

WSL Ubuntu · SHA256 `8230da3d59ceee864131f50848ecbe734a9fffb93b19c6e6269d84c5fffb4700`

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

import re,tarfile,io
token,extent,expected='2a6e41fb68c9',829440,'57f8c78466229d19a525ea159ce25f7fe48923cca6276895c5ff641cbf9263c4'
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[a-f0-9]{12}',token) and re.fullmatch('[a-f0-9]{64}',expected)
path='/dev/shm/e850-private-'+token+'/capture.tar'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-observation-'))
(p/'capture.tar').write_bytes(data)
assert (p/'capture.tar').read_bytes()==data
print('EVIDENCE',p.name,len(data),expected)
allowed={'timing.json','frame/1.nv12','frame/1.ba81','frame/4.nv12','frame/4.ba81','frame/12.nv12','frame/12.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)<=allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
```

### 커널과 종료 기록 판독 36

WSL Ubuntu · SHA256 `409d37fad27a6e4de4cb176f253886dd901e685ddaf883821c6a4be0dea1de43`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-_8x4y52v'
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
t=(d/'tail.kmsg').read_bytes()
a=(d/'camera.kmsg').read_bytes()
tail=rows(t)
assert b''.join(tail)==t and b''.join(tail[1:]).startswith(a)
first=int(tail[0].split(b',')[1])
print('KMSG',first,first+len(tail)-1,len(tail),'trailing',len(tail)-len(rows(a))-1)
base=None
for n,r in enumerate(tail,first):
 seq,tm=map(int,r.split(b',')[1:3])
 assert n==seq
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace').replace('[@][0]','')
 if 'stream on' in m:base=tm
 if re.search(r'OV5647 preview|stream (?:on|off)|Stream (?:On|Off)|(?:3XP|M0P)\]\[F\d+\] DONE|fs\(\d+\), cl|error|fail|CorruptedIntr|RgbGamma|warning|timeout|invalid |NDONE|\[BUG\]|\[ERR\]|sensor mode|apply_setfile|([A-Z]+:-E)|IOMMU.*fault|\[OV5647\]',m,re.I):
  print(seq,(tm-base)//100 if base else 0,re.sub(r'0x[0-9a-fA-F]{6,}','addr',m)[:117])
if (d/'exception.txt').exists():print('STOP',(d/'exception.txt').read_text().splitlines()[-1][:162])
PY
```

### 영상 쌍 집계 36

WSL Ubuntu · SHA256 `52df2a1cacb28064bdafa8a8d99694e702a42c40d7144a6d382d5898d23a4b12`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-_8x4y52v'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='57f8c78466229d19a525ea159ce25f7fe48923cca6276895c5ff641cbf9263c4'
out=P(tempfile.mkdtemp(prefix="e850-isp-view-"))
print(out)
dll=P('/tmp/e850-isp-preview-1y2j7lso/host-nv12.so')
assert sha(dll.read_bytes())=='e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae'
(out/'e850-nv12.so').symlink_to(dll)
convert=runpy.run_path('tools/desktop/e850-preview.py')['convert_frame'](out,False)
timing=json.loads((d/'timing.json').read_bytes())
assert all(q[0]==i+1 and (not i or q[1]>timing[i-1][1] and q[2]>timing[i-1][2]) for i,q in enumerate(timing))
print('matched',len(timing),[q[1] for q in timing[:24]])
if len(timing)>1:
 dur=(timing[-1][2]-timing[0][2])/1e9
 print('span',round(dur,4),'Hz',round((len(timing)-1)/dur,2))
prev={}
for f in sorted((d/'frame').glob('*.nv12'),key=lambda f:int(f.stem)):
 nv=f.read_bytes();ba=f.with_suffix('.ba81').read_bytes()
 assert len(ba)==307200 and len(nv)==460800
 (out/(f.stem+'.ppm')).write_bytes(convert(nv))
 (out/(f.stem+'.pgm')).write_bytes(b'P5\n640 480\n255\n'+ba)
 for k,x in [('31P',ba),('Y',nv[:307200])]:
  mean=sum(x)/len(x)
  print(f.stem,k,min(x),max(x),round(mean,2),'zero',x.count(0),'bottom', [round(sum(x[i:i+38400])/38400,2) for i in range(0,len(x),38400)],'changed',sum(a!=b for a,b in zip(prev.get(k,b''),x)))
  prev[k]=x
 print('UV',[(min(c),max(c),round(sum(c)/len(c),2)) for c in [nv[307200::2],nv[307201::2]]])
PY
```

### 상태 대조와 원문 보존 36

WSL Ubuntu · SHA256 `528dd668d18605aefb3787bb4e5373b23384d6f3751516ea3ebc3a6a143ce172`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-36\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 후속 이력 회수 36

WSL Ubuntu · SHA256 `1905e86ee790397b364f5400b1d6e4f4096f99edca48391b8b335b76474e3bc2`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-36\",\"rb\").read(); assert len(r)==155916 and hashlib.sha256(r).hexdigest()==\"a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c\";f=open(\"/dev/shm/e850-history-a382e3ccc066\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-a382e3ccc066')
assert len(r)==155916 and hashlib.sha256(r).hexdigest()=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 36

WSL Ubuntu · SHA256 `f1247997033ec9d2ab257c39a8182bf2cac5603258a901b7db40ddfb1c04c7d8`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,hashlib,re,runpy,json
d=P.home()/'.local/share/e850-evidence'
def sha(v):return hashlib.sha256(v).hexdigest()
def need(x,why='check'):
 if not x:raise RuntimeError(why)
def split(raw,n,end):
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
 need(b''.join(a)==raw and len(a)==end+1-n,'rows')
 for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\n'),'continuity')
 return a
def join(pre,history):
 need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')
 need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')
 a,b=split(pre,0,2020),split(history,1325,3314)
 need(a[1325:]==b[:696],'overlap')
 rows=a[:1325]+b
 need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')
 need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')
 return rows
pre=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
rows=join(pre,hist)
def add(rows,b):
 need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')
 c=split(b,1774,3737)
 need(rows[1774:]==c[:1541],'overlap 34')
 rows=rows[:1774]+c
 need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')
 return rows
rows=add(rows,(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes())
def add35(rows,b):
 need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')
 c=split(b,2118,4070)
 need(rows[2118:]==c[:1620],'overlap 35')
 rows=rows[:2118]+c
 need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')
 return rows
rows=add35(rows,(d/'e850-isp-history-6nt9hmrz/prefix.kmsg').read_bytes())
def add36(rows,b):
 need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')
 c=split(b,2420,4401)
 need(rows[2420:]==c[:1651],'overlap 36')
 rows=rows[:2420]+c
 need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')
 return rows
rows=add36(rows,(d/'e850-isp-history-ujf4jzn3/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=4070:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### 현재 DTB의 센서별 SPI와 VC 비교

WSL Ubuntu · SHA256 `67a3240b592c44eaf95540518645fb99c48c823ef29dcb9e3587fc958d7330f5`

```bash
set -eu
p=/tmp/e850-ov-boot-fit-kbzl77ww/ov5647.dtb
test "$(sha256sum "$p"|cut -d' ' -f1)" = '30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af'
for i in /is_sensor0@14400000 /is_sensor1@14410000 /is_sensor2@14420000;do fdtget "$p" "$i" interrupt-names;fdtget -t u "$p" "$i" interrupts;done
```

### 휴면 센서와 GIC 매핑의 현물 대조

WSL Ubuntu · SHA256 `101ee408877e03980eb5ae9c8c8008eb8752fafae71ceee477cff66eecf706ff`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","for d in /sys/kernel/irq/[0-9]*;do test -r \"$d/hwirq\" || continue; v=$(cat \"$d/hwirq\");case \"$v\" in 173|174|175|176|177) i=${d##*/}; p=/proc/irq/$i;echo OBS=GIC:$i:$v:$(cat \"$d/chip_name\"):$(wc -c <\"$d/actions\"); if test -r \"$p/smp_affinity_list\";then echo OBS=MASK:$i:$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\");fi;;esac;done","n=/proc/device-tree/is_sensor1@14410000;echo OBS=DT:$(od -An -tx1 -N12 \"$n\"/interrupts |tr -d ' '):$(tr '\\000' , <\"$n\"/interrupt-names);echo OBS=IDLE:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=CORE:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status)"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 검출 경계와 복귀 경로 모의 37

WSL Ubuntu · SHA256 `326654a5ef92cca4f9ef826e1ae506ccbc3f619c2d5d089f15dff4d881b95f9e`

```bash
python3 -IB - <<'PY'
import json,types,os,hashlib,re,tempfile
from pathlib import Path as P
from unittest.mock import patch
from contextlib import ExitStack
d=P.home()/'.local/share/e850-evidence'

g={'__name__':'mock_handlers'}
raw="from pathlib import Path as P\nfrom contextlib import contextmanager,ExitStack\nimport sys,time,os,stat,hashlib,json,subprocess as sp,struct,shutil,signal,ctypes as c,re,types,traceback\nos.umask(0o077)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nsrc=P('/dev/shm/e850-nv-a243381e58a34a3a')\nbase=P('/run/e850-nv-a243381e58a34a3a')\nfw=base/'fw'\nparam=P('/sys/module/firmware_class/parameters/path')\npins={\"isp.so\":[72096,\"da588f06f73675dc521a044e49190d01e29e607280d5fc5e9300bb4cd1538a28\"],\"e850-nv12.so\":[69144,\"9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda\"],\"color.py\":[19353,\"cfc10c0ace017232ffd1e9d8f2bffa07f0039b0d9317b834d7a4b524a836a121\"],\"camera.py\":[19487,\"19a53b672e6bfca8049fd65430a132ba6e9993301d9ab14c6323970bfa176728\"],\"display.py\":[15220,\"ec4a9dd4c2233116067c4f994786f658a33e2792c1364b756ce856a82984d072\"],\"setfile_ov5647.bin\":[656956,\"d8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c\"],\"controls\":[52,\"f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2\"]}\nstock=P('/opt/e850-isp-fw-85a9df0')\nlibs={'is_lib.bin':[5581712,'86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'],'is_rta.bin':[2496320,'7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137']}\nmeta={'fimc_is':'16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5','is_cis_ov5647':'0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c'}\ndef sha(b):return hashlib.sha256(b).hexdigest()\ndef need(x,why):\n if not x:raise RuntimeError(why)\ndef read(p):return P(p).read_text().strip()\ndef cmd(*a):return sp.check_output(a,text=True,timeout=5).strip()\ndef say(*a):print('ISP_'+'_'.join(str(x) for x in a),flush=True)\ndef current():\n need(os.geteuid()==0 and os.getppid()==1 and os.uname().machine=='aarch64','privilege')\n need(sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'wrong_boot')\n need(read('/sys/class/udc/13600000.dwc3/state')=='configured','link')\n need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')\n need(shutil.disk_usage('/boot').free>256*1024**2 and shutil.disk_usage('/run').free>96*1024**2,'reserve')\n need(cmd('findmnt','-n','-o','FSTYPE','--target','/run')=='tmpfs','runtime')\n need(read('/sys/kernel/debug/exynos-thermal/emul_call')=='0','emulation')\n zs=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n need(len(zs)==3,'thermal_zones')\n for z in zs:\n  t=int(read(z/'temp'))\n  need(5000<=t<76000 and t!=10000 and read(z/'mode')=='enabled','thermal')\ndef directory(p,uid):\n st=p.lstat()\n need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==uid and stat.S_IMODE(st.st_mode)==0o700,'directory')\ndef checked(p,pin,uid=0):\n n,h=pin\n fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)\n with os.fdopen(fd,'rb') as f:\n  st=os.fstat(fd)\n  need(stat.S_ISREG(st.st_mode) and st.st_uid==uid and st.st_nlink==1 and st.st_size==n and not st.st_mode&0o077,'file_'+p.name)\n  b=f.read(n+1)\n  need(len(b)==n and sha(b)==h,'digest_'+p.name)\n  return b\ndef dest(k):return (fw if k.endswith('.bin') else base)/k\ndef stage():\n current()\n directory(src,1000)\n need({q.name for q in src.iterdir()}==set(pins),'unexpected')\n need(stock.resolve(strict=True)==stock and stock.stat().st_uid==0 and not stock.stat().st_mode&0o022,'quarantine')\n base.mkdir(0o700)\n fw.mkdir(0o700)\n for k,pin in {**pins,**libs}.items():\n  b=checked(stock/k,pin) if k in libs else checked(src/k,pin,1000)\n  with dest(k).open('xb') as f:need(f.write(b)==len(b),'write')\n  checked(dest(k),pin)\n current()\n say('READY_RAM',len(pins),len(libs))\ndef module(s):\n p=base/(s+'.py')\n b=checked(p,pins[p.name])\n m=types.ModuleType(s);m.__file__=str(p)\n exec(compile(b,str(p),'exec'),vars(m))\n return m\ndef origin():\n directory(base,0);directory(fw,0)\n need({p.name for p in fw.iterdir()}==set(libs)|{'setfile_ov5647.bin'},'firmware_inventory')\n for k,pin in {**pins,**libs}.items():checked(dest(k),pin)\n need(param.stat().st_uid==0 and stat.S_IMODE(param.stat().st_mode)==0o644 and param.read_bytes()==b'/lib/firmware\\n','path')\n for name in [*libs,'setfile_ov5647.bin']:\n  for folder in ('/data/vendor/camera','/data','/system/vendor/firmware','/lib/firmware/updates/'+os.uname().release,'/lib/firmware/updates','/lib/firmware/'+os.uname().release,'/lib/firmware'):\n   need(not any(os.path.lexists(P(folder)/(name+x)) for x in ('','.xz','.zst')),'alternate')\n n=P('/proc/device-tree/is_sensor_ov5647@36')\n for k,v in {'sensor_name':'OV5647','status':'okay','sensor_maker':'OMNIVISION','setfile_name':'setfile_ov5647.bin'}.items():\n  need((n/k).read_bytes()==v.encode()+b'\\0','dt_text')\n for k,v in {'active_height':[1944],'active_width':[2592],'bitwidth':[10],'id':[1],'modes/mode0/common':[640,480,60,0,0,1,275,2,0,5,0],'modes/mode0/vc0':[0,43,640,480,43,0,640,480],'position':[1],'sensor_id':[219]}.items():\n  need((n/k).read_bytes()==struct.pack('>'+str(len(v))+'I',*v),'dt_cell')\n need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator',i.name,re.I) for i in n.rglob('*')),'cal_override')\n return True\ndef integrity(p,h):\n p=P(p)\n need(p.resolve(strict=True)==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'owner_'+p.name)\n need(sha(p.read_bytes())==h,'hash_'+p.name)\ndef recovery():\n for p,h in {\n '/boot/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',\n '/boot/e850-r3-tmu-trial/ov5647.dtb':'30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af',\n '/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz':'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643',\n '/opt/e850-camera/e850-camera.py':'287b3bef98a6e083f7ad1772cc8c2143b07c319e6b7c209dae8271f4bd6b71b9',\n '/etc/systemd/system/e850-platform.service':'56d0826b566e998107d79180c05c9c253b8135ee31ef78fe1fa82c7f6a47c3b3',\n '/opt/e850-hdmi-init/startup.py':'8a358eac13e12d9cecc012252ce15c33cab90087c1cfb754e0db5c267d45255d',\n '/run/e850-platform-startup.kmsg':'97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'}.items():\n  integrity(p,h)\n need(read('/sys/block/mmcblk0boot1/force_ro')=='1' and read('/sys/block/mmcblk0/size')=='122142720','protected')\n with open('/dev/mmcblk0boot1','rb',buffering=0) as f:\n  need(sha(f.read(131072))=='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e','env')\n need(not os.path.lexists('/run/e850-camera-startup.kmsg'),'alternate_anchor')\ndef driver_health():\n path='/opt/e850-isp-32dcebb7-dc79716a/platform/startup.py'\n integrity(path,'c23044083492de52ce850f90d7af37a1d9bea4218c995cb3690ce5f9bab5bc8f')\n import runpy\n ops=runpy.run_path(path)\n ops['state'](False)\n return ops\ndef healthy(cam):\n current()\n need(cmd('systemctl','is-system-running')=='running','system')\n need(len(read('/proc/modules').splitlines())==77 and not read('/sys/kernel/debug/devices_deferred'),'modules')\n need(read('/sys/class/net/wlan0/carrier')=='1','wifi')\n for unit in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n  need(cmd('systemctl','is-active',unit)=='active','unit_'+unit)\n for unit in ['e850-camera@e850','e850-camera-icon@e850']:\n  need(cmd('systemctl','show',unit,'-p','ActiveState','--value')=='inactive','unit_'+unit)\n need(not os.path.lexists('/run/e850-camera/latest'),'RAW')\n need(cam.value(cam.CORE/'power/runtime_usage')=='0','core_use')\n cam.idle()\nfault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|unhandled exception',re.I)\ndef attach(cam,stack,ops,work):\n fd=cam.descriptor(stack,'/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)\n os.lseek(fd,0,0)\n log=stack.enter_context((work/'camera.kmsg').open('xb',buffering=0))\n class Watch(cam.Monitor):\n  def inspect(self,record,collect):\n   if getattr(self,'armed',False):\n    need(log.write(record)==len(record),'log')\n   super().inspect(record,collect)\n   if self.last>2020:\n    msg=record.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace')\n    need(not (ops['FAULT'].search(msg) and not ops['BENIGN'].search(msg)),'kernel_'+str(self.last))\n    need(not fault.search(msg),'fault_'+str(self.last))\n mon=Watch(fd)\n mon.attach()\n need(mon.last>=2020,'short_kmsg')\n mon.armed=True\n return mon\ndef setup():\n current();origin();recovery()\n cam=module('camera')\n need(set(cam.NOTES)==set(meta) and not cam.compatible(),'profile')\n cam.NOTES=meta.copy()\n need(cam.compatible(),'profile_notes')\n for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,cam.stop)\n healthy(cam)\n ops=driver_health()\n co=module('color')\n display=module('display')\n lib=c.CDLL(str(base/'isp.so'))\n for sym in ('e850_new_setfile_preview','e850_configure','e850_collect_one','e850_free_preview'):getattr(lib,sym)\n controls=checked(base/'controls',pins['controls'])\n need(c.sizeof(co.Color)==52 and len(controls)==52,'abi')\n color=co.Color.from_buffer_copy(controls)\n co._check_controls(1,color)\n render=display.convert_frame(base,False)\n for n,suffix in co._NODES:\n  q=P('/dev/video'+str(n))\n  co._device(q,P('/sys/class/video4linux')/q.name,'exynos-is-'+suffix)\n co._device(P('/dev/dma_heap')/co._HEAP,P('/sys/class/dma_heap')/co._HEAP)\n return cam,ops,co,lib,color,render\ndef why(e):\n frames='.'.join(str(f.lineno) for f in traceback.extract_tb(e.__traceback__))[-55:]\n msg=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[\\w.-]{1,76}',str(e)) else '-'\n say('STOP',type(e).__name__,getattr(e,'errno',0),frames,msg)\ndef verify():\n cam,ops,co,lib,color,render=setup()\n with ExitStack() as stack:\n  acquired=stack.enter_context(cam.camera_owner())\n  need(acquired,'owner')\n  healthy(cam)\n  import tempfile\n  work=P(tempfile.mkdtemp(dir=base,prefix='guard-'))\n  mon=attach(cam,stack,ops,work)\n  say('PREPARED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\nif __name__=='__main__':\n try:\n  stage()\n  verify()\n except Exception as e:\n  why(e)\n  if base.is_dir() and base.stat().st_uid==0:\n   with (base/'prepare-error').open('x') as f:traceback.print_exc(file=f)".encode()
assert hashlib.sha256(raw).hexdigest()=='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b'
g.update(raw=raw,spref=P('verified_prepare'))
from unittest.mock import patch
import types
def read_script(p):
 assert p==P('/run/e850-nvram-ca2f2231c0a6/check.py')
 return raw
with patch.object(P,'resolve',lambda p,**kw:p),patch.object(P,'stat',lambda p:types.SimpleNamespace(st_uid=0,st_mode=0o600)),patch.object(P,'read_bytes',read_script):
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72360,\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\"],\"color.py\":[22543,\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\"]}\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\ncandidate=base/'stream-70ec10b1df35662b'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=4401,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=4401,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (1,4,12):samples[req]=(nv,ba)\n   return True\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(5,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_5_7')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'irq-csi'\n work.mkdir(0o700)\n comps=setup()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'csi_requested').exists(),'already_requested')\n with (candidate/'csi_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   attempt(comps,work)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
outer=g
g=g['_g']
assert g['dest']('isp.so')==g['candidate']/'isp.so' and g['dest']('color.py')==g['candidate']/'color.py'
assert g['dest']('camera.py')==g['base']/'camera.py'
cam=g['types'].ModuleType('camera')
p=P('tools/desktop/e850-camera.py')
cam.__file__=str(p)
assert g['sha'](p.read_bytes())==g['pins']['camera.py'][1]
exec(compile(p.read_bytes(),str(p),'exec'),vars(cam))
cam.thermal=lambda:52000
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
ops={'FAULT':re.compile(plan['fault'],re.I),'BENIGN':re.compile(plan['benign'])}
start=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
assert g['sha'](start)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5'
prev=(d/'e850-isp-observation-4hcsm008/tail.kmsg').read_bytes()
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
msgs=[b'good',b'OV5647 preview CSI drained FS=FE=5',b'OV5647 preview standby select failed (-5)',b'OV5647 preview drain failed (-110)',b'CSIS CRC error',b'itmon timeout',b'gap',b'no-overlap']+[split(prev)[n-2719].split(b';',1)[1].strip() for n in (3114,3126,3130,3145)]
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
msgs+=[split(hist)[n-1325].split(b';',1)[1].strip() for n in (2953,2955,2973,2976,3202,3220)]
hist2=(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes()
msgs+=[split(hist2)[n-1774].split(b';',1)[1].strip() for n in (3593,3596,3597,3645)]
hist3=(d/'e850-isp-history-6nt9hmrz/prefix.kmsg').read_bytes()
msgs+=[split(hist3)[n-2118].split(b';',1)[1].strip() for n in (3954,3993,4011)]
hist4=(d/'e850-isp-history-ujf4jzn3/prefix.kmsg').read_bytes()
msgs+=[split(hist4)[n-2420].split(b';',1)[1].strip() for n in [4279,4324]]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist4)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'4403' if msg==b'gap' else b'4402')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   if str(path)=='/run/e850-isp-archive-34':return hist2+(b'!' if msg==b'corrupt2' else b'')
   if str(path)=='/run/e850-isp-archive-35':return hist3+(b'!' if msg==b'corrupt3' else b'')
   if str(path)=='/run/e850-isp-archive-36':return hist4+(b'!' if msg==b'corrupt4' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==4402
   except RuntimeError as e:assert i>=2;print(i,str(e)[:28])
   else:assert i<2
import os
for i,aff in enumerate([[set(range(8)),set(range(5,8))],[{0}],[set(range(8)),{1}]]):
 with patch.object(os,'sched_getaffinity',side_effect=aff),patch.object(os,'sched_setaffinity') as ss:
  try:outer['placement']()
  except RuntimeError as e:assert i and str(e) in ('affinity','affinity_read')
  else:assert i==0
  if i!=1:ss.assert_called_once_with(0,set(range(5,8)))
  else:ss.assert_not_called()
print('LIVE_GUARD',len(msgs),'AFFINITY',3)
import os
for scenario in ['ok','application','mismatch','wrong_name','missing','cpu','busy','wrong_hint','bad_mask','offline','drift','restore_failure','identity','owner','noaction','wrongdt','csimask']:
 writes=[]
 modes={i:'0-7' for i in (131,133,135,139)}
 nums={131:'3a1-0-0',133:'itp0-0-0',135:'mcs0-0'}
 def fake_read(p):
  if isinstance(p,P) and str(p).startswith('/sys/kernel/irq/139/'):
   if p.name=='actions':return 'OTHER' if scenario=='owner' else ('CSI' if occupied and scenario!='noaction' else '')
   if p.name=='hwirq':return '175' if scenario=='identity' else '174'
   if p.name=='chip_name':return 'GIC-0'
   raise AssertionError(p)
  if p=='/sys/devices/system/cpu/online':return '0-6' if scenario=='offline' else '0-7'
  if p=='/proc/interrupts':
   rows=[]
   for i,n in nums.items():
    if scenario=='missing' and i==131:continue
    values=[i,0,0,0,0,0,0,0]
    if modes[i]!='0-7':values[int(modes[i]) if scenario!='cpu' else 7]+=2
    if scenario=='wrong_name' and i==135:n='mcs1-0'
    rows.append(str(i)+': '+ ' '.join(map(str,values))+' GICv3 151 Level '+n)
   return '\n'.join(rows)
  i=int(p.parent.name)
  if p.name=='affinity_hint':return '01' if scenario=='wrong_hint' else '00'
  if p.name=='effective_affinity_list':
   if scenario=='csimask' and i==139 and modes[i]=='4':return '0'
   if scenario=='mismatch' and i==133 and modes[i]=='2':return '0'
   return modes[i].split('-')[0]
  assert p.name=='smp_affinity_list'
  return '6' if scenario=='bad_mask' else modes[i]
 def getfd(path,flags):
  assert str(path).endswith('/smp_affinity_list')
  return int(path.parent.name)
 def fakewrite(i,b):
  v=b.decode().strip()
  assert v=='0-7' or int(v)=={131:1,133:2,135:3,139:4}[i]
  writes.append((i,v))
  if scenario=='restore_failure' and i==133 and v=='0-7':raise OSError(5,'mock')
  modes[i]=v
  return len(b)
 occupied=False
 def dt(p):
  if p.name=='interrupts':return outer['struct'].pack('>III',0,143 if scenario=='wrongdt' else 142,4)
  assert p.name=='interrupt-names'
  return b'csi\0mode0_VC0\0'
 with patch.object(P,'read_bytes',dt),patch.dict(outer,read=fake_read,cmd=lambda *a:'active' if scenario=='busy' else 'inactive',healthy=lambda c:None),patch.object(P,'resolve',lambda me,strict:me),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0)),patch.object(os,'open',getfd),patch.object(os,'write',fakewrite),patch.object(os,'close',lambda fd:None):
  try:
   with outer['split_irq'](None):
    assert modes=={131:'1',133:'2',135:'3',139:'4'}
    occupied=True
    try:outer['csi_state'](True)
    finally:occupied=False
    if scenario=='application':raise RuntimeError('execution')
    if scenario=='drift':modes[131]='3'
  except RuntimeError as e:assert str(e)=={'application':'execution','mismatch':'irq_effective_133','wrong_name':'irq_name','missing':'irqs','cpu':'irq_moved','busy':'balance','wrong_hint':'irq_hint','bad_mask':'irq_mask_131','offline':'cpu','drift':'irq_mask_131','restore_failure':'irq_restore','owner':'csi_action','identity':'csi_irq','wrongdt':'csi_dt','noaction':'csi_action','csimask':'irq_effective_139'}[scenario],str(e)
  else:assert scenario=='ok'
 assert all(m=='0-7' or (scenario=='restore_failure' and i==133) for i,m in modes.items())
 if scenario in ['wrong_name','missing','busy','wrong_hint','bad_mask','offline','identity','owner','wrongdt']:assert not writes
 elif scenario=='mismatch':assert writes[-2:]==[(133,'0-7'),(131,'0-7')]
 else:assert writes[-4:]==[(139,'0-7'),(135,'0-7'),(133,'0-7'),(131,'0-7')]
print('IRQ_OK',17)
PY
```

### 촬영 전에 CSI까지 별도 코어로 배치하고 첫 반환 및 종료 시 확인

WSL Ubuntu · SHA256 `fbf77398f81eae88a5eed7e57e0d828b33a0bee3c70a87cc11ce14d3be9b9684`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+75\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72360,\\\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\\\"],\\\"color.py\\\":[22543,\\\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\\\"]}\\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\\ncandidate=base/'stream-70ec10b1df35662b'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n def add36(rows,b):\\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\\n  c=split(b,2420,4401)\\n  need(rows[2420:]==c[:1651],'overlap 36')\\n  rows=rows[:2420]+c\\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\\n  return rows\\n prev=P('/run/e850-isp-archive-36')\\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\\n rows=add36(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.drain(False,rows)\\n need(mon.last>=4401,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x,y=c.string_at(s,144),c.string_at(t,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work):\\n cam,ops,co,lib,color,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=4401,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   if req==1:csi_state(True)\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (1,4,12):samples[req]=(nv,ba)\\n   return True\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,12,time.monotonic_ns()+8_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==12 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\\n directory(base,0)\\n directory(candidate,0)\\n for key,pin in updates.items():checked(dest(key),pin)\\n current()\\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\\ndef csi_state(active):\\n n=P('/proc/device-tree/is_sensor1@14410000')\\n need((n/'interrupt-names').read_bytes().split(b'\\\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\\n d=P('/sys/kernel/irq/139')\\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\\n if active:\\n  verify_irq(139,'4')\\n  say('CSI_ON_CPU4')\\ndef getirq():\\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\\n irq={}\\n for row in read('/proc/interrupts').splitlines():\\n  a=row.split()\\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\\n   i=int(a[0][:-1])\\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\\n   irq[i]=list(map(int,a[1:9]))\\n need(irq.keys()==routes.keys(),'irqs')\\n return irq\\ndef verify_irq(i,mode):\\n p=P('/proc/irq')/str(i)\\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\\ndef change_irq(i,mode):\\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\\n b=(mode+'\\\\n').encode('ascii')\\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\\n try:need(os.write(fd,b)==len(b),'irq_write')\\n finally:os.close(fd)\\n verify_irq(i,mode)\\n@contextmanager\\ndef split_irq(cam):\\n healthy(cam)\\n before=getirq()\\n csi_state(False)\\n for i in [*routes,139]:verify_irq(i,'0-7')\\n changed=[]\\n try:\\n  for i,(_,cpu) in routes.items():\\n   changed.append(i)\\n   change_irq(i,str(cpu))\\n  changed.append(139)\\n  change_irq(139,'4')\\n  say('IRQ_PREPARED')\\n  try:\\n   yield\\n  finally:\\n   after=getirq()\\n   csi_state(False)\\n   verify_irq(139,'4')\\n   for i,(_,cpu) in routes.items():\\n    delta=[a-b for a,b in zip(after[i],before[i])]\\n    say('IRQ',i,*delta)\\n    verify_irq(i,str(cpu))\\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\\n finally:\\n  errors=[]\\n  for i in reversed(changed):\\n   try:change_irq(i,'0-7')\\n   except BaseException as e:\\n    why(e)\\n    errors.append(i)\\n  need(not errors,'irq_restore')\\n  say('IRQ_RESTORED',len(changed))\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(5,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_5_7')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'irq-csi'\\n work.mkdir(0o700)\\n comps=setup()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'csi_requested').exists(),'already_requested')\\n with (candidate/'csi_requested').open('x') as f:f.write(nonce)\\n with split_irq(cam):\\n  capture(comps,work,cam,console,nonce)\\ndef capture(comps,work,cam,console,nonce):\\n pid=os.fork()\\n if not pid:\\n  try:\\n   attempt(comps,work)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<11,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
compile(body,'receive','exec')
assert "os.write(fd" not in body and "ns['uart']()" in body
assert ' once {boot} {token}' in job and job.count('systemd-run')==1
assert 'exec' not in job.split('extra.append(f')[-1].split('extra.extend')[0]
sp.run(['bash','-n'],input=job,text=True,check=True)
if sys.argv[1]=='dry':
 print('RX_BINDING_OK',len(body),len(job));sys.exit()
assert sys.argv[1]=='live'
cmd=['wsl.exe','--distribution','Ubuntu-24.04','--user','root','--exec','/usr/bin/env','HOME='+str(P.home()),'/usr/bin/python3','-I','-',str(os.getuid()),str(os.getgid())]
proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
proc.stdin.write(body);proc.stdin.close()
sent=False
for line in proc.stdout:
 print(line.strip(),flush=True)
 match=re.fullmatch(r'RX_READY (e850-isp-ftdi-[-_a-z0-9]+[.]log)',line.strip())
 if match:
  assert not sent and proc.poll() is None
  path=P.home()/'.local/share/e850-evidence'/match[1]
  assert path.is_file() and path.stat().st_uid==os.getuid() and path.resolve()==path
  sent=True
  result=sp.run(['bash','-c',job],timeout=100)
  print('COM12',result.returncode,flush=True)
  if result.returncode==0:path.with_suffix('.done').touch(exist_ok=False)
rc=proc.wait()
assert sent and rc==0 and result.returncode==0
OUTER
```

### 15:32 KST 결과

f326581에서 3AA1·ISP·MCS0 IRQ 분산과 복구 성공, 2/12쌍 뒤 CSIS1 중첩 발생. 다음은 센서 기동 전 비활성 CSI만 추가 분리하고 첫 반환 시 실제 등록과 배치를 확인한다. IRQ131→1 28회, 133→2 7회, 135→3 6회, 종료 후 0-7/0 원복. F1·4 일치, F7 처리 중 #4279 CSIS1 시작·종료 중첩, #4324 큐 잔류. 3AA 9/9, ISP와 MCS 각 7/7, 센서 CSI 9/9, 최고 52°C, suspended/0, 저장 오류 0. 동시에 읽힌 양쪽 플래그는 is-device-csi_v4.c:1390에서 지연으로 취급한다. 실제 원인 확정 전이며 3AA·MCS 분리만으로 해소되지 않았다. 보존 증거 e850-platform-obs-2a6e41fb68c9.json 7727b716a6954db9895d5be7c26906e53ad8d165d59743e9ec37f7be98cf4a27, e850-isp-ftdi-3jzjq97l.log 1263 0c1c627af3613be962b8f050aada59b3c202f3919f21c83bd708d66152592f5d, e850-isp-observation-_8x4y52v/capture.tar 829440 57f8c78466229d19a525ea159ce25f7fe48923cca6276895c5ff641cbf9263c4, e850-platform-obs-29d299cc65b3.json 074dc86d03f4a61a817230f2a4ea010829674015b3c8160b24cba1bc3a9f37d7, e850-platform-obs-d7dc872b27e1.json 2da3e604fafcaa1a6defddf8bbdee32d5a581fb299441f6d0e19cb13f02e0bfe, e850-isp-history-ujf4jzn3/prefix.kmsg 2420 4401 155916 a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c, 결합 SHA256 3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4. DTB 30f86673과 현재 노드의 is_sensor1 첫 IRQ는 csi, SPI 142, GIC 하드웨어 번호 174다. is-device-csi_v4.c:2782는 이름으로 획득하고 stream에서 요청하며 해제한다. e850-platform-obs-343d80967bb3.json 1c704c7bd21f2797995adc8f22e16e7baf428d46d5eb00f2be96db011ea36b32로 이번 부팅에서만 Linux IRQ139, GIC-0, 비활성, 0-7/0/00을 확인했다. kernel/irq/manage.c의 irq_setup_affinity는 사용자 마스크가 온라인 CPU를 포함하면 유지한다. CSI에 CPU4, 촬영 측 CPU5~7을 사용하고 기동·첫 프레임·해제 상태와 역순 복구를 확인한다. WSL 이력 31건, 배치 3건, IRQ 17건 및 COM12 29개 최대 912자·FTDI 모의 통과. 제어기 5e26bac3462bb5649f374e859c35fe0c9d49f8f1f1012b2fba493e012eb5c701 미실행.

### 개인 결과 회수 37

WSL Ubuntu · SHA256 `d8c9bacd966c27a7224208feb112cb71f53f09c32691b24efddcac608b5f72d3`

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

import re,tarfile,io
token,extent,expected='c17cd8139970',2365440,'b7b99f175ff8cc0c4979c9707d8c2fb2015586ba1dc3ee147f240a43b20a5953'
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[a-f0-9]{12}',token) and re.fullmatch('[a-f0-9]{64}',expected)
path='/dev/shm/e850-private-'+token+'/capture.tar'
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; test "$(stat -c %a.%u.%h.%s '+path+')" = 600.1000.1.'+str(extent)+';test "$(sha256sum '+path+'|cut -c1-64)" = '+expected+'; cat '+path
s.run(['sh','-n','-c',cmd],check=True)
data=ssh(cmd)
assert len(data)==extent<=16777216 and hashlib.sha256(data).hexdigest()==expected
p=P(tempfile.mkdtemp(dir=P.home()/'.local/share/e850-evidence',prefix='e850-isp-observation-'))
(p/'capture.tar').write_bytes(data)
assert (p/'capture.tar').read_bytes()==data
print('EVIDENCE',p.name,len(data),expected)
allowed={'timing.json','frame/1.nv12','frame/1.ba81','frame/4.nv12','frame/4.ba81','frame/12.nv12','frame/12.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
 members=archive.getmembers()
 assert set(a.name for a in members)<=allowed and len({a.name for a in members})==len(members)
 for a in members:
  assert a.isfile() and 0<=a.size<=8388608
  b=archive.extractfile(a).read()
  assert len(b)==a.size
  f=p/a.name
  if f.parent!=p:f.parent.mkdir(mode=0o700,exist_ok=True)
  with f.open('xb') as of:of.write(b)
  print(a.name,a.size,hashlib.sha256(b).hexdigest())
  if a.name.endswith('.json') and a.name!='timing.json':print(json.loads(b))
PY
```

### 커널과 종료 기록 판독 37

WSL Ubuntu · SHA256 `f973b3cb672aa5f84ff9fb9e777b343d39cda9a7079a2cbceefc09206bbe27b8`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-cbbubesq'
def sha(x):return hashlib.sha256(x).hexdigest()
def rows(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
t=(d/'tail.kmsg').read_bytes()
a=(d/'camera.kmsg').read_bytes()
tail=rows(t)
assert b''.join(tail)==t and b''.join(tail[1:]).startswith(a)
first=int(tail[0].split(b',')[1])
print('KMSG',first,first+len(tail)-1,len(tail),'trailing',len(tail)-len(rows(a))-1)
base=None
for n,r in enumerate(tail,first):
 seq,tm=map(int,r.split(b',')[1:3])
 assert n==seq
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace').replace('[@][0]','')
 if 'stream on' in m:base=tm
 if re.search(r'OV5647 preview|stream (?:on|off)|Stream (?:On|Off)|(?:3XP|M0P)\]\[F\d+\] DONE|fs\(\d+\), cl|error|fail|CorruptedIntr|RgbGamma|warning|timeout|invalid |NDONE|\[BUG\]|\[ERR\]|sensor mode|apply_setfile|([A-Z]+:-E)|IOMMU.*fault|\[OV5647\]',m,re.I):
  print(seq,(tm-base)//100 if base else 0,re.sub(r'0x[0-9a-fA-F]{6,}','addr',m)[:117])
if (d/'exception.txt').exists():print('STOP',(d/'exception.txt').read_text().splitlines()[-1][:162])
PY
```

### 영상 쌍 집계 37

WSL Ubuntu · SHA256 `8e4dc6df007f19b62b13a001b32763fa57e45287ad4231a66cf64b8eef0fd703`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-cbbubesq'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='b7b99f175ff8cc0c4979c9707d8c2fb2015586ba1dc3ee147f240a43b20a5953'
out=P(tempfile.mkdtemp(prefix="e850-isp-view-"))
print(out)
dll=P('/tmp/e850-isp-preview-1y2j7lso/host-nv12.so')
assert sha(dll.read_bytes())=='e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae'
(out/'e850-nv12.so').symlink_to(dll)
convert=runpy.run_path('tools/desktop/e850-preview.py')['convert_frame'](out,False)
timing=json.loads((d/'timing.json').read_bytes())
assert all(q[0]==i+1 and (not i or q[1]>timing[i-1][1] and q[2]>timing[i-1][2]) for i,q in enumerate(timing))
print('matched',len(timing),[q[1] for q in timing[:24]])
if len(timing)>1:
 dur=(timing[-1][2]-timing[0][2])/1e9
 print('span',round(dur,4),'Hz',round((len(timing)-1)/dur,2))
prev={}
for f in sorted((d/'frame').glob('*.nv12'),key=lambda f:int(f.stem)):
 nv=f.read_bytes();ba=f.with_suffix('.ba81').read_bytes()
 assert len(ba)==307200 and len(nv)==460800
 (out/(f.stem+'.ppm')).write_bytes(convert(nv))
 (out/(f.stem+'.pgm')).write_bytes(b'P5\n640 480\n255\n'+ba)
 for k,x in [('31P',ba),('Y',nv[:307200])]:
  mean=sum(x)/len(x)
  print(f.stem,k,min(x),max(x),round(mean,2),'zero',x.count(0),'bottom', [round(sum(x[i:i+38400])/38400,2) for i in range(0,len(x),38400)],'changed',sum(a!=b for a,b in zip(prev.get(k,b''),x)))
  prev[k]=x
 print('UV',[(min(c),max(c),round(sum(c)/len(c),2)) for c in [nv[307200::2],nv[307201::2]]])
PY
```

### 상태 대조와 원문 보존 37

WSL Ubuntu · SHA256 `d649de9925b2195a1a153afa52c3bacc50d110cbea4d071530d896e9098eac5f`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-37\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)","p=/proc/irq/139;echo OBS=CSI:$(cat /sys/kernel/irq/139/hwirq):$(wc -c </sys/kernel/irq/139/actions):$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\")"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
```

### 후속 이력 회수 37

WSL Ubuntu · SHA256 `31c2780f1bd99d83f763a803936defa4e75e38875c72325c55cacf45d7bb0706`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-37\",\"rb\").read(); assert len(r)==155230 and hashlib.sha256(r).hexdigest()==\"a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84\";f=open(\"/dev/shm/e850-history-a04ebd9c3a92\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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
if sys.argv[2]=='dry':sys.exit()
labels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'
rc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)
res=preflight.parse(rc,stdout,count)
res['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]
res['rc']=rc
p=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')
with p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)
print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print(rc,res['steps'],*res['details'],sep='\n')
if rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)
PY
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-a04ebd9c3a92')
assert len(r)==155230 and hashlib.sha256(r).hexdigest()=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 37

WSL Ubuntu · SHA256 `8debecbde38e09a43e9b771e999412baf56f2c7a5ced5cb3be422055f98327fb`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import os,hashlib,re,runpy,json
d=P.home()/'.local/share/e850-evidence'
def sha(v):return hashlib.sha256(v).hexdigest()
def need(x,why='check'):
 if not x:raise RuntimeError(why)
def split(raw,n,end):
 a=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
 need(b''.join(a)==raw and len(a)==end+1-n,'rows')
 for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\n'),'continuity')
 return a
def join(pre,history):
 need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')
 need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')
 a,b=split(pre,0,2020),split(history,1325,3314)
 need(a[1325:]==b[:696],'overlap')
 rows=a[:1325]+b
 need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')
 need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')
 return rows
pre=(d/'e850-isp-pair-start-p9z4gei6').read_bytes()
hist=(d/'e850-isp-history-qwk86kzf/prefix.kmsg').read_bytes()
rows=join(pre,hist)
def add(rows,b):
 need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')
 c=split(b,1774,3737)
 need(rows[1774:]==c[:1541],'overlap 34')
 rows=rows[:1774]+c
 need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')
 return rows
rows=add(rows,(d/'e850-isp-history-79yk2se9/prefix.kmsg').read_bytes())
def add35(rows,b):
 need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')
 c=split(b,2118,4070)
 need(rows[2118:]==c[:1620],'overlap 35')
 rows=rows[:2118]+c
 need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')
 return rows
rows=add35(rows,(d/'e850-isp-history-6nt9hmrz/prefix.kmsg').read_bytes())
def add36(rows,b):
 need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')
 c=split(b,2420,4401)
 need(rows[2420:]==c[:1651],'overlap 36')
 rows=rows[:2420]+c
 need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')
 return rows
rows=add36(rows,(d/'e850-isp-history-ujf4jzn3/prefix.kmsg').read_bytes())
def add37(rows,b):
 need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')
 c=split(b,2787,4793)
 need(rows[2787:]==c[:1615],'overlap 37')
 rows=rows[:2787]+c
 need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')
 return rows
rows=add37(rows,(d/'e850-isp-history-16on7j5_/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=4401:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### 일반 사용자 Xfce의 해상도와 설치 파일 대조

WSL Ubuntu · SHA256 `bf32baaf07566f790bedba0e2c5ca15ccab032e276eb6b686c5d8140bed969b6`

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
cmd="""set -eu
test "$(id -u)" = 1000 && test "$(tr -d '\\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -d' ' -f1)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d
echo USER $(id -u) $(id -g)
export DISPLAY=:90 XDG_RUNTIME_DIR=/run/e850-desktop-e850
export HOME="$XDG_RUNTIME_DIR/workspace" XAUTHORITY="$XDG_RUNTIME_DIR/Xauthority"
systemctl is-active e850-xfce@e850 e850-desktop@e850
for f in /opt/e850-isp /run/e850-isp /opt/e850-isp/e850-preview.py /opt/e850-isp/e850-nv12.so "$HOME/Desktop/OV5647-ISP.desktop" /opt/e850-camera/e850-preview.py /usr/bin/xwd /usr/bin/xwininfo /usr/bin/xdpyinfo /usr/bin/import /usr/bin/python3 /usr/bin/gio;do if test -e "$f";then stat -c '%n %F %a %u %g' "$f"; if test -f "$f" && ! test -L "$f" && ! test "${f#/usr/}" != "$f";then sha256sum "$f";fi;fi;done
python3 -IB -c 'import tkinter as tk,ctypes.util; r=tk.Tk(); r.withdraw();print("DISPLAY",r.winfo_screenwidth(),r.winfo_screenheight(),r.winfo_screendepth(),ctypes.util.find_library("X11")); r.destroy()'
"""
print(ssh(cmd).decode('ascii').strip())
PY
```

### 15:35 KST 결과

3ef8aab 하드웨어 ISP 12/12쌍 수신·종료 통과. F1→35 0.547422초, 20.09 fps, 53°C. 분홍 기운 있음. 다음은 별도 Xfce ISP 창을 임시 RAM에서 열어 지속 수신·표시·종료를 실측한다. CSI action과 실효 CPU4, 3AA1/ISP/MCS0 각 CPU1/2/3의 증분 112/28/24 확인. 12개 요청으로 F1,4,7,10,14,17,20,23,26,29,32,35 수신. 노출 기동 중 첫 Y 평균 6.30, F10 142.10, F35 146.76. NV12 SHA256 F1 5ba49e6184cdd0c06230ad19879a2a02642c9112f2c05afa6f98600e16eef62a, F10 c7f0574f6766644cbcedf27e940337daaf30c57ddf09c7aa0f053c119c00eaa6, F35 caed5b6008cba62770d00dba9396aff7509329e010cf72cd39795cfd9c6c2b05. CSI 및 3AA 37/37, ISP와 MCS 각 35/35. 내부 프레임 건너뜀에 따른 shot mismatch 원문 보존, 신규 검출 결함 0. 네 IRQ 모두 원본 마스크·실효 복귀, 사용량 0, DVFS 1, CAM 690000→650000, 저장 오류 0. Xfce :90 800×600 24비트, libX11.so.6과 Tk 존재. /opt/e850-isp 및 별도 ISP 아이콘 미설치. 기본 /opt/e850-camera/e850-preview.py 181e37c1 유지. 개인 WSL e850-platform-obs-c17cd8139970.json 563a246af382e6144dab758afbfa30c422136af149cf38b34fb97279125e6568, e850-isp-ftdi-71w4mv5y.log 1876 1aaef4542a330a229f99f80c3d019852b5e08a2b6885d4b686c271bba92b6e77, e850-isp-observation-cbbubesq/capture.tar 2365440 b7b99f175ff8cc0c4979c9707d8c2fb2015586ba1dc3ee147f240a43b20a5953, e850-platform-obs-ad8dae72bf00.json f18bbe60e04edfaa694e910efdb23bf1fb50587d90dad8d4b332dbd3033331c3, e850-platform-obs-2c8994de10b6.json de071ca96ede04f44d0591fb19000c7c054688aa25b9875315ca1d9066325b93, e850-isp-history-16on7j5_/prefix.kmsg 2787 4793 155230 a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84, 결합 SHA256 b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063.

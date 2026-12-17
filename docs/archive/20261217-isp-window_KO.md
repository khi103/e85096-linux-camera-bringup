
# OV5647 ISP의 실제 Xfce 창 시험

[연속 12쌍 수신까지의 이력](20261217-isp-stream_KO.md)에서 이어진다. 이 문서의 WSL 명령은 해당 부팅 및 입력 해시가 고정된 실험 기록이다. 새 보드의 설치 지침은 [처음부터 재현하기](../START_HERE_KO.md)에 구분한다. 관측에 쓰는 Tk·X11 코드와 일회용 제어기는 설치 앱의 의존성에 포함하지 않는다.

### 누적 원문 연결과 IRQ 오류 복구

WSL Ubuntu · SHA256 `0dd7c5b408b4f8e6541c808bced16b461bb73d0906917f109f3d66987a3b69a0`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72360,\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\"],\"color.py\":[22543,\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\"]}\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\ncandidate=base/'stream-70ec10b1df35662b'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=4793,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=4793,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,96):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(5,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_5_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  b=pixels(panel)\\n  assert panel.image.proof==b\\n  samples[n]=b\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n directory(guiincoming,1000)\n need(set(p.name for p in guiincoming.iterdir())==set(viewfiles),'incoming_display')\n viewroot.mkdir(0o700)\n os.chown(viewroot,0,1000)\n viewroot.chmod(0o750)\n app.mkdir(0o750)\n os.chown(app,0,1000)\n app.chmod(0o750)\n parts={k:checked(guiincoming/k,pin,1000) for k,pin in viewfiles.items()}\n parts['e850-nv12.so']=checked(base/'e850-nv12.so',pins['e850-nv12.so'])\n parts['observe.py']=observer.encode()\n for k,b in parts.items():\n  if k.endswith('.py'):compile(b,k,'exec')\n  p=app/k\n  with p.open('xb') as f:need(f.write(b)==len(b),'display_copy')\n  os.chown(p,0,1000)\n  p.chmod(0o640)\n  integrity(p,sha(b))\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'display'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
hist5=(d/'e850-isp-history-16on7j5_/prefix.kmsg').read_bytes()
msgs+=[split(hist5)[n-2787].split(b';',1)[1].strip() for n in []]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4',b'corrupt5']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist5)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'4795' if msg==b'gap' else b'4794')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   if str(path)=='/run/e850-isp-archive-34':return hist2+(b'!' if msg==b'corrupt2' else b'')
   if str(path)=='/run/e850-isp-archive-35':return hist3+(b'!' if msg==b'corrupt3' else b'')
   if str(path)=='/run/e850-isp-archive-36':return hist4+(b'!' if msg==b'corrupt4' else b'')
   if str(path)=='/run/e850-isp-archive-37':return hist5+(b'!' if msg==b'corrupt5' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==4794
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

### 96장 모의 DMA와 실제 로컬 소켓 결합

WSL Ubuntu · SHA256 `d0398dd37549f98730aa154bbe8f702a076af659001531e52499389b5ad72e88`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72360,\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\"],\"color.py\":[22543,\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\"]}\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\ncandidate=base/'stream-70ec10b1df35662b'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=4793,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x,y=c.string_at(s,144),c.string_at(t,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=4793,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,96):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(5,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_5_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  b=pixels(panel)\\n  assert panel.image.proof==b\\n  samples[n]=b\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n directory(guiincoming,1000)\n need(set(p.name for p in guiincoming.iterdir())==set(viewfiles),'incoming_display')\n viewroot.mkdir(0o700)\n os.chown(viewroot,0,1000)\n viewroot.chmod(0o750)\n app.mkdir(0o750)\n os.chown(app,0,1000)\n app.chmod(0o750)\n parts={k:checked(guiincoming/k,pin,1000) for k,pin in viewfiles.items()}\n parts['e850-nv12.so']=checked(base/'e850-nv12.so',pins['e850-nv12.so'])\n parts['observe.py']=observer.encode()\n for k,b in parts.items():\n  if k.endswith('.py'):compile(b,k,'exec')\n  p=app/k\n  with p.open('xb') as f:need(f.write(b)==len(b),'display_copy')\n  os.chown(p,0,1000)\n  p.chmod(0o640)\n  integrity(p,sha(b))\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'display'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
g.update(csi_state=lambda active:None,tail=lambda *a:None,healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for index,kind in enumerate(['normal','heat','gap','qerrisp','gate']):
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
  mon=cam.Monitor(rd);mon.last=4793
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   import socket,threading
   wire=module('e850_isp_stream')
   received=[]
   def reader():
    data=bytearray()
    while part:=client.recv(8192):
     data.extend(part)
     if len(data)>=wire.SIZE:
      received.append((data[0],len(data[:wire.SIZE])))
      del data[:wire.SIZE]
    assert not data
   srv,client=socket.socketpair()
   with srv,client:
    thread=threading.Thread(target=reader)
    thread.start()
    try:
     with wire.Output(srv) as sink:
      g['attempt']((cam,{},m,lib,color,render),q,sink)
    finally:
     srv.shutdown(socket.SHUT_WR)
     thread.join(2)
     assert not thread.is_alive()
   assert len(received)==sink.sent and 0<sink.sent<=93 and received[-1]==(95,wire.SIZE)
   assert sorted(set(received))==received and received[0][0]>=3
   print('SENT',sink.sent)
  except (OSError,RuntimeError,ValueError) as e:
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(96)]
   assert lib.waited()>=384 and lib.deferred()==192 and lib.checked()==1 and lib.frames()==96 and lib.state()==1
   for r in [4,96]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(96-1)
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

### 로컬 접근 통제와 실제 F35 변환의 모의 화면

WSL Ubuntu · SHA256 `c0a20bdca47a91bcee949167846895f5c0f850b03581d1ed7595b3ec2cbb8b7d`

```bash
python3 -IB - <<'PY'
import os,sys,socket,threading,types,tempfile,time,runpy,hashlib,contextlib
from pathlib import Path as P
from unittest.mock import patch
parts={"e850_isp_stream.py":[3864,"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2"],"e850-preview.py":[16788,"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015"]}
src=P('tools/desktop')
for n,(size,h) in parts.items():
 b=(src/n).read_bytes()
 assert (len(b),hashlib.sha256(b).hexdigest())==(size,h)
mod=runpy.run_path(str(src/'e850-preview.py'))
wire=runpy.run_path(str(src/'e850_isp_stream.py'))
assert os.getuid()==1000
folder=P(tempfile.mkdtemp())
assert folder.stat().st_uid==1000
try:
 with wire['listener'](1000,folder):raise AssertionError
except PermissionError:pass
path=str(folder/'s')
hello=wire['HELLO']
with socket.socket(socket.AF_UNIX) as server:
 server.bind(path);server.listen(1)
 for what in ['ok','uid','pid','bad','truncated','broken','timeout']:
  with socket.socket(socket.AF_UNIX) as client:
   client.connect(path)
   client.sendall(hello[:3])
   if what=='truncated':client.shutdown(socket.SHUT_WR)
   else:client.sendall(hello[3:] if what!='bad' else b'bad')
   try:
    with wire['accept'](server,1001 if what=='uid' else 1000,pid=os.getpid()+(what=='pid')) as peer:
     assert client.recv(1)==b'R'
     if what=='broken':client.close()
     if what=='timeout':peer.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,16384)
     with wire['Output'](peer) as sink:
      try:sink.offer(b'x');raise AssertionError
      except ValueError:pass
      if what in ('broken','timeout'):sink.offer(bytes(460800))
     assert sink.sent==0
   except PermissionError:assert what in ('uid','pid')
   except ValueError:assert what in ('bad','truncated')
   except TimeoutError:assert what=='timeout'
   else:assert what in ('ok','broken')
data=(P.home()/'.local/share/e850-evidence/e850-isp-observation-cbbubesq/frame/12.nv12').read_bytes()
assert hashlib.sha256(data).hexdigest()=='caed5b6008cba62770d00dba9396aff7509329e010cf72cd39795cfd9c6c2b05'
lib=folder/'e850-nv12.so'
lib.symlink_to('/tmp/e850-isp-preview-1y2j7lso/host-nv12.so')
assert hashlib.sha256(lib.read_bytes()).hexdigest()=='e6a08b1d8e9544743b98bf0a2fc68611d83dfff9c2279a5adf54bc1879b825ae'
convert=mod['convert_frame'](folder,False)
test=convert(data)
assert len(test)==921615
ui=threading.get_ident()
def conv(frame):
 assert threading.get_ident()!=ui
 return convert(frame)
class Window:
 def __init__(self,*_,**kw):self.done=False
 def nothing(self,*a,**kw):pass
 title=resizable=geometry=pack=update_idletasks=bind=destroy=protocol=nothing
 def winfo_screenwidth(self):return 800
 def winfo_screenheight(self):return 600
 def after(self,ms,f):self.f=f
 def quit(self):self.done=True
 def mainloop(self):
  deadline=time.monotonic()+4
  while not self.done:
   assert time.monotonic()<deadline
   self.f()
   time.sleep(.008)
 def configure(self,image):assert threading.get_ident()==ui and image==test
sys.modules['tkinter']=types.SimpleNamespace(Tk=Window,Label=Window,PhotoImage=lambda data,format:data)
for n in (0,5,-1,-2):
 with contextlib.ExitStack() as stack:
  a,b=socket.socketpair()
  for s in [a,b]:stack.enter_context(s)
  def write():
   with a:
    if n==-1:a.sendall(data[:43])
    else:
     for _ in range(n if n>0 else 0 if not n else 5):a.sendall(data)
  worker=threading.Thread(target=write);worker.start()
  try:q=mod['view'](b.fileno(),conv,'test',live=n!=5)
  except ValueError:assert n in (-1,0)
  else:assert (n==5 and q==5) or (n==-2 and 1<=q<=5)
  worker.join(1);assert not worker.is_alive()
print('SOCKET_8 VIEW_4 REAL_F35_MOCK_TK')
PY
```

### Xfce 클라이언트·송신기 임시 배치와 96회 촬영

WSL Ubuntu · SHA256 `7e5ec8362cada504bd80d2e1ae1772e0eb7146f3108639f3ad5d321f16c53d44`

```bash
set -eu
python3 -I - send <<'PY'
from pathlib import Path as P
import os,hashlib,subprocess,sys
os.umask(0o077)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
sha=lambda b:hashlib.sha256(b).hexdigest()
parts={"e850_isp_stream.py":[3864,"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2"],"e850-preview.py":[16788,"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015"]}
files=[P('tools/desktop')/n for n in parts]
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
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72360,\\\"4c841eecbfee5fa9bddcc6df7bf4be5b6280e153330668190e568b975230a5fe\\\"],\\\"color.py\\\":[22543,\\\"3637a5d2317298981b108c014f67c99ddc02b0985549cc9ec2df2bcdc8dcffc3\\\"]}\\nincoming=P('/dev/shm/e850-nv-70ec10b1df35662b')\\ncandidate=base/'stream-70ec10b1df35662b'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n def add36(rows,b):\\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\\n  c=split(b,2420,4401)\\n  need(rows[2420:]==c[:1651],'overlap 36')\\n  rows=rows[:2420]+c\\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\\n  return rows\\n prev=P('/run/e850-isp-archive-36')\\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\\n rows=add36(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\\n def add37(rows,b):\\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\\n  c=split(b,2787,4793)\\n  need(rows[2787:]==c[:1615],'overlap 37')\\n  rows=rows[:2787]+c\\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\\n  return rows\\n prev=P('/run/e850-isp-archive-37')\\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\\n rows=add37(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.drain(False,rows)\\n need(mon.last>=4793,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x,y=c.string_at(s,144),c.string_at(t,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work,sink):\\n cam,ops,co,lib,color,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=4793,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   if req==1:csi_state(True)\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (4,96):samples[req]=(nv,ba)\\n   return req<=3 or sink.offer(nv)\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\\n directory(base,0)\\n directory(candidate,0)\\n for key,pin in updates.items():checked(dest(key),pin)\\n current()\\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\\ndef csi_state(active):\\n n=P('/proc/device-tree/is_sensor1@14410000')\\n need((n/'interrupt-names').read_bytes().split(b'\\\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\\n d=P('/sys/kernel/irq/139')\\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\\n if active:\\n  verify_irq(139,'4')\\n  say('CSI_ON_CPU4')\\ndef getirq():\\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\\n irq={}\\n for row in read('/proc/interrupts').splitlines():\\n  a=row.split()\\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\\n   i=int(a[0][:-1])\\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\\n   irq[i]=list(map(int,a[1:9]))\\n need(irq.keys()==routes.keys(),'irqs')\\n return irq\\ndef verify_irq(i,mode):\\n p=P('/proc/irq')/str(i)\\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\\ndef change_irq(i,mode):\\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\\n b=(mode+'\\\\n').encode('ascii')\\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\\n try:need(os.write(fd,b)==len(b),'irq_write')\\n finally:os.close(fd)\\n verify_irq(i,mode)\\n@contextmanager\\ndef split_irq(cam):\\n healthy(cam)\\n before=getirq()\\n csi_state(False)\\n for i in [*routes,139]:verify_irq(i,'0-7')\\n changed=[]\\n try:\\n  for i,(_,cpu) in routes.items():\\n   changed.append(i)\\n   change_irq(i,str(cpu))\\n  changed.append(139)\\n  change_irq(139,'4')\\n  say('IRQ_PREPARED')\\n  try:\\n   yield\\n  finally:\\n   after=getirq()\\n   csi_state(False)\\n   verify_irq(139,'4')\\n   for i,(_,cpu) in routes.items():\\n    delta=[a-b for a,b in zip(after[i],before[i])]\\n    say('IRQ',i,*delta)\\n    verify_irq(i,str(cpu))\\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\\n finally:\\n  errors=[]\\n  for i in reversed(changed):\\n   try:change_irq(i,'0-7')\\n   except BaseException as e:\\n    why(e)\\n    errors.append(i)\\n  need(not errors,'irq_restore')\\n  say('IRQ_RESTORED',len(changed))\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(5,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_5_7')\\nviewroot=P('/run/e850-isp')\\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\\nviewfiles={\\\"e850_isp_stream.py\\\":[3864,\\\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\\\"],\\\"e850-preview.py\\\":[16788,\\\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\\\"]}\\nobserver=\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n in (4,24,64):\\\\n  b=pixels(panel)\\\\n  assert panel.image.proof==b\\\\n  samples[n]=b\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\\\nassert mod['isp_status']()[0][-1][1]=='Available'\\\\ntry:mod['isp']()\\\\nfinally:\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\"\\napp=viewroot/'client-883035b2d5d94147'\\ndef stage_display():\\n current()\\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\\n directory(guiincoming,1000)\\n need(set(p.name for p in guiincoming.iterdir())==set(viewfiles),'incoming_display')\\n viewroot.mkdir(0o700)\\n os.chown(viewroot,0,1000)\\n viewroot.chmod(0o750)\\n app.mkdir(0o750)\\n os.chown(app,0,1000)\\n app.chmod(0o750)\\n parts={k:checked(guiincoming/k,pin,1000) for k,pin in viewfiles.items()}\\n parts['e850-nv12.so']=checked(base/'e850-nv12.so',pins['e850-nv12.so'])\\n parts['observe.py']=observer.encode()\\n for k,b in parts.items():\\n  if k.endswith('.py'):compile(b,k,'exec')\\n  p=app/k\\n  with p.open('xb') as f:need(f.write(b)==len(b),'display_copy')\\n  os.chown(p,0,1000)\\n  p.chmod(0o640)\\n  integrity(p,sha(b))\\n current()\\ndef one_view(comps,work,nonce):\\n import runpy\\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n with tx['listener'](1000) as server:\\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\\n  try:\\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\\n    with tx['Output'](client) as sink:\\n     attempt(comps,work,sink)\\n  finally:\\n   try:out,_=proc.communicate(timeout=3)\\n   except sp.TimeoutExpired:\\n    proc.terminate()\\n    out,_=proc.communicate(timeout=2)\\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\\n   report=re.search(rb'(?m)^X11 (\\\\d{1,5}) (\\\\d{1,9}) (\\\\d) (\\\\d)$',out)\\n   if report:say('DISPLAY',*map(int,report.groups()))\\n   say('VIEWER_EXIT',proc.returncode)\\n say('SENT',sink.sent)\\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'display'\\n work.mkdir(0o700)\\n comps=setup()\\n stage_display()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\\n with split_irq(cam):\\n  capture(comps,work,cam,console,nonce)\\ndef capture(comps,work,cam,console,nonce):\\n pid=os.fork()\\n if not pid:\\n  try:\\n   one_view(comps,work,nonce)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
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

### 15:42 KST 결과

000337f의 12쌍 실측 후 ISP 전용 소켓·표시를 분리했다. 다음은 96회 수신, 별도 Xfce 창 표시, X11 픽셀 3개 표본 비교, 종료·복귀 실물 시험이다. 기본 배포와 RAW 아이콘은 유지한다. e850_isp_stream.py 6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2, e850-preview.py c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015. 완전한 프레임 단위로 최신 1개만 대기, 한 송신이 끝나기 전에 다른 영상을 이어쓰지 않는다. 처음 세 요청은 화면에 보내지 않고 4·96번만 원본을 남긴다. 네 IRQ 복구, 사용자·PID 검증과 76°C 중단 유지. 제어기 47c0c47d05d8afcea407d11c22a8d6d697423be61650af35f524447881d7590c, 기존 X11 판독부를 재사용한 일반 사용자 관찰 코드 3c0323b72c22f8b92b96b17854795cf1e4ed516fb5c8d505e01f6d630e9cf288. WSL 모의 DMA 96회에서 91개 송신, 고온·누락·조회 오류·입력 차단 확인. 실제 로컬 소켓 등 8건과 실제 F35를 사용한 모의 Tk 4건, 원문 회귀 32건, 배치 3건 및 IRQ 17건, COM12 35개 최대 912자와 FTDI 결합 모의 통과. R212 반영. WSL에 Python Tk가 없어 실제 창 시험은 보드에서 수행한다. 현재 미실행.

### 개인 결과 회수 38

WSL Ubuntu · SHA256 `96d4b2ca691f3d7cfc0576e91e55cd197078cd029f741e2dcd25d70fd366e3db`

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
token,extent,expected='ba9836a766c7',860160,'26b122b710fe0440ba00aff1146d8b708126c8f89684c5a5398504c66779091c'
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
allowed={'client.txt','timing.json','frame/4.nv12','frame/4.ba81','frame/96.nv12','frame/96.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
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

### 커널과 종료 기록 판독 38

WSL Ubuntu · SHA256 `29e8c30e955dfc98e1953cca2047c923647dfccc2d3dc031883f716785f0a4ea`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-tetjwdv6'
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

### 영상 쌍 집계 38

WSL Ubuntu · SHA256 `ab03badd19466a2ba9c281d7e8a96d972a2c438609d648876130244f9059112a`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-tetjwdv6'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='26b122b710fe0440ba00aff1146d8b708126c8f89684c5a5398504c66779091c'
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

### 상태 대조와 원문 보존 38

WSL Ubuntu · SHA256 `ec72b1b7608a0a19ce9f79d123508cf4e11fa9dae5e0959168d0afd69127453a`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-38\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)","p=/proc/irq/139;echo OBS=CSI:$(cat /sys/kernel/irq/139/hwirq):$(wc -c </sys/kernel/irq/139/actions):$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\")"]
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

### 후속 이력 회수 38

WSL Ubuntu · SHA256 `f4f4ecda51d419abc60c480ddf9184570f33b1ca0ed4bf1e90fb718c062c7859`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-38\",\"rb\").read(); assert len(r)==157600 and hashlib.sha256(r).hexdigest()==\"6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8\";f=open(\"/dev/shm/e850-history-6b0313ecefd1\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-6b0313ecefd1')
assert len(r)==157600 and hashlib.sha256(r).hexdigest()=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 38

WSL Ubuntu · SHA256 `29d84052123921fd7a5bb3cca4dd17f3ea93598f28e8fadded71b0e6bdad5809`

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
def add38(rows,b):
 need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')
 c=split(b,3407,5461)
 need(rows[3407:]==c[:1387],'overlap 38')
 rows=rows[:3407]+c
 need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')
 return rows
rows=add38(rows,(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=4793:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### 비공개 Xfce 표시 시각과 X11 실제 픽셀 두 장 회수

WSL Ubuntu · SHA256 `ca65851c91a1771a41f862751ef0a85028486eb66df1d61bd66c9435413499f9`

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
import io,tarfile,stat,statistics
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d; cd /dev/shm/e850-x11-ba9836a766c7; test "$(stat -c %a.%u .)" = 700.1000; set -- display.json; for i in 4 24 64; do if test -f "$i.ppm"; then set -- "$@" "$i.ppm";fi;done; for f in "$@"; do test -f "$f" && ! test -L "$f" && test "$(stat -c %u.%h "$f")" = 1000.1 && test "$(stat -c %s "$f")" -le 921615;done; tar --format=ustar -cf - "$@"'
s.run(['sh','-n','-c',cmd],check=True)
a=ssh(cmd)
assert 0<len(a)<3000000
root=P.home()/'.local/share/e850-evidence/e850-isp-observation-tetjwdv6'
assert root.is_dir() and not root.stat().st_mode&0o077
d=root/'xfce'
d.mkdir(0o700)
def sha(b):return hashlib.sha256(b).hexdigest()
with tarfile.open(fileobj=io.BytesIO(a),mode='r:') as tar:
 for f in tar:
  assert f.isfile() and f.name in ('4.ppm','24.ppm','64.ppm','display.json')
  b=tar.extractfile(f).read()
  assert len(b)==f.size
  if f.name.endswith('.ppm'):assert len(b)==921615 and b.startswith(b'P6\n640 480\n255\n')
  with (d/f.name).open('xb') as z:z.write(b)
  assert sha((d/f.name).read_bytes())==sha(b)
  print(f.name,len(b),sha(b))
ts=json.loads((d/'display.json').read_bytes())
capture=json.loads((root/'timing.json').read_bytes())
assert all(type(t)is int and (not i or ts[i-1]<t) for i,t in enumerate(ts))
if len(ts)>=2:
 assert capture[3][2]<=ts[0]
 dt=[(b-a)/1e6 for a,b in zip(ts,ts[1:])]
 print('DISPLAY',len(ts),'RATE',round(1000/statistics.mean(dt),3),'MAX_MS',round(max(dt),2),'MEDIAN_MS',round(statistics.median(dt),2))
PY
```

### 15:44 KST 결과

fc711d8 실물 ISP → Xfce 49회, 2.414503초 19.88 fps, 2장 X11 픽셀 일치. 54/96쌍에서 3AA 오류로 중단, 정상 대기 복귀. 다음은 센서 입력을 미리 큐에 넣고 I0S 완료와 재사용 순서를 지키는 수정이다. 화면 갱신 간격 중앙값 48.96 ms, 최대 91.92 ms. 수신 F1..169 2.6931초 19.68 fps. #5327 3AA DispatchInterrupt FS/FE 동시, #5329 CheckInputCritical 0x4000, #5330/5335 F173·174 NDONE. 31P F172는 #5326, M0P F172는 #5332, 큐 정리 중 #5378/5407 잔류. CSI FS=FE=174. IRQ 521/125/110과 CPU4 CSI, 네 마스크 모두 복구, TMU 최고 54°C, CAM 690000→650000, 사용량 0, CRT·저장 오류 없이 대기. 한 슬롯에서 선행 3AA와 후행 ISP를 직렬화해 내부 shot과 shot mismatch가 반복되므로 대기 요청을 분리한다. 원인 확정 및 지속 표시 미통과. WSL e850-platform-obs-ba9836a766c7.json f42688e756ddb2cc2db4520222a43531328e6c36ac422d5b035ad1d4ca1f50b7, e850-isp-ftdi-bw6dmz3c.log 6339 320e5a28959838b57c0350189595599d27f6254df2155daa172518d6f2f8aa3e, e850-isp-observation-tetjwdv6/capture.tar 860160 26b122b710fe0440ba00aff1146d8b708126c8f89684c5a5398504c66779091c, e850-platform-obs-c3e4c3bc1c46.json a9b84ea5e85f055aaf7abe6e1a6425132cf0cc6e8f318da3ed7e503cbb64dd93, e850-platform-obs-6dc76ab37a71.json 6d7186fe5fa896744110aa491641630da2ba515d602e7904414b7730dfabc30d, e850-isp-history-e_ytk0qh/prefix.kmsg 3407 5461 157600 6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8, 결합 SHA256 66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b. 같은 결과 폴더의 xfce/display.json 735 B SHA256 842b2ae57db0538d370497da4f48e2fdda9d92dd9df56583799938f45c7c383b. 실제 640×480 X11 표본 921615 B씩 4.ppm be8461f52218e55699e3006a17ed6c56f8a301bf9f2ec1e084451ed4f08b3038, 24.ppm c00f19a0c05e4fc41f0817e5ae0fd8aa3949a712a0692ec56787d16ed86a5549. 원본은 비공개. 원격 Windows 표시율은 측정하지 않았다.

### 세 슬롯 수신기 및 기존 단일 모의 장치의 동시 빌드

WSL Ubuntu · SHA256 `8a4077549029fdab58de8b9038ad0eefb62127c61263a3f99327058d25c5ec77`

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
assert digest(src/'e850-isp-session.c')=='f4917d48004c3993b3a45e28016148d40328e197f1473ce77cc98b70c81ad55f'
assert digest(src/'e850-isp-frame.c')=='a932922e0a102e507b8cbe49d803f5ba0a9d21a9910329fe29e15ea93b6c2541'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='bdae124d817785ab4edfe665b37cc19b38e24ee24be111602337234d2ce216e6'
assert digest(src/'e850_ov5647_color.py')=='77c9bb15e9aa08dce50262c6aecf7122df45f730563316075e5be01bb9fc01d8'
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

### 기존 단일 슬롯 회귀

WSL Ubuntu · SHA256 `2c10aaac22c6107c4eefb7adf9325939a61bfd217b41dc6e6e6ec00fe75c3262`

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
q0=P('/tmp/e850-isp-stream-c3qte40k/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='5767fd0eaf091c601929b09647ace300b72056dc67d5847e7e7ecd1fded6f0ad'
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

### 세 큐와 각 DMA 소유권의 모의 장치

WSL Ubuntu · SHA256 `7c9debd9d92ceb3c3c211a62a16bdb19e0ab07413c7f176e517be4fc9b29af3a`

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
assert digest(src/'e850-isp-session.c')=='f4917d48004c3993b3a45e28016148d40328e197f1473ce77cc98b70c81ad55f'
assert digest(src/'e850-isp-frame.c')=='a932922e0a102e507b8cbe49d803f5ba0a9d21a9910329fe29e15ea93b6c2541'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='bdae124d817785ab4edfe665b37cc19b38e24ee24be111602337234d2ce216e6'
assert digest(src/'e850_ov5647_color.py')=='77c9bb15e9aa08dce50262c6aecf7122df45f730563316075e5be01bb9fc01d8'
m=P('/tmp/e850-isp-stream-c3qte40k/mock.c')
assert digest(m)=='f1cdbee8e87e5c5c8633370cf4630b22b119742ee58a8451ebb6eed7203347f5'
s=m.read_text()
def fix(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
helper="static int pending; static int stage[3],submitted,reaped,job;\nstatic unsigned owner,steps[3];\nstatic void *planes18[18];\nstatic int fd18[18];\nstatic int idx18(int fd){\n int i=0;while(i<18&&fd18[i]!=fd)i++;\n assert(i<18);return i;\n}\nstatic int sync18(int fd,void *arg){\n int i=idx18(fd),q=i/6,offset=i%6;\n unsigned flag=((struct dma_buf_sync*)arg)->flags;\n unsigned bit=1u<<i;\n if(flag & DMA_BUF_SYNC_END){assert(owner&bit);owner&=~bit;}\n else{assert(!(owner&bit));owner|=bit;}\n if(offset==1 && flag==3){\n  assert(stage[q]==0||stage[q]==5);\n  if(stage[q]==5)assert(owner&(1u<<(i+2)));\n  else if(submitted>=3){assert(reaped>=submitted-2);assert(q==submitted%3);}\n  if(bad==140 && submitted>=3 && !stage[q]){owner&=~bit;return reject(EIO);}\n }\n if(offset==4||offset==2)assert(stage[q]==0 && reaped>=q+1);\n return 0;\n}\nstatic int run18(int fd,unsigned long op,struct v4l2_buffer *b,int bytes){\n struct v4l2_plane *p=b->m.planes;\n const unsigned current=reaped%3;\n unsigned q=op==VIDIOC_QBUF?b->index:current;\n assert(q<3);\n int base=q*6;\n int img=fd==102?0:fd==170?4:2;\n int tag=fd==130?1:img+1;\n if(op==VIDIOC_QUERYBUF){\n  assert(b->index==q && (fd==122||fd==130));\n  assert(stage[q]==(fd==122?4:7));\n  b->length=2;p[0].length=bytes;p[1].length=E850_META;\n  unsigned bit=fd==122?1:2;\n  if(!(steps[q]&bit)){steps[q]|=bit;pending++;b->flags=V4L2_BUF_FLAG_QUEUED;}\n  else b->flags=V4L2_BUF_FLAG_DONE;\n  if(bad==126 && fd==130 && q==1)b->flags|=V4L2_BUF_FLAG_ERROR;\n  return 0;\n }\n if(op==VIDIOC_QBUF){\n  assert(p[0].m.fd==fd18[base+img] && p[1].m.fd==fd18[base+tag]);\n  assert(p[0].length==(unsigned)bytes && p[1].length==E850_META);\n  assert(!(owner & ((1u<<(base+img))|(1u<<(base+tag)))));\n  if(fd!=130){\n   int n=stage[q];assert(n>=0&&n<=2 && q==(unsigned)(submitted%3));\n   assert(submitted-reaped<3 && fd==(n==0?170:n==1?122:102));\n   if(submitted==1 && bad==111+n)return reject(EAGAIN);\n   if(fd==102){\n    assert(!e850_validate_31s(planes18[base+1],E850_META,submitted+1));\n    submitted++;\n    steps[q]=0;\n   }\n  }else{\n   assert(!job && q==(unsigned)current && stage[q]==5);\n   if(bad==114 && q==1)return reject(EAGAIN);\n   job=1;\n  }\n  stage[q]++;queued++;return 0;\n }\n assert(op==VIDIOC_DQBUF && started==1 && submitted>reaped);\n int n=stage[q];\n assert(n>=3 && n<=7 && n!=5);\n assert(fd==(n==3?102:n==4?122:n==6?170:130));\n if(fd==122||fd==130)assert(steps[q]&(fd==122?1:2));\n b->index=q;\n p[0].m.fd=fd18[base+img];p[1].m.fd=fd18[base+tag];\n p[0].length=bytes;p[1].length=E850_META;\n if(fd==102||fd==130){p[0].bytesused=bytes;p[1].bytesused=E850_META;}\n unsigned frame=(bad==103)?17:17+3*reaped;\n if(fd==102)((Shot*)planes18[base+1])->shot.dm.request.frameCount=frame;\n if(fd==122||fd==170){\n  Stream *m=planes18[base+tag];\n  m->fcount=frame;m->findex=q;m->rcount=reaped+1;m->fvalid=1;\n  memcpy(m->output_crop_region,vga,sizeof(vga));\n  if(q==1 && bad==(fd==122?132:133))m->findex--;\n  if(reaped==3 && bad==104)m->rcount-=3;\n  if(fd==122)memset(planes18[base+img],reaped+1,E850_BA81);\n  else{\n   uint8_t *nv=planes18[base+img];\n   for(unsigned j=0;j<E850_BA81;j++)nv[j]=j+reaped;\n   for(unsigned j=E850_BA81;j<E850_NV12;j+=2){nv[j]=90;nv[j+1]=180;}\n  }\n }\n if(q==1 && bad==(fd==102?130:fd==122?131:fd==170?134:135))b->index=0;\n if(q==2 && bad==136 && fd==170)p[1].m.fd=fd18[5];\n if(q==1 && bad==137 && fd==130)b->flags|=V4L2_BUF_FLAG_ERROR;\n if(fd==130){assert(job);job=0;reaped++;stage[q]=0;}\n else stage[q]++;\n return 0;\n}\n"
fix('static int fds[6],used;', 'static int fds[6],used;\nstatic int reject(int);\n'+helper)
fix(' assert(used<6 && fd>=0 && fd<100 && ptr);',' assert(used<18 && fd>=0 && fd<100 && ptr);\n fd18[used]=fd;planes18[used]=ptr;\n if(used>=6){used++;return;}')
fix(' assert((p->fd==102', ''' if(used==18){
  assert((p->fd==102 && stage[reaped%3]==3 && p->events==POLLOUT)||
         (p->fd==170 && stage[reaped%3]==6 && p->events==POLLIN));
  waits++;
  if(waits&1)return 0;
  p->revents=p->events;return 1;
 }
 assert((p->fd==102''')
fix(' if(op==DMA_BUF_IOCTL_SYNC){\n  int i=0;',' if(op==DMA_BUF_IOCTL_SYNC && used==18)return sync18(fd,arg);\n if(op==DMA_BUF_IOCTL_SYNC){\n  int i=0;')
fix('assert(queued==3 && mask==31);','assert((used==18?submitted==3:queued==3) && mask==31);')
fix(' if(op==VIDIOC_QUERYBUF){\n  assert(b->index<4',' if(used==18 && (started || op==VIDIOC_QBUF))return run18(fd,op,b,bytes);\n if(op==VIDIOC_QUERYBUF){\n  assert(b->index<4')
fix(' done=pending=leader=output=waits=0;', ' memset(stage,0,sizeof(stage));submitted=reaped=job=owner=0;\n done=pending=leader=output=waits=0;')
fix('return generation+1;', 'return used==18?(unsigned)reaped:generation+1;')
fix('return seed==2 && seq==10', 'if(used==18)return !owner && !job && submitted==reaped && queued==4*reaped;return seed==2 && seq==10')
fix('assert(!active && !mask && !auxsync);','assert(!active && !mask && !auxsync && !owner);')
(d/'mock.c').write_text(s)
print('source',digest(d/'mock.c'))
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 out=d/(arch+'-mock.so')
 sp.run(flags+['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl,--wrap=poll',d/'mock.c',src/'e850-isp-session.c','-o',out],check=True)
 print(out.name,out.stat().st_size,digest(out))
PY
```

### 네 번째 반환에서 창을 닫고 여섯 번째까지 회수 및 96회 정상 연속 요청, 오류 주입

WSL Ubuntu · SHA256 `90e86637b63c8a00d549d783c27d0864d9dd461c0c7f87b16c291892ab4f7d66`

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
q0=P('/tmp/e850-isp-stream-ecjbspod/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='4f710471d34d1a0210d5edac7db0ca04998ba9d88e474dfc60d6bfd4895b70ad'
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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72376,\"97c0c00cf359fca8ec589d38ac1ff250b6bde57815a310a92423f2e3860dcb38\"],\"color.py\":[22816,\"77c9bb15e9aa08dce50262c6aecf7122df45f730563316075e5be01bb9fc01d8\"]}\nincoming=P('/dev/shm/e850-nv-ca4154f31f231d16')\ncandidate=base/'stream-ca4154f31f231d16'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=5461,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(3)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=5461,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=3) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,96):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(5,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_5_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  b=pixels(panel)\\n  assert panel.image.proof==b\\n  samples[n]=b\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'queue'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
g.update(csi_state=lambda active:None,tail=lambda *a:None,healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for index,kind in enumerate(["normal","close","heat","gap","qerrisp","gate","q_m0p","q_p31","q_ss1","q_i0s","duplicate_frame","stale_meta","stop","stopqueue","duplicate","bad_ss1","bad_31p","p31_leader","m0p_leader","bad_m0p_index","bad_i0s","other_image","i0s_error","dmareuse"]):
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
 lib.reset_mock({**{"bad_ss1":130,"bad_31p":131,"p31_leader":132,"m0p_leader":133,"bad_m0p_index":134,"bad_i0s":135,"other_image":136,"i0s_error":137,"dmareuse":140},'interruption':120,'hup':121,'badfd':122,'bad_m0p':123,'wrong_event':124,'qerr31':125,'qerrisp':126,'empty':127,'contradict':128,'qfail':129,**{"duplicate_frame":103,"stale_meta":104,"reuse":105,"aux_start":106,"aux_end":107,"output_start":25,"output_end":32,"stop":26,"stopqueue":27,"q_m0p":111,"q_p31":112,"q_ss1":113,"q_i0s":114},'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)

 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=5461
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   import socket,threading
   wire=module('e850_isp_stream')
   received=[]
   def reader():
    data=bytearray()
    while part:=client.recv(8192):
     data.extend(part)
     if len(data)>=wire.SIZE:
      received.append((data[0],len(data[:wire.SIZE])))
      del data[:wire.SIZE]
    assert not data
   srv,client=socket.socketpair()
   with srv,client:
    thread=threading.Thread(target=reader)
    thread.start()
    try:
     with wire.Output(srv) as sink:
      if kind=='close':sink.offer=lambda nv:False
      g['attempt']((cam,{},m,lib,color,render),q,sink)
    finally:
     srv.shutdown(socket.SHUT_WR)
     thread.join(2)
     assert not thread.is_alive()
   assert len(received)==sink.sent and 0<sink.sent<=93 and received[-1]==(95,wire.SIZE)
   assert sorted(set(received))==received and received[0][0]>=3
   print('SENT',sink.sent)
  except (OSError,RuntimeError,ValueError) as e:
   if kind=='close':assert lib.frames()==6 and lib.checked() and lib.state()==1
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(96)]
   assert lib.waited()>=384 and lib.deferred()==192 and lib.checked()==1 and lib.frames()==96 and lib.state()==1
   for r in [4,96]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(96-1)
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],kind
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7'
 if kind=='normal':assert lib.format_ready()==107
 if kind in ('fmtbad','fmtfail'):
  r=json.loads((q/'session.json').read_text())
  assert r['node']==0 and r['op']&255==5 and r['started']==r['allocated']==0 and lib.commands()==5
  assert lib.format_ready()==(101 if kind=='fmtbad' else 1)
 if kind=='gate':assert not opened
 if kind in ["duplicate_frame","stale_meta","reuse","aux_start","aux_end","output_start","output_end","stop","stopqueue","q_m0p","q_p31","q_ss1","q_i0s"] and kind not in ('stopqueue','stop','aux_end','output_end'):
  assert lib.frames()<=3,kind
 if kind in ["bad_ss1","bad_31p","p31_leader","m0p_leader","bad_m0p_index","bad_i0s","other_image","i0s_error","dmareuse"]:assert lib.frames()<=2 and lib.state()==1
 if kind=='frame':assert json.loads((q/'session.json').read_text())['ended']==1
print('PAIR_OK',index+1,root)
PY
```

### 실제 3AA 결함 구간과 IRQ 복구 검증

WSL Ubuntu · SHA256 `d96dcb01dfb9659a9f5620909d10610eec967e252d7e6cf95deac66a51f92979`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72376,\"97c0c00cf359fca8ec589d38ac1ff250b6bde57815a310a92423f2e3860dcb38\"],\"color.py\":[22816,\"77c9bb15e9aa08dce50262c6aecf7122df45f730563316075e5be01bb9fc01d8\"]}\nincoming=P('/dev/shm/e850-nv-ca4154f31f231d16')\ncandidate=base/'stream-ca4154f31f231d16'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=5461,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(3)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=5461,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=3) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,96):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(5,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_5_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  b=pixels(panel)\\n  assert panel.image.proof==b\\n  samples[n]=b\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'queue'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
hist5=(d/'e850-isp-history-16on7j5_/prefix.kmsg').read_bytes()
msgs+=[split(hist5)[n-2787].split(b';',1)[1].strip() for n in []]
hist6=(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes()
msgs+=[split(hist6)[n-3407].split(b';',1)[1].strip() for n in [5329,5330,5331]]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4',b'corrupt5',b'corrupt6']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist6)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'5463' if msg==b'gap' else b'5462')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   if str(path)=='/run/e850-isp-archive-34':return hist2+(b'!' if msg==b'corrupt2' else b'')
   if str(path)=='/run/e850-isp-archive-35':return hist3+(b'!' if msg==b'corrupt3' else b'')
   if str(path)=='/run/e850-isp-archive-36':return hist4+(b'!' if msg==b'corrupt4' else b'')
   if str(path)=='/run/e850-isp-archive-37':return hist5+(b'!' if msg==b'corrupt5' else b'')
   if str(path)=='/run/e850-isp-archive-38':return hist6+(b'!' if msg==b'corrupt6' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==5462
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

### 세 슬롯 수신기만 변경한 실물 Xfce 시험

WSL Ubuntu · SHA256 `6b6314c14445503a402fc32924251470ec18377e3a0ac2f5b6d12ad28b8021d1`

```bash
set -eu
python3 -I - send <<'PY'
from pathlib import Path as P
import os,hashlib,subprocess,sys
os.umask(0o077)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
sha=lambda b:hashlib.sha256(b).hexdigest()
parts={"isp.so":[72376,"97c0c00cf359fca8ec589d38ac1ff250b6bde57815a310a92423f2e3860dcb38"],"color.py":[22816,"77c9bb15e9aa08dce50262c6aecf7122df45f730563316075e5be01bb9fc01d8"]}
files=[P('/tmp/e850-isp-stream-c3qte40k/arm64-real.so'),P('tools/desktop/e850_ov5647_color.py')]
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
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72376,\\\"97c0c00cf359fca8ec589d38ac1ff250b6bde57815a310a92423f2e3860dcb38\\\"],\\\"color.py\\\":[22816,\\\"77c9bb15e9aa08dce50262c6aecf7122df45f730563316075e5be01bb9fc01d8\\\"]}\\nincoming=P('/dev/shm/e850-nv-ca4154f31f231d16')\\ncandidate=base/'stream-ca4154f31f231d16'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n def add36(rows,b):\\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\\n  c=split(b,2420,4401)\\n  need(rows[2420:]==c[:1651],'overlap 36')\\n  rows=rows[:2420]+c\\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\\n  return rows\\n prev=P('/run/e850-isp-archive-36')\\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\\n rows=add36(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\\n def add37(rows,b):\\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\\n  c=split(b,2787,4793)\\n  need(rows[2787:]==c[:1615],'overlap 37')\\n  rows=rows[:2787]+c\\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\\n  return rows\\n prev=P('/run/e850-isp-archive-37')\\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\\n rows=add37(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\\n def add38(rows,b):\\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\\n  c=split(b,3407,5461)\\n  need(rows[3407:]==c[:1387],'overlap 38')\\n  rows=rows[:3407]+c\\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\\n  return rows\\n prev=P('/run/e850-isp-archive-38')\\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\\n rows=add38(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.drain(False,rows)\\n need(mon.last>=5461,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x=c.string_at(s,144)\\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\\n    need(ptr in [t.value+i*312 for i in range(3)],'trial_pointer')\\n    y=c.string_at(ptr,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work,sink):\\n cam,ops,co,lib,color,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=5461,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=3) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   if req==1:csi_state(True)\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (4,96):samples[req]=(nv,ba)\\n   return req<=3 or sink.offer(nv)\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n directory(base,0)\\n directory(incoming,1000)\\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\\n candidate.mkdir(0o700)\\n for key,pin in updates.items():\\n  raw=checked(incoming/key,pin,1000)\\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\\n  checked(dest(key),pin)\\n directory(candidate,0)\\n current()\\nroutes={131:('3a1-0-0',1),133:('itp0-0-0',2),135:('mcs0-0',3)}\\ndef csi_state(active):\\n n=P('/proc/device-tree/is_sensor1@14410000')\\n need((n/'interrupt-names').read_bytes().split(b'\\\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\\n d=P('/sys/kernel/irq/139')\\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\\n if active:\\n  verify_irq(139,'4')\\n  say('CSI_ON_CPU4')\\ndef getirq():\\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\\n irq={}\\n for row in read('/proc/interrupts').splitlines():\\n  a=row.split()\\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\\n   i=int(a[0][:-1])\\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\\n   irq[i]=list(map(int,a[1:9]))\\n need(irq.keys()==routes.keys(),'irqs')\\n return irq\\ndef verify_irq(i,mode):\\n p=P('/proc/irq')/str(i)\\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\\ndef change_irq(i,mode):\\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\\n b=(mode+'\\\\n').encode('ascii')\\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\\n try:need(os.write(fd,b)==len(b),'irq_write')\\n finally:os.close(fd)\\n verify_irq(i,mode)\\n@contextmanager\\ndef split_irq(cam):\\n healthy(cam)\\n before=getirq()\\n csi_state(False)\\n for i in [*routes,139]:verify_irq(i,'0-7')\\n changed=[]\\n try:\\n  for i,(_,cpu) in routes.items():\\n   changed.append(i)\\n   change_irq(i,str(cpu))\\n  changed.append(139)\\n  change_irq(139,'4')\\n  say('IRQ_PREPARED')\\n  try:\\n   yield\\n  finally:\\n   after=getirq()\\n   csi_state(False)\\n   verify_irq(139,'4')\\n   for i,(_,cpu) in routes.items():\\n    delta=[a-b for a,b in zip(after[i],before[i])]\\n    say('IRQ',i,*delta)\\n    verify_irq(i,str(cpu))\\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\\n finally:\\n  errors=[]\\n  for i in reversed(changed):\\n   try:change_irq(i,'0-7')\\n   except BaseException as e:\\n    why(e)\\n    errors.append(i)\\n  need(not errors,'irq_restore')\\n  say('IRQ_RESTORED',len(changed))\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(5,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_5_7')\\nviewroot=P('/run/e850-isp')\\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\\nviewfiles={\\\"e850_isp_stream.py\\\":[3864,\\\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\\\"],\\\"e850-preview.py\\\":[16788,\\\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\\\"]}\\nobserver=\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n in (4,24,64):\\\\n  b=pixels(panel)\\\\n  assert panel.image.proof==b\\\\n  samples[n]=b\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\\\nassert mod['isp_status']()[0][-1][1]=='Available'\\\\ntry:mod['isp']()\\\\nfinally:\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\"\\napp=viewroot/'client-883035b2d5d94147'\\ndef stage_display():\\n current()\\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\\n for p in (viewroot,app):\\n  st=p.lstat()\\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe.py':[len(observer.encode()),sha(observer.encode())]}\\n for k,(n,h) in parts.items():\\n  p=app/k\\n  integrity(p,h)\\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\\n current()\\ndef one_view(comps,work,nonce):\\n import runpy\\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n with tx['listener'](1000) as server:\\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\\n  try:\\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\\n    with tx['Output'](client) as sink:\\n     attempt(comps,work,sink)\\n  finally:\\n   try:out,_=proc.communicate(timeout=3)\\n   except sp.TimeoutExpired:\\n    proc.terminate()\\n    out,_=proc.communicate(timeout=2)\\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\\n   report=re.search(rb'(?m)^X11 (\\\\d{1,5}) (\\\\d{1,9}) (\\\\d) (\\\\d)$',out)\\n   if report:say('DISPLAY',*map(int,report.groups()))\\n   say('VIEWER_EXIT',proc.returncode)\\n say('SENT',sink.sent)\\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'queue'\\n work.mkdir(0o700)\\n comps=setup()\\n stage_display()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\\n with split_irq(cam):\\n  capture(comps,work,cam,console,nonce)\\ndef capture(comps,work,cam,console,nonce):\\n pid=os.fork()\\n if not pid:\\n  try:\\n   one_view(comps,work,nonce)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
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

### 15:50 KST 결과

세 입력을 미리 큐에 넣고 같은 인덱스의 I0S와 M0P가 반환된 후 재사용한다. 단일 경로 45건과 세 슬롯 24건 모의 통과. 다음은 바뀐 수신기에서 Xfce 96회 실물 시험이다. 80f18cd에서 이어진다. 프레임의 세트는 SS1 메타데이터와 31P, M0P의 영상·메타데이터로 구성한다. 세 세트에 독립적인 DMA 매핑 18개, 동시 I0S는 하나로 유지한다. 시작 전에 세 요청 모두 준비하고 조기 창 종료 시 새 입력은 중단해 이미 접수된 요청만 끝낸다. 4번째 종료 모의에서 6번째까지 반환했고 96개 정상 모의에서 최신 영상 87개를 송신했다. 이 결과는 실제 속도와 무관하다. R213 반영. ARM64 72376 B SHA256 97c0c00cf359fca8ec589d38ac1ff250b6bde57815a310a92423f2e3860dcb38, 색 제어 모듈 77c9bb15e9aa08dce50262c6aecf7122df45f730563316075e5be01bb9fc01d8, 제어기 6795e53afa0874bea3590cc9321e5d7c810206e47177b694417bba0211a7bff2. COM12 36개 최대 912자, FTDI 모의 통과. 프레임 오류 검출, 열 및 복구 유지. 실제 결과 미측정.

### 개인 결과 회수 39

WSL Ubuntu · SHA256 `dc859292e93d61ce7d2f3cdfa64e4006d2ccc9a80328e228045a2ba1ce894326`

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
token,extent,expected='537afdd0872b',829440,'eeeff8aa00a70d2b10d8e9388d98803a9e50810825a3567d3e0a71f53d9f460b'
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
allowed={'client.txt','timing.json','frame/4.nv12','frame/4.ba81','frame/96.nv12','frame/96.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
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

### 커널과 종료 기록 판독 39

WSL Ubuntu · SHA256 `861b4d8deee3470e1d32588fc5348ab8c2709bbb84438186398a8760f525382e`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-dc6msuj9'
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

### 영상 쌍 집계 39

WSL Ubuntu · SHA256 `2c468496e6fc9fbe23c419364c45c73ea43f13b56c10a66cb26721682db189e7`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-dc6msuj9'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='eeeff8aa00a70d2b10d8e9388d98803a9e50810825a3567d3e0a71f53d9f460b'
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

### 상태 대조와 원문 보존 39

WSL Ubuntu · SHA256 `628f281ef94740e925699a93701f8f7c41900f9f28a867c9c9db94578d5ff0c5`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-39\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)","p=/proc/irq/139;echo OBS=CSI:$(cat /sys/kernel/irq/139/hwirq):$(wc -c </sys/kernel/irq/139/actions):$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\")"]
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

### 후속 이력 회수 39

WSL Ubuntu · SHA256 `c0197174ee2137ed224dc796f13975a8b38f30360831939c5ebcac213a2c1aae`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-39\",\"rb\").read(); assert len(r)==157391 and hashlib.sha256(r).hexdigest()==\"aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810\";f=open(\"/dev/shm/e850-history-aef84b0e0544\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-aef84b0e0544')
assert len(r)==157391 and hashlib.sha256(r).hexdigest()=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 39

WSL Ubuntu · SHA256 `0879b57610644bf98cde0f92dccafacbec7011ed6deeadff98892c238c6c4ed2`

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
def add38(rows,b):
 need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')
 c=split(b,3407,5461)
 need(rows[3407:]==c[:1387],'overlap 38')
 rows=rows[:3407]+c
 need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')
 return rows
rows=add38(rows,(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes())
def add39(rows,b):
 need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')
 c=split(b,3825,5911)
 need(rows[3825:]==c[:1637],'overlap 39')
 rows=rows[:3825]+c
 need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')
 return rows
rows=add39(rows,(d/'e850-isp-history-sl068txw/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=5461:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### 세 슬롯의 Xfce 표본과 표시 간격

WSL Ubuntu · SHA256 `d51d72f64bcaeb7603908e394fcfb861cc24883b8bd1868d48d32327dde2fbe9`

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
import io,tarfile,stat,statistics
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d; cd /dev/shm/e850-x11-537afdd0872b; test "$(stat -c %a.%u .)" = 700.1000; set -- display.json; for i in 4 24 64; do if test -f "$i.ppm"; then set -- "$@" "$i.ppm";fi;done; for f in "$@"; do test -f "$f" && ! test -L "$f" && test "$(stat -c %u.%h "$f")" = 1000.1 && test "$(stat -c %s "$f")" -le 921615;done; tar --format=ustar -cf - "$@"'
s.run(['sh','-n','-c',cmd],check=True)
a=ssh(cmd)
assert 0<len(a)<3000000
root=P.home()/'.local/share/e850-evidence/e850-isp-observation-dc6msuj9'
assert root.is_dir() and not root.stat().st_mode&0o077
d=root/'xfce'
d.mkdir(0o700)
def sha(b):return hashlib.sha256(b).hexdigest()
with tarfile.open(fileobj=io.BytesIO(a),mode='r:') as tar:
 for f in tar:
  assert f.isfile() and f.name in ('4.ppm','24.ppm','64.ppm','display.json')
  b=tar.extractfile(f).read()
  assert len(b)==f.size
  if f.name.endswith('.ppm'):assert len(b)==921615 and b.startswith(b'P6\n640 480\n255\n')
  with (d/f.name).open('xb') as z:z.write(b)
  assert sha((d/f.name).read_bytes())==sha(b)
  print(f.name,len(b),sha(b))
ts=json.loads((d/'display.json').read_bytes())
capture=json.loads((root/'timing.json').read_bytes())
assert all(type(t)is int and (not i or ts[i-1]<t) for i,t in enumerate(ts))
if len(ts)>=2:
 assert capture[3][2]<=ts[0]
 dt=[(b-a)/1e6 for a,b in zip(ts,ts[1:])]
 print('DISPLAY',len(ts),'RATE',round(1000/statistics.mean(dt),3),'MAX_MS',round(max(dt),2),'MEDIAN_MS',round(statistics.median(dt),2))
PY
```

### 4슬롯 수신기 빌드

WSL Ubuntu · SHA256 `247201b27911e74690f0a7118c3eb374ef13d876ddd41398003648cd395b0dba`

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
assert digest(src/'e850-isp-session.c')=='a91f1e31a0732c9e9c7ec926f85ba6fc31e6554ef88b694b93164b017f469e67'
assert digest(src/'e850-isp-frame.c')=='a932922e0a102e507b8cbe49d803f5ba0a9d21a9910329fe29e15ea93b6c2541'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='34607363ac872d07865503e3502d3698fe24f8d098d30198d00b0fbb43f0b453'
assert digest(src/'e850_ov5647_color.py')=='7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37'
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

### 4슬롯 모의 장치 빌드

WSL Ubuntu · SHA256 `eda5d4bd564260e8d1b250f61d3a2f4b11f117d85a43c0a2a40cf9e0737e33e3`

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
assert digest(src/'e850-isp-session.c')=='a91f1e31a0732c9e9c7ec926f85ba6fc31e6554ef88b694b93164b017f469e67'
assert digest(src/'e850-isp-frame.c')=='a932922e0a102e507b8cbe49d803f5ba0a9d21a9910329fe29e15ea93b6c2541'
assert digest(h/'fimc-is-metadata_exynos3830.h')=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert digest(src/'e850-isp-frame.h')=='f4271a71537e8f3141dea4683d947b8d4441031e808899029d72161522677b9e'
assert digest(src/'e850-isp-session.h')=='34607363ac872d07865503e3502d3698fe24f8d098d30198d00b0fbb43f0b453'
assert digest(src/'e850_ov5647_color.py')=='7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37'
m=P('/tmp/e850-isp-stream-3o1irhf_/mock.c')
assert digest(m)=='f1cdbee8e87e5c5c8633370cf4630b22b119742ee58a8451ebb6eed7203347f5'
s=m.read_text()
def fix(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
helper="static int pending; static int stage[4],submitted,reaped,job;\nstatic unsigned owner,steps[4];\nstatic void *planes24[24];\nstatic int fd24[24];\nstatic int idx24(int fd){\n int i=0;while(i<24&&fd24[i]!=fd)i++;\n assert(i<24);return i;\n}\nstatic int sync24(int fd,void *arg){\n int i=idx24(fd),q=i/6,offset=i%6;\n unsigned flag=((struct dma_buf_sync*)arg)->flags;\n unsigned bit=1u<<i;\n if(flag & DMA_BUF_SYNC_END){assert(owner&bit);owner&=~bit;}\n else{assert(!(owner&bit));owner|=bit;}\n if(offset==1 && flag==3){\n  assert(stage[q]==0||stage[q]==5);\n  if(stage[q]==5)assert(owner&(1u<<(i+2)));\n  else if(submitted>=4){assert(reaped>=submitted-3);assert(q==submitted%4);}\n  if(bad==140 && submitted>=4 && !stage[q]){owner&=~bit;return reject(EIO);}\n }\n if(offset==4||offset==2)assert(stage[q]==0 && reaped>=q+1);\n return 0;\n}\nstatic int run24(int fd,unsigned long op,struct v4l2_buffer *b,int bytes){\n struct v4l2_plane *p=b->m.planes;\n const unsigned current=reaped%4;\n unsigned q=op==VIDIOC_QBUF?b->index:current;\n assert(q<4);\n int base=q*6;\n int img=fd==102?0:fd==170?4:2;\n int tag=fd==130?1:img+1;\n if(op==VIDIOC_QUERYBUF){\n  assert(b->index==q && (fd==122||fd==130));\n  assert(stage[q]==(fd==122?4:7));\n  b->length=2;p[0].length=bytes;p[1].length=E850_META;\n  unsigned bit=fd==122?1:2;\n  if(!(steps[q]&bit)){steps[q]|=bit;pending++;b->flags=V4L2_BUF_FLAG_QUEUED;}\n  else b->flags=V4L2_BUF_FLAG_DONE;\n  if(bad==126 && fd==130 && q==1)b->flags|=V4L2_BUF_FLAG_ERROR;\n  return 0;\n }\n if(op==VIDIOC_QBUF){\n  assert(p[0].m.fd==fd24[base+img] && p[1].m.fd==fd24[base+tag]);\n  assert(p[0].length==(unsigned)bytes && p[1].length==E850_META);\n  assert(!(owner & ((1u<<(base+img))|(1u<<(base+tag)))));\n  if(fd!=130){\n   int n=stage[q];assert(n>=0&&n<=2 && q==(unsigned)(submitted%4));\n   assert(submitted-reaped<4 && fd==(n==0?170:n==1?122:102));\n   if(submitted==1 && bad==111+n)return reject(EAGAIN);\n   if(fd==102){\n    assert(!e850_validate_31s(planes24[base+1],E850_META,submitted+1));\n    submitted++;\n    steps[q]=0;\n   }\n  }else{\n   assert(!job && q==(unsigned)current && stage[q]==5);\n   if(bad==114 && q==1)return reject(EAGAIN);\n   job=1;\n  }\n  stage[q]++;queued++;return 0;\n }\n assert(op==VIDIOC_DQBUF && started==1 && submitted>reaped);\n int n=stage[q];\n assert(n>=3 && n<=7 && n!=5);\n assert(fd==(n==3?102:n==4?122:n==6?170:130));\n if(fd==122||fd==130)assert(steps[q]&(fd==122?1:2));\n b->index=q;\n p[0].m.fd=fd24[base+img];p[1].m.fd=fd24[base+tag];\n p[0].length=bytes;p[1].length=E850_META;\n if(fd==102||fd==130){p[0].bytesused=bytes;p[1].bytesused=E850_META;}\n unsigned frame=(bad==103)?17:17+3*reaped;\n if(fd==102)((Shot*)planes24[base+1])->shot.dm.request.frameCount=frame;\n if(fd==122||fd==170){\n  Stream *m=planes24[base+tag];\n  m->fcount=frame;m->findex=q;m->rcount=reaped+1;m->fvalid=1;\n  memcpy(m->output_crop_region,vga,sizeof(vga));\n  if(q==1 && bad==(fd==122?132:133))m->findex--;\n  if(reaped==3 && bad==104)m->rcount-=3;\n  if(fd==122)memset(planes24[base+img],reaped+1,E850_BA81);\n  else{\n   uint8_t *nv=planes24[base+img];\n   for(unsigned j=0;j<E850_BA81;j++)nv[j]=j+reaped;\n   for(unsigned j=E850_BA81;j<E850_NV12;j+=2){nv[j]=90;nv[j+1]=180;}\n  }\n }\n if(q==1 && bad==(fd==102?130:fd==122?131:fd==170?134:135))b->index=0;\n if(q==2 && bad==136 && fd==170)p[1].m.fd=fd24[5];\n if(q==1 && bad==137 && fd==130)b->flags|=V4L2_BUF_FLAG_ERROR;\n if(fd==130){assert(job);job=0;reaped++;stage[q]=0;}\n else stage[q]++;\n return 0;\n}\n"
fix('static int fds[6],used;', 'static int fds[6],used;\nstatic int reject(int);\n'+helper)
fix(' assert(used<6 && fd>=0 && fd<100 && ptr);',' assert(used<24 && fd>=0 && fd<100 && ptr);\n fd24[used]=fd;planes24[used]=ptr;\n if(used>=6){used++;return;}')
fix(' assert((p->fd==102', ''' if(used==24){
  assert((p->fd==102 && stage[reaped%4]==3 && p->events==POLLOUT)||
         (p->fd==170 && stage[reaped%4]==6 && p->events==POLLIN));
  waits++;
  if(waits&1)return 0;
  p->revents=p->events;return 1;
 }
 assert((p->fd==102''')
fix(' if(op==DMA_BUF_IOCTL_SYNC){\n  int i=0;',' if(op==DMA_BUF_IOCTL_SYNC && used==24)return sync24(fd,arg);\n if(op==DMA_BUF_IOCTL_SYNC){\n  int i=0;')
fix('assert(queued==3 && mask==31);','assert((used==24?submitted==4:queued==3) && mask==31);')
fix(' if(op==VIDIOC_QUERYBUF){\n  assert(b->index<4',' if(used==24 && (started || op==VIDIOC_QBUF))return run24(fd,op,b,bytes);\n if(op==VIDIOC_QUERYBUF){\n  assert(b->index<4')
fix(' done=pending=leader=output=waits=0;', ' memset(stage,0,sizeof(stage));submitted=reaped=job=owner=0;\n done=pending=leader=output=waits=0;')
fix('return generation+1;', 'return used==24?(unsigned)reaped:generation+1;')
fix('return seed==2 && seq==10', 'if(used==24)return !owner && !job && submitted==reaped && queued==4*reaped;return seed==2 && seq==10')
fix('assert(!active && !mask && !auxsync);','assert(!active && !mask && !auxsync && !owner);')
(d/'mock.c').write_text(s)
print('source',digest(d/'mock.c'))
for compiler,arch in [('gcc','host'),('aarch64-linux-gnu-gcc','arm64')]:
 flags=[compiler,'-O2','-Wall','-Wextra','-Werror','-fPIC','-shared','-I'+str(src),'-I'+str(h),'-Wl,-z,defs,-z,now,-z,relro']
 out=d/(arch+'-mock.so')
 sp.run(flags+['-Wl,--wrap=ioctl,--wrap=fstat,--wrap=stat,--wrap=fcntl,--wrap=poll',d/'mock.c',src/'e850-isp-session.c','-o',out],check=True)
 print(out.name,out.stat().st_size,digest(out))
PY
```

### ABI 거부와 4슬롯 수명 검증

WSL Ubuntu · SHA256 `c3e27e7032872865496b90bd52a96fec594978fda1221a3a78cdf3415b77620a`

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
q0=P('/tmp/e850-isp-stream-oe6imey_/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='c9b7cf3d818969b39d82cbe6ac723cccb13f6de41ac9a716379734703ab534fb'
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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=5911,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=5911,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,96):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  b=pixels(panel)\\n  assert panel.image.proof==b\\n  samples[n]=b\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'queue'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
g.update(csi_state=lambda active:None,tail=lambda *a:None,healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for n in (0,1,2,3,5):
 with patch.object(lib,'e850_preview_depth',return_value=n):
  try:
   with m._bind_preview(lib,lambda:None,1,m.reference_color(src,4700),(m._Pair*12)()):raise AssertionError
  except ValueError as e:assert 'ABI' in str(e)
print('ABI_OK',5)
for index,kind in enumerate(["normal","close","heat","gap","qerrisp","gate","q_m0p","q_p31","q_ss1","q_i0s","duplicate_frame","stale_meta","stop","stopqueue","duplicate","bad_ss1","bad_31p","p31_leader","m0p_leader","bad_m0p_index","bad_i0s","other_image","i0s_error","dmareuse"]):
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
 lib.reset_mock({**{"bad_ss1":130,"bad_31p":131,"p31_leader":132,"m0p_leader":133,"bad_m0p_index":134,"bad_i0s":135,"other_image":136,"i0s_error":137,"dmareuse":140},'interruption':120,'hup':121,'badfd':122,'bad_m0p':123,'wrong_event':124,'qerr31':125,'qerrisp':126,'empty':127,'contradict':128,'qfail':129,**{"duplicate_frame":103,"stale_meta":104,"reuse":105,"aux_start":106,"aux_end":107,"output_start":25,"output_end":32,"stop":26,"stopqueue":27,"q_m0p":111,"q_p31":112,"q_ss1":113,"q_i0s":114},'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)

 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=5911
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   import socket,threading
   wire=module('e850_isp_stream')
   received=[]
   def reader():
    data=bytearray()
    while part:=client.recv(8192):
     data.extend(part)
     if len(data)>=wire.SIZE:
      received.append((data[0],len(data[:wire.SIZE])))
      del data[:wire.SIZE]
    assert not data
   srv,client=socket.socketpair()
   with srv,client:
    thread=threading.Thread(target=reader)
    thread.start()
    try:
     with wire.Output(srv) as sink:
      if kind=='close':sink.offer=lambda nv:False
      g['attempt']((cam,{},m,lib,color,render),q,sink)
    finally:
     srv.shutdown(socket.SHUT_WR)
     thread.join(2)
     assert not thread.is_alive()
   assert len(received)==sink.sent and 0<sink.sent<=93 and received[-1]==(95,wire.SIZE)
   assert sorted(set(received))==received and received[0][0]>=3
   print('SENT',sink.sent)
  except (OSError,RuntimeError,ValueError) as e:
   if kind=='close':assert lib.frames()==7 and lib.checked() and lib.state()==1
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(96)]
   assert lib.waited()>=384 and lib.deferred()==192 and lib.checked()==1 and lib.frames()==96 and lib.state()==1
   for r in [4,96]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(96-1)
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],kind
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7'
 if kind=='normal':assert lib.format_ready()==107
 if kind in ('fmtbad','fmtfail'):
  r=json.loads((q/'session.json').read_text())
  assert r['node']==0 and r['op']&255==5 and r['started']==r['allocated']==0 and lib.commands()==5
  assert lib.format_ready()==(101 if kind=='fmtbad' else 1)
 if kind=='gate':assert not opened
 if kind in ["duplicate_frame","stale_meta","reuse","aux_start","aux_end","output_start","output_end","stop","stopqueue","q_m0p","q_p31","q_ss1","q_i0s"] and kind not in ('stopqueue','stop','aux_end','output_end'):
  assert lib.frames()<=3,kind
 if kind in ["bad_ss1","bad_31p","p31_leader","m0p_leader","bad_m0p_index","bad_i0s","other_image","i0s_error","dmareuse"]:assert lib.frames()<=2 and lib.state()==1
 if kind=='frame':assert json.loads((q/'session.json').read_text())['ended']==1
print('PAIR_OK',index+1,root)
PY
```

### 원문과 IRQ 배치 복구 검증

WSL Ubuntu · SHA256 `bb3c62a1a7e975b3b851be50ea2ceb58ba2333eb4e4bb2b47f297c45f26eabaf`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=5911,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=5911,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,96):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(incoming,1000)\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\n candidate.mkdir(0o700)\n for key,pin in updates.items():\n  raw=checked(incoming/key,pin,1000)\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\n  checked(dest(key),pin)\n directory(candidate,0)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  b=pixels(panel)\\n  assert panel.image.proof==b\\n  samples[n]=b\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'queue'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
hist5=(d/'e850-isp-history-16on7j5_/prefix.kmsg').read_bytes()
msgs+=[split(hist5)[n-2787].split(b';',1)[1].strip() for n in []]
hist6=(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes()
msgs+=[split(hist6)[n-3407].split(b';',1)[1].strip() for n in [5329,5330,5331]]
hist7=(d/'e850-isp-history-sl068txw/prefix.kmsg').read_bytes()
msgs+=[split(hist7)[n-3825].split(b';',1)[1].strip() for n in [5765,5766,5767]]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4',b'corrupt5',b'corrupt6',b'corrupt7']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist7)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'5913' if msg==b'gap' else b'5912')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   if str(path)=='/run/e850-isp-archive-34':return hist2+(b'!' if msg==b'corrupt2' else b'')
   if str(path)=='/run/e850-isp-archive-35':return hist3+(b'!' if msg==b'corrupt3' else b'')
   if str(path)=='/run/e850-isp-archive-36':return hist4+(b'!' if msg==b'corrupt4' else b'')
   if str(path)=='/run/e850-isp-archive-37':return hist5+(b'!' if msg==b'corrupt5' else b'')
   if str(path)=='/run/e850-isp-archive-38':return hist6+(b'!' if msg==b'corrupt6' else b'')
   if str(path)=='/run/e850-isp-archive-39':return hist7+(b'!' if msg==b'corrupt7' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==5912
   except RuntimeError as e:assert i>=2;print(i,str(e)[:28])
   else:assert i<2
import os
for i,aff in enumerate([[set(range(8)),set(range(6,8))],[{0}],[set(range(8)),{1}]]):
 with patch.object(os,'sched_getaffinity',side_effect=aff),patch.object(os,'sched_setaffinity') as ss:
  try:outer['placement']()
  except RuntimeError as e:assert i and str(e) in ('affinity','affinity_read')
  else:assert i==0
  if i!=1:ss.assert_called_once_with(0,set(range(6,8)))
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
  assert v=='0-7' or int(v)=={131:5,133:2,135:3,139:4}[i]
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
    assert modes=={131:'5',133:'2',135:'3',139:'4'}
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

### 4슬롯과 3AA 코어 분리 후 Xfce 96회

WSL Ubuntu · SHA256 `28a4f4b50579303246fb6810a61772a250c30bd3339dbb78ef5bb74d346345cd`

```bash
set -eu
python3 -I - send <<'PY'
from pathlib import Path as P
import os,hashlib,subprocess,sys
os.umask(0o077)
boot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'
sha=lambda b:hashlib.sha256(b).hexdigest()
parts={"isp.so":[72448,"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4"],"color.py":[23032,"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37"]}
files=[P('/tmp/e850-isp-stream-3o1irhf_/arm64-real.so'),P('tools/desktop/e850_ov5647_color.py')]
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
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"]}\\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\\ncandidate=base/'stream-39bb57f2b9da48bb'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n def add36(rows,b):\\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\\n  c=split(b,2420,4401)\\n  need(rows[2420:]==c[:1651],'overlap 36')\\n  rows=rows[:2420]+c\\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\\n  return rows\\n prev=P('/run/e850-isp-archive-36')\\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\\n rows=add36(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\\n def add37(rows,b):\\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\\n  c=split(b,2787,4793)\\n  need(rows[2787:]==c[:1615],'overlap 37')\\n  rows=rows[:2787]+c\\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\\n  return rows\\n prev=P('/run/e850-isp-archive-37')\\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\\n rows=add37(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\\n def add38(rows,b):\\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\\n  c=split(b,3407,5461)\\n  need(rows[3407:]==c[:1387],'overlap 38')\\n  rows=rows[:3407]+c\\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\\n  return rows\\n prev=P('/run/e850-isp-archive-38')\\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\\n rows=add38(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\\n def add39(rows,b):\\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\\n  c=split(b,3825,5911)\\n  need(rows[3825:]==c[:1637],'overlap 39')\\n  rows=rows[:3825]+c\\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\\n  return rows\\n prev=P('/run/e850-isp-archive-39')\\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\\n rows=add39(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.drain(False,rows)\\n need(mon.last>=5911,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x=c.string_at(s,144)\\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\\n    y=c.string_at(ptr,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work,sink):\\n cam,ops,co,lib,color,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=5911,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   if req==1:csi_state(True)\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (4,96):samples[req]=(nv,ba)\\n   return req<=3 or sink.offer(nv)\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,96,time.monotonic_ns()+10_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==96 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n directory(base,0)\\n directory(incoming,1000)\\n need(set(p.name for p in incoming.iterdir())==set(updates),'inventory')\\n candidate.mkdir(0o700)\\n for key,pin in updates.items():\\n  raw=checked(incoming/key,pin,1000)\\n  with dest(key).open('xb') as f:need(f.write(raw)==len(raw),'stage')\\n  checked(dest(key),pin)\\n directory(candidate,0)\\n current()\\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\\ndef csi_state(active):\\n n=P('/proc/device-tree/is_sensor1@14410000')\\n need((n/'interrupt-names').read_bytes().split(b'\\\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\\n d=P('/sys/kernel/irq/139')\\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\\n if active:\\n  verify_irq(139,'4')\\n  say('CSI_ON_CPU4')\\ndef getirq():\\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\\n irq={}\\n for row in read('/proc/interrupts').splitlines():\\n  a=row.split()\\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\\n   i=int(a[0][:-1])\\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\\n   irq[i]=list(map(int,a[1:9]))\\n need(irq.keys()==routes.keys(),'irqs')\\n return irq\\ndef verify_irq(i,mode):\\n p=P('/proc/irq')/str(i)\\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\\ndef change_irq(i,mode):\\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\\n b=(mode+'\\\\n').encode('ascii')\\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\\n try:need(os.write(fd,b)==len(b),'irq_write')\\n finally:os.close(fd)\\n verify_irq(i,mode)\\n@contextmanager\\ndef split_irq(cam):\\n healthy(cam)\\n before=getirq()\\n csi_state(False)\\n for i in [*routes,139]:verify_irq(i,'0-7')\\n changed=[]\\n try:\\n  for i,(_,cpu) in routes.items():\\n   changed.append(i)\\n   change_irq(i,str(cpu))\\n  changed.append(139)\\n  change_irq(139,'4')\\n  say('IRQ_PREPARED')\\n  try:\\n   yield\\n  finally:\\n   after=getirq()\\n   csi_state(False)\\n   verify_irq(139,'4')\\n   for i,(_,cpu) in routes.items():\\n    delta=[a-b for a,b in zip(after[i],before[i])]\\n    say('IRQ',i,*delta)\\n    verify_irq(i,str(cpu))\\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\\n finally:\\n  errors=[]\\n  for i in reversed(changed):\\n   try:change_irq(i,'0-7')\\n   except BaseException as e:\\n    why(e)\\n    errors.append(i)\\n  need(not errors,'irq_restore')\\n  say('IRQ_RESTORED',len(changed))\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(6,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_6_7')\\nviewroot=P('/run/e850-isp')\\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\\nviewfiles={\\\"e850_isp_stream.py\\\":[3864,\\\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\\\"],\\\"e850-preview.py\\\":[16788,\\\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\\\"]}\\nobserver=\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n in (4,24,64):\\\\n  b=pixels(panel)\\\\n  assert panel.image.proof==b\\\\n  samples[n]=b\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\\\nassert mod['isp_status']()[0][-1][1]=='Available'\\\\ntry:mod['isp']()\\\\nfinally:\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\"\\napp=viewroot/'client-883035b2d5d94147'\\ndef stage_display():\\n current()\\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\\n for p in (viewroot,app):\\n  st=p.lstat()\\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe.py':[len(observer.encode()),sha(observer.encode())]}\\n for k,(n,h) in parts.items():\\n  p=app/k\\n  integrity(p,h)\\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\\n current()\\ndef one_view(comps,work,nonce):\\n import runpy\\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n with tx['listener'](1000) as server:\\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\\n  try:\\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\\n    with tx['Output'](client) as sink:\\n     attempt(comps,work,sink)\\n  finally:\\n   try:out,_=proc.communicate(timeout=3)\\n   except sp.TimeoutExpired:\\n    proc.terminate()\\n    out,_=proc.communicate(timeout=2)\\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\\n   report=re.search(rb'(?m)^X11 (\\\\d{1,5}) (\\\\d{1,9}) (\\\\d) (\\\\d)$',out)\\n   if report:say('DISPLAY',*map(int,report.groups()))\\n   say('VIEWER_EXIT',proc.returncode)\\n say('SENT',sink.sent)\\n need(not proc.returncode and report and 64<=sink.sent<=93,'display_output')\\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'queue'\\n work.mkdir(0o700)\\n comps=setup()\\n stage_display()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'view_requested').exists(),'already_requested')\\n with (candidate/'view_requested').open('x') as f:f.write(nonce)\\n with split_irq(cam):\\n  capture(comps,work,cam,console,nonce)\\ndef capture(comps,work,cam,console,nonce):\\n pid=os.fork()\\n if not pid:\\n  try:\\n   one_view(comps,work,nonce)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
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

### 15:54 KST 결과

86b05eb 세 슬롯에서 26쌍 47.30 fps, Xfce 13회 29.96 fps 후 3AA F36 NDONE. 다음은 이미 할당한 네 슬롯과 3AA CPU5 배치로 Xfce 96회 시험이다. F1..34 0.5285초. #5757 센서 대기 요청 고갈, #5759 내부 F36, #5761 shot mismatch, #5763 FS/FE 동시, #5764 LATE_SHOT, #5765 CheckInputCritical, F36~38 NDONE. IRQ CPU1/2/3 110/60/54, CSI CPU4, 최고 57°C, 저장 오류 0, 네 IRQ 및 suspended/0 복귀. FTDI의 is_gw13은 CPU0~3에서 실행됐다. 3AA에 CPU5, 앱에 CPU6~7을 할당하고 한 M2M 작업과 4세트 독립 DMA를 쓴다. 미사용 IRQ와 기본 마스크는 변경하지 않는다. R214 및 WSL 모의 24건과 ABI 음성 5건·로그 40건·배치 3건·IRQ 17건, COM12 37개 최대 912자·FTDI 모의 통과. ARM64 72448 B 02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4, 색 제어 모듈 7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37, 제어기 654e7d45aa15f7071ce8e6d6cd8a20cdca453fdd131a9fbd0ce96a61e9dbfc05. 실물 미실행. e850-platform-obs-537afdd0872b.json 571f7e224198d5744b97c948017b7e7782c829e6121376419db1f4e51cd1f627, e850-isp-ftdi-aajy6bng.log 2360 4671e37511a44cef690dbeeb541ac8920042ec1b8c56a85f2dd2f95f25929e30, e850-isp-observation-dc6msuj9/capture.tar 829440 eeeff8aa00a70d2b10d8e9388d98803a9e50810825a3567d3e0a71f53d9f460b, e850-platform-obs-23b558b9d7d5.json 7faef35177500cb92d982e81de8ddf95a4370f27ea425012abb42a2954fbcc2f, e850-platform-obs-4ffc8a4fa008.json da6a2bce37e3b365f1854b8aa2373f6e62974078ca0885da9857ce010a51ed11, e850-isp-history-sl068txw/prefix.kmsg 3825 5911 157391 aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810, 결합 SHA256 05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c. Xfce 개인 증거 display.json 195 538b9cf5b14d8ed175001011b4adf2882ec6c70de63fe736fd06256d1e7514d8, 4.ppm 921615 337a7e60265312e937bf3029734d8ba9f6361206bed1e2a89d6ab7a0281386c8, DISPLAY 13 RATE 29.958 MAX_MS 48.32 MEDIAN_MS 31.38.

### 개인 결과 회수 40

WSL Ubuntu · SHA256 `0bf522a0990c52d77f51de7e7638c3e3f35c0130b748fe0c09d1fe47e5bcc06f`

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
token,extent,expected='3662dce36338',839680,'60aba948cbe82b5447a25940905806fa58667fde6c10fe910d7e4c0bd2c13e8c'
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
allowed={'client.txt','timing.json','frame/4.nv12','frame/4.ba81','frame/96.nv12','frame/96.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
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

### 커널과 종료 기록 판독 40

WSL Ubuntu · SHA256 `97293eba1e13c54deaf18ba01e7c027f0655e36ae9e5e3d001e5c6610524c137`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-t032_hfw'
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

### 영상 쌍 집계 40

WSL Ubuntu · SHA256 `86c7ed8eca7828b4ba1f8794449143c7eefe2c227daff8019138fb8e2401a489`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-t032_hfw'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='60aba948cbe82b5447a25940905806fa58667fde6c10fe910d7e4c0bd2c13e8c'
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

### 상태 대조와 원문 보존 40

WSL Ubuntu · SHA256 `23c4c0fbf5cf822333e7ba2cd47b2d990fbcdc5dd3e7f6bd9494335d4b3353e8`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-40\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)","p=/proc/irq/139;echo OBS=CSI:$(cat /sys/kernel/irq/139/hwirq):$(wc -c </sys/kernel/irq/139/actions):$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\")"]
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

### 후속 이력 회수 40

WSL Ubuntu · SHA256 `ecff22daa5d4045f90c9d5486f23ce6a9005b41bd15d243ed880cec7a39f7e5b`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-40\",\"rb\").read(); assert len(r)==158173 and hashlib.sha256(r).hexdigest()==\"cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9\";f=open(\"/dev/shm/e850-history-cf8e02560d68\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-cf8e02560d68')
assert len(r)==158173 and hashlib.sha256(r).hexdigest()=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 40

WSL Ubuntu · SHA256 `0f613db04c136bbe8730e2175a48d3cff1e990dad99026f939b23c68ae37fefc`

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
def add38(rows,b):
 need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')
 c=split(b,3407,5461)
 need(rows[3407:]==c[:1387],'overlap 38')
 rows=rows[:3407]+c
 need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')
 return rows
rows=add38(rows,(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes())
def add39(rows,b):
 need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')
 c=split(b,3825,5911)
 need(rows[3825:]==c[:1637],'overlap 39')
 rows=rows[:3825]+c
 need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')
 return rows
rows=add39(rows,(d/'e850-isp-history-sl068txw/prefix.kmsg').read_bytes())
def add40(rows,b):
 need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')
 c=split(b,4260,6378)
 need(rows[4260:]==c[:1652],'overlap 40')
 rows=rows[:4260]+c
 need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')
 return rows
rows=add40(rows,(d/'e850-isp-history-10bqu56g/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=5911:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### 네 슬롯 Xfce 결과 회수

WSL Ubuntu · SHA256 `bda6895c6ad8077d6aab782edb4ef0548fa23f6ac332120aa21e626c801bd794`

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
import io,tarfile,stat,statistics
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d; cd /dev/shm/e850-x11-3662dce36338; test "$(stat -c %a.%u .)" = 700.1000; set -- display.json; for i in 4 24 64; do if test -f "$i.ppm"; then set -- "$@" "$i.ppm";fi;done; for f in "$@"; do test -f "$f" && ! test -L "$f" && test "$(stat -c %u.%h "$f")" = 1000.1 && test "$(stat -c %s "$f")" -le 921615;done; tar --format=ustar -cf - "$@"'
s.run(['sh','-n','-c',cmd],check=True)
a=ssh(cmd)
assert 0<len(a)<3000000
root=P.home()/'.local/share/e850-evidence/e850-isp-observation-t032_hfw'
assert root.is_dir() and not root.stat().st_mode&0o077
d=root/'xfce'
d.mkdir(0o700)
def sha(b):return hashlib.sha256(b).hexdigest()
with tarfile.open(fileobj=io.BytesIO(a),mode='r:') as tar:
 for f in tar:
  assert f.isfile() and f.name in ('4.ppm','24.ppm','64.ppm','display.json')
  b=tar.extractfile(f).read()
  assert len(b)==f.size
  if f.name.endswith('.ppm'):assert len(b)==921615 and b.startswith(b'P6\n640 480\n255\n')
  with (d/f.name).open('xb') as z:z.write(b)
  assert sha((d/f.name).read_bytes())==sha(b)
  print(f.name,len(b),sha(b))
ts=json.loads((d/'display.json').read_bytes())
capture=json.loads((root/'timing.json').read_bytes())
assert all(type(t)is int and (not i or ts[i-1]<t) for i,t in enumerate(ts))
if len(ts)>=2:
 assert capture[3][2]<=ts[0]
 dt=[(b-a)/1e6 for a,b in zip(ts,ts[1:])]
 print('DISPLAY',len(ts),'RATE',round(1000/statistics.mean(dt),3),'MAX_MS',round(max(dt),2),'MEDIAN_MS',round(statistics.median(dt),2))
PY
```

### 기존 출력에서 색 편차와 제어 후보 대조

WSL Ubuntu · SHA256 `068fc827f636e3d207739e1d52768507cd7ea72a7d09a687bb6d61806b99d78f`

```bash
python3 -IB - <<'PY'
import hashlib,runpy,statistics as s
from pathlib import Path as P
m=runpy.run_path('tools/desktop/e850_ov5647_color.py')
src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
for k in (3000,4000,4700,5300,6500):
 c=m['reference_color'](src,k)
 print(k,tuple(round(x,4) for x in c.gains),hashlib.sha256(bytes(c)).hexdigest()[:10])
d=P.home()/'.local/share/e850-evidence'
for folder,k in (('e850-isp-observation-cbbubesq','12'),('e850-isp-observation-tetjwdv6','4'),('e850-isp-observation-dc6msuj9','4')):
 p=d/folder/'frame'
 y=(p/(k+'.nv12')).read_bytes()
 raw=(p/(k+'.ba81')).read_bytes()
 print(folder,k)
 for l,t,r,b in [(180,36,284,86),(100,298,225,316),(241,150,332,182)]:
  indices=[640*j+i for j in range(t,b,2) for i in range(l,r,2) if 90<=y[640*j+i]<=220]
  if len(indices)<10:continue
  v=[s.median(raw[j+i] for i in indices) for j in (0,1,640,641)]
  a=[s.median(y[(i//1280)*640+i%640+307200+j] for i in indices) for j in (0,1)]
  print(l,t,len(indices),v,a)
PY
```

### 실제 X11에서 기동·픽셀 일치와 종료만 분리 검증

WSL Ubuntu · SHA256 `9e365af14b0835ed0308c55b7cc67d3857b954331d44df6911b5a8b4fdcff10b`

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
 if r.returncode or r.stderr:
  import re
  print('return',r.returncode,'bytes',len(r.stderr),'lines',re.findall(rb'line (\d+)',r.stderr),'failures',re.findall(rb'(?m)^(\w+Error|\w+Exception)',r.stderr))
  print('trace',re.findall(rb'(?:AssertionError|FileNotFoundError|PermissionError|TclError|TypeError|NameError|ValueError|OSError): [^\n]{0,80}',r.stderr)[:2])
  print(r.stdout[-140:])
  raise RuntimeError('GUI check')
 return r.stdout
import shlex
target="import sys,os,time,hashlib,json,socket,threading,tkinter as tk,runpy,ctypes as c\nfrom pathlib import Path as P\nassert os.geteuid()==os.getegid()==1000\nassert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode()).hexdigest()=='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\ndef safe():\n assert int(P('/sys/fs/ext4/mmcblk0p24/errors_count').read_text())==0\n for d in ('14430000.exynos_is','14410000.is_sensor1'):\n  assert (P('/sys/bus/platform/devices')/d/'power/runtime_status').read_text().strip()=='suspended'\n z=list(P('/sys/class/thermal').glob('thermal_zone[0-9]*'))\n assert len(z)==3\n for p in z:\n  t=int((p/'temp').read_text())\n  assert 5000<=t<76000 and t!=10000 and (p/'mode').read_text().strip()=='enabled'\nsafe()\nrt=P('/run/e850-desktop-e850')\nos.environ.update(DISPLAY=':90',XAUTHORITY=str(rt/'Xauthority'),HOME=str(rt/'workspace'),XDG_RUNTIME_DIR=str(rt))\napp=P('/run/e850-isp/client-883035b2d5d94147')\nassert hashlib.sha256((app/'e850-preview.py').read_bytes()).hexdigest()=='c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015'\nassert hashlib.sha256((app/'e850-nv12.so').read_bytes()).hexdigest()=='9e2bc92b0253e297107711e8ec131f342a47bdd40675bda5afe24bf5ab6fbeda'\nlib=c.CDLL('libX11.so.6')\nptr=c.c_void_p\ndef fn(name,restype,*args):\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\nop=fn('XOpenDisplay',ptr,c.c_char_p)\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\ndispose=fn('XDestroyImage',c.c_int,ptr)\nclose=fn('XCloseDisplay',c.c_int,ptr)\nclass XImage(c.Structure):\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\ndef pixels(panel):\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\n d=op(None)\n assert d\n try:\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\n  assert p\n  try:\n   x=XImage.from_address(p)\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\n   b=c.string_at(x.data,x.stride*x.height)\n   rgb=bytearray(640*480*3)\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\n   return b'P6\\n640 480\\n255\\n'+bytes(rgb)\n  finally:dispose(p)\n finally:close(d)\nframes=[]\nsamples={}\nmissed={}\noriginal=tk.Tk.update_idletasks\nphoto=tk.PhotoImage.__init__\ndef newphoto(self,*a,**kw):\n photo(self,*a,**kw)\n self.proof=kw.get('data')\ndef update(window):\n original(window)\n assert window.title()=='OV5647 ISP'\n panel,=window.winfo_children()\n frames.append(time.monotonic_ns())\n n=len(frames)\n if n in (4,16,24,40,64):\n  # Round trip on Tk's own connection before the second X connection reads.\n  window.winfo_pointerxy()\n  b=pixels(panel)\n  samples[n]=b\n  safe()\n  if panel.image.proof!=b:missed[n]=panel.image.proof\ntk.PhotoImage.__init__=newphoto\ntk.Tk.update_idletasks=update\n\nmod=runpy.run_path(str(app/'e850-preview.py'))\nfnc=mod['convert_frame'](app,False)\nr,w=socket.socketpair()\ndef write():\n with w:\n  w.settimeout(2)\n  for n in range(67):\n   img=bytes(range(24+n,184+n))*1920+bytes([120+n//8,127])*76800\n   w.sendall(img)\nthread=threading.Thread(target=write)\nthread.start()\nwith r:q=mod['view'](r.fileno(),fnc,'OV5647 ISP')\nthread.join()\nsafe()\nprint('TEST_ONLY_X11',q,len(samples),len(missed),len(set(samples.values())))\nassert q==67 and len(samples)==5 and not missed and len(set(samples.values()))==5"
compile(target,'test_x11','exec')
for n in range(67):assert len(bytes(range(24+n,184+n))*1920+bytes([120+n//8,127])*76800)==460800
print(ssh('python3 -IB -',target.encode()).decode('ascii'))
PY
```

### 192개 모의 요청과 사용자 종료

WSL Ubuntu · SHA256 `1c907dce45931a7009165f9e28ee619fe6bd21103dcc665db7590d49b7878868`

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
q0=P('/tmp/e850-isp-stream-oe6imey_/host-mock.so')
assert hashlib.sha256(q0.read_bytes()).hexdigest()=='c9b7cf3d818969b39d82cbe6ac723cccb13f6de41ac9a716379734703ab534fb'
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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=6378,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=6378,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,192):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,192,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==192 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\nmissed={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  # Round trip on Tk's own connection before the second X connection reads.\\n  window.winfo_pointerxy()\\n  b=pixels(panel)\\n  samples[n]=b\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in missed.items():\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\n print('X11_UNMATCHED',len(missed),flush=True)\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\nif missed:raise RuntimeError('X11 frame discrepancy')\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n obs=app/'observe-sync.py'\n need(sha(observer.encode())=='ffdeaa321af6159e77ece0aef03cc29e66b8c1f6af895a850fe24bf519ea8562','observer')\n with obs.open('xb') as f:need(f.write(observer.encode())==len(observer.encode()),'observation_code')\n os.chown(obs,0,1000)\n obs.chmod(0o640)\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=189,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'sync'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'sync_requested').exists(),'already_requested')\n with (candidate/'sync_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
g.update(csi_state=lambda active:None,tail=lambda *a:None,healthy=lambda cam:None,attach=lambda *a:mon,origin=lambda:kind!='gate',param=param,fw=root/'fw',setpath=setpath,read=fakeval)
for n in (0,1,2,3,5):
 with patch.object(lib,'e850_preview_depth',return_value=n):
  try:
   with m._bind_preview(lib,lambda:None,1,m.reference_color(src,4700),(m._Pair*12)()):raise AssertionError
  except ValueError as e:assert 'ABI' in str(e)
print('ABI_OK',5)
for index,kind in enumerate(['normal','close','gap','heat']):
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
 lib.reset_mock({**{"bad_ss1":130,"bad_31p":131,"p31_leader":132,"m0p_leader":133,"bad_m0p_index":134,"bad_i0s":135,"other_image":136,"i0s_error":137,"dmareuse":140},'interruption':120,'hup':121,'badfd':122,'bad_m0p':123,'wrong_event':124,'qerr31':125,'qerrisp':126,'empty':127,'contradict':128,'qfail':129,**{"duplicate_frame":103,"stale_meta":104,"reuse":105,"aux_start":106,"aux_end":107,"output_start":25,"output_end":32,"stop":26,"stopqueue":27,"q_m0p":111,"q_p31":112,"q_ss1":113,"q_i0s":114},'fmtbad':38,'seed1':101,'seed2':102,'frame':6,'flash':8}.get(kind,0),5 if kind=='fmtfail' else 0)

 if kind=='prior':(q/'prior').touch()
 before=sorted(os.listdir('/proc/self/fd'))
 with ExitStack() as stack:
  rd,wr=os.pipe2(os.O_NONBLOCK|os.O_CLOEXEC)
  stack.callback(os.close,rd);stack.callback(os.close,wr)
  mon=cam.Monitor(rd);mon.last=6378
  for target,name,val in [(P,'lstat',lst),(P,'read_text',readtext),(os,'fstat',lambda fd:st(3 if kind=='changed' and fd==214 else fd) if fd in opened else fstat(fd)),(os,'open',fakeopen),(os,'close',fakeclose),(m.fcntl,'ioctl',fakealloc),(m,'_allocate_plane',record)]:
   stack.enter_context(patch.object(target,name,val))
  try:
   import socket,threading
   wire=module('e850_isp_stream')
   received=[]
   def reader():
    data=bytearray()
    while part:=client.recv(8192):
     data.extend(part)
     if len(data)>=wire.SIZE:
      received.append((data[0],len(data[:wire.SIZE])))
      del data[:wire.SIZE]
    assert not data
   srv,client=socket.socketpair()
   with srv,client:
    thread=threading.Thread(target=reader)
    thread.start()
    try:
     with wire.Output(srv) as sink:
      if kind=='close':sink.offer=lambda nv:False
      g['attempt']((cam,{},m,lib,color,render),q,sink)
    finally:
     srv.shutdown(socket.SHUT_WR)
     thread.join(2)
     assert not thread.is_alive()
   assert len(received)==sink.sent and 0<sink.sent<=189 and received[-1]==(191,wire.SIZE)
   assert sorted(set(received))==received and received[0][0]>=3
   print('SENT',sink.sent)
  except (OSError,RuntimeError,ValueError) as e:
   if kind=='close':assert lib.frames()==7 and lib.checked() and lib.state()==1
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(192)]
   assert lib.waited()>=768 and lib.deferred()==384 and lib.checked()==1 and lib.frames()==192 and lib.state()==1
   for r in [4,192]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(192-1)
 assert not planes and sorted(os.listdir('/proc/self/fd'))==before and closed==opened[::-1],kind
 assert param.read_bytes()==b'/lib/firmware\n' and cam.PRINTK.read_text()=='8 4 1 7'
 if kind=='normal':assert lib.format_ready()==107
 if kind in ('fmtbad','fmtfail'):
  r=json.loads((q/'session.json').read_text())
  assert r['node']==0 and r['op']&255==5 and r['started']==r['allocated']==0 and lib.commands()==5
  assert lib.format_ready()==(101 if kind=='fmtbad' else 1)
 if kind=='gate':assert not opened
 if kind in ["duplicate_frame","stale_meta","reuse","aux_start","aux_end","output_start","output_end","stop","stopqueue","q_m0p","q_p31","q_ss1","q_i0s"] and kind not in ('stopqueue','stop','aux_end','output_end'):
  assert lib.frames()<=3,kind
 if kind in ["bad_ss1","bad_31p","p31_leader","m0p_leader","bad_m0p_index","bad_i0s","other_image","i0s_error","dmareuse"]:assert lib.frames()<=2 and lib.state()==1
 if kind=='frame':assert json.loads((q/'session.json').read_text())['ended']==1
print('PAIR_OK',index+1,root)
PY
```

### 네 슬롯 시험 이후 원본 로그와 IRQ 복구

WSL Ubuntu · SHA256 `1c96439de8bc843ea046a329b9e88593c9ecc952c234dd125a7645678c018a90`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=6378,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=6378,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,192):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,192,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==192 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\nmissed={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  # Round trip on Tk's own connection before the second X connection reads.\\n  window.winfo_pointerxy()\\n  b=pixels(panel)\\n  samples[n]=b\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in missed.items():\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\n print('X11_UNMATCHED',len(missed),flush=True)\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\nif missed:raise RuntimeError('X11 frame discrepancy')\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n obs=app/'observe-sync.py'\n need(sha(observer.encode())=='ffdeaa321af6159e77ece0aef03cc29e66b8c1f6af895a850fe24bf519ea8562','observer')\n with obs.open('xb') as f:need(f.write(observer.encode())==len(observer.encode()),'observation_code')\n os.chown(obs,0,1000)\n obs.chmod(0o640)\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=189,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'sync'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'sync_requested').exists(),'already_requested')\n with (candidate/'sync_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
hist5=(d/'e850-isp-history-16on7j5_/prefix.kmsg').read_bytes()
msgs+=[split(hist5)[n-2787].split(b';',1)[1].strip() for n in []]
hist6=(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes()
msgs+=[split(hist6)[n-3407].split(b';',1)[1].strip() for n in [5329,5330,5331]]
hist7=(d/'e850-isp-history-sl068txw/prefix.kmsg').read_bytes()
msgs+=[split(hist7)[n-3825].split(b';',1)[1].strip() for n in [5765,5766,5767]]
hist8=(d/'e850-isp-history-10bqu56g/prefix.kmsg').read_bytes()
msgs+=[split(hist8)[n-4260].split(b';',1)[1].strip() for n in []]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4',b'corrupt5',b'corrupt6',b'corrupt7',b'corrupt8']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist8)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'6380' if msg==b'gap' else b'6379')+b',234,-;'+msg+b'\n']
  def read(*a):
   if not test:raise BlockingIOError()
   return test.pop(0)
  def contents(path):
   if str(path)=='/run/e850-isp-archive-33':return hist+(b'!' if msg==b'corrupt' else b'')
   if str(path)=='/run/e850-isp-archive-34':return hist2+(b'!' if msg==b'corrupt2' else b'')
   if str(path)=='/run/e850-isp-archive-35':return hist3+(b'!' if msg==b'corrupt3' else b'')
   if str(path)=='/run/e850-isp-archive-36':return hist4+(b'!' if msg==b'corrupt4' else b'')
   if str(path)=='/run/e850-isp-archive-37':return hist5+(b'!' if msg==b'corrupt5' else b'')
   if str(path)=='/run/e850-isp-archive-38':return hist6+(b'!' if msg==b'corrupt6' else b'')
   if str(path)=='/run/e850-isp-archive-39':return hist7+(b'!' if msg==b'corrupt7' else b'')
   if str(path)=='/run/e850-isp-archive-40':return hist8+(b'!' if msg==b'corrupt8' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==6379
   except RuntimeError as e:assert i>=2;print(i,str(e)[:28])
   else:assert i<2
import os
for i,aff in enumerate([[set(range(8)),set(range(6,8))],[{0}],[set(range(8)),{1}]]):
 with patch.object(os,'sched_getaffinity',side_effect=aff),patch.object(os,'sched_setaffinity') as ss:
  try:outer['placement']()
  except RuntimeError as e:assert i and str(e) in ('affinity','affinity_read')
  else:assert i==0
  if i!=1:ss.assert_called_once_with(0,set(range(6,8)))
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
  assert v=='0-7' or int(v)=={131:5,133:2,135:3,139:4}[i]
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
    assert modes=={131:'5',133:'2',135:'3',139:'4'}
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

### X11 확인을 분리한 192회 연속 촬영

WSL Ubuntu · SHA256 `4338ca3bd91afa70cc7f683197f229703adc2026c1690c5532ba7c8e74c5e9f8`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+75\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"]}\\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\\ncandidate=base/'stream-39bb57f2b9da48bb'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n def add36(rows,b):\\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\\n  c=split(b,2420,4401)\\n  need(rows[2420:]==c[:1651],'overlap 36')\\n  rows=rows[:2420]+c\\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\\n  return rows\\n prev=P('/run/e850-isp-archive-36')\\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\\n rows=add36(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\\n def add37(rows,b):\\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\\n  c=split(b,2787,4793)\\n  need(rows[2787:]==c[:1615],'overlap 37')\\n  rows=rows[:2787]+c\\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\\n  return rows\\n prev=P('/run/e850-isp-archive-37')\\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\\n rows=add37(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\\n def add38(rows,b):\\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\\n  c=split(b,3407,5461)\\n  need(rows[3407:]==c[:1387],'overlap 38')\\n  rows=rows[:3407]+c\\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\\n  return rows\\n prev=P('/run/e850-isp-archive-38')\\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\\n rows=add38(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\\n def add39(rows,b):\\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\\n  c=split(b,3825,5911)\\n  need(rows[3825:]==c[:1637],'overlap 39')\\n  rows=rows[:3825]+c\\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\\n  return rows\\n prev=P('/run/e850-isp-archive-39')\\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\\n rows=add39(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\\n def add40(rows,b):\\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\\n  c=split(b,4260,6378)\\n  need(rows[4260:]==c[:1652],'overlap 40')\\n  rows=rows[:4260]+c\\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\\n  return rows\\n prev=P('/run/e850-isp-archive-40')\\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\\n rows=add40(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.drain(False,rows)\\n need(mon.last>=6378,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x=c.string_at(s,144)\\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\\n    y=c.string_at(ptr,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work,sink):\\n cam,ops,co,lib,color,render=comps\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=6378,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   if req==1:csi_state(True)\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (4,192):samples[req]=(nv,ba)\\n   return req<=3 or sink.offer(nv)\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,192,time.monotonic_ns()+10_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==192 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\\n directory(base,0)\\n directory(candidate,0)\\n for key,pin in updates.items():checked(dest(key),pin)\\n current()\\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\\ndef csi_state(active):\\n n=P('/proc/device-tree/is_sensor1@14410000')\\n need((n/'interrupt-names').read_bytes().split(b'\\\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\\n d=P('/sys/kernel/irq/139')\\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\\n if active:\\n  verify_irq(139,'4')\\n  say('CSI_ON_CPU4')\\ndef getirq():\\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\\n irq={}\\n for row in read('/proc/interrupts').splitlines():\\n  a=row.split()\\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\\n   i=int(a[0][:-1])\\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\\n   irq[i]=list(map(int,a[1:9]))\\n need(irq.keys()==routes.keys(),'irqs')\\n return irq\\ndef verify_irq(i,mode):\\n p=P('/proc/irq')/str(i)\\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\\ndef change_irq(i,mode):\\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\\n b=(mode+'\\\\n').encode('ascii')\\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\\n try:need(os.write(fd,b)==len(b),'irq_write')\\n finally:os.close(fd)\\n verify_irq(i,mode)\\n@contextmanager\\ndef split_irq(cam):\\n healthy(cam)\\n before=getirq()\\n csi_state(False)\\n for i in [*routes,139]:verify_irq(i,'0-7')\\n changed=[]\\n try:\\n  for i,(_,cpu) in routes.items():\\n   changed.append(i)\\n   change_irq(i,str(cpu))\\n  changed.append(139)\\n  change_irq(139,'4')\\n  say('IRQ_PREPARED')\\n  try:\\n   yield\\n  finally:\\n   after=getirq()\\n   csi_state(False)\\n   verify_irq(139,'4')\\n   for i,(_,cpu) in routes.items():\\n    delta=[a-b for a,b in zip(after[i],before[i])]\\n    say('IRQ',i,*delta)\\n    verify_irq(i,str(cpu))\\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\\n finally:\\n  errors=[]\\n  for i in reversed(changed):\\n   try:change_irq(i,'0-7')\\n   except BaseException as e:\\n    why(e)\\n    errors.append(i)\\n  need(not errors,'irq_restore')\\n  say('IRQ_RESTORED',len(changed))\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(6,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_6_7')\\nviewroot=P('/run/e850-isp')\\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\\nviewfiles={\\\"e850_isp_stream.py\\\":[3864,\\\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\\\"],\\\"e850-preview.py\\\":[16788,\\\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\\\"]}\\nobserver=\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\nmissed={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n in (4,24,64):\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\n  window.winfo_pointerxy()\\\\n  b=pixels(panel)\\\\n  samples[n]=b\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\\\nassert mod['isp_status']()[0][-1][1]=='Available'\\\\ntry:mod['isp']()\\\\nfinally:\\\\n for n,b in missed.items():\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\"\\napp=viewroot/'client-883035b2d5d94147'\\ndef stage_display():\\n current()\\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\\n for p in (viewroot,app):\\n  st=p.lstat()\\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\\n obs=app/'observe-sync.py'\\n need(sha(observer.encode())=='ffdeaa321af6159e77ece0aef03cc29e66b8c1f6af895a850fe24bf519ea8562','observer')\\n with obs.open('xb') as f:need(f.write(observer.encode())==len(observer.encode()),'observation_code')\\n os.chown(obs,0,1000)\\n obs.chmod(0o640)\\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\\n for k,(n,h) in parts.items():\\n  p=app/k\\n  integrity(p,h)\\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\\n current()\\ndef one_view(comps,work,nonce):\\n import runpy\\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n with tx['listener'](1000) as server:\\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\\n  try:\\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\\n    with tx['Output'](client) as sink:\\n     attempt(comps,work,sink)\\n  finally:\\n   try:out,_=proc.communicate(timeout=3)\\n   except sp.TimeoutExpired:\\n    proc.terminate()\\n    out,_=proc.communicate(timeout=2)\\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\\n   report=re.search(rb'(?m)^X11 (\\\\d{1,5}) (\\\\d{1,9}) (\\\\d) (\\\\d)$',out)\\n   if report:say('DISPLAY',*map(int,report.groups()))\\n   say('VIEWER_EXIT',proc.returncode)\\n say('SENT',sink.sent)\\n need(not proc.returncode and report and 64<=sink.sent<=189,'display_output')\\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'sync'\\n work.mkdir(0o700)\\n comps=setup()\\n stage_display()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'sync_requested').exists(),'already_requested')\\n with (candidate/'sync_requested').open('x') as f:f.write(nonce)\\n with split_irq(cam):\\n  capture(comps,work,cam,console,nonce)\\ndef capture(comps,work,cam,console,nonce):\\n pid=os.fork()\\n if not pid:\\n  try:\\n   one_view(comps,work,nonce)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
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

### 15:59 KST 결과

6aa7acc 네 슬롯에서 46쌍 48.98 fps, 24회 표시 중 픽셀 비교 예외로 조기 종료. 커널 신규 결함 0, CSI 63/63, ISP·MCS 61/61. X11 동기화 수정 후 실제 Xfce 시험 패턴 67장·표본 5장 통과. 다음은 ISP 192회다. 최고 58°C, CAM 690000→650000, 3AA CPU5, IRQ 190/103/98, 정상 복귀. 앱 화면 4번째는 일치, 24번째는 비교 실패했고 최초 구현은 비교에 실패한 픽셀을 남기지 않았다. 동기화 영향은 가설이다. R215 변경 코드 ffdeaa321af6159e77ece0aef03cc29e66b8c1f6af895a850fe24bf519ea8562, 제어기 43cf2e7b5659455f9464ade9a69452dca45a20817567946989e8c02886e70b46. 비카메라 분리 시험 초기 stderr 436 B의 원인은 정수 범위였다. 192개 모의 DMA 및 ABI 5·정상/종료/로그 누락/고온 4건, 과거 오류 48건 원본 한정, 회귀 41건·배치 3·IRQ 17건, COM12 39개 최대 912자·FTDI 모의 통과. WSL 기존 3ef8aab F35의 ROI (180,36) 104×50에서 Y 90..220 표본의 UV 중앙값 140/157. 촬영 초기에 같은 영역은 U 98~125로 변한다. 표준 색표는 없으며 색 정확도 판정은 보류한다. e850-platform-obs-3662dce36338.json 64c08006be9de49e31a0a4d6be8e5ddbd719ca638e4bfea8c1f9703b6ee4c94f, e850-isp-ftdi-5p2ziaxd.log 2028 ae6d4af4d32ada1a2632afc453828c0774ca8e82824446f36ba39153a7987eae, e850-isp-observation-t032_hfw/capture.tar 839680 60aba948cbe82b5447a25940905806fa58667fde6c10fe910d7e4c0bd2c13e8c, e850-platform-obs-46acfe39bd55.json 9f6ae8652c2587cf490cf789b3aaadbd08a7a6de4b9f38c739c0031d3b1586e6, e850-platform-obs-813269b98f01.json 918ff2b847936a633ceb1178877cee485c4e22572d2aea2c617921445b6a791f, e850-isp-history-10bqu56g/prefix.kmsg 4260 6378 158173 cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9, 결합 SHA256 c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac. Xfce 개인 증거 display.json 360 448ed02a27fdfdc1d32ab9503e1de8f861d12cd38e2be8d5dbc3747c541bb240, 4.ppm 921615 bcb77f2962ec31f524144b1f192cb0e7f27fff4f82c38b5c292d7cdba92deb53, DISPLAY 24 RATE 32.266 MAX_MS 69.28 MEDIAN_MS 27.53.

### 개인 결과 회수 41

WSL Ubuntu · SHA256 `6681c66016b9c045937e7afbe5e5ba548b507ebc8ccc0758a33bf5d9b7437ba6`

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
token,extent,expected='112a27ba6774',1669120,'fd31da66f35ea00a18213ed908a1a8dd9c06aaf100e3f09fb8e424fa91ec7361'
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
allowed={'client.txt','timing.json','frame/4.nv12','frame/4.ba81','frame/192.nv12','frame/192.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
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

### 커널과 종료 기록 판독 41

WSL Ubuntu · SHA256 `4dd40d7f35114a0a1142531a1146a9af3e9c2a0cdbd506da7127698d2cbd600d`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-oqzcg0n3'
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

### 영상 쌍 집계 41

WSL Ubuntu · SHA256 `a3690de20048ae553fdfe62f9e4a3977e8bbb62de7607561387eac04085a7a77`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-oqzcg0n3'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='fd31da66f35ea00a18213ed908a1a8dd9c06aaf100e3f09fb8e424fa91ec7361'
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

### 상태 대조와 원문 보존 41

WSL Ubuntu · SHA256 `f3ab4e67820cb6be9bf8b98b44ebae3c6216d9f5353d55d6bfc96619ed53ca13`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-41\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)","p=/proc/irq/139;echo OBS=CSI:$(cat /sys/kernel/irq/139/hwirq):$(wc -c </sys/kernel/irq/139/actions):$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\")"]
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

### 후속 이력 회수 41

WSL Ubuntu · SHA256 `7d0e2bf57d47bac55e4484e18005e4c096709c7091b167ce524e28c16bf75a97`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-41\",\"rb\").read(); assert len(r)==157456 and hashlib.sha256(r).hexdigest()==\"12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f\";f=open(\"/dev/shm/e850-history-12bbe014bcc6\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-12bbe014bcc6')
assert len(r)==157456 and hashlib.sha256(r).hexdigest()=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 41

WSL Ubuntu · SHA256 `bb775424440a2a09b8dfb81215499fb148de96ca9bf5b31f404adbc1f404bdb8`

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
def add38(rows,b):
 need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')
 c=split(b,3407,5461)
 need(rows[3407:]==c[:1387],'overlap 38')
 rows=rows[:3407]+c
 need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')
 return rows
rows=add38(rows,(d/'e850-isp-history-e_ytk0qh/prefix.kmsg').read_bytes())
def add39(rows,b):
 need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')
 c=split(b,3825,5911)
 need(rows[3825:]==c[:1637],'overlap 39')
 rows=rows[:3825]+c
 need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')
 return rows
rows=add39(rows,(d/'e850-isp-history-sl068txw/prefix.kmsg').read_bytes())
def add40(rows,b):
 need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')
 c=split(b,4260,6378)
 need(rows[4260:]==c[:1652],'overlap 40')
 rows=rows[:4260]+c
 need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')
 return rows
rows=add40(rows,(d/'e850-isp-history-10bqu56g/prefix.kmsg').read_bytes())
def add41(rows,b):
 need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')
 c=split(b,5046,7288)
 need(rows[5046:]==c[:1333],'overlap 41')
 rows=rows[:5046]+c
 need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')
 return rows
rows=add41(rows,(d/'e850-isp-history-au_nlt_i/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=6378:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### 개인 표본과 실제 창 표시 간격 보존

WSL Ubuntu · SHA256 `6105525b8db0d902921a5c2e5d21c8af0d05c5d6a0a6778b3f38fe1574f8c4ea`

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
import io,tarfile,stat,statistics
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d; cd /dev/shm/e850-x11-112a27ba6774; test "$(stat -c %a.%u .)" = 700.1000; set -- display.json; for i in 4 24 64; do for ext in ppm expected; do if test -f "$i.$ext"; then set -- "$@" "$i.$ext";fi;done;done; for f in "$@"; do test -f "$f" && ! test -L "$f" && test "$(stat -c %u.%h "$f")" = 1000.1 && test "$(stat -c %s "$f")" -le 921615;done; tar --format=ustar -cf - "$@"'
s.run(['sh','-n','-c',cmd],check=True)
a=ssh(cmd)
assert 0<len(a)<6000000
root=P.home()/'.local/share/e850-evidence/e850-isp-observation-oqzcg0n3'
assert root.is_dir() and not root.stat().st_mode&0o077
d=root/'xfce'
d.mkdir(0o700)
def sha(b):return hashlib.sha256(b).hexdigest()
with tarfile.open(fileobj=io.BytesIO(a),mode='r:') as tar:
 for f in tar:
  assert f.isfile() and f.name in ('4.ppm','24.ppm','64.ppm','4.expected','24.expected','64.expected','display.json')
  b=tar.extractfile(f).read()
  assert len(b)==f.size
  if f.name.endswith(('.ppm','.expected')):assert len(b)==921615 and b.startswith(b'P6\n640 480\n255\n')
  with (d/f.name).open('xb') as z:z.write(b)
  assert sha((d/f.name).read_bytes())==sha(b)
  print(f.name,len(b),sha(b))
ts=json.loads((d/'display.json').read_bytes())
capture=json.loads((root/'timing.json').read_bytes())
assert all(type(t)is int and (not i or ts[i-1]<t) for i,t in enumerate(ts))
if len(ts)>=2:
 assert capture[3][2]<=ts[0]
 dt=[(b-a)/1e6 for a,b in zip(ts,ts[1:])]
 print('DISPLAY',len(ts),'RATE',round(1000/statistics.mean(dt),3),'MAX_MS',round(max(dt),2),'MEDIAN_MS',round(statistics.median(dt),2))
PY
```

### 관측 장면의 31P와 NV12, Xfce 변환 색 차이 비교

WSL Ubuntu · SHA256 `e6eb02a6380c59e8dce43364e858342461b88fc3b9e692b3d003b67f0fe640f4`

```bash
python3 -IB - <<'PY'
import hashlib,runpy,statistics as s
from pathlib import Path as P
m=runpy.run_path('tools/desktop/e850_ov5647_color.py')
src=P('/tmp/e850-color-bVjudNUM/ov5647.json')
for k in (3000,4000,4700,5300,6500):
 c=m['reference_color'](src,k)
 print(k,tuple(round(x,4) for x in c.gains),hashlib.sha256(bytes(c)).hexdigest()[:10])
d=P.home()/'.local/share/e850-evidence'
for folder,k in [('e850-isp-observation-oqzcg0n3','192')]:
 p=d/folder/'frame'
 y=(p/(k+'.nv12')).read_bytes()
 raw=(p/(k+'.ba81')).read_bytes()
 print(folder,k)
 for l,t,r,b in [(180,36,284,86),(111,72,175,110),(280,62,354,96),(75,135,162,160),(266,104,308,182),(239,114,292,198)]:
  indices=[640*j+i for j in range(t,b,2) for i in range(l,r,2) if 90<=y[640*j+i]<=220]
  if len(indices)<10:continue
  v=[s.median(raw[j+i] for i in indices) for j in (0,1,640,641)]
  a=[s.median(y[(i//1280)*640+i%640+307200+j] for i in indices) for j in (0,1)]
  rgb=(P('/tmp/e850-isp-view-j8jjrwfs')/(k+'.ppm')).read_bytes()[15:]
  med=[s.median(rgb[3*i+j] for i in indices) for j in range(3)]
  print(l,t,len(indices),v,a,med)
PY
```

### 16:03 KST 결과

188c786에서 하드웨어 ISP 192/192쌍과 Xfce 134회, X11 3장 픽셀 대조·종료 통과. 4초 실측이며 상시 설치 전이다. 다음은 장시간 안정성, 색 편차, 유선 PC의 실제 원격 표시와 아이콘 통합이다. 192개 F1..248, 3.970533초 48.10 fps. 첫 3개 제외 189개 송신, X11 134개 3.848604초 34.558 fps, 중앙 26.24 ms 최대 62.74 ms. 다른 3장 전부 표시 RGB와 일치했다. CSI 및 3AA FS/FE 251, ISP 및 MCS FS/FE 248, IRQ 754/454/384, 신규 결함 0, 최고 61°C, 센서·코어 suspended/0, CAM 650000, IRQ 4개·경로 복구. 4번 Y 62.58, 192번 168.56. F248 BA81 SHA256 2efdf05ea5f7c57bc9dc957e2f33125fc16346e5a680ab4f49b1eafd3119f71a, NV12 8316e2712bc296cb21abdd02da4710b15af15467418fe2c03c9089eda20a8fa4. (180,36) 영역의 2×2 중앙값 B/G/G/R 196/183/182/209와 RGB 234/186/219로 적·청 우세가 관측됐다. 표준 색표 측정값이 아니다. e850-platform-obs-112a27ba6774.json d023ca5a11db35188bcf8d6764693bc5a2d693c2482c7d6982ac9a6b0c0e1871, e850-isp-ftdi-d_9wlutn.log 6242 79f677d9f2599412700db665d62d26495d63dd4b95ba01fb869d367906bfadc3, e850-isp-observation-oqzcg0n3/capture.tar 1669120 fd31da66f35ea00a18213ed908a1a8dd9c06aaf100e3f09fb8e424fa91ec7361, e850-platform-obs-da7e231785d6.json 46ae76f87f9606d945c851688c4ed260d112ae9079adf34c5073c0f32b9d8167, e850-platform-obs-459d3b8a343e.json d834fd02dff8bfae3a03a177a1ee9e268b7dafe4fc16738781c83373280f4934, e850-isp-history-au_nlt_i/prefix.kmsg 5046 7288 157456 12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f, 결합 SHA256 ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c. Xfce 개인 증거 display.json 2010 4fdf0c2dc7589929f82d1342486055c4028b6c802a5a04bd689837c6b1f37544, 4.ppm 921615 f3ea8a93fb7690f41a873c7f0b2b3da651395d9f8d9f7b8bbe6ac78b514b7cf4, 24.ppm 921615 59ab962d34b504a71a6921080f113367d63e62f1a4207c972ef0ec961f1a5386, 64.ppm 921615 38189b6841788fa03b9e3aabdab5dabcbb509b8a98a29425e8fee446b93c91df, DISPLAY 134 RATE 34.558 MAX_MS 62.74 MEDIAN_MS 26.24.

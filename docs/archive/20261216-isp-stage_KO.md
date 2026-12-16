# 하드웨어 ISP 후보의 실제 Debian 배치 준비

a038a6b 이후. [전면 후보](20261216-isp-front_KO.md), [복구 부팅](20261216-reset-prep_KO.md)을 사용한다. 실행 중 모듈 제거와 저장 부팅 파일 덮어쓰기는 하지 않는다. 아래 기록은 특정 부팅에서만 사용한 실험 코드다.

### 현재 기동 및 의존성

WSL Ubuntu · SHA256 `2e48e3787b0029db577977e3558c15239fae821428405c7992b43c7e75866c41`

```bash
python3 -I - pair live <<'PY'
from pathlib import Path
import base64,re,subprocess,sys
doc=Path('docs/archive/20261216-isp-tuning_KO.md').read_text()
ps=doc.split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:11]
assert ps[-1].startswith('$rc=')
target='\n'.join(doc.split('### 대상 Linux 셸 3\n\n')[1].split('\n')[1:4]).replace('f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846','a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a')+r'''
test "$(cat /sys/class/net/wlan0/carrier)" = 1
echo LOG=udc_$(tr ' ' _ </sys/class/udc/13600000.dwc3/state)
echo LOG=speed_$(cat /sys/class/udc/13600000.dwc3/current_speed)
echo LOG=usb_service_$(systemctl is-active serial-getty@ttyGS0.service || true)
python3 -I - <<'END' 2>&1
from pathlib import Path as P
import subprocess as s,os,re
def report(key,val):print("LOG="+key+"_"+str(val))
import hashlib,shutil
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*a):return s.run(a,stdout=s.PIPE,stderr=s.DEVNULL,text=True,timeout=5)
for n in ['fimc_is','is_cis_ov5647']:
 d=P('/sys/module')/n
 report(n,'-'.join((d/x).read_text().strip() for x in ('initstate','refcnt')))
 report(n+'holders',','.join(sorted(x.name for x in (d/'holders').iterdir())) or 'none')
 p=run('/usr/sbin/modinfo','-n',n)
 if not p.returncode:report(n+'disk',sha(P(p.stdout.strip())))
for n in ['e850-platform','e850-xfce@e850','e850-wifi','e850-access']:
 report(n.split('@')[0],run('systemctl','is-active',n).stdout.strip())
for folder in ['/opt/e850-platform','/opt/e850-ov-csi-test','/opt/e850-residual-trial/ov5647','/boot/e850-r3-tmu-trial']:
 for name in ['startup.py','startup-plan.json','authorized','fimc-is.ko','is-cis-ov5647.ko','trial-initramfs.cpio.gz','ov5647.dtb']:
  p=P(folder)/name
  try:
   st=p.stat()
   report(p.parent.name+'-'+name,str(st.st_size)+','+(sha(p) if os.access(p,os.R_OK) else 'private'))
  except FileNotFoundError:pass
  except PermissionError:
   report(p.parent.name,'restricted')
   break
for f in ['/dev/shm','/var/tmp','/boot']:
 report(P(f).name,shutil.disk_usage(f).free)
report('sudo_id',run('/usr/bin/sudo','-n','/usr/bin/id','-u').returncode)
report('thermal',','.join(x.read_text().strip() for x in sorted(P('/sys/class/thermal').glob('thermal_zone*/temp'))))
report('failed',len(run('systemctl','list-units','--failed','--no-legend').stdout.splitlines()))
report('taint',P('/proc/sys/kernel/tainted').read_text().strip())
report('isp_pm',P('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status').read_text().strip())
END
echo COMPLETE=yes
'''
subprocess.run(['sh','-n'],input=target,text=True,check=True)
payload=base64.b64encode(target.encode()).decode()
assert base64.b64decode(payload).decode()==target
script='\n'.join(ps).replace('<BASE64>',payload)+r'''
"SSH_RC="+$rc
"LOG=com12_"+[int]([System.IO.Ports.SerialPort]::GetPortNames() -contains "COM12")
"LOG=pc_viewer_"+@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"}).Count
"LOG=pc_link_"+@(Get-NetTCPConnection -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
foreach($line in $r){if($line -cmatch '^(USB|IDS|UDC|ROLE|TEMP|LOG|DEV)=[a-zA-Z0-9=._:,-]+$|^COMPLETE=yes$'){$line}else{"UnexpectedLine"}}
if($rc -ne 0 -or !($r -contains "COMPLETE=yes")){exit 3}
'''
assert script.count(payload)==1 and script.count('ssh.exe')==1
args=['powershell.exe','-NoProfile','-NonInteractive','-Command',script]
assert len(' '.join(args))<8000
compile(target.split("<<'END' 2>&1\n")[1].split('\nEND')[0],'tty','exec')
print('length',len(' '.join(args)),flush=True)
assert sys.argv[1:] in (['pair','dry'],['pair','live'])
if sys.argv[2]=='live':
 u=Path('/sys/class/tty/ttyUSB0/device').resolve()
 usb=next((t for t in u.parents if (t/'idVendor').exists()),None)
 assert usb and (usb/'idVendor').read_text().strip()=='0403' and (usb/'idProduct').read_text().strip()=='6001' and Path('/dev/ttyUSB0').is_char_device()
 print('FTDI_0403_6001_WSL_ttyUSB0')
 p=subprocess.run(args,capture_output=True,timeout=32)
 out=p.stdout.decode('ascii').splitlines()
 print('rc',p.returncode,'stderr',len(p.stderr),out)
 assert not p.returncode and not p.stderr and len(out)>=6 and out[0]=='SSH_RC=0' and out[-1]=='COMPLETE=yes'
 assert all(re.fullmatch(r'(LOG|TEMP|DEV)=[a-zA-Z0-9=._:,-]+',line) for line in out[1:-1])
 import hashlib,tempfile
 with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-isp-trial-check-',suffix='.txt',delete=False) as f:
  f.write(p.stdout)
  print(Path(f.name).name,hashlib.sha256(p.stdout).hexdigest())
PY
```

### 실제 서비스 원본 보존

WSL Ubuntu · SHA256 `0e9e402fe227bfa02616ce8bc5e5528f040d059b2edfbe099ad3d4ee0a4427f2`

```bash
python3 -I - <<'PY'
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
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
out=ssh(gate+'cd /opt/e850-platform; cat startup.py startup-plan.json; systemctl cat --no-pager e850-platform.service')
a,b,u=out[:10478],out[10478:38706],out[38706:]
assert sha(a)=='f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee'
assert sha(b)=='422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16'
assert 100<len(u)<8192 and u.count(b'ExecStart=')==1
base=P.home()/'.local/share/e850-evidence'
dst=P(tempfile.mkdtemp(prefix='e850-isp-current-',dir=base))
print(dst.name)
for name,data in [('startup.py',a),('startup-plan.json',b),('unit.txt',u)]:
 with (dst/name).open('xb') as f:f.write(data)
 assert (dst/name).read_bytes()==data
 print(name,len(data),sha(data))
plan=json.loads(b)
print(list(plan))
for m in plan['modules']:
 if m['name'] in ['fimc_is','is_cis_ov5647']:print(m['name'],m['local'],m['path'],m['bytes'],m['sha256'])
PY
```

e850-isp-current-73jfogef에서 startup.py 10478 B f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee, startup-plan.json 28228 B 422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16, systemctl cat 출력 555 B b8c44dc524ae15502e3fb5ff8ecc1be69168e59c84c830c21c6bf6a6f9514294 보존. 원본은 WSL 개인 폴더, Library 미연결. 실제 배치는 /opt/e850-platform/fimc-is.ko와 커널 모듈 트리의 CIS다. 기존 모듈 제거 대신 별도 묶음을 선검사한다.

### 실제 보드 RAM 전송과 기동 코드 검사

WSL Ubuntu · SHA256 `b76c4a52eb6949f19120293baccb67275a3bee6fa8ab70301fe9123ec1113ae3`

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
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
base=P.home()/'.local/share/e850-evidence'
active=base/'e850-isp-current-73jfogef'
cand=base/'e850-inactive-ov-front-akh5f5vz'
def checked(p,h):
 assert p.is_file() and not p.is_symlink()
 b=p.read_bytes()
 if sha(b)!=h:raise ValueError(p.name)
 return b
original=checked(active/'startup-plan.json','422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16')
a=checked(active/'startup.py','f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee')
unit=checked(active/'unit.txt','b8c44dc524ae15502e3fb5ff8ecc1be69168e59c84c830c21c6bf6a6f9514294').split(b'\n',1)[1]
manifest=json.loads(checked(cand/'manifest.json','b47a6a346347e9b8822be6badb621cdc934b117d78cb15299261a1d0d4f8bbec'))
plan=json.loads(original)
data={}
def change(n,key,old):
 m,=[v for v in plan['modules'] if v['name']==n]
 assert m['sha256']==old
 b=checked(cand/key,manifest['new'][key]['sha256'])
 assert len(b)==manifest['new'][key]['bytes']
 data[key]=b
 m.update(path=key,local=True,bytes=len(b),sha256=sha(b))
 for field in ('vermagic','depends','softdep'):
  actual=s.check_output(['modinfo','-F',field,cand/key],text=True).strip()
  if field=='depends':assert set(actual.replace('-','_').split(','))==set(m[field])
  else:assert actual.split()==m[field].split()
change('fimc_is','fimc-is.ko','cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f')
change('is_cis_ov5647','is-cis-ov5647.ko','19f28b780ebbdb91d8aa64bc82716ab2a1ae3068fc9f8ce1aed2c5ce47238072')
data['startup-plan.json']=(json.dumps(plan,sort_keys=True,indent=2)+'\n').encode()
data['ov5647.dtb']=checked(cand/'ov5647.dtb','e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb')
assert [m['name'] for m in plan['modules'] if m['local']]==['fimc_is','is_cis_ov5647']
assert len([1 for x,y in zip(json.loads(original)['modules'],plan['modules'],strict=True) if x!=y])==2
items={n:[len(b),sha(b)] for n,b in data.items()}
blob=b''.join(data.values())
print('PACKAGE',len(blob),sha(blob),items['startup-plan.json'],sha(unit),flush=True)
import base64,sys
dest='/dev/shm/e850-isp-064c312a5d5fbae2ca'
target='\n'.join(k+'='+repr(v) for k,v in dict(items=items,dest=dest,boot=boot,unitsha=sha(unit),total=len(blob),digest=sha(blob)).items())+'\n'+r'''from pathlib import Path as P
import hashlib,os,sys,shutil,subprocess as s,json,runpy,stat
def check(ok,label):
 if not ok:raise RuntimeError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(n):return P(n).read_text().strip()
def run(*a):return s.check_output(a,text=True,timeout=10).strip()
def health():
 check(os.getuid()>=1000 and sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'identity')
 check(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/proc/sys/kernel/tainted')=='12288','storage or taint')
 check(run('systemctl','is-system-running')=='running' and read('/sys/class/net/wlan0/carrier')=='1','health')
 check(read('/sys/class/udc/13600000.dwc3/state')=='configured','USB')
 check(read('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status')=='suspended','camera active')
 zones=list(P('/sys/class/thermal').glob('thermal_zone*'))
 check(len(zones)==3 and all(read(z/'mode')=='enabled' and 5000<=int(read(z/'temp'))<55000 and int(read(z/'temp'))!=10000 for z in zones),'temp')
 check(run('findmnt','-n','-o','FSTYPE','/dev/shm')=='tmpfs' and shutil.disk_usage('/dev/shm').free>128*1024**2,'tmpfs')
def verify(p,n,h):
 check(not p.is_symlink() and p.resolve(strict=True)==p and p.is_file() and p.stat().st_size==n and sha(p.read_bytes())==h,p.name)
os.umask(0o077)
health()
orig=P('/opt/e850-platform')
verify(orig/'startup.py',10478,'f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee')
verify(orig/'startup-plan.json',28228,'422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16')
check(sha(P('/etc/systemd/system/e850-platform.service').read_bytes())==unitsha,'unit')
verify(orig/'snapshot.ko',17224,'bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a')
d=P(dest)
check(d.parent==P('/dev/shm') and not os.path.lexists(d),'new')
payload=sys.stdin.buffer.read(total+1)
check(len(payload)==total and sha(payload)==digest,'payload')
d.mkdir(mode=0o700)
for key,(n,h) in items.items():
 check(P(key).name==key and sha(payload[:n])==h,'chunk')
 with (d/key).open('xb') as f:f.write(payload[:n])
 verify(d/key,n,h)
 payload=payload[n:]
check(not payload,'trailing')
for k in ('startup.py','snapshot.ko'):
 with (d/k).open('xb') as f:f.write((orig/k).read_bytes())
check(sha((d/'startup.py').read_bytes())=='f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee','copy')
print('STAGED',digest,flush=True)
ns=runpy.run_path(str(d/'startup.py'))
check(ns['HERE']==d and ns['PLAN']['bootargs']==read('/proc/cmdline'),'args')
os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
ns['dt_preflight']()
paths=ns['files']()
check(paths['fimc_is']==d/'fimc-is.ko' and paths['is_cis_ov5647']==d/'is-cis-ov5647.ko','selection')
health()
print('FILES_OK',len(paths),'NO_LOAD')
'''
compile(target,'target','exec')
cmd=gate+"timeout 65 python3 -I -c \"import base64;exec(base64.b64decode('"+base64.b64encode(target.encode()).decode()+"'))\""
assert len(cmd)<7800 and sys.argv[1:] in (['dry'],['send'])
print('CMD',len(cmd))
if sys.argv[1]=='send':
 job=s.run(['ssh.exe','-F',cfg,'-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ClearAllForwardings=yes','e850',cmd],input=blob,capture_output=True,timeout=135)
 print('rc',job.returncode,'stderr',len(job.stderr),flush=True)
 for line in job.stdout.splitlines():
  if line.startswith((b'STAGED ',b'FILES_OK ')):print(line.decode())
 if job.stderr:print(job.stderr.splitlines()[-1][:170].decode(errors='replace'))
 assert job.returncode==0 and not job.stderr
 assert job.stdout.decode().splitlines()==['STAGED '+sha(blob),'FILES_OK '+str(len(plan['modules']))+' NO_LOAD']
PY
```

Windows OpenSSH stderr 0, 종료 0, STAGED d886cde5ecfc10c50018bff66652518fee267d0c22c2ffcbcaf189c202df4fbc, FILES_OK 21 NO_LOAD. 전송된 7879735 B 묶음과 기동 계획의 크기·해시 및 modinfo 검사이며 실제 모듈 적재가 아니다. 후보 DT는 파일로만 대조했고 dt_preflight는 현재 DT를 검사했다. /dev/shm은 재부팅 시 사라진다. 실제 제어 시 입력을 다시 검증해 사용한다.

### 복구용 ACM 이미지에서 일회용 서비스 선택 추가

WSL Ubuntu · SHA256 `618acf502a19484785bf8efe30fe9f31f30916b3e7d6700e189a05c8be6a8128`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import runpy,gzip,hashlib,zlib,tempfile,subprocess as sp,os
os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def check(p,h):
 b=p.read_bytes();assert sha(b)==h
 return b
d=P.home()/'.local/share/e850-evidence'
a=check(d/'e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz','41d7abe4ef1a0d2b9c9d0de5ea2e8b98da5fd746e87d77fc268cf3fe2e7fcab2')
unit=check(d/'e850-isp-current-73jfogef/unit.txt','b8c44dc524ae15502e3fb5ff8ecc1be69168e59c84c830c21c6bf6a6f9514294').split(b'\n',1)[1]
assert sha(unit)=='ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2'
assert unit.count(b'/opt/e850-platform/startup.py')==1
trial=unit.replace(b'/opt/e850-platform/startup.py',b'/opt/e850-isp-4225e64c/startup.py')
base=P('tools/debian-rootfs/e850-fix-storage-initramfs.py')
check(base,'14c35f348390aa486be907226ea20756f0be6603ec7d66ae56dfd8389f95a6b0')
m=runpy.run_path(str(base))
rows=m['parse'](gzip.decompress(a))
members={n:b for n,r,f,b in rows}
name='bin/stage1-storage'
old=members[name]
anchor=b'log "Handing PID1 to /sbin/init (systemd)"'
assert old.count(anchor)==1 and old.index(b'mount -o move')<old.index(anchor)
block=r'''# Single-boot OV trial. The ordinary initramfs never selects this unit.
isp_match() {
    [ -f "$1" ] && [ ! -L "$1" ] &&
    [ "$("$BB" readlink -f "$1")" = "$1" ] &&
    [ "$("$BB" sha256sum "$1" | "$BB" cut -d ' ' -f1)" = "$2" ]
}
isp_unit() {
    dir="$NR/opt/e850-isp-4225e64c"
    dest="$NR/etc/systemd/system/e850-platform.service"
    [ "$("$BB" stat -c '%u:%g:%a' "$dir")" = 0:0:700 ] || return 1
    isp_match "$dest" ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2 || return 1
    isp_match "$dir/e850-platform.service" @UNIT@ || return 1
    isp_match "$dir/startup.py" f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee || return 1
    isp_match "$dir/startup-plan.json" 02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b || return 1
    isp_match "$dir/fimc-is.ko" 4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b || return 1
    isp_match "$dir/is-cis-ov5647.ko" 737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e || return 1
    isp_match "$dir/snapshot.ko" bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a || return 1
    "$BB" cmp "$dir/authorized" "$NR/opt/e850-platform/authorized" || return 1
    "$BB" mount -o bind "$dir/e850-platform.service" "$dest"
}
if isp_unit; then
    log "OV5647 trial unit selected 4225e64c"
else
    log "OV5647 trial selection failed, saved unit retained"
fi
'''.replace('@UNIT@',sha(trial))
new=old.replace(anchor,block.encode()+anchor)
with tempfile.TemporaryDirectory() as tmp:
 t=P(tmp);bb=t/'busybox';bb.write_bytes(members['bin/busybox']);bb.chmod(0o700)
 shell=['qemu-aarch64-static',str(bb),'sh']
 sp.run(shell+['-n'],input=new,check=True)
 ls=sp.check_output(shell[:2]+['--list']).splitlines()
 assert all(n in ls for n in b'cut mount readlink stat cmp sha256sum'.split())
 assert b'/bin/stage1-usb --setup-only' in new
 test=t/'unit';test.write_bytes(trial)
 script=block.split('isp_unit()')[0]+r'''
isp_match "$1" "$2" || exit 1
if isp_match "$1" bad; then exit 2; fi
if isp_match "$3" "$2"; then exit 3; fi
'''
 link=t/'link';link.symlink_to(test)
 # The emulated shell cannot exec another arm64 process without binfmt.
 shim='BB=bb\nbb() { qemu-aarch64-static "'+str(bb)+'" "$@"; }\n'
 sp.run(['sh','-c',shim+script,'sh',test,sha(trial),link],check=True)
raw=m['encode']([(n,r,f,new if n==name else b) for n,r,f,b in rows])
fixed=gzip.compress(raw,compresslevel=9,mtime=0)
assert len(fixed)<=0x300000
after=m['parse'](gzip.decompress(fixed))
for (n,r,f,b),v in zip(rows,after,strict=True):
 if n==name:
  f=f.copy();f[6]=len(new);b=new
 assert (n,r,f,b)==v,n
print('CPIO',len(rows),len(fixed),hex(len(fixed)),sha(fixed),'%08x'%zlib.crc32(fixed))
print('UNIT',len(trial),sha(trial))
out=P(tempfile.mkdtemp(dir='/tmp',prefix='e850-ov-once-'))
for key,data in [('e850-platform.service',trial),('initramfs.cpio.gz',fixed)]:
 with (out/key).open('xb') as f:f.write(data)
 assert (out/key).read_bytes()==data
print(out)
PY
```

### 별도 부팅 파일을 RAM에만 전송

WSL Ubuntu · SHA256 `0d9e6113416e9025256b52aad41e0cf18e78da468bff507b83e8017dca9d5fbb`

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
 if r.returncode or r.stderr:raise RuntimeError((r.returncode,len(r.stderr)))
 return r.stdout
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
base=P.home()/'.local/share/e850-evidence'
import base64,sys
dest='/dev/shm/e850-isp-064c312a5d5fbae2ca'
dev=P('/tmp/e850-ov-once-n8x3l4ep')
spec={'e850-platform.service':(515,'fa3586f4a672d01caef7f191de43b81841cf11f78591bf6fbe5113373076a4bf'),'initramfs.cpio.gz':(2768766,'2e12cdfa42aa4e3ebee64667e0901cfe7dad16fcf3c06ef234d64caf9bd51139')}
data=b''
for n,(size,h) in spec.items():
 b=(dev/n).read_bytes()
 assert len(b)==size and sha(b)==h
 data+=b
assert len(data)==2769281
payload='dest='+repr(dest)+'\nitems='+repr(spec)+'\nboot='+repr(boot)+'\n'+r'''from pathlib import Path as P
import hashlib,os,sys,shutil,subprocess as s,json,runpy,stat
def check(ok,label):
 if not ok:raise RuntimeError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(n):return P(n).read_text().strip()
def run(*a):return s.check_output(a,text=True,timeout=10).strip()
def health():
 check(os.getuid()>=1000 and sha(read('/proc/sys/kernel/random/boot_id').encode())==boot,'identity')
 check(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/proc/sys/kernel/tainted')=='12288','storage or taint')
 check(run('systemctl','is-system-running')=='running' and read('/sys/class/net/wlan0/carrier')=='1','health')
 check(read('/sys/class/udc/13600000.dwc3/state')=='configured','USB')
 check(read('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status')=='suspended','camera active')
 zones=list(P('/sys/class/thermal').glob('thermal_zone*'))
 check(len(zones)==3 and all(read(z/'mode')=='enabled' and 5000<=int(read(z/'temp'))<55000 and int(read(z/'temp'))!=10000 for z in zones),'temp')
 check(run('findmnt','-n','-o','FSTYPE','/dev/shm')=='tmpfs' and shutil.disk_usage('/dev/shm').free>128*1024**2,'tmpfs')
def verify(p,n,h):
 check(not p.is_symlink() and p.resolve(strict=True)==p and p.is_file() and p.stat().st_size==n and sha(p.read_bytes())==h,p.name)

os.umask(0o077)
health()
d=P(dest)
check(d.parent==P('/dev/shm') and d.resolve(strict=True)==d and d.stat().st_uid==os.getuid() and stat.S_IMODE(d.stat().st_mode)==0o700,'directory')
verify(d/'startup-plan.json',28155,'02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b')
b=sys.stdin.buffer.read(2769282)
check(len(b)==2769281,'length')
for k,(n,h) in items.items():
 check(sha(b[:n])==h and not os.path.lexists(d/k),'hash or occupied')
 b=b[n:]
check(not b,'trailing')
'''
payload=payload.replace('b=sys.stdin.buffer.read(2769282)','data=b=sys.stdin.buffer.read(2769282)')+r'''
for k,(n,h) in items.items():
 with (d/k).open('xb') as f:f.write(data[:n])
 data=data[n:]
 verify(d/k,n,h)
health()
print('OV_ONCE_2_FILES_OK')
'''
compile(payload,'target','exec')
cmd=gate+"timeout 90 python3 -I -c \"import base64;exec(base64.b64decode('"+base64.b64encode(payload.encode()).decode()+"'))\""
assert len(cmd)<7800 and sys.argv[1:] in (['dry'],['send'])
print(len(cmd),sha(data))
if sys.argv[1]=='send':
 assert ssh(cmd,data)==b'OV_ONCE_2_FILES_OK\n'
 print('OV_ONCE_2_FILES_OK')
PY
```

### 관리자 분리 배치

WSL Ubuntu · SHA256 `883ab438af8b21a1d52ce1b67dfe75dba43e0e9c10f85c288b67359796eaa6c3`

```bash
python3 -I - send <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,sys,base64,zlib,shlex,os,tempfile
blob=r'''import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time
from pathlib import Path as P
os.umask(0o077)
os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
def need(ok,err):
 if not ok:raise RuntimeError(err)
def read(p):return P(p).read_text().strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,n):
 with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
  st=os.fstat(f.fileno())
  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)
  b=f.read(n+1)
  need(len(b)==n and sha(b)==h,'content '+p.name)
  return b
def owned(p):
 st=p.lstat()
 need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)
def syncdir(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
orig=P('/opt/e850-platform')
dst=P('/opt/e850-isp-4225e64c')
tmp=P('/dev/shm/e850-isp-064c312a5d5fbae2ca')
files={
'startup.py':(10478,'f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee'),
'snapshot.ko':(17224,'bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a'),
'startup-plan.json':(28155,'02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b'),
'fimc-is.ko':(7658024,'4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b'),
'is-cis-ov5647.ko':(32144,'737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e'),
'ov5647.dtb':(161412,'e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb'),
'initramfs.cpio.gz':(2768766,'2e12cdfa42aa4e3ebee64667e0901cfe7dad16fcf3c06ef234d64caf9bd51139'),
'e850-platform.service':(515,'fa3586f4a672d01caef7f191de43b81841cf11f78591bf6fbe5113373076a4bf')}
def verify():
 need(os.geteuid()==0 and sha(read('/proc/sys/kernel/random/boot_id').encode())=='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a','boot')
 for p in (dst.parent,orig,orig/'authorized',orig/'startup.py',orig/'startup-plan.json'):owned(p)
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(shutil.disk_usage(dst.parent).free>128*1024**2 and dst.parent.stat().st_dev==P('/').stat().st_dev,'free')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 need(s.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running','system')
 need(read('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status')=='suspended','camera busy')
 checked(orig/'startup.py',files['startup.py'][1],10478)
 checked(orig/'startup-plan.json','422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16',28228)
 checked(orig/'fimc-is.ko','cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f',7640472)
 checked(P('/etc/systemd/system/e850-platform.service'),'ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2',511)
 ops=runpy.run_path(str(orig/'startup.py'))
 ops['state'](False)
 return ops
def write(name,b):
 p=dst/name
 with p.open('xb') as f:
  f.write(b);f.flush();os.fsync(f.fileno())
 owned(p);checked(p,sha(b),len(b))
def main():
 ops=verify()
 need(tmp.resolve(strict=True)==tmp and tmp.stat().st_uid==1000 and tmp.stat().st_mode&0o777==0o700,'source')
 need(not os.path.lexists(dst),'existing path')
 auth=(orig/'authorized').read_bytes()
 need(auth.strip()==b'E850-APPROVED-COLD-TRIAL','platform authorization')
 inputs={k:checked(tmp/k,h,n) for k,(n,h) in files.items()}
 for _ in range(3):
  print('TMU',ops['temps'](),flush=True)
  time.sleep(1)
 verify()
 dst.mkdir(mode=0o700)
 for key,b in inputs.items():write(key,b)
 syncdir(dst);syncdir(dst.parent)
 new=runpy.run_path(str(dst/'startup.py'))
 new['state'](False);new['dt_preflight']()
 paths=new['files']()
 need(len(paths)==21 and paths['fimc_is']==dst/'fimc-is.ko' and paths['is_cis_ov5647']==dst/'is-cis-ov5647.ko','selection')
 need(all(new['live'](n) for n in new['PLAN']['baseline']),'baseline')
 verify()
 write('authorized',auth);syncdir(dst)
 need(set(p.name for p in dst.iterdir())==set(files)|{'authorized'},'layout')
 print('ISP_ROOT_STAGE_PASS_21_NO_LOAD',flush=True)
if __name__=='__main__':main()
'''.encode()
compile(blob,'stage','exec')
assert all(x not in blob for x in [b'insmod',b'rmmod',b'reboot',b'--activate',b'poweroff'])
enc=base64.b64encode(zlib.compress(blob,9)).decode()
assert zlib.decompress(base64.b64decode(enc))==blob
arg='import zlib,base64;exec(zlib.decompress(base64.b64decode(b"'+enc+'")))'
remote="sudo -k /usr/bin/python3 -I -c '"+arg+"'"
assert shlex.split(remote)==['sudo','-k','/usr/bin/python3','-I','-c',arg]
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
ps='\n'.join(ps)+r"""
$cfg=Join-Path $d ssh_config
$exe="$env:WINDIR\System32\OpenSSH\ssh.exe"
$act='@ACTION@'
$line='-tt -F "'+$cfg+'" -o BatchMode=yes -o StrictHostKeyChecking=yes -o ClearAllForwardings=yes -o ServerAliveInterval=10 e850 "'+$act.Replace('"','\"')+'"'
if($line.Length -gt 7400){throw 'args'}
$p=Start-Process -FilePath $exe -ArgumentList $line -PassThru
'LOCAL_SSH_TTY_OPEN'
if(!$p.WaitForExit(230000)){throw 'Interactive session still open'}
'SSH_RC='+$p.ExitCode
exit $p.ExitCode
"""
ps=ps.replace('@ACTION@',remote.replace("'","''"))
assert len(ps)<7600 and sys.argv[1:] in (['dry'],['send'])
print('ROOT_PROGRAM',hashlib.sha256(blob).hexdigest(),len(ps),flush=True)
if sys.argv[1]=='send':
 s.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],check=True,timeout=255)
PY
```

### 최초 실행의 파일 경계 검사

WSL Ubuntu · SHA256 `bcf03aa9124fdbb38b0a86113873e016ecd6b3482724dbbc01367456c519b242`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,tempfile,os
src=P('docs/archive/20261216-isp-stage_KO.md').read_text().split('### 관리자 분리 배치\n')[1].split("blob=r'''")[1].split("'''.encode()")[0].encode()
assert hashlib.sha256(src).hexdigest()=='58f11dfd95528d1b734410f87fa7eaeecaacac4f064dc1d3078acb9b6e16e763'
g={'__name__':'test'}
exec(src,g)
d=P.home()/'.local/share/e850-evidence'
l=d/'e850-isp-current-73jfogef'
a=d/'e850-inactive-ov-front-akh5f5vz'
p=P('/tmp/e850-ov-once-n8x3l4ep')
for k,(n,h) in g['files'].items():
 if k in ('startup-plan.json','snapshot.ko'):continue
 f=next(root/k for root in [l,a,p] if (root/k).is_file() and (root/k).stat().st_size==n)
 assert g['checked'](f,h,n)==f.read_bytes()
with tempfile.TemporaryDirectory() as scratch:
 t=P(scratch)
 raw=(l/'unit.txt').read_bytes().split(b'\n',1)[1]
 f=t/'service';f.write_bytes(raw)
 h='ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2'
 assert g['checked'](f,h,511)==raw
 link=t/'link';link.symlink_to(f)
 for args in [(link,h,511),(f,h,509),(f,'0'*64,511)]:
  try:g['checked'](*args)
  except (OSError,RuntimeError):pass
  else:raise AssertionError(args)
print('7 files, 3 negatives')
PY
```

### 첫 창 종료 후 상태 대조

WSL Ubuntu · SHA256 `7a6432c13af39f062d954301eae207bc7e09e0fe7529e4db86516cb5dbe827e1`

```bash
python3 -I - <<'PY'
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
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""for p in /opt/e850-isp-4225e64c /dev/shm/e850-isp-064c312a5d5fbae2ca /etc/systemd/system/e850-platform.service /opt/e850-platform/authorized; do if test -e "$p"; then stat -c '%n %u %g %s %a %h' "$p";else echo absent;fi;done; id -u; test -c /dev/tty && echo TTY_OK; systemctl is-system-running; test -r /sys/fs/ext4/mmcblk0p24/errors_count && cat /sys/fs/ext4/mmcblk0p24/errors_count; systemctl is-active e850-platform e850-wifi; command -v sudo; if sudo -n /usr/bin/id -u 2>/dev/null;then echo existing;else echo needs_tty;fi""").decode())
PY
```

### SSH 경로의 비실행 인수 확인

WSL Ubuntu · SHA256 `a213589bb787890ad80d2a493955b9778f300a78e8675f616fc118d11a1bbbea`

```bash
python3 -I - send <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,sys,base64,zlib,shlex,os,tempfile
blob=r'''import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time
from pathlib import Path as P
os.umask(0o077)
os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
def need(ok,err):
 if not ok:raise RuntimeError(err)
def read(p):return P(p).read_text().strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,n):
 with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
  st=os.fstat(f.fileno())
  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==n,'stat '+p.name)
  b=f.read(n+1)
  need(len(b)==n and sha(b)==h,'content '+p.name)
  return b
def owned(p):
 st=p.lstat()
 need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)
def syncdir(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
orig=P('/opt/e850-platform')
dst=P('/opt/e850-isp-4225e64c')
tmp=P('/dev/shm/e850-isp-064c312a5d5fbae2ca')
files={
'startup.py':(10478,'f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee'),
'snapshot.ko':(17224,'bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a'),
'startup-plan.json':(28155,'02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b'),
'fimc-is.ko':(7658024,'4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b'),
'is-cis-ov5647.ko':(32144,'737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e'),
'ov5647.dtb':(161412,'e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb'),
'initramfs.cpio.gz':(2768766,'2e12cdfa42aa4e3ebee64667e0901cfe7dad16fcf3c06ef234d64caf9bd51139'),
'e850-platform.service':(515,'fa3586f4a672d01caef7f191de43b81841cf11f78591bf6fbe5113373076a4bf')}
def verify():
 need(os.geteuid()==0 and sha(read('/proc/sys/kernel/random/boot_id').encode())=='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a','boot')
 for p in (dst.parent,orig,orig/'authorized',orig/'startup.py',orig/'startup-plan.json'):owned(p)
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(shutil.disk_usage(dst.parent).free>128*1024**2 and dst.parent.stat().st_dev==P('/').stat().st_dev,'free')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 need(s.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running','system')
 need(read('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status')=='suspended','camera busy')
 checked(orig/'startup.py',files['startup.py'][1],10478)
 checked(orig/'startup-plan.json','422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16',28228)
 checked(orig/'fimc-is.ko','cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f',7640472)
 checked(P('/etc/systemd/system/e850-platform.service'),'ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2',511)
 ops=runpy.run_path(str(orig/'startup.py'))
 ops['state'](False)
 return ops
def write(name,b):
 p=dst/name
 with p.open('xb') as f:
  f.write(b);f.flush();os.fsync(f.fileno())
 owned(p);checked(p,sha(b),len(b))
def main():
 ops=verify()
 need(tmp.resolve(strict=True)==tmp and tmp.stat().st_uid==1000 and tmp.stat().st_mode&0o777==0o700,'source')
 need(not os.path.lexists(dst),'existing path')
 auth=(orig/'authorized').read_bytes()
 need(auth.strip()==b'E850-APPROVED-COLD-TRIAL','platform authorization')
 inputs={k:checked(tmp/k,h,n) for k,(n,h) in files.items()}
 for _ in range(3):
  print('TMU',ops['temps'](),flush=True)
  time.sleep(1)
 verify()
 dst.mkdir(mode=0o700)
 for key,b in inputs.items():write(key,b)
 syncdir(dst);syncdir(dst.parent)
 new=runpy.run_path(str(dst/'startup.py'))
 new['state'](False);new['dt_preflight']()
 paths=new['files']()
 need(len(paths)==21 and paths['fimc_is']==dst/'fimc-is.ko' and paths['is_cis_ov5647']==dst/'is-cis-ov5647.ko','selection')
 need(all(new['live'](n) for n in new['PLAN']['baseline']),'baseline')
 verify()
 write('authorized',auth);syncdir(dst)
 need(set(p.name for p in dst.iterdir())==set(files)|{'authorized'},'layout')
 print('ISP_ROOT_STAGE_PASS_21_NO_LOAD',flush=True)
if __name__=='__main__':main()
'''.encode()
compile(blob,'stage','exec')
assert all(x not in blob for x in [b'insmod',b'rmmod',b'reboot',b'--activate',b'poweroff'])
enc=base64.b64encode(zlib.compress(blob,9)).decode()
assert zlib.decompress(base64.b64decode(enc))==blob
arg='import zlib,base64,hashlib;print(hashlib.sha256(zlib.decompress(base64.b64decode(b"'+enc+'"))).hexdigest())'
remote="/usr/bin/python3 -I -c '"+arg+"'"
assert shlex.split(remote)==['/usr/bin/python3','-I','-c',arg]
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
ps='\n'.join(ps)+r"""
$cfg=Join-Path $d ssh_config
$exe="$env:WINDIR\System32\OpenSSH\ssh.exe"
$act='@ACTION@'
$line='-tt -F "'+$cfg+'" -o BatchMode=yes -o StrictHostKeyChecking=yes -o ClearAllForwardings=yes -o ServerAliveInterval=10 e850 "'+$act.Replace('"','\"')+'"'
if($line.Length -gt 7400){throw 'args'}
$o=Join-Path $d ('test-'+[guid]::NewGuid().ToString('N'))
$p=Start-Process -FilePath $exe -ArgumentList $line -RedirectStandardOutput $o -RedirectStandardError ($o+'.err') -PassThru
if(!$p.WaitForExit(17000)){throw "timeout"}
'RC='+$p.ExitCode
$txt=Get-Content -Raw -LiteralPath $o
if($txt -match '58f11dfd95528d1b734410f87fa7eaeecaacac4f064dc1d3078acb9b6e16e763'){'ARG_OK'}else{ 'NO_HASH'; if($txt -match 'SyntaxError'){ 'SYNTAX' } }
exit $p.ExitCode
"""
ps=ps.replace('@ACTION@',remote.replace("'","''"))
assert len(ps)<7600 and sys.argv[1:] in (['dry'],['send'])
print('ROOT_PROGRAM',hashlib.sha256(blob).hexdigest(),len(ps),flush=True)
if sys.argv[1]=='send':
 s.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],check=False,timeout=30)
PY
```

### 원본과 임시 파일 링크 수 확인

WSL Ubuntu · SHA256 `187593bdb15f2c8a6dcf6eb18d3dd2688de7b58310c975c2edcc5e31d3027dd0`

```bash
python3 -I - <<'PY'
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
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""for p in /opt/e850-platform/{startup.py,startup-plan.json,fimc-is.ko,snapshot.ko} /dev/shm/e850-isp-064c312a5d5fbae2ca/*; do if test -f "$p"; then stat -c '%n %u %g %s %a %h' "$p";fi;done; stat -c '%n %u %g %s %a %h' /opt/e850-platform/startup.py /opt/e850-platform/startup-plan.json /opt/e850-platform/fimc-is.ko;test ! -e /opt/e850-isp-4225e64c; systemctl is-system-running""").decode())
PY
```

### 기존 모듈의 열람 가능한 링크

WSL Ubuntu · SHA256 `4c39e53c7a875cc15685c1c194c680cc5a2cd6f4926535de7342ce6b6406099e`

```bash
python3 -I - <<'PY'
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
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
print(ssh(gate+"""find /opt -xdev -samefile /opt/e850-platform/fimc-is.ko -printf '%p %n\\n' 2>/dev/null || true; stat -c '%n %u %g %s %a %h' /opt /opt/e850-platform /opt/e850-platform/authorized;test ! -e /opt/e850-isp-4225e64c; systemctl is-system-running""").decode())
PY
```

### 입력 대기와 실제 원본 링크 수 반영

WSL Ubuntu · SHA256 `1e55b3137f320529383a9be76f578c63971b732a5214ba12343a95578b59b9cf`

```bash
python3 -I - send <<'PY'
from pathlib import Path as P
import subprocess as s,hashlib,json,sys,base64,zlib,shlex,os,tempfile
blob=r'''import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time
from pathlib import Path as P
os.umask(0o077)
os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
def need(ok,err):
 if not ok:raise RuntimeError(err)
def read(p):return P(p).read_text().strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,n):
 with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
  st=os.fstat(f.fileno())
  need(stat.S_ISREG(st.st_mode) and st.st_nlink==(2 if p==orig/'fimc-is.ko' else 1) and st.st_size==n,'stat '+p.name)
  b=f.read(n+1)
  need(len(b)==n and sha(b)==h,'content '+p.name)
  return b
def owned(p):
 st=p.lstat()
 need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)
def syncdir(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
orig=P('/opt/e850-platform')
dst=P('/opt/e850-isp-4225e64c')
tmp=P('/dev/shm/e850-isp-064c312a5d5fbae2ca')
files={
'startup.py':(10478,'f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee'),
'snapshot.ko':(17224,'bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a'),
'startup-plan.json':(28155,'02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b'),
'fimc-is.ko':(7658024,'4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b'),
'is-cis-ov5647.ko':(32144,'737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e'),
'ov5647.dtb':(161412,'e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb'),
'initramfs.cpio.gz':(2768766,'2e12cdfa42aa4e3ebee64667e0901cfe7dad16fcf3c06ef234d64caf9bd51139'),
'e850-platform.service':(515,'fa3586f4a672d01caef7f191de43b81841cf11f78591bf6fbe5113373076a4bf')}
def verify():
 need(os.geteuid()==0 and sha(read('/proc/sys/kernel/random/boot_id').encode())=='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a','boot')
 for p in (dst.parent,orig,orig/'authorized',orig/'startup.py',orig/'startup-plan.json'):owned(p)
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(shutil.disk_usage(dst.parent).free>128*1024**2 and dst.parent.stat().st_dev==P('/').stat().st_dev,'free')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 need(s.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running','system')
 need(read('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status')=='suspended','camera busy')
 checked(orig/'startup.py',files['startup.py'][1],10478)
 checked(orig/'startup-plan.json','422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16',28228)
 owned(orig/'fimc-is.ko')
 checked(orig/'fimc-is.ko','cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f',7640472)
 checked(P('/etc/systemd/system/e850-platform.service'),'ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2',511)
 ops=runpy.run_path(str(orig/'startup.py'))
 ops['state'](False)
 return ops
def write(name,b):
 p=dst/name
 with p.open('xb') as f:
  f.write(b);f.flush();os.fsync(f.fileno())
 owned(p);checked(p,sha(b),len(b))
def main():
 ops=verify()
 need(tmp.resolve(strict=True)==tmp and tmp.stat().st_uid==1000 and tmp.stat().st_mode&0o777==0o700,'source')
 need(not os.path.lexists(dst),'existing path')
 auth=(orig/'authorized').read_bytes()
 need(auth.strip()==b'E850-APPROVED-COLD-TRIAL','platform authorization')
 inputs={k:checked(tmp/k,h,n) for k,(n,h) in files.items()}
 for _ in range(3):
  print('TMU',ops['temps'](),flush=True)
  time.sleep(1)
 verify()
 dst.mkdir(mode=0o700)
 for key,b in inputs.items():write(key,b)
 syncdir(dst);syncdir(dst.parent)
 new=runpy.run_path(str(dst/'startup.py'))
 new['state'](False);new['dt_preflight']()
 paths=new['files']()
 need(len(paths)==21 and paths['fimc_is']==dst/'fimc-is.ko' and paths['is_cis_ov5647']==dst/'is-cis-ov5647.ko','selection')
 need(all(new['live'](n) for n in new['PLAN']['baseline']),'baseline')
 verify()
 write('authorized',auth);syncdir(dst)
 need(set(p.name for p in dst.iterdir())==set(files)|{'authorized'},'layout')
 print('ISP_ROOT_STAGE_PASS_21_NO_LOAD',flush=True)
if __name__=='__main__':
 try:main()
 except Exception as exc:
  print('STAGE_STOP',type(exc).__name__,str(exc)[:150],flush=True)
  tb=exc.__traceback__
  while tb.tb_next:tb=tb.tb_next
  sys.exit(80+tb.tb_lineno if tb.tb_lineno<125 else 209)
'''.encode()
compile(blob,'stage','exec')
assert all(x not in blob for x in [b'insmod',b'rmmod',b'reboot',b'--activate',b'poweroff'])
enc=base64.b64encode(zlib.compress(blob,9)).decode()
assert zlib.decompress(base64.b64decode(enc))==blob
arg='import zlib,base64;exec(zlib.decompress(base64.b64decode(b"'+enc+'")))'
remote="test -t 0 && test -t 1 || exit 41; sudo -k /usr/bin/python3 -I -c '"+arg+"'"
assert shlex.split(remote.split('; sudo ')[-1])==['-k','/usr/bin/python3','-I','-c',arg]
ps=P('docs/archive/20261216-isp-tuning_KO.md').read_text().split('### Windows PowerShell 전송 3\n\n')[1].split('\n')[1:7]
assert '0198dab5' in ps[-1]
ps='\n'.join(ps)+r"""
$cfg=Join-Path $d ssh_config
$exe="$env:WINDIR\System32\OpenSSH\ssh.exe"
$act='@ACTION@'
$line='-tt -F "'+$cfg+'" -o BatchMode=yes -o StrictHostKeyChecking=yes -o ClearAllForwardings=yes -o ServerAliveInterval=10 e850 "'+$act.Replace('"','\"')+'"'
if($line.Length -gt 7400){throw 'args'}
$child=@'
$ErrorActionPreference="Stop"
$host.UI.RawUI.WindowTitle="E850 ISP - stage only"
Write-Host "E850 ISP   |   Stage only. No reboot."
while ((Read-Host 'Type READY and press Enter') -cne 'READY') { Write-Host 'Waiting for READY' }
Write-Host 'Enter your board password only at the sudo prompt.'
$exe="$env:WINDIR\System32\OpenSSH\ssh.exe"
$line=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String('ARGS_B64'))
$proc=Start-Process -FilePath $exe -NoNewWindow -PassThru -ArgumentList $line -Wait
$rc=$proc.ExitCode
Write-Host ('E850 SSH exit '+$rc)
Start-Sleep -Seconds 6
exit $rc
'@
$child=$child.Replace('ARGS_B64',[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($line)))
$code=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($child))
if($code.Length -gt 31000){throw 'child too long'}
$p=Start-Process -FilePath "$PSHOME\powershell.exe" -ArgumentList @('-NoProfile','-EncodedCommand',$code) -PassThru
'WINDOW_READY'
if(!$p.WaitForExit(300000)){throw 'User window still open'}
'SSH_RC='+$p.ExitCode
exit $p.ExitCode
"""
ps=ps.replace('@ACTION@',remote.replace("'","''"))
assert len(ps)<7600 and sys.argv[1:] in (['dry'],['send'])
print('ROOT_PROGRAM',hashlib.sha256(blob).hexdigest(),len(ps),flush=True)
if sys.argv[1]=='send':
 sys.exit(s.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],check=False,timeout=320).returncode)
PY
```

### 링크 수 분기 재현

WSL Ubuntu · SHA256 `0c28f43506eee68236a9c85f16a56a9195cccc513f5e88cb6e3af2a51d533a23`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,os,tempfile
doc=P('docs/archive/20261216-isp-stage_KO.md').read_text()
def get(title):
 b=doc.split('### '+title+'\n')[1].split("blob=r'''")[1].split("'''.encode()")[0].encode()
 g={'__name__':'test'}
 exec(b,g)
 return g
with tempfile.TemporaryDirectory() as d:
 p=P(d)/'fimc-is.ko';p.write_bytes(b'x');h=hashlib.sha256(b'x').hexdigest()
 old=get('관리자 분리 배치');new=get('입력 대기와 실제 원본 링크 수 반영')
 old['orig']=new['orig']=P(d)
 def check(g,good):
  try:g['checked'](p,h,1)
  except RuntimeError:assert not good
  else:assert good
 check(new,False)
 os.link(p,P(d)/'second')
 check(old,False);check(new,True)
 new['orig']=P(d)/'other';check(new,False)
 new['orig']=P(d)
 os.link(p,P(d)/'third');check(new,False)
print('5 inode cases')
PY
```

### 기존 방식의 소스 전송과 창 실행

WSL Ubuntu · SHA256 `5f82c5225e6c318bceea8ea4b2ff049dff2c610369f59438f37ab7792acaee9b`

```bash
python3 -I - run <<'PY'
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
boot='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a'
gate='set -eu; test "$(id -u)" -ge 1000; test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = '+boot+'; '
def sha(b):return hashlib.sha256(b).hexdigest()
import sys
f=P('tools/boot-stabilization/Stage-E850Isp.ps1').resolve()
assert sha(f.read_bytes())=='2d004dee35c1f710ab1d954e7e4934eaa44866b538062daff56655f32e3bb02c'
b=f.with_name('e850-isp-stage.py').read_bytes()
assert sha(b)=='48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'
compile(b,'stage','exec')
win=s.check_output(['wslpath','-w',f],text=True).strip()
assert "'" not in win and '"' not in win
cmd=['powershell.exe','-NoProfile','-NonInteractive','-File',win,'-CheckOnly']
r=s.run(cmd,timeout=15,capture_output=True)
if r.returncode:print(r.stderr.decode('cp949',errors='replace')[:280]);sys.exit(1)
assert r.stdout.strip()==b'STAGE_LAUNCHER_CHECK'
print('STAGE_LAUNCHER_CHECK',flush=True)
tmp='/dev/shm/e850-isp-064c312a5d5fbae2ca'
if sys.argv[1]=='upload':
 out=ssh(gate+'test ! -e /opt/e850-isp-4225e64c; cd '+tmp+'; test "$(stat -c %u:%a .)" = 1000:700; umask 077; set -C; cat > stage.py; sha256sum stage.py',b)
 assert out.split()==[sha(b).encode(),b'stage.py']
 print('SOURCE_HASH_OK',flush=True)
elif sys.argv[1]=='run':
 assert ssh(gate+'test ! -e /opt/e850-isp-4225e64c; cd '+tmp+'; sha256sum stage.py').split()==[sha(b).encode(),b'stage.py']
 code=r"""
$ErrorActionPreference="Stop"
$f='__FILE__'
if((Get-FileHash -LiteralPath $f).Hash -ne '2d004dee35c1f710ab1d954e7e4934eaa44866b538062daff56655f32e3bb02c'){throw "source"}
$x=Start-Process -FilePath "$PSHOME\powershell.exe" -PassThru -ArgumentList @("-NoProfile","-File",('"' + $f + '"'))
"WINDOW_READY"
if(!$x.WaitForExit(300000)){throw 'Interactive window still open'}
"SSH_RC="+$x.ExitCode
exit $x.ExitCode
"""
 sys.exit(s.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code.replace('__FILE__',win)],timeout=320).returncode)
else:raise ValueError()
PY
```

## 실제 관리자 검사

첫 창은 종료 1, 배치 전이었다. Enter와 인증 결과는 기록되지 않았다. 기존 모듈 링크 수 2, 이전 검사와의 불일치가 별도로 확인됐다. R156 수정본은 인코딩 창을 시작하는 단계에서 Windows 액세스 거부로 종료됐다. R157에서 위 명령의 run 인수를 upload로 바꿔 실행해 두 해시를 먼저 확인했다. run으로 실행해 사용자가 직접 입력하는 창을 열었다. SSH_RC=0. 같은 세션의 비밀 입력을 수집하지 않았다.

기존 폴더·서비스는 불변, /opt/e850-isp-4225e64c root:root 0700 생성 확인. 8개 입력 원본과 저장본 각각 해시 확인, state(False), dt_preflight, files, baseline, authorized 복사 및 디렉터리 fsync 통과. 보드의 서비스는 active, ext4 오류 0. 실행 중 모듈은 기존 구성이다. 이번 실행은 특정 부팅에 한정하며 추후 신규 실습자용 설치기가 아니다. 추가 실행은 같은 디렉터리 존재 시 중단한다.

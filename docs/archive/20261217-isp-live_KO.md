
# OV5647 하드웨어 ISP의 색 보정과 원격 창 검증

[4슬롯 수신과 Xfce 창 실측](20261217-isp-window_KO.md) 이후의 실험 이력이다. 아래 제어기는 해당 1회 부팅과 앞 단계의 비공개 관측에 한정된다. 최종 설치 절차와 구분한다. 실물과 모의 결과를 구분하고 사용자 영상과 원문 로그는 게시하지 않는다.

### Windows E850 창과 SSH 터널 확인

WSL Ubuntu · SHA256 `88e968bc98252d17b8c998dd9dc36e3ed9ba90ce882dda0a7d93d6a609e1ebe2`

```bash
python3 -I - <<'PY'
import subprocess
ps="$ErrorActionPreference=\"Stop\"\n$d=Join-Path $env:LOCALAPPDATA 'E850Remote'\n$vw=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq \"$d\\vncviewer.exe\"})\n\"COUNT=\"+$vw.Count\nif($vw.Count -ne 1){exit 12}\n$p=$vw[0]\n$meta=Get-CimInstance Win32_Process -Filter (\"ProcessID=\"+$p.Id)\nif(($meta.CommandLine -notmatch '127\\.0\\.0\\.1::15990') -or (Get-FileHash $p.Path).Hash -ne '58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9'){throw \"viewer\"}\n$links=@(Get-NetTCPConnection -OwningProcess $p.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count\nif($links -ne 1 -or !$p.Responding -or $p.MainWindowTitle -notmatch '.+ - TigerVNC$'){throw \"session\"}\nAdd-Type -AssemblyName System.Drawing\nAdd-Type -TypeDefinition @\"\nusing System;\nusing System.Runtime.InteropServices;\npublic class RemoteRect {\n[DllImport(\"user32.dll\")] public static extern bool GetClientRect(IntPtr hwnd,out System.Drawing.Rectangle r);\n[DllImport(\"user32.dll\")] public static extern bool IsIconic(IntPtr hwnd);\n[DllImport(\"user32.dll\")] public static extern bool IsWindowVisible(IntPtr hwnd);\n[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();\n}\n\"@ -ReferencedAssemblies System.Drawing\n[void][RemoteRect]::SetProcessDPIAware()\n$h=$p.MainWindowHandle\n$r=New-Object Drawing.Rectangle\nif(![RemoteRect]::GetClientRect($h,[ref]$r)){throw \"bounds\"}\n\"VNC_OK \"+$r.Width+\" \"+$r.Height+\" min=\"+[RemoteRect]::IsIconic($h)+\" visible=\"+[RemoteRect]::IsWindowVisible($h)"
checker='$err=$null;[void][Management.Automation.Language.Parser]::ParseInput([System.Console]::In.ReadToEnd(),[ref]$null,[ref]$err);if($err.Count){exit 99}'
args=['powershell.exe','-NoProfile','-NonInteractive','-Command']
subprocess.run(args+[checker],input=ps.encode('ascii'),check=True)
r=subprocess.run(args+[ps],capture_output=True,timeout=20)
print('RC',r.returncode,r.stdout.decode('ascii',errors='replace').strip(),len(r.stderr))
raise SystemExit(r.returncode)
PY
```

### 192번째 입력과 밝은 영역 분석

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

### 4700 K 색 행렬 유지 및 수정 제어값 대조

WSL Ubuntu · SHA256 `e64ddca9103e7c174eefbca7fdb4a084cf71b0de8185300f11bc8fe150059e0a`

```bash
python3 -IB - <<'PY'
import hashlib,runpy
from pathlib import Path as P
m=runpy.run_path('tools/desktop/e850_ov5647_color.py')
c=m['reference_color'](P('/tmp/e850-color-bVjudNUM/ov5647.json'),4700)
print(hashlib.sha256(bytes(c)).hexdigest(),tuple(c.gains))
c.gains[0]=1.205
c.gains[3]=1.212
m['_check_controls'](1,c)
print(hashlib.sha256(bytes(c)).hexdigest(),tuple(c.gains))
PY
```

### 원격 창의 관측 범위와 권한 확인

WSL Ubuntu · SHA256 `cf8e06e0da885baca70ef2974900a9e952400e6d3a86a185420dc8fcde443e2e`

```bash
python3 -I - <<'PY'
import subprocess
ps="$ErrorActionPreference=\"Stop\"\n$d=Join-Path $env:LOCALAPPDATA 'E850Remote'\n$vw=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq \"$d\\vncviewer.exe\"})\n\"COUNT=\"+$vw.Count\nif($vw.Count -ne 1){exit 12}\n$p=$vw[0]\n$meta=Get-CimInstance Win32_Process -Filter (\"ProcessID=\"+$p.Id)\nif(($meta.CommandLine -notmatch '127\\.0\\.0\\.1::15990') -or (Get-FileHash $p.Path).Hash -ne '58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9'){throw \"viewer\"}\n$links=@(Get-NetTCPConnection -OwningProcess $p.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count\nif($links -ne 1 -or !$p.Responding -or $p.MainWindowTitle -notmatch '.+ - TigerVNC$'){throw \"session\"}\nAdd-Type -AssemblyName System.Drawing\nAdd-Type -TypeDefinition @\"\nusing System;\nusing System.Runtime.InteropServices;\npublic class RemoteRect {\n[DllImport(\"user32.dll\")] static extern bool PrintWindow(IntPtr hwnd,IntPtr dc,uint flags);\n[DllImport(\"user32.dll\")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);\npublic static string Sample(IntPtr h,uint expected) {\n  uint actual;\n  System.Drawing.Rectangle r;\n  if(GetWindowThreadProcessId(h,out actual)==0 || expected!=actual || !IsWindowVisible(h) || IsIconic(h) || !GetClientRect(h,out r) || r.Width!=800 || r.Height!=600)throw new Exception(\"wrong window\");\n  using(var b=new System.Drawing.Bitmap(800,600,System.Drawing.Imaging.PixelFormat.Format24bppRgb)){\n    using(var g=System.Drawing.Graphics.FromImage(b)){\n      var dc=g.GetHdc();\n      try{if(!PrintWindow(h,dc,3))throw new Exception(\"print failed\");}\n      finally{g.ReleaseHdc(dc);}\n    }\n    var grid=new byte[24*18*3];int i=0;\n    for(int y=130;y<480;y+=20)for(int x=170;x<640;x+=20){\n      int red=0,green=0,blue=0;\n      for(int j=-2;j<=2;j+=2)for(int k=-2;k<=2;k+=2){\n        var a=b.GetPixel(x+k,y+j);red+=a.R;green+=a.G;blue+=a.B;\n      }\n      grid[i++]=(byte)(red/9);grid[i++]=(byte)(green/9);grid[i++]=(byte)(blue/9);\n    }\n    if(i!=grid.Length)throw new Exception(\"length\");\n    return Convert.ToBase64String(grid);\n  }\n}\n[DllImport(\"user32.dll\")] public static extern bool GetClientRect(IntPtr hwnd,out System.Drawing.Rectangle r);\n[DllImport(\"user32.dll\")] public static extern bool IsIconic(IntPtr hwnd);\n[DllImport(\"user32.dll\")] public static extern bool IsWindowVisible(IntPtr hwnd);\n[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();\n}\n\"@ -ReferencedAssemblies System.Drawing\n[void][RemoteRect]::SetProcessDPIAware()\n$h=$p.MainWindowHandle\n$r=New-Object Drawing.Rectangle\nif(![RemoteRect]::GetClientRect($h,[ref]$r)){throw \"bounds\"}\n\"VNC_OK \"+$r.Width+\" \"+$r.Height+\" min=\"+[RemoteRect]::IsIconic($h)+\" visible=\"+[RemoteRect]::IsWindowVisible($h)\n$sw=[Diagnostics.Stopwatch]::StartNew()\ndo {\n $t=$sw.ElapsedMilliseconds\n $data=[RemoteRect]::Sample($h,$p.Id)\n \"V \"+$t+\" \"+$sw.ElapsedMilliseconds+\" \"+$data\n Start-Sleep -Milliseconds 40\n} while($sw.ElapsedMilliseconds -lt 250)\n$p.Refresh()\nif($p.HasExited -or $p.MainWindowHandle -ne $h -or $p.MainWindowTitle -notmatch '.+ - TigerVNC$'){throw 'changed'}\n\"END\""
checker='$err=$null;[void][Management.Automation.Language.Parser]::ParseInput([System.Console]::In.ReadToEnd(),[ref]$null,[ref]$err);if($err.Count){exit 99}'
args=['powershell.exe','-NoProfile','-NonInteractive','-Command']
subprocess.run(args+[checker],input=ps.encode('ascii'),check=True)
import hashlib,base64,statistics,tempfile,os
from pathlib import Path as P
os.umask(0o077)
r=subprocess.run(args+[ps],capture_output=True,timeout=16.25)
rows=r.stdout.decode("ascii",errors="replace").splitlines()
print("pc",r.returncode,len(rows),len(r.stderr))
assert r.returncode==0 and not r.stderr and rows[:2]==["COUNT=1","VNC_OK 800 600 min=False visible=True"] and rows[-1]=="END"
prev=-1
a=[]
for row in rows[2:-1]:
 v,t,u,s=row.split()
 b=base64.b64decode(s,validate=True)
 assert v=='V' and 0<=int(t)<=int(u) and prev<int(t) and len(b)==1296
 a.append(b)
 prev=int(u)
assert len(a)>=2 and max(max(b)-min(b) for b in a)>25
print('grid',len(a),len(set(a)),prev,'ms')

PY
```

### Windows 원격 창 내부의 색 격자만 45초 관측

WSL Ubuntu · SHA256 `febcbe850ce7e5afde02d47af5fc2fe47ae5cfed4b095c69112dbab3bf421dca`

```bash
python3 -I - <<'PY'
import subprocess
ps="$ErrorActionPreference=\"Stop\"\n$d=Join-Path $env:LOCALAPPDATA 'E850Remote'\n$vw=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq \"$d\\vncviewer.exe\"})\n\"COUNT=\"+$vw.Count\nif($vw.Count -ne 1){exit 12}\n$p=$vw[0]\n$meta=Get-CimInstance Win32_Process -Filter (\"ProcessID=\"+$p.Id)\nif(($meta.CommandLine -notmatch '127\\.0\\.0\\.1::15990') -or (Get-FileHash $p.Path).Hash -ne '58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9'){throw \"viewer\"}\n$links=@(Get-NetTCPConnection -OwningProcess $p.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count\nif($links -ne 1 -or !$p.Responding -or $p.MainWindowTitle -notmatch '.+ - TigerVNC$'){throw \"session\"}\nAdd-Type -AssemblyName System.Drawing\nAdd-Type -TypeDefinition @\"\nusing System;\nusing System.Runtime.InteropServices;\npublic class RemoteRect {\n[DllImport(\"user32.dll\")] static extern bool PrintWindow(IntPtr hwnd,IntPtr dc,uint flags);\n[DllImport(\"user32.dll\")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);\npublic static string Sample(IntPtr h,uint expected) {\n  uint actual;\n  System.Drawing.Rectangle r;\n  if(GetWindowThreadProcessId(h,out actual)==0 || expected!=actual || !IsWindowVisible(h) || IsIconic(h) || !GetClientRect(h,out r) || r.Width!=800 || r.Height!=600)throw new Exception(\"wrong window\");\n  using(var b=new System.Drawing.Bitmap(800,600,System.Drawing.Imaging.PixelFormat.Format24bppRgb)){\n    using(var g=System.Drawing.Graphics.FromImage(b)){\n      var dc=g.GetHdc();\n      try{if(!PrintWindow(h,dc,3))throw new Exception(\"print failed\");}\n      finally{g.ReleaseHdc(dc);}\n    }\n    var grid=new byte[24*18*3];int i=0;\n    for(int y=130;y<480;y+=20)for(int x=170;x<640;x+=20){\n      int red=0,green=0,blue=0;\n      for(int j=-2;j<=2;j+=2)for(int k=-2;k<=2;k+=2){\n        var a=b.GetPixel(x+k,y+j);red+=a.R;green+=a.G;blue+=a.B;\n      }\n      grid[i++]=(byte)(red/9);grid[i++]=(byte)(green/9);grid[i++]=(byte)(blue/9);\n    }\n    if(i!=grid.Length)throw new Exception(\"length\");\n    return Convert.ToBase64String(grid);\n  }\n}\n[DllImport(\"user32.dll\")] public static extern bool GetClientRect(IntPtr hwnd,out System.Drawing.Rectangle r);\n[DllImport(\"user32.dll\")] public static extern bool IsIconic(IntPtr hwnd);\n[DllImport(\"user32.dll\")] public static extern bool IsWindowVisible(IntPtr hwnd);\n[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();\n}\n\"@ -ReferencedAssemblies System.Drawing\n[void][RemoteRect]::SetProcessDPIAware()\n$h=$p.MainWindowHandle\n$r=New-Object Drawing.Rectangle\nif(![RemoteRect]::GetClientRect($h,[ref]$r)){throw \"bounds\"}\n\"VNC_OK \"+$r.Width+\" \"+$r.Height+\" min=\"+[RemoteRect]::IsIconic($h)+\" visible=\"+[RemoteRect]::IsWindowVisible($h)\n$sw=[Diagnostics.Stopwatch]::StartNew()\ndo {\n $t=$sw.ElapsedMilliseconds\n $data=[RemoteRect]::Sample($h,$p.Id)\n \"V \"+$t+\" \"+$sw.ElapsedMilliseconds+\" \"+$data\n Start-Sleep -Milliseconds 40\n} while($sw.ElapsedMilliseconds -lt 45000)\n$p.Refresh()\nif($p.HasExited -or $p.MainWindowHandle -ne $h -or $p.MainWindowTitle -notmatch '.+ - TigerVNC$'){throw 'changed'}\n\"END\""
checker='$err=$null;[void][Management.Automation.Language.Parser]::ParseInput([System.Console]::In.ReadToEnd(),[ref]$null,[ref]$err);if($err.Count){exit 99}'
args=['powershell.exe','-NoProfile','-NonInteractive','-Command']
subprocess.run(args+[checker],input=ps.encode('ascii'),check=True)
import hashlib,base64,statistics,tempfile,os
from pathlib import Path as P
os.umask(0o077)
r=subprocess.run(args+[ps],capture_output=True,timeout=61)
rows=r.stdout.decode("ascii",errors="replace").splitlines()
print("pc",r.returncode,len(rows),len(r.stderr))
assert r.returncode==0 and not r.stderr and rows[:2]==["COUNT=1","VNC_OK 800 600 min=False visible=True"] and rows[-1]=="END"
prev=-1
a=[]
for row in rows[2:-1]:
 v,t,u,s=row.split()
 b=base64.b64decode(s,validate=True)
 assert v=='V' and 0<=int(t)<=int(u) and prev<int(t) and len(b)==1296
 a.append(b)
 prev=int(u)
assert len(a)>=2 and max(max(b)-min(b) for b in a)>25
print('grid',len(a),len(set(a)),prev,'ms')
d=P(tempfile.mkdtemp(prefix="e850-vnc-grid-",dir=P.home()/".local/share/e850-evidence"))
p=d/'grid.txt'
with p.open("xb") as f:f.write(r.stdout)
print(d.name,len(r.stdout),hashlib.sha256(p.read_bytes()).hexdigest())
PY
```

### ARM64 세션과 색 제어값 및 표시 연결 모의 42

WSL Ubuntu · SHA256 `ca896d840bce67faf73b8930ba6d116df356453742fb280cdbd50372720f2d0c`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=7288,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\n color=co.Color.from_buffer_copy(bytes(color))\n color.gains[0]=1.205\n color.gains[3]=1.212\n co._check_controls(1,color)\n need(sha(bytes(color))=='f57f259bf45e4c8576d927315ac658cc94976783e0a906dee6b72281633fd817','gains')\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=7288,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,192):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,192,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==192 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\nmissed={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  # Round trip on Tk's own connection before the second X connection reads.\\n  window.winfo_pointerxy()\\n  b=pixels(panel)\\n  samples[n]=b\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in missed.items():\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\n print('X11_UNMATCHED',len(missed),flush=True)\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\nif missed:raise RuntimeError('X11 frame discrepancy')\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=189,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'light'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'light_requested').exists(),'already_requested')\n with (candidate/'light_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
  mon=cam.Monitor(rd);mon.last=7288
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

### 커널 이력과 중단·복구 모의 42

WSL Ubuntu · SHA256 `68e941b524769bd20dd4b89767f7f96a9ba806ed5a1a687efdf8cb6e492b68a5`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.drain(False,rows)\n need(mon.last>=7288,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef tail(work,initial):\n # Independent readback after the last monitor check, including failures.\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  rows=[]\n  for _ in range(18000):\n   try:b=os.read(fd,65536)\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if rows:raise\n    continue\n   n=int(b.split(b',',2)[1])\n   if n<initial:continue\n   need(n==initial+len(rows),'tail_gap')\n   rows.append(b)\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\n color=co.Color.from_buffer_copy(bytes(color))\n color.gains[0]=1.205\n color.gains[3]=1.212\n co._check_controls(1,color)\n need(sha(bytes(color))=='f57f259bf45e4c8576d927315ac658cc94976783e0a906dee6b72281633fd817','gains')\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=7288,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,192):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,192,time.monotonic_ns()+10_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==192 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\nmissed={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  # Round trip on Tk's own connection before the second X connection reads.\\n  window.winfo_pointerxy()\\n  b=pixels(panel)\\n  samples[n]=b\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in missed.items():\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\n print('X11_UNMATCHED',len(missed),flush=True)\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\nif missed:raise RuntimeError('X11 frame discrepancy')\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=189,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'light'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'light_requested').exists(),'already_requested')\n with (candidate/'light_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
hist9=(d/'e850-isp-history-au_nlt_i/prefix.kmsg').read_bytes()
msgs+=[split(hist9)[n-5046].split(b';',1)[1].strip() for n in []]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4',b'corrupt5',b'corrupt6',b'corrupt7',b'corrupt8',b'corrupt9']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist9)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'7290' if msg==b'gap' else b'7289')+b',234,-;'+msg+b'\n']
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
   if str(path)=='/run/e850-isp-archive-41':return hist9+(b'!' if msg==b'corrupt9' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==7289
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

### ISP 수동 색 제어값 변경 시험 42

WSL Ubuntu · SHA256 `28b6c74d9fc39152ec31f98821364dce0250e4e92569260dd5b8e07151931667`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+75\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"]}\\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\\ncandidate=base/'stream-39bb57f2b9da48bb'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n def add36(rows,b):\\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\\n  c=split(b,2420,4401)\\n  need(rows[2420:]==c[:1651],'overlap 36')\\n  rows=rows[:2420]+c\\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\\n  return rows\\n prev=P('/run/e850-isp-archive-36')\\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\\n rows=add36(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\\n def add37(rows,b):\\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\\n  c=split(b,2787,4793)\\n  need(rows[2787:]==c[:1615],'overlap 37')\\n  rows=rows[:2787]+c\\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\\n  return rows\\n prev=P('/run/e850-isp-archive-37')\\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\\n rows=add37(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\\n def add38(rows,b):\\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\\n  c=split(b,3407,5461)\\n  need(rows[3407:]==c[:1387],'overlap 38')\\n  rows=rows[:3407]+c\\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\\n  return rows\\n prev=P('/run/e850-isp-archive-38')\\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\\n rows=add38(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\\n def add39(rows,b):\\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\\n  c=split(b,3825,5911)\\n  need(rows[3825:]==c[:1637],'overlap 39')\\n  rows=rows[:3825]+c\\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\\n  return rows\\n prev=P('/run/e850-isp-archive-39')\\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\\n rows=add39(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\\n def add40(rows,b):\\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\\n  c=split(b,4260,6378)\\n  need(rows[4260:]==c[:1652],'overlap 40')\\n  rows=rows[:4260]+c\\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\\n  return rows\\n prev=P('/run/e850-isp-archive-40')\\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\\n rows=add40(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\\n def add41(rows,b):\\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\\n  c=split(b,5046,7288)\\n  need(rows[5046:]==c[:1333],'overlap 41')\\n  rows=rows[:5046]+c\\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\\n  return rows\\n prev=P('/run/e850-isp-archive-41')\\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\\n rows=add41(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.drain(False,rows)\\n need(mon.last>=7288,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef tail(work,initial):\\n # Independent readback after the last monitor check, including failures.\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  rows=[]\\n  for _ in range(18000):\\n   try:b=os.read(fd,65536)\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if rows:raise\\n    continue\\n   n=int(b.split(b',',2)[1])\\n   if n<initial:continue\\n   need(n==initial+len(rows),'tail_gap')\\n   rows.append(b)\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n need(rows and b''.join(rows[1:]).startswith((work/'camera.kmsg').read_bytes()),'tail_overlap')\\n with (work/'tail.kmsg').open('xb') as f:f.write(b''.join(rows))\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x=c.string_at(s,144)\\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\\n    y=c.string_at(ptr,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work,sink):\\n cam,ops,co,lib,color,render=comps\\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\\n color=co.Color.from_buffer_copy(bytes(color))\\n color.gains[0]=1.205\\n color.gains[3]=1.212\\n co._check_controls(1,color)\\n need(sha(bytes(color))=='f57f259bf45e4c8576d927315ac658cc94976783e0a906dee6b72281633fd817','gains')\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=7288,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   if req==1:csi_state(True)\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (4,192):samples[req]=(nv,ba)\\n   return req<=3 or sink.offer(nv)\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,192,time.monotonic_ns()+10_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==192 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\\n directory(base,0)\\n directory(candidate,0)\\n for key,pin in updates.items():checked(dest(key),pin)\\n current()\\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\\ndef csi_state(active):\\n n=P('/proc/device-tree/is_sensor1@14410000')\\n need((n/'interrupt-names').read_bytes().split(b'\\\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\\n d=P('/sys/kernel/irq/139')\\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\\n if active:\\n  verify_irq(139,'4')\\n  say('CSI_ON_CPU4')\\ndef getirq():\\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\\n irq={}\\n for row in read('/proc/interrupts').splitlines():\\n  a=row.split()\\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\\n   i=int(a[0][:-1])\\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\\n   irq[i]=list(map(int,a[1:9]))\\n need(irq.keys()==routes.keys(),'irqs')\\n return irq\\ndef verify_irq(i,mode):\\n p=P('/proc/irq')/str(i)\\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\\ndef change_irq(i,mode):\\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\\n b=(mode+'\\\\n').encode('ascii')\\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\\n try:need(os.write(fd,b)==len(b),'irq_write')\\n finally:os.close(fd)\\n verify_irq(i,mode)\\n@contextmanager\\ndef split_irq(cam):\\n healthy(cam)\\n before=getirq()\\n csi_state(False)\\n for i in [*routes,139]:verify_irq(i,'0-7')\\n changed=[]\\n try:\\n  for i,(_,cpu) in routes.items():\\n   changed.append(i)\\n   change_irq(i,str(cpu))\\n  changed.append(139)\\n  change_irq(139,'4')\\n  say('IRQ_PREPARED')\\n  try:\\n   yield\\n  finally:\\n   after=getirq()\\n   csi_state(False)\\n   verify_irq(139,'4')\\n   for i,(_,cpu) in routes.items():\\n    delta=[a-b for a,b in zip(after[i],before[i])]\\n    say('IRQ',i,*delta)\\n    verify_irq(i,str(cpu))\\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\\n finally:\\n  errors=[]\\n  for i in reversed(changed):\\n   try:change_irq(i,'0-7')\\n   except BaseException as e:\\n    why(e)\\n    errors.append(i)\\n  need(not errors,'irq_restore')\\n  say('IRQ_RESTORED',len(changed))\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(6,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_6_7')\\nviewroot=P('/run/e850-isp')\\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\\nviewfiles={\\\"e850_isp_stream.py\\\":[3864,\\\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\\\"],\\\"e850-preview.py\\\":[16788,\\\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\\\"]}\\nobserver=\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\nmissed={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n in (4,24,64):\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\n  window.winfo_pointerxy()\\\\n  b=pixels(panel)\\\\n  samples[n]=b\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\\\nassert mod['isp_status']()[0][-1][1]=='Available'\\\\ntry:mod['isp']()\\\\nfinally:\\\\n for n,b in missed.items():\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\"\\napp=viewroot/'client-883035b2d5d94147'\\ndef stage_display():\\n current()\\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\\n for p in (viewroot,app):\\n  st=p.lstat()\\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\\n for k,(n,h) in parts.items():\\n  p=app/k\\n  integrity(p,h)\\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\\n current()\\ndef one_view(comps,work,nonce):\\n import runpy\\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n with tx['listener'](1000) as server:\\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\\n  try:\\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\\n    with tx['Output'](client) as sink:\\n     attempt(comps,work,sink)\\n  finally:\\n   try:out,_=proc.communicate(timeout=3)\\n   except sp.TimeoutExpired:\\n    proc.terminate()\\n    out,_=proc.communicate(timeout=2)\\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\\n   report=re.search(rb'(?m)^X11 (\\\\d{1,5}) (\\\\d{1,9}) (\\\\d) (\\\\d)$',out)\\n   if report:say('DISPLAY',*map(int,report.groups()))\\n   say('VIEWER_EXIT',proc.returncode)\\n say('SENT',sink.sent)\\n need(not proc.returncode and report and 64<=sink.sent<=189,'display_output')\\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'light'\\n work.mkdir(0o700)\\n comps=setup()\\n stage_display()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'light_requested').exists(),'already_requested')\\n with (candidate/'light_requested').open('x') as f:f.write(nonce)\\n with split_irq(cam):\\n  capture(comps,work,cam,console,nonce)\\ndef capture(comps,work,cam,console,nonce):\\n pid=os.fork()\\n if not pid:\\n  try:\\n   one_view(comps,work,nonce)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<16,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*6)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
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

### 16:09 KST 결과

b53b002의 192/192 ISP 실측을 보존했다. 다음은 1회 부팅 그대로 4700 K 색 행렬의 R/B gain만 바꾸고 Windows 원격 창과 대조한다. 실행 전이다. WSL에서 #41 192번의 (180,36)~(284,86) 짝수 좌표 중 Y 90~220인 1267곳의 BGGR 중앙값은 196/183/182/209, 출력 RGB는 234/186/219다. 무채색으로 추정한 밝은 영역으로 R/B 이득 1.3801/1.3014를 1.205/1.212로 낮추는 가설이다. 기준 색표가 없어 절대 교정으로 보지 않는다. 입력 52 B f433a78d… → f57f259bf45e4c8576d927315ac658cc94976783e0a906dee6b72281633fd817. 실제 입력·출력 비교 전에는 제어 반영 미확인이다. Windows에서 인증된 E850용 TigerVNC 1개, 전용 로컬 터널, 800×600 표시, COM12 및 별도 FTDI 연결을 확인했다. 창 중앙 24×18 RGB 격자 판독 모의 3회 성공. 전체 PC 화면을 수집하지 않는다. WSL에서 생성 중 함수 정의에 잘못 삽입한 코드가 컴파일 단계에서 걸려 호출부 줄 전체로 한정해 고쳤다. 수정 후 제어기 dfdcaeafed958f8654d817196f6e978a8e079cfe73bb09a3f8c33da6bf143dd6 및 전송본, ARM64 ABI 5항목, 192쌍 및 닫기·로그 공백·76°C 중단 모의, seq 7288 이후 신규 오류와 이력 변조, IRQ 17경로, COM12 40단계 최장 912 및 FTDI 수신 전용 바인딩을 검증했다. 원래 마스크, 런타임 전원, 펌웨어 검색 경로와 전체 로그를 대조한다.

### 개인 결과 회수 42

WSL Ubuntu · SHA256 `b6e133e91c3f9d35789f0c88a2cdbec96ab46a5da53e895c8a5734c56f010769`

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
token,extent,expected='dd2666e3b75f',1679360,'46e0d5a2d5eaf66187f2e63e089a10c9784e2c81b64a0e6a8e3488b9571a9446'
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

### 커널과 종료 기록 판독 42

WSL Ubuntu · SHA256 `c9377100ed7ef3e1d8f82c27f6133ae258e1f1e93a5705d63e2d79e99676f5d1`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-ovodinqf'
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

### 영상 쌍 집계 42

WSL Ubuntu · SHA256 `7ac72dd134aa6f2c282781b3fb9186b6a208b80bf848d0b7451c2dabffe2437d`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-ovodinqf'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='46e0d5a2d5eaf66187f2e63e089a10c9784e2c81b64a0e6a8e3488b9571a9446'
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

### 상태 대조와 원문 보존 42

WSL Ubuntu · SHA256 `424dfcc019f81337e9a60305325c5668e251682e2cace3bf09b0f5989efad3a9`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'exec(\"import os,hashlib\\nf=os.open(\\\"/dev/kmsg\\\",os.O_NONBLOCK)\\nos.lseek(f,0,0)\\na=[]\\nfor i in range(18000):\\n try:b=os.read(f,65536)\\n except BlockingIOError:break\\n except BrokenPipeError:a=[];continue\\n a.append(b)\\nassert a\\nb=b\\\"\\\".join(a)\\nwith open(\\\"/run/e850-isp-archive-42\\\",\\\"xb\\\") as q:q.write(b)\\nprint(\\\"OBS=RANGE:%s:%s:%s:%s\\\"%(a[0].split(b\\\",\\\")[1].decode(),a[-1].split(b\\\",\\\")[1].decode(),len(b),hashlib.sha256(b).hexdigest()))\")'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)","p=/proc/irq/139;echo OBS=CSI:$(cat /sys/kernel/irq/139/hwirq):$(wc -c </sys/kernel/irq/139/actions):$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\")"]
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

### 후속 이력 회수 42

WSL Ubuntu · SHA256 `b2ccf46b504d59e6e705f152033b422418f501467d87ed80039abb8d3b97038f`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-42\",\"rb\").read(); assert len(r)==157216 and hashlib.sha256(r).hexdigest()==\"cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4\";f=open(\"/dev/shm/e850-history-cb9e36101fc6\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-cb9e36101fc6')
assert len(r)==157216 and hashlib.sha256(r).hexdigest()=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 42

WSL Ubuntu · SHA256 `0370f5e9818aeac36ab6584ac7b083f197cdee75ef0a7f6d09a102032f496bfc`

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
def add42(rows,b):
 need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')
 c=split(b,5985,8274)
 need(rows[5985:]==c[:1304],'overlap 42')
 rows=rows[:5985]+c
 need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')
 return rows
rows=add42(rows,(d/'e850-isp-history-7wot6n00/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=7288:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### Xfce 138회와 표시 표본 3장

WSL Ubuntu · SHA256 `2a3d68595325a5fe98e5e46366ad6459ae4f753b0ad3124f729fdb32334c0a17`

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
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d; cd /dev/shm/e850-x11-dd2666e3b75f; test "$(stat -c %a.%u .)" = 700.1000; set -- display.json; for i in 4 24 64; do for ext in ppm expected; do if test -f "$i.$ext"; then set -- "$@" "$i.$ext";fi;done;done; for f in "$@"; do test -f "$f" && ! test -L "$f" && test "$(stat -c %u.%h "$f")" = 1000.1 && test "$(stat -c %s "$f")" -le 921615;done; tar --format=ustar -cf - "$@"'
s.run(['sh','-n','-c',cmd],check=True)
a=ssh(cmd)
assert 0<len(a)<6000000
root=P.home()/'.local/share/e850-evidence/e850-isp-observation-ovodinqf'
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

### 색 이득 조절 전후의 무채색 추정 영역

WSL Ubuntu · SHA256 `4124816d0f45f927c0963181f6e659a127f6769174b879c3fddb8c9c8fdd8c08`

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
for folder,k in [('e850-isp-observation-ovodinqf','192')]:
 p=d/folder/'frame'
 y=(p/(k+'.nv12')).read_bytes()
 raw=(p/(k+'.ba81')).read_bytes()
 print(folder,k)
 for l,t,r,b in [(180,36,284,86),(112,72,176,110),(280,62,354,96),(76,136,162,160),(266,104,308,182),(240,114,292,198)]:
  indices=[640*j+i for j in range(t,b,2) for i in range(l,r,2) if 90<=y[640*j+i]<=220]
  if len(indices)<10:continue
  v=[s.median(raw[j+i] for i in indices) for j in (0,1,640,641)]
  a=[s.median(y[(i//1280)*640+i%640+307200+j] for i in indices) for j in (0,1)]
  rgb=(P('/tmp/e850-isp-view-8ykbp07a')/(k+'.ppm')).read_bytes()[15:]
  med=[s.median(rgb[3*i+j] for i in indices) for j in range(3)]
  print(l,t,len(indices),v,a,med)
PY
```

### VNC 격자와 보드 X11 창의 공간·시간 대조

WSL Ubuntu · SHA256 `47bfba6cf9974df6e514cb60c56b12714f8fe3c492096cc5685001e965af0130`

```bash
python3 -IB - <<'PY'
import base64,hashlib,statistics as st,math
from pathlib import Path as P
path=P.home()/'.local/share/e850-evidence'
grid=(path/'e850-vnc-grid-myj1agku'/'grid.txt').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(grid)=='d079adbffad65493808f7519be7ab5f3f3e629f0ba0f2af22e7b5c8bd5d48bb7'
ts=[]; gs=[]
for row in grid.splitlines()[2:-1]:
 m,t,u,s=row.split()
 ts.append(int(t))
 gs.append(base64.b64decode(s,validate=True))
assert all(len(g)==1296 for g in gs)
refs=[]
for n,h in {"4.ppm":"6bc815fef6772efe5a3f89dc530c8522e319606a9e1bedaaf807d445f46fb539","24.ppm":"5f907dda9627c676194bb278b72aca6bbb1d83162e1ae1edb88c064305e59283","64.ppm":"83d95ffb353dd81042aa0da6ceb563de9e27e3ecc68d6f7953b2bbcb580355f9"}.items():
 b=(path/'e850-isp-observation-ovodinqf/xfce'/n).read_bytes()
 assert sha(b)==h and b.startswith(b'P6\n640 480\n255\n')
 refs.append(b[15:])
def sample(b,left,top):
 for y in range(130-top,480-top,20):
  for x in range(170-left,640-left,20):
   p=3*(y*640+x)
   for z in range(3):
    yield sum(b[p+j*1920+i*3+z] for j in (-2,0,2) for i in (-2,0,2))//9
def mae(g,f):return sum(abs(a-b) for a,b in zip(g,f))/len(f)
def best(x,y):
 d=bytes(sample(refs[-1],x,y))
 return min((mae(g,d),i) for i,g in enumerate(gs) if g!=gs[0]),x,y
v=[bytes(sample(b,80,60)) for b in refs]
def approx(x,y,idx):
 s=bytes(sample(refs[-1],x,y))
 return min(mae(gs[i],s) for i in idx),x,y
idx=sorted(range(len(gs)),key=lambda i:mae(gs[i],v[-1]))[:15]
print('nominal',min(mae(g,v[-1]) for g in gs),'desktop',mae(gs[0],v[-1]))
_,x,y=min(approx(x,y,idx) for x in range(74,91,3) for y in range(48,98,3))
_,x,y=min(approx(a,b,idx) for a in range(x-3,x+4) for b in range(y-3,y+4))
rs=[bytes(sample(b,x,y)) for b in refs]
errors=[min(mae(g,f) for f in rs) for g in gs]
i0=errors[0]
print('origin_estimate',x,y,'desktop',round(i0,2),'best',round(min(errors),2),'last',round(errors[-1],2))
hits=[i for i,e in enumerate(errors) if e<min(20,i0/2)]
if hits:
 a,b=hits[0],hits[-1]
 changes=[i for i in hits if i>a and errors[i-1]<min(20,i0/2) and mae(gs[i],gs[i-1])>0.5]
 print('remote',ts[a],ts[b],len(hits),'distinct',len({gs[i] for i in hits}),'delta_gt_half',len(changes),'med',round(st.median(errors[i] for i in hits),2))
 if ts[b]>ts[a]:print('sampled_change_rate',round(1000*len(changes)/(ts[b]-ts[a]),2),'grid_sps',round(1000*(b-a)/(ts[b]-ts[a]),2))
assert i0>30 and len(hits)>=3 and len(changes)>=2
PY
```

### 16:12 KST 결과

b915c2c에서 ISP 192/192와 Xfce 138회, Windows의 실제 카메라 창 변화 35회를 검출했다. 다음은 장시간 수신 시 로그 연속성, 잔여 색 편차와 상시 아이콘 통합이다. 4700 K 행렬 유지, R/B 1.205/1.212. 요청 1~192, 센서 번호 1~268, 4.287361초(44.55쌍/s), 189개 전송, Xfce 4.118529초에 138회(33.264회/s). 실제 X11 4·24·64번째 화면과 전달한 RGB 일치. E850 뷰어 800×600 안쪽만 24×18 RGB 격자 622개로 관측했다. 640×480 창 원점 추정 (81,80)에서 18.495~23.480초에 X11 3표본과 평균 절대 차이 20 미만인 70개, 서로 다른 36개, 연속 변화 35회(차이 0.5 초과, 초당 7.02회 관측). 최소 오차 1.24, 중앙 3.62, 창 밖 시간대 145.06. 표본 주기와 VNC 지연이 있어 전체 프레임률이나 지연시간으로 환산하지 않는다. 중앙 표본 e850-vnc-grid-myj1agku/grid.txt 1084506 B d079adbffad65493808f7519be7ab5f3f3e629f0ba0f2af22e7b5c8bd5d48bb7. 같은 영역 1158곳 BGGR 192/186/185/199, RGB 223/200/213, R−G 48→23, B−G 33→13. 편차는 줄었지만 노출과 장면 변화가 있어 절대 색 정확도는 미확인이다. 3AA·CSI 272/272, ISP·MCS 268/268, 최고 59°C, 종료 52°C, 사용량 0, IRQ 4개와 펌웨어 경로, 콘솔 원복, 오류 없이 seq 0~8274 연결. e850-platform-obs-dd2666e3b75f.json 65004ff2e3f7ec6eba668769358fdcb7ea3a70eaf7f3ec0145beeb9b6079a00c, e850-isp-ftdi-adl8xqqn.log 7753 d2efa3b2d31740c8b14413941eec1298895609ceedb6806f2e414431caea9f35, e850-isp-observation-ovodinqf/capture.tar 1679360 46e0d5a2d5eaf66187f2e63e089a10c9784e2c81b64a0e6a8e3488b9571a9446, e850-platform-obs-eb535ffd077d.json a7eceb05dbd86a040f949739bb5e6539e3ed817f3d69b37c3a0d5e72d0e22b8c, e850-platform-obs-4944b3e2bcfb.json 5c2f156a295ef92bc8efc331452f7fba69a4edc041eaf1e7bfd39a1cf88b15f6, e850-isp-history-7wot6n00/prefix.kmsg 5985 8274 157216 cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4, 결합 SHA256 048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3. Xfce 개인 증거 display.json 2070 375b22aa48ff031082144558d84cdadabfec1c3de7f4af55660ac20a55f59326, 4.ppm 921615 6bc815fef6772efe5a3f89dc530c8522e319606a9e1bedaaf807d445f46fb539, 24.ppm 921615 5f907dda9627c676194bb278b72aca6bbb1d83162e1ae1edb88c064305e59283, 64.ppm 921615 83d95ffb353dd81042aa0da6ceb563de9e27e3ecc68d6f7953b2bbcb580355f9, DISPLAY 138 RATE 33.264 MAX_MS 82.51 MEDIAN_MS 28.68.

### 수동 이득 변경 2차의 입력 고정

WSL Ubuntu · SHA256 `ea7cfcc729c9d6144c2f9a03d1fa57b42210396f21f7ffd68347a7726491021b`

```bash
python3 -IB - <<'PY'
import hashlib,runpy
from pathlib import Path as P
m=runpy.run_path('tools/desktop/e850_ov5647_color.py')
c=m['reference_color'](P('/tmp/e850-color-bVjudNUM/ov5647.json'),4700)
print(hashlib.sha256(bytes(c)).hexdigest(),tuple(c.gains))
c.gains[0]=1.06
c.gains[3]=1.15
m['_check_controls'](1,c)
print(hashlib.sha256(bytes(c)).hexdigest(),tuple(c.gains))
PY
```

### 실제 커널 로그와 잘린 링의 양방향 대조 및 오류 회귀

WSL Ubuntu · SHA256 `6078c18fe65839df3ebd2cd3a9e631d44dfae317527c9415ad3ce78e8a4ab9f2`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\"   if getattr(self,'armed',False):\",b\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\n   if getattr(self,'armed',False):\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n def add42(rows,b):\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\n  c=split(b,5985,8274)\n  need(rows[5985:]==c[:1304],'overlap 42')\n  rows=rows[:5985]+c\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\n  return rows\n prev=P('/run/e850-isp-archive-42')\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\n rows=add42(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.bridge=[rows[-1]]\n mon.drain(False,rows)\n need(mon.last>=8274,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef combine(meta,initial,log,ring):\n number=lambda r:int(r.split(b',',2)[1])\n def check(rows,first):\n  for i,row in enumerate(rows,first):\n   need(row.endswith(b'\\n') and number(row)==i and b';' in row,'journal_sequence')\n need(meta and ring and number(meta[-1])==initial,'log_bound')\n first=number(meta[0])\n check(meta,first)\n data=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',log)[1:]\n need(b''.join(data)==log,'bad_log')\n check(data,initial+1)\n start=number(ring[0])\n check(ring,start)\n end=initial+len(data)\n need(start<=end<=number(ring[-1]),'no_live_overlap')\n rows=meta+data\n at=max(start,first)\n need(rows[at-first:]==ring[at-start:end-start+1],'tail_mismatch')\n rows.extend(ring[end-start+1:])\n return b''.join(rows),b''.join(rows[initial-first:]),ring[end-start+1:]\ndef tail(work,initial,mon):\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  ring=[]\n  for _ in range(18000):\n   try:ring.append(os.read(fd,65536))\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if ring:raise\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n whole,last,new=combine(mon.bridge,initial,(work/'camera.kmsg').read_bytes(),ring)\n need(len(whole)<8388608 and whole.endswith(last),'size')\n with (work/'tail.kmsg').open('xb') as f:need(f.write(last)==len(last),'short_tail')\n with P('/run/e850-isp-archive-43').open('xb') as f:need(f.write(whole)==len(whole),'short_archive')\n mon.armed=False\n mon.bridge=None\n for row in new:mon.inspect(row,False)\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\n color=co.Color.from_buffer_copy(bytes(color))\n color.gains[0]=1.06\n color.gains[3]=1.15\n co._check_controls(1,color)\n need(sha(bytes(color))=='330dba260eb778a1df3fbaf007d791efcecb09f88c2c064c094e4ccb1630caa5','gains')\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=8274,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,960):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,960,time.monotonic_ns()+32_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==960 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial,mon)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\nmissed={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  # Round trip on Tk's own connection before the second X connection reads.\\n  window.winfo_pointerxy()\\n  b=pixels(panel)\\n  samples[n]=b\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in missed.items():\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\n print('X11_UNMATCHED',len(missed),flush=True)\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\nif missed:raise RuntimeError('X11 frame discrepancy')\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=189,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'durable'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'durable_requested').exists(),'already_requested')\n with (candidate/'durable_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<39,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
hist9=(d/'e850-isp-history-au_nlt_i/prefix.kmsg').read_bytes()
msgs+=[split(hist9)[n-5046].split(b';',1)[1].strip() for n in []]
hist10=(d/'e850-isp-history-7wot6n00/prefix.kmsg').read_bytes()
msgs+=[split(hist10)[n-5985].split(b';',1)[1].strip() for n in []]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4',b'corrupt5',b'corrupt6',b'corrupt7',b'corrupt8',b'corrupt9',b'corrupt10']
for folder in ['e850-isp-observation-ovodinqf','e850-isp-observation-4hcsm008']:
 a=split((d/folder/'tail.kmsg').read_bytes())
 n=int(a[0].split(b',')[1])
 msg=b''.join(a[1:-2])
 for ring in (a[-3:],a,a[len(a)//2:]):
  b,c,new=outer['combine'](a[:1],n,msg,ring)
  assert b==c==b''.join(a) and new==a[-2:]
 b,c,new=outer['combine'](a[:3],n+2,b''.join(a[3:-2]),a[-4:])
 assert b==b''.join(a) and c==b''.join(a[2:]) and new==a[-2:]
 for ring,log in [(a[-2:],msg),([],msg),([a[-3]+b'!\n',*a[-2:]],msg),(a[:-8],msg),(a[-4:-2]+a[-1:],msg),(a,msg[:-1]),(a,b'#'+msg),(a,b''.join(a[2:-2]))]:
  try:outer['combine'](a[:1],n,log,ring)
  except RuntimeError:pass
  else:raise AssertionError('accepted bad overlap')
print('RING_OK 8 16')
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist10)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'8276' if msg==b'gap' else b'8275')+b',234,-;'+msg+b'\n']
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
   if str(path)=='/run/e850-isp-archive-41':return hist9+(b'!' if msg==b'corrupt9' else b'')
   if str(path)=='/run/e850-isp-archive-42':return hist10+(b'!' if msg==b'corrupt10' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==8275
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

### 960쌍 API와 표시 경로 모의

WSL Ubuntu · SHA256 `0f4918483e060206071dc49039d55f3c100b577f6c8adf127fa9d02329b77f3b`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b\"   if getattr(self,'armed',False):\",b\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\n   if getattr(self,'armed',False):\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n def add42(rows,b):\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\n  c=split(b,5985,8274)\n  need(rows[5985:]==c[:1304],'overlap 42')\n  rows=rows[:5985]+c\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\n  return rows\n prev=P('/run/e850-isp-archive-42')\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\n rows=add42(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.bridge=[rows[-1]]\n mon.drain(False,rows)\n need(mon.last>=8274,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef combine(meta,initial,log,ring):\n number=lambda r:int(r.split(b',',2)[1])\n def check(rows,first):\n  for i,row in enumerate(rows,first):\n   need(row.endswith(b'\\n') and number(row)==i and b';' in row,'journal_sequence')\n need(meta and ring and number(meta[-1])==initial,'log_bound')\n first=number(meta[0])\n check(meta,first)\n data=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',log)[1:]\n need(b''.join(data)==log,'bad_log')\n check(data,initial+1)\n start=number(ring[0])\n check(ring,start)\n end=initial+len(data)\n need(start<=end<=number(ring[-1]),'no_live_overlap')\n rows=meta+data\n at=max(start,first)\n need(rows[at-first:]==ring[at-start:end-start+1],'tail_mismatch')\n rows.extend(ring[end-start+1:])\n return b''.join(rows),b''.join(rows[initial-first:]),ring[end-start+1:]\ndef tail(work,initial,mon):\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  ring=[]\n  for _ in range(18000):\n   try:ring.append(os.read(fd,65536))\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if ring:raise\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n whole,last,new=combine(mon.bridge,initial,(work/'camera.kmsg').read_bytes(),ring)\n need(len(whole)<8388608 and whole.endswith(last),'size')\n with (work/'tail.kmsg').open('xb') as f:need(f.write(last)==len(last),'short_tail')\n with P('/run/e850-isp-archive-43').open('xb') as f:need(f.write(whole)==len(whole),'short_archive')\n mon.armed=False\n mon.bridge=None\n for row in new:mon.inspect(row,False)\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\n color=co.Color.from_buffer_copy(bytes(color))\n color.gains[0]=1.06\n color.gains[3]=1.15\n co._check_controls(1,color)\n need(sha(bytes(color))=='330dba260eb778a1df3fbaf007d791efcecb09f88c2c064c094e4ccb1630caa5','gains')\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=8274,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,960):samples[req]=(nv,ba)\n   return req<=3 or sink.offer(nv)\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,960,time.monotonic_ns()+32_000_000_000,publish,paired=True)\n   need(review['request']==len(frames)==960 and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    tail(work,initial,mon)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\nmissed={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  # Round trip on Tk's own connection before the second X connection reads.\\n  window.winfo_pointerxy()\\n  b=pixels(panel)\\n  samples[n]=b\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in missed.items():\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\n print('X11_UNMATCHED',len(missed),flush=True)\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\nif missed:raise RuntimeError('X11 frame discrepancy')\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=sink.sent<=189,'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'durable'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'durable_requested').exists(),'already_requested')\n with (candidate/'durable_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<39,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n else:say('COLLECTED')",g)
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
  mon=cam.Monitor(rd);mon.last=8274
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
   assert len(received)==sink.sent and 0<sink.sent<=957 and received[-1]==(959%256,wire.SIZE)
   assert received[0][0]>=3 and all(0<(q[0]-p[0])%256<128 for p,q in zip(received,received[1:]))
   print('SENT',sink.sent)
  except (OSError,RuntimeError,ValueError) as e:
   if kind=='close':assert lib.frames()==7 and lib.checked() and lib.state()==1
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(960)]
   assert lib.waited()>=3840 and lib.deferred()==1920 and lib.checked()==1 and lib.frames()==960 and lib.state()==1
   for r in [4,960]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r%256])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(i%256 for i in range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(960-1)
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

### 960개 요청의 하드웨어 ISP Xfce 시험 43

WSL Ubuntu · SHA256 `297f58c750d84a37c7e7914d021b13d943559fa70f9e33925609c9e0e4d6ba0c`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+115\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"]}\\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\\ncandidate=base/'stream-39bb57f2b9da48bb'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b\\\"   if getattr(self,'armed',False):\\\",b\\\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\\\n   if getattr(self,'armed',False):\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n def add36(rows,b):\\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\\n  c=split(b,2420,4401)\\n  need(rows[2420:]==c[:1651],'overlap 36')\\n  rows=rows[:2420]+c\\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\\n  return rows\\n prev=P('/run/e850-isp-archive-36')\\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\\n rows=add36(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\\n def add37(rows,b):\\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\\n  c=split(b,2787,4793)\\n  need(rows[2787:]==c[:1615],'overlap 37')\\n  rows=rows[:2787]+c\\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\\n  return rows\\n prev=P('/run/e850-isp-archive-37')\\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\\n rows=add37(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\\n def add38(rows,b):\\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\\n  c=split(b,3407,5461)\\n  need(rows[3407:]==c[:1387],'overlap 38')\\n  rows=rows[:3407]+c\\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\\n  return rows\\n prev=P('/run/e850-isp-archive-38')\\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\\n rows=add38(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\\n def add39(rows,b):\\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\\n  c=split(b,3825,5911)\\n  need(rows[3825:]==c[:1637],'overlap 39')\\n  rows=rows[:3825]+c\\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\\n  return rows\\n prev=P('/run/e850-isp-archive-39')\\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\\n rows=add39(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\\n def add40(rows,b):\\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\\n  c=split(b,4260,6378)\\n  need(rows[4260:]==c[:1652],'overlap 40')\\n  rows=rows[:4260]+c\\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\\n  return rows\\n prev=P('/run/e850-isp-archive-40')\\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\\n rows=add40(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\\n def add41(rows,b):\\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\\n  c=split(b,5046,7288)\\n  need(rows[5046:]==c[:1333],'overlap 41')\\n  rows=rows[:5046]+c\\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\\n  return rows\\n prev=P('/run/e850-isp-archive-41')\\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\\n rows=add41(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\\n def add42(rows,b):\\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\\n  c=split(b,5985,8274)\\n  need(rows[5985:]==c[:1304],'overlap 42')\\n  rows=rows[:5985]+c\\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\\n  return rows\\n prev=P('/run/e850-isp-archive-42')\\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\\n rows=add42(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.bridge=[rows[-1]]\\n mon.drain(False,rows)\\n need(mon.last>=8274,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef combine(meta,initial,log,ring):\\n number=lambda r:int(r.split(b',',2)[1])\\n def check(rows,first):\\n  for i,row in enumerate(rows,first):\\n   need(row.endswith(b'\\\\n') and number(row)==i and b';' in row,'journal_sequence')\\n need(meta and ring and number(meta[-1])==initial,'log_bound')\\n first=number(meta[0])\\n check(meta,first)\\n data=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',log)[1:]\\n need(b''.join(data)==log,'bad_log')\\n check(data,initial+1)\\n start=number(ring[0])\\n check(ring,start)\\n end=initial+len(data)\\n need(start<=end<=number(ring[-1]),'no_live_overlap')\\n rows=meta+data\\n at=max(start,first)\\n need(rows[at-first:]==ring[at-start:end-start+1],'tail_mismatch')\\n rows.extend(ring[end-start+1:])\\n return b''.join(rows),b''.join(rows[initial-first:]),ring[end-start+1:]\\ndef tail(work,initial,mon):\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  ring=[]\\n  for _ in range(18000):\\n   try:ring.append(os.read(fd,65536))\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if ring:raise\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n whole,last,new=combine(mon.bridge,initial,(work/'camera.kmsg').read_bytes(),ring)\\n need(len(whole)<8388608 and whole.endswith(last),'size')\\n with (work/'tail.kmsg').open('xb') as f:need(f.write(last)==len(last),'short_tail')\\n with P('/run/e850-isp-archive-43').open('xb') as f:need(f.write(whole)==len(whole),'short_archive')\\n mon.armed=False\\n mon.bridge=None\\n for row in new:mon.inspect(row,False)\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x=c.string_at(s,144)\\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\\n    y=c.string_at(ptr,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\ndef attempt(comps,work,sink):\\n cam,ops,co,lib,color,render=comps\\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\\n color=co.Color.from_buffer_copy(bytes(color))\\n color.gains[0]=1.06\\n color.gains[3]=1.15\\n co._check_controls(1,color)\\n need(sha(bytes(color))=='330dba260eb778a1df3fbaf007d791efcecb09f88c2c064c094e4ccb1630caa5','gains')\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=8274,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   if req==1:csi_state(True)\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (4,960):samples[req]=(nv,ba)\\n   return req<=3 or sink.offer(nv)\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,960,time.monotonic_ns()+32_000_000_000,publish,paired=True)\\n   need(review['request']==len(frames)==960 and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    tail(work,initial,mon)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\\n directory(base,0)\\n directory(candidate,0)\\n for key,pin in updates.items():checked(dest(key),pin)\\n current()\\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\\ndef csi_state(active):\\n n=P('/proc/device-tree/is_sensor1@14410000')\\n need((n/'interrupt-names').read_bytes().split(b'\\\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\\n d=P('/sys/kernel/irq/139')\\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\\n if active:\\n  verify_irq(139,'4')\\n  say('CSI_ON_CPU4')\\ndef getirq():\\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\\n irq={}\\n for row in read('/proc/interrupts').splitlines():\\n  a=row.split()\\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\\n   i=int(a[0][:-1])\\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\\n   irq[i]=list(map(int,a[1:9]))\\n need(irq.keys()==routes.keys(),'irqs')\\n return irq\\ndef verify_irq(i,mode):\\n p=P('/proc/irq')/str(i)\\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\\ndef change_irq(i,mode):\\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\\n b=(mode+'\\\\n').encode('ascii')\\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\\n try:need(os.write(fd,b)==len(b),'irq_write')\\n finally:os.close(fd)\\n verify_irq(i,mode)\\n@contextmanager\\ndef split_irq(cam):\\n healthy(cam)\\n before=getirq()\\n csi_state(False)\\n for i in [*routes,139]:verify_irq(i,'0-7')\\n changed=[]\\n try:\\n  for i,(_,cpu) in routes.items():\\n   changed.append(i)\\n   change_irq(i,str(cpu))\\n  changed.append(139)\\n  change_irq(139,'4')\\n  say('IRQ_PREPARED')\\n  try:\\n   yield\\n  finally:\\n   after=getirq()\\n   csi_state(False)\\n   verify_irq(139,'4')\\n   for i,(_,cpu) in routes.items():\\n    delta=[a-b for a,b in zip(after[i],before[i])]\\n    say('IRQ',i,*delta)\\n    verify_irq(i,str(cpu))\\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\\n finally:\\n  errors=[]\\n  for i in reversed(changed):\\n   try:change_irq(i,'0-7')\\n   except BaseException as e:\\n    why(e)\\n    errors.append(i)\\n  need(not errors,'irq_restore')\\n  say('IRQ_RESTORED',len(changed))\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(6,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_6_7')\\nviewroot=P('/run/e850-isp')\\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\\nviewfiles={\\\"e850_isp_stream.py\\\":[3864,\\\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\\\"],\\\"e850-preview.py\\\":[16788,\\\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\\\"]}\\nobserver=\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\nmissed={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n in (4,24,64):\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\n  window.winfo_pointerxy()\\\\n  b=pixels(panel)\\\\n  samples[n]=b\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\\\nassert mod['isp_status']()[0][-1][1]=='Available'\\\\ntry:mod['isp']()\\\\nfinally:\\\\n for n,b in missed.items():\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\"\\napp=viewroot/'client-883035b2d5d94147'\\ndef stage_display():\\n current()\\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\\n for p in (viewroot,app):\\n  st=p.lstat()\\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\\n for k,(n,h) in parts.items():\\n  p=app/k\\n  integrity(p,h)\\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\\n current()\\ndef one_view(comps,work,nonce):\\n import runpy\\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n with tx['listener'](1000) as server:\\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\\n  try:\\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\\n    with tx['Output'](client) as sink:\\n     attempt(comps,work,sink)\\n  finally:\\n   try:out,_=proc.communicate(timeout=3)\\n   except sp.TimeoutExpired:\\n    proc.terminate()\\n    out,_=proc.communicate(timeout=2)\\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\\n   report=re.search(rb'(?m)^X11 (\\\\d{1,5}) (\\\\d{1,9}) (\\\\d) (\\\\d)$',out)\\n   if report:say('DISPLAY',*map(int,report.groups()))\\n   say('VIEWER_EXIT',proc.returncode)\\n say('SENT',sink.sent)\\n need(not proc.returncode and report and 64<=sink.sent<=189,'display_output')\\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'durable'\\n work.mkdir(0o700)\\n comps=setup()\\n stage_display()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'durable_requested').exists(),'already_requested')\\n with (candidate/'durable_requested').open('x') as f:f.write(nonce)\\n with split_irq(cam):\\n  capture(comps,work,cam,console,nonce)\\ndef capture(comps,work,cam,console,nonce):\\n pid=os.fork()\\n if not pid:\\n  try:\\n   one_view(comps,work,nonce)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<39,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*12)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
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

### 16:15 KST 결과

f23b965 후 960쌍 연속 시험을 준비했다. 커널 링의 시작이 밀려도 완전한 동시 기록과 종료 시 실제 커널의 겹친 부분을 바이트 단위로 대조한다. 현물 실행 전이다. #42 링은 2290행이어서 수백 쌍 뒤에는 시험 시작 시점이 빠질 수 있다. 기존 Monitor가 실제로 읽고 검사한 레코드와 직전 seq 8274부터의 연결 구간을 이용한다. 마지막 실제 링이 겹치지 않거나 번호·바이트가 다르면 거부한다. 과거 성공과 조기 종료 원문에서 정상 8, 단절·변조 16, 8275번으로 들어온 기존 유형 오류, 이력 변조, IRQ 17경로 통과. 모의 ABI 5개 및 960요청, 창 닫기·로그 누락·76°C, 전송 47단계 최장 912 및 수신 전용 FTDI 115초 범위 검증. #41/42에서 R−G 48→23, B−G 33→13의 변화로부터 선형 근사해 1.06/1.15를 시험한다. CCM·감마·센서·배치는 유지했다. 제어 52 B 330dba260eb778a1df3fbaf007d791efcecb09f88c2c064c094e4ccb1630caa5, 제어기 b113dff0cd8e00e40e263fd27c91c58d9cd4c25d01afa3d3a7ff5a39775f5fc2. 960쌍 또는 32초 제한, 외부 39초 및 systemd 50초. 실제 오류 시 중단하고 동일 조건 재시도 없이 분석한다.

### 개인 결과 회수 43

WSL Ubuntu · SHA256 `9b3db35fd9cfbf3855722bef67725568975d897c7668db3670654915702e507d`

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
token,extent,expected='a90c2ab756d6',133120,'f4cead79430c5ee89c4d3f29fa9517f93f6f58796eea94c29c8cb16db9b3ed72'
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
allowed={'client.txt','timing.json','frame/4.nv12','frame/4.ba81','frame/960.nv12','frame/960.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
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

### 커널과 종료 기록 판독 43

WSL Ubuntu · SHA256 `bd02b12b8e401945e55387716899712cd0245e5d40f3b12508db53b235b612d8`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-5rq7f32w'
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

### 영상 쌍 집계 43

WSL Ubuntu · SHA256 `00268cf547eebe89297494afa1268cc1c1e07174ee7f3d614a9c44199c2c4bfc`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-5rq7f32w'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='f4cead79430c5ee89c4d3f29fa9517f93f6f58796eea94c29c8cb16db9b3ed72'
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

### 상태 대조와 원문 보존 43

WSL Ubuntu · SHA256 `01028e9e7393e586355c029fea83876c702bb2f046492b4653f9bc7112bd1490`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'import hashlib,stat,pathlib as p;f=p.Path(\"/run/e850-isp-archive-43\");t=f.lstat();assert stat.S_ISREG(t.st_mode) and t.st_uid==0 and t.st_mode&63==0 and 0<t.st_size<8388608;b=f.read_bytes();import re;n=re.findall(rb\"(?m)^\\d+,(\\d+),\\d+,[^;\\n]+;\",b);assert int(n[0])==8274 and list(map(int,n))==list(range(8274,8274+len(n)));print(\"OBS=RANGE:%s:%s:%s:%s\"%(n[0].decode(),n[-1].decode(),len(b),hashlib.sha256(b).hexdigest()))'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)","p=/proc/irq/139;echo OBS=CSI:$(cat /sys/kernel/irq/139/hwirq):$(wc -c </sys/kernel/irq/139/actions):$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\")"]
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

### 후속 이력 회수 43

WSL Ubuntu · SHA256 `882337bb0a538cecfb21b9b59d0146be22fbd347fb31fafc1172d99f635787da`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-43\",\"rb\").read(); assert len(r)==66539 and hashlib.sha256(r).hexdigest()==\"9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f\";f=open(\"/dev/shm/e850-history-9fe5ee9a9497\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-9fe5ee9a9497')
assert len(r)==66539 and hashlib.sha256(r).hexdigest()=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 43

WSL Ubuntu · SHA256 `58eba340bdbcda104dbafcc5498f60ed53e77a46920f6102518b679ef8f3bd78`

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
def add42(rows,b):
 need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')
 c=split(b,5985,8274)
 need(rows[5985:]==c[:1304],'overlap 42')
 rows=rows[:5985]+c
 need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')
 return rows
rows=add42(rows,(d/'e850-isp-history-7wot6n00/prefix.kmsg').read_bytes())
def add43(rows,b):
 need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')
 c=split(b,8274,9226)
 need(rows[8274:]==c[:1],'overlap 43')
 rows=rows[:8274]+c
 need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')
 return rows
rows=add43(rows,(d/'e850-isp-history-uf6np8t0/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=8274:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### 불일치 표본과 X11 시각 회수

WSL Ubuntu · SHA256 `5a058def00ee3da796306014c72885bfe95c0a8edc4581aea67b30187e9d5b5e`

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
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d; cd /dev/shm/e850-x11-a90c2ab756d6; test "$(stat -c %a.%u .)" = 700.1000; set -- display.json; for i in 4 24 64; do for ext in ppm expected; do if test -f "$i.$ext"; then set -- "$@" "$i.$ext";fi;done;done; for f in "$@"; do test -f "$f" && ! test -L "$f" && test "$(stat -c %u.%h "$f")" = 1000.1 && test "$(stat -c %s "$f")" -le 921615;done; tar --format=ustar -cf - "$@"'
s.run(['sh','-n','-c',cmd],check=True)
a=ssh(cmd)
assert 0<len(a)<6000000
root=P.home()/'.local/share/e850-evidence/e850-isp-observation-5rq7f32w'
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
capture=json.loads((root/'timing.json').read_bytes()) if (root/'timing.json').exists() else None
assert all(type(t)is int and (not i or ts[i-1]<t) for i,t in enumerate(ts))
if len(ts)>=2:
 if capture is not None:assert capture[3][2]<=ts[0]
 else:print('NO_FRAME_TIMESTAMP')
 dt=[(b-a)/1e6 for a,b in zip(ts,ts[1:])]
 print('DISPLAY',len(ts),'RATE',round(1000/statistics.mean(dt),3),'MAX_MS',round(max(dt),2),'MEDIAN_MS',round(statistics.median(dt),2))
PY
```

### 보드 창과 원래 표시 RGB 차이의 경계

WSL Ubuntu · SHA256 `e4008e8ffe2dfa302f06aa58a2fa04160d20866a32de1f4a0dd29a8288f09199`

```bash
python3 -IB - <<'PY'
import statistics as s
from pathlib import Path as P
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-5rq7f32w/xfce'
for p in sorted(d.glob('*.ppm')):
 a=p.read_bytes()[15:]
 e=p.with_suffix('.expected')
 if e.exists():
  b=e.read_bytes()[15:]
  diff=[i for i in range(307200) if a[i*3:i*3+3]!=b[i*3:i*3+3]]
  print(p.name,len(diff),min(i%640 for i in diff),min(i//640 for i in diff),max(i%640 for i in diff),max(i//640 for i in diff),len(set(a[3*i:3*i+3] for i in diff)),len(set(b[3*i:3*i+3] for i in diff)))
  print('mean changed',round(sum(abs(a[i*3+j]-b[i*3+j]) for i in diff for j in range(3))/(len(diff)*3),3))
 else:b=a
 for x,y,w,h in [(180,36,104,50),(280,62,74,34),(266,104,42,78)]:
  v=[3*(y0*640+x0) for y0 in range(y,y+h,2) for x0 in range(x,x+w,2)]
  w=[i for i in v if 90<=.299*b[i]+.587*b[i+1]+.114*b[i+2]<=220]
  if w:print(p.name,x,len(w),[s.median(b[i+j] for i in w) for j in range(3)])
PY
```

### 여러 물리 행을 포함한 마지막 커널 레코드 회귀

WSL Ubuntu · SHA256 `c8b69ca634a894d11091688c91952f7f6d68dca1917f301eed80d4542c04a913`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re
d=P.home()/'.local/share/e850-evidence'
for k,v in [('e850-isp-observation-ovodinqf',8268),('e850-isp-observation-5rq7f32w',9226)]:
 b=(d/k/'tail.kmsg').read_bytes()
 r=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
 assert b==b''.join(r) and all(a.endswith(b'\n') and int(a.split(b',')[1])==i for i,a in enumerate(r,v+1-len(r)))
 print('TAIL',len(r),v,'direct_last_header',bool(re.match(rb'^\d+,',b.splitlines()[-1])))
 assert ((d/k/'timing.json').exists())==(v!=9226)
PY
```

### 16:18 KST 결과

fdfe77b의 960요청은 192번 F249까지 반환 후 MCS0 시작·종료 동시 상태에서 중단했다. IRQ·콘솔·펌웨어·전원 복귀 확인. 동일 조건 재시도 없이 M2M 반환 검사를 보완한다. 첫 원인은 seq 9059 MCS0 0x3이다. is-hw-mcscaler-v3.c:107에서 경고 후 FS와 FE 두 분기를 각각 실행한다. 실제 FS/FE 3AA·CSI 254/254, ISP·MCS 251/251, MCS IRQ 385. 다음 M0P F251 DONE은 있었지만 사용자 요청과 DQ 검증이 끝나지 않아 통과 처리할 수 없다. 뒤이은 미반환 큐 4개는 즉시 중단 중 발생했다. 센서·메타 종료 0, 온도 최고 60°C, 복귀 53°C, DVFS 1, suspended/0 두 개, ext4 오류 0. 129회 표시 3.869108초. 실제 X11 표본 4·24는 둘 다 윗변 (186,0)~(288,2)의 단색 309픽셀이 달랐다. #64는 일치했고 추정 중성 영역 RGB 209/207/209. 외부 창 가림 등 원인 미확정. R216에 시각 누락과 집계기 오류, 성공 상태 판정 문제를 구분했다. 저장한 원문으로 8274~9226 이음 및 seq 0부터 전체 대조 성공. e850-platform-obs-a90c2ab756d6.json fdfe2c03264b80d82cddd99cd55f1cf9081df445320862cce6df608dac95550a, e850-isp-ftdi-2maq8y_e.log 9339 58b8e95338b9787cb7a8a913cf34840cfeac7fa57661afe3a1cc4afb25bb27fc, e850-isp-observation-5rq7f32w/capture.tar 133120 f4cead79430c5ee89c4d3f29fa9517f93f6f58796eea94c29c8cb16db9b3ed72, e850-platform-obs-c2f5faaf574b.json f52647d9390cce65463131115de176ad5775e0ef30a6045f74fc5895e635ed47, e850-platform-obs-2c78265dd49c.json 918ff2b847936a633ceb1178877cee485c4e22572d2aea2c617921445b6a791f, e850-isp-history-uf6np8t0/prefix.kmsg 8274 9226 66539 9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f, 결합 SHA256 e9b512220b8e1057eddfce018a42de909774eae64b7648ceddc539e11f8f4bfe. Xfce 개인 증거 display.json 1935 74f20cced701347954ea41acd0d512784855f8eeb0d2f3777ddfc6357e97afb5, 4.ppm 921615 169e6cc41ba484d9665168cbf2f82dc0d5f2518dc1cd1b51b8ac6b2b9d548bf1, 4.expected 921615 7b5a485c5c43e9f41d33a37b480db66a33dd877fba32f3bab7fc755b5c431e82, 24.ppm 921615 c2740f1ddc384d8b51e69b5bc5ebb2630c6ee3829d463c3f7358dc327ff01ce6, 24.expected 921615 2ba12573517feb9a9780baf30cba682b00eac314a6b53673ca17a8c76fd8f7db, 64.ppm 921615 b4964c1c3de5efdb11d8fd2b7c1d93930b3673060358ca34608e86f47347b87d, NO_FRAME_TIMESTAMP, DISPLAY 129 RATE 33.083 MAX_MS 66.34 MEDIAN_MS 27.86.

### 이전 슬롯별 M0P 완료 메시지와 IRQ 상태 분석

WSL Ubuntu · SHA256 `a7f8164c8e0425930c6ec6ce8fc1ab9f249b9d5aad665180201ee29a5137bd1a`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,json
p=P.home()/'.local/share/e850-evidence'
for i,d in [[35,"e850-isp-observation-051upro_"],[36,"e850-isp-observation-_8x4y52v"],[37,"e850-isp-observation-cbbubesq"],[38,"e850-isp-observation-tetjwdv6"],[39,"e850-isp-observation-dc6msuj9"],[40,"e850-isp-observation-t032_hfw"],[41,"e850-isp-observation-oqzcg0n3"],[42,"e850-isp-observation-ovodinqf"],[43,"e850-isp-observation-5rq7f32w"]]:
 a=p/d
 b=(a/'tail.kmsg').read_text(errors='replace')
 done=[(int(f),int(j)) for f,j in re.findall(r'\[0\]\[M0P\]\[F(\d+)\] DONE\((\d+)\)',b)]
 ts=json.loads((a/'timing.json').read_text()) if (a/'timing.json').exists() else []
 matches=[(n,f,j) for (n,f,_),(q,j) in zip(ts,done) if f!=q or j!=(n-1)%4]
 print(i,len(done),len(ts),'last',done[-2:],'wrong',len(matches),'overlap',b.count('start/end overlapped'),'both',b.count('DispatchInterrupt has FS/FE both occur.'),'bad',b.count('NDONE'))
PY
```

### 네 슬롯의 두 성공 이력과 쌍 식별자 대조

WSL Ubuntu · SHA256 `bdcca158884349c96cad75ccc44cc2e55b98c567c4d2973681b57f931240ec3e`

```bash
python3 -IB - <<'PY'
import re,json,statistics as s
from pathlib import Path as P
for folder in ["e850-isp-observation-oqzcg0n3","e850-isp-observation-ovodinqf"]:
 d=P.home()/'.local/share/e850-evidence'/folder
 log=(d/'camera.kmsg').read_bytes()
 ts=json.loads((d/'timing.json').read_bytes())
 x=re.findall(rb'(?m)^\d+,\d+,(\d+),-;\[@\]\[0\]\[M0P\]\[F(\d+)\] DONE\((\d+)\)$',log)
 print(len(x),len(ts))
 diff=[t/1000-int(q) for (q,j,k),(n,f,t) in zip(x,ts) if int(j)==f and int(k)==(n-1)%4]
 print(len(diff),min(diff),s.median(diff),max(diff))
PY
```

### 384개 실제 반환 대조 및 193번 미완료·불일치·이상 회귀

WSL Ubuntu · SHA256 `d2bb1de6d907b39d5e9249997e9dc74bc158e1c924a441e8def848b48e472978`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import runpy,re,json,time,types,hashlib,os
from unittest.mock import patch
src=P('tools/desktop/e850_isp_stream.py')
assert hashlib.sha256(src.read_bytes()).hexdigest()=='59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e'
cam=types.ModuleType('camera')
exec(compile(P('tools/desktop/e850-camera.py').read_bytes(),'camera','exec'),vars(cam))
Event=runpy.run_path(str(src))['ScalerEvents']
class Watch(Event,cam.Monitor):pass
cam.thermal=lambda:42000
cam.compatible=lambda:True
cam.NOTES=Event.MODULES.copy()
d=P.home()/'.local/share/e850-evidence'
def data(k,sha):
 b=(d/k/'camera.kmsg').read_bytes()
 assert hashlib.sha256(b).hexdigest()==sha
 rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
 assert b''.join(rows)==b
 return rows
def fresh(n=4):
 w=Watch(-1);w.last=n-1
 w.begin_scaler(cam,4)
 return w
def send(m,s):
 m.inspect(('4,%d,100,-;%s\n'%(m.last+1,s)).encode(),False)
def reject(f):
 try:f()
 except RuntimeError:return
 raise AssertionError('accepted')
for k,h in [["e850-isp-observation-oqzcg0n3","f3686d91a24c8ba488a8c6bbb3681bd3c468d39402f4372ea6c814b5865e039c"],["e850-isp-observation-ovodinqf","cf0fe839e87eae44cf6b568960b7c039e676a470c97bd8b5c7160bef63c0fd14"]]:
 ts=json.loads((d/k/'timing.json').read_bytes())
 a=data(k,h); m=fresh(int(a[0].split(b',')[1]))
 for row in a:
  m.inspect(row,False)
  if m.done>m.presented:m.returned(*ts[m.done-1][:2])
 assert m.finish_scaler(dict(request=192,frame=ts[-1][1]))==0
 print('M0P_EXACT',m.done,m.frame)
a=data('e850-isp-observation-5rq7f32w','23de26a1c23c96279d6479ff91c0117b380c8b693f35e0b5976e86dd047cdc97')
n=int(a[0].split(b',')[1])
def replay():
 w=fresh(n)
 for row in a:
  if int(row.split(b',')[1])>9061:break
  w.inspect(row,False)
  if w.done>w.presented and w.done<=192:w.returned(w.done,w.frame)
 assert w.pending[0]==9059 and (w.done,w.presented,w.frame)==(193,192,251)
 return w
w=replay()
reject(lambda:w.finish_scaler(dict(request=192,frame=249)))
reject(lambda:w.returned(193,249))
reject(lambda:w.returned(192,251))
w.returned(193,251)
assert w.combined==1
reject(lambda:w.finish_scaler(dict(request=193,frame=251)))
send(w,'[@][HW:MCS0]fs(251), cl(250), fe(251), dma(251)')
assert w.finish_scaler(dict(request=193,frame=251))==1
print('SYNTHETIC_DQ_ONLY',w.frame)
for msg in [Event.BOTH.replace('MCS0','MCS1'),Event.BOTH.replace('0x3','0xb'),Event.BOTH+' XY',Event.BOTH.replace('107:','108:'),'[@][0][M0P][F1] DONE(1)','[@][0][M0P][F1][ERR] NDONE(0, E1)','CSIS CRC error','interrupt lost','DMA ownership mismatch']:
 reject(lambda:send(fresh(),msg))
w=fresh()
w.tracking=False; reject(lambda:send(w,Event.BOTH))
w=fresh();w.draining=True;reject(lambda:send(w,Event.BOTH))
w=fresh();send(w,Event.BOTH);reject(lambda:send(w,Event.BOTH))
w=fresh();send(w,Event.BOTH);w.pending=(4,time.monotonic()-2)
with patch.object(os,'read',side_effect=BlockingIOError()):reject(lambda:w.drain(False))
w=fresh();reject(lambda: w.inspect(('4,8,100,-;'+Event.BOTH+'\n').encode(),False))
w=fresh();reject(lambda: w.inspect(('4,4,100,-;'+Event.BOTH+'\n stale\n').encode(),False))
cam.NOTES={};reject(fresh)
print('ADVERSARIAL_OK')
PY
```

### R216 수신 상한, 표시 오류 및 대상 종료 코드

WSL Ubuntu · SHA256 `a7555cf13d0b633d8ae641768a729ba5f359cfc6b72a4f164c156cb6adce0b21`

```bash
python3 -IB - <<'PY'
import ast,re,sys,types
from pathlib import Path as P
c="import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b'class Watch(cam.Monitor):',b'class Watch(ScalerEvents,cam.Monitor):')\ncode+=b'\\n'+\"class ScalerEvents:\\n    \\\"\\\"\\\"Mixin for the verified four-slot SS1 stream with one I0S job at a time.\\n\\n    The MCS ISR handles both status bits in one call. Do not authorize a\\n    second submission on the warning alone. Match the resulting DONE to\\n    e850_run_preview's checked DQ before publishing that frame.\\n    \\\"\\\"\\\"\\n    MODULES = {\\n        'fimc_is': '16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5',\\n        'is_cis_ov5647': '0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c',\\n    }\\n    BOTH = '[@][0][HW:MCS0][WRN]107:start/end overlapped!! (0x3)'\\n    DONE = re.compile(r'\\\\[@\\\\]\\\\[0\\\\]\\\\[M0P\\\\]\\\\[F([0-9]+)\\\\] DONE\\\\(([0-3])\\\\)')\\n    OFF = re.compile(r'\\\\[@\\\\]\\\\[HW:MCS0\\\\]fs\\\\((\\\\d+)\\\\), cl\\\\((\\\\d+)\\\\), fe\\\\((\\\\d+)\\\\), dma\\\\((\\\\d+)\\\\)')\\n    tracking = False\\n\\n    def begin_scaler(self, camera, depth):\\n        if (self.tracking or depth != 4 or self.last is None\\n                or camera.NOTES != self.MODULES or not camera.compatible()):\\n            raise RuntimeError('unverified MCSC stream')\\n        self.done = self.presented = self.frame = self.combined = 0\\n        self.pending = self.totals = None\\n        self.draining = False\\n        self.tracking = True\\n\\n    def inspect(self, record, collect):\\n        if not self.tracking:\\n            return super().inspect(record, collect)\\n        prev = self.last\\n        try:\\n            super().inspect(record, collect)\\n        except RuntimeError as exc:\\n            # The parent has already validated record framing and continuity.\\n            if (collect or self.last != prev + 1\\n                    or str(exc) != f'kernel {self.last} {self.BOTH}'\\n                    or record.split(b';', 1)[1] != self.BOTH.encode() + b'\\\\n'\\n                    or self.pending is not None or self.totals is not None\\n                    or self.done != self.presented or self.draining):\\n                raise\\n            self.pending = (self.last, time.monotonic())\\n            print('MCS_PENDING', self.last, self.done + 1, flush=True)\\n            return\\n        msg = record.split(b';', 1)[1].split(b'\\\\n', 1)[0].decode(errors='replace')\\n        match = self.DONE.fullmatch(msg)\\n        if match:\\n            frame, index = map(int, match.groups())\\n            if (self.totals is not None or index != self.done % 4 or frame <= self.frame\\n                    or (not self.draining and self.done != self.presented)):\\n                raise RuntimeError('M0P completion sequence')\\n            self.frame = frame\\n            self.done += 1\\n        elif self.OFF.fullmatch(msg):\\n            if self.totals is not None or self.pending is not None:\\n                raise RuntimeError('unexpected MCSC stop')\\n            self.totals = tuple(map(int, self.OFF.fullmatch(msg).groups()))\\n\\n    def drain(self, *args, **kwargs):\\n        super().drain(*args, **kwargs)\\n        if self.tracking and self.pending and time.monotonic() - self.pending[1] > 1:\\n            raise RuntimeError('MCSC completion timeout')\\n\\n    def returned(self, request, frame):\\n        if (not self.tracking or self.draining or self.totals is not None\\n                or request != self.presented + 1 or (self.done, self.frame) != (request, frame)):\\n            raise RuntimeError('M0P DONE and DQ differ')\\n        self.presented = request\\n        if self.pending is not None:\\n            print('MCS_MATCHED', self.pending[0], request, frame, flush=True)\\n            self.combined += 1\\n            self.pending = None\\n\\n    def finish_scaler(self, result):\\n        if (not self.tracking or self.pending is not None or not self.frame\\n                or self.totals != (self.frame, self.frame - 1, self.frame, self.frame)\\n                or (self.done, self.frame) != (result['request'], result['frame'])\\n                or not 0 <= self.done - self.presented <= (3 if self.draining else 0)):\\n            raise RuntimeError('incomplete MCSC stream')\\n        self.tracking = False\\n        return self.combined\\n\".encode()\ncode=once(code,b\"   if getattr(self,'armed',False):\",b\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\n   if getattr(self,'armed',False):\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n def add42(rows,b):\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\n  c=split(b,5985,8274)\n  need(rows[5985:]==c[:1304],'overlap 42')\n  rows=rows[:5985]+c\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\n  return rows\n prev=P('/run/e850-isp-archive-42')\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\n rows=add42(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\n def add43(rows,b):\n  need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')\n  c=split(b,8274,9226)\n  need(rows[8274:]==c[:1],'overlap 43')\n  rows=rows[:8274]+c\n  need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')\n  return rows\n prev=P('/run/e850-isp-archive-43')\n integrity(prev,'9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f')\n rows=add43(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='e9b512220b8e1057eddfce018a42de909774eae64b7648ceddc539e11f8f4bfe','prefix_43')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857,9059,9103,9123,9124,9155],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.bridge=[rows[-1]]\n mon.drain(False,rows)\n need(mon.last>=9226,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef combine(meta,initial,log,ring):\n number=lambda r:int(r.split(b',',2)[1])\n def check(rows,first):\n  for i,row in enumerate(rows,first):\n   need(row.endswith(b'\\n') and number(row)==i and b';' in row,'journal_sequence')\n need(meta and ring and number(meta[-1])==initial,'log_bound')\n first=number(meta[0])\n check(meta,first)\n data=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',log)[1:]\n need(b''.join(data)==log,'bad_log')\n check(data,initial+1)\n start=number(ring[0])\n check(ring,start)\n end=initial+len(data)\n need(start<=end<=number(ring[-1]),'no_live_overlap')\n rows=meta+data\n at=max(start,first)\n need(rows[at-first:]==ring[at-start:end-start+1],'tail_mismatch')\n rows.extend(ring[end-start+1:])\n return b''.join(rows),b''.join(rows[initial-first:]),ring[end-start+1:]\ndef tail(work,initial,mon):\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  ring=[]\n  for _ in range(18000):\n   try:ring.append(os.read(fd,65536))\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if ring:raise\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n whole,last,new=combine(mon.bridge,initial,(work/'camera.kmsg').read_bytes(),ring)\n need(len(whole)<8388608 and whole.endswith(last),'size')\n with (work/'tail.kmsg').open('xb') as f:need(f.write(last)==len(last),'short_tail')\n with P('/run/e850-isp-archive-44').open('xb') as f:need(f.write(whole)==len(whole),'short_archive')\n mon.armed=False\n mon.bridge=None\n for row in new:mon.inspect(row,False)\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\nrequests=960\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\n color=co.Color.from_buffer_copy(bytes(color))\n color.gains[0]=1.06\n color.gains[3]=1.15\n co._check_controls(1,color)\n need(sha(bytes(color))=='330dba260eb778a1df3fbaf007d791efcecb09f88c2c064c094e4ccb1630caa5','gains')\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=9226,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     mon.begin_scaler(cam,4)\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   mon.returned(req,seq)\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,requests):samples[req]=(nv,ba)\n   more=req<=3 or sink.offer(nv)\n   mon.draining=not more\n   return more\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,requests,time.monotonic_ns()+32_000_000_000,publish,paired=True)\n   say('MCS_VERIFIED',mon.finish_scaler(review))\n   need(review['request']==len(frames)==requests and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\n    tail(work,initial,mon)\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/health.json','2b5650cb524e035b490079cf52648b7aeb9a0a7285dc0e28def06a0ba8b440db')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\nmissed={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  # Round trip on Tk's own connection before the second X connection reads.\\n  window.winfo_pointerxy()\\n  b=pixels(panel)\\n  samples[n]=b\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in missed.items():\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\n print('X11_UNMATCHED',len(missed),flush=True)\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\nif missed:raise RuntimeError('X11 frame discrepancy')\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=int(report[1])<=sink.sent<=requests-3 and report.groups()[2:]==(b'3',b'3'),'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'gated'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'gated_requested').exists(),'already_requested')\n with (candidate/'gated_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<39,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n  raise SystemExit(1)\n else:say('COLLECTED')"
t=ast.parse(c)
live=P('tools/desktop/e850_isp_stream.py').read_text().split('class ScalerEvents:')[1].rstrip()
assert any(isinstance(n,ast.Constant) and n.value=='class ScalerEvents:'+live+'\n' for n in ast.walk(t))
gate,=[n.args[0] for n in ast.walk(t) if isinstance(n,ast.Call) and len(n.args)==2 and getattr(n.args[1],'value',None)=='display_output']
f=compile(ast.Expression(gate),'gate','eval')
for sent,shown,ns,nv,rc,want in [(957,797,3,3,0,True),(94,74,3,3,0,True),(958,900,3,3,0,False),(900,901,3,3,0,False),(300,250,3,2,0,False),(300,250,3,3,1,False)]:
 report=re.match(rb'X11 (\d+) (\d+) (\d) (\d)',('X11 %s 3000000 %s %s'%(shown,ns,nv)).encode())
 assert bool(eval(f,dict(report=report,requests=960,sink=types.SimpleNamespace(sent=sent),proc=types.SimpleNamespace(returncode=rc))))==want
out=[]
def fail():raise RuntimeError('trial')
for fn,rc in [(fail,1),(lambda:None,0)]:
 try:exec(compile(ast.Module(body=[t.body[-1]],type_ignores=[]),'main','exec'),dict(__name__='__main__',execute=fn,why=lambda e:out.append('FAIL'),say=out.append))
 except SystemExit as e:assert e.code==rc==1
 else:assert rc==0
assert out==['FAIL','COLLECTED']
assert c.index("with (work/'timing.json')")<c.index('    tail(work,initial,mon)')
print('R216_OK 6 2 EXACT_CLASS')
PY
```

### seq 9226까지의 커널 이력·IRQ 복구 경로

WSL Ubuntu · SHA256 `94de588719433a3dfb59adfa8a7160b1e8ccd1340ba6babaaca3c403214eaa0b`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b'class Watch(cam.Monitor):',b'class Watch(ScalerEvents,cam.Monitor):')\ncode+=b'\\n'+\"class ScalerEvents:\\n    \\\"\\\"\\\"Mixin for the verified four-slot SS1 stream with one I0S job at a time.\\n\\n    The MCS ISR handles both status bits in one call. Do not authorize a\\n    second submission on the warning alone. Match the resulting DONE to\\n    e850_run_preview's checked DQ before publishing that frame.\\n    \\\"\\\"\\\"\\n    MODULES = {\\n        'fimc_is': '16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5',\\n        'is_cis_ov5647': '0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c',\\n    }\\n    BOTH = '[@][0][HW:MCS0][WRN]107:start/end overlapped!! (0x3)'\\n    DONE = re.compile(r'\\\\[@\\\\]\\\\[0\\\\]\\\\[M0P\\\\]\\\\[F([0-9]+)\\\\] DONE\\\\(([0-3])\\\\)')\\n    OFF = re.compile(r'\\\\[@\\\\]\\\\[HW:MCS0\\\\]fs\\\\((\\\\d+)\\\\), cl\\\\((\\\\d+)\\\\), fe\\\\((\\\\d+)\\\\), dma\\\\((\\\\d+)\\\\)')\\n    tracking = False\\n\\n    def begin_scaler(self, camera, depth):\\n        if (self.tracking or depth != 4 or self.last is None\\n                or camera.NOTES != self.MODULES or not camera.compatible()):\\n            raise RuntimeError('unverified MCSC stream')\\n        self.done = self.presented = self.frame = self.combined = 0\\n        self.pending = self.totals = None\\n        self.draining = False\\n        self.tracking = True\\n\\n    def inspect(self, record, collect):\\n        if not self.tracking:\\n            return super().inspect(record, collect)\\n        prev = self.last\\n        try:\\n            super().inspect(record, collect)\\n        except RuntimeError as exc:\\n            # The parent has already validated record framing and continuity.\\n            if (collect or self.last != prev + 1\\n                    or str(exc) != f'kernel {self.last} {self.BOTH}'\\n                    or record.split(b';', 1)[1] != self.BOTH.encode() + b'\\\\n'\\n                    or self.pending is not None or self.totals is not None\\n                    or self.done != self.presented or self.draining):\\n                raise\\n            self.pending = (self.last, time.monotonic())\\n            print('MCS_PENDING', self.last, self.done + 1, flush=True)\\n            return\\n        msg = record.split(b';', 1)[1].split(b'\\\\n', 1)[0].decode(errors='replace')\\n        match = self.DONE.fullmatch(msg)\\n        if match:\\n            frame, index = map(int, match.groups())\\n            if (self.totals is not None or index != self.done % 4 or frame <= self.frame\\n                    or (not self.draining and self.done != self.presented)):\\n                raise RuntimeError('M0P completion sequence')\\n            self.frame = frame\\n            self.done += 1\\n        elif self.OFF.fullmatch(msg):\\n            if self.totals is not None or self.pending is not None:\\n                raise RuntimeError('unexpected MCSC stop')\\n            self.totals = tuple(map(int, self.OFF.fullmatch(msg).groups()))\\n\\n    def drain(self, *args, **kwargs):\\n        super().drain(*args, **kwargs)\\n        if self.tracking and self.pending and time.monotonic() - self.pending[1] > 1:\\n            raise RuntimeError('MCSC completion timeout')\\n\\n    def returned(self, request, frame):\\n        if (not self.tracking or self.draining or self.totals is not None\\n                or request != self.presented + 1 or (self.done, self.frame) != (request, frame)):\\n            raise RuntimeError('M0P DONE and DQ differ')\\n        self.presented = request\\n        if self.pending is not None:\\n            print('MCS_MATCHED', self.pending[0], request, frame, flush=True)\\n            self.combined += 1\\n            self.pending = None\\n\\n    def finish_scaler(self, result):\\n        if (not self.tracking or self.pending is not None or not self.frame\\n                or self.totals != (self.frame, self.frame - 1, self.frame, self.frame)\\n                or (self.done, self.frame) != (result['request'], result['frame'])\\n                or not 0 <= self.done - self.presented <= (3 if self.draining else 0)):\\n            raise RuntimeError('incomplete MCSC stream')\\n        self.tracking = False\\n        return self.combined\\n\".encode()\ncode=once(code,b\"   if getattr(self,'armed',False):\",b\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\n   if getattr(self,'armed',False):\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n def add42(rows,b):\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\n  c=split(b,5985,8274)\n  need(rows[5985:]==c[:1304],'overlap 42')\n  rows=rows[:5985]+c\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\n  return rows\n prev=P('/run/e850-isp-archive-42')\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\n rows=add42(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\n def add43(rows,b):\n  need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')\n  c=split(b,8274,9226)\n  need(rows[8274:]==c[:1],'overlap 43')\n  rows=rows[:8274]+c\n  need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')\n  return rows\n prev=P('/run/e850-isp-archive-43')\n integrity(prev,'9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f')\n rows=add43(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='e9b512220b8e1057eddfce018a42de909774eae64b7648ceddc539e11f8f4bfe','prefix_43')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857,9059,9103,9123,9124,9155],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.bridge=[rows[-1]]\n mon.drain(False,rows)\n need(mon.last>=9226,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef combine(meta,initial,log,ring):\n number=lambda r:int(r.split(b',',2)[1])\n def check(rows,first):\n  for i,row in enumerate(rows,first):\n   need(row.endswith(b'\\n') and number(row)==i and b';' in row,'journal_sequence')\n need(meta and ring and number(meta[-1])==initial,'log_bound')\n first=number(meta[0])\n check(meta,first)\n data=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',log)[1:]\n need(b''.join(data)==log,'bad_log')\n check(data,initial+1)\n start=number(ring[0])\n check(ring,start)\n end=initial+len(data)\n need(start<=end<=number(ring[-1]),'no_live_overlap')\n rows=meta+data\n at=max(start,first)\n need(rows[at-first:]==ring[at-start:end-start+1],'tail_mismatch')\n rows.extend(ring[end-start+1:])\n return b''.join(rows),b''.join(rows[initial-first:]),ring[end-start+1:]\ndef tail(work,initial,mon):\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  ring=[]\n  for _ in range(18000):\n   try:ring.append(os.read(fd,65536))\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if ring:raise\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n whole,last,new=combine(mon.bridge,initial,(work/'camera.kmsg').read_bytes(),ring)\n need(len(whole)<8388608 and whole.endswith(last),'size')\n with (work/'tail.kmsg').open('xb') as f:need(f.write(last)==len(last),'short_tail')\n with P('/run/e850-isp-archive-44').open('xb') as f:need(f.write(whole)==len(whole),'short_archive')\n mon.armed=False\n mon.bridge=None\n for row in new:mon.inspect(row,False)\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\nrequests=960\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\n color=co.Color.from_buffer_copy(bytes(color))\n color.gains[0]=1.06\n color.gains[3]=1.15\n co._check_controls(1,color)\n need(sha(bytes(color))=='330dba260eb778a1df3fbaf007d791efcecb09f88c2c064c094e4ccb1630caa5','gains')\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=9226,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     mon.begin_scaler(cam,4)\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   mon.returned(req,seq)\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,requests):samples[req]=(nv,ba)\n   more=req<=3 or sink.offer(nv)\n   mon.draining=not more\n   return more\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,requests,time.monotonic_ns()+32_000_000_000,publish,paired=True)\n   say('MCS_VERIFIED',mon.finish_scaler(review))\n   need(review['request']==len(frames)==requests and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\n    tail(work,initial,mon)\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/health.json','2b5650cb524e035b490079cf52648b7aeb9a0a7285dc0e28def06a0ba8b440db')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\nmissed={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  # Round trip on Tk's own connection before the second X connection reads.\\n  window.winfo_pointerxy()\\n  b=pixels(panel)\\n  samples[n]=b\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in missed.items():\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\n print('X11_UNMATCHED',len(missed),flush=True)\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\nif missed:raise RuntimeError('X11 frame discrepancy')\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=int(report[1])<=sink.sent<=requests-3 and report.groups()[2:]==(b'3',b'3'),'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'gated'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'gated_requested').exists(),'already_requested')\n with (candidate/'gated_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<39,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n  raise SystemExit(1)\n else:say('COLLECTED')",g)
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
hist9=(d/'e850-isp-history-au_nlt_i/prefix.kmsg').read_bytes()
msgs+=[split(hist9)[n-5046].split(b';',1)[1].strip() for n in []]
hist10=(d/'e850-isp-history-7wot6n00/prefix.kmsg').read_bytes()
msgs+=[split(hist10)[n-5985].split(b';',1)[1].strip() for n in []]
hist11=(d/'e850-isp-history-uf6np8t0/prefix.kmsg').read_bytes()
msgs+=[split(hist11)[n-8274].split(b';',1)[1].strip() for n in [9059,9103,9123]]
msgs+=[b'corrupt',b'corrupt2',b'corrupt3',b'corrupt4',b'corrupt5',b'corrupt6',b'corrupt7',b'corrupt8',b'corrupt9',b'corrupt10',b'corrupt11']
for i,msg in enumerate(msgs):
 with tempfile.TemporaryDirectory() as folder,ExitStack() as stack:
  first=split(hist11)[-2:]
  test=([] if msg==b'no-overlap' else first)+[b'6,'+(b'9228' if msg==b'gap' else b'9227')+b',234,-;'+msg+b'\n']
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
   if str(path)=='/run/e850-isp-archive-41':return hist9+(b'!' if msg==b'corrupt9' else b'')
   if str(path)=='/run/e850-isp-archive-42':return hist10+(b'!' if msg==b'corrupt10' else b'')
   if str(path)=='/run/e850-isp-archive-43':return hist11+(b'!' if msg==b'corrupt11' else b'')
   assert str(path)=='/run/e850-platform-startup.kmsg';return start
  with patch.object(cam,'descriptor',lambda *a:77),patch.object(P,'is_file',return_value=True),patch.object(P,'resolve',lambda self,strict:self),patch.object(P,'stat',return_value=types.SimpleNamespace(st_uid=0,st_mode=0o600,st_size=len(start))),patch.object(P,'read_bytes',contents),patch.object(os,'read',read),patch.object(os,'lseek',lambda *a:0):
   try:assert g['attach'](cam,stack,ops,P(folder)).last==9227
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

### MCSC 동시 상태를 포함한 960쌍 모의

WSL Ubuntu · SHA256 `8e4702e9cef7664829fbbd94e1bfc83accd7062c147c9f558f1423d624dcd3ba`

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
 exec("import hashlib,os,sys,stat\nfrom pathlib import Path as P\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\nraw=spref.read_bytes()\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\n_g={'__name__':'verified','owner_pid':os.getpid()}\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\ndef once(src,a,b):\n if src.count(a)!=1:raise RuntimeError('source_anchor')\n return src.replace(a,b)\ncode=once(code,b\"def dest(k):return (fw\",b\"\"\"updates={\"isp.so\":[72448,\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\"],\"color.py\":[23032,\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\"]}\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\ncandidate=base/'stream-39bb57f2b9da48bb'\npins.update(updates)\ndef dest(k):return candidate/k if k in updates else (fw\"\"\")\ncode=once(code,b\"p=base/(s+'.py')\",b\"p=dest(s+'.py')\")\ncode=once(code,b\"lib=c.CDLL(str(base/'isp.so'))\",b\"lib=c.CDLL(str(dest('isp.so')))\")\ncode=once(code,b\"e850_collect_one\",b\"e850_run_preview\")\ncode=once(code,b\"|unhandled exception\",b\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\")\ncode=once(code,b'class Watch(cam.Monitor):',b'class Watch(ScalerEvents,cam.Monitor):')\ncode+=b'\\n'+\"class ScalerEvents:\\n    \\\"\\\"\\\"Mixin for the verified four-slot SS1 stream with one I0S job at a time.\\n\\n    The MCS ISR handles both status bits in one call. Do not authorize a\\n    second submission on the warning alone. Match the resulting DONE to\\n    e850_run_preview's checked DQ before publishing that frame.\\n    \\\"\\\"\\\"\\n    MODULES = {\\n        'fimc_is': '16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5',\\n        'is_cis_ov5647': '0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c',\\n    }\\n    BOTH = '[@][0][HW:MCS0][WRN]107:start/end overlapped!! (0x3)'\\n    DONE = re.compile(r'\\\\[@\\\\]\\\\[0\\\\]\\\\[M0P\\\\]\\\\[F([0-9]+)\\\\] DONE\\\\(([0-3])\\\\)')\\n    OFF = re.compile(r'\\\\[@\\\\]\\\\[HW:MCS0\\\\]fs\\\\((\\\\d+)\\\\), cl\\\\((\\\\d+)\\\\), fe\\\\((\\\\d+)\\\\), dma\\\\((\\\\d+)\\\\)')\\n    tracking = False\\n\\n    def begin_scaler(self, camera, depth):\\n        if (self.tracking or depth != 4 or self.last is None\\n                or camera.NOTES != self.MODULES or not camera.compatible()):\\n            raise RuntimeError('unverified MCSC stream')\\n        self.done = self.presented = self.frame = self.combined = 0\\n        self.pending = self.totals = None\\n        self.draining = False\\n        self.tracking = True\\n\\n    def inspect(self, record, collect):\\n        if not self.tracking:\\n            return super().inspect(record, collect)\\n        prev = self.last\\n        try:\\n            super().inspect(record, collect)\\n        except RuntimeError as exc:\\n            # The parent has already validated record framing and continuity.\\n            if (collect or self.last != prev + 1\\n                    or str(exc) != f'kernel {self.last} {self.BOTH}'\\n                    or record.split(b';', 1)[1] != self.BOTH.encode() + b'\\\\n'\\n                    or self.pending is not None or self.totals is not None\\n                    or self.done != self.presented or self.draining):\\n                raise\\n            self.pending = (self.last, time.monotonic())\\n            print('MCS_PENDING', self.last, self.done + 1, flush=True)\\n            return\\n        msg = record.split(b';', 1)[1].split(b'\\\\n', 1)[0].decode(errors='replace')\\n        match = self.DONE.fullmatch(msg)\\n        if match:\\n            frame, index = map(int, match.groups())\\n            if (self.totals is not None or index != self.done % 4 or frame <= self.frame\\n                    or (not self.draining and self.done != self.presented)):\\n                raise RuntimeError('M0P completion sequence')\\n            self.frame = frame\\n            self.done += 1\\n        elif self.OFF.fullmatch(msg):\\n            if self.totals is not None or self.pending is not None:\\n                raise RuntimeError('unexpected MCSC stop')\\n            self.totals = tuple(map(int, self.OFF.fullmatch(msg).groups()))\\n\\n    def drain(self, *args, **kwargs):\\n        super().drain(*args, **kwargs)\\n        if self.tracking and self.pending and time.monotonic() - self.pending[1] > 1:\\n            raise RuntimeError('MCSC completion timeout')\\n\\n    def returned(self, request, frame):\\n        if (not self.tracking or self.draining or self.totals is not None\\n                or request != self.presented + 1 or (self.done, self.frame) != (request, frame)):\\n            raise RuntimeError('M0P DONE and DQ differ')\\n        self.presented = request\\n        if self.pending is not None:\\n            print('MCS_MATCHED', self.pending[0], request, frame, flush=True)\\n            self.combined += 1\\n            self.pending = None\\n\\n    def finish_scaler(self, result):\\n        if (not self.tracking or self.pending is not None or not self.frame\\n                or self.totals != (self.frame, self.frame - 1, self.frame, self.frame)\\n                or (self.done, self.frame) != (result['request'], result['frame'])\\n                or not 0 <= self.done - self.presented <= (3 if self.draining else 0)):\\n            raise RuntimeError('incomplete MCSC stream')\\n        self.tracking = False\\n        return self.combined\\n\".encode()\ncode=once(code,b\"   if getattr(self,'armed',False):\",b\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\n   if getattr(self,'armed',False):\")\ncode=once(code,b\" mon.attach()\\n need(mon.last>=2020,'short_kmsg')\",br\"\"\" def split(raw,n,end):\n  a=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',raw)[1:]\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\n'),'continuity')\n  return a\n def join(pre,history):\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\n  a,b=split(pre,0,2020),split(history,1325,3314)\n  need(a[1325:]==b[:696],'overlap')\n  rows=a[:1325]+b\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\n  return rows\n hist=P('/run/e850-isp-archive-33')\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\n def add(rows,b):\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\n  c=split(b,1774,3737)\n  need(rows[1774:]==c[:1541],'overlap 34')\n  rows=rows[:1774]+c\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\n  return rows\n prev=P('/run/e850-isp-archive-34')\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\n rows=add(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\n def add35(rows,b):\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\n  c=split(b,2118,4070)\n  need(rows[2118:]==c[:1620],'overlap 35')\n  rows=rows[:2118]+c\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\n  return rows\n prev=P('/run/e850-isp-archive-35')\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\n rows=add35(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\n def add36(rows,b):\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\n  c=split(b,2420,4401)\n  need(rows[2420:]==c[:1651],'overlap 36')\n  rows=rows[:2420]+c\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\n  return rows\n prev=P('/run/e850-isp-archive-36')\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\n rows=add36(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\n def add37(rows,b):\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\n  c=split(b,2787,4793)\n  need(rows[2787:]==c[:1615],'overlap 37')\n  rows=rows[:2787]+c\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\n  return rows\n prev=P('/run/e850-isp-archive-37')\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\n rows=add37(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\n def add38(rows,b):\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\n  c=split(b,3407,5461)\n  need(rows[3407:]==c[:1387],'overlap 38')\n  rows=rows[:3407]+c\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\n  return rows\n prev=P('/run/e850-isp-archive-38')\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\n rows=add38(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\n def add39(rows,b):\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\n  c=split(b,3825,5911)\n  need(rows[3825:]==c[:1637],'overlap 39')\n  rows=rows[:3825]+c\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\n  return rows\n prev=P('/run/e850-isp-archive-39')\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\n rows=add39(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\n def add40(rows,b):\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\n  c=split(b,4260,6378)\n  need(rows[4260:]==c[:1652],'overlap 40')\n  rows=rows[:4260]+c\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\n  return rows\n prev=P('/run/e850-isp-archive-40')\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\n rows=add40(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\n def add41(rows,b):\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\n  c=split(b,5046,7288)\n  need(rows[5046:]==c[:1333],'overlap 41')\n  rows=rows[:5046]+c\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\n  return rows\n prev=P('/run/e850-isp-archive-41')\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\n rows=add41(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\n def add42(rows,b):\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\n  c=split(b,5985,8274)\n  need(rows[5985:]==c[:1304],'overlap 42')\n  rows=rows[:5985]+c\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\n  return rows\n prev=P('/run/e850-isp-archive-42')\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\n rows=add42(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\n def add43(rows,b):\n  need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')\n  c=split(b,8274,9226)\n  need(rows[8274:]==c[:1],'overlap 43')\n  rows=rows[:8274]+c\n  need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')\n  return rows\n prev=P('/run/e850-isp-archive-43')\n integrity(prev,'9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f')\n rows=add43(rows,prev.read_bytes())\n need(sha(b''.join(rows))=='e9b512220b8e1057eddfce018a42de909774eae64b7648ceddc539e11f8f4bfe','prefix_43')\n failed=[]\n for n,q in enumerate(rows):\n  try:mon.inspect(q,False)\n  except RuntimeError as e:\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\n   failed.append(n)\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857,9059,9103,9123,9124,9155],'failure_record')\n say('PRIOR_DIAGNOSTICS',len(failed))\n mon.bridge=[rows[-1]]\n mon.drain(False,rows)\n need(mon.last>=9226,'short_kmsg')\"\"\")\nexec(compile(code,str(spref),'exec'),_g)\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\ndef setpath(val):\n b=val.encode('ascii')\n need(0<len(b)<255 and b'\\n' not in b,'path_length')\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n try:need(os.write(fd,b)==len(b),'path_write')\n finally:os.close(fd)\n need(param.read_bytes()==b+b'\\n','path_read')\ndef restore():\n if param.read_bytes()==str(fw).encode()+b'\\n':setpath('/lib/firmware')\n need(param.read_bytes()==b'/lib/firmware\\n','restore')\n@contextmanager\ndef inputs():\n need(origin(),'inputs')\n try:\n  setpath(str(fw))\n  say('FIRMWARE_WINDOW')\n  yield\n finally:\n  restore()\n  say('FIRMWARE_RESTORED')\ndef combine(meta,initial,log,ring):\n number=lambda r:int(r.split(b',',2)[1])\n def check(rows,first):\n  for i,row in enumerate(rows,first):\n   need(row.endswith(b'\\n') and number(row)==i and b';' in row,'journal_sequence')\n need(meta and ring and number(meta[-1])==initial,'log_bound')\n first=number(meta[0])\n check(meta,first)\n data=re.split(rb'(?m)(?=^\\d+,\\d+,\\d+,[^;\\n]+;)',log)[1:]\n need(b''.join(data)==log,'bad_log')\n check(data,initial+1)\n start=number(ring[0])\n check(ring,start)\n end=initial+len(data)\n need(start<=end<=number(ring[-1]),'no_live_overlap')\n rows=meta+data\n at=max(start,first)\n need(rows[at-first:]==ring[at-start:end-start+1],'tail_mismatch')\n rows.extend(ring[end-start+1:])\n return b''.join(rows),b''.join(rows[initial-first:]),ring[end-start+1:]\ndef tail(work,initial,mon):\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\n try:\n  os.lseek(fd,0,0)\n  ring=[]\n  for _ in range(18000):\n   try:ring.append(os.read(fd,65536))\n   except BlockingIOError:break\n   except BrokenPipeError:\n    if ring:raise\n  else:raise RuntimeError('tail_bound')\n finally:os.close(fd)\n whole,last,new=combine(mon.bridge,initial,(work/'camera.kmsg').read_bytes(),ring)\n need(len(whole)<8388608 and whole.endswith(last),'size')\n with (work/'tail.kmsg').open('xb') as f:need(f.write(last)==len(last),'short_tail')\n with P('/run/e850-isp-archive-44').open('xb') as f:need(f.write(whole)==len(whole),'short_archive')\n mon.armed=False\n mon.bridge=None\n for row in new:mon.inspect(row,False)\ndef trace_session(co,work):\n original=co._bind_preview\n @contextmanager\n def traced(*args,**kw):\n  with original(*args,**kw) as triple:\n   lib,s,t=triple\n   try:yield triple\n   finally:\n    x=c.string_at(s,144)\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\n    y=c.string_at(ptr,312)\n    a=struct.unpack_from('<10i',x,92)\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\n co._bind_preview=traced\nrequests=960\ndef attempt(comps,work,sink):\n cam,ops,co,lib,color,render=comps\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\n color=co.Color.from_buffer_copy(bytes(color))\n color.gains[0]=1.06\n color.gains[3]=1.15\n co._check_controls(1,color)\n need(sha(bytes(color))=='330dba260eb778a1df3fbaf007d791efcecb09f88c2c064c094e4ccb1630caa5','gains')\n trace_session(co,work)\n out=work/'frame';out.mkdir(0o700)\n with ExitStack() as stack:\n  mon=attach(cam,stack,ops,work)\n  initial=mon.last\n  def guard():\n   healthy(cam)\n   need(not cam.STOP and mon.last>=9226,'continuity')\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\n   return True\n  @contextmanager\n  def prepare(check):\n   check()\n   with inputs(),cam.console():\n    check()\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\n     check()\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n     mon.begin_scaler(cam,4)\n     yield triple\n  frames=[]\n  samples={}\n  def publish(req,seq,nv,ba):\n   mon.returned(req,seq)\n   if req==1:csi_state(True)\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\n   frames.append([req,seq,time.monotonic_ns()])\n   if req in (4,requests):samples[req]=(nv,ba)\n   more=req<=3 or sink.offer(nv)\n   mon.draining=not more\n   return more\n  try:\n   review=co.guarded_preview(cam,mon,guard,prepare,color,requests,time.monotonic_ns()+32_000_000_000,publish,paired=True)\n   say('MCS_VERIFIED',mon.finish_scaler(review))\n   need(review['request']==len(frames)==requests and review['frame']==frames[-1][1],'review')\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\n  finally:\n   try:\n    for i in range(6):\n     mon.drain(False);time.sleep(.05)\n    mon.drain(False)\n    healthy(cam)\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\n    restore()\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\n   finally:\n    with (work/'health.json').open('x') as f:\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\n    for req,(nv,ba) in samples.items():\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\n    tail(work,initial,mon)\ndef export(work,nonce):\n import tarfile\n root=P('/dev/shm')/('e850-private-'+nonce)\n root.mkdir(0o700)\n tar=root/'capture.tar'\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\n  for p in sorted(work.rglob('*')):\n   if p.is_file():\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\n    f.add(p,str(p.relative_to(work)),recursive=False)\n n=tar.stat().st_size\n need(n<=16777216,'archive')\n h=sha(tar.read_bytes())\n os.chown(tar,1000,-1)\n os.chown(root,1000,-1)\n say('DATA',nonce,n,h)\ndef stage_changes():\n current()\n need(read(base/'requested')=='eea52e740260','first_request')\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/health.json','2b5650cb524e035b490079cf52648b7aeb9a0a7285dc0e28def06a0ba8b440db')\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\n directory(base,0)\n directory(candidate,0)\n for key,pin in updates.items():checked(dest(key),pin)\n current()\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\ndef csi_state(active):\n n=P('/proc/device-tree/is_sensor1@14410000')\n need((n/'interrupt-names').read_bytes().split(b'\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\n d=P('/sys/kernel/irq/139')\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\n if active:\n  verify_irq(139,'4')\n  say('CSI_ON_CPU4')\ndef getirq():\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\n irq={}\n for row in read('/proc/interrupts').splitlines():\n  a=row.split()\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\n   i=int(a[0][:-1])\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\n   irq[i]=list(map(int,a[1:9]))\n need(irq.keys()==routes.keys(),'irqs')\n return irq\ndef verify_irq(i,mode):\n p=P('/proc/irq')/str(i)\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\ndef change_irq(i,mode):\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\n b=(mode+'\\n').encode('ascii')\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\n try:need(os.write(fd,b)==len(b),'irq_write')\n finally:os.close(fd)\n verify_irq(i,mode)\n@contextmanager\ndef split_irq(cam):\n healthy(cam)\n before=getirq()\n csi_state(False)\n for i in [*routes,139]:verify_irq(i,'0-7')\n changed=[]\n try:\n  for i,(_,cpu) in routes.items():\n   changed.append(i)\n   change_irq(i,str(cpu))\n  changed.append(139)\n  change_irq(139,'4')\n  say('IRQ_PREPARED')\n  try:\n   yield\n  finally:\n   after=getirq()\n   csi_state(False)\n   verify_irq(139,'4')\n   for i,(_,cpu) in routes.items():\n    delta=[a-b for a,b in zip(after[i],before[i])]\n    say('IRQ',i,*delta)\n    verify_irq(i,str(cpu))\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\n finally:\n  errors=[]\n  for i in reversed(changed):\n   try:change_irq(i,'0-7')\n   except BaseException as e:\n    why(e)\n    errors.append(i)\n  need(not errors,'irq_restore')\n  say('IRQ_RESTORED',len(changed))\ndef placement():\n available=os.sched_getaffinity(0)\n need(available==set(range(8)),'affinity')\n chosen=set(range(6,8))\n os.sched_setaffinity(0,chosen)\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\n say('PROCESS_CPUS_6_7')\nviewroot=P('/run/e850-isp')\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\nviewfiles={\"e850_isp_stream.py\":[3864,\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\"],\"e850-preview.py\":[16788,\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\"]}\nobserver=\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\nfrom pathlib import Path as P\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\ndst.mkdir(0o700)\\nlib=c.CDLL('libX11.so.6')\\nptr=c.c_void_p\\ndef fn(name,restype,*args):\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\nclass XImage(c.Structure):\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\ndef pixels(panel):\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\n d=op(None)\\n assert d\\n try:\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\n  assert p\\n  try:\\n   x=XImage.from_address(p)\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\n   b=c.string_at(x.data,x.stride*x.height)\\n   rgb=bytearray(640*480*3)\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\n   return b'P6\\\\n640 480\\\\n255\\\\n'+bytes(rgb)\\n  finally:dispose(p)\\n finally:close(d)\\nframes=[]\\nsamples={}\\nmissed={}\\noriginal=tk.Tk.update_idletasks\\nphoto=tk.PhotoImage.__init__\\ndef newphoto(self,*a,**kw):\\n photo(self,*a,**kw)\\n self.proof=kw.get('data')\\ndef update(window):\\n original(window)\\n assert window.title()=='OV5647 ISP'\\n panel,=window.winfo_children()\\n frames.append(time.monotonic_ns())\\n n=len(frames)\\n if n in (4,24,64):\\n  # Round trip on Tk's own connection before the second X connection reads.\\n  window.winfo_pointerxy()\\n  b=pixels(panel)\\n  samples[n]=b\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\ntk.PhotoImage.__init__=newphoto\\ntk.Tk.update_idletasks=update\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\nassert mod['isp_status']()[0][-1][1]=='Available'\\ntry:mod['isp']()\\nfinally:\\n for n,b in missed.items():\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\n print('X11_UNMATCHED',len(missed),flush=True)\\n for n,b in samples.items():\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\nif missed:raise RuntimeError('X11 frame discrepancy')\"\napp=viewroot/'client-883035b2d5d94147'\ndef stage_display():\n current()\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\n for p in (viewroot,app):\n  st=p.lstat()\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\n for k,(n,h) in parts.items():\n  p=app/k\n  integrity(p,h)\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\n current()\ndef one_view(comps,work,nonce):\n import runpy\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\n runtime='/run/e850-desktop-e850'\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\n with tx['listener'](1000) as server:\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\n  try:\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\n    with tx['Output'](client) as sink:\n     attempt(comps,work,sink)\n  finally:\n   try:out,_=proc.communicate(timeout=3)\n   except sp.TimeoutExpired:\n    proc.terminate()\n    out,_=proc.communicate(timeout=2)\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\n   report=re.search(rb'(?m)^X11 (\\d{1,5}) (\\d{1,9}) (\\d) (\\d)$',out)\n   if report:say('DISPLAY',*map(int,report.groups()))\n   say('VIEWER_EXIT',proc.returncode)\n say('SENT',sink.sent)\n need(not proc.returncode and report and 64<=int(report[1])<=sink.sent<=requests-3 and report.groups()[2:]==(b'3',b'3'),'display_output')\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\ndef execute():\n current()\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\n nonce=sys.argv[3]\n placement()\n stage_changes()\n work=candidate/'gated'\n work.mkdir(0o700)\n comps=setup()\n stage_display()\n cam=comps[0]\n console=cam.value(cam.PRINTK).split()\n need(console==['8','4','1','7'],'console')\n need(not cam.STOP and not (candidate/'gated_requested').exists(),'already_requested')\n with (candidate/'gated_requested').open('x') as f:f.write(nonce)\n with split_irq(cam):\n  capture(comps,work,cam,console,nonce)\ndef capture(comps,work,cam,console,nonce):\n pid=os.fork()\n if not pid:\n  try:\n   one_view(comps,work,nonce)\n  except BaseException as e:\n   why(e)\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\n   os._exit(1)\n  os._exit(0)\n try:\n  start=time.monotonic();stop_sent=False\n  while True:\n   r,status=os.waitpid(pid,os.WNOHANG)\n   if r:break\n   try:\n    cam.thermal()\n    need(not cam.STOP and time.monotonic()-start<39,'expired')\n   except BaseException as e:\n    if not stop_sent:\n     say('STOP_REQUEST',type(e).__name__)\n     os.kill(pid,signal.SIGTERM)\n     stop_sent=True\n   time.sleep(.05)\n  say('CHILD',os.waitstatus_to_exitcode(status))\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\n finally:\n  try:\n   restore()\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\n    cam.PRINTK.write_text('8\\n')\n   need(cam.value(cam.PRINTK).split()==console,'console')\n   healthy(cam)\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\n  finally:\n   export(work,nonce)\nif __name__=='__main__':\n try:execute()\n except Exception as e:\n  why(e)\n  raise SystemExit(1)\n else:say('COLLECTED')",g)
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
  class Simulated(g['ScalerEvents'],cam.Monitor):
   def event(self,msg):self.inspect(('4,%d,100,-;%s\n'%(self.last+1,msg)).encode(),False)
   def returned(self,n,f):
    if n==193:self.event(self.BOTH)
    self.event('[@][0][M0P][F%d] DONE(%d)'%(f,(n-1)%4))
    super().returned(n,f)
   def finish_scaler(self,v):
    while self.done < v['request']:self.event('[@][0][M0P][F%d] DONE(%d)'%(self.frame+3,self.done%4))
    self.event('[@][HW:MCS0]fs(%d), cl(%d), fe(%d), dma(%d)'%(self.frame,self.frame-1,self.frame,self.frame))
    return super().finish_scaler(v)
  cam.NOTES=Simulated.MODULES.copy()
  cam.compatible=lambda:True
  mon=Simulated(rd);mon.last=9226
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
   assert len(received)==sink.sent and 0<sink.sent<=957 and received[-1]==(959%256,wire.SIZE)
   assert received[0][0]>=3 and all(0<(q[0]-p[0])%256<128 for p,q in zip(received,received[1:]))
   print('SENT',sink.sent)
  except (OSError,RuntimeError,ValueError) as e:
   if kind=='close':assert lib.frames()==7 and lib.checked() and lib.state()==1
   print('EXPECTED',kind,type(e).__name__,str(e)[:50])
   assert kind!='normal' and not (q/'frame/review.json').exists()
  else:
   assert kind=='normal'
   v=json.loads((q/'timing.json').read_text())
   assert [r[:2] for r in v]==[[i+1,17+3*i] for i in range(960)]
   assert lib.waited()>=3840 and lib.deferred()==1920 and lib.checked()==1 and lib.frames()==960 and lib.state()==1
   assert mon.combined==1 and not mon.tracking
   for r in [4,960]:
    assert (q/f'frame/{r}.ba81').read_bytes()==bytes([r%256])*307200
    assert (q/f'frame/{r}.nv12').read_bytes()[:8]==bytes(i%256 for i in range(r-1,r+7))
   assert json.loads((q/'session.json').read_text())['frame']==17+3*(960-1)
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

### 하드웨어 ISP와 M0P 완료·실제 반환 교차 검증 44

WSL Ubuntu · SHA256 `fb894221d441185ee016f7c5bf4918c6ae50c3d67d6b34086f15dc25d6dca892`

```bash
set -eu
python3 -I - live <<'OUTER'
import os,sys,re,subprocess as sp,hashlib
from pathlib import Path as P
os.umask(0o077)
body="from pathlib import Path as P\nimport hashlib,os,sys,time,runpy,termios,select,tempfile,stat\nos.umask(0o077)\np=P('tools/functional-acceptance/e850-wifi-recovery-reboot.py')\nassert hashlib.sha256(p.read_bytes()).hexdigest()=='738951a10697eb64c35201b14240136dd9f9918117aa5927dc24af33f6ac3940'\nns=runpy.run_path(str(p))\nbase=P.home()/'.local/share/e850-evidence'\nuid=int(sys.argv[1]);gid=int(sys.argv[2])\nassert uid>0 and gid>0 and base.stat().st_uid==uid and not base.stat().st_mode&0o022 and base.resolve()==base\nfd,attrs=ns['uart']()\ntry:\n os.setgroups([]);os.setgid(gid);os.setuid(uid)\n assert os.geteuid()==uid\n k,n=tempfile.mkstemp(dir=base,prefix='e850-isp-ftdi-',suffix='.log')\n path=P(n)\n with os.fdopen(k,'wb',buffering=0) as out:\n  stop=path.with_suffix('.done')\n  assert not stop.exists()\n  end=time.monotonic()+115\n  print('RX_READY',path.name,flush=True)\n  while time.monotonic()<end and out.tell()<6000000:\n   if select.select([fd],[],[],.20)[0]:\n    b=os.read(fd,8192)\n    if not b:raise RuntimeError('FTDI lost')\n    out.write(b)\n   if stop.is_file() and time.time()-stop.stat().st_mtime>2:break\n  out.flush()\nfinally:\n termios.tcsetattr(fd,termios.TCSANOW,attrs)\n os.close(fd)\nb=path.read_bytes()\nprint('RX_END',len(b),hashlib.sha256(b).hexdigest(),{q.decode():b.count(q) for q in (b'Kernel panic',b'BUG:',b'Call trace:',b'SysMMU',b'ITMON',b'EXT4-fs error',b'CSIS',b'TuneSet',b'Unhandled fault')},flush=True)"
job="set -e\npowershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match \"VID_1D6B&PID_0104\" -and $_.FriendlyName -match \"\\(COM12\\)\" -and $_.Status -eq \"OK\"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains \"COM12\"){ \"ACM_NOT_READY\";exit 4 };\"ACM_READY\"'\npython3 -I - pair live <<'PY'\nimport runpy,hashlib,json,secrets,sys,re,subprocess,os\nfrom pathlib import Path\nos.umask(0o077)\nm=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')\nhelper,preflight,port=m['load']()\ntoken=secrets.token_hex(6)\nboot='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nassert re.fullmatch('[0-9a-f]{64}',boot)\nguard='set -eu; test \"$(id -u)\" = 0 && test \"$(cat /proc/1/comm)\" = systemd && test \"$(tr -d \"\\\\n\" </proc/sys/kernel/random/boot_id | sha256sum | cut -d\" \" -f1)\" = '+boot+' && test \"$(cat /sys/class/udc/13600000.dwc3/state)\" = configured || exit 23; '\nfrom pathlib import Path as P\npr=\"import hashlib,os,sys,stat\\nfrom pathlib import Path as P\\nspref=P('/run/e850-nvram-ca2f2231c0a6/check.py')\\nif spref.resolve(strict=True)!=spref or spref.stat().st_uid or spref.stat().st_mode&0o077:raise RuntimeError('guard_owner')\\nraw=spref.read_bytes()\\nif hashlib.sha256(raw).hexdigest()!='e9545875a127678f9632e7158a7469277410538dedeb8b9eed8854c2be570a9b':raise RuntimeError('guard_identity')\\n_g={'__name__':'verified','owner_pid':os.getpid()}\\nif raw.count(b'os.getppid()==1 and os.uname()')!=1:raise RuntimeError('parent_guard')\\ncode=raw.replace(b'os.getppid()==1 and os.uname()',b'os.getppid()==(1 if os.getpid()==owner_pid else owner_pid) and os.uname()')\\ndef once(src,a,b):\\n if src.count(a)!=1:raise RuntimeError('source_anchor')\\n return src.replace(a,b)\\ncode=once(code,b\\\"def dest(k):return (fw\\\",b\\\"\\\"\\\"updates={\\\"isp.so\\\":[72448,\\\"02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4\\\"],\\\"color.py\\\":[23032,\\\"7a09c0e90ccad49b28f9d8cca6b496161c1863952e647fd9ab0af304b3c08d37\\\"]}\\nincoming=P('/dev/shm/e850-nv-39bb57f2b9da48bb')\\ncandidate=base/'stream-39bb57f2b9da48bb'\\npins.update(updates)\\ndef dest(k):return candidate/k if k in updates else (fw\\\"\\\"\\\")\\ncode=once(code,b\\\"p=base/(s+'.py')\\\",b\\\"p=dest(s+'.py')\\\")\\ncode=once(code,b\\\"lib=c.CDLL(str(base/'isp.so'))\\\",b\\\"lib=c.CDLL(str(dest('isp.so')))\\\")\\ncode=once(code,b\\\"e850_collect_one\\\",b\\\"e850_run_preview\\\")\\ncode=once(code,b\\\"|unhandled exception\\\",b\\\"|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception\\\")\\ncode=once(code,b'class Watch(cam.Monitor):',b'class Watch(ScalerEvents,cam.Monitor):')\\ncode+=b'\\\\n'+\\\"class ScalerEvents:\\\\n    \\\\\\\"\\\\\\\"\\\\\\\"Mixin for the verified four-slot SS1 stream with one I0S job at a time.\\\\n\\\\n    The MCS ISR handles both status bits in one call. Do not authorize a\\\\n    second submission on the warning alone. Match the resulting DONE to\\\\n    e850_run_preview's checked DQ before publishing that frame.\\\\n    \\\\\\\"\\\\\\\"\\\\\\\"\\\\n    MODULES = {\\\\n        'fimc_is': '16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5',\\\\n        'is_cis_ov5647': '0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c',\\\\n    }\\\\n    BOTH = '[@][0][HW:MCS0][WRN]107:start/end overlapped!! (0x3)'\\\\n    DONE = re.compile(r'\\\\\\\\[@\\\\\\\\]\\\\\\\\[0\\\\\\\\]\\\\\\\\[M0P\\\\\\\\]\\\\\\\\[F([0-9]+)\\\\\\\\] DONE\\\\\\\\(([0-3])\\\\\\\\)')\\\\n    OFF = re.compile(r'\\\\\\\\[@\\\\\\\\]\\\\\\\\[HW:MCS0\\\\\\\\]fs\\\\\\\\((\\\\\\\\d+)\\\\\\\\), cl\\\\\\\\((\\\\\\\\d+)\\\\\\\\), fe\\\\\\\\((\\\\\\\\d+)\\\\\\\\), dma\\\\\\\\((\\\\\\\\d+)\\\\\\\\)')\\\\n    tracking = False\\\\n\\\\n    def begin_scaler(self, camera, depth):\\\\n        if (self.tracking or depth != 4 or self.last is None\\\\n                or camera.NOTES != self.MODULES or not camera.compatible()):\\\\n            raise RuntimeError('unverified MCSC stream')\\\\n        self.done = self.presented = self.frame = self.combined = 0\\\\n        self.pending = self.totals = None\\\\n        self.draining = False\\\\n        self.tracking = True\\\\n\\\\n    def inspect(self, record, collect):\\\\n        if not self.tracking:\\\\n            return super().inspect(record, collect)\\\\n        prev = self.last\\\\n        try:\\\\n            super().inspect(record, collect)\\\\n        except RuntimeError as exc:\\\\n            # The parent has already validated record framing and continuity.\\\\n            if (collect or self.last != prev + 1\\\\n                    or str(exc) != f'kernel {self.last} {self.BOTH}'\\\\n                    or record.split(b';', 1)[1] != self.BOTH.encode() + b'\\\\\\\\n'\\\\n                    or self.pending is not None or self.totals is not None\\\\n                    or self.done != self.presented or self.draining):\\\\n                raise\\\\n            self.pending = (self.last, time.monotonic())\\\\n            print('MCS_PENDING', self.last, self.done + 1, flush=True)\\\\n            return\\\\n        msg = record.split(b';', 1)[1].split(b'\\\\\\\\n', 1)[0].decode(errors='replace')\\\\n        match = self.DONE.fullmatch(msg)\\\\n        if match:\\\\n            frame, index = map(int, match.groups())\\\\n            if (self.totals is not None or index != self.done % 4 or frame <= self.frame\\\\n                    or (not self.draining and self.done != self.presented)):\\\\n                raise RuntimeError('M0P completion sequence')\\\\n            self.frame = frame\\\\n            self.done += 1\\\\n        elif self.OFF.fullmatch(msg):\\\\n            if self.totals is not None or self.pending is not None:\\\\n                raise RuntimeError('unexpected MCSC stop')\\\\n            self.totals = tuple(map(int, self.OFF.fullmatch(msg).groups()))\\\\n\\\\n    def drain(self, *args, **kwargs):\\\\n        super().drain(*args, **kwargs)\\\\n        if self.tracking and self.pending and time.monotonic() - self.pending[1] > 1:\\\\n            raise RuntimeError('MCSC completion timeout')\\\\n\\\\n    def returned(self, request, frame):\\\\n        if (not self.tracking or self.draining or self.totals is not None\\\\n                or request != self.presented + 1 or (self.done, self.frame) != (request, frame)):\\\\n            raise RuntimeError('M0P DONE and DQ differ')\\\\n        self.presented = request\\\\n        if self.pending is not None:\\\\n            print('MCS_MATCHED', self.pending[0], request, frame, flush=True)\\\\n            self.combined += 1\\\\n            self.pending = None\\\\n\\\\n    def finish_scaler(self, result):\\\\n        if (not self.tracking or self.pending is not None or not self.frame\\\\n                or self.totals != (self.frame, self.frame - 1, self.frame, self.frame)\\\\n                or (self.done, self.frame) != (result['request'], result['frame'])\\\\n                or not 0 <= self.done - self.presented <= (3 if self.draining else 0)):\\\\n            raise RuntimeError('incomplete MCSC stream')\\\\n        self.tracking = False\\\\n        return self.combined\\\\n\\\".encode()\\ncode=once(code,b\\\"   if getattr(self,'armed',False):\\\",b\\\"   if getattr(self,'bridge',None) and not getattr(self,'armed',False):self.bridge.append(record)\\\\n   if getattr(self,'armed',False):\\\")\\ncode=once(code,b\\\" mon.attach()\\\\n need(mon.last>=2020,'short_kmsg')\\\",br\\\"\\\"\\\" def split(raw,n,end):\\n  a=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',raw)[1:]\\n  need(b''.join(a)==raw and len(a)==end+1-n,'rows')\\n  for i,q in enumerate(a,n):need(int(q.split(b',',2)[1])==i and q.endswith(b'\\\\n'),'continuity')\\n  return a\\n def join(pre,history):\\n  need(sha(pre)=='97e0f0d585982c3a53e839be68ff7ff6953fd24393730eb382caf43933b657e5','startup')\\n  need(sha(history)=='8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98','history')\\n  a,b=split(pre,0,2020),split(history,1325,3314)\\n  need(a[1325:]==b[:696],'overlap')\\n  rows=a[:1325]+b\\n  need(sha(b''.join(rows[2439:2725]))=='ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be','one')\\n  need(sha(b''.join(rows[2769:3300]))=='1e04c7e9f401e3bfa97e34392b2900a09adb5a427bf7e10eac85013b32032a13','multiple')\\n  return rows\\n hist=P('/run/e850-isp-archive-33')\\n integrity(hist,'8fe76e22e2228ea8977d58275ae1a4939ded2245f7cec9de963c974f21a1bc98')\\n rows=join(P('/run/e850-platform-startup.kmsg').read_bytes(),hist.read_bytes())\\n need(sha(b''.join(rows))=='658b603b472e008b93884ac8094eb791f3d3d96f688c8cc642f592886da0eaed','verified_history')\\n def add(rows,b):\\n  need(sha(b)=='1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5','archive 34')\\n  c=split(b,1774,3737)\\n  need(rows[1774:]==c[:1541],'overlap 34')\\n  rows=rows[:1774]+c\\n  need(sha(b''.join(rows[3333:3728]))=='63a3701e0d7862008c89fdb3f7c5dc7370c092738ac07fadde5a55cdd59a8f25','stream 34')\\n  return rows\\n prev=P('/run/e850-isp-archive-34')\\n integrity(prev,'1eea94ec632a64684d2ad8bde44a930a83273ff0ec40551973703c4e7f749fa5')\\n rows=add(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='8884077d9b248e07d1c24230bbc29dd902df146cb98bfe001754beac8d93b5d6','previous log')\\n def add35(rows,b):\\n  need(sha(b)=='e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286','archive 35')\\n  c=split(b,2118,4070)\\n  need(rows[2118:]==c[:1620],'overlap 35')\\n  rows=rows[:2118]+c\\n  need(sha(b''.join(rows[3783:4065]))=='ce63fb19e225be376d71e6756d5d6c4be75d2068794656ee1441244653e628a5','stream 35')\\n  return rows\\n prev=P('/run/e850-isp-archive-35')\\n integrity(prev,'e14cbcc3d3f80f3b8beeef8029879d6c4d7db49edca1b9adf25e862a533f9286')\\n rows=add35(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b23210cf5903365f8a6ecb797668234cbd16662b72c0e5c6845e3528e7cbf414','prefix_35')\\n def add36(rows,b):\\n  need(sha(b)=='a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c','archive 36')\\n  c=split(b,2420,4401)\\n  need(rows[2420:]==c[:1651],'overlap 36')\\n  rows=rows[:2420]+c\\n  need(sha(b''.join(rows[4091:4400]))=='02db5f2a61b5c04e0aaa8823a0e25a5c60f6d4bd1d692907ce96d904071f4c35','stream 36')\\n  return rows\\n prev=P('/run/e850-isp-archive-36')\\n integrity(prev,'a382e3ccc0664100a66dea82fe678f58c521865b310aacdbc55657c66a2b587c')\\n rows=add36(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='3a96fd289d3fba35cc2022775e0aab829270881e79b9ac5026652e30e0607ee4','prefix_36')\\n def add37(rows,b):\\n  need(sha(b)=='a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84','archive 37')\\n  c=split(b,2787,4793)\\n  need(rows[2787:]==c[:1615],'overlap 37')\\n  rows=rows[:2787]+c\\n  need(sha(b''.join(rows[4429:4789]))=='b6b1146e0619ce8df71c21f15c9db16590c1c9dc520f38cb8792599f1f8cdd73','stream 37')\\n  return rows\\n prev=P('/run/e850-isp-archive-37')\\n integrity(prev,'a04ebd9c3a92906b012d31af62e4b685de95a79164169fbb108cef3e8fe94a84')\\n rows=add37(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='b4d53a70a3b3421fdaa12159eb3bd752b2c3d338d945d11330ff5bdda09f2063','prefix_37')\\n def add38(rows,b):\\n  need(sha(b)=='6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8','archive 38')\\n  c=split(b,3407,5461)\\n  need(rows[3407:]==c[:1387],'overlap 38')\\n  rows=rows[:3407]+c\\n  need(sha(b''.join(rows[4847:5461]))=='654f41a5b8260a89301e99e93cf758e24fc583b4c0be61e38e1b3a71cafe74a1','stream 38')\\n  return rows\\n prev=P('/run/e850-isp-archive-38')\\n integrity(prev,'6b0313ecefd13f45bd558e68df9d22ca6f5388a0bac9a13eab9f636896bc85a8')\\n rows=add38(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='66b97e124eb3028b61a11ca29f306983685ca79119f5deb6d0751a8c592f922b','prefix_38')\\n def add39(rows,b):\\n  need(sha(b)=='aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810','archive 39')\\n  c=split(b,3825,5911)\\n  need(rows[3825:]==c[:1637],'overlap 39')\\n  rows=rows[:3825]+c\\n  need(sha(b''.join(rows[5507:5911]))=='848bdef73d317c0b76ea70bd7d378ca07102afe8b8e1c307501dfedf3adbdac5','stream 39')\\n  return rows\\n prev=P('/run/e850-isp-archive-39')\\n integrity(prev,'aef84b0e054484905cd649bdaa7508787be8b7e2c87a26af7dc5fe80823a3810')\\n rows=add39(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='05b2bc416234db4654190093caef7162d4b7e27d691d6583064f5a834fdfc37c','prefix_39')\\n def add40(rows,b):\\n  need(sha(b)=='cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9','archive 40')\\n  c=split(b,4260,6378)\\n  need(rows[4260:]==c[:1652],'overlap 40')\\n  rows=rows[:4260]+c\\n  need(sha(b''.join(rows[5940:6378]))=='302788dd3bda0c7a1a824f14516551234ffab870cecb4575bde8820d7bf65f90','stream 40')\\n  return rows\\n prev=P('/run/e850-isp-archive-40')\\n integrity(prev,'cf8e02560d682595427986ebccedc326df7e785f52e4584088d1ab16141db2d9')\\n rows=add40(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='c3394f3fe78fdda87aef68e3c366820456b184057076948b87c092509a2c24ac','prefix_40')\\n def add41(rows,b):\\n  need(sha(b)=='12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f','archive 41')\\n  c=split(b,5046,7288)\\n  need(rows[5046:]==c[:1333],'overlap 41')\\n  rows=rows[:5046]+c\\n  need(sha(b''.join(rows[6413:7283]))=='0c37b68fdbfca85410b7fe8b25d44cec409786b2566a562a8ab09a389a1b5122','stream 41')\\n  return rows\\n prev=P('/run/e850-isp-archive-41')\\n integrity(prev,'12bbe014bcc68da1a23fccbee8b298369fd40dc59f4a269ae15360870648860f')\\n rows=add41(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='ff245d5a853ab6f1782f473733b8a032993cf13e9060fc9bd85bfb04b5486c8c','prefix_41')\\n def add42(rows,b):\\n  need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')\\n  c=split(b,5985,8274)\\n  need(rows[5985:]==c[:1304],'overlap 42')\\n  rows=rows[:5985]+c\\n  need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')\\n  return rows\\n prev=P('/run/e850-isp-archive-42')\\n integrity(prev,'cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4')\\n rows=add42(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='048275c3bb48f93aecd03c69271a20219db4a0672941306bf14f29a6a2fd4fd3','prefix_42')\\n def add43(rows,b):\\n  need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')\\n  c=split(b,8274,9226)\\n  need(rows[8274:]==c[:1],'overlap 43')\\n  rows=rows[:8274]+c\\n  need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')\\n  return rows\\n prev=P('/run/e850-isp-archive-43')\\n integrity(prev,'9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f')\\n rows=add43(rows,prev.read_bytes())\\n need(sha(b''.join(rows))=='e9b512220b8e1057eddfce018a42de909774eae64b7648ceddc539e11f8f4bfe','prefix_43')\\n failed=[]\\n for n,q in enumerate(rows):\\n  try:mon.inspect(q,False)\\n  except RuntimeError as e:\\n   if mon.last!=n or not str(e).startswith(('kernel '+str(n)+' ','fault_'+str(n),'kernel_'+str(n))):raise\\n   failed.append(n)\\n need(failed==[2953,2955,2956,2973,2974,2975,2976,2977,3202,3216,3220,3228,3246,3593,3596,3597,3598,3602,3603,3645,3674,3954,3993,4011,4279,4324,5329,5330,5331,5335,5336,5378,5407,5765,5766,5767,5770,5771,5772,5773,5779,5780,5781,5782,5807,5827,5828,5857,9059,9103,9123,9124,9155],'failure_record')\\n say('PRIOR_DIAGNOSTICS',len(failed))\\n mon.bridge=[rows[-1]]\\n mon.drain(False,rows)\\n need(mon.last>=9226,'short_kmsg')\\\"\\\"\\\")\\nexec(compile(code,str(spref),'exec'),_g)\\nglobals().update({k:v for k,v in _g.items() if not k.startswith('__')})\\ndef setpath(val):\\n b=val.encode('ascii')\\n need(0<len(b)<255 and b'\\\\n' not in b,'path_length')\\n fd=os.open(param,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\\n try:need(os.write(fd,b)==len(b),'path_write')\\n finally:os.close(fd)\\n need(param.read_bytes()==b+b'\\\\n','path_read')\\ndef restore():\\n if param.read_bytes()==str(fw).encode()+b'\\\\n':setpath('/lib/firmware')\\n need(param.read_bytes()==b'/lib/firmware\\\\n','restore')\\n@contextmanager\\ndef inputs():\\n need(origin(),'inputs')\\n try:\\n  setpath(str(fw))\\n  say('FIRMWARE_WINDOW')\\n  yield\\n finally:\\n  restore()\\n  say('FIRMWARE_RESTORED')\\ndef combine(meta,initial,log,ring):\\n number=lambda r:int(r.split(b',',2)[1])\\n def check(rows,first):\\n  for i,row in enumerate(rows,first):\\n   need(row.endswith(b'\\\\n') and number(row)==i and b';' in row,'journal_sequence')\\n need(meta and ring and number(meta[-1])==initial,'log_bound')\\n first=number(meta[0])\\n check(meta,first)\\n data=re.split(rb'(?m)(?=^\\\\d+,\\\\d+,\\\\d+,[^;\\\\n]+;)',log)[1:]\\n need(b''.join(data)==log,'bad_log')\\n check(data,initial+1)\\n start=number(ring[0])\\n check(ring,start)\\n end=initial+len(data)\\n need(start<=end<=number(ring[-1]),'no_live_overlap')\\n rows=meta+data\\n at=max(start,first)\\n need(rows[at-first:]==ring[at-start:end-start+1],'tail_mismatch')\\n rows.extend(ring[end-start+1:])\\n return b''.join(rows),b''.join(rows[initial-first:]),ring[end-start+1:]\\ndef tail(work,initial,mon):\\n fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK|os.O_CLOEXEC)\\n try:\\n  os.lseek(fd,0,0)\\n  ring=[]\\n  for _ in range(18000):\\n   try:ring.append(os.read(fd,65536))\\n   except BlockingIOError:break\\n   except BrokenPipeError:\\n    if ring:raise\\n  else:raise RuntimeError('tail_bound')\\n finally:os.close(fd)\\n whole,last,new=combine(mon.bridge,initial,(work/'camera.kmsg').read_bytes(),ring)\\n need(len(whole)<8388608 and whole.endswith(last),'size')\\n with (work/'tail.kmsg').open('xb') as f:need(f.write(last)==len(last),'short_tail')\\n with P('/run/e850-isp-archive-44').open('xb') as f:need(f.write(whole)==len(whole),'short_archive')\\n mon.armed=False\\n mon.bridge=None\\n for row in new:mon.inspect(row,False)\\ndef trace_session(co,work):\\n original=co._bind_preview\\n @contextmanager\\n def traced(*args,**kw):\\n  with original(*args,**kw) as triple:\\n   lib,s,t=triple\\n   try:yield triple\\n   finally:\\n    x=c.string_at(s,144)\\n    ptr=struct.unpack_from('<Q',x,0)[0] or t.value\\n    need(ptr in [t.value+i*312 for i in range(4)],'trial_pointer')\\n    y=c.string_at(ptr,312)\\n    a=struct.unpack_from('<10i',x,92)\\n    state=dict(zip('attempted configured allocated started ended sensor_attempted sensor_stop meta_active meta_stop node'.split(),a))\\n    state.update(op=struct.unpack_from('<Q',x,136)[0],queues=struct.unpack_from('<8i',x,60),returned=struct.unpack_from('<I',y,284)[0],frame=struct.unpack_from('<I',y,304)[0])\\n    with (work/'session.json').open('x') as f:json.dump(state,f,sort_keys=True)\\n    say('QUEUE',state['node'],hex(state['op']),state['allocated'],state['started'],state['ended'],state['returned'],state['frame'])\\n co._bind_preview=traced\\nrequests=960\\ndef attempt(comps,work,sink):\\n cam,ops,co,lib,color,render=comps\\n need(sha(bytes(color))=='f433a78d3de0ff8ed8c73936b09c42868089724d8e38b0aaeb1026f6d72059a2','base_controls')\\n color=co.Color.from_buffer_copy(bytes(color))\\n color.gains[0]=1.06\\n color.gains[3]=1.15\\n co._check_controls(1,color)\\n need(sha(bytes(color))=='330dba260eb778a1df3fbaf007d791efcecb09f88c2c064c094e4ccb1630caa5','gains')\\n trace_session(co,work)\\n out=work/'frame';out.mkdir(0o700)\\n with ExitStack() as stack:\\n  mon=attach(cam,stack,ops,work)\\n  initial=mon.last\\n  def guard():\\n   healthy(cam)\\n   need(not cam.STOP and mon.last>=9226,'continuity')\\n   need(cam.value(cam.PRINTK).split()==['8','4','1','7'] and cam.value('/sys/module/printk/parameters/ignore_loglevel')=='N','console_state')\\n   return True\\n  @contextmanager\\n  def prepare(check):\\n   check()\\n   with inputs(),cam.console():\\n    check()\\n    say('OPEN',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n    with co.prepare_preview(check,lib=lib,request=1,color=color,depth=4) as triple:\\n     check()\\n     say('CONFIGURED',mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n     mon.begin_scaler(cam,4)\\n     yield triple\\n  frames=[]\\n  samples={}\\n  def publish(req,seq,nv,ba):\\n   mon.returned(req,seq)\\n   if req==1:csi_state(True)\\n   need(req==len(frames)+1 and (not frames or seq>frames[-1][1]),'pair')\\n   need(len(nv)==460800 and len(ba)==307200,'bytes')\\n   frames.append([req,seq,time.monotonic_ns()])\\n   if req in (4,requests):samples[req]=(nv,ba)\\n   more=req<=3 or sink.offer(nv)\\n   mon.draining=not more\\n   return more\\n  try:\\n   review=co.guarded_preview(cam,mon,guard,prepare,color,requests,time.monotonic_ns()+32_000_000_000,publish,paired=True)\\n   say('MCS_VERIFIED',mon.finish_scaler(review))\\n   need(review['request']==len(frames)==requests and review['frame']==frames[-1][1],'review')\\n   say('MATCHED',len(frames),frames[0][1],frames[-1][1],(frames[-1][2]-frames[0][2])//1000,mon.peak)\\n  finally:\\n   try:\\n    for i in range(6):\\n     mon.drain(False);time.sleep(.05)\\n    mon.drain(False)\\n    healthy(cam)\\n    need(cam.value(cam.PRINTK).split()==['8','4','1','7'],'console_restore')\\n    restore()\\n    say('CLOSED',initial,mon.last,mon.peak,read(cam.CAM/'cur_freq'))\\n   finally:\\n    with (work/'health.json').open('x') as f:\\n     json.dump(dict(first=initial,last=mon.last,peak=mon.peak,dvfs=read(cam.CORE/'debug/en_dvfs'),cam=read(cam.CAM/'cur_freq'),power=[read(p/'power/runtime_status') for p in (cam.CIS,cam.CORE)],use=[read(p/'power/runtime_usage') for p in (cam.CIS,cam.CORE)],tainted=read('/proc/sys/kernel/tainted'),storage=read('/sys/fs/ext4/mmcblk0p24/errors_count')),f,sort_keys=True)\\n    with (work/'timing.json').open('x') as f:json.dump(frames,f)\\n    for req,(nv,ba) in samples.items():\\n     for suffix,data in [('nv12',nv),('ba81',ba)]:\\n      with (out/(str(req)+'.'+suffix)).open('xb') as f:need(f.write(data)==len(data),'save')\\n    tail(work,initial,mon)\\ndef export(work,nonce):\\n import tarfile\\n root=P('/dev/shm')/('e850-private-'+nonce)\\n root.mkdir(0o700)\\n tar=root/'capture.tar'\\n with tarfile.open(tar,'x',format=tarfile.USTAR_FORMAT) as f:\\n  for p in sorted(work.rglob('*')):\\n   if p.is_file():\\n    need(not p.is_symlink() and p.stat().st_size<=8388608 and p.stat().st_uid==0,'size')\\n    f.add(p,str(p.relative_to(work)),recursive=False)\\n n=tar.stat().st_size\\n need(n<=16777216,'archive')\\n h=sha(tar.read_bytes())\\n os.chown(tar,1000,-1)\\n os.chown(root,1000,-1)\\n say('DATA',nonce,n,h)\\ndef stage_changes():\\n current()\\n need(read(base/'requested')=='eea52e740260','first_request')\\n integrity(base/'first-observation/health.json','07936074c227d527e39c898d69b86426b45c579c8b2e986967d7c476b14a8aaa')\\n integrity(base/'first-observation/session.json','6726c72549532e33a2f4f8f613fef3ce32cddeecfcc8bafb7baa1f4518438ffb')\\n integrity(base/'first-observation/tail.kmsg','ec66cdbba3fa176b37c2f233f49912a9798b04b7e260892fdcec9f3c1fd8a4be')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/health.json','7e484cf3f91b252c0e46d650b3fcc1447669eb068da4bdbd0d48a8f50126f231')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-0de726764c22457a/pairs/session.json','a74dfc9705fb25bfdfc94cfe61639a1db08579397bd53b7d3f3de9be514fb6de')\\n need(read('/sys/bus/platform/devices/14410000.is_sensor1/power/runtime_usage')=='0','sensor_in_use')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/health.json','fbd886cfe61b812f42fe3310a732a1ee26b2e3ab35a1281635633c0a60112260')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-e6ff97d6b87aa89d/pairs/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/health.json','820dec67ff6979737bce684acdf707e16d22f1939680cf445c79011b836245e8')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/pairs/session.json','ee04924455a93f579ec418f7b906635eaac8ba60b5b79c248e4027334ffe14d1')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/health.json','33b6885b9a6a8fc93015a917a5eddbe054c695e971738fcc7aaa29948d05bce9')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irqs/session.json','5307dda0271cce26ba053c8d05561e8b757f7e3e523dc05cbb90e62e9ef5b513')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/health.json','0964dfa96679ca5802d5b9f64d5b063da8c07b63fd2dc301d6d59254be27aa8e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/irq-csi/session.json','0a361f2be37227e72158af20a013a4a932eb37125f0552a3a785cadd48150347')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/health.json','806a2e6e06efbe29b55e6a69c140c320fbaf53473d3f18d74251fb94c1c8be1d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-70ec10b1df35662b/display/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/health.json','0cf64d7b6a5709e41e5614a4d2f0f329ee030fb1637484a9e07944b496fb597d')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-ca4154f31f231d16/queue/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/health.json','261481cf78899c8c054599348d4964110283004a5f7aea124588f41ceacfdbae')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/queue/session.json','07fd281fef8d391f24f7f9d52d2acbe6f16aa2322df0f58356b6c6386b2bbf72')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/health.json','130d8768cbe2cf3b081e4c3f7c207523c180592f46198051e37121fe3f65432e')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/sync/session.json','7be2a7817911933cba36899ed308df538e4bb1d3ed7a36c40a322cac499e5cf0')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/health.json','9544ccb66567a286b07a24e0f877a8cd4237fafddc6a0656d3d030d95f7fe834')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/light/session.json','3c7b39132114a276eb30f228d9061758814df5358087b13ec169e7cc36f36363')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/health.json','2b5650cb524e035b490079cf52648b7aeb9a0a7285dc0e28def06a0ba8b440db')\\n integrity('/run/e850-nv-a243381e58a34a3a/stream-39bb57f2b9da48bb/durable/session.json','2f31dae0490babe3fa84bf2f01890665e1cddf5136628f77acd8ec7d872d6da4')\\n directory(base,0)\\n directory(candidate,0)\\n for key,pin in updates.items():checked(dest(key),pin)\\n current()\\nroutes={131:('3a1-0-0',5),133:('itp0-0-0',2),135:('mcs0-0',3)}\\ndef csi_state(active):\\n n=P('/proc/device-tree/is_sensor1@14410000')\\n need((n/'interrupt-names').read_bytes().split(b'\\\\0')[0]==b'csi' and (n/'interrupts').read_bytes()[:12]==struct.pack('>III',0,142,4),'csi_dt')\\n d=P('/sys/kernel/irq/139')\\n need(read(d/'hwirq')=='174' and read(d/'chip_name')=='GIC-0','csi_irq')\\n need(read(d/'actions')==('CSI' if active else ''),'csi_action')\\n if active:\\n  verify_irq(139,'4')\\n  say('CSI_ON_CPU4')\\ndef getirq():\\n need(read('/sys/devices/system/cpu/online')=='0-7','cpu')\\n need(cmd('systemctl','show','irqbalance','-p','ActiveState','--value')=='inactive','balance')\\n irq={}\\n for row in read('/proc/interrupts').splitlines():\\n  a=row.split()\\n  if a and a[0].endswith(':') and a[0][:-1].isdigit() and int(a[0][:-1]) in routes:\\n   i=int(a[0][:-1])\\n   need(i not in irq and len(a)>=11 and a[-1]==routes[i][0] and ',' not in row,'irq_name')\\n   need(all(x.isdecimal() for x in a[1:9]),'irq_data')\\n   irq[i]=list(map(int,a[1:9]))\\n need(irq.keys()==routes.keys(),'irqs')\\n return irq\\ndef verify_irq(i,mode):\\n p=P('/proc/irq')/str(i)\\n need(read(p/'smp_affinity_list')==mode,'irq_mask_'+str(i))\\n need(read(p/'effective_affinity_list')==('0' if mode=='0-7' else mode),'irq_effective_'+str(i))\\n need(int(read(p/'affinity_hint'),16)==0,'irq_hint')\\ndef change_irq(i,mode):\\n p=P('/proc/irq')/str(i)/'smp_affinity_list'\\n need(p.resolve(strict=True)==p and p.stat().st_uid==0,'irq_path')\\n b=(mode+'\\\\n').encode('ascii')\\n fd=os.open(p,os.O_CLOEXEC|os.O_WRONLY|os.O_NOFOLLOW)\\n try:need(os.write(fd,b)==len(b),'irq_write')\\n finally:os.close(fd)\\n verify_irq(i,mode)\\n@contextmanager\\ndef split_irq(cam):\\n healthy(cam)\\n before=getirq()\\n csi_state(False)\\n for i in [*routes,139]:verify_irq(i,'0-7')\\n changed=[]\\n try:\\n  for i,(_,cpu) in routes.items():\\n   changed.append(i)\\n   change_irq(i,str(cpu))\\n  changed.append(139)\\n  change_irq(139,'4')\\n  say('IRQ_PREPARED')\\n  try:\\n   yield\\n  finally:\\n   after=getirq()\\n   csi_state(False)\\n   verify_irq(139,'4')\\n   for i,(_,cpu) in routes.items():\\n    delta=[a-b for a,b in zip(after[i],before[i])]\\n    say('IRQ',i,*delta)\\n    verify_irq(i,str(cpu))\\n    need(all(d>=0 and (not d or j==cpu) for j,d in enumerate(delta)),'irq_moved')\\n finally:\\n  errors=[]\\n  for i in reversed(changed):\\n   try:change_irq(i,'0-7')\\n   except BaseException as e:\\n    why(e)\\n    errors.append(i)\\n  need(not errors,'irq_restore')\\n  say('IRQ_RESTORED',len(changed))\\ndef placement():\\n available=os.sched_getaffinity(0)\\n need(available==set(range(8)),'affinity')\\n chosen=set(range(6,8))\\n os.sched_setaffinity(0,chosen)\\n need(os.sched_getaffinity(0)==chosen,'affinity_read')\\n say('PROCESS_CPUS_6_7')\\nviewroot=P('/run/e850-isp')\\nguiincoming=P('/dev/shm/e850-nv-883035b2d5d94147')\\nviewfiles={\\\"e850_isp_stream.py\\\":[3864,\\\"6e59dd97f03a63475f63d8b80b3633511e5368ab1119df0ae149d614ee8373a2\\\"],\\\"e850-preview.py\\\":[16788,\\\"c8be89888719c96442557d61308143636e2bde21ab56430cf2129ed411b01015\\\"]}\\nobserver=\\\"import ctypes as c,sys,os,runpy,tkinter as tk,time,hashlib,json,re\\\\nfrom pathlib import Path as P\\\\nassert os.geteuid()==os.getegid()==1000 and not os.getgroups()\\\\nassert os.environ['DISPLAY']==':90' and re.fullmatch('[0-9a-f]{12}',sys.argv[1])\\\\ndst=P('/dev/shm')/('e850-x11-'+sys.argv[1])\\\\ndst.mkdir(0o700)\\\\nlib=c.CDLL('libX11.so.6')\\\\nptr=c.c_void_p\\\\ndef fn(name,restype,*args):\\\\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\\\\nop=fn('XOpenDisplay',ptr,c.c_char_p)\\\\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\\\\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\\\\ndispose=fn('XDestroyImage',c.c_int,ptr)\\\\nclose=fn('XCloseDisplay',c.c_int,ptr)\\\\nclass XImage(c.Structure):\\\\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\\\\ndef pixels(panel):\\\\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\\\\n d=op(None)\\\\n assert d\\\\n try:\\\\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\\\\n  assert p\\\\n  try:\\\\n   x=XImage.from_address(p)\\\\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\\\\n   b=c.string_at(x.data,x.stride*x.height)\\\\n   rgb=bytearray(640*480*3)\\\\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\\\\n   return b'P6\\\\\\\\n640 480\\\\\\\\n255\\\\\\\\n'+bytes(rgb)\\\\n  finally:dispose(p)\\\\n finally:close(d)\\\\nframes=[]\\\\nsamples={}\\\\nmissed={}\\\\noriginal=tk.Tk.update_idletasks\\\\nphoto=tk.PhotoImage.__init__\\\\ndef newphoto(self,*a,**kw):\\\\n photo(self,*a,**kw)\\\\n self.proof=kw.get('data')\\\\ndef update(window):\\\\n original(window)\\\\n assert window.title()=='OV5647 ISP'\\\\n panel,=window.winfo_children()\\\\n frames.append(time.monotonic_ns())\\\\n n=len(frames)\\\\n if n in (4,24,64):\\\\n  # Round trip on Tk's own connection before the second X connection reads.\\\\n  window.winfo_pointerxy()\\\\n  b=pixels(panel)\\\\n  samples[n]=b\\\\n  if panel.image.proof!=b:missed[n]=panel.image.proof\\\\ntk.PhotoImage.__init__=newphoto\\\\ntk.Tk.update_idletasks=update\\\\nmod=runpy.run_path(str(P(__file__).with_name('e850-preview.py')))\\\\nassert mod['isp_status']()[0][-1][1]=='Available'\\\\ntry:mod['isp']()\\\\nfinally:\\\\n for n,b in missed.items():\\\\n  with (dst/(str(n)+'.expected')).open('xb') as f:f.write(b)\\\\n print('X11_UNMATCHED',len(missed),flush=True)\\\\n for n,b in samples.items():\\\\n  with (dst/(str(n)+'.ppm')).open('xb') as f:f.write(b)\\\\n with (dst/'display.json').open('x') as f:json.dump(frames,f)\\\\n print('X11',len(frames),((frames[-1]-frames[0])//1000 if frames else 0),len(samples),len(set(samples.values())),flush=True)\\\\nif missed:raise RuntimeError('X11 frame discrepancy')\\\"\\napp=viewroot/'client-883035b2d5d94147'\\ndef stage_display():\\n current()\\n need(cmd('id','-u','e850')=='1000' and cmd('id','-g','e850')=='1000','user')\\n for p in (viewroot,app):\\n  st=p.lstat()\\n  need(p.resolve(strict=True)==p and stat.S_ISDIR(st.st_mode) and st.st_uid==0 and st.st_gid==1000 and stat.S_IMODE(st.st_mode)==0o750,'display_directory')\\n need(not os.path.lexists(viewroot/'preview.sock'),'occupied')\\n parts={**viewfiles,'e850-nv12.so':pins['e850-nv12.so'],'observe-sync.py':[len(observer.encode()),sha(observer.encode())]}\\n for k,(n,h) in parts.items():\\n  p=app/k\\n  integrity(p,h)\\n  need(p.stat().st_size==n and p.stat().st_gid==1000 and stat.S_IMODE(p.stat().st_mode)==0o640,'display_file')\\n current()\\ndef one_view(comps,work,nonce):\\n import runpy\\n tx=runpy.run_path(str(app/'e850_isp_stream.py'))\\n runtime='/run/e850-desktop-e850'\\n env=dict(HOME=runtime+'/workspace',XDG_RUNTIME_DIR=runtime,DISPLAY=':90',XAUTHORITY=runtime+'/Xauthority',LANG='C.UTF-8',PATH='/usr/bin:/bin')\\n with tx['listener'](1000) as server:\\n  proc=sp.Popen(['/usr/bin/python3','-IB',str(app/'observe-sync.py'),nonce],cwd='/',env=env,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,user=1000,group=1000,extra_groups=[],umask=0o077,close_fds=True)\\n  try:\\n   with tx['accept'](server,1000,pid=proc.pid,timeout=4) as client:\\n    with tx['Output'](client) as sink:\\n     attempt(comps,work,sink)\\n  finally:\\n   try:out,_=proc.communicate(timeout=3)\\n   except sp.TimeoutExpired:\\n    proc.terminate()\\n    out,_=proc.communicate(timeout=2)\\n   with (work/'client.txt').open('xb') as f:f.write(out[:8192])\\n   report=re.search(rb'(?m)^X11 (\\\\d{1,5}) (\\\\d{1,9}) (\\\\d) (\\\\d)$',out)\\n   if report:say('DISPLAY',*map(int,report.groups()))\\n   say('VIEWER_EXIT',proc.returncode)\\n say('SENT',sink.sent)\\n need(not proc.returncode and report and 64<=int(report[1])<=sink.sent<=requests-3 and report.groups()[2:]==(b'3',b'3'),'display_output')\\n need(int(report[1])>=64 and report[3]==b'3' and report[4]==b'3','display_proof')\\ndef execute():\\n current()\\n need(len(sys.argv)==4 and sys.argv[1]=='once' and sys.argv[2]==boot and re.fullmatch('[a-f0-9]{12}',sys.argv[3]),'permission')\\n nonce=sys.argv[3]\\n placement()\\n stage_changes()\\n work=candidate/'gated'\\n work.mkdir(0o700)\\n comps=setup()\\n stage_display()\\n cam=comps[0]\\n console=cam.value(cam.PRINTK).split()\\n need(console==['8','4','1','7'],'console')\\n need(not cam.STOP and not (candidate/'gated_requested').exists(),'already_requested')\\n with (candidate/'gated_requested').open('x') as f:f.write(nonce)\\n with split_irq(cam):\\n  capture(comps,work,cam,console,nonce)\\ndef capture(comps,work,cam,console,nonce):\\n pid=os.fork()\\n if not pid:\\n  try:\\n   one_view(comps,work,nonce)\\n  except BaseException as e:\\n   why(e)\\n   with (work/'exception.txt').open('x') as f:traceback.print_exc(file=f)\\n   os._exit(1)\\n  os._exit(0)\\n try:\\n  start=time.monotonic();stop_sent=False\\n  while True:\\n   r,status=os.waitpid(pid,os.WNOHANG)\\n   if r:break\\n   try:\\n    cam.thermal()\\n    need(not cam.STOP and time.monotonic()-start<39,'expired')\\n   except BaseException as e:\\n    if not stop_sent:\\n     say('STOP_REQUEST',type(e).__name__)\\n     os.kill(pid,signal.SIGTERM)\\n     stop_sent=True\\n   time.sleep(.05)\\n  say('CHILD',os.waitstatus_to_exitcode(status))\\n  need(not stop_sent and os.waitstatus_to_exitcode(status)==0,'child')\\n finally:\\n  try:\\n   restore()\\n   if cam.value(cam.PRINTK).split()==['5','4','1','7']:\\n    cam.PRINTK.write_text('8\\\\n')\\n   need(cam.value(cam.PRINTK).split()==console,'console')\\n   healthy(cam)\\n   say('RETURNED',cam.thermal(),read(cam.CAM/'cur_freq'))\\n  finally:\\n   export(work,nonce)\\nif __name__=='__main__':\\n try:execute()\\n except Exception as e:\\n  why(e)\\n  raise SystemExit(1)\\n else:say('COLLECTED')\"\ncompile(pr,'entry','exec')\nimport gzip,base64\nraw=pr.encode()\npacked=base64.b64encode(gzip.compress(raw,mtime=0)).decode()\nassert gzip.decompress(base64.b64decode(packed))==raw\nsrc='/run/e850-ready-'+token+'/check.py'\njob='e850-isp-ready-'+token\nextra=['umask 077; mkdir -m 700 '+str(P(src).parent)]\nextra.extend(f\"umask 077; printf %s '{packed[i:i+490]}' >> {src}.b64\" for i in range(0,len(packed),490))\nextra.append(f'umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit={job} --property=RuntimeMaxSec=50 --property=SendSIGKILL=no /usr/bin/python3 -I -B {src} once {boot} {token}')\nextra.extend(['for i in 1 2 3 4;do if ! systemctl is-active --quiet '+job+'; then break;fi;sleep 1;done' ]*12)\nextra.append(\"journalctl -b -u \"+job+\" -o cat --no-pager|grep -E '^SPARSE|^RuntimeError|^AssertionError|^ERR|^ISP_|^TMU|^GUARD'|tail -16|cut -c1-220|tr -c 'a-zA-Z0-9_./:\\\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=RC:$(systemctl show \"+job+\" -p ExecMainStatus --value);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=PM:$(cat /sys/bus/platform/devices/14430000.exynos_is/power/runtime_status);echo OBS=SPACE:$(df -k --output=avail /boot|tail -1|tr -d ' ')\")\nprint('UNIT',token)\nextra.insert(0,\"test \\\"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\\\" = 0 && test \\\"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\\\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \\\"$#\\\" = 3 || exit 33;for p in \\\"$@\\\"; do t=$(cat \\\"$p/temp\\\");test \\\"$t\\\" -ge 5000 && test \\\"$t\\\" -lt 76000 && test \\\"$t\\\" -ne 10000 && test \\\"$(cat \\\"$p/mode\\\")\\\" = enabled || exit 34;echo OBS=TMU:$(cat \\\"$p/type\\\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)\")\nlines=[];marks=[]\nfor s in extra:\n mark='WIFI_CHECK_'+token+'_'+str(len(marks))\n marks.append(mark)\n lines.append(\"( \"+guard+s+\" ); printf '\\\\n%s %s\\\\n' \"+mark+' \"$?\"')\nfor line in lines:\n assert len(line.encode())<=1000\n subprocess.run(['bash','-n','-c',line],check=True)\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nassert all(re.fullmatch(labels,s) for s in ['OBS=PIN:pin_0__gpa0-0__DAT_0x0_', 'OBS=state:b_peripheral','OBS=DONE0'])\nassert not any(re.fullmatch(labels,s) for s in ['OBS=', 'OBS=a\\nx','bad=0'])\nassert len(marks)==len(extra) and len(set(marks))==len(marks)\nprint('COUNT',len(marks),'MAX',max(map(len,lines)))\nif sys.argv[2]=='dry':sys.exit()\nlabels=r'OBS=[A-Za-z0-9_.,:+/@=-]{1,320}'\nrc,stdout,count=m['exchange'](helper,preflight,port,token,lines,marks,labels)\nres=preflight.parse(rc,stdout,count)\nres['details']=[s[4:] for s in stdout.decode('ascii','replace').splitlines() if re.fullmatch(labels,s)]\nres['rc']=rc\np=Path.home()/'.local/share/e850-evidence'/('e850-platform-obs-'+token+'.json')\nwith p.open('x') as f:json.dump(res,f,sort_keys=True,indent=2)\nprint(p.name,hashlib.sha256(p.read_bytes()).hexdigest())\nprint(rc,res['steps'],*res['details'],sep='\\n')\nif rc or res['steps']!=[(i,0) for i in range(count)]:sys.exit(1)\nPY"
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

### 16:24 KST 결과

2560a53에서 중단한 MCS0 상태를 새 판정 로직으로 보완했다. 960요청의 실제 반환과 창 대조는 실행 전이다. `tools/desktop/e850_isp_stream.py` 7810 B 59b7b39b8c98fe9e50bced7e687f1fe814eec28adbab3f78a30d658ac2350e0e의 ScalerEvents를 시험 경로에도 동일하게 사용한다. 완료 표식은 M0P에서 매 요청 하나여야 하고 번호는 증가해야 한다. 기존 C의 e850_finish_isp 및 e850_run_preview가 메타데이터, 버퍼, 플래그와 소유권을 모두 검사한 이후에만 승인한다. 동시 상태 발생 시 1초 내 반환을 요구하며 종료 중 같은 경고, 다른 장치와 다른 상태 비트는 중단한다. R216·R217과 실제 원문 재생, ARM64 ABI 5항목·모의 960개·조기 닫기·열·로그 중단 통과. 커널 시각과 사용자 시각의 절대값은 일치하지 않아 식별자 기준으로 대응한다. 제어기 1a9ce70b503e0f62b8acd4cc68d57eaa3188d4c642b354efd123ad6812bb39c6, 전송 52단계 최장 912, 외부 수신 감시 검증. 이전 실패의 193번은 소급 통과하지 않는다.

### 개인 결과 회수 44

WSL Ubuntu · SHA256 `b2ff5466ff306a372ad09d1e483a066924b53aae8dfbd7858b0d9ccb82854945`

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
token,extent,expected='127a0e6ea212',1935360,'d244834459548da236a72a7e45590463298657e2415e695add8357e8e14cbe25'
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
allowed={'client.txt','timing.json','frame/4.nv12','frame/4.ba81','frame/960.nv12','frame/960.ba81','tail.kmsg','camera.kmsg','exception.txt','session.json','health.json','frame/m0p.nv12','frame/m0p.ppm','frame/review.json','frame/.m0p.part'}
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

### 커널과 종료 기록 판독 44

WSL Ubuntu · SHA256 `51ddaa6a2447fec422b853a27a1448c1b88a1f26f0e54eb0917496f6b3bfdcd5`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import re,hashlib,json
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-zx00qgdl'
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

### 영상 쌍 집계 44

WSL Ubuntu · SHA256 `e3db3e4f48ad78acee2f9d1eb14138373f69d5c41082d71520a998eb83959eb7`

```bash
python3 -IB - <<'PY'
from pathlib import Path as P
import json,hashlib,tempfile,runpy,os,math,statistics as st
os.umask(0o077)
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-zx00qgdl'
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((d/'capture.tar').read_bytes())=='d244834459548da236a72a7e45590463298657e2415e695add8357e8e14cbe25'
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

### 상태 대조와 원문 보존 44

WSL Ubuntu · SHA256 `0d52e0f3cdbe1d89be6368a94f2f51c82ea045d4ecf686f48a79ffe8806a3092`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077;python3 -IB -c 'import hashlib,stat,pathlib as p;f=p.Path(\"/run/e850-isp-archive-44\");t=f.lstat();assert stat.S_ISREG(t.st_mode) and t.st_uid==0 and t.st_mode&63==0 and 0<t.st_size<8388608;b=f.read_bytes();import re;n=re.findall(rb\"(?m)^\\d+,(\\d+),\\d+,[^;\\n]+;\",b);assert int(n[0])==9226 and list(map(int,n))==list(range(9226,9226+len(n)));print(\"OBS=RANGE:%s:%s:%s:%s\"%(n[0].decode(),n[-1].decode(),len(b),hashlib.sha256(b).hexdigest()))'","for d in /sys/bus/platform/devices/14430000.exynos_is /sys/bus/platform/devices/14410000.is_sensor1; do echo OBS=CAM:$(basename \"$d\"):$(cat \"$d\"/power/runtime_status):$(cat \"$d\"/power/runtime_usage);done;echo OBS=TAINT:$(cat /proc/sys/kernel/tainted);echo OBS=DVFS:$(cat /sys/bus/platform/devices/14430000.exynos_is/debug/en_dvfs);echo OBS=SYS:$(systemctl is-system-running);echo OBS=MEM:$(wc -l </proc/modules);echo OBS=FW:$(cat /sys/module/firmware_class/parameters/path);echo OBS=JOBS:$(systemctl list-jobs --no-legend|wc -l)","awk '$1~/^[0-9]+:$/ && tolower($NF)~/(^csi|camif|^3a[0-9]|^itp|^mcs[0-9])/ {gsub(/:/,\"\",$1);print \"OBS=IRQ:\"$1\":\"$NF\":\"$2\",\"$3\",\"$4\",\"$5\",\"$6\",\"$7\",\"$8\",\"$9}' /proc/interrupts;echo OBS=FREQ:$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor):$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq);echo OBS=CONSOLE:$(cat /proc/sys/kernel/printk|tr -s '\\t' ,)","for i in $(awk '$NF~/^(3a[01]-|itp0-|mcs[01]-|CSI$|CAMIF)/ {gsub(/:/,\"\",$1);print $1}' /proc/interrupts);do p=/proc/irq/$i; echo OBS=MASK:$i:$(cat $p/smp_affinity_list):$(cat $p/effective_affinity_list):$(cat $p/affinity_hint);done;echo OBS=ONLINE:$(cat /sys/devices/system/cpu/online):$(cat /proc/irq/default_smp_affinity):$(systemctl show irqbalance -p ActiveState --value)","p=/proc/irq/139;echo OBS=CSI:$(cat /sys/kernel/irq/139/hwirq):$(wc -c </sys/kernel/irq/139/actions):$(cat \"$p/smp_affinity_list\"):$(cat \"$p/effective_affinity_list\"):$(cat \"$p/affinity_hint\")"]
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

### 후속 이력 회수 44

WSL Ubuntu · SHA256 `fe326c328134a1cce52c1ef8faf87e53f9391b113ce84eb64fc7c0e3b6db9888`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","umask 077; python3 -IB -c 'import os,hashlib; r=open(\"/run/e850-isp-archive-44\",\"rb\").read(); assert len(r)==188400 and hashlib.sha256(r).hexdigest()==\"7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff\";f=open(\"/dev/shm/e850-history-7f0a4a15d9a6\",\"xb\",buffering=0);assert f.write(r)==len(r);os.fchown(f.fileno(),1000,1000);f.close();print(\"OBS=PREFIX_OK\")'"]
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

r=ssh('test "$(id -u)" = 1000 && test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d && cat /dev/shm/e850-history-7f0a4a15d9a6')
assert len(r)==188400 and hashlib.sha256(r).hexdigest()=='7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff'
d=P(tempfile.mkdtemp(prefix='e850-isp-history-',dir=P.home()/'.local/share/e850-evidence'))
(d/'prefix.kmsg').write_bytes(r)
assert (d/'prefix.kmsg').read_bytes()==r
print(d.name,len(r))
PY
```

### 원문 검증 및 구간 결합 44

WSL Ubuntu · SHA256 `41658ffebe7dd1ff3beb5adc89113cf274b130950ad5cb12702cdcfea9259f81`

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
def add42(rows,b):
 need(sha(b)=='cb9e36101fc613dee117067e2cf4a05140d3852ce2c7c3055177fe5349e472c4','archive 42')
 c=split(b,5985,8274)
 need(rows[5985:]==c[:1304],'overlap 42')
 rows=rows[:5985]+c
 need(sha(b''.join(rows[7342:8269]))=='1c5adc4a4091fc8a34d00d3d9b27efbec80ccf267472fbb03a5f0e48ce224286','stream 42')
 return rows
rows=add42(rows,(d/'e850-isp-history-7wot6n00/prefix.kmsg').read_bytes())
def add43(rows,b):
 need(sha(b)=='9fe5ee9a94974fe524e382ba6ca09e7ced00a47f63c2889763d6c4ea6af7e83f','archive 43')
 c=split(b,8274,9226)
 need(rows[8274:]==c[:1],'overlap 43')
 rows=rows[:8274]+c
 need(sha(b''.join(rows[8305:9227]))=='9a119987a6179defb06d2fede2cb641cacd8311c435159ef1a50837271d036be','stream 43')
 return rows
rows=add43(rows,(d/'e850-isp-history-uf6np8t0/prefix.kmsg').read_bytes())
def add44(rows,b):
 need(sha(b)=='7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff','archive 44')
 c=split(b,9226,12255)
 need(rows[9226:]==c[:1],'overlap 44')
 rows=rows[:9226]+c
 need(sha(b''.join(rows[9284:12256]))=='cafde9cccc90ec566c678e4ef99606be1fcd49c410f80823fcc83d6590ac613e','stream 44')
 return rows
rows=add44(rows,(d/'e850-isp-history-a6za4cpz/prefix.kmsg').read_bytes())
print('rows',len(rows),sha(b''.join(rows)))
cam=runpy.run_path('tools/desktop/e850-camera.py')
plan=json.loads((d/'e850-isp-package-5asrm8e3/startup-plan.json').read_bytes())
fault=re.compile(r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|fault)|shot timeout|CINFIFO_(?:LINES_ERROR|TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|unhandled exception',re.I)
system=re.compile(plan['fault'],re.I)
benign=re.compile(plan['benign'])
for n,r in enumerate(rows):
 if n<=9226:continue
 m=r.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if (system.search(m) and not benign.search(m)) or cam['FAULT'].search(m) or fault.search(m):
  print(n,m[:67])
PY
```

### X11 원본과 기대 영상 대조 44

WSL Ubuntu · SHA256 `d28f84e3908bd339a9661b000a70f9f1767d23c454123f3fedf5ae1e26dd890f`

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
cmd='set -eu; test "$(id -u)" = 1000; test "$(head -c36 /proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = 73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d; cd /dev/shm/e850-x11-127a0e6ea212; test "$(stat -c %a.%u .)" = 700.1000; set -- display.json; for i in 4 24 64; do for ext in ppm expected; do if test -f "$i.$ext"; then set -- "$@" "$i.$ext";fi;done;done; for f in "$@"; do test -f "$f" && ! test -L "$f" && test "$(stat -c %u.%h "$f")" = 1000.1 && test "$(stat -c %s "$f")" -le 921615;done; tar --format=ustar -cf - "$@"'
s.run(['sh','-n','-c',cmd],check=True)
a=ssh(cmd)
assert 0<len(a)<6000000
root=P.home()/'.local/share/e850-evidence/e850-isp-observation-zx00qgdl'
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
capture=json.loads((root/'timing.json').read_bytes()) if (root/'timing.json').exists() else None
assert all(type(t)is int and (not i or ts[i-1]<t) for i,t in enumerate(ts))
if len(ts)>=2:
 if capture is not None:assert capture[3][2]<=ts[0]
 else:print('NO_FRAME_TIMESTAMP')
 dt=[(b-a)/1e6 for a,b in zip(ts,ts[1:])]
 print('DISPLAY',len(ts),'RATE',round(1000/statistics.mean(dt),3),'MAX_MS',round(max(dt),2),'MEDIAN_MS',round(statistics.median(dt),2))
PY
```

### X11 차이의 경계 확인 44

WSL Ubuntu · SHA256 `c9b894f409289fc7e8c74e830d6907efd3802214303491ccc88fc8cecf45d60d`

```bash
python3 -IB - <<'PY'
import statistics as s
from pathlib import Path as P
d=P.home()/'.local/share/e850-evidence/e850-isp-observation-zx00qgdl/xfce'
for p in sorted(d.glob('*.ppm')):
 a=p.read_bytes()[15:]
 e=p.with_suffix('.expected')
 if e.exists():
  b=e.read_bytes()[15:]
  diff=[i for i in range(307200) if a[i*3:i*3+3]!=b[i*3:i*3+3]]
  print(p.name,len(diff),min(i%640 for i in diff),min(i//640 for i in diff),max(i%640 for i in diff),max(i//640 for i in diff),len(set(a[3*i:3*i+3] for i in diff)),len(set(b[3*i:3*i+3] for i in diff)))
  print('mean changed',round(sum(abs(a[i*3+j]-b[i*3+j]) for i in diff for j in range(3))/(len(diff)*3),3))
 else:b=a
 for x,y,w,h in [(180,36,104,50),(280,62,74,34),(266,104,42,78)]:
  v=[3*(y0*640+x0) for y0 in range(y,y+h,2) for x0 in range(x,x+w,2)]
  w=[i for i in v if 90<=.299*b[i]+.587*b[i+1]+.114*b[i+2]<=220]
  if w:print(p.name,x,len(w),[s.median(b[i+j] for i in w) for j in range(3)])
PY
```

### 960개 DONE·DQ 교차 검사와 처리 시간 분포

WSL Ubuntu · SHA256 `040cd5cd738caa2f697af559459ebcb5b5bfb45843f149c2651e32ecb90e2f72`

```bash
python3 -IB - <<'PY'
import re,json,statistics as s
from pathlib import Path as P
for folder in ["e850-isp-observation-zx00qgdl"]:
 d=P.home()/'.local/share/e850-evidence'/folder
 log=(d/'camera.kmsg').read_bytes()
 ts=json.loads((d/'timing.json').read_bytes())
 x=re.findall(rb'(?m)^\d+,\d+,(\d+),-;\[@\]\[0\]\[M0P\]\[F(\d+)\] DONE\((\d+)\)$',log)
 print(len(x),len(ts))
 diff=[t/1000-int(q) for (q,j,k),(n,f,t) in zip(x,ts) if int(j)==f and int(k)==(n-1)%4]
 assert len(ts)==len(x)==len(diff)==960
 gaps=[(w[2]-v[2])/1e6 for v,w in zip(ts,ts[1:])]
 print('full',len(diff),'first_last',ts[0][1],ts[-1][1],'median',round(s.median(gaps),3),'max',round(max(gaps),3),'p99',round(s.quantiles(gaps,n=100)[98],3))
 print('cam',round(959e9/(ts[-1][2]-ts[0][2]),3),'ui',round(527e6/19082863,3))
PY
```

### 960번의 밝은 영역 비교

WSL Ubuntu · SHA256 `bf63cffe33f3779e355e0f39b0244d0638c0ef03928984a0acecf210bc2a8e93`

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
for folder,k in [('e850-isp-observation-zx00qgdl','960')]:
 p=d/folder/'frame'
 y=(p/(k+'.nv12')).read_bytes()
 raw=(p/(k+'.ba81')).read_bytes()
 print(folder,k)
 for l,t,r,b in [(180,36,284,86),(112,72,176,110),(280,62,354,96),(76,136,162,160),(266,104,308,182),(240,114,292,198)]:
  indices=[640*j+i for j in range(t,b,2) for i in range(l,r,2) if 90<=y[640*j+i]<=220]
  if len(indices)<10:continue
  v=[s.median(raw[j+i] for i in indices) for j in (0,1,640,641)]
  a=[s.median(y[(i//1280)*640+i%640+307200+j] for i in indices) for j in (0,1)]
  rgb=(P('/tmp/e850-isp-view-fmmoqf82')/(k+'.ppm')).read_bytes()[15:]
  med=[s.median(rgb[3*i+j] for i in indices) for j in range(3)]
  print(l,t,len(indices),v,a,med)
PY
```

### 전용 임시 서비스와 Xfce 상태 확인

WSL Ubuntu · SHA256 `e1ea4f95e496c7382e9ba4c0fc7faa9c36bc6460a1b9e9d62e2d31e359bf579f`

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
cmd="import ctypes as c,os,subprocess as sp,hashlib\nfrom pathlib import Path as P\nassert os.getuid()==os.getgid()==1000\nassert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode()).hexdigest()=='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nunit='e850-isp-ready-127a0e6ea212.service'\nfailed=[l.split()[0] for l in sp.check_output(['systemctl','--failed','--no-legend','--plain','--no-pager'],text=True).splitlines() if l.strip()]\nprint('FAILED',len(failed),failed==[unit])\nif unit in failed:\n a=sp.check_output(['systemctl','show',unit,'-p','Result','-p','ExecMainStatus','-p','ActiveState','-p','SubState','-p','NRestarts'],text=True)\n print(a.strip())\nfor n in ['e850-platform','e850-wifi','e850-access','e850-xfce@e850','e850-poweroff.socket']:\n print(n,sp.run(['systemctl','is-active','--quiet',n]).returncode)\nos.environ.update(DISPLAY=':90',XAUTHORITY='/run/e850-desktop-e850/Xauthority')\nlib=c.CDLL('libX11.so.6')\nptr=c.c_void_p\ndef fn(name,restype,*args):\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\nop=fn('XOpenDisplay',ptr,c.c_char_p)\nclose=fn('XCloseDisplay',c.c_int,ptr)\nroot=fn('XDefaultRootWindow',c.c_ulong,ptr)\nget=fn('XQueryTree',c.c_int,ptr,c.c_ulong,ptr,ptr,ptr,ptr)\ngeom=fn('XGetGeometry',c.c_int,ptr,c.c_ulong,ptr,ptr,ptr,ptr,ptr,ptr,ptr)\nprops=fn('XGetWindowAttributes',c.c_int,ptr,c.c_ulong,ptr)\nfree=fn('XFree',c.c_int,ptr)\nd=op(None)\nassert d\nrv=c.c_ulong()\nchildren=c.POINTER(c.c_ulong)()\nn=c.c_uint()\nassert get(d,root(d),c.byref(rv),c.byref(rv),c.byref(children),c.byref(n)) and n.value<4096\nu=c.c_int\nclass Attr(c.Structure):\n _fields_=[('base',u*6),('visual',ptr),('root',c.c_ulong),('rest',u*4),('bitplanes',c.c_ulong),('pixel',c.c_ulong),('save',u),('map',c.c_ulong),('installed',u),('state',u),('tail',c.c_byte*256)]\nfor i in range(n.value):\n a=Attr()\n if props(d,children[i],c.byref(a)) and a.state==2:\n  x,y,w,h=a.base[:4]\n  if (w,h)==(800,600) or (y<=82 and y+h>=80) or (x<=500 and y<100):print('TOP',i,x,y,w,h)\nfree(children)\nclose(d)"
compile(cmd,'Xstate','exec')
print(ssh('/usr/bin/python3 -IB -',cmd.encode()).decode('ascii'))
PY
```

### 16:27 KST 결과

001f22a에서 960/960쌍 49.984쌍/s와 정상 종료 통과. Xfce 528회 갱신, X11 윗변 같은 309픽셀 불일치로 표시 대조 실패. 다음은 카메라 없이 X11 가림 분리, 실제 서비스·아이콘 구현이다. 19.186007초 F1~1200 전수 M0P DONE·슬롯·반환 일치, 중앙 18.509 ms, p99 36.369, 최대 43.465. 동시 비트 재발 0건으로 실물 동시 상태 판정은 미입증이다. 957개 전송, 19.082863초 528회 갱신(27.616회/s). 3AA·CSI 1202, MCS·ISP 1200 FS=FE, IRQ 원복, 센서와 코어 suspended/0, 최고 72°C, 반환 58°C, 전원 보호 유지. seq 0~12255 연속으로 커널 링 용량을 넘어도 남았다. 960번 BGGR 189/186/185/188, RGB 208/207/209, UV 129/128 (1194 지점). 4700 K 행렬 R/B 1.06/1.15를 이 조명의 후보로 유지한다. 실제 창 표본 모두 x186~288 y0~2만 단색으로 다르며 나머지 픽셀은 일치한다. R216 의도대로 시험 단위 e850-isp-ready-127a0e6ea212.service만 실패 상태(1, 재시도 0), wifi·access·플랫폼·Xfce·종료 소켓 active. 이 일회성 실패 기록만 보존 후 정리한다. e850-platform-obs-127a0e6ea212.json cec7a06b28629c6fc7b509e1a0f2e665820699d4df5b3896dd8815808840892d, e850-isp-ftdi-dp83yycg.log 23303 d7a792d5f1115c2ec348d2f1490687208012645c230198b7a07f63441746d645, e850-isp-observation-zx00qgdl/capture.tar 1935360 d244834459548da236a72a7e45590463298657e2415e695add8357e8e14cbe25, e850-platform-obs-41a6ab34e5a0.json eba9f3a2036936a38527df286620444fe243e3eb3f1c80bc6e503ae157722f89, e850-platform-obs-423cc670c06a.json 6d7186fe5fa896744110aa491641630da2ba515d602e7904414b7730dfabc30d, e850-isp-history-a6za4cpz/prefix.kmsg 9226 12255 188400 7f0a4a15d9a62e168a9d790a59331e3076d12d14e143b3a66560a22680b631ff, 결합 SHA256 fb819176d552fe35fee795021d51197755035fbf27dc0e8e6ce82ae57e4e7aee. Xfce 개인 증거 display.json 7920 c379af440d6d09b05af3c3b273a346dd17ad6c4e0843ca00f91be027b5beba3f, 4.ppm 921615 2fac724d05586d54317ac2da753f4bb3e767594ef9c81b6497b3b1e0fd81d995, 4.expected 921615 47efd0e01ef98baa7d35fd1027f7aa3bc187a79519af57698ba053e7bf3643c7, 24.ppm 921615 f1f369f5f9966ccf5743cd93f9cc0bb30b27237924efaa22fcc4ae5ad9cc6f36, 24.expected 921615 3515667ad116b772832d43b62d06092073ebbaec28139790e2b5a5bc54187681, 64.ppm 921615 1d22754d5abe4ad5ef44315c0a68047b8a310166995296657af7144802d37fbd, 64.expected 921615 43fe84d72070050f467fab4ed58f93cb14d0a6adeec3c54c2f949a30ad329cb6, DISPLAY 528 RATE 27.616 MAX_MS 81.77 MEDIAN_MS 36.11.

### 보존 완료한 실험 단위의 실패 상태만 정리

WSL Ubuntu · SHA256 `830060cbf0ffabef4c4fbc21703836fab89dcaab69eaf60bf213ba508d4dcced`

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
extra=["test \"$(cat /sys/fs/ext4/mmcblk0p24/errors_count)\" = 0 && test \"$(cat /sys/kernel/debug/exynos-thermal/emul_call)\" = 0 || exit 32;set -- /sys/class/thermal/thermal_zone[0-9]*;test \"$#\" = 3 || exit 33;for p in \"$@\"; do t=$(cat \"$p/temp\");test \"$t\" -ge 5000 && test \"$t\" -lt 76000 && test \"$t\" -ne 10000 && test \"$(cat \"$p/mode\")\" = enabled || exit 34;echo OBS=TMU:$(cat \"$p/type\"):$t;done;echo OBS=ROOT:$(id -u):$(cat /sys/class/udc/13600000.dwc3/state)","u=e850-isp-ready-127a0e6ea212.service;test \"$(systemctl list-units --failed --plain --no-legend --no-pager|awk '{print $1}')\" = \"$u\" && test \"$(systemctl show \"$u\" -p Result --value)\" = exit-code && test \"$(systemctl show \"$u\" -p ExecMainStatus --value)\" = 1 && test \"$(systemctl show \"$u\" -p NRestarts --value)\" = 0 && systemctl reset-failed \"$u\" && test \"$(systemctl is-system-running)\" = running && echo OBS=RESET_FAILED_ONLY:running"]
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

### 카메라 없는 X11 패턴과 가림 위치

WSL Ubuntu · SHA256 `c23ec951e19fc44d667ef8e7a5510d6a07f9da9588c9bcb9db8e8a7efd699c4f`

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
cmd="import ctypes as c,os,subprocess as sp,hashlib\nfrom pathlib import Path as P\nassert os.getuid()==os.getgid()==1000\nassert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode()).hexdigest()=='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nos.environ.update(DISPLAY=':90',XAUTHORITY='/run/e850-desktop-e850/Xauthority')\nimport tkinter as tk,time,sys\nassert all(sp.run(['systemctl','is-active','--quiet',v]).returncode==0 for v in ('e850-xfce@e850','e850-wifi','e850-platform'))\nlib=c.CDLL('libX11.so.6')\nptr=c.c_void_p\ndef fn(name,restype,*args):\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\nop=fn('XOpenDisplay',ptr,c.c_char_p)\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\ndispose=fn('XDestroyImage',c.c_int,ptr)\nclose=fn('XCloseDisplay',c.c_int,ptr)\nclass XImage(c.Structure):\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\ndef pixels(panel):\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\n d=op(None)\n assert d\n try:\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\n  assert p\n  try:\n   x=XImage.from_address(p)\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\n   b=c.string_at(x.data,x.stride*x.height)\n   rgb=bytearray(640*480*3)\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\n   return b'P6\\n640 480\\n255\\n'+bytes(rgb)\n  finally:dispose(p)\n finally:close(d)\nroot=fn('XDefaultRootWindow',c.c_ulong,ptr)\nget=fn('XQueryTree',c.c_int,ptr,c.c_ulong,ptr,ptr,ptr,ptr)\ngeom=fn('XGetGeometry',c.c_int,ptr,c.c_ulong,ptr,ptr,ptr,ptr,ptr,ptr,ptr)\nprops=fn('XGetWindowAttributes',c.c_int,ptr,c.c_ulong,ptr)\nfree=fn('XFree',c.c_int,ptr)\nu=c.c_int\nclass Attr(c.Structure):\n _fields_=[('base',u*6),('visual',ptr),('root',c.c_ulong),('rest',u*4),('bitplanes',c.c_ulong),('pixel',c.c_ulong),('save',u),('map',c.c_ulong),('installed',u),('state',u),('tail',c.c_byte*256)]\n\ntranslate=fn('XTranslateCoordinates',c.c_int,ptr,c.c_ulong,c.c_ulong,c.c_int,c.c_int,ptr,ptr,ptr)\ndef which(d,x,y):\n z=c.c_ulong();a=c.c_int();b=c.c_int()\n assert translate(d,root(d),root(d),x,y,c.byref(a),c.byref(b),c.byref(z))\n assert z.value\n r=Attr()\n assert props(d,z.value,c.byref(r))\n return z.value,tuple(r.base[:4])\ndef draw():\n w=tk.Tk();w.title('OV5647 ISP')\n w.resizable(False,False)\n assert (w.winfo_screenwidth(),w.winfo_screenheight())==(800,600)\n w.geometry('640x480+80+60')\n p=tk.Label(w,borderwidth=0,highlightthickness=0)\n p.pack()\n ppm=b'P6\\n640 480\\n255\\n'+b''.join(bytes((24+i//4,64,120+y//6)) for y in range(480) for i in range(640))\n data=tk.PhotoImage(data=ppm,format='PPM')\n p.configure(image=data);p.image=data;w.update()\n d=op(None)\n assert d\n try:\n  base=time.monotonic()\n  for tick in (.22,.86,1.7,2.3):\n   while time.monotonic()-base<tick:w.update();time.sleep(.009)\n   left,top=p.winfo_rootx(),p.winfo_rooty()\n   w.winfo_pointerxy()\n   assert left>=0 and top>=0 and left+640<=800 and top+480<=600\n   center,_=which(d,left+320,top+240)\n   corner,rect=which(d,left+230,top+1)\n   a=pixels(p)[15:];b=ppm[15:]\n   diff=[i for i in range(307200) if a[i*3:i*3+3]!=b[i*3:i*3+3]]\n   print('AREA',tick,left,top,len(diff),center!=corner,rect)\n   if diff:\n    print('BBOX',min(i%640 for i in diff),min(i//640 for i in diff),max(i%640 for i in diff),max(i//640 for i in diff))\n   if tick==1.7 and diff:w.geometry('640x480+80+80')\n finally:\n  close(d);w.destroy()\ndraw()"
compile(cmd,'GUI','exec')
print(ssh('/usr/bin/python3 -IB -',cmd.encode()).decode('ascii'))
PY
```

### 실제 ISP 표시 함수에 합성 스트림 연결

WSL Ubuntu · SHA256 `94b10d97130a45cc7c44a7b6f4d2078c16b2e36f7b47b692db9d881c2d7c6971`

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
source=P('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(source).hexdigest()=='7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8'
compile(source,'preview','exec')
cmd="import ctypes as c,os,subprocess as sp,hashlib\nfrom pathlib import Path as P\nassert os.getuid()==os.getgid()==1000\nassert hashlib.sha256(P('/proc/sys/kernel/random/boot_id').read_text().strip().encode()).hexdigest()=='73786bdf1a0a4743a9b5a8adc8881256f3c23d5f70ca4a56f62156407eda262d'\nos.environ.update(DISPLAY=':90',XAUTHORITY='/run/e850-desktop-e850/Xauthority')\nimport tkinter as tk,time,sys\nassert all(sp.run(['systemctl','is-active','--quiet',v]).returncode==0 for v in ('e850-xfce@e850','e850-wifi','e850-platform'))\nlib=c.CDLL('libX11.so.6')\nptr=c.c_void_p\ndef fn(name,restype,*args):\n f=getattr(lib,name);f.restype=restype;f.argtypes=list(args);return f\nop=fn('XOpenDisplay',ptr,c.c_char_p)\ngrab=fn('XGetImage',ptr,ptr,c.c_ulong,c.c_int,c.c_int,c.c_uint,c.c_uint,c.c_ulong,c.c_int)\npixel=fn('XGetPixel',c.c_ulong,ptr,c.c_int,c.c_int)\ndispose=fn('XDestroyImage',c.c_int,ptr)\nclose=fn('XCloseDisplay',c.c_int,ptr)\nclass XImage(c.Structure):\n _fields_=[(k,c.c_int) for k in ('width','height','offset','format')]+[('data',ptr)]+[(k,c.c_int) for k in ('order','unit','bitorder','pad','depth','stride','bpp')]+[(k,c.c_ulong) for k in ('r','g','b')]\ndef pixels(panel):\n assert panel.winfo_viewable() and panel.winfo_width()==640 and panel.winfo_height()==480 and panel.winfo_depth()==24\n d=op(None)\n assert d\n try:\n  p=grab(d,panel.winfo_id(),0,0,640,480,0xffffff,2)\n  assert p\n  try:\n   x=XImage.from_address(p)\n   assert (x.width,x.height,x.offset,x.format,x.order,x.depth,x.stride,x.bpp,x.r,x.g,x.b)==(640,480,0,2,0,24,2560,32,0xff0000,0xff00,0xff)\n   b=c.string_at(x.data,x.stride*x.height)\n   rgb=bytearray(640*480*3)\n   rgb[0::3],rgb[1::3],rgb[2::3]=b[2::4],b[1::4],b[0::4]\n   return b'P6\\n640 480\\n255\\n'+bytes(rgb)\n  finally:dispose(p)\n finally:close(d)\nroot=fn('XDefaultRootWindow',c.c_ulong,ptr)\nget=fn('XQueryTree',c.c_int,ptr,c.c_ulong,ptr,ptr,ptr,ptr)\ngeom=fn('XGetGeometry',c.c_int,ptr,c.c_ulong,ptr,ptr,ptr,ptr,ptr,ptr,ptr)\nprops=fn('XGetWindowAttributes',c.c_int,ptr,c.c_ulong,ptr)\nfree=fn('XFree',c.c_int,ptr)\nu=c.c_int\nclass Attr(c.Structure):\n _fields_=[('base',u*6),('visual',ptr),('root',c.c_ulong),('rest',u*4),('bitplanes',c.c_ulong),('pixel',c.c_ulong),('save',u),('map',c.c_ulong),('installed',u),('state',u),('tail',c.c_byte*256)]\n\ntranslate=fn('XTranslateCoordinates',c.c_int,ptr,c.c_ulong,c.c_ulong,c.c_int,c.c_int,ptr,ptr,ptr)\ndef which(d,x,y):\n z=c.c_ulong();a=c.c_int();b=c.c_int()\n assert translate(d,root(d),root(d),x,y,c.byref(a),c.byref(b),c.byref(z))\n assert z.value\n r=Attr()\n assert props(d,z.value,c.byref(r))\n return z.value,tuple(r.base[:4])\nimport threading,socket\nfrom pathlib import Path as P\npreview={}\nexec(compile(@SOURCE@,'e850-preview.py','exec'),preview)\na,b=socket.socketpair()\nassert preview['SIZE']==460800\nexpected=b'P6\\n640 480\\n255\\n'+b'\\x21\\x56\\xb2'*307200\ndef send():\n try:\n  for i in range(42):\n   b.sendall(bytes([i])*preview['SIZE'])\n   time.sleep(.085)\n finally:b.close()\norig=tk.Tk.update_idletasks\nstats=[]\ndef update(w):\n orig(w)\n p,=w.winfo_children()\n if not getattr(p,'image',None):return\n left,top=p.winfo_rootx(),p.winfo_rooty()\n w.winfo_pointerxy()\n if len(stats)>0:\n  d=op(None)\n  try:\n   mid,_=which(d,left+320,top+240)\n   _,rect=which(d,left+230,81)\n   assert 0<=left<=160 and 83<=top<=120\n   assert pixels(p)==expected\n   stats.append((left,top,rect))\n  finally:close(d)\n else:stats.append(None)\ntk.Tk.update_idletasks=update\nt=threading.Thread(target=send,daemon=True);t.start()\ntry:\n n=preview['view'](a.fileno(),lambda raw:expected,'OV5647 ISP',live=True)\nfinally:a.close()\nt.join(1)\nassert not t.is_alive() and n==len(stats) and n>24\nprint('FULL_VISIBLE',n-1,sorted(set(stats[1:]))[:8])".replace('@SOURCE@',repr(source))
compile(cmd,'UI','exec')
print(ssh('/usr/bin/python3 -IB -',cmd.encode()).decode('ascii'))
PY
```

### 16:30 KST 결과

f4b300f의 화면 불일치는 Xfce 103×45 창이 영상 윗변 3행을 가린 현상으로 재현했다. ISP 창을 10픽셀 내린 후보를 실물 Xfce에서 센서 없이 검증한다. 임시 단위 하나만 Result=exit-code, 상태 1 및 NRestarts=0임을 확인했다. 다른 실패가 없을 때 그 단위에만 reset-failed를 적용했고 시스템은 running이다. 재시작이나 로그 삭제 없음. e850-platform-obs-163afea07c30.json 3d372d0fb25eb15cd4be82a12cf769485ec05b8810e3f497ae9465b73f9fc69a. 같은 GUI의 패턴 창 원점 (81,80)에서 0.22·0.86·1.7초에는 차이가 없다. 2.3초에는 (274,38) 크기 103×45인 별도 최상위 창과 겹쳤고 x193~295 y0~2에 차이가 309픽셀 생겼다. 800×600의 ISP live만 y=70으로 바꾸고 RAW는 보존한다. e850-preview.py 17038 B 7b0ac625ad74b247eb74f99c32348362e7ef8c4f3e97d31abdfc8e40043883d8. 사진·카메라·USB 없이 합성 프레임을 전송하는 진입부와 실제 표시 소스 결합을 WSL에서 컴파일했다.

### 16:31 KST 결과

b6b7bce 표시 함수를 실제 Xfce에서 합성 입력으로 시험했다. 가림 창이 남아도 41표본이 모두 일치했다. 다음은 RAW·ISP 두 아이콘의 센서 배타 사용과 장시간 발열을 관리할 상시 프로그램이다. 일반 계정의 :90에서 실제 view()에 메모리 입력을 공급했다. 원점 (81,90), 640×480 전체 41회 일치. (267,38) 103×45 팝업과 응용 창 (80,70) 642×501 관측. 표시 함수만 검증했으며 별도 부팅의 실제 센서와 연결은 아직 적용 전이다. #44의 ISP 960쌍 및 기본 부팅의 RAW 통과를 보존한다.

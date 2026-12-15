# 2026-12-15 실험 코드 보존본

기준 저장소 `e907523`. WSL Ubuntu에서 수행한 두 작업의 Python 표준입력 본문이다. 현재 실행 중인 보드에 재적용하지 않는다. 설치 파일과 부팅 서비스에서 제외한다. 로컬 경로는 과거 입력을 구별하는 데만 쓴다.

## I²C 자식 노드 정리

WSL Ubuntu, 저장소 루트, Python 3 격리 모드(`python3 -I -`, 최적화 끔), DTC 1.7.0. 이전 비활성 포트 후보를 읽어 임시 디렉터리의 복사본만 변경했다. 두 출력의 크기와 해시 및 2차 적용 거부 결과는 [실험 로그](../EXPERIMENT_LOG.md)에 기록했다. 최종 DTS 통합 시 같은 구조 변경을 소스에 반영하고 기존 phandle 참조를 유지한다.

```python
import hashlib, runpy, subprocess, tempfile
from pathlib import Path
src=Path('tools/boot-stabilization/e850-residual-stabilization.py')
assert hashlib.sha256(src.read_bytes()).hexdigest()=='f9ee03b653f3d2856dd7ff5e8d3fd90d0d2f6c4f9d36edfc9b2adfc5d5593353'
parse=runpy.run_path(str(src))['parse_fdt']
bus='/acpm_mfd_bus@11A50000'
old=bus+'/but_zones'
codec=bus+'/aud3004x@07'
new=codec+'/but_zones'
def move(raw,target):
    h,mem,tree,_=parse(raw)
    props=tree[old]
    assert set(props)=={'phandle','#list-but-cells'} and props['#list-but-cells']==bytes.fromhex('00000003')
    ref=props['phandle']
    assert len(ref)==4 and len(tree[codec]['but-zones-list'])==64 and new not in tree
    assert all(tree[codec]['but-zones-list'][i:i+4]==ref for i in range(0,64,16))
    assert [(n,k) for n,t in tree.items() for k,v in t.items() if old.encode() in v]==[('/__symbols__','but_zones')]
    assert tree['/__symbols__']['but_zones']==old.encode()+b'\0'
    with target.open('xb') as f:f.write(raw)
    def put(*args):subprocess.run(['fdtput',*args],check=True)
    put('-r',target,old)
    put('-c',target,new)
    for k,b in props.items():
        put('-t','x',target,new,k,b.hex())
    put('-t','s',target,'/__symbols__','but_zones',new)
    tree[new]=tree.pop(old)
    tree['/__symbols__']['but_zones']=new.encode()+b'\0'
    out=target.read_bytes()
    h2,mem2,after,_=parse(out)
    assert tree==after and mem==mem2 and h[5:8]==h2[5:8]
    assert subprocess.check_output(['fdtget',target,'/__symbols__','but_zones']).decode().strip()==new
    return out
def build(inputs,output):
    for path,sha in inputs:
        raw=path.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==sha
        dst=output/(path.stem+'-metadata.dtb')
        out=move(raw,dst)
        print(dst.name,len(out),hashlib.sha256(out).hexdigest())
        try:move(out,output/'invalid.dtb')
        except (KeyError,AssertionError):pass
        else:raise RuntimeError('incorrect second application')
        assert not (output/'invalid.dtb').exists()
base=Path('/mnt/c/Users/Public/e850-residual-stabilization-20261212-142926-yse98dlr')
output=Path(tempfile.mkdtemp(prefix='e850-i2c-dt-'))
print(output)
build([(base/'ov5647-inactive-ports-candidate.dtb','d4f762d8494c1f65bce0f64903f3768622eddfcba08662fa7848ff731adf655c'),(base/'dvs-inactive-ports-candidate.dtb','8e0037da7d32b8a08acd5c73551e3113921819e2fea5d19041a4bdee6b8023ac')], output)
```

## 원격 입력 확인

WSL Ubuntu에서 기존 Windows 전용 뷰어와 보드의 사용자 세션에 대해 수행한 일회성 시험이다. 첫 번째 인수는 구문 검사 시 `dry`, 당시 실제 실행 시 `live`였다. 실제 실행은 마우스 이벤트를 보낸다. 보드 입력 이벤트와 Windows 화면 확인 결과 및 이미지 해시는 [실험 로그](../EXPERIMENT_LOG.md)의 15시 10분 기록을 참조한다.

```python
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
tk="""import tkinter as t
w=t.Tk()
w.overrideredirect(True)
w.geometry('320x100+240+250')
w.attributes('-topmost',True)
def yes(e):
 b.config(bg='#157d55',text='E850-96   /   Remote input OK')
 w.update()
 print('E850_CLICK_OK',flush=True)
 w.after(2300,w.destroy)
b=t.Label(w,text='E850-96   /   Input check',fg='white',bg='#164b88',font=('DejaVu Sans',14))
b.pack(fill='both',expand=True)
b.bind('<Button-1>',yes)
w.after(12000,w.destroy)
w.after(600,lambda:print('E850_MAPPED',flush=True))
w.mainloop()
"""
compile(tk,'click','exec')
cmd='cd /run/e850-desktop-$(id -un) && DISPLAY=:90 XAUTHORITY=$PWD/Xauthority HOME=$PWD timeout 17 python3 -I -c \x27import base64;exec(base64.b64decode("'+base64.b64encode(tk.encode()).decode()+'"))\x27'
ps=r"""
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$v=@(Get-Process vncviewer|Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if($v.Count -ne 1 -or !$v[0].MainWindowHandle){throw "dedicated viewer not found"}
$h=$v[0].MainWindowHandle
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class E850Test {
[DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hwnd,out System.Drawing.Rectangle r);
[DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd,IntPtr dc,int opt);
[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr hwnd,int msg, int keys,int pos);
}
"@ -ReferencedAssemblies System.Drawing
$size=New-Object System.Drawing.Rectangle
if(![E850Test]::GetClientRect($h,[ref]$size) -or $size.Width -ne 800 -or $size.Height -ne 600){throw "client area"}
function Read-E850Image {
 $b=New-Object System.Drawing.Bitmap(800,600)
 $g=[System.Drawing.Graphics]::FromImage($b); $dc=$g.GetHdc()
 try{$ok=[E850Test]::PrintWindow($h,$dc,3)}finally{$g.ReleaseHdc($dc);$g.Dispose()}
 if(!$ok){throw "capture"}; return $b
}
$b=Read-E850Image
foreach($x in 266,534){foreach($y in 267,333){$p=$b.GetPixel($x,$y);if([math]::Abs($p.R-22)+[math]::Abs($p.G-75)+[math]::Abs($p.B-136) -gt 25){throw "test pattern absent"}}}
$b.Dispose()
$pos=300*65536+400
$null=[E850Test]::PostMessage($h,512,0,$pos)
Start-Sleep -Milliseconds 100
$null=[E850Test]::PostMessage($h,513,1,$pos)
Start-Sleep -Milliseconds 120
$null=[E850Test]::PostMessage($h,514,0,$pos)
Start-Sleep -Milliseconds 750
$b=Read-E850Image
if($b.GetPixel(266,267).G -gt 100){
 $name="e850-remote-input-"+(Get-Date -Format "yyyyMMdd-HHmmss")+".png"
 $b.Save("$d\$name",[System.Drawing.Imaging.ImageFormat]::Png)
 $name
 (Get-FileHash "$d\$name").Hash
}else{"NO_COLOR_CHANGE"}
$b.Dispose()
"""
if sys.argv[1]=='dry':
 subprocess.run(['bash','-n','-c',cmd],check=True)
 print('dry',len(cmd),len(ps));sys.exit()
p=subprocess.Popen(['ssh.exe','-T','-F',cfg,'e850',cmd],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
first=p.stdout.readline().strip()
if first==b'E850_MAPPED':
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,timeout=10)
 print('PS',r.returncode,r.stdout.decode('ascii',errors='ignore').strip(),b'test pattern absent' in r.stderr)
out,err=p.communicate(timeout=20)
print('ssh',p.returncode,'mapped',first==b'E850_MAPPED','click',b'E850_CLICK_OK' in out,'display_error',b'display' in err,'stderr',len(err))
```

## 정상 재부팅 뒤 전용 뷰어 입력 확인

WSL Ubuntu에서 위 시험의 창 선택 부분을 수정했다. 아래 본문은 `python3 -I - dry`로 명령 형식을 확인한 뒤 `python3 -I - live`로 실행했다. 마지막 개행 포함 SHA-256 `c02d15987696e2a7dba349737ec60183c44d10250568b09afe3061a08c2d560d`. Windows 전용 뷰어에서 창 크기와 시험 패턴이 맞아야 클릭한다. 화면 파일은 PC의 사용자 전용 폴더에만 저장한다.

```python
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
tk="""import tkinter as t
w=t.Tk()
w.overrideredirect(True)
w.geometry('320x100+240+250')
w.attributes('-topmost',True)
def yes(e):
 b.config(bg='#157d55',text='E850-96   /   Remote input OK')
 w.update()
 print('E850_CLICK_OK',flush=True)
 w.after(2300,w.destroy)
b=t.Label(w,text='E850-96   /   Input check',fg='white',bg='#164b88',font=('DejaVu Sans',14))
b.pack(fill='both',expand=True)
b.bind('<Button-1>',yes)
w.after(12000,w.destroy)
w.after(600,lambda:print('E850_MAPPED',flush=True))
w.mainloop()
"""
compile(tk,'click','exec')
cmd='cd /run/e850-desktop-$(id -un) && DISPLAY=:90 XAUTHORITY=$PWD/Xauthority HOME=$PWD timeout 17 python3 -I -c \x27import base64;exec(base64.b64decode("'+base64.b64encode(tk.encode()).decode()+'"))\x27'
ps=r"""
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$v=@(Get-Process vncviewer|Where-Object {$_.Path -eq "$d\vncviewer.exe"})
if($v.Count -ne 1){throw "unique viewer required"}
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class E850Window {
 public delegate bool EnumWin(IntPtr h,IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumWindows(EnumWin cb, IntPtr l);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
 [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h, out System.Drawing.Rectangle r);
 public static IntPtr Find(uint p) {
 IntPtr found=IntPtr.Zero; int count=0;
 EnumWindows(delegate(IntPtr h,IntPtr l){
 uint id; GetWindowThreadProcessId(h,out id);
 if(id==p && IsWindowVisible(h)) {
 System.Drawing.Rectangle r; GetClientRect(h,out r);
 Console.WriteLine("{0}x{1} minimized={2}",r.Width,r.Height,IsIconic(h));
 if(r.Width==800 && r.Height==600 && !IsIconic(h)){found=h;count++;}
 }
 return true;},IntPtr.Zero);
 if(count!=1) return IntPtr.Zero;return found;
 }
}
"@ -ReferencedAssemblies System.Drawing
$h=[E850Window]::Find($v[0].Id)
if(!$h.ToInt64()){throw "No unique visible E850 view"}
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class E850Test {
[DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hwnd,out System.Drawing.Rectangle r);
[DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd,IntPtr dc,int opt);
[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr hwnd,int msg, int keys,int pos);
}
"@ -ReferencedAssemblies System.Drawing
$size=New-Object System.Drawing.Rectangle
if(![E850Test]::GetClientRect($h,[ref]$size) -or $size.Width -ne 800 -or $size.Height -ne 600){throw "client area"}
function Read-E850Image {
 $b=New-Object System.Drawing.Bitmap(800,600)
 $g=[System.Drawing.Graphics]::FromImage($b); $dc=$g.GetHdc()
 try{$ok=[E850Test]::PrintWindow($h,$dc,3)}finally{$g.ReleaseHdc($dc);$g.Dispose()}
 if(!$ok){throw "capture"}; return $b
}
$b=Read-E850Image
foreach($x in 266,534){foreach($y in 267,333){$p=$b.GetPixel($x,$y);if([math]::Abs($p.R-22)+[math]::Abs($p.G-75)+[math]::Abs($p.B-136) -gt 25){throw "test pattern absent"}}}
$b.Dispose()
$pos=300*65536+400
$null=[E850Test]::PostMessage($h,512,0,$pos)
Start-Sleep -Milliseconds 100
$null=[E850Test]::PostMessage($h,513,1,$pos)
Start-Sleep -Milliseconds 120
$null=[E850Test]::PostMessage($h,514,0,$pos)
Start-Sleep -Milliseconds 750
$b=Read-E850Image
if($b.GetPixel(266,267).G -gt 100){
 $name="e850-remote-input-"+(Get-Date -Format "yyyyMMdd-HHmmss")+".png"
 $b.Save("$d\$name",[System.Drawing.Imaging.ImageFormat]::Png)
 $name
 (Get-FileHash "$d\$name").Hash
}else{"NO_COLOR_CHANGE"}
$b.Dispose()
"""
if sys.argv[1]=='dry':
 subprocess.run(['bash','-n','-c',cmd],check=True)
 print('dry',len(cmd),len(ps));sys.exit()
p=subprocess.Popen(['ssh.exe','-T','-F',cfg,'e850',cmd],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
first=p.stdout.readline().strip()
if first==b'E850_MAPPED':
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,timeout=10)
 print('PS',r.returncode,r.stdout.decode('ascii',errors='ignore').strip(),b'test pattern absent' in r.stderr, b'client area' in r.stderr)
out,err=p.communicate(timeout=20)
print('ssh',p.returncode,'mapped',first==b'E850_MAPPED','click',b'E850_CLICK_OK' in out,'display_error',b'display' in err,'stderr',len(err))
```

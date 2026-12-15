# 검증한 ITMON 구성의 일반 부팅 적용

[재포장 시험](20261215-itmon-pair-live_KO.md)으로 기존 U-Boot의 크기 검사와 같은 두 파일을 실제로 읽고 시작했다. 기존 부팅 폴더의 각 파일을 따로 바꾸지 않도록 Linux에서 같은 ext4의 두 디렉터리를 renameat2(RENAME_EXCHANGE) 한 번으로 교환한다. 상위 폴더를 fsync하고 양쪽을 재판독한다. 저장 환경, GPT, boot0/boot1과 카메라 전용 시험본은 수정하지 않는다. 전원 차단에 대한 내성은 미검증이다.

교환 전 20개 원본은 /boot/e850-r3-tmu-trial, 20개 후보는 /boot/e850-r3-tmu-trial.next-itmon에 있다. 교환 후에는 원래 경로가 후보이고 .next-itmon이 원본이다. [UART 복구](20261215-itmon-recovery_KO.md)는 실제 방향에 맞게 선택한다. 실패 직후 어느 쪽인지 확인하지 않고 역교환하거나 반복 실행하지 않는다. 실제 부팅 장애 시 현재 콘솔과 독립 전원 경로를 유지하고 원본 해시를 대조하여 물리 복구를 별도로 진행한다.

기존 보드 전용 재개 절차이며 신규 보드 설치 명령으로 쓰면 안 된다. 승인된 일반 부팅 적용 경로는 기존 FTDI 복구와 COM12, 원본 및 후보와 열 보호, 서비스·파일시스템·유휴 상태가 모두 확인되는 경우에만 작동한다. 정상 재부팅 시 UART 수신만 수행한다. 실행 결과와 원본 해시는 실험 기록을 참조한다.

### WSL Ubuntu 호스트 임시 폴더에서 방향과 중단 확인

```python
from pathlib import Path as P
import tempfile,runpy,os,hashlib,shutil,contextlib
m=runpy.run_path('tools/boot-stabilization/e850-ov-functional-trial.py')
need=m['need']
code=m['PAIR_STAGE'].split('def pair_write(mon):')[0]+m['PAIR_ACTIVATE']
assert code.count('exchange(fd,')==1
# Map only ownership, device and free space in the temporary host fixture.
code=code.replace("(0,0,mode)","(os.getuid(),os.getgid(),mode)").replace("(0,0,1,0o644)","(os.getuid(),os.getgid(),1,0o644)").replace('parent.stat().st_uid==0','parent.stat().st_uid==os.getuid()').replace("dev=P('/').stat().st_dev","dev=parent.stat().st_dev")
exec(code)
class Watch:
 def drain(self):pass
def idle_for_reboot():
 if case=='busy':raise RuntimeError
def state():pass
def read(p):
 if p.endswith('force_ro'):return '1'
 if p.endswith('errors_count'):return '0'
 return '0 0 0:0 / / rw'
def temps():return dict(G3D=39000,LITTLE0=43000,LITTLE1=41000)
def ident(p):return [131072,ENV_SHA]
STAGE=P('/tmp')
ENV_SHA='test'
def make(d,count,tag,mode):
 d.mkdir(mode=mode)
 (d/'core').mkdir(mode=mode)
 out={}
 for i in range(count):
  k=('core/' if i%2 else '')+str(i)
  b=(tag+str(i)).encode()
  (d/k).write_bytes(b);(d/k).chmod(0o644)
  out[k]=hashlib.sha256(b).hexdigest()
 return out
for case in ('ok','bad','busy','symlink','extra','mode','cam','reversed'):
 with tempfile.TemporaryDirectory() as tmp:
  root=P(tmp)
  ACTIVE,PEER,CAM=[root/k for k in ['active','peer','cam']]
  ORIG=make(ACTIVE,20,'a',0o755);DEST=make(PEER,20,'b',0o755);CAMHASH=make(CAM,6,'c',0o700)
  if case=='bad':(PEER/'0').write_bytes(b'wrong')
  if case=='symlink':(PEER/'link').symlink_to(ACTIVE/'0')
  if case=='extra':(ACTIVE/'extra').touch()
  if case=='mode':PEER.chmod(0o777)
  if case=='cam':(CAM/'authorized').touch()
  if case=='reversed':ORIG,DEST=DEST,ORIG
  old=ACTIVE.stat().st_ino
  try:pair_activate(Watch())
  except RuntimeError:assert case!='ok' and ACTIVE.stat().st_ino==old
  else:
   assert case=='ok' and PEER.stat().st_ino==old
   ORIG,DEST=DEST,ORIG
   pair_activate(Watch())
   assert ACTIVE.stat().st_ino==old
print('PAIR_EXCHANGE_FIXTURE_PASS 8')
```

### WSL Ubuntu 검토 및 조건부 실행

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --review-pair-activation
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" --approved-pair-activation
```

### Windows PowerShell 자동 재연결 관찰

```powershell
$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$me=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=Get-Acl $d
if(!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "ACL"}
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "149dbea85dd0ef23678c70d79e4c3982c258e02f20c48f459c621322419073f4"){ throw "launcher"}

$s=[IO.File]::ReadAllText("$d\Open-E850.ps1")
$start=$s.IndexOf("function Test-E850ViewerFrame")
$end=$s.IndexOf("function Invoke-E850View")
. ([scriptblock]::Create($s.Substring($start,$end-$start)))
$watch=[Diagnostics.Stopwatch]::StartNew()
$prev=""
$seen=$false
$lost=$false
$stable=0
$f=Join-Path $d ("e850-session-"+(Get-Date -Format "yyyyMMdd-HHmmss")+".txt")
$log=[IO.StreamWriter]::new([IO.File]::Open($f,"CreateNew","Write","Read"))
try{
while($watch.Elapsed.TotalSeconds -lt 335){
 $w=@(Get-Process vncviewer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$d\vncviewer.exe"})
 $l=@(Get-NetTCPConnection -LocalPort 15990 -State Listen -ErrorAction SilentlyContinue)
 $ready=$w.Count -eq 1 -and $l.Count -eq 1 -and $l[0].LocalAddress -eq "127.0.0.1" -and (Test-E850Desktop $w[0]) -and
    @(Get-NetTCPConnection -OwningProcess $w[0].Id -RemoteAddress 127.0.0.1 -RemotePort 15990 -State Established -ErrorAction SilentlyContinue).Count -eq 1
 $label="viewer="+$w.Count+" listener="+$l.Count+" ready="+$ready
 if($label -ne $prev){$line="t="+[int]$watch.Elapsed.TotalSeconds+" "+$label;$line;$log.WriteLine($line);$log.Flush();$prev=$label}
 if($ready){$seen=$true;if($lost){$stable++}}else{$stable=0;if($seen){$lost=$true}}
 if($stable -ge 3){break}
 Start-Sleep -Seconds 2
}
}finally{$log.Dispose()}
"Tracking="+$seen+" Lost="+$lost+" Returned="+($stable -ge 3)
[IO.Path]::GetFileName($f)
(Get-FileHash $f).Hash
```

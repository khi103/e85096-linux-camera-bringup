# 독립 전원으로 원격 바탕화면을 여는 준비

기준 67b6101. 학생 보드는 기존 부팅을 유지한다. 프리뷰 실행 조건은 사용자가 원격 Xfce에서 OV5647 아이콘을 선택하는 것이다. 보드 부팅으로 센서 스트리밍을 시작하지 않는다. 이 문서의 기록 명령에는 당시 전용 입력과 실패 재현이 포함되어 있다.

## 실제 자료와 기동 경로

- 21:18 KST. [Windows 기존 조회](20261216-cam-request_KO.md) 2cad558e143c2868902ae5a02e0539c74ebf8c8513a90c24ff2c22e0b426bf41. 32 MiB 송신 후 자동 뷰어 1개, 수동 아님, 127.0.0.1 포트 15990 연결 1개, 응답 True, VPN Running. 바로가기 일치. 당시 파일 146c1d5a…, 기동 중인 구버전의 세션 0과 1은 disconnected, 2는 desktop=True.
- 현장 자료 PDF 9개와 HTML 7개의 추출 텍스트에서 DTM_PWR_Coeff, dynamic-power-coefficient 및 해당 정적 전력 함수나 학생 원격 실행기 설정을 찾지 못했다. 그림과 텍스트 추출이 실패한 영역까지 부재를 증명하지는 않는다. pypdf는 일부 PDF 객체 오프셋에 경고했다. 이전 참고 자료 doc 47ffd9231a35c9a9e71a921d92396f37bfe54a22의 Mainline Kernel Guide와 Software User Guide는 현장본과 바이트 일치. 강의자료와 교수님 자료는 참고로만 사용했다. 아래 페이지는 PDF 파일 기준이다.
- Hardware User Manual 7413bc0b126c71dfc8e15cdc657e697c4a508e66c55a88fcc09d1295db514776 6·15쪽은 SW4, 11쪽은 SW2와 3초 초과를 기술한다. Software User Guide 52bae449624218cc60ddeee2d9f29a6b4a31546c73b6ea67bf7d2bd2356e82ad 4·13쪽은 약 1초를 기술한다. Schematics 241f5da96edc35fd3c453eb3bc5ee003472ca18230e3232f27e094a29719b20f 7쪽 전원 신호가 참고점이다. 스위치 번호와 장시간 누름을 공통 지시로 쓰지 않는다. 이 보드의 POWER 실크와 직전 기동 이력을 우선한다. 초기 기동 후 다시 누르거나 길게 누르지 않는다.
- 정상 Debian 부팅은 storage → stage1-storage → stage1-usb --setup-only 순서다. UDC와 OTG 드라이버 준비 및 장치 모드 확인은 필요하지만 configured에 도달하기 전 반환한다. 대화형 복구 분기의 USB 호스트 대기는 별도다. 실제 무케이블에서의 초기화 성공은 아직 확인해야 한다.
- 기존 인증 SSH에서 9개 단위가 모두 active였다. monotonic 기준 platform 31.131초, desktop 32.483초, Xfce 32.488초, Wi-Fi 서비스 34.791초, DNS 36.963초, tailscaled 37.249초, access 41.722초. 이 값은 유닛 활성 시각이며 유저가 화면을 본 시각과 다르다. 카메라와 아이콘은 앱 교체 후 449.428/449.693초에 활성화됐으므로 초기 기동 시간으로 쓰지 않는다. DNS는 static 의존성, 나머지 8개는 enabled. 9개 단위의 직접 의존·순서 속성에 tty, UART, ACM, USB, UDC, HDMI 항목 없음. /run에 실행 가능한 아이콘 확인.
- Windows와 보드 사이에서는 기존 Tailscale과 호스트 키 고정 SSH를 사용한다. SSH 서비스와 Type=notify 데스크톱 서비스의 시작 순서는 보장되지 않는다. 데스크톱은 비밀번호 파일을 만든 다음 Xtigervnc와 Openbox 상태를 확인하고 READY=1을 보낸다. 서버 관리 경로는 GUI 장애 때에도 독립적으로 유지한다. 클라이언트는 인증된 단일 SSH 명령 안에서 최대 20번 1초 대기 후 active일 때만 자기 소유의 일반 파일을 읽는다. failed 등은 즉시 거부한다. 외부 프로세스 제한은 35초다. 인증 실패 시 재시도하지 않는다.

### 현장 자료의 출처와 적용 지점

WSL Ubuntu · SHA256 `8497fc9253380dabd930079f25b5e24ae4ef0f45a935d804b0c0ffcf044c306c`

```bash
python3 -I - <<'PY'
import sys,hashlib,re,io,subprocess
from pathlib import Path
base=Path('/tmp/e850-isp-inputs-Ed9byUP6')
w=base/'pypdf-6.7.5-py3-none-any.whl'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(w.read_bytes())=='07ba7f1d6e6d9aa2a17f5452e320a84718d4ce863367f7ede2fd72280349ab13'
sys.path.insert(0,str(w))
from pypdf import PdfReader
root=Path('/mnt/c/Users/Public/E850-Lecture')
def git(*a):
 return subprocess.check_output(['git','-C',str(base/'doc'),*a])
print('DOC',git('rev-parse','HEAD').decode().strip())
names=git('ls-tree','-r','--name-only','HEAD').decode().splitlines()
for p in sorted(root.iterdir()):
 b=p.read_bytes()
 same=p.name in names and sha(git('show','HEAD:'+p.name))==sha(b)
 if p.suffix=='.pdf':
  pages=[page.extract_text() for page in PdfReader(io.BytesIO(b)).pages]
 elif p.suffix=='.html':
  pages=[re.sub('<[^>]+>',' ',b.decode('utf8','replace'))]
 else:continue
 print(p.name.split('.')[0][:22],len(pages),sha(b)[:12],same)
 for tag,key in [('BOOT',r'power\s*(?:on|button|key|switch|supply|up)|전원\s*(?:버튼|스위치)|PWRKEY|PWREN|DC\s*(?:in|jack|adapter)'),('THERM',r'DTM_PWR|dynamic.power.coefficient|PWR_Coeff|exynos_build_static_power_table'),('GUI',r'Xtigervnc|tailscale|xfce|AutoConnect|open-e850')]:
  hits=[i+1 for i,t in enumerate(pages) if re.search(key,t,re.I)]
  if hits:print(tag,hits[:15])
PY
```

### 매뉴얼의 POWER 안내 대조

WSL Ubuntu · SHA256 `3d12a251e8464bed889b18e0e324188f4145537d634f4ea136ba3fa455733675`

```bash
python3 -I - <<'PY'
import sys,hashlib,re,io,subprocess
from pathlib import Path
base=Path('/tmp/e850-isp-inputs-Ed9byUP6')
w=base/'pypdf-6.7.5-py3-none-any.whl'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(w.read_bytes())=='07ba7f1d6e6d9aa2a17f5452e320a84718d4ce863367f7ede2fd72280349ab13'
sys.path.insert(0,str(w))
from pypdf import PdfReader
root=Path('/mnt/c/Users/Public/E850-Lecture')
for fname in ['E850-96 Hardware User Manual.pdf','E850-96 Software User Guide.pdf','E850-96 Schematics.pdf']:
 b=(root/fname).read_bytes()
 print(fname,sha(b))
 for i,p in enumerate(PdfReader(io.BytesIO(b)).pages,1):
  for a in p.extract_text().splitlines():
   if re.search(r'power\s*(?:button|key|switch|up|on|off)|PWRKEY|PWREN|DC\s*(?:in|jack|adapter)|push.*power|press.*power|POWER[_ ]SW|SW\d+.*POWER',a,re.I):print(i,a.strip()[:125])
PY
```

### 기존 SSH를 통한 서비스 조회와 최초 집계 실패

WSL Ubuntu · SHA256 `9d2befbbd6b019049c3e8be2cb0cf2b58a07e2f3da07ba5889b7e0e4338d674f`

```bash
python3 -I - graph <<'PY'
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
import re
from pathlib import Path
code=r"""set -eu
export LC_ALL=C
for n in e850-platform e850-wifi e850-remote-dns e850-tailscaled e850-access e850-desktop@$(id -un) e850-xfce@$(id -un) e850-camera@$(id -un) e850-camera-icon@$(id -un);do
 systemctl show "$n.service" -p Id -p LoadState -p ActiveState -p UnitFileState -p ActiveEnterTimestampMonotonic -p Requires -p BindsTo -p Requisite -p After -p Wants
done
test -x /run/e850-desktop-$(id -un)/workspace/Desktop/OV5647.desktop
test -s /run/e850-desktop-$(id -un)/vncpasswd
systemctl is-active e850-desktop@$(id -un).service"""
s.run(['bash','-n'],input=code.encode(),check=True)
def parse(raw):
 out={}
 for line in raw.splitlines():
  if not line or line=='active':continue
  k,v=line.split('=',1)
  if k=='Id':name=v
  out[k]=v
 assert out['Id'].endswith('.service') and out['ActiveState']=='active' and out['LoadState']=='loaded'
 deps=' '.join(out.get(k,'') for k in ('Requires','Requisite','Wants','After','BindsTo'))
 return [out['Id'].replace('@e850.','@USER.'),out['UnitFileState'],int(out['ActiveEnterTimestampMonotonic']),sorted(x.replace('@e850.','@USER.') for x in set(deps.split()) if x.startswith('e850-') or re.search('acm|hdmi|udc|tty|usb|uart|serial',x,re.I))]
fixture='Id=e850-test.service\nLoadState=loaded\nActiveState=active\nUnitFileState=enabled\nRequires=dev-ttyACM0.device\nActiveEnterTimestampMonotonic=123'
assert parse(fixture)[-1]==['dev-ttyACM0.device']
try:parse(fixture.replace('=active','=failed'))
except AssertionError:pass
else:raise ValueError
raw=ssh('sh -s',code.encode()).decode('ascii')
d=P(tempfile.mkdtemp(prefix='e850-standalone-',dir=P.home()/'.local/share/e850-evidence'))
p=d/'units.txt'
p.write_text(raw)
print(d.name,hashlib.sha256(p.read_bytes()).hexdigest())
assert raw.endswith('active\n')
rows=[parse(part) for part in raw.split('\n\n') if 'Id=' in part]
assert len(rows)==9,len(rows)
for row in sorted(rows,key=lambda a:a[2]):print(*row)
PY
```

### 저장본 재해석 및 반례

WSL Ubuntu · SHA256 `140652382a1994e7c8075085dbc88d61a7169238a69a4ca273a3962523340369`

```bash
python3 -I - <<'PY'
from pathlib import Path
import re,hashlib
def parse(raw):
 out={}
 for line in raw.splitlines():
  if not line or line=='active':continue
  k,v=line.split('=',1)
  if k in out:raise ValueError('duplicate field')
  out[k]=v
 assert out['Id'].endswith('.service') and out['ActiveState']=='active' and out['LoadState']=='loaded'
 deps=' '.join(out.get(k,'') for k in ('Requires','Requisite','Wants','After','BindsTo'))
 return [out['Id'].replace('@e850.','@USER.'),out['UnitFileState'],int(out['ActiveEnterTimestampMonotonic']),sorted(x.replace('@e850.','@USER.') for x in set(deps.split()) if x.startswith('e850-') or re.search('acm|hdmi|udc|tty|usb|uart|serial',x,re.I))]
fixture='Id=e850-test.service\nLoadState=loaded\nActiveState=active\nUnitFileState=enabled\nRequires=dev-ttyACM0.device\nActiveEnterTimestampMonotonic=123'
assert parse(fixture)[-1]==['dev-ttyACM0.device']
try:parse(fixture.replace('=active','=failed'))
except AssertionError:pass
else:raise ValueError
def collect(raw):
 assert raw.endswith('active\n')
 rows=[parse(part) for part in re.split(r'(?m)(?=^Id=)',raw) if part.strip()]
 assert len(rows)==len(set(r[0] for r in rows))==9
 return rows
raw=(Path.home()/'.local/share/e850-evidence/e850-standalone-q24p3x6t/units.txt').read_text()
assert hashlib.sha256(raw.encode()).hexdigest()=='cba77d2fb46b5bae283237f73947714dcca2fba4ec955e0ebea1b7cbfca0adb8'
rows=collect(raw)
assert collect(raw.replace('\nId=','\n\nId='))==rows
for bad in [raw.replace('\nId=','\nBrokenId=',1),raw.replace('Id=', 'Id=dup\nId=',1),raw[:-9],raw.replace('=active','=failed',1)]:
 try:collect(bad)
 except (AssertionError,ValueError):pass
 else:raise AssertionError
for row in sorted(rows,key=lambda a:a[2]):print(*row)
PY
```

### 준비 지연 및 실패 대역

WSL Ubuntu · SHA256 `1e3c7aba7fbe5bad98aa3ad220dc79a2516164cbfccdb2ab94946086684c2f41`

```bash
python3 -I - <<'PY'
import subprocess as s,re,tempfile,hashlib
from pathlib import Path
new=Path('tools/desktop/Open-E850.ps1').read_bytes()
assert hashlib.sha256(new).hexdigest()=='5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10'
fn=new.decode().split('function Get-E850DesktopLookup {')[1].split('\n}')[0]
lookup=''.join(re.findall(r"(?m)^ +(?:return )?'([^']+)'",fn))
old=s.check_output(['git','show','67b6101:tools/desktop/Open-E850.ps1'])
assert hashlib.sha256(old).hexdigest()=='146c1d5af6a101b16e98e47aeb8843997663ae6f21024cca9160c7e58bea3b5f'
prev=re.search('e850 "(base64 -w0 [^"]+)"',old.decode())[1]
assert 'Get-E850DesktopLookup' in new.decode().split('$opts.Arguments = ')[1].splitlines()[0]
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'vncpasswd'
 stub='''set -eu
sleep() { printf x >>ticks; }
systemctl() {
 test "$1 $2 $3 $4 $5" = "show -p ActiveState --value e850-desktop@$(id -un).service" || exit 88
 if [ "$(wc -c <ticks)" -eq 2 ] && [ "$1" = show ]; then
  if [ "$state0" = delayed ]; then printf 12345678 >vncpasswd;echo active;return;fi
 fi
 case $state0 in delayed) echo activating;; queryerror) exit 7;; *) echo "$state0";; esac
}
'''
 for shell in ('dash','bash'):
  for st,rc,n in [('old',1,0),('delayed',0,2),('inactive',51,20),('failed',52,0),('deactivating',52,0),('queryerror',7,0),('missing',53,0),('link',53,0),('active',0,0)]:
   (Path(d)/'ticks').write_bytes(b'')
   p.unlink(missing_ok=True)
   if st=='active':p.write_bytes(b'12345678')
   if st=='link':p.symlink_to('ticks')
   src=prev if st=='old' else lookup
   cmd=stub+'state0='+('active' if st in ('link','missing') else st)+'\n'+re.sub(r'/run/e850-desktop-.*?/vncpasswd','./vncpasswd',src)
   r=s.run([shell,'-c',cmd],cwd=d,capture_output=True,timeout=3)
   assert r.returncode==rc and r.stdout==(b'MTIzNDU2Nzg=' if not rc else b'') and (Path(d)/'ticks').stat().st_size==n,(shell,st,r.returncode)
  print(shell,'9/9')
PY
```

### Windows 자동 대기와 세션 회귀

WSL Ubuntu · SHA256 `2c25b90dd8e024cb84cfeb41d7d6d54f96eec728fccc3f0b554d6d06fc1eae65`

```bash
set -eu
src=$(wslpath -w "$PWD/tools/desktop/Open-E850.ps1")
powershell.exe -NoProfile -NonInteractive -Command "\$source='$src';"'$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$viewer=Join-Path $d vncviewer.exe
$sha="5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10"
if((Get-FileHash $source).Hash -ne $sha){throw "new launcher"}
$t=$null;$err=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$t,[ref]$err)
if($err.Count){throw "parse"}
foreach($fn in $tree.FindAll({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 if($fn.Name -in "Wait-E850DesktopStart","Assert-E850PrivateFolder","Get-E850Peer","Get-E850Listener","Test-E850SshReady"){. ([ScriptBlock]::Create($fn.Extent.Text))}
}
Assert-E850PrivateFolder
function Get-E850Listener {return $script:cases[$script:i][0]}
function Test-E850SshReady {return $script:cases[$script:i][1]}
function Start-Sleep {param($Seconds) $script:i++; if($script:i -ge $script:cases.Count){throw "unexpected wait"}}
foreach($case in "fresh","existing","closed","offline"){
 $script:i=0
 if($case -eq "fresh"){$script:cases=@(@(0,1),@(0,1));$n=0}
 else{$script:cases=@(@([int]($case -eq "existing"),1),@(0,1),@(0,0),@(0,0),@(0,0),@(0,1));$n=5}
 if($case -eq "offline"){$script:cases=@(@(0,0),@(0,1));$n=1}
 Wait-E850DesktopStart -AfterClose:($case -eq "closed")
 if($script:i -ne $n){throw $case}
}
"CHECK_4_OK"
$loop=$tree.FindAll({param($n) $n -is [Management.Automation.Language.ForStatementAst] -and $n.Extent.Text.StartsWith("for (`$session=0;")},$true)
if($loop.Count -ne 1){throw "loop count"}
$block=[ScriptBlock]::Create($loop[0].Extent.Text)
function Wait-E850Peer {}
function Wait-E850DesktopStart {param([switch]$AfterClose) if($AfterClose){$script:closed++}}
function Write-E850State {param([string]$event)}
function Invoke-E850View {
 $script:seen+=[string]$session
 $i=$script:seen.Length-1
 if($i -ge $script:events.Length){throw "overflow"}
 if($script:events[$i] -eq "E"){throw "auth failure"}
 $script:stableDesktop=$script:events[$i] -eq "S"
 return $script:events[$i] -ne "C"
}
foreach($trial in @("FFF:012","SFFSFFF:0012012","FCFFF:01012","FE:01","MFSS:012")){
 $AutoConnect=!$trial.StartsWith("M")
 $script:events=$trial.Split(":")[0].TrimStart("M")
 $script:seen="";$script:closed=0
 try{& $block; if($trial.Contains("E")){throw "missed auth"}}
 catch{if($_.Exception.Message -ne "auth failure" -or !$trial.Contains("E")){throw}}
 if($script:seen -ne $trial.Split(":")[1] -or $script:closed -ne [int]$trial.Contains("C")){throw $trial}
}
"LOOP_5_OK"
$branch=$tree.FindAll({param($n) $n -is [Management.Automation.Language.IfStatementAst] -and $n.Extent.Text.StartsWith("if (`$AutoConnect -and `$established -and !`$script:stableDesktop")},$true)
if($branch.Count -ne 1){throw "branch count"}
$check=[ScriptBlock]::Create($branch[0].Extent.Text)
function Test-E850Desktop {return $script:valid}
foreach($case in "early","unstable","missing","gone","valid"){
 $AutoConnect=$true;$established=$case -ne "missing"
 $script:stableDesktop=$false;$script:valid=$case -ne "unstable"
 $tunnel=[pscustomobject]@{HasExited=($case -eq "gone")}
 $sinceReady=[Diagnostics.Stopwatch]::StartNew()
 if($case -ne "early"){
  $sinceReady=[pscustomobject]@{Elapsed=[timespan]::FromSeconds(60)}
  $sinceReady|Add-Member -MemberType ScriptMethod -Name Restart -Value {$this.Elapsed=[timespan]::Zero}
 }
 & $check
 if($script:stableDesktop -ne ($case -eq "valid")){throw $case}
 if($case -eq "unstable" -and $sinceReady.Elapsed.TotalSeconds -ne 0){throw "restart"}
}
"STABLE_5_OK"
'
```

### 실제 Windows SSH 조회 분기만 실행

WSL Ubuntu · SHA256 `cf51b65c51bb820594044fa58f9c7e6fced3aafdb7c5c47096d8caf9bc1968e0`

```bash
set -eu
src=$(wslpath -w "$PWD/tools/desktop/Open-E850.ps1")
powershell.exe -NoProfile -NonInteractive -Command "\$source='$src';"'$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$viewer=Join-Path $d vncviewer.exe
$sha="5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10"
if((Get-FileHash $source).Hash -ne $sha){throw "new launcher"}
$t=$null;$err=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$t,[ref]$err)
if($err.Count){throw "parse"}
foreach($fn in $tree.FindAll({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 if($fn.Name -in "Get-E850DesktopLookup","Wait-E850DesktopStart","Assert-E850PrivateFolder","Get-E850Peer","Get-E850Listener","Test-E850SshReady"){. ([ScriptBlock]::Create($fn.Extent.Text))}
}
Assert-E850PrivateFolder
$ssh=Join-Path $env:WINDIR "System32\OpenSSH\ssh.exe"
$nodes=$tree.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq "Invoke-E850View"},$false)
if($nodes.Count -ne 1){throw "invoke"}
$src=$nodes[0].Extent.Text
$start=$src.IndexOf("$"+ "lookup = [Diagnostics.Process]::new()")
$end=$src.IndexOf("$"+ "stream = [IO.File]::Open")
if($start -lt 1 -or $end -le $start){throw "lookup"}
$script:stateLog=$null
function Write-E850State {param($event)}
$body=$src.Substring($start,$end-$start)
if(([regex]::Matches($body,"Get-E850DesktopLookup")).Count -ne 1){throw "binding"}
& ([scriptblock]::Create($body + [Environment]::NewLine + "[Array]::Clear(`$bytes,0,8); `$encoded=`$null"))
"LOOKUP_OK"
'
```

### Windows 시작프로그램 실행기만 교체

WSL Ubuntu · SHA256 `bec420824bcfff93a1bd00018ddc4da7ae9791ffdbe4ab812b00afd104b315ea`

```bash
set -eu
src=$(wslpath -w "$PWD/tools/desktop/Open-E850.ps1")
powershell.exe -NoProfile -NonInteractive -Command "\$source='$src';"'$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$viewer=Join-Path $d vncviewer.exe
$sha="5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10"
if((Get-FileHash $source).Hash -ne $sha){throw "new launcher"}
$t=$null;$err=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$t,[ref]$err)
if($err.Count){throw "parse"}
foreach($fn in $tree.FindAll({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 if($fn.Name -in "Wait-E850DesktopStart","Assert-E850PrivateFolder","Get-E850Peer","Get-E850Listener","Test-E850SshReady"){. ([ScriptBlock]::Create($fn.Extent.Text))}
}
Assert-E850PrivateFolder
$dst=Join-Path $d "Open-E850-Auto.ps1"
$old="146c1d5af6a101b16e98e47aeb8843997663ae6f21024cca9160c7e58bea3b5f"
$tmp=Join-Path $d ".launcher-5bbf2897.tmp"
$bak=Join-Path $d ".before-5bbf2897.ps1"
if((Get-FileHash $dst).Hash -ne $old -or (Test-Path $tmp) -or (Test-Path $bak) -or ((Get-Item $dst).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw "state"}
$link=Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"
if(!(Test-Path $link)){throw "link"}
$shortcut=(New-Object -ComObject WScript.Shell).CreateShortcut($link)
if($shortcut.Arguments -cne ("-NoLogo -NoProfile -NonInteractive -File "+[char]34+$dst+[char]34+" -AutoConnect")){throw "arguments"}
[IO.File]::Copy($source,$tmp,$false)
if((Get-FileHash $tmp).Hash -ne $sha -or (Get-FileHash $dst).Hash -ne $old){throw "copy"}
[IO.File]::Replace($tmp,$dst,$bak)
if((Get-FileHash $dst).Hash -ne $sha -or (Get-FileHash $bak).Hash -ne $old){throw "installed"}
"INSTALL_OK"
'
```

### 기존 창과 다음 로그인 준비 확인

WSL Ubuntu · SHA256 `4ce9f12a78b0efe52167510ddd209f544ce71bfcba991bedb33e9f40f0d7c62d`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
$ws=@(Get-Process -Name vncviewer -ErrorAction SilentlyContinue)
foreach($w in $ws){
 $p=Get-CimInstance Win32_Process -Filter ("ProcessId="+$w.Id)
 $parent=Get-CimInstance Win32_Process -Filter ("ProcessId="+$p.ParentProcessId)
 $auto=($parent.CommandLine -match "Open-E850-Auto\.ps1.+AutoConnect")
 $manual=($parent.CommandLine -match "Open-E850\.ps1")
 $links=@(Get-NetTCPConnection -OwningProcess $w.Id -State Established -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count
 "VNC auto=$auto manual=$manual connected=$links responsive="+$w.Responding
}
$d=Join-Path $env:LOCALAPPDATA E850Remote
$autoPath=Join-Path $d "Open-E850-Auto.ps1"
$startup=Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"
if(!(Test-Path $startup)){throw "Missing shortcut"}
$lnk=(New-Object -ComObject WScript.Shell).CreateShortcut($startup)
"Match="+($lnk.TargetPath -eq (Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe") -and $lnk.Arguments -ceq ("-NoLogo -NoProfile -NonInteractive -File "+[char]34+$autoPath+[char]34+" -AutoConnect"))
"SHA="+(Get-FileHash $autoPath).Hash
"VPN="+(Get-Service Tailscale).Status
$k="HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder"
if(Test-Path $k){
 $v=(Get-Item $k).GetValue("E850 Remote.lnk")
 if($null -eq $v){"Override=absent"}else{"OverrideByte="+[int]$v[0]}
}else{"OverrideKey=absent"}
"PowerShell="+$PSVersionTable.PSVersion.Major
"Policy="+(Get-ExecutionPolicy)
foreach($name in "STANDBYIDLE","HIBERNATEIDLE"){
 $r=@(& powercfg.exe /query SCHEME_CURRENT SUB_SLEEP $name)
 $a=@($r|ForEach-Object{if($_ -match "(0x[0-9a-fA-F]{8})\s*$"){$Matches[1]}})
 if($LASTEXITCODE -eq 0 -and $a.Count -eq 2){"$name ACseconds="+[convert]::ToInt32($a[0],16)}else{"$name unresolved"}
}
"AutoPrograms="+@(Get-CimInstance Win32_Process -Filter ("Name="+[char]39+"powershell.exe"+[char]39)|Where-Object{$_.CommandLine -match "(?i)-File\s+`"[^`"]+\\Open-E850-Auto\.ps1`"\s+-AutoConnect\s*$"}).Count
'
```

### AC와 DC의 현재 시간만 구분

WSL Ubuntu · SHA256 `e888feb42fdb819d56679465609250272812068c4a8fe308598af4e8717f424d`

```bash
powershell.exe -NoProfile -NonInteractive -Command '$ErrorActionPreference="Stop"
foreach($name in "STANDBYIDLE","HIBERNATEIDLE"){
 $lines=@(& powercfg.exe /query SCHEME_CURRENT SUB_SLEEP $name)
 if($LASTEXITCODE -ne 0){throw "query"}
 $a=@($lines|ForEach-Object{if($_ -match "(0x[0-9a-fA-F]{8})\s*$"){$Matches[1]}})
 "setting=$name count="+$a.Count
 $lines|Where-Object {$_ -match "0x[0-9a-fA-F]{8}\s*$"}|ForEach-Object{$_ -replace "[^\x20-\x7e]",""}
}'
```

### 변경된 RAM 후보의 실제 송신기와 가상 직렬 수신기

WSL Ubuntu · SHA256 `813ed4f866e88e6cef29adf920601b2a117213e28668e8fcbbe08b17bf1dbfa0`

```bash
timeout 35 python3 -I - <<'OUTER'
from pathlib import Path
import inspect,hashlib,zlib,runpy
sha=lambda b:hashlib.sha256(b).hexdigest()
doc=Path('docs/archive/20261216-acm-ep0_KO.md').read_bytes()
assert sha(doc)=='73cd29836f5234d13cd5963f1c6acfd2d963e241cc582bc9f2e30a073b2601ae'
fixture=doc.decode().split('a1942457cfa38e0eb6904ebc67ceb055e5d0d669d86d5b698e39bb717586a22d',1)[1].split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
D=Path('tools/boot-stabilization')
controller=D/'e850-ov-functional-trial.py'
assert sha(controller.read_bytes())=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
assert sha((D/'e850-auto.py').read_bytes())=='d662d4e6d0924c2567f3f4e650dc8d049ea17b1d18fc77ce11b02b2aaffb160c'
ns=runpy.run_path(str(controller))
g=ns['acm_external_start'].__globals__.copy()
prev='41d7abe4ef1a0d2b9c9d0de5ea2e8b98da5fd746e87d77fc268cf3fe2e7fcab2'
new='41a7ed228c80adcc7263918d0b5ce82e15f63e8337f7b0478023c8549e946bde'
def adapt(s):
 return s.replace(prev,new).replace('2a3bed','2a2f38').replace('217d1497','f78f9e8d')
base=Path.home()/'.local/share/e850-evidence'
orig=base/'e850-inactive-ov-boot-d0pw7qqo'
for p,h,crc in [(orig/'trial-initramfs.cpio.gz','bf3c887b6f5b3d5e1639eab38826e15fcb5ba4c10cdb48e2754e2d2175683356','f004e89e'),(orig/'ov5647.dtb','30f86673cbcfb891eb19275ae40e70fde1db6843e616deb25d072abb9e49c1af','a9438ca7'),(Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/arch/arm64/boot/Image','7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1','7ab0f2cf')]:
 data=ns['checked'](p,h,46926148)
 assert zlib.crc32(data)==int(crc,16)
assert g['PAIR_CRC']['ports']==('2572fbf2','aab39030')
g['PAIR_CRC']={**g['PAIR_CRC'],'ports':('a9438ca7','f004e89e')}
for name in ('i2c_loaded','acm_payload','acm_loady','acm_ram_trial','acm_external_start'):
 exec(adapt(inspect.getsource(ns[name])),g)
 assert g[name].__globals__ is g
assert ns['PAIR_CRC']['ports']==('2572fbf2','aab39030')
assert len(data)==46926148
try:g['acm_payload'](orig/'trial-initramfs.cpio.gz')
except RuntimeError as e:assert 'Identity differs' in str(e)
else:raise AssertionError('old same-length payload')
try:g['acm_payload'](base/'e850-early-pair-ct54k0_e/candidate/trial-initramfs.cpio.gz')
except RuntimeError as e:assert 'Identity differs' in str(e)
else:raise AssertionError('thermal-only image')
fixture=adapt(fixture).replace('2767853','2764600').replace('8c5a3bec','8c5a2f37')
def once(old,new):
 global fixture
 assert fixture.count(old)==1,old
 fixture=fixture.replace(old,new)
once('e850-inactive-acm-9erl1mou/acm-initramfs.cpio.gz','e850-phy-ov-5bsi87eb/candidate/trial-initramfs.cpio.gz')
once("p.name.encode()","b'acm-initramfs.cpio.gz'")
once("ns=runpy.run_path(str(D/'e850-ov-functional-trial.py'))","ns=g")
once("end.replace('2764600','2764600')","end.replace('2764600','2767853')")
once("end.replace('002a2f38','002a2f38')","end.replace('002a2f38','002a3bed')")
once("fake(crc='eaf927fb')","fake(crc='8a763079')")
assert 'pty.openpty()' in fixture and 'acm_external_start' not in fixture
print('SAME_SIZE_REJECTED',sha(fixture.encode()),flush=True)
exec(compile(fixture,'R143-OV-PTY','exec'),dict(g=g))
OUTER
```

## 결과 및 현장 전환 순서

- 셸 2종 각 9개, PowerShell 대역 4+5+5, 실제 Windows 5의 인증된 준비 조회 LOOKUP_OK. 새 비밀번호 파일이나 뷰어 생성 없음. 실행 중인 창은 유지했다. 설치한 Open-E850-Auto.ps1의 SHA256은 5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10이고 기존 파일은 동일한 비공개 폴더의 .before-5bbf2897.ps1에 보존했다. 복귀할 때에는 실행 중인 연결을 유지하고 새 파일과 백업 양쪽 해시부터 확인한다. 복구용 사본을 만들어 원자 교체하고 다음 실행 시 적용한다.
- Windows 시작프로그램 바로가기 대상과 인수가 일치하고 해당 계정 StartupApproved의 별도 값이 없었다. 실행 중인 자동 대기 1개, 뷰어 1개가 응답하며 터널 1개와 VPN 유지. 기존 PowerShell 정책은 변경하지 않았다. AC 절전과 최대절전 유휴 시간은 각각 0초, 배터리 절전은 600초다. PC 자체가 켜져 있고 로그인한 세션이 필요하다. 시작프로그램 경로를 검사한 결과이며 새 로그인 자동 실행은 아직 미검증이다.
- 실물에서 활성화한 기존 프로세스가 종료되어야 새 코드가 실행된다. 현장 일회 부팅 직후 기존 세션 2가 종료되면 다른 자동 프로세스·포트 15990·뷰어가 없고 잠금이 풀렸는지 확인한 뒤 시작프로그램의 기존 바로가기를 한 번 사용한다. 독립 POWER 전에 이 대기를 준비한다. PC 전원을 켜거나 로그인하는 작업은 보드가 대신하지 않는다.
- 신규 41a7ed22… RAM 이미지의 실제 sb와 가상 직렬 송수신에서 2764600 B, CRC f78f9e8d, PTY 플래그 복귀, 전송 오류 9건과 기동 오류 5건 거부. 이전 두 이미지의 길이가 같아도 SHA가 다르면 거부했다. 실제 FTDI·부팅·USB 검증은 남아 있다. 기존 b6609ba6…와 저장본은 변경하지 않았다. 저장공간을 추가로 차지하지 않는 RAM 시험을 우선 준비했다.
- 실기기 전환은 현장 복구 가능, 유휴, 열·저장·복구본, 관리자와 독립 FTDI 확인 후에만 한다. 일회 기동에서 세 영역 초기 온도·기존 보호·드라이버·서비스·원격 연결과 오류를 확인한다. 통과한 파일만 기본 경로로 승격하고 원복본을 보존한다. 이후 정상 종료 완료를 확인하고 사용자에게 케이블 및 POWER 동작을 안내한다. 지금은 조작 단계가 아니다.

# 유선 PC 자동 연결과 보드의 수동 카메라 프리뷰

기준 84aed1c. [사용자 포크](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/tools/linux510/ov5647-cap.py)의 7339eea1… 구현은 개발 참고다. [실측 기록](https://github.com/khi103/e85096-dvs-bringup/blob/e514a95b4df96ef0d8406793fbfa10442339886a/docs/E85096-LINUX510-BOOT.md#L1253)의 --live -n 600 -b 8과 63.1/55.9 fps는 VTS와 UART 조건을 바꾼 직접 HDMI 출력이다. 이 보드는 console=ram이고 ignore_loglevel=N을 확인했다. 처음 두 실행은 printk를 유지했다. 세 번째만 console_loglevel 8→5→8로 비교했다. 경고와 오류, 전체 kmsg는 유지했다. 첫 프레임 손실은 해결되지 않았다.

Windows의 저장된 접속 프로필, 호스트 키와 승인된 사용자 세션이 전제다. [Open-E850.ps1](../../tools/desktop/Open-E850.ps1) -AutoConnect는 로그인한 계정으로만 동작한다. 기존 수동 실행 파일은 보존한다. 기존 뷰어가 있으면 기다리고, 사용자가 닫으면 연속 3회 SSH 미응답 후 다시 SSH가 준비됐을 때만 자동 연결한다. 계정 인증 오류에는 재시도하지 않는다. 중복 대기는 auto.lock으로 차단한다. 로그인 시작 항목은 해당 사용자의 시작프로그램에 있는 E850 Remote.lnk이다.

### Windows의 기존 뷰어와 대기 분기 확인

WSL Ubuntu · SHA256 `113f1bfb37fdf1a10f5323d6cfe3c38adb72b3a07115f37a66100f663e11acd2`

```bash
set -eu
src=$(wslpath -w "$PWD/tools/desktop/Open-E850.ps1")
powershell.exe -NoProfile -NonInteractive -Command "\$source='$src';"'$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$viewer=Join-Path $d vncviewer.exe
$sha="bb2c6f031577b73ab107de6023c7913ba9e093a3852408da915ea4e100d79bac"
if((Get-FileHash $source).Hash -ne $sha){throw "new launcher"}
$t=$null;$err=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$t,[ref]$err)
if($err.Count){throw "parse"}
foreach($fn in $tree.FindAll({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 if($fn.Name -in "Wait-E850DesktopStart","Assert-E850PrivateFolder","Get-E850Peer","Get-E850Listener","Test-E850SshReady"){. ([ScriptBlock]::Create($fn.Extent.Text))}
}
Assert-E850PrivateFolder
$address=Get-E850Peer
"Existing="+@(Get-E850Listener).Count
"Ready="+(Test-E850SshReady $address)
"Policy="+(Get-ExecutionPolicy)
"VPN="+(Get-Service Tailscale).Status
"Startup="+(Test-Path (Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"))
"ExistingLauncher="+(Get-FileHash "$d\Open-E850.ps1").Hash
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
'
```

### 사용자 시작프로그램에 등록하고 현재 접속 보존

WSL Ubuntu · SHA256 `6e575896e1ea7073e6166a76cef78d6c1563ae30184f8286cbe7590e523ddc12`

```bash
set -eu
src=$(wslpath -w "$PWD/tools/desktop/Open-E850.ps1")
powershell.exe -NoProfile -NonInteractive -Command "\$source='$src';"'$ErrorActionPreference="Stop"
$d=Join-Path $env:LOCALAPPDATA E850Remote
$cfg=Join-Path $d ssh_config
$viewer=Join-Path $d vncviewer.exe
$sha="bb2c6f031577b73ab107de6023c7913ba9e093a3852408da915ea4e100d79bac"
if((Get-FileHash $source).Hash -ne $sha){throw "new launcher"}
$t=$null;$err=$null
$tree=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$t,[ref]$err)
if($err.Count){throw "parse"}
foreach($fn in $tree.FindAll({param($a) $a -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 if($fn.Name -in "Wait-E850DesktopStart","Assert-E850PrivateFolder","Get-E850Peer","Get-E850Listener","Test-E850SshReady"){. ([ScriptBlock]::Create($fn.Extent.Text))}
}
Assert-E850PrivateFolder
$address=Get-E850Peer
"Existing="+@(Get-E850Listener).Count
"Ready="+(Test-E850SshReady $address)
"Policy="+(Get-ExecutionPolicy)
"VPN="+(Get-Service Tailscale).Status
"Startup="+(Test-Path (Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"))
"ExistingLauncher="+(Get-FileHash "$d\Open-E850.ps1").Hash
if((Get-FileHash "$d\Open-E850.ps1").Hash -ne "0198DAB5AB1F524EFDA0CB994B1CED2FC4D2A644EAEB874269762595AC4426AF"){throw "changed launcher"}
if((Get-FileHash $viewer).Hash -ne "58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9"){throw "viewer"}
$target=Join-Path $d "Open-E850-Auto.ps1"
$link=Join-Path ([Environment]::GetFolderPath("Startup")) "E850 Remote.lnk"
$exe=Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe"
if((Test-Path $target) -or (Test-Path $link)){throw "Existing automatic connection"}
[IO.File]::Copy($source,$target,$false)
if((Get-FileHash $target).Hash -ne $sha){throw "installed file"}
$launchArgs="-NoLogo -NoProfile -NonInteractive -File " + [char]34 + $target + [char]34 + " -AutoConnect"
$ws=New-Object -ComObject WScript.Shell
$shortcut=$ws.CreateShortcut($link)
$shortcut.TargetPath=$exe
$shortcut.Arguments=$launchArgs
$shortcut.WorkingDirectory=$d
$shortcut.WindowStyle=7
$shortcut.Description="E850 remote desktop when the enrolled board becomes available"
$shortcut.Save()
$actual=$ws.CreateShortcut($link)
if($actual.TargetPath -ne $exe -or $actual.Arguments -cne $launchArgs){throw "startup shortcut"}
$job=Start-Process -FilePath $exe -ArgumentList $launchArgs -WindowStyle Minimized -WorkingDirectory $d -PassThru
if($job.WaitForExit(4000)){throw "Watcher exited"}
try {
 $probe=[IO.File]::Open((Join-Path $d "auto.lock"),"Open","Read","ReadWrite")
 $probe.Dispose()
 throw "No watcher lock"
} catch [IO.IOException] {
 if(!(Test-Path "$d\auto.lock") -or ($_.Exception.HResult -band 0xffff) -ne 32){throw}
}
"STARTUP_READY active="+@((Get-E850Listener)).Count
'
```

### 기존 커널 기록과 버퍼 반환 대역 시험

WSL Ubuntu · SHA256 `c9be95fdfecd74d411e52646fdbaca0a497ccdf3cf868ae9d9847b5383ad5cf9`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token=secrets.token_hex(6)
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import ast,hashlib
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-ov-acceptance-_31n2nqw/capture-target.py')
src=p.read_bytes()
print(len(src),hashlib.sha256(src).hexdigest())
fin=next(n.value.value for n in ast.parse(src).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FINITE')
assert hashlib.sha256(fin).hexdigest()=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
assert hashlib.sha256(src).hexdigest()=='9cd89836290bf45308c77738b1bbf24520f77efca1e612f514ac0f4bb0899d54'
import types,base64,gzip
core=Path('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(core.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ov=runpy.run_path(str(core))
def once(a,b,c):
 assert a.count(b)==1
 return a.replace(b,c)
child=ov['deferred_finite'](types.SimpleNamespace(once=once),fin)
source=src.decode()
body=source[source.index('EXTRA_FAULT='):source.index('def main():')]
body=once(body,"s.state(False);s.trial_preflight();","s.state(False);s.dt_preflight();")
body=once(body,'/run/e850-residual-ov-startup.kmsg','/run/e850-platform-startup.kmsg')
body=once(body,"self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT,re.I)",r"""self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT+r'|SysMMU.*(?:PAGE FAULT|fault)|DMA.*(?:page fault|ownership)|CSIS.*(?:overflow|CRC error|ECC error)|EXT4-fs error|I/O error|Lost (?:start|end)|DTP detected',re.I)""")
body=once(body,'self.s.temps()',"""self.s.temps()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/class/udc/13600000.dwc3/state')=='configured' and read('/sys/class/net/wlan0/carrier')=='1','Storage/ACM/WLAN')""")
body=once(body,"            except BlockingIOError:break","""            except BrokenPipeError:
                need(not self.overlap and self.last==len(self.old)-1,'Lost live kernel records')
                self.live=None
                print('ARCHIVE_RESYNC_BEFORE_ENDPOINT',flush=True)
                continue
            except BlockingIOError:break""")
body+='BOOT_SHA='+repr(boot)+'\nFINITE='+repr(child)+'\n'
body+=r'''
stage=P(__file__).resolve().parent
def main():
    import pwd
    os.umask(0o077)
    need(os.geteuid()==0 and ident(read('/proc/sys/kernel/random/boot_id').encode())[1]==BOOT_SHA,'Boot changed')
    need(stage.parent==P('/run') and stage.stat().st_uid==0 and stage.stat().st_mode&0o777==0o700,'Stage')
    user=pwd.getpwuid(1000)
    need(user.pw_name=='e850' and user.pw_gid==1000,'Desktop user')
    hd=P('/run/e850-isp-service-30854ca3aada/hdmi.py')
    identity(hd,[27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'])
    guard={}
    exec(hd.read_bytes().split(b'rc=1;mon=None\ntry:')[0],guard)
    guard['BOOT']=read('/proc/sys/kernel/random/boot_id')
    guard['state']();guard['check_env']()
    root=P('/opt/e850-isp-4225e64c')
    s=types.ModuleType('verified_startup');s.__file__=str(root/'startup.py');exec(compile((root/'startup.py').read_bytes(),s.__file__,'exec'),s.__dict__)
    need(s.BOOT==guard['BOOT'] and s.PLAN['bootargs']==read('/proc/cmdline'),'Startup')
    s.files();idle(s)
    need(ident(P('/run/e850-platform-startup.kmsg').read_bytes())==[157785,'5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'],'prefix')
    for u in ('e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
        need(subprocess.check_output(['systemctl','is-active',u],text=True).strip()=='active','service '+u)
    mon=Monitor(s,stage)
    try:
        mon.guard()
        need(mon.last>=2444,'log truncated')
        command(['python3','-I','-c',QUERY,'/dev/video102','/dev/video214'],mon,20)
        idle(s);mon.guard()
        need(any('E850_QUERY_ONLY_PM_BALANCED' in x for x in mon.messages),'Query PM')
        before=len(mon.messages)
        print('OV_GUI_QUERY_OK',flush=True)
        limit=time.monotonic()+30;cool=0
        while time.monotonic()<limit:
            mon.guard();t=max(s.temps().values());cool=cool+1 if t<=44000 else 0
            if cool>=5:break
            time.sleep(1)
        need(cool>=5 and max(s.temps().values())<=44000,'temperature margin')
        out=stage/'cycle';out.mkdir()
        finite=stage/'finite.py'
        with finite.open('xb') as fp:fp.write(FINITE)
        identity(finite,ident(FINITE))
        command(['python3','-I',str(finite),str(out)],mon,45,True)
        idle(s);mon.guard();lines=mon.messages[before:];meta=json.loads(read(out/'cycle.json'))
'''
body+='\n'.join(l[4:] for l in source.splitlines()[98:101])+'\n'
body+=r'''
        overlap=sum('start/end overlapped' in x for x in lines)
        mismatch=sum('shot mismatch' in x.lower() for x in lines)
        print('OV_GUI_CAPTURE',len(meta['frames']),overlap,mismatch,mon.last,flush=True)
        need(overlap==0,'CSI overlap')
        for i,f in enumerate(meta['frames']):
            item=out/f'frame_{i}.raw'
            identity(item,[768000,f['sha256']])
            os.chown(item,0,user.pw_gid);os.chmod(item,0o640)
        for p in (out,stage):
            os.chown(p,0,user.pw_gid);os.chmod(p,0o710)
        print('OV_GUI_READY',flush=True)
    finally:mon.close()
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('OV_GUI_STOP',type(e).__name__,str(e)[:120],flush=True)
        sys.exit(1)
'''
compile(body,'worker','exec')
raw=body.encode()
print('wrapper',len(raw),hashlib.sha256(raw).hexdigest(),'finite',len(child),hashlib.sha256(child).hexdigest())
import re
colour=Path('tools/functional-acceptance/e850-color-live-trial.py')
assert hashlib.sha256(colour.read_bytes()).hexdigest()=='c9bb94b297acd1eced4db0e5d6651cc384bfe8adb98d1c5dfa9fdc0bf5618bc0'
cv=runpy.run_path(str(colour))
app=cv['capture_source'](source)
rule=Path('tools/functional-acceptance/e850-ov-raw-pair.py').read_text()
add=r'''
import re
import mmap
MAX_FRAMES=600
LIVE_SECONDS=25
CAP_DIR=Path(sys.argv[1])
slotfile=(CAP_DIR/'latest').open('x+b')
slotfile.truncate(614416)
slot=mmap.mmap(slotfile.fileno(),614416)
os.fchown(slotfile.fileno(),0,1000);os.fchmod(slotfile.fileno(),0o640)
for d in (CAP_DIR,CAP_DIR.parent):
    os.chown(d,0,1000);os.chmod(d,0o710)
def raw_metrics(b):
    need(len(b)==768000 and b[:4096]!=b'\x5a'*4096 and b[614400:]==tail,'DMA marker or tail')
    return {}
tail=bytes(153600)
kfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(kfd,0,2)
last=None
batch=[]
previous=0
expected=1
configured=False
def CHECK():
    global last,configured
    for _ in range(2048):
        try:rec=os.read(kfd,65536)
        except BlockingIOError:break
        note=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',rec)
        need(note and rec.endswith(b'\n') and (last is None or int(note[1])==last+1),'live log gap')
        last=int(note[1])
        line=note[2].decode(errors='replace')
        if line=='[@][0][G:SS1]bufs: 04, init : 1, asyn: 0, skip: 1, sync : 1':configured=True
        need(not any(v in line for v in ('interrupt lost','no Shot','overlapped','is_video_poll is fail','dvfs table is NOT selected','[ERR] NDONE','I/O error','Kernel panic')),'capture log fault')
        batch.append(line)
    else:raise RuntimeError('log bound')
    need(len(batch)<2048,'pair record bound')
def CAN_REQUEUE():
    need(previous and not any(re.search(r'mismatch|bigger than| DMA (on|off) ',x) for x in batch),'extra DMA or counter transition')
    return True
def publish(raw,seq,m):
    global previous,expected
    need(configured,'unexpected topology')

    end=time.monotonic()+0.3
    while True:
        CHECK()
        pair=raw_pair(batch,previous,expected)
        if pair is not None:break
        need(time.monotonic()<end,'unconfirmed DMA off')
        time.sleep(.002)
    previous,expected=pair
    m.update(dma=previous,checks=len(batch),stamp=time.monotonic_ns())
    batch.clear()
    try:fcntl.flock(slotfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        m['skip']=True
        return
    try:
        slot[16:]=raw[:614400]
        struct.pack_into('<QQ',slot,0,seq+1,m['stamp'])
    finally:fcntl.flock(slotfile,fcntl.LOCK_UN)
'''
app=once(app,'out=CAP_DIR;n=4',rule+'\n'+add+'\nout=CAP_DIR;n=4')
app=once(app,"        meta=ldr.bufs[i][-1][1]\n", """        need(seq==len(ldone)==len(vdone)==len(frames),'outstanding ownership')
        meta=ldr.bufs[i][-1][1]
        meta[:]=bytes(len(meta))
        vc.bufs[i][-1][1][:]=bytes(len(vc.bufs[i][-1][1]))
""")
app=once(app,"        CHECK();m['fb_sha256']=RENDER(b);frames.append(m);print('COLOR_FRAME',seq,m['pixel_sha256'],m['fb_sha256'],flush=True)","        CHECK();publish(b,seq,m);frames.append(m)")
app=once(app,'    os.close(heap)','    os.close(kfd);os.close(heap)')
app=once(app,"need(len(frames)>=n and len({f['pixel_sha256'] for f in frames[:n]})==n,'First four fresh frames not established')","need(len(frames)>=n,'insufficient pairs')")
app=app[:app.index('import array, hashlib, sys')]+app[app.index('PIX_FMT=PIX_FMT_SBGGR10;'):]
app=once(app,";print('PAIR_QUEUED',seq,i,flush=True)","")
app=once(app,'os.close(kfd);os.close(heap)','slot.close();slotfile.close();os.close(kfd);os.close(heap)')
app=once(app,"if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or not CAN_REQUEUE()):break","if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or (CAP_DIR.parent/'stop').exists() or not CAN_REQUEUE()):break")
compile(app,'live','exec')
body=once(body,'FINITE='+repr(child),'FINITE='+repr(app.encode()))
body=once(body,"meta['vc_indices']==list(range(4)) and len(meta['frames'])==4 and len({f['pixel_sha256'] for f in meta['frames']})==4","meta['vc_indices']==list(range(len(meta['frames']))) and 4<=len(meta['frames'])<=600")
body=once(body,"mon.last>=2444","mon.last>=2624")
body=body[:body.index("        for i,f in enumerate(meta['frames']):")]+"""        need(all(v['sequence']==i and v['buffer']==i%4 for i,v in enumerate(meta['frames'])),'queue generation')
        header=json.dumps([{k:v[k] for k in ('sequence','dma','stamp','flags','bytesused')} for v in meta['frames']]).encode()
        with (out/'timing.json').open('xb') as f:f.write(header)
        os.chown(out/'timing.json',0,1000);os.chmod(out/'timing.json',0o640)
        print('OV_GUI_LIVE_DRAIN_OK',flush=True)
"""+body[body.index('    finally:mon.close()'):]
body=once(body,"self.old=split(P('/run/e850-platform-startup.kmsg').read_bytes())","self.old=split(P('/run/e850-ov-display-a91ec5d05a8f/kernel.kmsg').read_bytes())")
body=once(body,'mon=Monitor(s,stage)',"""identity('/run/e850-ov-display-a91ec5d05a8f/kernel.kmsg',[220695,'15e9bc4308dfcb4b50612e98e8b7db2de762d891ab64ecf6bb1c33caf62d74cb'])
    mon=Monitor(s,stage)""")
body=body.replace('<=44000','<76000').replace("27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'","27692,'cc3f343017416348b1e5269202f3b96228692c8f0e9cb1989d47bc16d035b03d'")
body=once(body,"mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid));time.sleep(.1)", """mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid))
            if finite and select.select([control],[],[],0)[0] and not (stage/'stop').exists():
                (stage/'stop').touch(exist_ok=False)
            time.sleep(.05)""")
body=once(body,"def main():\n    import pwd","""import socket,struct,select
def main():
    global control
    import pwd""")
body=once(body,"    mon=Monitor(s,stage)", """    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
        target=stage/'preview.sock'
        server.bind(str(target))
        os.chown(target,0,1000);os.chmod(target,0o660)
        server.listen(1);server.settimeout(85)
        os.chown(stage,0,1000);os.chmod(stage,0o710)
        print('OV_GUI_ICON_READY',flush=True)
        control,_=server.accept()
        need(struct.unpack('3i',control.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]==1000,'peer')
    mon=Monitor(s,stage)""")
body=body[:body.index("        command(['python3','-I','-c',QUERY")]+"""        idle(s);mon.guard()
        before=len(mon.messages)
        need(not select.select([control],[],[],0)[0],'viewer closed')
        print('OV_GUI_STREAM_REQUEST',flush=True)
"""+body[body.index("        out=stage/'cycle'"):]
body=once(body,"        need(overlap==0,'CSI overlap')","""        need(overlap==0,'CSI overlap')
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,"class Monitor:","peaks=[]\nclass Monitor:")
body=once(body,";self.s.temps()",";peaks.append(max(self.s.temps().values()))")
assert '44000' not in body and '55000' not in body and 'raw_metrics' in app and 'sha256' not in app
compile(body,'combined','exec')
raw=body.encode()
print('live child',len(app),hashlib.sha256(app.encode()).hexdigest())
assert 'RENDER(' not in app
assert app.count('vc.qbuf(i);ldr.qbuf(i)')==1 and app.count('publish(b,seq,m)')==1
assert app.index('raw_metrics(b);m.update')<app.index('publish(b,seq,m)')<app.index("print('SENSOR_STREAMOFF_RC0'")
assert raw.count(b'OV_GUI_LIVE_DRAIN_OK')==1 and b'frame_{i}.raw' not in raw
g={}
exec(rule,g)
f=g['raw_pair']
k=(Path.home()/'.local/share/e850-evidence/e850-ov-gui-w461butj/kernel.kmsg').read_bytes()
assert hashlib.sha256(k).hexdigest()=='15e9bc4308dfcb4b50612e98e8b7db2de762d891ab64ecf6bb1c33caf62d74cb'
rows={int(n):s.decode() for n,s in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',k)}
prev,expected=0,1
for a,b in ((2553,2590),(2591,2594),(2595,2598),(2599,2603)):
 rec=[rows[i] for i in range(a,b+1)]
 assert f(rec[:-1],prev,expected) is None
 prev,expected=f(rec,prev,expected)
 assert rows[b].startswith('[@][0][CSI1][VC0][F'+str(prev+1)+']')
print(prev,expected)
msg=[rows[i] for i in range(2591,2595)]
for r in [msg[1:],msg*2,msg[:1]+msg[2:],msg+[rows[2593]],['CSIS overflow'],['no Shot'],['interrupt lost'],['shot mismatch(6, 2)']]+[[v.replace(a,b) for v in msg] for a,b in [('6 != 2','6 != 5'),('G:SS1','G:SS0'),('6 > 5','6 > 4'),('F6','F8'),('F7','F5'),('0/1/0','0/2/0'),('CSI1','CSI2')]]:
 try:f(r,3,2)
 except RuntimeError:pass
 else:raise AssertionError(r)
print('PAIR 4+15')

import struct,array,signal,select,fcntl,time,io,tempfile
from contextlib import redirect_stdout
from unittest.mock import patch
source=Path('tools/functional-acceptance/test-color-live-trial-local.py').read_text()
mock=source[source.index('def cycle('):source.index('    def render(b):')]
mock+=source[source.index('    def poll(r,w,x,t):'):source.index('    old=signal.getsignal')]
mock+=r'''
    import ast
    deferred=False
    node=next(t for t in ast.parse(app).body if isinstance(t,ast.ClassDef) and t.name=='Node')
    lines=app.splitlines(True)
    body=''.join(lines[:node.lineno-1]+lines[node.end_lineno:])
    body=body.replace("heap=os.open('/dev/dma_heap/system-uncached',os.O_RDWR)","heap=9999").replace("kfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)","kfd=9998").replace('os.lseek(kfd,0,2)','')
    body=body.replace('MAX_FRAMES=600','MAX_FRAMES=8')
    if problem=='timeout':body=body.replace('time.monotonic()<end','time.monotonic()+9<end')
    def check():
        scope['configured']=True
        if problem=='monitor' and seq==2:raise RuntimeError('monitor')
    def complete(batch,previous,expected):
        assert not pending
        return previous+3,expected+1
    body=body.replace('    ldr=Node(', '    CHECK=check;raw_pair=complete\n    ldr=Node(')
    scope={'Node':Node,'check':check,'complete':complete}
    old=signal.getsignal(signal.SIGTERM)
    with tempfile.TemporaryDirectory() as td:
        realclose=os.close
        with patch.object(fcntl,'ioctl',lambda *a:0),patch.object(select,'select',poll),patch.object(os,'close',lambda fd:closed.append(fd)),patch.object(os,'fchmod'),patch.object(os,'fchown'),patch.object(os,'chmod'),patch.object(os,'chown'),patch.object(sys,'argv',['finite.py',td]),redirect_stdout(io.StringIO()):
            try:exec(compile(body,'mock','exec'),scope)
            except SystemExit as ex:rc=ex.code
        signal.signal(signal.SIGTERM,old)
        result=json.loads((Path(td)/'cycle.json').read_text())
        good=problem in (None,'vc-first','leader-first')
        assert rc==int(not good) and len(stream)==4 and len(closed)==36,(problem,rc,result['errors'],len(closed))
        if good:
            assert len(returns)==16 and len(queued)==16 and len(result['frames'])==8
            assert struct.unpack('<Q',(Path(td)/'latest').read_bytes()[:8])[0]==8
        print('OK',problem)
'''
exec(mock)
for problem in [None,'vc-first','leader-first','flag','tail','marker','timeout','index','monitor','streamoff','interrupt']:cycle(8,True,problem)
PY
```

### 일반 사용자 뷰어 전송과 합성 색 입력

WSL Ubuntu · SHA256 `14346562ae46ca36ed0c7504ad211dab2acc39b8b455cf3d6409109b4a8f236b`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
test "$(id -u)" = 1000
test "$(cat /sys/class/net/wlan0/carrier)" = 1
test "$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)" = suspended
test -d "$HOME/Desktop"
test ! -e "$HOME/Desktop/OV5647.desktop"
command -v gio >/dev/null
umask 077
mkdir ov-84a2d12bdbb7
cd ov-84a2d12bdbb7
cat > e850-preview.py
test "$(sha256sum e850-preview.py|cut -c1-64)" = e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814
OPENBLAS_NUM_THREADS=1 python3 -I - <<'BENCH'
import numpy as np,runpy,time
app=runpy.run_path('e850-preview.py')['BayerPreview']()
data=np.tile(np.array([[200,500],[500,800]],dtype='<u2'),(240,320)).tobytes()
t0=time.monotonic()
for i in range(62):
 b=app.convert(data)
 assert b.startswith(b'P6\n320 240\n255\n') and len(b)==230415
 assert max(b[-3:])-min(b[-3:])<=1
print('NUMPY62_MS',round(1000*(time.monotonic()-t0),1))
for value in [bytes(614400),data[1:],b'\xff\xff'+data[2:]]:
 try:app.convert(value)
 except ValueError:pass
 else:raise AssertionError
BENCH
echo PREPARED
'''
subprocess.run(['sh','-n'],input=setup,text=True,check=True)
compile(setup.split("<<'BENCH'\n")[1].split('\nBENCH')[0],'bench','exec')
if sys.argv[2]=='dry':sys.exit()
r=subprocess.run(ssh(setup),input=src,capture_output=True,timeout=35)
print(r.returncode,r.stdout[:180],r.stderr[:240])
assert not r.returncode and r.stdout.endswith(b'PREPARED\n')
PY
```

### 준비 단계의 실행 의존성 분류

WSL Ubuntu · SHA256 `bd49ed5f032a564424e8bf02d377b4530d044d482f29eab54a9805096ff626ff`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
echo BASE
for f in "$HOME/Desktop" "$HOME/Desktop/OV5647.desktop" ov-84a2d12bdbb7 /usr/bin/gio /usr/bin/xfce4-terminal /usr/bin/exo-open /usr/bin/xfdesktop /usr/bin/thunar;do if test -e "$f";then echo "present $(basename "$f")";else echo "missing $(basename "$f")";fi;done
cat /sys/class/net/wlan0/carrier /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status
systemctl is-active e850-xfce@e850
'''
r=subprocess.run(ssh(setup),capture_output=True,timeout=20)
print(r.returncode,r.stdout[:360],r.stderr[:135])
PY
```

### GIO 라이브러리와 Xfce 경로 사용

WSL Ubuntu · SHA256 `0de7ec357c64dcc3b6cafc55cce52c9b9ed0da82e7e50e1baf0e2db0dc40901d`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
test "$(id -u)" = 1000
test "$(cat /sys/class/net/wlan0/carrier)" = 1
test "$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status)" = suspended
test -d "$HOME/Desktop"
test ! -e "$HOME/Desktop/OV5647.desktop"
test -x /usr/bin/exo-open
test -f /usr/lib/aarch64-linux-gnu/libgio-2.0.so.0
umask 077
mkdir ov-84a2d12bdbb7
cd ov-84a2d12bdbb7
cat > e850-preview.py
test "$(sha256sum e850-preview.py|cut -c1-64)" = e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814
OPENBLAS_NUM_THREADS=1 python3 -I - <<'BENCH'
import numpy as np,runpy,time
app=runpy.run_path('e850-preview.py')['BayerPreview']()
data=np.tile(np.array([[200,500],[500,800]],dtype='<u2'),(240,320)).tobytes()
t0=time.monotonic()
for i in range(62):
 b=app.convert(data)
 assert b.startswith(b'P6\n320 240\n255\n') and len(b)==230415
 assert max(b[-3:])-min(b[-3:])<=1
print('NUMPY62_MS',round(1000*(time.monotonic()-t0),1))
for value in [bytes(614400),data[1:],b'\xff\xff'+data[2:]]:
 try:app.convert(value)
 except ValueError:pass
 else:raise AssertionError
BENCH
echo PREPARED
'''
subprocess.run(['sh','-n'],input=setup,text=True,check=True)
compile(setup.split("<<'BENCH'\n")[1].split('\nBENCH')[0],'bench','exec')
if sys.argv[2]=='dry':sys.exit()
r=subprocess.run(ssh(setup),input=src,capture_output=True,timeout=35)
print(r.returncode,r.stdout[:180],r.stderr[:240])
assert not r.returncode and r.stdout.endswith(b'PREPARED\n')
PY
```

### ACM으로 유한 수신기 배치와 Xfce 요청 대기

WSL Ubuntu · SHA256 `2bf17f428ebf93b416e401d13a58b9a2c62b3e42afabf43e92c4772fb04314d6`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='84a2d12bdbb7'
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import ast,hashlib
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-ov-acceptance-_31n2nqw/capture-target.py')
src=p.read_bytes()
print(len(src),hashlib.sha256(src).hexdigest())
fin=next(n.value.value for n in ast.parse(src).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FINITE')
assert hashlib.sha256(fin).hexdigest()=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
assert hashlib.sha256(src).hexdigest()=='9cd89836290bf45308c77738b1bbf24520f77efca1e612f514ac0f4bb0899d54'
import types,base64,gzip
core=Path('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(core.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ov=runpy.run_path(str(core))
def once(a,b,c):
 assert a.count(b)==1
 return a.replace(b,c)
child=ov['deferred_finite'](types.SimpleNamespace(once=once),fin)
source=src.decode()
body=source[source.index('EXTRA_FAULT='):source.index('def main():')]
body=once(body,"s.state(False);s.trial_preflight();","s.state(False);s.dt_preflight();")
body=once(body,'/run/e850-residual-ov-startup.kmsg','/run/e850-platform-startup.kmsg')
body=once(body,"self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT,re.I)",r"""self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT+r'|SysMMU.*(?:PAGE FAULT|fault)|DMA.*(?:page fault|ownership)|CSIS.*(?:overflow|CRC error|ECC error)|EXT4-fs error|I/O error|Lost (?:start|end)|DTP detected',re.I)""")
body=once(body,'self.s.temps()',"""self.s.temps()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/class/udc/13600000.dwc3/state')=='configured' and read('/sys/class/net/wlan0/carrier')=='1','Storage/ACM/WLAN')""")
body=once(body,"            except BlockingIOError:break","""            except BrokenPipeError:
                need(not self.overlap and self.last==len(self.old)-1,'Lost live kernel records')
                self.live=None
                print('ARCHIVE_RESYNC_BEFORE_ENDPOINT',flush=True)
                continue
            except BlockingIOError:break""")
body+='BOOT_SHA='+repr(boot)+'\nFINITE='+repr(child)+'\n'
body+=r'''
stage=P(__file__).resolve().parent
def main():
    import pwd
    os.umask(0o077)
    need(os.geteuid()==0 and ident(read('/proc/sys/kernel/random/boot_id').encode())[1]==BOOT_SHA,'Boot changed')
    need(stage.parent==P('/run') and stage.stat().st_uid==0 and stage.stat().st_mode&0o777==0o700,'Stage')
    user=pwd.getpwuid(1000)
    need(user.pw_name=='e850' and user.pw_gid==1000,'Desktop user')
    hd=P('/run/e850-isp-service-30854ca3aada/hdmi.py')
    identity(hd,[27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'])
    guard={}
    exec(hd.read_bytes().split(b'rc=1;mon=None\ntry:')[0],guard)
    guard['BOOT']=read('/proc/sys/kernel/random/boot_id')
    guard['state']();guard['check_env']()
    root=P('/opt/e850-isp-4225e64c')
    s=types.ModuleType('verified_startup');s.__file__=str(root/'startup.py');exec(compile((root/'startup.py').read_bytes(),s.__file__,'exec'),s.__dict__)
    need(s.BOOT==guard['BOOT'] and s.PLAN['bootargs']==read('/proc/cmdline'),'Startup')
    s.files();idle(s)
    need(ident(P('/run/e850-platform-startup.kmsg').read_bytes())==[157785,'5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'],'prefix')
    for u in ('e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
        need(subprocess.check_output(['systemctl','is-active',u],text=True).strip()=='active','service '+u)
    mon=Monitor(s,stage)
    try:
        mon.guard()
        need(mon.last>=2444,'log truncated')
        command(['python3','-I','-c',QUERY,'/dev/video102','/dev/video214'],mon,20)
        idle(s);mon.guard()
        need(any('E850_QUERY_ONLY_PM_BALANCED' in x for x in mon.messages),'Query PM')
        before=len(mon.messages)
        print('OV_GUI_QUERY_OK',flush=True)
        limit=time.monotonic()+30;cool=0
        while time.monotonic()<limit:
            mon.guard();t=max(s.temps().values());cool=cool+1 if t<=44000 else 0
            if cool>=5:break
            time.sleep(1)
        need(cool>=5 and max(s.temps().values())<=44000,'temperature margin')
        out=stage/'cycle';out.mkdir()
        finite=stage/'finite.py'
        with finite.open('xb') as fp:fp.write(FINITE)
        identity(finite,ident(FINITE))
        command(['python3','-I',str(finite),str(out)],mon,45,True)
        idle(s);mon.guard();lines=mon.messages[before:];meta=json.loads(read(out/'cycle.json'))
'''
body+='\n'.join(l[4:] for l in source.splitlines()[98:101])+'\n'
body+=r'''
        overlap=sum('start/end overlapped' in x for x in lines)
        mismatch=sum('shot mismatch' in x.lower() for x in lines)
        print('OV_GUI_CAPTURE',len(meta['frames']),overlap,mismatch,mon.last,flush=True)
        need(overlap==0,'CSI overlap')
        for i,f in enumerate(meta['frames']):
            item=out/f'frame_{i}.raw'
            identity(item,[768000,f['sha256']])
            os.chown(item,0,user.pw_gid);os.chmod(item,0o640)
        for p in (out,stage):
            os.chown(p,0,user.pw_gid);os.chmod(p,0o710)
        print('OV_GUI_READY',flush=True)
    finally:mon.close()
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('OV_GUI_STOP',type(e).__name__,str(e)[:120],flush=True)
        sys.exit(1)
'''
compile(body,'worker','exec')
raw=body.encode()
print('wrapper',len(raw),hashlib.sha256(raw).hexdigest(),'finite',len(child),hashlib.sha256(child).hexdigest())
import re
colour=Path('tools/functional-acceptance/e850-color-live-trial.py')
assert hashlib.sha256(colour.read_bytes()).hexdigest()=='c9bb94b297acd1eced4db0e5d6651cc384bfe8adb98d1c5dfa9fdc0bf5618bc0'
cv=runpy.run_path(str(colour))
app=cv['capture_source'](source)
rule=Path('tools/functional-acceptance/e850-ov-raw-pair.py').read_text()
add=r'''
import re
import mmap
MAX_FRAMES=600
LIVE_SECONDS=25
CAP_DIR=Path(sys.argv[1])
slotfile=(CAP_DIR/'latest').open('x+b')
slotfile.truncate(614416)
slot=mmap.mmap(slotfile.fileno(),614416)
os.fchown(slotfile.fileno(),0,1000);os.fchmod(slotfile.fileno(),0o640)
for d in (CAP_DIR,CAP_DIR.parent):
    os.chown(d,0,1000);os.chmod(d,0o710)
def raw_metrics(b):
    need(len(b)==768000 and b[:4096]!=b'\x5a'*4096 and b[614400:]==tail,'DMA marker or tail')
    return {}
tail=bytes(153600)
kfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(kfd,0,2)
last=None
batch=[]
previous=0
expected=1
configured=False
def CHECK():
    global last,configured
    for _ in range(2048):
        try:rec=os.read(kfd,65536)
        except BlockingIOError:break
        note=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',rec)
        need(note and rec.endswith(b'\n') and (last is None or int(note[1])==last+1),'live log gap')
        last=int(note[1])
        line=note[2].decode(errors='replace')
        if line=='[@][0][G:SS1]bufs: 04, init : 1, asyn: 0, skip: 1, sync : 1':configured=True
        need(not any(v in line for v in ('interrupt lost','no Shot','overlapped','is_video_poll is fail','dvfs table is NOT selected','[ERR] NDONE','I/O error','Kernel panic')),'capture log fault')
        batch.append(line)
    else:raise RuntimeError('log bound')
    need(len(batch)<2048,'pair record bound')
def CAN_REQUEUE():
    need(previous and not any(re.search(r'mismatch|bigger than| DMA (on|off) ',x) for x in batch),'extra DMA or counter transition')
    return True
def publish(raw,seq,m):
    global previous,expected
    need(configured,'unexpected topology')

    end=time.monotonic()+0.3
    while True:
        CHECK()
        pair=raw_pair(batch,previous,expected)
        if pair is not None:break
        need(time.monotonic()<end,'unconfirmed DMA off')
        time.sleep(.002)
    previous,expected=pair
    m.update(dma=previous,checks=len(batch),stamp=time.monotonic_ns())
    batch.clear()
    try:fcntl.flock(slotfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        m['skip']=True
        return
    try:
        slot[16:]=raw[:614400]
        struct.pack_into('<QQ',slot,0,seq+1,m['stamp'])
    finally:fcntl.flock(slotfile,fcntl.LOCK_UN)
'''
app=once(app,'out=CAP_DIR;n=4',rule+'\n'+add+'\nout=CAP_DIR;n=4')
app=once(app,"        meta=ldr.bufs[i][-1][1]\n", """        need(seq==len(ldone)==len(vdone)==len(frames),'outstanding ownership')
        meta=ldr.bufs[i][-1][1]
        meta[:]=bytes(len(meta))
        vc.bufs[i][-1][1][:]=bytes(len(vc.bufs[i][-1][1]))
""")
app=once(app,"        CHECK();m['fb_sha256']=RENDER(b);frames.append(m);print('COLOR_FRAME',seq,m['pixel_sha256'],m['fb_sha256'],flush=True)","        CHECK();publish(b,seq,m);frames.append(m)")
app=once(app,'    os.close(heap)','    os.close(kfd);os.close(heap)')
app=once(app,"need(len(frames)>=n and len({f['pixel_sha256'] for f in frames[:n]})==n,'First four fresh frames not established')","need(len(frames)>=n,'insufficient pairs')")
app=app[:app.index('import array, hashlib, sys')]+app[app.index('PIX_FMT=PIX_FMT_SBGGR10;'):]
app=once(app,";print('PAIR_QUEUED',seq,i,flush=True)","")
app=once(app,'os.close(kfd);os.close(heap)','slot.close();slotfile.close();os.close(kfd);os.close(heap)')
app=once(app,"if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or not CAN_REQUEUE()):break","if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or (CAP_DIR.parent/'stop').exists() or not CAN_REQUEUE()):break")
compile(app,'live','exec')
body=once(body,'FINITE='+repr(child),'FINITE='+repr(app.encode()))
body=once(body,"meta['vc_indices']==list(range(4)) and len(meta['frames'])==4 and len({f['pixel_sha256'] for f in meta['frames']})==4","meta['vc_indices']==list(range(len(meta['frames']))) and 4<=len(meta['frames'])<=600")
body=once(body,"mon.last>=2444","mon.last>=2624")
body=body[:body.index("        for i,f in enumerate(meta['frames']):")]+"""        need(all(v['sequence']==i and v['buffer']==i%4 for i,v in enumerate(meta['frames'])),'queue generation')
        header=json.dumps([{k:v[k] for k in ('sequence','dma','stamp','flags','bytesused')} for v in meta['frames']]).encode()
        with (out/'timing.json').open('xb') as f:f.write(header)
        os.chown(out/'timing.json',0,1000);os.chmod(out/'timing.json',0o640)
        print('OV_GUI_LIVE_DRAIN_OK',flush=True)
"""+body[body.index('    finally:mon.close()'):]
body=once(body,"self.old=split(P('/run/e850-platform-startup.kmsg').read_bytes())","self.old=split(P('/run/e850-ov-display-a91ec5d05a8f/kernel.kmsg').read_bytes())")
body=once(body,'mon=Monitor(s,stage)',"""identity('/run/e850-ov-display-a91ec5d05a8f/kernel.kmsg',[220695,'15e9bc4308dfcb4b50612e98e8b7db2de762d891ab64ecf6bb1c33caf62d74cb'])
    mon=Monitor(s,stage)""")
body=body.replace('<=44000','<76000').replace("27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'","27692,'cc3f343017416348b1e5269202f3b96228692c8f0e9cb1989d47bc16d035b03d'")
body=once(body,"mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid));time.sleep(.1)", """mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid))
            if finite and select.select([control],[],[],0)[0] and not (stage/'stop').exists():
                (stage/'stop').touch(exist_ok=False)
            time.sleep(.05)""")
body=once(body,"def main():\n    import pwd","""import socket,struct,select
def main():
    global control
    import pwd""")
body=once(body,"    mon=Monitor(s,stage)", """    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
        target=stage/'preview.sock'
        server.bind(str(target))
        os.chown(target,0,1000);os.chmod(target,0o660)
        server.listen(1);server.settimeout(85)
        os.chown(stage,0,1000);os.chmod(stage,0o710)
        print('OV_GUI_ICON_READY',flush=True)
        control,_=server.accept()
        need(struct.unpack('3i',control.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]==1000,'peer')
    mon=Monitor(s,stage)""")
body=body[:body.index("        command(['python3','-I','-c',QUERY")]+"""        idle(s);mon.guard()
        before=len(mon.messages)
        need(not select.select([control],[],[],0)[0],'viewer closed')
        print('OV_GUI_STREAM_REQUEST',flush=True)
"""+body[body.index("        out=stage/'cycle'"):]
body=once(body,"        need(overlap==0,'CSI overlap')","""        need(overlap==0,'CSI overlap')
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,"class Monitor:","peaks=[]\nclass Monitor:")
body=once(body,";self.s.temps()",";peaks.append(max(self.s.temps().values()))")
assert '44000' not in body and '55000' not in body and 'raw_metrics' in app and 'sha256' not in app
compile(body,'combined','exec')
raw=body.encode()
print('live child',len(app),hashlib.sha256(app.encode()).hexdigest())
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
stage='/run/e850-ov-display-'+token
src=stage+'/display.py'
extra=[f'test "$(findmnt -n -o FSTYPE /run)" = tmpfs && mkdir -m 0700 {stage}']
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-ov-display-{token} --property=RuntimeMaxSec=155 --property=SendSIGKILL=no /usr/bin/python3 -I {src}")
print('target',token,hashlib.sha256(raw).hexdigest())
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

### 바탕화면 아이콘 생성과 같은 항목의 GIO 실행 시험

WSL Ubuntu · SHA256 `5cf663a9e88aa40fa0658f7b30a99d24513ea7e0a4d998163f93374c46febeaa`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
u=$PWD/ov-84a2d12bdbb7
d=/run/e850-ov-display-84a2d12bdbb7
cd "$u"
test "$(sha256sum e850-preview.py|cut -c1-64)" = e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814
umask 077
set -C
for i in $(seq 1 35);do if test -S "$d/preview.sock";then break;fi;sleep .3;done
test -S "$d/preview.sock" || { echo NO_SOCKET; exit 2; }
test "$(stat -c %u:%g:%a "$d/preview.sock")" = 0:1000:660
cat >preview <<'RUN'
#!/bin/sh
set -eu
cd /run/e850-desktop-e850/ov-84a2d12bdbb7
export OPENBLAS_NUM_THREADS=1
exec /usr/bin/python3 -I e850-preview.py --raw-latest /run/e850-ov-display-84a2d12bdbb7/cycle/latest </dev/null >>view.log 2>&1
RUN
chmod 700 preview
icon="$HOME/Desktop/OV5647.desktop"
cat >"$icon" <<'DESK'
[Desktop Entry]
Type=Application
Name=OV5647 Camera
Comment=Live color preview
Icon=camera-photo
Exec=/run/e850-desktop-e850/ov-84a2d12bdbb7/preview
Terminal=false
StartupNotify=false
DESK
chmod 700 "$icon"
setsid -f python3 -I - "$icon" >launch.log 2>&1 <<'GO'
import ctypes as c,sys,os
g=c.CDLL('libgio-2.0.so.0')
new=g.g_desktop_app_info_new_from_filename
new.argtypes=[c.c_char_p];new.restype=c.c_void_p
app=new(os.fsencode(sys.argv[1]))
launch=g.g_app_info_launch
launch.argtypes=[c.c_void_p]*4;launch.restype=c.c_int
assert app and launch(app,None,None,None)
GO
for i in $(seq 1 50);do
 if grep -q '^WATCH_READY' view.log 2>/dev/null;then echo WATCH_READY;exit 0;fi
 sleep .15
done
tail -4 launch.log view.log
exit 3
'''
subprocess.run(['sh','-n'],input=setup,text=True,check=True)
compile(setup.split("<<'GO'\n")[1].split('\nGO')[0],'desktop','exec')
if sys.argv[2]=='dry':print('DESKTOP_DRY_OK');sys.exit()
r=subprocess.run(ssh(setup),capture_output=True,timeout=28)
print('DESKTOP',r.returncode,r.stdout[:300],r.stderr[:170],flush=True)
if r.returncode:sys.exit(1)
d=Path(tempfile.mkdtemp(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-xfce-live-'))
print(d.name,flush=True)
job=cmd.split('for t in')[0]+r'''
for i in $(seq 1 38);do
 if grep -q '^SHOW ' ov-84a2d12bdbb7/view.log;then exec python3 -I -;fi
 sleep .2
done
exit 2
'''
r=subprocess.run(ssh(job),input=capture.encode(),capture_output=True,timeout=26)
if r.returncode==0 and r.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
 (d/'screen.png').write_bytes(r.stdout)
 print('SCREEN',len(r.stdout),hashlib.sha256(r.stdout).hexdigest(),flush=True)
else:print('NO_SCREEN',r.returncode,flush=True)
PY
```

### 실행 결과와 정리 상태 확인

WSL Ubuntu · SHA256 `4fb7d5e7ebc471cc81d5bab99942a258ed729467dfb7b63b917c51442db06084`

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
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-ov-display-84a2d12bdbb7 -o cat --no-pager|grep -E '^OV_GUI|^CAPTURE_ERROR|^FINITE_|^CAMERA_BUFFER|^.*STREAMOFF|^Traceback|Error:|^KMSG_FAULT'|tail -14|cut -c1-125|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=STATUS:$(systemctl is-active e850-ov-display-84a2d12bdbb7||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)","d=/run/e850-ov-display-84a2d12bdbb7;for f in \"$d\"/cycle/latest \"$d\"/cycle/*.json \"$d\"/kernel.kmsg;do if test -f \"$f\";then echo OBS=DATA:$(basename \"$f\"):$(stat -c %s \"$f\"):$(sha256sum \"$f\"|cut -c1-64);fi;done;echo OBS=UDC:$(cat /sys/class/udc/13600000.dwc3/state);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier)"]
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

### 사용자 표시 및 수신 요약 읽기

WSL Ubuntu · SHA256 `99a42947c17e389c7705143e6c980ad4bde3abca6752a1cfdb7fe2965179c616`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
cd ov-84a2d12bdbb7
for i in $(seq 1 24);do
 if grep -qE '^HOLD|DISPLAY_ERROR|Traceback' view.log;then break;fi
 sleep .4
done
cat view.log
echo '!SUMMARY'
if test -r /run/e850-ov-display-84a2d12bdbb7/cycle/timing.json;then cat /run/e850-ov-display-84a2d12bdbb7/cycle/timing.json;fi
'''
import json
r=subprocess.run(ssh(setup),capture_output=True,timeout=22)
print('LOG',r.returncode,len(r.stdout),r.stderr[:105])
assert not r.returncode
a,b=r.stdout.split(b'!SUMMARY\n')
print(a[:150],a[-140:])
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-live-summary-',delete=False) as f:
 f.write(r.stdout)
 print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest())
if b:
 rows=json.loads(b)
 print(len(rows),rows[0],rows[-1],(len(rows)-1)*1e9/(rows[-1]['stamp']-rows[0]['stamp']))
 q=[list(map(int,l.split()[1:])) for l in a.splitlines() if l.startswith(b'SHOW ')]
 if len(q)>=2:
  print('display', (q[-1][2]-1)*1e9/(q[-1][3]-q[0][3]))
PY
```

### 실제 중단 로그와 앞선 구간 대조

WSL Ubuntu · SHA256 `67dce39b7a1c4b17ea50f3d45c330153e9ffcd3f424041d7455be26e59276fb3`

```bash
python3 -I - pair live <<'PY'
import runpy,sys,hashlib,subprocess,os,tempfile,re
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/desktop/install-remote.py')
assert hashlib.sha256(Path('tools/desktop/install-remote.py').read_bytes()).hexdigest()=='6c7008f494f3454222cb06a0c2108c5154d8ff0c4994b9c093b79ce447c8374d'
cmd=r'''set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b
f=/run/e850-platform-startup.kmsg
test -f "$f" && test ! -L "$f" && test "$(stat -c %s "$f")" -lt 524288
sha256sum "$f" | cut -c1-64
cat "$f"
printf '\n!RING_START\n'
timeout 9 python3 -I - <<'EOS'
import os,sys,time,errno
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
out=[]
try:
 for i in range(16000):
  try:b=os.read(fd,65536)
  except BlockingIOError:break
  except BrokenPipeError:
   out.append(b'!EPIPE\n')
   continue
  if not b:break
  out.append(b)
 else:raise RuntimeError('limit')
finally:os.close(fd)
v=b''.join(out)
assert 0<len(v)<2097152
sys.stdout.buffer.write(v)
EOS
'''
subprocess.run(['sh','-n'],input=cmd,text=True,check=True)
compile(cmd.split("<<'EOS'\n")[1].split('\nEOS')[0],'board','exec')
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
def number(line):return int(line.split(b',',2)[1])
if sys.argv[2]=='dry':print('SSH',len(cmd));sys.exit()
cfg=m['windows'](type('Win',(),{'POWERSHELL':'powershell.exe'}),r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=22)
assert r.returncode==0 and not r.stderr and r.stdout.count(b'\n!RING_START\n')==1
raw,b=r.stdout.split(b'\n!RING_START\n')
assert raw.split(b'\n',1)[0]==b'5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'
d=Path.home()/'.local/share/e850-evidence/e850-xfce-live-hbancr8m'
with (d/'after.kmsg').open('xb') as f:f.write(b)
print(len(b),hashlib.sha256(b).hexdigest())
a=(d.parent/'e850-ov-gui-w461butj/kernel.kmsg').read_bytes()
rows=split(a)
for c in b.split(b'!EPIPE\n'):
 for r in split(c):
  i=number(r)
  if i<len(rows):assert rows[i]==r
  else:assert i==len(rows);rows.append(r)
m=b''.join(rows)[:327714]
assert hashlib.sha256(m).hexdigest()=='e846317c88a1bc4383cc156864bd823c5c8f863154e1d1dae04a3b8cc788655d'
print(len(rows),len(split(m)))
for r in rows[-52:]:
 msg=r.split(b';',1)[1].split(b'\n',1)[0]
 if re.search(rb'(?i)dma (?:on|off)|mismatch|bigger|shot|overlap|error|stop|suspend|close|WARN|ERR|ov5647|thermal',msg):
  print(number(r),r.split(b',')[2].decode(),re.sub(rb'0x[0-9a-fA-F]{6,}|[0-9a-f]{12,}',b'ADDR',msg)[:115].decode(errors='replace'))
PY
```

### R168 실로그 재생

WSL Ubuntu · SHA256 `930788587897f55be3960a8dbafe10b69a92c96a5e66fd913dbcc5a9ce496b48`

```bash
python3 -I - <<'PY'
from pathlib import Path
import runpy,re,hashlib
d=Path.home()/'.local/share/e850-evidence'
a=(d/'e850-ov-gui-w461butj/kernel.kmsg').read_bytes()
b=(d/'e850-xfce-live-hbancr8m/after.kmsg').read_bytes()
def entries(b):
 return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
rows=entries(a)
for x in [v for part in b.split(b'!EPIPE\n') for v in entries(part)]:
 n=int(x.split(b',',2)[1])
 if n<len(rows):assert rows[n]==x
 else:assert n==len(rows);rows.append(x)
assert hashlib.sha256(b''.join(rows[:3847])).hexdigest()=='e846317c88a1bc4383cc156864bd823c5c8f863154e1d1dae04a3b8cc788655d'
f=runpy.run_path('tools/functional-acceptance/e850-ov-raw-pair.py')['raw_pair']
prev,expect=0,1
batch=[];count=0;first=None
for i,x in enumerate(rows[2625:],2625):
 line=x.split(b';',1)[1].split(b'\n')[0].decode(errors='replace')
 if 'dvfs' in line.lower():print(line[:126])
 batch.append(line)
 if ' DMA off ' in line:
  result=f(batch,prev,expect)
  if result:
   count+=1
   ts=int(x.split(b',')[2])
   if not first:first=ts
   if i==3824:
    assert result==(666,667)
    for bad in [batch[:-1],batch[1:],batch+['CSIS CRC error'],batch+['start/end overlapped'],batch+[line]]:
     try:assert not f(bad,prev,expect)
     except RuntimeError:pass
   prev,expect=result
   batch=[]
assert count==222 and prev==666
print('DMA',count,prev,(count-1)*1e6/(ts-first))
PY
```

### R168 수정 후 수신·정리 모의 시험

WSL Ubuntu · SHA256 `b70055e70e1e3800a581423086cb12a3f32c4a8c4dc3ab6e07e03d09f8b71093`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='3224a9ec4166'
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import ast,hashlib
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-ov-acceptance-_31n2nqw/capture-target.py')
src=p.read_bytes()
print(len(src),hashlib.sha256(src).hexdigest())
fin=next(n.value.value for n in ast.parse(src).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FINITE')
assert hashlib.sha256(fin).hexdigest()=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
assert hashlib.sha256(src).hexdigest()=='9cd89836290bf45308c77738b1bbf24520f77efca1e612f514ac0f4bb0899d54'
import types,base64,gzip
core=Path('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(core.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ov=runpy.run_path(str(core))
def once(a,b,c):
 assert a.count(b)==1
 return a.replace(b,c)
child=ov['deferred_finite'](types.SimpleNamespace(once=once),fin)
source=src.decode()
body=source[source.index('EXTRA_FAULT='):source.index('def main():')]
body=once(body,"s.state(False);s.trial_preflight();","s.state(False);s.dt_preflight();")
body=once(body,'/run/e850-residual-ov-startup.kmsg','/run/e850-platform-startup.kmsg')
body=once(body,"self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT,re.I)",r"""self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT+r'|SysMMU.*(?:PAGE FAULT|fault)|DMA.*(?:page fault|ownership)|CSIS.*(?:overflow|CRC error|ECC error)|EXT4-fs error|I/O error|Lost (?:start|end)|DTP detected',re.I)""")
body=once(body,'self.s.temps()',"""self.s.temps()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/class/udc/13600000.dwc3/state')=='configured' and read('/sys/class/net/wlan0/carrier')=='1','Storage/ACM/WLAN')""")
body=once(body,"            except BlockingIOError:break","""            except BrokenPipeError:
                need(not self.overlap and self.last==len(self.old)-1,'Lost live kernel records')
                self.live=None
                print('ARCHIVE_RESYNC_BEFORE_ENDPOINT',flush=True)
                continue
            except BlockingIOError:break""")
body+='BOOT_SHA='+repr(boot)+'\nFINITE='+repr(child)+'\n'
body+=r'''
stage=P(__file__).resolve().parent
def main():
    import pwd
    os.umask(0o077)
    need(os.geteuid()==0 and ident(read('/proc/sys/kernel/random/boot_id').encode())[1]==BOOT_SHA,'Boot changed')
    need(stage.parent==P('/run') and stage.stat().st_uid==0 and stage.stat().st_mode&0o777==0o700,'Stage')
    user=pwd.getpwuid(1000)
    need(user.pw_name=='e850' and user.pw_gid==1000,'Desktop user')
    hd=P('/run/e850-isp-service-30854ca3aada/hdmi.py')
    identity(hd,[27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'])
    guard={}
    exec(hd.read_bytes().split(b'rc=1;mon=None\ntry:')[0],guard)
    guard['BOOT']=read('/proc/sys/kernel/random/boot_id')
    guard['state']();guard['check_env']()
    root=P('/opt/e850-isp-4225e64c')
    s=types.ModuleType('verified_startup');s.__file__=str(root/'startup.py');exec(compile((root/'startup.py').read_bytes(),s.__file__,'exec'),s.__dict__)
    need(s.BOOT==guard['BOOT'] and s.PLAN['bootargs']==read('/proc/cmdline'),'Startup')
    s.files();idle(s)
    need(ident(P('/run/e850-platform-startup.kmsg').read_bytes())==[157785,'5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'],'prefix')
    for u in ('e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
        need(subprocess.check_output(['systemctl','is-active',u],text=True).strip()=='active','service '+u)
    mon=Monitor(s,stage)
    try:
        mon.guard()
        need(mon.last>=2444,'log truncated')
        command(['python3','-I','-c',QUERY,'/dev/video102','/dev/video214'],mon,20)
        idle(s);mon.guard()
        need(any('E850_QUERY_ONLY_PM_BALANCED' in x for x in mon.messages),'Query PM')
        before=len(mon.messages)
        print('OV_GUI_QUERY_OK',flush=True)
        limit=time.monotonic()+30;cool=0
        while time.monotonic()<limit:
            mon.guard();t=max(s.temps().values());cool=cool+1 if t<=44000 else 0
            if cool>=5:break
            time.sleep(1)
        need(cool>=5 and max(s.temps().values())<=44000,'temperature margin')
        out=stage/'cycle';out.mkdir()
        finite=stage/'finite.py'
        with finite.open('xb') as fp:fp.write(FINITE)
        identity(finite,ident(FINITE))
        command(['python3','-I',str(finite),str(out)],mon,45,True)
        idle(s);mon.guard();lines=mon.messages[before:];meta=json.loads(read(out/'cycle.json'))
'''
body+='\n'.join(l[4:] for l in source.splitlines()[98:101])+'\n'
body+=r'''
        overlap=sum('start/end overlapped' in x for x in lines)
        mismatch=sum('shot mismatch' in x.lower() for x in lines)
        print('OV_GUI_CAPTURE',len(meta['frames']),overlap,mismatch,mon.last,flush=True)
        need(overlap==0,'CSI overlap')
        for i,f in enumerate(meta['frames']):
            item=out/f'frame_{i}.raw'
            identity(item,[768000,f['sha256']])
            os.chown(item,0,user.pw_gid);os.chmod(item,0o640)
        for p in (out,stage):
            os.chown(p,0,user.pw_gid);os.chmod(p,0o710)
        print('OV_GUI_READY',flush=True)
    finally:mon.close()
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('OV_GUI_STOP',type(e).__name__,str(e)[:120],flush=True)
        sys.exit(1)
'''
compile(body,'worker','exec')
raw=body.encode()
print('wrapper',len(raw),hashlib.sha256(raw).hexdigest(),'finite',len(child),hashlib.sha256(child).hexdigest())
import re
colour=Path('tools/functional-acceptance/e850-color-live-trial.py')
assert hashlib.sha256(colour.read_bytes()).hexdigest()=='c9bb94b297acd1eced4db0e5d6651cc384bfe8adb98d1c5dfa9fdc0bf5618bc0'
cv=runpy.run_path(str(colour))
app=cv['capture_source'](source)
rule=Path('tools/functional-acceptance/e850-ov-raw-pair.py').read_text()
add=r'''
import re
import mmap
MAX_FRAMES=600
LIVE_SECONDS=25
CAP_DIR=Path(sys.argv[1])
slotfile=(CAP_DIR/'latest').open('x+b')
slotfile.truncate(614416)
slot=mmap.mmap(slotfile.fileno(),614416)
os.fchown(slotfile.fileno(),0,1000);os.fchmod(slotfile.fileno(),0o640)
for d in (CAP_DIR,CAP_DIR.parent):
    os.chown(d,0,1000);os.chmod(d,0o710)
def raw_metrics(b):
    need(len(b)==768000 and b[:4096]!=b'\x5a'*4096 and b[614400:]==tail,'DMA marker or tail')
    return {}
tail=bytes(153600)
kfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(kfd,0,2)
last=None
batch=[]
previous=0
expected=1
configured=False
def CHECK():
    global last,configured
    for _ in range(2048):
        try:rec=os.read(kfd,65536)
        except BlockingIOError:break
        note=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',rec)
        need(note and rec.endswith(b'\n') and (last is None or int(note[1])==last+1),'live log gap')
        last=int(note[1])
        line=note[2].decode(errors='replace')
        if line=='[@][0][G:SS1]bufs: 04, init : 1, asyn: 0, skip: 1, sync : 1':configured=True
        need(not any(v in line for v in ('interrupt lost','no Shot','overlapped','is_video_poll is fail','dvfs table is NOT selected','[ERR] NDONE','I/O error','Kernel panic')),'capture log fault')
        batch.append(line)
    else:raise RuntimeError('log bound')
    need(len(batch)<2048,'pair record bound')
def CAN_REQUEUE():
    need(previous and not any(re.search(r'mismatch|bigger than| DMA (on|off) ',x) for x in batch),'extra DMA or counter transition')
    return True
def publish(raw,seq,m):
    global previous,expected
    need(configured,'unexpected topology')

    end=time.monotonic()+0.3
    while True:
        CHECK()
        pair=raw_pair(batch,previous,expected)
        if pair is not None:break
        need(time.monotonic()<end,'unconfirmed DMA off')
        time.sleep(.002)
    previous,expected=pair
    m.update(dma=previous,checks=len(batch),stamp=time.monotonic_ns())
    batch.clear()
    try:fcntl.flock(slotfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        m['skip']=True
        return
    try:
        slot[16:]=raw[:614400]
        struct.pack_into('<QQ',slot,0,seq+1,m['stamp'])
    finally:fcntl.flock(slotfile,fcntl.LOCK_UN)
'''
app=once(app,'out=CAP_DIR;n=4',rule+'\n'+add+'\nout=CAP_DIR;n=4')
app=once(app,"        meta=ldr.bufs[i][-1][1]\n", """        need(seq==len(ldone)==len(vdone)==len(frames),'outstanding ownership')
        meta=ldr.bufs[i][-1][1]
        meta[:]=bytes(len(meta))
        vc.bufs[i][-1][1][:]=bytes(len(vc.bufs[i][-1][1]))
""")
app=once(app,"        CHECK();m['fb_sha256']=RENDER(b);frames.append(m);print('COLOR_FRAME',seq,m['pixel_sha256'],m['fb_sha256'],flush=True)","        CHECK();publish(b,seq,m);frames.append(m)")
app=once(app,'    os.close(heap)','    os.close(kfd);os.close(heap)')
app=once(app,"need(len(frames)>=n and len({f['pixel_sha256'] for f in frames[:n]})==n,'First four fresh frames not established')","need(len(frames)>=n,'insufficient pairs')")
app=app[:app.index('import array, hashlib, sys')]+app[app.index('PIX_FMT=PIX_FMT_SBGGR10;'):]
app=once(app,";print('PAIR_QUEUED',seq,i,flush=True)","")
app=once(app,'os.close(kfd);os.close(heap)','slot.close();slotfile.close();os.close(kfd);os.close(heap)')
app=once(app,"if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or not CAN_REQUEUE()):break","if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or (CAP_DIR.parent/'stop').exists() or not CAN_REQUEUE()):break")
compile(app,'live','exec')
body=once(body,'FINITE='+repr(child),'FINITE='+repr(app.encode()))
body=once(body,"meta['vc_indices']==list(range(4)) and len(meta['frames'])==4 and len({f['pixel_sha256'] for f in meta['frames']})==4","meta['vc_indices']==list(range(len(meta['frames']))) and 4<=len(meta['frames'])<=600")
body=once(body,"mon.last>=2444","mon.last>=3846")
body=body[:body.index("        for i,f in enumerate(meta['frames']):")]+"""        need(all(v['sequence']==i and v['buffer']==i%4 for i,v in enumerate(meta['frames'])),'queue generation')
        header=json.dumps([{k:v[k] for k in ('sequence','dma','stamp','flags','bytesused')} for v in meta['frames']]).encode()
        with (out/'timing.json').open('xb') as f:f.write(header)
        os.chown(out/'timing.json',0,1000);os.chmod(out/'timing.json',0o640)
        print('OV_GUI_LIVE_DRAIN_OK',flush=True)
"""+body[body.index('    finally:mon.close()'):]
body=once(body,"self.old=split(P('/run/e850-platform-startup.kmsg').read_bytes())","self.old=split(P('/run/e850-ov-display-84a2d12bdbb7/kernel.kmsg').read_bytes())")
body=once(body,'mon=Monitor(s,stage)',"""identity('/run/e850-ov-display-84a2d12bdbb7/kernel.kmsg',[327714,'e846317c88a1bc4383cc156864bd823c5c8f863154e1d1dae04a3b8cc788655d'])
    mon=Monitor(s,stage)""")
body=body.replace('<=44000','<76000').replace("27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'","27692,'cc3f343017416348b1e5269202f3b96228692c8f0e9cb1989d47bc16d035b03d'")
body=once(body,"mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid));time.sleep(.1)", """mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid))
            if finite and select.select([control],[],[],0)[0] and not (stage/'stop').exists():
                (stage/'stop').touch(exist_ok=False)
            time.sleep(.05)""")
body=once(body,"def main():\n    import pwd","""import socket,struct,select
def main():
    global control
    import pwd""")
body=once(body,"    mon=Monitor(s,stage)", """    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
        target=stage/'preview.sock'
        server.bind(str(target))
        os.chown(target,0,1000);os.chmod(target,0o660)
        server.listen(1);server.settimeout(85)
        os.chown(stage,0,1000);os.chmod(stage,0o710)
        print('OV_GUI_ICON_READY',flush=True)
        control,_=server.accept()
        need(struct.unpack('3i',control.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]==1000,'peer')
    mon=Monitor(s,stage)""")
body=body[:body.index("        command(['python3','-I','-c',QUERY")]+"""        idle(s);mon.guard()
        before=len(mon.messages)
        need(not select.select([control],[],[],0)[0],'viewer closed')
        print('OV_GUI_STREAM_REQUEST',flush=True)
"""+body[body.index("        out=stage/'cycle'"):]
body=once(body,"        need(overlap==0,'CSI overlap')","""        need(overlap==0,'CSI overlap')
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,"class Monitor:","peaks=[]\nclass Monitor:")
body=once(body,";self.s.temps()",";peaks.append(max(self.s.temps().values()))")
body=once(body,'peaks=[]',"""peaks=[]
freqs=[]
paths=sorted(P('/sys/class/devfreq').glob('*/cur_freq'))
def clocks(phase):
    vals=[]
    for p in paths:
        try:vals.append(int(read(p)))
        except (OSError,ValueError):vals.append(None)
    freqs.append([phase,time.monotonic_ns(),max(peaks[-1:]),vals])""")
body=once(body,"            time.sleep(.05)","""            if finite and time.monotonic_ns()-freqs[-1][1]>250000000:clocks('live')
            time.sleep(.05)""")
body=once(body,"        print('OV_GUI_STREAM_REQUEST',flush=True)","        clocks('idle');print('OV_GUI_STREAM_REQUEST',flush=True)")
body=once(body,"        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)","""        clocks('suspended')
        with (out/'clocks.json').open('x') as fp:json.dump(dict(names=[p.parent.name for p in paths],samples=freqs),fp)
        os.chown(out/'clocks.json',0,1000);os.chmod(out/'clocks.json',0o640)
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
assert '44000' not in body and '55000' not in body and 'raw_metrics' in app and 'sha256' not in app
compile(body,'combined','exec')
raw=body.encode()
print('live child',len(app),hashlib.sha256(app.encode()).hexdigest())
assert 'RENDER(' not in app
assert app.count('vc.qbuf(i);ldr.qbuf(i)')==1 and app.count('publish(b,seq,m)')==1
assert app.index('raw_metrics(b);m.update')<app.index('publish(b,seq,m)')<app.index("print('SENSOR_STREAMOFF_RC0'")
assert raw.count(b'OV_GUI_LIVE_DRAIN_OK')==1 and b'frame_{i}.raw' not in raw
g={}
exec(rule,g)
f=g['raw_pair']
k=(Path.home()/'.local/share/e850-evidence/e850-ov-gui-w461butj/kernel.kmsg').read_bytes()
assert hashlib.sha256(k).hexdigest()=='15e9bc4308dfcb4b50612e98e8b7db2de762d891ab64ecf6bb1c33caf62d74cb'
rows={int(n):s.decode() for n,s in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',k)}
prev,expected=0,1
for a,b in ((2553,2590),(2591,2594),(2595,2598),(2599,2603)):
 rec=[rows[i] for i in range(a,b+1)]
 assert f(rec[:-1],prev,expected) is None
 prev,expected=f(rec,prev,expected)
 assert rows[b].startswith('[@][0][CSI1][VC0][F'+str(prev+1)+']')
print(prev,expected)
msg=[rows[i] for i in range(2591,2595)]
for r in [msg[1:],msg*2,msg[:1]+[msg[1],msg[1]]+msg[2:],msg+[rows[2593]],['CSIS overflow'],['no Shot'],['interrupt lost'],['shot mismatch(6, 2)']]+[[v.replace(a,b) for v in msg] for a,b in [('6 != 2','6 != 5'),('G:SS1','G:SS0'),('6 > 5','6 > 4'),('F6','F8'),('F7','F5'),('0/1/0','0/2/0'),('CSI1','CSI2')]]:
 try:f(r,3,2)
 except RuntimeError:pass
 else:raise AssertionError(r)
print('PAIR 4+15')

import struct,array,signal,select,fcntl,time,io,tempfile
from contextlib import redirect_stdout
from unittest.mock import patch
source=Path('tools/functional-acceptance/test-color-live-trial-local.py').read_text()
mock=source[source.index('def cycle('):source.index('    def render(b):')]
mock+=source[source.index('    def poll(r,w,x,t):'):source.index('    old=signal.getsignal')]
mock+=r'''
    import ast
    deferred=False
    node=next(t for t in ast.parse(app).body if isinstance(t,ast.ClassDef) and t.name=='Node')
    lines=app.splitlines(True)
    body=''.join(lines[:node.lineno-1]+lines[node.end_lineno:])
    body=body.replace("heap=os.open('/dev/dma_heap/system-uncached',os.O_RDWR)","heap=9999").replace("kfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)","kfd=9998").replace('os.lseek(kfd,0,2)','')
    body=body.replace('MAX_FRAMES=600','MAX_FRAMES=8')
    if problem=='timeout':body=body.replace('time.monotonic()<end','time.monotonic()+9<end')
    def check():
        scope['configured']=True
        if problem=='monitor' and seq==2:raise RuntimeError('monitor')
    def complete(batch,previous,expected):
        assert not pending
        return previous+3,expected+1
    body=body.replace('    ldr=Node(', '    CHECK=check;raw_pair=complete\n    ldr=Node(')
    scope={'Node':Node,'check':check,'complete':complete}
    old=signal.getsignal(signal.SIGTERM)
    with tempfile.TemporaryDirectory() as td:
        realclose=os.close
        with patch.object(fcntl,'ioctl',lambda *a:0),patch.object(select,'select',poll),patch.object(os,'close',lambda fd:closed.append(fd)),patch.object(os,'fchmod'),patch.object(os,'fchown'),patch.object(os,'chmod'),patch.object(os,'chown'),patch.object(sys,'argv',['finite.py',td]),redirect_stdout(io.StringIO()):
            try:exec(compile(body,'mock','exec'),scope)
            except SystemExit as ex:rc=ex.code
        signal.signal(signal.SIGTERM,old)
        result=json.loads((Path(td)/'cycle.json').read_text())
        good=problem in (None,'vc-first','leader-first')
        assert rc==int(not good) and len(stream)==4 and len(closed)==36,(problem,rc,result['errors'],len(closed))
        if good:
            assert len(returns)==16 and len(queued)==16 and len(result['frames'])==8
            assert struct.unpack('<Q',(Path(td)/'latest').read_bytes()[:8])[0]==8
        print('OK',problem)
'''
exec(mock)
for problem in [None,'vc-first','leader-first','flag','tail','marker','timeout','index','monitor','streamoff','interrupt']:cycle(8,True,problem)
PY
```

### R168 수정 후 devfreq와 온도 기록

WSL Ubuntu · SHA256 `6a23b9072d6fe85f7429beaaa1cc83979e63a233abfb2b2eb9f0d3486695c07a`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='3224a9ec4166'
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import ast,hashlib
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-ov-acceptance-_31n2nqw/capture-target.py')
src=p.read_bytes()
print(len(src),hashlib.sha256(src).hexdigest())
fin=next(n.value.value for n in ast.parse(src).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FINITE')
assert hashlib.sha256(fin).hexdigest()=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
assert hashlib.sha256(src).hexdigest()=='9cd89836290bf45308c77738b1bbf24520f77efca1e612f514ac0f4bb0899d54'
import types,base64,gzip
core=Path('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(core.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ov=runpy.run_path(str(core))
def once(a,b,c):
 assert a.count(b)==1
 return a.replace(b,c)
child=ov['deferred_finite'](types.SimpleNamespace(once=once),fin)
source=src.decode()
body=source[source.index('EXTRA_FAULT='):source.index('def main():')]
body=once(body,"s.state(False);s.trial_preflight();","s.state(False);s.dt_preflight();")
body=once(body,'/run/e850-residual-ov-startup.kmsg','/run/e850-platform-startup.kmsg')
body=once(body,"self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT,re.I)",r"""self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT+r'|SysMMU.*(?:PAGE FAULT|fault)|DMA.*(?:page fault|ownership)|CSIS.*(?:overflow|CRC error|ECC error)|EXT4-fs error|I/O error|Lost (?:start|end)|DTP detected',re.I)""")
body=once(body,'self.s.temps()',"""self.s.temps()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/class/udc/13600000.dwc3/state')=='configured' and read('/sys/class/net/wlan0/carrier')=='1','Storage/ACM/WLAN')""")
body=once(body,"            except BlockingIOError:break","""            except BrokenPipeError:
                need(not self.overlap and self.last==len(self.old)-1,'Lost live kernel records')
                self.live=None
                print('ARCHIVE_RESYNC_BEFORE_ENDPOINT',flush=True)
                continue
            except BlockingIOError:break""")
body+='BOOT_SHA='+repr(boot)+'\nFINITE='+repr(child)+'\n'
body+=r'''
stage=P(__file__).resolve().parent
def main():
    import pwd
    os.umask(0o077)
    need(os.geteuid()==0 and ident(read('/proc/sys/kernel/random/boot_id').encode())[1]==BOOT_SHA,'Boot changed')
    need(stage.parent==P('/run') and stage.stat().st_uid==0 and stage.stat().st_mode&0o777==0o700,'Stage')
    user=pwd.getpwuid(1000)
    need(user.pw_name=='e850' and user.pw_gid==1000,'Desktop user')
    hd=P('/run/e850-isp-service-30854ca3aada/hdmi.py')
    identity(hd,[27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'])
    guard={}
    exec(hd.read_bytes().split(b'rc=1;mon=None\ntry:')[0],guard)
    guard['BOOT']=read('/proc/sys/kernel/random/boot_id')
    guard['state']();guard['check_env']()
    root=P('/opt/e850-isp-4225e64c')
    s=types.ModuleType('verified_startup');s.__file__=str(root/'startup.py');exec(compile((root/'startup.py').read_bytes(),s.__file__,'exec'),s.__dict__)
    need(s.BOOT==guard['BOOT'] and s.PLAN['bootargs']==read('/proc/cmdline'),'Startup')
    s.files();idle(s)
    need(ident(P('/run/e850-platform-startup.kmsg').read_bytes())==[157785,'5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'],'prefix')
    for u in ('e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
        need(subprocess.check_output(['systemctl','is-active',u],text=True).strip()=='active','service '+u)
    mon=Monitor(s,stage)
    try:
        mon.guard()
        need(mon.last>=2444,'log truncated')
        command(['python3','-I','-c',QUERY,'/dev/video102','/dev/video214'],mon,20)
        idle(s);mon.guard()
        need(any('E850_QUERY_ONLY_PM_BALANCED' in x for x in mon.messages),'Query PM')
        before=len(mon.messages)
        print('OV_GUI_QUERY_OK',flush=True)
        limit=time.monotonic()+30;cool=0
        while time.monotonic()<limit:
            mon.guard();t=max(s.temps().values());cool=cool+1 if t<=44000 else 0
            if cool>=5:break
            time.sleep(1)
        need(cool>=5 and max(s.temps().values())<=44000,'temperature margin')
        out=stage/'cycle';out.mkdir()
        finite=stage/'finite.py'
        with finite.open('xb') as fp:fp.write(FINITE)
        identity(finite,ident(FINITE))
        command(['python3','-I',str(finite),str(out)],mon,45,True)
        idle(s);mon.guard();lines=mon.messages[before:];meta=json.loads(read(out/'cycle.json'))
'''
body+='\n'.join(l[4:] for l in source.splitlines()[98:101])+'\n'
body+=r'''
        overlap=sum('start/end overlapped' in x for x in lines)
        mismatch=sum('shot mismatch' in x.lower() for x in lines)
        print('OV_GUI_CAPTURE',len(meta['frames']),overlap,mismatch,mon.last,flush=True)
        need(overlap==0,'CSI overlap')
        for i,f in enumerate(meta['frames']):
            item=out/f'frame_{i}.raw'
            identity(item,[768000,f['sha256']])
            os.chown(item,0,user.pw_gid);os.chmod(item,0o640)
        for p in (out,stage):
            os.chown(p,0,user.pw_gid);os.chmod(p,0o710)
        print('OV_GUI_READY',flush=True)
    finally:mon.close()
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('OV_GUI_STOP',type(e).__name__,str(e)[:120],flush=True)
        sys.exit(1)
'''
compile(body,'worker','exec')
raw=body.encode()
print('wrapper',len(raw),hashlib.sha256(raw).hexdigest(),'finite',len(child),hashlib.sha256(child).hexdigest())
import re
colour=Path('tools/functional-acceptance/e850-color-live-trial.py')
assert hashlib.sha256(colour.read_bytes()).hexdigest()=='c9bb94b297acd1eced4db0e5d6651cc384bfe8adb98d1c5dfa9fdc0bf5618bc0'
cv=runpy.run_path(str(colour))
app=cv['capture_source'](source)
rule=Path('tools/functional-acceptance/e850-ov-raw-pair.py').read_text()
add=r'''
import re
import mmap
MAX_FRAMES=600
LIVE_SECONDS=25
CAP_DIR=Path(sys.argv[1])
slotfile=(CAP_DIR/'latest').open('x+b')
slotfile.truncate(614416)
slot=mmap.mmap(slotfile.fileno(),614416)
os.fchown(slotfile.fileno(),0,1000);os.fchmod(slotfile.fileno(),0o640)
for d in (CAP_DIR,CAP_DIR.parent):
    os.chown(d,0,1000);os.chmod(d,0o710)
def raw_metrics(b):
    need(len(b)==768000 and b[:4096]!=b'\x5a'*4096 and b[614400:]==tail,'DMA marker or tail')
    return {}
tail=bytes(153600)
kfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(kfd,0,2)
last=None
batch=[]
previous=0
expected=1
configured=False
def CHECK():
    global last,configured
    for _ in range(2048):
        try:rec=os.read(kfd,65536)
        except BlockingIOError:break
        note=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',rec)
        need(note and rec.endswith(b'\n') and (last is None or int(note[1])==last+1),'live log gap')
        last=int(note[1])
        line=note[2].decode(errors='replace')
        if line=='[@][0][G:SS1]bufs: 04, init : 1, asyn: 0, skip: 1, sync : 1':configured=True
        need(not any(v in line for v in ('interrupt lost','no Shot','overlapped','is_video_poll is fail','dvfs table is NOT selected','[ERR] NDONE','I/O error','Kernel panic')),'capture log fault')
        batch.append(line)
    else:raise RuntimeError('log bound')
    need(len(batch)<2048,'pair record bound')
def CAN_REQUEUE():
    need(previous and not any(re.search(r'mismatch|bigger than| DMA (on|off) ',x) for x in batch),'extra DMA or counter transition')
    return True
def publish(raw,seq,m):
    global previous,expected
    need(configured,'unexpected topology')

    end=time.monotonic()+0.3
    while True:
        CHECK()
        pair=raw_pair(batch,previous,expected)
        if pair is not None:break
        need(time.monotonic()<end,'unconfirmed DMA off')
        time.sleep(.002)
    previous,expected=pair
    m.update(dma=previous,checks=len(batch),stamp=time.monotonic_ns())
    batch.clear()
    try:fcntl.flock(slotfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        m['skip']=True
        return
    try:
        slot[16:]=raw[:614400]
        struct.pack_into('<QQ',slot,0,seq+1,m['stamp'])
    finally:fcntl.flock(slotfile,fcntl.LOCK_UN)
'''
app=once(app,'out=CAP_DIR;n=4',rule+'\n'+add+'\nout=CAP_DIR;n=4')
app=once(app,"        meta=ldr.bufs[i][-1][1]\n", """        need(seq==len(ldone)==len(vdone)==len(frames),'outstanding ownership')
        meta=ldr.bufs[i][-1][1]
        meta[:]=bytes(len(meta))
        vc.bufs[i][-1][1][:]=bytes(len(vc.bufs[i][-1][1]))
""")
app=once(app,"        CHECK();m['fb_sha256']=RENDER(b);frames.append(m);print('COLOR_FRAME',seq,m['pixel_sha256'],m['fb_sha256'],flush=True)","        CHECK();publish(b,seq,m);frames.append(m)")
app=once(app,'    os.close(heap)','    os.close(kfd);os.close(heap)')
app=once(app,"need(len(frames)>=n and len({f['pixel_sha256'] for f in frames[:n]})==n,'First four fresh frames not established')","need(len(frames)>=n,'insufficient pairs')")
app=app[:app.index('import array, hashlib, sys')]+app[app.index('PIX_FMT=PIX_FMT_SBGGR10;'):]
app=once(app,";print('PAIR_QUEUED',seq,i,flush=True)","")
app=once(app,'os.close(kfd);os.close(heap)','slot.close();slotfile.close();os.close(kfd);os.close(heap)')
app=once(app,"if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or not CAN_REQUEUE()):break","if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or (CAP_DIR.parent/'stop').exists() or not CAN_REQUEUE()):break")
compile(app,'live','exec')
body=once(body,'FINITE='+repr(child),'FINITE='+repr(app.encode()))
body=once(body,"meta['vc_indices']==list(range(4)) and len(meta['frames'])==4 and len({f['pixel_sha256'] for f in meta['frames']})==4","meta['vc_indices']==list(range(len(meta['frames']))) and 4<=len(meta['frames'])<=600")
body=once(body,"mon.last>=2444","mon.last>=3846")
body=body[:body.index("        for i,f in enumerate(meta['frames']):")]+"""        need(all(v['sequence']==i and v['buffer']==i%4 for i,v in enumerate(meta['frames'])),'queue generation')
        header=json.dumps([{k:v[k] for k in ('sequence','dma','stamp','flags','bytesused')} for v in meta['frames']]).encode()
        with (out/'timing.json').open('xb') as f:f.write(header)
        os.chown(out/'timing.json',0,1000);os.chmod(out/'timing.json',0o640)
        print('OV_GUI_LIVE_DRAIN_OK',flush=True)
"""+body[body.index('    finally:mon.close()'):]
body=once(body,"self.old=split(P('/run/e850-platform-startup.kmsg').read_bytes())","self.old=split(P('/run/e850-ov-display-84a2d12bdbb7/kernel.kmsg').read_bytes())")
body=once(body,'mon=Monitor(s,stage)',"""identity('/run/e850-ov-display-84a2d12bdbb7/kernel.kmsg',[327714,'e846317c88a1bc4383cc156864bd823c5c8f863154e1d1dae04a3b8cc788655d'])
    mon=Monitor(s,stage)""")
body=body.replace('<=44000','<76000').replace("27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'","27692,'cc3f343017416348b1e5269202f3b96228692c8f0e9cb1989d47bc16d035b03d'")
body=once(body,"mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid));time.sleep(.1)", """mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid))
            if finite and select.select([control],[],[],0)[0] and not (stage/'stop').exists():
                (stage/'stop').touch(exist_ok=False)
            time.sleep(.05)""")
body=once(body,"def main():\n    import pwd","""import socket,struct,select
def main():
    global control
    import pwd""")
body=once(body,"    mon=Monitor(s,stage)", """    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
        target=stage/'preview.sock'
        server.bind(str(target))
        os.chown(target,0,1000);os.chmod(target,0o660)
        server.listen(1);server.settimeout(85)
        os.chown(stage,0,1000);os.chmod(stage,0o710)
        print('OV_GUI_ICON_READY',flush=True)
        control,_=server.accept()
        need(struct.unpack('3i',control.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]==1000,'peer')
    mon=Monitor(s,stage)""")
body=body[:body.index("        command(['python3','-I','-c',QUERY")]+"""        idle(s);mon.guard()
        before=len(mon.messages)
        need(not select.select([control],[],[],0)[0],'viewer closed')
        print('OV_GUI_STREAM_REQUEST',flush=True)
"""+body[body.index("        out=stage/'cycle'"):]
body=once(body,"        need(overlap==0,'CSI overlap')","""        need(overlap==0,'CSI overlap')
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,"class Monitor:","peaks=[]\nclass Monitor:")
body=once(body,";self.s.temps()",";peaks.append(max(self.s.temps().values()))")
body=once(body,'peaks=[]',"""peaks=[]
freqs=[]
paths=sorted(P('/sys/class/devfreq').glob('*/cur_freq'))
def clocks(phase):
    vals=[]
    for p in paths:
        try:vals.append(int(read(p)))
        except (OSError,ValueError):vals.append(None)
    freqs.append([phase,time.monotonic_ns(),max(peaks[-1:]),vals])""")
body=once(body,"            time.sleep(.05)","""            if finite and time.monotonic_ns()-freqs[-1][1]>250000000:clocks('live')
            time.sleep(.05)""")
body=once(body,"        print('OV_GUI_STREAM_REQUEST',flush=True)","        clocks('idle');print('OV_GUI_STREAM_REQUEST',flush=True)")
body=once(body,"        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)","""        clocks('suspended')
        with (out/'clocks.json').open('x') as fp:json.dump(dict(names=[p.parent.name for p in paths],samples=freqs),fp)
        os.chown(out/'clocks.json',0,1000);os.chmod(out/'clocks.json',0o640)
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
assert '44000' not in body and '55000' not in body and 'raw_metrics' in app and 'sha256' not in app
compile(body,'combined','exec')
raw=body.encode()
print('live child',len(app),hashlib.sha256(app.encode()).hexdigest())
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
stage='/run/e850-ov-display-'+token
src=stage+'/display.py'
extra=[f'test "$(findmnt -n -o FSTYPE /run)" = tmpfs && mkdir -m 0700 {stage}']
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-ov-display-{token} --property=RuntimeMaxSec=155 --property=SendSIGKILL=no /usr/bin/python3 -I {src}")
print('target',token,hashlib.sha256(raw).hexdigest())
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

### 변경된 유한 수신기에 같은 아이콘으로 요청

WSL Ubuntu · SHA256 `f2624279ea970acfca68756bc95c7a937a65d8c565a31c8d8e77009f455386b5`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
u=$PWD/ov-3224a9ec4166
d=/run/e850-ov-display-3224a9ec4166
mkdir -m 700 "$u"
cd "$u"
cp ../ov-84a2d12bdbb7/e850-preview.py .
test "$(sha256sum e850-preview.py|cut -c1-64)" = e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814
umask 077
set -C
for i in $(seq 1 35);do if test -S "$d/preview.sock";then break;fi;sleep .3;done
test -S "$d/preview.sock" || { echo NO_SOCKET; exit 2; }
test "$(stat -c %u:%g:%a "$d/preview.sock")" = 0:1000:660
cat >preview <<'RUN'
#!/bin/sh
set -eu
cd /run/e850-desktop-e850/ov-3224a9ec4166
export OPENBLAS_NUM_THREADS=1
exec /usr/bin/python3 -I e850-preview.py --raw-latest /run/e850-ov-display-3224a9ec4166/cycle/latest </dev/null >>view.log 2>&1
RUN
chmod 700 preview
icon="$HOME/Desktop/OV5647.desktop"
test -f "$icon" && test ! -L "$icon" && grep -Fxq "Exec=/run/e850-desktop-e850/ov-84a2d12bdbb7/preview" "$icon" || exit 4
mv -n "$icon" first.desktop
cat >"$icon" <<'DESK'
[Desktop Entry]
Type=Application
Name=OV5647 Camera
Comment=Live color preview
Icon=camera-photo
Exec=/run/e850-desktop-e850/ov-3224a9ec4166/preview
Terminal=false
StartupNotify=false
DESK
chmod 700 "$icon"
setsid -f python3 -I - "$icon" >launch.log 2>&1 <<'GO'
import ctypes as c,sys,os
g=c.CDLL('libgio-2.0.so.0')
new=g.g_desktop_app_info_new_from_filename
new.argtypes=[c.c_char_p];new.restype=c.c_void_p
app=new(os.fsencode(sys.argv[1]))
launch=g.g_app_info_launch
launch.argtypes=[c.c_void_p]*4;launch.restype=c.c_int
assert app and launch(app,None,None,None)
GO
for i in $(seq 1 50);do
 if grep -q '^WATCH_READY' view.log 2>/dev/null;then echo WATCH_READY;exit 0;fi
 sleep .15
done
tail -4 launch.log view.log
exit 3
'''
subprocess.run(['sh','-n'],input=setup,text=True,check=True)
compile(setup.split("<<'GO'\n")[1].split('\nGO')[0],'desktop','exec')
if sys.argv[2]=='dry':print('DESKTOP_DRY_OK');sys.exit()
r=subprocess.run(ssh(setup),capture_output=True,timeout=28)
print('DESKTOP',r.returncode,r.stdout[:300],r.stderr[:170],flush=True)
if r.returncode:sys.exit(1)
d=Path(tempfile.mkdtemp(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-xfce-live-'))
print(d.name,flush=True)
job=cmd.split('for t in')[0]+r'''
for i in $(seq 1 38);do
 if grep -q '^SHOW ' ov-3224a9ec4166/view.log;then exec python3 -I -;fi
 sleep .2
done
exit 2
'''
r=subprocess.run(ssh(job),input=capture.encode(),capture_output=True,timeout=26)
if r.returncode==0 and r.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
 (d/'screen.png').write_bytes(r.stdout)
 print('SCREEN',len(r.stdout),hashlib.sha256(r.stdout).hexdigest(),flush=True)
else:print('NO_SCREEN',r.returncode,flush=True)
PY
```

### CSI 중첩 시 정리 기록

WSL Ubuntu · SHA256 `c2a8970c21c457099989c742aa91356584d68437fe76ce0ee0a59806b086275b`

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
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-ov-display-3224a9ec4166 -o cat --no-pager|grep -E '^OV_GUI|^CAPTURE_ERROR|^FINITE_|^CAMERA_BUFFER|^.*STREAMOFF|^Traceback|Error:|^KMSG_FAULT'|tail -14|cut -c1-125|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=STATUS:$(systemctl is-active e850-ov-display-3224a9ec4166||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)","d=/run/e850-ov-display-3224a9ec4166;for f in \"$d\"/cycle/latest \"$d\"/cycle/*.json \"$d\"/kernel.kmsg;do if test -f \"$f\";then echo OBS=DATA:$(basename \"$f\"):$(stat -c %s \"$f\"):$(sha256sum \"$f\"|cut -c1-64);fi;done;echo OBS=UDC:$(cat /sys/class/udc/13600000.dwc3/state);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier)"]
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

### 두 번째 사용자 로그

WSL Ubuntu · SHA256 `da9e1d3633b2eedd3d08a90ae43a319bb845c008f7b3102ace5cb8e731fc0fad`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
cd ov-3224a9ec4166
for i in $(seq 1 24);do
 if grep -qE '^HOLD|DISPLAY_ERROR|Traceback' view.log;then break;fi
 sleep .4
done
cat view.log
echo '!SUMMARY'
if test -r /run/e850-ov-display-3224a9ec4166/cycle/timing.json;then cat /run/e850-ov-display-3224a9ec4166/cycle/timing.json;fi
'''
import json
r=subprocess.run(ssh(setup),capture_output=True,timeout=22)
print('LOG',r.returncode,len(r.stdout),r.stderr[:105])
assert not r.returncode
a,b=r.stdout.split(b'!SUMMARY\n')
print(a[:150],a[-140:])
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-live-summary-',delete=False) as f:
 f.write(r.stdout)
 print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest())
if b:
 rows=json.loads(b)
 print(len(rows),rows[0],rows[-1],(len(rows)-1)*1e9/(rows[-1]['stamp']-rows[0]['stamp']))
 q=[list(map(int,l.split()[1:])) for l in a.splitlines() if l.startswith(b'SHOW ')]
 u=subprocess.run(ssh(cmd.split('u=$(id -un)')[0]+'cat /run/e850-ov-display-3224a9ec4166/cycle/clocks.json'),capture_output=True,timeout=12,check=True)
 f=Path(f.name+'.freq')
 f.write_bytes(u.stdout)
 clocks=json.loads(u.stdout);samples=clocks['samples']
 print(f.name,hashlib.sha256(u.stdout).hexdigest(),len(samples))
 for i,name in enumerate(clocks['names']):
  print(name,samples[0][3][i],set(x[3][i] for x in samples[1:-1]),samples[-1][3][i])
 if len(q)>=2:
  print('display', (q[-1][2]-1)*1e9/(q[-1][3]-q[0][3]))
PY
```

### 실행 뒤 새 로그

WSL Ubuntu · SHA256 `0d46d6ca768d70d505d7bbdb72e81ca3f5e4cc2e3a4118441cca14073e53b3bb`

```bash
python3 -I - pair live <<'PY'
import runpy,sys,hashlib,subprocess,os,tempfile,re
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/desktop/install-remote.py')
assert hashlib.sha256(Path('tools/desktop/install-remote.py').read_bytes()).hexdigest()=='6c7008f494f3454222cb06a0c2108c5154d8ff0c4994b9c093b79ce447c8374d'
cmd=r'''set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b
f=/run/e850-platform-startup.kmsg
test -f "$f" && test ! -L "$f" && test "$(stat -c %s "$f")" -lt 524288
sha256sum "$f" | cut -c1-64
cat "$f"
printf '\n!RING_START\n'
timeout 9 python3 -I - <<'EOS'
import os,sys,time,errno
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
out=[]
try:
 for i in range(16000):
  try:b=os.read(fd,65536)
  except BlockingIOError:break
  except BrokenPipeError:
   out.append(b'!EPIPE\n')
   continue
  if not b:break
  out.append(b)
 else:raise RuntimeError('limit')
finally:os.close(fd)
v=b''.join(out)
assert 0<len(v)<2097152
sys.stdout.buffer.write(v)
EOS
'''
subprocess.run(['sh','-n'],input=cmd,text=True,check=True)
compile(cmd.split("<<'EOS'\n")[1].split('\nEOS')[0],'board','exec')
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
def number(line):return int(line.split(b',',2)[1])
if sys.argv[2]=='dry':print('SSH',len(cmd));sys.exit()
cfg=m['windows'](type('Win',(),{'POWERSHELL':'powershell.exe'}),r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=22)
assert r.returncode==0 and not r.stderr and r.stdout.count(b'\n!RING_START\n')==1
raw,b=r.stdout.split(b'\n!RING_START\n')
assert raw.split(b'\n',1)[0]==b'5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'
d=Path.home()/'.local/share/e850-evidence/e850-xfce-live-2laz4o0n'
with (d/'after.kmsg').open('xb') as f:f.write(b)
print(len(b),hashlib.sha256(b).hexdigest())
a=(d.parent/'e850-ov-gui-w461butj/kernel.kmsg').read_bytes()
rows=split(a)
for c in ((d.parent/'e850-xfce-live-hbancr8m/after.kmsg').read_bytes()+b'!EPIPE\n'+b).split(b'!EPIPE\n'):
 for r in split(c):
  i=number(r)
  if i<len(rows):assert rows[i]==r
  else:assert i==len(rows);rows.append(r)
m=b''.join(rows)[:327714]
assert hashlib.sha256(m).hexdigest()=='e846317c88a1bc4383cc156864bd823c5c8f863154e1d1dae04a3b8cc788655d'
print(len(rows),len(split(m)))
for r in rows[max(len(rows)-68,3847):]:
 msg=r.split(b';',1)[1].split(b'\n',1)[0]
 if re.search(rb'(?i)dma (?:on|off)|mismatch|bigger|shot|overlap|error|stop|suspend|close|WARN|ERR|ov5647|thermal',msg):
  print(number(r),r.split(b',')[2].decode(),re.sub(rb'0x[0-9a-fA-F]{6,}|[0-9a-f]{12,}',b'ADDR',msg)[:115].decode(errors='replace'))
PY
```

### 실제 등록 콘솔과 센서 사용 수

WSL Ubuntu · SHA256 `f63a7e6a1bc8bf3a0456bf4cc877b7762b4882065d22a98351c46abdfce88955`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
cat /proc/consoles
cat /sys/class/tty/console/active /proc/sys/kernel/printk /sys/module/printk/parameters/ignore_loglevel
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/fs/ext4/mmcblk0p24/errors_count
for f in /sys/bus/platform/devices/14410000.is_sensor1/power/runtime*;do echo "$(basename "$f")=$(cat "$f")";done
for dev in /sys/class/devfreq/*;do if test -r "$dev/cur_freq";then echo FREQ=$(basename "$dev"):$(cat "$dev/cur_freq");fi;done
'''
r=subprocess.run(ssh(setup),capture_output=True,timeout=18)
print(r.returncode,r.stdout.decode()[:820],r.stderr[:100])
PY
```

### 새 Windows 강의자료의 참고 범위

WSL Ubuntu · SHA256 `b5e2f562dffc7b138c683f37850f42a9935e26e77db0b746b1fc70674119a800`

```bash
python3 -I - <<'PY'
from pathlib import Path
import hashlib,re,sys
sys.path.insert(0,'/tmp/e850-route-JgxtjlwG/pkg')
import pymupdf
p=Path('/mnt/c/Users/Public/E850-Lecture')
for f in sorted(p.rglob('*')):
 if not f.is_file() or f.suffix.lower() not in ('.pdf','.html'):continue
 if not re.search('850|DVS',f.name,re.I):continue
 data=f.read_bytes()
 if f.suffix.lower()=='.pdf':
  with pymupdf.open(stream=data,filetype='pdf') as doc:
   t='\n'.join(q.get_text() for q in doc)
 else:t=re.sub(r'\s+',' ',re.sub(r'<[^>]*>',' ',data.decode(errors='ignore')))
 print(hashlib.sha256(data).hexdigest()[:10],len(t),[len(re.findall(k,t,re.I)) for k in ('OV5647','setfile_ov5647.bin','ov5647-cap','printk','115200','/dev/fb0','VTS','86°C','87°C')])
 for m in list(re.finditer('ov5647-cap|/dev/fb0|\\bprintk\\b',t,re.I))[:2]:
  print(t[m.start()-32:m.end()+52].replace('\n',' '))
PY
```

### 이전 실패·현재 오류 구분과 콘솔 복원 대역

WSL Ubuntu · SHA256 `db34adeb97a296d039860c984229969351a7567e0c8443c32cda882af60824a4`

```bash
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='dc2ac3627b4d'
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import ast,hashlib
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-ov-acceptance-_31n2nqw/capture-target.py')
src=p.read_bytes()
print(len(src),hashlib.sha256(src).hexdigest())
fin=next(n.value.value for n in ast.parse(src).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FINITE')
assert hashlib.sha256(fin).hexdigest()=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
assert hashlib.sha256(src).hexdigest()=='9cd89836290bf45308c77738b1bbf24520f77efca1e612f514ac0f4bb0899d54'
import types,base64,gzip
core=Path('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(core.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ov=runpy.run_path(str(core))
def once(a,b,c):
 assert a.count(b)==1
 return a.replace(b,c)
child=ov['deferred_finite'](types.SimpleNamespace(once=once),fin)
source=src.decode()
body=source[source.index('EXTRA_FAULT='):source.index('def main():')]
body=once(body,"s.state(False);s.trial_preflight();","s.state(False);s.dt_preflight();")
body=once(body,'/run/e850-residual-ov-startup.kmsg','/run/e850-platform-startup.kmsg')
body=once(body,"self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT,re.I)",r"""self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT+r'|SysMMU.*(?:PAGE FAULT|fault)|DMA.*(?:page fault|ownership)|CSIS.*(?:overflow|CRC error|ECC error)|EXT4-fs error|I/O error|Lost (?:start|end)|DTP detected',re.I)""")
body=once(body,'self.s.temps()',"""self.s.temps()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/class/udc/13600000.dwc3/state')=='configured' and read('/sys/class/net/wlan0/carrier')=='1','Storage/ACM/WLAN')""")
body=once(body,"            except BlockingIOError:break","""            except BrokenPipeError:
                need(not self.overlap and self.last==len(self.old)-1,'Lost live kernel records')
                self.live=None
                print('ARCHIVE_RESYNC_BEFORE_ENDPOINT',flush=True)
                continue
            except BlockingIOError:break""")
body+='BOOT_SHA='+repr(boot)+'\nFINITE='+repr(child)+'\n'
body+=r'''
stage=P(__file__).resolve().parent
def main():
    import pwd
    os.umask(0o077)
    need(os.geteuid()==0 and ident(read('/proc/sys/kernel/random/boot_id').encode())[1]==BOOT_SHA,'Boot changed')
    need(stage.parent==P('/run') and stage.stat().st_uid==0 and stage.stat().st_mode&0o777==0o700,'Stage')
    user=pwd.getpwuid(1000)
    need(user.pw_name=='e850' and user.pw_gid==1000,'Desktop user')
    hd=P('/run/e850-isp-service-30854ca3aada/hdmi.py')
    identity(hd,[27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'])
    guard={}
    exec(hd.read_bytes().split(b'rc=1;mon=None\ntry:')[0],guard)
    guard['BOOT']=read('/proc/sys/kernel/random/boot_id')
    guard['state']();guard['check_env']()
    root=P('/opt/e850-isp-4225e64c')
    s=types.ModuleType('verified_startup');s.__file__=str(root/'startup.py');exec(compile((root/'startup.py').read_bytes(),s.__file__,'exec'),s.__dict__)
    need(s.BOOT==guard['BOOT'] and s.PLAN['bootargs']==read('/proc/cmdline'),'Startup')
    s.files();idle(s)
    need(ident(P('/run/e850-platform-startup.kmsg').read_bytes())==[157785,'5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'],'prefix')
    for u in ('e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
        need(subprocess.check_output(['systemctl','is-active',u],text=True).strip()=='active','service '+u)
    mon=Monitor(s,stage)
    try:
        mon.guard()
        need(mon.last>=2444,'log truncated')
        command(['python3','-I','-c',QUERY,'/dev/video102','/dev/video214'],mon,20)
        idle(s);mon.guard()
        need(any('E850_QUERY_ONLY_PM_BALANCED' in x for x in mon.messages),'Query PM')
        before=len(mon.messages)
        print('OV_GUI_QUERY_OK',flush=True)
        limit=time.monotonic()+30;cool=0
        while time.monotonic()<limit:
            mon.guard();t=max(s.temps().values());cool=cool+1 if t<=44000 else 0
            if cool>=5:break
            time.sleep(1)
        need(cool>=5 and max(s.temps().values())<=44000,'temperature margin')
        out=stage/'cycle';out.mkdir()
        finite=stage/'finite.py'
        with finite.open('xb') as fp:fp.write(FINITE)
        identity(finite,ident(FINITE))
        command(['python3','-I',str(finite),str(out)],mon,45,True)
        idle(s);mon.guard();lines=mon.messages[before:];meta=json.loads(read(out/'cycle.json'))
'''
body+='\n'.join(l[4:] for l in source.splitlines()[98:101])+'\n'
body+=r'''
        overlap=sum('start/end overlapped' in x for x in lines)
        mismatch=sum('shot mismatch' in x.lower() for x in lines)
        print('OV_GUI_CAPTURE',len(meta['frames']),overlap,mismatch,mon.last,flush=True)
        need(overlap==0,'CSI overlap')
        for i,f in enumerate(meta['frames']):
            item=out/f'frame_{i}.raw'
            identity(item,[768000,f['sha256']])
            os.chown(item,0,user.pw_gid);os.chmod(item,0o640)
        for p in (out,stage):
            os.chown(p,0,user.pw_gid);os.chmod(p,0o710)
        print('OV_GUI_READY',flush=True)
    finally:mon.close()
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('OV_GUI_STOP',type(e).__name__,str(e)[:120],flush=True)
        sys.exit(1)
'''
compile(body,'worker','exec')
raw=body.encode()
print('wrapper',len(raw),hashlib.sha256(raw).hexdigest(),'finite',len(child),hashlib.sha256(child).hexdigest())
import re
colour=Path('tools/functional-acceptance/e850-color-live-trial.py')
assert hashlib.sha256(colour.read_bytes()).hexdigest()=='c9bb94b297acd1eced4db0e5d6651cc384bfe8adb98d1c5dfa9fdc0bf5618bc0'
cv=runpy.run_path(str(colour))
app=cv['capture_source'](source)
rule=Path('tools/functional-acceptance/e850-ov-raw-pair.py').read_text()
add=r'''
import re
import mmap
MAX_FRAMES=600
LIVE_SECONDS=25
CAP_DIR=Path(sys.argv[1])
slotfile=(CAP_DIR/'latest').open('x+b')
slotfile.truncate(614416)
slot=mmap.mmap(slotfile.fileno(),614416)
os.fchown(slotfile.fileno(),0,1000);os.fchmod(slotfile.fileno(),0o640)
for d in (CAP_DIR,CAP_DIR.parent):
    os.chown(d,0,1000);os.chmod(d,0o710)
def raw_metrics(b):
    need(len(b)==768000 and b[:4096]!=b'\x5a'*4096 and b[614400:]==tail,'DMA marker or tail')
    return {}
tail=bytes(153600)
kfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(kfd,0,2)
last=None
batch=[]
previous=0
expected=1
configured=False
def CHECK():
    global last,configured
    for _ in range(2048):
        try:rec=os.read(kfd,65536)
        except BlockingIOError:break
        note=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',rec)
        need(note and rec.endswith(b'\n') and (last is None or int(note[1])==last+1),'live log gap')
        last=int(note[1])
        line=note[2].decode(errors='replace')
        if line=='[@][0][G:SS1]bufs: 04, init : 1, asyn: 0, skip: 1, sync : 1':configured=True
        need(not any(v in line for v in ('interrupt lost','no Shot','overlapped','is_video_poll is fail','dvfs table is NOT selected','[ERR] NDONE','I/O error','Kernel panic')),'capture log fault')
        batch.append(line)
    else:raise RuntimeError('log bound')
    need(len(batch)<2048,'pair record bound')
def CAN_REQUEUE():
    need(previous and not any(re.search(r'mismatch|bigger than| DMA (on|off) ',x) for x in batch),'extra DMA or counter transition')
    return True
def publish(raw,seq,m):
    global previous,expected
    need(configured,'unexpected topology')

    end=time.monotonic()+0.3
    while True:
        CHECK()
        pair=raw_pair(batch,previous,expected)
        if pair is not None:break
        need(time.monotonic()<end,'unconfirmed DMA off')
        time.sleep(.002)
    previous,expected=pair
    m.update(dma=previous,checks=len(batch),stamp=time.monotonic_ns())
    batch.clear()
    try:fcntl.flock(slotfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        m['skip']=True
        return
    try:
        slot[16:]=raw[:614400]
        struct.pack_into('<QQ',slot,0,seq+1,m['stamp'])
    finally:fcntl.flock(slotfile,fcntl.LOCK_UN)
'''
app=once(app,'out=CAP_DIR;n=4',rule+'\n'+add+'\nout=CAP_DIR;n=4')
app=once(app,"        meta=ldr.bufs[i][-1][1]\n", """        need(seq==len(ldone)==len(vdone)==len(frames),'outstanding ownership')
        meta=ldr.bufs[i][-1][1]
        meta[:]=bytes(len(meta))
        vc.bufs[i][-1][1][:]=bytes(len(vc.bufs[i][-1][1]))
""")
app=once(app,"        CHECK();m['fb_sha256']=RENDER(b);frames.append(m);print('COLOR_FRAME',seq,m['pixel_sha256'],m['fb_sha256'],flush=True)","        CHECK();publish(b,seq,m);frames.append(m)")
app=once(app,'    os.close(heap)','    os.close(kfd);os.close(heap)')
app=once(app,"need(len(frames)>=n and len({f['pixel_sha256'] for f in frames[:n]})==n,'First four fresh frames not established')","need(len(frames)>=n,'insufficient pairs')")
app=app[:app.index('import array, hashlib, sys')]+app[app.index('PIX_FMT=PIX_FMT_SBGGR10;'):]
app=once(app,";print('PAIR_QUEUED',seq,i,flush=True)","")
app=once(app,'os.close(kfd);os.close(heap)','slot.close();slotfile.close();os.close(kfd);os.close(heap)')
app=once(app,"if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or not CAN_REQUEUE()):break","if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or (CAP_DIR.parent/'stop').exists() or not CAN_REQUEUE()):break")
app=once(app,"def interrupted(sig,frame):raise RuntimeError('Capture interrupted by monitor/host')","""cleaning=False
def interrupted(sig,frame):
    if not cleaning:raise RuntimeError('Capture interrupted by monitor/host')""")
app=once(app,'finally:\n    if started:', 'finally:\n    cleaning=True\n    if started:')
compile(app,'live','exec')
body=once(body,'FINITE='+repr(child),'FINITE='+repr(app.encode()))
body=once(body,"meta['vc_indices']==list(range(4)) and len(meta['frames'])==4 and len({f['pixel_sha256'] for f in meta['frames']})==4","meta['vc_indices']==list(range(len(meta['frames']))) and 4<=len(meta['frames'])<=600")
body=once(body,"mon.last>=2444","mon.last>=3846")
body=body[:body.index("        for i,f in enumerate(meta['frames']):")]+"""        need(all(v['sequence']==i and v['buffer']==i%4 for i,v in enumerate(meta['frames'])),'queue generation')
        header=json.dumps([{k:v[k] for k in ('sequence','dma','stamp','flags','bytesused')} for v in meta['frames']]).encode()
        with (out/'timing.json').open('xb') as f:f.write(header)
        os.chown(out/'timing.json',0,1000);os.chmod(out/'timing.json',0o640)
        print('OV_GUI_LIVE_DRAIN_OK',flush=True)
"""+body[body.index('    finally:mon.close()'):]
body=once(body,"self.old=split(P('/run/e850-platform-startup.kmsg').read_bytes())","self.old=split(P('/run/e850-ov-display-84a2d12bdbb7/kernel.kmsg').read_bytes())")
body=once(body,'mon=Monitor(s,stage)',"""identity('/run/e850-ov-display-84a2d12bdbb7/kernel.kmsg',[327714,'e846317c88a1bc4383cc156864bd823c5c8f863154e1d1dae04a3b8cc788655d'])
    mon=Monitor(s,stage)""")
body=body.replace('<=44000','<76000').replace("27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'","27692,'cc3f343017416348b1e5269202f3b96228692c8f0e9cb1989d47bc16d035b03d'")
body=once(body,"mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid));time.sleep(.1)", """mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid))
            if finite and select.select([control],[],[],0)[0] and not (stage/'stop').exists():
                (stage/'stop').touch(exist_ok=False)
            time.sleep(.05)""")
body=once(body,"def main():\n    import pwd","""import socket,struct,select
def main():
    global control
    import pwd""")
body=once(body,"    mon=Monitor(s,stage)", """    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
        target=stage/'preview.sock'
        server.bind(str(target))
        os.chown(target,0,1000);os.chmod(target,0o660)
        server.listen(1);server.settimeout(85)
        os.chown(stage,0,1000);os.chmod(stage,0o710)
        print('OV_GUI_ICON_READY',flush=True)
        control,_=server.accept()
        need(struct.unpack('3i',control.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]==1000,'peer')
    mon=Monitor(s,stage)""")
body=body[:body.index("        command(['python3','-I','-c',QUERY")]+"""        idle(s);mon.guard()
        before=len(mon.messages)
        need(not select.select([control],[],[],0)[0],'viewer closed')
        print('OV_GUI_STREAM_REQUEST',flush=True)
"""+body[body.index("        out=stage/'cycle'"):]
body=once(body,"        need(overlap==0,'CSI overlap')","""        need(overlap==0,'CSI overlap')
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,"class Monitor:","peaks=[]\nclass Monitor:")
body=once(body,";self.s.temps()",";peaks.append(max(self.s.temps().values()))")
body=once(body,'peaks=[]',"""peaks=[]
freqs=[]
paths=sorted(P('/sys/class/devfreq').glob('*/cur_freq'))
def clocks(phase):
    vals=[]
    for p in paths:
        try:vals.append(int(read(p)))
        except (OSError,ValueError):vals.append(None)
    freqs.append([phase,time.monotonic_ns(),max(peaks[-1:]),vals])""")
body=once(body,"            time.sleep(.05)","""            if finite and time.monotonic_ns()-freqs[-1][1]>250000000:clocks('live')
            time.sleep(.05)""")
body=once(body,"        print('OV_GUI_STREAM_REQUEST',flush=True)","        clocks('idle');print('OV_GUI_STREAM_REQUEST',flush=True)")
body=once(body,"        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)","""        clocks('suspended')
        with (out/'clocks.json').open('x') as fp:json.dump(dict(names=[p.parent.name for p in paths],samples=freqs),fp)
        os.chown(out/'clocks.json',0,1000);os.chmod(out/'clocks.json',0o640)
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,'        if self.pattern.search(msg)',"""        if int(b.split(b',')[1]) in (3928,3935) and 'stream off : queued buffer is not empty' in msg:
            print('PRIOR_STOP_PRESERVED',msg,flush=True)
            return
        if self.pattern.search(msg)""")
body=once(body,"        need(mon.last>=3846,'log truncated')","""        need(mon.last>=3953,'log truncated')
        mon.raw.flush()
        with (stage/'kernel.kmsg').open('rb') as fp:
            need(ident(fp.read(336759))==[336759,'7b680b90c354d08c3a0494e54fe9085a944c75d45ffe3b7ea532aed3b16915d5'],'prior failure/cleanup prefix')
        need(any('is_sensor_runtime_suspend():0' in m for m in mon.messages[3940:3950]),'prior PM')
        need(any('is_ssx_video_close(0):0' in m for m in mon.messages[3940:3950]) and any('is_ssxvc0_video_close(0):0' in m for m in mon.messages[3940:3950]),'prior closes')
""")
body=once(body,"        command(['python3','-I',str(finite),str(out)],mon,45,True)","""        knob=P('/proc/sys/kernel/printk')
        saved=read(knob).split()
        need(saved==['8','4','1','7'] and read('/sys/module/printk/parameters/ignore_loglevel')=='N','console state')
        need('exynos4210' in read('/proc/consoles'),'early console')
        try:
            knob.write_text('5\\n')
            need(read(knob).split()==['5',*saved[1:]],'console level')
            command(['python3','-I',str(finite),str(out)],mon,45,True)
        finally:
            knob.write_text(saved[0]+'\\n')
            need(read(knob).split()==saved,'console restore')
            print('OV_GUI_CONSOLE_RESTORED',flush=True)""")
assert '44000' not in body and '55000' not in body and 'raw_metrics' in app and 'sha256' not in app
compile(body,'combined','exec')
raw=body.encode()
print('live child',len(app),hashlib.sha256(app.encode()).hexdigest())
d=Path.home()/'.local/share/e850-evidence'
a=(d/'e850-ov-gui-w461butj/kernel.kmsg').read_bytes()
b=(d/'e850-xfce-live-hbancr8m/after.kmsg').read_bytes()
def entries(b):
 return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
rows=entries(a)
for log in [b,(d/'e850-xfce-live-2laz4o0n/after.kmsg').read_bytes()]:
 for x in [v for part in log.split(b'!EPIPE\n') for v in entries(part)]:
  n=int(x.split(b',',2)[1])
  if n<len(rows):assert rows[n]==x
  else:assert n==len(rows);rows.append(x)
from types import SimpleNamespace
scope={'__name__':'dry','__file__':'/tmp/dry/display.py'}
exec(body,scope)
m=scope['Monitor'].__new__(scope['Monitor'])
plan=json.loads((d/'e850-isp-current-73jfogef/startup-plan.json').read_text())
m.s=SimpleNamespace(BENIGN=re.compile(plan['benign']))
m.pattern=re.compile(plan['fault']+'|'+scope['EXTRA_FAULT'],re.I)
m.fault=None;m.messages=[]
for row in rows:m.inspect(row)
assert m.fault is None and 'is_sensor_runtime_suspend():0' in m.messages[3945]
assert hashlib.sha256(b''.join(rows[:3954])).hexdigest()=='7b680b90c354d08c3a0494e54fe9085a944c75d45ffe3b7ea532aed3b16915d5'
m.inspect(rows[3928].replace(b',3928,',b',3954,'))
assert m.fault
a=body[body.index("        knob=P("):body.index('        idle(s);mon.guard();lines=')]
import textwrap
class File:
 v='8'
 def write_text(self,b):
  assert b in ('5\n','8\n')
  self.v=b.strip()
k=File()
def fake(*args):
 assert k.v=='5'
 if fail:raise RuntimeError('child')
for fail in [True,False]:
 try:exec(textwrap.dedent(a),dict(P=lambda p:k,read=lambda p:k.v+' 4 1 7' if p is k else ('N' if 'ignore' in p else 'exynos4210'),need=scope['need'],command=fake,mon=m,finite='x',out='y'))
 except RuntimeError as e:assert str(e)=='child' and fail
 assert k.v=='8'
PY
```

### 경고와 오류 출력을 유지한 별도 촬영

WSL Ubuntu · SHA256 `bb79ca95ebeec89773f4d55b36a4aac3688788485174326f6a2e7d68622c9f02`

```bash
set -e
powershell.exe -NoProfile -NonInteractive -Command '$x=@(Get-PnpDevice -PresentOnly -ErrorAction Stop|Where-Object {$_.InstanceId -match "VID_1D6B&PID_0104" -and $_.FriendlyName -match "\(COM12\)" -and $_.Status -eq "OK"});if($x.Count -ne 1 -or [IO.Ports.SerialPort]::GetPortNames() -notcontains "COM12"){ "ACM_NOT_READY";exit 4 };"ACM_READY"'
python3 -I - pair live <<'PY'
import runpy,hashlib,json,secrets,sys,re,subprocess,os
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/functional-acceptance/e850-wifi-cold-observe.py')
helper,preflight,port=m['load']()
token='dc2ac3627b4d'
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
import ast,hashlib
from pathlib import Path
p=Path('/mnt/c/Users/Public/e850-ov-acceptance-_31n2nqw/capture-target.py')
src=p.read_bytes()
print(len(src),hashlib.sha256(src).hexdigest())
fin=next(n.value.value for n in ast.parse(src).body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FINITE')
assert hashlib.sha256(fin).hexdigest()=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b'
assert hashlib.sha256(src).hexdigest()=='9cd89836290bf45308c77738b1bbf24520f77efca1e612f514ac0f4bb0899d54'
import types,base64,gzip
core=Path('tools/boot-stabilization/e850-ov-functional-trial.py')
assert hashlib.sha256(core.read_bytes()).hexdigest()=='13268ed412264c0c1564113c6b52055107784c170f8a0d1b580ab6e1259d9027'
ov=runpy.run_path(str(core))
def once(a,b,c):
 assert a.count(b)==1
 return a.replace(b,c)
child=ov['deferred_finite'](types.SimpleNamespace(once=once),fin)
source=src.decode()
body=source[source.index('EXTRA_FAULT='):source.index('def main():')]
body=once(body,"s.state(False);s.trial_preflight();","s.state(False);s.dt_preflight();")
body=once(body,'/run/e850-residual-ov-startup.kmsg','/run/e850-platform-startup.kmsg')
body=once(body,"self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT,re.I)",r"""self.pattern=re.compile(s.PLAN['fault']+'|'+EXTRA_FAULT+r'|SysMMU.*(?:PAGE FAULT|fault)|DMA.*(?:page fault|ownership)|CSIS.*(?:overflow|CRC error|ECC error)|EXT4-fs error|I/O error|Lost (?:start|end)|DTP detected',re.I)""")
body=once(body,'self.s.temps()',"""self.s.temps()
        need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/class/udc/13600000.dwc3/state')=='configured' and read('/sys/class/net/wlan0/carrier')=='1','Storage/ACM/WLAN')""")
body=once(body,"            except BlockingIOError:break","""            except BrokenPipeError:
                need(not self.overlap and self.last==len(self.old)-1,'Lost live kernel records')
                self.live=None
                print('ARCHIVE_RESYNC_BEFORE_ENDPOINT',flush=True)
                continue
            except BlockingIOError:break""")
body+='BOOT_SHA='+repr(boot)+'\nFINITE='+repr(child)+'\n'
body+=r'''
stage=P(__file__).resolve().parent
def main():
    import pwd
    os.umask(0o077)
    need(os.geteuid()==0 and ident(read('/proc/sys/kernel/random/boot_id').encode())[1]==BOOT_SHA,'Boot changed')
    need(stage.parent==P('/run') and stage.stat().st_uid==0 and stage.stat().st_mode&0o777==0o700,'Stage')
    user=pwd.getpwuid(1000)
    need(user.pw_name=='e850' and user.pw_gid==1000,'Desktop user')
    hd=P('/run/e850-isp-service-30854ca3aada/hdmi.py')
    identity(hd,[27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'])
    guard={}
    exec(hd.read_bytes().split(b'rc=1;mon=None\ntry:')[0],guard)
    guard['BOOT']=read('/proc/sys/kernel/random/boot_id')
    guard['state']();guard['check_env']()
    root=P('/opt/e850-isp-4225e64c')
    s=types.ModuleType('verified_startup');s.__file__=str(root/'startup.py');exec(compile((root/'startup.py').read_bytes(),s.__file__,'exec'),s.__dict__)
    need(s.BOOT==guard['BOOT'] and s.PLAN['bootargs']==read('/proc/cmdline'),'Startup')
    s.files();idle(s)
    need(ident(P('/run/e850-platform-startup.kmsg').read_bytes())==[157785,'5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'],'prefix')
    for u in ('e850-hdmi-init','e850-access','wpa_supplicant@wlan0','e850-xfce@e850'):
        need(subprocess.check_output(['systemctl','is-active',u],text=True).strip()=='active','service '+u)
    mon=Monitor(s,stage)
    try:
        mon.guard()
        need(mon.last>=2444,'log truncated')
        command(['python3','-I','-c',QUERY,'/dev/video102','/dev/video214'],mon,20)
        idle(s);mon.guard()
        need(any('E850_QUERY_ONLY_PM_BALANCED' in x for x in mon.messages),'Query PM')
        before=len(mon.messages)
        print('OV_GUI_QUERY_OK',flush=True)
        limit=time.monotonic()+30;cool=0
        while time.monotonic()<limit:
            mon.guard();t=max(s.temps().values());cool=cool+1 if t<=44000 else 0
            if cool>=5:break
            time.sleep(1)
        need(cool>=5 and max(s.temps().values())<=44000,'temperature margin')
        out=stage/'cycle';out.mkdir()
        finite=stage/'finite.py'
        with finite.open('xb') as fp:fp.write(FINITE)
        identity(finite,ident(FINITE))
        command(['python3','-I',str(finite),str(out)],mon,45,True)
        idle(s);mon.guard();lines=mon.messages[before:];meta=json.loads(read(out/'cycle.json'))
'''
body+='\n'.join(l[4:] for l in source.splitlines()[98:101])+'\n'
body+=r'''
        overlap=sum('start/end overlapped' in x for x in lines)
        mismatch=sum('shot mismatch' in x.lower() for x in lines)
        print('OV_GUI_CAPTURE',len(meta['frames']),overlap,mismatch,mon.last,flush=True)
        need(overlap==0,'CSI overlap')
        for i,f in enumerate(meta['frames']):
            item=out/f'frame_{i}.raw'
            identity(item,[768000,f['sha256']])
            os.chown(item,0,user.pw_gid);os.chmod(item,0o640)
        for p in (out,stage):
            os.chown(p,0,user.pw_gid);os.chmod(p,0o710)
        print('OV_GUI_READY',flush=True)
    finally:mon.close()
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('OV_GUI_STOP',type(e).__name__,str(e)[:120],flush=True)
        sys.exit(1)
'''
compile(body,'worker','exec')
raw=body.encode()
print('wrapper',len(raw),hashlib.sha256(raw).hexdigest(),'finite',len(child),hashlib.sha256(child).hexdigest())
import re
colour=Path('tools/functional-acceptance/e850-color-live-trial.py')
assert hashlib.sha256(colour.read_bytes()).hexdigest()=='c9bb94b297acd1eced4db0e5d6651cc384bfe8adb98d1c5dfa9fdc0bf5618bc0'
cv=runpy.run_path(str(colour))
app=cv['capture_source'](source)
rule=Path('tools/functional-acceptance/e850-ov-raw-pair.py').read_text()
add=r'''
import re
import mmap
MAX_FRAMES=600
LIVE_SECONDS=25
CAP_DIR=Path(sys.argv[1])
slotfile=(CAP_DIR/'latest').open('x+b')
slotfile.truncate(614416)
slot=mmap.mmap(slotfile.fileno(),614416)
os.fchown(slotfile.fileno(),0,1000);os.fchmod(slotfile.fileno(),0o640)
for d in (CAP_DIR,CAP_DIR.parent):
    os.chown(d,0,1000);os.chmod(d,0o710)
def raw_metrics(b):
    need(len(b)==768000 and b[:4096]!=b'\x5a'*4096 and b[614400:]==tail,'DMA marker or tail')
    return {}
tail=bytes(153600)
kfd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(kfd,0,2)
last=None
batch=[]
previous=0
expected=1
configured=False
def CHECK():
    global last,configured
    for _ in range(2048):
        try:rec=os.read(kfd,65536)
        except BlockingIOError:break
        note=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',rec)
        need(note and rec.endswith(b'\n') and (last is None or int(note[1])==last+1),'live log gap')
        last=int(note[1])
        line=note[2].decode(errors='replace')
        if line=='[@][0][G:SS1]bufs: 04, init : 1, asyn: 0, skip: 1, sync : 1':configured=True
        need(not any(v in line for v in ('interrupt lost','no Shot','overlapped','is_video_poll is fail','dvfs table is NOT selected','[ERR] NDONE','I/O error','Kernel panic')),'capture log fault')
        batch.append(line)
    else:raise RuntimeError('log bound')
    need(len(batch)<2048,'pair record bound')
def CAN_REQUEUE():
    need(previous and not any(re.search(r'mismatch|bigger than| DMA (on|off) ',x) for x in batch),'extra DMA or counter transition')
    return True
def publish(raw,seq,m):
    global previous,expected
    need(configured,'unexpected topology')

    end=time.monotonic()+0.3
    while True:
        CHECK()
        pair=raw_pair(batch,previous,expected)
        if pair is not None:break
        need(time.monotonic()<end,'unconfirmed DMA off')
        time.sleep(.002)
    previous,expected=pair
    m.update(dma=previous,checks=len(batch),stamp=time.monotonic_ns())
    batch.clear()
    try:fcntl.flock(slotfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        m['skip']=True
        return
    try:
        slot[16:]=raw[:614400]
        struct.pack_into('<QQ',slot,0,seq+1,m['stamp'])
    finally:fcntl.flock(slotfile,fcntl.LOCK_UN)
'''
app=once(app,'out=CAP_DIR;n=4',rule+'\n'+add+'\nout=CAP_DIR;n=4')
app=once(app,"        meta=ldr.bufs[i][-1][1]\n", """        need(seq==len(ldone)==len(vdone)==len(frames),'outstanding ownership')
        meta=ldr.bufs[i][-1][1]
        meta[:]=bytes(len(meta))
        vc.bufs[i][-1][1][:]=bytes(len(vc.bufs[i][-1][1]))
""")
app=once(app,"        CHECK();m['fb_sha256']=RENDER(b);frames.append(m);print('COLOR_FRAME',seq,m['pixel_sha256'],m['fb_sha256'],flush=True)","        CHECK();publish(b,seq,m);frames.append(m)")
app=once(app,'    os.close(heap)','    os.close(kfd);os.close(heap)')
app=once(app,"need(len(frames)>=n and len({f['pixel_sha256'] for f in frames[:n]})==n,'First four fresh frames not established')","need(len(frames)>=n,'insufficient pairs')")
app=app[:app.index('import array, hashlib, sys')]+app[app.index('PIX_FMT=PIX_FMT_SBGGR10;'):]
app=once(app,";print('PAIR_QUEUED',seq,i,flush=True)","")
app=once(app,'os.close(kfd);os.close(heap)','slot.close();slotfile.close();os.close(kfd);os.close(heap)')
app=once(app,"if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or not CAN_REQUEUE()):break","if seq>=n and (time.monotonic()-start>=LIVE_SECONDS or (CAP_DIR.parent/'stop').exists() or not CAN_REQUEUE()):break")
app=once(app,"def interrupted(sig,frame):raise RuntimeError('Capture interrupted by monitor/host')","""cleaning=False
def interrupted(sig,frame):
    if not cleaning:raise RuntimeError('Capture interrupted by monitor/host')""")
app=once(app,'finally:\n    if started:', 'finally:\n    cleaning=True\n    if started:')
compile(app,'live','exec')
body=once(body,'FINITE='+repr(child),'FINITE='+repr(app.encode()))
body=once(body,"meta['vc_indices']==list(range(4)) and len(meta['frames'])==4 and len({f['pixel_sha256'] for f in meta['frames']})==4","meta['vc_indices']==list(range(len(meta['frames']))) and 4<=len(meta['frames'])<=600")
body=once(body,"mon.last>=2444","mon.last>=3846")
body=body[:body.index("        for i,f in enumerate(meta['frames']):")]+"""        need(all(v['sequence']==i and v['buffer']==i%4 for i,v in enumerate(meta['frames'])),'queue generation')
        header=json.dumps([{k:v[k] for k in ('sequence','dma','stamp','flags','bytesused')} for v in meta['frames']]).encode()
        with (out/'timing.json').open('xb') as f:f.write(header)
        os.chown(out/'timing.json',0,1000);os.chmod(out/'timing.json',0o640)
        print('OV_GUI_LIVE_DRAIN_OK',flush=True)
"""+body[body.index('    finally:mon.close()'):]
body=once(body,"self.old=split(P('/run/e850-platform-startup.kmsg').read_bytes())","self.old=split(P('/run/e850-ov-display-84a2d12bdbb7/kernel.kmsg').read_bytes())")
body=once(body,'mon=Monitor(s,stage)',"""identity('/run/e850-ov-display-84a2d12bdbb7/kernel.kmsg',[327714,'e846317c88a1bc4383cc156864bd823c5c8f863154e1d1dae04a3b8cc788655d'])
    mon=Monitor(s,stage)""")
body=body.replace('<=44000','<76000').replace("27694,'8d8dfa86ff1586d6c74344502d91517773d9b7d65883ca10409cc38693bbb9c5'","27692,'cc3f343017416348b1e5269202f3b96228692c8f0e9cb1989d47bc16d035b03d'")
body=once(body,"mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid));time.sleep(.1)", """mon.guard();need(time.monotonic()<end,'Child timeout '+str(p.pid))
            if finite and select.select([control],[],[],0)[0] and not (stage/'stop').exists():
                (stage/'stop').touch(exist_ok=False)
            time.sleep(.05)""")
body=once(body,"def main():\n    import pwd","""import socket,struct,select
def main():
    global control
    import pwd""")
body=once(body,"    mon=Monitor(s,stage)", """    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
        target=stage/'preview.sock'
        server.bind(str(target))
        os.chown(target,0,1000);os.chmod(target,0o660)
        server.listen(1);server.settimeout(85)
        os.chown(stage,0,1000);os.chmod(stage,0o710)
        print('OV_GUI_ICON_READY',flush=True)
        control,_=server.accept()
        need(struct.unpack('3i',control.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]==1000,'peer')
    mon=Monitor(s,stage)""")
body=body[:body.index("        command(['python3','-I','-c',QUERY")]+"""        idle(s);mon.guard()
        before=len(mon.messages)
        need(not select.select([control],[],[],0)[0],'viewer closed')
        print('OV_GUI_STREAM_REQUEST',flush=True)
"""+body[body.index("        out=stage/'cycle'"):]
body=once(body,"        need(overlap==0,'CSI overlap')","""        need(overlap==0,'CSI overlap')
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,"class Monitor:","peaks=[]\nclass Monitor:")
body=once(body,";self.s.temps()",";peaks.append(max(self.s.temps().values()))")
body=once(body,'peaks=[]',"""peaks=[]
freqs=[]
paths=sorted(P('/sys/class/devfreq').glob('*/cur_freq'))
def clocks(phase):
    vals=[]
    for p in paths:
        try:vals.append(int(read(p)))
        except (OSError,ValueError):vals.append(None)
    freqs.append([phase,time.monotonic_ns(),max(peaks[-1:]),vals])""")
body=once(body,"            time.sleep(.05)","""            if finite and time.monotonic_ns()-freqs[-1][1]>250000000:clocks('live')
            time.sleep(.05)""")
body=once(body,"        print('OV_GUI_STREAM_REQUEST',flush=True)","        clocks('idle');print('OV_GUI_STREAM_REQUEST',flush=True)")
body=once(body,"        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)","""        clocks('suspended')
        with (out/'clocks.json').open('x') as fp:json.dump(dict(names=[p.parent.name for p in paths],samples=freqs),fp)
        os.chown(out/'clocks.json',0,1000);os.chmod(out/'clocks.json',0o640)
        print('OV_GUI_TMU',max(peaks),len(peaks),flush=True)""")
body=once(body,'        if self.pattern.search(msg)',"""        if int(b.split(b',')[1]) in (3928,3935) and 'stream off : queued buffer is not empty' in msg:
            print('PRIOR_STOP_PRESERVED',msg,flush=True)
            return
        if self.pattern.search(msg)""")
body=once(body,"        need(mon.last>=3846,'log truncated')","""        need(mon.last>=3953,'log truncated')
        mon.raw.flush()
        with (stage/'kernel.kmsg').open('rb') as fp:
            need(ident(fp.read(336759))==[336759,'7b680b90c354d08c3a0494e54fe9085a944c75d45ffe3b7ea532aed3b16915d5'],'prior failure/cleanup prefix')
        need(any('is_sensor_runtime_suspend():0' in m for m in mon.messages[3940:3950]),'prior PM')
        need(any('is_ssx_video_close(0):0' in m for m in mon.messages[3940:3950]) and any('is_ssxvc0_video_close(0):0' in m for m in mon.messages[3940:3950]),'prior closes')
""")
body=once(body,"        command(['python3','-I',str(finite),str(out)],mon,45,True)","""        knob=P('/proc/sys/kernel/printk')
        saved=read(knob).split()
        need(saved==['8','4','1','7'] and read('/sys/module/printk/parameters/ignore_loglevel')=='N','console state')
        need('exynos4210' in read('/proc/consoles'),'early console')
        try:
            knob.write_text('5\\n')
            need(read(knob).split()==['5',*saved[1:]],'console level')
            command(['python3','-I',str(finite),str(out)],mon,45,True)
        finally:
            knob.write_text(saved[0]+'\\n')
            need(read(knob).split()==saved,'console restore')
            print('OV_GUI_CONSOLE_RESTORED',flush=True)""")
assert '44000' not in body and '55000' not in body and 'raw_metrics' in app and 'sha256' not in app
compile(body,'combined','exec')
raw=body.encode()
print('live child',len(app),hashlib.sha256(app.encode()).hexdigest())
packed=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
stage='/run/e850-ov-display-'+token
src=stage+'/display.py'
extra=[f'test "$(findmnt -n -o FSTYPE /run)" = tmpfs && mkdir -m 0700 {stage}']
extra.extend(f"umask 077; printf %s '{packed[i:i+500]}' >> {src}.b64" for i in range(0,len(packed),500))
extra.append(f"umask 077; base64 -d {src}.b64 | gzip -d > {src};test \"$(sha256sum {src}|cut -c1-64)\" = {hashlib.sha256(raw).hexdigest()} && systemd-run --unit=e850-ov-display-{token} --property=RuntimeMaxSec=155 --property=SendSIGKILL=no /usr/bin/python3 -I {src}")
print('target',token,hashlib.sha256(raw).hexdigest())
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

### 수정 구성의 아이콘 실행

WSL Ubuntu · SHA256 `1f09cdd364ce27fcca73f3734c2c1aa81a481f51f7e002e5cf9bf90fe416b936`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
u=$PWD/ov-dc2ac3627b4d
d=/run/e850-ov-display-dc2ac3627b4d
mkdir -m 700 "$u"
cd "$u"
cp ../ov-84a2d12bdbb7/e850-preview.py .
test "$(sha256sum e850-preview.py|cut -c1-64)" = e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814
umask 077
set -C
for i in $(seq 1 35);do if test -S "$d/preview.sock";then break;fi;sleep .3;done
test -S "$d/preview.sock" || { echo NO_SOCKET; exit 2; }
test "$(stat -c %u:%g:%a "$d/preview.sock")" = 0:1000:660
cat >preview <<'RUN'
#!/bin/sh
set -eu
cd /run/e850-desktop-e850/ov-dc2ac3627b4d
export OPENBLAS_NUM_THREADS=1
exec /usr/bin/python3 -I e850-preview.py --raw-latest /run/e850-ov-display-dc2ac3627b4d/cycle/latest </dev/null >>view.log 2>&1
RUN
chmod 700 preview
icon="$HOME/Desktop/OV5647.desktop"
test -f "$icon" && test ! -L "$icon" && grep -Fxq "Exec=/run/e850-desktop-e850/ov-3224a9ec4166/preview" "$icon" || exit 4
mv -n "$icon" first.desktop
cat >"$icon" <<'DESK'
[Desktop Entry]
Type=Application
Name=OV5647 Camera
Comment=Live color preview
Icon=camera-photo
Exec=/run/e850-desktop-e850/ov-dc2ac3627b4d/preview
Terminal=false
StartupNotify=false
DESK
chmod 700 "$icon"
setsid -f python3 -I - "$icon" >launch.log 2>&1 <<'GO'
import ctypes as c,sys,os
g=c.CDLL('libgio-2.0.so.0')
new=g.g_desktop_app_info_new_from_filename
new.argtypes=[c.c_char_p];new.restype=c.c_void_p
app=new(os.fsencode(sys.argv[1]))
launch=g.g_app_info_launch
launch.argtypes=[c.c_void_p]*4;launch.restype=c.c_int
assert app and launch(app,None,None,None)
GO
for i in $(seq 1 50);do
 if grep -q '^WATCH_READY' view.log 2>/dev/null;then echo WATCH_READY;exit 0;fi
 sleep .15
done
tail -4 launch.log view.log
exit 3
'''
subprocess.run(['sh','-n'],input=setup,text=True,check=True)
compile(setup.split("<<'GO'\n")[1].split('\nGO')[0],'desktop','exec')
if sys.argv[2]=='dry':print('DESKTOP_DRY_OK');sys.exit()
r=subprocess.run(ssh(setup),capture_output=True,timeout=28)
print('DESKTOP',r.returncode,r.stdout[:300],r.stderr[:170],flush=True)
if r.returncode:sys.exit(1)
d=Path(tempfile.mkdtemp(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-xfce-live-'))
print(d.name,flush=True)
job=cmd.split('for t in')[0]+r'''
for i in $(seq 1 38);do
 if grep -q '^SHOW ' ov-dc2ac3627b4d/view.log;then exec python3 -I -;fi
 sleep .2
done
exit 2
'''
r=subprocess.run(ssh(job),input=capture.encode(),capture_output=True,timeout=26)
if r.returncode==0 and r.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
 (d/'screen.png').write_bytes(r.stdout)
 print('SCREEN',len(r.stdout),hashlib.sha256(r.stdout).hexdigest(),flush=True)
else:print('NO_SCREEN',r.returncode,flush=True)
PY
```

### 세 번째 서비스 결과와 콘솔 복원 확인

WSL Ubuntu · SHA256 `80d3ba433d11537b2d7378116cc911ec6ab7f2d6190b849d796ac6274bf5745b`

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
boot='d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b'
assert re.fullmatch('[0-9a-f]{64}',boot)
guard='set -eu; test "$(id -u)" = 0 && test "$(cat /proc/1/comm)" = systemd && test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+boot+' && test "$(cat /sys/class/udc/13600000.dwc3/state)" = configured || exit 23; '
extra=["journalctl -b -u e850-ov-display-dc2ac3627b4d -o cat --no-pager|grep -E '^OV_GUI|^CAPTURE_ERROR|^FINITE_|^CAMERA_BUFFER|^.*STREAMOFF|^Traceback|Error:|^KMSG_FAULT'|tail -14|cut -c1-125|tr -c 'a-zA-Z0-9_./:\\n' '_'|sed 's/^/OBS=JOB:/';echo OBS=STATUS:$(systemctl is-active e850-ov-display-dc2ac3627b4d||true);echo OBS=PM:$(cat /sys/bus/platform/devices/14410000.is_sensor1/power/runtime_status);echo OBS=TEMP:$(cat /sys/class/thermal/thermal_zone*/temp|xargs|tr ' ' .)","d=/run/e850-ov-display-dc2ac3627b4d;for f in \"$d\"/cycle/latest \"$d\"/cycle/*.json \"$d\"/kernel.kmsg;do if test -f \"$f\";then echo OBS=DATA:$(basename \"$f\"):$(stat -c %s \"$f\"):$(sha256sum \"$f\"|cut -c1-64);fi;done;echo OBS=UDC:$(cat /sys/class/udc/13600000.dwc3/state);echo OBS=PRINT:$(cat /proc/sys/kernel/printk|xargs|tr ' ' .);echo OBS=LINK:$(cat /sys/class/net/wlan0/carrier)"]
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

### 세 번째 첫 프레임과 종료 증거

WSL Ubuntu · SHA256 `4eeb5e0a99818dbcbe4be35fdc5dc23295adbcb9e553b69b5c2babd04ac9cf03`

```bash
python3 -I - pair live <<'PY'
import runpy,sys,hashlib,subprocess,os,tempfile,re
from pathlib import Path
os.umask(0o077)
m=runpy.run_path('tools/desktop/install-remote.py')
assert hashlib.sha256(Path('tools/desktop/install-remote.py').read_bytes()).hexdigest()=='6c7008f494f3454222cb06a0c2108c5154d8ff0c4994b9c093b79ce447c8374d'
cmd=r'''set -eu
test "$(id -u)" -ge 1000
test "$(tr -d '\n' </proc/sys/kernel/random/boot_id|sha256sum|cut -c1-64)" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b
f=/run/e850-platform-startup.kmsg
test -f "$f" && test ! -L "$f" && test "$(stat -c %s "$f")" -lt 524288
sha256sum "$f" | cut -c1-64
cat "$f"
printf '\n!RING_START\n'
timeout 9 python3 -I - <<'EOS'
import os,sys,time,errno
fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
out=[]
try:
 for i in range(16000):
  try:b=os.read(fd,65536)
  except BlockingIOError:break
  except BrokenPipeError:
   out.append(b'!EPIPE\n')
   continue
  if not b:break
  out.append(b)
 else:raise RuntimeError('limit')
finally:os.close(fd)
v=b''.join(out)
assert 0<len(v)<2097152
sys.stdout.buffer.write(v)
EOS
'''
subprocess.run(['sh','-n'],input=cmd,text=True,check=True)
compile(cmd.split("<<'EOS'\n")[1].split('\nEOS')[0],'board','exec')
def split(b):return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
def number(line):return int(line.split(b',',2)[1])
if sys.argv[2]=='dry':print('SSH',len(cmd));sys.exit()
cfg=m['windows'](type('Win',(),{'POWERSHELL':'powershell.exe'}),r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=22)
assert r.returncode==0 and not r.stderr and r.stdout.count(b'\n!RING_START\n')==1
raw,b=r.stdout.split(b'\n!RING_START\n')
assert raw.split(b'\n',1)[0]==b'5cb52603ae3f4902b09882ff368839e7f071f75cb0e39268eb8e0cae86740cb3'
d=Path.home()/'.local/share/e850-evidence/e850-xfce-live-ut1rcslb'
with (d/'after.kmsg').open('xb') as f:f.write(b)
print(len(b),hashlib.sha256(b).hexdigest())
a=(d.parent/'e850-ov-gui-w461butj/kernel.kmsg').read_bytes()
rows=split(a)
for c in ((d.parent/'e850-xfce-live-hbancr8m/after.kmsg').read_bytes()+b'!EPIPE\n'+(d.parent/'e850-xfce-live-2laz4o0n/after.kmsg').read_bytes()+b'!EPIPE\n'+b).split(b'!EPIPE\n'):
 for r in split(c):
  i=number(r)
  if i<len(rows):assert rows[i]==r
  else:assert i==len(rows);rows.append(r)
m=b''.join(rows)[:327714]
assert hashlib.sha256(m).hexdigest()=='e846317c88a1bc4383cc156864bd823c5c8f863154e1d1dae04a3b8cc788655d'
print(len(rows),len(split(m)))
for r in rows[max(len(rows)-68,3847):]:
 msg=r.split(b';',1)[1].split(b'\n',1)[0]
 if number(r)<4040 or re.search(rb'(?i)dma (?:on|off)|mismatch|bigger|shot|overlap|error|stop|suspend|close|WARN|ERR|ov5647|thermal',msg):
  print(number(r),r.split(b',')[2].decode(),re.sub(rb'0x[0-9a-fA-F]{6,}|[0-9a-f]{12,}',b'ADDR',msg)[:115].decode(errors='replace'))
PY
```

### 세 번째 창의 갱신 여부

WSL Ubuntu · SHA256 `5c94635844a59a9775bce9d24ea4669292fe65a990784599cc6d6dbe6c41a495`

```bash
python3 -I - pair live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[2]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
import os,time,shlex,tempfile
src=Path('tools/desktop/e850-xfce.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='3000561dd8d3bb061e040d27c6bfac69ba264b3d3fe38c99470fa8d0a819cad9'
compile(src,'xfce','exec')
capture=runpy.run_path('tools/desktop/install-desktop.py')['CAPTURE']
compile(capture,'capture','exec')
os.umask(0o077)
cmd="set -eu\ntest \"$(id -u)\" -ge 1000\ntest \"$(tr -d \"\\n\" </proc/sys/kernel/random/boot_id|sha256sum|cut -d\" \" -f1)\" = d654d9229ab504141e0f8f3d2144084b9ef859a8566a0d14aa6867f72e3cc01b\nu=$(id -un)\ncd /run/e850-desktop-$u\ntest \"$(stat -c %u .)\" = \"$(id -u)\"\ntest \"$(stat -c %a .)\" = 700\nexport DISPLAY=:90 XAUTHORITY=$PWD/Xauthority XDG_RUNTIME_DIR=$PWD HOME=$PWD/workspace\nsystemctl is-active -q \"e850-desktop@$u.service\"\nfor t in /sys/class/thermal/thermal_zone*/temp;do n=$(cat \"$t\");test \"$n\" -gt 10000 && test \"$n\" -le 44000 || exit 2;done\nfor app in xfdesktop xfce4-panel;do if pgrep -xu \"$(id -u)\" \"$app\" >/dev/null;then exit 3;fi;done\nmkdir -m 700 -p \"$HOME\"\nexec timeout -k 8s 42s dbus-run-session -- python3 -I -\n"
subprocess.run(['bash','-n','-c',cmd],check=True)
def ssh(cmd):return ['ssh.exe','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd]
src=Path('tools/desktop/e850-preview.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814'
setup=cmd.split('for t in')[0]+r'''
cd ov-dc2ac3627b4d
for i in $(seq 1 24);do
 if grep -qE '^HOLD|DISPLAY_ERROR|Traceback' view.log;then break;fi
 sleep .4
done
cat view.log
echo '!SUMMARY'
if test -r /run/e850-ov-display-dc2ac3627b4d/cycle/timing.json;then cat /run/e850-ov-display-dc2ac3627b4d/cycle/timing.json;fi
'''
import json
r=subprocess.run(ssh(setup),capture_output=True,timeout=22)
print('LOG',r.returncode,len(r.stdout),r.stderr[:105])
assert not r.returncode
a,b=r.stdout.split(b'!SUMMARY\n')
print(a[:150],a[-140:])
with tempfile.NamedTemporaryFile(dir=Path.home()/'.local/share/e850-evidence',prefix='e850-live-summary-',delete=False) as f:
 f.write(r.stdout)
 print(Path(f.name).name,hashlib.sha256(r.stdout).hexdigest())
if b:
 rows=json.loads(b)
 print(len(rows),rows[0],rows[-1],(len(rows)-1)*1e9/(rows[-1]['stamp']-rows[0]['stamp']))
 q=[list(map(int,l.split()[1:])) for l in a.splitlines() if l.startswith(b'SHOW ')]
 u=subprocess.run(ssh(cmd.split('u=$(id -un)')[0]+'cat /run/e850-ov-display-dc2ac3627b4d/cycle/clocks.json'),capture_output=True,timeout=12,check=True)
 f=Path(f.name+'.freq')
 f.write_bytes(u.stdout)
 clocks=json.loads(u.stdout);samples=clocks['samples']
 print(f.name,hashlib.sha256(u.stdout).hexdigest(),len(samples))
 for i,name in enumerate(clocks['names']):
  print(name,samples[0][3][i],set(x[3][i] for x in samples[1:-1]),samples[-1][3][i])
 if len(q)>=2:
  print('display', (q[-1][2]-1)*1e9/(q[-1][3]-q[0][3]))
PY
```

### 연속된 세 실행의 번호·바이트 대조

WSL Ubuntu · SHA256 `87c9929c336b4ee92f1b74c59cbfbe2ecd50dd429865221ba0f06418ec02ea6d`

```bash
python3 -I - <<'PY'
from pathlib import Path
import runpy,re,hashlib
d=Path.home()/'.local/share/e850-evidence'
a=(d/'e850-ov-gui-w461butj/kernel.kmsg').read_bytes()
b=(d/'e850-xfce-live-hbancr8m/after.kmsg').read_bytes()
def entries(b):
 return re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',b)[1:]
rows=entries(a)
for log in [b,(d/'e850-xfce-live-2laz4o0n/after.kmsg').read_bytes(),(d/'e850-xfce-live-ut1rcslb/after.kmsg').read_bytes()]:
 for x in [v for part in log.split(b'!EPIPE\n') for v in entries(part)]:
  n=int(x.split(b',',2)[1])
  if n<len(rows):assert rows[n]==x
  else:assert n==len(rows);rows.append(x)
for n in [4086]:
 z=b''.join(rows[:n]); print(n,len(z),hashlib.sha256(z).hexdigest())
for r in rows:
 if 4039<=int(r.split(b',')[1])<=4058 or 4060<=int(r.split(b',')[1]) or b'0100=01' in r or b'Lost start' in r:
  print(r.split(b'\n')[0][:210].decode(errors='replace'))
PY
```

### 실행 소스 식별

- Open-E850.ps1 `bb2c6f031577b73ab107de6023c7913ba9e093a3852408da915ea4e100d79bac`, e850-preview.py `e1fa46e4550f79793a9780262abb8f8de725bf8a09335bc3e66833a31baac814`, e850-ov-raw-pair.py `66842467a1ee1a54ca5ba258517b89ad115ba12d9b9b132d9f319ed6c57ae7a4`. 최초 실험은 마지막 파일에서 `if previous and index != selected:`가 `if previous and (index != selected or selected != hold):`였던 판본이다. 실행 순서와 오류는 [실험 이력](../EXPERIMENT_LOG.md)에 기록했다. 이 문서의 개별 코드는 당시 조건에서만 사용한 기록이다. 기존 RAM 경로와 부팅 식별자를 재사용하지 않는다.

# STEP 29-3: install validated LDFW and fixed initramfs as NEW files on p24.
# No firmware execution, GPT/env writes or reboot. Existing files retained.
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$tag='E850_'+[guid]::NewGuid().ToString('N').Substring(0,12)
$dir=Join-Path $env:PUBLIC ('e850-install-'+(Get-Date -Format yyyyMMdd-HHmmss)+'-'+$tag)
[IO.Directory]::CreateDirectory($dir)|Out-Null
$log=Join-Path $dir 'result.log'
$p=$null
function Note([string]$s){Write-Host $s;[IO.File]::AppendAllText($log,$s+"`r`n")}
function Reply([string]$pattern,[int]$seconds=30){
    $sw=[Diagnostics.Stopwatch]::StartNew();$s=''
    while($sw.Elapsed.TotalSeconds -lt $seconds){
        $s+=$p.ReadExisting()
        if($s -match ('(?m)^'+$tag+' ERROR ([^\r\n]+)')){throw $Matches[1]}
        $m=[regex]::Match($s,$pattern);if($m.Success){return $m}
        if($s.Length -gt 200000){throw 'Unexpected serial output size'}
        Start-Sleep -Milliseconds 20
    }
    Note ('Reply tail: '+$s.Substring([Math]::Max(0,$s.Length-1000)))
    throw 'Serial timeout; no automatic retry'
}
function Command([string]$cmd){
    $mark=$tag+'_'+[guid]::NewGuid().ToString('N').Substring(0,8)
    $p.Write(('({0}); printf ''\n%s %s\n'' ''{1}'' "$?"' -f $cmd,$mark)+"`r")
    $m=Reply ('(?m)^'+$mark+' ([0-9]+)\r?\n') 25
    if($m.Groups[1].Value -ne '0'){throw 'Target setup command failed'}
}
$items=@(
    @{Name='LDFW';Rel='e850-96-dltool\images\ldfw.img';Size=4112384;SHA='b9695a932133e3a85996ca88b0cd4ec85a04b99fda77d836ec877b946b9749be'},
    @{Name='INITRAMFS';Rel='linux510-out-base\storage-identityfix-ysudvdoi\initramfs-e850-storage-identityfix.cpio.gz';Size=2336458;SHA='60a7f618f458d86d508a0413ec18a1742220cfa01438d367f9240d2ba42bffcf'}
)
$target=@'
import os, sys, tty, termios, hashlib, tempfile, select, time
T='__TAG__'
items=[('LDFW','/EFI/firmware/ldfw.bin',4112384,'b9695a932133e3a85996ca88b0cd4ec85a04b99fda77d836ec877b946b9749be'),('INITRAMFS','/boot/initramfs-e850-storage-identityfix.cpio.gz',2336458,'60a7f618f458d86d508a0413ec18a1742220cfa01438d367f9240d2ba42bffcf')]
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(p):
    with open(p,'rb') as f: return hashlib.sha256(f.read()).hexdigest()
def say(s): print('\n'+T+' '+s,flush=True)
def readn(n):
    b=bytearray();end=time.monotonic()+60
    while len(b)<n:
        if not select.select([0],[],[],max(0,end-time.monotonic()))[0]: raise TimeoutError('serial receive timeout')
        c=os.read(0,n-len(b))
        if not c: raise EOFError('serial EOF')
        b.extend(c)
    return bytes(b)
def directory(p):
    if not os.path.exists(p): os.mkdir(p,0o755)
    need(os.path.isdir(p) and os.path.realpath(p)==p and os.stat(p).st_dev==os.stat('/').st_dev,'Unexpected directory: '+p)
def fsync_dir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
old=termios.tcgetattr(0);tmp=None
try:
    tty.setraw(0)
    need(os.geteuid()==0 and open('/proc/1/comm').read().strip()=='systemd','Wrong PID1 or user')
    need(any(x[:3]==['/dev/mmcblk0p24','/','ext4'] and 'rw' in x[3].split(',') for x in map(str.split,open('/proc/mounts'))),'Wrong root mount')
    need(open('/sys/block/mmcblk0boot1/force_ro').read().strip()=='1','Boot1 read-only policy changed')
    need(os.path.realpath('/boot')=='/boot' and os.stat('/boot').st_dev==os.stat('/').st_dev,'Wrong boot directory')
    need(sha('/boot/initramfs-e850-storage.cpio.gz')=='7671d90d4d2526be2cd0f1550ee349c39c9b43aa0977b9523227ff54df38fd5d','Original archive changed')
    with open('/dev/mmcblk0p24','rb',buffering=0) as f:
        f.seek(1128);need(f.read(16).hex()=='91c587073ba34eff9441f4288b5426e1','Root UUID mismatch')
    directory('/EFI');directory('/EFI/firmware')
    for name,path,n,want in items:
        if os.path.lexists(path):
            need(os.path.isfile(path) and not os.path.islink(path) and sha(path)==want,'Existing file differs: '+path)
            say('SKIP '+name+' '+want);continue
        parent=os.path.dirname(path)
        fd,tmp=tempfile.mkstemp(prefix='.e850-new-',dir=parent)
        say('SEND '+name)
        h=hashlib.sha256()
        with os.fdopen(fd,'wb') as f:
            for i in range(0,n,16384):
                b=readn(min(16384,n-i));f.write(b);h.update(b);say('ACK '+name+' '+str(i+len(b)))
            f.flush();os.fsync(f.fileno())
        need(h.hexdigest()==want,'Transfer SHA mismatch: '+name)
        os.chmod(tmp,0o644);os.link(tmp,path);os.unlink(tmp);tmp=None
        fsync_dir(parent);need(sha(path)==want,'Installed SHA mismatch: '+name)
        say('INSTALLED '+name+' '+want)
    fsync_dir('/EFI');fsync_dir('/');say('COMPLETE')
except Exception as e:
    say('ERROR '+str(e).replace('\n',' '))
finally:
    if tmp is not None:
        try: os.unlink(tmp)
        except OSError: pass
    termios.tcsetattr(0,termios.TCSANOW,old)
'@
try{
    Note "LOG: $log"
    $backup=Join-Path $env:PUBLIC 'e850-repair-v2-20261207-153039-E850_4c5e1dc286a4'
    $expected=@{'gpt-primary.bin'='c0112a492a70d0f2f2be0a52fb7fdb43e26fb9cec0fcc0821c91b8836e9ef345';'gpt-tail.bin'='5f4d7bdbee52d1b58a8f7aa51ca77b0091d8e5ab5332e31478b44e08bb8127f3';'boot1-env.bin'='fa43239bcee7b97ca62f007cc68487560a39e19f74f3dde7486db3f98df8e471'}
    foreach($name in $expected.Keys){if((Get-FileHash -LiteralPath (Join-Path $backup $name) -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected[$name]){throw 'Local backup mismatch'}}
    Note 'Existing metadata backups verified locally (not full eMMC recovery)'
    $root='\\wsl.localhost\Ubuntu-24.04\home\hyunginkim\soc-project'
    if(-not(Test-Path -LiteralPath $root)){$root=$root.Replace('wsl.localhost','wsl$')}
    foreach($item in $items){
        $path=Join-Path $root $item.Rel;$bytes=[IO.File]::ReadAllBytes($path)
        if($bytes.Length -ne $item.Size -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $item.SHA){throw ('Source mismatch: '+$item.Name)}
        $item.Bytes=$bytes
    }
    if((Read-Host 'Install two new files on Debian p24 only; retain original files; no reboot. Type INSTALL') -ne 'INSTALL'){throw 'Not approved'}
    $d=@(Get-PnpDevice -PresentOnly -Class Ports|Where-Object{$_.Status -eq 'OK' -and $_.InstanceId -match 'VID_1D6B&PID_0104' -and $_.FriendlyName -match '\(COM12\)$'})
    if($d.Count -ne 1){throw 'Expected COM12 ACM not found'}
    $p=New-Object System.IO.Ports.SerialPort('COM12',115200,'None',8,'One')
    $p.DtrEnable=$true;$p.RtsEnable=$true;$p.ReadBufferSize=1048576;$p.WriteBufferSize=65536;$p.WriteTimeout=15000;$p.Open()
    $p.Write("`r");Start-Sleep -Milliseconds 500
    $code=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($target.Replace('__TAG__',$tag)))
    $remote='/run/'+$tag+'.b64';$py='/run/'+$tag+'.py'
    Command ('test ! -e '+$remote+' && test ! -e '+$py+' && umask 077 && : > '+$remote)
    for($i=0;$i -lt $code.Length;$i+=1000){Command ('printf %s '+$code.Substring($i,[Math]::Min(1000,$code.Length-$i))+' >> '+$remote)}
    Command ('base64 -d '+$remote+' > '+$py+' && python3 -m py_compile '+$py)
    # Start receiver; retain trailing bytes in the serial buffer across markers.
    $p.Write('python3 -u '+$py+"`r")
    $pending=''
    function Take([string]$pattern,[int]$seconds=45){
        $sw=[Diagnostics.Stopwatch]::StartNew()
        while($sw.Elapsed.TotalSeconds -lt $seconds){
            $script:pending+=$p.ReadExisting()
            if($script:pending -match ('(?m)^'+$tag+' ERROR ([^\r\n]+)')){throw $Matches[1]}
            $m=[regex]::Match($script:pending,$pattern)
            if($m.Success){$script:pending=$script:pending.Substring($m.Index+$m.Length);return $m}
            if($script:pending.Length -gt 200000){throw 'Unexpected transfer response size'}
            Start-Sleep -Milliseconds 15
        }
        throw 'Transfer timeout; no automatic retry'
    }
    foreach($item in $items){
        $name=$item.Name;$sha=$item.SHA;$bytes=$item.Bytes
        $m=Take ('(?m)^'+$tag+' (SEND '+$name+'|SKIP '+$name+' '+$sha+')\r?\n') 45
        if($m.Groups[1].Value.StartsWith('SKIP')){Note "$name ALREADY_PRESENT $sha";continue}
        for($i=0;$i -lt $bytes.Length;$i+=16384){
            $n=[Math]::Min(16384,$bytes.Length-$i);$p.Write($bytes,$i,$n)
            $null=Take ('(?m)^'+$tag+' ACK '+$name+' '+($i+$n)+'\r?\n') 45
            if(($i+$n)%524288 -eq 0 -or $i+$n -eq $bytes.Length){Note "$name $($i+$n)/$($bytes.Length)"}
        }
        $null=Take ('(?m)^'+$tag+' INSTALLED '+$name+' '+$sha+'\r?\n') 45
        Note "$name INSTALL_PASS $sha"
    }
    $null=Take ('(?m)^'+$tag+' COMPLETE\r?\n') 45
    Note 'INSTALL_COMPLETE: two files verified; no GPT/env write, firmware execution or reboot'
}catch{Note ('STOP: '+$_.Exception.Message);Note 'Preserve board power and log; no automatic retry.'}
finally{if($p -and $p.IsOpen){$p.Close()};Write-Host "UPLOAD ONLY: $log"}

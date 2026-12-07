# STEP 29-1: source review and bounded metadata backups; no device writes.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$tag = 'E850_' + [guid]::NewGuid().ToString('N').Substring(0,12)
$dir = Join-Path $env:PUBLIC ('e850-repair-' + (Get-Date -Format yyyyMMdd-HHmmss) + '-' + $tag)
[IO.Directory]::CreateDirectory($dir) | Out-Null
$log = Join-Path $dir 'result.log'
$p = $null
function Note([string]$s) { Write-Host $s; [IO.File]::AppendAllText($log,$s+"`r`n") }
function Collect([string]$cmd,[int]$limit=25) {
    $m = $tag + '_' + [guid]::NewGuid().ToString('N').Substring(0,8)
    $p.Write(('printf ''\n%s\n'' ''{0}_BEGIN''; {1}; printf ''\n%s %s\n'' ''{0}_END'' "$?"' -f $m,$cmd)+"`r")
    $pat = '(?ms)^'+$m+'_BEGIN\r?\n(.*?)\r?\n'+$m+'_END ([0-9]+)\r?\n'
    $sw=[Diagnostics.Stopwatch]::StartNew(); $sb=New-Object Text.StringBuilder
    while($sw.Elapsed.TotalSeconds -lt $limit) {
        $chunk=$p.ReadExisting()
        if($chunk.Length -gt 0) {
            [void]$sb.Append($chunk)
            if($sb.Length -gt 600000){throw 'Unexpected serial output size'}
            if($sb.ToString().Contains($m+'_END ')) {
                $match=[regex]::Match($sb.ToString(),$pat)
                if($match.Success){return @{Text=$match.Groups[1].Value;RC=[int]$match.Groups[2].Value}}
            }
        }
        Start-Sleep -Milliseconds 20
    }
    $match=[regex]::Match($sb.ToString(),$pat)
    if($match.Success){return @{Text=$match.Groups[1].Value;RC=[int]$match.Groups[2].Value}}
    throw ('Serial result timeout: '+$cmd)
}
function Evidence([string]$name,[string]$cmd,[int]$limit=25) {
    $r=Collect $cmd $limit
    Note ("=== $name ===`n"+$r.Text+"`nRC="+$r.RC)
    return $r
}
function Backup([string]$name,[string]$dev,[long]$start,[int]$count) {
    $cmd="bash -o pipefail -c 'dd if=$dev bs=512 skip=$start count=$count status=none | base64 -w 76'"
    $r=Collect $cmd 45
    if($r.RC -ne 0){throw "$name read failed: RC=$($r.RC)"}
    $b=[Convert]::FromBase64String($r.Text -replace '\s','')
    if($b.Length -ne 512*$count){throw "$name length mismatch"}
    $file=Join-Path $dir $name
    [IO.File]::WriteAllBytes($file,$b)
    $hash=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
    $check=Collect "bash -o pipefail -c 'dd if=$dev bs=512 skip=$start count=$count status=none | sha256sum'" 30
    if($check.RC -ne 0 -or $check.Text -notmatch ('^'+$hash+'\s')){throw "$name target/host hash mismatch"}
    Note "BACKUP_PASS $name bytes=$($b.Length) sha256=$hash"
}
$probe=@'
#!/bin/bash
U="$HOME/soc-project/u-boot"
K="$HOME/soc-project/linux510-vendor"
F="$HOME/soc-project/e850-96-dltool/images/ldfw.img"
D="$1"
printf '\n=== LOCAL LDFW CANDIDATE ===\n'
stat -c '%n %s bytes' "$F"; sha256sum "$F"; file "$F"; od -An -tx1 -N64 "$F"
git -C "$HOME/soc-project/e850-96-dltool" rev-parse HEAD
git -C "$HOME/soc-project/e850-96-dltool" ls-files --stage -- images/ldfw.img
printf '\n=== ACTUAL U-BOOT SOURCE ===\n'
git -C "$U" rev-parse HEAD
git -C "$U" status --short -- board/samsung/e850-96 drivers/mmc/exynos_dw_mmc.c
cat "$U/board/samsung/e850-96/fw.c"
grep -n -B8 -A20 -E 'load_ldfw|bootdevpart|bootdevnum|LDFW_NWD' "$U/board/samsung/e850-96/e850-96.c"
grep -n -E '^CONFIG_(ENV_SIZE|ENV_OFFSET|ENV_OFFSET_REDUND|ENV_IS_IN_MMC|ENV_MMC_DEVICE_INDEX|ENV_MMC_EMMC_HW_PARTITION|SYS_REDUNDAND_ENVIRONMENT|CMD_SAVEENV|CMD_EXT4|CMD_FAT|FS_EXT4)=' "$U/.config"
printf '\n=== ACTUAL VENDOR KERNEL FMP/SMU SOURCE ===\n'
git -C "$K" rev-parse HEAD
git -C "$K" grep -n -A18 -B12 -e 'Fail smc call for FMP_SECURITY' -e 'Fail smc call for SMU_INIT/RESUME' -e 'Fail to initialize access control' -- drivers/mmc
printf '\n=== KERNEL CONFIG ===\n'
grep -E '^(CONFIG_(AUTOFS_FS|FHANDLE|HW_RANDOM|EFI|RANDOM_TRUST_CPU|MMC_CQHCI)=|# CONFIG_(AUTOFS_FS|FHANDLE|HW_RANDOM|EFI|RANDOM_TRUST_CPU|MMC_CQHCI) is not set)' "$HOME/soc-project/linux510-out-base/systemd-kernel-RgINyh/.config" 2>/dev/null
printf '\n=== BACKUP METADATA ANALYSIS (host only) ===\n'
python3 - "$D" <<'PY'
import pathlib,struct,zlib,sys
p=pathlib.Path(sys.argv[1]); c=lambda x:zlib.crc32(x)&0xffffffff
for name,off in [('gpt-primary.bin',512),('gpt-tail.bin',33*512)]:
 f=p/name
 if not f.is_file(): continue
 b=f.read_bytes(); h=b[off:off+512]
 print(name,'signature',repr(h[:8]))
 if h[:8]!=b'EFI PART': continue
 sz,stored=struct.unpack_from('<II',h,12)
 if not 92<=sz<=512: print('INVALID_HEADER_SIZE',sz); continue
 q=bytearray(h[:sz]); q[16:20]=b'\0'*4
 my,alt,first,last=struct.unpack_from('<QQQQ',h,24)
 entry,n,esize,ecrc=struct.unpack_from('<QIII',h,72)
 print('header CRC stored/calculated',hex(stored),hex(c(q)),'LBA',my,'alternate',alt,'usable',first,last,'entry LBA',entry,'count',n,'entry size',esize,'entry CRC',hex(ecrc))
 base=0 if name=='gpt-primary.bin' else int((p/'disk-sectors.txt').read_text())-34
 rel=(entry-base)*512
 if 0<=rel and 0<n*esize<=len(b)-rel: print('entry CRC calculated',hex(c(b[rel:rel+n*esize])))
 else: print('entry array not fully captured or header geometry invalid')
f=p/'boot1-env.bin'
if f.is_file():
 b=f.read_bytes()
 for off in (0,65536):
  q=b[off:off+65536]
  if len(q)==65536:
   print('ENV offset',hex(off),'stored CRC',hex(struct.unpack_from('<I',q)[0]),'nonredundant CRC',hex(c(q[4:])),'redundant CRC',hex(c(q[5:])),'flag',hex(q[4]))
print('Metadata checks are not a full recovery backup.')
PY
'@
$probeName='host-review.sh'; $probePath=Join-Path $dir $probeName
[IO.File]::WriteAllText($probePath,($probe.Replace("`r`n","`n")+"`n"),[Text.Encoding]::ASCII)
try {
    Note "LOG: $log"
    $d=@(Get-PnpDevice -PresentOnly -Class Ports | Where-Object { $_.Status -eq 'OK' -and $_.InstanceId -match 'VID_1D6B&PID_0104' -and $_.FriendlyName -match '\(COM12\)$' })
    if($d.Count -ne 1){throw 'Expected E850 COM12 not found'}
    $p=New-Object System.IO.Ports.SerialPort('COM12',115200,'None',8,'One')
    $p.DtrEnable=$true;$p.RtsEnable=$true;$p.ReadBufferSize=1048576;$p.WriteTimeout=10000;$p.Open()
    $p.Write("`r"); Start-Sleep -Milliseconds 500
    $g=Evidence 'LIVE DEBIAN GUARD' 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; cat /sys/block/mmcblk0boot1/force_ro; cat /sys/block/mmcblk0/queue/logical_block_size; cat /sys/block/mmcblk0/size'
    $lines=@($g.Text -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    if($g.RC -ne 0 -or $lines.Count -ne 5 -or $lines[0] -ne 'systemd' -or $lines[1] -notmatch '^/dev/mmcblk0p24\s+ext4\s+rw(?:,|$)' -or $lines[2] -ne '1' -or $lines[3] -ne '512' -or $lines[4] -notmatch '^\d+$'){throw 'Wrong live board/root or boot1 read-only policy'}
    $sectors=[long]$lines[4]; if($sectors -lt 122142640 -or $sectors -gt 130000000){throw 'Unexpected eMMC geometry'}
    $null=Evidence 'RNG CURRENT STATE' 'cat /proc/sys/kernel/random/entropy_avail; cat /sys/class/misc/hw_random/rng_current; cat /sys/class/misc/hw_random/rng_available; true'
    $null=Evidence 'FAILED SERVICES' 'systemctl --failed --no-pager; systemctl is-system-running; true'
    $null=Evidence 'RELEVANT KERNEL WARNINGS' 'dmesg | grep -Ei "FMP_SECURITY|SMU_INIT|access control|alternate GPT|TRNG|hwrng|crng init|autofs|I/O error|mmc.*(error|timeout)|kernel panic" | tail -n 80; true'
    $null=Evidence 'BOOT FILES' 'ls -l /boot; cat /etc/fstab'
    [IO.File]::WriteAllText((Join-Path $dir 'disk-sectors.txt'),[string]$sectors)
    Backup 'gpt-primary.bin' '/dev/mmcblk0' 0 34
    Backup 'gpt-tail.bin' '/dev/mmcblk0' ($sectors-34) 34
    Backup 'boot1-env.bin' '/dev/mmcblk0boot1' 0 256
    Note 'READ_ONLY_METADATA_BACKUPS_COMPLETE (not full eMMC backup)'
} catch { Note ('TARGET_STOP: '+$_.Exception.Message) }
finally { if($p -and $p.IsOpen){$p.Close()} }
try {
    if($env:PUBLIC -ne 'C:\Users\Public'){throw 'Unexpected PUBLIC path'}
    $wslDir='/mnt/c/Users/Public/'+[IO.Path]::GetFileName($dir)
    $old=$ErrorActionPreference
    try {
        $ErrorActionPreference='Continue'
        & wsl.exe -d Ubuntu-24.04 -- bash "$wslDir/$probeName" "$wslDir" 2>&1 | ForEach-Object {Note ([string]$_)}
        Note "WSL_RC=$LASTEXITCODE"
    } finally {$ErrorActionPreference=$old}
} catch { Note ('HOST_STOP: '+$_.Exception.Message) }
Note 'DONE: no firmware loaded, no GPT/env writes, no reboot. Keep binary backups locally.'
Write-Host "UPLOAD ONLY: $log"

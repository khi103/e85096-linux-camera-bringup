# E850 STEP 5-9-10-27: one read-only target + WSL capture.
# Run from the existing PowerShell window that owns COM12 ($p).
param(
    [Parameter(Mandatory=$true)]
    [System.IO.Ports.SerialPort]$Port
)
$ErrorActionPreference = 'Stop'
$tag = [guid]::NewGuid().ToString('N').Substring(0,12)
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$log = Join-Path $env:PUBLIC "e850-preflight-$stamp-$tag.log"
$writer = [System.IO.StreamWriter]::new([System.IO.File]::Open($log,'CreateNew','Write','Read'),[System.Text.UTF8Encoding]::new($false))
$writer.AutoFlush = $true
$targetDone = $false
$hostDone = $false
$finished = 0
$items = @(
    @{ Name='KERNEL'; Command='uname -r' },
    @{ Name='CMDLINE'; Command='cat /proc/cmdline' },
    @{ Name='MOUNTS'; Command='cat /proc/mounts' },
    @{ Name='ENTROPY'; Command='cat /proc/sys/kernel/random/entropy_avail' },
    @{ Name='HWRNG'; Command='ls -l /dev/hwrng' },
    @{ Name='INFLIGHT'; Command='cat /sys/block/mmcblk0/inflight' },
    @{ Name='BOOT1_FORCE_RO'; Command='cat /sys/block/mmcblk0boot1/force_ro' }
)
Write-Host "LOG: $log"
try {
    $writer.WriteLine('STEP 5-9-10-27: read-only preflight; no reboot, mount, flash or firmware load')
    try {
        if (-not $Port.IsOpen -or $Port.PortName -ne 'COM12') { throw 'Expected existing open COM12' }
        foreach ($item in $items) {
            $marker = "E850_PF_${tag}_$finished"
            $pattern = '(?m)^' + [regex]::Escape($marker) + ' ([0-9]+)\r?\n'
            $wire = '{0}; printf ''\n%s %s\n'' ''{1}'' "$?"' -f $item.Command,$marker
            $writer.WriteLine("`n=== $($item.Name) ===")
            $writer.WriteLine("COMMAND: $($item.Command)")
            Write-Host "Collecting $($item.Name)"
            $Port.Write($wire + "`r")
            $clock = [System.Diagnostics.Stopwatch]::StartNew()
            $tail = ''
            $matched = $false
            while ($clock.Elapsed.TotalSeconds -lt 20) {
                $chunk = $Port.ReadExisting()
                if ($chunk.Length -eq 0) { Start-Sleep -Milliseconds 30; continue }
                $writer.Write($chunk)
                $tail += $chunk
                $match = [regex]::Match($tail,$pattern)
                if ($match.Success) {
                    $writer.WriteLine("`nHOST_SECTION_RC: $($match.Groups[1].Value)")
                    $matched = $true
                    break
                }
                if ($tail.Length -gt 512) { $tail = $tail.Substring($tail.Length - 512) }
            }
            if (-not $matched) { throw "Timeout in $($item.Name); no retry" }
            $finished++
        }
        $targetDone = $true
    } catch {
        $writer.WriteLine("TARGET_STOP: $($_.Exception.Message)")
        Write-Warning $_.Exception.Message
    }
    try {
        if ($env:PUBLIC -ne 'C:\Users\Public') { throw 'Unexpected PUBLIC path; WSL search not run' }
        $probeName = "e850-preflight-host-$tag.sh"
        $probe = Join-Path $env:PUBLIC $probeName
        $hostProbe = @'
set -o pipefail
printf '\n=== HOME LDFW CANDIDATES ===\n'
timeout 60s find "$HOME" -maxdepth 7 -type f -iname '*ldfw*' -print 2>/dev/null
printf 'SEARCH_RC=%s\n' "$?"
printf '\n=== U-BOOT CONFIG AND ENV SETTINGS ===\n'
timeout 60s find "$HOME" -maxdepth 6 -type f -path '*/u-boot*/.config' -print0 2>/dev/null |
while IFS= read -r -d '' cfg; do
    printf '\nCONFIG: %s\n' "$cfg"
    grep -E '^(CONFIG_ENV_(IS_IN_MMC|IS_NOWHERE|MMC_DEVICE_INDEX|MMC_EMMC_HW_PARTITION|OFFSET|OFFSET_REDUND|SIZE|SECT_SIZE)|CONFIG_SYS_MMC_ENV_(DEV|PART)|CONFIG_SYS_REDUNDAND_ENVIRONMENT|CONFIG_CMD_(BOOTI|FASTBOOT|EXT4|FS_GENERIC|SOURCE|CRC32))=|^# CONFIG_ENV_' "$cfg" || true
done
printf 'SEARCH_RC=%s\n' "$?"
printf '\n=== WINDOWS PUBLIC LDFW CANDIDATES ===\n'
timeout 60s find /mnt/c/Users/Public -maxdepth 4 -type f -iname '*ldfw*' -print 2>/dev/null
printf 'SEARCH_RC=%s\n' "$?"
printf '\n=== FIXED INITRAMFS PRESENCE ===\n'
stat -c '%n %s bytes' "$HOME/soc-project/linux510-out-base/storage-identityfix-ysudvdoi/initramfs-e850-storage-identityfix.cpio.gz"
printf 'STAT_RC=%s\n' "$?"
printf '\n=== HOST SEARCH COMPLETE ===\n'
'@
        [System.IO.File]::WriteAllText($probe,($hostProbe.Replace("`r`n","`n") + "`n"),[System.Text.Encoding]::ASCII)
        $writer.WriteLine("`n=== WSL HOST PREFLIGHT ===")
        Write-Host 'Collecting WSL firmware and U-Boot configuration candidates'
        $oldEap = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            & wsl.exe -d Ubuntu-24.04 -- bash "/mnt/c/Users/Public/$probeName" 2>&1 | ForEach-Object {
                $writer.WriteLine([string]$_)
                Write-Host ([string]$_)
            }
            $rc = $LASTEXITCODE
        } finally { $ErrorActionPreference = $oldEap }
        $writer.WriteLine("HOST_PROBE_RC: $rc")
        $hostDone = ($rc -eq 0)
    } catch {
        $writer.WriteLine("HOST_STOP: $($_.Exception.Message)")
        Write-Warning $_.Exception.Message
    }
} finally {
    $writer.WriteLine("TARGET_SECTIONS: $finished/$($items.Count)")
    $writer.WriteLine("TARGET_CAPTURE_COMPLETE: $targetDone")
    $writer.WriteLine("HOST_CAPTURE_COMPLETE: $hostDone")
    $writer.Dispose()
}
Write-Host "TARGET_CAPTURE_COMPLETE: $targetDone; HOST_CAPTURE_COMPLETE: $hostDone"
Write-Host "UPLOAD THIS LOG: $log"
Get-FileHash -LiteralPath $log -Algorithm SHA256
# No port close/reset, no board-state changes. A capture is not a boot PASS.

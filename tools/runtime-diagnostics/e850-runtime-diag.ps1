# Read-only runtime evidence capture using the already-open E850 COM12 session.
# Windows PowerShell 5.1+. Run in the same session that owns $p.
param(
    [Parameter(Mandatory=$true)]
    [System.IO.Ports.SerialPort]$Port
)

$ErrorActionPreference = 'Stop'
if (-not $Port.IsOpen -or $Port.PortName -ne 'COM12') {
    throw 'Expected the existing open E850 COM12 connection. No port opened.'
}

$tag = [guid]::NewGuid().ToString('N').Substring(0,12)
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$log = Join-Path $env:PUBLIC "e850-runtime-$stamp-$tag.log"
$items = @(
    @{ Name='CMDLINE'; Command='cat /proc/cmdline' },
    @{ Name='PARTITIONS'; Command='cat /proc/partitions' },
    @{ Name='MOUNTS'; Command='cat /proc/mounts' },
    @{ Name='MODULES'; Command='cat /proc/modules' },
    @{ Name='PROCESSES'; Command='ps' },
    @{ Name='PID1'; Command='tr ''\000'' '' '' < /proc/1/cmdline' },
    @{ Name='PID1_STATUS'; Command='cat /proc/1/status' },
    @{ Name='HELPER_FILES'; Command='ls -l /init /bin/stage1-usb /bin/stage1-storage' },
    @{ Name='INIT'; Command='cat /init' },
    @{ Name='USB_HELPER'; Command='cat /bin/stage1-usb' },
    @{ Name='STORAGE_HELPER'; Command='cat /bin/stage1-storage' },
    @{ Name='DMESG'; Command='dmesg' }
)

$stream = [System.IO.File]::Open($log, 'CreateNew', 'Write', 'Read')
$writer = [System.IO.StreamWriter]::new($stream, [System.Text.UTF8Encoding]::new($false))
$writer.AutoFlush = $true
$complete = $false
$finished = 0
$nonzero = 0
$stopReason = ''
Write-Host "LOG: $log"
try {
    $writer.WriteLine('E850 read-only runtime capture; serial text, not raw UART bytes')
    foreach ($item in $items) {
        $marker = "E850_END_${tag}_$finished"
        $pattern = '(?m)^' + [regex]::Escape($marker) + ' ([0-9]+)\r?\n'
        $wire = '{0}; printf ''\n%s %s\n'' ''{1}'' "$?"' -f $item.Command,$marker
        $writer.WriteLine("`n=== $($item.Name) ===")
        $writer.WriteLine("COMMAND: $($item.Command)")
        Write-Host "Collecting $($item.Name)"
        $Port.Write($wire + "`r")
        $limit = if ($item.Name -eq 'DMESG') { 120 } else { 30 }
        $clock = [System.Diagnostics.Stopwatch]::StartNew()
        $tail = ''
        $matched = $false
        while ($clock.Elapsed.TotalSeconds -lt $limit) {
            $chunk = $Port.ReadExisting()
            if ($chunk.Length -eq 0) {
                Start-Sleep -Milliseconds 20
                continue
            }
            $writer.Write($chunk)
            $tail += $chunk
            $match = [regex]::Match($tail, $pattern)
            if ($match.Success) {
                $rc = [int]$match.Groups[1].Value
                $writer.WriteLine("`nHOST_SECTION_RC: $rc")
                if ($rc -ne 0) { $nonzero++ }
                $matched = $true
                break
            }
            if ($tail.Length -gt 512) { $tail = $tail.Substring($tail.Length - 512) }
        }
        if (-not $matched) { throw "Timeout in $($item.Name); no automatic retry" }
        $finished++
    }
    $complete = $true
}
catch {
    $stopReason = $_.Exception.Message
    $writer.WriteLine("`nHOST_STOP: $stopReason")
}
finally {
    $writer.Dispose()
}
Write-Host "CAPTURE_COMPLETE: $complete"
Write-Host "SECTIONS: $finished/$($items.Count)"
Write-Host "NONZERO_TARGET_COMMANDS: $nonzero"
if ($stopReason) { Write-Warning $stopReason }
Get-Item -LiteralPath $log | Select-Object Name,Length
Get-FileHash -LiteralPath $log -Algorithm SHA256
# The existing COM12 session is intentionally not closed or reset.

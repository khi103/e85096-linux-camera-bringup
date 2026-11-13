# E850-96 USB-UART -> WSL2 -> Minicom launcher.
# Host-only USB pass-through. NEVER sends a command to U-Boot or writes eMMC.
param(
    [string]$Distro = 'Ubuntu-24.04',
    [string]$BusId = ''
)

$ErrorActionPreference = 'Stop'
$keepAlive = $null
$transcribing = $false

function Stop-Launcher([string]$Message) { throw $Message }

function Test-IsAdministrator {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($id)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-UsbipdDevices {
    $lines = @(& usbipd.exe list)
    if ($LASTEXITCODE -ne 0) { Stop-Launcher 'usbipd list failed. Run it manually to check USB connection.' }
    $found = @()
    foreach ($line in $lines) {
        if ([string]$line -match '^\s*(?<bus>\d+-\d+(?:\.\d+)*)\s+(?<rest>.+)$') {
            $id = $Matches['bus']
            $info = $Matches['rest'].Trim()
            $state = 'Unknown'
            if ($info -match '\s+(Not shared|Shared|Attached(?:\s+.*)?)\s*$') {
                $rawState = $Matches[1]
                if ($rawState -eq 'Not shared') { $state = 'Not shared' }
                elseif ($rawState -eq 'Shared') { $state = 'Shared' }
                else { $state = 'Attached' }
            }
            $preferred = ($info -match '(?i)\b0403:(6001|6010|6011|6014)\b|\b10c4:ea60\b|\b1a86:(7523|55d4)\b|\b067b:2303\b|\bFTDI\b|\bFT232\b|USB Serial Converter|USB Serial Port|USB[- ]?UART|USB Serial Device|CH340|CP210|PL2303')
            $found += [pscustomobject]@{ BusId = $id; Info = $info; State = $state; Preferred = $preferred }
        }
    }
    return $found
}

try {
    Write-Host '=== E850-96 UART: e850 ===' -ForegroundColor Cyan
    Write-Host 'Safe mode: only usbipd + WSL2 + Minicom. No board writes.'

    # Collect Windows-side diagnostic output without touching board storage.
    $windowsLogs = Join-Path $PSScriptRoot 'logs'
    if (-not (Test-Path -LiteralPath $windowsLogs)) { New-Item -ItemType Directory -Path $windowsLogs | Out-Null }
    $transcriptPath = Join-Path $windowsLogs ('launcher-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.txt')
    Start-Transcript -Path $transcriptPath -ErrorAction Stop | Out-Null
    $transcribing = $true
    Write-Host "Windows launcher log: $transcriptPath"

    if (-not (Get-Command wsl.exe -ErrorAction SilentlyContinue)) { Stop-Launcher 'wsl.exe not found.' }
    if (-not (Get-Command usbipd.exe -ErrorAction SilentlyContinue)) { Stop-Launcher 'usbipd-win is missing or not on Windows PATH.' }

    # Start Ubuntu without opening an interactive shell. Try the known default, then Ubuntu.
    & wsl.exe -d $Distro --exec /bin/true
    if ($LASTEXITCODE -ne 0 -and $Distro -eq 'Ubuntu-24.04') {
        Write-Host '[INFO] Trying WSL distro name Ubuntu instead.'
        $Distro = 'Ubuntu'
        & wsl.exe -d $Distro --exec /bin/true
    }
    if ($LASTEXITCODE -ne 0) { Stop-Launcher 'Cannot start WSL distro. Check: wsl --list --verbose' }
    Write-Host "[OK] WSL distro: $Distro" -ForegroundColor Green

    # Keep a short-lived WSL process active while usbipd attaches the adapter.
    $keepAlive = Start-Process -FilePath 'wsl.exe' -ArgumentList @('-d', $Distro, '--exec', '/bin/sleep', '120') -WindowStyle Hidden -PassThru
    Start-Sleep -Milliseconds 350

    $devices = @(Get-UsbipdDevices)
    if ($devices.Count -eq 0) { Stop-Launcher 'usbipd list reported no connected device entries.' }
    $selected = $null

    if ($BusId.Trim() -ne '') {
        if ($BusId -notmatch '^\d+-\d+(?:\.\d+)*$') { Stop-Launcher 'Invalid BUSID. Example: 2-3' }
        $selected = @($devices | Where-Object { $_.BusId -eq $BusId }) | Select-Object -First 1
        if (-not $selected) { Stop-Launcher "BUSID not found: $BusId" }
    }
    else {
        $candidates = @($devices | Where-Object { $_.Preferred })
        if ($candidates.Count -eq 1) {
            $selected = $candidates[0]
        }
        elseif ($candidates.Count -gt 1) {
            Write-Host '[INFO] More than one USB-UART candidate. Choose one:' -ForegroundColor Yellow
            for ($i = 0; $i -lt $candidates.Count; $i++) {
                Write-Host ("  [{0}] BUSID {1}: {2}" -f ($i + 1), $candidates[$i].BusId, $candidates[$i].Info)
            }
            $answer = Read-Host 'UART adapter number (Enter = cancel)'
            $n = 0
            if (-not [int]::TryParse($answer, [ref]$n) -or $n -lt 1 -or $n -gt $candidates.Count) {
                Stop-Launcher 'UART selection cancelled.'
            }
            $selected = $candidates[$n - 1]
        }
        else {
            Write-Host '[WARNING] No recognized USB-UART candidate.' -ForegroundColor Yellow
            Write-Host 'Only select a device if you can identify the UART adapter:'
            foreach ($device in $devices) { Write-Host ("  BUSID {0}: {1}" -f $device.BusId, $device.Info) }
            $answer = Read-Host 'Type exact UART BUSID (Enter = cancel)'
            if ($answer -notmatch '^\d+-\d+(?:\.\d+)*$') { Stop-Launcher 'Selection cancelled.' }
            $selected = @($devices | Where-Object { $_.BusId -eq $answer }) | Select-Object -First 1
            if (-not $selected) { Stop-Launcher "BUSID not connected: $answer" }
        }
    }
    Write-Host ("[OK] Chosen {0}: {1}" -f $selected.BusId, $selected.Info) -ForegroundColor Cyan

    if ($selected.State -eq 'Unknown') {
        Stop-Launcher 'Unrecognized usbipd state. Inspect the usbipd list output.'
    }

    if ($selected.State -eq 'Not shared') {
        if (Test-IsAdministrator) {
            Write-Host '[STEP] usbipd bind (already running as Windows Administrator).'
            & usbipd.exe bind --busid $selected.BusId
            if ($LASTEXITCODE -ne 0) { Stop-Launcher 'usbipd bind failed. No attach attempted.' }
        }
        else {
            Write-Host '[STEP] One-time usbipd bind needs UAC approval.' -ForegroundColor Yellow
            $command = 'usbipd.exe bind --busid ' + $selected.BusId + '; exit $LASTEXITCODE'
            $adminJob = Start-Process -FilePath 'powershell.exe' -Verb RunAs -Wait -PassThru -ArgumentList @(
                '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', $command
            )
            if ($adminJob.ExitCode -ne 0) { Stop-Launcher 'Administrator approval declined or usbipd bind failed.' }
        }
        $fresh = @(Get-UsbipdDevices)
        $selected = @($fresh | Where-Object { $_.BusId -eq $selected.BusId }) | Select-Object -First 1
        if (-not $selected -or $selected.State -eq 'Not shared') { Stop-Launcher 'Device is still not shared after bind.' }
    }

    if ($selected.State -eq 'Shared') {
        Write-Host '[STEP] Connecting USB-UART to WSL2 with usbipd attach...'
        & usbipd.exe attach --wsl --busid $selected.BusId
        if ($LASTEXITCODE -ne 0) { Stop-Launcher 'usbipd attach failed. No Minicom attempted.' }
        $fresh = @(Get-UsbipdDevices)
        $selected = @($fresh | Where-Object { $_.BusId -eq $selected.BusId }) | Select-Object -First 1
        if (-not $selected -or $selected.State -ne 'Attached') {
            Stop-Launcher 'USB device did not enter Attached state. Inspect usbipd list.'
        }
    }
    elseif ($selected.State -eq 'Attached') {
        Write-Host '[OK] USB-UART already attached to WSL2.'
    }
    else { Stop-Launcher "Unexpected usbipd state: $($selected.State)" }

    # Installer placed companion script at the fixed, user-requested location.
    $linuxScript = '/mnt/c/E850-UART/e850-uart-console.sh'
    & wsl.exe -d $Distro --exec /usr/bin/test -f $linuxScript
    if ($LASTEXITCODE -ne 0) {
        Stop-Launcher ('WSL cannot see ' + $linuxScript + '. Check C: automount and installation.')
    }
    Write-Host '[OK] Opening Minicom. NOW power on E850-96 when terminal is ready.' -ForegroundColor Green
    & wsl.exe -d $Distro --exec /bin/bash $linuxScript
    if ($LASTEXITCODE -ne 0) { Stop-Launcher "Minicom or WSL command failed, exit code: $LASTEXITCODE" }
    Write-Host '[OK] Minicom closed normally.' -ForegroundColor Green
}
catch {
    Write-Host ('[ERROR] ' + $_.Exception.Message) -ForegroundColor Red
    Write-Host 'Stopped. No U-Boot/eMMC flashing was attempted.'
    if ($transcribing) { Write-Host "Windows diagnostics: $transcriptPath" }
    exit 1
}
finally {
    if ($transcribing) { try { Stop-Transcript | Out-Null } catch {} }
    if ($null -ne $keepAlive) {
        try { if (-not $keepAlive.HasExited) { $keepAlive.Kill() } } catch {}
    }
}

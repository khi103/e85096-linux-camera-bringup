# Install the E850-96 Windows/WSL UART launcher for the current user.
# Copies only documented launcher files to C:\E850-UART and adds that folder to USER PATH.
# Does not access the board, change USB sharing, or write any board storage.
$ErrorActionPreference = 'Stop'

function Test-IsAdministrator {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($id)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not (Test-IsAdministrator)) {
    Write-Host '[INFO] Requesting administrator approval to create C:\E850-UART.' -ForegroundColor Yellow
    try {
        $quotedPath = '"' + $PSCommandPath + '"'
        $arguments = '-NoProfile -ExecutionPolicy Bypass -File ' + $quotedPath
        $p = Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList $arguments -Wait -PassThru
        exit $p.ExitCode
    }
    catch {
        Write-Host ('[ERROR] Administrator approval was declined or failed: ' + $_.Exception.Message) -ForegroundColor Red
        exit 1
    }
}

try {
    $destination = 'C:\E850-UART'
    $files = @('e850.cmd', 'Start-E850-UART.ps1', 'e850-uart-console.sh', 'README_KO.md')

    foreach ($name in $files) {
        $source = Join-Path $PSScriptRoot $name
        if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
            throw "Missing source file: $source. Extract the complete ZIP before installing."
        }
    }

    if (-not (Test-Path -LiteralPath $destination)) {
        New-Item -Path $destination -ItemType Directory -Force | Out-Null
    }
    foreach ($name in $files) {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $name) -Destination (Join-Path $destination $name) -Force
        Write-Host "[OK] Installed $name"
    }

    # User PATH (not System32 and not the machine-wide PATH).
    $oldUserPath = [string][Environment]::GetEnvironmentVariable('Path', 'User')
    $items = @($oldUserPath -split ';' | ForEach-Object { $_.Trim().TrimEnd('\') } | Where-Object { $_ -ne '' })
    if ($items -notcontains $destination.TrimEnd('\')) {
        $newUserPath = (@($oldUserPath.TrimEnd(';'), $destination) | Where-Object { $_ -ne '' }) -join ';'
        [Environment]::SetEnvironmentVariable('Path', $newUserPath, 'User')
        Write-Host '[OK] Added C:\E850-UART to current user PATH.'
    }
    else {
        Write-Host '[OK] C:\E850-UART already exists in current user PATH.'
    }

    # Make 'e850' available in THIS shell, if running directly in a PowerShell session.
    if (($env:Path -split ';') -notcontains $destination) {
        $env:Path = $env:Path.TrimEnd(';') + ';' + $destination
    }

    # Ask Explorer and other top-level shell processes to refresh environment values.
    try {
        Add-Type -Namespace E850 -Name EnvironmentNotify -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll", SetLastError = true, CharSet = System.Runtime.InteropServices.CharSet.Auto)]
public static extern System.IntPtr SendMessageTimeout(
    System.IntPtr hWnd, int Msg, System.IntPtr wParam, string lParam,
    int fuFlags, int uTimeout, out System.IntPtr lpdwResult);
'@
        $result = [IntPtr]::Zero
        [void][E850.EnvironmentNotify]::SendMessageTimeout(
            [IntPtr]0xffff, 0x1A, [IntPtr]::Zero, 'Environment', 0x2, 5000, [ref]$result)
    }
    catch {
        Write-Host '[INFO] PATH updated. Close and reopen PowerShell if e850 is not recognized.' -ForegroundColor Yellow
    }

    Write-Host ''
    Write-Host '[SUCCESS] Setup finished.' -ForegroundColor Green
    Write-Host 'Next: connect USB-UART -> open NEW PowerShell as Administrator -> type e850'
    Write-Host 'Fallback: & "C:\E850-UART\e850.cmd"'
    Write-Host 'Note: this is only a host UART launcher; it never writes to the board.'
    exit 0
}
catch {
    Write-Host ('[ERROR] Installation stopped: ' + $_.Exception.Message) -ForegroundColor Red
    exit 1
}

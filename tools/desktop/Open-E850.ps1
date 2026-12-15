# Windows PowerShell 5.1. Connect using the enrolled PC account and the pinned SSH host key.
$ErrorActionPreference = "Stop"
$d = Join-Path $env:LOCALAPPDATA "E850Remote"
$cfg = Join-Path $d "ssh_config"
$viewer = Join-Path $d "vncviewer.exe"
$ssh = Join-Path $env:WINDIR "System32\OpenSSH\ssh.exe"
$pwdFile = Join-Path $d ("session-" + [guid]::NewGuid().ToString("N") + ".vnc")
$tunnel = $null
$window = $null
function Get-E850Listener {
    Get-NetTCPConnection -State Listen -LocalPort 15990 -ErrorAction SilentlyContinue
}
try {
    $acl = Get-Acl $d
    $me = [Security.Principal.WindowsIdentity]::GetCurrent().User
    if (!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or
        $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or
        ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw "Check private folder" }
    if ((Get-FileHash $viewer).Hash -ne "58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9") {
        throw "Unexpected VNC viewer"
    }
    if (Get-E850Listener) { throw "Port 15990 is already in use. Check the existing viewer." }
    $encoded = & $ssh -T -F $cfg e850 'base64 -w0 /run/e850-desktop-$(id -un)/vncpasswd'
    if ($LASTEXITCODE -ne 0 -or $encoded -cnotmatch "^[A-Za-z0-9+/]{11}=$") {
        throw "Check Tailscale, SSH and the desktop service."
    }
    $bytes = [Convert]::FromBase64String($encoded)
    if ($bytes.Length -ne 8) { throw "Invalid VNC credential length" }
    $stream = [IO.File]::Open($pwdFile, "CreateNew", "Write", "None")
    try { $stream.Write($bytes,0,8) } finally { $stream.Dispose(); [Array]::Clear($bytes,0,8); $encoded=$null }
    $tunnel = Start-Process -FilePath $ssh -WindowStyle Hidden -PassThru -ArgumentList @(
        "-NT","-F",("`""+$cfg+"`""),"-o","ExitOnForwardFailure=yes","-L","127.0.0.1:15990:127.0.0.1:15990","e850")
    $end = (Get-Date).AddSeconds(14)
    do {
        Start-Sleep -Milliseconds 300
        $listeners = @(Get-E850Listener)
        if ($tunnel.HasExited) { throw "SSH tunnel stopped" }
    } until ($listeners.Count -or (Get-Date) -ge $end)
    if ($listeners.Count -ne 1 -or $listeners[0].LocalAddress -ne "127.0.0.1" -or
        $listeners[0].OwningProcess -ne $tunnel.Id) { throw "Tunnel address or owner mismatch" }
    $window = Start-Process -FilePath $viewer -PassThru -ArgumentList @(
        "-SecurityTypes","VncAuth","-PasswordFile",("`""+$pwdFile+"`""),
        "-AcceptClipboard=0","-SendClipboard=0","127.0.0.1::15990")
    if ($window.WaitForExit(5000)) { throw "Viewer exited before session startup" }
    [IO.File]::Delete($pwdFile)
    $window.WaitForExit()
} catch {
    Write-Host ("E850 connection: " + $_.Exception.Message)
    Start-Sleep -Seconds 8
    exit 1
} finally {
    if (Test-Path -LiteralPath $pwdFile) { [IO.File]::Delete($pwdFile) }
    if ($tunnel -and !$tunnel.HasExited) { $tunnel.Kill() }
}

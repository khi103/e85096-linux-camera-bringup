# Windows PowerShell 5.1. Connect using the enrolled PC account and the pinned SSH host key.
param([switch]$VerifyAdmin, [switch]$AutoConnect)
$ErrorActionPreference = "Stop"
$d = Join-Path $env:LOCALAPPDATA "E850Remote"
$cfg = Join-Path $d "ssh_config"
$viewer = Join-Path $d "vncviewer.exe"
$ssh = Join-Path $env:WINDIR "System32\OpenSSH\ssh.exe"
$pwdFile = Join-Path $d ("session-" + [guid]::NewGuid().ToString("N") + ".vnc")
function Get-E850Listener {
    Get-NetTCPConnection -State Listen -LocalPort 15990 -ErrorAction SilentlyContinue
}
function Write-E850State([string]$event) {
    if ($script:stateLog) {
        try { $script:stateLog.WriteLine(([datetime]::UtcNow.ToString("o")+" "+$event)) }
        catch { Write-Warning "E850 connection log unavailable" }
    }
}
function Test-E850SshReady([string]$address) {
    # Only the enrolled E850 endpoint. Do not send credentials or negotiate
    # a connection. A VPN ping alone can succeed while sshd is stopping.
    $socket = [Net.Sockets.TcpClient]::new()
    try {
        if (!$socket.ConnectAsync($address,2222).Wait(2200)) { return $false }
        $stream = $socket.GetStream()
        $clock = [Diagnostics.Stopwatch]::StartNew()
        $line = ""
        while ($line.Length -lt 255) {
            $ms = 2200 - [int]$clock.ElapsedMilliseconds
            if ($ms -lt 1) { return $false }
            $stream.ReadTimeout = $ms
            $value = $stream.ReadByte()
            if ($value -lt 0) { return $false }
            if ($value -eq 10) { return ($line -cmatch '^SSH-2\.0-OpenSSH_[ -~]+\r?$') }
            $line += [char]$value
        }
        return $false
    } catch { return $false }
    finally { $socket.Dispose() }
}
function Get-E850Peer {
    # Only the previously enrolled board. Never retry failed authentication.
    $peer = @(Get-Content -LiteralPath $cfg | ForEach-Object {
        if ($_ -match "^\s*HostName\s+(100\.(?:6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.\d+\.\d+)\s*$") { $Matches[1] }
    })
    $ports = @(Get-Content -LiteralPath $cfg | Where-Object { $_ -match "^\s*Port\s+" })
    if ($ports.Count -ne 1 -or $ports[0] -notmatch "^\s*Port\s+2222\s*$") { throw "Check enrolled port" }
    if ($peer.Count -ne 1 -or !([ipaddress]::Parse($peer[0]).ToString() -eq $peer[0])) {
        throw "Check the enrolled peer"
    }
    return $peer[0]
}
function Wait-E850Peer {
    $peer = @(Get-E850Peer)
    $client = Join-Path $env:ProgramFiles "Tailscale\tailscale.exe"
    # A previously measured cold association took 117 s. Bound the wait
    # separately from the number of authenticated sessions.
    $wait = [Diagnostics.Stopwatch]::StartNew()
    while ($wait.Elapsed.TotalSeconds -lt 150) {
        $answer = & $client ping --timeout=4s --c=1 --until-direct=false $peer[0]
        if ($LASTEXITCODE -eq 0 -and $answer -match "^pong from " -and (Test-E850SshReady $peer[0])) { return }
        Start-Sleep -Seconds 3
    }
    throw "Board VPN or SSH unavailable"
}
function Test-E850TransportLoss($window, $tunnel, $established) {
    # A user closing a healthy viewer must never reopen it. An ambiguous
    # order (including equal timestamps) is also a normal exit.
    if (!$established -or !$tunnel.HasExited -or $tunnel.ExitCode -ne 255) { return $false }
    if ($tunnel.ExitTime.ToUniversalTime() -ge $window.ExitTime.ToUniversalTime()) { return $false }
    return !(Get-E850Listener)
}
function Test-E850ViewerFrame($idNumber) {
    # FLTK can select an untitled helper as Process.MainWindowHandle.
    # Match the actual desktop among windows owned by this viewer only.
    if (!("E850ViewerFrame" -as [type])) {
        Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Text;
public static class E850ViewerFrame {
    delegate bool Callback(IntPtr h,IntPtr arg);
    [DllImport("user32.dll")] static extern bool EnumWindows(Callback visit,IntPtr arg);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr h,out Rectangle rect);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder text,int length);
    public static bool Matches(uint pid) {
        int found=0;
        bool complete=EnumWindows(delegate(IntPtr h,IntPtr arg){
            uint owner;
            GetWindowThreadProcessId(h,out owner);
            if(owner!=pid || !IsWindowVisible(h)) return true;
            Rectangle r;
            var text=new StringBuilder(512);
            if(GetClientRect(h,out r) && r.Width==800 && r.Height==600 &&
               GetWindowText(h,text,text.Capacity)>11 && text.ToString().EndsWith(" - TigerVNC",StringComparison.Ordinal)) found++;
            return true;
        },IntPtr.Zero);
        return complete && found==1;
    }
}
"@
    }
    return [E850ViewerFrame]::Matches($idNumber)
}
function Test-E850Desktop($window) {
    $window.Refresh()
    if ($window.HasExited -or ($window.MainWindowTitle -notmatch ".+ - TigerVNC$" -and
        !(Test-E850ViewerFrame $window.Id))) { return $false }
    return @(Get-NetTCPConnection -OwningProcess $window.Id -State Established `
        -RemoteAddress 127.0.0.1 -RemotePort 15990 -ErrorAction SilentlyContinue).Count -eq 1
}
function Assert-E850PrivateFolder {
    $acl = Get-Acl $d
    $me = [Security.Principal.WindowsIdentity]::GetCurrent().User
    if (!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or
        $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or
        ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw "Check private folder" }
}
if ($VerifyAdmin) {
    # Separate interactive SSH session. Never read or store the sudo password here.
    Assert-E850PrivateFolder
    $check = 'set -efu; test -t 0 && test -t 1 || exit 41; test $(id -u) -ge 1000 || exit 42; ' +
        'ok=0; for group in $(id -nG); do if test x$group = xsudo; then ok=1; fi; done; test $ok = 1 || exit 43; ' +
        'status=$(LC_ALL=C passwd -S) || exit 44; set -- $status; test x${2-} = xP || { echo E850_ACCOUNT_NOT_READY; exit 44; }; ' +
        'uid=$(sudo -k /usr/bin/id -u) || exit 45; test x$uid = x0 || exit 46; echo E850_SSH_SUDO_UID_0'
    & $ssh -tt -F $cfg -o BatchMode=yes -o StrictHostKeyChecking=yes -o PreferredAuthentications=publickey `
        -o ClearAllForwardings=yes e850 $check
    if ($LASTEXITCODE -ne 0) { throw "SSH administrator check failed ($LASTEXITCODE)" }
    return
}
function Get-E850DesktopLookup {
    # SSH and the desktop start independently. Wait inside the one authenticated
    # session for the desktop's Type=notify readiness, not just the password file.
    return 'set -eu; u=$(id -un); n=0; ' +
        'while :; do state=$(systemctl show -p ActiveState --value e850-desktop@$u.service); ' +
        'case $state in active) break;; inactive|activating) test $n -lt 20 || exit 51;; *) exit 52;; esac; ' +
        'n=$((n+1)); sleep 1; done; ' +
        'p=/run/e850-desktop-$u/vncpasswd; test -f $p && test ! -L $p && test -O $p || exit 53; ' +
        'exec base64 -w0 $p'
}
function Invoke-E850View {
    $tunnel = $null
    $window = $null
    try {
        Assert-E850PrivateFolder
        if ((Get-FileHash $viewer).Hash -ne "58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9") {
            throw "Unexpected VNC viewer"
        }
        if (!$script:stateLog) {
            try {
                $path = Join-Path $d ("connection-"+[guid]::NewGuid().ToString("N")+".log")
                $script:stateLog = [IO.StreamWriter]::new([IO.File]::Open($path,"CreateNew","Write","Read"))
                $script:stateLog.AutoFlush = $true
                Write-E850State "start"
            } catch { Write-Warning "E850 connection log unavailable" }
        }
        if (Get-E850Listener) { throw "Port 15990 is already in use. Check the existing viewer." }
        # A dead VPN socket can remain Bound long after the last desktop.
        # Keep this exact process handle and never retry an authentication error.
        $lookup = [Diagnostics.Process]::new()
        $lookupStarted = $false
        try {
            $opts = $lookup.StartInfo
            $opts.FileName = $ssh
            $opts.UseShellExecute = $false
            $opts.CreateNoWindow = $true
            $opts.RedirectStandardOutput = $true
            $opts.RedirectStandardError = $true
            $opts.Arguments = '-T -F "' + $cfg + '" -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 -o ConnectionAttempts=1 -o ServerAliveInterval=5 -o ServerAliveCountMax=2 e850 "' + (Get-E850DesktopLookup) + '"'
            if (!$lookup.Start()) { throw "SSH lookup failed to start" }
            $lookupStarted = $true
            $outputTask = $lookup.StandardOutput.ReadToEndAsync()
            $errorTask = $lookup.StandardError.ReadToEndAsync()
            if (!$lookup.WaitForExit(35000)) {
                Write-E850State "lookup=timeout"
                throw "Desktop service did not answer"
            }
            if (!$outputTask.Wait(1000) -or !$errorTask.Wait(1000)) { throw "Incomplete SSH response" }
            $encoded = $outputTask.Result.TrimEnd([char[]]"`r`n")
            if ($lookup.ExitCode -ne 0 -or $encoded -cnotmatch "^[A-Za-z0-9+/]{11}=$") {
                Write-E850State "lookupExit=$($lookup.ExitCode)"
                throw "Check Tailscale, SSH and the desktop service."
            }
        } finally {
            if ($lookup.StartInfo.FileName -and $lookupStarted -and !$lookup.HasExited) {
                $lookup.Kill()
                [void]$lookup.WaitForExit(3000)
            }
            $lookup.Dispose()
            $outputTask = $null
            $errorTask = $null
        }
        $bytes = [Convert]::FromBase64String($encoded)
        if ($bytes.Length -ne 8) { throw "Invalid VNC credential length" }
        $stream = [IO.File]::Open($pwdFile, "CreateNew", "Write", "None")
        try { $stream.Write($bytes,0,8) } finally { $stream.Dispose(); [Array]::Clear($bytes,0,8); $encoded=$null }
        $tunnel = Start-Process -FilePath $ssh -WindowStyle Hidden -PassThru -ArgumentList @(
            "-NT","-F",("`""+$cfg+"`""),"-o","ExitOnForwardFailure=yes",
            "-o","ServerAliveInterval=5","-o","ServerAliveCountMax=12",
            "-L","127.0.0.1:15990:127.0.0.1:15990","e850")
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
        $established = Test-E850Desktop $window
        $sinceReady = [Diagnostics.Stopwatch]::StartNew()
        Write-E850State "session=$session desktop=$established"
        while (!$window.WaitForExit(1000)) {
            # On a relayed link the desktop can appear after the initial check.
            if (!$established) {
                $established = Test-E850Desktop $window
                if ($established) {
                    $sinceReady.Restart()
                    Write-E850State "desktop=ready"
                }
            }
            # A desktop that stays connected through a full SSH keepalive
            # window is a successful session, not a failed reconnect attempt.
            if ($AutoConnect -and $established -and !$script:stableDesktop -and
                !$tunnel.HasExited -and $sinceReady.Elapsed.TotalSeconds -ge (5 * 12)) {
                if (Test-E850Desktop $window) {
                    $script:stableDesktop = $true
                    Write-E850State "desktop=stable"
                } else {
                    $sinceReady.Restart()
                }
            }
            if (!$tunnel.HasExited) { continue }
            Write-E850State "sshExit=$($tunnel.ExitCode) desktop=$established"
            # A disconnected dialog can survive the transport. Only close our own
            # window after checking the process, listener and socket state.
            if ($window.WaitForExit(1500)) {
                return (Test-E850TransportLoss $window $tunnel $established)
            }
            # Windows OpenSSH also returned -1 on an orderly board restart.
            # This branch requires a surviving, verified disconnect dialog.
            if (!$established -or $null -eq $tunnel.ExitCode -or
                $tunnel.ExitCode -notin 0,255,-1) { throw "Check disconnected viewer" }
            # Wait only for this viewer to change from its frame to the error dialog.
            # A new listener, a foreign path or a live socket is never safe to close.
            for ($poll=0; $poll -lt 8; $poll++) {
                $window.Refresh()
                if ($window.Path -ne $viewer -or (Get-E850Listener) -or
                    (Get-NetTCPConnection -OwningProcess $window.Id -State Established -ErrorAction SilentlyContinue)) {
                    Write-E850State "dialog=ownership-or-socket"
                    throw "Check disconnected viewer"
                }
                if ($window.MainWindowTitle -eq "TigerVNC") { break }
                if ($window.WaitForExit(500)) {
                    return (Test-E850TransportLoss $window $tunnel $established)
                }
            }
            if ($poll -eq 8) { Write-E850State "dialog=timeout"; throw "Check disconnected viewer" }
            Write-E850State "dialog=confirmed poll=$poll"
            if (!$window.CloseMainWindow() -or !$window.WaitForExit(4000)) {
                throw "Disconnected viewer still open"
            }
            return $true
        }
        return (Test-E850TransportLoss $window $tunnel $established)
    } finally {
        if (Test-Path -LiteralPath $pwdFile) { [IO.File]::Delete($pwdFile) }
        if ($tunnel -and !$tunnel.HasExited) { $tunnel.Kill() }
    }
}
function Wait-E850DesktopStart([switch]$AfterClose) {
    # A deliberate close suppresses reopening until the board goes offline.
    $address = Get-E850Peer
    $armed = !$AfterClose
    $absent = 0
    while ($true) {
        if (Get-E850Listener) {
            $armed = $false
            $absent = 0
        } elseif (Test-E850SshReady $address) {
            $absent = 0
            if ($armed) { return }
        } else {
            $absent++
            if ($absent -ge 3) { $armed = $true }
        }
        Start-Sleep -Seconds 8
    }
}
$lock = $null
try {
    $script:stateLog = $null
    if ($AutoConnect) {
        Assert-E850PrivateFolder
        $lock = [IO.File]::Open((Join-Path $d "auto.lock"),"OpenOrCreate","ReadWrite","None")
        Wait-E850DesktopStart
    }
    for ($session=0; $session -lt 3; $session++) {
        if ($session -gt 0) {
            if ($AutoConnect) { Wait-E850DesktopStart } else { Wait-E850Peer }
        }
        $script:stableDesktop = $false
        if (!(Invoke-E850View)) {
            Write-E850State "viewer=closed"
            if (!$AutoConnect) { exit 0 }
            Wait-E850DesktopStart -AfterClose
            $session = -1
            continue
        }
        Write-E850State "viewer=disconnected"
        if ($AutoConnect -and $script:stableDesktop) {
            Wait-E850DesktopStart
            $session = -1
        }
    }
    throw "Repeated connection loss"
} catch {
    Write-E850State "stopLine=$($_.InvocationInfo.ScriptLineNumber)"
    Write-Host ("E850 connection: " + $_.Exception.Message)
    Start-Sleep -Seconds 8
    exit 1
} finally {
    if ($script:stateLog) { $script:stateLog.Dispose() }
    if ($lock) { $lock.Dispose() }
}

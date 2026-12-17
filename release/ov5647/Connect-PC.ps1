# Windows PowerShell 5.1. One-time enrollment, never called by the launcher.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("Prepare", "Pair")]
    [string]$Step,
    [string]$Viewer = (Join-Path $env:USERPROFILE "Downloads\vncviewer64-1.16.2.exe")
)
$ErrorActionPreference = "Stop"
$folder = Join-Path $env:LOCALAPPDATA "E850Remote"
$key = Join-Path $folder "e850_ed25519"
$known = Join-Path $folder "known_hosts"
$config = Join-Path $folder "ssh_config"
$me = [Security.Principal.WindowsIdentity]::GetCurrent().User
$ssh = Join-Path $env:WINDIR "System32\OpenSSH"
$tailscale = Join-Path $env:ProgramFiles "Tailscale\tailscale.exe"
$viewerSHA = "58396d99556026da6b906c9ed51ad6cb5c840cc3fb65e53653c52ca5a80bfad9"
$launcherSHA = "5bbf2897a9e4420625ffacde8d850c9e5fd141ed175be22af3cdf8849ac26d10"

function Assert-E850Owner {
    $acl = Get-Acl -LiteralPath $folder
    if (!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or
        $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or
        ((Get-Item -LiteralPath $folder).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Unsafe E850Remote permissions"
    }
}
function Get-E850Address([object]$node) {
    $ips = @($node.TailscaleIPs | Where-Object {
        $_ -cmatch '^100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.[0-9]+\.[0-9]+$'
    })
    if (!$node.Online -or $ips.Count -ne 1 -or [ipaddress]::Parse($ips[0]).ToString() -cne $ips[0]) {
        throw "Expected one online Tailscale IPv4"
    }
    return $ips[0]
}
function New-E850AsciiFile([string]$name,[string[]]$lines) {
    $handle = [IO.File]::Open($name, "CreateNew", "Write", "None")
    try {
        $bytes = [Text.Encoding]::ASCII.GetBytes(($lines -join [Environment]::NewLine) + [Environment]::NewLine)
        $handle.Write($bytes, 0, $bytes.Length)
    } finally { $handle.Dispose() }
}
function Test-E850HostKey([string]$value) {
    if ($value -cnotmatch '^[A-Za-z0-9+/]{68}$') { return $false }
    $raw = [Convert]::FromBase64String($value)
    return ($raw.Length -eq 51 -and [BitConverter]::ToString($raw, 0, 19) -ceq
        "00-00-00-0B-73-73-68-2D-65-64-32-35-35-31-39-00-00-00-20")
}

if ($PSVersionTable.PSEdition -ne "Desktop" -or !$env:LOCALAPPDATA) { throw "Use Windows PowerShell 5.1" }
$json = & $tailscale status --json
if ($LASTEXITCODE -ne 0) { throw "Tailscale status" }
$status = $json | ConvertFrom-Json
$pc = Get-E850Address $status.Self
if ($Step -eq "Prepare") {
    if (Test-Path -LiteralPath $folder) { throw "Existing E850Remote preserved" }
    $launcher = Join-Path $PSScriptRoot "Open-E850.ps1"
    if ((Get-AuthenticodeSignature -FilePath $Viewer).Status -ne "Valid" -or
        (Get-FileHash -LiteralPath $Viewer).Hash -ne $viewerSHA -or
        (Get-FileHash -LiteralPath $launcher).Hash -ne $launcherSHA) { throw "Check viewer and launcher" }
    $acl = New-Object Security.AccessControl.DirectorySecurity
    $acl.SetAccessRuleProtection($true,$false)
    $rule = New-Object Security.AccessControl.FileSystemAccessRule($me,"FullControl","ContainerInherit,ObjectInherit","None","Allow")
    $acl.AddAccessRule($rule)
    [void][IO.Directory]::CreateDirectory($folder,$acl)
    Assert-E850Owner
    [IO.File]::Copy($Viewer,(Join-Path $folder "vncviewer.exe"),$false)
    [IO.File]::Copy($launcher,(Join-Path $folder "Open-E850.ps1"),$false)
    & "$ssh\ssh-keygen.exe" -t ed25519 -C e850-lab -f $key
    if ($LASTEXITCODE -ne 0) { throw "SSH key generation" }
    Write-Output "PC_VPN $pc"
    Get-Content -LiteralPath "$key.pub"
    exit 0
}
Assert-E850Owner
if (!(Test-Path -LiteralPath $key -PathType Leaf) -or (Test-Path -LiteralPath $known) -or
    (Test-Path -LiteralPath $config)) { throw "Check existing pairing" }
$address = (Read-Host "BOARD_VPN").Trim()
$peer = @($status.Peer.PSObject.Properties.Value | Where-Object {
    $_.UserID -eq $status.Self.UserID -and $_.TailscaleIPs -contains $address
})
if ($peer.Count -ne 1 -or $address -eq $pc -or (Get-E850Address $peer[0]) -cne $address) {
    throw "Check the enrolled board"
}
$hostkey = (Read-Host "BOARD_HOST_KEY (base64 only)").Trim()
if (!(Test-E850HostKey $hostkey)) { throw "Expected the ED25519 host key from local console" }
$pin = "[$address]:2222 ssh-ed25519 $hostkey"
New-E850AsciiFile $known @($pin)
& "$ssh\ssh-keygen.exe" -lf $known
if ($LASTEXITCODE -ne 0) { throw "Host fingerprint" }
$p = $folder.Replace("\","/")
if ($p -cmatch '[^ -~]|[%"]') { throw "Check SSH path encoding" }
$cfg = @("Host e850"," HostName $address"," User e850"," Port 2222",
    (' IdentityFile "' + $p + '/e850_ed25519"'),
    (' UserKnownHostsFile "' + $p + '/known_hosts"'),
    " StrictHostKeyChecking yes"," IdentitiesOnly yes"," BatchMode yes"," ConnectTimeout 8",
    " ServerAliveInterval 15"," ServerAliveCountMax 3"," ForwardAgent no"," ForwardX11 no")
New-E850AsciiFile $config $cfg
Write-Output "CHECK_HOST_FINGERPRINT_BEFORE_FIRST_LOGIN"

param([switch]$CheckOnly, [int]$Deadline=0)
$ErrorActionPreference = 'Stop'
$d = Join-Path $env:LOCALAPPDATA E850Remote
$cfg = Join-Path $d ssh_config
$me = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = Get-Acl $d
if (!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or
    $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or
    ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Check private folder' }
$src = Join-Path $PSScriptRoot 'e850-isp-trial-reboot.py'
$expected = '3d2292b9aa8fcff3e2fd88d68d245053762008310a272f796b06191f3f96c913'
if ((Get-FileHash -LiteralPath $src).Hash -ne $expected) {throw 'Stage source changed'}
$exe = "$env:WINDIR\System32\OpenSSH\ssh.exe"
$cmd = "test -t 0 && test -t 1 || exit 41; test " + '$(id -u)' + " = 1000 || exit 42; " +
    "sudo -k /usr/bin/python3 -I -c 'import hashlib,pathlib,sys; b=pathlib.Path(sys.argv[1]).read_bytes(); " +
    "sys.exit(43) if hashlib.sha256(b).hexdigest()!=sys.argv[2] else exec(b)' " +
    '/dev/shm/e850-isp-064c312a5d5fbae2ca/trial3.py ' + $expected + ' ' + $Deadline + ' $(tty)'
if ($CheckOnly) {Write-Host 'TRIAL_LAUNCHER_CHECK'; exit 0}
if ($Deadline -le 0) {throw 'No active UART window'}
$host.UI.RawUI.WindowTitle = 'E850 ISP - one-time reboot'
Write-Host 'E850 ISP | One orderly reboot for camera trial. Network will disconnect.'
if ((Read-Host 'Type TRIAL for one reboot or Enter to cancel') -cne 'TRIAL') { exit 40 }
Write-Host 'Enter your board password only at the sudo prompt.'
& $exe -tt -F $cfg -o BatchMode=yes -o StrictHostKeyChecking=yes -o ClearAllForwardings=yes e850 $cmd
$rc=$LASTEXITCODE
Write-Host ('E850 SSH exit ' + $rc)
$log=Join-Path $d ('camera-trial-'+$Deadline+'.txt')
[System.IO.File]::WriteAllText($log,('SSH_RC='+$rc))
if($rc -ne 0 -and $rc -ne 255){Start-Sleep -Seconds 30}
exit $rc

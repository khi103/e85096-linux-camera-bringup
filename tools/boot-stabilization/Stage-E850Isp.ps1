param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
$d = Join-Path $env:LOCALAPPDATA E850Remote
$cfg = Join-Path $d ssh_config
$me = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = Get-Acl $d
if (!$acl.AreAccessRulesProtected -or @($acl.Access).Count -ne 1 -or
    $acl.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]) -ne $me -or
    ((Get-Item $d).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Check private folder' }
$src = Join-Path $PSScriptRoot 'e850-isp-stage.py'
$expected = '48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424'
if ((Get-FileHash -LiteralPath $src).Hash -ne $expected) {throw 'Stage source changed'}
$exe = "$env:WINDIR\System32\OpenSSH\ssh.exe"
$cmd = "test -t 0 && test -t 1 || exit 41; test " + '$(id -u)' + " = 1000 || exit 42; " +
    "sudo -k /usr/bin/python3 -I -c 'import hashlib,pathlib,sys; b=pathlib.Path(sys.argv[1]).read_bytes(); " +
    "sys.exit(43) if hashlib.sha256(b).hexdigest()!=sys.argv[2] else exec(b)' " +
    '/dev/shm/e850-isp-064c312a5d5fbae2ca/stage.py ' + $expected
if ($CheckOnly) {Write-Host 'STAGE_LAUNCHER_CHECK'; exit 0}
$host.UI.RawUI.WindowTitle = 'E850 ISP - stage only'
Write-Host 'E850 ISP | Stage and check only. No reboot.'
while ((Read-Host 'Type READY and press Enter') -cne 'READY') {Write-Host 'Waiting for READY'}
Write-Host 'Enter your board password only at the sudo prompt.'
& $exe -tt -F $cfg -o BatchMode=yes -o StrictHostKeyChecking=yes -o ClearAllForwardings=yes e850 $cmd
$rc=$LASTEXITCODE
Write-Host ('E850 SSH exit ' + $rc)
Start-Sleep -Seconds 7
exit $rc

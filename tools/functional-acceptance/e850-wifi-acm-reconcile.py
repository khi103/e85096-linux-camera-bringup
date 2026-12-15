#!/usr/bin/env python3
"""Read the failed WLAN transaction's path metadata using one guarded ACM query."""

import argparse
import base64
from datetime import datetime
import json
from pathlib import Path
import re
import secrets
import subprocess
import zipfile


PUBLIC = Path('/mnt/c/Users/Public')
POWERSHELL = '/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe'
BOOT = 'e02403b6-bde4-44c9-9d64-5fa7f5f58403'
RELEASE = '5.10.157-debian-r3-g3b6b9ca51034-dirty'
STAGE = '/run/e850-wifi-provision-20261215-104031-1bfa65'
PATH_KEYS = ('stage', 'src', 'payload', 'modules', 'profile', 'network')

# Open settings and prompt normalization follow the successful e850-auto-v2.py
# transport. Use one exclusive open and leave port ownership with other clients.
TRANSPORT = r'''
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$p=$null
$phase='DISCOVERY'
$prompt='(?m)^root@e850-96:[^\n\x00-\x1f]*#[ \t]*\z'
function ReadUntil([string]$pattern,[int]$ms){
    $received=''
    $script:receivedData=$false
    $timer=[Diagnostics.Stopwatch]::StartNew()
    do{
        $received+=$p.ReadExisting()
        if($received.Length){$script:receivedData=$true}
        if($received.Length -gt 8192){throw [IO.InvalidDataException]::new()}
        $clean=$received -replace '\x1b\[[0-9;?]*[A-Za-z]','' -replace "`r",''
        if($clean -cmatch $pattern){return $clean}
        Start-Sleep -Milliseconds 40
    }while($timer.ElapsedMilliseconds -lt $ms)
    throw [TimeoutException]::new()
}
try{
    $devices=@(Get-PnpDevice -PresentOnly -Class Ports)
    $acm=@($devices | Where-Object {$_.Status -eq 'OK' -and $_.InstanceId -match 'VID_1D6B&PID_0104' -and $_.FriendlyName -match '\(COM12\)$'})
    $ftdi=@($devices | Where-Object {$_.Status -eq 'OK' -and $_.InstanceId -match 'VID_0403[&+]PID_6001'})
    [Console]::WriteLine('ACM_DEVICES='+$acm.Count+';FTDI_DEVICES='+$ftdi.Count)
    if($acm.Count -ne 1){throw [IO.InvalidDataException]::new()}
    $phase='OPEN'
    $p=New-Object System.IO.Ports.SerialPort('COM12',115200,'None',8,'One')
    $p.DtrEnable=$true
    $p.RtsEnable=$true
    $p.WriteTimeout=3000
    $p.Open()
    $phase='PASSIVE_PROMPT'
    try{$null=ReadUntil $prompt 2500}
    catch [TimeoutException]{
        if(!$idleConfirmed -or $script:receivedData){throw}
        $phase='CONFIRMED_IDLE_PROMPT'
        $p.Write("`r")
        $null=ReadUntil $prompt 5000
    }
    $phase='QUERY'
    $p.Write($query+"`r")
    $out=ReadUntil ('(?m)^'+$end+' [0-9]+\n[\s\S]*'+$prompt) 12000
    $block=[regex]::Match($out,'(?m)^'+$begin+'\n([\s\S]*?)^'+$end+' ([0-9]+)\n')
    if(!$block.Success){throw [IO.InvalidDataException]::new()}
    [Console]::WriteLine('TARGET_RC='+$block.Groups[2].Value)
    foreach($line in ($block.Groups[1].Value -split "`n")){
        if($line -cmatch '^(IDENTITY=(SAME|CHANGED)|PATH=(stage|src|payload|modules|profile|network) (ABSENT|[0-9a-f]+:[0-9]+:[0-7]+:[0-9]+)|PAYLOAD_SHA=[0-9a-f]{64}  -)$'){
            [Console]::WriteLine($line)
        }
    }
    [Console]::WriteLine('PHASE=COMPLETE')
}catch{
    $e=$_.Exception
    while($e.InnerException){$e=$e.InnerException}
    $kind=$e.GetType().Name
    if($kind -cnotmatch '^(TimeoutException|UnauthorizedAccessException|IOException|InvalidDataException|ManagementException|CimException|Win32Exception)$'){$kind='OtherException'}
    [Console]::WriteLine('STOP='+$phase+':'+$kind)
    exit 1
}finally{
    if($p -and $p.IsOpen){$p.Close()}
}
'''


def query(token):
    begin, end = 'WIFI_BEGIN_' + token, 'WIFI_END_' + token
    command = (
        f"( printf '\\n%s\\n' {begin}; "
        f'test "$(cat /proc/sys/kernel/random/boot_id)" = {BOOT} && '
        f'test "$(uname -r)" = {RELEASE} && test "$(cat /proc/1/comm)" = systemd && '
        'test "$(id -u)" = 0 || { echo IDENTITY=CHANGED; exit 2; }; echo IDENTITY=SAME; '
        f's={STAGE}; m=/lib/modules/{RELEASE}; '
        'for x in stage:$s src:$s/src.b64 payload:$s/provision.py modules:$m/updates/e850-wifi '
        'profile:/etc/wpa_supplicant/wpa_supplicant-wlan0.conf network:/etc/systemd/network/20-wlan0.network; do '
        'p=${x#*:}; printf "PATH=%s " "${x%%:*}"; '
        'if test -L "$p" || test -e "$p"; then stat -c "%f:%u:%a:%s" -- "$p" || exit 3; '
        'else echo ABSENT; fi; done; p=$s/provision.py; '
        'if test ! -L "$s" && test ! -L "$p" && test -f "$p" && '
        'test "$(stat -c %u:%s "$p")" = 0:6548; then printf PAYLOAD_SHA=; sha256sum < "$p"; fi ); '
        f'printf "\\n%s %s\\n" {end} "$?"'
    )
    if len(command.encode('ascii')) > 1000:
        raise ValueError('ACM line exceeds wire limit')
    return command, begin, end


def powershell_code(token, idle_confirmed):
    command, begin, end = query(token)
    defs = [f"${name}='{value.replace(chr(39), chr(39) * 2)}'"
            for name, value in (('query', command), ('begin', begin), ('end', end))]
    defs.append('$idleConfirmed=$' + str(idle_confirmed).lower())
    return '\n'.join(defs) + '\n' + TRANSPORT


def classify(returncode, stdout):
    result = {'status': 'STOP', 'powershell_rc': returncode}
    lines = stdout.decode('ascii', errors='replace').splitlines()
    for line in lines:
        match = re.fullmatch(r'ACM_DEVICES=([0-9]+);FTDI_DEVICES=([0-9]+)', line)
        if match:
            result.update(acm_devices=int(match[1]), ftdi_devices=int(match[2]))
        match = re.fullmatch(r'STOP=(DISCOVERY|OPEN|PASSIVE_PROMPT|CONFIRMED_IDLE_PROMPT|QUERY):'
                             r'(TimeoutException|UnauthorizedAccessException|IOException|InvalidDataException|'
                             r'ManagementException|CimException|Win32Exception|OtherException)', line)
        if match:
            result.update(phase=match[1], error=match[2])
    if returncode or lines.count('PHASE=COMPLETE') != 1:
        result.setdefault('phase', 'WINDOWS_LAUNCH_OR_PROTOCOL')
        return result
    if lines.count('TARGET_RC=2') == lines.count('IDENTITY=CHANGED') == 1:
        return dict(result, phase='TARGET_IDENTITY', target_rc=2)
    paths = re.findall(r'^PATH=([a-z]+) (ABSENT|[0-9a-f]+:[0-9]+:[0-7]+:[0-9]+)$', '\n'.join(lines), re.M)
    if (lines.count('TARGET_RC=0') != 1 or lines.count('IDENTITY=SAME') != 1
            or tuple(key for key, _ in paths) != PATH_KEYS):
        return dict(result, phase='TARGET_RESPONSE_INCOMPLETE')
    result.update(status='EVIDENCE_COLLECTED', phase='COMPLETE', target_rc=0, paths=dict(paths))
    hashes = re.findall(r'^PAYLOAD_SHA=([0-9a-f]{64})  -$', '\n'.join(lines), re.M)
    if len(hashes) == 1:
        result['payload_sha256'] = hashes[0]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, action='store_true')
    parser.add_argument('--confirmed-idle-root', action='store_true',
                        help='operator verified the existing ttyGS0 root shell was idle with empty input')
    args = parser.parse_args()
    token = secrets.token_hex(6)
    code = powershell_code(token, args.confirmed_idle_root)
    encoded = base64.b64encode(code.encode('utf-16-le')).decode('ascii')
    command = [POWERSHELL, '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded]
    if len(subprocess.list2cmdline(command)) > 28000:
        raise ValueError('PowerShell command exceeds wire limit')
    try:
        proc = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        result = classify(proc.returncode, proc.stdout)
        if result.get('phase') == 'WINDOWS_LAUNCH_OR_PROTOCOL' and b'UtilBindVsockAnyPort' in proc.stderr:
            result['error'] = 'WSL_INTEROP_UNAVAILABLE'
    except (OSError, subprocess.TimeoutExpired) as exc:
        result = {'status': 'STOP', 'phase': 'WINDOWS_LAUNCH_OR_PROTOCOL', 'error': type(exc).__name__}
    name = 'e850-wifi-acm-reconcile-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    result['idle_root_confirmed_by_operator'] = args.confirmed_idle_root
    contents = json.dumps(result, indent=2) + '\n'
    print(contents, end='', flush=True)
    with zipfile.ZipFile(PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', contents)
    print('RESULT', PUBLIC / name)
    return 0 if result['status'] == 'EVIDENCE_COLLECTED' else 1


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""STEP39-B: resume missing evidence only; no reboot, hardware writes or probes."""
import hashlib, importlib.util, os, re, sys, time
from pathlib import Path
P = Path('/mnt/c/Users/Public')
PRIOR = 'e850-r3-residual-audit-20261208-200122-97557f.log'
PRIOR_SHA = 'a1e3105fec9e8f4096927dc7737f9b60ccce5ed260ad79169d04719909646c3c'


def need(ok, msg):
    if not ok: raise RuntimeError(msg)


def checked(name, sha):
    p = P/name; raw = p.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==sha, 'Identity mismatch: '+name)
    return raw


def load(name, sha):
    checked(name, sha)
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), P/name)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def prior_ok(t):
    return all(x in t for x in ('PRIOR_STEP38_VERIFIED', '=== RESET_EVIDENCE ===', '=== CONSOLE ===', '=== RNG_AND_CPU ===', '=== MODULE_AND_BINDINGS ===', '=== DISPLAY_CAMERA_READINESS ===', 'ACM_STOP: COM12 response timeout; no retry', 'STOP: Live evidence incomplete; no retry')) and 'STEP39_EVIDENCE_COMPLETE' not in t


PS = r'''
$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'
$p=$null; $script:received=''; $script:phase='OPEN'
function Receive([string]$pattern,[int]$seconds){
    $script:received=''; $sw=[Diagnostics.Stopwatch]::StartNew()
    do {
        $script:received += $p.ReadExisting()
        if($script:received.Length -gt 65536){throw 'Response exceeded bound'}
        $clean=$script:received -replace '\x1b\[[0-9;?]*[A-Za-z]','' -replace "`r",''
        if($clean -match $pattern){return $clean}
        Start-Sleep -Milliseconds 40
    }while($sw.Elapsed.TotalSeconds -lt $seconds)
    throw 'COM12 response timeout; no retry'
}
function Query([string]$label,[string]$cmd,[bool]$required){
    $script:phase=$label; $script:received=''
    Write-Host ('=== '+$label+' ==='); Write-Host ('COMMAND: '+$cmd)
    $m='E850_RESUME_'+[guid]::NewGuid().ToString('N').Substring(0,10)
    $p.Write(($cmd+'; printf ''\n%s %s\n'' '+$m+' "$?"')+"`r")
    $s=Receive ('(?m)^'+$m+' ([0-9]+)\n[\s\S]*^root@e850-96:[^\n]*#\s*$') 25
    Write-Host $s
    $r=[regex]::Match($s,'(?m)^'+$m+' ([0-9]+)$')
    if(-not $r.Success){throw 'Missing result marker'}
    $rc=[int]$r.Groups[1].Value
    if($rc -in 124,137){throw 'Target command timeout; no retry'}
    if($required -and $rc -ne 0){throw 'Required target command failed'}
    Write-Host ('QUERY_RC='+$rc)
    return $s
}
try {
    $d=@(Get-PnpDevice -PresentOnly -Class Ports -ErrorAction SilentlyContinue | Where-Object {$_.Status -eq 'OK' -and $_.InstanceId -match 'VID_1D6B&PID_0104' -and $_.FriendlyName -match '\(COM12\)$'})
    if($d.Count -ne 1){throw 'Expected COM12 ACM identity not found'}
    $p=New-Object System.IO.Ports.SerialPort('COM12',115200,'None',8,'One')
    $p.ReadBufferSize=65536; $p.WriteTimeout=3000; $p.DtrEnable=$true; $p.RtsEnable=$true; $p.Open()
    Start-Sleep -Milliseconds 300
    Write-Host ('PENDING_OUTPUT: '+$p.ReadExisting())
    $script:phase='PROMPT_RECOVERY'
    # Operator approved one interrupt of the previous read-only query.
    $p.Write([string][char]3)
    Start-Sleep -Milliseconds 200
    $p.Write("`r")
    $s=Receive '(?m)^root@e850-96:[^\n]*#\s*$' 15
    Write-Host $s
    $s=Query 'LIVE_GUARD' 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r; cat /proc/cmdline; command -v timeout' $true
    if($s -notmatch '(?m)^systemd\s*$' -or $s -notmatch '(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)' -or $s -notmatch '(?m)^5\.10\.157-debian-r3-g3b6b9ca51034-dirty\s*$' -or $s -match 'dummy_hcd\.num=' -or $s -notmatch 'root=/dev/mmcblk0p24'){throw 'Wrong live r3 baseline'}
    $null=Query 'HDMI_ENABLED' 'timeout 10s systemctl --no-pager is-enabled e850-hdmi.service' $false
    $null=Query 'HDMI_UNIT' 'timeout 10s systemctl --no-pager cat e850-hdmi.service' $false
    $null=Query 'DISPLAY_NODES' 'timeout 10s ls -ld /dev/fb* /sys/class/graphics/*' $false
    $null=Query 'CAMERA_NODES' 'timeout 10s ls -ld /dev/video* /dev/media* /sys/bus/i2c/devices/7-0036 /sys/bus/i2c/devices/7-0036/driver' $false
    $null=Query 'DPU_DRY_RUN' 'timeout 10s modprobe -n -v dpu' $false
    Write-Output 'LIVE_MISSING_EVIDENCE_COMPLETE'
}catch{
    Write-Output ('FAILED_PHASE='+$script:phase)
    Write-Output ('PARTIAL_RESPONSE_BEGIN'+"`n"+$script:received+"`n"+'PARTIAL_RESPONSE_END')
    Write-Output ('ACM_STOP: '+$_.Exception.Message); exit 1
}finally{if($p -and $p.IsOpen){$p.Close()}}
'''


def main():
    need(os.geteuid()!=0 and not sys.argv[1:], 'Run ordinary WSL user, no sudo or arguments')
    a=load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20')
    old=load('e850-r3-residual-audit.py','310da35ae81d78f204c9ec24da548fc5ae49b939caee3294fcf64f8af22d2f0d')
    path=P/('e850-r3-audit-resume-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        try:
            a.note('LOG: '+str(path))
            need(prior_ok(checked(PRIOR,PRIOR_SHA).decode(errors='replace')), 'Prior partial evidence missing')
            a.note('PRIOR_STEP39_PARTIAL_VERIFIED; reuse completed live checks')
            old.local(a)
            need(input('Close other COM12 clients; no other target task may be running. One Ctrl-C to clear prior read-only query. Type RESUME-ACM: ')=='RESUME-ACM','Not approved; no COM12 input')
            rc,t=a.powershell(PS,240)
            need(rc==0 and re.search(r'(?m)^LIVE_MISSING_EVIDENCE_COMPLETE\s*$',t),'Remaining live evidence incomplete')
            a.note('STEP39B_EVIDENCE_COMPLETE; no hardware reconfiguration or reboot')
        except (Exception,KeyboardInterrupt) as e:a.note('STOP: '+str(e)+'; no retry');return 1
        finally:a.note('UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

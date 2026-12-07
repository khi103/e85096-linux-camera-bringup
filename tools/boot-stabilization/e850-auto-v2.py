#!/usr/bin/env python3
"""STEP 29-4: approved U-Boot environment save, LDFW and eMMC automatic boot."""
import base64
import fcntl
import hashlib
import os
from pathlib import Path
import re
import select
import shutil
import subprocess
import sys
import termios
import time
import tty
import zlib

PORT = '/dev/ttyUSB0'
PUBLIC = Path('/mnt/c/Users/Public')
ARGS = [
    'maxcpus=1 console=ram keep_bootcon earlycon=exynos4210,mmio32,0x13820000',
    'cpuidle.off=1 panic=0 clocksource=arch_sys_counter clk_ignore_unused',
    'printk.devkmsg=on loglevel=8 firmware_class.path=/lib/firmware rdinit=/init',
    'e850.stage1=storage dummy_hcd.num=0 e850.vbus=1',
    'e850.storage=boot root=/dev/mmcblk0p24',
]
LOG = None

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def note(s):
    print(s, flush=True)
    if LOG:
        LOG.write(('\n[HOST] ' + s + '\n').encode('utf-8', errors='replace'))
        LOG.flush()

def read_uart(fd, timeout, until=None):
    end = time.monotonic() + timeout
    buf = bytearray()
    while time.monotonic() < end:
        if not select.select([fd], [], [], max(0, end-time.monotonic()))[0]:
            break
        b = os.read(fd, 4096)
        need(b, 'UART disconnected')
        LOG.write(b); LOG.flush()
        buf.extend(b)
        need(len(buf) < 2_000_000, 'Unexpected UART output size')
        if until and until(buf.decode('ascii', errors='replace').replace('\r','')):
            break
    return buf.decode('ascii', errors='replace').replace('\r','')

def send(fd, s):
    data = s.encode('ascii')
    need(os.write(fd, data) == len(data), 'Short UART write')

def command(fd, s, timeout=30, *, allow_unknown=False):
    note('U-Boot: ' + s)
    send(fd, s+'\r')
    echo = re.compile(r'(?:^|\n)(?:=> )?' + re.escape(s) + r'\n')
    done = lambda t: echo.search(t) and re.search(r'\n=> $',t)
    t = read_uart(fd, timeout, done)
    need(done(t), 'Missing U-Boot echo/prompt: '+s)
    if not allow_unknown:
        need('Unknown command' not in t, 'U-Boot rejected command: '+s)
    return t

def check_layout(t):
    need(re.search(r'memory\[0\]\s+\[0x80000000-0xffffffff\]',t,re.I), 'Wrong DRAM bank')
    m = re.search(r'reserved\.count\s*=\s*(0x[0-9a-f]+|\d+)',t,re.I)
    rs = re.findall(r'reserved\[\d+\]\s+\[0x([0-9a-f]+)-0x([0-9a-f]+)\]',t,re.I)
    # LMB allocations change with boot path; validate the reported count,
    # complete indices, and address ranges, not a fixed historical count.
    indices = re.findall(r'reserved\[(\d+)\]\s+\[0x[0-9a-f]+-0x[0-9a-f]+\]',t,re.I)
    need(m and 0 < int(m[1],0)==len(rs)==len(indices) and
         sorted(map(int,indices))==list(range(len(rs))), 'Incomplete or inconsistent LMB reservations')
    need(all(int(lo,16)<=int(hi,16) for lo,hi in rs), 'Invalid LMB range')
    need(all(int(hi,16)<0x80000000 or int(lo,16)>=0x90000000 for lo,hi in rs), 'RAM/relocation overlaps reserved region')
    note(f'LMB layout PASS ({len(rs)} reservations; boot RAM window clear)')

def check_crc(t,addr,size,want):
    r = re.findall(r'crc32 for\s+([0-9a-f]+)\s*\.\.\.\s*([0-9a-f]+)\s*==>\s*([0-9a-f]{8})\b',t,re.I)
    need(len(r)==1 and (int(r[0][0],16),int(r[0][1],16),r[0][2].lower())==(addr,addr+size-1,want), 'CRC/range mismatch at 0x%x'%addr)

def run(args, timeout=30):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace',timeout=timeout)
    note('$ '+' '.join(str(a) for a in args)+'\n'+p.stdout+'RC='+str(p.returncode))
    return p

def sync_prompt(fd):
    # Operator must already be at U-Boot =>. Ctrl-C clears any partially
    # entered command; never send a bare Enter, which could repeat a command.
    read_uart(fd, 0.3)
    note('UART: clearing stale input with Ctrl-C')
    send(fd, '\x03')
    prompt = lambda t: re.search(r'(?:^|\n)=> $', t)
    t = read_uart(fd, 5, prompt)
    need(prompt(t), 'No fresh U-Boot prompt after Ctrl-C; stop without booting')
    read_uart(fd, 0.2)


def verify_version(fd):
    sync_prompt(fd)
    t = command(fd, 'version', allow_unknown=True)
    # One bounded retry of the read-only version probe, and only if U-Boot
    # explicitly rejected the input and returned to its prompt.
    if 'Unknown command' in t:
        note('UART input contamination detected; repeating read-only version once')
        sync_prompt(fd)
        t = command(fd, 'version', allow_unknown=True)
    need('Unknown command' not in t, 'UART input still contaminated; no boot attempted')
    need(re.search(r'^U-Boot 2026\.01-dirty(?:\s|$)', t, re.M), 'Expected U-Boot version not confirmed')
    note('U-Boot version confirmed')


def verify_header(t):
    size = re.search(r'(?m)^\s*totalsize\s*[:=]\s*(0x[0-9a-f]+)\b',t,re.I)
    need(re.search(r'(?m)^\s*magic\s*[:=]\s*0xd00dfeed\b',t,re.I) and size and 0x27684 <= int(size[1],16) <= 0x30000, 'Unexpected resized FDT header')


def matches_args(actual):
    want = ' '.join(ARGS)
    # Compare the exact known arguments; allow CR/LF terminal wrapping at
    # arbitrary character positions or between arguments.
    return actual.strip() == want or actual.replace('\n','').strip() == want or ' '.join(actual.split()) == want


def verify_fdt_args(t):
    found = re.findall(r'(?m)^\s*bootargs\s*=\s*"([^"]*)"\s*;?',t)
    need(len(found)==1 and matches_args(found[0]), 'FDT bootargs mismatch')


def verify_env(t):
    values = {}
    active = None
    for line in t.splitlines():
        if line.startswith('=> ') or line.strip().startswith('printenv '):
            active = None
            continue
        m = re.match(r'^\s*(bootargs|fdt_high|initrd_high)=(.*)$',line)
        if m:
            active=m[1]
            need(active not in values,'Duplicate environment value: '+active)
            values[active]=m[2]
        elif active and line.strip():
            values[active]+='\n'+line
    need(matches_args(values.get('bootargs','')) and values.get('fdt_high','').strip()=='0x90000000' and values.get('initrd_high','').strip()=='0x90000000','Environment mismatch')


BACKUP = PUBLIC / 'e850-repair-v2-20261207-153039-E850_4c5e1dc286a4'
BACKUP_HASH = {
    'gpt-primary.bin': (17408,'c0112a492a70d0f2f2be0a52fb7fdb43e26fb9cec0fcc0821c91b8836e9ef345'),
    'gpt-tail.bin': (17408,'5f4d7bdbee52d1b58a8f7aa51ca77b0091d8e5ab5332e31478b44e08bb8127f3'),
    'boot1-env.bin': (131072,'fa43239bcee7b97ca62f007cc68487560a39e19f74f3dde7486db3f98df8e471'),
}
LDFW = Path.home() / 'soc-project/e850-96-dltool/images/ldfw.img'
LDFW_SHA = 'b9695a932133e3a85996ca88b0cd4ec85a04b99fda77d836ec877b946b9749be'
FILES = [
    ('e850_kernel',0x80000000,46926148,'fb52d892','/boot/Image'),
    ('e850_dtb',0x8c000000,161412,'8c6182ea','/boot/e850-storage-disabled.dtb'),
    ('e850_initrd',0x8c300000,2336458,'8273166c','/boot/initramfs-e850-storage-identityfix.cpio.gz'),
]
VARS = {
    'bootdev':'mmc','bootdevnum':'0','bootdevpart':'24','bootdelay':'5',
    'fdt_high':'0x90000000','initrd_high':'0x90000000',
    **{key:f'ext4load mmc 0:18 {addr:x} {path} && test "${{filesize}}" = {size:x}' for key,addr,size,crc,path in FILES},
    'e850_fdt':'fdt addr 0x8c000000 && fdt resize 0x1000 && fdt set /chosen bootargs "${bootargs}"',
    'bootcmd':'if run e850_kernel e850_dtb e850_initrd e850_fdt; then booti 0x80000000 0x8c300000:0x23a6ca 0x8c000000; else echo E850_BOOT_LOAD_FAILED; fi',
}

def filebytes(path,n,sha):
    b=path.read_bytes()
    need(len(b)==n and hashlib.sha256(b).hexdigest()==sha,'File identity mismatch: '+str(path))
    return b

def host_guard():
    for name,(n,sha) in BACKUP_HASH.items(): filebytes(BACKUP/name,n,sha)
    b=filebytes(LDFW,4112384,LDFW_SHA)
    cfg=(Path.home()/'soc-project/u-boot/.config').read_text()
    for line in ('CONFIG_ENV_IS_IN_MMC=y','CONFIG_ENV_REDUNDANT=y','CONFIG_ENV_SIZE=0x10000','CONFIG_ENV_OFFSET=0x0','CONFIG_ENV_OFFSET_REDUND=0x10000','CONFIG_ENV_MMC_DEVICE_INDEX=0','CONFIG_ENV_MMC_EMMC_HW_PARTITION=2','CONFIG_CMD_SAVEENV=y','CONFIG_FS_EXT4=y'):
        need(line in cfg.splitlines(),'Local U-Boot environment configuration changed: '+line)
    note('Local metadata backups and firmware verified; NOT full eMMC recovery')
    return f'{zlib.crc32(b)&0xffffffff:08x}'

def read_env_value(t,key):
    # Echo starts with printenv; the actual value starts with key=.
    match=re.search(r'(?m)^'+re.escape(key)+r'=(.*?)(?:\n=> $)',t,re.S)
    need(match,'Missing environment value: '+key)
    return match[1].strip()

def set_and_verify(fd,key,value):
    need("'" not in value,'Unsupported environment quote')
    command(fd,"setenv "+key+" '"+value+"'")
    actual=read_env_value(command(fd,'printenv '+key),key)
    need(actual==value or actual.replace('\n','')==value or ' '.join(actual.split())==value,'Environment value mismatch: '+key)

def configure(fd,ldcrc):
    verify_version(fd)
    check_layout(command(fd,'bdinfo'))
    need('mmc0(part 0) is current device' in command(fd,'mmc dev'),'Not MMC user area')
    t=command(fd,'mmc info')
    need('mmc@12100000' in t and 'DP6DAB' in t and re.search(r'Rd Block Len:\s*512\b',t),'Unexpected MMC')
    t=command(fd,'mmc part')
    p=re.findall(r'^\s*24\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+"userdata"\s*$',t,re.M|re.I)
    need(len(p)==1 and tuple(int(x,16) for x in p[0])==(0x88b010,0x747bfaf),'Unexpected userdata extent')
    need(read_env_value(command(fd,'printenv bootcmd'),'bootcmd')=='bootflow scan -lb','Unexpected previous bootcmd; no save')
    # New on-media files are being read by U-Boot for the first time.
    t=command(fd,'ext4load mmc 0:18 88000000 /EFI/firmware/ldfw.bin',60)
    need(re.search(r'\b4112384 bytes read\b',t),'LDFW file not readable in U-Boot')
    check_crc(command(fd,'crc32 88000000 3ec000'),0x88000000,4112384,ldcrc)
    note('LDFW ext4 read and CRC PASS; firmware not executed yet')
    for i,a in enumerate(ARGS):
        command(fd,'setenv bootargs "'+('' if i==0 else '${bootargs} ')+a+'"')
    need(matches_args(read_env_value(command(fd,'printenv bootargs'),'bootargs')),'Bootargs mismatch')
    for key,value in VARS.items(): set_and_verify(fd,key,value)
    # The exact persisted load commands are rehearsed without booting.
    for key,addr,size,crc,path in FILES:
        t=command(fd,'if run '+key+'; then echo E850_LOAD_PASS; else echo E850_LOAD_FAIL; fi',60)
        need(re.search(r'(?m)^E850_LOAD_PASS\s*$',t) and re.search(r'\b'+str(size)+r' bytes read\b',t),'Boot load/size guard failed: '+key)
        t=command(fd,'echo E850_FILESIZE_${filesize}')
        need(re.search(r'(?m)^E850_FILESIZE_'+f'{size:x}'+r'\s*$',t),'Boot file size mismatch: '+key)
        check_crc(command(fd,f'crc32 {addr:x} {size:x}'),addr,size,crc)
    t=command(fd,'if run e850_fdt; then echo E850_FDT_PASS; else echo E850_FDT_FAIL; fi')
    need(re.search(r'(?m)^E850_FDT_PASS\s*$',t),'FDT command chain failed')
    verify_header(command(fd,'fdt header'))
    verify_fdt_args(command(fd,'fdt print /chosen bootargs'))
    verify_env(command(fd,'printenv bootargs fdt_high initrd_high'))
    note('Volatile boot environment and eMMC boot file rehearsal PASS')
    note('Writing U-Boot environment via saveenv only; no GPT or direct block writes')
    t=command(fd,'saveenv',60)
    need(re.search(r'Saving Environment to MMC',t,re.I) and re.search(r'\bOK\b',t) and not re.search(r'fail|error|unable',t,re.I),'saveenv success not confirmed; do not retry/reset')
    note('ENV_SAVE_ACK: PASS; reload and actual LDFW init not yet verified')
    note('Resetting from U-Boot (no Linux root mounted); capturing automatic boot')
    send(fd,'reset\r')
    text=read_uart(fd,100)
    if re.search(r'(?m)^=>\s*$',text): note('U-Boot prompt observed after reset; automatic boot may have stopped')
    note('RESET_CAPTURE_COMPLETE; verify actual firmware and systemd results below')

# Reuse Windows COM12 query method from successful STEP 28-3. Normalize
# terminal control sequences before testing actual response lines.
PS_COMMON=r'''
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$p=$null
function ReadUntil([string]$pattern,[int]$seconds){
    $s='';$sw=[Diagnostics.Stopwatch]::StartNew()
    do {
        $s+=$p.ReadExisting()
        $clean=$s -replace '\x1b\[[0-9;?]*[A-Za-z]','' -replace "`r",''
        if($clean -match $pattern){return $clean}
        Start-Sleep -Milliseconds 40
    } while($sw.Elapsed.TotalSeconds -lt $seconds)
    Write-Output $clean
    throw 'COM12 response timeout; no retry'
}
function OpenPort([int]$seconds){
    $sw=[Diagnostics.Stopwatch]::StartNew()
    do{
        $d=@(Get-PnpDevice -PresentOnly -Class Ports -ErrorAction SilentlyContinue | Where-Object {$_.Status -eq 'OK' -and $_.InstanceId -match 'VID_1D6B&PID_0104' -and $_.FriendlyName -match '\(COM12\)$'})
        if($d.Count -eq 1){break};Start-Sleep -Seconds 1
    }while($sw.Elapsed.TotalSeconds -lt $seconds)
    if($d.Count -ne 1){throw 'Expected COM12 ACM identity not found'}
    $script:p=New-Object System.IO.Ports.SerialPort('COM12',115200,'None',8,'One')
    $p.DtrEnable=$true;$p.RtsEnable=$true;$p.Open();$p.Write("`r")
    $null=ReadUntil '(?m)^root@e850-96:[^\n]*#\s*$' 25
}
function Query([string]$cmd){
    $m='E850_AUTO_'+[guid]::NewGuid().ToString('N').Substring(0,10)
    $p.Write(($cmd+'; printf ''\n%s %s\n'' '+$m+' "$?"')+"`r")
    $s=ReadUntil ('(?m)^'+$m+' [0-9]+\n') 30
    if($s -notmatch ('(?m)^'+$m+' 0$')){throw 'Target query failed'}
    return $s
}
'''
PS_SHUTDOWN=PS_COMMON+r'''
try{
    OpenPort 10
    $s=Query 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; test -f /EFI/firmware/ldfw.bin && test -f /boot/initramfs-e850-storage-identityfix.cpio.gz'
    Write-Output $s
    if($s -notmatch '(?m)^systemd\s*$' -or $s -notmatch '(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)'){throw 'Wrong Debian root; no shutdown'}
    $p.Write("sync && systemctl poweroff`r")
    Write-Output 'ORDERLY_POWEROFF_REQUEST_SENT'
    Start-Sleep -Seconds 2
}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}
finally{if($p -and $p.IsOpen){$p.Close()}}
'''
PS_CHECK=PS_COMMON+r'''
try{
    OpenPort 30
    $s=Query 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; cat /etc/os-release; cat /sys/class/misc/hw_random/rng_current; systemctl is-system-running; systemctl --failed --no-pager --plain; dmesg | grep -Ei "FMP_SECURITY|SMU_INIT|access control|alternate GPT|crng init|autofs4|KASLR|TRNG" || true'
    Write-Output $s
    if($s -match '(?m)^systemd\s*$' -and $s -match '(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)' -and $s -match '(?m)^ID=debian\s*$'){Write-Output 'SYSTEMD_ROOTFS_PASS'}else{Write-Output 'SYSTEMD_ROOTFS_NOT_CONFIRMED';exit 1}
}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}
finally{if($p -and $p.IsOpen){$p.Close()}}
'''

def powershell(code,timeout=100):
    ps=Path('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe')
    need(ps.is_file(),'Windows PowerShell not found')
    p=subprocess.run([str(ps),'-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(code.encode('utf-16-le')).decode('ascii')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    t=p.stdout.decode(errors='replace')
    note(t+'\nRC='+str(p.returncode))
    return p.returncode,t

def wait_uboot(fd):
    note('Press the physical POWER button now. UART will stop the U-Boot countdown.')
    end=time.monotonic()+90
    buf=''; interrupted=False
    while time.monotonic()<end:
        t=read_uart(fd,min(0.25,max(0,end-time.monotonic())))
        buf=(buf+t)[-16000:]
        if not interrupted and re.search(r'Hit any key to stop autoboot|stop autoboot',buf,re.I):
            send(fd,' ');interrupted=True
        if re.search(r'(?:^|\n)=> $',buf):return
    raise RuntimeError('U-Boot prompt not confirmed; no environment save')

def main():
    global LOG
    need(sys.argv[1:] in ([],['--at-uboot']),'Usage: e850-auto-v2.py [--at-uboot]')
    at_uboot=sys.argv[1:]==['--at-uboot']
    need(os.geteuid()==0,'Run sudo preserving HOME')
    path=PUBLIC/('e850-auto-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as LOG:
        note('LOG: '+str(path))
        ldcrc=host_guard()
        p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
        need(any((a/'idVendor').is_file() and (a/'idProduct').is_file() and (a/'idVendor').read_text().strip()=='0403' and (a/'idProduct').read_text().strip()=='6001' for a in (p,*p.parents)),'Wrong FTDI UART')
        need(shutil.which('fuser'),'fuser missing')
        r=subprocess.run(['fuser',PORT],capture_output=True,text=True)
        need(r.returncode==1 and not r.stdout.strip() and not r.stderr.strip(),'UART busy; quit Minicom without reset')
        need(input('SAVEENV changes boot1 environment, loads untested LDFW at next start and enables automatic p24 boot. Full recovery NOT established. With lab approval and physical access type SAVEENV: ')=='SAVEENV','Not approved')
        fd=os.open(PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
        original=termios.tcgetattr(fd)
        try:
            fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW)
            cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg)
            termios.tcflush(fd,termios.TCIFLUSH)
            if not at_uboot:
                rc,t=powershell(PS_SHUTDOWN,65)
                need(rc==0 and 'ORDERLY_POWEROFF_REQUEST_SENT' in t,'Poweroff request not confirmed')
                read_uart(fd,20)
                need(input('Confirm board has actually powered down (no forced power cut). Type OFF, otherwise Ctrl+C: ')=='OFF','Poweroff not confirmed')
                wait_uboot(fd)
            configure(fd,ldcrc)
            powershell(PS_CHECK,100)
        except (Exception,KeyboardInterrupt) as e:
            note('STOP: '+str(e));raise
        finally:
            original[2]&=~termios.HUPCL
            try:termios.tcsetattr(fd,termios.TCSANOW,original);fcntl.ioctl(fd,termios.TIOCNXCL)
            finally:os.close(fd)
            note('UPLOAD THIS LOG: '+str(path))
    print('Inspect log before declaring automatic boot or firmware PASS.')

if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as e:
        print('STOP: '+str(e)+'; no automatic retry, forced reset or GPT write.',file=sys.stderr);sys.exit(1)

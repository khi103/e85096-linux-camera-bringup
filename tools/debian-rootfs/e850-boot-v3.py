#!/usr/bin/env python3
"""First actual Debian boot, from the known E850 U-Boot prompt; no persistent env/flash writes."""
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

PORT = '/dev/ttyUSB0'
# Archived first-boot experiment only. New installations use release/ov5647/INSTALL_KO.md.
SERIAL = os.environ.get('E850_ARCHIVED_FASTBOOT_SERIAL', '')
ARC = Path.home() / 'soc-project/linux510-out-base/storage-identityfix-ysudvdoi/initramfs-e850-storage-identityfix.cpio.gz'
PUBLIC = Path('/mnt/c/Users/Public')
SHA = '60a7f618f458d86d508a0413ec18a1742220cfa01438d367f9240d2ba42bffcf'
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
    need(m and int(m[1],0)==len(rs)==7, 'Unexpected LMB reservation count')
    need(all(int(hi,16)<0x80000000 or int(lo,16)>=0x90000000 for lo,hi in rs), 'RAM/relocation overlaps reserved region')

def check_crc(t,addr,size,want):
    r = re.findall(r'crc32 for\s+([0-9a-f]+)\s*\.\.\.\s*([0-9a-f]+)\s*==>\s*([0-9a-f]{8})\b',t,re.I)
    need(len(r)==1 and (int(r[0][0],16),int(r[0][1],16),r[0][2].lower())==(addr,addr+size-1,want), 'CRC/range mismatch at 0x%x'%addr)

def run(args, timeout=30):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace',timeout=timeout)
    note('$ '+' '.join(str(a) for a in args)+'\n'+p.stdout+'RC='+str(p.returncode))
    return p

def parse_devices(text):
    # Android Fastboot may print the USB location on a continuation line.
    # A USB location is metadata, never a second device serial.
    rows = []
    continuation = False
    for line in text.splitlines():
        if not line.strip():
            continue
        if re.fullmatch(r'\s+usb:\S+\s*', line):
            need(continuation, 'USB location without preceding device')
            continuation = False
            continue
        match = re.fullmatch(r'\s*(\S+)\s+(?:Android\s+Fastboot|fastboot)(?:\s+usb:\S+)?\s*', line, re.I)
        need(match, 'Unrecognized Fastboot device listing: '+repr(line))
        rows.append(match[1])
        continuation = 'usb:' not in line
    need(not rows or rows == [SERIAL], 'Unexpected fastboot target(s): '+str(rows))
    return bool(rows)


def devices():
    p = run(['fastboot','devices','-l'],10)
    need(p.returncode==0, 'fastboot devices failed')
    return parse_devices(p.stdout)

def attach_if_needed():
    if devices(): return
    usb = Path('/mnt/c/Program Files/usbipd-win/usbipd.exe')
    if usb.is_file():
        try:
            p=run([str(usb),'list'],15)
            rows=re.findall(r'^\s*(\d+-\d+)\s+18d1:0002\s+.*?\s+(Not shared|Shared|Attached)\s*$',p.stdout,re.M|re.I)
            if p.returncode==0 and len(rows)==1 and rows[0][1].lower()=='shared':
                run([str(usb),'attach','--wsl','--busid',rows[0][0]],30)
                time.sleep(2)
        except (OSError,subprocess.TimeoutExpired) as e:
            note('Windows automatic attach unavailable: '+str(e))
    if devices(): return
    note('In Windows administrator PowerShell, run usbipd list; attach ONLY the 18d1:0002 USB download gadget. If it is still BUSID 1-11 and Shared: usbipd attach --wsl --busid 1-11')
    need(input('Press Enter after the gadget is attached (or Ctrl+C to stop): ')=='','Cancelled')
    need(devices(),'Expected Fastboot target not attached')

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


def boot(fd):
    verify_version(fd)
    check_layout(command(fd,'bdinfo'))
    need('mmc0(part 0) is current device' in command(fd,'mmc dev'), 'Not MMC0 user area')
    t=command(fd,'mmc info')
    need('mmc@12100000' in t and 'DP6DAB' in t and re.search(r'Rd Block Len:\s*512\b',t),'Wrong MMC')
    t=command(fd,'mmc part')
    p=re.findall(r'^\s*24\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+"userdata"\s*$',t,re.M|re.I)
    need('Partition Map for mmc device 0' in t and len(p)==1 and tuple(int(x,16) for x in p[0])==(0x88b010,0x747bfaf),'Wrong userdata extent')
    for addr,size,name in [(0x80000000,46926148,'Image'),(0x8c000000,161412,'e850-storage-disabled.dtb')]:
        t=command(fd,f'ext4load mmc 0:18 {addr:x} /boot/{name}',60)
        need(re.search(r'\b'+str(size)+r' bytes read\b',t),'Load/size mismatch: '+name)
    note('Starting RAM-only Fastboot')
    send(fd,'fastboot -l 0x8c300000 -s 0x300000 usb 0\r')
    t=read_uart(fd,2)
    need(not re.search(r'\n=> $',t),'Fastboot returned to prompt unexpectedly')
    attach_if_needed()
    finish_boot(fd)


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


def resume_fastboot(fd):
    # Explicit continuation of STEP 28-2. The operator must keep the same
    # power/USB session; the previous capture already established the RAM
    # layout and Fastboot download address. Do not reset or re-load images.
    note('RESUME: existing Fastboot session; no restart or eMMC reload')
    need(devices(),'Original Fastboot device is no longer attached; no stage attempted')
    finish_boot(fd)


def finish_boot(fd):
    p=run(['fastboot','-s',SERIAL,'stage',str(ARC)],65)
    need(p.returncode==0 and 'OKAY' in p.stdout and 'FAILED' not in p.stdout,'RAM stage failed')
    t=read_uart(fd,2)
    if not re.search(r'(?:^|\n)=> $',t):
        send(fd,'\x03')
        t+=read_uart(fd,10,lambda x: re.search(r'(?:^|\n)=> $',x))
    need(re.search(r'(?:^|\n)=> $',t),'No U-Boot prompt after stage')
    for addr,size,want in [(0x80000000,46926148,'fb52d892'),(0x8c000000,161412,'8c6182ea'),(0x8c300000,2336458,'8273166c')]:
        check_crc(command(fd,f'crc32 {addr:x} {size:x}'),addr,size,want)
    command(fd,'fdt addr 0x8c000000')
    command(fd,'fdt resize 0x1000')
    for i,a in enumerate(ARGS):
        command(fd,'setenv bootargs "'+('' if i==0 else '${bootargs} ')+a+'"')
    command(fd,'fdt set /chosen bootargs "${bootargs}"')
    command(fd,'setenv fdt_high 0x90000000')
    command(fd,'setenv initrd_high 0x90000000')
    t=command(fd,'fdt header')
    verify_header(t)
    verify_fdt_args(command(fd,'fdt print /chosen bootargs'))
    verify_env(command(fd,'printenv bootargs fdt_high initrd_high'))
    note('RAM inputs verified. BOOT MODE: Debian may write p24; no saveenv/flash.')
    send(fd,'booti 0x80000000 0x8c300000:0x23a6ca 0x8c000000\r')
    note('BOOTI_SENT; capturing UART for 75 seconds. Do not power off.')
    t=read_uart(fd,75)
    need(not re.search(r'\n=> $',t),'booti returned to U-Boot')
    note('UART capture ended; systemd not yet independently verified')

# Query the existing known Windows ACM endpoint if WSL interop is available.
PS = r'''
$ErrorActionPreference='Stop'
$deadline=[DateTime]::UtcNow.AddSeconds(30)
$p=$null
try {
  do {
    $d=@(Get-PnpDevice -PresentOnly -Class Ports -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'OK' -and $_.InstanceId -match 'VID_1D6B&PID_0104' -and $_.FriendlyName -match '\(COM12\)$' })
    if($d.Count -eq 1){break}
    Start-Sleep -Seconds 1
  } while([DateTime]::UtcNow -lt $deadline)
  if($d.Count -ne 1){throw 'Expected COM12 ACM identity not found'}
  $p=New-Object System.IO.Ports.SerialPort('COM12',115200,'None',8,'One')
  $p.DtrEnable=$true; $p.RtsEnable=$true; $p.Open(); $p.Write("`r")
  $s=''; $sw=[Diagnostics.Stopwatch]::StartNew()
  do {
    $s+=$p.ReadExisting(); Start-Sleep -Milliseconds 100
    $clean=$s -replace '\x1b\[[0-9;?]*[A-Za-z]','' -replace "`r",''
    if($clean -match '(?m)^(root@[^#\n]+#|/ #)\s*$'){break}
  } while($sw.Elapsed.TotalSeconds -lt 25)
  Write-Output $s
  if($clean -notmatch '(?m)^(root@[^#\n]+#|/ #)\s*$'){throw 'No recognized shell prompt'}
  $m='E850_BOOT_CHECK_'+[guid]::NewGuid().ToString('N').Substring(0,10)
  $p.Write(('cat /proc/1/comm; cat /proc/mounts; cat /etc/os-release; echo '+$m)+"`r")
  $s='';$sw.Restart();$pat='(?m)^'+[regex]::Escape($m)+'\r?$'
  do {$s+=$p.ReadExisting();Start-Sleep -Milliseconds 50} while($sw.Elapsed.TotalSeconds -lt 20 -and $s -notmatch $pat)
  Write-Output $s
  if($s -notmatch $pat){throw 'ACM result marker missing'}
  if($s -match '(?m)^systemd\r?$' -and $s -match '(?m)^/dev/mmcblk0p24 / ext4 ' -and $s -match 'ID=debian'){Write-Output 'SYSTEMD_ROOTFS_PASS'}
  else {Write-Output 'SYSTEMD_ROOTFS_NOT_CONFIRMED'}
} catch {Write-Output ('ACM_CHECK_STOP: '+$_.Exception.Message);exit 1}
finally {if($p -and $p.IsOpen){$p.Close()}}
'''

def acm_check():
    ps=Path('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe')
    if not ps.is_file():
        note('ACM check unavailable; preserve boot log'); return
    try:
        code=base64.b64encode(PS.encode('utf-16-le')).decode('ascii')
        p=subprocess.run([str(ps),'-NoProfile','-NonInteractive','-EncodedCommand',code],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=100)
        note('ACM CHECK:\n'+p.stdout.decode(errors='replace')+'\nRC='+str(p.returncode))
    except (OSError,subprocess.TimeoutExpired) as e:
        note('ACM check unavailable: '+str(e))

def main():
    global LOG
    need(hashlib.sha256(SERIAL.encode()).hexdigest() ==
         '12daf7b6cb064e0e5a0d12693e57fd1c19cd18aa1b029632bc9374f964baada0',
         'Archived device identity unavailable or different. See release/ov5647/INSTALL_KO.md.')
    note('E850 boot automation v3 (Fastboot continuation)')
    need(sys.argv[1:] in ([],['--resume-fastboot']), 'Usage: e850-boot-v3.py [--resume-fastboot]')
    resume = sys.argv[1:] == ['--resume-fastboot']
    need(os.geteuid()==0,'Run under sudo with HOME preserved')
    need(ARC.is_file() and ARC.stat().st_size==2336458 and hashlib.sha256(ARC.read_bytes()).hexdigest()==SHA,'Fixed archive missing or changed')
    need(shutil.which('fastboot') and shutil.which('fuser'),'fastboot/fuser required')
    p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
    need(any((a/'idVendor').is_file() and (a/'idProduct').is_file() and (a/'idVendor').read_text().strip()=='0403' and (a/'idProduct').read_text().strip()=='6001' for a in (p,*p.parents)),'Wrong FTDI UART')
    r=subprocess.run(['fuser',PORT],capture_output=True,text=True)
    need(r.returncode==1 and not r.stdout.strip() and not r.stderr.strip(),'UART busy; exit Minicom without reset first')
    if resume:
        # Explicit resume flag uses the same lab/write approval already
        # supplied for the interrupted attempt, not approval for new writes.
        note('Same-session resume: p24 boot writes may occur; full recovery not established.')
    else:
        need(input('First Debian boot may write userdata p24. Full eMMC recovery is NOT established. Only at U-Boot => with physical access and lab/write approval, type BOOT: ')=='BOOT','Not authorized')
    path=PUBLIC/('e850-systemd-boot-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as LOG:
        note('LOG: '+str(path))
        fd=os.open(PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
        original=termios.tcgetattr(fd)
        try:
            fcntl.ioctl(fd,termios.TIOCEXCL)
            tty.setraw(fd,termios.TCSANOW)
            cfg=termios.tcgetattr(fd)
            cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0))
            cfg[4]=cfg[5]=termios.B115200
            termios.tcsetattr(fd,termios.TCSANOW,cfg)
            termios.tcflush(fd,termios.TCIFLUSH)
            if resume:
                resume_fastboot(fd)
            else:
                boot(fd)
            acm_check()
        except (Exception,KeyboardInterrupt) as e:
            note('STOP: '+str(e)); raise
        finally:
            original[2]&=~termios.HUPCL
            try: termios.tcsetattr(fd,termios.TCSANOW,original); fcntl.ioctl(fd,termios.TIOCNXCL)
            finally: os.close(fd)
            note('UPLOAD THIS LOG: '+str(path))
    print('Capture complete; review evidence before declaring boot PASS.')

if __name__=='__main__':
    try: main()
    except (Exception,KeyboardInterrupt) as e:
        print('STOP: '+str(e)+'; no automatic retry, flash, saveenv or reboot.',file=sys.stderr)
        sys.exit(1)

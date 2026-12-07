#!/usr/bin/env python3
"""STEP29-9: save verified r2 boot default, validate automatic reset boot.
No flash, raw device writes or removal of original boot artifacts.
"""
import importlib.util, hashlib, os, re, sys, time, struct, zlib, fcntl, termios, tty, shutil, subprocess
from pathlib import Path
P=Path('/mnt/c/Users/Public')

def need(ok,msg):
    if not ok: raise RuntimeError(msg)

def load():
    p=P/'e850-r2-test.py'
    need(hashlib.sha256(p.read_bytes()).hexdigest()=='7ff2311f36106378f4dbfa3d5d4b0052cc0e32d53286c934f881494da194ebe8','r2 test script hash mismatch')
    spec=importlib.util.spec_from_file_location('r2test',p)
    b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
    return b

def backup(a):
    p=P/'e850-repair-v2.ps1'
    need(hashlib.sha256(p.read_bytes()).hexdigest()=='c48c0d2d1cbbbd9d9ef1e0244fc25e6c9bbec9e6b5bbdc02837e4c5fa9278028','Backup helper hash mismatch')
    code=p.read_text().split("$probe=@'",1)[0].replace('e850-repair-v2-','e850-env-r2-')
    code+=r'''
try {
    $d=@(Get-PnpDevice -PresentOnly -Class Ports | Where-Object { $_.Status -eq 'OK' -and $_.InstanceId -match 'VID_1D6B&PID_0104' -and $_.FriendlyName -match '\(COM12\)$' })
    if($d.Count -ne 1){throw 'Expected COM12 not found'}
    $p=New-Object System.IO.Ports.SerialPort('COM12',115200,'None',8,'One')
    $p.DtrEnable=$true;$p.RtsEnable=$true;$p.ReadBufferSize=1048576;$p.WriteTimeout=10000;$p.Open()
    $p.Write("`r");Start-Sleep -Milliseconds 500
    $g=Evidence 'LIVE R2 GUARD' 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r; cat /sys/block/mmcblk0boot1/force_ro; cat /sys/block/mmcblk0/size'
    $l=@($g.Text -split '\r?\n' | ForEach-Object {$_.Trim()} | Where-Object {$_})
    if($g.RC -ne 0 -or $l.Count -ne 5 -or $l[0] -ne 'systemd' -or $l[1] -notmatch '^/dev/mmcblk0p24\s+ext4\s+rw(?:,|$)' -or $l[2] -ne '5.10.157-debian-r2-g3b6b9ca51034-dirty' -or $l[3] -ne '1' -or $l[4] -ne '122142720'){throw 'Wrong board or boot1 guard'}
    Backup 'boot1-env.bin' '/dev/mmcblk0boot1' 0 256
    Note ('CURRENT_ENV_BACKUP_DIR '+[IO.Path]::GetFileName($dir))
} catch {Note ('STOP: '+$_.Exception.Message);exit 1}
finally {if($p -and $p.IsOpen){$p.Close()}}
'''
    rc,t=a.powershell(code,120)
    m=re.search(r'(?m)^CURRENT_ENV_BACKUP_DIR (e850-env-r2-[\w-]+)\s*$',t)
    need(rc==0 and m,'Current environment backup not confirmed')
    raw=(P/m[1]/'boot1-env.bin').read_bytes();need(len(raw)==131072,'Backup size mismatch')
    h=hashlib.sha256(raw).hexdigest();need('sha256='+h in t,'Backup hash mismatch')
    valid=[]
    for i in (0,65536):
        block=raw[i:i+65536]
        if struct.unpack_from('<I',block)[0]==zlib.crc32(block[5:])&0xffffffff:
            vals=dict(x.split(b'=',1) for x in block[5:].split(b'\0\0',1)[0].split(b'\0') if b'=' in x)
            valid.append(vals)
    need(any(all(v.get(k.encode())==a.VARS[k].encode() for k in ('bootcmd','e850_kernel','e850_initrd','e850_fdt')) for v in valid),'No valid saved baseline in backup')
    a.note('CURRENT_ENV_BACKUP_PASS; valid redundant slots='+str(len(valid)))

def configure(a,b,fd):
    a.verify_version(fd);a.check_layout(a.command(fd,'bdinfo'))
    need('mmc0(part 0) is current device' in a.command(fd,'mmc dev'),'Wrong MMC area')
    t=a.command(fd,'mmc info');need('mmc@12100000' in t and 'DP6DAB' in t and re.search(r'Rd Block Len:\s*512\b',t),'Wrong MMC')
    need(re.search(r'^\s*24\s+0x0*88b010\s+0x0*747bfaf\s+"userdata"\s*$',a.command(fd,'mmc part'),re.M|re.I),'Wrong p24')
    for k,v in a.VARS.items():need(a.read_env_value(a.command(fd,'printenv '+k),k)==v,'Baseline changed: '+k)
    a.verify_env(a.command(fd,'printenv bootargs fdt_high initrd_high'))
    for key,(addr,size,crc,path) in zip(('e850_kernel','e850_dtb','e850_initrd'),b.FILES):
        value=f'ext4load mmc 0:18 {addr:x} {path} && test "${{filesize}}" = {size:x}'
        if key!='e850_dtb':a.set_and_verify(fd,key,value)
        t=a.command(fd,'if run '+key+'; then echo E850_LOAD_PASS; else echo E850_LOAD_FAIL; fi',60)
        need(re.search(r'(?m)^E850_LOAD_PASS\s*$',t) and re.search(r'\b'+str(size)+r' bytes read\b',t),'Load guard: '+key)
        a.check_crc(a.command(fd,f'crc32 {addr:x} {size:x}'),addr,size,crc)
    cmd=a.VARS['bootcmd'].replace('0x23a6ca','0x23a863');a.set_and_verify(fd,'bootcmd',cmd)
    t=a.command(fd,'if run e850_fdt; then echo E850_FDT_PASS; else echo E850_FDT_FAIL; fi')
    need(re.search(r'(?m)^E850_FDT_PASS\s*$',t),'FDT guard');a.verify_header(a.command(fd,'fdt header'));a.verify_fdt_args(a.command(fd,'fdt print /chosen bootargs'))
    a.note('R2_DEFAULT_REHEARSAL_PASS; old files retained')
    need(input('Persist r2 default to boot1 env only. Full recovery not established. Type SAVE-R2: ')=='SAVE-R2','Not approved; no saveenv')
    t=a.command(fd,'saveenv',60)
    need('Saving Environment to MMC' in t and re.search(r'\bOK\b',t) and not re.search(r'fail|error|unable',t,re.I),'saveenv not confirmed; do not retry/reset')
    a.note('R2_ENV_SAVE_ACK');a.send(fd,'reset\r');t=a.read_uart(fd,100)
    need('Loading Environment from MMC... Reading from MMC(0)... OK' in t and t.count('LDFW Decryption success')>=5 and 'Linux version '+b.REL in t,'Automatic r2 boot not confirmed')
    b.runtime(a);a.note('STEP29_9_R2_DEFAULT_PASS; reset automatic boot verified')

def cold(a,b,fd):
    if input('For physical POWER-only boot test, type COLD-R2. Enter to skip: ')!='COLD-R2':
        a.note('COLD_BOOT_NOT_RUN');return
    rc,t=a.powershell(a.PS_SHUTDOWN,65)
    need(rc==0 and 'ORDERLY_POWEROFF_REQUEST_SENT' in t,'Poweroff not confirmed')
    a.read_uart(fd,15)
    need(input('Confirm board is physically OFF (no forced power cut). Type OFF: ')=='OFF','Poweroff not confirmed')
    a.note('Press POWER now. UART capture only; no countdown interruption or commands.')
    t=a.read_uart(fd,120)
    need('Loading Environment from MMC... Reading from MMC(0)... OK' in t and t.count('LDFW Decryption success')>=5 and 'Linux version '+b.REL in t,'Cold automatic r2 boot not confirmed')
    b.runtime(a);a.note('STEP29_9_COLD_POWER_PASS; no host boot commands')

def main():
    need(os.geteuid()==0,'Run sudo preserving HOME');need(not sys.argv[1:],'No arguments supported')
    b=load();a=b.load_helper()
    path=P/('e850-r2-default-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        a.note('LOG: '+str(path))
        try:
            a.host_guard()
            p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
            need(any((x/'idVendor').is_file() and (x/'idProduct').is_file() and (x/'idVendor').read_text().strip()=='0403' and (x/'idProduct').read_text().strip()=='6001' for x in (p,*p.parents)),'Wrong FTDI UART')
            need(shutil.which('fuser'),'fuser missing');r=subprocess.run(['fuser',a.PORT],capture_output=True,text=True);need(r.returncode==1 and not r.stdout.strip() and not r.stderr.strip(),'UART busy; close Minicom')
            need(input('Backup and software reboot for r2 default setup. With lab approval and physical recovery access type PREPARE-R2: ')=='PREPARE-R2','Not approved')
            backup(a)
            old_code=b.reboot_code
            b.reboot_code=lambda helper:old_code(helper).replace(r'5\.10\.157-debian-g3b6b9ca51034-dirty$',r'5\.10\.157-debian-r2-g3b6b9ca51034-dirty$')
            fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK);old=termios.tcgetattr(fd)
            try:
                fcntl.ioctl(fd,termios.TIOCEXCL);tty.setraw(fd,termios.TCSANOW);cfg=termios.tcgetattr(fd);cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0));cfg[4]=cfg[5]=termios.B115200;termios.tcsetattr(fd,termios.TCSANOW,cfg);termios.tcflush(fd,termios.TCIFLUSH)
                b.wait_reboot(a,fd);configure(a,b,fd);cold(a,b,fd)
            finally:
                old[2]&=~termios.HUPCL
                try:termios.tcsetattr(fd,termios.TCSANOW,old);fcntl.ioctl(fd,termios.TIOCNXCL)
                finally:os.close(fd)
        except (Exception,KeyboardInterrupt) as e:a.note('STOP: '+str(e)+'; no automatic retry or forced power cut');return 1
        finally:a.note('UPLOAD ONLY: '+str(path))
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

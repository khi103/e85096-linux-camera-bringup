#!/usr/bin/env python3
"""STEP37-B: correct volatile bootargs only; never saveenv or reinstall."""
import fcntl, hashlib, importlib.util, os, re, shutil, subprocess, sys, termios, time, tty
from pathlib import Path
P = Path('/mnt/c/Users/Public')
PRIOR = 'e850-r3-test-20261208-161021-85149b.log'
PRIOR_SHA = '53103b30326b40b7adddcc116ca3ecaa60ba2b4c2797d4775f9a91b7627ee0bf'
R3 = '5.10.157-debian-r3-g3b6b9ca51034-dirty'
UBOOT = '127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3'
TOKEN = 'dummy_hcd.num=0'

def need(ok, why):
    if not ok: raise RuntimeError(why)

def verified(p, digest):
    data = p.read_bytes()
    need(hashlib.sha256(data).hexdigest() == digest, 'Identity mismatch: '+p.name)
    return data

def load():
    p = P/'e850-r3-test.py'
    verified(p, '8610119621d88a068da9ec1d9e3e3feef89643b5408533bc922a20418313f578')
    spec = importlib.util.spec_from_file_location('r3_test', p)
    r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
    return r

def source_evidence(a):
    src = Path.home()/'soc-project/u-boot'
    def git(*args, allowed=(0,)):
        p = subprocess.run(['git','-C',str(src),*args], capture_output=True, text=True, timeout=30)
        need(p.returncode in allowed, 'U-Boot source query failed: '+args[0])
        return p.stdout
    need(git('rev-parse','HEAD').strip()==UBOOT,'Local U-Boot HEAD changed')
    a.note('U_BOOT_SOURCE_HEAD='+UBOOT+'; worktree evidence, not binary identity')
    matches = git('grep','-n','-E',r'fdt_chosen\(|env_get\("bootargs"\)|image_setup_libfdt\(', '--','boot','common','lib','arch/arm/lib',allowed=(0,1))
    a.note('U_BOOT_FDT_SOURCE_MATCHES\n'+('\n'.join(matches.splitlines()[:80]) or '(none)'))
    need(bool(matches),'No local bootargs/FDT source evidence')
    for rel in ('boot/fdt_support.c','boot/image-fdt.c','boot/bootm.c','common/fdt_support.c','common/image-fdt.c'):
        p=src/rel
        if not p.is_file(): continue
        lines=p.read_text(errors='replace').splitlines()
        a.note('SOURCE_SHA256 '+rel+' '+hashlib.sha256(p.read_bytes()).hexdigest())
        idx=set()
        for i,line in enumerate(lines):
            if re.search(r'fdt_chosen\(|env_get\("bootargs"\)|image_setup_libfdt\(',line):
                idx.update(range(max(0,i-5),min(len(lines),i+16)))
        if idx: a.note(rel+'\n'+'\n'.join(f'{i+1}: {lines[i]}' for i in sorted(idx)[:150]))
    cfg=Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/build/.config'
    conf=verified(cfg,'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777').decode().splitlines()
    need(all(x in conf for x in ('# CONFIG_USB_DUMMY_HCD is not set','CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y','CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y')),'r3 config guard failed')
    a.note('R3_CONFIG_IDENTITY_PASS')

def preflight(r,a):
    # Same exact artifact and clock checks as STEP37, now against live r3.
    old=r.R2
    try: r.R2=R3; r.preflight(a)
    finally: r.R2=old

def volatile_candidate(m,a,fd):
    old_command=a.command
    original=' '.join(a.ARGS)
    need(original.split().count(TOKEN)==1,'Unexpected baseline token')
    new=' '.join(x for x in original.split() if x!=TOKEN)
    expected='fdt set /chosen bootargs "'+new+'"'
    changed=False
    def command(handle,s,*args,**kwargs):
        nonlocal changed
        if s==expected:
            need(not changed,'Duplicate bootargs change')
            # The earlier helper has already checked saved env, MMC, CRC, and FDT.
            a.set_and_verify(handle,'bootargs',new)
            changed=True
            a.note('VOLATILE_BOOTARGS_PASS; no saveenv')
        need(not re.match(r'^\s*(saveenv|env\s+save)\b',s),'Persistent environment write forbidden')
        return old_command(handle,s,*args,**kwargs)
    a.command=command
    old_send=a.send
    def send(handle,s):
        if s.startswith('booti '): need(changed,'Volatile bootargs not verified; no booti')
        return old_send(handle,s)
    a.send=send
    try: m.candidate_boot(a,fd); need(changed,'Bootargs change not reached')
    finally: a.command=old_command; a.send=old_send

def main():
    need(os.geteuid()==0 and not sys.argv[1:],'Run sudo preserving HOME, no arguments')
    r=load(); m=r.prepare(); b,a=m.load()
    path=P/('e850-r3-args-test-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        try:
            a.note('LOG: '+str(path))
            verified(P/PRIOR,PRIOR_SHA); source_evidence(a); a.host_guard(); preflight(r,a)
            p=Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
            need(any((x/'idVendor').is_file() and (x/'idProduct').is_file() and (x/'idVendor').read_text().strip()=='0403' and (x/'idProduct').read_text().strip()=='6001' for x in (p,*p.parents)),'Wrong FTDI UART')
            need(shutil.which('fuser'),'fuser missing')
            busy=subprocess.run(['fuser',a.PORT],capture_output=True,text=True)
            need(busy.returncode==1 and not busy.stdout.strip() and not busy.stderr.strip(),'UART busy; close Minicom')
            old_code=b.reboot_code
            def reboot_code(helper):
                s=old_code(helper); anchor=r'5\.10\.157-debian-g3b6b9ca51034-dirty$'
                need(s.count(anchor)==1,'Reboot release guard changed')
                return s.replace(anchor,re.escape(R3)+'$')
            b.reboot_code=reboot_code
            need(input('Orderly reboot and volatile bootargs only; r2 default retained. With physical recovery access type TEST-ARGS: ')=='TEST-ARGS','Not approved')
            fd=os.open(a.PORT,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK); old=termios.tcgetattr(fd)
            try:
                fcntl.ioctl(fd,termios.TIOCEXCL); tty.setraw(fd,termios.TCSANOW)
                cfg=termios.tcgetattr(fd); cfg[2]=(cfg[2]|termios.CLOCAL|termios.CREAD)&~(termios.HUPCL|getattr(termios,'CRTSCTS',0)); cfg[4]=cfg[5]=termios.B115200
                termios.tcsetattr(fd,termios.TCSANOW,cfg); termios.tcflush(fd,termios.TCIFLUSH)
                b.wait_reboot(a,fd); volatile_candidate(m,a,fd); m.runtime(a,b)
                a.note('STEP37B_R3_BOOTARGS_PASS; saved early-r2 default unchanged; no cold test')
            finally:
                old[2]&=~termios.HUPCL
                try: termios.tcsetattr(fd,termios.TCSANOW,old); fcntl.ioctl(fd,termios.TIOCNXCL)
                finally: os.close(fd)
        except (Exception,KeyboardInterrupt) as e: a.note('STOP: '+str(e)+'; no retry or forced power cut'); return 1
        finally: a.note('UPLOAD ONLY: '+str(path))
    return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (Exception,KeyboardInterrupt) as e: print('STOP: '+str(e),flush=True); sys.exit(1)

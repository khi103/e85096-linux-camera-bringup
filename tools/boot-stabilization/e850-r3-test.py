#!/usr/bin/env python3
"""STEP37: one-time r3 boot, preserving saved early-r2 environment."""
import hashlib, inspect, re, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
R2='5.10.157-debian-r2-g3b6b9ca51034-dirty'
R3=R2.replace('-r2-','-r3-')
IH='7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'
AH='fc7a05a4a105503d537fde6a24389085628723ec4d298d9ec141dd2671407d2d'
SIZE=2441492

def need(ok,msg):
    if not ok:raise RuntimeError(msg)

def once(s,old,new):
    need(s.count(old)==1,'Unexpected helper anchor: '+old[:80]);return s.replace(old,new,1)

def clean_evidence(t):
    # Scope to actual kernel lines; absence of load errors is not full Wi-Fi validation.
    lines='\n'.join(x for x in t.splitlines() if re.match(r'^\[\s*\d+\.\d+\]',x))
    return bool(re.search(r"cfg80211: Loaded X\.509 cert 'wens:",lines) and not re.search(r'(?i)(regulatory\.db.*(?:fail|error|malformed|invalid)|(?:fail|error|malformed|invalid).*regulatory\.db|Number of emulated UDC must|System time before build time|corrupted or uncleanly shut down|Kernel panic)',lines))

def preflight(a):
    q='cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r; cat /sys/class/rtc/rtc0/hctosys; cat /sys/class/rtc/rtc0/since_epoch; sha256sum /boot/Image-r3 /boot/initramfs-r3.cpio.gz; test -d /lib/modules/'+R3
    ps=a.PS_COMMON+"\ntry{OpenPort 15\n$s=Query '"+q+"'\nWrite-Output $s\n}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}\nfinally{if($p -and $p.IsOpen){$p.Close()}}\n"
    rc,t=a.powershell(ps,80)
    need(rc==0 and re.search(r'(?m)^systemd\s*$',t) and re.search(r'(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)',t) and re.search(r'(?m)^'+re.escape(R2)+r'\s*$',t) and re.search(r'(?m)^1\s*$',t),'Wrong live r2/RTC')
    for h,n in ((IH,'Image-r3'),(AH,'initramfs-r3.cpio.gz')):need(re.search(r'(?m)^'+h+r'\s+/boot/'+re.escape(n)+r'\s*$',t),'Candidate hash mismatch: '+n)
    e=re.findall(r'(?m)^(\d{10})\s*$',t);need(len(e)==1 and abs(int(e[0])-time.time())<=120,'RTC differs from host')
    a.note('R3_PREFLIGHT_PASS')

def runtime(a,b,original):
    # Adapt the verified helper function, not its results or PASS markers.
    code=inspect.getsource(b.runtime)
    code=once(code,r'5\.10\.157-debian-r2-g3b6b9ca51034-dirty$',r'5\.10\.157-debian-r3-g3b6b9ca51034-dirty$')
    need(code.count('R2_SYSTEMD_AUTOFS_PASS')==2,'Runtime marker mismatch')
    exec(compile(code.replace('R2_SYSTEMD_AUTOFS_PASS','R3_SYSTEMD_AUTOFS_PASS'),'<verified r3 runtime>','exec'),b.__dict__)
    original(a,b)
    q='cat /proc/cmdline; dmesg | grep -Ei "cfg80211|regulatory\\.db|emulated UDC|EARLY RTC|Handing PID1|crng init|initial console"; systemctl show proc-sys-fs-binfmt_misc.automount -p ActiveState -p SubState; journalctl -b -u systemd-journald --no-pager; if command -v iw >/dev/null; then iw reg get; fi; true'
    ps=a.PS_COMMON+"\ntry{OpenPort 15\n$s=Query '"+q+"'\nWrite-Output $s\n}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}\nfinally{if($p -and $p.IsOpen){$p.Close()}}\n"
    rc,t=a.powershell(ps,90)
    need(rc==0 and clean_evidence(t),'r3 regulatory/UDC/time log checks not confirmed')
    cmd=[x for x in t.splitlines() if x.startswith('stack_depot_disable=') or x.startswith('maxcpus=')]
    need(len(cmd)==1 and 'dummy_hcd.num=' not in cmd[0] and 'root=/dev/mmcblk0p24' in cmd[0],'Candidate command line mismatch')
    need('ActiveState=active' in t and 'SubState=running' in t,'Automount not active')
    need(not re.search(r'(?im)^.*systemd-journald\[\d+\]:.*(?:corrupted or uncleanly shut down|System time before build time)',t),'Journal warning returned')
    a.note('R3_REGDB_CERT_AND_NO_LOAD_ERROR_PASS; no dummy UDC warning; RF behavior not tested')

def prepare():
    p=P/'e850-early-test.py';raw=p.read_bytes()
    need(hashlib.sha256(raw).hexdigest()=='9e14078f243740e7f98fb7a6e14cbf8875abe7e2613e4a03991bb8e8d653c37b','Verified early-test helper changed')
    s=raw.decode()
    for old,new in [("REL='"+R2+"'","REL='"+R3+"'"),("ARC='/boot/initramfs-r2-early.cpio.gz'","ARC='/boot/initramfs-r3.cpio.gz'"),('SIZE=2437822','SIZE=2441492'),("SHA='647a06150171801ac5368a98feafb3aee2bfe6d8f1b365cdb0938cbde4451742'","SHA='"+AH+"'"),("46926148,'c7fbcc92','/boot/Image-r2'","46926148,'7ab0f2cf','/boot/Image-r3'"),("SIZE,'b69cf007'","SIZE,'da3e801a'"),("replace('/boot/initramfs-e850-storage-identityfix.cpio.gz','/boot/initramfs-r2.cpio.gz').replace('23a6ca','23a863')","replace('/boot/initramfs-e850-storage-identityfix.cpio.gz','/boot/initramfs-r2-early.cpio.gz').replace('23a6ca','2532be')"),("replace('0x23a6ca','0x23a863')","replace('0x23a6ca','0x2532be')"),("    a.note('EARLY_FILES_CRC_PASS; no saveenv')","    args=' '.join(a.ARGS).replace('dummy_hcd.num=0 ','')\n    a.command(fd,'fdt set /chosen bootargs \"'+args+'\"')\n    old_args=a.ARGS;a.ARGS=[args]\n    try:a.verify_fdt_args(a.command(fd,'fdt print /chosen bootargs'))\n    finally:a.ARGS=old_args\n    a.note('R3_FILES_CRC_PASS; trial FDT only; no saveenv')"),("    a.note('EARLY_RTC_UART_PASS')","    need(clean_evidence(t),'r3 UART certificate or warning gate failed')\n    a.note('R3_UART_PASS')"),("regdb_diagnostic(a);preflight(a)","preflight(a)"),("'e850-early-test-'","'e850-r3-test-'"),("One-time early RTC boot, no saveenv. With physical recovery access type TEST-EARLY: ","One-time r3 boot, no saveenv. With physical recovery access type TEST-R3: "),("=='TEST-EARLY'","=='TEST-R3'"),("STEP33_EARLY_RTC_PASS; saved r2 default unchanged; physical poweroff retention not tested","STEP37_R3_PASS; saved early-r2 default unchanged; no cold test")]:s=once(s,old,new)
    m=types.ModuleType('r3_trial');m.clean_evidence=clean_evidence;exec(compile(s,str(p),'exec'),m.__dict__)
    original=m.runtime;m.runtime=lambda a,b:runtime(a,b,original);m.preflight=preflight
    return m

if __name__=='__main__':
    try:raise SystemExit(prepare().main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),flush=True);raise SystemExit(1)

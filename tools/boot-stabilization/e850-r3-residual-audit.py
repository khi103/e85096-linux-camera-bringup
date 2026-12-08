#!/usr/bin/env python3
"""STEP39: collect residual boot evidence; no reboot, writes or driver probes."""
import gzip, hashlib, importlib.util, os, re, subprocess, sys, time
from pathlib import Path
P = Path('/mnt/c/Users/Public')
B = Path.home() / 'soc-project/linux510-out-base'
S = B.parent / 'linux510-vendor'
U = B.parent / 'u-boot'
REL = '5.10.157-debian-r3-g3b6b9ca51034-dirty'
PRIOR = 'e850-r3-default-20261208-173936-c90018.log'
PRIOR_SHA = 'ea48c6a4c9db3d1212a704d3aa76b9c6a89d5534d3f3690a1b33e4e4769cfaf7'
HELPER_SHA = '1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20'


def need(ok, msg):
    if not ok: raise RuntimeError(msg)


def verified(p, digest):
    raw = p.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == digest, 'Identity mismatch: '+p.name)
    return raw


def prior_evidence(t):
    need('[HOST] STEP38_R3_DEFAULT_PASS' in t and '[HOST] STEP38_COLD_R3_PASS;' in t and '[HOST] STOP:' not in t, 'Prior STEP38 evidence incomplete')
    cold = t.split('[HOST] Press POWER once now.', 1)[1]
    starts = list(re.finditer(r'(?m)^U-Boot 2026\.01-dirty', cold))
    need(len(starts)==2 and cold.count('Starting kernel ...')==1, 'Unexpected prior cold capture')
    first = cold[starts[0].start():starts[1].start()]
    need('Hit any key to stop autoboot: 1' in first and 'Starting kernel' not in first, 'Unexpected first countdown')
    return len(starts)


QUERIES = [
    ('RESET_EVIDENCE', 'cat /proc/uptime; if test -r /proc/reset_reason; then cat /proc/reset_reason; else echo PROC_RESET_REASON_ABSENT; fi; ls -ld /proc/last_kmsg /sys/fs/pstore/* /sys/class/sec/* 2>/dev/null || true; dmesg | grep -Ei "reset reason|reset_reason|reset status|watchdog|power.on reason|boot reason|Kernel Booting SEQ" | tail -60; true'),
    ('CONSOLE', 'ls -l /dev/console /dev/ttyGS0 /dev/null; cat /proc/consoles; cat /sys/class/tty/console/active 2>/dev/null; ls -ld /sys/class/tty/ttySAC* /sys/class/tty/ttyGS0 2>/dev/null; true'),
    ('RNG_AND_CPU', 'for f in /sys/class/misc/hw_random/rng_current /sys/class/misc/hw_random/rng_available /proc/sys/kernel/random/entropy_avail /sys/devices/system/cpu/online /sys/devices/system/cpu/present /sys/devices/system/cpu/possible /sys/devices/system/cpu/offline /proc/sys/kernel/tainted; do echo "$f"; if test -r "$f"; then cat "$f"; else echo ABSENT; fi; done; ls -ld /dev/hwrng /sys/bus/platform/drivers/*rng* /sys/bus/platform/devices/*rng* 2>/dev/null; true'),
    ('MODULE_AND_BINDINGS', 'for m in exynos_chipid_v2 exynos_itmon e850_vbus e850_cpuhp; do echo MODULE=$m; modinfo -F filename "$m" 2>&1; modinfo -F signer "$m" 2>&1; done; for d in /sys/bus/platform/devices/ITMON@0 /sys/bus/platform/devices/135d0000.phy /sys/bus/platform/devices/12100000.dwmmc0 /sys/bus/platform/devices/13500000.dwmmc2; do echo "$d"; ls -ld "$d/driver" 2>/dev/null || echo UNBOUND_OR_ABSENT; done; true'),
    ('DISPLAY_CAMERA_READINESS', 'systemctl is-enabled e850-hdmi.service 2>&1; systemctl cat e850-hdmi.service 2>&1; ls -ld /dev/fb* /dev/video* /dev/media* /sys/class/graphics/* /sys/bus/i2c/devices/7-0036 /sys/bus/i2c/devices/7-0036/driver 2>/dev/null; modprobe -n -v dpu 2>&1; true'),
]


def live(a):
    guard = 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r; cat /proc/cmdline'
    blocks = ['try{','OpenPort 15',"$s=Query '"+guard+"'",'Write-Output $s',r"if($s -notmatch '(?m)^systemd\s*$' -or $s -notmatch '(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)' -or $s -notmatch '(?m)^5\.10\.157-debian-r3-g3b6b9ca51034-dirty\s*$' -or $s -match 'dummy_hcd\.num=' -or $s -notmatch 'root=/dev/mmcblk0p24'){throw 'Wrong live r3 baseline'}"]
    for label, cmd in QUERIES:
        blocks += ["Write-Output '=== "+label+" ==='", "$s=Query '"+cmd.replace("'", "''")+"'", 'Write-Output $s']
    blocks += ["Write-Output 'LIVE_RESIDUAL_AUDIT_COMPLETE'", "}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}", 'finally{if($p -and $p.IsOpen){$p.Close()}}']
    rc,t = a.powershell(a.PS_COMMON+'\n'+'\n'.join(blocks), 240)
    need(rc==0 and re.search(r'(?m)^LIVE_RESIDUAL_AUDIT_COMPLETE\s*$',t), 'Live evidence incomplete')


def cpio_nodes(raw):
    off = 0; nodes = []
    while off + 110 <= len(raw):
        need(raw[off:off+6] in (b'070701', b'070702'), 'Unexpected CPIO header')
        f = [int(raw[off+6+8*i:off+14+8*i],16) for i in range(13)]
        start = off+110; end = start+f[11]
        need(f[11]>0 and end<=len(raw) and raw[end-1]==0, 'Invalid CPIO name')
        name = raw[start:end-1].decode().removeprefix('./')
        data = (end+3)&~3; off = (data+f[6]+3)&~3
        need(off<=len(raw), 'Invalid CPIO length')
        if name=='TRAILER!!!': return nodes
        if name in ('dev','dev/console','dev/null'):
            nodes.append((name,oct(f[1]),f[9],f[10]))
    raise RuntimeError('CPIO trailer missing')


def local(a):
    def git(root,*args,allowed=(0,)):
        p = subprocess.run(['git','-C',str(root),*args],capture_output=True,text=True,errors='replace',timeout=60)
        need(p.returncode in allowed, 'Local git query failed: '+args[0]+' '+p.stderr[:300])
        return p.stdout
    for root, head in ((S,'3b6b9ca5103485746684be1921bc01c0c04c8420'),(U,'127a42c7257a6ffbbd1575ed1cbaa8f5408a44b3')):
        need(git(root,'rev-parse','HEAD').strip()==head,'Local source HEAD changed: '+root.name)
        a.note('SOURCE_HEAD '+root.name+' '+head+'; worktree, not flashed binary identity')
    conf = verified(B/'r3-regdb-6eyv3jp4/build/.config','ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777').decode()
    a.note('CONFIG_MATCHES\n'+'\n'.join(x for x in conf.splitlines() if re.search(r'CONFIG_(HW_RANDOM|MODULE_SIG|DEVTMPFS|SERIAL_SAMSUNG|CPU_IDLE|HOTPLUG_CPU|SMP)',x)))
    archive = B/'r3-candidate-bl38hq4e/initramfs-r3.cpio.gz'
    if archive.is_file():
        rows = cpio_nodes(gzip.decompress(verified(archive,'fc7a05a4a105503d537fde6a24389085628723ec4d298d9ec141dd2671407d2d')))
        a.note('CPIO_DEVICE_NODES '+repr(rows))
        a.note('CPIO_CONSOLE_PRESENT='+str(any(x[0]=='dev/console' for x in rows)))
    else: a.note('CPIO_INSPECTION_SKIPPED: expected local archive absent')
    for root,label,pattern,paths in [
        (S,'CONSOLE_SOURCE',r'unable to open an initial console|console_on_rootfs',['init','drivers/tty']),
        (S,'RNG_SOURCE',r'HW_RANDOM_EXYNOS|exynos.*trng|TRNG.*SMC|SMC.*TRNG',['drivers/char/hw_random','arch/arm64/boot/dts','include/soc','include/linux']),
        (S,'VENDOR_WARNINGS',r'Invalid Keep data of ITMON|sysreg_cmgp is not registered|failed to get node\(mmc-io-coherency\)|failed to register cpuidle driver',['drivers','kernel']),
        (S,'RESET_SOURCE',r'reset_reason|reset reason|RESET_STAT',['drivers/soc/samsung','drivers/rtc','drivers/mfd','drivers/power','arch/arm64']),
        (U,'UBOOT_RESET_SOURCE',r'reset_reason|reset reason|RESET_STAT|WTSR|SMPL',['board','arch/arm','drivers/power','drivers/watchdog']),
    ]:
        out=git(root,'grep','-n','-i','-E',pattern,'--',*paths,allowed=(0,1)).splitlines()
        a.note('=== '+label+' ('+str(len(out))+' matches, first 80) ===\n'+'\n'.join(out[:80]))
    a.note('LOCAL_RESIDUAL_AUDIT_COMPLETE')


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Run as ordinary WSL user, no sudo or arguments')
    p=P/'e850-auto-v2.py';verified(p,HELPER_SHA)
    spec=importlib.util.spec_from_file_location('e850_auto',p)
    a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    path=P/('e850-r3-residual-audit-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        try:
            a.note('LOG: '+str(path))
            n=prior_evidence(verified(P/PRIOR,PRIOR_SHA).decode(errors='replace').replace('\r',''))
            a.note('PRIOR_STEP38_VERIFIED; cold U-Boot starts='+str(n)+'; cause unknown')
            live(a);local(a)
            a.note('STEP39_EVIDENCE_COMPLETE; no hardware reconfiguration or reboot')
        except (Exception,KeyboardInterrupt) as e:a.note('STOP: '+str(e)+'; no retry');return 1
        finally:a.note('UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

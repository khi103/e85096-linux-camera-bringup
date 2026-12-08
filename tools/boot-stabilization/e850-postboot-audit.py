#!/usr/bin/env python3
"""STEP30: read-only live diagnostics and local reproduction inputs; no rebuild/reboot."""
import gzip, hashlib, importlib.util, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
P = Path('/mnt/c/Users/Public')
BASE = Path.home() / 'soc-project/linux510-out-base'
SRC = BASE.parent / 'linux510-vendor'
K = BASE / 'cleanup-kernel-ev_rcc3q'
REL = '5.10.157-debian-r2-g3b6b9ca51034-dirty'
LOG = None


def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def load(name, digest):
    p = P / name
    need(sha(p) == digest, 'Helper identity mismatch: '+name)
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def note(s):
    print(s, flush=True)
    LOG.write(s+'\n')
    LOG.flush()


def run(args, allowed=(0,), timeout=60):
    r = subprocess.run([str(x) for x in args], capture_output=True, timeout=timeout)
    need(r.returncode in allowed, 'Command failed: '+str(args[0])+' rc='+str(r.returncode))
    return r.stdout


def query_code(a):
    guard = 'cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r'
    queries = [
        ('RTC_BINDING', 'ls -l /sys/class/rtc /dev/rtc* 2>/dev/null; for p in /sys/bus/platform/devices/*rtc* /sys/bus/platform/drivers/*rtc*; do [ -e "$p" ] || continue; ls -ld "$p"; cat "$p/modalias" 2>/dev/null; readlink "$p/driver" 2>/dev/null; done; find /lib/modules/$(uname -r) -type f -iname "*rtc*.ko*" -exec modinfo {} \\; ; true'),
        ('RNG_BINDING', 'find /sys/firmware/devicetree/base -name compatible -exec grep -ailE "trng|rng|s2mpu12" {} + 2>/dev/null; cat /sys/class/misc/hw_random/rng_available; cat /proc/sys/kernel/random/entropy_avail; true'),
        ('CLOCK_AND_JOURNAL', 'date -u; timedatectl status; systemctl show systemd-journald.service -p KillMode -p TimeoutStopUSec -p ExecStop -p ExecStopPost; journalctl --header --no-pager -b 2>/dev/null | head -100; true'),
        ('FIRMWARE_PAIR', 'readlink -f /lib/firmware/regulatory.db; readlink -f /lib/firmware/regulatory.db.p7s; sha256sum /lib/firmware/regulatory.db*; ls -l /dev/console; cat /proc/consoles; true'),
        ('DISPLAY_READINESS', 'systemctl is-enabled e850-hdmi.service 2>/dev/null; systemctl cat e850-hdmi.service 2>/dev/null; modprobe -n -v dpu 2>&1; ls -l /dev/fb* /sys/class/graphics 2>/dev/null; ls -l /sys/bus/i2c/devices/7-0036 2>/dev/null; true'),
    ]
    blocks = ['try{','OpenPort 15',"$s=Query '"+guard+"'",'Write-Output $s',r"if($s -notmatch '(?m)^systemd\s*$' -or $s -notmatch '(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)' -or $s -notmatch '(?m)^5\.10\.157-debian-r2-g3b6b9ca51034-dirty\s*$'){throw 'Wrong running system'}"]
    for label, cmd in queries:
        blocks += ["Write-Output '=== "+label+" ==='", "$s=Query '"+cmd.replace("'", "''")+"'", 'Write-Output $s']
    blocks += ["Write-Output 'LIVE_AUDIT_COMPLETE'", "}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}", 'finally{if($p -and $p.IsOpen){$p.Close()}}']
    return a.PS_COMMON+'\n'+'\n'.join(blocks)


def collect(out):
    need(sha(K/'.config') == '74c0572ed8ea2441f40ab51af623c1b212bd9372181c536c548bf7dbcbc5df17', 'r2 config changed')
    need(run(['git','-C',SRC,'rev-parse','HEAD']).decode().strip() == '3b6b9ca5103485746684be1921bc01c0c04c8420', 'Vendor HEAD changed')
    diff = run(['git','-C',SRC,'diff','--no-ext-diff','--no-textconv','--binary','HEAD'], timeout=120)
    need(diff == (K/'source.diff').read_bytes(), 'Vendor source differs from r2 build snapshot')
    local = out/'local-source'; local.mkdir(mode=0o700)
    (local/'vendor-tree.diff').write_bytes(diff)
    (local/'untracked-files.txt').write_bytes(run(['git','-C',SRC,'ls-files','--others','--exclude-standard']))
    for name in ('.config','config.before','config.diff','kernel.release','modules.order','Module.symvers','module-files.sha256'):
        if (K/name).is_file():
            shutil.copy2(K/name, local/name)
    for name in ('e850-vbus','e850-cpuhp'):
        dest = local/name; dest.mkdir()
        for p in sorted((K/('ext-'+name)).iterdir()):
            if p.is_file() and not p.is_symlink() and (p.name in ('Makefile','Kbuild') or (p.suffix in ('.c','.h') and not p.name.endswith('.mod.c'))):
                shutil.copy2(p, dest/p.name)
    note('LOCAL_REPRO_SNAPSHOT_READY '+str(local)+' (keep local; review before sharing)')
    arc = BASE/'r2-candidate-n7hnhk4v/initramfs-r2.cpio.gz'
    need(sha(arc) == '6111475ca702e8909217b459c28870de87581831aaab4ba242e659b0b166cf93', 'r2 archive changed')
    parser = load('e850-r2-install.py','72bc38495439963e9aff60f3a67f322bc9b4a4a251a5ff8fb96ba47074bdfa96')
    rows = parser.parse(gzip.decompress(arc.read_bytes()))
    for n,_,f,d in rows:
        if n in ('dev','dev/console','dev/null','lib','lib/firmware') or 'regulatory.db' in n:
            note('CPIO '+n+' mode='+oct(f[1])+' rdev='+str(f[9:11])+' bytes='+str(len(d)))
    note('CPIO_CONSOLE_PRESENT='+str(any(n=='dev/console' for n,_,_,_ in rows)))
    note('CPIO_REGDB_PRESENT='+str(any(n.endswith('/regulatory.db') for n,_,_,_ in rows)))
    for name, roots, pattern in [
        ('RNG_SOURCE',['drivers/char/hw_random','arch/arm64/boot/dts','include/soc','include/linux'],r'HW_RANDOM_EXYNOS|exynos.*trng|TRNG.*SMC|SMC.*TRNG'),
        ('RTC_SOURCE',['drivers/rtc','drivers/mfd','arch/arm64/boot/dts'],r'RTC_DRV_S2MPU12|s2mpu12[-_].*rtc|s2mpu12.*RTC'),
    ]:
        data = run(['git','-C',SRC,'grep','-n','-i','-E',pattern,'--',*roots], allowed=(0,1), timeout=120).decode(errors='replace')
        (local/(name+'.txt')).write_text(data)
        note('=== '+name+' ===\n'+'\n'.join(data.splitlines()[:140]))
    note('LOCAL_REPRO_FILE_HASHES')
    for p in sorted(local.rglob('*')):
        if p.is_file(): note(sha(p)+'  '+str(p.relative_to(local)))


def main():
    global LOG
    need(os.geteuid()!=0,'Run as ordinary WSL user, no sudo')
    path=P/('e850-postboot-audit-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('x',encoding='utf-8') as LOG:
        try:
            note('LOG: '+str(path))
            a=load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20')
            rc,t=a.powershell(query_code(a),240)
            note(t);need(rc==0 and 'LIVE_AUDIT_COMPLETE' in t,'Live evidence incomplete')
            out=Path(tempfile.mkdtemp(prefix='postboot-audit-',dir=BASE));collect(out)
            note('STEP30_EVIDENCE_COMPLETE; no target writes, driver load, reboot or build')
        except (Exception,KeyboardInterrupt) as e:
            note('STOP: '+str(e));return 1
        finally:note('UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':sys.exit(main())

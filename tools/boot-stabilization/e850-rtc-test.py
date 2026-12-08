#!/usr/bin/env python3
"""STEP31: test installed RTC module and set UTC from host; no boot changes."""
import hashlib, importlib.util, os, re, subprocess, sys, time
from pathlib import Path
P=Path('/mnt/c/Users/Public')
K=Path.home()/'soc-project/linux510-out-base/cleanup-kernel-ev_rcc3q'
REL='5.10.157-debian-r2-g3b6b9ca51034-dirty'
MOD='kernel/drivers/rtc/rtc-s2mpu12.ko'

def need(ok,msg):
    if not ok: raise RuntimeError(msg)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def query(command, marker):
    # Always return the shell output, even on failure, before stopping.
    cmd='( '+command+' ); rc=$?; echo '+marker+'=$rc; true'
    return "$s=Query '"+cmd.replace("'","''")+"'\nWrite-Output $s\nif($s -notmatch '(?m)^"+marker+"=0$'){throw '"+marker+" failed'}\n"

def code(a,h):
    p='/lib/modules/'+REL+'/'+MOD
    guard='cat /proc/1/comm; findmnt -n -o SOURCE,FSTYPE,OPTIONS /; uname -r'
    pre='test -d /sys/module/s2mpu12_mfd && test "$(cat /sys/bus/platform/devices/s2mpu12-rtc/modalias)" = platform:s2mpu12-rtc && test "$(sha256sum '+p+' | cut -d\' \' -f1)" = '+h+' && command -v hwclock && modprobe -n -v rtc_s2mpu12'
    probe='if test ! -d /sys/module/rtc_s2mpu12; then timeout 12 modprobe --ignore-install rtc_s2mpu12 || exit 1; fi; test -L /sys/bus/platform/devices/s2mpu12-rtc/driver && test -c /dev/rtc0 && test "$(readlink -f /sys/class/rtc/rtc0/device)" = "$(readlink -f /sys/bus/platform/devices/s2mpu12-rtc)" && cat /sys/class/rtc/rtc0/name /sys/class/rtc/rtc0/since_epoch && timeout 8 hwclock --show --utc --noadjfile'
    setclock='date -u -s @HOST_EPOCH && timeout 8 hwclock --systohc --utc --noadjfile && a=$(cat /sys/class/rtc/rtc0/since_epoch) && sleep 2 && b=$(cat /sys/class/rtc/rtc0/since_epoch) && now=$(date -u +%s) && echo RTC_EPOCH_BEFORE=$a && echo RTC_EPOCH_AFTER=$b && echo SYSTEM_EPOCH=$now && test "$((b-a))" -ge 1 && test "$((b-a))" -le 5 && test "$((now-b))" -ge -3 && test "$((now-b))" -le 3 && test "$((now-HOST_EPOCH))" -ge 0 && test "$((now-HOST_EPOCH))" -le 25'
    setq=query(setclock,'RTC_CLOCK_SYNC_RC').replace("$s=Query '","$s=Query ('",1).replace("; true'\nWrite-Output", "; true'.Replace('HOST_EPOCH',[string]$epoch))\nWrite-Output",1)
    need(".Replace('HOST_EPOCH'" in setq,'Clock substitution missing')
    return a.PS_COMMON+'\ntry{\nOpenPort 15\n$s=Query \''+guard+"'\nWrite-Output $s\n"+r"if($s -notmatch '(?m)^systemd\s*$' -or $s -notmatch '(?m)^/dev/mmcblk0p24\s+ext4\s+rw(?:,|\s|$)' -or $s -notmatch '(?m)^5\.10\.157-debian-r2-g3b6b9ca51034-dirty\s*$'){throw 'Wrong running system'}"+'\n'+query(pre,'RTC_PREFLIGHT_RC')+query(probe,'RTC_BIND_AND_READ_RC')+"$epoch=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()\nif($epoch -lt 1796601600 -or $epoch -gt 2145916799){throw 'Host clock outside expected range'}\nWrite-Output ('HOST_UTC_EPOCH='+$epoch)\n"+setq+query('date -u; timedatectl status; cat /sys/class/rtc/rtc0/hctosys; systemctl is-system-running; systemctl --failed --no-pager --plain; dmesg | grep -iE "rtc|s2mpu12" | tail -30; true','RTC_POSTCHECK_RC')+"Write-Output 'RTC_LIVE_CLOCK_PASS'\n}catch{Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1}\nfinally{if($p -and $p.IsOpen){$p.Close()}}\n"

def main():
    need(os.geteuid()!=0,'Run as ordinary WSL user, no sudo')
    helper=P/'e850-auto-v2.py'
    need(sha(helper)=='1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20','Helper identity mismatch')
    spec=importlib.util.spec_from_file_location('verified_acm',helper);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    path=P/('e850-rtc-test-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        try:
            a.note('LOG: '+str(path))
            manifest=K/'module-files.sha256'
            need(sha(manifest)=='114e51bcccad444083128e3d9d44492a5ba6315734939953c089a04b0462a76a','Module manifest changed')
            rows={n.removeprefix('./'):h for h,n in (l.split('  ',1) for l in manifest.read_text().splitlines())}
            h=rows[MOD];need(re.fullmatch('[0-9a-f]{64}',h) and sha(K/'module-root/lib/modules'/REL/MOD)==h,'RTC module hash mismatch')
            a.note('RTC_MODULE_SHA256='+h)
            src=K.parent.parent/'linux510-vendor'
            for n in ('drivers/char/hw_random/exyswd-rng.c','drivers/rtc/rtc-s2mpu12.c'):
                f=src/n;a.note('SOURCE '+n+' exists='+str(f.is_file()))
                if f.is_file():
                    lines=f.read_text(errors='replace').splitlines();a.note('\n'.join(lines[:220] if 'exyswd' in n else lines[740:990]))
            for line in (K/'.config').read_text().splitlines():
                if re.search(r'CONFIG_(RTC_HCTOSYS|RTC_SYSTOHC|HW_RANDOM_EXYNOS|USB_DUMMY_HCD|SERIAL_SAMSUNG|SERIAL_CORE_CONSOLE)',line):a.note(line)
            need(input('Load RTC driver and set board UTC from PC clock; no reboot. Type RTC-TEST: ')=='RTC-TEST','Not approved')
            rc,t=a.powershell(code(a,h),180)
            need(rc==0 and re.search(r'(?m)^RTC_LIVE_CLOCK_PASS\s*$',t),'RTC test incomplete; no retry')
            a.note('STEP31_RTC_LIVE_PASS; next-boot time restore not yet tested')
        except (Exception,KeyboardInterrupt) as e:a.note('STOP: '+str(e));return 1
        finally:a.note('UPLOAD ONLY: '+str(path))
    return 0
if __name__=='__main__':sys.exit(main())

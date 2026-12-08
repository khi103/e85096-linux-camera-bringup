#!/usr/bin/env python3
"""Resume STEP29-9 after successful saveenv. No saveenv, flash or UART writes."""
import fcntl, hashlib, importlib.util, os, re, shutil, subprocess, sys, termios, time, tty
from pathlib import Path
P = Path('/mnt/c/Users/Public')
REL = '5.10.157-debian-r2-g3b6b9ca51034-dirty'
PRIOR = 'e850-r2-default-20261208-115000-c4fb5e.log'
PRIOR_SHA = '08fbad3e72a6f162a27cdf45d0f0eb828268fefb8cc3d9917c923266e1532bd7'


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def read_verified(path, digest):
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == digest, 'Identity mismatch: ' + path.name)
    return raw


def boot_evidence(text):
    # Scope every check to the last boot, not earlier commands or log echoes.
    i = text.rfind('U-Boot 2026.01-dirty')
    if i < 0:
        return False
    s = text[i:].replace('\r', '')
    return bool(
        re.search(r'^Loading Environment from MMC\.\.\. Reading from (?:redundant )?MMC\(0\)\.\.\. OK\s*$', s, re.M)
        and s.count('NOTICE:  LDFW Decryption success') >= 5
        and re.search(r'Hit any key to stop autoboot:\s*0', s)
        and all(re.search(r'^'+str(n)+r' bytes read in ', s, re.M) for n in (46926148, 161412, 2336867))
        and re.search(r'^Starting kernel \.\.\.\s*$', s, re.M)
        and 'Linux version '+REL+' ' in s
        and '[stage1-storage] Root identity matched: /dev/mmcblk0p24' in s
        and '[stage1-storage] Handing PID1 to /sbin/init (systemd)' in s
        and 'Set up automount proc-sys-fs-binfmt_misc.automount' in s
        and 'USB_STATE=CONFIGURED' in s
        and 'random: crng init done' in s
        and not re.search(r'^=>\s*|Kernel panic|E850_BOOT_LOAD_FAILED', s, re.M)
    )


def shutdown_evidence(text):
    return all(x in text for x in ('Remounting \'/\' read-only', 'All filesystems unmounted.', 'systemd-shutdown[1]: Powering off.', 'reboot: Power down'))


def main():
    need(os.geteuid() == 0, 'Run sudo preserving HOME')
    need(not sys.argv[1:], 'No arguments supported')
    prior = read_verified(P / PRIOR, PRIOR_SHA).decode(errors='replace')
    need('Writing to redundant MMC(0)... OK' in prior and '[HOST] R2_ENV_SAVE_ACK' in prior and boot_evidence(prior), 'Prior saved-r2 boot evidence missing')
    p = P / 'e850-r2-test.py'
    read_verified(p, '7ff2311f36106378f4dbfa3d5d4b0052cc0e32d53286c934f881494da194ebe8')
    spec = importlib.util.spec_from_file_location('r2test', p)
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    a = b.load_helper()
    path = P / ('e850-r2-cold-' + time.strftime('%Y%m%d-%H%M%S') + '-' + os.urandom(3).hex() + '.log')
    with path.open('xb') as a.LOG:
        a.note('LOG: '+str(path))
        try:
            a.note('PRIOR_R2_SAVE_AND_AUTOMATIC_SYSTEMD_HANDOVER_PASS; previous parser rejected redundant MMC wording')
            b.runtime(a)
            a.note('STEP29_9_R2_DEFAULT_PASS; prior automatic boot log plus actual live runtime')
            dev = Path('/sys/class/tty/ttyUSB0/device').resolve(strict=True)
            need(any((x/'idVendor').is_file() and (x/'idProduct').is_file() and (x/'idVendor').read_text().strip() == '0403' and (x/'idProduct').read_text().strip() == '6001' for x in (dev, *dev.parents)), 'Wrong FTDI UART')
            need(shutil.which('fuser'), 'fuser missing')
            r = subprocess.run(['fuser', a.PORT], capture_output=True, text=True)
            need(r.returncode == 1 and not r.stdout.strip() and not r.stderr.strip(), 'UART busy; close Minicom')
            need(input('With physical access, type COLD-R2 for orderly poweroff and POWER-only boot: ') == 'COLD-R2', 'Cold test not approved')
            fd = os.open(a.PORT, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            original = termios.tcgetattr(fd)
            try:
                fcntl.ioctl(fd, termios.TIOCEXCL)
                tty.setraw(fd, termios.TCSANOW)
                cfg = termios.tcgetattr(fd)
                cfg[2] = (cfg[2] | termios.CLOCAL | termios.CREAD) & ~(termios.HUPCL | getattr(termios, 'CRTSCTS', 0))
                cfg[4] = cfg[5] = termios.B115200
                termios.tcsetattr(fd, termios.TCSANOW, cfg)
                termios.tcflush(fd, termios.TCIFLUSH)
                code = a.PS_SHUTDOWN.replace("test -f /EFI/firmware/ldfw.bin && test -f /boot/initramfs-e850-storage-identityfix.cpio.gz", "test $(uname -r) = " + REL + " && test -f /boot/Image-r2 && test -f /boot/initramfs-r2.cpio.gz")
                rc, t = a.powershell(code, 65)
                need(rc == 0 and 'ORDERLY_POWEROFF_REQUEST_SENT' in t, 'Poweroff request not confirmed')
                t = a.read_uart(fd, 15)
                need(shutdown_evidence(t), 'Shutdown markers incomplete; do not force power cut')
                need(input('Confirm board actually OFF. Type OFF only if physically off: ') == 'OFF', 'Poweroff not confirmed')
                a.note('Press POWER once now. UART is receive-only; no boot commands will be sent.')
                t = a.read_uart(fd, 120, boot_evidence)
                need(boot_evidence(t), 'Cold boot evidence incomplete; no retry')
                t += a.read_uart(fd, 30)  # Allow the remaining services to settle.
                need(boot_evidence(t), 'Cold boot failed after initial handover')
                a.note('COLD_UART_BOOT_PASS; no host boot commands')
                b.runtime(a)
                a.note('STEP29_9_COLD_POWER_PASS; r2 automatic boot and USB ACM runtime verified')
            finally:
                original[2] &= ~termios.HUPCL
                try:
                    termios.tcsetattr(fd, termios.TCSANOW, original)
                    fcntl.ioctl(fd, termios.TIOCNXCL)
                finally:
                    os.close(fd)
        except (Exception, KeyboardInterrupt) as e:
            a.note('STOP: '+str(e)+'; no automatic retry or forced power cut')
            return 1
        finally:
            a.note('UPLOAD ONLY: '+str(path))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as e:
        print('STOP: '+str(e), file=sys.stderr)
        sys.exit(1)

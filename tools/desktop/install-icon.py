"""Populate only the logged-in user's ephemeral E850 desktop."""
from pathlib import Path
import os
import pwd
import stat
import sys
import re

def private_folder(folder, uid):
    info = folder.lstat()
    if (not 1000 <= uid < 60000 or not stat.S_ISDIR(info.st_mode)
            or info.st_uid != uid or stat.S_IMODE(info.st_mode) != 0o700
            or folder.resolve(strict=True) != folder):
        raise RuntimeError('invalid desktop folder')


def prepare(runtime, uid):
    # Xfce is Type=simple. Its process can be running before configure()
    # creates these two directories. All three creators use the same mode.
    private_folder(runtime, uid)
    home = runtime / 'workspace'
    desktop = home / 'Desktop'
    for folder in (home, desktop):
        folder.mkdir(mode=0o700, exist_ok=True)
        private_folder(folder, uid)
    return desktop


isp = sys.argv[1:] == ['--isp']
power = sys.argv[1:] == ['--poweroff']
if sys.argv[1:] and not (isp or power):
    raise ValueError('unknown launcher')
uid = os.geteuid()
runtime = Path('/run/e850-desktop-' + pwd.getpwuid(uid).pw_name)
desktop = prepare(runtime, uid)
icon = desktop / ('PowerOff.desktop' if power else 'OV5647-ISP.desktop' if isp else 'OV5647.desktop')
data = Path(__file__).with_name(icon.name).read_bytes()
if isp:
    base = Path(__file__).resolve().parent
    if base not in (Path('/opt/e850-isp'), runtime / 'isp'):
        raise RuntimeError('invalid ISP application path')
    if not re.fullmatch(r'/[A-Za-z0-9_./-]+', str(base)):
        raise RuntimeError('unsafe launcher path')
    data = data.replace(b'/opt/e850-isp/', os.fsencode(base) + b'/')
try:
    with icon.open('xb') as f:
        f.write(data)
        f.flush()
        os.fchmod(f.fileno(), 0o700)
except FileExistsError:
    info = icon.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != uid or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o700 or icon.read_bytes() != data):
        raise RuntimeError('existing launcher preserved')

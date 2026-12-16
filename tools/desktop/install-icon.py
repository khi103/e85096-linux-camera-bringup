"""Populate only the logged-in user's ephemeral E850 desktop."""
from pathlib import Path
import os
import pwd
import stat
import sys
import re

uid = os.geteuid()
home = Path('/run/e850-desktop-' + pwd.getpwuid(uid).pw_name) / 'workspace'
for folder in (home.parent, home):
    if uid < 1000 or folder.resolve(strict=True) != folder or folder.stat().st_uid != uid:
        raise RuntimeError('invalid desktop')
desktop = home / 'Desktop'
desktop.mkdir(mode=0o700, exist_ok=True)
if desktop.resolve(strict=True) != desktop or desktop.stat().st_uid != uid:
    raise RuntimeError('invalid desktop folder')
isp = sys.argv[1:] == ['--isp']
if sys.argv[1:] and not isp:
    raise ValueError('unknown launcher')
icon = desktop / ('OV5647-ISP.desktop' if isp else 'OV5647.desktop')
data = Path(__file__).with_name(icon.name).read_bytes()
if isp:
    base = Path(__file__).resolve().parent
    if base not in (Path('/opt/e850-isp'), home.parent / 'isp'):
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
    if icon.is_symlink() or not stat.S_ISREG(icon.lstat().st_mode) or icon.read_bytes() != data:
        raise RuntimeError('existing launcher preserved')

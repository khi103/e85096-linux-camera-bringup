"""Run a private, SSH-forwarded desktop under a non-root systemd instance."""
import os
from pathlib import Path
import secrets
import socket
import stat
import string
import subprocess
import time


def session():
    uid = os.geteuid()
    home = Path(os.environ['RUNTIME_DIRECTORY'])
    info = home.lstat()
    if not (1000 <= uid < 60000 and info.st_uid == uid and
            stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700):
        raise RuntimeError('untrusted desktop identity or runtime directory')
    os.umask(0o077)
    os.chdir(home)
    auth = home / 'Xauthority'
    password = home / 'vncpasswd'
    env = dict(HOME=str(home), XDG_RUNTIME_DIR=str(home), DISPLAY=':90',
               XAUTHORITY=str(auth), PATH='/usr/bin:/bin', LANG='C.UTF-8',
               LIBGL_ALWAYS_SOFTWARE='1', TERM='xterm', PS1='E850 $ ')
    # PrivateTmp belongs to this service. Never change an existing socket directory.
    sockets = Path('/tmp/.X11-unix')
    if not sockets.exists():
        sockets.mkdir()
        sockets.chmod(0o1777)
    if sockets.is_symlink() or not sockets.is_dir() or sockets.stat().st_uid not in (0, uid):
        raise RuntimeError('unsafe X socket directory')
    auth.touch(exist_ok=False)
    cookie = 'add :90 MIT-MAGIC-COOKIE-1 ' + secrets.token_hex(16) + '\n'
    subprocess.run(['xauth', '-q', '-f', auth, 'source', '-'], input=cookie.encode(),
                   env=env, timeout=4, check=True)
    secret = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(8))
    encoded = subprocess.check_output(['tigervncpasswd', '-f'], input=(secret+'\n').encode(),
                                      env=env, timeout=4)
    if len(encoded) != 8:
        raise RuntimeError('VNC credential encoding failed')
    with password.open('xb') as f:
        f.write(encoded)
    del cookie, secret, encoded
    server = subprocess.Popen(['Xtigervnc', ':90', '-geometry', '800x600', '-depth', '24',
                               '-localhost', 'yes', '-rfbport', '15990', '-SecurityTypes', 'VncAuth',
                               '-PasswordFile', password, '-nolisten', 'tcp', '-auth', auth], env=env)
    deadline = time.monotonic() + 8
    while not (sockets / 'X90').is_socket():
        if server.poll() is not None or time.monotonic() >= deadline:
            raise RuntimeError('X server unavailable')
        time.sleep(.1)
    wm = subprocess.Popen(['openbox', '--sm-disable'], env=env)
    terminal = subprocess.Popen(['xterm', '-title', 'E850 Linux', '-e', '/bin/bash',
                                 '--noprofile', '--norc'], env=env)
    time.sleep(1)
    if any(p.poll() is not None for p in (server, wm, terminal)):
        raise RuntimeError('desktop startup failed')
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notify:
        addr = os.environ['NOTIFY_SOCKET']
        notify.sendto(b'READY=1', '\0'+addr[1:] if addr.startswith('@') else addr)
    while server.poll() is None and wm.poll() is None:
        terminal.poll()  # Closing the shell must not close Openbox.
        time.sleep(2)
    raise RuntimeError('desktop stopped')


if __name__ == '__main__':
    session()

"""One confirmed, orderly shutdown from the authenticated E850 desktop."""
import os
from pathlib import Path
import pwd
import re
import secrets
import socket
import struct
import subprocess
import sys


SOCKET = '/run/e850-poweroff.sock'
BUSY = set('apt apt-get dpkg unattended-upgr mkfs.ext4 fsck e2fsck dd rsync scp '
           'sftp-server make insmod rmmod modprobe vi vim nano mousepad gedit emacs'.split())


def output(*args):
    return subprocess.check_output(args, timeout=4, text=True).strip()


def reason():
    def read(path):
        return Path(path).read_text().strip()

    zones = {}
    for zone in Path('/sys/class/thermal').glob('thermal_zone*'):
        name = read(zone / 'type').removesuffix('_THERMAL')
        temp = int(read(zone / 'temp'))
        if (name in zones or read(zone / 'mode') != 'enabled' or
                not 5000 <= temp < 76000 or temp == 10000):
            return 'Thermal protection needs attention.'
        zones[name] = temp
    if (zones.keys() != {'G3D', 'LITTLE0', 'LITTLE1'} or
            read('/sys/kernel/debug/exynos-thermal/emul_call') != '0'):
        return 'Check the thermal sensors.'
    if read('/sys/fs/ext4/mmcblk0p24/errors_count') != '0':
        return 'Storage error. Keep DC connected.'
    if os.path.lexists('/run/e850-camera/latest') or any(
            read('/sys/bus/platform/devices/' + device + '/power/runtime_status') != 'suspended'
            for device in ('14410000.is_sensor1', '14430000.exynos_is')):
        return 'Close the camera first.'
    if BUSY.intersection(output('/usr/bin/ps', '-eo', 'comm=').splitlines()):
        return 'Finish editing, transfers and updates first.'
    if any('shutdown' in row.split() and 'block' in row.split()
           for row in output('/usr/bin/systemd-inhibit', '--list', '--no-legend',
                             '--no-pager').replace(':', ' ').splitlines()):
        return 'An application is blocking shutdown.'
    if output('/usr/bin/loginctl', 'list-sessions', '--no-legend', '--no-pager'):
        return 'Another login session is active.'
    return ''


def line(conn):
    data = bytearray()
    while len(data) < 80:
        chunk = conn.recv(80 - len(data))
        if not chunk or b'\n' in chunk:
            return bytes(data) + chunk
        data.extend(chunk)
    return b''


def serve(conn):
    conn.settimeout(5)
    uid = struct.unpack('3i', conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
    if uid != pwd.getpwnam('e850').pw_uid or line(conn) != b'CHECK\n':
        return
    hold = reason()
    if hold:
        conn.sendall(b'HOLD ' + hold.encode() + b'\n')
        return
    token = secrets.token_hex(16).encode()
    conn.sendall(b'READY ' + token + b'\n')
    conn.settimeout(50)
    if line(conn) != b'OFF ' + token + b'\n':
        return
    os.sync()
    hold = reason()
    if hold:
        conn.sendall(b'HOLD ' + hold.encode() + b'\n')
        return
    print('Confirmed local E850 poweroff', flush=True)
    subprocess.run(['/usr/bin/systemctl', '--no-block', 'poweroff'], timeout=10, check=True)
    conn.sendall(b'QUEUED\n')


def confirm(root):
    import tkinter as tk
    from tkinter import ttk
    accepted = False

    def accept():
        nonlocal accepted
        accepted = True
        root.quit()

    root.title('E850  |  Power Off')
    root.resizable(False, False)
    frame = ttk.Frame(root, padding=22)
    frame.pack()
    ttk.Label(frame, text='Power off the E850 board?', font=('Sans', 15, 'bold')).pack(anchor='w')
    ttk.Label(frame, text='Save your work first. The remote desktop will close.\n'
              'Wait for the board activity light to go out before unplugging DC.',
              justify='left').pack(anchor='w', pady=14)
    cancel = ttk.Button(frame, text='Cancel', command=root.quit)
    cancel.pack(side='right')
    ttk.Button(frame, text='Power Off', command=accept).pack(side='right', padx=10)
    root.protocol('WM_DELETE_WINDOW', root.quit)
    for key in ('<Escape>', '<Return>', '<KP_Enter>'):
        root.bind(key, lambda event: root.quit())
    root.after(40000, root.quit)
    root.deiconify()
    root.update_idletasks()
    root.geometry('+%d+%d' % ((root.winfo_screenwidth()-root.winfo_width()) // 2,
                              (root.winfo_screenheight()-root.winfo_height()) // 2))
    cancel.focus_set()
    root.mainloop()
    root.withdraw()
    return accepted


def request(conn, ask):
    conn.sendall(b'CHECK\n')
    reply = line(conn)
    if re.fullmatch(b'READY [0-9a-f]{32}\n', reply):
        if not ask():
            return ''
        conn.sendall(b'OFF ' + reply[6:])
        reply = line(conn)
        if reply == b'QUEUED\n':
            return ''
    if reply.startswith(b'HOLD '):
        return reply[5:].decode('ascii', 'replace').strip()
    return 'Shutdown not confirmed. Keep DC connected.'


def desktop():
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    try:
        with socket.socket(socket.AF_UNIX) as conn:
            conn.settimeout(15)
            conn.connect(SOCKET)
            msg = request(conn, lambda: confirm(root))
    except OSError:
        msg = 'No confirmation from the board. Keep DC connected.'
    if msg:
        messagebox.showwarning('E850  |  Power Off', msg, parent=root)
    root.destroy()


if __name__ == '__main__':
    if sys.argv[1:] == ['--serve'] and os.geteuid() == 0:
        with socket.socket(fileno=0) as sock:
            try:
                serve(sock)
            except (ConnectionError, TimeoutError):
                pass
    elif len(sys.argv) == 1 and os.geteuid() != 0:
        desktop()
    else:
        raise SystemExit(2)

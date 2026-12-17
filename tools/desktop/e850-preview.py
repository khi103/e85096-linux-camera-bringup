"""Unprivileged NV12 stream or OV5647 unpacked BGGR10 snapshot or live viewer."""
import argparse
import array
import ctypes as c
import os
from pathlib import Path
import struct
import sys
import time

W, H = 640, 480
SIZE = W * H * 3 // 2


def bggr10_ppm(raw):
    """One RGB sample per Bayer cell. Software preview only."""
    pixels = W * H * 2
    if len(raw) not in (pixels, 768000) or any(raw[pixels:]):
        raise ValueError('invalid RAW10 extent or nonempty DMA tail')
    a = array.array('H', raw[:pixels])
    if sys.byteorder != 'little':
        a.byteswap()
    if max(a) > 1023 or min(a) == max(a):
        raise ValueError('invalid or flat RAW10')
    red, green, blue = [], [], []
    for y in range(0, H, 2):
        i, j = y * W, (y + 1) * W
        blue.extend(a[i:i+W:2])
        red.extend(a[j+1:j+W:2])
        green.extend((a[i+x+1] + a[j+x]) >> 1 for x in range(0, W, 2))
    channels = red, green, blue
    means = [max(sum(v) / len(v) - 16, 1.) for v in channels]
    white = max(sorted(green)[int(.995 * (len(green) - 1))] - 16, 8)
    rgb = bytearray(len(red) * 3)
    for k, (v, avg) in enumerate(zip(channels, means)):
        gain = sum(means) / (3 * avg * white)
        lut = bytes(int(255 * min(1., max(0., (p-16) * gain)) ** (1/2.2)) for p in range(1024))
        rgb[k::3] = bytes(lut[p] for p in v)
    return b'P6\n320 240\n255\n' + rgb


def snapshot(path):
    import tkinter as tk
    with path.open('rb') as f:
        ppm = bggr10_ppm(f.read(768001))
    window = tk.Tk()
    window.title('OV5647  |  Snapshot  |  RAW10 - software color')
    image = tk.PhotoImage(data=ppm, format='PPM').zoom(2)
    tk.Label(window, image=image, borderwidth=0, highlightthickness=0).pack()
    window.geometry('+80+58')
    window.bind('<Escape>', lambda event: window.destroy())
    window.update()
    print('OV5647_SNAPSHOT_READY', flush=True)
    window.mainloop()


class BayerPreview:
    """BGGR cells, grey-world gains and 30-frame LUTs from the E850 capture design."""
    def __init__(self):
        import numpy as np
        self.np = np
        self.count = 0

    def convert(self, raw):
        np = self.np
        bayer = np.frombuffer(raw, '<u2').reshape(H, W)
        if bayer.max() > 1023 or bayer.max() == bayer.min():
            raise ValueError('invalid RAW10')
        channels = (bayer[1::2, 1::2],
                    (bayer[::2, 1::2] + bayer[1::2, ::2]) >> 1,
                    bayer[::2, ::2])
        if self.count % 30 == 0:
            means = [max(float(ch.mean()) - 16, 1.) for ch in channels]
            white = max(float(np.percentile(channels[1], 99.5)) - 16, 8.)
            x = np.maximum(np.arange(1024, dtype=np.float32) - 16, 0)
            self.tables = [(255 * np.clip(x * (sum(means) / 3 / mean) / white,
                                         0, 1) ** (1 / 2.2)).astype(np.uint8)
                           for mean in means]
        self.count += 1
        rgb = np.stack([table[ch] for table, ch in zip(self.tables, channels)], axis=-1)
        return b'P6\n320 240\n255\n' + rgb.tobytes()


def follow(path, interactive=False):
    """Read the latest completed RAM slot. No GUI or conversion work on the DMA thread."""
    import fcntl
    import mmap
    import socket
    import threading
    import tkinter as tk
    from collections import deque
    window = tk.Tk()
    window.title('OV5647  |  Waiting for camera')
    window.geometry('640x480+80+58')
    panel = tk.Label(window, text='Waiting for OV5647', borderwidth=0)
    panel.pack()
    frames = deque(maxlen=1)
    stop = threading.Event()
    started = time.monotonic()
    converter = BayerPreview()
    control = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    control.settimeout(5)
    def failed():
        control.close()
        stop.set()
        window.title('OV5647  |  Camera unavailable')
        panel.configure(image='', text='Camera busy or stopped. Close this window.')

    try:
        control.connect(str((path.parent if interactive else path.parent.parent) / 'preview.sock'))
        if interactive and control.recv(1) != b'R':
            raise ConnectionError('camera not ready')
    except OSError:
        failed()
        window.mainloop()
        return

    def convert():
        seq = 0
        stamp = 0
        try:
            while not stop.is_set():
                try:
                    f = path.open('rb')
                    break
                except (FileNotFoundError, PermissionError):
                    if time.monotonic() - started > 150:
                        raise TimeoutError
                    stop.wait(.06)
            else:
                return
            with f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as slot:
                if len(slot) != 16 + W * H * 2:
                    raise ValueError('invalid slot')
                while not stop.wait(.004):
                    fcntl.flock(f, fcntl.LOCK_SH)
                    try:
                        n, t = struct.unpack_from('<QQ', slot)
                        if n < seq or t > time.monotonic_ns() or (n > seq and t <= stamp):
                            raise ValueError('invalid publication')
                        if n == seq:
                            continue
                        raw = slot[16:]
                    finally:
                        fcntl.flock(f, fcntl.LOCK_UN)
                    seq, stamp = n, t
                    frames.append((seq, stamp, converter.convert(raw)))
        except Exception as exc:
            frames.append((0, 0, type(exc).__name__))

    worker = threading.Thread(target=convert, daemon=True)
    worker.start()
    last = shown = serial = 0
    first = 0

    def draw():
        nonlocal shown, last, serial, first
        if interactive:
            import select
            if select.select([control], [], [], 0)[0]:
                failed()
                return
        if frames:
            serial, last, ppm = frames.popleft()
            if not serial:
                failed()
                print('DISPLAY_ERROR', ppm, flush=True)
                return
            image = tk.PhotoImage(data=ppm, format='PPM').zoom(2)
            panel.configure(image=image)
            panel.image = image
            shown += 1
            if shown == 1:
                first = time.monotonic_ns()
            if shown == 1 or shown % 15 == 0:
                now = time.monotonic_ns()
                fps = (shown - 1) * 1e9 / max(now - first, 1)
                window.title(f'OV5647  |  LIVE #{serial}  |  {fps:.1f} fps  |  RAW10 software color')
                print('SHOW', serial, converter.count, shown, now, flush=True)
        elif shown and time.monotonic_ns() - last > 1500000000:
            if interactive:
                failed()
                return
            window.title(f'OV5647  |  Last frame #{serial}  |  RAW10 software color')
            print('HOLD', serial, converter.count, shown, flush=True)
            stop.set()
            return
        elif not shown and time.monotonic() - started > (10 if interactive else 150):
            window.quit()
            return
        window.after(4, draw)

    window.protocol('WM_DELETE_WINDOW', window.quit)
    window.bind('<Escape>', lambda event: window.quit())
    window.after(10, draw)
    print('WATCH_READY', flush=True)
    try:
        window.mainloop()
    finally:
        control.close()
        stop.set()
        worker.join(timeout=2)
        print('CLOSED', serial, converter.count, shown, flush=True)
        window.destroy()


def convert_frame(directory, narrow):
    lib = c.CDLL(str(directory / 'e850-nv12.so'))
    convert = lib.e850_nv12_rgb
    convert.argtypes = [c.c_char_p, c.c_size_t, c.c_void_p, c.c_size_t,
                        c.c_uint, c.c_uint, c.c_int]
    convert.restype = c.c_int
    rgb = c.create_string_buffer(W * H * 3)

    def ppm(frame):
        if len(frame) != SIZE or convert(frame, len(frame), rgb, len(rgb), W, H, narrow):
            raise ValueError('invalid NV12 frame')
        return b'P6\n640 480\n255\n' + rgb.raw
    return ppm


def view(fd, ppm, title, *, live=False):
    import queue
    import select
    import threading
    import tkinter as tk
    window = tk.Tk()
    window.title(title)
    window.resizable(False, False)
    left = max(0, (window.winfo_screenwidth() - W) // 2)
    top = max(0, (window.winfo_screenheight() - H) // 2)
    # On the 800x600 Xfce desktop a panel popup extends down to y=82.
    # Leave room for it above the image and for the bottom window frame.
    if live and (window.winfo_screenwidth(), window.winfo_screenheight()) == (800, 600):
        top += 10
    window.geometry(f'{W}x{H}+{left}+{top}')
    panel = tk.Label(window, borderwidth=0, highlightthickness=0)
    panel.pack()
    # The socket reader owns the converter. Only the Tk thread touches images.
    # Keep the newest complete live frame, never splice byte streams.
    latest = queue.Queue(maxsize=1)
    stop, finished = threading.Event(), threading.Event()
    errors = []
    count = 0

    def receive():
        pending = bytearray()
        received = 0
        try:
            while not stop.is_set():
                if not select.select([fd], [], [], .08)[0]:
                    continue
                data = os.read(fd, SIZE - len(pending))
                if not data:
                    if pending or not received:
                        raise ValueError('empty or truncated NV12 stream')
                    break
                pending.extend(data)
                if len(pending) != SIZE:
                    continue
                ready = ppm(bytes(pending))
                pending.clear()
                received += 1
                while not stop.is_set():
                    try:
                        latest.put(ready, timeout=.08 if not live else 0)
                        break
                    except queue.Full:
                        if live:
                            try:
                                latest.get_nowait()
                            except queue.Empty:
                                pass
        except Exception as exc:
            errors.append(exc)
        finally:
            finished.set()

    def draw():
        nonlocal count
        try:
            data = latest.get_nowait()
        except queue.Empty:
            if finished.is_set() and latest.empty():
                window.quit()
                return
        else:
            try:
                image = tk.PhotoImage(data=data, format='PPM')
                panel.configure(image=image)
                panel.image = image
                count += 1
                window.update_idletasks()
            except Exception as exc:
                errors.append(exc)
                window.quit()
                return
        window.after(8, draw)

    worker = threading.Thread(target=receive, name='nv12-rgb')
    window.protocol('WM_DELETE_WINDOW', window.quit)
    window.bind('<Escape>', lambda event: window.quit())
    worker.start()
    try:
        window.after(0, draw)
        window.mainloop()
    finally:
        stop.set()
        worker.join()
        window.destroy()
    if errors:
        raise errors[0]
    return count


def isp_status():
    """Explain local readiness without opening an ISP or touching the RAW socket."""
    import stat
    firmware = Path('/lib/firmware')
    release = os.uname().release
    roots = [firmware / 'updates' / release, firmware / 'updates',
             firmware / release, firmware]
    custom = Path('/sys/module/firmware_class/parameters/path').read_text().strip()
    if custom:
        roots.insert(0, Path(custom))
    rows = []
    def probe(path):
        try:
            return 'Present' if stat.S_ISREG(path.stat().st_mode) and path.stat().st_size else 'Invalid'
        except FileNotFoundError:
            return 'Missing'
        except OSError:
            return 'Unknown'
    for name in ('is_lib.bin', 'is_rta.bin', 'setfile_ov5647.bin'):
        paths = roots + ([Path('/data/vendor/camera')] if name.startswith('setfile') else [])
        state = next((s for s in (probe(p / name) for p in paths) if s != 'Missing'), 'Missing')
        rows.append((name, state))
    endpoint = Path('/run/e850-isp/preview.sock')
    try:
        parent, sock = endpoint.parent.lstat(), endpoint.lstat()
        trusted = (stat.S_ISDIR(parent.st_mode) and stat.S_ISSOCK(sock.st_mode)
                   and parent.st_uid == sock.st_uid == 0 and not parent.st_mode & 0o022
                   and not sock.st_mode & 0o007)
        service = 'Available' if trusted else 'Untrusted'
    except FileNotFoundError:
        service = 'Offline'
    except OSError:
        service = 'Unknown'
    rows.append(('ISP capture service', service))
    return rows, endpoint


def isp():
    """Consume only MCSC full-range NV12 from a separate privileged producer."""
    import socket
    import tkinter as tk
    title = 'OV5647 ISP'
    while True:
        reason = 'Hardware capture is unavailable.'
        try:
            rows, endpoint = isp_status()
            # A root producer validates its private binaries before streaming.
            # The desktop has no access to the temporary firmware directory.
            if rows[-1][1] == 'Available':
                # The producer owns exclusive sensor access, validated firmware,
                # health monitoring and stream teardown when the client closes.
                convert = convert_frame(Path(__file__).resolve().parent, False)
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                    client.settimeout(3)
                    client.connect(str(endpoint))
                    peer = client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
                    if struct.unpack('3i', peer)[1] != 0:
                        raise PermissionError('untrusted ISP service')
                    client.sendall(b'OV5647 NV12 FULL 640 480\n')
                    if client.recv(1) != b'R':
                        raise ConnectionError('ISP unavailable')
                    client.setblocking(True)
                    count = view(client.fileno(), convert, title, live=True)
                    print('ISP_DISPLAY', count, flush=True)
                    return
        except (OSError, ValueError) as exc:
            reason = 'Cannot start hardware capture.'
            rows = [('ISP stream', type(exc).__name__)]
        print('ISP_UNAVAILABLE', *[v for _, v in rows], flush=True)
        window = tk.Tk()
        window.title(title)
        window.resizable(False, False)
        window.configure(bg='#f5f7fa')
        def label(text, row, column=0, span=1, color='#243649', bold=False):
            tk.Label(window, text=text, fg=color, bg='#f5f7fa', anchor='w',
                     font=('Sans', 11, 'bold' if bold else 'normal')).grid(
                         row=row, column=column, columnspan=span,
                         sticky='ew', padx=20, pady=5)
        label('OV5647   /   Exynos ISP', 0, span=2, bold=True)
        label(reason, 1, span=2, color='#8b4300')
        for i, (key, value) in enumerate(rows, 2):
            label(key, i)
            label(value, i, 1, bold=True)
        label('For software preview, use OV5647 Camera.', len(rows)+2, span=2)
        retry = False
        def refresh():
            nonlocal retry
            retry = True
            window.quit()
        for i, (text, action) in enumerate((('Check again', refresh), ('Close', window.quit))):
            tk.Button(window, text=text, command=action, padx=10).grid(
                row=len(rows)+3, column=i, padx=20, pady=14, sticky='ew')
        window.protocol('WM_DELETE_WINDOW', window.quit)
        window.bind('<Escape>', lambda event: window.quit())
        try:
            window.mainloop()
        finally:
            window.destroy()
        if not retry:
            return


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--range', choices=['full', 'narrow'])
    source.add_argument('--raw-snapshot', type=Path)
    source.add_argument('--raw-latest', type=Path)
    source.add_argument('--camera', action='store_true')
    source.add_argument('--isp', action='store_true')
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error('run on the unprivileged desktop')
    if args.isp:
        isp()
        sys.exit(0)
    if args.camera:
        os.environ['OPENBLAS_NUM_THREADS'] = '1'
        follow(Path('/run/e850-camera/latest'), interactive=True)
        sys.exit(0)
    if args.raw_snapshot:
        snapshot(args.raw_snapshot)
        sys.exit(0)
    if args.raw_latest:
        follow(args.raw_latest)
        sys.exit(0)
    render = convert_frame(Path(__file__).resolve().parent, args.range == 'narrow')
    view(sys.stdin.fileno(), render, 'E850-96  |  NV12')

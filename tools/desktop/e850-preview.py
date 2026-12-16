"""Unprivileged 640x480 BT.601 NV12 viewer. One tight image per stdin frame."""
import argparse
import ctypes as c
import os
from pathlib import Path
import sys

W, H = 640, 480
SIZE = W * H * 3 // 2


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


def view(fd, ppm, title):
    import tkinter as tk
    window = tk.Tk()
    window.title(title)
    window.resizable(False, False)
    left = max(0, (window.winfo_screenwidth() - W) // 2)
    top = max(0, (window.winfo_screenheight() - H) // 2)
    window.geometry(f'{W}x{H}+{left}+{top}')
    panel = tk.Label(window, borderwidth=0, highlightthickness=0)
    panel.pack()
    pending = bytearray()
    count = 0
    failure = None

    def receive(source, mask):
        nonlocal count, failure
        try:
            data = os.read(source, SIZE - len(pending))
            if not data:
                if pending or not count:
                    raise ValueError('empty or truncated NV12 stream')
                window.quit()
                return
            pending.extend(data)
            if len(pending) == SIZE:
                image = tk.PhotoImage(data=ppm(bytes(pending)), format='PPM')
                panel.configure(image=image)
                panel.image = image
                pending.clear()
                count += 1
                window.update_idletasks()
        except Exception as exc:
            failure = exc
            window.quit()

    window.protocol('WM_DELETE_WINDOW', window.quit)
    window.bind('<Escape>', lambda event: window.quit())
    window.tk.createfilehandler(fd, tk.READABLE, receive)
    try:
        window.mainloop()
    finally:
        window.tk.deletefilehandler(fd)
        window.destroy()
    if failure:
        raise failure
    return count


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--range', required=True, choices=['full', 'narrow'])
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error('run on the unprivileged desktop')
    render = convert_frame(Path(__file__).resolve().parent, args.range == 'narrow')
    view(sys.stdin.fileno(), render, 'E850-96  |  NV12')

"""Single-client transport for the OV5647 hardware ISP. No camera or GUI setup."""
import collections
import contextlib
import os
from pathlib import Path
import re
import socket
import stat
import struct
import threading
import time


HELLO = b'OV5647 NV12 FULL 640 480\n'
SIZE = 640 * 480 * 3 // 2


@contextlib.contextmanager
def listener(gid, folder=Path('/run/e850-isp')):
    """Bind only in a directory owned and controlled by the service."""
    if os.geteuid() or gid <= 0:
        raise PermissionError('root service and non-root group required')
    st = folder.lstat()
    if (not stat.S_ISDIR(st.st_mode) or folder.resolve(strict=True) != folder
            or st.st_uid or st.st_gid != gid or stat.S_IMODE(st.st_mode) != 0o750):
        raise PermissionError('untrusted ISP directory')
    path = folder / 'preview.sock'
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(str(path))
        try:
            os.chown(path, 0, gid)
            path.chmod(0o660)
            server.listen(1)
            yield server
        finally:
            path.unlink()


@contextlib.contextmanager
def accept(server, uid, *, pid=None, timeout=3):
    """Admit the configured desktop user. Never receive fds or driver commands."""
    server.settimeout(timeout)
    client, _ = server.accept()
    with client:
        peer = struct.unpack('3i', client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        if uid <= 0 or peer[1] != uid or (pid is not None and peer[0] != pid):
            raise PermissionError('unexpected ISP viewer')
        client.settimeout(1)
        data = bytearray()
        while len(data) < len(HELLO):
            part = client.recv(len(HELLO) - len(data))
            if not part or not HELLO.startswith(data + part):
                raise ValueError('invalid ISP request')
            data.extend(part)
        client.sendall(b'R')
        yield client


class Output:
    """One complete immutable NV12 in transit and at most one waiting.

    The camera callback never waits for a slow desktop. A partial socket
    write must finish before another image starts, or end the session.
    """
    def __init__(self, client):
        self.client = client
        self._lock = threading.Condition()
        self._pending = collections.deque(maxlen=1)
        self._closing = False
        self._error = None
        self._worker = threading.Thread(target=self._write, name='isp-output')
        self.sent = 0

    def offer(self, nv12):
        if not isinstance(nv12, bytes) or len(nv12) != SIZE:
            raise ValueError('invalid NV12 payload')
        with self._lock:
            if self._error:
                raise self._error
            if self._closing:
                return False
            self._pending.append(nv12)
            self._lock.notify()
            return True

    def _write(self):
        try:
            while True:
                with self._lock:
                    self._lock.wait_for(lambda: self._pending or self._closing)
                    if not self._pending:
                        return
                    frame = self._pending.popleft()
                self.client.sendall(frame)
                self.sent += 1
        except (ConnectionResetError, BrokenPipeError):
            with self._lock:
                self._closing = True
        except Exception as exc:
            with self._lock:
                self._error = exc
                self._closing = True

    def __enter__(self):
        self.client.settimeout(1)
        self._worker.start()
        return self

    def __exit__(self, kind, *_):
        with self._lock:
            self._closing = True
            if kind:
                self._pending.clear()
            self._lock.notify()
        self._worker.join()
        if self._error and not kind:
            raise self._error


class ScalerEvents:
    """Mixin for the verified four-slot SS1 stream with one I0S job at a time.

    The MCS ISR handles both status bits in one call. Do not authorize a
    second submission on the warning alone. Match the resulting DONE to
    e850_run_preview's checked DQ before publishing that frame.
    """
    MODULES = {
        'fimc_is': '16896cd5de26e144c2b797e66f42b61f91b0069d94e86d3489f0f718ad2238e5',
        'is_cis_ov5647': '0b4534d804ade856d317e97e3f769880663641017483f74da30695e208cc9b1c',
    }
    BOTH = '[@][0][HW:MCS0][WRN]107:start/end overlapped!! (0x3)'
    DONE = re.compile(r'\[@\]\[0\]\[M0P\]\[F([0-9]+)\] DONE\(([0-3])\)')
    OFF = re.compile(r'\[@\]\[HW:MCS0\]fs\((\d+)\), cl\((\d+)\), fe\((\d+)\), dma\((\d+)\)')
    tracking = False

    def begin_scaler(self, camera, depth):
        if (self.tracking or depth != 4 or self.last is None
                or camera.NOTES != self.MODULES or not camera.compatible()):
            raise RuntimeError('unverified MCSC stream')
        self.done = self.presented = self.frame = self.combined = 0
        self.pending = self.totals = None
        self.draining = False
        self.tracking = True

    def inspect(self, record, collect):
        if not self.tracking:
            return super().inspect(record, collect)
        prev = self.last
        try:
            super().inspect(record, collect)
        except RuntimeError as exc:
            # The parent has already validated record framing and continuity.
            if (collect or self.last != prev + 1
                    or str(exc) != f'kernel {self.last} {self.BOTH}'
                    or record.split(b';', 1)[1] != self.BOTH.encode() + b'\n'
                    or self.pending is not None or self.totals is not None
                    or self.done != self.presented or self.draining):
                raise
            self.pending = (self.last, time.monotonic())
            print('MCS_PENDING', self.last, self.done + 1, flush=True)
            return
        msg = record.split(b';', 1)[1].split(b'\n', 1)[0].decode(errors='replace')
        match = self.DONE.fullmatch(msg)
        if match:
            frame, index = map(int, match.groups())
            if (self.totals is not None or index != self.done % 4 or frame <= self.frame
                    or (not self.draining and self.done != self.presented)):
                raise RuntimeError('M0P completion sequence')
            self.frame = frame
            self.done += 1
        elif self.OFF.fullmatch(msg):
            if self.totals is not None or self.pending is not None:
                raise RuntimeError('unexpected MCSC stop')
            self.totals = tuple(map(int, self.OFF.fullmatch(msg).groups()))

    def drain(self, *args, **kwargs):
        super().drain(*args, **kwargs)
        if self.tracking and self.pending and time.monotonic() - self.pending[1] > 1:
            raise RuntimeError('MCSC completion timeout')

    def returned(self, request, frame):
        if (not self.tracking or self.draining or self.totals is not None
                or request != self.presented + 1 or (self.done, self.frame) != (request, frame)):
            raise RuntimeError('M0P DONE and DQ differ')
        self.presented = request
        if self.pending is not None:
            print('MCS_MATCHED', self.pending[0], request, frame, flush=True)
            self.combined += 1
            self.pending = None

    def finish_scaler(self, result):
        if (not self.tracking or self.pending is not None or not self.frame
                or self.totals != (self.frame, self.frame - 1, self.frame, self.frame)
                or (self.done, self.frame) != (result['request'], result['frame'])
                or not 0 <= self.done - self.presented <= (3 if self.draining else 0)):
            raise RuntimeError('incomplete MCSC stream')
        self.tracking = False
        return self.combined

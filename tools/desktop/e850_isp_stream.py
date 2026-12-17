"""Single-client transport for the OV5647 hardware ISP. No camera or GUI setup."""
import collections
import contextlib
import os
from pathlib import Path
import socket
import stat
import struct
import threading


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

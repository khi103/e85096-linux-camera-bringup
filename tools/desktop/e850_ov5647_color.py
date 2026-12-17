"""OV5647 color requests and offline review of one matched MCSC buffer."""

import ctypes
from contextlib import ExitStack, contextmanager
import errno
import fcntl
import hashlib
import json
import mmap
import os
from pathlib import Path
import stat
import struct
import time


SOURCE_SHA256 = '9a0026dd6159e3c3752c54f6b0613a12beab4a42b9eee16fb22f66edabd61817'


class Color(ctypes.Structure):
    _fields_ = [('matrix', ctypes.c_int32 * 9), ('gains', ctypes.c_float * 4)]


class ToneMap(ctypes.Structure):
    _fields_ = [('xy', ctypes.c_float * 64)]


def reference_tonemap(source):
    """Map the pinned base curve to N23 without dropping an endpoint.

    This is the static reference only, before any scene-dependent contrast.
    """
    raw = Path(source).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError('unexpected OV5647 source')
    data = next(a['rpi.contrast']['gamma_curve'] for a in json.loads(raw)['algorithms']
                if 'rpi.contrast' in a)
    points = list(zip(data[::2], data[1::2]))
    if len(data) != 66 or points[0] != (0, 0) or points[-1] != (65535, 65535):
        raise ValueError('unexpected reference endpoints')
    for i in range(1, len(points) - 1):
        (x0, y0), (x, y), (x1, y1) = points[i-1:i+2]
        if (y-y0) * (x1-x0) == (y1-y0) * (x-x0):
            del points[i]
            break
    if len(points) != 32:
        raise ValueError('no redundant knot in OV5647 curve')
    return ToneMap(tuple(value / 65535 for pair in points for value in pair))


def _interpolate(rows, kelvin):
    for (lo, left), (hi, right) in zip(rows, rows[1:]):
        if lo <= kelvin <= hi:
            weight = (kelvin - lo) / (hi - lo)
            return [a + weight * (b - a) for a, b in zip(left, right)]
    raise ValueError('temperature outside the calibration table')


def reference_color(source, kelvin):
    """Run once per illuminant. No file access in the frame loop.

    Raspberry Pi libcamera 670581c2, controller/rpi/awb.cpp (manual CT)
    and ccm.cpp (linear interpolation at unit saturation). The reference
    module and lens are not a measurement of this board.
    """
    raw = Path(source).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError('unexpected OV5647 source')
    blocks = json.loads(raw)['algorithms']
    curve = next(a['rpi.awb']['ct_curve'] for a in blocks if 'rpi.awb' in a)
    ccms = next(a['rpi.ccm']['ccms'] for a in blocks if 'rpi.ccm' in a)
    red, blue = _interpolate([(curve[i], curve[i+1:i+3])
                              for i in range(0, len(curve), 3)], kelvin)
    coeff = _interpolate([(m['ct'], m['ccm']) for m in ccms], kelvin)
    return Color(tuple(round(x * 1_000_000) for x in coeff),
                 (1.0 / red, 1.0, 1.0, 1.0 / blue))


def review_output(directory, observation, render, *, source):
    """Review one matched M0P result with e850-preview.convert_frame(..., False).

    Outside the capture loop. Keep even blank images for diagnosis. File
    integrity and image properties alone do not establish ISP operation.
    """
    if source not in ('synthetic', 'camera'):
        raise ValueError('missing acquisition source')
    if any(observation[k] != 0 for k in ('capture_error', 'stop_error', 'save_error')):
        raise ValueError('incomplete observation')
    for key in ('request', 'frame'):
        if type(observation[key]) is not int or not 0 < observation[key] < 2**32:
            raise ValueError('invalid counter')
    root = (os.dup(directory) if isinstance(directory, int)
            else os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY))
    try:
        st = os.fstat(root)
        if st.st_uid != os.geteuid() or stat.S_IMODE(st.st_mode) != 0o700:
            raise PermissionError('private observation directory required')
        fd = os.open('m0p.nv12', os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=root)
        with os.fdopen(fd, 'rb') as f:
            st = os.fstat(fd)
            if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid()
                    or stat.S_IMODE(st.st_mode) != 0o600 or st.st_size != 460800):
                raise ValueError('unexpected output file')
            raw = f.read(460801)
        if len(raw) != 460800:
            raise ValueError('invalid NV12 extent')
        y, u, v = raw[:307200], raw[307200::2], raw[307201::2]
        stats = dict(y_min=min(y), y_max=max(y), y_mean=sum(y) // len(y),
                     u_mean=sum(u) // len(u), v_mean=sum(v) // len(v))
        if any(observation[k] != n for k, n in stats.items()):
            raise ValueError('observation and saved frame differ')
        ppm = render(raw)
        header = b'P6\n640 480\n255\n'
        if not ppm.startswith(header) or len(ppm) != len(header) + 921600:
            raise ValueError('invalid full-range display buffer')
        report = dict(stats, source=source, request=observation['request'],
                      peak_mc=observation.get('peak_mc'),
                      frame=observation['frame'], format='NV12 full-range 640x480',
                      flat_y=stats['y_min'] == stats['y_max'],
                      neutral_uv=u.count(128) == v.count(128) == len(u),
                      all_zero=not any(raw), black_y=y.count(0), white_y=y.count(255),
                      nv12_sha256=hashlib.sha256(raw).hexdigest(),
                      ppm_sha256=hashlib.sha256(ppm).hexdigest())
        for name, data in (('m0p.ppm', ppm),
                           ('review.json', (json.dumps(report, sort_keys=True) + '\n').encode())):
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=root)
            with os.fdopen(fd, 'wb') as f:
                f.write(data)
        return report
    finally:
        os.close(root)


class Observation(ctypes.Structure):
    _fields_ = ([(k, ctypes.c_int) for k in
                 ('peak_mc', 'capture_error', 'stop_error', 'save_error')]
                + [(k, ctypes.c_uint32) for k in
                   ('request', 'frame', 'y_min', 'y_max', 'y_mean', 'u_mean', 'v_mean')])


class _Pair(ctypes.Structure):
    _fields_ = [('image_fd', ctypes.c_int), ('meta_fd', ctypes.c_int),
                ('image', ctypes.c_void_p), ('meta', ctypes.c_void_p),
                ('image_capacity', ctypes.c_size_t), ('meta_capacity', ctypes.c_size_t)]


_NODES = ((102, 'ss1'), (214, 'ssdevice_idvc0'), (120, '31s'), (122, '31p'),
          (130, 'i0s'), (170, 'm0p'), (160, 'm0s'))
_HEAP = 'system-uncached'
_SAMSUNG_HEAP_NOTE = '70e236131eafd2bfdf5de63016e6c84612ca802a983904e1db59b56434ed4b0b'
_Check = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p)


def _open_fds():
    # Single owner only. The transient /proc directory fd closes at listdir.
    result = {}
    for name in os.listdir('/proc/self/fd'):
        fd = int(name)
        try:
            st = os.fstat(fd)
        except OSError as exc:
            if exc.errno == errno.EBADF:
                continue
            raise
        result[fd] = (st.st_dev, st.st_ino, os.readlink('/proc/self/fd/' + name))
    return result


@contextmanager
def preview_lifetime(identities):
    """Check all owned mappings and descriptors, including exceptional exits."""
    # libffi can retain a process-wide closure page. Initialize the same
    # callback type before the baseline. Do not exempt new memfds by name.
    warm = _Check(lambda _: 1)
    if warm(None) != 1:
        raise RuntimeError('callback initialization failed')
    baseline = _open_fds()
    trace = {}

    def mapped():
        if not identities:
            raise RuntimeError('no DMA-BUF identities')
        for fd, entry in _open_fds().items():
            if fd in baseline or entry[2] != f'anon_inode:{os.getpid()}':
                continue
            note = Path('/sys/module/samsung_dma_heap/notes/.note.gnu.build-id')
            if (os.get_inheritable(fd) or stat.S_IFMT(os.fstat(fd).st_mode) != 0
                    or fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_ACCMODE != os.O_RDWR
                    or hashlib.sha256(note.read_bytes()).hexdigest() != _SAMSUNG_HEAP_NOTE):
                raise RuntimeError('unexpected DMA trace owner')
            # The Samsung driver releases this on PF_EXITING. Closing it in
            # userspace is explicitly an error in dmabuf_trace_task_release.
            trace[fd] = entry
        if len(trace) > 1:
            raise RuntimeError('duplicate DMA trace owner')

    try:
        yield mapped
    finally:
        current = _open_fds()
        if current != {**baseline, **trace} or any(v[:2] in identities for v in current.values()):
            raise RuntimeError('unexpected descriptor after DMA release')
        for line in Path('/proc/self/maps').read_text().splitlines():
            fields = line.split(None, 5)
            major, minor = fields[3].split(':')
            if (os.makedev(int(major, 16), int(minor, 16)), int(fields[4])) in identities:
                raise RuntimeError('DMA mapping still active')


def _device(path, sysdir, label=None):
    if label is not None and (sysdir / 'name').read_text().strip() != label:
        raise RuntimeError('unexpected video node')
    dev = (sysdir / 'dev').read_text().strip()
    st = path.lstat()
    if not stat.S_ISCHR(st.st_mode) or dev != f'{os.major(st.st_rdev)}:{os.minor(st.st_rdev)}':
        raise RuntimeError('device mapping mismatch')
    return st.st_rdev


def _open_device(stack, path, expected, flags=0):
    fd = os.open(path, os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW | flags)
    stack.callback(os.close, fd)
    st = os.fstat(fd)
    if not stat.S_ISCHR(st.st_mode) or st.st_rdev != expected:
        raise RuntimeError('device changed')
    return fd


def _allocate_plane(stack, heap, length, identities):
    size = (length + mmap.PAGESIZE - 1) & -mmap.PAGESIZE
    flags = os.O_RDWR | os.O_CLOEXEC
    data = fcntl.ioctl(heap, 0xc0184800, struct.pack('<QIIQ', size, 0, flags, 0))
    allocated, fd, returned, extra = struct.unpack('<QIIQ', data)
    stack.callback(os.close, fd)
    if allocated != size or returned != flags or extra:
        raise RuntimeError('invalid DMA-BUF export')
    return _map_plane(stack, fd, length, identities)


def _map_plane(stack, fd, length, identities):
    size = (length + mmap.PAGESIZE - 1) & -mmap.PAGESIZE
    st = os.fstat(fd)
    identity = st.st_dev, st.st_ino
    info = Path(f'/proc/self/fdinfo/{fd}').read_text().splitlines()
    if (st.st_size != size or fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_ACCMODE != os.O_RDWR
            or os.get_inheritable(fd) or identity in identities
            or f'exp_name:\t{_HEAP}' not in info or f'size:\t{size}' not in info):
        raise RuntimeError('invalid DMA-BUF export')
    identities.add(identity)
    buf = stack.enter_context(mmap.mmap(fd, length, flags=mmap.MAP_SHARED,
                                        prot=mmap.PROT_READ | mmap.PROT_WRITE))
    return fd, ctypes.addressof(ctypes.c_char.from_buffer(buf))


def _check_controls(request, color):
    if (type(request) is not int or not 0 < request < 2**32
            or not isinstance(color, Color)):
        raise ValueError('invalid preview controls')


@contextmanager
def _bind_preview(lib, check, request, color, pairs):
    _check_controls(request, color)
    if not isinstance(pairs, (_Pair * 3, _Pair * 12)):
        raise ValueError('expected one or four sets of plane pairs')
    ptr = ctypes.c_void_p
    if len(pairs) > 3:
        size = lib.e850_preview_depth
        size.argtypes, size.restype = [], ctypes.c_uint
        if 3 * size() != len(pairs):
            raise ValueError('sensor queue ABI mismatch')
        make = lib.e850_new_preview_ring
    else:
        make = lib.e850_new_setfile_preview
    make.argtypes = [ctypes.POINTER(ptr), ctypes.POINTER(ptr), ctypes.POINTER(_Pair),
                     ctypes.c_uint32, ctypes.POINTER(Color)]
    make.restype = ctypes.c_int
    free = lib.e850_free_preview
    free.argtypes, free.restype = [ptr], None
    session, trial = ptr(), ptr()
    check()
    rc = make(ctypes.byref(session), ctypes.byref(trial), pairs, request,
              ctypes.byref(color))
    if rc:
        raise OSError(-rc, 'ISP buffer preparation')
    try:
        check()
        yield lib, session, trial
    finally:
        free(session)


@contextmanager
def preview_buffers(lib, check, request, color, *, depth=1):
    """Independent heap allocations and typed shots. No camera node or firmware.

    Run in the controlled owner process. Do not pass through arbitrary fds,
    raw shot bytes or private tuning blobs from an unprivileged GUI.
    """
    _check_controls(request, color)
    if type(depth) is not int or depth not in (1, 4) or (depth > 1 and request != 1):
        raise ValueError('unsupported sensor queue')
    path = Path('/dev/dma_heap') / _HEAP
    check()
    dev = _device(path, Path('/sys/class/dma_heap') / _HEAP)
    identities = set()
    with preview_lifetime(identities) as mapped, ExitStack() as buffers:
        heap = _open_device(buffers, path, dev)
        pairs = (_Pair * (3 * depth))()
        for i, n in enumerate((384000, 307200, 460800) * depth):
            check()
            image, ip = _allocate_plane(buffers, heap, n, identities)
            if not i:
                mapped()
            check()
            meta, mp = _allocate_plane(buffers, heap, 51200, identities)
            pairs[i] = _Pair(image, meta, ip, mp, n, 51200)
        with _bind_preview(lib, check, request, color, pairs) as owner:
            yield owner


@contextmanager
def prepare_preview(check, *, lib, request, color, depth=1):
    """prepare(check) for guarded_observation after its external preflight.

    Opening the nodes can affect hardware. No automatic caller or fallback.
    Validate all identities before the first open and close the nodes before
    dropping a single mapping, including partial configuration failures.
    """
    configure = lib.e850_configure
    configure.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
    configure.restype = ctypes.c_int
    devices = []
    for number, suffix in _NODES:
        check()
        path = Path('/dev') / f'video{number}'
        dev = _device(path, Path('/sys/class/video4linux') / path.name, 'exynos-is-' + suffix)
        devices.append((path, dev))
    if len(set(dev for path, dev in devices)) != len(devices):
        raise RuntimeError('aliased video nodes')
    with preview_buffers(lib, check, request, color, depth=depth) as owner, ExitStack() as nodes:
        fds = (ctypes.c_int * len(devices))()
        for i, (path, dev) in enumerate(devices):
            check()
            fds[i] = _open_device(nodes, path, dev, os.O_NONBLOCK)
        check()
        rc = configure(owner[1], fds)
        if rc:
            raise OSError(-rc, 'ISP configuration')
        check()
        yield owner


@contextmanager
def _capture_scope(camera, monitor, preflight, deadline_ns):
    def check():
        if camera.STOP or time.monotonic_ns() >= deadline_ns:
            raise InterruptedError('capture cancelled or expired')
        # Monitor.drain checks all zones at its existing 50 ms cadence.
        monitor.drain(False)
        if monitor.peak >= 76000:
            raise RuntimeError('capture thermal limit')
        return monitor.peak

    with camera.camera_owner() as acquired:
        if not acquired:
            raise BlockingIOError('OV5647 busy')
        if not isinstance(monitor, camera.Monitor) or monitor.last is None:
            raise RuntimeError('missing log continuity')
        camera.idle()
        monitor.peak = camera.thermal()
        check()
        if preflight() is not True:
            raise RuntimeError('unverified ISP inputs')
        monitor.next_check = 0
        check()
        yield check


@contextmanager
def _prepared(camera, monitor, prepare, check):
    try:
        with prepare(check) as owner:
            check()
            yield owner
    finally:
        try:
            camera.idle()
        finally:
            monitor.next_check = 0
            monitor.drain(False)


def guarded_observation(camera, monitor, preflight, prepare, request, deadline_ns,
                        render, directory, *, source):
    """One experiment, never a boot service. No sensor operation on import.

    camera is the matching e850-camera module. The owner must attach Monitor
    beforehand. preflight verifies the selected binaries, calibration, module
    bindings and recovery. prepare(check) owns the nodes and mappings through
    a context manager, including cleanup if configuration fails.
    """
    if (source not in ('camera', 'synthetic') or not callable(render)
            or type(request) is not int or not 0 < request < 2**32
            or type(deadline_ns) is not int or not 0 < deadline_ns < 2**64):
        raise ValueError('invalid experiment')

    with _capture_scope(camera, monitor, preflight, deadline_ns) as check:
        root = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
        try:
            st = os.fstat(root)
            if st.st_uid != os.geteuid() or stat.S_IMODE(st.st_mode) != 0o700:
                raise PermissionError('private observation directory required')
            if os.listdir(root):
                raise FileExistsError('prior observation')
            with _prepared(camera, monitor, prepare, check) as (lib, session, trial):
                values = _collect(lib, session, trial, request, deadline_ns, check, root)
            # Keep diagnostic NV12 on failed teardown. Publish a review only
            # after the devices have closed and the final monitor check passed.
            values['peak_mc'] = max(values['peak_mc'], monitor.peak)
            return review_output(root, values, render, source=source)
        finally:
            os.close(root)


_Publish = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32,
                            ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p)


def guarded_preview(camera, monitor, preflight, prepare, color, count, deadline_ns,
                    publish, *, paired=False):
    """One stream. Publish immutable copies, optionally with the matching 31P input.

    publish(request, frame, nv12, bayer) returns True to continue, False for
    orderly close. Never render or store frames on the capture thread.
    """
    if (type(count) is not int or not 0 < count < 2**32 or not callable(publish)
            or type(paired) is not bool or not isinstance(color, Color)
            or type(deadline_ns) is not int or not time.monotonic_ns() < deadline_ns < 2**64):
        raise ValueError('invalid stream')
    errors = []

    @_Check
    def inspect(_):
        try:
            mc = check()
            if type(mc) is not int or not 0 <= mc < 2**31:
                raise ValueError('invalid temperature')
            return mc
        except BaseException as exc:
            errors.append(exc)
            return -5

    @_Publish
    def consume(_, request, frame, output, raw):
        try:
            if not output or bool(raw) != paired:
                raise RuntimeError('missing image')
            data = ctypes.string_at(output, 460800)
            bayer = ctypes.string_at(raw, 307200) if paired else None
            more = publish(request, frame, data, bayer)
            if type(more) is not bool:
                raise ValueError('missing stream decision')
            return 0 if more else 1
        except BaseException as exc:
            errors.append(exc)
            return -5

    with _capture_scope(camera, monitor, preflight, deadline_ns) as check:
        with _prepared(camera, monitor, prepare, check) as (lib, session, trial):
            run = lib.e850_run_preview
            run.restype = ctypes.c_int
            run.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(Color),
                            ctypes.c_uint32, ctypes.c_uint64, _Check, _Publish,
                            ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(Observation)]
            result = Observation()
            rc = run(session, trial, ctypes.byref(color), count, deadline_ns,
                     inspect, consume, None, paired, ctypes.byref(result))
            if rc or errors:
                raise OSError(-rc, f'preview request={result.request} frame={result.frame} '
                              f'capture={result.capture_error} stop={result.stop_error}') from (
                                  errors[0] if errors else None)
            if not 0 < result.request <= count or not result.frame:
                raise RuntimeError('incomplete preview')
        return dict(request=result.request, frame=result.frame,
                    peak_mc=max(monitor.peak, result.peak_mc))


def collect_and_review(lib, session, trial, request, deadline_ns, monitor, render,
                       directory, *, source):
    """The caller owns configured session/trial pointers, monitor and cleanup.

    monitor() checks health and returns peak millidegrees from all zones.
    Never reopen or repeat a failed request. Preserve the first monitor error.
    """
    if source not in ('synthetic', 'camera') or not callable(monitor) or not callable(render):
        raise ValueError('missing observation inputs')
    if (type(request) is not int or not 0 < request < 2**32
            or type(deadline_ns) is not int or not time.monotonic_ns() < deadline_ns < 2**64):
        raise ValueError('invalid request or deadline')
    root = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        if set(os.listdir(root)).intersection(('m0p.ppm', 'review.json')):
            raise FileExistsError('prior observation')
        values = _collect(lib, session, trial, request, deadline_ns, monitor, root)
        return review_output(root, values, render, source=source)
    finally:
        os.close(root)


def _collect(lib, session, trial, request, deadline_ns, monitor, root):
    errors = []

    @_Check
    def check(_):
        try:
            mc = monitor()
            if type(mc) is not int or not 0 <= mc < 2**31:
                raise ValueError('invalid monitor result')
            return mc
        except BaseException as exc:
            errors.append(exc)
            return -5  # EIO. ctypes must not swallow monitor exceptions.

    collect = lib.e850_collect_one
    collect.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint64,
                        type(check), ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(Observation)]
    collect.restype = ctypes.c_int
    result = Observation()
    rc = collect(session, trial, request, deadline_ns, check, None, root, ctypes.byref(result))
    values = {k: getattr(result, k) for k, _ in Observation._fields_}
    if rc or errors:
        raise OSError(-rc, str(values)) from (errors[0] if errors else None)
    return values

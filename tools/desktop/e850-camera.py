"""E850 SS1/VC0 Bayer producer. One authenticated local Xfce viewer at a time."""
from contextlib import ExitStack, contextmanager
import ctypes
import fcntl
import hashlib
import mmap
import os
from pathlib import Path
import pwd
import re
import runpy
import select
import signal
import socket
import stat
import struct
import sys
import time

HOME = Path('/run/e850-camera')
# Outside both systemd RuntimeDirectory trees. Keep the inode until reboot.
CAMERA_LOCK = Path('/run/e850-ov5647.lock')
CIS = Path('/sys/bus/platform/devices/14410000.is_sensor1')
CORE = Path('/sys/bus/platform/devices/14430000.exynos_is')
PRINTK = Path('/proc/sys/kernel/printk')
CAM = Path('/sys/class/devfreq/17000040.devfreq_cam')
PREVIEW = Path('/proc/device-tree/exynos_is@14440000/is_dvfs/table0/front_preview_cam')
NOTES = {
    'fimc_is': 'a853f7f2194a793884809a4b423b395d630391793c2949f12a8e29e2f44477a2',
    'is_cis_ov5647': '140593b77b96de469f74405792a753126ae9c16ae041dbe4b825567f8a840037',
}
RAW = 640 * 480 * 2
LENGTHS = (384000, 51200)
MAGIC = 0xb38 + 0xbc98
STOP = False
FAULT = re.compile(
    r'kernel panic|Unable to handle kernel|Internal error: Oops|\bBUG:|\[BUG\]|WARNING: CPU:|'
    r'(soft|hard) lockup|RCU.*stall|acpm_tmu.*IPC error|Unhandled fault|SError|CFI failure|'
    r'divide by zero|System MMU fault|SysMMU.*fault|E850_CORE STOP|DMA.*(enabled already|page fault|ownership)|'
    r'already DMA enabled|invalid exp_gain_count|driver bug.*active buffer|already clk on|'
    r'is_sensor_runtime_(suspend|resume)\(\):-\d|is_group_stop.*(fail|timeout)|'
    r'is_queue_stop_streaming.*fail|queued buffer is not empty|dvfs table is NOT selected|'
    r'is_sensor_g_module.*(NULL|fail)|is_sensor_[im]clk_(on|off).*fail|is_sensor_gpio_off.*fail|'
    r'v4l2_csi_call.*is fail|sensor stream off is failed|is_sensor_stop:.*ischain is NULL|'
    r'csis_flush_vc_buf_done.*(fail|ldr_framemgr)|RAW VC0 leader.*(mismatch|out of range)|'
    r'RAW force stop requires|(csi|sensor).*tag.*(fail|error|-22)|is_video_poll is fail|'
    r'is_i2c_pin_config: Failed|EXT4-fs error|I/O error|DTP detected|GPU.*(fault|reset failed|power on failed)|'
    r'17000040\.devfreq_cam.*(failed set frequency|power domain .* is offed|failed get freq)|'
    r'overlapped|interrupt lost|no Shot|CSIS.*(overflow|CRC|ECC|lost|error)|NDONE|DMA.*delayed|'
    r'ownership mismatch|late shot|Lost (start|end)|frame was done with error', re.I)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def value(path):
    return Path(path).read_text().strip()


def thermal():
    sensors = {}
    for zone in Path('/sys/class/thermal').glob('thermal_zone*'):
        name = value(zone / 'type').removesuffix('_THERMAL')
        temp = int(value(zone / 'temp'))
        require(name not in sensors and value(zone / 'mode') == 'enabled'
                and 5000 <= temp < 76000 and temp != 10000, f'TMU {name} {temp}')
        sensors[name] = temp
    require(sensors.keys() == {'LITTLE0', 'LITTLE1', 'G3D'}, 'TMU zones')
    require(value('/sys/kernel/debug/exynos-thermal/emul_call') == '0', 'TMU emulation')
    require(value('/sys/fs/ext4/mmcblk0p24/errors_count') == '0', 'storage')
    require(value(CORE / 'debug/en_dvfs') == '1', 'camera DVFS disabled')
    return max(sensors.values())


def compatible():
    for name, digest in NOTES.items():
        note = Path('/sys/module') / name / 'notes/.note.gnu.build-id'
        if not note.exists() or hashlib.sha256(note.read_bytes()).hexdigest() != digest:
            return False
    return True


def idle():
    thermal()
    require(compatible(), 'unverified camera profile')
    require((CIS / 'driver/module').resolve(strict=True).name == 'fimc_is' and
            Path('/sys/bus/i2c/devices/7-0036/driver/module').resolve(strict=True).name
            == 'is_cis_ov5647', 'sensor binding')
    require(value('/sys/devices/system/cpu/online') == '0-7' and
            value('/proc/sys/kernel/tainted') == '12288', 'platform state')
    for key, state in [('scheduler_ready', 'Y'), ('policy_failed', 'N'),
                       ('tables_ready', 'Y'), ('provider_ready', 'Y')]:
        require(value('/sys/module/ems/parameters/' + key) == state, 'EMS ' + key)
    for dev in (CIS, CORE):
        require(value(dev / 'power/runtime_status') == 'suspended', 'camera busy')
    require(value(CIS / 'power/runtime_usage') == '0', 'sensor usage')
    for proc in Path('/proc').glob('[0-9]*'):
        if int(proc.name) == os.getpid():
            continue
        try:
            require(value(proc / 'comm') not in ('insmod', 'rmmod', 'modprobe'), 'module operation')
            for fd in (proc / 'fd').iterdir():
                try:
                    target = os.readlink(fd)
                except FileNotFoundError:
                    continue
                require(not re.match(r'/dev/(video\d+|media\d+|dma_heap/|mali\d+|fb\d+)', target),
                        'device busy')
        except (FileNotFoundError, ProcessLookupError):
            continue


@contextmanager
def console():
    saved = value(PRINTK).split()
    require(saved == ['8', '4', '1', '7'] and
            value('/sys/module/printk/parameters/ignore_loglevel') == 'N', 'console state')
    try:
        PRINTK.write_text('5\n')
        require(value(PRINTK).split() == ['5', *saved[1:]], 'console level')
        yield
    finally:
        PRINTK.write_text(saved[0] + '\n')
        require(value(PRINTK).split() == saved, 'console restore')


class Monitor:
    def __init__(self, fd):
        self.fd = fd
        self.last = None
        self.peak = thermal()
        self.next_check = 0
        self.batch = []
        self.configured = False

    def attach(self):
        # A live install can have a longer verified start log than a cold boot.
        path = Path('/run/e850-camera-startup.kmsg')
        if not path.exists():
            path = Path('/run/e850-platform-startup.kmsg')
        require(path.resolve(strict=True) == path and path.stat().st_uid == 0
                and not path.stat().st_mode & 0o022 and path.stat().st_size < 8388608,
                'startup log ownership')
        data = path.read_bytes()
        rows = re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)', data)[1:]
        require(rows and b''.join(rows) == data, 'invalid startup log')
        for seq, row in enumerate(rows):
            require(int(row.split(b',', 2)[1]) == seq, 'startup sequence')
            self.inspect(row, False)
        self.drain(False, rows)

    def drain(self, collect=True, archive=None):
        if time.monotonic() >= self.next_check:
            self.peak = max(self.peak, thermal())
            self.next_check = time.monotonic() + .05
        overlap = False
        for _ in range(8192):
            try:
                record = os.read(self.fd, 65536)
            except BlockingIOError:
                require(archive is None or overlap, 'no live overlap')
                return
            except BrokenPipeError:
                if archive is None or overlap:
                    raise
                print('KMSG_RECHECK_ARCHIVE', self.last, flush=True)
                continue
            if archive is not None and not overlap:
                number = int(record.split(b',', 2)[1])
                require(number < len(archive) and record == archive[number], 'uncovered history')
                overlap = number == self.last
                continue
            self.inspect(record, collect)
        raise RuntimeError('kmsg overrun')

    def inspect(self, record, collect):
        header, msg = record.split(b';', 1)
        seq = int(header.split(b',')[1])
        require(record.endswith(b'\n') and (self.last is None or seq == self.last + 1), 'kmsg gap')
        self.last = seq
        msg = msg.split(b'\n', 1)[0].decode(errors='replace')
        if FAULT.search(msg) and not re.search(r'\bdpm: run \[default\] at \[el1_serror\]\s*$', msg):
            raise RuntimeError(f'kernel {seq} {msg[:110]}')
        if collect:
            self.batch.append(msg)
            require(len(self.batch) < 2048, 'pair record bound')
            if msg == '[@][0][G:SS1]bufs: 04, init : 1, asyn: 0, skip: 1, sync : 1':
                self.configured = True


def descriptor(stack, path, flags):
    fd = os.open(path, flags | os.O_CLOEXEC)
    stack.callback(os.close, fd)
    return fd


class Queue:
    """Linux arm64 V4L2 multi-planar ABI, Exynos SS1 metadata in plane 1."""

    def __init__(self, stack, number):
        self.fd = descriptor(stack, '/dev/video' + str(number), os.O_NONBLOCK | os.O_RDWR)
        self.kind = 10 if number == 102 else 9
        self.buffers = []
        fcntl.ioctl(self.fd, 0xc0045627, struct.pack('<I', 0x10201 if number == 102 else 0))
        if number == 102:
            self.control(69, (640 << 16) | 480)
        fmt = bytearray(208)
        struct.pack_into('<I4x5I', fmt, 0, self.kind, 640, 480, 0x30314742, 1, 0)
        fcntl.ioctl(self.fd, 0xc0d05605, fmt)

    def control(self, index, data):
        fcntl.ioctl(self.fd, 0xc008561c, struct.pack('<II', 0x009a1000 + index, data))

    def submit(self, op, index, planes):
        desc = bytearray(88)
        address = ctypes.addressof(ctypes.c_char.from_buffer(planes))
        struct.pack_into('<II52xIQI', desc, 0, index, self.kind, 4, address, len(planes) // 64)
        fcntl.ioctl(self.fd, op, desc)
        return struct.unpack_from('<I8xI56xI', desc)

    def allocate(self, stack, heap):
        request = bytearray(struct.pack('<III8x', 4, self.kind, 4))
        fcntl.ioctl(self.fd, 0xc0145608, request)
        require(struct.unpack_from('<I', request)[0] == 4, 'buffer count')
        probe = bytearray(512)
        _, _, count = self.submit(0xc0585609, 0, probe)
        require(count == 2 and struct.unpack_from('<4xI60xI', probe) == LENGTHS, 'plane ABI')
        for _ in range(4):
            pair = []
            for size in LENGTHS:
                alloc = bytearray(struct.pack('<QIIQ', (2 * size + 4095) & ~4095,
                                              0, os.O_CLOEXEC | os.O_RDWR, 0))
                fcntl.ioctl(heap, 0xc0184800, alloc)
                fd = struct.unpack_from('<I', alloc, 8)[0]
                stack.callback(os.close, fd)
                pair.append((fd, stack.enter_context(mmap.mmap(fd, 2 * size))))
            self.buffers.append(pair)

    def enqueue(self, index):
        planes = bytearray(128)
        for i, (fd, _) in enumerate(self.buffers[index]):
            struct.pack_into('<IIi', planes, 64 * i, LENGTHS[i], LENGTHS[i], fd)
        self.submit(0xc058560f, index, planes)

    def returned(self, index):
        try:
            actual, flags, _ = self.submit(0xc0585611, 0, bytearray(128))
        except BlockingIOError:
            return False
        require(actual == index and not flags & 0x40, 'invalid completion')
        return True

    def stream(self, enabled):
        fcntl.ioctl(self.fd, 0x40045612 if enabled else 0x40045613, struct.pack('<I', self.kind))


def prepare(leader, capture, index):
    meta = leader.buffers[index][1][1]
    packet = capture.buffers[index][1][1]
    meta[:] = bytes(len(meta))
    packet[:] = bytes(len(packet))
    struct.pack_into('<I', meta, MAGIC, 0x92345678)
    for offset, node in ((0x58, 2), (0x88, 114)):
        struct.pack_into('<12I', meta, offset, node, 1, 0, 0, 640, 480,
                         0, 0, 640, 480, 0x30314742, 10)
    capture.buffers[index][0][1][:4096] = b'\x5a' * 4096
    capture.enqueue(index)
    leader.enqueue(index)


def complete(mon, leader, capture, index):
    until = time.monotonic() + 8
    reads, writes = [capture.fd], [leader.fd]
    while reads or writes:
        mon.drain()
        require(time.monotonic() < until, 'DQBUF timeout')
        r, w, _ = select.select(reads, writes, [], .05)
        if w and leader.returned(index):
            writes.clear()
        if r and capture.returned(index):
            reads.clear()
    raw = capture.buffers[index][0][1][:]
    require(len(raw) == 768000 and raw[:4096] != b'\x5a' * 4096
            and raw[RAW:] == bytes(153600), 'DMA extent or marker')
    return raw


def publish(f, slot, number, image):
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    try:
        slot[16:] = image[:RAW]
        struct.pack_into('<QQ', slot, 0, number, time.monotonic_ns())
        return True
    finally:
        fcntl.flock(f, fcntl.LOCK_UN)


@contextmanager
def preview_qos():
    """Request the front preview floor only while the sensor nodes are open."""
    thermal()
    require(value(CIS / 'power/runtime_status') == 'active', 'sensor not active')
    rate, = struct.unpack('>I', PREVIEW.read_bytes())
    rates = [int(v) for v in value(CAM / 'available_frequencies').split()]
    require(value(CAM / 'governor') == 'interactive' and rate in rates and
            min(rates) < rate < max(rates) and rate == 670000, 'CAM preview policy')
    # The Exynos QoS misc driver owns one request per open file. Never change
    # the governor, thermal ceiling, global min/max or another client's vote.
    node = Path('/dev/cam_throughput')
    major, minor = map(int, value('/sys/class/misc/cam_throughput/dev').split(':'))
    before = value(CAM / 'cur_freq')
    with ExitStack() as stack:
        fd = descriptor(stack, node, os.O_WRONLY | os.O_NOFOLLOW)
        st = os.fstat(fd)
        require(stat.S_ISCHR(st.st_mode) and st.st_rdev == os.makedev(major, minor)
                and st.st_uid == 0 and not st.st_mode & 0o022, 'CAM QoS device')
        require(os.write(fd, struct.pack('=i', rate)) == 4, 'CAM QoS short write')
        print('CAM_REQUEST', before, rate, value(CAM / 'cur_freq'), flush=True)
        yield
    print('CAM_RELEASE', value(CAM / 'cur_freq'), flush=True)


def capture_session(client, mon, validate, f, slot):
    previous, expected, count, sent = 0, 1, 0, 0
    # Unwind in this order even if a stream-off ioctl raises: sensor,
    # leader, VC0, both nodes, then the mappings and heap.
    with ExitStack() as buffers, ExitStack() as devices:
        heap = descriptor(buffers, '/dev/dma_heap/system-uncached', os.O_RDWR)
        leader = Queue(devices, 102)
        capture = Queue(devices, 214)
        for node in (leader, capture):
            node.allocate(buffers, heap)
        devices.enter_context(preview_qos())
        for node in (capture, leader):
            node.stream(True)
            devices.callback(node.stream, False)
        begin = time.monotonic()
        while not STOP:
            if select.select([client], [], [], 0)[0]:
                break
            mon.drain()
            require(not any(re.search(r'mismatch|bigger than| DMA (on|off) ', x)
                            for x in mon.batch), 'unexpected pair transition')
            index = count % 4
            prepare(leader, capture, index)
            if count == 0:
                devices.callback(leader.control, 14, 0)
                leader.control(14, 1)
            raw = complete(mon, leader, capture, index)
            until = time.monotonic() + .3
            while True:
                mon.drain()
                require(mon.configured, 'SS1 configuration')
                pair = validate(mon.batch, previous, expected)
                if pair:
                    break
                require(time.monotonic() < until, 'missing DMA completion')
                time.sleep(.002)
            previous, expected = pair
            mon.batch.clear()
            count += 1
            sent += publish(f, slot, count, raw)
            if count == 1 or count % 300 == 0:
                print('LIVE', count, sent, previous, mon.peak, flush=True)
        elapsed = time.monotonic() - begin
    mon.drain()
    require(not any(' DMA on ' in line for line in mon.batch), 'late DMA')
    return count, sent, round(elapsed, 3), mon.peak, mon.last


@contextmanager
def camera_owner():
    """Serialize RAW and ISP over the entire device lifetime, including teardown."""
    flags = os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(CAMERA_LOCK, flags, 0o600)
    try:
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_uid == os.geteuid()
                and st.st_nlink == 1 and stat.S_IMODE(st.st_mode) == 0o600,
                'camera lock identity')
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
        else:
            yield True
    finally:
        os.close(fd)


def session(client, account, validate, mon):
    with camera_owner() as acquired:
        if not acquired:
            # Existing client already handles EOF before the readiness byte.
            print('BUSY OV5647', flush=True)
            return
        return raw_session(client, account, validate, mon)


def raw_session(client, account, validate, mon):
    idle()
    with ExitStack() as stack:
        mon.configured = False
        mon.peak = thermal()
        mon.batch.clear()
        mon.drain(False)
        path = HOME / 'latest'
        f = path.open('x+b')
        stack.callback(path.unlink)
        stack.enter_context(f)
        f.truncate(16 + RAW)
        slot = stack.enter_context(mmap.mmap(f.fileno(), 0))
        os.fchown(f.fileno(), 0, account.pw_gid)
        os.fchmod(f.fileno(), 0o640)
        try:
            client.sendall(b'R')
        except (BrokenPipeError, ConnectionResetError):
            return
        if STOP or select.select([client], [], [], 0)[0]:
            return
        with console():
            result = capture_session(client, mon, validate, f, slot)
        idle()
        mon.drain(False)
        print('RELEASED', *result, flush=True)


def stop(*_):
    global STOP
    STOP = True


def serve(user, stack):
    account = pwd.getpwnam(user)
    require(1000 <= account.pw_uid < 60000 and account.pw_gid != 0, 'desktop user')
    require(HOME.resolve(strict=True) == HOME and HOME.stat().st_uid == 0
            and HOME.stat().st_mode & 0o777 == 0o710, 'runtime directory')
    os.chown(HOME, 0, account.pw_gid)
    os.umask(0o077)
    validate = runpy.run_path(str(Path(__file__).with_name('e850-ov-raw-pair.py')))['raw_pair']
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    sock = HOME / 'preview.sock'
    mon = Monitor(descriptor(stack, '/dev/kmsg', os.O_RDONLY | os.O_NONBLOCK))
    mon.attach()
    while not STOP:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            listener.bind(str(sock))
            os.chown(sock, 0, account.pw_gid)
            os.chmod(sock, 0o660)
            listener.listen(1)
            print('READY', flush=True)
            while not select.select([listener], [], [], .5)[0]:
                mon.drain(False)
                if STOP:
                    return
            client, _ = listener.accept()
            sock.unlink()
        with client:
            _, uid, _ = struct.unpack('3i', client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            if uid == account.pw_uid and not STOP:
                session(client, account, validate, mon)


if __name__ == '__main__':
    require(os.geteuid() == 0 and len(sys.argv) == 2, 'service account')
    if sys.argv[1] == '--compatible':
        sys.exit(0 if compatible() else 1)
    with ExitStack() as service:
        serve(sys.argv[1], service)

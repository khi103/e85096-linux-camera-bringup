"""E850 OV5647 service. The two desktop clients share one sensor and log cursor."""
from contextlib import ExitStack, contextmanager
import ctypes
import hashlib
import importlib.util
import os
from pathlib import Path
import pwd
import re
import select
import signal
import socket
import stat
import struct
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ISP_HOME = Path('/run/e850-isp')
PARAM = Path('/sys/module/firmware_class/parameters/path')
FW = HERE / 'firmware'
DEFAULT = b'/lib/firmware\n'
FIRMWARE = {
    'is_lib.bin': (5581712, '86a640aa0a18a1deb0c6a1a8991f06acee31e089c35291fbd8057b7ad10e4968'),
    'is_rta.bin': (2496320, '7877773020f9f82c28019c93992f937217ee3fb7777e095ae146bfeb7ddc5137'),
    'setfile_ov5647.bin': (656956, 'd8ac4d82c19960d39d84db4e0cb00591412bf5958e0fce9e74e22260279c780c'),
}
ENGINE = (72448, '02c0d9341b37b0ac44a96157ad195e889999a494c4e0452b89db34de9bef0ae4')
ROUTES = {'3a1-0-0': 5, 'itp0-0-0': 2, 'mcs0-0': 3}
DEPTH = 4


def module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cam = module('e850-camera')
co = module('e850_ov5647_color')
wire = module('e850_isp_stream')
# The separate RAW-only service retains its original build-id pair.
cam.NOTES = wire.ScalerEvents.MODULES.copy()
read, need = cam.value, cam.require


def check_file(path, pin):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as f:
        st = os.fstat(f.fileno())
        need(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o077
             and st.st_nlink == 1 and st.st_size == pin[0]
             and hashlib.sha256(f.read(pin[0] + 1)).hexdigest() == pin[1], 'unverified ' + path.name)


def inputs():
    need(cam.compatible() and read(cam.CORE / 'power/runtime_usage') == '0', 'invalid camera state')
    st = FW.lstat()
    need(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and stat.S_IMODE(st.st_mode) == 0o700
         and {p.name for p in FW.iterdir()} == set(FIRMWARE), 'firmware inventory')
    check_file(HERE / 'isp.so', ENGINE)
    need(PARAM.stat().st_uid == 0 and stat.S_IMODE(PARAM.stat().st_mode) == 0o644
         and PARAM.read_bytes() == DEFAULT, 'firmware path in use')
    for name, pin in FIRMWARE.items():
        check_file(FW / name, pin)
        for folder in ('/data/vendor/camera', '/data', '/system/vendor/firmware',
                       '/lib/firmware/updates/' + os.uname().release, '/lib/firmware/updates',
                       '/lib/firmware/' + os.uname().release, '/lib/firmware'):
            need(not any(os.path.lexists(Path(folder) / (name + ext)) for ext in ('', '.xz', '.zst')),
                 'unexpected camera firmware source')
    dt = Path('/proc/device-tree/is_sensor_ov5647@36')
    for key, text in {'sensor_name': 'OV5647', 'status': 'okay', 'sensor_maker': 'OMNIVISION',
                      'setfile_name': 'setfile_ov5647.bin'}.items():
        need((dt / key).read_bytes() == text.encode() + b'\0', 'camera DT ' + key)
    for key, cells in {'active_height': [1944], 'active_width': [2592], 'bitwidth': [10],
                       'id': [1], 'modes/mode0/common': [640, 480, 60, 0, 0, 1, 275, 2, 0, 5, 0],
                       'modes/mode0/vc0': [0, 43, 640, 480, 43, 0, 640, 480], 'position': [1],
                       'sensor_id': [219]}.items():
        need((dt / key).read_bytes() == struct.pack('>' + str(len(cells)) + 'I', *cells),
             'camera mode ' + key)
    need(not any(re.search('otp|eeprom|calib|nvmem|lens|actuator', p.name, re.I)
                 for p in dt.rglob('*')), 'unreviewed calibration source')
    return True


def color_request():
    # Pinned libcamera 4700 K matrix. Fixed indoor gains, not an AWB algorithm.
    color = co.Color()
    color.matrix[:] = [2009710, -514610, -495110, -521090, 2010030, -488940,
                       -95270, -673180, 1768450]
    color.gains[:] = [1.06, 1., 1., 1.15]
    co._check_controls(1, color)
    need(hashlib.sha256(bytes(color)).hexdigest()
         == '330dba260eb778a1df3fbaf007d791efcecb09f88c2c064c094e4ccb1630caa5', 'control ABI')
    return color


def set_path(name):
    data = os.fsencode(name)
    need(0 < len(data) < 255 and b'\n' not in data, 'invalid firmware directory')
    fd = os.open(PARAM, os.O_WRONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        need(os.write(fd, data) == len(data), 'short firmware path write')
    finally:
        os.close(fd)
    need(PARAM.read_bytes() == data + b'\n', 'firmware path readback')


def restore():
    if PARAM.read_bytes() == os.fsencode(FW) + b'\n':
        set_path('/lib/firmware')
    need(PARAM.read_bytes() == DEFAULT, 'firmware path not restored')
    if read(cam.PRINTK).split() == ['5', '4', '1', '7']:
        cam.PRINTK.write_text('8\n')
    need(read(cam.PRINTK).split() == ['8', '4', '1', '7'], 'console not restored')


@contextmanager
def firmware():
    need(PARAM.read_bytes() == DEFAULT, 'firmware path changed')
    try:
        set_path(FW)
        with cam.console():
            yield
    finally:
        restore()


def routes():
    need(read('/sys/devices/system/cpu/online') == '0-7', 'CPU topology')
    need(subprocess.check_output(['systemctl', 'show', 'irqbalance', '-p', 'ActiveState',
                                  '--value'], text=True, timeout=4).strip() == 'inactive', 'IRQ manager')
    items = {}
    for row in read('/proc/interrupts').splitlines():
        fields = row.split()
        if fields and fields[-1] in ROUTES:
            name = fields[-1]
            need(len(fields) >= 11 and fields[0].endswith(':') and fields[0][:-1].isdigit()
                 and all(x.isdigit() for x in fields[1:9]) and ',' not in row
                 and name not in items, 'shared or ambiguous interrupt')
            items[name] = int(fields[0][:-1])
    need(items.keys() == ROUTES.keys(), 'missing ISP interrupt')
    dt = Path('/proc/device-tree/is_sensor1@14410000')
    need((dt / 'interrupt-names').read_bytes().split(b'\0')[0] == b'csi'
         and (dt / 'interrupts').read_bytes()[:12] == struct.pack('>III', 0, 142, 4), 'CSI interrupt DT')
    # SPI 142 corresponds to GIC hardware interrupt 174. Linux numbers can vary.
    csi = []
    for p in Path('/sys/kernel/irq').iterdir():
        if p.name.isdigit() and (p / 'hwirq').exists() and read(p / 'hwirq') == '174':
            if read(p / 'chip_name') == 'GIC-0':
                csi.append(int(p.name))
    need(len(csi) == 1 and len(set(items.values()) | set(csi)) == 4, 'ambiguous CSI interrupt')
    return {**{items[k]: str(v) for k, v in ROUTES.items()}, csi[0]: '4'}


def irq_state(number, target):
    p = Path('/proc/irq') / str(number)
    need(read(p / 'smp_affinity_list') == target and int(read(p / 'affinity_hint'), 16) == 0
         and read(p / 'effective_affinity_list') == ('0' if target == '0-7' else target),
         'unexpected IRQ route ' + str(number))


def set_irq(number, target):
    p = Path('/proc/irq') / str(number) / 'smp_affinity_list'
    need(p.resolve(strict=True) == p and p.stat().st_uid == 0, 'IRQ path')
    data = (target + '\n').encode()
    fd = os.open(p, os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        need(os.write(fd, data) == len(data), 'short IRQ write')
    finally:
        os.close(fd)
    irq_state(number, target)


def csi_owner(mapping):
    number, = [n for n, cpu in mapping.items() if cpu == '4']
    path = Path('/sys/kernel/irq') / str(number)
    need(read(path / 'hwirq') == '174' and read(path / 'chip_name') == 'GIC-0',
         'unexpected CSI interrupt')
    return number, read(path / 'actions')


def csi_state(mapping, active):
    number, owner = csi_owner(mapping)
    need(owner == ('CSI' if active else ''), 'unexpected CSI owner')
    if active:
        irq_state(number, '4')
    return number


def first_csi(number):
    # Linux creates /proc/irq/N on request_irq(), not on DT mapping. Only
    # accept ENOENT for the whole unclaimed CSI directory, never a missing
    # attribute of a registered IRQ. Never change the global default.
    try:
        st = (Path('/proc/irq') / str(number)).lstat()
    except FileNotFoundError:
        need(int(read('/proc/irq/default_smp_affinity'), 16) == 0xff, 'default IRQ mask')
        return True
    need(stat.S_ISDIR(st.st_mode) and st.st_uid == 0, 'CSI IRQ directory')
    return False


def idle_routes(mapping):
    csi = csi_state(mapping, False)
    pending = csi if first_csi(csi) else None
    for number in mapping:
        if number != pending:
            irq_state(number, '0-7')
    return pending


def restore_csi(mapping):
    number = csi_state(mapping, False)
    if not first_csi(number):
        mask = read(Path('/proc/irq') / str(number) / 'smp_affinity_list')
        if mask == '4':
            set_irq(number, '0-7')
        else:
            irq_state(number, '0-7')


@contextmanager
def separate(mapping):
    # Only the child changes its CPU set. The parent restores all IRQ routes.
    pending = idle_routes(mapping)
    with ExitStack() as stack:
        for number, cpu in mapping.items():
            if number == pending:
                stack.callback(restore_csi, mapping)
                continue
            stack.callback(set_irq, number, '0-7')
            set_irq(number, cpu)
        yield pending
        need(routes() == mapping, 'IRQ identity changed')
        csi_state(mapping, False)
        for number, cpu in mapping.items():
            irq_state(number, cpu)
    idle_routes(mapping)


def place():
    need(os.sched_getaffinity(0) == set(range(8)), 'CPU mask')
    os.sched_setaffinity(0, {6, 7})
    need(os.sched_getaffinity(0) == {6, 7}, 'preview CPU mask')


ISP_FAULT = re.compile(
    r'itmon.*(?:error|timeout)|power supply.*fail|mmc.*timeout|Out of memory|'
    r'ISP input .* unavailable before power|(?:load_cal_data|get_cal_data|apply.tune.set|'
    r'create.tune.set|load.setfile|apply.setfile|is_lib_isp|is_ischain_open|is_group_start|'
    r'is_group_shot|is_sensor_front_start|is_sensor_back_start|is_sensor_stream|is_hw_mcsc|'
    r'is_video_s_ctrl|is_itf_open|is_itf_stream|is_itf_power|is_hw_3aa|is_hw_isp|sensor_module_ioctl|'
    r'is_load_bin|is_resource_get).*(?:fail|invalid|timeout|unable|unavailable)|DTP detected|(?:3AA|'
    r'MCSC|3AP|I0S|M0P|FIMC-IS|PABLO|DDK|RTA|OV5647|FIMC_IS|IS_HW).*(?:timed? ?out|overflow|fatal|'
    # iommu_init prints "Default domain type". Keep scanning the same message
    # for a separate fault, including names such as IOMMU_PAGE_FAULT.
    r'assertion|iommu fault)|(?:IOMMU|S2MPU).*(?:violation|(?<!\bde)fault)|shot timeout|CINFIFO_(?:LINES_ERROR|'
    r'TOTAL_SIZE_ERROR)|ISR_IrqCorruptedIntr|OV5647 preview (?:drain|standby select) failed|'
    r'RgbGamma.*wrong tune value|CheckInputCritical.*failed|configured imagesize.*pixelCount|'
    r'unhandled exception', re.I)


class Monitor(wire.ScalerEvents, cam.Monitor):
    deadline = None
    pending_csi = None

    def inspect(self, record, collect):
        super().inspect(record, collect)
        msg = record.split(b';', 1)[1].split(b'\n', 1)[0].decode(errors='replace')
        if ISP_FAULT.search(msg):
            raise RuntimeError(f'camera fault {self.last} {msg[:110]}')

    def drain(self, *args, **kwargs):
        super().drain(*args, **kwargs)
        if self.deadline is not None and time.monotonic() >= self.deadline:
            raise TimeoutError('no complete ISP frame')
        # The first await_frame check follows SENSOR_STREAM synchronously.
        # Earlier checks see an unclaimed line. Wait for the real handler,
        # not an elapsed time or an assumed number of monitor calls.
        if self.pending_csi is not None and self.tracking:
            number, owner = csi_owner(self.pending_csi)
            if owner:
                need(owner == 'CSI', 'unexpected CSI owner')
                irq_state(number, '0-7')
                set_irq(number, '4')
                self.pending_csi = None
                print('CSI_ROUTED', number, 4, flush=True)


def preview(client, mon, mapping):
    place()
    color = color_request()
    closing = False

    def close(*_):
        nonlocal closing
        closing = True

    signal.signal(signal.SIGTERM, close)
    signal.signal(signal.SIGINT, close)
    # Reserve SIGUSR1 for the parent's independent safety monitor.
    signal.signal(signal.SIGUSR1, cam.stop)
    check_file(HERE / 'isp.so', ENGINE)
    lib = ctypes.CDLL(str(HERE / 'isp.so'))

    @contextmanager
    def prepare(check):
        check()
        with firmware(), co.prepare_preview(check, lib=lib, request=1, color=color, depth=DEPTH) as owner:
            check()
            mon.begin_scaler(cam, DEPTH)
            mon.deadline = time.monotonic() + 8
            yield owner

    start = time.monotonic_ns()
    next_display = 0
    rates = set()
    with wire.Output(client) as output:
        def publish(request, frame, nv12, raw):
            nonlocal next_display
            mon.returned(request, frame)
            if request == 1:
                need(mon.pending_csi is None, 'CSI route not ready')
                csi_state(mapping, True)
            now = time.monotonic_ns()
            mon.deadline = time.monotonic() + 8
            if request == 1 or request % 60 == 0:
                rates.add(int(read(cam.CAM / 'cur_freq')))
            more = not closing and not select.select([client], [], [], 0)[0]
            if more and request > 3 and now >= next_display:
                # Never back up camera DMA on Tk or VNC. Keep a 20 Hz display
                # cadence, without bursts to make up for missed deadlines.
                more = output.offer(nv12)
                next_display = max(now + 25_000_000, next_display + 50_000_000)
            mon.draining = not more
            return more

        # The rolling frame timeout, watchdog, client, sensors and hardware
        # errors end the stream. Bound counters before a 32-bit wrap.
        result = co.guarded_preview(cam, mon, inputs, prepare, color, 2**31 - 1,
                                    2**64 - 1, publish)
        mon.deadline = None
        count = mon.finish_scaler(result)
    print('ISP_RELEASED', result['request'], result['frame'], output.sent,
          (time.monotonic_ns() - start) // 1000, result['peak_mc'], count,
          sorted(rates), mon.last, flush=True)


def run_child(client, mon, mapping):
    # The Samsung DMA heap owns a trace descriptor until task exit. The
    # kmsg file description (and its cursor) are shared across fork.
    with ExitStack() as stack:
        rd, wr = os.pipe2(os.O_CLOEXEC | os.O_NONBLOCK)
        stack.callback(os.close, rd)
        stack.callback(os.close, wr)
        first = mon.last
        pid = os.fork()
        if not pid:
            try:
                preview(client, mon, mapping)
                need(not mon.tracking and mon.last > first, 'incomplete monitor handoff')
                need(os.write(wr, struct.pack('=Q', mon.last)) == 8, 'monitor handoff')
            except BaseException:
                traceback.print_exc()
                os._exit(1)
            os._exit(0)
        fault = None
        while True:
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                break
            try:
                cam.thermal()
            except Exception as exc:
                if fault is None:
                    fault = exc
                    try:
                        os.kill(pid, signal.SIGUSR1)
                    except ProcessLookupError:
                        pass
            time.sleep(.05)
        if fault is not None:
            raise fault
        need(os.waitstatus_to_exitcode(status) == 0, 'ISP child failed')
        last, = struct.unpack('=Q', os.read(rd, 9))
        need(last > first, 'invalid monitor handoff')
        mon.last = last
        mon.drain(False)


def isp_session(client, mon):
    cam.idle()
    need(PARAM.read_bytes() == DEFAULT and read(cam.PRINTK).split() == ['8', '4', '1', '7']
         and read('/sys/module/printk/parameters/ignore_loglevel') == 'N', 'unexpected system controls')
    mapping = routes()
    with separate(mapping) as pending:
        try:
            # Only the child drains during capture. The parent always owns
            # restoration, including a failed open or a child exit.
            if pending is not None:
                mon.pending_csi = mapping
            run_child(client, mon, mapping)
        finally:
            mon.pending_csi = None
            restore()
    cam.idle()
    need(read(cam.CORE / 'power/runtime_usage') == '0', 'camera usage after close')
    mon.drain(False)


def runtime(path, gid, mode):
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        st = path.lstat()
        need(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and st.st_gid in (0, gid)
             and stat.S_IMODE(st.st_mode) in (0o700, mode), 'runtime owner')
    need(path.resolve(strict=True) == path, 'runtime path')
    os.chown(path, 0, gid)
    path.chmod(mode)


@contextmanager
def raw_listener(gid):
    path = cam.HOME / 'preview.sock'
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
        server.bind(str(path))
        try:
            os.chown(path, 0, gid)
            path.chmod(0o660)
            server.listen(1)
            yield server
        finally:
            path.unlink()


def serve(account, mon):
    """Only expose new listeners when the previous hardware owner is gone."""
    uid, gid = account.pw_uid, account.pw_gid
    need(1000 <= uid < 60000 and gid > 0, 'desktop user')
    runtime(cam.HOME, gid, 0o710)
    runtime(ISP_HOME, gid, 0o750)
    validate = module('e850-ov-raw-pair').raw_pair
    while not cam.STOP:
        with ExitStack() as incoming:
            with raw_listener(gid) as raw, wire.listener(gid, ISP_HOME) as isp:
                print('CAMERA_READY', mon.last, flush=True)
                while not cam.STOP:
                    mon.drain(False)
                    ready = select.select([raw, isp], [], [], .25)[0]
                    if ready:
                        break
                if cam.STOP:
                    return
                if ready[0] is raw:
                    client = incoming.enter_context(raw.accept()[0])
                    peer = client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
                    if struct.unpack('3i', peer)[1] != uid:
                        continue
                else:
                    try:
                        client = incoming.enter_context(wire.accept(isp, uid))
                    except (ValueError, PermissionError, TimeoutError, ConnectionError):
                        print('INVALID_LOCAL_CLIENT', flush=True)
                        continue
            if cam.STOP:
                return
            if ready[0] is raw:
                cam.session(client, account, validate, mon)
            elif not select.select([client], [], [], 0)[0]:
                isp_session(client, mon)


def main():
    need(os.geteuid() == 0 and len(sys.argv) == 2, 'service account')
    if sys.argv[1] == '--compatible':
        sys.exit(0 if cam.compatible() else 1)
    os.umask(0o077)
    signal.signal(signal.SIGTERM, cam.stop)
    signal.signal(signal.SIGINT, cam.stop)
    cam.idle()
    with ExitStack() as stack:
        mon = Monitor(cam.descriptor(stack, '/dev/kmsg', os.O_RDONLY | os.O_NONBLOCK))
        mon.attach()
        serve(pwd.getpwnam(sys.argv[1]), mon)


if __name__ == '__main__':
    main()

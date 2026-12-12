"""Run beside the collector and the exact private 16:51 result ZIP."""
import importlib.util
import pathlib
import subprocess
import tempfile
import zipfile

base = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('collector', base / 'e850-collect-wlbt-lifecycle.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
with zipfile.ZipFile(base / 'e850-wlbt-bluez-transport-20261212-165142-0ke82ecd.zip') as z:
    reviewed = {n: z.read('reviewed-source/' + m.BT + n) for n in m.EXPECTED}
assert all(m.sha(b) == m.EXPECTED[n] for n, b in reviewed.items())
with tempfile.TemporaryDirectory() as d:
    w = pathlib.Path(d)
    src = w / 'vendor-src'
    src.mkdir()
    subprocess.run(['git', 'init', '-q', str(src)], check=True)
    def put(n, b):
        p = src / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
    for n, b in reviewed.items():
        put(m.BT + n, b)
    put(m.ROOTS[0] + 'mx.c', '\n'.join(m.ANCHORS[:4]).encode())
    put('net/bluetooth/hci_core.c', '\n'.join(m.ANCHORS[4:]).encode())
    put('net/bluetooth/smp.c', b'not selected')
    put('include/scsc/test.h', b'header')
    subprocess.run(['git', '-C', str(src), 'add', '.'], check=True)
    subprocess.run(['git', '-C', str(src), '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'fixture'], check=True)
    pkg = w / 'wlbt-bluez-host-only.tar.gz'
    pkg.write_bytes(b'mock')
    m.PACKAGE_SHA = m.sha(b'mock')
    def run():
        with zipfile.ZipFile(w / 'test.zip', 'w') as out:
            return m.collect(w, out)
    assert run()[0] == 3
    with zipfile.ZipFile(w / 'test.zip') as a:
        assert a.testzip() is None and 'source/net/bluetooth/smp.c' not in a.namelist()
    def reject(action, restore):
        action()
        try:
            run()
        except RuntimeError:
            pass
        else:
            raise AssertionError('expected rejection')
        restore()
    p = src / m.BT / 'scsc_bluez.c'
    orig = p.read_bytes()
    reject(lambda: p.write_bytes(b'bad'), lambda: p.write_bytes(orig))
    reject(lambda: pkg.write_bytes(b'bad'), lambda: pkg.write_bytes(b'mock'))
    p = src / 'net/bluetooth/hci_core.c'
    orig = p.read_bytes()
    reject(lambda: p.write_bytes(b'no anchors'), lambda: p.write_bytes(orig))
    reject(lambda: p.unlink(), lambda: p.write_bytes(orig))
    p = src / 'include/scsc/test.h'
    orig = p.read_bytes()
    reject(lambda: p.write_bytes(b'\0'), lambda: p.write_bytes(orig))
    def link():
        p.unlink()
        p.symlink_to(pkg)
    def restore():
        p.unlink()
        p.write_bytes(orig)
    reject(link, restore)
    m.LIMIT = 1
    try:
        run()
    except RuntimeError:
        pass
    else:
        raise AssertionError('limit')
print('actual five source hashes, synthetic Git ZIP, 7 rejects PASS; actual WSL NOT RUN')

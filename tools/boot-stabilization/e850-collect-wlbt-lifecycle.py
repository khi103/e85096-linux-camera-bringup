#!/usr/bin/env python3
"""Private host-only MX/HCI lifetime closure; no source edits, build or board I/O."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tempfile
import time
import zipfile

PUBLIC = Path('/mnt/c/Users/Public')
WORK = Path.home() / 'soc-project/linux510-out-base/r3-wlbt-bluez-l00mkaz4'
BT = 'drivers/misc/samsung/scsc_bt/'
EXPECTED = {
    'scsc_bluez.c': '9c3fbbaa2135fa976baef2fb58abed37c3db311c3da18a651f0116e87a9cd540',
    'scsc_bt_module.c': 'ff59e204c39aafbd661d8424652c737e7fd9049d110733781f02202ce711e033',
    'scsc_bt_priv.h': '1a304a04ab6613e09ff0549b0ecb49babec14ed31ad8c4a48782f8832659c7c5',
    'scsc_shm.c': '1a716c820891e26d5f3fb68252fca69c66c6c6f829ff32022c6dd85d084d27c0',
    'scsc_shm.h': 'c7c6fc90d669ba0c0fff7448bbaecd557eefcb6275c8529b3f646645cf85274d',
}
PACKAGE_SHA = '2dee3719a921ff1afa7f0742d5b2e6145ac33a7771b622c27987f0c851f2463a'
ROOTS = ('drivers/misc/samsung/scsc/', 'include/scsc/', 'net/bluetooth/', 'include/net/bluetooth/')
ANCHORS = ('scsc_mx_service_stop', 'scsc_mx_module_unregister_client_module',
           'scsc_service_mifintrbit_bit_set', 'scsc_service_force_panic',
           'hci_unregister_dev', 'hci_register_dev', 'hci_recv_frame')
LIMIT = 32 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe_file(root, rel):
    p = root / rel
    require(not PurePosixPath(rel).is_absolute() and '..' not in PurePosixPath(rel).parts,
            'unsafe path: ' + rel)
    require(p.is_file() and p.resolve() == root / rel, 'missing/redirected: ' + rel)
    return p


def selected(rel):
    p = PurePosixPath(rel)
    if not any(rel.startswith(r) for r in ROOTS):
        return False
    if p.suffix not in ('.c', '.h') and p.name not in ('Makefile', 'Kconfig'):
        return False
    if rel.startswith('net/bluetooth/'):
        return p.name.startswith(('hci_', 'mgmt')) or p.name in ('lib.c', 'Makefile', 'Kconfig')
    return True


def git(src, *args):
    return subprocess.check_output(['git', '-C', str(src), *args], timeout=60)


def collect(work, out):
    src = (work / 'vendor-src').resolve(strict=True)
    require(src == work / 'vendor-src', 'unexpected source root redirect')
    for name, digest in EXPECTED.items():
        require(sha(safe_file(src, BT + name).read_bytes()) == digest, 'source identity: ' + name)
    package = safe_file(work, 'wlbt-bluez-host-only.tar.gz')
    with package.open('rb') as stream:
        require(hashlib.file_digest(stream, 'sha256').hexdigest() == PACKAGE_SHA,
                'retained package identity')
    require(Path(os.fsdecode(git(src, 'rev-parse', '--show-toplevel')).strip()).resolve() == src,
            'wrong git root')
    head = git(src, 'rev-parse', 'HEAD').decode().strip()
    paths = sorted(set(os.fsdecode(git(src, 'ls-files', '-z', '--', *ROOTS)).split('\0')))
    files = {}
    total = 0
    for rel in paths:
        if selected(rel):
            p = safe_file(src, rel)
            size = p.stat().st_size
            require(total + size <= LIMIT and len(files) < 700, 'source closure bound exceeded')
            data = p.read_bytes()
            require(len(data) == size and b'\0' not in data, 'changed/non-text source: ' + rel)
            files[rel] = data
            total += size
    require(any(p.startswith(ROOTS[0]) for p in files), 'missing MX source')
    require('net/bluetooth/hci_core.c' in files, 'missing HCI core')
    hits = {a: [p for p, b in files.items() if p.endswith('.c') and a.encode() in b]
            for a in ANCHORS}
    require(all(hits.values()), 'missing anchor: ' + repr([a for a in hits if not hits[a]]))
    meta = {'kind': 'PRIVATE_HOST_SOURCE_ONLY', 'git_head': head, 'package_sha256': PACKAGE_SHA,
            'source_bytes': total, 'anchor_references': hits, 'runtime': 'NOT_RUN',
            'files': {'source/' + p: [len(b), sha(b)] for p, b in files.items()}}
    for p, data in files.items():
        out.writestr('source/' + p, data)
    out.writestr('manifest.json', json.dumps(meta, indent=2, sort_keys=True) + '\n')
    return len(files), total


def main():
    fd, name = tempfile.mkstemp(prefix=time.strftime('e850-wlbt-lifecycle-%Y%m%d-%H%M%S-'),
                                suffix='.zip', dir=PUBLIC)
    os.close(fd)
    rc = 1
    with zipfile.ZipFile(name, 'w', compression=zipfile.ZIP_DEFLATED) as out:
        try:
            count, total = collect(WORK, out)
            status = f'WLBT_LIFECYCLE_SOURCE_CAPTURED files={count} bytes={total}; NOT_FOR_INSTALL'
            rc = 0
        except Exception as exc:
            status = 'STOP ' + type(exc).__name__ + ': ' + str(exc)
        out.writestr('session.log', status + '\nHOST_ONLY; no build or board I/O\n')
    with zipfile.ZipFile(name) as check:
        require(check.testzip() is None, 'result ZIP CRC failure')
    print(status)
    print('RESULT', name)
    return rc


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Resume STEP54 from the exact HOST PASS, without any rebuild or boot change."""
import datetime as dt
import hashlib
import os
import re
import shlex
import sys
import time
import types
from pathlib import Path

P = Path('/mnt/c/Users/Public')
ORIGINAL = 'e850-step54-tmu-init.py'
ORIGINAL_SHA = '8fb4846b5576b32a2458bae25c4d37fe53d9edbe3f88f4fcce33ae78824c15d0'
ACTUAL_LOG = 'e850-step54-tmu-init-20261209-231704-d9de60.log'
ACTUAL_SHA = '0de0a7eb6ff2442d581d0e096849a26445f957e14db466f82c468a714780a8b5'
MODULE_SHA = 'bc525d6da8fbafac7247755c8f7287c67d127f9d6db67741acfbd4945e63f020'
MODULE_SIZE = 16712
WORK_SUFFIX = 'soc-project/linux510-out-base/r3-tmu-init-h00p_hcg'
ZONES = ('LITTLE0', 'LITTLE1', 'G3D')


def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def checked(path, expected):
    need(path.is_file() and not path.is_symlink(), 'Missing verified file: ' + str(path))
    data = path.read_bytes()
    need(hashlib.sha256(data).hexdigest() == expected, 'SHA256 differs: ' + str(path))
    return data


def original():
    path = P / ORIGINAL
    data = checked(path, ORIGINAL_SHA)
    mod = types.ModuleType('step54_original')
    mod.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), mod.__dict__)
    return mod


def reuse(note):
    t = checked(P / ACTUAL_LOG, ACTUAL_SHA).decode('utf-8')
    work = Path.home() / WORK_SUFFIX
    need('[HOST] WORK=' + str(work) + '\n' in t, 'Actual build directory differs')
    need('[HOST] TMU_SNAPSHOT_MODULE_HOST_PASS imports=17 bytes=16712 SHA256=' + MODULE_SHA in t, 'Missing actual build evidence')
    need('10070000.LITTLE0/resource: No such file or directory' in t and '[HOST] STOP: ACM query failed' in t, 'Not the expected pre-transfer STOP')
    need('TMU_SNAPSHOT_RAM_HASH_PASS' not in t and 'TMU_HELPER_INSMOD_RC=' not in t, 'Prior transfer/load evidence; do not repeat')
    need(work.is_dir() and not work.is_symlink(), 'Missing verified build directory')
    data = checked(work / 'snapshot.ko', MODULE_SHA)
    need(len(data) == MODULE_SIZE, 'Module size differs')
    note('TMU_SNAPSHOT_MODULE_REUSE_PASS imports=17 bytes=16712 SHA256=' + MODULE_SHA)
    return data


def reg_encodings():
    # Accept only the known direct bus address and size encoded in 1 or 2 BE cells.
    # This is NOT proof of physical translation; the original module separately
    # checks the translated platform_get_resource before any MMIO read.
    return { (0x10070000).to_bytes(a*4, 'big') + (0x800).to_bytes(s*4, 'big')
             for a in (1, 2) for s in (1, 2) }


def validate_of(t, zone):
    lines = [x.strip() for x in t.splitlines()]
    need(lines.count('/sys/bus/platform/drivers/exynos-tmu') == 1, 'Driver identity differs: ' + zone)
    nodes = [x for x in lines if x.startswith('/sys/firmware/devicetree/base/') and not any(c.isspace() for c in x)]
    need(len(nodes) == 1, 'OF node not confirmed: ' + zone)
    raw = b''.join(bytes.fromhex(x) for x in lines if re.fullmatch(r'[0-9a-fA-F]{2}(?:[ \t]+[0-9a-fA-F]{2})*', x))
    need(raw in reg_encodings(), 'Unexpected raw OF reg; physical translation not assumed: ' + zone)
    return nodes[0], raw.hex()


def precheck(q, note):
    paths = []
    for zone in ZONES:
        p = '/sys/bus/platform/devices/10070000.' + zone
        cmd = ('p=' + shlex.quote(p) + '; test -L "$p/driver" && test -L "$p/of_node" && '
               'readlink -f "$p/driver" && readlink -f "$p/of_node" && od -An -v -tx1 "$p/of_node/reg"')
        path, raw = validate_of(q(cmd), zone)
        paths.append(path)
        note('TMU_OF_PRECHECK_PASS zone=' + zone + ' node=' + path + ' raw_reg=' + raw)
    need(len(set(paths)) == 3, 'Duplicate OF nodes')
    note('TMU_OF_RAW_REG_PASS; translated physical resource is checked inside the unchanged module')


def access_date():
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    need(today in ('2026-12-09', '2026-12-11'), 'Board access date not authorized: ' + today)


def main():
    need(os.geteuid() != 0 and sys.argv[1:] == ['--run'], 'Use ordinary WSL user and --run')
    access_date()
    o = original()
    o.prior(o.checked(P / o.LOG, o.LH).decode())
    d = o.load(P/'e850-step52-debian-resume.py','80c1a21047f69327026f7eeab8bab510742ea76b7c84a2ecf956005573b39a5d')
    m = o.load(P/d.PREV, d.PREV_SHA)
    s = o.load(P/'e850-step53-tmu-response.py','11da6ce9b5c44772339602ce8a9ade373b946662155ae7e5c429a9b1da96ca37')
    a, _, default, _, saved = m.helpers()
    expected = default.PREFIX + m.trial_args(saved,'boot').replace('e850.friday_core=1','e850.core_test=1')
    path = P / ('e850-step54-resume-' + time.strftime('%Y%m%d-%H%M%S') + '-' + os.urandom(3).hex() + '.log')
    with path.open('xb') as a.LOG:
        q = lambda cmd, timeout=45: m.query(a, cmd, timeout)
        def gate():
            d.verify_state(q(m.STATE), expected)
            need(not d.faults(q(s.FAULT)), 'Live kernel fault; stop')
        try:
            a.note('STEP54 RESUME: verified existing module; no build, reboot or thermal-control change')
            data = reuse(a.note)
            m.approve('Confirm cooling, physical access and recovery. Authorize one read-only diagnostic kernel module using the existing bound TMU mapping; a bad hardware read may hang. Close other COM12 clients.', 'READ-TMU-INIT')
            access_date()
            gate()
            q('test "$(cat /sys/kernel/debug/exynos-thermal/emul_call)" = 0 && test ! -d /sys/module/e850_tmu_init_read && test -z "$(dmesg | grep -F \'E850_TMU_INIT\')" && printf "%s  %s\\n" 07ea2bd18a0c25dd4d7690b935e585315797a7a431dd29701cc7a80e83872ba5 /boot/e850-r3-trial/core/exynos_thermal.ko | sha256sum -c -')
            precheck(q, a.note)
            target = o.stage(a, m, q, data)
            gate()
            # No new load if the approved session is no longer safe or target changed.
            q('test ! -d /sys/module/e850_tmu_init_read && test -z "$(dmesg | grep -F \'E850_TMU_INIT\')" && test "$(cat /sys/kernel/debug/exynos-thermal/emul_call)" = 0 && printf "%s  %s\\n" ' + MODULE_SHA + ' ' + target + ' | sha256sum -c -')
            access_date()
            t = q('insmod ' + target + '; r=$?; echo TMU_HELPER_INSMOD_RC=$r; dmesg | grep -F E850_TMU_INIT | tail -n 12; test "$r" = 0', 60)
            need(d.has(t, 'TMU_HELPER_INSMOD_RC=0') and not d.faults(t), 'Helper load or hardware fault')
            a.note(o.classify(t))
            gate()
            a.note('STEP54_TMU_INIT_SNAPSHOT_COMPLETE; thermal validity still requires resolution; no sensor, trip, clock or firmware writes')
            return 0
        except (Exception, KeyboardInterrupt) as e:
            a.note('STOP: ' + str(e) + '; no retry, unload or forced reset')
            return 1
        finally:
            a.note('UPLOAD ONLY ' + str(path))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print('STOP: ' + str(e), file=sys.stderr)
        sys.exit(1)

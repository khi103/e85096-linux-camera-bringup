#!/usr/bin/env python3
"""Build a host-only, single-boot module overlay. No device or firmware access."""
import argparse
import ast
import gzip
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import zlib

cpio = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                          'debian-rootfs/e850-fix-storage-initramfs.py'))
need = cpio['need']
sha = cpio['sha']
STORAGE = 'bin/stage1-storage'
SAVED = '/opt/e850-ov-4796ad7d'
BASE = 'b6609ba6744597ae3282eb03e1a06e6a01a3ba8a73ae2a49b09faf2023cd8643'
MODULES = {
    'fimc_is': ('fimc-is.ko', '32dcebb72fda1f6226be3899517ae5245862c759aab251710ba82df634e5e2fa'),
    'is_cis_ov5647': ('is-cis-ov5647.ko', 'dc79716a8383e9381a3f9c1579ff07a72355b1f81053f0ebd756967b62e124da'),
}
DEST = '/opt/e850-isp-' + '-'.join(h[:8] for _, h in MODULES.values())


def read_file(p, digest):
    need(p.is_file() and p.resolve(strict=True) == p and p.stat().st_size < 16 << 20,
         'input path ' + p.name)
    data = p.read_bytes()
    need(sha(data) == digest, 'input digest ' + p.name)
    return data


def once(source, a, b):
    need(source.count(a) == 1 and a != b, 'ambiguous replacement')
    return source.replace(a, b)


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2) + '\n').encode()


def overlay(storage, original, changed, hdmi_hash):
    text = storage.decode()
    head, tail = text.split('isp_unit() {')
    body, end = tail.split('if isp_unit; then')
    trial = once(body, SAVED, DEST)
    trial = once(trial, '5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7',
                 hdmi_hash)
    for key in changed:
        if original[key] != changed[key]:
            trial = once(trial, original[key][1], changed[key][1])
    # A failed rollback leaves a mixed profile. PID 1 must never exit or switch_root then.
    rollback = '{ log "OV trial rollback failed"; exit 1; }'
    need('hold() {' in head and 'while :; do' in head, 'missing boot hold')
    need(trial.count('mount -o bind') == 2 and trial.count('umount "$dest"') == 1
         and trial.count('exit 1') == 1, 'bind rollback')
    trial = once(trial, rollback, 'hold "ISP trial rollback failed"')
    body = once(body, rollback, 'hold "OV trial rollback failed"')
    trial = once(trial, '    "$BB" cmp "$dir/authorized"',
                 '    isp_match "$dir/authorized" ' + original['authorized'][1] +
                 ' || return 1\n    "$BB" cmp "$dir/authorized"')
    need('    log "OV5647 trial unit selected 4796ad7d"' in end, 'saved profile')
    new = (head + 'isp_candidate() {' + trial + 'isp_unit() {' + body +
           'if isp_candidate; then\n    log "OV5647 ISP modules selected for this boot"\n'
           'elif isp_unit; then' + end).encode()
    subprocess.run(['sh', '-n'], input=new, check=True)
    return new


def build(args):
    base = read_file(args.initramfs, BASE)
    rows = cpio['parse'](gzip.decompress(base))
    files = {n: b for n, _, _, b in rows}
    prior = read_file(args.profile / 'hdmi.py',
                      '5c7708ffbf589e38867662f8133f886ba256183621be45e9d90cbecb2c2645b7').decode()
    original = ast.literal_eval(prior.split('    expected=', 1)[1].splitlines()[0])
    changed = original.copy()
    payload = {}
    plan_raw = read_file(args.profile / 'startup-plan.json', original['startup-plan.json'][1])
    plan = json.loads(plan_raw)
    need(encode(plan) == plan_raw, 'plan format')
    for name, (filename, digest) in MODULES.items():
        row, = [v for v in plan['modules'] if v['name'] == name]
        need(row['local'] is True and row['path'] == filename and
             [row['bytes'], row['sha256']] == original[filename], 'plan binding ' + name)
        path = getattr(args, name)
        data = read_file(path, digest)
        for key in ('vermagic', 'softdep', 'depends'):
            actual = subprocess.check_output(['modinfo', '-F', key, str(path)],
                                             text=True, timeout=10).strip()
            if key == 'depends':
                need(sorted(actual.replace('-', '_').split(',')) ==
                     sorted(x.replace('-', '_') for x in row[key]), 'dependencies ' + name)
            else:
                need(actual.split() == row[key].split(), 'module metadata ' + key)
        row.update(bytes=len(data), sha256=digest)
        payload[filename] = data
    unit = read_file(args.profile / 'e850-platform.service', original['e850-platform.service'][1])
    payload['e850-platform.service'] = once(unit, SAVED.encode(), DEST.encode())
    payload['startup-plan.json'] = encode(plan)
    for k, b in payload.items():
        changed[k] = [len(b), sha(b)]
    hd = once(once(prior, SAVED, DEST), repr(original), repr(changed)).encode()
    compile(hd, 'hdmi.py', 'exec')
    new = overlay(files[STORAGE], original, changed, sha(hd))
    packed = gzip.compress(cpio['encode']([(n, raw, f, new if n == STORAGE else b)
                                           for n, raw, f, b in rows]), compresslevel=9, mtime=0)
    need(len(packed) <= 0x300000, 'boot RAM window')
    for (n, raw, f, b), after in zip(rows, cpio['parse'](gzip.decompress(packed)), strict=True):
        if n == STORAGE:
            f = f.copy()
            f[6], b = len(new), new
        need(after == (n, raw, f, b), 'cpio member ' + n)
    payload['hdmi.py'] = hd
    payload['trial-initramfs.cpio.gz'] = packed
    manifest = dict(target=DEST, platform=changed, source=SAVED, base_sha256=BASE,
                    boot_crc32='%08x' % zlib.crc32(packed),
                    payload={k: [len(b), sha(b)] for k, b in payload.items()})
    payload['manifest.json'] = encode(manifest)
    out = Path(tempfile.mkdtemp(prefix='e850-isp-package-', dir=args.output))
    for k, b in payload.items():
        with (out / k).open('xb') as dest:
            dest.write(b)
        read_file(out / k, sha(b))
    print(out, sha(payload['manifest.json']), manifest['boot_crc32'])


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('initramfs', 'profile', 'fimc_is', 'is_cis_ov5647', 'output'):
        parser.add_argument(arg, type=Path)
    build(parser.parse_args())

#!/usr/bin/env python3
"""Actual archive/old fault replay and synthetic finite-source assembly; no target I/O."""
import ast, hashlib, importlib.util, io, json, re, types, zipfile
from pathlib import Path
p=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prep',p/'e850-prepare-ov-acceptance.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
raw=(p/m.STAGE_ZIP).read_bytes();release=(p/m.RELEASE).read_bytes();mf,prof,plan=m.staged(raw,release)
assert len(mf)==7 and len(plan['modules'])==21 and prof['boot_files'][1]['crc32']=='f1456b16'
# The earlier actual successful capture still exhibited the two residual faults.
old=p/'ov-trial-replay/e850-integrated-trial-20261212-004659-ddd6ba.zip'
assert m.sha(old.read_bytes())=='d9644a005fa24dfab51e94df8c4ca9584815fe790afb5f94e0b92b2cab5afe63'
with zipfile.ZipFile(old) as z:
    inner=z.read('target-result.zip')
assert m.sha(inner)=='b24b2a56edf81b0ee856e02d7d26a639742c0dfc3d8c83936e78f25c3b6daa41'
with zipfile.ZipFile(io.BytesIO(inner)) as z:
    assert z.testzip() is None
    r=m.records(z.read('kernel.kmsg'));assert len(r)==2054
    for i in range(2):
        c=json.loads(z.read('cycle%d.json'%i));assert c['rc']==0 and not c['errors'] and c['leader_indices']==c['vc_indices']==list(range(4)) and len({v['pixel_sha256'] for v in c['frames']})==4
        b=z.read('cycle%d-sample.raw'%i);assert len(b)==768000 and m.sha(b)==c['frames'][-1]['sha256']
msgs=[b.split(b';',1)[1].split(b'\n',1)[0].decode() for _,b in r]
assert sum('dvfs table is NOT selected' in x for x in msgs)==8
assert sum('is_video_poll is fail(65)' in x for x in msgs)==8
assert sum('start/end overlapped' in x for x in msgs)==7
assert all(re.search(m.EXTRA_FAULT,x,re.I) for x in msgs if 'dvfs table is NOT selected' in x or 'is_video_poll is fail(65)' in x)
assert not re.search(m.EXTRA_FAULT,'[CSIS1] start/end overlapped',re.I)
# Synthetic finite source only; the actual exact historical tar is on WSL.
fin=b'# PAIR_QUEUED CAMERA_BUFFER_PLANES_PASS FINITE_PAIRED_DRAIN_AND_STREAMOFF_PASS SENSOR_STREAMOFF_RC0\n'
payload=m.target(mf,prof,fin,m.sha(fin));code=compile(payload,'candidate','exec');ns={'__name__':'fixture'};exec(code,ns)
# Mock inspection without creating a monitor or opening a device.
fake=object.__new__(ns['Monitor']);fake.s=types.SimpleNamespace(BENIGN=re.compile(plan['benign']));fake.messages=[];fake.fault=None;fake.pattern=re.compile(plan['fault']+'|'+m.EXTRA_FAULT,re.I)
fake.inspect(b'4,0,0,-;[CSIS1] start/end overlapped\n');assert fake.fault is None
fake.inspect(b'3,1,0,-;is_ssxvc0_video_poll:255:is_video_poll is fail(65)\n');assert fake.fault is not None
# Test record splitting and reject failures before generating payload.
assert len(ns['split'](b'6,0,0,-;ok\n6,1,1,-;ok\n'))==2
bad=[lambda:m.staged(raw[:-1],release),lambda:m.staged(raw,release[:-1]),lambda:m.target(mf,prof,fin,'0'*64),lambda:m.target(mf,prof,b'pass\n',m.sha(b'pass\n')),lambda:ns['split'](b'6,1,0,-;gap\n'),lambda:m.records(b'6,0,0,-;ok\n6,2,1,-;gap\n')]
for check in bad:
    try:check()
    except RuntimeError:pass
    else:raise AssertionError('negative fixture accepted')
# Actual entrypoint on host never calls the old runtime/worker or target commands.
host=ast.parse(Path(m.__file__).read_text());prep=next(x for x in host.body if isinstance(x,ast.FunctionDef) and x.name=='prepare')
attrs=[x.func.attr for x in ast.walk(prep) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute)]
assert attrs.count('package')==1 and not set(attrs)&{'inputs','worker','session','run','Popen'}
assert 's.main();idle(s)' in ns['main'].__code__.co_filename or b's.main();idle(s)' in payload
print('ACTUAL_STAGE_AND_PROFILE_REPLAY_PASS; ACTUAL_PRIOR_8_DVFS_8_POLL_7_CSI_REPLAY_PASS; SYNTHETIC_PAYLOAD_AND_MONITOR_PASS; 6 NEGATIVES; WSL/ACTUAL_FINITE_TAR/TARGET NOT_RUN')

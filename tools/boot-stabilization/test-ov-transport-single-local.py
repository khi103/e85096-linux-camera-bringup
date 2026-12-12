#!/usr/bin/env python3
"""Replay the previous fixture using the embedded adapter, and test host prepare equivalence."""
from pathlib import Path
import hashlib, json, shutil, tempfile, types
P=Path(__file__).resolve().parent
D=P/'ov_resume'
oldtest=(P/'test-ov-transport-plan-local.py').read_text()
old="n=load(HERE/'e850-ov-transport-plan.py');p=n.load(D/'e850-prepare-ov-acceptance.py',n.PREP_SHA);i=n.load(D/'e850-ov-trial-integration.py',n.INTEGRATION_SHA);r=n.load(D/'e850-resume-camera-capture.py',n.R15_SHA)"
new=old.replace('e850-ov-transport-plan.py','e850-ov-transport-plan-single.py').replace("i=n.load(D/'e850-ov-trial-integration.py',n.INTEGRATION_SHA)","i=n.load_integration()")
assert oldtest.count(old)==1
ns={'__file__':__file__};exec(compile(oldtest.replace(old,new),'<previous fixture with bundled adapter>','exec'),ns)
n,p=ns['n'],ns['p']; m,prof,plan=ns['m'],ns['prof'],ns['plan']
assert n.INTEGRATION_SOURCE==(D/'e850-ov-trial-integration.py').read_bytes()
oldmod=ns['load'](P/'e850-ov-transport-plan.py')
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp); pub=t/'public'; pub.mkdir(); (pub/n.READY).mkdir()
    for name in ('e850-prepare-ov-acceptance.py','e850-resume-camera-capture.py',n.READY+'.log',p.STAGE_ZIP,p.RELEASE):shutil.copyfile(D/name,pub/name)
    payload=ns['payload']; ready=ns['ready']; (pub/n.READY/'capture-target.py').write_bytes(payload);(pub/n.READY/'ready.json').write_text(json.dumps(ready))
    oldmod.PAYLOAD_ID=n.PAYLOAD_ID=n.ident(payload)
    a=t/'old';b=t/'new';a.mkdir();b.mkdir();shutil.copyfile(D/'e850-ov-trial-integration.py',pub/'e850-ov-trial-integration.py');oldmod.prepare(pub,a);(pub/'e850-ov-trial-integration.py').unlink()
    n.prepare(pub,b);assert sorted(x.name for x in a.iterdir())==sorted(x.name for x in b.iterdir());assert all(x.read_bytes()==(b/x.name).read_bytes() for x in a.iterdir())
    assert not (pub/'e850-ov-trial-integration.py').exists()
    n.INTEGRATION_SOURCE+=b'\n';ns['reject'](n.load_integration,'Embedded integration helper differs')
print('SINGLE_PY_HOST_PREPARE_EQUIVALENCE_PASS; embedded bytes verified, tamper rejected; synthetic payload, no device I/O')

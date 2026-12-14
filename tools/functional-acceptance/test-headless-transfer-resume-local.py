#!/usr/bin/env python3
"""Local replay: exact STOP ZIP, recovered worker, host patch and prior state gates."""
import ast,base64,gzip,hashlib,importlib.util,json,re,shlex,tempfile,zipfile,sys
from pathlib import Path
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/data')
sp=importlib.util.spec_from_file_location('resume',root/'e850-headless-transfer-resume.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
host=(root/m.HOST).read_bytes();patched=m.patch_host(host);compile(patched,'host','exec')
with zipfile.ZipFile(root/(m.OLD+'.zip')) as z:
    assert z.testzip() is None and m.sha((root/(m.OLD+'.zip')).read_bytes())==m.OLD_ZIP_SHA
    assert json.loads(z.read('bundle.json'))['bundle']==m.BUNDLE
    log=z.read('session.log').decode();assert 'RESUME_SCRIPT_HASH_PASS 70380 '+m.RX_SHA in log and 'ACM_STOP: COM12 response timeout; no retry' in log
    assert 'PACKAGE_TRANSFER_VERIFIED' not in log and 'PACKAGE_ACK ' not in log
    parts={}
    for off,b64,h in re.findall(re.escape(m.OLD_STAGE)+r'/resume-run.py.gz (\d+) ([A-Za-z0-9+/=]+) ([0-9a-f]{64});',log):
        b=base64.b64decode(b64)
        if m.sha(b)==h:parts[int(off)]=b
    packed=b''
    for off,b in sorted(parts.items()):assert off==len(packed);packed+=b
    raw=gzip.decompress(packed);assert len(parts)==27 and len(packed)==27030 and len(raw)==70380 and m.sha(raw)==m.RX_SHA
s=raw.decode();tree=ast.parse(m.WRAPPER)
for node in ast.walk(tree):
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sub':
        a,b=map(ast.literal_eval,node.args);assert s.count(a)==1;s=s.replace(a,b,1)
compile(s,'instrumented receiver','exec');compile(m.worker(),'wrapper','exec')
# PS source timeout anchor is from exact previous helper; no PS execution claimed.
common="function ReadUntil {\n    Write-Output $clean\n    throw 'COM12 response timeout; no retry'\n}"
ps=next(ast.literal_eval(n.value) for n in ast.parse(host).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PS' for t in n.targets))
c,p=m.phase_ps(common,ps)
assert 'ACM_TIMEOUT_TAIL' in c and all('ACM_PHASE_'+n in p for n in ('OPEN','PROMPT','BOOT_QUERY','RX_START','RX_READY','FIRST_WRITE','FIRST_ACK'))
assert '$p.Write($line);$offset+=$got' in p and 'PACKAGE_TRANSFER_VERIFIED' in p
for info,expected in [({'active':[],'files':{}},'empty'),({'active':[],'files':{'packages.tar.partial':{'size':0,'type':'file'}}},'empty'),({'active':[],'files':{'package-result.json':{'size':100,'type':'file'},'packages.tar':{'size':m.BUNDLE[0],'type':'file'},'debs':{'size':4096,'type':'dir'}}},'complete')]:assert m.classify(info)==expected
for info in [{'active':[123],'files':{}},{'active':[],'files':{'packages.tar.partial':{'size':1,'type':'file'}}},{'active':[],'files':{'packages.tar':{'size':3,'type':'file'}}}]:
    try:m.classify(info)
    except RuntimeError:pass
    else:raise AssertionError(info)
with tempfile.TemporaryDirectory() as tmp:
    def q(cmd,t):
        assert '\n' not in cmd and len(cmd.encode())<3500
        parts=shlex.split(cmd);code=parts[-1];compile(code,'probe command','exec')
        return 'RX_PRIOR_STATE {"active":[],"files":{}}\n'
    assert m.recover(q,Path(tmp))=='empty'
    assert (Path(tmp)/'prior-receiver.txt').is_file()
print('ACTUAL_STOP_ARCHIVE_AND_27_CHUNKS_PASS; HOST/RECEIVER_COMPILE_PASS; 3_POSITIVE_3_NEGATIVE_STATE_PASS; MOCK_QUERY_AND_PS_PHASE_ANCHORS_PASS')

import ast, importlib.util, io, json, pathlib, sys, tempfile, types, zipfile
from unittest.mock import patch
p=pathlib.Path('/mnt/data'); spec=importlib.util.spec_from_file_location('platform_trial',p/'e850-platform-acceptance.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
raw=(p/(m.PRIOR+'.zip')).read_bytes();old=m.prior(raw);rows=m.records(old);assert len(rows)==2054 and rows[0][0]==0 and rows[-1][0]==2053
for bad in (raw[:-1], raw[:100]+bytes([raw[100]^1])+raw[101:]):
    try:m.prior(bad)
    except RuntimeError:pass
    else:raise AssertionError('bad archive accepted')
for bad in (rows[0][1]+rows[2][1],rows[0][1]*2):
    try:m.records(bad)
    except RuntimeError:pass
    else:raise AssertionError('bad sequence accepted')
source=m.target_code('mock bootargs',('fimc_is',));tree=ast.parse(source);ns={'__name__':'fixture','__file__':'/tmp/mock/resume-run.py'}
# Execute definitions only, excluding stage paths and entrypoint; isolated monitor fixture.
const_names={'OLD_STAGE','BOOT','LAST','KMSG_SHA','KO_SHA','RUN_SHA','INNER_SHA','REL','EXPECTED','REQUIRED','FAULT','BENIGN','WORKER'}
for node in tree.body:
    if isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef)) or isinstance(node,ast.Assign) and all(isinstance(t,ast.Name) and t.id in const_names for t in node.targets):
        exec(compile(ast.Module(body=[node],type_ignores=[]),'fixture','exec'),ns)
compile(ns['WORKER'],'worker','exec')
def trial(seq,ok):
    o=object.__new__(ns['Monitor']);o.old=rows;o.last=None;o.seen=False;o.total=len(old);o.out=io.BytesIO();o.fd=4
    it=iter(seq)
    def rd(*a):
        try:return next(it)
        except StopIteration:raise BlockingIOError
    with patch.object(ns['os'],'read',rd),patch.dict(ns,{'read':lambda p:m.BOOT if 'boot_id' in p else '12288'}):
        try:o.drain();good=True
        except RuntimeError:good=False
    assert good==ok
    return o
new=b'6,2054,136400000,-;normal debug: test\n'
for start in (0,1900,2053):assert trial([x[1] for x in rows[start:]]+[new],True).out.getvalue()==new
for seq in ([rows[-2][1],new],[rows[-1][1].replace(b'close',b'error'),new],[rows[-1][1],new,new],[rows[-1][1],new.replace(b'normal debug: test',b'WARNING: CPU: 1')],[new],[rows[-1][1],new.replace(b'2054',b'2055')]):trial(seq,False)
# Actual archive result members and boot kit packaging synthetic roundtrip.
with tempfile.TemporaryDirectory() as td:
    d=pathlib.Path(td);m.P=d;w=d/'kit'/'files';w.mkdir(parents=True);b=b'known-kit';(w/'trial-initramfs.cpio.gz').write_bytes(b);r=d/'res';r.mkdir()
    ctl=types.SimpleNamespace(B=d,WORK='kit');kit={'full':{'trial-initramfs.cpio.gz':[len(b),m.sha(b)]}}
    m.host_inputs(r,ctl,kit,b'ko',b'validation','mock bootargs');manifest=json.loads((r/'boot-input-manifest.json').read_text());assert manifest['kind']=='HOST_INPUTS_NOT_INSTALLABLE' and manifest['files']['camera/fimc-is.ko']==[2,m.sha(b'ko')]
print('ACTUAL_ARCHIVE_AND_MONITOR_FIXTURES_PASS; 3 positive/6 negative overlap; 4 archive/sequence negatives; host input roundtrip; target and worker compile; WSL/target NOT RUN')
